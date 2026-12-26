# -*- coding: utf-8 -*-
"""切片图紧凑化（面向 iPhone 竖屏阅读）：

1) 折叠垂直空白列：消除卡片之间、右侧大面积留白，每处保留 KEEP px 留白；
   用正文主体（排除上下 30px 边框）的暗像素计数判定「空白列」，
   避免外框上下横线把每一列都误判为有内容。
2) 极矮宽切片（高<220 且 宽高比>6）：在空白/低墨列处横向切成 2 段，
   使手机端整宽显示时字号更大；同步更新 Markdown 引用。

用法:
  python tools/compact_slices.py --test <webp> <outdir>
  python tools/compact_slices.py --dry-run
  python tools/compact_slices.py --apply
"""
import glob
import os
import re
import sys
from collections import defaultdict

import numpy as np
from PIL import Image

ROOT = r"D:\hugo\blog"
POSTS = os.path.join(ROOT, "content", "posts")
STATIC = os.path.join(ROOT, "static")
KEEP = 48          # 每处空白带保留的留白(px)
DARK = 215         # 暗像素阈值：min(RGB) < DARK
MIN_FRAC = 0.012   # 列内暗像素占主体高度比例 >= 该值视为有内容
MIN_CNT = 6
Q = 82
SPLIT_H = 220
SPLIT_RATIO = 6.0
SPLIT_MIN_W = 1100

IMG_REF = re.compile(r"(/images/lessons/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+-[0-9][0-9])\.webp")


