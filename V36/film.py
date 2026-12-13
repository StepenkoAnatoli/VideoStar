from engine import *
from PIL import Image, ImageDraw, ImageFont
import json, sys, subprocess, time as clock


def speech(cues, speaker, t):
    # Two-frame coarticulation window, strongest weight at the phone center.
    shapes = []
    intensity = 0.0
    for cue in cues:
        if cue["speaker"] != speaker or not cue["start"] <= t < cue["end"]:
            continue
        for a, b, q in cue["phones"]:
            w = max(0, 1 - max(a - t, t - b, 0) / 0.036)
            if not w:
                continue
            if q in "bmp .,!?":
                shape = (1, 0.075)
            elif q in "uʊoɔOw":
                shape = (0.59, 0.94)
            elif q in "aɑæɐʌIWA":
                shape = (1.08, 1.27)
            elif q in "iɪɛejsz":
                shape = (1.19, 0.46)
            elif q in "fvθð":
                shape = (0.88, 0.22)
            elif q in "ˈˌː":
                continue
            else:
                shape = (0.89, 0.62)
            shapes.append(np.array(shape) * w)
            intensity += w
    return sum(shapes) / intensity if intensity else np.array([1.0, 0.12])


def load(name):
    p = json.load(open("scripts.json"))[name]
    p["name"] = name
    p["cues"] = json.load(open("work/" + name + "/timing.json"))
    p["data"] = json.load(open("evidence.json"))[p["case"]]
    return p


@lru_cache(None)
def font(kind, n):
    root = Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
    return ImageFont.truetype(
        str(
            root
            / [
                "dm-mono/DMMono_400Regular.ttf",
                "inter/Inter_700Bold.ttf",
                "barlow-condensed/BarlowCondensed_700Bold_Italic.ttf",
                "bodoni-moda/BodoniModa_700Bold.ttf",
            ][kind]
        ),
        n,
    )


def words(d, x, y, text, size, col, kind=0, anchor="lm", limit=870):
    while font(kind, size).getlength(text) > limit:
        size -= 1
    d.text((x, y), text, font=font(kind, size), anchor=anchor, fill=col)


def title(style, case, data, t, rev):
    if rev:
        return [
            (0, "OPENING NIGHT", "Our final shot is missing"),
            (2.39, "SEND IT AGAIN?", "A second render could cost twice"),
            (4.96, "WAIT.", "The first job might be done"),
            (6.53, data["status"].upper(), "Holdshort   /   No automatic replay"),
            (8.59, "FIND JOB 01", "Check the original request"),
            (11.79, "ALREADY RENDERED", "One request. One finished shot."),
            (14.1, "ROLL IT.", "No second render needed"),
        ]
    if style == 0:
        return [
            (0, "Same code?", "Reuse the cached result?"),
            (2.65, "Run both.", "Input   /   False"),
            (5.22, "Version A", str(data["A"]["answer"])),
            (7.73, "Version B", str(data["B"]["answer"])),
            (9.86, "Four spaces.", "A different outcome."),
            (12.76, "Keep them distinct.", "Indentation changes meaning."),
        ]
    if style == 1:
        return [
            (0, "THE LAST SHOT", "One render sent"),
            (2.52, "NO REPLY", "Did the job start?"),
            (4.9, "RENDER AGAIN?", "A second charge is possible"),
            (7.44, data["status"].upper(), "No automatic replay"),
            (10.44, "CHECK JOB 01", "Look for the original"),
            (13.04, "FOUND IT", "One film. One request."),
        ]
    return [
        (0, "Yesterday’s price", "A cached coding job"),
        (2.96, "Quote changed", "Check the new price"),
        (5.55, str(data["cap"]) + "¢", "Budget remaining"),
        (8.27, str(data["bound"]) + "¢", "New cost bound"),
        (11.45, data["route"].title(), "Gate 4   /   Affordability"),
        (13.72, "0 calls", "Job stays at the station"),
    ]


