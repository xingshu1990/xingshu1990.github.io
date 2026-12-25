# -*- coding: utf-8 -*-
"""
day27_check.py —— 第 27 课自检：把课文里每个数字和每条结论都断言一遍

分五组：
  A. 数据与基线（10 项）
  B. 模型与反向传播（8 项，含中心差分梯度校验）
  C. 采样与生成（15 项）
  D. 训练结果与存档（12 项）
  E. 手算与报错（8 项）

运行：python day27_check.py
"""
import copy
import json
import math
import os
import random

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)
rows = D.samples()

passed = 0
failed = []


def ok(cond, name):
    global passed
    if cond:
        passed += 1
        print("  [%02d] OK  %s" % (passed, name))
    else:
        failed.append(name)
        print("  [--] FAIL %s" % name)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


print("=" * 74)
print("A. 数据与基线")
print("=" * 74)
st = D.stats()
ok(st["n_sent"] == 81 and st["n_tok"] == 285 and st["n_vocab"] == 105, "语料 81 条 / 285 词 / 出口 105")
ok(st["n_word"] == 103 and D.BOS in idx and D.EOS in idx, "103 个真词 + <BOS> + <EOS>")
ok(len(rows) == 366 and sum(1 for _, t in rows if t == idx[D.EOS]) == 81, "填空题 366 道 = 285 词 + 81 <EOS>")
ok(D.prefix_vecs([], space) == [[0.0] * 16], "空前缀 → 1 个全 0 向量（<BOS> 的替身）")
ok(len(D.prefix_vecs(["退款", "团长"], space)) == 2, "两词前缀 → 2 个向量")
u, uce = D.uniform_ppl()
ok(close(u, 105.0) and close(uce, math.log(105.0)), "瞎猜 PPL = 105 = exp(ln105)")
up, _ = D.unigram_ppl()
ok(close(up, 58.2874, 1e-4), "一元 alpha=1 PPL = 58.2874")
bp, _ = D.bigram_ppl()
ok(close(bp, 42.5831, 1e-4), "二元 alpha=1 PPL = 42.5831")
bp01, _ = D.bigram_ppl(sents, 0.01)
ok(close(bp01, 4.5062, 1e-4), "二元 alpha=0.01 PPL = 4.5062（公平对手）")
pu, _ = D.unigram_probs()
ok(abs(sum(pu) - 1.0) < 1e-9, "一元概率合计 = 1")

print("=" * 74)
print("B. 模型与反向传播")
print("=" * 74)
P0 = L.make_params()
ok(L.count_params(P0) == 4937, "参数 = 3152 + 1785 = 4937")
ok(len(P0["Wg"]) == 105 and len(P0["Wg"][0]) == 16 and len(P0["bg"]) == 105, "词表头 Wg 105×16 / bg 105")
p, loss, cache = L.forward_lm(["番茄", "新鲜"], space, P0, idx["价格"])
ok(abs(sum(p) - 1.0) < 1e-12 and all(v > 0 for v in p), "前向输出 105 个概率，合计 = 1，全为正")
ok(close(loss, -math.log(p[idx["价格"]]), 1e-12), "损失 = −ln p(目标词)")
G = L.backward_lm(cache, P0)
ok(abs(sum(G["bg"])) < 1e-12, "dlogits = p − y 的 105 个分量加起来 = 0")
# 词表头 dWg 公式抽查
sent = cache["sent"]
dlogits = [p[c] - (1.0 if c == idx["价格"] else 0.0) for c in range(L.V)]
ok(close(G["Wg"][12][13], dlogits[12] * sent[13], 1e-12), "dWg[c][k] = dlogits[c] × sent[k] 抽查通过")
# 中心差分梯度校验（抽 4 个参数：Wg、bg、Wq、W2）
worst = 0.0
for key, i, j in (("Wg", 12, 13), ("bg", 12, None), ("Wq", 8, 15), ("W2", 1, 11)):
    ana = G[key][i] if j is None else G[key][i][j]
    P1, P2 = copy.deepcopy(P0), copy.deepcopy(P0)
    if j is None:
        P1[key][i] += 1e-5
        P2[key][i] -= 1e-5
    else:
        P1[key][i][j] += 1e-5
        P2[key][i][j] -= 1e-5
    num = (L.forward_lm(["番茄", "新鲜"], space, P1, idx["价格"])[1]
           - L.forward_lm(["番茄", "新鲜"], space, P2, idx["价格"])[1]) / 2e-5
    worst = max(worst, abs(ana - num) / max(1e-12, abs(ana) + abs(num)))
