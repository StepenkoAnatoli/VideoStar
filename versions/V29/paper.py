paper = mat("Cotton stock", "fff3d6", 0.73, 0, 0.13, scale=146)
sea = mat("Anodized mint", "296c69", 0.29, 0.48, 0.16, 0.31)
blue = mat("Ink", "102641", 0.58)
rust = mat("Vermilion", "bf2910", 0.32, 0.1)
mint = mat("Scan light", "53fff0", lit=3)
box(None, (0, 0, -0.44), (20, 30, 0.24), sea, 0.16)
box(None, (0, 0, -0.12), (2.36, 4.1, 0.15), gold, 0.14)
box(None, (0, 0, 0), (2.31, 4.07, 0.081), sea, 0.12)
for i in range(-18, 19):
    box(None, (0, 0.209 * i, 0.096), (1.9, 0.101, 0.038), black, 0.013)
for x in [-2.07, 2.07]:
    box(None, (x, 0, 0.17), (0.112, 3.99, 0.114), gold, 0.075)
    for k in range(24):
        cyl(None, (x, k * 0.33 - 3.8, 0.28), 0.061, 0.052, iron, zero)
for y in [-2.22, 2.22]:
    cyl(None, (0, y, 0.27), 0.19, 1.93, sea, (0, 90, 0))
    for x in (-1.78, -0.17, 0.17, 1.78):
        cyl(None, (x, y, 0.27), 0.209, 0.064, gold, (0, 90, 0))
    for x in [-1, 1]:
        for k in range(9):
            cyl(None, (x + 0.12 * (k - 4), y, 0.27), 0.197, 0.029, iron, (0, 90, 0))


def printline(p, x, y, z, txt, h, m):
    return lettering(p, (x, y, z), txt, h, m, zero)


docs = []
for k in range(2):
    p = joint("invoice")
    docs.append(p)
    box(p, zero, (0.794, 1.13, 0.021), paper, 0.015)
    face = mat("engraved stock", "ffffff", 0.78)
    tex = face.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = B.data.images.load(str(out / f"sheet{k}.png"))
    face.node_tree.links.new(
        tex.outputs["Color"],
        face.node_tree.nodes.get("Principled BSDF").inputs["Base Color"],
    )
    B.ops.mesh.primitive_plane_add(size=2)
    obj = B.context.object
    obj.parent = p
    obj.scale = (0.793, 1.129, 1)
    obj.location.z = 0.022
    obj.data.materials.append(face)
stamp = joint("review", docs[1], (0, -0.516, 0.029))
box(stamp, zero, (0.634, 0.144, 0.004), rust, 0.002)
printline(stamp, 0, 0, 0.009, "REVIEW", 0.207, pearl)
scanner = joint("scanner")
for x in [-1.81, 1.81]:
    box(scanner, (x, 0, 0.03), (0.12, 0.201, 0.155), sea, 0.06)
    cyl(scanner, (x, 0, 0.193), 0.071, 0.014, gold, zero)
box(scanner, (0, 0, 0), (1.75, 0.017, 0.009), mint, 0.006)
beam = light((0, 0, 0.46), "57ffea", 17, 1, (0, 0, 0))
beam.data.shape = "RECTANGLE"
beam.data.size = 3.2
beam.data.size_y = 0.065
press = joint("press")
box(press, zero, (0.71, 0.202, 0.114), rust, 0.044)
box(press, (0, 0, 0.16), (0.47, 0.14, 0.082), gold, 0.06)
cyl(press, (0, 0, 0.414), 0.112, 0.22, iron, zero)
ball(press, (0, 0, 0.64), (0.21, 0.21, 0.104), sea)
key = light((-2, -3, 5), "fff1ce", 620, 4, (0, 0, 0))
light((1.7, 4, 3.2), "a4ffff", 397, 3, (0, 0, 0))


def animate(j, u):
    t = j + u
    v = ease(t, 4.04, 4.84)
    key.location.x = -2 + 2 * sin(t)
    for k, p in enumerate(docs):
        p.location = (
            (2 * k - 1) * (0.871 + 0.15 * v),
            0.39 * (1 - 2 * k) * (1 - ease(t, 0.05, 1.3)) + v * (1 - 2 * k) * 0.7,
            0.197,
        )
        p.rotation_euler.z = rad((2 * k - 1) * (4 * (1 - ease(t, 0, 1.13)) + v * 5))
    scanner.location = (0, 1.67 - 3.36 * ease(t, 1.72, 2.93), 0.302)
    beam.location.y = scanner.location.y
    press.location = (
        0.871 + 3 * (1 - ease(t, 3, 3.28) + ease(t, 3.69, 3.95)),
        -0.516,
        0.341 + 0.92 * (1 - ease(t, 3.25, 3.48) + ease(t, 3.5, 3.71)),
    )
    stamp.scale = (1, 1, 1) if t >= 3.48 else (0, 0, 0)


# The travelling press has a brass carrier and a telescoping piston.
if plan.get("revision"):
    carrier = joint("linear slide")
    box(carrier, (1.48, 0, 0), (1.48, 0.084, 0.075), sea, 0.025)
    for dy in [-0.13, 0.13]:
        cyl(carrier, (1.58, dy, 0), 0.045, 1.52, gold, (0, 90, 0))
    cyl(carrier, zero, 0.172, 0.143, bronze, zero)
    piston = cyl(None, zero, 0.082, 1, gold, zero)
    prior = animate

    def animate(j, u):
        prior(j, u)
        t = j + u
        x = 0.871 + 3.1 * (1 - ease(t, 3, 3.31) + ease(t, 3.64, 3.98))
        down = ease(t, 3.3, 3.48) - ease(t, 3.55, 3.73)
        press.location = (x, -0.516, 0.338 + 0.517 * (1 - down))
        carrier.location = (x, -0.516, 1.81)
        piston.location = (x, -0.516, (press.location.z + 0.64 + 1.81) / 2)
        piston.scale.z = (1.81 - press.location.z - 0.64) / 2
        for ob in [piston, carrier, *carrier.children]:
            show(ob, j == 3)
