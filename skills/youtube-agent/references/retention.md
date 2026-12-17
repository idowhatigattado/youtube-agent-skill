# Retention analysis

Use [Google's retention report](channel-access.md) for the user's connected channel or an audience-retention CSV supplied by the user, with the position column first and percent still watching second. A timestamped transcript lets you show what was being said at a drop.

Run `python scripts/retention.py retention.csv --json`. Use `--axis seconds` for a seconds-based export or `--axis percent --duration SECONDS` for a percentage-based export. Supply the axis if the file leaves it ambiguous. Add `--transcript transcript.srt` when available. With a percentage axis and no duration, report drops by percentage position and describe the opening calculation as a first-10%-of-video proxy.

Identify the biggest measured issue among opening loss, sudden drops, and the gradual middle decline. Give one specific change to test. Use transcript evidence to form a hypothesis and call out uncertainty about the cause. If Python is unavailable, interpret readable points from the chart or CSV and label estimates.
