# -*- coding: utf-8 -*-
"""
day25_check.py —— 本课自检：45 项，全过才算这节课真的跑通了

为什么要写这个：本课数字多，任何一个环节改动了（换随机种子、改维度），
后面所有结论都会变。这个脚本把「应该成立的事实」逐条断言一遍，
任何一条挂了，立刻知道是哪一块坏了。

运行：python day25_check.py
"""
import math
import random

import day24_data as A
import day25_data as T

OK, FAIL = 0, 0


def ck(name, cond, detail=""):
    global OK, FAIL
    if cond:
        OK += 1
        print("  [OK] %s %s" % (name, detail))
    else:
        FAIL += 1
        print("  [XX] %s %s" % (name, detail))


space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()

print("=" * 78)
print("一、位置编码")
print("=" * 78)
pe = T.pe_table(50)
ck("每个座位长度恒为 √8", all(abs(A.norm(pe[i]) - math.sqrt(8)) < 1e-12 for i in range(50)))
ck("座位 0 是 [0,1,0,1,...]", pe[0] == [0.0 if i % 2 == 0 else 1.0 for i in range(T.DIM)])
d1 = A.dot(pe[0], pe[1])
d2 = A.dot(pe[5], pe[6])
ck("点积只看距离（距离 1 的两对相等）", abs(d1 - d2) < 1e-12, "%.6f vs %.6f" % (d1, d2))
d8 = A.dot(pe[0], pe[8])
ck("距离越大点积越小", d8 < d1, "距离 8 时 %.4f" % d8)
ck("相邻座位可用固定旋转得到", T.pe_rotate_error() < 1e-12, "误差 %.2e" % T.pe_rotate_error())
ck("sin 吃弧度不吃角度", abs(math.sin(1.0) - 0.8414709848) < 1e-9)
ck("pe_table 长度可控", len(T.pe_table(7)) == 7)

print()
print("=" * 78)
print("二、归一化")
print("=" * 78)
v = [0.2, -0.1, 0.5, 0.0]
ln = T.layernorm(v)
m1, s1 = T.stats(ln)
ck("归一化后平均为 0", abs(m1) < 1e-12)
ck("归一化后标准差接近 1", abs(s1 - 1) < 1e-3, "%.6f（eps 造成）" % s1)
ck("方差为 0 时不崩", all(x == 0.0 for x in T.layernorm([2.0] * 16)))
ck("余弦对缩放免疫", abs(A.cos(v, [50 * x for x in v]) - 1.0) < 1e-12)
sc = A.softmax([50 * x for x in [0.20, -0.10, 0.50, 0.00]], 1.0)
ck("缩放 50 倍后 softmax 饱和", max(sc) > 0.999, "最大权重 %.4f" % max(sc))

print()
print("=" * 78)
print("三、矩阵与参数量")
print("=" * 78)
y = T.matvec(P["W1"], [1.0] * T.DIM)
ck("W1 输出 64 维", len(y) == T.D_FF)
ck("单 block 参数量 = 3152", T.count_params(P) == 3152, "实际 %d" % T.count_params(P))
ffn = T.DIM * T.D_FF + T.D_FF + T.D_FF * T.DIM + T.DIM
ck("前馈占比 67.5%", abs(100.0 * ffn / 3152 - 67.5) < 0.05, "%.1f%%" % (100.0 * ffn / 3152))

W1, W2 = P["W1"], P["W2"]
M = [[sum(W2[i][k] * W1[k][j] for k in range(T.D_FF)) for j in range(T.DIM)] for i in range(T.DIM)]
x = [space[w] for w in ["包装", "苹果", "压坏", "团长"]][0]
two = T.matvec(W2, T.matvec(W1, x))
one = T.matvec(M, x)
ck("无 ReLU 时两层等价于一层", max(abs(a - b) for a, b in zip(two, one)) < 1e-12)
hr = T.relu_vec(T.matvec(W1, x))
ck("加 ReLU 后不再等价", max(abs(a - b) for a, b in zip(T.matvec(W2, hr), one)) > 0.01)

print()
print("=" * 78)
print("四、自注意力")
print("=" * 78)
X = [space[w] for w in ["包装", "苹果", "压坏"]]
Y, Aw = T.self_attention(X, P, 1.0)
ck("注意力输出词数不变", len(Y) == 3)
ck("每行权重和为 1", all(abs(sum(row) - 1.0) < 1e-12 for row in Aw))
ck("权重非负", all(x >= 0 for row in Aw for x in row))
ck("输出维度不变", len(Y[0]) == T.DIM)

bad, ratio = 0, 0.0
for num, text, lab in rs:
    tk = A.tokens_of(text, space)
    if not tk:
        continue
    Xi = [space[w] for w in tk]
    Vi = T.matmat(P["Wv"], Xi)
    Qi = T.matmat(P["Wq"], Xi)
    Ki = T.matmat(P["Wk"], Xi)
    mx = max(A.norm(v) for v in Vi)
    for i in range(len(Xi)):
        s = [A.dot(Qi[i], Ki[j]) / T.SQRT_DIM for j in range(len(Xi))]
        a = A.softmax(s, 1.0)
        yy = [sum(a[j] * Vi[j][d] for j in range(len(Xi))) for d in range(T.DIM)]
        if A.norm(yy) > mx + 1e-9:
            bad += 1
        ratio = max(ratio, A.norm(yy) / mx)
ck("注意力输出不超过最长 V（凸组合）", bad == 0, "40 条 0 次违反，最大比值 %.4f" % ratio)

print()
print("=" * 78)
print("五、语序敏感性")
print("=" * 78)


