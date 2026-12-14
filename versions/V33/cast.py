"""Rig library. Every component inherits its actor transform."""

from shapes import *

sun = mat("ffb62a", 0.34, 0, 4)
aqua = mat("33fff9", 0.21, 0, 3.3)
coal = mat("162135", 0.35, 0.48)
black = mat("0c0c22", 0.16)


def eyes(a, parts, x, y, z, r, side=0.0, wide=1):
    for s in [-1, 1]:
        g = []
        ball(g, (0, 0, 0), (r * wide, r * 1.11, r * 0.72), ivory, n=36)
        ball(
            g,
            (0, -r * 0.04, r * 0.32),
            (r * 0.85 * wide, r * 0.99, r * 0.64),
            black,
            n=36,
        )
        ball(g, (-0.24 * r, 0.4 * r, 0.926 * r), r * 0.183, white, n=16)
        ball(g, (0.35 * r, -0.25 * r, 0.87 * r), r * 0.089, white, n=12)

        def act(t, s=s):
            closed = max([pulse(t, k, 0.073) for k in a.get("blink", [])] + [0])
            return (
                move(x * s, y, z)
                @ turn(side * s)
                @ scale(1, max(0.06, 1 - 0.986 * closed), 1)
            )

        parts.append((g, act))


def smile(g, y, z, r):
    tubes(
        g,
        [
            (r * u, y + 0.32 * r * u * u, z - 0.21 * r * u * u)
            for u in np.linspace(-1, 1, 12)
        ],
        0.013,
        ink,
    )


def aquatic(a, g, parts, c):
    big = a["shape"] == "whale"
    fin = mat("2f5c9c" if big else "bd3921", 0.48)
    ball(g, (0, 0, -0.17), (0.73, 0.613, 1.012), c, n=52)
    ball(
        g,
        (0, -0.23, 0.24),
        (0.634, 0.401, 0.588),
        mat("c9f3ee" if big else "ffce6c"),
        n=46,
    )
    eyes(a, parts, 0.414, 0.034, 0.584, 0.121 if big else 0.184, 0.35)
    smile(g, -0.183, 0.836, 0.25 if big else 0.145)
    for s in [-1, 1]:
        for i in range(5):
            ball(
                g,
                (
                    s * (0.721 - i * 0.023),
                    0.13 + 0.11 * sin(i * 0.7),
                    -0.03 - i * 0.173,
                ),
                0.045 if big else 0.058,
                ivory if big else aqua,
                n=14,
            )
        wing = []
        ball(wing, (s * 0.26, 0, 0), (0.441, 0.086, 0.198), fin, s * -0.21)
        parts.append(
            (
                wing,
                lambda t, s=s: (
                    move(s * 0.586, -0.196, 0.035)
                    @ turn(s * 0.48 * sin((3.65 if big else 9.22) * t), 2)
                ),
            )
        )
    tail = []
    ball(tail, (0, 0.06, -0.22), (0.291, 0.229, 0.574), c)
    for s in [-1, 1]:
        ball(tail, (0.271 * s, 0.14, -0.647), (0.418, 0.095, 0.211), fin, s * 0.24)
    parts.append(
        (tail, lambda t: move(0, 0.041, -0.881) @ turn(0.45 * sin(t * 4.6), 0))
    )
    if big:
        for k in range(5):
            x = (k - 2) * 0.113
            tubes(
                g,
                [
                    (x, -0.32 - 0.219 * u, 0.813 - 0.162 * u * u - 0.68 * x * x)
                    for u in np.linspace(0, 1, 7)
                ],
                0.007,
                mat("79bbcd"),
            )
    else:
        stalk = []
        path = [
            (0, 0.43 + 0.687 * sin(v), 0.123 + 0.69 * (1 - cos(v)) * 0.71)
            for v in np.linspace(0, 2.46, 14)
        ]
        tubes(stalk, path, 0.033, fin)
        ball(stalk, path[-1], 0.16, sun)
        parts.append((stalk, lambda t: turn(0.146 * sin(3.2 * t), 2)))
        for j in range(4):
            ball(g, (0, 0.543, -0.15 - 0.16 * j), (0.079, 0.19 - 0.023 * j, 0.126), fin)


