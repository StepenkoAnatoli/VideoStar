# V38 · First Light, rebuilt

V38 replaces the V37 production method. V37 drew a MakeHuman mesh with a custom OpenGL rasterizer. V38 treats the film as data and drives a generative video model with a beat-timed shot plan. It then checks, finishes, scores and corrects the result in a loop. The same eight-second butterfly brief from V37 was used for the comparison.

**Result:** the v6 improvement round scores **7.73 / 10**, up from v5's **7.43**. v6 adds a walk-on landing, CC0 field recordings mastered to -14 and -16 LUFS, a grade, CAS sharpening and grain. Before that round, the final take scored **7.43 / 10** on the weighted rubric. The same scoring gives V37 **3.10** and the raw Grok Imagine text-to-video benchmark **5.95**. This is a good generative clip, not professional film. See [EVALUATION.md](EVALUATION.md).

| Document | Contents |
|---|---|
| [EVALUATION.md](EVALUATION.md) | Score table, timestamped defects, causes and fixes for each iteration, comparison with V37 |
| [RESEARCH.md](RESEARCH.md) | Survey of the tools with direct links, licences, hardware needs and verdicts |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Recommended production architecture, hardware and cost analysis, roadmap, and what was executed, researched or is only theoretical |
| [STORIES.md](STORIES.md) | Story treatments based on the actual GitHub repositories |
| [evaluations/first-light-scores.json](evaluations/first-light-scores.json) | Machine-checked scores and defects |
| [lessons.jsonl](lessons.jsonl) | Prompt rules learned from defects and reused by the compiler |

## Run

Requires Python 3.11+, NumPy and FFmpeg.

```bash
cd versions/V38
python -m unittest -v                                         # 23 tests (autoscore tests need opencv-python-headless<5)
python -m videostar plan "<one sentence>" -o plan.json        # prompt -> shot plan
python -m videostar compile productions/first-light.json      # plan + lessons -> backend jobs
python -m videostar qc take.mp4 --duration 8                  # resolution, fps, cuts, static stretches, flicker, audio
python -m videostar sound productions/first-light.json mix.wav
python -m videostar finish productions/first-light.json take.mp4 mix.wav master.mp4
```

The compiled jobs match the fields of the Grok Imagine `GenerateVideo` tool: prompt, first-frame image, duration and resolution. The agent runs the job and saves the result. Then `qc`, `sound` and `finish` run locally. `scripts/finish_takes.py` and `scripts/compare.py` rebuild every delivered master and comparison from the raw takes.

`scripts/build_take.py <raw> <stem> productions/first-light-v6.mix.json` builds a take with the licensed mix (sources listed in `audio-licenses.json`). `videostar.autoscore` ranks candidates by butterfly flapping, colour drift, parallax, face detail and splice seams.

All video, audio, images and model weights stay outside Git ([.gitignore](.gitignore)).
