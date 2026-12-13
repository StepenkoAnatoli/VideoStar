"""V29 • self-contained miniature sets and camera tests. Blender 4.3.2."""

import bpy as B, math, random, sys, os, time
from math import sin, cos, pi, radians as rad
from mathutils import Vector
from pathlib import Path
from functools import lru_cache

P = pi
args = sys.argv[sys.argv.index("--") + 1 :]
name = args[0]
width, spp, start, end = map(int, args[1:5])
out = Path(args[5]).resolve()
out.mkdir(exist_ok=True, parents=True)
random.seed(214)
R = random.uniform
B.ops.wm.read_factory_settings(use_empty=True)
s = B.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = spp
s.cycles.use_adaptive_sampling = False
s.cycles.max_bounces = 2
s.cycles.diffuse_bounces = 0
s.cycles.glossy_bounces = 1
s.cycles.sample_clamp_indirect = 3
s.cycles.use_denoising = False
s.render.use_persistent_data = True
s.render.resolution_x = width
s.render.resolution_y = width * 16 // 9
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 10
s.render.fps = 24
s.render.use_motion_blur = False
s.render.motion_blur_shutter = 0.24
s.frame_end = 36
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = B.data.worlds.new("Blue hour")
s.world.color = (0.049, 0.076, 0.129)


def rgb(h):
    return tuple((int(h[k : k + 2], 16) / 255) ** 2.2 for k in (0, 2, 4))


