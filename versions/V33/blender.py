"""Reconstruct a 24 fps shot, including editable bones and camera, inside Blender."""

import bpy, sys, numpy as np, math
from mathutils import Matrix, Vector
from pathlib import Path

name = sys.argv[sys.argv.index("--") + 1]
data = np.load(name + ".npz")
names = data["names"].tolist()
motion = data["motion"]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 6
s.cycles.use_denoising = False
s.render.fps = 24
s.frame_end = 288
s.render.resolution_x = 1080
s.render.resolution_y = 1920
s.render.resolution_percentage = 100
s.world = bpy.data.worlds.new("Sky")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.063,
    0.129,
    0.24,
    1,
)
rot = Matrix.Rotation(math.pi / 2, 4, "X")


def add(label, block):
    obj = bpy.data.objects.new(label, block)
    s.collection.objects.link(obj)
    return obj


rig = add(name, bpy.data.armatures.new("Performer"))
rig.matrix_world = rot
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
bones = rig.data.edit_bones
for label, parent, x in zip(names, data["parents"].tolist(), data["rest"]):
    b = bones.new(label)
    b.head = Vector(x[:3, 3])
    b.tail = b.head + Vector((0, 0.12, 0))
    if parent:
        b.parent = bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
materials = {}


def material(key):
    if key in materials:
        return materials[key]
    r, g, b, m, rough, e = key
    mat = bpy.data.materials.new("Pigment")
    mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF").inputs
    p["Base Color"].default_value = (r, g, b, 1)
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = m
    if e > 0:
        p["Emission Color"].default_value = (r, g, b, 1)
        p["Emission Strength"].default_value = e
    materials[key] = mat
    return mat


def animate(obj, frames):
    obj.rotation_mode = "QUATERNION"
    prev = None
    for f, x in enumerate(frames):
        pos, q, sc = x.decompose()
        if prev is not None:
            q.make_compatible(prev)
        prev = q.copy()
        obj.location = pos
        obj.rotation_quaternion = q
        obj.scale = sc
        for k in ["location", "rotation_quaternion", "scale"]:
            obj.keyframe_insert(data_path=k, frame=f + 1)


for j, label in enumerate(names):
    animate(rig.pose.bones[label], map(Matrix, motion[:, j]))
stage_index = len(names)
for j, (binding, secondary) in enumerate(data["bindings"].tolist()):
    v = data[f"v{j}"]
    i = data[f"i{j}"]
    mesh = bpy.data.meshes.new("Surface")
    label = binding or f"Stage {j}"
    obj = add(label, mesh)
    if binding:
        v[:, :3] += data["rest"][names.index(binding), :3, 3]
    # Match triangle winding to authored normals on each primitive.
    a, b, c = v[i[:, 0], :3], v[i[:, 1], :3], v[i[:, 2], :3]
    flip = (np.cross(b - a, c - a) * v[i, 3:6].mean(1)).sum(1) < 0
    i[flip] = i[flip, ::-1]
    mesh.from_pydata(v[:, :3].tolist(), [], i.tolist())
    colors, idx = np.unique(v[i[:, 0], 6:], axis=0, return_inverse=True)
    for c in colors:
        mesh.materials.append(material(tuple(c)))
    mesh.polygons.foreach_set("material_index", idx.astype("i").ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(i), dtype=bool))
    mesh.normals_split_custom_set_from_vertices(v[:, 3:6].tolist())
    if binding:
        obj.matrix_world = rot
        primary = obj.vertex_groups.new(name=binding)
        if secondary:
            other = obj.vertex_groups.new(name=secondary)
            for index, w in enumerate(data["w" + str(j)]):
                primary.add([index], float(1 - w), "REPLACE")
                other.add([index], float(w), "REPLACE")
        else:
            primary.add(list(range(len(v))), 1, "REPLACE")
        obj.modifiers.new("Pose", "ARMATURE").object = rig
    else:
        animate(obj, [rot @ Matrix(x) for x in motion[:, stage_index]])
        stage_index += 1
assert stage_index == motion.shape[1]
cam = s.camera = add("Portrait", bpy.data.cameras.new("Lens"))
cam.data.sensor_fit = "VERTICAL"
keys = []
for f, row in enumerate(data["cameras"]):
    eye = rot @ Vector(row[:3])
    aim = rot @ Vector(row[3:6])
    keys.append(
        Matrix.Translation(eye)
        @ (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    )
    cam.data.lens = cam.data.sensor_height / (2 * math.tan(math.radians(row[6]) / 2))
    cam.data.keyframe_insert(data_path="lens", frame=f + 1)
animate(cam, keys)
for pos, power, size, color in [
    ((-3, -4, 5), 480, 4, (1, 0.73, 0.52)),
    ((2, 2, 4), 640, 3, (0.51, 0.72, 1)),
    ((2, -3, 1.8), 90, 2, (0.86, 0.73, 0.77)),
]:
    a = add("Key", bpy.data.lights.new("Source", "AREA"))
    a.location = pos
    a.rotation_euler = (
        (Vector((0, 0, 1.25)) - a.location).to_track_quat("-Z", "Y").to_euler()
    )
    a.data.energy = power
    a.data.color = color
    a.data.size = size
for f in [1, 85, 121, 195, 287]:
    s.frame_set(f)
    for j, k in enumerate(names):
        parent = rig.pose.bones[k].parent
        base = (
            parent.matrix @ parent.bone.matrix_local.inverted()
            if parent
            else Matrix.Identity(4)
        )
        expected = base @ Matrix(data["rest"][j]) @ Matrix(motion[f - 1, j])
        assert (
            np.max(abs(np.array(expected) - np.array(rig.pose.bones[k].matrix))) < 1e-4
        ), k
s.frame_set(185)
s.render.filepath = "//" + name + "-Cycles.png"
bpy.ops.wm.save_as_mainfile(filepath=str(Path(name + ".blend").resolve()))
if "--still" in sys.argv:
    bpy.ops.render.render(write_still=True)
