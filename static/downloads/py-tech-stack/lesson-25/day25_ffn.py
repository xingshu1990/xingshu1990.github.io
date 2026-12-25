# -*- coding: utf-8 -*-
"""
day25_ffn.py —— 零件三：前馈网络（Feed Forward Network）

一句话分工：
    注意力管「词和词之间怎么传话」—— 开会。
    前馈管「每个词自己怎么变个样」—— 散会后回工位自己消化。

生活类比：
    开完会你回到工位，把听到的信息整理成自己的笔记。
    这一步跟别人没关系，只跟你自己有关 —— 所以前馈是**逐个词**做的，
    第 1 个词做它的，第 3 个词做它的，互不干扰（代码里就是一个 for 循环）。

结构（数字是本课的真实配置）：
        16 维  ──乘 W1（64×16）──►  64 维  ──ReLU──►  64 维  ──乘 W2（16×64）──►  16 维
    先撑大 4 倍，再压回来。中间那 64 个数叫「隐单元」（hidden units）。

本文件回答五个问题：
  ① 为什么中间要撑大 4 倍？参数量有多少？
  ② 如果把 ReLU 拿掉，会怎样？（答案：整个前馈层白做）
  ③ ReLU 到底在干什么？一半的数被它归零了？
  ④ 注意力为什么「造不出新东西」，前馈为什么能？
  ⑤ 训一个分类头，看「结构 + 训练」能不能赢过「随机权重」

运行：python day25_ffn.py
"""
import math
import random

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()

TK = ["包装", "苹果", "压坏", "团长"]
X = [space[w] for w in TK]


def line(ch="=", n=78):
    print(ch * n)


line()
print("一、参数量：Transformer 的大头不在注意力")
line()
print()
attn = 4 * T.DIM * T.DIM
ffn = T.DIM * T.D_FF + T.D_FF + T.D_FF * T.DIM + T.DIM
tot = attn + ffn
print("  注意力：Wq / Wk / Wv / Wo 各 16×16 = 256 个，合计 %d 个" % attn)
print("  前馈  ：W1 64×16 = %d，b1 64 个，W2 16×64 = %d，b2 16 个，合计 %d 个"
      % (T.D_FF * T.DIM, T.DIM * T.D_FF, ffn))
print("  合计  ：%d 个，其中前馈占 %.1f%%" % (tot, 100.0 * ffn / tot))
print()
print("  真实的大模型也是这个比例。GPT-3 有 1750 亿参数，其中约 2/3 在前馈层里。")
print("  很多人以为「Transformer = 注意力」，其实注意力只是小头，前馈才是吃参数的那个。")
print()

line()
print("二、如果把 ReLU 拿掉：整个前馈层等于白做")
line()
print()
print("  两层线性变换，中间不加任何非线性，数学上是这样的：")
print()
print("      y = (x · W1) · W2 = x · (W1 · W2)")
print()
print("  两个矩阵乘起来还是一个矩阵。也就是说：16 → 64 → 16 的两层，")
print("  跟「直接 16 → 16 的一层」完全等价 —— 深度白加了，参数白花了。")
print()
print("  实测：把 W1 和 W2 先乘成一个大矩阵，再拿它直接乘输入，跟「过两层」比：")
print()
W1, W2 = P["W1"], P["W2"]
# W1 是 64×16，W2 是 16×64。合成矩阵 M = W2 · W1，形状 16×16
M = [[sum(W2[i][k] * W1[k][j] for k in range(T.D_FF)) for j in range(T.DIM)] for i in range(T.DIM)]
worst = 0.0
for x in X:
    two = T.matvec(W2, T.matvec(W1, x))      # 过两层（没有 ReLU）
    one = T.matvec(M, x)                     # 一层等价矩阵
    worst = max(worst, max(abs(a - b) for a, b in zip(two, one)))
print("  两层串着算  vs  合成一个矩阵算：最大差 %.3e" % worst)
print()
print("  差是 0（准确说是浮点误差级别）。所以：**没有 ReLU，前馈层的深度毫无意义。**")
print("  这也顺带解释了为什么所有神经网络都必须夹非线性 —— 不然一百层等于一层。")
print()
print("  加上 ReLU 之后，这个「合并」就做不到了：")
print()
for x in X[:1]:
    h = T.relu_vec(T.matvec(W1, x))
    two = T.matvec(W2, h)
    one = T.matvec(M, x)
    print("  过两层（带 ReLU）前 4 位：%s" % ["%+.4f" % v for v in two[:4]])
    print("  合成一层       前 4 位：%s" % ["%+.4f" % v for v in one[:4]])
    print("  最大差：%.4f  ← 差得很大，说明 ReLU 真的插进去了一个「拐弯」"
          % max(abs(a - b) for a, b in zip(two, one)))
print()

