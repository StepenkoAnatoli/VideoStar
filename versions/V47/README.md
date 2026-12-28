# V47: the maker

One tool from one sentence, or a script, to a finished film, with two stops for the owner: the words, and the pictures.
Everything runs on this machine and costs nothing. The earlier painted films were made by scripts written for one film
each; this is the same way of working as a package, with tests.

```
his sentence -> three scripts -> STOP 1: he chooses the words
-> a shot list -> paintings   -> STOP 2: he says yes to the pictures
-> voices -> times -> sound -> shots -> film -> checks -> somebody looks at it -> film.mp4
```

His own script skips the first stop, because the words are already his: no line is changed, dropped or moved.

## Use

```bash
cd versions/V47
python -m pip install -r requirements.txt
python -m maker doctor                                             # what is missing on this machine
python -m maker new ~/films/shop --script script.txt               # or: new FOLDER "a sentence" (a story), or that with --subject SUBJECT.json (a product)
python -m maker go ~/films/shop                                    # goes on until the next stop
python -m maker yes ~/films/shop "his words"                       # what he answered (--choice N for a script)
python -m maker change ~/films/shop 2 "she looks too sad"          # picture 2 is described and painted again
python -m unittest -v                                              # the tests: no model needed
```

Four more, for when something stands in the way:

```bash
python -m maker answer ~/films/shop "his words"                    # the writer asked something only he can say
python -m maker wish ~/films/shop oven 2 "I meant this one"        # he wanted a picture changed that is gone: for picture 2 now (none: he takes back what still waits for that picture, or else its last change)
python -m maker heard ~/films/shop L3 "I listened, it is clear"     # the recogniser did not understand a line that is fine
python -m maker look ~/films/shop "there are five fingers"          # the last look named a fault that is none
```

Run `go` again after every stop, answer or failure: it goes on where it stopped. Exit codes: 0 done, 1 trouble, 2 wrong
command, 3 waiting for the owner or for an answer.

A script is plain text. `NAME: words` is spoken by NAME (names begin with capitals), `SHOW: words` is written on the
screen, `(words in brackets)` on a line of their own, or before or after the words of a line, say what is seen, and any other line is
the narrator's. Brackets with more after them, a full stop too, are words to say: `We open at nine (ten in winter).` A line of signs only, such as `---`, parts the script and is not spoken. `new` prints how it read each line.

**One sentence.** Without a subject file it is a story: `maker/story.py` asks for three different ones (in the middle of
it, one ordinary person, the aftermath), code checks them, a stranger reads each one and says what it is about, and what
he did not understand is written once more. With `--subject` it is a film about a product, by V46's writer.

A subject file is the writer's ([V46/writer](../V46/writer/README.md)). `"say_as": {"Aidal": "ˈeɪdˌɑːl"}` gives the sounds of
a name the voice would say wrong.

**His own pictures.** `pictures/given-SHOT.png` in the film folder is used instead of a painting, and
`pictures/given-PERSON.png` as the picture every painting of that person is made from. `change` refuses a picture he gave himself: another file in its place changes it.

**The brain and the eyes.** The writing, the shot list and the last look need a language model. `--brain` and `--eyes` take
`hand` (questions appear as files in the film folder, for any chat to answer) or `NAME@URL` of a model on this machine.
Addresses elsewhere are refused, so the tool cannot spend money. What was named last, for `new` or for any later command, is used until another one is named. The eyes should be somebody who did not make the film.

## What it holds itself to

