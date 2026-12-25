# -*- coding: utf-8 -*-
"""
day19_tune.py —— 第 19 课：三个旋钮，各拧一遍看看
旋钮 1：window（窗口）—— 多大范围内的词算「认识」
旋钮 2：d（阻尼系数）—— 一个词把多少分传出去
旋钮 3：max_iter（轮数）—— 算几轮
运行：python day19_tune.py
"""
from day19_data import load_sentences
from day19_graph import build_graph, graph_stats
from day19_textrank import textrank, rank


def top_words(score, n=5):
    return "、".join("%s(%.3f)" % (w, s) for w, s in rank(score, n))


def main():
    sents = load_sentences()

    # ---------- 旋钮 1：窗口 ----------
    print("=" * 76)
    print("一、旋钮 1：窗口 window（同一条留言里，隔几个位置以内算认识）")
    print("=" * 76)
    print("%-8s %6s %6s %8s   %s" % ("window", "节点", "边数", "平均度", "TextRank 前 5"))
    print("-" * 76)
    for w in (1, 2, 3, 5, 9, 99):
        g = build_graph(sents, window=w)
        st = graph_stats(g)
        sc, _ = textrank(g, verbose=False)
        print("%-8d %6d %6d %8.2f   %s" % (w, st["nodes"], st["edges"], st["avg_degree"], top_words(sc)))
    print()
    print("读法：")
    print("  window=1 → 只跟紧挨着的下一个词连边，图最稀（109 条边），第一名换成「新鲜」。")
    print("  window 越大 → 连边越多（109 → 183 → 220 → 236），排名逐渐稳定到 退款/团长。")
    print("  window=5 之后完全不变：本语料最长的一条留言只有 6 个词，")
    print("  所以 window≥5 就等于「这条留言里所有词两两相连」，再加大也没东西可加。")
    print("  这是 TextRank 的真实边界：窗口再大，也大不过一句话的长度。")

    # ---------- 旋钮 2：阻尼系数 ----------
    print()
    print("=" * 76)
    print("二、旋钮 2：阻尼系数 d（传出去的比例，剩下 1-d 是自己的保底）")
    print("=" * 76)
    g = build_graph(sents)
    print("%-6s %-8s %10s %10s   %s" % ("d", "保底分", "总分", "最低分", "TextRank 前 5"))
    print("-" * 76)
    for d in (0.5, 0.85, 0.95, 0.99):
        sc, hist = textrank(g, d=d, max_iter=200, verbose=False)
        print("%-6.2f %-8.2f %10.4f %10.4f   %s" % (d, 1 - d, sum(sc.values()), min(sc.values()), top_words(sc)))
    print()
    print("读法：")
    print("  总分恒等于 节点数（70）。d 只改「分怎么摊」，不改「一共多少分」。")
    print("  d 越大 → 保底分越小 → 分越集中在少数词身上（差距越大）。")
    print("  d=1 会出问题：没有保底分，图一旦不连通就有词永远 0 分（见 day19_errors.py）。")

    # ---------- 旋钮 3：轮数 ----------
    print()
    print("=" * 76)
    print("三、旋钮 3：算几轮才够（看「排名」和「分数」谁先稳住）")
    print("=" * 76)
    print("%-6s %-6s %-6s %-6s   %s" % ("轮数", "第1名", "第2名", "第3名", "第1名的分"))
    print("-" * 76)
    for it in (1, 2, 3, 5, 10, 20, 40):
        sc, _ = textrank(g, max_iter=it, tol=0, verbose=False)
        r = rank(sc, 3)
        print("%-6d %-6s %-6s %-6s   %.6f" % (it, r[0][0], r[1][0], r[2][0], r[0][1]))
    print()
    print("读法：")
    print("  第 1 轮前三名是 退款/团长/价格，第 2 轮团长一度反超，第 3 轮起名次就不再变了。")
    print("  名次 3 轮就稳，分数要到几十轮才稳——所以「取前几名」这种用途，20 轮完全够用。")


if __name__ == "__main__":
    main()
