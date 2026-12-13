# Directing a two-character scene

## The production question

Can a viewer follow who wants the purchase, who raises the objection and how they recover when a simulated spending limit stops the job? Use one fictional example throughout. Work can cost 6¢. Verification can add 5¢. Worst case is 11¢ against a 10¢ limit. No real request is submitted. This is a miniature dramatization for people learning how automation budgets work.

## 1. Perform the line before animating

The [Animation Mentor dialogue demonstration](https://www.animationmentor.com/blog/tutorial-how-to-animate-believable-lip-sync-for-dialogue-scenes/) informed the separation of broad jaw rhythm from small mouth adjustments. The [Rhubarb shape inventory](https://github.com/DanielSWolf/rhubarb-lip-sync#mouth-shapes) provides a useful breakdown of stops, rounded vowels and open sounds. A bird's beak cannot reproduce every human mouth pose. Keep the upper bill legible, pivot the lower bill, expose a dark interior for wider vowels and narrow the lower shape for rounded vowels. Preserve closures on m, b and p even when an adjacent vowel would pull the joint down.

[Flite](https://github.com/festvox/flite) is a local synthesizer. The compiled SLT and RMS voices take separate roles. The same utterance supplies the waveform and the segment end times. Resampling changes both pitch and duration, so the time conversion uses the exact rational resampling factor. Skipping that step accumulates drift. The script stores each aligned stem and phone list in the external production kit. Voices are synthetic. Recorded actors remain a promising upgrade for comedy, emphasis and hesitation.

[Research on audiovisual timing](https://pmc.ncbi.nlm.nih.gov/articles/PMC4744562/) describes variation in how speech movement and sound coincide. We chose a 31 ms visual head start, less than a frame at 24 fps, and a 52 ms blend window. Both are artistic parameters. The measurement tests the beak track and the exported voice separately. A low waveform offset alone cannot establish believable articulation.

## 2. Make listening visible

The [review of gaze and turn taking](https://pmc.ncbi.nlm.nih.gov/articles/PMC8058470/) distinguishes functions such as monitoring a response and handing over a turn. [Shawn Kelly's notes on blinks](https://www.animationmentor.com/blog/blink-for-a-reason-acting-advice-from-ilm-lead-animator-shawn-kelly/) motivate linking a blink to a thought change. Pip initiates the order. Moss checks the price slightly later. Both look down before the total changes. At the refusal Pip dips while Moss prepares a different solution. Separate blink schedules keep the pair from mirroring each other.

The timing is deliberately spacious for reading. Lines alternate without overlap. The next experiment should compare this delivery with short backchannels recorded from two human performers. The acting model here uses fixed cues. It cannot infer intent or discover an interruption on its own.

## 3. Keep the screen direction stable

The [180-degree and eyeline lesson](https://learnaboutfilm.com/film-language/sequence/180-degree-rule/) informs the cut from two-shot to individual reverse angles. Cameras remain on the audience side of y = 0. Pip stays left and Moss right. A close-up can conceal the speaker behind a foreground prop even when the jaw pivot projects inside the frame. Inspect the board alongside the projection check. Early test frames showed the meter crossing the bill and neighboring figures leaking through a rotating drum. Lowering the desk and flipping the front labels into the housing removed those distractions.

The winner holds both actors across the arithmetic reveal. A tighter reaction shot isolates Pip's disappointment. A slide from Moss's side brings in the cake. The last second uses a separate lens and 24 consecutive full-resolution Cycles frames. The [Blender shutter guide](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/motion_blur.html) explains exposure as a fraction of a frame. A short 0.17-frame shutter preserves the small flame and drift of the plate. Two samples produce visible grain. Edge-sensitive spatial filtering and a neighboring-frame test soften it. A moving camera can confound the patch statistics.

## 4. Design for sound off, test with sound on

[English timed-text guidance](https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide) informed line length and reading-speed checks. Use one line plus a short speaker label, distinct colors and a dark backing. The local 20-character-per-second cutoff covers dialogue characters only. It excludes names and the overhead story title. This is a project check, with no claim of platform certification.

Pip pans slightly left and Moss right. A peak-following envelope ducks the score. The room tone remains under the refusal while the melody stops. [FFmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) sets the initial mix target. Decode AAC and measure again after encoding. Correlate each dialogue stem with the decoded mix to catch slips, then separately test for a wrong-side voice, frozen speaker, open listener or missing bilabial stop.

## 5. Separate three kinds of evidence

1. Technical evidence comes from the reopened Blender files, decoded streams, scripts and scene reports. Samples can catch regressions without establishing overall quality.
2. Editorial evidence comes from the preview rubric in [selection.json](selection.json). One director judged each version. The original V18 score is retained unchanged. The final V19 cut is unscored.
3. Audience evidence is absent. Randomize the V18 and V19 films across viewers, play once muted and ask what cost was added, whether the order ran and why cake still appeared in V19. Use a fresh group for sound-on clarity. Log exact answers, denominators and replay requests. Check comprehension before optimizing likes or watch time.
