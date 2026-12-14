"""Build parented rigid rigs from the same sampled local transforms as the preview."""

from film import *


def export(name):
    p = json.load(open("scripts.json"))[name]
    bg, fg = stage(p)
    names = []
    parents = []
    bindings = []
    callbacks = []
    data = {}

    def mesh(g, binding):
        j = len(bindings)
        v, idx = bake(g)
        data[f"v{j}"] = v
        data[f"i{j}"] = idx.reshape(-1, 3)
        bindings.append((binding, ""))

    for a in p["actors"]:
        root = a["id"]
        names.append(root)
        parents.append("")
        callbacks.append(lambda t, a=a: pose(a, t))
        for i, (g, fn) in enumerate(build(a)):
            label = f"{root}.{i:02}"
            names.append(label)
            parents.append(root)
            mesh(g, label)
            callbacks.append(lambda t, a=a, fn=fn: np.linalg.inv(pose(a, t)) @ fn(t))
    for g, fn in bg + fg:
        mesh(g, "")
        callbacks.append(fn)
    frames = []
    cameras = []
    for t in np.arange(288) / 24:
        frames.append([fn(t) for fn in callbacks])
        eye, aim, angle = camera(p, t)
        cameras.append([*eye, *aim, angle])
    np.savez(
        name + ".npz",
        names=names,
        parents=parents,
        rest=[I] * len(names),
        bindings=bindings,
        motion=frames,
        cameras=cameras,
        **data,
    )


if __name__ == "__main__":
    export(sys.argv[1])
