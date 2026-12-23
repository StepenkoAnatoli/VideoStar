"""Painters for the cast. Each takes the character's "look" (its colours, from the comic file), a
pose in plain numbers (mouth, blink, mood, sway ...) and the scene's light, so the film can move a
face without a new drawing, and the same look gives the same person in every panel.

A figure is drawn twice over: its own flat colours, and the shapes the lamp reaches (cel shading:
light has an edge). Lit.done() puts the two together in the scene's light.
"""
from __future__ import annotations
import math
import cv2
import numpy as np
from .art import painter
from .draw import Canvas, mix

INK = "#0b0d14"
NIGHT = {"ambient": (0.42, 0.48, 0.62)}


class Lit:
    """Three canvases over one another: colour (c), where the lamp's light falls (g), and what shines by itself
    whatever the light (e): the glint in an eye."""

    def __init__(self, w: float, h: float, scale: float):
        self.c, self.g, self.e = Canvas(w, h, scale), Canvas(w, h, scale), Canvas(w, h, scale)

    def lit(self, pts, k: float = 1.0, smooth: bool = True):
        (self.g.curve(pts) if smooth else self.g.poly(pts)).fill("#ffffff", k)

    def done(self, light: dict | None) -> np.ndarray:
        """light: {"ambient": (r, g, b) left by the night, "lamp": {"color", "power", "at": (x, y) shares of the
        picture, "reach": share of its height}, "rims": [{"from": (dx, dy), "color", "power", "width"}]}."""
        light = {**NIGHT, **(light or {})}
        img, h, w = self.c.array(), self.c.h, self.c.w
        f, a = img[..., :3].astype(np.float32), img[..., 3].astype(np.float32) / 255
        gain = np.empty((h, w, 3), np.float32)
        gain[:] = light["ambient"][::-1]
        lamp = light.get("lamp")
        if lamp and lamp.get("power", 1) > 0:
            k = self.g.array()[..., 3].astype(np.float32) / 255
            if "at" in lamp:
                yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
                d = np.sqrt((xx - lamp["at"][0] * w) ** 2 + (yy - lamp["at"][1] * h) ** 2) / (lamp.get("reach", 1.0) * h)
                k = k * (0.25 + 0.75 * np.clip(1 - d, 0, 1))
            gain += (k * lamp.get("power", 1.0))[..., None] * np.array(lamp["color"][::-1], np.float32)
        out = f * gain
        for rim in light.get("rims", []):
            if rim.get("power", 1) > 0:
                n = rim.get("width", 6) * h / 1000
                m = np.float32([[1, 0, -rim["from"][0] * n], [0, 1, -rim["from"][1] * n]])
                edge = np.clip(a - cv2.warpAffine(a, m, (w, h)), 0, 1)
                out += (edge * rim.get("power", 1.0) * 255)[..., None] * np.array(rim["color"][::-1], np.float32)
        img[..., :3] = np.minimum(np.clip(out, 0, 255), img[..., 3:].astype(np.float32)).astype(np.uint8)     # premultiplied: never above alpha
        shine = self.e.array()
        inv = cv2.merge([255 - shine[..., 3]] * 4)
        return cv2.add(shine, cv2.multiply(img, inv, scale=1 / 255))


def _eye(c: Canvas, cx, cy, s, look, open_=1.0, gaze=(0.0, 0.0), fear=0.0, line=INK, size=1.0, shine: Canvas | None = None):
    """One big eye. s: 1 for the eye on the picture's right, -1 for the left."""
    low = [(-52, 10), (-30, 26), (0, 33), (35, 26), (60, -4)]
    up = [(-52, 10), (-25, -28), (8, -38), (40, -22), (60, -4)]
    e, z = open_ * (1 + 0.22 * fear), size
    lows = lambda x: float(np.interp(x, [p[0] for p in low], [p[1] for p in low]))
    top = [(cx + s * x * z, cy + z * (y if i in (0, 4) else lows(x) * (1 - e) + y * e)) for i, (x, y) in enumerate(up)]
    bot = [(cx + s * x * z, cy + y * z) for x, y in low]
    if open_ < 0.14:
        c.curve(bot, False).stroke(line, 8 * z)
        for k in (1, 2, 3):
            c.poly([bot[k], (bot[k][0] + s * 6 * z, bot[k][1] + 12 * z)], False).stroke(line, 4 * z)
        return
    shape = top + bot[-2:0:-1]
    c.c.save()
    c.curve(shape).fill("#ebe7dc", keep=True).clip()
    r = (37 - 7 * fear) * z
    ix, iy = cx + gaze[0] * 15 * z, cy - 3 * z + gaze[1] * 10 * z
    c.ellipse(ix, iy, r, r * 1.04).fill(look["eye_dark"])
    c.c.save()
    c.ellipse(ix, iy, r, r * 1.04).clip()
    c.ellipse(ix, iy + r * 0.55, r * 0.95, r * 0.75).fill(look["eye"])
    c.ellipse(ix, iy + r * 0.8, r * 0.6, r * 0.4).fill(look["eye_light"])
    c.c.restore()
    c.ellipse(ix, iy, r, r * 1.04).stroke("#2a1206", 3.5 * z)
    c.ellipse(ix, iy, (16 - 7 * fear) * z, (17 - 7 * fear) * z).fill("#160a04")
    c.curve([(x, y + 13 * z) for x, y in top], False).stroke("#2b1a22", 16 * z, 0.35)          # the lid's shadow on the eye
    c.ellipse(ix - 13 * z, iy - 14 * z, 9.5 * z, 8 * z).fill("#ffffff")
    c.ellipse(ix + 12 * z, iy + 13 * z, 4.5 * z, 4 * z).fill("#ffffff", 0.9)
    c.c.restore()
    if shine is not None and open_ > 0.5:
        shine.ellipse(ix - 13 * z, iy - 14 * z, 9.5 * z, 8 * z).fill("#ffffff", 0.9)
        shine.ellipse(ix + 12 * z, iy + 13 * z, 4.5 * z, 4 * z).fill("#ffffff", 0.7)
    c.curve(top, False).stroke(line, 9.5 * z)
    ox, oy = top[-1]
    c.poly([(ox - s * 14 * z, oy - 9 * z), (ox + s * 16 * z, oy - 16 * z), (ox + s * 2 * z, oy + 3 * z)]).fill(line)
    c.curve(bot[2:], False).stroke(line, 3.2 * z)
    c.curve([(cx + s * x * z, cy + (y - 16 * e - 6) * z) for x, y in up[1:4]], False).stroke(look["skin_line"], 2.6 * z, 0.7)


