"""Export one lamp pose and camera for an independent Cycles lighting test."""

import json, numpy as np
from pathlib import Path
from shot import camera
from sets import subject
from geometry import bake


def export(t=16.5):
    plan = json.loads(Path("scripts.json").read_text())["FirstLight"]
    parts, source, lux = subject(plan)
    all_items = []
    for group, pose in parts:
        for mesh, m, col in group:
            all_items.append((mesh, pose(t) @ m, col))
    v, i = bake(all_items)
    eye, target, fov = camera(plan, t)
    np.savez(
        "hero.npz",
        verts=v,
        faces=i.reshape(-1, 3),
        eye=eye,
        target=target,
        fov=fov,
        glow=lux(t),
        source=source,
    )


if __name__ == "__main__":
    export()
