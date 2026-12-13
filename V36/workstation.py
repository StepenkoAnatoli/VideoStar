from engine import *
from PIL import Image, ImageDraw


def workstation(parts):
    dark = paint("131923", 0.3, 0.42)
    steel = paint("575b69", 0.71, 0.26)
    g = []
    box(g, (0, 0, -0.13), (2.296, 1.313, 0.119), steel)
    box(g, (0, 0, -0.021), (2.265, 1.286, 0.052), dark)
    box(g, (0, 0, 0.038), (2.20, 1.22, 0.006), paint("ffffff", light=-7))
    box(g, (0, -1.49, -0.41), (0.235, 0.83, 0.136), steel)
    box(g, (0, -1.817, -0.25), (0.962, 0.041, 0.476), steel)
    box(g, (0, -1.94, 0), (5, 0.077, 4), paint("3b2330", 0.23, 0.63))
    box(g, (0, -1.834, 0.96), (1.64, 0.045, 0.58), dark)
    for i in range(14):
        for j in range(5):
            x = (i - 6.5) * 0.218
            z = 0.52 + 0.205 * j
            box(g, (x, -1.743, z), (0.096, 0.054, 0.091), steel if i > 11 else dark)
            box(g, (x, -1.686, z), (0.037, 0.002, 0.007), paint("76f1ea", light=1))
    for s in [-1, 1]:
        box(g, (s * 2.81, -0.91, 0), (0.365, 0.961, 0.36), dark)
        for j in range(2):
            band(g, (s * 2.81, -0.62 - j * 0.67, 0.376), 0.248, 0.032, steel)
            ball(g, (s * 2.81, -0.62 - j * 0.67, 0.37), (0.22, 0.22, 0.08), dark)
        for j in range(4):
            box(
                g,
                (s * (1.46 + 0.25 * j), 0.02, -2),
                (0.026, 4, 0.029),
                paint("d35922", light=1),
            )
    parts.append((g, lambda t: move(15, 0, 0)))


def stage(t):
    if t < 2.65:
        return 0
    if 5.22 <= t < 7.73:
        return 1
    if 7.73 <= t < 9.86:
        return 2
    if 12.76 <= t:
        return 3
    return -1


def lens(t):
    if stage(t) >= 0:
        u = t - [0, 5.22, 7.73, 12.76][stage(t)]
        return (
            [
                15 + (0.83 if t < 2.65 else -0.34) - 0.155 * u,
                0.32 - 0.13 * u,
                3.72 - 0.225 * u,
            ],
            [15, -0.331, 0],
            47,
        )
    if t < 5.22:
        return (
            [1.96 - 0.37 * (t - 2.65), -0.14, 3.66 - 0.206 * (t - 2.65)],
            [0, -0.39, -0.22],
            44,
        )
    return (
        [-1.12 + 0.327 * (t - 9.86), 0.18, 3.22 + 0.2 * (t - 9.86)],
        [-0.065, -0.423, -0.085],
        42,
    )


@lru_cache(4)
def display(j):
    from film import words
    import json

    data = json.load(open("evidence.json"))["S16"]
    im = Image.new("RGB", (2200, 1220), "#07101d")
    d = ImageDraw.Draw(im)
    teal = "#70edda"
    amber = "#ffbb71"
    white = "#eef6fe"
    for x in [120, 1650]:
        for i in range(24):
            d.line(
                (x, 97 + i * 43, x + 170 + (i * 37) % 243, 97 + i * 43),
                width=6,
                fill="#193247",
            )

    def label(y, txt, size=50, c=white, k=0):
        words(d, 1100, y, txt, size, c, k, "mm", 850)

    label(131, "H O L D S H O R T   /   S16", 35, teal)
    if j in [1, 2]:
        key = "AB"[j - 1]
        block = data[key]
        label(263, "VERSION  " + key + "     choose(False)", 45, amber)
        for i, line in enumerate(block["lines"]):
            if i == 3:
                d.rectangle((684, 635, 1520, 712), fill="#393132")
            words(d, 699, 401 + i * 91, line, 66, amber if i == 3 else white)
        label(993, "→  " + str(block["answer"]), 100, teal if j == 1 else amber, 1)
    else:
        label(323, "CACHE CHECK" if not j else "SAME INPUT", 48, amber)
        label(550, "A  =  B ?" if not j else "A   →   False", 110, white, 1)
        label(751, "Reuse result?" if not j else "B   →   True", 100, teal, 1)
        label(
            982,
            "Python   /   choose(flag)" if not j else "KEEP BOTH VERSIONS",
            50,
            amber,
        )
    return im.tobytes()
