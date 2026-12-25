# -*- coding: utf-8 -*-
"""
day26_backward.py —— 梯度流：从最后一层传回第一层，还剩多少

第 25 课讲残差的时候，用的是一种「间接」的测法：
    给输入加一点扰动，看输出变多少（敏感度）。
    8 层无残差 0.0011，有残差 0.0314 —— 差 28 倍。

这一节换成「直接」的测法：**真梯度**。
    反向传播算出来的梯度，就是「这一层还收到多少指令」。
    梯度越小，这一层学得越慢；小到 0，就等于没在学。

这是本课最重要的一张体检表，因为它解释了「为什么你的模型训不动」。

四节：
  一、一句话的梯度分布：6 个矩阵各拿到多少
  二、梯度流：摞 1/2/4/8/12 层，第 1 层还剩多少
  三、残差 + 归一化：四个组合一起测（这里有意想不到的结果）
  四、为什么「只有残差」会归零

运行：python day26_backward.py
"""
import math

import day24_data as A
import day25_data as T
import day26_data as M

space, vocab, cnt = A.load_space()
P = M.make_params()

S = "包装结实，苹果一个没压坏，放心"
TK = A.tokens_of(S, space)
X = [space[w] for w in TK]


def line(ch="=", n=78):
    print(ch * n)


def gnorm(G):
    """一个梯度包的总长度"""
    total = 0.0
    for g in G.values():
        if isinstance(g[0], list):
            for row in g:
                total += sum(x * x for x in row)
        else:
            total += sum(x * x for x in g)
    return math.sqrt(total)


def sub_norm(G, key):
    """只算某一个参数的梯度长度"""
    g = G[key]
    if isinstance(g[0], list):
        return math.sqrt(sum(v * v for row in g for v in row))
    return math.sqrt(sum(v * v for v in g))


line()
print("一、一句话的梯度分布")
line()
print()
print("  留言：%s" % S)
print("  分词：%s（%d 个词）" % (" / ".join(TK), len(TK)))
print()
p, loss, cache = M.forward(X, P, 0)
G = M.backward(cache, P)
print("  前向：好评概率 %.6f，损失 %.6f" % (p[0], loss))
print("  反向：整个梯度包的长度 %.6f" % gnorm(G))
print()
print("  %-6s %-24s %-12s %s" % ("参数", "管什么", "梯度长度", "占比"))
print("  " + "-" * 66)
tot = gnorm(G) ** 2
rows = [("Wc", "分类头 16→2"), ("bc", "分类头偏置"),
        ("Wo", "注意力输出混合"), ("Wv", "内容 V 的变换"),
        ("Wq", "问句 Q 的变换"), ("Wk", "招牌 K 的变换"),
        ("W2", "前馈第二层 64→16"), ("W1", "前馈第一层 16→64"),
        ("b2", "前馈偏置 2"), ("b1", "前馈偏置 1")]
for k, desc in rows:
    n2 = sub_norm(G, k) ** 2
    print("  %-6s %-24s %-12.6f %.1f%%" % (k, desc, math.sqrt(n2), 100.0 * n2 / tot))
print()
print("  三个观察，都很重要：")
print("    ① 分类头（Wc 25.8%）+ 前馈第二层（W2 29.7%）拿走一半以上。")
print("       离损失越近的层，责任越直接，梯度越大 —— 这是所有网络的通病。")
print("    ② Wq / Wk 只有 0.1%，Wv 有 18.0% —— 差两个数量级。")
print("       原因：V 是「被搬运的内容」，直接进输出；")
print("             Q / K 只是「调节权重的旋钮」，要先经过 softmax 才起作用，")
print("             属于二阶影响，梯度自然小得多。")
print("       这解释了为什么注意力「学得慢」：旋钮太多，每个都不太受力。")
print("    ③ W1（6.1%）比 W2（29.7%）小 5 倍 —— 因为 W1 的梯度要穿过 ReLU，")
print("       而 ReLU 把一半隐单元归零了，那些位置的梯度直接变 0（见梯度校验那节）。")
print()

line()
print("二、梯度流：摞 1 / 2 / 4 / 8 / 12 层，第 1 层还剩多少")
line()
print()
print("  参数是共享的（同一个 P 反复用），所以每一层「用到参数时」的梯度可以分开算。")
print("  这里比的是：**最后一层的梯度长度 vs 第 1 层的梯度长度**。")
print()
print("  %-6s %-14s %-14s %-14s %s" % ("层数", "最后一层", "第 1 层", "比值", "第 1 层占总量"))
print("  " + "-" * 72)
for L in (1, 2, 4, 8, 12):
    _, _, c = M.forward(X, P, 0, layers=L)
    gs = M.backward_layers(c, P)
    last = gnorm(gs[-1])
    first = gnorm(gs[0])
    total = math.sqrt(sum(gnorm(g) ** 2 for g in gs))
    print("  %-6d %-14.6f %-14.6f %-14.4f %.1f%%"
          % (L, last, first, first / last if last else 0.0, 100.0 * first / total))
