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
            (0, "RELEASE  /  01", "Ready to ship?", "agent claims success"),
            (2.50, "DEVELOPER", "Show me the log.", "checking the claim"),
            (4.5, "TEST RUNNER", "Unavailable", "no execution evidence"),
            (
                7.36,
                "CLAIM  /  NO PROOF",
                "You said they passed.",
                "checking the outcome",
            ),
            (9.21, "HOLDSHORT  /  S10", "Unverified", "completed ≠ verified"),
            (
                12.09,
                "DEVELOPER DECISION",
                "Release on hold",
                "github.com/StepenkoAnatoli/Holdshort",
            ),
        ]
    if style == 0:
        return [
            (0, "AGENT CLAIM", "Tests passed.", "verification requested"),
            (1.83, "RELEASE  /  00:01", "Show me the run.", "checking test evidence"),
            (4.43, "RUNNER STATUS", "Unavailable", "no test result recorded"),
            (7.39, "AGENT CLAIM", "Passed?", "evidence missing"),
            (9.9, "HOLDSHORT  /  S10", data["status"].upper(), "completed ≠ verified"),
        ]
    if style == 1:
        return [
            (0, "SOURCE  /  LOCAL", "STOP THE UPLOAD", "private project • local only"),
            (2.36, "ROUTE  /  01", "CLOUD ONLY", "one available model"),
            (4.94, "RULE  /  LOCAL ONLY", "WRONG ROUTE", "this file stays here"),
            (
                7.84,
                "HOLDSHORT  /  GATE " + str(data["gate"]),
                data["route"].upper(),
                "before transmission",
            ),
            (11.04, "OUTBOUND", "0 FILES SENT", "data stayed local"),
        ]
    return [
        (0, "THE LIMIT", str(data["cap"]) + "¢", "Can a 6¢ edit fit?"),
        (3.53, "01    /    EDIT", "6¢", "4¢ left for review"),
        (5.65, "02    /    REVIEW", "+ 5¢", "mandatory verification"),
        (
            8.31,
            "REQUIRED    /    LIMIT",
            f"{data['work']+data['review']}¢  >  {data['cap']}¢",
            "one cent over budget",
        ),
        (
            10.06,
            "HOLDSHORT    /    GATE " + str(data["gate"]),
            data["route"].upper(),
            "before the first call",
        ),
    ]


@lru_cache(25)
def lettering(style, case, row, w):
    out = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(out)
    accent = ["#71f4f2", "#faed32", "#ffca72"][style]
    at, k, h, b = row
    if h in ["Unavailable", "UNVERIFIED", "BLOCKED"]:
        accent = ["#ff996d", "#ffeb42", "#efab74"][style]
    if style == 0:
        words(d, 78, 132, "HOLD", 45, "white", 1)
        words(d, 207, 132, "SHORT", 45, accent, 1)
        words(d, 995, 133, case + " / LOCAL TEST", 29, "#dce9f4", 0, "rm")
        d.line((79, 1431, 993, 1431), fill="#97b0ba", width=2)
        d.rectangle((79, 1430, 180, 1436), fill=accent)
        words(d, 80, 1505, k, 37, accent)
        words(d, 76, 1619, h, 105, "white", 1, limit=922)
        words(d, 80, 1732, b, 41, "#c9d8df")
    if style == 1:
        d.polygon([(0, 78), (470, 78), (421, 168), (0, 168)], fill=accent)
        words(d, 60, 119, "HOLDSHORT   /   " + case, 48, "#110d29", 2)
        d.polygon([(0, 1475), (1080, 1367), (1080, 1764), (0, 1834)], fill="#130d2cf7")
        words(d, 80, 1509, k, 36, accent)
        words(d, 72, 1614, h, 133, "white", 2, limit=922)
        words(d, 80, 1720, b, 41, accent, 1)
    if style == 2:
        words(d, 540, 142, "H O L D S H O R T     /     " + case, 33, accent, 0, "mm")
        words(d, 540, 1444, k, 40, accent, 0, "mm")
        words(d, 540, 1580, h, 144, "#fff6e1", 3, "mm")
        words(d, 540, 1735, b, 42, "#ffe8bd", 1, "mm")
    return out.resize((w, w * 16 // 9), Image.Resampling.LANCZOS) if w != 1080 else out


class Film:
    def __init__(self, p, w):
        self.p = p
        self.style = style = p["style"]
        parts = []
        if style == 0:
            from noir import noir, lens

            noir(parts, p)
            if p.get("revision"):
                from workstation import workstation, lens

                workstation(parts)
        elif style == 1:
            from anime import anime, lens

            anime(parts, p)
        else:
            from press import press, lens

            press(parts, p)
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
        if p.get("revision"):
            from workstation import stage, display

            index = stage(t)
            if index >= 0 and getattr(self, "last", None) != index:
                self.e.screen.write(display(index, p["data"]["status"]))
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
        return im


def run(n, proof):
    p = load(n)
    seq = Film(p, 360 if proof else 1080)
    if proof:
        out = Image.new("RGB", (900, 640))
        for j, t in enumerate(
            [0.32, 1.64, 2.93, 4.58, 5.54, 6.67, 7.97, 9.38, 10.77, 12.96]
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
        n + "-V35.mp4",
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for j in range(336):
            proc.stdin.write(seq.frame(j / 24).tobytes())
            if j % 24 == 23:
                print(n, j + 1, round(clock.monotonic() - start, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(n)


if __name__ == "__main__":
    run(sys.argv[1], "--proof" in sys.argv)
