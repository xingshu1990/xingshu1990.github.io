# -*- coding: utf-8 -*-
"""
day29_lm.py —— 第 29 课的正题：把「一问一答」升级成「多轮对话」

第 28 课的问答模型：
    <Q> 问题 <A> 答案 <EOS>     → 答完就忘，第 2 轮再问「那土豆呢」它一脸茫然

本课的多轮模型：
    <Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS> ...
    ① 模型结构一行没改：还是 block 3152 + 词表头
    ② 词表 132 → 134：多了追问必备的「那」「呢」
    ③ 训练语料：第 28 课 44 条单轮（237 题）+ 第 29 课 12 段多轮（170 题）= 407 题
    ④ 热启动：从第 28 课存档出发，只给词表头加 2 行新词，接着训 30 轮
    ⑤ 推理：每轮把 history 按模板拼成前缀 → 贪心吐答案 → 把这一轮存回 history

复用：
  L27.pick_next / save_params / load_params   （第 27 课）
  M._block_forward / _block_backward / clip_by_norm / sgd_step  （第 26 课）
  D / C                                       （第 29 课：语料 + 上下文策略）

运行：python day29_lm.py   （体检：参数量 + 随机权重下答一句 + 梯度长度）
"""
import copy
import math
import os
import random

import day26_data as M            # 第 26 课：block 前向 / 反向 / 优化器
import day27_lm as L27           # 第 27 课：采样策略、存档
import day28_qa as Q28           # 第 28 课：单轮问答
import day28_lm as L28           # 第 28 课：单轮模型（存档格式 / 词表头）
import day29_dialog as D         # 第 29 课：多轮语料 / 模板 / 词表
import day29_context as C        # 第 29 课：上下文管理策略

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")
CKPT29 = os.path.join(HERE, "多轮模型29.json")

DIM = D.DIM                      # 16
SEED = D.SEED                    # 20261217

_sessions, _words, _idx, _inv = D.load_dialog()
V = len(_words)                  # 出口数 = 134（3 特殊 + 131 真词）
N_OLD = 132                      # 第 28 课的出口数


# ============================================================
# ① 参数：block 3152 + 词表头（134×16 + 134 = 2278）= 5430 个
# ============================================================
def make_params(seed=SEED, warm=True):
    """
    warm=True（默认）：热启动 —— 读第 28 课存档，原样搬来 block 和 132 行词表头，
                        再给新词「呢」「那」各加一行随机初始化的 Wg 和 bg=0。
    warm=False：随机初始化（从头训，对照实验用）。
    """
    if not warm:
        P = M.make_params(seed)
        del P["Wc"], P["bc"]
        rng = random.Random(seed + 1)
        P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
        P["bg"] = [0.0] * V
        return P

    P28 = L27.load_params(CKPT28)
    rng = random.Random(seed + 1)
    P = {}
    for k in ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2"):
        P[k] = [list(row) if isinstance(row[0], list) else list(row) for row in P28[k]] \
            if k.startswith("W") else list(P28[k])
    P["Wg"] = [list(row) for row in P28["Wg"]]          # 前 132 行：原样搬来
    P["bg"] = list(P28["bg"])
    for _ in range(V - N_OLD):                           # 新词：加行
        P["Wg"].append([rng.gauss(0.0, 0.3) for _ in range(DIM)])
        P["bg"].append(0.0)
    return P


def count_params(P):
    """block 参数 + 词表头参数"""
    n = sum(len(P[k]) * len(P[k][0]) for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2"))
    n += len(P["b1"]) + len(P["b2"])
    n += len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])
    return n


def zero_grads(P):
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["Wg"] = [[0.0] * len(P["Wg"][0]) for _ in range(len(P["Wg"]))]
    G["bg"] = [0.0] * len(P["bg"])
    return G


save_params = L27.save_params
load_params = L27.load_params


# ============================================================
# ② 前向：前缀 → 134 个概率（与第 28 课逐行相同，只把出口数从 132 换成 134）
# ============================================================
def forward(prefix, space, P, target=None, pool="last"):
    """
    prefix 可以是任意长的模板串（单轮 5 词，多轮可能 30+ 词）：
        词向量 → 位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
        → 末位收口（最后一个位置的 16 维输出，也就是 <A> 后面那个位置）
        → 词表头 logits = Wg · sent + bg（134 个分数）→ softmax
    注意：`if w in space` 会把词表外的词静默丢掉（第 28 课坑 4，本课还会再踩）。
    """
    X = [space[w] for w in prefix if w in space]
    if not X:
        X = [[0.0] * DIM]
    Z, bc = M._block_forward(X, P, use_pe=True, alpha=1.0, temp=1.0,
                             use_res=True, use_ln=True)
    n = len(Z)
    if pool == "last":
        sent = list(Z[-1])
    else:
        sent = [sum(z[k] for z in Z) / n for k in range(DIM)]

    logits = [sum(P["Wg"][c][k] * sent[k] for k in range(DIM)) + P["bg"][c]
              for c in range(V)]
    mx = max(logits)
    ex = [math.exp(x - mx) for x in logits]
    s = sum(ex)
    probs = [x / s for x in ex]

    loss = None
    if target is not None:
        loss = -math.log(max(probs[target], 1e-12))
    return probs, loss, dict(n=n, X=X, bc=bc, Z=Z, sent=sent,
                             logits=logits, probs=probs, target=target, pool=pool)


