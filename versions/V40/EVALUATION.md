# V40 evaluation

This is what happened when the studio made its first film, *Holdshort: check first*. It covers what the automatic checks found, what the blind judges said, what was changed, what it cost and what V40 did not do. All rendering ran on this container's CPU in SwiftShader (no GPU), at 30 fps.

## 1. Concepts and openings

Ten concepts were written first, each as a first frame, a twist and a last frame ([concepts.json](productions/holdshort/concepts.json); `python -m studio concepts` validates the board). Three were shortlisted, and each of the seven rejected has a stated reason. The shortlisted three, c01 *Five lights*, c06 *Over the nose* and c10 *Lineup*, each had a 4.5-second opening written and rendered at draft (540×960).

Three judges ranked the openings blind. Each judge was a fresh subagent that saw only contact sheets: six frames per opening, under letters shuffled separately for each judge. The letter key was sealed with a SHA-256 commitment before any ballot was read. The result is in [openings-review/tally.json](productions/holdshort/evaluations/openings-review/tally.json):

| Opening | Borda | First places | Mean rank |
|---|---|---|---|
| c06 *Over the nose* | 6 | 3 | 1.0 |
| c01 *Five lights* | 3 | 0 | 2.0 |
| c10 *Lineup* | 0 | 0 | 3.0 |

Kendall's W was 1.0: all three judges ordered them the same way. All three judges called all three openings "designed" rather than AI-made. c06 won because it was the only opening that tied the aviation picture to the five checks: five red stop-bar lights over five check labels. The judges' notes on c06 became the film's first fixes:

- The lights did not line up with the labels (three lights over five labels from 1.88 s).
- A black band filled the top fifth of the frame.
- At 2.62 s the ground flashed in, then dropped back to black.

**Caveat.** The 2.62 s flash was a render fault, not a cut: on some frames the ground plane lost the depth test. The fix changed all three openings, and the review was not re-run, because the ranking was unanimous and the fault was in the winner.

## 2. Round 1: three shots

The first film used c06's cockpit view for the hold, cut to an exterior of the aircraft for clearance, and returned inside for the take-off roll. It had three shots: hold (0 to 8.70 s), clear (8.70 to 10.50 s) and go (10.50 to 15 s).

**First preview (270×480): 17 problems.**

| Problems | Check | Cause | Fix |
|---|---|---|---|
| 12 | grounding | The main wheels sank 3 cm while the aircraft braked and floated 3 to 11 cm in later shots. The landing gear hung from the fuselage, so it pitched with the body. | The gear is its own group on the aircraft root, and the fuselage pitches about the main axles ([library/aircraft.js](library/aircraft.js)). |
| 1 | av_sync | "sound for 'None' is 130 ms late": the loudest onset after clearance was the second note of the chime, and the message read a missing key. | A contactor click now lands on the frame of clearance, and findings name an event by its label, id or type ([studio/checks.py](studio/checks.py), `_event_name`). |
| 1 | camera_no_hold | The go shot never held still. | The go shot opens on a held frame before the roll. |
| 3 | stutter | Picture tiles updated at about 22 to 24 fps. | Not changed: these appear only at preview. See below. |

**Second preview: 3 problems.** All three were stutter, in tiles with thin bright lines, and the same tiles were clean at draft. The likely cause is aliasing at 270 px wide, but this was not proven. So the finding was kept, and preview-tier stutter findings now carry the note "thin lines alias at this size, so confirm at draft before fixing".

**Draft (540×960) and final (1080×1920): 0 problems each.** The final master measured −14.1 LUFS integrated, within the −14 LUFS target. All six sound events landed on their frames: the measured offset was 0 ms for each of the five checks and for clearance. `studio reference`, run on the final, recovered both cuts exactly (8.70 s and 10.50 s). It read the slow forward roll in the go shot as static, because slow forward motion falls under its thresholds.

### The blind judge on round 1: 4/10

