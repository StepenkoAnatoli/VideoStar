import json, sys, os
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path


def stock(plan, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for k in [0, 1]:
        page = Image.new("RGB", (800, 1130), "#fff4db")
        d = ImageDraw.Draw(page)

        def label(y, string, size, c="#101f37"):
            face = str(
                Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
                / "inter/Inter_700Bold.ttf"
            )
            f = ImageFont.truetype(face, size)
            if f.getlength(string) > 750:
                f = ImageFont.truetype(face, int(745 * size / f.getlength(string)))
            d.text((400, y), string, c, font=f, anchor="mm")

        d.rectangle((0, 0, 800, 188), ["#056962", "#cf3912"][k])
        label(91, ["ORIGINAL", "RESEND"][k], 91, "white")
        label(292, plan["supplier"], 80)
        label(402, "INV-" + plan["serial"], 65)
        label(605, "$" + format(plan["amount"], ","), 162)
        for y in (478, 727):
            d.line((50, y, 750, y), "#172539", 7)
        for i in range(56):
            x = 61 + i * 12
            d.rectangle((x, 950, x + 3 + (i * 37 % 8), 1067), "#101f37")
        page.save(folder / f"sheet{k}.png")


if __name__ == "__main__":
    plan = json.loads(Path(sys.argv[1] + ".json").read_text())
    if plan["set"] == "paper":
        stock(plan, Path(sys.argv[2]))
