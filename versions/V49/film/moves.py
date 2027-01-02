"""How the bodies get from the first picture of a shot to its last, moment by moment.

A model that is shown only the two pictures guesses what lies between them: in the first take made that way the man drew one fist
back, and the other arm struck. Here every joint turns from the one pose to the other, as an animator would do it, feet that walk
step one after the other, and nobody sinks into the ground. The model that moves the picture is shown how far away everything is
at every moment (the depth), and paints the people over it.

A shot whose "first" and "last" have the bodies of the same people is moved this way, unless it says "guide": false.
"when": [from, to], parts of the shot between which the movement happens ([.1, .9]). One that ends in a touch is fastest where it lands.

A shot that "goes_on" begins with the last pictures of the take before it: the model sees how everybody was moving, and goes on with it.
Each time something is made from what was made before, its colours drift a little. tuned() brings them back to those of the take before.
A "last" picture ends the drift altogether: it is painted from the people and the place themselves, not from a copy of a copy."""
import copy, json
import cv2
import numpy as np
try: from . import human, stage
except ImportError: import human, stage

WHEN = (.1, .9)
STRIDE = .25                                        # metres: who sets both feet further than this walks


def turned(A, B, u):
    """The part u of the way from one turn to another, the short way round."""
    D = A.T @ B; t = float(np.arccos(np.clip((np.trace(D) - 1) / 2, -1, 1)))
    if t < 1e-6: return A
    if t > np.pi - 1e-3: v = np.linalg.eigh((D + D.T) / 2)[1][:, 2]
    else: v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * np.sin(t))
    return A @ human.about(v, np.degrees(t) * u)


def lowest(b):
    if not hasattr(b, "low"): b.low = float(b.skin()[:, 1].min())
    return b.low


def between(a, b, u):
    """The body that has gone the part u of the way from the pose a to the pose b."""
    if u <= 0: return a
    if u >= 1: return b
    N = [str(n) for n in human.data()["labels"]]; P = human.data()["parents"]; m = copy.copy(a); m.R, m.P = {}, {}; m.__dict__.pop("low", 0)
    own = lambda q, i: q.W(N[i]) if i == 0 else q.W(N[P[i]]).T @ q.W(N[i])                     # how a bone is turned against the one it hangs on
    for i, n in enumerate(N): t = turned(own(a, i), own(b, i), u); m.R[n] = t if i == 0 else m.R[N[P[i]]] @ t
    m.T, m.C = m.R[N[0]], m.R[human.SPINE[-1]]; m.P[N[0]] = a.P[N[0]] * (1 - u) + b.P[N[0]] * u; m.chain()
    F = {x: (a.to("foot." + x), b.to("foot." + x)) for x in "LR"}; far = {x: float(np.linalg.norm(q - p)) for x, (p, q) in F.items()}; way = b.P[N[0]][0] - a.P[N[0]][0]
    first = min("LR", key=lambda x: F[x][0][0] * np.sign(way)); walks = min(far.values()) > STRIDE              # the foot that is behind goes first
    for x, (p, q) in F.items():
        if max(p[1], q[1]) > .13 * a.tall: continue                                            # a foot in the air goes with its leg
        w = np.clip((u - (0 if x == first else .4)) / .6, 0, 1) if walks else u; w = w * w * (3 - 2 * w) if walks else w
        at = p * (1 - w) + q * w; at[1] += min(.12, .3 * far[x]) * np.sin(np.pi * w) if far[x] > .08 else 0
        R = m.R["foot." + x]; m.R.pop("upperleg02." + x, 0); m.R.pop("lowerleg02." + x, 0)                          # the lower halves of thigh and shin go with the upper ones
        if at[1] < .05 * a.tall: m.leg(x, at, flat=True); continue                                             # on the ground; the heel comes up where it must
        m.leg(x, at); m.R["foot." + x] = R; m.ease(x); m.chain()
    for x in "LR": m.ease(x)
    m.chain(); sunk = lowest(a) * (1 - u) + lowest(b) * u - lowest(m)
    if sunk > 0: m.__dict__.pop("low", 0); m.P = {n: v + np.array([0, sunk, 0]) for n, v in m.P.items()}
    return m


def lands(first, last):
    """Whether somebody is touched at the end who was not at the beginning: a blow, a kick, a catch."""
    T = lambda B: {(n, k, i, t) for n, p in B.items() for k in ("hands", "feet") for i, t in enumerate(p[k]) if isinstance(t, str) and t.split(".")[0] != n}
    return bool(T(last) - T(first))


