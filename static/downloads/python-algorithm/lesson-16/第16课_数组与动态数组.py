# -*- coding: utf-8 -*-
"""
第 16 课：数组与动态数组 —— 奶茶店「货架格子」

第二阶段第一个数据结构。从已学的 Python 列表出发讲清三件事：
  1. 数组在内存里怎么排队（连续格子、等宽、按下标编号）
  2. 按下标取值为什么快（地址一步算出 O(1)，对比第14课顺序查找 O(n)）
  3. 列表为什么能自动变长（动态数组：容量 + 满了扩容搬家）

并用第 15 课的复杂度记号衡量数组操作，timeit 实测尾部追加 vs 头部插入。

运行环境：Python 3.13.x，只用标准库。
运行命令：python 第16课_数组与动态数组.py
"""

import sys
import timeit


def title(text):
    """打印段标题，方便在输出里定位每一段。"""
    print("\n" + "=" * 56)
    print(text)
    print("=" * 56)


# ============================================================
# 第 1 段：数组是什么 —— 一排编号的货架格子
# ============================================================
def section1_what_is_array():
    title("第1段 数组是什么：一排编号的货架格子")

    # 奶茶店货架有 6 个格子，从左到右编号 0~5，每格放一种饮品。
    # 数组（array）= 一段连续空间切成若干个等宽的格子，按下标编号。
    # 术语：数组——把一批相同类型的数据连续存放、靠下标访问的结构。
    shelf = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁", "热可可", "橘子汽水"]

    print("货架（数组）从左到右编号：")
    for i, drink in enumerate(shelf):
        print("  格子 %d -> %s" % (i, drink))

    print("\n数组的三个特点：")
    print("  1. 连续：格子一个挨一个，中间不留空")
    print("  2. 等宽：每格占一样大的空间（存同一类东西）")
    print("  3. 有编号：下标从 0 开始，报编号就能取货")
    print("-> Python 的 list 就是一个『动态数组』，上面的 shelf 就是数组。")


# ============================================================
# 第 2 段：按下标为什么快 —— 地址一步算出
# ============================================================
def section2_index_is_fast():
    title("第2段 按下标取值为什么快：一步算出地址")

    # 假设货架从内存地址 1000 开始，每格占 8 字节（等宽）。
    # 取第 i 格：地址 = 起点 + i × 每格宽度，一次乘法一次加法就得到。
    # 这叫「随机访问」：取第 0 格还是第 1000 格步数都一样 —— O(1)。
    base = 1000
    cell_width = 8
    print("假设起点地址 1000、每格 8 字节：")
    for i in (0, 3, 5):
        address = base + i * cell_width
        print("  第 %d 格地址 = 1000 + %d×8 = %d，直接去取" % (i, i, address))

    # 对比第 14 课顺序查找：按名字找要从头一格格翻。
    shelf = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁", "热可可"]
    target = "抹茶拿铁"
    steps = 0
    for drink in shelf:
        steps += 1
        if drink == target:
            break
    print("\n按名字找（顺序查找，第14课）：翻了 %d 次才找到 %s —— O(n)" % (steps, target))
    print("按编号取（shelf[3]）：一步到位，不用翻前面的 —— O(1)")
    print("-> 关键区别：数组靠『编号』定位快，靠『内容』定位还是要逐个翻。")


# ============================================================
# 第 3 段：静态数组 vs 动态数组
# ============================================================
def section3_static_vs_dynamic():
    title("第3段 静态数组 vs 动态数组")

    # 静态数组：造好就固定长度。元组 () 可以看作「固定长度的数组」。
    fixed = ("珍珠奶茶", "冰美式", "柠檬水")
    print("静态数组（元组）：长度固定为 %d，想加第 4 样只能造个新的" % len(fixed))
    new_fixed = fixed + ("热可可",)
    print("  新造一个：%s，长度 %d（原来的没变）" % (new_fixed, len(new_fixed)))

    # 动态数组：列表 list，长度能变，append 直接往后加。
    dynamic = ["珍珠奶茶", "冰美式", "柠檬水"]
    print("\n动态数组（列表）：一开始 %d 样" % len(dynamic))
    dynamic.append("热可可")
    print("  append 一个：%s，长度 %d（同一个列表变长了）" % (dynamic, len(dynamic)))
    print("-> Python 的 list 是动态数组：不用管容量，假装空间无限。")


