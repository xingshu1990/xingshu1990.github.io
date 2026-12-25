# -*- coding: utf-8 -*-
"""
day26_ln_grad.py —— 零件三：层归一化的反向（全套求导里最难的一步）

第 25 课讲了归一化在干什么：把一串数改成「平均 0、标准差 1」。
这一节讲它的**反向**：上游说「我希望你的输出往这边动」，我该往哪动我的输入？

为什么它最难？
    因为正向那一步里，每个输出 y_i 都跟**所有**输入 x_j 有关系：
        y_i = (x_i − 平均) / 标准差
    平均是所有数的平均，标准差是所有数的标准差。
    你动一个 x_j，会把平均和标准差都带歪，于是**所有** y 都跟着变。
    这叫「全连接」，求导时每一项都要把这三条路（自己、平均、标准差）全算进去。

结论（背下来）：
        dx_j = (1/sd) · [ dy_j − 平均(dy) − y_j · 平均(dy·y) ]

三个括号项，三句话：
    dy_j              「我自己该往哪动」
    − 平均(dy)        「扣掉整体平移」：归一化后平均恒为 0，整体挪是白挪
    − y_j·平均(dy·y)  「扣掉整体缩放」：归一化后标准差恒为 1，整体放大是白放大

运行：python day26_ln_grad.py
"""
import math
import random

import day25_data as T

EPS = 1e-5


def line(ch="=", n=78):
    print(ch * n)


def ln(v, eps=EPS):
    n = len(v)
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / n + eps)
    return [(x - m) / sd for x in v]


def ln_back_full(v, dy, eps=EPS):
    """完整版：三项一个不少"""
    n = len(v)
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / n + eps)
    y = [(x - m) / sd for x in v]
    mdy = sum(dy) / n
    mdyy = sum(a * b for a, b in zip(dy, y)) / n
    return [(dy[i] - mdy - y[i] * mdyy) / sd for i in range(n)]


def ln_back_naive(v, dy, eps=EPS):
    """错误版：只写 dy/sd，漏掉两个修正项"""
    n = len(v)
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / n + eps)
    return [d / sd for d in dy]


line()
print("一、手算一个 4 维的例子")
line()
print()
v = [1.0, 2.0, 3.0, 4.0]
dy = [1.0, 0.0, 0.0, 0.0]
print("  输入 v      = %s" % v)
print("  上游梯度 dy = %s   （只希望第 0 个输出变大，其他不动）" % dy)
print()
y = ln(v)
m = sum(v) / len(v)
sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v) + EPS)
print("  正向：平均 m = %.6f，标准差 sd = %.6f" % (m, sd))
print("        y = %s" % ["%+.6f" % t for t in y])
print()
print("  反向的三项，一项一项算：")
mdy = sum(dy) / len(dy)
mdyy = sum(a * b for a, b in zip(dy, y)) / len(dy)
print("    平均(dy)   = (1+0+0+0)/4 = %.6f" % mdy)
print("    平均(dy·y) = (1×%.4f + 0 + 0 + 0)/4 = %.6f" % (y[0], mdyy))
print()
print("    %-4s %-14s %-14s %-14s %-14s" % ("j", "dy_j", "−平均(dy)", "−y_j·平均(dy·y)", "dx_j"))
print("    " + "-" * 62)
dx = ln_back_full(v, dy)
for j in range(4):
    print("    %-4d %+.6f      %+.6f      %+.6f      %+.6f"
          % (j, dy[j], -mdy, -y[j] * mdyy, dx[j]))
print()
print("  读一遍这个结果，信息量很大：")
print("    第 0 个（想变大）：dx = %+.4f，往上走 ✓" % dx[0])
print("    第 1 个（不想动）：dx = %+.4f，被往下压" % dx[1])
print("    第 2 个（不想动）：dx = %+.4f，也被压" % dx[2])
print("    第 3 个（不想动）：dx = %+.4f，反而往上走" % dx[3])
print()
print("  四个 dx 加起来 = %.2e（等于 0，这就是下面第二节要讲的恒等式）。" % sum(dx))
print()
print("  为什么「不想动」的也会动，而且还方向不一？因为归一化的分母是标准差。")
print("  你把第 0 个拉大，标准差就变大，其他数在「标准人」的尺度下就相对变小了；")
print("  但第 3 个本来就是最大的那个，它跟第 0 个的差距被压缩后，反而显得「变大」。")
print("  所以「只动一个」在归一化这里根本做不到 —— 一定会牵连别人。")
print()

line()
print("二、两条恒等式（这是归一化反向的灵魂）")
line()
print()
print("  拿随机输入、随机梯度试 100 次，检查两件事：")
print()
rng = random.Random(26)
worst_sum, worst_dot = 0.0, 0.0
for _ in range(100):
    vv = [rng.gauss(0, 3) for _ in range(16)]
    dd = [rng.gauss(0, 1) for _ in range(16)]
    gg = ln_back_full(vv, dd)
    yy = ln(vv)
    worst_sum = max(worst_sum, abs(sum(gg)))
    worst_dot = max(worst_dot, abs(sum(a * b for a, b in zip(gg, yy))))