def servo(a, parts, c):
    target, start, catch, release, end = a["grasp"]
    shoulder = np.array([0.452, 0.899, 0.0])

    def wrist(t):
        local = np.linalg.inv(pose(a, t)) @ pose(a["_prop"], t)
        grip = local[:3, 3] + [0.145, -0.076, 0.058]
        u = ease(t, start, catch) * (1 - ease(t, release, end))
        return (1 - u) * np.array([0.58, 0.5, 0.12]) + u * grip

    palm = []
    ball(palm, (0, 0, 0), (0.097, 0.11, 0.094), coal)
    for y in [-1, 1]:
        bar(palm, (0, 0.038 * y, 0), (-0.076, 0.101 * y, 0), 0.033, gold)
        ball(palm, (-0.076, 0.101 * y, 0), 0.046, c)
    parts.append((palm, lambda t: move(*wrist(t))))
    for j in range(2):

        def segment(t, j=j):
            w = wrist(t)
            elbow = np.array(
                [max(0.54, (w[0] + 0.452) * 0.5), min(0.66, w[1] - 0.19), 0.42]
            )
            a, b = (shoulder, elbow) if j == 0 else (elbow, w)
            return rod(a, b, 0.05)[1] @ scale(1, np.linalg.norm(b - a), 1)

        parts.append(([(cylinder(0.057, 1, 0.01, 18), I, gold)], segment))
    joint = []
    ball(joint, (0, 0, 0), 0.097, coal)
    parts.append(
        (joint, lambda t: move(*(segment(t, 0) @ np.array([0, 0.5, 0, 1]))[:3]))
    )


def machine(a, g, parts, c):
    disk(g, (0, 0.716, 0), 0.418, 0.74, c)
    for h in [0.383, 1.05]:
        hoop(g, (0, h, 0), 0.409, 0.043, coal)
    for s in [-1, 1]:
        ball(g, (s * 0.241, 0.137, 0.046), (0.186, 0.166, 0.246), coal)
        disk(g, (s * 0.241, 0.315, 0), 0.116, 0.213, gold)
        if s == 1 and "grasp" in a:
            ball(g, (0.452, 0.899, 0), 0.138, coal)
            servo(a, parts, c)
            continue
        hand = []
        ball(hand, (0, 0, 0), 0.139, coal)
        bar(hand, (0, 0, 0), (0, -0.37, 0), 0.081, gold)
        ball(hand, (0, -0.411, 0), (0.142, 0.153, 0.136), c)
        parts.append(
            (
                hand,
                lambda t, s=s: (
                    move(s * 0.452, 0.899, 0)
                    @ turn(s * 0.29, 2)
                    @ turn(
                        -0.22
                        - (1.68 if s == 1 else 0.42)
                        * pulse(t, a.get("reach", 5.38), 1.1),
                        0,
                    )
                ),
            )
        )
    hoop(g, (0, 0.84, 0.405), 0.156, 0.028, gold, pi / 2)
    ball(g, (0, 0.84, 0.404), (0.143, 0.143, 0.032), black)
    for i in range(7):
        ball(g, ((i - 3) * 0.07, 0.583, 0.42 - 0.006 * (i - 3) ** 2), 0.02, coal, n=12)
    disk(g, (0, 1.14, 0), 0.25, 0.23, coal)
    h = []
    disk(h, (0, 0, 0), 0.572, 0.526, c)
    ball(h, (0, 0.204, 0), (0.571, 0.23, 0.571), c, n=44)
    ball(h, (0, 0.007, 0.371), (0.531, 0.301, 0.279), coal, n=44)
    for s in [-1, 1]:
        ball(h, (0.561 * s, 0, 0), (0.107, 0.197, 0.199), gold)
        ball(h, (0.621 * s, 0, 0), (0.086, 0.121, 0.125), leather)
    hoop(h, (0, -0.223, 0), 0.558, 0.024, gold)
    bar(h, (0, 0.36, 0), (0.1, 0.634, 0), 0.023, gold)
    ball(h, (0.1, 0.634, 0), 0.076, mat("eb3b34"))

    def head(t):
        return (
            move(0, 1.453, 0)
            @ turn(
                0.485 * ease(t, a.get("sleep", 99), a.get("sleep", 99) + 0.73)
                + 0.06 * sin(t * 3),
                0,
            )
            @ turn(0.13 * sin(t * 2) * (0.13 + 0.87 * (1 - ease(t, 4, 5))), 2)
        )

    parts.append((h, head))
    for s in [-1, 1]:
        e = []
        ball(e, (0, 0, 0), (0.063, 0.12, 0.04), aqua)
        parts.append(
            (
                e,
                lambda t, s=s: (
                    head(t)
                    @ move(
                        0.173 * s,
                        0.046,
                        0.638
                        - 0.1 * ease(t, a.get("sleep", 99), a.get("sleep", 99) + 0.18),
                    )
                    @ scale(
                        1,
                        max(
                            0.00001,
                            1
                            - max(
                                [pulse(t, b, 0.069) for b in a.get("blink", [])] + [0]
                            )
                            - ease(t, a.get("sleep", 99) - 0.41, a.get("sleep", 99)),
                        ),
                        1,
                    )
                ),
            )
        )


