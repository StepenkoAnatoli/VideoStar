from PIL import Image, ImageDraw, ImageFont
import math, os
from pathlib import Path

F = Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))


def font(size):
    return ImageFont.truetype(str(F / "dm-mono/DMMono_400Regular.ttf"), size)


def line(y, x):
    return (
        y
        + 55 * math.sin(x * 0.009 + y * 0.004)
        + 29 * math.sin(x * 0.019 - y * 0.012)
        + 73 * math.cos(x * 0.006 - y * 0.006)
    )


def route(u):
    return 120 + 820 * u + 67 * math.sin(14 * u), 536 - 342 * u + 46 * math.cos(18 * u)


def mapart():
    img = Image.new("RGB", (1152, 648), "#ffab38")
    d = ImageDraw.Draw(img)
    dark = "#24170e"
    for j in range(-180, 900, 16):
        d.line(
            [(x, line(j, x)) for x in range(0, 1160, 3)], "#ad5920", 3 if j % 80 else 5
        )
    for x in range(0, 1152, 64):
        d.line((x, 0, x, 648), "#d78837", 1)
    d.line([route(u / 200) for u in range(201)], dark, 13)
    for u in (0, 0.32, 0.64, 1):
        x, y = route(u)
        d.ellipse((x - 15, y - 15, x + 15, y + 15), "#ffb956", dark, 9)
    d.rectangle((0, 0, 1152, 81), dark)
    d.text(
        (30, 10),
        "TRAIL  04                       OFFLINE",
        font=font(44),
        fill="#ffae3d",
    )
    d.rounded_rectangle((740, 471, 1130, 630), 18, dark)
    d.text((772, 476), "2.4 km", font=font(88), fill="#ffb84f")
    d.text((777, 578), "BACK TO CAMP", font=font(32), fill="#ffb84f")
    return img


if __name__ == "__main__":
    mapart().save("display.png")
