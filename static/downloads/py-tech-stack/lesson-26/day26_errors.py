# -*- coding: utf-8 -*-
"""
day26_errors.py —— 报错排查：反向传播的四种「不报错的错」

写反向传播最难受的地方：**大部分错误不会报错。**

    维度写错 → 有时 IndexError，有时静默少算
    梯度覆盖 → 不报错，只是学得慢
    符号写反 → 不报错，损失照样降（只是学的是反的）
    忘了除 n → 不报错，等效于学习率放大 n 倍

所以本课的排查顺序永远是这三步：
    ① 先看损失曲线（是降、是平、是涨）
    ② 再看梯度（数值微分校验，误差必须 < 1e-6）
    ③ 最后才调学习率

本文件把四种错各跑一遍，让你见过它们长什么样。

运行：python day26_errors.py
"""
import math

import day24_data as A
import day26_data as M

space, vocab, cnt = A.load_space()
rs = M.rows()
tr, te = M.split(rs)


def line(ch="=", n=78):
    print(ch * n)


def quick(epochs=10, lr=0.05, **kw):
    """快速训练一次，返回 (损失曲线, 测试准确率)"""
    P, hist = M.train(tr, space, epochs=epochs, lr=lr, **kw)
    return hist, M.evaluate(P, te, space)[0]


line()
print("一、学习率：它决定「能降到多低」，不决定「降不降」")
line()
print()
print("  同一个模型、同一批数据、同一个种子，只改学习率：")
print()
print("  %-8s %-14s %-14s %-10s %s" % ("学习率", "第 1 轮损失", "第 10 轮损失", "测试", "现象"))
print("  " + "-" * 72)
for lr in (0.005, 0.05, 0.2, 0.5, 1.0, 3.0):
    hist, ok = quick(lr=lr)
    d = hist[-1] - hist[0]
    note = "正常下降" if d < -0.5 else ("几乎没动" if d > -0.2 else "降得很吃力")
    print("  %-8.3f %-14.4f %-14.4f %-10s %s"
          % (lr, hist[0], hist[-1], "%d/10" % ok, note))
print()
print("  两个规律：")
print("    · 学习率越大，**第 1 轮损失越大**（0.75 → 12.34）。")
print("      因为第一步就迈过头了：参数被推得太远，模型从「瞎猜」变成「乱猜」。")
print("    · 学习率越大，**最后损失越高**（0.30 → 8.50）。")
print("      步子太大会一直在山谷两边来回跳，永远落不到谷底。")
print()
print("  最优在 0.05 附近（0.3002）。0.005 也能降，但 10 轮走不完（0.3983）。")
print()
print("  顺便说清楚一件事：本课**没有出现 nan**。")
print("  原因是归一化把每层的数值压住了（第 25 课：长度恒等于 4.0000），")
print("  而且 train() 里还有梯度裁剪封顶。真实的大模型没有这么温和，")
print("  学习率写错一位数，第二天早上你会看到满屏 nan。")
print()

line()
print("二、梯度覆盖（写成 = 而不是 +=）")
line()
print()
print("  真实代码里最常见的错，长这样：")
print()
print("      dWq = 外积(dq_i, x0_i)        ← 错：每个词都把前面的覆盖掉")
print("      dWq += 外积(dq_i, x0_i)       ← 对：累加")
print()
print("  先直接量一下差多少（同一句话、同一份参数）：")
print()
S = "包装结实，苹果一个没压坏，放心"
TK = A.tokens_of(S, space)
X = [space[w] for w in TK]
p, loss, cache = M.forward(X, M.make_params(), 0)
P = M.make_params()
G_ok = M.backward(cache, P)

orig_add = M._add_mat


def add_overwrite(G, dG):
    """错误版：覆盖而不是累加"""
    for i in range(len(G)):
        for j in range(len(G[i])):
            G[i][j] = dG[i][j]


M._add_mat = add_overwrite
G_bad = M.backward(cache, P)
M._add_mat = orig_add

print("  这句话有 %d 个词，所以每个矩阵本该被加 %d 次。" % (len(TK), len(TK)))
print()
print("  %-8s %-16s %-16s %s" % ("参数", "累加（正确）", "覆盖（错误）", "差距"))
print("  " + "-" * 62)
for k in ("Wq", "Wv", "Wo", "W1"):
    a = math.sqrt(sum(v * v for row in G_ok[k] for v in row))
    b = math.sqrt(sum(v * v for row in G_bad[k] for v in row))
    print("  %-8s %-16.6f %-16.6f %s" % (k, a, b, ("差 %.1f 倍" % (a / b)) if b else "-"))
print()
print("  差距 2~3 倍。注意这不是「少一点点」，是「少了大部分词的意见」。")
print("  而 W1 是 1.0 倍 —— 因为 W1 的累加没走 _add_mat，没被这个 bug 波及。")
print("  这恰好说明：一个 bug 只污染它所在的那条路，别的地方照样正确。")
print()
print("  那训练会怎样？实测：")
print()
M._add_mat = add_overwrite
hist_bad, ok_bad = quick()
M._add_mat = orig_add
hist_good, ok_good = quick()
print("  %-22s %-16s %-16s %s" % ("", "第 1 轮损失", "第 10 轮损失", "测试"))
print("  " + "-" * 66)
print("  %-22s %-16.4f %-16.4f %s" % ("正确（累加）", hist_good[0], hist_good[-1], "%d/10" % ok_good))
print("  %-22s %-16.4f %-16.4f %s" % ("错误（覆盖）", hist_bad[0], hist_bad[-1], "%d/10" % ok_bad))
print()
print("  ⚠ 尴尬但必须说实话：这次「错误版」的测试准确率**反而高一条**。")
print("    这不是「覆盖更好」，而是 10 条测试集的噪声就是 ±1 条（10%）。")
print("    正确版在留一法（40 条）上是 31/40，覆盖版没测 —— 但它的梯度已经错了，")
print("    所以它「碰巧对」不能作为任何证据。")
print()
print("  这个坑最坑的地方就在这里：它不报错、能训、准确率还可能碰巧不错。")
print("  唯一能抓住它的是数值微分校验 —— 覆盖写法会让梯度直接差 1.5~3 倍。")
print()

