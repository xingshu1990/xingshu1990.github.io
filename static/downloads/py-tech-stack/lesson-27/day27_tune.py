# -*- coding: utf-8 -*-
"""
day27_tune.py —— 五个旋钮逐个拧一遍：看哪个真有用

本课新加了三个可以调的东西 + 两个第 26 课留下的选择：
  ① 收口方式：末位收口（本课默认） vs 平均收口（第 25/26 课的做法）
  ② 训不训 block：4937 个全训 vs 冻结 block 只训词表头 1785 个
  ③ 温度 T：0.3 / 0.7 / 1.0 / 1.3 / 1.6
  ④ top-k：1 / 3 / 5 / 10 / 20 / 50
  ⑤ top-p：0.5 / 0.7 / 0.8 / 0.9 / 0.95 / 0.99

衡量「生成多样性」用两个便宜指标（各生成 12 条，种子 1..12）：
  去重句子数：12 条里有几条不重复
  distinct-1：生成的词里，不同词的个数 ÷ 总词数（越高越不重复）

注意：①② 各要重新训 30 轮（各约 33 秒）；③④⑤ 直接用存档，很快。

运行：python day27_tune.py
"""
import math
import os
import time

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)
rows = D.samples()


def line(ch="=", n=78):
    print(ch * n)


def entropy(ps):
    h = -sum(p * math.log(p) for p in ps if p > 0)
    return 0.0 if abs(h) < 1e-12 else h


def batch_metrics(strategy="temp", temp=1.0, k=None, top_p=None, n=12, pref=()):
    """用种子 1..n 各生成一条，统计多样性"""
    outs = []
    for s in range(1, n + 1):
        out = L.generate(list(pref), space, P, max_new=12, strategy=strategy,
                         temp=temp, k=k, top_p=top_p, seed=s)
        outs.append(out)
    flat = [w for o in outs for w in o]
    uniq_sent = len({" ".join(o) for o in outs})
    d1 = len(set(flat)) / len(flat) if flat else 0.0
    return dict(uniq=uniq_sent, avg_len=len(flat) / n, d1=d1,
                avg_words=len(flat) / n, outs=outs)


def filtered_stats(probs, temp=1.0, k=None, top_p=None):
    """给定第一步的概率分布，返回 (留下的候选个数, 过滤后的熵, 第一名概率)"""
    q = [max(v, 1e-300) ** (1.0 / temp) for v in probs]
    s = sum(q)
    q = [v / s for v in q]
    if k is not None and k < len(q):
        o = sorted(range(len(q)), key=lambda c: -q[c])[:max(1, k)]
        ks = set(o)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]
    if top_p is not None and top_p < 1.0:
        o = sorted(range(len(q)), key=lambda c: -q[c])
        keep, acc = [], 0.0
        for c in o:
            keep.append(c)
            acc += q[c]
            if acc >= top_p:
                break
        ks = set(keep)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]
    kept = sum(1 for v in q if v > 0)
    return kept, entropy(q), max(q)


p_empty, _, _ = L.forward_lm([], space, P)

# ============================================================
line()
print("一、收口方式：末位收口（默认） vs 平均收口")
line()
print()
print("  末位收口：只拿前缀最后一个词的输出当「当前状态」（本课默认，PPL %.4f）" % L.ppl_lm(sents, space, P)[0])
print("  平均收口：把所有词的输出平均（第 25/26 课的做法）。重新训 30 轮看看：")
print()
t0 = time.time()
P_mean, h_mean = L.train_lm(rows, space, epochs=30, lr=0.05, pool="mean")
ppl_mean, _ = L.ppl_lm(sents, space, P_mean, pool="mean")
print("  平均收口训练完成（耗时 %.1f 秒）：损失 %.4f，训练集 PPL %.4f"
      % (time.time() - t0, h_mean[-1], ppl_mean))
print("  对比：末位收口 PPL 3.8898 → 平均收口 PPL %.4f，差了 %.1f%%"
      % (ppl_mean, 100.0 * (ppl_mean / 3.8898 - 1)))
