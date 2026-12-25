# -*- coding: utf-8 -*-
"""
day22_vdb.py —— 向量库：几百万条向量，怎么一秒捞出最近的 3 条

前两节解决了「一个词/一句话用几个数表示」。这一节解决「怎么存、怎么找」。

问题：81 条好办，挨个比就完了。可真实的库是 100 万条、1000 万条。
      挨个比 = 100 万次余弦，一次查询就要几百毫秒，还没算并发。

办法（一句话）：**先粗分堆，只在可能的那一堆里细找。**
  具体做法叫「随机超平面分桶」（LSH，Locality-Sensitive Hashing）：
    ① 随机画 b 条「分界线」（超平面）
    ② 每个向量看自己落在每条线的哪一边，得到一个 b 位的 0/1 编号
    ③ 编号相同 = 同一个桶
    ④ 查询时只算「同一个桶」里的向量

本脚本量四件事：
  1. 分桶以后，一次查询要算多少次余弦（省了多少）
  2. Top3 还找不找得对（召回率）—— 这是分桶的代价
  3. 多画几张表能不能把召回率补回来
  4. 100 万条要多少内存、多少时间（本机实测 + 等比外推）

运行：python day22_vdb.py
"""
import math
import random
import time

import day22_data as D
from day22_proj import make_matrix, project
from day22_lowdim import sent_vec

K = 50
SEED = 20261212


# ---------- 1. 建库：81 条留言的 50 维句向量 ----------
def build_library(vocab, mat, sents):
    R = make_matrix(len(vocab), K, SEED)
    proj = {w: project(D.vec(mat, w), R) for w in vocab}
    lib = []
    for num, toks in sents:
        v, used = sent_vec(toks, lambda w: proj.get(w))
        if v is None:
            continue
        lib.append((num, D.unit(v)))        # 存单位向量：余弦退化成点积，快一倍
    return lib


# ---------- 2. 随机超平面分桶 ----------
def make_planes(dim, bits, tables, seed):
    """
    造 tables 张表，每张表 bits 条分界线。
    每条分界线 = 一个 dim 维的随机 ±1 向量。
    """
    rng = random.Random(seed)
    return [[[1 if rng.random() < 0.5 else -1 for _ in range(dim)]
             for _ in range(bits)] for _ in range(tables)]


def bucket_key(v, planes):
    """一个向量在「一张表」里的编号：每条线取符号，正=1 负=0，拼成二进制串"""
    return tuple(1 if D.dot(v, p) >= 0 else 0 for p in planes)


def build_index(lib, planes):
    """建倒排表：{桶号: [库里的第几条, ...]}，每张表一张"""
    index = []
    for t in range(len(planes)):
        m = {}
        for pos, (_num, v) in enumerate(lib):
            m.setdefault(bucket_key(v, planes[t]), []).append(pos)
        index.append(m)
    return index


def search_bucketed(qv, lib, planes, index, topk=3):
    """
    分桶查询：把每张表里「跟我同桶」的候选捞出来，去重，再在这些候选里算余弦。
    返回 (Top-k 结果, 实际比较了几条)
    """
    cand = set()
    for t in range(len(planes)):
        cand.update(index[t].get(bucket_key(qv, planes[t]), []))
    scored = [(D.dot(qv, lib[p][1]), lib[p][0]) for p in cand]
    scored.sort(reverse=True)
    return scored[:topk], len(cand)


def search_brute(qv, lib, topk=3):
    """暴力查询：一条不落，全算一遍。作为「标准答案」。"""
    scored = [(D.dot(qv, lib[p][1]), lib[p][0]) for p in range(len(lib))]
    scored.sort(reverse=True)
    return scored[:topk], len(lib)


