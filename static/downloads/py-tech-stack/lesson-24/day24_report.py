# -*- coding: utf-8 -*-
"""
day24_report.py —— 第十层：把结果写成文件（给人看的两份）

跑完十节，数字散在十个脚本的输出里。这一节把它们汇总成两份文件：

  注意力权重.csv  —— 机器看：40 条留言 × 每个词的权重，可以丢进 Excel
  注意力报告.md   —— 人看：一页纸说清本课结论

运行：python day24_report.py
"""
import csv
import os

import day24_data as A

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "注意力权重.csv")
MD_PATH = os.path.join(HERE, "注意力报告.md")

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)

# ---------- 1. CSV：每条留言 × 每个词 ----------
rows_out = []
for num, text, label in rs:
    toks, ws = A.weights_of(text, space, q, 0.1)
    if not toks:
        rows_out.append([num, label, text, "", "", "", ""])
        continue
    top_i = max(range(len(ws)), key=lambda i: ws[i])
    rows_out.append([num, label, text, len(toks), toks[top_i], "%.4f" % max(ws),
                     " ".join("%s:%.4f" % (w, x) for w, x in zip(toks, ws))])

with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["编号", "标签", "留言", "可用词数", "权重最高的词", "最大权重", "全部权重"])
    w.writerows(rows_out)

# ---------- 2. 汇总数字 ----------
acc = {}
for name, mode, temp in [("平均", "mean", 1.0), ("加权0.25", "attn", 0.25),
                         ("加权0.10", "attn", 0.1), ("取最大", "max", 1.0)]:
    acc[name] = A.loo(mode, temp)

t025 = "包装结实，苹果一个没压坏，放心"
toks025, ws025 = A.weights_of(t025, space, q, 0.1)

# ---------- 3. Markdown ----------
lines = []
lines.append("# 注意力权重报告（第 24 课）\n")
lines.append("> 语料：%d 条标注留言；词向量：第 23 课 Skip-gram，%d 词 × %d 维；"
             "问题向量 q：训练集「好评平均 − 差评平均」\n"
             % (len(rs), len(vocab), A.DIM))
lines.append("## 一、分类准确率（留一法 40 次）\n")
lines.append("| 池化方式 | 判对 | 准确率 |")
lines.append("|---|---|---|")
for name in ("平均", "加权0.25", "加权0.10", "取最大"):
    lines.append("| %s | %d / 40 | %.1f%% |" % (name, acc[name], 100.0 * acc[name] / 40))
lines.append("")
lines.append("对照：第 18 课朴素贝叶斯 9 / 10 = 90%（测试集切法不同，仅作量级参考）。\n")
lines.append("## 二、025 那条留言的权重（温度 0.10）\n")
lines.append("原文：`%s`\n" % t025)
lines.append("| 词 | 权重 |")
lines.append("|---|---|")
for w, x in zip(toks025, ws025):
    lines.append("| %s | %.4f |" % (w, x))
lines.append("")
lines.append("结论：注意力把「压坏」判为最重要（%.4f），人眼也会这么看。"
             "但「压坏」前面那个「没」在第 16 课就被停用词表删了，"
             "所以判成差评 —— **注意力治不了上游的错**。\n" % max(ws025))
lines.append("## 三、权重最高的词（40 条，温度 0.10）\n")
lines.append("| 编号 | 标签 | 权重最高的词 | 最大权重 |")
lines.append("|---|---|---|---|")
for r in rows_out:
    if r[4]:
        lines.append("| %s | %s | %s | %s |" % (r[0], r[1], r[4], r[5]))
lines.append("")
lines.append("## 四、本课五条结论\n")
lines.append("1. 平均池化给每个词 1/n，正负态度互相抵消 → 留一 65.0%。")
lines.append("2. 加权 = 每个词按 softmax(q·k/√d) 分份额 → 留一 80.0%（温度 0.10）。")
lines.append("3. 权重是「谁更重要」，不是「谁是好是坏」：q 是 0 时注意力退化成平均（26/40，一模一样）。")
lines.append("4. 温度只改「领先多少」，不改「谁第一」：Top1 词在 2.0~0.05 全程不变（命中率恒 52.5%）。")
lines.append("5. 多头要「学」才有用：手搓的三个 q 拼起来反而掉分（27/40 vs 单头 30/40）。\n")

with open(MD_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("已写入：")
print("  %s（%d 行）" % (os.path.basename(CSV_PATH), len(rows_out) + 1))
print("  %s（%d 行 / %d 字节）"
      % (os.path.basename(MD_PATH), len(lines), os.path.getsize(MD_PATH)))
print()
print("CSV 前 5 行预览：")
for r in rows_out[:5]:
    print("  %s | %s | %s | 词数 %s | Top1 %s(%.4f 已在第 6 列)"
          % (r[0], r[1], r[2][:14], r[3], r[4], float(r[5]) if r[5] else 0.0))
print()
print("报告里的准确率：%s" % acc)
