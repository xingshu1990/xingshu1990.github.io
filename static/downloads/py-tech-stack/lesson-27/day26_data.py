# -*- coding: utf-8 -*-
"""
day26_data.py —— 第 26 课的公共底座：给整个 Transformer block 补上「反向传播」

第 25 课留下的最大缺口，写在这里：

    一个 block 有 3152 个参数，全是 random.gauss 随机摇出来的，一个都没学过。
    我们只在它后面接了个 34 个参数的分类头，训了那 34 个。
    所以准确率 27/40，还不如第 24 课那个 32/40 的简单做法。

本课要干的事只有一件：**让那 3152 个参数也学会。**

要学就得知道「往哪边改」。这件事叫反向传播（backpropagation），
大白话就是「追究责任」：

    考试考砸了（损失大）
      → 是最后那层判错的，它先改
      → 它改多少，取决于它上一层给了它什么数（链式法则）
      → 一层一层往回追，每一层都问同一个问题：
         「我上面传给我的数，如果动一点点，最终损失会动多少？」
      → 这个「动多少」就是梯度，参数往梯度的反方向挪一小步。

本文件的结构（和真实框架一个套路）：
  ① make_params   造参数（block 3152 个 + 分类头 34 个 = 3186 个）
  ② _block_forward   一个 block 的正向，把中间结果全存下来
  ③ _block_backward  一个 block 的反向：给我「输出该怎么变」，还你「输入该怎么变」
  ④ forward / backward   把它们串成 layers 层，加池化和分类头
  ⑤ train          训练：forward → backward → 挪一步
  ⑥ predict / evaluate / loo   评估

为什么要拆成「一个 block」的 forward / backward？
  因为反向传播天生是**按层倒着走**的。拆开之后，摞 4 层就只是 for 循环 4 次，
  第 25 课那个「堆深了梯度会消失」的实验才能真的做出来。

纯标准库。没有 numpy，没有 torch，没有 autograd。
所有矩阵都是一层 list 套 list，所有求导都是手写的 for 循环。

运行：python day26_data.py   （体检：参数量 + 一次前向反向的梯度范数）
"""
import math
import random

import day24_data as A            # 词向量、分词、softmax、余弦
import day25_data as T            # 第 25 课的 block 零件（前向版）

DIM = T.DIM                       # 16
D_FF = T.D_FF                     # 64
SQRT_DIM = T.SQRT_DIM             # 4.0
SEED = 20261214

_CACHE = {}


# ============================================================
# ① 参数：block 的 8 个矩阵/偏置 + 分类头的 2 个
# ============================================================
def make_params(seed=SEED):
    """
    直接复用第 25 课的 make_params（Wq/Wk/Wv/Wo/W1/b1/W2/b2），
    再补一个分类头：
        Wc  2×16   两个类别各一行权重
        bc  2      两个偏置

    总共 3152 + 34 = 3186 个可训练的数。
    对比一下：我们只有 40 条语料。参数是样本的 80 倍 —— 这个比例后面会反复提。
    """
    P = T.make_params(seed)
    rng = random.Random(seed + 1)
    P["Wc"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(2)]
    P["bc"] = [0.0, 0.0]
    return P


def count_all(P):
    """数一数总共多少个可训练参数"""
    n = T.count_params(P)
    n += len(P["Wc"]) * len(P["Wc"][0]) + len(P["bc"])
    return n


def zero_grads(P):
    """造一个和 P 同形状、全是 0 的梯度包。所有梯度都在它上面累加"""
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2", "Wc")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["bc"] = [0.0] * len(P["bc"])
    return G