# ============================================================
# ③ 反向：与第 28 课逐行相同（dlogits = p − y → 词表头 → 末位收口 → block）
# ============================================================
def backward(cache, P):
    G = zero_grads(P)
    p, target, sent, n = cache["probs"], cache["target"], cache["sent"], cache["n"]
    dlogits = [p[c] - (1.0 if c == target else 0.0) for c in range(V)]

    for c in range(V):
        G["bg"][c] += dlogits[c]
        row = G["Wg"][c]
        for k in range(DIM):
            row[k] += dlogits[c] * sent[k]
    dsent = [sum(P["Wg"][c][k] * dlogits[c] for c in range(V)) for k in range(DIM)]

    if cache["pool"] == "last":
        dZ = [[0.0] * DIM for _ in range(n)]
        dZ[-1] = dsent
    else:
        dZ = [[dsent[k] / n for k in range(DIM)] for _ in range(n)]

    M._block_backward(cache["bc"], P, dZ, G)
    return G


# ============================================================
# ④ 推理：带着历史答一轮
# ============================================================
def generate_answer(history, q, space, P, max_new=12, strategy="greedy",
                    temp=1.0, k=None, top_p=None, seed=42, trace=None):
    """
    输入：history（前面几轮，每轮有 q/a）+ 当前问题 q
    流程：
        ① 拼前缀：history 按 <Q> 问 <A> 答 <EOS> 铺开，再接 <Q> 当前问 <A>
        ② 前缀喂模型 → 134 个概率 → 按策略挑一个词
        ③ 挑到 <EOS> 就停笔；否则接到前缀末尾，回到 ②
    返回当前这一轮的答案词列表（不含 <EOS>）。
    """
    rng = random.Random(seed)
    seq = D.encode_turn(history, q)
    out = []
    for _ in range(max_new):
        probs, _, _ = forward(seq, space, P)
        cand = list(probs)
        if trace is not None:
            top5 = sorted(range(V), key=lambda c: -cand[c])[:5]
            trace.append([(_inv[c], cand[c]) for c in top5])
        chosen, _ = L27.pick_next(cand, strategy, temp, k, top_p, rng)
        w = _inv[chosen]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
# ⑤ 训练：每道填空题「前向 → 反向 → 挪一步」
# ============================================================
def train_rows(rows, space, P0=None, epochs=30, lr=0.05, seed=SEED,
               max_norm=5.0, verbose=False, shuffle=True):
    """
    P0 传了就从 P0 接着训（热启动 / 微调）；不传就随机初始化从头训。
    返回 (P, 每轮平均损失列表)。
    """
    P = copy.deepcopy(P0) if P0 is not None else make_params(seed, warm=False)
    rng = random.Random(seed + 7)
    order = list(range(len(rows)))
    hist = []
    for ep in range(epochs):
        if shuffle:
            rng.shuffle(order)
        tot = 0.0
        for i in order:
            prefix, target = rows[i]
            _, loss, cache = forward(prefix, space, P, target)
            G = backward(cache, P)
            M.clip_by_norm(G, max_norm)
            M.sgd_step(P, G, lr, None)
            tot += loss
        hist.append(tot / len(rows))
        if verbose and (ep % 5 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f  困惑度 %.2f"
                  % (ep + 1, hist[-1], math.exp(hist[-1])))
    return P, hist


def eval_rows(rows, space, P):
    """在一批填空题上算平均损失和困惑度（不训练）"""
    tot = 0.0
    for prefix, target in rows:
        _, loss, _ = forward(prefix, space, P, target)
        tot += loss
    avg = tot / len(rows)
    return avg, math.exp(avg)


