# V48: the anime section

A film drawn by hand, in one file. The plan holds the people, every shot's first and last drawing, what moves in
between, the blows and the sounds; the section turns it into drawings, movement, a cut and a sound track.

```
film.json -> faults -> drawings -> BOARD: look at it -> movement between the drawings -> cut + sound -> film.mp4
```

## Use

```bash
cd versions/V48
python -m pip install -r requirements.txt                          # and FFmpeg
python -m anime faults anime/films/the_winner.json                 # what is wrong with a plan; draws nothing
python -m anime jobs   anime/films/the_winner.json myfilm          # the work for the painter and the animator, as JSON
python -m anime board  anime/films/the_winner.json DIR board.jpg   # the storyboard, from the drawings in DIR
python -m anime cut    anime/films/the_winner.json DIR film.mp4    # the film, from the drawings and clips in DIR
python -m unittest -v                                              # no model, no network
```

`DIR` holds `SHOT.first.png`, `SHOT.last.png` and `SHOT.mp4`. Everything but drawing and moving runs on any machine.

**Drawing and moving need a graphics card.** `anime/cloud.py` runs both on Modal, in the owner's own account:
`modal run anime/cloud.py::fetch` once, then `modal deploy anime/cloud.py`; `Draw.draw` takes the jobs under `draw`,
`Animate.move` those under `move`. This is the first part of VideoStar that can cost money. Modal's Starter plan includes
30 dollars of computing a month and needs a payment card; set the workspace budget to that amount or less before using it.
Nothing in this folder starts a rented card by itself: a person, or the chat he works with, does.

## What was learned, and from where

The owner sent a video about twelve open projects for anime, with clips credited to @sendzikas. The clips were studied
for their craft; none of their drawings or characters are used. What was measured by eye on them is code here:

| Seen | Here |
|---|---|
| Drawings are held for two or three frames | `step` in a shot, `cut.picks` |
| A blow is a few frames of black and white, then the drawing in two tones | `blow`, `hand.blow`, `hand.ink` |
| Wedges of ink towards the danger | `lines`, `hand.spikes` |
| A fast turn is not drawn: streaks stand for it | `leave`, `hand.rush`, always four frames |
| Two colours a shot, one hard shadow, a shape that reads at once | the film's `style` and its drawings |

Of the twelve projects:

| Project | Decision |
|---|---|
| Storyboarder (storyboard) | The idea, for every kind of film: `board` comes before anything moves. The program itself is for drawing by hand |
| IP-Adapter (one character from one picture) | Not needed: the painter takes reference pictures itself. `see` in a drawing names what it must keep to |
| ToonCrafter, AniDoc, FramePack (between two drawings, colour, long shots) | Replaced by AnimeGen I2V, which takes a first and a last drawing. ToonCrafter gives 16 frames of 512x320 |
| Practical-RIFE (smooth movement) | Left out on purpose: smoothing takes away the held drawings |
| anime-segmentation, waifu2x (cut out, enlarge) | Not needed yet: clips are made at 1280x720 |
| ComfyUI, OpenToonz, Natron (programs with windows) | Not used: the steps are code here |
| LTX-Video | Not tried |

## Measured on the first film

`the_winner.json`: 9 shots, 15.1 s with the black at the end, 1280x720.

- A drawing took 1.1 to 3.6 s on an L40S, seven clips of 17 to 41 pictures were made on an A100 80 GB; at 832x480 a clip of 33 pictures took about 11 s, plus loading.
- 41 pictures of 1280x720 did not fit into the card's memory until one of the two painters stepped aside while pictures are read and developed (`alone` in `cloud.py`). `faults` refuses more than that.
- Everything on Modal that day, with failed tries, the first loading of the models and another film's 3D pictures, came to under 3 dollars of the free allowance.
- Sound: -14.1 LUFS, peak -1.1 dB.

## Known limits

- The painter changes small things between two drawings of one shot (a moon's marks, a light). Look at the board, and draw again with another `seed`.
- A clip without a last drawing may fade towards its end: use `to` to leave it early.
- Large turns of a body come out wrong. Hide them with `leave`.
- Nobody speaks yet, and there are no written words in the picture.
- `cloud.py` was deployed with the image given by its id (`VIDEOSTAR_IMAGE`), and `Draw` was run in this form; `Animate` was run in the same code before the last tidying. `fetch`, and `modal deploy` that builds the image from the Dockerfile itself, were not run in this form.
- The sound models in `synth.py` were compared with recordings by measurement, not by ear.
