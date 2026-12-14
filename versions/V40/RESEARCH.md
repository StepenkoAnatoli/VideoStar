# V40 research

## Sources

**The article.** A full guide to directing video with a coding model, by @cryptowluha, December 2026 (x.com/cryptowluha/status/2132157242031931727). x.com refused automated reading (HTTP 402) and its mirror rate-limited the request, so V40 works from the copy the owner uploaded. The article retells how Dominik Kundel (OpenAI) directed a launch film with a coding model, and adds examples from Sharif Shameem, Thomas Ricouard, Matthew Berman and Tibo. Its central claim: the model "doesn't generate video. It writes code (Python for 2D, Blender for 3D), renders it, and can watch the result."

**Kundel's own post** (x.com/dkundel/status/2131522632688291959) was not read directly. Everything attributed to it here comes through the article.

**HyperFrames** (hyperframes.heygen.com, github.com/heygen-com/hyperframes). It is HeyGen's open-source framework, under Apache 2.0, for videos written as HTML that it previews and renders to MP4 through a headless browser. Version 0.10.44 was on npm when checked in December 2026. It needs Node.js 22.19 or newer and FFmpeg, and starts with `npx hyperframes init`. Its model (a page per frame, rendered by Chromium) is the same as V40's renderer, so a HyperFrames composition could become a V40 shot. V40 did not install or test it (this container's Node 22.23 would meet its requirement); trying it is the next step for 2D motion graphics.

GPT wrote that "Kundel specifically describes using a library of its motion components", meaning HyperFrames'. The article does not say that. It says Kundel "keeps a small library of animation pieces", made by giving the model old videos and asking it to take them apart. It names no framework. V40 treats HyperFrames as an option, not as part of the method.

## The article's rules, and where V40 implements them

| Rule (article) | V40 |
|---|---|
| "Give me 10 concepts … first frame, the twist, the last frame. Don't build anything yet." | `concepts.json` and `python -m studio concepts`: at least ten, each with the three lines, a shortlist of three with reasons, a reason for each rejection |
| Test before choosing | `openings`: each shortlisted opening is rendered and machine-checked before the judges see it |
| A rough cut of the whole film, "sound from the first version" | `cut` at preview tier builds the whole film with designed sound on the first run |
| "Connect the scenes: one shape or movement at the end of each scene should start the next" | `handoff` telemetry and the `connection` check at every cut |
| "Show it, don't describe it" | `reference`: cuts, camera moves, holds, palette and sound hits from a clip ("use how it moves, don't copy what it shows") |
| Notes by scene, a deadline, subagents for separate scenes | the check report gives scene and time for each problem; the film's `budget` holds the deadline and render allowances |
| "Watch the finished video, not single frames … sliding feet, stutter, jumps, anything that pops or passes through something else" | `perception` (stutter, stalls, pops, flicker) and `physics` (planted contacts, wheel slip, grounding, intersections) |
| "Fix the three worst, and show me before and after" | `checks.md` names the three worst; EVALUATION.md lists each round |
| Movement: weight, planted feet, "one camera move at a time, then hold still" | minimum-jerk motion in `library/motion.js`; the dynamics, contact and camera checks |
| NEVER: purple glow, glass cards, floating particles, spinning logos, fat outlined captions, text that types itself, everything bouncing at once | the film's `never` list; four items checked automatically, three left to a person |
| Subagent judges, "designed or AI-made?" for a stylised film | `pack` and `tally` (blind, sealed, per-judge order); the openings and the film were judged that way |
| "Check the film in low quality first" | preview (¼), draft (½) and final tiers, with a content-addressed shot cache |
| Budget for tokens | render time and attempts are budgeted and recorded. Agent tokens are not: the studio cannot see them |

## GPT's V41 plan, item by item

| Item | Status in V40 |
|---|---|
| Ten concepts, shortlist three, test their openings | done for Holdshort |
| Code-first production: editable scenes, materials, shaders, animation | done in Three.js. Blender is not used |
| Reference learning from professional films | the tool exists and was tested on V40's own films, where it found faults in itself (now fixed, see EVALUATION.md). No outside film was analysed |
| Full rough cuts with sound before expensive rendering | done |
| Motion intelligence: sliding feet, collisions, stutter, continuity | done, from telemetry and from the picture |
| Blind artistic evaluation | done: the openings (three judges) and three rounds of the finished film (one judge each), from contact sheets |
| Scene-level revisions | done: the cache re-renders only shots whose code changed. The final film is a single shot, so each revision of it re-rendered the whole film |
| Budget-aware execution: checkpoints, retry limits, render time, model usage | checkpoints, attempt limits, render time and deadline: done. Model usage: not tracked |
| Test films: Holdshort, FetchProof, 1Town2Hearts, each against the previous pipeline and a hybrid | Holdshort only, code-first only |
| Technologies: HyperFrames, Blender MCP, Rea Video, OpenMontage, Video Shotcraft, Remotion Skills, OpenMotion, Three.js | Three.js used; HyperFrames researched. The rest were not researched in V40 |
