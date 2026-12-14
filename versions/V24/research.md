# V24 | Directing across media

## Question and prior

Can the studio change the way a story moves, even if we remove its color and frame shape? The V23 master uses sculpted 3D characters, a vertical frame, a theatre, fast reverses and musical dialogue. The three V23 drafts had the same 15-second duration, orientation and common render infrastructure. Keep shot checks, synthetic casting and the existing scoring weights. Vary the methods that determine the image. Use nine independent direction fields in styles.json and store approved choices locally with --keep.

## Production experiments

### Exposure and silhouette

[OpenToonz scene setup](https://opentoonz.readthedocs.io/en/latest/setting_up_a_scene.html), [Krita animation timeline](https://docs.krita.org/en/reference_manual/dockers/animation_timeline.html) and [Grease Pencil animation tools](https://docs.blender.org/manual/en/latest/grease_pencil/animation/tools.html) suggest separating the exposure of drawings from the camera and independently scheduling foreground and background levels. This preserves a readable pose while faster elements carry the motion.

In The Last Train, Cairo redraws every path at output size. Hair and fabric accents update at 12 Hz. Rain, a moving train, the camera and skyline have independent transforms. Stage a cool station against a warm window. The red scarf is the shared trait of two generations. Introduce a pale folded bird before the first line. Reverse the mother's eyeline and send back a red-winged bird in the revision. The saved art is executable drawing code. These are limited-animation cels with repeated facial designs and a small pose vocabulary. A new cast requires new drawings.

### Reflection and assembly

[PBRT on reflection and transmission](https://www.pbr-book.org/3ed-2018/Reflection_Models/Specular_Reflection_and_Transmission) explains why incidence angle matters to the reflective edge of a transparent surface. [Cycles light paths](https://docs.blender.org/manual/it/2.80/render/cycles/render_settings/light_paths.html) informed the cost trade-off around difficult caustics.

A Second in Eternity uses a separate analytic ray renderer. It intersects a spherical droplet, concentric cylinders, dial and hand planes and curved arrays of links. The first interface uses a relative index of 1/1.333 and an angle-dependent reflection approximation. A sharp strip in the reflected environment sweeps the fluted rim. Gear, bezel, hand and bracelet motion have separate landing cues. Render at twice each delivery dimension and downsample. The first full view needed a bracelet and crown to identify the product. This is a fabricated design. Gear teeth are shaped planar cutouts, the water is an animated optical boundary and assembly follows eased paths. No validated escapement, fluid solver, real sapphire transport or claim of photorealism.

### Pose cadence and comedy

[Dragonframe's guide](https://www.dragonframe.com/download/Using%20Dragonframe%202025.pdf) describes frame rates and holds. [Aardman's discussion of clay animation](https://aardman.com/film-tv-games/morph/) is a medium reference only. [Blender's sampling manual](https://docs.blender.org/manual/en/4.2/render/cycles/render_settings/sampling.html) informed the sample budget.

The Uncooperative Moon uses Blender meshes, sculpted irregularities, bump textures, softbox lighting and a practical light cue. The moon refuses to get up, lends one spark to the lighthouse and returns to sleep. Hold each exposure twice. The saved scene uses constant keys and the encode duplicates 360 ray-traced exposures to 720 frames. At 640 × 360 with three Cycles samples the result has visible grain. A spatial and temporal noise filter precedes the stepped conversion. Some punctuation is lost when wide shots reduce the keeper to a few pixels. Test by muting the sparking bulb gag. This is digital stop-motion styling, with no physical clay shoot.

## What to integrate

| Candidate and primary material | Decision for this build |
|---|---|
| [OpenUSD composition](https://openusd.org/release/api/pcp_page_front.html) | Preserve asset, staging and cut decisions separately where possible. A Blender file and JSON cut list ship here. USD exchange remains untested. |
| [ControlNet](https://github.com/lllyasviel/ControlNet), [ComfyUI](https://docs.comfy.org/), [LTX](https://github.com/Lightricks/LTX-Video), [Wan](https://github.com/Wan-Video/Wan2.2) and [HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo/blob/main/README.md) | Pose-conditioned generation merits a repeatability test. GPU memory, model-specific terms, duration and identity stability must be established per model. This CPU run used local geometry and drawing paths. No model comparison is claimed. |
| [FLUX.1 dev](https://huggingface.co/black-forest-labs/FLUX.1-dev), [Stable Diffusion](https://stability.ai/license) | Check terms for each exact checkpoint and deployment before commercial production. No diffusion weights or outputs were needed here. |
| [MetaHuman Animator](https://dev.epicgames.com/documentation/en-us/metahuman/metahuman-animator), [Mixamo](https://helpx.adobe.com/in/creative-cloud/faq/mixamo-faq.html), [Rokoko](https://support.rokoko.com/hc/en-us/articles/14843715531281-Rokoko-Studio-2-4-0) | Humanoid capture and retargeting warrant a separate human performance test. The moon and paper bird use purpose-built controls. |
| [Kokoro voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md), [Chatterbox](https://github.com/resemble-ai/chatterbox/blob/master/src/chatterbox/mtl_tts.py) | Keep a voice bank and pronunciation track separate. We reused the pinned local English Kokoro export and evaluated three blends per line. Hebrew was tested for onscreen type only. |
| [FFmpeg filters](https://www.ffmpeg.org/ffmpeg-filters.html) | Use time-based overlays and a loudness pass. Measure decoded AAC separately. A target is not a measured result. Preserve portrait geometry when cutting landscape reels. |

## Evidence

The shot logs store inclusive frame ranges, the lowest horizontal detail frame, minimum grayscale contrast and the largest adjacent-frame difference. These are prompts for inspection. Stillness is expected in the miniature. The classifier in diversity.py takes square center crops at one frame per second, removes color and computes brightness and horizontal and vertical edge quantiles. Even-indexed samples fit four means. Odd-indexed samples are assigned to the nearest standardized mean. 37 of 47 correct includes six clay frames called watch and three watch frames called V23. Adjacent seconds can depict the same shot. The result describes this material and cannot predict performance on unseen films.

Score each draft 1 to 5 for story, silent clarity, acting, craft and novelty, then apply the V23 weights. The anime's recurrence and reversal earned 91. The moon's quick reactions earned 86, with the lamp fault harder to infer silently. The watch earned 79. Its assembly is legible with sound off, but a 20 percent acting weight penalizes product work. Reweight only in a separate commercial experiment. The reference draft scored 89. No score was assigned to either revised film.

Next audience protocol: randomize one grayscale excerpt per film without titles. Ask viewers to group by perceived production style, then show full films in balanced order. Ask what the daughter receives, why the moon opens an eye and when the product became recognizable. Capture first-watch confusion, playback problems, drop time and preference separately. No responses or platform analytics were collected.
