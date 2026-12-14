# VideoStar 18 · A cent too heavy

> Since the December 2026 reorganisation this guide lives in `versions/V18/`. Commands below that begin with a version folder (such as `V18/`) or mention the repository root run from the `versions/` folder.

[Research and sources](research.md) · [Storyboard decisions](reviews.md) · [Selection](selection.json) · [Release checks](gate.json) · [Production memory](memory.json)

Pip has 10¢ and a job that could cost 6¢. Required verification can add 5¢. The load tips a miniature ferry. Holdshort refuses the simulated 11¢ commitment before dispatch. No real model call or charge occurs.

## The three 15-second treatments

| Treatment | Editorial score | What it makes easiest to see |
|---|---:|---|
| A · The Rainy Night Express | 85 | The cost of missing a deadline |
| B · The Watchmaker’s Workshop | 75 | A needle crossing the 10¢ mark |
| C · The Floating Islands | 92 | One extra cost changing the movement of the whole deck |

One director evaluated each candidate separately using V17’s five weighted criteria. V17’s recorded candidate score was 90. No viewer study or independent review has taken place. The revised winner has no new editorial score. [V17 measurements](Final-V17.json) and [V18 measurements](Final-V18.json) use the same dimensions, timebase and decoded-picture checks.

**Final** is the revised island film. The review label now turns into view just before release. The smallest projected price card grows from 48.87% to 56.50%. A separate mechanical insert replaces frames 228–251 with 24 consecutive 1080 × 1920 Cycles frames. The other 336 frames use animated Blender meshes, an OpenGL renderer and a color fit to small Cycles references. Clean removes the editorial overlay. Physical type and sound remain. The subtitles transcribe visible copy. There is no voice-over.

## How to reproduce the study

Use Blender 4.3.2, Python 3.12, FFmpeg with libx264 and ffprobe, EGL and OpenGL 3.3. The Python packages are numpy, scipy, Pillow, moderngl 5.13, glcontext, reportlab and PyMuPDF. In a fresh checkout run the commands below. The script writes local outputs and refuses a nonempty working area to protect previously rendered plates.

~~~sh
bash V18/build.sh
cd V18
python guide.py
~~~

The rebuild expects the V17 folder and Complete-V17.pdf in the checkout. It generates storyboard contact sheets, previews, scene files, comparison frames, five cuts, four sets of stems, reports and two illustrated PDFs. The external production kit includes the outputs. Keep its work folder separately before rebuilding. Use the supplied media for immediate playback. No video or audio is committed by this change. The study and collected PDF are also available separately outside the repository.

The release uses the initial [controlled benchmark](timing.json). The fallback CPU environment exposes no hardware accelerator. Eevee includes cold startup. The measured settings are specific to this machine. The shot workflow mixes a conventional 3D raster pass with a path-traced hero insert. [Temporal statistics](temporal.json) cover a fixed patch only. They cannot prove that every fast edge is free of trails.

## Technical boundary

- [Dynamics](dynamics.py) integrates guided vertical bodies at 480 Hz. Contact timestamps drive the effects. A nonlinear pendulum and a constrained pennant use separate solvers. The gondola motion is a damped response.
- [Geometry](metrics.py) checks contact between named surfaces, screen margins and lateral drift. It cannot prove every pair of surfaces is separated. Articulated feet and the marked parcels are the tested contacts.
- [Refinement](refine.py) adjusts the price insert using measured width. The reveal, performance and ending are directed choices. This is a bounded repair for this scene.
- [The shot audit](audit.py) and [block stability check](stability.py) identify candidates for inspection. They do not grade acting or guarantee audience response. See [tests](test_checks.py) for the 3D, contact, audio and motion regressions.
