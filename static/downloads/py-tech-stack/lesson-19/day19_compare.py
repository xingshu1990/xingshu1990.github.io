# -*- coding: utf-8 -*-
"""
day19_compare.py —— 第 19 课：两张榜并排放
TF-IDF 榜：只看「这个词自己稀不稀罕、出现几次」
TextRank 榜：只看「这个词跟谁混在一起」
同一批 40 条留言，两张榜必然不一样——不一样的地方就是知识点。
运行：python day19_compare.py
"""
from collections import Counter
from day19_data import load_sentences, vocab_of
from day19_graph import build_graph, graph_stats
from day19_textrank import textrank, rank
from day17_data import doc_freq, compute_idf
from day17_tfidf import compute_tf, compute_tfidf

TOP_N = 12


def tfidf_rank(docs, top_n=TOP_N):
    """把第 17 课那套算法原样搬过来：逐条算 TF×IDF，再把 40 条的分数加起来"""
    df = doc_freq(docs)
    idf = compute_idf(df, len(docs))
    total = Counter()
    for tokens in docs:
        for w, s in compute_tfidf(compute_tf(tokens), idf).items():
            total[w] += s
    return total.most_common(top_n), df, idf, total


def main():
    sents = load_sentences()
    docs = [t for _, t in sents]
    graph = build_graph(sents)
    st = graph_stats(graph)
    score, _ = textrank(graph, verbose=False)

    rank_tr = rank(score, TOP_N)
    rank_tf, df, idf, tf_all = tfidf_rank(docs)

    print("=" * 72)
    print("一、两张榜并排（左：TF-IDF   右：TextRank）")
    print("=" * 72)
    print("%-4s %-24s %-24s" % ("名次", "TF-IDF 榜", "TextRank 榜"))
    print("-" * 60)
    for i in range(TOP_N):
        a = "%s（%.4f）" % rank_tf[i]
        b = "%s（%.4f）" % rank_tr[i]
        print("%-4d %-24s %-24s" % (i + 1, a, b))

    # ---------- 重合率 ----------
    set_tf = set(w for w, _ in rank_tf)
    set_tr = set(w for w, _ in rank_tr)
    inter = set_tf & set_tr
    print()
    print("=" * 72)
    print("二、两张榜重合几个词")
    print("=" * 72)
    print("Top%d 交集：%d 个（%.0f%%）" % (TOP_N, len(inter), 100 * len(inter) / TOP_N))
    print("共同上榜：%s" % "、".join(sorted(inter)))
    print("只有 TF-IDF 有：%s" % "、".join(sorted(set_tf - set_tr)))
    print("只有 TextRank 有：%s" % "、".join(sorted(set_tr - set_tf)))

    # ---------- 名次落差最大的词 ----------
    pos_tf = {w: i + 1 for i, (w, _) in enumerate(rank_tf)}
    pos_tr = {w: i + 1 for i, (w, _) in enumerate(rank_tr)}
    moves = []
    for w in inter:
        moves.append((pos_tf[w] - pos_tr[w], w, pos_tf[w], pos_tr[w]))
    moves.sort(key=lambda x: (-abs(x[0]), x[1]))
    print()
    print("=" * 72)
    print("三、名次落差最大的词（正数 = TextRank 更看重它）")
    print("=" * 72)
    print("%-8s %10s %10s %8s" % ("词", "TF-IDF 名次", "TR 名次", "落差"))
    print("-" * 40)
    for gap, w, a, b in moves[:6]:
        print("%-8s %10d %10d %+8d" % (w, a, b, gap))

    # ---------- 逐词对照：次数 / df / 度 ----------
    print()
    print("=" * 72)
    print("四、同一个词，两套指标各看什么")
    print("=" * 72)
    print("%-8s %6s %5s %6s %6s %10s %10s" % ("词", "次数", "df", "IDF", "度", "TF-IDF分", "TR分"))
    print("-" * 60)
    cnt = Counter()
    for t in docs:
        cnt.update(t)
    for w in ["退款", "团长", "价格", "包装", "太差", "差评", "黄了", "到账"]:
        if w not in score:
            continue
        print("%-8s %6d %5d %6.3f %6d %10.4f %10.6f" % (
            w, cnt[w], df.get(w, 0), idf.get(w, 0), st["degree"][w],
            tf_all.get(w, 0.0), score[w]))

    # ---------- 结论 ----------
    print()
    print("=" * 72)
    print("五、为什么两张榜不一样（看上面那 8 行就懂了）")
    print("=" * 72)
    print("· 「差评」次数少、df 小 → IDF 很高 → TF-IDF 榜上有名；但它只跟 2 个词连过 → TR 分垫底。")
    print("· 「团长」度数 21，是全场认识人最多的词，可 TR 只排第 2：")
    print("  因为投票不是「一人一票」，而是按边权比例分；退款那边每次都是强关系（苹果/包装/压坏 各 2-3 次）。")
    print("· 一句话记住：TF-IDF 问「这个词本身稀不稀罕」，TextRank 问「这个词的朋友圈硬不硬」。")


if __name__ == "__main__":
    main()
