# -*- coding: utf-8 -*-
"""
day28_lm.py —— 第 28 课的正题：把「接话模型」改成「答题模型」

第 27 课的语言模型：
    [block 3152] → 末位收口(16 维) → 词表头(105 个出口) → 下一个词
    训练时：给任意前缀，猜下一个词（连问题、连正文都一起猜）

本课的问答模型：
    [同一个 block 3152] → 同一个末位收口 → 换一张词表头(132 个出口) → 下一个词
    训练时：**只给答案那一段出题**（问题只当已知前缀，不要求模型去背问题）
    推理时：按同一个模板喂「<Q> 问题 <A>」，让模型一个词一个词吐答案，直到 <EOS>

所以结构一行都没改，改的是三件事：
  ① 词表：105 → 132（多了问题里的新词 + <Q>/<A>）
  ② 题目：整句续写 → 只猜答案（模板 <Q> 问题 <A> 答案 <EOS>）
  ③ 用法：给开头续写 → 给问题答题

复用第 27 课的零件：
  L27.pick_next   四种采样策略（贪心 / 温度 / top-k / top-p）原样拿来
  L27.save_params / load_params  存档读档
复用第 26 课的零件：
  M._block_forward / M._block_backward / M.clip_by_norm / M.sgd_step

运行：python day28_lm.py   （体检：参数量 + 随机权重下答一句 + 梯度长度）
"""
import math
import os
import random

import day26_data as M            # 第 26 课：block 前向 / 反向 / 优化器
import day27_lm as L27           # 第 27 课：采样策略、存档
import day28_qa as Q             # 第 28 课：问答语料、模板、词表、词向量

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")

DIM = Q.DIM                      # 16
SEED = Q.SEED                    # 20261216

_pairs, _words, _idx, _inv = Q.load_qa()
V = len(_words)                  # 出口数 = 132（3 个特殊符号 + 129 个真词）
LM_KEYS = ("Wg", "bg")


# ============================================================
# 模板：训练和推理必须用同一个
# ============================================================
# 本课模型是用 "qa" 这个模板训出来的：
#     <Q> 问题词... <A>   →  答案词... <EOS>
# 后面做「模板不一致会怎样」的实验时，会故意换成别的模板喂同一句话。
TEMPLATES = {
    "qa":     lambda q: [Q.Q_TOK] + list(q) + [Q.A_TOK],            # 训练用的标准模板
    "no_Q":   lambda q: list(q) + [Q.A_TOK],                        # 忘了 <Q>
    "no_A":   lambda q: [Q.Q_TOK] + list(q),                        # 忘了 <A>
    "swap":   lambda q: [Q.A_TOK] + list(q) + [Q.Q_TOK],            # <Q> <A> 写反
    "rev":    lambda q: [Q.Q_TOK] + list(reversed(q)) + [Q.A_TOK],  # 问题词倒序
}


# ============================================================
# ① 参数：block 3152 + 词表头（132×16 + 132 = 2244）= 5396 个
# ============================================================
def make_params(seed=SEED):
    """
    复用第 26 课的 block 参数（Wq/Wk/Wv/Wo/W1/b1/W2/b2），拆掉分类头，
    再按本课词表大小 V=132 造一个词表头：
        Wg  132×16   每个出口一行「得分模板」
        bg  132      每个出口一个底分
    """
    P = M.make_params(seed)
    del P["Wc"], P["bc"]
    rng = random.Random(seed + 1)
    P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
    P["bg"] = [0.0] * V
    return P


def count_params(P):
    """block 参数 + 词表头参数"""
    n = sum(len(P[k]) * len(P[k][0]) for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2"))
    n += len(P["b1"]) + len(P["b2"])
    n += len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])
    return n


def zero_grads(P):
    """和参数同形状、全 0 的梯度包"""
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["Wg"] = [[0.0] * len(P["Wg"][0]) for _ in range(len(P["Wg"]))]
    G["bg"] = [0.0] * len(P["bg"])
    return G


# 存档 / 读档：直接借第 27 课的两个函数（就是 json.dump / json.load）
save_params = L27.save_params
load_params = L27.load_params


