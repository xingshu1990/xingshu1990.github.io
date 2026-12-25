# -*- coding: utf-8 -*-
"""
day23_uses.py —— 第七层：词向量到底拿来干什么（三个真实用途）

训练出 103 个 16 维的坐标，本身不值钱。值钱的是它替我们省掉了什么。
本脚本用同一套向量做三件事，每件都配一个「老办法」当对照：

  用途一 找同义词：不用维护同义词表，模型自己会。
  用途二 检索：一句话变成一串数，找最像的 3 条留言。
  用途三 当分类器的输入：把 16 个数喂给最简单的分类器（最近质心），
        和第 18 课的朴素贝叶斯（词袋）比准确率。

运行：python day23_uses.py
"""
import csv
import math
import os
from collections import Counter

import day18_data as D18
import day21_data as D21
import day23_data as D
import day23_train as T

HERE = os.path.dirname(os.path.abspath(__file__))


def cos(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def mean_vecs(vecs):
    """把若干个向量按位平均；空列表返回 None"""
    vecs = [v for v in vecs if v is not None]
    if not vecs:
        return None
    n = len(vecs)
    return [sum(v[i] for v in vecs) / n for i in range(len(vecs[0]))]


def sent_vec(tokens, space):
    """句向量 = 句子里所有词的向量平均（第 21 课的老办法，换个向量源）"""
    return mean_vecs([space.get(t) for t in tokens])


def head(t):
    print()
    print("=" * 76)
    print(t)
    print("=" * 76)


def use1_synonym(space):
    head("用途一：找同义词（不用人肉维护词表）")
    print("  %-6s %-6s %-30s %s" % ("词 A", "词 B", "A 的 Top3", "B 在不在 Top3 里"))
    print("  " + "-" * 68)
    hit3 = 0
    for a, b in D.SYNONYM_GROUPS:
        r = D.topk(space, a, 3)
        names = [x for _, x in r]
        ok = b in names
        hit3 += ok
        print("  %-6s %-6s %-30s %s"
              % (a, b, " ".join("%s(%.2f)" % (x, s) for s, x in r), "在" if ok else "不在"))
    print()
    print("  Top3 命中 %d / %d = %.1f%%（Top1 是 %d/%d）"
          % (hit3, len(D.SYNONYM_GROUPS), 100 * hit3 / len(D.SYNONYM_GROUPS),
             D.synonym_hit(space)[0], len(D.SYNONYM_GROUPS)))
    print()
    print("  这就是「同义词表」的替代品：新词一进来，问一句「你最像谁」就够了。")
    print("  电商做「搜索词扩展」、客服做「同义投诉归类」，用的都是这一步。")


def use2_search(sents, space):
    head("用途二：检索（一句话 → 一串数 → 找最像的 3 条）")
    docs = []
    for num, toks in sents:
        v = sent_vec(toks, space)
        if v is not None:
            docs.append((num, toks, v))
    print("  语料 %d 条留言，每条都变成 %d 维的句向量。" % (len(docs), len(docs[0][2])))
    print()
    queries = [
        "退款 坏果 拍照",
        "到货 自提点 白跑",
        "番茄 很甜 新鲜",
        "配送 提前 通知",
    ]
    for q in queries:
        qt = q.split()
        qv = sent_vec(qt, space)
        scored = sorted(((cos(qv, v), num) for num, _t, v in docs), reverse=True)[:3]
        print("  查询：%s" % q)
        for sc, num in scored:
            toks = [t for n, t, _v in docs if n == num][0]
            print("      %.4f  %s  %s" % (sc, num, " / ".join(toks)))
        print()
    print("  注意：查询里的词必须都在词表里。把「贵」写进查询，它会被静默跳过")
    print("  （sent_vec 里 space.get(t) 返回 None，mean_vecs 会把它扔掉），")
    print("  于是查询向量少了一块信息 —— 不报错，但结果会变差。")


def use3_classifier(sents, space, vocab):
    head("用途三：当分类器的输入（最近质心 vs 朴素贝叶斯）")
    rows = D18.load_corpus()
    train, test = D18.split_data(rows)
    print("  标注语料 40 条：训练 %d（好评 %d / 差评 %d），测试 %d（好评 %d / 差评 %d）"
          % (len(train),
             sum(1 for r in train if r[2] == "好评"), sum(1 for r in train if r[2] == "差评"),
             len(test),
             sum(1 for r in test if r[2] == "好评"), sum(1 for r in test if r[2] == "差评")))
    print()

    # ---- 词向量版：每类取「句向量的平均」当中心 ----
    def vec_of(text):
        return sent_vec(D21.tokenize21(text), space)

    cent = {}
    for label in ("好评", "差评"):
        vs = [vec_of(r[1]) for r in train if r[2] == label]
        cent[label] = mean_vecs(vs)

    correct = 0
    detail = []
    for num, text, label in test:
        v = vec_of(text)
        if v is None:
            pred = "好评"
        else:
            pred = max(cent, key=lambda k: cos(v, cent[k]))
        correct += pred == label
        detail.append((num, label, pred))
    acc_vec = correct / len(test)
    print("  【词向量 + 最近质心】准确率 %d/%d = %.0f%%" % (correct, len(test), 100 * acc_vec))

    # ---- 老办法：TF-IDF 词袋 + 最近质心（同一套流程，只换向量） ----
    vocab_idx = {w: i for i, w in enumerate(sorted(vocab))}

    def tfidf_of(text):
        toks = D21.tokenize21(text)
        v = [0.0] * len(vocab_idx)
        for t, c in Counter(toks).items():
            if t in vocab_idx:
                v[vocab_idx[t]] = float(c)
        return v
    cent2 = {}
    for label in ("好评", "差评"):
        vs = [tfidf_of(r[1]) for r in train if r[2] == label]
        cent2[label] = mean_vecs(vs)
    correct2 = 0
    for num, text, label in test:
        v = tfidf_of(text)
        pred = max(cent2, key=lambda k: cos(v, cent2[k]))
        correct2 += pred == label
    acc_bow = correct2 / len(test)
    print("  【词频词袋 + 最近质心】准确率 %d/%d = %.0f%%" % (correct2, len(test), 100 * acc_bow))
    print("  【朴素贝叶斯（第 18 课）】准确率 9/10 = 90%（历史结果，供对照）")
    print()
    print("  %-26s %s" % ("做法", "测试集准确率"))
    print("  " + "-" * 40)
    print("  %-26s %.0f%%" % ("词向量 + 最近质心", 100 * acc_vec))
    print("  %-26s %.0f%%" % ("词频词袋 + 最近质心", 100 * acc_bow))
    print("  %-26s 90%%" % ("朴素贝叶斯（第 18 课）"))
    print()
    print("  读这张表：**词向量没有自动赢。**")
    print("  原因是「平均」把一句话压成了一个点，正负态度的词被平均掉了；")
    print("  而朴素贝叶斯逐个词打分，一个「烂」就能把结论拉过去。")
    print("  真实项目里，词向量通常不单独用，而是「喂给更复杂的模型」——")
    print("  本课这个 16 维、285 词的玩具向量，还撑不起那个角色。")
    print()
    print("  判错的留言（顺便看看有几个词被词表挡在门外）：")
    for num, label, pred in detail:
        if label != pred:
            text = [t for n, t, _l in test if n == num][0]
            toks = D21.tokenize21(text)
            oov = [t for t in toks if t not in space]
            print("      %s 真实 %s / 判成 %s" % (num, label, pred))
            print("          原文：%s" % text)
            print("          分词：%s" % " / ".join(toks))
            print("          词表外：%s（%d / %d 个词用不上）"
                  % ("、".join(oov) if oov else "无", len(oov), len(toks)))


def main():
    sents, vocab, cnt = D.load()
    W = T.train_sg(sents, verbose=False)[1]
    space = {w: W[i] for i, w in enumerate(vocab)}
    use1_synonym(space)
    use2_search(sents, space)
    use3_classifier(sents, space, set(vocab))
    head("小结：三个用途的共用点")
    print("  三个用途其实是一件事的三种用法：**把词变成数，然后算距离。**")
    print("  · 找同义词 = 找距离最近的词")
    print("  · 检索     = 找距离最近的句子")
    print("  · 分类     = 找距离最近的「类别中心」")
    print()
    print("  所以第 17 课学的那把余弦尺子，到这里还在用。")
    print("  换的只是「怎么把词变成数」：词频 → 共现 → 训练出来的坐标。")


if __name__ == "__main__":
    main()