A fresh subagent judged the final cut from a 12-frame contact sheet alone, using [this prompt](productions/holdshort/evaluations/film-review/prompt.md). Its full report is [round-1.json](productions/holdshort/evaluations/film-review/round-1.json). Its verdict was "designed": a clear, deliberate idea in one restrained palette, with none of the NEVER list. It gave the film **4/10, not ready to publish**. Its worst three:

1. **9.38 s, the exterior shot.** The aircraft looked like a toy (a white sphere for a nose, flat grey shading). The shot broke the film's own frame. It also hid the payoff: the last light going out happened off-screen.
2. **Every frame.** The scene filled a thin band, about 45% of the height. Black and grey bars above and below it looked like leftover letterboxing.
3. **5.62 s, the labels.** The check labels carry the story, yet they were tiny, italic and low-contrast, cryptic (PERMS, CAPS, ECON) and pressed against the frame edges.

It also noted:

- The first caption vanished mid-sentence at 4.38 s, leaving about three dead seconds (1.88 to 4.38 s).
- A held frame of almost 2.5 s came right after the climax (10.62 to 11.88 s).
- A stray green light showed at 0.62 s while the bar was red.
- The end card was weak and its URL small.
- The city-light horizon was a uniform, ruler-straight strip.

Most of these are things the automatic checks cannot see. The checks passed a film that a viewer would scroll past. That is the case for having judges at all.

## 3. Round 2: one shot

The changes for round 2 came from the judge's notes, worst first.

| Note | Change |
|---|---|
| Toy exterior hides the payoff | The exterior shot is cut. The film is one continuous 15 s view from the cockpit: the aircraft brakes to the bar, the five checks clear, the bar goes dark, and the aircraft rolls over the line ([deck.js](productions/holdshort/scenes/deck.js)). |
| Thin band, letterbox bars | The camera looks down so the stop bar sits at 62% of the frame height, with a 70° field of view. The brow and the lit grey lips of the glareshield are gone. The aircraft's own window panes, seen from inside as dark slivers, are hidden. |
| Labels tiny, italic, at the edges | The labels are upright annunciator plates in bold 88 px type, one under each light on the glareshield. Each turns from amber to green as its check clears. |
| Dead time, caption gap | The checks clear at 3.9, 4.6, 5.3, 6.0 and 6.7 s (they were 5.62 to 8.12 s). The two opening captions hand over without a gap. |
| Long hold after the climax | Clearance comes at 7.4 s and the roll starts at 8.6 s. |
| Stray green | The green centreline lights start beyond the hold line, so no green shows before clearance. |
| Weak end card | The closing line comes in at 9.0 s and the URL at 9.5 s. The URL is larger and bolder, and both hold to the end. |

The green lead-on lamps gained a cap on their on-screen glow size (round 1 showed one as a blown-out blob), and their light pool on the tarmac was dimmed. Each stop-bar lamp now has its own reflection pool (round 1 showed two reflections for five lamps). The sound gained a brake-release hiss at the start of the roll.

**Draft, first cut: 1 problem.** Dynamics: braking peaked at 2.5 m/s², against a 2.5 limit for a heavy body. My estimate before the render had been 2.42, which was wrong. Braking was lengthened from 3.1 s to 3.3 s.

**Draft, second cut: 0 problems.**

**Final: 0 problems.** It is 1080×1920 at 30 fps, 15.0 s long, with AAC sound, and measures −14.1 LUFS integrated with a 4.9 LU loudness range. Five sound events landed at 0 ms. The sixth, Capabilities, landed at −5 ms, which is one 5 ms step of the analysis. The shot took 345.6 s to render, 0.77 s a frame.

Running `studio reference` on this film showed two faults in that tool, both fixed in section 5. It reported no cuts, as expected for one shot. But it read the film as a push-in that "holds still 14.97 s", and it found 60 sound hits, one every 130 ms, all of them the engine bed.

### The blind judge on round 2: 6/10

