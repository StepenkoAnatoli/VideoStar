# VideoStar V34 · The egg that knocked

> Make a 12-second vertical film inspired by Fetchproof where checking one shaky assumption changes what a character decides to do. Make the evidence visible and the last line a surprise.

Three answers came from the same prompt. A bear questions breakfast, a fox tests a frozen shortcut and a rabbit investigates a shadow. The revision turns breakfast into room service. See the [screening report](REVIEW.md), [sources](RESEARCH.md) and [direction guide](DIRECTOR.md).

## Reproduce the films

Use Python 3.12 on Linux with EGL and OpenGL 3.3, FFmpeg with libx264, AAC and mov_text, ffprobe, curl and sha256sum. Run in V34 alongside V28. Keep assertions enabled and use a separate working directory for each production.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
export OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=6
python -m unittest -v
python studio.py "$(cat brief.txt)" --mode proof
python studio.py "$(cat brief.txt)" --mode render
bash armature.sh RoomService
```

Setup fetches Poly Haven assets and local voice and transcription models. The studio checks their hashes. Proof creates contact sheets. Render produces 720 × 1280 MP4 at 24 fps with 48 kHz stereo, selectable English captions, SRT, linked OTIO, a decoded sheet and a local transcription. Blender 4.3.2 is optional. Its editable armature and stage use different materials from the OpenGL master. To reproduce the comparison, place Together-V32.mp4 and Heart-V33.mp4 in the working directory, install the Inter bold font under FONT_DIR/inter/Inter_700Bold.ttf and run python compare.py. Keep all generated media local.

## A different prompt

```bash
python commission.py "Make a comedy about an expensive shortcut." /path/to/Holdshort /tmp/new-film --source README.md
```

The command records the prompt hash, checkout revision, file digest and a blank slate. It reads the committed file and refuses to overwrite an existing job. The agent reads that exact source, fills the claim, limitation and story beats, then writes the scripts and stages the action per DIRECTOR.md. Work in a copy of V34 and replace brief.txt, slate.json and scripts.json together. The local check catches changed prompts, repeated literal beats, invalid cue times and inconsistent stage choices. It cannot judge meaning or verify that a claim follows from the file.

V34 uses V32's weighted character code and the V33 approach of separate treatments and an explicit revision. This production specializes in three scenes. The CLI replays approved plans. A new physical premise still needs direction and usually new geometry and motion in film.py and acting.py. The next engineering step is to expose these scene actions as reusable components in V33's plan format and test a withheld fourth brief without editing Python.
