from graphics import *
import subprocess as sp, sys
from sound import mix


def render(name):
    plan = json.load(open("scripts.json"))[name]
    draw = {"budget": budget, "hardware": pocket, "invoices": invoices}[plan["theme"]]
    rev = plan.get("revision", False)
    mix(name)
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
        "4",
        "-crf",
        "15",
        "-preset",
        "veryfast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        name + "-V28.mp4",
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for frame in range(24 * plan["length"]):
            im = draw(frame / 24, rev, plan.get("close"))
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("encoding failed")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        render(n)
