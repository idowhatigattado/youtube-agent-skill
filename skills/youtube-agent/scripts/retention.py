#!/usr/bin/env python3
"""retention.py - read a YouTube Studio audience-retention export and find the leaks.

    python3 retention.py retention.csv
    python3 retention.py retention.csv --axis percent --duration 600
    python3 retention.py retention.csv --transcript transcript.srt   # names what was said at each drop
    python3 retention.py retention.csv --json

Get the file from Studio: Analytics -> a video -> Engagement -> the audience-retention chart ->
the download icon -> "Audience retention". Two columns, a position (percent or seconds) and a
percentage still watching.

It reports three things, because they are three different problems with three different fixes:
  HOOK LEAK    what you lost in the first 30 seconds
  CLIFFS       single steep drops - a specific moment people left at
  SLIDE        the steady bleed rate across the flat middle

With --transcript it prints what you were saying at each cliff, which is the only version of this
report you can act on without scrubbing the video yourself.
"""
import argparse
import csv
import json
import math
import re
from pathlib import Path

from deadair import load as load_cues

def load_csv(path):
    rows = []
    axis = None
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        reader = csv.reader(fh)
        for r in reader:
            if not r:
                continue
            if not rows and axis is None:
                heading = r[0].strip().lower()
                if re.search(r"^%$|\b(percent|percentage|pct)\b|\(%\)", heading):
                    axis = "percent"
                elif re.search(r"\b(seconds?|secs?)\b|\(s\)", heading):
                    axis = "seconds"
            nums = []
            for c in r:
                c = c.strip().replace("%", "").replace(",", "")
                try: nums.append(float(c))
                except ValueError: nums.append(None)
            vals = [n for n in nums if n is not None]
            if len(vals) >= 2 and all(math.isfinite(value) for value in vals[:2]):
                rows.append((vals[0], vals[1]))
    return rows, axis

def main():
    parser = argparse.ArgumentParser(description="Analyze a YouTube audience-retention CSV.")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--axis", choices=("seconds", "percent"),
                        help="Units of the position column when its header is ambiguous")
    parser.add_argument("--duration", type=float, help="Video duration in seconds")
    parser.add_argument("--transcript", type=Path, help="Timestamped transcript")
    parser.add_argument("--json", action="store_true", help="Print machine-readable results")
    args = parser.parse_args()
    if not args.csv.is_file():
        parser.error(f"CSV file does not exist: {args.csv}")
    if args.transcript is not None and not args.transcript.is_file():
        parser.error(f"Transcript file does not exist: {args.transcript}")
    dur = args.duration
    if dur is not None and (not math.isfinite(dur) or dur <= 0):
        parser.error("--duration must be a positive number of seconds")

    rows, header_axis = load_csv(args.csv)
    if len(rows) < 8:
        parser.error("could not read at least 8 data points from the CSV")
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    axis = args.axis or header_axis
    if axis is None:
        if max(xs) <= 100:
            parser.error("position units are ambiguous. Pass --axis seconds or --axis percent.")
        axis = "seconds"
    if axis == "percent" and any(not 0 <= x <= 100 for x in xs):
        parser.error("percent positions must be between 0 and 100")
    pct_axis = axis == "percent"
    def at(x): return (x / 100.0 * dur) if (pct_axis and dur) else x
    start = ys[0] or 100.0
    # HOOK: the first 30 seconds, or the first 10% when the axis is a percentage and we have no duration
    cutoff = 30.0 if not pct_axis else (30.0 / dur * 100 if dur else 10.0)
    hook_end = min((y for x, y in rows if x <= cutoff), default=start)
    hook_leak = start - hook_end
    drops = []
    for i in range(1, len(rows)):
        d = ys[i - 1] - ys[i]
        span = xs[i] - xs[i - 1] or 1
        drops.append((d / span, xs[i - 1], xs[i], d))
    drops.sort(reverse=True)
    cliffs = [{"from": round(a1, 2), "to": round(b1, 2), "lost": round(d, 2),
               "at_seconds": round(at(a1), 1) if (not pct_axis or dur) else None}
              for _, a1, b1, d in drops[:5] if d > 0.8]
    mid = [d for d, x0, _, _ in [(r[0], r[1], r[2], r[3]) for r in drops] if x0 > cutoff]
    slide = sum(mid) / len(mid) if mid else 0
    said = {}
    if args.transcript is not None:
        cues = load_cues(args.transcript)
        for c in cliffs:
            if c["at_seconds"] is None: continue
            t = c["at_seconds"]
            near = [q[2] for q in cues if q[0] <= t + 4 and q[1] >= t - 4]
            said[str(c["from"])] = " ".join(near)[:140]
    hook_window = "first 10% (duration unavailable)" if pct_axis and dur is None else "first 30 seconds"
    out = {"points": len(rows), "axis": axis, "hook_window": hook_window,
           "start": start, "hook_leak": round(hook_leak, 2),
           "end": ys[-1], "cliffs": cliffs, "slide_per_unit": round(slide, 3), "said": said}
    if args.json: print(json.dumps(out, indent=1)); return
    print(f"\n  {args.csv}   {len(rows)} points   {ys[0]:.1f}% -> {ys[-1]:.1f}%\n")
    verdict = "healthy" if hook_leak < 25 else "leaking" if hook_leak < 40 else "severe"
    print(f"  HOOK LEAK   {hook_leak:.1f}% lost in the {hook_window}   [{verdict}]")
    print(f"              under 25 is healthy for this length. Fix the first line before anything else.\n")
    print("  CLIFFS      the moments people actually left")
    for c in cliffs:
        where = f"{c['at_seconds']:.0f}s" if c["at_seconds"] is not None else f"{c['from']}% of video"
        print(f"    -{c['lost']:5.1f}%  at {where:>8}" + (f"   \"{said.get(str(c['from']),'')}\"" if said else ""))
    if not cliffs: print("    none steeper than 0.8% - the loss is all slide, not moments")
    print(f"\n  SLIDE       {slide:.3f}% per unit across the middle")
    print( "              a flat slide is pacing, not content. Cut the middle, do not rewrite it.\n")

if __name__ == "__main__":
    main()
