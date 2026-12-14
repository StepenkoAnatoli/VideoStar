# VideoStar V32 · Two performers, one decision

A local studio for original 12-second vertical dialogue shorts. Give it a pair of characters, a location, a prop and optionally four quoted lines. It plans a short exchange, synthesizes two voices, animates mouths and listening reactions, walks the lead into the scene and stages a shared action. See [the direction guide](DIRECTOR.md), [research](RESEARCH.md) and [screening notes](REVIEW.md).

## Setup

Run from V32 alongside V28 on main. Use an isolated Python 3.12 environment on Linux, Mesa EGL with OpenGL 3.3, FFmpeg and ffprobe with libx264 and AAC, curl and sha256sum. Install Blender 4.3 for the optional armature export.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
python -m unittest -v
```

The asset and model downloads have hash checks. V28 supplies English phonemization. The ONNX graph is extended in memory for alignment. Use the pinned model file because a different export can have different internal tensor names. All production work after setup is local.

## Direct from one sentence

```bash
python studio.py proof Crossing --prompt 'A rabbit and a bear share a lantern in the forest. "You dropped this." "Is it still warm?" "Feel the handle." "Come with me." First nods at 6.4 seconds.'
# Inspect Crossing.jpg and scripts.json, then make any changes in plans/Crossing.json.
python studio.py render Crossing
python studio.py blend Crossing
```

After edits repeat proof without --prompt. The proof includes local voice generation, body and speech checks, and twelve preview frames. The render stage checks the plan, input audio, timings, source and asset fingerprint. It writes a portrait MP4, separate SRT, OTIO reference edit, contact sheet and an independent speech transcript to the console. Run python studio.py check Crossing to repeat decode and transcription. Preserve the MP4 alongside the OTIO file. The edit links the mixed track and four shots in the movie.

Use Wick, June, Hush or Together as the name without --prompt to make the included films. Work on one project at a time in each folder because scripts.json is shared. New names preserve previous cuts. Keep assertions on during QA.

## Editable animation

After proof, blend creates a silent Blender scene with two bone trees, weighted elbows and knees, articulated eyes and mouths, stage, animated props and camera. Use bash armature.sh Together --still for a separate Cycles lighting check at frame 225. The three-dimensional poses and camera are keyed on every frame. Blender and the movie have different materials, background treatment and lighting. The Blender scene has no attached speech. Align the soundtrack from the master at frame 1.

For the optional comparison, place the three V31 masters named in compare.py in ../V31, set FONT_DIR to a folder containing inter/Inter_700Bold.ttf, then run bash render-check.sh. No V31 code dependency. Never publish generated models, audio, renders or archives with the source.
