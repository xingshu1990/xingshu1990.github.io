# -*- coding: utf-8 -*-
"""
day20_handcalc.py —— 第 20 课：手算一个 4 条留言的小例子，全程精确分数

为什么要手算？
40 条留言的聚类结果你没法验算。但 4 条可以。
把这 4 条的每一步都算到分数，你才知道程序里那个 0.3675 是怎么来的。

运行：python day20_handcalc.py
"""
from fractions import Fraction
import math

# ---------- 1. 迷你语料：4 条留言，4 个词的词典 ----------
VOCAB = ["退款", "团长", "包装", "苹果"]
DOCS = {
    "A": ["退款", "退款", "团长"],       # 退款说了两遍
    "B": ["退款", "包装"],
    "C": ["团长", "团长", "包装"],       # 团长说了两遍
    "D": ["苹果", "苹果", "苹果"],       # 跟别人一个字都不重合
}
NAMES = ["A", "B", "C", "D"]


def to_vec(tokens):
    """词表 → 计数向量，顺序按 VOCAB"""
    return [tokens.count(w) for w in VOCAB]


def show_vec(name, vec):
    print("  %s = (%s)   ← %s" % (name, ", ".join(str(x) for x in vec),
                                 "、".join("%s×%d" % (w, c) for w, c in zip(VOCAB, vec) if c)))


