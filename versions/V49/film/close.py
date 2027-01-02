"""Hands from near. In the whole picture of a take a hand is thirty pixels wide, and no painter makes five fingers of that. In a drawn film the hand of the figure can take its place: so each hand is looked at
through a window that follows it, the painted one is taken out, and the one that the body model knows at that moment is drawn there in the colours of the picture. What stands around it stays as it is."""
import cv2
import numpy as np
try: from . import human, moves as M, stage
except ImportError: import human, moves as M, stage               # on Modal they lie side by side

SIDE = 480                                          # pixels: how large such a window is
WIDE = .34                                          # metres of the picture in such a window
ROOM = .045                                         # metres around the hand that are made again with it: wrong fingers stick out


def bone(b, part):
    """The middle of a hand (near or far) in the world, and the limb by which stage.pieces knows it."""
    x = b.side if part == "near" else "LR"["RL".index(b.side)]; return b.to("wrist." + x) + b.R["wrist." + x] @ b.palm(x)[0], 5 + "LR".index(x)


def track(g, n, who, size=(832, 480)):
    """[(x, y, w)] for the n pictures of a led take: where the window lies, in pixels of the take, and how wide it is. It follows without trembling."""
    p, part = who.split("."); w = round(size[1] * 16 / 9 / 2) * 2; cut = (w - size[0]) / 2; T = []
    for k, (B, view) in enumerate(M.moments(g, n)): see = stage.camera(g["place"], view, (w, size[1])); back = M.order(g, k, n)[p].get("back", 0); x, y = see(bone(B[p], part)[0], back); T.append((x - cut, y, WIDE * see.metre(back)))
    T = np.array(T); s = max(1, n / 33); q = np.exp(-.5 * (np.arange(-6, 7) / 1.5 / s) ** 2); q /= q.sum(); pad = np.pad(T, ((6, 6), (0, 0)), mode="reflect", reflect_type="odd"); return np.stack([np.convolve(pad[:, i], q, "valid") for i in range(3)], 1)


def lens(t, side=SIDE):
    """From the take into the window."""
    x, y, w = t; k = side / w; return np.float32([[k, 0, side / 2 - x * k], [0, k, side / 2 - y * k]])


