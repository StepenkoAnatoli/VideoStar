# VideoStar V29 • A brief, a set and a cut

Start with [the directing workflow](DIRECTOR.md). Read the [Astra and repository research](RESEARCH.md) for evidence and the [review](REVIEW.md) for findings. All motion, voices, model files, renders, production assets and export bundles live outside this repository.

## What to ask the agent

> Read V29/DIRECTOR.md. Make a 24-second product commercial about a small object that tells you when the tide turns. Make its purpose clear without sound. Invent the object and the motion. Give it a brushed brass body. Show an intimate detail, reveal the mechanism and end with a human decision. Review the proof, render the film, inspect the decoded result and improve the weakest moment. Keep the media local.

The agent authors the plan. The renderer handles cameras, materials, motion, voice, editing, exports and technical checks. The recurring sets and the new assembly system have separate roles. A plain prompt to the command line alone supports only a small set of subjects. The agent can write an assembly for another story using data, without adding Blender code for that story.

## Setup

Tested on Linux with Python 3.12, Blender 4.3.2 CPU, FFmpeg with libx264, AAC and drawtext, ffprobe, g++ with OpenMP, curl and sha256sum. Run inside V29. Keep V28 alongside it for the pinned speech downloads and local voice renderer. Use an isolated Python environment and stable static font files.

```bash
python -m pip install -r requirements.txt
export FONT_DIR="$HOME/fonts"
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
python -m unittest -v
```

Under FONT_DIR install inter/Inter_700Bold.ttf, dm-mono/DMMono_400Regular.ttf, space-grotesk/SpaceGrotesk_700Bold.ttf and barlow-condensed/BarlowCondensed_700Bold.ttf. The [Expo font packages](https://github.com/expo/google-fonts) are a source for these families. Keep local licenses. The dependency set uses model weights checked against the V28 hashes. No paid provider or hosted inference is required.

## Run

```bash
python studio.py new demo.json --brief 'A macro opening for a duplicate invoice of $7,096'
python studio.py check demo.json
python studio.py proof demo.json
# Inspect the printed job folder and its plates/test.jpg
python studio.py produce demo.json
```

For a new assembly, run `python example.py` and inspect eclipse.json. Run check and proof with that file. To reproduce the three treatments and the revised winner, use field.json, cost.json, paper.json and revision.json in turn. The program prints a job path keyed by plan, asset and source contents. Each job contains its own copy of the plan and code, raw images, guided passes, mix, caption cues and local outputs. Preserve the same fonts and software in a cached job. Begin a fresh job if those inputs change.

- **proof** renders the first four camera positions and five later key images. Inspect contact, label clearance, direction of movement, lighting and the ending. Use a new job for each substantial revision.
- **produce** writes cut-V29.mp4, cut-V29.srt, cut-decoded.jpg and cut.otio. Run the independent transcription check from the job folder with `python listen.py cut` with VOICE_DIR set to the absolute path of the V29 models directory.
- **produce --master** requests 1080×1920 Cycles at 48 samples with all 576 frames rendered directly. This expensive configuration was not rendered here. Inspect the raw frames and adjust denoising for the target machine before release.
- **compare.py** is an optional evaluation edit using local V28 masters and the names Wild, Holdshort, Duplicate and Review for the V29 masters. Each segment is eight seconds. The right cut supplies audio.

## Quality boundaries

The delivered review cuts are 1080×1920, 24 fps. Type and effects are composed at delivery time. The base full-screen Cycles plates are 432×768 at three samples with 16 camera poses per four-second shot. DIS optical flow fills intermediate exposures within each shot. Fast inserts use 24 direct poses per second at the same plate size. The direct path bypasses flow. Slide, gear, press and rain motions are authored. The rain includes projected streaks and geometric beads. Noise and bump vary rough surfaces. Fingerprint scans, a fluid solver, full GI, automatic character rigging, final talent and professional color or sound signoff are outside the tested work.

Keep renders outside version control. The local ignore rules admit only source, plans and text documentation. Never point the uploader at a job directory.
