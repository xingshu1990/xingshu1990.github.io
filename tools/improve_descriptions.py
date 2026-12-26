"""Rewrite auto-truncated front matter descriptions into clean, unique summaries.

Priority:
  1. `一句话：` / `核心一句话：` in body
  2. First bullet under 本课学习目标
  3. `核心一句话：` inside the existing description
  4. Cleaned first substantive sentence of existing description
Prefix with lesson topic from title; strip markdown/HTML; target 60-140 chars.
"""
import glob
import json
import os
import re
import sys

ROOT = "content/posts"
apply = "--apply" in sys.argv


def clean(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\*\*|__|`|~~", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -—·|：:")
    return s


def topic(title):
    t = re.sub(r"^第\s*\d+\s*课\s*[｜|：:]\s*", "", title).strip()
    t = re.sub(r"^第\s*\d+\s*课\s*", "", t).strip()
    return t


def clip(s, limit=135):
    s = clean(s)
    if len(s) <= limit:
        return s
    cut = s[:limit]
    m = list(re.finditer(r"[。！？；;]", cut))
    if m and m[-1].end() >= limit * 0.55:
        return cut[:m[-1].end()]
    return cut.rstrip("，、 ") + "…"


QUOTE_ONE = re.compile(
    r"^\s*>\s*(?:\*\*)?(?:核心一句话|一句话记住|一句话总结|一句话)[：:]\s*(.+)$"
)
SECTION_ONE = re.compile(r"^#{1,4}\s+.*(?:本课一句话总结|一句话总结|本课小结|核心结论)")


def one_line(body):
    lines = body.splitlines()
    # 1. explicit one-line takeaway quote anywhere in the article
    for l in lines:
        m = QUOTE_ONE.match(l)
        if m:
            s = clean(m.group(1))
            if 12 <= len(s) <= 220:
                return s
    # 2. first quote/bold line after a "一句话总结" heading
    for i, l in enumerate(lines):
        if SECTION_ONE.match(l):
            for l2 in lines[i + 1:i + 8]:
                s = clean(l2.lstrip("> ").strip())
                if 12 <= len(s) <= 200 and not s.startswith("#"):
                    return s
            break
    # 3. inline 核心一句话 / 一句话（排除「一句话分清」「一句话说出来」）
    for l in lines:
        m = re.search(r"(?:核心一句话|一句话)[：:]\s*(.+)$", l.strip())
        if m:
            s = clean(m.group(1))
            if 12 <= len(s) <= 220 and "分清" not in l[:20]:
                return s
    return ""


META = re.compile(r"^(?:第\s*\d+\s*课|模块[一二三四五六七八九十\d]|上节回顾|本节回顾|学习路线|本课位置|日期|上一课|主题[：:]|本节[：:])")


def objective(body):
    lines = body.splitlines()
    for i, l in enumerate(lines):
        if re.match(r"^#{1,4}\s+.*(?:学习目标|本课目标)", l):
            for l2 in lines[i + 1:i + 18]:
                m = re.match(r"^\s*\d+[.、]\s*(.+)$", l2)
                if m:
                    s = clean(m.group(1))
                    if len(s) >= 12 and not META.match(s):
                        return s
            break
    return ""


def build(title, body, old):
    t = topic(title)
    core = one_line(body)
    obj = objective(body)
    if not core:
        m = re.search(r"核心一句话[：:]\s*(.+?)(?:\s*---|\s*一、|$)", old)
        if m:
            core = clean(m.group(1))
    if core and META.match(core):
        core = ""
    if core and len(core) < 60 and obj and obj not in core:
        core = core.rstrip("。；;") + "。" + obj
    if not core:
        core = obj
    if not core:
        for l in body.splitlines()[:60]:
            m = re.match(r"^>\s*(?:本节|这节课|本课)(?!定位|目标|学习路线)[^：:]{0,6}[：:]?\s*(.+)$", l.strip())
            if m:
                s = clean(m.group(1))
                if len(s) >= 15 and not META.match(s) and not s.startswith(("步：", "步:", "：")):
                    core = s
                    break
    if not core:
        s = re.sub(r"^本课定位[：:].*?。(?:\s*承接.*?。)?", "", old)
        s = re.split(r"\s*---\s*", s)[0]
        core = clip(s, 120)
    if not core:
        return ""
    s = clip(core, 135)
    if t and t not in s[:50]:
        s = clip(t + "：" + s, 145)
    return s


seen = {}
changed = 0
samples = []
for fp in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
    txt = open(fp, encoding="utf-8").read()
    if not txt.startswith("---\n"):
        continue
    end = txt.find("\n---\n", 4)
    if end < 0:
        continue
    fm, body = txt[4:end], txt[end + 5:]
    mt = re.search(r'^title:\s*"?(.*?)"?\s*$', fm, re.M)
    md = re.search(r'^description:\s*"(.*)"\s*$', fm, re.M)
    if not mt or not md:
        continue
    new = build(mt.group(1), body, md.group(1))
    if not new or new == md.group(1):
        continue
    if new in seen:
        print("DUP", os.path.basename(fp), "with", seen[new])
        continue
    seen[new] = os.path.basename(fp)
    changed += 1
    if len(samples) < 14:
        samples.append((os.path.basename(fp), len(new), new))
    if apply:
        new_fm = fm[:md.start()] + "description: " + json.dumps(new, ensure_ascii=False) + fm[md.end():]
        with open(fp, "w", encoding="utf-8", newline="") as f:
            f.write("---\n" + new_fm + "\n---\n" + body)

for name, ln, s in samples:
    print(name, ln, s[:165])
print("CHANGED", changed, "apply=", apply)