def cut(F, T, side=SIDE):
    return [cv2.warpAffine(f, lens(t, side), (side, side), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for f, t in zip(F, T)]


def fingers(b, L, x, place):
    """The triangles of a hand (L or R) as place() puts them into a picture, the furthest first, and of which finger each is (8: the palm)."""
    D = human.data(); F = D["faces"].astype(int)
    if x not in fingers.known: N = np.array([str(n) for n in D["labels"]])[D["main"]]; f = np.array([int(n[6]) if n.startswith("finger") and n.endswith("." + x) else 8 if n.startswith(("metacarpal", "wrist")) and n.endswith("." + x) else 0 for n in N])[F]; fingers.known[x] = np.where(f.min(1) > 0)[0], f
    i, f = fingers.known[x]; v, _, _, _, out = stage.surface(b, L); i = i[out[i] > -.02]; z = v[F[i], 2]; i = i[np.argsort(z.max(1) + z.mean(1), kind="stable")]; return place(v.T).T[F[i]] * 16, f[i].min(1)


fingers.known = {}


class Scene:
    """The bodies of a take as the camera sees them, picture after picture, so that each window need not pose and dress them anew."""
    FINE = 8                                        # parts of a pixel

    def __init__(s, g, n, size=(832, 480)):
        s.g, s.n, s.size, s.B, s.seen = g, n, size, M.moments(g, n), {}; s.w = round(size[1] * 16 / 9 / 2) * 2; s.cut = (s.w - size[0]) / 2

    def see(s, k): return stage.camera(s.g["place"], s.B[k][1], (s.w, s.size[1]))

    def parts(s, k):
        if k not in s.seen:
            see = s.see(k); O = M.order(s.g, k, s.n); q, c, m, _ = stage.pieces(O, s.g["people"], lambda v, back=0: see(v, back) * s.FINE, s.B[k][0]); s.seen[k] = O, q, c, m
        return s.seen[k]


def figure(S, k, t, who, side=SIDE):
    """What the body model shows in the window t of picture k: {"picture": the figure, "limb": whose what it is (0: nobody's), "own": the limb looked for, "skin": other hands and heads, "metre": pixels}."""
    p, part = who.split("."); B = S.B[k][0]; see = S.see(k); O, q, col, m = S.parts(k); A = lens(t, side); z = float(A[0, 0]); to = lambda q, f: np.int32(np.round((q / f - (S.cut * 16, 0)) * z * 2 + A[:, 2] * 32)); own = 16 * sorted(O).index(p) + bone(B[p], part)[1] + 1; e = np.ones((3, 3), np.uint8)
    q = to(q, S.FINE); i = ((q.max(1) > 0) & (q.min(1) < side * 32)).all(1); q, col, m = q[i], col[i], m[i]; I = stage.fill(np.full((side * 2, side * 2, 3), 128, np.uint8), q, col); L = stage.fill(np.zeros((side * 2, side * 2), np.uint8), q, m)
    I[cv2.dilate((cv2.dilate(L, e) != cv2.erode(L, e)).astype(np.uint8), e) > 0] = (16, 14, 14); back = O[p].get("back", 0)
    q, d = fingers(B[p], {**stage.LOOK, **S.g["people"][p].get("body", {})}, "LR"[bone(B[p], part)[1] - 5], lambda v: see(v, back)); V = stage.fill(np.zeros((side * 2, side * 2), np.uint8), to(q, 1), d)
    I[cv2.dilate(((cv2.dilate(V, e) != cv2.erode(V, e)) & (L == own)).astype(np.uint8), e, iterations=2) > 0] = (40, 44, 60)                                       # a line between two fingers
    L = L[::2, ::2]; return {"picture": cv2.resize(I, (side, side), interpolation=cv2.INTER_AREA), "limb": L, "own": own, "skin": np.isin((L - 1) % 16, (1, 5, 6)) & (L > 0) & (L != own), "metre": see.metre(back) * z}


def lab(im): return cv2.cvtColor(np.float32(im) / 255, cv2.COLOR_BGR2Lab)


REACH = .07                                         # metres: so far beside its place the painter may have put a hand


def likely(L, c):
    """How much every point of a picture (as the eye tells colours apart) has the colour c, 0..1. Light and shadow count for less than the hue."""
    return np.exp(-(((L - c) * (.35, 1, 1)) ** 2).sum(2) / 2 / 9 ** 2)


def fits(p, T, most):
    """(how well, (x, y)): where the hand T covers what may be skin best, and least skin is left around it, at most `most` steps from its place. 1: all of it is skin, and nothing beside it."""
    m = max(1, most); R = cv2.matchTemplate(cv2.copyMakeBorder(np.float32(p), m, m, m, m, cv2.BORDER_CONSTANT), np.float32(T), cv2.TM_CCORR); y, x = np.mgrid[-m:m + 1, -m:m + 1]; R = R - .15 * np.hypot(x, y) / m; i = np.unravel_index(R.argmax(), R.shape); return float(R[i]), (int(i[1]) - m, int(i[0]) - m)


def found(W, f, there, hue, c=None):
    """(how sure, the colour of the skin, (x, y): how far the painter put the hand from where it should be) in the window W. Skin is the colour that has the shape of the hand: a wall and a coat have that colour all around too.
    there: which points lie in the picture. hue: the skin in the plan, which decides between two that fit as well. c: the colour, if it is known."""
    k = 4; e = lambda n: np.ones((n, n), np.uint8); less = lambda a, h=cv2.INTER_AREA: cv2.resize(np.float32(a), None, fx=1 / k, fy=1 / k, interpolation=h); own = (f["limb"] == f["own"]) & there; L = less(lab(W)); ring = cv2.dilate(own.astype(np.uint8), e(41)) - own
    free = less(there & ~(cv2.dilate(f["skin"].astype(np.uint8), e(9)) > own)) > .5; o, r = less(own), less(ring & (cv2.dilate(f["skin"].astype(np.uint8), e(9)) == 0) & there); T = o / max(o.sum(), 1) - .85 * r / max(r.sum(), 1); most = int(REACH * f["metre"] / k)
    if c is None:
        near = (cv2.dilate(np.uint8(o > .5), e(3), iterations=most) > 0) & free; P = np.float32(L[near])
        if len(P) < 30: return 0., None, (0, 0)
        cv2.setRNGSeed(1); _, _, C = cv2.kmeans(P, min(7, len(P)), None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 2, cv2.KMEANS_PP_CENTERS)
    else: C = [c]
    best = max(((v - .004 * min(60, np.hypot(*(q[1:] - hue[1:]))), v, tuple(q), at) for q in C for v, at in [fits(likely(L, q) * free, T, most)]), key=lambda t: t[0]); _, v, q, (x, y) = best; q = np.array(q)
    if c is None: m = cv2.warpAffine(np.uint8(cv2.erode(np.uint8(o > .5), e(3))), np.float32([[1, 0, x], [0, 1, y]]), L.shape[1::-1]) > 0; m &= free & (likely(L, q) > .2); q = np.median(L[m], 0) if m.sum() > 8 else q
    return v, q, (x * k, y * k)


def placed(W, f, c, at):
    """The hand of the figure f where the painter put his in the window W: (where it is, its picture, where the sleeve and the heads are). c: the colour of the skin; at: how far it lies from its place."""
    A = np.float32([[1, 0, at[0]], [0, 1, at[1]]]); go = lambda a, how=cv2.INTER_NEAREST: cv2.warpAffine(np.uint8(a), A, (len(W),) * 2, flags=how); return go(f["limb"] == f["own"]) > 0, go(f["picture"], cv2.INTER_LINEAR), (go(f["limb"] == f["own"] - 2) > 0) | (f["limb"] % 16 == 2)


def wiped(W, f, c, at):
    """(the window without the painter's hand, where that was)."""
    own, _, stays = placed(W, f, c, at); p = likely(lab(W), c); e = np.ones((3, 3), np.uint8); near = cv2.dilate(own.astype(np.uint8), e, iterations=int(ROOM * f["metre"])) > 0; n, l = cv2.connectedComponents(cv2.morphologyEx(((p > .35) & near).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    old = np.isin(l, [i for i in range(1, n) if (own & (l == i)).sum() > 20]); old = (cv2.dilate(old.astype(np.uint8), e, iterations=max(3, int(.016 * f["metre"]))) > 0) & ~stays; hole = old | own; return cv2.inpaint(W, hole.astype(np.uint8), 5, cv2.INPAINT_TELEA), hole


def drawn(W, f, c, at, line=3):
    """(the window W of a drawn film with the hand of the figure f in it, where it was changed): the hand has five fingers because the model has. Its colours are those of the picture. line: how thick the ink is."""
    own, fig, _ = placed(W, f, c, at); e = np.ones((3, 3), np.uint8); wide = cv2.dilate(own.astype(np.uint8), e, iterations=max(1, line // 2)); rim = (wide > 0) & ~(cv2.erode(own.astype(np.uint8), e, iterations=max(1, line // 2)) > 0)
    g = lab(fig); ink = own & (g[..., 0] < 22) | rim; mid = np.median(g[own & ~ink], 0) if (own & ~ink).any() else c; L = np.where(ink[..., None], (min(10., c[0]), 0, 0), c + (g - mid) * (.6, .3, .3)); new = np.clip(cv2.cvtColor(np.float32(L), cv2.COLOR_Lab2BGR) * 255, 0, 255); a = cv2.GaussianBlur(np.float32(wide), (0, 0), .8)[..., None]
    return np.uint8(W * (1 - a) + new * a), wide


def back(f, W, t, where):
    """A picture of a take with its window W laid back, only at the points `where` of the window, softly."""
    A = lens(t, len(W)); h, w = f.shape[:2]; s = max(.01, .45 * A[0, 0]); lay = lambda q: cv2.warpAffine(cv2.GaussianBlur(np.float32(q), (0, 0), s), A, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); a = np.clip(lay(where), 0, 1)[..., None]; return np.uint8(np.clip(f * (1 - a) + lay(W) * a, 0, 255).round())


SURE = .3                                           # a hand that fits worse than this is not where the plan has it: the painted one stays


def redrawn(F, g, n):
    """Pictures F = {number: picture} of a led take of n pictures, in a drawn film, with the figure's own hands over the painter's, wherever one is seen. Where a hand lies and its colours are smoothed over time, so that it does not tremble.
    redrawn.missed: [(number, "person.near")] of the hands that were not found near their place, and stay as they were painted."""
    full = F; h, w = next(iter(F.values())).shape[:2]; tall = min(h, round(w * 480 / 832)); y0 = (h - tall) // 2; F = {k: v[y0:y0 + tall].copy() for k, v in full.items()}; size = w, tall           # of a taller clip the middle was led
    S = Scene(g, n, size); mid = lambda X, i, r: np.stack([np.median(X[abs(i - a) <= r], 0) for a in i]); todo = []; missed = []; white = np.ones((tall, w), np.uint8)
    for p in sorted(g["people"]):
        A = {}; hue = lab(np.uint8([[stage.colour(S.g["people"][p].get("body", {}).get("skin") or stage.LOOK["skin"])]]))[0, 0]
        for q in ("far", "near"):
            T = track(g, n, f"{p}.{q}", size)
            for k in sorted(F):
                f = figure(S, k, T[k], f"{p}.{q}"); there = cv2.warpAffine(white, lens(T[k]), (SIDE, SIDE)) > 0
                if ((f["limb"] == f["own"]) & there).sum() >= 200: W = cut([F[k]], [T[k]])[0]; A.setdefault(q, []).append((k, f, T[k], there, W, *found(W, f, there, hue)[:2]))
        C = [(v * (f["limb"] == f["own"]).sum(), c) for L in A.values() for _, f, _, _, _, v, c in L if c is not None and v >= SURE]
        if not C: missed += [(s[0], f"{p}.{q}") for q, L in A.items() for s in L]; continue
        C.sort(key=lambda t: t[1][0]); V = np.array([v for v, _ in C]); X = np.array([c for _, c in C]); c = X[np.searchsorted(np.cumsum(V), V.sum() / 2)]; like = np.linalg.norm((X - c) * (.35, 1, 1), axis=1) < 20; c = np.median(X[like], 0); P = {}          # one skin for both hands and the whole take: who fits best and is largest counts most
        for q, L in A.items():
            i = np.array([s[0] for s in L]); R = [found(W, f, there, hue, c) for _, f, _, there, W, *_ in L]; ok = np.array([v >= SURE for v, *_ in R]); near = np.array([ok.any() and abs(i[ok] - a).min() <= 4 for a in i]); missed += [(int(a), f"{p}.{q}") for a in i[~near]]
            if not ok.any(): continue
            D = mid(np.array([d for *_, d in R], float)[ok], i[ok], 2); go = lambda a: np.average(D, 0, np.exp(-.5 * ((i[ok] - a) / 1.2) ** 2) + 1e-6 * (abs(i[ok] - a) == abs(i[ok] - a).min()))                     # where it was not found for a few pictures it lies between
            for (k, f, t, *_), o in zip(L, near):
                if o: P[k, q] = f, t, go(k), int((f["limb"] == f["own"]).sum())
        for (k, q), (f, t, d, m) in sorted(P.items(), key=lambda s: s[0]):
            o = P.get((k, "near" if q == "far" else "far"))
            if o and np.hypot(*(t[:2] - o[1][:2])) < .5 * t[2]: d = (d * m + o[2] * o[3]) / (m + o[3])                                     # two hands that touch were moved together
            todo.append((k, f, t, c, d))
    for work in (wiped, lambda *a: drawn(*a, line=max(3, round(1.6 * w / 832 * SIDE / t[2])))):               # first all the old hands go, then the new ones come
        for k, f, t, c, d in todo: F[k] = back(F[k], *(lambda r: (r[0], t, r[1]))(work(cut([F[k]], [t])[0], f, c, d)))
    redrawn.missed = sorted(missed); R = {}
    for k, v in full.items(): R[k] = v.copy(); R[k][y0:y0 + tall] = F[k]
    return R


redrawn.missed = []


def still(im, bodies, people, place, view=None):
    """A picture painted over figures, with the figures' own hands."""
    return redrawn({0: im}, dict(bodies=[bodies, bodies], people=people, place=place, **({"views": [view, view]} if view else {})), 2)[0]
