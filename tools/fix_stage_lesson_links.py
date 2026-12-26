# -*- coding: utf-8 -*-
"""去掉『阶段/模块内序号』被误加的跨站内链（dry-run 默认，--apply 才写）。"""
import glob, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "posts")
# 阶段/模块前缀 + 可选阶段名/引号/间隔符 + [第N课](...)
PREFIX = r"(?:第[一二三四五六七八九十\d]+阶段|模块[一二三四五六七八九十\d]+)"
MID = r"(?:[「」『』·\s]|[^\s「」『』·：，。、（）()\[\]\d]{1,10}){0,10}"
LINK = r"(\[第\s*\d+\s*课\])\((/(?:python-algorithm|psychology|py-tech-stack)/[^)]*)\)"
PAT = re.compile(r"(" + PREFIX + MID + r")" + LINK)
# 去链后残留的方括号：阶段/模块 + [第 N 课]（后面不是 '('）
BRACKET = re.compile(r"(" + PREFIX + MID + r")\[第\s*(\d+)\s*课\](?!\()")

def main():
    apply = "--apply" in sys.argv
    total = 0
    files = 0
    for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        lines = open(fp, encoding="utf-8", errors="replace").read().splitlines(keepends=True)
        code = False
        changed = False
        for i, line in enumerate(lines):
            s = line.strip()
            if s.startswith("```"):
                code = not code
                continue
            if code or line.lstrip().startswith("!["):
                continue
            def repl(m):
                return m.group(1) + m.group(2)[1:-1]
            new, n = PAT.subn(repl, line)
            new, n2 = BRACKET.subn(lambda m: m.group(1) + "第 " + m.group(2) + " 课", new)
            cnt = n + n2
            if cnt:
                lines[i] = new
                changed = True
                total += cnt
                print(f"{os.path.basename(fp)}:{i+1} x{cnt} | {line.strip()[:170]}")
        if changed:
            files += 1
            if apply:
                with open(fp, "w", encoding="utf-8", newline="") as f:
                    f.writelines(lines)
    print(f"\nTOTAL {total} fixes in {files} files | apply={apply}")

if __name__ == "__main__":
    main()
