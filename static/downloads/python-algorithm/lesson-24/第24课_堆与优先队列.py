# -*- coding: utf-8 -*-
"""
第24课 堆与优先队列 —— 本课完整示例代码

生活背景：急诊分诊台。来了很多病人，每人一个「病情等级」数字（1 最急、数字越大越轻）。
护士要随时能立刻挑出「最急」那位，新病人来了还能插队。
普通队列只能先来先服务（第20课），做不到「按急迫程度随时捞最急的」。
「堆」就是专门快速拿最值的结构，配合「优先队列」这个用法。

本课全部只用标准库 / 自己写，不装第三方包。
运行：python 第24课_堆与优先队列.py
"""

import heapq  # Python 自带的堆工具，第 5 段用


def line(title):
    """打印一个小标题，方便看清每段在做什么。"""
    print("\n" + "=" * 46)
    print(title)
    print("=" * 46)


# ---------------------------------------------------------------
# 第 1 段：什么是「堆」
# ---------------------------------------------------------------
line("第1段 什么是堆：一棵用列表装的完全二叉树")
print("堆 = 一棵特殊的二叉树，满足两条规矩：")
print("  1) 完全二叉树：从上到下、从左到右把节点填满，不留空位。")
print("  2) 小顶堆：每个「父节点」都不大于它的孩子。")
print("所以最小的数永远在「树根」。树根在列表里就是第 0 个位置。")
print()
print("看这组病情等级，放进小顶堆后长这样（数组 = 从上到下逐层读）：")
heap_show = [1, 3, 2, 7, 5, 4]
print("  列表:", heap_show, "→ 树根是", heap_show[0], "（最小的 1）")
print("  画成树：")
print("          1        <- 下标0，最小，最急")
print("        /   \\")
print("       3     2     <- 下标1、2")
print("      / \\   /")
print("     7   5 4      <- 下标3、4、5")
print("  检查：3<=7、3<=5、2<=4 —— 每个爹都不大于孩子，成立。")


# ---------------------------------------------------------------
# 第 2 段：列表存树，父子下标怎么算
# ---------------------------------------------------------------
line("第2段 父子下标公式（不用指针，靠算数找亲戚）")
print("堆一般用列表存，节点编号 = 列表下标。三条公式要背下来：")
print("  父节点下标   = (i - 1) // 2")
print("  左孩子下标   = 2 * i + 1")
print("  右孩子下标   = 2 * i + 2")
print()
data = [1, 3, 2, 7, 5, 4]
for i in range(len(data)):
    parent = (i - 1) // 2
    left = 2 * i + 1
    right = 2 * i + 2
    p = data[parent] if i > 0 else None
    l = data[left] if left < len(data) else None
    r = data[right] if right < len(data) else None
    print(f"  下标{i} 值{data[i]} | 父={p}(下标{parent}) 左孩={l} 右孩={r}")
print("下标 0 没有父节点，所以父节点那栏显示 None。")


# ---------------------------------------------------------------
# 第 3 段：手写小顶堆 —— push 上浮 / pop 下沉
# ---------------------------------------------------------------
line("第3段 手写小顶堆：push 上浮、pop 下沉（数交换次数）")


class MinHeap:
    """自己写的小顶堆。每次交换都记数，方便看清效率。"""

    def __init__(self):
        self.data = []   # 用列表存这棵树
        self.swaps = 0   # 交换计数器，纯教学用

    def _sift_up(self, i):
        """上浮：新来的数太小，就一路和爹交换，直到爹比它小。"""
        while i > 0:
            parent = (i - 1) // 2
            if self.data[parent] <= self.data[i]:
                break               # 爹已经比我小，位置对了
            self.data[parent], self.data[i] = self.data[i], self.data[parent]
            self.swaps += 1
            i = parent              # 换上去后，继续和新的爹比

    def push(self, value):
        """插入：先放到最后当叶子，再让它上浮到该在的位置。"""
        self.data.append(value)
        self._sift_up(len(self.data) - 1)

    def _sift_down(self, i):
        """下沉：树根被换掉后，让它和更小的孩子交换，一路沉下去。"""
        n = len(self.data)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            smallest = i            # 先假设自己最小
            if left < n and self.data[left] < self.data[smallest]:
                smallest = left
            if right < n and self.data[right] < self.data[smallest]:
                smallest = right
            if smallest == i:
                break               # 孩子都比自己大，位置对了
            self.data[i], self.data[smallest] = self.data[smallest], self.data[i]
            self.swaps += 1
            i = smallest            # 沉下去后继续和下一层的孩子比

    def pop(self):
        """弹出最小值：拿走树根，把最后一个叶子挪到树根再下沉。"""
        if not self.data:
            return None             # 空堆，返回 None（安全做法）
        top = self.data[0]          # 树根就是最小值
        last = self.data.pop()      # 摘掉最后一个叶子
        if self.data:               # 堆里还有东西，才需要把 last 放回去
            self.data[0] = last
            self._sift_down(0)
        return top

    def peek(self):
        """只看最急的是谁，不拿走。"""
        return self.data[0] if self.data else None

    def __len__(self):
        """让 len(堆对象) 能用。"""
        return len(self.data)


