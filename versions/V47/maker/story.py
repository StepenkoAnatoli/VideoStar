"""Three stories from the owner's one sentence, for a film that sells nothing. (A film about a product, with a subject
file, is written by V46's writer, which asks what the thing does and for whom.)

    his sentence -> three different stories, as plain scripts -> code checks them -> a stranger reads each one
    -> what was not clear is written once more -> one page for the owner, who chooses by number

What the rules ask for is what his remarks on the earlier films asked for: it is about what he said and nothing else, no
line explains what the picture shows, and it has a turn and an ending that somebody would tell a friend."""
from __future__ import annotations
import html
import json
import os
from . import board

KINDS = {"inside": "in the middle of it: we stand beside those it is about", "bystander": "one ordinary person whom it touches, and what that person does",
         "aftermath": "it is over, or begins, at a moment nobody expects, and we see what it left"}
PICTURES, PEOPLE = (5, 12), 3
SLOW = 2.3                                          # spoken words a second, with the pauses of a film

WRITE = """The owner of a small film studio wants a short film and said only this:

{request}

If a word in it is a slip, take what he clearly means, and say it in "said_back". Write three stories for a vertical film of about {seconds:g} seconds. Each is about exactly what he said: somebody who sees it without a word from you must be able to say his sentence back.

THE THREE ARE DIFFERENT FILMS
{kinds}

A STORY
- Somebody wants something, and something stands in the way. Things get worse. Then one thing happens that changes what we thought, late but not last. The last line gives the first one another meaning.
- Name the pictures so that they can be painted: who, where, what is in the hands, which light. Big, simple, strange pictures. An idea nobody can photograph (a machine, a market, a fear) becomes something with a body.
- Nobody can walk, turn or fight inside a picture: show the moment before the blow, the blow, and what it left.
- Say little. A line is at most nine words, and never says what the picture shows already. Nobody explains, nobody teaches, nobody sums up, and nobody talks to the viewer or belittles him.
- At most {people} who speak, the narrator among them. No real person, company or product, and no figure, name or world from a film, book or game: invent your own.
- No blood, no cruelty that is there for its own sake.

A SCRIPT is plain text, one thing on each line:
(what we see, in brackets, a line of its own)
NAME: what NAME says
what the narrator says, with no name before it
SHOW: words written on the screen
It begins with something we see, has {least} to {most} lines in brackets, about {words} spoken words in all, and ends with SHOW: and the title. Numbers are written in words.

Answer with one JSON object:
{{"said_back": "what he wants, in one sentence", "stories": [{{"kind": "inside", "title": "...", "idea": "the film in one sentence, with its turn", "script": "..."}}, {{"kind": "bystander", ...}}, {{"kind": "aftermath", ...}}]}}"""

READ = """Somebody shows you the script of a very short film. Words in brackets are seen, the others are heard or written on the screen. You know nothing else about it.

{script}

Answer with one JSON object:
{{"about": "what the film is about, in one sentence of your own", "turn": "the moment that changes everything, or an empty text if there is none", "best": "the line or the picture you will remember, or an empty text",
"unclear": ["what you did not understand"], "said_twice": ["a line that only says what we see already"], "belittling": ["a line that lectures or belittles the viewer"], "known": ["a real person, company or product, or a figure or a world you know from elsewhere"]}}"""

SAME = """The owner asked for a film with these words:
{request}
Somebody who knew nothing saw the film and said it is about this:
{about}
Is that the film he asked for? Something may have been invented around it, but what he named must be the heart of it. Answer with one JSON object: {{"same": true or false, "why": "one sentence"}}"""

MEND = """This is the script of a film of about {seconds:g} seconds. The owner asked for: {request}

{script}

Somebody who saw it for the first time found this:
{faults}

Write the script again so that this is gone. Keep what works, the title and the form (brackets for what we see, NAME: for who speaks, SHOW: for what is written), and make it no longer. Do not explain anything in a line: a clearer picture is better.
Answer with one JSON object: {{"script": "..."}}"""


