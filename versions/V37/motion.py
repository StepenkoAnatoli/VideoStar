from math import sin, pi
import numpy as np
from scipy.spatial.transform import Rotation
from anatomy import A, B, V, S, unit, axes, rotate, skin, bones


def ease(t, a, b):
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * x * (10 + x * (-15 + 6 * x))


def bump(t, c, d):
    return np.exp(-(((t - c) / d) ** 2))


def acting(t):
    reach = ease(t, 1.95, 3.68)
    lift = ease(t, 4.14, 6.29)
    smile = ease(t, 5.19, 6.69) * (1 - 0.32 * ease(t, 7.02, 7.96))
    release = ease(t, 6.79, 7.9)
    nod = ease(t, 0.94, 2.32)
    yaw = 0.48 - 0.74 * ease(t, 0.81, 2.12) - 0.16 * lift - 0.21 * release
    pitch = (
        0.015 + 0.46 * nod - 0.31 * lift - 0.39 * release + 0.032 * bump(t, 3.86, 0.29)
    )
    tilt = -0.055 + 0.14 * nod - 0.2 * lift + 0.13 * release
    blink = max(
        ease(t, c - 0.11, c) * (1 - ease(t, c, c + 0.17)) for c in [0.89, 2.91, 5.98]
    )
    breath = sin(2 * pi * t / 3.9)
    local = {
        "upperarm01.L": rotate(0.07, 0, -0.47 + 0.031 * breath),
        "spine02": rotate(0.016 * breath + 0.041 * reach - 0.055 * lift, -0.07 * reach),
        "spine01": rotate(
            0.02 * breath, 0.055 - 0.12 * reach + 0.07 * lift, 0.028 * sin(1.6 * t)
        ),
    }
    for k, w in zip(["neck01", "neck02", "neck03", "head"], [0.16, 0.18, 0.19, 0.47]):
        local[k] = rotate(w * pitch, w * yaw, w * tilt)
    for s, side in [(-1, "R"), (1, "L")]:
        local["clavicle." + side] = rotate(
            0, -s * 0.16 * reach if s < 0 else 0, s * (0.03 * breath + 0.055 * lift)
        )
        for k in ["oculi01", "oculi02"]:
            local[k + "." + side] = rotate(
                0, 0, -s * (0.19 * bump(t, 1.42, 0.57) + 0.082 * smile - 0.06 * blink)
            )
        local["orbicularis03." + side] = rotate(
            0.51 * blink + 0.063 * nod - 0.079 * lift
        )
        local["orbicularis04." + side] = rotate(-0.164 * blink - 0.082 * smile)
    local["jaw"] = rotate(0.023 * bump(t, 1.8, 0.69))
    trans = {}

    def solve(k):
        if k in trans:
            return trans[k]
        p = bones[k]["parent"]
        R, d = solve(p) if p else (np.eye(3), np.zeros(3))
        U = absolute[k] if k in absolute else R @ local.get(k, np.eye(3))
        trans[k] = (U, d + (R - U) @ A[k])
        return trans[k]

    def point(k, v):
        r, d = solve(k)
        return r @ v + d

    absolute = {}
    wrist = (
        np.array([-2.48, -4.71, 0.95])
        + reach * np.array([0.87, 2.13, 0.82])
        + lift * np.array([-0.63, 1.02, -0.18])
        + ease(t, 7.06, 8.34) * np.array([-0.23, -0.61, -0.06])
        + np.array(
            [
                -0.26 * sin(pi * reach) - 0.205 * sin(pi * lift),
                0.04 * lift * breath,
                0.27 * sin(pi * reach) + 0.17 * sin(pi * lift),
            ]
        )
    )
    a = A["upperarm01.R"]
    b = A["lowerarm01.R"]
    c = A["wrist.R"]
    shoulder = point("shoulder01.R", a)
    axis = unit(wrist - shoulder)
    dist = np.linalg.norm(wrist - shoulder)
    l = np.linalg.norm(b - a)
    m = np.linalg.norm(c - b)
    assert abs(l - m) < dist < l + m
    pole = np.array([-0.64, -1, -0.44])
    u = (dist**2 + l * l - m * m) / (2 * dist)
    elbow = (
        shoulder + axis * u + np.sqrt(l * l - u * u) * unit(pole - axis * (axis @ pole))
    )
    normal = unit(np.cross(elbow - shoulder, wrist - elbow))
    rest = unit(np.cross(b - a, c - b))
    upper = axes(elbow - shoulder, normal) @ axes(b - a, rest).T
    fore = axes(wrist - elbow, normal) @ axes(c - b, rest).T
    f = A["finger3-1.R"] - c
    thumb = A["finger2-1.R"] - A["finger5-1.R"]
    hand = (
        axes(
            [
                0.49 + 0.24 * reach,
                0.02 + 0.26 * reach + 0.25 * lift,
                0.81 - 0.17 * reach - 0.32 * lift,
            ],
            [-0.04, 1, 0.03],
        )
        @ axes(f, thumb).T
    )
    for k in ["upperarm01.R", "upperarm02.R"]:
        absolute[k] = upper
    # Move axial roll out of the wrist and into the two forearm segments.
    axis = unit(wrist - elbow)
    q = Rotation.from_matrix(hand @ fore.T).as_quat()
    roll = 2 * np.arctan2(q[:3] @ axis, q[3])
    roll = (roll + pi) % (2 * pi) - pi
    for k, fraction in [("lowerarm01.R", 0.28), ("lowerarm02.R", 0.82)]:
        absolute[k] = Rotation.from_rotvec(axis * roll * fraction).as_matrix() @ fore
    absolute["wrist.R"] = hand
    for j in range(1, 4):
        local[f"finger1-{j}.R"] = Rotation.from_rotvec(
            unit(np.cross(f, thumb)) * (-0.34 if j == 1 else -0.21)
        ).as_matrix()
    for i in range(2, 6):
        curl = [0, 0, 0.17 - 0.14 * reach + 0.08 * release, 0.84, 1.01, 1.1][
            i
        ] + 0.075 * sin(t * 2 + i * 0.35)
        for j, w in enumerate([0.58, 0.85, 0.35], 1):
            name = f"finger{i}-{j}.R"
            local[name] = Rotation.from_rotvec(
                unit(thumb) * curl * w
                + unit(np.cross(f, thumb))
                * ([0, 0, -0.06, -0.17, 0.04, 0.16][i] if j == 1 else 0)
            ).as_matrix()
    for k in bones:
        solve(k)
    v = V.copy()
    x, y, z = V.T
    corners = np.exp(
        -(((abs(x) - 0.202) / 0.158) ** 2) - ((y + 0.572) / 0.153) ** 2
    ) * ease_z(z)
    v[:, 1] += smile * (0.089 + 0.008 * np.sign(x)) * corners
    v[:, 0] += smile * 0.063 * np.sign(x) * corners
    cheeks = np.exp(
        -(((abs(x) - 0.33) / 0.183) ** 2) - ((y + 0.278) / 0.136) ** 2
    ) * ease_z(z)
    v[:, 1] += 0.041 * smile * cheeks
    v[:, 2] += 0.022 * smile * cheeks
    v[:, 2] -= smile * 0.019 * corners
    p = S @ skin(v, trans)
    return p, trans, blink, smile


def ease_z(z):
    return np.clip(z * 10, 0, 1)


tip = np.where(np.linalg.norm(V - B["finger2-3.R"], axis=1) < 0.128)[0]


def perch(p):
    return p[1924]
