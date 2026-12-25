# -*- coding: utf-8 -*-
"""
day29_dialog.py —— 第 29 课的公共底座（「多轮对话」的原料仓）

第 28 课的模型只会「一问一答」：
    <Q> 退款 多久 到账 <A> 三个 工作日 内 原路 退回 <EOS>   → 停笔，转头就忘

这一课要让它学会「接着上一句聊」：
    第 1 轮：<Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS>
    第 2 轮：<Q> 那 土豆 呢 <A> 土豆 三斤 十元 <EOS>
    ↑ 第 2 轮的问题里根本没有「多少钱」，全靠前面那轮的历史撑着。

统一模板（单轮只是「只有 1 轮的多轮」，完全同一套写法）：
    <Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS> ...
每一轮都用 <EOS> 收尾，历史 = 前面几轮的 <Q> 问 <A> 答 <EOS> 原样拼起来。

本文件只做原料和尺子，不碰模型：
  ① 语料：12 段训练对话 + 4 段留出对话（每段 2～4 轮）
  ② 词表：第 28 课的 132 个 + 2 个新词「那」「呢」= 134 个
  ③ 词向量：老词直接复用第 28 课；新词用「邻居平均」补坐标
  ④ 训练样本：每一轮的「答案词 + <EOS>」各出一道填空题，前面所有轮只当前缀
  ⑤ 尺子：整句命中 / 首词命中 / 词级重合（与第 28 课同一把尺子）

运行：python day29_dialog.py   （体检打印，不写文件）
"""
import random
from collections import Counter

import day28_qa as Q28        # 第 28 课：单轮问答语料、词表、词向量
import day24_data as A24      # 第 24 课：103 个老词的 16 维向量

DIM = 16
SEED = 20261217               # 第 29 课的新种子
Q_TOK = Q28.Q_TOK             # <Q>
A_TOK = Q28.A_TOK             # <A>
EOS = Q28.EOS                 # <EOS>
SPECIAL = Q28.SPECIAL

# 第 29 课新增的两个词：追问必备的「那……呢」
NEW_WORDS = ["那", "呢"]

# ============================================================
# ① 语料：12 段训练对话（每段 2～4 轮）
#    写法：("问题词/用斜杠隔开", "答案词/用斜杠隔开")
#    注意「那 苹果 呢」在不同话题下答案不同 —— 必须看历史才知道问的是什么
# ============================================================
DIALOG_TRAIN = [
    # S01 价格追问：番茄 → 土豆 → 苹果（追问的回答更短：省掉主语）
    ("S01", [
        ("番茄/多少钱/一斤", "番茄/五元/一斤"),
        ("那/土豆/呢", "三斤/十元"),
        ("那/苹果/呢", "六元/一斤"),
    ]),
    # S02 新鲜度追问：蔬菜 → 水果 → 苹果
    ("S02", [
        ("蔬菜/新鲜/吗", "当天/采摘/当天/送到"),
        ("那/水果/呢", "当天/采摘/当天/送到"),
        ("那/苹果/呢", "当天/采摘/当天/送到"),
    ]),
    # S03 坏果理赔追问：苹果 → 番茄 → 蔬菜
    ("S03", [
        ("苹果/压坏/了/怎么办", "拍照/发给/团长/理赔"),
        ("那/番茄/呢", "拍照/理赔"),
        ("那/蔬菜/呢", "拍照/理赔"),
    ]),
    # S04 缺货追问：土豆 → 苹果
    ("S04", [
        ("土豆/缺货/怎么办", "可以/补发/或者/退款"),
        ("那/苹果/呢", "补发/或者/退款"),
    ]),
    # S05 配送时间追问：今天 → 明天
    ("S05", [
        ("什么时候/送货", "明天/上午/送到/自提点"),
        ("那/今天/呢", "今天/晚上/七点/前/送到"),
        ("那/明天/呢", "明天/上午/送到/自提点"),
    ]),
    # S06 取消与改地址
    ("S06", [
        ("怎么/取消/订单", "截单/前/可以/取消"),
        ("那/改/地址/呢", "截单/前/可以/改/地址"),
        ("自提点/在/哪", "小区/东门/超市/门口"),
    ]),
    # S07 退款流程
    ("S07", [
        ("退款/怎么/申请", "打开/订单/点/退款/直接/申请"),
        ("退款/到/哪里/了", "原路/退回/微信/零钱"),
        ("多久/能/到账", "三个/工作日/内/原路/退回"),
    ]),
    # S08 保存与新鲜
    ("S08", [
        ("能/放/几天", "放/冰箱/两天/内/吃完"),
        ("那/苹果/呢", "两天/内/吃完"),
        ("蔬菜/新鲜/吗", "当天/采摘/当天/送到"),
    ]),
    # S09 起送与满减
    ("S09", [
        ("多少/起送", "满/三十/免/运费"),
        ("要/运费/吗", "满/三十/免/运费"),
        ("满减/活动/有/吗", "满/三十/减/五元"),
    ]),
    # S10 问候与找团长
    ("S10", [
        ("你好", "你好/请问/有/什么/可以/帮/您"),
        ("团长/电话", "群/公告/里/有/团长/电话"),
        ("请问/找/谁", "请/联系/团长"),
    ]),
    # S11 话题切换：先问价，再问新鲜度
    ("S11", [
        ("苹果/价格", "苹果/六元/一斤"),
        ("那/番茄/呢", "五元/一斤"),
        ("番茄/新鲜/吗", "当天/采摘/当天/送到"),
    ]),
    # S12 话题切换：先问理赔，再问保存
    ("S12", [
        ("番茄/烂了/怎么办", "拍照/发给/团长/理赔"),
        ("那/土豆/呢", "拍照/理赔"),
        ("能/放/几天", "放/冰箱/两天/内/吃完"),
    ]),
]

