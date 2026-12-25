# -*- coding: utf-8 -*-
"""
day28_qa.py —— 第 28 课的公共底座（「一问一答」的原料仓）

第 27 课我们训出了一个「接话模型」：
    给「退款」→ 接「什么时候」→ 接「到账」→ 停笔  （它只会顺着往下写）

这一课要让它学会「答题」：
    给「退款/多久/到账」→ 答「三个/工作日/内/原路/退回」

差别不在模型结构，而在**题目格式**：
    第 27 课的训练题：  [前缀]              → 猜下一个词
    第 28 课的训练题：  <Q> 问题 <A> 答案  → 只猜「答案那一段」的下一个词

这就是「指令微调」（instruction tuning）最朴素的样子：
  ① 用固定的模板把「问题 → 回答」拼成一条序列；
  ② 只在答案部分算损失（问题只当已知前缀，不要求模型去背问题）；
  ③ 推理时按同一个模板喂问题，让模型把答案一个字一个字吐出来。

本文件只做原料和尺子，不碰模型：
  ① 语料：54 条社区团购客服问答（44 条训练 + 10 条留出）
  ② 词表：<Q> <A> <EOS> + 所有出现过的词
  ③ 词向量：老词直接复用第 24 课的 16 维向量；新词用「邻居平均」补坐标
  ④ 训练样本：把每条问答拆成「答案部分」的填空题（可切换是否连问题也出题）
  ⑤ 模板：encode_question / decode_answer，训练和推理必须用同一个

运行：python day28_qa.py   （体检打印，不写文件）
"""
import random
from collections import Counter

import day24_data as A24          # 第 24 课：103 个词的 16 维词向量
import day22_data as D22          # 第 22 课：余弦

DIM = 16                          # 向量维度，和第 23～27 课保持一致
SEED = 20261216                   # 第 28 课的新种子
Q_TOK = "<Q>"                     # 问题开始（question）
A_TOK = "<A>"                     # 答案开始（answer）
EOS = "<EOS>"                     # 答案结束
SPECIAL = [Q_TOK, A_TOK, EOS]

