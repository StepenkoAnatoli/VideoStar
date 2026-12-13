# VideoStar V30 · From a brief to a moving product

Give the agent the [direction workflow](DIRECTOR.md) and a single objective. Example request

> Make a quiet portrait commercial for a bedside light. Show how it wakes someone up. Let the object tell the story with the sound muted. Compare three treatments, make the strongest one clearer and keep the media private.

The agent writes the script and production plan. V30 builds 3D geometry, animates the product and camera, creates local voice, music, sound effects and captions, then checks the exported file. The shot engine renders all 576 frames directly at 1080 × 1920. It uses headless OpenGL. An independent Blender Cycles lighting study takes one pose from the revised film. See [research](RESEARCH.md) and [results](REVIEW.md).

## Setup

Run in V30 alongside the V28 folder on main. Tested on Linux with Python 3.12, Mesa EGL and OpenGL 3.3, FFmpeg and ffprobe with H.264, AAC and drawtext, curl and sha256sum. Blender 4.3 is optional for the lighting study. Set up a virtual environment first.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
export FONT_DIR="$HOME/fonts"
python -m unittest -v
```

Use static TrueType files from [Expo Google Fonts](https://github.com/expo/google-fonts) with these paths below FONT_DIR. Keep each font's license with the local copy.

- cormorant-garamond/CormorantGaramond_700Bold.ttf
- dm-mono/DMMono_400Regular.ttf
- manrope/Manrope_700Bold.ttf
- space-grotesk/SpaceGrotesk_700Bold.ttf
- inter/Inter_700Bold.ttf for comparisons

## Render

```bash
python studio.py proof FirstLight
# Inspect FirstLight-proof.jpg at phone size.
python studio.py render FirstLight
python studio.py check FirstLight
```

Choose Dawn, Tide, Relay, FirstLight or Bottle. For a new project copy Bottle.json or FirstLight.json under a fresh name like OrbitStudy.json and pass that path to both steps. The proof is a dozen frames. The render command checks the plan, visual code and asset hashes against the proof. Check fonts separately. Work serially in a folder since scripts.json is shared. Reusing a project name replaces its outputs. Keep Python assertions enabled for QA.

The export includes a portrait MP4, SRT captions, an OTIO reference timeline with six picture segments and a linked stereo mix, and a contact sheet decoded from the MP4. Keep the movie beside the timeline. Titles are burned in. To compare, put Wild-V29.mp4, Holdshort-V29.mp4 and Review-V29.mp4 in a sibling V29 directory and run python compare.py after the four main cuts. No V29 code dependency.

## Rebuild the Blender lighting study

```bash
python plan.py
python hero.py
blender -b --factory-startup --python-exit-code 1 -P cycles.py
```

This exports geometry and camera at 16.5 seconds and rebuilds materials under two soft lights. Dawn.blend is a packed static scene. The 24-sample study is for evaluating light and finish. Increase sampling for print. Assets, speech weights, generated scenes and outputs stay local.
