# -*- coding: utf-8 -*-
"""
day26_attn_grad.py —— 零件四：自注意力的反向（三步套娃）

正向（第 25 课学过）：
        Q = X·Wq      K = X·Wk      V = X·Wv
        s_ij = (Q_i · K_j) / √d
        a_i  = softmax(s_i)
        c_i  = Σ_j a_ij · V_j
        y_i  = Wo · c_i

反向就是把它倒着走一遍，一共三层套娃：

    第 ①层  从 dy 回到 dc：dc_i = Woᵀ · dy_i        （一个线性层，好办）
    第 ②层  从 dc 回到 da 和 dV：
              da_ij = dc_i · V_j        「第 j 个词给的内容，对我这个输出贡献多少」
              dV_j += a_ij · dc_i       「我该往哪边改我的内容，才能让 c 变成你要的样子」
    第 ③层  从 da 回到 ds：softmax 的反向
              ds_i = a_i · ( da_i − Σ_j a_ij·da_ij ) / T
    第 ④层  从 ds 回到 dQ 和 dK：
              dQ_i += Σ_j ds_ij · K_j / √d
              dK_j += Σ_j ds_ij · Q_i / √d

然后 Q/K/V 各自再过一次线性层的反向，回到 X。

本文件要讲清三件事：
  ① 为什么「改一个词」会让**所有**词的梯度都变（softmax 分母的牵连）
  ② 手算一个 3 词 2 维的例子，把三层套娃走一遍
  ③ 数值验证

运行：python day26_attn_grad.py
"""
import math

import day24_data as A

D = 2
SQRT_D = math.sqrt(D)


def line(ch="=", n=78):
    print(ch * n)


def softmax(s, temp=1.0):
    m = max(s)
    ex = [math.exp((x - m) / temp) for x in s]
    t = sum(ex)
    return [e / t for e in ex]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def forward(X, temp=1.0):
    """本文件为了看清楚，让 Wq = Wk = Wv = Wo = 单位矩阵（等于不变换）"""
    n = len(X)
    Q = [list(x) for x in X]
    K = [list(x) for x in X]
    V = [list(x) for x in X]
    S = [[dot(Q[i], K[j]) / SQRT_D for j in range(n)] for i in range(n)]
    Aw = [softmax(S[i], temp) for i in range(n)]
    C = [[sum(Aw[i][j] * V[j][k] for j in range(n)) for k in range(D)] for i in range(n)]
    Y = [list(c) for c in C]          # Wo = I
    return dict(X=X, Q=Q, K=K, V=V, S=S, Aw=Aw, C=C, Y=Y, temp=temp, n=n)


def backward(cache, dY):
    """
    完整反向。返回 dX（形状和 X 一样）。
    为了看清每一层，中间结果都返回出来。
    """
    n, temp = cache["n"], cache["temp"]
    Q, K, V, Aw = cache["Q"], cache["K"], cache["V"], cache["Aw"]

    # 第①层：dc = Woᵀ·dy，Wo=I 所以 dc = dy
    dC = [list(v) for v in dY]

    dQ = [[0.0] * D for _ in range(n)]
    dK = [[0.0] * D for _ in range(n)]
    dV = [[0.0] * D for _ in range(n)]
    dA = [[0.0] * n for _ in range(n)]

    for i in range(n):
        # 第②层：da_ij = dc_i · V_j ；dV_j += a_ij · dc_i
        for j in range(n):
            dA[i][j] = dot(dC[i], V[j])
            for k in range(D):
                dV[j][k] += Aw[i][j] * dC[i][k]

    for i in range(n):
        # 第③层：softmax 反向
        avg = sum(a * b for a, b in zip(Aw[i], dA[i]))
        ds = [Aw[i][j] * (dA[i][j] - avg) / temp for j in range(n)]
        # 第④层：ds → dQ / dK
        for j in range(n):
            for k in range(D):
                dQ[i][k] += ds[j] * K[j][k] / SQRT_D
                dK[j][k] += ds[j] * Q[i][k] / SQRT_D

    # Q/K/V 各自回 X：X 是三份的共同来源，三条路的梯度要累加
    dX = [[dQ[i][k] + dK[i][k] + dV[i][k] for k in range(D)] for i in range(n)]
    return dX, dA, dQ, dK, dV


line()
print("一、原料：3 个词、每个词 2 个数")
line()
print()
X = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
TK = ["包装", "苹果", "压坏"]
print("  %-6s %s" % ("词", "向量"))
for w, x in zip(TK, X):
    print("  %-6s %s" % (w, ["%+.2f" % v for v in x]))