# ============================================================
# ① 语料：54 条「问题 → 回答」，用 / 隔开每个词
#    QA_TRAIN 44 条给模型学；QA_TEST 10 条留作考试，训练时一个字都不给看
# ============================================================
QA_TRAIN = [
    # ---- 退款到账（5）----
    ("退款/多久/到账", "三个/工作日/内/原路/退回"),
    ("退钱/多久/到账", "三个/工作日/内/原路/退回"),
    ("退款/怎么/申请", "打开/订单/点/退款/直接/申请"),
    ("退款/到/哪里/了", "原路/退回/微信/零钱"),
    ("退款/几天/能/到账", "三个/工作日/内/原路/退回"),
    # ---- 配送时间（5）----
    ("什么时候/送货", "明天/上午/送到/自提点"),
    ("配送/时间/是/几点", "明天/上午/送到/自提点"),
    ("今天/能/到/吗", "今天/晚上/七点/前/送到"),
    ("明天/送/不/送", "明天/上午/送到/自提点"),
    ("几点/去/自提点/取", "明天/中午/十二点/后/可以/取"),
    # ---- 自提点在哪（4）----
    ("自提点/在/哪", "小区/东门/超市/门口"),
    ("自提点/地址", "小区/东门/超市/门口"),
    ("去/哪里/取/货", "小区/东门/超市/门口"),
    ("取货点/在/哪里", "小区/东门/超市/门口"),
    # ---- 缺货补发（5）----
    ("土豆/缺货/怎么办", "可以/补发/或者/退款"),
    ("缺货/能/补发/吗", "可以/补发/或者/退款"),
    ("没货/了/怎么办", "可以/补发/或者/退款"),
    ("缺货/怎么/处理", "可以/补发/或者/退款"),
    ("缺货/会/退款/吗", "缺货/自动/退款/或者/补发"),
    # ---- 坏果理赔（5）----
    ("苹果/压坏/了/怎么办", "拍照/发给/团长/理赔"),
    ("番茄/烂了/怎么办", "拍照/发给/团长/理赔"),
    ("蔬菜/发霉/了", "拍照/发给/团长/理赔"),
    ("坏果/怎么/赔", "拍照/发给/团长/理赔"),
    ("收到/坏果/怎么办", "拍照/发给/团长/理赔"),
    # ---- 价格（4）----
    ("番茄/多少钱/一斤", "番茄/五元/一斤"),
    ("土豆/多少钱", "土豆/三斤/十元"),
    ("苹果/价格", "苹果/六元/一斤"),
    ("蔬菜/贵/不/贵", "价格/实惠/不/贵"),
    # ---- 新鲜与保存（4）----
    ("蔬菜/新鲜/吗", "当天/采摘/当天/送到"),
    ("水果/新鲜/吗", "当天/采摘/当天/送到"),
    ("菜/新/不/新鲜", "当天/采摘/当天/送到"),
    ("能/放/几天", "放/冰箱/两天/内/吃完"),
    # ---- 取消与改订单（5）----
    ("怎么/取消/订单", "截单/前/可以/取消"),
    ("能/改/地址/吗", "截单/前/可以/改/地址"),
    ("想/取消/订单", "截单/前/可以/取消"),
    ("订单/还/能/改/吗", "截单/前/可以/改/地址"),
    ("下单/后/能/改/吗", "截单/前/可以/改/地址"),
    # ---- 问候与找团长（4）----
    ("你好", "你好/请问/有/什么/可以/帮/您"),
    ("请问/找/谁", "请/联系/团长"),
    ("团长/电话", "群/公告/里/有/团长/电话"),
    ("谢谢", "不/客气/有/问题/再/找/团长"),
    # ---- 起送与运费（3）----
    ("多少/起送", "满/三十/免/运费"),
    ("要/运费/吗", "满/三十/免/运费"),
    ("满减/活动/有/吗", "满/三十/减/五元"),
]

QA_TEST = [
    ("退钱/几天/到账", "三个/工作日/内/原路/退回"),      # 退款：换了说法，答案相同
    ("送货/时间/几点", "明天/上午/送到/自提点"),          # 配送
    ("自提点/在/哪里", "小区/东门/超市/门口"),            # 自提点
    ("缺货/怎么办", "可以/补发/或者/退款"),               # 缺货
    ("苹果/烂了/怎么办", "拍照/发给/团长/理赔"),          # 坏果
    ("土豆/多少钱/一斤", "土豆/三斤/十元"),               # 价格
    ("番茄/新鲜/吗", "当天/采摘/当天/送到"),              # 新鲜
    ("能/取消/订单/吗", "截单/前/可以/取消"),            # 订单
    ("你好/请问", "你好/请问/有/什么/可以/帮/您"),        # 问候
    ("有/运费/吗", "满/三十/免/运费"),                    # 运费
]


def toks(s):
    """把 '退款/多久/到账' 切成 ['退款', '多久', '到账']"""
    return [w for w in s.split("/") if w]


_CACHE = {}


# ============================================================
# ② 词表与语料
# ============================================================
def load_qa():
    """
    返回 (pairs, words, idx, inv)
      pairs : [{"id": "T01", "q": [词...], "a": [词...], "split": "train"}, ...]
      words : [<Q>, <A>, <EOS>] + 按拼音排序的所有真词
      idx   : {词: 编号}  编号 0..V-1，就是词表头的第几行
      inv   : 编号 → 词

    注意：词表是从「训练 + 留出」全部问答里扫出来的，
          但词向量只从「训练集」的搭配里补 —— 留出集的答案不让模型提前看见。
    """
    if "qa" in _CACHE:
        return _CACHE["qa"]
    pairs = []
    for i, (q, a) in enumerate(QA_TRAIN):
        pairs.append({"id": "T%02d" % (i + 1), "q": toks(q), "a": toks(a), "split": "train"})
    for i, (q, a) in enumerate(QA_TEST):
        pairs.append({"id": "E%02d" % (i + 1), "q": toks(q), "a": toks(a), "split": "test"})

    seen = []
    seen_set = set()
    for p in pairs:
        for w in p["q"] + p["a"]:
            if w not in seen_set:
                seen_set.add(w)
                seen.append(w)
    words = SPECIAL + sorted(seen)
    idx = {w: i for i, w in enumerate(words)}
    inv = list(words)
    _CACHE["qa"] = (pairs, words, idx, inv)
    return _CACHE["qa"]


