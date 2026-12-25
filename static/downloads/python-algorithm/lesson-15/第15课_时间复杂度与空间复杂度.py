# -*- coding: utf-8 -*-
"""
第 15 课：时间复杂度与空间复杂度 —— 奶茶店「效率体检站」

延续第 14 课「数次数」的思路，把次数升级成正式的 O() 记号。
本课只讲四件事：
  1. 为什么用 O() 记号（次数比秒数靠谱，趋势比精确值重要）
  2. 常见复杂度 O(1)/O(n)/O(n²)/O(log n) 长什么样
  3. 怎么看循环层数估计复杂度（含最容易数的错例）
  4. 空间复杂度 + timeit 实测，区分「理论复杂度」和「实际运行速度」

运行环境：Python 3.13.x，只用标准库。
运行命令：python 第15课_时间复杂度与空间复杂度.py
"""

import timeit


def title(text):
    """打印一个醒目的段标题，方便在输出里定位每一段。"""
    print("\n" + "=" * 56)
    print(text)
    print("=" * 56)


# ============================================================
# 第 1 段：从「数次数」到 O() 记号
# ============================================================
def section1_why_big_o():
    title("第1段 为什么需要 O() 记号")

    # 同一个查价算法（从头翻订单本，第14课的顺序查找），在三种电脑上的耗时。
    # 步数固定 5 次，但电脑越快每秒能做的步数越多，秒数就不同。
    steps = 5
    machines = [
        ("老电脑", 100),   # 每秒 100 步
        ("中电脑", 500),   # 每秒 500 步
        ("新电脑", 1000),  # 每秒 1000 步
    ]
    print("同样查一杯饮品，都要看 5 次：")
    for name, speed in machines:
        seconds = steps / speed
        print("  %s：5 次 / %d 步每秒 = %.4f 秒" % (name, speed, seconds))
    print("-> 秒数随电脑变，次数不变。所以用「次数」衡量算法，不掐秒表。")

    # O() 记号再做一次简化：只关心「随着数量变大，步数怎么涨」。
    # 算法甲 2n 次、算法乙 5n 次，都随 n 线性增长，所以都记作 O(n)。
    # 常数 2 和 5 被忽略——因为它们不随 n 变大而改变增长趋势。
    print("\n忽略常数，只看增长趋势：")
    for n in (10, 100, 1000):
        a = 2 * n   # 算法甲
        b = 5 * n   # 算法乙
        print("  n=%4d 时：甲 2n=%5d 次，乙 5n=%5d 次 —— 都随 n 一起涨，都记 O(n)" % (n, a, b))
    print("-> O(n) 说的是「线性增长」这个趋势，不纠结前面的 2 还是 5。")


# ============================================================
# 第 2 段：常见复杂度，用具体数字看差距
# ============================================================
def count_o1(n):
    """O(1)：不管多少杯，查一次价目表就拿到（第14课的字典查找）。"""
    prices = {"珍珠奶茶": 12.0, "抹茶拿铁": 16.0, "柠檬水": 10.0}
    return prices.get("珍珠奶茶")  # 固定 1 次定位


def steps_on(n):
    """O(n)：从头逐杯看一遍，看满 n 次。"""
    return n


def steps_pairs(n):
    """O(n²)：两两配对比一遍，n 杯要比 n*(n-1)/2 次。"""
    return n * (n - 1) // 2


def steps_halving(n):
    """O(log n)：每次砍一半，数能砍几次到 1（二分查找的思想，第三阶段细讲）。"""
    count = 0
    while n > 1:
        n = n // 2
        count += 1
    return count


def section2_common_complexities():
    title("第2段 常见复杂度：数量变大时步数怎么涨")

    # 表头：n 是杯子数，后面四列是各算法的步数
    print("%-8s %-10s %-10s %-14s %-12s" %
          ("杯数 n", "O(1)", "O(log n)", "O(n)", "O(n²)"))
    for n in (5, 10, 20, 50):
        print("%-8d %-10d %-10d %-14d %-12d" %
              (n, 1, steps_halving(n), steps_on(n), steps_pairs(n)))
    print("-> n 从 10 涨到 50（5 倍）：O(1) 不变，O(n) 涨 5 倍，")
    print("   O(n²) 从 45 涨到 1225（约 27 倍）——增长快得多。")

    print("\n一句话记法：")
    print("  O(1)    一次到位（查价目表）")
    print("  O(log n) 每次砍一半（猜数字，猜大了往小猜）")
    print("  O(n)    从头走到尾（逐杯数）")
    print("  O(n²)   两两都配对（每杯都跟别的杯比一遍）")


# ============================================================
# 第 3 段：看循环层数估计复杂度（含易错例）
# ============================================================
def loop_single(n):
    """单层循环：跑 n 次 -> O(n)。"""
    c = 0
    for i in range(n):       # i 从 0 到 n-1，一共 n 次
        c += 1
    return c


def loop_double(n):
    """双层嵌套，内外都随 n 变：n × n 次 -> O(n²)。"""
    c = 0
    for i in range(n):
        for j in range(n):   # 外层次数 × 内层次数
            c += 1
    return c


def loop_double_fixed(n):
    """易错例：双层但内层固定 3 次，n × 3 -> O(n)，不是 O(n²)。"""
    c = 0
    for i in range(n):
        for j in range(3):   # 内层次数固定为 3，不随 n 变
            c += 1
    return c


