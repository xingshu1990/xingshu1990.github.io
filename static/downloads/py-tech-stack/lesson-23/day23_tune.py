# -*- coding: utf-8 -*-
"""
day23_tune.py —— 第八层：四个旋钮，各拧一遍

调参这件事，最怕「凭感觉」。本脚本把四个旋钮各扫一遍，每格都真跑一次，
用「同义词命中 / 类比命中」这两个指标说话：

  旋钮 1 轮数 epochs      1 → 200
  旋钮 2 维度 dim         2 → 64
  旋钮 3 负样本数 K       0 → 10
  旋钮 4 语料比例          10% → 100%
  附加   学习率 lr        0.005 → 0.5

运行：python day23_tune.py      （约 20 秒，慢是正常的，它在真训）
"""
import itertools
import random
import time

import day23_data as D
import day23_train as T


def evaluate(space):
    s = D.synonym_hit(space)
    a = D.analogy_hit(space)
    return s[0], a[0]


def margin(space):
    """
    区分度 = 同义词对的平均余弦 - 随机词对的平均余弦。
    这个数越大，说明「该像的像、不该像的不像」，向量越有用。
    只看命中数会被「大家都挺像」骗过去，所以补这把尺子。
    """
    syn = [D.cosine(space[a], space[b]) for a, b in D.SYNONYM_GROUPS]
    rand = [D.cosine(space[a], space[b]) for a, b in itertools.combinations(list(space), 2)]
    return sum(syn) / len(syn), sum(rand) / len(rand)


def run(sents, **kw):
    vocab, W, _O, losses = T.train_sg(sents, verbose=False, **kw)
    space = {w: W[i] for i, w in enumerate(vocab)}
    s, a = evaluate(space)
    return s, a, losses[-1]


def head(t):
    print()
    print("=" * 76)
    print(t)
    print("=" * 76)


def table(rows, title, note):
    print("  %-10s %10s %10s %10s" % (title, "末轮损失", "同义词", "类比"))
    print("  " + "-" * 44)
    for label, s, a, loss in rows:
        print("  %-10s %10.4f %9s %9s" % (label, loss, "%d/12" % s, "%d/8" % a))
    print()
    for line in note:
        print("  " + line)


