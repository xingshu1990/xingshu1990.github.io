# -*- coding: utf-8 -*-
"""
第 34 课：滑动窗口
================================================
生活引入：奶茶店——① 连续 k 天营业额之和（窗口大小固定）；
         ② 找最长一段"没有重复口味"的连续订单；
         ③ 找最短一段连续订单，让营业额刚好达标。
本课核心：滑动窗口（Sliding Window）——两个下标当窗户的左右框，
         框住一段连续区间，右框往右扩、左框往右收，一趟扫描解决
         "最长/最短连续区间"问题，把 O(n²) 降到 O(n)。
承接：第 33 课双指针（两个手指）。窗口是"同向双指针"的升级用法。
运行环境：python 第34课_滑动窗口.py（Python 3.13）
"""

import timeit

SEP = "=" * 64


def section(title):
    print("\n" + SEP)
    print(title)
    print(SEP)


# ------------------------------------------------------------------
# 第 1 段：窗口是什么——两个指针夹住一段连续区间
# ------------------------------------------------------------------
def section1_window_concept():
    section("第 1 段：窗口是什么（左右两个指针夹住一段连续区间）")
    orders = ["珍珠奶茶", "冰美式", "柠檬水", "热可可", "抹茶拿铁"]
    print("订单流（按时间排）：", orders)
    print()
    print("窗口 = 左右两个指针夹住的一段连续订单：")
    for left in range(0, 3):
        right = left + 2  # 固定长度 3 的窗口
        window = orders[left:right + 1]
        print(f"  left={left}, right={right} -> 窗口 {window}")
    print()
    print("窗户往右滑一格：左边出掉一个，右边进来一个 —— 这就是'滑动'。")


# ------------------------------------------------------------------
# 第 2 段：固定长度窗口——连续 k 天营业额之和
# ------------------------------------------------------------------
def fixed_window_sum(days, k):
    """固定窗口：返回每个长度为 k 的连续区间之和。
    先把第一个窗口求和，之后每滑一格：加新进来的，减滑出去的。"""
    if k <= 0 or k > len(days):
        return []
    cur = sum(days[:k])
    res = [cur]
    for i in range(k, len(days)):
        cur += days[i] - days[i - k]  # 右边进 days[i]，左边出 days[i-k]
        res.append(cur)
    return res


def brute_window_sum(days, k):
    """暴力：每个窗口都重新求和一遍（用来数次数对比）"""
    res, steps = [], 0
    for i in range(len(days) - k + 1):
        s = 0
        for j in range(i, i + k):
            s += days[j]
            steps += 1
        res.append(s)
    return res, steps


def section2_fixed_window():
    section("第 2 段：固定窗口——连续 3 天营业额之和")
    days = [12, 15, 8, 20, 10, 18]  # 6 天营业额
    k = 3
    print("每日营业额：", days)
    fast = fixed_window_sum(days, k)
    slow, steps = brute_window_sum(days, k)
    print(f"滑动窗口结果：{fast}")
    print(f"暴力结果：    {slow}  （加法做了 {steps} 次）")
    print()
    print("逐格滑动演示（窗口长度 3）：")
    cur = sum(days[:k])
    print(f"  第 1 个窗口 {days[0:3]} = {cur}")
    for i in range(k, len(days)):
        old = cur
        cur = cur + days[i] - days[i - k]
        print(f"  右进 {days[i]} 左出 {days[i-k]}：{old} -> {cur}  （窗口 {days[i-k+1:i+1]}）")
    print()
    print("→ 滑动窗口每个新窗口只做 1 加 1 减；暴力要重加 k 次。")


# ------------------------------------------------------------------
# 第 3 段：可变窗口（求最长）——最长无重复口味连续订单
# ------------------------------------------------------------------
def longest_unique_window(items):
    """可变窗口求最长：找最长一段没有重复元素的连续区间。
    右指针每次进一个；遇到重复就把左指针收到重复元素的下一位。
    返回 (长度, 起下标, 止下标)。"""
    left = 0
    last_pos = {}       # 记录每个口味最后一次出现的位置
    best_len = 0
    best_l = best_r = 0
    for right, item in enumerate(items):
        # 如果当前口味在窗口内出现过（位置 >= left），收缩左边界
        if item in last_pos and last_pos[item] >= left:
            left = last_pos[item] + 1
        last_pos[item] = right
        cur_len = right - left + 1
        if cur_len > best_len:
            best_len = cur_len
            best_l, best_r = left, right
    return best_len, best_l, best_r


def section3_longest():
    section("第 3 段：可变窗口求最长——最长无重复口味连续订单")
    items = ["珍珠奶茶", "冰美式", "柠檬水", "冰美式", "热可可", "珍珠奶茶", "抹茶拿铁"]
    print("订单流：", items)
    length, l, r = longest_unique_window(items)
    print(f"最长无重复连续段：下标 {l}~{r}，长度 {length}")
    print(f"  内容：{items[l:r+1]}")
    print()
    print("逐单演示（right 右扩 / left 遇重复收缩）：")
    left = 0
    last_pos = {}
    for right, item in enumerate(items):
        note = ""
        if item in last_pos and last_pos[item] >= left:
            note = f"  重复！left 从 {left} 收到 {last_pos[item]+1}"
            left = last_pos[item] + 1
        last_pos[item] = right
        print(f"  right={right} 进 {item:<6}  窗口=[{left},{right}] 长{right-left+1}{note}")
    print()
    print("→ 右指针只往右走，左指针也只往右走，每个订单最多进出窗口各一次。")


