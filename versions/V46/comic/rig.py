"""Joints for the cast's whole figures: a limb between two points, an elbow or knee found from where
the hand or foot must be, and a run in which each leg has a place in the stride."""
from __future__ import annotations
import math


def ik(a, b, l1: float, l2: float, bend: float = 1.0):
    """The joint between a and b for two bones of lengths l1 and l2, bent to the side `bend` (1 or -1), and
    where b ends up if it was out of reach: (joint, end)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1e-6
    reach = min(d, l1 + l2 - 1e-3)
    ux, uy = dx / d, dy / d
    k = (l1 * l1 + reach * reach - l2 * l2) / (2 * l1 * reach)
    ang = math.atan2(uy, ux) + bend * math.acos(max(-1.0, min(1.0, k)))
    return (a[0] + l1 * math.cos(ang), a[1] + l1 * math.sin(ang)), (a[0] + ux * reach, a[1] + uy * reach)


def limb(c, a, b, w0: float, w1: float, fill, ink="#0b0d14", line: float = 4.0):
    """A tapered piece from a (w0 wide) to b (w1 wide) with rounded ends, filled and outlined."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1e-6
    ux, uy, nx, ny = dx / d, dy / d, -dy / d, dx / d
    pts = [(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2), (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2), (b[0] + ux * w1 * 0.45, b[1] + uy * w1 * 0.45),
           (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2), (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2), (a[0] - ux * w0 * 0.45, a[1] - uy * w0 * 0.45)]
    c.curve(pts, tension=0.35).ink(fill, ink, line)
    return pts


def stride(phase: float, side: float):
    """One leg's place in a run. phase 0..1 is one full cycle (two steps); side 0 for the left leg, 0.5 for the
    right. Returns (fore, lift): fore 1 as the foot lands ahead, -1 as it leaves the ground behind; lift 0 on the
    ground, up to 1 as the heel comes up behind."""
    f = (phase + side) % 1.0
    return math.cos(2 * math.pi * f), (math.sin(math.pi * (f - 0.4) / 0.6) if f > 0.4 else 0.0)
