"""Words and shots: the owner's script as numbered lines, the shot list, what is wrong with it, and the prompt
each picture is painted from.

A shot list may not lose, add, move or change a line. The rules on sizes and angles come from the director's
review of the first painted film, which stayed at one distance for thirteen seconds and showed no face close.
"""
from __future__ import annotations
import re
from director import score
from .shoot import NEAR

SIZES = {"insert": "Extreme close-up of the object, which fills most of the picture",
         "close": "Close-up: the face is large and fills about half of the height of the picture, only the head and the shoulders are visible",
         "medium": "Medium shot from the waist up",
         "full": "Full shot: the whole body from head to feet, with a little room around it",
         "wide": "Very wide shot: the people are small, the place is large around them"}
ANGLES = {"front": "seen from the front", "three-quarter": "seen from a three-quarter angle", "side": "seen in profile, exactly from the side",
          "behind": "seen from behind, over the shoulder", "low": "seen from low down, the camera looks up", "high": "seen from high above, the camera looks down"}
MOVES = ("push", "pull", "left", "right", "rise", "still")
LIGHTS = {"morning": "soft morning sunlight", "warm": "warm golden light", "cold": "cold blue-grey light, dark and heavy", "night": "night, one small cool light, deep shadows",
          "day": "bright natural daylight"}
VOICES = ("narrator", "man", "older man", "young man", "woman", "calm woman", "young woman")
MUSIC = tuple(score.MOODS)
EFFECTS = {"sparks": "glowing sparks fly up", "smoke": "smoke drifts by", "lightning": "the bright places flash", "burn": "the lights in the picture flicker like fire", "shake": "the camera shakes at the start, after a blow",
           "black": "the picture goes black and only the written line is left"}
SOUNDS = {"thunder": "a thunderclap", "clang": "iron on iron", "thoom": "one deep blow", "fwoom": "a fire that flares up", "krrk": "heavy stone grinds", "whoosh": "something swings past"}
WORDS_A_SECOND = 2.5
LONG_S = 4.5                                        # a longer shot needs something new inside it
CLEAN = "No text, no letters, no signs, no watermark."


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text)


# ---- the script as numbered lines
def _whole(t: str) -> bool:
    """One pair of brackets holds all of it."""
    depth = 0
    for i, c in enumerate(t):
        depth += (c in "([") - (c in ")]")
        if depth == 0:
            return i == len(t) - 1 and i > 0
    return False


def _spoken(t: str, by: str) -> list[dict]:
    """The words of a line, and the directions before or after them. Brackets with anything after them, a full stop
    too, are a part of the sentence."""
    before, after = [], []
    while m := re.match(r"(\([^()]*\)|\[[^\[\]]*\])\s*(?=\S)", t):
        before.append({"see": m[1][1:-1].strip()})
        t = t[m.end():]
    while m := re.search(r"(?<=\S)\s+(\([^()]*\)|\[[^\[\]]*\])$", t):
        after.insert(0, {"see": m[1][1:-1].strip()})
        t = t[:m.start()]
    return [*before, {"say": t, "by": by}, *after]


def lines_of(text: str) -> list[dict]:
    """The owner's own script, one line each, unchanged. "NAME: words" is spoken by NAME, "SHOW: words" is written on
    the screen, (words in brackets) say what is seen, and anything else is the narrator's. A line of signs only, such
    as ---, parts the script and is nobody's line."""
    out = []
    for raw in text.splitlines():
        t = raw.strip()
        if not tokens(t):
            continue
        m = re.match(r"^([^\W\d_][\w .'’-]{0,28}):\s+(\S.*)$", t)
        if _whole(t):
            xs = [{"see": t[1:-1].strip()}]
        elif m and m[1].strip().lower() in ("show", "title", "text", "on screen"):
            xs = [{"show": m[2]}]
        elif m and len(m[1].split()) <= 3 and all(w[0].isupper() for w in m[1].split()):       # "It was late: too late" is a sentence
            xs = _spoken(m[2], m[1].strip())
        else:
            xs = _spoken(t, "narrator")
        for x in xs:
            if not tokens(words(x)):
                raise ValueError(f"there are no words to say or show in this line: {t}. Put it in brackets if it is something we see")
            out.append({"id": f"L{len(out) + 1}", **x})
    if not out:
        raise ValueError("the script is empty")
    return out


