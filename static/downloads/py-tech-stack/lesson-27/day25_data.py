# -*- coding: utf-8 -*-
"""
day25_data.py —— 第 25 课的公共底座（Transformer 骨架的零件仓）

第 24 课我们把「注意力」拆开看清楚了：
    打分 → 归一化（softmax）→ 加权求和
并且验证了一件事：句子里哪个词重要，全看问题向量 q 怎么问。
q 全是 0，注意力就退化成平均（准确率 26/40，和平均池化一模一样）。

但第 24 课的注意力是「残缺」的，缺三样东西，本课一样一样补上：

  ① 位置编码（positional encoding）
     第 24 课的做法：一句话里所有词共用一个 q，权重加起来等于 1，然后加权平均。
     加权平均对顺序完全不敏感 —— 「苹果压坏」和「压坏苹果」算出来一模一样。
     补法：给每个词向量加上一个「座位号」，让第 1 个词和第 3 个词长得不一样。

  ② 残差连接 + 归一化（residual + layer norm）
     一层都勉强，还想堆 12 层？残差的意思是「新算出来的东西，加回原来的自己」，
     学不好至少不会更差；归一化是把每层输入拉回同一个尺度，别让数字越滚越大。

  ③ 前馈网络（feed forward network）
     注意力管「词和词之间怎么传话」，前馈管「每个词自己怎么变个样」。
     它是一层 16 → 64 → 16 的小网络，夹一个 ReLU。

把这三样 + 注意力拼起来，就是一个 Transformer block。
本文件就是这些零件的实现，全部纯标准库（没有 numpy、没有 torch）。

运行：python day25_data.py   （体检打印，不写文件）
"""
import math
import random

import day24_data as A            # 第 24 课：词向量、分词、q、softmax、余弦

DIM = A.DIM                      # 16，第 23 课定下的词向量维度，本课不改
D_FF = 4 * DIM                   # 64，前馈层中间那层的宽度（Transformer 论文的惯例：4 倍）
SQRT_DIM = math.sqrt(DIM)        # 4.0
SEED = 20261213                  # 固定随机种子：每次跑出来的随机权重都一样，数字才可复现

_CACHE = {}


