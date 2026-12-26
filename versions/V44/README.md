# V44 · Clip cutter, particle effects and a posting calendar

Three tools for getting short videos out of VideoStar:

1. **`clips.py`** cuts a long recording into short vertical clips. It picks the strongest moments offline, writes them as a cut plan you can read and edit, and reframes each clip to 9:16.
2. **`effects.py`** draws particle effects (sparks, fire, a magic ring, confetti) whose settings move along keyframes, and lays them over a video.
3. **`publish.py`** gives each clip a posting slot per platform, checks it against that platform's limits and writes a calendar file. It posts nothing.

V44 runs from its own folder and needs Python 3.11+, NumPy and FFmpeg with ffprobe. It uses no code from other versions. FFmpeg is a separate program that you install; V44 runs it and does not bundle or link it. See [Licences of what V44 runs on](#licences-of-what-v44-runs-on) before shipping V44 inside anything you sell.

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

- **Cut points** are the start and end of the video, every transcript sentence end, the middle of every pause and every scene change. With a transcript, only points between sentences count, so a clip never starts or ends mid-sentence. If no clip of the asked length fits between sentences, `plan` stops and says so. Without a transcript, when no cut point fits, it uses fixed windows of at least `--min` seconds, and stops with a message when the picture is shorter than that. Sentence ends include `。！？`, `؟` and `۔`, and invisible direction marks are ignored, so Chinese, Japanese, Arabic and Urdu transcripts are cut between sentences too. Words per second and `--keyword` still count words separated by spaces, so they don't yet work well for Chinese or Japanese.
- **Score** adds up loudness against the whole video, the share of non-quiet audio, words per second, `--keyword` hits and a bonus for a loud first three seconds. Each part is written to the plan under `why`.
- **The best windows that don't overlap** win; ties go to the earlier one.
- **Hand-written plans** work too: any JSON with `"clips": [{"id": "intro", "start": 12.5, "end": 40}]`. `check` reports clips that are not objects, clips outside the picture (from where the video stream starts to where it ends on the file's timeline, so an audio-only head or tail can't be cut), start and end that aren't plain numbers, overlaps, ids that are not text, unsafe ids, ids used twice (also ignoring case, and counting a clip without an id as `clipNN` from its place, as `render` names it), and a plan made for a different file (by SHA-256). Plans are written as strict JSON (no `NaN`).
- **`render`** writes `clipNN.mp4` at 1080×1920, 30 fps, H.264 with AAC loudness-normalised to −14 LUFS, (`--vcodec mpeg4` or `--vcodec libopenh264` for another encoder), plus `clipNN.srt` with the transcript lines shifted to the clip's own time and a `clips.json` index (each clip says `"audio": true` or `false`; it is false when the source has no sound there). `--fill blur` keeps the whole picture over a blurred copy; `--fill crop` fills the frame and cuts the sides. Footage with non-square pixels (anamorphic) is turned into square pixels at its display shape first.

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

`render` writes QuickTime Animation (`.mov`, ARGB) so any editor can lay it over a shot. `apply` renders at the video's own size and frame rate and overlays it from `--at` seconds; its temporary overlay is removed afterwards, also when FFmpeg fails, and it is drawn at the size the video plays at (a phone clip with rotation metadata gets a portrait overlay). `--vcodec` works as in `clips.py`. At a keyframe's own time a track has that keyframe's value, also after a `hold`. The same seed gives the same frames.

## 3. Posting calendar

```bash
python publish.py plan work/clips --start 2026-12-21 --time 18:00 --platform tiktok --platform shorts --hashtag videostar
# edit the captions in work/clips/posts.json, then
python publish.py check work/clips/posts.json
python publish.py calendar work/clips/posts.json      # work/clips/calendar.ics
```

Each clip gets one slot a day (or every `--every` days) per platform, in `--tz` (default Asia/Jerusalem). On a day the clocks change, a time that doesn't exist moves forward by the jump (02:30 becomes 03:30) and a time that happens twice uses the first one; either way the post gets a `time_note` and `plan` prints it. The checks are length, 9:16 shape, recommended size, caption length, title length (YouTube Shorts) and hashtag count. Import `calendar.ics` into any calendar app to get a reminder ten minutes before each post. If you move a post and export again, importing the new file updates that event rather than adding a second one. When you edit a time by hand, either drop its offset (it is then read in the plan's time zone) or give the zone's own offset for that date; `calendar` refuses an offset from another season and a time the clocks skip; a UTC time (`Z`) is taken as written. `check` reads the clips beside `posts.json` when that folder has them, and reports a missing clip as a failure. Uploading stays manual.

The limits are in `platforms.json`. They come from one third-party guide (Socialync, last updated 2026-11-13), named in the file. Platforms change them, so check each platform's own help pages and edit the file when they change.

## Tests

`python -m unittest -v` here runs 66 tests: transcript reading, cut points that stay between sentences, scoring and rendering when the audio ends before the video or the video before the audio, and when the picture or the sound starts late, plan checks on bad shapes and clashing ids, keyframes and easings, repeatable particle frames, the overlay's alpha and frame count, overlay timing and temp clean-up, the LGPL encoder, the platform checks and calendar, and daylight-saving days in Asia/Jerusalem. 32 of them need FFmpeg and skip without it. The media tests build their own short test videos, so nothing large is stored in Git.

## Licences of what V44 runs on

V44's own code is new. It needs FFmpeg, which is LGPL or GPL depending on the build (even with `--vcodec libopenh264`, which changes only the encoder), so it falls outside the project's MIT/Apache/BSD-only rule.

**Owner's exception (2026-12-19):** the owner allows V44 to rely on an FFmpeg that the user installs themselves. The exception covers running a separately installed `ffmpeg` and `ffprobe` only: V44 must not bundle, ship or link an FFmpeg build, and no other copyleft dependency is covered.

Before V44 goes into anything you sell:

| Dependency | Licence | What that means here |
|---|---|---|
| FFmpeg | LGPL-2.1+, or GPL when built with GPL parts ([FFmpeg's licence page](https://ffmpeg.org/legal.html)) | V44 only runs a separately installed `ffmpeg`; it does not ship or link it. Don't bundle an FFmpeg binary in a sold package without a licensing plan, and check the exact build you would ship. |
| libx264 (the default `--vcodec`) | GPL-2.0+ (a commercial licence is sold separately) | Only used through FFmpeg. To avoid it, use `--vcodec mpeg4` (FFmpeg's own encoder) or `--vcodec libopenh264` (Cisco's BSD-licensed H.264, if your FFmpeg has it). |
| NumPy | BSD-3-Clause source | The PyPI wheels also carry bundled libraries (such as OpenBLAS and the gfortran runtime) under their own licences. `requirements.txt` is not pinned, so pin a version and audit that exact wheel before redistributing it. |

## Not checked

- The clip scoring was tried on generated test videos (tones, silences, a colour change) and a written transcript, not on a real talk. How good its picks are on real footage still needs a person to judge.
- The effects were judged by tests and one still frame, not watched by a person at full size.
- The platform limits come from one third-party guide.
