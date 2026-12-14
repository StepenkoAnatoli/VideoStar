from graphics import *
import sys


def proof(f, name, rev=False):
    big = Image.new("RGB", (972, 864))
    for j in range(8):
        t = [0, 2.4, 5.91, 9.1, 11.13, 14.35, 18.8, 22.4][j]
        big.paste(
            f(t, rev).resize((243, 432), Image.Resampling.LANCZOS),
            (243 * (j % 4), 432 * (j // 4)),
        )
    big.save(name + ".jpg", quality=94)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        proof(
            {
                "Holdshort": budget,
                "Pocket": pocket,
                "Invisible": invoices,
                "FieldOne": pocket,
            }[a],
            a,
            a == "FieldOne",
        )
