# -*- coding: utf-8 -*-
"""
第 32 课：归并排序（Merge Sort）
生活类比：两排已经按个子高矮排好的队伍，合并成一排更长的队伍。
核心口诀：先一路拆到单个（分），再两两合并排好（治）。
本课只用到已学知识：列表切片、if/while、递归（第 22 课）、二分查找（第 27 课）。
"""
import time
import random

print("=" * 52)
print("第 32 课 · 归并排序")
print("=" * 52)

# ========== 段 1：生活引入 —— 合并两排排好队的队伍 ==========
print("\n【段 1】生活引入：合并两排排好队的队伍")
left = [1, 3, 5]    # 左边队伍（已从小到大，编号代表身高）
right = [2, 4, 6]   # 右边队伍（已从小到大）
# 两队各看排头，谁小先请谁出列；一方出完后，另一方整段接上
i = j = 0
line = []
steps = 0
while i < len(left) and j < len(right):
    steps += 1
    if left[i] <= right[j]:
        line.append(left[i]); i += 1
    else:
        line.append(right[j]); j += 1
line += left[i:] + right[j:]
print("左队:", left, " 右队:", right)
print("合并后:", line, " 比较次数:", steps)
print("一句话：两排本来就排好，合并时只需各看排头比一比，比从头重排省事得多。")


# ========== 段 2：标准实现 + 数比较次数 ==========
def merge(left, right, counter):
    """把两个已排好的列表合并成一个；counter[0] 累计比较次数。"""
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        counter[0] += 1
        # <= 很关键：相等时先拿左边的，保证「稳定」（相同大小的前后顺序不乱）
        if left[i] <= right[j]:
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:])   # 左边剩下的本来就有序，整段接上
    result.extend(right[j:])  # 右边剩下的同理
    return result


def merge_sort(arr, counter):
    """归并排序：拆到单个再合并；counter 是所有递归层共用的记账盒子。"""
    if len(arr) <= 1:          # 基线：0 或 1 个元素本来就有序，直接返回副本
        return arr[:]
    mid = len(arr) // 2        # 从中间劈成两半
    left = merge_sort(arr[:mid], counter)
    right = merge_sort(arr[mid:], counter)
    return merge(left, right, counter)


data = [5, 3, 8, 4, 2]
cnt = [0]                      # 只有一个格子的「记账盒子」，各层递归都往里记
sorted_data = merge_sort(data, cnt)
print("\n【段 2】标准实现 + 数次数")
print("原始:", data, " -> ", sorted_data, " 比较次数:", cnt[0])


# ========== 段 3：逐轮演示 —— 先拆后合 ==========
def merge_sort_trace(arr, depth, counter, out):
    pad = "  " * depth
    if len(arr) <= 1:
        out.append(pad + "拆到 " + str(arr) + "（单个，不用再拆）")
        return arr[:]
    mid = len(arr) // 2
    out.append(pad + "拆 " + str(arr) + " -> " + str(arr[:mid]) + " | " + str(arr[mid:]))
    left = merge_sort_trace(arr[:mid], depth + 1, counter, out)
    right = merge_sort_trace(arr[mid:], depth + 1, counter, out)
    merged = merge(left, right, counter)
    out.append(pad + "合 " + str(left) + " + " + str(right) + " -> " + str(merged))
    return merged


trace_lines = []
cnt3 = [0]
merge_sort_trace([5, 3, 8, 4, 2], 0, cnt3, trace_lines)
print("\n【段 3】逐轮演示：先一路拆，再两两合")
for ln in trace_lines:
    print(ln)


# ========== 段 4：最好最坏 + 与其他排序对比 ==========
def count_merge(arr):
    c = [0]
    merge_sort(arr, c)
    return c[0]


def insertion_count(arr):
    """插入排序的次数：基本有序时少，逆序时多（第 30 课结论）。"""
    a = arr[:]
    c = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            c += 1
            if a[j] > key:
                a[j + 1] = a[j]; j -= 1
            else:
                break
        a[j + 1] = key
    return c


