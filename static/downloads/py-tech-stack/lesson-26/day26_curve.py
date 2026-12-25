# -*- coding: utf-8 -*-
"""
day26_curve.py —— 语料条数 → 准确率：到底要多少条才够

上一节测出一个尴尬的数字：全参数训练留一法 31/40 = 77.5%，
而第 18 课的朴素贝叶斯留一法是 33/40 = 82.5%。

差 5 个点。这 5 个点怎么补？两条路：
    ① 加数据（这一节要测的）
    ② 改方法（把词表补上、把否定处理好 —— 那是后面的事）

本节只回答一个问题：**多加多少条语料，才能追上 82.5%？**

三个关键设计（不做好这三个，曲线全是噪声）：

  ① 必须用「全批量」训练（batch="full"）
     随机梯度下降每轮的打乱顺序都不同，同一个 n 跑两次能差 5 条。
     全批量是确定性的：同样的数据、同样的种子 → 一模一样的结果。

  ② 必须用 5 折交叉验证，不能用「30 训练 / 10 测试」
     10 条测试集的粒度是 10%，噪声 ±1 条就 ±10 个点，根本看不出趋势。
     5 折 = 40 条全用上，粒度 2.5%，和留一法一个精度。

  ③ 必须固定测试折，只改训练条数
     否则「训练多了」和「测试集换人了」两件事混在一起，没法归因。

运行：python day26_curve.py   （约 70 秒，因为它要真训 30 次）
"""
import random
import time

import day18_predict as NB_P
import day18_train as NB_T
import day24_data as A
import day26_data as M

space, vocab, cnt = A.load_space()
rs = M.rows()

SIZES = (5, 10, 15, 20, 26, 32)
EPOCHS = 40
FOLDS = 5


def line(ch="=", n=78):
    print(ch * n)


# 固定切 5 折：先打乱一次，然后轮流发牌
idx = list(range(len(rs)))
random.Random(42).shuffle(idx)
folds = [idx[i::FOLDS] for i in range(FOLDS)]


def cv_score(n, epochs=EPOCHS):
    """
    5 折交叉验证：每一折拿 8 条当测试，其余 32 条里取前 n 条当训练。
    返回 (总判对数, 每折明细, 平均训练集准确率)
    """
    oks, tracc = [], []
    for f in folds:
        fs = set(f)
        tr = [rs[i] for i in idx if i not in fs]
        te = [rs[i] for i in f]
        sub = tr[:n]                       # 固定取前 n 条，不用随机抽样
        P, _ = M.train(sub, space, epochs=epochs, lr=0.05, batch="full")
        oks.append(M.evaluate(P, te, space)[0])
        tracc.append(M.evaluate(P, sub, space)[0] / n)
    return sum(oks), oks, sum(tracc) / len(tracc)


line()
print("一、朴素贝叶斯在同一个 5 折上的成绩（当标尺）")
line()
print()
nb_ok = 0
nb_folds = []
for f in folds:
    fs = set(f)
    tr = [rs[i] for i in idx if i not in fs]
    te = [rs[i] for i in f]
    mdl = NB_T.train(tr)
    ok = sum(1 for num, text, lab in te if NB_P.predict(mdl, text)[0] == lab)
    nb_ok += ok
    nb_folds.append(ok)
print("  每折判对：%s" % nb_folds)
print("  合计 %d / 40 = %.1f%%" % (nb_ok, 100.0 * nb_ok / 40))
print()
print("  注意这个数和课文里说的「90%」不是一回事：")
print("    第 18 课的 90% 是「10 条测试集」上的数字，粒度 10%，运气好一条就是 100%。")
print("    换成 40 条的交叉验证，真实水平只有 80%。")
print("  所以本节的目标是 80%，不是 90%。**先对齐口径，再谈追不追得上。**")
print()

line()
print("二、曲线：训练条数 → 准确率")
line()
print()
print("  训练条数  交叉验证准确率        每折判对      训练集准确率   参数/样本")
print("  " + "-" * 76)
results = []
t0 = time.time()
for n in SIZES:
    ok, oks, tracc = cv_score(n)
    results.append((n, ok, oks, tracc))
    print("  %-9d %-22s %-14s %-14s %.1f"
          % (n, "%d/40 = %.1f%%" % (ok, 100.0 * ok / 40), str(oks), "%.1f%%" % (100 * tracc),
             M.count_all(M.make_params()) / n))
print()
print("  （耗时 %.0f 秒，真训了 %d 次）" % (time.time() - t0, len(SIZES) * FOLDS))
print()
print("  画成条形图看得更清楚（每格 = 1 条判对）：")
print()
for n, ok, oks, tracc in results:
    print("    n=%-3d %s %d/40" % (n, "#" * ok + "." * (40 - ok), ok))
print()
print("  整体在涨（62.5% → 77.5%），但中间会来回跳：")
print("  15 条之后就在 72~80 之间震荡，看不出明显上升趋势。")
print("  这不是脚本写错了，是**样本太少，噪声比信号大**：")
print("  每折只有 8 条，判对判错一条就是 12.5 个点。")
print("  所以第三节换一个更稳的指标来看 —— 过拟合差距。")
print()