The judge was a fresh subagent with the same prompt and a new contact sheet. Its report is [round-2.json](productions/holdshort/evaluations/film-review/round-2.json). Its verdict was "designed": "the mapping was clearly planned", with a disciplined palette and consistent captions. It gave the film **6/10, a solid draft that is not ready to publish**. Its worst three:

1. **10.62 s, the URL.** It runs to about 8 px from the right edge, against about 90 px on the left. Rounded phone corners or the player's own buttons could clip it.
2. **4.38 s, the labels.** The label row sits about 80% of the way down, where TikTok and Reels put their own captions. The letters are about 30 px tall. The abbreviations (CAPS? ECON?) are unexplained, and their amber matches the taxiway paint.
3. **14.38 s, no end card.** The name Holdshort appears only as the last word of the URL.

It also noted:

- The payoff (a thin trail of green dots) is weaker than the setup (the bright red bar).
- The framing barely changes from 1.88 to 10.62 s.
- The ground is a black void and the skyline a uniform strip.
- The first caption leaves "a model," alone on its second line.
- "Check first. Then choose." does not say what is being chosen.

The first two of its worst three are faults the checks should have caught, and did not:

- The URL is one word that cannot wrap, so it ran out of its box. The runtime reported the box, and the box was inside the margins.
- The labels are drawn in the 3D scene, so the typography check never saw them. They sat below the film's own safe-area line of 78%.

## 4. Round 3: the judge's worst three

| Note | Change |
|---|---|
| URL at the edge | The checks first: the runtime now reports the box of the text itself, not of its element. A render test shows the old box passing an address that runs off the page. On the film, the URL is set smaller, on the end card, and ends at 82% of the width. |
| Labels in the players' caption band | The checks first: text drawn in 3D is now reported like HTML text (`worldTextBox`), so the same safe-area and size rules apply to it. On the film, the stop bar sits at 55% of the height (it was 62%) and the glareshield's lip lower in the frame, so the plates sit between 70% and 74.5%. They read ACCESS, TOOLS, VERIFY, BUDGET and COST (see below), red while pending like their lights, in 44 px type. |
| No end card | From 12.4 s: "Holdshort" (115 px), "Clear model choices for coding tasks." (46 px), which also says what is being chosen, and the URL (40 px). |

The plate words are short plain words for Holdshort's five checks, short enough to fit five plates across:

- ACCESS is my word for permissions and privacy.
- TOOLS is the README's own word for capabilities, in its summary.
- VERIFY and BUDGET are verification and budget.
- COST stands for economics.

The red/green states are unchanged, and so are the five checks' times and the sound.

**Draft: 0 problems.** The checks now see the plates and the end card, and all of them sit inside the safe area at a readable size.

**Final: 0 problems.** It is 1080×1920 at 30 fps, 15.0 s long, and measures −14.1 LUFS integrated. Every sound event landed within one 5 ms analysis step of its frame. The shot took 337.6 s to render, 0.75 s a frame. A re-cut with the shot cached took 16.4 s. `studio reference` reads it as one shot, a push-in that holds still for 5.87 s (from 3.17 to 9.03 s; the aircraft is stopped from 3.4 to 8.6 s), with 14 sound hits.

The preview tier was also run on this version. It found 3 problems of severity 1, all stutter in a single tile, of the same preview-only kind as in round 1. The draft and final are clean.

### The blind judge on round 3

The judge was again a fresh subagent with the same prompt, and its report is [round-3.json](productions/holdshort/evaluations/film-review/round-3.json). Its verdict was "designed": "the aviation metaphor is used correctly", with type that "works as one system". It read the story correctly from the frames alone. It gave the film **6/10, the same as round 2**.

Round 2's worst three no longer appear in its notes as they stood:

- It did not mention the URL's margin.
- It called the labels readable.
- It criticised the end card's details, not its absence.

Its worst three are new, and they are about production value:

