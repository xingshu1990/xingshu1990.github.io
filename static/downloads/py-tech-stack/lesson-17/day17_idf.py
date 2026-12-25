# -*- coding: utf-8 -*-
"""
day17_idf.py —— 第 17 课：IDF（逆文档频率）
作用：算出每个词"有多稀有"：越稀有权重越高，到处都有的词权重低。
运行：python day17_idf.py
"""
import math
from day17_data import load_docs, doc_freq, compute_idf


def part1_log():
    print("=" * 64)
    print("一、先弄懂 log（对数）——它只问一句话：底数乘自己几次等于这个数？")
    print("=" * 64)
    print()
    print("log10 系列（底数 10，最直观）：")
    for x in (1, 10, 100, 1000):
        print("  log10(%-4d) = %-4.0f 因为 10 的 %.0f 次方 = %d" % (x, math.log10(x), math.log10(x), x))
    print("  log10(2)    = %.4f  ← 2 在 1 和 10 之间，答案就落在 0 和 1 之间" % math.log10(2))
    print()
    print("ln 系列（底数 e≈2.718，Python 的 math.log 默认算这个）：")
    for x in (2, 3, 4, 6, 12):
        print("  ln(%-3d) = %.4f" % (x, math.log(x)))
    print()
    print("记三条就够用：")
    print("  1) log(1) = 0          → 比值是 1，说明这个词一点都不稀有，权重给 0")
    print("  2) 数字越大 log 越大    → 但涨得很慢，不会爆炸")
    print("  3) 比值从 2 翻到 4，ln 只从 0.6931 涨到 1.3863")
    print("     这正是 IDF 想要的：稀有度翻倍，权重只是「慢慢」上去，不会一家独大。")


def part2_hand(df, n_docs, idf):
    print()
    print("=" * 64)
    print("二、手算两个词：'退款' 和 '团长'")
    print("=" * 64)
    for w in ("退款", "团长"):
        d = df[w]
        print("【%s】" % w)
        print("  第 1 步  总条数 N = %d" % n_docs)
        print("  第 2 步  出现在 %d 条留言里 → df = %d" % (d, d))
        print("  第 3 步  N / df = %d / %d = %.4f" % (n_docs, d, n_docs / d))
        print("  第 4 步  ln(%.4f) = %.4f" % (n_docs / d, math.log(n_docs / d)))
        print("  第 5 步  加 1 → IDF = %.4f" % idf[w])
        print()
    print("注意一个反直觉的结果：'团长' 的 df 更小，所以 IDF 更大。")
    print("IDF 只关心「有多少条文档提到它」，不关心「一条里提了几次」——")
    print("「一条里提几次」是 TF 的活，下一课马上讲。")


def part3_table(df, n_docs, idf):
    print()
    print("=" * 64)
    print("三、全部 %d 个词的 IDF 表（按 idf 从大到小）" % len(df))
    print("=" * 64)
    print("%-10s %4s %10s %10s" % ("词", "df", "N/df", "idf"))
    print("-" * 40)
    for w in sorted(idf, key=lambda k: (-idf[k], k)):
        print("%-10s %4d %10.4f %10.4f" % (w, df[w], n_docs / df[w], idf[w]))
    print()
    high = [w for w in idf if idf[w] > 3.0]
    mid = [w for w in idf if 2.0 < idf[w] <= 3.0]
    low = [w for w in idf if idf[w] <= 2.0]
    print("三档直觉：")
    print("  很稀有 idf>3.0  （只在 1 条里出现）：%d 个 → %s ..." % (len(high), "、".join(sorted(high)[:8])))
    print("  中等   2.0~3.0  （2~3 条出现）    ：%d 个 → %s" % (len(mid), "、".join(sorted(mid))))
    print("  很常见 idf<=2.0 （4 条以上出现）  ：%d 个 → %s" % (len(low), "、".join(sorted(low))))


def main():
    part1_log()
    pairs = load_docs()
    docs = [tokens for _, tokens in pairs]
    df = doc_freq(docs)
    idf = compute_idf(df, len(docs))
    part2_hand(df, len(docs), idf)
    part3_table(df, len(docs), idf)


if __name__ == "__main__":
    main()
