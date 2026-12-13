# Screening notes

**Editorial choice — Together.** The lantern story makes a two-character decision visible. The first actor approaches alone, the other takes the opposite side of the lantern, and they leave in step. In Wick the lamp starts at full brightness. In the revision it warms when the second paw reaches the handle. A closer view holds the reaction and wink, then pulls back as the pair moves forward. The ending now allows more than two seconds without speech. Ask a viewer why the light changed before explaining the intention.

## What changed on screen

| Film | Performance | Weakest detail |
| --- | --- | --- |
| Wick | Fox approaches with a lantern. Bear questions how the fox will see. They share the light. | The light already glows before the choice. Early snowbanks hid boots, so move those banks beyond the walk corridor. |
| June | Rabbit offers a pot. Fox asks about greeting the seed. The bloom answers. | The pink flower briefly competes with the two faces. The growth can read as a scale change. |
| Hush | Bear shows the star. Rabbit prompts a wish. They follow its ascent. | A preview put the star against the bear's muzzle. Move it closer to the center. The turn is clearer than the physical grip. |
| Together | Fox suggests sharing. Bear nods and leads the way. A changed camera, timed light, snow and a wink connect the close-ups to the ending. | Fur still reads like short plush. The walk has limited heel roll. The meeting hands use animated handles, without finger grasp or a contact solver. |

## V31 comparison

The comparison reel uses audio from the right. The first three pairs show different stories. The last pair is a revision of the same scene.

- 0–8 seconds. Goodnight and Wick compare V31's planted stance with the moving approach and shared lantern. V31's single subject is easier to isolate.
- 8–16 seconds. Pollen and June compare a solo reaction with a spoken exchange. June adds a listener at the cost of a busier frame.
- 16–24 seconds. Brass and Hush compare following a visitor with one and two sets of eyes. The two-shot needs more headroom.
- 24–32 seconds. Wick and Together compare seconds 4–12. Check the lamp before and after the second hand reaches it, the reply and the walk out.

## Verification

Each film decoded to 288 frames at 1080 × 1920 and 24 fps, with 12 seconds of 48 kHz stereo audio. At 180 × 320, no adjacent samples were identical. Minimum RGB standard deviation screens for low variation. It cannot establish aesthetic quality. The four linked timelines reopened with four shots and 12 seconds each.

| Cut | Integrated LUFS | True peak dBTP | Minimum RGB deviation | Adjacent planted samples | Encoder intervals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wick | −16.5 | −2.3 | 46.6 | 982 | 98 |
| June | −16.5 | −3.2 | 49.3 | 1087 | 73 |
| Hush | −16.6 | −2.9 | 45.5 | 1087 | 68 |
| Together | −17.1 | −2.9 | 44.1 | 982 | 79 |

Across these samples the boot transforms had zero translation drift during consecutive planted frames. This is a numerical test on the rig. It does not measure perceived slipping in the final image. All knee segment length errors were below 1e−12 scene units. The Blender export checked 54 bone transforms on five frames of Together and rendered a separate six-sample Cycles still. The still is noisy and differs from the OpenGL master. Thirteen automated tests passed.

The first Hush line was hard for the recognizer to parse even with more music ducking. I replaced it with “I found a star!” and rerendered the opening 69 frames with the new timing, retaining the other shots and re-encoding the cut at 24 fps. The resulting transcript heard “They” for “I”. Together's “dropped” sounded like “drop” to the recognizer. The scripts and captions preserve the intended words. The other two transcripts matched apart from punctuation. Human listening and audience testing are pending.

These are self-reviewed production tests. The films share a two-person staging pattern, fixed shot boundaries and a small cast. The interpreter can combine supported subjects and accept written dialogue and performance data. It does not generate arbitrary new anatomies or unconstrained scenes.
