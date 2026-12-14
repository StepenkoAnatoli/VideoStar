edit, check, limit = (plan[x] for x in ("edit", "check", "limit"))
mint = mat("phosphor", "c5ff93", lit=2)
alert = mat("signal", "ff330d", lit=3.1)
enamel = mat("Lacquer", "143633", 0.28, 0.45, 0.14, 0.28)
box(None, (0, 0, 1.73), (1.12, 0.37, 1.65), enamel, 0.15)
box(None, (0, -0.37, 1.73), (1.01, 0.035, 1.55), gold, 0.04)
box(None, (0, -0.41, 1.73), (0.984, 0.035, 1.52), black, 0.04)
box(None, (0, 0, 0.06), (1.29, 0.54, 0.11), bronze, 0.06)
for x in (-0.91, 0.91):
    for z in (0.31, 3.15):
        cyl(None, (x, -0.47, z), 0.041, 0.04, gold)
        box(None, (x, -0.518, z), (0.028, 0.005, 0.006), iron, 0, (0, 40, 0))


def tag(txt, z, h, col=cream, y=-0.46, x=0):
    return lettering(
        None, (x, y, z), txt, h, col, font="barlow-condensed/BarlowCondensed_700Bold"
    )


tag(f"LIMIT     /     ${limit}", 3.035, 0.176, pearl)
tag("H O L D S H O R T", 0.42, 0.14, gold)
for x in [-0.66, 0, 0.66]:
    for sign in [-1, 1]:
        box(None, (x + sign * 0.28, -0.462, 2.45), (0.016, 0.04, 0.344), gold, 0.01)
    box(None, (x, -0.481, 2.45), (0.251, 0.042, 0.348), enamel, 0.04)
tag("$", 2.45, 0.54, mint, -0.549, -0.66)
tag("0", 2.45, 0.54, mint, -0.549)
digits = [
    tag(str(x), 2.45, 0.54, col, -0.55, 0.66)
    for x, col in [(edit, mint), (edit + check, alert)]
]
tag(f"EDIT  ${edit}     +     TEST  ${check}", 1.954, 0.152, pearl)
gears = []
for i, (x, z, r, n) in enumerate(
    [(-0.437, 1.28, 0.455, 24), (0.329, 1.28, 0.303, 16), (0.707, 0.966, 0.19, 10)]
):
    o = joint("escapement", None, (x, -0.529, z))
    gears.append((o, n))
    ring(o, zero, r * 0.88, r * 0.114, gold)
    for k in range(n):
        a = k * 2 * pi / n
        box(
            o,
            (r * cos(a), 0, r * sin(a)),
            (0.031, 0.044, 0.03),
            gold,
            0.006,
            (0, -360 * k / n, 0),
        )
    for k in range(6):
        a = k * pi / 3
        box(
            o,
            (0.44 * r * cos(a), 0, 0.44 * r * sin(a)),
            (0.405 * r, 0.027, 0.023),
            bronze,
            0.012,
            (0, -60 * k, 0),
        )
    cyl(o, zero, 0.092, 0.078, gold)
    cyl(o, (0, -0.08, 0), 0.054, 0.018, iron)
    box(o, (0, -0.1, 0), (0.035, 0.004, 0.008), gold, 0.002)
stop = joint("lock")
box(stop, zero, (0.68, 0.082, 0.182), mat("red lacquer", "970e06", 0.32, 0.31), 0.041)
lettering(stop, (0, -0.1, 0), "STOP", 0.244, pearl)
for k in range(21):
    box(None, (-0.79 + k * 0.079, -0.47, 0.664), (0.014, 0.021, 0.047), gold, 0.003)
box(None, (0, 0, -0.23), (25, 25, 0.2), iron)
box(None, (0, 4, 6), (20, 0.24, 12), enamel)
for k in range(22):
    x = R(-6, 6)
    cyl(None, (x, 2.38, 1.2), 0.075, 4, bronze, zero)
    for z in (0.41, 2.1, 3.03):
        ring(None, (x, 2.38, z), 0.09, 0.018, gold, zero)
    if k % 3 == 1:
        box(None, (x, 1.99, 1.8), (0.022, 0.023, 2.3), bulb, 0.01)
key = light((-2, -3, 4), "ffe8af", 480, 3, (0, 0, 1.7))
light((2, 1, 4), "57fff6", 790, 2, (0, 0, 1.2))
red = light((0.65, -1, 2.55), "ff3012", 0, 0.46)


def animate(j, u):
    t = j + u
    key.location.x = -2 + 1.84 * sin(t * 1.62)
    aim(key, (0, 0, 1.8))
    for i, (o, n) in enumerate(gears):
        o.rotation_euler.y = (-1) ** i * min(t, 3.57) * 24 / n * 0.94 + i * pi / n
    v = ease(t, 3.16, 3.46)
    for k, o in enumerate(digits):
        o.scale.z = max(0.0001, (1 - v) if k == 0 else v)
        show(o, v < 0.5 if k == 0 else v >= 0.5)
    red.data.energy = v * (24 + 10 * cos(t * 11))
    stop.location = (-2.45 + 2.45 * ease(t, 3.95, 4.21), -0.76, 1.54)
