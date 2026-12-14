# Direct a character scene

The user supplies the overall idea. Resolve who wants what, the obstacle and the visible choice at the end. Write three treatments with different actions, silhouettes and settings. Keep an original character design and a single spatial layout across each film. Select the strongest treatment by testing whether the choice reads when muted. Preserve the first cut, fix the weakest moment and compare matching seconds.

## Plain English

Choose one fox, rabbit or bear. Use “named Iris” to preserve the character's head width across prompts. Keep species, fur, accessory and costume consistent too. A named character has deterministic proportions. The whole prompt seeds the set. Lock seed explicitly to reuse a location.

- Specify silver, ginger, chocolate, cream or cinnamon immediately before the animal or the word fur. Choose a teal, crimson, mustard, violet or navy coat. Choose goggles, a blossom or a cap.
- Select a forest, greenhouse or observatory. A star, butterfly or bee can be caught, sheltered or woken. Ask for a release, a landing on the head or a decision to keep it. The parser recognizes simple positive phrases. It cannot reason about negation or multiple actors.
- Nervous, shy and sleepy alter the physical performance. Add instructions such as “tilts at 2 seconds”, “blinks at 4.2 seconds” or “waves at 11 seconds”. Other cues include nod, shake, bow, wink and flinch.
- Missing details get defaults. Unsupported words can be ignored. Inspect the compiled plan before accepting a proof. If the brief depends on walking, lip synchronization, a different creature or two performers, disclose the gap.

## Directing beyond the sentence

Copy plans/Goodnight.json or plans/Orbit.json to a fresh name. Keep the prompt and change specific fields. Each additional track is data. The renderer contains no film-name dispatch.

| Field | Direction |
| --- | --- |
| lines | [start second, caption, pronunciation copy] per cue. Keep each line inside its gap and allow silence after the payoff. |
| shots | Four pairs of start and end poses for successive three-second spans. Each pose uses seconds, azimuth, elevation, radius, target height and vertical field of view. Match adjacent endpoints to avoid a cut. |
| gestures | [center second, verb, strength]. Start with strength 1. Inspect reach and collisions. |
| blinks | Center times in seconds. Check that an important reaction remains readable. |
| bones | Map a link such as head, ear1, arm-1 or tail to increasing [time, x, y, z] rotation samples in degrees. Rotations add to the base performance in local space. |
| flight | Increasing [time, x, y, z] samples in world space, Y up. Replaces automatic palm and landing targets. Check every contact manually. |
| ember | Enable cold-to-warm lighting, motes and a release arc for a star. |
| identity, seed | Optional integer seeds for the character and location. |
| accessory, fur | Override with goggles, cap, flower or none, and a six-digit hexadecimal color. |

## Screening

Check the first frame, contact, reaction, release and last frame in the encoded film. Compare the phone-scale subject against the background. Follow the eyes before the head turn. Watch for occluded eyes, floating props, sliding feet and scene changes at cuts. Check speech against captions and the music at low phone volume. Record human listening and audience testing as pending until actually performed. Technical acceptance alone cannot establish story quality.