# ============================================================
# 第 4 段：扩容搬家 —— 动态数组为什么能自动变长
# ============================================================
class MiniArray:
    """极简「动态数组」模型：容量满了就换更大空间、把东西搬过去。

    真实 list 的扩容策略更复杂，但核心动作一样：
    预留空间 -> 装满 -> 换更大空间 -> 逐个搬过去。
    """

    def __init__(self):
        self.capacity = 4                      # 容量：格子总数
        self.data = [None] * self.capacity     # 存东西的连续空间
        self.size = 0                          # 实际装了几个
        self.moves = 0                         # 累计搬家次数（教学计数）

    def append(self, value):
        if self.size == self.capacity:
            # 满了：容量翻倍，造新空间，把旧的逐个搬过去 —— 这一步 O(n)
            old = self.data
            self.capacity *= 2
            self.data = [None] * self.capacity
            for i in range(self.size):
                self.data[i] = old[i]
                self.moves += 1
            print("    [扩容] 容量 %d -> %d，搬了 %d 个旧元素" %
                  (self.capacity // 2, self.capacity, self.size))
        self.data[self.size] = value
        self.size += 1

    def summary(self):
        return "容量 %d、装了 %d 个、累计搬家 %d 次" % (self.capacity, self.size, self.moves)


def section4_growth():
    title("第4段 扩容搬家：列表为什么能自动变长")

    arr = MiniArray()
    print("往初始容量 4 的动态数组里加 10 样饮品：")
    for i in range(1, 11):
        arr.append("饮品%d" % i)
    print("\n结果：%s" % arr.summary())

    # 用真实 list + sys.getsizeof 观察：占用字节数会在某些点突然变大，
    # 说明它偷偷换了更大的空间。数值随 Python 版本略有差异，看「跳变」即可。
    print("\n观察真实 list：append 过程中占用字节数的跳变（看跳变，不看具体数字）")
    real = []
    last = sys.getsizeof(real)
    print("  0 个元素：%d 字节" % last)
    for i in range(1, 11):
        real.append(i)
        now = sys.getsizeof(real)
        if now != last:
            print("  %2d 个元素：%d 字节 <- 容量变大（搬家）" % (i, now))
            last = now
    print("-> 平时 append 快 O(1)；偶尔扩容搬家 O(n)。摊到很多次看平均仍算 O(1)（均摊）。")


# ============================================================
# 第 5 段：复杂度表 + timeit 实测
# ============================================================
def section5_complexity_and_benchmark():
    title("第5段 数组操作复杂度 + timeit 实测")

    print("操作对照表（n 为元素个数）：")
    print("  按下标读/写 a[i]       O(1)     一步算地址")
    print("  尾部追加 a.append(x)   均摊 O(1) 偶尔扩容")
    print("  按值查找 x in a        O(n)     从头逐个翻")
    print("  头部/中间插入 insert   O(n)     后面全要挪")
    print("  头部/中间删除 pop(0)   O(n)     后面全要挪")
    print("  尾部删除 a.pop()       O(1)     去掉最后一格")

    # 实测：尾部追加 vs 头部插入，同样做 300 次，看差多少。
    def tail_append():
        a = []
        for i in range(300):
            a.append(i)

    def head_insert():
        a = []
        for i in range(300):
            a.insert(0, i)   # 每次插到最前面，后面的元素全要往后挪

    t_tail = timeit.timeit(tail_append, number=200)
    t_head = timeit.timeit(head_insert, number=200)
    print("\ntimeit 实测（各跑 200 轮，每轮 300 次；本机一次实测，数值会波动）：")
    print("  尾部 append：%.4f 秒" % t_tail)
    print("  头部 insert：%.4f 秒" % t_head)
    if t_tail > 0:
        print("  头部大约是尾部的 %.1f 倍 —— 理论 O(n) 对 O(1)，实测吻合" % (t_head / t_tail))
    print("-> 理论复杂度预测趋势，timeit 验证本机真实速度（第15课）。")


# ============================================================
# 第 6 段：实战 —— 奶茶店货架管理
# ============================================================
def section6_practical():
    title("第6段 实战：奶茶店货架管理小助手")

    shelf = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁"]
    print("当前货架：%s" % shelf)

    # 1. 按编号取货（O(1)）
    index = 2
    print("\n[按编号取货] 取第 %d 格：%s" % (index, shelf[index]))

    # 2. 按名字查在第几格（O(n)，顺序查找）
    target = "抹茶拿铁"
    print("[按名字查位置] %s -> 第 %d 格" % (target, shelf.index(target)))

    # 3. 上新品，追加到末尾（均摊 O(1)）
    shelf.append("热可可")
    print("[上新品追加] %s" % shelf)

    # 4. 新品摆到最前面（O(n)，后面的都要挪）
    shelf.insert(0, "今日特调")
    print("[插到最前] %s" % shelf)

    # 5. 下架某样（O(n)，后面的往前挪）
    shelf.remove("柠檬水")
    print("[下架柠檬水] %s" % shelf)

    # 6. 盘点：逐个报数（O(n)）
    print("\n[盘点] 共 %d 样：" % len(shelf))
    for i, drink in enumerate(shelf):
        print("  %d. %s" % (i, drink))


def main():
    print("=" * 56)
    print("第16课 数组与动态数组 —— 奶茶店货架格子")
    print("=" * 56)
    section1_what_is_array()
    section2_index_is_fast()
    section3_static_vs_dynamic()
    section4_growth()
    section5_complexity_and_benchmark()
    section6_practical()
    print("\n" + "=" * 56)
    print("本课结束：数组连续排队 -> 按下标 O(1)；动态数组扩容 -> 追加均摊 O(1)。")


if __name__ == "__main__":
    main()