def rocket(a, g, parts, c):
    g.append(
        (
            profile(
                [
                    (0.29, 0),
                    (0.342, 0.2),
                    (0.478, 0.52),
                    (0.493, 0.993),
                    (0.411, 1.32),
                    (0.272, 1.611),
                    (0.11, 1.794),
                    (0.005, 1.85),
                ]
            ),
            I,
            mat("fff1c6", 0.28, 0.18),
        )
    )
    g.append(
        (profile([(0.422, 1.32), (0.344, 1.52), (0.187, 1.735), (0.005, 1.888)]), I, c)
    )
    for y, r in [(1.32, 0.425), (0.18, 0.35), (0.22, 0.363)]:
        hoop(g, (0, y, 0), r, 0.026, gold)
    ball(g, (0, 1, 0.437), (0.329, 0.329, 0.141), coal, n=40)
    hoop(g, (0, 1, 0.503), 0.31, 0.033, gold, pi / 2)
    ball(g, (0, 0.98, 0.547), (0.224, 0.221, 0.136), mat("49c6b7"))
    for s in [-1, 1]:
        ball(g, (s * 0.134, 1.155, 0.551), (0.061, 0.099, 0.053), mat("46b9b2"))
        ball(g, (s * 0.51, 0.134, 0), (0.106, 0.524, 0.17), c, 0.36 * -s)
    eyes(a, parts, 0.093, 1.023, 0.668, 0.054)
    smile(g, 0.918, 0.681, 0.064)
    hoop(g, (0, 0.531, 0.467), 0.159, 0.024, coal, pi / 2)
    disk(g, (0, -0.04, 0), 0.26, 0.15, coal)
    for j, col in enumerate([sun, white]):
        jet = []
        ball(
            jet,
            (0, -0.69 + j * 0.22, 0),
            (0.203 - 0.062 * j, 0.72 - 0.21 * j, 0.195 - 0.05 * j),
            col,
        )

        def flame(t, j=j):
            v = max(
                0.001,
                ease(t, a.get("ignition", 99), a.get("ignition", 99) + 0.5)
                * (1 - ease(t, a.get("shutdown", 99), a.get("shutdown", 99) + 0.31)),
            )
            return move(0, -0.12, 0.07 * j) @ scale(
                v, v * (1 + 0.227 * sin(28 * t + j)), v
            )

        parts.append((jet, flame))


