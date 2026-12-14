from world import *
from acting import Actor, walk
from engine import Engine
import json, sys, subprocess as sp, time
from PIL import Image
from pathlib import Path


def camera(p, t):
    z = walk(p, 0, t)[0][2]
    if "shots" in p:
        times = [0, 2.85, 5.55, 7.9, 12]
        j = int(np.searchsorted(times[1:-1], t, side="right"))
        u = (t - times[j]) / (times[j + 1] - times[j])
        u = 0.41 * u + 0.59 * ease(u, 0, 1)
        a, b = p["shots"][j]
        x, y, dx, dy, dz, f = np.array(a) * (1 - u) + np.array(b) * u
        target = [x, y, z if j in [0, 3] else 0]
        return np.array(target) + [dx, dy, dz], target, f
    if t < 2.85:
        a = ease(t, 0.01, 2.82)
        x = -0.71 + 0.29 * a
        target = [x, 1.27 + 0.15 * a, z]
        o = [0.05 + 0.6 * a, 0.31, 5.34 - 0.97 * a]
        fov = 49
    elif t < 5.55:
        u = ease(t, 2.85, 5.55)
        target = [0.595 - 0.06 * u, 1.48 - 0.06 * u, 0]
        o = [-1.52 + 0.55 * u, 0.19, 2.59 + 0.51 * u]
        fov = 45
    elif t < 7.9:
        u = ease(t, 5.55, 7.9)
        target = [-0.515 + 0.115 * u, 1.48 - 0.136 * u, 0]
        o = [1.08 + 0.32 * u, 0.18, 2.72 + 0.74 * u]
        fov = 46
    else:
        u = ease(t, 7.9, 12)
        target = [0, 1.35 + 0.32 * u * (p["prop"] == "star"), z]
        o = [-0.39 + 0.85 * u, 0.76 - 0.61 * u, 5.47 + 0.75 * u]
        fov = 52
    if p["prop"] == "flower":
        if t < 2.85:
            o = [-0.53 + 0.51 * a, 0.78, 5.48 - 0.74 * a]
        elif t < 5.55:
            o = [-1.1, 0.07 + 0.36 * u, 2.74 + 0.58 * u]
        elif t < 7.9:
            o = [1.31 - 0.39 * u, 0.73 - 0.39 * u, 3.33 - 0.39 * u]
        else:
            o = [0.44 - 0.89 * u, 0.79 + 0.95 * u, 5.48]
            target[1] = 1.3
    if p["prop"] == "star":
        if t < 2.85:
            o = [0.32, 0.11, 5.12 - 0.46 * a]
        elif t < 5.55:
            o = [-1.12 - 0.36 * u, 0.07, 3.01]
        elif t < 7.9:
            o = [1.44, 0.49, 3.41 - 0.35 * u]
        else:
            o = [0.26 - 0.38 * u, 0.31 - 1.1 * u, 5.19 + 0.98 * u]
            target[1] = 1.28 + 0.51 * u
    return np.array(target) + o, target, fov