# ============================================================
# ② 一个 block 的正向
# ============================================================
def _block_forward(X, P, use_pe=False, alpha=1.0, temp=1.0, use_res=True, use_ln=True):
    """
    一个 Transformer block 的完整流水线（Post-LN 写法，和第 25 课一致）：

        X0 = X + 位置编码
        Y  = 自注意力(X0)
        Z1 = X0 + Y            ← 残差
        Z1n= LayerNorm(Z1)
        F  = ReLU(Z1n·W1+b1)·W2+b2
        Z2 = Z1n + F           ← 又一次残差
        Z2n= LayerNorm(Z2)
        输出 Z2n

    和第 25 课唯一的区别：**每一步的中间结果都留下来**。
    反向传播必须回头查这些数（比如 ReLU 要查「原来是正还是负」，
    归一化要查「归一化之后的 y 长什么样」）。不留就得重算一遍。
    """
    n, d = len(X), DIM

    X0 = T.add_pe(X, alpha) if use_pe else [list(x) for x in X]

    Q = [T.matvec(P["Wq"], x) for x in X0]
    K = [T.matvec(P["Wk"], x) for x in X0]
    V = [T.matvec(P["Wv"], x) for x in X0]
    S = [[A.dot(Q[i], K[j]) / SQRT_DIM for j in range(n)] for i in range(n)]
    Aw = [A.softmax(S[i], temp) for i in range(n)]
    C = [[sum(Aw[i][j] * V[j][k] for j in range(n)) for k in range(d)] for i in range(n)]
    Y = [T.matvec(P["Wo"], c) for c in C]

    Z1 = [[a + b for a, b in zip(x0, yv)] for x0, yv in zip(X0, Y)] if use_res else [list(y) for y in Y]
    Z1n = [T.layernorm(z) for z in Z1] if use_ln else [list(z) for z in Z1]

    Hp = [[h + b for h, b in zip(T.matvec(P["W1"], z), P["b1"])] for z in Z1n]
    H = [[x if x > 0.0 else 0.0 for x in hp] for hp in Hp]
    F = [[h + b for h, b in zip(T.matvec(P["W2"], hh), P["b2"])] for hh in H]

    Z2 = [[z + f for z, f in zip(z1, fv)] for z1, fv in zip(Z1n, F)] if use_res else [list(f) for f in F]
    Z2n = [T.layernorm(z) for z in Z2] if use_ln else [list(z) for z in Z2]

    return Z2n, dict(n=n, d=d, temp=temp, use_res=use_res, use_ln=use_ln,
                     X0=X0, Q=Q, K=K, V=V, Aw=Aw, C=C, Y=Y,
                     Z1=Z1, Z1n=Z1n, Hp=Hp, H=H, F=F, Z2=Z2, Z2n=Z2n)


# ============================================================
# ③ 一个 block 的反向
# ============================================================
def _ln_backward(v, dy, eps=1e-5):
    """
    层归一化的反向。这是整个 block 里最难求导的一步，公式背下来就行：

        y_i = (x_i − m) / sd

    对 x_j 求导，会牵动三处：x_j 自己、平均 m、标准差 sd。
    把三处合起来，标准结果是：

        dx_j = (1/sd) · [ dy_j − 平均(dy) − y_j · 平均(dy·y) ]

    三个括号项各有含义（这三句是本节的重点）：
      · dy_j            —— 「我自己该往哪动」
      · − 平均(dy)      —— 扣掉整体平移：归一化后平均恒为 0，整体挪动是白挪的
      · − y_j·平均(dy·y)—— 扣掉整体缩放：归一化后标准差恒为 1，整体放大也是白放大

    换句话说：归一化把「平移」和「缩放」这两个方向上的梯度**主动掐掉了**，
    只留下「形状」方向。所以它既能稳住训练，也会损失一点表达力
    （这就是为什么真实模型要加可学习的 gamma / beta 把这两条路还回去）。

    详细推导与实测见 day26_ln_grad.py。
    """
    n = len(v)
    m = sum(v) / n
    var = sum((x - m) ** 2 for x in v) / n
    sd = math.sqrt(var + eps)
    y = [(x - m) / sd for x in v]
    mdy = sum(dy) / n
    mdyy = sum(a * b for a, b in zip(dy, y)) / n
    return [(dy[i] - mdy - y[i] * mdyy) / sd for i in range(n)]


def _outer(u, v):
    """外积：u（长度 m）× v（长度 n）→ m×n 矩阵。线性层求 dW 就是这一步"""
    return [[a * b for b in v] for a in u]


def _softmax_backward(a, da, temp=1.0):
    """
    softmax 的反向。这是全套求导里第二难的一步（仅次于归一化）。

    正向：a_i = exp(s_i/T) / Σ_j exp(s_j/T)
    因为分母里有**所有** s，所以动一个 s_i，会把所有 a 都带歪一点。
    把这条「相互牵连」算清楚，结果是：

        ds_i = a_i · ( da_i − Σ_j a_j·da_j ) / T

    括号里那项 Σ a_j·da_j 是「加权平均的上游梯度」，
    它的意思是：softmax 输出的总和恒为 1，所以「所有 a 一起变大」这件事
    在数学上不可能发生，那部分梯度必须扣掉（跟归一化扣平移是同一个道理）。

    温度在分母上，所以导数要乘 1/T。
    详细推导与实测见 day26_softmax_grad.py。
    """
    avg = sum(x * y for x, y in zip(a, da))
    return [a[i] * (da[i] - avg) / temp for i in range(len(a))]


