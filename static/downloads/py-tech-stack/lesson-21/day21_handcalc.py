# -*- coding: utf-8 -*-
"""
day21_handcalc.py —— 第 21 课：手算一节 4 句话的小课

为什么手算？
共现向量这套东西，代码跑出来的数字看着像魔法。
只有亲手把 4 句话的矩阵填一遍，你才会相信「番茄」和「西红柿」像，
不是算法聪明，是**它们旁边站着的词一样**。

小语料（4 句话，7 个词）：
  S1  番茄   新鲜  便宜
  S2  西红柿 新鲜  便宜
  S3  番茄   到货  慢
  S4  西红柿 到货  快

用 Fraction 存分数，避免 0.3333333 这种脏数字干扰验算。

运行：python day21_handcalc.py
"""
from fractions import Fraction

SENTS = [
    ["番茄", "新鲜", "便宜"],
    ["西红柿", "新鲜", "便宜"],
    ["番茄", "到货", "慢"],
    ["西红柿", "到货", "快"],
]
WINDOW = 3


def build():
    """手写版共现矩阵：只用 dict 装，不依赖 day21_data，方便你逐行核对"""
    vocab = sorted({w for s in SENTS for w in s})
    pos = {w: i for i, w in enumerate(vocab)}
    mat = {w: [0] * len(vocab) for w in vocab}

    for s in SENTS:
        for i, a in enumerate(s):
            for j in range(i + 1, min(i + 1 + WINDOW, len(s))):
                b = s[j]
                mat[a][pos[b]] += 1
                mat[b][pos[a]] += 1
    return vocab, mat


def show(vocab, vec, title):
    print("%s" % title)
    pairs = [(w, v) for w, v in zip(vocab, vec) if v]
    print("    " + "  ".join("%s=%s" % (w, v) for w, v in pairs))


def cosine_exact(a, b):
    """用分数算余弦，返回 (点积, |a|², |b|², 余弦²) —— 开根号留到最后一步"""
    dot = sum(Fraction(x) * Fraction(y) for x, y in zip(a, b))
    na2 = sum(Fraction(x) ** 2 for x in a)
    nb2 = sum(Fraction(y) ** 2 for y in b)
    return dot, na2, nb2


