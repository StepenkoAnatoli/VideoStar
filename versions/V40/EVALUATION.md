# V40 evaluation

This is what happened when the studio made its first film, *Holdshort: check first*. It covers what the automatic checks found, what the blind judges said, what was changed, what it cost and what V40 did not do. All rendering ran on this container's CPU in SwiftShader (no GPU), at 30 fps.

## 1. Concepts and openings

Ten concepts were written first, each as a first frame, a twist and a last frame ([concepts.json](productions/holdshort/concepts.json); `python -m studio concepts` validates the board). Three were shortlisted, and each of the seven rejected has a stated reason. The shortlisted three, c01 *Five lights*, c06 *Over the nose* and c10 *Lineup*, each had a 4.5-second opening written and rendered at draft (540×960).

Three judges ranked the openings blind. Each judge was a fresh subagent that saw only contact sheets: six frames per opening, under letters shuffled separately for each judge. The letter key was sealed with a SHA-256 commitment before any ballot was read. That commitment begins `c77eb8603e3c` (tally it with `--commitment c77eb8603e3c --legacy`). It was not recorded outside the folder before the ballots were read: the pack and the ballots entered Git in the same commit, so only the folder vouches for it. The result is in [openings-review/tally.json](productions/holdshort/evaluations/openings-review/tally.json):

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

Its worst three are new. Two are about the 3D and the camera, and one about the end card:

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

**The loop stops here, after three rounds.** The remaining notes are of two kinds. Some ask for richer 3D: ground that stops two-thirds down the frame, a flat taxiway without edge lights, a runway far past the hold line, and nine seconds in which the camera hardly moves. The others are fixes that no round has made yet: a weak end card, labels in the players' button area that line up with their lights only once the aircraft stops, no caption at the clearance, and captions that break with orphans. The score has stopped rising at 6/10. One more round is the owner's call.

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

## 6. Review of the first pull request

A fresh reviewer read the first head of the pull request (dc05427) and tried to break it. It found three medium and ten low faults, all real, and four weaker tests. Each is fixed in its own commit. Where a test is named, it was run against the code before the fix and failed there. The exceptions are noted in the table.

| Fault | Fix | Test |
|---|---|---|
| Packing a blind review into a folder that already held one gave the judges new letter orders, and `tally` then read the old ballots through them | `pack` refuses a folder that holds a pack, key, tally or ballot | `TestMedia.test_pack_refuses_a_folder_that_holds_an_earlier_pack` |
| `av_sync` crashed on a film with no sound track | Each sound event is reported as missing its sound | `TestMedia.test_av_sync_without_a_sound_track` |
| The CLI did not parse on Python 3.11, the oldest the README supports (an f-string reused its own quotes, which only 3.12 allows) | The string is built in two steps | `TestOldestPython` compiles every module with python3.11 |
| The ledger refused a render only once the allowance was spent, so the last render could run far past it; and a repeat of a known render skipped the allowance and deadline | The render's estimated time counts against the allowance; only the attempt cap treats a repeat as free | `TestLedger.test_a_render_that_would_overrun_the_allowance_is_refused`, `test_the_same_render_again_still_costs_time` |
| Two runs on one work folder: each ledger rewrote the file from its own copy, so the last writer dropped the other's entries; renders of one shot shared a partial file, and the second crashed | Ledger writes re-read the file under a lock; each render has its own partial files; two cuts of one tier take turns | `TestLedger.test_two_runs_on_one_ledger_lose_nothing`; render tests `test_two_renders_of_one_shot_at_once`, `test_two_cuts_of_one_tier_at_once` |
| A scene stuck on one frame hung the cut for ever; and any failure after the encoder started was reported as "ffmpeg exited with null" | Every page call has a time limit (`frame_timeout_s`, 60 s by default), the renderer as a whole has a bound, and the real cause is printed | `test_a_scene_stuck_on_a_frame_fails_instead_of_hanging` (render); the old code hung until killed after 90 s |
| The reference card's still thresholds were per frame, so a slow push-in at 60 fps read as a hold | Both are speeds (per second), equal to the old values at 30 fps | `TestReference.test_slow_moves_at_60_fps_are_not_holds` |
| `checks.md` did not name the three problems to fix first, though the docs said it did | It opens with a "Fix first" list | `TestWorst.test_checks_md_names_the_three_to_fix_first` |
| A 3D label behind the camera was projected to a mirrored box and judged; a camera move that shifted five 3D labels read as "everything bouncing at once" | Such a label reports opacity 0; for 3D text the bouncing check removes the motion one scale and shift explain while the camera moves | `TestPhysics.test_a_camera_move_is_not_everything_bouncing`; `tests/js_maths.mjs` (world text) |
| Text inside a block child was measured by the child's whole box | The text nodes' own boxes are measured | `test_text_is_measured_where_it_is_drawn` (render, the nested case) |
| The shot cache key missed the fonts, files the runtime imports, and the browser version, so a change there reused stale frames | The key follows the stylesheet and the runtime's imports, and includes the Playwright version and any `VS_CHROMIUM` browser | `TestRenderKeys.test_dependencies`, `test_key_covers_fonts_the_runtime_and_the_browser` |
| The root README listed folders to V39, started from V38 and named V40 as the next folder | Updated | none (documentation) |
| RESEARCH.md quoted a model name in the article's title | The article is cited by subject, author, date and link | none (documentation) |
| The still-frame zoom test compared a frame with itself | It also compares two frames with independent noise, where a one-way fit reads above the still threshold | `TestReference.test_still_frames_have_no_zoom` (a strengthened test; checked against a one-way fit, not against older code) |
| Flash frames and jumps were tested apart, not together | One test runs `checks.run` on a video with a jump, with and without a beacon flash there | `TestMedia.test_a_flash_excuses_its_jump_from_telemetry_to_the_report` (checked by cutting each link; no link was broken) |
| Section 5 credited the stall and jump fixes to the wrong tests | The tests are named | none (documentation) |
| `cut` printed loudnorm's −13.60 while these notes give −14.1 LUFS. Both describe the master: loudnorm's own meter reads the mastered WAV at −13.6, and FFmpeg's ebur128 meter reads it, and the MP4, at −14.1 | `cut` reports the ebur128 reading (integrated, range, true peak) and keeps loudnorm's figure under its own name | `TestMedia.test_loudness_is_read_by_the_ebu_meter` (a −20 dBFS tone reads −20 LUFS) |