def enc_tokens(tk, use_pe):
    Z, _, _ = T.block_forward([space[w] for w in tk], P, use_pe=use_pe)
    return A.mean_vec(Z)


tk = ["包装", "苹果", "压坏"]
sh = ["压坏", "包装", "苹果"]
c0 = A.cos(enc_tokens(tk, False), enc_tokens(sh, False))
ck("无位置编码：打乱后完全相同", abs(c0 - 1.0) < 1e-12, "余弦 %.10f" % c0)
c1 = A.cos(enc_tokens(tk, True), enc_tokens(sh, True))
ck("有位置编码：打乱后不同", c1 < 0.99999, "余弦 %.6f" % c1)

a = [space["包装"][d] + pe[0][d] for d in range(T.DIM)]
b = [space["包装"][d] + pe[7][d] for d in range(T.DIM)]
ck("同一词不同座位向量不同", A.cos(a, b) < 0.99, "座位 0 vs 7 余弦 %.4f" % A.cos(a, b))
mean_pe_1 = A.mean_vec([pe[0], pe[1], pe[2]])
mean_pe_2 = A.mean_vec([pe[2], pe[0], pe[1]])
ck("PE 的平均与顺序无关", max(abs(x - y) for x, y in zip(mean_pe_1, mean_pe_2)) < 1e-15)

print()
print("=" * 78)
print("六、残差与堆层")
print("=" * 78)
X4 = [space[w] for w in ["包装", "苹果", "压坏", "团长"]]
z_nr, _ = T.stack(X4, P, 16, use_pe=True, use_res=False, use_ln=False)
z_r, _ = T.stack(X4, P, 16, use_pe=True, use_res=True, use_ln=False)
base_norm = T.mean_norm(T.add_pe(X4, 1.0))
ck("无残差 16 层长度缩水", T.mean_norm(z_nr) < base_norm, "%.4f → %.4f" % (base_norm, T.mean_norm(z_nr)))
ck("有残差 16 层长度爆炸", T.mean_norm(z_r) > 1e6, "%.1f" % T.mean_norm(z_r))
z_ln, _ = T.stack(X4, P, 16, use_pe=True, use_res=True, use_ln=True)
ck("加归一化后长度稳定在 4", abs(T.mean_norm(z_ln) - 4.0) < 1e-4, "%.6f（eps 造成）" % T.mean_norm(z_ln))


def sens(layers, use_res):
    base, _ = T.stack(X4, P, layers, use_pe=True, use_res=use_res)
    b = A.mean_vec(base)
    tot = 0.0
    for d in range(T.DIM):
        X2 = [list(v) for v in X4]
        X2[0][d] += 1e-3
        z2, _ = T.stack(X2, P, layers, use_pe=True, use_res=use_res)
        tot += A.norm([p - q for p, q in zip(A.mean_vec(z2), b)]) / 1e-3
    return tot / T.DIM


s_nr = sens(8, False)
s_r = sens(8, True)
ck("8 层：有残差敏感度显著更高", s_r > 10 * s_nr, "%.6f vs %.6f" % (s_r, s_nr))

print()
print("=" * 78)
print("七、准确率（留一法 40 条）")
print("=" * 78)
ck("平均池化 = 26/40", T.loo(mode="mean") == 26, "实际 %d" % T.loo(mode="mean"))
ck("注意力池化 = 32/40", T.loo(mode="attn", temp=0.1) == 32, "实际 %d" % T.loo(mode="attn", temp=0.1))
ck("block（随机权重）= 24/40", T.loo(mode="block", use_pe=True) == 24, "实际 %d" % T.loo(mode="block", use_pe=True))
ck("block 无 PE 也是 24/40", T.loo(mode="block", use_pe=False) == 24)

print()
print("=" * 78)
print("八、Python 语言层面的坑")
print("=" * 78)
ck("zip 按最短截断", [x + y for x, y in zip([1, 2, 3], [10, 20])] == [11, 22])
ck("list 的 + 是拼接", [1, 2] + [3] == [1, 2, 3])
ck("softmax 平移不变", max(abs(a - b) for a, b in zip(A.softmax([0, 1, 2]), A.softmax([100, 101, 102]))) < 1e-12)
ck("softmax 大数不溢出", abs(sum(A.softmax([800, 801, 802])) - 1.0) < 1e-12)
try:
    [x / 0.0 for x in [1.0]]
    ck("除零会报错", False)
except ZeroDivisionError:
    ck("除零会报错", True)
ck("layernorm 遇常数不崩", all(x == 0.0 for x in T.layernorm([5.0] * 16)))

print()
print("=" * 78)
print("九、文件与可复现性")
print("=" * 78)
import os
ck("报告已生成", os.path.exists("Transformer骨架报告.md"),
   "%d 字节" % (os.path.getsize("Transformer骨架报告.md") if os.path.exists("Transformer骨架报告.md") else 0))
P2 = T.make_params(seed=T.SEED)
ck("固定种子 → 参数可复现", P2["Wq"][0][0] == P["Wq"][0][0])
P3 = T.make_params(seed=999)
ck("换种子 → 参数不同", P3["Wq"][0][0] != P["Wq"][0][0])
ck("40 条语料 / 30 训练 / 10 测试", len(rs) == 40 and len(tr) == 30 and len(te) == 10)
ck("词表 103 词 / 16 维", len(space) == 103 and len(space["包装"]) == 16)

print()
print("=" * 78)
print("自检结果：%d 项通过，%d 项失败" % (OK, FAIL))
print("=" * 78)
if FAIL:
    raise SystemExit(1)
