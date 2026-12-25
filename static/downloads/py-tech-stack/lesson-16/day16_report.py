# -*- coding: utf-8 -*-
"""
day16_report.py —— 第 16 课主程序：12 条脏留言 → 一份关键词报告
运行：python day16_report.py
产出：词频表.csv（给 Excel）、词频报告.md（给人看）、词频报告.json（给程序读）
"""
import os
import json
import csv
from collections import Counter

from day16_clean import clean_text, tokenize, STOPWORDS

SRC_DIR = "留言"
TOP_N = 15

# 分类规则表：顺序就是优先级，命中就停（第 11 课"规则表代替一堆 if"）
CATEGORY_RULES = [
    ("退款诉求", ["退款", "补发", "到账", "没动静", "少"]),
    ("配送问题", ["配送", "自提点", "太慢", "什么时候", "提前", "无接触", "远"]),
    ("商品质量", ["坏果", "压坏", "烂了", "质量", "新鲜", "包装", "缺货"]),
    ("服务态度", ["团长", "服务", "回复", "点赞", "建议"]),
]


def read_text_safe(path):
    """按 utf-8-sig → utf-8 → gbk 顺序试，哪个通用哪个"""
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(replace)"


def load_notes(folder):
    """扫描文件夹，只收 .txt，逐条读成字典"""
    notes = []
    if not os.path.exists(folder):
        print("找不到文件夹：", folder)
        return notes
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".txt"):   # 过滤掉 说明.md 之类
            continue
        path = os.path.join(folder, name)
        raw, enc = read_text_safe(path)
        notes.append({
            "id": name.replace(".txt", ""),
            "raw": raw,
            "enc": enc,
        })
    return notes


def classify(text):
    """按规则表给一条留言贴一个类别；都不中就归『其他』"""
    for cat, kws in CATEGORY_RULES:
        for kw in kws:
            if kw in text:
                return cat
    return "其他"


def build_report(notes):
    """核心统计：词频、覆盖率、分类、字数"""
    counter = Counter()      # 词 → 总次数
    doc_freq = Counter()     # 词 → 出现在几条留言里（覆盖率用）
    cat_counter = Counter()  # 类别 → 条数
    total_chars = 0

    for n in notes:
        text = clean_text(n["raw"])
        n["text"] = text
        n["chars"] = len(text.replace(" ", ""))
        n["tokens"] = tokenize(n["raw"])
        n["cat"] = classify(text)
        total_chars += n["chars"]

        counter.update(n["tokens"])                 # 一次加一整批
        doc_freq.update(set(n["tokens"]))           # set 去重 → 每条只算 1 次
        cat_counter[n["cat"]] += 1

    total_tokens = sum(counter.values())
    rows = []
    for word, n in counter.most_common(TOP_N):
        rows.append({
            "词": word,
            "次数": n,
            "占比": round(n / total_tokens * 100, 1) if total_tokens else 0.0,
            "覆盖率": round(doc_freq[word] / len(notes) * 100, 1) if notes else 0.0,
        })

    return {
        "notes": notes,
        "rows": rows,
        "total_tokens": total_tokens,
        "unique": len(counter),
        "total_chars": total_chars,
        "cat": cat_counter,
        "doc_freq": doc_freq,
        "counter": counter,
    }


def print_console(rep):
    """在屏幕上打一份能直接读的报告"""
    notes = rep["notes"]
    print("=" * 64)
    print("客服留言关键词报告")
    print("=" * 64)
    print("留言 %d 条 ｜ 有效字数 %d ｜ 关键词 %d 个 ｜ 去重后 %d 个"
          % (len(notes), rep["total_chars"], rep["total_tokens"], rep["unique"]))
    print("平均每条 %d 字、%.1f 个关键词"
          % (rep["total_chars"] / len(notes), rep["total_tokens"] / len(notes)))
    print()

    print("-" * 64)
    print("Top %d 关键词" % TOP_N)
    print("-" * 64)
    print("%-10s %6s %8s %8s" % ("词", "次数", "占比", "覆盖率"))
    for r in rep["rows"]:
        print("%-10s %6d %7.1f%% %7.1f%%" % (r["词"], r["次数"], r["占比"], r["覆盖率"]))

    top10 = sum(r["次数"] for r in rep["rows"][:10])
    print("Top10 累计占全部关键词的 %.1f%%" % (top10 / rep["total_tokens"] * 100))
    print()

    print("-" * 64)
    print("留言分类")
    print("-" * 64)
    for cat, n in rep["cat"].most_common():
        print("%-8s %2d 条  %5.1f%%" % (cat, n, n / len(notes) * 100))
    print()

    print("-" * 64)
    print("逐条明细")
    print("-" * 64)
    for n in notes:
        print("%s [%s] %s" % (n["id"], n["cat"], "／".join(n["tokens"])))


