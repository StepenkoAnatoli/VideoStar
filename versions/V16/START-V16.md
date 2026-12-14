# VideoStar 16 · The post office

> Since the December 2026 reorganisation this guide lives in `versions/V16/`. Commands below that begin with a version folder (such as `V16/`) or mention the repository root run from the `versions/` folder.

[Eight-page study](Studio-V16.pdf) · [Complete guide through V16](Complete-V16.pdf) · [Research and sources](research.md) · [Selection](selection.json)

The same 24-second Holdshort simulation has three original miniature sets. Gauge uses a brass dial, Measure stacks eleven keys and Pip checks two parcels. The goal is to show why a required review counts against the budget before the work begins. The 94/94 credit describes historical tests on b094c7a. All prices represent simulated maximum costs.

## Decision

The [brief](brief.json) sets weights and minimums. [Editorial observations](reviews.json) give Pip 92, Measure 83 and Gauge 72. Measure has the clearest silent arithmetic. Pip wins on acting and story. No audience or retention data was collected. The final revision follows Pip. The 68 mm insert enlarges the cards, the wing leads the signal and a second impact sound reinforces the landing. See [projected widths and clearance](insert.json).

## Delivery and limitations

The PR adds source, shader code, captions, stills in the guides and validation results. Media stays in the separate production package. Clean omits dialogue captions and retains titles, labels, credit and sound. All four Blender scenes are editable. Open a scene in Blender 4.3.2, enter camera view and scrub frames 1–576. Sound and titles are separate. The final video holds a Cycles portrait over the last 84 frames. The first 492 frames use evaluated 3D geometry in an EGL renderer with filtered shadows, studio reflections and depth blur. Cycles lighting differs. For a path-traced alternative render the animation in Blender and composite separately. The stored 32 samples are a starting point.

## Rebuild from the production kit or a checkout

Use Blender 4.3.2, Python 3.12, FFmpeg with libx264, EGL with OpenGL 3.3 and the V12 dependencies. Supply the original V12/case/voice.wav locally (48 kHz stereo, 24 seconds). Run from the root in a working copy. Scene generation replaces local outputs. Keep the original kit for comparison.

```sh
set -e
python -m pip install -r V12/requirements.txt
python -m pip install reportlab pymupdf
mkdir -p V16/work V16/frames
python V16/score.py
for cut in Gauge Measure Pip; do
  sh V16/build.sh "$cut"
  sh V16/render.sh "$cut"
  python V16/gate.py "$cut"
done
python V16/test_gate.py
python V16/gate.py choose
sh V16/build.sh Final
sh V16/render.sh Final
python V16/gate.py Final
python V16/insert.py
python V16/phone.py
python V16/audio_check.py
python V16/guide.py
```

The guide builder uses Complete-V15.pdf from the production kit or [PR 6](https://github.com/StepenkoAnatoli/VideoStar/pull/6). The source-only archive is an overlay for the repository. Optional `python V16/gate.py Gauge --history` additionally compares the matching V15 film in V15/. Repeat with Measure, Pip and Final. A fresh run without the flag omits the historical comparison fields. Hashes identify this particular build. Re-saving a Blender scene may change its hash. Rerun validation on changed outputs and reassess ratings before reusing the decision.

The tests sample six decoded crops per scored cut against fresh renders, inspect frame repeats throughout the moving section and compare the reopened scenes at 16 times. They cannot establish the quality of every pose. Review at phone size and with audio before release. For the next viewing test, randomize the first cut shown, mute it and ask why the job stopped before revealing the premise.
