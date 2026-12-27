# V46 · Comic to film (prototype)

A first test of turning a vertical-scroll comic into a cinematic short, all in our own code: the
drawings, the animation, the light and weather, the voices, the music and the sound effects. No
outside image or video generator is used.

One JSON file describes a story: its characters (their colours and voices), its shots (layers,
camera, effects, lines, sounds) and the panels of its page. From it the `comic` package makes

- the comic page, `out/page.png`, and each panel without lettering, `out/panels/NN.png`;
- the film, `out/film.mp4` (1080×1920, 24 fps), one encoded file per shot in `out/shots/`;
- the soundtrack, `out/sound/master.wav`, and a frame sheet, `out/sheet.jpg`.

The test story is `stories/sleeping_bridge.json`: sixteen shots, fourteen panels, three voices, 40.9 s.
This is its second cut, made against the owner's attention rulebook: it opens on a face and the living
flame instead of two backs, every line is captioned, and each heartbeat has a picture and a knock a
phone can play. The rulebook itself is now the `attention` package beside `comic`: checks on any film,
checks on a shot list, and notes for the director ([its README](attention/README.md)).

## What is in this folder

| Folder | State |
|---|---|
| `comic/`, `attention/` | Packages with tests: the comic film described here, and the attention rules |
| `writer/` | Package with tests: from one sentence of the owner to three scripts to choose from ([its README](writer/README.md)) |
| `aidal_ideas/`, `aidal_manage/`, `aidal_one_number/`, `painted/`, `motion_shot/`, `walk_painted_once/` | Working files of single films and trials. No tests; many paths point at the machine they were made on, so they do not run from a fresh copy |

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
python -m comic check stories/sleeping_bridge.json     # flashes, loudness, lost words; and out/attention.md, the attention rules. Exit code 1 if anything is at fault. It also says which shots or which sound in the film are of another version of the story
python -m comic sheet stories/sleeping_bridge.json     # panels beside the frames they became
```

Run `voice` before `shot`: mouths move from the voice track. `COMIC_OUT` names another output folder.

## How a shot is built

| Module | What it does |
|---|---|
| `stage.py` | Every layer is a flat card in real space (upright, lying as a floor, or standing as a wall) seen through one camera with a place, a tilt and a lens. Moving the camera gives true parallax and perspective; distance from the focus plane blurs a card (rack focus); distance fades it into the weather |
| `art.py`, `scenery.py`, `cast.py` | Painters: named functions that draw one layer with cairo. A character's painter takes its colours and a pose in numbers (mouth, blink, mood, sway) and draws its colour and its lamp-lit shapes separately, so one drawing can stand in any light |
| `rig.py` | Joints for whole figures: limbs, an elbow or knee found from where the hand or foot must be, a run with a place for each leg in the stride |
| `anim.py` | Values that move: keyframes, sway, blinks, a run stepped on twos, and mouths read from the voice track |
| `lettering.py` | Captions with one look (short phrases, outlined on a soft plate, inside the phone-safe area, placed clear of eyes and mouths, shouts bigger than small voices) and the comic's sound words |
| `fx.py` | Rain, splashes and embers (in the world, through the camera); lightning, bloom, speed lines, an impact frame, grade, lettering |
| `page.py` | The page: panels as stills of the shots' staging in their own frames, balloons, sound words |
| `voices.py` | One Kokoro voice per character, each line set in a place: close, near, far down the bridge, inside the lantern's glass, over the picture; a line marked `"shout"` is spoken faster and higher, then driven |
| `soundfx.py`, `mixdown.py` | Each sound word of the page as a synthesised sound, weather under them, V45's instruments and master, and V45's check that a recogniser can still hear every line in the mix. The silence before a hit is cut after the reverb (V45 cuts it before, and the reverb fills it), and the mix's parts are kept in `out/sound/stems/` |
| `cues.py`, `review.py` | What is on screen and heard when, for the attention checks; V45's flash check and V40's loudness meter on the finished film; the frame sheet |

## What it does not do

- It does not take an existing comic. The page and the film are drawn by the same painters from one
  staging, so the layers exist from the start. A found page would first have to be cut into layers
  (characters, balloons, background, with the holes filled); a layer may already be a picture file
  (`"art": "image"`), but nothing here does the cutting.
- A new character or place means writing a painter. The five in `cast.py` are this story's.
- Drawings are flat cards. The two whole figures are jointed (legs, arms, a cloak that lags, a head
  swapped between back and three-quarter view), but only as seen from behind (the courier) and from
  the front (the warden); neither can turn round. Mouths have openness and width, not visemes.
- The checks find flashing light, a wrong level and lost words. They do not say whether the film is good.
