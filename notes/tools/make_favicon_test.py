"""favicon 候选：衬线 C vs 花体 C vs 加粗花体 C，按真实尺寸对比"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import os

OUT = r"E:\text\favicon_test"
os.makedirs(OUT, exist_ok=True)

BG = (14, 12, 9)
CREAM = (238, 224, 202)
GOLD_HI = (214, 178, 118)
GOLD = (176, 138, 78)
SCRIPT = r"F:\blog\Firefly\public\assets\fonts\GreatVibes-Regular-2.otf"
SERIF = r"C:\Windows\Fonts\georgia.ttf"


def draw(size, font_path, stroke=0, dot=True):
    S = size * 8  # 超采样后缩小，边缘更干净
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)

    f = ImageFont.truetype(font_path, int(S * (0.74 if stroke else 0.72)))
    bbox = d.textbbox((0, 0), "C", font=f, stroke_width=stroke)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - w) / 2 - bbox[0], (S - h) / 2 - bbox[1]), "C", font=f,
           fill=CREAM, stroke_width=stroke, stroke_fill=CREAM)

    if dot:
        r = max(2, int(S * 0.085))
        cx, cy = int(S * 0.745), int(S * 0.745)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD_HI)

    return img.resize((size, size), Image.LANCZOS)


SIZES = [16, 32, 64, 180]
cands = {
    "serif": (SERIF, 0),
    "script": (SCRIPT, 0),
    "script_bold": (SCRIPT, 3),
}

# 逐尺寸对比（放大 6 倍展示）
ZOOM = 6
sheet_w = 0
for name in cands:
    sheet_w += 16 * ZOOM + 20
sheet_w += 40
sheet_h = sum(s * ZOOM + 34 for s in [16, 32, 64]) + 60
sheet = Image.new("RGB", (max(sheet_w, 900), sheet_h), (8, 8, 10))
sd = ImageDraw.Draw(sheet)
lf = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 14)

y = 12
for s in [16, 32, 64]:
    x = 10
    sd.text((x, y), f"{s}px", font=lf, fill=(150, 140, 128))
    x += 52
    for name, (fp, st) in cands.items():
        im = draw(s, fp, st)
        im.save(os.path.join(OUT, f"{name}_{s}.png"))
        big = im.resize((s * ZOOM, s * ZOOM), Image.NEAREST)
        sheet.paste(big, (x, y - 4))
        x += s * ZOOM + 20
    y += s * ZOOM + 34

sd.text((10, y), "   ".join(cands.keys()), font=lf, fill=(176, 138, 78))
sheet.save(os.path.join(OUT, "compare.png"))
print("saved compare.png", sheet.size)