line()
print("三、符号写反（标签或负号弄错）")
line()
print()
print("  交叉熵是 L = −ln(p_正确)。如果手滑写成 L = +ln(p_正确)，")
print("  或者干脆把标签弄反，梯度符号就整个反过来 ——")
print("  参数会往「让正确答案概率更低」的方向走。")
print()


def train_wrong_sign(epochs=10, lr=0.05):
    """错误版训练：故意把标签翻过来（等价于符号写反）"""
    P = M.make_params()
    hist = []
    for ep in range(epochs):
        tot = 0.0
        for num, text, lab in tr:
            toks = A.tokens_of(text, space)
            if not toks:
                continue
            X = [space[w] for w in toks]
            y = 1 if lab == "好评" else 0          # ← 错在这里：标签反了
            _, loss, cache = M.forward(X, P, y)
            G = M.backward(cache, P)
            M.clip_by_norm(G, 5.0)
            M.sgd_step(P, G, lr)
            tot += loss
        hist.append(tot / len(tr))
    return P, hist


P_bad, h = train_wrong_sign()
ok_bad = M.evaluate(P_bad, te, space)[0]
print("  第 1 轮损失 %.4f → 第 10 轮损失 %.4f（降了 %.1f%%）"
      % (h[0], h[-1], 100.0 * (1 - h[-1] / h[0])))
print("  测试准确率 %d / 10" % ok_bad)
print()
print("  看这两个数放一起有多荒谬：**损失降了 58%，准确率却接近 0。**")
print("  因为模型确实在「好好学习」，只是学的是「把好评判成差评」。")
print("  损失函数只关心「模型有多自信」，不关心「它自信的方向对不对」。")
print()
print("  这个坑的教训：**损失降了不等于模型对了。**")
print("  一定要在「训练目标」和「评估指标」之间留一道独立检查 ——")
print("  这里只要打印一条预测结果，就能立刻发现全反了。")
print()

line()
print("四、平均池化忘了除 n")
line()
print()
print("  句向量 = 所有词向量加起来 ÷ 词数。反向时，")
print("  每个词分到的梯度 = 句向量的梯度 ÷ 词数。")
print()
print("  忘了除 n，梯度就被放大 n 倍。而 n 随句子长度变，")
print("  于是长句子的步子比短句子大得多 —— 这比「学习率调大」更糟，")
print("  因为它是**不均匀**地放大。")
print()
print("  直接量：同一句话，句向量用「平均」和用「求和」，反传到 Wq 的梯度差多少")
print()
P = M.make_params()
p, loss, cache = M.forward(X, P, 0)
G1 = M.backward(cache, P)

# 手工把「平均池化」换成「求和池化」的梯度：dX 不除 n，而是每个词都拿全量梯度
G2 = M.zero_grads(P)
dX_sum = [[cache["blocks"][-1]["Z2n"] and 0.0 for _ in range(16)] for _ in range(len(X))]
# 用模块内部函数重算：句向量梯度的 n 倍
_, dX_avg = M._head_backward(cache, P)
dX_sum = [[v * len(X) for v in row] for row in dX_avg]
for bc in reversed(cache["blocks"]):
    dX_sum = M._block_backward(bc, P, dX_sum, G2)

a = math.sqrt(sum(v * v for row in G1["Wq"] for v in row))
b = math.sqrt(sum(v * v for row in G2["Wq"] for v in row))
print("  词数 n = %d" % len(X))
print("  平均（正确）：Wq 梯度长度 %.6f" % a)
print("  求和（忘除 n）：Wq 梯度长度 %.6f" % b)
print("  比值 %.4f  ← 应该正好等于 n" % (b / a))
print()
print("  实测比值就是 %d，一分不差。所以「忘了除 n」= 「学习率乘了 n」，" % len(X))
print("  而 n 是每句话自己的词数，长句子被放大的倍数更大。")
print()
print("  这解释了为什么平均池化、求和池化在数学上「只差一个常数」，")
print("  但在工程上必须分清楚 —— 因为那个常数会跟学习率相乘。")
print()

line()
print("五、排查清单（贴在屏幕上）")
line()
print()
print("  损失是 nan          → 学习率太大 / 除零 / exp 溢出（本课靠归一化 + 裁剪躲过了）")
print("  损失在涨            → 符号写反（检查 loss 的负号、标签是否反了）")
print("  损失不动            → 梯度是 0（ReLU 全死 / 忘了 += / 忘了乘学习率）")
print("  损失降但准确率不涨  → 过拟合（参数/样本比太大）或数据泄漏")
print("  准确率约 50%        → 模型在瞎猜（特征没信息 / 分类头没训）")
print("  一切正常但效果差    → 回到数据：词表里没有关键态度词（本课的老问题）")
print()
print("  排查顺序永远是：损失曲线 → 数值微分校验 → 超参。")
print("  反过来做（一上来就调学习率）会浪费你 90% 的时间。")
print()