After the fixes, the film was cut again at every tier, since the runtime and the cache key had changed. **Preview: 3 problems,** the same three minor stutters as round 3 (one picture tile at 23 to 25 fps, at 0, 12 and 14 s). **Draft: 0 problems,** 105.1 s to render, 0.23 s a frame. **Final: 0 problems,** 1080×1920 at 30 fps, 15.0 s, H.264 and AAC; 377.2 s to render, 0.84 s a frame (round 3's took 0.75 s); a re-cut with the shot cached took 17.6 s. All three measure −14.1 LUFS integrated, a 4.9 LU loudness range and a −0.9 dBTP true peak. `studio reference` reads the new final as it read round 3's: one shot, a push-in that holds still for 5.87 s, with 14 sound hits.

## 7. GPT's review of the second head

GPT reviewed the second head (762f996) from its files, without running anything, and asked for fixes first. It raised nine blocking and six non-blocking findings. All fifteen were checked against the code and are real; each is fixed in its own commit. Where a test is named, it was run against the code before the fix and failed there.

| Finding | Fix | Test |
|---|---|---|
| Two runs could both pass the budget check, then both spend the last of an allowance | Renders that share a ledger hold its render lock from the check until the render is recorded; a run that waited reuses the render the other made | `TestLedger.test_two_runs_cannot_both_spend_the_last_of_an_allowance` |
| A deadline that had passed did not stop a render until the ledger had a seconds-per-frame estimate | Once the deadline passes, every render is refused; the estimate still refuses one that would end after it | `TestLedger.test_a_passed_deadline_refuses_even_without_an_estimate` |
| The `cut` command let go of its tier before the checks ran, so another cut could replace the master while it was being checked | The tier stays locked from the render until the report is written | `test_the_cut_command_holds_its_tier_until_the_report_is_written` (render) |
| The cache key hashed the files on disk, and Chromium read them again later, so a file edited in between was rendered in its new form under the old key | The browser renders from a snapshot of exactly the bytes that were hashed; a render whose renderer changed while it ran is refused (since replaced: node now runs the hashed renderer bytes, section 8) | `test_a_file_edited_during_a_render_is_not_cached_under_the_old_key`, `test_a_renderer_edited_during_a_render_fails_it` (render; the second replaced in section 8) |
| The picture checks read the joined renders, before the grade and the grain | Jumps, flicker and purple glow read the master. Stutter and stalls still read the renders, because the final tier's grain hides a hold, and both files must have the film's frame count | `TestMedia.test_the_picture_checks_judge_the_master_as_graded` |
| A/V sync skipped an event after the sound track ended. A louder sound later in the window displaced the one on time, and one sound could answer any number of events | Each sound answers one event, pairs within the limits first; a leftover event is early, late or missing | `TestMedia.test_av_sync_matches_each_event_to_a_sound_of_its_own` |
| The blind review sealed only the key, so the letters a judge was shown could be changed after the ballots came in. Nothing checked that a judge saw every sheet once, and a ballot did not say which pack it was for | New packs seal the question, each judge's letters and each sheet's hash with the key; a ballot names the pack; every judge's letters are checked. The stored openings review, an older pack, still tallies to its stored result | `TestReviewTally.test_a_judge_must_be_shown_each_sheet_once`, `test_the_stored_openings_review_still_tallies`; `TestMedia.test_pack_seals_the_letters_and_sheets_and_ballots_name_it` |
| A slow wheel skid or foot slide stayed under the per-frame tolerances, and the higher the frame rate the faster it could be | Travel and roll are summed over 0.5 s; a planted foot is measured from where it landed | `TestPhysics.test_a_slow_skid_is_found_at_any_frame_rate`, `test_a_slow_slide_of_a_planted_foot_is_found_at_any_frame_rate` (each at 24, 30 and 60 fps) |
| The outer time limit killed only node; an FFmpeg failure could go unhandled; a failed render left its partial files | The renderer runs in its own process group, and on the limit both it and Chromium's group are stopped before the call returns. FFmpeg's failures are handled at once; partial files are removed | `test_an_encoder_that_dies_fails_the_render_and_leaves_nothing_behind`, `test_the_time_limit_stops_the_browser_and_the_encoder_too` (render) |
| The key left out the encoder quality, and named a `VS_CHROMIUM` browser by its path. It also kept the first browser name for the whole process | The key holds crf and the version the launched browser reports; a custom browser is also named by its binary's path, size and modification time | `TestRenderKeys.test_key_covers_the_encoder_quality`; `test_a_custom_browser_is_named_by_its_version_and_binary` (render) |
| The typewriter check forgot a typed caption once its text changed | Every typing run is reported | `TestPhysics.test_typing_is_remembered_after_the_text_changes` |
| Flicker was measured across cuts, so a cut from a dark shot to a bright one read as flicker | Measured inside each shot | `TestPerception.test_a_cut_is_not_flicker_but_pumping_inside_a_shot_is` (the old measure reads the cut as 0.038, over the 0.01 limit) |
| The reference card read a one-frame flash as two cuts | A flash whose picture after matches the one before is no cut; a white frame into another picture is one cut | `TestReference.test_a_flash_frame_is_not_two_cuts` |
| ARCHITECTURE said frame N is a function of N alone; random draws and scene state carry over between frames | It says what is true: frame N repeats on a render that starts at frame 0 | none (documentation) |
| The README said the judge's remaining notes ask for richer 3D, not fixes; they also ask for caption, label and end-card fixes | It lists both | none (documentation) |
| Found while re-cutting: the snapshot of the fourth fix had a relative root when the work folder was given relative, as the command line gives it, so every cut from the command line failed before rendering | The snapshot root is absolute | `test_a_work_folder_given_relative_renders` (render) |

Two of these were smaller in practice than in the review. With the old code, Chromium and FFmpeg did not outlive a killed renderer for long: they saw their pipes close and exited about half a second later, after the cut had moved on. So the fault was a race, not a leak. And none of the film's checks changed result: its one 15-second shot has no cut, no flash, no planted feet, and wheels that roll without slipping over 30 m.

After the fixes the film was cut again at every tier, since the renderer, the runtime and the cache key had changed. The first attempt failed at every tier within a second, before a frame was drawn: that is how the last row of the table was found, and the ledger keeps the three failed renders. **Preview: 3 problems,** the same three minor stutters as before (one picture tile at 23 to 25 fps, at 0, 12 and 14 s). **Draft: 0 problems,** 105.8 s to render, 0.24 s a frame. **Final: 0 problems,** 372.7 s to render, 0.83 s a frame; a re-cut with the shot cached took 18.2 s. Each cut has 450 frames at 30 fps in both the joined renders and the master, as the new frame check requires. All three measure −14.1 LUFS integrated, a 4.9 LU loudness range and a −0.9 dBTP true peak, and each of the six sounding events has a sound of its own. `studio reference` reads the new final as before: one shot, a push-in that holds still for 5.87 s, with 14 sound hits.

## 8. GPT's review of the third head

GPT reviewed the third head (e918709) from its files; its own checkout failed, so it ran nothing but one FFmpeg example. It found six of the fifteen earlier findings fully closed and the rest closed in part, and asked for fixes first: seven blocking findings and six non-blocking ones. All thirteen were checked against the code and are real; each is fixed in its own commit. Where a test is named, it was run against the code before the fix and failed there.

| Finding | Fix | Test |
|---|---|---|
| Two scenes that import each other reach the same files, so they had the same cache key | The key also covers the scene's own path | `TestRenderKeys.test_two_scenes_that_import_each_other_have_their_own_keys` |
| A run that opened a fresh ledger later and wrote last moved the deadline later, and each run wrote its own budget over the stored one | A run opened with a budget declares it under the file lock. The deadline counts from the earliest time any run that wrote to the ledger opened it. Each run holds to the budget it was opened with; the file keeps the one declared last | `TestLedger.test_a_run_opened_later_cannot_move_the_deadline`, `test_a_run_writes_the_stored_budget_not_its_own` |
| A run that waited for another's render of the same shot checked the budget before looking for that render, so it could be refused instead of reusing it | It takes the render turn, looks in the cache, and only then checks the budget | `test_a_run_that_waited_reuses_the_render_even_with_no_allowance_left` (render) |
| A grade that holds frames passed every timing check: `fps=15,fps=30` keeps 90 frames at 30 fps and shows each picture twice, the timing checks read the renders before the grade, and the final tier's grain hid the holds in the master | Stutter and stalls read the renders through the film's grade, without grain. The master's frames must also be one frame apart in time | `TestMedia.test_a_grade_that_holds_frames_is_found_under_the_grain`, `test_a_master_with_uneven_frame_times_is_reported` (replaced in round 3 by `test_a_master_whose_frames_are_not_at_their_times_is_reported`; the old checks caught the uneven masters tried, but only as a wrong frame count or rate) |
| Nearest-first pairing could leave an event without its sound where another pairing put both in sync: events at 1.0 and 1.1 s, sounds at 1.075 and 1.2 s | Pairing finds the most events in sync, then the smallest total offset, with a dynamic programme over both time-ordered lists, O(N·M) in time and memory (this row said "in one pass" until GPT's third review). It agrees with brute force on 3000 random cases | `TestMedia.test_av_sync_pairs_as_many_events_as_it_can` |
| The `cut` command read the film before taking its tier, and `cut.make` read it again after, so a film edited while the cut waited was rendered in one form and checked in another | The film is read once the tier is held; the cut, its telemetry and its check use that one reading | `test_the_cut_command_reads_the_film_once_it_has_its_tier` (render) |
| A render stopped by Ctrl+C was not recorded, and SIGTERM ended the command outright, leaving the renderer running | Every render that started and did not finish is recorded as failed, with the time it ran; a stopped one is marked `interrupted`. The command line turns SIGTERM into an exit, so the render is stopped and recorded as with Ctrl+C. A process killed with SIGKILL still records nothing | `test_a_cut_stopped_by_ctrl_c_or_sigterm_records_the_render_it_stopped` (render; it drives the real command) |
| Node ran the live renderer, and its bytes were compared afterwards, so a renderer edited as node started and put back before it ended was cached under the original key | Node runs a copy of the renderer bytes that were hashed | `test_the_render_runs_the_renderer_it_was_keyed_on` (render), which replaces `test_a_renderer_edited_during_a_render_fails_it` |
| A pack's commitment was checked only against the pack's own folder, and its version was read from that folder, so a version 2 pack rewritten as version 1 lost its sheet and ballot checks | `tally --commitment` checks the pack against an id recorded elsewhere when it was made. A version 1 pack is tallied only with `--legacy` | `TestReviewTally.test_a_pack_resealed_with_another_key_fails_the_recorded_commitment`, `test_an_old_pack_is_tallied_only_when_asked_for` |
| Wheels were paired by their place in the list, and frames in the air were judged | Each wheel is followed by its id, and only from one grounded frame to the next | `TestPhysics.test_wheels_are_matched_by_id_and_judged_only_on_the_ground` |
| A typing run survived its caption leaving the screen, so a line set whole each time it appeared read as typing | A run ends when its caption is gone or hidden | `TestPhysics.test_a_caption_shown_whole_each_time_it_appears_does_not_type` |
| Code a scene's modules run as they load (a `Math.random()` at the top of the file) ran before the seeded generator was installed | The renderer installs the seeded clock and generator, then imports the scene | `test_renders_are_deterministic` (render), which now also compares a draw made as the probe scene's module loads |
| Section 4 said the judge's remaining notes were all about the 3D | It names both kinds: richer 3D, and fixes no round has made | none (documentation) |

After the fixes the film was cut again at every tier, since the renderer and the runtime had changed, and with them every shot key. The results are the same as after section 7. **Preview: 3 problems,** the same three minor stutters (one picture tile at 23 to 25 fps, at 0, 12 and 14 s). **Draft: 0 problems,** 105.8 s to render, 0.24 s a frame. **Final: 0 problems,** 358.6 s to render, 0.80 s a frame; a re-cut with the shot cached took 17.3 s. Each cut has 450 frames at 30 fps in the joined renders and in the master, and the master's frames are evenly spaced. All three measure −14.1 LUFS integrated, a 4.9 LU loudness range and a −0.9 dBTP true peak, and each of the six sounding events still has a sound of its own. `studio reference` reads the new final as before: one shot, a push-in that holds still for 5.87 s, with 14 sound hits. No check result changed, and none was expected to: the film has no finish grade, and its jet is grounded in every frame with its six wheels always listed in the same order.

## 9. GPT's review of the fourth head

GPT reviewed the fourth head (7e90aa5) from its files and small reproductions of its own; its checkout failed again. It found ten of the thirteen findings of section 8 closed and three closed in part, and asked for fixes first: three blocking findings and five non-blocking ones. All eight were checked against the code before they were fixed. Seven reproduced as described. One example did not: GPT's sound 45 ms early for an event at 1.0 s passes here, but the fault is real, since a search over event times on a 1 ms grid over 20 s found 1,026 sounds exactly at a limit that were rejected. Each finding is fixed in its own commit, and each test was run against the code before its fix and failed there.

| Finding | Fix | Test |
|---|---|---|
| A repeat of a finished render was exempt from the attempt cap whichever shot had made it, so a shot that had used its attempts could render a key another shot had finished | Only the same shot's earlier render of the key is a repeat | `TestLedger.test_another_shots_render_is_not_a_free_attempt` |
| Ctrl+C or SIGTERM after the cache marker was moved into place but before the ledger record left a complete cache entry with no spend recorded | A finished render is recorded first, then its files are moved into place with the marker last; Ctrl+C and SIGTERM are held until both are done, then delivered. A stop before the record still records a failed render | `test_a_render_stopped_while_it_is_published_is_recorded_and_whole` (render: SIGINT and SIGTERM as the marker lands, SIGINT as the video lands) |
| The timestamp check compared each frame with the one before it, so a master a second late (`setpts=PTS+1/TB`) passed, and so did a reversed or shuffled one, whose timestamps stay even | The master needs one timestamp per film frame, frame k within a quarter of a frame of k/fps. A grade may use only filters that keep every frame where it is (`film.GRADE_FILTERS`); `fps`, `setpts`, `reverse`, `select`, `tmix`, `crop`, `hflip`, labels and second chains are refused when the film is loaded, and a `finish` that is not an object is reported instead of crashing the check | `TestMedia.test_a_master_whose_frames_are_not_at_their_times_is_reported`, `test_the_master_must_have_a_timestamp_for_every_frame`, `TestFilm.test_a_grade_may_only_use_filters_that_keep_every_frame_where_it_is` |
| The joined picture was named by the first six characters of each shot key, so a cut whose keys began the same way reused another cut's footage, and a shot's files were reused without checking the key in their metadata | The picture is named by a SHA-256 over every full key in order; a shot's files are reused only when their metadata holds the whole key | `TestMedia.test_cuts_whose_shot_keys_share_a_prefix_do_not_share_a_picture`, `test_a_cache_entry_for_another_key_is_not_reused` (render) |
| The first 5 ms of the sound was compared with itself, so a sound at t=0 was never an onset, and the reference card skipped that window too | The first window is compared with the track's median level: a click at t=0 is heard, and a bed playing from the start is not. The Holdshort masters' 14 hits are unchanged | `TestMedia.test_a_sound_at_the_very_start_is_heard` |
| Offsets were compared with the sync limits as floats, so a sound exactly 45 ms early or 125 ms late could fall a hair outside | An offset within a nanosecond of a limit counts as on it; the same search finds none rejected | `TestMedia.test_a_sound_exactly_at_a_limit_is_in_sync` |
| `tally` still accepted a version 2 pack with no recorded commitment, checking it only against its own folder | A version 2 pack needs `--commitment` unless `--unanchored` asks for the weaker check, which the command line flags on stderr. A version 1 pack keeps `--legacy`. A refused tally is a message and exit code 1, not a traceback | `TestMedia.test_pack_seals_the_letters_and_sheets_and_ballots_name_it` (it also drives the command) |
| The docs said the sync pairing takes one pass over both lists; it fills a table of events by onsets | The docstring, ARCHITECTURE and the row in section 8 say O(N·M) in time and memory | none (documentation) |

After the fixes the film was cut again at every tier. The renderer and the runtime were not touched, so the shot keys did not change and each cut reused its render: preview, draft and final took 10.4, 13.1 and 24.6 s and spent no render seconds. Each joined picture has a new name (the hash of the full keys), so each was joined again from the cached render. The results are those of section 8. **Preview: 3 problems,** the same three minor stutters at 0, 12 and 14 s. **Draft and final: 0 problems.** Each master has 450 frames at 30 fps, every frame within a quarter of a frame of its time; each measures −14.1 LUFS, 4.9 LU and −0.9 dBTP; each of the six sounding events has a sound of its own; and `studio reference` reads the final as one shot, a push-in that holds still for 5.87 s, with the same 14 sound hits.

## 10. GPT's review of the fifth head

GPT reviewed the fifth head (61cd3fd). It found seven of the eight findings of section 9 closed and one, the grade allowlist, closed in part. Two findings of section 8 stayed in part for faults this round names: the timing of a graded picture (the first and third findings below) and interrupted renders (the fifth). It asked for fixes first: three blocking findings and three non-blocking ones. All six reproduced here before they were fixed. Each fix is in its own commit, and each test was run against the code before its fix and failed there. Fixing the sixth turned up a seventh fault of the same kind as the first, fixed in a commit of its own. One fix went wrong first and was caught before it was committed: decoding the sound from the first video frame's timestamp, without `-copyts`, misplaced a file whose streams both start a second in, because FFmpeg moves a file's earliest start to zero before filtering. The test for the second finding now includes such a file.

| Finding | Fix | Test |
|---|---|---|
| The grade parser read quotes and backslashes differently from FFmpeg, so `negate@'x\',reverse,negate@x'\'` read as one `negate` with an instance id while FFmpeg ran `reverse`; FFmpeg 6.1.1 played the frames backwards | The grade is read the way FFmpeg reads a filter graph: a quote runs to the next quote with no escapes inside, and outside quotes a backslash takes the next character. Every filter name must be a plain word, with no `@`, quote or backslash. Of 9,143 generated grades with `reverse` in their options, 2,000 are accepted; FFmpeg refuses 1,993 of them and runs 7 with every frame in place | `TestFilm.test_a_grade_may_only_use_filters_that_keep_every_frame_where_it_is`, `TestMedia.test_no_grade_the_film_spec_accepts_moves_a_frame_in_ffmpeg` (runs each accepted grade through FFmpeg and follows a moving square) |
| The sound was decoded to bare samples, losing the audio stream's start time, so a sound track that starts a second after the picture was heard from the first frame | The sound is decoded on the film's timeline: FFmpeg keeps the file's timestamps (`-copyts`), and `aresample` places each sample by its own from the first video frame, padding a late start with silence and dropping what comes before the picture, such as an AAC encoder's priming. The Holdshort masters' 14 hits are unchanged | `TestMedia.test_sound_is_timed_on_the_films_timeline_not_from_its_first_sample` (a late sound track, and a file whose streams both start a second in) |
| Stutter and stalls were judged through the grade only, and `vignette` dithers every frame by default, so a picture frozen for a second while its telemetry moved passed | Stutter and stalls are judged on the joined renders and, when there is a grade, on the renders through it; a fault seen in either is reported once, and one seen only through the grade says so | `TestMedia.test_a_grade_that_dithers_cannot_hide_a_frozen_render` |
| A shot's files were named by part of its key, so if two keys shared that part, a replacement that failed half way could leave the old key's marker on the new footage | A shot's files are named by its whole key, and the old marker is removed before any file is replaced | `TestProbeRender.test_a_failed_replacement_cannot_leave_another_keys_marker_on_new_footage` (render) |
| A second Ctrl+C or SIGTERM during the grace period of a stopped render broke out of the wait before the kill, so a renderer that ignored SIGTERM ran on; one while the failure was recorded left the render uncounted | Stopping the renderer, recording the failure and removing the partial files run with Ctrl+C and SIGTERM held, and held signals are delivered when each is done | `TestStop.test_a_second_signal_cannot_cut_the_renderers_cleanup_short`, `TestProbeRender.test_a_second_ctrl_c_cannot_stop_a_stopped_render_being_recorded` (render) |
| A `finish` of null, [], false or "" passed validation as no finish, while the cut read it as given and failed after every shot had rendered | Only a missing finish is no finish; one that is there must be an object | `TestFilm.test_a_finish_that_is_not_an_object_is_refused` |
| Found while fixing the sixth: the final cut writes `finish.grain` into the filter graph as `noise=alls=<grain>` unchecked, so a grain of `1,reverse,noise=alls=1` passed and played the final master backwards | The grain must be a whole number from 0 to 100, FFmpeg's range for it | `TestMedia.test_the_grain_cannot_carry_a_filter_into_the_master` |

The fourth fix renamed every shot's files, so the film was rendered again at every tier straight after it. None of the later fixes touched the renderer or the scenes, so the shot keys stayed the same. **Preview: 3 problems,** the same three minor stutters, 50.7 s to render. **Draft: 0 problems,** 146.0 s to render, 0.32 s a frame. **Final: 0 problems,** 530.8 s to render, 1.18 s a frame, slower than the 0.75 to 0.84 s of earlier rounds because other work ran on the same machine at the time. After the last fix the film was cut again from the cache at every tier, in 9.5, 14.4 and 26.4 s, with no render seconds and the same results. Each master measures −14.1 LUFS, 4.9 LU and −0.9 dBTP, and `studio reference` reads the final as one shot, a push-in that holds still for 5.87 s, with the same 14 sound hits.

## 11. GPT's review of the sixth head

GPT reviewed the sixth head (2b52df5) through GitHub's file view, with probes of its own on FFmpeg 7.1.5; it could not clone. It found four of the seven fixes of section 10 closed and three in part (the sound's timing, timing a graded picture and stopping a render), and asked for fixes first: four blocking findings and one non-blocking. All five reproduced here, on FFmpeg 6.1.1. Each fix is in its own commit, with a test that failed on the code before it. The third finding's test needs the fix's new argument, so the old code was run on the same steps instead: it reported nothing for a frozen master.

| Finding | Fix | Test |
|---|---|---|
| FFmpeg's `aresample` fills a gap, or trims an overlap, only where timestamps and samples disagree by more than 100 ms by default, so an 80 ms gap in the sound's timestamps vanished: a click stamped at 0.58 s was heard at 0.5 s, and an event at 0.4 s whose sound is 180 ms late passed | The threshold is half a 5 ms hop | `TestMedia.test_a_gap_in_the_sounds_timestamps_moves_what_follows_it` (MP4 and Matroska) |
| The start of the sound was counted in 48 kHz samples, but FFmpeg counts it at the rate of the audio going in: in a 44.1 kHz file whose streams start a second in, every sound was heard 95 ms early; with the audio half a second ahead of the picture, 45 ms early | The samples are placed at the track's own rate, then converted to 48 kHz | `TestMedia.test_sound_is_timed_from_the_picture_at_any_sample_rate` (48 and 44.1 kHz; audio leading, both streams late, both together) |
| The checks graded the renders again to time the grade, apart from the mux that made the master, so a grade that reads a file (`lut3d`) could read another: a LUT that turned every pixel grey froze the master, was swapped for an identity LUT before the checks ran, and no stall was reported | The mux splits the graded picture and writes the master and a small grey view from the same frames; the checks time the grade on that view, and a graded cut record without one is refused. Stalls are also judged on the master itself when it has no grain | `TestMedia.test_the_checks_time_the_grade_the_master_was_made_with` (a swapped LUT at draft and at final, and a master that froze with no grade) |
| The renderer was started before the block that stops it, so a Ctrl+C after the process existed but before the studio held it left it running, in a session of its own | The renderer is started with Ctrl+C and SIGTERM held, inside that block | `TestStop.test_a_stop_while_the_renderer_starts_still_stops_it` (render) |
| Faults that overlapped kept the first found: one stuttering tile in the renders hid eight once graded, and a short hold hid a longer one | Overlapping faults are one fault, reported as the worst of them over all the time they cover, and said to be in the grade or the master only when that view's is worse | `TestMedia.test_a_fault_seen_in_two_views_is_reported_at_its_worst` |

Two choices in the fixes. Stutter is not judged on the master, only stalls: tried, it read a grade that pumps the brightness as a low frame rate though nothing was held, which an existing test showed, and the flicker check reports that fault. And with gaps placed, a quiet bed that starts again after the silence of a gap is itself heard as a sound starting (section 15).

None of the fixes touched the renderer or the scenes, so each cut reused its render: preview, draft and final took 9.4, 12.3 and 24.1 s and spent no render seconds. The film has no grade, so it is muxed as before, and all three masters are byte for byte those of section 10. **Preview: 3 problems,** the same three minor stutters. **Draft and final: 0 problems.** Each measures −14.1 LUFS, 4.9 LU and −0.9 dBTP, and `studio reference` reads the final as one shot, a push-in that holds still for 5.87 s, with the same 14 sound hits.

## 12. GPT's review of the seventh head

GPT reviewed the seventh head (721e8e1) through GitHub's file view, with probes of its own on FFmpeg 7.1.5; its clone and the archive download failed. It found four of the five fixes of section 11 closed and one, the graded view's integrity, closed in part. Six sound-timing probes of its own (gaps, overlaps and audio leading the picture, at 48 and 44.1 kHz) all landed within the 5 ms analysis step. It asked for fixes first: three blocking findings and a fourth on wording. All four were checked against the code here. The first reproduced as described, and so did the third, with GPT's own sequence. The second was shown by a test that stops a re-cut where GPT said. Each fix is in its own commit, with a test that fails on the code before it, except the wording fix.

| Finding | Fix | Test |
|---|---|---|
| A grade can freeze the picture and hide it: `lut=y=128:u=128:v=128,vignette` turned every frame the same grey, and `vignette`'s dither then changed each frame of the graded view by about a level here and there, above the stall threshold on every frame. With grain the master is not watched for stalls, so nothing was reported | A frame is held when its change has no structure: after its median and its mean over 31-pixel windows are taken away, the square root of the mean product of adjacent pixels' changes is below 0.001 (ARCHITECTURE, Watching the picture) | `TestMedia.test_a_grade_that_freezes_the_picture_under_vignettes_dither_is_a_stall` (draft and final, with grain), `TestPerception.test_a_picture_frozen_under_noise_or_a_lift_is_held`, `TestPerception.test_a_slow_small_subject_is_not_a_stall` |
| A re-cut stopped after the new master replaced the old one, but before the new graded view did, left the old view, the old cut record and the old check report beside the new master: the old report read as the new master's, and the checks took the old view with it | `cut.json` and the check reports are removed before the cut replaces anything they describe. A graded master and its view carry one id from the run that wrote both, the cut record keeps it, and the checks refuse a view whose id is not the master's and the record's | `TestMedia.test_a_cut_stopped_between_master_and_view_leaves_no_report_of_either` |
| A shot's earlier render of a key exempted every later render of that key from the attempt cap, so with one attempt allowed a hundred failed re-renders all passed | The exemption holds only while the shot's last render of the key succeeded | `TestLedger.test_a_failed_render_again_uses_an_attempt` |
| The renderer's header still said frame N is the same image on every run | It says so for one machine, as ARCHITECTURE and section 15 do | wording |

Two notes on the first fix. A per-pixel noise floor was tried first, counting a change of up to two levels as none. It found GPT's case, but it called slow moves of the jet held, giving four or five false stalls at draft. Agreement between one frame's change and the next was tried too, and dropped: the jet's slowest moves disagree from frame to frame as well. The measure kept reads every moving frame of the Holdshort renders at 0.0020 or more, at every tier, in the renders and in the master, so the film has no false stall. A grey picture frozen under `vignette` (several strengths, modes and grey levels) reads 0.0004 or less at final, 0.0005 at draft and 0.0008 at preview, where the margin is smallest (section 15). Over a frozen grey picture, every animated `vignette` and brightness pump in a sweep of 22 was reported as a stall, flicker or stutter at draft and final. The new measure also misreads fewer small subjects: squares of 4 and 2 pixels moving half a pixel a frame read as held on every frame before, and now do not.

The renderer's bytes are part of every shot key, so the wording fix changed every key, and the film was rendered again at every tier before the deadline: preview 43.2 s (0.096 s a frame), draft 126.4 s (0.28 s) and final 431.1 s (0.96 s). The draft render used the deck shot's last draft attempt. After the other fixes the film was cut again from the cache, in 12, 17 and 31 s, with other work running on the machine. **Preview: 3 problems,** the same three minor stutters at 0, 12 and 14 s. **Draft and final: 0 problems.** Each measures −14.1 LUFS, 4.9 LU and −0.9 dBTP, and `studio reference` reads the final as one shot, a push-in that holds still for 5.87 s, with the same 14 sound hits. The film has no grade, so its masters carry no mux id and are muxed as before.

Found while verifying this head. The clean clone's preview render differed slightly from the working copy's re-render above, under the same key, from frame 29 to the next keyframe at 250 (at least 52.9 dB PSNR), as section 10's render had differed from a fresh one; the telemetry was the same. Both versions were reproduced on this machine, as below, so section 11's explanation, that SwiftShader's output may depend on the processor, was wrong. The frames are the same: lossless renders of the shot's first 45 frames, twice idle and once under load, matched. The encode is not. The PNG stream of a fresh render, piped into FFmpeg 6.1.1 with the renderer's own arguments, gives the clone's video; read from a file instead, it decodes to exactly the frames of the working copy's re-render, which are also exactly those of section 10's render. The decoded frames, their timestamps and x264's settings are the same either way, and with x264 on one thread the two encodes still differ, from frame 17. The renderer always pipes its frames; what made two of its runs encode as from a file was not found (CPU load did not). No code changed for this: a change to the renderer changes every shot key, and the deck shot has no draft attempts left (section 14, Budget).

## 13. GPT's review of the eighth head

GPT reviewed the eighth head (f5d5805) through GitHub's connector, with NumPy and FFmpeg probes of its own on FFmpeg 7.1.5; its clone and the archive download failed, and it did not run the test suite. It found two of the four fixes of section 12 closed (the interrupted re-cut and the renderer's header) and two in part. It accepted the encode finding of section 12 as not blocking, on three conditions: no byte- or pixel-identical encode is promised, the variation does not invalidate the checks, and the encoded file is identified where exact reproducibility matters. It asked for fixes first: four blocking findings and two others. All six were checked against the code here. GPT's flipping patterns, its two grades (0.00119 to 0.00128, and 0.025 to 0.026, with nothing held) and its attempt sequence reproduced as described; the publication failure was shown by making each of the three moves fail. Each fix is in its own commit, with a test that fails on the code before it.

