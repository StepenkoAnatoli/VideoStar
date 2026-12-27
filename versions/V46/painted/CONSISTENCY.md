# No-slop system for drawn films: the decision

**Decision.** The picture model never remembers and never decides geometry. A JSON memory holds the story state, a 3D mannequin fixes pose, camera and which side is which, approved anchor pictures carry the look, code compiles every prompt from memory, and every picture is measured against what memory says must be visible. Characters are drawn alone on a flat grey key colour; a place is one approved plate reused as crops. The compositor cuts each figure out and fits it to `truth.box`, because the model follows the mannequin's pose but not its size or place (p4).

## What the test pictures showed (klein 4B, 576×1024, `tests/`)

- **p1** front, text only: good figure, but two of three sided details (armband, braid) came out mirrored although the prompt named both her side and the picture side.
- **p2** back view from the front picture: hair, coat, colours kept, no face. But it repainted the front outline as a back, so sword and armband jumped to the other shoulder and arm: the "front and back mixed" fault. p2 flipped is a correct back.
- **p3** front picture + capsule mannequin: the raised arm followed the mannequin; the sword stayed where the front picture had it, so the fist gripped air.
- **p4** flipped p2 as back anchor + mannequin wearing the tag and a sword bar: sides right, fist on the hilt, identity 0.007. Faults: a second armband on the raised arm (C4 caught it), and the figure kept the anchor's size, not the mannequin's (head 0.11 frame heights off).

Time: 85 s without a reference, 198 s with one, 330 to 375 s with two. CPU checks take 3 to 8 s a picture. CCIP distance (same character under 0.178): back against back 0.018, front against back 0.19. The tag check caught p1's mirror; no face was found on the backs; hands were found at 0.75 to 0.80, with a false one on the braid (0.50) and p4's fist on the hilt missed.

## Each kind of slop

| Slop | Why | Prevented by | Detected | When found |
|---|---|---|---|---|
| Face or clothes change | Every picture sampled afresh | Same-view approved anchor as reference, never the previous output | C5 C6 V1 | new seed, then fallback |
| Place changes | Background resampled | One plate per place and camera side, cropped | C8 | redraw layer |
| Left/right swapped, tag doubled | Weak on spatial words (VISOR; p1, p4) | Tagged mannequin; sides read from the anchor | C4 | flip, else redraw |
| Front/back mixed, head wrong | Copies the reference's layout (p2); face words in a back prompt | View-matched anchor; hidden traits omitted; neck turn capped at 60° | C2 C3 C4 V2 | change the input |
| Bad or inverted hands | Small, many joints (HandRefiner) | Hand classes; mannequin hand | C7 V3 | crop repair, then fallback |
| Prop jumps | No state | Prop ledger; proxy on the mannequin (p3) | V4 | redraw |
| Extra people, mixed identities | Attributes leak | One character per layer | C8 V7 | redraw |
| Light or time jumps | Unstated | Light side computed from the map | C9 | regrade |
| Script drift | Director improvises | Coverage table; uncaused changes rejected | code | owner decides |

## Order of work

1. **Script → lines** `L1…`, split into clauses.
2. **Bible** in the closed scene language: characters with numbered traits, costumes, props, places with map and light.
3. **Anchors.** Front first, text only. Every sided trait is then read *off the approved picture* into memory; the picture wins over the wish. Back anchor: front anchor + back mannequin, flipped if C4 says mirrored. One plate per place and camera side from a blockout render. Owner approves; files are hashed.
4. **Blocking.** Each shot is placed on the map. The Blender worker returns per character a guide picture and `truth`: view class, picture side of each arm, boxes for figure, head, tag and hands, what each hand shows, plate crop, light side.
5. **State.** A shot inherits the previous state. Every difference is a `changed` entry naming a script line, or `added_by: director`, which goes to the owner.
6. **Compile, draw, check, retry** per layer; the owner sees stills and coverage.