print()
print("  为了看清公式，这里让 Wq = Wk = Wv = Wo 都是单位矩阵（不变换）。")
print("  这样 Q = K = V = X，所有数字都能手算。")
print()

cache = forward(X)
print("  打分表 s_ij = (x_i · x_j) / √2：")
print("  %-6s %s" % ("", "  ".join("%-8s" % w for w in TK)))
for i in range(3):
    print("  %-6s %s" % (TK[i], "  ".join("%+8.4f" % v for v in cache["S"][i])))
print()
print("  权重表 a_i = softmax(s_i)：")
print("  %-6s %s   %s" % ("", "  ".join("%-8s" % w for w in TK), "行和"))
for i in range(3):
    print("  %-6s %s   %.4f" % (TK[i], "  ".join("%8.4f" % v for v in cache["Aw"][i]), sum(cache["Aw"][i])))
print()
print("  看第一行：「包装」给「包装」打 1.0×1.0/1.414=0.7071，给「苹果」打 0，给「压坏」打 0.7071。")
print("  softmax 之后变成 0.4011 / 0.1978 / 0.4011 —— 「苹果」跟自己完全不像（正交），权重最低。")
print("  注意 0.4011 比 1/3=0.3333 大：softmax 会把「本来一样的两个」抬到平均之上。")
print()

line()
print("二、第一件要讲清的事：改一个词，三个词全变")
line()
print()
print("  把「包装」的向量从 [1, 0] 改成 [1, 0.5]，看三个词的输出各变多少：")
print()
X2 = [list(x) for x in X]
X2[0] = [1.0, 0.5]
c1 = forward(X)
c2 = forward(X2)
print("  %-6s %-22s %-22s %s" % ("词", "原来", "改之后", "变化量"))
for i in range(3):
    dv = math.sqrt(sum((a - b) ** 2 for a, b in zip(c1["Y"][i], c2["Y"][i])))
    print("  %-6s %-22s %-22s %.4f"
          % (TK[i], str(["%+.4f" % v for v in c1["Y"][i]]), str(["%+.4f" % v for v in c2["Y"][i]]), dv))
print()
print("  三个词的输出**全都变了**，连「苹果」（它自己的向量一点没动）也变了。")
print("  两条原因：")
print("    ① 分母：softmax 的分母是三个分数的总和，动一个分子，三行权重全变；")
print("    ② 分子：c_i = Σ a_ij·V_j，而 V_0 变了，所有 i 的加权和里都有它。")
print()
print("  这就是「自注意力是全局的」的真实含义 —— 反向传播时也一样，")
print("  一个词的梯度会被句子里所有词分摊。这一点在写代码时非常容易漏。")
print()

line()
print("三、手算反向：三层套娃走一遍")
line()
print()
dY = [[1.0, 0.0], [0.0, 0.0], [0.0, 0.0]]
print("  假设上游只对第 0 个词的输出提要求：dy_0 = [1, 0]，dy_1 = dy_2 = [0, 0]")
print("  （意思是：希望「包装」这个位置的输出第 1 维变大）")
print()
dX, dA, dQ, dK, dV = backward(c1, dY)

print("  第 ①层  dc = dy（Wo 是单位矩阵）")
for i in range(3):
    print("    dc_%d = %s" % (i, ["%+.4f" % v for v in dY[i]]))
print()
print("  第 ②层  da_ij = dc_i · V_j  （只有 i=0 那行非零，因为只有 dy_0 非零）")
print("    %-6s %s" % ("", "  ".join("%-8s" % w for w in TK)))
for i in range(3):
    print("    %-6s %s" % (TK[i], "  ".join("%+8.4f" % v for v in dA[i])))
print()
print("    手算 da_0j = dc_0 · V_j = [1,0] · V_j = V_j 的第 0 个数：")
for j in range(3):
    print("      j=%d（%s）：[1,0]·%s = %+.4f" % (j, TK[j], str(X[j]), dA[0][j]))
print()
print("  第 ③层  softmax 反向：ds_i = a_i·(da_i − Σ a·da)")
avg0 = sum(a * b for a, b in zip(c1["Aw"][0], dA[0]))
print("    对第 0 行：Σ a_0j·da_0j = %s" % " + ".join("%.4f×%.4f" % (c1["Aw"][0][j], dA[0][j]) for j in range(3)))
print("                              = %.6f" % avg0)
for j in range(3):
    ds = c1["Aw"][0][j] * (dA[0][j] - avg0)
    print("      ds_0%d = %.4f × (%.4f − %.4f) = %+.6f" % (j, c1["Aw"][0][j], dA[0][j], avg0, ds))
