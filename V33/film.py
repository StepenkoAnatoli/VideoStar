import sys, json, time, subprocess as sp
from PIL import Image
from engine import Engine
from world import stage
from cast import *


def camera(p, t):
    shots = p["shots"]
    i = max(i for i, k in enumerate(shots) if k[0] <= t)
    start, actor, a, b = shots[i]
    end = shots[i + 1][0] if i + 1 < len(shots) else 12
    u = 0.52 * (t - start) / (end - start) + 0.48 * ease(t, start, end)
    k = np.array(a) * (1 - u) + np.array(b) * u
    aim = k[:3].copy()
    if actor:
        aim += pose(next(x for x in p["actors"] if x["id"] == actor), t)[:3, 3]
    return aim + k[3:6], aim, k[6]


def scene(p):
    bg, parts = stage(p)
    for a in p["actors"]:
        parts.extend(build(a))
    return bg + parts, len(bg)


def run(name, proof):
    p = json.load(open("scripts.json"))[name]
    parts, n = scene(p)
    engine = Engine(p, parts, 360 if proof else 1080, n)

    def frame(i):
        t = i / 24
        source = [1, 3, 2]
        glow = 0.56
        for a in p["actors"]:
            if a["shape"] == "angler":
                source = (pose(a, t) @ [0, 0.86, 1, 1])[:3]
                glow = 0.31
            if a["shape"] == "cell":
                source = pose(a, t)[:3, 3]
                glow = 0.105
        return engine.draw(t, camera(p, t), source, glow)

    if proof:
        grid = Image.new("RGB", (800, 3 * 355))
        for k, i in enumerate([3, 32, 60, 86, 111, 127, 148, 177, 196, 223, 253, 282]):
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
        name + "-V33.mp4",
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