# ============================================================
# ② 留出对话：4 段，训练时一个字都不给看
#    重点考「那 苹果 呢 / 那 土豆 呢 / 那 番茄 呢」在历史不同时答案不同
# ============================================================
DIALOG_TEST = [
    # E01 价格追问
    ("E01", [
        ("土豆/多少钱", "土豆/三斤/十元"),
        ("那/苹果/呢", "六元/一斤"),
        ("那/番茄/呢", "五元/一斤"),
    ]),
    # E02 坏果理赔追问
    ("E02", [
        ("蔬菜/发霉/了", "拍照/发给/团长/理赔"),
        ("那/苹果/呢", "拍照/理赔"),
        ("那/土豆/呢", "拍照/理赔"),
    ]),
    # E03 配送时间追问
    ("E03", [
        ("什么时候/送货", "明天/上午/送到/自提点"),
        ("那/今天/呢", "今天/晚上/七点/前/送到"),
        ("几点/去/自提点/取", "明天/中午/十二点/后/可以/取"),
    ]),
    # E04 缺货 + 退款混合
    ("E04", [
        ("没货/了/怎么办", "可以/补发/或者/退款"),
        ("那/苹果/呢", "补发/或者/退款"),
        ("退款/多久/到账", "三个/工作日/内/原路/退回"),
    ]),
]


def toks(s):
    """把 '那/土豆/呢' 切成 ['那', '土豆', '呢']"""
    return [w for w in s.split("/") if w]


def _make_sessions(raw, split):
    out = []
    for sid, turns in raw:
        ts = [{"q": toks(q), "a": toks(a)} for q, a in turns]
        out.append({"id": sid, "split": split, "turns": ts})
    return out


_CACHE = {}


# ============================================================
# ③ 词表：第 28 课的 132 个 + 新词（追加在后面，老词编号不变）
# ============================================================
def load_dialog():
    """
    返回 (sessions, words, idx, inv)
      sessions : 16 段对话（12 训练 + 4 留出）
      words    : 第 28 课的 132 个 + ['呢', '那'] = 134 个
      idx/inv  : 词 ↔ 编号
    老词编号保持 0..131 不变 → 第 28 课的存档可以「热启动」直接接着训。
    """
    if "dialog" in _CACHE:
        return _CACHE["dialog"]
    _p28, w28, _i28, _v28 = Q28.load_qa()
    sessions = _make_sessions(DIALOG_TRAIN, "train") + _make_sessions(DIALOG_TEST, "test")
    words = list(w28) + sorted(NEW_WORDS)
    idx = {w: i for i, w in enumerate(words)}
    inv = list(words)
    _CACHE["dialog"] = (sessions, words, idx, inv)
    return _CACHE["dialog"]


def split_sessions(split="train"):
    sessions = load_dialog()[0]
    return [s for s in sessions if s["split"] == split]


