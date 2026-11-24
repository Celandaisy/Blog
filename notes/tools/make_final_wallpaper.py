"""最终横幅：沙丘版，桌面 16:9 + 手机竖版"""
from PIL import Image
import numpy as np
import os

C_DARK = np.array([13, 11, 9], dtype=np.float32)
C_MID = np.array([46, 32, 20], dtype=np.float32)
C_GOLD = np.array([176, 138, 78], dtype=np.float32)
C_WARM = np.array([204, 162, 104], dtype=np.float32)

OUT_DESK = r"F:\blog\Firefly\src\assets\images\DesktopWallpaper"
OUT_MOB = r"F:\blog\Firefly\src\assets\images\MobileWallpaper"
os.makedirs(OUT_DESK, exist_ok=True)
os.makedirs(OUT_MOB, exist_ok=True)


def lerp(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def render(W, H, horizon, light, dune_base, seed=5):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    yn, xn = y / H, x / W

    # 天空：地平线附近最暖
    t = np.clip(np.abs(yn - horizon) / 0.62, 0, 1) ** 1.25
    img = lerp(C_MID * 1.15, C_DARK, t)

    # 暖光斑
    lx, ly = light[0] * W, light[1] * H
    d = np.sqrt((x - lx) ** 2 + (y - ly) ** 2) / (W * 0.95)
    glow = np.clip(1 - d, 0, 1)[..., None] ** 1.9 * 0.58
    img = img * (1 - glow) + C_WARM * glow

    # 沙丘层：向下的几道平缓弧线
    layers = [
        (dune_base - 0.03, 0.055, C_MID * 0.95, 0.55),
        (dune_base + 0.05, 0.045, C_MID * 0.72, 0.8),
        (dune_base + 0.13, 0.060, C_DARK * 1.25, 1.0),
        (dune_base + 0.23, 0.050, C_DARK * 0.95, 1.0),
        (dune_base + 0.32, 0.040, C_DARK * 0.7, 1.0),
    ]
    for i, (base, amp, col, alpha) in enumerate(layers):
        ridge = (
            base * H
            + np.sin(xn * 5.4 + i * 1.9) * amp * H
            + np.sin(xn * 1.7 + i * 0.8) * amp * H * 0.55
        )
        mask = ((y > ridge)[..., None]).astype(np.float32) * alpha
        img = img * (1 - mask) + col * mask
        edge = np.exp(-((y - ridge) ** 2) / (2 * (H * 0.0035) ** 2))[..., None]
        side = np.clip((xn - 0.12) / 0.88, 0, 1)[..., None]
        img = img + C_GOLD * edge * side * 0.22

    # 地平线薄雾
    fog = np.exp(-((yn - horizon) ** 2) / (2 * 0.035 ** 2))[..., None] * 0.33
    img = img * (1 - fog) + C_WARM * fog
    return img


def finish(arr, seed):
    h, w = arr.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    arr = arr * np.clip(1.06 - r * 0.36, 0, 1)[..., None]
    rng = np.random.default_rng(seed)
    arr = np.clip(arr + rng.normal(0, 3.0, (h, w, 1)).astype(np.float32), 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


# 桌面 16:9
desk = finish(render(1920, 1094, 0.56, (0.66, 0.36), 0.60), 11)
p1 = os.path.join(OUT_DESK, "celandaisy-dune.avif")
desk.save(p1, "AVIF", quality=62)
print("saved", p1, os.path.getsize(p1) // 1024, "KB")

# 手机竖版（地平线抬高，光斑居中偏上）
mob = finish(render(828, 1210, 0.42, (0.55, 0.26), 0.52), 12)
p2 = os.path.join(OUT_MOB, "celandaisy-dune-mobile.avif")
mob.save(p2, "AVIF", quality=62)
print("saved", p2, os.path.getsize(p2) // 1024, "KB")

# 预览小图（jpg，方便看）
desk.resize((960, 547), Image.LANCZOS).save(r"E:\text\wallpapers\final_desk.jpg", "JPEG", quality=88)
mob.resize((414, 605), Image.LANCZOS).save(r"E:\text\wallpapers\final_mob.jpg", "JPEG", quality=88)
print("preview done")
