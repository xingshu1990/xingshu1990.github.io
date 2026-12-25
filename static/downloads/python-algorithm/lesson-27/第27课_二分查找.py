# -*- coding: utf-8 -*-
"""
第27课 · 二分查找
核心：数据必须「有序」，每次拿中间那个比一比，一次砍掉一半。
承接第 26 课线性查找：线性从头挨个找，二分专挑中间砍，数次数看差距。
"""

print("=" * 60)
print("第27课 · 二分查找：有序 + 每次砍一半")
print("=" * 60)

# ============================================================
# 第 1 段：生活化引入 —— 猜数字游戏
# ============================================================
print("\n【第 1 段】生活化引入：猜数字为什么先猜中间？")
print("-" * 60)
print("心里想一个 1~100 的数，我猜。最聪明的猜法：先猜 50。")
print("你说'大了'，那 51~100 全排除；说'小了'，1~49 全排除。")
print("一次就砍掉一半，剩下的一半再取中间猜……")
print("线性查找：从 1 开始 1、2、3……挨个问，最坏问 100 次。")
print("二分查找：50、25、37……最坏也就 7 次。")
print("关键前提：数字必须已经「从小到大排好」——没排序就没法砍一半。")


# ============================================================
# 第 2 段：标准二分查找（迭代版）—— 完整实现 + 数比较次数
# ============================================================
print("\n【第 2 段】标准二分查找：迭代版 + steps 计数")
print("-" * 60)


def binary_search(items, target):
    """在「已升序排列」的 items 里找 target。
    找到返回 (下标, 比较次数)；没找到返回 (-1, 比较次数)。
    思路：low/high 是一把「窗口」，每次看窗口中间的 mid，
          比目标小 → 丢掉左半边(low = mid + 1)；
          比目标大 → 丢掉右半边(high = mid - 1)；
          相等 → 命中，返回下标。
    """
    low = 0                 # 窗口左边界（下标）
    high = len(items) - 1   # 窗口右边界（下标）
    steps = 0               # 比较次数计数器，放循环外（第14课方法）

    while low <= high:                 # 窗口还没缩空就继续
        steps += 1                     # 每进一次循环比一次
        mid = (low + high) // 2        # 取中间下标，// 保证是整数
        guess = items[mid]             # 中间那个值

        if guess == target:
            return mid, steps          # 命中，立刻返回
        elif guess < target:
            low = mid + 1              # 目标更大，丢掉 mid 及其左边
        else:
            high = mid - 1             # 目标更小，丢掉 mid 及其右边

    return -1, steps                   # 窗口缩空，没找到


prices = [8, 10, 12, 16, 20, 25, 30, 40]   # 已升序的价目表（n=8）
print("有序价目表：", prices)
for t in [12, 40, 8, 25]:
    idx, steps = binary_search(prices, t)
    print("找 %2d → 下标 %d，比较 %d 次" % (t, idx, steps))
idx, steps = binary_search(prices, 9)
print("找  9 → 下标 %d，比较 %d 次（9 不在表里）" % (idx, steps))


# ============================================================
# 第 3 段：边界测试 —— 靶子在两头 / 不存在 / 空列表 / 单元素
# ============================================================
print("\n【第 3 段】边界测试：两头、不存在、空列表、单元素")
print("-" * 60)
print("最左边 8      →", binary_search(prices, 8))
print("最右边 40     →", binary_search(prices, 40))
print("不存在 35     →", binary_search(prices, 35))
print("空列表 [] 找5 →", binary_search([], 5))
print("单元素 [7] 找7→", binary_search([7], 7))
print("单元素 [7] 找9→", binary_search([7], 9))
print("说明：空列表 low=0, high=-1，while 不进，直接返回 (-1,0)，天然安全。")


# ============================================================
# 第 4 段：递归版二分查找（关联第22课递归两要件）
# ============================================================
print("\n【第 4 段】递归版：问题每次变小，直到窗口缩空")
print("-" * 60)


def binary_search_rec(items, target, low, high, steps=0):
    """递归二分：基线条件 low > high；问题变小：窗口缩一半往下传。"""
    if low > high:                     # 基线条件：窗口空了
        return -1, steps
    steps += 1
    mid = (low + high) // 2
    if items[mid] == target:
        return mid, steps
    elif items[mid] < target:
        return binary_search_rec(items, target, mid + 1, high, steps)
    else:
        return binary_search_rec(items, target, low, mid - 1, steps)


for t in [25, 9]:
    idx, steps = binary_search_rec(prices, t, 0, len(prices) - 1)
    print("递归找 %2d → 下标 %d，比较 %d 次" % (t, idx, steps))
print("递归和迭代答案一样；递归靠'自己调用自己'，迭代靠 while 循环。")


# ============================================================
# 第 5 段：复杂度对照 —— 线性 O(n) vs 二分 O(log n)，数次数看差距
# ============================================================
print("\n【第 5 段】线性查找 vs 二分查找：数据翻倍，次数怎么变？")
print("-" * 60)


def linear_search(items, target):
    """第26课的线性查找，拿来对照。"""
    steps = 0
    for i in range(len(items)):
        steps += 1
        if items[i] == target:
            return i, steps
    return -1, steps


# 造一批有序数据，找不存在的目标 → 逼出两者最坏次数
for n in [8, 16, 32, 64, 1000]:
    data = list(range(1, n + 1))       # [1,2,...,n]，已升序
    target = n + 999                   # 故意找不存在 → 逼出最坏次数
    _, lin = linear_search(data, target)
    _, bin_ = binary_search(data, target)
    print("n=%4d  线性最坏 %4d 次  二分最坏 %2d 次" % (n, lin, bin_))
print("规律：数据翻一倍，线性次数跟着翻倍；二分只多 1 次。")
print("线性 O(n)：次数跟着 n 涨；二分 O(log n)：n 翻倍只多 1 次。")
print("注意：二分必须有序；而且 log n 只是趋势，真实速度还看数据规模与实现（第15课原则）。")


# ============================================================
# 第 6 段：实战 —— 用价目表按价格找饮品
# ============================================================
print("\n【第 6 段】实战：按价格从价目表里找饮品")
print("-" * 60)

menu = [
    (8, "柠檬水"), (10, "冰美式"), (12, "珍珠奶茶"),
    (16, "抹茶拿铁"), (20, "芋泥波波"), (25, "水果茶"),
    (30, "旗舰套餐"), (40, "双人套餐"),
]  # (价格, 名称)，按价格升序排好
menu_prices = [p for p, name in menu]   # 取出价格列，供二分查找

print("价目表（按价格升序）：")
for p, name in menu:
    print("  %2d 元  %s" % (p, name))

for target in [20, 35]:
    idx, steps = binary_search(menu_prices, target)
    if idx != -1:
        print("查 %d 元 → %s，比 %d 次" % (target, menu[idx][1], steps))
    else:
        print("查 %d 元 → 没有这个价位，比 %d 次" % (target, steps))

print("\n本课小结：二分查找 = 有序 + 取中间 + 一次砍一半；")
print("线性 O(n) 从头找，二分 O(log n) 砍着找；前提永远是「已排序」。")
