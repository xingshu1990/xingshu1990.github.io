# -*- coding: utf-8 -*-
"""
day27_errors.py —— 七个坑：会报错的、不报错但算歪的、以及「口径错」

本课新加的坑，一半会直接抛异常（好事，马上知道），
另一半**不报错**，只是悄悄给你一个错答案（最坑）。

  坑 1  温度 = 0        → ZeroDivisionError（1/T 里除数为 0）
  坑 2  exp 太大        → OverflowError（softmax 忘了先减最大值）
  坑 3  top-k = 0       → 归一化时除数为 0（我们的代码用「至少留 1 个」兜底）
  坑 4  贪心不停笔      → 不报错，原地复读（把 <EOS> 清零后的样子）
  坑 5  忘了接回前缀    → 不报错，写出来的不是句子，是 6 个「下一个词」
  坑 6  词表外的开头    → 不报错，静默变成「空开头」，生成「价格实惠质量不错」
  坑 7  PPL 当准确率    → 不报错，口径全错（3.89 不是 3.89%）

运行：python day27_errors.py
"""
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


def line(ch="=", n=76):
    print(ch * n)


# ============================================================
line()
print("坑 1：温度 = 0 —— 1/T 里除数为 0")
line()
print()
try:
    L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=0.0, rng=random.Random(1))
except Exception as e:
    print("  报错类型：%s" % type(e).__name__)
    print("  报错信息：%s" % e)
print("  正确做法：想「只要第一名」就用 strategy=\"greedy\"，不要用 temp=0。")
print("  温度必须 > 0；想接近贪心可以写 0.01，但别写 0。")
print()

# ============================================================
line()
print("坑 2：exp 太大 —— softmax 忘了先减最大值")
line()
print()
try:
    math.exp(1000.0)
except Exception as e:
    print("  math.exp(1000) 报错：%s: %s" % (type(e).__name__, e))
print("  为什么减最大值就没事？因为 softmax(x) 对「所有 x 同加一个常数」不变：")
print("    exp(x_i - M) / Σ exp(x_j - M) = exp(x_i) / Σ exp(x_j)")
big = [1000.0, 999.0, 998.0]
print("  A.softmax([1000, 999, 998]) = %s（没有溢出）"
      % ["%.6f" % v for v in A.softmax(big, 1.0)])
print("  第 24 课写的 day24_data.softmax 已经内置减最大值（第 26 课也在用），自己手写时别忘了。")
print()

# ============================================================
line()
print("坑 3：top-k = 0 / top-p = 0 —— 归一化时 0 做除数")
line()
print()


def naive_topk(probs, k):
    """没做兜底的 top-k：k=0 时一个都不留，sum=0 → 除零"""
    order = sorted(range(len(probs)), key=lambda c: -probs[c])[:k]
    keep = set(order)
    q = [v if c in keep else 0.0 for c, v in enumerate(probs)]
    s = sum(q)
    return [v / s for v in q]


try:
    naive_topk([0.5, 0.3, 0.2], 0)
except Exception as e:
    print("  手写版 naive_topk(k=0) 报错：%s: %s" % (type(e).__name__, e))
print("  本课 day27_lm.pick_next 的兜底：top-k 用 max(1, k)，top-p 至少留第 1 名：")
c, q = L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=1.0, k=0, rng=random.Random(1))
print("    pick_next(k=0) 不崩，实际按 k=1 处理，挑中编号 %d，概率 %s" % (c, ["%.3f" % v for v in q]))
print("  但别把「兜底」当「正确」：想要 k=1 就写 k=1，别写 k=0 赌它帮你改。")
print()

# ============================================================
line()
print("坑 4：贪心不停笔 —— 不报错，原地复读")
line()
print()
loop = "".join(L.generate([], space, P, max_new=20, strategy="greedy", stop_eos=False))
print("  stop_eos=False（把 <EOS> 概率清零）贪心写 20 个词：")
print("    %s" % loop)
print("  它没有报错，只是掉进了「理赔 理赔 理赔」「便宜 便宜 便宜」的循环。")
print("  真实大模型也会复读（尤其贪心 / 低温度），所以工程上常用 repetition penalty。")
print()

# ============================================================
line()
print("坑 5：忘了把生成的词接回前缀 —— 写出来的不是句子")
line()
print()
print("  正确做法（自回归）：每次把新词接回前缀：")
print("    %s" % "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=1)))
print()
print("  错误做法（忘了接回）：前缀一直是「退款」，连抽 6 次「下一个词」：")
rng = random.Random(1)
draws = []
for _ in range(6):
    p, _, _ = L.forward_lm(["退款"], space, P)
    c, _ = L.pick_next(p, strategy="temp", temp=1.0, rng=rng)
    draws.append(inv[c])
print("    %s" % " ".join(draws))
print("  每个词单看都是「退款」后面可能接的词，但连起来不是一句话 ——")
print("  因为每次都在同一个起点重新抽，前后文完全没有关系。")
print()

# ============================================================
line()
print("坑 6：词表外的开头 —— 不报错，静默变成「空开头」")
line()
print()
oov = ["今天", "天气", "真好"]
print("  前缀「%s」：这些词在 103 词表里吗？%s"
      % (" ".join(oov), [w in idx for w in oov]))
vecs = D.prefix_vecs(oov, space)
print("  prefix_vecs 返回了 %d 个向量，全是 0：%s" % (len(vecs), vecs[0][:4]))
p_oov, _, _ = L.forward_lm(oov, space, P)
p_empty, _, _ = L.forward_lm([], space, P)
print("  用「今天 天气 真好」当前缀，预测前 3 名：%s"
      % " ".join(inv[c] for c in sorted(range(L.V), key=lambda c: -p_oov[c])[:3]))
print("  用「空」当前缀，预测前 3 名：          %s"
      % " ".join(inv[c] for c in sorted(range(L.V), key=lambda c: -p_empty[c])[:3]))
print("  两者最大概率差：%.2e —— 完全一样！"
      % max(abs(a - b) for a, b in zip(p_oov, p_empty)))
print("  生成结果：%s（它把你的开头当成「什么都没说」）"
      % "".join(L.generate(oov, space, P, max_new=12, strategy="greedy")))
print("  根因和第 16/21/24 课一样：词表外（OOV）的词被静默丢掉。")
print("  真实系统要先查「你的词在不在词表里」，不在就提示，而不是假装没看见。")
print()

# ============================================================
line()
print("坑 7：把困惑度当准确率 —— 口径全错")
line()
print()
ppl, ce = L.ppl_lm(sents, space, P)
print("  本课模型：PPL = %.4f，交叉熵 = %.4f" % (ppl, ce))
print("  ✗ 错读成「准确率 3.89%」或「错误率 3.89%」或「准确率 96.11%」")
print("  ✓ 正确读法：「模型每猜一个词，像在约 3.9 个词里犹豫」")
print("  同一批题目的 Top-1 命中率是 58.5%，Top-5 是 81.7% —— 和 PPL 不是一回事。")
print("  而且 %.4f 是**训练集**分数（模型把 81 条留言背下来了）；" % ppl)
print("  换到没背过的 16 条留出集，二元模型从 4.39 掉到 22.99，那才是「没见过」的样子。")
print()
print("  一句总结：报错不可怕（马上能改）；不报错的坑才要命 ——")
print("  贪心复读、断链、OOV、口径错，四个都不抛异常。")
