"""A realistic film is one JSON file. This module says what is wrong with it, what it will cost, and turns it into jobs.

{"title", "style": words that end every start picture, "motion": words that end every movement, "avoid": what must not appear,
 "budget": dollars the whole film may cost,
 "people": {name: {"is": the words that stand for this person everywhere, "sheet": the reference picture, "seed"}},
 "shots": [{"id", "why": what the shot is for,
    "first": {"draw": the start picture, "see": [people to keep to], "seeds": [one picture each], "use": the chosen seed},
    "move": what happens, "frames": 4n+1 at 16 a second, "takes": [seeds, one clip each]}],
 "cut": [{"shot", "take", "from", "to": frames of the take, both shown, "fps": 16 (less: slower),
    "sound": [{"what": see sound.WHAT, "frame": of the take, or "at": seconds after the cut, "db", "pan", ...}]}],
 "db" and "rain" are loudness beside the other sounds: the whole film is then brought to one level.
 "score": [[seconds, strength 0..1.2], ...], "high": the same for the held high note, "rain": dB or none, "tail": black seconds at the end}

{man} in any text stands for people.man.is, so that a person is described by the same words in every shot.
"is" must say all that is worn, also what a coat hides: the model that moves the picture is told, or it invents it."""
import json, re

SIZE = (832, 480)                                   # what the model is good at; the finish enlarges to 1920x1080
FPS, OUT = 16, 24
SHOT = {"id", "why", "first", "move", "frames", "takes"}
CUT = {"shot", "take", "from", "to", "fps", "sound"}
FIRST, PERSON = {"draw", "see", "seeds", "use"}, {"is", "sheet", "seed"}
SEED = 2 ** 31 - 1
TAKEN = {"con", "prn", "aux", "nul", *(a + str(i) for a in ("com", "lpt") for i in range(10))}         # names that Windows keeps for itself
TOP = {"title", "style", "motion", "avoid", "budget", "people", "shots", "cut", "score", "high", "rain", "tail", "beat"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e15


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


# Dollars a second: the card, four cores and the memory cloud.py asks for, from modal.com/pricing on 28 December 2026.
RATE = {"start": .000553 + 4 * .0000131 + 32 * .00000222, "takes": .001192 + 4 * .0000131 + 80 * .00000222, "finish": .000553 + 4 * .0000131 + 16 * .00000222}


def price(part, jobs, loaded=False):
    """About what these jobs cost, in dollars: the measured times, the loading of the models and the wait before the card is given back.

    Measured: a step of 57 pictures 6.4 s and of 33 pictures 2.85 s; enlarging .07 s a picture taken, .17 s a picture given."""
    if not jobs: return 0
    if part == "start": t = 4 * len(jobs); up = 90
    elif part == "takes": t = sum(24 * 6.4 * (j["frames"] / 57) ** 1.5 + 20 for j in jobs); up = 270
    else: t = sum(.07 * (j["b"] - j["a"] + 1) + .17 * j["frames"] for j in jobs); up = 90
    return (t + (0 if loaded else up)) * RATE[part]


def jobs(film, part):
    return {"start": start_jobs, "takes": take_jobs, "finish": finish_jobs}[part](film)


def cost(film):
    return {p: price(p, jobs(film, p)) for p in ("start", "takes", "finish")}


def faults(film):
    """Everything that stops the film, before a cent is spent."""
    from . import sound
    if not isinstance(film, dict):
        return ["the film is not an object"]
    F = []; add = F.append
    for k in sorted(set(film) - TOP): add(f'"{k}" is not known')
    if not text(film.get("title")): add("title: missing")
    if not num(film.get("budget")) or not 0 < film["budget"] <= 30: add("budget: dollars, above 0 and up to 30")
    people = film.get("people", {})
    if not isinstance(people, dict): add("people is not an object"); people = {}
    def words(w, v, names=True):
        if not text(v): add(f"{w}: no words"); return
        if len(v) > 4000: add(f"{w}: too long")
        for n in re.findall(r"\{(\w+)\}", v) if names else []:
            if n not in people: add(f'{w}: nobody is called "{n}"')
        if re.search("[{}]", re.sub(r"\{\w+\}", "", v) if names else v): add(f"{w}: a stray brace" + ("; a person is written {{name}}".format() if names else ""))

    def keys(w, d, known):
        for x in sorted(map(str, set(d) - known)): add(f'{w}: "{x}" is not known')
    for n, p in people.items():
        if not re.fullmatch("[a-z][a-z0-9_]*", n) or n in TAKEN: add(f'people: "{n}" must be another small word')
        if not isinstance(p, dict): add(f"{n} is not an object"); continue
        keys(n, p, PERSON); words(f"{n}, is", p.get("is"), False); words(f"{n}, sheet", p.get("sheet"))
        if not whole(p.get("seed", 1)) or p.get("seed", 1) > SEED: add(f"{n}: seed is a whole number up to {SEED}")
    words("style", film.get("style")); words("motion", film.get("motion"))
    if "avoid" in film: words("avoid", film["avoid"], False)
    shots = film.get("shots"); good = {}
    if not isinstance(shots, list) or not shots: add("no shots"); shots = []
    for k, s in enumerate(shots):
        if not isinstance(s, dict): add(f"shot {k + 1} is not an object"); continue
        i = s.get("id"); w = f"shot {i or k + 1}"
        if not isinstance(i, str) or not re.fullmatch("[a-z][a-z0-9]*", i) or i in TAKEN: add(f"{w}: id must be another small word"); continue
        if i in good or i in people: add(f"{w}: the id is taken")
        good[i] = s
        keys(w, s, SHOT)
        if not text(s.get("why")): add(f"{w}: say what the shot is for")
        words(f"{w}, move", s.get("move"))
        f = s.get("frames")
        if not whole(f, 17) or f > 81 or f % 4 != 1: add(f"{w}: frames 17, 21, 25 ... 81")
        for name, v in (("takes", s.get("takes")), ("first.seeds", s["first"].get("seeds") if isinstance(s.get("first"), dict) else None)):
            if not isinstance(v, list) or not v or not all(whole(q) and q <= SEED for q in v) or len(set(v)) != len(v): add(f"{w}: {name} is a list of different whole numbers up to {SEED}")
        d = s.get("first")
        if not isinstance(d, dict): add(f"{w}: no start picture"); continue
        keys(f"{w}, first", d, FIRST); words(f"{w}, first", d.get("draw")); see = d.get("see", [])
        if not isinstance(see, list) or not all(isinstance(r, str) for r in see) or len(set(see)) != len(see): add(f"{w}: see is a list of different people"); see = []
        for r in see:
            if r not in people: add(f'{w}: looks at "{r}", who is not among the people')
        if "use" in d and not (whole(d["use"]) and isinstance(d.get("seeds"), list) and d["use"] in d["seeds"]): add(f'{w}: "use" is not one of the seeds')
    cut = film.get("cut", [])
    if not isinstance(cut, list): add("cut is not a list"); cut = []
    for k, c in enumerate(cut):
        w = f"cut {k + 1}"
        if not isinstance(c, dict) or not isinstance(c.get("shot"), str) or c["shot"] not in good: add(f"{w}: no such shot"); continue
        s = good[c["shot"]]
        keys(w, c, CUT)
        if not isinstance(s.get("takes"), list) or not whole(c.get("take")) or c["take"] not in s["takes"]: add(f"{w}: no such take")
        if not whole(c.get("from")) or not whole(c.get("to")) or c["from"] >= c["to"] or (whole(s.get("frames")) and c["to"] >= s["frames"]): add(f'{w}: "from" and "to" lie inside the take, in this order')
        if not num(c.get("fps", FPS)) or not 6 <= c.get("fps", FPS) <= 32 or c.get("fps", FPS) % .5: add(f"{w}: fps from 6 to 32, in halves")
        Q = c.get("sound", [])
        if not isinstance(Q, list): add(f"{w}: sound is not a list"); Q = []
        for q in Q:
            what = q.get("what") if isinstance(q, dict) else q
            if not isinstance(q, dict) or not isinstance(what, str) or what not in sound.WHAT: add(f'{w}: sound "{what}" is not known'); continue
            if num(q.get("frame")) == num(q.get("at")): add(f'{w}: {what} needs "frame" or "at", not both')
            for x in sorted(set(q) - {"what"}):
                if x not in sound.RANGE or x not in {"frame", "at", "db", "pan"} | sound.WHAT[what][1]: add(f'{w}: {what} does not know "{x}"'); continue
                low, high = sound.RANGE[x]
                if x == "out" and not isinstance(q[x], bool): add(f"{w}: {what}, out is true or false")
                if x != "out" and not (num(q[x]) and low <= q[x] <= high): add(f"{w}: {what}, {x} from {low} to {high}")
    for k in ("score", "high"):
        v = film.get(k, [])
        if not isinstance(v, list) or not all(isinstance(p, list) and len(p) == 2 and num(p[0]) and num(p[1]) and 0 <= p[1] <= 2 for p in v) or [p[0] for p in v] != sorted(p[0] for p in v): add(f"{k}: a list of [seconds, strength 0 to 2], in the order of time")
    for k, low, high in (("rain", -90, 0), ("tail", 0, 10), ("beat", .1, 20)):
        if k in film and not (k == "rain" and film[k] is None) and not (num(film[k]) and low <= film[k] <= high): add(f"{k}: a number from {low} to {high}")
    if not F:
        for p in ("start", "takes", "finish"):
            N = [j["out"] for j in jobs(film, p)]
            for n in sorted({n for n in N if N.count(n) > 1}): add(f"{n} would be made twice: give the person or the shot another name")
        for j in take_jobs(film):
            if len(j["prompt"].split()) > 300: add(f'{j["out"]}: {len(j["prompt"].split())} words for one movement, with who is seen; the model reads the first 300 or so'); break
        c = sum(cost(film).values())
        if c > film["budget"]: add(f"it would cost about {c:.2f} dollars, more than the budget of {film['budget']:.2f}")
        if cut and starts(film)[-1] > 60: add("longer than a minute")
    return F


def start_jobs(film):
    """The people first, then every start picture, each with the people it must keep to."""
    st = " " + say(film, film["style"].strip())
    J = [dict(out=f"{n}.png", prompt=say(film, p["sheet"].strip()) + st, seed=p.get("seed", 1), refs=[]) for n, p in film.get("people", {}).items()]
    for s in film["shots"]:
        d = s["first"]
        J += [dict(out=f'{s["id"]}_{q}.png', prompt=say(film, d["draw"].strip()) + st, seed=q, refs=[f"{r}.png" for r in d.get("see", [])]) for q in d["seeds"]]
    return J


def seen(film, s):
    """Who is in the shot, said again to the model that moves it: it invents what the start picture does not show."""
    who = [film["people"][r]["is"] for r in s["first"].get("see", [])]
    return f" In the picture: {'; '.join(who)}. Their clothes and faces stay the same." if who else ""


def take(shot, seed): return f"{shot}.{seed}.mp4"


def take_jobs(film):
    mo = " " + say(film, film["motion"].strip()); no = film.get("avoid", "")
    return [dict(out=take(s["id"], q), first=f'{s["id"]}_{s["first"].get("use", s["first"]["seeds"][0])}.png', prompt=say(film, s["move"].strip()) + mo + seen(film, s), no=no, frames=s["frames"], seed=q)
            for s in film["shots"] for q in s["takes"]]


def finish_job(c):
    """Named by what it shows, not by its place: a part that moves in the cut is not made again."""
    fps = float(c.get("fps", FPS)); return dict(out=f'{c["shot"]}.{c["take"]}.{c["from"]}-{c["to"]}.{fps:g}.mp4', clip=take(c["shot"], c["take"]), a=c["from"], b=c["to"], fps=fps, frames=length(c))


def finish_jobs(film):
    J = {}
    for c in film.get("cut", []): j = finish_job(c); J.setdefault(j["out"], j)
    return list(J.values())
