"""Where everybody stands, drawn by code: human bodies (human.py) in the picture of the place, before anything is painted.

A painter who is told in words that a fist lies on a jaw puts it anywhere. Here the plan says where the hips, the hands and the
feet are, in metres, or what they touch ("boy.jaw"); elbows, knees, fingers and sizes follow from the bones of a real body and
from the measure of the place. The painter then only turns the figures into people, and keeps their poses.

A shot's "first" or "last" may have
 "bodies": {person: {"looks": "right", "left", "us", "away" or degrees (0 right, 45 half towards us, 90 us, 180 left, 270 away), "hip": [x, y], "lean": degrees to where he looks (below 0: back; 90: lies on
    his face, -90: on his back), "nod": the same for the head alone, "hands": [near, far], "feet": [near, far], each [x, y] or
    "person.part", or [x, y, metres towards us] (left out, a hand comes as near as its shoulder allows); near is the side towards us (of one who looks at us or away: the left of the picture);
    "curl": degrees by which the back itself is bent, from the hips to the shoulders (below 0: hollow); "chest" and "face": where these look, in the words of "looks", if not where the hips do
    (of one who leans: as if he stood); "wrists": [near, far], degrees to the side of the palm, below 0 to the back of the hand;
    "tilt", "ear": degrees by which the back and the head bend to the near side, below 0 to the far one; "shoulders": [near, far], degrees by which they are lifted (a shrug, an arm that reaches up), below 0 pulled down;
    "fingers": [near, far], each "fist", "grip", "loose", "open", "spread" or "point"; "elbows", "knees": [1 or -1, 1 or -1], -1 bends
    them the other way; "front": the higher number is drawn over the other; "back": metres further away from us}},
 "view": {"at": [x, y], "wide": metres}: the camera goes nearer. Without it the whole place is seen.
x begins at the left edge of the place, y at the ground. A place has "ground": how far down the picture they stand (0..1), "horizon": how far
down the lines of the street meet, and "metre": the length of a metre there, as a part of the picture's height; measure it on a door.
A person has "body": {"tall": metres, "wide": 1, "shape": "man", "strong", "woman" or "child", "cloth": how thick the top is, .012 (a leather jacket: .03), "skin", "hair", "beard", "top", "legs", "shoes": "#rrggbb"; no "hair": bald}."""
import json, re
import cv2
import numpy as np
try: from . import human
except ImportError: import human                      # on Modal they lie side by side

LOOK = {"tall": 1.78, "wide": 1, "shape": "man", "cloth": .012, "skin": "#d2a07d", "hair": None, "beard": None, "top": "#777777", "legs": "#2c3038", "shoes": "#1c1c1c"}
PARTS = ("head", "jaw", "neck", "chest", "stomach", "back", "hip", "hand_near", "hand_far", "elbow_near", "elbow_far", "knee_near", "knee_far", "foot_near", "foot_far")
SIDES = ("near", "far")
TURNS = {"right": 0, "us": 90, "left": 180, "away": 270}
BODY, VIEW, GROUND = {"looks", "hip", "lean", "nod", "hands", "feet", "elbows", "knees", "front", "back", "fingers", "curl", "chest", "face", "wrists", "tilt", "ear", "shoulders"}, {"at", "wide"}, {"ground", "horizon", "metre"}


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
        L = {**LOOK, **people[n].get("body", {})}; has = [f'the {hue(L["top"])} top'] + [f"the {hue(L[k])} {k}" for k in ("hair", "beard") if L[k]] + ([] if L["hair"] else ["the bald head"]); W[n] = f'the mannequin {a + ", " if a else ""}with {", ".join(has[:-1])} and {has[-1]}'
    return W


def angle(p, k="looks"):
    """Where the hips (looks), the chest or the face looks. What is not said follows the one below it."""
    v = p.get(k, p.get("chest", p["looks"])); return TURNS[v] if isinstance(v, str) else v


def behind(p):
    """Whether we see somebody's back rather than his chest, by 30 degrees or more. Not told so, the painter once gave such a man an open jacket."""
    return np.sin(np.radians(angle(p, "chest"))) < -.49


