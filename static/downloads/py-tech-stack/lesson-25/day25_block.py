# -*- coding: utf-8 -*-
"""
day25_block.py —— 装起来：一条留言走完一个完整的 Transformer block

前三节把三个零件拆开看了：
    位置编码（day25_posenc / day25_order）
    残差 + 归一化（day25_residual / day25_layernorm）
    前馈网络（day25_ffn）

这一节把它们焊在一起，一步一步打印中间结果，看数据到底被怎么改来改去。

完整流水线（一个 block）：
    词向量 × n 个
      │
      ├─ ① 加位置编码 ──────────► 每个词知道自己坐第几号位
      │
      ├─ ② 自注意力 ────────────► 每个词看一遍所有词，按权重混合
      │      Q=X·Wq  K=X·Wk  V=X·Wv
      │      s = Q·Kᵀ/√16  →  softmax  →  a·V
      │      ×Wo
      │
      ├─ ③ 残差 + 归一化 ───────► Z1 = LN(X + 注意力输出)
      │
      ├─ ④ 前馈 ────────────────► F = ReLU(Z1·W1+b1)·W2+b2
      │
      └─ ⑤ 残差 + 归一化 ───────► Z2 = LN(Z1 + F)
                                    │
                                    └─ 平均收口 ──► 16 维句向量 ──► 判好评/差评

运行：python day25_block.py
"""
import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()

S = "包装结实，苹果一个没压坏，放心"
TK = A.tokens_of(S, space)
X = [space[w] for w in TK]


def line(ch="=", n=78):
    print(ch * n)


def show_vec(tag, v, k=4):
    print("    %-12s 前 %d 位 %s ｜ 长度 %.4f" % (tag, k, ["%+.4f" % x for x in v[:k]], A.norm(v)))


line()
print("一、原料")
line()
print()
print("  留言：%s" % S)
print("  分词后进得了词表的：%s（%d 个词）" % (" / ".join(TK), len(TK)))
print("  「结实」「没」「放心」都不在 103 词表里 —— 这是第 16 课就埋下的老问题，")
print("  本课不解决它（要靠更大的语料），但要记住：机器看到的信息比人少。")
print()
for w, x in zip(TK, X):
    show_vec(w, x)
print()

line()
print("二、第 ① 步：加位置编码")
line()
print()
X0 = T.add_pe(X, 1.0)
print("  座位 0/1/2 的编码，前 4 位：")
pe = T.pe_table(len(TK))
for i in range(len(TK)):
    print("    座位 %d：%s" % (i, ["%+.4f" % x for x in pe[i][:4]]))
print()
print("  加完之后的词向量：")
for w, x0 in zip(TK, X0):
    show_vec(w, x0)
print()
print("  长度从 1.76 涨到 3.52（因为座位号自己的长度是 2.83，两个向量相加长度介于两者之间）。")
print("  这个量级是合适的：座位号没有盖过词义。")
print()

line()
print("三、第 ② 步：自注意力（每个词都有自己的 q / k / v）")
line()
print()
Q = T.matmat(P["Wq"], X0)
K = T.matmat(P["Wk"], X0)
V = T.matmat(P["Wv"], X0)
print("  Q / K / V 都是「词数 × 16」的矩阵。以第 1 个词「包装」为例：")
show_vec("Q（问句）", Q[0])
show_vec("K（招牌）", K[0])
show_vec("V（内容）", V[0])
print()
print("  打分表 s_ij = Q_i · K_j ÷ √16：")
print()
print("    %-6s %s" % ("", "  ".join("%-9s" % w for w in TK)))
for i in range(len(TK)):
    cells = []
    for j in range(len(TK)):
        cells.append("%+9.4f" % (A.dot(Q[i], K[j]) / T.SQRT_DIM))
    print("    %-6s %s" % (TK[i], "  ".join(cells)))
print()
print("  softmax 之后变成权重（每行加起来 = 1）：")
print()
W_all = []
for i in range(len(TK)):
    s = [A.dot(Q[i], K[j]) / T.SQRT_DIM for j in range(len(TK))]
    W_all.append(A.softmax(s, 1.0))
print("    %-6s %s   %s" % ("", "  ".join("%-9s" % w for w in TK), "行和"))
for i in range(len(TK)):
    print("    %-6s %s   %.4f" % (TK[i], "  ".join("%9.4f" % x for x in W_all[i]), sum(W_all[i])))
print()
print("  ⚠ 注意看：三行权重几乎一样（0.33 上下），跟第 24 课那个「能分出主次」的权重表完全不同。")
print("     原因：这里的 Wq / Wk 是**随机**的，还没学过「该关注谁」。")
print("     权重接近平均，就意味着「每个词听到的信息差不多」—— 这是没训练的样子。")
print()
Y = []
for i in range(len(TK)):
    Y.append([sum(W_all[i][j] * V[j][d] for j in range(len(TK))) for d in range(T.DIM)])
Y = T.matmat(P["Wo"], Y)
print("  加权求和之后再乘 Wo，得到注意力输出：")
for w, y in zip(TK, Y):
    show_vec(w, y)
print()

