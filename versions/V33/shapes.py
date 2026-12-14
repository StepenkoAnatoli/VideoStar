from geometry import *


def mat(c, rough=0.79, metal=0, e=0):
    return paint(c, metal, rough, e)


ink = mat("21152a", 0.3)
ivory = mat("fff1ce")
gold = mat("ffb343", 0.25, 0.76)
leather = mat("532437", 0.49)
white = mat("fffbed", 0.21, 0, 0.74)


def ball(g, p, size, c, rot=0, n=28):
    if np.isscalar(size):
        size = (size,) * 3
    g.append((globe(1, n), move(*p) @ turn(rot, 2) @ scale(*size), c))


def hoop(g, p, r, t, c, axis=0):
    g.append((ring(r, t, 48), move(*p) @ turn(axis, 0), c))


def bar(g, a, b, r, c):
    g.append((*rod(a, b, r), c))


def disk(g, p, r, h, c):
    g.append((cylinder(r, h, 0.02, 40), move(*p), c))


def ease(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def pulse(t, a, d):
    return np.exp(-(((t - a) / d) ** 2))


def tubes(g, pts, r, c):
    for a, b in zip(pts, pts[1:]):
        bar(g, a, b, r, c)
    for a in pts[1:-1]:
        ball(g, a, r, c, n=10)


def track(keys, t):
    if t <= keys[0][0]:
        return np.array(keys[0][1:], float)
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = ease(t, a[0], b[0])
            return np.array(a[1:]) * (1 - u) + np.array(b[1:]) * u
    return np.array(keys[-1][1:], float)


def pose(a, t):
    if "attach" in a and t >= a["attach"][0]:
        return (
            pose(a["_parent"], t)
            @ move(*a["attach"][2:])
            @ scale(*([a.get("size", 1)] * 3))
        )
    x, y, z, yaw, roll = track(a["path"], t)
    size = a.get("size", 1)
    return (
        move(x, y, z)
        @ turn(np.deg2rad(yaw))
        @ turn(np.deg2rad(roll), 2)
        @ scale(size, size, size)
    )


def box(g, xyz, whd, c):
    x, y, z = whd
    u = np.linspace(-1, 1, 2)
    for i in range(3):
        for s in [-1, 1]:
            v = np.stack(
                np.broadcast_arrays(s * np.ones((2, 2)), u[:, None], u[None, :]), -1
            )
            if s < 0:
                v = v[::-1]
            n = np.zeros_like(v)
            n[:, :, 0] = s
            g.append(
                (
                    mesh(np.roll(v, i, 2), np.roll(n, i, 2)),
                    move(*xyz) @ scale(x / 2, y / 2, z / 2),
                    c,
                )
            )
