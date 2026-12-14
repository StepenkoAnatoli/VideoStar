"""Field One. Original offline navigation concept."""

carbon = mat("Graphite alloy", "262a30", 0.29, 0.55, 0.168, coat=0.21, scale=119)
rubber = mat("Rubber edge", "101116", 0.6, 0, 0.18, scale=92)
vermilion = mat("Tangerine", "fa5418", 0.25, 0.24, 0.2, 0.23)
silver = mat("Brushed metal", "aaa8a2", 0.23, 0.86, 0.14)
chalk = mat("Legends", "f3eee1", lit=0.31)
field = mat("Desk", "bd9270", 0.61, 0, 0.24, scale=4)
unit = joint("Field One", None, (0, 0, 1.03), (0, -7, 0))
box(unit, zero, (1.68, 0.36, 0.977), rubber, 0.216)
box(unit, (0, -0.104, 0), (1.674, 0.283, 0.958), carbon, 0.194)
box(unit, (-0.332, -0.392, 0.046), (1.145, 0.057, 0.695), rubber, 0.082)
box(unit, (-0.332, -0.418, 0.046), (1.091, 0.038, 0.64), black, 0.041)
# UV texture sampled by Cycles directly on the chamfered bezel's inset plane.
display = B.data.materials.new("Trail display")
display.use_nodes = True
nodes = display.node_tree.nodes
nodes.clear()
image = nodes.new("ShaderNodeTexImage")
image.image = B.data.images.load(str(Path("display.png").resolve()))
em = nodes.new("ShaderNodeEmission")
em.inputs[1].default_value = 1.18
display.node_tree.links.new(image.outputs["Color"], em.inputs[0])
display.node_tree.links.new(
    em.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs[0]
)
display.cycles.emission_sampling = "NONE"
B.ops.mesh.primitive_plane_add(size=2)
panel = B.context.object
panel.parent = unit
panel.location = (-0.332, -0.462, 0.046)
panel.rotation_euler.x = P / 2
panel.scale = (1.037, 0.5833, 1)
panel.data.materials.append(display)


def label(string, x, z, h, color=chalk, y=-0.397):
    cu = B.data.curves.new("engraving", "FONT")
    cu.body = string
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = h
    cu.extrude = 0.001
    cu.materials.append(color)
    return link(B.data.objects.new("type", cu), unit, (x, y, z), (90, 0, 0))


label("F I E L D   /   0 1", -0.34, -0.751, 0.101)
label("ZOOM", 1.195, -0.743, 0.071)
label("GPS", 1.19, 0.592, 0.08)
label("TRAIL     OS", -0.334, 0.824, 0.069)
cyl(unit, (1.047, -0.409, 0.595), 0.032, 0.021, bulb)
for x in (-1.489, 1.477):
    for z in [-0.777, 0.777]:
        cyl(unit, (x, -0.388, z), 0.049, 0.016, iron)
        box(unit, (x, -0.408, z), (0.034, 0.004, 0.006), silver, 0.003, (0, 45, 0))
dial = joint("Scrub", unit, (1.177, -0.436, 0.045))
for i, (r, m) in enumerate(
    [(0.364, rubber), (0.32, silver), (0.293, vermilion), (0.204, vermilion)]
):
    cyl(dial, (0, -0.04 * i, 0), r, 0.046, m)
for j in range(48):
    a = 2 * pi * j / 48
    box(
        dial,
        (0.293 * cos(a), -0.11, 0.293 * sin(a)),
        (0.008, 0.044, 0.009),
        vermilion,
        0.004,
        (0, -360 * j / 48, 0),
    )
    if j % 2 == 0:
        box(
            unit,
            (1.177 + 0.392 * cos(a), -0.396, 0.045 + 0.392 * sin(a)),
            (0.018, 0.004, 0.006),
            chalk,
            0.002,
            (0, -360 * j / 48, 0),
        )
ring(dial, (0, -0.163, 0), 0.203, 0.009, rubber)
ball(dial, (0.135, -0.17, 0), (0.031, 0.009, 0.031), black)
for j in (-1, 1):
    box(unit, (1.179 + 0.14 * j, -0.417, -0.536), (0.112, 0.054, 0.077), rubber, 0.052)
    label("+" if j > 0 else "–", 1.18 + 0.14 * j, -0.536, 0.122, y=-0.481)
for i in range(6):
    box(unit, (-1.624, -0.03, -0.47 + 0.155 * i), (0.06, 0.182, 0.026), iron, 0.02)
for x in [-1.121, -0.747, 0.581]:
    cyl(unit, (x, 0, 0.985), 0.145, 0.073, vermilion if x > 0 else rubber, zero)
# Studio plinth and warm seamless backdrop
box(None, (0, 0, -0.66), (15, 13, 0.11), carbon, 0.01)
box(None, (0, 5, 3), (16, 0.24, 9), rubber, 0.03)
light((-4, -3, 5.4), "fff1db", 685, 4, (0, 0, 0.8))
light((3.1, -1, 2.7), "e0f2ff", 327, 2, (0, 0, 0.8))
light((-1, 2.12, 3.24), "ff8245", 560, 1.66, (0, 0, 1))
light((3, 2, 1), "ff7226", 45, 0.79)


def animate(t):
    dial.rotation_euler.y = rad(25 - 141 * ease(t, 0.12, 0.89))
    keys(dial)
    unit.rotation_euler = (rad(4 * t), rad(-14 + 18 * t), rad(8 - 14 * t))
    keys(unit)
    if "detents" in args:
        unit.rotation_euler = (0, rad(-7), 0)
        keys(unit)
        dial.rotation_euler.y = rad(-116 + 15 * max(0, min(s.frame_current - 1, 14)))
        keys(dial)
        shot((2.45, -2.24, 1.93), (1.09, -0.43, 1.12), (1.17, -0.605, 1.21), 70, 2.3)
    elif start > 36:
        info = {
            37: ((2.45, -2.24, 1.93), (1.09, -0.43, 1.12), 65),
            38: ((-0.62, -3.35, 1.7), (-0.37, -0.41, 1.10), 61),
            39: ((-3.92, -3.99, 3.41), (-0.68, -0.14, 1.19), 62),
            40: ((0.25, -5.74, 1.62), (0, -0.28, 1.04), 52),
            41: ((3.52, -5.63, 3.81), (0, -0.16, 1.03), 56),
        }
        loc, target, lens = info[start]
        unit.rotation_euler = (0, rad(-7), 0)
        keys(unit)
        shot(loc, target, target, lens, 1.62)
    else:
        shot(
            (-2.13 + 3.68 * t, -6.52 + 0.89 * t, 3.24 - 1.27 * t),
            (-0.02, -0.33, 1.046),
            (0, -0.421, 1.08),
            52,
            1.19,
        )
