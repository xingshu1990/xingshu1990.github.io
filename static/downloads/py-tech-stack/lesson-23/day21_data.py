# -*- coding: utf-8 -*-
"""
day21_data.py —— 第 21 课的「公共小工具箱」

职责：把 81 条留言变成两种完全不同的「数字」。
  ① 字面数字（老办法，第 17 课的 TF-IDF）：一格 = 这个词在这条留言里多重要
  ② 语义数字（本课新办法，共现向量）：一格 = 这个词和那个词一起出现过几次

为什么要有两套？
因为本课要证明一件事：**同一个词，换一种数法，机器对「像」的判断就完全不同。**
两套都放在一个文件里，比较起来才公平。

运行：python day21_data.py   （单独运行只做体检打印）
"""
import os
import csv
import math
from collections import defaultdict, Counter

from day16_clean import clean_text, max_match, is_meaningful, WORD_DICT
from day18_data import EXTRA_WORDS

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "团长留言80.csv")

# ---------- 1. 词典：第 16/18 课的老词 + 本课新增的同义词与业务词 ----------
# 只加不改：老词一个不动，保证前几课的数字不被本课影响
NEW_WORDS = {
    # 12 组同义词
    "番茄", "西红柿", "土豆", "马铃薯", "送货", "配送", "退款", "退钱",
    "便宜", "实惠", "缺货", "没货", "坏果", "烂果", "自提点", "取货点",
    "团长", "群主", "压坏", "挤坏", "提前", "提早", "发霉", "长毛",
    # 本课语料里的其他实词（不加的话会被切成单字丢掉）
    "新鲜", "价格", "下次", "还买", "今天", "有点", "很甜", "一斤",
    "三块五", "菜市场", "炒蛋", "孩子", "很面", "炖肉", "发芽",
    "五斤", "个头", "均匀", "师傅", "态度", "门口", "早上", "下单",
    "下午", "时间", "晚上", "白天", "到账", "三天", "动静", "申请",
    "分量", "值得", "推荐", "质量", "白跑", "一趟", "补发", "通知",
    "干等", "拍照", "理赔", "一箱", "失望", "几点", "开门", "七点",
    "找了", "半天", "辛苦", "服务", "回复", "及时", "点赞", "帮忙",
    "催一下", "包装", "太薄", "鸡蛋", "心疼", "苹果", "果子",
    "体验", "很多", "整体", "还行", "希望", "水果", "香蕉",
    "第一次", "一般", "保质期", "花生", "味道", "东西", "直接",
    "到货", "群里", "一个", "意思", "地方", "货堆", "很乱",
}

WORD_DICT21 = set(WORD_DICT) | set(EXTRA_WORDS) | NEW_WORDS


# ---------- 2. 分词 ----------
def tokenize21(text):
    """清洗 → 正向最大匹配（第 16 课的老函数）→ 丢掉没信息量的单字"""
    text = clean_text(text)
    tokens = []
    for chunk in text.split():
        tokens.extend(max_match(chunk, WORD_DICT21, max_len=4))
    return [t for t in tokens if is_meaningful(t)]


# ---------- 3. 读语料 ----------
def load_corpus(path=CORPUS):
    """返回 [(编号, 原文, [词...]), ...]"""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], tokenize21(r["留言"])))
    return rows


def load_sentences(path=CORPUS):
    """只要 [(编号, [词...]), ...]，空分词直接跳过"""
    return [(num, toks) for num, _, toks in load_corpus(path) if toks]


# ---------- 4. 第一套数字：TF-IDF（第 17 课原样） ----------
def tfidf_matrix(sents):
    """
    返回 (词表, 矩阵, 编号表)
    矩阵每行一条留言，每格 = 词频 × idf
    """
    vocab = sorted({w for _, toks in sents for w in toks})
    pos = {w: i for i, w in enumerate(vocab)}
    n = len(sents)

    df = defaultdict(int)
    for _, toks in sents:
        for w in set(toks):
            df[w] += 1
    idf = {w: math.log(n / df[w]) + 1 for w in vocab}

    matrix = []
    for _, toks in sents:
        row = [0.0] * len(vocab)
        for w, c in Counter(toks).items():      # tf = 出现次数
            row[pos[w]] = c * idf[w]            # tf-idf = 次数 × idf
        matrix.append(row)
    return vocab, matrix, [num for num, _ in sents]


# ---------- 5. 第二套数字：共现矩阵 ----------
def cooc_matrix(sents, window=3):
    """
    窗口共现：同一条留言里，两个词相隔不超过 window 个位置，就算「一起出现」。
    返回 (词表, 矩阵 dict{词: [数...]}, 共现总次数)
    """
    vocab = sorted({w for _, toks in sents for w in toks})
    pos = {w: i for i, w in enumerate(vocab)}
    size = len(vocab)
    mat = {w: [0] * size for w in vocab}
    total = 0

    for _, toks in sents:
        for i, a in enumerate(toks):
            for j in range(i + 1, min(i + 1 + window, len(toks))):
                b = toks[j]
                if a == b:
                    continue                      # 同一个词不算「和自己共现」
                mat[a][pos[b]] += 1
                mat[b][pos[a]] += 1               # 对称：你看见我 = 我看见你
                total += 1
    return vocab, mat, total


def word_vector(mat, vocab, word):
    """取一个词的向量；词不在表里返回 None（这个坑课文里专门讲）"""
    if word not in mat:
        return None
    return [float(x) for x in mat[word]]


# ---------- 6. 余弦相似度（第 17 课原样） ----------
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(sum(x * x for x in a))


def cosine(a, b):
    """1 = 方向一致；0 = 毫无关系；-1 = 完全相反"""
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return dot(a, b) / (na * nb)


# ---------- 7. 句向量 = 词向量平均 ----------
def sentence_vector(tokens, mat, vocab, skip_oov=False):
    """
    把一条留言的所有词向量加起来，再除以词数。
    skip_oov=True 时跳过词表里没有的词（否则整句会变成空向量）
    返回 (向量, 实际用上的词数)
    """
    size = len(vocab)
    acc = [0.0] * size
    used = 0
    for t in tokens:
        v = word_vector(mat, vocab, t)
        if v is None:
            if skip_oov:
                continue
            v = [0.0] * size
        for i, x in enumerate(v):
            acc[i] += x
        used += 1
    if used == 0:
        return [0.0] * size, 0
    return [x / used for x in acc], used


# ---------- 8. 单独运行时的体检 ----------
if __name__ == "__main__":
    rows = load_corpus()
    print("语料：%d 条" % len(rows))
    print("词典：%d 个" % len(WORD_DICT21))
    print()
    for num, text, toks in rows[:6]:
        print("%s  %s" % (num, text))
        print("     分词：%s" % " / ".join(toks))
    print()
    vocab, mat, total = cooc_matrix(load_sentences())
    print("共现词表：%d 个词" % len(vocab))
    print("共现总次数：%d" % total)
    print("矩阵规模：%d × %d = %d 格" % (len(vocab), len(vocab), len(vocab) ** 2))
