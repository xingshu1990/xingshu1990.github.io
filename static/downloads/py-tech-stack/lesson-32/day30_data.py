# -*- coding: utf-8 -*-
"""
day30_data.py —— 第 30 课的公共底座（「工具调用」的原料仓）

第 29 课的多轮模型只会聊天：
    <Q> 土豆 多少钱 <A> 土豆 三斤 十元 <EOS>
    它并不知道「今天土豆到底多少钱」—— 那句「三斤 十元」是背下来的，不是查出来的。

这一课让它学会「开单子、让程序去跑腿」：
    <Q> 土豆 多少钱 <A> <TOOL> {"tool":"查价格","args":{"商品":"土豆"}} <EOS>
                       <RES> 土豆 三斤 十元 <EOS> <A> 土豆 三斤 十元 <EOS>
    ↑ 模型只写「办事单」（<TOOL> 后面那段 JSON）           ↑ 程序查完把结果塞回上下文
    ↑ 程序解析 JSON → 校验 → 调本地函数 → 拿到结果        ↑ 模型看着结果再说人话

统一模板（一个「用了工具的轮次」）：
    <Q> 问题 <A> <TOOL> {JSON} <EOS> <RES> 工具结果 <EOS> <A> 最终回答 <EOS>
不用工具的轮次，还是第 29 课的老样子：
    <Q> 问题 <A> 回答 <EOS>

本文件只做原料和尺子，不碰模型：
  ① 语料：18 段训练对话 + 4 段留出对话（社区团购客服，4 个工具）
  ② 词表：第 29 课的 134 个 + 29 个新词 = 163 个（老词编号 0..133 不变）
  ③ 词向量：老词复用第 29 课；新词随机给坐标（新词之间余弦 < 0.55、与老词 < 0.72，分得开）
  ④ 训练样本：每轮拆成填空题（工具单的每个 token 都出题；<RES> 里的内容不出题）
  ⑤ 尺子：JSON 合法 / 工具名对 / 参数对 / 最终回答命中

运行：python day30_data.py   （体检打印，不写文件）
"""
import json
import math
import random
from collections import Counter

import day29_dialog as D29

DIM = 16
SEED = 20261218

Q_TOK = D29.Q_TOK        # <Q>
A_TOK = D29.A_TOK        # <A>
EOS = D29.EOS            # <EOS>
TOOL_TOK = "<TOOL>"
RES_TOK = "<RES>"

# ============================================================
# ① 新增词：JSON 标点 / 键名 / 4 个工具名 / 参数键 / 数据里的新词
#    顺序写死，保证编号稳定；老词 0..133 一个都不动
# ============================================================
NEW_SPECIAL = [TOOL_TOK, RES_TOK]
NEW_PUNCT = ["{", "}", ":", ",", '"']
NEW_KEYS = ["tool", "args", "查价格", "查库存", "算运费", "查订单", "商品", "订单号"]
NEW_WORDS = ["鸡蛋", "八元", "还剩", "五份", "十份", "三份",
             "公司", "乡下", "A1024", "A1025", "A1026", "已", "发货", "签收"]
NEW_TOKENS = NEW_SPECIAL + NEW_PUNCT + NEW_KEYS + NEW_WORDS     # 共 29 个（「地址」第 29 课已有，不重复加）

# ============================================================
# ② 工具的数据表（和 day30_tools.py 里的函数用的是同一张表）
#    值都是「词表里的词」，方便直接拼回 <RES> 段
# ============================================================
PRICE = {
    "番茄": ["番茄", "五元", "一斤"],
    "土豆": ["土豆", "三斤", "十元"],
    "苹果": ["苹果", "六元", "一斤"],
    "鸡蛋": ["鸡蛋", "八元", "一斤"],
}
STOCK = {
    "番茄": ["番茄", "还剩", "十份"],
    "土豆": ["土豆", "还剩", "五份"],
    "苹果": ["苹果", "还剩", "三份"],
    "鸡蛋": ["鸡蛋", "还剩", "五份"],
}
FREIGHT = {
    "小区": ["小区", "免", "运费"],
    "公司": ["公司", "运费", "五元"],
    "乡下": ["乡下", "运费", "十元"],
}
ORDERS = {
    "A1024": ["订单", "A1024", "已", "发货"],
    "A1025": ["订单", "A1025", "已", "签收"],
    "A1026": ["订单", "A1026", "已", "取消"],
}

