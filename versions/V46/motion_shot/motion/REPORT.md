# Real body motion for VideoStar at zero extra cost: what was tested and what we ended on

23 December 2026. Machine: 2 processor cores with AMX, 8 GB memory, no graphics card.
Everything here ran on this machine with open weights. Nothing was paid for, no account was used.

Marks used below: **measured** = I ran it and timed it here; **computed** = arithmetic from measured numbers, not run;
**guess** = my judgement; **coordinator** = reported to me by the coordinating session, not seen by me.

## 1. The answer

The route that works is: recorded human motion on a 3D figure with a 3D coat, the street painted once and projected onto
the 3D boxes, key drawings painted by FLUX over the 3D figure, and an open video model (Wan 2.1 VACE 1.3B, 3-step
weights) drawing the frames between the keys under depth control on this processor, then layer composition in our engine.
The viewer sees a character who really walks, turns and is circled by the camera, with a coat that follows through,
in inked manhwa style on the keys and a softer version of it between them.
A 30-second film is about 8 hours of machine time if every shot works first time, realistically 12 to 14 hours with
retries (computed from the measured parts; section 4).
It does not get near Solo Leveling. On my scale (0 = stills slideshow, 3 = our last film, 10 = the Solo Leveling TV
anime) I put the route at 5 to 6 once the layers are split (guess); the nearest honest description is "limited TV anime
with real body motion, soft between key drawings".

## 2. What was run and seen

All clips are in `/home/claude/x/motion/out`. I looked at every contact sheet listed.

| Test | Input | Result, judged from the frames | Time (measured) | Peak memory |
|---|---|---|---|---|
| t1 `t1_king_flf_320.mp4`, sheets `t1_big.jpg`, `t1_legs.jpg` | King: our drawing `s05_a1` as first frame, `s05_b` as last, 33 frames 320x576 | Real in-between drawings: knee bends, foot leaves the ground, arm swings, cape edge follows; two legs and two arms throughout; horns, sword, armour cracks, street unchanged. Weak: one slow step, torso moves only 3 px sideways and 2 px down, first second nearly still, lifted shin goes soft | 509 s (conditions 132, steps 86/81/83, decoding 126) | about 4 GB |
| t2 `t2_doha_depth_320.mp4`, `t2_big.jpg` | Doha: depth frames of a mocap walk and turn + character sheet as reference, 65 frames | Stride, arm swing, 90-degree turn and camera orbit are anatomically right for all 65 frames; coat, hair, turtleneck hold. Weak: looks like a game render, face soft, scar lost, plain street | 1254 s (clean step 208 s) | 5.0 GB |
| t3 `t3_king_i2v_320.mp4`, `t3_big.jpg` | King: first drawing only, the walk asked for in words, 49 frames | **Failed.** Stands still 2.5 s, then the right arm turns into a black mesh | 1113 s (steps 146/150 s clean) | not logged |
| t4 `t4_king_strike_320.mp4`, `t4_big.jpg` | King sword strike: `s07_mid` first, `s07_down` last, 17 frames | **Half.** The hold and the impact (light spreading, stones flying over 7 frames) are usable; the pose change is 2 frames of melt | 541 s (processor shared) | 5.2 GB |
| t5 `t5_doha_combo_320.mp4`, `t5_big.jpg` | Doha: depth + three painted keys as known frames + reference, 65 frames | Inked street and night mood, walk/turn/orbit hold, coat flares in the turn by itself. Weak: face right only on the keys, blank or a different man between them; figure half 3D between keys; buildings change shape | 1499 s (processor shared; clean step 213 s) | 5.0 GB |
| t6 `t6_king_refine_480.mp4`, `t6_big.jpg`, `t6_compare_f26.jpg` | t1's result enlarged, last step redone at 480x832 | Real added drawing against plain upscaling: rivets, plate edges, more cracks, firmer outlines; motion unchanged | 804 s (conditions 314, step 239, decoding 250) | 6.0 GB |
| f1 `f1_old.mp4` | Doha alone on green, five painted keys, 65 frames | **coordinator:** man, coat and collar stay the same through walk and turn; faults: a topknot from a dirty cut-out in the reference picture, blank eyes between keys. I have not looked at this clip | not timed by me | - |

Other measurements:

- The same two King drawings joined by classical optical-flow in-betweening (OpenCV, a stand-in for RIFE, not RIFE
  itself): ghost double arm and see-through leg in the middle frames. `routeC_flow_vs_vace.jpg`, top row against t1.
