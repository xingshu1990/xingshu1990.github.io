# -*- coding: utf-8 -*-
"""
day24_handcalc.py —— 第四层：一步一步手算，把注意力算到底

前四节把零件都拆过了：打分 → softmax → 加权求和。
这一节用一支笔把它们串起来，跑一个 3 个词、2 维的小例子，
每一步都打印中间结果，你可以在纸上跟着抄。

小例子刻意做成「025 的骨架」：
    包装 [0.2, 0.9]   结实 [0.8, 0.4]   压坏 [-0.9, 0.1]
    问题向量 q = [1.0, 0.0]（只关心第 1 维，也就是「像不像好评」）

最后再用真实的 16 维向量验一遍：手算的第 1 维，必须等于程序算出来的第 1 维。

运行：python day24_handcalc.py
"""
import math

import day24_data as A

WORDS = ["包装", "结实", "压坏"]
VECS = {
    "包装": [0.2, 0.9],
    "结实": [0.8, 0.4],
    "压坏": [-0.9, 0.1],
}
Q = [1.0, 0.0]


def line(ch="=", n=76):
    print(ch * n)


line()
print("一、打分：每个词和 q 做点积")
line()
print()
print("  q = %s   （第 1 维代表「好评方向」，第 2 维先不管）" % Q)
print()
print("  %-6s %-14s %-24s %8s" % ("词", "向量", "点积 = 第1维×1 + 第2维×0", "分数"))
print("  " + "-" * 62)
scores = []
for w in WORDS:
    v = VECS[w]
    s = v[0] * Q[0] + v[1] * Q[1]
    scores.append(s)
    print("  %-6s %-14s %-24s %8.4f" % (w, str(v), "%.1f×1 + %.1f×0 = %.1f" % (v[0], v[1], s), s))
print()
print("  分数：结实 +0.8（最像好评）、包装 +0.2、压坏 -0.9（最像差评）。")
print("  人眼一看就知道「结实」该占大头 —— 但平均池化会给它们各 1/3。")
print()

line()
print("二、softmax：分数 → 权重")
line()
print()
print("  %-6s %10s %16s %10s" % ("词", "分数", "e 的分数次方", "权重"))
print("  " + "-" * 46)
exps = [math.exp(s) for s in scores]
tot = sum(exps)
weights = []
for w, s, e in zip(WORDS, scores, exps):
    weights.append(e / tot)
    print("  %-6s %10.4f %16.6f %10.4f" % (w, s, e, e / tot))
print("  " + "-" * 46)
print("  %-6s %10s %16.6f %10.4f" % ("合计", "—", tot, sum(weights)))
print()
print("  手算核对（用计算器按一遍）：")
print("    e^0.2  = %.6f" % math.exp(0.2))
print("    e^0.8  = %.6f" % math.exp(0.8))
print("    e^-0.9 = %.6f" % math.exp(-0.9))
print("    合计   = %.6f" % tot)
print("    结实权重 = %.6f / %.6f = %.4f" % (math.exp(0.8), tot, math.exp(0.8) / tot))
print()
print("  对比一下平均池化：每个词 0.3333。")
print("  注意力把「结实」从 0.3333 抬到 %.4f，「压坏」压到 %.4f。"
      % (weights[1], weights[2]))
print()

line()
print("三、加权求和：句向量 = 权重1×向量1 + 权重2×向量2 + 权重3×向量3")
line()
print()
print("  %-6s %10s %-16s %-20s" % ("词", "权重", "向量", "权重 × 向量"))
print("  " + "-" * 56)
parts = []
for w, x in zip(WORDS, weights):
    v = VECS[w]
    p = [x * v[0], x * v[1]]
    parts.append(p)
    print("  %-6s %10.4f %-16s %-20s" % (w, x, str(v), "[%.4f, %.4f]" % (p[0], p[1])))
print("  " + "-" * 56)
sv = [sum(p[i] for p in parts) for i in range(2)]
print("  加权句向量 = [%.4f + %.4f + %.4f, %.4f + %.4f + %.4f]"
      % (parts[0][0], parts[1][0], parts[2][0], parts[0][1], parts[1][1], parts[2][1]))
