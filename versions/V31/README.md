# VideoStar V31 · Character shorts

Turn a sentence into a 12-second vertical short with a 23-bone puppet, original set, camera, English narration, Foley, music, SRT and a linked OTIO edit. [Direct a new story](DIRECTOR.md), [inspect the research](RESEARCH.md) or [review the screening notes](REVIEW.md).

The local interpreter is a controlled vocabulary. The agent can author additional gestures, joint curves, flight paths, voice beats and camera moves in JSON. No external inference provider is required.

## Setup

Run inside V31 alongside V28 on main. Tested with Python 3.12, Linux Mesa EGL, OpenGL 3.3, FFmpeg, ffprobe, curl, sha256sum and Blender 4.3.2. Use an isolated environment. The voice setup downloads the V28 pinned models. The environment setup downloads two Poly Haven assets and verifies their hashes.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
python -m unittest -v
```

## Make a short

```bash
python studio.py proof Winter --prompt "A sleepy silver fox named Nia in a violet coat catches a falling star in the snowy forest, nods at 6 seconds and waves at 11 seconds."
# Read scripts.json and inspect Winter.jpg. Edit plans/Winter.json if needed.
python studio.py proof Winter
python studio.py render Winter
python studio.py blend Winter
```

The first call creates a local plan. Use a fresh name for each new film. After editing a plan, run proof again. The renderer checks the current visual source, plan and assets against the proof fingerprint. Work serially within a single folder because the compiled scripts file is shared. A rerun replaces the named outputs. Keep Python assertions on for QA.

For the included entries, run proof and render with North, Pollen, Brass or Goodnight. Orbit demonstrates custom keyframes and was tested as a proof. To inspect an existing movie run `python studio.py check Goodnight`. For a separate lighting study run `bash armature.sh Goodnight --still` after proof. Blender saves a silent, editable animation, plus a Cycles still at frame 121 with that flag. Animation is keyed on every frame. Use pose mode to adjust a joint and its descendants.

The portrait films render in headless OpenGL at 1080 × 1920, 24 fps. The Blender reconstruction shares the motion and camera. Its Principled materials, environment and lighting differ from the movie. The timeline references four picture ranges and one stereo mix in the exported master. Keep the MP4 beside its OTIO file.

Optional comparison requires FirstLight-V30.mp4, Tide-V30.mp4 and Relay-V30.mp4 in a sibling V30 folder. Set FONT_DIR to a folder containing inter/Inter_700Bold.ttf and run python compare.py after the four main renders. No V30 source dependency. Keep models, generated outputs, audio and archives outside version control.
