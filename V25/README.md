# VideoStar V25 · Small visitors

Four wordless, vertical character studies built with one procedural stage. These revisit the railway and lighthouse settings of V24 with new characters. The V24 watch study stays intact.

## Make one

From V25, use Python 3.11+, NumPy, SciPy, Pillow, g++ with C++17 and FFmpeg with x264 and AAC. No weights or network calls. A full build runs five local render processes per cut and needs space for both video segments and output.

~~~sh
python -m pip install numpy scipy Pillow
python studio.py 'Gentle rabbit at the station meets a moon' --seed 61 --width 540 --seconds 6 --render sample.mp4
python -m unittest
bash build.sh
python qa.py Train-V25.mp4 Moon-V25.mp4 Forest-V25.mp4 Sky-V25.mp4
~~~

Use fresh output names. Omit --render to inspect the casting record. Use the same seed and animal to keep face proportions and fur color. Scarf color can be specified separately. Render widths are 360, 540, 720 and 1080 pixels. Duration is 5–30 seconds. Changing duration scales the same performance. The QA command targets the 15-second 1080×1920 deliveries only.

| Direction | Recognized choices |
|---|---|
| Actor | fox, rabbit, bear, sprite |
| Setting | station, lighthouse, forest, sky |
| Visitor | butterfly, moon, bluewing |
| Acting | curious, sleepy, shy, playful |
| Scarf | red, teal, berry, green, gold, blue, pink, purple followed by scarf |

The parser accepts aliases listed in studio.py. Missing setting, visitor and acting choices are inferred from a hash and recorded. Conflicting choices fail. Words outside the vocabulary can influence the default seed but are otherwise ignored. Inspect the plan before rendering. The actor is required. A bluewing is the blue butterfly variation. The shy direction overrides the visitor's usual route with two false starts. Sleepy closes the actor's eyes at the end. Playful sends the visitor over the crown one to three times before landing. The sprite grows paired fins from seeded attachment points. The sky varies the positions of balloons and clouds. The moon has its own sleep and wake cues. These are bounded variations of one encounter.

## What changed

V24 required separate scene programs for these stories. Here the prompt controls geometry, props, blocking, set, wardrobe and score. The renderer projects oriented 3D ellipsoids into a depth buffer, shades surface normals and draws attached fibers. The character has separate head, ears, eyelids, brows, eyes, mouth, sleeves and paws. Scenery is a layered, blurred backdrop. The moving visitor contributes warm or cool bloom. There is no Monte Carlo sampling or star particle field.

This is a procedural puppet system. It cannot invent arbitrary anatomy, dialogue, new actions or a navigable world. It shares a face structure, a frontal camera and an encounter arc across the four examples. Paw contact is posed. The eyes and fur may shimmer in motion. There is no physics or lip sync. For a new animation family, extend the parts and actions in stage.cpp. For a new combination, change the prompt alone.
