# Screening notes

**Winner — Spare. Revised cut — Heart.** The clearest story beat is a glowing disc moving from the mechanic's chest to the rocket, followed by the mechanic going dark. The power transfer gives the kindness a visible cost. The original cut leaves two questions. Who moved the battery? Did the pilot get home?

## First cuts

Each test uses the same brief and 12 seconds of screen time. These are editorial judgments from sampled images and the scripts. No audience or retention data was collected.

| Film | Hook | Physical performance | Payoff and remaining risk |
| --- | --- | --- | --- |
| Beacon | A lone calf sinks in a bright reef | Pip turns away, hesitates, dives and guides the calf up | The difference in size sells the reunion. The set stays bright and the calf keeps smiling, so the fear relies on narration. Mother and calf overlap near the end. |
| Shortcut | A tiny beetle sits under a hungry frog's nose | The tongue springs out, holds for the crossing and retracts | Strongest comic premise. The wide view makes the distance legible, though the beetle is small. The close crossing shot can look like floating because of the foot lift. |
| Spare | A failed launch and a conspicuously empty socket | The mechanic tilts his head, loses the cell and bows | Best visual cause and effect. The disc drifts away from the hand. The ending only shows departure. |

## Revision

Heart brings the mechanic in at 2.21 seconds. His two-part arm tracks a grip offset through 6.84 seconds. The battery switches to the pilot's local coordinates at 6.85 seconds. The mechanic's eyes shut as the last pulse fades. The launch moves into a new landing shot at 10.62 seconds. A small green island, ringed planet and lit door supply a destination. The extra destination costs screen time for the pilot's reaction. The arm telescopes and the grip is procedural. The landing uses authored curves, with no contact solver.

## Comparison reel

Each pair uses seconds 4–12 and plays the right-hand soundtrack. The first three comparisons vary subject matter. Only the last pair compares two edits of the same story.

- 0–8s pairs Hush with Beacon. V32 has stronger costume detail and two-way glances. Beacon stages a change in depth and a third character's entrance.
- 8–16s pairs June with Shortcut. The pot reveal gives way to a crossing in which the terrain matters. The wider composition reduces facial detail.
- 16–24s pairs Wick with Spare. The lantern and disc both draw the eye, but the disc leaves an empty socket behind.
- 24–32s pairs Spare with Heart. Watch the grip, shutdown timing and landing.

V33 improves the variety of on-screen actions. V32 still has more tactile clothing and spoken exchanges. V33's smooth stylized surfaces and narration leave room for more facial acting. Future work should test a silent cut with independent viewers before committing to a new render.

## Technical verification

Fourteen unit tests cover brief identity, duplicate staging, shot boundaries, camera projection, grip and socket continuity, and custom assembly. The projection test checks an authored point and cannot detect occlusion. Blender checked the exported pose hierarchy at five samples. The separate Cycles preview at frame 185 is a noisy six-sample lighting test.

| Film | Minimum RGB deviation | Integrated LUFS | True peak dBTP |
| --- | ---: | ---: | ---: |
| Beacon | 53.2 | −15.5 | −2.1 |
| Spare | 47.8 | −15.8 | −2.7 |
| Shortcut | 43.8 | −17.3 | −2.9 |
| Heart | 49.8 | −16.0 | −2.3 |

The four masters each decoded to 288 distinct-from-neighbor frames at 1080 × 1920, 24 fps, with 12 seconds of 48 kHz stereo. Minimum deviation was measured across RGB values at 180 × 320. The first Shortcut mix transcribed “he” as “we”. The new wording names the frog. The final local English recognizer readings matched all four scripts apart from case and punctuation. This is an automated intelligibility check. Independent human listening remains pending.
