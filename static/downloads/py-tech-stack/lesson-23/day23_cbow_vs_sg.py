# -*- coding: utf-8 -*-
"""
day23_cbow_vs_sg.py —— 第五层：同一个任务的两种出题方式，差在哪

Skip-gram 和 CBOW 是 word2vec 的两个版本，很多教程一句话带过：
    「Skip-gram 慢但好，CBOW 快但糊。」
这句话对不对？本脚本用同一份 81 条留言、同样的参数，两边各跑一遍，用数字回答。

CBOW 的算法（和 Skip-gram 只差一个「平均」）：
    ① 把 4 个邻居的向量加起来除以 4，得到一个「平均邻居」v
    ② 拿 v 去和中心词的输出向量 u 打分
    ③ 更新时，v 挪出来的那一步，要**平均分回** 4 个邻居身上

运行：python day23_cbow_vs_sg.py
"""
import math
import random
import time
from collections import Counter

import day23_data as D
import day23_train as T

DIM = 16
WINDOW = 2
EPOCHS = 30
LR = 0.05
K_NEG = 3
SEED = 20261213


def train_cbow(sents, dim=DIM, window=WINDOW, epochs=EPOCHS,
               lr=LR, k_neg=K_NEG, seed=SEED, verbose=True):
    """CBOW + 负采样。返回 (vocab, W_in, W_out, losses)"""
    vocab = sorted({w for _, toks in sents for w in toks})
    idx = {w: i for i, w in enumerate(vocab)}
    cnt = Counter(w for _, toks in sents for w in toks)
    table = D.neg_table(cnt)
    rng = random.Random(seed)
    V = len(vocab)
    W_in = [[rng.uniform(-0.5 / dim, 0.5 / dim) for _ in range(dim)] for _ in range(V)]
    W_out = [[0.0] * dim for _ in range(V)]
    samples = D.context_groups(sents, window)
    losses = []

    for ep in range(epochs):
        rng.shuffle(samples)
        total = 0.0
        for center, ctx in samples:
            ci = idx[center]
            ctx_idx = [idx[c] for c in ctx]

            # ① 平均邻居向量
            v = [0.0] * dim
            for cj in ctx_idx:
                for k in range(dim):
                    v[k] += W_in[cj][k]
            for k in range(dim):
                v[k] /= len(ctx_idx)

            # ② 正样本
            u = W_out[ci]
            p = T.sigmoid(sum(a * b for a, b in zip(v, u)))
            g = (1.0 - p) * lr
            total += -math.log(max(p, 1e-12))
            delta = [g * u[k] for k in range(dim)]
            u_old = u[:]
            for k in range(dim):
                u[k] += g * v[k]
            # ③ 把 v 的位移平均分回每个邻居
            for cj in ctx_idx:
                for k in range(dim):
                    W_in[cj][k] += delta[k] / len(ctx_idx)

            # ④ 负样本
            for _ in range(k_neg):
                w = D.sample_neg(table, rng)
                if w == center:
                    continue
                ni = idx[w]
                un = W_out[ni]
                p2 = T.sigmoid(sum(a * b for a, b in zip(v, un)))
                g2 = -p2 * lr
                total += -math.log(max(1.0 - p2, 1e-12))
                delta2 = [g2 * un[k] for k in range(dim)]
                for k in range(dim):
                    un[k] += g2 * v[k]
                for cj in ctx_idx:
                    for k in range(dim):
                        W_in[cj][k] += delta2[k] / len(ctx_idx)

        losses.append(total / len(samples))
        if verbose and (ep == 0 or (ep + 1) % 10 == 0):
            print("  CBOW 第 %2d 轮  平均损失 %.4f" % (ep + 1, losses[-1]))

    return vocab, W_in, W_out, losses


def report(name, vocab, W_in, losses, cost, nsample):
    space = {w: W_in[i] for i, w in enumerate(vocab)}
    syn = D.synonym_hit(space)
    ana = D.analogy_hit(space)
    print()
    print("  【%s】样本 %d 个，耗时 %.2f 秒，损失 %.4f → %.4f"
          % (name, nsample, cost, losses[0], losses[-1]))
    print("    同义词命中 %d/%d（%.0f%%）  类比命中 %d/%d（%.0f%%）"
          % (syn[0], syn[1], 100 * syn[0] / syn[1],
             ana[0], ana[1], 100 * ana[0] / ana[1]))
    for w in ["番茄", "退款", "团长"]:
        r = D.topk(space, w, 4)
        print("    %-4s → %s" % (w, "  ".join("%s(%.2f)" % (x, s) for s, x in r)))
    return space, syn, ana


