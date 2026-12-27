"""A long coat made by program around any MPFB human: rings lofted round the body, sleeves round the arms,
a standing collar, skinned to the rig, with the skirt left free for cloth simulation.  No modelled asset."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, kdtree

ARM = ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftFinger", "RightFinger", "LThumb", "RThumb")


def _hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 5))))
    if len(pts) < 3:
        return np.array(pts)
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def _radial(hull, c, angles):
    """Distance from c to the hull along each angle."""
    out = np.zeros(len(angles))
    a = hull - c; b = np.roll(a, -1, axis=0)
    for i, th in enumerate(angles):
        d = np.array([math.cos(th), math.sin(th)])
        e = b - a
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        ok = np.abs(den) > 1e-12
        t = np.where(ok, (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / np.where(ok, den, 1), -1)
        u = np.where(ok, (a[:, 0] * d[1] - a[:, 1] * d[0]) / np.where(ok, den, 1), -1)
        hit = t[(t > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)]
        out[i] = hit.max() if len(hit) else 0.0
    return out


def body_data(body, rig):
    """World positions, bone weights and an arm mask for the real (non-helper) body vertices."""
    me = body.data; mw = body.matrix_world
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    co = np.array([mw @ Vector(c) for c in co])
    names = [g.name for g in body.vertex_groups]
    bones = {b.name for b in rig.data.bones}
    gi_body = body.vertex_groups["body"].index
    W = [dict() for _ in range(n)]; real = np.zeros(n, bool); arm = np.zeros(n)
    for v in me.vertices:
        for g in v.groups:
            nm = names[g.group]
            if g.group == gi_body and g.weight > 0:
                real[v.index] = True
            if nm in bones and g.weight > 0:
                W[v.index][nm] = g.weight
                if nm.startswith(ARM):
                    arm[v.index] += g.weight
    return co, W, real, arm > 0.5


def make_coat(body, rig, hem=None, cols=64, ease=0.034, flare=0.13, collar=0.04, hang=0.94, name="Coat"):
    co, W, real, arm = body_data(body, rig)
    B = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}
    z_neck = B["Neck1"][0].z + 0.005
    z_sh = B["LeftArm"][0].z
    z_waist = B["Spine"][0].z if "Spine" in B else z_sh - 0.32
    z_hip = B["LeftUpLeg"][0].z
    z_knee = B["LeftLeg"][0].z
    z_hem = hem if hem is not None else z_knee - 0.10
    torso = co[real & ~arm]
    zs = list(np.arange(z_neck, z_hem - 1e-6, -0.03)) + [z_hem]
    th0 = -math.pi / 2                                   # the front (-Y)
    lap = math.radians(14)                               # the left front lies over the right
    ang = np.linspace(th0 - lap, th0 + 2 * math.pi + lap, cols)
    rings = []
    for z in zs:
        sl = torso[np.abs(torso[:, 2] - z) < 0.03][:, :2]
        if len(sl) < 8:
            sl = torso[np.abs(torso[:, 2] - z) < 0.06][:, :2]
        h = _hull(sl); c = np.array([0.0, (h[:, 1].min() + h[:, 1].max()) / 2])
        r = _radial(h, c, ang)
        below = max(0.0, (z_waist - z) / max(1e-6, z_waist - z_hem))
        off = ease + flare * below ** 1.15
        if z < z_hip:                                    # under the hips the skirt rounds out between the legs
            m = r.mean(); r = r * (1 - 0.35 * below) + m * 0.35 * below
        rings.append((z, c, r + off))
    R = np.array([r for _, _, r in rings])
    i_sh = int(np.argmin([abs(z - (z_sh - 0.06)) for z, _, _ in rings]))
    for i in range(i_sh + 1, len(R)):                    # cloth hangs from the shoulders and chest: it does not hug the waist
        R[i] = np.maximum(R[i], R[i - 1] * hang if rings[i][0] > z_hip else R[i - 1] * 0.995)
    for _ in range(2):                                    # smooth down the length
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    over = np.linspace(0, 1, cols); R += np.where(over > 1 - lap / (2 * math.pi + 2 * lap) * 2, 0.007, 0.0)[None, :]

    bm = bmesh.new()
    pin_layer = {}
    detail = {}                                          # 1 on the belt, the front edges, the hem, the cuffs and the collar edge
    grid = []
    for (z, c, _), r in zip(rings, R):
        row = []
        for th, rr in zip(ang, r):
            v = bm.verts.new((c[0] + rr * math.cos(th), c[1] + rr * math.sin(th), z))
            row.append(v)
            k = (z - (z_hip + 0.02)) / max(1e-6, (z_waist - 0.03) - (z_hip + 0.02))
            pin_layer[v] = min(1.0, max(0.0, k)) ** 1.5
            j = len(row) - 1
            detail[v] = 1.0 if (abs(z - (z_waist - 0.04)) < 0.032 or j <= 1 or j >= cols - 2 or z <= z_hem + 0.02) else 0.0
        grid.append(row)
    for i in range(len(grid) - 1):
        for j in range(cols - 1):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    # collar: stands up from the top ring and leans out, open at the throat
    top = grid[0]; (z0, c0, _), r0 = rings[0], R[0]
    prev = top
    for k in range(1, 4):
        f = k / 3
        row = []
        for th, rr, v0 in zip(ang, r0, top):
            lean = 0.004 + 0.016 * f ** 1.3
            front = 0.5 + 0.5 * math.cos(th - th0)       # higher behind the neck, lower at the throat
            v = bm.verts.new((c0[0] + (rr + lean) * math.cos(th), c0[1] + (rr + lean) * math.sin(th), z0 + collar * f * (1 - 0.45 * front)))
            row.append(v); pin_layer[v] = 1.0; detail[v] = 1.0 if k == 3 else 0.0
        for j in range(cols - 1):
            bm.faces.new((prev[j + 1], prev[j], row[j], row[j + 1]))
        prev = row
    # sleeves
    arm_pts = co[real & arm]
    for side, sx in ((".L", 1), (".R", -1)):
        n_ = "Left" if side == ".L" else "Right"; S, E, Wp = B[n_ + "Arm"][0], B[n_ + "ForeArm"][0], B[n_ + "Hand"][0]
        path = [S + (S - E).normalized() * 0.05, S, E, Wp - (Wp - E).normalized() * 0.015]
        stations = []
        for a, b, n in ((path[0], path[1], 2), (path[1], path[2], 8), (path[2], path[3], 8)):
            for i in range(n):
                stations.append(a.lerp(b, i / n))
        stations.append(path[3])
        sc = 20; sang = np.linspace(0, 2 * math.pi, sc, endpoint=False)
        rows, radii = [], []
        for si, P in enumerate(stations):
            d = (stations[min(si + 1, len(stations) - 1)] - stations[max(si - 1, 0)]).normalized()
            u = d.cross(Vector((0, 1, 0))).normalized(); w = d.cross(u).normalized()
            rel = arm_pts - np.array(P)
            along = rel @ np.array(d)
            near = rel[np.abs(along) < 0.03]
            if len(near) >= 8:
                p2 = np.stack([near @ np.array(u), near @ np.array(w)], 1)
                p2 = p2[np.hypot(p2[:, 0], p2[:, 1]) < 0.11]
                h = _hull(p2); r = _radial(h, np.zeros(2), sang) if len(h) >= 3 else np.full(sc, 0.05)
            else:
                r = None
            radii.append(r); rows.append((P, u, w))
        known = [r for r in radii if r is not None]
        for i, r in enumerate(radii):
            if r is None:
                radii[i] = known[0] * 1.12
        rad = np.array(radii) + 0.020
        rad = np.maximum(rad, 0.050)
        rad[1:-1] = (rad[:-2] + 2 * rad[1:-1] + rad[2:]) / 4
        rad[-3:] *= np.array([1.03, 1.07, 1.10])[:, None]   # the cuff opens a little
        prevrow = None
        for ri, ((P, u, w), r) in enumerate(zip(rows, rad)):
            row = []
            for th, rr in zip(sang, r):
                v = bm.verts.new(P + u * (rr * math.cos(th)) + w * (rr * math.sin(th))); row.append(v); pin_layer[v] = 1.0
                detail[v] = 1.0 if ri >= len(rows) - 2 else 0.0
            if prevrow:
                for j in range(sc):
                    bm.faces.new((prevrow[j], prevrow[(j + 1) % sc], row[(j + 1) % sc], row[j]))
            prevrow = row
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); 
    bm.verts.index_update()
    pins = [pin_layer[v] for v in bm.verts]; marks = [detail.get(v, 0.0) for v in bm.verts]
    bm.to_mesh(me); bm.free()
    att = me.color_attributes.new("detail", "FLOAT_COLOR", "POINT")
    att.data.foreach_set("color", [c for m in marks for c in (m, m, m, 1.0)])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True

    # skin: copy bone weights from the nearest body vertices (torso verts for the body of the coat)
    idx_t = np.where(real & ~arm)[0]; idx_a = np.where(real)[0]
    kt = kdtree.KDTree(len(idx_t)); [kt.insert(co[i], int(i)) for i in idx_t]; kt.balance()
    ka = kdtree.KDTree(len(idx_a)); [ka.insert(co[i], int(i)) for i in idx_a]; ka.balance()
    n_body = len(grid) * cols + 3 * cols
    groups = {}
    for v in me.vertices:
        p = Vector(v.co)
        is_body = v.index < n_body
        if is_body and p.z < z_hip:
            p = Vector((p.x * 0.6, p.y * 0.6, z_hip + 0.02))
        acc = {}
        for (_, i, d) in (kt if is_body else ka).find_n(p, 6):
            k = 1.0 / (d + 0.01) ** 2
            for b, wgt in W[i].items():
                if is_body and b.startswith(ARM):
                    continue
                acc[b] = acc.get(b, 0) + wgt * k
        tot = sum(acc.values()) or 1.0
        for b, wgt in acc.items():
            if wgt / tot > 0.02:
                if b not in groups:
                    groups[b] = ob.vertex_groups.new(name=b)
                groups[b].add([v.index], wgt / tot, "REPLACE")
    pg = ob.vertex_groups.new(name="pin")
    for i, w in enumerate(pins):
        pg.add([i], w, "REPLACE")
    ob.parent = rig
    md = ob.modifiers.new("Armature", "ARMATURE"); md.object = rig
    return ob, {"z_waist": z_waist, "z_hip": z_hip, "z_hem": z_hem, "z_neck": z_neck}


def finish_coat(ob, thickness=0.004, subdiv=1):
    md = ob.modifiers.new("Thick", "SOLIDIFY"); md.thickness = thickness; md.offset = 1
    md = ob.modifiers.new("Smooth", "SUBSURF"); md.levels = 0; md.render_levels = subdiv


def add_cloth(ob, colliders, quality=6):
    """The skirt of the coat as cloth, pinned at and above the belt.  Call before finish_coat."""
    for c in colliders:
        if not any(m.type == "COLLISION" for m in c.modifiers):
            m = c.modifiers.new("Collide", "COLLISION")
        c.collision.thickness_outer = 0.012; c.collision.cloth_friction = 8
    md = ob.modifiers.new("Cloth", "CLOTH"); s = md.settings
    s.quality = quality; s.mass = 0.35; s.air_damping = 1.2
    s.tension_stiffness = 18; s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = 1.2
    s.tension_damping = 6; s.compression_damping = 6; s.shear_damping = 6; s.bending_damping = 0.6
    s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    md.collision_settings.use_collision = True; md.collision_settings.distance_min = 0.012
    md.collision_settings.use_self_collision = False
    return md
