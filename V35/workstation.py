from engine import *
from PIL import Image, ImageDraw
from noir import lens as first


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
    if t < 2.5:
        return 0
    if 4.5 <= t < 6.45:
        return 1
    if 9.21 <= t < 12.09:
        return 2
    return -1


def lens(t):
    j = stage(t)
    if j == 0:
        return (
            [14.02 + 0.39 * t, -0.69 + 0.21 * t, 4.03 - 0.38 * t],
            [15, -0.344, 0],
            50,
        )
    if j == 1:
        return (
            [16.25 - 0.33 * (t - 4.5), 0.53, 3.49 - 0.25 * (t - 4.5)],
            [15, -0.28, 0],
            47,
        )
    if j == 2:
        return (
            [14.54 + 0.34 * (t - 9.21), 0.03, 3.25 + 0.23 * (t - 9.21)],
            [15, -0.31, 0],
            47,
        )
    if 6.45 <= t < 7.44:
        return first(t)
    if t >= 12.09:
        return (
            [-1.69 + 0.15 * (t - 12), 0.125, 3.64 + 0.47 * (t - 12)],
            [0, -0.48, 0],
            43,
        )
    return first(t)


@lru_cache(3)
def display(j, status):
    from film import words

    tex = Image.new("RGB", (2200, 1220), "#080f18")
    d = ImageDraw.Draw(tex)
    blue = "#61e1ff"
    grey = "#8cacc3"
    white = "#e5f3ff"
    for x in (87, 2102):
        for k in range(19):
            d.rectangle((x, k * 65, x + 18, k * 65 + 2), fill=grey)
    for x in (560, 1640):
        d.line((x, 40, x, 1180), fill="#244152", width=3)

    def label(x, y, txt, col=grey, size=29, k=0):
        words(d, x, y, txt, size, col, k)

    label(142, 87, "PROJECT  /  10", blue)
    for i, txt in enumerate(
        [
            "src/",
            "tests/",
            "  holdshort_decisions.py",
            "  fixtures/",
            "release/",
            "  checks",
            "  logs",
        ]
    ):
        label(146, 191 + i * 56, txt)
    label(1701, 87, "EVENTS", blue)
    for i in range(30):
        label(
            1701,
            164 + i * 32,
            "  %02d   %s" % (i + 1, ["task queued", "check", "await", "log"][i % 4]),
            grey,
            22,
        )
    color = ["#62efb1", "#ffb975", "#ff825d"][j]
    label(671, 147, "H O L D S H O R T", white, 32, 1)
    label(1370, 147, "S10", blue)
    d.line((670, 225, 1530, 225), fill=grey, width=2)
    for i, y in enumerate([321, 646, 834]):
        label(
            670,
            y,
            [
                ["AGENT CLAIM", "TASK", "NEXT"],
                ["TEST LOG", "RUNNER", "RESULT"],
                ["HOLDSHORT OUTCOME", "TASK STATE", "TEST EVIDENCE"],
            ][j][i].replace("\u00ad", ""),
            grey,
            33,
        )
    label(
        664, 464, ["All tests passed", "No run found", status.upper()][j], color, 117, 1
    )
    label(670, 719, ["Release check", "unavailable", "completed"][j], white, 57)
    label(670, 908, ["Check the log", "no evidence", "missing"][j], white, 57)
    d.rectangle((672, 1024, 1525, 1031), fill=color)
    return tex.tobytes()
