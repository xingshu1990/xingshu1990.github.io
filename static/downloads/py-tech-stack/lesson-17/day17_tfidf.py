# -*- coding: utf-8 -*-
"""
day17_tfidf.py —— 第 17 课主程序：TF-IDF
TF  = 这个词在这条留言里"有多重要"（出现次数 ÷ 这条的词总数）
IDF = 这个词在整个语料里"有多稀有"（ln(总条数 ÷ 含它的条数) + 1）
TF-IDF = TF × IDF  → 一个词对"这条留言"的辨识度
运行：python day17_tfidf.py
产出：TFIDF表.csv（给 Excel）、TFIDF报告.md（给人看）
"""
import os
import csv
from collections import Counter
from day17_data import load_docs, build_vocab, doc_freq, compute_idf

HERE = os.path.dirname(os.path.abspath(__file__))
TOP_N = 10


# ---------- 1. TF：只跟"这一条"有关 ----------
def compute_tf(tokens):
    """tf = 该词次数 / 该条词总数。用除法是为了让长留言不吃亏"""
    if not tokens:
        return {}
    counter = Counter(tokens)
    total = len(tokens)
    return {w: c / total for w, c in counter.items()}


# ---------- 2. TF-IDF：两个数一乘 ----------
def compute_tfidf(tf, idf):
    """逐词相乘；idf 里没这个词（理论上不会）就按 0 处理"""
    return {w: t * idf.get(w, 0.0) for w, t in tf.items()}


def main():
    pairs = load_docs()
    docs = [tokens for _, tokens in pairs]
    names = [name for name, _ in pairs]
    vocab = build_vocab(docs)
    df = doc_freq(docs)
    idf = compute_idf(df, len(docs))
    n = len(docs)

    print("=" * 66)
    print("一、语料概况")
    print("=" * 66)
    print("文档数 N = %d，词典大小 = %d" % (n, len(vocab)))
    print("所有词的总出现次数 = %d" % sum(len(t) for t in docs))

    # ---------- 逐步拆一条留言，让人看清乘法 ----------
    print()
    print("=" * 66)
    print("二、拆开看第 1 条留言：%s" % names[0])
    print("=" * 66)
    tf0 = compute_tf(docs[0])
    print("这条留言的词：", docs[0], "→ 共 %d 个词" % len(docs[0]))
    print()
    print("%-10s %6s %10s %10s %12s" % ("词", "次数", "TF", "IDF", "TF×IDF"))
    print("-" * 52)
    for w, t in sorted(tf0.items(), key=lambda kv: -kv[1] * idf[kv[0]]):
        print("%-10s %6d %10.4f %10.4f %12.4f" % (w, round(t * len(docs[0])), t, idf[w], t * idf[w]))
    print()
    print("手算验证 '团长' 这一行：")
    print("  TF  = 1 次 / %d 个词 = %.4f" % (len(docs[0]), 1 / len(docs[0])))
    print("  IDF = %.4f（上节课算过）" % idf["团长"])
    print("  TF-IDF = %.4f × %.4f = %.4f" % (1 / len(docs[0]), idf["团长"], (1 / len(docs[0])) * idf["团长"]))

    # ---------- 全语料排名 ----------
    print()
    print("=" * 66)
    print("三、全语料 TF-IDF 总分排名（把 12 条的分数加起来）")
    print("=" * 66)
    all_tf = [compute_tf(t) for t in docs]
    all_tfidf = [compute_tfidf(tf, idf) for tf in all_tf]

    total_score = Counter()
    for row in all_tfidf:
        for w, s in row.items():
            total_score[w] += s

    print("%-4s %-10s %10s %6s %10s" % ("排名", "词", "TF-IDF 总分", "总次数", "IDF"))
    print("-" * 46)
    rank_tfidf = total_score.most_common(TOP_N)
    for i, (w, s) in enumerate(rank_tfidf, 1):
        print("%-4d %-10s %10.4f %6d %10.4f" % (i, w, s, sum(t.count(w) for t in docs), idf[w]))

    # ---------- 对比：纯词频排名 vs TF-IDF 排名 ----------
    print()
    print("=" * 66)
    print("四、关键对比：纯词频 排出来的前 5 名，和 TF-IDF 排出来的前 5 名")
    print("=" * 66)
    raw = Counter()
    for t in docs:
        raw.update(t)
    print("%-6s %-20s %-20s" % ("名次", "纯词频（只看次数）", "TF-IDF（看辨识度）"))
    print("-" * 50)
    for i in range(5):
        a = raw.most_common(5)[i]
        b = rank_tfidf[i]
        print("%-6d %-20s %-20s" % (i + 1, "%s（%d 次）" % (a[0], a[1]), "%s（%.4f）" % (b[0], b[1])))
    print()
    print("两个榜不一样的地方，就是 TF-IDF 的价值：它把「到处都出现、但没信息量」的词压下去，")
    print("把「只在这条出现、一说就是重点」的词顶上来。")

    # ---------- 每条留言自己的 Top3 ----------
    print()
    print("=" * 66)
    print("五、每条留言自己「最有辨识度」的 3 个词")
    print("=" * 66)
    for name, row in zip(names, all_tfidf):
        top = sorted(row.items(), key=lambda kv: -kv[1])[:3]
        s = " ｜ ".join("%s %.3f" % (w, v) for w, v in top)
        print("%-22s %s" % (name, s))

    # ---------- 写文件 ----------
    csv_path = os.path.join(HERE, "TFIDF表.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["文件名"] + vocab)
        for name, vec_row in zip(names, all_tfidf):
            w.writerow([name] + ["%.4f" % vec_row.get(x, 0.0) for x in vocab])

    md_path = os.path.join(HERE, "TFIDF报告.md")
    lines = []
    lines.append("# 客服留言 TF-IDF 报告\n")
    lines.append("- 文档数：%d" % n)
    lines.append("- 词典大小：%d" % len(vocab))
    lines.append("- 词的总出现次数：%d\n" % sum(len(t) for t in docs))
    lines.append("## 一、TF-IDF 总分 Top %d\n" % TOP_N)
    lines.append("| 排名 | 词 | TF-IDF 总分 | 出现条数 df | IDF |")
    lines.append("|---|---|---|---|---|")
    for i, (wd, s) in enumerate(rank_tfidf, 1):
        lines.append("| %d | %s | %.4f | %d | %.4f |" % (i, wd, s, df[wd], idf[wd]))
    lines.append("\n## 二、每条留言的关键词\n")
    for name, row in zip(names, all_tfidf):
        top = sorted(row.items(), key=lambda kv: -kv[1])[:3]
        lines.append("- **%s**：%s" % (name, "、".join("%s(%.3f)" % (w, v) for w, v in top)))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print()
    print("已写出：TFIDF表.csv（%d 行 × %d 列）" % (n, len(vocab) + 1))
    print("已写出：TFIDF报告.md")


if __name__ == "__main__":
    main()
