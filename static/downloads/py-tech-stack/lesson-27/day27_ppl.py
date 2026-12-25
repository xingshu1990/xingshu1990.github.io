# -*- coding: utf-8 -*-
"""
day27_ppl.py —— 不靠人工标注的打分尺：困惑度 perplexity

前 26 课我们一直用「准确率」（判对几条）当尺子。
但生成任务没有「标准答案」—— 一句话可以有 100 种写法，怎么打分？
困惑度（perplexity，简称 PPL）就是干这个的：
    它问模型「给正确的下一个词打了多高的概率」，概率越高，PPL 越低。

本文件五节：
  一、核对公式：PPL = exp(平均交叉熵)
  二、四个模型横向对比 + 一个诚实的发现（平滑系数会骗人）
  三、逐句困惑度：模型对哪条留言最「犹豫」
  四、训练集 vs 留出集：留出集反而更低？不是好事
  五、PPL 不是准确率：它到底在说什么

注意：第四节要在 65 条语料上重新训一遍（约 33 秒），其余直接用存档。

运行：python day27_ppl.py
"""
import math
import os
import random
import time
from collections import Counter, defaultdict

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=76):
    print(ch * n)


def sentence_ppl(toks, P, pool="last"):
    """一条留言的困惑度：把它拆成若干道填空题，各步 −ln p 取平均再 exp"""
    logps = []
    for t in range(len(toks)):
        p, _, _ = L.forward_lm(toks[:t], space, P, None, pool=pool)
        logps.append(math.log(max(p[idx[toks[t]]], 1e-12)))
    p, _, _ = L.forward_lm(toks, space, P, None, pool=pool)
    logps.append(math.log(max(p[idx[D.EOS]], 1e-12)))
    ce = -sum(logps) / len(logps)
    return math.exp(ce), ce, len(logps)


# ============================================================
line()
print("一、核对公式：PPL = exp(平均交叉熵)")
line()
print()
ppl_all, ce_all = L.ppl_lm(sents, space, P)
print("  全语料 366 道题：平均交叉熵 = %.6f" % ce_all)
print("  exp(%.6f) = %.6f  ← 和 ppl_lm 算出来的 %.6f 一致" % (ce_all, math.exp(ce_all), ppl_all))
print()
print("  手算一条试试（编号 018「送货 时间 晚上 白天 没人」）：")
one = [t for _, t in sents if _ == "018"][0]
logps = []
for t in range(len(one)):
    p, _, _ = L.forward_lm(one[:t], space, P)
    lp = math.log(p[idx[one[t]]])
    logps.append(lp)
    print("    前缀「%-14s」猜「%-4s」 概率 %.4f  −ln p = %.4f"
          % (" ".join(one[:t]) if t else "（空）", one[t], p[idx[one[t]]], -lp))
p, _, _ = L.forward_lm(one, space, P)
lp = math.log(p[idx[D.EOS]])
logps.append(lp)
print("    前缀「%-14s」猜「<EOS>」 概率 %.4f  −ln p = %.4f" % (" ".join(one), p[idx[D.EOS]], -lp))
ce_one = -sum(logps) / len(logps)
print("    平均交叉熵 = %.4f ÷ %d = %.4f → PPL = exp(%.4f) = %.4f"
      % (-sum(logps), len(logps), ce_one, ce_one, math.exp(ce_one)))
print()

