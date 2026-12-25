# -*- coding: utf-8 -*-
"""
day27_data.py —— 第 27 课的公共底座（「让它自己写字」的原料仓）

第 26 课我们把 3186 个参数全训了一遍，模型学会了一件事：
    看一整句话 → 判「好评 / 差评」（2 个出口）

本课要让它学会另一件事：
    看前几个词 → 猜「下一个词是什么」（105 个出口）

为什么出口从 2 个变成 105 个，模型就能「写字」了？
  因为写字就是「猜下一个词」猜出来的：
    给「退款」→ 猜「退款」后面最可能是「团长」→ 把「团长」接上去
    → 再猜「退款 团长」后面最可能是「已经」→ 再接上去……
  一个词一个词往外接，就叫「自回归」（autoregressive）。

本文件只做原料和尺子，不碰模型：
  ① 语料：81 条团长留言（285 个词，103 个词表）
  ② 词表加两个特殊符号：<BOS> 开头、<EOS> 结尾 → 共 105 个「出口」
  ③ 训练样本：每条留言拆成「前缀 → 下一个词」的若干道填空题（共 366 道）
  ④ 三条基线：瞎猜（均匀）/ 只看词频（一元）/ 只看前一个词（二元）
  ⑤ 困惑度 perplexity：不用人工标注也能打分的尺子

运行：python day27_data.py   （体检打印，不写文件）
"""
import math
from collections import Counter, defaultdict

import day23_data as D23          # 第 23 课：81 条留言 + 103 词表

BOS = "<BOS>"                     # 句子开头（begin of sentence）
EOS = "<EOS>"                     # 句子结尾（end of sentence）

_CACHE = {}


# ============================================================
# ① 语料与词表
# ============================================================
def load_lm():
    """
    返回 (sents, words, idx, inv)
      sents : [(编号, [词...]), ...]   81 条留言
      words : [词...]                  105 个出口 = 103 个真词 + <BOS> + <EOS>
      idx   : {词: 编号}               编号 0..104，就是「第几个出口」
      inv   : [词...]                  编号 → 词（和 words 一样，取个对称的名字）

    注意：<BOS> 只当「出口编号」用，不会出现在输入里；
          输入里遇到空前缀时，我们塞一个全 0 的向量代表「还没开始说话」。
    """
    if "lm" in _CACHE:
        return _CACHE["lm"]
    sents, vocab, cnt = D23.load()           # 81 条 / 103 词
    words = list(vocab) + [BOS, EOS]         # 103 + 2 = 105
    idx = {w: i for i, w in enumerate(words)}
    _CACHE["lm"] = (sents, words, idx, words)
    return _CACHE["lm"]


def stats():
    """体检用：语料规模、词表规模、词频"""
    sents, words, idx, inv = load_lm()
    toks = [w for _, t in sents for w in t]
    return dict(n_sent=len(sents), n_tok=len(toks), n_vocab=len(words),
                n_word=len(words) - 2, avg_len=len(toks) / len(sents))


# ============================================================
# ② 训练样本：把 81 条留言拆成填空题
# ============================================================
def samples(sents=None, with_eos=True):
    """
    返回 [(前缀词列表, 目标词编号), ...]

    一条留言「包装 结实 苹果」会拆成 4 道题（with_eos=True）：
        前缀 []                 → 猜「包装」    （第一口：从 <BOS> 开始）
        前缀 [包装]             → 猜「结实」
        前缀 [包装, 结实]       → 猜「苹果」
        前缀 [包装, 结实, 苹果] → 猜 <EOS>     （学会「该停了」）

    为什么不拆成「整句 → 整句」？
      因为生成时模型一次只能猜一个词。训练时必须让它练「只看到前一半」，
      否则考试时看到一半就不知道怎么办了（这叫「暴露偏差」的伏笔）。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    out = []
    for _, toks in sents:
        for t in range(len(toks)):
            out.append((toks[:t], idx[toks[t]]))
        if with_eos:
            out.append((list(toks), idx[EOS]))
    return out


def prefix_vecs(prefix, space, dim=16):
    """
    前缀词列表 → 一串 16 维向量（喂给 block 的输入）。
    空前缀 → 一个全 0 向量（代表「还没开始说话」）。
    不在词表里的词 → 跳过（老规矩：词表外的词模型看不见）。
    """
    if not prefix:
        return [[0.0] * dim]
    vs = [space[w] for w in prefix if w in space]
    return vs if vs else [[0.0] * dim]


# ============================================================
# ③ 困惑度 perplexity：本课的尺子
# ============================================================
def ppl_from_logprobs(logps):
    """
    给一串「模型给正确词打的对数概率」ln p，算困惑度：

        PPL = exp( 平均(−ln p) ) = exp(交叉熵)

    大白话：PPL = 10 的意思不是「准确率 10%」，
            而是「模型每次猜词时，像在 10 个词里犹豫」。
            PPL = 1 是神仙（每次 100% 确定且全对）；
            PPL = 105 是闭着眼瞎猜（105 个出口均分）。
    """
    n = len(logps)
    ce = -sum(logps) / n
    return math.exp(ce), ce


def uniform_ppl(v=105):
    """瞎猜基线：每个出口概率都是 1/105 → 交叉熵 ln 105 → PPL = 105"""
    return float(v), math.log(v)


def unigram_probs(sents=None, alpha=1.0):
    """
    一元模型（只看词频，不看上下文）：
        P(词) = (这个词出现次数 + alpha) / (总次数 + alpha × 出口数)

    加 alpha 叫「拉普拉斯平滑」：没见过的组合也给一点点概率，
    否则一旦遇到 0 概率，log(0) 会让困惑度变成无穷大。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    cnt = Counter()
    for _, toks in sents:
        for w in toks:
            cnt[idx[w]] += 1
        cnt[idx[EOS]] += 1
    total = sum(cnt.values())
    V = len(words)
    return [(cnt[c] + alpha) / (total + alpha * V) for c in range(V)], total


