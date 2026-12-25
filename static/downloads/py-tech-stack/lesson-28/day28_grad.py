# -*- coding: utf-8 -*-
"""
day28_grad.py —— 新零件「问答头」的铁律校验：反向传播对不对？

第 27 课的词表头是 105 个出口；本课词表变 132 个，模型结构没变，
但按第 26 课定下的规矩，**只要动了出口数，就必须重新用中心差分对一遍**。

本脚本验两件事：
  一、十个参数逐个对答案：手写梯度 vs 中心差分（相对误差 < 1e-6 才过）
      验的是：Wg / bg（词表头）+ Wq / Wk / Wv / Wo / W1 / W2 / b1 / b2（block）
  二、两个「手滑版」：不报错，但梯度是错的
      手滑①  dlogits 写成 p（忘减 one-hot 的 1）→ bg 梯度多 1
      手滑②  末位收口反向写成平均 → block 梯度全错

运行：python day28_grad.py
"""
import copy

import day28_qa as Q
import day28_lm as L


def line(ch="=", n=76):
    print(ch * n)


def loss_of(P, prefix, target, space):
    """给定参数，算一道答案填空题的损失"""
    _, loss, _ = L.forward(prefix, space, P, target)
    return loss


def numeric_grad(P, key, i, j, prefix, target, space, eps=1e-5):
    """中心差分：对 P[key][i][j]（或 P[key][i]）求数值导数"""
    P1 = copy.deepcopy(P)
    P2 = copy.deepcopy(P)
    if j is None:
        P1[key][i] += eps
        P2[key][i] -= eps
    else:
        P1[key][i][j] += eps
        P2[key][i][j] -= eps
    return (loss_of(P1, prefix, target, space) - loss_of(P2, prefix, target, space)) / (2 * eps)


# ============================================================
pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.make_params()
prefix = Q.encode_question(["退款", "多久", "到账"])   # <Q> 退款 多久 到账 <A>（5 个词）
target = idx["三个"]

probs, loss, cache = L.forward(prefix, space, P, target)
G = L.backward(cache, P)

line()
print("一、一次前向：模板「%s」→ 猜答案第一个词「三个」" % " ".join(prefix))
line()
print()
print("  损失 −ln p(三个) = %.6f" % loss)
print("  dlogits 里目标词那一位 = %+.6f，其余 %d 位之和 = %+.6f"
      % (G["bg"][target], L.V - 1, sum(G["bg"]) - G["bg"][target]))
print("  132 个 dlogits 加起来 = %+.2e（概率总和恒为 1，必然归零）"
      % sum(probs[c] - (1.0 if c == target else 0.0) for c in range(L.V)))
print()

line()
print("二、十个参数逐个对答案：手写梯度 vs 中心差分")
line()
print()
picks = []
for key in ("Wg", "bg", "Wq", "Wk", "Wv", "Wo", "W1", "W2", "b1", "b2"):
    if isinstance(G[key][0], list):
        best, bi, bj = -1.0, 0, 0
        for i in range(len(G[key])):
            for j in range(len(G[key][i])):
                if abs(G[key][i][j]) > best:
                    best, bi, bj = abs(G[key][i][j]), i, j
        picks.append((key, bi, bj))
    else:
        best, bi = -1.0, 0
        for i in range(len(G[key])):
            if abs(G[key][i]) > best:
                best, bi = abs(G[key][i]), i
        picks.append((key, bi, None))

print("  %-6s %-12s %-16s %-16s %-12s" % ("参数", "位置", "手写梯度", "数值梯度", "相对误差"))
print("  " + "-" * 70)
worst = 0.0
for key, i, j in picks:
    ana = G[key][i] if j is None else G[key][i][j]
    num = numeric_grad(P, key, i, j, prefix, target, space)
    rel = abs(ana - num) / max(1e-12, abs(ana) + abs(num))
    worst = max(worst, rel)
    print("  %-6s %-12s %-16.8f %-16.8f %-12.2e"
          % (key, ("[%d]" % i) if j is None else ("[%d][%d]" % (i, j)), ana, num, rel))
print()
print("  最大相对误差：%.2e  → %s" % (worst, "通过（< 1e-6）" if worst < 1e-6 else "不通过！"))
print()
print("  注：本次前缀有 5 个词（<Q> 退款 多久 到账 <A>），比第 27 课的 2 词前缀更长；")
print("      层归一化的梯度只有在「至少 2 个词」时才不为 0，所以不能用 1 词前缀来验。")
print()

line()
print("三、两个「手滑版」：不报错，但梯度是错的")
line()
print()
slip1 = copy.deepcopy(G)
for c in range(L.V):
    slip1["bg"][c] = probs[c]            # 忘了减 one-hot
print("  手滑① dlogits 写成 p（忘减 y）：")
print("    正确 bg[三个] = %+.8f，手滑版 = %+.8f，差 %+.8f（正好是 1）"
      % (G["bg"][target], slip1["bg"][target], slip1["bg"][target] - G["bg"][target]))
print("    正确 Σbg = %+.2e，手滑版 Σbg = %+.8f（不归零，说明概率总和没守住）"
      % (sum(G["bg"]), sum(slip1["bg"])))
print()

cache2 = dict(cache)
cache2["pool"] = "mean"
G2 = L.backward(cache2, P)
best, bi, bj = -1.0, 0, 0
for i in range(len(G["Wq"])):
    for j in range(len(G["Wq"][i])):
        a, b = G["Wq"][i][j], G2["Wq"][i][j]
        rel = abs(a - b) / max(1e-12, abs(a))
        if abs(a) > 1e-4 and rel > best:
            best, bi, bj = rel, i, j
print("  手滑② 末位收口反向写成平均（每个位置都分 dsent）：")
print("    Wq[%d][%d]：正确 %+.8f，手滑版 %+.8f，相对差 %.2f 倍"
      % (bi, bj, G["Wq"][bi][bj], G2["Wq"][bi][bj], best))
print("    为什么错：末位收口只该给最后一个位置，平均收口给 5 个位置各分 1/5。")
print()
print("  结论：换词表、换模板、换出口数，反向公式虽然一字未改，也必须重新验一遍。")