# ============================================================
# ⑥ 评估：一整段对话，一轮一轮答
# ============================================================
def run_session(session, space, P, policy="full", budget=None, n=None,
                use_gold_history=True, strategy="greedy"):
    """
    跑完一段对话，返回每一轮的明细：
      {"sid", "turn", "q", "gold", "pred", "exact", "hit", "n_pred", "n_gold",
       "first_ok", "hist_turns", "hist_tokens", "prefix_tokens"}

    use_gold_history=True  ：历史里放「标准答案」（隔离变量，只看上下文管理的影响）
    use_gold_history=False ：历史里放「模型自己刚吐的答案」（真实上线；错会滚雪球）
    """
    turns = session["turns"]
    gold_hist = []          # 标准历史
    pred_hist = []          # 模型自己答出来的历史
    res = []
    for t, turn in enumerate(turns):
        source = gold_hist if use_gold_history else pred_hist
        kept = C.manage_history(source, policy=policy, n=n, budget=budget)
        pred = generate_answer(kept, turn["q"], space, P, strategy=strategy)
        exact = D.exact_match(pred, turn["a"])
        hit, npred, ngold = D.token_prf(pred, turn["a"])
        res.append(dict(sid=session["id"], turn=t + 1, q=turn["q"], gold=turn["a"],
                        pred=pred, exact=exact, hit=hit, n_pred=npred, n_gold=ngold,
                        first_ok=bool(pred and pred[0] == turn["a"][0]),
                        hist_turns=len(kept),
                        hist_tokens=C.count_history_tokens(kept),
                        prefix_tokens=C.count_context_tokens(kept, turn["q"])))
        gold_hist.append(C.Turn(turn["q"], turn["a"]))
        pred_hist.append(C.Turn(turn["q"], list(pred)))
    return res


def eval_sessions(sessions, space, P, policy="full", budget=None, n=None,
                  use_gold_history=True, strategy="greedy"):
    """
    对一批对话做总评：
      turn_ok / turn_total       一轮一轮算的命中率（每一轮都算一次）
      session_ok / session_total 整段全对才算命中（一段里错一轮就整段 0 分）
      first_ok                   每段第 1 轮（单轮问题，不靠历史）命中
      follow_ok / follow_total   每段第 2 轮起（追问，必须靠历史）命中
    """
    records = []
    session_ok = 0
    for s in sessions:
        rs = run_session(s, space, P, policy=policy, budget=budget, n=n,
                         use_gold_history=use_gold_history, strategy=strategy)
        records += rs
        if all(r["exact"] for r in rs):
            session_ok += 1
    turn_ok = sum(r["exact"] for r in records)
    first = [r for r in records if r["turn"] == 1]
    follow = [r for r in records if r["turn"] >= 2]
    by_turn = {}
    for r in records:
        by_turn.setdefault(r["turn"], []).append(r["exact"])
    return dict(records=records, turn_ok=turn_ok, turn_total=len(records),
                turn_acc=100.0 * turn_ok / len(records),
                session_ok=session_ok, session_total=len(sessions),
                session_acc=100.0 * session_ok / len(sessions),
                first_ok=sum(r["exact"] for r in first), first_total=len(first),
                follow_ok=sum(r["exact"] for r in follow), follow_total=len(follow),
                follow_acc=100.0 * sum(r["exact"] for r in follow) / len(follow),
                by_turn={k: (sum(v), len(v)) for k, v in sorted(by_turn.items())},
                records_by_session=records)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space = D.build_space()
    P = make_params(warm=True)
    rows = D.samples()
    print("参数：block 3152 + 词表头 %d×%d + %d = 共 %d 个"
          % (V, DIM, V, count_params(P)))
    print("出口：%d 个（%d 个真词 + <Q> <A> <EOS>）；比第 28 课多 %d 个出口（呢、那）"
          % (V, V - 3, V - N_OLD))
    print("训练填空题：%d 道（第 28 课单轮 237 + 第 29 课多轮 %d）"
          % (len(rows) + len(Q28.samples()), len(rows)))
    print()
    h = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
    q = D.toks("那/土豆/呢")
    pref = D.encode_turn(h, q)
    p, loss, cache = forward(pref, space, P, _idx["土豆"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("带着第 1 轮历史问「%s」，答案第一个词前 5 名（热启动后未再训）：" % " ".join(q))
    for c in top5:
        print("    %-6s %.4f" % (_inv[c], p[c]))
    print()
    G = backward(cache, P)
    print("一次反向：梯度总长度 %.6f" % M.grad_norm(G))
    print("新词「那」的 Wg 行（编号 %d）前 4 个数：%s"
          % (_idx["那"], ["%+.4f" % x for x in P["Wg"][_idx["那"]][:4]]))
    print("前缀长度：%d token（历史 %d + 当前问题 %d + 2 个分隔符）"
          % (len(pref), C.count_history_tokens(h), len(q)))
    print()
    print("热启动未再训时答「%s」：%s"
          % (" ".join(q), " ".join(generate_answer(h, q, space, P, max_new=8))))