n = 10
asc = list(range(n))                 # 已经排好
desc = list(range(n, 0, -1))         # 完全逆序
rand = [5, 3, 8, 4, 2, 9, 1, 7, 6, 0]
fixed = n * (n - 1) // 2             # 冒泡/选择固定比较次数
print("\n【段 4】最好最坏 + 对比（n = 10）")
print("归并 正序/逆序/随机 比较次数:", count_merge(asc), "/", count_merge(desc), "/", count_merge(rand))
print("冒泡、选择 固定次数:", fixed, "（跟顺序无关）")
print("插入 正序/逆序 比较次数:", insertion_count(asc), "/", insertion_count(desc))
print("结论：归并比较次数三种顺序很接近 → 不怕有序也不怕逆序，稳定在 O(n log n)。")


# ========== 段 5：边界 + 稳定性 ==========
print("\n【段 5】边界 + 稳定性")
for edge in ([], [7], [2, 2, 2, 2]):
    c = [0]
    print("边界", edge, " -> ", merge_sort(edge, c), " 比较次数:", c[0])

# 稳定性：同价格的「柠檬水 A / B」，排序后 A 仍要在 B 前面
items = [(8, "冰美式"), (10, "柠檬水A"), (7, "热可可"), (10, "柠檬水B")]


def merge_sort_price(items, counter):
    """按价格排序，只比价格；相等时先拿左边 -> 稳定。"""
    if len(items) <= 1:
        return items[:]
    mid = len(items) // 2
    left = merge_sort_price(items[:mid], counter)
    right = merge_sort_price(items[mid:], counter)
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        counter[0] += 1
        if left[i][0] <= right[j][0]:   # 只比价格，相等先拿左边
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:]); result.extend(right[j:])
    return result


c5 = [0]
print("按价格排序（同价 A/B 顺序保持）:", merge_sort_price(items, c5))


# ========== 段 6：实战 + 二分查找 + 性能观察 ==========
print("\n【段 6】实战：价目表排序 + 二分查价 + 性能观察")
menu = [(16, "珍珠奶茶"), (10, "柠檬水"), (24, "芋泥波波"), (13, "热可可"), (8, "冰美式")]
price_sorted = merge_sort_price(menu, [0])
print("价目表按价格排好:", price_sorted)
prices = [p for p, _ in price_sorted]


def binary_search(arr, target):
    """第 27 课二分查找：返回下标和比较次数。"""
    low, high, steps = 0, len(arr) - 1, 0
    while low <= high:
        steps += 1
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid, steps
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1, steps


for price in (13, 15):
    idx, steps = binary_search(prices, price)
    if idx == -1:
        print("查", price, "元：无此价位，比", steps, "次")
    else:
        print("查", price, "元：", price_sorted[idx][1], "，比", steps, "次")

# 性能观察：归并 vs 快排，在随机 / 正序 / 逆序数据上的耗时（各跑 10 次取总时长）
def quick_sort(arr):
    """教学用简洁快排：取第一个当基准，小的放左、大的放右，再递归。"""
    if len(arr) <= 1:
        return arr[:]
    pivot = arr[0]
    less = [x for x in arr[1:] if x <= pivot]
    greater = [x for x in arr[1:] if x > pivot]
    return quick_sort(less) + [pivot] + quick_sort(greater)


random.seed(42)
N = 200
cases = {
    "随机": random.sample(range(N * 10), N),
    "正序": list(range(N)),
    "逆序": list(range(N, 0, -1)),
}
print("性能观察（N=200，各跑 10 次，单位秒；一次实测有波动）：")
for name, arr in cases.items():
    t0 = time.perf_counter()
    for _ in range(10):
        merge_sort(arr, [0])
    t_merge = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(10):
        quick_sort(arr)
    t_quick = time.perf_counter() - t0
    print("  %s  归并 %.5fs  快排 %.5fs" % (name, t_merge, t_quick))
print("结论：归并三种数据耗时接近；快排碰上正序/逆序会退化变慢 —— 这正是归并补上的短板。")

print("\n" + "=" * 52)
print("本课结束")
print("=" * 52)
