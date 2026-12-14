# VideoStar 17 · The last train

> Since the December 2026 reorganisation this guide lives in `versions/V17/`. Commands below that begin with a version folder (such as `V17/`) or mention the repository root run from the `versions/` folder.

[Illustrated study](Studio-V17.pdf) · [Collected guide](Complete-V17.pdf) · [Research notebook](research.md) · [Decision](selection.json) · [Carry forward](memory.json)

![Six successive moments in the train station](PipPlus.jpg)

Pip sees a six-cent job, a ten-cent limit and one last train. Required verification can add five cents. Holdshort blocks the simulated dispatch. The budget stays intact as the train leaves. All figures are illustrative maximum costs. Nothing was charged. No audience or independent reviewer has scored the films.

## What to compare

| Treatment | Editorial score | What matters at phone size |
|---|---:|---|
| [Clockwork Factory](Factory.jpg) | 77 | The press lands above two readable prices. |
| [Pip’s Impossible Delivery](Pip.jpg) | 90 | A deadline gives the refusal a consequence. |
| [The Vault](Vault.jpg) | 74 | One red coin passes the two level marks. |

The first Pip cut is a comparison candidate. Use **Final** for the revised cut. The automatic pass closes a 1.9 mm foot gap and a 0.1 mm ribbon gap. Minimum projected price width rises from 44.75% to 56.01% of the image. The directed pass adds a lit carriage, a departure insert, a leading glance and a farewell. Clean omits editorial type and retains the physical lettering and music. The English SRT files describe on-screen copy. There is no dialogue.

V16 earned 92 in its original editorial review. Its 24-second narrated film includes 84 frames of a closing portrait. V17 replaces that ending with a performance. Judgments of novelty, comprehension and pacing remain separate from the [decoded V16 baseline](Final-V16.json) and the [new audit](Final-V17.json). There is no measured audience winner.

## Rebuild

Use Blender 4.3.2, Python 3.12 with numpy, scipy, Pillow and moderngl, EGL/OpenGL 3.3, FFmpeg with libx264 and ffprobe. Run `bash V17/build.sh` in a fresh working copy. The production kit includes already generated scenes. Move its work folder aside before rebuilding. In Blender scrub frames 1 through 360. The virtual sets, cameras and actions are editable. OpenGL renders evaluated meshes. Captions and synthesized sound are added separately.

For the full-resolution path-tracing studies, run from V17 after building.

```sh
blender -b work/Pip/Pip.blend -t 8 -P bench.py
python denoise.py
blender -b work/PipPlus/PipPlus.blend -t 3 -P motion.py
python guide.py
```

The guide needs ReportLab, PyMuPDF and the previous collected guide, Complete-V16.pdf, which is in the repository's versions/V16/ folder. The first recorded benchmark used the earlier station blocking. The revised comparisons use the delivered PipPlus set. Four-sample CPU Cycles is visibly noisy. This installation lacks OpenImageDenoise. See [benchmark](benchmark.json) and [shutter trials](motion.json). The finished films are animated 3D raster renders with filtered shadows and selective multi-time sampling. Only the Cycles tests trace global illumination. The authored contacts and stereo sound do not require a physics or game engine.

## Acceptance and limits

Keep real 3D mandatory for future work. [Scene verification](inspect_scene.py) reopens four Blender files and compares sampled mesh and camera matrices. [Geometry](geometry.py) checks designated support pairs, card projection and movement. [Picture and audio](audit.py) sample every frame at phone size within each shot, flagging low contrast, bright clipping, jumps and still pairs. Frame numbers in the audits start at zero. Shot cuts are excluded from motion differences. [Gate](gate.py) tests the release and records candidate issues. These are targeted checks. Arbitrary intersections, gesture quality, identity continuity and physical accuracy still need visual review. The revision controller handles the Pip set only.

The PR contains no audio or video. The external production kit adds the movies, previews, editable scenes, Cycles frames, sound stems and QA stills. The original scene builders and synthesis code are included here. Font licenses accompany the typefaces.
