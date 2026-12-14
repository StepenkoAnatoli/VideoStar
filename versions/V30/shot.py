from sets import *
from engine import Engine
from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
import json, os, sys, time, subprocess as sp

# Segments use azimuth, elevation, radius, aim height, vertical field and horizontal aim.
angles = {
    "bloom": [
        ((34, 10, 4.7, 1.45, 47, 0), (-7, 12, 5.3, 1.27, 46, 0)),
        ((-11, 36, 3.85, 1.73, 44, 0), (28, 56, 3.68, 1.77, 45, 0)),
        ((82, 4, 3.77, 1.41, 44, 0.26), (41, 12, 4.67, 1.42, 49, 0)),
        ((-16, 68, 5.36, 1.10, 54, 0), (22, 86, 5.95, 1.11, 59, 0)),
        ((62, 38, 6.16, 1.11, 53, 0), (36, 18, 6.6, 1.16, 53, 0)),
        ((36, 18, 6.6, 1.16, 53, 0), (-7, 9, 6.87, 1.04, 53, 0)),
    ],
    "gauge": [
        ((-27, 9, 5.78, 1.7, 53, 0), (-8, 5, 6.08, 1.65, 52, 0)),
        ((22, 13, 3.2, 2.24, 53, 0.36), (2, 10, 3.45, 2.26, 48, 0.15)),
        ((-33, 1, 5.7, 1.61, 53, 0), (9, 6, 6.3, 1.61, 52, 0)),
        ((12, 15, 3.75, 2, 48, 0.34), (-8, 11, 3.88, 2.1, 50, -0.07)),
        ((-5, 3, 6.05, 1.61, 53, 0), (-38, 6, 5.66, 1.52, 54, 0)),
        ((-26, 8, 6.8, 1.6, 51, 0), (0, 4, 7.24, 1.58, 51, 0)),
    ],
    "pendulum": [
        ((-13, 7, 8.8, 1.19, 55, 0), (14, 11, 8.74, 1.21, 55, 0)),
        ((57, 7, 4.2, 1.01, 51, -0.46), (26, 2, 4.85, 1.01, 56, -0.28)),
        ((1, 8, 8.7, 1.34, 55, 0), (-9, 4, 8.75, 1.23, 54, 0)),
        ((-53, 17, 4.4, 0.99, 57, 0.2), (-33, 6, 5.05, 0.98, 52, 0.22)),
        ((39, 18, 6.22, 1.13, 52, 0), (-4, 6, 8.56, 1.24, 55, 0)),
        ((-4, 6, 8.56, 1.24, 55, 0), (-23, 15, 9.12, 1.26, 52, 0)),
    ],
}


def camera(p, t):
    j = min(5, int(t / 4))
    u = t / 4 - j
    a, b = p.get("shots", angles.get(p["kind"], angles["gauge"]))[j]
    az, el, r, y, f, x = np.array(a) + (np.array(b) - a) * (
        0.53 * u + 0.47 * ease(u, 0, 1)
    )
    if p["reverse"]:
        az = -az
    az, el = np.radians([az, el])
    return (
        [x + r * sin(az) * cos(el), y + r * sin(el), r * cos(az) * cos(el)],
        [x, y, 0],
        f,
    )


root = Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))


@lru_cache(None)
def textlayer(name, j, title, kind):
    im = Image.new("RGBA", (1080, 283))
    d = ImageDraw.Draw(im)
    font = {
        "bloom": "cormorant-garamond/CormorantGaramond_700Bold",
        "gauge": "space-grotesk/SpaceGrotesk_700Bold",
        "pendulum": "manrope/Manrope_700Bold",
        "assembly": "manrope/Manrope_700Bold",
    }[kind]
    size = 165 if j == 5 else (128 if kind == "bloom" else 104)

    def fit(s):
        return ImageFont.truetype(str(root / (font + ".ttf")), s)

    f = fit(size)
    if f.getlength(title) > 895:
        f = fit(int(size * 895 / f.getlength(title)))
    label = {
        "bloom": "WAKE LIGHT   /   CONCEPT",
        "gauge": "TIDAL CLOCK   /   CONCEPT",
        "pendulum": "ORDER WORKFLOW   /   EXAMPLE",
        "assembly": "PRODUCT    /    STUDY",
    }[kind]
    small = ImageFont.truetype(str(root / "dm-mono/DMMono_400Regular.ttf"), 31)
    d.text(
        (524, 46),
        label
        if j == 0
        else ("   ".join(name.upper()) if j != 5 else "S T U D I E S    /    3 0"),
        font=small,
        anchor="mm",
        fill="#f8c890",
    )
    d.text(
        (524, 155),
        title,
        font=f,
        anchor="mm",
        fill="#fffaf1",
        stroke_width=1,
        stroke_fill="#393129",
    )
    return im


@lru_cache(None)
def grad():
    y = np.arange(660)
    return np.repeat(
        np.round(204 * np.clip(1 - y / 660, 0, 1) ** 0.69).astype("uint8")[:, None],
        1080,
        axis=1,
    )


def composite(rgb, p, t, name):
    j = int(t // 4)
    u = t % 4
    im = Image.fromarray(np.ascontiguousarray(rgb))
    top = j in p.get("upper", [0, 1, 5])
    fade = Image.fromarray(grad() if top else grad()[::-1])
    im.paste((2, 6, 11), (0, 0 if top else 1260, 1080, 660 if top else 1920), fade)
    layer = textlayer(name, j, p["script"][j][1], p["kind"])
    y = (191 if top else 1355) + int(42 * (1 - ease(u, 0, 0.54)))
    im.paste(layer, (0, y), layer)
    return im


def run(name, proof=False):
    p = json.load(open("scripts.json"))[name]
    parts, source, lux = subject(p)
    e = Engine(p, parts)
    print(name, e.c.info["GL_RENDERER"], e.size, flush=True)

    def frame(i):
        t = i / 24
        return composite(
            e.draw(t, camera(p, t), source, lux(t)), p, t, p.get("brand", name)
        )

    if proof:
        grid = Image.new("RGB", (4 * 225, 3 * 400))
        for k, i in enumerate(
            [0, 66, 103, 177, 212, 265, 303, 364, 390, 460, 510, 575]
        ):
            grid.paste(frame(i).resize((225, 400)), (k % 4 * 225, k // 4 * 400))
        grid.save(name + "-proof.jpg", quality=95)
        return
    tmp = name + "-partial.mp4"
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
        "15",
        "-preset",
        "veryfast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        tmp,
    ]
    st = time.monotonic()
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        for i in range(576):
            proc.stdin.write(frame(i).tobytes())
            if i % 48 == 47:
                print(i + 1, round(time.monotonic() - st, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(name)
    Path(tmp).replace(name + "-V30.mp4")


if __name__ == "__main__":
    run(sys.argv[1], "--proof" in sys.argv)