def write_csv(rep, path="词频表.csv"):
    """给 Excel 看的表：必须 utf-8-sig + newline=''"""
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["排名", "词", "次数", "占比(%)", "覆盖率(%)"])
        for i, r in enumerate(rep["rows"], start=1):
            w.writerow([i, r["词"], r["次数"], r["占比"], r["覆盖率"]])
    return path


def write_markdown(rep, path="词频报告.md"):
    """给人看的报告：Markdown 表格，可直接贴到文档/邮件里"""
    lines = []
    lines.append("# 客服留言关键词报告")
    lines.append("")
    lines.append("- 留言条数：%d" % len(rep["notes"]))
    lines.append("- 有效字数：%d" % rep["total_chars"])
    lines.append("- 关键词总数：%d（去重后 %d）" % (rep["total_tokens"], rep["unique"]))
    lines.append("")
    lines.append("## 一、Top %d 关键词" % TOP_N)
    lines.append("")
    lines.append("| 排名 | 词 | 次数 | 占比 | 覆盖率 |")
    lines.append("|---|---|---|---|---|")
    for i, r in enumerate(rep["rows"], start=1):
        lines.append("| %d | %s | %d | %.1f%% | %.1f%% |"
                     % (i, r["词"], r["次数"], r["占比"], r["覆盖率"]))
    lines.append("")
    lines.append("## 二、留言分类")
    lines.append("")
    lines.append("| 类别 | 条数 | 占比 |")
    lines.append("|---|---|---|")
    for cat, n in rep["cat"].most_common():
        lines.append("| %s | %d | %.1f%% |" % (cat, n, n / len(rep["notes"]) * 100))
    lines.append("")
    lines.append("## 三、结论")
    lines.append("")
    top = rep["rows"][0]
    worst = rep["cat"].most_common(1)[0]
    lines.append("1. 最热的词是「%s」，出现 %d 次，%d 条留言里有 %.1f%% 提到它。"
                 % (top["词"], top["次数"], len(rep["notes"]), top["覆盖率"]))
    lines.append("2. 最大的问题是「%s」，占 %d/%d 条。"
                 % (worst[0], worst[1], len(rep["notes"])))
    lines.append("3. Top10 关键词覆盖了全部关键词的 %.1f%%，剩下的是长尾。"
                 % (sum(r["次数"] for r in rep["rows"][:10]) / rep["total_tokens"] * 100))
    lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def write_json(rep, path="词频报告.json"):
    """给程序读的：整包搬运，结构不丢"""
    data = {
        "生成时间": "2026-12-10",
        "留言条数": len(rep["notes"]),
        "有效字数": rep["total_chars"],
        "关键词总数": rep["total_tokens"],
        "去重词数": rep["unique"],
        "词频": rep["rows"],
        "分类": dict(rep["cat"]),
        "明细": [{"id": n["id"], "类别": n["cat"], "词": n["tokens"]} for n in rep["notes"]],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def main():
    notes = load_notes(SRC_DIR)
    if not notes:
        print("没有读到任何留言，先跑 day16_make_notes.py 造数据")
        return
    rep = build_report(notes)
    print_console(rep)
    print()
    print("已写出：", write_csv(rep), "/", write_markdown(rep), "/", write_json(rep))


if __name__ == "__main__":
    main()
