# V45 · Director

V45 puts a story, a budget and an audience around V40's renderer. A film starts from a brief the owner approves, can mix generated footage with code scenes, can have a narrator and a score, and comes with a test for viewers who know nothing about it. Running that test, and looking at the stills first, is up to whoever makes the film.

It comes from one chat in which the owner called one film boring, and said the next should show a vision instead of telling someone what to do. V45 is the seven-point plan the owner approved there. It was called V41 in that chat; pull requests that were already open use V41 to V44:

| Lesson | In V45 |
|---|---|
| The story was wrong, not the pixels | `brief`: audience, feeling, takeaway and beats. It refuses a slow first two seconds, a film with nobody in it (unless the brief says why), three beats with one feeling, more words than can be read, and orders in a film meant to show a vision. V45's `stills` and `cut` draw nothing until the owner's yes is recorded for that exact brief |
| Footage looks real, code is exact | `film.json` mixes clips, code scenes and black. `shots.json` describes each recurring thing once, so every prompt says it the same way |
| Paid clips need a limit | `spend`: a quote, one approved limit, one test shot accepted first, then a reservation before each job. It refuses to send a job whose price would pass the limit, and stops if a charge comes back above its price |
| "Grok" was heard as "wrong" | `sound`: narrator, composed score, ducking, and a recogniser that listens to the finished mix for the words that matter |
| Nobody asked "would I keep watching?" | `watch`: viewers get the film and seven questions, never the brief. The verdict can be "start over" |
| 39 warnings, nearly all intended | `intended` marks with a reason; a mark that covers nothing is reported. `stills` draws one full-size frame of each shot, to look at before a full render |
| Good parts were stuck in one film | `library/cinema.js` (film camera, storm, water, rain, towers, titles), `library/person.js`, and the 1920×804 `scope` format |

## Run

Requires what [V40](../V40/README.md) requires. The narrator and the listening check also need `kokoro-onnx` with its two model files, and `faster-whisper`.

```bash
cd versions/V45
python -m pip install -r requirements.txt
npm ci
python -m unittest -v

python -m director brief board productions/imagine_grok/brief.json       # the storyboard, for the owner
python -m director brief approve BRIEF --by NAME --words "their words" --board CODE   # only after they said yes; CODE is on the page
python -m director shots prompts productions/imagine_grok/shots.json     # and "shots plan" for the guard
python -m director spend BOOK quote PLAN                                 # then approve, reserve, settle
python -m director receive MEDIA TAKE FILE --book BOOK
python -m director stills FILM                                           # look at these first
python -m director cut FILM --tier preview --models MODELS               # then draft, then final
python -m director watch pack VIDEO DIR                                  # then "watch tally DIR BRIEF"
```

`python -m director COMMAND --help` lists the rest. V45 talks to no paid service: whoever runs it sends the jobs, after `spend reserve`.

## What V45 found

Rebuilding the delivered trailer, [productions/imagine_grok](productions/imagine_grok), with its own clips was the first real use. It found faults in that film and in V45:

- **Two narration lines overlapped** by about half a second in the delivered trailer ("Tested, by independent minds" and "Not promised"). The timing check stopped the cut. Retimed here.
- **"@elonmusk" was 9 px tall on a phone.** The least allowed is 11, counted from the font's size, not measured letter by letter. Larger here.
- **"Heals" was heard as "has"** in one V45 mix. Spoken more slowly here.
- **The flash check was wrong.** It called three shots dangerous because it added up changes in different parts of the picture. It now counts each area on its own, with a test. Neither version of the trailer goes over the limit.
- **Vertical bars in the light streaks** of the code-made trailer came from a blur with samples too far apart. Fixed in `cinema.js`, with a test that failed before.

The rebuilt preview has 0 faults and 3 intended marks, all the lightning.

A break test before merging found more, each fixed with a test that failed before:

