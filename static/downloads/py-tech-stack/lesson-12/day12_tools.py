# -*- coding: utf-8 -*-
"""day12_tools.py —— 我自己写的“工具箱”模块（第 12 课配套）

这个文件本身不是什么高级东西：它就是一个普通的 .py 文件。
但它被别的文件 import 时，就变成了一个“模块”。
里面装的是第 8 课的运费函数 + 第 11 课的洗菜函数，原封不动搬过来。
"""

# 模块级变量：给工具箱挂个版本号，外面可以 day12_tools.VERSION 取到
VERSION = "1.0"


# 这一行写在“缩进之外”，所以模块一被加载就会执行。
# 它只在【第一次】import 时打印一次，后面再 import 不会再打印（模块缓存）。
print("【加载提示】day12_tools 模块被加载了")


def clean_text(text):
    """第 11 课的七步洗菜法：把脏文本洗成干净的一句话。"""
    # 第 0 步：None 防御。JSON 里的 null 读进来是 None，None 没有 strip 方法
    if text is None:
        return ""
    # 第 1 步：摘掉两头的空白（空格 / 全角空格 / 换行 / Tab）
    text = text.strip()
    # 第 2 步：中文标点换成空格（不能直接删，删了会把两个词粘死）
    for ch in "，。！？；：、“”‘’（）《》":
        text = text.replace(ch, " ")
    # 第 3 步：英文标点换成空格
    for ch in ",.!?;:\"'()":
        text = text.replace(ch, " ")
    # 第 4 步：换行、Tab、全角空格统一成普通空格
    text = text.replace("\n", " ").replace("\t", " ").replace("\u3000", " ")
    # 第 5 步：统一小写（中文没大小写，调了也没副作用）
    text = text.lower()
    # 第 6 步：按空白切开再粘回去，连续多个空格被压成一个
    return " ".join(text.split())


def shipping_fee(weight, is_remote=False, is_vip=False):
    """第 8 课的快递费函数：首重 8 元，1~3kg 每 kg 加 3 元，超过 3kg 每 kg 加 2 元。"""
    if weight <= 1:
        fee = 8.0
    elif weight <= 3:
        fee = 8.0 + (weight - 1) * 3
    else:
        fee = 8.0 + 2 * 3 + (weight - 3) * 2
    if is_remote:          # 偏远地区加 5 元
        fee = fee + 5
    if is_vip:             # 会员八折
        fee = fee * 0.8
    return round(fee, 2)   # 算钱必须 round，防浮点数尾巴


def yuan(x):
    """把数字变成带两位小数的文字，方便拼进 print。"""
    return "%.2f 元" % x
