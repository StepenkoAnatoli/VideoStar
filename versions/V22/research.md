# V22 research and applied decisions

## How much can a director change without touching the model?

[OpenUSD's composition model](https://openusd.org/release/api/_usd__overview_and_purpose.html) describes shared assets with variations. For this small studio the transferable idea is independent overrides. A JSON brief chooses a stage, palette, score, voice pair and optionally an entire camera path. A stage supplies joints, objects and motion. Blender evaluates the transforms and the renderer consumes them. This project uses JSON and native Blender scenes. It does not implement USD.

A commercial and a lesson are a stronger test than two copies of the commercial with different colors. Compare Coral with Seconds. The camera in the commercial passes the edge of the case to reveal the back. The teaching version keeps the red hand in view, avoids rear shots and spends a quarter of a minute on a quarter revolution. The first exposure at time zero and the last at 359/24 seconds cover 89.75 degrees. The final frame holds to the 15-second boundary. The watch is a fictional illustration. The visible gear ratios use tooth counts, with decorative spacings and no escapement simulation.

The test in reuse.py compares the exported positions, normals, mesh IDs, topology and all object matrices byte for byte. All three hashes agree. The separate camera and material arrays differ. This establishes reuse of this asset. New subjects still require geometry and blocking. The pipeline currently assumes a portrait canvas, 360 frames, English phoneme strings and the supplied cast or a narrator.

## Stage a scientific claim with a physical cause

[NASA's lunar phase visualization](https://science.nasa.gov/svs/lunar-near-and-far-side-phases/) shows sunlight moving over the surface across a lunar cycle. The explainer keeps a fixed light along positive X and changes the viewing direction to show the visible fraction. A camera pointed along a perpendicular radius sees half of the illuminated disk. The benchmark measures the ideal sphere's illuminated fraction as (1 + dot(view, sun)) / 2, ignoring perspective and local relief. The quarter shot stays perpendicular for 63 frames. Crater locations, the camera trajectory and phase durations are illustrative. The viewer sees a viewing-angle model, with no implied surface map, eclipse, real-time orbit or scale. The first pass had 28 dark, low-contrast frames. A tapering opening gain recovered the crescent and cleared that flag.

## Build the performance from contacts

[Blender's IK description](https://docs.blender.org/manual/en/dev/animation/constraints/tracking/ik_solver.html) explains how a pole specifies the direction of a bend. [Animation Mentor's terrain example](https://www.animationmentor.com/blog/tutorial-adapting-four-legged-walk-to-uneven-terrain/) offers a useful foot-placement exercise. Rue is a stylized biped. During each step one foot holds its world position and the other follows a lift arc. The torso rises and rolls. Ears trail changes in the head pose. For two equal links of length r, bend the midpoint away from the straight path by sqrt(r² - distance²/4) along an orthogonalized pole. Reject an unreachable target. Check joint agreement, sole clearance and sliding after reopening the file. These are articulated rigid meshes with overlapping joint covers. They do not simulate muscle deformation, toe roll, cloth or soft-tissue contact.

The first story ended with a coincidental reunion. The rewrite gives Pip two calls and two answers. The insect moves to one side of Rue's muzzle. The light pulse, sound and wing motion run on the same clock. Saved-scene tests sample the mouth pivot and the signal centers. Occlusion, eye focus and whether the reply reads as two distinct events still require visual review.

## Direct a voice and test it separately

[Kokoro's timing example](https://github.com/thewh1teagle/kokoro-onnx/blob/main/examples/with_timestamps.py) informs phoneme timing. The pinned local model exposes duration counts. The actor's mouth anticipates the signal by 31 ms and closes on labials. Two voices per actor are blended at three different weights with three rates. An initial speed-first rule chose the first reading for every spoken draft line. The new selector measures the 10th to 90th percentile pitch span in voiced windows, penalizes large rate changes and protects the listening pause. More inflection on questions is an artistic choice. It can be wrong for a particular speaker. The same actor stays on the same side of the stereo field.

For every speaking cut, run a small unprompted English recognizer on the final AAC mix and correlate the isolated speech against each decoded line. These checks measure recoverable words and timing. Only listeners can judge warmth and credibility. [ITU P.808](https://www.itu.int/itu-t/recommendations/rec.aspx?lang=en&rec=14665) motivates separate listening judgments. For a pilot, play equal-level versions of a single line in balanced order. Ask for the words, the implied emotion and then preference. For the film, ask first-time viewers how Pip found the family before showing the title. No participant results are reported.

## Protect continuity at full size

[Blender's sampling guidance](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/sampling.html) helps separate sample count, noise and speed. [NVIDIA's discussion of ambient occlusion](https://developer.nvidia.com/blog/?p=28727) describes the visibility limits of screen-space shading. V21 changed rendering engines at the last cut. V22 uses a consistent 3D raster pass through every shot. A depth comparison across eight directions adds contact shading and a small local color contribution. The pass cannot account for hidden surfaces. Reflections use a synthetic environment. The shader adds material grain, depth blur, shadows, atmospheric falloff and local illumination around the firefly. These are stylized approximations.

Per-shot Cycles samples provide bounded channel calibration. Three independent 540 × 960 stills use eight samples and a short shutter. On this run the Moon took 3.22 s, Coral 7.32 s and Rue 20.49 s. Other renders were running, so these numbers are illustrative wall times. Noise remains visible, especially in the forest. Preserve the fast pass for motion and inspect representative Cycles frames separately. The final movie uses no interpolated frames or upscaled draft footage.

## Encoded review

All six exports decoded to 360 frames. Each has a 48 kHz stereo track. The final and clean editions measured −17.67 LUFS and −1.95 dBTP. The six final lines had normalized waveform correlations from .916 to .987 with zero measured lag. The recognizer heard “We flashed twice” for “We flash twice” at 6.73 s. The authored phonemes and captions use the present tense. A human listening check is pending. A technical pass does not certify artistic quality or audience response.
