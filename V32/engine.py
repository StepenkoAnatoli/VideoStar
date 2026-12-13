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
    colors = {
        "forest": ([9, 23, 61], [90, 168, 207]),
        "garden": ([71, 138, 148], [255, 198, 121]),
        "dome": ([8, 9, 40], [84, 51, 111]),
    }
    a, b = colors[plan["setting"]]
    return np.broadcast_to(np.linspace(b, a, h, dtype="u1")[:, None], (h, w, 3)).copy()


def matdata(x):
    return x.T.astype("f").tobytes()


class Engine:
    def __init__(self, plan, parts, width=1080, scenery=0):
        w, h = width, width * 16 // 9
        self.size = w, h
        self.ember = plan.get("ember", False)
        self.brighten = bool(plan.get("brighten"))
        self.setting = plan["setting"]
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
        self.skins = []
        self.scenery = scenery

        for items, action in parts:
            if hasattr(items, "mesh"):
                buf = c.buffer(items.verts)
                indices = items.index
                self.skins.append((buf, items))
            else:
                vert, indices = bake(items)
                buf = c.buffer(vert)
            ib = c.buffer(indices)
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

        for buf, skin in self.skins:
            buf.write(skin.mesh(t))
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
        p["ambient"].value = {"garden": 0.76, "forest": 0.41, "dome": 0.52}[
            self.setting
        ]
        p["feet"].value = tuple(self.feet(t))
        p["fog"].value = {
            "forest": (0.09, 0.19, 0.32),
            "garden": (0.34, 0.35, 0.14),
            "dome": (0.06, 0.035, 0.125),
        }[self.setting]
        p["eye"].value = tuple(eye)
        p["source"].value = source
        p["glow"].value = glow
        p["kindle"].value = (
            min(1.0, max(0.0, (glow - 0.035) / 0.216)) if self.brighten else -1.0
        )
        for j, ((vao, _, _), m) in enumerate(zip(self.parts, transforms)):
            if j == self.scenery and j:
                # Focus pass on already rendered scenery. Preserve the depth buffer.
                image = np.frombuffer(
                    self.out.read(components=3, alignment=1), np.uint8
                ).reshape(self.size[1], self.size[0], 3)
                small = cv.resize(image, (270, 480), interpolation=cv.INTER_AREA)
                self.tex.write(
                    cv.resize(cv.GaussianBlur(small, (9, 9), 2.1), self.size).tobytes(),
                    alignment=1,
                )
            p["model"].write(m)
            vao.render()
        return np.frombuffer(
            self.out.read(components=3, alignment=1), np.uint8
        ).reshape(self.size[1], self.size[0], 3)[::-1]
