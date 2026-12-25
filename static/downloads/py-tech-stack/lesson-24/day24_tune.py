# -*- coding: utf-8 -*-
"""
day24_tune.py —— 第八层：五个旋钮，一个一个拧

本课的注意力有五个能调的地方。全拧一遍，看每个旋钮到底管什么：

  ① 温度 temp      —— 权重有多集中
  ② 池化方式        —— 平均 / 加权 / 取最大
  ③ 缩放 scale      —— 除以 √d 还是不除（等价于温度）
  ④ q 的来源        —— 问题问得好不好，决定一切
  ⑤ 数据泄漏        —— 用全部数据算 q 会「作弊」，现场演示虚高

运行：python day24_tune.py
"""
import random

import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)


def line(ch="=", n=76):
    print(ch * n)


line()
print("① 温度：唯一的「免费」旋钮")
line()
print()
print("  %-8s %10s %10s %10s" % ("温度", "留一判对", "准确率", "最大权重均值"))
print("  " + "-" * 44)
for temp in (4.0, 2.0, 1.0, 0.5, 0.25, 0.15, 0.1, 0.05, 0.02):
    ok = A.loo("attn", temp)
    mxs = []
    for _num, text, _lab in rs:
        toks, ws = A.weights_of(text, space, A.q_attitude(tr, space), temp)
        if len(toks) >= 2:
            mxs.append(max(ws))
    print("  %-8.2f %8d/40 %9.1f%% %10.4f"
          % (temp, ok, 100.0 * ok / 40, sum(mxs) / len(mxs)))
print()
print("  最优点在 0.10 附近（32/40 = 80.0%），再低就开始掉（31/40）。")
print("  为什么掉？温度太低等于「只看一个词」，一句话里其他词的信息全丢，")
print("  而「只看一个词」正是朴素贝叶斯干的事 —— 我们绕了一大圈，绕回了老办法。")
print()

line()
print("② 池化方式：平均 / 加权 / 取最大")
line()
print()
print("  %-10s %10s %10s" % ("池化", "留一判对", "准确率"))
print("  " + "-" * 34)
for name, mode, temp in [("平均", "mean", 1.0), ("加权 0.25", "attn", 0.25),
                         ("加权 0.10", "attn", 0.1), ("取最大", "max", 1.0)]:
    ok = A.loo(mode, temp)
    print("  %-10s %8d/40 %9.1f%%" % (name, ok, 100.0 * ok / 40))
print()
print("  平均 65.0% → 加权 80.0%，这一课的核心结论就在这一行。")
print("  取最大 72.5% 也不差，但它的思路和注意力完全不同（不平均，直接留最强）。")
print()

line()
print("③ 缩放：除以 √16 还是不除")
line()
print()
print("  %-16s %10s %10s" % ("设置", "留一判对", "准确率"))
print("  " + "-" * 40)
for name, scale, temp in [("不缩放 温度1.0", False, 1.0), ("缩放÷4 温度1.0", True, 1.0),
                          ("不缩放 温度0.25", False, 0.25), ("缩放÷4 温度0.25", True, 0.25)]:
    ok = A.loo("attn", temp, scale)
    print("  %-16s %8d/40 %9.1f%%" % (name, ok, 100.0 * ok / 40))
print()
print("  看第 1 行和第 4 行：都是 30/40。因为「÷√16」等价于「温度 ×4」，")
print("  所以这两行本来就是同一个设置，只是刻度不同 ——")
print("  **缩放和温度是同一个旋钮的两种刻度**，调哪个都行，别两个一起调。")
print("  真实模型固定用 √d，因为 d 大时点积的方差是 d，不除会直接饱和。")
print()

line()
print("④ q 的来源：问题问得对不对，比什么都重要")
line()
print()
t025 = "包装结实，苹果一个没压坏，放心"
toks025 = A.tokens_of(t025, space)


def q_random(seed=24):
    r = random.Random(seed)
    return [r.uniform(-1, 1) for _ in range(A.DIM)]


def q_wordlevel(train_rows):
    """词级：好评里所有词的平均 − 差评里所有词的平均（不分句，直接拍平）"""
    pos = [space[w] for r in train_rows if r[2] == "好评" for w in A.tokens_of(r[1], space)]
    neg = [space[w] for r in train_rows if r[2] == "差评" for w in A.tokens_of(r[1], space)]
    mp, mn = A.mean_vec(pos), A.mean_vec(neg)
    return [a - b for a, b in zip(mp, mn)]


QS = [("句级态度轴", A.q_attitude(tr, space)),
      ("词级态度轴", q_wordlevel(tr)),
      ("随机 q", q_random()),
      ("全零 q", [0.0] * A.DIM)]

