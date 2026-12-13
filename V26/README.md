# VideoStar V26 · Acting from a prompt

V25 kept returning a visitor to the same pair of paws. V26 uses three body plans, ordered action cues, one shared world, a camera per action and a score driven by those same cues. The four names below expand to plain text in director.py. They are shortcuts. Neither the renderer nor the score selects a film by name.

## Try a new shot list

Use a local little-endian Linux machine with Python 3.11+, g++ with C++17, FFmpeg with libx264 and AAC, and FFprobe. Run in V26. No model downloads, API credentials or external assets are required. A render starts five local workers. Use a fresh destination.

~~~sh
python -m pip install numpy scipy Pillow
python studio.py 'A jade antlered bird in the ruins spots an egg, waits, watches it hatch and bows' --seed 41
python studio.py 'A jade antlered bird in the ruins spots an egg, waits, watches it hatch and bows' --seed 41 --render Try.mp4 --width 640 --seconds 9
python -m unittest
bash build.sh
python qa.py Ember-V26.mp4 Shell-V26.mp4 Echo-V26.mp4 Nest-V26.mp4
~~~

Omit --render to check the interpretation. Shots list the action, start and length as fractions of the running time. Use --seconds 6 through 30, --width 640, 960, 1280 or 1920 and --seed 0 through 65535. The default is 18 s, 1920×1080, 24 fps. The same seed keeps part counts and set placement stable. The prompt hash supplies a seed when omitted. Duration scales the performance and shot lengths. The synthesized sounds use the new edit times.

## Write a brief

Choose one entry per required row. Order the recognized verbs as they should happen. Optional features combine across rigs.

| Direction | Choices |
|---|---|
| Body | wheel, stilts, ribbon |
| Color | copper, coral, sapphire, jade, violet, ivory |
| Setting | ruins, canyon, ocean |
| Target | flower, egg, calf |
| Optional traits | crowned, winged, striped, antlered |
| General actions | approach, hesitate, spot, bow, search, wait, look, rest |
| Flower | give, collapse, bloom, revive |
| Egg | chase, trip, hatch |
| Calf | call, answer, reunite |

Use 2–12 actions. The vocabulary includes aliases and inflections listed in director.py. Give precedes bloom, bloom precedes revive, chase precedes trip, and a reunion needs call and answer. Some action chains are deliberately loose for experiments. Unsupported words and negation are ignored. Review the plan. For example, wording that negates a chase will still schedule it. The parser does not infer a novel plot or model a new species from arbitrary prose.

## Watch for the decision

| Prompt shortcut | Dramatic question | Performance and camera |
|---|---|---|
| Ember | What happens if the machine gives away its only light? | Approach, hold on the lens, show the transfer and collapse, widen as light returns to the garden. |
| Shell | Can the bird stop the egg? | Track the run, interrupt it with a fall, cut to the shell, keep the chick facing the adult. |
| Echo | Will anyone answer? | Let the fins trail the body, hold the empty water, return the call from the right, reveal the group. |
| Nest | What would hatch for a mechanical parent? | Combine the wheel and egg with a crown and wings. This shorter test skips the pursuit and uses a reaction close-up. |

## Inside the stage

- director.py parses words, validates selected dependencies, schedules beats, places actors, emits the camera and packs geometry. All shots evaluate the same normalized timeline.
- puppets.py builds local joint frames, surface details and articulated parts. Motion includes wheel rotation, segmented legs and a phase-delayed spine.
- stage.cpp receives a 14-float camera and light record per frame followed by 15-float ellipsoid records. It rotates world space, projects shaded 3D primitives orthographically, draws fibers and contact shadows, and adds atmospheric layers. Background ridges are procedural planes. There is no path tracing or rigid-body simulation.
- score.py places synthesized music, effects and stereo ambience from the edit. studio.py renders contiguous chunks and muxes H.264 and AAC.
- For three poses per beat, compile with g++ -Ofast -march=native stage.cpp -o stage and run python proof.py. The QA script expects the four named editions and produces local contact sheets plus JSON on stdout.

[Research](research.md) · [Review](qa.md) · [Decoded measurements](measurements.json) · [Prompt and timing records](plans.json)
