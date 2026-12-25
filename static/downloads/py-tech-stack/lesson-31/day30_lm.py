# -*- coding: utf-8 -*-
"""
day30_lm.py —— 第 30 课的模型：还是那台「猜下一个词」的小机器，出口从 134 加到 163

模型结构一行没改（第 25/26 课的 block 3152 参数）：
    词向量 → 位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
    → 末位收口 → 词表头 logits = Wg · sent + bg（163 个分数）→ softmax

变了什么：
    ① 出口 134 → 163：多了 29 个新词（<TOOL> <RES> { } : , " tool args 4 个工具名 ...）
    ② 词表头从 134×16+134 变成 163×16+163
    ③ 热启动（warm=True）：读第 29 课存档「多轮模型29.json」，block 8 个键 + Wg 前 134 行原样搬来，
       只给 29 个新词各加一行随机初始化的 Wg 和 bg=0；warm=False 则全部随机初始化（最终训练用它）
    ④ 训练语料换成「工具调用」填空题（day30_data.samples()：基础 1063 道，
       训练时按 ans_repeat 把最终回答题重复 2 遍 / 4 遍，变成 1210 / 1504 道）
    ⑤ 推理多了「两阶段」：先写办事单（到 <EOS> 停），程序塞回 <RES> 结果，再写最终回答

关于速度（本课唯一的新工程零件）：
    第 26 课的纯 Python 版跑 1 轮（一千多道题）要 57 秒，训 20 轮就是 19 分钟。
    本机现在有 numpy（第 22 课那会儿还没有），它把矩阵乘法交给 C 一次算完。
    下面的 fast_* 函数就是第 26 课公式的 numpy 写法，数学一个符号都没改；
    `check_against_pure()` 用第 26 课的纯 Python 版逐项对答案，最大差 < 1e-10 才敢用。

复用：
  L27.pick_next / save_params / load_params    （第 27 课）
  M._block_forward / _block_backward / clip_by_norm / sgd_step   （第 26 课，对答案用）
  D29.load_dialog                              （第 29 课：词表 134、存档 5430 参数）

运行：python day30_lm.py   （体检：参数量 + 与纯 Python 版对答案 + 热启动后未训生成）
"""
import copy
import math
import os
import random

import numpy as np

import day26_data as M
import day27_lm as L27
import day29_dialog as D29
import day30_data as D

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT29 = os.path.join(HERE, "多轮模型29.json")
CKPT30 = os.path.join(HERE, "工具模型30.json")

DIM = D.DIM                 # 16
SEED = D.SEED               # 20261218
SQRT_DIM = math.sqrt(DIM)   # 4.0

_sessions, _words, _idx, _inv = D.load_tool30()
V = len(_words)             # 163
N_OLD = 134                 # 第 29 课的出口数

_KEYS_M = ("Wq", "Wk", "Wv", "Wo", "W1", "W2")
_KEYS_B = ("b1", "b2")
_KEYS_ALL = _KEYS_M + _KEYS_B + ("Wg", "bg")


# ============================================================
# ① 参数：block 3152 + 词表头（163×16 + 163 = 2771）= 5923 个
# ============================================================
def make_params(seed=SEED, warm=True):
    """
    warm=True ：热启动 —— 第 29 课存档原样搬来，只给 29 个新词加行。
    warm=False：随机初始化（从头训，对照实验用）。
    """
    if not warm:
        P = M.make_params(seed)
        del P["Wc"], P["bc"]
        rng = random.Random(seed + 1)
        P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
        P["bg"] = [0.0] * V
        return P

    P29 = L27.load_params(CKPT29)
    rng = random.Random(seed + 1)
    P = {}
    for k in ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2"):
        if k.startswith("W"):
            P[k] = [list(row) for row in P29[k]]
        else:
            P[k] = list(P29[k])
    P["Wg"] = [list(row) for row in P29["Wg"]]      # 前 134 行：原样搬来
    P["bg"] = list(P29["bg"])
    for _ in range(V - N_OLD):                       # 29 个新词：各加一行
        P["Wg"].append([rng.gauss(0.0, 0.3) for _ in range(DIM)])
        P["bg"].append(0.0)
    return P


