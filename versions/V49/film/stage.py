"""Where everybody stands, drawn by code: jointed figures in the picture of the place, before anything is painted.

A painter who is told in words that a fist lies on a jaw puts it anywhere. Here the plan says where the hips, the hands and the
feet are, in metres, or what they touch ("boy.jaw"); elbows, knees and sizes follow from the length of the bones and from the
measure of the place. The painter then only turns the figures into people, and keeps their poses.

A shot's "first" or "last" may have
 "bodies": {person: {"looks": "right", "left" or "us", "hip": [x, y], "lean": degrees to where he looks (below 0: back; 90: lies on
    his face, -90: on his back), "nod": the same for the head alone, "hands": [near, far], "feet": [near, far], each [x, y] or
    "person.part"; near is the side towards us (of one who looks at us: the left of the picture); "elbows", "knees": [1 or -1, 1 or -1], -1 bends
    them the other way; "front": the higher number is drawn over the other; "back": metres further away from us}},
 "view": {"at": [x, y], "wide": metres}: the camera goes nearer. Without it the whole place is seen.
x begins at the left edge of the place, y at the ground. A place has "ground": how far down the picture they stand (0..1), "horizon": how far
down the lines of the street meet, and "metre": the length of a metre there, as a part of the picture's height; measure it on a door.
A person has "body": {"tall": metres, "wide": 1, "skin", "hair", "beard", "top", "legs", "shoes": "#rrggbb"; no "hair": bald}."""
import re
import cv2
import numpy as np

LOOK = {"tall": 1.78, "wide": 1, "skin": "#d2a07d", "hair": None, "beard": None, "top": "#777777", "legs": "#2c3038", "shoes": "#1c1c1c"}
PARTS = ("head", "jaw", "neck", "chest", "stomach", "back", "hip", "hand_near", "hand_far", "elbow_near", "elbow_far", "knee_near", "knee_far", "foot_near", "foot_far")
ARM, LEG = (.172, .178), (.245, .240)               # upper and lower bone, as parts of the height
SIDES = ("near", "far")
BODY, VIEW, GROUND = {"looks", "hip", "lean", "nod", "hands", "feet", "elbows", "knees", "front", "back"}, {"at", "wide"}, {"ground", "horizon", "metre"}


def turn(v, deg):
    a = np.radians(deg); return np.array([v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a)])


def bend(a, b, l1, l2, side):
    """The middle joint and the end of a limb from a towards b. How much too far b lies, in metres."""
    d = b - a; r = float(np.linalg.norm(d)); far = max(0, r - l1 - l2); u = d / r if r > 1e-6 else np.array([0., -1.]); r = min(max(r, abs(l1 - l2) + 1e-3), (l1 + l2) * .9995)
    c = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r); return a + u * l1 * c + np.array([-u[1], u[0]]) * side * l1 * max(0, 1 - c * c) ** .5, a + u * r, far


def hue(c):
    """The word for a colour."""
    v = np.array(colour(c)[::-1]) / 255.; high, low = v.max(), v.min()
    if high < .25: return "black"
    if high - low < .13: return "white" if high > .85 else "light grey" if high > .62 else "grey" if high > .4 else "dark grey"
    h = (np.argmax(v) * 2 + (v[(np.argmax(v) + 1) % 3] - v[(np.argmax(v) + 2) % 3]) / (high - low)) % 6 * 60; dark = high < .55
    return "red" if h < 15 or h >= 345 else ("brown" if dark else "orange") if h < 36 else ("brown" if dark else "blond" if high - low < .6 else "yellow") if h < 65 else "green" if h < 165 else "blue" if h < 255 else "violet" if h < 300 else "pink"


def who(bodies, people):
    """{person: how his figure is told from the others}: by its side, its clothes and its hair."""
    J = joints(bodies, people)[0]; N = sorted(bodies, key=lambda n: J[n]["head"][0]); at = [""] if len(N) == 1 else ["at the left", "at the right"] if len(N) == 2 else ["at the left", *["in the middle"] * (len(N) - 2), "at the right"]; W = {}
    for n, a in zip(N, at):
        L = {**LOOK, **people[n].get("body", {})}; has = [f'the {hue(L["top"])} top'] + [f"the {hue(L[k])} {k}" for k in ("hair", "beard") if L[k]] + ([] if L["hair"] else ["the bald head"]); W[n] = f'the jointed dummy {a + ", " if a else ""}with {", ".join(has[:-1])} and {has[-1]}'
    return W


