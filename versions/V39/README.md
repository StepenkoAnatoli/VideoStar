# V39 · Repository shorts

A five-second film pipeline built on V38.1. Read a local README, choose a physical action, compile three camera treatments for each generator, rank imported or generated takes, finish the strongest one and check the encoded result. The checked-in [benchmark](benchmark.json) records the two supplied Grok clips and two negative controls. [Research and editorial decisions](RESEARCH.md) describes how to interpret it.

## Reproduce the offline experiment

Use Python 3.11+, FFmpeg with ffprobe, libx264, AAC, drawtext and loudnorm, and DejaVu Sans Bold and Mono. Set FONT_DIR to the directory containing DejaVuSans-Bold.ttf and DejaVuSansMono.ttf if needed. From the root of VideoStar, point the three shell variables at the two local repository checkouts and the directory containing the original MP4s.

```bash
cd versions/V38
python -m pip install -r ../V39/requirements.txt
python -m unittest -v
python -m videostar.shorts "$FETCHPROOF/README.md" work39/FetchProof --input "$CLIPS/fetchproof-short-5s.mp4"
python -m videostar.shorts "$HOLDSHORT/README.md" work39/Holdshort --input "$CLIPS/holdshort-short-5s.mp4"
python ../V39/benchmark.py "$CLIPS" work39
python ../V39/compare.py "$CLIPS" work39
```

Use absolute paths. Keep output in the ignored work39 folder. The comparison uses the edited audio on the right. The benchmark creates a frozen and a grayscale copy in temporary directories. Run without Python optimization so assertions execute. Scores and file hashes can vary with the encoder and font versions. The recorded run used Python 3.12, NumPy 2.3.5, OpenCV 4.14.0.94 and Pillow 13.0.

## Directing another short

- Omit --input for an offline planning run. The output contains plan.json with README line references, source hash, three prompts and timed copy, plus nine entries in jobs.json. Only the treatment and optional --brief reach the video model. Review prompts before generation.
- The [catalog](treatments.json) contains two authored metaphors. At least five keywords must match. Unknown or tied material stops instead of guessing. Add a record with distinctive terms, its action, three lenses or viewpoints, three contiguous caption intervals covering seconds 0–5, palette, brand, notes and checks. Adapt the owner label in edit.py if using a different GitHub account. Inspect the match before release. An unrelated README with similar keywords can still match the wrong project.
- Use --spec path/to/edited-plan.json to replay an edited plan. --input accepts multiple videos of the **same** action. Supply full five-second constant-frame-rate portrait clips. Use --clean for new footage. The default imported layouts accommodate the supplied burned-in captions. They are specific to these two edits.
- The best take is selected by technical penalties, with ties retaining input order. A second pass checks the encoded master. review.json includes candidate measurements, remaining issues, corrective prompt suggestions and manual review tasks. A person still needs to judge the claim, performance and cut. There is no automatic posting.

## Optional generation

The offline commands above require no GPU or API account. Use an empty output directory for each generation run.

| Switch | Optional environment | Request |
| --- | --- | --- |
| --generate wan | CUDA, bfloat16-capable PyTorch, Diffusers, transformers, accelerate, sentencepiece, imageio and imageio-ffmpeg | Wan 2.1 1.3B at 480 × 832, 81 frames at 16 fps |
| --generate ltx | Same GPU stack | LTX-Video at 512 × 896, 121 frames at 24 fps |
| --generate grok --allow-paid | xai-sdk configured via XAI_API_KEY | Three billable five-second 9:16 requests at 1080p |

The optional --retry switch can add **one** generation request for a defect in the highest-ranked take. It appends corrective directions, then reranks the new and existing takes. Audio, dimensions and cadence alone do not trigger a paid retry. No provider ran in the recorded experiment. Provider interfaces, availability, hardware budgets and model licenses should be checked before a live deployment. Lower frame rates are conformed by frame repetition and higher rates by sampling. Upscaling cannot recover missing detail.

## Adding evaluation rules

The central image band is measured for cuts, prolonged near-still frames, exposure flicker and forward/backward feature tracking. A prop profile can use an HSV range (kind hsv with low and high triples), a normalized vertical region, minimum width, aspect ratio and a maximum simultaneous count. The example paper classifier is calibrated to cool white paper. For a signal profile set a hue range, vertical region, minimum fraction and expected onset window. Time intervals are half-open in seconds. Hue uses OpenCV's 0–179 scale.

Optional --landmarks accepts a JSON mapping from input basename to zero-based frame number strings. Supply inner corner, outer corner and pupil per eye with a target in the same 2D coordinates.

```json
{"actor.mp4":{"18":{"eyes":[[[20,40],[38,40],[33,40]]],"target":[90,40]}}}
```

This estimates direction disagreement for a sustained quarter second. It does not extract landmarks, infer 3D gaze or transfer source coordinates through a crop. For these inputs the dog's attention was left for manual review and the aircraft has no applicable gaze target.
