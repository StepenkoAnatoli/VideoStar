import ctypes, sys
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np

lib = ctypes.CDLL(str(Path("clean.so").resolve()))
lib.smooth.restype = None


def finish(folder, i):
    def read(prefix):
        return np.array(
            Image.open(folder / f"{prefix}{i:04d}.png").convert("RGB"), dtype=np.float32
        )

    src, norm, albedo = map(read, ("", "normal", "albedo"))
    h, w, _ = src.shape
    lib.smooth(w, h, *[ctypes.c_void_p(q.ctypes.data) for q in (src, norm, albedo)])

    # Diffusion around highlights only.
    def image(a):
        return Image.fromarray(np.uint8(np.clip(a, 0, 255)))

    hot = image(np.maximum(src - 168, 0) * 2)
    glow = np.array(hot.filter(ImageFilter.GaussianBlur(w / 64)))
    result = image(src + 0.15 * glow).filter(ImageFilter.GaussianBlur(0.53))
    (folder / "clean").mkdir(exist_ok=True)
    result.save(folder / "clean" / f"{i:04d}.png", compress_level=1)


if __name__ == "__main__":
    for i in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
        finish(Path(sys.argv[1]), i)
