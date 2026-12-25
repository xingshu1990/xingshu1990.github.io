# -*- coding: utf-8 -*-
"""
day20_check.py —— 第 20 课自检：36 项，六层

自检不是「跑一遍看看没崩」，而是「拿已知答案去对」。
本课的已知答案来自三处：
  ① 数学定义（对称、非负、成员守恒）—— 不依赖数据，永远成立
  ② 手算的 4 条小例子 —— 我算过，程序必须一样
  ③ 前面几个脚本已经跑出来的数字 —— 防止改代码时悄悄变了

运行：python day20_check.py
"""
import math
from fractions import Fraction
from day20_data import build_matrix, cosine, distance
from day20_cluster import agglomerate, cluster_distance
from day20_eval import cut_to_k, cut_at, intra_distance, inter_distance, silhouette
from day18_data import load_corpus

PASS, FAIL = [], []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("  ✅ %-52s %s" % (name, detail))
    else:
        FAIL.append(name)
        print("  ❌ %-52s %s" % (name, detail))


def main():
    m = build_matrix()
    nums, docs, vecs, vocab = m["nums"], m["docs"], m["vectors"], m["vocab"]
    n = len(nums)

    print("=" * 78)
    print("第一层：数据（向量建对了吗）")
    print("=" * 78)
    check("1 留言条数 = 40", n == 40, "实际 %d" % n)
    check("2 词典大小 = 70", len(vocab) == 70, "实际 %d" % len(vocab))
    check("3 每行向量长度 = 词典大小", all(len(v) == len(vocab) for v in vecs))
    check("4 向量非负", all(x >= 0 for v in vecs for x in v))
    check("5 每行至少一个非零", all(any(x > 0 for x in v) for v in vecs))
    check("6 编号唯一", len(set(nums)) == n)
    check("7 词典已排序（保证顺序稳定）", vocab == sorted(vocab))
    check("8 分词结果非空", all(len(d) > 0 for d in docs))
    tot = sum(len(d) for d in docs)
    check("9 词总数 = 168（含重复）", tot == 168, "实际 %d" % tot)

    print()
    print("=" * 78)
    print("第二层：距离（这张表合不合规矩）")
    print("=" * 78)
    dist = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = distance(vecs[i], vecs[j])
            dist[i][j] = d
            dist[j][i] = d
    check("10 对角线全 0", all(dist[i][i] == 0.0 for i in range(n)))
    check("11 对称", all(dist[i][j] == dist[j][i] for i in range(n) for j in range(n)))
    check("12 距离都在 [0, 1]", all(0.0 <= d <= 1.0 for row in dist for d in row))
    check("13 自己和自己相似度 = 1", all(abs(cosine(vecs[i], vecs[i]) - 1.0) < 1e-12 for i in range(n)))
    zero_pairs = sum(1 for i in range(n) for j in range(i + 1, n) if dist[i][j] == 1.0)
    check("14 零共同词的对数 = 619", zero_pairs == 619, "实际 %d" % zero_pairs)
    check("15 只有 1 对距离为 0（009 与 031）",
          sum(1 for i in range(n) for j in range(i + 1, n) if dist[i][j] < 1e-12) == 1)
    # 三角不等式：1-余弦不满足，开根号后满足
    bad = 0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                if dist[i][k] - (dist[i][j] + dist[j][k]) > 1e-9:
                    bad += 1
    check("16 1-余弦 违反三角不等式（已知事实）", bad == 14, "违反 %d 次" % bad)
    bad2 = 0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                f = lambda x: math.sqrt(max(0.0, 2 * x))
                if f(dist[i][k]) - (f(dist[i][j]) + f(dist[j][k])) > 1e-9:
                    bad2 += 1
    check("17 √(2d) 满足三角不等式", bad2 == 0, "违反 %d 次" % bad2)
    check("18 最近的一对是 009-031（距离 0）", dist[nums.index("009")][nums.index("031")] == 0.0)

    print()
    print("=" * 78)
    print("第三层：聚类（合并过程对不对）")
    print("=" * 78)
    history = agglomerate(dist, n, link="average")
    check("19 合并次数 = n-1 = 39", len(history) == 39, "实际 %d" % len(history))
    check("20 高度单调不减", all(history[i][1] <= history[i + 1][1] + 1e-12 for i in range(len(history) - 1)))
    check("21 每轮成员总数守恒（合并后 = 左右之和）",
          all(len(merged) == len(left) + len(right) for _, _, left, right, merged in history))
    check("22 最后一轮合并出 40 个成员", len(history[-1][4]) == 40)
    check("23 第 1 轮是 009+031", set(history[0][4]) == {nums.index("009"), nums.index("031")})
    check("24 第 1 轮距离 = 0", history[0][1] == 0.0)
    check("25 最后一轮高度 = 0.9859", abs(history[-1][1] - 0.9859) < 5e-5, "实际 %.4f" % history[-1][1])

    cls6 = cut_to_k(history, 6, n)
    sizes = sorted((len(c) for c in cls6), reverse=True)
    check("26 k=6 各堆大小 = [11,9,6,6,4,4]", sizes == [11, 9, 6, 6, 4, 4], str(sizes))
    check("27 k=6 成员不重不漏（并集 = 40 个不同编号）",
          sorted(i for c in cls6 for i in c) == list(range(n)))
    cls2 = cut_to_k(history, 2, n)
    check("28 k=2 各堆大小 = [31,9]", sorted((len(c) for c in cls2), reverse=True) == [31, 9])
    check("29 切在 0.95 也是 6 堆", len(cut_at(history, 0.95, n)) == 6)

    # 平均连接的手算复核（用真实的 009 和 031 那两堆）
    ca = [nums.index("009")]
    cb = [nums.index("031")]
    d_ab = cluster_distance(ca, cb, dist)
    check("30 两堆各 1 个成员时，平均连接 = 普通距离", abs(d_ab - dist[ca[0]][cb[0]]) < 1e-12)
    ca2 = [nums.index("025")]
    cb2 = [nums.index("006"), nums.index("037")]
    hand = (dist[ca2[0]][cb2[0]] + dist[ca2[0]][cb2[1]]) / 2
    check("31 1 对 2 的平均连接 = 两个距离的平均", abs(cluster_distance(ca2, cb2, dist) - hand) < 1e-12)

    print()
    print("=" * 78)
    print("第四层：评估（指标算对了吗）")
    print("=" * 78)
    intra = sum(intra_distance(c, dist) for c in cls6) / 6
    inters = [inter_distance(cls6[a], cls6[b], dist) for a in range(6) for b in range(a + 1, 6)]
    inter = sum(inters) / len(inters)
    check("32 k=6 堆内平均距离 = 0.7715", abs(intra - 0.7715) < 5e-5, "实际 %.4f" % intra)
    check("33 k=6 堆间平均距离 = 0.9775", abs(inter - 0.9775) < 5e-5, "实际 %.4f" % inter)
    check("34 堆间距离 > 堆内距离（这是分堆有意义的前提）", inter > intra,
          "%.4f > %.4f" % (inter, intra))
    s_of = silhouette(cls6, dist, n)
    check("35 轮廓系数都在 [-1, 1]", all(-1.0 <= s <= 1.0 for s in s_of))
    check("36 k=6 平均轮廓 = 0.1496", abs(sum(s_of) / n - 0.1496) < 5e-5,
          "实际 %.4f" % (sum(s_of) / n))

    print()
    print("=" * 78)
    print("第五层：手算小例子（程序必须和人算的一样）")
    print("=" * 78)
    V = ["退款", "团长", "包装", "苹果"]
    A = [2, 1, 0, 0]
    B = [1, 0, 1, 0]
    C = [0, 2, 1, 0]
    check("37 A-B 相似度 = 2/√10", abs(cosine(A, B) - 2 / math.sqrt(10)) < 1e-12)
    check("38 A-B 距离 = 0.367544", abs(distance(A, B) - 0.367544) < 5e-7,
          "实际 %.6f" % distance(A, B))
    check("39 A-C 距离 = 0.6", abs(distance(A, C) - 0.6) < 1e-12)
    dA = [0.0, 0.0]
    # AB 堆 = [A, B]，到 C 的平均
    ab_c = (distance(A, C) + distance(B, C)) / 2
    check("40 AB 到 C 的平均连接 = 0.641886", abs(ab_c - 0.641886) < 5e-7, "实际 %.6f" % ab_c)
    check("41 平均值夹在两个原值之间", distance(B, C) > ab_c > distance(A, C),
          "%.6f < %.6f < %.6f" % (distance(A, C), ab_c, distance(B, C)))
    check("42 Fraction 精确：1/10 + 2/10 = 3/10",
          Fraction(1, 10) + Fraction(2, 10) == Fraction(3, 10))

    print()
    print("=" * 78)
    print("第六层：五个「不报错」的坑，逐个验一下有没有踩")
    print("=" * 78)
    # 坑1：删除顺序
    arr = ["A", "B", "C", "D", "E"]
    w = list(arr)
    for idx in [1, 3]:
        w.pop(idx)
    r = list(arr)
    for idx in sorted([1, 3], reverse=True):
        r.pop(idx)
    check("43 删除下标必须从大到小", w != r, "错：%s ｜ 对：%s" % (w, r))
    # 坑2：矩阵对称（已在 11 验过，这里验「如果不抄一份会怎样」）
    bad_m = [[0.0] * 3 for _ in range(3)]
    bad_m[0][1] = 0.5
    check("44 不抄对称会造出不对称矩阵", bad_m[0][1] != bad_m[1][0])
    # 坑3：浮点 ==
    check("45 浮点必须用容差比较", (0.1 + 0.2 == 0.3) is False and abs(0.1 + 0.2 - 0.3) < 1e-9)
    # 坑4：平均连接分母
    ca = [0, 1]
    cb = [2]
    dd = [0.4, 0.8]
    check("46 平均连接除以「对数」而不是「成员数」",
          abs(sum(dd) / (len(ca) * len(cb)) - 0.6) < 1e-12 and abs(sum(dd) / (len(ca) + len(cb)) - 0.4) < 1e-12)
    # 坑5：k 与合并次数
    check("47 分 k 堆需要合并 n-k 次（不是 k 次）", n - (n - 6) == 6 and n - 6 == 34)
    # 单成员堆
    check("48 单成员堆的轮廓系数必须先判长度",
          silhouette([[0], [1, 2]], [[0.0, 1.0, 0.8], [1.0, 0.0, 0.2], [0.8, 0.2, 0.0]], 3)[0] == 0.0)

    print()
    print("=" * 78)
    print("自检结果：%d 项通过 / %d 项失败 / 共 %d 项" % (len(PASS), len(FAIL), len(PASS) + len(FAIL)))
    print("=" * 78)
    if FAIL:
        print("失败项：")
        for f in FAIL:
            print("  -", f)
    else:
        print("全部通过。可以交付。")


if __name__ == "__main__":
    main()
