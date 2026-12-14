"""Parametric surfaces, Y up, dimensions in scene units."""

import numpy as np
from math import pi, sin, cos
from functools import lru_cache

I = np.eye(4)


def move(x=0, y=0, z=0):
    m = I.copy()
    m[:3, 3] = [x, y, z]
    return m


def scale(x=1, y=1, z=1):
    return np.diag([x, y, z, 1.0])


def turn(a, axis=1):
    c, s = cos(a), sin(a)
    m = I.copy()
    i, j = (axis + 1) % 3, (axis + 2) % 3
    m[i, i] = m[j, j] = c
    m[i, j] = -s
    m[j, i] = s
    return m


def look(eye, tgt):
    v = np.array(eye) - tgt
    v /= np.linalg.norm(v)
    x = np.cross([0, 1, 0], v)
    x /= np.linalg.norm(x)
    m = I.copy()
    m[:3, :3] = [x, np.cross(v, x), v]
    return m @ move(*(-np.array(eye)))


def project(fov):
    f = 1 / np.tan(fov * pi / 360)
    return np.array(
        [[f * 16 / 9, 0, 0, 0], [0, f, 0, 0], [0, 0, -1.004, -0.2004], [0, 0, -1.0, 0]]
    )


def mesh(pos, norm=None):
    h, w, _ = pos.shape
    if norm is None:
        v, u = np.gradient(pos, axis=(0, 1))
        norm = np.cross(v, u)
        norm /= np.maximum(1e-9, np.linalg.norm(norm, axis=2, keepdims=True))
    idx = np.arange(h * w, dtype="i").reshape(h, w)[:-1, :-1, None]
    indices = (idx + np.array([0, w, 1, 1, w, w + 1], dtype="i")).flatten()
    return np.column_stack((pos.reshape(-1, 3), norm.reshape(-1, 3))), indices


def profile(points, n=96):
    a = np.linspace(0, 2 * pi, n + 1)[None, :]
    r, y = np.array(points).T[:, :, None]
    return mesh(np.stack(np.broadcast_arrays(r * np.sin(a), y, r * np.cos(a)), axis=-1))


@lru_cache(None)
def cylinder(r, h, b=0.015, n=96):
    b = min(r * 0.45, h * 0.45, b)
    pts = [(0.000001, -h / 2), (r - b, -h / 2)]
    for k in range(1, 6):
        a = pi / 2 * k / 5
        pts.append((r - b + b * sin(a), -h / 2 + b * (1 - cos(a))))
    return profile(pts + [(x, -y) for x, y in pts[::-1]], n)


@lru_cache(None)
def ring(r, b, n=112):
    return profile(
        [(r + b * cos(a), b * sin(a)) for a in np.linspace(0, 2 * pi, 14)], n
    )


@lru_cache(None)
def globe(r, n=56):
    a = np.linspace(0, 2 * pi, n + 1)[None, :]
    b = np.linspace(-pi / 2, pi / 2, n // 2 + 1)[:, None]
    v = np.stack(
        np.broadcast_arrays(np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)),
        axis=-1,
    )
    return mesh(v * r, v)


def rod(start, end, r):
    a, b = np.array(start), np.array(end)
    v = b - a
    l = np.linalg.norm(v)
    y = v / l
    x = np.cross(y, [0, 0, 1] if abs(y[2]) < 0.95 else [1, 0, 0])
    x /= np.linalg.norm(x)
    m = move(*((a + b) / 2))
    m[:3, :3] = np.stack((x, y, np.cross(x, y)), 1)
    return cylinder(r, round(l, 6), r * 0.2, 16), m


def paint(code, metal=0.0, rough=0.35, light=0):
    return [
        *((int(code[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]),
        metal,
        rough,
        light,
    ]


def bake(items):
    verts = []
    idx = []
    off = 0
    for (v, i), m, col in items:
        a = m[:3, :3]
        verts.append(
            np.column_stack(
                (
                    v[:, :3] @ a.T + m[:3, 3],
                    v[:, 3:] @ np.linalg.inv(a),
                    np.broadcast_to(col, (len(v), 6)),
                )
            )
        )
        idx.append(i + off)
        off += len(v)
    return np.concatenate(verts).astype("f"), np.concatenate(idx)
