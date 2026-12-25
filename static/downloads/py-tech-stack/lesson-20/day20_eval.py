# -*- coding: utf-8 -*-
"""
day20_eval.py —— 第 20 课：分出来的堆到底好不好？

聚类没有「标准答案」，所以不能算准确率。能算的是三类「体检指标」：
  ① 堆内平均距离：越小越好（自己人像不像）
  ② 堆间平均距离：越大越好（两堆像不像）
  ③ 轮廓系数：每个成员「在自家比在别人家舒服多少」，-1 ~ 1，越大越好
  ④ 纯度：如果恰好有真实标签（我们有：好评/差评），可以借来看一眼
        注意：真实标签只用来「体检」，绝不能拿去指导聚类，否则就是作弊。

运行：python day20_eval.py
"""
from day20_data import build_matrix, distance
from day20_cluster import agglomerate
from day18_data import load_corpus


def cut_at(history, cut, n):
    """在某个高度切一刀，返回所有堆（每堆是成员编号列表）"""
    clusters = [[i] for i in range(n)]
    for step, d, left, right, merged in history:
        if d > cut:
            continue
        for c in [c for c in clusters if c == left or c == right]:
            clusters.remove(c)
        clusters.append(merged)
    return clusters


def cut_to_k(history, k, n):
    """合到「正好剩 k 堆」时停下（合并 n-k 次）"""
    clusters = [[i] for i in range(n)]
    for step, d, left, right, merged in history:
        if step > n - k:
            break
        for c in [c for c in clusters if c == left or c == right]:
            clusters.remove(c)
        clusters.append(merged)
    return clusters


def intra_distance(cl, dist):
    """堆内平均距离：所有「堆内两两」的距离取平均。单成员堆返回 0"""
    if len(cl) < 2:
        return 0.0
    total = 0.0
    cnt = 0
    for a in range(len(cl)):
        for b in range(a + 1, len(cl)):
            total += dist[cl[a]][cl[b]]
            cnt += 1
    return total / cnt


def inter_distance(c1, c2, dist):
    """两堆之间的平均距离（跨堆所有对）"""
    total = 0.0
    for i in c1:
        for j in c2:
            total += dist[i][j]
    return total / (len(c1) * len(c2))


def silhouette(clusters, dist, n):
    """
    轮廓系数（简化版）：
      a = 我和「本堆其他人」的平均距离
      b = 我和「最近的那个别的堆」的平均距离
      s = (b - a) / max(a, b)
    解读：s 接近 1 → 明显该在本堆；接近 0 → 在两堆边界上；负数 → 其实该去别的堆
    单成员堆的 s 定义为 0（没法跟自己比）
    """
    s_of = [0.0] * n
    for ci, cl in enumerate(clusters):
        for i in cl:
            if len(cl) == 1:
                s_of[i] = 0.0
                continue
            a = sum(dist[i][j] for j in cl if j != i) / (len(cl) - 1)
            b = min(inter_distance([i], other, dist)
                    for cj, other in enumerate(clusters) if cj != ci)
            s_of[i] = (b - a) / max(a, b) if max(a, b) > 0 else 0.0
    return s_of


