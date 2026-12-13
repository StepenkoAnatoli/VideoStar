from engine import *


def anime(parts, p):
    from film import speech

    black = paint("170d2a", light=-1)
    hair = paint("e72746")
    shadow = paint("6a133a")
    pink = paint("ff6f68", light=-1)
    skin = paint("ffcfb3")
    white = paint("fff8ec", light=-1)
    cyan = paint("24ffff", light=1.3)
    gold = paint("ffdc24", light=-1)

    def base(t):
        bow = (
            0.42 * ease(t, 1.83, 2.78)
            - 0.39 * ease(t, 10.33, 11.37)
            + 0.28 * ease(t, 12.35, 13.36)
        )
        yaw = (
            0.31
            - 0.53 * ease(t, 0.11, 0.63)
            + 0.52 * ease(t, 3.63, 5.47)
            - 0.68 * ease(t, 10.12, 10.83)
            + 0.75 * ease(t, 11.63, 13.33)
        )
        return (
            move(
                0.083 * sin(t * 1.82),
                0.036 * sin(t * 3.3) - 0.092 * hit(t, 5.21, 0.23),
                0,
            )
            @ turn(yaw)
            @ turn(bow - 0.19 * hit(t, 5.12, 0.31), 0)
            @ turn(0.16 * hit(t, 6.14, 0.7) - 0.19 * hit(t, 14.29, 1.03), 2)
        )

    face = []
    face.append(
        (
            profile(
                [
                    (0.009, -0.943),
                    (0.157, -0.882),
                    (0.367, -0.771),
                    (0.58, -0.554),
                    (0.71, -0.29),
                    (0.771, 0.07),
                    (0.766, 0.46),
                    (0.64, 0.788),
                    (0.39, 1.01),
                    (0.01, 1.131),
                ],
                60,
            ),
            move(0, 0, -0.11) @ scale(1, 1, 0.91),
            skin,
        )
    )
    ball(face, (0, -0.321, 0.55), (0.022, 0.034, 0.041), skin)
    line(face, (-0.015, -0.373, 0.592), (0.014, -0.358, 0.593), 0.006, paint("ad5859"))
    ball(face, (0, 0.306, -0.342), (0.9, 1.019, 0.774), shadow, 48)
    ball(face, (0, 0.651, -0.157), (0.833, 0.732, 0.705), hair, 48)
    body = []
    ball(body, (0, -1.148, -0.18), (0.318, 0.62, 0.308), skin)
    ball(body, (0, -1.87, -0.18), (1.25, 0.656, 0.624), paint("1c193c"), 44)
    for j in range(4):
        body.append(
            (
                ring(0.354 + j * 0.057, 0.116, 42),
                move(0, -1.06 - j * 0.094, -0.19) @ turn(-0.28, 0),
                paint("a31139" if j % 2 else "cf193b"),
            )
        )
    for s in [-1, 1]:
        ball(body, (0.984 * s, -1.88, -0.182), (0.481, 0.601, 0.57), paint("ffb920"))
        for j in range(2):
            line(
                body,
                (0.996 * s, -1.37 - j * 0.092, 0.11),
                (1.22 * s, -1.55 - j * 0.092, 0.236),
                0.048,
                black,
            )
        line(
            body,
            (0.67 * s, -1.142, 0.04),
            (0.342 * s, -1.927, 0.429),
            0.24,
            paint("ffb720"),
        )
        line(body, (0.706 * s, -1.142, 0.23), (0.342 * s, -1.927, 0.65), 0.033, black)
        ball(face, (0.718 * s, -0.281, -0.01), (0.138, 0.218, 0.105), skin)
        ball(face, (s * 0.751, -0.35, 0.102), 0.061, cyan)
        for j in range(3):
            x = 0.382 + s * 0 + j * 0.056
            line(
                face,
                (x * s, -0.328, 0.449 - 0.037 * j),
                ((x + 0.026) * s, -0.284, 0.449 - 0.037 * j),
                0.008,
                paint("d9636e", light=-1),
            )
        lash = []
        for j in range(3):
            curve(
                lash,
                [
                    (s * 0.099, 0.021, 0.637),
                    (s * 0.269, 0.125, 0.603),
                    (s * 0.42, 0.12, 0.525),
                    (s * 0.513, 0.077, 0.43),
                    (s * (0.596 + j * 0.017), 0.146 + j * 0.022, 0.394),
                ],
                np.array([0.005, 0.016, 0.03, 0.034, 0.001]),
                black,
            )
        curve(
            lash,
            [
                (s * 0.238, -0.165, 0.62),
                (s * 0.372, -0.146, 0.545),
                (s * 0.492, -0.052, 0.467),
            ],
            [0.004, 0.012, 0.006],
            black,
        )
        eye = []
        whitepart = []
        ball(whitepart, (0, 0, 0), (0.217, 0.136, 0.04), white, 38)
        for z, rx, ry, c in [
            (0.026, 0.116, 0.126, black),
            (0.037, 0.095, 0.113, paint("106296", light=-1)),
            (0.049, 0.078, 0.095, paint("25dfed", light=-1)),
            (0.052, 0.055, 0.082, black),
        ]:
            ball(eye, (0, 0.013, z), (rx, ry, 0.018), c, 30)
        ball(eye, (-0.046, 0.071, 0.081), 0.032, white)
        ball(eye, (0.061, -0.048, 0.069), 0.014, white)

        def blink(t):
            return max(
                hit(t, k, 0.069) for k in [1.07, 2.18, 5.23, 7.31, 10.54, 13.2, 14.82]
            )

        parts.append(
            (
                whitepart,
                lambda t, s=s: base(t)
                @ move(0.31 * s, -0.022, 0.549)
                @ turn(s * 0.466)
                @ scale(1, 1 - 0.98 * blink(t), 1),
            )
        )
        parts.append(
            (
                eye,
                lambda t, s=s: base(t)
                @ move(0.31 * s, -0.022, 0.549)
                @ turn(s * 0.466)
                @ scale(1, 1 - 0.98 * blink(t), 1)
                @ move(
                    -0.025
                    + 0.053 * ease(t, 4.82, 4.92)
                    - 0.067 * ease(t, 10.01, 10.13)
                    + 0.062 * ease(t, 12.25, 12.38)
                    - s * 0.023,
                    -0.027 * ease(t, 1.66, 2.21) + 0.034 * hit(t, 11, 0.92),
                    0,
                ),
            )
        )
        parts.append(
            (
                lash,
                lambda t: base(t)
                @ move(0, -0.034 * blink(t), 0)
                @ scale(1, 1 - 0.89 * blink(t), 1),
            )
        )
        brow = []
        curve(
            brow,
            [
                (s * 0.109, 0.175, 0.604),
                (s * 0.292, 0.274, 0.567),
                (s * 0.469, 0.308, 0.491),
                (s * 0.55, 0.286, 0.401),
            ],
            [0.012, 0.026, 0.015, 0.001],
            shadow,
        )
        parts.append(
            (
                brow,
                lambda t, s=s: base(t)
                @ move(
                    0,
                    0.073 * hit(t, 5.26, 0.33)
                    + 0.027 * s * sin(t * 3)
                    + 0.049 * hit(t, 6.14, 0.64) * s,
                    0,
                ),
            )
        )
        # Profiled locks and highlights, pivoting at the scalp.
        for j in range(7):
            x = s * (0.589 + 0.058 * j)
            z = 0.402 - 0.118 * j
            lock = []
            pts = [
                (0.43 * s, 1.07, -0.14),
                (0.67 * s, 0.84, z - 0.08),
                (x, 0.28, z),
                (x * 1.06, -0.29, z - 0.021),
                (x * 1.13, -0.78, z + 0.087),
                (x * 1.01, -1.17 + 0.079 * (j % 3), z + 0.179),
            ]
            curve(
                lock,
                pts,
                [0.086, 0.182, 0.145, 0.126, 0.092, 0.003],
                hair if j % 3 else shadow,
            )
            curve(
                lock,
                np.array(pts[1:4]) + [0.008, 0.03, 0.157],
                [0.003, 0.023, 0.002],
                pink,
            )
            parts.append(
                (
                    lock,
                    lambda t, s=s, j=j: base(t)
                    @ move(0, 1, 0)
                    @ turn(
                        s
                        * (
                            0.065
                            + 0.057 * sin(5 * t + j * 0.3)
                            + 0.148 * hit(t, 8.14, 0.3)
                        ),
                        2,
                    )
                    @ move(0, -1, 0),
                )
            )
    parts.append(
        (body, lambda t: move(0, 0.036 * sin(t * 4.5), 0) @ turn(0.14 * sin(t * 2)))
    )
    for j in range(-4, 5):
        x = j * 0.143
        pts = [
            (0.22, 1.294, -0.07),
            (x * 0.52, 1.05, 0.401),
            (x * 0.892, 0.692, 0.612 - 0.22 * x * x),
            (x, 0.421, 0.668 - 0.51 * x * x),
            (x - 0.125, 0.195 - 0.145 * cos(6 * x), 0.676 - 0.61 * x * x),
        ]
        curve(
            face,
            pts,
            [0.078, 0.194, 0.143, 0.093, 0.004],
            hair if j % 3 else paint("ac1946"),
        )
        curve(face, np.array(pts[1:4]) + [0, 0, 0.148], [0.001, 0.043, 0.002], pink)
    for j in [0, 1]:
        line(
            face,
            (0.55, 0.629 - j * 0.11, 0.58),
            (0.825, 0.41 - j * 0.11, 0.442),
            0.027,
            gold,
        )
    mouth = []
    ball(mouth, (0, 0, 0), (0.146, 0.108, 0.026), paint("611332", light=-1))
    ball(mouth, (0, -0.039, 0.021), (0.101, 0.041, 0.01), paint("ee5360", light=-1))
    parts.append(
        (
            mouth,
            lambda t: base(t)
            @ move(0, -0.574, 0.425)
            @ turn(0.41, 0)
            @ scale(*speech(p["cues"], 0, t), 1),
        )
    )
    if p.get("revision"):
        smile = []
        curve(
            smile,
            [
                (-0.165, 0.062, -0.026),
                (-0.094, 0.014, 0.0),
                (0, 0, 0.011),
                (0.094, 0.014, 0),
                (0.165, 0.062, -0.026),
            ],
            [0.006, 0.012, 0.015, 0.012, 0.006],
            black,
        )
        parts.append(
            (
                smile,
                lambda t: base(t)
                @ move(0, -0.583, 0.469)
                @ turn(0.36, 0)
                @ solid(
                    max(
                        0.001,
                        ease(t, 12.93, 13.42) * (1 - ease(t, 14.21, 14.38))
                        + ease(t, 15.02, 15.41),
                    )
                ),
            )
        )
    parts.append((face, base))
    from perform import sleeves, crane

    sleeves(parts, p.get("revision", False))
    crane(parts, p.get("revision", False))
    rng = np.random.default_rng(351)
    sky = []
    box(sky, (0, 0, -14), (42, 42, 0.01), paint("ffac80", light=-4))
    ball(sky, (-2.2, 1.05, -9), (1.36, 1.36, 0.021), paint("fff3b8", light=-1), 64)
    for j in range(56):
        x = rng.uniform(-14, 14)
        y = rng.uniform(-3.3, -0.94)
        box(sky, (x, y - 2.5, -7), (0.25, 2.51, 0.28), paint("383156", light=-1))
        for k in range(6):
            box(
                sky,
                (x, y - 0.145 - k * 0.21, -6.69),
                (0.164, 0.022, 0.02),
                pink if j % 2 else gold,
            )
    for j in range(68):
        x = rng.uniform(-13, 13)
        y = rng.uniform(-1, 5)
        ball(
            sky,
            (x, y, -10),
            (rng.uniform(0.29, 1.63), rng.uniform(0.022, 0.106), 0.025),
            paint("f58f93", light=-1),
            12,
        )
    parts.append((sky, lambda t: move(-0.044 * t, 0, 0)))
    for k in range(18):
        petals = []
        ball(petals, (0, 0, 0), (0.068, 0.019, 0.018), pink if k % 2 else gold, 10)
        parts.append(
            (
                petals,
                lambda t, k=k: move(
                    (k * 2.15 + t * 0.88) % 7 - 3.5,
                    1.62 * sin(k * 13 + t * 0.88) - 0.64,
                    -0.85 + 0.8 * sin(k),
                )
                @ turn(k + t * 3, 2),
            )
        )


def lens(t):
    if t < 2.52:
        return [-1.27 + 0.48 * t, 0.16, 4.66 - 0.51 * t], [0, -0.24, 0], 46
    if t < 4.9:
        return (
            [-0.86 + 0.31 * (t - 2.52), -0.18, 4.34 - 0.26 * (t - 2.52)],
            [0.06, -1.59, 1.6],
            41,
        )
    if t < 7.44:
        return [1.78 - 0.52 * (t - 5), -0.26, 3.72], [0.17, -0.334, 0], 46
    if t < 10.44:
        return [1.86 - 0.29 * (t - 7.44), 0.58, 6.42], [0.12, -0.92, 0.32], 49
    if t < 13.04:
        return (
            [-2.67 + 0.92 * (t - 10.44), 0.41, 5.36],
            [-1.87 + 0.79 * (t - 10.44), -0.24, 0.44],
            47,
        )
    return (
        [0.97 - 0.29 * (t - 13.04), 0.33, 4.95 - 0.31 * (t - 13.04)],
        [0.15, -0.44, 0.43],
        47,
    )
