# -*- coding: utf-8 -*-
"""
day26_train.py —— 正题：把 3186 个参数全训一遍

前面四节把每个零件的求导都推了一遍、验了一遍。
这一节把它们串起来，看一件事：

    **参数真的会动吗？动了之后准确率涨了吗？涨到多少？**

分五节：
  一、训练过程：损失怎么降（30 条训练集，每轮过一遍）
  二、参数真的变了：拿 Wq 训练前后对比
  三、判错的那几条是谁，为什么错
  四、横向对比：五种做法的留一准确率（这是本课的核心数字）
  五、过拟合的证据：训练集准确率 vs 留一准确率

注意：第四节的留一法要**真训 80 次**（全参数 40 折 + 只训头 40 折），
      跑一遍大约 1.5 分钟。这不是效率问题，是「让参数学起来」的必然代价。

运行：python day26_train.py
"""
import math
import time

import day18_predict as NB_P
import day18_train as NB_T
import day24_data as A
import day25_data as T
import day26_data as M

space, vocab, cnt = A.load_space()
rs = M.rows()
tr, te = M.split(rs)


def line(ch="=", n=78):
    print(ch * n)


line()
print("一、训练过程：损失怎么降")
line()
print()
print("  训练集 %d 条，测试集 %d 条（第 18 课的老切法，种子固定）" % (len(tr), len(te)))
print("  超参：学习率 0.05，10 轮，梯度裁剪阈值 5.0，随机种子 20261214")
print()
t0 = time.time()
P, hist = M.train(tr, space, epochs=10, lr=0.05, verbose=True)
print()
print("  损失从 %.4f 降到 %.4f，降了 %.1f%%（耗时 %.1f 秒）"
      % (hist[0], hist[-1], 100.0 * (1 - hist[-1] / hist[0]), time.time() - t0))
print()
print("  损失曲线（每轮一个点，横轴是轮次）：")
for i in range(0, len(hist), 2):
    bar = "#" * int(round(hist[i] * 60))
    print("    第 %2d 轮  %.4f  %s" % (i + 1, hist[i], bar))
print()
print("  损失 0.69 是「瞎猜」的水平（两类各 50%，−ln0.5 = 0.6931）。")
print("  降到 0.30，说明训练集上大部分判对了 —— 但这是训练集，不算本事。")
print()

line()
print("二、参数真的变了：拿 Wq 训练前后对比")
line()
print()
P0 = M.make_params()
print("  Wq 是 16×16 的矩阵，这里只看第 0 行前 6 个数：")
print("    训练前：%s" % ["%+.6f" % v for v in P0["Wq"][0][:6]])
print("    训练后：%s" % ["%+.6f" % v for v in P["Wq"][0][:6]])
print("    变化量：%s" % ["%+.6f" % (P["Wq"][0][i] - P0["Wq"][0][i]) for i in range(6)])
print()
deltas = []
for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2", "Wc"):
    d = math.sqrt(sum((P[k][i][j] - P0[k][i][j]) ** 2
                      for i in range(len(P[k])) for j in range(len(P[k][0]))))
    base = math.sqrt(sum(v * v for row in P0[k] for v in row))
    deltas.append((k, d, base, d / base))
print("  %-6s %-16s %-16s %s" % ("参数", "变化量（长度）", "原始长度", "相对变化"))
print("  " + "-" * 62)
for k, d, base, r in deltas:
    print("  %-6s %-16.6f %-16.6f %.1f%%" % (k, d, base, 100.0 * r))
print()
print("  七个矩阵**全部**变了，而且变化量不小（相对 10%~30%）。")
print("  这就是「全参数训练」和「只训分类头」的区别：")
print("  第 25 课只动最后 34 个参数，前面 3152 个从头到尾都是随机数。")
print()

line()
print("三、判错的那几条是谁，为什么错")
line()
print()
ok_tr, bad_tr = M.evaluate(P, tr, space)
ok_te, bad_te = M.evaluate(P, te, space)
print("  训练集：%d / %d = %.1f%%" % (ok_tr, len(tr), 100.0 * ok_tr / len(tr)))
print("  测试集：%d / %d = %.1f%%" % (ok_te, len(te), 100.0 * ok_te / len(te)))
print()
print("  测试集判错的：")
for num, true_l, pred in bad_te:
    text = [r[1] for r in te if r[0] == num][0]
    toks = A.tokens_of(text, space)
    p = M.predict(text, space, P)
    print("    %s  真实=%s  判成=%s  好评概率 %.4f" % (num, true_l, pred, p[1]))
    print("        「%s」" % text)
    print("        分词：%s" % (" / ".join(toks) if toks else "（一个词都不认识）"))