@lru_cache(24)
def lettering(style, case, row, w):
    out = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(out)
    at, h, b = row
    col = ["#73e5ef", "#ffe672", "#ffd794"][style]
    words(d, 540, 108, "HOLDSHORT    /    " + case, 36, col, 0, "mm")
    if style == 1:
        d.polygon([(170, 1464), (940, 1432), (910, 1460), (160, 1470)], fill=col)
    else:
        d.line((453, 1460, 627, 1460), fill=col, width=4)
    words(d, 540, 1577, h, [94, 129, 111][style], "white", [1, 2, 3][style], "mm", 959)
    words(d, 540, 1708, b, 43, col, [0, 1, 1][style], "mm", 952)
    return out.resize((w, w * 16 // 9), Image.Resampling.LANCZOS) if w != 1080 else out


class Film:
    def __init__(self, p, w):
        self.p = p
        self.style = style = p["style"]
        parts = []
        if style == 0:
            from noir import noir

            noir(parts, p)
            if self.style == 0:
                from workstation import workstation, lens

                workstation(parts)
        elif style == 1:
            from anime import anime, lens

            anime(parts, p)
        else:
            from press import press, lens

            press(parts, p)
        if p.get("revision"):
            from premiere import lens
        self.cam = lens
        self.e = Engine(parts, style, w)
        self.w = w
        h = self.e.h
        y, x = np.ogrid[-1 : 1 : complex(h), -1 : 1 : complex(w)]
        self.mask = np.asarray(
            (
                np.clip(1 - 0.205 * x * x - 0.19 * y * y, 0, 1)
                * (1 - 0.86 * np.clip((y - 0.30) / 0.36, 0, 1))
                * (1 - 0.64 * np.clip((-y - 0.66) / 0.27, 0, 1))
            )
            * 255,
            "uint8",
        )
        self.mask = cv.cvtColor(self.mask, cv.COLOR_GRAY2RGB)
        self.rows = title(style, p["case"], p["data"], 0, p.get("revision"))

    def frame(self, t):
        p = self.p
        jaw = speech(p["cues"], 0, t)[1]
        if self.style == 0:
            from workstation import stage, display

            index = stage(t)
            if index >= 0 and getattr(self, "last", None) != index:
                self.e.screen.write(display(index))
                self.last = index
        a = self.e.draw(t, self.cam(t), jaw)
        if self.style == 1:
            lines = cv.Canny(a, 83, 172)
            a[lines > 0] = [25, 14, 47]
        else:
            small = cv.resize(a, (180, 320), interpolation=cv.INTER_AREA)
            glow = cv.resize(
                cv.GaussianBlur(cv.subtract(small, (117, 117, 117, 0)), (11, 11), 2.2),
                (self.w, self.e.h),
            )
            a = cv.addWeighted(a, 1, glow, 0.46, 0)
        a = cv.multiply(a, self.mask, scale=1 / 255.0)
        im = Image.fromarray(a)
        row = next(r for r in self.rows[::-1] if t >= r[0])
        plate = lettering(self.style, p["case"], row, self.w)
        im.paste(plate, (0, round(27 * (1 - ease(t, row[0], row[0] + 0.17)))), plate)
        if p.get("revision"):
            from premiere import insert

            insert(im, t, self.w)
        return im


def run(n, proof):
    p = load(n)
    seq = Film(p, 360 if proof else 1080)
    if proof:
        out = Image.new("RGB", (900, 640))
        for j, t in enumerate(
            [0.53, 2.18, 3.4, 5.74, 7.98, 9.63, 10.88, 12.12, 13.78, 15.49]
        ):
            out.paste(seq.frame(t).resize((180, 320)), (j % 5 * 180, j // 5 * 320))
        out.save("work/" + n + "/proof.jpg", quality=96)
        return
    start = clock.monotonic()
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        "24",
        "-i",
        "-",
        "-i",
        "work/" + n + "/mix.wav",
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
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        n + "-V36.mp4",
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for j in range(384):
            proc.stdin.write(seq.frame(j / 24).tobytes())
            if j % 24 == 23:
                print(n, j + 1, round(clock.monotonic() - start, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(n)


if __name__ == "__main__":
    run(sys.argv[1], "--proof" in sys.argv)
