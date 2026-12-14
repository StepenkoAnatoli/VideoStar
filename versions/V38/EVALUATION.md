# Evaluation

Every take was decoded frame by frame with FFmpeg. I viewed contact sheets at 3 fps for the whole shot, 4 fps crops of the hand and butterfly from 2.5 to 7.5 s, and full-resolution crops at chosen frames. Scores use the brief's weights. `videostar.rubric` enforces a cap: a noticeable defect limits its category to 8 and a defect that breaks the shot limits it to 6. A test checks the recorded scores against these rules.

| Take | Anat 15% | Anim 15% | Face 15% | Real 10% | Phys 10% | Cine 10% | Light 10% | Emo 5% | Temp 5% | Sound 5% | Weighted |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V37 custom rasterizer (re-rendered from main) | 3 | 3 | 2 | 2 | 4 | 3 | 3 | 2 | 7 | 5 | **3.10** |
| Grok Imagine text-to-video benchmark (native audio) | 6 | 5 | 6 | 8 | 5 | 6 | 8 | 6 | 5 | 3 | **5.95** |
| T1 photoreal v1 (keyframe + image-to-video) | 7 | 6 | 6 | 8 | 3 | 6 | 8 | 5 | 7 | 6 | **6.25** |
| T2 premium stylized 3D v1 | 7 | 7 | 7.5 | 7 | 4 | 7 | 8 | 7 | 7 | 6 | **6.83** |
| T3 high-end anime v1 | 7 | 6 | 7 | 7 | 6 | 7 | 7.5 | 7 | 7 | 6 | **6.75** |
| Iteration 2: contact prompt | 7 | 6.5 | 5 | 8 | 6 | 5 | 8 | 5 | 7 | 6 | **6.38** |
| Iteration 3a: keyframe-pinned (720p, upscaled) | 7 | 6 | 6 | 6.5 | 4 | 6 | 8 | 6 | 6 | 6 | **6.20** |
| Iteration 3b: explicit camera push | 7.5 | 6.5 | 7.5 | 8 | 6.5 | 7.5 | 8.5 | 7 | 5 | 6 | **7.17** |
| Iteration 4a: species lock, reaction order | 7 | 7 | 6.5 | 8 | 7 | 7.5 | 8.5 | 6.5 | 7.5 | 6 | **7.18** |
| Iteration 4b: same prompt, second sample | 7 | 6.5 | 6.5 | 8 | 6 | 7.5 | 8.5 | 6.5 | 6.5 | 6 | **6.95** |
| **Iteration 5 FINAL: hand pose, flight path** | 7.5 | 7 | 7.5 | 8 | 6.5 | 8 | 8.5 | 7 | 7.5 | 6 | **7.43** |

All V38 takes were finished the same way: 1920 × 1080, 24 fps, 8.000 s, H.264 with AAC at 48 kHz, about -15 LUFS. Each uses the designed sound described below. The benchmark row scores its native audio.

## Defects with timestamps, causes and fixes

| Take | Time | Defect | Cause | Fix in next iteration |
|---|---|---|---|---|
| V37 | whole shot | Helmet hair, one-tone plastic skin, curtain backdrop instead of a garden | Custom rasterizer without GI, subsurface scattering or hair strands; no environment assets | Replace the renderer (see ARCHITECTURE) |
| V37 | 6.5–8.0 s | Mouth smears into a sideways pout during the "smile" | A few blend controls pushed beyond their range on a sparse face rig | Not fixable cheaply; replaced |
| V37 | 3.5–6.8 s | Faceted mitten fingers; index bends at the wrong knuckle | Subdivided low-poly hand with automatic weights | Replaced |
| Benchmark | 0.9–1.8 s | Unmotivated 180° head whip away from camera and back | Text-only prompt with no beat timing; the model filled "turns naturally" with a full turn | Beat-timed prompt with the order eyes → head → shoulders |
| Benchmark | 1.1 s | Hair clip appears from nowhere | No identity anchor | Fixed first frame (image-to-video) |
| Benchmark | 6.0–6.7 s | Butterfly ghosts across her face | Flight path not specified | Path specified as up and away from the face |
| T1 v1 | 4.0–5.5 s | Butterfly never lands and hovers beside the fingertip | "Steps onto" was underspecified, so the model defaulted to flight | v2: "WALKS, legs on skin, never hovers" |
| T1 v1 | 0–6 s | Face too small; requested dolly-in ignored | Camera instruction too soft | v3b: "camera MUST move", with target framing and a deadline |
| v2 | 0–8 s | Contact held 3.25–6.5 s, but the camera stayed wide and the acting cannot be read | Same as above | v3b |
| v3a | 4.0–5.0 s | Hovering despite a contact keyframe pinned at 3.6 s; morph into the keyframes; limited to 720p | Keyframe interpolation does not add physics; keyframe mode does not support 1080p | Approach rejected |
| v3b | 5.5–6.5 s | Yellow brimstone turns into an orange monarch-like butterfly | The model's prior for "butterfly in close-up" | v4: name the species and colour and lock them for the whole shot |
| v3b | 1.0 s | Hand rises before the head turn finishes | Overlapping beat descriptions | v4: "hands stay down until 2 s" |
| v4a | 6.3–6.7 s | Butterfly crosses her face at the emotional peak | Departure direction not specified | v5: "flies up and away to the upper right, away from her face" |
| v4a | 6.5 s | Fingers curl into a loose fist around the perch | Hand pose not specified | v5: "index straight, other fingers loosely curled" |
| v4b | 4.0 s | Butterfly becomes greenish-yellow | Sampling variance | Kept v4a as the reference |
| **v5 final** | 3.4–4.4 s | Butterfly flutters to the fingertip instead of walking; contact with legs on skin lasts 4.4–6.2 s | The model prefers flight. This is plausible for a real butterfly but not what the brief asked for | Open: needs a reference-to-video pass or a composited CG insect |
| v5 final | whole shot | Skin slightly beauty-retouched; pores visible only in close-up | The model's photo prior | Open: try a "documentary, unretouched" look or a grain/texture pass |
| v5 final | 2–5 s | Dolly-in partly reads as a zoom with little parallax | The model renders a 2D-consistent push | Open |
| v5 final | 2.0 s | Breath not clearly visible | Subtle action below the model's motion resolution | Open |

