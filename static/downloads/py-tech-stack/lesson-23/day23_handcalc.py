# -*- coding: utf-8 -*-
"""
day23_handcalc.py —— 第二层：手算一次「猜词」的更新（只用分数，不用小数）

为什么值得手算一遍？
因为 word2vec 的代码看起来像天书：一堆 sigmoid、梯度、学习率。
但真正发生的事只有一句：
    **猜对了就把两个向量拉近一点，猜错了就推远一点。**
本脚本把「拉近多少」算到小数点后 6 位，让你看清它不是魔法。

设定（极简，2 维、3 个词）：
    词表：0=番茄（中心词）  1=便宜（正确的邻居）  2=退款（假邻居）
    番茄的输入向量  v  = (1/2, -1/5)
    便宜的输出向量  u  = (3/10, 2/5)
    退款的输出向量  u- = (1/5, 1/2)
    学习率          lr = 1/10

运行：python day23_handcalc.py
"""
import math
from fractions import Fraction as F

DIM = 2
LR = F(1, 10)
V = [F(1, 2), F(-1, 5)]          # 番茄（中心词）
U = [F(3, 10), F(2, 5)]          # 便宜（正样本）
UN = [F(1, 5), F(1, 2)]          # 退款（负样本）


def fmt(x):
    """分数 → '3/20 = 0.150000' 这种一眼能看懂的写法；分母太大就只留小数"""
    if x.denominator > 1000:
        return "%.6f" % float(x)
    return "%s = %.6f" % (x, float(x))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sig(x):
    """sigmoid：把任意实数压到 0～1 之间，当作「我猜这就是对的」的概率"""
    return 1.0 / (1.0 + math.exp(-x))


def cos(a, b):
    na = math.sqrt(sum(float(x) * float(x) for x in a))
    nb = math.sqrt(sum(float(x) * float(x) for x in b))
    return float(dot(a, b)) / (na * nb)


def head(title):
    print()
    print("=" * 74)
    print(title)
    print("=" * 74)


