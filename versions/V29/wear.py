"""Original roughness imprint. The ridges are synthetic sinusoidal curves."""

import numpy as np
from PIL import Image, ImageDraw


def texture(path):
    rng = np.random.default_rng(73)
    y, x = np.ogrid[-1:1:1024j, -1:1:1024j]
    rough = 82 + rng.normal(0, 5, (1024, 1024))
    for cx, cy in [(-0.38, 0.55), (0.34, -0.2), (-0.15, -0.13)]:
        a = x - cx + 0.18 * (y - cy)
        b = 0.74 * (y - cy) + 0.015 * np.sin(28 * a)
        r = np.sqrt(a * a + b * b)
        rough += np.clip((0.23 - r) * 13, 0, 1) * (13 + 13 * np.cos(r * 461))
    im = Image.fromarray(np.uint8(np.clip(rough, 0, 255)))
    d = ImageDraw.Draw(im)
    for _ in range(520):
        x, y = rng.integers(0, 1024, size=2)
        d.line(
            (x, y, x + rng.integers(7, 86), y + rng.integers(-5, 6)),
            int(rng.integers(103, 157)),
        )
    im.save(path)


if __name__ == "__main__":
    texture("wear.png")
