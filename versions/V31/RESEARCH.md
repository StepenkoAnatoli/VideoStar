# V31 research and production decisions

## Performance

[Animation Mentor, Tips and Tricks volume 1, page 17](https://content.animationmentor.com/pdfs/TipsAndTricks_Volume1.pdf#page=17) discusses body acting, eye direction and motivated blinks. In the first fox proof the star sat directly over the muzzle. We changed the arm angles, dropped the catch and advanced the object toward the camera. The revision adds an early flinch, an inspection tilt, an eye closure near the breath and a farewell. The ending uses a separate arm gesture while both boots stay planted. A sampled blink test and a gesture isolation test cover the transforms. They cannot measure emotion.

## Skeletons and asset pipelines

[Khronos glTF skinning tutorial](https://github.khronos.org/glTF-Tutorials/gltfTutorial/gltfTutorial_020_Skins.html) explains joint matrices and inverse bind transforms. Each V31 piece has a single rigid influence. The runtime evaluates local motion down a parent chain. For Blender, export each pose relative to its parent and rest translation, then bind vertex groups to bones at unit weight. Check pose matrices after keying at five separated frames. The rig preserves rigid shapes, including articulated limbs. Smooth skin deformation and cloth need a different binding and mesh topology.

[UniRig code on GitHub](https://github.com/VAST-AI-Research/UniRig) and [model card on Hugging Face](https://huggingface.co/VAST-AI/UniRig) are candidates for predicting skeletons and weights on unfamiliar meshes. This run used the authored topology because the generated parts already have known pivots and the runtime is CPU based. No UniRig weights were run. Before adopting automatic rigging, compare joint placement, elbow deformation, eye controls, boot drift and prop contact across unfamiliar characters. A plausible skeleton alone does not provide a performance.

## Color and environments

The color shortlist used Wada combinations 312, 320 and 225. Apply them as proportions, adjusting for the light.

- Forest, 312. Burnt orange #ae5224 and blue #005b8d became ginger #e66121 with teal #037c86. Darker trees leave clear space around the cheeks. A blue star changes to amber after the breath.
- Greenhouse, 320. Pink #f58e84, cream #f5ecc2, green #819238 and blue #a5c8d1 led to cream fur, a deep crimson coat, living green and a cyan wing accent.
- Observatory, 225. Red #cc1236 and muted purple #704357 suggested a berry cap and deep plum shadow. Gold rings repeat the clockwork bee and frame the landing.

[Studio Small 08](https://polyhaven.com/a/studio_small_08) and [Wood Table 001](https://polyhaven.com/a/wood_table_001) supply environment reflection and diffuse grain under [Poly Haven's asset license](https://polyhaven.com/license). The same meshes stay in world space across camera moves. The renderer uses shadow maps and a procedural atmospheric fade. The armature study rebuilds materials and lights separately in Cycles. Corrected reversed triangle winding by comparing each face cross product to the supplied vertex normals before import. The second still restored light to the muzzle, boots and eye surrounds.

## Production tradeoff

The previous product films spent 24 seconds on six beats. These tests use 12 seconds to isolate a single physical decision. Four three-second ranges can form continuous camera travel when the endpoints match. Voice runs locally with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M). A [separate recognizer](https://github.com/SYSTRAN/faster-whisper) flagged the possessive of Kit as “kids”. The updated line names the falling star instead. Compare comprehension with viewers before judging the pacing.
