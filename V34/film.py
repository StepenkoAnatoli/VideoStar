from world import *
from acting import Actor, walk, speech
from engine import Engine
import json, sys, subprocess as sp, time
from PIL import Image
from pathlib import Path


def iso(x):
    return scale(x, x, x)


def pet(parts, base, cues, mouse=False):
    g = []
    fur = mat("a29bc5" if mouse else "ffbf22")
    ball(g, (0, 0, 0), (0.223, 0.207, 0.214), fur)
    ball(g, (0, -0.19, 0), (0.166, 0.178, 0.148), fur)
    if mouse:
        ball(g, (0, -0.056, 0.193), (0.113, 0.079, 0.06), ivory)
        ball(g, (0, -0.035, 0.249), 0.039, mat("ff7077"))
        for s in [-1, 1]:
            ball(g, (0.166 * s, 0.159, 0), 0.121, fur)
            ball(g, (0.166 * s, 0.159, 0.048), 0.09, mat("ff998c"))
            for j in [-1, 1]:
                bar(
                    g,
                    (0.055 * s, -0.056, 0.237),
                    (0.258 * s, -0.042 + j * 0.045, 0.21),
                    0.004,
                    ink,
                )
    else:
        for j in range(3):
            ball(
                g,
                ((j - 1) * 0.041, 0.191, 0.012),
                (0.03, 0.085, 0.038),
                mat("ff7938"),
                0.42 * (1 - j),
            )
        ball(g, (0, -0.033, 0.219), (0.077, 0.032, 0.075), mat("fb6610"))
    for s in [-1, 1]:
        ball(g, (0.123 * s, -0.064, 0.168), (0.045, 0.025, 0.016), mat("f57659"))
        eyes = []
        ball(eyes, (0, 0, 0), (0.038, 0.05, 0.033), ink)
        ball(eyes, (-0.011, 0.019, 0.028), 0.012, white)
        parts.append(
            (
                eyes,
                lambda t, s=s: base(t)
                @ move(0.089 * s, 0.019, 0.192)
                @ scale(1, 1 - 0.95 * pulse(t, 8.73, 0.065), 1),
            )
        )
        wing = []
        ball(wing, (0, -0.067, 0), (0.062, 0.137, 0.063), fur)
        parts.append(
            (
                wing,
                lambda t, s=s: base(t)
                @ move(0.164 * s, -0.129, 0)
                @ turn(s * (0.52 + 0.59 * (1 + sin(18 * t)) * pulse(t, 7.52, 0.8)), 2),
            )
        )
    parts.append((g, base))
    jaw = []
    ball(jaw, (0, 0, 0), (0.056, 0.017, 0.044), ink if mouse else mat("fa5611"))
    parts.append(
        (
            jaw,
            lambda t: base(t)
            @ move(
                0, -(0.104 if mouse else 0.062) - 0.044 * speech(cues, 1, t)[1], 0.241
            )
            @ scale(1, 0.35 + speech(cues, 1, t)[1], 1),
        )
    )


def cap_height(t):
    # ballistic cap falls onto the chick, then rebounds with restitution .32
    u = max(0, t - 6.28)
    floor = 0.439
    speed = 3.46
    landing = (speed + np.sqrt(speed**2 - 19.62 * floor)) / 9.81
    if u < landing:
        return speed * u - 4.905 * u * u
    u -= landing
    v = (9.81 * landing - speed) * 0.32
    for _ in range(3):
        if u < 2 * v / 9.81:
            return floor + v * u - 4.905 * u * u
        u -= 2 * v / 9.81
        v *= 0.32
    return floor


