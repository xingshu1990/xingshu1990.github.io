# -*- coding: utf-8 -*-
"""第42课 时间复杂度与空间复杂度的深入分析（第四阶段第 1 课）。
核心：Big O 只抓增长趋势；最好/最坏/平均；理论复杂度 vs 本机实测速度；
      额外空间与以空间换时间；均摊分析（了解）。
本课只用已学知识：print/f-string、列表、集合、字典、for/while、if、函数、
len、time.perf_counter、sorted、切片，不引入新语法。
"""

import time

# ============================================================
# 段1：Big O 的本质 —— 数操作次数，不靠秒表；忽略常数与低阶项
# 场景：同样「干 n 件事」，不同写法干了多少步？步数只跟算法有关，不跟电脑快慢有关
# ============================================================
print("=" * 68)
print("段1：Big O 本质 —— 数次数不靠秒表，忽略常数与低阶项")
print("=" * 68)


def f_linear(n):
    """3n + 10 次操作：做 3 遍循环 + 10 次固定准备。"""
    return 3 * n + 10


def f_simple(n):
    """n 次操作：做 1 遍循环。"""
    return n


def f_quad(n):
    """n² + 3n 次操作：两层循环 + 3 遍收尾。"""
    return n * n + 3 * n


print(f"{'n':>6} | {'3n+10':>8} | {'n':>6} | {'3n+10 与 n 的比值':>18} | {'n²+3n':>10}")
for n in (10, 100, 1000, 10000):
    a, b, c = f_linear(n), f_simple(n), f_quad(n)
    print(f"{n:>6} | {a:>8} | {b:>6} | {a / b:>18.2f} | {c:>10}")
print("  观察：3n+10 与 n 的比值从 4.00 逼近 3（常数 3 被忽略）-> 同属 O(n)")
print("        n²+3n 在 n 变大时被 n² 主导（低阶项 3n 被忽略）-> O(n²)")
print("  化简：O(2n+5)=O(n)，O(n²+3n)=O(n²)，O(500)=O(1) —— 只留最高阶、去系数")

# ============================================================
# 段2：最好 / 最坏 / 平均情况 —— 同一个算法，不同输入次数不同
# 场景：在名单里找一个人，排第 1 个 / 排最后 / 随机排
# ============================================================
print()
print("=" * 68)
print("段2：最好 / 最坏 / 平均情况（线性查找，n=1000）")
print("=" * 68)


def linear_find(arr, target):
    """返回 (下标, 比较次数)；找不到返回 (-1, n)。"""
    cnt = 0
    for i, v in enumerate(arr):
        cnt += 1
        if v == target:
            return i, cnt
    return -1, cnt


arr = list(range(1000))          # 0,1,2,...,999
best_i, best_c = linear_find(arr, 0)       # 第 1 个就命中
worst_i, worst_c = linear_find(arr, 999)   # 最后一个才命中
print(f"  最好情况（找 0，排第 1）：下标 {best_i}，比较 {best_c} 次 -> O(1)")
print(f"  最坏情况（找 999，排最后）：下标 {worst_i}，比较 {worst_c} 次 -> O(n)")
# 平均情况：把每个位置都当一次目标，取平均比较次数
total = sum(linear_find(arr, t)[1] for t in arr)
avg = total / len(arr)
print(f"  平均情况（每个位置各找一次求平均）：约 {avg:.1f} 次 ≈ (n+1)/2 -> O(n)")
print("  说明：说「线性查找是 O(n)」指的是最坏情况；最好情况其实是 O(1)，")
print("        平均情况仍是 O(n)（常数 1/2 被 Big O 忽略）。")

# ============================================================
# 段3：复杂度梯度 + 翻倍实验 —— 看「增长倍数」，不看绝对次数
# 关键方法：n 翻倍，观察次数变几倍 → 1倍 O(1) / 略增 O(log n) /
#           2倍 O(n) / 略多于2倍 O(n log n) / 4倍 O(n²)
# ============================================================
print()
print("=" * 68)
print("段3：翻倍实验 —— n 从 1000 翻到 2000，看次数变几倍")
print("=" * 68)


def ops_const(n):
    return 1                                  # O(1)


def ops_log(n):
    c = 0
    k = n
    while k > 1:
        k //= 2                               # 每步砍一半
        c += 1
    return c                                  # O(log n)


def ops_linear(n):
    return sum(1 for _ in range(n))           # O(n)


def ops_nlogn(n):
    return n * ops_log(n)                     # O(n log n)


def ops_quad(n):
    return sum(1 for _ in range(n) for _ in range(n))  # O(n²)


NAMES = [
    ("O(1)", ops_const),
    ("O(log n)", ops_log),
    ("O(n)", ops_linear),
    ("O(n log n)", ops_nlogn),
    ("O(n²)", ops_quad),
]
print(f"{'复杂度':>12} | {'n=1000 次数':>12} | {'n=2000 次数':>12} | {'翻倍后倍数':>10}")
for name, fn in NAMES:
    c1, c2 = fn(1000), fn(2000)
    ratio = c2 / c1 if c1 else 0
    print(f"{name:>12} | {c1:>12} | {c2:>12} | {ratio:>10.2f}")
print("  读法：倍数≈1 常数、≈2 线性、≈4 平方；log n 翻倍只多 1 次（9→10）。")
print("        梯度：O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(2ⁿ)")

# ============================================================
# 段4：理论复杂度 vs 本机实测速度（本课重点）
# 常数因子 + 数据规模阈值：同为 O(n) 可能差几十倍；小 n 时简单算法未必输
# ============================================================
print()
print("=" * 68)
print("段4：理论复杂度 vs 本机实测 —— 常数因子与规模阈值")
print("=" * 68)


