"""Watch the rendered film, not single frames.

Every frame can look right while the motion still feels wrong. These checks read the
encoded video:

- cadence: in each tile of the picture, how often the content actually changes. Motion
  that updates on only 24 of 60 frames (the stutter Kundel's agent caught in a piano
  shot) shows a regular pattern of held frames inside moving material.
- stalls: the whole picture holds while the telemetry says something moved, which means
  a frame was captured before the scene finished drawing.
- pops: a single-frame jump in picture change that is not at a cut.
- flicker: global brightness pumping (V38's measure).

Thresholds are relative to each tile's own motion, so slow and fast material are judged
on the same terms. Times are in seconds from the start of the video.
"""
from __future__ import annotations
import subprocess
import numpy as np
from videostar import qc


def tile_diffs(fr: np.ndarray, grid: tuple[int, int]) -> np.ndarray:
    """Mean absolute difference between consecutive frames per tile: (n-1, gy, gx)."""
    n, h, w = fr.shape
    gy, gx = grid
    hh, ww = h // gy * gy, w // gx * gx
    d = np.abs(np.diff(fr[:, :hh, :ww], axis=0))
    return d.reshape(n - 1, gy, hh // gy, gx, ww // gx).mean(axis=(2, 4))


def cadence(fr: np.ndarray, fps: float, grid: tuple[int, int] | None = None, hold_ratio: float = 0.2,
            min_motion: float = 0.004, window: float = 1.0, min_hold_fraction: float = 0.15,
            cut_frames: set[int] | None = None) -> list[dict]:
    """Find moving regions whose picture updates at a lower rate than the video.

    In each tile and window, a frame "moves" when its change exceeds half the tile's typical
    moving change, and is "held" when its change is below hold_ratio x that typical change.
    Only holds with movement on both sides (within two frames) count, so an object that
    stops, or a light that switches once, is not stepping. With h interleaved holds and m
    moving frames, the effective update rate is fps x m / (m + h): motion updated on 24 of
    60 frames reads 24 fps; 24 of 30 frames reads 24 fps (held fraction 0.2).
    """
    if grid is None:
        grid = (max(1, int(round(8 * fr.shape[1] / fr.shape[2]))), 8)
    dif = tile_diffs(fr, grid)
    n = len(dif)
    win = max(4, int(round(window * fps)))
    cut_frames = cut_frames or set()
    out = []
    for s in range(0, n - win // 2, win):
        idx = [i for i in range(s, min(n, s + win)) if (i + 1) not in cut_frames]
        if len(idx) < 4:
            continue
        seg = dif[idx]
        hits = []
        for y in range(seg.shape[1]):
            for x in range(seg.shape[2]):
                v = seg[:, y, x]
                active = v[v > min_motion]
                if len(active) < max(3, len(v) // 4):
                    continue
                typical = float(np.median(active))
                mov = v > max(min_motion, 0.5 * typical)
                hold = v < hold_ratio * typical
                inter = [i for i in range(len(v)) if hold[i] and mov[max(0, i - 2):i].any() and mov[i + 1:i + 3].any()]
                m = int(mov.sum())
                frac = len(inter) / (len(inter) + m) if m else 0.0
                if frac >= min_hold_fraction:
                    hits.append((frac, y, x))
        if hits:
            held = float(np.median([h[0] for h in hits]))
            out.append({"t0": round(idx[0] / fps, 3), "t1": round((idx[-1] + 1) / fps, 3), "tiles": len(hits),
                        "held_fraction": round(held, 3), "effective_fps": round(fps * (1 - held), 1),
                        "where": [[int(h[2]), int(h[1])] for h in sorted(hits, reverse=True)[:6]]})
    return out


def _local_mean(d: np.ndarray, k: int) -> np.ndarray:
    """The mean of each frame over the k x k window around every pixel, the window clipped to
    the frame."""
    n, h, w = d.shape
    c = np.zeros((n, h + 1, w + 1))
    c[:, 1:, 1:] = d.cumsum(1).cumsum(2)
    y0, y1 = np.clip(np.arange(h) - k // 2, 0, h), np.clip(np.arange(h) + k // 2 + 1, 0, h)
    x0, x1 = np.clip(np.arange(w) - k // 2, 0, w), np.clip(np.arange(w) + k // 2 + 1, 0, w)
    s = c[:, y1][:, :, x1] - c[:, y0][:, :, x1] - c[:, y1][:, :, x0] + c[:, y0][:, :, x0]
    return s / ((y1 - y0)[:, None] * (x1 - x0)[None, :])


def held_change(fr: np.ndarray, smooth: int = 31, chunk: int = 64) -> np.ndarray:
    """How much the picture changes from each frame to the next as a picture changes: in
    shapes, not in noise or in a light over the whole frame.

    From each frame-to-frame difference, take away its median (a lift of the whole frame, as eq
    or hue can make on every frame) and its mean over each 31-pixel window (a smooth change across
    the frame, as an animated vignette makes). What is left is measured by how far each pixel's
    change agrees with its neighbours', one and two pixels away: the mean product of horizontally
    and of vertically adjacent changes, each taken whatever its sign, summed for each distance,
    and the square root of the larger sum. Noise that is new on every frame in every pixel, as
    vignette's dither is, agrees with nothing and averages out; a moving edge changes a run of
    pixels together, and fine detail that flips or moves (a checkerboard, stripes, a grating)
    changes its neighbours the opposite way, which is as much a change. A grating that moves a
    pixel a frame with a period of four pixels agrees with neither neighbour, but with the pixels
    two away. Without this, a picture frozen under vignette changed every frame by about one
    level in a pixel, and no frame read as held."""
    out = []
    for i in range(0, max(len(fr) - 1, 0), chunk):
        d = np.diff(fr[i:i + chunk + 1].astype(np.float64), axis=0)
        d -= np.median(d, axis=(1, 2), keepdims=True)
        d -= _local_mean(d, smooth)
        c = np.zeros(len(d))
        for lag in (1, 2):
            c = np.maximum(c, np.abs((d[:, :, lag:] * d[:, :, :-lag]).mean(axis=(1, 2)))
                           + np.abs((d[:, lag:, :] * d[:, :-lag, :]).mean(axis=(1, 2))))
        out.append(np.sqrt(c))
    return np.concatenate(out) if out else np.zeros(0)


def stalls(fr: np.ndarray, fps: float, moving: list[bool] | None = None, eps: float = 1e-3,
           min_frames: int = 2) -> list[dict]:
    """Runs of whole-picture holds (held_change below eps). With telemetry, report only runs
    where something moved."""
    held = held_change(fr) < eps
    out, i = [], 0
    while i < len(held):
        if held[i]:
            j = i
            while j < len(held) and held[j]:
                j += 1
            if j - i >= min_frames and (moving is None or any(moving[k + 1] for k in range(i, j) if k + 1 < len(moving))):
                out.append({"t0": round((i + 1) / fps, 3), "frames": j - i})
            i = j
        else:
            i += 1
    return out


def pops(fr: np.ndarray, fps: float, cut_frames: set[int] | None = None, z: float = 8.0,
         min_jump: float = 0.02) -> list[dict]:
    """Single-frame spikes in picture change that are not at an intended cut."""
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    if len(d) < 5:
        return []
    cut_frames = cut_frames or set()
    out = []
    for i in range(len(d)):
        f = i + 1
        if f in cut_frames or (f - 1) in cut_frames or (f + 1) in cut_frames:
            continue
        lo, hi = max(0, i - 6), min(len(d), i + 7)
        nb = np.concatenate([d[lo:i], d[i + 1:hi]])
        med = float(np.median(nb))
        mad = float(np.median(np.abs(nb - med))) + 1e-4
        if d[i] > max(min_jump, med + z * mad) and d[i] > 3 * med:
            out.append({"t": round(f / fps, 3), "frame": f, "change": round(float(d[i]), 4), "local": round(med, 4)})
    return out


ANALYSIS_WIDTH = 160   # the width watch() decodes at; telemetry move flags use the same scale


def watch(path: str, cut_frames: set[int] | None = None, moving: list[bool] | None = None,
          width: int = ANALYSIS_WIDTH, flashes: set[int] | None = None) -> dict:
    """flashes: frames where telemetry reports a flashing light; jumps there are expected."""
    info = qc.probe(path)
    return {"info": info, **watch_frames(qc.frames(path, width=width), info["fps"], cut_frames, moving, flashes)}


MUX_TAG = "vs-mux "   # cut.mux writes this, then one id, into the comment of the master and of its graded view


def mux_id(path: str) -> str | None:
    """The id of the mux run that wrote a file (cut.mux), or None."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    c = r.stdout.strip()
    return c[len(MUX_TAG):] if c.startswith(MUX_TAG) else None


def frame_times(path: str) -> list[float]:
    """The presentation times of the first video stream's frames, in order."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return sorted(float(x) for x in r.stdout.split() if x.strip(",") not in ("", "N/A"))


def misaligned(times: list[float], fps: float, frames: int, tol: float = 0.25) -> dict | None:
    """How a video's frame times fail to line up with the film's frames, or None. Telemetry
    row k describes frame k at k/fps, so there must be one timestamp for each frame and frame k
    must be shown within tol of a frame of k/fps: a video that starts late, or holds one frame
    and hurries the next, shows something else at those times whatever its count and rate say."""
    if len(times) != frames:
        return {"count": len(times)}
    for k, t in enumerate(times):
        off = (t - k / fps) * fps
        if abs(off) > tol:
            return {"frame": k, "t": round(t, 3), "off": round(off, 3)}
    return None


def flicker(fr: np.ndarray, cut_frames: set[int] | None = None) -> float:
    """Brightness pumping: the spread of the second difference of mean brightness, taken
    inside each shot only. Across a cut the brightness may change at once, and that is a
    cut, not flicker (V38's qc.flicker measures the whole video as one shot)."""
    m = fr.reshape(len(fr), -1).mean(1)
    edges = [0] + sorted(c for c in (cut_frames or set()) if 0 < c < len(m)) + [len(m)]
    d2 = [np.diff(m[a:b], 2) for a, b in zip(edges, edges[1:]) if b - a > 3]
    d2 = np.concatenate(d2) if d2 else np.zeros(0)
    return float(np.std(d2)) if len(d2) else 0.0


def watch_frames(fr: np.ndarray, fps: float, cut_frames: set[int] | None = None, moving: list[bool] | None = None,
                 flashes: set[int] | None = None) -> dict:
    return {"frames": int(len(fr)),
            "cadence": cadence(fr, fps, cut_frames=cut_frames),
            "stalls": stalls(fr, fps, moving),
            "pops": pops(fr, fps, (cut_frames or set()) | (flashes or set())),
            "flicker": round(flicker(fr, cut_frames), 5)}
