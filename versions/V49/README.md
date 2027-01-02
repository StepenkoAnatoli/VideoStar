# V49: realistic films and anime

A film with people who look real, or an anime film, moved by an open video model (Wan 2.2, or AnimeGen, which is made
from it) on a graphics card rented by the second. The agent (GPT, Opus, DeepSeek or another) writes the story and the
plan, chooses, cuts and places every sound; the model only turns a start picture into a few seconds of movement.

```
film.json -> faults, price -> start pictures -> LOOK -> takes -> LOOK -> cut (free preview) -> finish -> film.mp4
```

## Use

```bash
cd versions/V49
python -m pip install -r requirements.txt                            # and FFmpeg
python -m film faults film/films/the_winner.json                     # what is wrong with a plan
python -m film cost   film/films/the_winner.json                     # an estimate in dollars, step by step
python -m film stage  film/films/the_winner_anime.json DIR           # free: the storyboard with figures (anime), before anything is painted
python -m film start  film/films/the_winner.json DIR --spend 0.20    # the people, then the start pictures
python -m film look   film/films/the_winner.json DIR                 # DIR/starts.jpg: choose "use" in every shot; DIR/hands.jpg: count the fingers
python -m film takes  film/films/the_winner.json DIR --spend 5.00    # every shot, one clip for each seed in "takes"
python -m film look   film/films/the_winner.json DIR                 # DIR/takes.jpg, numbered frames: write "cut"; DIR/taken.jpg: the moving hands
python -m film cut    film/films/the_winner.json DIR preview.mp4     # free: plays the takes as they are
python -m film finish film/films/the_winner.json DIR --spend 0.20    # enlarges the chosen parts to 1920x1080, 24 a second
python -m film cut    film/films/the_winner.json DIR film.mp4        # it says which parts are not finished, or from an earlier plan
python -m unittest -v                                                # no model, no network
```

`start`, `takes` and `finish` need a graphics card: rented on Modal as above, or free, see "Without Modal".

The plan's format is described at the top of `film/plan.py`. `film/films/the_winner.json` is a whole realistic film to start from, `the_winner_anime.json` a whole anime film.

## Anime

`"kind": "anime"` in the plan. The commands, the price before every step, the folder and the store are the same. What is different:

1. **Staged first, then drawn.** Every start picture is painted as a photo (`photo`: its last words) and then redrawn in the film's `style`. Asked for as a drawing at once, the two men posed for the viewer; staged as a photo, they fight. `starts.jpg` shows the drawings.
2. **Moved by a model that learned from anime**, at full strength.
3. **Drawings are held** for at least `step` finished frames (1, 2 or 3; 2 as a rule; a slowed part holds them longer), and no picture is invented between two of them. `finish` enlarges them with a model made for drawings.
4. **What an animator adds by hand** is code in `film/hand.py`: `lines` (wedges of ink towards a point; white in a part whose picture is dark) and `blow`: the part ends on the drawn hit, which then stands for six frames, twice in ink and twice changed over. Who hits what is always seen. Two blows within a second are a fault: flashes can harm people with epilepsy.

## A film that makes sense

The owner on the first anime film of this tool, 29 December 2026: the story does not hold together, people are too big or too small for the
place, the punches do not land, and it looks made by AI. He was right. Each shot held three or four actions, the street was invented anew for
every shot, and a flash covered the hits that never came. So now:

- **One action for a shot.** More than 30 words in `move` is a fault in an anime film. What comes after the hit is the next shot.
- **The ending is drawn too.** `last` is painted from the chosen first picture, and the movement arrives there. A fist that is to land on a jaw lies on it in `last`. A `blow` is allowed only there.
- **One place.** `places` works like `people`: one picture of it, seen by every shot, and its measures in words. The painter is told that people have their natural size in it and that nobody else is there.
- **The bodies are placed by code, not by words** (in a realistic film too). `bodies` says in metres where hips, hands and feet are, or what they touch (`"boy.stomach"`), and
  `film/stage.py` draws human bodies with true sizes into the place. The painter only turns them into the people. Told in words, he did not land one
  of the hits in the first real storyboard; painted over figures, they are where the plan says. See "Placing the bodies".
