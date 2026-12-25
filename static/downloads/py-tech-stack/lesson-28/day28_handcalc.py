# -*- coding: utf-8 -*-
"""
day28_handcalc.py —— 数学补课：把「问答的损失、掩码、命中率」全部手算一遍

本课新东西看着多，数学其实只有四则运算 + exp/ln。这一节全部用计算器级别的数字摊开：

  一、一条答案的概率 = 每个词概率连乘（条件概率的链式法则）
  二、损失与困惑度：−ln p 平均一下再 exp 回来
  三、掩码（mask）到底改变了什么：同一个模型，两种平均法差多少
  四、softmax 手算 + dlogits 为什么加起来等于 0
  五、命中率三种尺子的手算：E02 为什么「词全对但整句错」
  六、词表变大，瞎猜基线怎么变（105 → 132）

运行：python day28_handcalc.py
"""
import math


def line(ch="=", n=76):
    print(ch * n)


def softmax(xs):
    """手写 softmax（减最大值防溢出）"""
    mx = max(xs)
    ex = [math.exp(x - mx) for x in xs]
    s = sum(ex)
    return [x / s for x in ex]


# ============================================================
line()
print("一、一条答案的概率 = 每个词概率连乘（链式法则）")
line()
print()
print("  以「退款 多久 到账 → 三个 工作日 内 原路 退回」为例，假设模型给出：")
steps = [("三个", 0.80), ("工作日", 0.60), ("内", 0.90), ("原路", 0.70),
         ("退回", 0.50), ("<EOS>", 0.80)]
print("  %-6s %-10s %-14s %s" % ("第几步", "目标词", "模型给的概率", "−ln p（惊讶度）"))
print("  " + "-" * 54)
log_sum = 0.0
prod = 1.0
for i, (w, p) in enumerate(steps, 1):
    logp = math.log(p)
    log_sum += logp
    prod *= p
    print("  %-6d %-10s %-14.2f %.6f" % (i, w, p, -logp))
print()
print("  整条答案的概率 = 连乘 = %.6f" % prod)
print("  验证：exp(Σ ln p) = exp(%.6f) = %.6f（和连乘一致）" % (log_sum, math.exp(log_sum)))
print()
print("  大白话：模型答对一整句，要 6 步每步都蒙对，概率是乘出来的，")
print("  所以「整句命中率」天然比「单个词命中率」低很多（第 27 课误差会累积，同一个道理）。")
print()

# ============================================================
line()
print("二、损失与困惑度：−ln p 平均一下，再 exp 回来")
line()
print()
n = len(steps)
ce = -log_sum / n
ppl = math.exp(ce)
print("  6 步的平均交叉熵 = −Σ ln p / 6 = %.6f" % ce)
print("  困惑度 PPL = exp(%.6f) = %.4f" % (ce, ppl))
print("  另一条路：PPL = 1 / 几何平均 = 1 / (连乘)^(1/6) = 1 / %.6f = %.4f"
      % (prod ** (1.0 / n), 1.0 / prod ** (1.0 / n)))
print()
print("  白话：PPL = %.2f 意思是「模型每猜一个词，像在 %.2f 个候选里犹豫」。" % (ppl, ppl))
print("  对照：132 个出口闭眼瞎猜，PPL = 132；模型在这条答案上 PPL 只有 %.2f。" % ppl)
print()

# ============================================================
line()
print("三、掩码（mask）改变了什么：同一个模型，两种平均法")
line()
print()
print("  一条完整训练序列有 9 个位置（<Q> 退款 多久 到账 <A> 三个 工作日 <EOS>）：")
print("    - 前 5 个位置属于「问题段」：<Q> 退款 多久 到账 <A>（模型不用猜它们）")
print("    - 后 4 个位置属于「答案段」：三个 工作日 <EOS>（只猜这 4 个）")
print()
q_losses = [0.80, 0.80, 0.80, 0.80, 0.80]     # 假设问题段每个位置损失 0.80
a_losses = [0.20, 0.30, 0.25, 0.25]            # 答案段每个位置损失 0.20~0.30
all_avg = (sum(q_losses) + sum(a_losses)) / 9
mask_avg = sum(a_losses) / len(a_losses)
print("  不掩码（9 个位置一起平均）：(%.2f×5 + %.2f+%.2f+%.2f+%.2f) / 9 = %.6f"
      % (0.80, a_losses[0], a_losses[1], a_losses[2], a_losses[3], all_avg))
