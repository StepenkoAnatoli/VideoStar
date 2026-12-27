"""What the writer is told at each step. A step sees only what it needs; a reader sees the film and nothing of the plan."""
from __future__ import annotations
import json
from .checks import KINDS, text

VOICE = ("You write very short films. You write the way people talk: short common words, no slogans, no explaining. "
         "You would rather show one true small thing than say a big one. Answer with one JSON object and nothing else.")
READER = "You are an ordinary person, honest and a little impatient. Answer with one JSON object and nothing else."
CHAIRS = {"judge": "You choose films for a festival of adverts and have seen ten thousand.",
          "shop": "You run a small shop and have ninety seconds between two customers.",
          "thumb": "You are seventeen, on your phone, and your thumb is already moving to the next video."}


def _facts(s: dict) -> str:
    keep = {k: s[k] for k in ("name", "one_line", "for_whom", "helps_with", "only_here", "today", "not_yet", "owner_said", "liked", "rejected", "answers") if s.get(k)}
    return "What is known, from the owner. Use nothing about it that is not here.\n" + json.dumps(keep, ensure_ascii=False, indent=1)


def film(script: dict, hide: dict | None = None) -> str:
    """The film as a viewer meets it: seen, heard, read. hide: the one line of it that is left out."""
    words = lambda x: "[ ... ]" if x is hide else text(x)
    out = []
    for b in script["beats"]:
        out.append(f"You see: {b['picture']}")
        out += [f"A voice ({x['by']}) says: “{words(x)}”" if x.get("say") else f"Written {'in the picture' if x['as'] == 'in picture' else 'on the screen'}: “{words(x)}”" for x in b.get("lines") or []]
    return "\n".join(out)


def understand(request: str, s: dict) -> str:
    return f"""{_facts(s)}

The owner asked: "{request}"

Say what he wants before anyone has an idea. A film about how the thing is built, when he asked about what it does for people, is a wrong film.
Words such as "beautiful" say how the film should look; they are not its subject.
JSON: {{"said_back": "one sentence he would answer with 'yes, exactly'", "what": "what it is, in words a shop owner uses", "who": "one person it is for",
"better": "what is different for them afterwards", "why_care": "why anyone would want that today", "feel": "the one feeling to leave with",
"must_get": ["two to four plain statements a stranger must be able to make after the film, such as 'It is an AI.'"],
"not_about": ["subjects that would lose the plot"], "question": "the one question without whose answer the film would be wrong, or null"}}"""


def truths(u: dict, s: dict) -> str:
    return f"""{_facts(s)}

The film: {u["said_back"]}
Find 10 true moments in the life of {u["who"]}. A moment has a time, a place and something in the hand. Not "paperwork is stressful" but
"answering a customer with one thumb while the kettle boils". Look for what they do and would not say in a meeting: small, a little funny or a little sad,
instantly recognised by anyone who has done it. At least three must be about wanting something, not suffering.
JSON: {{"truths": [{{"moment": "...", "feels": "one or two words"}}]}}"""


def idea(kind: str, u: dict, moments: list[dict], s: dict) -> str:
    return f"""{_facts(s)}

The film: {u["said_back"]}
It loses the plot if it is about: {", ".join(u.get("not_about") or ["anything else"])}

Moments you may start from:
{chr(10).join(f"- {x['moment']} ({x['feels']})" for x in moments)}

Give one idea of this kind and no other. {kind}: {KINDS[kind]}.
A stranger can retell it in one sentence. It is built on one thing (the device). Something turns, and the product is what turns it. The first picture makes
people ask a question. The owner's own sentence is the task, not the idea: do not hand it back. Do not play safe.
JSON: {{"name": "two or three words", "idea": "one or two sentences", "device": "the one thing it is built on", "first_picture": "what is seen in second one",
"turn": "what changes, and what the product does to change it", "product_does": "one verb and its object", "without_it": false}}
without_it: would the story still work without the product? If yes, find another idea."""


def piles(xs: list[dict]) -> str:
    return f"""Ideas for short films:

{chr(10).join(f"{i}. {x['idea']}" for i, x in enumerate(xs, 1))}

Put them into piles. Two are in one pile if you would say "that is the same film". Most may well stand alone.
JSON: {{"piles": [[1], [2, 5]]}}, every number exactly once."""


