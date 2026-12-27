"""The painters: named functions that draw one layer. A layer in the comic file names its painter
("art") and gives it arguments; the same arguments always give the same picture, so a layer that
does not change is drawn once."""
from __future__ import annotations
import json
import os
from collections import OrderedDict
import cv2
import numpy as np

PAINTERS: dict = {}
_cache: OrderedDict = OrderedDict()
KEEP = 48


def painter(fn):
    PAINTERS[fn.__name__] = fn
    return fn


def image(path: str = "", **_) -> np.ndarray:
    """A layer from a picture file with transparency (a panel cut into layers by hand or by a model)."""
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f"{path}: not a picture")
    if a.dtype == np.uint16:
        a = (a // 257).astype(np.uint8)
    if a.ndim == 2 or a.shape[2] == 3:
        a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGRA if a.ndim == 2 else cv2.COLOR_BGR2BGRA)
    a[..., :3] = (a[..., :3].astype(np.uint16) * a[..., 3:] // 255).astype(np.uint8)
    return a


PAINTERS["image"] = image


def paint(name: str, args: dict) -> np.ndarray:
    """The layer's picture, premultiplied BGRA. Numbers are rounded so that near-equal frames share one drawing."""
    if name not in PAINTERS:
        raise ValueError(f"no painter called {name!r}; there are: {', '.join(sorted(PAINTERS))}")
    key = name + json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in args.items()}, sort_keys=True, default=str)
    if name == "image" and os.path.exists(args.get("path", "")):       # the file may have been painted over
        f = os.stat(args["path"])
        key += str((f.st_mtime_ns, f.st_ctime_ns, f.st_size, f.st_ino))
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    out = PAINTERS[name](**args)
    _cache[key] = out
    if len(_cache) > KEEP:
        _cache.popitem(last=False)
    return out


def noise(h: int, w: int, seed: int = 0, octaves: int = 5, stretch: tuple = (1.0, 1.0)) -> np.ndarray:
    """Cloudy noise from 0 to 1. stretch (x, y) pulls the grain out along an axis."""
    g, out, amp, total = np.random.default_rng(seed), np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        n = 2 ** (o + 2)
        small = g.random((max(2, int(n / stretch[1])), max(2, int(n / stretch[0]))), np.float32)
        out += amp * cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
        total += amp
        amp *= 0.5
    return np.clip(out / total, 0, 1)


def premultiply(bgr: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """BGR floats (0..255) and alpha (0..1) as premultiplied BGRA bytes."""
    a = np.clip(alpha, 0, 1)[..., None]
    return np.dstack([np.clip(bgr, 0, 255) * a, a * 255]).astype(np.uint8)