def section3_count_loops():
    title("第3段 看循环层数估计复杂度")

    print("规律：数循环「层数」，但每层的次数都要随 n 变才算。")
    for n in (5, 10, 20):
        a = loop_single(n)
        b = loop_double(n)
        c = loop_double_fixed(n)
        print("  n=%2d：单层 %2d 次 -> O(n)；双层都随n %3d 次 -> O(n²)；"
              "双层但内层固定 %2d 次 -> O(n)" % (n, a, b, c))
    print("-> 两个 for 套一起 ≠ 一定是 O(n²)。内层次数固定（这里 3 次）时，")
    print("   3 是常数被忽略，只剩外层的 n，所以还是 O(n)。")


# ============================================================
# 第 4 段：空间复杂度 —— 算法额外占多少地方
# ============================================================
def find_max_inplace(values):
    """原地找最大：只用一个变量擂主，额外空间固定 -> O(1)。"""
    champion = values[0]          # 只借了 1 个变量
    for v in values:
        if v > champion:
            champion = v
    return champion


def copy_all(values):
    """复制一份新列表：额外开了 n 个位置 -> O(n)。"""
    new_list = []                # 新列表随元素个数变大
    for v in values:
        new_list.append(v)
    return new_list


def section4_space():
    title("第4段 空间复杂度：除了数据本身，还多占了几个位置")

    prices = [12.0, 16.0, 10.0, 15.0, 8.0]
    print("奶茶店 5 杯价格：", prices)
    print("  原地找最贵：额外变量 1 个 -> O(1)，结果 %.1f 元" % find_max_inplace(prices))
    copied = copy_all(prices)
    print("  复制一份单：额外列表 %d 个位置 -> O(n)，长度 %d" % (len(copied), len(copied)))
    print("-> 时间看「做几步」，空间看「多开几个格子」。")
    print("   只借固定几个变量 = O(1)；开的东西随 n 涨 = O(n)。")


# ============================================================
# 第 5 段：timeit 实测 —— 理论与真实速度的分工
# ============================================================
def workload_linear():
    """O(n) 的工作：遍历 50 个元素。"""
    total = 0
    for i in range(50):
        total += i
    return total


def workload_quadratic():
    """O(n²) 的工作：50×50 嵌套，约 2500 步，是上面的 50 倍。"""
    total = 0
    for i in range(50):
        for j in range(50):
            total += 1
    return total


def section5_timeit():
    title("第5段 timeit 实测：同一台机器上对比真实速度")

    # timeit.timeit(函数名, number=次数)：反复跑，返回总秒数。
    # 这里各跑 2000 次，取总耗时对比。数字每台机器不同，重点是倍数关系。
    rounds = 2000
    t1 = timeit.timeit(workload_linear, number=rounds)
    t2 = timeit.timeit(workload_quadratic, number=rounds)

    # 换算成微秒（1 秒 = 1,000,000 微秒），方便读。
    us1 = t1 / rounds * 1_000_000
    us2 = t2 / rounds * 1_000_000
    ratio = us2 / us1

    print("每个函数跑 %d 次，平均每次耗时（微秒，每台机器数值不同）：" % rounds)
    print("  O(n)   遍历 50 次   ： %.2f 微秒" % us1)
    print("  O(n²)  嵌套 2500 次 ： %.2f 微秒" % us2)
    print("  O(n²) 大约是 O(n) 的 %.1f 倍" % ratio)
    print("-> 理论复杂度预测「会慢很多」，timeit 实测证实「确实慢很多」——两者对上了。")
    print("   注意：微秒数值因机器而异，不要死记；要看的是随 n 增长的倍数趋势。")
    print("   理论与实测分工：O() 预测增长趋势、不用跑；timeit 测这台机器的真实速度。")


# ============================================================
# 第 6 段：综合实战 —— 奶茶店效率体检站
# ============================================================
def health_report(n):
    """给定杯子数 n，输出「教科书估算」与「本机实测」两栏对照。"""
    print("\n【体检对象】今天 %d 杯订单" % n)
    # 教科书估算：按公式直接算步数，不用真的跑
    print("  ── 教科书估算（不运行，按公式算）──")
    print("     逐杯数一遍 O(n)   ：约 %d 步" % steps_on(n))
    print("     两两配对比 O(n²)  ：约 %d 步" % steps_pairs(n))
    print("     每次砍一半 O(log n)：约 %d 步" % steps_halving(n))
    print("     查价目表   O(1)   ：1 步（不随杯数变）")
    # 本机实测：真的数一遍循环次数（用计数器，不是掐秒表）
    counter = 0
    for i in range(n):
        # 内层从 i+1 开始：每对杯子只比一次，不重复也不自己和自己比
        for j in range(i + 1, n):
            counter += 1
    print("  ── 本机实测（真跑一遍数次数）──")
    print("     两两配对实际走了 %d 步，与估算 %d 步一致。" % (counter, steps_pairs(n)))


def section6_practice():
    title("第6段 综合实战：奶茶店效率体检站")
    for n in (4, 6, 10):
        health_report(n)
    print("\n-> 体检站做的事：先用 O() 公式快速估算，再用实测核对，")
    print("   这就是「理论选方向 + 实测验速度」的完整流程。")


def main():
    print("第 15 课 · 时间复杂度与空间复杂度 —— 奶茶店效率体检站")
    section1_why_big_o()
    section2_common_complexities()
    section3_count_loops()
    section4_space()
    section5_timeit()
    section6_practice()
    title("本课结束：复杂度 = 步数（时间）+ 格子数（空间）的增长趋势")


if __name__ == "__main__":
    main()
