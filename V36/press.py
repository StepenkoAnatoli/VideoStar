from engine import *

brass = paint("f3b85f", 0.86, 0.28)
copper = paint("da6a36", 0.8, 0.35)
enamel = paint("12383b", 0.43, 0.31)
eb = paint("11151a", 0.17, 0.37)
steel = paint("c4d8df", 0.95, 0.34)
ruby = paint("ff2e12", 0.18, 0.21, 1.36)


def disc(g, x, y, z, r, h, c, n=60):
    g.append(
        (cylinder(r, h, min(0.016, r * 0.09), n), move(x, y, z) @ turn(pi / 2, 0), c)
    )


cream = paint("ffcd85", light=2.4)
red = paint("9d150e", 0.38, 0.34)


def travel(t):
    # Constant approach, then a continuous-velocity braking interval.
    x = max(0, min(t - 8.27, 3.18))
    return -5.6216 + 0.57 * (min(t, 8.27) + x - x * x / 6.36)


def signal(t):
    u = max(0, t - 11.42)
    return 1.38 * (1 - ease(t, 10.62, 11.42)) + 0.13 * abs(sin(16 * u)) * np.exp(
        -u * 4.6
    )


def seg(g, x, y, num):
    code = ["abcdef", "bc", "abged"][num]
    for k, dx, dy in [
        ("a", 0, 1),
        ("b", 1, 0.5),
        ("c", 1, -0.5),
        ("d", 0, -1),
        ("e", -1, -0.5),
        ("f", -1, 0.5),
        ("g", 0, 0),
    ]:
        if k in code:
            box(
                g,
                (x + dx * 0.126, y + dy * 0.26, 0.056),
                (0.112, 0.021, 0.018) if dx == 0 else (0.021, 0.106, 0.018),
                cream,
            )


