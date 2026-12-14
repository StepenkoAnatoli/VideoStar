"""Bake each rigid link and a local action for a Blender armature."""

from film import *


def export(name):
    p = json.load(open("scripts.json"))[name]
    r = Rig(p)
    parts = r.scene() + stage(p)
    names = list(r.nodes)
    data = {}
    rest = {}
    for k, parent in r.parents.items():
        rest[k] = rest.get(parent, I) @ r.rest[k]
    for j, (group, fn) in enumerate(parts):
        v, i = bake(group)
        data[f"v{j}"] = v
        data[f"i{j}"] = i.reshape(-1, 3)
    matrices = []
    cameras = []
    for f in range(288):
        t = f / 24
        world = r.pose(t)
        row = []
        for k, parent in r.parents.items():
            row.append(
                np.linalg.inv(r.rest[k])
                @ np.linalg.inv(world.get(parent, I))
                @ world[k]
            )
        row.extend(fn(t) for g, fn in parts[len(names) :])
        matrices.append(row)
        eye, target, angle = camera(p, t)
        cameras.append([*eye, *target, angle])
    np.savez(
        name + ".npz",
        names=names,
        ember=p.get("ember", False),
        parents=[x or "" for x in r.parents.values()],
        rest=list(rest.values()),
        motion=matrices,
        cameras=cameras,
        **data,
    )


if __name__ == "__main__":
    export(sys.argv[1])