def joints(bodies, people):
    """{person: {part: [x, y] in metres}}, and what cannot be reached: [sentence]."""
    J = {}; tall = {n: {**LOOK, **people[n].get("body", {})}["tall"] for n in bodies}; short = []
    for n, p in bodies.items():
        H = tall[n]; f = {"right": 1, "left": -1, "us": 0}[p["looks"]]; g = f or 1; up = turn([0, 1.], -g * p.get("lean", 0)); ahead = np.array([up[1], -up[0]]) * f; hip = np.array(p["hip"], float); neck = hip + up * .30 * H
        hu = turn(up, -g * p.get("nod", 0)); ha = np.array([hu[1], -hu[0]]) * f; head = neck + up * .03 * H + hu * .085 * H
        J[n] = dict(hip=hip, neck=neck, head=head, jaw=head + (ha * .052 - hu * .035) * H, chest=neck - up * .09 * H + ahead * .078 * H, stomach=hip + up * .10 * H + ahead * .068 * H, back=hip + up * .2 * H - ahead * .075 * H, up=up, hu=hu, ha=ha)
        for q in SIDES:
            for a in ("hand_", "foot_", "elbow_", "knee_"): J[n][a + q] = hip.copy()
    for last in (0, 0, 0, 1):                       # a hand may hold a hand that is itself put somewhere
        for n, p in bodies.items():
            H = tall[n]; j = J[n]; f = {"right": 1, "left": -1, "us": 0}[p["looks"]]; side = np.array([j["up"][1], -j["up"][0]])
            for k, q in enumerate(SIDES):
                o = side * (2 * k - 1) if not f else side * 0; s = 1 - 2 * k if not f else f
                for limb, mid, start, bones, to, way in (("hand_", "elbow_", j["neck"] - j["up"] * .02 * H + o * .10 * H, ARM, p["hands"][k], -s * p.get("elbows", (1, 1))[k]), ("foot_", "knee_", j["hip"] + o * .05 * H, LEG, p["feet"][k], s * p.get("knees", (1, 1))[k])):
                    if isinstance(to, str):
                        m, part = to.split("."); t = J[m][part]; d = start - t; r = np.linalg.norm(d); gap = (.045 if limb == "foot_" else .022) * H; end = t + d / r * gap if r > gap else t
                    else: end = np.array(to, float) + (0, .045 * H if limb == "foot_" else 0)
                    j[mid + q], j[limb + q], far = bend(start, end, bones[0] * H, bones[1] * H, way)
                    if last and far > .03: short.append(f'{n}: the {q} {limb[:-1]} is {far:.2f} metres short of {to if isinstance(to, str) else list(to)}')
    return J, short


def colour(c, k=1.0): return [min(255, int(int(c[i:i + 2], 16) * k)) for i in (5, 3, 1)]


JUMP = .6                                           # metres that somebody may have moved between two shots


def camera(place, view, size):
    """Turns a point, [x, y] in metres, and how much further back it lies into a point of the picture. .corner, .full: which part of the whole place is seen."""
    g, hor, m = place["ground"], place["horizon"], place["metre"]; W = 16 / 9 / m; w, h = size; full = np.array([w, h]) * (W / min(view["wide"], W) if view else 1.)
    corner = np.clip([view["at"][0] / W * full[0] - w / 2, (g - view["at"][1] * m) * full[1] - h / 2], 0, full - (w, h)) if view else np.zeros(2)

    def see(v, back=0): s = see.size(back); return np.array([(.5 + (v[0] / W - .5) * s) * full[0], (hor + (g - hor) * s) * full[1] - v[1] * see.metre(back)]) - corner
    see.size = lambda back: .55 * W / (.55 * W + back)                          # how much smaller he is who stands further back
    see.metre = lambda back=0: m * full[1] * see.size(back); see.full, see.corner = full, corner; return see


