# Production research · 13 December 2026

## What could be reproduced?

The closest match to the Astra request is the [launch film](https://www.youtube.com/watch?v=i-dwTuumiPA). I interpreted “lunch” as “launch”. I could not establish its exact toolchain or prompt. Separate published examples give testable direction. [Strata](https://developers.openai.com/showcase/strata) uses a persistent subject across changes of scale. [Vesper House](https://developers.openai.com/showcase/vesper-house) describes Blender, controlled environment lighting and an authored camera path. The V30 experiment stays with one lamp from a tightly closed silhouette to a flower, then holds it through an uninterrupted move from overhead to a shelf view. A separate Cycles study uses the same geometry. This is an independent implementation.

## Tested components

| Source | Decision | Limitation |
| --- | --- | --- |
| [ModernGL](https://github.com/moderngl/moderngl) and [specular IBL](https://learnopengl.com/PBR/IBL/Specular-IBL) | Headless EGL, surface normals, light-space depth maps, six HDR cube faces and roughness-dependent mip selection. Rerender every frame. | Ordinary mipmaps approximate reflection blur. No full microfacet prefilter, global illumination or optical motion blur in the films. |
| [Studio Small 08](https://polyhaven.com/a/studio_small_08), [Wood Table 001](https://polyhaven.com/a/wood_table_001) and [terms](https://polyhaven.com/license) | Use CC0 HDR light and a real diffuse scan. Compare a polished clock, silver bobs and a lamp on wood. | The finish still needs close-up wear, a normal map and better edge filtering. |
| [Khronos WaterBottle](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/WaterBottle) and [trimesh glTF](https://trimesh.org/trimesh.exchange.gltf.html) | Test Microsoft's CC0 sample with imported mesh, UVs and material textures. Stage three moving hoops in a data file. | A 12-frame integration proof. Clear trademarks separately for commercial use. |
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) | Keep V28's local speech and check the decoded AAC mix using a separate speech recognizer. | Homophones and product names can be misheard. Use a human audition for the final choice. |
| [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) | Store the six editorial ranges and spoken text as references to the local master. Read the timeline back to check its duration. | The picture already contains the titles. |

## Candidate for a GPU workstation

[TRELLIS.2 on GitHub](https://github.com/microsoft/TRELLIS.2) and [the Hugging Face checkpoint](https://huggingface.co/microsoft/TRELLIS.2-4B) offer a route from an approved concept image to textured geometry. The upstream instructions call for an NVIDIA GPU with at least 24 GB. This CPU run did not execute the model. Before using a result, inspect the back and underside, repair contact and scale, flatten to a single UV atlas, check materials under neutral light, and compare the silhouette against the design from all six cameras. A mesh still needs a performance rig for acting. No model weights ship here.
