"""管线文章配图 v2：修中文方块 + 标注重叠"""
from PIL import Image, ImageDraw, ImageFont
import math
import os

OUT = r"F:\blog\Firefly\public\assets\pipeline"
os.makedirs(OUT, exist_ok=True)

BG = (14, 12, 9)
PANEL = (24, 21, 17)
LINE = (52, 46, 38)
CREAM = (240, 228, 210)
DIM = (150, 140, 126)
GOLD = (176, 138, 78)
GOLD_HI = (214, 178, 118)
PLUM = (108, 92, 140)
TEAL = (78, 122, 118)

CN = r"C:\Windows\Fonts\msyh.ttc"
MONO = r"C:\Windows\Fonts\consola.ttf"

_cache = {}
def fnt(kind, size):
    key = (kind, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(CN if kind == "zh" else MONO, size)
    return _cache[key]

def has_cjk(s):
    return any('\u4e00' <= ch <= '\u9fff' for ch in s)

def put(d, x, y, text, size, color, mono=True):
    """含中文就用中文字体，纯 ASCII 用等宽"""
    d.text((x, y), text, font=fnt("zh" if (has_cjk(text) or not mono) else "mono", size), fill=color)

def tw(d, text, size, mono=True):
    f = fnt("zh" if (has_cjk(text) or not mono) else "mono", size)
    b = d.textbbox((0, 0), text, font=f)
    return b[2] - b[0]

def arrow(d, x1, y1, x2, y2, color=GOLD, dashed=False, width=2):
    if dashed:
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(dist // 14))
        for i in range(n):
            if i % 2 == 0:
                a, b = i / n, min(1, (i + 1) / n)
                d.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a),
                        (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)], fill=color, width=width)
    else:
        d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    ang = math.atan2(y2 - y1, x2 - x1)
    for s in (+1, -1):
        d.line([(x2, y2), (x2 - 11 * math.cos(ang - s * 0.42), y2 - 11 * math.sin(ang - s * 0.42))],
               fill=color, width=width)

def label(d, cx, cy, text, size=15, color=DIM):
    w = tw(d, text, size)
    d.text((cx - w / 2, cy - size - 6), text, font=fnt("zh" if has_cjk(text) else "mono", size), fill=color)


def fig_flow():
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    put(d, 60, 40, "我的管线：三个软件各干一件事", 34, CREAM, mono=False)
    put(d, 60, 92, "实线 = 图像    虚线 = 数据（JSON）", 16, DIM)

    colx = [60, 600, 1140]
    colw = 380
    for i, t in enumerate(["① Toon Boom Harmony", "② Blender", "③ After Effects"]):
        put(d, colx[i], 148, t, 17, GOLD)

    def box(x, y, w, h, title, lines, accent=GOLD):
        d.rectangle([x, y, x + w, y + h], fill=PANEL, outline=LINE, width=1)
        d.rectangle([x, y, x + 3, y + h], fill=accent)
        put(d, x + 18, y + 14, title, 21, CREAM, mono=False)
        yy = y + 14 + 21 + 14
        for ln in lines:
            put(d, x + 18, yy, ln, 16, DIM)
            yy += 26

    box(colx[0], 180, colw, 250, "角色（表演 + 机位）",
        ["char_color   色块", "char_line    描边", "char_eyes    眼睛", "char_normal  法线（数据）"], TEAL)
    box(colx[0], 450, colw, 140, "导出数据",
        ["camera.json     机位", "character.json  代理"], PLUM)

    box(colx[1], 180, colw, 190, "环境（摄影棚）",
        ["env_beauty  Beauty（影子已烤进去）", "env_depth   深度（数据）", "env_matte   遮挡（数据）"])
    box(colx[1], 450, colw, 140, "灯光数据", ["light.json  所有灯 + 角色深度"], PLUM)

    box(colx[2], 180, colw, 430, "合成（从下往上叠）",
        ["⑧ 调色 / 颗粒 / 暗角", "⑦ 大气：雾、景深", "⑥ 前景遮挡",
         "⑤ 眼睛发光（Add）", "④ 描边", "③ 角色（法线重打光）",
         "② 角色影子（烤在环境里）", "① 环境"], TEAL)

    # 实线：图像
    arrow(d, colx[0] + colw, 300, colx[1] - 8, 300, GOLD)
    label(d, (colx[0] + colw + colx[1]) / 2, 292, "角色图", 15, DIM)

    arrow(d, colx[1] + colw, 275, colx[2] - 8, 275, GOLD)
    label(d, (colx[1] + colw + colx[2]) / 2, 267, "3 个 pass", 15, DIM)

    # 虚线：数据
    arrow(d, colx[0] + colw, 520, colx[1] - 8, 470, PLUM, dashed=True)
    label(d, (colx[0] + colw + colx[1]) / 2, 470, "相机 + 代理", 15, PLUM)

    arrow(d, colx[1] + colw, 470, colx[2] - 8, 400, PLUM, dashed=True)
    label(d, (colx[1] + colw + colx[2]) / 2, 400, "灯光", 15, PLUM)

    put(d, 60, 640, "为什么角色要先渲：影子平面得贴角色的图，才知道影子长什么样。", 18, CREAM, mono=False)
    put(d, 60, 678, "为什么光最后导：要读角色代理在场景里的位置。", 18, CREAM, mono=False)
    put(d, 60, 736, "一句话：TBH 是导演台，Blender 是摄影棚，AE 是剪辑台。", 20, GOLD_HI, mono=False)

    im.save(os.path.join(OUT, "flow.png"))
    print("flow.png")