def count_params(P):
    n = sum(len(P[k]) * len(P[k][0]) for k in _KEYS_M)
    n += len(P["b1"]) + len(P["b2"])
    n += len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])
    return n


save_params = L27.save_params
load_params = L27.load_params


# ============================================================
# ② numpy 版：把 list 参数换成矩阵，公式与第 26 课逐位相同
# ============================================================
def to_np(P):
    return {k: np.array(P[k], dtype=np.float64) for k in _KEYS_ALL}


def to_list(Pn):
    return {k: Pn[k].tolist() for k in _KEYS_ALL}


def _pe_np(n, dim=DIM, base=10000.0):
    """与第 25 课 pe_table 一模一样的正弦位置编码，只是用 numpy 写"""
    pos = np.arange(n, dtype=np.float64)[:, None]
    k = np.arange(dim // 2, dtype=np.float64)[None, :]
    w = 1.0 / (base ** (2.0 * k / dim))
    ang = pos * w
    out = np.empty((n, dim), dtype=np.float64)
    out[:, 0::2] = np.sin(ang)
    out[:, 1::2] = np.cos(ang)
    return out


def _ln_fwd(X, eps=1e-5):
    m = X.mean(axis=1, keepdims=True)
    var = ((X - m) ** 2).mean(axis=1, keepdims=True)
    sd = np.sqrt(var + eps)
    Y = (X - m) / sd
    return Y, sd


def _ln_bwd(X, dY, sd, eps=1e-5):
    """与第 26 课 _ln_backward 同一个公式：dx = (dy − 平均(dy) − y·平均(dy·y)) / sd"""
    m = X.mean(axis=1, keepdims=True)
    y = (X - m) / sd
    mdy = dY.mean(axis=1, keepdims=True)
    mdyy = (dY * y).mean(axis=1, keepdims=True)
    return (dY - mdy - y * mdyy) / sd


def fast_forward(prefix, space, Pn, target=None):
    """
    前缀 → (163 个概率, 损失, 中间结果)。
    对应第 26 课 _block_forward（use_pe=True, use_res=True, use_ln=True, temp=1.0）
    + 第 29 课 forward 的「末位收口 + 词表头 + softmax」。
    """
    X = np.array([space[w] for w in prefix if w in space] or [[0.0] * DIM], dtype=np.float64)
    n = len(X)
    X0 = X + _pe_np(n)

    Q = X0 @ Pn["Wq"].T
    K = X0 @ Pn["Wk"].T
    Vv = X0 @ Pn["Wv"].T
    S = (Q @ K.T) / SQRT_DIM
    S = S - S.max(axis=1, keepdims=True)
    E = np.exp(S)
    Aw = E / E.sum(axis=1, keepdims=True)
    C = Aw @ Vv
    Y = C @ Pn["Wo"].T

    Z1 = X0 + Y
    Z1n, sd1 = _ln_fwd(Z1)
    Hp = Z1n @ Pn["W1"].T + Pn["b1"]
    H = np.maximum(Hp, 0.0)
    F = H @ Pn["W2"].T + Pn["b2"]
    Z2 = Z1n + F
    Z2n, sd2 = _ln_fwd(Z2)

    sent = Z2n[-1]
    logits = Pn["Wg"] @ sent + Pn["bg"]
    mx = logits.max()
    ex = np.exp(logits - mx)
    probs = ex / ex.sum()

    loss = None
    if target is not None:
        loss = float(-math.log(max(float(probs[target]), 1e-12)))
    cache = dict(n=n, X0=X0, Q=Q, K=K, V=Vv, Aw=Aw, C=C, Z1=Z1, sd1=sd1,
                 Z1n=Z1n, Hp=Hp, H=H, Z2=Z2, sd2=sd2, Z2n=Z2n,
                 sent=sent, probs=probs, target=target)
    return probs, loss, cache


def fast_backward(cache, Pn):
    """对应第 26 课 _block_backward + 第 29 课 backward 的词表头部分。返回 numpy 梯度包"""
    n = cache["n"]
    probs, target = cache["probs"], cache["target"]
    dlogits = probs.copy()
    dlogits[target] -= 1.0

    G = {}
    G["bg"] = dlogits.copy()
    G["Wg"] = np.outer(dlogits, cache["sent"])
    dsent = Pn["Wg"].T @ dlogits

    dZ = np.zeros((n, DIM), dtype=np.float64)
    dZ[-1] = dsent

    # 归一化②
    dZ2 = _ln_bwd(cache["Z2"], dZ, cache["sd2"])
    # 残差②：两条路各抄一份
    dZ1n = dZ2.copy()
    dF = dZ2.copy()
    # 前馈
    G["b2"] = dF.sum(axis=0)
    G["W2"] = dF.T @ cache["H"]
    dH = dF @ Pn["W2"]
    dHp = dH * (cache["Hp"] > 0.0)
    G["b1"] = dHp.sum(axis=0)
    G["W1"] = dHp.T @ cache["Z1n"]
    dZ1n = dZ1n + dHp @ Pn["W1"]
    # 归一化①
    dZ1 = _ln_bwd(cache["Z1"], dZ1n, cache["sd1"])
    # 残差①
    dX0 = dZ1.copy()
    dY = dZ1.copy()
    # 注意力
    G["Wo"] = dY.T @ cache["C"]
    dC = dY @ Pn["Wo"]
    G["Wv"] = cache["X0"].T @ (cache["Aw"].T @ dC)
    dV = cache["Aw"].T @ dC
    da = dC @ cache["V"].T
    avg = (cache["Aw"] * da).sum(axis=1, keepdims=True)
    ds = cache["Aw"] * (da - avg)
    dQ = ds @ cache["K"] / SQRT_DIM
    dK = ds.T @ cache["Q"] / SQRT_DIM
    G["Wq"] = dQ.T @ cache["X0"]
    G["Wk"] = dK.T @ cache["X0"]
    G["Wv"] = dV.T @ cache["X0"]
    dX0 = dX0 + dQ @ Pn["Wq"] + dK @ Pn["Wk"] + dV @ Pn["Wv"]
    return G


def grad_norm_np(G):
    return float(math.sqrt(sum(float((g ** 2).sum()) for g in G.values())))


def clip_np(G, max_norm):
    nrm = grad_norm_np(G)
    if nrm <= max_norm or nrm == 0.0:
        return 1.0
    sc = max_norm / nrm
    for k in G:
        G[k] = G[k] * sc
    return sc


def sgd_step_np(Pn, G, lr):
    for k in _KEYS_ALL:
        Pn[k] -= lr * G[k]


def probs_of(prefix, space, P, target=None):
    """对外小接口：传 list 参数，返回 (概率列表, 损失)"""
    Pn = P if isinstance(P, dict) and isinstance(P.get("Wq"), np.ndarray) else to_np(P)
    probs, loss, _ = fast_forward(prefix, space, Pn, target)
    return probs.tolist(), loss


# ============================================================
# ③ 对答案：numpy 版 vs 第 26 课纯 Python 版
# ============================================================
def check_against_pure():
    """返回 (前向概率最大差, 梯度最大差)。两个都 < 1e-10 才算 numpy 版写对了"""
    space = D.build_space()
    P = make_params(warm=True)
    Pn = to_np(P)
    t0 = D.split_sessions("train")[0]["turns"][0]
    prefix = D.encode_turn([], t0["q"])
    target = _idx["<TOOL>"]
    probs, loss, cache = fast_forward(prefix, space, Pn, target)
    Gn = fast_backward(cache, Pn)

    # 纯 Python 参考：第 29 课的 forward / backward，把出口数临时改成 163
    import day29_lm as L29
    old_v = L29.V
    L29.V = V
    try:
        # 需要按本课词表建 space 索引（L29 用的是它自己的 _inv/_idx）
        old_inv, old_idx = L29._inv, L29._idx
        L29._inv, L29._idx = _inv, _idx
        p2, loss2, c2 = L29.forward(prefix, space, P, target)
        G2 = L29.backward(c2, P)
    finally:
        L29.V, L29._inv, L29._idx = old_v, old_inv, old_idx

    dprob = max(abs(a - b) for a, b in zip(probs.tolist(), p2))
    dgrad = 0.0
    for k in _KEYS_ALL:
        g2 = np.array(G2[k], dtype=np.float64)
        dgrad = max(dgrad, float(np.abs(Gn[k] - g2).max()))
    return dprob, dgrad, loss, loss2


# ============================================================
# ④ 自由生成：给前缀，一直吐到 <EOS> 或 max_new 用完
# ============================================================
def generate(prefix, space, P, max_new=30, strategy="greedy",
             temp=1.0, k=None, top_p=None, seed=42):
    Pn = P if isinstance(P, dict) and isinstance(P.get("Wq"), np.ndarray) else to_np(P)
    rng = random.Random(seed)
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, _ = fast_forward(seq, space, Pn)
        chosen, _ = L27.pick_next(probs.tolist(), strategy, temp, k, top_p, rng)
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
               max_norm=5.0, verbose=False, shuffle=True, callback=None):
    P = copy.deepcopy(P0) if P0 is not None else make_params(seed, warm=False)
    Pn = to_np(P)
    rng = random.Random(seed + 7)
    order = list(range(len(rows)))
    hist = []
    for ep in range(epochs):
        if shuffle:
            rng.shuffle(order)
        tot = 0.0
        for i in order:
            prefix, target = rows[i]
            _, loss, cache = fast_forward(prefix, space, Pn, target)
            G = fast_backward(cache, Pn)
            clip_np(G, max_norm)
            sgd_step_np(Pn, G, lr)
            tot += loss
        hist.append(tot / len(rows))
        if verbose and (ep % 5 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f  困惑度 %.2f"
                  % (ep + 1, hist[-1], math.exp(hist[-1])))
        if callback is not None:
            callback(ep + 1, hist[-1], Pn)
    return to_list(Pn), hist


