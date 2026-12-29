# Versions

Each folder holds everything for one version: its code, its START or README guide, its guide PDFs, archives and checksums. Dates are when the version's pull request was merged (UTC).

| Version | Merged | What it added | Start with |
|---|---|---|---|
| [V10](V10) | 2026-12-12 | Complete 74-page guide and portable video production kit | [README](V10/README.md) |
| [V11](V11) | 2026-12-12 | One cent over: 82-page guide and portable production kit | [README](V11/README.md) |
| [V12](V12) | 2026-12-12 | The eleventh cent: research, sources and 90-page guide | [START](V12/START-V12.md) |
| [V13](V13) | 2026-12-12 | One tile outside: research, source and 95-page guide | [START](V13/START-V13.md) |
| [V14](V14) | 2026-12-12 | Keep the track clear: 100-page guide and caption checks | [START](V14/START-V14.md) |
| [V15](V15) | 2026-12-13 | Three treatments, one decision: Pip and the 108-page guide | [START](V15/START-V15.md) |
| [V16](V16) | 2026-12-12 | Three cinematic 3D sets and a revised Pip performance | [START](V16/START-V16.md) |
| [V17](V17) | 2026-12-12 | Three cinematic 3D stories and a revised performance for Pip | [START](V17/START-V17.md) |
| [V18](V18) | 2026-12-13 | A cent too heavy: physics, lighting and three 3D stories | [START](V18/START-V18.md) |
| [V19](V19) | 2026-12-13 | Half each: two-character acting and synchronized dialogue | [START](V19/START-V19.md) |
| [V20](V20) | 2026-12-13 | Stay with me: camera planning, shot repairs and neural dialogue | [START](V20/START-V20.md) |
| [V21](V21) | 2026-12-13 | Then sit closer: three 3D films and a local screening pilot | [START](V21/START-V21.md) |
| [V22](V22) | 2026-12-13 | Flash twice and a reusable 3D production studio | [START](V22/START-V22.md) |
| [V23](V23) | 2026-12-13 | The button duet: character animation and full-sequence lighting | [START](V23/START-V23.md) |
| [V24](V24) | 2026-12-13 | Separate production methods for anime, optical CGI and stop-motion comedy | [START](V24/START-V24.md) |
| [V25](V25) | 2026-12-13 | Prompt-driven 3D characters and motion on a shared stage | [README](V25/README.md) |
| [V26](V26) | 2026-12-13 | Three body plans, distinct performances and prompt-directed cinematic cuts | [README](V26/README.md) |
| V27 | – | Never released | – |
| [V28](V28) | 2026-12-13 | Product storytelling and a synchronized 3D dial | [README](V28/README.md) |
| [V29](V29) | 2026-12-13 | Agent-directed Blender studio, production research and shot review | [README](V29/README.md) |
| [V30](V30) | 2026-12-13 | Native 3D product films, reusable shot plans and GLB staging | [README](V30/README.md) |
| [V31](V31) | 2026-12-13 | Prompt-directed character acting, continuous sets and Blender armature export | [README](V31/README.md) |
| [V32](V32) | 2026-12-13 | Two-character scenes with walking, weighted limbs and synchronized dialogue | [README](V32/README.md) |
| [V33](V33) | 2026-12-13 | Three stories from one brief and a revised winner | [README](V33/README.md) |
| V34 | 2026-12-13 | Three Fetchproof stories and Room Service | Not on main: branch `release/v34` |
| V35 | 2026-12-13 | Holdshort in three visual styles | Not on main: branch `release/v35` |
| V36 | 2026-12-13 | Character acting, physically based shading and three Holdshort stories | Not on main: branch `release/v36` |
| [V37](V37) | 2026-12-13 | First Light: continuous character rig and eight-second performance | [README](V37/README.md) |
| [V38](V38) | 2026-12-13 | Directed generative production loop and First Light rebuild. The V38.1 round (walk-on landing, auto-ranked candidates, CC0 audio mix) is in the same folder | [README](V38/README.md) |
| [V39](V39) | 2026-12-13 | Repository shorts and continuity checks for FetchProof and Holdshort | [README](V39/README.md) |
| [V40](V40) | 2026-12-14 | Code-first studio: films as Three.js code rendered on a virtual clock, checked from telemetry and the picture, judged blind; the Holdshort short | [README](V40/README.md) |
| [V44](V44) | – | Clip cutter for long recordings, keyframed particle effects and a posting calendar with platform checks | [README](V44/README.md) |
| [V45](V45) | With pull request #38 | Director: an approved story brief, a spending guard, narrator and score, generated footage and code scenes in one film, and a blind keep-watching test | [README](V45/README.md) |
| [V46](V46) | With pull request #39 | Script writer, attention rules as checks, the comic-to-film prototype and the working files of the painted films | [README](V46/README.md) |
| [V47](V47) | – | The maker: one tool from a sentence or a script to a finished painted film, with two stops for the owner | [README](V47/README.md) |
| [V49](V49) | – | Realistic films and anime: an open video model (Wan 2.2, AnimeGen) on a free, an own or a rented card, with a price before every step, takes to choose from, and sound made by code | [README](V49/README.md) |

V34, V35 and V36 were merged into each other's release branches (`release/v33` ← `release/v34` ← `release/v35` ← `release/v36`) and never into main, so they have no folder here. Their files are on those branches.

## How the folders depend on each other

- **V13–V16** scripts run from the folder that holds the version folders, which is now `versions/`. Run their commands from here, for example `python V14/edit.py proof`. Where their START guides or script docstrings say "repository root" or "project root", read that as `versions/`. V11's packaged `measure.py` also runs from here (see [V11/README.md](V11/README.md)). V12 runs from its own folder, after one input step from here.
- **V17 onward** run from inside their own folder and reach earlier versions with `../Vnn/`. For example, V19–V24 read `../V18/fonts`, and V29–V33 reuse V28's voice tools in `../V28`.
- **Guide PDFs** are cumulative. Each version's `guide.py` writes its `Studio-VN.pdf` and `Complete-VN.pdf` into its own folder and reads the previous `Complete-V(N-1).pdf` from that version's folder. V13–V18 require it; those PDFs (Complete-V12 to V17) are in Git. V19–V24 add the cumulative edition only when the previous PDF is present, and otherwise build the study PDF alone. Complete-V18 and later are not in Git.
- **V10–V12 packages.** `V11/assemble_v11.py` first rebuilds the V10 kit with `V10/assemble.py`, then writes `V11/VideoStar-V11.zip`. `V12/inputs.py` reads that zip.
- **V39** runs on V38's `videostar` package: `cd V38`, then `python ../V39/benchmark.py`.
- **V40** runs from its own folder (`cd V40`) and reaches V38's `videostar` package and V18's fonts by path.
- **V44** runs from its own folder (`cd V44`) and needs only NumPy and FFmpeg; it does not use another version's code.
- **V45** runs from its own folder (`cd V45`) and reaches V40's `studio` and renderer, V38's `videostar` package and V18's fonts by path.
- **V46** runs from its own folder and reaches V45 by path.
- **V47** runs from its own folder (`cd V47`) and reaches V46's `writer`, `comic` mixer and painter, and V45's `director`, by path.
- **V49** runs from its own folder and needs no other version.

Since V12, rendered video, audio, model weights and work folders stay outside Git.
