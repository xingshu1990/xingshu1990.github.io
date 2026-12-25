# -*- coding: utf-8 -*-
"""
day27_lm.py —— 第 27 课的正题：把第 26 课的 Transformer 改造成「语言模型」

第 26 课的模型结构：
    [Transformer block 3152 个参数] → 平均收口(16 维) → 分类头(2 个出口) → 好评/差评

本课只改最后一步，把「分类头」换成「词表头」：
    [Transformer block 3152 个参数] → 末位收口(16 维) → 词表头(105 个出口) → 下一个词

    末位收口：取前缀最后一个词的输出当「当前状态」
              （第 25 课讲过：平均会把位置信息抵消掉，生成任务里位置很要紧）
    词表头  ：Wg 是 105×16 的矩阵，第 c 行就是「第 c 个词的得分模板」
              logits = Wg · sent + bg     → 105 个得分
              probs  = softmax(logits)    → 105 个概率，加起来等于 1

参数：block 3152 + 词表头 (105×16 + 105 = 1785) = 4937 个。

本文件六件事：
  ① make_params / count_params    造参数、数参数
  ② forward_lm                     前缀 → 105 个概率（可选算损失）
  ③ backward_lm                    反向传播（和分类头几乎一样，只是出口多了）
  ④ sample_next                    从概率里挑一个词：贪心 / 温度 / top-k / top-p
  ⑤ generate                       自回归：挑一个词 → 接回前缀 → 再挑下一个
  ⑥ train_lm / ppl_lm              训练、算困惑度

复用第 26 课的零件：
  M._block_forward / M._block_backward / M.zero_grads / M.clip_by_norm / M.grad_norm

运行：python day27_lm.py   （体检：参数量 + 一次前向反向的梯度长度）
"""
import json
import math
import random

import day24_data as A            # 词向量、softmax、分词
import day25_data as T            # 第 25 课：数参数
import day26_data as M            # 第 26 课的 block 前向/反向
import day27_data as D            # 第 27 课的语料、词表、填空题、困惑度

DIM = M.DIM                       # 16
V = 105                           # 出口数：103 个真词 + <BOS> + <EOS>
SEED = 20261215                   # 第 27 课的新种子（和第 26 课错开）
BLOCK_KEYS = ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2")
LM_KEYS = ("Wg", "bg")


# ============================================================
# ① 参数
# ============================================================
def make_params(seed=SEED):
    """
    block 的 3152 个参数直接复用第 25/26 课的 T.make_params，
    再补一个「词表头」：
        Wg  105×16   每个出口一行「得分模板」
        bg  105      每个出口一个底分（先验）
    105×16 + 105 = 1785 → 总共 3152 + 1785 = 4937 个。
    """
    P = M.make_params(seed)
    del P["Wc"], P["bc"]            # 第 26 课的分类头用不上了，拆掉
    rng = random.Random(seed + 1)
    P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
    P["bg"] = [0.0] * V
    return P


def count_params(P):
    """数一数总共多少个可训练参数"""
    return T.count_params(P) + len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])


def zero_grads(P):
    """第 26 课的梯度包 + 词表头的梯度格（全 0，等着累加）"""
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["Wg"] = [[0.0] * len(P["Wg"][0]) for _ in range(len(P["Wg"]))]
    G["bg"] = [0.0] * len(P["bg"])
    return G


