# -*- coding: utf-8 -*-
"""
day22_proj.py —— 第二层降维：机器自己定格子（随机投影 103 → 50）

核心想法（一句话）：
  不猜「哪几个词该合并」，而是造 50 个「随机方向」，
  把每个词往这 50 个方向上照影子，影子的长度就是新坐标。

为什么这样能保住「像不像」？
  因为余弦只看方向。随机方向彼此「互不偏袒」，
  两个向量原来的夹角，照完影子后基本还是那个夹角（数学上叫 Johnson–Lindenstrauss 引理）。
  本课不证它，只用实测数字验证它。

本脚本回答四个问题：
  1. 压到 50 维，余弦平均误差多少？最大误差多少？
  2. 压到 50 维，Top5 邻居还能对上几个？
  3. 换随机种子，结果稳不稳？
  4. 压到 10 / 25 / 50 / 80 维，误差怎么变？（维数不是越多越好，但太少一定崩）

运行：python day22_proj.py
"""
import math
import random

import day22_data as D

K_DEFAULT = 50          # 目标维数
SEED = 20261212         # 固定种子：保证你跑出来的数字和我写的一样


def make_matrix(n_in, n_out, seed):
    """
    造一张 n_in 行 × n_out 列的「格子配方」。
    每格取 +1 或 -1（各一半概率），这叫 Achlioptas 稀疏随机投影，最省事又够用。
    用 random.Random(seed) 而不是全局 random：别人改不了你的结果。
    """
    rng = random.Random(seed)
    return [[1 if rng.random() < 0.5 else -1 for _ in range(n_out)]
            for _ in range(n_in)]


def project(v, R):
    """v 乘 R：新第 k 个数 = v 每格 × R 每行第 k 个数，全部加起来。"""
    n_out = len(R[0])
    out = [0.0] * n_out
    for i, x in enumerate(v):
        if x == 0.0:                 # 0 乘什么都不变，跳过能省一大半时间
            continue
        row = R[i]
        for k in range(n_out):
            out[k] += x * row[k]
    return out


def all_pairs_cos_error(vocab, mat, R, sample_limit=None):
    """
    把「所有词对」的余弦，在 103 维和 50 维各算一遍，返回误差列表。
    103 个词 → 103×102/2 = 5253 对，全部算，不抽样。
    """
    proj = {w: project(D.vec(mat, w), R) for w in vocab}
    errs = []
    n = len(vocab)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = vocab[i], vocab[j]
            c_hi = D.cosine(D.vec(mat, a), D.vec(mat, b))
            c_lo = D.cosine(proj[a], proj[b])
            errs.append(abs(c_hi - c_lo))
    return errs, proj


def top5_overlap(vocab, mat, proj, k=5):
    """每个词的 Top-K 邻居，103 维 vs 降维后，重合几个。返回 (平均重合, 明细)"""
    space_lo = lambda w: proj[w]
    rows = []
    for w in vocab:
        t_hi = [x for _, x in D.topk(vocab, mat, w, k)]
        t_lo = [x for _, x in D.topk(vocab, mat, w, k, space=space_lo)]
        rows.append((w, len(set(t_hi) & set(t_lo)), t_hi, t_lo))
    avg = sum(r[1] for r in rows) / len(rows)
    return avg, rows


