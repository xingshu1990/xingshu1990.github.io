# -*- coding: utf-8 -*-
"""
day20_distance.py —— 第 20 课第一段：把 40 条留言两两量一遍「有多远」

为什么要单独一步？
聚类算法每走一步都要问同一个问题：「现在哪两堆离得最近？」
要回答它，手里必须先有一张「谁离谁多远」的完整表。
40 条留言 = 780 对（40×39÷2），这个数字人算不出来，必须让电脑算。

运行：python day20_distance.py
"""
import math
from day20_data import build_matrix, cosine, distance

HERE_DASH = "-" * 70


def main():
    m = build_matrix()
    nums, docs, vecs = m["nums"], m["docs"], m["vectors"]
    n = len(nums)

    print("=" * 70)
    print("一、先把「距离表」建出来")
    print("=" * 70)
    print("条数 n = %d" % n)
    print("两两组合的对数 = n×(n-1)÷2 = %d×%d÷2 = %d" % (n, n - 1, n * (n - 1) // 2))
    print("为什么不是 n×n = %d？" % (n * n))
    print("  ① 「自己和自己」不用算（永远是 0，白算 40 格）")
    print("  ② 「A 和 B」与「B 和 A」是同一件事（对称，白算一半）")

    # dist[i][j]：第 i 条与第 j 条的距离。对角线填 0.0
    dist = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = distance(vecs[i], vecs[j])
            dist[i][j] = d
            dist[j][i] = d                       # 对称：抄一份，省一半计算

    print()
    print("距离矩阵形状：%d 行 × %d 列 = %d 个格子" % (n, n, n * n))
    print("其中真正算过的格子：%d 个（其余是 0 和抄过来的）" % (n * (n - 1) // 2))

    # ---------- 对称性与对角线自检 ----------
    ok_sym = all(abs(dist[i][j] - dist[j][i]) < 1e-12 for i in range(n) for j in range(n))
    ok_diag = all(dist[i][i] == 0.0 for i in range(n))
    print()
    print("自检 ① 对称：dist[i][j] == dist[j][i] → %s" % ok_sym)
    print("自检 ② 对角线全 0：dist[i][i] == 0 → %s" % ok_diag)

    # ---------- 找最近 / 最远 ----------
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            pairs.append((dist[i][j], i, j))
    pairs.sort()

    print()
    print("=" * 70)
    print("二、最近的 8 对（距离小 = 说得像）")
    print("=" * 70)
    print("%-8s %-8s %-8s  %s" % ("距离", "相似度", "编号对", "内容"))
    print(HERE_DASH)
    for d, i, j in pairs[:8]:
        print("%-8.4f %-8.4f %s-%s  %s ｜ %s" % (
            d, 1 - d, nums[i], nums[j],
            "".join(docs[i])[:14], "".join(docs[j])[:14]))

    print()
    print("=" * 70)
    print("三、最远的 5 对（距离 = 1.0 表示一个共同词都没有）")
    print("=" * 70)
    print("%-8s %-8s %-8s  %s" % ("距离", "相似度", "编号对", "内容"))
    print(HERE_DASH)
    for d, i, j in pairs[-5:]:
        print("%-8.4f %-8.4f %s-%s  %s ｜ %s" % (
            d, 1 - d, nums[i], nums[j],
            "".join(docs[i])[:14], "".join(docs[j])[:14]))

    # ---------- 距离分布：这张表长什么样 ----------
    print()
    print("=" * 70)
    print("四、距离分布：这张表到底有多「稀疏」")
    print("=" * 70)
    buckets = {"0.0（完全一样）": 0, "0.0~0.2（很近）": 0, "0.2~0.5（有点近）": 0,
               "0.5~0.8（不太像）": 0, "0.8~1.0（几乎无关）": 0, "1.0（零共同词）": 0}
    for d, _, _ in pairs:
        if d == 0.0:
            buckets["0.0（完全一样）"] += 1
        elif d < 0.2:
            buckets["0.0~0.2（很近）"] += 1
        elif d < 0.5:
            buckets["0.2~0.5（有点近）"] += 1
        elif d < 0.8:
            buckets["0.5~0.8（不太像）"] += 1
        elif d < 1.0:
            buckets["0.8~1.0（几乎无关）"] += 1
        else:
            buckets["1.0（零共同词）"] += 1

    for name, cnt in buckets.items():
        bar = "█" * int(cnt / 2)
        print("%-18s %4d 对  %s" % (name, cnt, bar))
    zero = buckets["1.0（零共同词）"]
    print()
    print("有 %d 对（占 %.1f%%）距离正好 1.0 —— 它们之间没有任何共同词。" % (zero, zero / len(pairs) * 100))
    print("这不是巧合：40 条留言只用了 70 个词，平均一条 4.2 个词，")
    print("两条 4 词的留言想撞上同一个词，本来就不容易。")
    print()
    print("这件事对聚类的影响很关键：")
    print("  绝大多数对「一样远」，算法在它们之间挑不出谁更近，")
    print("  于是「先合并谁」几乎由编号顺序决定 —— 这是本课最大的坑，后面细讲。")

    # ---------- 三角不等式：距离该守的规矩 ----------
    print()
    print("=" * 70)
    print("五、距离该守的三条规矩，逐条验一遍")
    print("=" * 70)
    print("① 非负：任何两条的距离 ≥ 0")
    ok1 = all(d >= -1e-12 for d, _, _ in pairs)
    print("   → %s（最小值 %.6f）" % (ok1, min(d for d, _, _ in pairs)))

    print("② 同一：自己和自己距离 = 0，且只有自己才是 0")
    same_pairs = [(i, j) for d, i, j in pairs if d < 1e-12]
    print("   → 不同的两条之间距离为 0 的有 %d 对" % len(same_pairs))

    print("③ 三角不等式：A 到 C 的距离 ≤ A 到 B + B 到 C（绕路不会更近）")
    bad = 0
    worst = 0.0
    worst_trio = None
    for i in range(n):
        for j in range(n):
            for k in range(n):
                over = dist[i][k] - (dist[i][j] + dist[j][k])
                if over > 1e-9:
                    bad += 1
                    if over > worst:
                        worst, worst_trio = over, (i, j, k)
    print("   → 违反次数 %d 次" % bad)
    print("   → 最大超出量 %.6f（不是浮点误差，是真的违反了）" % worst)
    if worst_trio:
        i, j, k = worst_trio
        print("   → 最严重的一组：%s → %s 距离 %.4f，绕道 %s 要 %.4f + %.4f = %.4f"
              % (nums[i], nums[k], dist[i][k], nums[j],
                 dist[i][j], dist[j][k], dist[i][j] + dist[j][k]))
    print()
    print("这条没过，说明「1 - 余弦」不是严格的「距离」，只是「不像的程度」。")
    print("想让它变成严格距离，得开个根号：d = √(2 × (1 - 余弦))。验一下：")
    bad2 = 0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                a = math.sqrt(max(0.0, 2 * (1 - (1 - dist[i][j]))))
                b = math.sqrt(max(0.0, 2 * (1 - (1 - dist[j][k]))))
                c = math.sqrt(max(0.0, 2 * (1 - (1 - dist[i][k]))))
                if c - (a + b) > 1e-9:
                    bad2 += 1
    print("   → 开根号后违反次数 %d 次" % bad2)
    print()
    print("结论：这张表用来「找最近的」完全够用（聚类只用比较大小，不用相加），")
    print("所以本课继续用 1 - 余弦；只有需要把距离相加的场景（比如找最短路径）")
    print("才必须换成开根号那一版。这是「够用就行」和「数学严格」的区别。")


if __name__ == "__main__":
    main()
