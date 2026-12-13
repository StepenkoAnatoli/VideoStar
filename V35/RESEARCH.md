# Research and direction

## What went wrong in V34

The bear, rabbit and fox shared the same large eyes, curved silhouettes, short limbs and studio material setup. Varying the set kept the cast recognizable. It also made the films look like episodes of one series. The source repository disappeared behind the analogy. This time the decision itself supplies the conflict. The film names the project and case from the opening, keeps a legible outcome and uses a different rendering treatment for each candidate.

## Evidence from Holdshort

I ran the [pinned suite](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py) and inspected its gate runner and terminal classifier. The suite reported 94 passing assertions across 57 fixture IDs. The separate proof script replays three decisions and compares the result with a small local JSON record. This is a test implementation of policy. The [README](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/README.md#how-it-works) and [policy](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/skills/holdshort/SKILL.md) distinguish host responsibilities from routing.

| Case | Input and verified result | Creative decision |
| --- | --- | --- |
| [S03](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py#L240-L244) | Local-only typo task, cloud S as sole candidate. Gate 1 blocks. | Animate a proposed file route inside a corridor. Show the barrier before transmission. No cloud upload takes place. |
| [S08](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py#L269-L274) | Work bound 6¢, mandatory review bound 5¢, cap 10¢. Gate 4 blocks. | Ten sockets accept the first ten cents. The red eleventh cannot fit. Amounts are illustrative bounds from a fixture, not charges. |
| [S10](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py#L282-L286) | Execution completed, verification supplied as unverified. Classification stays unverified. | Distinguish the worker's claim from evidence. The developer holds the release. Holdshort does not independently inspect a real test log or automatically cancel deployments here. |

## GitHub and Hugging Face research

| Reference | Production decision |
| --- | --- |
| [MakeHuman](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482) and [asset terms](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md) | Use the explicitly CC0 marked base mesh and two male face targets. Offset around eye landmarks, select head and neck triangles, recompute normals and add original glasses, iris geometry, eyebrows, hair and headphones. Pin the three asset hashes. No MakeHuman program code is bundled. |
| [Filament materials](https://google.github.io/filament/Materials.html) and [Poly Haven Studio Small 08](https://polyhaven.com/a/studio_small_08) | Separate metal reflectance, roughness, broad key and warm side illumination. Reuse the environment for brass and glasses. The custom GLSL uses empirical highlights, procedural beard density and local color masks. Skin lacks true subsurface transport and the renderer does not calculate global illumination. |
| [Unity Toon Shader](https://github.com/Unity-Technologies/com.unity.toonshader) | Separate three tonal regions and a cool rim. Use graphic hair clumps with delayed rotation and ink boundaries from screen-space edges. Custom mesh and shaders, no Unity assets. |
| [SPECSIA-15K card](https://huggingface.co/datasets/Kyu0528/SPECSIA-15K) | Its paired-view approach informed a check across camera angles. Inspect the far iris, bangs and silhouette in front and three-quarter views. No dataset or trained stylizer used. |
| [Audio2Face Claire](https://huggingface.co/nvidia/Audio2Face-3D-v2.3.1-Claire) and [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Claire is a reference for a future facial rig. This run uses local Kokoro through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), extracting encoder phone timing for the jaw and mouth shapes. The mouth is substantially simpler than a blendshape model. No Claire inference. |
| [OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) | Keep a common output transform for comparison. The current pipeline uses shader tone mapping with BT.709 tagging and matrix conversion through FFmpeg. It does not use an OCIO or calibrated ACES pipeline. |
| [Whisper tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) | Check the encoded mix. Confusion between “old” and “all” prompted a rewrite to “Every test passed.” A second pass on the anime voice made the route decision easier for the recognizer. Human listening remains outstanding. |

The strongest remaining product test would be a blind screening against the old films. Ask viewers for the input, policy decision and subsequent human action before showing the source. Track comprehension separately from aesthetic preference and replay rate.