print("             = [%.4f, %.4f]" % (sv[0], sv[1]))
print()
mv = [sum(VECS[w][i] for w in WORDS) / 3 for i in range(2)]
print("  平均句向量 = [(%.1f + %.1f + %.1f)/3, (%.1f + %.1f + %.1f)/3] = [%.4f, %.4f]"
      % (VECS[WORDS[0]][0], VECS[WORDS[1]][0], VECS[WORDS[2]][0],
         VECS[WORDS[0]][1], VECS[WORDS[1]][1], VECS[WORDS[2]][1], mv[0], mv[1]))
print()

line()
print("四、谁更像「好评」？跟 q 算余弦")
line()
print()


def cos2(a, b):
    na = math.sqrt(a[0] ** 2 + a[1] ** 2)
    nb = math.sqrt(b[0] ** 2 + b[1] ** 2)
    return (a[0] * b[0] + a[1] * b[1]) / (na * nb)


c_attn = cos2(sv, Q)
c_mean = cos2(mv, Q)
print("  加权句向量 %s 与 q 的余弦 = %.4f / (%.4f × %.4f) = %.4f"
      % (str([round(x, 4) for x in sv]), sv[0], math.sqrt(sv[0] ** 2 + sv[1] ** 2), 1.0, c_attn))
print("  平均句向量 %s 与 q 的余弦 = %.4f / (%.4f × %.4f) = %.4f"
      % (str([round(x, 4) for x in mv]), mv[0], math.sqrt(mv[0] ** 2 + mv[1] ** 2), 1.0, c_mean))
print()
print("  加权 %.4f vs 平均 %.4f —— 差 %.2f 倍。"
      % (c_attn, c_mean, c_attn / c_mean if c_mean else 0))
print("  原因就在第 1 维：平均被「压坏」的 -0.9 拖到 0.0333，")
print("  加权把「压坏」压到 %.4f 的权重，第 1 维只剩 -0.0950 的拖累。" % weights[2])
print()

line()
print("五、换成真实 16 维向量，验一遍第 1 维")
line()
print()
space, vocab, cnt = A.load_space()
tr, te = A.split(A.rows())
q = A.q_attitude(tr, space)
toks = A.tokens_of("包装结实，苹果一个没压坏，放心", space)
vecs = A.vecs_of(toks, space)
ws = A.softmax([A.score(v, q) for v in vecs])
print("  025 三个词、权重、第 1 维：")
print("  %-6s %10s %12s %14s" % ("词", "权重", "向量第1维", "权重×第1维"))
print("  " + "-" * 46)
acc = 0.0
for w, x, v in zip(toks, ws, vecs):
    acc += x * v[0]
    print("  %-6s %10.4f %12.4f %14.4f" % (w, x, v[0], x * v[0]))
print("  " + "-" * 46)
print("  手算第 1 维 = %.6f" % acc)
prog = A.pool(toks, space, q, 1.0, "attn")[0]
print("  程序第 1 维 = %.6f" % prog)
print("  差 %.2e  → 完全一致（同一个公式，只是我把它拆成了三行）" % abs(acc - prog))
print()
print("  最后把 16 维全部算出来，跟平均版比一下余弦：")
attn = A.pool(toks, space, q, 1.0, "attn")
mean = A.pool(toks, space, None, 1.0, "mean")
print("    加权 vs 好评中心 余弦 %.4f ｜ 平均 vs 好评中心 余弦 %.4f"
      % (A.cos(attn, A.mean_vec([A.pool(A.tokens_of(r[1], space), space, None, 1.0, "mean")
                                 for r in tr if r[2] == "好评"])),
         A.cos(mean, A.mean_vec([A.pool(A.tokens_of(r[1], space), space, None, 1.0, "mean")
                                 for r in tr if r[2] == "好评"]))))
print()
print("  加权把余弦抬高了一点点，但还不够翻盘 —— 因为「压坏」本身就是差评词，")
print("  注意力只能决定「看谁多一点」，决定不了「这个词是好是坏」。")
print("  那个「坏」是上游分词挖的坑（「没」被删了），注意力治不了。")