# ============================================================
# 零件 1：位置编码
# ============================================================
def pe_table(max_len, dim=DIM, base=10000.0):
    """
    造一张「座位号表」：第 pos 个座位 → 一串 dim 个数。

    公式（Transformer 论文原文，一字不改）：
        PE[pos][2k]   = sin( pos / 10000^(2k/dim) )
        PE[pos][2k+1] = cos( pos / 10000^(2k/dim) )

    大白话：拿 dim/2 个不同「快慢」的钟摆，每个座位读一次表。
      · k=0 的钟摆最快（波长 2π≈6.28 个座位），相邻座位差得多；
      · k 越大越慢，最后一个钟摆要走 19869 个座位才转一圈。
      快钟管「近处」，慢钟管「远处」，合起来就是一个二进制计数器那样的唯一编码。

    为什么不用「第几个词就写几」这种最直白的编号？
      因为那样数字会越写越大（第 1000 个词写 1000），而且跟词向量加在一起会把词义冲掉。
      sin/cos 的值永远在 -1~1 之间，加进去只是「轻轻推一下」，不破坏词义。
    """
    pe = []
    for pos in range(max_len):
        row = []
        for k in range(dim // 2):
            w = 1.0 / (base ** (2.0 * k / dim))     # 这个钟摆的角速度
            row.append(math.sin(pos * w))
            row.append(math.cos(pos * w))
        pe.append(row)
    return pe


def add_pe(vecs, alpha=1.0, dim=DIM):
    """
    给一串词向量挨个加上座位号。alpha 是「座位号喊多大声」：
      alpha=0 → 完全不加（等于第 24 课的纯词袋）
      alpha=1 → 论文原味
      alpha=2 → 位置压过词义（后面 tune 会实测这个代价）
    """
    pe = pe_table(len(vecs), dim)
    return [[v[i] + alpha * pe[p][i] for i in range(dim)] for p, v in enumerate(vecs)]


def pe_rotate_error(dim=DIM, base=10000.0, max_pos=50):
    """
    验证正弦位置编码最有名的那条性质：
      「座位 i+1 的编码」= 「座位 i 的编码」乘一个固定的旋转矩阵。
    也就是说：位置之间的**相对距离**可以被一个与位置无关的变换表达出来，
    模型只要学会「转多少度」，就能知道两个词隔了几个座位。

    做法：每一对 (sin, cos) 就是一个二维旋转，转角 = 这个钟摆的角速度 w。
         [sin(a+w)]   [ cos w   sin w ] [sin a]
         [cos(a+w)] = [-sin w   cos w ] [cos a]
    这里把这个旋转真的乘一遍，看和表里的值差多少。返回最大误差。
    """
    pe = pe_table(max_pos, dim, base)
    worst = 0.0
    for pos in range(max_pos - 1):
        for k in range(dim // 2):
            w = 1.0 / (base ** (2.0 * k / dim))
            s, c = pe[pos][2 * k], pe[pos][2 * k + 1]
            s2 = s * math.cos(w) + c * math.sin(w)
            c2 = -s * math.sin(w) + c * math.cos(w)
            worst = max(worst, abs(s2 - pe[pos + 1][2 * k]), abs(c2 - pe[pos + 1][2 * k + 1]))
    return worst


# ============================================================
# 零件 2：归一化
# ============================================================
def layernorm(v, eps=1e-5, gamma=None, beta=None):
    """
    层归一化：把一串数改成「平均 0、标准差 1」，再按需拉伸平移。

    三步：
      ① 算平均 m = 全部加起来 / 个数
      ② 算标准差 sd = sqrt( 每个数减平均、平方、加起来、除以个数 )
      ③ 每个数改成 (x - m) / sd

    为什么要这么干？
      深层网络里，每过一层数字就可能被放大或缩小几十倍。
      下一层的参数是按「输入大概 1 左右」调的，输入突然变成 300，学习就崩了。
      归一化相当于每层进门先量一次身高，把 3 米的和 0.3 米的都换算成「标准人」。

    eps 是防弹衣：万一整串数完全一样（方差 0），除数是 0 会当场崩，加个 1e-5 就安全。
    gamma / beta 是可学习的拉伸和平移（本课先用 1 和 0，不训练）。
    """
    n = len(v)
    m = sum(v) / n
    var = sum((x - m) ** 2 for x in v) / n
    sd = math.sqrt(var + eps)
    out = [(x - m) / sd for x in v]
    if gamma is not None:
        out = [g * o for g, o in zip(gamma, out)]
    if beta is not None:
        out = [o + b for o, b in zip(beta, out)]
    return out


def stats(v):
    """返回 (平均, 标准差)，用来展示「归一化前后」"""
    n = len(v)
    m = sum(v) / n
    var = sum((x - m) ** 2 for x in v) / n
    return m, math.sqrt(var)


# ============================================================
# 零件 3：矩阵与激活
# ============================================================
def rand_matrix(out_dim, in_dim, rng, scale=None):
    """
    造一个 out_dim 行 × in_dim 列的随机矩阵，每行是一个「输出神经元」的权重。
    缩放用 1/sqrt(in_dim)：让输出的数量级和输入差不多，不至于一进门就爆掉。
    """
    sc = scale if scale is not None else 1.0 / math.sqrt(in_dim)
    return [[rng.gauss(0.0, sc) for _ in range(in_dim)] for _ in range(out_dim)]


def matvec(W, x):
    """矩阵乘向量：y[i] = Σ_j W[i][j] * x[j]。W 是「行=输出，列=输入」"""
    return [sum(W[i][j] * x[j] for j in range(len(x))) for i in range(len(W))]


def matmat(W, X):
    """矩阵乘一组向量（X 是若干行，每行一个向量）：逐行调用 matvec"""
    return [matvec(W, x) for x in X]


def relu(x):
    """ReLU：负数归零，正数原样放行。名字很吓人，做的事就这一句"""
    return x if x > 0 else 0.0


def relu_vec(v):
    return [relu(x) for x in v]


# ============================================================
# 零件 4：参数包（一个 block 的全部权重）
# ============================================================
def make_params(seed=SEED, dim=DIM, d_ff=D_FF):
    """
    一个 Transformer block 需要 6 个矩阵 + 2 个偏置：
      Wq Wk Wv   —— 把输入变成「问句 / 钥匙 / 内容」三份，各 dim×dim
      Wo         —— 注意力算完之后再混一次，dim×dim
      W1 (d_ff×dim) + b1 (d_ff)  —— 前馈第一层，把 16 维撑到 64 维
      W2 (dim×d_ff) + b2 (dim)   —— 前馈第二层，再压回 16 维

    参数量 = 4×dim×dim + (dim×d_ff + d_ff) + (d_ff×dim + dim)
    本课 dim=16、d_ff=64 时：
      注意力 4×256 = 1024，前馈 1024+64+1024+16 = 2128，合计 3152。
      前馈占了 67% —— 这是很多人想不到的：Transformer 的参数量大头不在注意力。
    """
    rng = random.Random(seed)
    P = {
        "Wq": rand_matrix(dim, dim, rng),
        "Wk": rand_matrix(dim, dim, rng),
        "Wv": rand_matrix(dim, dim, rng),
        "Wo": rand_matrix(dim, dim, rng),
        "W1": rand_matrix(d_ff, dim, rng),
        "b1": [0.0] * d_ff,
        "W2": rand_matrix(dim, d_ff, rng),
        "b2": [0.0] * dim,
        "dim": dim,
        "d_ff": d_ff,
    }
    return P


def count_params(P):
    """数一数这个 block 有多少个可学习的数"""
    n = 0
    for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2"):
        rows = len(P[k])
        n += rows * len(P[k][0])
    n += len(P["b1"]) + len(P["b2"])
    return n


# ============================================================
# 零件 5：自注意力（每个词都有自己的 q / k / v）
# ============================================================
def self_attention(X, P, temp=1.0, return_weights=False):
    """
    第 24 课是「一句话一个 q」；真正的 Transformer 是「每个词都有自己的 q / k / v」。

        Q = X·Wq   每个词问一句「我该关注谁」
        K = X·Wk   每个词挂牌「我是什么，凭什么被关注」
        V = X·Wv   每个词准备一份「我能提供的内容」

        s_ij = (Q_i · K_j) / √dim        第 i 个词给第 j 个词打分
        a_i  = softmax(s_i)              这一行权重加起来 = 1
        y_i  = Σ_j a_ij · V_j            按权重把内容混起来

    和上一课的区别只有一句：**每个词自己问、自己答**，不再共用一个 q。
    这也是「自」注意力的意思 —— 一句话自己关注自己。

    返回 (Y, A)：Y 是每个词的新向量，A 是 n×n 的权重表（每行加起来 = 1）。
    """
    Q = matmat(P["Wq"], X)
    K = matmat(P["Wk"], X)
    V = matmat(P["Wv"], X)
    n = len(X)
    Y, A_all = [], []
    for i in range(n):
        s = [A.dot(Q[i], K[j]) / SQRT_DIM for j in range(n)]
        a = A.softmax(s, temp)
        A_all.append(a)
        Y.append([sum(a[j] * V[j][d] for j in range(n)) for d in range(len(V[0]))])
    Y = matmat(P["Wo"], Y)          # 再混一次，让不同头的信息（本课单头）汇合
    return (Y, A_all) if return_weights else (Y, A_all)


# ============================================================
# 零件 6：一个完整的 block
# ============================================================
def block_forward(X, P, use_pe=False, alpha=1.0, use_res=True, use_ln=True,
                  use_ffn=True, temp=1.0, trace=None):
    """
    一个 Transformer block 的完整流水线（Post-LN 写法，和论文一致）：

        X  ──(加位置编码)──►  X0
        X0 ──自注意力──►  Y
        Z1 = X0 + Y            ← 残差：把原来的自己加回来
        Z1 = LayerNorm(Z1)     ← 归一化：拉回平均 0、标准差 1
        F  = ReLU(Z1·W1+b1)·W2+b2   ← 前馈：每个词自己变个样
        Z2 = Z1 + F            ← 又一次残差
        Z2 = LayerNorm(Z2)     ← 又一次归一化
        输出 Z2

    trace 传一个 list 进来，会把每一步的「平均范数」记进去，用来画曲线。
    """
    X0 = add_pe(X, alpha) if use_pe else [list(x) for x in X]
    Y, A_all = self_attention(X0, P, temp)
    Z1 = [[a + b for a, b in zip(x, y)] for x, y in zip(X0, Y)] if use_res else Y
    if use_ln:
        Z1 = [layernorm(z) for z in Z1]
    if use_ffn:
        H = [relu_vec([h + b for h, b in zip(matvec(P["W1"], z), P["b1"])]) for z in Z1]
        F = [[h + b for h, b in zip(matvec(P["W2"], hh), P["b2"])] for hh in H]
        Z2 = [[a + b for a, b in zip(z, f)] for z, f in zip(Z1, F)] if use_res else F
    else:
        H, Z2 = None, Z1
    if use_ln:
        Z2 = [layernorm(z) for z in Z2]
    if trace is not None:
        trace.append({
            "输入": mean_norm(X0),
            "注意力输出": mean_norm(Y),
            "残差后": mean_norm(Z1),
            "前馈后": mean_norm(Z2),
        })
    return Z2, A_all, H


def mean_norm(X):
    """一组向量的平均长度（范数）。用来观察「堆层之后数字有没有爆掉 / 塌掉」"""
    return sum(A.norm(x) for x in X) / len(X)


def stack(X, P, layers=1, **kw):
    """把 block 摞起来。同一个参数包重复用（省事），只为观察「堆深了会怎样」"""
    trace = []
    for _ in range(layers):
        X, _, _ = block_forward(X, P, trace=trace, **kw)
    return X, trace


# ============================================================
# 零件 7：一句话 → 一个向量（池化）+ 评估
# ============================================================
def encode(text, space, P, mode="block", temp=1.0, q=None, layers=1, **kw):
    """
    一句话 → 一个 16 维向量。三种口径：
      mean  ：第 23 课的平均池化（每个词各占 1/n）
      attn  ：第 24 课的注意力池化（共用一个 q，按重要度加权）
      block ：本课的 Transformer block（每个词自己算完，再平均收口）
    认不出任何一个词就返回 None（这个 None 会咬人，第 24 课踩过）。
    """
    toks = A.tokens_of(text, space)
    if not toks:
        return None
    X = [space[w] for w in toks]
    if mode == "mean":
        return A.mean_vec(X)
    if mode == "attn":
        return A.pool(toks, space, q if q is not None else _CACHE.get("q"), temp, "attn")
    if mode == "block":
        Z, _ = stack(X, P, layers, temp=temp, **kw)
        return A.mean_vec(Z)
    raise ValueError("mode 只能是 mean / attn / block，收到：" + str(mode))


def set_q(q):
    """把第 24 课的问题向量 q 存进底座，供 mode="attn" 用"""
    _CACHE["q"] = q


def evaluate(mode="block", temp=1.0, **kw):
    """
    老规矩：30 条训练算两个类别中心，10 条测试逐条判。
    返回 (判对数, 判错明细)
    """
    space = A.load_space()[0]
    rs = A.rows()
    tr, te = A.split(rs)
    P = make_params()
    q = A.q_attitude(tr, space) if mode == "attn" else None
    cent = {}
    for label in ("好评", "差评"):
        vs = [encode(r[1], space, P, mode, temp, q=q, **kw) for r in tr if r[2] == label]
        cent[label] = A.mean_vec([v for v in vs if v is not None])
    ok, bad = 0, []
    for num, text, label in te:
        v = encode(text, space, P, mode, temp, q=q, **kw)
        if v is None:
            pred = "好评"
        else:
            pred = max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == label
        if pred != label:
            bad.append((num, label, pred))
    return ok, bad


def loo(mode="block", temp=1.0, **kw):
    """留一法：40 条轮流当测试，粒度 2.5%。慢一点，但比 10 条测试集稳"""
    space = A.load_space()[0]
    rs = A.rows()
    P = make_params()
    ok = 0
    for i, r in enumerate(rs):
        tr = [x for j, x in enumerate(rs) if j != i]
        q = A.q_attitude(tr, space) if mode == "attn" else None
        cent = {}
        for label in ("好评", "差评"):
            vs = [encode(x[1], space, P, mode, temp, q=q, **kw) for x in tr if x[2] == label]
            cent[label] = A.mean_vec([v for v in vs if v is not None])
        v = encode(r[1], space, P, mode, temp, q=q, **kw)
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == r[2]
    return ok


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space, vocab, cnt = A.load_space()
    rs = A.rows()
    tr, te = A.split(rs)
    set_q(A.q_attitude(tr, space))

    print("底座：词向量 %d 个词 × %d 维，标注语料 %d 条（训练 %d / 测试 %d）"
          % (len(space), DIM, len(rs), len(tr), len(te)))
    print()
    print("一、位置编码（dim=16，前 4 个座位）")
    pe = pe_table(4)
    for i, row in enumerate(pe):
        print("  座位 %d：%s" % (i, " ".join("%+.4f" % x for x in row)))
    print("  每个座位的长度（范数）：%s  ← 恒等于 √8 = %.4f"
          % (["%.4f" % A.norm(r) for r in pe], math.sqrt(DIM // 2)))
    print("  旋转验证：座位 i+1 用固定矩阵从座位 i 算出来，最大误差 %.2e" % pe_rotate_error())
    print()
    print("二、一个 block 的参数量")
    P = make_params()
    attn = 4 * DIM * DIM
    ffn = DIM * D_FF + D_FF + D_FF * DIM + DIM
    print("  注意力（Wq/Wk/Wv/Wo）%d 个，前馈（W1/b1/W2/b2）%d 个，合计 %d 个"
          % (attn, ffn, count_params(P)))
    print("  前馈占 %.1f%%" % (100.0 * ffn / count_params(P)))
    print()
    print("三、一条留言走一遍 block（025：包装结实，苹果一个没压坏，放心）")
    trace = []
    X = [space[w] for w in A.tokens_of("包装结实，苹果一个没压坏，放心", space)]
    Z, Aall, H = block_forward(X, P, use_pe=True, trace=trace)
    print("  分词：%s（%d 个词）" % (" / ".join(A.tokens_of("包装结实，苹果一个没压坏，放心", space)), len(X)))
    for k, v in trace[0].items():
        print("    %-8s 平均长度 %.4f" % (k, v))
    print("  注意力权重表（每行加起来 = 1）：")
    toks = A.tokens_of("包装结实，苹果一个没压坏，放心", space)
    for i, row in enumerate(Aall):
        print("    %-5s → %s" % (toks[i], " ".join("%.3f" % x for x in row)))
    print("  ReLU 之后 64 个隐单元里被归零的：%d 个（%.1f%%）"
          % (sum(1 for x in H[0] if x == 0.0), 100.0 * sum(1 for x in H[0] if x == 0.0) / D_FF))
    print()
    print("四、四种口径的准确率（留一法 40 条）")
    for name, kw in (("平均池化（第 23 课）", dict(mode="mean")),
                     ("注意力池化（第 24 课）", dict(mode="attn", temp=0.1)),
                     ("block 无位置编码", dict(mode="block", use_pe=False)),
                     ("block 有位置编码", dict(mode="block", use_pe=True))):
        ok = loo(**kw)
        print("  %-22s %d / 40 = %.1f%%" % (name, ok, 100.0 * ok / 40))
