# -*- coding: utf-8 -*-
"""
day18_data.py —— 第 18 课的「公共小工具箱」
职责：① 扩展词典（第 16 课的词典不够用）② 分词 ③ 读标注语料 ④ 切训练集/测试集
其他 day18_*.py 都 import 它，保证分词规则完全一致。
"""
import os
import csv
import random
from collections import Counter
from day16_clean import clean_text, max_match, is_meaningful, WORD_DICT

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "标注留言.csv")

# ---------- 1. 扩展词典：只加"和情绪有关"的词 ----------
# 第 16 课那 36 个词是给"词频统计"用的，偏业务名词；
# 情感分类真正需要的是"带情绪的词"，所以补一批。
EXTRA_WORDS = {
    # 好评方向
    "满意", "推荐", "方便", "及时", "干净", "好吃", "实惠", "放心",
    "准时", "热情", "不错", "会回购", "分量", "很甜", "很嫩", "新鲜",
    "很快", "很好", "便宜", "点赞", "谢谢", "孩子", "邻居", "当天",
    # 差评方向
    "失望", "生气", "投诉", "差评", "太差", "不值", "太贵", "不方便",
    "没人", "不理", "白跑", "发霉", "有味", "变质", "拖延", "太慢",
    "太远", "压坏", "烂了", "凉了", "破了", "少了", "缺货", "退款",
    "坏果", "补发", "没动静", "催", "黄了", "二十分钟",
}

# 合并：第 16 课的词典 + 本课新增 = 本课使用的完整词典
WORD_DICT18 = set(WORD_DICT) | EXTRA_WORDS


# ---------- 2. 分词：清洗 → 最大匹配 → 过滤 ----------
def tokenize18(text, mode="word"):
    """和第 16 课同一个流程，只是词典换成了更大的 WORD_DICT18"""
    text = clean_text(text)
    tokens = []
    for chunk in text.split():
        if mode == "word":
            tokens.extend(max_match(chunk, WORD_DICT18))
        elif mode == "char":
            tokens.extend(list(chunk))
        elif mode == "bigram":
            tokens.extend([chunk[i:i + 2] for i in range(len(chunk) - 1)])
        else:
            raise ValueError("mode 只能是 word / char / bigram，收到：" + str(mode))
    if mode == "char":
        return tokens
    return [t for t in tokens if is_meaningful(t)]


# ---------- 3. 读语料 ----------
def load_corpus(path=CORPUS):
    """读 CSV → [(编号, 留言, 标签), ...]；utf-8-sig 才能吃掉 BOM"""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    return rows


# ---------- 4. 切分训练集 / 测试集 ----------
def split_data(rows, test_size=10, seed=42):
    """
    打乱后切两刀：前 (总数-10) 条训练，后 10 条测试。
    seed 固定 = 每次运行切出来的一模一样，方便你对照课文里的数字。
    """
    idx = list(range(len(rows)))
    random.Random(seed).shuffle(idx)        # 用 Random(seed) 而不是 random.seed()，不污染全局
    test_idx = set(idx[:test_size])
    train = [rows[i] for i in range(len(rows)) if i not in test_idx]
    test = [rows[i] for i in range(len(rows)) if i in test_idx]
    return train, test


def label_counts(rows):
    """数一数每类各几条"""
    return Counter(label for _, _, label in rows)


if __name__ == "__main__":
    rows = load_corpus()
    train, test = split_data(rows)
    print("语料共 %d 条" % len(rows))
    print("训练集 %d 条 %s" % (len(train), dict(label_counts(train))))
    print("测试集 %d 条 %s" % (len(test), dict(label_counts(test))))
    print("词典大小：%d 个词" % len(WORD_DICT18))
    print()
    print("分词示例：")
    for num, text, label in rows[:4]:
        print("  %s [%s] %s" % (num, label, tokenize18(text)))