def eval_rows(rows, space, P):
    Pn = P if isinstance(P, dict) and isinstance(P.get("Wq"), np.ndarray) else to_np(P)
    tot = 0.0
    for prefix, target in rows:
        _, loss, _ = fast_forward(prefix, space, Pn, target)
        tot += loss
    avg = tot / len(rows)
    return avg, math.exp(avg)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space = D.build_space()
    P = make_params(warm=True)
    rows = D.samples()
    print("参数：block 3152 + 词表头 %d×%d + %d = 共 %d 个"
          % (V, DIM, V, count_params(P)))
    print("出口：%d 个（%d 个真词 + <Q> <A> <EOS> <TOOL> <RES> 5 个特殊）"
          % (V, V - 5))
    print("  比第 29 课多 %d 个出口（<TOOL> <RES> + 5 个 JSON 标点 + 7 个键名/工具名 + 14 个数据词）"
          % (V - N_OLD))
    print("  老词编号 0..133 不变：%s=%d，%s=%d；新词从 134 开始：%s=%d，%s=%d"
          % (_words[0], _idx[_words[0]], _words[133], _idx[_words[133]],
             _words[134], _idx[_words[134]], _words[-1], _idx[_words[-1]]))
    print("训练填空题：%d 道" % len(rows))
    print()
    dprob, dgrad, loss1, loss2 = check_against_pure()
    print("对答案（numpy 版 vs 第 26 课纯 Python 版）：")
    print("  概率最大差 %.2e ｜ 梯度最大差 %.2e ｜ 损失 %.6f vs %.6f"
          % (dprob, dgrad, loss1, loss2))
    print()
    t0 = D.split_sessions("train")[0]["turns"][0]
    pref = D.encode_turn([], t0["q"])
    p, loss = probs_of(pref, space, P, _idx["<TOOL>"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("热启动后未再训，问「%s」，第一个词前 5 名：" % " ".join(t0["q"]))
    for c in top5:
        print("    %-8s %.4f" % (_inv[c], p[c]))
    print("新词「<TOOL>」的 Wg 行（编号 %d）前 4 个数：%s"
          % (_idx["<TOOL>"], ["%+.4f" % x for x in P["Wg"][_idx["<TOOL>"]][:4]]))
    print("前缀长度：%d token（<Q> + 问题 %d 词 + <A>）" % (len(pref), len(t0["q"])))
    print()
    print("热启动未再训时自由生成（最多 30 个 token）：%s"
          % " ".join(generate(pref, space, P, max_new=30)))
