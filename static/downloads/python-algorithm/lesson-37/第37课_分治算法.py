# -*- coding: utf-8 -*-
"""
第37课 分治算法：把大问题切成结构相同的小问题，分别解决再合并结果
核心三步：分解 Divide -> 解决 Conquer -> 合并 Combine
承接第35课递归、第32课归并排序、第31课快速排序——它们本质都是分治
本课只用已学知识：列表、切片、函数、递归、for 循环、time 计时
"""

import time

print("=" * 58)
print("第37课 分治算法：切得干净，合得回来")
print("=" * 58)

# ---------------------------------------------------------------
# 第 1 段：生活引入 —— 清点一大摞账单
# ---------------------------------------------------------------
print("\n【第1段】生活引入：清点一大摞账单")
print("-" * 58)
print("月底清点 1000 张账单，一个人从头数到尾很慢；")
print("把它分成 10 摞，每人数一摞，最后把 10 个数加起来——这就是分治。")
print("分治三步（每一层都做这三件事）：")
print("  1. 分解 Divide：把大问题切成几个结构相同的小问题")
print("  2. 解决 Conquer：把小问题分别解决（小到一定程度就直接解）")
print("  3. 合并 Combine：把小问题的结果合成大问题的答案")
print("关键：切得干净（子问题互不重叠）、合得回来（合并不能丢信息）。")

# ---------------------------------------------------------------
# 第 2 段：分治三步模板 —— 用『分治求和』走一遍，数清调用次数
# ---------------------------------------------------------------
print("\n【第2段】分治三步模板：用『分治求和』走一遍")
print("-" * 58)

bills = [12, 15, 8, 20, 10, 18, 13, 9]   # 8 张账单金额

call_count = 0   # 数一数一共调用了多少次函数


def divide_sum(arr):
    """分治求和：分解 -> 分别解决 -> 合并"""
    global call_count
    call_count += 1
    # 解决：小到一定程度（空或单个）直接解，这就是基线（承接第35课）
    if len(arr) == 0:
        return 0
    if len(arr) == 1:
        return arr[0]
    # 分解：从中点切成左右两半
    mid = len(arr) // 2
    left = divide_sum(arr[:mid])    # 解决左半
    right = divide_sum(arr[mid:])   # 解决右半
    # 合并：两个子问题的和相加，就是整个数组的和
    return left + right


print("账单:", bills)
print("分治求和结果:", divide_sum(bills))
print("直接 sum() 核对:", sum(bills))
print("函数调用总次数:", call_count, "（8 个元素 -> 1+2+4+8 = 15 次）")

# ---------------------------------------------------------------
# 第 3 段：逐轮演示 —— 把切分树展开看一遍
# ---------------------------------------------------------------
print("\n【第3段】逐轮演示：看清『分解 -> 解决 -> 合并』")
print("-" * 58)


def trace_sum(arr, depth):
    """带缩进的演示版：打印每次分解与合并"""
    pad = "  " * depth
    if len(arr) == 0:
        print(pad + "求和([]) = 0   <- 基线：空")
        return 0
    if len(arr) == 1:
        print(pad + "求和([" + str(arr[0]) + "]) = " + str(arr[0]) + "   <- 基线：单个")
        return arr[0]
    mid = len(arr) // 2
    print(pad + "分解 " + str(arr) + " -> 左" + str(arr[:mid]) + " + 右" + str(arr[mid:]))
    l = trace_sum(arr[:mid], depth + 1)
    r = trace_sum(arr[mid:], depth + 1)
    print(pad + "合并 " + str(l) + " + " + str(r) + " = " + str(l + r))
    return l + r


trace_sum([12, 15, 8, 20], 0)

# ---------------------------------------------------------------
# 第 4 段：复杂度 + 性能实测 —— 合并步的代价决定整体复杂度
# ---------------------------------------------------------------
print("\n【第4段】复杂度：合并步的代价决定整体效率")
print("-" * 58)
print("分治求和：每层合并只做 1 次加法 O(1)，共 log n 层、每层 n 个子问题 -> T(n)=2T(n/2)+O(1)=O(n)")
print("归并排序（第32课）：合并要扫一遍 n 个数 O(n) -> T(n)=2T(n/2)+O(n)=O(n log n)")
print("注意：不是所有分治都是 O(n log n)，关键看『合并』花多少。")
print()

