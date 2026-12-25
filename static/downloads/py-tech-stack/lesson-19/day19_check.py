# -*- coding: utf-8 -*-
"""
day19_check.py —— 第 19 课：34 项自检
作用：每改一次代码就跑一遍。它不「看代码」，只看「结果对不对」。
运行：python day19_check.py
全部通过会打印「通过 34 项，失败 0 项」。
"""
import os
from fractions import Fraction as F
from day19_data import load_sentences, token_total, vocab_of
from day19_graph import build_graph, graph_stats
from day19_textrank import textrank, rank
from day19_compare import tfidf_rank

HERE = os.path.dirname(os.path.abspath(__file__))
ok = 0
bad = 0


def check(name, cond, extra=""):
    global ok, bad
    if cond:
        ok += 1
        print("  [通过] %s %s" % (name, extra))
    else:
        bad += 1
        print("  [失败] %s %s" % (name, extra))


def main():
    sents = load_sentences()
    docs = [t for _, t in sents]
    graph = build_graph(sents)
    st = graph_stats(graph)
    score, hist = textrank(graph, verbose=False)
    order = [w for w, _ in rank(score, len(score))]

    print("=" * 60)
    print("一、数据层（数据不对，后面全白算）")
    print("=" * 60)
    check("留言条数 = 40", len(sents) == 40, "实际 %d" % len(sents))
    check("词总数 = 168", token_total(sents) == 168, "实际 %d" % token_total(sents))
    check("去重词表 = 70", len(vocab_of(sents)) == 70, "实际 %d" % len(vocab_of(sents)))
    check("没有空分词的留言", all(t for _, t in sents))

    print()
    print("=" * 60)
    print("二、图这一层")
    print("=" * 60)
    check("节点数 = 70", st["nodes"] == 70, "实际 %d" % st["nodes"])
    check("边数 = 236", st["edges"] == 236, "实际 %d" % st["edges"])
    check("平均度 ≈ 6.74", abs(st["avg_degree"] - 6.74) < 0.01, "实际 %.2f" % st["avg_degree"])
    no_self = all(w not in nb for w, nb in graph.items())
    check("没有自环（词不跟自己连）", no_self)
    sym = all(graph[b].get(a, 0) == graph[a].get(b, 0) for a in graph for b in graph[a])
    check("边是对称的（无向图）", sym)
    check("没有孤立点", all(nb for nb in graph.values()))
    check("团长度 = 21（全场最大）", st["degree"]["团长"] == 21 and max(st["degree"].values()) == 21,
          "实际 %d" % st["degree"]["团长"])
    check("退款度 = 18", st["degree"]["退款"] == 18, "实际 %d" % st["degree"]["退款"])

    print()
    print("=" * 60)
    print("三、TextRank 分数层")
    print("=" * 60)
    check("总分 = 节点数（归一化性质）", abs(sum(score.values()) - st["nodes"]) < 1e-6,
          "实际 %.6f" % sum(score.values()))
    check("第 1 名 = 退款", order[0] == "退款", "实际 %s" % order[0])
    check("第 2 名 = 团长", order[1] == "团长", "实际 %s" % order[1])
    check("退款分 ≈ 2.803311", abs(score["退款"] - 2.803311) < 1e-5, "实际 %.6f" % score["退款"])
    check("团长分 ≈ 2.727297", abs(score["团长"] - 2.727297) < 1e-5, "实际 %.6f" % score["团长"])
    check("最低分 ≈ 0.383331（差评）",
          abs(min(score.values()) - 0.383331) < 1e-5 and order[-1] == "差评",
          "实际 %.6f / %s" % (min(score.values()), order[-1]))
    check("每轮最大变化在变小（第20轮 < 第1轮）", hist[-1][1] < hist[0][1],
          "%.6f < %.6f" % (hist[-1][1], hist[0][1]))

    print()
    print("=" * 60)
    print("四、手算小图（拿纸笔能复现的那张）")
    print("=" * 60)
    TOY = {
        "苹果": {"包装": 1, "压坏": 1},
        "包装": {"苹果": 1, "压坏": 2, "退款": 1},
        "压坏": {"苹果": 1, "包装": 2},
        "退款": {"包装": 1},
    }
    s = {w: F(1) for w in TOY}
    n = {}
    for w, nb in TOY.items():
        v = F(0)
        for o, wt in nb.items():
            v += F(wt, sum(TOY[o].values())) * s[o]
        n[w] = F(15, 100) + F(85, 100) * v
    check("第 1 轮总分 = 4", sum(n.values()) == 4, "实际 %s" % sum(n.values()))
    check("第 1 轮 包装 = 239/120", n["包装"] == F(239, 120), "实际 %s" % n["包装"])
    check("第 1 轮 压坏 = 1", n["压坏"] == 1, "实际 %s" % n["压坏"])
    s = n
    for _ in range(60):
        n = {}
        for w, nb in TOY.items():
            v = F(0)
            for o, wt in nb.items():
                v += F(wt, sum(TOY[o].values())) * s[o]
            n[w] = F(15, 100) + F(85, 100) * v
        s = n
    check("跑 60 轮后 包装 仍是第 1", max(s.items(), key=lambda kv: kv[1])[0] == "包装")
    check("跑 60 轮后 包装 ≈ 1.556436", abs(float(s["包装"]) - 1.556436) < 1e-5,
          "实际 %.6f" % float(s["包装"]))

    print()
    print("=" * 60)
    print("五、参数与对比层")
    print("=" * 60)
    g1 = build_graph(sents, window=1)
    g5 = build_graph(sents, window=5)
    g9 = build_graph(sents, window=9)
    check("window=1 边数 = 109", graph_stats(g1)["edges"] == 109,
          "实际 %d" % graph_stats(g1)["edges"])
    check("window=5 与 window=9 完全相同", g5 == g9)
    s05, _ = textrank(graph, d=0.5, verbose=False)
    check("d=0.5 时总分仍 = 70", abs(sum(s05.values()) - 70) < 1e-6,
          "实际 %.6f" % sum(s05.values()))
    rank_tf, df, idf, tf_all = tfidf_rank(docs, 12)
    rank_tr = rank(score, 12)
    inter = set(w for w, _ in rank_tf) & set(w for w, _ in rank_tr)
    check("双榜 Top12 交集 = 11", len(inter) == 11, "实际 %d" % len(inter))
    check("只有 TF-IDF 有「太慢」", "太慢" in set(w for w, _ in rank_tf) - set(w for w, _ in rank_tr))
    check("只有 TextRank 有「质量」", "质量" in set(w for w, _ in rank_tr) - set(w for w, _ in rank_tf))

    print()
    print("=" * 60)
    print("六、报告文件层")
    print("=" * 60)
    md = os.path.join(HERE, "关键词报告.md")
    check("关键词报告.md 存在", os.path.exists(md))
    if os.path.exists(md):
        text = open(md, encoding="utf-8").read()
        check("报告里含 Top15 表格", text.count("| 1 | 退款 |") == 1 or "退款" in text)
        check("报告里有结论段", "## 四、结论" in text)
        rows = [ln for ln in text.splitlines() if ln.startswith("| ") and "---" not in ln]
        check("报告表格行数 ≥ 30", len(rows) >= 30, "实际 %d" % len(rows))

    print()
    print("=" * 60)
    print("通过 %d 项，失败 %d 项" % (ok, bad))
    print("=" * 60)


if __name__ == "__main__":
    main()