def pace(u, hits=False, comes=False, goes=False):
    """How much of the way is gone at the part u of its time. hits: it is fastest where it lands. comes, goes: the movement comes out of the shot before, or goes on in the next one, and does not stand still there."""
    u = float(np.clip(u, 0, 1))
    if hits: return u ** 1.7
    return u if comes and goes else 1 - (1 - u) ** 2 * (1 + u) if comes else u * u * (2 - u) if goes else u * u * (3 - 2 * u)


def gone(g, k, n):
    """How much of the way is gone in picture k of n."""
    comes, goes = g.get("runs", (False, False)); a, b = g.get("when", (WHEN[0], 1 if goes else WHEN[1])); a, b = max(a, (g.get("keep", 2) - 1) / (n - 1)), min(b, 1 - 1 / (n - 1)); return pace((k / (n - 1) - a) / max(b - a, .1), lands(*g["bodies"]), comes, goes)


def moments(g, n):
    """[({person: body}, view)] for the n pictures of a take. g: a job's "guide". The same ones are asked for by every sheet, and kept; nobody changes them."""
    key = json.dumps([g, n], sort_keys=True)
    if key not in moments.known:
        if len(moments.known) > 20: moments.known.clear()
        moments.known[key] = path(g, n)
    return moments.known[key]


moments.known = {}


def path(g, n):
    A, B = (stage.posed(q, g["people"])[0] for q in g["bodies"]); L = []; V = g.get("views", [None, None])
    for k in range(n):
        u = gone(g, k, n); W = 16 / 9 / g["place"]["metre"]; v = [q or {"at": [W / 2, (g["place"]["ground"] - .5) / g["place"]["metre"]], "wide": W} for q in V]
        mix = lambda p, q: p * (1 - u) + q * u; view = None if V == [None, None] else {"at": [mix(p, q) for p, q in zip(v[0]["at"], v[1]["at"])], "wide": mix(v[0]["wide"], v[1]["wide"])}
        L.append(({p: between(A[p], B[p], u) for p in A}, view))
    return L


THROUGH, GIVE = .05, 10                             # metres by which skin and clothes give way, and degrees by which a joint does for a moment
LOOSE = ("hand", "forearm", "shin", "foot")          # what goes through others; thighs and arms lie against the trunk as a rule


def notes(g, n):
    """[sentence] for what no body can do on the way from the first pose to the last: a joint beyond its range, a limb that goes through somebody. What is meant to touch is left out."""
    meant = {(p, t.split(".")[0]) for q in g["bodies"] for p, b in q.items() for t in b["hands"] + b["feet"] if isinstance(t, str)}; T = {}; say = lambda b, o: o if " " not in o else f'{"near" if o[-1] == b.side else "far"} {o[:-2]}'
    for k, (M, _) in enumerate(moments(g, n)):
        R = {p: M[p].rods() for p in M}; row = order(g, k, n)
        for p, b in M.items():
            for o, x, v, most in b.strain():
                if abs(v - most) > GIVE: T.setdefault((f'{p}: the {"near" if x == b.side else "far"} {o} bends', "degrees; no human one goes beyond " + str(abs(most))), []).append((k, abs(v), "%.0f"))
            for o, (a, c, w) in R[p].items():
                if not o.startswith(LOOSE): continue
                for m, q in R.items():
                    if m != p and (abs(row[m].get("back", 0) - row[p].get("back", 0)) > .3 or (p, m) in meant or (m, p) in meant): continue
                    for u, (d, e, f) in q.items():
                        if m == p and not (u in ("trunk", "head") or u[-1] != o[-1] and o < u and u.startswith(LOOSE)) or m != p and u.startswith(LOOSE) and m < p: continue
                        deep = w + f - human.apart(a, c, d, e)
                        if deep > THROUGH: T.setdefault((f"{p}: the {say(b, o)} goes", f'metres into {"his own" if m == p else "the"} {say(M[m], u)}' + ("" if m == p else f" of {m}")), []).append((k, deep, "%.2f"))
    return [f'pictures {v[0][0]} to {v[-1][0]}, {a} up to {max(v, key=lambda t: t[1])[2] % max(t[1] for t in v)} {b}' for (a, b), v in sorted(T.items(), key=lambda t: t[1][0][0])]


def order(g, k, n):
    """The words for the bodies in picture k: whom they touch and who stands in front, as in the nearer of the two pictures; how far back, little by little."""
    u = gone(g, k, n); A, B = g["bodies"]; back = {q: A[q].get("back", 0) * (1 - u) + B[q].get("back", 0) * u for q in A}
    return {q: dict(p, back=back[q]) if back[q] or "back" in p else p for q, p in g["bodies"][int(k >= n / 2)].items()}


