# -*- coding: utf-8 -*-
"""低内存扫描旧版出处表述与下载卡片一致性。只读。"""
import json, os, glob, re

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "posts")
D = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "downloads.json"), encoding="utf-8"))
URL = re.compile(r'^url:\s*"([^"]+)"', re.M)
PYNAME = re.compile(r'(?<![\w\-/])([A-Za-z0-9_\-\u4e00-\u9fff]+\.py)(?![\w])')
REF = re.compile(r'下载卡片|完整代码见|完整源码见|源码见|见文件|见同目录')

def main():
    hit_keys = set()
    for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        txt = open(fp, encoding="utf-8", errors="replace").read()
        m = URL.search(txt)
        key = m.group(1) if m else ""
        entry = D.get(key)
        singles = set()
        if entry:
            for s in entry.get("singles", []):
                singles.add(s.get("name", ""))
                singles.update(s.get("alias", []) or [])
        code = False
        refs = []
        for i, l in enumerate(txt.splitlines(), 1):
            if l.strip().startswith("```"):
                code = not code
                continue
            if not code and REF.search(l):
                refs.append((i, l.strip()[:150]))
        if refs:
            hit_keys.add(key)
            mention = set(PYNAME.findall("\n".join(s for _, s in refs)))
            miss = mention - singles
            print(f"{os.path.basename(fp)} | key={key} | card={'YES' if entry else 'NO '} | singles={len(singles)} | miss={','.join(sorted(miss)) or '-'}")
            for i, s in refs:
                print(f"    {i}: {s}")
    print("\nTOTAL_REF_FILES", len(hit_keys), "WITH_CARD", sum(1 for k in hit_keys if k in D), "NO_CARD", sorted(k for k in hit_keys if k not in D))

if __name__ == "__main__":
    main()
