# VideoStar 15 • The postmaster’s decision

> Since the December 2026 reorganisation this guide lives in `versions/V15/`. Commands below that begin with a version folder (such as `V15/`) or mention the repository root run from the `versions/` folder.

[Study](Studio-V15.pdf) · [Complete guide](Complete-V15.pdf) · [Scoring inputs](judgment.json) · [Rendered evidence](audit.json)

A 24-second mobile short asks why Holdshort stops a job estimated at up to 6¢ with 10¢ available. Required verification adds up to 5¢. The 11¢ ceiling blocks the route before launch. The [historical test file](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py) belongs to the earlier 94/94 result across 57 IDs. No new Holdshort job ran.

## Research translated into production choices

1. [Jansson and Smith](https://www.sciencedirect.com/science/article/pii/0142694X9190003F) studied design fixation. [Dow and colleagues](https://hci.stanford.edu/publications/2010/parallel-prototyping/ParallelPrototyping2010-final.pdf) compared parallel with serial prototyping. Commit to different mechanisms before selecting one. The three cuts share the script and duration. Camera, staging and sound differ, so the comparison cannot isolate a causal effect.
2. [ARRI Lighting Handbook](https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf) and [Blender camera guidance](https://docs.blender.org/manual/en/latest/render/cameras.html) motivated focus separation. Gauge uses perspective projection, procedural reflections and depth-dependent blur in OpenGL. The 12.6 cm camera distance and 5.7 cm opening span give a narrower view than the 11 cm distance and 5.1 cm gear insert. Focus settles on the dial for the estimate. The glare near frame 226 makes the copy necessary.
3. [Cleveland and McGill](https://doi.org/10.2307/2981473) distinguish visual encodings of quantity. [Kuraitytė and colleagues](https://journals.uc.edu/index.php/vl/article/view/4632) studied attention with kinetic text. Measure assigns 76 pixels per cent at full resolution. Only the extra unit crosses the rule. Numbers settle after brief movement. The comparison with Gauge illustrates the difference between reading a length and estimating a needle angle.
4. [Research on motion and social attribution](https://pmc.ncbi.nlm.nih.gov/articles/PMC7932368/) and [Pixar’s note on contact](https://graphics.pixar.com/library/CartoonCollision/paper.pdf) informed Pip. A glance precedes the review packet. The packet rests on the job. The postmaster anticipates the stop with a crouch and the paddle settles above the parcel. The original character and town are procedural drawings.
5. [Audiovisual synchrony research](https://pmc.ncbi.nlm.nih.gov/articles/PMC10798022/) informed the shared accents at frames 324 and 399. Each soundtrack has its own synthesized motif. The winner adds a landing sound at 4.60 seconds and a second click after the stop. The supplied synthetic voice is unchanged. Listening on real hardware remains pending.
6. [W3C contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) and [caption guidance](https://www.w3.org/TR/WCAG22/#dfn-captions) informed the palette and space reserved for text. phone.py tests selected source colors and decoded caption pixels. No claim of conformance or platform clearance follows from those proxies.
7. [Evaluation design guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices/) informed the fixed criteria and order tests. The scores are one editorial judgment. The program checks six order permutations, technical blockers, missing evidence, duplicate concepts and ties. This checks the calculation. Human bias can still affect the inputs.

## Decision and limits

The 30/25/20/15/10 weights reward causality, silent readability, emotion, craft and originality in that order. Pip scored 86, Measure 81 and Gauge 72. Measure wins on quantitative clarity. Pip wins on the character decision. Moving ten points of weight from emotion to silent readability would put Measure ahead, so a tutorial may call for a different selection.

The revision moves the signal behind the parcels and enlarges the two prices in a letterpress-style insert. audit.py compares each decoded label area against frame 350 over frames 376–491. A pixel changes if a channel moves by more than 54. More than 8% changed pixels flags the region. This is a local obstruction detector for a static parcel. It cannot read text or generalize to moving labels. The first revised export showed alternating motion in five windows. The final insert uses a stationary receipt and two pixels of background travel per frame. The retained scan note reflects quiet holds. Gauge holds after the brake. Check audio and motion in a real player.

## Rebuild from the repository root

Use a disposable copy. The private kit contains the required V12 renderer, font notices and voice. For Git, follow [START-V12.md](../V12/START-V12.md) to prepare those inputs. Use Python 3.12, V12 requirements, FFmpeg and ffprobe with libx264, EGL and roughly 6 GB free. Install reportlab and pymupdf for the guide. The input voice stays local.

    mkdir -p V15/work V15/frames
    python V15/gauge.py
    python V15/score.py
    for n in Gauge Measure Pip
    do
        python V15/film.py "$n"
        python V12/src/quality.py "V15/$n-V15.mp4" --source V12/source.json > "V15/$n.json"
    done
    python V15/sample.py Gauge Measure Pip
    python V15/test_studio.py
    python V15/test_pilot.py
    python V15/direct.py
    python V15/studio.py inspect
    python V15/studio.py rebuild
    python V15/phone.py
    python V15/guide.py

Review new encodes before using existing ratings. Compare the new file identities to selection.json. The rebuild supports Pip’s known collision only. A different winner or missing collision sends the edit back to review. The recipe is authored. The loop can detect the condition, apply the prepared edit, rescan and reject a failure. It does not invent arbitrary repairs. Run python V15/studio.py recall "needle deflection" to retrieve the corresponding risk. Keep renders, work folders, voice and responses outside Git.

## First exposure

Assign fresh consenting viewers to Pip or Final with sound on or muted. Start with five in each cell and play once. Ask for the two estimates, maximum, limit, decision and whether anyone paid. Score the review, both 10¢ and 11¢, the pre-launch stop, inferred charge and obstruction in a private copy of responses.csv. Use an anonymous unique code and binary answers. Run python V15/first_view.py against that file. Inspect any player obstruction and revisit repeated errors within a cell. Compare counts descriptively. These cuts differ in several ways. No audience results have been collected.
