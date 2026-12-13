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


def gear(r, n):
    g = []
    disc(g, 0, 0, 0, r, 0.101, brass)
    disc(g, 0, 0, 0.052, r * 0.82, 0.025, eb)
    for j in range(n):
        g.append(
            (
                cube(),
                turn(j * 2 * pi / n, 2)
                @ move(0, r, 0)
                @ scale(r * 1.42 / n, 0.059, 0.053),
                brass,
            )
        )
    for j in range(6):
        g.append(
            (
                cube(),
                turn(j * pi / 3, 2)
                @ move(0, 0.39 * r, 0.067)
                @ scale(0.032, 0.41 * r, 0.02),
                copper,
            )
        )
    band(g, (0, 0, 0.073), r * 0.74, 0.019, copper)
    disc(g, 0, 0, 0.093, 0.137, 0.076, brass)
    disc(g, 0, 0, 0.145, 0.083, 0.041, eb)
    box(g, (0, 0, 0.168), (0.052, 0.011, 0.006), steel)
    return g


def event(j):
    return 3.61 + j * 0.31 if j < 6 else 5.81 + (j - 6) * 0.48


def angle(j):
    return (j - 4.5) * 0.465


def pulse(t):
    return sum(ease(t, event(i) - 0.117, event(i) + 0.05) for i in range(11))


def press(parts, p):
    g = []
    box(g, (0, 0, -0.65), (10, 10, 0.1), eb)
    for x, y, r, n, s in [
        (-1.56, 1.32, 0.85, 31, 1),
        (-0.15, 1.83, 0.61, 23, -1),
        (0.94, 1.8, 0.424, 17, 1),
        (1.97, 0.94, 0.85, 29, -1),
        (1.5, -1.52, 0.8, 29, 1),
        (-1.82, -1.14, 0.71, 25, -1),
        (-0.72, -1.79, 0.51, 18, 1),
        (0.36, -2.05, 0.56, 19, -1),
    ]:
        parts.append(
            (
                gear(r, n),
                lambda t, x=x, y=y, n=n, s=s: move(x, y, -0.346)
                @ turn(s * (0.91 * t + pulse(t) * 1.4) * 2 * pi / n, 2),
            )
        )
    disc(g, 0, 0, -0.131, 1.604, 0.181, eb)
    disc(g, 0, 0, -0.046, 1.49, 0.142, enamel)
    for r, w, c in [
        (1.593, 0.035, brass),
        (1.52, 0.022, copper),
        (1.421, 0.011, brass),
        (0.845, 0.015, brass),
        (0.79, 0.008, copper),
        (0.55, 0.033, brass),
        (0.447, 0.011, steel),
    ]:
        band(g, (0, 0, 0.053), r, w, c)
    for j in range(120):
        g.append(
            (
                cube(),
                turn(j * pi / 60, 2)
                @ move(0, 0.723, 0.057)
                @ scale(0.007, 0.065 if j % 5 == 0 else 0.026, 0.009),
                brass,
            )
        )
    for j in range(10):
        a = angle(j)
        x, y = 1.123 * sin(a), 1.123 * cos(a)
        disc(g, x, y, 0.046, 0.229, 0.048, eb, 36)
        band(g, (x, y, 0.074), 0.218, 0.012, brass)
    for j in range(24):
        a = j * pi / 12
        disc(g, 1.468 * cos(a), 1.468 * sin(a), 0.052, 0.028, 0.035, steel, 12)
    parts.append((g, lambda t: I))
    for j in range(11):
        coin = []
        c = brass if j < 6 else steel if j < 10 else ruby
        disc(coin, 0, 0, 0, 0.189, 0.084, c, 40)
        band(coin, (0, 0, 0.04), 0.159, 0.012, c)
        box(coin, (0, 0, 0.047), (0.014, 0.089, 0.008), eb)
        box(coin, (0, -0.088, 0.047), (0.048, 0.01, 0.008), eb)
        line(coin, (-0.049, 0.047, 0.053), (0, 0.087, 0.053), 0.011, eb)

        def toss(t, j=j):
            u = t - event(j)
            if u < -0.394:
                return None
            a = angle(j)
            x, y = 1.123 * sin(a), 1.123 * cos(a)
            z = 0.108 + max(0, -u) * 4.16 + max(0, 0.61 * u - 4.905 * u * u)
            if j == 10:
                x = 0
                y = -1.128
                z += 0.22 * ease(u, 0, 0.38) + 0.032 * sin(6 * u) * ease(u, 0, 0.42)
            return move(x, y, z) @ turn(max(0, -u) * 6.12, 1)

        parts.append((coin, toss))
    hand = []
    line(hand, (0, -0.27, 0.165), (0, 0.956, 0.165), 0.028, copper)
    ball(hand, (0, 0.89, 0.165), (0.039, 0.108, 0.027), ruby)
    disc(hand, 0, 0, 0.173, 0.192, 0.121, brass)
    disc(hand, 0, 0, 0.246, 0.103, 0.091, eb)
    band(hand, (0, 0, 0.291), 0.08, 0.012, brass)

    def sweep(t):
        a = angle(pulse(t) - 1)
        if t < 3.2:
            a = -2.56 + 5.1 * ease(t, 0, 1.5) - 5.1 * ease(t, 1.5, 3.2)
        return turn(-a - 0.126 * hit(t, 8.39, 0.09) * sin(t * 51), 2)

    parts.append((hand, sweep))
    for s in [-1, 1]:
        clamp = []
        box(clamp, (0, 0, 0), (0.317, 0.121, 0.096), eb)
        box(clamp, (0, 0, 0.103), (0.292, 0.048, 0.011), ruby)
        parts.append(
            (
                clamp,
                lambda t, s=s: move(
                    s * (0.583 + 2.4 * (1 - ease(t, 8.15, 8.46))), -1.12, 0.31
                ),
            )
        )


def lens(t):
    if t < 1.52:
        return [-1.55 + 0.5 * t, 0.38, 2.13], [0, 0.12, 0], 49
    if t < 3.24:
        return [1.63 * cos(t), -1.42, 7.54 - 0.42 * (t - 1.52)], [0, -0.39, 0], 51
    if t < 5.59:
        a = angle((t - 3.61) / 0.31)
        return (
            [1.04 * sin(a) - 0.82, 1.1 * cos(a) - 0.44, 2.86],
            [0.87 * sin(a), 0.89 * cos(a), 0],
            48,
        )
    if t < 7.18:
        return [2.36 - 0.59 * (t - 5.59), 0.65, 3.26], [0.87, 0.22, 0.11], 43
    if t < 9.96:
        return (
            [0.58 - 0.36 * (t - 7.18), -1.69, 3.45 - 0.41 * (t - 7.18)],
            [0, -1.2, 0.17],
            45,
        )
    return [1.07 - 0.44 * (t - 10), -0.96, 6.87 + 0.23 * (t - 10)], [0, -0.48, 0], 51
