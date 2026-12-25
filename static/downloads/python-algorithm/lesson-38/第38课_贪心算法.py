# -*- coding: utf-8 -*-
"""
第38课 贪心算法：每一步都选当前看起来最好的，指望累积出全局最优
核心：局部最优 -> 全局最优。但这个「指望」不一定成立，要看问题有没有贪心性质。
本课只用已学知识：列表、sorted 排序、函数、for/while、time 计时
"""
import time

print("=" * 58)
print("第38课 贪心算法：每一步挑当前最优")
print("=" * 58)

# ---------------------------------------------------------------
# 第 1 段：生活引入 —— 收银找零 + 排讲座
# ---------------------------------------------------------------
print("\n【第1段】生活引入：收银找零 + 排讲座")
print("-" * 58)
print("找零：客人买 47 元的东西，收银员每张都挑不超过剩余金额的最大面值，")
print("      20+20+5+1+1 —— 这就是贪心：每一步都拿当前能拿的最大那张。")
print("排讲座：一天里一堆讲座时间重叠，想听最多场，就每次挑结束最早的那场，")
print("        听完再去挑下一场 —— 也是贪心：每一步都挑当前最划算的。")
print("贪心（Greedy）：每一步都做当前看起来最好的选择，不回头、不推翻。")
print("关键提醒：贪心不一定对！第 5 段会亲眼看到它翻车。")

# ---------------------------------------------------------------
# 第 2 段：贪心找零 —— 面值从大到小，每次给不超过剩余的最大面值
# ---------------------------------------------------------------
print("\n【第2段】贪心找零：大面值优先")
print("-" * 58)


def make_change(amount, coins):
    """贪心找零：面值从大到小，每种面值尽量多给。返回 (方案, 没凑出的余数)"""
    coins = sorted(coins, reverse=True)   # 关键一步：面值从大到小排
    result = []                            # 存 (面值, 张数)
    rest = amount                          # 还剩多少钱没找
    for c in coins:
        n = rest // c                      # 这种面值给几张（整除）
        if n > 0:
            result.append((c, n))
            rest -= n * c                  # 扣掉已经找掉的
    return result, rest


def coin_count(change):
    """数一数一共用了几张钞票"""
    return sum(n for _, n in change)


coins = [1, 5, 10, 20]           # 收银台有的面值（故意打乱顺序）
change, rest = make_change(47, coins)
print("面值:", coins, " 找 47 元 ->", change, " 没凑出:", rest, " 共", coin_count(change), "张")

# ---------------------------------------------------------------
# 第 3 段：逐轮演示 —— 把每一步「挑当前最大」看清楚
# ---------------------------------------------------------------
print("\n【第3段】逐轮演示：47 元怎么一张张挑出来")
print("-" * 58)


def trace_change(amount, coins):
    """演示版：每试一种面值就打印一次剩余金额"""
    coins = sorted(coins, reverse=True)
    rest = amount
    print("  开始：剩余", rest, "元，面值从大到小:", coins)
    for c in coins:
        n = rest // c
        print("  面值 %2d 元 -> 给 %d 张，剩余 %2d - %d*%d = %d 元" %
              (c, n, rest, c, n, rest - n * c))
        rest -= n * c
    print("  结束：剩余", rest, "元")


trace_change(47, coins)

# ---------------------------------------------------------------
# 第 4 段：复杂度 + 性能实测 —— 贪心 vs 暴力（以活动安排为例）
# ---------------------------------------------------------------
print("\n【第4段】复杂度：贪心快在哪 —— 活动安排实测")
print("-" * 58)
print("找零钱：排序 O(m log m) + 遍历面值 O(m)，m 是面值种数（很小）。")
print("活动安排贪心：排序 O(n log n) + 扫描 O(n) = O(n log n)。")
print("暴力法：枚举每个活动选/不选共 2^n 种，n 大时爆炸。")


