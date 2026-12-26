# -*- coding: utf-8 -*-
"""低内存扫描全站文章中的『图解分发/切片说明』类冗余段落。只读，不改动文件。"""
import os, re, glob, json

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "posts")

# 明确指向『邮件版/网页版/切片/按章节插入』等分发机制的说明
PATTERNS = {
    "dispatch": re.compile(r"邮件版|网页版已|按章节对应|切片插入|插入下文各小节|阅读到对应位置"),
    "guide_heading": re.compile(r"^#{1,6}\s+.*(本课图解|图解导读|图解视觉论点|图解与文件清单|图解与下一站)"),
    "zoom_tip": re.compile(r"（点击可放大）|点击可放大|点击放大查看|点开就能对照看"),
    "visual_thesis": re.compile(r"^\s*>?\s*\*?\*?(视觉论点|图解视觉论点)\*?\*?\s*[:：]"),
    "file_list": re.compile(r"\.excalidraw|\.png|\.jpg"),
}

def scan():
    rows = []
    for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(fp, ROOT).replace("\\", "/")
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        in_code = False
        for i, line in enumerate(lines, 1):
            s = line.strip()
            if s.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            hits = [k for k, p in PATTERNS.items() if p.search(s)]
            if hits:
                rows.append((rel, i, hits, s[:260]))
    return rows

if __name__ == "__main__":
    rows = scan()
    print("TOTAL", len(rows))
    for k in PATTERNS:
        sub = [r for r in rows if k in r[2]]
        print("\n===", k, len(sub), "===")
        for rel, i, hits, s in sub:
            print(f"{rel}:{i} [{','.join(hits)}] {s}")
