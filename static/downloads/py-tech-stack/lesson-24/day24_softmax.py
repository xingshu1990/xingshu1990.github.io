# -*- coding: utf-8 -*-
"""
day24_softmax.py —— 第三层：把分数变成权重（softmax 这一层）

分数有正有负，还能大能小。权重必须是「0 到 1 之间、加起来正好 1」。
把前者变成后者的函数叫 softmax，本脚本把它彻底拆开：

  ① 手算一遍：分数 → e 的次方 → 求和 → 各自除以和
  ② 为什么不能「直接除以总和」（负数会出负数权重）
  ③ 平移不变：分数全部加 100，权重一点不变（这条救了溢出）
  ④ 温度：一个旋钮控制「注意力有多集中」
  ⑤ 溢出：不减去最大值会直接报错，现场演示

运行：python day24_softmax.py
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
print("一、手算：025 的三个词怎么变成 0.34 / 0.31 / 0.35")
line()
print()
toks = A.tokens_of("包装结实，苹果一个没压坏，放心", space)
scores = [A.score(space[w], q) for w in toks]        # 已除以 √16 = 4
print("  第 1 步：打分。点积之后再除以 √16（=4.0），这一步叫「缩放」")
print("      %-6s %12s %12s" % ("词", "点积", "÷√16"))
print("      " + "-" * 34)
for w in toks:
    print("      %-6s %12.4f %12.4f" % (w, A.dot(space[w], q), A.score(space[w], q)))
print()
print("  第 2 步：每个分数取 e 的次方。e = %.5f（自然常数，和 π 一样是个定数）" % math.e)
print("      为什么要取次方？三个作用：① 负数变正数 ② 大的更大（拉开差距）③ 好求导")
exps = [math.exp(s) for s in scores]
for w, s, e in zip(toks, scores, exps):
    print("      %-4s  e^%.4f = %.6f" % (w, s, e))
print()
print("  第 3 步：全部加起来")
tot = sum(exps)
print("      合计 = %.6f" % tot)
print()
print("  第 4 步：各自除以合计，得到权重")
print("      %-6s %12s %12s" % ("词", "e 的次方", "权重"))
print("      " + "-" * 34)
for w, e in zip(toks, exps):
    print("      %-6s %12.6f %12.4f" % (w, e, e / tot))
print("      " + "-" * 34)
print("      %-6s %12.6f %12.4f  ← 一定等于 1" % ("合计", tot, sum(e / tot for e in exps)))
print()
print("  机器算出来：%s" % ["%.4f" % x for x in A.softmax(scores)])
print()

line()
print("二、为什么不直接「分数 ÷ 分数总和」")
line()
print()
bad = [-1.0, 0.0, 2.0]
print("  试一组有正有负的分数：%s（总和正好 1.0）" % bad)
print("  直接除：%s  ← 出现负权重、出现大于 1 的权重，没法用"
      % ["%.4f" % (x / sum(bad)) for x in bad])
print("  先取指数再除：%s  ← 全是正数，和为 1" % ["%.4f" % x for x in A.softmax(bad)])
print()
print("  指数这一步是「放大器 + 整流器」：负数被压成很小的正数，")
print("  大的分数被放得更大。这就是 softmax 里的「soft」——")
print("  不是硬选一个（hard max），而是给每个词一个软性的份额。")
print()

line()
print("三、平移不变：分数全部加 100，权重一模一样")
line()
print()
s1 = [-0.0593, -0.1524, -0.0529]
s2 = [x + 100 for x in s1]
print("  原分数      %s → %s" % (s1, ["%.4f" % x for x in A.softmax(s1)]))
print("  全部加 100  %s → %s" % (["%.1f" % x for x in s2], ["%.4f" % x for x in A.softmax(s2)]))
print()
print("  为什么？因为 softmax 只看**相对差距**。")
print("  分数都加 100，分子分母同乘 e^100，约掉，结果不变。")
print()
print("  这条性质有个巨大的副作用：**可以把分数整体挪到 0 附近，避免溢出**。")
print("  代码里 `m = max(scores)` 再减掉它，干的就是这件事。")
print()

line()
print("四、温度：一个旋钮，控制「看多集中」")
line()
print()
print("  温度 temp 的作用：先把每个分数除以 temp，再走 softmax。")
print("    temp < 1  → 分数差距被放大 → 权重更尖（更接近「只挑一个」）")
print("    temp > 1  → 分数差距被压缩 → 权重更平（更接近「平均」）")
print("    temp = 1  → 原样")
print()
print("  %-10s %-40s %8s" % ("温度", "025 三个词的权重（缩放后）", "最大权重"))
print("  " + "-" * 62)
for temp in (4.0, 2.0, 1.0, 0.5, 0.25, 0.1, 0.05):
    ws = A.softmax(scores, temp)
    print("  %-10.2f %-40s %8.4f"
          % (temp, "  ".join("%s(%.4f)" % (w, x) for w, x in zip(toks, ws)), max(ws)))
print()
print("  看清楚两件事：")
print("    ① 温度不改变「谁最大」（排序不变），只改变「领先多少」。")
print("      所以温度从 4 调到 0.05，「压坏」一直是第一名，只是领先得越来越多。")
print("    ② 温度 1.0 时最大权重 0.3450，和平均的 0.3333 几乎没差别；")
print("       温度 0.05 时才到 0.4959，算真拉开了。")
print()
print("  缩放和温度的关系（这一条最容易绕晕，慢慢看）：")
print("    分数 ÷ √d  ≡  温度 × √d")
raw = [A.dot(space[w], q) for w in toks]
print("    不缩放 + 温度 4.0 ：%s" % ["%.4f" % x for x in A.softmax(raw, 4.0)])
print("    缩放 ÷4 + 温度 1.0 ：%s  ← 一模一样" % ["%.4f" % x for x in A.softmax(scores, 1.0)])
print()
print("  那为什么真实模型非要缩放？因为 d 大（512 以上）时，")
print("  点积会变得很大（几百分），softmax 直接饱和成「一个 1、其余 0」，")
print("  梯度变成 0，模型学不动。除以 √d 把方差拉回 1，正好躲开这个坑。")
print("  在我们这个 d=16 的玩具上，缩放反而让权重更平 —— 所以本课调温度把它拉回来。")
print()

line()
print("五、溢出：不减去最大值会直接报错")
line()
print()
print("  故意用一个很大的分数：")
try:
    print("      math.exp(1000) = %r" % math.exp(1000))
except OverflowError as e:
    print("      math.exp(1000) → OverflowError: %s" % e)
print()
print("  真实训练里分数到 1000 不稀奇（词向量维度高、数值大）。")
print("  所以所有正经实现都写：先减去最大值，再取指数。")
big = [1000.0, 1001.0, 999.0]
try:
    naive = [math.exp(x) for x in big]
    print("  不保护：exp(1000) 直接崩")
except OverflowError:
    print("  不保护：%s → 崩在第一个数上" % big)
print("  保护后：%s  ← 先减 1001，变成 exp(-1)/exp(0)/exp(-2)"
      % ["%.4f" % x for x in A.softmax(big)])
print()
print("  再补一个坑：温度传 0 会除零。")
try:
    A.softmax([1.0, 2.0], 0)
except ZeroDivisionError as e:
    print("      softmax([1,2], 0) → ZeroDivisionError: %s" % e)
print()
print("  本课的 softmax 只 10 行，但这 10 行是整个 Transformer 的地基。")
print("  第 25 课往后所有「注意力」，都是在这 10 行外面套壳。")