def main():
    head("零、先把四个数字摆出来")
    print("  番茄（中心词）v  = %s , %s" % (fmt(V[0]), fmt(V[1])))
    print("  便宜（正样本）u  = %s , %s" % (fmt(U[0]), fmt(U[1])))
    print("  退款（负样本）u- = %s , %s" % (fmt(UN[0]), fmt(UN[1])))
    print("  学习率 lr = %s（每一步只挪一点点，挪多了会来回震荡）" % fmt(LR))
    print()
    print("  更新前的余弦（番茄 vs 便宜）：%.6f" % cos(V, U))

    # ---------- 第一步：正样本 ----------
    head("一、正样本：让「番茄」更像「便宜」")
    s = dot(V, U)
    p = sig(float(s))
    g = (1 - p) * float(LR)
    print("  ① 打分 s = v·u = %s×%s + %s×%s" % (V[0], U[0], V[1], U[1]))
    print("           = %s + %s = %s" % (V[0] * U[0], V[1] * U[1], fmt(s)))
    print("  ② 概率 p = sigmoid(s) = sigmoid(%.6f) = %.6f" % (float(s), p))
    print("     读法：模型现在认为「便宜就是番茄的邻居」的概率是 %.2f%%" % (100 * p))
    print("  ③ 还差多少 = 1 - p = %.6f  （正确答案是 1，所以差 %.6f）" % (1 - p, 1 - p))
    print("  ④ 步子 g = (1 - p) × lr = %.6f × %.2f = %.6f"
          % (1 - p, float(LR), g))
    print("  ⑤ 挪：v 往 u 的方向走 g 步，u 往 v 的方向走 g 步")
    V1 = [V[k] + F(g).limit_denominator(10 ** 9) * U[k] for k in range(DIM)]
    U1 = [U[k] + F(g).limit_denominator(10 ** 9) * V[k] for k in range(DIM)]
    for k in range(DIM):
        print("     v[%d] = %s + %.6f×%s = %s" % (k, V[k], g, U[k], fmt(V1[k])))
    for k in range(DIM):
        print("     u[%d] = %s + %.6f×%s = %s" % (k, U[k], g, V[k], fmt(U1[k])))
    print()
    print("  更新后余弦（番茄 vs 便宜）：%.6f  ← 变大了，这就是「拉近」" % cos(V1, U1))

    # ---------- 第二步：负样本 ----------
    head("二、负样本：让「番茄」离「退款」远一点")
    s2 = dot(V1, UN)
    p2 = sig(float(s2))
    g2 = -p2 * float(LR)
    print("  ① 打分 s- = v·u- = %.6f×%s + %.6f×%s"
          % (float(V1[0]), UN[0], float(V1[1]), UN[1]))
    print("           = %.6f" % float(s2))
    print("  ② 概率 p- = sigmoid(%.6f) = %.6f" % (float(s2), p2))
    print("     读法：模型现在认为「退款也是番茄的邻居」的概率是 %.2f%% —— 这是错的" % (100 * p2))
    print("  ③ 步子 g- = -p- × lr = %.6f   ← 注意负号，方向反了" % g2)
    V2 = [V1[k] + F(g2).limit_denominator(10 ** 9) * UN[k] for k in range(DIM)]
    UN2 = [UN[k] + F(g2).limit_denominator(10 ** 9) * V1[k] for k in range(DIM)]
    for k in range(DIM):
        print("     v[%d] = %.6f + (%.6f)×%s = %s"
              % (k, float(V1[k]), g2, UN[k], fmt(V2[k])))
    for k in range(DIM):
        print("     u-[%d] = %s + (%.6f)×%.6f = %s"
              % (k, UN[k], g2, float(V1[k]), fmt(UN2[k])))
    print()
    print("  更新后余弦（番茄 vs 退款）：%.6f  ← 变小了（原来是 %.6f）"
          % (cos(V2, UN2), cos(V, UN)))

    # ---------- 符号表 ----------
    head("三、把「正负样本」的区别钉死在一张表里")
    print("  %-12s %-10s %-12s %s" % ("样本类型", "sigmoid 输出", "步子符号", "效果"))
    print("  " + "-" * 52)
    print("  %-12s %-10s %-12s %s" % ("正样本", "p → 1", "g = (1-p)·lr > 0", "v 朝 u 靠"))
    print("  %-12s %-10s %-12s %s" % ("负样本", "p → 0", "g = -p·lr < 0", "v 背离 u"))
    print()
    print("  一句话记住：**正样本想让它像 1，负样本想让它像 0，两个方向自动相反。**")

    # ---------- 学习率 ----------
    head("四、学习率是「步子大小」，不是「学习速度」")
    print("  %-10s %-14s %-14s %s" % ("学习率", "第1步后余弦", "第5步后余弦", "现象"))
    print("  " + "-" * 60)
    for lr in [F(1, 100), F(1, 10), F(1, 2), F(2), F(10)]:
        v, u = list(V), list(U)
        hist = []
        for _ in range(5):
            pp = sig(float(dot(v, u)))
            gg = (1 - pp) * float(lr)
            v_old = list(v)
            v = [v[k] + F(gg).limit_denominator(10 ** 9) * u[k] for k in range(DIM)]
            u = [u[k] + F(gg).limit_denominator(10 ** 9) * v_old[k] for k in range(DIM)]
            hist.append(cos(v, u))
        note = "太慢" if float(lr) <= 0.01 else ("稳" if float(lr) <= 0.5 else "步子太大（顶天花板 / 来回震荡）")
        print("  %-10s %-14.6f %-14.6f %s"
              % (str(lr), hist[0], hist[4], note))
    print()
    print("  余弦最大只有 1.0（方向完全一致），所以步子太大时会「顶住天花板」，")
    print("  这时候损失降不下去，你以为模型笨，其实是学习率设错了。")

    head("五、手算结论（本课后面所有训练代码都在重复这 5 行）")
    print("  1. 打分：s = v · u")
    print("  2. 概率：p = sigmoid(s)")
    print("  3. 误差：正样本 (1-p)，负样本 (-p)")
    print("  4. 步长：g = 误差 × lr")
    print("  5. 更新：v += g·u，u += g·v（用更新前的 v）")
    print()
    print("  就这么 5 行。660 个正样本 ×（1 正 + 3 负）× 30 轮 = 79200 次更新，坐标就长出来了。")


if __name__ == "__main__":
    main()
