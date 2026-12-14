# VideoStar V13 • One tile outside

> Since the December 2026 reorganisation this guide lives in `versions/V13/`. Commands below that begin with a version folder (such as `V13/`) or mention the repository root run from the `versions/` folder.

A 24-second portrait simulation asks why a job estimated at up to 6¢ can be stopped with 10¢ available. Required review adds up to 5¢. The 11¢ ceiling fails the preflight decision. The work never starts. V12 supplies the opening, closing, sound and historical test evidence at Holdshort b094c7a. No new job or payment was made.

## Direction

The 3 × 2 work block leaves space for a 2 × 2 review block. The fifth review tile strikes the stop and rebounds. Equal tile sizes preserve the unit. The X, spacing, numbers and position carry the explanation without hue. At frame 306 the maximum, limit and difference appear together. In V12 the difference replaced the limit at frame 326. The new equation arrives 20 frames earlier and its center sits 140 source pixels higher.

Three silent motion studies cover frames 288–335 at half resolution. Pairs keeps the flow vertical but makes the category boundary depend on hue. Rows fills the width but splits the work at five. Blocks keeps the two operands separate. The initial Blocks proof left too little room underneath. The final camera target moved from +0.08 to −0.23 before the push. Rebuilds show the revised framing for all studies.

## Evidence

- [Anobile et al., Scientific Reports (2020)](https://doi.org/10.1038/s41598-020-68111-1) found improved quantity estimation from grouping. Test whether grouping by cost type helps people explain the sum.
- [Ciccione and Dehaene, Open Mind (2020)](https://doi.org/10.1162/opmi_a_00037) tested arithmetic shortcuts in grouped arrays. Keep the subgroups small and expose the equation for readers who skip counting.
- [Schneider et al., Educational Research Review (2018)](https://doi.org/10.1016/j.edurev.2017.11.001) reviewed cues in learning media. Synchronize the numeric cue with rejection. Educational recall and social video watch time are distinct outcomes.

## Rebuild from repository root

Follow [START-V12.md](../V12/START-V12.md) for inputs and dependencies. The private kit already has the V12 inputs. Work in a disposable directory.

    python V12/src/sound.py
    python V12/src/outer.py
    python V13/build.py proof
    python V13/build.py full
    python V12/src/quality.py V13/Holdshort-V13.mp4 --source V12/source.json
    python V13/check.py V13/Holdshort-V13.mp4
    python V13/test_pilot.py
    python V13/first_view.py V13/responses.csv

All movies stay outside Git. Never stage rendered folders or collected responses. The retained caption timings match the original synthetic voice. Independent playback, listening, rights and viewer checks remain open.

## First viewing

Shuffle equal numbers of V12 and V13 assignments within muted and sound-on groups. Start with five fresh consenting viewers per cell. One playback per person. Ask what happened, what numbers mattered and whether anything ran or was charged. Score the unprompted answer first. Record only anonymous codes locally. Mark review, both 10¢ and 11¢, work stopped before launch, mistaken inference of a charge and player obstruction as 1 for present or 0 for absent. Inspect any obstruction. Two matching errors within a cell trigger a rewrite review. Compare raw counts after filling cells. This pilot catches misunderstandings and cannot establish a retention lift. To isolate grouping later, keep framing and labels identical and randomize only socket geometry.