def _mouth(c: Canvas, x, y, open_, wide, mood, line, size=1.0):
    w = (26 + 10 * wide - 6 * open_ * (1 - wide)) * size
    if open_ < 0.08:
        d = 4 * mood * size
        c.curve([(x - w, y + d), (x - w * 0.4, y - 1), (x + w * 0.4, y - 1), (x + w, y + d)], False).stroke(line, 4.2 * size)
        c.curve([(x - 12 * size, y + 14 * size), (x + 12 * size, y + 14 * size)], False).stroke(line, 2.4 * size, 0.4)
        return
    hgt = (10 + 50 * open_) * size
    drop = 5 * mood * size                              # a set mouth keeps its corners down even when it opens
    shape = [(x - w, y + drop, 1), (x - w * 0.5, y - 6 * size), (x + w * 0.5, y - 6 * size), (x + w, y + drop, 1), (x + w * 0.7, y + hgt * 0.8), (x, y + hgt), (x - w * 0.7, y + hgt * 0.8)]
    c.c.save()
    c.curve(shape).fill("#3a1216", keep=True).clip()
    c.ellipse(x, y + hgt * 1.05, w * 0.62, hgt * 0.45).fill("#c05a62")
    c.poly([(x - w, y - 8 * size), (x + w, y - 8 * size), (x + w, y + min(11 * size, hgt * 0.3)), (x - w, y + min(11 * size, hgt * 0.3))]).fill("#f3efe6")
    c.c.restore()
    c.curve(shape).stroke(line, 3.6 * size)