def main():
    print("=" * 70)
    print("一、把 4 条留言变成 4 个向量（用「出现几次」，不用 TF-IDF，方便手算）")
    print("=" * 70)
    print("词典（4 列，顺序固定）：%s" % " ｜ ".join(VOCAB))
    print()
    vecs = {}
    for name in NAMES:
        vecs[name] = to_vec(DOCS[name])
        show_vec(name, vecs[name])

    print()
    print("=" * 70)
    print("二、手算 A 与 B 的相似度（每一步都用分数，不用计算器）")
    print("=" * 70)
    va, vb = vecs["A"], vecs["B"]
    print("A = (2, 1, 0, 0)")
    print("B = (1, 0, 1, 0)")
    print()
    print("第 1 步 点积（对应位置相乘再相加）：")
    dot = sum(x * y for x, y in zip(va, vb))
    print("  2×1 + 1×0 + 0×1 + 0×0 = 2 + 0 + 0 + 0 = %d" % dot)
    print()
    print("第 2 步 A 的长度平方（各格平方和，先不开根号，保持整数）：")
    na2 = sum(x * x for x in va)
    print("  2² + 1² + 0² + 0² = 4 + 1 = %d" % na2)
    print("  A 的长度 = √%d ≈ %.6f" % (na2, math.sqrt(na2)))
    print()
    print("第 3 步 B 的长度平方：")
    nb2 = sum(x * x for x in vb)
    print("  1² + 0² + 1² + 0² = 1 + 0 + 1 = %d" % nb2)
    print("  B 的长度 = √%d ≈ %.6f" % (nb2, math.sqrt(nb2)))
    print()
    print("第 4 步 相似度 = 点积 ÷ (两长度相乘)：")
    print("  2 ÷ (√%d × √%d) = 2 ÷ √%d = 2 ÷ %.6f = %.6f"
          % (na2, nb2, na2 * nb2, math.sqrt(na2 * nb2), dot / math.sqrt(na2 * nb2)))
    print("  写成精确形式：2/√10 = √10/5 ≈ 0.632456")
    print()
    print("第 5 步 距离 = 1 - 相似度：")
    print("  1 - 0.632456 = %.6f" % (1 - dot / math.sqrt(na2 * nb2)))

    # ---------- 3. 6 对全算一遍 ----------
    print()
    print("=" * 70)
    print("三、6 对全算一遍（4 条 = 4×3÷2 = 6 对）")
    print("=" * 70)
    print("%-6s %-14s %-16s %-10s %s" % ("对", "点积", "分母 √(a²b²)", "相似度", "距离"))
    print("-" * 70)
    D = {}
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = NAMES[i], NAMES[j]
            va, vb = vecs[a], vecs[b]
            d1 = sum(x * y for x, y in zip(va, vb))
            a2 = sum(x * x for x in va)
            b2 = sum(x * x for x in vb)
            den = math.sqrt(a2 * b2)
            sim = d1 / den if den else 0.0
            D[(a, b)] = 1 - sim
            D[(b, a)] = 1 - sim
            print("%-6s %-14d %-16.6f %-10.6f %.6f" % (a + "-" + b, d1, den, sim, 1 - sim))

    print()
    print("读这张表：")
    print("  A-B 距离最小（0.367544），因为都提「退款」；")
    print("  D 与所有人距离都是 1.000000，因为它一个共同词都没有。")

    # ---------- 4. 手算第 1 轮合并 ----------
    print()
    print("=" * 70)
    print("四、第 1 轮：最近的是 A-B，合并成 AB")
    print("=" * 70)
    print("为什么是 A-B 而不是别的？因为 0.367544 是 6 个数里最小的。")
    print("合并后，AB 这一堆里有 2 个成员：{A, B}")

    # ---------- 5. 手算第 2 轮：平均连接 ----------
    print()
    print("=" * 70)
    print("五、第 2 轮：AB 这一堆到 C、到 D 的距离（平均连接，重点看这一步）")
    print("=" * 70)
    print("平均连接 = AB 里每个成员分别和对方算距离，再取平均。")
    print()
    print("① AB 到 C：")
    print("   A 到 C = %.6f" % D[("A", "C")])
    print("   B 到 C = %.6f" % D[("B", "C")])
    ab_c = (D[("A", "C")] + D[("B", "C")]) / 2
    print("   平均 = (%.6f + %.6f) ÷ 2 = %.6f" % (D[("A", "C")], D[("B", "C")], ab_c))
    print("   精确算法：A-C 是 1 - 2/5 = 3/5；B-C 是 1 - 1/√10")
    print("   平均 = (3/5 + 1 - 1/√10) ÷ 2 = (8/5 - 1/√10) ÷ 2 ≈ 0.641886")
    print()
    print("② AB 到 D：")
    print("   A 到 D = %.6f" % D[("A", "D")])
    print("   B 到 D = %.6f" % D[("B", "D")])
    ab_d = (D[("A", "D")] + D[("B", "D")]) / 2
    print("   平均 = (1 + 1) ÷ 2 = %.6f" % ab_d)
    print()
    print("③ C 到 D = %.6f" % D[("C", "D")])
    print()
    print("现在 3 个候选距离：AB-C %.6f、AB-D %.6f、C-D %.6f" % (ab_c, ab_d, D[("C", "D")]))
    print("最小的是 AB-C %.6f → 第 2 轮把 AB 和 C 合并成 ABC。" % ab_c)
    print()
    print("关键观察：A-B 合并后，AB 到 C 的距离（0.641886）")
    print("既不是 A-C（0.600000）也不是 B-C（0.683772），而是两者的中间值。")
    print("这就是「平均连接」的作用：合并之后，这堆的「位置」被拉到了成员的平均处。")

    # ---------- 6. 第 3 轮 ----------
    print()
    print("=" * 70)
    print("六、第 3 轮：ABC 到 D")
    print("=" * 70)
    abc_d = (D[("A", "D")] + D[("B", "D")] + D[("C", "D")]) / 3
    print("ABC 有 3 个成员，D 有 1 个 → 3 对：")
    print("  (1 + 1 + 1) ÷ 3 = %.6f" % abc_d)
    print("只剩两堆，必然合并。树的总高度 = %.6f。" % abc_d)
    print()
    print("=" * 70)
    print("七、用 Fraction 复核一遍「能写成精确分数的那些数」")
    print("=" * 70)
    print("余弦里有开根号，不可能全是分数；但「长度平方」和「点积」可以。")
    print("Fraction 的好处：1/3 就是 1/3，不会变成 0.3333333333333333。")
    print()
    f = Fraction(1, 10) + Fraction(2, 10)
    print("  1/10 + 2/10 = %s（浮点算法会给你 %.17f）" % (f, 0.1 + 0.2))
    print("  三个距离相加再除 3：(1+1+1)/3 = %s" % Fraction(3, 3))
    print()
    print("这就是为什么第 19 课的手算脚本也用 Fraction：")
    print("浮点数在「该相等的地方」不相等，会让你的自检莫名其妙地失败。")
    print()
    print("手算到这里，你已经掌握了聚类的全部机制：")
    print("  算距离 → 找最小 → 合并 → 重算新堆到别人的距离 → 重复")


if __name__ == "__main__":
    main()