print()
print("  比值从 1.00 掉到 0.04（12 层，只剩 2.2%）—— 缓慢但确实在衰减。")
print("  这叫「梯度衰减」，是所有深层网络的宿命。")
print("  第三节要问的是：把这个衰减压住的，到底是残差还是归一化？")
print()

line()
print("三、残差 + 归一化：四个组合一起测（这里有意想不到的结果）")
line()
print()
print("  直觉会说：残差 = 梯度高速公路，没它梯度就消失。")
print("  真的这样吗？把残差和归一化各开各关，四个组合全测一遍：")
print()
print("  %-6s %-14s %-14s %-14s %-14s" % ("层数", "残差+归一化", "只有残差", "只有归一化", "两个都没有"))
print("  " + "-" * 74)
for L in (1, 2, 4, 8, 12):
    out = []
    for ur, ul in ((True, True), (True, False), (False, True), (False, False)):
        _, _, c = M.forward(X, P, 0, layers=L, use_res=ur, use_ln=ul)
        gs = M.backward_layers(c, P)
        out.append(gnorm(gs[0]))
    print("  %-6d %-14.4g %-14.4g %-14.4g %-14.4g" % (L, out[0], out[1], out[2], out[3]))
print()
print("  这张表推翻了「残差单独就能救梯度」这个说法。逐列读：")
print()
print("  【只有残差】（第 2 列）：1 层 16.7，2 层 14.8，4 层 4.4e-05，8 层 0。")
print("    梯度**直接归零**。原因不是「传不回去」，而是「数值先炸了」：")
print("    没有归一化，残差会把每层输出越加越大（第 25 课实测 16 层涨 202 万倍），")
print("    数字一爆，ReLU 被推到饱和区，梯度就没了。详见第四节。")
print()
print("  【只有归一化】（第 3 列）：3.79 → 1.03 → 7.95 → 25.5 → 0.95。")
print("    数字在剧烈抖动（相邻两层差 25 倍）。能训，但会时不时炸一次，")
print("    得靠调学习率、调裁剪阈值硬扛 —— 真实工程里这就叫「调参地狱」。")
print()
print("  【两个都有】（第 1 列）：4.68 → 4.08 → 0.68 → 0.13 → 0.025。")
print("    12 层只衰减 185 倍，而且平滑单调。这才叫「能训」。")
print()
print("  【两个都没有】（第 4 列）：3.23 → 1.76 → 0.19 → 0.15 → 0.023。")
print("    衰减 140 倍，比想象中好 —— 因为 16 维太小、ReLU 又砍掉一半，")
print("    反而没出现经典论文里那种「50 层完全学不动」。")
print()
print("  所以正确的结论是这一句：")
print("    **残差和归一化必须配对。单有残差会炸（梯度归零），单有归一化会抖。**")
print("    两个一起，梯度才能又稳又长地传回去。")
print()

line()
print("四、为什么「只有残差」会归零：看输出的长度")
line()
print()
print("  上面那列归零，根子在「数值爆炸」。直接量一下最后一层的平均向量长度：")
print()
print("  %-6s %-16s %-18s %s" % ("层数", "有归一化：长度", "无归一化：长度", "放大倍数"))
print("  " + "-" * 70)
for L in (1, 2, 4, 8):
    _, _, c1 = M.forward(X, P, 0, layers=L, use_ln=True)
    _, _, c0 = M.forward(X, P, 0, layers=L, use_ln=False)
    n1 = T.mean_norm(c1["blocks"][-1]["Z2n"])
    n0 = T.mean_norm(c0["blocks"][-1]["Z2n"])
    print("  %-6d %-16.4f %-18.4g %s" % (L, n1, n0, ("%.1f 倍" % (n0 / n1)) if n1 else "-"))
print()
print("  无归一化时，长度随层数指数上涨；有归一化时，恒等于 4.0000（= √16）。")
print("  数字一大，softmax 就饱和（第 25 课实测：×50 后权重变 0/0/1/0），")
print("  饱和之后梯度就是 0 —— 这就是「只有残差」那列归零的完整因果链：")
print()
print("      无归一化 → 残差层层叠加 → 数值指数爆炸 → softmax/ReLU 饱和 → 梯度 0")
print()

line()
print("五、为什么本课能训成（把三件事串起来）")
line()
print()
print("  一次训练能不能成，看三件事：")
print()
_, _, c = M.forward(X, P, 0)
gs = M.backward_layers(c, P)
print("    ① 梯度有没有传到（残差 + 归一化保证的）")
print("       → 本课一层，第 1 层梯度长度 %.4f，占总量 100%%" % gnorm(gs[0]))
print("    ② 梯度方向对不对（数值微分校验保证的，误差 1e-11）")
print("    ③ 梯度大小合不合适（学习率 + 裁剪保证的）")
print()
print("  三条都满足，参数就会动，损失就会降。剩下的事只跟**数据量**有关 ——")
print("  3186 个参数、39 条样本，模型会把训练集背下来，然后在新样本上瞎猜。")
print("  这就是下一节（day26_train.py / day26_curve.py）要量出来的东西。")
print()
