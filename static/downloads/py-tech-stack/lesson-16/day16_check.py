# -*- coding: utf-8 -*-
"""
day16_check.py —— 回读自检：机器查"对不对"
运行：python day16_check.py
思路：不看生成时的变量，重新把三个文件读回来，一条条对账
"""
import os
import csv
import json

from day16_clean import clean_text, tokenize
from day16_report import load_notes, build_report, SRC_DIR, TOP_N

ok, bad = 0, 0


def check(name, cond, detail=""):
    global ok, bad
    if cond:
        ok += 1
        print("[通过] %s %s" % (name, detail))
    else:
        bad += 1
        print("[失败] %s %s" % (name, detail))


# ---------- 0. 先重算一份"标准答案" ----------
notes = load_notes(SRC_DIR)
rep = build_report(notes)
print("重算：%d 条留言 / %d 个关键词 / %d 个去重词"
      % (len(notes), rep["total_tokens"], rep["unique"]))
print()

# ---------- 1. CSV 检查 ----------
rows = []
with open("词频表.csv", encoding="utf-8-sig") as f:
    for r in csv.reader(f):
        rows.append(r)
check("CSV 行数 = 表头 + %d 行" % TOP_N, len(rows) == TOP_N + 1, "实际 %d 行" % len(rows))
check("CSV 表头正确", rows[0] == ["排名", "词", "次数", "占比(%)", "覆盖率(%)"], str(rows[0]))
check("CSV 第 1 名是退款且 6 次", rows[1][1] == "退款" and rows[1][2] == "6", str(rows[1]))
check("CSV 次数是递减的",
      all(int(rows[i][2]) >= int(rows[i + 1][2]) for i in range(1, len(rows) - 1)))
check("CSV 没有 BOM 残留在第一格", rows[0][0] == "排名", repr(rows[0][0]))

# ---------- 2. JSON 检查 ----------
data = json.load(open("词频报告.json", encoding="utf-8"))
check("JSON 留言条数 = 12", data["留言条数"] == 12, str(data["留言条数"]))
check("JSON 词频条数 = %d" % TOP_N, len(data["词频"]) == TOP_N)
check("JSON 分类合计 = 12", sum(data["分类"].values()) == 12, str(data["分类"]))
check("JSON 词频与 CSV 一致",
      [d["词"] for d in data["词频"]] == [r[1] for r in rows[1:]])
check("JSON 明细条数 = 12", len(data["明细"]) == 12)

# ---------- 3. 业务口径检查 ----------
check("分类合计 = 留言条数",
      sum(rep["cat"].values()) == len(notes),
      "%d vs %d" % (sum(rep["cat"].values()), len(notes)))
check("覆盖率都不超过 100%",
      all(r["覆盖率"] <= 100 for r in rep["rows"]))
check("Top 次数之和 ≤ 关键词总数",
      sum(r["次数"] for r in rep["rows"]) <= rep["total_tokens"],
      "%d ≤ %d" % (sum(r["次数"] for r in rep["rows"]), rep["total_tokens"]))
check("每个词都出现在至少一条留言里",
      all(rep["doc_freq"][r["词"]] >= 1 for r in rep["rows"]))

# ---------- 4. 残留脏东西检查（最容易漏的一关） ----------
DIRTY = "，。！？；：、“”‘’（）　 \n\t"
bad_tokens = []
for n in notes:
    for t in n["tokens"]:
        if any(ch in DIRTY for ch in t):
            bad_tokens.append((n["id"], t))
check("关键词里没有标点/空格残留", len(bad_tokens) == 0, str(bad_tokens[:3]))
check("关键词没有单字",
      all(len(t) >= 2 for n in notes for t in n["tokens"]))

# ---------- 5. 幂等检查：同一份数据跑两次结果一样 ----------
rep2 = build_report(load_notes(SRC_DIR))
check("跑两次结果一致（幂等）", rep2["rows"] == rep["rows"])

print()
print("=" * 50)
print("自检结果：通过 %d 项，失败 %d 项" % (ok, bad))
print("=" * 50)
