# -*- coding: utf-8 -*-
"""
day18_predict.py —— 第 18 课：用训练好的模型给测试集打分、判类、算准确率
贝叶斯判定规则：谁的总分高就判给谁
  总分(好评) = log P(好评) + log P(词1|好评) + log P(词2|好评) + ...
  总分(差评) = log P(差评) + log P(词1|差评) + log P(词2|差评) + ...
运行：python day18_predict.py
产出：分类明细.csv（给 Excel）、情感分类报告.md（给人看）
"""
import os
import csv
import math
from collections import Counter
from day18_data import load_corpus, split_data, tokenize18
from day18_train import train, LABELS

HERE = os.path.dirname(os.path.abspath(__file__))


def score(model, tokens, label):
    """一条留言在某一类下的总分：先验 log + 每个词的 log 概率"""
    s = model["log_prior"][label]
    for t in tokens:
        p = model["log_cond"][label].get(t)
        if p is None:          # 未登录词（词典外的词）：跳过，等于中性，不奖不罚
            continue
        s += p
    return s


def predict(model, text):
    """返回 (判定标签, 好评总分, 差评总分, 分词结果)"""
    tokens = tokenize18(text)
    g = score(model, tokens, "好评")
    b = score(model, tokens, "差评")
    label = "好评" if g > b else "差评"    # 打平判差评：客服场景宁可多看一眼
    return label, g, b, tokens


def evaluate(model, test_rows):
    """逐条预测并统计：准确率 + 混淆矩阵"""
    detail = []
    matrix = {(a, b): 0 for a in LABELS for b in LABELS}   # (真实, 预测) → 条数
    for num, text, true_label in test_rows:
        pred, g, b, tokens = predict(model, text)
        ok = pred == true_label
        matrix[(true_label, pred)] += 1
        detail.append({
            "编号": num, "留言": text, "真实": true_label, "预测": pred,
            "对错": "√" if ok else "×", "好评分": g, "差评分": b,
            "分词": " ".join(tokens),
        })
    correct = sum(1 for d in detail if d["对错"] == "√")
    return detail, matrix, correct


def main():
    rows = load_corpus()
    train_rows, test_rows = split_data(rows)
    model = train(train_rows)

    detail, matrix, correct = evaluate(model, test_rows)
    total = len(test_rows)

    print("=" * 68)
    print("一、逐条预测（测试集 %d 条，模型从没见过）" % total)
    print("=" * 68)
    print("%-6s %-30s %-6s %-6s %-6s %10s %10s" % ("编号", "留言", "真实", "预测", "对错", "好评分", "差评分"))
    print("-" * 82)
    for d in detail:
        txt = d["留言"]
        if len(txt) > 24:
            txt = txt[:24] + "…"
        print("%-6s %-30s %-6s %-6s %-6s %10.3f %10.3f" % (
            d["编号"], txt, d["真实"], d["预测"], d["对错"], d["好评分"], d["差评分"]))

    print()
    print("=" * 68)
    print("二、准确率")
    print("=" * 68)
    print("答对 %d 条 / 共 %d 条 = %.2f%%" % (correct, total, correct / total * 100))

    print()
    print("=" * 68)
    print("三、混淆矩阵：错的错在哪一边")
    print("=" * 68)
    print("%-10s %-12s %-12s" % ("", "预测好评", "预测差评"))
    print("-" * 36)
    for a in LABELS:
        print("%-10s %-12d %-12d" % ("真实" + a, matrix[(a, "好评")], matrix[(a, "差评")]))
    print()
    fn = matrix[("好评", "差评")]
    fp = matrix[("差评", "好评")]
    print("把好评误判成差评：%d 条（客人被冤枉）" % fn)
    print("把差评误判成好评：%d 条（问题被漏掉）" % fp)
    print("这两个数字在真实业务里比「准确率」更重要——它们决定你要多花多少钱去兜底。")

    # ---------- 一条一条摊开：为什么判成这样 ----------
    print()
    print("=" * 68)
    print("四、摊开看：拿错的那条，分数是怎么算出来的")
    print("=" * 68)
    wrong = [d for d in detail if d["对错"] == "×"]
    if not wrong:
        print("本次没有判错的。下面拿一条判对的看过程。")
        demo = detail[0]
    else:
        demo = wrong[0]
    print("留言：%s" % demo["留言"])
    print("真实：%s    预测：%s" % (demo["真实"], demo["预测"]))
    print("分词：%s" % demo["分词"])
    print()
    tokens = demo["分词"].split()
    for lb in LABELS:
        parts = ["%.3f(先验)" % model["log_prior"][lb]]
        acc = model["log_prior"][lb]
        for t in tokens:
            p = model["log_cond"][lb].get(t)
            if p is None:
                parts.append("%s 未登录" % t)
                continue
            acc += p
            parts.append("%.3f(%s)" % (p, t))
        print("%s 总分 = %s" % (lb, " + ".join(parts)))
        print("        = %.3f" % acc)
    print()
    print("两边一比，大的赢。注意每一项都是负数——log 概率永远 ≤ 0，")
    print("所以「总分高」其实是「扣分少」。")

    # ---------- 写文件 ----------
    csv_path = os.path.join(HERE, "分类明细.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["编号", "留言", "真实标签", "预测标签", "对错", "好评总分", "差评总分", "分词"])
        for d in detail:
            w.writerow([d["编号"], d["留言"], d["真实"], d["预测"], d["对错"],
                        "%.3f" % d["好评分"], "%.3f" % d["差评分"], d["分词"]])

    md_path = os.path.join(HERE, "情感分类报告.md")
    lines = []
    lines.append("# 客服留言情感分类报告（朴素贝叶斯）\n")
    lines.append("- 语料总数：%d 条（好评 %d / 差评 %d）" % (
        len(rows), sum(1 for r in rows if r[2] == "好评"), sum(1 for r in rows if r[2] == "差评")))
    lines.append("- 训练集：%d 条｜测试集：%d 条" % (len(train_rows), len(test_rows)))
    lines.append("- 词典大小：%d" % model["vocab_size"])
    lines.append("- 准确率：%d / %d = %.2f%%\n" % (correct, total, correct / total * 100))
    lines.append("## 一、混淆矩阵\n")
    lines.append("| 真实 \\ 预测 | 好评 | 差评 |")
    lines.append("|---|---|---|")
    for a in LABELS:
        lines.append("| %s | %d | %d |" % (a, matrix[(a, "好评")], matrix[(a, "差评")]))
    lines.append("\n## 二、逐条结果\n")
    lines.append("| 编号 | 留言 | 真实 | 预测 | 对错 | 好评分 | 差评分 |")
    lines.append("|---|---|---|---|---|---|---|")
    for d in detail:
        lines.append("| %s | %s | %s | %s | %s | %.3f | %.3f |" % (
            d["编号"], d["留言"], d["真实"], d["预测"], d["对错"], d["好评分"], d["差评分"]))
    lines.append("\n## 三、两类最高频的 8 个词\n")
    for lb in LABELS:
        top = model["word_count"][lb].most_common(8)
        lines.append("- **%s**：%s" % (lb, "、".join("%s(%d)" % (w, c) for w, c in top)))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print()
    print("已写出：分类明细.csv（%d 行）" % total)
    print("已写出：情感分类报告.md")


if __name__ == "__main__":
    main()