def _add_mat(G, dG):
    """把 dG 累加进 G（原地）。梯度必须「累加」不能「覆盖」—— 一个参数会被多处用到"""
    for i in range(len(G)):
        row, drow = G[i], dG[i]
        for j in range(len(row)):
            row[j] += drow[j]


def _block_backward(bc, P, dZ2n, G):
    """
    一个 block 的反向：给「输出 Z2n 该怎么变」，还「输入 X 该怎么变」，
    同时把 6 个矩阵和 2 个偏置的梯度累加进 G。

    追究顺序（和正向正好相反）：
        归一化② → 残差② → 前馈 → 归一化① → 残差① → 自注意力 → 回到 X
    """
    n, d, temp = bc["n"], bc["d"], bc["temp"]
    X0, Q, K, V, Aw, C = bc["X0"], bc["Q"], bc["K"], bc["V"], bc["Aw"], bc["C"]
    Z1n, Hp, H, F, Z2 = bc["Z1n"], bc["Hp"], bc["H"], bc["F"], bc["Z2"]

    # ---------- 归一化② ----------
    dZ2 = [_ln_backward(Z2[i], dZ2n[i]) for i in range(n)] if bc["use_ln"] else [list(v) for v in dZ2n]

    # ---------- 残差②：Z2 = Z1n + F，梯度一分为二，各抄一份 ----------
    # 这就是残差为什么能让深网络训得动：梯度有一条「高速公路」直接通到前面，
    # 不用穿过前馈那两层，永远不会被乘成 0。
    if bc["use_res"]:
        dZ1n = [list(v) for v in dZ2]
        dF = [list(v) for v in dZ2]
    else:
        dZ1n = [[0.0] * d for _ in range(n)]     # 没有残差，前馈这条路是唯一的路
        dF = [list(v) for v in dZ2]

    # ---------- 前馈 ----------
    for i in range(n):
        nf, nh = len(F[i]), len(H[i])                 # 16 和 64，千万别搞反
        for k in range(nf):
            G["b2"][k] += dF[i][k]
            for j in range(nh):
                G["W2"][k][j] += dF[i][k] * H[i][j]
        dH = [sum(P["W2"][k][j] * dF[i][k] for k in range(nf)) for j in range(nh)]
        dHp = [dH[k] if Hp[i][k] > 0.0 else 0.0 for k in range(nh)]   # ReLU：正数才回传
        for k in range(nh):
            G["b1"][k] += dHp[k]
            for j in range(d):
                G["W1"][k][j] += dHp[k] * Z1n[i][j]
        dz = [sum(P["W1"][k][j] * dHp[k] for k in range(nh)) for j in range(d)]
        for j in range(d):
            dZ1n[i][j] += dz[j]          # 累加：Z1n 同时被残差和前馈两条路用到

    # ---------- 归一化① ----------
    dZ1 = [_ln_backward(bc["Z1"][i], dZ1n[i]) for i in range(n)] if bc["use_ln"] else [list(v) for v in dZ1n]

    # ---------- 残差①：Z1 = X0 + Y ----------
    if bc["use_res"]:
        dX0 = [list(v) for v in dZ1]
        dY = [list(v) for v in dZ1]
    else:
        dX0 = [[0.0] * d for _ in range(n)]
        dY = [list(v) for v in dZ1]

    # ---------- 注意力 ----------
    dC = [None] * n
    for i in range(n):
        _add_mat(G["Wo"], _outer(dY[i], C[i]))       # dWo = dY ⊗ C
        dC[i] = [sum(P["Wo"][o][k] * dY[i][o] for o in range(d)) for k in range(d)]

    dQ = [[0.0] * d for _ in range(n)]
    dK = [[0.0] * d for _ in range(n)]
    dV = [[0.0] * d for _ in range(n)]

    for i in range(n):
        da = [A.dot(dC[i], V[j]) for j in range(n)]        # da_ij = dc_i · V_j
        for j in range(n):
            for k in range(d):
                dV[j][k] += Aw[i][j] * dC[i][k]            # dV_j += a_ij·dc_i
        ds = _softmax_backward(Aw[i], da, temp)
        for j in range(n):
            for k in range(d):
                dQ[i][k] += ds[j] * K[j][k] / SQRT_DIM     # s_ij = q_i·k_j/√d
                dK[j][k] += ds[j] * Q[i][k] / SQRT_DIM

    for i in range(n):
        _add_mat(G["Wq"], _outer(dQ[i], X0[i]))
        _add_mat(G["Wk"], _outer(dK[i], X0[i]))
        _add_mat(G["Wv"], _outer(dV[i], X0[i]))
        for j in range(d):
            s = 0.0
            for k in range(d):
                s += P["Wq"][k][j] * dQ[i][k] + P["Wk"][k][j] * dK[i][k] + P["Wv"][k][j] * dV[i][k]
            dX0[i][j] += s

    return dX0       # 位置编码是固定公式、没有参数，梯度到 X0 就结束了