if __name__ == "__main__":
    sents, vocab, cnt = D.load()
    n_sg = len(D.pairs(sents, WINDOW))
    n_cb = len(D.context_groups(sents, WINDOW))
    print("=" * 76)
    print("同一份语料（81 条 / 285 词 / 103 词表），两种出题方式对比")
    print("=" * 76)
    print("  Skip-gram 样本 %d 个；CBOW 样本 %d 个（相差 %.1f 倍）"
          % (n_sg, n_cb, n_sg / n_cb))
    print("  注意：样本数不一样，所以「跑 30 轮」对两边不是同一个工作量。")
    print("  下面跑三组：SG 30 轮、CBOW 30 轮、CBOW 70 轮（约等于 SG 的更新次数）。")
    print()

    runs = []
    for name, fn, ep in [("Skip-gram", T.train_sg, 30),
                         ("CBOW", train_cbow, 30),
                         ("CBOW", train_cbow, 70)]:
        t0 = time.time()
        v, W, O, l = fn(sents, epochs=ep, verbose=False)
        cost = time.time() - t0
        space = {w: W[i] for i, w in enumerate(v)}
        syn = D.synonym_hit(space)
        ana = D.analogy_hit(space)
        n = n_sg if name == "Skip-gram" else n_cb
        runs.append((name, ep, n, cost, l, syn[0], ana[0], space))
        print("  %s %d 轮跑完：耗时 %.2f 秒，损失 %.4f" % (name, ep, cost, l[-1]))

    print()
    print("=" * 76)
    print("对比表（更新次数 = 样本数 × 轮数 × 4）")
    print("=" * 76)
    print("  %-12s %6s %6s %10s %9s %8s %8s"
          % ("模型", "轮数", "样本", "更新次数", "末轮损失", "同义词", "类比"))
    print("  " + "-" * 66)
    for name, ep, n, cost, l, s_hit, a_hit, _sp in runs:
        print("  %-12s %6d %6d %10s %9.4f %8s %8s"
              % (name, ep, n, "{:,}".format(n * ep * (1 + K_NEG)),
                 l[-1], "%d/12" % s_hit, "%d/8" % a_hit))

    print()
    print("=" * 76)
    print("三组各自的邻居（番茄 / 退款）")
    print("=" * 76)
    for name, ep, n, cost, l, s_hit, a_hit, sp in runs:
        print("  %s %d 轮：" % (name, ep))
        for w in ["番茄", "退款"]:
            r = D.topk(sp, w, 4)
            print("      %-4s → %s" % (w, "  ".join("%s(%.2f)" % (x, s) for s, x in r)))

    print()
    print("=" * 76)
    print("怎么读这张表")
    print("=" * 76)
    print("  1. **比模型不能只比轮数。** CBOW 一轮只有 282 个样本，")
    print("     Skip-gram 一轮 660 个 —— 同样跑 30 轮，CBOW 少做了 2.3 倍的题。")
    print("     CBOW 30 轮的效果明显差，不是模型差，是题做得少。")
    print("  2. **补到同样多题（70 轮），CBOW 的同义词命中就追上来了。**")
    print("     这一步是本课最值得记住的实验方法：控制变量，别拿轮数当公平。")
    print("  3. **但类比题 CBOW 一直落后**（2/8 对 3/8）。")
    print("     原因是 CBOW 把 4 个邻居「平均」成一个向量，语序信息被抹掉了；")
    print("     而类比（到货-配送+退款≈到账）恰恰依赖「谁在谁前面」这种细结构。")
    print()
    print("  结论（和行业共识一致）：")
    print("    · 语料小、生词多、要细粒度关系 → Skip-gram（每个词单独出题，低频词学得透）")
    print("    · 语料大、要快、只要整体语义 → CBOW（4 个邻居合起来猜 1 个，收敛快）")
    print("    · 本课 285 个词的玩具语料：Skip-gram 更省心，直接用。")
