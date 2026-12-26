# -*- coding: utf-8 -*-
"""把已切片的 JPEG 批量转 WebP 并替换文章引用（quality 82）。
用法:
  python tools/jpg_to_webp.py                 # 转 WebP + 替换引用
  python tools/jpg_to_webp.py --delete-jpg    # 同时删除旧 jpg（确认无引用后执行）
"""
import glob, io, os, re, sys
from PIL import Image

POSTS = r"D:\hugo\blog\content\posts"
STATIC = r"D:\hugo\blog\static"
Q = 82
PAT = re.compile(r"(/images/lessons/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+-[0-9][0-9])\.jpg")


def main():
    jpgs = sorted(glob.glob(os.path.join(STATIC, "images", "lessons", "*", "*-[0-9][0-9].jpg")))
    old_total = new_total = 0
    made = 0
    for jp in jpgs:
        wp = os.path.splitext(jp)[0] + ".webp"
        old_total += os.path.getsize(jp)
        if os.path.exists(wp):
            new_total += os.path.getsize(wp)
            made += 1
            continue
        im = Image.open(jp)
        if im.mode != "RGB":
            im = im.convert("RGB")
        im.save(wp, format="WEBP", quality=Q, method=6)
        im.close()
        new_total += os.path.getsize(wp)
        made += 1
    print("CONVERTED", made, "jpg %.1fMB -> webp %.1fMB (%.0f%%)" % (
        old_total / 1048576.0, new_total / 1048576.0,
        100.0 * new_total / max(1, old_total)))

    files = refs = 0
    for p in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        s = io.open(p, encoding="utf-8").read()
        s2, n = PAT.subn(r"\1.webp", s)
        if n:
            io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
            files += 1
            refs += n
    print("POSTS_CHANGED", files, "REFS", refs)

    left = 0
    for p in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        s = io.open(p, encoding="utf-8").read()
        left += len(PAT.findall(s))
    print("LEFT_JPG_REFS", left)

    if "--delete-jpg" in sys.argv and left == 0:
        removed = 0
        for jp in jpgs:
            if os.path.exists(os.path.splitext(jp)[0] + ".webp"):
                os.remove(jp)
                removed += 1
        print("REMOVED_JPG", removed)


if __name__ == "__main__":
    main()
