# -*- coding: utf-8 -*-
"""
day27_grad.py —— 新零件的「铁律校验」：词表头的反向传播对不对？

第 26 课定下的规矩：写完反向传播，必须用「中心差分」对一遍。
本课新加的是一个 105 个出口的词表头（Wg 105×16、bg 105），
它接在第 26 课的 block 后面，所以要一起验：
    ① 词表头自己的两个参数：Wg、bg
    ② 穿过词表头、收口、一路传回 block 的参数：Wq、Wv、Wo、W1、W2、b1、b2

中心差分：想知道 ∂L/∂w，就把 w 加一点点 eps 算一次损失、减一点点 eps 再算一次，
    (L(w+eps) − L(w−eps)) / (2·eps)
和手写的梯度比，相对误差小于 1e-6 才算过。

顺带验两个「手滑版」：
    手滑①  dlogits 写成 p（忘了减 one-hot 的 1）→ bg 的梯度每个都多 1
    手滑②  末位收口反向写成「每个位置都分一份」（把 last 当 mean）→ block 梯度全错

运行：python day27_grad.py
"""
import copy
import math

import day24_data as A
import day27_data as D
import day27_lm as L


def line(ch="=", n=76):
    print(ch * n)


def loss_of(P, prefix, target, space):
    """给定参数，算一道填空题的损失"""
    _, loss, _ = L.forward_lm(prefix, space, P, target)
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
sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.make_params()
prefix = ["番茄", "新鲜"]            # 用 2 个词的前缀：1 个词时层归一化梯度恒为 0
target = idx["价格"]

probs, loss, cache = L.forward_lm(prefix, space, P, target)
G = L.backward_lm(cache, P)

line()
print("一、一次前向：前缀「番茄 新鲜」→ 猜「价格」")
line()
print()
print("  损失 −ln p(价格) = %.6f" % loss)
print("  dlogits = p − y 里，目标词那一位 = %.6f，其余 104 位之和 = %.6f"
      % (G["bg"][target], sum(G["bg"]) - G["bg"][target]))
print("  注意：105 个 dlogits 加起来正好等于 0（概率总和恒为 1，这是必然的）")
print("        实际 Σ(p−y) = %.2e" % sum(probs[c] - (1.0 if c == target else 0.0) for c in range(L.V)))
print()

line()
print("二、十个参数逐个对答案：手写梯度 vs 中心差分")
line()
print()
# 每个参数挑「梯度绝对值最大」的那一格来验（保证不是 0，验得出真假）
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
print("  %-6s %-10s %-16s %-16s %-12s" % ("参数", "位置", "手写梯度", "数值梯度", "相对误差"))
print("  " + "-" * 68)
worst = 0.0
for key, i, j in picks:
    ana = G[key][i] if j is None else G[key][i][j]
    num = numeric_grad(P, key, i, j, prefix, target, space)
    rel = abs(ana - num) / max(1e-12, abs(ana) + abs(num))
    worst = max(worst, rel)
    print("  %-6s %-10s %-16.8f %-16.8f %-12.2e"
          % (key, ("[%d]" % i) if j is None else ("[%d][%d]" % (i, j)), ana, num, rel))
print()
print("  最大相对误差：%.2e  → %s" % (worst, "通过（< 1e-6）" if worst < 1e-6 else "不通过！"))
print()
print("  顺带一个发现：Wq、Wk 的梯度比 Wv、Wo 小得多 —— 和第 26 课「梯度去哪了」一致。")
print()

line()
print("三、两个「手滑版」：不报错，但梯度是错的")
line()
print()
# 手滑①：dlogits 忘减 y
slip1 = copy.deepcopy(G)
for c in range(L.V):
    slip1["bg"][c] = probs[c]            # 忘了减 one-hot
print("  手滑① dlogits 写成 p（忘减 y）：")
print("    正确 bg[价格] = %+.8f，手滑版 = %+.8f，差 %+.8f（正好是 1）"
      % (G["bg"][target], slip1["bg"][target], slip1["bg"][target] - G["bg"][target]))
print("    正确 Σbg = %+.2e，手滑版 Σbg = %+.8f（不归零，说明概率总和没守住）"
      % (sum(G["bg"]), sum(slip1["bg"])))
print()

# 手滑②：末位收口反向写成平均（每个位置都分 dsent）
cache2 = dict(cache)
cache2["pool"] = "mean"
G2 = L.backward_lm(cache2, P)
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
print("    为什么错：末位收口只该给最后一个位置，平均收口却给每个位置各分 1/n（这里 2 个词就是各 1/2）。")
print("    如果只拿 1 个词的前缀来验，两条路碰巧一样，错误就藏住了 —— 验梯度要挑「多词前缀」。")
print()
print("  结论：反向传播只要有一处漏了、错了，数字不会报错，只会悄悄算歪。")
print("        所以每加一个新零件，都要拿中心差分对一遍。")