# ============================================================
# ④ 串成多层 + 池化 + 分类头
# ============================================================
def forward(X, P, y=None, layers=1, use_pe=True, alpha=1.0, temp=1.0,
            use_res=True, use_ln=True):
    """
    一句话（若干词向量）走完 layers 个 block，再平均收口，再过分类头。

    layers=1 就是第 25 课那一个 block；layers=4 就是摞四层（参数共享，只为观察现象）。
    y 传了标签（0=好评 1=差评）就顺带算损失。
    """
    n, d = len(X), DIM
    blocks = []
    for li in range(layers):
        X, bc = _block_forward(X, P, use_pe=(use_pe and li == 0), alpha=alpha,
                               temp=temp, use_res=use_res, use_ln=use_ln)
        blocks.append(bc)

    sent = [sum(z[k] for z in X) / n for k in range(d)]
    logits = [A.dot(P["Wc"][c], sent) + P["bc"][c] for c in range(2)]
    p = A.softmax(logits, 1.0)

    loss = None
    if y is not None:
        loss = -math.log(max(p[y], 1e-12))     # 交叉熵：正确类概率越低，罚得越重

    return p, loss, dict(n=n, d=d, blocks=blocks, sent=sent, p=p, y=y, layers=layers)


def _head_backward(cache, P):
    """
    损失 → 分类头 → 平均收口，返回 (梯度包, 句向量上的梯度 dX)。
    这一段和 block 无关，所以单独拎出来。
    """
    n, d, p, y, sent = cache["n"], cache["d"], cache["p"], cache["y"], cache["sent"]
    G = zero_grads(P)

    # ---------- 第 1 步：交叉熵 + softmax 的梯度 = p − y ----------
    # 这个结论漂亮到不像话：算了一大堆 exp、log，最后梯度就是「预测概率减真实标签」。
    # 推导见 day26_softmax_grad.py（那里手推 + 数值验证）。
    dlogits = [p[c] - (1.0 if c == y else 0.0) for c in range(2)]

    # ---------- 第 2 步：分类头 ----------
    for c in range(2):
        G["bc"][c] += dlogits[c]
        for k in range(d):
            G["Wc"][c][k] += dlogits[c] * sent[k]
    dsent = [sum(P["Wc"][c][k] * dlogits[c] for c in range(2)) for k in range(d)]

    # ---------- 第 3 步：平均收口（平均的反向就是「每人分 1/n」）----------
    dX = [[dsent[k] / n for k in range(d)] for _ in range(n)]
    return G, dX


def backward(cache, P):
    """
    从损失出发，一路往回追，返回一个和 P 同形状的梯度字典。

    追究顺序：
        损失 → softmax → 分类头 → 平均收口 → [block L] → [block L-1] → … → [block 1]
    """
    G, dX = _head_backward(cache, P)
    for bc in reversed(cache["blocks"]):
        dX = _block_backward(bc, P, dX, G)
    return G


def backward_layers(cache, P):
    """
    每一层的梯度**分开**算，返回 [第 1 层的梯度包, 第 2 层, …, 第 L 层]。

    参数是共享的，所以这些梯度不会加在一起 —— 这样才看得出
    「梯度从最后一层传到第一层，还剩多少」（第 25 课那个 202 万倍的实验，本课用真梯度重做）。
    """
    _, dX = _head_backward(cache, P)
    outs = []
    for bc in reversed(cache["blocks"]):
        G = zero_grads(P)
        dX = _block_backward(bc, P, dX, G)
        outs.append(G)
    return list(reversed(outs))


