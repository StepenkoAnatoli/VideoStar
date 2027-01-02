"""A film is one JSON file. This module says what is wrong with it, what it will cost, and turns it into jobs.

{"title", "kind": "real" (people who look real) or "anime",
 "style": words that end every start picture, "motion": words that end every movement, "avoid": what must not appear,
 "budget": dollars the whole film may cost, "business": true if it is for a business, an ad too (Kaggle is then refused: its terms do not allow that),
 "people": {name: {"is": the words that stand for this person everywhere, "sheet": the reference picture, "seed"}},
 "places": {name: the same for a place; "is" says its measures and what stands where. A shot that sees it keeps to it},
 "shots": [{"id", "why": what the shot is for, "begins", "ends": who is where and holds what at its first and its last moment,
    "first": {"draw": the start picture, "see": [people and the place to keep to], "seeds": [one picture each], "use": the chosen seed},
             and "bodies", "view": where everybody stands and what he touches, see stage.py. The picture is then painted over these figures;
             "mend": hands to be painted anew, large: "person.near", "person.far", or without bodies [x, y] in parts of the picture;
             "fingers": "counted": after looking at hands.jpg: every hand has four fingers and a thumb, and grows out of its own arm
                     or "figure": in an anime film, over bodies: the hands of the figures are laid over the painted ones, see close.py},
    or instead of "first" "goes_on": {"take": seed, "to": picture}: this shot begins with the very last pictures of that take of the shot before it, see moves.py (true: of its first take, up to its end),
    "last": the same for the picture it ends on; without bodies it is painted from the chosen first one, and the movement arrives there,
    "move": what happens, "frames": 4n+1 at 16 a second, "takes": [seeds, one clip each],
    "when": [from, to], "guide": false: how bodies get from "first" to "last", see moves.py,
    "checked": after looking at board.jpg: what touches what, how tall they are beside a door, how it follows from the shot before}],
 "cut": [{"shot", "take", "from", "to": frames of the take, both shown, "fps": 16 (less: slower), "fingers": "counted": the same for the hands of this part, after looking at taken.jpg, or "figure", where the bodies are led,
    "sound": [{"what": see sound.WHAT, "frame": of the take, or "at": seconds after the cut, "db", "pan", ...}],
    and in an anime film "step": frames each drawing is held at least, 1, 2 (as a rule) or 3 (a slowed part holds them longer), "blow": where a blow lands in the "last" picture, [x, y] or with bodies "person.part":
    the part then ends on it, and it stands there for a moment in ink; "lines": {"at": [x, y], "from", "to"}, speed lines towards a point;
    x and y are parts of the picture. Held drawings skip pictures of the take: a sound or "to" that names a skipped one means the next or the last that stands}],
 An anime film is staged first: every start picture is painted as a photo, with "photo" as its last words, and then redrawn
 in the film's "style"; over figures it is drawn at once. "people" may have "body" and "places" "ground", "horizon", "metre", see stage.py. Bodies, space and light come out truer than when the drawing is asked for at once.
 "db" and "rain" are loudness beside the other sounds: the whole film is then brought to one level.
 "score": [[seconds, strength 0..1.2], ...], "high": the same for the held high note, "rain": dB or none, "tail": black seconds at the end}

{man} in any text stands for people.man.is, so that a person is described by the same words in every shot.
"is" must say all that is worn, also what a coat hides: the model that moves the picture is told, or it invents it."""
import itertools, json, re

BLOW = 6                                            # finished frames for which a blow stands
WORDS = 30                                          # one action for a shot of an anime film: a model that is given four does none of them right
SIZE = (832, 480)                                   # what the model is good at; the finish enlarges to 1920x1080
FPS, OUT = 16, 24
KEEP = 6                                            # so many pictures of the shot before stand at the beginning of one that goes on from it
SHOT = {"id", "why", "begins", "ends", "first", "last", "move", "frames", "takes", "checked", "when", "guide", "goes_on"}
CUT, ANIME = {"shot", "take", "from", "to", "fps", "sound", "fingers"}, {"step", "blow", "lines"}
KINDS = ("real", "anime")
FIRST, PERSON = {"draw", "see", "seeds", "use", "bodies", "view", "hands", "mend", "fingers"}, {"is", "sheet", "seed"}
SEED = 2 ** 31 - 1
TAKEN = {"con", "prn", "aux", "nul", *(a + str(i) for a in ("com", "lpt") for i in range(10))}         # names that Windows keeps for itself
TOP = {"title", "kind", "photo", "style", "motion", "avoid", "budget", "people", "places", "shots", "cut", "score", "high", "rain", "tail", "beat", "business"}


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
    """The words with every {name} replaced by who or what that is."""
    return re.sub(r"\{(\w+)\}", lambda m: named(film)[m[1]]["is"], words)


