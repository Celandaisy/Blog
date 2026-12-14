"""鐢熸垚 Celandaisy 鐨?favicon 涓?logo锛堝嚑浣曞瓧鏍囷細娣卞簳 + 绫崇櫧 C + 姗欑孩鐐癸級"""
from PIL import Image, ImageDraw, ImageFont
import os

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\georgia.ttf",
    r"C:\Windows\Fonts\times.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]
FONT = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)

BG = (7, 11, 26)       # #070b1a
FG = (241, 244, 255)   # #f1f4ff
ACCENT = (232, 106, 156) # #e86a9c


def make(size: int, bg, fg, accent, transparent=False) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0) if transparent else bg)
    d = ImageDraw.Draw(img)
    if not transparent:
        d.rectangle([0, 0, size, size], fill=bg)

    # 瀛楁瘝 C
    base = int(size * 0.68)
    font = None
    if FONT:
        try:
            font = ImageFont.truetype(FONT, base)
        except Exception:
            font = None
    if font is None:
        font = ImageFont.load_default()

    text = "C"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1]), text, font=font, fill=fg)

    # 鍙充笅瑙掓绾㈢偣
    r = max(2, int(size * 0.09))
    cx, cy = int(size * 0.76), int(size * 0.76)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent)
    return img


out = [
    (r"F:\blog\Firefly\public\favicon\celandaisy-32.png", 32, BG, FG, ACCENT, False),
    (r"F:\blog\Firefly\public\favicon\celandaisy-180.png", 180, BG, FG, ACCENT, False),
    (r"F:\blog\Firefly\src\assets\images\logo\celandaisy-dark.png", 192, BG, FG, ACCENT, False),
    (r"F:\blog\Firefly\src\assets\images\logo\celandaisy-light.png", 192, (245, 244, 251), (40, 32, 52), (194, 62, 124), False),
]

for path, size, bg, fg, accent, transparent in out:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    make(size, bg, fg, accent, transparent).save(path)
    print("saved", path, os.path.getsize(path))
