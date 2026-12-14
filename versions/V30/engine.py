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


def backdrop(plan, w, h):
    rng = np.random.default_rng(plan["seed"])
    y, x = np.ogrid[0:h, 0:w]
    x = x / w
    y = y / h
    b = {
        "bloom": [22, 61, 68],
        "gauge": [35, 63, 95],
        "pendulum": [106, 40, 29],
        "assembly": plan.get("background", [36, 55, 73]),
    }[plan["kind"]]
    p = 0.14 + 0.94 * np.exp(-3 * (y - 0.52) ** 2 - 3 * (x - 0.7) ** 2)
    img = p[:, :, None] * np.array(b)
    for j in range(29):
        cx, cy = rng.uniform(-0.15, 1.15), rng.uniform(0.11, 0.78)
        a = np.exp(
            -(
                (
                    ((x - cx) ** 2 + ((y - cy) * 1.778) ** 2)
                    / rng.uniform(0.00018, 0.013)
                )
                ** 2
            )
        )
        img += a[:, :, None] * np.array([255, 176, 93]) * rng.uniform(0.01, 0.3)
    return np.ascontiguousarray(
        np.clip(img + rng.normal(0, 0.77, (h, w, 1)), 0, 255).astype("u1")[::-1]
    )


def matdata(x):
    return x.T.astype("f").tobytes()


class Engine:
    def __init__(self, plan, parts, width=1080):
        w, h = width, width * 16 // 9
        self.size = w, h
        self.c = c = gl.create_standalone_context(backend="egl")
        self.p = p = c.program(
            vertex_shader=Path("surf.vert").read_text(),
            fragment_shader=Path("surf.frag").read_text(),
        )
        self.depth = q = c.program(
            vertex_shader="#version 330\nin vec3 pos; uniform mat4 model,light; void main(){gl_Position=light*model*vec4(pos,1.);}",
            fragment_shader="#version 330\nvoid main(){}",
        )
        self.parts = []
        self.dynamic = []
        for items, action in parts:
            update = None
            if callable(items[0][0]):
                build, m, base, rim = items[0]

                def update(t, build=build, m=m, base=base, rim=rim):
                    a, b = build(t)
                    return bake([(a, m, base), (b, m, rim)])[0]

                a, b = build(0)
                items = [(a, m, base), (b, m, rim)]
            vert, indices = bake(items)
            buf = c.buffer(vert)
            ib = c.buffer(indices)
            if update:
                self.dynamic.append((buf, update))
            self.parts.append(
                (
                    c.vertex_array(
                        p,
                        [(buf, "3f 3f 3f 3f", "pos", "normal", "pigment", "finish")],
                        ib,
                    ),
                    c.vertex_array(q, [(buf, "3f 36x", "pos")], ib),
                    action,
                )
            )
        light = np.diag([0.325, 0.325, -0.1, 1]) @ look(
            np.array([-3.0, 5.0, 2.7]), np.array([0.0, 1.0, 0.0])
        )
        light[2, 3] -= 0.72
        for prog in (p, q):
            prog["light"].write(matdata(light))
        self.env = environment(c)
        self.env.use(0)
        p["env"] = 0
        wood = cv.imread("assets/wood.jpg")
        self.wood = c.texture(wood.shape[1::-1], 3, wood[:, :, ::-1].tobytes())
        self.wood.build_mipmaps()
        self.wood.use(1)
        p["timber"] = 1
        self.maps = []
        p["baseRGB"] = 3
        p["surfaceMR"] = 4
        if plan.get("asset"):
            from assembly import imported

            for i, img in enumerate(imported(plan["asset"])[2:]):
                tex = c.texture(img.size, 3, img.transpose(1).tobytes(), alignment=1)
                tex.build_mipmaps()
                tex.use(3 + i)
                self.maps.append(tex)
        self.sm = c.depth_texture((1024, 1024))
        self.sm.repeat_x = self.sm.repeat_y = False
        self.shad = c.framebuffer(depth_attachment=self.sm)
        p["shadow"] = 2
        self.tex = c.texture((w, h), 3)
        self.out = c.framebuffer([self.tex], c.depth_renderbuffer((w, h)))
        self.sky = backdrop(plan, w, h).tobytes()
        c.enable(gl.DEPTH_TEST)

    def draw(self, t, cam, source, glow):
        eye, aim, fov = cam
        eye = np.asarray(eye, dtype=float)
        for buf, fn in self.dynamic:
            buf.write(fn(t))
        transforms = [matdata(f(t)) for _, _, f in self.parts]
        p = self.p
        self.shad.use()
        self.shad.clear(depth=1)
        for (_, vao, _), m in zip(self.parts, transforms):
            self.depth["model"].write(m)
            vao.render()
        self.out.use()
        self.out.clear(depth=1)
        self.tex.write(self.sky, alignment=1)
        self.sm.use(2)
        p["view"].write(matdata(project(fov) @ look(eye, np.array(aim, dtype=float))))
        p["ambient"].value = 0.31 + 0.34 * glow if glow > 0 else 0.84
        p["eye"].value = tuple(eye)
        p["source"].value = source
        p["glow"].value = glow
        for (vao, _, _), m in zip(self.parts, transforms):
            p["model"].write(m)
            vao.render()
        return np.frombuffer(
            self.out.read(components=3, alignment=1), np.uint8
        ).reshape(self.size[1], self.size[0], 3)[::-1]