line()
print("四、第 ③ 步：残差 + 归一化")
line()
print()
Z1_raw = [[a + b for a, b in zip(x0, y)] for x0, y in zip(X0, Y)]
Z1 = [T.layernorm(z) for z in Z1_raw]
for i, w in enumerate(TK):
    m0, s0 = T.stats(Z1_raw[i])
    m1, s1 = T.stats(Z1[i])
    print("    %-5s 残差后：平均 %+.4f 标准差 %.4f 长度 %.4f  →  归一化后：平均 %+.4f 标准差 %.4f 长度 %.4f"
          % (w, m0, s0, A.norm(Z1_raw[i]), m1, s1, A.norm(Z1[i])))
print()
print("  归一化之后，三个向量的长度都精确变成 4.0000（= √16）。")
print("  这不是巧合：标准差被强行拉到 1，16 个数的平方和就是 16，开根号就是 4。")
print()

line()
print("五、第 ④ 步：前馈（每个词自己去 64 维里绕一圈再回来）")
line()
print()
H = [T.relu_vec([h + b for h, b in zip(T.matvec(P["W1"], z), P["b1"])]) for z in Z1]
F = [[h + b for h, b in zip(T.matvec(P["W2"], hh), P["b2"])] for hh in H]
for i, w in enumerate(TK):
    z0 = sum(1 for x in H[i] if x == 0.0)
    print("    %-5s 64 个隐单元里 %2d 个被 ReLU 归零（%.0f%%），前馈输出长度 %.4f"
          % (w, z0, 100.0 * z0 / T.D_FF, A.norm(F[i])))
print()

line()
print("六、第 ⑤ 步：再一次残差 + 归一化，然后平均收口")
line()
print()
Z2 = [T.layernorm([a + b for a, b in zip(z, f)]) for z, f in zip(Z1, F)]
for w, z in zip(TK, Z2):
    show_vec(w, z)
sent = A.mean_vec(Z2)
print()
show_vec("句向量", sent)
print()
print("  这个 16 维向量就是这句话在机器脑子里的样子。")
print("  拿它跟「好评中心」和「差评中心」各算一次余弦，谁高判谁。")
print()

line()
print("七、拿真语料跑一遍：这一层到底做了什么")
line()
print()
cent = {}
for label in ("好评", "差评"):
    vs = [T.encode(r[1], space, P, "block", 1.0) for r in tr if r[2] == label]
    cent[label] = A.mean_vec([v for v in vs if v is not None])
for label in ("好评", "差评"):
    print("  %s中心：%s" % (label, ["%+.4f" % x for x in cent[label][:4]]))
print()
c_pos, c_neg = A.cos(sent, cent["好评"]), A.cos(sent, cent["差评"])
print("  025 这条（真实标签：好评）：")
print("    与好评中心余弦 %+.4f" % c_pos)
print("    与差评中心余弦 %+.4f" % c_neg)
print("    判成：%s" % ("好评" if c_pos > c_neg else "差评"))
print()
print("  ⚠ 判错了。原因不在 block，而在最前面：")
print("     「没压坏」被停用词表和单字过滤拆成了「压坏」，意思正好反了（第 18 课就踩过）。")
print("     这就是「垃圾进、垃圾出」—— 后面堆多少层都救不回来。")
print()

line()
print("八、汇总：三课的数字放在一起")
line()
print()
print("  %-34s %-12s %s" % ("做法", "留一准确率", "说明"))
print("  " + "-" * 70)
print("  %-34s %-12s %s" % ("第 23 课 平均池化 + 最近质心", "26 / 40", "每个词各占 1/n"))
print("  %-34s %-12s %s" % ("第 24 课 注意力池化 + 最近质心", "32 / 40", "按 q 加权，本课最高"))
print("  %-34s %-12s %s" % ("第 25 课 block + 最近质心", "24 / 40", "随机权重，没训练"))
print("  %-34s %-12s %s" % ("第 25 课 block + 训练过的线性头", "27 / 40", "只训了最后一层"))
print()
print("  别被「32 最高」骗了：")
print("    · 第 24 课那个 32，靠的是「q 是从语料里算出来的方向」+「只做加权平均」这两件事，")
print("      它简单、参数少、不依赖随机矩阵，所以在 40 条语料上反而最稳。")
print("    · 第 25 课的 block 有 3152 个随机参数，我们只训了最后 34 个。")
print("      真实模型是拿几亿句话把 3152 个全训出来，这里做不到。")
print("    · 换句话说：结构是「潜力」，训练是「兑现」。40 条语料兑现不了。")
print()
print("  这一课真正学到的，是四个零件各自解决什么问题（下面这张表可以贴在墙上）：")
print()
print("  %-12s %-26s %s" % ("零件", "解决的问题", "本课实测证据"))
print("  " + "-" * 74)
print("  %-12s %-26s %s" % ("位置编码", "注意力不知道词序", "词级余弦 0.8344~0.9509"))
print("  %-12s %-26s %s" % ("残差", "深了训不动", "8 层敏感度 0.0011 vs 0.0314"))
print("  %-12s %-26s %s" % ("归一化", "数值跑飞 / softmax 饱和", "×50 后权重变 0/0/1/0"))
print("  %-12s %-26s %s" % ("前馈", "造不出新特征", "去掉 ReLU 两层=一层（差 2.2e-16）"))
print()
print("  下一节（day25_tune.py）拧旋钮：改宽度、改层数、改温度，看准确率怎么动。")
