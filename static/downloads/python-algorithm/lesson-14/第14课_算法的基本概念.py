# -*- coding: utf-8 -*-
"""第14课 算法的基本概念 —— 奶茶店「找东西」实验室

核心思想：同一件事可以有多种做法（算法）。做法不同，结果一样，
但「检查了多少次」差别很大。本课用数次数代替掐秒表，为下一课时间复杂度打底。

运行：python 第14课_算法的基本概念.py
"""

# ============ 【1】算法是什么：一套明确的步骤 ============
print("【1】算法 = 解决问题的一套明确步骤（像菜谱）")
print("   做一杯奶茶：拿杯子 → 加珍珠 → 倒奶茶 → 封口 → 交给客人")
print("   程序里的算法：把「找订单 / 找最贵」写成一步一步的 Python 指令")
print()

# 数据：奶茶店今天的订单本（列表，第 07 课）与价目表（字典，第 07 课）
drinks = ["柠檬水", "冰美式", "珍珠奶茶", "热可可", "抹茶拿铁"]
price_book = {
    "柠檬水": 8.0,
    "冰美式": 10.0,
    "珍珠奶茶": 12.0,
    "热可可": 15.0,
    "抹茶拿铁": 16.0,
}


# ============ 【2】算法 A：从头到尾一个个找（顺序查找） ============
def find_by_scan(items, target):
    """顺序查找：拿起第一个看是不是，不是再看下一个。
    返回（第几个找到，比较了几次）；没找到返回（-1, 比较次数）。
    """
    steps = 0                      # 计数器：记录「看一眼」的次数
    for i in range(len(items)):    # range 含头不含尾（第 05 课）
        steps += 1                 # 每看一个杯子，步数加 1
        if items[i] == target:     # == 比较，不是赋值（第 03 课）
            return i, steps        # 找到，立刻结束（return，第 06 课）
    return -1, steps               # 全看完都没有，返回 -1 表示没找到


print("【2】算法 A：顺序查找（订单本从头翻到尾）")
for target in ["抹茶拿铁", "柠檬水", "橘子汽水"]:
    pos, steps = find_by_scan(drinks, target)
    if pos == -1:
        print("   找「%s」：没找到，看了 %d 次" % (target, steps))
    else:
        print("   找「%s」：第 %d 个，看了 %d 次" % (target, pos + 1, steps))
print()


# ============ 【3】算法 B：按名字直接查价目表（字典查找） ============
def find_by_name(book, name):
    """按名字查字典：像通讯录按姓名找电话，不用从头翻。
    这里数的是「我们写的查找动作」次数：一次 get 就是一次。
    """
    price = book.get(name)         # 有就给价格，没有就给 None（第 07 课）
    return price, 1                # 不管多少钱，都只查了 1 次


print("【3】算法 B：按名字查字典（像按姓名翻通讯录）")
for target in ["抹茶拿铁", "橘子汽水"]:
    price, steps = find_by_name(price_book, target)
    if price is None:
        print("   查「%s」：没找到，查了 %d 次" % (target, steps))
    else:
        print("   查「%s」：%.1f 元，查了 %d 次" % (target, price, steps))
print("   同样找一杯饮品：A 最多看 5 次，B 只查 1 次。")
print()


# ============ 【4】同一任务两种写法：找最贵的一杯 ============
prices = [12.0, 10.0, 15.0, 8.0, 16.0]


def max_by_pairs(values):
    """笨办法：任意两杯都比一比，记下每对里更贵的，最后取最大。"""
    steps = 0
    best = values[0]
    for i in range(len(values)):
        for j in range(i + 1, len(values)):   # j 从 i+1 开始，不重复比自己
            steps += 1
            if values[i] > values[j]:
                bigger = values[i]
            else:
                bigger = values[j]
            if bigger > best:
                best = bigger
    return best, steps


def max_by_scan(values):
    """聪明办法：擂台法。先设第一个为擂主，后面的逐个挑战，输了就下台。"""
    if not values:                 # 边界：空列表没有擂主，直接返回
        return None, 0
    steps = 0
    champion = values[0]
    for v in values[1:]:           # 从第 2 个开始（切片，第 08 课）
        steps += 1
        if v > champion:
            champion = v           # 挑战成功，换擂主
    return champion, steps


print("【4】找最贵：笨办法 vs 擂台法（结果一样，步数差很多）")
best1, steps1 = max_by_pairs(prices)
best2, steps2 = max_by_scan(prices)
print("   两两都比：最贵 %.1f 元，比较了 %d 次" % (best1, steps1))
print("   擂台法：  最贵 %.1f 元，比较了 %d 次" % (best2, steps2))

prices10 = [12.0, 10.0, 15.0, 8.0, 16.0, 9.0, 11.0, 13.0, 14.0, 17.0]
best3, steps3 = max_by_pairs(prices10)
best4, steps4 = max_by_scan(prices10)
print("   10 杯时：两两都比 %d 次，擂台法 %d 次（数据越多差距越大）" % (steps3, steps4))
print()


# ============ 【5】最坏情况与边界：找不到、空列表、只有一个 ============
print("【5】最坏情况与边界")
print("   顺序查找「橘子汽水」（不在本里）：看满 %d 次才确定没有" % find_by_scan(drinks, "橘子汽水")[1])
print("   空列表找最贵：%s，比较 0 次" % str(max_by_scan([])[0]))
print("   只有 1 杯找最贵：%.1f 元，比较 %d 次" % max_by_scan([8.0]))
print("   结论：算法必须考虑『没有』『只有 1 个』这种边界，不能只测一种情况。")
print()


# ============ 【6】综合实战：今日收银助手 ============
def daily_report(order_list):
    """给定订单列表 [(名字, 单价, 杯数)]，用小票格式打印今日营业摘要。"""
    total = 0.0                    # 累加器（第 05 课）
    cups = 0
    print("=" * 30)
    print("奶茶小店 · 今日营业摘要")
    print("=" * 30)
    for name, price, count in order_list:   # 依次拆出三个值（第 07 课列表）
        subtotal = price * count
        total += subtotal
        cups += count
        print("   %s  %.1f x %d = %.1f 元" % (name, price, count, subtotal))
    top_price, top_steps = max_by_scan(prices)   # 用擂台法找最贵单价
    print("-" * 30)
    print("   共 %d 杯，营业额 %.1f 元" % (cups, total))
    print("   今日最贵单品：%.1f 元（擂台法只比了 %d 次）" % (top_price, top_steps))
    query, query_steps = find_by_name(price_book, "珍珠奶茶")
    print("   查「珍珠奶茶」单价：%.1f 元（按名字查了 %d 次）" % (query, query_steps))


orders = [
    ("珍珠奶茶", 12.0, 2),
    ("冰美式", 10.0, 1),
    ("柠檬水", 8.0, 3),
]
daily_report(orders)