ok(worst < 1e-6, "中心差分梯度校验 4 个参数，最大相对误差 %.2e < 1e-6" % worst)

print("=" * 74)
print("C. 采样与生成")
print("=" * 74)
p_ref, _, _ = L.forward_lm(["退款"], space, P)
order = sorted(range(L.V), key=lambda c: -p_ref[c])
ok("".join(L.generate([], space, P, max_new=12, strategy="greedy")) == "价格实惠质量不错", "贪心（空开头）= 价格实惠质量不错")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="greedy")) == "什么时候到账", "贪心（退款）= 什么时候到账")
ok(len({"".join(L.generate(["退款"], space, P, max_new=12, strategy="greedy", seed=s)) for s in (1, 2, 3)}) == 1,
   "贪心换种子输出不变（用不上随机数）")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2))
   == "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2)),
   "同种子同参数 → 输出完全可复现")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=1))
   != "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2)),
   "不同种子 → 输出不同（温度采样有随机性）")
c_g, _ = L.pick_next(p_ref, "greedy")
ok(c_g == order[0] and inv[c_g] == "什么时候", "贪心 = argmax = 什么时候")
q03 = [v ** (1 / 0.3) for v in p_ref]
q03 = [v / sum(q03) for v in q03]
q20 = [v ** (1 / 2.0) for v in p_ref]
q20 = [v / sum(q20) for v in q20]
ok(q03[order[0]] > p_ref[order[0]] > q20[order[0]], "温度：T=0.3 第一名 0.9532 > T=1 0.5154 > T=2 0.1786")
ok(max(range(L.V), key=lambda c: q03[c]) == max(range(L.V), key=lambda c: q20[c]) == order[0],
   "温度不改排名：T=0.3 与 T=2.0 的 argmax 相同")
c_k, q_k = L.pick_next(p_ref, strategy="temp", temp=1.0, k=3, rng=random.Random(1))
ok(sum(1 for v in q_k if v > 0) == 3 and abs(sum(q_k) - 1.0) < 1e-12, "top-k=3 恰好留 3 个，重新归一化后合计 1")
c_k1, q_k1 = L.pick_next(p_ref, strategy="temp", temp=1.0, k=1, rng=random.Random(1))
ok(c_k1 == order[0] and close(q_k1[order[0]], 1.0), "top-k=1 等于贪心（第一名概率变 1）")
c_p, q_p = L.pick_next(p_ref, strategy="temp", temp=1.0, top_p=0.5, rng=random.Random(1))
ok(sum(1 for v in q_p if v > 0) == 1 and c_p == order[0], "top-p=0.5 在「退款」上只留 1 个词")
c_p9, q_p9 = L.pick_next(p_ref, strategy="temp", temp=1.0, top_p=0.9, rng=random.Random(1))
kept9 = sum(1 for v in q_p9 if v > 0)
ok(kept9 == 6, "top-p=0.9 在「退款」上留 6 个词（前 5 名累计 0.8850 < 0.9）")
ok(sum(p_ref[c] for c in order[:5]) < 0.90 <= sum(p_ref[c] for c in order[:6]),
   "边界核对：前 5 名累计 0.8850 < 0.9 ≤ 前 6 名累计 0.9188")
loop = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False)
run = best = 1
for i in range(1, len(loop)):
    run = run + 1 if loop[i] == loop[i - 1] else 1
    best = max(best, run)
ok(len(loop) == 24 and best >= 4, "贪心不许停笔 → 复读（最长连续同一个词 %d 次）" % best)
fix = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False, forbid_repeat=True)
ok(len(fix) == 24 and len(set(fix)) == 24, "forbid_repeat → 24 个词全不重复")
ok(D.EOS not in L.generate([], space, P, max_new=12, strategy="greedy"), "生成结果里不会出现 <EOS>（它只负责停笔）")