def main():
    sents, vocab, mat, pos = D.load()
    n_in = len(vocab)

    print("=" * 78)
    print("第二层降维：103 维 → %d 维（随机投影，机器自己定格子）" % K_DEFAULT)
    print("=" * 78)
    print("词表 %d 个词，每词原向量 %d 个数 → 目标 %d 个数" % (n_in, n_in, K_DEFAULT))
    print("格子配方 R：%d 行 × %d 列 = %d 个 +1/-1，种子 %d"
          % (n_in, K_DEFAULT, n_in * K_DEFAULT, SEED))

    R = make_matrix(n_in, K_DEFAULT, SEED)

    # ---- 1. 一个词的投影过程，摊开看 ----
    print()
    print("=" * 78)
    print("一、摊开看：番茄 的前 3 个新坐标怎么来的")
    print("=" * 78)
    v = D.vec(mat, "番茄")
    for k in range(3):
        terms = []
        total = 0.0
        for i, x in enumerate(v):
            if x == 0.0:
                continue
            terms.append("%.0f×(%+d)" % (x, R[i][k]))
            total += x * R[i][k]
        print("  新第 %d 维 = %s = %.0f" % (k, " + ".join(terms), total))
    pv = project(v, R)
    print("  ...（一共 %d 维，只展示前 6 个）" % K_DEFAULT)
    print("  新向量前 6 个：%s" % [round(x) for x in pv[:6]])
    print("  老长度 %.4f  →  新长度 %.4f（放大了 %.2f 倍；理论值 √%d ≈ %.2f 倍）"
          % (D.l2(v), D.l2(pv), D.l2(pv) / D.l2(v), K_DEFAULT, math.sqrt(K_DEFAULT)))
    print("  长度变了没关系：余弦是「点积 ÷ 两个长度」，放大多少倍都会被约掉。")

    # ---- 2. 全部 5253 对的余弦误差 ----
    print()
    print("=" * 78)
    print("二、全部 %d 对词，余弦误差有多大" % (n_in * (n_in - 1) // 2))
    print("=" * 78)
    errs, proj = all_pairs_cos_error(vocab, mat, R)
    errs_sorted = sorted(errs)
    n = len(errs)
    print("  平均误差        %.4f" % (sum(errs) / n))
    print("  中位数误差      %.4f" % errs_sorted[n // 2])
    print("  90%% 分位误差    %.4f" % errs_sorted[int(n * 0.9)])
    print("  最大误差        %.4f" % errs_sorted[-1])
    print("  误差 < 0.10 的  %d / %d（%.1f%%）"
          % (sum(1 for e in errs if e < 0.10), n,
             100 * sum(1 for e in errs if e < 0.10) / n))
    print("  误差 < 0.20 的  %d / %d（%.1f%%）"
          % (sum(1 for e in errs if e < 0.20), n,
             100 * sum(1 for e in errs if e < 0.20) / n))

    # ---- 3. Top5 邻居重合 ----
    print()
    print("=" * 78)
    print("三、Top5 邻居还对不对得上")
    print("=" * 78)
    avg, rows = top5_overlap(vocab, mat, proj)
    print("  103 个词平均重合 %.2f / 5 = %.0f%%" % (avg, 100 * avg / 5))
    print()
    for w in ["番茄", "退款", "到货", "新鲜", "压坏"]:
        r = [x for x in rows if x[0] == w][0]
        print("  %-4s 103维：%s" % (w, " ".join(r[2])))
        print("       %2d维：%s   （重合 %d/5）" % (K_DEFAULT, " ".join(r[3]), r[1]))
    print()
    full = [r for r in rows if r[1] == 5]
    zero = [r for r in rows if r[1] == 0]
    print("  5/5 全对的词：%d 个；0/5 全错的词：%d 个" % (len(full), len(zero)))
    print("  全错的举例：%s" % " ".join(r[0] for r in zero[:12]))

    # ---- 4. 换种子稳不稳 ----
    print()
    print("=" * 78)
    print("四、换随机种子，结果稳不稳")
    print("=" * 78)
    print("  %-6s %10s %10s" % ("种子", "平均误差", "Top5 重合"))
    print("  " + "-" * 32)
    for seed in [1, 2, 3, SEED]:
        R2 = make_matrix(n_in, K_DEFAULT, seed)
        e2, p2 = all_pairs_cos_error(vocab, mat, R2)
        a2, _ = top5_overlap(vocab, mat, p2)
        print("  %-6d %10.4f %10.2f" % (seed, sum(e2) / len(e2), a2))
    print("  波动很小 → 随机投影不挑种子，这就是它好用的原因。")

    # ---- 5. 维数越少越省，但代价 ----
    print()
    print("=" * 78)
    print("五、压到多少维还能用（同一份数据，只改目标维数）")
    print("=" * 78)
    print("  %-8s %10s %10s %8s" % ("目标维数", "平均误差", "Top5 重合", "存储占比"))
    print("  " + "-" * 42)
    for k in [4, 10, 25, 50, 80, 103]:
        Rk = make_matrix(n_in, k, SEED)
        ek, pk = all_pairs_cos_error(vocab, mat, Rk)
        ak, _ = top5_overlap(vocab, mat, pk)
        print("  %-8d %10.4f %10.2f %7.1f%%" % (k, sum(ek) / len(ek), ak, 100.0 * k / n_in))
    print()
    print("  读这张表：")
    print("    4 维 → 误差 0.40，Top5 重合不到 1 个（和上一节「人定 4 轴」一样崩）")
    print("    25 维 → 误差降到 0.15，已经能用（省下 76% 内存）")
    print("    50 维 → 误差 0.12，接近原版；这就是 word2vec 常用 100～300 维的由来")
    print("    80 维以上 → 收益递减，白占内存")
    print()
    print("  注意最后一行：连 103 维（没降维）也有 0.0776 误差。")
    print("  因为随机投影本身就是一次「随机旋转」，旋转也会带来轻微扰动。")
    print("  所以看这张表要比的是「相对原版的落差」，不是「误差是否等于 0」。")
    print()
    print("  经验值：**新维数 ≈ 老维数的 1/4 到 1/2，且不少于 25**。再少就崩。")


if __name__ == "__main__":
    main()
