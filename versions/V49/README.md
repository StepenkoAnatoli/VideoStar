# V49: realistic films

A film with people who look real, moved by an open video model (Wan 2.2) on a graphics card rented by the second. The
agent (GPT, Opus, DeepSeek or another) writes the story and the plan, chooses, cuts and places every sound; the model
only turns a start picture into a few seconds of movement.

```
film.json -> faults, price -> start pictures -> LOOK -> takes -> LOOK -> cut (free preview) -> finish -> film.mp4
```

## Use

```bash
cd versions/V49
python -m pip install -r requirements.txt                            # and FFmpeg
python -m film faults film/films/the_winner.json                     # what is wrong with a plan
python -m film cost   film/films/the_winner.json                     # an estimate in dollars, step by step
python -m film start  film/films/the_winner.json DIR --spend 0.20    # the people, then the start pictures
python -m film look   film/films/the_winner.json DIR                 # DIR/starts.jpg: choose "use" in every shot
python -m film takes  film/films/the_winner.json DIR --spend 3.20    # every shot, one clip for each seed in "takes"
python -m film look   film/films/the_winner.json DIR                 # DIR/takes.jpg, numbered frames: write "cut"
python -m film cut    film/films/the_winner.json DIR preview.mp4     # free: plays the takes as they are
python -m film finish film/films/the_winner.json DIR --spend 0.20    # enlarges the chosen parts to 1920x1080, 24 a second
python -m film cut    film/films/the_winner.json DIR film.mp4        # "not finished" lists the parts that still play as takes
python -m unittest -v                                                # no model, no network
```

The plan's format is described at the top of `film/plan.py`. `film/films/the_winner.json` is a whole film to start from.

## Money

- `start`, `takes` and `finish` rent a card. Without `--spend` they only say what they would cost; above it they start nothing.
- A plan has a `budget`; one that would cost more is a fault. The owner names the sums.
- What is in `DIR` is not made again unless its words, its seed or a picture or clip it was made from changed (`DIR/made.json` keeps the fingerprints). A file you put there yourself stays. Every clip is saved as soon as it is paid for.
- `cost` is an estimate, from times measured on 28 December 2026. Nothing here reads the real bill: set a budget in the Modal workspace too.
- Modal's Starter plan includes 30 dollars of computing a month and needs a payment card.

## Setting it up, once

In the owner's own Modal account: `modal run film/cloud.py::fetch` stores the models (Wan 2.2 I2V-A14B and FLUX.2 klein
4B, both Apache 2.0), then `modal deploy film/cloud.py`. Real-ESRGAN and RIFE are fetched by the first `finish`.

## Why a video model

On 28 December 2026 the same story was made twice, by this way and by code only (a body model moved by recorded people,
simulated clothes, a path tracer). The owner chose this one.

| | Wan 2.2 | Code only |
|---|---|---|
| Looks like | a film with real people | a scene from a video game |
| Final pictures | about 2.50 dollars for twelve takes (estimate) | about 9 dollars for 333 pictures |
| What is exact | nothing: choose among takes | every blow, camera and light |

## What was learned

- **Look at the movement, not at stills.** Films that had looked good picture by picture stood still when played. `look` numbers the frames and measures how much of the picture moves once the camera's own movement is taken out.
- **Full strength.** 24 steps with guidance on both halves of the model. The four-step shortcut was used for an earlier film, in which almost nothing moved for two thirds of the time.
- **Fists, not swords.** Blades bend and multiply between pictures. Empty hands hold.
- **Two takes of everything, and cut early.** In this film the tail of several takes went wrong: a man vanished, the camera fell. The cut keeps the good part.
- **One person, the same words.** `{man}` stands for the same description in every shot, and every start picture is painted from the person's own portrait.
- **Say all that is worn.** In a trial take the big man stood there with a bare chest: the start picture did not show what was under his jacket, so the model invented it. Now every take is told who is in it and what they wear. The same start picture and seed then kept his T-shirt, and so did a second seed.
- **A sound belongs to a frame of a take**, so it stays on the blow when the cut moves.

## Known limits

- Small things change from shot to shot: a collar, the cut of a beard. Nothing checks this but the eye.
- No speech and no written words.
- The sound models were measured, never heard by the one who made them. A person must listen.
- The plan in the folder has the shots, seeds and cut of the film the owner saw. Its words were changed since: the portraits are described anew (their first words were not kept), the clothes are said in full, and every start picture has "No weapons, empty hands". Run again it gives other pictures, and the cut has to be chosen again.
- What was run on the rented card in this form: a trial of one shot through `start`, `takes` and `finish`, three takes of 33 frames. The call for `takes` was sent by hand, because the machine used for it stops after 90 seconds. `fetch`, and building the two images from the Dockerfiles in one go with `modal deploy`, were not run; the images were given by their ids.
