"""Headless 3D renderer. Every frame has its own geometry transforms and depth pass."""

import os, cv2 as cv, numpy as np, moderngl as gl
from pathlib import Path
from geometry import *

cv.setNumThreads(1)


def environment(c):
    src = cv.imread("assets/studio.hdr", -1)[:, :, ::-1]
    h, w = src.shape[:2]
    d = 256
    v, u = np.mgrid[:d, :d].astype("f") * (2 / (d - 1)) - 1
    a = np.ones_like(u)
    tex = c.texture_cube((d, d), 3, dtype="f2")
    for i, (x, y, z) in enumerate(
        [(a, -v, -u), (-a, -v, u), (u, a, v), (u, -a, -v), (u, -v, a), (-u, -v, -a)]
    ):
        X = (np.arctan2(z, x) / (2 * pi) + 0.5) * w
        Y = (0.5 - np.arcsin(y / np.sqrt(1 + u * u + v * v)) / pi) * h
        hdr = cv.remap(src, X, Y, cv.INTER_LINEAR, borderMode=cv.BORDER_WRAP)
        tex.write(i, np.minimum(12, hdr).astype("f2").tobytes())
    tex.build_mipmaps()
    tex.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR
    return tex


def ease(t, a, b):
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def hit(t, a, w=0.15):
    return np.exp(-(((t - a) / w) ** 2))


def solid(s):
    return scale(s, s, s)


def ball(g, pos, size, col, n=24):
    if np.isscalar(size):
        size = [size] * 3
    g.append((globe(1, n), move(*pos) @ scale(*size), col))


def line(g, a, b, r, c):
    g.append((*rod(a, b, r), c))


def band(g, xyz, r, t, c):
    g.append((ring(r, t, 52), move(*xyz) @ turn(pi / 2, 0), c))


@lru_cache(None)
def cube():
    vs = []
    idx = []
    for a in range(3):
        for s in (-1, 1):
            k = len(vs)
            idx.extend([k, k + 1, k + 2, k, k + 2, k + 3])
            for x, y in [(-1, -1), (-1, 1), (1, 1), (1, -1)]:
                vs.append(np.r_[np.roll([s, x, y], a), np.roll([s, 0, 0], a)])
    return np.array(vs), np.array(idx, dtype="i")


def box(g, p, r, c):
    g.append((cube(), move(*p) @ scale(*r), c))


def curve(g, pts, r, c, n=7):
    pts = np.array(pts)
    tang = np.gradient(pts, axis=0)

    def unit(a):
        return a / np.maximum(1e-9, np.linalg.norm(a, axis=1, keepdims=True))

    right = unit(np.cross(tang, [0, 0, 1]))
    up = unit(np.cross(tang, right))
    a = np.linspace(0, 2 * pi, n + 1)[None, :, None]
    normals = right[:, None] * np.cos(a) + up[:, None] * np.sin(a)
    g.append(
        (
            mesh(
                pts[:, None] + normals * np.broadcast_to(r, (len(pts),))[:, None, None],
                normals,
            ),
            I,
            c,
        )
    )


class Engine:
    def __init__(self, parts, style, w):
        self.w = w
        self.h = w * 16 // 9
        self.c = c = gl.create_standalone_context(backend="egl")
        self.p = p = c.program(
            vertex_shader=Path("surf.vert").read_text(),
            fragment_shader=Path("surf.frag").read_text(),
        )
        self.style = style
        self.parts = []
        self.zpass = z = c.program(
            vertex_shader="#version 330\nin vec3 pos; uniform mat4 model,light; void main(){gl_Position=light*model*vec4(pos,1.);}",
            fragment_shader="#version 330\nvoid main(){}",
        )
        self.depth = c.depth_texture((1536, 1536))
        self.depth.repeat_x = self.depth.repeat_y = False
        self.map = c.framebuffer(depth_attachment=self.depth)
        p["shadow"] = 2
        for geo, fn in parts:
            v, i = bake(geo)
            buf = c.buffer(v)
            ib = c.buffer(i.astype("i"))
            self.parts.append(
                (
                    c.vertex_array(
                        p,
                        [(buf, "3f 3f 3f 3f", "pos", "normal", "pigment", "finish")],
                        ib,
                    ),
                    c.vertex_array(z, [(buf, "3f 36x", "pos")], ib),
                    fn,
                )
            )
        self.env = environment(c)
        self.env.use(0)
        p["env"] = 0
        self.screen = c.texture((2200, 1220), 3)
        self.screen.use(1)
        p["screen"] = 1
        self.out = c.simple_framebuffer((w, self.h), components=3)
        c.enable(gl.DEPTH_TEST)
        p["style"] = style

    def draw(self, t, cam, mouth):
        eye, aim, fov = cam
        samples = [
            (a, b, m.T.astype("f").tobytes())
            for a, b, fn in self.parts
            if (m := fn(t)) is not None
        ]
        if self.style != 1:
            target = np.array([15 if aim[0] > 8 else 0, 0.0, 0.0])
            radius = 4.9 if self.style == 2 else 2.5
            light = np.diag([1 / radius, 1 / radius, -0.095, 1]) @ look(
                target + [-5.88, 3.36, 4.48], target
            )
            light[2, 3] -= 0.77
            for program in [self.p, self.zpass]:
                program["light"].write(light.T.astype("f").tobytes())
            self.map.use()
            self.map.clear(depth=1)
            for _, z, m in samples:
                self.zpass["model"].write(m)
                z.render()
        self.depth.use(2)
        self.out.use()
        self.out.clear(0.018, 0.021, 0.04)
        p = self.p
        p["eye"].value = tuple(eye)
        p["time"] = t
        p["jaw"] = mouth
        p["view"].write(
            (project(fov) @ look(np.array(eye, float), np.array(aim, float)))
            .T.astype("f")
            .tobytes()
        )
        for vao, _, m in samples:
            p["model"].write(m)
            vao.render()
        return (
            np.frombuffer(self.out.read(components=3, alignment=1), np.uint8)
            .reshape(self.h, self.w, 3)[::-1]
            .copy()
        )