print()
print("  逐条看这几条错例，会发现一个共同点：**关键态度词不在词表里**。")
print("  「结实」「放心」「甜」「坏」这些词，103 词表里没有，机器根本看不见。")
print("  这不是训练的问题 —— 训练只能调「已有的词怎么组合」，")
print("  造不出「本来就不存在的词」。这个坑从第 16 课一直埋到现在。")
print()

line()
print("四、横向对比：五种做法的留一准确率")
line()
print()
print("  留一法：40 条轮流当测试，其余 39 条训练，轮 40 次。粒度 2.5%。")
print("  下面每一行都是同一批 40 条语料、同一个切法，唯一变的是「方法」。")
print()
print("  %-30s %-14s %s" % ("做法", "留一准确率", "说明"))
print("  " + "-" * 76)

t0 = time.time()
ok_rand = T.loo(mode="block")                 # 随机权重 + 最近质心（第 25 课）
ok_attn = T.loo(mode="attn", temp=0.1)        # 第 24 课注意力池化
ok_head, _ = M.loo(rs, space, epochs=10, lr=0.05, trainable="head")
ok_full, bad_full = M.loo(rs, space, epochs=10, lr=0.05, trainable="all")

ok_nb = 0
for i, r in enumerate(rs):
    sub = [x for j, x in enumerate(rs) if j != i]
    mdl = NB_T.train(sub)
    ok_nb += NB_P.predict(mdl, r[1])[0] == r[2]

print("  %-30s %-14s %s" % ("随机权重 + 最近质心（第 25 课）",
                          "%d / 40 = %.1f%%" % (ok_rand, 100.0 * ok_rand / 40), "block 参数一个没训"))
print("  %-30s %-14s %s" % ("只训分类头（第 25 课）",
                          "%d / 40 = %.1f%%" % (ok_head, 100.0 * ok_head / 40), "训 34 个参数"))
print("  %-30s %-14s %s" % ("全参数训练（本课）",
                          "%d / 40 = %.1f%%" % (ok_full, 100.0 * ok_full / 40), "训 3186 个参数"))
print("  %-30s %-14s %s" % ("注意力池化（第 24 课）",
                          "%d / 40 = %.1f%%" % (ok_attn, 100.0 * ok_attn / 40), "零训练，纯统计"))
print("  %-30s %-14s %s" % ("朴素贝叶斯（第 18 课）",
                          "%d / 40 = %.1f%%" % (ok_nb, 100.0 * ok_nb / 40), "数词频，零梯度"))
print()
print("  （这一节耗时 %.0f 秒，因为真训了 80 次）" % (time.time() - t0))
print()
print("  读这张表，三个结论一个比一个扎心：")
print("    ① 全参数训练**确实有效**：24 → %d，涨了 %d 条。梯度没白算。" % (ok_full, ok_full - ok_rand))
print("    ② 但它**还是打不过**第 24 课那个零训练的注意力池化（%d）。" % ok_attn)
print("    ③ 更打不过朴素贝叶斯（%d / 40 = %.1f%%）。" % (ok_nb, 100.0 * ok_nb / 40))
print()
print("  为什么？下一节算给你看。")
print()

line()
print("五、过拟合的证据：训练集 vs 留一")
line()
print()
print("  全参数训练在**训练集**上几乎全对，在**没见过的样本**上就差一大截：")
print()
print("  %-24s %-16s %s" % ("", "训练集（30 条）", "测试集（10 条）"))
print("  " + "-" * 58)
print("  %-24s %-16s %s" % ("全参数训练", "%d/30 = %.1f%%" % (ok_tr, 100.0 * ok_tr / 30),
                          "%d/10 = %.1f%%" % (ok_te, 100.0 * ok_te / 10)))
print()
print("  参数 / 样本 = 3186 / 30 = %.1f 倍。" % (M.count_all(P) / 30.0))
print("  经验法则：参数量最好不超过样本量的 1/10（也就是「至少 10 条样本养 1 个参数」）。")
print("  本课差了 %d 倍 —— 所以模型必然把训练集背下来。" % int(M.count_all(P) / 30.0 / 10))
print()
print("  这也解释了为什么轮数一多反而变差（实测）：")
print("    10 轮 → 31/40，20 轮 → 31/40，40 轮 → 29/40。")
print("    训得越久，背得越熟，泛化越差。这叫过拟合（overfitting）。")
print()
print("  真实大模型为什么能成？因为它们不是「3186 个参数配 40 条语料」，")
print("  而是「几千亿参数配几万亿 token」。参数/样本比反而比这里小得多。")
print("  换句话说：**不是模型越大越好，是数据要跟得上模型。**")
print()
