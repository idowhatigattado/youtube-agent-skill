# YouTube Agent for ChatGPT and Codex

A portable Agent Skill adapted from [Jake Schincariol's YouTube agent skill](https://github.com/Jakeschincariol/youtube-agent-skill). It includes eleven workflows for scripts, title and thumbnail packaging, edits, comments, planning, public video research, retention, Shorts, SEO, chapters, and channel audits.

## ChatGPT

Download the ZIP that matches the upload option available in your workspace. [Downloads](https://github.com/idowhatigattado/youtube-agent-skill/releases/latest)

- **Plugins → Add ZIP file** — Upload `youtube-agent-plugin.zip` on ChatGPT web. [Plugin import instructions](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt)
- **Plugins → Skills → Add → Upload from your computer** — Upload `youtube-agent-skill.zip`. [Skill upload instructions](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

Start a new chat and ask for a YouTube task, such as “Draft five hooks and a spoken script for a video about making sourdough on a weeknight.” You can also attach a timestamped transcript and ask for chapters or Shorts candidates. Workspaces may restrict which import options are available. The six helper scripts use the standard library and require Python 3 in the execution environment. The skill includes a fallback for surfaces without Python access.

## Codex

To install the plugin in Codex from the repository root, run:

```powershell
codex plugin marketplace add (Get-Location).Path
codex plugin add youtube-agent@youtube-agent-local
```

You can also copy the whole [`skills/youtube-agent`](skills/youtube-agent/) directory to `.agents/skills/` in your project or to `~/.agents/skills/` for your user account. Start a new Codex chat and select YouTube Agent or ask for a relevant YouTube task. [Codex skill locations](https://learn.chatgpt.com/docs/build-skills)

## Connect your own channel in Codex on Windows

The local connection reads uploads, non-monetary channel analytics, and per-video retention through Google's APIs. The authorization is saved in Windows Credential Manager. The ChatGPT browser version uses public pages and uploaded files.

1. In [Google Auth Platform Personal mode](https://console.cloud.google.com/auth/overview/personal), use the Google account that manages the YouTube channel. Create a **Desktop app** client and download its JSON to a private folder. [Google's Personal mode setup](https://support.google.com/cloud/answer/15544987#personal_mode)
2. Enable [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) and [YouTube Analytics API](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com) in the same Cloud project.
3. Open PowerShell at the repository root and set up the optional connection dependencies:

   ```powershell
   $channelVenv = Join-Path $env:LOCALAPPDATA 'YouTubeAgent/venv'
   python -m venv $channelVenv
   $channelPython = Join-Path $channelVenv 'Scripts/python.exe'
   & $channelPython -m pip install -r 'skills/youtube-agent/scripts/channel-requirements.txt'
   ```

4. Run the connection helper with the path to the JSON and your YouTube handle. Review Google's permissions and choose the matching channel.

   ```powershell
   & $channelPython 'skills/youtube-agent/scripts/channel_access.py' connect --client 'C:\path\to\google-client.json' --handle '@YourHandle'
   & $channelPython 'skills/youtube-agent/scripts/channel_access.py' status
   ```

5. Ask YouTube Agent in Codex to audit your connected channel. To clear the local grant, run the helper with `forget`. To revoke consent at Google, remove the app from [Google Account connections](https://myaccount.google.com/connections).

## Inputs

Use public listings for research. For your own channel, connect through Google on Windows or provide analytics and transcripts you want analyzed. The skill returns drafts and reports for you to review and apply. If you want a consistent style, attach a short voice sample or fill in the [creator voice template](skills/youtube-agent/assets/voice.md).

For retention CSVs, use `--axis seconds` or `--axis percent` when the column is ambiguous. Supply the video duration in seconds if you want drop timestamps converted from percent positions. Hook scores measure wording heuristics and channel outliers depend on the videos sampled.

## License

[MIT](LICENSE).
