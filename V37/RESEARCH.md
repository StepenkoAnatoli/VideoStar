# Research behind the rebuild

## Why replace the rig?

In [V36 anime.py](https://github.com/StepenkoAnatoli/VideoStar/blob/ac7fb67e1a3d8daa17b7fa9c067ae1bb4d34cb20/V36/anime.py) the neck moved with the body while the head had an independent transform. Smoothing the curves would still leave separate surfaces. The new renderer uses one weighted body and calculates each child transform around the parent-transformed bind pivot.

| Source examined | Decision |
| --- | --- |
| [MakeHuman assets at a8bc2d5](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) and [license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md) | Use the CC0 base, three adult female targets, default skeleton and matching weights. Pin the six files by SHA-256. Retain native vertex numbering for the fingertip. No MakeHuman application code or binary assets are committed. |
| [MPFB rig service](https://github.com/makehumancommunity/mpfb2/blob/master/docs/services/rigservice.md) and [MakeHuman facial pose units](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/poseunits/face-poseunits.json) | Separate the skeleton from acting cues. Use independent eyelid, cheek, jaw and gaze timing. Pose-unit files served as references only. |
| [CMU skinning reading list](https://graphics.cs.cmu.edu/nsp/course/15464-s19/www/lectures/lecture06SkinningReferenceList.pdf) and [Blender subdivision](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/subdivision_surface.html) | Use dual quaternions with parent-relative sign consistency to reduce joint collapse. Subdivide after posing and rebuild normals each frame. |
| [HUGS-Human on Hugging Face](https://huggingface.co/datasets/MingruiYu/HUGS-Human) | Inspect object contact from a second view and track a single hand landmark. No motion data, MANO models or dataset samples are included or used to drive the performance. |
| [Animation Mentor on anticipation](https://www.animationmentor.com/blog/anticipation-the-12-basic-principles-of-animation/) | Let the eyes lead, pause at contact, lift on an arc and delay hand relaxation until departure. Use the unbroken take to expose problems. |
| [Cycles sampling and denoising](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/sampling.html) | A local Blender 4.3.2 test reported no OpenImageDenoise support. The delivered frames use a custom EGL rasterizer, GGX shading adapted from V36, filtered shadows, a moving warm light, procedural background and spatial supersampling. No path tracing or skin scattering simulation. |

A useful next test is the same reach from a side camera with a rigid object that needs opposition of the thumb and index finger. Compare fingertip separation and surface penetration before scoring how convincing the grasp looks.
