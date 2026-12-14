# VideoStar 24 | One brief, different media

[Methods and sources](V24/research.md) · [Performance review](V24/qa.md) · [Draft scores](V24/selection.json) · [Grayscale diagnostic](V24/diversity.json)

The Last Train won the editorial comparison. A paper bird changes hands across a train window. A Second in Eternity uses an analytic watch and optical droplet. The Uncooperative Moon uses a fully modeled Blender miniature. The research kit also includes a square Hebrew type animation for a new business subject.

## Start with a new subject

Run from V24. With Python 3.12 and Pillow, use the first command to parse a prompt. Use a structured JSON brief for exact copy. The typesetter also requires FFmpeg, DejaVu Sans Bold and RAQM for Hebrew.

~~~sh
python studio.py '45-second anime about a desert gardener, 21:9'
python studio.py @hebrew.json --render work/example.mp4 --keep
python -m unittest -v
~~~

Create the work directory first for new output paths. The ten styles are direction profiles. The planner parses keywords, duration and format and compares nine fields against history.json or a saved local history. Explicit style wins. Close matches get alternatives. Use continuity=true to intentionally revisit a look. Add a direction object with camera, sound or other field overrides for the planning record. Use --keep to preserve a decision locally. Review history before sharing personal briefs.

Motion graphics renders new text immediately. Supply cards, seconds, language, aspect, optional colors and a local audio path. For other subjects use the resulting plan to draw or model assets, or assemble available clips using edit.py. Unsupported styles return a planning status. They never silently render a substitute. The three films have authored scene programs. This release does not generate arbitrary characters, footage, plots or feature films automatically.

## Reproduce

Install requirements.txt in a Python environment. The cel renderer can use a separate interpreter with PyCairo and Pillow via CEL_PY. Install Blender 4.3, FFmpeg with libass, FFprobe, curl, EGL with OpenGL 3.3 and DejaVu fonts. For voices, models.py verifies public assets by SHA-256. Point VOICE_DIR to an existing cache or allow downloads. Weight files are external. No paid API is used.

~~~sh
bash build.sh train
bash build.sh watch
bash build.sh clay
bash build.sh final
python studio.py @hebrew.json --render Hebrew-V24.mp4
python edit.py reel.json work/Reel.mp4
python hear.py Train-V24.mp4 Clay-V24.mp4 Final-V24.mp4
~~~

The editor accepts a list of local files with start and frames expressed on a 24 fps timeline. It pads mismatched aspects, accepts silent clips and supports an optional replacement soundtrack. Use fresh output paths. The example cuts 470 frames of the four different formats. To rerun the baseline checks place the external V23 master at ../V23/Final-V23.mp4 and run python review.py Reference followed by python diversity.py. Stored measurements let readers inspect the comparison without that video. The PDF builder uses the two licensed fonts in ../V18/fonts and accepts ../Complete-V23.pdf for cumulative output. The portable package includes these dependencies. The repository contains text only in this change.

The media kit carries the Blender scene, complete film copies, stems and previews. The source-only archive includes reports, research and code. Evaluations distinguish measured output from direction notes and from audience evidence.
