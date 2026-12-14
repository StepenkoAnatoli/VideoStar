import sys, cv2 as cv, moderngl as gl
from math import sin, cos, pi
from pathlib import Path
import numpy as np
from anatomy import S, V, tri, normals, unit, axes
from motion import acting, ease, perch

from surfaces import (
    mesh,
    move,
    scale,
    turn,
    look,
    project,
    globe,
    paint,
    bake,
)
from scipy.interpolate import CubicSpline

cv.setNumThreads(1)


def ball(g, pos, r, col, n=32):
    g.append((globe(1, n), move(*pos) @ scale(*np.broadcast_to(r, 3)), col))


def tube(g, pts, width, col, n=24, res=9):
    p = CubicSpline(np.linspace(0, 1, len(pts)), pts)(np.linspace(0, 1, n))
    z = np.gradient(p, axis=0)
    z /= np.linalg.norm(z, axis=1)[:, None]
    x = np.cross(z, [0, 0, 1])
    x /= np.maximum(1e-7, np.linalg.norm(x, axis=1)[:, None])
    y = np.cross(z, x)
    a = np.linspace(0, 2 * pi, res)[None, :, None]
    d = x[:, None] * np.cos(a) + y[:, None] * np.sin(a)
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(width)), width)
    g.append((mesh(p[:, None] + d * w[:, None, None], d), np.eye(4), col))


def packed(g):
    v, i = bake(g)
    return np.column_stack([v, v[:, :3]]), i


def transformed(batch, r, d):
    a, i = batch
    v = a.copy()
    v[:, :3] = a[:, :3] @ r.T + d
    v[:, 3:6] = a[:, 3:6] @ r.T
    return v, i


gold = paint("ffbc56", 0.78, 0.26)
dark = paint("240f18")
hair = paint("421921", 0.08, 0.39, 3)


def coiffure():
    g = []
    # swept-back waves, individually tapered
    rng = np.random.default_rng(24)
    ball(g, [0, 0.41, -0.739], [0.782, 0.888, 0.988], hair, 84)
    ball(g, [0, 0.02, -1.05], [0.73, 0.8, 0.64], hair, 64)
    ball(g, [-0.08, 1.105, -1.245], [0.61, 0.53, 0.61], hair, 64)
    for j in range(56):
        a = j * 2 * pi / 56
        pts = []
        for u in np.linspace(-1.48, 1.5, 10):
            pts.append(
                [
                    -0.08 + 0.61 * cos(u) * sin(a + 0.9 * u),
                    1.105 + 0.53 * sin(u),
                    -1.245 + 0.61 * cos(u) * cos(a + 0.9 * u),
                ]
            )
        tube(
            g,
            pts,
            [0.008, 0.042, 0.025, 0.006],
            paint(rng.choice(["581f22", "451421", "361321"]), 0.07, 0.4, 3),
        )
    for s in [-1, 1]:
        for j in range(104):
            q = j / 103
            pts = []
            for a in np.linspace(0.02, 2.69, 17):
                b = s * (0.02 + 2.62 * q) - 0.19 + 0.31 * cos(a)
                h = 0.042 + 0.612 * a + 0.13 * q
                pts.append(
                    [
                        0.8 * sin(h) * sin(b),
                        0.41 + 0.916 * cos(h),
                        -0.739 + 1.01 * sin(h) * cos(b),
                    ]
                )
            tube(
                g,
                pts,
                [0.012, 0.031, 0.033, 0.018],
                paint(
                    rng.choice(["431723", "512128", "612126", "35121c"]), 0.07, 0.4, 3
                ),
                32,
            )
        tube(
            g,
            [
                [0.595 * s, 0.59, -0.235],
                [0.708 * s, 0.13, -0.17],
                [0.68 * s, -0.17, -0.23],
                [0.63 * s, -0.53, -0.135],
                [0.65 * s, -0.733, -0.183],
            ],
            [0.02, 0.057, 0.033, 0.014, 0.001],
            hair,
        )
        tube(
            g,
            [
                [0.125 * s, 0.127, 0.277],
                [0.238 * s, 0.178, 0.241],
                [0.359 * s, 0.18, 0.199],
                [0.48 * s, 0.156, 0.131],
                [0.531 * s, 0.114, 0.087],
            ],
            [0.01, 0.028, 0.024, 0.014, 0.002],
            dark,
        )
        ball(g, [s * 0.702, -0.416, -0.345], 0.056, gold)
        tube(
            g,
            [
                [s * 0.702, -0.416, -0.345],
                [s * 0.746, -0.525, -0.32],
                [s * 0.746, -0.64, -0.32],
            ],
            [0.01, 0.009],
            gold,
        )
        ball(
            g,
            [s * 0.746, -0.67, -0.32],
            [0.056, 0.104, 0.056],
            paint("26c5bc", 0.47, 0.2),
        )
    tube(
        g,
        [
            [0.705 * sin(a) + 0.044, 0.835 + 0.055 * cos(a), -0.739 + 0.922 * cos(a)]
            for a in np.linspace(-0.76, 0.76, 12)
        ],
        [0.011, 0.011],
        gold,
    )
    for j in range(9):
        a = (j - 4) * 0.19
        ball(
            g,
            [0.705 * sin(a) + 0.044, 0.835 + 0.055 * cos(a), -0.739 + 0.922 * cos(a)],
            0.043 if j != 4 else 0.078,
            gold,
        )
    for j in range(13):
        a = (j - 6) * 0.159
        ball(
            g,
            [0.61 * sin(a) - 0.065, 0.954 + 0.055 * cos(a), -1.18 + 0.615 * cos(a)],
            0.052,
            gold,
        )
    v, i = packed(g)
    mask = (v[:, 11] == 3) & (v[:, 2] > -0.44)
    v[mask, 2] -= (
        0.24
        * np.clip((0.74 - v[mask, 1]) / 0.55, 0, 1)
        * np.clip((v[mask, 2] + 0.44) / 0.45, 0, 1)
    )
    v[mask, 1] += (
        0.075 * np.cos(5 * v[mask, 0] + 1.7) * np.clip((v[mask, 2] + 0.14) * 3, 0, 1)
    )
    return v, i


