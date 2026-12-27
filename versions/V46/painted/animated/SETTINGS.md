# Tuned settings (23 Dec 2026)
## Voice: Chatterbox, on this machine
Score: words understood by a second model, then movement of pitch (semitones) and loudness (dB).
| Setting | Words | Pitch movement |
|---|---|---|
| exaggeration 1.3, cfg .3, temperature .9 (first guess) | mostly nonsense | - |
| King 0.5 / .5 / .8 | one word wrong | 3.5 |
| King 1.1 / .5 / .6 | all right | 6.5 |
| King 1.1 / .7 / .6 | all right | 7.2 |
| Sera, fast sample voice, five settings | wrong at all | 2.2 to 3.6 |
| Sera, "nova" sample, 1.1 / .5 / .6 | best of the samples | 5.8 |
Kept: king 1.0-1.2 / .5-.6 / .6; sera 0.8-1.1 / .5 / .6 on the calm "nova" and "emma" samples; doha .6-.7 / .5 / .6.
Also learned: put a short line inside a longer sentence and cut it out; the model garbles one-word lines.
Small test: one to five seeds a setting, one listener model. Not a proof for other voices.
## Pictures: klein 4B
Not swept yet. 4 steps, 576x1024, finished panel as the only reference for an extra drawing: 97.5% of pixels unchanged (two drawings measured).
