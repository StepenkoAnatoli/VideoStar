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
        "reef": ([31, 175, 195], [5, 18, 64]),
        "marsh": ([83, 178, 185], [255, 223, 155]),
        "rooftop": ([51, 27, 92], [255, 139, 77]),
    }
    a, b = colors[plan["place"]]
    return np.broadcast_to(np.linspace(b, a, h, dtype="u1")[:, None], (h, w, 3)).copy()


def matdata(x):
    return x.T.astype("f").tobytes()


class Engine:
    def __init__(self, plan, parts, width=1080, scenery=0):
        w, h = width, width * 16 // 9
        self.size = w, h
        self.setting = plan["place"]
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
        p["ambient"].value, p["fog"].value, p["mode"].value = {
            "reef": (0.59, (0.02, 0.27, 0.43), 0.0),
            "rooftop": (0.61, (0.54, 0.19, 0.24), 1.0),
            "marsh": (0.81, (0.32, 0.57, 0.37), 2.0),
        }[self.setting]
        p["eye"].value = tuple(eye)
        p["source"].value = tuple(source)
        p["glow"].value = glow
        p["time"].value = t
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