@painter
def courier_bust(look: dict, scale: float = 1.0, mouth: float = 0.0, wide: float = 0.0, blink: float = 0.0, mood: float = 1.0,
                 gaze=(0.0, 0.0), turn: float = 0.3, sway: float = 0.0, light: dict | None = None) -> np.ndarray:
    """Head and shoulders, facing us. mood: 1 set and stubborn, -1 afraid. sway: wind in hair and scarf, about -1..1."""
    p, L, fear = Lit(1000, 1250, scale), look, max(0.0, -mood)
    c, sw, t = p.c, sway, turn
    hair, skin, shade = L["hair"], L["skin"], L["skin_shade"]
    # scarf tail in the wind, hood, back hair
    tail = [(380, 905), (270, 880 + 14 * sw), (170, 905 + 34 * sw), (70, 868 + 60 * sw), (8, 800 + 80 * sw, 1), (40, 905 + 76 * sw, 1), (120, 958 + 52 * sw), (230, 950 + 22 * sw), (370, 962)]
    c.curve(tail).ink(L["scarf_shade"], INK, 5)
    c.curve([(262, 985), (292, 862), (380, 795), (620, 795), (708, 862), (738, 985)]).ink(L["cloak_shade"], INK, 5)
    tips = lambda pts: [(x + sw * 22 * max(0, (y - 480) / 320), y, *r) for x, y, *r in pts]
    back = tips([(500, 186), (642, 204), (748, 292), (792, 430), (806, 580), (812, 700), (838, 792, 1), (790, 770, 1), (772, 838, 1), (728, 790, 1), (700, 842, 1), (668, 800, 1),
                 (332, 800, 1), (300, 842, 1), (272, 790, 1), (228, 838, 1), (210, 770, 1), (162, 792, 1), (188, 700), (194, 580), (208, 430), (252, 292), (358, 204)])
    c.curve(back).ink(hair, INK, 5)
    # neck, cloak, strap, scarf
    c.poly([(450, 740), (446, 900), (554, 900), (550, 740)]).fill(shade)
    cloak = [(96, 1260, 1), (140, 1090), (235, 990), (380, 930), (620, 930), (765, 990), (860, 1090), (904, 1260, 1)]
    c.curve(cloak).ink(L["cloak"], INK, 5)
    c.curve([(140, 1090), (235, 990), (380, 930), (420, 1010), (300, 1075), (215, 1260, 1), (96, 1260, 1)]).fill(L["cloak_shade"], 0.9)
    c.curve([(620, 1010), (700, 1060), (760, 1150), (790, 1260)], False).stroke(L["cloak_shade"], 6)
    c.poly([(640, 948), (712, 975), (430, 1260), (345, 1260)]).ink(L["strap"], INK, 4)
    wrap = [(318, 938), (338, 852), (425, 822), (500, 838), (575, 822), (662, 852), (682, 938), (648, 996), (500, 1022), (352, 996)]
    c.curve(wrap).ink(L["scarf"], INK, 5)
    c.curve([(340, 900), (430, 932), (500, 940), (575, 930), (660, 896)], False).stroke(L["scarf_shade"], 7)
    c.curve([(415, 994), (452, 962), (468, 940)], False).stroke(L["scarf_shade"], 5)
    # head
    head = [(500, 232), (392, 256), (316, 330), (288, 440), (294, 548), (318, 632), (356 + 5 * t, 708), (424 + 10 * t, 776), (500 + 14 * t, 808),
            (576 + 10 * t, 776), (644 + 5 * t, 708), (682, 632), (706, 548), (712, 440), (684, 330), (608, 256)]
    c.curve(head).ink(skin, INK, 5)
    c.c.save()
    c.curve(head).clip()
    c.curve([(280, 430), (294, 548), (322, 640), (368, 718), (432, 780), (486, 802), (414, 722), (356, 632), (338, 540), (344, 430)]).fill(shade)      # the far cheek falls away
    c.curve([(280, 520, 1), (300, 545, 1), (335, 480, 1), (365, 560, 1), (410, 487, 1), (445, 553, 1), (492, 483, 1), (530, 565, 1), (575, 487, 1), (612, 550, 1), (655, 480, 1),
             (690, 540, 1), (720, 495, 1), (720, 300, 1), (280, 300, 1)]).fill(shade, 0.9)                                                               # the fringe's shadow
    c.c.restore()
    ex, ey = 500 + 16 * t, 572
    for s in (-1, 1):
        _eye(c, ex + s * 96, ey, s, L, 1 - blink, gaze, fear, shine=p.e)
        bx, by = ex + s * 96, ey - 80 - 10 * fear
        inner = 13 * max(mood, 0) - 22 * fear
        c.curve([(bx - s * 50, by + inner), (bx + s * 5, by - 14), (bx + s * 66, by - 2 + 6 * fear)], False).stroke(hair, 11)
    c.poly([(ex + 96 + 22, ey - 112), (ex + 96 + 34, ey - 62)], False).stroke(mix(skin, "#ffffff", 0.35), 5)     # the scar through her left brow
    nx = 500 + 30 * t
    c.curve([(nx + 4, 642), (nx + 13, 668), (nx + 1, 675)], False).stroke(L["skin_line"], 3.4)
    c.poly([(nx - 14, 678), (nx + 1, 675), (nx - 2, 660)]).fill(shade, 0.8)
    _mouth(c, 500 + 22 * t, 726, max(mouth, 0.16 * fear), wide, abs(mood), L["skin_line"])
    # hair in front: side locks, fringe with its copper streak, shine
    for s in (-1, 1):
        m = lambda x: 500 + s * (x - 500)
        c.curve([(m(716), 420), (m(748), 540), (m(744), 640), (m(716) + sw * 16, 742, 1), (m(708) + sw * 6, 640), (m(696), 540), (m(688), 470)]).ink(hair, INK, 4.5)
    fringe = [(278, 400), (285, 470, 1), (300, 520, 1), (335, 455, 1), (365, 535, 1), (410, 462, 1), (445, 528, 1), (492, 458, 1), (530, 540, 1), (575, 462, 1), (612, 525, 1),
              (655, 455, 1), (690, 515, 1), (715, 470, 1), (722, 400), (700, 300), (620, 222), (500, 196), (380, 222), (300, 300)]
    c.curve(fringe).fill(hair)
    c.curve(fringe[1:14], False).stroke(INK, 4.5)
    c.curve([(492, 458, 1), (530, 540, 1), (575, 462, 1), (566, 330), (540, 236), (506, 228), (512, 340)]).ink(L["streak"], INK, 3.5)
    # where the lantern at her chest reaches: up under chin, cheeks and brows; the front of scarf and cloak
    p.lit(head, 0.5)
    p.lit([(300, 640), (392, 628), (452, 660), (500, 648), (552, 660), (612, 628), (700, 640), (640, 726), (570, 786), (500, 810), (430, 786), (362, 726)], 0.5)
    for s in (-1, 1):
        p.lit([(ex + s * 40, ey - 52), (ex + s * 100, ey - 66), (ex + s * 150, ey - 50), (ex + s * 100, ey - 46)], 0.4)
    p.lit([(nx - 20, 660), (nx + 8, 650), (nx + 20, 672), (nx, 684)], 0.9)
    p.lit(wrap, 0.5)
    p.lit([(330, 950), (500, 985), (670, 950), (648, 996), (500, 1022), (352, 996)], 1.0)
    p.lit([(250, 1040), (500, 1000), (750, 1040), (840, 1260), (160, 1260)], 0.75)
    p.lit(tail, 0.3)
    for s in (-1, 1):
        m = lambda x: 500 + s * (x - 500)
        p.lit([(m(708), 640), (m(744), 640), (m(716), 742)], 0.6)
        p.lit([(m(668), 800), (m(700), 842), (m(728), 790), (m(772), 838), (m(790), 770), (m(838), 792), (m(800), 740), (m(690), 760)], 0.5, False)
    return p.done(light)


