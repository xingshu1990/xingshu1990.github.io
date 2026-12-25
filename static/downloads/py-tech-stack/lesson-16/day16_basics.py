# -*- coding: utf-8 -*-
"""
day16_basics.py —— 第 16 课零件演示（八个小节，每节只讲一件事）
运行：python day16_basics.py
"""
import os
from collections import Counter

LINE = "=" * 62


# ============ 第 1 节：为什么 split() 对中文没用 ============
print(LINE)
print("第 1 节  split() 对中文失效现场")
print(LINE)

cn = "团长你好我订的苹果什么时候到"
print("原文        ：", cn)
print("split() 结果：", cn.split())
print("切出几个词  ：", len(cn.split()))
print("→ 中文词与词之间没有空格，split() 只能切出 1 个整体")

en = "the apple is not fresh"
print()
print("英文原文    ：", en)
print("split() 结果：", en.split())
print("切出几个词  ：", len(en.split()))
print("→ 英文天生带空格，split() 直接可用；中文必须另想办法")


# ============ 第 2 节：按字切 + 二元组（2-gram） ============
print()
print(LINE)
print("第 2 节  按字切 与 2-gram")
print(LINE)

s = "要退款"
print("原句        ：", s)
print("按字切      ：", list(s), "→ 每个字一个词，切太碎")
print("2-gram      ：", [s[i:i + 2] for i in range(len(s) - 1)],
      "→ 两两相邻，能保住『退款』")
print("3-gram      ：", [s[i:i + 3] for i in range(len(s) - 2)])


# ============ 第 3 节：正向最大匹配分词（手写，不用装库） ============
print()
print(LINE)
print("第 3 节  正向最大匹配分词（词典法）")
print(LINE)

# 一个小词典：只放"我们关心"的词，够用就行
WORD_DICT = {
    "团长", "苹果", "自提点", "坏果", "退款", "蔬菜", "新鲜", "缺货", "配送",
    "包装", "鸡蛋", "补发", "水果", "质量", "价格", "建议", "无接触", "订单",
    "服务", "回复", "点赞", "小区", "门口", "今天", "昨天", "下次", "申请",
    "麻烦", "谢谢", "什么时候", "提前", "到账", "压坏", "强烈", "增加",
    "能不能", "太慢", "太远", "很快", "很好", "一般", "便宜", "凉了", "烂了",
    "一半", "一天", "两天", "五点", "七点", "一盒", "三个", "一个", "动静",
}


def max_match(text, word_dict, max_len=4):
    """正向最大匹配：从当前位置往最长试，命中就切走"""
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
            tokens.append(text[i])      # 词典里没有 → 单字兜底
            i += 1
    return tokens


demo = "坏果太多了要退款"
print("原句        ：", demo)
print("最大匹配结果：", max_match(demo, WORD_DICT))
print("→ 词典里有『坏果』『退款』，就被整块切下来")

demo2 = "今天的水果很新鲜"
print()
print("原句        ：", demo2)
print("最大匹配结果：", max_match(demo2, WORD_DICT))
print("→ 词典里没有『很』，就退成单字『很』")


# ============ 第 4 节：停用词 ============
print()
print(LINE)
print("第 4 节  停用词表：把没信息量的词扔掉")
print(LINE)

STOPWORDS = {
    "的", "了", "我", "你", "他", "她", "是", "在", "有", "和", "就", "都",
    "也", "还", "吗", "呢", "吧", "啊", "呀", "什么", "时候", "一个", "一点",
    "可以", "能", "要", "说", "到", "太", "很", "不", "没", "这", "那", "就",
    "今天", "昨天", "下次", "谢谢", "麻烦", "申请", "一天", "两天", "一盒",
    "三个", "五点", "七点", "一半", "动静", "能不能", "什么",
}

raw = max_match("今天的蔬菜很新鲜谢谢团长", WORD_DICT)
print("分词后      ：", raw)
print("去停用词后  ：", [t for t in raw if t not in STOPWORDS])


# ============ 第 5 节：Counter —— 现成的计分板 ============
print()
print(LINE)
print("第 5 节  Counter：一行顶过去十行")
print(LINE)

tokens = ["退款", "苹果", "退款", "配送", "退款", "苹果", "团长"]
print("词列表      ：", tokens)

# 老办法（第 6 课学的字典计数）
old = {}
for t in tokens:
    old[t] = old.get(t, 0) + 1
print("老办法 dict ：", old)

# 新办法
c = Counter(tokens)
print("Counter     ：", c)
print("退款 出现   ：", c["退款"])
print("不存在的词  ：", c["西瓜"], "← 不报 KeyError，直接给 0")
print("Top2        ：", c.most_common(2), "← 返回列表套元组")
print("总词数      ：", sum(c.values()))
print("不同词数    ：", len(c))


# ============ 第 6 节：占比与覆盖率（本课两个数学指标） ============
print()
print(LINE)
print("第 6 节  占比 与 覆盖率")
print(LINE)

total = sum(c.values())
for word, n in c.most_common(3):
    share = n / total * 100
    print("%-6s 次数 %d  占比 %d/%d = %.1f%%" % (word, n, n, total, share))

print()
print("覆盖率 = 含这个词的留言条数 ÷ 总条数")
docs = ["要退款", "苹果坏了要退款", "配送太慢", "退款到账了吗"]
hit = 0
for d in docs:
    if "退款" in d:
        hit += 1
print("4 条留言里有 %d 条提到『退款』→ 覆盖率 %d/4 = %.0f%%" % (hit, hit, hit / 4 * 100))


# ============ 第 7 节：编码兜底读文件 ============
print()
print(LINE)
print("第 7 节  一个文件三种编码，怎么都能读开")
print(LINE)


def read_text_safe(path):
    """按 utf-8-sig → utf-8 → gbk 顺序试，哪个通用哪个"""
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(errors=replace)"


for name in ("2026-11-01_001.txt", "2026-11-03_006.txt", "2026-11-05_009.txt"):
    path = os.path.join("留言", name)
    text, enc = read_text_safe(path)
    print("%s  用 %-9s 读开，%d 字" % (name, enc, len(text)))
    print("   内容：", repr(text[:18]))


# ============ 第 8 节：一条留言 → 一个词袋 ============
print()
print(LINE)
print("第 8 节  词袋（bag of words）：把一句话变成一个计数器")
print(LINE)

sentence = "苹果坏了要退款苹果不新鲜"
bag = Counter(max_match(sentence, WORD_DICT))
print("原句  ：", sentence)
print("词袋  ：", dict(bag))
print("→ 顺序被丢掉，只剩『哪个词出现几次』——这就是 NLP 的第一步")
