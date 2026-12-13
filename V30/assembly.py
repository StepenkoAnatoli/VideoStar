"""Declarative set builder for new product designs with nested movement and radial arrays."""

from pathlib import Path
from geometry import *
import re


@lru_cache(maxsize=3)
def imported(name):
    import trimesh

    if not re.fullmatch("[A-Za-z0-9_-]+[.]glb", name):
        raise ValueError("use a local GLB in assets")
    scene = trimesh.load_scene(Path("assets") / name)
    meshes = scene.dump()
    if len(meshes) != 1:
        raise ValueError("use a single flattened mesh with one UV atlas")
    m = meshes[0]
    vis = m.visual
    if getattr(vis, "uv", None) is None:
        raise ValueError("GLB needs UV coordinates")
    a = vis.material
    if getattr(a, "baseColorTexture", None) is None:
        raise ValueError("GLB needs a base color texture")
    rgb = a.baseColorTexture.convert("RGB")
    mr = getattr(a, "metallicRoughnessTexture", None)
    if mr is None:
        from PIL import Image

        mr = Image.new("RGB", (1, 1), (0, 120, 32))
    v = m.vertices.copy()
    v -= m.bounds.mean(0)
    v /= m.extents[1]
    attr = np.column_stack((vis.uv, np.tile([0, 0, 0, -5], (len(v), 1))))
    return (
        (np.column_stack((v, m.vertex_normals)), m.faces.astype("i").flatten()),
        attr,
        rgb,
        mr.convert("RGB"),
    )


def movement(keys, t):
    if len(keys) == 1:
        return np.array(keys[0][1])
    for (start, a), (end, b) in zip(keys, keys[1:]):
        u = max(0, min(1, (t - start) / (end - start)))
        if t <= end:
            break
    return np.array(a) + (np.array(b) - a) * u * u * (3 - 2 * u)


def rotation(deg):
    a, b, c = np.radians(deg)
    return turn(b) @ turn(a, 0) @ turn(c, 2)


def build(p):
    parts = []
    frames = {}
    for rec in p["objects"]:
        kind = rec["shape"]
        copies = rec.get("copies", 1)
        if not 1 <= copies <= 100:
            raise ValueError("array size")
        if rec["id"] in frames:
            raise ValueError("duplicate component")
        parent = frames[rec["parent"]] if rec.get("parent") else lambda t: I
        pos = rec.get("position", [[0, [0, 0, 0]]])
        rot = rec.get("rotation", [[0, [0, 0, 0]]])
        for keys in (pos, rot):
            if (
                not keys
                or any(len(v) != 3 for _, v in keys)
                or any(b[0] <= a[0] for a, b in zip(keys, keys[1:]))
            ):
                raise ValueError("invalid track")
        radius = rec.get("radius", 0)
        for k in range(copies):
            phase = turn(k * 2 * pi / copies) @ move(0, 0, radius)

            def action(
                t,
                parent=parent,
                phase=phase,
                pos=pos,
                rot=rot,
                delay=k * rec.get("delay", 0),
            ):
                return (
                    parent(t)
                    @ phase
                    @ move(*movement(pos, t - delay))
                    @ rotation(movement(rot, t - delay))
                )

            if copies == 1:
                frames[rec["id"]] = action
            if kind == "group":
                continue
            if kind == "asset":
                model, attr, *_ = imported(p["asset"])
            else:
                model = {
                    "orb": globe,
                    "lathe": profile,
                    "disc": cylinder,
                    "hoop": ring,
                }[kind](*rec["dimensions"])
                attr = paint(*p["palette"][rec["material"]])
            parts.append(([(model, scale(*rec.get("scale", [1, 1, 1])), attr)], action))
    return parts, (0, 1, 0), lambda t: 0