hairmesh = coiffure()
rest = S @ V
skinmat = np.broadcast_to(paint("ce8260", 0, 0.49, 1), (len(rest), 6)).copy()


def actor(t, p, tr, blink, smile):
    yield np.column_stack([p, normals(p), skinmat, rest]), tri.ravel()
    R, d = tr["head"]
    yield transformed(hairmesh, R, d)
    eyes = []
    for side in [-1, 1]:
        center = np.array([side * 0.286, 0, 0.002])
        g = []
        ball(g, [0, 0, 0], [0.153, 0.153, 0.153], paint("fff6de", 0, 0.23, 2), 48)
        v, i = packed(g)
        u = ease(t, 0.55, 0.79)
        dest = (1 - u) * np.array([4, 0.21, 4]) + u * (
            butterfly_pos(t, p) + [0, 0.19, 0]
        )
        axis = R.T @ (dest - d) - center
        axis = unit(axis)
        axis[1] = 0.176 * np.tanh((axis[1] + 0.055) / 0.241)
        axis[0] = 0.417 * np.tanh(axis[0] / 0.43)
        axis[2] = np.sqrt(1 - axis[0] ** 2 - axis[1] ** 2)
        aim = axes(axis, [1, 0, 0])
        yield transformed((v, i), R @ aim, R @ center + d)
        points = []
        for x, y, z in [
            (0.153, -0.011, 0.131),
            (0.212, 0.023, 0.153),
            (0.287, 0.038, 0.169),
            (0.362, 0.03, 0.151),
            (0.415, 0.008, 0.126),
            (0.458, 0.03, 0.099),
        ]:
            nearest = np.argmin(np.linalg.norm(rest - [x * side, y, z], axis=1))
            points.append(p[nearest] + R @ np.array([0, 0, 0.006]))
        tube(eyes, points, [0.002, 0.006, 0.01, 0.012, 0.01, 0.001], dark)
    yield packed(eyes)


anchor = perch(acting(3.85)[0])


def butterfly_pos(t, p):
    return (
        (1 - ease(t, 3.44, 3.75)) * anchor
        + ease(t, 3.44, 3.75) * perch(p)
        + np.array([-0.18, 3.45, 0.6]) * ease(t, 6.77, 8.12)
    )


def props(t, p):
    g = []
    c = butterfly_pos(t, p)
    base = move(*c) @ move(0, 0.137, 0) @ turn(-1.04, 0) @ turn(0.34)
    g.append((globe(1, 28), base @ scale(0.027, 0.028, 0.196), paint("562117", 0.55)))
    g.append(
        (globe(1, 24), base @ move(0, 0, 0.156) @ scale(0.039, 0.038, 0.043), gold)
    )
    for s in [-1, 1]:
        a = 0.21 + 0.35 * (1 + sin(5 * t)) + 0.38 * sin(24 * t) * ease(t, 6.46, 6.86)
        for k in range(2):
            u, h = np.meshgrid(np.linspace(0.001, 0.999, 35), np.linspace(-1, 1, 24))
            radius = (0.17 - 0.035 * k) * np.sin(pi * u) ** (0.65 - 0.19 * k)
            z = (0.018 - 0.07 * k) + (0.245 - 0.39 * k) * u + h * radius
            x = u * (0.407 - 0.17 * k) * (1 + 0.016 * np.cos(h * 16) * u)
            y = 0.038 * u * h
            pos = np.stack((s * x, y, z), axis=-1)
            wing = packed(
                [(mesh(pos), base @ turn(a * s, 2), paint("ff9023", 0.4, 0.23, 4))]
            )
            wing[0][:, 12:] = np.stack((u, h, 0 * u + k), axis=-1).reshape(-1, 3)
            yield wing
        tube(
            g,
            [
                c + [0, 0.264, 0.08],
                c + [s * 0.026, 0.333, 0.105],
                c + [s * 0.088, 0.393, 0.137],
            ],
            [0.005, 0.002],
            dark,
        )
        tube(
            g,
            [
                c + [0, 0.066, 0],
                c + [s * 0.036, 0.04, 0.016],
                c + [s * 0.023, -0.006, 0.013],
            ],
            [0.005, 0.004],
            dark,
        )
    yield packed(g)
    flower = []
    center = anchor + [0.165, -0.034, -0.062]
    tube(
        flower,
        [
            center + [0.53, -2.6, 0],
            center + [0.45, -1.3, 0],
            center + [0.16, -0.4, 0.04],
            center,
        ],
        [0.024, 0.015],
        paint("428572"),
    )
    for j in range(12):
        flower.append(
            (
                globe(1, 20),
                move(*center)
                @ turn(2 * pi * j / 12)
                @ turn(0.25, 2)
                @ move(0.139, 0, 0)
                @ scale(0.142, 0.032, 0.051),
                paint("ffb188"),
            )
        )
    ball(flower, center, [0.099, 0.076, 0.099], gold)
    yield packed(flower)


