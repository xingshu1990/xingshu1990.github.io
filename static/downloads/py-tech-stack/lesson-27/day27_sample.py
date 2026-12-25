# -*- coding: utf-8 -*-
"""
day27_sample.py —— 让它自己写字：四种采样策略同台对比

模型只有 4937 个参数、语料只有 81 条留言，所以它写不出什么好文章；
但它把「怎么挑下一个词」这件事演示得清清楚楚。

本文件五节：
  一、贪心 greedy：永远挑第一名 → 每次输出一模一样，还会原地打转
  二、温度 temperature：同一个模型，T 一拧，概率分布整个变形
  三、top-k：只留前 k 名，砍完重新归一化
  四、top-p：累加到 p 就停，候选个数随把握自动伸缩
  五、同台对比 + 一步一看：把「自回归」的每一步摊开

运行：python day27_sample.py   （读取 day27_train.py 存下的 语言模型27.json，不重训）
"""
import math
import os

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=76):
    print(ch * n)


def show(pref, **kw):
    """生成一条并拼成字符串（不含前缀）"""
    return "".join(L.generate(pref, space, P, max_new=12, **kw))


# ============================================================
line()
print("一、贪心 greedy：永远挑概率最大的那个")
line()
print()
print("  前缀「（空）」、换 3 个随机种子，各生成 3 次：")
for s in (1, 2, 3):
    print("    种子 %d → %s" % (s, show([], strategy="greedy", seed=s)))
print()
print("  前缀「退款」、换 3 个随机种子：")
for s in (1, 2, 3):
    print("    种子 %d → %s" % (s, show(["退款"], strategy="greedy", seed=s)))
print()
print("  贪心的特点：种子根本用不上（没有随机抽签这一步），所以 3 次完全一样。")
print("  它写的都是语料里真实出现过的句子 —— 因为它是「背书式」地挑最熟的那条路。")
print()
print("  如果不许它停（把 <EOS> 概率清零），贪心会怎样？")
loop = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False))
print("    %s" % loop)
print("  → 掉进循环了：同一串词反复出现。这就是「贪心复读」。")
print("  土办法治复读：禁止选已经写过的词（forbid_repeat=True）：")
fixed = "".join(L.generate([], space, P, max_new=24, strategy="greedy",
                          stop_eos=False, forbid_repeat=True))
print("    %s" % fixed)
print("  不复读了，但句子开始乱 —— 因为「不许重复」是硬规则，不是模型学会了通顺。")
print()

# ============================================================
line()
print("二、温度 temperature：不改排名，只改「第一名占多少」")
line()
print()
p_ref, _, _ = L.forward_lm(["退款"], space, P)
order = sorted(range(L.V), key=lambda c: -p_ref[c])[:5]
print("  前缀「退款」的原始概率前 5 名，在不同温度下的变化：")
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %-8s" % ("温度T", inv[order[0]], inv[order[1]],
                                                inv[order[2]], inv[order[3]], inv[order[4]], "熵H"))
print("  " + "-" * 78)
for T in (0.3, 0.5, 1.0, 1.5, 2.0):
    q = [v ** (1.0 / T) for v in p_ref]
    s = sum(q)
    q = [v / s for v in q]
    h = -sum(v * math.log(v) for v in q if v > 0)
    print("  %-8.1f %-10.4f %-10.4f %-10.4f %-10.4f %-10.4f %-8.4f"
          % (T, q[order[0]], q[order[1]], q[order[2]], q[order[3]], q[order[4]], h))
