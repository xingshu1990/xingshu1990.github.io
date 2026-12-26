# -*- coding: utf-8 -*-
"""按用户反馈重排第40课两张图解切片：
1) 40-02：把右侧第三块卡片移到第一块下方，消除大片右侧留白，再等比放大内容；
2) 40-03：加高橙/绿两条色柱，把右侧「数字+秒」改为白色放进色柱内，再等比放大内容。
输出仍为 WebP q82 + 1200px -sm 版本，图片宽度不变。
注意：本环境 numpy 与 libwebp 解码器冲突，故全程只用 PIL。
"""
import os
from PIL import Image, ImageChops, ImageDraw

DIR = r"D:\hugo\blog\static\images\lessons\python-algorithm"
Q = 82
BG = (246, 250, 253)
BORDER = (51, 51, 51)


def save_both(im, name):
    fp = os.path.join(DIR, name + ".webp")
    im.save(fp, format="WEBP", quality=Q, method=6)
    w, h = im.size
    if w > 1200:
        sm = im.resize((1200, max(1, round(h * 1200 / w))), Image.LANCZOS)
        sm.save(os.path.join(DIR, name + "-sm.webp"), format="WEBP", quality=80, method=6)
    return fp, im.size


def recolor_to_white(crop):
    """把深色文字抠成白色文字（保留透明背景）。"""
    diff = ImageChops.difference(crop, Image.new("RGB", crop.size, BG)).convert("L")
    alpha = diff.point(lambda v: min(255, max(0, (v - 25) * 3)))
    out = Image.new("RGBA", crop.size, (255, 255, 255, 255))
    out.putalpha(alpha)
    return out


def redesign_40_03():
    im = Image.open(os.path.join(DIR, "40-03.webp")).convert("RGB")
    W, H = im.size  # 1770 x 704
    t1 = recolor_to_white(im.crop((1592, 168, 1715, 192)))
    t2 = recolor_to_white(im.crop((498, 218, 621, 242)))
    canvas = im.copy()
    d = ImageDraw.Draw(canvas)
    d.rectangle((380, 158, 1740, 218), fill=BG)
    d.rectangle((380, 215, 660, 285), fill=BG)
    ORANGE = (229, 165, 0)
    GREEN = (74, 158, 75)
    sq_o = im.crop((44, 170, 74, 198))
    sq_g = im.crop((43, 219, 73, 247))
    d.rectangle((403, 164, 1576, 214), fill=ORANGE)
    d.rectangle((403, 228, 640, 278), fill=GREEN)
    canvas.paste(sq_o, (44, 165))
    canvas.paste(sq_g, (43, 229))
    canvas.paste(t1, (1576 - t1.width - 12, 179), t1)
    canvas.paste(t2, (640 - t2.width - 12, 243), t2)
    # 折叠右侧空白后等比放大回原宽度（不导入 numpy）
    a = canvas.convert("RGB")
    px = a.load()
    # 找 x=1580..1760 是否是纯背景，直接折叠 140px 并整体放大
    FOLD = 140
    c = Image.new("RGB", (W - FOLD, H), BG)
    c.paste(a.crop((0, 0, 1580, H)), (0, 0))
    c.paste(a.crop((1580 + FOLD, 0, W, H)), (1580, 0))
    c = c.resize((W, max(1, round(H * W / (W - FOLD)))), Image.LANCZOS)
    print("40-03", (W, H), "->", c.size)
    return save_both(c, "40-03")


def redesign_40_02():
    """双栏重排：左栏逐层演示，右栏竖排三块卡片，消除右侧大留白。"""
    im = Image.open(os.path.join(DIR, "40-02.webp")).convert("RGB")
    W, H = im.size  # 1932 x 821
    card_bg = im.getpixel((100, 400))
    box1 = im.crop((40, 75, 632, 161))
    box2 = im.crop((660, 75, 1253, 161))
    box3 = im.crop((1280, 75, 1873, 161))
    header = im.crop((40, 8, 1200, 68))
    bullets = im.crop((43, 175, 760, 710))
    NEW_W = 1430
    NEW_H = 700
    canvas = Image.new("RGB", (NEW_W, NEW_H), card_bg)
    canvas.paste(header, (40, 15))
    canvas.paste(bullets, (43, 100))
    canvas.paste(box1, (800, 100))
    canvas.paste(box2, (800, 215))
    canvas.paste(box3, (800, 330))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((12, 5, NEW_W - 14, NEW_H - 40), radius=50, outline=BORDER, width=3)
    c = canvas.resize((W, max(1, round(NEW_H * W / NEW_W))), Image.LANCZOS)
    print("40-02", (W, H), "->", c.size, "bg", card_bg)
    return save_both(c, "40-02")


if __name__ == "__main__":
    print(redesign_40_02())
    print(redesign_40_03())
