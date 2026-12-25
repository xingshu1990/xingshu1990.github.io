# -*- coding: utf-8 -*-
"""
day20_cluster.py —— 第 20 课核心：层次聚类（凝聚式 / bottom-up）

一句话原理：
  一开始每条留言自己一堆（40 堆），
  每轮找「离得最近的两堆」合并成一堆，
  合到只剩 1 堆为止，全程 39 轮。
  中途任何一步停下来，就是我们要的分组结果。

运行：python day20_cluster.py
"""
from day20_data import build_matrix, distance

HERE_DASH = "-" * 74


# ---------- 1. 两堆之间的距离：平均连接（average linkage） ----------
def cluster_distance(ca, cb, dist):
    """
    ca、cb 是两堆的「成员编号列表」，比如 [3, 17, 22]。
    平均连接 = 把「A 堆每个成员」和「B 堆每个成员」的距离全算出来，取平均。

    为什么要平均，不取最近的那一对？
      取最近（single linkage）→ 一条留言就能把两堆粘起来，容易拉成一条长链（链式效应）
      取最远（complete linkage）→ 太保守，两堆都「全员像」才肯合并，容易碎成小堆
      取平均（average linkage）→ 折中，最常用
    """
    total = 0.0
    for i in ca:
        for j in cb:
            total += dist[i][j]
    return total / (len(ca) * len(cb))          # 除以「对数」，不是除以 2


# ---------- 2. 主流程：一路合并到只剩一堆 ----------
def agglomerate(dist, n, link="average"):
    """
    返回合并历史：[(轮次, 距离, 左堆成员, 右堆成员, 合并后成员), ...]
    共 n-1 条，因为 40 堆 → 1 堆需要合并 39 次。
    """
    clusters = [[i] for i in range(n)]           # 起手：每条自己一堆
    history = []
    step = 0

    while len(clusters) > 1:
        step += 1
        # ---- 找最近的两堆（双重循环，把所有组合看一遍）----
        best = None                              # (距离, 左下标, 右下标)
        for a in range(len(clusters)):
            for b in range(a + 1, len(clusters)):
                if link == "average":
                    d = cluster_distance(clusters[a], clusters[b], dist)
                elif link == "single":
                    d = min(dist[i][j] for i in clusters[a] for j in clusters[b])
                elif link == "complete":
                    d = max(dist[i][j] for i in clusters[a] for j in clusters[b])
                else:
                    raise ValueError("link 只能是 average / single / complete，收到：" + str(link))
                # 严格小于才替换 → 距离相同时保留「先遇到的那一对」，
                # 保证同样输入每次跑出同样结果（可复现，调试的前提）
                if best is None or d < best[0] - 1e-12:
                    best = (d, a, b)

        d, a, b = best
        left, right = clusters[a], clusters[b]
        merged = left + right                    # 合并：成员直接拼起来
        history.append((step, d, list(left), list(right), list(merged)))

        # ---- 从列表里删掉这两堆，把新堆塞回去 ----
        # 注意删除顺序：先删大的下标，否则删完 b 之后 a 的位置会往前挪
        for idx in sorted([a, b], reverse=True):
            clusters.pop(idx)
        clusters.append(merged)

    return history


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

    print("=" * 74)
    print("一、起手：40 堆，每堆 1 条")
    print("=" * 74)
    print("目标不是「一步到位分成几堆」，而是「把整个合并过程记下来」，")
    print("分几堆这件事，最后再挑。原因：没人事先知道该分几堆。")

    history = agglomerate(dist, n, link="average")

    print()
    print("=" * 74)
    print("二、前 12 轮合并（每一轮都是「当前最近的两堆」）")
    print("=" * 74)
    print("%-5s %-9s %-26s %-26s %s" % ("轮", "距离", "左堆", "右堆", "合并后大小"))
    print(HERE_DASH)
    for step, d, left, right, merged in history[:12]:
        ls = ",".join(nums[i] for i in left)
        rs = ",".join(nums[i] for i in right)
        print("%-5d %-9.4f %-26s %-26s %d" % (step, d, ls[:25], rs[:25], len(merged)))

    print()
    print("读这张表要注意一件事：第 1 轮距离 0.0000 —— 009 和 031 的留言一字不差，")
    print("所以它们「必须」先合并。第 2 轮 0.0500，第 3 轮 0.1665，")
    print("前三轮距离跳得很开，说明这三对是真的像；")
    print("从第 4 轮开始距离挤在 0.33~0.42 之间，区分度就模糊了。")

    print()
    print("=" * 74)
    print("三、后 8 轮合并（距离越来越接近 1.0，说明在硬凑）")
    print("=" * 74)
    print("%-5s %-9s %-30s %-30s %s" % ("轮", "距离", "左堆", "右堆", "合并后大小"))
    print(HERE_DASH)
    for step, d, left, right, merged in history[-8:]:
        print("%-5d %-9.4f %-30s %-30s %d" % (
            step, d, ",".join(nums[i] for i in left)[:29],
            ",".join(nums[i] for i in right)[:29], len(merged)))

    print()
    print("最后一轮距离 %.4f：把「几乎所有留言」和「孤零零的那条」硬合并。" % history[-1][1])
    print("这一轮没有任何信息量，但算法必须走完 —— 这就是「必须人工决定分几堆」的原因。")

    # ---------- 4. 在指定轮次「喊停」，看当时的分组 ----------
    def snapshot(stop_after):
        """重跑一遍，合到第 stop_after 轮就停，返回当前所有堆"""
        clusters = [[i] for i in range(n)]
        for step, d, left, right, merged in history:
            if step > stop_after:
                break
            for idx in [c for c in clusters if c == left or c == right]:
                clusters.remove(idx)
            clusters.append(merged)
        return clusters

    print()
    print("=" * 74)
    print("四、在第 34 轮喊停 → 剩下 6 堆，看看机器自己分出了什么")
    print("=" * 74)
    clusters = snapshot(34)
    clusters.sort(key=len, reverse=True)
    for k, cl in enumerate(clusters, 1):
        print()
        print("堆 %d（%d 条）：" % (k, len(cl)))
        for i in cl:
            print("   %s  %s" % (nums[i], "".join(docs[i])))

    print()
    print("=" * 74)
    print("五、在第 38 轮喊停 → 只剩 2 堆，机器的「二分法」")
    print("=" * 74)
    clusters = snapshot(38)
    clusters.sort(key=len, reverse=True)
    for k, cl in enumerate(clusters, 1):
        print()
        print("堆 %d（%d 条）：%s" % (k, len(cl), ",".join(nums[i] for i in cl)))
    print()
    print("两堆的大小是 %d 和 %d —— 差得非常悬殊。" % (len(clusters[0]), len(clusters[1])))
    print("小堆里是 019/010/033/036/015/013/024/020/027 —— 全是「水果·价格·好吃」那一类。")
    print("大堆是剩下 31 条，好评差评混在一起，什么都有。")
    print()
    print("为什么不是「好评 vs 差评」？")
    print("因为 TF-IDF 向量只认「词重不重要」，不认「词是夸还是骂」。")
    print("「价格」「水果」「好吃」这几个词只在那一小撮留言里反复出现，")
    print("它们互相之间像得厉害，就自己抱成了一团；剩下的留言没有这种「专属词」，")
    print("彼此都只有一两个词重合，于是全被扫进大堆。")
    print("聚类的第一驱动力是「用词」，不是「态度」。想按态度分，得回到第 18 课的监督学习。")


if __name__ == "__main__":
    main()