def turns(p):
    """How much further round than the hips the chest looks, and the face than the chest."""
    a, c = angle(p), angle(p, "chest"); return apart(c, a), apart(angle(p, "face"), c)


def apart(a, b): return (a - b + 180) % 360 - 180


def joints(bodies, people): return posed(bodies, people)[1:]


def posed(bodies, people):
    """{person: his body}, {person: {part: [x, y, metres towards us]}}, and what cannot be reached: [sentence]. Nobody changes what comes back: the same pose is asked for again and again, and kept."""
    key = json.dumps([bodies, {n: people[n].get("body", {}) for n in bodies}], sort_keys=True)
    if key not in posed.known:
        if len(posed.known) > 200: posed.known.clear()
        posed.known[key] = pose(bodies, people)
    return posed.known[key]


posed.known = {}


def pose(bodies, people):
    B, J, short = {}, {}, []
    for n, p in bodies.items():
        L = {**LOOK, **people[n].get("body", {})}; b = B[n] = human.Body(L["tall"], L["shape"], L["wide"], angle(p)).trunk([*p["hip"], 0.], p.get("lean", 0), p.get("nod", 0), p.get("curl", 0), *turns(p), p.get("tilt", 0), p.get("ear", 0), p.get("shoulders", (0, 0))); v = b.v / b.tall; mid = v[np.abs(v[:, 0]) < .012]

        def skin(h, way): m = mid[np.abs(mid[:, 1] - h) < .012]; return [0, h, (m[:, 2].max() if way > 0 else m[:, 2].min()) + way * .004]
        J[n] = dict(hip=np.array([*p["hip"], 0.]), neck=b.to("neck01"), head=b.spot([0, .935, .02], "head"), jaw=b.spot(skin(.885, 1), "head"), chest=b.spot(skin(.74, 1), "spine02"), stomach=b.spot(skin(.635, 1), "spine04"), back=b.spot(skin(.74, -1), "spine02"))
        for q in SIDES:
            for a in ("hand_", "foot_", "elbow_", "knee_"): J[n][a + q] = J[n]["hip"]
    for last in (0, 0, 0, 1):                       # a hand may hold a hand that is itself put somewhere
        for n, p in bodies.items():
            b, H = B[n], B[n].tall
            for k, q in enumerate(SIDES):
                x = b.side if q == "near" else "LR"["RL".index(b.side)]
                for limb, to in (("hand_", p["hands"][k]), ("foot_", p["feet"][k])):
                    foot = limb == "foot_"; start = b.to(("upperleg01." if foot else "upperarm01.") + x)
                    if isinstance(to, str):
                        m, part = to.split("."); t = J[m][part]; d = start - t; far = np.linalg.norm(d); gap = (.045 if foot else .02 if part.startswith("hand") else .024) * H; end = t + d / max(far, 1e-6) * min(gap, far)
                    else: end = np.array([to[0], to[1] + (.043 * H if foot else 0), to[2] if len(to) > 2 else start[2] * (1.1 if foot else .9) + (0 if foot else .06 * H * np.sin(np.radians(angle(p))))])
                    if foot: far = b.leg(x, end, p.get("knees", (1, 1))[k] < 0, not isinstance(to, str) and to[1] < .02); J[n]["foot_" + q], J[n]["knee_" + q] = b.to("foot." + x), b.to("lowerleg01." + x)
                    else: far = b.arm(x, end, p.get("fingers", ("loose", "loose"))[k], p.get("elbows", (1, 1))[k] < 0, p.get("wrists", (0, 0))[k], not isinstance(to, str) and len(to) < 3); J[n]["hand_" + q], J[n]["elbow_" + q] = b.spot((b.bone("wrist." + x) + b.palm(x)[0]) / H, "wrist." + x), b.to("lowerarm01." + x)
                    if last and far > .03: short.append(f'{n}: the {q} {limb[:-1]} is {far:.2f} metres short of {to if isinstance(to, str) else list(to)}')
    return B, J, short


