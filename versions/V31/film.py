from world import *
from engine import Engine
import json, sys, subprocess as sp, time
from PIL import Image


def camera(p, t):
    shots = p["shots"]
    a, b = shots[2 * min(3, int(t / 3)) :][:2]
    u = (t - a[0]) / (b[0] - a[0])
    u = 0.48 * u + 0.52 * ease(u, 0, 1)
    az, el, r, y, f = np.array(a[1:]) * (1 - u) + np.array(b[1:]) * u
    az, el = np.radians([az, el])
    return (
        [r * sin(az) * cos(el), y + r * sin(el), r * cos(az) * cos(el)],
        [0, y, 0],
        f,
    )


def run(name, proof):
    p = json.load(open("scripts.json"))[name]
    rig = Rig(p)
    e = Engine(p, rig.scene() + stage(p), 360 if proof else 1080)

    def frame(i):
        t = i / 24
        light = 0.092 if p["prop"] == "star" else 0.035
        if p.get("ember"):
            light = 0.011 + 0.29 * ease(t, 6.82, 7.89) + 0.1 * pulse(t, 7.92, 0.21)
        return e.draw(t, camera(p, t), tuple(rig.visitor(t)), light)

    if proof:
        grid = Image.new("RGB", (800, 3 * 355))
        for k, i in enumerate([0, 30, 62, 74, 99, 130, 152, 183, 211, 220, 255, 285]):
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
        name + "-V31.mp4",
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
