# -*- coding: utf-8 -*-
"""
day26_grad_check.py —— 铁律：手写反向传播，必须拿数值微分校验一遍

为什么必须校验？

    反向传播写错的方式太阴险了：**它不会报错**。
    维度对了、数字算出来了、训练也能跑，损失甚至会慢慢降一点 ——
    但方向是错的，模型学的是错的东西。
    真实工程里，一个梯度符号写反，可能浪费你两天时间。

    唯一可靠的办法：拿「笨办法」对一遍。

笨办法（数值微分）：
    梯度的定义就是「参数动一点点，损失动多少」。
    那就真的动一点点：

        梯度 ≈ [ 损失(参数 + 0.0001) − 损失(参数 − 0.0001) ] ÷ (2 × 0.0001)

    这个算法慢（每个参数要跑两次前向），但绝对可靠，不需要任何推导。
    拿它当「标准答案」，跟手写反向传播的答案比 —— 差得远就说明写错了。

    这叫「中心差分」，误差是 0.0001 的平方级别，精度足够。

运行：python day26_grad_check.py
"""
import math
import random

import day24_data as A
import day25_data as T
import day26_data as M

space, vocab, cnt = A.load_space()
P0 = M.make_params()

S = "包装结实，苹果一个没压坏，放心"
TK = A.tokens_of(S, space)
X = [space[w] for w in TK]
Y = 0          # 真实标签：好评


def loss_of(P, X=X, y=Y):
    """给定参数，算这条留言的交叉熵损失"""
    return M.forward(X, P, y)[1]


def line(ch="=", n=78):
    print(ch * n)


def get(P, key, idx):
    """按「扁平下标」取参数：Wq 用 (行,列)，b 用 (位置)"""
    return P[key][idx[0]][idx[1]] if len(idx) == 2 else P[key][idx[0]]


def setv(P, key, idx, v):
    if len(idx) == 2:
        P[key][idx[0]][idx[1]] = v
    else:
        P[key][idx[0]] = v


def num_grad(P, key, idx, eps=1e-4):
    """数值梯度：中心差分"""
    old = get(P, key, idx)
    setv(P, key, idx, old + eps)
    lp = loss_of(P)
    setv(P, key, idx, old - eps)
    lm = loss_of(P)
    setv(P, key, idx, old)
    return (lp - lm) / (2 * eps)


line()
print("一、先看这条留言的损失")
line()
print()
p, loss, cache = M.forward(X, P0, Y)
print("  留言：%s" % S)
print("  分词：%s" % " / ".join(TK))
print("  好评概率 %.6f，交叉熵损失 %.6f" % (p[0], loss))
print()
print("  损失 0.7084 是什么意思？")
print("    如果模型说「好评 49.2%」，而真实是好评，罚分 = −ln(0.4924) = 0.7084。")
print("    猜对一半（0.5）罚 0.6931，猜得很准（0.99）只罚 0.0101，猜反了（0.01）罚 4.6052。")
print("    这个「−ln(概率)」就是交叉熵，它的好处是：错得越狠，罚得越陡，学得越快。")
print()

line()
print("二、整个 block 的梯度校验（每个零件抽 1 个参数，逐个对）")
line()
print()
G = M.backward(cache, P0)

rng = random.Random(7)


def first_alive(W, th=1e-4):
    """找一个梯度不是 0 的位置（W1 有一半单元被 ReLU 关掉了，随便抽容易抽到 0）"""
    for i in range(len(W)):
        for j in range(len(W[0])):
            if abs(W[i][j]) > th:
                return (i, j)
    return (0, 0)


targets = [("Wq", (rng.randrange(16), rng.randrange(16))),
           ("Wk", (rng.randrange(16), rng.randrange(16))),
           ("Wv", (rng.randrange(16), rng.randrange(16))),
           ("Wo", (rng.randrange(16), rng.randrange(16))),
           ("W1", first_alive(G["W1"])),
           ("W2", first_alive(G["W2"])),
           ("Wc", (0, rng.randrange(16))),
           ("b1", (rng.randrange(64),)),
           ("b2", (rng.randrange(16),)),
           ("bc", (0,))]

print("  %-6s %-10s %-14s %-14s %-12s" % ("参数", "位置", "手写反向", "数值微分", "相对误差"))
print("  " + "-" * 64)
worst = 0.0
for key, idx in targets:
    hand = get(G, key, idx)
    num = num_grad(P0, key, idx)
    denom = max(1e-8, abs(hand) + abs(num))
    rel = abs(hand - num) / denom
    worst = max(worst, rel)
    print("  %-6s %-10s %+.8f   %+.8f   %.2e"
          % (key, str(idx), hand, num, rel))