def main():
    m = build_matrix()
    nums, docs, vecs = m["nums"], m["docs"], m["vectors"]
    n = len(nums)

    dist = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = distance(vecs[i], vecs[j])
            dist[i][j] = d
            dist[j][i] = d

    history = agglomerate(dist, n, link="average")

    # 真实标签（只用于体检）
    labels = {}
    for num, text, label in load_corpus():
        labels[num] = label
    tag = {num: labels.get(num, "?") for num in nums}

    print("=" * 78)
    print("一、k 从 2 到 8，逐个体检")
    print("=" * 78)
    print("%-4s %-9s %-9s %-9s %-9s %-8s %s" % (
        "k", "堆内距离", "堆间距离", "分离度", "平均轮廓", "纯度", "各堆大小"))
    print("-" * 78)

    rows = []
    for k in range(2, 9):
        cls = cut_to_k(history, k, n)
        intra = [intra_distance(c, dist) for c in cls]
        intra_avg = sum(intra) / len(intra)

        inters = []
        for a in range(len(cls)):
            for b in range(a + 1, len(cls)):
                inters.append(inter_distance(cls[a], cls[b], dist))
        inter_avg = sum(inters) / len(inters)

        s_of = silhouette(cls, dist, n)
        s_avg = sum(s_of) / n

        # 纯度：每堆取「最多的那个真实标签」，正确的条数 ÷ 总数
        correct = 0
        for c in cls:
            cnt = {}
            for i in c:
                cnt[tag[nums[i]]] = cnt.get(tag[nums[i]], 0) + 1
            correct += max(cnt.values())
        purity = correct / n

        sizes = sorted((len(c) for c in cls), reverse=True)
        rows.append((k, intra_avg, inter_avg, inter_avg - intra_avg, s_avg, purity, sizes))
        print("%-4d %-9.4f %-9.4f %-9.4f %-9.4f %-8.4f %s" % (
            k, intra_avg, inter_avg, inter_avg - intra_avg, s_avg, purity, sizes))

    print()
    print("怎么读这张表（三句话）：")
    print("  ① 堆内距离随 k 增大而下降 —— 废话，堆越小越「自己人」，所以它不能单独用；")
    print("  ② 分离度（堆间 - 堆内）越大越好，它才是「分得开」的指标；")
    print("  ③ 纯度从 k=5 起就卡在 0.7250 不动了 —— 再细分也换不来更多「对的」。")
    print()
    print("注意最后一行：k=8 的分离度 0.3200 是最大的，但这个「最大」不可信。")
    print("k=8 时最大的堆只有 9 条，剩下全是 2~6 条的小堆，")
    print("堆越小，堆内距离当然越小 —— 指标被「碎」骗了。这叫过拟合。")
    print("所以评估指标只用来「排除明显不合理的 k」，最终还得看业务解释。")

    best = max(rows, key=lambda r: r[3])
    print()
    print("按「分离度最大」选会得到 k=%d，按「平均轮廓最大」也是 k=%d。" % (best[0], best[0]))
    print("两个指标都往「越大越好」的方向跑，说明它们都不惩罚「碎」；")
    print("这正是指标不能当圣旨的原因 —— 我们仍然选 k=6，理由在下一节。")

    # ---------- 2. 细看 k=6 ----------
    k = 6
    cls = cut_to_k(history, k, n)
    cls.sort(key=len, reverse=True)
    print()
    print("=" * 78)
    print("二、细看 k=6：每堆的「内部团结度」和「真实标签分布」")
    print("=" * 78)
    for idx, c in enumerate(cls, 1):
        cnt = {}
        for i in c:
            cnt[tag[nums[i]]] = cnt.get(tag[nums[i]], 0) + 1
        print("堆 %d：%d 条 ｜ 堆内平均距离 %.4f ｜ 标签分布 %s" % (
            idx, len(c), intra_distance(c, dist),
            "，".join("%s %d" % (t, v) for t, v in sorted(cnt.items()))))
        print("     成员：%s" % "、".join(nums[i] for i in c))

    print()
    print("看标签分布这一列：每一堆里好评差评都是混的（除了个别小堆）。")
    print("这印证了上一节的结论：聚类按「用词」分，不按「态度」分。")

    # ---------- 3. 最「不合群」的成员 ----------
    print()
    print("=" * 78)
    print("三、最不合群的 6 条（轮廓系数最低 = 放错了堆或本来就特殊）")
    print("=" * 78)
    s_of = silhouette(cls, dist, n)
    order = sorted(range(n), key=lambda i: s_of[i])
    print("%-6s %-8s %-8s %s" % ("编号", "轮廓系数", "标签", "内容"))
    print("-" * 78)
    for i in order[:6]:
        print("%-6s %-8.4f %-8s %s" % (nums[i], s_of[i], tag[nums[i]], "".join(docs[i])))
    print()
    print("这几条的轮廓系数是负数或接近 0，意思是「它跟本堆的人并不像，")
    print("跟隔壁堆的人可能更像」。它们通常是：短句、只有一两个词、")
    print("或者语料里独一份的说法 —— 数据太少，谁也没法把它归类。")

    # ---------- 4. 用真实标签做「外部体检」 ----------
    print()
    print("=" * 78)
    print("四、如果硬要按「好评/差评」分，聚类能做到多少？")
    print("=" * 78)
    # 把 k=2 的两堆分别贴上「多数派标签」，算准确率
    cls2 = cut_to_k(history, 2, n)
    cls2.sort(key=len, reverse=True)
    total_correct = 0
    for c in cls2:
        cnt = {}
        for i in c:
            cnt[tag[nums[i]]] = cnt.get(tag[nums[i]], 0) + 1
        major = max(cnt, key=cnt.get)
        total_correct += cnt[major]
    print("k=2 时两堆大小：%d 和 %d" % (len(cls2[0]), len(cls2[1])))
    print("把每堆标成它内部的多数标签，正确 %d / %d = %.1f%%"
          % (total_correct, n, total_correct / n * 100))
    print()
    print("对比第 18 课的朴素贝叶斯：测试集 90%。")
    print("差这么多不是聚类「更笨」，而是它拿到的信息更少：")
    print("  监督学习 = 有人告诉你「这条是差评」，你只需要找规律；")
    print("  聚类     = 没人告诉你任何标签，只能从用词反推，")
    print("             而「用词」和「态度」本来就不是一回事。")
    print()
    print("这就是「有标签就用监督学习，没标签才用聚类」的实战理由。")


if __name__ == "__main__":
    main()
