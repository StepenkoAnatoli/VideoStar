# Research

Status labels: **Executed** means it ran on this box during V38. **Checked** means I opened the primary page this session. **Background** means prior knowledge that I did not re-verify. Licences and hardware figures come from each project's README unless marked otherwise.

## Box under test

8 vCPU, 15 GB RAM, **no GPU**, 106 GB free disk. This rules out local inference for every modern open video model at useful speed. It also rules out GPU path tracing.

## Generative video

| Project | What it is | Hardware (README) | Licence | Verdict for VideoStar |
|---|---|---|---|---|
| Grok Imagine ([docs](https://docs.x.ai/docs/guides/video-generations)) | Built-in text, image, keyframe and reference-to-video | Hosted | App tool | **Executed.** 11 clips. 1080p for text-to-video and image-to-video, 720p when keyframes or references are used. Outputs measured 1920×1056 or 1920×1088 at 24 fps. Best quality reachable here. |
| [Wan 2.1](https://github.com/Wan-Video/Wan2.1) / [Wan 2.2](https://github.com/Wan-Video/Wan2.2) | Open text-to-video and image-to-video (1.3B, 5B, 14B) | T2V-1.3B "requires only 8.19 GB VRAM". TI2V-5B at 720p runs on a 24 GB RTX 4090. 14B is listed for 80 GB GPUs | Apache-2.0 | **Checked.** Strongest open choice for a rented GPU. Not runnable here. |
| [HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) and [I2V](https://github.com/Tencent-Hunyuan/HunyuanVideo-I2V) | 13B open video | 45 GB minimum at 544p, 60 GB at 720p, 80 GB recommended | Tencent Hunyuan Community Licence with territorial limits | **Checked.** Data-centre GPU only. |
| [LTX-Video](https://github.com/Lightricks/LTX-Video) | Fast DiT video (2B and 13B, distilled and fp8) | Consumer GPU and real-time claims for distilled fp8 | OpenRAIL-M or LTXV licence | **Checked.** Best for fast previews on a single consumer GPU. |
| [CogVideoX](https://github.com/THUDM/CogVideo) | 2B and 5B open video | diffusers BF16 from about 5 GB with offload (slow) | 2B Apache-2.0; 5B under its own licence | **Checked.** Older; quality below Wan 2.x. |
| [Open-Sora](https://github.com/hpcaitech/Open-Sora) | Open training and inference stack | Multi-GPU | Apache-2.0 | Background |
| [Wan2GP](https://github.com/deepbeepmeep/Wan2GP), [ComfyUI](https://github.com/comfyanonymous/ComfyUI), [ComfyUI-WanVideoWrapper](https://github.com/kijai/ComfyUI-WanVideoWrapper) | Low-VRAM runners and node graphs | Down to about 6–8 GB GPUs | Open | **Checked.** Likely runtime for a rented GPU. |

## Character performance, faces and lip sync

| Project | Use | Licence notes | Verdict |
|---|---|---|---|
| [LivePortrait](https://github.com/KwaiVGI/LivePortrait) | Retarget a driving face video onto a portrait | Code MIT; some bundled face models are non-commercial | Good for dialogue close-ups. Needs a GPU for speed. |
| [Hallo3](https://github.com/fudan-generative-vision/hallo3), [HunyuanVideo-Avatar](https://github.com/Tencent-Hunyuan/HunyuanVideo-Avatar) | Audio-driven talking heads and bodies | Research or community licences | Candidates for the dialogue stage |
| [SadTalker](https://github.com/OpenTalker/SadTalker), [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) | Older lip sync | Wav2Lip is non-commercial | Superseded |
| [NVIDIA Audio2Face-3D](https://github.com/NVIDIA/Audio2Face-3D) | Audio to 3D facial animation | Open-sourced by NVIDIA; check the model licence | Use for the 3D track (drives blendshapes) |
| [AnimateAnyone](https://github.com/HumanAIGC/AnimateAnyone), [Moore-AnimateAnyone](https://github.com/MooreThreads/Moore-AnimateAnyone), [MimicMotion](https://github.com/Tencent/MimicMotion), [UniAnimate](https://github.com/ali-vilab/UniAnimate) | Pose-driven character video | Research | Pose control for generative shots. This is how real motion capture can steer a video model. |

## Programmable 3D

| Project | Use | Licence | Verdict |
|---|---|---|---|
| Blender [Cycles](https://docs.blender.org/manual/en/latest/render/cycles/index.html) / [EEVEE](https://docs.blender.org/manual/en/latest/render/eevee/index.html) | Path tracing and real-time rendering | GPL | **Executed.** Blender 4.2.5 LTS headless. Cycles CPU at 64 spp with OIDN at 1080p took **265 s per frame** on a toy scene (subdivided head, 20k hair strands, sky, depth of field). EEVEE Next with software GL took **87.5 s per frame**. These pages returned 403 to the fetcher. |
| [MPFB 2](https://github.com/makehumancommunity/mpfb2) | MakeHuman inside Blender with rigs and skin and eye materials | GPL code, CC0 assets | Best open human base for a 3D track |
| [MB-Lab](https://github.com/animate1978/MB-Lab) | Blender character generator | AGPL code, separate asset licence | Alternative |
| VRM ([spec](https://vrm.dev/en/), [Blender add-on](https://github.com/saturday06/VRM-Addon-for-Blender)), VRoid Studio | Anime avatars with spring bones and expressions | Open spec | Best path for a deterministic anime 3D track |
| [Rigify](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) | Production rig generator in Blender | GPL | Replaces V37's hand-built rig |
| [Rokoko Studio Live for Blender](https://github.com/Rokoko/rokoko-studio-live-blender) | Motion capture retargeting | Free add-on | Retargeting |
| [SMPL-X](https://smpl-x.is.tue.mpg.de/) ([code](https://github.com/vchoutas/smplx)), [MANO](https://mano.is.tue.mpg.de/), [FLAME](https://flame.is.tue.mpg.de/) | Parametric body, hand and face models | **Non-commercial** research licences | Good for analysis and pose estimation. Do not ship. |
| [MetaHuman](https://www.unrealengine.com/en-US/metahuman) | Best real-time digital humans | Epic licence | Needs a strong GPU and Unreal. 403 to the fetcher. |

## Motion

| Source | Use | Verdict |
|---|---|---|
| [CMU MoCap database](https://mocap.cs.cmu.edu/) (fetch failed this session) and the [Ubisoft LaFAN1 dataset](https://github.com/ubisoft/ubisoft-laforge-animation-dataset) | Real captured motion | LaFAN1 is CC BY-NC-ND (non-commercial) |
| [Motion-Matching](https://github.com/orangeduck/Motion-Matching), [AI4Animation](https://github.com/sebastianstarke/AI4Animation) | Data-driven locomotion | For interactive or long shots |
| [MDM](https://github.com/GuyTevet/motion-diffusion-model), [MoMask](https://github.com/EricGuo5513/momask-codes) | Text to motion | Prompt to body motion for the 3D track |
| [ASE](https://github.com/nv-tlabs/ASE) | Physics-based character skills | Research |

## Sound

| Source | Use |
|---|---|
| [MMAudio](https://github.com/hkchengrex/MMAudio) | Video-to-audio Foley synchronized to the picture. Top candidate with a GPU. |
| [AudioCraft](https://github.com/facebookresearch/audiocraft) | MusicGen and AudioGen. The weights are CC BY-NC. |
| [Piper](https://github.com/rhasspy/piper), [F5-TTS](https://github.com/SWivid/F5-TTS) | Local TTS for dialogue (check each voice's licence) |
| [Freesound](https://freesound.org/help/faq/) | Recorded effects. Filter to CC0 for commercial use. |
| `videostar/audio.py` | **Executed.** Original procedural layers. No licence needed. |

## Craft references (background)

The rubric and the iteration rules follow standard animation and cinematography principles. The eyes lead the head, and the head leads the shoulders. Anticipation comes before the reach. A camera move needs a reason, so the push-in follows rising interest. Departing objects should not cover the face at the emotional peak. The V37 RESEARCH.md already cites Animation Mentor on anticipation.