print("  掩码（只算答案 4 个位置）：(%.2f+%.2f+%.2f+%.2f) / 4 = %.6f"
      % (a_losses[0], a_losses[1], a_losses[2], a_losses[3], mask_avg))
print("  两种平均法差 %.2f 倍（%.6f ÷ %.6f）" % (all_avg / mask_avg, all_avg, mask_avg))
print()
print("  更关键的是梯度：答案段的每一步，在「不掩码」时只占 1/9 的权重，")
print("  在「掩码」时占 1/4 —— 同样的错误，掩码版的纠正力度是 2.25 倍。")
print("  这就是指令微调里「只在答案上算损失」的原因：把模型的学习预算全花在答题上。")
print()

# ============================================================
line()
print("四、softmax 手算 + dlogits 为什么加起来等于 0")
line()
print()
logits = [2.0, 1.0, 0.0, -1.0]
probs = softmax(logits)
print("  假设只有 4 个候选，logits = %s" % logits)
print("  exp(减最大值后)：%s" % ["%.4f" % math.exp(x - 2.0) for x in logits])
print("  softmax 概率：%s，总和 = %.6f" % (["%.4f" % p for p in probs], sum(probs)))
print()
target = 1
print("  假设正确答案是第 2 个（编号 1，概率 %.4f）：" % probs[target])
print("  dlogits = p − y：%s"
      % ["%+.4f" % (probs[c] - (1.0 if c == target else 0.0)) for c in range(4)])
s = sum(probs[c] - (1.0 if c == target else 0.0) for c in range(4))
print("  加起来 = %.2e —— 永远是 0。" % s)
print("  为什么？因为 p 加起来 = 1，y 只有一个 1，1 − 1 = 0。")
print()
print("  推广到本课 132 个出口也一样：正确词那一位是「概率 − 1」（负数），")
print("  其余 131 位是「各自概率」（正数），131 个正数加起来正好抵消那个负数。")
print()

# ============================================================
line()
print("五、三种尺子的手算：E02 为什么「词全对但整句错」")
line()
print()
gold = ["明天", "上午", "送到", "自提点"]
pred = ["明天", "上午", "送到", "自提点", "自提点"]
hit = sum(1 for a, b in zip(pred, gold) if a == b)
print("  标准答案：%s（%d 个词）" % (" ".join(gold), len(gold)))
print("  模型答案：%s（%d 个词）" % (" ".join(pred), len(pred)))
print("  按位置比前 4 个：%s → 对上的词数 = %d" % (
    ["%s=%s" % (a, b) for a, b in zip(pred, gold)], hit))
print("  词级重合 = %d / %d = %.1f%%（看着像满分）" % (hit, len(gold), 100.0 * hit / len(gold)))
print("  整句命中 = 错（多吐了一个「自提点」，长度都不一样）")
print("  首词命中 = 对（第一个词是「明天」）")
print()
print("  教训：词级重合会被「多吐词」骗出 100% 的假象，必须和整句命中一起看。")
print()

# ============================================================
line()
print("六、词表变大，瞎猜基线怎么变（105 → 132）")
line()
print()
print("  第 27 课词表 105 个出口：闭眼瞎猜交叉熵 = ln(105) = %.4f，PPL = 105" % math.log(105))
print("  本课词表 132 个出口：闭眼瞎猜交叉熵 = ln(132) = %.4f，PPL = 132" % math.log(132))
print("  多出来的 27 个出口 = 26 个新词 + <Q>（第 27 课有 <BOS>，本课用 <Q> 顶替）")
print("  基线涨了 %.4f（%.1f%%），所以本课损失数字和第 27 课不能直接比大小，"
      % (math.log(132) - math.log(105), 100.0 * (math.log(132) / math.log(105) - 1)))
print("  要比就跟「同一张词表的瞎猜基线 ln132 = %.4f」比。" % math.log(132))
print()
print("  这也解释了为什么扩大词表会让训练变难：候选从 105 个变成 132 个，")
print("  每一步都要在更多的词里挑对那一个。")
