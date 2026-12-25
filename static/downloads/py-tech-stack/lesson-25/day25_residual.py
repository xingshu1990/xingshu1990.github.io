# -*- coding: utf-8 -*-
"""
day25_residual.py —— 零件二之一：残差连接（Residual Connection）

要解决的问题：
    一层 block 就已经够复杂了，可真实的 Transformer 是 12 层、24 层、96 层。
    把同样的运算重复几十遍，会发生什么？

先说三个生活场景，等会儿代码里会一一对应上：
  ① 传话游戏：一句话传 10 个人，最后一句跟原句往往毫无关系 —— 信息一层层被改写，最后面目全非。
  ② 装修：老师说「把墙刷一遍」。聪明的做法是「保留原来的墙，再刷一层」；
     笨的做法是「先拆了重砌」，一不小心把承重墙也拆了。
  ③ 抄作业：抄一遍可能抄错几个字；但如果你「在原来的答案上改」，最差也就是原来的分数。

残差的写法只有一行：
        Z = X + F(X)
「新的 = 旧的 + 改动的部分」。F 学不好（输出接近 0），Z 就等于 X，至少没变差。

本文件做三个实验：
  ① 堆 1/2/4/8/16 层，看向量长度会怎样（塌掉还是爆炸）
  ② 测「输入动一下，输出跟着动多少」（这就是梯度的直观版）
  ③ 堆层对准确率有没有帮助

运行：python day25_residual.py
"""
import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()

TK = ["包装", "苹果", "压坏", "团长"]
X0 = [space[w] for w in TK]


def line(ch="=", n=78):
    print(ch * n)


line()
print("一、先看不加残差、也不归一化：堆 16 层，向量会怎样")
line()
print()
print("  实验：同一句话的 4 个词向量，连续过 N 个 block，每层都打印「平均长度」。")
print("  如果长度一路掉到 0，说明信息被磨平了（传话游戏传没了）；")
print("  如果一路涨到几百万，说明数字在自我放大（雪球滚成雪崩）。")
print()
print("  %-8s %-16s %-16s %s" % ("层数", "无残差 平均长度", "有残差 平均长度", "倍数（相对输入 %.4f）" % T.mean_norm(X0)))
print("  " + "-" * 74)
for L in (1, 2, 4, 8, 16):
    z0, _ = T.stack(X0, P, L, use_pe=True, use_res=False, use_ln=False)
    z1, _ = T.stack(X0, P, L, use_pe=True, use_res=True, use_ln=False)
    print("  %-8d %-16.4f %-16.4f %.1f 倍"
          % (L, T.mean_norm(z0), T.mean_norm(z1), T.mean_norm(z1) / T.mean_norm(X0)))
print()
print("  两列数字讲了两件完全不同的事：")
print("    · 无残差：3.37 → 2.27，缓慢缩水。信息在层层改写里被磨掉（但不至于归零）。")
print("    · 有残差：8.86 → 2,029,662，16 层涨到输入的近 100 万倍。这就是「雪球」——")
print("      每层都把原来的自己加回来，加着加着就爆了。")
print()
print("  所以残差不是「越多越好」的补药。它单独用会爆，必须配一个刹车。")
print("  那个刹车就是下一节的层归一化。真实模型里这两个永远成对出现，")
print("  写成 Z = LayerNorm(X + F(X))，不是两个可选项，是一套。")
print()

line()
print("二、把刹车装上（加归一化），再看「信息传得动吗」")
line()
print()
print("  归一化会把每层输出强行拉回「平均 0、标准差 1」，长度就恒等于 √16 = 4.0000。")
print("  所以长度这个指标失效了 —— 得换个测法：**输入动一下，输出跟着动多少**。")
print()
print("  做法：把输入的第 1 个词的第 1 个数加 0.001，看输出句向量挪了多远；")
print("  挪的距离 ÷ 0.001 = 「敏感度」。敏感度越大，说明这条通路越通畅。")
print("  这正是「梯度」的直观版：梯度大的地方，参数改一点，结果就变很多，学得动；")
print("  梯度接近 0，参数怎么改结果都不变，等于学不动（这叫梯度消失）。")
print()

EPS = 1e-3


