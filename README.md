# YouTube Agent for ChatGPT and Codex

A portable Agent Skill adapted from [Jake Schincariol's YouTube agent skill](https://github.com/Jakeschincariol/youtube-agent-skill). It includes eleven workflows for scripts, title and thumbnail packaging, edits, comments, planning, public video research, retention, Shorts, SEO, chapters, and channel audits.

## ChatGPT

Download the ZIP that matches the upload option available in your workspace. [Downloads](https://github.com/idowhatigattado/youtube-agent-skill/releases/latest)

- **Plugins → Add ZIP file** — Upload `youtube-agent-plugin.zip` on ChatGPT web. [Plugin import instructions](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt)
- **Plugins → Skills → Add → Upload from your computer** — Upload `youtube-agent-skill.zip`. [Skill upload instructions](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

Start a new chat and ask for a YouTube task, such as “Draft five hooks and a spoken script for a video about making sourdough on a weeknight.” You can also attach a timestamped transcript and ask for chapters or Shorts candidates. Workspaces may restrict which import options are available. The six helper scripts use the standard library and require Python 3 in the execution environment. The skill includes a fallback for surfaces without Python access.

## Codex

Copy the whole [`skills/youtube-agent`](skills/youtube-agent/) directory to `.agents/skills/` in your project or to `~/.agents/skills/` for your user account. Start a new Codex chat and invoke `$youtube-agent` or ask for a relevant YouTube task. [Codex skill locations](https://learn.chatgpt.com/docs/build-skills)

## Inputs

Use public listings for research and provide any private analytics or transcripts you want analyzed. The skill returns drafts and reports for you to review and apply. If you want a consistent style, attach a short voice sample or fill in the [creator voice template](skills/youtube-agent/assets/voice.md).

For retention CSVs, use `--axis seconds` or `--axis percent` when the column is ambiguous. Supply the video duration in seconds if you want drop timestamps converted from percent positions. Hook scores measure wording heuristics and channel outliers depend on the videos sampled.

## License

[MIT](LICENSE).
