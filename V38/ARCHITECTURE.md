# Architecture, hardware, cost and roadmap

## Decision

**Stop building a renderer.** V37 spent its effort on skinning, dual quaternions and a GLSL shader. That is the layer where off-the-shelf tools are already decades ahead. In the experiment the custom path scored 3.1 and the directed generative path scored 7.4. VideoStar's value is direction: turning a sentence into a plan, enforcing continuity, judging takes and learning from defects. Rendering should be a swappable backend.

## Pipeline (implemented in `videostar/`)

```
prompt ─▶ interpret ─▶ Production (data) ─▶ compile (+ lessons) ─▶ backend jobs
                          ▲                                           │
                          │                                     render (Grok Imagine | Wan/LTX on GPU | Blender)
                       memory ◀── rubric ◀── human/agent review ◀── qc ◀┘
                          │                                           │
                          └──────────── sound (cues) ──▶ finish (conform, grade, mix, loudness) ─▶ master
```

| Responsibility from the brief | Module | Status |
|---|---|---|
| Prompt interpretation | `interpret.py`: format, duration, style, characters, setting, beats with time weights | Implemented (deterministic baseline; an LLM can replace it if it emits a valid `Production`) |
| Research | Agent task; RESEARCH.md | Manual this version |
| Creative direction, story, screenwriting | Agent-written `Production` JSON; STORIES.md | Agent-authored; not automated |
| Character and environment design | `characters`, `environment` and `props` in the plan, rendered as a keyframe | Implemented |
| Storyboarding and shot planning | `Shot`, `Beat` (time-coded), camera, lens, lighting | Implemented, single shot. Multi-shot is supported by the data model and untested. |
| Asset selection | Style registry `styles.json` | Implemented for looks; no 3D asset library |
| Rigging, animation, physics | Delegated to the backend (the video model); described in beats | The 3D track is theoretical |
| Rendering | Backend job specs (`compile.py`) | Grok Imagine executed. Others theoretical. |
| Voice acting | Not yet | Planned: Piper/F5-TTS, then lip sync |
| Music and sound effects | `audio.py` (procedural cues and music) and `mix.py` (licensed field-recording layers, licence gate, two-pass EBU R128 mastering) | Implemented |
| Editing and finishing | `finish.py`: conform to the exact size and fps, grade, grain, mux, EBU R128, comparison grids | Implemented |
| Quality evaluation | `qc.py` (technical), `autoscore.py` (candidate ranking: prop tracking, flapping, colour drift, homography parallax, face detail, seams) and `rubric.py` (evidence-capped scores) | Implemented. The ranker has no gaze or breath signal, so final selection is still visual review. |
| Automatic correction and rerendering | `lessons.jsonl`, applied by `compile` when trigger words match | Implemented. Seven lessons were learned in V38. |
| Learning from previous productions | `memory.py` | Implemented (rule memory, not model training) |

Formats `cinematic` (16:9 1080p), `short` (9:16 1080×1920) and `square` share one code path. A vertical Short about a GitHub project is a different `Production` file, not new code. A test checks that no story words are hardcoded in the engine.

## Hardware and cost

| Path | Measured or claimed | Time for an 8 s 1080p shot | Money |
|---|---|---|---|
| V37 custom rasterizer, this box | **Measured**: 240 frames in about 1.5 min | about 1.5 min | 0, but the quality ceiling is low |
| Blender Cycles CPU, this box | **Measured** on a toy scene: 265 s/frame | about 14 h for 192 frames; a real human and garden would be several times longer | 0 |
| Blender EEVEE Next, software GL, this box | **Measured** on a toy scene: 87.5 s/frame | about 4.7 h | 0 |
| Open video models on this box | Not attempted. No GPU. The Wan text encoder alone is larger than practical CPU RAM use here | Impractical | 0 |
| Grok Imagine (built-in) | **Measured**: about 1–3 min per 8 s clip | minutes | No outside spend. Counts against the Grok Bot plan's usage; quota not checked |
| Rented GPU for Wan 2.2 / LTX (theoretical) | 24 GB-class GPU for Wan 2.2 TI2V-5B at 720p; 80 GB for 14B | minutes per clip | Pay per hour. **Not priced or purchased.** Get approval and current quotes first |

Session usage: 11 Grok Imagine videos and 6 images. No paid outside APIs were used.

## Roadmap

1. **Now (V38):** directed generative shots, local QC, procedural sound, evidence-capped review, rule memory.
2. **Contact and continuity:** reference-to-video with a fixed character sheet for multi-shot identity. Composite a CG insect or prop where contact must be exact. Add automated hand and face checks with a landmark detector.
3. **Dialogue:** TTS, then audio-driven face (LivePortrait or Hallo-class) on generated plates, then a lip-sync score.
4. **Multi-shot films:** a story stage writes several `Shot`s. OTIO edit export. Shot-to-shot colour matching.
5. **Rented GPU tier (needs approval):** Wan 2.2 / LTX in ComfyUI for open, reproducible renders. MMAudio for Foley synchronized to the picture.
6. **Deterministic 3D tier for product and UI shots:** Blender with MPFB or VRM, Rigify and retargeted motion capture, rendered on a GPU. Use it where exact geometry, text or brand assets matter, which video models cannot guarantee.
7. **One sentence to film:** an LLM director writes the `Production` JSON. The loop renders, checks, scores, applies lessons and rerenders until the rubric target is met or the budget runs out.

## Executed vs researched vs theoretical

| Executed in V38 | Researched only | Theoretical |
|---|---|---|
| Read PRs #24–#27 and the V37 code; re-rendered V37 from main | Wan, HunyuanVideo, LTX-Video, CogVideoX READMEs (hardware, licences) | GPU-tier renders and their timings |
| 1 text-to-video benchmark, 3 treatments, 6 photoreal iterations with Grok Imagine | LivePortrait, Audio2Face-3D, Hallo3, AnimateAnyone family | Dialogue and lip sync |
| Frame-by-frame inspection, timestamped defects, rubric scores | MPFB, MB-Lab, VRM, Rigify, Rokoko, SMPL-X/MANO/FLAME licences | Blender MPFB character film |
| Procedural sound design, loudness and spectrogram checks | Motion capture datasets, motion matching, MDM/MoMask | LLM director stage |
| Blender 4.2.5 Cycles and EEVEE CPU timing benchmark | MMAudio, AudioCraft, Piper, F5-TTS, Freesound | Multi-shot editing |
| `videostar` package with 23 passing tests; comparison videos | | |
| v6 round: 20 candidates and 2 splice segments, auto-ranked; CC0 mix; masters at -14.2 and -16.1 LUFS | Neural CPU upscalers (not run) | Breath and gaze detectors for the auto-ranker |
