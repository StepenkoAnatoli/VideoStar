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
            for n in [plan.picture(s, e)] if chosen else [f'{s["id"]}_{end}{q}.png' for q in d["seeds"]]:
                im = picture(os.path.join(folder, n)); L = [] if im is None else hands.odd(im, d["bodies"], film["people"], film["places"][plan.stands(film, d)], d.get("view"))
                if L: R[n] = L
    return R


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
            im = picture(os.path.join(folder, plan.picture(s, e))) if e in s else None
            R.append(tag(np.zeros((h, w, 3), np.uint8) if im is None else ring(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), odd.get(plan.picture(s, e), [])), f'{k + 1} {s["id"]}: {e}' + ("" if e in s else ", not drawn")))
    save(out, grid(R, 2))


def figures(film, folder, out, w=800):
    """The storyboard before anything is painted, drawn by code: free, and at once. It needs no picture of the place, but uses it."""
    from . import plan, stage
    h = w * 9 // 16; R = [tag(cv2.resize(stage.ruler(picture(os.path.join(folder, plan.empty(film, n))), p), (w, h), interpolation=cv2.INTER_AREA), f"{n}: metres, horizon, people of 1.80") for n, p in film.get("places", {}).items() if "metre" in p]; R += [np.zeros((h, w, 3), np.uint8)] * (len(R) % 2)
    for k, s in enumerate(film["shots"]):
        for e in ("first", "last"):
            d = s.get(e, {}); im = np.zeros((h, w, 3), np.uint8); words = "" if e in s else ", not drawn"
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