class Cinema:
    def __init__(self, width):
        self.w = width
        self.h = int(width * 1.25)
        c = self.ctx = gl.create_standalone_context(backend="egl")
        self.buf = c.simple_framebuffer((self.w, self.h), components=3)
        self.tex = c.depth_texture((1536, 1536))
        self.shadow = c.framebuffer(depth_attachment=self.tex)
        self.prog = c.program(
            vertex_shader=Path("skin.vert").read_text(),
            fragment_shader=Path("light.frag").read_text(),
        )
        self.depth = c.program(
            vertex_shader="#version 330\nin vec3 pos;uniform mat4 M;void main(){gl_Position=M*vec4(pos,1);}",
            fragment_shader="#version 330\nvoid main(){}",
        )
        self.bg = c.program(
            vertex_shader="#version 330\nout vec2 uv;void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,.9999,1);}",
            fragment_shader=Path("night.frag").read_text(),
        )
        self.quad = c.vertex_array(self.bg, [])

    def shot(self, t, angle=None):
        p, tr, blink, smile = acting(t)
        v = []
        i = []
        o = 0
        for a, b in [*actor(t, p, tr, blink, smile), *props(t, p)]:
            v.append(a)
            i.append(o + b)
            o += len(a)
        c = self.ctx
        c.enable(gl.DEPTH_TEST)
        vb = c.buffer(np.concatenate(v).astype("f"))
        ib = c.buffer(np.concatenate(i).astype("i"))
        lamp = scale(0.22, 0.22, -0.07) @ look([4.0, 5, 5], [0, -1, 0])
        lamp[2, 3] -= 0.6
        self.shadow.use()
        self.shadow.clear(depth=1)
        self.depth["M"].write(lamp.T.astype("f").tobytes())
        va = c.vertex_array(self.depth, [(vb, "3f 48x", "pos")], ib)
        va.render()
        va.release()
        self.buf.use()
        self.buf.clear(depth=1)
        self.bg["time"].value = t
        self.quad.render(vertices=3)
        g = self.prog
        self.tex.use(0)
        a = 0.19 - 0.089 * ease(t, 2, 6) if angle is None else angle
        lift = ease(t, 4, 6.6)
        tgt = np.array(
            [
                -0.06 - 0.29 * ease(t, 0.6, 3) - 0.352 * lift,
                -0.682 - 0.143 * ease(t, 1, 3) + 0.62 * lift,
                0.22,
            ]
        )
        eye = tgt + np.array([sin(a), 0.024, cos(a)]) * (11 - 0.9 * lift)
        proj = project(26.8 - 2.4 * lift)
        proj[0, 0] = 1.25 * proj[1, 1]
        g["M"].write((proj @ look(eye, tgt)).T.astype("f").tobytes())
        g["light"].write(lamp.T.astype("f").tobytes())
        g["eye"].value = tuple(eye)
        g["fire"].value = tuple(butterfly_pos(t, p))
        va = c.vertex_array(
            g, [(vb, "3f 3f 3f 3f 3f", "pos", "normal", "base", "params", "local")], ib
        )
        va.render()
        image = (
            np.frombuffer(self.buf.read(components=3, alignment=1), np.uint8)
            .reshape(self.h, self.w, 3)[::-1, :, ::-1]
            .copy()
        )
        va.release()
        vb.release()
        ib.release()
        return image


if __name__ == "__main__":
    cam = Cinema(int(sys.argv[1]))
    for j, x in enumerate(sys.argv[2:]):
        cv.imwrite(f"/tmp/c{j}.jpg", cam.shot(*map(float, x.split(","))))
