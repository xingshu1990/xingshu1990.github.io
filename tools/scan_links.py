# -*- coding: utf-8 -*-
"""扫描全站文章内链现状：数量、断链、分布与可加位置。"""
import collections
import glob
import os
import re

POSTS = r"D:\hugo\blog\content\posts"
PAT = re.compile(r"\[[^\]]*\]\((/(?:python-algorithm|psychology|py-tech-stack)/[^)#\s]*)\)")


def main():
    posts = sorted(glob.glob(os.path.join(POSTS, "**", "*.md"), recursive=True))
    urls = {}
    for p in posts:
        s = open(p, encoding="utf-8").read()
        m = re.search(r'^url:\s*"?([^"\n]+)', s, re.M)
        if m:
            urls[m.group(1).strip()] = p
    print("POSTS", len(posts), "URLS", len(urls))
    tot = 0
    withlink = 0
    bad = collections.Counter()
    targets = collections.Counter()
    per = collections.Counter()
    sec = collections.Counter()
    for p in posts:
        lines = open(p, encoding="utf-8").read().splitlines()
        s = "\n".join(lines)
        ms = [m.group(1) for m in PAT.finditer(s)]
        if ms:
            withlink += 1
        tot += len(ms)
        per[len(ms)] += 1
        cur = ""
        for line in lines:
            if line.startswith("## "):
                cur = line[3:].strip()
            for m in PAT.finditer(line):
                t = m.group(1)
                targets[t] += 1
                sec[cur] += 1
                if t not in urls:
                    bad[t] += 1
    print("TOTAL_INTERNAL_LINKS", tot, "POSTS_WITH_LINKS", withlink, "BROKEN", len(bad))
    print("DIST", dict(sorted(per.items())))
    print("TOP_TARGETS", targets.most_common(10))
    print("TOP_SECTIONS", sec.most_common(10))
    for t, c in bad.most_common(20):
        print("BAD", t, c)
    print("--- POSTS WITH 0 LINKS ---")
    for p in posts:
        s = open(p, encoding="utf-8").read()
        if not PAT.search(s):
            m = re.search(r'^title:\s*"?([^"\n]+)', s, re.M)
            u = re.search(r'^url:\s*"?([^"\n]+)', s, re.M)
            print(" ", os.path.basename(p), "|", u.group(1).strip() if u else "?", "|",
                  (m.group(1).strip() if m else "?")[:70], "| chars", len(s))


if __name__ == "__main__":
    main()
