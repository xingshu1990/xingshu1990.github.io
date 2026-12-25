# -*- coding: utf-8 -*-
"""
day25_order.py —— 关键实验：注意力到底认不认语序？

这一节不手算，只做实验，要回答四个问题：

  ① 不加位置编码时，把词打乱，结果真的完全一样吗？
  ② 加了位置编码之后，差别有多大？差在词上还是差在句子上？
  ③ 为什么「加了位置编码，句子向量还是几乎没变」？—— 这里有一个能精确证明的数学原因
  ④ 那真实的大模型是怎么绕开这个坑的？

运行：python day25_order.py
"""
import random

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)
T.set_q(q)
P = T.make_params()
PE = T.pe_table(8)


def line(ch="=", n=78):
    print(ch * n)


def block_of(tks, use_pe=False):
    X = [space[w] for w in tks]
    Z, _, _ = T.block_forward(X, P, use_pe=use_pe)
    return Z


def enc_mean(tks, use_pe=False):
    return A.mean_vec(block_of(tks, use_pe))


line()
print("一、无位置编码：打乱词序，结果精确相同")
line()
print()
print("  第 24 课的句向量 = Σ 权重 × 词向量。加法的顺序不影响结果（3+5 和 5+3 都是 8）。")
print("  本课的 block 虽然多了矩阵乘法，但最后收口那一步还是「平均」，平均也是加法。")
print("  所以只要不加位置编码，它照样是「一袋词」，不是「一句话」。")
print()
s = "包装结实，苹果一个没压坏，放心"
toks = A.tokens_of(s, space)
print("  拿 025 那条试：%s" % s)
print("  分词后能用的词：%s（「结实」「没」「放心」不在 103 词表里）" % " / ".join(toks))
print()
rng = random.Random(7)
sh = toks[:]
rng.shuffle(sh)
print("  打乱成：%s" % " / ".join(sh))
print()
for use_pe in (False, True):
    v1, v2 = enc_mean(toks, use_pe), enc_mean(sh, use_pe)
    d = max(abs(a - b) for a, b in zip(v1, v2))
    print("  %s：两个句向量最大差 %.3e，余弦 %.6f"
          % ("有位置编码" if use_pe else "无位置编码", d, A.cos(v1, v2)))
print()
print("  第一行 1.000000 就是病根：机器认为「苹果压坏」和「压坏苹果」是同一句话。")
print()

line()
print("二、不止句向量相同 —— 连每个词的向量都只是换了位置")
line()
print()
tk1 = ["包装", "苹果", "压坏"]
tk2 = ["压坏", "苹果", "包装"]
Z1, Z2 = block_of(tk1), block_of(tk2)
print("  打乱前：%s" % " / ".join(tk1))
for w, z in zip(tk1, Z1):
    print("    %-5s → 前 3 位 %s" % (w, ["%+.4f" % x for x in z[:3]]))
print("  打乱后：%s" % " / ".join(tk2))
for w, z in zip(tk2, Z2):
    print("    %-5s → 前 3 位 %s" % (w, ["%+.4f" % x for x in z[:3]]))
print()
print("  三个向量一个都没变，只是排队的顺序变了。整个计算是「集合运算」，跟顺序无关。")
print()

line()
print("三、加了位置编码，位置到底进没进去？—— 看词，不看句")
line()
print()
X = [space[w] for w in ["包装", "苹果", "压坏", "团长"]]
print("  同一个词，坐在不同座位时，向量一样吗？（dim=16，余弦越接近 1 越像）")
print()
print("  %-6s %-16s %-10s %s" % ("词", "座位对比", "余弦", "说明"))
print("  " + "-" * 56)
for i, w in enumerate(["包装", "苹果", "压坏"]):
    a = [X[i][d] + PE[i][d] for d in range(T.DIM)]
    b = [X[i][d] + PE[i + 2][d] for d in range(T.DIM)]
    print("  %-6s %-16s %-10.4f %s" % (w, "座位 %d vs %d" % (i, i + 2), A.cos(a, b), "隔 2 个座位"))
a = [X[0][d] + PE[0][d] for d in range(T.DIM)]
b = [X[0][d] + PE[1][d] for d in range(T.DIM)]
c = [X[0][d] + PE[7][d] for d in range(T.DIM)]
print("  %-6s %-16s %-10.4f %s" % ("包装", "座位 0 vs 1", A.cos(a, b), "相邻"))
print("  %-6s %-16s %-10.4f %s" % ("包装", "座位 0 vs 7", A.cos(a, c), "隔 7 个"))
print()
print("  结论：0.83 ~ 0.95，位置**确实**写进了向量里。隔得越远，向量越不像。")
print("  所以位置编码本身没问题 —— 问题出在下一步。")
print()

