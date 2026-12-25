# -*- coding: utf-8 -*-
"""
day16_errors.py —— 五个真实报错现场 + 一个"不报错但结果错"的坑
运行：python day16_errors.py
每个现场都用 try/except 抓住，把真实的报错原文打出来
"""
import os
import traceback

LINE = "=" * 64


def show(title, func):
    print(LINE)
    print(title)
    print(LINE)
    try:
        func()
        print("（居然没报错——这本身就是要警惕的信号）")
    except Exception as e:
        print("报错类型：", type(e).__name__)
        print("报错原文：", e)
    print()


# ---------- 坑 A：编码不对 ----------
def a():
    with open(os.path.join("留言", "2026-11-03_006.txt"), encoding="utf-8") as f:
        f.read()


show("坑 A  用 utf-8 去读 GBK 文件", a)


# ---------- 坑 B：路径不存在 ----------
def b():
    for name in os.listdir("留言记录"):
        print(name)


show("坑 B  文件夹名字写错（留言记录 不存在）", b)


# ---------- 坑 C：None 调方法 ----------
def c():
    text = None                      # 相当于 JSON 里的 null
    return text.replace("，", " ")   # 少了 if text is None 的防御


show("坑 C  忘了 None 防御，直接 .replace()", c)


# ---------- 坑 D：普通字典取不存在的键 ----------
def d():
    counts = {"苹果": 3, "退款": 6}
    print(counts["西瓜"])


show("坑 D  用普通字典取一个没出现过的词", d)


# ---------- 坑 E：参数写错 ----------
def e():
    from day16_clean import tokenize
    tokenize("坏果太多了", mode="wordd")


show("坑 E  分词模式拼错一个字母", e)


# ---------- 坑 F：不报错但结果错（最危险） ----------
print(LINE)
print("坑 F  BOM 头：不报错，但字数和判断全被带偏")
print(LINE)
path = os.path.join("留言", "2026-11-05_009.txt")
with open(path, encoding="utf-8") as f:          # 故意用 utf-8，不是 utf-8-sig
    text = f.read()
print("前 3 个字符的编码：", [hex(ord(ch)) for ch in text[:3]])
print("开头是不是 BOM ：", text.startswith("\ufeff"))
print("文本长度        ：", len(text), "（比真实字数多 1）")
print("以『配送』开头吗：", text.startswith("配送"), "← 明明是配送开头，却判 False")
from day16_clean import tokenize
print("按字切前 3 个   ：", tokenize(text, "char")[:3], "← 字频表里混进一个看不见的字符")
print("按词切          ：", tokenize(text))
print("→ 关键词层面侥幸没坏（未知字符被当单字丢掉），")
print("  但字数统计 +1、开头判断失败、字频表里多一个幽灵字符——")
print("  这类错误程序一声不响，只能靠自检或肉眼看出来")
