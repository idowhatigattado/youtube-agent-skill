# Chapters

Use a timestamped SRT, VTT, or Whisper JSON transcript. Run `python scripts/chapters.py transcript.srt --target 8 --json`. Review the proposed topic boundaries against the transcript and rewrite each draft heading as a short promise or clear topic. If Python is unavailable, identify section changes manually.

Return a copy-ready description block in ascending order. Check that it starts at 00:00, has at least three chapters, and each chapter including the last is at least ten seconds long. If the supplied material cannot support a valid list, explain what's missing. Use the total video runtime when available to validate the final chapter.
