"""A human body with its bones: true proportions, joints that bend the way joints do, and two hands with five fingers each.

The shape is Anny's (NAVER, Apache 2.0; its body comes from MakeHuman, CC0), baked once into human.npz by `python film/human.py`,
which needs `pip install anny`; to use it numpy is enough. Here a body is put into a pose and seen from any side.

World: x to the right, y up, z towards us, in metres. Body: l to its own left, u up, f to where it looks."""
import math, os
import numpy as np

SHAPES = {"man": dict(gender=0., age=.67, muscle=.55, weight=.5, height=.5, proportions=.6), "strong": dict(gender=0., age=.67, muscle=.95, weight=.6, height=.5, proportions=.6),
          "woman": dict(gender=1., age=.67, muscle=.5, weight=.45, height=.5, proportions=.6), "child": dict(gender=.5, age=.33, muscle=.5, weight=.5, height=.5, proportions=.5)}
FINGERS = {"fist": ((72, 98, 62), ((48, -40, 36), 44, 75)), "loose": ((22, 30, 18), ((0, 0, 0), 8, 10)), "open": ((-4, 2, 2), ((0, 0, 0), -4, -4)), "grip": ((48, 62, 38), ((24, -20, 0), 18, 25)),
           "spread": ((-8, 0, 0), ((0, 18, 0), -6, -6), (13, 4, -7, -18)), "point": (((-2, 2, 2), (76, 98, 60), (78, 98, 62), (78, 98, 62)), ((44, -34, 30), 40, 55))}
# How far the three joints of a finger bend, or of each of the four; the thumb: how its root turns about the hand's three axes, then its two joints; and how far each finger goes to the side of the thumb.
SIDE = {"L": 1, "R": -1}
SPINE = ("spine05", "spine04", "spine03", "spine02", "spine01")
LIMITS = {"curl": (-40, 80), "nod": (-75, 60), "chest": 40, "face": 80, "wrist": (-85, 80), "elbow": 150, "knee": 155, "hip": (-20, 130), "shoulder": 60,
          "tilt": 35, "ear": 45, "shrug": (-10, 30), "spread": (-30, 45), "ankle": (-50, 40), "forearm": 80, "upper arm": (-90, 90)}
# Degrees: the upper ends of the ranges that NASA holds for normal (OCHMO-STD-100.1A, page 82). People differ, so these are no hard borders. Only the knee
# goes further here: 135 by its own strength, but the weight of who kneels or crouches folds it more.
# The last two rows are the normal ranges of the American surgeons (AAOS: trunk and head to the side, thigh outwards and inwards, foot, forearm, upper arm about itself), and two go further for
# the same reason: the foot up (20 by itself, 40 under the weight of a step), and the upper arm inwards (70, and 20 more from the shoulder blade: a hand on one's own back).
_ = None


def data():
    global _
    if _ is None:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "human.npz")) as z: _ = {k: z[k] for k in z.files}
        _["at"] = {str(n): i for i, n in enumerate(_["labels"])}; _["ww"] = _["ww"].astype(np.float32); _["ww"] /= _["ww"].sum(1, keepdims=True)
        _["main"] = np.take_along_axis(_["wi"], _["ww"].argmax(1)[:, None], 1)[:, 0]
    return _


def unit(v): return v / max(1e-9, math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]))


def cross(a, b):
    """np.cross of two single vectors, many times as fast."""
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def frame(a, h):
    """The rotation whose first axis is a, and whose third lies as near to h as it can."""
    a = unit(a); h = unit(h - a * (a @ h)); return np.stack([a, cross(h, a), h], 1)


def about(axis, deg):
    x, y, z = unit(axis); t = np.radians(deg); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def shape(kind="man", wide=1.):
    """Its skin and the heads of its bones at rest, (l, u, f) for a body one metre tall. wide: below 1 thinner, above 1 heavier."""
    D = data(); t = np.clip(abs(wide - 1) / .6, 0, 1); to = "heavy" if wide > 1 else "thin"; v, b = (D[f"{kind}_{q}"].astype(np.float64) + t * (D[f"{kind}{to}_{q}"].astype(np.float64) - D[f"{kind}_{q}"]) for q in "vb")
    low = v[:, 1].min(); H = np.ptp(v[:, 1]); return (v - (0, low, 0)) / H, (b - (0, low, 0)) / H


