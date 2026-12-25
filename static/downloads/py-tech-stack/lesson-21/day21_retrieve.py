# -*- coding: utf-8 -*-
"""
day21_retrieve.py —— 第 21 课（下）：两条检索路线正面对撞

对同一个问句，同时跑：
  A 字面法：第 17 课的 TF-IDF 余弦
  B 语义法：本课的共现词向量 → 句向量平均 → 余弦
然后把两边的前 3 名并在一张表里，看谁找对了。

运行：python day21_retrieve.py
"""
import math
from collections import Counter

import day21_data as D

QUERIES = [
    ("Q1", "番茄甜不甜", "只有一个实词，看它能不能找到「西红柿……很甜」"),
    ("Q2", "退钱三天了还没到账", "两个实词，看同义词能不能互相补位"),
    ("Q3", "洋柿子甜不甜", "「洋柿子」是方言，词典里没有，看会怎样"),
]


def build_literal(sents):
    """字面法：TF-IDF 矩阵 + idf 表"""
    vocab, matrix, nums = D.tfidf_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}
    df = {w: sum(1 for _, t in sents if w in t) for w in vocab}
    idf = {w: math.log(len(sents) / df[w]) + 1 for w in vocab}
    return vocab, matrix, nums, pos, idf


def literal_rank(q_tokens, vocab, matrix, nums, pos, idf):
    qv = [0.0] * len(vocab)
    for w, c in Counter(q_tokens).items():
        if w in pos:
            qv[pos[w]] = c * idf[w]
    scored = [(D.cosine(qv, row), n) for row, n in zip(matrix, nums)]
    scored.sort(reverse=True)
    return scored


def semantic_rank(q_tokens, sents, mat, vocab):
    qv, used = D.sentence_vector(q_tokens, mat, vocab, skip_oov=True)
    scored = []
    for n, toks in sents:
        sv, u = D.sentence_vector(toks, mat, vocab, skip_oov=True)
        scored.append((D.cosine(qv, sv), n))
    scored.sort(reverse=True)
    return scored, used


def main():
    sents = D.load_sentences()
    text_of = {n: " ".join(t) for n, t in sents}
    vocab_l, matrix, nums, pos, idf = build_literal(sents)
    vocab_c, mat, _ = D.cooc_matrix(sents)

    print("=" * 74)
    print("两条路线，同一批问句")
    print("=" * 74)
    print("A 字面法：%d 条留言 × %d 个词的 TF-IDF 矩阵" % (len(nums), len(vocab_l)))
    print("B 语义法：%d 个词 × %d 个词的共现矩阵，再平均成句向量" % (len(vocab_c), len(vocab_c)))

    summary = []
    for tag, q, note in QUERIES:
        q_tokens = D.tokenize21(q)
        print()
        print("=" * 74)
        print("%s  问句：%s" % (tag, q))
        print("     看点：%s" % note)
        print("=" * 74)
        print("分词结果：%s  （%d 个词进入检索）" % (q_tokens, len(q_tokens)))

        lit = literal_rank(q_tokens, vocab_l, matrix, nums, pos, idf)
        sem, used = semantic_rank(q_tokens, sents, mat, vocab_c)
        lit_map = dict((n, s) for s, n in lit)
        sem_map = dict((n, s) for s, n in sem)

        top_lit = [n for _, n in lit[:3]]
        top_sem = [n for _, n in sem[:3]]
        show = []
        for n in top_lit + top_sem:
            if n not in show:
                show.append(n)

        print()
        print("  编号  留言                              字面分   语义分   谁选它")
        print("  " + "-" * 68)
        for n in show:
            mark = []
            if n in top_lit:
                mark.append("字面")
            if n in top_sem:
                mark.append("语义")
            print("  %s  %-32s %7.4f  %7.4f  %s"
                  % (n, text_of[n], lit_map[n], sem_map[n], "+".join(mark)))

        zero_lit = sum(1 for s, _ in lit if s == 0.0)
        print()
        print("  字面法有 %d/%d 条得分为 0（%.1f%%）" % (zero_lit, len(lit), 100 * zero_lit / len(lit)))
        print("  语义法有 %d/%d 条得分为 0（%.1f%%）"
              % (sum(1 for s, _ in sem if s == 0.0), len(sem),
                 100 * sum(1 for s, _ in sem if s == 0.0) / len(sem)))
        if used == 0:
            print("  ⚠ 问句一个词都没进向量 → 所有分数都是 0 → 检索完全失效（且不报错）")

        summary.append((tag, q, q_tokens, used, top_lit[0], top_sem[0],
                        lit_map[top_lit[0]], sem_map[top_sem[0]]))

    print()
    print("=" * 74)
    print("三句汇总：两种方法各自的第一名")
    print("=" * 74)
    print("  问句              用词数  字面第一名(分)          语义第一名(分)")
    print("  " + "-" * 70)
    for tag, q, qt, used, l1, s1, ls, ss in summary:
        print("  %-16s  %d     %s(%.4f)      %s(%.4f)"
              % (q, used, l1, ls, s1, ss))

    print()
    print("结论三条：")
    print("  1. 字面法能找到「用同一个词说的话」，找不到「换个说法说的同一件事」。")
    print("  2. 语义法能找到同义说法，但**只能找它见过的词** —— 生词照样瞎。")
    print("  3. 生词进不来时，两条路线都不报错，只是安静地给出烂结果。")


if __name__ == "__main__":
    main()
