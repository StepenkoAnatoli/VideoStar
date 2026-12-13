from engine import *
from PIL import Image, ImageDraw


def lens(t):
    if t >= 14.94:
        u = t - 14.94
        return (
            [-3.82 + 0.59 * u, 1.02, 3.42 + 0.52 * u],
            [-2.77 + 1.08 * u, 1.43, 0.47],
            43,
        )
    if t < 2.39:
        return [-1.22 + 0.42 * t, 0.23, 4.61 - 0.413 * t], [0, -0.241, 0], 47
    if t < 4.96:
        u = t - 2.39
        return [0.84 - 0.39 * u, -0.46, 3.97 - 0.29 * u], [0.034, -1.57, 1.65], 43
    if t < 6.53:
        return [1.12 - 0.48 * (t - 5), -0.312, 3.58], [0.18, -0.29, 0.14], 41
    if t < 8.59:
        return [-0.3 + 0.21 * (t - 7), 0.471, 5.84], [0.1, -0.922, 0.34], 48
    if t < 10.53:
        return [0.923 - 0.34 * (t - 9), 0.13, 4.46], [0.22, -0.53, 0.11], 44
    if t < 12.44:
        u = ease(t, 10.53, 12.44)
        from perform import flight

        tgt = flight(t)[:3, 3]
        return (
            tgt + [0.87 - 1.43 * u, 0.29, 3.48 + 0.82 * u],
            tgt + [0.03, -0.11, 0],
            46,
        )
    if t < 14.1:
        return [1.45 - 0.36 * (t - 12.44), 0.21, 4.48], [0.41, -0.77, 1.11], 42
    return (
        [0.94 - 0.42 * (t - 14.1), 0.14, 4.66 + 0.54 * (t - 14.1)],
        [0.083, -0.45, 0.43],
        44,
    )


def insert(im, t, w):
    from film import words

    # The same job identifier survives the lost acknowledgement.
    d = ImageDraw.Draw(im)
    k = w / 1080

    def text(x, y, msg, size, col, kind=0, anchor="lm"):
        words(d, x * k, y * k, msg, round(size * k), col, kind, anchor, round(975 * k))

    def square(x, y, r, b, c):
        d.rectangle((x * k, y * k, r * k, b * k), fill=c)

    if t < 14.1:
        square(358, 151, 722, 227, "#130e29")
        text(
            540,
            188,
            "T − %02d.%02d" % (int(16 - t), int(((16 - t) % 1) * 100)),
            43,
            "#ffdf6d",
            0,
            "mm",
        )
    if 2.39 <= t < 4.96:
        square(132, 312, 948, 455, "#20163c")
        text(180, 358, "RENDER  01     /     SENT", 39, "#fff1bb")
        text(180, 407, "Confirmation missing", 37, "#fa8495")
    if 6.53 <= t < 8.59:
        square(168, 1117, 912, 1259, "#120d29")
        text(540, 1186, "RETRY   /   PAUSED", 51, "#ffdf6d", 1, "mm")
    if 10.53 <= t < 14.1:
        for x in [62, 1018]:
            square(x - 21, 333, x + 21, 1334, "#16112c")
            for j in range(15):
                y = 350 + (j * 66 + int(t * 143)) % 961
                square(x - 10, y, x + 10, y + 27, "#ffefbe")
        square(256, 294, 824, 366, "#15122c")
        text(
            540,
            330,
            "JOB 01   /   " + ("FOUND" if t >= 11.79 else "LOOKUP"),
            36,
            "#fff5b3",
            0,
            "mm",
        )
    if 14.1 <= t < 14.94:
        for j in range(47):
            x = (j * 109 + int(61 * t)) % 1080
            y = (j * 467 + int(446 * (t - 14.1))) % 1920
            if x < 260 or x > 812:
                square(x, y, x + 8, y + 19, ["#ffc945", "#e0336e", "#fff1c7"][j % 3])