@painter
def courier_back(look: dict, scale: float = 1.0, sway: float = 0.0, run: float = 0.0, stride: float = 0.0, lantern: bool = True,
                 light: dict | None = None) -> np.ndarray:
    """The whole girl from behind, lantern held out at her right. run: 0 standing, 1 running; stride: the legs' swing, -1..1."""
    p, L = Lit(600, 1100, scale), look
    c, sw = p.c, sway
    # legs and boots
    for s, ph in ((-1, stride), (1, -stride)):
        x, lift = 300 + s * 42, 34 * run * max(ph, 0)
        kick = 26 * run * ph
        c.poly([(x - 30, 700), (x + 30, 700), (x + 24 + kick * 0.3, 960 - lift), (x - 24 + kick * 0.3, 960 - lift)]).ink(L["trousers"], INK, 4)
        c.curve([(x - 30 + kick * 0.3, 940 - lift), (x + 30 + kick * 0.3, 940 - lift), (x + 34 + kick * 0.4, 1040 - lift), (x - 34 + kick * 0.4, 1040 - lift)]).ink(L["boots"], INK, 4)
    # arm and lantern
    c.curve([(392, 372), (470, 410), (530, 540), (522, 640), (486, 640), (466, 560), (372, 470)]).ink(L["cloak_shade"], INK, 4)
    c.ellipse(506, 652, 20, 18).ink(L["skin"], INK, 3.5)
    if lantern:
        c.poly([(506, 668), (506, 700)], False).stroke("#2a2018", 5)
        c.poly([(479, 700), (533, 700), (525, 716), (487, 716)]).ink("#3a2a18", INK, 3)
        c.poly([(487, 716), (525, 716), (529, 790), (483, 790)]).ink("#ffcf70", INK, 3)
        c.ellipse(506, 756, 11, 22).fill("#fff3c8")
        c.poly([(479, 790), (533, 790), (527, 806), (485, 806)]).ink("#3a2a18", INK, 3)
    # scarf tails, cloak, hood, hair
    c.curve([(250, 300), (170, 300 + 16 * sw), (90, 330 + 40 * sw), (30, 300 + 64 * sw, 1), (60, 380 + 60 * sw, 1), (130, 388 + 36 * sw), (240, 360)]).ink(L["scarf_shade"], INK, 4)
    hem = 26 * sw + 40 * run
    cloak = [(228, 300), (176, 420), (150 - hem * 0.6, 600), (118 - hem, 772, 1), (200 - hem * 0.5, 748, 1), (262, 792, 1), (330, 752, 1), (398 + hem * 0.3, 790, 1), (470 + hem * 0.6, 748, 1), (440, 600), (420, 420), (372, 300)]
    c.curve(cloak).ink(L["cloak"], INK, 5)
    c.curve([(228, 300), (176, 420), (150 - hem * 0.6, 600), (118 - hem, 772, 1), (200 - hem * 0.5, 748, 1), (240, 600), (262, 420), (290, 300)]).fill(L["cloak_shade"], 0.9)
    c.curve([(330, 752), (338, 600), (330, 440)], False).stroke(L["cloak_shade"], 5)
    c.curve([(205, 318), (230, 262), (300, 246), (370, 262), (395, 318), (350, 352), (300, 360), (250, 352)]).ink(L["cloak_shade"], INK, 4.5)
    c.curve([(212, 300), (240, 268), (300, 256), (360, 268), (388, 300), (340, 322), (300, 326), (260, 322)]).ink(L["scarf"], INK, 4)
    tips = lambda pts: [(x + sw * 12 * max(0, (y - 150) / 120), y, *r) for x, y, *r in pts]
    c.curve(tips([(300, 60), (372, 78), (410, 140), (416, 216), (430, 270, 1), (396, 256, 1), (378, 290, 1), (346, 262, 1), (318, 296, 1), (292, 262, 1), (262, 292, 1), (238, 258, 1),
                  (206, 276, 1), (184, 216), (190, 140), (228, 78)])).ink(L["hair"], INK, 5)
    c.curve([(296, 66), (318, 70), (330, 150), (318, 230), (300, 150)]).fill(L["streak"], 0.9)
    # the lantern is ahead of her and to the right: it catches that edge of everything
    p.lit([(420, 420), (440, 600), (470 + hem * 0.6, 748), (398 + hem * 0.3, 790), (372, 600), (372, 300)], 0.9)
    p.lit([(420, 400), (470, 410), (530, 540), (522, 640), (500, 560), (440, 470)], 1.0)
    p.lit([(330, 700), (372, 700), (366, 1040), (340, 1040)], 0.8, False)
    p.lit([(372, 78), (410, 140), (416, 216), (430, 270), (396, 256), (386, 140)], 0.6)
    if lantern:
        p.lit([(476, 690), (536, 690), (536, 810), (476, 810)], 3.0, False)
    return p.done(light)


