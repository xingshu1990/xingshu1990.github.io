# -*- coding: utf-8 -*-
"""
第30课 · 插入排序
核心：像理扑克牌——把数组分成「已排好」和「没排好」两段，
     每次从没排好里拿第一张，插到已排好段的合适位置（比它大的往右挪一格腾地方）。
承接第 28/29 课冒泡、选择排序：三者都是 O(n²)，但插入排序对「基本有序」数据快得多，且是稳定排序。
"""
import timeit

print("=" * 60)
print("第30课 · 插入排序：像理扑克牌，把新牌插到已排好的牌堆里")
print("=" * 60)


# ============================================================
# 第 1 段：生活化引入 —— 理一手扑克牌
# ============================================================
print("\n【第 1 段】生活化引入：理一手扑克牌")
print("-" * 60)
print("摸牌时你是一张张拿的。每摸到一张新牌，就把它插到手里已经理好的牌堆中合适的位置：")
print("  比它大的牌往右挪一格腾地方，新牌插进去；手里这摞牌始终是有序的。")
print("货架上 5 杯奶茶价格乱着放：[5, 3, 8, 4, 2]，用同样的办法理：")
print("  先看第 1 张 5（只有一张，天然有序）；摸第 2 张 3，插到 5 前面 → [3,5]；")
print("  摸 8，比 5 大，放末尾 → [3,5,8]；摸 4，插到 5 前 → [3,4,5,8]；")
print("  摸 2，插到最前 → [2,3,4,5,8]。")
print("这就是插入排序（insertion sort）：每次把一个新元素插入到前面已排好的序列里。")


# ============================================================
# 第 2 段：标准插入排序 —— 完整实现 + 数比较/挪动次数
# ============================================================
print("\n【第 2 段】标准插入排序：完整实现 + 数次数")
print("-" * 60)


def insertion_sort(items):
    """把 items 原地排成从小到大；返回 (比较次数, 挪动次数)。"""
    n = len(items)
    compares = 0                       # 元素之间比了多少次
    shifts = 0                         # 把旧元素往右挪了多少格
    # 外层：从第 2 个元素（下标 1）开始摸牌；下标 0 那张天然有序。
    for i in range(1, n):
        key = items[i]                 # 手里这张新牌，先记下来
        j = i - 1                      # 从它左边那张开始往左看
        # 内层：只要左边元素比 key 大，就把它往右挪一格，继续往左找位置。
        while j >= 0:
            compares += 1
            if items[j] > key:
                items[j + 1] = items[j]    # 比 key 大的往右挪一格，腾位置
                shifts += 1
                j -= 1                     # 继续往左看
            else:
                break                      # 找到位置了，停止挪动
        items[j + 1] = key             # 把新牌放进腾出来的空位
    return compares, shifts


prices = [5, 3, 8, 4, 2]
c, s = insertion_sort(prices)
print("原始数据 [5, 3, 8, 4, 2]")
print("排好之后：", prices)
print("比较次数：", c, " 挪动次数：", s)
print("对比：选择排序同样 5 个数比 10 次、换 3 次；插入排序比 %d 次、挪 %d 次。" % (c, s))
print("插入的次数跟「初始有序程度」有关——这是它跟冒泡、选择最大的不同。")


# ============================================================
# 第 3 段：逐轮演示 —— 看每一步新牌插到哪
# ============================================================
print("\n【第 3 段】逐轮演示：每摸一张新牌，插到哪？")
print("-" * 60)


def insertion_sort_show(items):
    """每摸一张牌就打印一次，看清「往左挪、插进去」的过程。"""
    a = items[:]                       # 复制一份，不动原数据
    print("开始：[%d] 只有一张，天然有序" % a[0])
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
        print("摸 %d（原位置 %d）→ 插到位置 %d：%s" % (key, i, j + 1, a))
    return a


insertion_sort_show([5, 3, 8, 4, 2])


# ============================================================
# 第 4 段：最好最坏 + 三种 O(n²) 排序总结对比
# ============================================================
print("\n【第 4 段】最好最坏 + 冒泡/选择/插入 三种 O(n²) 排序对比")
print("-" * 60)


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