- **The flash check missed a strobe** of one bright frame and two dark (8 to 20 flashes a second). A light that flashed every third frame cancelled itself out. With that fixed, it also caught the lightning in `cinema.js`, which flickered about nine times a second. A strike is two flashes now.
- **A clip shorter than ordered** was accepted when the book was given without `--seconds`. The book now knows the length, and `--seconds` cannot change it.
- **Frames were counted without decoding**, and an uneven frame rate went unseen. Clips are decoded now, and uneven ones refused. Where trimming left a hole in the last frames, the clip counts as ending at the hole.
- **Two clips received at once** could lose one record.
- **The yes could go to a changed brief.** The storyboard page now shows a code, and `approve` asks for it.
- **A long title was measured before it was shrunk**, so it could be unreadable on a phone. Letters the font lacks, bad colors, and titles placed partly outside the picture are refused too.
- **Old prices** could be reserved, **old reports and stills** stayed beside a new film, and **sound that starts late** was moved to the start.
- **A clip trimmed by copying** could play its sound up to a second or so apart from its picture. Both now count from the first picture.
- **A plan could not be priced again** once its first clip was sent. Sent jobs are now left as they are.
- **A film without a sound file** dropped its clips' own sound and reported 0 faults. It is reported now.
- **Red flashing went unseen**, because the flash check looked at a grey picture, where pure red is nearly black.
- **Stripes that swap light and dark** went unseen, because each made-small cell stayed equally bright.
- **Words could be added after the yes.** Titles and spoken lines must now be in the brief; its "also" lists what is not in a beat, such as a name at the end.
- **Code scenes come out with slightly wrong colors** (pure green as 215 of 255). The fault is in V40's renderer and is not fixed here.

## Honest limits

- No viewers have judged a film through `watch` yet. Its thresholds (more than half leave, or a quarter of the film dull to most) are choices, not measurements.
- The brief's rules catch what went wrong before. They cannot tell whether a story is good.
- The spending guard limits what is sent, at the quoted prices. It cannot stop a provider from charging more, or someone who sends a job without asking it. A charge above its price stops the book until the owner approves again (look the other prices up first: they may be wrong too), but that money is already gone: set the provider's own spending cap too, where it has one.
- The approval file records what was typed. It cannot prove who typed it. It covers the film's words: a title or a spoken line must be one or more whole lines of the brief, so put each piece that may stand alone on its own line. Every sign counts: only capitals, the shape of quotation marks and one full stop at the end may differ. What the voice is told to say must be the line's own text. Sounds written as phonemes cannot be compared with the brief; only the listening check hears them. It cannot read words that a code scene draws itself. `cut`, `stills` and the function that renders the scenes ask for it; V40's renderer, called directly, does not.
- The listening check runs one small recogniser. Lines under five words must come back whole; longer ones may have one word in five wrong, but never a critical word or a "not". A "not" added at a line's end is a fault too, unless the next or previous line is close enough to be heard and says it there; when both could be true, it is taken as the neighbour's. It cannot hear whether music is good. No one's opinion of V45's score for the trailer is recorded yet.
- The flash check is a reading of WCAG 2.2's general flash limit on small frames. It reports four flashes inside one second, so a steady light at about three and a half a second or slower passes. It looks at color, at saturated red on its own, and at stripes that swap light and dark, down to about 1/270 of the longer side; WCAG leaves out balanced patterns finer than about 1/300 of the width. It counts what brightens or darkens together. Points that flicker each in their own time, as in fast moving light, are not added up, so have such a shot tested if it will be shown widely. A camera moving along bold stripes can be reported although no single point flashes that often. It is not a certified test.
- On Windows the locks that keep two commands apart do nothing (V40's `ledger.py`): run one command at a time there.
- The clips' own sound is only used in a film with a sound file, and a sound file needs at least one stretch of score.
- Nothing checks generated footage for hands, faces or objects that change.
- `shots.json` prompts have not been sent to a model, and the guard has not yet held a real purchase.
