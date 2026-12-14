from shapes import *


def stage(p):
    r = np.random.default_rng(p["seed"])
    u = r.uniform
    bg = []
    fg = []
    motions = []
    if p["place"] == "rooftop":
        box(fg, (0, -0.21, 0), (7, 0.42, 5), mat("423045", 0.58, 0.23))
        for i in range(-6, 7):
            box(fg, (i * 0.48, 0.001, 0), (0.014, 0.004, 5), gold)
        disk(fg, (0.74, 0.19, 0), 0.65, 0.39, mat("394256", 0.32, 0.66))
        for y in [0.08, 0.33, 0.4]:
            hoop(fg, (0.74, y, 0), 0.64, 0.025, mat("ff9232", e=2))
        for row in range(3):
            for i in range(-8, 9):
                x = i * 1.43 + row * 0.6
                z = -4 - row * 3
                h = u(-0.4, 3.8) + row * 1.4
                box(
                    bg,
                    (x, h / 2 - 2, z),
                    (1.29, h + 4, 1.6),
                    mat(r.choice(["584264", "343450", "472848"])),
                )
                bar(bg, (x, h, z), (x, h + 0.5, z), 0.022, gold)
                ball(bg, (x, h + 0.5, z), 0.05, mat("ff2413", e=4), n=8)
                for j in np.arange(h - 0.23, -1, -0.39):
                    for k in [-0.39, 0, 0.39]:
                        if u() < 0.46:
                            box(
                                bg,
                                (x + k, j, z + 0.81),
                                (0.19, 0.147, 0.02),
                                mat("ffb960", e=u(0.35, 3)),
                            )
        ball(bg, (-3.2, 7, -13), 1.93, mat("ffda8a", e=3))
        for i in range(148):
            ball(bg, (u(-12, 12), u(4, 30), u(-17, -11)), u(0.01, 0.05), white, n=6)
    else:
        sea = p["place"] == "reef"
        box(
            fg,
            (0, -0.12, 0),
            (34, 0.24, 32),
            mat("1c6483" if sea else "309999", 0.18, 0.3),
        )
        for i in range(55):
            x = u(-7, 7)
            z = u(-8, -1.72)
            if sea:
                ball(
                    bg,
                    (x, 0.05, z),
                    (u(0.32, 1), u(0.4, 1.7), 0.68),
                    mat("235475"),
                    n=12,
                )
                c = mat(r.choice(["f48067", "d43d55", "fbad50", "529c95"]))
                for k in range(5):
                    h = u(0.7, 2.9)
                    d = u(-0.53, 0.53)
                    tubes(
                        bg,
                        [(x, 0.1, z), (x + d, 0.55 * h, z + 0.14), (x + d * 0.8, h, z)],
                        0.068,
                        c,
                    )
                    ball(bg, (x + d * 0.8, h, z), 0.087, c, n=8)
            else:
                h = u(1, 3.8)
                d = u(-0.46, 0.46)
                bar(bg, (x, 0, z), (x + d, h, z), 0.036, mat("678b26"))
                ball(
                    bg, (x + d, h, z), (0.091, 0.37, 0.091), mat("943f23"), -d / h, n=12
                )
                ball(
                    bg,
                    (x, 0.6, z),
                    (0.146, 0.98, 0.122),
                    mat("80ad33"),
                    u(-0.7, 0.7),
                    n=14,
                )
        if sea:
            b = []
            for i in range(170):
                ball(
                    b,
                    (u(-4, 4), u(-2, 6), u(-3, -0.85)),
                    u(0.009, 0.044),
                    mat("64efef", 0.15, 0.4, 0.6),
                    n=8,
                )
            motions.append((b, lambda t: move(0.16 * sin(2 * t), 0.21 * t, 0)))
        else:
            for x, z, radius in [
                (-1.15, 0.25, 1.21),
                (1.58, 0, 1.01),
                (-1, -1.9, 0.72),
                (1.62, -2.2, 0.71),
                (-2, 2, 0.53),
            ]:
                disk(fg, (x, 0.076, z), radius, 0.124, mat("709b29"))
                for i in range(11):
                    a = i * 2 * pi / 11
                    bar(
                        fg,
                        (x, 0.14, z),
                        (x + 0.91 * radius * cos(a), 0.14, z + 0.91 * radius * sin(a)),
                        0.009,
                        mat("a4b839"),
                    )
                if z < 0 or z > 1:
                    for k in range(9):
                        a = k * 2 * pi / 9
                        ball(
                            fg,
                            (x + 0.23 * cos(a), 0.23, z + 0.23 * sin(a)),
                            (0.128, 0.23, 0.13),
                            mat("ff99aa"),
                            -0.8 * cos(a),
                            n=14,
                        )
                    ball(fg, (x, 0.32, z), 0.17, mat("ffd440"))
    return [(bg, lambda t: I)], [(fg, lambda t: I)] + motions