def press(parts, p):
    train = []
    box(train, (0, 0.57, -1.54), (0.827, 0.138, 2.54), enamel)
    for s in [-1, 1]:
        box(train, (s * 0.806, 0.56, -1.54), (0.033, 0.04, 2.55), brass)
        box(train, (s * 0.78, 1.77, -3.4), (0.054, 1.1, 0.77), enamel)
        box(train, (s * 0.842, 2.18, -3.45), (0.024, 0.382, 0.48), cream)
        box(train, (s * 0.878, 2.18, -3.45), (0.018, 0.39, 0.017), brass)
        for j in range(13):
            ball(train, (s * 0.84, 0.616, 0.79 - j * 0.365), 0.032, copper, 10)
    box(train, (0, 2.86, -3.4), (1, 0.102, 0.999), eb)
    box(train, (0, 2.746, -3.4), (0.96, 0.03, 0.97), brass)
    box(train, (0, 1.712, -2.69), (0.8, 1.057, 0.076), enamel)
    for x in [-0.46, 0.46]:
        box(train, (x, 2.227, -2.6), (0.256, 0.363, 0.022), cream)
        box(train, (x, 2.227, -2.562), (0.022, 0.365, 0.024), brass)
    disc(train, 0, 1.36, -1.16, 0.681, 3.52, enamel)
    for z in [0.59, 0.35, -0.42, -1.31, -2.33]:
        band(train, (0, 1.36, z), 0.68, 0.034, brass)
    for r, z, c in [
        (0.671, 0.62, copper),
        (0.597, 0.68, eb),
        (0.464, 0.735, brass),
        (0.418, 0.785, eb),
        (0.237, 0.827, brass),
        (0.178, 0.86, cream),
    ]:
        disc(train, 0, 1.36, z, r, 0.065, c)
    for j in range(16):
        a = j * pi / 8
        ball(train, (0.536 * cos(a), 1.36 + 0.536 * sin(a), 0.731), 0.037, brass, 12)
    for y, r, h, c in [
        (2.193, 0.194, 0.58, eb),
        (2.472, 0.295, 0.191, copper),
        (2.581, 0.332, 0.045, brass),
    ]:
        train.append((cylinder(r, h, 0.021, 36), move(0, y, -0.13), c))
    for j in range(-5, 6):
        line(train, (j * 0.12, 0.521, 0.923), (j * 0.161, 0.117, 1.35), 0.033, red)
    box(train, (0, 0.14, 1.35), (0.858, 0.042, 0.04), copper)
    parts.append((train, lambda t: move(0, 0, travel(t))))
    for s in [-1, 1]:
        for j in range(4):
            g = []
            disc(g, 0, 0, 0, 0.422, 0.119, eb, 36)
            band(g, (0, 0, 0.068), 0.385, 0.042, steel)
            for i in range(6):
                g.append(
                    (
                        cube(),
                        turn(i * pi / 6, 2) @ scale(0.034, 0.36, 0.037) @ move(0, 0, 2),
                        red,
                    )
                )
            disc(g, 0, 0, 0.112, 0.111, 0.075, brass)
            parts.append(
                (
                    g,
                    lambda t, j=j, s=s: move(
                        s * 0.755, 0.44, travel(t) + 0.32 - j * 1.18
                    )
                    @ turn(s * pi / 2)
                    @ turn(s * travel(t) / 0.422, 2),
                )
            )
    g = []
    box(g, (0, -0.198, -1.8), (23, 0.112, 23), paint("241924", 0, 0.91, -1))
    for s in [-1, 1]:
        box(g, (s * 0.752, -0.027, -4), (0.079, 0.05, 14), steel)
        for i in range(13):
            x = s * (3.56 + 0.35 * sin(i * 3))
            y = 3 + 0.35 * cos(i)
            z = 5 - i * 1.34
            line(g, (x, 0, z), (x, y, z), 0.091, eb)
            ball(g, (x, y, z), 0.133, cream, 14)
            line(g, (x, y + 0.25, z), (0, 5.67, z), 0.062, copper)
    for j in range(32):
        box(
            g,
            (0, -0.069, 6 - j * 0.662),
            (1.14, 0.06, 0.137),
            paint("56332b", 0.05, 0.89),
        )
    box(g, (1.133, 0.645, 1.97), (0.113, 0.65, 0.117), enamel)
    disc(g, 1.133, 1.16, 2.102, 0.17, 0.119, brass)
    parts.append((g, lambda t: I))
    arm = []
    box(arm, (-1.166, 0, 0), (1.166, 0.087, 0.075), paint("fff9d3"))
    for j in range(6):
        box(arm, (-0.185 - 0.39 * j, 0, 0.002), (0.096, 0.092, 0.081), red)
    ball(arm, (-2.33, 0, 0.04), 0.105, ruby)
    parts.append((arm, lambda t: move(1.133, 1.16, 2.12) @ turn(-signal(t), 2)))
    sign = []
    box(sign, (0, 0, -0.081), (0.77, 0.524, 0.077), enamel)
    for s in [-1, 1]:
        box(sign, (s * 0.753, 0, 0.01), (0.027, 0.551, 0.036), brass)
        box(sign, (0, s * 0.521, 0.01), (0.775, 0.027, 0.036), brass)
        line(sign, (s * 0.57, 0.51, 0), (s * 0.57, 1.8, 0), 0.016, copper)
    seg(sign, 0.126, 0, 0)
    band(sign, (0.496, 0, 0.052), 0.098, 0.018, cream)
    box(sign, (0.498, 0, 0.066), (0.014, 0.165, 0.01), cream)
    parts.append((sign, lambda t: move(0, 3.82, 1.67)))
    for i in [1, 2]:
        flap = []
        seg(flap, -0.375 if i == 1 else -0.289, 0, i)
        parts.append(
            (
                flap,
                lambda t, i=i: (
                    move(0, 3.82, 1.67)
                    @ turn(
                        (
                            (1 - ease(t, 4.34, 4.77)) * 1.57
                            if i == 2
                            else -1.57 * ease(t, 4.09, 4.34)
                        ),
                        0,
                    )
                    if (t < 4.34) == (i == 1)
                    else None
                ),
            )
        )
    for j in range(13):
        fog = []
        ball(fog, (0, 0, 0), 1, paint("a6bbc4", 0, 0.94, -2), 14)

        def plume(t, j=j):
            u = (t + j * 0.161) % 2.1
            return move(
                0.1 * sin(7 * u + j), 2.66 + 1.38 * u, travel(t) - 0.13 - u
            ) @ solid(0.098 + 0.19 * u)

        parts.append((fog, plume))


def lens(t):
    z = travel(t)
    if t < 2.96:
        return [-2.65 + 0.43 * t, 1.31, 4.52 + z], [0, 1.043, z], 53
    if t < 5.55:
        return [0.93 - 0.38 * (t - 3), 3.26, 5.25 - 0.37 * (t - 3)], [0, 3.71, 1.67], 45
    if t < 8.27:
        return [2.34, 0.67, z + 0.881 - 0.51 * (t - 5.55)], [0.7, 0.402, z - 0.61], 42
    if t < 11.45:
        return [-1.62 + 0.39 * (t - 8.27), 2.18, 7.16], [0, 1.997, 0.94], 54
    if t < 13.72:
        return [1.4 - 0.61 * (t - 11.45), 1.18, 5.1], [0.39, 0.94, 1.73], 47
    return (
        [0.44 - 0.3 * (t - 13.72), 1.41, 7.85 + 0.48 * (t - 13.72)],
        [0, 1.78, 0.4],
        48,
    )