def pond(a, g, parts, c):
    if a["shape"] == "frog":
        cream = mat("e6ed99")
        ball(g, (0, 0.464, 0), (0.589, 0.489, 0.556), c)
        ball(g, (0, 0.479, 0.223), (0.499, 0.421, 0.414), cream)
        ball(g, (0, 0.876, 0), (0.766, 0.492, 0.627), c, n=52)
        ball(g, (0, 0.671, 0.156), (0.658, 0.275, 0.499), cream)
        for s in [-1, 1]:
            ball(g, (0.38 * s, 1.188, 0.123), 0.329, c)
            ball(g, (0.473 * s, 0.79, 0.449), (0.118, 0.064, 0.053), mat("ff967e"))
            ball(g, (0.589 * s, 0.264, -0.098), (0.281, 0.321, 0.226), c)
            ball(g, (0.352 * s, 0.143, 0.483), (0.16, 0.096, 0.18), c)
            for j in range(3):
                ball(
                    g,
                    (0.354 * s + 0.087 * (j - 1), 0.084, 0.621),
                    (0.054, 0.042, 0.093),
                    c,
                )
            ball(g, (0.105 * s, 0.991, 0.606), 0.025, mat("305736"))
        eyes(a, parts, 0.38, 1.2, 0.297, 0.238)
        smile(g, 0.65, 0.658, 0.423)
    elif a["shape"] == "beetle":
        ball(g, (0, 0.09, -0.127), (0.365, 0.354, 0.431), c, n=44)
        for s in [-1, 1]:
            for k in range(3):
                ball(
                    g,
                    (s * 0.243, 0.32 - 0.045 * abs(1 - k), -0.123 + (k - 1) * 0.226),
                    0.073,
                    ink,
                    n=16,
                )
                leg = []
                ball(leg, (0, 0, 0), (0.102, 0.099, 0.117), ink)
                parts.append(
                    (
                        leg,
                        lambda t, k=k, s=s: move(
                            s * 0.219,
                            -0.201 + 0.049 * max(0, s * sin(t * 18 + k)),
                            (k - 1) * 0.21,
                        ),
                    )
                )
            bar(g, (s * 0.08, 0.248, 0.22), (0.204 * s, 0.473, 0.25), 0.016, ink)
            ball(g, (0.204 * s, 0.473, 0.25), 0.048, ink)
        ball(g, (0, 0.087, 0.201), (0.309, 0.273, 0.238), coal)
        eyes(a, parts, 0.128, 0.131, 0.392, 0.102)
    elif a["shape"] == "cottage":
        disk(g, (0, 0.394, 0), 0.42, 0.774, ivory)
        ball(g, (0, 0.79, 0), (0.691, 0.382, 0.693), c, n=40)
        ball(g, (0, 0.21, 0.4), (0.183, 0.34, 0.075), leather)
        ball(g, (0, 0.356, 0.483), 0.071, sun)
        for k in range(14):
            b = k * 2.4
            ball(g, (0.51 * cos(b), 1.027, 0.51 * sin(b)), 0.084, ivory)
    else:
        plank = []
        ball(plank, (0.5, 0, 0), (0.511, 0.081, 0.202), c, n=46)
        parts.append(
            (
                plank,
                lambda t: scale(
                    track(a["length"], t)[0], 1, min(1, track(a["length"], t)[0] * 2)
                ),
            )
        )


def build(a):
    kind = a["shape"]
    g = []
    parts = []
    c = mat(a.get("color", "cb3839"), 0.38, 0.07)
    if kind in ["whale", "angler"]:
        aquatic(a, g, parts, c)
    elif kind == "robot":
        machine(a, g, parts, c)
    elif kind == "rocket":
        rocket(a, g, parts, c)
    elif kind == "cell":
        ball(g, (0, 0, 0), (0.137, 0.137, 0.089), aqua)
        hoop(g, (0, 0, 0.052), 0.108, 0.017, gold, pi / 2)
    elif kind in ["beetle", "frog", "cottage", "span"]:
        pond(a, g, parts, c)
    elif kind == "assembly":
        for item in a["components"]:
            col = mat(
                item["color"],
                item.get("rough", 0.4),
                item.get("metal", 0),
                item.get("light", 0),
            )
            shape = {"orb": globe, "lathe": profile, "ring": ring, "disc": cylinder}[
                item["type"]
            ](*item["dimensions"])
            g.append(
                (
                    shape,
                    move(*item.get("offset", [0, 0, 0]))
                    @ scale(*item.get("size", [1, 1, 1])),
                    col,
                )
            )
    else:
        raise ValueError(kind)
    if g:
        parts.append((g, lambda t: I))
    return [(geo, lambda t, fn=fn: pose(a, t) @ fn(t)) for geo, fn in parts]
