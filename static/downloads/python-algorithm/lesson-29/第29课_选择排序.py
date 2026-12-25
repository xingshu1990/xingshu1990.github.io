# -*- coding: utf-8 -*-
"""
第29课 · 选择排序
核心：每一轮从「还没排好的部分」里挑一个最小的，放到最前面。
承接第 28 课冒泡排序：冒泡是相邻两两换、大的往右冒；选择是每轮挑最小、放到左边。
两者都是 O(n²)，但选择排序交换次数更少（最多 n-1 次）。
"""
import timeit

print("=" * 60)
print("第29课 · 选择排序：每轮挑一个最小的，放到前面")
print("=" * 60)


# ============================================================
# 第 1 段：生活化引入 —— 给奶茶价目牌排队
# ============================================================
print("\n【第 1 段】生活化引入：给奶茶价目牌排队")
print("-" * 60)
print("货架上 5 杯奶茶的价格乱着放：[5, 3, 8, 4, 2]（单位：十元）")
print("冒泡排序的做法：挨着的两杯比，贵的往右挪一格，一格格把大的冒到右边。")
print("选择排序换个思路，更像是「挑人排队」：")
print("  第 1 轮：从 5 杯里挑最便宜的（2），放到最左边第 1 个位置。")
print("  第 2 轮：从剩下 4 杯里挑最便宜的（3），放到第 2 个位置。")
print("  ……每轮只挑一次、只换一次，左边就慢慢排好一截。")
print("这就是选择排序（selection sort）：每轮选一个最小的，放到未排序区的最前面。")


# ============================================================
# 第 2 段：标准选择排序 —— 完整实现 + 数比较/交换次数
# ============================================================
print("\n【第 2 段】标准选择排序：完整实现 + 数次数")
print("-" * 60)


def selection_sort(items):
    """把 items 原地排成从小到大；返回 (比较次数, 交换次数)。"""
    n = len(items)
    compares = 0                       # 比了多少次
    swaps = 0                          # 换了多少次
    # 外层：走 n-1 轮。前 i 个位置已经排好，从第 i 位开始挑。
    for i in range(n - 1):
        min_idx = i                    # 假设当前位置就是最小的
        # 内层：在 [i+1, n) 里找真正最小的下标
        for j in range(i + 1, n):
            compares += 1
            if items[j] < items[min_idx]:   # 找到更小的，记下它的位置
                min_idx = j
        # 一轮结束：把找到的最小值和第 i 位交换（只有真换了才计数）
        if min_idx != i:
            items[i], items[min_idx] = items[min_idx], items[i]
            swaps += 1
    return compares, swaps


prices = [5, 3, 8, 4, 2]
c, s = selection_sort(prices)
print("原始数据 [5, 3, 8, 4, 2]")
print("排好之后：", prices)
print("比较次数：", c, " 交换次数：", s)
print("对比冒泡：同样 5 个数，冒泡比 10 次换 7 次；选择比 10 次只换 3 次。")


# ============================================================
# 第 3 段：逐轮演示 —— 看每一轮挑出谁、放到哪
# ============================================================
print("\n【第 3 段】逐轮演示：每一轮挑出谁、放到前面？")
print("-" * 60)


def selection_sort_show(items):
    """每走完一轮就打印一次，看清「挑最小→放到前面」的过程。"""
    n = len(items)
    a = items[:]                       # 复制一份，不动原数据
    print("开始：", a)
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            if a[j] < a[min_idx]:
                min_idx = j
        picked = a[min_idx]            # 这一轮挑出来的最小值
        if min_idx != i:
            a[i], a[min_idx] = a[min_idx], a[i]
        print("第 %d 轮：挑出 %d（原在位置 %d）→ 放到位置 %d：%s"
              % (i + 1, picked, min_idx, i, a))
    return a


selection_sort_show([5, 3, 8, 4, 2])


