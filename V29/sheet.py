import sys
from finish import finish
from pathlib import Path
from PIL import Image

p = Path(sys.argv[1])
files = sorted(p.glob("[0-9]*.png"))
ids = list(map(int, sys.argv[2:])) or [int(f.stem) for f in files]
s = Image.new("RGB", (243 * min(4, len(ids)), 432 * ((len(ids) + 3) // 4)))
for k, n in enumerate(ids):
    f = p / "clean" / f"{n:04d}.png"
    if not f.exists():
        finish(p, n)
    s.paste(Image.open(f).resize((243, 432)), (k % 4 * 243, k // 4 * 432))
s.save(p / "test.jpg", quality=94)
