"""A stage of flat cards in real space, seen through one camera.

Every layer of a shot is a card: upright (a character, a far cliff), lying down (the bridge deck)
or standing along the view (a parapet). The camera has a place, a tilt and a lens, so moving it
gives true parallax and perspective rather than a zoom, and a card away from the focus distance is
blurred by how far away it is (rack focus). Distance also fades a card into the weather.

World: x right, y up, z into the picture, in metres. Screen: x right, y down, in pixels.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import cv2
import numpy as np
from .draw import blur, over

NEAR = 0.25


@dataclass
class Camera:
    pos: tuple = (0.0, 1.5, 0.0)
    pitch: float = 0.0          # degrees, up is positive
    yaw: float = 0.0            # degrees, right is positive
    roll: float = 0.0
    lens: float = 1.4           # focal length in frame widths
    focus: float = 10.0         # metres to the sharp plane
    aperture: float = 0.0       # blur, in pixels at 1080 wide, of a point at infinity when focus is 1 m
    shift: tuple = (0.0, 0.0)   # the picture's centre moved, in frame widths (a panel's own framing)

    def matrix(self) -> np.ndarray:
        p, y, r = (math.radians(v) for v in (self.pitch, self.yaw, self.roll))
        rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
        ry = np.array([[math.cos(y), 0, -math.sin(y)], [0, 1, 0], [math.sin(y), 0, math.cos(y)]])
        rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
        return rz @ rx @ ry

    def view(self, pts: np.ndarray) -> np.ndarray:
        """World points in the camera's space: x right, y up, z depth."""
        return (np.asarray(pts, float) - np.asarray(self.pos, float)) @ self.matrix().T

    def screen(self, cam_pts: np.ndarray, size: tuple[int, int]) -> np.ndarray:
        w, h = size
        f = self.lens * w
        z = np.maximum(cam_pts[:, 2], 1e-6)
        return np.stack([w / 2 + self.shift[0] * w + f * cam_pts[:, 0] / z, h / 2 + self.shift[1] * w - f * cam_pts[:, 1] / z], 1)

    def project(self, pts, size) -> np.ndarray:
        return self.screen(self.view(pts), size)


@dataclass
class Card:
    """A picture on a flat piece of the world. corners: top-left, top-right, bottom-right, bottom-left."""
    image: np.ndarray | None            # premultiplied BGRA, or None for a screen layer
    corners: np.ndarray | None = None
    paint: object = None                # screen layer: f(frame, camera) draws straight on the frame
    depth: float | None = None          # a screen layer's place in the order
    fog: float = 1.0                    # how much the weather takes of it (0: a light, never fogged)
    sharp: bool = False                 # never out of focus
    add: bool = False                   # light: added to the picture rather than laid over it
    gain: float = 1.0
    name: str = ""
    extra: dict = field(default_factory=dict)


def upright(image, x, y, z, width, lean: float = 0.0, spin: float = 0.0, **kw) -> Card:
    """Standing on (x, y, z) at its bottom centre, `width` metres wide. lean: the top moved in z; spin: turned, in degrees."""
    h = width * image.shape[0] / image.shape[1]
    a = math.radians(spin)
    dx, dz = width / 2 * math.cos(a), width / 2 * math.sin(a)
    return Card(image, np.array([[x - dx, y + h, z - dz + lean], [x + dx, y + h, z + dz + lean], [x + dx, y, z + dz], [x - dx, y, z - dz]]), **kw)


def floor(image, x0, x1, y, z0, z1, **kw) -> Card:
    """Lying flat: the picture's top edge is the far end."""
    return Card(image, np.array([[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]]), **kw)


def wall(image, x, y0, y1, z0, z1, **kw) -> Card:
    """Standing along the view at x: the picture's left edge is the near end."""
    return Card(image, np.array([[x, y1, z0], [x, y1, z1], [x, y0, z1], [x, y0, z0]]), **kw)


def _clip_near(cam_pts: np.ndarray, uv: np.ndarray):
    """The part of a polygon in front of the camera, with its picture coordinates."""
    out_p, out_t = [], []
    n = len(cam_pts)
    for i in range(n):
        a, b, ta, tb = cam_pts[i], cam_pts[(i + 1) % n], uv[i], uv[(i + 1) % n]
        ina, inb = a[2] >= NEAR, b[2] >= NEAR
        if ina:
            out_p.append(a); out_t.append(ta)
        if ina != inb:
            k = (NEAR - a[2]) / (b[2] - a[2])
            out_p.append(a + (b - a) * k); out_t.append(ta + (tb - ta) * k)
    return np.array(out_p), np.array(out_t)


