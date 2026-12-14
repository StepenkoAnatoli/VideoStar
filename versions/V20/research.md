# V20 production research

## What a director can measure

A useful test for this series is whether a second edit fixes a known failure without hiding a different part of the action. Each 15-second film uses one simulated budget constraint. Pip wants something costing at most 6¢. Verification can add 5¢. The potential 11¢ exceeds a 10¢ limit. The visual metaphor is invented. No external transaction or Holdshort command is run.

The research led to three distinct tasks. Compute visibility from the scene, select shots in sequence, then watch the result for narrative clarity. A fourth task checks the encoded voice performance separately.

### 1. Visibility and sequence planning

[Real-time anticipation of occlusions for automated camera control](https://doi.org/10.1111/cgf.13949) motivates testing future positions within a shot. [Blender's evaluated scene ray cast](https://docs.blender.org/api/current/bpy.types.Scene.html#bpy.types.Scene.ray_cast) permits a check against actual animated objects. The V20 planner proposes four camera paths per beat, samples each near the beginning, middle and end, projects the appropriate character's eyes and lower bill, and checks for intervening geometry outside that actor. It also tests the sign and outer silhouettes on selected beats. The first and last beats leave space for the setting.

[Computational Video Editing for Dialogue-Driven Scenes](https://graphics.stanford.edu/papers/roughcut/) informed the use of a cost over a sequence. Our implementation considers 32 candidate paths for eight beats per scene. The four paths are authored variations of camera distance, lens and placement. Local costs charge 12 for a crop, 7 for a ray obstruction and 1.35 per step away from the preferred composition. A dynamic program also charges 3.6 when adjacent views have similar horizontal target, angle and field width. This is an approximation to perceptual repetition. The costs are chosen production settings, with no fitted audience model.

[Continuity editing](https://learnaboutfilm.com/film-language/sequence/) is especially important with two similarly sized characters. Keep the camera on one side of the cast. Preserve left and right stereo placement across cuts. Change scale or subject when it helps the viewer move attention. We reused the budget mechanism deliberately across the three stories so its arithmetic could be compared. The middle of each film remains visually similar.

### 2. Repair after rendering a preview

A first pass can protect the speaker while missing a sign at the edge. The first revised forest storyboard had a readable mouth and a cropped 6¢ label. Projecting the sign's horizontal test points over frames 88 through 130 caught an out-of-bounds right edge on 43 frames. The system saved the board, marked the third beat for both actor and sign coverage, reran selection and rendered a replacement board. The measured range changed from 0.528–1.582 to 0.264–0.668 in normalized screen width. All sampled points now fit.

The second problem was timing. The last answer began over a tight angle on Pip. The reopened joint tracks showed Moss outside the crop for frames 300–302, counting from zero with 31 ms of visual lead. A bounded repair extends the next camera path backward. It estimates the dolly displacement from two frames and restores a rigid rotation matrix before writing three camera keys. The three replacement frames are rendered from the scene. Preview and final edit timings use the same new cut. Full visibility through every occluder remains unproven.

### 3. Voice choice and emotional delivery

[Prosodic models for expressive speech](https://www.isca-archive.org/interspeech_2014/avanzi14b_interspeech.pdf) motivated measuring timing and pitch separately. Our strongest creative change was a rewrite. In the draft, a lamp failed. In the revision, Pip admits a fear of darkness. Moss stays close. The new delivery leaves space for the listener's reply. A nervous sweep of Pip's head and a smaller gap before the last line support the change. The last image gives the audience a second to see the heart.

The [Kokoro model](https://huggingface.co/hexgrad/Kokoro-82M), [voice inventory](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) and [ONNX distribution](https://github.com/thewh1teagle/kokoro-onnx) support a local pipeline. The listening test compares the available V19 Flite voices with a quantized 82M-parameter synthesizer. For each line, use an authored phonetic transcription and render two readings with different rates and mixtures of voice vectors. Pip blends Heart and Bella. Moss blends Michael and Fenrir. The selector minimizes deviation from the target duration, extreme rate and excess high-frequency energy. Every line chose the first reading. The second readings remain available for listening. This bias merits a broader range of direction on the next run.

The [timestamped ONNX example](https://huggingface.co/shawnahmed/Kokoro-82M-v1.0-ONNX-timestamped) illustrates how internal duration predictions can be exposed. This build exposes the encoder's duration tensor in memory in a hash-pinned model. Each token spans an integer multiple of 600 samples at 24 kHz. The script confirms the total number of samples for every reading. Trim offsets move the phoneme times too. The bill closes for p, b and m. A short blend between sounds avoids switching the shape on each frame.

A high-pass filter removes low-frequency drift and gentle limiting keeps headroom. The voices are synthesized at 24 kHz and upsampled for the 48 kHz mix. The soundtrack uses local synthesized Foley, music ducking and short stereo reflections. [FFmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) targets the delivery level. The decoded AAC stream supplies the actual peak, loudness and per-turn alignment measurements.

### 4. Separate intelligibility, style and listener preference

The [local speech recognizer](https://huggingface.co/Systran/faster-whisper-tiny.en) receives no transcript prompt. It returned “A11” on two early mixes. It also rendered the initial revised refusal as “Hold shorts, I know.” The final script uses “Eleven cents?” and “That's over our limit.” The on-screen title carries the brand. This is a diagnostic on a small English recognizer. A transcription error can have several causes.

To isolate the voice systems, the same eight revised lines were synthesized with the V19 engine and the V20 engine. Both comparison clips are mono and use the same −18 LUFS normalization target. In the 30-second listening file A occupies seconds 0–15 and B seconds 15–30. Both versions matched all words after case and punctuation normalization. On the opening line, the 10th–90th percentile pitch estimate spans about 176–203 Hz for A and 164–267 Hz for B. This is an autocorrelation estimate over voiced windows. Octave errors are possible. A wider span does not establish preference or emotional truth.

[ITU guidance for listening experiments](https://www.itu.int/itu-t/recommendations/rec.aspx?lang=en&rec=14665) motivates separating intelligibility from quality ratings. Use balanced A/B and B/A orders with level-matched playback. Ask for the amount, the reason for refusal and the final offer before asking which voice sounds more reassuring. Record exact answers and uncertainty. No participants have been recruited and no engagement claim is made.

### 5. Render decisions

Each candidate has 360 frames, with perspective transforms from Blender sampled on every frame. A low-resolution Cycles reference per beat guides the color of the OpenGL pass. The fireflies are small 3D meshes with staged trajectories. The final second is a separate, authored camera move in Cycles. [Blender's shutter settings](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/motion_blur.html) inform a short 0.17-frame exposure. At two samples per pixel, the close-up benefits from spatial smoothing and a difference-gated neighbor blend. Noise, small light trails and a change in lighting across the cut remain risks. The carousel is a stylized display and hand contact is posed.
