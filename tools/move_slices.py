# -*- coding: utf-8 -*-
"""把文章开头堆叠的图解切片，按内容就近插入正文对应章节标题之后。
- 有可用 excalidraw 块标题（①..⑩ 开头、长度>=10、字号>=13，数量=切片数-1）→ 文本相似度精确匹配
- 否则 → 把切片均匀分布到正文内容小节（排除目标/地图/回顾/练习/预告等元信息节）
- 第 1 片（总览）→ 放到「知识地图」节；没有该节则留在开头
用法: python _move_slices.py [--apply] [--only <md文件名>]
"""
import io, glob, json, os, re, sys

POSTS = r"D:\hugo\blog\content\posts"
ALGO_DIR = r"E:\WorkBuddy AI\spaces\2026_12_09_08-19-29\算法\Python\课程"
TECH_DIR = r"C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\编程\Python\课程"
PSY_DIR = r"C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\心理学\课程"
APPLY = "--apply" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None

SKIP_HEAD = re.compile(r"学习目标|知识地图|本课定位|重点回顾|课后练习|下一课预告|作业|自测|文件清单|第三方库|附录|环境|导读|参考资料|课程文件|总结|预告|复盘|目录|一句话说清|最小可验证|最小闭环|构建顺序|路线表|交付物|进度表")
MAP_HEAD = re.compile(r"知识地图|全景|导图|结构图")


def fm_get(s, key):
    m = re.search(r"(?m)^%s:\s*\"?([^\"\n]+)\"?" % key, s)
    return m.group(1).strip() if m else ""


def series_of(fn):
    if fn.startswith("python-algo"):
        return "algo"
    if fn.startswith("py-tech-stack") or fn.startswith("python-tech"):
        return "tech"
    if fn.startswith("psychology"):
        return "psy"
    return ""


def find_ex(series, lesson):
    if series == "algo":
        d, pat = ALGO_DIR, "第%d课_*_图解.excalidraw"
    elif series == "tech":
        d, pat = TECH_DIR, "第%d课_*_图解.excalidraw"
    else:
        d, pat = PSY_DIR, "心理学第%d课_*_图解.excalidraw"
    c = [x for x in glob.glob(os.path.join(d, pat % lesson)) if x.endswith(".excalidraw")]
    return c[0] if c else ""


def circled_heads(ex_path):
    try:
        d = json.load(io.open(ex_path, encoding="utf-8"))
    except Exception:
        return []
    ts = [e for e in d.get("elements", []) if e.get("type") == "text"]
    ts.sort(key=lambda e: (e.get("y", 0), e.get("x", 0)))
    out = []
    for e in ts:
        t = e.get("text", "").strip()
        if re.match(r"^[①②③④⑤⑥⑦⑧⑨⑩]", t) and len(t) >= 10 and e.get("fontSize", 0) >= 13:
            out.append(t)
    return out


def clean(t):
    t = re.sub(r"[①②③④⑤⑥⑦⑧⑨⑩（）()：:，,。.、·\-—`*_~|/\s]+", "", t)
    t = re.sub(r"\d+", "", t)
    return t.lower()


