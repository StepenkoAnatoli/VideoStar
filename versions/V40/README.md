# V40 · Code-first studio

V40 makes films as code instead of generating them. A scene is a JavaScript module that builds a Three.js world and HTML captions. A headless Chromium renders it frame by frame on a virtual clock and writes the picture and per-frame telemetry. The studio then watches the film, checks motion and physics against the telemetry, adds sound driven by the same telemetry, and re-renders only the shots that changed. No video model is called; rendering is free and runs on the CPU.

It follows the method in the article the owner shared (Kundel's launch-film workflow, as retold by @cryptowluha), and the plan GPT proposed as "V41: Autonomous Cinematic Director". The repository's next free folder is V40, so it is built here. [RESEARCH.md](RESEARCH.md) maps each point of that plan to what V40 does, partly does or leaves out.

**Result:** a 15-second vertical film, *Holdshort: check first* (1080×1920, 30 fps, −14 LUFS, sound designed from telemetry). Ten concepts were written first. Three openings were rendered, and three blind judges ranked the same one first. The film then went through three rounds. In each round the automatic checks ran until the draft and final cuts were clean. Then a blind judge scored the final cut and named its three worst faults for the next round to fix. The judge's score went from 4/10 to 6/10, then stayed at 6/10. Its remaining notes ask for richer 3D (ground that stops two-thirds down the frame, a rough taxiway, a nine-second middle where the camera hardly moves) and for fixes the next round has not made: captions that break with short orphan lines, labels that sit where Reels and TikTok put their buttons and do not line up with their lights in the first frame, no caption at the payoff when the lights turn green, and a weak end card ([round 3](productions/holdshort/evaluations/film-review/round-3.json)). The film is not ready to publish. The judges found faults the checks had missed, and running the tools on the film found faults in the tools; each is now fixed and tested ([EVALUATION.md](EVALUATION.md)). FetchProof and 1Town2Hearts were not produced, and there is no measured comparison with the previous generative pipeline (see "Honest limits" in EVALUATION.md).

| Document | Contents |
|---|---|
| [EVALUATION.md](EVALUATION.md) | Each round: what the checks found, what the judges said, what changed; faults found in the studio; budgets spent; honest limits |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The pipeline, the scene contract, telemetry, each check and what it can and cannot see |
| [RESEARCH.md](RESEARCH.md) | Sources (the article, Kundel's post, HyperFrames), and GPT's plan item by item |
| [productions/holdshort/](productions/holdshort) | The film: concept board, film spec, scenes, sound design, the judges' ballots and reports |

## Run

Requires Python 3.11+ with NumPy and Pillow, FFmpeg with libx264 and AAC, Node.js 20 or newer (tested on 22.23), and a Playwright install that `node` can `require` (with its Chromium). V38's `videostar` package is reused from `../V38`, and the fonts from `../V18/fonts`.

```bash
cd versions/V40
python -m pip install -r requirements.txt      # V38's packages and Pillow
npm ci                                         # three.js 0.187.0, pinned
python -m unittest -v                          # 216 tests; media and render tests skip without ffmpeg / node / playwright

python -m studio concepts productions/holdshort/concepts.json            # the board: 10 concepts, shortlist, reasons
python -m studio openings productions/holdshort/concepts.json --tier draft   # within the board's budget
python -m studio pack work/review c01=… c06=… c10=…                      # blind contact sheets, sealed key: record the pack id it prints
python -m studio tally work/review --commitment <pack id>                # after the judges write ballot-jN.json:
                                                                         # {"pack": "<pack id>", "ranking": ["B", "A", "C"], ...}
python -m studio cut productions/holdshort/film.json --tier preview      # then draft, then final
python -m studio watch VIDEO                                             # picture checks on any video
python -m studio reference VIDEO -o card.json                            # break a clip into cuts, moves, palette, sound hits
python -m studio ledger work                                             # renders, cache hits, failures, seconds spent
```

`cut` renders each shot (or reuses it from the cache), joins the shots, designs and masters the sound, muxes, and writes `work/TIER/checks.md`, with up to three problems to fix first (one per check and shot) above the full list, worst first. Editing one scene re-renders only the shots that import it. A re-cut with every shot cached took 9 to 12 s at preview and 16 to 31 s at final.

Tiers: preview is 270×480 (0.08 to 0.11 s a frame here), draft 540×960 (0.22 to 0.32 s), final 1080×1920 (0.75 to 1.18 s); the slowest renders ran while other work used the machine (EVALUATION.md, Budget). Rendering runs in SwiftShader, a software WebGL with no GPU.

Rendered video, audio, contact sheets and `work/` stay outside Git ([.gitignore](.gitignore)). The judges' ballots, the tally and the film judge's reports are kept as evidence ([evaluations](productions/holdshort/evaluations)).