def main():
    vocab, mat = build()
    print("=" * 62)
    print("一、词典（7 个词，按拼音/编码排序，顺序固定）")
    print("=" * 62)
    print("   " + "  ".join("%d:%s" % (i, w) for i, w in enumerate(vocab)))

    print()
    print("=" * 62)
    print("二、把 4 句话拆成 12 对「一起出现」")
    print("=" * 62)
    total = 0
    for k, s in enumerate(SENTS, start=1):
        pairs = []
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                pairs.append("%s-%s" % (s[i], s[j]))
                total += 1
        print("  S%d  %s   →  %s" % (k, " ".join(s), "、".join(pairs)))
    print("  合计 %d 对（每对记两次：你看见我 = 我看见你）" % total)

    print()
    print("=" * 62)
    print("三、填好的共现矩阵（行 = 谁，列 = 和谁）")
    print("=" * 62)
    head = "        " + "".join("%-8s" % w for w in vocab)
    print(head)
    for w in vocab:
        print("  %-6s" % w + "".join("%-8s" % v for v in mat[w]))

    print()
    print("=" * 62)
    print("四、读出两个词的向量")
    print("=" * 62)
    va, vb = mat["番茄"], mat["西红柿"]
    show(vocab, va, "番茄  =")
    show(vocab, vb, "西红柿=")
    print()
    print("肉眼先看一眼：两边都是「便宜 1、到货 1、新鲜 1」，")
    print("只有一格不同 —— 番茄那边是「慢」，西红柿那边是「快」。")
    print("7 格里有 3 格一模一样、1 格完全不同、3 格都是 0。")

    print()
    print("=" * 62)
    print("五、算余弦（分数版，不产生小数误差）")
    print("=" * 62)
    dot, na2, nb2 = cosine_exact(va, vb)
    print("  第 1 步 点积：对应格相乘再相加")
    terms = ["%d×%d" % (x, y) for x, y in zip(va, vb)]
    print("      %s = %s" % (" + ".join(terms), dot))
    print("  第 2 步 长度平方：每格平方再相加")
    print("      番茄   : %s = %s" % (" + ".join("%d²" % x for x in va if x), na2))
    print("      西红柿 : %s = %s" % (" + ".join("%d²" % y for y in vb if y), nb2))
    print("  第 3 步 开根号：√%s = %s，√%s = %s" % (na2, float(na2) ** 0.5, nb2, float(nb2) ** 0.5))
    cos = dot / (float(na2) ** 0.5 * float(nb2) ** 0.5)
    print("  第 4 步 余弦 = %s ÷ (%s × %s) = %s ÷ %s = %.6f"
          % (dot, float(na2) ** 0.5, float(nb2) ** 0.5, dot, float(na2) ** 0.5 * float(nb2) ** 0.5, cos))
    print()
    print("  → 0.75。这个数字的意思是：**方向有 75% 重合**。")
    print("  → 换成「距离」= 1 − 0.75 = 0.25，非常近。")

    print()
    print("=" * 62)
    print("六、对照组：番茄 和 慢 有多像？")
    print("=" * 62)
    vc = mat["慢"]
    show(vocab, vc, "慢    =")
    dot2, na2b, nc2 = cosine_exact(va, vc)
    print("  点积 %s，|番茄|² = %s，|慢|² = %s" % (dot2, na2b, nc2))
    cos2 = float(dot2) / (float(na2b) ** 0.5 * float(nc2) ** 0.5)
    print("  余弦 = %s ÷ (%s × %s) = %.6f"
          % (dot2, float(na2b) ** 0.5, float(nc2) ** 0.5, cos2))
    print("  → 0.3536，不到 0.75 的一半。")
    print("  → 说明「像」不是看有没有关系，是看**关系重叠多少**。")
    print("     番茄 和 慢 确实有关系（都出现在 S3），但只有「到货」这一个共同邻居。")

    print()
    print("=" * 62)
    print("七、句向量 = 词向量平均，手算一次")
    print("=" * 62)
    s2 = SENTS[1]
    print("  目标句 S2：%s" % " ".join(s2))
    acc = [Fraction(0)] * len(vocab)
    for w in s2:
        print("    + %s  %s" % (w, mat[w]))
        for i, x in enumerate(mat[w]):
            acc[i] += x
    avg = [x / len(s2) for x in acc]
    print("  相加得 %s" % acc)
    print("  除以 3 得 %s" % [str(x) for x in avg])
    print()
    print("  问句「番茄」的向量就是 %s" % va)
    dot3 = sum(Fraction(x) * y for x, y in zip(avg, va))
    n3 = sum(x ** 2 for x in avg)
    print("  点积 = %s" % dot3)
    print("  |句|² = %s   →  |句| = %s" % (n3, float(n3) ** 0.5))
    cos3 = float(dot3) / (float(na2) ** 0.5 * float(n3) ** 0.5)
    print("  余弦 = %s ÷ (%s × %s) = %.6f"
          % (dot3, float(na2) ** 0.5, float(n3) ** 0.5, cos3))
    print()
    print("  → 0.6614，比「西红柿 vs 番茄」的 0.7500 低了 0.09。为什么？")
    print("  → 因为平均的时候，把「新鲜」「便宜」两个词的邻居也拌了进来，")
    print("     句子的方向被拉偏了一点。这是「平均」的代价：")
    print("     **好处是省事，坏处是长句会被无关词稀释。**")
    print("  → 这也解释了后面为什么短问句检索准、长问句检索糊。")


if __name__ == "__main__":
    main()