def split_pairs(split="train"):
    pairs = load_qa()[0]
    return [p for p in pairs if p["split"] == split]


def stats():
    pairs, words, idx, inv = load_qa()
    tr = split_pairs("train")
    te = split_pairs("test")
    q_len = [len(p["q"]) for p in pairs]
    a_len = [len(p["a"]) for p in pairs]
    return dict(n_all=len(pairs), n_train=len(tr), n_test=len(te),
                n_vocab=len(words), n_word=len(words) - len(SPECIAL),
                avg_q=sum(q_len) / len(q_len), avg_a=sum(a_len) / len(a_len),
                max_q=max(q_len), max_a=max(a_len))


# ============================================================
# ③ 词向量：老词复用第 24 课，新词用「邻居平均」补坐标
# ============================================================
def build_space(words=None, seed=SEED):
    """
    返回 {词: [16 个数]}。

    为什么不能直接用第 24 课的词向量？
      第 24 课只有 103 个词，本课的问句里有「多久、怎么、可以、明天」这些新词，
      词表里没有它们，模型就看不见（第 27 课坑 6 已经踩过）。

    补坐标的办法很土但有效：
      - 老词（103 个里有的）：直接拿第 24 课训练好的 16 维向量；
      - 新词：在训练语料里找和它挨着（左右各 2 个词）的老词，
              把这些老词的向量平均一下，当作新词的坐标；
      - 一个老邻居都没有的（比如 <Q> <A> <EOS>）：给一组固定种子的随机小数。
    """
    if "space" in _CACHE and words is None:
        return _CACHE["space"]
    if words is None:
        words = load_qa()[1]
    base, _vocab, _cnt = A24.load_space()
    rng = random.Random(seed)
    space = {}
    for w in words:
        if w in base:
            space[w] = list(base[w])              # 老词：原封不动复用

    # 统计训练语料里「谁和谁挨着」
    neighbors = {w: Counter() for w in words}
    for p in split_pairs("train"):
        seq = p["q"] + p["a"]
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1

    # 新词：用老邻居的向量平均补位
    for w in words:
        if w in space:
            continue
        vecs = [base[n] for n, _c in neighbors[w].items() if n in base]
        if vecs:
            space[w] = [sum(v[k] for v in vecs) / len(vecs) for k in range(DIM)]
        else:
            space[w] = [rng.gauss(0.0, 0.2) for _ in range(DIM)]
    if words == load_qa()[1]:
        _CACHE["space"] = space
    return space


# ============================================================
# ④ 模板与训练样本
# ============================================================
def encode_question(q):
    """
    问题词列表 → 喂给模型的「前缀」：
        <Q> 退款 多久 到账 <A>
    模型看到这个前缀，下一个要猜的词就是答案的第一个词。
    """
    return [Q_TOK] + list(q) + [A_TOK]


def decode_answer(tokens):
    """把模型吐出来的词列表拼成一句话（去掉 <EOS> 之后的部分）"""
    return "".join(t for t in tokens if t not in SPECIAL)


