"""A realistic film is one JSON file. This module says what is wrong with it, what it will cost, and turns it into jobs.

{"title", "style": words that end every start picture, "motion": words that end every movement, "avoid": what must not appear,
 "budget": dollars the whole film may cost,
 "people": {name: {"is": the words that stand for this person everywhere, "sheet": the reference picture, "seed"}},
 "shots": [{"id", "why": what the shot is for,
    "first": {"draw": the start picture, "see": [people to keep to], "seeds": [one picture each], "use": the chosen seed},
    "move": what happens, "frames": 4n+1 at 16 a second, "takes": [seeds, one clip each]}],
 "cut": [{"shot", "take", "from", "to": frames of the take, both shown, "fps": 16 (less: slower),
    "sound": [{"what": see sound.WHAT, "frame": of the take, or "at": seconds after the cut, "db", "pan", ...}]}],
 "score": [[seconds, strength 0..1.2], ...], "high": the same for the held high note, "rain": dB or none, "tail": black seconds at the end}

{man} in any text stands for people.man.is, so that a person is described by the same words in every shot.
"is" must say all that is worn, also what a coat hides: the model that moves the picture is told, or it invents it."""
import json, math, re

SIZE = (832, 480)                                   # what the model is good at; the finish enlarges to 1920x1080
FPS, OUT = 16, 24
SHOT = {"id", "why", "first", "move", "frames", "takes"}
CUT = {"shot", "take", "from", "to", "fps", "sound"}
TOP = {"title", "style", "motion", "avoid", "budget", "people", "shots", "cut", "score", "high", "rain", "tail", "beat"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def whole(v, low=0):
    return isinstance(v, int) and not isinstance(v, bool) and v >= low


def text(v):
    return isinstance(v, str) and bool(v.strip())


def say(film, words):
    """The words with every {name} replaced by who that is."""
    return re.sub(r"\{(\w+)\}", lambda m: film["people"][m[1]]["is"], words)


def length(c):
    """How many finished frames one entry of the cut fills."""
    return int((c["to"] - c["from"]) * OUT / c.get("fps", FPS) + 1e-9) + 1


def starts(film):
    """When each entry of the cut begins, in seconds, and when the last one ends."""
    t = [0]
    for c in film["cut"]:
        t.append(t[-1] + length(c))
    return [v / OUT for v in t]


# What the cards cost, measured on 28 December 2026: a clip of 57 frames in 24 steps took 2.6 minutes on an H100.
H100, L40S = 4.29 / 3600, 1.99 / 3600


def price(part, jobs):
    """What these jobs cost, with the time in which the card loads the models. An estimate, in dollars."""
    if not jobs: return 0
    if part == "start": return (60 + 4 * len(jobs)) * L40S
    if part == "takes": return (240 + sum(156 * j["frames"] / 57 for j in jobs)) * H100
    return (60 + sum(.33 * (j["b"] - j["a"] + 1) for j in jobs)) * L40S


def jobs(film, part, folder="x"):
    return {"start": start_jobs, "takes": take_jobs, "finish": finish_jobs}[part](film, folder)


def cost(film):
    return {p: price(p, jobs(film, p)) for p in ("start", "takes", "finish")}


def faults(film):
    """Everything that stops the film, before a cent is spent."""
    from . import sound
    if not isinstance(film, dict):
        return ["the film is not an object"]
    F = []; add = F.append
    for k in sorted(set(film) - TOP): add(f'"{k}" is not known')
    for k in ("title", "style", "motion"):
        if not text(film.get(k)): add(f"{k}: missing")
    if not num(film.get("budget")) or not 0 < film["budget"] <= 30: add("budget: dollars, above 0 and up to 30")
    people = film.get("people", {})
    if not isinstance(people, dict): add("people is not an object"); people = {}
    for n, p in people.items():
        if not re.fullmatch("[a-z][a-z0-9_]*", n): add(f'people: "{n}" must be a small word')
        if not isinstance(p, dict) or not text(p.get("is")) or not text(p.get("sheet")): add(f'{n}: needs "is" and "sheet"')
        elif not whole(p.get("seed", 1)): add(f"{n}: seed is a whole number")

    def words(w, v):
        if not text(v): add(f"{w}: no words"); return
        for n in re.findall(r"\{(\w+)\}", v):
            if n not in people: add(f'{w}: nobody is called "{n}"')
    if text(film.get("style")): words("style", film["style"])
    if text(film.get("motion")): words("motion", film["motion"])
    shots = film.get("shots"); good = {}
    if not isinstance(shots, list) or not shots: add("no shots"); shots = []
    for k, s in enumerate(shots):
        if not isinstance(s, dict): add(f"shot {k + 1} is not an object"); continue
        i = s.get("id"); w = f"shot {i or k + 1}"
        if not isinstance(i, str) or not re.fullmatch("[a-z][a-z0-9]*", i): add(f"{w}: id must be a small word"); continue
        if i in good or i in people: add(f"{w}: the id is taken")
        good[i] = s
        for x in sorted(set(s) - SHOT): add(f'{w}: "{x}" is not known')
        if not text(s.get("why")): add(f"{w}: say what the shot is for")
        words(f"{w}, move", s.get("move"))
        f = s.get("frames")
        if not whole(f, 17) or f > 81 or f % 4 != 1: add(f"{w}: frames 17, 21, 25 ... 81")
        for name, v in (("takes", s.get("takes")), ("first.seeds", s["first"].get("seeds") if isinstance(s.get("first"), dict) else None)):
            if not isinstance(v, list) or not v or not all(whole(q) for q in v) or len(set(v)) != len(v): add(f"{w}: {name} is a list of different whole numbers")
        d = s.get("first")
        if not isinstance(d, dict): add(f"{w}: no start picture"); continue
        words(f"{w}, first", d.get("draw"))
        for r in d.get("see", []):
            if r not in people: add(f'{w}: looks at "{r}", who is not among the people')
        if isinstance(d.get("seeds"), list) and d.get("use", (d["seeds"] or [None])[0]) not in d["seeds"]: add(f'{w}: "use" is not one of the seeds')
    cut = film.get("cut", [])
    if not isinstance(cut, list): add("cut is not a list"); cut = []
    for k, c in enumerate(cut):
        w = f"cut {k + 1}"
        if not isinstance(c, dict) or not isinstance(c.get("shot"), str) or c["shot"] not in good: add(f"{w}: no such shot"); continue
        s = good[c["shot"]]
        for x in sorted(set(c) - CUT): add(f'{w}: "{x}" is not known')
        if not isinstance(s.get("takes"), list) or c.get("take") not in s["takes"]: add(f"{w}: no such take")
        if not whole(c.get("from")) or not whole(c.get("to")) or c["from"] >= c["to"] or (whole(s.get("frames")) and c["to"] >= s["frames"]): add(f'{w}: "from" and "to" lie inside the take, in this order')
        if not num(c.get("fps", FPS)) or not 6 <= c.get("fps", FPS) <= 32: add(f"{w}: fps from 6 to 32")
        for q in c.get("sound", []):
            if not isinstance(q, dict) or q.get("what") not in sound.WHAT: add(f'{w}: sound "{q.get("what") if isinstance(q, dict) else q}" is not known'); continue
            if num(q.get("frame")) == num(q.get("at")): add(f'{w}: {q["what"]} needs "frame" or "at", not both')
            for x in sorted(set(q) - {"what", "frame", "at", "db", "pan"} - sound.WHAT[q["what"]][1]): add(f'{w}: {q["what"]} does not know "{x}"')
            for x in set(q) - {"what", "out"}:
                if not num(q[x]): add(f'{w}: {q["what"]}, {x} is a number')
    for k in ("score", "high"):
        v = film.get(k, [])
        if not isinstance(v, list) or not all(isinstance(p, list) and len(p) == 2 and all(num(q) for q in p) for p in v) or [p[0] for p in v] != sorted(p[0] for p in v): add(f"{k}: a list of [seconds, strength], in the order of time")
    for k in ("rain", "tail", "beat"):
        if k in film and not num(film[k]): add(f"{k} is a number")
    if not F:
        c = sum(cost(film).values())
        if c > film["budget"]: add(f"it would cost about {c:.2f} dollars, more than the budget of {film['budget']:.2f}")
        if cut and starts(film)[-1] > 60: add("longer than a minute")
    return F


def start_jobs(film, folder):
    """The people first, then every start picture, each with the people it must keep to."""
    st = " " + say(film, film["style"].strip())
    J = [dict(out=f"{folder}/{n}.png", prompt=say(film, p["sheet"].strip()) + st, seed=p.get("seed", 1), refs=[]) for n, p in film.get("people", {}).items()]
    for s in film["shots"]:
        d = s["first"]
        J += [dict(out=f'{folder}/{s["id"]}_{q}.png', prompt=say(film, d["draw"].strip()) + st, seed=q, refs=[f"{folder}/{r}.png" for r in d.get("see", [])]) for q in d["seeds"]]
    return J


def seen(film, s):
    """Who is in the shot, said again to the model that moves it: it invents what the start picture does not show."""
    who = [film["people"][r]["is"] for r in s["first"].get("see", [])]
    return f" In the picture: {'; '.join(who)}. Their clothes and faces stay the same." if who else ""


def take_jobs(film, folder):
    mo = " " + say(film, film["motion"].strip()); no = film.get("avoid", "")
    return [dict(out=f'{folder}/{s["id"]}.{q}.mp4', first=f'{folder}/{s["id"]}_{s["first"].get("use", s["first"]["seeds"][0])}.png', prompt=say(film, s["move"].strip()) + mo + seen(film, s), no=no, frames=s["frames"], seed=q)
            for s in film["shots"] for q in s["takes"]]


def finish_jobs(film, folder):
    return [dict(out=f"{folder}/cut{k + 1}.mp4", clip=f'{folder}/{c["shot"]}.{c["take"]}.mp4', a=c["from"], b=c["to"], fps=c.get("fps", FPS), frames=length(c)) for k, c in enumerate(film.get("cut", []))]