def lines_from(script: dict) -> list[dict]:
    """The lines of a script by the writer (V46). Its pictures stay with the beat they belong to, as what is seen."""
    out = []
    for b in script["beats"]:
        out.append({"see": b["picture"]})
        for x in b.get("lines") or []:
            out.append({"say": x["say"].strip(), "by": x.get("by") or "narrator"} if x.get("say") else {"show": x["show"].strip()})
    return [{"id": f"L{i}", **x} for i, x in enumerate(out, 1)]


def told(lines: list[dict]) -> str:
    """How each line was read, for whoever typed the script."""
    return "\n".join(f"{x['id']} " + (f"{x['by']} says: {x['say']}" if "say" in x else f"on the screen: {x['show']}" if "show" in x else f"we see: {x['see']}") for x in lines)


def words(line: dict) -> str:
    return line.get("say") or line.get("show") or line.get("see") or ""


# ---- the shot list
def guess_s(shot: dict, by_id: dict) -> float:
    """How long a shot will be, before anything is spoken."""
    said = sum(len(tokens(by_id[i]["say"])) / WORDS_A_SECOND + .35 for i in shot["lines"] if "say" in by_id.get(i, {}))
    read = sum(max(1.6, len(tokens(by_id[i]["show"])) / 3.0) for i in shot["lines"] if "show" in by_id.get(i, {}))
    return max(1.8, said + .5, read + .6) + float(shot.get("hold", 0))


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def faults(b, lines: list[dict]) -> list[str]:
    """What stops a shot list. Everything here can be mended before a picture is painted."""
    if not isinstance(b, dict) or not isinstance(b.get("shots"), list) or not b["shots"] or not all(isinstance(s, dict) for s in b["shots"]):
        return ["a shot list is an object with a list of shots"]
    errs, by_id = [], {x["id"]: x for x in lines}
    people = b.get("people")
    if not isinstance(people, dict) or not all(_text(k) and _text(v) for k, v in people.items()):
        return ['people must be {"id": "how this person looks: age, hair, face, clothes"}, or {}']
    errs += [f"{p}: describe the face, the hair and the clothes in at least 12 words, or the person changes from picture to picture" for p, v in people.items() if len(tokens(v)) < 12]
    errs += [f"{p}: a person's id is a part of a file name, so it has no / in it" for p in people if "/" in p]
    errs += [f"{k} is required, in words" for k in ("place", "style") if not _text(b.get(k))]
    voices = b.get("voices", {})
    who = dict.fromkeys(x["by"] for x in lines if "say" in x)
    if not isinstance(voices, dict) or any(v not in VOICES for v in voices.values()):
        errs.append(f"voices must give each speaker one of: {', '.join(VOICES)}")
    else:
        errs += [f"voices: {w} speaks and has no voice" for w in who if w not in voices and w.lower() != "narrator"]
    seen, shots = [], b["shots"]
    files = {f"person-{p}" for p in people} | {f"given-{x}" for x in [*people, *(s.get("id") for s in shots)]}
    for i, s in enumerate(shots, 1):
        n = s.get("id") if isinstance(s.get("id"), str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,20}", s["id"]) else None
        if not n:
            errs.append(f"shot {i}: id must be short, in lower-case letters, digits, - or _")
            n = f"shot {i}"
        elif n in files:
            errs.append(f"{n}: another picture has this file name: give the shot another id")
        elif n in [x.get("id") for x in shots[:i - 1]]:
            errs.append(f"{n}: used twice")
        if not isinstance(s.get("lines"), list) or not all(isinstance(x, str) for x in s["lines"]):
            errs.append(f"{n}: lines is a list of line ids, or []")
            continue
        seen += s["lines"]
        for k, allowed in (("size", SIZES), ("angle", ANGLES), ("move", MOVES), ("light", LIGHTS), ("music", MUSIC)):
            if s.get(k) not in tuple(allowed):
                errs.append(f"{n}: {k} must be one of {', '.join(allowed)}")
        if not isinstance(s.get("who"), list) or any(not isinstance(p, str) or p not in people for p in s["who"]):
            errs.append(f"{n}: who lists the people in the picture, each one from people, or []")
        if s.get("same_as") is not None:
            if s["same_as"] not in [x.get("id") for x in shots[:i - 1] if x.get("same_as") is None]:
                errs.append(f"{n}: same_as names an earlier shot with a painting of its own")
        elif not _text(s.get("picture")) or len(tokens(s["picture"])) < 8:
            errs.append(f"{n}: picture says what is seen, in one or two full sentences")
        if not isinstance(s.get("hold", 0), (int, float)) or isinstance(s.get("hold"), bool) or not 0 <= s.get("hold", 0) <= 3:
            errs.append(f"{n}: hold is 0 to 3 extra seconds")
        errs += [f"{n}: {k} is in words, or is left out" for k in ("where", "edit", "from") if k in s and not _text(s[k])]
        if "seed" in s and (type(s["seed"]) is not int or s["seed"] < 0):
            errs.append(f"{n}: seed is a whole number")
        for k, allowed in (("effects", EFFECTS), ("sounds", SOUNDS)):
            if not isinstance(s.get(k, []), list) or any(not isinstance(x, str) or x not in allowed for x in s.get(k, [])):
                errs.append(f"{n}: {k} is a list of these words, or is left out: {', '.join(allowed)}")
        extra = set(s) - {"where", "edit", "from", "effects", "sounds", "id", "lines", "picture", "size", "angle", "who", "move", "light", "music", "hold", "same_as", "new", "seed"}
        errs += [f"{n}: unknown field {k!r}" for k in sorted(extra)]
    errs += [f"a person and a shot are both called {s['id']}: give one another id" for s in shots if isinstance(s.get("id"), str) and s["id"] in people]
    want = [x["id"] for x in lines]
    errs += [f"line {i} is in no shot: {words(by_id[i])!r}" for i in want if i not in seen]
    errs += [f"{i!r} is not a line of the script" for i in dict.fromkeys(seen) if i not in by_id]
    if not errs and seen != want:
        errs.append("the lines are not in the order of the script, or one is used twice")
    if errs:
        return errs
    # what the director's review asks for
    for a, c in zip(shots, shots[1:]):
        if _alike(a, c) and a.get("same_as") is None and c.get("same_as") is None:
            errs.append(f"{c['id']}: the same size and angle as {a['id']} before it: change one, or the cut looks like a mistake")
    for s in shots:
        t = guess_s(s, by_id)
        if t > LONG_S and not _text(s.get("new")):
            errs.append(f"{s['id']}: about {t:.1f} s in one picture: split it, or say in \"new\" what changes there (the camera then jumps closer at the next line)")
    return errs


