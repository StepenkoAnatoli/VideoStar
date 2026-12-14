# VideoStar V20 · Stay with me

> Since the December 2026 reorganisation this guide lives in `versions/V20/`. Commands below that begin with a version folder (such as `V20/`) or mention the repository root run from the `versions/` folder.

Pip wants a lantern and has a ten-cent limit. When a required check brings the maximum cost to eleven cents, the order stops. Pip asks Moss to stay. Fireflies gather above the two friends. This fictional example illustrates a budget decision. No charge was attempted.

[Research](research.md) · [Editorial choices](selection.json) · [Shot paths](GlowPlus-direction.json) · [Camera repair](repair-report.json) · [Speech comparison](delivery.json) · [Decoded video comparison](comparison.json) · [Final verification](GlowPlus-performance.json)

## What the director actually does

- Four camera options for each of eight story beats. Score sampled crops and possible obstructions in the Blender scene. Penalize adjacent shots that repeat the same framing. Use dynamic programming to choose the sequence.
- Generate two local neural readings for each line and use the selected reading's model timings for the bill. Compare the result with the previous synthesizer on identical copy.
- Rebuild the price shot automatically when its panel leaves the frame. Detect a reply that starts before a cut. Extend the camera move and render three replacement frames. Keep a record of the decisions.
- Preserve the distinction between measurable failures and story judgment. The scripts, story choice, performance rewrite, weights and last camera move were directed manually. These fixes are specific to this two-character layout.

## What won

| Preview | Score | Reason |
|---|---:|---|
| V19 · A birthday wish | 90 | Sharing a cake resolves the problem directly. |
| V20 · Air mail | 67 | The plane is folded before the line explains the solution. |
| V20 · The last note | 75 | The bells reward sound-on viewing. |
| V20 · Lights out | 83 | Warm firefly light changes the whole scene. |

The V20 winner trails V19 on the original editorial rubric. The rewrite gives the two friends a personal stake and ends on a new image. The final cut is unscored. These are single-director judgments. There are no audience results.

## Playback

The separate production kit includes the three 540 × 960 drafts, revised 1080 × 1920 master, clean master without graphic captions, SRT files, 30-second voice comparison, four Blender scenes, stems and previews. All films are 15 seconds at 24 fps. Clean retains synthetic dialogue and physical lettering. The first 336 final frames use animated Blender geometry rendered in OpenGL. The last 24 use CPU Cycles at native size. The voice comparison starts with Flite and switches to Kokoro at 15 seconds.

## Rebuild

Run `bash V20/build.sh` from a clean Linux checkout. The script uses V18/fonts and V19/speech.py. Keep the external production kit's work folder separate before rebuilding. Reports describe this run. Numerical differences are possible across machines. The build generates the revised dialogue directly. The first-reading transcript records an earlier editorial experiment.

Use Blender 4.3.2, EGL and OpenGL 3.3, curl, FFmpeg with libx264 and AAC, ffprobe, Flite SLT and RMS libraries, and Python 3.12. Install the packages listed in [requirements.txt](requirements.txt). The build downloads public model files into the excluded models folder or uses VOICE_DIR. [models.py](models.py) verifies their hashes. All synthesis and transcription run locally. No API key is needed.

The previous Complete-V19.pdf is optional. Place it in the repository's versions/V19/ folder to include the earlier studies in the cumulative PDF. The standalone study always builds. Run `cd V20 && python -m unittest test_studio` after producing the local artifacts. This changeset includes only text source, reports, captions and documentation. Audio, video, models, images and scene binaries stay outside the repository.
