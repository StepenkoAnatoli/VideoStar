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
unit.location.z = 1.148
water = mat("Rain beads", "faffff", 0.055, 0.03, coat=0.45)
bs = water.node_tree.nodes.get("Principled BSDF")
bs.inputs["Transmission Weight"].default_value = 0.97
bs.inputs["IOR"].default_value = 1.333
s.cycles.max_bounces = 4
for i in range(62):
    x = R(-1.47, 1.47)
    z = R(-0.88, 0.87)
    r = R(0.005, 0.032)
    if x > 0.81 and abs(z) < 0.43:
        continue
    y = -0.464 if abs(z - 0.046) < 0.58 and abs(x + 0.332) < 1.03 else -0.395
    ball(unit, (x, y, z), (r, r * 0.68, r * 1.27), water)
drop = ball(unit, (1.24, -0.186, 0.11), (0.044, 0.024, 0.058), water)
drop.parent = dial
drop.location = (0.06, -0.17, 0.117)
slate = mat("basalt", "26363e", 0.37, 0.26, 0.57, scale=13)
box(None, (0, 0, -0.16), (2.65, 1.54, 0.16), slate, 0.14)
box(None, (0, 6, -0.48), (30, 35, 0.16), slate)
from mathutils import noise

for row in range(4):
    points = []
    faces = []
    for k in range(26):
        for i in range(101):
            x = i * 0.22 - 11
            y = k * 0.21 + 1.9 + row * 4
            z = (
                0.21
                + row * 0.53
                + 2.45 * abs(sin(x * 0.57 + row * 1.84)) ** 4
                + 1.34 * noise.fractal(Vector((x, y, 3)) * 0.81, 1, 2, 5)
            ) * sin(k * pi / 25)
            points.append((x, y, z * (0.52 + row * 0.54) - 0.42))
            a = len(points) - 1
            if i * k:
                faces.extend([(a - 102, a - 101, a), (a - 102, a, a - 1)])
    mesh = B.data.meshes.new("Ridge")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(mat("Slate" + str(row), "3c5764", 0.68, lit=row * 0.28))
    link(B.data.objects.new("mountain", mesh), None, zero, zero)
sky = mat("Mist", "80b6d1", lit=1.24)
box(None, (0, 21, 6), (35, 0.6, 19), sky)
ball(None, (-0.7, 18, 8.6), (1.44, 0.3, 1.44), mat("Sun", "ffbf74", lit=5))
for x in (-1.7, 1.4):
    for k in range(4):
        ball(None, (x + 0.13 * k, 2 + k * 0.4, 0.45 + 0.23 * k), (0.032,) * 3, bulb)
key = light((-3, -3, 5), "cbf0ff", 720, 4, (0, 0, 1))
light((3, 1, 3), "ff8b48", 720, 2, (0, 0, 1))
light((-3, 4, 6), "9edbff", 1070, 3, (0, 2, 1))


def animate(j, u):
    t = j + u
    key.location.x = -3 + 2.3 * sin(t * 1.52)
    aim(key, (0, 0, 1))
    dial.rotation_euler.y = rad(-85 + 135 * ease(t, 3.05, 3.81))
    em.inputs[1].default_value = 0.045 + 1.35 * ease(t, 1.12, 1.52)
    drop.location.z = 0.145 - 0.25 * ease(t, 0.23, 0.94)
