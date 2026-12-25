# -*- coding: utf-8 -*-
"""
day19_graph.py —— 第 19 课第一步：把「词」连成一张「关系网」
思路：在同一条留言里，相隔不超过 window 个位置的词，就算「认识」，连一条边。
      认识的次数就是边的「厚度」（权重）。
运行：python day19_graph.py
"""
from collections import Counter
from day19_data import load_sentences

WINDOW = 5          # 窗口大小：左右各看 window 个位置


# ---------- 1. 建图 ----------
def build_graph(sents, window=WINDOW, directed=False):
    """
    返回 graph[词][邻居] = 一起出现的次数
    例：{'苹果': {'包装': 1, '压坏': 1}, '包装': {'苹果': 1}}
    """
    graph = {}
    for _, tokens in sents:
        n = len(tokens)
        for i in range(n):
            a = tokens[i]
            graph.setdefault(a, {})          # 先保证这个词在图里有一格（哪怕没邻居）
            for j in range(i + 1, min(i + 1 + window, n)):
                b = tokens[j]
                if b == a:                   # 同一个词不跟自己连（否则自己给自己投票）
                    continue
                graph.setdefault(b, {})
                graph[a][b] = graph[a].get(b, 0) + 1     # a 认识 b，记一次
                if not directed:
                    graph[b][a] = graph[b].get(a, 0) + 1 # 无向图：b 也认识 a
    return graph


# ---------- 2. 看图的长相 ----------
def graph_stats(graph):
    """节点数 / 边数 / 平均度 / 度最高的前几个"""
    nodes = len(graph)
    degree = {w: len(nb) for w, nb in graph.items()}
    edges = sum(degree.values()) // 2 if nodes else 0      # 无向图每条边被数了两次
    total_deg = sum(degree.values())
    avg = total_deg / nodes if nodes else 0.0
    return {"nodes": nodes, "edges": edges, "avg_degree": avg, "degree": degree}


def weight_total(graph):
    """所有边权加起来（无向图要除以 2）"""
    return sum(sum(nb.values()) for nb in graph.values()) // 2


def main():
    sents = load_sentences()
    graph = build_graph(sents)
    st = graph_stats(graph)

    print("=" * 62)
    print("一、这张网有多大")
    print("=" * 62)
    print("留言条数        ：%d" % len(sents))
    print("图里的词（节点） ：%d 个" % st["nodes"])
    print("连线（边）       ：%d 条" % st["edges"])
    print("边权总和         ：%d（= 一共有多少对词当过邻居）" % weight_total(graph))
    print("平均每个词认识   ：%.2f 个词" % st["avg_degree"])

    # ---------- 度数排行榜：谁认识的人最多 ----------
    print()
    print("=" * 62)
    print("二、谁认识的人最多（度 = 邻居个数，不是出现次数）")
    print("=" * 62)
    print("%-4s %-10s %6s %8s %s" % ("排名", "词", "度", "边权合计", "邻居"))
    print("-" * 62)
    top = sorted(st["degree"].items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    for i, (w, d) in enumerate(top, 1):
        nb = graph[w]
        nb_text = "、".join(sorted(nb, key=lambda x: (-nb[x], x))[:5])
        print("%-4d %-10s %6d %8d %s" % (i, w, d, sum(nb.values()), nb_text))

    # ---------- 孤立词：一个邻居都没有 ----------
    lonely = sorted([w for w, nb in graph.items() if not nb])
    print()
    print("=" * 62)
    print("三、一个邻居都没有的词（孤立点）")
    print("=" * 62)
    print("共 %d 个：%s" % (len(lonely), "、".join(lonely)))
    print("这些词只在自己那条留言里孤零零出现，没人跟它一起，TextRank 给不了它分。")

    # ---------- 拆一个词看它的邻居 ----------
    print()
    print("=" * 62)
    print("四、拆开看「退款」这个词的邻居（边上的数字 = 一起出现几次）")
    print("=" * 62)
    for w in ["退款", "苹果", "团长"]:
        nb = graph.get(w, {})
        pairs = sorted(nb.items(), key=lambda kv: (-kv[1], kv[0]))
        print("  %-4s 度=%-3d %s" % (w, len(nb), "，".join("%s(%d)" % (k, v) for k, v in pairs)))


if __name__ == "__main__":
    main()
