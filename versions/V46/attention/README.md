# Attention rules

Twenty-four rules for a short film that a stranger might keep watching, as code. The same `rules.json`
drives three commands, so the advice and the checks cannot drift apart. It works on any film, not only V46's comic.

```bash
cd versions/V46
python -m attention notes hook                 # what to tell the director model: hook, shots, sound, editing or posting
python -m attention plan SHEET.json            # check the shot list before anything is drawn
python -m attention film FILM.mp4 --cues SHEET.json --stems DIR     # check the finished film; both options may be left out
python -m unittest tests.test_attention -v     # about a minute
```

`--out REPORT.md` also saves the report. Exit code 1 means faults, 2 a wrong command or file. Needs what V45 needs
(`requirements.txt`) and FFmpeg. In Python: `notes.notes(step)`, `plan.check(sheet)`, `measure.film(path, sheet, stems)`.

## What is evidence and what is a guess

**No rule here is proven to lower skipping in a feed.** Each rule carries its evidence in `rules.json`.

- **From standards or platform documents:** hits in step with the picture (R16), no flashing (R21), delivery (R20; the
  loudness figure is a convention), posting record (R22), and in R08 the reading speed, seconds, lines and contrast.
- **One sound study behind the number:** speech over music and ambience (R12, 22 listeners); silence up to 3 s (R17).
- **The idea has support, the number is our guess:** all rules printed with *guess*. Change the number in `limits`; the
  note, the printed limit and the verdict follow. Tune them only from our own retention curves (R23: about 200 views a version).
- **Craft only:** quiet before loud (R18), every shot states its job (R19).
- R24 (titles repeat the voice) is not one of the 23 reviewed rules. It comes from the editing report, rule 16.
- There is no rule on cutting speed: no study held up. The report prints the cuts as a fact.

## The sheet

One JSON file: the shot list before the film, the cue sheet after it. Times are film seconds; a box is
`[x, y, width, height]` in shares of the frame. An unknown field is an error, and so is a value its field
cannot hold or a time after the film's end.

| Field | Holds |
|---|---|
| `premise` | `{"text", "by"}`: who is there and what is wrong, and when that is clear |
| `questions`, `payoff`, `peak` | `[{"q", "open", "close"}]`; the seconds of the answer and of the strongest beat. `close` comes after `open`, or is null: it stays open to the end |
| `shots` | `id`, `from` and `to` (or `seconds`), `job` (attention, information, emotion), `viewer_now`, `look_at` (words, a box, or `{"what", "box"}`), `joins_by` (therefore, but, meanwhile), `new` (words, or `[{"at", "what"}]`: film seconds inside this shot), `cut` (continue, new), `face` (box, or null) |
| `lines` | `id`, `text`, `from`, `to`, `key` (true for the line that matters most), `face` |
| `texts` | `text`, `from`, `to`, `kind` (caption, title), `line`, `lines`, `box`, `color`, `large` |
| `sounds` | `id`, `at`, `job`, `viewer_now`, `hit` (true), `picture_at` (when it is seen; null: never) |
| `exceptions` | `[{"rule", "why", "from", "to"}]`: a rule broken on purpose. R19, R21 and R22 have none |
| `posting` | `{"ai_label": {platform: true or false}, "recordings": [{"url", "author", "licence", "date"}]}` |
| `size`, `loud_at` | another frame size, if the client asks for one; the hit meant to be the biggest |

A plan must fill `job`, `viewer_now`, `look_at` and `joins_by` for every shot. A sound must fill the first two; it takes
the others from the shot it sounds in. Stems are `voice.wav`, `music.wav`, `ambience.wav` and `effects.wav`, as loud as
in the mix. `python -m comic sound` and `check` write stems and sheet for a comic film.

## What it cannot do

- **Needs people or a model that looks:** whether a stranger gets the premise (R01), whether the ending is guessed (R10),
  whether a shot could go (R19), views (R23). Always listed as not checked.
- **No measure yet:** whether the ambience changes at a `new` cut (R15); new action, other than text, at the frame's
  edge after a cut (R13); whether a new fact falls in total silence (R17).
- It believes the sheet: boxes, faces, jobs and `picture_at` are not recognised in the picture. It checks only that
  something changes at `picture_at`, that hits are heard on time, and that captions are really there where it measures contrast.
- Without a sheet, cuts are found from the picture. On our two vertical films it found every real cut, and also took an
  impact frame for one. Without the effects stem a plot sound can fail R11 but never pass it.
- Flashes: V45's reading of WCAG on small frames, not a certified test.
