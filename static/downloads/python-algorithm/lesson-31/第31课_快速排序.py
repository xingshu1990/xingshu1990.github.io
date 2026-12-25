# -*- coding: utf-8 -*-
"""
第31课 · 快速排序
核心：分治——挑一个基准数(pivot)，把比它小的挪到左边、比它大的挪到右边（分区 partition），
     再对左右两边重复同样的事（递归），直到每段只剩一个数。平均 O(n log n)。
承接第 26—30 课：查找 + 冒泡/选择/插入三种 O(n²) 排序已完成；这是第一个突破 O(n²) 的排序，为归并排序打底。
"""
import timeit

print("=" * 60)
print("第31课 · 快速排序：挑基准分两堆，每堆再分，直到排好")
print("=" * 60)


# ============================================================
# 第 1 段：生活化引入 —— 按身高排队 / 分堆整理
# ============================================================
print("\n【第 1 段】生活化引入：给一群人按身高排队")
print("-" * 60)
print("老师给一排学生按身高排队，最快的办法不是从头一个个比（那是插入排序）：")
print("  先随便挑一个人当「标杆」，比他矮的站左边，比他高的站右边——这叫「分区」。")
print("  这一步做完，标杆的位置就定死了（左边都矮、右边都高，他不用再动）。")
print("  然后对左边那堆、右边那堆分别再挑标杆、再分区，直到每堆只剩一个人。")
print("货架 5 杯奶茶价格 [5, 3, 8, 4, 2] 用同样的办法：")
print("  挑 2 当标杆 → 小的没有、大的全在右 → [2, 3, 8, 4, 5]，2 归位；")
print("  右边 [3,8,4,5] 再挑 5 当标杆 → [3,4,5,8]，5 归位；……最后排好 [2,3,4,5,8]。")
print("这就是快速排序（quick sort）：靠「分区 + 递归」把大问题拆成小问题，平均只要 O(n log n) 次比较。")


# ============================================================
# 第 2 段：分区核心 partition —— 完整实现 + 数比较次数
# ============================================================
print("\n【第 2 段】分区核心 partition + 快速排序完整实现 + 数次数")
print("-" * 60)


def partition(items, low, high):
    """把 items[low..high] 按基准分成两堆，返回 (基准最终下标, 比较次数)。
    策略：选最右边 items[high] 当基准；i 指向「比基准小的区域」的最后一个位置。"""
    pivot = items[high]          # 基准数（本例选末尾元素）
    i = low - 1                  # 小区域起点前一个位置
    compares = 0
    for j in range(low, high):   # 扫描 low 到 high-1，逐个和基准比
        compares += 1
        if items[j] <= pivot:    # 比基准小（或相等）→ 归到左边小区域
            i += 1
            items[i], items[j] = items[j], items[i]   # 交换：把它挪到小区域
    items[i + 1], items[high] = items[high], items[i + 1]  # 基准放到两堆中间
    return i + 1, compares       # i+1 就是基准归位后的最终下标


def quick_sort(items, low=0, high=None, counter=None):
    """快速排序（原地）；counter 是长度为 1 的列表，累计比较次数。"""
    if high is None:
        high = len(items) - 1
    if low < high:                       # 基线：这段只有 0 或 1 个数就不用排了
        p, c = partition(items, low, high)
        if counter is not None:
            counter[0] += c
        quick_sort(items, low, p - 1, counter)    # 递归排左边那堆
        quick_sort(items, p + 1, high, counter)   # 递归排右边那堆
    return items


prices = [5, 3, 8, 4, 2]
counter = [0]
quick_sort(prices, counter=counter)
print("原始数据 [5, 3, 8, 4, 2]")
print("排好之后：", prices)
print("比较次数：", counter[0])
print("同样 5 个数：冒泡/选择固定比 10 次，插入已序比 4 次，快速排序比 %d 次。" % counter[0])
print("快速排序的比较次数不固定——看每次挑的基准好不好，这就是它的关键。")


# ============================================================
# 第 3 段：逐轮演示 —— 分区到底在干什么
# ============================================================
print("\n【第 3 段】逐轮演示：每轮挑基准、分区、基准归位")
print("-" * 60)


def partition_show(items, low, high):
    """把一次分区的每个动作打印出来，看清基准怎么归位。"""
    pivot = items[high]
    i = low - 1
    print("  这段 %s，挑末尾 %d 当基准" % (items[low:high + 1], pivot))
    for j in range(low, high):
        if items[j] <= pivot:
            i += 1
            items[i], items[j] = items[j], items[i]
            print("    %d <= %d → 换到左边小区域 → %s" % (items[i], pivot, items[low:high + 1]))
        else:
            print("    %d >  %d → 留在右边，不动           → %s" % (items[j], pivot, items[low:high + 1]))
    items[i + 1], items[high] = items[high], items[i + 1]
    print("  基准归位到中间 → %s（基准 %d 左边都比它小、右边都比它大）" % (items[low:high + 1], items[i + 1]))
    return i + 1


