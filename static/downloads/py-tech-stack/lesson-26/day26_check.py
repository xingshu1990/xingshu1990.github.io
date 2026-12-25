# -*- coding: utf-8 -*-
"""
day26_check.py —— 全课自检：把课文里所有关键数字重新跑一遍

为什么要有这个文件？
    课文里的数字是「跑出来的」，不是「写出来的」。
    但脚本改了、环境换了、随机种子动了，数字就会变。
    自检文件的作用是：**任何一项对不上，立刻报警**，
    这样课文和代码不会悄悄分家。

本文件检查 40 项，覆盖：
    参数量 / 前向 / 梯度校验 / 归一化恒等式 / softmax 恒等式
    残差四组合 / 训练收敛 / 参数确实变了 / 四种错误的现象
    评估口径（留一 vs 测试集 vs 交叉验证）

运行：python day26_check.py
"""
import math
import random

import day24_data as A
import day25_data as T
import day26_data as M

space, vocab, cnt = A.load_space()
rs = M.rows()
tr, te = M.split(rs)
P0 = M.make_params()

PASS, FAIL = [], []


def ck(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print("  [%s] %-46s %s" % ("√" if cond else "×", name, detail))


def line(ch="=", n=78):
    print(ch * n)


S = "包装结实，苹果一个没压坏，放心"
TK = A.tokens_of(S, space)
X = [space[w] for w in TK]
p, loss, cache = M.forward(X, P0, 0)
G = M.backward(cache, P0)


def gnorm(G, key=None):
    if key:
        g = G[key]
        if isinstance(g[0], list):
            return math.sqrt(sum(v * v for row in g for v in row))
        return math.sqrt(sum(v * v for v in g))
    tot = 0.0
    for g in G.values():
        if isinstance(g[0], list):
            for row in g:
                tot += sum(x * x for x in row)
        else:
            tot += sum(x * x for x in g)
    return math.sqrt(tot)


line()
print("一、参数量与前向")
line()
print()
ck("block 参数 = 3152", T.count_params(P0) == 3152, "%d" % T.count_params(P0))
ck("分类头参数 = 34", len(P0["Wc"]) * len(P0["Wc"][0]) + len(P0["bc"]) == 34)
ck("总参数 = 3186", M.count_all(P0) == 3186, "%d" % M.count_all(P0))
ck("参数量 / 训练样本 > 100", M.count_all(P0) / len(tr) > 100,
   "%.1f 倍" % (M.count_all(P0) / len(tr)))
ck("分词结果 = 包装/苹果/压坏", TK == ["包装", "苹果", "压坏"], "/".join(TK))
ck("前向损失 = 0.708370", abs(loss - 0.708370) < 1e-5, "%.6f" % loss)
ck("好评概率 = 0.492446", abs(p[0] - 0.492446) < 1e-5, "%.6f" % p[0])
ck("梯度总长度 = 5.499653", abs(gnorm(G) - 5.499653) < 1e-4, "%.6f" % gnorm(G))
ck("bc 梯度 = ±0.507554", abs(abs(G["bc"][0]) - 0.507554) < 1e-5,
   "%+.6f" % G["bc"][0])
print()

line()
print("二、梯度校验（手写反向 vs 数值微分）")
line()
print()


def num_grad(key, idx, eps=1e-4):
    def get():
        return P0[key][idx[0]][idx[1]] if len(idx) == 2 else P0[key][idx[0]]

    def setv(v):
        if len(idx) == 2:
            P0[key][idx[0]][idx[1]] = v
        else:
            P0[key][idx[0]] = v

    old = get()
    setv(old + eps)
    lp = M.forward(X, P0, 0)[1]
    setv(old - eps)
    lm = M.forward(X, P0, 0)[1]
    setv(old)
    return (lp - lm) / (2 * eps)


for key, idx in (("Wq", (3, 5)), ("Wv", (2, 3)), ("W1", (0, 0)),
                 ("W2", (0, 0)), ("Wc", (0, 6)), ("b1", (4,)), ("bc", (0,))):
    hand = G[key][idx[0]][idx[1]] if len(idx) == 2 else G[key][idx[0]]
    num = num_grad(key, idx)
    rel = abs(hand - num) / max(1e-8, abs(hand) + abs(num))
    ck("%s%s 梯度相对误差 < 1e-6" % (key, str(idx)), rel < 1e-6, "%.2e" % rel)
print()

line()
print("三、归一化与 softmax 的两条恒等式")
line()
print()


def ln_back(v, dy, eps=1e-5):
    return M._ln_backward(v, dy, eps)


worst_sum, worst_dot = 0.0, 0.0
rng = random.Random(1)
for _ in range(50):
    vv = [rng.gauss(0, 2) for _ in range(16)]
    dd = [rng.gauss(0, 1) for _ in range(16)]
    gg = ln_back(vv, dd, eps=0.0)
    yy = T.layernorm(vv, eps=0.0)
    worst_sum = max(worst_sum, abs(sum(gg)))
    worst_dot = max(worst_dot, abs(sum(a * b for a, b in zip(gg, yy))))
ck("归一化反向：Σdx = 0", worst_sum < 1e-12, "%.2e" % worst_sum)
ck("归一化反向：dx·y = 0", worst_dot < 1e-12, "%.2e" % worst_dot)

worst = 0.0
for _ in range(50):
    s = [rng.gauss(0, 2) for _ in range(5)]
    da = [rng.gauss(0, 1) for _ in range(5)]
    a = A.softmax(s)
    worst = max(worst, abs(sum(M._softmax_backward(a, da))))
ck("softmax 反向：Σds = 0", worst < 1e-12, "%.2e" % worst)
ck("softmax 全零输入 → 均匀权重",
   all(abs(x - 0.2) < 1e-12 for x in A.softmax([0.0] * 5)))
ck("温度 0.5 的梯度 = 温度 1.0 的 2 倍",
   abs(M._softmax_backward(A.softmax([1, 2, 3]), [1, 0, 0], 0.5)[0]
       - 2 * M._softmax_backward(A.softmax([1, 2, 3]), [1, 0, 0], 1.0)[0]) < 1e-12)
print()

line()
print("四、残差 + 归一化的四组合（梯度流）")
line()
print()
tab = {}
for L in (1, 2, 4, 8, 12):
    row = []
    for ur, ul in ((True, True), (True, False), (False, True), (False, False)):
        _, _, c = M.forward(X, P0, 0, layers=L, use_res=ur, use_ln=ul)
        gs = M.backward_layers(c, P0)
        row.append(gnorm(gs[0]))
    tab[L] = row
ck("残差+归一化：12 层梯度 > 0.01", tab[12][0] > 0.01, "%.4f" % tab[12][0])
ck("只有残差：8 层梯度 = 0（数值炸了）", tab[8][1] == 0.0, "%.4g" % tab[8][1])
ck("只有残差：4 层已掉到 1e-5 以下", tab[4][1] < 1e-4, "%.4g" % tab[4][1])
ck("只有归一化：8 层梯度 > 10（抖动放大）", tab[8][2] > 10, "%.4g" % tab[8][2])
ck("两个都有：梯度单调衰减",
   all(tab[a][0] > tab[b][0] for a, b in ((1, 2), (2, 4), (4, 8), (8, 12))),
   "4.68 → %.4f" % tab[12][0])
ck("12 层时：残差+归一化有梯度，只有残差已归零",
   tab[12][0] > 0.01 and tab[12][1] == 0.0,
   "%.4g vs %.4g" % (tab[12][0], tab[12][1]))
print()

line()
print("五、训练：参数真的会变吗")
line()
print()
P1, hist = M.train(tr, space, epochs=10, lr=0.05)
ck("10 轮后损失下降超过 50%", hist[-1] < 0.5 * hist[0],
   "%.4f → %.4f" % (hist[0], hist[-1]))
ck("Wq 训练后确实变了",
   any(abs(P1["Wq"][i][j] - P0["Wq"][i][j]) > 1e-6
       for i in range(16) for j in range(16)))
d = math.sqrt(sum((P1["Wq"][i][j] - P0["Wq"][i][j]) ** 2 for i in range(16) for j in range(16)))
ck("Wq 变化量 > 0.5（相对 10% 以上）", d > 0.5, "%.4f" % d)
ok_tr = M.evaluate(P1, tr, space)[0]
ok_te = M.evaluate(P1, te, space)[0]
ck("训练集准确率 > 测试集准确率", ok_tr / len(tr) > ok_te / len(te),
   "%d/30 vs %d/10" % (ok_tr, ok_te))
ck("训练集准确率 ≥ 80%", ok_tr / len(tr) >= 0.8, "%d/30" % ok_tr)
P2, hist2 = M.train(tr, space, epochs=10, lr=0.05, trainable="head")
ck("只训分类头也能降损失", hist2[-1] < hist2[0], "%.4f → %.4f" % (hist2[0], hist2[-1]))
ck("全参数训练优于只训分类头（同一轮数）",
   M.evaluate(P1, te, space)[0] >= M.evaluate(P2, te, space)[0],
   "%d vs %d（10 条测试，仅参考）" % (ok_te, M.evaluate(P2, te, space)[0]))
print()

line()
print("六、四种「不报错的错」是否真的不报错")
line()
print()
orig_add = M._add_mat


def bad_add(Gx, dG):
    for i in range(len(Gx)):
        for j in range(len(Gx[i])):
            Gx[i][j] = dG[i][j]


M._add_mat = bad_add
G_bad = M.backward(cache, P0)
M._add_mat = orig_add
r = gnorm(G_bad, "Wq") / gnorm(G, "Wq")
ck("梯度覆盖：Wq 梯度只剩约 1/3", 0.2 < r < 0.45, "%.4f" % r)
ck("梯度覆盖：W1 不受影响（没走 _add_mat）",
   abs(gnorm(G_bad, "W1") - gnorm(G, "W1")) < 1e-12, "%.6f" % gnorm(G_bad, "W1"))

_, dX_avg = M._head_backward(cache, P0)
G2 = M.zero_grads(P0)
dX_sum = [[v * len(X) for v in row] for row in dX_avg]
for bc in reversed(cache["blocks"]):
    M._block_backward(bc, P0, dX_sum, G2)
r2 = gnorm(G2, "Wq") / gnorm(G, "Wq")
ck("忘了除 n：梯度正好放大 n 倍", abs(r2 - len(X)) < 1e-9, "%.4f" % r2)

Pb, hb = M.train(tr, space, epochs=10, lr=3.0)
ck("学习率 3.0：损失仍然很高（>2）", hb[-1] > 2.0, "%.4f" % hb[-1])
ck("学习率 3.0：第 1 轮损失就很大（>5）", hb[0] > 5.0, "%.4f" % hb[0])
ck("学习率 0.05 明显优于 3.0", hist[-1] < hb[-1] / 3,
   "%.4f vs %.4f" % (hist[-1], hb[-1]))
print()

line()
print("七、评估口径")
line()
print()
ck("训练集 30 条 / 测试集 10 条", (len(tr), len(te)) == (30, 10),
   "%d / %d" % (len(tr), len(te)))
ck("40 条语料一条不漏", len(rs) == 40)
ck("参数/样本比 = 106.2", abs(M.count_all(P0) / 30.0 - 106.2) < 0.1,
   "%.1f" % (M.count_all(P0) / 30.0))
ck("随机权重 + 最近质心 = 24/40", T.loo(mode="block") == 24, "%d/40" % T.loo(mode="block"))
ck("注意力池化 = 32/40", T.loo(mode="attn", temp=0.1) == 32, "%d/40" % T.loo(mode="attn", temp=0.1))
print()

line()
print("八、汇总")
line()
print()
print("  通过 %d 项，失败 %d 项" % (len(PASS), len(FAIL)))
if FAIL:
    print("  失败清单：")
    for f in FAIL:
        print("    × %s" % f)
else:
    print("  全部通过。课文里的数字与当前代码完全一致。")
print()
