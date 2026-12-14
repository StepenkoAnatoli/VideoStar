# V11 · One cent over

[Complete illustrated guide, 82 pages](Complete-V11.pdf) · [Eight new pages](Studio-V11.pdf) · [Start here](START-V11.md) · [Research notes](field-guide.md)

Download the [V11 workflow artifact](https://github.com/StepenkoAnatoli/VideoStar/actions/workflows/v11.yml), or work offline: from the repository root run `python versions/V11/assemble_v11.py`. It rebuilds the V10 base with `../V10/assemble.py`, checks the V11 inputs listed in [V11SUMS](V11SUMS), and creates VideoStar-V11.zip and case/Holdshort-V11.mp4 in this folder. Production-V11.zip is just the source update. The portable ZIP contains the complete editable project, the updated directions and the V10 archive.

START-V11.md is packaged inside VideoStar-V11.zip. Its paths, such as `V11/case/` and `video-art-direction/`, are relative to the root of that ZIP, not to this folder.

Compare three cuts with [18](case/F322.mp4), [30](case/F334.mp4) and [42](case/F346.mp4) wide frames after the red signal appears. The middle edit was chosen by editorial self-review. [First-view testing](viewers.md), phone playback and public release clearance remain pending.

## Measure the cuts in this repository

measure.py is the packaged script listed in V11SUMS, so it is left unchanged. It reads `V11/case/Holdshort-V11.mp4` relative to the current folder. In this repository, build first, then run it from `versions/`, the folder that holds V11. It needs Python with NumPy and Pillow, and FFmpeg.

```bash
python versions/V11/assemble_v11.py
cd versions
python V11/measure.py 334
```

It prints the measurements and writes 19 sampled frames, 334-40.jpg to 334-510.jpg, into `versions/`. To measure the V10 control, extract the V10 film beside it and pass 322:

```bash
unzip -p V10/Video-Art-Direction-Portable-Kit-V10.zip film/case/Holdshort-V10.mp4 > Holdshort-V10.mp4
python V11/measure.py 322
```

`versions/.gitignore` keeps these outputs out of Git. Delete them when you are done.
