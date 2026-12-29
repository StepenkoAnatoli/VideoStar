"""A human body with its bones: true proportions, joints that bend the way joints do, and two hands with five fingers each.

The shape is Anny's (NAVER, Apache 2.0; its body comes from MakeHuman, CC0), baked once into human.npz by `python film/human.py`,
which needs `pip install anny`; to use it numpy is enough. Here a body is put into a pose and seen from any side.

World: x to the right, y up, z towards us, in metres. Body: l to its own left, u up, f to where it looks."""
import os
import numpy as np

SHAPES = {"man": dict(gender=0., age=.67, muscle=.55, weight=.5, height=.5, proportions=.6), "strong": dict(gender=0., age=.67, muscle=.95, weight=.6, height=.5, proportions=.6),
          "woman": dict(gender=1., age=.67, muscle=.5, weight=.45, height=.5, proportions=.6), "child": dict(gender=.5, age=.33, muscle=.5, weight=.5, height=.5, proportions=.5)}
FINGERS = {"fist": ((72, 98, 62), ((48, -40, 36), 44, 75)), "loose": ((22, 30, 18), ((0, 0, 0), 8, 10)), "open": ((-4, 2, 2), ((0, 0, 0), -4, -4)), "grip": ((48, 62, 38), ((24, -20, 0), 18, 25))}      # how far the three joints of a finger bend; the thumb: how its root turns about the hand's three axes, then its two joints
SIDE = {"L": 1, "R": -1}
SPINE = ("spine05", "spine04", "spine03", "spine02", "spine01")
LIMITS = {"curl": (-40, 80), "nod": (-75, 60), "chest": 40, "face": 80, "wrist": (-85, 80), "elbow": 150, "knee": 155, "hip": (-20, 130), "shoulder": 60}
# Degrees: the upper ends of the ranges that NASA holds for normal (OCHMO-STD-100.1A, page 82). People differ, so these are no hard borders. Only the knee
# goes further here: 135 by its own strength, but the weight of who kneels or crouches folds it more.
_ = None


def data():
    global _
    if _ is None:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "human.npz")) as z: _ = {k: z[k] for k in z.files}
        _["at"] = {str(n): i for i, n in enumerate(_["labels"])}; _["ww"] = _["ww"].astype(np.float32); _["ww"] /= _["ww"].sum(1, keepdims=True)
        _["main"] = np.take_along_axis(_["wi"], _["ww"].argmax(1)[:, None], 1)[:, 0]
    return _


def unit(v): return v / max(1e-9, float(np.linalg.norm(v)))


def frame(a, h):
    """The rotation whose first axis is a, and whose third lies as near to h as it can."""
    a = unit(a); h = unit(h - a * (a @ h)); return np.stack([a, np.cross(h, a), h], 1)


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
    p = pole - u * (pole @ u); p = unit(p) if np.linalg.norm(p) > 1e-3 else unit(np.cross(u, [0, 0, 1.]) + 1e-6); c = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r)
    return a + u * l1 * c + p * l1 * max(0, 1 - c * c) ** .5, a + u * r, far, unit(np.cross(p, u))