# ------------------------------------------------------------------
# 第 4 段：可变窗口（求最短）——最短连续区间让营业额达标
# ------------------------------------------------------------------
def min_len_reaching_target(amounts, target):
    """可变窗口求最短：找最短一段连续订单，营业额之和 >= target。
    右指针右扩把总和加上去；够了就反复收左边，记录最短长度。"""
    left = 0
    total = 0
    best = float("inf")  # 正无穷，表示"还没找到"
    best_l = best_r = -1
    for right, v in enumerate(amounts):
        total += v
        while total >= target:           # 窗口已达标，尽量往左收
            if right - left + 1 < best:
                best = right - left + 1
                best_l, best_r = left, right
            total -= amounts[left]
            left += 1
    if best == float("inf"):
        return 0, -1, -1
    return best, best_l, best_r


def section4_shortest():
    section("第 4 段：可变窗口求最短——最短连续区间营业额达标")
    amounts = [5, 8, 4, 12, 6, 9, 3]  # 每单金额
    target = 20
    print("每单金额：", amounts)
    print("目标：连续几单加起来 >= ", target)
    length, l, r = min_len_reaching_target(amounts, target)
    print(f"最短达标段：下标 {l}~{r}，长度 {length}")
    print(f"  内容：{amounts[l:r+1]}  合计 {sum(amounts[l:r+1])}")
    print()
    print("逐单演示（进后合计 -> 达标就收缩）：")
    left, total = 0, 0
    for right, v in enumerate(amounts):
        total += v
        print(f"  right={right} 进 {v}，窗口内合计 {total}")
        while total >= target:
            print(f"       达标！记长度 {right-left+1}，出 {amounts[left]}（left {left}→{left+1}），剩余 {total - amounts[left]}")
            total -= amounts[left]
            left += 1
    print()
    print("→ 达标就收缩，找'刚刚够'的那一段；while 而不是 if，因为收一次可能还达标。")


# ------------------------------------------------------------------
# 第 5 段：复杂度 + 边界
# ------------------------------------------------------------------
def section5_complexity():
    section("第 5 段：复杂度与边界")
    print("时间复杂度：O(n) —— 左右指针各只往右走，最多各走 n 步")
    print("空间复杂度：O(1)（固定窗口）/ O(k)（存字典，k 是窗口内不同元素数）")
    print()
    print("边界测试：")
    print("  固定窗口 k=0      ->", fixed_window_sum([1, 2, 3], 0))
    print("  固定窗口 k>长度    ->", fixed_window_sum([1, 2], 5))
    print("  空列表求最长       ->", longest_unique_window([]))
    print("  全重复求最长       ->", longest_unique_window(["a", "a", "a", "a"]))
    print("  目标过大求最短     ->", min_len_reaching_target([1, 2, 3], 100))
    print("  单个元素达标       ->", min_len_reaching_target([25], 20))
    print()
    # 性能实测：暴力 vs 滑动窗口
    big = [i % 10 for i in range(2000)]
    t_brute = timeit.timeit(lambda: brute_window_sum(big, 100)[1], number=3)
    t_slide = timeit.timeit(lambda: fixed_window_sum(big, 100), number=3)
    print(f"性能实测（2000 元素，窗口 100，各跑 3 次，一次测量有波动）：")
    print(f"  暴力重复求和 {t_brute:.6f}s  /  滑动窗口 {t_slide:.6f}s")
    print(f"  约 {t_brute / t_slide:.0f} 倍差距（看数量级，别纠结具体数）")


# ------------------------------------------------------------------
# 第 6 段：实战——奶茶店订单流分析助手
# ------------------------------------------------------------------
def order_insight(items, amounts, target):
    """实战：给一段订单流和每单金额，输出两个分析结论。"""
    length, l, r = longest_unique_window(items)
    print(f"  ① 最长无重复口味连续段：{length} 单（下标 {l}~{r}）{items[l:r+1]}")
    slen, sl, sr = min_len_reaching_target(amounts, target)
    if slen:
        print(f"  ② 营业额达标最短段：{slen} 单（下标 {sl}~{sr}）合计 {sum(amounts[sl:sr+1])} 元")
    else:
        print("  ② 这段订单加起来也达不到目标营业额")


def section6_practice():
    section("第 6 段：实战——奶茶店订单流分析助手")
    items = ["珍珠奶茶", "冰美式", "柠檬水", "冰美式", "热可可", "抹茶拿铁", "柠檬水"]
    amounts = [12, 10, 8, 10, 15, 14, 8]
    print("今日订单流：", items)
    print("每单金额：  ", amounts)
    print(f"分析（目标营业额 30 元）：")
    order_insight(items, amounts, 30)


def main():
    section1_window_concept()
    section2_fixed_window()
    section3_longest()
    section4_shortest()
    section5_complexity()
    section6_practice()
    print("\n" + SEP)
    print("本课完：窗口 = 左右两指针夹住的连续区间；右扩左收，一趟 O(n) 搞定最长/最短。")
    print(SEP)


if __name__ == "__main__":
    main()
