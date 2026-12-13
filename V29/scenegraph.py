"""Data-driven prop and lighting assembly. Executed inside the Blender stage."""

materials = {name: mat(name, **spec) for name, spec in plan["materials"].items()}
nodes = {}
tracks = []
for rec in plan["objects"]:
    p = nodes.get(rec.get("parent"))
    pt = rec.get("at", zero)
    rot = rec.get("rotate", zero)
    kind = rec["kind"]
    m = materials.get(rec.get("material"))
    dim = rec.get("size")
    if kind == "joint":
        obj = joint(rec["id"], p, pt, rot)
    elif kind == "glb":
        obj = joint(rec["id"], p, pt, rot)
        obj.scale = tuple(rec.get("size", [1, 1, 1]))
        before = set(B.data.objects)
        B.ops.import_scene.gltf(filepath=str(Path(rec["asset"]).resolve()))
        additions = set(B.data.objects) - before
        if not any(o.type == "MESH" for o in additions):
            raise ValueError("empty product asset")
        for asset in additions:
            if asset.type in {"CAMERA", "LIGHT"}:
                asset.hide_render = True
            if asset.parent is None:
                asset.parent = obj
        s.camera = cam
    elif kind == "box":
        obj = box(p, pt, dim, m, rec.get("bevel", 0.03), rot)
    elif kind == "ring":
        obj = ring(p, pt, *dim, m, rot)
    elif kind == "cylinder":
        obj = cyl(p, pt, *dim, m, rot)
    elif kind == "sphere":
        obj = ball(p, pt, dim, m, rot)
    elif kind == "label":
        obj = lettering(p, pt, rec["text"], dim, m, rot)
    elif kind == "line":
        obj = curve(p, rec["points"], dim, m)
    elif kind == "light":
        obj = light(pt, rec["color"], rec["energy"], dim, rec.get("aim"))
        obj.parent = p
    else:
        raise ValueError(kind)
    nodes[rec["id"]] = obj
    for prop, knots in rec.get("motion", {}).items():
        tracks.append((obj, prop, knots))


def animate(j, u):
    seconds = (j + u) * 4
    for obj, prop, knots in tracks:
        for (t0, v0), (t1, v1) in zip(knots, knots[1:]):
            value = Vector(v0).lerp(Vector(v1), ease(seconds, t0, t1))
            if seconds <= t1:
                break
        if prop == "rotate":
            obj.rotation_euler = tuple(rad(x) for x in value)
        elif prop == "at":
            obj.location = value
        else:
            obj.scale = value
