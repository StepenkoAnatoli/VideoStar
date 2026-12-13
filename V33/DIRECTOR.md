# Directing a V33 slate

Start from one sentence. Preserve its exact wording in brief.txt. Use studio.py new as described in the README to create a fresh project. Preserve the V28 sibling for speech. The directing agent writes original JSON treatments. The command line compiles and stages them. Changing a seed alone does not create a new story.

1. Identify the obligation in the prompt and what the audience must see to believe it was met. Preserve any named character or location requested by the user. If the brief mandates the same cast or location, inspect the three proofs individually because the included slate test assumes free choice of both.
2. Propose three different causal chains. For each, identify the helper, the obstacle, the visible price and the final evidence. Give each a separate tone and rhythm. Plan the sound-off read first.
3. Choose a color that carries information. Give one actor or prop priority in each beat. Place the eye where the next action begins. Put an establishing view before a close crossing or handoff.
4. Write one JSON per treatment. Use the hash printed by studio.py new. The command below recomputes it for the bundled brief. The hash prevents a stale script from silently following a changed brief.
5. Check the slate, proof, then render. Inspect the decoded sheet, compare the transcript with the SRT and review the full movie at phone size. Score the hook, action clarity, expressive performance and ending separately. Keep the initial winner and make a new plan for the revision. Change the weakest beat and compare the same time window.

```bash
python -c "from plan import digest,Path;print(digest(Path('brief.txt').read_text()))"
```

## Plan fields

Use [Spare](plans/Spare.json) for a compact example or [Heart](plans/Heart.json) for a parent switch and procedural prop. Times use seconds in a 12-second sequence. Space is right-handed with positive Y up. The camera begins on the positive Z side. Angles in authored paths are degrees.

| Field | Meaning |
| --- | --- |
| brief_sha256, choice, test, tone | Brief identity, one causal sentence, a screening question and genre |
| place | reef, marsh or rooftop. The brief and place seed set dressing |
| actors | Unique id, shape, optional hex color, size, blink times, focus point and path |
| path | Ordered samples [time, x, y, z, yaw, roll] from zero. Smooth interpolation and hold outside the range |
| shots | [cut time, actor id or null, opening camera, end camera]. Each camera is [target xyz, eye offset xyz, vertical FOV]. Target is relative to the actor origin when tracking |
| narration, voice | Ordered [time, text] entries and a key in the local Kokoro bank. Use short English phrases |
| music | [base Hz, semitone pattern, seconds per note] |
| effects | [time, effect, pan from −1 to 1]. Choose whale, bubble, chime, heart, launch, sputter, tap, click, spring or croak |

## Cast and constraints

Whale and angler animate fins and eyes. Frog and beetle provide a grounded pair. A span uses a positive length curve in [time, length] format. A cottage supplies a destination. A robot has sleep time and an optional grasp [prop id, approach start, contact, release, rest]. Its telescoping arm follows the target in local space. Rocket uses ignition and optional shutdown. A cell is a luminous insert. For a rigid transfer, give the prop attach [time, earlier actor id, x, y, z]. At that instant the parent's orientation and scale take over. Match the pre-contact position and rotation. Inspect for intersections since the check only measures position continuity.

To invent rigid objects, use assembly with a list of components. Each has type, dimensions, color and optional offset, size vector, rough, metal and light. Use orb [radius, resolution], ring [radius, tube radius], disc [radius, height] or lathe [list of radius-height pairs]. Multiple actors can form a moving assembly. For unfamiliar anatomy, extend the shared rig vocabulary in cast.py. For new terrain extend world.py and the matching sky and lighting definitions in engine.py. Keep story names and narrative decisions out of the renderer.

The focus check verifies one point in front of the camera and inside the image. It cannot detect occlusion, emotional clarity, cropped extremities or physical contact. Inspect the image before accepting it. Keep every generated file outside the source PR.