def pick(chair: str, u: dict, xs: list[dict]) -> str:
    return f"""{CHAIRS[chair]} The films must all say this: {u["said_back"]}

{chr(10).join(f"{i}. {x['idea']} It opens on: {x['first_picture']} Then: {x['turn']}" for i, x in enumerate(xs, 1))}

Pick the three you would still remember tomorrow, best first. For each: why, and its weakest point.
JSON: {{"picks": [{{"number": 1, "why": "...", "weak": "..."}}]}}"""


def write(u: dict, x: dict, s: dict, length: float, look: str) -> str:
    frames = ", ".join(s.get("frames") or ["we're building", "in the making", "soon"])
    return f"""{_facts(s)}

The film: {u["said_back"]} A stranger must be able to say: {" ".join(u["must_get"])} Feeling at the end: {u.get("feel", "")}
The idea: {x["idea"]}
Built on: {x["device"]}
It opens on: {x["first_picture"]}
The turn: {x["turn"]}
Weak points to solve: {" ".join(x.get("weak") or ["none named"])}

Write it in full, {length:g} seconds, 4 to 7 beats. {look}
- Something strange or at stake is seen in the first second.
- Words are for what the picture cannot say. If the picture tells it, cut the line. About one spoken word a second at most, and one beat with none.
- Names, numbers, days and things you can hold, never headings: not "bills" but "the clay man wants 920 by Friday".
- What the product does is seen being done, once, exactly.
- The owner's own sentence may stand once under the name, shown and not spoken.
- The last thing heard is what they repeat. It is about them, not about the product being great.
{f"- It cannot do this yet: {'; '.join(s['not_yet'])}. Say so with pride, in the same sentence as the claim ({frames}), and put a small label on the picture where it is seen working." if s.get("not_yet") else ""}
JSON: {{"title": "...", "intent": "vision", "audience": "...", "feeling": "...", "takeaway": "...", "length_s": {length:g},
"beats": [{{"id": "short-name", "seconds": 3, "hook_s": 0.5, "who": "who is seen", "picture": "one clear picture that can be painted",
"lines": [{{"say": "...", "by": "narrator or who"}}, {{"show": "...", "as": "title, label or in picture"}}], "sound": "what is heard",
"change": "what is different after this beat", "feeling": "one word", "turn": false}}]}}
hook_s only in the first beat; exactly one beat, not the first or last, has "turn": true."""


def read(script: dict) -> str:
    return f"""You just saw this short film once. You know nothing else about it.

{film(script)}

JSON: {{"about": "what the film is about, one sentence", "sells": "what is offered, and to whom", "today": "what the thing can already do today, or 'nothing yet'",
"best": "the line or moment you would remember, or null", "flat": ["lines you would not miss, word for word"], "unclear": ["what you did not get"],
"insulting": ["lines that make the thing or the viewer smaller"], "swap": ["other companies that could put their name on this film without changing a word"],
"send": "would you send it to a friend: yes or no"}}"""


def got(statements: list[str], r: dict) -> str:
    return f"""Somebody saw a film and said: "{r["about"]}" It offers: "{r["sells"]}" What it can do today: "{r.get("today", "")}"

For each statement: does what they said agree with it?
{chr(10).join(f"{i}. {x}" for i, x in enumerate(statements, 1))}
JSON: {{"agree": [true, false]}}, one for each statement, in order."""


def mend(script: dict, problems: list[str]) -> str:
    return "This is your script:\n" + json.dumps(script, ensure_ascii=False, indent=1) + "\n\nIt has these problems:\n" + "\n".join(f"- {p}" for p in problems) + """

Rewrite it once. Mend these and keep what works; do not make it safer or vaguer. A flat line is better cut than polished. Send the whole JSON object."""


def better(a: dict, b: dict) -> str:
    return f"""Two short films.

ONE
{film(a)}

TWO
{film(b)}

Which would you rather watch? JSON: {{"better": "ONE", "TWO" or "same", "because": "..."}}"""


def ten(script: dict, line: str, what: str, s: dict) -> str:
    return f"""{film(script)}

Write ten other versions of this line, {what}: “{line}”
At least three of five words or fewer, one that is a question, one with a number or a name in it. None may use this sentence: {s["one_line"]}
JSON: {{"lines": ["..."]}}"""


def choose(script: dict, line: dict, options: list[str]) -> str:
    """line: the entry of the script itself, for the same words may stand elsewhere too."""
    return f"""{film(script, line)}

One line is missing. Which of these would you still say to someone tomorrow, and which could any company say?
{chr(10).join(f"{i}. {x}" for i, x in enumerate(options, 1))}
JSON: {{"best": 1, "any_company": [2, 3]}}"""
