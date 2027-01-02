"""Counts the hands. Painters give people a third one; the plan knows where every hand of a placed body has to be, so that code can tell.

The finder is hand_detect_v1.0_s of deepghs/anime_hand_detection (45 MB, licence openrail), made for drawings. It is fetched once and runs without a card."""
import hashlib, os, urllib.request
import cv2
import numpy as np
try: from . import stage
except ImportError: import stage                      # on Modal they lie side by side

URL = "https://huggingface.co/deepghs/anime_hand_detection/resolve/dba2c5bec15fcee9ac4909b244a84e8783cf46a2/hand_detect_v1.0_s/model.onnx"
PRINT = "408750ad39645fcdc0c5e774aa45a73941b2e785fc5611fb7d3d9790a41899c0"
NEAR = .45                                          # metres: a hand that lies further from where the plan has one is another hand
SEEN, SURE = .25, .5                                # how sure the finder is of a hand that may be the one looked for, and of one that is too many
net = None


def finder(shelf=None):
    """The finder itself. A ValueError says why there is none."""
    global net
    if net is None:
        shelf = shelf or os.environ.get("VIDEOSTAR_MODELS") or os.path.join(os.path.expanduser("~"), "videostar-models"); p = os.path.join(shelf, "hands.onnx")
        if not os.path.exists(p):
            try:
                with urllib.request.urlopen(URL, timeout=60) as r: b = r.read()
            except OSError as e: raise ValueError(f'the finder of hands did not come from huggingface.co ({e}). Try again later, or count the hands yourself and say so: "hands": "counted" beside the "use" of every picture with bodies') from None
            if hashlib.sha256(b).hexdigest() != PRINT: raise ValueError("the finder of hands came damaged from huggingface.co")
            os.makedirs(shelf, exist_ok=True)
            with open(p + ".part", "wb") as f: f.write(b)
            os.replace(p + ".part", p)
        try: net = cv2.dnn.readNetFromONNX(p)
        except cv2.error as e: raise ValueError(f"this OpenCV cannot read the finder of hands ({str(e).strip()[:200]})") from None
    return net


def find(im):
    """[(x, y, how sure)] of every hand in a picture; x and y are parts of it."""
    h, w = im.shape[:2]; k = 1280 / w; q = cv2.resize(im, (1280, round(h * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); c = np.full((-(-q.shape[0] // 32) * 32, 1280, 3), 114, np.uint8); c[:q.shape[0]] = q
    n = finder(); n.setInput(cv2.dnn.blobFromImage(c, 1 / 255, swapRB=True)); y = n.forward()[0].T; y = y[y[:, 4] > SEEN]; B = [[float(a - c / 2), float(b - d / 2), float(c), float(d)] for a, b, c, d in y[:, :4]]
    return [(float(y[i, 0]) / 1280, float(y[i, 1]) / q.shape[0], float(y[i, 4])) for i in np.array(cv2.dnn.NMSBoxes(B, y[:, 4].astype(float).tolist(), SEEN, .5), int).ravel()]


def odd(im, bodies, people, place, view=None):
    """[(x, y)] of what is wrong: hands that belong to nobody (one too many, or far from where it should be), and places in the picture where a hand should be and is none near: an empty sleeve."""
    J, _ = stage.joints(bodies, people); see = stage.camera(place, view, (1, 1)); W = 16 / 9 / place["metre"]; F = find(im); L = []; gone = []; behind = stage.covered(bodies, people, place, view)
    for n in bodies:
        for q in stage.SIDES:
            x, y = see(J[n]["hand_" + q], bodies[n].get("back", 0))
            l = [(np.hypot((f[0] - x) / see.full[0] * W, (f[1] - y) / see.metre()), i, (n, q)) for i, f in enumerate(F)]; L += l
            if 0 < x < 1 and 0 < y < 1 and (n, q) not in behind and not any(d <= NEAR for d, *_ in l): gone.append((float(x), float(y)))          # two hands that touch are found as one
    here, theirs = set(), set()
    for d, i, w in sorted(L):
        if d <= NEAR and i not in here and w not in theirs: here.add(i); theirs.add(w)
    return [(x, y) for i, (x, y, sure) in enumerate(F) if i not in here and sure > SURE] + gone


def where(bodies, people, place, view=None):
    """{"person.near": (x, y, w)}: the middle of every hand that lies in the picture, and how wide the window around it is, in parts of the picture."""
    J = stage.joints(bodies, people)[0]; see = stage.camera(place, view, (16, 9)); R = {}
    for n, p in bodies.items():
        for q in stage.SIDES:
            x, y = see(J[n]["hand_" + q], p.get("back", 0)) / (16, 9)
            if 0 < x < 1 and 0 < y < 1: R[f"{n}.{q}"] = float(x), float(y), float(stage.WIDE * see.metre(p.get("back", 0)) / 16)
    return R


def window(im, x, y, w, size):
    """A square window of a picture around a point, size pixels wide. What lies beyond the edge repeats the edge."""
    k = size / (w * im.shape[1]); M = np.float32([[k, 0, size / 2 - x * im.shape[1] * k], [0, k, size / 2 - y * im.shape[0] * k]])
    if k < .5: f = 2 * k; im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); return window(im, x, y, w, size)
    return cv2.warpAffine(im, M, (size, size), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def mended(im, new, x, y, w):
    """The picture with a window painted anew: it is laid in softly, in the light of what stands around it."""
    h, W = im.shape[:2]; side = new.shape[0]; yy, xx = np.mgrid[:side, :side]; r = np.hypot(xx - side / 2 + .5, yy - side / 2 + .5) / (side / 2); soft = np.clip((.95 - r) / .25, 0, 1).astype(np.float32); old = window(im, x, y, w, side).astype(np.float32); rim = (r > .75) & (r < .97)
    new = new.astype(np.float32) + np.clip(old[rim].mean(0) - new[rim].mean(0), -24, 24); k = w * W / side; M = np.float32([[k, 0, x * W - side / 2 * k], [0, k, y * h - side / 2 * k]])
    lay = lambda q: cv2.warpAffine(cv2.GaussianBlur(q, (0, 0), max(.01, .4 / k)) if k < .8 else q, M, (W, h), flags=cv2.INTER_LINEAR); a = lay(soft)[..., None]; return np.clip(im * (1 - a) + lay(new) * a, 0, 255).round().astype(np.uint8)
