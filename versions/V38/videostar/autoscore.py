"""Automatic candidate ranking from measurable signals.

This ranks takes before a human or agent looks at them. It does not replace the
rubric: the signals are proxies and every winner must still be inspected frame by frame.

Signals (all computed from decoded frames):
- prop_track: the most saturated yellow region (configurable hue box) per frame. Reports
  presence, hue drift (species/colour drift proxy) and, inside a window, area flicker
  (wing flapping proxy: a walking insect with folded wings keeps a steady silhouette).
- parallax: median homography reprojection error of tracked corners between frames
  0.5 s apart. A zoom or pan fits a single homography (error near 0); a real dolly with
  depth does not.
- detail: Laplacian energy inside detected faces (retouched skin scores low).
- seams: per-frame sharpness jumps, to expose a spliced segment rendered at a lower resolution.
"""
from __future__ import annotations
import subprocess
import numpy as np

try:
    import cv2  # optional dependency (opencv-python-headless)
except ImportError:  # pragma: no cover
    cv2 = None


def decode_rgb(path: str, width: int = 480) -> tuple[np.ndarray, float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(out[0]), int(out[1])
    num, den = out[2].split("/")
    fps = float(num) / float(den)
    hh = int(round(h * width / w / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{hh}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, hh, width, 3), fps


def yellow_mask(fr: np.ndarray, min_sat: int = 110, largest: bool = True) -> np.ndarray:
    """Saturated yellow pixels; with OpenCV, only the largest blob (ignores warm haze specks)."""
    f = fr.astype(np.int16)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    m = (np.minimum(r, g) - b > min_sat) & (np.abs(r - g) < 60) & (r > 150)
    if largest and cv2 is not None and m.any():
        n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        if n > 1:
            k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            m = lab == k
    return m


def skin_mask(fr: np.ndarray) -> np.ndarray:
    f = fr.astype(np.int16)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    return (r > 120) & (r > g + 12) & (g > b) & (r - b > 35) & (r - b < 140)


def touching(fr: np.ndarray, m: np.ndarray, band: int = 6) -> bool:
    """True when skin-tone pixels lie directly under the prop's lowest pixels (contact proxy)."""
    ys, xs = np.nonzero(m)
    if len(ys) < 8:
        return False
    y1 = ys.max()
    x0, x1 = xs.min(), xs.max()
    reg = fr[y1:y1 + band, x0:x1 + 1]
    return reg.size > 0 and skin_mask(reg).mean() > 0.15


def prop_track(frames: np.ndarray, fps: float, window: tuple[float, float] | None = None,
               contact_window: tuple[float, float] | None = None) -> dict:
    areas, hues, cents, touch = [], [], [], []
    c0, c1 = (int(contact_window[0] * fps), int(contact_window[1] * fps)) if contact_window else (0, -1)
    for idx, fr in enumerate(frames):
        m = yellow_mask(fr)
        a = int(m.sum())
        areas.append(a)
        if c0 <= idx < c1:
            touch.append(touching(fr, m))
        if a > 8:
            px = fr[m].astype(np.float32)
            hues.append(float((px[:, 1] / (px[:, 0] + 1)).mean()))
            ys, xs = np.nonzero(m)
            cents.append((xs.mean(), ys.mean()))
        else:
            hues.append(np.nan)
            cents.append((np.nan, np.nan))
    areas = np.array(areas, float)
    hues = np.array(hues)
    res = {"presence": float((areas > 8).mean()), "hue_drift": float(np.nanstd(hues)) if np.isfinite(hues).any() else 1.0}
    if touch:
        res["contact"] = float(np.mean(touch))
    if window:
        i0, i1 = int(window[0] * fps), int(window[1] * fps)
        a = areas[i0:i1]
        a = a[a > 8]
        res["flap"] = float(np.abs(np.diff(a)).mean() / a.mean()) if len(a) > 3 else 1.0
        c = np.array(cents[i0:i1])
        c = c[np.isfinite(c).all(1)]
        res["jitter"] = float(np.linalg.norm(np.diff(c, 2, axis=0), axis=1).mean() / frames.shape[2]) if len(c) > 3 else 1.0
    return res


def parallax(frames: np.ndarray, fps: float, t0: float = 1.5, t1: float = 6.0, step: float = 0.5) -> float:
    if cv2 is None:
        return float("nan")
    errs = []
    t = t0
    while t + step <= t1:
        a = cv2.cvtColor(frames[int(t * fps)], cv2.COLOR_RGB2GRAY)
        b = cv2.cvtColor(frames[int((t + step) * fps)], cv2.COLOR_RGB2GRAY)
        p = cv2.goodFeaturesToTrack(a, 400, 0.01, 6)
        if p is not None and len(p) >= 12:
            q, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None)
            ok = st.ravel() == 1
            if ok.sum() >= 12:
                H, _ = cv2.findHomography(p[ok], q[ok], cv2.RANSAC, 3.0)
                if H is not None:
                    proj = cv2.perspectiveTransform(p[ok], H)
                    errs.append(float(np.median(np.linalg.norm((proj - q[ok]).reshape(-1, 2), axis=1))))
        t += step
    return float(np.median(errs)) if errs else float("nan")


def detail(path: str, t0: float = 5.0, t1: float = 8.0, n: int = 6) -> float:
    if cv2 is None:
        return float("nan")
    frames, fps = decode_rgb(path, 1920)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    vals = []
    for i in np.linspace(int(t0 * fps), min(len(frames) - 1, int(t1 * fps)), n).astype(int):
        g = cv2.cvtColor(frames[i], cv2.COLOR_RGB2GRAY)
        faces = casc.detectMultiScale(g, 1.2, 5, minSize=(120, 120))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            crop = cv2.resize(g[y + h // 4:y + 3 * h // 4, x + w // 6:x + 5 * w // 6], (256, 256)).astype(np.float32)
            vals.append(float(cv2.Laplacian(crop, cv2.CV_32F).var() / (crop.mean() + 1)))
    return float(np.median(vals)) if vals else float("nan")


def seams(frames: np.ndarray, z: float = 5.0) -> list[int]:
    gray = frames.astype(np.float32).mean(3)
    lap = np.array([np.abs(np.diff(g, 2, 0)).mean() + np.abs(np.diff(g, 2, 1)).mean() for g in gray])
    d = np.abs(np.diff(np.log(lap + 1e-6)))
    med, mad = np.median(d), np.median(np.abs(d - np.median(d))) + 1e-4
    return [int(i + 1) for i, v in enumerate(d) if v > med + z * mad and v > 0.04]


def rank_score(m: dict) -> float:
    """Heuristic 0-10 ranking value. Weights favour the defects targeted this round."""
    s = 2.0
    s += 2.0 * (1 - min(1.0, m.get("flap", 1.0) / 0.08))          # steady silhouette while landing
    s += 2.0 * min(1.0, m.get("contact", 0.0) / 0.8)              # prop rests on skin during the carry
    s += 1.0 * (1 - min(1.0, m.get("hue_drift", 1.0) / 0.03))    # colour held
    s += 0.5 * min(1.0, m.get("presence", 0.0) / 0.9)
    px = m.get("parallax")
    if px == px and px is not None:
        s += 1.5 * min(1.0, px / 4.0)
    det = m.get("detail")
    if det == det and det is not None:
        s += 1.0 * min(1.0, det / 4.0)
    s -= min(2.0, 0.5 * len(m.get("seams", [])))
    return round(max(0.0, min(10.0, s)), 2)


def measure(path: str, landing: tuple[float, float] = (2.8, 5.0), carry: tuple[float, float] = (4.0, 6.2)) -> dict:
    frames, fps = decode_rgb(path)
    m = prop_track(frames, fps, landing, carry)
    m["parallax"] = parallax(frames, fps)
    m["detail"] = detail(path)
    m["seams"] = seams(frames)
    m["rank"] = rank_score(m)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}
