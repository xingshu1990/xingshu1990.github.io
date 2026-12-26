# -*- coding: utf-8 -*-
"""按用户反馈重排第40课两张图解切片（纯 PIL，避免 numpy 与 libwebp 冲突）：
1) 40-02：三块卡片 + 逐层演示改为双栏，消除右侧大留白；
2) 40-03：加高橙/绿两条柱并把「数字+秒」改白放进柱内，缩短柱长后重绘卡片边框并等比放大，
   在宽度不变的前提下显著放大图中文字。
"""
import os
from PIL import Image, ImageChops, ImageDraw

DIR = r"D:\hugo\blog\static\images\lessons\python-algorithm"
Q = 82
BG = (246, 250, 253)
BORDER = (51, 51, 51)
ORANGE = (229, 165, 0)
GREEN = (74, 158, 75)


def save_both(im, name):
    fp = os.path.join(DIR, name + ".webp")
    im.save(fp, format="WEBP", quality=Q, method=6)
    w, h = im.size
    if w > 1200:
        sm = im.resize((1200, max(1, round(h * 1200 / w))), Image.LANCZOS)
        sm.save(os.path.join(DIR, name + "-sm.webp"), format="WEBP", quality=80, method=6)
    return fp, im.size


def recolor_to_white(crop):
    diff = ImageChops.difference(crop, Image.new("RGB", crop.size, BG)).convert("L")
    alpha = diff.point(lambda v: min(255, max(0, (v - 25) * 3)))
    out = Image.new("RGBA", crop.size, (255, 255, 255, 255))
    out.putalpha(alpha)
    return out


def fit_gap(line_heights, y_start, max_bottom, base_gap=22, min_gap=12):
    """若按 base_gap 排布会超出卡片高度，则逐步缩小行间距至 min_gap。"""
    n = len(line_heights)
    for gap in range(base_gap, min_gap - 1, -1):
        y = y_start
        for h in line_heights:
            y += h
        bottom = y_start + sum(line_heights) + gap * (n - 1)
        if bottom <= max_bottom:
            return gap, bottom
    return min_gap, y_start + sum(line_heights) + min_gap * (n - 1)


def redesign_40_03(o_end=1180, g_end=545, target_h=None):
    """重绘 40-03：色柱加高、数字内置白色、缩短色柱并放大图中文字；
    若目标高度固定导致文字排不下，自动缩小行间距，不截断、不溢出卡片。
    """
    orig = r"D:\hugo\_40-03-orig.webp"
    src = orig if os.path.exists(orig) else os.path.join(DIR, "40-03.webp")
    im = Image.open(src).convert("RGB")
    W, H = im.size  # 1770 x 704
    t1 = recolor_to_white(im.crop((1592, 168, 1715, 192)))
    t2 = recolor_to_white(im.crop((498, 218, 621, 242)))
    CW = o_end + 70
    CH = round(target_h * CW / W) if target_h else 520
    canvas = Image.new("RGB", (CW, CH), BG)
    def paste(x0, y0, x1, y1, dx, dy):
        canvas.paste(im.crop((x0, y0, x1, y1)), (dx, dy))
    paste(40, 14, 700, 50, 40, 20)      # 标题
    paste(40, 68, 800, 95, 40, 72)      # 题设
    paste(40, 125, 320, 152, 40, 125)   # 一次实测
    paste(78, 168, 370, 195, 78, 173)   # 回溯枚举
    paste(78, 216, 330, 243, 78, 237)   # BFS 跑 100 次
    d = ImageDraw.Draw(canvas)
    d.rectangle((44, 164, 74, 214), fill=ORANGE)
    d.rectangle((44, 228, 74, 278), fill=GREEN)
    d.rectangle((403, 164, o_end, 214), fill=ORANGE)
    d.rectangle((403, 228, g_end, 278), fill=GREEN)
    canvas.paste(t1, (o_end - t1.width - 12, 179), t1)
    canvas.paste(t2, (g_end - t2.width - 12, 243), t2)
    # 正文四行：若放大后超出卡片高度，自动压缩行间距
    body = [(40, 287, 900, 312), (40, 334, 700, 360),
            (40, 380, 900, 406), (40, 430, 1100, 456)]
    heights = [y1 - y0 for _, y0, _, y1 in body]
    gap, bottom = fit_gap(heights, 300, CH - 40)
    y = 300
    for (x0, y0, x1, y1), h in zip(body, heights):
        paste(x0, y0, x1, y1, 40, y)
        y += h + gap
    d.rounded_rectangle((12, 5, CW - 14, CH - 5), radius=50, outline=BORDER, width=3)
    c = canvas.resize((W, max(1, round(CH * W / CW))), Image.LANCZOS)
    print("40-03", (W, H), "->", c.size, "scale", round(W / CW, 3), "gap", gap, "bottom", bottom)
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
    NEW_W, NEW_H = 1430, 700
    canvas = Image.new("RGB", (NEW_W, NEW_H), card_bg)
    canvas.paste(header, (40, 15))
    canvas.paste(bullets, (43, 100))
    canvas.paste(box1, (800, 100))
    canvas.paste(box2, (800, 215))
    canvas.paste(box3, (800, 330))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((12, 5, NEW_W - 14, NEW_H - 40), radius=50, outline=BORDER, width=3)
    c = canvas.resize((W, max(1, round(NEW_H * W / NEW_W))), Image.LANCZOS)
    print("40-02", (W, H), "->", c.size)
    return save_both(c, "40-02")


if __name__ == "__main__":
    print(redesign_40_02())
    print(redesign_40_03())