def draw(plate, bodies, people, place, view=None, size=(1280, 720)):
    """The place with the figures in it. plate: its picture, or none."""
    w, h = size[0] * 2, size[1] * 2; see = camera(place, view, (w, h)); full, (x0, y0) = see.full, see.corner; hor = place["horizon"]
    if plate is None: plate = np.full((720, 1280, 3), 90, np.uint8); plate[int(720 * hor):] = 120
    I = cv2.warpAffine(plate, np.float32([[full[0] / plate.shape[1], 0, -x0], [0, full[1] / plate.shape[0], -y0]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); J, _ = joints(bodies, people)
    for n in bodies:
        j = J[n]; k = bodies[n].get("back", 0); S = see.metre(k); X = [j[q][0] for q in ("hip", "foot_near", "foot_far", "neck")]; c = see(((min(X) + max(X)) / 2, 0), k)
        O = I.copy(); cv2.ellipse(O, tuple(np.int32(c).tolist()), (int(((max(X) - min(X)) / 2 + .2) * S), int(.07 * S)), 0, 0, 360, (8, 8, 8), -1, cv2.LINE_AA); I = cv2.addWeighted(O, .5, I, .5, 0)
    for n in sorted(bodies, key=lambda n: (-bodies[n].get("back", 0), bodies[n].get("front", 0))):
        p = bodies[n]; j = J[n]; L = {**LOOK, **people[n].get("body", {})}; H = L["tall"]; f = {"right": 1, "left": -1, "us": 0}[p["looks"]]; b = L["wide"]; S = see.metre(p.get("back", 0)); px = lambda v: see(v, p.get("back", 0))

        def cap(a, q, ra, rq, c, dark=1.0, edge=True):
            """A rounded piece from a to q, with an outline and a light side."""
            a, q = px(a), px(q); ra, rq = ra * H * S, rq * H * S; d = q - a; v = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
            for t, x, o in ((1, colour(c, .4 * dark), 0), (.88, colour(c, dark), 0), (.42, colour(c, 1.2 * dark), 1)) if edge else ((1, colour(c, dark), 0),):
                o = np.array([-.2, -.28]) * min(ra, rq) * o; cv2.fillConvexPoly(I, np.int32([a + v * ra * t + o, q + v * rq * t + o, q - v * rq * t + o, a - v * ra * t + o]), x, cv2.LINE_AA)
                for e, r in ((a, ra), (q, rq)): cv2.circle(I, tuple(np.int32(e + o).tolist()), max(1, int(r * t)), x, -1, cv2.LINE_AA)

        def arm(q, dark):
            o = np.array([j["up"][1], -j["up"][0]]) * (.10 * H * (1 if q == "far" else -1) if not f else 0); e, a = j["elbow_" + q], j["hand_" + q]
            cap(j["neck"] - j["up"] * .02 * H + o, e, .036 * b, .03 * b, L["top"], dark); cap(e, a, .03 * b, .023 * b, L["top"], dark); cap(a, a + (a - e) * .08, .027, .027, L["skin"], dark)

        def leg(q, dark):
            o = np.array([j["up"][1], -j["up"][0]]) * (.05 * H * (1 if q == "far" else -1) if not f else 0); kn, a = j["knee_" + q], j["foot_" + q]; v = (a - kn) / (np.linalg.norm(a - kn) + 1e-6); t = np.array([-v[1], v[0]]) * f
            cap(j["hip"] + o, kn, .052 * b, .038, L["legs"], dark); cap(kn, a, .036, .026, L["legs"], dark); cap(a + v * .02 * H - t * .02 * H, a + v * .025 * H + t * .085 * H, .022, .019, L["shoes"], dark)
        up, hu, ha, head = j["up"], j["hu"], j["ha"], j["head"]; side = np.array([hu[1], -hu[0]])
        if f: arm("far", .72); leg("far", .72)
        else: leg("near", 1); leg("far", 1)
        cap(j["neck"], head, .032, .032, L["skin"], .85)
        if f: cap(j["hip"], j["neck"] - up * .035 * H, .062 * b, .08 * b, L["top"])
        else:
            for o in (-1, 1): cap(j["hip"] + side * o * .02 * H, j["neck"] + (side * o * .055 - up * .03) * H, .065 * b, .062 * b, L["top"], edge=o < 0)
        if f: leg("near", 1)
        if L["hair"]: cap(head + (hu * .02 - ha * .014) * H, head + (hu * .012 - ha * .018) * H, .066, .062, L["hair"])
        cap(head + hu * .012 * H + ha * .006 * H, head - hu * .032 * H + ha * .018 * H, .057, .042, L["skin"])
        if L["hair"]:
            for o in (-.02, .0, .02) if f else (-.034, 0, .034): cap(head + (hu * .058 + (ha if f else side) * o) * H, head + (hu * .04 + (ha if f else side) * (o + (.018 if f else 0))) * H, .02, .012, L["hair"], edge=False)
        if L["beard"]:
            for o in (0,) if f else (-.02, .02): cap(head + (ha * .022 - hu * .036 + side * o * (not f)) * H, head + (ha * .044 - hu * .046 + side * o * .5 * (not f)) * H, .029, .021, L["beard"], edge=False)
        if f: cap(head + ha * .058 * H - hu * .002 * H, head + ha * .066 * H - hu * .010 * H, .009, .010, L["skin"])
        for o in (0,) if f else (-.021, .021): e = head + (ha * .042 + hu * .010 + side * o * (not f)) * H; cap(e, e, .007, .007, "#101010", edge=False)
        for q in ("far", "near") if not f else ("near",): arm(q, 1)
    return cv2.resize(I, size, interpolation=cv2.INTER_AREA)


def ruler(plate, place, size=(1280, 720)):
    """The place with its measures: the line of the horizon, a mark for every metre, and three people of 1.80. If a door beside them looks wrong, "metre" is."""
    W = 16 / 9 / place["metre"]; X = [W * k / 4 for k in (1, 2, 3)]; one = lambda x: {"looks": "us", "hip": [x, .95], "hands": [[x - .3, .85], [x + .3, .85]], "feet": [[x - .1, 0], [x + .1, 0]]}
    I = draw(plate, {str(k): one(x) for k, x in enumerate(X)}, {str(k): {"body": {"tall": 1.8, "top": "#c03030"}} for k in range(3)}, place, None, size); see = camera(place, None, size)
    y = int(place["horizon"] * size[1]); cv2.line(I, (0, y), (size[0], y), (0, 255, 255), 2)
    for k in range(int(W) + 1): x, y = np.int32(see((k, 0))).tolist(); cv2.line(I, (x, y - 14), (x, y + 14), (0, 255, 255), 3); cv2.putText(I, str(k), (x + 5, y + 14), 0, .8, (0, 255, 255), 2, cv2.LINE_AA)
    return I


def spot(part, bodies, people, place, view=None):
    """Where "person.part" is in the picture, [x, y] in parts of it."""
    n, q = part.split("."); v = joints(bodies, people)[0][n][q]; X, Y = camera(place, view, (1, 1))(v, bodies[n].get("back", 0)); return [float(np.clip(X, 0, 1)), float(np.clip(Y, 0, 1))]


def touches(bodies):
    """["person.part"] on which somebody else's hand or foot lies."""
    return {t for n, p in bodies.items() for t in p["hands"] + p["feet"] if isinstance(t, str) and t.split(".")[0] != n}


def looks_ok(w, v):
    """What is wrong with a person's "body"."""
    if not isinstance(v, dict): return [f'{w}: "body" is not an object']
    F = [f'{w}, body: "{k}" is not known' for k in sorted(map(str, set(v) - set(LOOK)))]
    for k, low, high in (("tall", .8, 2.3), ("wide", .6, 1.6)):
        if k in v and not (num(v[k]) and low <= v[k] <= high): F.append(f"{w}, body: {k} from {low} to {high}")
    return F + [f'{w}, body: {k} is a colour such as "#26262a"' for k in ("skin", "hair", "beard", "top", "legs", "shoes") if k in v and not (v[k] is None and k in ("hair", "beard")) and not (isinstance(v[k], str) and re.fullmatch("#[0-9a-fA-F]{6}", v[k]))]


def place_ok(w, v):
    """What is wrong with the measures of a place."""
    if not GROUND & set(v): return []
    if not GROUND <= set(v): return [f'{w}: "ground", "horizon" and "metre" belong together']
    if not all(num(v[k]) for k in GROUND) or not (0 <= v["horizon"] < v["ground"] <= 1 and .05 <= v["metre"] <= 2): return [f'{w}: "horizon" lies above "ground" (0..1, counted from the top), and "metre" is from 0.05 to 2 of the picture\'s height']
    return []


def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e4


def faults(w, d, film):
    """What is wrong with the figures of one picture. Its people and places have no faults of their own."""
    F = []; people, places = film.get("people", {}), film.get("places", {}); B = d.get("bodies"); see = d.get("see", []); point = lambda v: isinstance(v, list) and len(v) == 2 and all(num(x) and abs(x) < 100 for x in v)
    if "bodies" in d and film.get("kind") != "anime": return [f"{w}: only the pictures of an anime film are painted over figures"]
    if "bodies" not in d: return [f'{w}: "view" needs "bodies"'] if "view" in d else []
    if not isinstance(B, dict) or not B or not all(isinstance(p, dict) for p in B.values()): return [f'{w}: bodies is {{person: {{"looks", "hip", "lean", "hands", "feet"}}}}']
    if set(B) != {r for r in see if r in people}: return [f'{w}: "bodies" are of those whom "see" names: {", ".join(sorted(set(B) ^ {r for r in see if r in people}))}']
    if [r in places and GROUND <= set(places[r]) for r in see if r in places] != [True]: return [f'{w}: bodies stand in one place that has "ground", "horizon" and "metre"']
    v = d.get("view")
    if "view" in d and not (isinstance(v, dict) and set(v) == VIEW and point(v["at"]) and num(v["wide"]) and .5 <= v["wide"] <= 50): F.append(f'{w}: a view is {{"at": [x, y], "wide": metres}}')
    for n, p in B.items():
        u = f"{w}, {n}"; F += [f'{u}: "{k}" is not known' for k in sorted(map(str, set(p) - BODY))]
        if p.get("looks") not in ("right", "left", "us"): F.append(f'{u}: looks "right", "left" or "us"')
        if not point(p.get("hip")): F.append(f"{u}: hip is [x, y] in metres")
        for k, low, high in (("lean", -180, 180), ("nod", -60, 60), ("front", -9, 9), ("back", 0, 50)):
            if k in p and not (num(p[k]) and low <= p[k] <= high): F.append(f"{u}: {k} from {low} to {high}")
        for k in ("elbows", "knees"):
            if k in p and not (isinstance(p[k], list) and len(p[k]) == 2 and all(x in (1, -1) for x in p[k])): F.append(f"{u}: {k} are [1 or -1, 1 or -1]")
        for k in ("hands", "feet"):
            if not isinstance(p.get(k), list) or len(p[k]) != 2: F.append(f"{u}: {k} are two: [near, far]"); continue
            for t in p[k]:
                if isinstance(t, str):
                    m, _, q = t.partition(".")
                    if m not in B or q not in PARTS: F.append(f'{u}: "{t}" is no part of a body here: {", ".join(PARTS)}')
                    elif m != n and B[m].get("back", 0) != p.get("back", 0): F.append(f"{u}: {m} stands nearer or further away and cannot be touched")
                elif not point(t): F.append(f'{u}: {k} are [x, y] or "person.part"')
    if F: return F
    J, short = joints(B, people); F = [f"{w}, {x}" for x in short + hidden(B, people)]; see = camera(places[next(r for r in d["see"] if r in places)], v, (1, 1))
    for n in B:
        x, y = see(J[n]["head"], B[n].get("back", 0))
        if not (0 <= x <= 1 and 0 <= y <= 1): F.append(f"{w}: the head of {n} is outside the picture")
        low = min(J[n][q][1] for q in PARTS)
        if low < -.1: F.append(f"{w}: {n} is {-low:.2f} metres in the ground")
    return F


def hidden(bodies, people):
    """[sentence] for every hand that lies behind a body. The painter, who sees one hand, adds a third. One that touches somebody may lie there."""
    J, _ = joints(bodies, people); F = []

    def off(p, a, b): t = np.clip(np.dot(p - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1); return np.linalg.norm(p - a - t * (b - a))
    for n, p in bodies.items():
        for k, q in enumerate(SIDES):
            if isinstance(p["hands"][k], str): continue
            for m, o in bodies.items():
                before = q == "far" and p["looks"] != "us" if m == n else o.get("back", 0) == p.get("back", 0) and o.get("front", 0) > p.get("front", 0); j = J[m]; L = {**LOOK, **people[m].get("body", {})}
                if before and min(off(J[n]["hand_" + q], j["hip"], j["neck"]) - .085 * L["tall"] * L["wide"], off(J[n]["hand_" + q], j["head"], j["head"]) - .05 * L["tall"]) < 0: F.append(f'the {q} hand of {n} is hidden behind {"her or him" if m == n else m}: the painter would add a third. Put it in the open')
    return F


def follows(film):
    """Between two shots nobody may change sides or jump. A shot that shows somebody nowhere is passed over."""
    F = []; at = {}
    for s in film["shots"]:
        for e in ("first", "last"):
            B = (s.get(e) or {}).get("bodies")
            if not B: continue
            H = {n: p["hip"][0] for n, p in B.items()}; place = [r for r in s[e]["see"] if r in film.get("places", {})]
            if e == "first":
                for n, x in H.items():
                    if n in at and at[n][2] == place and abs(at[n][0] - x) > JUMP: F.append(f'shot {s["id"]}: {n} is {abs(at[n][0] - x):.1f} metres from where shot {at[n][1]} left him')
                N = sorted(n for n in H if n in at and at[n][2] == place)
                F += [f'shot {s["id"]}: {a} and {b} have changed sides since shot {at[a][1]}' for i, a in enumerate(N) for b in N[i + 1:] if (at[a][0] - at[b][0]) * (H[a] - H[b]) < 0]
            at.update({n: (x, s["id"], place) for n, x in H.items()})
    return F