def samples(pairs=None, mask_question=True):
    """
    把问答拆成「前缀 → 猜下一个词」的填空题。返回 [(前缀词列表, 目标词编号), ...]

    mask_question=True（默认，本课正题）：
        只给「答案部分」出题。以「退款/多久/到账 → 三个/工作日/内/原路/退回」为例：
            前缀 <Q> 退款 多久 到账 <A>            → 猜 三个
            前缀 <Q> 退款 多久 到账 <A> 三个       → 猜 工作日
            ...
            前缀 <Q> 退款 多久 到账 <A> 三个 工作日 内 原路 退回 → 猜 <EOS>
        问题那几个词**不出题**（不要求模型学会写问题）。

    mask_question=False（对照组，整条序列一起猜）：
        连特殊符号和问题也一起出题：
            <Q> → 猜 退款；<Q> 退款 → 猜 多久；…；<Q> 问题 → 猜 <A>；
            <Q> 问题 <A> 答案 → 猜 <EOS>
        这就是第 27 课「整句续写」的做法，只是换了模板。
    """
    if pairs is None:
        pairs = split_pairs("train")
    _pairs, words, idx, inv = load_qa()
    out = []
    for p in pairs:
        q, a = p["q"], p["a"]
        full = [Q_TOK] + q + [A_TOK] + a + [EOS]
        if mask_question:
            start = len(q) + 2          # 只从 <A> 后面开始出题
        else:
            start = 1                   # 从 <Q> 的下一个词开始，整条序列全出题
        for t in range(start, len(full)):
            out.append((full[:t], idx[full[t]]))
    return out


# ============================================================
# ⑤ 尺子：命中率
# ============================================================
def exact_match(pred_tokens, gold_tokens):
    """整句命中：模型吐出的答案词序列和标准答案一模一样（不算 <EOS>）"""
    return list(pred_tokens) == list(gold_tokens)


def token_prf(pred_tokens, gold_tokens):
    """
    按「词」比对，返回 (对上的词数, 预测词数, 标准词数)。
    用途：整句命中太严（差一个字就 0 分），词级重合能看出「答对了几成」。
    """
    hit = sum(1 for a, b in zip(pred_tokens, gold_tokens) if a == b)
    return hit, len(pred_tokens), len(gold_tokens)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    pairs, words, idx, inv = load_qa()
    st = stats()
    print("问答语料：%d 条 = 训练 %d + 留出 %d" % (st["n_all"], st["n_train"], st["n_test"]))
    print("词表：%d 个 = 3 个特殊符号 + %d 个真词" % (st["n_vocab"], st["n_word"]))
    print("问题平均 %.2f 词（最长 %d），答案平均 %.2f 词（最长 %d）"
          % (st["avg_q"], st["max_q"], st["avg_a"], st["max_a"]))
    print()
    print("前 3 条训练问答，套上模板后长这样：")
    for p in split_pairs("train")[:3]:
        print("    %s  %s → %s" % (p["id"], " ".join(p["q"]), " ".join(p["a"])))
        print("        模板：%s" % " ".join(encode_question(p["q"])))
    print()
    rows = samples()
    rows_all = samples(mask_question=False)
    print("只给答案出题（mask）：%d 道填空题" % len(rows))
    print("连问题也出题（不 mask）：%d 道填空题" % len(rows_all))
    print()
    space = build_space()
    base, _v, _c = A24.load_space()
    old = [w for w in words if w in base]
    new = [w for w in words if w not in base and w not in SPECIAL]
    print("词向量：老词 %d 个直接复用第 24 课，新词 %d 个用邻居平均补位，特殊符号 %d 个随机"
          % (len(old), len(new), len(SPECIAL)))
    print("新词里前 8 个：%s" % " / ".join(new[:8]))
    for w in new[:3]:
        print("    %-4s 向量前 4 个数：%s" % (w, ["%+.4f" % x for x in space[w][:4]]))
    print()
    print("模板编码示例：")
    p = split_pairs("train")[0]
    print("    encode_question(%s) = %s" % (p["q"], encode_question(p["q"])))
    print("    第一条样本：前缀 %s → 猜「%s」"
          % (" ".join(rows[0][0]), inv[rows[0][1]]))
    print("    最后一条样本：前缀 %s → 猜「%s」"
          % (" ".join(rows[-1][0]), inv[rows[-1][1]]))