print("  %-14s %10s %10s   %s" % ("q 的来源", "留一判对", "准确率", "025 的权重"))
print("  " + "-" * 72)
for name, q in QS:
    ok = 0
    for i, r in enumerate(rs):
        train_rows = [x for j, x in enumerate(rs) if j != i]
        qq = A.q_attitude(train_rows, space) if name == "句级态度轴" else q
        cent = {}
        for label in ("好评", "差评"):
            vs = [A.pool(A.tokens_of(x[1], space), space, qq, 0.1, "attn")
                  for x in train_rows if x[2] == label]
            cent[label] = A.mean_vec(vs)
        v = A.pool(A.tokens_of(r[1], space), space, qq, 0.1, "attn")
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == r[2]
    ws = A.softmax([A.score(v, q) for v in A.vecs_of(toks025, space)], 0.1)
    print("  %-14s %8d/40 %9.1f%%   %s"
          % (name, ok, 100.0 * ok / 40, " ".join("%.3f" % x for x in ws)))
print()
print("  全零 q 那一行最有教育意义：分数全是 0，softmax 全一样，")
print("  加权求和就退化成平均 —— 准确率 26/40 = 65.0%，和平均池化一模一样。")
print("  这说明：**注意力的全部信息都来自 q。q 是 0，注意力就是平均。**")
print()
print("  随机 q 也接近平均：随机问题问不出有用的答案，权重近似随机分配。")
print()

line()
print("⑤ 数据泄漏：最危险的地方在于「症状很轻」")
line()
print()
q = A.q_attitude(tr, space)


def build_cent(rows_for_center, temp=0.1):
    """用给定的一批留言算两个类别中心"""
    out = {}
    for label in ("好评", "差评"):
        vs = [A.pool(A.tokens_of(r[1], space), space, q, temp, "attn")
              for r in rows_for_center if r[2] == label]
        out[label] = A.mean_vec(vs)
    return out


def judge(cent, rows_to_judge, temp=0.1):
    ok = 0
    for num, text, label in rows_to_judge:
        v = A.pool(A.tokens_of(text, space), space, q, temp, "attn")
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == label
    return ok


print("  %-34s %10s %10s" % ("做法", "判对", "准确率"))
print("  " + "-" * 56)
ok1 = judge(build_cent(tr), te)
print("  %-34s %8d/10 %9.1f%%" % ("正常：训练集算中心 → 判测试集", ok1, 100.0 * ok1 / 10))
ok2 = judge(build_cent(te), te)
print("  %-34s %8d/10 %9.1f%%" % ("泄漏：测试集自己算中心 → 判自己", ok2, 100.0 * ok2 / 10))
print()
print("  只涨了 1 条（70% → 80%）。这就是泄漏最坑的地方：**症状太轻**。")
print("  泄漏版的中心里含每条测试留言自己的向量，本该判得更准，"
      "但 10 条太少、中心被其他留言稀释，所以只涨 1 条。")
print()
print("  真实项目里数据量大、模型强，同样的泄漏能让 60% 变 95%，"
      "你上线才发现全崩。最常见的三处泄漏：")
print("    ① 先对全量数据做标准化/降维，再切训练测试（均值里含测试数据）")
print("    ② 用全量数据挑特征，再评估（挑特征时已经看过测试标签）")
print("    ③ 反复用测试集调参（调 50 次，测试集就被「记住」了）")
print()
print("  规矩只有一条：**测试集的任何信息，一步都不许流进训练过程。**")
print("  本课所有对比都走留一法，就是为了守住这条线。")
print()

line()
print("五个旋钮，一句话总结")
line()
print()
print("  %-10s %-28s %s" % ("旋钮", "管什么", "本课最优"))
print("  " + "-" * 66)
print("  %-10s %-28s %s" % ("温度", "权重集中度（尖 vs 平）", "0.10"))
print("  %-10s %-28s %s" % ("池化", "怎么把词合成句", "加权"))
print("  %-10s %-28s %s" % ("缩放", "和温度等价，防饱和", "÷√16（默认）"))
print("  %-10s %-28s %s" % ("q 来源", "问题问得好不好", "句级态度轴"))
print("  %-10s %-28s %s" % ("数据边界", "测试信息有没有漏进来", "留一法"))
print()
print("  五个里面，真正决定成败的是第 4 个（q 的来源）和第 5 个（数据边界）。")
print("  温度和缩放只是微调 —— 这也是真实项目里的经验：")
print("  调参能救 1~2 个点，问题定义错了（q 错了）救不回来。")
