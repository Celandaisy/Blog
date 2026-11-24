"""生成项目占位封面：深底 + 单色渐变 + 颗粒 + 暗角（配色跟随暗金主题）"""
from PIL import Image
import numpy as np
import os

W, H = 1600, 900

VARIANTS = [
    ("tbh-blender", (36, 26, 74), (124, 108, 240)),   # 紫
    ("normal-relight", (48, 24, 14), (168, 69, 31)),  # 砖红
    ("teaser", (42, 34, 20), (201, 160, 99)),         # 旧金
]

def make(c1, c2, seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = ((x / W) * 0.65 + (y / H) * 0.35)
    t = np.clip(t, 0, 1)[..., None]
    c1 = np.array(c1, dtype=np.float32)
    c2 = np.array(c2, dtype=np.float32)
    img = c1 * (1 - t) + c2 * t

    cx, cy = W / 2, H / 2
    r = np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2)
    vig = np.clip(1.12 - r * 0.55, 0, 1)[..., None]
    img = img * vig

    noise = rng.normal(0, 5.5, (H, W, 1))
    img = np.clip(img + noise, 0, 255)
    return Image.fromarray(img.astype(np.uint8))

out_dir = r"F:\blog\Firefly\public\assets\projects"
os.makedirs(out_dir, exist_ok=True)

for i, (name, c1, c2) in enumerate(VARIANTS):
    im = make(c1, c2, seed=100 + i)
    p = os.path.join(out_dir, name + ".webp")
    im.save(p, "WEBP", quality=86, method=6)
    print("saved", p, os.path.getsize(p) // 1024, "KB")
