# V40 architecture

```
concept board ──► openings ──► blind review ──► film spec ──► cut (preview → draft → final)
 10 concepts      3 scenes,     contact sheets,   shots, story     │
 shortlist 3      rendered and  per-judge order,  clock, rules,    ├─ render each shot (cached by content)
 reasons          checked       sealed key,       budget, NEVER    ├─ join, design sound from telemetry, master −14 LUFS
                  before        Borda + Kendall's list             ├─ watch the picture, check telemetry, check A/V sync
                  judging       W, ties reported                   └─ checks.md: worst first, fix three, cut again
```

Everything a step needs is in files: the board (`concepts.json`), the film (`film.json`), the scenes, the sound module, the ballots and tally, the ledger, the cut record and the check report. A run that stops can resume from them, and nothing depends on memory of an earlier run.

## The scene contract

A scene is an ES module. Its default export is `{ setup(ctx) → { render(t, frame) → telemetry } }`.

- `ctx` holds `width`, `height`, `fps`, `scale` (the tier), `params` (from the film spec), `stage` and `overlay` (DOM nodes for WebGL and for HTML type) and a seeded `rng`.
- `t` is shot time in seconds. A film with `"story_clock": true` gives every shot `params.t0`, its start time in the film. Scenes then animate on `T = t0 + t`, so a cut never jumps the aircraft or the lights. `film.validate` refuses a film whose `t0` values do not match the timeline.
- Determinism ([library/vs.js](library/vs.js)): before the scene's modules are even imported, `Math.random`, `Date.now` and `performance.now` are replaced with a seeded generator and the virtual clock (the renderer installs them, then imports the scene), so code a module runs as it loads is covered as well as `setup`; fonts are loaded before frame 0. Every render starts a fresh page and draws frames 0, 1, 2 … in order, so frame N is the same on every run on one machine: two renders of the preview shot, from two checkouts, gave the same frames. The key does not cover the machine, and a render cached earlier under the same key differed slightly (EVALUATION.md, Honest limits). It is not a function of N alone: the generator's draws and any state a scene keeps carry over from frame to frame, so rendering from a later frame (the renderer's `start_frame`) need not give the same picture. The studio always renders a shot from frame 0. A test renders the probe scene twice and compares the telemetry, the random draws included, one drawn as its module loads.
- The renderer ([studio/renderer.mjs](studio/renderer.mjs)) serves the V40 folder to a headless Chromium. For each frame it calls `VS.seek(frame, t)`, captures the viewport as PNG and pipes it into FFmpeg. It writes the returned telemetry as one JSON line per frame. A path that escapes its route is refused.

## Telemetry

Each frame reports what the scene knows exactly:

| Field | Contents | Used by |
|---|---|---|
| `camera` | `pos`, `target`, `fov` | camera checks, screen projection, move flags |
| `bodies.<id>` | `pos`, `yaw`, `speed`, `mass`, `limits.accel`, `grounded`, `wheels[]` (`contact`, `radius`, `angle`), `contacts[]` (`pos`, `planted`), `spheres[]`, named `points`, `flash` | physics checks |
| `events[]` | `id`, `sound`, sub-frame `dt`, `label` | A/V sync, the sound design |
| `handoff` | the connecting shape's `id` and screen `xy` | cut continuity |
| `overlay[]` | added by the runtime for every `data-vs-text` element: text, the box of the text itself (not of its element), opacity, font size, outline. A scene adds text it draws in 3D (a label on a plane) as `world_text`, made with `worldTextBox`, and the runtime merges it in; a label behind the camera reports opacity 0, and the bouncing check counts only the motion of 3D text that a camera move does not explain | typography, the NEVER list |

## The cache and the budget

A shot's cache key ([studio/render.py](studio/render.py)) is a SHA-256 over the scene's path (two scenes that import each other reach the same files) and file, every local module it imports (followed recursively, so editing `library/airfield.js` re-renders every shot that reaches it), the runtime and the stylesheet with what they load (the fonts in V18 included), the renderer, the pinned three.js version, the Playwright version, the version the browser reports when launched as the renderer launches it (and for a `VS_CHROMIUM` browser its binary's resolved path, size and modification time, since Chrome and Playwright's headless shell can share a version), the encoder quality (crf), the shot parameters, size, frame rate and frame count. An import that leaves the V40 folder, or a font path that leaves its route, is refused. Assets loaded another way (`fetch`, a `FontFace` built in code) are not followed, so scenes load them through an import or the stylesheet. Each file is read once, and the browser renders from a snapshot of exactly those bytes, so a file edited during a render cannot be cached under the key of its old text; a file the snapshot lacks is not served. Node runs a copy of the renderer bytes that were hashed, kept outside the snapshot's root (so it is never served), and finds Playwright from the renderer's live location; a renderer edited during a render, or edited and put back, cannot change it. A shot's files are named by the shot id and its whole key, and reused only when the metadata file holds that key; the joined picture of a cut is named by a SHA-256 over every shot's full key in order, so two cuts share it only if they share every shot.

The ledger ([studio/ledger.py](studio/ledger.py)) records every render, cache hit, failure, cut and check, with seconds spent. It is rewritten after each record, so a stopped run resumes from it. Before each render it refuses work that would break the film's `budget`:

- more attempts at one shot than `max_attempts_per_shot` (distinct finished renders plus every failed one);
- more render seconds at a tier than `max_render_seconds`, failed renders included, counting the render about to start at the seconds per frame measured so far; a repeat of the same shot's finished render (a deleted cache file) is not a new attempt but still costs its time, while another shot's render of the same key is;
- a deadline (`deadline_hours`) that has passed, or an estimate, from the seconds per frame measured so far, that would run past it. The estimates bound what starts, not a render already running.

The deadline counts from the earliest time any run that wrote to the ledger opened it, so a run opened later cannot move it. A run holds to the budget it was opened with (the film's, read when the cut starts); the file keeps the budget declared last, which a run opened without one (a check, `ledger`) uses.

Runs may share a work folder. Each ledger write re-reads the file under a lock and adds to it, so a cut and a check, or two cuts, keep each other's entries. Renders that share a ledger take turns from the budget check to the record of what they spent, so two runs cannot both pass the check and then both spend the last of an allowance; a run that waited looks for the other's render before the budget check, so it reuses it even when that render spent the last of the allowance. Two cuts of the same tier take turns, from the render until the check report is written: the second waits for the first, then reuses its shots. A cut reads the film spec once it has the tier, so an edit made while it waited is the one it cuts, and the render, the telemetry and the checks all use that one reading. The master, `cut.json` and the reports are written to a temporary name and then renamed, so nothing reads half a file. A frame that takes longer than `frame_timeout_s` (60 s by default) fails its render instead of hanging the cut. A render that outlives an outer limit (300 s plus 65 s a frame) is stopped with everything it started: node and FFmpeg run in a process group of their own, and Playwright starts Chromium in another, so both groups are stopped before the call returns. A failed render removes its partial files, and an encoder that dies mid-render fails the render at the next frame. A render stopped by Ctrl+C, or by SIGTERM (which the command line turns into an exit), is stopped the same way and recorded as failed with the time it ran, so it counts against the attempts and the allowance. A stop that arrives while the renderer is being started is held until the studio holds the process, and then stops it the same way. A second Ctrl+C or SIGTERM while that happens is held until the renderer has been killed, its failure recorded and its partial files removed, and then delivered: a renderer that ignores SIGTERM is still killed when the grace period ends, and a stop that is pressed twice is still counted. A finished render is recorded before its files are moved into place; the metadata file that marks a cache entry is removed first and moved in last, so files half replaced are never taken for a cache entry, and Ctrl+C and SIGTERM are held until that is done and then delivered: a stop at that moment leaves either a failed render or a recorded and complete one, never a cache entry with no spend recorded or half an entry. A Python process killed outright (SIGKILL) records nothing: that render is not counted, and its renderer runs on in its own process group until it ends.

## The checks

`cut` runs all of these on every tier ([studio/checks.py](studio/checks.py)). Each problem has a time (film and shot), a severity (3 breaks the shot, 2 is noticeable, 1 is minor), a message and a fix.

**Watching the picture** ([studio/perception.py](studio/perception.py)). The video is decoded at 160 px wide. Stutter and stalls are judged on the joined renders, and, when the film has a grade (`finish.grade`), on a view of the master's own graded frames before the final tier's grain: the mux that makes the master splits the graded picture and writes this small grey view from the same frames, so the grade, and any file it reads such as `lut3d`'s, is applied once, and the checks cannot time a different grade from the one the viewer gets. Stalls are also judged on the master itself when it has no grain; stutter is not, because a grade that pumps the brightness changes every frame by more than the motion does, which reads as a low frame rate though nothing is held (the flicker check reports it). A fault in any of these is reported, once: faults that overlap in time, in one view or several, are one fault, reported as the worst of them (the most tiles, then the lowest rate; the longest hold) over all the time they cover, and said to be in the grade or the master only when that view's is worse than the renders'. All of them, because a grade can hide a hold as the grain would (the grain changes every pixel on every frame, and so does `vignette`, which dithers by default), and a grade could hold frames itself (`fps=15,fps=30` keeps the frame count and rate but shows each picture twice; the film spec refuses such a grade, and the checks still look for it in a spec that skipped validation). Pops, flicker and the purple-glow rule are judged on the master the viewer gets, grade and grain included. Both must have the film's frame count at its frame rate, and the master must have one timestamp for each frame with frame k shown within a quarter of a frame of k/fps (telemetry row k describes that moment), or the cut reports the frames lost, added or moved on the way out: a master that starts a second late with every frame evenly spaced is reported. No timestamp check can see frames that were reordered, so the film spec allows a grade made only of filters that keep every frame where it is: one frame out for each frame in, at the same time and size, made from that frame alone (`eq`, `curves`, `colorchannelmixer`, `lut3d`, `vignette`, `unsharp` and the like, listed in `film.GRADE_FILTERS`). `fps`, `setpts`, `reverse`, `select`, `tmix`, `crop`, `hflip`, labels and second chains are refused when the film is loaded. The grade is read the way FFmpeg reads a filter graph (a quote runs to the next quote, with no escapes inside; outside quotes a backslash takes the next character as it is), and every filter name must be a plain word, with no instance id (`@`), quote or backslash, so no filter can hide in what the check reads as another's options. A test runs each accepted grade through FFmpeg and checks that every frame stays in its place. The grain, which the final cut adds as `noise=alls=<grain>`, must be a whole number from 0 to 100, so it cannot carry a filter either.

- **Stutter (cadence):** per tile and per second, frames that hold between moving frames. Motion updated on 24 of 30 frames reads as 24 fps, which is the kind of fault Kundel's agent found in its piano shot.
- **Stalls:** the whole picture holds while telemetry says something visible moved.
- **Pops:** one-frame jumps that are not at a cut or a flashing light.
- **Flicker:** brightness pumping, measured inside each shot: a cut may change the brightness at once.

"Visible" is measured on screen. A 5×5 grid of rays from the camera meets the ground (or a point 1 km out), and those points, plus every body and named point, are projected through the previous and current cameras. A frame moves if any of them shifts half a pixel at 160 px. So a dolly over empty ground counts as motion, and a jet creeping toward a distant lens does not.

**Checking the telemetry** ([studio/physics.py](studio/physics.py)):

| Check | Rule |
|---|---|
| wheel slip | horizontal travel of each contact equals angle × radius, summed over the last 0.5 s, so a slow skid is caught at any frame rate; each wheel is followed by its id, and only while the body is grounded |
| planted contacts | a planted foot stays within 5 mm of where it landed until it lifts (measured from the landing, not frame to frame) |
| grounding | wheels of a grounded body touch the ground (3 cm) |
| dynamics | acceleration within the body's limit (heavy: 3 m/s² by default) |
| intersections | bounding spheres of different bodies never overlap |
| barriers | the story's rule, e.g. the nose stays behind the hold line until clearance |
| camera | above the ground, no one-frame jumps, no two large moves at once, and a hold of at least 0.3 s |
| cut continuity | screen direction kept across a cut; the declared connecting shape lands within 8% of the frame |
| typography | text inside the format's safe area and at least 1.8% of the frame height, HTML and 3D labels alike |
| NEVER list | text that types itself (a caption growing a few characters a frame, three times or more while it stays on screen), fat outlined captions, everything bouncing at once (from telemetry); purple glow (from pixels). The rest go to a person. |

**Hearing the cut.** Every event marked `sound` needs an onset within 45 ms before or 125 ms after its frame (ITU-R BT.1359). The sound is decoded on the film's timeline, where 0 is the first frame's timestamp: FFmpeg keeps the file's timestamps (`-copyts`) and `aresample` places each sample by its own, padding a sound track that starts late with silence and dropping what comes before the picture, such as an AAC encoder's priming samples. The samples are placed at the sound track's own sample rate and only then converted to 48 kHz, because FFmpeg counts the start in samples of the audio going in: counted at 48 kHz, a 44.1 kHz track in a file that starts a second in was heard 90 ms early. A gap in the sound's timestamps is filled with silence, and an overlap trimmed, wherever timestamps and samples disagree by more than half a 5 ms hop; FFmpeg's default threshold, 100 ms, let an 80 ms gap vanish and every sound after it be heard early. Decoded to bare samples, a sound track that starts a second after the picture would be heard from the first frame. An onset must also rise at least 10 dB within 5 ms, so the ripple of a steady bed cannot pass for it. The first 5 ms has nothing before it, so it is measured against the track's median level: a sound at t=0 is heard, and a bed playing from the start is not. Each sound answers one event: sounds within the limits are matched first, pairing as many events as can be in sync and, of those pairings, the one closest in time, so a louder sound later in the window cannot displace the one on time and a near pair cannot leave another event without its sound. Every window is the same length, so a best pairing that keeps events and sounds in time order exists, and a dynamic programme over both lists finds it, in time and memory proportional to the number of events times the number of onsets. The events left over are matched to free sounds within 200 ms the same way and reported early or late, or reported as having no sound, including an event after the sound track ends. Events less than 10 ms apart sound as one and share a sound.

What the checks cannot see: composition, taste, whether the story reads, and anything the scene does not report. Those go to the judges and to a person.

## Sound

A film names a sound module (`productions/holdshort/sound.py`). `design(film, tel, duration)` returns stereo samples built from the telemetry: tyre rumble follows the jet's speed, a thump sounds when the nose wheel crosses each 5 m slab joint, relays click on the frames where checks pass, and the chord resolves at clearance. V38's `videostar.audio` supplies the pieces, and V38's two-pass loudnorm masters to −14 LUFS.

## Blind review

`pack` ([studio/review.py](studio/review.py)) turns candidates into contact sheets named by random tokens and gives each judge its own letter order. It writes the key to `key.json`. `pack.json` publishes the question, each judge's letters, each sheet's SHA-256, and a SHA-256 commitment over all of those and the key (whose random salt keeps the names hidden); the commitment's first 12 characters are the pack id, which every ballot must name. `tally` checks the key, the letters and the sheets present against the commitment, checks that each judge was shown every sheet exactly once, and refuses a ballot for another pack or one that ranks letters the judge was not shown. The commitment proves only that the folder agrees with itself: whoever can rewrite the folder can seal a new key. So the pack id is recorded somewhere else when the pack is made, and `tally --commitment` refuses a pack sealed with anything else. A version 2 pack is not tallied without it unless `--unanchored` asks for a check against the folder alone, which the command line flags on stderr. The stored openings review predates version 2: its commitment covers the key only and its ballots name no pack. `tally` checks such a pack that way, letters included, only when asked (`--legacy`), so a version 2 pack rewritten as version 1 cannot lose its sheet and ballot checks unnoticed. It maps the ballots back, scores Borda and first places, reports ties as ties and gives Kendall's W. For a stylised film the judges are asked "designed or AI-made?", the article's variant of the realism test.

## Reference clips

`reference` ([studio/reference.py](studio/reference.py)) breaks a clip into cuts, per-shot camera movement, holds, palette and sound hits. A one-frame flash, whose picture after matches the one before, is no cut; a white frame into another picture is one cut, where the new picture starts. Pans and tilts come from phase correlation. Push-ins come from a scale search, fitted both ways (frame A to B and B to A) so the fit's own bias cancels. A frame holds only if it neither moves nor changes scale faster than a set speed (4.5% of the width, or 0.6% of scale, a second), so a move reads the same at any frame rate. Sound hits must clear the same 10 dB floor as the A/V check. The card describes how the clip moves, not what it shows.

On the three-shot Holdshort film it recovered both cuts exactly (8.70 s and 10.50 s). Run on the one-shot film, it showed two faults, both since fixed:

- It read the shot as a push-in that "holds still 14.97 s": still frames read a +0.046% zoom each, and zoom did not count as movement.
- It found 60 sound hits, one every 130 ms: the ripple of the engine bed passed for hits.

On the final film it reads a push-in that holds still for 5.87 s, from 3.17 to 9.03 s, and finds 14 sound hits: the five checks, clearance, the brakes and tyre thumps. The aircraft is stopped from 3.4 to 8.6 s. The last moments of braking and the first of the roll are slow enough to read as still.

On the round-2 version of the same film it read a hold of 3.5 s. Two stop-bar lights going out read as small zooms and broke the hold, because the scale fit sees any change in the picture, not only the camera's.

## What is executed, researched or left out

- **Executed:** everything above, on one film, in this container (CPU only).
- **Researched only:** HyperFrames, whose HTML-to-video model is close to this one ([RESEARCH.md](RESEARCH.md)); Blender. Neither is installed here.
- **Left out:** generative video, and the hybrid route (a generated plate under code-drawn elements). The comparison films (FetchProof, 1Town2Hearts) were not made.
