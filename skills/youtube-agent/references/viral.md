# Public video outliers

Use public YouTube listings or a list supplied by the user. Collect comparable uploads within a similar format and time window. Capture each video's channel, title, observed view count, and URL. Skip entries with missing views. Gather at least four videos with reported views per channel.

Save the rows as a JSON array with `channel`, `title`, `views`, and `url` fields. Use `python scripts/swipe.py collected.json --min 2.0 --json`. If Python is unavailable and the sample is manageable, calculate each video's views divided by the median for its sampled channel. Identify channels with too few comparable videos.

Return up to five outliers and link each video. Report its view multiple, sample coverage, and apparent hook formula from [the formula library](hooks.json). Describe the shared structure and one adaptation for the creator. The sample supports relative comparisons. A title pattern alone cannot establish why a video performed.