a = [5, 3, 8, 4, 2]
p = partition_show(a, 0, 4)
print("  第一轮基准 %d 归位在下标 %d，左边 %s、右边 %s，各再排一次。" % (a[p], p, a[:p], a[p + 1:]))
print("  左边只有一个数、右边 [3,8,4,5] 再分区……直到全排好：", quick_sort(a, counter=[0]))


# ============================================================
# 第 4 段：最好最坏 + 与 O(n²) 排序对比
# ============================================================
print("\n【第 4 段】最好最坏 + 快速排序 vs 三种 O(n²) 排序")
print("-" * 60)


def quick_count(data):
    a = data[:]
    c = [0]
    quick_sort(a, counter=c)
    return c[0]


for name, data in (("一般数据", [5, 3, 8, 4, 2]),
                   ("已排好序", [1, 2, 3, 4, 5]),
                   ("逆序", [5, 4, 3, 2, 1])):
    print("%s：快速排序比 %d 次" % (name, quick_count(data)))
print("说明：本课固定选末尾当基准。已序/逆序时基准总是最大或最小，每次只分出 1 个数，")
print("      退化成 O(n²)（比 10 次）——基准选得好不好，直接决定快慢（后面归并排序会改良）。")
print("平均情况 O(n log n)：每轮分区扫一遍 O(n)，能均匀对半分约 log n 层，n=1000 只要约 10000 次量级。")
print("空间 O(log n)：递归要压栈，平均约 log n 层；最坏退化 O(n) 层。")


# ============================================================
# 第 5 段：边界情况 + 稳定性（快速排序不稳定）
# ============================================================
print("\n【第 5 段】边界情况 + 稳定性")
print("-" * 60)

for case in ([], [9], [3, 3, 1, 3]):
    a = case[:]
    quick_sort(a, counter=[0])
    print("输入", case, "→ 输出", a)

# 稳定性：只按价格排，价格相同的两杯谁先谁后
menu_tie = [(10, "柠檬水A"), (10, "柠檬水B"), (8, "冰美式"), (10, "柠檬水C")]


def quick_by_price(items):
    """按元组第 0 项（价格）做快速排序的分区版；只比价格。"""
    def part(lo, hi):
        pivot = items[hi][0]
        i = lo - 1
        for j in range(lo, hi):
            if items[j][0] <= pivot:
                i += 1
                items[i], items[j] = items[j], items[i]
        items[i + 1], items[hi] = items[hi], items[i + 1]
        return i + 1
    stack = [(0, len(items) - 1)]       # 用栈模拟递归（本课只了解，递归版才是重点）
    while stack:
        lo, hi = stack.pop()
        if lo < hi:
            p = part(lo, hi)
            stack.append((lo, p - 1))
            stack.append((p + 1, hi))
    return items


quick_by_price(menu_tie)
print("稳定性测试（只按价格排）：", menu_tie)
print("→ 柠檬水 A 原本在 B 前面，排完 A 跑到了 B 后面：相同价格的先后顺序被打乱。")
print("→ 快速排序是「不稳定」排序（选择也不稳定；冒泡、插入稳定）。")
print("→ 分区时交换会把相等元素甩到对面，所以不保证相同值的原始顺序。")


# ============================================================
# 第 6 段：实战 —— 价目表排序 + 二分查找 + 性能观察
# ============================================================
print("\n【第 6 段】实战：价目表从便宜到贵 + 二分查找 + 性能观察")
print("-" * 60)

menu = [(16, "珍珠奶茶"), (12, "冰美式"), (10, "柠檬水"),
        (15, "热可可"), (20, "芋泥波波")]
print("原始价目表：", menu)
quick_by_price(menu)
print("按价格排好后：", menu)


def binary_search_by_price(sorted_menu, target):
    """承接第27课：在按价格升序的价目表里二分找目标价格。"""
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

# 性能小观察：随机数据 200 个，各跑 10 次（一次实测，数字会波动，只看量级）
import random
random.seed(42)
data = list(range(1, 201))
random.shuffle(data)


def bubble_sort(items):
    n = len(items)
    for i in range(n - 1):
        for j in range(n - 1 - i):
            if items[j] > items[j + 1]:
                items[j], items[j + 1] = items[j + 1], items[j]


def selection_sort(items):
    n = len(items)
    for i in range(n - 1):
        m = i
        for j in range(i + 1, n):
            if items[j] < items[m]:
                m = j
        if m != i:
            items[i], items[m] = items[m], items[i]


t_quick = timeit.timeit(lambda: quick_sort(data[:], counter=None), number=10)
t_bub = timeit.timeit(lambda: bubble_sort(data[:]), number=10)
t_sel = timeit.timeit(lambda: selection_sort(data[:]), number=10)
print("性能观察（随机 200 数，各跑 10 次，仅一次实测有波动）：")
print("  快速 %.5f 秒 | 冒泡 %.5f 秒 | 选择 %.5f 秒" % (t_quick, t_bub, t_sel))
print("→ 随机数据下快速排序明显快过三种 O(n²) 排序；数据越大差距越明显。")
print("=" * 60)