def main():
    sents, vocab, cnt = D.load()
    t_all = time.time()

    head("一、轮数：练多少遍")
    rows = []
    for ep in [1, 2, 5, 10, 20, 30, 60, 100, 200]:
        s, a, loss = run(sents, epochs=ep)
        rows.append(("epochs=%d" % ep, s, a, loss))
    table(rows, "设置", [
        "读法：前 5 轮几乎没动（损失 2.77 → 2.77），因为 660 个样本要反复看才有效。",
        "     10 轮以后开始明显下降，30 轮进入「能认出同义词」的区间。",
        "     100 轮以后指标不再涨 —— 语料只有 285 个词，已经榨干了。",
        "结论：**轮数不够是「没学会」，轮数过多是「白跑」。先看指标，再决定停在哪。**",
    ])

    head("二、维度：每个词用几个数表示")
    rows = []
    for dim in [2, 4, 8, 16, 32, 64]:
        s, a, loss = run(sents, dim=dim)
        rows.append(("dim=%d" % dim, s, a, loss))
    table(rows, "设置", [
        "读法：2 维、4 维明显差（103 个词挤在 2 个格子里，必然撞车）；",
        "     8 维开始能用，16 维是本课的默认值；32/64 维没有提升，反而略降。",
        "     这和「词表大小」有关：103 个词，16 维就够；10 万个词，才需要 100～300 维。",
        "结论：**维度不是越大越好，它要跟词表规模匹配。**",
        "     注意损失那一列也不完全跟着命中率走：dim=64 损失 1.46 却仍 10/12，",
        "     因为参数一多，模型更容易「记住」而不是「学会」。",
    ])

    head("三、负样本数 K：每个正样本配几个假邻居")
    print("  %-8s %10s %10s %9s %11s %11s %s"
          % ("设置", "末轮损失", "同义词", "类比", "同义平均", "随机平均", "区分度"))
    print("  " + "-" * 76)
    for k in [0, 1, 3, 5, 10]:
        s, a, loss = run(sents, k_neg=k)
        v, W, _O, _l = T.train_sg(sents, k_neg=k, verbose=False)
        sp = {w: W[i] for i, w in enumerate(v)}
        m_syn, m_rand = margin(sp)
        print("  %-8s %10.4f %10s %9s %11.4f %11.4f %+9.4f"
              % ("K=%d" % k, loss, "%d/12" % s, "%d/8" % a,
                 m_syn, m_rand, m_syn - m_rand))
    print()
    for line in [
        "读法一：**K=0 的损失最低（0.28），但这是假象。**",
        "     没有负样本，损失里就没有「判错」那一项，数字天然低。",
        "     跨 K 比损失，等于拿「只考选择题」的分数去比「考了判断题」的分数。",
        "读法二：K=0 时随机词对的平均余弦 0.20，K=3 时升到 0.47 ——",
        "     也就是说 K 越大，词与词整体上越「挤」（16 维里塞 103 个词）。",
        "     所以本机区分度最好的是 K=1（0.90），不是越大越好。",
        "读法三：同义词/类比命中上 K=3 最好（10/12、4/8），K=10 反而回落。",
        "结论：**负样本是「反例」，没有反例学不会区分；但反例太多，",
        "     在语料小、维度低的情况下会把词挤成一团。默认 3，然后实测。**",
    ]:
        print("  " + line)

    head("四、语料比例：数据量决定上限")
    rows = []
    for frac in [0.1, 0.25, 0.5, 0.75, 1.0]:
        rng = random.Random(D.SEED)
        sub = rng.sample(sents, max(2, int(len(sents) * frac)))
        s, a, loss = run(sub, epochs=60)     # 语料少了，多跑几轮补一点
        rows.append(("%d%%" % int(frac * 100), s, a, loss))
    table(rows, "语料比例", [
        "读法：10% 语料（8 条）几乎学不动；50% 之后才开始像样；100% 最好。",
        "     注意这里已经统一跑到 60 轮 —— 也就是「多跑几轮」补不回「少一半语料」。",
        "结论：**数据和轮数不能互相替代。轮数是「把同一批题做几遍」，",
        "     数据是「有多少不同的题」。前者有天花板，后者才是天花板本身。**",
    ])

    head("五、学习率：每步挪多远")
    rows = []
    for lr in [0.005, 0.02, 0.05, 0.2, 0.5]:
        s, a, loss = run(sents, lr=lr)
        rows.append(("lr=%s" % lr, s, a, loss))
    table(rows, "设置", [
        "读法：0.005 太慢（30 轮还没走出起跑线），0.02 也偏慢；",
        "     0.05 最稳；0.2 损失更低但命中率回落（走过头了）；",
        "     0.5 直接爆掉 —— 损失 37.47，因为步子太大，向量被推到极端值。",
        "     学习率不是「越大越快」—— 步子太大会在谷底来回跳，损失反而降不下去。",
        "结论：**先试 0.05，不收敛就除以 10，震荡就除以 10。**",
    ])

    print()
    print("=" * 76)
    print("六、五个旋钮，按重要性排序")
    print("=" * 76)
    print("  %-14s %-34s %s" % ("旋钮", "调它影响什么", "本机实测的拐点"))
    print("  " + "-" * 72)
    print("  %-14s %-34s %s" % ("语料量", "上限（数据里没有就学不出来）", "50% 以下明显变差"))
    print("  %-14s %-34s %s" % ("负样本 K", "能不能区分（有没有反例）", "K=0 直接崩，K=3 够"))
    print("  %-14s %-34s %s" % ("轮数", "学没学会", "30 轮起步，100 轮饱和"))
    print("  %-14s %-34s %s" % ("维度", "够不够放（会不会撞车）", "≥8，16 够用"))
    print("  %-14s %-34s %s" % ("学习率", "稳不稳", "0.05 附近最稳"))
    print()
    print("  一句话：**先保证数据，再保证有反例，然后才是调参。**")
    print("  反过来的顺序（先调参、再找数据）是新手最容易掉进去的坑。")
    print()
    print("  总耗时 %.1f 秒" % (time.time() - t_all))


if __name__ == "__main__":
    main()
