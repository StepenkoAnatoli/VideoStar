from geometry import *


def ease(t, a, b):
    u = max(0, min(1, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


brass = paint("e6a253", 0.91, 0.23)
gold = paint("ffd07d", 0.78, 0.28)
iron = paint("233139", 0.63, 0.38)
silver = paint("d6e2e8", 0.93, 0.24)
copper = paint("ed8352", 0.87, 0.24)
dark = paint("14272b", 0.28, 0.51)


def fixed(t):
    return I


def strand(path, r, mat):
    points = np.array(path)
    tangent = np.gradient(points, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    u = np.cross(tangent, [1.0, 0.0, 0.0])
    u /= np.maximum(1e-9, np.linalg.norm(u, axis=1)[:, None])
    v = np.cross(tangent, u)
    a = np.linspace(0, 2 * pi, 9)[None, :, None]
    norm = u[:, None, :] * np.cos(a) + v[:, None, :] * np.sin(a)
    return [(mesh(points[:, None, :] + norm * r, norm), I, mat)]


def bloom(p):
    n = p["n"]
    stem = [
        (cylinder(0.76, 0.12, 0.045), move(0, 0.06), iron),
        (cylinder(0.724, 0.041), move(0, 0.136), gold),
        (
            profile(
                [
                    (0.72, 0.15),
                    (0.72, 0.21),
                    (0.71, 0.26),
                    (0.674, 0.305),
                    (0.56, 0.33),
                    (0.31, 0.385),
                    (0.218, 0.5),
                    (0.18, 0.78),
                    (0.27, 0.84),
                    (0.325, 0.91),
                    (0.3, 0.96),
                    (0.06, 0.97),
                ]
            ),
            I,
            brass,
        ),
        (ring(0.674, 0.018), move(0, 0.3), copper),
        (ring(0.292, 0.024), move(0, 0.91), gold),
        (
            globe(0.327, 80),
            move(0, 1.35) @ scale(1, 1.25, 1),
            paint("ffb653", 0.06, 0.35, 6),
        ),
    ]
    for i in range(5):
        stem.append((ring(0.211 - i * 0.006, 0.008), move(0, 0.537 + 0.026 * i), gold))
    for a in np.arange(0, 2 * pi, 0.0491):
        stem.append(
            (cylinder(0.01, 0.081, 0.002, 8), turn(a) @ move(0, 0.225, 0.717), gold)
        )
    parts = [(stem, fixed)]
    for row in range(2):
        v, u = np.mgrid[0:1:30j, -1:1:17j]
        span = (0.281 if row == 0 else 0.228) * 8 / n
        x = u * span * (0.13 + 0.87 * np.sin(pi * v) ** 0.78)
        y = v * (1.44 - 0.14 * row)
        z = (
            0.433 * np.sin(v * pi)
            - 0.158 * v
            - 0.059 * u * u * np.sin(pi * v)
            + 0.035 * np.cos(2 * pi * v)
        )
        s = np.stack((x, y, z), -1)
        inner = mesh(s)
        blade = [
            (
                inner,
                I,
                paint(p["paint"], 0.13, 0.36, 3.5 if p.get("translucent") else 0),
            )
        ]
        for col in [0, -1]:
            path = s[::2, col, :].tolist() + [s[-1, col, :].tolist()]
            blade += strand(path, 0.009, brass)
        blade += strand((s[::2, 8, :] + np.array([0, 0, 0.006])).tolist(), 0.007, gold)
        blade.append((globe(0.055, 16), move(0, 0, 0.031), brass))
        for k in range(n):
            phase = (k + 0.5 * row) * 2 * pi / n
            root = turn(phase) @ move(0, 0.928 + 0.068 * row, 0.255 - 0.073 * row)

            def motion(t, k=k, row=row, root=root):
                delay = k * 0.32 + row * 1.76
                return root @ turn(
                    (1.23 - 0.39 * row)
                    * ease(
                        t,
                        p.get("opening", 5.6) + delay,
                        p.get("opening", 5.6) + 7.5 + delay,
                    ),
                    0,
                )

            parts.append((blade, motion))
    if p.get("translucent"):
        return (
            parts,
            (0, 1.35, 0),
            lambda t: 0.006 + 0.53 * ease(t, 3.1, 6.9) + 0.82 * ease(t, 8.6, 15),
        )
    return parts, (0, 1.35, 0), lambda t: 0.012 + 1.44 * ease(t, 3.6, 16)


def subject(p):
    from assembly import build

    parts, src, intensity = {
        "assembly": build,
        "bloom": bloom,
        "gauge": gauge,
        "pendulum": pendulum,
    }[p["kind"]](p)
    floor = (
        paint("eecca7", 0.07, 0.53, -1)
        if p["wood"]
        else paint("15212b" if p["kind"] == "gauge" else "49242a", 0.27, 0.49, -0.25)
    )
    parts.append(([(cylinder(5.8, 0.06, 0.01), move(0, -0.031, 0), floor)], fixed))
    return parts, src, intensity


def gauge(p):
    enamel = paint(p["paint"], 0.19, 0.33)
    facing = turn(pi / 2, 0)
    root = move(0, 1.57, 0)
    items = [
        (cylinder(1.44, 0.49, 0.098, 144), root @ facing, brass),
        (cylinder(1.409, 0.17, 0.036, 144), root @ move(0, 0, 0.201) @ facing, iron),
        (cylinder(1.374, 0.045, 0.018, 144), root @ move(0, 0, 0.282) @ facing, enamel),
        (ring(1.377, 0.048, 160), root @ move(0, 0, 0.293) @ facing, gold),
        (ring(1.16, 0.019), root @ move(0, 0, 0.343) @ facing, brass),
        (ring(1.147, 0.014), root @ move(0, 0, 0.33) @ facing, gold),
        (cylinder(0.92, 0.11, 0.04), move(0, 0.055) @ scale(1, 1, 0.62), brass),
        (cylinder(0.836, 0.085, 0.021), move(0, 0.134) @ scale(1, 1, 0.57), iron),
    ]
    for x in [-0.49, 0.49]:
        items.append((cylinder(0.078, 0.41), move(x, 0.26, 0), brass))
    for i in range(p["n"]):
        a = i * 2 * pi / p["n"]
        major = i % 5 == 0
        h = 0.141 if major else 0.056
        m = root @ turn(a, 2) @ move(0, 1.307 - h / 2, 0.321)
        items.append(
            (
                cylinder(0.018 if major else 0.008, h, 0.001, 8),
                m,
                gold if major else silver,
            )
        )
    rng = np.random.default_rng(p["seed"])
    for k in range(52):
        x, y = rng.uniform(-1, 1), rng.uniform(0.04, 1.03)
        if x * x + y * y > 1.16 or (x - 0.32) ** 2 + (y - 0.53) ** 2 < 0.107:
            continue
        pos = root @ move(x, y, 0.316)
        items.append(
            (globe(rng.uniform(0.005, 0.017), 10), pos, paint("ffd296", 0.5, 0.23, 1))
        )
        if k % 6 == 0:
            for a in [0, pi / 2]:
                items.append(
                    (globe(0.036, 12), pos @ turn(a, 2) @ scale(0.145, 1, 0.33), gold)
                )
    items.append(
        (
            globe(0.259, 80),
            root @ move(0.32, 0.53, 0.325) @ scale(1, 1, 0.36),
            paint("fff3ce", 0.52, 0.46, 0.36),
        )
    )
    for r in [0.307, 0.33]:
        items.append((ring(r, 0.005), root @ move(0.32, 0.53, 0.319) @ facing, gold))
    for x in [-1.43, 1.43]:
        items.append(
            (
                cylinder(0.107, 0.108, 0.023),
                root @ move(x, 0, 0.02) @ turn(pi / 2, 2),
                brass,
            )
        )
    # Thin circularly clipped enamel wave plates rise together under the moon.
    parts = [(items, fixed)]
    for k, col in enumerate(["43789c", "347d89", "145c74", "0a4356", "0f324a"]):
        y, x = np.mgrid[0:1:12j, -1.19:1.19:122j]
        z = 0.349 + 0.039 * k

        def plate(t, k=k, z=z, x=x, y=y):
            level = (
                -0.46 + 0.855 * ease(t, 3, 12) - 0.872 * ease(t, 14.8, 22.8) - k * 0.145
            )
            edge = (
                level
                + 0.068 * np.sin(6 * x + 0.75 * t + k * 1.48)
                + 0.035 * np.sin(9.6 * x - 1.06 * t - k)
            )
            bottom = -np.sqrt(np.maximum(0, 1.138**2 - x * x))
            top = np.clip(edge, bottom, -bottom)
            yy = bottom + (top - bottom) * y
            xx = np.clip(x, -1.138, 1.138)
            surf = np.stack([xx, yy, z + 0.006 * y], -1)
            wave = mesh(surf, np.broadcast_to([0, 0, 1.0], surf.shape))
            # A rounded rim, trimmed to the aperture at its ends.
            rr = np.linspace(0, 2 * pi, 9)[:, None]
            rad = 0.011 * (top[0] - bottom[0] > 0.001)[None, :]
            xyz = np.stack(
                np.broadcast_arrays(
                    xx[0], top[0] + rad * np.cos(rr), z + 0.007 + rad * np.sin(rr)
                ),
                -1,
            )
            return wave, mesh(xyz)

        parts.append(([(plate, root, paint(col, 0.49, 0.3), gold)], fixed))
    hand = [
        (cylinder(0.014, 0.99, 0.005, 16), move(0, 0.5, 0.604), gold),
        (ring(0.082, 0.017, 52), move(0, 1.005, 0.605) @ facing, gold),
        (cylinder(0.084, 0.068, 0.018, 48), move(0, 0, 0.606) @ facing, brass),
        (cylinder(0.04, 0.026, 0.009, 32), move(0, 0, 0.648) @ facing, iron),
    ]
    parts.append((hand, lambda t: root @ turn(2.54 - 5.08 * ease(t, 1, 23), 2)))
    return parts, (0, 1, 0), lambda t: 0


def pulse(t, side):
    # One contact at each zero crossing, with a short anticipation hold at release.
    phase = (max(0.14, t) - 0.68) / 1.08
    a = sin(pi * phase)
    loss = 0.99 ** max(0, int(phase) + 1)
    return 0.63 * loss * (min(0.0, a) if side < 0 else max(0.0, a))


def pendulum(p):
    n = p["n"]
    r = 1.45 / n
    length = 1.62
    cy = 2.47
    base = paint(p["paint"], 0.34, 0.31)
    frame = [
        (cylinder(1, 0.12, 0.045), move(0, 0.065) @ scale(2.01, 1, 0.94), iron),
        (cylinder(1, 0.043, 0.021), move(0, 0.14) @ scale(1.96, 1, 0.91), gold),
        (cylinder(1, 0.184, 0.046), move(0, 0.254) @ scale(1.94, 1, 0.89), base),
        (cylinder(1, 0.035, 0.015), move(0, 0.351) @ scale(1.78, 1, 0.816), brass),
        (cylinder(1, 0.023, 0.009), move(0, 0.377) @ scale(1.68, 1, 0.761), iron),
    ]
    for z in (-0.44, 0.44):
        for side in [-1, 1]:
            x = 1.55 * side
            frame.extend(
                [
                    (cylinder(0.064, 1.82), move(x, 1.18, z), brass),
                    (cylinder(0.113, 0.23), move(x, 0.399, z), gold),
                    (ring(0.067, 0.013, 28), move(x, 0.581, z), gold),
                ]
            )
            for k in range(6):
                frame.append(
                    (ring(0.066, 0.006, 32), move(x, 0.614 + k * 0.025, z), copper)
                )
            path = [
                (side * (1.17 + 0.38 * cos(a)), 2.09 + 0.38 * sin(a), z)
                for a in np.linspace(0, pi / 2, 25)
            ]
            for a, b in zip(path, path[1:]):
                frame.append((*rod(a, b, 0.064), brass))
                frame.append((globe(0.064, 12), move(*a), brass))
        frame.append((*rod((-1.172, cy, z), (1.172, cy, z), 0.064), brass))
        for k in range(n):
            x = (k - (n - 1) / 2) * 2 * r
            frame.extend(
                [
                    (
                        cylinder(0.085, 0.103, 0.013, 28),
                        move(x, cy, z) @ turn(pi / 2, 2),
                        iron,
                    ),
                    (
                        cylinder(0.091, 0.033, 0.006, 28),
                        move(x, cy, z) @ turn(pi / 2, 2),
                        gold,
                    ),
                ]
            )
    parts = [(frame, fixed)]
    for k in range(n):
        x = (k - (n - 1) / 2) * 2 * r
        end = k in [0, n - 1]
        orb = [
            (globe(r, 72), move(0, -length), copper if p["copper"] and end else silver),
            (cylinder(0.046, 0.078, 0.009, 24), move(0, -length + r), gold),
        ]
        for z in (-0.44, 0.44):
            orb.append((*rod((0, 0, z), (0, -length + r, 0), 0.009), gold))

        def action(t, x=x, end=end):
            return move(x, cy) @ turn(pulse(t, x) if end else 0, 2)

        parts.append((orb, action))
    return parts, (0, 1, 0), lambda t: 0
