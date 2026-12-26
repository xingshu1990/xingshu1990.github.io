# -*- coding: utf-8 -*-
"""核对正文提到的本课专属 .py 是否都能在下载卡片/zip 中获取。只读。"""
import json, os, glob, re, zipfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(BASE, "content", "posts")
D = json.load(open(os.path.join(BASE, "data", "downloads.json"), encoding="utf-8"))
URL = re.compile(r'^url:\s*"([^"]+)"', re.M)
PYNAME = re.compile(r'(?<![\w\-/])([A-Za-z0-9_\-\u4e00-\u9fff]+\.py)(?![\w])')
LESSON = re.compile(r'^lesson:\s*(\d+)', re.M)

def main():
    for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        txt = open(fp, encoding="utf-8", errors="replace").read()
        m = URL.search(txt); key = m.group(1) if m else ""
        ml = LESSON.search(txt); ln = int(ml.group(1)) if ml else 0
        entry = D.get(key)
        avail = set()
        if entry:
            for s in entry.get("singles", []):
                avail.add(s.get("name", ""))
                avail.update(s.get("alias", []) or [])
            zp = entry.get("zip")
            if zp and os.path.exists(os.path.join(BASE, "static", zp.lstrip("/"))):
                with zipfile.ZipFile(os.path.join(BASE, "static", zp.lstrip("/"))) as z:
                    for n in z.namelist():
                        avail.add(os.path.basename(n))
        code = False; prose = []
        for i, l in enumerate(txt.splitlines(), 1):
            if l.strip().startswith("```"): code = not code; continue
            if not code: prose.append((i, l))
        names = set(PYNAME.findall("\n".join(l for _, l in prose)))
        prefixes = (f"第{ln:02d}课", f"第{ln}课", f"day{ln:02d}", f"_hw{ln:02d}", f"hw{ln:02d}")
        own = {n for n in names if n.startswith(prefixes) and "xxx" not in n and "NN" not in n}
        miss = own - avail
        if miss:
            print(f"{os.path.basename(fp)} | key={key} | card={'YES' if entry else 'NO'} | MISS={','.join(sorted(miss))}")

if __name__ == "__main__":
    main()