def style(b: dict, lines: list[dict]) -> list[str]:
    """What the director's review asks of a new list. What the owner asks for goes before it."""
    shots, errs, spoken = b["shots"], [], {x["id"]: "see" not in x for x in lines}
    if any(s["who"] for s in shots) and not any(s["size"] == "close" and s["who"] for s in shots):
        errs.append("no face is seen close: one shot of a person must be close")
    if len([s for s in shots if s.get("same_as") is None]) > 3 and shots[0]["size"] == "wide" and not any(spoken[i] for i in shots[0]["lines"]):
        errs.append(f"{shots[0]['id']}: a wide, silent first shot loses people: begin close, or with words")
    errs += [f"{c['id']}: the same size and angle as {a['id']} before it: change one, or the cut looks like a mistake"
             for a, c in zip(shots, shots[1:]) if _alike(a, c) and not (a.get("same_as") is None and c.get("same_as") is None)]       # of two paintings that is a fault
    return errs


def _reach(size: str) -> list[str]:
    """The sizes the camera can get out of a painting of this size: it only comes closer, and to about half of it."""
    return [z for z in SIZES if 1 <= NEAR[z] / NEAR[size] <= 2]


def reused(b: dict) -> dict[tuple[str, str], str]:
    """What a shot wants of an earlier shot's painting that the camera cannot get out of it, by the shot and by what it
    is. Asked of a new list, and not of one that a film is made from already."""
    errs = {}
    for s in (s for s in b["shots"] if s.get("same_as") is not None):
        p, n = painting(b, s), f"{s['id']} uses the painting of {s['same_as']}"
        if s["angle"] != p["angle"]:
            errs[s["id"], "angle"] = f"{n}, so its angle is {p['angle']} too: for another angle give it a picture of its own"
        if s["size"] not in _reach(p["size"]):
            errs[s["id"], "size"] = f"{n}, which is {p['size']}: it can be {' or '.join(_reach(p['size']))} and neither wider nor closer, so not {s['size']}"
        errs |= {(s["id"], x): f"{n}, and {x} is not in it" for x in s["who"] if x not in p["who"]}
    return errs