# 工具名 → (参数名, 数据表, 对应的本地函数名)
SCHEMA = {
    "查价格": ("商品", PRICE, "tool_price"),
    "查库存": ("商品", STOCK, "tool_stock"),
    "算运费": ("地址", FREIGHT, "tool_freight"),
    "查订单": ("订单号", ORDERS, "tool_order"),
}


# ============================================================
# ③ 语料：18 段训练对话 + 4 段留出对话
#    每轮写法：(问题, 工具名或 None, 参数值)
#      工具名 None  → 不需要工具，直接回答（答案从 DIRECT_ANS 里按问题取）
#      工具名有值   → 参数键由 SCHEMA 决定，结果和最终回答都从数据表自动生成
# ============================================================
# 不需要工具、直接回答的问题 → 答案（沿用第 29 课的答法）
DIRECT_ANS = {
    "退款/怎么/申请": "打开/订单/点/退款/直接/申请",
    "那/退款/多久/到账": "三个/工作日/内/原路/退回",
    "退款/到/哪里/了": "原路/退回/微信/零钱",
    "自提点/在/哪": "小区/东门/超市/门口",
    "你好": "你好/请问/有/什么/可以/帮/您",
    "满减/活动/有/吗": "满/三十/减/五元",
    "要/运费/吗": "满/三十/免/运费",
    "怎么/取消/订单": "截单/前/可以/取消",
}

DIALOG_TRAIN_RAW = [
    # T01 价格追问：番茄 → 土豆 → 苹果（追问里没有「多少钱」，靠历史知道还在问价）
    ("T01", [
        ("番茄/多少钱/一斤", "查价格", "番茄"),
        ("那/土豆/呢", "查价格", "土豆"),
        ("那/苹果/呢", "查价格", "苹果"),
    ]),
    # T02 库存追问：土豆 → 苹果 → 番茄
    ("T02", [
        ("土豆/还/有/货/吗", "查库存", "土豆"),
        ("那/苹果/呢", "查库存", "苹果"),
        ("那/番茄/呢", "查库存", "番茄"),
    ]),
    # T03 运费追问：小区 → 公司 → 乡下
    ("T03", [
        ("送到/小区/要/运费/吗", "算运费", "小区"),
        ("那/公司/呢", "算运费", "公司"),
        ("那/乡下/呢", "算运费", "乡下"),
    ]),
    # T04 订单追问：A1024 → A1025 → A1026
    ("T04", [
        ("订单/A1024/到/哪/了", "查订单", "A1024"),
        ("订单/A1025/呢", "查订单", "A1025"),
        ("订单/A1026/呢", "查订单", "A1026"),
    ]),
    # T05 鸡蛋：先问价，再问库存（同一个商品，换工具）
    ("T05", [
        ("鸡蛋/多少钱", "查价格", "鸡蛋"),
        ("鸡蛋/还/有/吗", "查库存", "鸡蛋"),
    ]),
    # T06 话题切换：价格追问 → 运费
    ("T06", [
        ("苹果/多少钱", "查价格", "苹果"),
        ("那/土豆/呢", "查价格", "土豆"),
        ("送到/乡下/运费/多少", "算运费", "乡下"),
    ]),
    # T07 全程不用工具（第 29 课的老本行，不能忘）
    ("T07", [
        ("退款/怎么/申请", None, None),
        ("那/退款/多久/到账", None, None),
        ("自提点/在/哪", None, None),
    ]),
    # T08 直接答 + 查价
    ("T08", [
        ("你好", None, None),
        ("土豆/多少钱", "查价格", "土豆"),
    ]),
    # T09 订单追问（带「发货 了 吗」）
    ("T09", [
        ("订单/A1024/发货/了/吗", "查订单", "A1024"),
        ("那/A1025/呢", "查订单", "A1025"),
    ]),
    # T10 同一商品先查库存再查价（意图切换）
    ("T10", [
        ("番茄/还/有/吗", "查库存", "番茄"),
        ("番茄/多少钱", "查价格", "番茄"),
    ]),
    # T11 运费追问：公司 → 小区
    ("T11", [
        ("公司/运费/多少", "算运费", "公司"),
        ("那/小区/呢", "算运费", "小区"),
    ]),
    # T12 直接答 + 查价
    ("T12", [
        ("满减/活动/有/吗", None, None),
        ("鸡蛋/多少钱", "查价格", "鸡蛋"),
    ]),
    # T13 库存：换一个开头问法（苹果 还 有 吗）
    ("T13", [
        ("苹果/还/有/吗", "查库存", "苹果"),
        ("那/番茄/呢", "查库存", "番茄"),
    ]),
    # T14 价格：换一个开头问法（土豆 多少钱）
    ("T14", [
        ("土豆/多少钱", "查价格", "土豆"),
        ("那/番茄/呢", "查价格", "番茄"),
    ]),
    # T15 运费：送到 公司
    ("T15", [
        ("送到/公司/运费/多少", "算运费", "公司"),
        ("那/小区/呢", "算运费", "小区"),
    ]),
    # T16 订单：A1025 开头
    ("T16", [
        ("订单/A1025/到/哪/了", "查订单", "A1025"),
        ("订单/A1026/呢", "查订单", "A1026"),
    ]),
    # T17 直接答 + 查库存
    ("T17", [
        ("退款/到/哪里/了", None, None),
        ("鸡蛋/还/有/吗", "查库存", "鸡蛋"),
    ]),
    # T18 直接答 + 查价
    ("T18", [
        ("要/运费/吗", None, None),
        ("苹果/多少钱", "查价格", "苹果"),
    ]),
]