# ============================================================
# ⑤ 训练
# ============================================================
def grad_norm(G):
    """把整个梯度包当成一根大向量，算它的长度"""
    total = 0.0
    for g in G.values():
        if isinstance(g[0], list):
            for row in g:
                total += sum(x * x for x in row)
        else:
            total += sum(x * x for x in g)
    return math.sqrt(total)


def clip_by_norm(G, max_norm):
    """
    梯度裁剪：长度超过 max_norm 就整体按比例缩回去。

    为什么需要？自注意力里有 softmax、归一化里有除法，偶尔会冒出特别大的梯度。
    一步迈太大，参数直接跑到天边，损失变 nan，再也回不来（叫梯度爆炸）。
    裁剪不改变方向，只限制步长 —— 相当于「方向照走，步幅封顶」。
    """
    nrm = grad_norm(G)
    if nrm <= max_norm or nrm == 0.0:
        return 1.0
    sc = max_norm / nrm
    for g in G.values():
        if isinstance(g[0], list):
            for row in g:
                for i in range(len(row)):
                    row[i] *= sc
        else:
            for i in range(len(g)):
                g[i] *= sc
    return sc


BLOCK_KEYS = ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2")
HEAD_KEYS = ("Wc", "bc")


def sgd_step(P, G, lr, keys=None):
    """
    参数 = 参数 − 学习率 × 梯度。整个深度学习就这一行。

    keys 指定「这一轮动哪些参数」：
      keys=None       全动（本课的正题）
      keys=HEAD_KEYS  只动分类头（等于第 25 课的做法，用来做对照）
    """
    for k in (keys if keys is not None else G.keys()):
        g = G[k]
        if isinstance(g[0], list):
            for i in range(len(g)):
                row, prow = g[i], P[k][i]
                for j in range(len(row)):
                    prow[j] -= lr * row[j]
        else:
            for i in range(len(g)):
                P[k][i] -= lr * g[i]


