# -*- coding: utf-8 -*-
"""
day27_handcalc.py —— 第 27 课的「数学补课」：全部用 4 个候选的小例子手算

本课有四个公式看着唬人，其实都是小学算术 + exp/log：
  一、温度：为什么「logits 除以 T」和「概率开 1/T 次方」是一回事
  二、top-k 与 top-p：两种「砍尾巴」的方法，砍完必须重新归一化
  三、困惑度：三个概率 0.5 / 0.25 / 0.125，为什么 PPL 正好等于 4
  四、熵与困惑度：PPL = exp(熵)，一个分布「有多犹豫」的两种说法

运行：python day27_handcalc.py
"""
import math


def softmax(xs, temp=1.0):
    """标准 softmax：先减最大值防溢出，再 exp，再除以总和"""
    ys = [x / temp for x in xs]
    m = max(ys)
    es = [math.exp(y - m) for y in ys]
    s = sum(es)
    return [e / s for e in es]


def entropy(ps):
    """熵 H = −Σ p·ln p（只算 p>0 的项）"""
    return -sum(p * math.log(p) for p in ps if p > 0)


def line(ch="=", n=74):
    print(ch * n)


# ============================================================
# 一、温度
# ============================================================
line()
print("一、温度：同一个分数表，T 一换，概率全变")
line()
print()
logits = [2.0, 1.0, 0.0, -1.0]
print("  玩具词表 4 个候选，模型打出的原始分数（logits）：%s" % logits)
print()
print("  %-6s %-28s %-8s %-8s" % ("温度T", "换算后的分数 = logits/T", "熵H", "PPL=e^H"))
print("  " + "-" * 66)
for T in (0.1, 0.5, 1.0, 2.0, 10.0):
    ps = softmax(logits, T)
    h = entropy(ps)
    print("  %-6.1f %-28s %-8.4f %-8.4f"
          % (T, str(["%.2f" % (x / T) for x in logits]), h, math.exp(h)))
print()
print("  把 T=1.0 的每一步摊开看（exp 表）：")
exps = [math.exp(x) for x in logits]
for i, (x, e) in enumerate(zip(logits, exps)):
    print("    候选%d：分数 %+.1f → exp(%+.1f) = %.4f" % (i, x, x, e))
print("    exp 总和 = %.4f" % sum(exps))
p1 = softmax(logits, 1.0)
for i, (e, p) in enumerate(zip(exps, p1)):
    print("    候选%d 概率 = %.4f / %.4f = %.4f" % (i, e, sum(exps), p))
print()
print("  验证「logits/T 再 softmax」= 「概率开 1/T 次方再归一化」：")
print("    T=0.5  logits 路线：%s" % ["%.6f" % v for v in softmax(logits, 0.5)])
q = [p ** (1.0 / 0.5) for p in p1]
q = [v / sum(q) for v in q]
print("    T=0.5  概率幂路线：%s" % ["%.6f" % v for v in q])
print("    两条路线最大差距：%.2e（就是同一件事）" % max(abs(a - b) for a, b in zip(softmax(logits, 0.5), q)))
print()
print("  温度不改「谁排第一」：候选0 一直是第一名；温度只改「第一名占多少」：")
print("    T=0.1 第一名 %.4f ｜ T=1.0 第一名 %.4f ｜ T=10.0 第一名 %.4f（接近均分 0.25）"
      % (softmax(logits, 0.1)[0], p1[0], softmax(logits, 10.0)[0]))
print()

