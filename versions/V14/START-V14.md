# VideoStar V14 • Keep the track clear

> Since the December 2026 reorganisation this guide lives in `versions/V14/`. Commands below that begin with a version folder (such as `V14/`) or mention the repository root run from the `versions/` folder.

The estimates stay beside the tiles. The last cent arrives on an unobstructed track. The 11¢ maximum and 10¢ limit stay in place across the cut to the brake. The final card gives viewers a repository name they can search. The unchanged 24-second synthetic narration describes a simulation. The historical 94/94 result comes from 57 fixtures at Holdshort b094c7a. This iteration did not run Holdshort.

## Why these edits

- [Schroeder and Cenkci, 2018](https://eric.ed.gov/?id=EJ1186641) reviewed spatial contiguity in learning materials. Keep each estimate beside its tiles so the first amount is still visible when the second appears.
- [Smith, 2012](https://ualresearchonline.arts.ac.uk/id/eprint/21187/) explains why attention matters across a cut. Leave one comparison in place while changing camera angle and subject. Pixel alignment is measurable. Viewer gaze remains unmeasured.
- [W3C caption definition](https://www.w3.org/TR/WCAG22/#dfn-captions) calls for keeping relevant action visible. Place the fourth speech cue to the left. The separate SRT carries words and timing only. Player-controlled placement could cover the track. Use the open-caption cut when placement matters and avoid stacking a second track on it.

## Rebuild

Run in a disposable checkout from the repository root. Use the V12 Python dependencies, FFmpeg with libx264, EGL and 6 GB of free space. For Git, obtain V12 inputs as described in [START-V12.md](../V12/START-V12.md). The private kit already contains the necessary V12 inputs. To recreate the PDF files also install reportlab and pymupdf. The studies are silent.

    python V12/src/sound.py
    python V12/src/outer.py
    python V14/plates.py
    python V14/edit.py proof
    python V14/edit.py full
    python V14/edit.py clean
    python V14/verify.py > V14/visibility.json
    python V12/src/quality.py V14/Holdshort-V14.mp4 --source V12/source.json
    python V12/src/quality.py V14/Clean-V14.mp4 --source V12/source.json
    python V14/test_pilot.py
    python V14/first_view.py V14/responses.csv
    python V14/guide.py

Review Swap, Strip, Draft and Side in that order at two seconds each. Draft and Side differ in cue placement. Keep the accepted edit only if the amber face survives the whole approach. Compare frames 386 and 387 for the budget handoff. Frame numbers start at zero. Keep media, caches and actual viewer responses local.

## First-view test

Randomize fresh consenting viewers to V13 or clean V14 and sound on or muted. Start with five per group. After one view ask what happened, which amounts mattered, and whether anything ran or was charged. Use anonymous codes only. Mark each field 1 for present and 0 for absent. The limit_total field requires both 10¢ and 11¢. Inspect any obstruction and revisit a repeated error in a group. Separately show fresh viewers the captioned V14 on a real phone and ask what happened to the last tile. Record app, crop and overlay issues. Do not pool this second check with the first. No human results are recorded. For an isolated caption experiment compare Draft and Side without the treatment names.