Choice of candidate: T2 stylized 3D scored highest of the three first treatments (6.83 against 6.25 for photoreal). I still iterated on photoreal. Its only shot-breaking defect was the missing contact, which looked fixable with direction, and its ceiling for realism and lighting was the highest. The iterations raised it from 6.25 to 7.43, past T2 v1.

## Sound

Native audio from image-to-video takes measured about **-55 LUFS**, which is close to silence. The text-to-video benchmark measured -38 LUFS. All finished takes therefore use the original procedural mix from `videostar/audio.py`. Nothing is sampled and no licence applies. The mix has:

- a breeze bed made from band-limited pink noise, with leaf rustle and stereo decorrelation
- synthetic birdsong chirps panned across the field
- an inhale at 2.0 s
- a 14 Hz wing flutter at take-off that pans from centre to right
- an adaptive pad (D → G → Bm) that swells at 4.4 s on the delight beat
- a rising celesta-like motif timed to the take-off

The spectrogram was inspected. The first pass had brick-wall band edges and onset clicks in the motif. Both were fixed with raised-cosine band skirts and a 6 ms attack. **Limits:** the birds are synthetic and sparse, and there is no recorded Foley or dialogue. Sound scores 6.

## Side by side

- `compare/sbs-V37-vs-V38-final.mp4`: V37 beside the V38 final.
- `compare/sbs-V37-original-revised-final.mp4`: V37, the original v1, revised v3b and final v5.
- `compare/grid-all-treatments.mp4`: V37, the benchmark, the three treatments and the final.

## Honest verdict

- The programmable V37 path is far below the generative path on every visible category except temporal determinism. The gap is 3.1 against 7.4. No amount of tuning closes it on this machine (see the render timings in ARCHITECTURE).
- Grok Imagine without direction (5.95) shows the typical failures: unmotivated movement, props that appear from nowhere and occluded faces. Most of the gain came from a fixed first frame, beat timing and rules learned from defects, not from the model alone.
- What still stops this being film-grade: contact physics that only look right part of the time, faintly retouched skin, a push that reads as a zoom, synthetic ambience, and a single 8-second shot with no story. Professional live action or feature animation would score 9 or higher in most categories. This take does not.


# Improvement round (v6)

I started from v5 (7.43) and aimed for about 8 using free tools only. The score caps were unchanged. I ran three generation rounds plus one splice experiment: 20 new 8-second candidates and 2 landing segments. The videostar auto-scorer (`videostar/autoscore.py`) ranked every candidate. I then inspected the top-ranked ones frame by frame, using contact sheets and crops that follow the butterfly at 8 to 12 fps. Per-candidate signals are in [evaluations/autoscore-v6-rounds.json](evaluations/autoscore-v6-rounds.json).

| Take | Anat | Anim | Face | Real | Phys | Cine | Light | Emo | Temp | Sound | Weighted |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v5 (previous final) | 7.5 | 7 | 7.5 | 8 | 6.5 | 8 | 8.5 | 7 | 7.5 | 6 | **7.43** |
| 11 · round 1 best (C2) | 7.5 | 7 | 7.5 | 8 | 7.5 | 7.5 | 8.5 | 7 | 7.5 | 7.5 | **7.55** |
| 12 · round 2 A1 (unretouched keyframe) | 7.5 | 7 | 6 | 8 | 8 | 8 | 8.5 | 6.5 | 7.5 | 7.5 | **7.40** |
| 13 · round 3 C1 (Steadicam arc) | 7.5 | 7 | 7 | 8 | 6.5 | 7.5 | 8.5 | 7 | 7.5 | 7.5 | **7.38** |
| 14 · splice experiment | 7.5 | 6 | 7.5 | 7 | 5 | 7 | 8.5 | 7 | 6 | 7.5 | **6.92** |
| **15 · FINAL v6** | 7.5 | 7.5 | 7.5 | 8 | 8 | 7.5 | 8.5 | 7.5 | 8 | 7.5 | **7.73** |

