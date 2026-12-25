# -*- coding: utf-8 -*-
"""
day20_data.py —— 第 20 课的「公共小工具箱」

职责：把 40 条留言变成「一堆数字」，后面 8 个脚本共用。
具体做三件事：
  ① 拿第 19 课的分词结果（load_sentences）
  ② 算每个词的 IDF，把每条留言变成 TF-IDF 向量（第 17 课的老办法）
  ③ 给一个「两条留言有多像」的函数 cosine

为什么不像第 17 课那样从文件重读一遍？
因为第 19 课的 load_sentences 已经把「读 CSV → 分词 → 丢掉空分词」做完了，
再抄一遍就是自找麻烦：改一个地方要改两处，迟早对不上。
"""
import math
from day19_data import load_sentences          # 复用第 19 课：[(编号, [词...]), ...]
from day17_data import build_vocab, doc_freq, compute_idf   # 复用第 17 课：建词典 / df / idf
from day17_tfidf import compute_tf, compute_tfidf           # 复用第 17 课：tf 与 tf-idf


# ---------- 1. 把 40 条留言装成「向量矩阵」 ----------
def build_matrix():
    """
    返回一个字典，装齐聚类要用的四样东西：
      nums    : 编号列表        ['001', '002', ...]      长度 40
      docs    : 分词结果列表    [['退款', '团长'], ...]   长度 40
      vocab   : 词典列表        ['团长', '包装', ...]     长度 70
      vectors : 向量列表        [[0.0, 0.31, ...], ...]  40 行 × 70 列
    """
    pairs = load_sentences()                   # [(编号, 词表), ...]，空分词已被丢掉
    nums = [num for num, _ in pairs]
    docs = [tokens for _, tokens in pairs]

    vocab = build_vocab(docs)                  # 70 个词，排序后顺序固定
    df = doc_freq(docs)                        # 每个词出现在几条留言里
    idf = compute_idf(df, len(docs))           # idf = ln(总条数 / df) + 1

    vectors = []
    for tokens in docs:
        row = compute_tfidf(compute_tf(tokens), idf)   # {词: 分数}
        vectors.append([row.get(w, 0.0) for w in vocab])  # 按词典顺序铺成一行

    return {"nums": nums, "docs": docs, "vocab": vocab, "vectors": vectors}


# ---------- 2. 余弦相似度：第 17 课原样搬过来 ----------
def dot(a, b):
    """点积：对应位置相乘，再全部加起来"""
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    """长度（模）：每个数平方 → 加起来 → 开根号"""
    return math.sqrt(sum(x * x for x in a))


def cosine(a, b):
    """余弦相似度：0 = 一个共同词都没有，1 = 方向完全一致"""
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:                     # 空向量（理论上不会出现，防一手）
        return 0.0
    return dot(a, b) / (na * nb)


def distance(a, b):
    """
    距离 = 1 - 相似度。
    聚类算法只会「找最近的两堆」，它不懂「相似」，只懂「距离」，
    所以这里把「像」翻译成「近」：越像 → 距离越小。
    """
    return 1.0 - cosine(a, b)


if __name__ == "__main__":
    m = build_matrix()
    print("留言条数：%d" % len(m["nums"]))
    print("词典大小：%d" % len(m["vocab"]))
    print("向量形状：%d 行 × %d 列" % (len(m["vectors"]), len(m["vectors"][0])))
    print()
    print("第 1 条留言：", m["docs"][0])
    print("它的非零格子：")
    for w, v in zip(m["vocab"], m["vectors"][0]):
        if v > 0:
            print("  %-6s %.6f" % (w, v))
    print()
    print("第 1 条与自己的相似度：%.6f（必然是 1.0）" % cosine(m["vectors"][0], m["vectors"][0]))
    print("第 1 条与第 2 条的相似度：%.6f" % cosine(m["vectors"][0], m["vectors"][1]))
    print("第 1 条与第 2 条的距离：%.6f" % distance(m["vectors"][0], m["vectors"][1]))