# ============================================================
# 存档 / 读档：训练一次 33 秒，没必要每个脚本都重训
# ============================================================
def save_params(P, path):
    """把 4937 个参数原样存成 JSON（就是大模型说的 checkpoint 存档）"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(P, f)
    return path


def load_params(path):
    """读回存档，直接拿去生成 / 算困惑度"""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ============================================================
# ② 前向：前缀 → 105 个概率
# ============================================================
def forward_lm(prefix, space, P, target=None, pool="last"):
    """
    输入：prefix 是一串词（比如 ["退款", "团长"]）
    流程：
        前缀词向量 → 加位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
        → 收口：取最后一个位置（pool="last"）或全部平均（pool="mean"）→ 16 维 sent
        → 词表头：logits = Wg · sent + bg → softmax → 105 个概率

    target 传了目标词编号（0..104）就顺带算交叉熵损失 −ln p[target]。
    返回 (probs, loss, cache)。
    """
    X = D.prefix_vecs(prefix, space, DIM)
    Z, bc = M._block_forward(X, P, use_pe=True, alpha=1.0, temp=1.0,
                             use_res=True, use_ln=True)
    n = len(Z)
    if pool == "last":
        sent = list(Z[-1])                      # 末位收口：只取最后一个词
    else:
        sent = [sum(z[k] for z in Z) / n for k in range(DIM)]   # 平均收口

    logits = [A.dot(P["Wg"][c], sent) + P["bg"][c] for c in range(V)]
    probs = A.softmax(logits, 1.0)

    loss = None
    if target is not None:
        loss = -math.log(max(probs[target], 1e-12))

    return probs, loss, dict(n=n, X=X, bc=bc, Z=Z, sent=sent,
                             logits=logits, probs=probs, target=target, pool=pool)


# ============================================================
# ③ 反向：词表头的求导（和分类头一个套路，只是 105 个出口）
# ============================================================
def backward_lm(cache, P):
    """
    给「105 个概率该怎么变」，倒推每个参数该怎么改。

    第 1 步：softmax + 交叉熵 → dlogits = p − y（第 26 课推导过，出口变多也一样）
              p 是 105 个预测概率，y 是目标词的 one-hot（正确那个位置为 1）
    第 2 步：词表头（线性层三件套）
              dWg[c][k] += dlogits[c] × sent[k]
              dbg[c]    += dlogits[c]
              dsent[k]   = Σ_c Wg[c][k] × dlogits[c]
    第 3 步：收口的反向
              末位收口：只有最后一个位置拿到 dsent，其余位置是 0
              平均收口：每个位置各拿 dsent / n
    第 4 步：穿过 block（直接调用第 26 课的 M._block_backward）
    """
    G = zero_grads(P)
    p, target, sent, n = cache["probs"], cache["target"], cache["sent"], cache["n"]

    # ---- 第 1 步：dlogits = p − y ----
    dlogits = [p[c] - (1.0 if c == target else 0.0) for c in range(V)]

    # ---- 第 2 步：词表头 ----
    for c in range(V):
        G["bg"][c] += dlogits[c]
        for k in range(DIM):
            G["Wg"][c][k] += dlogits[c] * sent[k]
    dsent = [sum(P["Wg"][c][k] * dlogits[c] for c in range(V)) for k in range(DIM)]

    # ---- 第 3 步：收口的反向 ----
    if cache["pool"] == "last":
        dZ = [[0.0] * DIM for _ in range(n)]
        dZ[-1] = dsent
    else:
        dZ = [[dsent[k] / n for k in range(DIM)] for _ in range(n)]

    # ---- 第 4 步：穿过 Transformer block ----
    M._block_backward(cache["bc"], P, dZ, G)
    return G


# ============================================================
# ④ 采样：从 105 个概率里挑一个词
# ============================================================
def pick_next(probs, strategy="greedy", temp=1.0, k=None, top_p=None, rng=None):
    """
    返回 (挑中的编号, 实际用的概率列表)。

    四种策略（从「最保守」到「最放开」）：
      greedy   贪心：直接拿概率最大的那个。永远选同一个 → 最稳，但容易原地打转
      temp     温度：把 logits 除以 T 再 softmax（注意：这里传进来的是 probs，
               所以用 p^(1/T) 再归一化，和 logits/T 数学上完全等价）
                 T<1 → 更尖（更保守）；T>1 → 更平（更敢冒险）
      top_k    只留概率最高的 k 个，其余清零，再归一化
      top_p    从高到低累加，累加到 ≥ p 就停，只留这几个（核采样 nucleus）
                好处：候选个数随模型把握自动伸缩 —— 有把握时只留 1 个，没把握时留 10 个

    如果同时给了 k 和 top_p，先做 top_k 再做 top_p（可以叠加）。
    """
    if strategy == "greedy":
        best = max(range(len(probs)), key=lambda c: probs[c])
        used = [1.0 if c == best else 0.0 for c in range(len(probs))]
        return best, used

    q = list(probs)

    # ---- 温度：p^(1/T) 再归一化 ----
    if temp != 1.0:
        q = [max(v, 1e-300) ** (1.0 / temp) for v in q]
        s = sum(q)
        q = [v / s for v in q]

    # ---- top-k：只留前 k 名 ----
    if k is not None and k < len(q):
        order = sorted(range(len(q)), key=lambda c: -q[c])
        keep = set(order[:max(1, k)])
        q = [v if c in keep else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]

    # ---- top-p：累加到 p 就停（至少留 1 个）----
    if top_p is not None and top_p < 1.0:
        order = sorted(range(len(q)), key=lambda c: -q[c])
        keep, acc = [], 0.0
        for c in order:
            keep.append(c)
            acc += q[c]
            if acc >= top_p:
                break
        ks = set(keep)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]

    # ---- 按概率抽签 ----
    rng = rng or random
    x = rng.random() * sum(q)
    acc = 0.0
    chosen = len(q) - 1
    for c, v in enumerate(q):
        acc += v
        if x <= acc and v > 0:
            chosen = c
            break
    return chosen, q


# ============================================================
# ⑤ 自回归生成：一个词一个词往外接
# ============================================================
def generate(prefix, space, P, max_new=12, strategy="greedy", temp=1.0,
             k=None, top_p=None, seed=42, pool="last", trace=None,
             forbid_repeat=False, stop_eos=True):
    """
    输入开头几个词（可以是空列表），循环：
        ① 把当前前缀喂给模型 → 105 个概率
        ② 按策略挑一个词
        ③ 如果是 <EOS> 就停；否则接到前缀末尾，回到 ①

    trace 传一个列表进去，会把每一步的「前 5 名候选 + 概率」记下来，方便讲课。
    forbid_repeat=True 时，已经写过的词不再选（最简单的「防复读」土办法）。
    返回写出来的词列表（不含开头给的前缀，也不含 <EOS>）。
    """
    _, words, idx, inv = D.load_lm()
    rng = random.Random(seed)
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, cache = forward_lm(seq, space, P, None, pool=pool)
        cand = list(probs)
        if not stop_eos:
            cand[idx[D.EOS]] = 0.0          # 「不许停」模式：把 EOS 的概率清零
        if forbid_repeat:
            for w in out:
                cand[idx[w]] = 0.0
        if sum(cand) == 0.0:                # 全被禁了，只能停下
            break
        if not stop_eos or forbid_repeat:
            s = sum(cand)
            cand = [v / s for v in cand]
        if trace is not None:
            top5 = sorted(range(V), key=lambda c: -cand[c])[:5]
            trace.append([(inv[c], cand[c]) for c in top5])
        chosen, _ = pick_next(cand, strategy, temp, k, top_p, rng)
        w = inv[chosen]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
# ⑥ 困惑度 + 训练
# ============================================================
def ppl_lm(sents, space, P, pool="last"):
    """在给定语料上算语言模型的困惑度（每道填空题的平均交叉熵再取 exp）"""
    logps = []
    for _, toks in sents:
        for t in range(len(toks)):
            p, _, _ = forward_lm(toks[:t], space, P, None, pool=pool)
            logps.append(math.log(max(p[D.load_lm()[2][toks[t]]], 1e-12)))
        p, _, _ = forward_lm(toks, space, P, None, pool=pool)
        logps.append(math.log(max(p[D.load_lm()[2][D.EOS]], 1e-12)))
    return D.ppl_from_logprobs(logps)


def train_lm(rows, space, epochs=25, lr=0.05, seed=SEED, pool="last",
             trainable="all", max_norm=5.0, verbose=False, shuffle=True):
    """
    训练语言模型：一道填空题 → 前向 → 反向 → 挪一步（SGD）。
      trainable="all"   4937 个参数全训
      trainable="block" 冻结 block，只训词表头 1785 个（对照用）
      trainable="head"  同 "block"（名字沿用第 26 课的习惯）
    返回 (P, 每轮平均损失列表)。
    """
    P = make_params(seed)
    keys = None if trainable == "all" else LM_KEYS
    rng = random.Random(seed + 7)
    order = list(range(len(rows)))
    hist = []
    for ep in range(epochs):
        if shuffle:
            rng.shuffle(order)
        tot = 0.0
        for i in order:
            prefix, target = rows[i]
            _, loss, cache = forward_lm(prefix, space, P, target, pool=pool)
            G = backward_lm(cache, P)
            M.clip_by_norm(G, max_norm)
            M.sgd_step(P, G, lr, keys)
            tot += loss
        hist.append(tot / len(rows))
        if verbose and (ep % 5 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f  困惑度 %.2f"
                  % (ep + 1, hist[-1], math.exp(hist[-1])))
    return P, hist


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    sents, words, idx, inv = D.load_lm()
    space, vocab, cnt = A.load_space()
    P = make_params()
    print("参数：block %d + 词表头 %d（105×16 + 105）= %d 个"
          % (T.count_params(P), V * DIM + V, count_params(P)))
    print("出口：%d 个（103 词 + <BOS> + <EOS>）" % V)
    print()
    pref = ["退款"]
    p, loss, cache = forward_lm(pref, space, P, idx["团长"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("随机权重下，前缀「%s」的下一个词前 5 名：" % " ".join(pref))
    for c in top5:
        print("    %-6s %.4f" % (inv[c], p[c]))
    print("    （随机权重就是瞎猜，105 个词概率都在 0.01 附近）")
    print()
    G = backward_lm(cache, P)
    print("一次反向：梯度总长度 %.6f" % M.grad_norm(G))
    print("词表头 bg 的梯度（前 3 个）：%s" % ["%+.6f" % x for x in G["bg"][:3]])