def max_lectures(acts):
    """贪心活动安排：按结束时间从早到晚，每次选结束最早且不冲突的"""
    acts = sorted(acts, key=lambda a: a[1])   # 关键：按【结束时间】排序
    chosen = []
    last_end = -1                              # 上一场的结束时间
    for s, e in acts:
        if s >= last_end:                      # 开始时间不早于上一场结束 = 不冲突
            chosen.append((s, e))
            last_end = e
    return chosen


def max_lectures_brute(acts):
    """暴力对照：枚举所有子集(2^n)，挑出互不冲突且场数最多的"""
    n = len(acts)
    best = 0
    for mask in range(1 << n):
        chosen = [acts[i] for i in range(n) if mask & (1 << i)]
        chosen.sort(key=lambda a: a[1])
        prev_end = -1
        ok = True
        for s, e in chosen:
            if s < prev_end:
                ok = False
                break
            prev_end = e
        if ok and len(chosen) > best:
            best = len(chosen)
    return best


demo_acts = [(9, 10), (9, 11), (10, 11), (11, 12), (10, 12), (12, 13)]
picked = max_lectures(demo_acts)
print("活动:", demo_acts)
print("贪心选中:", picked, "共", len(picked), "场")
print("暴力核对:", max_lectures_brute(demo_acts), "场")

import random
random.seed(11)
big_acts = []
cur = 0
for _ in range(16):
    start = cur + random.randint(0, 3)
    end = start + random.randint(1, 4)
    big_acts.append((start, end))
    cur = end - 2
N = 30
t0 = time.perf_counter()
for _ in range(N):
    max_lectures(big_acts)
t1 = time.perf_counter()
for _ in range(N):
    max_lectures_brute(big_acts)
t2 = time.perf_counter()
print("性能实测（16 个活动，各跑 %d 次，一次实测有波动）：" % N)
print("  贪心: %.6f 秒" % (t1 - t0))
print("  暴力: %.6f 秒" % (t2 - t1))
print("  贪心 O(n log n) 远快于暴力 O(2^n)。")

# ---------------------------------------------------------------
# 第 5 段：边界 + 贪心翻车 —— 局部最优不一定等于全局最优
# ---------------------------------------------------------------
print("\n【第5段】边界测试 + 贪心翻车反例")
print("-" * 58)
print("边界找零：0 元:", make_change(0, coins))
print("边界找零：20 元正好:", make_change(20, [10, 5]))
print("边界找零：8 元用[5,2]凑不全:", make_change(8, [5, 2]))
print("边界讲座：空:", max_lectures([]), " 单场:", max_lectures([(9, 10)]))

# 反例：面值 [1,3,4]，找 6 元
bad_coins = [1, 3, 4]
greedy_change, _ = make_change(6, bad_coins)
print("翻车反例：面值", bad_coins, "找 6 元")
print("  贪心给:", greedy_change, "->", coin_count(greedy_change), "张（4+1+1）")
print("  最优解: [(3, 2)] -> 2 张（3+3）")
print("  结论：贪心拿了最大的 4，却挡住了更优的 3+3 —— 局部最优 != 全局最优。")
print("  什么时候能用贪心，需要证明「贪心性质」，本课先建立警觉。")

# ---------------------------------------------------------------
# 第 6 段：实战 —— 奶茶店一天排讲座 + 给客人找零
# ---------------------------------------------------------------
print("\n【第6段】实战：奶茶店周日活动排期 + 找零")
print("-" * 58)
day_acts = [(9, 10), (9, 11), (10, 11), (11, 12), (10, 12), (12, 13), (11, 13), (13, 14)]
plan = max_lectures(day_acts)
print("今天可办的讲座（开始,结束）:", day_acts)
print("贪心排出的最多场次:", plan)
print("共", len(plan), "场；暴力核对:", max_lectures_brute(day_acts), "场")

order = 47
pay = 100
need = pay - order
c, r = make_change(need, [1, 5, 10, 20])
print("客人买 %d 元，付 %d 元，需找 %d 元:" % (order, pay, need), c, "共", coin_count(c), "张，没凑出:", r)

print("\n" + "=" * 58)
print("本课结束：贪心 = 每步挑当前最优；快，但不一定对，要看贪心性质。")
print("=" * 58)