# ============================================================
line()
print("二、横向对比：四个模型，同一批 366 道题")
line()
print()
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp1, _ = D.bigram_ppl()
print("  %-30s %-12s %s" % ("模型", "困惑度 PPL", "说明"))
print("  " + "-" * 68)
print("  %-30s %-12.4f %s" % ("瞎猜（105 个出口均分）", u, "零知识"))
print("  %-30s %-12.4f %s" % ("一元（只看词频，alpha=1）", up, "只背词频"))
print("  %-30s %-12.4f %s" % ("二元（只看前一个词，alpha=1）", bp1, "只背两词搭配"))
print("  %-30s %-12.4f %s" % ("Transformer 语言模型（本课）", ppl_all, "4937 参数全参数训练"))
print()
print("  如果只看这张表，会以为 Transformer 比二元强了 %.1f%%。" % (100 * (1 - ppl_all / bp1)))
print("  但慢着 —— 二元模型被 alpha=1 的平滑罚惨了，这不公平。把平滑系数调一调：")
print()
print("  %-10s %-16s %-16s" % ("平滑 alpha", "一元 PPL", "二元 PPL"))
print("  " + "-" * 46)
for a in (0.01, 0.1, 0.5, 1.0, 5.0):
    uu, _ = D.unigram_ppl(sents, a)
    bb, _ = D.bigram_ppl(sents, a)
    print("  %-10.2f %-16.4f %-16.4f" % (a, uu, bb))
print()
bp_best, _ = D.bigram_ppl(sents, 0.01)
print("  二元调到 alpha=0.01 后是 %.4f，和 Transformer 的 %.4f 只差 %.1f%%。"
      % (bp_best, ppl_all, 100 * (1 - ppl_all / bp_best)))
print("  教训：比较两个模型之前，先把对手调到最好 —— 否则赢的是「你没调参的对手」。")
print()

# ============================================================
line()
print("三、逐句困惑度：模型对哪条留言最「犹豫」")
line()
print()
res = []
for num, toks in sents:
    pp, ce, n = sentence_ppl(toks, P)
    res.append((pp, ce, num, toks))
res.sort()
print("  最容易的 5 条（PPL 最低）：")
for pp, ce, num, toks in res[:5]:
    print("    %s  PPL %6.2f  「%s」" % (num, pp, " ".join(toks)))
print()
print("  最难的 5 条（PPL 最高）：")
for pp, ce, num, toks in res[-5:]:
    print("    %s  PPL %6.2f  「%s」" % (num, pp, " ".join(toks)))
print()
print("  看出来了吗？最难的 5 条里有 3 条只有 1 个词（提早 / 提前 / 到货）。")
print("  因为 PPL 是「每一步 −ln p 的平均」，短句只有 2 步（词 + <EOS>），")
print("  只要开头第一词没猜准，−ln p 很大，平均下来直接爆炸。")
print("  而长句有 5~6 步，一步没猜中会被其它几步摊薄。")
print("  → 所以「总 PPL」比「单句 PPL」稳得多，汇报时要说清口径。")
print()

# ============================================================
line()
print("四、训练集 vs 留出集：留出集反而更低？")
line()
print()
idxs = list(range(len(sents)))
random.Random(27).shuffle(idxs)
tr = [sents[i] for i in idxs[:65]]
te = [sents[i] for i in idxs[65:]]
print("  把 81 条随机打乱（种子 27），65 条训练 / 16 条留出当「没见过的题」。")
print("  留出集 16 条：%s" % " ｜ ".join(" ".join(t) for _, t in te[:6]))
print("  ...（共 16 条，共 %d 个预测目标）" % sum(len(t) + 1 for _, t in te))
print()
t0 = time.time()
P2, h2 = L.train_lm(D.samples(tr), space, epochs=30, lr=0.05)
tr_ppl, _ = L.ppl_lm(tr, space, P2)
te_ppl, _ = L.ppl_lm(te, space, P2)
print("  Transformer（65 条训练，30 轮，耗时 %.1f 秒）：" % (time.time() - t0))
print("    训练集 65 条 PPL = %.4f" % tr_ppl)
print("    留出集 16 条 PPL = %.4f  ← 比训练集还低！" % te_ppl)
print()
print("  再看一个「正常」的对照 —— 二元模型（alpha=0.01，在 65 条上数数）：")
pair = defaultdict(Counter)
prev_cnt = Counter()
V = len(words)
for _, toks in tr:
    prev = idx[D.BOS]
    for w in toks:
        cur = idx[w]
        pair[prev][cur] += 1
        prev_cnt[prev] += 1
        prev = cur
    pair[prev][idx[D.EOS]] += 1
    prev_cnt[prev] += 1