# 理论都是 O(n)，但实测分治求和因递归+切片开销，反而比 for 循环慢
def for_sum(arr):
    total = 0
    for x in arr:
        total += x
    return total


data = list(range(1, 2001))   # 1..2000
N = 30
t0 = time.perf_counter()
for _ in range(N):
    divide_sum(data)
t1 = time.perf_counter()
for _ in range(N):
    for_sum(data)
t2 = time.perf_counter()
print("性能实测（2000 个数，各跑 %d 次，一次实测有波动）：" % N)
print("  分治求和: %.6f 秒" % (t1 - t0))
print("  for 求和: %.6f 秒" % (t2 - t1))
print("  结论：理论同为 O(n)，但递归和切片有额外开销 —— 理论复杂度 != 实际速度。")

# ---------------------------------------------------------------
# 第 5 段：边界测试 —— 空 / 单元素 / 重复 / 负数
# ---------------------------------------------------------------
print("\n【第5段】边界测试")
print("-" * 58)
print("  空列表 []:", divide_sum([]))
print("  单个 [7]:", divide_sum([7]))
print("  重复 [5,5,5,5]:", divide_sum([5, 5, 5, 5]))
print("  负数 [-3,-1,-8]:", divide_sum([-3, -1, -8]))

# ---------------------------------------------------------------
# 第 6 段：实战 —— 分治求『最大子数组和』，最能体现合得回来
# ---------------------------------------------------------------
print("\n【第6段】实战：奶茶店一周净收入，找连续几天赚得最多")
print("-" * 58)


def max_crossing(nums, lo, mid, hi):
    """算『跨过中点』的最大子数组和：左边最大后缀 + 右边最大前缀"""
    left_sum = -10 ** 9          # 用一个很小的数当初始值（负数哨兵）
    s = 0
    for i in range(mid, lo - 1, -1):   # 从中点往左累加
        s += nums[i]
        if s > left_sum:
            left_sum = s
    right_sum = -10 ** 9
    s = 0
    for i in range(mid + 1, hi + 1):   # 从中点右边往右累加
        s += nums[i]
        if s > right_sum:
            right_sum = s
    return left_sum + right_sum


def max_subarray(nums, lo, hi):
    """分治求最大子数组和：左半、右半、跨中点，三者取最大"""
    if lo == hi:                 # 基线：只有一个数
        return nums[lo]
    mid = (lo + hi) // 2
    left = max_subarray(nums, lo, mid)        # 解决左半
    right = max_subarray(nums, mid + 1, hi)   # 解决右半
    cross = max_crossing(nums, lo, mid, hi)   # 合并：跨中点的最大
    return max(left, right, cross)


def max_subarray_brute(nums):
    """暴力 O(n²) 版本：固定起点，往右累加，做对照"""
    best = nums[0]
    n = len(nums)
    for i in range(n):
        s = 0
        for j in range(i, n):
            s += nums[j]
            if s > best:
                best = s
    return best


week = [12, -5, 8, 20, -10, 15, -3]   # 有亏本日的一周净收入
print("一周净收入:", week)
ans_div = max_subarray(week, 0, len(week) - 1)
ans_brute = max_subarray_brute(week)
print("分治求得最大连续收益:", ans_div)
print("暴力法核对:", ans_brute)
print("两者一致 ->", "正确" if ans_div == ans_brute else "有错")

# 全负数边界
print("全负数 [-5,-2,-9,-3] 分治:", max_subarray([-5, -2, -9, -3], 0, 3),
      "暴力:", max_subarray_brute([-5, -2, -9, -3]))

# 速度对照
import random
random.seed(7)
big = [random.randint(-50, 50) for _ in range(1200)]
t0 = time.perf_counter()
max_subarray(big, 0, len(big) - 1)
t1 = time.perf_counter()
max_subarray_brute(big)
t2 = time.perf_counter()
print("性能（1200 个数，一次实测有波动）：分治 %.6f 秒 / 暴力 %.6f 秒" % (t1 - t0, t2 - t1))

print("\n" + "=" * 58)
print("本课结束：分治 = 分解 + 解决 + 合并；切得干净、合得回来。")
print("=" * 58)