@painter
def warden_bust(look: dict, scale: float = 1.0, mouth: float = 0.0, blink: float = 0.0, sway: float = 0.0, drip: float = 0.0, glare: float = 0.0,
                light: dict | None = None) -> np.ndarray:
    """The warden's face under his hat: one living eye, one blind, and a beard that moves when he speaks."""
    p, L = Lit(1000, 1250, scale), look
    c, sw, jaw = p.c, sway, 20 * mouth
    coat, grey = L["coat"], L["beard"]
    # shoulders, collar
    c.curve([(-20, 1260, 1), (0, 1000), (120, 900), (330, 850), (670, 850), (880, 900), (1000, 1000), (1020, 1260, 1)]).ink(coat, INK, 6)
    c.curve([(-20, 905), (60, 835), (190, 800), (300, 850), (330, 960), (240, 1040), (60, 1060), (-20, 1040)]).ink(L["iron"], INK, 5)          # the pauldron
    for y in (880, 960):
        c.curve([(-10, y + 40), (120, y - 20), (300, y + 20)], False).stroke(mix(L["iron"], "#000000", 0.45), 5)
    for s in (-1, 1):
        m = lambda x: 500 + s * (x - 500)
        c.curve([(m(690), 1260, 1), (m(742), 930), (m(700), 720), (m(640), 660), (m(600), 800), (m(560), 1260, 1)]).ink(mix(coat, "#000000", 0.25), INK, 5)
    # head
    head = [(500, 400), (380, 420), (318, 500), (310, 640), (340, 760), (420, 830), (500, 850), (580, 830), (660, 760), (690, 640), (682, 500), (620, 420)]
    c.curve(head).ink(L["skin"], INK, 5)
    c.c.save()
    c.curve(head).clip()
    c.poly([(280, 380), (720, 380), (720, 640), (600, 668), (500, 648), (400, 668), (280, 640)]).fill(L["skin_shade"])                           # the brim's shadow
    c.c.restore()
    # the eyes: his right is alive, his left is blind and scarred
    ex, ey = 500, 612
    lid = [(ex - 152, ey + 6), (ex - 104, ey - 22 * (1 - blink)), (ex - 56, ey + 6), (ex - 104, ey + 16)]
    c.c.save()
    c.curve(lid).fill("#d9d4c6", keep=True).clip()
    c.ellipse(ex - 104 + 6 * glare, ey + 2, 21, 21).fill("#27405e")
    c.ellipse(ex - 104 + 6 * glare, ey + 4, 15, 14).fill(L["eye"])
    c.ellipse(ex - 104 + 6 * glare, ey + 2, 8, 8).fill("#0b0d14")
    c.ellipse(ex - 111 + 6 * glare, ey - 5, 5, 4).fill("#ffffff")
    c.c.restore()
    if blink < 0.5:
        p.e.ellipse(ex - 111 + 6 * glare, ey - 5, 5.5, 4.5).fill("#ffffff", 0.95)
        p.e.ellipse(ex - 104 + 6 * glare, ey + 6, 13, 9).fill(L["eye"], 0.35)
    c.curve([(ex - 156, ey + 4), (ex - 104, ey - 26 * (1 - blink) + 2), (ex - 52, ey + 8)], False).stroke(INK, 8)
    c.curve([(ex - 150, ey + 10), (ex - 104, ey + 19), (ex - 60, ey + 10)], False).stroke(INK, 3.5)
    c.curve([(ex + 56, ey + 4), (ex + 104, ey - 12), (ex + 150, ey + 4), (ex + 104, ey + 12)]).fill("#9aa3a8")
    c.curve([(ex + 52, ey + 6), (ex + 104, ey - 14), (ex + 154, ey + 2)], False).stroke(INK, 7)
    c.curve([(ex + 84, ey - 96), (ex + 112, ey - 10), (ex + 100, ey + 84)], False).stroke(mix(L["skin"], "#ffffff", 0.3), 6)
    for s in (-1, 1):
        c.curve([(ex + s * 40, ey - 22 + 8 * glare, 1), (ex + s * 100, ey - 52), (ex + s * 176, ey - 30, 1), (ex + s * 110, ey - 26)]).ink(grey, INK, 4)
    c.curve([(478, 620), (462, 720), (430, 752), (500, 772), (570, 752), (538, 720), (522, 620)]).ink(L["skin"], INK, 4.5)                      # a big nose
    c.curve([(462, 720), (430, 752), (500, 772), (500, 740)]).fill(L["skin_shade"], 0.8)
    # mouth, beard (it drops with the jaw), moustache
    c.ellipse(500, 800 + jaw * 0.6, 62, 10 + 30 * mouth).fill("#1c0b0d")
    beard = [(322, 650), (300, 800 + jaw), (330, 960 + jaw), (410, 1110 + jaw), (500 + 10 * sw, 1215 + jaw, 1), (590, 1110 + jaw), (670, 960 + jaw), (700, 800 + jaw), (678, 650),
             (640, 770 + jaw), (570, 812 + jaw * 1.2), (500, 822 + jaw * 1.4), (430, 812 + jaw * 1.2), (360, 770 + jaw)]
    c.curve(beard).ink(grey, INK, 5)
    for x in (400, 450, 500, 550, 600):
        c.curve([(x, 850 + jaw), (500 + (x - 500) * 0.8, 980 + jaw), (500 + (x - 500) * 0.3 + 8 * sw, 1130 + jaw)], False).stroke(mix(grey, "#000000", 0.35), 4.5)
    for y in (1080, 1130):
        w = (1215 - y) * 0.62
        c.poly([(500 - w, y + jaw), (500 + w, y + jaw), (500 + w - 6, y + 22 + jaw), (500 - w + 6, y + 22 + jaw)]).ink(L["brass"], INK, 3.5)
    c.curve([(500, 760), (410, 770), (340, 838 + 4 * mouth, 1), (430, 812), (500, 800 - 4 * mouth), (570, 812), (660, 838 + 4 * mouth, 1), (590, 770)]).ink(mix(grey, "#ffffff", 0.12), INK, 5)
    # hat: we look up under the brim
    brim = [(20, 470 + 10 * sw), (190, 392), (500, 362), (810, 392), (980, 470 - 10 * sw), (830, 560), (500, 590), (170, 560)]
    c.curve(brim).ink(L["hat"], INK, 6)
    c.curve([(170, 560), (500, 590), (830, 560), (700, 520), (500, 536), (300, 520)]).fill(mix(L["hat"], "#000000", 0.5))
    c.curve([(318, 410, 1), (336, 190), (420, 120), (580, 120), (664, 190), (682, 410, 1), (500, 380)]).ink(L["hat"], INK, 6)
    c.curve([(322, 360, 1), (500, 330), (678, 360, 1), (680, 400, 1), (500, 372), (320, 400, 1)]).ink(L["band"], INK, 3.5)
    for i, x in enumerate((210, 505, 800)):                                                                                                   # rain off the brim
        ph = (drip + i * 0.37) % 1.0
        y0 = 552 + (30 if i == 1 else 0) + ph * ph * 620
        c.poly([(x, y0), (x, y0 + 30 + 60 * ph)], False).stroke("#a9c4e0", 4, 0.75 * (1 - ph))
    # lantern light from below and in front: under the brim, the beard, the nose
    p.lit([(190, 540), (500, 572), (810, 540), (700, 520), (500, 536), (300, 520)], 0.9)
    p.lit(beard, 0.45)
    p.lit([(360, 900 + jaw), (500, 860 + jaw), (640, 900 + jaw), (590, 1110 + jaw), (500, 1215 + jaw), (410, 1110 + jaw)], 0.9)
    p.lit([(440, 742), (500, 730), (560, 742), (500, 772)], 1.0)
    p.lit([(120, 1000), (330, 900), (670, 900), (880, 1000), (900, 1260), (100, 1260)], 0.5)
    return p.done(light)


