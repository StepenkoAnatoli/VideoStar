# From Holdshort fixtures to dramatic action

V35 established three visual languages. Its close-ups carried most of the explanation through dialogue and interface labels. For V36 the action should communicate a change of mind even with the audio muted. Keep the look of each world, but change what the camera follows.

## Source checks

[Holdshort offline tests](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py#L300-L350) at b094c7a supplied these three conflicts. The suite passed 94 assertions across 57 fixture IDs. proof.py checks the fixture bytes against Git, runs the suite and independently records three results. No network request or charge is part of the reenactment.

| Case | Evidence | Dramatization |
|---|---|---|
| S16, Indent | Whitespace folding hides the change. Moving return True out of the conditional changes choose(False) from False to True. Both snippets are extracted from the fixture and executed. | The reviewer asks for both runs. The monitor shows the actual code. |
| S12b, Encore and Premiere | Lost acknowledgement on media creation. Execution stopped, verification unverified, recovery and accounting pending. The classifier returns unverified. See the [reconciliation rule](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/skills/holdshort/references/brief-and-result.md#L83-L84). | The director checks the original before retrying. Finding the completed shot is fictional. Holdshort supplies no lookup or guarantee of success here. |
| S15b, Reprice | The price revision changes. A new 20¢ work bound exceeds a 10¢ cap. Gate 4 blocks the route. | A barrier stops a train. The earlier 10¢ sign uses the cap for dramatic clarity. The fixture gives no former quote amount. |

## Rendering and animation references

- [Filament material model](https://google.github.io/filament/main/filament.html) and [Khronos glTF Sample Viewer](https://github.com/KhronosGroup/glTF-Sample-Viewer) informed the separation of roughness, metallic response and environment lighting. The custom shader combines GGX, correlated Smith visibility and Schlick Fresnel with an approximate roughness-dependent HDR reflection. A 1536-pixel shadow map uses nine depth comparisons per sample. Rigid shadow geometry omits jaw displacement. This is a real-time approximation without path tracing, indirect bounce simulation or subsurface skin transport.
- [MakeHuman base and targets](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482) under the [asset terms](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md) and [Poly Haven Studio Small 08](https://polyhaven.com/a/studio_small_08) continue the V35 asset setup. fetch.sh checks hashes. The anime character retains ink edges and cel lighting to keep the eye and hand silhouettes readable.
- [VSeeFace manual](https://github.com/emilianavt/VSeeFaceManual) and [Audio2Face Claire configuration](https://huggingface.co/nvidia/Audio2Face-3D-v2.3.1-Claire/blob/main/a2f_ms_config.json) informed separate expression and speech controls. Gaze leads the head. Blinks, mouth shapes, smile, scarf and hair have separate timing. The reaching arm uses two-link inverse kinematics and posed fingers. The bird follows a landing target on the palm. No performance capture, Claire weights or force-based grasp simulation.
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) through the [ONNX release](https://github.com/thewh1teagle/kokoro-onnx) supplies speech and timing. [Whisper tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) checks intelligibility after mixing. Clock, keys and applause mark changes in action. Recognition errors remain a reason to check captions.
