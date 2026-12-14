# VideoStar V19 · Half each

> Since the December 2026 reorganisation this guide lives in `versions/V19/`. Commands below that begin with a version folder (such as `V19/`) or mention the repository root run from the `versions/` folder.

Pip has ten cents and wants birthday cake. A six-cent order needs a check costing up to five more. Holdshort blocks the simulated order. Moss shares a cake instead. The example uses fictional amounts. No real service was invoked or charged.

[Research](research.md) · [Editorial comparison](selection.json) · [Acting checks](WishPlus-performance.json) · [Decoded final](Final-V19.json) · [Caption timing](Final-V19.srt) · [Tests](test_direction.py)

## What changed

The V18 courier now performs with a second articulated character. Each has 13 controls, a separate synthetic voice, a bill driven by that take's phonemes and timed listener reactions. A fixed camera axis keeps Pip on the left. Animated Blender geometry is required on every shot. All four .blend files can be regenerated from source.

| Treatment | Editorial rating | Main observation |
|---|---:|---|
| V18 · Floating Islands | 92 | The price physically tips a ferry. |
| V19 · The lost signal | 75 | The reunion could suggest that the blocked message went through. |
| V19 · One shot | 69 | The comet leaves the portrait crop too early. |
| V19 · A birthday wish | 90 | Sharing gives Moss a reason to listen and act. |

One director evaluated the previews separately under V18's weighted rubric. There is no independent panel or audience data. The revised birthday film is called **Half each**. The new opening identifies the birthday character. A two-shot holds the eleven-cent total in frame, and a closer camera shows the shared cake. No new score was assigned to the revision.

## Delivery and evidence

- All cuts run 15 seconds at 24 fps with 48 kHz stereo. The three drafts are 540 × 960. Final and Clean are 1080 × 1920. Clean retains the voices and physical lettering and omits editorial titles and captions.
- The winner uses 336 OpenGL frames and a one-second Cycles ending, all at native size. The raster pass uses a low-resolution Cycles color reference per angle. A temporal filter reduces noise in the two-sample ending. Residual grain remains possible.
- The camera and bone checks establish projection, active speaker, idle listener and selected closures. A visible pivot cannot guarantee an unobscured face. The plate slide is staged. Fingers, a hand-to-object constraint and a full rigid contact solve are outside this study.
- The production is deterministic in its shot decisions. The comparison, story choice and rewrite are editorial. The system does not claim autonomous dialogue direction.
- The production kit contains the films, stems, previews, Blender files, boards and reference renders. GitHub contains source, text captions, measured reports, tests and research. No audio, video or rendered art is included in this change.

## Reproduction

Run `bash V19/build.sh` in a fresh Linux checkout containing V18/fonts. The script refuses to overwrite an existing V19/work directory. Save the kit's work directory separately before rebuilding. The caption and performance tests read generated files. Run `cd V19 && python -m unittest test_direction` after building.

This run used Python 3.12 with NumPy, SciPy, Pillow, moderngl, glcontext, ReportLab and PyMuPDF, Blender 4.3.2, OpenGL 3.3 via EGL, FFmpeg and ffprobe with libx264 and AAC, and the Linux Flite shared libraries libflite.so.1, libflite_cmu_us_slt.so.1 and libflite_cmu_us_rms.so.1. The V18 font files and license texts stay in their existing location. The illustrated V19 study is generated locally. Placing Complete-V18.pdf in the repository's versions/V18/ folder also enables the cumulative edition.

The audio can sound synthetic. A useful follow-up is a blind listening comparison with consenting performers, coupled with a muted test of the budget arithmetic. No external model, hosted synthesizer or paid API is required.

## Technical comparison

[Decoded V18 and V19 summary](comparison.json) uses the same central band of 144 × 256 decoded samples, excluding differences across edits. Motion is the mean absolute change per adjacent frame within each shot, weighted by the number of frame pairs. Contrast is the lowest spatial standard deviation in the band. These values can change with framing, the amount of lettering and subject size. Higher values do not establish better direction. V18 is read from the existing V18/Final-V18.json report.
