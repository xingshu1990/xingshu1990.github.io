# -*- coding: utf-8 -*-
"""
day24_compare.py —— 第六层：加权到底有没有用（分类准确率对比）

第 23 课留下的遗憾是「70% 输给朴素贝叶斯 90%」。
本脚本把平均、加权、取最大三种池化放在同一条流水线上比：

  ① 30 训练 / 10 测试（第 18、23 课的老切法，方便对照）
  ② 留一法 40 次（粒度从 10% 细到 2.5%）
  ③ 混淆矩阵：错在哪个方向
  ④ 025 那条到底能不能救

运行：python day24_compare.py
"""
import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)


def line(ch="=", n=76):
    print(ch * n)


MODES = [
    ("平均（第 23 课）", "mean", 1.0),
    ("加权 温度2.0", "attn", 2.0),
    ("加权 温度1.0", "attn", 1.0),
    ("加权 温度0.5", "attn", 0.5),
    ("加权 温度0.25", "attn", 0.25),
    ("加权 温度0.1", "attn", 0.1),
    ("加权 温度0.05", "attn", 0.05),
    ("取最大（对照）", "max", 1.0),
]

line()
print("一、30 训练 / 10 测试")
line()
print()
print("  %-18s %8s  %s" % ("做法", "准确率", "判错的编号"))
print("  " + "-" * 62)
for name, mode, temp in MODES:
    ok, bad = A.evaluate(tr, te, mode, temp)
    print("  %-18s %5d/10  %s" % (name, ok, "、".join(b[0] for b in bad) or "无"))
print()
print("  10 条测试集，一条就是 10 个百分点，噪声极大。")
print("  光看这张表会得出「加权没用」的结论 —— 所以还要看留一法。")
print()

line()
print("二、留一法：40 条里每次留 1 条当测试，轮 40 次")
line()
print()
print("  %-18s %8s %8s" % ("做法", "判对", "准确率"))
print("  " + "-" * 40)
for name, mode, temp in MODES:
    ok = A.loo(mode, temp)
    print("  %-18s %5d/40 %7.1f%%" % (name, ok, 100.0 * ok / 40))
print()
print("  这张表稳得多。读法：")
print("    · 平均 26/40 = 65.0%")
print("    · 加权（温度 1.0）27/40 —— 只多 1 条，基本算没动")
print("    · 加权（温度 0.1）明显上去，因为温度低等于「只挑一个最像的词」")
print("    · 取最大 29/40 —— 这个对照很有意思，下面单独说")
print()

line()
print("三、混淆矩阵：错在哪个方向")
line()
print()
for name, mode, temp in [("平均", "mean", 1.0), ("加权 温度0.1", "attn", 0.1), ("取最大", "max", 1.0)]:
    q = A.q_attitude(tr, space) if mode == "attn" else None
    cent = {}
    for label in ("好评", "差评"):
        vs = [A.pool(A.tokens_of(r[1], space), space, q, temp, mode)
              for r in tr if r[2] == label]
        cent[label] = A.mean_vec(vs)
    m = {("好评", "好评"): 0, ("好评", "差评"): 0, ("差评", "好评"): 0, ("差评", "差评"): 0}
    for num, text, label in te:
        v = A.pool(A.tokens_of(text, space), space, q, temp, mode)
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        m[(label, pred)] += 1
    print("  【%s】" % name)
    print("                判成好评  判成差评")
    print("      真实好评      %d         %d" % (m[("好评", "好评")], m[("好评", "差评")]))
    print("      真实差评      %d         %d" % (m[("差评", "好评")], m[("差评", "差评")]))
    print()
print("  平均池化：真实好评 4 条里错 2 条（025、026），真实差评 6 条里错 1 条（033）。")
print("  错的方向不对称 —— 好评被判成差评更多。")
print("  因为差评词（压坏、退款、失望）在语料里出现得多、向量更长，")
print("  平均之后「差评的味道」更容易盖住「好评的味道」。")
print()

line()
print("四、025 到底能不能救")
line()
print()
t025 = "包装结实，苹果一个没压坏，放心"
toks = A.tokens_of(t025, space)
print("  025：%s" % t025)
print("  分词：%s（「没」被停用词删掉，「放心」不在词表）" % " / ".join(toks))
print()
print("  %-14s %10s %10s %10s" % ("做法", "与好评中心", "与差评中心", "判定"))
print("  " + "-" * 48)
for name, mode, temp in [("平均", "mean", 1.0), ("加权 温度1.0", "attn", 1.0), ("加权 温度0.1", "attn", 0.1)]:
    q = A.q_attitude(tr, space) if mode == "attn" else None
    cent = {}
    for label in ("好评", "差评"):
        vs = [A.pool(A.tokens_of(r[1], space), space, q, temp, mode)
              for r in tr if r[2] == label]
        cent[label] = A.mean_vec(vs)
    v = A.pool(toks, space, q, temp, mode)
    cp, cn = A.cos(v, cent["好评"]), A.cos(v, cent["差评"])
    print("  %-14s %10.4f %10.4f %10s" % (name, cp, cn, "好评" if cp >= cn else "差评"))
print()
print("  三种做法全判错。原因不在池化，在两个更靠上游的地方：")
print("    ① 「没」被第 16 课的停用词表删了 → 「一个没压坏」变成「压坏」")
print("    ② 「放心」不在 103 词表里 → 这句话里唯一的正面词被丢掉")
print("  注意力只能决定「三个词各看多重」，决定不了「压坏」是不是被否定的。")
print()
print("  这是本课最重要的一句话：")
print("  **注意力是「分配注意力」的机制，不是「理解语义」的机制。**")
print("  上游把词弄坏了，下游再怎么加权也救不回来。")
print()

line()
print("五、为什么「取最大」能赢")
line()
print()
print("  取最大（max pooling）：16 个维度各取最大值，谁在某一位上最突出就留谁。")
print("  它和注意力的区别：")
print("    · 注意力：算一个「加权平均」，权重加起来等于 1")
print("    · 取最大：不做平均，直接留最强的信号，等于权重给到「某一位上的冠军」")
print()
print("  情感分类恰恰需要「最强信号」：「退款」「失望」出现一次就够定性，")
print("  平均会把它们稀释掉，取最大不会。")
print()
print("  但取最大也有硬伤：丢掉了「几个词一起出现」的信息，")
print("  也丢掉了位置和顺序。真实模型里两种都有用，所以 Transformer 里")
print("  除了注意力，还留着前馈网络（相当于逐位的非线性变换）。")