def basis(angle):
    """[l, u, f] of a body that looks to an angle: 0 to the right of the picture, 90 at us, 180 to the left, 270 away."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle)); return np.array([[s, 0, c], [0, 1, 0], [-c, 0, s]])


def near(angle):
    """The body's own side that is nearer to us; of one who looks straight at us or away the one at the left of the picture."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle)); return "R" if c > .01 or abs(c) <= .01 and s > 0 else "L"


def limb(a, b, l1, l2, pole):
    """The middle joint and the end of a limb from a towards b; the middle joint goes to where the pole points. How much too far b lies."""
    d = b - a; r = float(np.linalg.norm(d)); far = max(0., r - l1 - l2); u = d / r if r > 1e-6 else np.array([0., -1., 0]); r = min(max(r, abs(l1 - l2) + 1e-3), (l1 + l2) * .998)
    p = pole - u * (pole @ u); p = unit(p) if np.linalg.norm(p) > 1e-3 else unit(cross(u, [0, 0, 1.]) + 1e-6); c = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r)
    return a + u * l1 * c + p * l1 * max(0, 1 - c * c) ** .5, a + u * r, far, unit(cross(p, u))


class Body:
    """One person. trunk() places the body and head, arm() and leg() a limb each; then skin() gives every point of the surface."""

    def __init__(s, tall=1.78, kind="man", wide=1., angle=0.):
        D = data(); v, b = shape(kind, wide); s.v, s.b, s.tall, s.at, s.side = v * tall, b * tall, tall, D["at"], near(angle); s.B = basis(angle); s.R = {}; s.P = {}; s.hip0 = (s.b[s.at["upperleg01.L"]] + s.b[s.at["upperleg01.R"]]) / 2

    def bone(s, n): return s.b[s.at[n]]

    def trunk(s, hip, lean=0., nod=0., curl=0., twist=0., turn=0., tilt=0., ear=0., shrug=(0., 0.)):
        """Degrees. lean: the whole trunk to where it looks; curl: the back from the hips to the shoulders; nod: the head; twist: how much further round than the hips
        the shoulders look; turn: the head, compared with the shoulders; tilt and ear: the back and the head to the near side. Each is shared out over the joints of the spine or the neck.
        shrug: how far the near and the far shoulder are lifted."""
        X = lambda deg: about(np.array([1., 0, 0]), deg); Y = lambda deg: about(np.array([0, 1., 0]), -deg); Z = lambda deg: about(np.array([0, 0, 1.]), -deg); k = SIDE[s.side]; tilt, ear = tilt * k, ear * k
        s.T = s.B @ X(lean); s.R["root"], s.P["root"] = s.T, np.array(hip, float) + s.T @ (s.bone("root") - s.hip0)
        for k, n in enumerate(SPINE): s.R[n] = s.T @ X(curl * (k + 1) / 5) @ Z(tilt * (k + 1) / 5) @ Y(twist * (k + 1) / 5)
        s.C = s.R[SPINE[-1]]                                       # the frame of the chest: arms and neck hang on it, legs on the hips
        for k, n in enumerate(("neck01", "neck02", "neck03", "head")): s.R[n] = s.C @ Y(turn * (k + 1) / 4) @ Z(ear * (k + 1) / 4) @ X(nod * (k + 1) / 4)
        for x, deg in zip((s.side, "LR"["RL".index(s.side)]), shrug): s.R["clavicle." + x] = s.C @ Z(-deg * SIDE[x])                              # the collarbone carries the shoulder
        s.chain(); return s

    def chain(s):
        """Every bone follows the one it hangs on, unless it was turned itself."""
        D = data()
        for i, n in enumerate(map(str, D["labels"])):
            if i == 0: continue
            p = str(D["labels"][D["parents"][i]]); s.R.setdefault(n, None); s.P[n] = s.P[p] + s.W(p) @ (s.b[i] - s.b[D["parents"][i]])

    def W(s, n):
        while s.R.get(n) is None: n = str(data()["labels"][data()["parents"][s.at[n]]])
        return s.R[n]

    def to(s, n): return s.P[n]

    def spot(s, at, bone="root"):
        """Where a point of the body at rest (parts of its height) is now."""
        return s.P[bone] + s.W(bone) @ (np.array(at) * s.tall - s.bone(bone))

    def arm(s, x, end, fingers="loose", up=False, wrist=0., free=False):
        """x: L or R; end: where the middle of the hand shall be. up: the elbow bends the other way. wrist: degrees to where the palm looks. free: nobody said how near to us the hand is, so that
        it may come nearer or go further back where the shoulder asks for it. How far it falls short."""
        S, E, H = ("upperarm01." + x, "lowerarm01." + x, "wrist." + x); a0, b0 = s.bone(E) - s.bone(S), s.bone(H) - s.bone(E); out = s.C[:, 0] * SIDE[x]; palm = s.palm(x); m = np.linalg.norm(palm[0])
        S0 = s.P[S]; inward = -out - np.array([0, .7, 0]); c, i = np.cos(np.radians(wrist)), np.sin(np.radians(wrist))              # the palm looks at the body, and downwards when the arm is stretched out
        aim = lambda F: (lambda q: (q[:, 0] * c + q[:, 2] * i, q[:, 2] * c - q[:, 0] * i))(frame(F, inward))                       # where the hand points and its palm looks, at the end of a forearm

        def reach(end, g=0):
            d = unit(end - S0); back = cross(s.C[:, 0], d) * (-1 if up else 1); pole = about(d, g) @ (back + .35 * out * (1 - abs(d @ out)) - np.array([0, .6, 0]) * abs(d @ s.C[:, 0]) * (-1 if up else 1))
            e, w, far, h = limb(S0, end - d * m, np.linalg.norm(a0), np.linalg.norm(b0), pole)
            for _ in range(20 if wrist else 4): e, w, far, h = limb(S0, end - aim(w - e)[0] * m, np.linalg.norm(a0), np.linalg.norm(b0), pole)              # without a bend the hand goes on in the line of the forearm
            return e, w, far, h

        def over(q):
            v, most = s.behind(x, q[0] - S0); t = s.rolled(x, q[0] - S0, q[1] - q[0]); low, high = LIMITS["upper arm"]; return max(v - most, 0 if t is None else max(low - t, t - high))
        best = reach(end)
        if over(best) > -2:                                                       # the shoulder is at its end: the elbow swings round, as little as it must, and rather down than up
            Q = [(abs(g) + 150 * max(0, (q[0] - S0)[1] / np.linalg.norm(a0) + .3) + (300 * z if z > 0 else -900 * z) + 1000 * max(0, q[2] - best[2]), over(q), q) for z in ((0, .08, -.08, .16, -.16, .24, -.24) if free else (0,)) for g in range(-170, 180, 10) for q in [reach(end + np.array([0, 0, z]) * s.tall / 1.78, g)]]
            best = min(Q, key=lambda t: (max(t[1], -2), t[0]))[2]
        e, w, far, h = best
        h0 = unit(cross(a0, b0)); A, F = e - S0, w - e; bend = cross(A, F); h = unit(bend) if np.linalg.norm(bend) > 1e-6 else h; s.R[S] = frame(A, h) @ frame(a0, h0).T; fore = frame(F, h) @ frame(b0, h0).T
        K, N = aim(F); t = s.twisted(x, A, F, N); t = 0 if t is None or abs(t) <= LIMITS["forearm"] else np.sign(t) * LIMITS["forearm"] - t                       # a forearm turns no further: the palm then looks where it can
        K, N = (about(F, t * SIDE[x]) @ v for v in (K, N)); hand = frame(K, N) @ frame(palm[0], palm[1]).T
        s.R[E] = fore; s.R["lowerarm02." + x] = half(fore, frame(F, about(F, t * SIDE[x]) @ inward if t else inward) @ frame(palm[0], palm[1]).T); s.R[H] = hand; s.fingers(x, fingers); s.chain(); return far

    def palm(s, x):
        """At rest: from the wrist to the middle of the hand, and where the palm looks."""
        b = lambda n: s.bone(f"finger{n}.{x}"); w = s.bone("wrist." + x); k = b("3-1") - w; n = cross(b("2-1") - b("5-1"), k) * SIDE[x]; n = unit(n); tip = (b("3-3") - b("3-2")) - unit(b("3-2") - b("3-1")) * ((b("3-3") - b("3-2")) @ unit(b("3-2") - b("3-1"))); return k * .95, n if n @ tip > 0 else -n

    def fingers(s, x, how):
        (bend, thumb, *side), W = FINGERS[how], s.R["wrist." + x]; n = s.palm(x)[1]; b = lambda q: s.bone(f"finger{q}.{x}"); bend = bend if isinstance(bend[0], tuple) else (bend,) * 4
        for f in range(2, 6):
            t = 0; axis = cross(b(f"{f}-2") - b(f"{f}-1"), n); Q = W @ about(n, side[0][f - 2] * SIDE[x]) if side else W
            for k in range(3): t += bend[f - 2][k]; s.R[f"finger{f}-{k + 1}.{x}"] = Q @ about(axis, t)
        k, n = unit(s.palm(x)[0]), s.palm(x)[1]; A = np.stack([k, unit(cross(n, k)) * SIDE[x], n], 1); (u, v, w), *more = thumb; t = 0; q = np.array([u, -v, w], float) * SIDE[x]               # a left hand is a right one in the mirror
        root = about(A @ q, np.linalg.norm(q)) if np.any(q) else np.eye(3); s.R["finger1-1." + x] = W @ root; axis = cross(b("1-3") - b("1-2"), n)
        for g, m in zip((2, 3), more): t += m; s.R[f"finger1-{g}.{x}"] = W @ root @ about(axis, t)

    def leg(s, x, end, back=False, flat=None):
        """end: the middle of the ankle. back: the knee bends the other way. flat: the sole lies on the ground; where the shin leans further over it than an ankle lets it, the heel comes up."""
        S, K, A = ("upperleg01." + x, "lowerleg01." + x, "foot." + x); a0, b0 = s.bone(K) - s.bone(S), s.bone(A) - s.bone(K); S0 = s.P[S]; h0 = np.array([1., 0, 0]); ball = s.bone("toe3-1." + x) - s.bone(A)
        for lift in range(0, 65, 4):
            if lift: to = end + sole @ ball - about(L, lift) @ sole @ ball
            else: to = end
            d = unit(to - S0); pole = -cross(s.T[:, 0], d) * (-1 if back else 1) + .12 * s.T[:, 0] * SIDE[x]; k, w, far, L = limb(S0, to, np.linalg.norm(a0), np.linalg.norm(b0), pole)
            turn = lambda v, r: frame(v, L) @ frame(r, h0).T
            s.R[S], s.R[K] = turn(k - S0, a0), turn(w - k, b0); shin = unit(k - w); toe = unit(-cross(s.T[:, 0], shin)) if abs(shin @ s.T[:, 0]) < .95 else s.T[:, 2]; toe = toe if toe @ (s.T[:, 2] + .8 * unit(pole)) >= 0 else -toe
            if flat: up = np.array([0, 1., 0]); toe = unit(np.array([toe[0], 0, toe[2]]) + 1e-6)
            else: up = unit(shin - toe * (shin @ toe))
            if not lift: sole = np.stack([cross(up, toe), up, toe], 1); L = sole[:, 0]                    # flat on the ground; it turns about the ball of the foot
            else: L = sole[:, 0]
            s.R[A] = about(L, lift) @ sole if lift else sole
            if not flat or np.degrees(np.arcsin(np.clip(s.R[A][:, 2] @ shin, -1, 1))) <= LIMITS["ankle"][1] - 2: break
        low = -np.degrees(np.arcsin(np.clip(s.R[A][:, 2] @ shin, -1, 1))) + LIMITS["ankle"][0]
        if flat and low > 0: s.R[A] = about(L, -low) @ s.R[A]                                                  # who lies with his legs drawn up does not press the toes down further than they go
        for t in range(1, 6): s.R.pop(f"toe{t}-1.{x}", 0)
        if lift: s.R.update({f"toe{t}-1.{x}": sole for t in range(1, 6)})                                      # the toes stay on the ground
        s.chain(); return far

    def ease(s, x):
        """Turns a foot that was left where no ankle lets it be back to the end of its range."""
        R = s.R["foot." + x]; shin = unit(s.P["lowerleg01." + x] - s.P["foot." + x]); v = float(np.degrees(np.arcsin(np.clip(R[:, 2] @ shin, -1, 1)))); low, high = LIMITS["ankle"]; t = np.clip(v, low, high) - v
        if abs(t) > .5: s.R["foot." + x] = about(R[:, 0], -t) @ R

    def behind(s, x, v):
        """How far an upper arm v points behind the plane of the chest, and how far it may: half as far if it also crosses behind the back."""
        l, _, f = unit(v) @ s.C; return float(np.degrees(np.arcsin(np.clip(-f, -1, 1)))), LIMITS["shoulder"] / (2 if l * SIDE[x] < -.05 else 1)

    def rolled(s, x, A, F):
        """How far an upper arm A is turned about itself, by where its forearm F goes: 0 forwards, as at a desk, 90 outwards, below 0 inwards. None where that cannot be told: a straight arm, or one held up."""
        A, F, down, out = unit(A), unit(F), -s.C[:, 1], s.C[:, 0] * SIDE[x]
        if A @ F > .94 or A @ down < -.7: return None
        v = cross(A, down); q = unit(F - A * (A @ F)); q = about(v, np.degrees(np.arctan2(np.linalg.norm(v), A @ down))) @ q if np.linalg.norm(v) > 1e-6 else q; return float(np.degrees(np.arctan2(q @ out, q @ s.C[:, 2])))

    def twisted(s, x, A, F, palm):
        """How far a forearm F is turned about itself, by where the palm looks: 0 with the thumb up. None of a straight arm."""
        A, F = unit(A), unit(F); h = cross(A, F) * SIDE[x]
        if A @ F > .94: return None
        h, p = unit(h), unit(palm - F * (palm @ F)); return float(np.degrees(np.arctan2(cross(h, p) @ F * SIDE[x], h @ p)))

    def strain(s):
        """[(joint, side, degrees, limit)] of the joints that would have to go further than a human joint does."""
        L = []; turn = lambda a, b: float(np.degrees(np.arccos(np.clip(unit(a) @ unit(b), -1, 1))))
        for x in "LR":
            a, e, w, h, k, f = (s.P[n + x] for n in ("upperarm01.", "lowerarm01.", "wrist.", "upperleg01.", "lowerleg01.", "foot."))
            bend = lambda T, v: float(np.degrees(np.arctan2(v @ T[:, 2], -v @ T[:, 1])))                      # 0: along the body, 90: forwards, below 0: backwards
            back, most = s.behind(x, e - a); thigh = bend(s.T, k - h) if abs(unit(k - h) @ s.T[:, 0]) < .8 else 0.
            out = float(np.degrees(np.arcsin(np.clip(unit(k - h) @ s.T[:, 0] * SIDE[x], -1, 1)))); toes = 90 - turn(s.W("foot." + x)[:, 2], k - f); roll = s.rolled(x, e - a, w - e); twist = s.twisted(x, e - a, w - e, s.W("wrist." + x) @ s.palm(x)[1])
            for n, v, low, high in (("leg to the side", out, *LIMITS["spread"]), ("foot", toes, *LIMITS["ankle"]), ("upper arm about itself", roll or 0, *LIMITS["upper arm"]), ("forearm about itself", twist or 0, -LIMITS["forearm"], LIMITS["forearm"]),
                                    ("elbow", turn(e - a, w - e), 0, LIMITS["elbow"]), ("knee", turn(k - h, f - k), 0, LIMITS["knee"]), ("shoulder", back, -90, most), ("hip", thigh, *LIMITS["hip"])):
                if not low - .5 <= v <= high + .5: L.append((n, x, v, low if v < low else high))
        return L

    def weight(s):
        """The middle of his weight. What each part weighs, and where its own middle lies, is from Winter, Biomechanics and Motor Control of Human Movement (4th edition, table 4.1)."""
        mid = lambda n: (s.P[n + "L"] + s.P[n + "R"]) / 2; top, hip = mid("upperarm01."), mid("upperleg01."); M = [(.497, hip, top, .5), (.081, s.P["neck01"], s.spot([0, .935, .02], "head"), 1.)]
        for x in "LR":
            hand = s.P["wrist." + x] + s.R["wrist." + x] @ s.palm(x)[0]
            M += [(w, s.P[a] if isinstance(a, str) else a, s.P[b] if isinstance(b, str) else b, u) for w, a, b, u in ((.028, "upperarm01." + x, "lowerarm01." + x, .436), (.016, "lowerarm01." + x, "wrist." + x, .43), (.006, "wrist." + x, hand, .506),
                  (.1, "upperleg01." + x, "lowerleg01." + x, .433), (.0465, "lowerleg01." + x, "foot." + x, .433), (.0145, "foot." + x, "toe3-1." + x, .5))]
        return sum(w * (a + (b - a) * u) for w, a, b, u in M) / sum(w for w, *_ in M)

    def rods(s):
        """{part: (one end, the other, how thick)}: the body as a few round rods, to see whether one goes through another."""
        if not hasattr(s, "thick"): s.thick = {}
        R = {}
        for n, a, b in [("trunk", "spine05", "spine01"), ("head", "head", None)] + [(f"{n} {x}", a + x, b + x) for x in "LR" for n, a, b in (("upper arm", "upperarm01.", "lowerarm01."), ("forearm", "lowerarm01.", "wrist."), ("hand", "wrist.", "finger3-1."), ("thigh", "upperleg01.", "lowerleg01."), ("shin", "lowerleg01.", "foot."), ("foot", "foot.", "toe3-1."))]:
            p, q = s.P[a], s.P[b] if b else s.spot([0, .945, .01], "head")
            if n not in s.thick:
                D = data(); own = [i for i, m in enumerate(D["labels"]) if str(m) in ({a, str(a).replace("01", "02")} if b else {"head"})] if n != "trunk" else [D["at"][m] for m in SPINE]; v = s.v[np.isin(D["main"], own)]; c = s.bone(a); d = (s.bone(b) if b else np.array([0, .945, .01]) * s.tall) - c
                u = np.clip((v - c) @ d / (d @ d), 0, 1); s.thick[n] = float(np.median(np.linalg.norm(v - c - u[:, None] * d, axis=1)))
            R[n] = p, q, s.thick[n]
        return R

    def skin(s):
        """Every point of the surface: it follows the bones that carry it."""
        D = data(); N = [str(n) for n in D["labels"]]; R = np.stack([s.W(n) for n in N]); P = np.stack([s.P[n] for n in N]) - np.einsum("kij,kj->ki", R, s.b); o = np.zeros_like(s.v)
        for c in range(D["wi"].shape[1]): i, w = D["wi"][:, c], D["ww"][:, c:c + 1]; o += w * (np.einsum("vij,vj->vi", R[i], s.v) + P[i])
        return o