def bi_prob(prev, cur):
    return (pair[prev][cur] + 0.01) / (prev_cnt[prev] + 0.01 * V)


def eval_bi(rows):
    lps = []
    for _, toks in rows:
        prev = idx[D.BOS]
        for w in list(toks) + [D.EOS]:
            cur = idx[w]
            lps.append(math.log(bi_prob(prev, cur)))
            prev = cur
    return D.ppl_from_logprobs(lps)[0]


print("    二元 训练集 PPL = %.4f" % eval_bi(tr))
print("    二元 留出集 PPL = %.4f  ← 这才是「没背过就露馅」" % eval_bi(te))
print()
# 留出集和训练集的「两词搭配」重合度
tr_pairs = set()
for _, toks in tr:
    prev = D.BOS
    for w in toks:
        tr_pairs.add((prev, w))
        prev = w
    tr_pairs.add((prev, D.EOS))
tot = seen = 0
for _, toks in te:
    prev = D.BOS
    for w in list(toks) + [D.EOS]:
        tot += 1
        seen += (prev, w) in tr_pairs
        prev = w
print("  为什么 Transformer 的留出集反而更低？查一下这 16 条：")
print("    ① 68 个「两词搭配」里有 %d 个（%.1f%%）在训练集出现过；" % (seen, 100.0 * seen / tot))
print("    ② 语料是模板换词写的：「番茄 有点 很甜」和「西红柿 有点 很甜」只差一个同义词；")
print("       留出集里的「马铃薯 很面 炖肉」≈ 训练集「土豆 很面 炖肉」，")
print("       「价格 实惠 值得 推荐」≈ 训练集「价格 便宜 值得 推荐」，词向量把同义词接住了。")
print("    ③ 留出集恰好抽到好几条简单句（比如「自提点 几点 开门 早上 没人」PPL 只有 2.25），")
print("       而且留出集只有 16 条 / 68 个预测目标，抽到哪几条对平均分影响很大。")
print()
print("  这不是「模型泛化好」，而是「测试集太像训练集 + 样本太少」。")
print("  二元模型在留出集上从 %.2f 掉到 %.2f，才是「没见过就露馅」的真实样子；" % (eval_bi(tr), eval_bi(te)))
print("  Transformer 靠词向量和注意力，对「土豆/马铃薯」这种同义换词更扛得住，")
print("  但 81 条模板语料根本撑不起一场公平的泛化考试 —— 这和第 26 课的结论一致：数据太少。")
print()

# ============================================================
line()
print("五、PPL 不是准确率：它到底在说什么")
line()
print()
rows = D.samples()
ok1 = ok5 = 0
for pref, tgt in rows:
    p, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -p[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]
print("  同一批 366 道题，换两把尺子量：")
print("    下一词 Top-1 命中率：%d / %d = %.1f%%" % (ok1, len(rows), 100.0 * ok1 / len(rows)))
print("    下一词 Top-5 命中率：%d / %d = %.1f%%" % (ok5, len(rows), 100.0 * ok5 / len(rows)))
print("    困惑度 PPL：%.4f" % ppl_all)
print()
print("  三个数说的不是一回事：")
print("    Top-1 命中率 = 「第一名猜对了几次」")
print("    PPL          = 「正确答案被分到多高的概率」——不要求排第一，排第几都行")
print("  所以 PPL 3.89 不是「准确率 3.89%」，也不是「96.11% 正确」，")
print("  它的白话翻译是：模型每猜一个词，像在约 3.9 个词里犹豫。")
print()
print("  另外别忘了：贪心从空开头生成的 81 次里，只有 %d 次整句和语料完全一样。"
      % sum(L.generate([], space, P, max_new=12, strategy="greedy") == toks for _, toks in sents))
print("  下一词猜得准（Top-1 58.5%），不代表整句写得好 —— 每一步错一点，")
print("  整句就会拐到另一条路上。这就是生成任务比分类任务难的地方。")