class Body:
    """One person. trunk() places the body and head, arm() and leg() a limb each; then skin() gives every point of the surface."""

    def __init__(s, tall=1.78, kind="man", wide=1., angle=0.):
        D = data(); v, b = shape(kind, wide); s.v, s.b, s.tall, s.at, s.side = v * tall, b * tall, tall, D["at"], near(angle); s.B = basis(angle); s.R = {}; s.P = {}; s.hip0 = (s.b[s.at["upperleg01.L"]] + s.b[s.at["upperleg01.R"]]) / 2

    def bone(s, n): return s.b[s.at[n]]

    def trunk(s, hip, lean=0., nod=0., curl=0., twist=0., turn=0.):
        """Degrees. lean: the whole trunk to where it looks; curl: the back from the hips to the shoulders; nod: the head; twist: how much further round than the hips
        the shoulders look; turn: the head, compared with the shoulders. Each is shared out over the joints of the spine or the neck."""
        X = lambda deg: about(np.array([1., 0, 0]), deg); Y = lambda deg: about(np.array([0, 1., 0]), -deg)
        s.T = s.B @ X(lean); s.R["root"], s.P["root"] = s.T, np.array(hip, float) + s.T @ (s.bone("root") - s.hip0)
        for k, n in enumerate(SPINE): s.R[n] = s.T @ X(curl * (k + 1) / 5) @ Y(twist * (k + 1) / 5)
        s.C = s.R[SPINE[-1]]                                       # the frame of the chest: arms and neck hang on it, legs on the hips
        for k, n in enumerate(("neck01", "neck02", "neck03", "head")): s.R[n] = s.C @ Y(turn * (k + 1) / 4) @ X(nod * (k + 1) / 4)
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

    def arm(s, x, end, fingers="loose", up=False, wrist=0.):
        """x: L or R; end: where the middle of the hand shall be. up: the elbow bends the other way. wrist: degrees to where the palm looks. How far it falls short."""
        S, E, H = ("upperarm01." + x, "lowerarm01." + x, "wrist." + x); a0, b0 = s.bone(E) - s.bone(S), s.bone(H) - s.bone(E); out = s.C[:, 0] * SIDE[x]; palm = s.palm(x); m = np.linalg.norm(palm[0])
        S0 = s.P[S]; d = unit(end - S0); back = np.cross(s.C[:, 0], d) * (-1 if up else 1); pole = back + .35 * out * (1 - abs(d @ out)) - np.array([0, .6, 0]) * abs(d @ s.C[:, 0]) * (-1 if up else 1); inward = -out - np.array([0, .7, 0]); c, i = np.cos(np.radians(wrist)), np.sin(np.radians(wrist))              # the palm looks at the body, and downwards when the arm is stretched out
        aim = lambda F: (lambda q: (q[:, 0] * c + q[:, 2] * i, q[:, 2] * c - q[:, 0] * i))(frame(F, inward))                       # where the hand points and its palm looks, at the end of a forearm

        def reach(pole):
            e, w, far, h = limb(S0, end - d * m, np.linalg.norm(a0), np.linalg.norm(b0), pole)
            for _ in range(20 if wrist else 4): e, w, far, h = limb(S0, end - aim(w - e)[0] * m, np.linalg.norm(a0), np.linalg.norm(b0), pole)              # without a bend the hand goes on in the line of the forearm
            return e, w, far, h
        best = reach(pole); over = lambda q: (lambda v, most: v - most)(*s.behind(x, q[0] - S0))
        if over(best) > -2:                                                       # the shoulder is at its end: the elbow swings round, as little as it must, and rather down than up
            Q = [(abs(g) + 150 * max(0, (q[0] - S0)[1] / np.linalg.norm(a0) + .3), over(q), q) for g in range(-160, 180, 20) for q in [reach(about(d, g) @ pole)]]
            best = min(Q, key=lambda t: (max(t[1], -2), t[0]))[2]
        e, w, far, h = best
        h0 = unit(np.cross(a0, b0)); A, F = e - S0, w - e; bend = np.cross(A, F); h = unit(bend) if np.linalg.norm(bend) > 1e-6 else h; s.R[S] = frame(A, h) @ frame(a0, h0).T; fore = frame(F, h) @ frame(b0, h0).T
        hand = frame(*aim(F)) @ frame(palm[0], palm[1]).T
        s.R[E] = fore; s.R["lowerarm02." + x] = half(fore, frame(F, inward) @ frame(palm[0], palm[1]).T); s.R[H] = hand; s.fingers(x, fingers); s.chain(); return far

    def palm(s, x):
        """At rest: from the wrist to the middle of the hand, and where the palm looks."""
        b = lambda n: s.bone(f"finger{n}.{x}"); w = s.bone("wrist." + x); k = b("3-1") - w; n = np.cross(b("2-1") - b("5-1"), k) * SIDE[x]; n = unit(n); tip = (b("3-3") - b("3-2")) - unit(b("3-2") - b("3-1")) * ((b("3-3") - b("3-2")) @ unit(b("3-2") - b("3-1"))); return k * .95, n if n @ tip > 0 else -n

    def fingers(s, x, how):
        (bend, thumb), W = FINGERS[how], s.R["wrist." + x]; n = s.palm(x)[1]; b = lambda q: s.bone(f"finger{q}.{x}")
        for f in range(2, 6):
            t = 0; axis = np.cross(b(f"{f}-2") - b(f"{f}-1"), n)
            for k in range(3): t += bend[k]; s.R[f"finger{f}-{k + 1}.{x}"] = W @ about(axis, t)
        k, n = unit(s.palm(x)[0]), s.palm(x)[1]; A = np.stack([k, unit(np.cross(n, k)) * SIDE[x], n], 1); (u, v, w), *more = thumb; t = 0; q = np.array([u, -v, w], float) * SIDE[x]               # a left hand is a right one in the mirror
        root = about(A @ q, np.linalg.norm(q)) if np.any(q) else np.eye(3); s.R["finger1-1." + x] = W @ root; axis = np.cross(b("1-3") - b("1-2"), n)
        for g, m in zip((2, 3), more): t += m; s.R[f"finger1-{g}.{x}"] = W @ root @ about(axis, t)

    def leg(s, x, end, back=False, flat=None):
        """end: the middle of the ankle. back: the knee bends the other way. flat: the sole lies on the ground."""
        S, K, A = ("upperleg01." + x, "lowerleg01." + x, "foot." + x); a0, b0 = s.bone(K) - s.bone(S), s.bone(A) - s.bone(K); S0 = s.P[S]; d = unit(end - S0); pole = -np.cross(s.T[:, 0], d) * (-1 if back else 1) + .12 * s.T[:, 0] * SIDE[x]
        k, w, far, h = limb(S0, end, np.linalg.norm(a0), np.linalg.norm(b0), pole); h0 = np.array([1., 0, 0]); L = h
        turn = lambda v, r: frame(v, L) @ frame(r, h0).T
        s.R[S], s.R[K] = turn(k - S0, a0), turn(w - k, b0); shin = unit(k - w); toe = unit(-np.cross(s.T[:, 0], shin)) if abs(shin @ s.T[:, 0]) < .95 else s.T[:, 2]; toe = toe if toe @ (s.T[:, 2] + .8 * unit(pole)) >= 0 else -toe
        if flat: up = np.array([0, 1., 0]); toe = unit(np.array([toe[0], 0, toe[2]]) + 1e-6)
        else: up = unit(shin - toe * (shin @ toe))
        s.R[A] = np.stack([np.cross(up, toe), up, toe], 1); s.chain(); return far

    def behind(s, x, v):
        """How far an upper arm v points behind the plane of the chest, and how far it may: half as far if it also crosses behind the back."""
        l, _, f = unit(v) @ s.C; return float(np.degrees(np.arcsin(np.clip(-f, -1, 1)))), LIMITS["shoulder"] / (2 if l * SIDE[x] < -.05 else 1)

    def strain(s):
        """[(joint, side, degrees, limit)] of the joints that would have to go further than a human joint does."""
        L = []; turn = lambda a, b: float(np.degrees(np.arccos(np.clip(unit(a) @ unit(b), -1, 1))))
        for x in "LR":
            a, e, w, h, k, f = (s.P[n + x] for n in ("upperarm01.", "lowerarm01.", "wrist.", "upperleg01.", "lowerleg01.", "foot."))
            bend = lambda T, v: float(np.degrees(np.arctan2(v @ T[:, 2], -v @ T[:, 1])))                      # 0: along the body, 90: forwards, below 0: backwards
            back, most = s.behind(x, e - a); thigh = bend(s.T, k - h) if abs(unit(k - h) @ s.T[:, 0]) < .8 else 0.
            for n, v, low, high in (("elbow", turn(e - a, w - e), 0, LIMITS["elbow"]), ("knee", turn(k - h, f - k), 0, LIMITS["knee"]), ("shoulder", back, -90, most), ("hip", thigh, *LIMITS["hip"])):
                if not low <= v <= high: L.append((n, x, v, low if v < low else high))
        return L

    def skin(s):
        """Every point of the surface: it follows the bones that carry it."""
        D = data(); N = [str(n) for n in D["labels"]]; R = np.stack([s.W(n) for n in N]); P = np.stack([s.P[n] for n in N]) - np.einsum("kij,kj->ki", R, s.b); o = np.zeros_like(s.v)
        for c in range(D["wi"].shape[1]): i, w = D["wi"][:, c], D["ww"][:, c:c + 1]; o += w * (np.einsum("vij,vj->vi", R[i], s.v) + P[i])
        return o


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