def sensitivity(layers, use_res):
    base, _ = T.stack(X0, P, layers, use_pe=True, use_res=use_res)
    b = A.mean_vec(base)
    tot = 0.0
    for d in range(T.DIM):
        X2 = [list(x) for x in X0]
        X2[0][d] += EPS
        z2, _ = T.stack(X2, P, layers, use_pe=True, use_res=use_res)
        v = A.mean_vec(z2)
        tot += A.norm([a - c for a, c in zip(v, b)]) / EPS
    return tot / T.DIM


print("  %-8s %-16s %-16s %s" % ("层数", "无残差 敏感度", "有残差 敏感度", "无残差衰减到"))
print("  " + "-" * 66)
s1 = sensitivity(1, False)
for L in (1, 4, 8, 16):
    a, b = sensitivity(L, False), sensitivity(L, True)
    print("  %-8d %-16.6f %-16.6f %.1f%%" % (L, a, b, 100.0 * a / s1))
print()
print("  这张表是本课最硬的一块证据：")
print("    · 无残差：1 层 0.1875，8 层只剩 0.0011 —— 掉到原来的 0.6%。")
print("      意思是：第 1 层的参数改了，第 8 层的输出几乎没反应。")
print("      网络堆得越深，前面几层越学不动 —— 这就是 2015 年之前深层网络训不起来的真原因。")
print("    · 有残差：1 层 0.1661，8 层还有 0.0314 —— 只掉到 19%。")
print("      因为 Z = X + F(X) 这条加法捷径，让「改动」可以绕过中间层直接送到后面。")
print()
print("  一句话总结：残差不是让模型更聪明，是让模型**还能被训练**。")
print()

line()
print("三、那准确率呢？（老实说：这里看不出好处）")
line()
print()
print("  %-8s %-14s %-14s" % ("层数", "无残差 准确率", "有残差 准确率"))
print("  " + "-" * 40)
for L in (1, 2, 4, 8):
    a = T.loo(mode="block", use_pe=True, layers=L, use_res=False)
    b = T.loo(mode="block", use_pe=True, layers=L, use_res=True)
    print("  %-8d %-14s %-14s" % (L, "%d / 40" % a, "%d / 40" % b))
print()
print("  数字在 21~31 之间乱跳，没有规律。为什么？")
print("    ① 权重是**随机**的，没训练过。随机矩阵堆两层，跟随机矩阵堆八层，")
print("       对「好评/差评」这种语义任务来说都是瞎猜，差别只是瞎猜的方式不同。")
print("    ② 40 条语料太少，2.5% 就是一格，抖一格根本不算信号。")
print()
print("  所以：残差的好处不在「这一次的准确率」，而在「能不能训起来」。")
print("  我们这个 40 条的小实验没有训练环节，自然看不到它的好处 ——")
print("  这跟「残差没用」是两件事，别混。")
print()

line()
print("四、把公式写清楚，别只记名字")
line()
print()
print("  一层 block 的完整公式（Post-LN 写法，和 2017 年那篇论文一致）：")
print()
print("      Y  = 自注意力(X)              词与词之间传话")
print("      Z1 = LayerNorm(X + Y)         残差 + 归一化")
print("      F  = ReLU(Z1·W1 + b1)·W2 + b2 每个词自己变个形")
print("      Z2 = LayerNorm(Z1 + F)        又一次残差 + 归一化")
print()
print("  三个细节：")
print("    · 残差加的是「这一层的输入」，不是「最初的词向量」。所以每层都有自己的基准。")
print("    · 归一化放在加法**之后**（Post-LN）。后来的大模型多用 Pre-LN（先归一化再进子层），")
print("      训练更稳，但结构思想一样。")
print("    · 加法的前提是**形状完全一样**：X 和 Y 都必须是「词数 × 16」。")
print("      这也是 Transformer 里所有子层都保持维度不变的真正原因 —— 为了能加。")
print()
print("  ⚠ 最常犯的错：把两个长度不一样的向量硬加。")
print("     Python 里 [1,2,3] + [1,2] 不会报错，会得到 [1,2,3,1,2] ——")
print("     加法变成了「拼接」，形状悄悄变了，后面全乱。这是本课第一个静默错。")
print()

line()
print("五、一句话带走")
line()
print()
print("  残差 = 「新的 = 旧的 + 改动」。")
print("  它解决的不是「更准」，而是「更深还能训」。")
print("  它必须和归一化配对：不配归一化会爆（16 层 200 万倍），不配残差会衰减（敏感度掉到 0.6%）。")