def train(rows, space, epochs=60, lr=0.05, seed=SEED, layers=1, use_pe=True,
          temp=1.0, use_res=True, use_ln=True, max_norm=5.0, verbose=False,
          shuffle=True, trainable="all", batch="sgd"):
    """
    训练。

    batch="sgd"  ：一条样本更新一次（随机梯度下降，快，但有随机性）
    batch="full" ：一轮把所有样本的梯度加起来，更新一次（全批量，慢一点，但**完全确定**）
                   做「语料条数 → 准确率」曲线时必须用它，否则随机性会淹没趋势。

    trainable：
      "all"   —— 3186 个参数全训（本课正题）
      "head"  —— 只训分类头那 34 个（第 25 课的做法，做对照用）

    返回 (P, 历史损失列表)
    """
    P = make_params(seed)
    keys = None if trainable == "all" else HEAD_KEYS
    hist = []
    rng = random.Random(seed + 7)
    idx = list(range(len(rows)))
    for ep in range(epochs):
        if shuffle and batch == "sgd":
            rng.shuffle(idx)
        if batch == "full":
            Gacc = zero_grads(P)
            tot, cnt = 0.0, 0
            for i in idx:
                num, text, lab = rows[i]
                toks = A.tokens_of(text, space)
                if not toks:
                    continue
                X = [space[w] for w in toks]
                y = 0 if lab == "好评" else 1
                _, loss, cache = forward(X, P, y, layers=layers, use_pe=use_pe,
                                         temp=temp, use_res=use_res, use_ln=use_ln)
                G = backward(cache, P)
                for k in Gacc:
                    if isinstance(Gacc[k][0], list):
                        for a in range(len(Gacc[k])):
                            for b in range(len(Gacc[k][a])):
                                Gacc[k][a][b] += G[k][a][b]
                    else:
                        for a in range(len(Gacc[k])):
                            Gacc[k][a] += G[k][a]
                tot += loss
                cnt += 1
            if cnt:
                for k in Gacc:
                    if isinstance(Gacc[k][0], list):
                        for a in range(len(Gacc[k])):
                            for b in range(len(Gacc[k][a])):
                                Gacc[k][a][b] /= cnt
                    else:
                        for a in range(len(Gacc[k])):
                            Gacc[k][a] /= cnt
                clip_by_norm(Gacc, max_norm)
                sgd_step(P, Gacc, lr, keys)
                tot /= cnt
            hist.append(tot)
            if verbose and (ep % 10 == 0 or ep == epochs - 1):
                print("    第 %3d 轮  平均损失 %.4f" % (ep + 1, hist[-1]))
            continue
        tot = 0.0
        for i in idx:
            num, text, lab = rows[i]
            toks = A.tokens_of(text, space)
            if not toks:
                continue                      # 一个词都不认识的句子，跳过（不贡献梯度）
            X = [space[w] for w in toks]
            y = 0 if lab == "好评" else 1
            _, loss, cache = forward(X, P, y, layers=layers, use_pe=use_pe,
                                     temp=temp, use_res=use_res, use_ln=use_ln)
            G = backward(cache, P)
            clip_by_norm(G, max_norm)
            sgd_step(P, G, lr, keys)
            tot += loss
        hist.append(tot / max(1, len(rows)))
        if verbose and (ep % 10 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f" % (ep + 1, hist[-1]))
    return P, hist


# ============================================================
# ⑥ 预测与评估
# ============================================================
def encode(text, space, P, layers=1, use_pe=True, temp=1.0):
    """一句话 → 16 维句向量（走完 block 再平均）。认不出词返回 None"""
    toks = A.tokens_of(text, space)
    if not toks:
        return None
    X = [space[w] for w in toks]
    _, _, cache = forward(X, P, None, layers=layers, use_pe=use_pe, temp=temp)
    return cache["sent"]


def predict(text, space, P, layers=1, use_pe=True, temp=1.0):
    """返回 (预测标签, 好评概率, 差评概率)。认不出词 → 退化成先验（判好评）"""
    toks = A.tokens_of(text, space)
    if not toks:
        return "好评", 0.5, 0.5
    X = [space[w] for w in toks]
    p, _, _ = forward(X, P, None, layers=layers, use_pe=use_pe, temp=temp)
    return ("好评" if p[0] >= p[1] else "差评"), p[0], p[1]


def evaluate(P, rows, space, layers=1, use_pe=True, temp=1.0):
    """一批样本上的准确率 + 判错明细"""
    ok, bad = 0, []
    for num, text, lab in rows:
        pred = predict(text, space, P, layers, use_pe, temp)[0]
        ok += pred == lab
        if pred != lab:
            bad.append((num, lab, pred))
    return ok, bad


def loo(rows, space, epochs=60, lr=0.05, layers=1, use_pe=True, temp=1.0, seed=SEED,
        trainable="all", use_ln=True, use_res=True):
    """
    留一法：40 条轮流当测试，其余 39 条重新训一遍。
    注意：这里每一折都要**重新训练**（参数真的在变），所以是 40 次完整训练，
    比第 25 课的留一法慢几十倍 —— 这是「让参数学起来」的代价。
    """
    ok = 0
    bad = []
    for i, r in enumerate(rows):
        tr = [x for j, x in enumerate(rows) if j != i]
        P, _ = train(tr, space, epochs=epochs, lr=lr, seed=seed, layers=layers,
                     use_pe=use_pe, temp=temp, trainable=trainable,
                     use_ln=use_ln, use_res=use_res)
        pred = predict(r[1], space, P, layers, use_pe, temp)[0]
        ok += pred == r[2]
        if pred != r[2]:
            bad.append((r[0], r[2], pred))
    return ok, bad


def rows():
    return A.rows()


def split(rs=None):
    return A.split(rs or rows())


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space, vocab, cnt = A.load_space()
    rs = rows()
    tr, te = split(rs)
    P = make_params()

    print("参数：block %d 个 + 分类头 %d 个 = %d 个"
          % (T.count_params(P), 2 * DIM + 2, count_all(P)))
    print("语料：%d 条（训练 %d / 测试 %d）" % (len(rs), len(tr), len(te)))
    print("参数 / 训练样本 = %.1f 倍  ← 这个比例是后面所有结论的根" % (count_all(P) / len(tr)))
    print()

    S = "包装结实，苹果一个没压坏，放心"
    toks = A.tokens_of(S, space)
    X = [space[w] for w in toks]
    print("一句话：%s" % S)
    print("分词：%s" % " / ".join(toks))
    p, loss, cache = forward(X, P, 0)
    print("前向：好评概率 %.6f，损失 %.6f" % (p[0], loss))
    G = backward(cache, P)
    print("反向：梯度总长度 %.6f" % grad_norm(G))
    print("      分类头 bc 的梯度 %s" % ["%+.6f" % x for x in G["bc"]])
    print()
    print("梯度检查（手写反向 vs 数值微分）请跑：python day26_grad_check.py")