print()
print("  贪心生成对比（前缀空）：")
print("    末位收口：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("    平均收口：%s" % "".join(L.generate([], space, P_mean, max_new=12, strategy="greedy")))
print()
print("  为什么末位更好？第 25 课讲过：平均会把位置信息抵消掉。")
print("  生成时「最后一个词是什么」恰恰最重要 —— 平均把它摊平了。")
print()

# ============================================================
line()
print("二、训不训 block：4937 全训 vs 冻结 block 只训词表头 1785")
line()
print()
t0 = time.time()
P_frz, h_frz = L.train_lm(rows, space, epochs=30, lr=0.05, trainable="block")
ppl_frz, _ = L.ppl_lm(sents, space, P_frz)
print("  冻结 block 训练完成（耗时 %.1f 秒）：损失 %.4f，训练集 PPL %.4f"
      % (time.time() - t0, h_frz[-1], ppl_frz))
print()
print("  %-30s %-12s %s" % ("做法", "训练集 PPL", "相对全参数"))
print("  " + "-" * 62)
print("  %-30s %-12.4f %s" % ("全参数训练 4937 个", 3.8898, "基准"))
print("  %-30s %-12.4f %s" % ("冻结 block 只训词表头 1785 个", ppl_frz, "%.1f 倍差" % (ppl_frz / 3.8898)))
print("  %-30s %-12.4f %s" % ("（参考）二元 alpha=0.01", 4.5062, "数数模型"))
print()
print("  贪心生成对比：")
print("    全参数  ：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("    冻结block：%s" % "".join(L.generate([], space, P_frz, max_new=12, strategy="greedy")))
print()
print("  冻结 block 也能到 %.2f（比瞎猜 105 好得多），说明随机 block 的输出里" % ppl_frz)
print("  仍有「位置 + 词向量」的信息可被词表头利用；但把 block 一起训，PPL 直接砍到 3.89。")
print("  结论和第 26 课一样：预训练好的底座值钱，只训最后一层是便宜但粗糙的做法。")
print()

# ============================================================
line()
print("三、温度 T：生成 12 条，看多样性怎么变")
line()
print()
print("  前缀空，种子 1..12，每条最多 12 个词；「首步熵」是空开头那一步分布的熵。")
print()
print("  %-6s %-10s %-8s %-10s %-10s %-10s %s" % ("T", "首步第一名", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for T in (0.3, 0.7, 1.0, 1.3, 1.6):
    kept, h1, top1 = filtered_stats(p_empty, temp=T)
    m = batch_metrics(temp=T, temp_=None) if False else batch_metrics("temp", temp=T)
    print("  %-6.1f %-10.4f %-8.4f %-10s %-10.2f %-10.4f %s"
          % (T, top1, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  读表：T 从 0.3 升到 1.3，去重句子 8/12 → 12/12，distinct-1 从 0.43 升到 0.80；")
print("        T=1.6 时 distinct-1 回落到 0.74 —— 长尾里的怪词被抽进来，句子开始不搭界。")
print("        所以多样性不是越高越好：0.7~1.0 左右是「能读」和「有变化」的折中。")
print()

# ============================================================
line()
print("四、top-k：固定留 k 个，看多样性怎么变（T=1.0）")
line()
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %s" % ("k", "首步留下", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for k in (1, 3, 5, 10, 20, 50):
    kept, h1, top1 = filtered_stats(p_empty, temp=1.0, k=k)
    if k == 1:
        m = batch_metrics("greedy")
    else:
        m = batch_metrics("temp", temp=1.0, k=k)
    print("  %-8d %-10d %-10.4f %-10s %-10.2f %-10.4f %s"
          % (k, kept, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  k=1 就是贪心（12 条全一样）；k 从 3 涨到 50，distinct-1 从 0.40 涨到 0.79。")
print("  中间 k=20 的去重句子（10/12）比 k=10（12/12）少一点，是 12 条样本太少造成的波动，")
print("  不是规律 —— 看趋势要盯 distinct-1，不要盯某一行。")
print("  k=50 时已经接近不砍尾巴的原始分布（105 个出口里的长尾也被放进来）。")
print()

# ============================================================
line()
print("五、top-p：留到累计概率 p 为止，看多样性怎么变（T=1.0）")
line()
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %s" % ("p", "首步留下", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for tp in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    kept, h1, top1 = filtered_stats(p_empty, temp=1.0, top_p=tp)
    m = batch_metrics("temp", temp=1.0, top_p=tp)
    print("  %-8.2f %-10d %-10.4f %-10s %-10.2f %-10.4f %s"
          % (tp, kept, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  这张表的前缀是「空」，模型最没把握（首步熵 3.34），所以 p=0.50 也要留 9 个、")
print("  p=0.99 要留 37 个；换成前缀「退款」，p=0.50 只留 1 个（见 day27_sample.py）。")
print("  去重句子 10~12 条、distinct-1 都在 0.73~0.79 —— 空开头时 top-p 主要是在砍长尾，")
print("  对多样性的影响不如温度大。")
print("  对照 top-k 的表：k 必须提前写死；top-p 只需要说「保留 90% 的概率质量」。")
print()

# ============================================================
line()
print("小结：五个旋钮怎么配合")
line()
print()
print("  收口方式：末位收口 > 平均收口（生成任务里位置信息要紧）")
print("  block 训练：全参数 3.89 vs 冻结 10.63（底座要训）")
print("  温度：0.7~1.0 是「能读但有点变化」的区间；太小复读、太大乱接")
print("  top-k：k=3~20 常用；k=1 等于贪心")
print("  top-p：0.9 附近最常用，候选个数自动伸缩，比 top-k 省心")
print("  真实模型（GPT 等）的默认组合通常是：温度 0.7~1.0 + top-p 0.9~0.95。")
