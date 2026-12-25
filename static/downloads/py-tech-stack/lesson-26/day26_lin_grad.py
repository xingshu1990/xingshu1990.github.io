# -*- coding: utf-8 -*-
"""
day26_lin_grad.py —— 零件二：线性层（矩阵乘），dW 为什么是「外积」

线性层是整个网络里出现次数最多的东西：
    分类头      16 → 2
    Q/K/V 变换  16 → 16
    前馈第一层  16 → 64
    前馈第二层  64 → 16
一句话里有 4 个词，就走 4 次，一次前向一次反向。

所以这一层的求导必须闭着眼写对。

生活类比：车间追责
    16 个工人（输入 x 的 16 个数）各自交一份料，
    2 个检验员（输出 y 的 2 个数）各自把 16 份料按自己的配方混一遍。

    现在检验员 0 号的结论错了，要追责：
      他该改多少？          → 看「他错得多厉害」= 上游梯度 dy[0]
      他该改哪一份配方？    → 看「那份料当时交了多少」= 输入 x[j]
      两者一乘，就是这个配方系数的责任：dW[0][j] = dy[0] × x[j]

    所以「责任表」= 上游梯度 × 输入，一个竖着一个横着乘 → 外积矩阵。
    输入是 0 的工人，不管检验员错得多厉害，他的配方系数都不该改（乘 0 就是 0）。

三个公式（背下来就够用一辈子）：
    y = W·x + b            （W 是「行=输出，列=输入」）
    dW[i][j] = dy[i] · x[j]         ← 外积
    db[i]    = dy[i]
    dx[j]    = Σ_i W[i][j] · dy[i]  ← W 转置乘 dy

运行：python day26_lin_grad.py
"""
import math
import random

import day25_data as T

rng = random.Random(26)
OUT, IN = 2, 4                    # 故意用小数字，方便手算对照


def line(ch="=", n=78):
    print(ch * n)


def outer(u, v):
    return [[a * b for b in v] for a in u]


def matvec(W, x):
    return [sum(W[i][j] * x[j] for j in range(len(x))) for i in range(len(W))]


line()
print("一、一个 4 → 2 的线性层，手算一遍")
line()
print()
W = [[0.5, -0.2, 0.8, 0.1],
     [-0.3, 0.6, 0.2, 0.4]]
b = [0.1, -0.1]
x = [1.0, 2.0, 0.0, -1.0]

print("  权重 W（2 行 × 4 列，行=检验员，列=工人）：")
for i, row in enumerate(W):
    print("    检验员 %d：%s" % (i, ["%+.2f" % v for v in row]))
print("  偏置 b：%s" % ["%+.2f" % v for v in b])
print("  输入 x：%s" % ["%+.2f" % v for v in x])
print()
y = [sum(W[i][j] * x[j] for j in range(IN)) + b[i] for i in range(OUT)]
print("  手算 y[0] = 0.5×1.0 + (−0.2)×2.0 + 0.8×0.0 + 0.1×(−1.0) + 0.1")
print("            = 0.5 − 0.4 + 0.0 − 0.1 + 0.1 = 0.1")
print("  程序 y   = %s" % ["%+.4f" % v for v in y])
print()

line()
print("二、反向：假设上游传回来的梯度是 dy")
line()
print()
dy = [0.7, -0.4]
print("  上游梯度 dy = %s" % ["%+.2f" % v for v in dy])
print("  （这两个数从哪来？从更后面一层传回来的，本文件不关心，只当已知）")
print()

dW = outer(dy, x)
db = list(dy)
dx = [sum(W[i][j] * dy[i] for i in range(OUT)) for j in range(IN)]

print("  ① dW = dy ⊗ x（外积，2×4）：")
for i, row in enumerate(dW):
    print("     检验员 %d：%s" % (i, ["%+.4f" % v for v in row]))
print("     读法：检验员 0 的配方第 0 项责任 = dy[0]×x[0] = %.2f×%.2f = %.4f"
      % (dy[0], x[0], dy[0] * x[0]))
print("           检验员 0 的配方第 2 项责任 = dy[0]×x[2] = %.2f×%.2f = %.4f  ← 输入是 0，责任也是 0"
      % (dy[0], x[2], dy[0] * x[2]))
print()
print("  ② db = dy = %s" % ["%+.4f" % v for v in db])
print("     偏置没有「输入」，它自己就是常数项，所以责任就是上游梯度本身。")
print()
print("  ③ dx = Wᵀ·dy（4 个数，每个都是「两个检验员的意见按配方加权」）：")
print("     dx = %s" % ["%+.4f" % v for v in dx])
print("     手算 dx[1] = W[0][1]×dy[0] + W[1][1]×dy[1]")
print("                = (%.2f)×(%.2f) + (%.2f)×(%.2f) = %.4f"
      % (W[0][1], dy[0], W[1][1], dy[1], W[0][1] * dy[0] + W[1][1] * dy[1]))
print()
print("     注意 dx 的长度是 4（= 输入维度），不是 2。")
print("     「往回传的东西，形状永远跟正着传过来的东西一样」—— 这条规则能挡住 90% 的维度错误。")
print()