- Known frames are redrawn by the model, not copied: first frame 24 dB, last frame 20 dB against our drawing. Paste the
  original drawings back on those frames in the edit.
- Video decoder in bfloat16 with channels-last weights: 3.5 to 5 times faster than float32, 0.11/255 picture difference.
- Real-ESRGAN small anime video model (`realesr-animevideov3`): 0.3 s a frame, looks the same as the 6B model at 41 s a
  frame (`up_fast_vs_6B.jpg`). It cleans edges and adds no drawing.
- Text encoder read block by block: 91 s for ten prompts from a local file; it can also be read straight from the
  network with nothing stored (result identical, difference 0.0), but the host cut one attempt off.

## 3. The route we ended on

1. **Motion**: CMU motion-capture clip on a 3D human with a 3D coat, real moving camera (coordinator's
   `/home/claude/x/mocap/guide.py`). Gives colour and depth frames. This is what guarantees weight, limb count and turning.
2. **Street**: painted once by FLUX and projected onto the known 3D boxes (coordinator's `/home/claude/x/street/street.py`),
   so it cannot change shape during a camera move.
3. **Key drawings**: FLUX repaints the 3D figure, alone on flat green, at about one key per second, with the guide frame
   as its only reference.
4. **In-betweens**: Wan 2.1 VACE 1.3B on this processor. Control clip = depth of the figure; the painted keys replace
   their frames and are marked "keep"; all other frames are marked "repaint"; the character sheet goes in as reference.
5. **Detail**: two steps at 320x576, last step at 480x864 in halves that share a key; then the small Real-ESRGAN model.
6. **Composition** in the existing engine: figure over street with the same camera, effects, light, lettering.

Where the two outside ideas fit: Grok's 7-second sword scene (12 to 14 drawings: wind-up, smear, impact, recoil) is the
shot plan for fast action, which the video model cannot do (t4): strike and impact are drawn keys with holds and a cut,
the model does the wind-up and the settle. koukaniFX (procedural anime effects in WebGL2, transparent PNG export; LICENSE
file is Apache 2.0, read by me) fills the effects layer of step 6; whether it can be driven headless from our engine is
untested.

## 4. Times and memory

Measured step times of the network (3 steps a clip, clean runs):

| Size | Tokens | One step |
|---|---|---|
| 320x576, 33 frames | 6,480 | 81 to 86 s |
| 320x576, 49 frames | 9,360 | 146 to 150 s |
| 320x576, 65 frames + reference | 12,960 | 208 to 213 s |
| 480x832, 33 frames | 14,040 | 239 s |

Fit (computed from the table): step ≈ 0.0096 s x tokens + 5.0e-7 s x tokens². It predicted the 480x832 run at 234 s.
The first rough arithmetic ("parameters x tokens") left out attention, which is about half the time at these sizes.

| Case | Time | Memory | Mark |
|---|---|---|---|
| 2 s clip, 320x576 | 8.5 min | about 4 GB | measured |
| 4 s clip, 320x576, depth + reference | 21 min | 5.0 GB | measured |
| 2 s clip at 480x832 by "two steps small, last step big" | about 17 min | 6.0 GB | computed from measured parts |
| 480x832, 49 frames in one piece | 31 to 36 min | about 6.3 GB | computed |
| 480x832, 65 frames in one piece | does not fit: about 7.4 GB | - | computed (2.8 GB + 0.165 GB per 1000 tokens) |
| One FLUX key drawing | 229 to 349 s | - | measured by the coordinator's logs |
| 30 s film: 20 s of generated motion in 2 s shots at 480p, 2 to 3 keys a shot, 10 s of held drawings | about 8 h, 12 to 14 h with retries | under 6.5 GB | computed |

Disk used by this work: 4.8 GB in `/home/claude/x/motion` (2.2 GB network weights as int8, 0.5 GB decoder, 2.1 GB word table).

## 5. Every route, tested or ruled out

Quality is my guess on the scale of section 1.

| Route | What the viewer would see | Time per film second here | Licence | Why kept or dropped | Quality |
|---|---|---|---|---|---|
| Wan 2.1 VACE 1.3B + FastWan 3-step, depth + painted keys (**chosen**) | Real walk, turn, orbit; ink on keys, softer between | 4 to 5 min at 320x576, about 9 min at 480p (measured parts) | Apache 2.0 | Only small model with depth control, known frames and a reference in one network; runs in 4 to 6 GB | 5 to 6 |
| Same model, first drawing + words only | Still figure, then a broken arm | 6 min (measured) | Apache 2.0 | Dropped: t3 | 2 |
| Same model, first + last drawing only | One real step between two close drawings; melt between two different ones | 4 min (measured) | Apache 2.0 | Kept for slow moves between close keys (t1); not for strikes (t4) | 4 |
| Wan 2.2 TI2V-5B + FastWan 3-step | Sharper 480p to 720p; first frame only | about 4 to 5 min at 480p; 11 min at 720p (computed, decoder time unknown) | Apache 2.0 | Not run: 10 GB source does not fit the disk without streamed conversion; no depth control except in the separate Fun-5B-Control weights, for which I know no few-step version | 6 |
| LTX-Video 2B distilled 0.9.8 | Fast, mushy on anime (guess, untested) | about 2 min (computed, 70 s a step) | LTXV open weights: free under 10 M dollars revenue | Not run: no depth control for the 2B that I could confirm | 4 |
| 14B anime models (AniSora V3.2, AnimeGen-I2V of June 2026) | Best open anime motion | about 50 min (computed, weights streamed from disk) | Apache 2.0 | Ruled out: 14 GB of weights against 8 GB memory and 4 GB free disk | 7 to 8 |
| HunyuanVideo 1.5 (8.3B) | - | - | Tencent community licence with territory limits | Ruled out: too big for memory, licence | - |
| MiniMax H3, LTX-2.5, SANA-Video 2.5 and other 2026 models | - | - | mixed | Ruled out: 14B to 22B | - |
| ToonCrafter | 16 frames at 512x320 between two drawings | not computed; 100 network calls a clip, no few-step version | research release, no licence on the weights card | Ruled out: size fixed, 10.5 GB pickle, licence unclear | 4 |
| Flow in-betweening (RIFE class) between key drawings | Ghost limbs on large moves | about 1 s (measured with OpenCV flow) | MIT (RIFE) | Dropped as the motion source; fine later to raise 16 to 24 frames a second | 2 to 3 |
| 3D toon render as the final picture | Game-like 3D | not measured by me | Blender GPL | Kept only as the hidden guide | 4 |
| Free GPU quotas | Would allow the 14B anime models | - | Kaggle: about 30 GPU hours a week on two T4, phone verification; Hugging Face ZeroGPU: 5 minutes a day on a free account; Colab: nothing guaranteed | Not used: needs the owner's account, is outside VideoStar, can change any day | 7 to 8 |

## 6. Weights and data used, with licences

| File | Comes from | Licence |
|---|---|---|
| VACE 1.3B layers (`Wan2_1-VACE_module_1_3B_bf16.safetensors`) | Wan-AI/Wan2.1-VACE-1.3B | Apache 2.0 |
| 3-step base (`Wan2_1-T2V_FastWan_1_3B_bf16.safetensors`) | FastVideo/FastWan2.1-T2V-1.3B | Apache 2.0 |
| Video decoder | Wan-AI/Wan2.1-VACE-1.3B-diffusers | Apache 2.0 |
| Text encoder umT5-XXL (8-bit float copy) | google/umt5-xxl | Apache 2.0 |
| Motion clips | CMU motion capture, BVH conversion | CMU: free for research and commercial projects; no added restriction by the converter |

Caveat: the first, second and fourth files were downloaded as repackaged copies from `Kijai/WanVideo_comfy`, a repository
with no licence tag of its own. For a clean chain, fetch the same weights from the original repositories.
Not used: the Self-Forcing and CausVid few-step weights. CausVid is CC BY-NC 4.0; Self-Forcing is tagged Apache 2.0 on its
own card and CC BY-NC-SA 4.0 on a VACE merge of it, which is a contradiction I did not resolve.

## 7. What does not work

- **No guide**: words alone do not make this model walk (t3: stillness, then a broken arm).
- **First and last drawing too different**: different camera or body size gives a melt, not a move (t4).
- **Street painted per key**: three paintings are three streets; the buildings morph between them (t5).
- **Two reference pictures in the painter**: with the character sheet as second reference FLUX ignored the guide's pose,
  size and place; with the guide alone it keeps them (coordinator's finding; I saw both results).
- **Small faces**: a head of 20 to 30 pixels is right only on the keys (t2, t5).
- **Low-noise polish with the 3-step weights**: they know only three high noise levels; only "redo the last step bigger" fits.
- **65 frames at 480p in one piece**: memory.
- **Wrapping `klein.py` in `flock`**: it takes the same lock itself and waits forever.
- **Depth clipped to white on the body**: the model then gets an outline only.

## 8. Three next improvements, largest gain first

1. **Head close-up pass and closer framing.** The face is the visible fault. Generate the head as its own window (or frame
   shots closer) so it has 150 pixels or more, with painted keys, and composite it back. Clean the reference cut-out first
   (the topknot).
2. **A key every 8 frames where the face shows, and paste the painted keys back over their frames.** Each key costs one
   FLUX picture (4 to 6 min) and removes the "different man between keys" drift over half a second.
3. **Cut the attention cost.** FastWan was trained with sparse attention; I run it dense and dropped those weights.
   Implementing it, or moving to Wan 2.2 5B through streamed int8 conversion (computed about twice as fast per film second at
   480p, native 720p), is what would make 480p for a whole film routine. Largest engineering effort, so last.

Smallest check before any of these: one real 49-frame run at 480x832 to confirm the computed 6.3 GB.

## 9. Still uncertain

- f1/f2 (figure on green, five keys, refined halves) and the head pass were running under the coordinator when this was written; not judged by me.
- The seam between the two refined halves is anchored by a shared key but has not been looked at.
- All 480p figures beyond the one 33-frame run are computed.
- Whether the FastWan base loses quality from dense attention against its trained sparse attention is unknown.
- The quality scores are guesses by one viewer.

## 10. Code

`/home/claude/x/motion/code`: `wan.py` (runner: int8 weights, bfloat16, sliced attention, known frames, depth control,
second pass, part clips), `t5.py` (text encoder, block by block, local or over the network), `decode.py`, `join.py`,
`up_fast.py`, `hdr.py` (read a remote weight file's header), `vaebench.py`. Jobs in `/home/claude/x/motion/jobs`.
No tests exist for this code; it was proven only by the runs above.

## 11. Sources

- https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B and https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B-diffusers
- https://huggingface.co/FastVideo/FastWan2.1-T2V-1.3B-Diffusers
- https://huggingface.co/Kijai/WanVideo_comfy (the repackaged files downloaded)
- https://huggingface.co/google/umt5-xxl
- https://raw.githubusercontent.com/huggingface/diffusers/main/scripts/convert_wan_to_diffusers.py (weight names)
- https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B , https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers , https://huggingface.co/alibaba-pai/Wan2.2-Fun-5B-Control
- https://huggingface.co/Lightricks/LTX-Video and its `LTX-Video-Open-Weights-License-0.X.txt`
- https://huggingface.co/aidealab/AnimeGen-I2V , https://huggingface.co/IndexTeam/Index-anisora
- https://huggingface.co/tencent/HunyuanVideo-1.5 , https://huggingface.co/Efficient-Large-Model/SANA-Video_2.5 , https://huggingface.co/H3-Tiny/MiniMax-H3-Tiny-ComfyUI
- https://huggingface.co/Doubiiu/ToonCrafter , https://raw.githubusercontent.com/ToonCrafter/ToonCrafter/main/README.md
- https://huggingface.co/tianweiy/CausVid , https://huggingface.co/gdhe17/Self-Forcing , https://huggingface.co/lym00/Wan2.1_T2V_1.3B_SelfForcing_VACE-GGUF
- https://huggingface.co/docs/hub/spaces-zerogpu.md (free quota)
- https://aimultiple.com/free-cloud-gpu (Kaggle and Colab limits, page dated 6 Nov 2026)
- https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/READMEFIRST.txt (motion data terms)
- https://raw.githubusercontent.com/852wa/koukaniFX/main/README.md and `/LICENSE`
- https://animecorner.me/how-the-solo-leveling-anime-was-made-behind-the-scenes-at-a-1-pictures-ahead-of-the-season-2-finale/ (the studio's CG director showing 3D characters made to look 2D; "2D first" and "3D first" layouts)
- https://cartoonbrew.com/anime/from-light-novel-to-anime-sensation-solo-leveling-producer-and-action-director-discuss-the-breakout-hit-242140.html (8 to 10 months an episode, 500 to 600 people, live-action fight reference)
