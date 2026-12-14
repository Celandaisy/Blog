"""绘画感 C 字标头像：Great Vibes 花体 + 金色渐变 + 纸感颗粒"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np
import os

S = 512
OUT = r"E:\text\avatar_gen"
os.makedirs(OUT, exist_ok=True)

BG = (7, 11, 26)
CREAM = (241, 244, 255)
GOLD = (198, 88, 132)
GOLD_HI = (240, 126, 168)
PLUM = (150, 120, 214)

SCRIPT = r"F:\blog\Firefly\public\assets\fonts\GreatVibes-Regular-2.otf"
SERIF = r"C:\Windows\Fonts\georgia.ttf"


def bg_layer(light=(0.68, 0.32), alpha=0.55):
    a = np.zeros((S, S, 3), np.float32)
    a[:] = BG
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.sqrt((x - light[0] * S) ** 2 + (y - light[1] * S) ** 2) / (S * 1.0)
    g = np.clip(1 - d, 0, 1)[..., None] ** 1.8 * alpha
    a = a * (1 - g) + np.array((204, 162, 104), np.float32) * g
    # 左下一点冷调
    d2 = np.sqrt((x - 0.12 * S) ** 2 + (y - 0.88 * S) ** 2) / (S * 0.8)
    g2 = np.clip(1 - d2, 0, 1)[..., None] ** 2.0 * 0.22
    a = a * (1 - g2) + np.array(PLUM, np.float32) * g2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def glyph_mask(font_path, size, ch="C", dy=0, dx=0):
    f = ImageFont.truetype(font_path, size)
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    bbox = d.textbbox((0, 0), ch, font=f)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - w) / 2 - bbox[0] + dx, (S - h) / 2 - bbox[1] + dy), ch, font=f, fill=255)
    return m


def gradient_fill(mask, top=CREAM, bottom=GOLD_HI, angle=0.55):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    t = np.clip((x / S) * angle + (y / S) * (1 - angle), 0, 1)[..., None]
    grad = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    out = np.zeros((S, S, 4), np.uint8)
    out[..., :3] = grad.astype(np.uint8)
    out[..., 3] = np.asarray(mask)
    return Image.fromarray(out, "RGBA")


def grain_vig(img, amount=5.0, vig=0.42, seed=3):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.sqrt(((x - S / 2) / (S / 2)) ** 2 + ((y - S / 2) / (S / 2)) ** 2)
    a = a * np.clip(1.07 - r * vig, 0, 1)[..., None]
    rng = np.random.default_rng(seed)
    a = a + rng.normal(0, amount, (S, S, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def build(kind):
    img = bg_layer()
    mask = glyph_mask(SCRIPT if kind != "serif" else SERIF, 400, "C", dy=-6 if kind != "serif" else 0)

    # 背后柔光
    glow = mask.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.55))
    glow_layer = Image.new("RGBA", (S, S), GOLD_HI + (0,))
    glow_layer.putalpha(glow)
    img = Image.alpha_composite(img, glow_layer)

    # 字身
    body = gradient_fill(mask, CREAM, GOLD_HI)
    img = Image.alpha_composite(img, body)

    if kind == "ring":
        d = ImageDraw.Draw(img)
        for off, col in ((0, GOLD_HI),):
            d.ellipse((26, 26, S - 26, S - 26), outline=col + (150,), width=2)
        # 右下角品牌金点
        r = 12
        cx, cy = int(S * 0.755), int(S * 0.755)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD + (255,))

    if kind == "dot":
        d = ImageDraw.Draw(img)
        r = 14
        cx, cy = int(S * 0.72), int(S * 0.70)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD_HI + (255,))

    return grain_vig(img)


files = {}
for kind in ("plain", "ring", "dot", "serif"):
    im = build(kind)
    p = os.path.join(OUT, f"C_{kind}.png")
    im.save(p)
    files[kind] = p
    print("saved", kind)

# 对比图
from PIL import ImageFont as IF
lf = IF.truetype(r"C:\Windows\Fonts\consola.ttf", 15)
sheet = Image.new("RGB", (4 * 260 + 5 * 14, 260 + 54), (10, 10, 12))
sd = ImageDraw.Draw(sheet)
for i, (kind, p) in enumerate(files.items()):
    im = Image.open(p).convert("RGB").resize((240, 240), Image.LANCZOS)
    m = Image.new("L", (240, 240), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 239, 239), fill=255)
    bg = Image.new("RGB", (240, 240), (23, 19, 16))
    bg.paste(im, (0, 0), m)
    x = 14 + i * (260 + 14)
    sheet.paste(bg, (x, 12))
    sd.text((x, 262), kind, font=lf, fill=(200, 190, 175))
sheet.save(os.path.join(OUT, "sheet_C.jpg"), "JPEG", quality=92)
print("saved sheet")