v6 does not reach 8. The gain over v5 comes from contact (6.5 → 8), animation (7 → 7.5), consistency (7.5 → 8), emotion (7 → 7.5) and sound (6 → 7.5). Cinematography fell from 8 to 7.5 because v6 moves the camera less than v5.

## What worked and what did not

| Attempt | Result |
|---|---|
| Landing as a separate first/last-frame segment spliced into v5 (2.5–5.5 s) | **Failed.** Both samples ignored "walk". The butterfly still hovered with open wings from 2.75 to 4.25 s. Last-frame mode is also limited to 720p, which left a resolution seam at frame 60 (2.5 s); the seam detector flagged it. |
| Full 1080p regeneration with the walk described as "wings stay folded, WALKS step by step" | **Worked** in 5 of the 8 inspected takes. In v6 the butterfly walks from the petal onto her fingers at 3.33–3.71 s with wings folded and stays perched until 6.33 s. |
| Unretouched keyframe (35 mm, pores, peach fuzz) | Mixed. The keyframe shows more texture, but in 2 of 2 inspected takes from it she looks into the lens during the carry. I rejected it for v6. |
| "Real dolly, parallax, not a zoom" | Only partly. A-keyframe takes showed real parallax (foreground flowers passing). The take with the best gaze (v6) pushes mostly forward. |
| Visible breath at about 2 s | **Not achieved** in any inspected take. The head turn and camera move mask it, so the breath is only audible. |
| Auto-ranking | Useful but not enough. Its first choice (round 2 A1, rank 7.87) has the gaze-into-lens defect, because the scorer has no gaze signal. v6 ranked 6th of 20 and won on visual review. Its face-detail proxy (1.63) is also below v5's (2.16), so skin texture did not measurably improve. |

## v6 remaining defects

| Time | Defect | Severity |
|---|---|---|
| 1.5–2.6 s | Breath not visible in the shoulders or chest; only the sound sells it | noticeable |
| 3.33–6.33 s | Contact is clear, but the butterfly lands across the index and middle fingers, not the index tip | noticeable |
| whole shot | Mostly a forward push with modest parallax (homography error 1.4 px against 2.0 px for v5) | noticeable |
| whole shot | Skin is still slightly smooth. CAS sharpening and grain add crispness, not real pores | noticeable |
| 7.0–7.5 s | Her eyes track slightly behind the butterfly after take-off | noticeable |
| 0–8 s | Small dark spots on the butterfly's wings (consistent from frame 0, so not drift) | minor |

## Audio (v6)

The mix uses real recordings with verifiable licences, recorded in [audio-licenses.json](audio-licenses.json):

- [Birds singing in garden](https://commons.wikimedia.org/wiki/File:Birds_singing_in_garden.ogg), by ezwa. Public domain, Wikimedia Commons.
- [Gentle breeze with a Blackcap and a Chaffinch singing](https://commons.wikimedia.org/wiki/File:Gentle_breeze_and_birds_singing.ogg), by ezwa. Public domain.
- Freesound, each CC0 1.0 (confirmed on each sound page):
  - [Soft Wind in the Trees – Leaves rustle](https://freesound.org/people/Borgory/sounds/751473/), by Borgory
  - [large leaves rustle in the wind](https://freesound.org/people/Garuda1982/sounds/575645/), by Garuda1982
  - [Clothes Rustling 1](https://freesound.org/people/WasabiWielder/sounds/334219/), by WasabiWielder (hand Foley at 2.5 s and 4.6 s)
  - [Butterfly Wings Fluttering 1](https://freesound.org/people/FunWithSound/sounds/402781/), by FunWithSound (wingbeats at take-off)

The wingbeat Foley starts 0.1 s before the measured take-off (6.38 s, found by tracking the butterfly) and pans from centre to right. The inhale at 1.45 s and the music pad are still procedural.

Masters were normalized with two-pass EBU R128. Measured after AAC encoding:
- `15-FINAL-photoreal-v6.mp4`: **-14.2 LUFS**, -0.9 dBFS peak (social).
- `15-FINAL-photoreal-v6-youtube.mp4`: **-16.1 LUFS** (YouTube).

The original WAVs need a Freesound login, so the 128 kbps HQ previews were used. That limits fidelity above about 16 kHz.

## Finishing

- Grade: slight contrast, warm highlights and cooler shadows.
- FFmpeg `cas` (contrast-adaptive sharpening, strength 0.35).
- Temporal grain at strength 5.
- Lanczos conform from 1920×1088 to 1920×1080 at 24 fps.

No neural upscaler was used. Real-ESRGAN-class models have no practical CPU path on this machine, and the source is already 1080p.