def unigram_ppl(sents=None, alpha=1.0):
    """一元基线在语料上的困惑度"""
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    p, total = unigram_probs(sents, alpha)
    logps = []
    for _, toks in sents:
        for w in toks:
            logps.append(math.log(p[idx[w]]))
        logps.append(math.log(p[idx[EOS]]))
    return ppl_from_logprobs(logps)


def bigram_probs(sents=None, alpha=1.0):
    """
    二元模型（只看前一个词）：
        P(词 | 前一个词) = (这对词一起出现的次数 + alpha) / (前一个词出现次数 + alpha × 出口数)

    它比一元强，但只会「背两词搭配」：
    见过「退款 团长」，就只会接「团长」；没见过「团长 态度」，就完全抓瞎。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    pair = defaultdict(Counter)
    prev_cnt = Counter()
    V = len(words)
    for _, toks in sents:
        prev = idx[BOS]
        for w in toks:
            cur = idx[w]
            pair[prev][cur] += 1
            prev_cnt[prev] += 1
            prev = cur
        pair[prev][idx[EOS]] += 1
        prev_cnt[prev] += 1
    # 返回一个查表函数，不给 105×105 的大表（省得看花眼）
    def prob(prev, cur):
        return (pair[prev][cur] + alpha) / (prev_cnt[prev] + alpha * V)
    return prob, len(pair), sum(prev_cnt.values())


def bigram_ppl(sents=None, alpha=1.0):
    """二元基线在语料上的困惑度"""
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    prob, _, _ = bigram_probs(sents, alpha)
    logps = []
    for _, toks in sents:
        prev = idx[BOS]
        for w in toks:
            cur = idx[w]
            logps.append(math.log(prob(prev, cur)))
            prev = cur
        logps.append(math.log(prob(prev, idx[EOS])))
    return ppl_from_logprobs(logps)


# ============================================================
# ④ 体检
# ============================================================
if __name__ == "__main__":
    sents, words, idx, inv = load_lm()
    st = stats()
    smp = samples()
    print("语料：%d 条留言，%d 个词，平均每条 %.2f 个词"
          % (st["n_sent"], st["n_tok"], st["avg_len"]))
    print("出口：%d 个真词 + <BOS> + <EOS> = %d 个" % (st["n_word"], st["n_vocab"]))
    print("填空题：%d 道（%d 个词 + %d 个 <EOS>）"
          % (len(smp), st["n_tok"], st["n_sent"]))
    print()
    print("前 6 道题长这样：")
    for pref, tgt in smp[:6]:
        print("    前缀 %-22s → 猜「%s」" % (" ".join(pref) if pref else "（空）", inv[tgt]))
    print()
    u, uce = uniform_ppl()
    up, _ = unigram_ppl()
    bp, _ = bigram_ppl()
    print("三条基线的困惑度（越低越好）：")
    print("    瞎猜（105 个出口均分）  PPL = %.4f" % u)
    print("    一元（只看词频）        PPL = %.4f" % up)
    print("    二元（只看前一个词）    PPL = %.4f" % bp)
    print()
    print("记住这个尺子：PPL 越低，模型越「不犹豫」。")
    print("接下来要看的是：Transformer 语言模型能不能比二元更低。")