print("=" * 74)
print("D. 训练结果与存档")
print("=" * 74)
ok(os.path.exists(CKPT), "存档 语言模型27.json 存在")
ok(len(P) == 12 and len(P["Wg"]) == 105 and len(P["Wg"][0]) == 16, "存档 12 个键，Wg 105×16")
ppl, ce = L.ppl_lm(sents, space, P)
ok(close(ppl, 3.8898, 1e-4), "训练集 PPL = 3.8898")
ok(close(math.exp(ce), ppl, 1e-12), "exp(平均交叉熵) = PPL")
ok(ce < math.log(bp01), "Transformer 交叉熵 %.4f < 公平二元 %.4f" % (ce, math.log(bp01)))
ok(ppl < up and ppl < bp, "PPL 低于一元 / 二元（alpha=1）")
ok1 = ok5 = 0
for pref, tgt in rows:
    pp, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -pp[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]
ok(ok1 == 214 and ok5 == 299, "Top-1 214/366 = 58.5%，Top-5 299/366 = 81.7%")
ok(close(entropy(p_ref), 1.7270, 1e-4) and inv[order[0]] == "什么时候" and close(p_ref[order[0]], 0.5154, 1e-4),
   "前缀「退款」：熵 1.7270，Top1 什么时候 0.5154")
p_t, _, _ = L.forward_lm(["团长"], space, P)
o_t = sorted(range(L.V), key=lambda c: -p_t[c])
ok(inv[o_t[0]] == "辛苦" and close(p_t[o_t[0]], 0.4654, 1e-4), "前缀「团长」：Top1 辛苦 0.4654")
p_p, _, _ = L.forward_lm(["价格"], space, P)
o_p = sorted(range(L.V), key=lambda c: -p_p[c])
ok(inv[o_p[0]] == "实惠" and close(p_p[o_p[0]], 0.5067, 1e-4), "前缀「价格」：Top1 实惠 0.5067")
p_f, _, _ = L.forward_lm(["番茄"], space, P)
o_f = sorted(range(L.V), key=lambda c: -p_f[c])
ok(inv[o_f[0]] == "有点" and close(p_f[o_f[0]], 0.3253, 1e-4), "前缀「番茄」：Top1 有点 0.3253")
ok(L.V * L.DIM + L.V == 1785 and 4937 / 366 > 13.0, "词表头 1785 个参数；参数/题 = 13.5 倍")

print("=" * 74)
print("E. 手算与报错")
print("=" * 74)
ok(abs(sum(A.softmax([2.0, 1.0, 0.0, -1.0], 1.0)) - 1.0) < 1e-12, "softmax 归一化")
ps = A.softmax([2.0, 1.0, 0.0, -1.0], 1.0)
ok(close(ps[0], 0.6439, 1e-4) and close(ps[1], 0.2369, 1e-4) and close(ps[2], 0.0871, 1e-4) and close(ps[3], 0.0321, 1e-4),
   "手算 T=1：[0.6439, 0.2369, 0.0871, 0.0321]")
ok(close(A.softmax([2.0, 1.0, 0.0, -1.0], 0.5)[0], 0.864955, 1e-5), "手算 T=0.5 第一名 0.864955")
ok(close(math.exp(entropy(ps)), 2.579349, 1e-4), "手算 exp(熵) = 2.579349")
ppl_h, ce_h = D.ppl_from_logprobs([math.log(0.5), math.log(0.25), math.log(0.125)])
ok(close(ppl_h, 4.0, 1e-9) and close(ce_h, math.log(4.0), 1e-9), "手算 [0.5,0.25,0.125] → CE 1.386294 → PPL 4")
try:
    L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=0.0, rng=random.Random(1))
    ok(False, "温度=0 应抛 ZeroDivisionError")
except ZeroDivisionError:
    ok(True, "温度=0 → ZeroDivisionError")
try:
    math.exp(1000.0)
    ok(False, "exp(1000) 应抛 OverflowError")
except OverflowError:
    ok(True, "exp(1000) → OverflowError")
ok(all(math.isfinite(v) for v in A.softmax([1000.0, 999.0, 998.0], 1.0)), "减最大值后 softmax([1000,999,998]) 不溢出")
ok(len(L.generate([], space, P, max_new=12, strategy="greedy")) == 4, "贪心（空开头）写出 4 个词后遇到 <EOS> 停笔")

print()
print("=" * 74)
print("自检结果：%d 项通过，%d 项失败" % (passed, len(failed)))
if failed:
    for f in failed:
        print("  失败：" + f)
else:
    print("全部通过。")