def bigrams(t):
    t = clean(t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def w2(b):
    return 1.0 if any("\u4e00" <= c <= "\u9fff" for c in b) else 0.25


def score(title, head):
    a, b = bigrams(title), bigrams(head)
    base = 0
    if a and b:
        inter = sum(w2(x) for x in (a & b))
        norm = (sum(w2(x) for x in a) * sum(w2(x) for x in b)) ** 0.5
        base = inter / norm if norm else 0
    caps_a = set(re.findall(r"[A-Z]{2,}", title))
    caps_b = set(re.findall(r"[A-Z]{2,}", head))
    STOP = {"python", "git", "code", "json", "csv", "txt", "html", "http", "api", "url",
            "file", "test", "demo", "the", "and", "for", "with", "def", "import", "class",
            "print", "list", "dict", "str", "int", "none", "true", "false", "asyncio", "sql", "sqlite"}
    words_a = set(w.lower() for w in re.findall(r"[A-Za-z]{3,}", title)) - STOP
    words_b = set(w.lower() for w in re.findall(r"[A-Za-z]{3,}", head)) - STOP
    bonus = 0.35 * len(caps_a & caps_b) + 0.2 * len(words_a & words_b)
    return base + bonus


def move_one(p):
    fn = os.path.basename(p)
    s = io.open(p, encoding="utf-8").read()
    lines = s.split("\n")
    idxs = [i for i, l in enumerate(lines) if re.match(r"!\[[^\]]*\]\(/images/lessons/[^)]+-\d\d\.(?:jpg|webp)\)", l.strip())]
    if len(idxs) < 2:
        return None
    imgs = [lines[i].strip() for i in idxs]
    body_lines = [l for i, l in enumerate(lines) if i not in set(idxs)]
    s2 = re.sub(r"\n{3,}", "\n\n", "\n".join(body_lines))
    out_lines = s2.split("\n")
    h2 = []
    _inf = False
    for _i, _l in enumerate(out_lines):
        if _l.strip().startswith("```"):
            _inf = not _inf
            continue
        if not _inf and _l.startswith("## "):
            h2.append((_i, _l))
    n = len(imgs)

    # 找总览片位置：知识地图节
    top_idx = None
    for i, l in h2:
        if MAP_HEAD.search(l):
            top_idx = i
            break
    if top_idx is None:
        # 留在开头：插在 front matter 结束 + 引用块之后的第一处（保持原位）
        # 取原文件里第一张切片所在行的位置：front matter 后
        fm_end = 0
        cnt = 0
        for i, l in enumerate(out_lines):
            if l.strip() == "---":
                cnt += 1
                if cnt == 2:
                    fm_end = i
                    break
        # 引用块之后
        j = fm_end + 1
        while j < len(out_lines) and (out_lines[j].strip() == "" or out_lines[j].startswith(">")):
            j += 1
        top_idx = j - 1
        top_after = True
    else:
        top_after = True

    series = series_of(fn)
    lesson = int(re.sub(r"\D", "", fm_get(s2, "lesson") or "0") or 0)
    ex = find_ex(series, lesson) if lesson else ""
    heads = circled_heads(ex) if ex else []
    mode = "exact"
    if len(heads) != n - 1:
        mode = "even"
        heads = []

    # 内容节
    content = [(i, l) for i, l in h2 if not SKIP_HEAD.search(l[3:])]
    if not content:
        content = h2

    assign = {}  # line_index -> [img lines]
    mapping = []
    if mode == "exact":
        taken = set()
        trial = []
        hit = 0
        min_sc = 9
        for k in range(1, n):
            head = heads[k - 1]
            cands = sorted(((score(l[3:], head), j) for j, (i, l) in enumerate(h2) if j not in taken),
                           key=lambda x: (-x[0], x[1]))
            if cands and cands[0][0] >= 0.12:
                j = cands[0][1]
                taken.add(j)
                min_sc = min(min_sc, cands[0][0])
                trial.append((imgs[k], h2[j][0], h2[j][1], head, True))
                hit += 1
            else:
                trial.append((imgs[k], None, None, head, False))
        if hit < (n - 1) or min_sc < 0.12:
            mode = "even"
        else:
            for img, li, title, head, ok in trial:
                if ok:
                    assign.setdefault(li, []).append(img)
                    mapping.append((img, title, head))
                else:
                    k = int(img.split("-")[-1].split(".")[0]) - 1
                    j = round((k - 1) * (len(content) - 1) / max(1, n - 2)) if n > 2 else 0
                    j = min(j, len(content) - 1)
                    li2 = content[j][0]
                    assign.setdefault(li2, []).append(img)
                    mapping.append((img, content[j][1] + " [even-fallback]", head))
    if mode == "even":
        k = n - 1
        for idx in range(k):
            if len(content) >= k:
                j = round(idx * (len(content) - 1) / max(1, k - 1))
            else:
                j = idx % len(content)
            li = content[j][0]
            assign.setdefault(li, []).append(imgs[idx + 1])
            mapping.append((imgs[idx + 1], content[j][1], ""))

    # 组装
    res = []
    for i, l in enumerate(out_lines):
        res.append(l)
        if i in assign:
            res.append("")
            for img in assign[i]:
                res.append(img)
            res.append("")
        if top_idx == i:
            # 总览片
            if top_after:
                res.append("")
                res.append(imgs[0])
                res.append("")
    # 压缩多余空行
    txt = "\n".join(res)
    txt = re.sub(r"\n{4,}", "\n\n\n", txt)
    return txt, mode, mapping, imgs[0]


targets = sorted(glob.glob(os.path.join(POSTS, "*.md")))
if ONLY:
    targets = [os.path.join(POSTS, ONLY)]
cnt = {"exact": 0, "even": 0}
for p in targets:
    r = move_one(p)
    if not r:
        continue
    txt, mode, mapping, top = r
    cnt[mode] += 1
    if ONLY or len(sys.argv) < 2:
        print("==", os.path.basename(p), mode)
        print("   [top]", top.split("/")[-1])
        for img, tgt, head in mapping:
            print("   ", img.split("/")[-1], "->", tgt[:46], "|", head[:36])
    if APPLY:
        io.open(p, "w", encoding="utf-8", newline="\n").write(txt)
print("MODE", cnt, "APPLY", APPLY)
