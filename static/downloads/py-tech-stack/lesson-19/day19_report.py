# -*- coding: utf-8 -*-
"""
day19_report.py —— 第 19 课：把结果写成一份「能直接发给团长」的报告
为什么要报告？因为分数只是数字，团长要的是「这周群里在吵什么、我该先解决什么」。
运行：python day19_report.py
产出：关键词报告.md
"""
import os
import time
from collections import Counter
from day19_data import load_sentences, token_total, vocab_of
from day19_graph import build_graph, graph_stats
from day19_textrank import textrank, rank
from day19_compare import tfidf_rank

HERE = os.path.dirname(os.path.abspath(__file__))
TOP_N = 15


def main():
    sents = load_sentences()
    docs = [t for _, t in sents]
    graph = build_graph(sents)
    st = graph_stats(graph)
    score, hist = textrank(graph, verbose=False)
    rank_tr = rank(score, TOP_N)
    rank_tf, df, idf, tf_all = tfidf_rank(docs, TOP_N)

    cnt = Counter()
    for t in docs:
        cnt.update(t)

    lines = []
    lines.append("# 团长留言·关键词报告（TextRank）\n")
    lines.append("生成时间：%s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
    lines.append("## 一、这份报告是怎么来的\n")
    lines.append("- 数据：`标注留言.csv` 里的 %d 条团长留言" % len(sents))
    lines.append("- 分词：第 18 课的 `tokenize18`（清洗 → 最大匹配 → 去停用词）")
    lines.append("- 词的总数（含重复）：%d 个；去重后 %d 个" % (token_total(sents), len(vocab_of(sents))))
    lines.append("- 建图：同一条留言里相隔 ≤5 个位置的词连一条边，边权 = 一起出现的次数")
    lines.append("- 图规模：节点 %d 个，边 %d 条，平均度 %.2f" % (st["nodes"], st["edges"], st["avg_degree"]))
    lines.append("- 迭代：d=0.85，跑 20 轮（第 1 轮最大变化 %.4f → 第 20 轮 %.6f）\n"
                 % (hist[0][1], hist[-1][1]))

    lines.append("## 二、关键词 Top %d\n" % TOP_N)
    lines.append("| 排名 | 词 | TextRank 分 | 出现次数 | 出现条数 | 邻居数（度） |")
    lines.append("|---|---|---|---|---|---|")
    for i, (w, s) in enumerate(rank_tr, 1):
        lines.append("| %d | %s | %.4f | %d | %d | %d |" % (i, w, s, cnt[w], df.get(w, 0), st["degree"][w]))

    lines.append("\n## 三、和 TF-IDF 榜对照（两张 Top10 里出现过的词，逐个看名次）\n")
    pos_tf = {w: i + 1 for i, (w, _) in enumerate(rank_tf)}
    pos_tr = {w: i + 1 for i, (w, _) in enumerate(rank_tr)}
    union = sorted(set(pos_tf) | set(pos_tr), key=lambda w: (pos_tr.get(w, 99), pos_tf.get(w, 99)))
    lines.append("| 词 | TF-IDF 名次 | TextRank 名次 | 落差 | 读法 |")
    lines.append("|---|---|---|---|---|")
    for w in union:
        a = pos_tf.get(w, "-")
        b = pos_tr.get(w, "-")
        if isinstance(a, int) and isinstance(b, int):
            gap = a - b
            note = "TR 更看重" if gap > 0 else ("TR 更看轻" if gap < 0 else "两榜一致")
            lines.append("| %s | %d | %d | %+d | %s |" % (w, a, b, gap, note))
        else:
            note = "只上 TextRank 榜" if a == "-" else "只上 TF-IDF 榜"
            lines.append("| %s | %s | %s | - | %s |" % (w, a, b, note))

    lines.append("\n## 四、结论（这部分才是给人看的）\n")
    top5 = [w for w, _ in rank_tr[:5]]
    share = 100 * sum(score[w] for w in top5) / sum(score.values())
    avg_share = 100 * 5 / len(score)
    lines.append("1. **本周群里最集中的话题是「%s」。**" % "、".join(top5))
    lines.append("   这 5 个词拿了 %.4f 分，占全部分数的 %.1f%%；"
                 % (sum(score[w] for w in top5), share))
    lines.append("   如果 70 个词平均分，5 个词只该拿 %.1f%%，"
                 "也就是说它们的存在感是平均水平的 %.1f 倍。" % (avg_share, share / avg_share))
    lines.append("2. **「退款」排第 1（%.4f 分，18 个邻居）**：说明它跟各种问题都连着——"
                 "坏果、压坏、缺货、没动静都能走到退款，这是最该先解决的流程问题。" % score["退款"])
    lines.append("3. **「团长」排第 2（%.4f 分，21 个邻居，全场最多）**：它几乎跟每条留言都有关，"
                 "但分数没拿第一，因为它的关系比较「散」（每条只出现 1 次）。" % score["团长"])
    lines.append("4. **垫底的词**：%s —— 分数低不是不重要，是它们只在小范围里出现，"
                 "不适合当「全局标签」。"
                 % "、".join("%s(%.3f)" % (w, s) for w, s in sorted(score.items(), key=lambda kv: kv[1])[:5]))

    lines.append("\n## 五、建议给本周打这 3 个标签\n")
    for i, w in enumerate(top5[:3], 1):
        lines.append("%d. `%s`（%.4f 分）" % (i, w, score[w]))

    md_path = os.path.join(HERE, "关键词报告.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("已写出：关键词报告.md（%d 行）" % len(lines))
    print()
    print("=" * 66)
    print("报告预览（前 30 行）")
    print("=" * 66)
    for ln in lines[:30]:
        print(ln)
    print("...")
    print()
    print("完整内容请用记事本打开 关键词报告.md")


if __name__ == "__main__":
    main()