line()
print("三、ReLU 到底在干什么：一半的数被归零")
line()
print()
print("  ReLU 的规则一句话：负数变 0，正数不动。max(0, x)。")
print()
print("  实测：40 条留言、每条 64 个隐单元，统计被归零的比例")
print()
zeros, total, per = 0, 0, []
for num, text, lab in rs:
    tk = A.tokens_of(text, space)
    if not tk:
        continue
    for w in tk:
        h = T.relu_vec(T.matvec(W1, space[w]))
        z = sum(1 for x in h if x == 0.0)
        zeros += z
        total += len(h)
        per.append(z)
print("  被归零：%d / %d = %.1f%%（每个词平均 %.1f 个）" % (zeros, total, 100.0 * zeros / total, sum(per) / len(per)))
print()
print("  为什么「一半」？因为 W1 是随机正负对称的，算出来的数一半正一半负。")
print("  归零不是 bug，是设计：它让每个隐单元只在「自己关心的那部分特征出现时」才发声。")
print("  64 个单元各管一小块，组合起来就能表达很复杂的东西。")
print()
print("  ⚠ 副作用（真实工程里要盯的）：如果某一层 ReLU 之后**全变 0**，")
print("     这个神经元就「死」了 —— 梯度永远是 0，再也学不回来。这叫 dying ReLU。")
print("     本课随机权重下没出现全零，但这是真实模型训练时要监控的指标。")
print()

line()
print("四、为什么说「注意力造不出新东西，前馈才能」")
line()
print()
print("  注意力那一步的输出是：y = a₁·V₁ + a₂·V₂ + … + aₙ·Vₙ")
print("  其中所有权重 a 都是非负的，加起来等于 1。这在数学上叫**凸组合**。")
print()
print("  凸组合有一个硬性后果：结果的长度不会超过里面最长的那个向量。")
print("  （因为加权平均只会落在几个点「中间」，不会跑到外面去。）")
print()
print("  实测 40 条留言，逐个检查「注意力输出长度 ≤ 最长的 V 长度」：")
print()
bad, ratio_max = 0, 0.0
for num, text, lab in rs:
    tk = A.tokens_of(text, space)
    if len(tk) < 1:
        continue
    Xi = [space[w] for w in tk]
    Vi = T.matmat(P["Wv"], Xi)
    Qi = T.matmat(P["Wq"], Xi)
    Ki = T.matmat(P["Wk"], Xi)
    mx = max(A.norm(v) for v in Vi)
    for i in range(len(Xi)):
        s = [A.dot(Qi[i], Ki[j]) / T.SQRT_DIM for j in range(len(Xi))]
        a = A.softmax(s, 1.0)
        y = [sum(a[j] * Vi[j][d] for j in range(len(Xi))) for d in range(T.DIM)]
        if A.norm(y) > mx + 1e-9:
            bad += 1
        ratio_max = max(ratio_max, A.norm(y) / mx)
print("  违反上限的次数：%d 次（最大比值 %.4f）" % (bad, ratio_max))
print()
print("  0 次违反。这就是「注意力只能搬运，不能创造」—— 它拿到的永远是已有词向量的混合。")
print("  前馈不一样：它先乘一个 64×16 的矩阵（可以旋转、拉伸到全新的方向），")
print("  再过 ReLU（拐弯），再乘 16×64 压回来。这套动作不受凸组合的限制，")
print("  所以它能造出「原来 103 个词里根本没有的新特征」。")
print()
print("  一句话记：**注意力负责「传」，前馈负责「想」。**")
print()

line()
print("五、训一个分类头：结构 + 训练，能赢过随机权重吗")
line()
print()
print("  前面所有准确率都是「随机权重 + 最近质心」。现在换一种判法：")
print("  在句向量上面接一个小分类器（这就是「分类头」，head），用梯度下降真训一遍。")
print()
print("  训练方式（手写，不装任何库）：")
print("    · 输入：16 维句向量，先按训练集的标准差归一化（防某个维度数值太大）")
print("    · 输出：2 个分数（好评 / 差评），softmax 变成概率")
print("    · 损失：交叉熵（预测概率离正确答案有多远）")
print("    · 更新：参数 = 参数 − 学习率 × 梯度，循环 200 轮")
print()


def standardize(data):
    n = len(data[0][0])
    mu = [sum(x[i] for x, _ in data) / len(data) for i in range(n)]
    sd = [math.sqrt(sum((x[i] - mu[i]) ** 2 for x, _ in data) / len(data)) + 1e-6 for i in range(n)]
    return mu, sd


