# V42 · Animation and voice tool trial

V42 tries nine outside tools against how VideoStar works today and keeps working proofs of the three that fit. It does not change any earlier version.

The question for each tool: can VideoStar use it, may a paid product use it, and what would adopting it cost?

## Comparison

Licences were read from each package's own files on npm or PyPI (versions as of 2026-12-18), not from summaries.

| Tool | Version read | Licence, and commercial use | Fit with VideoStar | Cost to adopt |
|---|---|---|---|---|
| **Lottie** (lottie-web) | 5.13.0 | MIT. Commercial use allowed. | **High.** Plays inside a V40 scene and seeks frame by frame on the virtual clock. Proof below. | Small: one npm dependency and one route in V40's renderer. |
| **HyperFrames** | 0.10.46 | Apache-2.0. Commercial use allowed. Its default animation library, GSAP 3.15.1, is free for commercial use but not open source and forbids use in no-code visual builders that compete with Webflow, so this trial uses the browser's Web Animations instead. The CLI sends usage telemetry unless `DO_NOT_TRACK=1`. | **High.** Same model as V40: HTML in headless Chromium, frame by frame. Good for 2D text and caption cards. Proof below. | Small: a dev dependency; Node 22.19 or newer and FFmpeg, which VideoStar already needs. |
| **Kokoro** voice (kokoro-onnx + Kokoro-82M) | 0.6.1, weights v1.0 | Code MIT, weights Apache-2.0. Its text-to-phoneme step (phonemizer and espeak-ng) is GPL-3.0, so keep narration a separate optional tool and do not bundle it into anything sold. | **High** for narration. 54 voices in 8 languages (no Hebrew). Runs on CPU about three times faster than real time. Proof below. | Small: two pip packages and a 354 MB model download outside Git. |
| **Voicebox** | README read | App code MIT, but its distributed binaries bundle GPL-3.0 parts. One of its engines (OmniVoice) is non-commercial only. | Medium. A desktop studio with a local HTTP API that wraps Kokoro and other engines. | Not run here: it is a desktop app aimed at a GPU. Kokoro above is the same voice without the app. |
| **two.js** | 0.8.26 | MIT. | Medium. A 2D drawing library that could run inside a scene. | Not tried. |
| **Konva** | 10.14.0 | MIT. | Medium. A 2D canvas library; same as two.js. | Not tried. |
| **gifenc** | 1.0.3 | MIT. | Low. FFmpeg already makes GIFs, and HyperFrames has `--format gif`. | Not tried. |
| **Manim** (Community) | 0.22.1 | MIT. | Low to medium. A separate Python renderer for maths explainers with heavy native dependencies (cairo, Pango, OpenGL, SciPy). | Large: a second renderer beside V40. Not tried. |
| **Motion Canvas** | 3.17.2 | MIT. | Low. Built around its own editor; headless rendering is not its main path. | Large. Not tried. |
| **Remotion** | 4.0.550 | Own "Remotion License": free for individuals, companies with up to 3 employees, non-profits and evaluation, including commercial videos. Bigger companies need a paid Company License. Selling a modified copy of Remotion itself is never allowed. The licence says it will change slightly in Remotion 5.0. | Low. It means rewriting scenes in React and replacing V40's renderer. | Large. Not tried. |

## The three proofs

Everything below was run on 2026-12-18 in a Linux container with Node 22.23.5, FFmpeg 6.1.1, Python 3.13, Playwright 1.63.0 and Chromium 158 (software WebGL).

### 1. Lottie inside a V40 scene

- `lottie/make_badge.py` writes a small hand-made animation, `lottie/check-badge.json` (2.5 s: a disc grows, turns from red to green, then a white tick draws in).
- `lottie/lottie_badge.js` is a V40 scene that loads the lottie-web player and calls `goToAndStop` on every frame, so the animation follows VideoStar's virtual clock and not the wall clock.
- Rendered with **V40's own renderer** (`versions/V40/studio/renderer.mjs` from PR #32): 75 frames at 540×960 in about 3.5 s. Two runs gave 75 of 75 identical frames and byte-identical telemetry. The caption showed up in the telemetry's overlay boxes, so V40's text checks see it. `python -m studio watch` found no pops and no cadence breaks.
- V40 is not on main yet, so `render_scene.mjs` is a small stand-in with the same job contract. The tests use V40's renderer when `../V40` exists and the stand-in otherwise.

To adopt it in V40: add `lottie-web` to V40's `package.json` and a `/lottie/` route to `ROUTES` in `studio/render.py`. This trial does not change V40.

### 2. HyperFrames caption card

- `hyperframes/caption-card/index.html` is a 4-second 1080×1920 card: a bar, two lines of text that slide in, and three lights that pop in red and turn green. The two lines are variables, so one file makes many cards.
- No GSAP: it uses the browser's own Web Animations, which HyperFrames also seeks frame by frame.
- Full size rendered in 5.5 s. Two renders gave identical frames. `hyperframes lint` reports no errors or warnings.

```bash
cd hyperframes/caption-card
DO_NOT_TRACK=1 npx hyperframes render -o card.mp4 --fps 30
DO_NOT_TRACK=1 npx hyperframes render -o card2.mp4 --fps 30 --variables '{"line1":"Ready?","line2":"Then go."}'
```

Set `HYPERFRAMES_BROWSER_PATH` if HyperFrames cannot find Chromium.

### 3. Kokoro narration on a cue sheet

- `narrate.py` reads a cue sheet (`cues-holdshort.json`: three short lines at set times), speaks each line with Kokoro, places it at its start time, and reports any line that would run into the next one or past the end.
- It then levels the track to -16 LUFS with a true-peak limit of -1.5 dBTP and can mux it onto a video.
- Measured: the three lines took 0.96, 0.96 and 0.85 s and all fit; the track came out at -15.9 LUFS and -1.5 dBTP. Two runs gave byte-identical audio.

```bash
python -m pip install -r requirements-voice.txt
# kokoro-v1.0.onnx and voices-v1.0.bin from the "model-files-v1.0" release of github.com/thewh1teagle/kokoro-onnx
export KOKORO_MODEL=/path/kokoro-v1.0.onnx KOKORO_VOICES=/path/voices-v1.0.bin
python narrate.py cues-holdshort.json work/voice.wav --video card.mp4 --mux work/voiced.mp4
```

## Tests

```bash
npm ci
python -m unittest -v
```

14 tests. Results on 2026-12-18:

- Beside V40 (PR #32's folder): 14 of 14 passed.
- On main, without V40: 13 passed and 1 skipped (the caption-overlay check needs V40's `library/vs.js`).

The render tests need FFmpeg, Playwright with a Chromium (`VS_CHROMIUM`, and `NODE_PATH` if Playwright is installed globally), and `npm ci` in this folder. The narration test needs `requirements-voice.txt` and the Kokoro model files. Each test skips itself when its tools are missing.

## What this trial did not check

- Nobody listened to the narration, and it was not transcribed, because the speech-recognition model could not be downloaded here. Timing and loudness were measured; how the voice sounds was not.
- Voicebox, Remotion, Motion Canvas, Manim, two.js, Konva and gifenc were judged from their licences and documentation only.
- The caption card does not pin its font, so the text uses whatever sans font the machine has.
- Chromium here came from the `@sparticuz/chromium` npm package because the usual browser download was blocked. Results on another Chromium build may differ in small pixel details.
- None of this is legal advice. The licence notes say what each file says.

Rendered video, audio, model files and `work/` stay out of Git (see `.gitignore`).