def place(card: Card, cam: Camera, size: tuple[int, int]):
    """Where a card lands: (homography picture->screen, screen polygon, 1/depth as a*x + b*y + c), or None if unseen."""
    ih, iw = card.image.shape[:2]
    uv = np.array([[0, 0], [iw, 0], [iw, ih], [0, ih]], float)
    cp = cam.view(card.corners)
    if (cp[:, 2] < NEAR).all():
        return None
    whole = (cp[:, 2] >= NEAR).all()
    if not whole:
        cp, uv = _clip_near(cp, uv)
        if len(cp) < 3:
            return None
    sp = cam.screen(cp, size)
    if sp[:, 0].max() < 0 or sp[:, 1].max() < 0 or sp[:, 0].min() > size[0] or sp[:, 1].min() > size[1]:
        return None
    if whole:
        src, dst = uv, sp
    else:                               # four points of the plane that are in front: corners of the clipped piece and its middle
        mid_p, mid_t = cp.mean(0), uv.mean(0)
        if len(cp) == 3:
            src, dst = np.vstack([uv, mid_t]), np.vstack([sp, cam.screen(mid_p[None], size)])
        else:
            src, dst = uv[:4], sp[:4]
    hom = cv2.getPerspectiveTransform(src.astype(np.float32), dst.astype(np.float32))
    inv = np.linalg.lstsq(np.c_[sp, np.ones(len(sp))], 1 / cp[:, 2], rcond=None)[0]     # 1/depth is linear across a plane's picture
    return hom, sp, inv


def render(cards: list[Card], cam: Camera, size: tuple[int, int], back=(8, 6, 4), fog=None) -> np.ndarray:
    """The picture: far cards first. fog: {"color": (b, g, r), "from": m, "to": m, "most": 0..1}."""
    w, h = size
    out = np.empty((h, w, 3), np.uint8)
    out[:] = back
    placed = []
    for c in cards:
        if c.image is None:
            placed.append((c.depth, c, None))
            continue
        p = place(c, cam, size)
        if p:
            placed.append((float(cam.view(c.corners)[:, 2].max()) - c.extra.get("nearer", 0.0) if c.depth is None else c.depth, c, p))      # by its far edge: a floor lies behind whoever stands on it
    px = w / 1080
    for _, c, p in sorted(placed, key=lambda q: -q[0]):
        if p is None:
            c.paint(out, cam)
            continue
        hom, poly, inv = p
        x0, y0 = np.floor(poly.min(0)).astype(int) - 2
        x1, y1 = np.ceil(poly.max(0)).astype(int) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        shift = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float)
        img = cv2.warpPerspective(c.image, shift @ hom, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if len(poly) != 4 or c.extra.get("mask"):
            m = np.zeros(img.shape[:2], np.uint8)
            cv2.fillConvexPoly(m, np.round((poly - (x0, y0)) * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
            img = cv2.multiply(img, cv2.merge([m, m, m, m]), scale=1 / 255)
        # 1/depth over the piece, at quarter size: focus and weather both come from it
        qh, qw = max(1, (y1 - y0) // 4), max(1, (x1 - x0) // 4)
        gx, gy = np.meshgrid(x0 + (np.arange(qw) + 0.5) * 4, y0 + (np.arange(qh) + 0.5) * 4)
        invd = np.clip(inv[0] * gx + inv[1] * gy + inv[2], 1e-4, 1 / NEAR).astype(np.float32)
        if cam.aperture and not c.sharp:
            coc = np.abs(invd - 1 / cam.focus) * cam.aperture * px
            most = float(coc.max())
            if most >= 0.6:
                soft = blur(img, most)
                if most - float(coc.min()) < 0.2 * most + 0.3:
                    img = soft
                else:
                    k = cv2.resize(np.clip(coc / most, 0, 1), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
                    img = cv2.blendLinear(img, soft, 1 - k, k)
        if fog and c.fog:
            k = np.clip((1 / invd - fog["from"]) / (fog["to"] - fog["from"]), 0, 1) * fog["most"] * c.fog
            if float(k.max()) > 0.004:
                k = cv2.resize(k, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
                veil = np.empty_like(img)
                veil[..., :3] = fog["color"]
                veil[..., 3] = 255
                al = img[..., 3]
                veil = cv2.multiply(veil, cv2.merge([al, al, al, al]), scale=1 / 255)
                img = cv2.blendLinear(img, veil, 1 - k, k)
        if c.add:
            roi = out[y0:y1, x0:x1]
            roi[:] = cv2.add(roi, cv2.convertScaleAbs(img[..., :3], alpha=c.gain))
        else:
            over(out, img, x0, y0, c.gain)
    return out