# ============================================================
# 二、top-k 与 top-p
# ============================================================
line()
print("二、top-k 与 top-p：砍掉尾巴，再重新归一化")
line()
print()
ps = softmax(logits, 1.0)
print("  用 T=1.0 的概率：%s" % ["%.4f" % v for v in ps])
print("  累加概率：      %s" % ["%.4f" % v for v in [sum(ps[:i + 1]) for i in range(4)]])
print()
# top-k = 2
k = 2
kept = sorted(range(4), key=lambda i: -ps[i])[:k]
q = [ps[i] if i in kept else 0.0 for i in range(4)]
s = sum(q)
q = [v / s for v in q]
print("  top-k = 2：留前 2 名，原来合计 %.4f，除以 %.4f 重新归一化 →" % (s, s))
print("             %s" % ["%.4f" % v for v in q])
print()
# top-p = 0.85 / 0.90
for tp in (0.85, 0.90):
    acc = 0.0
    kept = []
    for i in sorted(range(4), key=lambda i: -ps[i]):
        kept.append(i)
        acc += ps[i]
        if acc >= tp:
            break
    q = [ps[i] if i in kept else 0.0 for i in range(4)]
    s = sum(q)
    q = [v / s for v in q]
    print("  top-p = %.2f：累加到 %.4f ≥ %.2f 就停，留下 %d 个（候选 %s），重归一化 →"
          % (tp, acc, tp, len(kept), kept))
    print("             %s" % ["%.4f" % v for v in q])
print()
print("  区别一句话：top-k 留几个是「死数字」；top-p 留几个看「累加到 p 为止」，")
print("  模型有把握（第一名就占 0.9）时只留 1 个，没把握时自动多留几个。")
print()

# ============================================================
# 三、困惑度
# ============================================================
line()
print("三、困惑度：三个概率 0.5 / 0.25 / 0.125，为什么 PPL 正好是 4")
line()
print()
probs = [0.5, 0.25, 0.125]
print("  模型给正确词的三个概率：%s" % probs)
for i, p in enumerate(probs):
    print("    第 %d 步：−ln(%.4f) = %.6f" % (i + 1, p, -math.log(p)))
ce = -sum(math.log(p) for p in probs) / 3
print("    交叉熵 = 三步之和 ÷ 3 = %.6f" % ce)
print("    困惑度 PPL = exp(%.6f) = %.6f" % (ce, math.exp(ce)))
print()
print("  换一条更好懂的路：PPL = 1 / 几何平均(概率)")
gm = (probs[0] * probs[1] * probs[2]) ** (1.0 / 3.0)
print("    三个概率相乘 = %.6f，开立方根 = %.6f，倒数 = %.6f" % (0.5 * 0.25 * 0.125, gm, 1.0 / gm))
print("  两条路答案都是 4 —— 大白话：模型像在 4 个词里犹豫。")
print()
print("  再看几个参照物：")
print("    每一步概率都是 1.0  → PPL = %.4f（神仙，从不犹豫）" % math.exp(-math.log(1.0)))
print("    每一步概率都是 0.5  → PPL = %.4f（二选一）" % math.exp(-math.log(0.5)))
print("    105 个词均分 1/105  → PPL = %.4f（瞎猜，−ln(1/105) = %.6f）"
      % (math.exp(-math.log(1.0 / 105.0)), -math.log(1.0 / 105.0)))
print()

# ============================================================
# 四、熵与困惑度
# ============================================================
line()
print("四、熵与困惑度：一个分布「有多犹豫」的两种说法")
line()
print()
print("  对同一个分布，PPL = exp(H)（因为 H = −Σ p·ln p，而交叉熵在「预测=真实」时就等于 H）")
print("  %-10s %-40s %-10s %-10s" % ("温度T", "概率分布", "熵H", "exp(H)=PPL"))
print("  " + "-" * 74)
for T in (0.1, 0.5, 1.0, 2.0, 10.0):
    q = softmax(logits, T)
    h = entropy(q)
    print("  %-10.1f %-40s %-10.4f %-10.4f"
          % (T, str(["%.3f" % v for v in q]), h, math.exp(h)))
print()
print("  T→0：熵趋近 0，PPL 趋近 1（只认一个词）；")
print("  T→∞：熵趋近 ln4 = %.4f，PPL 趋近 4（四个词均分）。" % math.log(4))
print("  这就是「温度旋钮」的全部秘密：它在熵和困惑度之间来回拧。")
print()
print("  自检：拿 T=1.0 的分布自己当「真实答案」算交叉熵 −Σp·ln p = %.6f，" % entropy(p1))
print("        再取 exp = %.6f，与上面的 PPL 完全一致（差 %.2e）。"
      % (math.exp(entropy(p1)), abs(math.exp(entropy(p1)) - math.exp(-sum(p * math.log(p) for p in p1)))))
