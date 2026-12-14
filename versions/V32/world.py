from puppet import *


def stage(p):
    scene = []
    g = []
    garden = p["setting"] == "garden"
    dome = p["setting"] == "dome"
    rng = np.random.default_rng(p["seed"])
    disk(
        g,
        (0, -0.104, 0),
        8,
        0.2,
        mat(
            "9abbda" if not garden and not dome else "986444",
            0.66,
            0,
            -1 if garden or dome else 0,
        ),
    )
    if dome:
        disk(g, (0, 0, 0), 1.89, 0.018, mat("1f2343"))
        for r in [0.85, 1.3, 1.73, 1.78]:
            hoop(g, (0, 0.012, 0), r, 0.014, gold)
        for j in range(3):
            w = []
            r = 1.72 + j * 0.53
            hoop(w, (0, 0, 0), r, 0.057, gold, pi / 2)
            for a in np.arange(36) * pi / 18:
                ball(w, (cos(a) * r, sin(a) * r, 0), 0.083 if a == 0 else 0.036, ivory)
            scene.append(
                (
                    w,
                    lambda t, j=j: (
                        move(0, 1.8, -2.42)
                        @ turn((j - 1) * 0.68 + 0.28 * sin(t * 0.57), 1)
                        @ turn(t * 0.14 * (1 - 2 * (j % 2)), 2)
                    ),
                )
            )
    for k in range(34):
        x, z = rng.uniform(-8, 8), -rng.uniform(2.3, 9)
        h = rng.uniform(2, 6)
        if dome:
            if abs(x) > 2.3:
                disk(g, (x, h / 2, z), 0.19, h, leather)
                for a in [1, 0.9, 0.85, 0.32]:
                    disk(g, (x, h * a, z), 0.254, 0.083, gold)
        elif garden:
            bar(g, (x, 0, z), (x, h, z), 0.039, mat("265440"))
            for j in range(9):
                s = (-1) ** j
                ball(
                    g,
                    (x + s * 0.28, h * j / 10, z),
                    (0.176, 0.6, 0.106),
                    mat(rng.choice(["007964", "7ea238", "0a5246", "368c53"])),
                    -s * 0.76,
                    14,
                )
        else:
            disk(g, (x, h / 2, z), 0.088, h, leather)
            for j in range(4):
                y = h * (0.18 + j * 0.173)
                r = h * (0.233 - 0.032 * j)
                for b, c in [(0, mat("123d51")), (0.13, mat("88b8cb"))]:
                    g.append(
                        (
                            profile(
                                [
                                    (r, 0),
                                    (r * 0.68, 0.21 * h * 0.48),
                                    (0.004, 0.313 * h),
                                ],
                                16,
                            ),
                            move(x, y + b, z),
                            c,
                        )
                    )
    if garden:
        for z in [-2.1, -4.5, -6.9]:
            hoop(g, (0, 0, z), 4.2, 0.062, gold, pi / 2)
    for s in [-1, 1]:
        for k in range(12):
            x = s * rng.uniform(1.82 if not garden else 1.37, 3.6)
            z = rng.uniform(-2.1, 0.48)
            if garden:
                y = rng.uniform(0.33, 1.56)
                bar(g, (x, 0, z), (x, y, z), 0.022, mat("3a8024"))
                for a in np.arange(5) * 2 * pi / 5:
                    ball(
                        g,
                        (x + 0.114 * cos(a), y + 0.114 * sin(a), z),
                        (0.147, 0.078, 0.067),
                        mat("f65865" if k % 2 else "fff1ce"),
                        a,
                        14,
                    )
                ball(g, (x, y, z + 0.068), 0.095, mat("ffa111"), n=14)
            elif not dome:
                ball(
                    g,
                    (x, 0, z),
                    (0.71, rng.uniform(0.17, 0.55), 0.61),
                    mat("b2d1e9"),
                    n=16,
                )
        if not garden:
            for j in range(4):
                x = s * (1.46 + j * 0.79)
                z = -1.57 - j * 0.7
                h = 1.52 + 0.55 * sin(j * 9 + s)
                disk(g, (x, h / 2, z), 0.043, h, leather)
                disk(g, (x, h, z), 0.146, 0.062, gold)
                disk(g, (x, h + 0.186, z), 0.107, 0.321, mat("ff9730", 0.33, 0, 3))
                disk(g, (x, h + 0.371, z), 0.162, 0.076, gold)
                ball(g, (x, h + 0.46, z), 0.073, gold)
    scene.append((g, lambda t: I))
    for j in range(4):
        dots = []
        for k in range(48):
            ball(
                dots,
                (rng.uniform(-5, 5), rng.uniform(-0.2, 7), rng.uniform(-7, -0.95)),
                rng.uniform(0.007, 0.027),
                mat("d5fbff" if not garden else "ffe265", 0.4, 0, 2.1),
                n=8,
            )
        scene.append(
            (
                dots,
                lambda t, j=j: move(
                    0.26 * sin(t + j),
                    (0.09 * sin(t + j) if dome else 0.135 * t if garden else -0.19 * t),
                    0,
                ),
            )
        )
    return scene


def snow(p):
    if not p.get("snow"):
        return []
    rng = np.random.default_rng(p["seed"])
    result = []
    for j in range(4):
        flakes = []
        for k in range(115):
            ball(
                flakes,
                (
                    rng.uniform(-4.1, 4.1),
                    rng.uniform(-0.1, 8.1),
                    rng.uniform(-3.3, 1.9),
                ),
                rng.uniform(0.005, 0.015),
                mat("dfedff", 0.72, 0, 1.35),
                n=8,
            )
        result.append(
            (
                flakes,
                lambda t, j=j: move(
                    0.34 * sin(1.47 * t + j),
                    -t * (0.31 + 0.044 * j),
                    0.16 * sin(0.79 * t + j),
                ),
            )
        )
    return result