def tuned(F, K, ends):
    """A take F (pictures of 0..1) in the colours of the pictures K with which it begins. ends: it arrives at a painted picture, so that less and less is changed on the way there."""
    F, K = np.asarray(F, np.float32), np.stack([np.asarray(x, np.float32) / 255 for x in K]); k = len(K); of = lambda X: (X.mean((0, 1, 2)), X.std((0, 1, 2)) + 1e-4); (a, s), (b, t) = of(F[:k]), of(K); gain = np.clip(t / s, .85, 1.15)
    w = np.ones(len(F), np.float32)
    if ends: w[k:] = np.linspace(1, 0, len(F) - k + 1)[1:]
    return np.clip(np.stack([x + u * ((x - a) * gain + b - x) for x, u in zip(F, w)]), 0, 1)


def near(M, bodies, people, see, size):
    """For every point of the picture: how many metres the body there is nearer than the middle of the one it belongs to, and whose it is (0: nobody's)."""
    F = human.data()["faces"].astype(int); Z = np.zeros((size[1], size[0]), np.float32); W = np.zeros((size[1], size[0]), np.uint8); A = []
    for i, n in enumerate(sorted(M)):
        v, _, _, _, out = stage.surface(M[n], {**stage.LOOK, **people[n].get("body", {})}); f = np.where(out > -.02)[0]; z = v[F[f], 2]; back = bodies[n].get("back", 0)
        A.append((z.max(1) + z.mean(1) - 100 * back + 10 * bodies[n].get("front", 0), np.int32(see(v.T, back).T[F[f]] * 16), z.mean(1), np.full(len(f), i + 1)))
    o, q, z, w = (np.concatenate(x) for x in zip(*A))
    for k in np.argsort(o, kind="stable"): cv2.fillConvexPoly(Z, q[k], float(z[k]), 8, 4); cv2.fillConvexPoly(W, q[k], int(w[k]), 8, 4)
    return Z, W


def hands(g, n, size=(832, 480)):
    """[{"person.near": (x, y, w)}] for the n pictures of a take: where the hands are, in parts of the picture, as hands.where says it."""
    w = round(size[1] * 16 / 9 / 2) * 2; cut = (w - size[0]) / 2; L = []
    for k, (M, view) in enumerate(moments(g, n)):
        see = stage.camera(g["place"], view, (w, size[1])); B = order(g, k, n); R = {}
        for p, b in M.items():
            for q, x in (("near", b.side), ("far", "LR"["RL".index(b.side)])):
                v = b.to("wrist." + x) + b.R["wrist." + x] @ b.palm(x)[0]; back = B[p].get("back", 0); X, Y = see(v, back); X = (X - cut) / size[0]; Y /= size[1]
                if 0 < X < 1 and 0 < Y < 1: R[f"{p}.{q}"] = float(X), float(Y), float(stage.WIDE * see.metre(back) / size[0])
        L.append(R)
    return L


def depths(g, n, ground, size=(832, 480)):
    """The n pictures of depth over which a take is made: light is near. ground: how near everything is in the empty place, for its whole picture (1 / distance, in any measure)."""
    w = round(size[1] * 16 / 9 / 2) * 2; cut = (w - size[0]) // 2; pl = g["place"]; far = .55 * 16 / 9 / pl["metre"]; D = []; h0, w0 = ground.shape
    line = np.median(ground[min(h0 - 2, max(1, round(pl["ground"] * h0))) + np.arange(-1, 2)][:, w0 // 4:w0 * 3 // 4])               # where they stand
    for k, (M, view) in enumerate(moments(g, n)):
        see = stage.camera(pl, view, (w, size[1])); full, (x0, y0) = see.full, see.corner; B = order(g, k, n)
        d = cv2.warpAffine(ground.astype(np.float32), np.float32([[full[0] / w0, 0, -x0], [0, full[1] / h0, -y0]]), (w, size[1]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        z, who = near(M, B, g["people"], see, (w, size[1]))
        for i, q in enumerate(sorted(M)): back = B[q].get("back", 0); m = who == i + 1; d[m] = line * far / np.maximum(far + back - z[m], .1)
        D.append(d[:, cut:cut + size[0]])
    low, high = min(d.min() for d in D), max(d.max() for d in D); return [np.uint8(255 * (d - low) / max(high - low, 1e-9)) for d in D]


def strip(g, plate, n, count=8, size=(400, 225)):
    """Some moments of the movement as figures, side by side: to be looked at before anything is made."""
    R = []; L = moments(g, n)
    for k in np.linspace(0, n - 1, count).round().astype(int):
        M, view = L[k]; R.append(stage.draw(plate, order(g, k, n), g["people"], g["place"], view, size, M))
    return R
