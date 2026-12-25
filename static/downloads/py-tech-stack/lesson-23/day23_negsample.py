# -*- coding: utf-8 -*-
"""
day23_negsample.py —— 第三层：为什么必须「负采样」

上一节的判分方式是最直觉的：把 103 个词全算一遍概率，正确答案那个词的概率要最大。
这叫 softmax，数学上没问题，工程上会死。

本脚本用三个数字把「会死」讲清楚：
  ① 一次判分要算多少个词（V 个）
  ② 真实规模下总计算量是多少（万亿级）
  ③ 负采样把 V 换成 1+K 之后，省了多少

顺便把「0.75 次方」这个神秘数字拆开：它到底在调什么。

运行：python day23_negsample.py
"""
import random
from collections import Counter

import day23_data as D

# 真实世界的量级（不是本机数字，是行业常见规模，用来做成本估算）
REAL_VOCAB = 100000        # 词表 10 万
REAL_TOKENS = 10000000     # 语料 1000 万词
REAL_WINDOW = 5            # 窗口 5
REAL_DIM = 300             # 向量 300 维
REAL_EPOCH = 5             # 训练 5 轮


def head(title):
    print()
    print("=" * 76)
    print(title)
    print("=" * 76)


def part1_cost():
    head("一、softmax 判分：一次要摸遍整个词表")
    sents, vocab, cnt = D.load()
    V = len(vocab)
    print("  本机词表只有 %d 个词，一次判分算 %d 个分数，还能忍。" % (V, V))
    print("  但真实的中文词表动辄 10 万词：")
    print()
    print("  %-14s %s" % ("项目", "数量"))
    print("  " + "-" * 40)
    print("  %-14s %s" % ("词表 V", "{:,}".format(REAL_VOCAB)))
    print("  %-14s %s" % ("语料词数", "{:,}".format(REAL_TOKENS)))
    samples = REAL_TOKENS * REAL_WINDOW * 2
    print("  %-14s %s" % ("训练样本", "{:,}".format(samples)))
    per_sample = REAL_VOCAB * REAL_DIM * 2
    print("  %-14s %s" % ("每样本乘法", "{:,}".format(per_sample)))
    total = samples * per_sample * REAL_EPOCH
    print("  %-14s %.3e（%s 次乘法）" % ("总乘法", total, "{:,}".format(total)))
    print()
    print("  换算成人话：一台机器每秒做 1 亿次乘法，需要 %.1f 天才能跑完 1 轮。"
          % (samples * per_sample / 1e8 / 86400))
    print("  这不是「慢一点」，是「根本跑不完」。")


def part2_negative():
    head("二、负采样：把「从 10 万个词里选 1 个」改成「4 道判断题」")
    sents, vocab, cnt = D.load()
    V = len(vocab)
    K = D.K_NEG
    print("  思路：不再问「正确答案是哪个」，改成问「这一对词是不是真邻居？」")
    print()
    print("  %-26s %-16s %s" % ("判分方式", "每次要算几个词", "本机 / 真实词表的加速比"))
    print("  " + "-" * 66)
    print("  %-26s %-16s %s" % ("softmax（全词表）", V, "1× / 1×"))
    print("  %-26s %-16s %s" % ("负采样（1 正 + %d 负）" % K, 1 + K,
                               "%.1f× / %.0f×" % (V / (1 + K), REAL_VOCAB / (1 + K))))
    print()
    samples = REAL_TOKENS * REAL_WINDOW * 2
    total2 = samples * (1 + K) * REAL_DIM * 2 * REAL_EPOCH
    print("  同样 1000 万词、300 维：总乘法 %.3e（%s 次）" % (total2, "{:,}".format(total2)))
    print("  秒级可算。这就是 word2vec 当年能「一台机器几小时训完」的原因。")
    print()
    print("  代价：**它不再给你一个「干净的概率分布」**。")
    print("  负采样训练出来的概率只是「相对分数」，不能直接当「这个词出现的概率」用。")
    print("  我们只要向量，不需要那个概率，所以这笔账很划算。")


