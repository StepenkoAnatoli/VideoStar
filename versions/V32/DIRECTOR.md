# Direct the exchange

Start with one visible choice. Decide what the first character needs, what the other notices and which action changes their relationship. Write dialogue that leaves room for the other character to respond physically. Use the smallest number of objects that makes the action legible. Default to a private local production.

## Prompt vocabulary

Choose two roles from fox, rabbit and bear. Write the arriving character first. Choose forest, garden or observatory, and one of the following actions.

- A lantern brings the characters together. Both walk out with the light.
- A flower grows in a shared pot. Time a greeting before the bloom.
- A star leaves the carrier's hand. The two characters look up.

Add four quoted English lines in alternating order. Omit the lines for default text. Quoted words do not affect casting. Phrases such as “first nods at 6 seconds” or “second winks at 9.3 seconds” cue the first or second role. Other verbs include shake, bow, smile, flinch and tilt. The parser recognizes these words in simple positive sentences. Inspect the generated decisions. It cannot interpret arbitrary locations, negation or unrelated actions.

## Plan details

Use stories.json for examples. To preserve a new treatment, write one entry's value in plans/Name.json. Names start with a letter. Review the 12-frame preview and listen to the voice stems before shooting.

| Field | How to direct it |
| --- | --- |
| lines | Four [time, speaker index, text] cues using speaker 0 or 1. Keep the turn near its shot. Leave a pause between lines. |
| coats | Pair selected from teal, crimson, mustard, navy or violet. |
| fur, accessories | Pair of six-digit hexadecimal colors and pair chosen from cap, goggles, flower or none. |
| names, voices | Two subtitle names and two voice IDs in the local Kokoro bank. |
| pace | Lead's seconds per step, 0.33 to 0.46. Footfalls move with this value. |
| gestures | [center second, actor index, gesture] triples. Separate the response from the other actor's important word. |
| snow, brighten | Booleans for drifting flakes and a lamp light change at contact. |
| shots | Four start/end pairs. Each key is [target x, target y, eye offset x, eye offset y, eye offset z, vertical field of view in degrees]. The first and last shots follow the lead in depth. |
| seed | Set placement seed. Preserve it across revisions to isolate performance changes. |

The camera cuts on frames 69, 134 and 190 counting from zero. Start with a moving full figure, reverse onto the listener, return to the lead, and hold the two-shot through the payoff. Keep each speaker's mouth clear. In a tight shot, check both edges for half-visible eyes and clipped ears.

## Review

Check the approach, grip, listener, handoff and ending with sound off. Then check lip closure, name pronunciation and footfalls against the full mix. Check planted contacts, limb lengths, decoded frames and continuity at each cut. Compare matching seconds from the first and second edit. Use audience comprehension and independent listening before deciding on a public release. No engagement or client-readiness claim follows from a technical pass.