def named(film): return {**film.get("people", {}), **film.get("places", {})}


def length(c):
    """How many finished frames one entry of the cut fills."""
    return int((c["to"] - c["from"]) * OUT / c.get("fps", FPS) + 1e-9) + 1 + (BLOW if c.get("blow") else 0)


def anime(film): return (film or {}).get("kind") == "anime"


def held(c):
    """Which picture of the take stands in each finished frame of an anime film: a drawing is held, and never slid into the next."""
    s = c.get("step", 2); f = c.get("fps", FPS); return [min(c["to"], c["from"] + int(k // s * s * f / OUT + 1e-9)) for k in range(length(dict(c, blow=None)))] + [c["to"]] * (BLOW if c.get("blow") else 0)


def moment(film, k, frame):
    """When a picture of a take is seen, in seconds of the film. In an anime film it is the first frame on which its drawing stands."""
    c = film["cut"][k]; t = starts(film)[k]
    if not anime(film): return t + (frame - c["from"]) / c.get("fps", FPS)
    if c.get("blow") and frame >= c["to"]: return t + (length(c) - BLOW) / OUT
    P = held(c); return t + next((i for i, p in enumerate(P) if p >= frame), P.index(P[-1])) / OUT


def starts(film):
    """When each entry of the cut begins, in seconds, and when the last one ends."""
    t = [0]
    for c in film["cut"]:
        t.append(t[-1] + length(c))
    return [v / OUT for v in t]


# Dollars a second: the card, four cores and the memory cloud.py asks for, from modal.com/pricing on 28 December 2026.
RATE = {"start": .000553 + 4 * .0000131 + 32 * .00000222, "takes": .001192 + 4 * .0000131 + 80 * .00000222, "finish": .000553 + 4 * .0000131 + 16 * .00000222}


DRAWN = .6                                          # seconds to enlarge one drawing of an anime film
LAID = .6                                           # seconds to lay the two hands of one person into a drawing, measured without a card
WAIT = 30                                           # seconds a card is paid after its last job (scaledown_window in cloud.py); price() has them in the loading
LED = 148, 50                                       # seconds to lead bodies through 57 pictures, and for what each such take needs besides


def price(part, jobs, loaded=False):
    """About what these jobs cost, in dollars: the measured times, the loading of the models and the wait before the card is given back.

    Measured: a step of 57 pictures 6.4 s and of 33 pictures 2.85 s; enlarging .07 s a picture taken, .17 s a picture given.
    Led bodies, on 2 January 2027: 33 pictures 115 s (a step 3.3 s, and of 25 pictures 2.4 s); what is longer than 33 is guessed."""
    if not jobs: return 0
    if part == "start": t = 4 * len(jobs); up = 90
    elif part == "takes": t = sum(a * (j["frames"] / 57) ** 1.5 + b for j in jobs for a, b in [LED if j.get("model") == "bodies" else (24 * 6.4, 20)]); up = 270 * sum(1 for _ in itertools.groupby(j.get("model") for j in ordered(jobs)))          # every kind of model is loaded by itself, and again when another one worked in between
    else: t = sum((DRAWN + LAID * len(j.get("guide", {}).get("people", ()))) * len(set(j["picks"])) if "picks" in j else .07 * (j["b"] - j["a"] + 1) + .17 * j["frames"] for j in jobs); up = 90
    return (t + (0 if loaded else up)) * RATE[part]


def jobs(film, part):
    return {"start": start_jobs, "takes": take_jobs, "finish": finish_jobs}[part](film)


def ordered(J):
    """One model after the other, for each change costs the loading again; but what goes on from another take comes after it."""
    at = {}; of = {j.get("out"): j for j in J}

    def depth(j): n = j.get("out"); at[n] = at[n] if n in at else 1 + depth(of[j["before"]]) if "before" in j and j["before"] in of else 0; return at[n]
    return sorted(J, key=lambda j: (depth(j), j.get("model", "")))


def cost(film):
    return {p: price(p, jobs(film, p)) for p in ("start", "takes", "finish")}


def faults(film, paid=True):
    """Everything that stops the film, before a cent is spent. paid: the work is done on Modal, and the budget counts."""
    from . import sound, stage
    if not isinstance(film, dict):
        return ["the film is not an object"]
    F = []; add = F.append
    for k in sorted(set(film) - TOP): add(f'"{k}" is not known')
    if not text(film.get("title")): add("title: missing")
    if film.get("kind", "real") not in KINDS: add('kind: "real" or "anime"')
    if not num(film.get("budget")) or not 0 < film["budget"] <= 30: add("budget: dollars, above 0 and up to 30")
    if not isinstance(film.get("business", False), bool): add('"business" is true or false')
    people, places = film.get("people", {}), film.get("places", {})
    if not isinstance(people, dict): add("people is not an object"); people = {}
    if not isinstance(places, dict): add("places is not an object"); places = {}
    for n in sorted(set(people) & set(places)): add(f'"{n}" is a person and a place')
    def words(w, v, names=True):
        if not text(v): add(f"{w}: no words"); return
        if len(v) > 4000: add(f"{w}: too long")
        for n in re.findall(r"\{(\w+)\}", v) if names else []:
            if n not in people and n not in places: add(f'{w}: nobody is called "{n}"')
        if re.search("[{}]", re.sub(r"\{\w+\}", "", v) if names else v): add(f"{w}: a stray brace" + ("; a person is written {{name}}".format() if names else ""))

    def keys(w, d, known):
        for x in sorted(map(str, set(d) - known)): add(f'{w}: "{x}" is not known')
    for n, p in [*people.items(), *places.items()]:
        if not re.fullmatch("[a-z][a-z0-9_]*", n) or n in TAKEN: add(f'{"people" if n in people else "places"}: "{n}" must be another small word')
        if not isinstance(p, dict): add(f"{n} is not an object"); continue
        keys(n, p, PERSON | ({"body"} if n in people else stage.GROUND)); F += stage.looks_ok(n, p["body"]) if "body" in p else [] if n in people else stage.place_ok(n, p); words(f"{n}, is", p.get("is"), False); words(f"{n}, sheet", p.get("sheet"))
        if not whole(p.get("seed", 1)) or p.get("seed", 1) > SEED: add(f"{n}: seed is a whole number up to {SEED}")
    if film.get("kind") == "anime": words("photo", film.get("photo"))
    elif "photo" in film: add("photo: only an anime film is staged first")
    words("style", film.get("style")); words("motion", film.get("motion"))
    if "avoid" in film: words("avoid", film["avoid"], False)
    shots = film.get("shots"); good = {}
    if not isinstance(shots, list) or not shots: add("no shots"); shots = []
    for k, s in enumerate(shots):
        if not isinstance(s, dict): add(f"shot {k + 1} is not an object"); continue
        i = s.get("id"); w = f"shot {i or k + 1}"
        if not isinstance(i, str) or not re.fullmatch("[a-z][a-z0-9]*", i) or i in TAKEN: add(f"{w}: id must be another small word"); continue
        if i in good or i in people or i in places: add(f"{w}: the id is taken")
        good[i] = s
        keys(w, s, SHOT)
        if not text(s.get("why")): add(f"{w}: say what the shot is for")
        for e in ("begins", "ends"):
            if not text(s.get(e)): add(f'{w}: "{e}": say who is where and holds what at its {"first" if e == "begins" else "last"} moment')
            else: words(f"{w}, {e}", s[e])
        if "checked" in s and not text(s["checked"]): add(f'{w}: "checked" has no words')
        words(f"{w}, move", s.get("move")); q = s.get("when", [0, 1])
        if not (isinstance(q, list) and len(q) == 2 and all(num(x) and 0 <= x <= 1 for x in q) and q[1] - q[0] > .2 - 1e-9): add(f'{w}: "when" is [from, to], parts of the shot from 0 to 1, a fifth of it apart or more')
        if not isinstance(s.get("guide", True), bool): add(f'{w}: "guide" is true or false')
        if film.get("kind") == "anime" and text(s.get("move")) and len(s["move"].split()) > WORDS: add(f'{w}: {len(s["move"].split())} words for the movement. One action for a shot, {WORDS} words at most; what comes after it is the next shot')
        f = s.get("frames")
        if not whole(f, 17) or f > 81 or f % 4 != 1: add(f"{w}: frames 17, 21, 25 ... 81")
        on = "goes_on" in s
        if on:
            g = s["goes_on"]; p = shots[k - 1] if k and isinstance(shots[k - 1], dict) else {}; n = p.get("frames") if whole(p.get("frames")) else 81
            if "first" in s: add(f'{w}: "goes_on" stands instead of "first": it begins with the last pictures of the shot before')
            if not k: add(f'{w}: "goes_on": there is no shot before it')
            if g is not True and not (isinstance(g, dict) and set(g) <= {"take", "to"}): add(f'{w}: "goes_on" is true or {{"take": a seed of the shot before, "to": its last picture that is shown}}'); g = {}
            g = {} if g is True else g
            if "take" in g and not (isinstance(p.get("takes"), list) and whole(g["take"]) and g["take"] in p["takes"]): add(f"{w}: goes_on: the shot before has no such take")
            if "to" in g and not (whole(g["to"], KEEP - 1) and g["to"] < n): add(f'{w}: goes_on: "to" is a picture of the shot before, from {KEEP - 1} to {n - 1}')
        for name, v in [("takes", s.get("takes"))] + [(e + ".seeds", s[e].get("seeds") if isinstance(s.get(e), dict) else None) for e in ("first", "last") if e == "first" and not on or e in s]:
            if not isinstance(v, list) or not v or not all(whole(q) and q <= SEED for q in v) or len(set(v)) != len(v): add(f"{w}: {name} is a list of different whole numbers up to {SEED}")
        for e in ("first", "last"):
            d = s.get(e)
            if e not in s and (e == "last" or on): continue
            if not isinstance(d, dict): add(f"{w}: no {'start' if e == 'first' else 'last'} picture"); continue
            keys(f"{w}, {e}", d, FIRST); F.extend(f'{w}, {e}, {x} is "counted", or is left out' for x in ("hands", "fingers") if d.get(x, "counted") != "counted" and (x, d[x]) != ("fingers", "figure")); words(f"{w}, {e}", d.get("draw")); see = d.get("see", [])
            if not isinstance(see, list) or not all(isinstance(r, str) for r in see) or len(set(see)) != len(see): add(f"{w}: see is a list of different people and places"); see = []
            for r in see:
                if r not in people and r not in places: add(f'{w}: looks at "{r}", who is not among the people, nor a place')
            if "mend" in d:
                B = d.get("bodies"); ok = lambda m: isinstance(m, str) and m.split(".")[0] in B and m.split(".")[1:] in (["near"], ["far"]) if isinstance(B, dict) else isinstance(m, list) and len(m) == 2 and all(num(x) and 0 <= x <= 1 for x in m)
                if not (isinstance(d["mend"], list) and 0 < len(d["mend"]) <= 8 and all(map(ok, d["mend"]))): add(f'{w}, {e}: mend is a list of hands: {"person.near or person.far" if isinstance(B, dict) else "[x, y] in parts of the picture, without bodies"}')
            if d.get("fingers") == "figure" and (film.get("kind") != "anime" or "bodies" not in d or "mend" in d): add(f'{w}, {e}: fingers "figure" is for an anime picture over "bodies", and without "mend": a drawn hand can be laid in, a photographed one cannot')
            if "use" in d and not (whole(d["use"]) and isinstance(d.get("seeds"), list) and d["use"] in d["seeds"]): add(f'{w}: "use" is not one of the seeds')
    cut = film.get("cut", [])
    if not isinstance(cut, list): add("cut is not a list"); cut = []
    for k, c in enumerate(cut):
        w = f"cut {k + 1}"
        if not isinstance(c, dict) or not isinstance(c.get("shot"), str) or c["shot"] not in good: add(f"{w}: no such shot"); continue
        s = good[c["shot"]]
        keys(w, c, CUT | ANIME if film.get("kind") == "anime" else CUT); point = lambda v: isinstance(v, list) and len(v) == 2 and all(num(x) and 0 <= x <= 1 for x in v)
        if not whole(c.get("step", 2), 1) or c.get("step", 2) > 3: add(f"{w}: step 1, 2 or 3")
        if "blow" in c:
            B = s["last"].get("bodies") if isinstance(s.get("last"), dict) else None
            if isinstance(B, dict) and B and not (isinstance(c["blow"], str) and any(c["blow"] in p.get(q, []) for n, p in B.items() if isinstance(p, dict) and not c["blow"].startswith(n + ".") for q in ("hands", "feet") if isinstance(p.get(q, []), list))): add(f'{w}: a blow is "person.part", on which a hand or a foot of the other lies in the "last" picture')
            elif not B and not point(c["blow"]): add(f"{w}: a blow is [x, y], from 0 to 1: where it lands")
            if "last" not in s: add(f'{w}: a blow needs a shot with a "last" picture, in which it is seen to land')
            elif whole(s.get("frames")) and c.get("to") != s["frames"] - 1: add(f'{w}: a blow lands on the last picture: "to" is {s["frames"] - 1}')
        if "lines" in c:
            l = c["lines"]
            if not isinstance(l, dict) or not {"at"} <= set(l) <= {"at", "from", "to"} or not point(l["at"]) or not all(num(l.get(e, 0)) and 0 <= l.get(e, 0) <= 81 for e in ("from", "to")): add(f'{w}: lines are {{"at": [x, y], "from", "to"}}')
        if not isinstance(s.get("takes"), list) or not whole(c.get("take")) or c["take"] not in s["takes"]: add(f"{w}: no such take")
        if not whole(c.get("from")) or not whole(c.get("to")) or c["from"] >= c["to"] or (whole(s.get("frames")) and c["to"] >= s["frames"]): add(f'{w}: "from" and "to" lie inside the take, in this order')
        if c.get("fingers", "counted") not in ("counted", "figure"): add(f'{w}: fingers is "counted" or "figure", or is left out')
        elif c.get("fingers") == "figure" and (film.get("kind") != "anime" or not led(film, s)): add(f'{w}: fingers "figure" is for an anime shot whose bodies are led: "first" and "last" with "bodies" of the same people')
        if "goes_on" in s and whole(c.get("from")) and c["from"] < KEEP: add(f'{w}: pictures 0 to {KEEP - 1} of shot {s["id"]} are those of the shot before: "from" is {KEEP} or more')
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
    if not F: F += [q for s in shots for e in ("first", "last") if e in s for q in stage.faults(f'shot {s["id"]}, {e}', s[e], film)]
    if not F: F += [q for s in shots for q in carried(film, s)]
    if not F: F += [f'shot {s["id"]}: "when" is for bodies that move from "first" to "last"' for s in shots if "when" in s and not guided(film, s)] + [q for s in shots if guided(film, s) for q in stage.strides(dict(s, first=opens(film, s)))] + stage.follows(film)
    if not F:
        for p in ("start", "takes", "finish"):
            N = [j["out"] for j in jobs(film, p)]
            for n in sorted({n for n in N if N.count(n) > 1}): add(f"{n} would be made twice: give the person or the shot another name")
        for j in take_jobs(film):
            if len(j["prompt"].split()) > 300: add(f'{j["out"]}: {len(j["prompt"].split())} words for one movement, with who is seen; the model reads the first 300 or so'); break
        c = sum(cost(film).values())
        if paid and c > film["budget"]: add(f"it would cost about {c:.2f} dollars, more than the budget of {film['budget']:.2f}")
        if cut and starts(film)[-1] > 60: add("longer than a minute")
        for k, c in enumerate(cut):
            l = c.get("lines")
            if l and not any(l.get("from", 0) <= p <= l.get("to", 81) for p in held(c)): add(f"cut {k + 1}: no drawing for the lines stands between their \"from\" and \"to\"")
        B = [round(t * OUT) for t, _ in blows(film)]
        if any(b - a < OUT for a, b in zip(B, B[1:])): add("two blows within a second: the flashes would harm people with epilepsy")
    return F


def before(film, s):
    """The shot that stands before this one in the plan."""
    return film["shots"][[q["id"] for q in film["shots"]].index(s["id"]) - 1]


def opens(film, s):
    """What stands in the first picture of a shot: as the plan says, or as the shot before it ends."""
    if "goes_on" not in s: return s["first"]
    p = before(film, s); d = p["last"] if "last" in p else opens(film, p); return {k: d[k] for k in ("see", "bodies", "view") if k in d and (k == "see" or "last" in p)}


def joined(film, s):
    """The take of the shot before from which this one goes on, and its last picture that is shown."""
    p = before(film, s); g = {} if s["goes_on"] is True else s["goes_on"]; return g.get("take", p["takes"][0]), g.get("to", p["frames"] - 1)


def carried(film, s):
    """What is wrong with the way a shot goes on from the one before it."""
    if "goes_on" not in s: return []
    p = before(film, s); q, to = joined(film, s); F = []; w = f'shot {s["id"]}'; cut = film.get("cut", [])
    if "last" in s and "bodies" not in s["last"] and "last" not in p: F.append(f'{w}: "last" needs bodies, or a "last" picture of shot {p["id"]}: there is no painted picture from which it could be painted')
    if guided(film, s) and to != p["frames"] - 1: F.append(f'{w}: its bodies are led from where shot {p["id"]} ends, so that it goes on from picture {p["frames"] - 1}, or "guide": false')
    for a, b in zip(cut, cut[1:]):
        if b["shot"] == s["id"] and a["shot"] == p["id"] and (a["take"], a["to"]) != (q, to): F.append(f'the cut: shot {s["id"]} goes on from picture {to} of take {q} of shot {p["id"]}, but the part before it ends on picture {a["to"]} of take {a["take"]}')
    return F


def blows(film):
    """[(seconds, [x, y])] of every blow, in the order of time."""
    from . import stage
    S = {s["id"]: s for s in film["shots"]}

    def at(c):
        if not isinstance(c["blow"], str): return c["blow"]
        d = S[c["shot"]]["last"]; return stage.spot(c["blow"], d["bodies"], film["people"], film["places"][stands(film, d)], d.get("view"))
    return [(moment(film, k, c["to"]), at(c)) for k, c in enumerate(film.get("cut", [])) if c.get("blow")]


REDRAW = "Change the style of the whole image to a 2D anime illustration: flat cel colours, black ink outlines on every object, on the walls, the ground and the things as well as the people. "


def start_jobs(film):
    """The people first, then every start picture, each with the people it must keep to. An anime film: photos, and then their drawings."""
    from . import stage
    drawn = anime(film); st = " " + say(film, film["photo" if drawn else "style"].strip())
    J = [dict(out=f"{n}.png", prompt=say(film, p["sheet"].strip()) + st, seed=p.get("seed", 1), refs=[]) for n, p in named(film).items()]; photo = ".photo" if drawn else ""; people = film.get("people", {})
    figures = [s[e] for s in film["shots"] for e in ("first", "last") if "bodies" in s.get(e, {})]; J += cast_jobs(film, {r for d in figures for r in d["see"]} if film["shots"] else set(named(film)) if drawn else {n for n, p in people.items() if "body" in p})
    for s in film["shots"]:
        for e, end in (("first", ""), ("last", "end")):
            if e not in s: continue
            d = s[e]; mend = [dict(out=picture(s, e), prompt=MEND % (" Image 2 is the same place with a mannequin: the hand has the pose, the size and the fingers of the mannequin's hand." if "bodies" in d else "") + say(film, film["style"].strip()), seed=d.get("use", d["seeds"][0]), refs=[picture(s, e, whole=False)], mend=d["mend"])] if "mend" in d else []
            if d.get("fingers") == "figure": mend = [dict(out=picture(s, e), seed=0, refs=[picture(s, e, whole=False)], hands="figure")]
            if "bodies" in d:
                r = stands(film, d); N = sorted(d["bodies"], key=lambda n: d["see"].index(n)); w = stage.who(d["bodies"], people); how = dict(bodies=d["bodies"], people={n: {"body": people[n].get("body", {})} for n in N}, place={k: film["places"][r][k] for k in sorted(stage.GROUND)}, **({"view": d["view"]} if "view" in d else {}))
                words = "Image 1 is a rough layout" + f' with {len(N)} mannequin{"" if len(N) == 1 else "s"}. Turn it into a finished film frame. ' + " ".join(f'{w[n][0].upper() + w[n][1:]} becomes the person of image {k + 2}, {people[n]["is"]}.' + (" Seen from behind: we see the back of the clothes, and nothing of their front." if stage.behind(d["bodies"][n]) else "") for k, n in enumerate(N)) + POSES + (" Exactly one person" if len(N) == 1 else f" Exactly {len(N)} people, each") + " with two arms and two legs. "
                J += [dict(out=f'{s["id"]}_{end}{q}.png', prompt=words + say(film, d["draw"].strip()) + " " + say(film, film["style"].strip()), seed=q, refs=[empty(film, r)] + [cast(n) for n in N], stage=how) for q in d["seeds"]] + [dict(j, stage=how) for j in mend]; continue
            refs = [f"{r}.png" for r in d.get("see", [])]; more = where(film, d)
            p = s if "first" in s else before(film, s) if end else None
            if end: refs = [picture(p, "first" if p is s else "last", "" if "bodies" in p["first" if p is s else "last"] else photo)] + [f"{r}.png" for r in d.get("see", []) if r in people]; more += " The same place, light, clothes and camera as in the first picture, a moment later."        # it shows the place already
            J += [dict(out=f'{s["id"]}_{end}{q}{photo}.png', prompt=say(film, d["draw"].strip()) + more + st, seed=q, refs=refs) for q in d["seeds"]]
            if drawn: J += [dict(out=f'{s["id"]}_{end}{q}.png', prompt=REDRAW + say(film, film["style"].strip()) + seen(film, d) + " Keep the composition, the poses, the hair, its colour and the light.", seed=q, refs=[f'{s["id"]}_{end}{q}.photo.png']) for q in d["seeds"]]
            J += mend
    return J


MEND = "Image 1 is a close view of a hand in a film frame. Paint image 1 again exactly as it is, with the same sleeve, skin, light, lines and background, but with a faultless human hand: four fingers and one thumb, no more and no fewer, each with its joints, growing out of this one wrist.%s Nothing else changes. "


POSES = " Keep exactly the poses, the places and the sizes of the bodies, every arm, leg, fist and foot, the direction in which each one looks, and the background as it is. Every hand has four fingers and one thumb, and is closed or open as the hand of the mannequin is."


def cast(n): return f"{n}.drawn.png"


def cast_jobs(film, names):
    """People and places as drawings, for the pictures that are painted over figures: the people before an empty wall, so that nothing but themselves comes along. In a realistic film only the people: the place is a photo already."""
    J = []; st = say(film, film["style"].strip())
    for n, p in named(film).items():
        if n in names and not anime(film):
            if n in film.get("people", {}): J.append(dict(out=cast(n), prompt=f'The same photograph of the same person, {p["is"]}. Keep the face, the hair, the skin, the clothes and the pose exactly as they are. Replace the background with an empty plain light grey studio wall. {st}', seed=p.get("seed", 1), refs=[f"{n}.png"]))
        elif n in names: J.append(dict(out=cast(n), prompt=REDRAW + st + (" Keep the composition and the light. Nobody is there." if n in film.get("places", {}) else f' It is {p["is"]}. Keep the face, the hair and the clothes. Replace the background with an empty plain light grey studio wall.'), seed=p.get("seed", 1), refs=[f"{n}.png"]))
    return J


def peopled(film, d):
    """Whether somebody is seen in a picture."""
    return any(r in film.get("people", {}) for r in d.get("see", []))


def stands(film, d):
    """The place in which the figures of a picture stand."""
    return next(r for r in d["see"] if r in film["places"])


def empty(film, place):
    """The picture of the place itself, with nobody in it."""
    return cast(place) if anime(film) else f"{place}.png"


def picture(s, e="first", photo="", whole=True):
    """The chosen picture on which a shot begins, or ends. whole: with its mended hands, or those of the figures."""
    return f'{s["id"]}_{"end" if e == "last" else ""}{s[e].get("use", s[e]["seeds"][0])}{photo or (".figure" if whole and s[e].get("fingers") == "figure" else ".mended" if whole and "mend" in s[e] else "")}.png'


def where(film, d):
    """The place, and that people have their size in it: left to itself the painter makes giants, and adds strangers."""
    L = [film["places"][r]["is"] for r in d.get("see", []) if r in film.get("places", {})]
    return f" The place: {'; '.join(L)}. Everybody has the natural size of a grown person in it: a door is a little taller than a man. Nobody else is there." if L else ""


def seen(film, d):
    """Who is in the shot, said again to the model that moves it: it invents what the start picture does not show."""
    who = [film["people"][r]["is"] for r in d.get("see", []) if r in film.get("people", {})]; alone = " Nobody else is there." if any(r in film.get("places", {}) for r in d.get("see", [])) else ""
    return (f" In the picture: {'; '.join(who)}. Their clothes and faces stay the same." if who else "") + alone


def take(shot, seed): return f"{shot}.{seed}.mp4"


def guided(film, s):
    """Whether the bodies are led from the first picture to the last (moves.py): the same people, in the same place."""
    d, e = opens(film, s), s.get("last", {}); return s.get("guide", True) and "bodies" in d and "bodies" in e and set(d["bodies"]) == set(e["bodies"]) and stands(film, d) == stands(film, e)


def led(film, s):
    """guided(), for a plan that may still have faults."""
    try: return guided(film, s)
    except (KeyError, TypeError, AttributeError, StopIteration, IndexError, ValueError, RecursionError): return False


def lead(film, s):
    """What a guided take is made from beside its pictures."""
    d, e = opens(film, s), s["last"]; r = stands(film, d); g = dict(bodies=[d["bodies"], e["bodies"]], people={n: {"body": film["people"][n].get("body", {})} for n in sorted(d["bodies"])}, place={k: film["places"][r][k] for k in ("ground", "horizon", "metre")})
    if "view" in d or "view" in e: g["views"] = [d.get("view"), e.get("view")]
    i = [q["id"] for q in film["shots"]].index(s["id"]); n = film["shots"][i + 1] if i + 1 < len(film["shots"]) else {}; runs = ["goes_on" in s and guided(film, before(film, s)), "goes_on" in n and guided(film, n)]
    if any(runs): g["runs"] = runs
    if "goes_on" in s: g["keep"] = KEEP
    return {"plate": empty(film, r), "model": "bodies", "guide": dict(g, **({"when": s["when"]} if "when" in s else {}))}


def take_jobs(film):
    mo = " " + say(film, film["motion"].strip()); no = film.get("avoid", "")
    def start(s):
        """A shot that goes on is made by the model that can be shown several pictures, whatever moves the others."""
        if "goes_on" not in s: return {"first": picture(s)}
        q, to = joined(film, s); return {"before": take(before(film, s)["id"], q), "to": to, "keep": KEEP, "model": "bodies"}
    return [dict(out=take(s["id"], q), **{**start(s), **({"last": picture(s, "last")} if "last" in s else {}), **(lead(film, s) if guided(film, s) else {"model": "anime"} if anime(film) and "goes_on" not in s else {})}, prompt=("Japanese anime style, " if anime(film) else "") + say(film, s["move"].strip()) + mo + seen(film, {"see": list(dict.fromkeys(opens(film, s).get("see", []) + s.get("last", {}).get("see", [])))}), no=no, frames=s["frames"], seed=q)
            for s in film["shots"] for q in s["takes"]]


def finish_job(c, film=None):
    """Named by what it shows, not by its place: a part that moves in the cut is not made again."""
    fps = float(c.get("fps", FPS)); how = dict(picks=held(c)) if anime(film) else {}; name = f'{fps:g}' + (f'.on{c.get("step", 2)}{"b" if c.get("blow") else ""}' if how else "")
    if how and c.get("fingers") == "figure": s = next(s for s in film["shots"] if s["id"] == c["shot"]); how.update(guide=lead(film, s)["guide"], of=s["frames"]); name += ".figure"          # of: how many pictures the movement has, whatever the clip has
    return dict(how, out=f'{c["shot"]}.{c["take"]}.{c["from"]}-{c["to"]}.{name}.mp4', clip=take(c["shot"], c["take"]), a=c["from"], b=c["to"], fps=fps, frames=length(c))


def finish_jobs(film):
    J = {}
    for c in film.get("cut", []): j = finish_job(c, film); J.setdefault(j["out"], j)
    return list(J.values())
