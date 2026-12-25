# -*- coding: utf-8 -*-
"""
day20_dendro.py —— 第 20 课：把合并过程画成「树状图」，并找出「在哪一刀切」

树状图（dendrogram）是层次聚类的标准产物：
  叶子在最下面（每条留言），往上长，两条线汇合的高度 = 它们合并时的距离。
  横着切一刀，切到几根竖线，就是分成几堆。

运行：python day20_dendro.py
"""
from day20_data import build_matrix, distance
from day20_cluster import agglomerate


def build_tree(history):
    """
    把「合并历史」还原成一棵树。
    history 每条是 (step, 距离, 左成员, 右成员, 合并成员)，
    我们从最后一条往回走：最后合并的那两堆就是根节点的左右孩子。
    """
    # 先给每个叶子一个节点
    nodes = {i: {"leaf": i, "members": [i], "height": 0.0, "left": None, "right": None}
             for i in range(40)}

    for step, d, left, right, merged in history:
        key = min(merged)                     # 用「最小成员编号」当这堆的唯一标识
        nodes[key] = {
            "leaf": None,
            "members": merged,
            "height": d,
            "left": nodes[min(left)],
            "right": nodes[min(right)],
        }
    # 根 = 最后一步合并出来的那堆
    root_key = min(history[-1][4])
    return nodes[root_key]


def render(node, nums, docs, prefix="", is_last=True, max_leaf_len=16):
    """
    递归打印一棵横躺的树。
    用「├─」和「└─」拼出层次，prefix 负责把上面几层的竖线带下来。
    """
    label = ""
    if node["leaf"] is not None:
        i = node["leaf"]
        label = "%s %s" % (nums[i], "".join(docs[i])[:max_leaf_len])
    else:
        label = "【%d 条 / 高 %.4f】" % (len(node["members"]), node["height"])

    if node["leaf"] is not None:
        print(prefix + ("└─ " if is_last else "├─ ") + label)
        return

    print(prefix + ("└─ " if is_last else "├─ ") + label)
    child_prefix = prefix + ("   " if is_last else "│  ")
    render(node["left"], nums, docs, child_prefix, False, max_leaf_len)
    render(node["right"], nums, docs, child_prefix, True, max_leaf_len)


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

    print("=" * 74)
    print("一、合并高度表：每轮「往上长多高」")
    print("=" * 74)
    print("把 39 轮的距离按顺序排开，就得到树的所有「分叉高度」。")
    print()
    print("%-5s %-9s %-9s %s" % ("轮", "高度", "比上轮高", "说明"))
    print("-" * 74)
    for step, d, left, right, merged in history:
        prev = history[step - 2][1] if step >= 2 else 0.0
        jump = d - prev
        note = ""
        if step <= 3:
            note = "几乎一样，必合并"
        elif jump > 0.25:
            note = "★ 大跳变，这里像是分界线"
        print("%-5d %-9.4f %-9.4f %s" % (step, d, jump, note))

    print()
    print("=" * 74)
    print("二、找「最大跳变」：数据自己告诉我们该切几刀")
    print("=" * 74)
    gaps = []
    for step, d, left, right, merged in history:
        prev = history[step - 2][1] if step >= 2 else 0.0
        gaps.append((d - prev, step, d))
    gaps.sort(reverse=True)
    print("跳变最大的 5 处：")
    print("%-9s %-6s %-9s %s" % ("跳变量", "轮次", "该轮高度", "切在这里 = 分几堆"))
    print("-" * 74)
    for g, step, d in gaps[:5]:
        print("%-9.4f %-6d %-9.4f %d 堆" % (g, step, d, n - step))

    print()
    print("看到这个结果，先别高兴。跳变最大的一处在第 4 轮，")
    print("按它切下去剩 %d 堆 —— 这个答案毫无用处，等于「几乎没分组」。" % (n - 4))
    print()
    print("为什么跳变法在这里失效？两个原因：")
    print("  ① 79.4% 的对距离都是 1.0，高度曲线从第 20 轮起就挤在 0.72~0.99 之间，")
    print("     每轮只涨 0.002~0.03，根本没有「肘部」可找；")
    print("  ② 跳变最大的地方在「最早」，说明数据里只有 3 对「真像」，")
    print("     剩下的全是「勉强像」，不存在天然的断层。")
    print()
    print("所以本课不用跳变法。我们改用「业务含义法」：")
    print("  在高度 0.95 切一刀得到 6 堆（下面第四节会验证），")
    print("  每一堆都能用一句人话说清是什么话题 —— 那就定 6 堆。")
    print("  这是聚类和分类最大的区别：分类有标准答案，聚类只有「合理解释」。")

    # ---------- 3. 画局部树：只画 12 条，否则屏幕装不下 ----------
    print()
    print("=" * 74)
    print("三、局部树状图（只画前 12 轮涉及的留言，40 条全画会刷屏）")
    print("=" * 74)
    root = build_tree(history)
    # 从根往下走，找到「成员数 ≤ 14」的最大子树，就画它
    node = root
    while node["leaf"] is None:
        bigger = node["left"] if len(node["left"]["members"]) >= len(node["right"]["members"]) else node["right"]
        if len(bigger["members"]) > 14:
            node = bigger
        else:
            break
    print("（这是 %d 条留言组成的那一支，根高度 %.4f）" % (len(node["members"]), node["height"]))
    print()
    render(node, nums, docs)

    print()
    print("怎么读这棵树：")
    print("  ① 从下往上看：两条线第一次汇合的位置越低，说明它们越像（汇合高度 = 合并距离）")
    print("  ② 从上往下切：在某个高度横切一刀，切断几根竖线就是几堆")
    print("  ③ 汇合得特别高的那一支，说明它是「被硬塞进来」的，不要强行解释")

    # ---------- 4. 同一个高度切一刀，验证「切几刀 = 分几堆」 ----------
    print()
    print("=" * 74)
    print("四、验证：在高度 0.9 横切一刀，应该剩几堆？")
    print("=" * 74)
    cut = 0.9
    kept = [h for h in history if h[1] > cut]
    print("高度 > %.1f 的合并有 %d 次，说明这一刀切断了 %d 根竖线 → 剩 %d 堆"
          % (cut, len(kept), len(kept), len(kept) + 1))
    print("（树里有 n 个叶子，合并 n-1 次；把高于 cut 的合并全部「不执行」，")
    print("  剩下的堆数 = 未执行的合并次数 + 1）")
    print()
    for cut in (0.3, 0.5, 0.7, 0.9, 0.95, 0.99):
        k = len([h for h in history if h[1] > cut]) + 1
        sizes = []
        clusters = [[i] for i in range(n)]
        for step, d, left, right, merged in history:
            if d > cut:
                continue
            for c in [c for c in clusters if c == left or c == right]:
                clusters.remove(c)
            clusters.append(merged)
        sizes = sorted((len(c) for c in clusters), reverse=True)
        print("切在 %.2f → %2d 堆，各堆大小：%s" % (cut, k, sizes))


if __name__ == "__main__":
    main()