def selection_sort(items):
    n = len(items)
    compares = swaps = 0
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            compares += 1
            if items[j] < items[min_idx]:
                min_idx = j
        if min_idx != i:
            items[i], items[min_idx] = items[min_idx], items[i]
            swaps += 1
    return compares, swaps


cases = [("最坏逆序", [5, 4, 3, 2, 1]),
         ("最好已序", [1, 2, 3, 4, 5]),
         ("基本有序", [1, 2, 3, 5, 4])]
for name, data in cases:
    ci, si = insertion_sort(data[:])
    cb, sb = bubble_sort(data[:])
    cs, ss = selection_sort(data[:])
    print("%s：插入 比%d挪%d | 冒泡 比%d换%d | 选择 比%d换%d"
          % (name, ci, si, cb, sb, cs, ss))
print("结论：冒泡、选择的比较次数固定 n(n-1)/2=10，不看数据长什么样。")
print("插入排序比较次数随有序程度变化：已序只要 4 次、基本有序 5~6 次、逆序 10 次。")
print("所以它「看数据下菜碟」——数据越接近有序，它越快，这是独门优势。")


# ============================================================
# 第 5 段：边界情况 + 稳定性（插入排序稳定）
# ============================================================
print("\n【第 5 段】边界情况 + 稳定性")
print("-" * 60)

for case in ([], [9], [3, 3, 1, 3]):
    a = case[:]
    c, s = insertion_sort(a)
    print("输入", case, "→ 输出", a, "（比较 %d 次，挪动 %d 次）" % (c, s))

# 稳定性：价格相同的两杯，排完是否保持原来的先后顺序
menu_tie = [(10, "柠檬水A"), (10, "柠檬水B"), (8, "冰美式"), (10, "柠檬水C")]


def insertion_sort_by_price(items):
    """按元组第 0 项（价格）排序的插入排序版本；只比价格。"""
    for i in range(1, len(items)):
        key = items[i]
        j = i - 1
        while j >= 0 and items[j][0] > key[0]:   # 只有价格「严格大于」才挪
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = key
    return items


insertion_sort_by_price(menu_tie)
print("稳定性测试（只按价格排）：", menu_tie)
print("→ A 原本在 B 前面，排完 A 仍在 B 前面：顺序没乱。")
print("→ 插入排序是「稳定」排序（冒泡也稳定，选择不稳定）。")
print("→ 关键在「严格大于才挪」：相同的 10 元不挪，谁先来谁还在前面。")


# ============================================================
# 第 6 段：实战 —— 价目表排序 + 二分查找 + 性能观察
# ============================================================
print("\n【第 6 段】实战：价目表从便宜到贵 + 二分查找 + 性能观察")
print("-" * 60)

menu = [(16, "珍珠奶茶"), (12, "冰美式"), (10, "柠檬水"),
        (15, "热可可"), (20, "芋泥波波")]
print("原始价目表：", menu)
insertion_sort_by_price(menu)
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

# 性能小观察：逆序 vs 基本有序，各跑 10 次（一次实测，数字会波动，只看量级）
rev = list(range(200, 0, -1))                   # 200 个逆序数
nearly = list(range(1, 201))                    # 200 个基本有序数
nearly[150], nearly[151] = nearly[151], nearly[150]   # 只打乱两个
for label, data in (("逆序200", rev), ("基本有序200", nearly)):
    t_ins = timeit.timeit(lambda: insertion_sort(data[:]), number=10)
    t_sel = timeit.timeit(lambda: selection_sort(data[:]), number=10)
    t_bub = timeit.timeit(lambda: bubble_sort(data[:]), number=10)
    print("性能观察 %s（各跑 10 次，仅一次实测有波动）：" % label)
    print("  插入 %.5f 秒 | 冒泡 %.5f 秒 | 选择 %.5f 秒" % (t_ins, t_bub, t_sel))
print("→ 逆序时三者同为 O(n²)；基本有序时插入接近 O(n)，明显快过另两个。")
print("=" * 60)
