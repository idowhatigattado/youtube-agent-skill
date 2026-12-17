"""Read a YouTube channel through its owner's Google OAuth grant on Windows."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys

from google.auth.exceptions import GoogleAuthError, RefreshError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow, WSGITimeoutError
from keyring.backends.Windows import WinVaultKeyring
from keyring.errors import KeyringError
from requests.exceptions import RequestException
from win32ctypes.pywin32.win32cred import CRED_PERSIST_LOCAL_MACHINE


SCOPES = (
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
)
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
DATA_URL = "https://youtube.googleapis.com/youtube/v3"
REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
VAULT_SERVICE = "YouTube Agent"
VAULT_ACCOUNT = "google-youtube-readonly"
METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage"


class ChannelError(Exception):
    """An error suitable for displaying without a request or credential dump."""


def google_get(session, url, **params):
    response = session.get(url, params=params, timeout=25, allow_redirects=False)
    if response.ok and 200 <= response.status_code < 300:
        return response.json()
    try:
        error = response.json().get("error", {})
        reasons = {entry.get("reason") for entry in error.get("errors", [])}
        reasons.update(entry.get("reason") for entry in error.get("details", []))
    except (ValueError, AttributeError):
        reasons = set()
    if {"accessNotConfigured", "SERVICE_DISABLED"} & reasons:
        api = "YouTube Analytics API" if url == REPORTS_URL else "YouTube Data API v3"
        raise ChannelError(f"Enable {api} in the Google Cloud project that issued your client.")
    if response.status_code in (401, 403):
        raise ChannelError(f"Google denied the YouTube request (HTTP {response.status_code}). "
                           "Check the selected channel and its granted read permissions.")
    raise ChannelError(f"The YouTube API returned HTTP {response.status_code}.")


def connect(vault, client_file, handle):
    try:
        installed = json.loads(client_file.read_text(encoding="utf-8-sig"))["installed"]
        client_id = installed["client_id"]
        client_secret = installed["client_secret"]
        if not client_id.endswith(".apps.googleusercontent.com") or not client_secret:
            raise ValueError
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as exc:
        raise ChannelError("Choose the OAuth JSON downloaded for a Google Desktop app client.") from exc

    # Use fixed Google endpoints even if the local JSON contains different URLs.
    config = {"installed": {"client_id": client_id, "client_secret": client_secret,
                            "auth_uri": AUTH_URL, "token_uri": TOKEN_URL}}
    flow = InstalledAppFlow.from_client_config(config, scopes=SCOPES, autogenerate_code_verifier=True)
    print(f"Choose {handle} in the browser and review the two read-only permissions.",
          file=sys.stderr, flush=True)
    try:
        credentials = flow.run_local_server(
            host="127.0.0.1", port=0, open_browser=True, timeout_seconds=300,
            authorization_prompt_message=None,
            success_message="Google returned to YouTube Agent. Check Codex for the channel verification.",
            prompt="consent",
        )
    except WSGITimeoutError as exc:
        raise ChannelError("Google sign-in timed out before permission was granted.") from exc
    except Exception as exc:
        # OAuth responses and HTTP exceptions can contain codes. Keep them out of output.
        guidance = {
            "access_denied": "Google sign-in was declined or the account cannot grant these permissions.",
            "invalid_client": "Google rejected this client. Download the Desktop app OAuth JSON again.",
            "invalid_grant": "Google rejected an expired or invalid sign-in. Start a new consent flow.",
        }
        reason = getattr(exc, "error", None)
        raise ChannelError(guidance.get(reason, "Google sign-in did not complete "
                           f"({type(exc).__name__}). Review the browser's Google message.")) from exc

    if set(credentials.granted_scopes or SCOPES) != set(SCOPES) or not credentials.refresh_token:
        raise ChannelError("Google did not grant the two expected read-only permissions.")
    with AuthorizedSession(credentials) as session:
        channels = f"{DATA_URL}/channels"
        public = google_get(session, channels, part="id", forHandle=handle).get("items", [])
        if len(public) != 1:
            raise ChannelError(f"Google could not resolve the YouTube handle {handle}.")
        channel = owned_channel(session, public[0]["id"])

    record = {"client_id": client_id, "client_secret": client_secret,
              "refresh_token": credentials.refresh_token, "channel_id": channel["id"]}
    vault.set_password(VAULT_SERVICE, VAULT_ACCOUNT, json.dumps(record))
    return {"connected": True, "channel": channel_summary(channel, handle)}


def owned_channel(session, expected_id):
    result = google_get(session, f"{DATA_URL}/channels",
                        part="snippet,contentDetails", mine="true", maxResults=50)
    for channel in result.get("items", []):
        if channel["id"] == expected_id:
            return channel
    raise ChannelError("The signed-in account did not return the requested channel. "
                       "Reconnect and select the correct YouTube channel.")


def channel_summary(channel, handle=None):
    return {"id": channel["id"], "title": channel["snippet"]["title"],
            "handle": handle or channel["snippet"].get("customUrl"),
            "url": f"https://www.youtube.com/channel/{channel['id']}"}


def report_rows(session, channel_id, days, **params):
    end = datetime.now(timezone.utc).date() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    report = google_get(session, REPORTS_URL, ids=f"channel=={channel_id}",
                        startDate=start.isoformat(), endDate=end.isoformat(), **params)
    headers = [column["name"] for column in report.get("columnHeaders", [])]
    return {"requested_start": start.isoformat(), "requested_end": end.isoformat(),
            "rows": [dict(zip(headers, row)) for row in report.get("rows", [])]}


def audit_data(session, channel, days, limit, public_only=False):
    channel_id = channel["id"]
    playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    uploads = google_get(session, f"{DATA_URL}/playlistItems", part="contentDetails",
                         playlistId=playlist, maxResults=50).get("items", [])
    ids = [item["contentDetails"]["videoId"] for item in uploads]
    videos = []
    if ids:
        videos = google_get(session, f"{DATA_URL}/videos", part="snippet,status,statistics,contentDetails",
                            id=",".join(ids)).get("items", [])
        videos = [video for video in videos if video["snippet"]["channelId"] == channel_id]
        if public_only:
            videos = [video for video in videos if video["status"]["privacyStatus"] == "public"]
        videos.sort(key=lambda video: video["snippet"]["publishedAt"], reverse=True)
    recent = []
    for video in videos[:limit]:
        snippet = video["snippet"]
        visibility = video["status"]["privacyStatus"]
        thumbnail = None
        if visibility == "public":
            thumbnail = snippet.get("thumbnails", {}).get("medium", {}).get("url")
        recent.append({"id": video["id"], "title": snippet["title"], "published_at": snippet["publishedAt"],
                       "visibility": visibility, "thumbnail": thumbnail,
                       "duration": video.get("contentDetails", {}).get("duration"),
                       "lifetime_views": video.get("statistics", {}).get("viewCount")})
    result = {"channel": channel_summary(channel), "recent_uploads": recent}
    try:
        result["channel_analytics"] = report_rows(
            session, channel_id, days, metrics=f"{METRICS},subscribersGained,subscribersLost")
        if recent:
            result["upload_analytics"] = report_rows(
                session, channel_id, days, metrics=METRICS, dimensions="video", sort="-views",
                filters="video==" + ",".join(video["id"] for video in recent), maxResults=len(recent))
    except ChannelError as exc:
        result["analytics_error"] = str(exc)
    return result


def retention_data(session, channel_id, video_id, days):
    videos = google_get(session, f"{DATA_URL}/videos", part="snippet,contentDetails",
                        id=video_id).get("items", [])
    if len(videos) != 1 or videos[0]["snippet"]["channelId"] != channel_id:
        raise ChannelError("The requested video was not found on the signed-in channel.")
    report = report_rows(session, channel_id, days, dimensions="elapsedVideoTimeRatio",
                         metrics="audienceWatchRatio", filters=f"video=={video_id}")
    points = sorted(
        ({"position_percent": row["elapsedVideoTimeRatio"] * 100,
          "watch_percent": row["audienceWatchRatio"] * 100} for row in report.pop("rows")),
        key=lambda point: point["position_percent"],
    )
    return {"video_id": video_id, "title": videos[0]["snippet"]["title"],
            "duration": videos[0].get("contentDetails", {}).get("duration"), "points": points, **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    auth = commands.add_parser("connect", help="Sign in with Google and verify the channel")
    auth.add_argument("--client", required=True, type=Path, help="Desktop OAuth client JSON file")
    auth.add_argument("--handle", required=True, help="Expected YouTube channel handle")
    commands.add_parser("status", help="Verify the saved channel with Google")
    audit = commands.add_parser("audit-data", help="Read recent uploads and channel performance")
    audit.add_argument("--days", type=int, default=28)
    audit.add_argument("--limit", type=int, choices=range(1, 26), default=10, metavar="1-25")
    audit.add_argument("--public-only", action="store_true", help="Exclude private and unlisted uploads")
    retention = commands.add_parser("retention", help="Read retention points for one owned video")
    retention.add_argument("--video", required=True, help="YouTube video ID")
    retention.add_argument("--days", type=int, default=90)
    commands.add_parser("forget", help="Remove the connection from Windows Credential Manager")
    args = parser.parse_args()
    if hasattr(args, "days") and not 1 <= args.days <= 3650:
        parser.error("--days must be between 1 and 3650")
    if args.action == "retention" and not re.fullmatch(r"[A-Za-z0-9_-]{11}", args.video):
        parser.error("--video must contain an 11-character YouTube video ID")
    if args.action == "connect" and not re.fullmatch(r"@[^\s/?#]+", args.handle):
        parser.error("--handle must be a YouTube handle beginning with @")

    vault = WinVaultKeyring()
    vault.persist = CRED_PERSIST_LOCAL_MACHINE
    try:
        if args.action == "connect":
            result = connect(vault, args.client, args.handle)
        else:
            saved = vault.get_password(VAULT_SERVICE, VAULT_ACCOUNT)
            if args.action == "forget":
                if saved:
                    vault.delete_password(VAULT_SERVICE, VAULT_ACCOUNT)
                result = {"connected": False}
            elif not saved and args.action == "status":
                result = {"connected": False}
            elif not saved:
                raise ChannelError("YouTube is not connected on this computer. Run connect first.")
            else:
                record = json.loads(saved)
                credentials = Credentials(token=None, token_uri=TOKEN_URL, scopes=SCOPES,
                                          **{key: record[key] for key in ("refresh_token", "client_id", "client_secret")})
                with AuthorizedSession(credentials) as session:
                    channel = owned_channel(session, record["channel_id"])
                    if args.action == "status":
                        result = {"connected": True, "channel": channel_summary(channel)}
                    elif args.action == "audit-data":
                        result = audit_data(session, channel, args.days, args.limit, args.public_only)
                    else:
                        result = retention_data(session, channel["id"], args.video, args.days)
    except ChannelError as exc:
        parser.exit(1, f"{exc}\n")
    except RefreshError:
        parser.exit(1, "Google could not refresh the saved authorization. Reconnect to YouTube.\n")
    except (RequestException, GoogleAuthError):
        parser.exit(1, "The YouTube request could not reach Google. Check your connection and retry.\n")
    except KeyringError:
        parser.exit(1, "Windows Credential Manager could not access the YouTube Agent entry.\n")
    except (ValueError, KeyError, TypeError):
        parser.exit(1, "The saved connection or the YouTube API response was incomplete.\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
