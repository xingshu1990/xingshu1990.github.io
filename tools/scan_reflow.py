# -*- coding: utf-8 -*-
"""低内存扫描全站切片，列出可内容重排的候选（不改动图片）。
A 类：顶部横排卡片 + 下方仅占左半幅文字（右侧大留白）→ 双栏化
B 类：彩色横条右侧有独立「数字+秒」文字 → 数字内置色柱
纯 PIL，不 import numpy（避免与本环境 libwebp 冲突）；逐张关闭 + gc。
"""
import gc
import glob
import io
import json
import os
from PIL import Image, ImageChops

ROOT = r"D:\hugo\blog\static\images\lessons"
OUT = r"D:\hugo\_reflow_candidates.json"


def scan_one(fp):
    im = Image.open(fp).convert("RGB")
    w, h = im.size
    # 缩小到 1/4 统计，显著降低内存
    s = im.resize((w // 4, h // 4), Image.BILINEAR)
    sw, sh = s.size
    px = s.load()
    bg = px[2, 2]
    # 非背景列统计（上下分区）
    top = [0] * sw
    bot = [0] * sw
    for y in range(sh):
        for x in range(sw):
            r, g, b = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 70:
                if y < sh * 0.26:
                    top[x] += 1
                else:
                    bot[x] += 1
    top_r = max((x for x in range(sw) if top[x] > 2), default=0)
    bot_r = max((x for x in range(sw) if bot[x] > 2), default=0)
    # A 类：顶部横跨 >=85%，下方内容最右 < 70%
    a_type = top_r >= sw * 0.85 and bot_r < sw * 0.70 and (top_r - bot_r) > sw * 0.18
    # B 类：橙/绿横条右侧同行有深色文字
    b_type = False
    b_info = None
    for y in range(int(sh * 0.15), int(sh * 0.85)):
        runs = []
        start = None
        for x in range(sw):
            r, g, b = px[x, y]
            is_bar = (r > 190 and 110 < g < 200 and b < 70) or (g > 130 and r < 130 and b < 130)
            if is_bar and start is None:
                start = x
            elif not is_bar and start is not None:
                if x - start >= 25:
                    runs.append((start, x))
                start = None
        if start is not None and sw - start >= 25:
            runs.append((start, sw))
        for x0, x1 in runs:
            # 条右侧 8..70px 内有深色字
            dark = 0
            for x in range(x1 + 4, min(sw, x1 + 75)):
                r, g, b = px[x, y]
                if max(r, g, b) < 150:
                    dark += 1
            if dark >= 3 and x1 < sw * 0.88:
                b_type = True
                b_info = (x0, x1, y)
                break
        if b_type:
            break
    im.close()
    s.close()
    gc.collect()
    return {"path": fp, "size": [w, h], "A": a_type, "B": b_type,
            "top_r": round(top_r / sw, 2), "bot_r": round(bot_r / sw, 2), "bar": b_info}


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*-??.webp")))
    files = [f for f in files if not f.endswith("-sm.webp")]
    res = []
    for i, fp in enumerate(files, 1):
        try:
            r = scan_one(fp)
            if r["A"] or r["B"]:
                res.append(r)
        except Exception as e:
            print("ERR", os.path.basename(fp), type(e).__name__, str(e)[:80])
        if i % 50 == 0:
            print("SCANNED", i, "/", len(files), "HITS", len(res))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    a = [r for r in res if r["A"]]
    b = [r for r in res if r["B"]]
    print("TOTAL", len(files), "HITS", len(res), "A", len(a), "B", len(b))
    for r in res[:60]:
        print(" ", os.path.basename(r["path"]), r["size"], "A" if r["A"] else "", "B" if r["B"] else "",
              r["top_r"], r["bot_r"])


if __name__ == "__main__":
    main()
