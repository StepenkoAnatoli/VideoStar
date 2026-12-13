from engine import *
from head import face


def noir(parts, plan):
    v, f, g = face()
    import trimesh

    mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
    skin = paint("b97358", 0, 0.42, -3)
    body = [
        ((np.column_stack((v, np.array(mesh.vertex_normals))), f.flatten()), I, skin)
    ]
    dark = paint("15161b", 0.12, 0.63)
    chrome = paint("92a5ac", 0.84, 0.25)

    def pose(t):
        # Scan the two outputs, hesitate and lean forward before speaking.
        focus = ease(t, 2.3, 3.6) - ease(t, 11.22, 12.7)
        nod = (
            0.044
            + 0.137 * focus
            - 0.22 * hit(t, 9.97, 0.29)
            + 0.064 * hit(t, 13.35, 0.18)
            + 0.019 * sin(4.8 * t)
        )
        yaw = (
            -0.38
            + 0.53 * ease(t, 2.8, 3.74)
            - 0.4 * ease(t, 9.45, 10.53)
            + 0.22 * ease(t, 12.86, 13.8)
        )
        return (
            move(0, 0.014 * sin(3 * t), -0.46 + 0.17 * focus)
            @ turn(yaw)
            @ turn(nod, 0)
            @ turn(-0.17 * hit(t, 10.7, 0.7), 2)
            @ move(0, 0, 0.46)
        )

    parts.append((body, pose))
    rng = np.random.default_rng(34)
    # Textured crop, clumped at the roots.
    ball(body, (0, 0.53, -0.723), (0.75, 0.654, 0.894), dark, 54)
    for j in range(1520):
        x = rng.uniform(-0.71, 0.71)
        a = rng.uniform(-1, 1)
        u = np.sqrt(max(0, 1 - (x / 0.76) ** 2))
        p = np.array(
            [x, 0.56 + 0.61 * u * cos(a * 1.68), -0.68 + 0.91 * u * sin(a * 1.68)]
        )
        d = np.array([-0.19, 0.08, -0.12]) * rng.uniform(0.6, 1.4)
        curve(
            body,
            [
                p - [0.098, rng.uniform(0.012, 0.183), 0.027],
                p + d * 0.55 + [0.02, 0.054, 0.01],
                p + d,
            ],
            [0.001, 0.016, 0.024],
            paint(rng.choice(["201419", "1b1416", "301f17"]), 0, 0.83),
            4,
        )
    for s in [-1, 1]:
        # Headphones, metal yoke, ear cushion and status light.
        for x, r, col in [
            (0.745, 0.347, dark),
            (0.847, 0.321, chrome),
            (0.895, 0.302, dark),
            (0.935, 0.218, dark),
        ]:
            body.append(
                (
                    cylinder(r, 0.104, 0.033, 36),
                    move(x * s, -0.136, -0.68) @ turn(pi / 2, 2),
                    col,
                )
            )
        line(body, (s * 0.906, -0.13, -0.68), (s * 0.837, 0.577, -0.66), 0.041, chrome)
        ball(body, (0.9 * s, -0.11, -0.38), 0.022, paint("4eefff", 0, 0.2, 2))
        # Optical axis and iris move independently.
        eye = []
        ball(eye, (0, 0, 0), 0.146, paint("dfded2", 0, 0.34), 36)
        for z, r, col in [
            (0.133, 0.065, paint("161210")),
            (0.139, 0.055, paint("613821")),
            (0.145, 0.033, paint("070b12")),
        ]:
            ball(eye, (0, 0, z), (r, r, 0.009), col)
        ball(eye, (-0.024, 0.021, 0.155), 0.008, paint("baffff", 0, 0.2, 3))
        parts.append(
            (
                eye,
                lambda t, s=s: pose(t)
                @ move(0.297 * s, -0.014, 0.003)
                @ turn(
                    -0.12
                    + 0.32 * ease(t, 2.78, 2.87)
                    - 0.34 * ease(t, 9.56, 9.67)
                    + 0.021 * sin(6 * t)
                    + 0.21 * ease(t, 12.85, 12.98)
                )
                @ turn(0.104 + 0.1 * sin(2 * t), 0),
            )
        )
        lid = []
        ball(lid, (0, 0, 0), (0.146, 0.078, 0.038), skin)
        parts.append(
            (
                lid,
                lambda t, s=s: pose(t)
                @ move(0.298 * s, -0.014, 0.131)
                @ turn(s * -0.25)
                @ scale(
                    1,
                    max(
                        0.001,
                        max(hit(t, a, 0.062) for a in [2.66, 4.83, 9.91, 12.77, 15.36]),
                    ),
                    1,
                ),
            )
        )
        brows = []
        for j in range(42):
            u = rng.random()
            p = np.array(
                [
                    s * (0.135 + 0.41 * u),
                    0.129
                    + 0.047 * sin(pi * u)
                    - 0.027 * u
                    + rng.uniform(-0.019, 0.019),
                    0.249 - 0.147 * u**1.7,
                ]
            )
            curve(
                brows,
                [p, p + [s * 0.03, 0.027, -0.006], p + [s * 0.08, 0.028, -0.03]],
                [0.002, 0.012, 0.001],
                dark,
                4,
            )
        parts.append(
            (
                brows,
                lambda t, s=s: pose(t)
                @ move(
                    0,
                    0.023 * sin(t * 3 + 0.2)
                    + 0.054 * hit(t, 10.09, 0.47)
                    + 0.049 * hit(t, 10.91, 0.59) * (s == 1),
                    0.012,
                ),
            )
        )
        band(body, (s * 0.324, -0.009, 0.36), 0.243, 0.011, chrome)
        line(body, (s * 0.558, 0.023, 0.36), (s * 0.747, 0.043, -0.66), 0.014, dark)
    line(body, (-0.087, 0.061, 0.36), (0.087, 0.061, 0.36), 0.014, chrome)
    curve(
        body,
        [
            (0.873 * cos(a), 0.19 + 1.159 * sin(a), -0.714)
            for a in np.linspace(0, pi, 43)
        ],
        0.062,
        dark,
    )
    shirt = []
    ball(shirt, (0, -2.3, -1.04), (2.27, 0.96, 1.29), paint("203542", 0, 0.97), 48)
    for j in range(5):
        shirt.append(
            (
                ring(0.682 + j * 0.067, 0.142, 52),
                move(0, -1.36 - j * 0.083, -0.937) @ turn(-0.34, 0),
                paint("1c2830", 0, 0.97),
            )
        )
    parts.append((shirt, lambda t: move(0, 0.028 * sin(t * 2), 0)))
    # Office beyond the operator.
    bg = []
    for i in range(95):
        x, y, z = rng.uniform(-7, 7), rng.uniform(-5, 5), rng.uniform(-8, -4.5)
        ball(
            bg,
            (x, y, z),
            rng.uniform(0.018, 0.159),
            paint(
                rng.choice(["f18931", "137da4", "20658b", "406088"]),
                0,
                0.61,
                rng.uniform(0.14, 1.7),
            ),
            12,
        )
    for x in [-2.2, 2.43, -4.3, 4.3]:
        box(bg, (x, 0, -4), (0.05, 6, 0.045), dark)
        box(bg, (x + 0.09, 0, -4.1), (0.017, 6, 0.032), paint("c56222", 0, 0.28, 0.88))
    parts.insert(0, (bg, lambda t: I))
