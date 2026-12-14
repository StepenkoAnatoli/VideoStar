# V39 research and screening

## From repository behavior to a shot

The [FetchProof README](https://github.com/StepenkoAnatoli/Fetchproof/blob/74b9885278fd05e63593b1149d6a713c2047d86c/README.md#L12-L29) describes source collection and a research handoff. Its preflight gate is conditional. A pass cannot guarantee truth. The dog delivers one plan to a builder. The new copy asks who checked the facts and avoids the absolute commit claim in the original.

The [Holdshort README](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/README.md#L12-L39) puts eligibility and budget before selection. The waiting jet and green light make that ordering visible. The clearance graphic dramatizes the light. It is not a record of an executed model request.

## Design references

- [V38.1](https://github.com/StepenkoAnatoli/VideoStar/pull/29) scores a yellow object, finger proximity and other butterfly-specific properties. Some analysis windows extend to eight seconds. V39 preserves that benchmark and reuses V38's histogram, exposure, audio synthesis and mastering functions in a separate shorts module.
- [VBench](https://github.com/Vchitect/VBench) separates temporal consistency, motion and other perceptual dimensions. V39 exposes the underlying signals and missing evidence. It does not execute VBench or approximate its model scores.
- [OpenCV optical flow](https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html) informed the feature tracker. Corners that return more than 1.5 pixels from their start fail the forward/backward check. Fast motion, cuts and occlusion can also cause losses.
- [Grok generation](https://docs.x.ai/developers/model-capabilities/video/generation), [Wan 2.1 model card](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers), [Wan pipeline](https://huggingface.co/docs/diffusers/api/pipelines/wan) and [LTX pipeline](https://huggingface.co/docs/diffusers/api/pipelines/ltx_video) informed the provider-specific job parameters. A common prompt makes differences in camera and light auditable. Different frame rates, dimensions and random seeds still affect comparability.

## Measured results

| Input | Original finding | Edit and recheck |
| --- | --- | --- |
| FetchProof | The first classifier split the roll at the muzzle around 1.38–2.42 s. Joining aligned fragments removed that false alarm. Two separated sheets first register at 3.50 s. | Punch in at frame 82 (3.417 s) to hold on the dog's reaction. The extra roll remains outside the crop. The actual generation defect remains in the source. Measured mix moved from -22.04 to -14.18 LUFS. |
| Holdshort | Green pixels persist from 2.417 s. The original text crosses the cockpit. | Keep the upper copy to preserve the aircraft. Add routing status below, triggered by the source light, and a readable project address. The lower overlay changes the measured light threshold to 2.458 s. Mix moved from -19.25 to -14.08 LUFS. |

Both originals have 121 frames at 24 fps. Each master contains 120 frames, 1080 × 1920 with 48 kHz stereo AAC. The mix readings come from FFmpeg loudnorm. The comparison lasts ten seconds.

The initial fixed freeze penalty ranked the damaged dog clip above the original. Scaling the penalty with frozen duration restored the intended order. Final technical scores for edit, original and control were 100/61/40 for FetchProof and 100/91/71 for Holdshort. The latter control removes all chroma. These are regression fixtures used for tuning. A score of 100 means no configured penalty fired. No blind test, audience measurement or new model generation was performed.

The dog edit makes the handoff easier to follow but sacrifices much of the original full-height image. The plane keeps more motion context but still carries two typography styles. A clean generation pass would give both films more room. Next, test on unseen clips with a second prop of similar color, a false green reflection, and a subject walking behind an obstruction. Keep clip-specific thresholds separate from new holdout results.
