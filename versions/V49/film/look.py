"""Look before you go on: sheets of numbered frames, and how much of a clip really moves."""
import os
import cv2
import numpy as np


def picture(path):
    """A picture, or none if the file is missing or is no picture. Any name of a folder will do."""
    try: b = np.fromfile(path, np.uint8)
    except OSError: return None
    return cv2.imdecode(b, cv2.IMREAD_COLOR) if b.size else None


def save(path, im):
    ok, b = cv2.imencode(os.path.splitext(path)[1], im)
    with open(path, "wb") as f: f.write(b.tobytes())


def count(path):
    """How many pictures of a clip can really be read."""
    c = cv2.VideoCapture(os.path.abspath(path)); n = 0
    while c.read()[0]: n += 1
    return n


def frames(path, width=None):
    c = cv2.VideoCapture(os.path.abspath(path)); F = []
    while True:
        ok, x = c.read()
        if not ok: return F
        F.append(cv2.resize(x, (width, round(width * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA) if width else x)


def level(im, width=None):
    """A picture of a take in the shape in which bodies are led (832 by 480), whatever was supplied: the middle of it, and nothing stretched. width: made that wide."""
    h, w = im.shape[:2]; a, b = min(w, round(h * 832 / 480)), min(h, round(w * 480 / 832)); im = im[(h - b) // 2:(h - b) // 2 + b, (w - a) // 2:(w - a) // 2 + a]
    return im if not width or a == width else cv2.resize(im, (width, round(width * 480 / 832)), interpolation=cv2.INTER_AREA if width < a else cv2.INTER_CUBIC)


def moving(path):
    """{"moves": share of the picture that moves on its own, "still": share of the time in which almost nothing does}.

    What the camera does (slide, turn, zoom) is taken out first. Pictures 1/12 s apart are compared; a cut is left out."""
    c = cv2.VideoCapture(os.path.abspath(path)); gap = max(1, round(c.get(cv2.CAP_PROP_FPS) / 12)); F = frames(path, 320)[::gap]; flow = cv2.DISOpticalFlow_create(1); M = []
    for a, b in zip(F, F[1:]):
        a, b = (cv2.cvtColor(q, cv2.COLOR_BGR2GRAY) for q in (a, b))
        if np.abs(a.astype(int) - b).mean() > 32: continue
        v = flow.calc(a, b, None)[::6, ::6].reshape(-1, 2); h, w = a.shape; y, x = np.mgrid[0:h:6, 0:w:6]
        A = np.stack([x.ravel() - w / 2, y.ravel() - h / 2, np.ones(x.size)], 1); lit = a[::6, ::6].ravel() > 14; m = lit.copy()
        if lit.sum() < 60: continue
        for _ in range(3):
            S = np.linalg.lstsq(A[m], v[m], rcond=None)[0]; r = np.linalg.norm(v - A @ S, axis=1); m = lit & (r < max(.4, np.median(r[lit]) * 2))
        M.append((r[lit] > 1).mean())
    return dict(moves=round(float(np.mean(M)), 3), still=round(float(np.mean(np.array(M) < .03)), 3)) if M else dict(moves=0.0, still=1.0)


def tag(im, words):
    cv2.putText(im, words, (6, 18), 0, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, words, (6, 18), 0, .5, (0, 255, 255), 1, cv2.LINE_AA); return im


def grid(I, cols):
    I = I + [np.zeros_like(I[0])] * (-len(I) % cols); return np.vstack([np.hstack(I[i:i + cols]) for i in range(0, len(I), cols)])


def odd(film, folder, chosen=False):
    """{picture: [(x, y)]}: the hands that belong to nobody, in the pictures painted over figures. chosen: only those that go into the takes."""
    from . import hands, plan
    R = {}
    for s in film["shots"]:
        for e, end in (("first", ""), ("last", "end")):
            d = s.get(e, {})
            if "bodies" not in d or chosen and "hands" in d: continue
            for n in [plan.picture(s, e)] if chosen else dict.fromkeys([f'{s["id"]}_{end}{q}.png' for q in d["seeds"]] + [plan.picture(s, e)]):
                im = picture(os.path.join(folder, n)); L = [] if im is None else hands.odd(im, d["bodies"], film["people"], film["places"][plan.stands(film, d)], d.get("view"))
                if L: R[n] = L
    return R


def colours(im, W):
    """{(person, what): its colour}, as the eye tells colours apart (CIE Lab: lightness 0..100, red or green, yellow or blue)."""
    L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab); return {(n, c): np.median(L[m], 0) for n, w in W.items() for c, m in w.items() if m.sum() > im.size / 3 / 1500}


def changed(a, b):
    """How far two colours are apart. Light and shadow move the lightness in any film, so that it counts for less than the hue."""
    return float(np.hypot(np.linalg.norm(a[1:] - b[1:]), .5 * (a[0] - b[0])))


def likeness(film, folder):
    """{"person, what": [(picture, how far its colour is from the middle one of all pictures)]} for the clothes, hair and skin of placed bodies, the furthest first."""
    from . import plan, stage
    C = {}
    for s in film["shots"]:
        for e in ("first", "last"):
            d = s.get(e, {}); n = plan.picture(s, e) if "bodies" in d else ""; im = picture(os.path.join(folder, n)) if n else None
            if im is None: continue
            size = (640, 360); see = stage.camera(film["places"][plan.stands(film, d)], d.get("view"), size)
            for k, v in colours(cv2.resize(im, size, interpolation=cv2.INTER_AREA), stage.worn(d["bodies"], film["people"], see, size)).items(): C.setdefault(k, []).append((n, v))
    return {", ".join(k): sorted(((n, round(changed(v, np.median([x for _, x in V], 0)), 1)) for n, v in V), key=lambda t: -t[1]) for k, V in C.items() if len(V) > 2}


STRANGE = 14                                        # a colour that is further from its like than this is named. Good pictures and takes of one film stayed below 11


def drift(film, s, F, n=9):
    """{"person, what": (how far its colour moves from the first picture of a led take, at which picture)}, at the most; and "place": how much of what stands still around the bodies becomes something else, in parts of 1."""
    from . import moves as M, plan, stage
    g = plan.lead(film, s)["guide"]; T = M.moments(g, len(F)); w, h = 854, 480; cut = (w - 832) // 2; first = ground = None; D = {}; G = []; soft = lambda im: cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 6).astype(np.float32) / 255, cv2.COLOR_BGR2Lab); stays = len({str(v) for v in g.get("views", [0])}) == 1
    for k in np.linspace(0, len(F) - 1, n).round().astype(int):
        im = level(F[k], 832); B, view = T[k]; see = stage.camera(g["place"], view, (w, h)); O = M.order(g, k, len(F)); C = colours(im, {p: {c: m[:, cut:cut + 832] for c, m in q.items()} for p, q in stage.worn(O, g["people"], see, (w, h), B).items()}); first = first or C
        for x in C:
            if x in first and changed(C[x], first[x]) > D.get(x, (0, 0))[0]: D[x] = round(changed(C[x], first[x]), 1), int(k)
        if stays: q, _, m, _ = stage.pieces(O, g["people"], see, B); G.append((soft(im), cv2.dilate(stage.fill(np.zeros((h, w), np.uint8), q, (m > 0).astype(np.uint8)), np.ones((41, 41), np.uint8))[:, cut:cut + 832] == 0))
    R = {", ".join(x): v for x, v in D.items()}
    if G: still = np.logical_and.reduce([m for _, m in G]); V = [float((np.linalg.norm(L[still] - G[0][0][still], axis=1) > STRANGE).mean()) for L, _ in G] if still.mean() > .05 else [0]; R["place"] = round(max(V), 2), int(np.linspace(0, len(F) - 1, n).round()[int(np.argmax(V))])
    return R


def strayed(film, folder):
    """[sentence] for what no longer looks like itself: from picture to picture, and within the takes whose bodies are led. A hint where to look; light, smoke and a flash change colours too."""
    from . import plan
    L = [f"{n}: the {k.split(', ')[1]} of {k.split(', ')[0]} has another colour than in the other pictures ({v})" for k, V in likeness(film, folder).items() for n, v in V if v > STRANGE]
    for s in film["shots"]:
        for q in s["takes"] if plan.guided(film, s) else []:
            p = os.path.join(folder, plan.take(s["id"], q)); F = frames(p) if os.path.exists(p) else []
            if len(F) < s["frames"]: continue
            for k, (v, at) in drift(film, s, F[:s["frames"]]).items():
                if k == "place": L += [f'{s["id"]}.{q}: {v:.0%} of the place around the bodies is something else by picture {at}'] if v > .1 else []
                elif v > STRANGE: L.append(f'{s["id"]}.{q}: the {k.split(", ")[1]} of {k.split(", ")[0]} changes its colour by picture {at} ({v})')
    return L


def crowded(film, folder, every=3):
    """[sentence] for every take in which more hands are found than its people have: a third arm, or a stranger."""
    from . import hands as H, plan
    L = []
    for s in film["shots"]:
        N = {r for d in (plan.opens(film, s), s.get("last", {})) for r in d.get("see", []) if r in film.get("people", {})}
        for q in s["takes"] if N else []:
            p = os.path.join(folder, plan.take(s["id"], q)); F = frames(p) if os.path.exists(p) else []; C = [(sum(v > H.SURE for *_, v in H.find(F[k])), k) for k in range(0, len(F), every)]; n, k = max(C, key=lambda c: c[0], default=(0, 0))
            if n > 2 * len(N): L.append(f'{s["id"]}.{q}: {n} hands at picture {k}, and {"one person has" if len(N) == 1 else f"{len(N)} people have"} {2 * len(N)}')
    return L


def seams(film, folder):
    """[sentence] for every shot that goes on from another take: how far its beginning is from the pictures it was given, which the eye sees as a jump."""
    from . import plan
    L = []
    for s in film["shots"]:
        if "goes_on" not in s: continue
        q, to = plan.joined(film, s); a = os.path.join(folder, plan.take(plan.before(film, s)["id"], q)); A = [level(x, 416) for x in frames(a, 832)] if os.path.exists(a) else []
        for t in s["takes"]:
            b = os.path.join(folder, plan.take(s["id"], t)); N = [level(x, 416) for x in frames(b, 832)] if os.path.exists(b) else []
            if len(A) <= to or len(N) < plan.KEEP + 2: continue
            d = lambda x, y: float(np.abs(cv2.GaussianBlur(x, (0, 0), 1.5).astype(int) - cv2.GaussianBlur(y, (0, 0), 1.5)).mean()); jump, usual = d(A[to], N[plan.KEEP]), max(d(A[to - 1], A[to]), d(N[plan.KEEP], N[plan.KEEP + 1]), .5)
            L.append(f'{s["id"]}.{t} goes on from {os.path.basename(a)}, picture {to}: ' + ("smoothly" if jump < 2.5 * usual else f"with a jump, {jump / usual:.1f} times the step between two pictures; try another take"))
    return L


CLOSE = 200                                         # pixels: a hand on the sheets


def hands(film, folder, out):
    """Every hand of the chosen pictures, large; beside a hand of placed bodies the one of the figure. This is for the eye: no program that may be used here can count fingers (README)."""
    from . import hands as H, plan, stage
    R = []; show = lambda im, at, words: tag(H.window(im, *at, CLOSE), words)
    for s in film["shots"]:
        for e in ("first", "last"):
            if e not in s: continue
            d = s[e]; n = plan.picture(s, e); im = picture(os.path.join(folder, n))
            if im is None: continue
            if "bodies" in d:
                g = d["bodies"], film["people"], film["places"][plan.stands(film, d)], d.get("view"); F = stage.draw(None, *g, size=(1920, 1080))
                for m, at in H.where(*g).items(): R += [show(im, at, f'{s["id"]} {e}'), show(F, at, m)]
            elif plan.peopled(film, d):
                L = [show(im, (x, y, .15), f'{s["id"]} {e} {x:.2f} {y:.2f}') for x, y, _ in H.find(im)[:8]]; R += L + [np.zeros_like(L[0])] * (len(L) % 2) if L else []
    if R: save(out, grid(R, 8))
    return len(R)


def taken(film, folder, out, n=8):
    """The hands of every take at n moments: a row for each hand of bodies that are led, otherwise whatever hands are found."""
    from . import hands as H, moves as M, plan
    R = []
    for s in film["shots"]:
        for q in s["takes"]:
            p = os.path.join(folder, plan.take(s["id"], q)); F = frames(p)[:s["frames"]] if os.path.exists(p) else []
            if not F: continue
            T = M.hands(plan.lead(film, s)["guide"], s["frames"]) if plan.guided(film, s) else None; raw = F
            cuts = sorted({(c["from"], min(c["to"], len(F) - 1), c.get("fingers") == "figure", tuple(sorted(set(plan.held(c)))) if c.get("fingers") == "figure" else ()) for c in film.get("cut", []) if (c["shot"], c["take"]) == (s["id"], q) and c["from"] < len(F)}) or [(0, len(F) - 1, False, ())]          # every part that goes into the film
            for a, b, own, held in cuts:
                F = raw; held = [k for k in held if k < len(raw)]; ids = np.array(held)[np.linspace(0, len(held) - 1, n).round().astype(int)] if own and T and held else np.linspace(a, b, n).round().astype(int)
                if own and T and held: from . import close; F = close.redrawn({k: raw[k] for k in held}, plan.lead(film, s)["guide"], s["frames"]); [print(f'{s["id"]}.{q}: the painted {m} is not near its place in picture {k}, and stays as it is') for k, m in close.redrawn.missed]                    # as the finished part will have them
                if T: R += [tag(H.window(level(F[i]), *T[i][m], CLOSE), f'{s["id"]}.{q} {i}' + ("" if k else f" {m}")) if m in T[i] else np.zeros((CLOSE, CLOSE, 3), np.uint8) for m in sorted({m for i in ids for m in T[i]}) for k, i in enumerate(ids)]
                else:
                    L = [[tag(H.window(F[i], x, y, .15, CLOSE), f'{s["id"]}.{q} {i}') for x, y, _ in H.find(F[i])[:4]] for i in ids]
                    for k in range(max(map(len, L))): R += [l[k] if k < len(l) else np.zeros((CLOSE, CLOSE, 3), np.uint8) for l in L]
    if R: save(out, grid(R, n))
    return len(R)


def ring(im, L):
    for x, y in L: cv2.circle(im, (round(x * im.shape[1]), round(y * im.shape[0])), im.shape[1] // 32, (40, 40, 255), max(2, im.shape[1] // 240), cv2.LINE_AA)
    return im


def starts(film, folder, out, odd={}):
    """Every start picture, and every last one, beside the others of its shot: choose `use`."""
    E = [(s, e, end) for s in film["shots"] for e, end in (("first", ""), ("last", "end")) if e in s]; R = []; cols = max(len(s[e]["seeds"]) for s, e, _ in E)
    for s, e, end in E:
        for q in range(cols):
            S = s[e]["seeds"]; p = f'{folder}/{s["id"]}_{end}{S[q]}.png' if q < len(S) else ""; im = picture(p) if p else None
            im = np.zeros((270, 480, 3), np.uint8) if im is None else cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA); R.append(tag(ring(im, odd.get(os.path.basename(p), [])), os.path.basename(p)))
    save(out, grid(R, cols))


def story(film):
    """What happens, shot after shot. Every shot has to begin where the one before it ended."""
    from . import plan
    return [f'{k + 1}. {s["id"]}\n   begins: {plan.say(film, s.get("begins", "?"))}\n   ends:   {plan.say(film, s.get("ends", "?"))}' for k, s in enumerate(film["shots"])]


def board(film, folder, out, w=800, odd={}):
    """The storyboard: the chosen first and last picture of every shot, one under the other. All that is wrong here will be wrong in the film, and costs nothing yet."""
    from . import plan
    h = w * 9 // 16; R = []
    for k, s in enumerate(film["shots"]):
        for e in ("first", "last"):
            im = picture(os.path.join(folder, plan.picture(s, e))) if e in s else None; words = "" if e in s else ", not drawn"
            if e == "first" and "goes_on" in s: q, to = plan.joined(film, s); p = os.path.join(folder, plan.take(plan.before(film, s)["id"], q)); F = frames(p) if os.path.exists(p) else []; im = F[to] if len(F) > to else None; words = f", goes on from picture {to} of {os.path.basename(p)}" + ("" if F else ", not made yet")
            R.append(tag(np.zeros((h, w, 3), np.uint8) if im is None else ring(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), odd.get(plan.picture(s, e), []) if e in s else []), f'{k + 1} {s["id"]}: {e}{words}'))
    save(out, grid(R, 2))


def figures(film, folder, out, w=800):
    """The storyboard before anything is painted, drawn by code: free, and at once. It needs no picture of the place, but uses it."""
    from . import plan, stage
    h = w * 9 // 16; R = [tag(cv2.resize(stage.ruler(picture(os.path.join(folder, plan.empty(film, n))), p), (w, h), interpolation=cv2.INTER_AREA), f"{n}: metres, horizon, people of 1.80") for n, p in film.get("places", {}).items() if "metre" in p]; R += [np.zeros((h, w, 3), np.uint8)] * (len(R) % 2)
    for k, s in enumerate(film["shots"]):
        for e in ("first", "last"):
            d = plan.opens(film, s) if e == "first" else s.get(e, {}); im = np.zeros((h, w, 3), np.uint8); words = ", goes on" if e == "first" and "goes_on" in s else "" if e in s else ", not drawn"
            if "bodies" in d: r = plan.stands(film, d); im = cv2.resize(stage.draw(picture(os.path.join(folder, plan.empty(film, r))), d["bodies"], film["people"], film["places"][r], d.get("view")), (w, h), interpolation=cv2.INTER_AREA)
            elif e in s: words = ", no bodies"
            R.append(tag(im, f'{k + 1} {s["id"]}: {e}{words}'))
    if not R: raise ValueError("nothing to show yet: no place has its measures (ground, horizon, metre), and there are no shots")
    save(out, grid(R, 2))


def moves(film, folder, out):
    """The movement of every shot whose bodies are led, as a row of figures: whether the right hand strikes, and nobody goes through another."""
    from . import moves as M, plan
    R = []
    for k, s in enumerate(film["shots"]):
        if not plan.guided(film, s): continue
        j = plan.lead(film, s); row = M.strip(j["guide"], picture(os.path.join(folder, j["plate"])), s["frames"]); tag(row[0], f'{k + 1} {s["id"]}'); R += row
    if R: save(out, grid(R, 4))
    return bool(R)


def doubts(film):
    """[sentence] for what the figures do that a human body does not: a pose nobody can keep, a joint or a limb on its way through the impossible. Free, and before anything is painted."""
    from . import moves as M, plan, stage
    L = []
    for s in film["shots"]:
        L += [f'{s["id"]}, {e}: {w}' for e in ("first", "last") if "bodies" in s.get(e, {}) for w in stage.balance(stage.posed(s[e]["bodies"], film["people"])[0], s[e]["bodies"])]
        if plan.guided(film, s): L += [f'{s["id"]}, {w}' for w in M.notes(plan.lead(film, s)["guide"], s["frames"])]
    return L


def takes(film, folder, out, n=16):
    """Every take as a row of numbered frames, and what moves in it: choose the cut."""
    R = []; T = {}
    for s in film["shots"]:
        for q in s["takes"]:
            p = f'{folder}/{s["id"]}.{q}.mp4'
            if not os.path.exists(p): continue
            F = frames(p, 240)
            if not F: T[f'{s["id"]}.{q}'] = "cannot be read"; continue
            T[f'{s["id"]}.{q}'] = moving(p); ids = np.linspace(0, len(F) - 1, n).round().astype(int)
            R += [tag(F[i], f'{s["id"]}.{q}' if k == 0 else str(i)) for k, i in enumerate(ids)]
    if R: save(out, grid(R, n // 2))
    return T
