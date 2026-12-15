"""Show, don't describe: break a reference clip into transferable techniques.

From any video this extracts what can be reused without copying what it shows: where the
cuts fall (rhythm), what the camera does in each shot (static, pan, tilt, push-in,
pull-out, handheld; from phase correlation and a scale search), how much moves, the light
key and palette, and the sound's loudness envelope and hits. The output is a technique
card a scene can follow ("move, then hold 0.8 s"; "cut every 2.4 s").

Not analysed: type, faces and anything needing recognition.
"""
from __future__ import annotations
import subprocess
import numpy as np
from videostar import qc


def _window(h, w):
    return np.outer(np.hanning(h), np.hanning(w))


def phase_shift(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """Translation (dx, dy) in pixels that moves image a onto image b."""
    win = _window(*a.shape)
    F, G = np.fft.fft2(a * win), np.fft.fft2(b * win)
    R = G * np.conj(F)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(int(r.argmax()), r.shape)

    def sub(v, i, n):
        l, c, rr = v[(i - 1) % n], v[i], v[(i + 1) % n]
        d = l - 2 * c + rr
        return i + (0.5 * (l - rr) / d if abs(d) > 1e-12 else 0.0)
    fy, fx = sub(r[:, x], y, r.shape[0]), sub(r[y, :], x, r.shape[1])
    if fy > r.shape[0] / 2: fy -= r.shape[0]
    if fx > r.shape[1] / 2: fx -= r.shape[1]
    return float(fx), float(fy)


def _scaled(a: np.ndarray, s: float) -> np.ndarray:
    """a magnified by s about its centre (bilinear)."""
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    cy, cx = (h - 1) / 2, (w - 1) / 2
    sy, sx = cy + (yy - cy) / s, cx + (xx - cx) / s
    y0, x0 = np.clip(np.floor(sy).astype(int), 0, h - 2), np.clip(np.floor(sx).astype(int), 0, w - 2)
    fy, fx = np.clip(sy - y0, 0, 1), np.clip(sx - x0, 0, 1)
    return (a[y0, x0] * (1 - fy) * (1 - fx) + a[y0 + 1, x0] * fy * (1 - fx)
            + a[y0, x0 + 1] * (1 - fy) * fx + a[y0 + 1, x0 + 1] * fy * fx)


def _scale_fit(a: np.ndarray, b: np.ndarray, steps: tuple[float, ...]) -> float:
    """One-way fit: the magnification of a that best matches b over the central crop."""
    h, w = a.shape
    c = (slice(h // 5, h - h // 5), slice(w // 5, w - w // 5))
    err = [float(np.abs(_scaled(a, s)[c] - b[c]).mean()) for s in steps]
    i = int(np.argmin(err))
    if 0 < i < len(steps) - 1:
        # The mean absolute error is V-shaped near its minimum, so fit a V (equal slopes), not a
        # parabola: a parabola pulls the estimate toward the grid point and read a 0.2% zoom as 0.12%.
        l, m, r = err[i - 1], err[i], err[i + 1]
        d = max(l, r) - m
        off = 0.5 * (l - r) / d if d > 1e-12 else 0.0
        return float(steps[i] + off * (steps[1] - steps[0]))
    return float(steps[i])


def scale_change(a: np.ndarray, b: np.ndarray, steps=(0.97, 0.98, 0.99, 1.0, 1.01, 1.02, 1.03)) -> float:
    """Scale of b relative to a (above 1 is a push-in).

    Fitted both ways and combined as sqrt(s(a to b) / s(b to a)), which cancels the one-way fit's
    own bias: one way, identical frames of the Holdshort film read +0.046% a frame, so five still
    seconds added up to a 7% push-in.
    """
    return float(np.sqrt(_scale_fit(a, b, steps) / _scale_fit(b, a, steps)))


def cut_frames(fr: np.ndarray, fps: float) -> list[int]:
    """Cuts from luma-histogram jumps or isolated picture-change spikes.

    A single odd frame (a flash, a frame of white) jumps in and out again, which reads as
    cuts on two neighbouring frames. If the picture after it matches the one before, it was
    a flash and is no cut; otherwise it is one cut, where the new picture starts."""
    hist = {int(round(t * fps)) for t in qc.cut_times(fr, fps)}
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    out = set(hist)
    for i in range(len(d)):
        nb = np.concatenate([d[max(0, i - 8):i], d[i + 1:i + 9]])
        if len(nb) >= 4 and d[i] > max(0.03, 6 * np.median(nb) + 1e-4):
            out.add(i + 1)
    for k in sorted(out):
        if 0 < k and k in out and k + 1 in out and k + 1 < len(fr):
            out.discard(k)
            nb = np.concatenate([d[max(0, k - 9):k - 1], d[k + 1:k + 9]])
            # two frames apart, a moving shot changes about twice as much as in one frame
            if np.abs(fr[k + 1] - fr[k - 1]).mean() <= max(0.03, 4 * float(np.median(nb)) if len(nb) else 0.03):
                out.discard(k + 1)
    return sorted(f for f in out if 0 < f < len(fr))


# A frame counts as moving when the picture slides faster than MOVE_STILL (% of the width a
# second) or its scale changes faster than ZOOM_STILL (a fraction a second). Both are speeds, so
# a move reads the same at any frame rate; at 30 fps they are 0.15% and 0.0002 a frame. Still
# frames of the Holdshort film read a scale of 1 at the median. A light switching on or off in a
# still frame can read up to 0.0003 a frame and so break a hold: the fit sees picture change,
# not only the camera. So can heavy grain: independent noise of 2% of full scale in each
# frame reads up to 0.0006 a frame on test images, where 1% stays under 0.00011.
MOVE_STILL = 4.5
ZOOM_STILL = 0.006


def classify(dx: np.ndarray, dy: np.ndarray, sc: np.ndarray, fps: float, width: int) -> dict:
    """Camera move of one shot from per-frame translation (px) and scale."""
    if len(dx) == 0:
        return {"move": "static"}
    px = width / 100.0  # 1% of the frame width
    vx, vy = float(np.median(dx)) * fps / px, float(np.median(dy)) * fps / px  # % of width per second
    zoom = float(np.prod(sc)) - 1.0
    jitter = float(np.std(dx - np.convolve(dx, np.ones(5) / 5, "same"))) * fps / px if len(dx) > 5 else 0.0
    moving = ((np.abs(dx) + np.abs(dy)) * fps / px > MOVE_STILL) | (np.abs(np.asarray(sc) - 1.0) * fps > ZOOM_STILL)
    holds = []
    run = 0
    for m in moving:
        run = 0 if m else run + 1
        holds.append(run)
    longest_hold = max(holds, default=0) / fps
    if abs(zoom) > 0.04:
        move = "push-in" if zoom > 0 else "pull-out"
    elif max(abs(vx), abs(vy)) > 1.0:
        move = ("pan right" if vx < 0 else "pan left") if abs(vx) >= abs(vy) else ("tilt down" if vy < 0 else "tilt up")
    else:
        move = "static"
    if jitter > 2.0:
        move += ", handheld"
    return {"move": move, "pan_pct_per_s": round(vx, 2), "tilt_pct_per_s": round(vy, 2), "zoom": round(zoom, 3),
            "jitter": round(jitter, 2), "longest_hold_s": round(longest_hold, 2)}


def palette(path: str, k: int = 5, width: int = 48, step: int = 6) -> list[str]:
    info = qc.probe(path)
    h = int(round(info["height"] * width / info["width"] / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(-1, 3)[::step].astype(np.float64)
    rng = np.random.default_rng(0)
    cent = px[rng.choice(len(px), k, replace=False)]
    for _ in range(12):
        lab = ((px[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
        cent = np.array([px[lab == i].mean(0) if (lab == i).any() else cent[i] for i in range(k)])
    counts = np.bincount(lab, minlength=k)
    return ["#%02x%02x%02x" % tuple(int(v) for v in cent[i]) for i in np.argsort(-counts)]


def sound_hits(path: str, gap: float = 0.12, limit: int = 60) -> list[float]:
    """Times of sharp sound onsets, at least `gap` seconds apart.

    A hit must clear the same floor av_sync uses. In a mix with a steady bed the median and
    spread of the rises are near zero; without the floor, a ripple of the bed passed for a hit
    once per `gap` (the Holdshort film read 60 hits in its first 7.6 s).
    """
    from . import checks
    flux, hop = checks.audio_onsets(path)
    med = float(np.median(flux))
    thr = max(checks.MIN_RISE, med + 8 * (float(np.median(np.abs(flux - med))) + 1e-6))
    peaks = [i for i in range(len(flux)) if flux[i] > thr and flux[i] >= (flux[i - 1] if i else 0.0)
             and flux[i] >= (flux[i + 1] if i + 1 < len(flux) else 0.0)]
    hits, last = [], -1.0
    for i in peaks:
        if i * hop - last > gap:
            hits.append(round(i * hop, 3)); last = i * hop
    return hits[:limit]


def decompose(path: str, width: int = 160) -> dict:
    info = qc.probe(path)
    fps = info["fps"]
    fr = qc.frames(path, width=width).astype(np.float64)
    cuts = cut_frames(fr.astype(np.float32), fps)
    bounds = [0] + cuts + [len(fr)]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        seg = fr[a:b]
        dx, dy, sc = [], [], []
        for i in range(1, len(seg)):
            x, y = phase_shift(seg[i - 1], seg[i])
            dx.append(x); dy.append(y)
            sc.append(scale_change(seg[i - 1], seg[i]))
        cam = classify(np.array(dx), np.array(dy), np.array(sc), fps, width)
        energy = float(np.abs(np.diff(seg, axis=0)).mean()) if len(seg) > 1 else 0.0
        shots.append({"start": round(a / fps, 3), "duration": round((b - a) / fps, 3), "camera": cam,
                      "motion_energy": round(energy, 4), "luma": round(float(seg.mean()), 3),
                      "contrast": round(float(seg.std()), 3)})
    lengths = [s["duration"] for s in shots]
    card = {"source": {"duration": round(info["duration"], 3), "fps": fps, "size": [info["width"], info["height"]]},
            "cuts": [round(c / fps, 3) for c in cuts], "shots": shots,
            "rhythm": {"shots": len(shots), "mean_shot_s": round(float(np.mean(lengths)), 2),
                       "cuts_per_10s": round(10 * len(cuts) / max(info["duration"], 1e-6), 2)},
            "palette": palette(path), "not_analysed": ["type", "faces", "objects"]}
    if info["audio"]:
        card["sound"] = {"hits": sound_hits(path)}
    card["techniques"] = describe(card)
    return card


def describe(card: dict) -> list[str]:
    out = [f"{card['rhythm']['shots']} shots, a cut every {card['rhythm']['mean_shot_s']} s on average"]
    for i, s in enumerate(card["shots"], 1):
        c = s["camera"]
        hold = f", holds still {c['longest_hold_s']} s" if c.get("longest_hold_s") else ""
        out.append(f"shot {i} ({s['start']:.2f}s, {s['duration']:.2f}s): {c['move']}{hold}")
    if card.get("sound", {}).get("hits"):
        cuts = card["cuts"]
        on_cut = sum(any(abs(h - c) < 0.05 for c in cuts) for h in card["sound"]["hits"])
        out.append(f"{len(card['sound']['hits'])} sound hits, {on_cut} within 50 ms of a cut")
    return out
