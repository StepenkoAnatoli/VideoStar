"""Unbroken eight-second take. Render contiguous or interleaved frame ranges."""

import argparse
from pathlib import Path
from stage import Cinema
import cv2 as cv
import numpy as np

FPS = 30


def finish(frame):
    half = cv.resize(frame, (360, 450), interpolation=cv.INTER_AREA)
    soft = cv.GaussianBlur(np.maximum(half, 152) - 152, (0, 0), 5.6)
    glow = cv.resize(soft, (1080, 1350))
    out = cv.resize(frame, (1080, 1350), interpolation=cv.INTER_AREA)
    out = cv.addWeighted(out, 1.04, glow, 0.39, -5)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("offset", type=int)
    parser.add_argument("stride", type=int)
    args = parser.parse_args()
    cam = Cinema(1440)
    Path("work").mkdir(exist_ok=True)
    for i in range(args.offset, FPS * 8, args.stride):
        frame = finish(cam.shot(i / FPS))
        if not cv.imwrite(f"work/{i:03d}.png", frame, [cv.IMWRITE_PNG_COMPRESSION, 1]):
            raise IOError(i)
        print(i, flush=True)