def content_columns(a):
    """返回每列暗像素计数与主体高度。"""
    h = a.shape[0]
    m = min(30, h // 6)
    body = a[m:h - m]
    bh = body.shape[0]
    if bh <= 0:
        return None, 0
    cnt = (body.min(axis=2) < DARK).sum(axis=0)
    return cnt, bh


def find_gaps(cnt, bh, min_len=48):
    thr = max(MIN_CNT, int(bh * MIN_FRAC))
    has = cnt >= thr
    gaps = []
    s = None
    for x in range(len(has)):
        if not has[x] and s is None:
            s = x
        elif has[x] and s is not None:
            gaps.append((s, x))
            s = None
    if s is not None:
        gaps.append((s, len(has)))
    return [g for g in gaps if g[1] - g[0] >= min_len]


def compact(im, keep=KEEP):
    """折叠垂直空白列，返回 (新图, 删除像素总数)。"""
    a = np.asarray(im.convert("RGB"))
    h, w, _ = a.shape
    cnt, bh = content_columns(a)
    if cnt is None:
        return im, 0
    gaps = find_gaps(cnt, bh)
    drop = []
    for a0, a1 in gaps:
        L = a1 - a0
        if L > keep:
            if a1 >= w - 60:
                # 贴右侧外框的空白：保留靠右的 keep，保住右侧圆角边框
                d0, d1 = a0, a1 - keep
            else:
                d0 = a0 + (L - keep) // 2
                d1 = d0 + (L - keep)
            drop.append((d0, d1))
    if not drop:
        return im, 0
    removed = sum(d1 - d0 for d0, d1 in drop)
    if removed > w * 0.65:
        # 安全上限：不删超过 65% 宽度，避免误伤深色/异常图
        return im, 0
    mask = np.ones(w, dtype=bool)
    for d0, d1 in drop:
        mask[d0:d1] = False
    return Image.fromarray(a[:, mask, :], "RGB"), removed


def split_horizontal(im, cnt=None):
    """仅在中部存在真实空白带（>=16px）时横切为 2 段，避免切断文字。"""
    w, h = im.size
    a = np.asarray(im.convert("RGB"))
    if cnt is None:
        cnt, bh = content_columns(a)
    else:
        _, bh = content_columns(a)
    gaps = find_gaps(cnt, bh, min_len=16)
    cands = [g for g in gaps if int(w * 0.28) <= (g[0] + g[1]) / 2 <= int(w * 0.72)]
    if not cands:
        return [im]
    g = min(cands, key=lambda g: abs((g[0] + g[1]) / 2 - w / 2))
    cut = (g[0] + g[1]) // 2
    if cut < 240 or w - cut < 240:
        return [im]
    return [im.crop((0, 0, cut, h)), im.crop((cut, 0, w, h))]


def process_one(fp, outdir=None, prefix=None, do_split=False):
    im = Image.open(fp)
    w, h = im.size
    c, removed = compact(im)
    nw, nh = c.size
    parts = [c]
    if do_split and h < SPLIT_H and w / max(1, h) > SPLIT_RATIO and nw >= SPLIT_MIN_W:
        cnt, _ = content_columns(np.asarray(c.convert("RGB")))
        parts = split_horizontal(c, cnt)
    return {"src": fp, "old": (w, h), "compact": (nw, nh), "removed": removed,
            "parts": parts, "base": prefix or os.path.splitext(os.path.basename(fp))[0],
            "outdir": outdir or os.path.dirname(fp)}


def save_results(info, suffix=""):
    out = []
    for i, p in enumerate(info["parts"], 1):
        name = "%s-c%02d.webp" % (info["base"], i) if suffix else "%s.webp" % info["base"]
        if not suffix and len(info["parts"]) > 1:
            name = "%s-p%d.webp" % (info["base"], i)
        fp = os.path.join(info["outdir"], name)
        p.save(fp, format="WEBP", quality=Q, method=6)
        out.append((fp, p.size, os.path.getsize(fp)))
    return out


def all_slices():
    return sorted(glob.glob(os.path.join(STATIC, "images", "lessons", "*", "*-??.webp")))


def run_dry():
    files = all_slices()
    folded = split = 0
    px_saved = 0
    kb_before = kb_after = 0
    split_list = []
    for fp in files:
        kb_before += os.path.getsize(fp) // 1024
        info = process_one(fp)
        if info["removed"] > 0:
            folded += 1
            px_saved += info["removed"] * info["old"][1]
        if len(info["parts"]) > 1:
            split += 1
            split_list.append((os.path.relpath(fp, STATIC), info["old"], info["compact"]))
        # 估算保存后体积（仅紧凑化，不含重编码）
        if info["removed"] > 0:
            kb_after += int(os.path.getsize(fp) * info["compact"][0] / info["old"][0] / 1024)
        else:
            kb_after += os.path.getsize(fp) // 1024
    print("TOTAL", len(files), "FOLDED", folded, "SPLIT", split)
    print("PX_REMOVED", px_saved, "EST_KB", kb_before, "->", kb_after)
    print("SPLIT_LIST:")
    for s in split_list:
        print(" ", s)


def run_apply():
    files = all_slices()
    split_map = {}      # /images/lessons/dir/slug-NN -> [p1, p2]
    changed = 0
    kb_before = kb_after = 0
    for fp in files:
        kb_before += os.path.getsize(fp) // 1024
        info = process_one(fp)
        if len(info["parts"]) > 1:
            rel = "/" + os.path.relpath(fp, STATIC).replace("\\", "/")
            base, _ = os.path.splitext(rel)
            split_map[base] = ["%s-p%d.webp" % (base, i) for i in range(1, len(info["parts"]) + 1)]
            res = save_results(info)
            os.remove(fp)
            changed += 1
            for _, _, b in res:
                kb_after += b // 1024
        elif info["removed"] > 0:
            res = save_results(info)
            kb_after += sum(b // 1024 for _, _, b in res)
            changed += 1
        else:
            kb_after += os.path.getsize(fp) // 1024
    print("IMAGES_CHANGED", changed, "SPLIT", len(split_map), "KB", kb_before, "->", kb_after)

    # 更新 Markdown 引用
    posts_changed = 0
    refs_changed = 0
    for mp in glob.glob(os.path.join(POSTS, "**", "*.md"), recursive=True):
        s = open(mp, encoding="utf-8").read()
        lines = s.splitlines(True)
        out = []
        hit = False
        for line in lines:
            m = IMG_REF.search(line)
            if m and m.group(1) in split_map:
                hit = True
                refs_changed += 1
                alt = re.search(r"!\[([^\]]*)\]", line)
                alt_txt = alt.group(1) if alt else ""
                paths = split_map[m.group(1)]
                for i, p in enumerate(paths, 1):
                    out.append("![%s（%d/%d）](%s)\n" % (alt_txt, i, len(paths), p))
            else:
                out.append(line)
        if hit:
            open(mp, "w", encoding="utf-8", newline="").write("".join(out))
            posts_changed += 1
    print("POSTS_CHANGED", posts_changed, "REFS_CHANGED", refs_changed)


def main():
    if "--test" in sys.argv:
        i = sys.argv.index("--test")
        src, outdir = sys.argv[i + 1], sys.argv[i + 2]
        os.makedirs(outdir, exist_ok=True)
        info = process_one(src, outdir, prefix=os.path.splitext(os.path.basename(src))[0])
        print("OLD", info["old"], "-> COMPACT", info["compact"], "parts:", len(info["parts"]),
              "removed", info["removed"])
        for fp, sz, b in save_results(info, suffix="test"):
            print(" ", os.path.basename(fp), sz, b // 1024, "KB")
        return

    if "--dry-run" in sys.argv:
        run_dry()
        return

    if "--apply" in sys.argv:
        run_apply()
        return

    print(__doc__)


if __name__ == "__main__":
    main()