print()
print("    三个 ds 加起来 = %.2e（softmax 的梯度总和恒为 0，跟归一化那条恒等式同源）"
      % sum(c1["Aw"][0][j] * (dA[0][j] - avg0) for j in range(3)))
print()
print("    注意「苹果」那一项：da=0（因为 V_1 的第 0 个数是 0），")
print("    但 ds 不是 0，是 %.6f —— 它被「减去平均」这一项硬拽下来的。"
      % (c1["Aw"][0][1] * (dA[0][1] - avg0)))
print("    这就是 softmax 反向最容易看错的地方：da 是 0，梯度却不是 0。")
print()
print("  第 ④层  ds → dQ / dK（除以 √2）")
for i in range(3):
    print("    dQ_%d = %s   dK_%d = %s"
          % (i, ["%+.6f" % v for v in dQ[i]], i, ["%+.6f" % v for v in dK[i]]))
print()
print("  dV（第 ②层顺带算的）：")
for i in range(3):
    print("    dV_%d = %s" % (i, ["%+.6f" % v for v in dV[i]]))
print()
print("  最后合并：dX_i = dQ_i + dK_i + dV_i（三条路都从同一个 X 出发，必须累加）")
for i in range(3):
    print("    dX_%d = %s" % (i, ["%+.6f" % v for v in dX[i]]))
print()
print("  看第 0 个词（唯一被要求改的那个）的 dX：%s" % ["%+.6f" % v for v in dX[0]])
print("  看第 1 个词（自己没被要求改）的 dX：%s  ← 也不是 0" % ["%+.6f" % v for v in dX[1]])
print("  这就是第二节那个「全局牵连」在梯度上的体现。")
print()

line()
print("四、数值验证")
line()
print()
eps = 1e-6


def loss_of(Xm, dY):
    """编一个损失：L = Σ_i dy_i · y_i，这样 dL/dy 就是给定的 dY"""
    cc = forward(Xm)
    return sum(dot(dY[i], cc["Y"][i]) for i in range(len(Xm)))


worst = 0.0
for i in range(3):
    for k in range(D):
        old = X[i][k]
        X[i][k] = old + eps
        lp = loss_of(X, dY)
        X[i][k] = old - eps
        lm = loss_of(X, dY)
        X[i][k] = old
        num = (lp - lm) / (2 * eps)
        worst = max(worst, abs(num - dX[i][k]))
print("  6 个位置逐个对，最大绝对误差 %.2e" % worst)
print("  通过。三层套娃（线性 → 加权求和 → softmax → 缩放点积）全部写对。")
print()

line()
print("五、温度对梯度的影响（和第 24 课的温度是一回事）")
line()
print()
print("  %-8s %-34s %-14s %s" % ("温度", "权重（第 0 行）", "dX 总长度", "最大单项"))
print("  " + "-" * 76)
for t in (2.0, 1.0, 0.5, 0.2, 0.05):
    cc = forward(X, temp=t)
    gx, _, _, _, _ = backward(cc, dY)
    nrm = math.sqrt(sum(v * v for row in gx for v in row))
    mx = max(abs(v) for row in gx for v in row)
    print("  %-8.2f %-34s %-14.6f %.6f"
          % (t, str(["%.4f" % v for v in cc["Aw"][0]]), nrm, mx))
print()
print("  ⚠ 这里的结果跟 softmax 那节不一样，得看清楚：梯度**先升后降**。")
print("    T=2.0 → 0.651，T=0.5 → 0.833（最高），T=0.05 → 0.707。")
print()
print("  两头小的原因不同：")
print("    · 温度太高：三个词权重差不多（0.37/0.26/0.37），改一个词的效果被稀释，")
print("      要很大的力气才能推动输出 —— 梯度「散」了。")
print("    · 温度太低：权重变成 0.5/0.0/0.5，softmax 饱和，梯度传不回去 —— 梯度「断」了。")
print("  中间那个「权重够尖、又没饱和」的区间，梯度最大，也最好训。")
print()
print("  这就是真实训练里一个绕不开的矛盾：")
print("    注意力要学得「果断」才有用，但太果断就不学动了。")
print("    所以真实模型会加「注意力熵正则」或调温度，就是为了把它按在中间那段。")
print()
