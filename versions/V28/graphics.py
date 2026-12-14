"""Native portrait compositor. All coordinates in 1080 x 1920 pixels."""

import math, os, json
from math import pi, sin, cos
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageFont, ImageDraw, ImageFilter, ImageChops
import numpy as np
from display import route, line, mapart
from timing import detent

W, H = 1080, 1920
root = Path(os.environ.get("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
faces = {
    "b": "inter/Inter_700Bold",
    "r": "inter/Inter_400Regular",
    "s": "space-grotesk/SpaceGrotesk_700Bold",
    "m": "dm-mono/DMMono_400Regular",
    "i": "bodoni-moda/BodoniModa_400Regular_Italic",
    "g": "manrope/Manrope_700Bold",
}


@lru_cache(300)
def font(k, size):
    return ImageFont.truetype(str(root / (faces[k] + ".ttf")), size)


def clamp(t):
    return max(0, min(1, t))


def smooth(t):
    u = clamp(t)
    return u * u * (3 - 2 * u)


def ease(t):
    return 1 - (1 - clamp(t)) ** 4


def lerp(a, b, u):
    return a + (b - a) * u


def text(d, x, y, txt, size, fill, k="b", anchor="lm", limit=None):
    size = round(size)
    f = font(k, size)
    if limit and f.getlength(txt) > limit:
        f = font(k, int(size * limit / f.getlength(txt)))
    d.text((round(x), round(y)), txt, font=f, fill=fill, anchor=anchor)


def mid(d, y, txt, size, fill, k="b", limit=900):
    text(d, 511, y, txt, size, fill, k, "mm", limit)


def box(d, x, y, w, h, col, r=0, stroke=None, thick=1):
    d.rounded_rectangle(
        (round(x), round(y), round(x + w), round(y + h)),
        radius=r,
        fill=col,
        outline=stroke,
        width=thick,
    )


def circ(d, x, y, r, c, outline=None, width=1):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=outline, width=width)


def rule(d, x, y, end, c, width=2):
    d.line((x, y, end, y), fill=c, width=width)


def pop(d, x, y, txt, size, c, t, delay=0, face="b", limit=891):
    f = ease((t - delay) / 0.48)
    if f > 0:
        text(d, x, y + int(51 * (1 - f)), txt, size, c, face, limit=limit)


def badge(d, x, y, txt, c, fg):
    w = round(font("m", 28).getlength(txt)) + 46
    box(d, x, y, w, 57, c, 13)
    text(d, x + 23, y + 28, txt, 28, fg, "m")


def reveal(im, t, color):
    if t < 0.31:
        d = ImageDraw.Draw(im)
        x = int(1080 * ease(t / 0.31))
        d.polygon([(x - 120, 0), (x + 160, 0), (x, 1920), (x - 280, 1920)], color)


@lru_cache(12)
def surface(a, b, focus, grain=1.36):
    y, x = np.ogrid[:H, :W]
    f = np.clip(1 - ((x - focus[0]) / 1030) ** 2 - ((y - focus[1]) / 1240) ** 2, 0, 1)
    n = np.random.default_rng(29).normal(0, grain, (H, W))
    return Image.fromarray(
        np.stack(
            [np.uint8(np.clip(lerp(l, r, f) + n, 0, 255)) for l, r in zip(a, b)], 2
        )
    )


def mark(d, x, y, c, size=8):
    for j in range(3):
        d.polygon(
            [
                (x + j * size * 1.6, y + size * 3),
                (x + j * size * 1.6 + size, y + size * 3),
                (x + j * size * 1.6 + size * 2, y),
                (x + j * size * 1.6 + size, y),
            ],
            fill=c,
        )


def footer(d, sec, label, c, dim):
    rule(d, 85, 1564, 934, dim, 2)
    rule(d, 85, 1564, int(85 + 849 * min(1, sec / 24)), c, 4)
    text(d, 86, 1622, label, 28, c, "m", limit=684)
    text(d, 930, 1622, f"{min(6, int(sec // 4) + 1):02} / 06", 28, c, "m", "rm")


dark = "#0c1011"
lime = "#d7fc62"
white = "#f5f5ef"
fog = "#acb7b5"
red = "#ff8064"
orange = "#ff853e"


def budget(time, rev=False, close=None):
    j = min(5, int(time // 4))
    u = time - 4 * j
    im = surface((8, 12, 13), (27, 37, 36), (633, 920)).copy()
    d = ImageDraw.Draw(im)
    mark(d, 86, 164, lime, 11)
    text(d, 163, 179, "Holdshort", 44, white, "s")
    text(d, 934, 183, "ROUTING POLICY", 27, fog, "m", "rm")
    if j < 4:
        headers = [
            ("A $5 task.", "Over budget?"),
            ("The edit", "looks affordable."),
            ("Now count", "verification."),
            ("One dollar", "over budget."),
        ]
        top, bottom = headers[j]
        pop(d, 76, 367, top, 121, white, u + 0.29, face="s")
        pop(d, 76, 502, bottom, 117, lime if j != 3 else red, u + 0.17, face="s")
        cx, cy = 514, 994
        base = [5, 0, 5, 7][j]
        value = lerp(base, [5, 5, 7, 7][j], smooth((u - 0.15) / 1.66))
        for n in range(121):
            a = pi * (0.761 + 1.478 * n / 120)
            length = 48 if n % 15 == 0 else 28
            outer = 406 + 3 * sin(time * 4 + n / 8)
            col = "#42504a" if n <= 90 else "#754336"
            if n <= value * 15:
                col = lime if n <= 90 else red
            d.line(
                (
                    cx + (outer - length) * cos(a),
                    cy + (outer - length) * sin(a),
                    cx + outer * cos(a),
                    cy + outer * sin(a),
                ),
                col,
                7 if n % 15 else 10,
            )
        for n in range(0, 9, 2):
            a = pi * (0.761 + 1.478 * n / 8)
            text(
                d,
                cx + 324 * cos(a),
                cy + 324 * sin(a),
                "$" + str(n),
                35,
                white if n == 6 else fog,
                "m",
                "mm",
            )
        a = pi * (0.761 + 1.478 * value / 8)
        circ(d, cx + 382 * cos(a), cy + 382 * sin(a), 17, white)
        mid(
            d,
            cy - 117,
            ["ESTIMATE", "CODE CHANGE", "EDIT + CHECK", "TOTAL"][j],
            31,
            fog,
            "m",
        )
        mid(d, cy + 8, f"${value:.0f}", 205, white if round(value) <= 6 else red, "s")
        mid(d, cy + 157, "$6 limit", 47, white, "r")
        if j == 0:
            mid(d, 1386, "What did the estimate leave out?", 43, white, "r")
        if j == 1:
            mid(d, 1386, "$6  −  $5  =  $1 left", 52, lime, "s")
        if j == 2:
            mid(d, 1386, "$5 edit   +   $2 check", 51, white, "s")
        if j == 3:
            box(d, 192, 1316, 644, 123, "#49251f", 61)
            mid(d, 1378, "Candidate blocked", 49, red, "s")
    elif j == 4:
        pop(d, 77, 364, "Before the call", 108, white, u + 0.2, face="s")
        text(d, 85, 505, "Five checks, in order.", 49, fog, "r")
        for k, label in enumerate(
            [
                "Permissions",
                "Capabilities",
                "Verification",
                "Affordability",
                "Economics",
            ]
        ):
            active = u > 0.23 + 0.37 * k and k < 4
            y = 707 + k * 155
            color = red if k == 3 and active else lime if active else "#829390"
            if k == 3 and active:
                box(d, 65, y - 65, 890, 132, "#41251e", 19)
            text(d, 94, y, f"{k + 1:02}", 38, color, "m")
            text(d, 218, y, label, 60, white if active else "#84918d", "s")
            if active:
                text(d, 906, y, "STOP" if k == 3 else "PASS", 31, color, "m", "rm")
            rule(d, 84, y + 74, 929, "#42504a")
    else:
        mark(d, 94, 507, lime, round(50 + 17 * ease(u / 1.1)))
        pop(d, 79, 905, "Holdshort", 161, white, u + 0.15, face="s")
        text(d, 86, 1058, "Check the cost of checking.", 54, lime, "r")
        rule(d, 86, 1210, 930, "#627265")
        text(d, 86, 1300, close or "Try the local example", 57, white, "s", limit=835)
        text(
            d, 86, 1403, "github.com/StepenkoAnatoli/Holdshort", 36, fog, "m", limit=840
        )
    footer(
        d,
        time,
        "ILLUSTRATIVE COSTS" if j < 4 else "LIVE ROUTING IS EXPERIMENTAL",
        fog,
        "#43504a",
    )
    return im


@lru_cache(6)
def angle(n):
    return Image.open(f"shots/clean/{n:04d}.png").convert("RGB")


def insert(im, f, rect, zoom=1, pan=0.5, r=49):
    x, y, w, h = rect
    source = min(f.width / w, f.height / h) / zoom
    assert source >= 0.999, (source, rect)
    a = (f.width - source * w) * pan
    b = (f.height - source * h) * 0.5
    part = f.resize(
        (w, h),
        Image.Resampling.LANCZOS,
        box=(
            max(0, a),
            max(0, b),
            min(f.width, a + w * source),
            min(f.height, b + h * source),
        ),
    )
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.paste(part, (x, y), mask)


@lru_cache(1)
def terrain():
    im = Image.new("RGB", (900, 720), "#ff9a47")
    d = ImageDraw.Draw(im)
    for y in range(-160, 900, 14):
        d.line(
            [(x, line(y, x)) for x in range(0, 912, 4)],
            "#cc6c2f",
            3 if y % 70 == 0 else 1,
        )
    for x in range(0, 900, 60):
        d.line((x, 0, x, 720), "#e78a44")
    return im


@lru_cache(15)
def control(k):
    frame = Image.open(f"detents/clean/{k + 1:04d}.png").convert("RGB")
    # Redraw the contour plot about the second waypoint at each scale.
    z = 1 + k / 7
    x0, y0 = route(0.32)
    m = Image.new("RGB", (900, 220), "#ff9a47")
    d = ImageDraw.Draw(m)

    def point(x, y):
        return (450 + z * (x - x0), 110 + z * (y - y0))

    for y in range(130, 790, 14):
        d.line([point(x, line(y, x)) for x in range(-90, 990, 3)], "#c96b29", 2)
    d.line([point(*route(i / 500)) for i in range(501)], dark, 12, joint="curve")
    circ(d, 450, 110, 21, orange, dark, 8)
    badge(d, 29, 29, f"{z:.1f}x", dark, white)
    frame.paste(m, (0, 500))
    return frame


@lru_cache(1)
def screen():
    return mapart()


def pocket(time, rev=False, close=None):
    j = min(5, int(time // 4))
    u = time - 4 * j
    im = Image.new("RGB", (W, H), "#0a0a0b")
    d = ImageDraw.Draw(im)
    badge(d, 85, 169, "VS 028", orange, dark)
    text(d, 936, 196, "PRODUCT CONCEPT", 28, "#d3cbc5", "m", "rm")
    lines = [
        ("No signal.", "Which way back to camp?"),
        ("Field One", "A pocket computer for the trail"),
        ("Offline maps", "Stored on the device"),
        ("One dial", "Zoom without taking off your gloves"),
        ("2.4 km", "Back to camp"),
        ("Field One", "Would you carry one?"),
    ]
    if rev:
        lines[1:] = [
            ("Field One", "A trail map in your palm"),
            ("Offline maps", "Save the route before you leave"),
            ("Zoom in", "One dial. No touchscreen."),
            ("2.4 km", "Back to camp"),
            ("Field One", "Would you pack it?"),
        ]
    title, sub = lines[j]
    if j == 5 and close:
        sub = close
    mid(d, 302, "F I E L D    S T U D I E S", 29, orange, "m")
    mid(d, 428 + round(26 * (1 - ease((u + 0.1) / 0.45))), title, 130, white)
    mid(d, 556, sub, 45, "#d1cbc7", "r", 863)
    if j == 0 and u < 1.5:
        insert(im, angle(1 + int(u * 24)), (62, 661, 900, 720))
    elif rev and j == 2:
        box(d, 62, 661, 900, 720, "#221b18", 49)
        insert(im, screen(), (62, 661, 900, 506), 1 + 0.019 * smooth(u / 4), 0.76, 35)
        badge(d, 114, 1247, "ROUTE SAVED" if u >= 1.6 else "SAVING...", orange, dark)
        text(d, 900, 1275, "ON DEVICE", 32, white, "m", "rm")
    elif rev and j == 3:
        k = detent(u)
        insert(im, control(k), (62, 661, 900, 720))
        for i in range(14):
            x = 218 + 44 * i
            rule(d, x, 1455, x + 28, orange if i < k else "#47352e", 7)
    elif j == 4:
        m = terrain().copy()
        z = ImageDraw.Draw(m)
        path = [
            (route(k / 240)[0] * 0.84 + 4, route(k / 240)[1] + 62) for k in range(241)
        ]
        z.line(path, "#ffca8b", 20, joint="curve")
        n = max(2, int(smooth(u / 3.1) * 240))
        z.line(path[:n], dark, 13, joint="curve")
        for k in [0, 77, 152, 240]:
            circ(z, *path[k], 18, orange, dark, 7)
        x, y = path[n - 1]
        circ(z, x, y, 26 + int(12 * sin(u * 8)), None, white, 4)
        circ(z, x, y, 13, white)
        badge(z, 40, 42, "TRAIL 04", dark, white)
        badge(z, 615, 87, "CAMP", dark, white)
        insert(im, m, (62, 661, 900, 720))
    else:
        n = [40, 39, 38, 37, 40, 41][j]
        v = (u - 1.5) / 2.5 if not j else u / 4
        insert(
            im,
            angle(n),
            (62, 661, 900, 720),
            1.02 + 0.16 * smooth(v),
            1 if j == 2 else 0.36 + 0.3 * v,
        )
        if j == 3:
            for k in range(14):
                x = 214 + k * 46
                rule(
                    d,
                    x,
                    1447,
                    x + 29,
                    orange if k < 14 * ease(u / 3.26) else "#484343",
                    6,
                )
    if rev and j == 2:
        rule(d, 155, 1447, 870, "#47352e", 6)
        rule(d, 155, 1447, 155 + 715 * smooth(u / 1.6), orange, 6)
    elif j != 3:
        mid(
            d,
            1465,
            [
                "GPS   /   TRAIL 04",
                "01    •    HANDHELD",
                "02    •    LOCAL STORAGE",
                "03",
                "04    •    SAVED TRACK",
                "DESIGN BY VIDEOSTAR",
            ][j],
            31,
            "#c5bfba",
            "m",
        )
    footer(d, time, "THE POCKET COMPUTER", orange, "#47352e")
    return im


ink = "#182036"
blue = "#263ec4"
paper = "#fffdf7"
vermilion = "#ce3b23"


@lru_cache(1)
def slip():
    im = Image.new("RGBA", (920, 530))
    d = ImageDraw.Draw(im)
    box(d, 60, 46, 800, 395, paper, 13)
    for x in range(60, 860, 25):
        d.polygon([(x, 427), (x + 12, 454), (x + 25, 427)], paper)
    shade = Image.new("RGBA", im.size, ink)
    shade.putalpha(
        im.getchannel("A")
        .filter(ImageFilter.GaussianBlur(22))
        .point(lambda x: x * 0.23)
    )
    shade = ImageChops.offset(shade, 3, 19)
    shade.alpha_composite(im)
    return shade


def invoices(t, rev=False, close=None):
    j = min(5, int(t // 4))
    u = t - 4 * j
    im = surface((215, 212, 203), (251, 241, 221), (285, 779), 2.65).copy()
    d = ImageDraw.Draw(im)
    badge(d, 85, 165, "WORKFLOW   /   03", blue, paper)
    text(d, 931, 194, "THE INVISIBLE EMPLOYEE", 28, ink, "m", "rm")
    title, sub = [
        ("One invoice.", "Pay twice?"),
        ("Two files.", "Different names."),
        ("Look inside.", "Same supplier and ID."),
        ("Same total.", "Flag the copy."),
        ("On hold.", "You decide."),
        ("Still copying", "and pasting?"),
    ][j]
    if j == 5 and close:
        title, sub = "Your turn.", close
    pop(d, 75, 317, title, 122, ink, u + 0.25)
    pop(d, 79, 447, sub, 121, blue, u + 0.33, face="i", limit=867)
    if j < 4:
        for k in range(2):
            card = slip().copy()
            c = ImageDraw.Draw(card)
            badge(c, 105, 80, ["01", "02"][k], ink, paper)
            filename = ["INV-1048.pdf", "resend.pdf"][k]
            if j == 1:
                length = round(441 * ease((u - 0.61 * k) / 0.83))
                box(c, 207, 73, length, 77, "#ffda75", 7)
            text(c, 221, 106, filename, 47 if j == 1 else 37, ink, "m")
            rule(c, 103, 163, 816, "#c3c0b9", 2)
            for i, (x, width, txt) in enumerate(
                [(105, 321, "North Mill"), (492, 310, "INV-1048")]
            ):
                if j >= 2:
                    length = round(
                        width * ease((t - 8.29 - 0.76 * i - 0.12 * k) / 0.55)
                    )
                    box(c, x - 6, 185, length, 67, "#d9e5ff", 7)
                text(c, x, 215, txt, 48, blue if j >= 2 else ink)
            text(c, 100, 338, "$4,800.00", 87, ink, "s")
            if j == 3 and k == 1 and u >= 0.45:
                a = 1 + 0.095 * (1 - ease((u - 0.45) / 0.18))
                box(
                    c,
                    681 - 125 * a,
                    335 - 49 * a,
                    250 * a,
                    98 * a,
                    None,
                    7,
                    vermilion,
                    7,
                )
                text(c, 681, 334, "REVIEW", 51 * a, vermilion, "b", "mm")
            side = 2 * k - 1
            lean = 1 - smooth((t - 3.7) / 0.86)
            tilt = side * (lean * 4 + 0.49 * sin(2 * t + k))
            x = round(52 + side * 32 * lean)
            y = round(
                558
                + 431 * k
                + 9 * sin(t * 2 + k)
                + side * 19 * (1 - ease((t - 0.45 * k) / 0.62))
            )
            card = card.rotate(tilt, Image.Resampling.BICUBIC)
            im.paste(card, (x, y), card)
    elif j == 4:
        box(d, 83, 702, 851, 648, paper, 34)
        badge(d, 131, 769, "POSSIBLE DUPLICATE", vermilion, paper)
        text(d, 130, 924, "North Mill", 67, ink)
        text(d, 129, 1024, "INV-1048    /    $4,800.00", 43, ink, "m")
        rule(d, 129, 1109, 880, "#d0cabc")
        text(d, 130, 1220, "Awaiting review", 58, blue)
        circ(d, 823, 1221, 46, None, blue, 6)
        for h in [u * 3, u * 0.25 + 2.2]:
            d.line((823, 1221, 823 + 32 * sin(h), 1221 - 32 * cos(h)), blue, 6)
    else:
        for k in range(3):
            y = 757 + 195 * k
            x = 85 + round(148 * (1 - ease((u - k * 0.22) / 0.6)))
            box(d, x, y, 836, 167, blue if k == 2 else paper, 21)
            text(
                d,
                x + 48,
                y + 82,
                ["Copy invoice", "Check for duplicates", "Ask for review"][k],
                62,
                paper if k == 2 else ink,
            )
            text(
                d, x + 770, y + 83, str(k + 1), 46, paper if k == 2 else blue, "m", "rm"
            )
    footer(d, t, "SIMULATED INVOICE WORKFLOW", ink, "#aea899")
    return im
