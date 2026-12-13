"""Named bone trees, unit-weight rigid meshes, and knee/elbow blends."""

from film import *


def export(name):
    p = json.loads(Path("scripts.json").read_text())[name]
    p["seed"] = 340
    cues = json.load(open(Path("work", name, "timing.json")))
    cast = [Actor(p, i, cues) for i in range(2 if p["prop"] == "ice" else 1)]
    parts = []
    dict(egg=egg, ice=ice, mouse=mouse)[p["prop"]](parts, cast[0], cues, p)
    rest = {}
    parents = {}
    links = {}
    meshes = []
    callbacks = []
    data = {}
    for i, r in enumerate(cast):
        prefix = "AB"[i] + "."
        rel = dict(r.rest)
        parent = dict(r.parents)
        for side in [-1, 1]:
            leg = "leg" + str(side)
            knee = "knee" + str(side)
            foot = "boot" + str(side)
            rel[leg] = move(side * 0.162, 0, 0)
            rel[knee] = rel[foot] = move(0, -0.211, 0)
            parent[knee] = leg
            parent[foot] = knee
        # Parent-first ordering also keeps the Blender edit-bone pass simple.
        for label in r.pose(0):
            key = prefix + label
            par = parent[label]
            parents[key] = prefix + par if par else ""
            links[key] = (r, label, par, np.linalg.inv(rel[label]))
            rest[key] = rest.get(parents[key], I) @ rel[label]
            group = r.nodes.get(label)
            if group:
                v, idx = bake(group)
                meshes.append((v, idx, key, "", None))
        for skin in r.skins:
            a, b = ("arm", "elbow") if skin.arm else ("leg", "knee")
            meshes.append(
                (
                    skin.verts,
                    skin.index,
                    prefix + a + str(skin.side),
                    prefix + b + str(skin.side),
                    skin.weight.ravel(),
                )
            )
    for group, fn in stage(p) + parts + snow(p):
        v, idx = bake(group)
        meshes.append((v, idx, "", "", None))
        callbacks.append(fn)
    for j, (v, idx, a, b, w) in enumerate(meshes):
        data["v" + str(j)] = v
        data["i" + str(j)] = idx.reshape(-1, 3)
        if b:
            data["w" + str(j)] = w
    frames = []
    cameras = []
    for f in range(288):
        t = f / 24
        row = []
        for r, label, par, inv in links.values():
            pose = r.pose(t)
            row.append(inv @ np.linalg.inv(pose.get(par, I)) @ pose[label])
        frames.append(row + [fn(t) for fn in callbacks])
        eye, aim, angle = camera(p, t)
        cameras.append([*eye, *aim, angle])
    np.savez(
        name + ".npz",
        names=list(rest),
        parents=list(parents.values()),
        rest=list(rest.values()),
        bindings=[m[2:4] for m in meshes],
        motion=frames,
        cameras=cameras,
        **data,
    )


if __name__ == "__main__":
    export(sys.argv[1])
