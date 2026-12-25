# -*- coding: utf-8 -*-
"""
第26课：线性查找（顺序查找）
第三阶段 · 常见算法开篇

本课目标：把第14课摸过的「顺序查找」系统化——
1. 线性查找是什么：从第一个元素开始，一个一个往后比，找到了就停。
2. 数比较次数（steps 计数器），看清最好情况 / 最坏情况。
3. 找不到怎么办：返回 None 或 -1，别让调用方拿到错下标。
4. 找到「全部」匹配：不提前停，把重复元素的下标都收集起来。
5. 边界处理：空列表、单个元素、重复元素。
6. 实战：奶茶店会员核验 + 库存查找助手。

运行命令：python 第26课_线性查找.py
"""

print("=" * 56)
print("第26课 · 线性查找（顺序查找）—— 一个一个往后找")
print("=" * 56)


# ---------------------------------------------------------------
# 第1段：最朴素的线性查找 —— 从头到尾，一个一个比
# ---------------------------------------------------------------
print("\n【第1段】最朴素的线性查找")
print("-" * 56)


def linear_search(items, target):
    """在 items 里从前往后找 target。

    找到了：立刻返回它的下标（编号）。
    没找到：返回 -1（Python 里常用 -1 表示「没找到」）。
    """
    for i in range(len(items)):   # i 从 0 数到 长度-1
        if items[i] == target:    # 当前这个正好是目标
            return i              # 找到就马上返回，不再往后看
    return -1                     # 整个列表看完都没有


menu = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁"]
print("今日菜单：", menu)
for drink in ["柠檬水", "热可可"]:
    pos = linear_search(menu, drink)
    if pos != -1:
        print("  找「%s」→ 在第 %d 个格子（下标 %d）" % (drink, pos + 1, pos))
    else:
        print("  找「%s」→ 没找到（返回 %d）" % (drink, pos))


# ---------------------------------------------------------------
# 第2段：数比较次数 —— 最好情况 vs 最坏情况（承接第14课）
# ---------------------------------------------------------------
print("\n【第2段】数比较次数：同样 answers，代价可能差很多")
print("-" * 56)


def linear_search_count(items, target):
    """边找边数：返回 (下标, 比较次数)。

    steps 计数器必须放在循环外，每比一次 +1（第14课强调过的点）。
    """
    steps = 0
    for i in range(len(items)):
        steps += 1                # 每进一次循环、比一次，就记一次
        if items[i] == target:
            return i, steps
    return -1, steps


nums = [3, 8, 12, 17, 25, 40]
print("清单：", nums, "（共 %d 个数）" % len(nums))
head_pos, head_steps = linear_search_count(nums, 3)     # 第一个就是 → 最好
tail_pos, tail_steps = linear_search_count(nums, 40)    # 最后一个 → 最坏（找到）
miss_pos, miss_steps = linear_search_count(nums, 99)    # 根本没有 → 最坏（没找到）
print("  找 3（就在第一个）：下标 %d，比较 %d 次 ← 最好情况" % (head_pos, head_steps))
print("  找 40（在最后一个）：下标 %d，比较 %d 次" % (tail_pos, tail_steps))
print("  找 99（不存在）：返回 %d，比较 %d 次 ← 最坏情况" % (miss_pos, miss_steps))
print("  结论：目标越靠前越快；最坏要把 n 个全比一遍。")


# ---------------------------------------------------------------
# 第3段：找到「全部」匹配 —— 重复元素不能找到一个就停
# ---------------------------------------------------------------
print("\n【第3段】找全部：列表里有重复目标时，把所有下标都收集起来")
print("-" * 56)


def linear_search_all(items, target):
    """找出所有等于 target 的下标，返回一个列表。

    和第1段不同：这里不提前 return，而是用 result 把每次命中都记下来。
    """
    result = []
    for i in range(len(items)):
        if items[i] == target:
            result.append(i)
    return result


orders = ["珍珠奶茶", "冰美式", "珍珠奶茶", "柠檬水", "珍珠奶茶"]
all_pos = linear_search_all(orders, "珍珠奶茶")
print("下单流水：", orders)
print("  所有「珍珠奶茶」的下标：", all_pos, "共 %d 杯" % len(all_pos))
print("  对比：第1段的 linear_search 只会返回第一个下标 %d" % linear_search(orders, "珍珠奶茶"))