print()
print("  排名从头到尾没变（什么时候 > 没动静 > 有点 > 新鲜 > 一斤）；")
print("  T=0.3 时第一名占 95.3%（几乎等于贪心），T=2.0 时只剩 17.9%（开始敢乱接）。")
print()
print("  温度对生成结果的影响（前缀空，种子 1/2/3）：")
for T in (0.3, 0.7, 1.0, 1.5):
    outs = [show([], strategy="temp", temp=T, seed=s) for s in (1, 2, 3)]
    print("    T=%.1f → %s" % (T, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("三、top-k：只留前 k 名，砍完重新归一化")
line()
print()
print("  前缀「退款」：k 一变，留下几个、第一名占多少、还剩多少概率质量")
print("  %-8s %-10s %-12s %-14s %s" % ("k", "留下个数", "第一名概率", "原前5名合计", "前 5 名是谁"))
print("  " + "-" * 74)
for k in (1, 2, 3, 5, 10, 20):
    o = sorted(range(L.V), key=lambda c: -p_ref[c])[:k]
    keep = set(o)
    q = [p_ref[c] if c in keep else 0.0 for c in range(L.V)]
    s = sum(q)
    q = [v / s for v in q]
    names = " ".join(inv[c] for c in o[:5])
    print("  %-8d %-10d %-12.4f %-14.4f %s"
          % (k, k, q[order[0]], sum(p_ref[c] for c in order[:5]), names))
print()
print("  k=1 就是贪心（第一名概率被归一化成 1.0000）；k 越大越接近原始分布。")
print()
print("  top-k 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：")
for k in (3, 5, 20):
    outs = [show(["退款"], strategy="temp", temp=1.0, k=k, seed=s) for s in (1, 2, 3)]
    print("    k=%-3d → %s" % (k, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("四、top-p：累加到 p 就停（核采样）")
line()
print()
print("  前缀「退款」，把概率从高到低累加：")
acc = 0.0
for rank, c in enumerate(sorted(range(L.V), key=lambda c: -p_ref[c])[:10], 1):
    acc += p_ref[c]
    print("    第 %2d 名 %-6s 概率 %.4f   累计 %.4f" % (rank, inv[c], p_ref[c], acc))
print()
print("  %-8s %-8s %s" % ("阈值p", "留下个数", "留下的词"))
print("  " + "-" * 70)
for tp in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    o = sorted(range(L.V), key=lambda c: -p_ref[c])
    keep, cum = [], 0.0
    for c in o:
        keep.append(c)
        cum += p_ref[c]
        if cum >= tp:
            break
    print("  %-8.2f %-8d %s" % (tp, len(keep), " ".join(inv[c] for c in keep[:8]) +
                                (" ..." if len(keep) > 8 else "")))
print()
print("  看 p=0.50 只留 1 个词（「什么时候」自己就占 51.5%），p=0.90 要留 6 个。")
print("  这就是 top-p 比 top-k 聪明的地方：候选个数跟着「模型的把握」自动变。")
print()
print("  top-p 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：")
for tp in (0.7, 0.9):
    outs = [show(["退款"], strategy="temp", temp=1.0, top_p=tp, seed=s) for s in (1, 2, 3)]
    print("    p=%.1f → %s" % (tp, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("五、同台对比 + 一步一看：把自回归摊开")
line()
print()
print("  同一个前缀「退款」、同一个种子 2，四种策略各写一条：")
print("    贪心          → %s" % show(["退款"], strategy="greedy", seed=2))
print("    温度 T=1.0    → %s" % show(["退款"], strategy="temp", temp=1.0, seed=2))
print("    top-k = 5     → %s" % show(["退款"], strategy="temp", temp=1.0, k=5, seed=2))
print("    top-p = 0.9   → %s" % show(["退款"], strategy="temp", temp=1.0, top_p=0.9, seed=2))
print()
print("  种子 2 的 top-p=0.9 这条是怎么一个词一个词长出来的（每步看前 3 名）：")
trace = []
out = L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0,
                 top_p=0.9, seed=2, trace=trace)
seq = ["退款"] + out
for step, cand in enumerate(trace):
    top3 = "  ".join("%s %.3f" % (w, p) for w, p in cand[:3])
    print("    第 %d 步  前缀「%s」" % (step + 1, " ".join(seq[:step + 1])))
    print("            前 3 名：%s" % top3)
    if step + 1 < len(seq):
        print("            抽中「%s」→ 接回前缀" % seq[step + 1])
    else:
        print("            抽中「<EOS>」→ 停笔")
print()
print("  最终写出来：%s" % " ".join(out))
print("  每一步的输出都变成下一步的输入 —— 这就是「自回归」（autoregressive）。")