def fig_layers():
    W, H = 1400, 900
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    put(d, 60, 40, "AE 里的层序（从下往上）", 32, CREAM, mono=False)
    put(d, 60, 88, "越往上越靠前；下面小字是它吃哪张图", 16, DIM, mono=False)

    rows = [
        ("⑧  调色 / 颗粒 / 暗角", "最后统一一下", GOLD),
        ("⑦  大气（雾、景深）", "env_depth + light.json", TEAL),
        ("⑥  前景遮挡", "env_matte", TEAL),
        ("⑤  眼睛发光（Add + Glow）", "char_eyes", TEAL),
        ("④  描边", "char_line", TEAL),
        ("③  角色（重打光）", "char_color + char_normal", GOLD_HI),
        ("②  角色影子", "已经烤在 env_beauty 里", PLUM),
        ("①  环境", "env_beauty", TEAL),
    ]
    top, h = 150, 78
    for i, (name, src, col) in enumerate(rows):
        y = top + (len(rows) - 1 - i) * (h + 8)
        d.rectangle([60, y, W - 60, y + h], fill=PANEL, outline=LINE, width=1)
        d.rectangle([60, y, 66, y + h], fill=col)
        put(d, 90, y + 12, name, 23, CREAM, mono=False)
        put(d, 90, y + 46, src, 15, DIM)

    put(d, 60, H - 56, "影子那层不在 AE 里做 —— 渲环境的时候影子就烤进去了，AE 只是接着用。", 17, GOLD_HI, mono=False)
    im.save(os.path.join(OUT, "layers.png"))
    print("layers.png")


def fig_matrix():
    W, H = 1400, 830
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    put(d, 60, 40, "7 个 Pass 分两类，别搞混", 32, CREAM, mono=False)
    put(d, 60, 88, "横着是用途，竖着是格式 —— 数据通道一旦被当图片处理就废了", 16, DIM, mono=False)

    cells = [
        (300, 200, "组图 · 图像", ["env_beauty", "char_color", "char_line", "char_eyes"], "直接叠上去", TEAL),
        (740, 200, "组图 · 数据", ["env_matte"], "当遮罩用（谁盖住谁）", TEAL),
        (300, 490, "改进 · 图像", ["（这种目前还没用上）"], "在成图上做效果", GOLD),
        (740, 490, "改进 · 数据", ["env_depth", "char_normal"], "当参数用（景深 / 受光）", GOLD),
    ]
    for x, y, title, items, note, col in cells:
        d.rectangle([x, y, x + 380, y + 240], fill=PANEL, outline=LINE, width=1)
        d.rectangle([x, y, x + 380, y + 36], fill=col)
        put(d, x + 16, y + 8, title, 19, BG, mono=False)
        yy = y + 58
        for it in items:
            put(d, x + 18, yy, it, 17, CREAM)
            yy += 30
        put(d, x + 18, y + 200, note, 16, DIM, mono=False)

    put(d, 178, 214, "图像", 20, DIM, mono=False)
    put(d, 178, 504, "数据", 20, DIM, mono=False)
    put(d, 330, 160, "组成画面", 17, DIM, mono=False)
    put(d, 770, 160, "驱动效果", 17, DIM, mono=False)

    put(d, 60, H - 66, "记一句：组图少了画面缺一块，改进少了画面还在、只是没效果。", 18, GOLD_HI, mono=False)
    im.save(os.path.join(OUT, "matrix.png"))
    print("matrix.png")


fig_flow()
fig_layers()
fig_matrix()