def colour(c, k=1.0): return [min(255, int(int(c[i:i + 2], 16) * k)) for i in (5, 3, 1)]


WIDE = .36                                          # metres of a picture that are shown around a hand, and painted anew when it is mended
JUMP = .6                                           # metres that somebody may have moved between two shots


def camera(place, view, size):
    """Turns a point, [x, y] in metres, and how much further back it lies into a point of the picture. .corner, .full: which part of the whole place is seen."""
    g, hor, m = place["ground"], place["horizon"], place["metre"]; W = 16 / 9 / m; w, h = size; full = np.array([w, h]) * (W / min(view["wide"], W) if view else 1.)
    corner = np.clip([view["at"][0] / W * full[0] - w / 2, (g - view["at"][1] * m) * full[1] - h / 2], 0, full - (w, h)) if view else np.zeros(2)

    def see(v, back=0): s = see.size(back); return np.array([(.5 + (v[0] / W - .5) * s) * full[0] - corner[0], (hor + (g - hor) * s) * full[1] - v[1] * see.metre(back) - corner[1]])
    see.size = lambda back: .55 * W / (.55 * W + back)                          # how much smaller he is who stands further back
    see.metre = lambda back=0: m * full[1] * see.size(back); see.full, see.corner = full, corner; return see


PIECES = ("skin", "eyes", "legs", "shoes", "top", "beard", "hair")             # where two meet the later one covers the other


def dressed():
    """For every point of a body: which piece covers it, how thick that is, and to which limb it belongs, so that a line is drawn round each."""
    if not dressed.known:
        D = human.data(); v, _ = human.shape(); N = [str(n) for n in D["labels"]]; main = [N[i] for i in D["main"]]; u, f = v[:, 1], v[:, 2]; piece = np.zeros(len(v), int); thick = np.zeros(len(v)); part = np.zeros(len(v), int)
        for i, n in enumerate(main):
            x = 1 if n.endswith(".L") else 2
            if n.startswith(("finger", "metacarpal", "wrist")): part[i] = 4 + x
            elif n.startswith(("upperarm", "lowerarm")): piece[i], part[i] = 4, 2 + x
            elif n.startswith(("foot", "toe")): piece[i], part[i] = 3, 8 + x
            elif n.startswith(("upperleg", "lowerleg")): piece[i], part[i] = 2, 6 + x
            elif n.startswith("eye"): piece[i], part[i] = 1, 1
            elif n.startswith(("neck", "head")): part[i] = 1
            else: piece[i] = 2 if u[i] < .575 else 4
        thick[(piece == 2) | (piece == 3)] = .009; head = np.array([n == "head" for n in main]); side = np.abs(v[:, 0])
        piece[head & (((u > .955 + .3 * (f - .05)) & (u > .95)) | ((f < -.002) & (u > .892)) | ((f < .012) & (u > .93)))] = 6                                           # hair, with the ear and the forehead free
        piece[head & (((u < .889) & (f > .042)) | ((u < .907) & (side > .021) & (f > .024)) | ((u < .925) & (side > .034) & (f > .02) & (f < .04)) | ((u > .8995) & (u < .907) & (side < .022) & (f > .08)))] = 5; dressed.known = piece, thick, part
    return dressed.known


dressed.known = None


def surface(b, L):
    """A posed and dressed body: its points, and of every triangle the piece, the limb and the light on it."""
    F = human.data()["faces"].astype(int); piece, thick, part = dressed(); v = b.skin()

    def normal(v): n = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); m = np.zeros_like(v); [np.add.at(m, F[:, k], n) for k in range(3)]; return m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-12)
    n = normal(v); piece = np.where((piece == 6) & (not L["hair"]) | (piece == 5) & (not L["beard"]), 0, piece); t = thick + np.array([0, 0, 0, 0, L["cloth"], .010, .022])[piece]; v = v + n * t[:, None]; n = normal(v)[F].mean(1); T = piece[F].max(1)
    return v, T, part[F].max(1), n @ np.array([-.45, .6, .66]), n[:, 2]