def apart(p, q, r, t):
    """How far the lines from p to q and from r to t are from each other where they are nearest."""
    a, b, c = q - p, t - r, p - r; A, B, C, D, E = a @ a, a @ b, b @ b, a @ c, b @ c; k = A * C - B * B; u = np.clip((B * E - C * D) / k, 0, 1) if k > 1e-9 else 0.; v = np.clip((B * u + E) / max(C, 1e-9), 0, 1); u = np.clip((B * v - D) / max(A, 1e-9), 0, 1)
    return float(np.linalg.norm(c + a * u - b * v))


def half(a, b):
    """The turn midway between two."""
    q = a.T @ b; t = np.degrees(np.arccos(np.clip((np.trace(q) - 1) / 2, -1, 1))); v = np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]); return a @ about(v, t / 2) if np.linalg.norm(v) > 1e-6 else a


def bake(to):
    """Writes human.npz anew from Anny: every shape as it is, thin and heavy."""
    import anny, torch
    m = anny.Anny().to(dtype=torch.float32); P = torch.eye(4)[None, None].repeat(1, m.bone_count, 1, 1); R = {}; q = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
    for n, k in SHAPES.items():
        for w, x in (("thin", .15), ("", k["weight"]), ("heavy", .9)): o = m(pose_parameters=P, phenotype_kwargs=dict(k, weight=x)); R[f"{n}{w}_v"] = q(o["rest_vertices"][0].numpy()).astype(np.float16); R[f"{n}{w}_b"] = q(o["rest_bone_heads"][0].numpy()).astype(np.float32)
    np.savez_compressed(to, faces=m.faces.numpy().astype(np.uint16), parents=np.array(m.bone_parents, np.int16), labels=np.array(m.bone_labels), wi=m.vertex_bone_indices.numpy().astype(np.uint8), ww=m.vertex_bone_weights.numpy().astype(np.float16), **R)


if __name__ == "__main__": bake(os.path.join(os.path.dirname(os.path.abspath(__file__)), "human.npz"))