- **A yes counts for exactly what he saw.** It is kept in his own words with the digest of the words or pictures; when they change, he is asked again. A yes is refused when the page or the sheet in the folder is no longer the one made for him to see, and a number that chooses a script is no yes to the pictures.
- **A step is done only while its inputs and its files are unchanged** (`state.json`). A changed picture films its own shots again and no others. A change he asks for is written down first and kept until it is done; if its picture is gone from the shot list, `go` stops and asks which picture it is for.
- **The person stays the same:** every painting is made from one first picture of the person, and the descriptions of person, place and style are the same words in every prompt.
- **The shot list is checked before anything is painted:** every line in one shot and in order, no two shots in a row with the same size and angle, a face seen close, no long shot without something new. What he asks for goes before the face seen close, and a shot that uses a painting again goes along when that painting is changed.
- **The painter gets what it copies.** It takes one reference picture and copies how near that is, so a close shot is painted from the near part of the person's first picture, and two people from both of them side by side. A shot may be somewhere else (`"where"`). A small change he asks for ("the scarf must be red") is painted from the painting itself, and the rest of it stays.
- **Somebody looks at the paintings before he does.** Code cannot count kings, so the eyes compare each painting with its words. What is wrong is described anew and painted again, twice at most; what is left then is told with the sheet. His own pictures are never touched.
- **A film may move more than the camera:** `"effects"` (sparks, smoke, lightning, burn, shake, black) and `"sounds"` (thunder, clang, thoom, fwoom, krrk, whoosh) in a shot. Lightning is slow enough for the flash check. A dark painting is not made darker by the light of its shot.
- **The voices come first,** and the shots are made as long as their words need. Prices, ranges and full hours are spoken as a person says them (`$5` is "5 dollars", `7-9pm` "7 to 9pm", `7:00` "7 o'clock"), because the voice reads the signs wrong; what is written on the screen stays as he wrote it. A sign that may mean two things in a spoken line (`3/4`, `No. 5`, `30s`, `9 - 5`, or `we call 5000-12000 people`, where the numbers may be a telephone number) is refused by `new`: write it in words, as it is to be said. `new` prints how each such line will be spoken. A line a recogniser does not understand is said another way, up to five takes. Every number in the line must be heard as that number, however it is written, and no "not" may be lost, added or moved; whether dollars, euros or percent were said with it is not checked.
- **Titles** are drawn from font files in this folder, inside the area apps leave free, and clear of the faces that are found.
- **`film.mp4` exists only after the checks and the look.** Until then the file is called `film (not checked).mp4`. As soon as anything has to be made again, a finished film from before is renamed `film (older version).mp4`, the next one `film (older version 2).mp4`, and so on: none is ever overwritten or thrown away by the tool. The checks: length, flashing light (V45's reading of WCAG, not a certified test), loudness, every spoken line still understood in the mix, file size, black shots.

## The models

None is in Git. `models.json` in this folder (or the file `MAKER_MODELS` names) says where they are:

| Key | What |
|---|---|
| `painter`, `painter_int8` | FLUX.2 klein 4B (`black-forest-labs/FLUX.2-klein-4B`, Apache 2.0), and a folder for the small copy V46's painter makes of it |
| `painter_python` | the Python that has torch, diffusers, transformers and accelerate, if it is another one |
| `cutout` | `isnet-general-use.onnx` |
| `distance` | `depth_anything_v2_vits.onnx` |
| `voice` | a folder with `kokoro-v1.0.onnx` and `voices-v1.0.bin` |

## Honest limits

- Nobody walks, turns or picks something up inside a shot. The camera moves, people breathe, light, dust, sparks and smoke move.
- No real language model on this machine has run the story writer yet: its questions were answered by hand and by the tests.
- The painter takes one reference picture. Two people in a shot are held to theirs, a third is not.
- The painter counts badly. More than three people in one picture often come out as too many or too few, and painting it again may not help.
- Code sees noise, an empty picture and a face at the wrong distance. It does not see a wrong hand: that is what the look and the owner are for.
- The face finder misses many faces seen from the side, so a title could cover one. The look is asked about it.
- A look that names the same fault every time holds the film back: his word goes into the next look, and does not overrule it.
- The writer asks one question at most.
- The voices speak English.
- Not carried over from the hand-made films: flying papers, handwriting, cards in the air, a face that changes inside a shot.
- V46's attention rules are not run here yet.
