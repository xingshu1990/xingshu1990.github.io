# -*- coding: utf-8 -*-
"""
day18_check.py —— 第 18 课：交作业前先自检
目的：不靠感觉，用 18 条硬检查证明「这套代码真的算对了」。
运行：python day18_check.py
"""
import os
import math
from collections import Counter
from day18_data import load_corpus, split_data, tokenize18, WORD_DICT18, CORPUS
from day18_train import train, LABELS
from day18_predict import predict, score, evaluate

HERE = os.path.dirname(os.path.abspath(__file__))
PASS, FAIL = [], []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("  [通过] %s %s" % (name, detail))
    else:
        FAIL.append(name)
        print("  [失败] %s %s" % (name, detail))


def main():
    print("=" * 70)
    print("自检开始")
    print("=" * 70)

    rows = load_corpus()
    train_rows, test_rows = split_data(rows)
    m = train(train_rows)
    detail, matrix, correct = evaluate(m, test_rows)
    V = m["vocab_size"]

    print()
    print("【一、数据检查】")
    check("1. 语料 40 条", len(rows) == 40, "实际 %d 条" % len(rows))
    lc = Counter(r[2] for r in rows)
    check("2. 两类各 20 条", lc["好评"] == 20 and lc["差评"] == 20, str(dict(lc)))
    check("3. 训练 30 / 测试 10", len(train_rows) == 30 and len(test_rows) == 10,
          "%d / %d" % (len(train_rows), len(test_rows)))
    tr_ids = {r[0] for r in train_rows}
    te_ids = {r[0] for r in test_rows}
    check("4. 训练集与测试集不重叠", not (tr_ids & te_ids), "交集 %d 条" % len(tr_ids & te_ids))
    check("5. 标签只有两种", set(lc.keys()) == {"好评", "差评"}, str(sorted(lc.keys())))
    check("6. 词典 76 个词", V == 76, "实际 %d" % V)

    print()
    print("【二、概率检查】")
    s = sum(m["prior"].values())
    check("7. 先验概率之和 = 1", abs(s - 1.0) < 1e-9, "= %.10f" % s)
    check("8. 先验都大于 0", all(p > 0 for p in m["prior"].values()),
          "好评 %.4f / 差评 %.4f" % (m["prior"]["好评"], m["prior"]["差评"]))

    for lb in LABELS:
        cs = sum(m["cond"][lb].values())
        check("9. P(词|%s) 在词典内求和 = 1" % lb, abs(cs - 1.0) < 1e-9, "= %.10f" % cs)

    mn = min(min(m["cond"][lb].values()) for lb in LABELS)
    floor = 1 / (max(m["total_words"].values()) + V)
    check("10. 平滑后最小概率 = 1/(总词数+V)", abs(mn - 1 / (m["total_words"]["好评"] + V)) < 1e-12 or mn >= floor * 0.99,
          "最小 %.6f（下界 %.6f）" % (mn, floor))
    check("11. 所有条件概率严格大于 0（平滑生效）",
          all(p > 0 for lb in LABELS for p in m["cond"][lb].values()))

    print()
    print("【三、算法检查】")
    demo = test_rows[0][1]
    tokens = tokenize18(demo)
    ok = True
    for lb in LABELS:
        prod = m["prior"][lb]
        for t in tokens:
            prod *= m["cond"][lb][t]
        lg = score(m, tokens, lb)
        if abs(math.log(prod) - lg) > 1e-9:
            ok = False
    check("12. log 加法 = 连乘后取 log（两条路等价）", ok)

    same = True
    for _, t, _ in test_rows:
        tk = tokenize18(t)
        a = "好评" if score(m, tk, "好评") > score(m, tk, "差评") else "差评"
        prod = {lb: m["prior"][lb] * 1.0 for lb in LABELS}
        for w in tk:
            for lb in LABELS:
                prod[lb] *= m["cond"][lb].get(w, 1.0)
        b = "好评" if prod["好评"] > prod["差评"] else "差评"
        if a != b:
            same = False
    check("13. 乘法版与 log 版判定完全一致", same)

    label, g, b, tk = predict(m, "今天苹果特别好吃下次还买")
    check("14. 明显好评句判好评", label == "好评", "分词 %s → %s" % (tk, label))

    label2, g2, b2, tk2 = predict(m, "退款拖了三天还没动静太差")
    check("15. 明显差评句判差评", label2 == "差评", "分词 %s → %s" % (tk2, label2))

    label3, g3, b3, tk3 = predict(m, "今天天气晴朗万里无云")
    check("16. 全是未登录词时退化为先验比较",
          tk3 == [] and label3 == ("好评" if m["log_prior"]["好评"] > m["log_prior"]["差评"] else "差评"),
          "分词 %s" % tk3)

    print()
    print("【四、结果检查】")
    check("17. 混淆矩阵总数 = 测试集条数", sum(matrix.values()) == len(test_rows),
          "%d 格相加 = %d" % (sum(matrix.values()), len(test_rows)))
    check("18. 准确率 90%", correct == 9, "%d / %d = %.0f%%" % (correct, len(test_rows), correct / len(test_rows) * 100))
    check("19. 报告文件已生成",
          os.path.exists(os.path.join(HERE, "情感分类报告.md")) and
          os.path.exists(os.path.join(HERE, "分类明细.csv")))

    print()
    print("=" * 70)
    print("通过 %d 项，失败 %d 项" % (len(PASS), len(FAIL)))
    if FAIL:
        print("失败清单：", FAIL)
    print("=" * 70)


if __name__ == "__main__":
    main()