1. **The bottom third.** The dark glareshield reads as a void where the ground has been clipped, and the centreline seems to stop mid-frame.
2. **The middle.** The framing barely changes for about 9 seconds, and the action is five small lights.
3. **The end card.** The URL is the smallest and thinnest text, in green, close to the skyline. The tagline "says little". A bloomed green light near the camera pulls the eye. The card is on screen for about 2.5 s.

Its other notes:

- **Labels.** The label row is still in the players' button area. COST, at the right, may be covered by the action buttons. The pending red is too muted.
- **Clearance.** No caption marks the moment of clearance.
- **The 3D.** The scene is rough: a flat taxiway, no edge lights, a uniform skyline, and red streaks that look like dripping wax. The runway is far beyond the hold line.
- **Captions.** The line breaks leave orphans.
- **Opening frame.** The lights and labels line up only once the aircraft stops.

Two of these can be checked against telemetry. The judge put the label row at about 79% of the height; the plates are measured at 70 to 74.5%. COST runs from 828 to 1001 px of 1080. That is inside the film's safe area, which ends at 94% of the width. But the safe area is a rectangle, and the players' action buttons stand in a column at the right edge, so the judge's point stands. See the limits below.

**The loop stops here, after three rounds.** The remaining notes are about the 3D's production value: surfaces, edge lights, the runway's placement and a camera that keeps moving. They are not quick fixes, and the score has stopped rising. One more round is the owner's call.

## 5. Faults in the studio itself

Making the film exposed faults in the studio's own code. Each one below is fixed. Each named test was also run against the old code and failed there, except the tests for false stalls and false jumps, which were not checked that way.