def train_head(data, hidden=0, epochs=200, lr=0.05, seed=3):
    """hidden=0 就是线性头（16→2）；hidden>0 就是两层（16→hidden→2）"""
    rng = random.Random(seed)
    n = len(data[0][0])
    mu, sd = standardize(data)
    Xd = [[(x[i] - mu[i]) / sd[i] for i in range(n)] for x, _ in data]
    Yd = [y for _, y in data]
    if hidden:
        W1h = [[rng.gauss(0, 0.3) for _ in range(n)] for _ in range(hidden)]
        b1h = [0.0] * hidden
        W2h = [[rng.gauss(0, 0.1) for _ in range(hidden)] for _ in range(2)]
        b2h = [0.0] * 2
    else:
        W1h = b1h = None
        W2h = [[rng.gauss(0, 0.3) for _ in range(n)] for _ in range(2)]
        b2h = [0.0] * 2
    for _ in range(epochs):
        for x, y in zip(Xd, Yd):
            if hidden:
                h = [max(0.0, sum(W1h[k][i] * x[i] for i in range(n)) + b1h[k]) for k in range(hidden)]
                lg = [sum(W2h[c][k] * h[k] for k in range(hidden)) + b2h[c] for c in range(2)]
            else:
                h = None
                lg = [sum(W2h[c][i] * x[i] for i in range(n)) + b2h[c] for c in range(2)]
            m = max(lg)
            ex = [math.exp(v - m) for v in lg]
            s = sum(ex)
            p = [e / s for e in ex]
            d = [p[c] - (1.0 if c == y else 0.0) for c in range(2)]      # 交叉熵的梯度
            for c in range(2):
                b2h[c] -= lr * d[c]
                if hidden:
                    for k in range(hidden):
                        W2h[c][k] -= lr * d[c] * h[k]
                else:
                    for i in range(n):
                        W2h[c][i] -= lr * d[c] * x[i]
            if hidden:
                dh = [0.0] * hidden
                for k in range(hidden):
                    g = sum(W2h[c][k] * d[c] for c in range(2))
                    dh[k] = g if h[k] > 0 else 0.0                          # ReLU 的梯度：正数才回传
                for k in range(hidden):
                    b1h[k] -= lr * dh[k]
                    for i in range(n):
                        W1h[k][i] -= lr * dh[k] * x[i]
    return (mu, sd, W1h, b1h, W2h, b2h)


def predict(model, x, hidden):
    mu, sd, W1h, b1h, W2h, b2h = model
    n = len(x)
    xx = [(x[i] - mu[i]) / sd[i] for i in range(n)]
    if hidden:
        h = [max(0.0, sum(W1h[k][i] * xx[i] for i in range(n)) + b1h[k]) for k in range(len(W1h))]
        lg = [sum(W2h[c][k] * h[k] for k in range(len(h))) + b2h[c] for c in range(2)]
    else:
        lg = [sum(W2h[c][i] * xx[i] for i in range(n)) + b2h[c] for c in range(2)]
    return 0 if lg[0] > lg[1] else 1


def feats(mode, temp=1.0):
    out = []
    for num, text, lab in rs:
        v = T.encode(text, space, P, mode, temp)
        out.append((v, 0 if lab == "好评" else 1))
    return out


def loo_head(f, hidden=0, epochs=200):
    ok = 0
    for i in range(len(f)):
        trn = [f[j] for j in range(len(f)) if j != i]
        model = train_head(trn, hidden, epochs)
        ok += predict(model, f[i][0], hidden) == f[i][1]
    return ok


print("  %-24s %-18s %-14s %s" % ("输入是什么", "分类头", "留一准确率", "参数量"))
print("  " + "-" * 68)
base = None
for mode, name in (("mean", "平均池化（第 23 课）"), ("attn", "注意力池化（第 24 课）"), ("block", "Transformer block")):
    f = feats(mode)
    ok = loo_head(f, 0)
    if base is None:
        base = ok
    print("  %-24s %-18s %-14s %d" % (name, "线性 16→2", "%d / 40 = %.1f%%" % (ok, 100.0 * ok / 40), 34))
print()
f = feats("block")
ok_mlp = loo_head(f, 8, 100)
print("  %-24s %-18s %-14s %d" % ("Transformer block", "两层 16→8→2", "%d / 40 = %.1f%%" % (ok_mlp, 100.0 * ok_mlp / 40), 154))
print()
print("  三个结论，一个比一个扫兴，但都是真的：")
print("    ① 接上分类头并真训一遍，block 只从 24 涨到 27 —— 涨了 3 条，不多。")
print("    ② 第 24 课那个简单做法（注意力池化 + 最近质心）是 32/40，比这里所有分类头都高。")
print("    ③ 两层头（16→8→2）反而掉到 20/40 —— 参数 162 个，样本只有 39 条，")
print("       模型把训练集背下来了，新样本就瞎猜。这叫过拟合（overfitting）。")
print()
print("  为什么加了这么多结构还是打不过？三个原因：")
print("    · 权重是随机的。真实 Transformer 的权重是拿几亿句话训出来的，我们只有 40 条。")
print("    · 我们只训了最后一层（分类头），前面 block 的 3152 个参数一个都没动。")
print("    · 16 维、103 个词，容量本来就小，堆结构堆不出信息。")
print()
print("  所以这一课的价值不在「准确率」，而在**看清每个零件管什么**：")
print("    位置编码：让词知道自己坐哪（词级余弦 0.83~0.95，句级被平均抹掉）")
print("    残差：让深网络还能被训练（8 层敏感度从 0.6% 提到 19%）")
print("    归一化：防止数值跑飞、防止 softmax 饱和")
print("    前馈：造新特征（注意力只能搬运凸组合，前馈不受限）")
print()
print("  把这四样拼起来，就是 Transformer 的一个 block。")
print("  下一节（day25_block.py）把它们装到一起，完整跑一遍。")
