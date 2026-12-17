# Edit decision list

Use a user-provided timestamped SRT, VTT, or Whisper JSON transcript. Ask for it if missing. Run `python scripts/deadair.py transcript.srt --json`. Add `--floor 0.35` if the creator asks for a tighter pause threshold.

Return timecoded cuts for dead air, filler-only cues, and likely retakes. Trim pauses from the middle so natural breaths remain. Flag intentional silence, demonstrations, or reaction beats for review before applying cuts. Describe the estimated runtime as transcript-based.

If Python is unavailable, use the timestamps to propose manual cuts. For an untimed transcript, flag wording to cut and ask for a timed version before producing an edit decision list.
