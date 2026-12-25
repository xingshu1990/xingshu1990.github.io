# -*- coding: utf-8 -*-
"""
day19_textrank.py —— 第 19 课核心：TextRank 迭代投票
一句话原理：
    一个词的分 = 0.15 的保底分 + 0.85 × 「所有邻居分给我的票」
    票怎么分？邻居把它自己的分，按边权比例分给它的所有邻居。
    反复算 20 轮，分数就不再变了（收敛）。
运行：python day19_textrank.py
"""
from day19_data import load_sentences
from day19_graph import build_graph, graph_stats

D = 0.85            # 阻尼系数：把 85% 的分传出去，留 15% 的保底
MAX_ITER = 20
TOL = 1e-9


# ---------- 1. 迭代 ----------
def textrank(graph, d=D, max_iter=MAX_ITER, tol=TOL, verbose=True):
    """
    返回 (最终分数 dict, 每轮记录 list)
    每轮记录：(轮次, 最大变化量, 当前第一名, 第一名分数)
    """
    score = {w: 1.0 for w in graph}          # 起手每人 1 分，人人平等
    history = []

    for it in range(1, max_iter + 1):
        new_score = {}
        for w in graph:
            votes = 0.0
            for nb, weight in graph[w].items():          # 谁连着我
                total = sum(graph[nb].values())          # 它一共认识多少（分母）
                if total == 0:                           # 防御：孤立点
                    continue
                votes += weight / total * score[nb]      # 它按比例分我一份
            new_score[w] = (1 - d) + d * votes           # 保底 + 传过来的

        delta = max(abs(new_score[w] - score[w]) for w in graph)
        score = new_score
        best = max(score.items(), key=lambda kv: (kv[1], kv[0]))
        history.append((it, delta, best[0], best[1]))

        if verbose:
            print("第 %2d 轮   最大变化 %.10f   当前第一：%-4s %.6f" % (it, delta, best[0], best[1]))
        if delta < tol:                                  # 已经不动了，提前收工
            if verbose:
                print("→ 第 %d 轮后收敛（变化量 < %.0e），停止" % (it, tol))
            break
    return score, history


# ---------- 2. 排序取前 N ----------
def rank(score, top_n=15):
    return sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]


def main():
    sents = load_sentences()
    graph = build_graph(sents)
    st = graph_stats(graph)

    print("=" * 70)
    print("一、先看图和参数")
    print("=" * 70)
    print("节点 %d 个，边 %d 条，平均度 %.2f" % (st["nodes"], st["edges"], st["avg_degree"]))
    print("阻尼系数 d = %.2f（传出去 85%%，自己留 15%%）" % D)
    print("起手分数：每个词都是 1.0 分（总共 %d 分）" % st["nodes"])
    print()

    print("=" * 70)
    print("二、一轮一轮地算，看分数怎么稳下来")
    print("=" * 70)
    score, history = textrank(graph)

    print()
    print("=" * 70)
    print("三、最终排名（前 15）")
    print("=" * 70)
    print("%-4s %-10s %10s %6s %8s" % ("排名", "词", "TextRank 分", "度", "边权合计"))
    print("-" * 46)
    for i, (w, s) in enumerate(rank(score, 15), 1):
        print("%-4d %-10s %10.6f %6d %8d" % (i, w, s, st["degree"][w], sum(graph[w].values())))

    print()
    print("=" * 70)
    print("四、分数的两个硬性质（用真实数字验证）")
    print("=" * 70)
    total = sum(score.values())
    print("1）所有词的总分 ≈ 节点数 × 1.0？")
    print("   实际总分 = %.6f，节点数 = %d，差 %.6f" % (total, st["nodes"], abs(total - st["nodes"])))
    print("   为什么？每轮总分 = 70×0.15 + 0.85×（传过来的总分）= 10.5 + 0.85×总分，")
    print("   稳定时 总分 = 10.5 ÷ (1-0.85) = 70。这不是巧合，是数学保证。")
    print()
    lo = min(score.values())
    print("2）最低分是多少？ %.6f（词：%s）" % (lo, min(score.items(), key=lambda kv: kv[1])[0]))
    print("   理论上最低就是 1-d = 0.15（一个邻居都不给票），实际比它高，因为人人都有邻居。")
    print()
    print("3）第 1 名和第 2 名差多少？")
    r = rank(score, 3)
    print("   %s %.6f  vs  %s %.6f  差 %.6f" % (r[0][0], r[0][1], r[1][0], r[1][1], r[0][1] - r[1][1]))
    print("   差距很小是正常的：TextRank 只比「结构」，不比「词义」。")

    print()
    print("=" * 70)
    print("五、最后 5 名（垫底的词）")
    print("=" * 70)
    last = sorted(score.items(), key=lambda kv: (kv[1], kv[0]))[:5]
    for w, s in last:
        print("  %-10s %.6f   度=%d" % (w, s, st["degree"][w]))


if __name__ == "__main__":
    main()
