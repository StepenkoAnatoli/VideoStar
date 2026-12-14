"""Project each camera target and check socket transitions at delivery cadence."""

import sys, json
from film import camera, pose, np
from geometry import look, project


def verify(p):
    actors = {a["id"]: a for a in p["actors"]}
    for a in actors.values():
        if "attach" in a:
            t = a["attach"][0]
            if np.linalg.norm(pose(a, t)[:3, 3] - pose(a, t - 1e-6)[:3, 3]) > 0.015:
                raise ValueError("attachment jumps")
    count = 0
    for t in np.arange(288) / 24:
        eye, aim, fov = camera(p, t)
        vp = project(fov) @ look(eye, aim)
        who = next(k[1] for k in reversed(p["shots"]) if k[0] <= t)
        visible = False
        for key, a in actors.items():
            m = pose(a, t)
            if not np.isfinite(m).all():
                raise ValueError("bad pose")
            point = vp @ m @ np.array([*a.get("focus", [0, 0, 0]), 1])
            if point[3] > 0 and max(abs(point[:2])) <= point[3] and who in (None, key):
                visible = True
        count += visible
    if count != 288:
        raise ValueError(f"focus point outside frame on {288 - count} samples")
    return count


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(name, verify(json.load(open("scripts.json"))[name]))