## References and mannequin

Per character layer: image 1 the anchor matching `truth.view` (front and three-quarter front → front; back and three-quarter back → back; profile → side), image 2 the guide. The mannequin wears the side tag in its colour and dark proxies of worn or held props, hands posed. Two characters touching share one layer with three references: at most two such shots a film (untested).

## Memory

`memory.example.json` is the format. The director writes `script, characters, props, places` and each shot's `lines, place, time, camera, cast, props, changed, hand_class, fallback`. Code writes `truth, layers, prompt, prompt_map, refs, checks, draws, coverage`. No model writes a view, a picture side or a light side.

## Prompt compiler

Fixed order, most important first (BFL: klein weighs the start; prose, not keywords):

1. `Draw the {woman} from image 1 in the exact pose and camera view of the grey mannequin in image 2.`
2. View. Back: `We see her from directly behind: the back of her head and her back face us; her face is not visible.` Front: `…her face and body are turned toward the {left} side of the picture.`
3. Each arm by tag and picture side, never "her left" alone: `Her right arm, marked red on the mannequin, is on the right side of the picture: it is raised and bent, and its hand is closed in a fist around…`
4. Hand from `truth.hands.shows`: `knuckles toward us`, `back of hand`, `below the frame`.
5. Traits whose `seen_from` includes the view, in number order; hidden traits and face words omitted. Then props, light by picture side, `Plain flat light-grey background, nothing else.`, and the style text, identical everywhere.

Compiler tests: each visible trait once, no hidden trait, no bare left/right.

## Checks per layer (G = our guess; tune on the first 30 pictures)

| | Check | Pass |
|---|---|---|
| C1 | figure mask, fitted to `truth.box`, against mannequin outline | overlap ≥ 0.55 G |
| C2 | one head, near `truth.head` after the fit | within 0.06 frame heights G |
| C3 | anime face detector in the head box | back: none ≥ 0.3; front: one ≥ 0.5 |
| C4 | tag colour in `truth.tag_box` / its mirror | ≥ 0.25 / ≤ 0.05 G |
| C5 | CCIP distance to the same-view anchor | ≤ 0.178 (library default) |
| C6 | trait colours against the anchor | ΔE ≤ 14, area 0.5× to 2× G |
| C7 | hand boxes ≥ 0.6 against `truth.hands` | same count, within 0.07 G; a miss on a gripping hand goes to V3 |
| C8 | key colour outside the figure | ≥ 97% G |
| C9 | composite: feet on floor line, head size ±10%, brighter side = light side | G |

The vision model sees guide, anchor and picture side by side and answers pass or fail: V1 each visible trait; V2 a hidden trait shown; V3 five fingers, thumb "same as guide or mirrored"; V4 prop in the stated hand; V5 neck and limbs; V6 expression; V7 anything not in the state. Never absolute left or right (near chance: Kamath 2023).

## Retries

Three draws a layer; film total 1.6 × layers G. Random fault (C5 C6 C7 V3 V5): new seed. Mirrored (C4 fails, its mirror passes): flip, free. Tag on both arms: new seed. Structural (C1 to C3, V2, V4): change the input (matching anchor, added proxy, simpler pose), not the seed. One bad hand: redraw a 384-pixel crop with the mannequin's hand crop (untested). Still failing: the shot's written `fallback`, two draws; then the owner's page names the failed check.

## Hands

H0 out of frame. H1 relaxed, fist, gripping something thick, in a sleeve. H2 open palm, pointing, small object: only as an insert with the hand ≥ 12% of frame height, at most two a film. Under 5%, only H1. At least a third of shots show a hand.

## Contact and physics (owner's request, 23 Dec; not built yet)

A script verb that joins two things (grab, hold, push, lean, stab, sit, carry) becomes a contact entry in the shot: who, which hand or body part, what it touches, where, which part is in front, what bends, what carries the weight.

