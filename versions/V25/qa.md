# V25 review copies

Four original fictional 15-second shorts. Each is 1080×1920, 24 frames per second, H.264 with synthetic stereo music and ambience. No speech, captions or live footage. No public video upload. No audience tests or phone playback confirmation.

| Cut | Editorial review |
|---|---|
| Train | The extra butterflies give the ending a surprise. The passing train is background detail. The wing can brush the cheek in transit. |
| Moon | Preferred cut. The smaller character wakes, rises and sleeps in the bear’s paws. The final shared blink makes their relationship clear. The lighthouse is deliberately soft. |
| Forest | The hesitant landings read, but the second repetition slows the scene. The bright cyan wings attract attention away from the eyes. |
| Sky | The crown, balloons and overhead movement give the strongest silhouette change. The yellow wings have lower contrast near the sun. |

QA decodes every frame at phone scale and samples audio peaks. The central 88×140 crop at 144×256 must have more than 45% midtones and intensity standard deviation above 15. These are regression alarms for empty frames, not recognition tests. The maximum step is the largest mean absolute RGB change between successive center crops in 8-bit levels. The recording must contain 360 frames, stereo-length audio at 48 kHz, nonzero motion and an audio peak below full scale. See measurements.json. Sampled contact sheets were reviewed separately. No manual listening test.

The parser suite exercises all 192 explicit combinations, conflicting prompts and repeatability. A six-second 540×960 rabbit and moon station test also rendered without a new scene file. Parser coverage does not establish visual quality for unrendered combinations.