DIALOG_TEST_RAW = [
    # E01 库存三连问（每句都见过，但「苹果→鸡蛋→土豆」这个顺序没见过）
    ("E01", [
        ("苹果/还/有/吗", "查库存", "苹果"),
        ("那/鸡蛋/呢", "查库存", "鸡蛋"),
        ("那/土豆/呢", "查库存", "土豆"),
    ]),
    # E02 价格三连问（土豆→番茄→鸡蛋）
    ("E02", [
        ("土豆/多少钱", "查价格", "土豆"),
        ("那/番茄/呢", "查价格", "番茄"),
        ("那/鸡蛋/呢", "查价格", "鸡蛋"),
    ]),
    # E03 运费追问 + 查订单
    ("E03", [
        ("送到/公司/运费/多少", "算运费", "公司"),
        ("那/乡下/呢", "算运费", "乡下"),
        ("订单/A1024/到/哪/了", "查订单", "A1024"),
    ]),
    # E04 直接答 + 库存追问
    ("E04", [
        ("退款/到/哪里/了", None, None),
        ("鸡蛋/还/有/吗", "查库存", "鸡蛋"),
        ("那/番茄/呢", "查库存", "番茄"),
    ]),
]


def toks(s):
    """把 '那/土豆/呢' 切成 ['那', '土豆', '呢']"""
    return [w for w in s.split("/") if w]


# ============================================================
# ④ JSON 的「标准写法」：紧凑、无空格、中文不转义
#    这就是模型要学着吐出来的那串字
# ============================================================
def json_tokens(tool, key, val):
    """把一张办事单切成 token 列表（每个 JSON 标点/键名/工具名/参数值各占一个）"""
    return ["{", '"', "tool", '"', ":", '"', tool, '"', ",",
            '"', "args", '"', ":", "{", '"', key, '"', ":", '"', val, '"', "}", "}"]


def json_text(tool, key, val):
    """一张办事单的字符串形态：{"tool":"查价格","args":{"商品":"土豆"}}"""
    return "".join(json_tokens(tool, key, val))


