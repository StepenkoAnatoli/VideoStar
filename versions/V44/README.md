# V44 · Clip cutter, particle effects and a posting calendar

Three tools for getting short videos out of VideoStar:

1. **`clips.py`** cuts a long recording into short vertical clips. It picks the strongest moments offline, writes them as a cut plan you can read and edit, and reframes each clip to 9:16.
2. **`effects.py`** draws particle effects (sparks, fire, a magic ring, confetti) whose settings move along keyframes, and lays them over a video.
3. **`publish.py`** gives each clip a posting slot per platform, checks it against that platform's limits and writes a calendar file. It posts nothing.

V44 runs from its own folder and needs Python 3.11+, NumPy and FFmpeg with ffprobe and libx264. It uses no code from other versions.

```bash
cd versions/V44
python -m pip install -r requirements.txt
python -m unittest -v
```

## Where the ideas come from

| Find | Licence (read on the project's own page, 2026-12-18) | What V44 does with it |
|---|---|---|
| [AutoClip](https://github.com/zhouxiaoka/autoclip) | MIT | Idea: transcript → strongest moments → cut plan → FFmpeg. AutoClip asks a language model; `clips.py` scores offline and also accepts a hand-written plan. No AutoClip code. |
| [Effekseer](https://github.com/effekseer/Effekseer) | MIT | Idea: effects built from emitters with life, speed, spread, gravity and colour over life. Written in NumPy here. No Effekseer code or effect files. |
| [Theatre.js](https://github.com/theatre-js/theatre) | `@theatre/core` Apache-2.0; `@theatre/studio` AGPL-3.0 | Idea: any value animated by keyframes with easing. A scene is a small JSON sequence. No Theatre.js code. |
| [Postiz](https://github.com/gitroomhq/postiz-app) | AGPL-3.0 | Idea only: one calendar for every platform. `publish.py` is our own and writes a standard `.ics` file. |

## 1. Cut a long recording into clips

```bash
python clips.py plan talk.mp4 --transcript talk.srt -n 3 --min 15 --max 60 -o work/plan.json
python clips.py check talk.mp4 work/plan.json
python clips.py render talk.mp4 work/plan.json work/clips --transcript talk.srt --fill blur
```

- **Cut points** are the start and end of the video, every transcript sentence end, the middle of every pause and every scene change. With a transcript, a clip starts at the start of a sentence.
- **Score** adds up loudness against the whole video, the share of non-quiet audio, words per second, `--keyword` hits and a bonus for a loud first three seconds. Each part is written to the plan under `why`.
- **The best windows that don't overlap** win; ties go to the earlier one.
- **Hand-written plans** work too: any JSON with `"clips": [{"id": "intro", "start": 12.5, "end": 40}]`. `check` reports clips outside the video, overlaps, repeated or unsafe ids, and a plan made for a different file (by SHA-256).
- **`render`** writes `clipNN.mp4` at 1080×1920, 30 fps, H.264 with AAC loudness-normalised to −14 LUFS, plus `clipNN.srt` with the transcript lines shifted to the clip's own time and a `clips.json` index. `--fill blur` keeps the whole picture over a blurred copy; `--fill crop` fills the frame and cuts the sides.

The transcript is optional. Without one the plan uses pauses and scene changes only and has no titles.

## 2. Particle effects

```bash
python effects.py presets
python effects.py render examples/reveal.json work/fx.mov            # overlay with transparency
python effects.py apply work/clips/clip01.mp4 examples/reveal.json work/clip01-fx.mp4 --at 1.0
```

A scene lists emitters. Any of `x`, `y`, `rate`, `speed`, `spread`, `direction`, `size`, `gravity` and `opacity` can be a number or keyframes `[time, value, easing]`; positions are fractions of the frame, speeds are fractions of the short side per second. Other preset settings (`life`, `drag`, `burst`, `jitter`) take a number. Easings: `linear`, `hold`, `easeIn/Out/InOutQuad`, `easeIn/Out/InOutCubic`, `easeOutBack`, `easeInOutSine`.

```json
{"duration": 2.0, "seed": 7, "emitters": [
  {"preset": "sparks", "x": [[0, 0.2], [1.5, 0.8, "easeInOutCubic"]], "y": 0.62,
   "rate": [[0, 400], [1.4, 0, "linear"]]},
  {"preset": "magic", "start": 0.6, "x": 0.5, "y": 0.4}]}
```

`render` writes QuickTime Animation (`.mov`, ARGB) so any editor can lay it over a shot. `apply` renders at the video's own size and frame rate and overlays it from `--at` seconds. The same seed gives the same frames.

## 3. Posting calendar

```bash
python publish.py plan work/clips --start 2026-12-21 --time 18:00 --platform tiktok --platform shorts --hashtag videostar
# edit the captions in work/clips/posts.json, then
python publish.py check work/clips/posts.json
python publish.py calendar work/clips/posts.json      # work/clips/calendar.ics
```

Each clip gets one slot a day (or every `--every` days) per platform, in `--tz` (default Asia/Jerusalem). The checks are length, 9:16 shape, recommended size, caption length, title length (YouTube Shorts) and hashtag count. Import `calendar.ics` into any calendar app to get a reminder ten minutes before each post. Uploading stays manual.

The limits are in `platforms.json`. They come from one third-party guide (Socialync, last updated 2026-11-13), named in the file. Platforms change them, so check each platform's own help pages and edit the file when they change.

## Tests

`python -m unittest -v` here runs 30 tests: transcript reading, cut points, scoring, plan checks, keyframes and easings, repeatable particle frames, the overlay's alpha and frame count, overlay timing on a video, and the platform checks and calendar. 11 of them need FFmpeg and skip without it. The media tests build their own short test videos, so nothing large is stored in Git.

## Not checked

- The clip scoring was tried on generated test videos (tones, silences, a colour change) and a written transcript, not on a real talk. How good its picks are on real footage still needs a person to judge.
- The effects were judged by tests and one still frame, not watched by a person at full size.
- The platform limits come from one third-party guide.
