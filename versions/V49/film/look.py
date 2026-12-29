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


def starts(film, folder, out):
    """Every start picture beside the others of its shot: choose `use`."""
    R = []; cols = max(len(s["first"]["seeds"]) for s in film["shots"])
    for s in film["shots"]:
        for q in range(cols):
            S = s["first"]["seeds"]; p = f'{folder}/{s["id"]}_{S[q]}.png' if q < len(S) else ""; im = picture(p) if p else None
            im = np.zeros((270, 480, 3), np.uint8) if im is None else cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA); R.append(tag(im, os.path.basename(p)))
    save(out, grid(R, cols))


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
