# -*- coding: utf-8 -*-
"""
day24_attention.py —— 第五层：真跑一遍注意力，看权重表长什么样

前面全是零件和手算。这一节把注意力套到 81 条真实留言上，
输出「一句话里每个词该看多重」的权重表，然后回答三个问题：

  ① 权重表有没有道理？（人眼看该重的词，权重是不是真的更大）
  ② 哪条留言最「锐利」（一个词吃掉大部分权重），哪条最「糊」？
  ③ 温度调低之后，锐利度能提多少？

运行：python day24_attention.py
"""
import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)


def line(ch="=", n=76):
    print(ch * n)


def show(text, temp=1.0, mark=True):
    """打印一条留言的权重表，用 ★ 标出权重最高的词"""
    toks, ws = A.weights_of(text, space, q, temp)
    if not toks:
        print("  （一个词都没认出来，权重表为空）")
        return
    top = max(range(len(ws)), key=lambda i: ws[i])
    print("  %s" % text)
    for i, (w, x) in enumerate(zip(toks, ws)):
        bar = "█" * int(round(x * 40))
        star = " ★" if (mark and i == top) else ""
        print("      %-5s %6.4f  %s%s" % (w, x, bar, star))
    print()


line()
print("一、六条代表性留言的权重表（温度 1.0）")
line()
print()
samples = [
    "包装结实，苹果一个没压坏，放心",
    "蔬菜很新鲜，谢谢团长",
    "团长态度好，就是配送太慢",
    "苹果压坏了，退款很慢，太失望",
    "退款三天了还没动静，催了两次没人理",
    "缺货了团长提前通知，改天再送，可以接受",
]
for s in samples:
    show(s)

print("  读法：权重加起来永远等于 1，所以「一个词占 0.5」意思是这句话一半的分量给了它。")
print("  温度 1.0 时，权重普遍挤在 0.2~0.4 —— 因为我们的分数差太小（第二节算过）。")
print()

line()
print("二、锐利度：谁最「专一」，谁最「糊」")
line()
print()
rows = []
for num, text, lab in rs:
    toks, ws = A.weights_of(text, space, q, 1.0)
    if len(toks) < 2:
        continue
    top = max(range(len(ws)), key=lambda i: ws[i])
    rows.append((max(ws), num, toks[top], len(toks), lab))
rows.sort(reverse=True)
print("  最锐利的 5 条（最大权重最高）：")
print("  %-6s %-8s %8s %6s  %s" % ("编号", "Top1 词", "最大权重", "词数", "标签"))
print("  " + "-" * 46)
for mx, num, w, n, lab in rows[:5]:
    print("  %-6s %-8s %8.4f %6d  %s" % (num, w, mx, n, lab))
print()
print("  最糊的 5 条（最大权重最低，等于退化成平均）：")
print("  " + "-" * 46)
for mx, num, w, n, lab in rows[-5:]:
    print("  %-6s %-8s %8.4f %6d  %s" % (num, w, mx, n, lab))
print()
print("  规律：词数越少，最大权重越高（2 个词时平均就是 0.5，随便偏一点就超了）。")
print("  所以「最大权重」这个指标要跟「1/词数」比，不能跟 0.5 比。")
print()

line()
print("三、温度调低：锐利度能提多少")
line()
print()
print("  %-8s %14s %14s %14s" % ("温度", "最大权重均值", "超过 1/n 的条数", "平均词数"))
print("  " + "-" * 56)
for temp in (2.0, 1.0, 0.5, 0.25, 0.1, 0.05):
    mxs, beats, ns = [], 0, []
    for num, text, lab in rs:
        toks, ws = A.weights_of(text, space, q, temp)
        if len(toks) < 2:
            continue
        m = max(ws)
        mxs.append(m)
        ns.append(len(toks))
        beats += m > 1.0 / len(toks) * 1.2      # 比平均高 20% 才算「真拉开」
    print("  %-8.2f %14.4f %14s %14.2f"
          % (temp, sum(mxs) / len(mxs), "%d / %d" % (beats, len(mxs)), sum(ns) / len(ns)))
print()
print("  温度 2.0 → 0.05，最大权重均值从 0.3613 抬到 0.7710，")
print("  「真拉开」的条数从 1 / 37 涨到 37 / 37。")
print("  但代价是：温度太低会变成「只看一个词」，其他词的信息全丢。")
print()

line()
print("四、Top1 词落在「情绪词表」里的比例")
line()
print()
EMO = set(A.D18.EXTRA_WORDS)
print("  情绪词表来自第 18 课（满意、失望、压坏、退款……共 %d 个词）。" % len(EMO))
print("  问题：注意力挑出来的那个「最重要的词」，有多少是真正带情绪的词？")
print()
print("  %-10s %12s %10s" % ("温度", "命中", "比例"))
print("  " + "-" * 36)
for temp in (2.0, 1.0, 0.25, 0.1):
    hit = tot = 0
    for num, text, lab in rs:
        toks, ws = A.weights_of(text, space, q, temp)
        if not ws:
            continue
        tot += 1
        hit += toks[max(range(len(ws)), key=lambda i: ws[i])] in EMO
    print("  %-10.2f %12s %10.1f%%" % (temp, "%d / %d" % (hit, tot), 100.0 * hit / tot))
hit = tot = 0
for num, text, lab in rs:
    toks = A.tokens_of(text, space)
    if not toks:
        continue
    tot += 1
    hit += max(toks, key=lambda w: cnt[w]) in EMO
print("  %-10s %12s %10.1f%%" % ("对照：最高频词", "%d / %d" % (hit, tot), 100.0 * hit / tot))
print()
print("  两个发现，都不太好看，但都得说：")
print("    ① 命中率在所有温度下**完全一样** —— 因为 softmax 不改变排序，")
print("       温度只改「领先多少」，不改「谁第一」。")
print("    ② 只比「取最高频词」高一点点。我们的 16 维向量太粗糙，")
print("       注意力挑出来的词，跟「哪个词出现得多」差不多。")
print()
print("  这不是注意力机制的问题，是**向量质量**的问题。")
print("  真实模型里 q 和 k 都是学出来的，专门为了「分辨谁重要」而优化。")
print("  我们这里 q 是手算的「好评平均 − 差评平均」，已经是能想到的最土的办法。")
