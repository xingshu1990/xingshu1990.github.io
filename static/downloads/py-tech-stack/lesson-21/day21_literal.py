# -*- coding: utf-8 -*-
"""
day21_literal.py —— 第 21 课（上）：先看「字面法」的天花板

做的事：用第 17 课的 TF-IDF，回答两个问题
  ① 在字面世界里，「番茄」和「西红柿」有多像？
  ② 用户问「番茄甜不甜」，能不能找到那条写「西红柿……很甜」的留言？

运行：python day21_literal.py
"""
import math
from collections import Counter

import day21_data as D

QUERY = "番茄甜不甜"


def main():
    sents = D.load_sentences()
    vocab, matrix, nums = D.tfidf_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}

    print("=" * 62)
    print("一、先看这份语料的基本盘")
    print("=" * 62)
    print("留言条数：%d" % len(sents))
    print("词表大小：%d" % len(vocab))
    print("矩阵规模：%d 行 × %d 列 = %d 格" % (len(sents), len(vocab), len(sents) * len(vocab)))

    # ---------- 1. 两个词各自出现在哪几条留言里 ----------
    doc_a = [n for n, t in sents if "番茄" in t]
    doc_b = [n for n, t in sents if "西红柿" in t]
    print()
    print("=" * 62)
    print("二、字面世界里，两个词的关系只能靠「同一条留言」建立")
    print("=" * 62)
    print("「番茄」  出现在 %d 条：%s" % (len(doc_a), " ".join(doc_a)))
    print("「西红柿」出现在 %d 条：%s" % (len(doc_b), " ".join(doc_b)))
    same = set(doc_a) & set(doc_b)
    print("两者的交集：%d 条  %s" % (len(same), sorted(same)))
    print()
    print("→ TF-IDF 的每一格只回答一个问题：「这个词在这条留言里有多重要」。")
    print("→ 两个词之间没有任何直接的格子。它们唯一能扯上关系的方式，")
    print("   是「出现在同一条留言里」—— 交集为空，关系就是 0。")
    print("→ 所以字面法算出的相似度 = 0.0000，不是因为「不像」，")
    print("   而是因为「没资格比」。这两件事差别很大。")

    # ---------- 2. 用字面法做一次检索 ----------
    print()
    print("=" * 62)
    print("三、检索实测：用户问「%s」" % QUERY)
    print("=" * 62)
    q_tokens = D.tokenize21(QUERY)
    print("问句分词：%s" % q_tokens)
    print("（注意：「甜不甜」被切成了单字，被过滤掉了；问句只剩一个词）")

    df = {w: sum(1 for _, t in sents if w in t) for w in vocab}
    idf = {w: math.log(len(sents) / df[w]) + 1 for w in vocab}
    q_vec = [0.0] * len(vocab)
    for w, c in Counter(q_tokens).items():
        if w in pos:
            q_vec[pos[w]] = c * idf[w]

    scored = [(D.cosine(q_vec, row), n) for row, n in zip(matrix, nums)]
    scored.sort(reverse=True)

    print()
    print("字面法 Top5：")
    print("  排名  得分     编号  分词")
    for rank, (s, n) in enumerate(scored[:5], start=1):
        toks = next(t for num, t in sents if num == n)
        print("  %2d    %.4f   %s  %s" % (rank, s, n, " ".join(toks)))

    score_005 = next(s for s, n in scored if n == "005")
    toks_005 = next(t for num, t in sents if num == "005")
    print()
    print("而那条真正回答问题的留言：")
    print("  005  %s" % " ".join(toks_005))
    print("  字面得分：%.4f  ← 一个字都没对上，直接判零分" % score_005)
    print()
    print("第 1 名「番茄 什么时候 到货」根本不是答案，")
    print("它只赢在「有一个词和问句一样」。这就是字面法的天花板：")
    print("**它只能找到「用同一个词说的话」，找不到「用另一种说法说的同一件事」。**")

    # ---------- 3. 全语料的字面「零分率」 ----------
    zero = sum(1 for s, _ in scored if s == 0.0)
    print()
    print("=" * 62)
    print("四、这次检索有多惨：81 条里有 %d 条直接是 0.0000（%.1f%%）" % (zero, 100 * zero / len(scored)))
    print("=" * 62)
    print("零分不是「不相关」，是「连比的资格都没有」。")


if __name__ == "__main__":
    main()