def egg(parts, actor, cues, p):
    rev = p.get("revision", False)
    g = []
    disk(g, (0, 0.59, 1.05), 1.15, 0.127, mat("ab7345", 0.71, 0, -1))
    hoop(g, (0, 0.604, 1.05), 1.148, 0.018, gold)
    disk(g, (0.28, 0.68, 0.94), 0.49, 0.048, mat("247b83", 0.17))
    hoop(g, (0.28, 0.712, 0.94), 0.464, 0.015, gold)
    disk(g, (0.28, 0.762, 0.94), 0.174, 0.117, gold)
    ball(g, (0.28, 0.814, 0.94), (0.243, 0.121, 0.243), mat("df4326", 0.21))
    hoop(g, (0.28, 0.858, 0.94), 0.233, 0.019, gold)
    parts.append((g, lambda t: I))
    spoon = []
    bar(spoon, (0, 0, 0), (0, 0.51, 0), 0.021, gold)
    ball(spoon, (0, 0.575, 0), (0.084, 0.134, 0.031), mat("ffcf80", 0.19, 0.83))
    parts.append(
        (
            spoon,
            lambda t: move(*actor.pose(t)["paw1"][:3, 3])
            @ turn(-0.34 + 0.52 * ease(t, 2.24, 2.63), 2),
        )
    )
    if rev:
        toast = []
        for j, c in enumerate(["b44813", "ffbb53"]):
            for x in range(-5, 6):
                x = x * (0.022 - 0.003 * j)
                ball(
                    toast,
                    (x, 0, j * 0.019),
                    (0.055, 0.14 - j * 0.019, 0.038),
                    mat(c),
                    n=18,
                )
            ball(
                toast,
                (0, 0.108, 0.018 * j),
                (0.198 - 0.018 * j, 0.087 - 0.013 * j, 0.041),
                mat(c),
            )
        ball(toast, (0, 0.036, 0.066), (0.065, 0.047, 0.013), mat("fff3a3"), 0.35)
        parts.append(
            (
                toast,
                lambda t: move(*actor.pose(t)["paw1"][:3, 3])
                @ move(0.04, 0.124, 0.087)
                @ turn(0.15 * sin(t * 5), 2)
                @ iso(0.001 + ease(t, 8.65, 9.08)),
            )
        )
        # Retire spoon below table level
        g, f = parts[1]
        parts[1] = (
            g,
            lambda t: f(t)
            @ turn(1.72 * ease(t, 4.41, 5.24), 2)
            @ iso(1 - 0.999 * ease(t, 5.29, 5.65)),
        )

    def wob(t):
        return sum(
            pulse(t, k, 0.081)
            for k in (
                [0.15, 0.39, 2.85, 3.08, 5.36, 5.6, 6.08]
                if rev
                else [2.32, 2.57, 5.36, 5.6, 6.08]
            )
        )

    def shell(t):
        return (
            move(0.28, 0.874 + 0.038 * wob(t), 0.94)
            @ turn(0.14 * wob(t) * sin(32 * t), 2)
            @ move(0, 0.19, 0)
        )

    for s in [-1, 1]:
        pts = [
            (0.269 * cos(a) * (1 - 0.16 * sin(a)), 0.341 * sin(a))
            for a in np.linspace(0, s * 1.57, 26)
        ]
        g = [(profile(pts, 52), I, mat("fff0cf", 0.53))]
        for j in range(10):
            a = j * pi / 5
            ball(g, (0.265 * sin(a), s * 0.039, 0.265 * cos(a)), 0.012, mat("b66530"))

        def split(t, s=s):
            if s < 0:
                return shell(t)
            u = max(0, t - 6.28)
            if rev:
                return (
                    shell(t)
                    @ move(0, cap_height(t), 0)
                    @ turn(-0.18 * ease(t, 6.5, 6.88) + 0.18 * pulse(t, 6.84, 0.08), 2)
                )
            return (
                shell(t) @ move(0.64 * u, 3.51 * u - 4.905 * u * u, 0) @ turn(-u * 6, 2)
            )

        parts.append((g, split))

    def chick(t):
        u = ease(t, 6.26, 6.89)
        return (
            move(
                0.28,
                0.99 + 0.37 * u + 0.068 * pulse(t, 6.82, 0.145) + 0.012 * sin(8 * t),
                0.94,
            )
            @ turn(-0.48 + 0.33 * pulse(t, 7.6, 0.72))
            @ turn(0.14 * sin(5 * t), 2)
            @ iso(0.01 + 0.99 * u)
        )

    pet(parts, chick, cues)
    return lambda t: ((0.34, 1.46, 1.37), 0.048 + 0.058 * ease(t, 6.3, 6.9))