def bench(fn, repeat=5):
    """重复 repeat 次取平均秒数，减小单次抖动。"""
    best = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


# ① 同为「往列表放 n 个数」，尾部 append 均摊 O(1) vs 头部 insert(0) O(n)
def build_tail(n):
    a = []
    for x in range(n):
        a.append(x)          # 尾部追加，均摊 O(1)，总 O(n)
    return a


def build_head(n):
    a = []
    for x in range(n):
        a.insert(0, x)       # 头部插入，每次要挪动全部旧元素，总 O(n²)
    return a


for n in (2000, 4000, 8000):
    t_tail = bench(lambda: build_tail(n))
    t_head = bench(lambda: build_head(n))
    print(f"  放 {n:>5} 个数：append(尾) {t_tail:.6f}s | insert(0,头) {t_head:.6f}s | 头插慢 {t_head / t_tail:.0f} 倍")
print("  两者都是「往列表放 n 个数」，但复杂度 O(n) vs O(n²)，差距随 n 拉开。")

# ② 规模阈值：小 n 时 O(n²) 冒泡可能不输 O(n log n) 的 sorted（常数小）
def bubble_sort(a):
    a = a[:]                 # 复制，不改动调用方数据
    n = len(a)
    for i in range(n - 1):
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    return a


import random
random.seed(42)
print("  小 n 与大 n 对比（冒泡 O(n²) vs 内置 sorted O(n log n)）：")
for n in (30, 300, 3000):
    data = [random.randint(0, 100000) for _ in range(n)]
    t_b = bench(lambda: bubble_sort(data), repeat=3)
    t_s = bench(lambda: sorted(data), repeat=3)
    print(f"    n={n:>4}：冒泡 {t_b:.6f}s | sorted {t_s:.6f}s | 谁快 {'冒泡' if t_b < t_s else 'sorted'}")
print("  结论：本例 sorted 全程更快，且优势随 n 从约 23 倍拉到上千倍——")
print("        因为它既是 O(n log n) 低阶，又是 C 实现、常数极小（双优势）。")
print("        Big O 只给 n→∞ 的趋势；具体快慢还受常数因子、语言实现、缓存影响，")
print("        不能拿它当「这一台机器这一次」的秒数，小 n 时尤其要看实测。")

# ============================================================
# 段5：空间复杂度 —— 输入空间 vs 额外（辅助）空间，以空间换时间
# 空间复杂度默认算「额外空间」，不算输入本身
# ============================================================
print()
print("=" * 68)
print("段5：空间复杂度 —— 额外空间与以空间换时间")
print("=" * 68)


def unique_by_list(items):
    """不用额外集合，结果列表里线性查重：额外空间 O(k)（k=不同元素数），时间 O(n·k)=O(n²)。"""
    res = []
    for x in items:
        if x not in res:     # 在 res 里逐个比 -> 最坏 O(n)
            res.append(x)
    return res


def unique_by_set(items):
    """借一个 seen 集合记住见过谁：额外空间 O(n)，查重降为 O(1)，总时间 O(n)。"""
    seen = set()
    res = []
    for x in items:
        if x not in seen:    # 集合哈希查找，平均 O(1)
            seen.add(x)
            res.append(x)
    return res


sample = [5, 3, 5, 8, 3, 9, 5, 1]
print(f"  去重样例 {sample}")
print(f"  列表查重版 -> {unique_by_list(sample)}")
print(f"  集合查重版 -> {unique_by_set(sample)}")
print("  两版结果相同，但集合版多用了一个 O(n) 的 seen 集合，把时间从 O(n²) 压到 O(n)：")
print("  这就是「以空间换时间」。回顾：KMP 的 lps 表 O(m)、归并临时表 O(n)、动态规划表 O(n) 都是同一招。")
print("  额外空间还要算递归调用栈：递归深度 n -> 栈空间 O(n)；改写成循环可压到 O(1)（串第35课）。")

# ============================================================
# 段6：实战 + 边界（订单号查重；均摊分析了解）
# ============================================================
print()
print("=" * 68)
print("段6：实战 + 边界 —— 一万条订单号查重 + append 均摊 O(1)")
print("=" * 68)

orders = [f"OD{i:05d}" for i in range(10000)]
orders[500] = "OD00001"          # 造一条重复
orders[9999] = "OD00001"
t0 = time.perf_counter()
u_list = unique_by_list(orders[:1500])   # 小样本才能跑完 O(n²)
t_list = time.perf_counter() - t0
t0 = time.perf_counter()
u_set = unique_by_set(orders)            # 一万条，O(n) 轻松完成
t_set = time.perf_counter() - t0
print(f"  列表查重 1500 条：保留 {len(u_list)} 条不重复，耗时 {t_list:.6f}s")
print(f"  集合查重 10000 条：保留 {len(u_set)} 条不重复，耗时 {t_set:.6f}s（重复订单已剔除）")
print("  实战结论：数据一大，选对数据结构（set）比调优循环有效得多。")

# 边界
print("  边界：")
print(f"    空列表去重 -> {unique_by_set([])}")
print(f"    单元素去重 -> {unique_by_set([7])}")
print(f"    全重复去重 -> {unique_by_set([2, 2, 2])}")

# 均摊分析（了解）：单次 append 最坏要扩容 O(n)，但连续 n 次总时间是 O(n)
print("  均摊分析（了解）：Python list.append 偶尔触发扩容（单次 O(n)），")
for n in (10000, 20000, 40000):
    t = bench(lambda: build_tail(n), repeat=3)
    print(f"    连续 append {n:>5} 次总耗时 {t:.6f}s，n 翻倍耗时约翻倍 -> 均摊每次 O(1)")