# ============================================================
# ② 前向：前缀 → V 个概率（和 day27_lm.forward_lm 几乎一样，只换词表大小）
# ============================================================
def forward(prefix, space, P, target=None, pool="last"):
    """
    输入：prefix 是一串词（比如 ["<Q>", "退款", "多久", "到账", "<A>"]）
    流程：
        词向量 → 位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
        → 末位收口（取最后一个词的 16 维输出）
        → 词表头 logits = Wg · sent + bg（132 个分数）
        → softmax（132 个概率，加起来 = 1）

    target 传了目标词编号，就顺带算交叉熵损失 −ln p[target]。
    返回 (probs, loss, cache)。
    """
    X = [space[w] for w in prefix if w in space]
    if not X:                                  # 空输入（本课不会发生，防御一下）
        X = [[0.0] * DIM]
    Z, bc = M._block_forward(X, P, use_pe=True, alpha=1.0, temp=1.0,
                             use_res=True, use_ln=True)
    n = len(Z)
    if pool == "last":
        sent = list(Z[-1])                     # 末位收口：只取最后一个词
    else:
        sent = [sum(z[k] for z in Z) / n for k in range(DIM)]

    logits = [sum(P["Wg"][c][k] * sent[k] for k in range(DIM)) + P["bg"][c]
              for c in range(V)]
    # softmax（减最大值防溢出，和第 24 课同一个写法）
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
# ③ 反向：词表头 + 收口 + block（公式与第 27 课逐字相同）
# ============================================================
def backward(cache, P):
    """
    第 1 步：softmax + 交叉熵 → dlogits = p − y（132 个分量）
    第 2 步：词表头三件套
             dWg[c][k] += dlogits[c] × sent[k]
             dbg[c]    += dlogits[c]
             dsent[k]   = Σ_c Wg[c][k] × dlogits[c]
    第 3 步：末位收口反向 —— 只有最后一个位置拿 dsent，其余位置是 0
    第 4 步：穿过 block（直接调第 26 课的 M._block_backward）
    """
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
# ④ 推理：给问题，让模型一个词一个词吐答案
# ============================================================
def generate_answer(q, space, P, template="qa", max_new=12, strategy="greedy",
                    temp=1.0, k=None, top_p=None, seed=42, trace=None):
    """
    输入问题词列表（如 ["退款", "多久", "到账"]）
    流程：
        ① 套模板得到前缀（默认 <Q> 退款 多久 到账 <A>）
        ② 前缀喂模型 → 132 个概率 → 按策略挑一个词
        ③ 挑到 <EOS> 就停笔；否则接到前缀末尾，回到 ②
    返回吐出来的词列表（不含 <EOS>）。
    """
    rng = random.Random(seed)
    seq = list(TEMPLATES[template](q))
    out = []
    for _ in range(max_new):
        probs, _, _ = forward(seq, space, P)
        cand = list(probs)
        if trace is not None:
            top5 = sorted(range(V), key=lambda c: -cand[c])[:5]
            trace.append([(_inv[c], cand[c]) for c in top5])
        chosen, _ = L27.pick_next(cand, strategy, temp, k, top_p, rng)
        w = _inv[chosen]
        if w == Q.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
# ⑤ 训练：只对「答案部分」的填空题算损失
# ============================================================
def train_qa(rows, space, epochs=30, lr=0.05, seed=SEED, max_norm=5.0,
             verbose=False, shuffle=True):
    """
    一道填空题：前向 → 反向 → 挪一步（SGD）。
    rows 来自 Q.samples()，每条形如 (前缀, 目标词编号)。
    返回 (P, 每轮平均损失列表)。
    """
    P = make_params(seed)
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


def answer_all(pairs, space, P, template="qa", strategy="greedy", seed=42):
    """
    对一批问答逐条作答，返回明细列表：
      {"id", "q", "gold", "pred", "exact", "hit", "n_pred", "n_gold"}
    exact  = 整句完全一致（才算「答对」）
    hit/n_gold = 词级重合（看看答对了几成）
    """
    res = []
    for p in pairs:
        pred = generate_answer(p["q"], space, P, template=template,
                               strategy=strategy, seed=seed)
        exact = Q.exact_match(pred, p["a"])
        hit, npred, ngold = Q.token_prf(pred, p["a"])
        res.append(dict(id=p["id"], q=p["q"], gold=p["a"], pred=pred,
                        exact=exact, hit=hit, n_pred=npred, n_gold=ngold))
    return res


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space = Q.build_space()
    P = make_params()
    rows = Q.samples()
    print("参数：block 3152 + 词表头 %d×%d + %d = 共 %d 个"
          % (V, DIM, V, count_params(P)))
    print("出口：%d 个（%d 个真词 + <Q> <A> <EOS>）" % (V, V - 3))
    print("训练填空题：%d 道（只给答案部分出题）" % len(rows))
    print()
    q = ["退款", "多久", "到账"]
    p, loss, cache = forward(Q.encode_question(q), space, P, _idx["三个"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("随机权重下，问题「%s」的答案第一个词前 5 名：" % " ".join(q))
    for c in top5:
        print("    %-6s %.4f" % (_inv[c], p[c]))
    print("    （随机权重 = 瞎猜，132 个词概率都在 0.0076 附近）")
    print()
    G = backward(cache, P)
    print("一次反向：梯度总长度 %.6f" % M.grad_norm(G))
    print("词表头 bg 的梯度（前 3 个）：%s" % ["%+.6f" % x for x in G["bg"][:3]])
    print()
    print("随机权重下硬答一句「退款多久到账」：%s"
          % "".join(generate_answer(q, space, P, max_new=8)))