def parse_call(text):
    """把字符串形态的办事单解析回字典；解析失败抛异常（由调用方兜底）"""
    return json.loads(text)


# ============================================================
# ⑤ 把原始语料展开成「轮次字典」
# ============================================================
def _expand(raw, split):
    out = []
    for sid, turns in raw:
        ts = []
        for q, tool, val in turns:
            q_t = toks(q)
            if tool is None:
                a_t = toks(DIRECT_ANS[q])
                ts.append({"q": q_t, "tool": None, "key": None, "val": None,
                           "call": None, "res": None, "a": a_t})
            else:
                key, table, _fn = SCHEMA[tool]
                res_t = list(table[val])          # 工具返回的结果词
                ts.append({"q": q_t, "tool": tool, "key": key, "val": val,
                           "call": json_tokens(tool, key, val),
                           "res": res_t, "a": list(res_t)})
        out.append({"id": sid, "split": split, "turns": ts})
    return out


_CACHE = {}


def load_tool30():
    """
    返回 (sessions, words, idx, inv)
      sessions : 16 段对话（12 训练 + 4 留出）
      words    : 第 29 课 134 个 + 29 个新词 = 163 个
    老词编号 0..133 不变 → 第 29 课存档可以热启动。
    """
    if "tool30" in _CACHE:
        return _CACHE["tool30"]
    _p29, w29, _i29, _v29 = D29.load_dialog()
    sessions = _expand(DIALOG_TRAIN_RAW, "train") + _expand(DIALOG_TEST_RAW, "test")
    words = list(w29) + NEW_TOKENS
    idx = {w: i for i, w in enumerate(words)}
    inv = list(words)
    _CACHE["tool30"] = (sessions, words, idx, inv)
    return _CACHE["tool30"]


def split_sessions(split="train"):
    sessions = load_tool30()[0]
    return [s for s in sessions if s["split"] == split]


def stats():
    sessions = load_tool30()[0]
    tr, te = split_sessions("train"), split_sessions("test")
    all_turns = [t for s in sessions for t in s["turns"]]
    tr_turns = [t for s in tr for t in s["turns"]]
    te_turns = [t for s in te for t in s["turns"]]
    tool_turns = [t for t in all_turns if t["tool"]]
    direct_turns = [t for t in all_turns if not t["tool"]]
    return dict(n_all=len(sessions), n_train=len(tr), n_test=len(te),
                turns_all=len(all_turns), turns_train=len(tr_turns),
                turns_test=len(te_turns),
                tool_turns=len(tool_turns), direct_turns=len(direct_turns),
                tool_turns_train=sum(1 for t in tr_turns if t["tool"]),
                tool_turns_test=sum(1 for t in te_turns if t["tool"]),
                follow_train=sum(1 for s in tr for t in s["turns"][1:]),
                follow_test=sum(1 for s in te for t in s["turns"][1:]))


# ============================================================
# ⑥ 模板：一轮有工具 / 没工具，各拼成什么样
# ============================================================
def turn_tokens(t):
    """
    没工具：<Q> 问 <A> 答 <EOS>
    有工具：<Q> 问 <A> <TOOL> {JSON} <EOS> <RES> 结果 <EOS> <A> 答 <EOS>
    """
    out = [Q_TOK] + list(t["q"]) + [A_TOK]
    if t["tool"] is None:
        return out + list(t["a"]) + [EOS]
    out += [TOOL_TOK] + list(t["call"]) + [EOS, RES_TOK] + list(t["res"]) + [EOS, A_TOK]
    return out + list(t["a"]) + [EOS]


def flatten_turns(turns):
    out = []
    for t in turns:
        out += turn_tokens(t)
    return out


def encode_turn(history, q):
    """历史（前几轮的完整记录）+ 当前问题 → 前缀：... <Q> 当前问 <A>"""
    return flatten_turns(history) + [Q_TOK] + list(q) + [A_TOK]