def seconds(lines: list[dict]) -> float:
    """About how long a script is as a film."""
    said = [x for x in lines if "say" in x]
    return sum(len(board.tokens(x["say"])) for x in said) / SLOW + .5 * len(said) + 1.8 * _alone(lines) + 2.5


def _alone(lines: list[dict]) -> int:
    """Pictures with no words of their own."""
    kinds = ["see" in x for x in lines]
    return sum(a and b for a, b in zip(kinds, kinds[1:] + [True]))


def faults(text, limit: float, letters) -> list[str]:
    """What stops a script before anybody reads it. letters(lines) raises ValueError for what cannot be said or written."""
    if not isinstance(text, str) or not text.strip():
        return ["the script is missing"]
    try:
        lines = board.lines_of(text)
        letters(lines)
    except ValueError as e:
        return [str(e)]
    out, seen = [], sum("see" in x for x in lines)
    if "see" not in lines[0]:
        out.append("begin with something we see, in brackets")
    if not PICTURES[0] <= seen <= PICTURES[1]:
        out.append(f"{seen} lines in brackets: it needs {PICTURES[0]} to {PICTURES[1]}")
    if "show" not in lines[-1]:
        out.append("end with SHOW: and the title")
    if not any("say" in x for x in lines):
        out.append("nobody says a word")
    who = list(dict.fromkeys(x["by"] for x in lines if "say" in x))
    if len(who) > PEOPLE:
        out.append(f"{len(who)} speak ({', '.join(who)}): {PEOPLE} at most")
    out += [f"too long to say in one breath, make it two lines or shorter: {x['say']}" for x in lines if "say" in x and max(len(board.tokens(s)) for s in _sentences(x["say"])) > 12]
    if (s := seconds(lines)) > 1.3 * limit:
        out.append(f"it takes about {s:.0f} seconds, and he wants {limit:g}: say less")
    return out


def _sentences(text: str) -> list[str]:
    out = [""]
    for c in text:
        out[-1] += c
        if c in ".!?…":
            out.append("")
    return out


class Room:
    """ask(who, tag, text, check) -> dict asks one of "brain" and "eyes" and keeps the answer."""
    def __init__(self, request: str, limit: float, ask, letters):
        self.request, self.limit, self.ask, self.letters = request, limit, ask, letters

    def _write(self) -> dict:
        def check(a):
            xs = a.get("stories")
            if not isinstance(a.get("said_back"), str) or not a["said_back"].strip() or not isinstance(xs, list) or [x.get("kind") if isinstance(x, dict) else 0 for x in xs] != list(KINDS):
                return [f'"said_back" is a sentence, and "stories" are three, of these kinds in this order: {", ".join(KINDS)}']
            bad = [f"{x['kind']}: {k} is missing" for x in xs for k in ("title", "idea") if not isinstance(x.get(k), str) or not x[k].strip()]
            return bad or [f"{x['kind']}: {f}" for x in xs for f in faults(x.get("script"), self.limit, self.letters)]
        return self.ask("brain", "story", WRITE.format(request=self.request, seconds=self.limit, kinds="\n".join(f"- {k}: {v}" for k, v in KINDS.items()), people=PEOPLE, least=PICTURES[0], most=PICTURES[1],
                                                       words=round((self.limit - 9) * 2)), check)

    def _read(self, tag: str, script: str) -> tuple[dict, list[str]]:
        """What a stranger got from it, and what is wrong with it."""
        lists = ("unclear", "said_twice", "belittling", "known")
        r = self.ask("eyes", tag, READ.format(script=script), lambda a: [f"{k} must be in words" for k in ("about", "turn", "best") if not isinstance(a.get(k), str)] + [f"{k} must be a list" for k in lists if not isinstance(a.get(k), list)])
        same = self.ask("eyes", tag + "-same", SAME.format(request=self.request, about=r["about"]), lambda a: [] if type(a.get("same")) is bool else ["same must be true or false"])
        out = [] if same["same"] else [f"He said it is about: {r['about']} That is not what was asked for: {same.get('why', '')}".strip()]
        out += ["nothing in it changes what he thought"] if not r["turn"].strip() else []
        out += ["he will remember nothing of it"] if not r["best"].strip() else []
        for k, words in zip(lists, ("he did not understand", "this line only says what we see already", "this belittles whoever sees it", "this is known from elsewhere, invent something else")):
            out += [f"{words}: {x}" for x in r[k]]
        return r, out

    def run(self) -> tuple[str, list[dict]]:
        a, out = self._write(), []
        for x in a["stories"]:
            tag, script = "story-" + x["kind"], x["script"]
            r, bad = self._read(tag + "-read", script)
            if bad:
                new = self.ask("brain", tag + "-again", MEND.format(seconds=self.limit, request=self.request, script=script, faults="\n".join(f"- {b}" for b in bad)), lambda a: faults(a.get("script"), self.limit, self.letters))["script"]
                r2, bad2 = self._read(tag + "-read-again", new)
                if len(bad2) < len(bad):                    # writing again also makes flat: a tie keeps the first
                    script, r, bad = new, r2, bad2
            out.append({"kind": x["kind"], "title": x["title"], "idea": x["idea"], "text": script, "about": r["about"], "notes": bad})
        return a["said_back"], out


