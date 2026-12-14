"""Relight the original pose. Run with Blender after hero.py."""

import bpy, numpy as np, math
from mathutils import Vector
from pathlib import Path


def xyz(v):
    return Vector((float(v[0]), -float(v[2]), float(v[1])))


bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 24
s.cycles.use_denoising = False
s.cycles.max_bounces = 4
s.render.resolution_x = 1080
s.render.resolution_y = 1920
s.render.resolution_percentage = 100
data = np.load("hero.npz")
v, i = data["verts"], data["faces"]
mesh = bpy.data.meshes.new("Dawn")
mesh.from_pydata([xyz(row) for row in v], [], i.tolist())
obj = bpy.data.objects.new("Porcelain and brass", mesh)
s.collection.objects.link(obj)
colors, idx = np.unique(v[i[:, 0], 6:], axis=0, return_inverse=True)
for r, g, b, m, rough, e in colors:
    mat = bpy.data.materials.new("Porcelain" if e == 3.5 else "Surface")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    p = nodes.get("Principled BSDF").inputs
    p["Base Color"].default_value = (r, g, b, 1)
    p["Metallic"].default_value = m
    p["Roughness"].default_value = rough
    if e < 0:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(Path("assets/wood.jpg").resolve()))
        tc = nodes.new("ShaderNodeTexCoord")
        mat.node_tree.links.new(tc.outputs["Generated"], tex.inputs[0])
        mat.node_tree.links.new(tex.outputs[0], p["Base Color"])
    if e > 3:
        p["Emission Color"].default_value = (1, 0.47, 0.13, 1)
        p["Emission Strength"].default_value = 12 if e > 4 else 0.045
    mesh.materials.append(mat)
mesh.polygons.foreach_set("material_index", idx.astype("i").ravel())
mesh.polygons.foreach_set("use_smooth", np.ones(len(i), dtype=bool))
mesh.normals_split_custom_set_from_vertices([xyz(row[3:6]) for row in v])
s.world = bpy.data.worlds.new("Softbox")
s.world.use_nodes = True
n = s.world.node_tree.nodes
env = n.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(str(Path("assets/studio.hdr").resolve()))
s.world.node_tree.links.new(env.outputs[0], n["Background"].inputs[0])
n["Background"].inputs[1].default_value = 0.28
target = xyz(data["target"])
for pos, power, radius, color in [
    ((-3, -2, 5), 230, 3, (1, 0.74, 0.46)),
    ((1, 3, 3), 150, 2, (0.58, 0.82, 1)),
]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    a = bpy.context.object
    a.rotation_euler = (target - a.location).to_track_quat("-Z", "Y").to_euler()
    a.data.energy = power
    a.data.size = radius
    a.data.color = color
bpy.ops.object.camera_add(location=xyz(data["eye"]))
s.camera = c = bpy.context.object
c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
c.data.sensor_fit = "VERTICAL"
c.data.lens = c.data.sensor_height / (
    2 * math.tan(math.radians(float(data["fov"])) / 2)
)
s.render.filepath = str(Path("Dawn-Cycles.png").resolve())
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(Path("Dawn.blend").resolve()))
bpy.ops.render.render(write_still=True)