# ============================================================
# ⑦ 训练样本：每一轮拆成「前缀 → 猜下一个词」的填空题
#    · 工具调用段：<TOOL> 到 <EOS> 每个 token 都出题（模型必须自己写出 JSON）
#    · <RES> 结果 段：不出题（那是程序塞进去的，不是模型写的）
#    · 最终回答段：<A> 之后的每个 token 都出题
# ============================================================
def counterfactual_res(turn):
    """
    给这一轮编一个「价目表变了」的假结果：工具名、参数都不变，只有返回值变了。
    例：查价格(番茄) 正常返回「番茄 五元 一斤」→ 假结果「番茄 六元 一斤」。
    目的：逼模型学会「回答要照 <RES> 里写的说」，而不是背「番茄 → 五元」。
    """
    tool, val = turn["tool"], turn["val"]
    table = SCHEMA[tool][1]
    others = [v for v in table if v != val]
    other = others[len(val) % len(others)]
    alt = list(table[other])
    if tool == "查订单":
        alt[1] = val
    else:
        alt[0] = val
    return alt


def samples(sessions=None, ans_repeat=1, hist="full", cf=0):
    """
    ans_repeat：最终回答题重复几遍（默认 1）。
    hist："full" 带前面所有轮；"last1" 只带上一轮（一轮工具记录 40~42 token，带 3 轮就 120+）。
    cf：每一轮工具对话额外造几张「价目表变了」的反事实回答题（默认 0）。
        不造的话，同一个问题永远对应同一个答案，模型会偷懒背答案、根本不看 <RES>。
    """
    if sessions is None:
        sessions = split_sessions("train")
    _s, _w, idx, _inv = load_tool30()
    out = []
    ans_rows = []
    cf_rows = []
    for s in sessions:
        turns = s["turns"]
        for t, turn in enumerate(turns):
            past = turns[:t] if hist == "full" else turns[max(0, t - 1):t]
            base = encode_turn(past, turn["q"])
            if turn["tool"] is None:
                target = turn["a"] + [EOS]
                for k in range(len(target)):
                    out.append((base + target[:k], idx[target[k]]))
                continue
            call_seq = [TOOL_TOK] + turn["call"] + [EOS]
            for k in range(len(call_seq)):
                out.append((base + call_seq[:k], idx[call_seq[k]]))
            # 程序把结果塞回上下文之后，再让模型说最终回答
            after_res = base + call_seq + [RES_TOK] + turn["res"] + [EOS, A_TOK]
            target = turn["a"] + [EOS]
            for k in range(len(target)):
                ans_rows.append((after_res + target[:k], idx[target[k]]))
            # 反事实：同一张办事单，工具返回了别的内容 → 回答必须跟着变
            for _j in range(cf):
                alt = counterfactual_res(turn)
                pre_alt = base + call_seq + [RES_TOK] + alt + [EOS, A_TOK]
                tgt = alt + [EOS]
                for k in range(len(tgt)):
                    cf_rows.append((pre_alt + tgt[:k], idx[tgt[k]]))
    return out + ans_rows * ans_repeat + cf_rows


# ============================================================
# ⑧ 词向量：老词复用第 29 课；新词随机给坐标（保证两两不像）
# ============================================================
def build_space():
    if "space" in _CACHE:
        return _CACHE["space"]
    space29 = D29.build_space()
    _s, words, _i, _v = load_tool30()
    space = {w: list(space29[w]) for w in space29}

    neighbors = {w: Counter() for w in words}
    for s in split_sessions("train"):
        seq = flatten_turns(s["turns"])
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1

    # 新词的坐标：随机给，但要求两两余弦不能太像（< 0.45）
    # 为什么不用「邻居平均」？第 29 课的「那 / 呢」可以借老邻居，因为它们是虚词；
    # 本课的新词是 JSON 标点（{ } : , "）和工具名/参数值 —— 如果两个标点拿到几乎一样的
    # 向量，模型根本分不清该写 : 还是写 "，JSON 永远写不对。所以这里直接随机，保证分得开。
    rng = random.Random(SEED)

    def _cos(u, v):
        su = math.sqrt(sum(x * x for x in u))
        sv = math.sqrt(sum(x * x for x in v))
        return abs(sum(a * b for a, b in zip(u, v)) / (su * sv))

    fresh = [w for w in words if w not in space]
    placed = []
    for w in fresh:
        for _try in range(500):
            v = [rng.gauss(0.0, 0.5) for _ in range(DIM)]
            ok_new = all(_cos(v, space[u]) < 0.55 for u in placed)
            ok_old = all(_cos(v, space[u]) < 0.72 for u in space)
            if ok_new and ok_old:
                space[w] = v
                placed.append(w)
                break
        else:
            space[w] = v
            placed.append(w)
    _CACHE["space"] = space
    return space