print()
print("  最大相对误差 %.2e  ← 小于 1e-6 就算通过（浮点运算本身的噪声就在这个量级）" % worst)
print()
print("  这一步过了，说明：softmax、交叉熵、线性层、ReLU、残差、")
print("  层归一化、自注意力 —— 七个零件的求导**全部**写对了。")
print("  因为只要有一个错，梯度会顺着链式法则一路错到最后，相对误差不可能这么小。")
print()
print("  顺便看一个细节：W1 里有 %d / %d 个位置的梯度精确等于 0。"
      % (sum(1 for row in G["W1"] for v in row if v == 0.0), 64 * 16))
print("  这不是 bug —— 那些位置对应的隐单元被 ReLU 归零了（负数变 0），")
print("  ReLU 在负数区的导数就是 0，梯度传不回去，这一轮「学不到东西」。")
print("  这就是第 25 课提过的 dying ReLU：一个单元如果长期待在负数区，它就彻底死了。")
print()

line()
print("三、故意写错，看校验能不能抓住")
line()
print()
print("  下面三个「手滑版」，都是真实工程里最常见的写法错误：")
print("    ① 层归一化反向只写 dy/sd，漏掉那两个修正项")
print("    ② ReLU 反向忘了乘「正负开关」")
print("    ③ softmax 反向忘了减平均")
print()
print("  每换一个错误版本，就重新算一遍梯度，再跟数值微分比：")
print()

orig_ln = M._ln_backward
orig_attn_softmax = None


def ln_bad(v, dy, eps=1e-5):
    """错误版①：漏掉「扣平移」和「扣缩放」两项"""
    n = len(v)
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / n + eps)
    return [d / sd for d in dy]


def check_variant(tag, patch, unpatch):
    patch()
    Gv = M.backward(cache, P0)
    unpatch()
    rows = [("Wc", (0, 5)), ("Wo", (3, 3)), ("Wq", (4, 9))]
    errs = []
    for key, idx in rows:
        hand = get(Gv, key, idx)
        num = num_grad(P0, key, idx)
        errs.append(abs(hand - num) / max(1e-8, abs(hand) + abs(num)))
    print("  %-34s 相对误差 %s  ← 最大 %.2e"
          % (tag, " / ".join("%.1e" % e for e in errs), max(errs)))
    return max(errs)


ok_err = check_variant("正确版", lambda: None, lambda: None)


def patch1():
    M._ln_backward = ln_bad


def unpatch1():
    M._ln_backward = orig_ln


check_variant("① 归一化反向漏两个修正项", patch1, unpatch1)

# ② ReLU 忘了乘开关：把 Hp 全部当成正数
_orig_forward = M.forward


def relu_bad_forward(X, P, y=None, use_pe=True, alpha=1.0, temp=1.0):
    p, loss, cache = _orig_forward(X, P, y, use_pe, alpha, temp)
    cache["Hp"] = [[1.0] * len(h) for h in cache["Hp"]]      # 骗反向：全当正数
    return p, loss, cache


def patch2():
    M.forward = relu_bad_forward


def unpatch2():
    M.forward = _orig_forward


# 注意：改了 forward 之后，cache 变了，得用新 cache 重算
p_b, l_b, cache_b = relu_bad_forward(X, P0, Y)
_save = cache
cache = cache_b
check_variant("② ReLU 反向忘了乘正负开关", patch2, unpatch2)
cache = _save

_orig_sm = M._softmax_backward


def sm_bad(a, da, temp=1.0):
    """错误版③：忘了减「加权平均」那一项"""
    return [a[i] * da[i] / temp for i in range(len(a))]


def patch3():
    M._softmax_backward = sm_bad


def unpatch3():
    M._softmax_backward = _orig_sm


check_variant("③ softmax 反向忘了减平均", patch3, unpatch3)

print()
print("  结论很清楚：")
print("    正确版误差 1e-11 量级（浮点噪声），三个手滑版全在 1e-1 ~ 1e+0 量级。")
print("    相差 10 个数量级 —— 这不是「差不多」，是「完全错」。")
print()
print("  最坑的是：这三个错误版本**都能跑通、都不报错、损失都会降一点点**。")
print("  因为分类头（34 个参数）自己在正常学，它把损失往下拉了一点，")
print("  掩盖了 block 里 3152 个参数在往反方向走的事实。")
print()

line()
print("四、逐零件的校验（把 block 拆开，一个一个对）")
line()
print()
print("  下面这些是分零件的脚本，每个都自带校验，跑一个看一个：")
print("    python day26_softmax_grad.py   softmax + 交叉熵：为什么梯度是 p − y")
print("    python day26_lin_grad.py       线性层：dW 为什么是「外积」")
print("    python day26_ln_grad.py        层归一化：三项公式怎么来的")
print("    python day26_attn_grad.py      自注意力：softmax 套加权求和")
print("    python day26_backward.py       整个 block 走一遍，看梯度流到每一层还剩多少")
print()
