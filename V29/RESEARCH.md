# V29 production research • 13 December 2026

## What can actually be learned from the Astra film?

I interpreted “lunch video” as the launch video. The closest primary match is [OpenAI’s December 11 upload](https://www.youtube.com/watch?v=i-dwTuumiPA). Its description credits GPT-6.3 Astra with the film. The upload and [release article](https://openai.com/index/introducing-gpt-6-3-astra/) do not establish the individual renderers, music source, exact prompts, number of passes, hardware or production cost of that specific film. The article describes analyzing audio and movements together. That is useful for checking timing. It does not establish the means of synthesis. I could inspect the public description and showcase breakdowns. I did not audit a downloadable master of the launch video. Claims of an exact one-prompt recipe would exceed the evidence.

The strongest reproducible examples are separate OpenAI projects with public starter prompts and sequences of changes.

| Production | Documented direction | V29 experiment and check |
| --- | --- | --- |
| [Vesper House](https://developers.openai.com/showcase/vesper-house) | A Blender assignment establishes the mood, architecture, Cycles stills and a signature path through rain-streaked glass. The project credits Poly Haven for scans and a sky image. | Start with a surface under bad weather. Pull back to establish the product and link its map to mountain geometry. Inspect the bead against both graphite and light. |
| [Strata](https://developers.openai.com/showcase/strata) | Follow a persistent object through successive changes of scale in a browser experience. | Follow the same edit estimate from a counter into the machine, back to the counter and to the stop mechanism. Check that the total survives the cut. |
| [The Little Door](https://developers.openai.com/showcase/the-little-door) | The brief asks for a custom Metal renderer, camera inertia, emotional timing and iterative review. Later notes connect the opening and closing action. | Write a question that can be answered visually. Let the viewer compare the same invoice twice, watch the exception get stamped and see the original continue separately. |
| [After the Rain](https://developers.openai.com/showcase/after-the-rain) | Follow a drop from cause to visible transformation, then adjust weight, transitions and sound together. | Test the moving bead, meter flip and press as isolated events. Compare event time with Foley. |

The portable part of the process is a brief that grants creative freedom while specifying the emotional turn, a physical action, constraints, technical proof and a finish review. The agent can build a scene representation, inspect selected frames and change a specific action before rerendering. Stop if the result still needs a new set or unsupported operation. Preserve the original for comparison.

## Repository review

| Resource | What is useful | Decision |
| --- | --- | --- |
| [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) | Interchange of editorial cuts with external media references. | Integrated 0.18.1. Write and read back a picture track with shot boundaries and one audio track. The references point to a local flattened master, so the tracks do not restore the original 3D layers. |
| [BlenderProc keyframes](https://github.com/DLR-RM/BlenderProc/blob/main/docs/tutorials/key_frames.md) | Reuse geometry and change frame state and cameras. | Use Blender's API directly. Keep the scene loaded across each batch, render normal and albedo guides alongside the image. No dependency on BlenderProc. |
| [Infinigen](https://github.com/princeton-vl/infinigen) | Procedural scene generation through reusable components and seeded variation. | Use a small original fractal landscape and material vocabulary. No imported generators. Full environment generation requires a separate compute test. |
| [Remotion](https://github.com/remotion-dev/remotion) | Time-indexed composition and reusable type animation. | Apply frame-indexed composition locally. No browser runtime or Remotion dependency. Recheck its company license before commercial integration. |
| [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx) and [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Fast local speech with controllable voices. | Reuse V28 speech generation. Separate spoken and printed money. Compare the mix with text and review pronunciations. Synthetic voices can still flatten dramatic beats. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) | Small independent English transcription pass. | Decode the final AAC with FFmpeg. Use the transcript to find problems, never to certify a performance. |
| [LTX-2](https://huggingface.co/Lightricks/LTX-2/blob/main/README.md) | Joint audiovisual generation and distilled variants. | Future test for background inserts, with GPU, model license and cost checks. Keep product text, counted objects and control states deterministic. No inference run here. |
| [FLUX.1 schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell) | Fast iteration on reference stills. | Consider for development boards after reviewing terms and hardware. No generated still used as an animated 3D object. |

[Poly Haven asset terms](https://polyhaven.com/license) are useful for future material studies. This run uses original procedural materials. [Blender denoising guide](https://docs.blender.org/manual/en/latest/compositing/types/filter/denoise.html) describes auxiliary inputs. V29 uses the existing guided CPU filter, a separate implementation. [OpenCV flow](https://docs.opencv.org/4.x/de/d4f/classcv_1_1DISOpticalFlow.html) is an approximation between camera samples. Rotations, transparency and occlusion are difficult. Inspect the stamp, dial and gear teeth before approving. Render every frame for a master.

## Art direction

- **Field One** uses Wada combination 340 for warm orange against cool green-black, lifting the sky toward daylight. The hypothesis is that hikers understand a saved offline map when the handset wakes in rain. A fictional concept, with no connectivity or weatherproofing claims.
- **Holdshort** takes the light green and teal of 291 into brass and dark enamel. The visual metaphor reconstructs a single candidate with hypothetical costs. [Holdshort](https://github.com/StepenkoAnatoli/Holdshort) documents cost-aware routing including verification. The machine is an illustration. No provider invocation or claim of recorded savings.
- **The Duplicate** shifts 345's blue-green and russet toward warm paper, red ink and teal alloy. Fictional records make the review decision observable. A possible duplicate gets held for a person. No assertion of fraud or automatic rejection.

Review opening, legible action, motion, sound timing and usefulness separately. Compare decoded V28 and V29 frames. Record the risk that remains even in the winning cut.

## Follow-up asset experiments

- [TRELLIS source](https://github.com/microsoft/TRELLIS) and [image model](https://huggingface.co/microsoft/TRELLIS-image-large) are promising for an initial prop mesh. The cited implementation specifies an NVIDIA GPU with at least 16 GB. Before filming, inspect the silhouette, remove hidden geometry, check back faces and replace illegible logos. Export a self-contained GLB. Tested the local GLB handoff separately using an original procedural torus. No TRELLIS weights used.
- [Nerfstudio](https://github.com/nerfstudio-project/nerfstudio) is a separate option when real multi-view imagery is available. Its documented CUDA dependency and capture requirement make it a poor first step for a made-up device on this CPU runner.
- [SAM 2](https://github.com/facebookresearch/sam2) and the [small checkpoint](https://huggingface.co/facebook/sam2.1-hiera-small) could track a supplied live-action prop. Start with manually inspected masks at occlusions. Blender object IDs are preferable for a scene we already control. No segmentation model was needed for these films.
- [Stable Audio Open](https://huggingface.co/stabilityai/stable-audio-open-1.0) is a possible source of isolated textures under its own community terms. Check usage rights and expense before deployment. The films here use code-synthesized Foley and music.

Before adopting any generator, compare it with the direct-render version of the same brief. Track total GPU minutes, approval time, incorrect product features in close-up, continuity at the cut, captions and intelligibility. A single beautiful output does not establish reliability.
