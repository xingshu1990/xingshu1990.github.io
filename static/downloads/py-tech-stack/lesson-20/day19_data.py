# -*- coding: utf-8 -*-
"""
day19_data.py —— 第 19 课的「公共小工具箱」
职责：① 读 40 条标注留言 ② 用第 18 课的分词器切成词 ③ 给 TextRank 准备好「句子列表」

为什么要单独一个文件？
因为后面 7 个脚本（建图 / 迭代 / 手算 / 对比 / 报告 / 报错 / 自检）都要用同一份分词结果。
如果每个脚本各抄一遍分词代码，改一个地方就得改七遍，迟早改漏。
"""
import os
from day18_data import load_corpus, tokenize18

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "标注留言.csv")


# ---------- 1. 把 40 条留言切成「一条 = 一串词」 ----------
def load_sentences(path=CORPUS):
    """
    返回 [(编号, [词, 词, ...]), ...]
    注意：这里的「句子」不是语法上的句子，而是「一条留言」。
    一条留言内部我们才认为词与词有关系；两条不同留言之间的词，默认不连边。
    """
    sents = []
    for num, text, label in load_corpus(path):
        tokens = tokenize18(text)
        if tokens:                       # 空分词（比如「还行吧」）直接跳过，否则会污染图
            sents.append((num, tokens))
    return sents


# ---------- 2. 统计用的小工具 ----------
def token_total(sents):
    """所有词加起来一共多少个（含重复）"""
    return sum(len(t) for _, t in sents)


def vocab_of(sents):
    """去重后的词表（排序，保证每次跑顺序一致）"""
    words = set()
    for _, tokens in sents:
        words.update(tokens)
    return sorted(words)


if __name__ == "__main__":
    sents = load_sentences()
    print("留言条数：%d" % len(sents))
    print("词的总数（含重复）：%d" % token_total(sents))
    print("去重后的词表大小：%d" % len(vocab_of(sents)))
    print()
    print("前 5 条的分词结果：")
    for num, tokens in sents[:5]:
        print("  %s  %s" % (num, tokens))
