# V32 production research

## Foot contact and joint deformation

The [Animation Mentor creature notes](https://content.animationmentor.com/pdfs/AnimationMentor_TipsTricks_Creatures.pdf#page=29) discuss blocking contact poses and how the hips drive a walk. Here the bipeds advance with alternating stance and swing. Lateral hip shift follows the supporting boot. One foot stays fixed while the other moves through an arc. The first and last strides are shorter. The approaching actor takes six steps. For the lantern ending each performer takes five more, offset by 120 ms.

[Simple Two Joint IK](https://theorangeduck.com/page/simple-two-joint) motivates an analytic solution. Given hip and ankle targets, place the knee on the perpendicular bisector with a forward bend. Measure both segment lengths on every frame, and displacement between adjacent planted samples. This tests geometric contacts. It cannot establish convincing body weight on its own.

The [Khronos skinning tutorial](https://github.khronos.org/glTF-Tutorials/gltfTutorial/gltfTutorial_020_Skins.html) and [Blender armature manual](https://docs.blender.org/manual/en/3.0/modeling/modifiers/deform/armature.html) describe binding vertices to joint transforms. V31 used separate rigid components. V32 adds two-weight surfaces spanning the knees and elbows. Smoothstep weights interpolate between proximal and distal transforms around each bend. The native renderer updates vertex buffers before the shadow pass. Blender receives rest-space meshes, two vertex groups per sleeve or trouser leg and the same weights. The rigid head and hands still use one influence.

## Speech, listening and facial performance

[Rhubarb Lip Sync on GitHub](https://github.com/DanielSWolf/rhubarb-lip-sync) provides an example of timed mouth shapes. [Kokoro's model code](https://github.com/hexgrad/kokoro/blob/main/kokoro/model.py) and the [Hugging Face release](https://huggingface.co/hexgrad/Kokoro-82M) suggest a more direct option when synthesizing speech locally. Inspection of the pinned ONNX graph found a cumulative duration output in the encoder. V32 explicitly requests that intermediate tensor together with the audio, checks the boundary count and monotonicity, rescales positions to the actual waveform length and compensates for removed leading silence.

The mouth narrows on rounded sounds, closes for m, b and p, and opens wider on vowels. A 36 ms neighboring window softens transitions. Speaker-specific timing drives one mouth while the other actor watches, blinks or tilts. The timing comes from synthesis. A separate [Whisper model](https://huggingface.co/Systran/faster-whisper-tiny.en) checks the decoded mix for dialogue problems. Neither method measures how an audience perceives the dub.

For recorded dialogue, [wav2vec2 phoneme recognition](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) is a future alignment candidate. Test silence, stops, accents, names and background noise before replacing the current path. No external phoneme recognizer or Rhubarb binary was used in the renders.

## Surface detail, depth and color

The [NVIDIA hair rendering discussion](https://developer.nvidia.com/blog/render-path-traced-hair-in-real-time-with-nvidia-geforce-rtx-50-series-gpus/) highlights the cost of strand intersections. For a CPU renderer, V32 generates a short layer of paired tapered triangles over the head, tail and chest. A local-coordinate pattern adds cloth variation. These are stylized surface cues. They lack strand dynamics, cloth folds and skin deformation around the muzzle.

The [Poly Haven studio HDRI](https://polyhaven.com/a/studio_small_08) and [wood scan](https://polyhaven.com/a/wood_table_001) are [CC0 assets](https://polyhaven.com/license). Background geometry is redrawn with the camera, softened at reduced resolution, then recombined using the existing depth buffer. Foreground performers, props and snow are rendered at delivery resolution. This approximation has a fixed focus boundary and can soften occluding edges.

Carry V31's Wada selections through the comparison. The forest uses 312 for ginger, amber and cool teal. The greenhouse uses 320 for coral, cream and foliage. The observatory adapts 225 with plum shadows and gold rings. The revised forest scene changes the warm source at the moment of cooperation. Compare the same fox before contact, at contact and on the walk out.