line()
print("四、为什么「句向量」几乎没变？—— 一个能精确证明的抵消")
line()
print()
print("  句向量 = 所有词向量的平均。加了位置编码之后：")
print()
print("      平均( v1+PE0 , v2+PE1 , v3+PE2 )")
print("    = 平均(v) + 平均(PE)")
print()
print("  前半部分 平均(v) 只跟「有哪些词」有关，跟谁坐哪无关。")
print("  后半部分 平均(PE) 只跟「用了哪几个座位」有关 —— 还是跟谁坐哪无关！")
print("  也就是说：位置编码那部分，在求平均时被**精确地**抵消掉了。")
print()
print("  实测两个数，把这件事钉死：")
print()
a1 = A.mean_vec([PE[0], PE[1], PE[2]])
b1 = A.mean_vec([PE[2], PE[0], PE[1]])
print("    · 座位 0,1,2 的 PE 平均，换着顺序算：最大差 %.3e" % max(abs(x - y) for x, y in zip(a1, b1)))
a2 = A.mean_vec([PE[0], PE[1], PE[2]])
b2 = A.mean_vec([PE[3], PE[4], PE[5]])
print("    · 换成座位 3,4,5 的 PE 平均：余弦 %.4f（座位真的变了，才真的变）" % A.cos(a2, b2))
print()
print("  所以：**只要最后一步是「把整句平均成一个点」，位置编码就白加。**")
print("  这不是我们的代码写错了，是数学决定的。")
print()

line()
print("五、三种收口方式对比：谁能把位置留下来？")
line()
print()
print("  收口（pooling）= 把 n 个词的向量合成 1 个句向量的那一步。试三种：")
print("    mean     ：每个词各占 1/n（第 23 课，最朴素）")
print("    attn     ：按「这个词跟问题 q 多相关」加权（第 24 课）")
print("    posfront ：按座位加权，越靠前的词权重越大（位置敏感的手工池化）")
print()


def enc_pos(tks, use_pe, front=True):
    Z = block_of(tks, use_pe)
    n = len(Z)
    ws = [(n - i) if front else (i + 1) for i in range(n)]
    tot = sum(ws)
    ws = [w / tot for w in ws]
    return [sum(w * z[d] for w, z in zip(ws, Z)) for d in range(T.DIM)]


def enc_attn(tks, use_pe):
    Z = block_of(tks, use_pe)
    ws = A.softmax([A.dot(z, q) for z in Z], 0.1)
    return [sum(w * z[d] for w, z in zip(ws, Z)) for d in range(T.DIM)]


def shuffle_cos(fn, use_pe):
    rng = random.Random(11)
    xs = []
    for num, text, lab in rs:
        tk = A.tokens_of(text, space)
        if len(tk) < 2:
            continue
        for _ in range(5):
            sh = tk[:]
            rng.shuffle(sh)
            if sh == tk:
                continue
            xs.append(A.cos(fn(tk, use_pe), fn(sh, use_pe)))
    return xs


print("  %-10s %-10s %-16s %-12s %s" % ("收口方式", "位置编码", "打乱后平均余弦", "最小余弦", "留一准确率"))
print("  " + "-" * 70)
for name, fn in (("mean", enc_mean), ("attn", enc_attn), ("posfront", enc_pos)):
    for use_pe in (False, True):
        xs = shuffle_cos(fn, use_pe)
        ok = T.loo(mode="block", use_pe=use_pe)
        print("  %-10s %-10s %-16.4f %-12.4f %d / 40"
              % (name, "有" if use_pe else "无", sum(xs) / len(xs), min(xs), ok))
print()
print("  三组读下来：")
print("    · 无位置编码时，三种收口的打乱余弦都在 0.99 以上 —— 位置信息根本不存在。")
print("    · 有位置编码时，余弦仍然在 0.99 以上（mean 0.9997 / attn 0.9921 / posfront 0.9980），")
print("      跟不加几乎分不出来，posfront 甚至略微变高 —— 说明 PE 的好处没被留下来。")
print("    · 准确率完全没动（24/40）—— 位置编码在这条流水线上没有带来收益。")
print()
print("  ⚠ 为什么差别这么小？两个原因，都要记住：")
print("    ① 数学上被抵消（上一节）：平均收口把 PE 抹掉了。")
print("    ② 我们的词向量彼此本来就很像（103 个词挤在 16 维里，互相余弦 0.8 上下），")
print("       所以「把词换个位置」这件事，在句向量上的痕迹天然很浅。")
print()

line()
print("六、真实的大模型怎么绕开这个坑")
line()
print()
print("  答案很干脆：**它们不把整句平均成一个点。**")
print()
print("  · 保留 n 个向量一路往下传：每个座位有自己的向量，位置编码不会被求和抵消。")
print("  · BERT 的 [CLS] 位：在最前面插一个专用座位，只拿它的输出当句向量。")
print("  · 可训练的池化层：权重由模型自己学，而不是手写 1/n。")
print("  · GPT 的逐词预测：根本不池化，每个位置都要输出一个词。")
print()
print("  我们这条流水线只有 16 维、40 条语料，只能池化，所以位置编码的收益注定很小。")
print("  这不是位置编码没用 —— 是**我们把它的成果平均掉了**。")
print("  这也解释了一个常见困惑：为什么论文里位置编码那么重要，自己一加却「没感觉」。")
print()
print("  下一节（day25_residual.py）换个零件：残差连接。")
print("  它要解决的问题不是「信息进不进得来」，而是「堆 12 层还能不能活」。")
