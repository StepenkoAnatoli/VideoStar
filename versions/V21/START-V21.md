# VideoStar V21 · Then sit closer

> Since the December 2026 reorganisation this guide lives in `versions/V21/`. Commands below that begin with a version folder (such as `V21/`) or mention the repository root run from the `versions/` folder.

A small robot's chest light fails. A new star costs eight cents. Delivery brings the total to eleven, one cent over budget. After the order stops, Vale gives Pico the star from his own chest. Pico notices who will be left in the dark. The two lean together.

These fictional budget examples illustrate decisions. No actual orders, charges or platform experiments ran.

[Research and screening protocol](research.md) · [Editorial record](selection.json) · [Decoded comparison](comparison.json) · [Pickup](repair.json) · [Grip and framing](StarPlus-contact.json) · [Voice alignment](StarPlus-sync.json)

## What changed

| Preview | Editorial score | Strength and risk |
|---|---:|---|
| V20 · Glow | 83 | Firefly payoff. The new lantern matters less than the companionship. |
| V21 · Last Crossing | 78 | A narrated canyon chase. Braking is easy to follow, but the ending is predictable. |
| V21 · Second Scoop | 87 | Wordless mechanical comedy. The first purchase clears. A free cherry rescues the second refusal by chance. |
| V21 · Star | 90 | A two-character handoff with a cost to the giver. The night-light premise echoes V20. |

One director scored the previews. V20's 83 is its recorded preview score. Both revised masters are unscored. The technical comparison uses V20's actual final export, identified by SHA-256 in [the copied benchmark](Final-V20.json). No participant data was collected. V21 has no demonstrated retention or preference advantage.

The first Star edit loses the start of the action. The revision replaces a thank-you with a question about the giver, adds a final lean and changes seven shots to nine. A follow-up scene test caught a five-frame delay even in the revision. The cut now precedes the first movement. The rigs are mechanical and the contact constraints are kinematic. Projection tests measure centers and do not guarantee unobstructed silhouettes. This is a directed production with automated rendering and checks. The story, shot selection and repair were editorial decisions.

## Production kit

Each film runs 15 seconds at 24 fps. The separate full kit contains three 540 × 960 cuts, captioned and clean 1080 × 1920 masters, SRTs, four animated Blender files, boards, previews, isolated tracks and the V20 controls. Clean retains the soundtrack. The studio uses genuine perspective geometry rendered frame by frame with OpenGL, calibrated per shot against small Cycles renders. The final 24 frames of the master use native CPU Cycles with motion blur, two samples per pixel and noise reduction. Expect a lighting change and some residual grain. No video, audio, rendered pictures, model weights or scene binaries are included in this PR.

## Reproduce

From a fresh Linux checkout install Blender 4.3.2, FFmpeg and ffprobe with libx264 and AAC, curl, EGL and OpenGL 3.3, Python 3.12 and [the Python dependencies](requirements.txt). Run `bash V21/build.sh`. The build uses the existing V18 fonts. [models.py](models.py) checks the public model files in VOICE_DIR or V21/models. Local synthesis and transcription require no paid service. The final cut timings already include the repair. Timing and floating point values may vary by machine. The production kit already contains work files, so rebuild from the separate source kit. For a cumulative PDF place Complete-V20.pdf in the repository's versions/V20/ folder.

Run `cd V21 && python -m unittest test_studio && node test_watch.js` for the small offline test suite. The JavaScript test simulates media events. Check real playback on the target device before recruiting. The optional pilot uses the extracted full kit with its V20 control film and matching voice samples. Follow [the pilot instructions](research.md). Keep all panel responses private.
