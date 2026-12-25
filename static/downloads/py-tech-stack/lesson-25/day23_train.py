# -*- coding: utf-8 -*-
"""
day23_train.py —— 第四层：真正跑起来（Skip-gram + 负采样，纯标准库）

前面三节把零件都做完了：
  出题（day23_cbow）→ 判分公式（day23_handcalc）→ 省力办法（day23_negsample）
这一节把它们拼成一台能跑的机器，看看 660 个样本能学出什么东西。

参数就 6 个，全在文件开头，改一个跑一次，比读十页论文有用：
    DIM=16      每个词用 16 个数表示（真实项目用 100～300）
    WINDOW=2    左右各看 2 个词
    EPOCHS=30   全语料过 30 遍
    LR=0.05     每步挪 0.05 的比例
    K_NEG=3     每个正样本配 3 个假邻居
    SEED=20261213

运行：python day23_train.py      （约 1 秒，会写一个 词向量23.json）
"""
import json
import math
import os
import random
import time
from collections import Counter

import day23_data as D

HERE = os.path.dirname(os.path.abspath(__file__))
DIM = 16
WINDOW = 2
EPOCHS = 30
LR = 0.05
K_NEG = 3
SEED = 20261213
OUT_JSON = os.path.join(HERE, "词向量23.json")


def sigmoid(x):
    """
    sigmoid：把任意数压到 0～1。
    两头截断是工程细节：exp(-40) 已经接近 0，再算下去只会溢出警告。
    """
    if x > 30:
        return 1.0
    if x < -30:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def train_sg(sents, dim=DIM, window=WINDOW, epochs=EPOCHS,
             lr=LR, k_neg=K_NEG, seed=SEED, verbose=True):
    """
    Skip-gram + 负采样。返回 (vocab, W_in, W_out, losses)
      vocab  : [词...]                第 i 个词就是第 i 行
      W_in   : [[...], ...]           中心词向量（**这个才是我们最后要的**）
      W_out  : [[...], ...]           邻居词向量（训练用，一般不导出）
      losses : [每轮平均损失, ...]
    """
    vocab = sorted({w for _, toks in sents for w in toks})
    idx = {w: i for i, w in enumerate(vocab)}
    cnt = Counter(w for _, toks in sents for w in toks)
    table = D.neg_table(cnt)
    rng = random.Random(seed)

    V = len(vocab)
    # 初始化：小随机数。全 0 会让所有词永远一样（对称性破不开），
    # 太大又会让 sigmoid 一开始就饱和（梯度接近 0，学不动）。
    W_in = [[rng.uniform(-0.5 / dim, 0.5 / dim) for _ in range(dim)] for _ in range(V)]
    W_out = [[0.0] * dim for _ in range(V)]

    samples = D.pairs(sents, window)
    losses = []

    for ep in range(epochs):
        rng.shuffle(samples)          # 每轮打乱：避免「同一批题连着做」导致的偏向
        total = 0.0
        for center, ctx in samples:
            ci, oi = idx[center], idx[ctx]

            # ---- ① 抽 k_neg 个假邻居（跳过真邻居本身）----
            negs = []
            guard = 0
            while len(negs) < k_neg and guard < k_neg * 20:
                w = D.sample_neg(table, rng)
                guard += 1
                if w != ctx:
                    negs.append(idx[w])

            # ---- ② 正样本：让 σ(v·u) 靠近 1 ----
            v = W_in[ci]
            u = W_out[oi]
            s = sum(a * b for a, b in zip(v, u))
            p = sigmoid(s)
            g = (1.0 - p) * lr
            total += -math.log(max(p, 1e-12))
            v_old = v[:]                                  # 先存旧值，u 要用
            for k in range(dim):
                v[k] += g * u[k]
                u[k] += g * v_old[k]

            # ---- ③ 负样本：让 σ(v·u-) 靠近 0 ----
            for ni in negs:
                un = W_out[ni]
                s2 = sum(a * b for a, b in zip(v, un))
                p2 = sigmoid(s2)
                g2 = -p2 * lr
                total += -math.log(max(1.0 - p2, 1e-12))
                v_old = v[:]
                for k in range(dim):
                    v[k] += g2 * un[k]
                    un[k] += g2 * v_old[k]

        losses.append(total / len(samples))
        if verbose and (ep == 0 or (ep + 1) % 5 == 0):
            print("  第 %2d 轮  平均损失 %.4f" % (ep + 1, losses[-1]))

    return vocab, W_in, W_out, losses