line()
print("三、数值验证")
line()
print()
eps = 1e-6


def loss_of(Wm, bm, dy, x, ytarget):
    """
    为了验证，得先编一个「损失」。
    最省事的办法：让损失 = dy · y（把上游梯度直接当成「每个输出该往哪动的权重」）。
    这样 dL/dy 就恰好等于 dy，可以单独验证线性层这一步。
    """
    yy = [sum(Wm[i][j] * x[j] for j in range(len(x))) + bm[i] for i in range(len(Wm))]
    return sum(d * v for d, v in zip(dy, yy))


worst = 0.0
for i in range(OUT):
    for j in range(IN):
        old = W[i][j]
        W[i][j] = old + eps
        lp = loss_of(W, b, dy, x, y)
        W[i][j] = old - eps
        lm = loss_of(W, b, dy, x, y)
        W[i][j] = old
        num = (lp - lm) / (2 * eps)
        worst = max(worst, abs(num - dW[i][j]))
print("  dW：8 个位置逐个对，最大误差 %.2e" % worst)

worst = 0.0
for i in range(OUT):
    old = b[i]
    b[i] = old + eps
    lp = loss_of(W, b, dy, x, y)
    b[i] = old - eps
    lm = loss_of(W, b, dy, x, y)
    b[i] = old
    num = (lp - lm) / (2 * eps)
    worst = max(worst, abs(num - db[i]))
print("  db：2 个位置逐个对，最大误差 %.2e" % worst)

worst = 0.0
for j in range(IN):
    old = x[j]
    x[j] = old + eps
    lp = loss_of(W, b, dy, x, y)
    x[j] = old - eps
    lm = loss_of(W, b, dy, x, y)
    x[j] = old
    num = (lp - lm) / (2 * eps)
    worst = max(worst, abs(num - dx[j]))
print("  dx：4 个位置逐个对，最大误差 %.2e" % worst)
print()
print("  三个都过了。这条公式可以放心用了。")
print()

line()
print("四、最容易踩的坑：梯度必须「累加」，不能「覆盖」")
line()
print()
print("  一个参数在一次前向里只会被用一次吗？不是。")
print("  以本课的自注意力为例：")
print("    · Wq 被**每个词**各用一次（4 个词就用 4 次）")
print("    · W1 被**每个词**各用一次（前馈层逐词做）")
print("    · Wo 也是每个词一次")
print()
print("  也就是说：同一个 Wq[i][j]，在这一条句子里被加了 4 次责任。")
print("  如果代码写成 dW = 外积（覆盖），你只记住了最后一个词的责任，前 3 个全丢了。")
print()
print("  演示：4 个词各自算一份 dW，看「累加」和「覆盖」差多少")
print()
X = [[1.0, 0.0, -1.0, 0.5],
     [0.0, 2.0, 1.0, 0.0],
     [-1.0, 1.0, 0.0, 1.0],
     [0.5, 0.5, 0.5, 0.5]]
dYs = [[0.3, -0.2], [-0.1, 0.4], [0.6, 0.1], [-0.2, -0.3]]

acc = [[0.0] * IN for _ in range(OUT)]
for xv, dv in zip(X, dYs):
    g = outer(dv, xv)
    for i in range(OUT):
        for j in range(IN):
            acc[i][j] += g[i][j]

only_last = outer(dYs[-1], X[-1])
print("  %-12s %s" % ("累加（正确）", ["%+.4f" % v for v in acc[0]]))
print("  %-12s %s" % ("覆盖（只剩最后一个词）", ["%+.4f" % v for v in only_last[0]]))
print()
big = sum(abs(acc[i][j] - only_last[i][j]) for i in range(OUT) for j in range(IN))
print("  8 个位置的总差距 %.4f —— 覆盖写法会让大部分梯度凭空消失。" % big)
print("  而且它**不报错**：维度对、数字有、训练能跑，只是学得极慢。")
print()

line()
print("五、维度对照表（贴在屏幕上，写反向时随时对）")
line()
print()
print("  %-14s %-16s %-16s %s" % ("层", "正向形状", "反向要算的", "形状必须等于"))
print("  " + "-" * 70)
print("  %-14s %-16s %-16s %s" % ("Q/K/V 变换", "16 → 16", "dW = dq ⊗ x", "W 的形状 16×16"))
print("  %-14s %-16s %-16s %s" % ("注意力输出", "16 → 16", "dWo = dY ⊗ C", "16×16"))
print("  %-14s %-16s %-16s %s" % ("前馈第一层", "16 → 64", "dW1 = dH ⊗ z", "64×16"))
print("  %-14s %-16s %-16s %s" % ("前馈第二层", "64 → 16", "dW2 = dF ⊗ h", "16×64"))
print("  %-14s %-16s %-16s %s" % ("分类头", "16 → 2", "dWc = dlogits ⊗ sent", "2×16"))
print()
print("  一句话总结这一层：")
print("    **正向：y = W·x。反向：dW = dy ⊗ x，dx = Wᵀ·dy。**")
print("    外积的直觉是「谁错得多 × 谁给的料多 = 谁的责任大」。")
print()