def ice(parts, actor, cues, p):
    g = []
    disk(g, (0, 0.009, 2.36), 1.99, 0.018, mat("76c5e4", 0.16, 0.32))
    parts.append((g, lambda t: I))
    w = []
    ball(w, (0, 0, 0), 0.173, mat("ca2136", 0.26, 0.27))
    hoop(w, (0, 0.128, 0), 0.122, 0.016, gold)

    def drop(t):
        u = max(0, t - 5.65)
        a = actor.pose(min(5.65, t))["paw1"][:3, 3] + [0.076, 0.015, 0.164]
        return move(*(a + [0.23 * u, -4.905 * u * u, 1.18 * u])) @ turn(5 * u, 0)

    parts.append((w, drop))
    hole = []
    disk(hole, (0, 0, 0), 0.415, 0.024, mat("061c34", 0.13))
    for j in range(11):
        a = j * 2.4
        bar(
            hole,
            (0.32 * cos(a), 0, 0.32 * sin(a)),
            (0.68 * cos(a), 0, 0.68 * sin(a)),
            0.009,
            ink,
        )
        ball(
            hole, (0.412 * cos(a), 0.005, 0.412 * sin(a)), (0.083, 0.029, 0.067), ivory
        )
    parts.append(
        (hole, lambda t: move(0, 0.038, 1.09) @ iso(0.001 + ease(t, 6.06, 6.23)))
    )
    for j in range(24):
        b = []
        ball(b, (0, 0, 0), (0.031, 0.065, 0.031), mat("9aeeff", 0.17, 0, 0.48), j)

        def jet(t, j=j):
            u = t - 6.08 - 0.006 * j
            return move(
                u * cos(j * 2.4),
                0.04 + (2.1 + j % 6 * 0.33) * u - 4.905 * u * u,
                1.09 + u * sin(j * 2.4),
            ) @ iso(0.001 + ease(u, 0, 0.04))

        parts.append((b, jet))
    return lambda t: ((0, 0.36, 1.07), 0.022 + 0.28 * pulse(t, 6.16, 0.22))


def mouse(parts, actor, cues, p):
    g = []
    ball(g, (0.49, 1.65, -1.21), (4.62, 4.62, 0.072), mat("f99345", 0.6, 0, 1.04))
    disk(g, (0.41, 0.29, 0.58), 0.828, 0.58, mat("8b5632", 0.71, 0, -1))
    hoop(g, (0.41, 0.553, 0.58), 0.821, 0.023, gold)
    disk(g, (0.104, 0.675, 0.819), 0.182, 0.18, mat("ffad14"))
    for a in range(9):
        ball(
            g,
            (
                0.104 + 0.178 * sin(a),
                0.681 + 0.028 * cos(2 * a),
                0.819 + 0.178 * cos(a),
            ),
            0.027,
            mat("a54d10"),
        )
    parts.append((g, lambda t: I))

    def scurry(t):
        return ease(t, 4.82, 6.86)

    def body(t):
        u = scurry(t)
        return (
            move(
                0.81 - 0.39 * u,
                0.928 + 0.043 * abs(sin(t * 13)) * (1 - u) + 0.018 * sin(t * 6),
                -0.02 + 0.75 * u,
            )
            @ turn(-0.57 + 0.45 * ease(t, 7.01, 7.58) - 0.36 * ease(t, 9.55, 10.17))
            @ turn(0.132 * sin(4 * t), 2)
            @ iso(0.002 + 0.998 * ease(t, 4.91, 5.47))
        )

    pet(parts, body, cues, True)
    shade = []
    for x, y, r in [
        (0, 0, 0.27),
        (-0.21, 0.195, 0.141),
        (0.21, 0.195, 0.141),
        (0, -0.33, 0.24),
    ]:
        ball(shade, (x, y, 0), (r, r, 0.005), mat("251638"))
    parts.append(
        (
            shade,
            lambda t: move(0.52, 1.92 - 0.96 * scurry(t), -1.09)
            @ turn(0.106 * sin(t * 4), 2)
            @ iso(3.03 - 2.49 * scurry(t)),
        )
    )
    return lambda t: ((0.23, 1.06, 1.32), 0.016 + 0.196 * scurry(t))