line()
print("三、过拟合差距：数据越多，差距越小（这是最干净的信号）")
line()
print()
print("  训练集准确率 - 交叉验证准确率 = 过拟合差距。")
print("  这个差越大，说明模型「背得越熟、泛化越差」。")
print()
print("  %-10s %-16s %-16s %s" % ("训练条数", "训练集准确率", "交叉验证", "过拟合差距"))
print("  " + "-" * 66)
for n, ok, oks, tracc in results:
    print("  %-10d %-16s %-16s %+.1f 个点"
          % (n, "%.1f%%" % (100 * tracc), "%.1f%%" % (100.0 * ok / 40),
             100 * (tracc - ok / 40.0)))
print()
print("  看这一列：从 +37.5 掉到 +7.5 附近，中间有一次小反弹（9.0 → 13.5）。")
print("  整体趋势非常明确：**数据越多，背答案的空间越小。**")
print("  这是本课最扎实的一条结论 —— 它比第二节那张曲线干净得多，")
print("  因为「训练集准确率」和「交叉验证准确率」是一起算出来的，噪声会互相抵消。")
print("  一句话：数据越少，模型越是在「背答案」；数据一多，它才开始「学规律」。")
print()
print("  也解释了为什么 n=5 时训练集是 100%（5 条全对）：")
print("  3186 个参数背 5 条样本，比喝水还容易；但交叉验证只有 62.5%。")
print()

line()
print("四、那到底要多少条才能追上朴素贝叶斯")
line()
print()
best = max(results, key=lambda r: r[1])
best_n, best_ok = best[0], best[1]
print("  %-30s %-16s %s" % ("", "交叉验证准确率", "参数量"))
print("  " + "-" * 66)
print("  %-30s %-16s %s" % ("朴素贝叶斯（零梯度）",
                          "%d/40 = %.1f%%" % (nb_ok, 100.0 * nb_ok / 40), "约 150 个"))
print("  %-30s %-16s %s" % ("全参数训练（32 条）",
                          "%d/40 = %.1f%%" % (results[-1][1], 100.0 * results[-1][1] / 40), "3186 个"))
print("  %-30s %-16s %s" % ("全参数训练（最高点 n=%d）" % best_n,
                          "%d/40 = %.1f%%" % (best_ok, 100.0 * best_ok / 40), "3186 个"))
print()
print("  32 条时和朴素贝叶斯差 %d 条（%.1f 个点）。"
      % (abs(results[-1][1] - nb_ok), abs(100.0 * (results[-1][1] - nb_ok) / 40)))
print("  最高点 n=%d 时%s朴素贝叶斯 %d 条。"
      % (best_n, "追平" if best_ok == nb_ok else ("超过" if best_ok > nb_ok else "还差"),
         abs(best_ok - nb_ok)))
print()
print("  ⚠ 但必须马上补一句：**这些差距都在噪声里。**")
print("    每折只有 8 条样本，判对判错一条就是 12.5 个点（8 条里 1 条）。")
print("    所以「77.5% vs 80.0%」不能读成「朴素贝叶斯更强」，")
print("    只能读成「两者在这个语料上分不出高下」。")
print()
print("  真正的答案是这一句：")
print("    **追平不需要更多数据，需要更好的数据。**")
print("    因为曲线在 15 条之后就在 72~80 之间来回震荡，")
print("    再往里加 17 条也没把它推出这个区间 —— 说明天花板不在「条数」上。")
print()

line()
print("五、天花板在哪（下一课的方向）")
line()
print()
print("  回头看第 18 课的朴素贝叶斯为什么能到 80%：")
print("    · 它只数「词出现没出现」，参数量约 150 个，参数/样本 = 5 倍（很健康）")
print("    · 它的先验自带类别平衡信息（好评 16 / 差评 14）")
print("    · 它对没见过的词用拉普拉斯平滑，不会崩")
print()
print("  本课的 block 为什么上不去：")
print("    · 3186 个参数 / 32 条样本 = 100 倍，天生过拟合")
print("    · 词向量是第 23 课用 81 条留言训的，本身信息量就少")
print("    · **关键态度词（结实、放心、甜）根本不在 103 词表里 —— 模型看不见**")
print()
print("  最后这一条是致命的。举一条实测过的例子：")
print("    025「包装结实，苹果一个没压坏，放心」→ 分词只剩「包装/苹果/压坏」")
print("    「没压坏」被拆成「压坏」，意思正好反了（第 18 课就踩过这个坑）")
print("  这种错，堆多少层、喂多少条都救不回来 —— 因为机器看到的信息就是错的。")
print()
print("  所以下一步不是「加数据」，是「把数据本身变好」：")
print("    ① 扩词表（36 个业务词 + 40 个情绪词，还不够）")
print("    ② 处理否定（「没压坏」必须先合并成一个词）")
print("    ③ 用更大的语料重训词向量（第 23 课只有 81 条）")
print()
print("  这也是整条 NLP 线走到这里最诚实的一句总结：")
print("    **结构决定上限，数据决定能不能摸到上限。**")
print("    本课上限定在 80% 左右，因为喂进去的东西本来就只有这么多信息。")
print()