- **`begins` and `ends`** say of every shot who is where. Every shot needs both, also in a plan written before they existed, realistic or drawn. `look` prints them one after the other: each shot has to begin where the last one ended. Keep everybody on his side of the picture.
- **The storyboard before the takes.** `look` lays the first and last picture of every shot into `board.jpg`. What is wrong there will be wrong in the film, and there it costs nearly nothing. `takes` of an anime film does not start before every shot says in `"checked"` what is seen: what touches what, how tall they are beside a door, how it follows from the shot before. Paint again with other seeds or other words until it is right.
- **After the takes** look at every frame around a hit and at both sides of every cut. A face that melts, a hand that passes through, a stranger in the back, water from nowhere: another take, or cut before it. Never put a flash or a sound over a hit that is not there.

`the_winner_anime.json` is the same story told by these rules: nine shots, one action each, one alley, every body placed. Its storyboard was painted on Kaggle on 29 December 2026.

### Placing the bodies

```bash
python -m film start film.json DIR --on kaggle --cast                # first only the people and the places
python -m film stage film.json DIR                                   # free, at once: DIR/stage.jpg, the storyboard with figures
```

1. Paint the cast. Then measure the place: `ground` (how far down the picture they stand), `horizon` (how far down the lines of the street meet) and `metre` (its length
   where they stand, as a part of the picture's height; a door is about 2). `stage.jpg` begins with the place, a mark for each metre and three people of 1.80: if a door beside them looks wrong, `metre` is wrong.
2. Give every person a `body`: how tall, `shape` (`man`, `strong`, `woman`, `child`), `cloth` (a leather jacket: .03), and the colours by which the painter tells the figures apart.
3. Write `bodies` for the `first` and `last` picture of every shot (all fields: top of `film/stage.py`), `fingers` (`fist`, `grip`, `loose`, `open`) and `view` where the camera goes nearer (not under 1.7 metres wide: at 1.15 the painter stepped back again, six times of six).
   Look at `stage.jpg` until the fight can be read without words. This costs nothing.
4. `start` paints it: about a minute a picture on Kaggle. Give several `seeds` to the difficult ones, and choose `use`.

What cannot be is a fault: a hand that does not reach what it should touch, a body in the ground, a head outside the picture, somebody who is more than 0.6 metres from where the last shot
left him, two who have changed sides. In the cut, `"blow": "boy.stomach"` flashes where the hand or foot is drawn, and only if one is drawn there.

**The human body.** `film/human.py` holds a whole one: skin, 104 bones, joints that bend the way joints do, and two hands with five fingers each. `looks` turns it to any side: `right`, `left`,
`us`, `away`, or degrees (45: half towards us); `chest` and `face` may look elsewhere, in the same words; `curl` bends the back, `wrists` the hands. Elbows, knees, thumbs and soles follow from where hands
and feet are. A pose that no human joint allows is a fault, by the ranges that NASA holds for normal: it found nine shoulders in this very film that nobody has. A fist is wound up with the chest: turn it, and
the arm gets there. `tilt` bends the back to the side, `ear` the head, `shoulders` lifts or lowers each shoulder; `fingers` may also be `spread` or `point`. What the body does not have yet: muscles that swell, a camera that looks from above or below,
hair and clothes that move. The shape is that of [Anny](https://github.com/naver/anny) (NAVER, Apache 2.0), which comes from
MakeHuman (CC0); `film/human.npz` (1 MB) is baked from it by `python film/human.py`. To use it nothing has to be installed.

**What each joint may do** (`LIMITS` in `film/human.py`; degrees; the sources stand there):

| | |
|---|---|
| Back | 80 forwards, 40 backwards, 35 to each side; the chest turns 40 against the hips |
| Head | 60 down, 75 up, 45 to each shoulder, turns 80 |
| Shoulder | the arm 60 behind the chest, half of that across the back; the upper arm turns 90 outwards and inwards about itself; the shoulder lifts 30 |
| Elbow, forearm, wrist | bends 150; turns 80 each way; the hand bends 80 and 85 |
| Hip, knee | the thigh 130 forwards, 20 backwards, 45 outwards, 30 inwards; the knee 155 |
| Foot | 40 up under weight, 50 down |

Until 2 January 2027 nobody looked whether an arm was turned about itself. In the anime film of this folder seven arms were, by up to 173 degrees, and seven feet were bent further than an ankle goes. Now the elbow goes where the shoulder
lets it (where the plan gives a hand only `[x, y]`, it may also come nearer to us), a forearm stops at its end, and the heel comes up. Poses drawn this way are other pictures: a storyboard painted before counts as out of date.

`stage` also says, before anything is painted: who stands so that he would fall, and where on the way from `first` to `last` a joint goes beyond its range, or a hand, arm or foot goes through somebody.

**No third hand.** Three things keep it out: a plan in which more than half of a hand is covered is a fault, counted in the drawing itself; the painter counts the hands of every picture painted over figures and paints a wrong one again, up to
four times; `look` rings in red what is still wrong, and `takes` does not start with such a picture. The count (`film/hands.py`, with a finder made for drawings, 45 MB, fetched once from
Hugging Face, licence openrail) named all 6 bad ones of 18 pictures and none of the good ones. On 44 pictures painted after that it
marked 11 of 11 bad ones and one good one; one of the 11, an empty third sleeve, only since a hand that is missing where the plan has one counts as wrong too. On the first 36 painted over the human bodies it
marked 7 of 9 bad ones and 3 good ones; the two it missed were a sleeve without a hand and a third arm beside another hand. It counts hands, not fingers, heads or people: look yourself as well.

What was learned from 47 trial pictures: **keep every hand in the open.** Where one is hidden behind a body, or only peeps out, the painter adds a third; so a hidden hand is a fault. Keep the two heads apart. Portraits are shown to him before an empty wall: with a street behind them he mixed the
streets, changed the two men over and added strangers. Bodies stand side by side in one line; a fight that goes away from the camera cannot be placed yet. The first 47 were painted over simpler figures than those of `human.py`.

**Five fingers.** The figures have five, and the painter is told so. He still gets one wrong now and then, and so does the model that moves the picture. What helps:

1. `look` lays every hand of the chosen pictures into `DIR/hands.jpg`, large, beside the hand of the figure; and the hands of every take at eight moments into `DIR/taken.jpg`. You count. `takes` does not start before every chosen picture says
   `"fingers": "counted"`, and `finish` not before every part of the cut does.
2. `"mend": ["man.near"]` beside a `use` paints that hand anew, alone and large, with the hand of the figure as its model, and lays it into the picture (`[[x, y]]` in a picture without bodies). Small in a wide picture a hand has no room for five
   fingers. Run `start` again, and `look`.
3. `look` counts the hands in every third picture of each take, and names one with more hands than its people have. In the 58 pictures of the two takes of 2 January 2027 there were never more.
4. **In an anime film over bodies nobody has to count:** write `"fingers": "figure"` instead. Then the painted hands are taken out and those of the figures laid in (`film/close.py`), in the colours of the picture, with a line
   between every two fingers. In a `first` or `last` picture `start` does it, and in a part of the `cut` whose bodies are led `finish` does it in every drawing. They have five fingers because the model has five. `look` shows
   them in `taken.jpg` before you pay. A hand that the painter put up to 7 cm beside its place is looked for, by the colour that has its shape; one that is not found stays as it was painted, and `look` names it. Tried without a
   card, on figures whose hands were melted or moved on purpose; not yet on takes of the real painter.
5. In other takes nothing is mended: cut before the bad picture, take another seed, or bring the camera nearer with `view`.

Why no program counts them: a free hand reader (MediaPipe, Apache 2.0) was tried on 2422 hands of generated pictures, 1757 of them marked as wrong in the [AbHuman](https://huggingface.co/datasets/Enderfga/HumanRefiner) collection (MIT). It told wrong
from right little better than a coin: 0.59, where 0.5 is chance. Asked to name the wrong ones it named 57 of 100 wrong ones and 44 of 100 good ones. The best detector found (HADM) has no licence, weighs 5.7 GB, and in [somebody else's test](https://github.com/tablesizedogo/ai-hand-defect-detector) caught about a third of the bad hands when one good hand in ten was named too.

### Leading the bodies through a shot

A model that sees only the first and the last picture guesses what lies between. In the first real take it guessed wrong: the man had drawn his right fist back, and the left arm struck; then ten pictures
stood still, and the last ones were a smear. So a shot whose `first` and `last` both have `bodies` of the same people is led: `film/moves.py` turns every joint from the one pose to the other, sets the
feet one after the other, keeps everybody above the ground, and shows the model how far away everything is in every single picture (its depth). The model paints the people over it, and its first and last
pictures are the painted ones. The same shot made this way had the right arm striking over the ducking boy, sharp from beginning to end; and in the first shot of the film the man takes one clean step, at the same size beside the door all the way.

- `stage` also draws `DIR/moves.jpg`: eight moments of every such shot, free. Look whether the right hand strikes and nobody passes through another, before a card is asked.
- `"when": [.2, .8]` in a shot: between which parts of it the movement happens (`[.1, .9]`). A blow is fastest where it lands; other movements begin and end softly.
- The path from pose to pose is the shortest one. If a fist should swing in a wide curve, or a movement goes there and back, make two shots of it.
- A person goes 1.4 metres in one shot at most: that is one step. For more, make two shots.
- `"guide": false` lets the model guess again, for instance for rain, hair or a face where no body moves.
- It works on Modal, on Kaggle and on a card of your own. On Modal two shots of `the_winner_anime.json`, `duck` and `charge`, were made on 2 January 2027: the whole model loaded in about a minute,
  33 pictures took less than two. The depth of the finished pictures was measured and laid beside the depth that had led them: in the middle of both takes every picture fits its own moment best. Nobody has looked at these two takes yet.
- The models: [Wan 2.2 VACE Fun](https://huggingface.co/alibaba-pai/Wan2.2-VACE-Fun-A14B), whole on Modal and [compressed to four bits](https://huggingface.co/QuantStack/Wan2.2-VACE-Fun-A14B-GGUF) elsewhere, and [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf) for the empty place, both Apache 2.0.

### Going on from the last picture

`"goes_on": {"take": 2, "to": 32}` instead of `first` begins a shot with the last six pictures of that take of the shot before it, up to picture 32. The model sees the same people, the same place, and how they were moving, and goes on with it. So one scene can be longer than one take.

- `true` means the first of its `takes`, up to its end. Look at the takes first and name the good one. Another take or another end before it makes this one out of date.
- Its own pictures 0 to 5 are those of the shot before: in the cut the part before ends on `to`, and this one begins at 6 or later. Anything else is a fault.
- Give it a `last` picture with `bodies` as often as you can. That picture is painted from the portraits and the place themselves. Without one, each shot is a copy of a copy, and faces and colours drift further with every shot. Its colours are brought back to those of the take before in any case.
- Where both shots are led, the movement does not stop between them.
- `look` says for every such take whether it goes on smoothly or with a jump.
- It works for realistic and drawn films, on Modal, Kaggle and your own card, with the model that leads bodies. **Not yet run on a card.**

### The same people, the same place

Every start picture is painted from the same portraits and the same picture of the place. `look` also compares: the colour of each person's clothes, hair, beard and skin in all pictures over figures, and from the first to the last picture of every led take, and how much of the place around the bodies
becomes something else. What is further apart than good pictures were is named, with the number of the picture. In four painted pictures and two takes of 2 January 2027 clothes stayed within 11, and one take was named: in `duck` the man's skin and the other's hair change for a moment.
It knows colours, not faces or the cut of a collar: lay `board.jpg` beside the portraits and look.

## Without Modal

The three steps that need a graphics card also run without Modal and without paying. The plan, the folder and the results are the same, and
what was made in one way is not made again in another.

| | Where | What it needs |
|---|---|---|
| `--on kaggle` | a free notebook with two cards of 16 GB | a Kaggle account whose phone number is confirmed. No payment card |
| `--on here` | this machine | an NVIDIA card of 16 GB or more (with one card 48 GB of memory, with two 32) and 50 GB of disk |
| (neither) | Modal | an account with a payment card; `--spend` |

An agent with a computer of its own, but without a graphics card, uses `--on kaggle`:

```bash
python -m pip install kaggle
kaggle auth login                                                    # once: the owner signs in on Kaggle's own page
                                                                     # where that cannot be: his token as KAGGLE_API_TOKEN in the machine's settings, never in a chat
python -m film start  film.json DIR --on kaggle                      # sends the work and comes back: exit code 3
python -m film start  film.json DIR --on kaggle                      # the same again, later: 3 while it works, 0 when everything is in DIR
python -m film takes  film.json DIR --on kaggle                      # and so on, with `look` and the free `cut` in between
```

- **Not for business.** Kaggle's [terms](https://www.kaggle.com/terms) allow only personal, non-commercial use. Write `"business": true` into the plan of an ad or of any film for a business: `--on kaggle` then refuses it, Modal and a card of your own do not. Give such a film a folder of its own: where something came from Kaggle (`from-kaggle.txt` says so, in folders used since 2 January 2027), `start`, `takes`, `finish` and `cut` refuse it. Nothing but that line in the plan tells the tool what a film is for.
- **It is slow.** A take of 25 pictures (1.5 seconds) took 32 minutes; from that, one of 49 pictures (3 seconds) is guessed at 1.3 hours, so about 22 a week. With led bodies 25 pictures took 28 minutes, and 33 (2 seconds) took 47. One take of each of the nine shots of `the_winner_anime.json` is guessed at 4.6 hours. Kaggle gives about 30 hours a week, and now and then a notebook waits an hour or two before it starts. Choose shots with care, and one take of each first.
- The notebook and the pictures it gets are private in the owner's account. Delete them there when a film is done.
- A notebook starts nothing that would end after 11 hours; Kaggle's limit is 12. The next call sends what is left. If something breaks in it, what was finished is kept, the reason is shown, and nothing is sent again until you call once more. One that fails does not keep back the others; after two failed takes of a shot the rest of that shot is left out, and when two different shots fail one after the other it stops.
- While `DIR/kaggle.json` is there, a notebook works for this folder or its results are still to be fetched: a paid run is refused until then. Do not ask more often than every few minutes: Kaggle shuts out who asks too often, for a while.
- The two video models come compressed to four bits ([Wan 2.2](https://huggingface.co/QuantStack/Wan2.2-I2V-A14B-GGUF), [AnimeGen](https://huggingface.co/NullpoLab/AnimeGen-I2V-GGUF), both Apache 2.0), so the pictures are a little less fine than Modal's.
- `--on here` needs `pip install torch "diffusers>=0.38" "transformers>=4.57,<6" accelerate gguf ftfy sentencepiece imageio imageio-ffmpeg`, and for `finish` also `ccvfi ccrestoration`. The models (16 GB for the pictures, 31 GB for each kind of film) go to `~/videostar-models`, or where `VIDEOSTAR_MODELS` says.
- **Run on Kaggle on 29 December 2026:** `start`, three times. 39 pictures by the older way took 0.7 hours, 21 over figures about 0.5, both with the fetching of the models (one minute). `takes`, once: both people kept their size, faces and clothes, but between the two pictures the model chose the wrong arm for the blow and blurred the change.
- **Not yet run:** `finish`. What was checked before: all 1095 parts of the compressed models have the names and the shapes the library expects (four files), a miniature in the same format runs through this very code, and the whole way to Kaggle and back runs in the tests against a pretend Kaggle that answers in the words of its program 2.2.6. Hugging Face limits those who come without an account; it did not slow these runs.

## Money

- On Modal, `start`, `takes` and `finish` rent a card. Without `--spend` they only say what they would cost; above it they start nothing. While they work, the time used is counted as if the card had run all along, with the half minute that every card used is paid after its last job, and no further job is begun that would pass the sum.
- A plan has a `budget`; one that would cost more is a fault. The owner names the sums.
- Every price is an estimate, from times measured on 28 December 2026 (led bodies: 2 January 2027) and the prices on modal.com/pricing that day. One job that hangs is cut off by its time limit in `cloud.py`: 25 minutes for a take, about 2.10 dollars. Nothing here reads the real bill: set a budget in the Modal workspace too.
- Modal's Starter plan includes 30 dollars of computing a month and needs a payment card.

## What is kept

- Everything is known by what it was made from: the words, the seed, and the very pictures and clips behind it. In the cloud it lies under that mark. So what lies there is not paid for again: not in a new folder, not under another name, not when a change is taken back. A job whose connection breaks goes on by itself in the cloud: run the same command again, and it fetches the result or waits for it.
- Changed words make the old pictures and takes out of date. `takes`, `finish` and `cut` name them, already when they only say the price, and use them as they are: whether to pay for new ones is your choice.
- Keep everything in `DIR`, also the `.photo.png` files and the portraits: a drawing is known by the picture it was made from. Without that picture it counts as out of date, and `start` makes both again.
- What is replaced goes to `DIR/old` and comes back when the plan wants it again.
- A file you put into `DIR` yourself stays, and is used.
- One run at a time in a folder. Two films may share a folder, but each then puts its own pictures in place of the other's: a folder for each film is better.
- The store in the cloud only grows. Empty its `film` folder when a film is done.

## Setting Modal up, once

`python -m pip install modal`, then `modal setup` signs in. In the owner's own Modal account: `modal run film/cloud.py::fetch` stores the models (Wan 2.2 I2V-A14B, AnimeGen I2V, FLUX.2 klein
4B, Wan 2.2 VACE Fun A14B and Depth Anything V2 Small, all Apache 2.0), then `modal deploy film/cloud.py`. Whoever set V49 up before bodies were led on Modal runs both once more: without that, a take with led bodies stops
with a message and is not paid for; so does a picture or a part with `"fingers": "figure"`, for which `modal deploy film/cloud.py` is enough; an app from before bodies were placed also leaves the figures out of the start pictures. Both steps, the start pictures over figures and the led takes were run on Modal on 2 January 2027, in an app of another name beside the real one; of `fetch`, only the three new models. Real-ESRGAN and RIFE are fetched by the first `finish`.

## Why a video model

On 28 December 2026 the same story was made twice, by this way and by code only (a body model moved by recorded people,
simulated clothes, a path tracer). The owner chose this one.

| | Wan 2.2 | Code only |
|---|---|---|
| Looks like | a film with real people | a scene from a video game |
| Final pictures | about 3 dollars for twelve takes (estimate) | about 9 dollars for 333 pictures |
| What is exact | nothing: choose among takes | every blow, camera and light |

## What was learned

- **Look at the movement, not at stills.** Films that had looked good picture by picture stood still when played. `look` numbers the frames and measures how much of the picture moves once the camera's own movement is taken out.
- **Full strength.** 24 steps with guidance on both halves of the model. The four-step shortcut was used for an earlier film, in which almost nothing moved for two thirds of the time.
- **Fists, not swords.** Blades bend and multiply between pictures. Empty hands hold.
- **Two takes of everything, and cut early.** In this film the tail of several takes went wrong: a man vanished, the camera fell. The cut keeps the good part.
- **One person, the same words.** `{man}` stands for the same description in every shot, and every start picture is painted from the person's own portrait.
- **Say all that is worn.** In a trial take the big man stood there with a bare chest: the start picture did not show what was under his jacket, so the model invented it. Now every take is told who is in it and what they wear. The same start picture and seed then kept his T-shirt, and so did a second seed.
- **Drawings: people yes, walls no.** Told only to redraw a picture, the painter inked the people and left the street a photo. It has to be told that walls, ground and things are drawn too (`REDRAW` in `film/plan.py`).
- **A sound belongs to a frame of a take**, so it stays on the blow when the cut moves.

## From the twelve anime projects

The owner sent a video about twelve open projects for anime, with clips credited to @sendzikas. The clips were studied for their craft: held
drawings, a blow in black and white, wedges of ink. None of their drawings or characters are used. Of the projects:

| Project | Decision |
|---|---|
| Storyboarder | The idea, for every kind of film: `look` comes before anything moves. The program itself is for drawing by hand |
| IP-Adapter (one character from one picture) | Not needed: the painter takes reference pictures itself (`see`) |
| ToonCrafter, AniDoc, FramePack | Replaced by AnimeGen. ToonCrafter gives 16 frames of 512x320 |
| Practical-RIFE (smooth movement) | Only in realistic films: smoothing takes away the held drawings |
| anime-segmentation, waifu2x | Not needed; drawings are enlarged by Real-ESRGAN's anime model |
| ComfyUI, OpenToonz, Natron (programs with windows) | Not used: the steps are code here |
| LTX-Video | Not tried |

## Known limits

- Small things change from shot to shot: a collar, the cut of a beard, a face. Only colours are compared; for the rest there is nothing but the eye.
- No way is known to make a video model draw every hand right. Here a wrong hand is made rarer, shown large, and kept out by whoever looks; a hand nobody looks at can still be wrong.
- Not yet run on a card: `mend`, `goes_on`, and bodies in a realistic film (`"kind": "real"`), whose painter and model are the same ones.
- The poses of `charge`, `duck`, `fall`, `knee` and `empty` in `the_winner_anime.json` were changed on 2 January 2027, so their pictures have to be painted and `checked` again.
- No speech and no written words.
- The sound models were measured, never heard by the one who made them. A person must listen.
- The plan in the folder has the shots, seeds and cut of the film the owner saw. Its words were changed since: the portraits are described anew (their first words were not kept), the clothes are said in full, and every start picture has "No weapons, empty hands". Run again it gives other pictures, and the cut has to be chosen again.
- Whether drawn endings, the fixed place and the one action really cure what the owner saw is not known: they came after the last film. A miniature of the video model takes the last picture in; the full one has not been asked.
- What was run on the rented card: an anime film, from `start` to the finished `cut`, before `last`, `places` and `checked` existed; for realistic films a trial of one shot, with the commands above from `start` to the finished `cut`, and again into an empty folder, which took all five files from the store unpaid; on 2 January 2027 ten start pictures over figures and two led takes, the engines called directly and not by the commands. `fetch` as a whole, and building the two images from the Dockerfiles in one go with `modal deploy`, were not run; the images were given by their ids.