@painter
def warden_full(look: dict, scale: float = 1.0, sway: float = 0.0, lift: float = 0.0, lean: float = 0.0, shield: float = 0.0, back: bool = False,
                pole: bool = True, mouth: float = 0.0, light: dict | None = None) -> np.ndarray:
    """The warden standing, pole in his left hand. lift: the pole raised off the ground (0..1); lean: the pole swung
    across him, in degrees; shield: his free arm thrown up before his face (0..1)."""
    p, L = Lit(900, 1800, scale), look
    c, sw = p.c, sway
    coat, grey = L["coat"], L["beard"]
    dark = mix(coat, "#000000", 0.3)
    hem = 30 * sw
    c.curve([(340, 1660, 1), (300, 1722), (318, 1746, 1), (440, 1746, 1), (436, 1660, 1)]).ink(L["boots"], INK, 5)
    c.curve([(464, 1660, 1), (460, 1746, 1), (582, 1746, 1), (600, 1722), (560, 1660, 1)]).ink(L["boots"], INK, 5)
    body = [(300, 470), (232, 600), (196, 1000), (150 - hem, 1690, 1), (300 - hem * 0.5, 1654, 1), (420, 1712, 1), (500 + hem * 0.3, 1660, 1), (640 + hem * 0.6, 1706, 1), (760 + hem, 1662, 1),
            (700, 1000), (668, 600), (600, 470)]
    c.curve(body).ink(coat, INK, 6)
    c.curve([(450, 560), (440, 1000), (420, 1712, 1), (500 + hem * 0.3, 1660, 1), (486, 1000), (470, 560)]).fill(dark)
    c.curve([(300, 470), (232, 600), (196, 1000), (150 - hem, 1690, 1), (300 - hem * 0.5, 1654, 1), (330, 1000), (350, 600)]).fill(dark, 0.8)
    c.poly([(240, 900), (668, 900), (672, 950), (236, 950)]).ink(L["band"], INK, 4)
    c.poly([(420, 890), (490, 890), (490, 960), (420, 960)]).ink(L["brass"], INK, 4)
    # his right arm (our left) hangs, or is thrown up; pauldron over it
    if shield > 0.05:
        c.curve([(250, 500), (150, 440 - 120 * shield), (250, 300 - 60 * shield), (430, 330 - 40 * shield), (440, 420 - 40 * shield), (300, 430), (330, 560)]).ink(dark, INK, 5)
        c.ellipse(440, 372 - 40 * shield, 36, 32).ink(L["band"], INK, 4)
    else:
        c.curve([(250, 500), (190, 640), (176, 930), (236, 950), (270, 930), (290, 640), (330, 520)]).ink(dark, INK, 5)
        c.curve([(176, 930), (170, 990), (200, 1010), (238, 992), (240, 940)]).ink(L["band"], INK, 4)
    c.curve([(196, 520), (224, 420), (330, 396), (396, 450), (372, 560), (262, 590)]).ink(L["iron"], INK, 5)
    c.curve([(214, 500), (300, 462), (386, 500)], False).stroke(mix(L["iron"], "#000000", 0.45), 5)
    # beard, head in the brim's shadow, hat (from behind: his collar and grey hair instead)
    if back:
        c.curve([(372, 300), (366, 430), (400, 500), (500, 500), (534, 430), (528, 300)]).ink(grey, INK, 4)
        c.curve([(340, 520), (360, 440), (450, 470), (540, 440), (560, 520), (450, 560)]).ink(dark, INK, 5)
    else:
        jaw = 20 * mouth                                  # the beard goes down with the jaw when he speaks
        c.curve([(380, 360), (372, 500 + jaw * 0.5), (410, 620 + jaw), (450 + 8 * sw, 720 + jaw, 1), (490, 620 + jaw), (528, 500 + jaw * 0.5), (520, 360)]).ink(grey, INK, 5)
        c.curve([(400, 430 + jaw), (430, 560 + jaw), (448 + 6 * sw, 680 + jaw)], False).stroke(mix(grey, "#000000", 0.35), 4)
        c.curve([(480, 430 + jaw), (468, 560 + jaw), (452 + 6 * sw, 680 + jaw)], False).stroke(mix(grey, "#000000", 0.35), 4)
        if mouth > 0.1:
            c.ellipse(450, 452 + jaw * 0.4, 22, 4 + 9 * mouth).fill("#1c0b0d")
        c.curve([(392, 440), (450, 424), (508, 440), (450, 452)]).fill(mix(grey, "#ffffff", 0.15))
        c.curve([(372, 300), (372, 400), (410, 440), (490, 440), (528, 400), (528, 300)]).ink(L["skin_shade"], INK, 4)
        c.curve([(396, 404), (418, 392), (440, 404), (418, 410)]).fill("#eef4ff")
        c.ellipse(420, 401, 5, 5).fill("#3a5a80")
        c.curve([(462, 406), (482, 398), (500, 406)], False).stroke("#8a96a2", 4)
        p.e.curve([(398, 404), (418, 394), (438, 404), (418, 409)]).fill("#dfeaff", 0.8)
        p.e.ellipse(420, 401, 4.5, 4.5).fill("#1c3350")
    c.curve([(232, 322 + 8 * sw), (330, 286), (450, 276), (570, 286), (668, 322 - 8 * sw), (590, 366), (450, 378), (310, 366)]).ink(L["hat"], INK, 5)
    c.curve([(366, 300, 1), (378, 176), (420, 140), (480, 140), (522, 176), (534, 300, 1), (450, 286)]).ink(L["hat"], INK, 5)
    c.curve([(368, 272, 1), (450, 256), (532, 272, 1), (534, 298, 1), (450, 282), (366, 298, 1)]).ink(L["band"], INK, 3)
    # the pole, its hook and bell, and the arm that holds it
    if pole:
        c.c.save()
        c.c.translate(690, 1700)
        c.c.rotate(math.radians(lean))
        c.c.translate(-690, -1700 - 130 * lift)
        c.poly([(690, 1730), (690, 70)], False).stroke(INK, 26)
        c.poly([(690, 1726), (690, 74)], False).stroke(L["wood"], 16)
        c.curve([(690, 80), (690, 20), (760, 10), (790, 60), (770, 100)], False).stroke(INK, 22)
        c.curve([(690, 80), (690, 20), (760, 10), (790, 60), (770, 100)], False).stroke(L["iron"], 12)
        c.poly([(770, 100), (770, 130)], False).stroke(INK, 6)
        c.curve([(742, 200, 1), (750, 150), (770, 128), (790, 150), (798, 200, 1)]).ink(L["brass"], INK, 4)
        c.ellipse(770, 206, 7, 7).fill(INK)
        c.poly([(690, 1730), (690, 1640)], False).stroke(L["iron"], 20)
        c.c.restore()
    hy = 760 - 130 * lift
    c.curve([(600, 480), (680, 560), (720, hy - 40), (700, hy + 20), (650, hy + 20), (630, 640), (560, 560)]).ink(coat, INK, 5)
    c.curve([(654, hy + 4), (650, hy + 50), (690, hy + 64), (730, hy + 50), (728, hy + 4)]).ink(L["band"], INK, 4)
    # what a lantern down the bridge reaches: the front folds, the beard, under the brim
    p.lit([(486, 1000), (500 + hem * 0.3, 1610), (640 + hem * 0.6, 1660), (640, 1000), (600, 600), (470, 560)], 0.7)
    p.lit([(330, 1000), (300 - hem * 0.5, 1600), (420, 1668), (440, 1000), (450, 600), (350, 600)], 0.5)
    p.lit([(390, 480), (410, 620), (450, 720), (490, 620), (510, 480)], 0.9)
    p.lit([(310, 366), (450, 378), (590, 366), (540, 350), (450, 358), (360, 350)], 1.0)
    p.lit([(330, 1690), (300, 1746), (600, 1746), (570, 1690)], 0.6, False)
    return p.done(light)