def _alike(a: dict, c: dict) -> bool:
    return (a["size"], a["angle"]) == (c["size"], c["angle"])


def changed(b: dict, s: dict, new: dict, uses: dict | None = None) -> dict:
    """The list with a shot described anew. new: what is another, None for what is to go. The shots that use its painting
    go with it as well as they can, and never stand in its way, for the owner does not see them by themselves: from the
    same angle and in the same light if they were so before, and at the size, of those the camera can get out of the new
    painting, that is nearest to theirs and is not the size of the shot beside them. uses: what is another in them, when
    a change is taken back."""
    put = lambda x, d: {k: v for k, v in {**x, **d}.items() if v is not None or k not in d}
    out = [put(x, new if x is s else {}) for x in b["shots"]]
    now = next(y for x, y in zip(b["shots"], out) if x is s)
    for i, x in enumerate(b["shots"]):
        if x.get("same_as") != s["id"]:
            continue
        if uses is not None:
            out[i] = put(x, uses.get(x["id"], {}))
            continue
        out[i] = put(x, {k: now[k] for k in ("angle", "light") if x[k] == s[k]})
        if (now["size"], now["angle"]) != (s["size"], s["angle"]):
            reach, beside = _reach(now["size"]), out[max(0, i - 1):i] + out[i + 1:i + 2]
            cost = lambda z: (any(_alike({**out[i], "size": z}, y) for y in beside), z not in reach, abs(NEAR[z] - NEAR[x["size"]]))
            out[i] = put(out[i], {"size": min(dict.fromkeys([x["size"], *reach]), key=cost)})
    return {**b, "shots": out}


def shot_of(b: dict, sid: str) -> dict:
    return next(s for s in b["shots"] if s["id"] == sid)


def painting(b: dict, s: dict) -> dict:
    """The shot whose painting this shot uses."""
    return shot_of(b, s["same_as"]) if s.get("same_as") else s


# ---- prompts
def portrait(b: dict, person: str) -> str:
    """The first picture of a person. Every other picture of them is painted from it."""
    return (f"{b['people'][person].strip().rstrip('.')}, seen from the front, from the waist up, looking calmly at the camera, both arms relaxed at the sides, in {b['place'].strip().rstrip('.')}. "
            f"{b['style'].strip().rstrip('.')}. {CLEAN}")


def prompt(b: dict, s: dict) -> str:
    """Most important first: who, what happens, how near, from where, then the place, the light and the style, which
    are the same words in every picture."""
    if s.get("from"):                               # a small change: the painting itself is the reference
        return f"Keep this picture exactly as it is, with the same people, the same place, the same light and the same view, and change only this: {s['edit'].strip().rstrip('.')}. {CLEAN}"
    who, same = [], "with the same face, the same hair and the same clothes"
    for i, p in enumerate(s["who"]):
        ref = "Another person" if i > 1 else f"The person who stands on the {('left', 'right')[i]} in the given picture, {same}" if len(s["who"]) > 1 else f"The same person {same} as in the picture"
        who.append(f"{ref}: {b['people'][p].strip().rstrip('.')}.")
    shape = f"{SIZES[s['size']]}, {ANGLES[s['angle']]}."
    return " ".join([*who, s["picture"].strip().rstrip(".") + ".", shape, f"The place: {(s.get('where') or b['place']).strip().rstrip('.')}.", f"The light: {LIGHTS[s['light']]}.",
                     b["style"].strip().rstrip(".") + ".", CLEAN, *([] if s["who"] else ["Only what is described here is in the picture, and nobody else."])])