# ============================================================
# 第 4 段：最好最坏 + 与冒泡对比 —— 比较次数固定，交换次数更少
# ============================================================
print("\n【第 4 段】最好最坏 + 与冒泡对比")
print("-" * 60)

# 冒泡排序（第28课）搬过来做对照
def bubble_sort(items):
    n = len(items)
    compares = swaps = 0
    for i in range(n - 1):
        for j in range(n - 1 - i):
            compares += 1
            if items[j] > items[j + 1]:
                items[j], items[j + 1] = items[j + 1], items[j]
                swaps += 1
    return compares, swaps


worst = [5, 4, 3, 2, 1]                # 逆序
best = [1, 2, 3, 4, 5]                 # 已序
for name, data in (("最坏逆序", worst), ("最好已序", best)):
    cs, ss = selection_sort(data[:])
    cb, sb = bubble_sort(data[:])
    print("%s：选择 比%d换%d | 冒泡 比%d换%d" % (name, cs, ss, cb, sb))
print("结论：选择排序比较次数固定 n(n-1)/2=10，与初始顺序无关（这点跟冒泡一样）。")
print("但交换次数：选择最多 n-1=4 次、且已序时 0 次；冒泡最坏能到 10 次。")
print("所以选择排序「挪动数据」的次数更少——数据块很大时，这个差别很值钱。")


# ============================================================
# 第 5 段：边界情况 + 稳定性（选择排序不稳定）
# ============================================================
print("\n【第 5 段】边界情况 + 稳定性")
print("-" * 60)

for case in ([], [9], [3, 3, 1, 3]):
    a = case[:]
    c, s = selection_sort(a)
    print("输入", case, "→ 输出", a, "（比较 %d 次，交换 %d 次）" % (c, s))

# 稳定性：价格相同的两杯，排完是否保持原来的先后顺序
# 用带编号的元组，按价格排（只比第 0 项）
menu_tie = [(10, "柠檬水A"), (10, "柠檬水B"), (8, "冰美式"), (10, "柠檬水C")]


def selection_sort_by_price(items):
    """按元组第 0 项（价格）排序的选择排序版本。"""
    n = len(items)
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            if items[j][0] < items[min_idx][0]:
                min_idx = j
        if min_idx != i:
            items[i], items[min_idx] = items[min_idx], items[i]
    return items


selection_sort_by_price(menu_tie)
print("稳定性测试（只按价格排）：", menu_tie)
print("→ 原本 A 在 B 前面；排完后 B 跑到了 A 前面，顺序被打乱。")
print("→ 选择排序是「不稳定」排序；冒泡是稳定的。这是两者的关键区别。")


# ============================================================
# 第 6 段：实战 —— 价目表排序 + 用第27课二分查找按价格找饮品
# ============================================================
print("\n【第 6 段】实战：价目表从便宜到贵 + 二分查找")
print("-" * 60)

menu = [(16, "珍珠奶茶"), (12, "冰美式"), (10, "柠檬水"),
        (15, "热可可"), (20, "芋泥波波")]
print("原始价目表：", menu)
selection_sort_by_price(menu)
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

# 性能小观察：选择 vs 冒泡 vs 内置 sorted（一次实测，数字会随机波动，只看量级）
data = list(range(200, 0, -1))          # 200 个逆序数
t_sel = timeit.timeit(lambda: selection_sort(data[:]), number=10)
t_bub = timeit.timeit(lambda: bubble_sort(data[:]), number=10)
t_builtin = timeit.timeit(lambda: sorted(data[:]), number=10)
print("性能观察（逆序 200 个数，各跑 10 次，仅一次实测有波动）：")
print("  选择 %.5f 秒 | 冒泡 %.5f 秒 | 内置 sorted %.5f 秒" % (t_sel, t_bub, t_builtin))
print("  选择比冒泡交换少，但都是 O(n²)；sorted 底层是更聪明的 Timsort，最快。")
print("=" * 60)