def pieces(bodies, people, see, B=None):
    """All that is seen of the bodies, the furthest first: corners in 1/16 of a pixel, colours, and of which limb of whom (16 * number + limb + 1)."""
    B = B or posed(bodies, people)[0]; F = human.data()["faces"].astype(int); A = []
    for k, n in enumerate(sorted(bodies)):
        p = bodies[n]; L = {**LOOK, **people[n].get("body", {})}; v, T, limb, light, out = surface(B[n], L); back = p.get("back", 0); f = np.where(out > -.02)[0]
        C = np.array([[[25, 25, 25]] * 3 if c == "eyes" else [colour(L[c] or L["skin"], m) for m in (.55, .85, 1.12)] for c in PIECES]); z = v[F[f], 2]
        A.append((z.max(1) + z.mean(1) - 100 * back + 10 * p.get("front", 0), np.int32(see(v.T, back).T[F[f]] * 16), C[T[f], np.digitize(light[f], (.12, .62))], limb[f] + 16 * k + 1))
    z, q, c, m = (np.concatenate(x) for x in zip(*A)); o = np.argsort(z, kind="stable"); return q[o], c[o], m[o], B


def worn(bodies, people, see, size, B=None):
    """{person: {"top", "legs", "hair", "beard", "skin": where that is seen in the picture}}, a little inside its edges, which a painter moves."""
    B = B or posed(bodies, people)[0]; F = human.data()["faces"].astype(int); A = []; N = sorted(bodies)
    for k, n in enumerate(N):
        p = bodies[n]; v, T, _, _, out = surface(B[n], {**LOOK, **people[n].get("body", {})}); back = p.get("back", 0); f = np.where(out > -.02)[0]; z = v[F[f], 2]; A.append((z.max(1) + z.mean(1) - 100 * back + 10 * p.get("front", 0), np.int32(see(v.T, back).T[F[f]] * 16), T[f] + 16 * k + 1))
    z, q, m = (np.concatenate(x) for x in zip(*A)); o = np.argsort(z, kind="stable"); M = fill(np.zeros(size[::-1], np.uint8), q[o], m[o]); r = max(3, size[1] // 90 | 1); e = np.ones((r, r), np.uint8)
    return {n: {c: cv2.erode((M == 16 * k + 1 + i).astype(np.uint8), e, borderValue=0) > 0 for i, c in enumerate(PIECES) if c in ("top", "legs", "hair", "beard", "skin")} for k, n in enumerate(N)}


def fill(I, q, c):
    for a, b in zip(q, c.tolist()): cv2.fillConvexPoly(I, a, b, cv2.LINE_8, 4)
    return I


def draw(plate, bodies, people, place, view=None, size=(1280, 720), B=None):
    """The place with the figures in it. plate: its picture, or none. B: {person: his body}, if it is on its way from one pose to another."""
    w, h = size[0] * 2, size[1] * 2; see = camera(place, view, (w, h)); full, (x0, y0) = see.full, see.corner; hor = place["horizon"]
    if plate is None: plate = np.full((720, 1280, 3), 90, np.uint8); plate[int(720 * hor):] = 120
    I = cv2.warpAffine(plate, np.float32([[full[0] / plate.shape[1], 0, -x0], [0, full[1] / plate.shape[0], -y0]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); J, _ = joints(bodies, people)
    for n in bodies:
        j = J[n]; k = bodies[n].get("back", 0); S = see.metre(k); X = [B[n].to(q)[0] for q in ("root", "foot.L", "foot.R", "neck01")] if B else [j[q][0] for q in ("hip", "foot_near", "foot_far", "neck")]; c = see(((min(X) + max(X)) / 2, 0), k)
        O = I.copy(); cv2.ellipse(O, tuple(np.int32(c).tolist()), (int(((max(X) - min(X)) / 2 + .2) * S), int(.07 * S)), 0, 0, 360, (8, 8, 8), -1, cv2.LINE_AA); I = cv2.addWeighted(O, .5, I, .5, 0)
    q, c, m, _ = pieces(bodies, people, see, B); I = fill(np.ascontiguousarray(I), q, c); M = fill(np.zeros((h, w), np.uint8), q, m); k = np.ones((3, 3), np.uint8)
    line = (cv2.dilate(M, k) != cv2.erode(M, k)).astype(np.uint8); I[cv2.dilate(line, np.ones((2, 2), np.uint8)) > 0] = (16, 14, 14)                    # ink round every limb, so that the painter can tell them apart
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
    for k, low, high in (("tall", .8, 2.3), ("wide", .6, 1.6), ("cloth", 0, .08)):
        if k in v and not (num(v[k]) and low <= v[k] <= high): F.append(f"{w}, body: {k} from {low} to {high}")
    if "shape" in v and not (isinstance(v["shape"], str) and v["shape"] in human.SHAPES): F.append(f'{w}, body: shape is one of {", ".join(human.SHAPES)}')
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
        if not (isinstance(p.get("looks"), str) and p["looks"] in TURNS or num(p.get("looks")) and 0 <= p["looks"] <= 360): F.append(f'{u}: looks "right", "left", "us", "away" or degrees from 0 to 360')
        if "fingers" in p and not (isinstance(p["fingers"], list) and len(p["fingers"]) == 2 and all(isinstance(x, str) and x in human.FINGERS for x in p["fingers"])): F.append(f'{u}: fingers are two of {", ".join(human.FINGERS)}: [near, far]')
        if not point(p.get("hip")): F.append(f"{u}: hip is [x, y] in metres")
        for k in ("chest", "face"):
            if k in p and not (isinstance(p[k], str) and p[k] in TURNS or num(p[k]) and 0 <= p[k] <= 360): F.append(f'{u}: {k} looks where "looks" can: "right", "left", "us", "away" or degrees')
        low, high = human.LIMITS["wrist"]
        if "wrists" in p and not (isinstance(p["wrists"], list) and len(p["wrists"]) == 2 and all(num(x) and low <= x <= high for x in p["wrists"])): F.append(f"{u}: wrists are two numbers from {low} to {high}: [near, far]")
        low, high = human.LIMITS["shrug"]
        if "shoulders" in p and not (isinstance(p["shoulders"], list) and len(p["shoulders"]) == 2 and all(num(x) and low <= x <= high for x in p["shoulders"])): F.append(f"{u}: shoulders are two numbers from {low} to {high}: [near, far]")
        for k, low, high in (("tilt", -human.LIMITS["tilt"], human.LIMITS["tilt"]), ("ear", -human.LIMITS["ear"], human.LIMITS["ear"]), ("curl", *human.LIMITS["curl"]), ("lean", -180, 180), ("nod", *human.LIMITS["nod"]), ("front", -9, 9), ("back", 0, 50)):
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
                elif not (point(t) or isinstance(t, list) and len(t) == 3 and point(t[:2]) and num(t[2]) and abs(t[2]) < 3): F.append(f'{u}: {k} are [x, y] or "person.part"')
    if F: return F
    A, J, short = posed(B, people); F = [f"{w}, {x}" for x in short + strained(A, B) + hidden(B, people)]; see = camera(places[next(r for r in d["see"] if r in places)], v, (1, 1))
    for n in B:
        x, y = see(J[n]["head"], B[n].get("back", 0))
        if not (0 <= x <= 1 and 0 <= y <= 1): F.append(f"{w}: the head of {n} is outside the picture")
        low = min(J[n][q][1] for q in PARTS)
        if low < -.1: F.append(f"{w}: {n} is {-low:.2f} metres in the ground")
    return F


def strained(A, bodies):
    """[sentence] for every joint that would go further than a human one does. A: {person: his body}"""
    F = []
    for n, p in bodies.items():
        t, f = turns(p)
        for part, of, v, most in (("chest", "hips", t, human.LIMITS["chest"]), ("face", "chest", f, human.LIMITS["face"])):
            if abs(v) > most: F.append(f"{n}: the {part} looks {abs(v):.0f} degrees away from the {of}; nobody turns further than {most}")
        for q, x, v, most in A[n].strain(): F.append(f"{n}: the {'near' if x == A[n].side else 'far'} {q} would bend {abs(v):.0f} degrees; no human one goes beyond {abs(most)}")
    return F


def balance(A, bodies):
    """[sentence] for everybody who stands, sits or kneels in a way in which nobody can stay. No fault: who runs, strikes or falls is out of balance, and who holds on to another may be."""
    held = {t.split(".")[0] for n, p in bodies.items() for t in p["hands"] + p["feet"] if isinstance(t, str) and t.split(".")[0] != n} | {n for n, p in bodies.items() for t in p["hands"] + p["feet"] if isinstance(t, str) and t.split(".")[0] != n}; L = []
    for n in sorted(set(A) - held):
        v = A[n].skin(); low = v[v[:, 1] < max(0., v[:, 1].min()) + .08]
        if v[:, 1].min() > .05: continue                                            # in the air
        x, _, z = A[n].weight(); far = -cv2.pointPolygonTest(cv2.convexHull(np.float32(low[:, [0, 2]])), (float(x), float(z)), True); mid = low[:, 0].mean()
        if far > .06: L.append(f"{n} would fall" + (f' to the {"right" if x > mid else "left"}' if abs(x - mid) > abs(z - low[:, 2].mean()) else "") + f": his weight is {far:.2f} metres beyond what he stands on")
    return L


SEEN = .5                                           # so much of a hand has to be seen


def unseen(q, m, B, size, S=SEEN):
    """[(person, 0 near or 1 far)] of the hands of which less than the part S is seen. q, m, B: from pieces."""
    M = fill(np.zeros(size, np.uint8), q, m); H = [(n, k, 16 * i + (6 if (B[n].side == "L") == (k == 0) else 7)) for i, n in enumerate(sorted(B)) for k in (0, 1)]
    return [(n, k) for n, k, own in H if (M == own).sum() < S * (fill(np.zeros(size, np.uint8), q[m == own], m[m == own]) > 0).sum()]


def covered(bodies, people, place, view=None, size=(640, 360)):
    """{(person, "near" or "far")} of the hands that this very picture hides but for a quarter, as it may when they touch somebody or their owner stands further back."""
    q, _, m, B = pieces(bodies, people, camera(place, view, size)); return {(n, SIDES[k]) for n, k in unseen(q, m, B, size[::-1], .25)}


def strides(s):
    """A led body has one step in a shot; who goes further would slide."""
    A, B = s["first"]["bodies"], s["last"]["bodies"]; return [f'shot {s["id"]}: {n} goes {far:.2f} metres, and one step carries a person 1.4 at most. Make two shots of it, or let the model guess: "guide": false' for n in sorted(A) for far in [np.hypot(B[n]["hip"][0] - A[n]["hip"][0], B[n].get("back", 0) - A[n].get("back", 0))] if far > 1.4]


def hidden(bodies, people):
    """[sentence] for every hand of which more than half is behind a body. The painter, who sees no hand, adds a third. One that touches somebody may lie there."""
    key = json.dumps([bodies, people], sort_keys=True)
    if key not in hidden.known:
        S = 160; X = [p["hip"][0] for p in bodies.values()]; x0 = min(X) - 2; size = (int(3.5 * S), min(4000, int((max(X) - min(X) + 4) * S))); F = []
        for row in {p.get("back", 0) for p in bodies.values()}:                        # who stands further back may well be covered
            G = {n: {k: v for k, v in p.items() if k != "back"} for n, p in bodies.items() if p.get("back", 0) == row}
            if any(isinstance(t, str) and t.split(".")[0] not in G for p in G.values() for t in p["hands"] + p["feet"]): continue
            q, _, m, B = pieces(G, people, lambda v, back: np.array([(v[0] - x0) * S, (3 - v[1]) * S]))
            for n, k in unseen(q, m, B, size):
                if not isinstance(G[n]["hands"][k], str): F.append(f"the {SIDES[k]} hand of {n} is hidden behind a body: the painter would add a third. Put it in the open")
        hidden.known[key] = F
    return hidden.known[key]


hidden.known = {}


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
