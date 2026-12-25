# -*- coding: utf-8 -*-
"""
day23_cbow.py —— 第一层：把「一句话」拆成「一堆猜词题」

word2vec 的全部秘密，只有一句话：
    **一个词的意思，由它周围经常出现的词决定。**

这句话听起来像废话，但它可以直接变成练习题：
    看到「番茄 ___ 很甜」，让你猜空格里是什么 —— 你猜「很甜」。
    机器做同一件事，做了几百万遍，每个词的坐标就自己长出来了。

本脚本不训练，只做「出题」这一件事，看清两种出题方式：
    Skip-gram：给 1 个词，猜它周围的 4 个词   （1 出 4 题）
    CBOW     ：给它周围的 4 个词，猜中间那 1 个 （4 合 1 题）

运行：python day23_cbow.py
"""
from collections import Counter

import day23_data as D


def show_one_sentence(sents, pick="番茄"):
    """挑一条含 pick 的留言，把两种出题方式摊开看"""
    target = None
    for num, toks in sents:
        if pick in toks and len(toks) >= 4:
            target = (num, toks)
            break
    num, toks = target

    print("=" * 74)
    print("一、拿一条真实留言当例子")
    print("=" * 74)
    print("编号 %s" % num)
    print("分词：%s" % " / ".join(toks))
    print("带下标：%s" % "  ".join("%d:%s" % (i, t) for i, t in enumerate(toks)))
    print()

    i = toks.index(pick)
    lo, hi = max(0, i - D.WINDOW), min(len(toks), i + D.WINDOW + 1)
    ctx = [(j, toks[j]) for j in range(lo, hi) if j != i]
    print("以「%s」（第 %d 格）为中心，窗口 %d 能看到：%s"
          % (pick, i, D.WINDOW, "、".join("%s(第%d格)" % (t, j) for j, t in ctx)))
    print()

    print("=" * 74)
    print("二、Skip-gram：1 个词 → 出 %d 道题（每道题都是「猜一个邻居」）" % len(ctx))
    print("=" * 74)
    for j, t in ctx:
        print("  第 %d 题：中心词「%s」  →  该猜中「%s」（距离 %d 格）"
              % (ctx.index((j, t)) + 1, pick, t, abs(j - i)))
    print("  这 %d 道题，每一道都要算一次「对还是错」，所以 Skip-gram 样本多、训得慢。" % len(ctx))
    print()

    print("=" * 74)
    print("三、CBOW：%d 个邻居 → 合成 1 道题（猜中间那个词）" % len(ctx))
    print("=" * 74)
    print("  输入（%d 个邻居的向量，先平均成一个）：%s"
          % (len(ctx), "、".join(t for _, t in ctx)))
    print("  该猜中：%s" % pick)
    print("  只有 1 道题，样本少、训得快；但「平均」这一步会把语序信息抹掉。")
    print()

    print("=" * 74)
    print("四、同一批数据，两种出题方式的样本量")
    print("=" * 74)
    print("  %-10s %12s %12s" % ("窗口", "Skip-gram", "CBOW"))
    print("  " + "-" * 38)
    for w in [1, 2, 3, 5]:
        print("  %-10d %12d %12d"
              % (w, len(D.pairs(sents, w)), len(D.context_groups(sents, w))))
    print("  注：Skip-gram 的样本数 ≈ 词数 × 窗口 × 2；CBOW 的样本数 = 有邻居的词数。")


def center_stats(sents):
    """每个词「当中心」的次数：这决定了它在训练里被更新多少次"""
    cnt = Counter()
    for _, toks in sents:
        cnt.update(toks)
    print()
    print("=" * 74)
    print("五、谁被猜得最多")
    print("=" * 74)
    print("  出现次数 Top5：%s" % cnt.most_common(5))
    print("  出现 1 次的词：%d 个 / 共 %d 个词（%.0f%%）"
          % (sum(1 for w, c in cnt.items() if c == 1), len(cnt),
             100 * sum(1 for w, c in cnt.items() if c == 1) / len(cnt)))
    once = [w for w, c in cnt.items() if c == 1]
    print("  只出现 1 次的词举例：%s" % " ".join(sorted(once)[:14]))
    print()
    print("  这句话很重要：**一个词只出现 1 次，它就只能被「猜」1 次，坐标几乎没机会长好。**")
    print("  这就是「数据量决定上限」的最小证据，本课后半段会反复用到。")


def why_window(sents):
    """窗口大小 = 「邻居」的定义宽窄"""
    print()
    print("=" * 74)
    print("六、窗口大小到底在改什么")
    print("=" * 74)
    num, toks = sents[0]
    print("  拿第一条留言举例：%s" % " / ".join(toks))
    print()
    print("  %-8s %s" % ("窗口", "「%s」的邻居" % toks[0]))
    print("  " + "-" * 50)
    for w in [1, 2, 3]:
        nb = toks[1:1 + w]
        print("  %-8d %s" % (w, "、".join(nb) if nb else "（没有）"))
    print()
    print("  窗口小 → 只学「紧挨着的搭配」（番茄 很甜）")
    print("  窗口大 → 学「同一句话里的主题」（番茄 … 到货 … 退款 都算邻居）")
    print("  经验：窗口 2～5。太大就把「同句但无关」的词也当成邻居，学出一堆噪音。")


if __name__ == "__main__":
    sents, vocab, cnt = D.load()
    show_one_sentence(sents)
    center_stats(sents)
    why_window(sents)
    print()
    print("=" * 74)
    print("小结")
    print("=" * 74)
    print("  出题方式定了，剩下的就是「怎么判对错」。")
    print("  最直觉的判法是：把 103 个词全算一遍概率（softmax）。")
    print("  但那样太贵 —— 下一节 `day23_negsample.py` 讲 word2vec 的省力办法：负采样。")
