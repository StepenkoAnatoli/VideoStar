import numpy as np
from pathlib import Path
from functools import lru_cache


@lru_cache(None)
def face():
    v = []
    f = []
    g = {}
    name = ""
    for l in Path("human/3dobjs/base.obj").read_text().splitlines():
        if l.startswith("v "):
            v.append([float(x) for x in l.split()[1:]])
        if l.startswith("g "):
            name = l.split()[1]
        if l.startswith("f "):
            a = [int(x.split("/")[0]) - 1 for x in l.split()[1:]]
            g.setdefault(name, set()).update(a)
            if name == "body":
                for j in range(2, len(a)):
                    f.append([a[0], a[j - 1], a[j]])
    v = np.array(v)
    for fn, w in [("caucasian-male-young", 0.6), ("african-male-young", 0.4)]:
        a = np.loadtxt("human/targets/macrodetails/" + fn + ".target")
        v[a[:, 0].astype(int)] += w * a[:, 1:]
    center = v[list(g["joint-l-eye"] | g["joint-r-eye"])].mean(0)
    v -= center
    f = np.array(f)
    f = f[v[f, 1].max(axis=1) > -1.95]
    return v, f, g


if __name__ == "__main__":
    v, f, g = face()
    print(v[list(g["joint-l-eye"])].mean(0), v[f].min((0, 1)), v[f].max((0, 1)))
    a = v[np.unique(f)]
    for y in np.arange(-1.4, 1.31, 0.1):
        b = a[abs(a[:, 1] - y) < 0.05]
        if len(b):
            print(round(y, 2), b.min(0).round(2), b.max(0).round(2))