def session_turns(sessions=None):
    """把对话拆成一轮一条的扁平列表，方便统计"""
    if sessions is None:
        sessions = load_dialog()[0]
    out = []
    for s in sessions:
        for t, turn in enumerate(s["turns"]):
            out.append({"sid": s["id"], "split": s["split"], "turn": t + 1,
                        "q": turn["q"], "a": turn["a"]})
    return out


def stats():
    sessions = load_dialog()[0]
    tr = split_sessions("train")
    te = split_sessions("test")
    all_turns = session_turns(sessions)
    tr_turns = [x for x in all_turns if x["split"] == "train"]
    te_turns = [x for x in all_turns if x["split"] == "test"]
    tr_len = [len(s["turns"]) for s in tr]
    te_len = [len(s["turns"]) for s in te]
    q_len = [len(x["q"]) for x in all_turns]
    a_len = [len(x["a"]) for x in all_turns]
    follow = [x for x in all_turns if x["turn"] >= 2]
    return dict(n_all=len(sessions), n_train=len(tr), n_test=len(te),
                turns_all=len(all_turns), turns_train=len(tr_turns), turns_test=len(te_turns),
                avg_turns_tr=sum(tr_len) / len(tr_len), max_turns_tr=max(tr_len),
                avg_turns_te=sum(te_len) / len(te_len),
                avg_q=sum(q_len) / len(q_len), max_q=max(q_len),
                avg_a=sum(a_len) / len(a_len), max_a=max(a_len),
                n_follow=len(follow),
                n_follow_train=sum(1 for x in tr_turns if x["turn"] >= 2))


# ============================================================
# ④ 词向量：老词用第 28 课的，新词用「邻居平均」补位
# ============================================================
def build_space():
    """
    返回 {词: [16 个数]}，共 134 个词。
      - 第 28 课词表里的 132 个：直接拿 Q28.build_space() 的结果（一个字不改）；
      - 新词「那」「呢」：在训练语料（第 28 课 44 条单轮 + 第 29 课 12 段对话）里
        找左右各 2 个词范围内的老邻居，把老邻居的向量平均一下当坐标。
    只用训练语料统计邻居 —— 留出对话不参与，避免数据泄漏。
    """
    if "space" in _CACHE:
        return _CACHE["space"]
    space28 = Q28.build_space()
    _s, words, _i, _v = load_dialog()
    space = {w: list(space28[w]) for w in space28}

    neighbors = {w: Counter() for w in words}
    # 第 28 课训练问答（单轮）
    for p in Q28.split_pairs("train"):
        seq = [Q_TOK] + p["q"] + [A_TOK] + p["a"] + [EOS]
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1
    # 第 29 课训练对话（多轮）
    for s in split_sessions("train"):
        seq = flatten_turns(s["turns"])
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1

    rng = random.Random(SEED)
    for w in words:
        if w in space:
            continue
        vecs = [space28[n] for n, _c in neighbors[w].items() if n in space28]
        if vecs:
            space[w] = [sum(v[k] for v in vecs) / len(vecs) for k in range(DIM)]
        else:
            space[w] = [rng.gauss(0.0, 0.2) for _ in range(DIM)]
    _CACHE["space"] = space
    return space


# ============================================================
# ⑤ 模板与训练样本
# ============================================================
def flatten_turns(turns):
    """
    把若干轮拼成模板串：
        [<Q>, q1..., <A>, a1..., <EOS>, <Q>, q2..., <A>, a2..., <EOS>, ...]
    历史就是这样一段一段拼起来的 —— 没有任何「记忆」，全靠把它重新喂进去。
    """
    out = []
    for t in turns:
        q = t["q"] if isinstance(t, dict) else t.q
        a = t["a"] if isinstance(t, dict) else t.a
        out += [Q_TOK] + list(q) + [A_TOK] + list(a) + [EOS]
    return out


def encode_turn(history, q):
    """
    历史若干轮 + 当前问题 → 喂给模型的前缀：
        <Q> 问1 <A> 答1 <EOS> ... <Q> 当前问 <A>
    模型看到这个前缀，下一个要猜的词就是当前答案的第一个词。
    """
    return flatten_turns(history) + [Q_TOK] + list(q) + [A_TOK]


