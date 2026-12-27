# The script writer

From one sentence of the owner to three finished scripts to choose from, before anything is drawn.

It exists because two films were well made and wrongly written. The first was about how the product is built; the
owner had asked what it does for people. The second handed his own sentence back to him as its last line.

## How it works

| Step | Who | What comes out |
|---|---|---|
| Understand | writer | The request said back in one sentence; two to four statements a stranger must be able to make afterwards; at most one question for the owner |
| True moments | writer | Ten moments with a time, a place and something in the hand |
| Ideas | writer, one request for each of eleven kinds | One idea of each kind; none sees another |
| Piles, picks | reader | Which ideas are "the same film"; three chairs (festival judge, shop owner, seventeen-year-old) pick; two places by votes, the third for an idea one chair loved and another left out |
| Script | writer | Beats; every line is spoken (`say`) or written (`show`) |
| Checks | code | Faults, which stop a script: a line the owner refused, his own sentence spoken back, a claim the product cannot keep yet, no name, no turn, too many words at once, a number a voice can only guess at (3/4, No. 5, 30s). Notes: stock phrases, a title that repeats the voice, nothing specific |
| A stranger | reader | Meets the film as seen and heard, never the plan. Says what it is about, what it offers, what is flat, who else could use it. A second question compares that with what had to come across |
| Mend | writer, once | Kept only if the stranger gets more of it, or prefers it. A tie keeps the first |
| Two lines | writer, then reader | Ten versions of the line at the turn and of the last line, chosen blind |
| The page | code | Three scripts for a phone, and the other ideas in a sentence each |

What is known about a product is a file in `subjects/`: the owner's words, what is true today and what is not yet, what
he liked, and each line he refused with his reason (what else he did not like may stand there in plain words). This repository is public: keep plans and private words in a file of your
own elsewhere and give the writer its path; `subjects/aidal.json` holds only what the films themselves say. Every answer is kept, so a stopped run goes on where it stopped.

## Run

```bash
cd versions/V46
python -m unittest tests.test_writer -v
python -m writer writer/subjects/aidal.json "It helps managing the business. Something beautiful." work/aidal --seconds 25
```

Without more, both the writer and the reader are "by hand": each question appears as a file, any chat can answer it, and
the command is run again. `--brain` and `--reader` take `NAME@URL` of any OpenAI-compatible server instead. One on this
machine costs nothing:

```bash
llama-server -m Qwen3-4B-Q4_K_M.gguf --port 8099 -c 8192 --jinja --reasoning-budget 0
python -m writer writer/subjects/aidal.json "..." work/aidal --reader qwen3-4b@http://localhost:8099/v1
python -m writer.bench writer/subjects/aidal.json writer/bench/*.json --reader qwen3-4b@http://localhost:8099/v1
```

`bench/` holds two scripts whose verdict from the owner is known. A reader is worth using if it finds what is wrong with them.

## What was seen, and what was not

- Qwen3-4B, on a processor, read five scripts once each: the two in `bench/` and three new ones for Aidal
  (`aidal_ideas/`). It told apart what a film is about: "the journey of a digital entity" for the refused one, "a tool" and
  not an AI for the second, an AI for small business owners for all three new ones.
- Its other answers did not tell the scripts apart. It named most lines as ones it would not miss in every script, and
  Google or Microsoft as companies that could use every script. Twice it also said that a statement was missing which its
  own summary contained. With a reader this small, trust "about" and "sells", and read "flat" and "swap" as noise.
- No model has yet run the whole room by itself. The steps were answered by a chat, up to the first scripts, with an
  earlier form of the questions; the three new scripts were written by a chat and a reviewer outside the room.
- The claim check knows a list of verbs in English. It can miss a claim said another way.
- Nobody hears a script at speed before pictures are made. That read is the next thing to build.
- A script that passes everything can still be dull. The owner decides.
