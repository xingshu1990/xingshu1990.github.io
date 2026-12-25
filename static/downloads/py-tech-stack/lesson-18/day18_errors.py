# -*- coding: utf-8 -*-
"""
day18_errors.py —— 第 18 课：六个「一定会踩」的坑，每个都现场跑给你看
运行：python day18_errors.py
说明：全部用 try/except 包住，所以程序不会中途崩；你要看的是每个坑的报错原文。
"""
import math
import csv
import os
from day18_data import load_corpus, split_data, tokenize18, CORPUS
from day18_train import train, LABELS


def line(title):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def main():
    rows = load_corpus()
    train_rows, test_rows = split_data(rows)

    # ---------------- 坑 1：不平滑 → log(0) ----------------
    line("坑 1：不做拉普拉斯平滑，直接取 log → math domain error")
    try:
        p = 0 / (55 + 76)          # 某词在差评里出现 0 次，不平滑就是 0
        print("概率 =", p)
        print(math.log(p))
    except ValueError as e:
        print("报错：ValueError:", e)
    print()
    print("为什么：log(0) 在数学上没有定义（它要往负无穷跑），Python 直接拒绝。")
    print("后果：只要一条留言里有一个『这一类没见过的词』，这一类得分立刻变 -inf，")
    print("      等于这个词一票否决。所以 +1 不是可选项，是保命符。")

    # ---------------- 坑 2：不取 log → 下溢成 0 ----------------
    line("坑 2：老老实实相乘，长留言直接下溢成 0.0")
    tokens = tokenize18("缺货 退款 太慢 烂了 压坏 破了 少了 补发 太远 失望 生气 投诉 差评 太差 不值 太贵 发霉 有味 变质 拖延 黄了 白跑 没人 不理 催 凉了 坏果 没动静 不方便 二十分钟 太慢 退款 缺货 烂了 压坏 破了 少了 补发 太远 失望")
    print("这条留言切出 %d 个词" % len(tokens))
    prod_good, prod_bad = 1.0, 1.0
    for t in tokens:
        prod_good *= 0.006849
        prod_bad *= 0.022901
    print("好评连乘 = %r" % prod_good)
    print("差评连乘 = %r" % prod_bad)
    print("（还能比大小，但已经小到 1e-85 这个量级了）")
    print()
    print("现在把同一条留言复制到 200 个词（一条长投诉、或者一段商品详情）：")
    prod_good, prod_bad = 1.0, 1.0
    for i in range(200):
        prod_good *= 0.006849
        prod_bad *= 0.022901
    print("好评连乘 = %r" % prod_good)
    print("差评连乘 = %r" % prod_bad)
    print()
    print("为什么：两个都变成 0.0 了，0 > 0 是 False、0 < 0 也是 False，")
    print("      模型会永远判成同一个类，而且不报任何错——这是最危险的一种错。")
    print("      取 log 之后：好评 -%d 左右、差评 -%d 左右，照样能比大小。" % (
        len(tokens) * 5, len(tokens) * 3.8))

    # ---------------- 坑 3：标签写错 → KeyError ----------------
    line("坑 3：CSV 里标签写成『正面』，模型只认『好评』")
    m = train(train_rows)
    try:
        print(m["log_prior"]["正面"])
    except KeyError as e:
        print("报错：KeyError:", e)
    print()
    print("为什么：模型里的标签来自训练数据，训练数据里只有『好评/差评』。")
    print("      Python 不会帮你猜『正面』约等于『好评』，查不到就报 KeyError。")
    print("解法：读 CSV 后先做一次标签体检——")
    from collections import Counter
    print("      Counter(标签) =", dict(Counter(r[2] for r in rows)))
    print("      只允许出现白名单里的值，多一个字都要报错停下。")

    # ---------------- 坑 4：编码不对 → 不报错，但全错 ----------------
    line("坑 4：用 utf-8 读带 BOM 的 CSV → 字段名变样，KeyError")
    with open(CORPUS, encoding="utf-8", newline="") as f:
        first = next(csv.DictReader(f))
    print("用 utf-8 读第一行的字段名：", list(first.keys()))
    with open(CORPUS, encoding="utf-8-sig", newline="") as f:
        first2 = next(csv.DictReader(f))
    print("用 utf-8-sig 读第一行：", list(first2.keys()))
    print()
    try:
        print(first["编号"])
    except KeyError as e:
        print("报错：KeyError:", e)
    print()
    print("为什么：BOM 是三个隐形字节（EF BB BF），utf-8 会把它当成一个字符 \\ufeff")
    print("      粘在第一个字段名前面。于是字段名从『编号』变成『\\ufeff编号』，")
    print("      r[\"编号\"] 查不到 → KeyError。更阴的情况是字段名没变、值变了，")
    print("      程序照跑不误，但『\\ufeff差评』≠『差评』，混淆矩阵全错还一条都不报。")
    print("铁律：**凡是给 Excel 看的 CSV，写用 utf-8-sig，读也用 utf-8-sig**。")

    # ---------------- 坑 5：数据泄漏 → 准确率假高 ----------------
    line("坑 5：拿训练集当测试集 → 准确率虚高（数据泄漏）")
    m2 = train(train_rows)
    from day18_predict import predict
    hit = sum(1 for _, t, lb in train_rows if predict(m2, t)[0] == lb)
    print("在【训练集】上测：%d / %d = %.1f%%" % (hit, len(train_rows), hit / len(train_rows) * 100))
    hit2 = sum(1 for _, t, lb in test_rows if predict(m2, t)[0] == lb)
    print("在【测试集】上测：%d / %d = %.1f%%" % (hit2, len(test_rows), hit2 / len(test_rows) * 100))
    print()
    print("为什么：模型是照着训练集调的，当然背得出来。这叫『考试前看过答案』。")
    print("      真实水平只能看测试集。两个数差得越多，说明模型越是死记硬背（过拟合）。")

    # ---------------- 坑 6：空留言 → 只剩先验 ----------------
    line("坑 6：留言是空的 / 全是停用词 → 模型只能按先验押")
    for s in ["", "的了我是", "？？？"]:
        label, g, b, tk = predict(m, s)
        print("输入 %-8r 分词 %-8s → 判 %s（好评 %.4f / 差评 %.4f）" % (s, tk, label, g, b))
    print()
    print("为什么：一个词都没切出来，总分就等于先验本身。")
    print("      训练集好评 16 条 > 差评 14 条，所以永远判好评。")
    print("      生产环境必须挡一道：分词结果为空就转人工，不要硬判。")


if __name__ == "__main__":
    main()
