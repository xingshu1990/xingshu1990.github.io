# -*- coding: utf-8 -*-
"""
day16_clean.py —— 第 16 课：清洗 + 分词的"工具箱"
本文件只放函数，不跑主流程；可以被 day16_report.py import 复用。
运行：python day16_clean.py   （单独运行时只做自测演示）
"""
import os

# ---------- 1. 停用词：从文件读，不从代码里写死 ----------
HERE = os.path.dirname(os.path.abspath(__file__))


def load_stopwords(path=None):
    """一行一个词读进 set；文件不存在就返回空集合（不让程序崩）"""
    path = path or os.path.join(HERE, "停用词.txt")
    if not os.path.exists(path):
        print("警告：没找到停用词表，本次不过滤停用词")
        return set()
    words = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if w:                       # 跳过空行
                words.add(w)
    return words


STOPWORDS = load_stopwords()


# ---------- 2. 清洗：第 11 课 clean_text 的升级版 ----------
CN_PUNCT = "，。！？；：、“”‘’（）《》【】…—～·〈〉「」『』"
EN_PUNCT = ",.!?;:\"'()[]{}<>/\\|-_=+*&^%$#@~`"


def clean_text(text):
    """把脏文本洗成"干净的一段话"：去空白 → 标点换空格 → 转小写 → 压空格"""
    if text is None:                     # 第一行永远是 None 防御
        return ""
    text = text.replace("\u3000", " ")   # 全角空格 → 半角空格
    for p in CN_PUNCT:
        text = text.replace(p, " ")      # 中文标点换成空格（不能直接删！）
    for p in EN_PUNCT:
        text = text.replace(p, " ")
    text = text.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    text = text.lower()                  # 统一小写，A1024 → a1024
    return " ".join(text.split())        # 连续空格压成一个


# ---------- 3. 词典：决定"什么算一个词" ----------
WORD_DICT = {
    "团长", "苹果", "自提点", "坏果", "退款", "蔬菜", "新鲜", "缺货", "配送",
    "包装", "鸡蛋", "补发", "水果", "质量", "价格", "建议", "无接触", "订单",
    "服务", "回复", "点赞", "小区", "门口", "提前", "到账", "压坏", "太慢",
    "太远", "很快", "很好", "一般", "便宜", "凉了", "烂了", "没动静",
    "什么时候", "为什么",
}


# ---------- 4. 分词：正向最大匹配 ----------
def max_match(text, word_dict=WORD_DICT, max_len=4):
    """从当前位置往最长试，命中就整块切走；都不中就当单字"""
    tokens = []
    i = 0
    while i < len(text):
        matched = None
        for size in range(min(max_len, len(text) - i), 0, -1):
            piece = text[i:i + size]
            if piece in word_dict:
                matched = piece
                break
        if matched:
            tokens.append(matched)
            i += len(matched)
        else:
            tokens.append(text[i])
            i += 1
    return tokens


# ---------- 5. 过滤：只留"有信息量"的词 ----------
def is_meaningful(token):
    """长度≥2、不是纯数字、不在停用词表里 → 才算关键词"""
    if len(token) < 2:
        return False
    if token.isdigit():
        return False
    if token in STOPWORDS:
        return False
    return True


def tokenize(text, mode="word"):
    """一条原始文本 → 一串干净关键词。mode: word(词典) / char(按字) / bigram(二元)"""
    text = clean_text(text)
    tokens = []
    for chunk in text.split():           # 先按空格分段（标点已变成空格）
        if mode == "word":
            tokens.extend(max_match(chunk))
        elif mode == "char":
            tokens.extend(list(chunk))
        elif mode == "bigram":
            tokens.extend([chunk[i:i + 2] for i in range(len(chunk) - 1)])
        else:
            raise ValueError("mode 只能是 word / char / bigram，收到：" + str(mode))
    if mode == "char":
        return tokens                   # 字频统计要保留单字，不过滤
    return [t for t in tokens if is_meaningful(t)]


# ---------- 6. 单独运行时的自测演示 ----------
if __name__ == "__main__":
    print("停用词表载入：%d 个" % len(STOPWORDS))
    raw = "　　团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。　"
    print("原文  ：", raw)
    print("清洗后：", clean_text(raw))
    print("分词  ：", tokenize(raw))
    print()
    print("三种切法对比（同一句）：")
    s = "坏果太多了要退款"
    for m in ("word", "char", "bigram"):
        print("  %-7s → %s" % (m, tokenize(s, m)))