h = MinHeap()
print("依次插入病情等级：7, 3, 8, 1, 5")
for v in [7, 3, 8, 1, 5]:
    h.push(v)
    print(f"  插入 {v} → 堆={h.data}，树根(最急)={h.peek()}，累计交换{h.swaps}次")
print("插入完成，堆=", h.data)
print("开始逐个叫号（每次弹出最急的）：")
order = []
while len(h) > 0:
    order.append(h.pop())
print("  叫号顺序:", order, "→ 从小到大，正是优先队列要的效果")


# ---------------------------------------------------------------
# 第 4 段：另一种建堆方法 heapify（一堆数据直接整理成堆）
# ---------------------------------------------------------------
line("第4段 建堆两种方法对比：逐个 push vs 一次性 heapify")


def build_by_push(items):
    """方法一：空堆开始，一个一个插。"""
    h = MinHeap()
    for v in items:
        h.push(v)
    return h.swaps


def build_by_heapify(items):
    """方法二：先把数据摆成树，从最后一个爹开始往前下沉。"""
    h = MinHeap()
    h.data = list(items)                # 直接摆好，不算插入
    # 最后一个非叶子节点下标 = n//2 - 1，从它往前依次下沉
    for i in range(len(h.data) // 2 - 1, -1, -1):
        h._sift_down(i)
    return h.swaps, h.data


import random
random.seed(7)  # 固定随机种子，保证每次运行输出一致，方便核对
for n in [8, 100, 1000]:
    items = [random.randint(1, 10000) for _ in range(n)]
    push_swaps = build_by_push(items)
    heapify_swaps, built = build_by_heapify(items)
    print(f"  n={n:4d}: 逐个push交换 {push_swaps:5d} 次 | "
          f"heapify交换 {heapify_swaps:5d} 次")
print("结论：数据越多，heapify 省下的交换越明显。一次性建堆用 heapify 更划算。")
print("（这里数的是『交换次数』，不是秒数；次数不受电脑快慢影响，便于公平比较。）")


# ---------------------------------------------------------------
# 第 5 段：复杂度 + Python 自带 heapq
# ---------------------------------------------------------------
line("第5段 复杂度 + 标准库 heapq")

print("小顶堆的复杂度（n 是堆里元素个数）：")
print("  看最值 peek   O(1)     —— 树根就在第 0 个位置，直接读")
print("  插入 push     O(log n) —— 最多从底往上换 log n 层")
print("  弹出 pop      O(log n) —— 最多从顶往下换 log n 层")
print("  建堆 heapify  O(n)      —— 不是 n 次插入，更省")
print()

# heapq 是 Python 自带工具，底层就是小顶堆，操作同一个列表
room = []                          # 普通列表，heapq 直接把它当堆用
for v in [7, 3, 8, 1, 5]:
    heapq.heappush(room, v)        # 入堆
print("用 heapq 插入后，内部列表:", room)
print("  heapq.heappop 依次弹出:", end=" ")
while room:
    print(heapq.heappop(room), end=" ")
print()

nums = [5, 2, 9, 1, 7, 3]
heapq.heapify(nums)                # 把已有列表原地变成堆
print("heapify([5,2,9,1,7,3]) →", nums)
print("nsmallest(3, [5,2,9,1,7,3]) →", heapq.nsmallest(3, [5, 2, 9, 1, 7, 3]))
print("注意：heapq 是『小顶堆』，想要『最大优先』，常见技巧是存相反数。")


# ---------------------------------------------------------------
# 第 6 段：实战 —— 急诊分诊叫号系统
# ---------------------------------------------------------------
line("第6段 实战：急诊分诊叫号系统（谁最急先看）")

class Patient:
    """病人：名字 + 病情等级（数字越小越急）。"""

    def __init__(self, name, level):
        self.name = name
        self.level = level

    def __repr__(self):
        return f"{self.name}(等级{self.level})"

    # 让 heapq 会比较大小：按病情等级比，等级小的排前面
    def __lt__(self, other):
        return self.level < other.level


waiting = []   # 候诊堆
arrivals = [
    ("张三", 5), ("李四", 2), ("王五", 7),
    ("赵六", 1), ("孙七", 3),   # 这五位先到
]
print("病人陆续到达，先按等级排队（不按先来后到）：")
for name, level in arrivals:
    heapq.heappush(waiting, Patient(name, level))
print("  当前最急的是:", waiting[0])

print("医生开始叫号，每次叫走最急的一位：")
seen = []
while waiting:
    p = heapq.heappop(waiting)
    seen.append(f"{p.name}({p.level})")
    print("  → 叫到", p.name, "等级", p.level)
print("  就诊顺序:", " → ".join(seen))

# 中途来了个更急的，验证「插队」
waiting2 = []
for name, level in [("甲", 4), ("乙", 6), ("丙", 8)]:
    heapq.heappush(waiting2, Patient(name, level))
print("候诊区现有:", [str(p) for p in waiting2], "最急:", waiting2[0].name)
heapq.heappush(waiting2, Patient("急救-丁", 1))  # 突发急症，等级 1
print("突然来了急救-丁(等级1) 插队 → 现在最急:", waiting2[0].name)
print("下一位先看:", heapq.heappop(waiting2).name)

print("\n本课结束：堆能随时快速拿到『最值』，这就是优先队列的核心。")