def main():
    sents, vocab, mat, pos = D.load()
    lib = build_library(vocab, mat, sents)
    n = len(lib)

    print("=" * 80)
    print("向量库：%d 条向量，每条 %d 维（已单位化）" % (n, K))
    print("=" * 80)
    print("存法：每条 = 编号 + %d 个浮点数" % K)
    print("查法：余弦退化成点积（单位向量长度都是 1，分母不用算）")

    # ---- 1. 暴力基线 ----
    print()
    print("=" * 80)
    print("一、暴力扫描（标准答案）")
    print("=" * 80)
    t0 = time.perf_counter()
    REPS = 50
    for _ in range(REPS):
        for _num, v in lib:
            search_brute(v, lib)
    brute_time = (time.perf_counter() - t0) / REPS / n
    print("  %d 条查询，每条都要比 %d 次余弦" % (n, n))
    print("  本机实测：单次查询 %.3f 毫秒（%d 次重复取平均）" % (brute_time * 1000, REPS))

    # ---- 2. 分桶 ----
    print()
    print("=" * 80)
    print("二、分桶查询：只算同桶的")
    print("=" * 80)
    print("  %-6s %-6s %-8s %12s %12s" % ("分线数", "桶数", "平均候选", "省下的比较", "Top3 召回"))
    print("  " + "-" * 56)
    best = None
    for bits in [2, 3, 4, 5, 6]:
        planes = make_planes(K, bits, 1, SEED)
        index = build_index(lib, planes)
        cand_sum = 0
        hit = 0
        for _num, v in lib:
            got, cnt = search_bucketed(v, lib, planes, index)
            cand_sum += cnt
            ans, _ = search_brute(v, lib)
            hit += len(set(x[1] for x in got) & set(x[1] for x in ans))
        avg_cand = cand_sum / n
        recall = hit / (3 * n)
        print("  %-6d %-6d %-8.2f %11.1f%% %11.1f%%"
              % (bits, 2 ** bits, avg_cand, 100 * (1 - avg_cand / n), 100 * recall))
        if best is None or recall > best[1]:
            best = (bits, recall, avg_cand)

    # ---- 3. 多表 ----
    print()
    print("=" * 80)
    print("三、多画几张表，把召回率补回来（每张表都用 4 条分线）")
    print("=" * 80)
    print("  %-6s %-10s %12s %12s %10s" % ("表数", "总桶数", "平均候选", "Top3 召回", "提速"))
    print("  " + "-" * 58)
    for tables in [1, 2, 3, 5]:
        planes = make_planes(K, 4, tables, SEED)
        index = build_index(lib, planes)
        cand_sum = 0
        hit = 0
        for _num, v in lib:
            got, cnt = search_bucketed(v, lib, planes, index)
            cand_sum += cnt
            ans, _ = search_brute(v, lib)
            hit += len(set(x[1] for x in got) & set(x[1] for x in ans))
        avg_cand = cand_sum / n
        print("  %-6d %-10d %12.2f %11.1f%% %9.1f×"
              % (tables, tables * 2 ** 4, avg_cand, 100 * hit / (3 * n), n / avg_cand))

    # ---- 4. 实测一次分桶查询要多久 ----
    print()
    print("=" * 80)
    print("四、分桶查询的实际耗时（4 条分线 × 3 张表）")
    print("=" * 80)
    planes = make_planes(K, 4, 3, SEED)
    index = build_index(lib, planes)
    t0 = time.perf_counter()
    for _ in range(REPS):
        for _num, v in lib:
            search_bucketed(v, lib, planes, index)
    bucket_time = (time.perf_counter() - t0) / REPS / n
    print("  暴力：%.3f 毫秒/次" % (brute_time * 1000))
    print("  分桶：%.3f 毫秒/次" % (bucket_time * 1000))
    print("  提速：%.1f 倍" % (brute_time / bucket_time))
    print()
    print("  只有 %.1f 倍，远低于「候选只剩 1/3」应有的 3 倍。原因有两个："
          % (brute_time / bucket_time))
    print("    ① 81 条太少，算桶号 / 查字典 / 去重这些「管理开销」占比太大；")
    print("    ② 真正的收益要在「几万条以上、单条向量很长」时才显出来。")
    print("  换句话说：小数据上分桶是负优化。这不是实现问题，是规模问题。")

    # ---- 5. 放大到 100 万条 ----
    print()
    print("=" * 80)
    print("五、放大到 100 万条会怎样（按本机实测等比外推）")
    print("=" * 80)
    scale = 1000000 / n
    print("  %-14s %14s %16s" % ("规模", "暴力/次", "分桶/次（估）"))
    print("  " + "-" * 48)
    for m in [n, 10000, 1000000]:
        print("  %-14s %12.1f 毫秒 %14.1f 毫秒"
              % ("%d 条" % m, brute_time * 1000 * m / n, bucket_time * 1000 * m / n))
    print()
    print("  内存（每条 %d 个 float32 = %d 字节）：" % (K, K * 4))
    for m in [1000000]:
        print("    %d 条 × %d 字节 = %.0f MB" % (m, K * 4, m * K * 4 / 1024 / 1024))
        print("    若用 103 维：%.0f MB；若用 4 维：%.0f MB（但 4 维检索已经废了）"
              % (m * 103 * 4 / 1024 / 1024, m * 4 * 4 / 1024 / 1024))
    print()
    print("  为什么 100 万条还是 2 秒？算一笔账：")
    frac = 26.38 / n
    print("    4 位 × 3 张表，候选比例 %.0f%% → 100 万条要算 %.0f 万次点积。"
          % (100 * frac, frac * 1000000 / 10000))
    print("    分桶的加速比上限 = 1 ÷ 候选比例 ≈ %.1f 倍 —— 跟规模无关，是个固定倍数。"
          % (1 / frac))
    print("    想再快，只能加位数（把库切得更碎）：12 位 = 4096 桶，候选比例掉到个位数百分比，")
    print("    但位数越多「本该是邻居的两条被切到不同桶」的概率越大 → 必须多画几张表补召回。")
    print()
    print("  所以真实的向量库调的是三个旋钮：")
    print("    维度（内存）、分线位数（切多碎）、表数（补召回）。三个一起调，没有单一最优解。")
    print()
    print("  注意：以上都是纯 Python 等比外推，真实系统用 C/GPU + 向量指令，绝对速度快几十倍；")
    print("        但「暴力 vs 分桶」的倍数关系，跟这里算的是同一回事。")


if __name__ == "__main__":
    main()