shots = {
    "egg": [
        (0, 0.05, 1.31, 0.55, 3.46, 0.37),
        (2.22, 0.28, 1.09, 0.94, 1.85, 0.46),
        (2.89, -0.31, 1.55, 0.26, 2.29, 0.23),
        (5.18, 0.28, 1.19, 0.94, 2.22, 0.28),
        (8.46, -0.03, 1.36, 0.53, 3.74, 0.38),
    ],
    "ice": [
        (0, -0.65, 1.15, -1, 4.36, 0.44),
        (2.31, 0.61, 1.49, 0, 2.7, 0.32),
        (4.22, -0.3, 1.22, 0.24, 3.55, 0.48),
        (5.52, 0, 0.58, 1.02, 3.33, 1.49),
        (7.54, 0, 1.09, 0.28, 5.88, 1.54),
        (8.43, -0.58, 1.54, 0, 2.73, 0.24),
        (10.39, 0, 1.04, 0.36, 5.86, 0.99),
    ],
    "mouse": [
        (0, 0.09, 1.71, -0.39, 4.97, 0.12),
        (2.92, -0.65, 1.62, 0.17, 2.92, 0.09),
        (4.81, 0.46, 1.51, -0.09, 4.01, 0.25),
        (7.06, 0.34, 0.94, 0.72, 1.94, 0.31),
        (8.57, -0.65, 1.53, 0.15, 2.81, 0.4),
        (9.26, 0.28, 0.91, 0.77, 1.86, 0.19),
    ],
}
shots["revision"] = [
    (0, 0.28, 1.12, 0.94, 1.84, 0.29),
    (0.65, -0.24, 1.52, 0.32, 2.69, 0.34),
    (2.72, 0.28, 1.16, 0.94, 2.17, 0.24),
    (3.33, -0.21, 1.44, 0.29, 2.79, 0.17),
    (5.12, 0.28, 1.24, 0.94, 2.22, 0.17),
    (8.51, -0.31, 1.63, 0.32, 2.24, 0.24),
    (9.94, -0.04, 1.36, 0.52, 3.59, 0.28),
]


def camera(p, t):
    rows = shots["revision" if p.get("revision") else p["prop"]]
    j = max(i for i, r in enumerate(rows) if t >= r[0])
    a, x, y, z, d, h = rows[j]
    u = (t - a) / ((rows[j + 1][0] if j + 1 < len(rows) else 12) - a)
    if j == 0 and p["prop"] == "ice":
        z = walk(p, 0, t)[0][2]
    return (
        np.array(
            [x + (-1) ** j * d * (0.14 - 0.2 * u), y + h, z + d * (1 - 0.098 * u)]
        ),
        [x, y, z],
        46,
    )


def run(name, proof):
    p = json.load(open("scripts.json"))[name]
    p["seed"] = 340
    cues = json.load(open(Path("work", name, "timing.json")))
    cast = [Actor(p, i, cues) for i in range(2 if p["prop"] == "ice" else 1)]
    bg = stage(p)
    parts = []
    light = dict(egg=egg, ice=ice, mouse=mouse)[p["prop"]](parts, cast[0], cues, p)
    e = Engine(
        p,
        bg + sum([r.parts() for r in cast], []) + parts + snow(p),
        360 if proof else 720,
        len(bg),
    )
    e.feet = lambda t: np.concatenate([walk(p, i, t)[0][::2] for i in [0, 1]])

    def frame(i):
        t = i / 24
        return e.draw(t, camera(p, t), *light(t))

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
        "720x1280",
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
        name + "-V34.mp4",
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