1. The Blender worker poses both as solid meshes and measures how deep one goes into the other. More than 3 mm at human scale (G): move out along the surface normal and repose. Nothing is drawn from a pose that fails.
2. Feet and planted props are snapped to the ground; an object with no contact and no thrown or flying state is an error (floating).
3. The guide picture shows both, each in its own flat colour, so the painter sees the edge between them. Two things that touch share one layer.
4. The vision check asks one yes/no question per contact entry: touching; no finger or edge passes inside; the named hand; the named part in front; nothing floats; the count of objects is right. One no means a redraw.
5. After three failed draws the shot is retold: reach, impact or cover frame, result already held.

## Worked example: "The Gate" (camera stays south of the Rin–Baek line)

| Shot | Line | Size | Who, where, facing → view | Hands | Changed (because) |
|---|---|---|---|---|---|
| S01 | L1 | full | Rin (4,5) north → back | both relaxed | — |
| S02 | L2 | medium | Baek (7,6) toward Rin → three-quarter front, faces picture-left | left grips lantern, picture-right; right in sleeve | lantern low → held out (L2) |
| S03 | L3 | medium | Rin turns to Baek → three-quarter front, faces picture-right | right fist on hilt, picture-left | facing (director); right hand (L3) |
| S04 | L4 | wide | Rin (5,7) north → back; Baek → profile | Rin's fist still on hilt; lantern still out | Rin's place and facing (L4); Baek turns (director) |

S03 layer, references `RIN_C1_front.png` and `guides/S03.RIN.png`, compiled prompt:

> Draw the woman from image 1 in the exact pose and camera view of the grey mannequin in image 2. We see her from the waist up in three-quarter front view; her face and body are turned toward the right side of the picture. Her look is cold and her eyes are fixed on someone to the right. Her right arm, marked red on the mannequin, is on the left side of the picture: it is raised and bent, and its hand is closed in a fist around the sword hilt above her right shoulder, knuckles toward us. Her other hand is below the frame. She has chin-length silver-white hair, one long thin braid hanging in front of her left shoulder on the right side of the picture, amber eyes, a long dark navy coat with gold trim, and a bright red armband on the raised arm. The sword stays in its black scabbard on her back. Orange rim light from behind on the left side of the picture, cool blue shade on her face. Plain flat light-grey background, nothing else. Korean manhwa webtoon art, clean black ink outlines of varying weight, flat cel shading with one shadow tone, no text.

S02 draw 1: C4 0.02 / 0.31, mirrored → redrawn; draw 2 passes. S04 keeps "fist on hilt" from S03: no line released it.

| Line | Says | Shown by | State |
|---|---|---|---|
| L1 | Dusk; Rin stops before the sealed gate | S01 | covered |
| L2 | Baek holds out a lantern; "Nobody comes back from there." | S02 | covered |
| L3 | Rin grips the sword on her back | S03 | covered |
| L4 | "Then count me as nobody," she says | S04, her back to us | voice only |
| L4 | and walks in | S04; engine moves her layer | partly: gate stays shut |
| — | Rin turns to Baek; Baek watches her go | S03, S04 | added: needs the owner's yes |

## Not solved now

Interlocked fingers; hands on small figures; two characters touching; exact patterns, logos, lettering; the cut-out look of a figure not lit by its plate; a LoRA per character (BFL asks for a 12 GB graphics card); the false-alarm rate of every G number. The tests are four pictures of one character with a stand-in mannequin.

## Evidence and judgement

Read: BFL's klein prompting and pose-reference guides (the second does not name klein); ViStoryBench (copying the reference raises consistency, lowers prompt following); CANVAS (tracked state and anchors); HandRefiner; Human-Art (photo-trained body models fail on drawings); Kamath 2023; VISOR; deepghs CCIP. Ours: key-colour layers, side tag, anchors as truth for sides, hand classes, G numbers, budgets.
