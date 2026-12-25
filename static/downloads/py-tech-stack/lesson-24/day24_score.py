# -*- coding: utf-8 -*-
"""
day24_score.py —— 第二层：给每个词打分（q · k 这一步）

要加权，先得有个「谁重要」的数。
最省事的打法是点积：把词的向量和「问题向量」q 逐位相乘再相加。

本脚本做四件事：
  ① 用 2 维小例子手算一遍点积，看清它在几何上是什么
  ② 换成真向量，给 025 的三个词打分
  ③ 统计全部 81 条留言的分数分布，看差距有多大
  ④ 对比「余弦」和「点积」：为什么这里不能用余弦

运行：python day24_score.py
"""
import math

import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)


def line(ch="=", n=76):
    print(ch * n)


line()
print("一、2 维小例子：点积到底在算什么")
line()
print()
v = [3.0, 1.0]
k = [1.0, 2.0]
print("  词向量 v = %s    问题向量 q = %s" % (v, k))
print("  点积 = 3×1 + 1×2 = %.1f" % A.dot(v, k))
print()
print("  几何意义：把 v 投影到 q 这根箭头上，投影长度 × q 的长度。")
print("    v 的长度 |v| = √(3²+1²) = %.4f" % A.norm(v))
print("    q 的长度 |q| = √(1²+2²) = %.4f" % A.norm(k))
print("    夹角余弦 cos = %.4f  →  夹角 %.2f 度"
      % (A.cos(v, k), math.degrees(math.acos(max(-1.0, min(1.0, A.cos(v, k)))))))
print("    验证：|v|×|q|×cos = %.4f × %.4f × %.4f = %.4f"
      % (A.norm(v), A.norm(k), A.cos(v, k), A.norm(v) * A.norm(k) * A.cos(v, k)))
print()
print("  三种情况的分数（同一个 q，换不同的 v）：")
print("  %-16s %8s %8s %8s" % ("词向量", "点积", "余弦", "说明"))
print("  " + "-" * 56)
for vv, note in [([1.0, 2.0], "和 q 完全同向"), ([2.0, 4.0], "同向但更长"),
                 ([1.0, 0.0], "垂直（无关）"), ([-1.0, -2.0], "完全反向")]:
    print("  %-16s %8.4f %8.4f %8s" % (str(vv), A.dot(vv, k), A.cos(vv, k), note))
print()
print("  注意第 1、2 行：点积 5.0 → 10.0 翻倍，余弦都是 1.0000。")
print("  余弦把「长度」扔掉了，点积保留。情感分类恰恰需要长度：")
print("  「太差」比「还行」语气重，我们希望它分数更高，而不是「一样像差评」。")
print()

line()
print("二、换成真向量：给 025 的三个词打分")
line()
print()
t025 = "包装结实，苹果一个没压坏，放心"
toks = A.tokens_of(t025, space)
print("  q 的范数 |q| = %.4f（它是「好评平均 − 差评平均」，所以不会太长）" % A.norm(q))
print()
print("  %-6s %12s %12s %10s" % ("词", "点积(不缩放)", "点积/√16", "词向量长度"))
print("  " + "-" * 46)
for w in toks:
    v = space[w]
    print("  %-6s %12.4f %12.4f %10.4f"
          % (w, A.dot(v, q), A.dot(v, q) / A.SQRT_DIM, A.norm(v)))
print()
print("  三个词的分数：%.4f / %.4f / %.4f（不缩放）"
      % tuple(A.dot(space[w], q) for w in toks))
print("  最大和最小只差 %.4f。这就是麻烦：分数太挤，softmax 分不出高下。"
      % (max(A.dot(space[w], q) for w in toks) - min(A.dot(space[w], q) for w in toks)))
print()

line()
print("三、分数够不够「分得开」？分两个尺度看")
line()
print()
allv = []
for _num, text, _lab in rs:
    for w in A.tokens_of(text, space):
        allv.append(A.dot(space[w], q))
allv.sort()
mean = sum(allv) / len(allv)
std = math.sqrt(sum((x - mean) ** 2 for x in allv) / len(allv))
print("  【全局尺度】%d 个词（40 条留言里能认出来的词，含重复）" % len(allv))
print("  最小 %.4f ｜ 最大 %.4f ｜ 平均 %.4f ｜ 标准差 %.4f ｜ 中位 %.4f"
      % (allv[0], allv[-1], mean, std, allv[len(allv) // 2]))
print("  全局标准差 0.8867 不算小 —— 词与词之间确实分得开。")
print()
print("  但注意力不比较「全局」，只比较**同一句话内部**的几个词。")
print("  所以真正要看的尺子是「句内极差」= 一句话里最高分减最低分：")
print()
spread, mx, mn = [], [], []
for _num, text, _lab in rs:
    toks = A.tokens_of(text, space)
    if len(toks) < 2:
        continue
    ss = [A.dot(space[w], q) for w in toks]
    spread.append(max(ss) - min(ss))
    ws = A.softmax(ss)
    mx.append(max(ws))
    mn.append(min(ws))
spread.sort()
print("  【句内尺度】%d 条（至少 2 个词）" % len(spread))
print("  句内极差：平均 %.4f ｜ 中位 %.4f ｜ 最小 %.4f ｜ 最大 %.4f"
      % (sum(spread) / len(spread), spread[len(spread) // 2], spread[0], spread[-1]))
print("  softmax 之后：最大权重平均 %.4f，最小权重平均 %.4f"
      % (sum(mx) / len(mx), sum(mn) / len(mn)))
print("  如果三个词平均池化，每个都是 0.3333 —— 注意力把最大权重抬到 %.4f，约 %.2f 倍。"
      % (sum(mx) / len(mx), (sum(mx) / len(mx)) / (1.0 / 3)))
print("  但仍有 %d / %d 条句子的最大权重不到 0.5，注意力「不够尖」。"
      % (sum(1 for x in mx if x <= 0.5), len(mx)))
print()
print("  025 就是最糟的那种：三个词分数 -0.2370 / -0.6096 / -0.2114，极差只有 0.3982，")
print("  softmax 出来 0.3428 / 0.3123 / 0.3450 —— 和平均（0.3333）几乎没区别。")
print()
print("  分数差多少才够用？看两个词的情况：")
for gap in (0.1, 0.5, 1.0, 3.0, 6.0):
    ws = A.softmax([0.0, gap])
    print("      分数差 %.1f → 权重 %.4f / %.4f（比值 %.1f 倍）"
          % (gap, ws[0], ws[1], ws[1] / ws[0]))
print()
print("  结论：公式没错，是「分数不够散」。")
print("  两个补救办法，后面各占一节：")
print("    · 把分数整体放大 → 等价于调「温度」（day24_softmax.py）")
print("    · 让向量自己去放大差异 → 真实模型学 W_q / W_k（day24_multihead.py）")