def main():
    sents, vocab, cnt = D.load()
    print("=" * 76)
    print("Skip-gram + 负采样：660 个样本，训练 30 轮")
    print("=" * 76)
    print("  词表 %d 个词 / 每词 %d 维 / 窗口 %d / 学习率 %.2f / 负样本 %d 个"
          % (len(vocab), DIM, WINDOW, LR, K_NEG))
    print("  参数量：输入矩阵 %d×%d = %d 个数，输出矩阵同样 %d 个"
          % (len(vocab), DIM, len(vocab) * DIM, len(vocab) * DIM))
    print()

    t0 = time.time()
    vocab, W_in, W_out, losses = train_sg(sents)
    cost = time.time() - t0

    print()
    print("  总耗时 %.2f 秒（纯 Python，没装 numpy）" % cost)
    print("  损失：%.4f → %.4f，下降 %.1f%%"
          % (losses[0], losses[-1], 100 * (losses[0] - losses[-1]) / losses[0]))
    print("  理论下限：随机猜时损失 = -log(0.5) = %.4f（每个词都 50%% 概率）"
          % (-math.log(0.5)))

    space = {w: W_in[i] for i, w in enumerate(vocab)}

    print()
    print("=" * 76)
    print("一、学出来的邻居（Top5）")
    print("=" * 76)
    for w in ["番茄", "退款", "到货", "团长", "便宜", "新鲜", "缺货", "土豆"]:
        r = D.topk(space, w, 5)
        print("  %-4s → %s" % (w, "  ".join("%s(%.2f)" % (x, s) for s, x in r)))

    print()
    print("=" * 76)
    print("二、12 组同义词，Top1 命中几个")
    print("=" * 76)
    hit, tot, rows = D.synonym_hit(space)
    print("  %-6s %-6s %-8s %8s  %s" % ("词 A", "词 B", "Top1", "余弦", "对不对"))
    print("  " + "-" * 46)
    for a, b, top1, sc, ok in rows:
        print("  %-6s %-6s %-8s %8.4f  %s" % (a, b, top1, sc, "对" if ok else "错"))
    print()
    print("  命中 %d / %d = %.1f%%" % (hit, tot, 100 * hit / tot))

    print()
    print("=" * 76)
    print("三、8 道类比题：a - b + c ≈ ?")
    print("=" * 76)
    print("  %-22s %-10s %-10s %8s  %s" % ("算式", "Top1", "标准答案", "余弦", "对不对"))
    print("  " + "-" * 62)
    ahit, atot, arows = D.analogy_hit(space)
    for a, b, c, want, top1, sc, ok in arows:
        print("  %-22s %-10s %-10s %8.4f  %s"
              % ("%s-%s+%s" % (a, b, c), top1, want, sc, "对" if ok else "错"))
    print()
    print("  命中 %d / %d = %.1f%%" % (ahit, atot, 100 * ahit / atot))
    print("  注意：这不是「模型笨」，是 660 个样本撑不起 103 个词的坐标系。")
    print("  下一节 day23_arith.py 专门拆这件事。")

    print()
    print("=" * 76)
    print("四、词表外的新词，还是进不来")
    print("=" * 76)
    for w in ["贵", "蔬菜", "洋柿子"]:
        print("  「%s」在词表里吗？%s   Top5：%s"
              % (w, w in space, D.topk(space, w, 3) or "（空）"))
    print()
    print("  这正是第 22 课留下的那个硬伤。word2vec 也不自动解决它 ——")
    print("  但它给了一条路：**只要新词在语料里出现过几次，重新训练就能把它长出来。**")
    print("  第 21 课「只加词典」失败、必须补语料，是同一件事的两种说法。")

    # ---------- 导出 ----------
    dump = {w: [round(x, 6) for x in W_in[i]] for i, w in enumerate(vocab)}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"dim": DIM, "window": WINDOW, "epochs": EPOCHS,
                   "loss": round(losses[-1], 6), "vectors": dump},
                  f, ensure_ascii=False, indent=1)
    size = os.path.getsize(OUT_JSON)
    print()
    print("=" * 76)
    print("五、把向量存下来")
    print("=" * 76)
    print("  已写入 %s" % os.path.basename(OUT_JSON))
    print("  %d 个词 × %d 维，文件 %d 字节（%.1f KB）"
          % (len(vocab), DIM, size, size / 1024))
    print("  这就是「词向量」的最终形态：一张 词 → 一串小数 的对照表。")
    print("  下一步要么拿它算相似度，要么喂给别的模型当输入。")


if __name__ == "__main__":
    main()
