# -*- coding: utf-8 -*-
"""把文章首图的整张巨图切成竖排多片 WebP（解决 iOS 大图降采样模糊）。
- 按横向空白带切块（取最宽 N-1 条空白带，默认 6 块）
- 每片按自身内容宽裁白，缩到目标宽（默认 2000px），再折叠片内多余垂直空白列
- 输出 static/images/lessons/<系列>/<slug>-<i>.webp，WebP quality 82
用法:
  python tools/slice_images.py --test <png> <outdir>   # 单张试切
  python tools/slice_images.py --apply [--width 2000]  # 全站切图并改文章引用
  python tools/slice_images.py --report                # 只统计
  python tools/slice_images.py --post <md>             # 单篇切图（定时任务用）
"""
import io, glob, os, re, sys, json
import numpy as np
from PIL import Image
from compact_slices import compact
from make_responsive import make_one

POSTS = r"D:\hugo\blog\content\posts"
STATIC = r"D:\hugo\blog\static"
W = 2000
Q = 82
BLOCKS = 6
GAP = 20


def slice_png(png_path, out_dir, prefix, width=W, quality=Q, blocks=BLOCKS, gap=GAP):
    im = Image.open(png_path)
    if im.mode != "RGB":
        im = im.convert("RGB")
    R = 4
    small = im.reduce(R)
    sa = np.asarray(small)
    nw_s = (sa < 240).any(axis=2)
    rows = nw_s.sum(axis=1)

    gaps = []
    in_gap = False
    start = 0
    for i, v in enumerate(rows):
        if v < 2 and not in_gap:
            start = i
            in_gap = True
        elif v >= 2 and in_gap:
            if i - start > gap // R:
                gaps.append((start, i, i - start))
            in_gap = False
    if blocks:
        gaps = sorted(gaps, key=lambda g: -g[2])[:blocks - 1]
        gaps = sorted(gaps, key=lambda g: g[0])
    bounds = [0] + [g[1] * R for g in gaps] + [im.height]
    segs = list(zip(bounds, bounds[1:]))
    segs = [(y0, y1) for y0, y1 in segs if y1 - y0 > 40]

    os.makedirs(out_dir, exist_ok=True)
    out = []
    for y0, y1 in segs:
        ys0, ys1 = y0 // R, min(nw_s.shape[0], max(y0 // R + 1, y1 // R))
        cols = nw_s[ys0:ys1, :].sum(axis=0)
        xs = np.where(cols > 1)[0]
        if len(xs) == 0:
            continue
        x1 = min(im.width, int((xs.max() + 1) * R) + 16)
        crop = im.crop((0, y0, x1, y1))
        h = max(1, round(crop.height * width / crop.width))
        r = crop.resize((width, h), Image.LANCZOS)
        del crop
        # 折叠切片内多余留白（右侧/卡片间），减少宽度并提升手机端字号
        r, _ = compact(r)
        n = len(out) + 1
        fp = os.path.join(out_dir, "%s-%02d.webp" % (prefix, n))
        r.save(fp, format="WEBP", quality=quality, method=6)
        make_one(fp)
        out.append((fp, r.size, os.path.getsize(fp)))
        del r
    del sa, nw_s, small, im
    return out


def find_articles():
    res = []
    for p in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        s = io.open(p, encoding="utf-8").read()
        m = re.search(r"!\[[^\]]*\]\((/images/lessons/[^)]+\.png)\)", s)
        if m:
            res.append((p, m.group(1)))
    return res


if "--test" in sys.argv:
    i = sys.argv.index("--test")
    src, outdir = sys.argv[i + 1], sys.argv[i + 2]
    r = slice_png(src, outdir, os.path.splitext(os.path.basename(src))[0])
    for fp, size, sz in r:
        print(os.path.basename(fp), size, round(sz / 1024), "KB")
    sys.exit(0)

def process_post(p, img):
    """对单篇文章的首图切 6 片并替换引用。返回切片数（0 表示跳过）。"""
    fp = os.path.join(STATIC, img.lstrip("/").replace("/", os.sep))
    if not os.path.exists(fp):
        print("SKIP_NO_IMG", os.path.basename(p), img)
        return 0
    rel = img.lstrip("/")            # images/lessons/<系列>/<slug>.png
    out_dir = os.path.dirname(os.path.join(STATIC, rel.replace("/", os.sep)))
    prefix = os.path.splitext(os.path.basename(rel))[0]
    if os.path.exists(os.path.join(out_dir, prefix + "-01.webp")):
        print("ALREADY", prefix)
        return 0
    parts = slice_png(fp, out_dir, prefix)
    if not parts:
        print("EMPTY_SLICE", prefix)
        return 0
    s = io.open(p, encoding="utf-8").read()
    m = re.search(r"!\[([^\]]*)\]\((/images/lessons/[^)]+\.png)\)", s)
    alt = m.group(1)
    base = "/images/lessons/" + os.path.dirname(rel.split("images/lessons/")[1]).replace(os.sep, "/") + "/" + prefix
    new_imgs = "\n".join(
        "![%s（%d/%d）](%s-%02d.webp)" % (alt, k + 1, len(parts), base, k + 1)
        for k in range(len(parts)))
    s2 = s[:m.start()] + new_imgs + s[m.end():]
    io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    print("SLICED", prefix, len(parts), [x[1] for x in parts])
    return len(parts)


if "--post" in sys.argv:
    i = sys.argv.index("--post")
    post_path = sys.argv[i + 1]
    s = io.open(post_path, encoding="utf-8").read()
    m = re.search(r"!\[[^\]]*\]\((/images/lessons/[^)]+\.png)\)", s)
    if not m:
        print("NO_PNG_REF", post_path)
        sys.exit(0)
    process_post(post_path, m.group(1))
    sys.exit(0)

arts = find_articles()
print("ARTICLES_WITH_IMG", len(arts))
if "--report" in sys.argv or "--apply" not in sys.argv:
    miss = 0
    for p, img in arts:
        fp = os.path.join(STATIC, img.lstrip("/").replace("/", os.sep))
        if not os.path.exists(fp):
            miss += 1
            print("MISSING_IMG", os.path.basename(p), img)
    print("MISSING", miss)
    if "--apply" not in sys.argv:
        sys.exit(0)

done = 0
for p, img in arts:
    if process_post(p, img):
        done += 1

print("DONE", done)