def samples(sessions=None, mask_question=True):
    """
    把每段对话的每一轮拆成「前缀 → 猜下一个词」的填空题。

    mask_question=True（默认）：
        只给「当前这一轮的答案词 + <EOS>」出题；前面几轮只当前缀。
        例：S01 第 2 轮「那 土豆 呢」：
            前缀 <Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS> <Q> 那 土豆 呢 <A>
              → 猜 土豆；… → 猜 <EOS>；然后第 3 轮接着拼。
    mask_question=False（对照组）：
        连历史里的问答也一起出题（把历史当课文背），题数会暴涨。
    """
    if sessions is None:
        sessions = split_sessions("train")
    _s, _w, idx, _inv = load_dialog()
    out = []
    for s in sessions:
        turns = s["turns"]
        for t, turn in enumerate(turns):
            history = turns[:t]
            base = encode_turn(history, turn["q"])
            target_seq = turn["a"] + [EOS]
            if not mask_question:
                # 不掩码：把这一轮之前的历史也全部当目标（只用于对照实验）
                full = flatten_turns(history) + [Q_TOK] + turn["q"] + [A_TOK] + target_seq
                for k in range(1, len(full)):
                    out.append((full[:k], idx[full[k]]))
                continue
            for k in range(len(target_seq)):
                out.append((base + target_seq[:k], idx[target_seq[k]]))
    return out


def single_turn_as_sessions(pairs):
    """把第 28 课的 (q, a) 问答包装成「只有 1 轮的对话」，复用同一套评估"""
    out = []
    for p in pairs:
        out.append({"id": p["id"], "split": p["split"],
                    "turns": [{"q": p["q"], "a": p["a"]}]})
    return out


# ============================================================
# ⑥ 尺子：与第 28 课同一把
# ============================================================
def exact_match(pred_tokens, gold_tokens):
    return list(pred_tokens) == list(gold_tokens)


def token_prf(pred_tokens, gold_tokens):
    hit = sum(1 for a, b in zip(pred_tokens, gold_tokens) if a == b)
    return hit, len(pred_tokens), len(gold_tokens)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    sessions, words, idx, inv = load_dialog()
    st = stats()
    print("多轮对话语料：%d 段 = 训练 %d + 留出 %d" % (st["n_all"], st["n_train"], st["n_test"]))
    print("  训练：%d 段 / %d 轮（平均 %.2f 轮，最长 %d 轮，追问 %d 轮）"
          % (st["n_train"], st["turns_train"], st["avg_turns_tr"], st["max_turns_tr"], st["n_follow_train"]))
    print("  留出：%d 段 / %d 轮（平均 %.2f 轮）" % (st["n_test"], st["turns_test"], st["avg_turns_te"]))
    print("  每轮问题平均 %.2f 词（最长 %d），答案平均 %.2f 词（最长 %d）"
          % (st["avg_q"], st["max_q"], st["avg_a"], st["max_a"]))
    print()
    print("词表：%d 个 = 第 28 课 132 个 + 新词 %s" % (len(words), NEW_WORDS))
    print("  老词编号保持不变：%s=%d，%s=%d；新词追加在末尾：%s=%d，%s=%d"
          % (words[0], idx[words[0]], words[131], idx[words[131]],
             words[132], idx[words[132]], words[133], idx[words[133]]))
    print()
    # 检查所有对话里的词都在词表里
    missing = []
    for s in sessions:
        for t in s["turns"]:
            for w in t["q"] + t["a"]:
                if w not in idx:
                    missing.append(w)
    print("词表覆盖检查：缺失 %d 个词 %s" % (len(missing), sorted(set(missing)) if missing else ""))
    print()
    print("模板示例（S01 前两轮）：")
    s = split_sessions("train")[0]
    print("  第 1 轮前缀：%s" % " ".join(encode_turn([], s["turns"][0]["q"])))
    print("  第 2 轮前缀：%s" % " ".join(encode_turn(s["turns"][:1], s["turns"][1]["q"])))
    print()
    rows = samples()
    rows_all = samples(mask_question=False)
    print("只给当前轮答案出题（mask）：%d 道填空题" % len(rows))
    print("连历史也出题（不 mask）    ：%d 道填空题" % len(rows_all))
    print("  最后一道题：前缀 %s → 猜「%s」" % (" ".join(rows[-1][0][-8:]), inv[rows[-1][1]]))
    print()
    space = build_space()
    print("词向量：%d 个词 × 16 维（老词 132 个复用第 28 课，新词 2 个邻居平均）" % len(space))
    for w in NEW_WORDS:
        print("  %-3s 向量前 4 个数：%s" % (w, ["%+.4f" % x for x in space[w][:4]]))