@painter
def lantern(look: dict, scale: float = 1.0, flare: float = 0.0, flick: float = 0.0, mouth: float = 0.0, blink: float = 0.0, press: float = 0.0,
            gaze=(0.0, 0.0), light: dict | None = None) -> np.ndarray:
    """The lantern, and the small fire that lives in it. flare: 0 banked, 1 blazing; flick: the flame's lean, -1..1;
    press: its hands on the glass."""
    p, L = Lit(600, 900, scale), look
    c = p.c
    brass, dark = L["brass"], mix(L["brass"], "#000000", 0.55)
    c.poly([(300, 30), (300, -40)], False).stroke(INK, 12)
    c.ellipse(300, 78, 34, 44).stroke(INK, 22)
    c.ellipse(300, 78, 34, 44).stroke(brass, 12)
    c.curve([(150, 236, 1), (210, 150), (300, 118), (390, 150), (450, 236, 1)]).ink(brass, INK, 5)
    c.curve([(150, 236, 1), (210, 150), (300, 118), (300, 236, 1)]).fill(dark, 0.6)
    glass = [(176, 236, 1), (424, 236, 1), (440, 460), (424, 684, 1), (176, 684, 1), (160, 460)]
    c.curve(glass).fill("#2a1608")
    c.c.save()
    c.curve(glass).clip()
    k = 0.45 + 0.55 * flare
    c.ellipse(300, 540, 330, 400).radial(300, 540, 300, [(0, mix("#ffb648", "#fff2c0", flare), k), (0.55, "#d9641a", 0.8 * k), (1, "#5a2008", 0.35 * k)])
    # Wick
    s = 1 + 0.35 * flare
    wx, wy, tip = 300, 590, 590 - 210 * s
    body = [(wx + 30 * flick, tip, 1), (wx + 44 * s + 10 * flick, wy - 90 * s), (wx + 78 * s, wy - 6), (wx + 52 * s, wy + 62), (wx, wy + 80), (wx - 52 * s, wy + 62), (wx - 78 * s, wy - 6),
            (wx - 44 * s + 14 * flick, wy - 90 * s)]
    c.curve(body).fill("#ff7a1c")
    c.curve([(x + (wx - x) * 0.14, y + (wy + 20 - y) * 0.14, *r) for x, y, *r in body]).fill("#ffab33")
    c.curve([(x + (wx - x) * 0.4, y + (wy + 34 - y) * 0.42, *r) for x, y, *r in body]).fill("#ffe9a6")
    if press > 0.05:
        for sgn in (-1, 1):
            c.curve([(wx + sgn * 52 * s, wy + 10), (wx + sgn * (96 + 20 * press), wy - 20 - 30 * press), (wx + sgn * (112 + 22 * press), wy - 6 - 30 * press),
                     (wx + sgn * (96 + 20 * press), wy + 14 - 20 * press), (wx + sgn * 60 * s, wy + 40)]).fill("#ffab33")
    for sgn in (-1, 1):
        ex, ey = wx + sgn * 26 * s + gaze[0] * 6, wy - 8 + gaze[1] * 5
        if blink > 0.6:
            c.curve([(ex - 12, ey), (ex, ey + 6), (ex + 12, ey)], False).stroke("#4a1a06", 5)
        else:
            c.ellipse(ex, ey, 10, 15).fill("#3a1204")
            c.ellipse(ex - 3, ey - 6, 3.5, 4.5).fill("#fff8e0")
    if mouth > 0.08:
        c.ellipse(wx + gaze[0] * 6, wy + 30, 9 + 5 * mouth, 4 + 14 * mouth).fill("#7a2606")
    else:
        c.curve([(wx - 9, wy + 28), (wx, wy + 33), (wx + 9, wy + 28)], False).stroke("#7a2606", 4)
    c.poly([(196, 250), (226, 250), (214, 670), (188, 670)]).fill("#ffffff", 0.10)
    g = np.random.default_rng(4)
    for _ in range(16):
        x, y = g.uniform(184, 416), g.uniform(250, 670)
        c.curve([(x, y), (x + 2, y + 14), (x - 1, y + 26)], False).stroke("#ffffff", 3, 0.28)
    c.c.restore()
    c.curve(glass).stroke(INK, 6)
    for x in (176, 424):
        c.poly([(x, 236), (x + (-16 if x < 300 else 16), 460), (x, 684)], False).stroke(INK, 20)
        c.poly([(x, 236), (x + (-16 if x < 300 else 16), 460), (x, 684)], False).stroke(brass, 10)
    c.curve([(150, 684, 1), (450, 684, 1), (430, 760), (300, 780), (170, 760)]).ink(brass, INK, 5)
    c.curve([(150, 684, 1), (300, 684, 1), (300, 780), (170, 760)]).fill(dark, 0.6)
    c.poly([(140, 236), (460, 236)], False).stroke(INK, 18)
    c.poly([(140, 236), (460, 236)], False).stroke(brass, 9)
    p.lit(glass, 3.0, True)
    p.lit([(150, 236), (450, 236), (430, 270), (170, 270)], 1.2, False)
    p.lit([(150, 684), (450, 684), (440, 720), (160, 720)], 1.4, False)
    return p.done({"ambient": (0.5, 0.52, 0.6), "lamp": {"color": (0.5, 0.42, 0.3), "power": 1.0}, **(light or {})})


@painter
def pole_bar(look: dict, w: int = 1500, h: int = 620, light: dict | None = None) -> np.ndarray:
    """The warden's pole thrown across the way, running up from the left to his hand at the right."""
    p = Lit(w, h, 1.0)
    c = p.c
    a, b = (-40, h * 0.86), (w + 40, h * 0.16)
    c.poly([a, b], False).stroke(INK, 64)
    c.poly([a, b], False).stroke(look["wood"], 48)
    c.poly([(a[0], a[1] - 12), (b[0], b[1] - 12)], False).stroke(mix(look["wood"], "#ffffff", 0.18), 10)
    for k in (0.12, 0.2, 0.74):
        x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        c.poly([(x - 12, y + 36), (x + 12, y - 36)], False).stroke(INK, 44)
        c.poly([(x - 12, y + 36), (x + 12, y - 36)], False).stroke(look["iron"], 30)
    p.lit([(a[0], a[1] + 4), (b[0], b[1] + 4), (b[0], b[1] + 40), (a[0], a[1] + 40)], 0.9, False)
    return p.done(light)
