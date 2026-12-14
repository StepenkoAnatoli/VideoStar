# VideoStar V22 · Flash twice

> Since the December 2026 reorganisation this guide lives in `versions/V22/`. Commands below that begin with a version folder (such as `V22/`) or mention the repository root run from the `versions/` folder.

[Research and sources](research.md) · [Briefs](briefs) · [Asset comparison](reuse.json) · [Editorial record](selection.json) · [Decoded measurements](comparison.json) · [Motion checks](LumenPlus-motion.json)

The studio renders an astronomy lesson, a watch commercial and a woodland short. A second lesson reuses the watch without changing a single vertex or object transform. A new story treatment revisits the woodland stage. Each film runs 15 seconds at 24 fps. These are original, staged illustrations. Coral is fictional.

## Which cut won?

| Preview | Editorial score | Main reason |
|---|---:|---|
| V21 Star | 90 | The gift costs the giver something. |
| V22 Moon | 74 | A changing viewpoint answers a visual question. The orbit explanation depends on narration. |
| V22 Coral | 80 | The camera flips around the case, making the two sides of the object clear. |
| V22 Lumen | 86 | The characters respond to each other, but the reunion happens by luck. |

One director used the V21 preview rubric. It favors acting, which limits comparisons across audiences. V21 still leads the draft comparison. Neither final master was scored. No viewer evidence has been collected. Seconds is a reuse test outside the ranking.

In the revision, Rue asks how the fireflies say hello. Pip flashes twice. Across the clearing two pulses answer. A tighter cut holds for the reply. The film uses a consistent OpenGL pass with Cycles calibration throughout, including the last second. CPU Cycles benchmarks are separate stills. The master and clean version are 1080 × 1920. Clean keeps the soundtrack. The other cuts are 540 × 960. All have synthetic sound, and all except Coral include synthetic speech.

## Run

Use a fresh checkout, Blender 4.3.2, Python 3.12, FFmpeg and ffprobe with libx264 and AAC, curl, EGL, OpenGL 3.3 and the existing V18 fonts. Install V22/requirements.txt. The first preview downloads free pinned model assets, verifies their hashes and runs inference locally. Set VOICE_DIR to an existing absolute model directory to reuse it. No paid service is required.

Run `bash V22/build.sh` for the complete suite. Place Complete-V21.pdf in the repository's versions/V21/ folder to include previous studies. The source kit includes that file. The full kit contains a populated work folder and is intended for inspection. Use a fresh source copy to rebuild. The build refuses to overwrite an existing preview folder.

For a single film, from V22 run the following commands in sequence.

```sh
python studio.py plan Seconds
python studio.py preview Seconds
# Review work/Seconds/board.jpg and work/Seconds/preview.mp4
python studio.py finish Seconds
```

## Adapt

Copy briefs/Seconds.json under a unique alphanumeric name. Keep the original stage to reuse its assets. Set the audience and the one idea to remember. Choose the look in looks.json, the score and the actors. A line contains start seconds, speaker, caption, Kokoro phonemes and target speed. Use an empty lines array for a silent treatment. Labels are pairs of start seconds and text. The lunar design uses a fixed viewing-angle subtitle, so use it for scientific demonstrations of this model.

For a custom camera supply one pair of key poses per shot. Each pose contains target X, target Z, horizontal field width in stage units, yaw and elevation in radians, then focal length in mm. Target Y is fixed at -0.39. Cuts are zero-based frame boundaries including 0 and 360. Without overrides use the native shot count. A new model requires a stage module and registration in timeline.py. Reuse of the current assets is driven by the brief. A new interactive action still needs animation work.

The supplied revision uses the reserved LumenPlus master path. New names produce drafts. The meadow stage uses Rue and Pip for lip sync. Science and product stages accept off-camera guides. The mechanical watch illustrates phase relationships, without a functioning power train. The moon has fictional terrain. Motion checks use simplified landmarks. The renderer approximates indirect light, reflections and fur. See the research notes for tests and limitations.

The GitHub release contains text only. The external kit contains media, stems, timing files, boards, source scenes and separate Cycles references. The recognition files are diagnostics. Review dialogue by ear before release.
