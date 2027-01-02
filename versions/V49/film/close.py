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


def likely(im, own, c=None):
    """How much every point has the colour of the skin that the picture itself shows where the hand should be (0..1), and that colour."""
    L = lab(im)
    if c is None:
        core = cv2.erode(own.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0; P = L[core if core.sum() > 50 else own]; c = np.median(P, 0)
        for _ in range(3): d = np.linalg.norm((P - c) * (.4, 1, 1), axis=1); c = np.median(P[d <= np.quantile(d, .6)], 0)
    return np.exp(-(((L - c) * (.35, 1, 1)) ** 2).sum(2) / 2 / 9 ** 2), c


def moved(p, own, most, others):
    """(x, y): how far the painter put the hand from where it should be, at most `most` pixels: where it covers the skin best, and little skin is left around it. others: where skin is that is not this hand; what lies there tells nothing."""
    p = np.where(cv2.dilate(others.astype(np.uint8), np.ones((9, 9), np.uint8)) > own, 0, p)
    ring = cv2.dilate(own.astype(np.uint8), np.ones((31, 31), np.uint8)) - own; k = 4; f = lambda a: cv2.resize(a.astype(np.float32), None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA); P, T = f(p), f(own) / own.sum() - .5 * f(ring) / max(1, ring.sum()); m = int(most / k)
    R = cv2.matchTemplate(cv2.copyMakeBorder(P, m, m, m, m, cv2.BORDER_CONSTANT), np.float32(T), cv2.TM_CCORR); y, x = np.mgrid[-m:m + 1, -m:m + 1]; R = R / max(R.max(), 1e-9) - .3 * np.hypot(x, y) / max(m, 1); i = np.unravel_index(R.argmax(), R.shape); return (i[1] - m) * k, (i[0] - m) * k


def placed(W, f, c=None, at=None):
    """The hand of the figure f where the painter put his in the window W: (where it is, its picture, where the sleeve and the heads are, the skin of the picture, its colour)."""
    own = f["limb"] == f["own"]; p, c = likely(W, own, c); dx, dy = moved(p, own, .07 * f["metre"], f["skin"]) if at is None else at; A = np.float32([[1, 0, dx], [0, 1, dy]]); go = lambda a, how=cv2.INTER_NEAREST: cv2.warpAffine(np.uint8(a), A, (len(W),) * 2, flags=how)
    return go(own) > 0, go(f["picture"], cv2.INTER_LINEAR), (go(f["limb"] == f["own"] - 2) > 0) | (f["limb"] % 16 == 2), p, c


def wiped(W, f, c=None, at=None):
    """(the window without the painter's hand, where that was)."""
    own, _, stays, p, _ = placed(W, f, c, at); e = np.ones((3, 3), np.uint8); near = cv2.dilate(own.astype(np.uint8), e, iterations=int(ROOM * f["metre"])) > 0; n, l = cv2.connectedComponents(cv2.morphologyEx(((p > .35) & near).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    old = np.isin(l, [i for i in range(1, n) if (own & (l == i)).sum() > 20]); old = (cv2.dilate(old.astype(np.uint8), e, iterations=max(3, int(.016 * f["metre"]))) > 0) & ~stays; hole = old | own; return cv2.inpaint(W, hole.astype(np.uint8), 5, cv2.INPAINT_TELEA), hole


def drawn(W, f, c=None, at=None, line=3):
    """(the window W of a drawn film with the hand of the figure f in it, where it was changed): the hand has five fingers because the model has. Its colours are those of the picture. line: how thick the ink is."""
    own, fig, _, _, c = placed(W, f, c, at); e = np.ones((3, 3), np.uint8); wide = cv2.dilate(own.astype(np.uint8), e, iterations=max(1, line // 2)); rim = (wide > 0) & ~(cv2.erode(own.astype(np.uint8), e, iterations=max(1, line // 2)) > 0)
    g = lab(fig); ink = own & (g[..., 0] < 22) | rim; mid = np.median(g[own & ~ink], 0) if (own & ~ink).any() else c; L = np.where(ink[..., None], (min(10., c[0]), 0, 0), c + (g - mid) * (.6, .3, .3)); new = np.clip(cv2.cvtColor(np.float32(L), cv2.COLOR_Lab2BGR) * 255, 0, 255); a = cv2.GaussianBlur(np.float32(wide), (0, 0), .8)[..., None]
    return np.uint8(W * (1 - a) + new * a), wide


def back(f, W, t, where):
    """A picture of a take with its window W laid back, only at the points `where` of the window, softly."""
    A = lens(t, len(W)); h, w = f.shape[:2]; s = max(.01, .45 * A[0, 0]); lay = lambda q: cv2.warpAffine(cv2.GaussianBlur(np.float32(q), (0, 0), s), A, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); a = np.clip(lay(where), 0, 1)[..., None]; return np.uint8(np.clip(f * (1 - a) + lay(W) * a, 0, 255).round())


def redrawn(F, g, n):
    """Pictures F = {number: picture} of a led take of n pictures, in a drawn film, with the figure's own hands over the painter's, wherever one is seen. Where a hand lies and its colours are smoothed over time, so that it does not tremble."""
    F = dict(F); size = next(iter(F.values())).shape[1::-1]; S = Scene(g, n, size); mid = lambda X, i, r: np.stack([np.median(X[abs(i - a) <= r], 0) for a in i]); todo = []
    for p in sorted(g["people"]):
        A = {}
        for q in ("far", "near"):
            T = track(g, n, f"{p}.{q}", size)
            for k in sorted(F):
                f = figure(S, k, T[k], f"{p}.{q}"); own = f["limb"] == f["own"]
                if own.sum() >= 60: W = cut([F[k]], [T[k]])[0]; A.setdefault(q, []).append((k, f, T[k], likely(W, own)[1], W))
        C = [(s[0], s[3]) for L in A.values() for s in L]                        # one skin for both hands
        for L in A.values():
            i = np.array([s[0] for s in L]); c = np.stack([np.median([v for j, v in C if abs(j - a) <= 6], 0) for a in i])
            D = np.array([moved(likely(w, f["limb"] == f["own"], v)[0], f["limb"] == f["own"], .07 * f["metre"], f["skin"]) for (_, f, _, _, w), v in zip(L, c)], float); D = mid(D, i, 2); D = np.stack([np.average(D, 0, np.exp(-.5 * ((i - a) / 1.2) ** 2)) for a in i])
            todo += [(k, f, t, v, d) for (k, f, t, *_), v, d in zip(L, c, D)]
    for work in (wiped, lambda *a: drawn(*a, line=max(3, round(1.6 * size[0] / 832 * SIDE / t[2])))):               # first all the old hands go, then the new ones come
        for k, f, t, c, d in todo: F[k] = back(F[k], *(lambda r: (r[0], t, r[1]))(work(cut([F[k]], [t])[0], f, c, d)))
    return F


def still(im, bodies, people, place, view=None):
    """A picture painted over figures, with the figures' own hands."""
    return redrawn({0: im}, dict(bodies=[bodies, bodies], people=people, place=place, **({"views": [view, view]} if view else {})), 2)[0]
