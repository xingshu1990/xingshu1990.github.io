# -*- coding: utf-8 -*-
"""
day24_multihead.py —— 第七层：一个 q 不够用（多头注意力）

单头注意力只问一个问题：「这个词有多像好评？」
但一句话里值得问的问题不止一个：
    它在说货好不好？ 它在说服务好不好？ 它在说价格贵不贵？

多头 = 同时问好几个问题，每个问题出一套权重、一个句向量，最后拼起来。

本脚本做四件事：
  ① 三个不同的 q，看同一句话的 Top1 词会不会变
  ② 把三个头的句向量拼成 48 维，看分类准确率
  ③ 头数从 1 扫到 5，看边际收益
  ④ 说清真实 Transformer 和我们这个手搓版的差别

运行：python day24_multihead.py
"""
import math
import random

import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
DIM = A.DIM


def line(ch="=", n=76):
    print(ch * n)


def head_vecs(text, space, heads, temp=0.25):
    """一句话 → 每个头一个句向量，拼成一长串"""
    toks = A.tokens_of(text, space)
    if not toks:
        return None
    vecs = A.vecs_of(toks, space)
    out = []
    for q in heads:
        ws = A.softmax([A.score(v, q) for v in vecs], temp)
        out.extend([sum(w * v[i] for w, v in zip(ws, vecs)) for i in range(DIM)])
    return out


def weights_for(text, space, q, temp=0.25):
    toks, ws = A.weights_of(text, space, q, temp)
    return toks, ws


line()
print("一、三个 q，同一句话，三种看法")
line()
print()
q_att = A.q_attitude(tr, space)
rng = random.Random(24)
q_rnd = [rng.uniform(-1, 1) for _ in range(DIM)]
q_rev = [-x for x in q_att]
HEADS = [("态度轴（好评−差评）", q_att), ("反向轴（差评−好评）", q_rev), ("随机轴（种子 24）", q_rnd)]

samples = ["包装结实，苹果一个没压坏，放心", "蔬菜很新鲜，谢谢团长", "团长态度好，就是配送太慢"]
for s in samples:
    print("  %s" % s)
    for name, q in HEADS:
        toks, ws = weights_for(s, space, q, 0.25)
        if not ws:
            continue
        top = toks[max(range(len(ws)), key=lambda i: ws[i])]
        print("      %-20s Top1 = %-5s  权重 %s"
              % (name, top, " ".join("%.3f" % x for x in ws)))
    print()
print("  三个头挑出来的「最重要的词」经常不一样：")
print("  「蔬菜很新鲜，谢谢团长」→ 态度轴挑「新鲜」，反向轴挑「团长」。")
print("  这不是谁对谁错 —— 一个在问「货好不好」，一个在问「谁在说」。")
print("  多头机制的全部价值就在这里：**同时保留多种解释，别急着合成一个。**")
print()

line()
print("二、三个头拼起来分类（留一法 40 条）")
line()
print()


def loo_heads(heads, temp):
    ok = 0
    for i, r in enumerate(rs):
        train_rows = [x for j, x in enumerate(rs) if j != i]
        # 每折重新算态度轴（不许用测试数据）
        qa = A.q_attitude(train_rows, space)
        hs = [qa] + heads[1:]
        cent = {}
        for label in ("好评", "差评"):
            vs = [head_vecs(x[1], space, hs, temp) for x in train_rows if x[2] == label]
            cent[label] = A.mean_vec([v for v in vs if v is not None])
        v = head_vecs(r[1], space, hs, temp)
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == r[2]
    return ok


single = [q_att]
triple = [q_att, q_rev, q_rnd]
for temp in (0.25, 0.1):
    o1 = loo_heads(single, temp)
    o3 = loo_heads(triple, temp)
    print("  温度 %.2f：单头 %d/40 = %.1f%% ｜ 三头拼接 %d/40 = %.1f%%"
          % (temp, o1, 100.0 * o1 / 40, o3, 100.0 * o3 / 40))
print()
print("  三头拼接没赢，反而掉了。原因很实在：")
print("    · 反向轴 = 态度轴取反。分数取反再 softmax，权重不是简单倒过来（0.368→0.292），")
print("      但强调的永远是「最不像好评的词」，和态度轴是同一根绳的两头，信息高度重复。")
print("    · 随机轴确实带来新信息，但那是**噪声**，不是「另一个有用的角度」。")
print("    · 拼接把 16 维变成 48 维，余弦比较的维度多了 3 倍，")
print("      噪声也跟着放大 3 倍 —— 这就是掉分的地方。")
print()
print("  真实 Transformer 里，每一头的 q 和 k 都是**从数据里学出来的**，")
print("  学出来的头会自然分工（有的管语法、有的管指代、有的管情感）。")
print("  我们这里是手搓的固定 q，做不到「学出分工」——")
print("  这一节的价值是让你看清「多头拼什么、为什么会失败」，不是刷分。")
print()

line()
print("三、头数从 1 扫到 5：边际收益在哪")
line()
print()
print("  %-6s %10s %10s" % ("头数", "留一判对", "准确率"))
print("  " + "-" * 30)
rng2 = random.Random(240)
extra = [[rng2.uniform(-1, 1) for _ in range(DIM)] for _ in range(4)]
for k in (1, 2, 3, 4, 5):
    hs = [q_att] + extra[:k - 1]
    ok = loo_heads(hs, 0.25)
    print("  %-6d %8d/40 %9.1f%%" % (k, ok, 100.0 * ok / 40))
print()
print("  1 头 → 2 头 涨了 1 条（碰巧），再往上就一直跌。")
print("  多出来的头在往句向量里灌噪声，48 维、64 维、80 维，噪声跟着翻倍。")
print("  真实模型靠「学」来避免这件事：如果某一头没用，训练会把它的权重压到 0。")
print("  我们没有训练，只有手搓的固定 q，所以「多加头」等于「多加噪声」。")
print()

line()
print("四、我们的版本 vs 真实 Transformer")
line()
print()
print("  %-14s %-26s %s" % ("部件", "本课（手搓版）", "真实 Transformer"))
print("  " + "-" * 70)
print("  %-14s %-26s %s" % ("q（问题）", "好评平均−差评平均", "用 W_q 乘出来，跟着任务一起学"))
print("  %-14s %-26s %s" % ("k（身份证）", "就是词向量本身", "用 W_k 乘出来，另一套坐标"))
print("  %-14s %-26s %s" % ("v（内容）", "还是词向量本身", "用 W_v 乘出来，第三套坐标"))
print("  %-14s %-26s %s" % ("缩放", "除以 √16", "除以 √d（d 常为 64~128）"))
print("  %-14s %-26s %s" % ("多头", "3 个手搓 q", "8~32 个头，全部学出来"))
print("  %-14s %-26s %s" % ("位置信息", "完全没有", "位置编码（否则语序全丢）"))
print("  %-14s %-26s %s" % ("层数", "1 层", "12~96 层堆叠"))
print()
print("  一句话总结差别：**我们只把「公式」跑通了，没把「学习」跑通。**")
print("  公式是：softmax(QKᵀ/√d)·V —— 本课这七节，逐项都落地了。")
print("  差的是「Q、K、V 怎么来」，那需要反向传播，是第 25 课以后的事。")
print()
print("  但你已经能回答一个别人常问的问题了：")
print("  「注意力到底在算什么？」—— 算每个词该分到多少分量，再按分量加权求和。")
print("  就这一句，没有更玄的东西。")
