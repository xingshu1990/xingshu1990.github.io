# -*- coding: utf-8 -*-
"""
day22_data.py —— 第 22 课的公共底座

第 21 课我们得到了一件东西：每个词一个 103 维的向量（103 = 词表里一共 103 个词）。
那件东西有两个硬伤，本课就治它们：

  硬伤一：一个词只认识「词表里的 103 个邻居」，多一个词就变成 0 向量。
  硬伤二：维度 = 词表大小。词表 10 万个词，向量就是 10 万个数；
          100 万个词 × 10 万个数，光存就存不下，更别说一秒找最近的 3 条。

本文件负责三件事：
  ① 把 81 条留言、103 个词、共现矩阵准备好（直接复用第 21 课，不重写）
  ② 提供 5 把「量尺」：点积 dot / 长度 l2 / 余弦 cosine / 单位化 unit / Top-K 邻居
  ③ 定义 4 条「人定的语义轴」（售后 / 物流 / 品质 / 口感），给降维做对照实验

运行：python day22_data.py   （单独运行只做体检打印，不改任何文件）
"""
import math

import day21_data as D21          # 第 21 课的底座：分词、共现矩阵、余弦

# ---------- 1. 四条「人定的语义轴」 ----------
# 每一轴是一小撮词。一个词的某一轴坐标 = 它跟这一撮词的共现次数之和。
# 这不是学术标准做法，而是「降维」这件事最直观的样子：
#   把 103 个格子，换成 4 个我自己看得懂的格子。
AXES = {
    "售后": ["退款", "退钱", "坏果", "烂果", "理赔", "失望", "心疼", "拍照"],
    "物流": ["到货", "什么时候", "提前", "提早", "通知", "配送", "送货",
             "自提点", "取货点", "几点", "没动静", "干等", "白跑", "太远", "门口"],
    "品质": ["新鲜", "压坏", "挤坏", "发霉", "长毛", "烂了", "发芽", "太薄",
             "质量", "保质期", "个头", "分量", "均匀"],
    "口感": ["很甜", "很面", "炒蛋", "炖肉", "味道", "不错", "很好", "孩子"],
}
AXIS_NAMES = list(AXES.keys())        # ["售后", "物流", "品质", "口感"]


# ---------- 2. 把数据准备好 ----------
def load():
    """
    返回 (sents, vocab, mat, pos)
      sents : [(编号, [词...]), ...]      81 条留言的分词结果
      vocab : [词...]                     103 个词，按拼音排序（第 21 课原样）
      mat   : {词: [103 个整数]}           共现矩阵，每行一个词
      pos   : {词: 下标}                   查「这个词在第几格」
    """
    sents = D21.load_sentences()
    vocab, mat, _total = D21.cooc_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}
    return sents, vocab, mat, pos


# ---------- 3. 五把量尺 ----------
def dot(a, b):
    """点积：对应位置相乘，全部加起来。算余弦的第一步。"""
    return sum(x * y for x, y in zip(a, b))


def l2(a):
    """长度（欧几里得长度）：平方和开根号。初中勾股定理的 n 维版。"""
    return math.sqrt(sum(x * x for x in a))


def cosine(a, b):
    """
    余弦相似度：只比「方向」，不比「长短」。
    返回 1 = 同方向；0 = 垂直（毫无关系）；-1 = 反方向。
    任何一边是 0 向量时返回 0.0（不是报错，这是本课要反复提醒的坑）。
    """
    na, nb = l2(a), l2(b)
    if na == 0 or nb == 0:
        return 0.0
    return dot(a, b) / (na * nb)


def unit(v):
    """单位化：把向量缩到长度 1，方向不变。缩完以后余弦就等于点积，省一半计算。"""
    n = l2(v)
    if n == 0:
        return list(v)               # 0 向量没法缩，原样返回
    return [x / n for x in v]


def vec(mat, w):
    """取一个词的向量；词不在矩阵里返回 None（这个 None 是本课第一个坑）。"""
    if w not in mat:
        return None
    return [float(x) for x in mat[w]]


def topk(vocab, mat, word, k=5, space=None):
    """
    找 word 最像的 k 个词（不算它自己）。
    space 可以是任意「词 -> 向量」的函数；不传就用 103 维原版。
    返回 [(相似度, 词), ...]，从大到小。
    """
    if space is None:
        space = lambda w: vec(mat, w)
    base = space(word)
    if base is None:
        return []
    scored = []
    for w in vocab:
        if w == word:
            continue
        v = space(w)
        if v is None:
            continue
        scored.append((cosine(base, v), w))
    scored.sort(reverse=True)
    return scored[:k]


# ---------- 4. 单独运行时的体检 ----------
if __name__ == "__main__":
    sents, vocab, mat, pos = load()
    print("语料：%d 条留言" % len(sents))
    print("词表：%d 个词  →  每个词的向量有 %d 个数" % (len(vocab), len(vocab)))
    print("矩阵：%d 行 × %d 列 = %d 格" % (len(vocab), len(vocab), len(vocab) ** 2))
    print()
    for w in ["番茄", "退款", "到货"]:
        v = vec(mat, w)
        nz = [(vocab[i], int(x)) for i, x in enumerate(v) if x]
        print("%s：长度 %.4f，非零 %d 格" % (w, l2(v), len(nz)))
        print("      非零明细：%s" % nz[:6])
    print()
    print("番茄 的 103 维 Top5 邻居：")
    for s, w in topk(vocab, mat, "番茄", 5):
        print("      %.4f  %s" % (s, w))
    print()
    print("四条语义轴，每轴几个词：%s"
          % {k: len(v) for k, v in AXES.items()})