def page(said_back: str, stories: list[dict]) -> str:
    """The three stories on one phone page: what is said large, what is seen small."""
    e, cards = lambda v: html.escape(str(v), quote=True), []
    for i, s in enumerate(stories, 1):
        rows = "".join(f'<p class="p">{e(x["see"])}</p>' if "see" in x else f'<p class="t">{e(x["show"])}</p>' if "show" in x else f'<p class="w">{"" if x["by"] == "narrator" else "<span>" + e(x["by"]) + "</span> "}{e(x["say"])}</p>' for x in board.lines_of(s["text"]))
        notes = "".join(f'<p class="r">Still open: {e(n)}</p>' for n in s["notes"])
        cards.append(f'<section><h2>{i}. {e(s["title"])}</h2><p class="p">{e(s["idea"])}</p>{rows}<p class="r">A stranger said it is about: “{e(s["about"])}”</p>{notes}</section>')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Three stories</title><style>
:root{{color-scheme:light dark;--i:#1b1d20;--d:#62676f;--p:#faf8f4;--h:#a8480f}}@media(prefers-color-scheme:dark){{:root{{--i:#f1ede6;--d:#a49d92;--p:#16140f;--h:#ffb070}}}}
body{{margin:0;background:var(--p);color:var(--i);font:17px/1.45 system-ui,sans-serif}}main{{max-width:40rem;margin:auto;padding:1.25rem}}h1{{font-size:1.3rem}}h2{{font-size:1.5rem;margin:0}}
section{{border-top:3px solid var(--i);padding:1rem 0 2rem}}p{{margin:.35rem 0}}.w{{font-size:1.25rem;font-weight:650}}.t{{font-weight:650;color:var(--h)}}.p,.r,span{{color:var(--d);font-weight:400}}.r,span{{font-size:.92rem}}</style></head><body><main>
<h1>{e(said_back)}</h1><p class="r">Large: spoken. Small: what we see. Say a number, or what is wrong.</p>{"".join(cards)}</main></body></html>
"""


def save(folder: str, said_back: str, stories: list[dict], publish) -> None:
    for i, s in enumerate(stories, 1):
        publish(os.path.join(folder, f"script-{i}.json"), json.dumps(s, ensure_ascii=False, indent=1) + "\n")
    publish(os.path.join(folder, "page.html"), page(said_back, stories))
