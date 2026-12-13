# VideoStar V33 · One brief, three stories

> A small act of kindness helps a stranger get home.

A lost calf is guided out of a trench in **Beacon**. A mechanic gives a pilot his power cell in **Spare**. A hungry frog becomes a bridge in **Shortcut**. **Heart** revises Spare after screening. The [screening notes](REVIEW.md) explain why. See the [directing guide](DIRECTOR.md) and [research](RESEARCH.md).

This is an agent-directed production workflow. An agent interprets the brief, writes treatments and chooses the revision. The local tools bind each treatment to its brief, reject several kinds of repetition, synthesize narration and sound, stage a 3D scene, render it and verify the deliverables. The CLI alone cannot invent a complete film from arbitrary text. Plans can combine existing rigs, assemble new props, set performance curves and direct new shots without adding a renderer for each story.

## Local setup

Use Linux, Python 3.12 in a virtual environment, OpenGL 3.3 with headless EGL, FFmpeg with libx264 and AAC, ffprobe, curl and sha256sum. The tested Blender version for optional export is 4.3.2. Run from V33 beside V28 on main. V28 supplies phonemization and pinned speech downloads. No V29–32 code is required.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
python -m unittest -v
python studio.py slate Beacon Spare Shortcut
python studio.py proof Beacon Spare Shortcut Heart
# Review the JPEG sheets, timing and scripts before starting the masters.
python studio.py render Beacon Spare Shortcut Heart
python studio.py check Heart
python studio.py blend Heart
```

Production after setup is local. Work on one job at a time per checkout because scripts.json is shared. Leave Python assertions enabled. Proof writes a fingerprint of the plan, audio, assets and key production files. Repeat proof after edits. Render produces 12 seconds at 1080 × 1920 and 24 fps, 48 kHz stereo, separate captions, a linked OpenTimelineIO edit, a decoded sheet and console transcription. Keep the MP4 beside its OTIO. For a narration-only change to an existing cut, run python plan.py then bash remix.sh Shortcut to regenerate sound and copy the picture stream. This low-level command assumes the picture and edit are unchanged.

## Direct a new brief

```bash
python studio.py new Harbor --prompt "A promise brings two friends back together."
# A directing agent follows DIRECTOR.md and authors Harbor_A.json, Harbor_B.json
# and Harbor_C.json in work/briefs/Harbor/plans with the printed brief hash.
python studio.py slate Harbor_A Harbor_B Harbor_C --project Harbor
python studio.py proof Harbor_A Harbor_B Harbor_C --project Harbor
python studio.py render Harbor_A Harbor_B Harbor_C --project Harbor
```

Use unique production names beginning with the project name and underscore. Keep the original as a separate cut when revising. The included tests use the bundled plans.

## Handoff

Movies use rasterized mesh geometry, an HDR reflection map, shadow map, procedural materials and a background focus pass. Blender uses separately lit rigid bone hierarchies with sampled transforms and a keyed camera. Its materials, sky and depth treatment differ. The scene is silent. Align the mix at frame 1. Run bash armature.sh Heart --still for a six-sample Cycles lighting check at frame 185.

The optional comparison uses the Hush, June and Wick V32 movies in ../V32. Set FONT_DIR to a folder containing inter/Inter_700Bold.ttf and run bash render-check.sh with FFmpeg drawtext available. Keep all movies, sound, generated assets, Blender scenes and packages outside GitHub.