print("  ① 所有 dx 加起来 = 0 ？  最大偏离 %.2e" % worst_sum)
print("     意思：梯度的「整体平移」分量恒为 0。")
print("     因为输出平均恒为 0，你整体往上挪，输出一点不变 → 这个方向本来就没用。")
print()
print("  ② dx 和 y 的点积 = 0 ？  最大偏离 %.2e" % worst_dot)
print("     意思：梯度的「整体缩放」分量恒为 0。")
print("     因为输出标准差恒为 1，你整体放大 10 倍，归一化又给你压回去 → 也没用。")
print()
print("  注意①是 1e-16 量级（真的等于 0），②是 1e-5 量级 —— 差在哪？")
print("  差在 eps：标准差里加了个 1e-5 的防弹衣，它让「缩放」这条恒等式不再严格成立。")
print("  把 eps 设成 0 再试一次，②也会掉到 1e-16：")
w0 = 0.0
for _ in range(20):
    vv = [rng.gauss(0, 3) for _ in range(16)]
    dd = [rng.gauss(0, 1) for _ in range(16)]
    gg = ln_back_full(vv, dd, eps=0.0)
    yy = ln(vv, eps=0.0)
    w0 = max(w0, abs(sum(a * b for a, b in zip(gg, yy))))
print("     eps=0 时，② 的最大偏离 = %.2e" % w0)
print()
print("  这也解释了一个真实工程现象：eps 不只是「防除零」，它还在悄悄改变梯度。")
print("  所以 eps 一般设得很小（1e-5 / 1e-6），大到 1e-2 就会明显伤到训练。")
print()
print("  这两条合起来说明一件事：")
print("    16 维的输入空间里，归一化把「平移」和「缩放」两个方向**彻底封死**了，")
print("    梯度只能落在剩下的 14 维里流动。")
print("    好处：训练稳定，参数不会靠「把数字整体放大」这种偷懒方式降损失。")
print("    坏处：表达力被砍掉两个自由度 —— 所以真实模型要加可学习的 gamma/beta")
print("          （第 25 课提过），把这两条路重新打开。")
print()

line()
print("三、漏掉修正项会怎样（数值验证）")
line()
print()
eps = 1e-6


def loss_of(v, dy):
    """编一个损失：L = dy · LN(v)，这样 dL/dv 就是要验证的那个梯度"""
    return sum(a * b for a, b in zip(dy, ln(v)))


worst_full, worst_naive = 0.0, 0.0
for _ in range(30):
    vv = [rng.gauss(0, 2) for _ in range(8)]
    dd = [rng.gauss(0, 1) for _ in range(8)]
    gf = ln_back_full(vv, dd)
    gn = ln_back_naive(vv, dd)
    for j in range(8):
        old = vv[j]
        vv[j] = old + eps
        lp = loss_of(vv, dd)
        vv[j] = old - eps
        lm = loss_of(vv, dd)
        vv[j] = old
        num = (lp - lm) / (2 * eps)
        worst_full = max(worst_full, abs(num - gf[j]))
        worst_naive = max(worst_naive, abs(num - gn[j]))
print("  完整版（三项）：最大绝对误差 %.2e" % worst_full)
print("  偷懒版（只 dy/sd）：最大绝对误差 %.2e" % worst_naive)
print()
print("  差了 %d 个数量级。偷懒版不是「精度差一点」，是「方向完全错」。"
      % int(math.log10(worst_naive / max(worst_full, 1e-18))))
print()

line()
print("四、为什么真实模型能训得动：看「两个修正项」的大小")
line()
print()
print("  很多人第一次看这个公式会想：加两项修正，是不是把梯度改得很小？")
print("  实测一下：16 维，随机输入，看三项各占多少")
print()
rng2 = random.Random(2026)
rows = []
for _ in range(200):
    vv = [rng2.gauss(0, 2) for _ in range(16)]
    dd = [rng2.gauss(0, 1) for _ in range(16)]
    yy = ln(vv)
    n = len(vv)
    m = sum(vv) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in vv) / n + EPS)
    mdy = sum(dd) / n
    mdyy = sum(a * b for a, b in zip(dd, yy)) / n
    t1 = math.sqrt(sum((d / sd) ** 2 for d in dd))
    t2 = math.sqrt(sum((-mdy / sd) ** 2 for _ in dd))
    t3 = math.sqrt(sum(((-yy[i] * mdyy) / sd) ** 2 for i in range(n)))
    rows.append((t1, t2, t3))
print("  %-28s %.4f" % ("① 主项 dy/sd 的平均长度", sum(r[0] for r in rows) / len(rows)))
print("  %-28s %.4f" % ("② 扣平移项的平均长度", sum(r[1] for r in rows) / len(rows)))
print("  %-28s %.4f" % ("③ 扣缩放项的平均长度", sum(r[2] for r in rows) / len(rows)))
print()
a1 = sum(r[0] for r in rows) / len(rows)
a2 = sum(r[1] for r in rows) / len(rows)
a3 = sum(r[2] for r in rows) / len(rows)
print("  两个修正项各占主项的 %.0f%% / %.0f%% —— 不是「小数点后的修补」，"
      % (100.0 * a2 / a1, 100.0 * a3 / a1))
print("  是主项的 1/5 那么大一坨。第三节已经实测过：漏掉它们，误差直接到 0.8。")
print()

line()
print("五、和 softmax 的对比：同一个道理，出现两次")
line()
print()
print("  %-14s %-30s %s" % ("", "softmax 反向", "层归一化反向"))
print("  " + "-" * 74)
print("  %-14s %-30s %s" % ("正向约束", "输出加起来 = 1", "输出平均 = 0，标准差 = 1"))
print("  %-14s %-30s %s" % ("被掐掉的方向", "「整体变大」", "「整体平移」+「整体缩放」"))
print("  %-14s %-30s %s" % ("代码里那一下", "ds = a·(da − Σa·da)", "dx = (dy − 平均 − y·平均)/sd"))
print()
print("  这两处「减去平均值」长得一模一样，原因也一样：")
print("  **正向加了约束，反向就必须把约束方向上的梯度投影掉。**")
print("  记住这句话，以后看到任何「先归一化再求导」的地方，都知道会冒出这一项。")
print()