def part3_power():
    head("三、0.75 次方：在「常词太多」和「生词太少」之间找平衡")
    sents, vocab, cnt = D.load()
    total = sum(cnt.values())
    print("  %-6s %6s %10s %10s %10s" % ("词", "次数", "原始占比", "0.75次方", "0.5次方"))
    print("  " + "-" * 50)
    for w, c in cnt.most_common(5):
        p0 = c / total
        p1 = c ** 0.75 / sum(x ** 0.75 for x in cnt.values())
        p2 = c ** 0.5 / sum(x ** 0.5 for x in cnt.values())
        print("  %-6s %6d %9.2f%% %9.2f%% %9.2f%%" % (w, c, 100 * p0, 100 * p1, 100 * p2))
    rare = [w for w, c in cnt.items() if c == 1][:3]
    print("  " + "-" * 50)
    for w in rare:
        p0 = 1 / total
        p1 = 1 ** 0.75 / sum(x ** 0.75 for x in cnt.values())
        p2 = 1 ** 0.5 / sum(x ** 0.5 for x in cnt.values())
        print("  %-6s %6d %9.2f%% %9.2f%% %9.2f%%" % (w, 1, 100 * p0, 100 * p1, 100 * p2))
    print()
    print("  规律：指数越小，分布越平（高频被压、低频被抬）。")
    top_w = cnt.most_common(1)[0][0]
    s1 = sum(x ** 0.75 for x in cnt.values())
    s2 = sum(x ** 0.5 for x in cnt.values())
    r0 = cnt[top_w] / 1.0
    r1 = (cnt[top_w] ** 0.75 / s1) / (1 ** 0.75 / s1)
    r2 = (cnt[top_w] ** 0.5 / s2) / (1 ** 0.5 / s2)
    print("  1.0 = 原样抽（「%s」被抽中的机会是只出现 1 次的词的 %.1f 倍）" % (top_w, r0))
    print("  0.75 = word2vec 的默认值（差距缩到 %.1f 倍）" % r1)
    print("  0.5 = 压得更狠（差距 %.1f 倍，但常见词学不透了）" % r2)
    print()
    print("  为什么不能压太狠？因为「的、了、是」这类词虽然没信息量，")
    print("  但它们提供了大量「上下文位置」。压到 0 就等于把这些位置全扔了。")

    # 实测抽样
    print()
    print("  实测：用 0.75 次方表抽 20000 次，看实际占比")
    tb = D.neg_table(cnt)
    rng = random.Random(D.SEED)
    draw = Counter(D.sample_neg(tb, rng) for _ in range(20000))
    print("  %-6s %8s %10s" % ("词", "抽中次数", "实际占比"))
    print("  " + "-" * 28)
    for w, _c in cnt.most_common(5):
        print("  %-6s %8d %9.2f%%" % (w, draw[w], 100 * draw[w] / 20000))


def part4_collision():
    head("四、抽到「正样本自己」怎么办")
    sents, vocab, cnt = D.load()
    tb = D.neg_table(cnt)
    rng = random.Random(D.SEED)
    pairs = D.pairs(sents)
    hit = 0
    for center, ctx in pairs:
        w = D.sample_neg(tb, rng)
        if w == ctx:
            hit += 1
    print("  %d 个样本里，随机抽的假邻居正好是「真邻居」的有 %d 个（%.1f%%）"
          % (len(pairs), hit, 100 * hit / len(pairs)))
    print()
    print("  这种情况必须跳过：一边告诉模型「这两个是一对」，")
    print("  一边又拿同一对当「不是一对」的负样本，模型会学糊涂。")
    print("  代码里就是 `while len(negs) < K: if w != ctx: ...` 那个小循环。")
    print()
    print("  顺带一个坑：如果词表里只有 1 个词，这个 while 会**死循环**。")
    print("  所以负采样循环要么加「最多试几次」的上限，要么保证词表 ≥ K+2。")


def part5_binary_view():
    head("五、换个视角：word2vec 就是 79200 道「是/不是」的判断题")
    sents, vocab, cnt = D.load()
    pairs = D.pairs(sents)
    K = D.K_NEG
    print("  %-12s %-10s %-14s %s" % ("题目", "标签", "输入", "模型该输出"))
    print("  " + "-" * 62)
    print("  %-12s %-10s %-14s %s" % ("正样本", "1（是）", "番茄 + 新鲜", "接近 1.0"))
    print("  %-12s %-10s %-14s %s" % ("负样本 1", "0（不是）", "番茄 + 退款", "接近 0.0"))
    print("  %-12s %-10s %-14s %s" % ("负样本 2", "0（不是）", "番茄 + 土豆", "接近 0.0"))
    print()
    print("  正样本 %d 个 → 加上 %d 个负样本 → 共 %d 道题；"
          % (len(pairs), len(pairs) * K, len(pairs) * (1 + K)))
    print("  跑 30 轮就是 %d 道题。判对判错的方式，和你在第 18 课"
          % (len(pairs) * (1 + K) * 30))
    print("  学朴素贝叶斯时算「是好评还是差评」是同一套逻辑（只是那边用数数，这边用梯度）。")
    print()
    print("  这也解释了为什么 word2vec 的向量**只保留方向信息**：")
    print("  它训练的目标是「这一对像不像」，从来不关心「这个向量有多长」。")
    print("  所以后面做余弦、做单位化，一点都不损失信息。")


if __name__ == "__main__":
    part1_cost()
    part2_negative()
    part3_power()
    part4_collision()
    part5_binary_view()
    print()
    print("=" * 76)
    print("小结")
    print("=" * 76)
    print("  softmax：准，但算不起。")
    print("  负采样：每步只碰 1+K 个词，把万亿级降到亿级，代价是概率不再干净。")
    print("  0.75 次方：让「到货」这种常词别垄断负样本，也让生词有机会被抽到。")