| Finding | Fix | Test |
|---|---|---|
| `vignette`'s dither, made coherent by a contrast or a blur after it, still hid a frozen picture: under `lut=y=128:u=128:v=128,vignette,eq=contrast=5,gblur=sigma=2` every frame read 0.0012 to 0.0013, above the 0.001 threshold, and under GPT's second grade 0.025 | Before it opens the ledger or renders anything, the cut runs the grade on a still picture (colour bars, held for the film's frames at its frame rate) and refuses it if any frame differs from the first: a dithering `vignette`, and anything driven by `t` or `n`. `vignette=dither=0` is accepted | `TestMedia.test_a_grade_that_changes_a_still_picture_is_refused_before_rendering`; GPT's two grades, with the dither off as the cut accepts them, added to `TestMedia.test_a_grade_that_freezes_the_picture_under_vignettes_dither_is_a_stall` |
| A change that disagrees with its neighbours read as no change: a checkerboard or stripes flipping every frame, and a fine grating moving a pixel a frame, read as held on 29 of 29 frames | Each direction's agreement counts whatever its sign, at one and at two pixels apart, and the larger sum is used | `TestPerception.test_high_contrast_motion_is_not_a_hold` |
| With two attempts allowed, keys A and B rendered and then failed recoveries of both were all allowed: four attempts | No render starts once a shot has used its attempts, a repeat of its own finished render included; a repeat that succeeds while an attempt is left still uses none | `TestLedger.test_no_render_starts_once_the_attempts_are_used`, and three older ledger tests rewritten for the rule |
| A render whose files could not be moved into the cache stayed recorded as finished, and its failure was not recorded, so the same key could be tried again for ever | The finished render carries its run's id; a failure to move its files is recorded as failed, with no more time, and that run counts as one failed attempt, not as a finished render as well | `TestProbeRender.test_a_render_whose_files_cannot_be_put_in_place_is_a_failed_attempt` (video, telemetry and metadata), `TestLedger.test_a_render_left_unpublished_is_one_failed_attempt` |
| The cut record's mux id was optional: a record with none took any view written with its master | The record must name it | `TestMedia.test_a_graded_cut_record_must_name_its_mux` |
| The joined picture was named by the shot keys alone, so a shot rendered again under its key, a slightly different encode, was cut from the joined picture of its old file | The name covers each shot's key and the SHA-256 of its file, and the cut record gives each shot's digest (GPT's last condition above) | `TestMedia.test_the_joined_picture_is_the_shots_files_as_they_are_now` |

Notes on the fixes. GPT suggested reading `vignette`'s options to require its dither off. Running the grade on a still picture covers that, whatever options or expressions turn the dither on, and every grade that changes over time as well, so the cut no longer accepts the animated grades section 15 used to list as a limit. The measure alone could not have done it: GPT's grades read the same under the new measure, and raising the threshold would not reach 0.025. For the attempt cap GPT left a choice between a strict cap and a bounded allowance for recovering finished renders. The strict cap was chosen, since it needs no second limit; its cost is in section 14. The new hold measure leaves the Holdshort figures as they were: the least moving frame of the renders and of the masters is 0.0020 at final, 0.0023 at draft and 0.0028 at preview, a grey picture frozen under `vignette`'s dither reads at most 0.0008 (preview), and the slow small subjects read as before. It narrows the margin on noise: a 90×160 test picture frozen under one level of random dither reads 0.00082 with the test's seed, where it read 0.00058, and up to 0.00086 over four seeds. A third distance was tried and dropped: it added noise and found nothing the first two missed, since pixel-sized random textures moving 1 to 6 pixels a frame already read 0.005 or more. A grade FFmpeg cannot run, such as one with an unknown option, used to fail at the mux, after the renders; it now fails before them.

None of the fixes touched the renderer or the scenes, so each cut reused its render: preview, draft and final took 11.0, 13.7 and 23.9 s, before the deadline, and spent no render seconds. Each joined picture was joined again once, since its name now includes the shot file's digest. **Preview: 3 problems,** the same three minor stutters at 0, 12 and 14 s. **Draft and final: 0 problems.** Each measures −14.1 LUFS, 4.9 LU and −0.9 dBTP, and `studio reference` reads the final as one shot, a push-in that holds still for 5.87 s, with the same 14 sound hits. The film has no grade, so the still-picture test does not run for it.

## 14. Budget

The film's budget ([film.json](productions/holdshort/film.json)) allows 8 attempts per shot and 900 / 2400 / 5400 render seconds for preview / draft / final, with a 24-hour deadline. Render seconds have used at most 58% of an allowance (final: 3117.6 of 5400 s). Attempts came closer: the deck shot has used all 8 of its draft attempts (seven renders and the failed one), 7 of 8 at final and 6 of 8 at preview, so no further draft render is allowed until the budget is raised, which is the owner's call. Since section 13 that holds for a repeat of a finished render too: the draft's cached deck shot is its only copy, and if its file were deleted the draft could not be cut again until then. The deadline is the other limit: the film ledger's 24 hours run to 17:11 UTC on 15 December 2026. After that the studio refuses every new render, and a cut whose shots are all cached still runs, so a change to a scene or to the renderer would need the owner to extend it. The openings ran with no budget, the fault fixed in section 5; the board now allows 600 / 1800 seconds for preview / draft. The ledgers read (`python -m studio ledger work`):

| Ledger | Tier | Renders | Cache hits | Render seconds | Allowance |
|---|---|---|---|---|---|
| openings (`work/openings`) | preview | 6 | 0 | 51.2 | none |
| | draft | 18 | 0 | 536.8 | none |
| film (`work`) | preview | 12 | 7 | 328.4 | 900 |
| | draft | 14 | 6 | 1105.8 | 2400 |
| | final | 10 | 12 | 3117.6 | 5400 |

The film's figures include the re-cuts of sections 6 to 13. On this CPU a frame took about 0.08 to 0.11 s at preview, 0.22 to 0.32 s at draft and 0.75 to 1.18 s at final; the slowest of each are section 10's renders, made while other work ran on the machine. Three renders failed, one per tier, each after 0.3 s: the fault found while re-cutting in section 7. The ledger counts their seconds. One final render was stopped by hand after about 80 s, because a file it imports had changed under it, and restarted. At the time a stopped render left no record, so those seconds are not counted; since section 8, Ctrl+C and SIGTERM are recorded.

## 15. Honest limits

- **One of three test films was made.** FetchProof and 1Town2Hearts, also named in GPT's plan, were not produced.
- **No three-way comparison.** GPT's plan compares the previous generative pipeline, code-first and a hybrid on each film. V40 made only the code-first film. No generated footage was used or paid for, so there is no measured comparison.
- **The judges saw stills.** Contact sheets cannot show motion, timing or sound. The judges said so ("cannot tell from stills") for the NEVER-list items that need motion. Motion is covered only by the automatic checks.
- **Judges are subagents of the same model family.** They saw no code and no context, but they are not people.
- **Model and token usage are not tracked.** The ledger counts renders and seconds. It does not count tokens spent by the agents writing scenes or judging.
- **No Blender, no GPU, no photoreal.** The look is stylised by design and by constraint: SwiftShader on a CPU.
- **The film is not ready to publish.** It stands at 6/10 from the round-3 judge, and that judge's notes are open: the dark bottom third, the static middle, the end card, the labels in the players' button area, the missing caption at the clearance, the caption breaks and the rough 3D (see section 4). The judges raised the uniform city-light strip in all three rounds.
- **One judge per film round.** The openings had three judges; each film round had one. A single judge's score is one sample, so 4, then 6, then 6 is a direction, not a measurement.
- **The safe area is a rectangle.** It does not model the column of action buttons that TikTok and Reels put at the right edge, so text there passes the check.
- **Text drawn in 3D is checked only if reported.** A scene reports it with `worldTextBox`; text it does not report is not checked.
- **On Windows, runs must not share a work folder.** The ledger and the per-tier cut lock use `fcntl`, which Windows lacks; there, two runs on one folder can still lose ledger entries.
- **A render killed outright is not counted.** Ctrl+C and SIGTERM are recorded, but if the studio's own process is killed with SIGKILL, the render it started records nothing and its renderer runs on in its own process group until it ends. Nor is a render whose record cannot be written, as on a full disk, where the ledger's own file cannot be written either.
- **The stored openings review is anchored only by its folder.** Its commitment was not recorded anywhere else before its ballots were read; the pack and the ballots entered Git together. Later packs should have their pack id recorded when they are made.
- **A grade cannot change time.** A grade may use only filters that keep every frame where it is, and may not change a still picture over time: `vignette` needs `dither=0`, and nothing in a grade may be driven by `t` or `n` (section 13). A frame blend, a speed ramp or a freeze would need the telemetry and the sound changed with the picture, which the studio does not do.
- **A quiet sound counts as a sound.** A sound starts wherever the level rises 10 dB within 5 ms, however quiet it is. A faint bed that starts again after silence, as after a gap in the sound's timestamps, is heard as a sound starting, and could stand in for an event's sound.
- **A shot's key fixes what is drawn, not the bytes of its video.** The renderer draws the same frames on every run here (section 12), but FFmpeg's H.264 encode of them is not quite repeatable: the same frames come out as one of two slightly different videos, depending on how FFmpeg reads its input (with the renderer's settings they differ from frame 29 to the next keyframe at 250, by at least 52.9 dB PSNR and at most 27 levels of 255 in luma; with x264 on one thread they still differ). What makes a run of the renderer, which always pipes its frames, encode one way or the other was not found. A cached render is reused as it is, so a fresh clone can cut a picture that differs slightly from the one measured here; each time this was seen, the checks gave the same results (the clean clones' previews: the same three problems). Since section 13 the cut record gives the SHA-256 of each shot file it joined, so the encoded files a cut used are identified. The renderer's header says the frames repeat on one machine, which holds for the frames; it was left as it is, because any change to the renderer changes every shot key and needs a render the budget no longer allows (section 14). The key also does not cover the machine; no difference between machines has been seen.
- **A hold is a change with no structure.** A frame is held when what is left of its change, after a lift of the whole frame and a smooth change across it are taken away, agrees with no neighbour one or two pixels away, in either direction (sections 12 and 13). Noise that is new on every frame is told from a change only by averaging over the frame, so the margin is narrow: a grey picture frozen under `vignette`'s dither reads up to 0.0008 at preview against the 0.001 threshold, and a 90×160 test picture under one level of random dither up to 0.00086. The cut refuses a grade that dithers or otherwise changes a still picture (section 13), so such noise reaches the checks only in a master made some other way, and there a contrast or a blur after the dither would hide a hold, as GPT's grades did. A change that agrees with no pixel one or two away, in either direction, would read as held; none was found, and pixel-sized random textures moving 1 to 6 pixels a frame read 0.005 or more. A faint subject moving slowly alone in a still frame (an 8-pixel square 10 levels above its background, half a pixel a frame) reads as held, as it did before.
- **Preview stutter is unexplained.** The likely cause is aliasing at 270 px, but this was not proven.
