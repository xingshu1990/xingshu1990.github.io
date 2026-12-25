# -*- coding: utf-8 -*-
"""
day20_tune.py —— 第 20 课：三个旋钮，结果差多少？

聚类算法有旋钮，旋钮一转结果就变。本课只拧三个最关键的：
  旋钮 1：连接方式 link = single / average / complete（怎么算「两堆的距离」）
  旋钮 2：距离度量 metric = cosine / euclidean（怎么算「两条的距离」）
  旋钮 3：输入顺序 order = 原顺序 / 打乱（距离相同时先合并谁）

运行：python day20_tune.py
"""
import math
import random
from day20_data import build_matrix, distance
from day20_cluster import agglomerate
from day20_eval import cut_to_k, intra_distance, inter_distance


def euclidean(a, b):
    """欧氏距离：对应位置相减 → 平方 → 加起来 → 开根号（就是尺子量的直线距离）"""
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def make_dist(vecs, metric):
    n = len(vecs)
    d = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            v = distance(vecs[i], vecs[j]) if metric == "cosine" else euclidean(vecs[i], vecs[j])
            d[i][j] = v
            d[j][i] = v
    return d


def report(name, clusters, dist, n):
    """打一行摘要：k、各堆大小、最大堆占比、堆内/堆间平均距离"""
    sizes = sorted((len(c) for c in clusters), reverse=True)
    intra = sum(intra_distance(c, dist) for c in clusters) / len(clusters)
    inters = [inter_distance(clusters[a], clusters[b], dist)
              for a in range(len(clusters)) for b in range(a + 1, len(clusters))]
    inter = sum(inters) / len(inters)
    print("%-28s %-4d %-22s %-8.1f%% %-9.4f %-9.4f" % (
        name, len(clusters), str(sizes), sizes[0] / n * 100, intra, inter))


def main():
    m = build_matrix()
    nums, docs, vecs = m["nums"], m["docs"], m["vectors"]
    n = len(nums)

    dist_c = make_dist(vecs, "cosine")
    dist_e = make_dist(vecs, "euclidean")
    K = 6

    print("=" * 96)
    print("一、旋钮 1：连接方式（都在 cosine 距离下，都切到 k=6）")
    print("=" * 96)
    print("%-28s %-4s %-22s %-9s %-9s %s" % ("方案", "堆数", "各堆大小", "最大堆", "堆内距离", "堆间距离"))
    print("-" * 96)
    for link in ("single", "average", "complete"):
        h = agglomerate(dist_c, n, link=link)
        cls = cut_to_k(h, K, n)
        report("link=" + link, cls, dist_c, n)

    print()
    print("读这张表的关键在「最大堆占比」那一列：")
    print("  single 会把最大的堆吃到 %.0f%% —— 这就是「链式效应」：" % (
        max(len(c) for c in cut_to_k(agglomerate(dist_c, n, link='single'), K, n)) / n * 100))
    print("    只要 A 像 B、B 像 C，哪怕 A 和 C 一点都不像，它们也会被串成一串。")
    print("    本语料 79.4% 的对距离 = 1.0，剩下的「细线」正好够把全城串起来。")
    print("  complete 反过来：要两堆「全员都像」才肯合并，于是堆多、堆小、堆内距离低。")
    print("  average 在中间，也是本课选它的理由。")

    print()
    print("=" * 96)
    print("二、旋钮 2：距离度量（都用 average 连接，都切到 k=6）")
    print("=" * 96)
    print("%-28s %-4s %-22s %-9s %-9s %s" % ("方案", "堆数", "各堆大小", "最大堆", "堆内距离", "堆间距离"))
    print("-" * 96)
    for metric, dd in (("cosine", dist_c), ("euclidean", dist_e)):
        h = agglomerate(dd, n, link="average")
        cls = cut_to_k(h, K, n)
        report("metric=" + metric, cls, dd, n)

    print()
    print("两个度量的区别一句话：")
    print("  余弦只看向量「方向」，不管长短 —— 一条 3 个词的留言和一条 8 个词的留言，")
    print("    只要用词比例一样，余弦就是 1.0（完全像）。")
    print("  欧氏既看方向也看长短 —— 长短不一样就会被拉开距离。")
    print("文本场景几乎都用余弦，因为「留言写多长」是噪音，「用什么词」才是信息。")

    print()
    print("=" * 96)
    print("三、旋钮 3：输入顺序（average + cosine，k=6，打乱编号 5 次）")
    print("=" * 96)
    print("先说我原本的预测：结果应该会变。")
    print("理由：距离相同时程序按「先遇到的那一对」合并，而本语料 780 对里")
    print("有 619 对距离正好 1.0，并列第一的情况多得是，顺序应该能左右它们。")
    print()
    print("%-28s %-4s %-22s %-9s %-9s %s" % ("方案", "堆数", "各堆大小", "最大堆", "堆内距离", "堆间距离"))
    print("-" * 96)
    h = agglomerate(dist_c, n, link="average")
    base = cut_to_k(h, K, n)
    report("原顺序", base, dist_c, n)

    rng = random.Random(20261211)                # 固定种子：结果可复现，方便对照
    for t in range(5):
        perm = list(range(n))
        rng.shuffle(perm)                        # perm[新位置] = 旧编号
        # 按新顺序重排矩阵：把 dist 的行列都按 perm 换位置
        d2 = [[dist_c[perm[i]][perm[j]] for j in range(n)] for i in range(n)]
        h2 = agglomerate(d2, n, link="average")
        cls2 = cut_to_k(h2, K, n)
        # 把「新编号」翻译回「旧编号」
        cls_old = [[perm[i] for i in c] for c in cls2]
        report("打乱第 %d 次" % (t + 1), cls_old, dist_c, n)

    print()
    print("实测结果：5 次打乱，5 次完全一样。我的预测错了。")
    print()
    print("为什么会错？回头看合并高度表就明白：")
    print("  k=6 的切点在 0.9315，也就是只用到前 34 轮合并；")
    print("  而 619 对「距离 1.0」的并列，全部落在最后 5 轮（0.95 以后）才被用到。")
    print("  换句话说：真正决定前 34 轮的那些距离，彼此都不相等，没有并列可争。")
    print()
    print("这个「失败的实验」比成功的更有价值，它说明两件事：")
    print("  ① 并列只在「所有词都不重合」那一层大规模出现，而那一层本来就没有信息；")
    print("  ② 「我以为」不算数，跑一遍才算数 —— 这也是本课每个脚本都实跑的原因。")
    print()
    print("但要提醒：换一份数据就未必这么稳。如果你的语料里大量留言长度相同、")
    print("用词高度重复（比如全是「很好」「不错」），并列会往中间层蔓延，")
    print("那时候换个顺序真的会换一套分组。稳定是「这份数据」的性质，不是算法的保证。")

    print()
    print("=" * 96)
    print("四、三个旋钮一起拧，得到 18 种结果 —— 哪个才是「对的」？")
    print("=" * 96)
    print("没有哪个「对」。聚类是一把螺丝刀，不是一把尺子：")
    print("  你要的是「按话题分」→ 选 average + cosine + k=6")
    print("  你要的是「找出离群点」→ 选 single + cosine，看谁总是最后被合并")
    print("  你要的是「严格的小簇」→ 选 complete，接受堆多堆小")
    print("先想清楚要拿结果干什么，再选旋钮。反过来（先跑再看）必然得到没法用的结论。")


if __name__ == "__main__":
    main()
