# -*- coding: utf-8 -*-
"""为正文切片生成 1200px 移动端内联版本（<name>-sm.webp）；
点击放大仍使用 2000px 原切片，兼顾首屏速度与放大清晰度。
用法: python tools/make_responsive.py [--force]
"""
import glob
import os
import sys
from PIL import Image

ROOT = r"D:\hugo\blog"
STATIC = os.path.join(ROOT, "static")
SM_W = 1200
Q = 80


def make_one(fp):
    sm = os.path.splitext(fp)[0] + "-sm.webp"
    if os.path.exists(sm) and "--force" not in sys.argv:
        return 0, 0
    im = Image.open(fp).convert("RGB")
    w, h = im.size
    if w <= SM_W:
        return 0, 0  # 原图已足够小，不生成副本
    nh = max(1, round(h * SM_W / w))
    im = im.resize((SM_W, nh), Image.LANCZOS)
    im.save(sm, format="WEBP", quality=Q, method=6)
    return os.path.getsize(fp), os.path.getsize(sm)


def main():
    files = sorted(glob.glob(os.path.join(STATIC, "images", "lessons", "*", "*-??.webp")))
    n = 0
    before = after = 0
    for fp in files:
        if fp.endswith("-sm.webp"):
            continue
        b, s = make_one(fp)
        if s:
            n += 1
            before += b
            after += s
    print("GENERATED", n, "FULL_KB", before // 1024, "SM_KB", after // 1024)


if __name__ == "__main__":
    main()