# ---------------------------------------------------------------
# 第4段：边界处理 —— 空列表 / 单个元素 / 重复元素
# ---------------------------------------------------------------
print("\n【第4段】边界测试：空列表、单元素、重复元素都不该崩")
print("-" * 56)

cases = [
    ("空列表", [], "珍珠奶茶"),
    ("单个元素（命中）", ["冰美式"], "冰美式"),
    ("单个元素（落空）", ["冰美式"], "柠檬水"),
    ("全重复（命中）", ["柠檬水", "柠檬水"], "柠檬水"),
]
for name, data, target in cases:
    pos, steps = linear_search_count(data, target)
    print("  %-16s 数据=%-20s 找「%s」→ 下标 %2d，比较 %d 次"
          % (name, str(data), target, pos, steps))
print("  说明：空列表循环一次都不进，steps=0，直接返回 -1，不会报错。")


# ---------------------------------------------------------------
# 第5段：小优化 + 与下一课的铺垫 —— 有序能帮上忙吗？
# ---------------------------------------------------------------
print("\n【第5段】一个思路铺垫：数据有序时，可以提前停")
print("-" * 56)


def linear_search_sorted_early_stop(items, target):
    """前提：items 已经从小到大排好序。

    一旦当前元素 > target，后面的只会更大，不可能再找到 → 提前停。
    """
    steps = 0
    for i in range(len(items)):
        steps += 1
        if items[i] == target:
            return i, steps
        if items[i] > target:      # 有序才敢这么写
            return -1, steps
    return -1, steps


prices = [8, 10, 12, 16, 20]      # 已按价格从低到高排好
pos, steps = linear_search_sorted_early_stop(prices, 9)
print("已排序价格：", prices)
print("  找 9（不存在）：返回 %d，只比了 %d 次就停（发现 10>9 就断定后面没有）" % (pos, steps))
pos2, steps2 = linear_search_count(prices, 9)
print("  普通线性查找找 9：比较 %d 次，要把 5 个全比完" % steps2)
print("  注意：这个优化依赖「已经排好序」；无序时不能用。")
print("  下一课《二分查找》会把「有序 + 每次砍一半」用到极致。")


# ---------------------------------------------------------------
# 第6段：实战 —— 会员核验 + 库存查找助手
# ---------------------------------------------------------------
print("\n【第6段】实战：奶茶店会员核验 + 库存查找助手")
print("-" * 56)

members = ["小明", "小红", "阿强", "丽丽"]


def check_member(name, member_list):
    """核验会员：找到报欢迎，没找到提示注册。"""
    pos, steps = linear_search_count(member_list, name)
    if pos != -1:
        return "欢迎回来，%s（第 %d 位会员，核对 %d 次）" % (name, pos + 1, steps)
    return "未查到 %s，可免费注册（核对 %d 次）" % (name, steps)


for who in ["小红", "路人甲"]:
    print("  " + check_member(who, members))

stock = [
    ["珍珠奶茶", 12.0, 20],
    ["冰美式", 10.0, 15],
    ["柠檬水", 8.0, 0],   # 卖完了
]


def find_in_stock(name, goods):
    """在库存表里按名字找一行；返回 (单价, 库存) 或 None。"""
    for row in goods:             # row 是形如 [名字, 单价, 库存] 的一行
        if row[0] == name:
            return row[1], row[2]
    return None


for name in ["冰美式", "柠檬水", "热可可"]:
    info = find_in_stock(name, stock)
    if info is None:
        print("  库存查「%s」→ 无此商品" % name)
    elif info[1] == 0:
        print("  库存查「%s」→ 单价 %.1f 元，已售罄" % (name, info[0]))
    else:
        print("  库存查「%s」→ 单价 %.1f 元，剩 %d 份" % (name, info[0], info[1]))

print("\n" + "=" * 56)
print("本课完：线性查找 = 从头到尾逐个比，找到就停；数次数看最好/最坏。")
print("=" * 56)
