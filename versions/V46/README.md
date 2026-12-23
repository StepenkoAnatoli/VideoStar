# V46 · Comic to film (prototype)

A first test of turning a vertical-scroll comic into a cinematic short, all in our own code: the
drawings, the animation, the light and weather, the voices, the music and the sound effects. No
outside image or video generator is used.

One JSON file describes a story: its characters (their colours and voices), its shots (layers,
camera, effects, lines, sounds) and the panels of its page. From it the `comic` package makes

- the comic page, `out/page.png`, and each panel without lettering, `out/panels/NN.png`;
- the film, `out/film.mp4` (1080×1920, 24 fps), one encoded file per shot in `out/shots/`;
- the soundtrack, `out/sound/master.wav`, and a frame sheet, `out/sheet.jpg`.

The test story is `stories/sleeping_bridge.json`: twelve shots, thirteen panels, three voices, 44.6 s.

## Run

Needs Python 3.11+, FFmpeg, `numpy`, `opencv-python`, `pycairo`; for the voices `kokoro-onnx` with
its two model files in the folder `VOICE_MODELS` names, and `faster-whisper` for the listening check.
V45, V40 and V38 are used by path, as later versions use earlier ones.

```bash
cd versions/V46
python -m unittest -v
python -m comic still stories/sleeping_bridge.json eye 3.0 /tmp/eye.jpg   # look at a frame first
python -m comic voice stories/sleeping_bridge.json     # speak the lines; writes the mouths the picture follows
python -m comic page  stories/sleeping_bridge.json     # the comic page
python -m comic shot  stories/sleeping_bridge.json     # every shot (or name some); about a minute each on two cores
python -m comic sound stories/sleeping_bridge.json     # effects, music, mix, master, and listen to the mix
python -m comic film  stories/sleeping_bridge.json     # join them
python -m comic check stories/sleeping_bridge.json     # flashes, loudness, lost words
python -m comic sheet stories/sleeping_bridge.json     # panels beside the frames they became
```

Run `voice` before `shot`: mouths move from the voice track. `COMIC_OUT` names another output folder.

## How a shot is built

| Module | What it does |
|---|---|
| `stage.py` | Every layer is a flat card in real space (upright, lying as a floor, or standing as a wall) seen through one camera with a place, a tilt and a lens. Moving the camera gives true parallax and perspective; distance from the focus plane blurs a card (rack focus); distance fades it into the weather |
| `art.py`, `scenery.py`, `cast.py` | Painters: named functions that draw one layer with cairo. A character's painter takes its colours and a pose in numbers (mouth, blink, mood, sway) and draws its colour and its lamp-lit shapes separately, so one drawing can stand in any light |
| `anim.py` | Values that move: keyframes, sway, blinks, and mouths read from the voice track and held on twos |
| `fx.py` | Rain, splashes and embers (in the world, through the camera); lightning, bloom, speed lines, an impact frame, grade, lettering |
| `page.py` | The page: panels as stills of the shots' staging in their own frames, balloons, sound words |
| `voices.py` | One Kokoro voice per character, each line set in a place: close, near, far down the bridge, inside the lantern's glass, over the picture |
| `soundfx.py`, `mixdown.py` | Each sound word of the page as a synthesised sound, weather under them, V45's score, mix and master, and V45's check that a recogniser can still hear every line in the mix |
| `review.py` | V45's flash check and V40's loudness meter on the finished film; the frame sheet |

## What it does not do

- It does not take an existing comic. The page and the film are drawn by the same painters from one
  staging, so the layers exist from the start. A found page would first have to be cut into layers
  (characters, balloons, background, with the holes filled); a layer may already be a picture file
  (`"art": "image"`), but nothing here does the cutting.
- A new character or place means writing a painter. The five in `cast.py` are this story's.
- Drawings are flat cards: a head cannot turn, a body cannot walk towards the camera except as a
  card sliding. Mouths have openness and width, not visemes.
- The checks find flashing light, a wrong level and lost words. They do not say whether the film is good.
