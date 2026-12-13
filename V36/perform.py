"""Right arm with a two-link solve. The hand rolls from pointing to supporting."""

from engine import *


def reach(t):
    return ease(t, 2.38, 3.84) - ease(t, 4.59, 5.54)


def offer(t):
    return ease(t, 10.23, 12.92)


def wrist(t):
    a = reach(t)
    b = offer(t)
    return np.array(
        [
            1.18 - 0.77 * a - 0.49 * b,
            -2.71 + 1.39 * a + 1.73 * b - 0.091 * hit(t, 12.94, 0.147),
            0.32 + 1.19 * a + 0.916 * b,
        ]
    )


def solve(t):
    root = np.array([0.957, -1.68 + 0.036 * sin(t * 4.5), 0.012])
    end = wrist(t)
    axis = end - root
    d = np.linalg.norm(axis)
    axis /= d
    pole = np.array([0.69, -1.0, 0.11])
    pole -= axis * (axis @ pole)
    elbow = (root + end) * 0.5 + pole / np.linalg.norm(pole) * np.sqrt(
        1.12**2 - (d / 2) ** 2
    )
    return root, elbow, end


def align(a, b):
    y = (b - a) / np.linalg.norm(b - a)
    x = np.cross([0, 0, 1], y)
    x /= np.linalg.norm(x)
    m = move(*a)
    m[:3, :3] = np.stack([x, y, np.cross(x, y)], 1)
    return m


def hand(t):
    return (
        move(*wrist(t))
        @ turn(-0.24 + 0.43 * offer(t), 1)
        @ turn(0.11 * reach(t) - 0.15 * offer(t), 2)
    )


def sleeves(parts, rev=False):
    jacket = paint("ed483f")
    skin = paint("ffd0ac")
    trim = paint("201932")
    for j in range(2):
        g = []
        ball(
            g,
            (0, 0.56, 0),
            (0.285, 0.714, 0.285) if not j else (0.208, 0.638, 0.208),
            jacket if not j else trim,
        )
        for k in range(3):
            g.append(
                (
                    ring(0.198 if j else 0.282, 0.026, 24),
                    move(0, 0.49 + k * 0.077, 0),
                    paint("ffe38e") if k == 0 else jacket,
                )
            )
        parts.append((g, lambda t, j=j: align(*solve(t)[j : j + 2])))
    g = []
    ball(g, (-0.161, 0.012, 0), (0.258, 0.112, 0.174), skin)
    ball(g, (-0.078, 0.015, 0.137), (0.143, 0.081, 0.09), skin)
    parts.append((g, hand))
    if rev:
        for z in [-0.18, -0.13]:
            bandg = [
                (
                    ring(0.146, 0.014, 28),
                    move(0.087, 0, 0) @ turn(pi / 2, 2),
                    paint("ffd646", light=-1),
                )
            ]
            parts.append((bandg, lambda t, z=z: hand(t) @ move(z + 0.18, 0, 0)))
    for j in range(5):
        for k in range(3):
            g = []
            length = [0.128, 0.136, 0.126, 0.101, 0.095][j]
            ball(g, (-length * 0.5, 0, 0), (length * 0.65, 0.049, 0.046), skin, 14)

            def joint(t, j=j, k=k, length=length):
                a = reach(t)
                b = offer(t)
                m = hand(t) @ move(-0.313, 0.015, (j - 1.5) * 0.081)
                bend = (
                    (1 - b) * (0.59 - 0.51 * a * (j == 3))
                    + 0.098 * b
                    + 0.096 * hit(t, 13.22, 0.53)
                )
                if j == 4:
                    m = hand(t) @ move(-0.086, 0.021, 0.156) @ turn(0.82)
                    bend = 0.23
                for q in range(k + 1):
                    m = m @ turn(bend * (0.37 if not q else 1), 2)
                    if rev and j == 3:
                        m = m @ turn(
                            0.112 * hit(t, 4.03, 0.23)
                            + 0.031 * sin(36 * t) * hit(t, 4.34, 0.4),
                            2,
                        )
                    if q != k:
                        m = m @ move(-length, 0, 0)
                return m

            parts.append((g, joint))
    key = []
    for h, r, c in [
        (-1.98, 0.57, trim),
        (-1.851, 0.46, paint("bc263a")),
        (-1.767, 0.39, paint("ff4551", light=0.7)),
    ]:
        key.append((cylinder(r, 0.114, 0.028, 38), move(-0.25, h, 1.712), c))
    if rev:
        col = paint("fff7b2", light=-1)
        a = np.linspace(0.22, 5.47, 19)
        for i in range(18):
            pos = lambda k: (
                -0.25 + 0.174 * cos(a[k]),
                -1.692,
                1.71 + 0.174 * sin(a[k]),
            )
            line(key, pos(i), pos(i + 1), 0.024, col)
        line(key, pos(18), (-0.114, -1.692, 1.459), 0.026, col)
        line(key, pos(18), (-0.25, -1.692, 1.569), 0.026, col)
    for j in ([] if rev else [0, 1]):
        x = -0.335 + j * 0.159
        line(
            key,
            (x, -1.698, 1.58),
            (x - 0.083, -1.698, 1.81),
            0.033,
            paint("fff7b2", light=-1),
        )
    parts.append(
        (
            key,
            lambda t: (
                I if (2.39 if rev else 2.52) <= t < (10.53 if rev else 10.44) else None
            ),
        )
    )