class Duet:
    def __init__(self, p, cues):
        self.p = p
        self.cast = [Actor(p, i, cues) for i in range(2)]

    def grip(self, i, t):
        return self.cast[i].pose(t)["paw" + str(1 - 2 * i)][:3, 3]

    def center(self, t):
        a = self.grip(0, t)
        b = self.grip(1, t)
        x = a + np.array([0.158, 0.048, 0.083])
        if self.p["prop"] == "star":
            u = ease(t, 7.95, 11.88)
            return (x + [0.103, 0.033, 0.045]) * (1 - u) + np.array(
                [0.28 * sin(t * 3), 3.28, 0.5]
            ) * u
        return x + ((a + b) * 0.5 + np.array([0, 0.027, 0.075]) - x) * ease(
            t, 4.1, 5.27
        )

    def parts(self):
        parts = []
        g = []
        kind = self.p["prop"]
        warm = mat("ffae40", 0.21, 0, 3.5)
        if kind == "star":
            for i in range(5):
                g.append(
                    (
                        profile(
                            [(0.123, 0), (0.09, 0.056), (0.011, 0.225), (0.002, 0.231)],
                            16,
                        ),
                        turn(i * pi / 2.5, 2) @ scale(1, 1, 0.55),
                        warm,
                    )
                )
            ball(g, (0, 0, 0), 0.109, warm)
            parts.append((g, lambda t: move(*self.center(t)) @ turn(t * 0.75, 2)))
            return parts
        if kind == "lantern":
            for y in [-0.263, 0.096]:
                disk(g, (0, y, 0), 0.184, 0.056, leather)
                hoop(g, (0, y, 0), 0.177, 0.014, gold)
            for x in [-0.133, 0.133]:
                for z in [-0.09, 0.09]:
                    bar(g, (x, -0.241, z), (x, 0.101, z), 0.015, gold)
            ball(g, (0, -0.07, 0), (0.102, 0.166, 0.102), warm)
            disk(g, (0, 0.137, 0), 0.123, 0.039, gold)
            hoop(g, (0, 0.23, 0), 0.087, 0.014, gold, pi / 2)
        else:
            g.append(
                (
                    profile(
                        [
                            (0.001, -0.205),
                            (0.132, -0.205),
                            (0.182, 0.022),
                            (0.164, 0.038),
                            (0.001, 0.022),
                        ]
                    ),
                    I,
                    mat("b44635"),
                )
            )
            hoop(g, (0, 0.025, 0), 0.18, 0.021, gold)
            stem = []
            bar(stem, (0, 0, 0), (0, 0.365, 0), 0.019, mat("309328"))
            for s in [-1, 1]:
                ball(
                    stem,
                    (s * 0.087, 0.191, 0),
                    (0.12, 0.043, 0.061),
                    mat("7ec72f"),
                    s * 0.48,
                )
            for i in range(9):
                a = i * 2 * pi / 9
                ball(
                    stem,
                    (0.162 * cos(a), 0.419 + 0.162 * sin(a), 0.033),
                    (0.153, 0.083, 0.068),
                    mat("ff6a86", 0.64, 0, 0.45),
                    a,
                )
            ball(stem, (0, 0.42, 0.081), 0.123, warm)

            def grow(t):
                u = 0.061 + 0.94 * ease(t, 7.7, 9.54)
                return (
                    move(*self.center(t)) @ turn(0.12 * sin(4 * t), 2) @ scale(u, u, u)
                )

            parts.append((stem, grow))
        parts.append((g, lambda t: move(*self.center(t))))
        for i in [0, 1]:

            def handle(t, i=i):
                a = self.grip(i, t)
                b = self.center(t)
                amt = 1 if i == 0 else ease(t, 4.38, 5.1)
                vec = a - b
                return (
                    move(*b)
                    @ turn(np.arctan2(vec[0], vec[2]))
                    @ turn(-np.arctan2(vec[1], np.linalg.norm(vec[::2])), 0)
                    @ scale(1, 1, max(0.001, np.linalg.norm(vec) * amt))
                )

            parts.append(([(*rod((0, 0, 0), (0, 0, 1), 0.026), gold)], handle))
        return parts


def run(name, proof):
    p = json.loads(Path("scripts.json").read_text())[name]
    unit = Duet(p, json.loads(Path("work", name, "timing.json").read_text()))
    bg = stage(p)
    e = Engine(
        p,
        bg + sum([r.parts() for r in unit.cast], []) + unit.parts() + snow(p),
        360 if proof else 1080,
        len(bg),
    )
    e.feet = lambda t: np.concatenate([walk(p, i, t)[0][::2] for i in [0, 1]])

    def frame(i):
        t = i / 24
        glow = {
            "lantern": 0.144,
            "flower": 0.012 + 0.069 * ease(t, 7.78, 9.6),
            "star": 0.106,
        }[p["prop"]]
        if p.get("brighten"):
            glow = 0.032 + 0.237 * ease(t, 4.6, 5.96) + 0.017 * sin(t * 7)
        return e.draw(t, camera(p, t), tuple(unit.center(t)), glow)

    if proof:
        grid = Image.new("RGB", (800, 3 * 355))
        for k, i in enumerate([0, 34, 65, 76, 109, 135, 158, 183, 192, 224, 251, 283]):
            grid.paste(
                Image.fromarray(frame(i)).resize((200, 355)),
                (k % 4 * 200, k // 4 * 355),
            )
        grid.save(name + ".jpg", quality=94)
        return
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-framerate",
        "24",
        "-i",
        "-",
        "-i",
        f"work/{name}/mix.wav",
        "-filter_threads",
        "2",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        name + "-V32.mp4",
    ]
    start = time.monotonic()
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for i in range(288):
            proc.stdin.write(frame(i).tobytes())
            if i % 24 == 23:
                print(i + 1, round(time.monotonic() - start, 2), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(name)


if __name__ == "__main__":
    run(sys.argv[1], "--proof" in sys.argv)