| Fault | How it showed | Fix | Test |
|---|---|---|---|
| av_sync could never report a missing sound | In a real mix the median and spread of the spectral flux are 0, so the onset threshold was 0, and room tone passed as a sound | A floor: an onset must rise by at least 1.0. Measured on the draft, events rise 2.0 to 3.3 and the bed at most 0.65 | `TestMedia`, "no sound for 'c'" |
| The ledger did not count failed renders | Failed renders added no attempts and no seconds, and `summary()` counted them as cache hits | Failed renders count toward attempts and render time, and have their own bucket | `TestLedger` |
| The ledger lost its budget | Opening a ledger only to read or record, with no budget, erased the stored budget | The stored budget is kept | `TestLedger` |
| V40's tests were not discovered | V38, on `sys.path`, also has a `tests` package, which shadowed V40's | V38 is appended to the path, not prepended | the suite itself |
| False stalls | A jet creeping to a stop moved less than a pixel at analysis size, and was flagged as a stall | "Moving" means expected on-screen motion of at least half a pixel, computed from telemetry (world probes and points on the body) | `TestPhysics.test_moving_flags_are_screen_space` |
| False jumps | The anti-collision beacon's flash was flagged as a jump | The aircraft reports a `flash` level, and the jump check skips flashing frames as it skips cuts | `TestPhysics.test_flash_frames`, `TestPerception.test_pop_found_and_excused_at_cut_or_flash`, and end to end `TestMedia.test_a_flash_excuses_its_jump_from_telemetry_to_the_report` |
| Sparkle and flicker | Distant lamps shrank below a pixel and sparkled. One lamp's brightest pixel sat on the bloom threshold and flickered between plain and haloed | Lamps keep a minimum on-screen size, and the bloom has a soft knee | found by the stutter and flicker checks on the openings |
| Text measured by its box | The URL ran out of its box to the frame's edge while its box stayed inside the margins (found by the round-2 judge) | The runtime measures the text's own extent | `test_text_is_measured_where_it_is_drawn` (render) |
| 3D text unseen | Labels drawn on planes in the scene were invisible to the typography check, and sat below the safe area (found by the round-2 judge) | `worldTextBox` reports them in screen space beside HTML text | the same render test |
| The reference card's zoom was biased | One-way scale fits read +0.046% a frame on still frames, so five still seconds read as a 7% push-in | The scale is fitted both ways and the two combined, which cancels the bias | `TestReference` |
| The reference card's zoom was shrunk | A parabola fitted to a V-shaped error read a 0.2% zoom as 0.12% | A V fit: the same zoom now reads 0.18 to 0.20% | `TestReference` |
| A push-in counted as a hold | Holds were measured from pans and tilts only | Scale change counts as movement | `TestReference` |
| The reference card heard the bed as hits | The same median-and-spread threshold as av_sync: 60 hits in 7.6 s, one per 130 ms | Hits must clear the same 10 dB floor | `TestMedia` |
| The openings had no budget | `openings` opened its ledger with an empty budget, so the openings stage had no limits | The concept board carries a budget, and `openings` applies it | `TestOpeningsBudget` |
| Depth fighting | The grass won the depth test over the taxiway on some camera poses (the openings' 2.62 s flash): one-quad planes kilometres wide lose depth precision when clipped | The ground layers sit a clear step apart and the big planes are subdivided ([library/airfield.js](library/airfield.js)); all three openings re-rendered | found by the judges, not the checks |

After the library changes of round 2, all three openings were rendered again at preview and came back clean: no pops, no stalls, and flicker under 0.001.

## 6. Budget

The film's budget ([film.json](productions/holdshort/film.json)) allows 8 attempts per shot and 900 / 2400 / 5400 render seconds for preview / draft / final, with a 24-hour deadline. Nothing came near a limit. The openings ran with no budget, the fault fixed in section 5; the board now allows 600 / 1800 seconds for preview / draft. The ledgers read (`python -m studio ledger work`):

| Ledger | Tier | Renders | Cache hits | Render seconds | Allowance |
|---|---|---|---|---|---|
| openings (`work/openings`) | preview | 6 | 0 | 51.2 | none |
| | draft | 18 | 0 | 536.8 | none |
| film (`work`) | preview | 7 | 0 | 120.5 | 900 |
| | draft | 9 | 0 | 516.4 | 2400 |
| | final | 5 | 4 | 1046.9 | 5400 |

On this CPU a frame took about 0.08 s at preview, 0.22 s at draft and 0.75 s at final. No render failed. One final render was stopped by hand after about 80 s, because a file it imports had changed under it, and restarted. The ledger has no record of a render that is killed, so those seconds are not counted.

## 7. Honest limits

- **One of three test films was made.** FetchProof and 1Town2Hearts, also named in GPT's plan, were not produced.
- **No three-way comparison.** GPT's plan compares the previous generative pipeline, code-first and a hybrid on each film. V40 made only the code-first film. No generated footage was used or paid for, so there is no measured comparison.
- **The judges saw stills.** Contact sheets cannot show motion, timing or sound. The judges said so ("cannot tell from stills") for the NEVER-list items that need motion. Motion is covered only by the automatic checks.
- **Judges are subagents of the same model family.** They saw no code and no context, but they are not people.
- **Model and token usage are not tracked.** The ledger counts renders and seconds. It does not count tokens spent by the agents writing scenes or judging.
- **No Blender, no GPU, no photoreal.** The look is stylised by design and by constraint: SwiftShader on a CPU.
- **The film is not ready to publish.** It stands at 6/10 from the round-3 judge, and that judge's notes are open: the dark bottom third, the static middle, the end card's details and the rough 3D (see section 4). The judges raised the uniform city-light strip in all three rounds.
- **One judge per film round.** The openings had three judges; each film round had one. A single judge's score is one sample, so 4, then 6, then 6 is a direction, not a measurement.
- **The safe area is a rectangle.** It does not model the column of action buttons that TikTok and Reels put at the right edge, so text there passes the check.
- **Text drawn in 3D is checked only if reported.** A scene reports it with `worldTextBox`; text it does not report is not checked.
- **Preview stutter is unexplained.** The likely cause is aliasing at 270 px, but this was not proven.