# ============================================================
# 尺子
# ============================================================
def exact_match(pred_tokens, gold_tokens):
    return list(pred_tokens) == list(gold_tokens)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    sessions, words, idx, inv = load_tool30()
    st = stats()
    print("工具调用语料：%d 段 = 训练 %d + 留出 %d" % (st["n_all"], st["n_train"], st["n_test"]))
    print("  训练：%d 段 / %d 轮（用工具 %d 轮，直接答 %d 轮，追问 %d 轮）"
          % (st["n_train"], st["turns_train"], st["tool_turns_train"],
             st["turns_train"] - st["tool_turns_train"], st["follow_train"]))
    print("  留出：%d 段 / %d 轮（用工具 %d 轮）"
          % (st["n_test"], st["turns_test"], st["tool_turns_test"]))
    print("  合计：%d 轮（用工具 %d 轮 + 直接答 %d 轮）"
          % (st["turns_all"], st["tool_turns"], st["direct_turns"]))
    print()
    print("词表：%d 个 = 第 29 课 134 个 + 新词 %d 个" % (len(words), len(NEW_TOKENS)))
    print("  老词编号不变：%s=%d，%s=%d；新词从 %d 开始：%s=%d，%s=%d"
          % (words[0], idx[words[0]], words[133], idx[words[133]],
             len(words) - len(NEW_TOKENS), words[134], idx[words[134]],
             words[-1], idx[words[-1]]))
    print("  新词清单：%s" % " ".join(NEW_TOKENS))
    print()
    missing = []
    for s in sessions:
        for t in s["turns"]:
            for w in turn_tokens(t):
                if w not in idx:
                    missing.append(w)
    print("词表覆盖检查：缺失 %d 个词 %s" % (len(missing), sorted(set(missing)) if missing else ""))
    print()
    j = json_text("查价格", "商品", "土豆")
    print("一张办事单：%s" % j)
    print("  token 数：%d 个（其中 %d 个是固定骨架，只有工具名和参数值 2 个位置在变）"
          % (len(json_tokens("查价格", "商品", "土豆")),
             len(json_tokens("查价格", "商品", "土豆")) - 2))
    print("  json.loads 解析回来：%s" % parse_call(j))
    print("  JSON 字符数：%d（UTF-8 字节数 %d）" % (len(j), len(j.encode("utf-8"))))
    print()
    s = split_sessions("train")[0]
    print("模板示例（T01 第 1 轮，用了工具）：")
    print("  %s" % " ".join(turn_tokens(s["turns"][0])))
    print("T01 第 2 轮前缀（带着第 1 轮的完整记录）：")
    print("  %s" % " ".join(encode_turn(s["turns"][:1], s["turns"][1]["q"])))
    print()
    rows = samples()
    print("训练填空题：%d 道" % len(rows))
    print("  最后一道：前缀末 8 词「%s」→ 猜「%s」"
          % (" ".join(rows[-1][0][-8:]), inv[rows[-1][1]]))
    print()
    space = build_space()
    print("词向量：%d 个词 × %d 维" % (len(space), DIM))
    for w in ["查价格", "查库存", "{", "tool"]:
        print("  %-6s 前 4 个数：%s" % (w, ["%+.4f" % x for x in space[w][:4]]))