ASK = """You plan the shots of a short vertical film ({seconds:g} seconds at most, for a phone). The words are finished: do not change, add, drop or move any.

THE LINES, in order
{lines}

WHAT IT IS ABOUT
{about}

HOW THE FILM IS MADE
Each shot is one painted picture. The camera moves through it, people breathe, light and dust move. Nobody can walk, turn or pick something up inside a shot: show the moment itself, and let the next picture show the next moment.

WRITE ONE JSON OBJECT
{{"people": {{"id": "how the person looks: age, face, hair, beard, clothes with colours, in one sentence of 15 to 40 words"}},
 "place": "the place and what stands in it, one sentence, the same for the whole film",
 "style": "the look of the pictures, one sentence",
 "voices": {{"speaker": one of {voices}}},
 "shots": [{{"id": "door", "lines": ["L1"], "picture": "what is seen: who does what with which object, and the face", "who": ["id"],
   "size": one of {sizes}, "angle": one of {angles}, "move": one of {moves}, "light": one of {lights}, "music": one of {music},
   "hold": extra seconds of quiet, 0 to 3, "new": "only in a shot over {long:g} s: what changes in it",
   "where": "only in a shot that is somewhere else than the place: what is there instead",
   "effects": only where the story has them, at most three of {effects}, "sounds": heard when the shot begins, at most two of {sounds}}}]}}

RULES
- Every line is in exactly one shot, in order. A line that says what is seen must really be in the picture of its shot. A shot may have no line.
- Two shots in a row never have the same size and angle. Show at least one face close, and one object as an insert if an object matters.
- The first shot is near, or shows something odd, within the first second. The place where the film turns is the closest or the widest shot.
- A shot is 2 to {long:g} seconds: count {rate:g} spoken words a second.
- A shot may use an earlier shot's painting again: "same_as": "its id", one size closer, with the same angle and nobody who is not in it, and then no "picture".
- "who": everybody who is seen and is in "people", the one it is about first, two at most. The painter counts badly: more than three people in one picture only when the story needs them, and then say where each one stands.
- No letters in the pictures: words on the screen are added later.
- "music" follows the story: shots next to each other with the same word are one piece. "hit" is one blow, at most once. End with "resolve".
- "effects": {effects_mean}. "sounds": {sounds_mean}. Leave them out in a calm film.
"""


def ask(lines: list[dict], about: str, seconds: float) -> str:
    kind = lambda x: f"spoken by {x['by']}" if "say" in x else "written on the screen" if "show" in x else "what is seen"
    j = lambda v: " | ".join(f'"{x}"' for x in v)
    return ASK.format(seconds=seconds, lines="\n".join(f"{x['id']} ({kind(x)}): {words(x)}" for x in lines), about=about, voices=j(VOICES), sizes=j(SIZES), angles=j(ANGLES),
                      moves=j(MOVES), lights=j(LIGHTS), music=j(MUSIC), effects=j(EFFECTS), sounds=j(SOUNDS),
                      effects_mean="; ".join(f"{k}: {v}" for k, v in EFFECTS.items()), sounds_mean="; ".join(f"{k}: {v}" for k, v in SOUNDS.items()), long=LONG_S, rate=WORDS_A_SECOND)


def ask_change(s: dict, said: str, b: dict) -> str:
    return (f"The owner looked at this picture of a film and wants it changed. Rewrite only the description of the picture so that the painter does what he asks; keep everything he did not mention.\n\n"
            f"THE PICTURE\n{s['picture']}\nSize: {s['size']}. Angle: {s['angle']}. Light: {s['light']}. People: {', '.join(s['who']) or 'nobody'}. Place: {s.get('where') or b['place']}\n\nHE SAID\n{said}\n\n"
            f'If only a small thing has to be another (a colour, something to add or to take away) and all the rest is to stay as it is painted, add "edit": what the painter has to change, as one short order. The size, the angle and the light are then the same as now. Leave "edit" out if somebody stands or looks another way, or if the picture is wrong as a whole.\n\n'
            f'Answer with one JSON object: {{"picture": "...", "size": "...", "angle": "...", "light": "..."}}, and "edit" if it is a small change. Sizes: {", ".join(SIZES)}. Angles: {", ".join(ANGLES)}. Lights: {", ".join(LIGHTS)}.')