def mat(
    label,
    color,
    rough=0.44,
    metal=0,
    bump=0,
    coat=0,
    sheen=0,
    lit=0,
    scale=55,
    wear=False,
):
    m = B.data.materials.new(label)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    for k, v in [
        ("Base Color", (*rgb(color), 1)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Coat Weight", coat),
        ("Sheen Weight", sheen),
    ]:
        bs.inputs[k].default_value = v
    if lit:
        bs.inputs["Emission Color"].default_value = (*rgb(color), 1)
        bs.inputs["Emission Strength"].default_value = lit
        m.cycles.emission_sampling = "NONE"
    if bump:
        n = nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 2
        n.inputs["Roughness"].default_value = 0.63
        b = nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.009
        link(n.outputs["Fac"], b.inputs["Height"])
        link(b.outputs["Normal"], bs.inputs["Normal"])
        ramp = nodes.new("ShaderNodeValToRGB")
        for i, val in enumerate([0.55, 1.26]):
            ramp.color_ramp.elements[i].color = tuple(q * val for q in rgb(color)) + (
                1,
            )
        link(n.outputs["Fac"], ramp.inputs[0])
        link(ramp.outputs[0], bs.inputs["Base Color"])
    if wear:
        coord = nodes.new("ShaderNodeTexCoord")
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = B.data.images.load(
            str(Path("wear.png").resolve()), check_existing=True
        )
        tex.image.colorspace_settings.name = "Non-Color"
        tex.projection = "BOX"
        tex.projection_blend = 0.16
        link(coord.outputs["Generated"], tex.inputs["Vector"])
        link(tex.outputs["Color"], bs.inputs["Roughness"])
    return m


black = mat("Obsidian", "0d121e", 0.155, 0.17, coat=0.4)
bronze = mat("Oiled bronze", "713715", 0.32, 0.83, 0.16)
gold = mat("Turned brass", "e7a94e", 0.26, 0.8, 0.11, coat=0.16)
iron = mat("Black oxide", "242739", 0.33, 0.7, 0.22)
cream = mat("Bone china", "ffe7b6", 0.3, coat=0.25)
bulb = mat("Tungsten", "ffac4b", lit=5)
pearl = mat("Reflection", "fff3d9", lit=2)
wood = mat("Oiled walnut", "603121", 0.42, 0, 0.36, scale=7)


def link(o, parent, xyz, rot):
    s.collection.objects.link(o)
    o.parent = parent
    o.location = xyz
    o.rotation_euler = tuple(rad(v) for v in rot)
    return o


zero = (0, 0, 0)


def joint(label, p=None, xyz=zero, rot=zero):
    return link(B.data.objects.new(label, None), p, xyz, rot)


cache = {}


def shape(kind, p, xyz, size, m, rot=zero, bev=0, label=None):
    key = (kind, m, tuple(size) if kind == "box" else None, bev)
    if key not in cache:
        ops = B.ops.mesh
        if kind == "ball":
            ops.primitive_uv_sphere_add(segments=40, ring_count=24)
        if kind == "cyl":
            ops.primitive_cylinder_add(vertices=64)
        if kind == "box":
            ops.primitive_cube_add()
        if kind == "rim":
            ops.primitive_torus_add(
                major_radius=1, minor_radius=bev, major_segments=72, minor_segments=12
            )
        if kind == "cone":
            ops.primitive_cone_add(vertices=32, radius1=1, radius2=0.03)
        o = B.context.object
        mesh = o.data
        if kind == "box":
            for v in mesh.vertices:
                for j in range(3):
                    v.co[j] *= size[j]
        for poly in mesh.polygons:
            poly.use_smooth = kind in ["ball", "rim"] or (
                kind in ["cyl", "cone"] and len(poly.vertices) <= 4
            )
        mesh.materials.append(m)
        cache[key] = mesh
        B.data.objects.remove(o, do_unlink=True)
    ob = link(B.data.objects.new(label or m.name, cache[key]), p, xyz, rot)
    if kind != "box":
        ob.scale = size
    if kind in ["box", "cyl"] and bev:
        mod = ob.modifiers.new("Rolled edge", "BEVEL")
        mod.width = bev
        mod.segments = 3
        mod.harden_normals = True
    return ob


def ball(p, xyz, size, m, rot=zero):
    return shape("ball", p, xyz, size, m, rot)


def box(p, xyz, size, m, bev=0.03, rot=zero):
    return shape("box", p, xyz, size, m, rot, bev)


def cyl(p, xyz, r, h, m, rot=(90, 0, 0), bev=0.045):
    return shape("cyl", p, xyz, (r, r, h), m, rot, bev)


def ring(p, xyz, r, t, m, rot=(90, 0, 0)):
    return shape("rim", p, xyz, (r, r, r), m, rot, t / r)


def curve(p, points, r, m):
    cu = B.data.curves.new(m.name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for v, pt in zip(sp.bezier_points, points):
        v.co = pt
        v.handle_left_type = v.handle_right_type = "AUTO"
    cu.materials.append(m)
    return link(B.data.objects.new(m.name, cu), p, zero, zero)


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(xyz, c, energy, size, target=None):
    l = B.data.lights.new(c, "AREA" if target else "POINT")
    l.energy = energy
    l.color = rgb(c)
    ob = link(B.data.objects.new(c, l), None, xyz, zero)
    if target:
        l.shape = "DISK"
        l.size = size
        aim(ob, target)
    else:
        l.shadow_soft_size = size
    return ob


camera = B.data.cameras.new("Prime")
cam = link(B.data.objects.new("Camera", camera), None, zero, zero)
s.camera = cam
camera.dof.use_dof = True


def shot(loc, target, focus, lens, stop):
    cam.location = loc
    aim(cam, target)
    camera.lens = lens
    camera.dof.aperture_fstop = stop
    camera.dof.focus_distance = (Vector(focus) - cam.location).dot(
        (Vector(target) - cam.location).normalized()
    )
    camera.dof.keyframe_insert("focus_distance")
    keys(cam)


def keys(o):
    o.keyframe_insert("location")
    o.keyframe_insert("rotation_euler")
    o.keyframe_insert("scale")


def ease(t, a, b):
    u = max(0, min(1, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def mix(a, b, t):
    return a + (b - a) * t


import json

plan = json.loads(Path(args[6]).read_text())
random.seed(plan["seed"])
s.cycles.use_animated_seed = False
s.render.image_settings.compression = 3
exec(Path("pass.py").read_text())


def lettering(p, xyz, body, size, m, rot=(90, 0, 0), font="inter/Inter_700Bold"):
    f = B.data.curves.new("etched", "FONT")
    f.font = B.data.fonts.load(
        str(
            Path(os.environ.get("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
            / (font + ".ttf")
        ),
        check_existing=True,
    )
    f.body = body
    f.size = size
    f.align_x = "CENTER"
    f.align_y = "CENTER"
    f.materials.append(m)
    return link(B.data.objects.new("label", f), p, xyz, rot)


def lens(j, u):
    a, b, c, d, f = plan["shots"][j]
    v = 0.28 * u + 0.72 * ease(u, 0, 1)
    pos = Vector(a).lerp(Vector(b), v)
    target = Vector(c).lerp(Vector(d), v)
    cam.location = pos
    aim(cam, target)
    camera.lens = f
    camera.dof.aperture_fstop = 2.5
    camera.dof.focus_distance = (pos - target).length


def show(o, state):
    o.hide_render = not state


exec(
    Path(
        {
            "assembly": "scenegraph.py",
            "field": "field.py",
            "cost": "cost.py",
            "paper": "paper.py",
        }[plan["set"]]
    ).read_text()
)
count = plan["samples"]
frames = range(start, end + 1) if len(args) == 7 else map(int, args[7].split(","))
for i in frames:
    if (out / f"{i:04d}.png").exists():
        continue
    s.frame_set(i)
    j, k = divmod(i, count)
    u = k / (count - 1)
    lens(j, u)
    animate(j, u)
    s.render.filepath = str(out / f"{i:04d}.png")
    now = time.monotonic()
    B.ops.render.render(write_still=True)
    print("TAKE", i, time.monotonic() - now, flush=True)
