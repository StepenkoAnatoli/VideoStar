import numpy as np, json
from pathlib import Path
from scipy.spatial.transform import Rotation
from scipy.sparse import csr_matrix

D = Path("data")
vs = []
faces = []
for l in (D / "3dobjs/base.obj").read_text().splitlines():
    if l.startswith("v "):
        vs.append(list(map(float, l.split()[1:])))
    if l.startswith("g "):
        group = l.split()[1]
    if l.startswith("f ") and group == "body":
        faces.append([int(x.split("/")[0]) - 1 for x in l.split()[1:]])
V = np.array(vs)
for name, w in [("african", 0.34), ("asian", 0.23), ("caucasian", 0.43)]:
    a = np.loadtxt(D / f"targets/macrodetails/{name}-female-young.target")
    V[a[:, 0].astype(int)] += w * a[:, 1:]
rig = json.loads((D / "rigs/default.mhskel").read_text())
weights = json.loads((D / "rigs/default_weights.mhw").read_text())["weights"]
bones = rig["bones"]
J = {k: V[j].mean(0) for k, j in rig["joints"].items()}
origin = 0.5 * (J["eye.L____head"] + J["eye.R____head"])
V -= origin
A = {k: J[v["head"]] - origin for k, v in bones.items()}
B = {k: J[v["tail"]] - origin for k, v in bones.items()}


def unit(v):
    return np.asarray(v) / np.linalg.norm(v)


def axes(f, side):
    z = unit(f)
    y = unit(np.cross(z, side))
    return np.array([np.cross(y, z), y, z]).T


def rotate(x=0, y=0, z=0):
    return Rotation.from_euler("xyz", [x, y, z]).as_matrix()


N = max(map(max, faces)) + 1
V = V[:N]
keys = list(bones)
W = np.zeros((N, len(keys)))
for i, k in enumerate(keys):
    for j, w in weights.get(k, []):
        if j < N:
            W[j, i] = w
assert W.sum(1).min() > 0.95
W = csr_matrix(W / W.sum(1, keepdims=True))


def skin(v, transforms):
    # Dual quaternion skinning, with signs matched along the bone hierarchy.
    q = Rotation.from_matrix(np.array([transforms[k][0] for k in keys])).as_quat()
    done = set()

    def align(k):
        if k in done:
            return
        p = bones[k]["parent"]
        if p:
            align(p)
            if q[keys.index(p)] @ q[keys.index(k)] < 0:
                q[keys.index(k)] *= -1
        done.add(k)

    for k in keys:
        align(k)
    t = np.array([transforms[k][1] for k in keys])
    d = 0.5 * np.column_stack(
        [t * q[:, 3:] + np.cross(t, q[:, :3]), -(t * q[:, :3]).sum(1)]
    )
    a = W @ q
    b = W @ d
    norm = np.linalg.norm(a, axis=1, keepdims=True)
    a /= norm
    b /= norm
    r, s = a[:, :3], a[:, 3:]
    return v + 2 * (
        np.cross(r, np.cross(r, v) + s * v)
        + s * b[:, :3]
        - b[:, 3:] * r
        + np.cross(r, b[:, :3])
    )


def subdivision(f):
    # Catmull-Clark sparse stencils, including open boundaries
    f = np.asarray(f)
    n = f.max() + 1
    m = len(f)
    pairs = np.stack([f, np.roll(f, -1, axis=1)], axis=2).reshape(-1, 2)
    e, idx = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True)
    idx = idx.reshape(f.shape)
    h = len(e)

    def avg(cols, size):
        u = cols.ravel()
        return csr_matrix(
            (
                np.full(u.size, 1 / cols.shape[1]),
                (np.repeat(np.arange(len(cols)), cols.shape[1]), u),
            ),
            shape=(len(cols), size),
        )

    def norm(x):
        return x.multiply((1 / np.maximum(1, x.sum(1).A1))[:, None])

    from scipy.sparse import eye, vstack, diags

    F = avg(f, n)
    E = avg(e, n)
    T = avg(idx, h).T * 4
    boundary = T.sum(1).A1 == 1
    mid = diags(0.5 + 0.5 * boundary) @ E + diags(0.5 - 0.5 * boundary) @ norm(T) @ F
    k = np.maximum(1, (E.T * 2).sum(1).A1)
    old = diags(1 / k) @ (norm(F.T * 4) @ F + 2 * norm(E.T * 2) @ E + diags(k - 3))
    edges = E.tocsr()[boundary]
    b = edges.sum(0).A1 > 0
    old = diags((~b).astype(float)) @ old + diags(b.astype(float)) @ (
        0.5 * eye(n) + 0.5 * norm(edges.T * 2) @ edges
    )
    faces2 = np.stack(
        [
            f,
            n + idx,
            np.broadcast_to(n + h + np.arange(m)[:, None], f.shape),
            n + np.roll(idx, 1, axis=1),
        ],
        axis=2,
    ).reshape(-1, 4)
    return vstack([old, mid, F]).tocsr(), faces2


S, Q = subdivision(faces)
tri = Q[:, [0, 1, 2, 0, 2, 3]].astype("i").reshape(-1, 3)


def normals(p):
    a, b, c = p[tri].transpose(1, 0, 2)
    d = np.cross(b - a, c - a)
    r = np.column_stack(
        [np.bincount(tri.ravel(), np.repeat(v, 3), minlength=len(p)) for v in d.T]
    )
    return r / np.maximum(1e-10, np.linalg.norm(r, axis=1, keepdims=True))
