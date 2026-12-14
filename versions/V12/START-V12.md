# VideoStar V12 • The eleventh cent

Read Studio-V12.pdf for the study or Complete-V12.pdf for the 90-page history. The MP4s are distributed separately from Git. The private portable package includes the master, its three studies, a silent Cycles preview, captions and production ingredients. The Git change contains no new videos, movie parts or voices.

## Rebuild

Use a fresh working copy. For the Git version only, extract the existing V11 package with python V11/assemble_v11.py from the versions/ folder, then run python V12/inputs.py. This copies only the supplied V11 fonts, notices and synthetic voice from VideoStar-V11.zip. Skip this step in the private package.

Use Python 3.12, a virtual environment, FFmpeg and ffprobe with libx264, EGL with OpenGL 3.3, and 5 GB free. Run from V12.

    python -m pip install -r requirements.txt
    python test_pilot.py
    python src/sound.py
    python src/render.py proof

Rendering overwrites the local working clips and stills. Review all three at normal speed and phone size. The recorded selection describes the delivered files only. After a rerender, compare the treatments again, record new scores, observations and approval decisions and use sha256sum on each new JPG and MP4 to update case/decisions.json. Verify before production.

    python src/art_gate.py case/decisions.json
    python src/outer.py
    python src/render.py full
    python src/quality.py case/Holdshort-V12.mp4 --source source.json
    python inspect_movie.py case/Holdshort-V12.mp4

The last test is specific to Rack. Check geometry, captions and sound separately. To repeat the optional CPU material test in a disposable copy, run blender -b --factory-startup -t 4 --python-exit-code 1 -P src/probe.py and encode the numbered PNGs at 24 fps. The editable study.blend is a lighting proxy. The main scene is procedural Python and GLSL.

## Evidence and limitations

The Cycles preview uses six samples. The film uses native raster rendering. Proofs start at 12 seconds. Rack's revised footer is 14 pixels lower with its baseline 6 pixels higher. The full shot differs from V11 in multiple ways. Do not infer a causal retention gain from editorial ratings. The relative color test uses blue and green separation from red to avoid splitting highlights. Bounding boxes are half-open. The current report covers frames 306 through 386 inclusive.

The supplied Foundry voice was identified as Piper en_US-ljspeech-medium in the V10 handoff. Music and sound effects are synthesized. Historical 94/94 assertions across 57 IDs are credited to b094c7a in case/source.txt. No new Holdshort run, vendor dispatch or payment was made. Human review, phone playback, rights clearance and listener checks remain pending.

## First exposure

Use page 8 of Studio-V12.pdf. Score one row per anonymous consenting viewer. Use a unique code, V11 or V12 and on or mute. Binary fields record mention of the required review, the 10¢ limit and 11¢ maximum together, awareness that work never began, belief a charge occurred and any player obstruction. Write 1 for yes, 0 for no. Keep raw responses private. Run python video-art-direction/scripts/first_view.py responses.csv in V12. Do not reuse someone after showing a comparison.

Direction-V12.zip contains the complete portable art direction workflow, including the new physical-proof reference and screening script. Extract it in its own directory for other projects.