def facet(g, a, b, c, col):
    v = np.array([a, b, c], float)
    n = np.cross(v[1] - v[0], v[2] - v[0])
    n /= np.linalg.norm(n)
    g.append(
        (
            (np.column_stack((v, np.tile(n, (3, 1)))), np.arange(3)),
            I,
            paint(col, light=-1),
        )
    )


def flight(t):
    u = ease(t, 10.49, 13.05)
    start = np.array(
        [-3.2 + 2.7 * ease(t, 10.49, 12.27), 0.97 + 0.18 * sin(10 * t), 0.26]
    )
    land = (hand(t) @ [-0.29, 0.19, 0, 1])[:3]
    return (
        move(*((1 - u) * start + u * land))
        @ turn(0.19 + 0.27 * (1 - u))
        @ turn(0.14 * sin(5 * t) * (1 - u), 2)
        @ solid(0.69)
    )


def crane(parts, rev=False):
    def fly(t):
        if rev and t >= 14.94:
            u = t - 14.94
            return (
                move(-2.88 + 1.4 * u, 1.49 + 0.33 * u + 0.101 * sin(u * 6), 0.47)
                @ turn(0.34)
                @ turn(0.13, 2)
                @ solid(0.772)
            )
        return flight(t)

    for s in [-1, 1]:
        g = []
        facet(
            g, (-0.44, 0.045, 0), (0.56, 0.012, 0), (0.04, -0.09, 0.102 * s), "fff7d7"
        )
        facet(g, (0.11, 0.02, 0.109 * s), (0.27, 0.492, 0), (0.34, 0.073, 0), "f5cb81")
        facet(g, (0.27, 0.492, 0), (0.38, 0.418, 0.02 * s), (0.34, 0.062, 0), "fffdf8")
        facet(g, (0.27, 0.492, 0), (0.38, 0.418, 0.02 * s), (0.536, 0.337, 0), "ffe4b2")
        facet(g, (-0.22, -0.04, 0.07 * s), (-0.783, 0.33, 0), (0.01, 0.07, 0), "fafafa")
        parts.append((g, fly))
        w = []
        facet(w, (-0.39, 0, 0), (0.24, 0, 0), (-0.267, 0.214, 0.78 * s), "fffaf0")
        facet(
            w,
            (-0.39, 0, 0),
            (-0.48, 0.101, 0.631 * s),
            (-0.267, 0.214, 0.78 * s),
            "ffd778",
        )
        parts.append(
            (
                w,
                lambda t, s=s: fly(t)
                @ turn(
                    -s
                    * (
                        0.58
                        * sin(t * 11)
                        * (1 - ease(t, 12.33, 13.37) + int(rev and t >= 14.94))
                        + 0.23
                    ),
                    0,
                ),
            )
        )
