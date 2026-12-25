# -*- coding: utf-8 -*-
"""
第28课 · 冒泡排序
核心：相邻两两比，大的往右「冒」一格；一轮结束，当前最大的数到最右。
承接第 27 课二分查找：二分要求「已有序」，冒泡就是把乱序数据排成有序的来源。
"""
import timeit

print("=" * 60)
print("第28课 · 冒泡排序：相邻两两比，大的往右冒")
print("=" * 60)


# ============================================================
# 第 1 段：生活化引入 —— 给奶茶价目牌排队
# ============================================================
print("\n【第 1 段】生活化引入：给奶茶价目牌排队")
print("-" * 60)
print("货架上 5 杯奶茶的价格乱着放：[5, 3, 8, 4, 2]（单位：十元）")
print("怎么排成从小到大？最笨也最稳的办法：")
print("  从左往右，挨着的两杯比一比，贵的就往右挪一格。")
print("  一遍走下来，最贵的那杯一定被「冒」到了最右边。")
print("  再走一遍，第二贵的到位……重复几遍就排好了。")
print("这就是冒泡排序（bubble sort）：像水里的气泡，大的一个个往上（右）冒。")


# ============================================================
# 第 2 段：标准冒泡排序 —— 完整实现 + 数比较/交换次数
# ============================================================
print("\n【第 2 段】标准冒泡排序：完整实现 + 数次数")
print("-" * 60)


def bubble_sort(items):
    """把 items 原地排成从小到大；返回 (比较次数, 交换次数)。
    items 可以是数字列表，也可以是元组列表（按第 0 项比）。"""
    n = len(items)
    compares = 0                       # 比了多少次
    swaps = 0                          # 换了多少次
    # 外层：走 n-1 轮。每轮把「当前未排好区」里最大的数冒到最右。
    for i in range(n - 1):
        # 内层：相邻两两比。右边 i 个已经排好，不再参与。
        for j in range(n - 1 - i):
            compares += 1
            if items[j] > items[j + 1]:        # 左边比右边大 → 顺序错了
                items[j], items[j + 1] = items[j + 1], items[j]  # 交换
                swaps += 1
    return compares, swaps


prices = [5, 3, 8, 4, 2]
c, s = bubble_sort(prices)
print("原始数据 [5, 3, 8, 4, 2]")
print("排好之后：", prices)
print("比较次数：", c, " 交换次数：", s)


# ============================================================
# 第 3 段：逐轮演示 —— 看每一轮谁冒到了最右
# ============================================================
print("\n【第 3 段】逐轮演示：每一轮谁冒到了最右？")
print("-" * 60)


def bubble_sort_show(items):
    """每走完一轮就打印一次，看清「最大数到位」的过程。"""
    n = len(items)
    a = items[:]                       # 复制一份，不动原数据
    print("开始：", a)
    for i in range(n - 1):
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
        print("第 %d 轮后：" % (i + 1), a, " ← 第 %d 大的数到位" % (i + 1))
    return a


bubble_sort_show([5, 3, 8, 4, 2])


# ============================================================
# 第 4 段：最好情况 / 最坏情况 + 提前收工优化
# ============================================================
print("\n【第 4 段】最好情况 / 最坏情况 + 提前收工优化")
print("-" * 60)

# 最坏：完全逆序，每次比较都要交换
worst = [5, 4, 3, 2, 1]
cw, sw = bubble_sort(worst[:])
print("最坏（逆序 [5,4,3,2,1]）：比较 %d 次，交换 %d 次" % (cw, sw))

# 最好：已经有序，标准版仍傻傻比完；交换 0 次
best = [1, 2, 3, 4, 5]
cb, sb = bubble_sort(best[:])
print("最好（已序 [1,2,3,4,5]）：标准版比较 %d 次，交换 %d 次" % (cb, sb))


def bubble_sort_early(items):
    """优化版：某一轮一次都没交换，说明已经有序，直接提前收工。"""
    n = len(items)
    compares = 0
    rounds = 0
    for i in range(n - 1):
        rounds += 1
        swapped = False                # 这一轮有没有换过
        for j in range(n - 1 - i):
            compares += 1
            if items[j] > items[j + 1]:
                items[j], items[j + 1] = items[j + 1], items[j]
                swapped = True         # 换过了
        if not swapped:                # 一轮没换 → 已经有序
            break
    return compares, rounds


ce, re = bubble_sort_early(best[:])
print("最好（已序）：优化版比较 %d 次，只走了 %d 轮就收工" % (ce, re))
ce2, re2 = bubble_sort_early(worst[:])
print("最坏（逆序）：优化版比较 %d 次，走了 %d 轮" % (ce2, re2))
print("结论：冒泡比较次数固定约 n(n-1)/2，与数据初始顺序无关（优化只省掉有序时的空转）。")


# ============================================================
# 第 5 段：边界情况 + 稳定性
# ============================================================
print("\n【第 5 段】边界情况 + 稳定性")
print("-" * 60)

for case in ([], [9], [3, 3, 1, 3]):
    a = case[:]
    c, s = bubble_sort(a)
    print("输入", case, "→ 输出", a, "（比较 %d 次，交换 %d 次）" % (c, s))

# 稳定性：价格相同的两杯，排完还要保持原来的先后顺序
menu_tie = [(10, "柠檬水A"), (10, "柠檬水B"), (8, "冰美式"), (10, "柠檬水C")]
bubble_sort(menu_tie)
print("稳定性测试（只按价格排）：", menu_tie)
print("→ 价格都是 10 的 A、B、C 顺序没被打乱，冒泡是「稳定」排序。")


# ============================================================
# 第 6 段：实战 —— 价目表排序 + 用第27课二分查找按价格找饮品
# ============================================================
print("\n【第 6 段】实战：价目表从便宜到贵 + 二分查找")
print("-" * 60)

menu = [(16, "珍珠奶茶"), (12, "冰美式"), (10, "柠檬水"),
        (15, "热可可"), (20, "芋泥波波")]
print("原始价目表：", menu)
bubble_sort(menu)
print("按价格排好后：", menu)


def binary_search_by_price(sorted_menu, target):
    """承接第27课：在按价格升序的价目表里二分找 target 价格。"""
    low, high, steps = 0, len(sorted_menu) - 1, 0
    while low <= high:
        steps += 1
        mid = (low + high) // 2
        price = sorted_menu[mid][0]
        if price == target:
            return sorted_menu[mid], steps
        elif price < target:
            low = mid + 1
        else:
            high = mid - 1
    return None, steps


for t in (15, 13):
    found, steps = binary_search_by_price(menu, t)
    if found:
        print("查 %d 元 → %s，比较 %d 次" % (t, found[1], steps))
    else:
        print("查 %d 元 → 没有这个价位，比较 %d 次" % (t, steps))

# 性能小观察：冒泡 vs 内置 sorted（一次实测，数字会随机波动，只看量级）
data = list(range(200, 0, -1))          # 200 个逆序数
t_bubble = timeit.timeit(lambda: bubble_sort(data[:]), number=10)
t_builtin = timeit.timeit(lambda: sorted(data[:]), number=10)
print("性能观察（逆序 200 个数，各跑 10 次，仅一次实测有波动）：")
print("  冒泡排序 %.5f 秒 vs 内置 sorted %.5f 秒" % (t_bubble, t_builtin))
print("  内置 sorted 更快：冒泡 O(n²)，sorted 底层是更聪明的 Timsort。")
print("=" * 60)
