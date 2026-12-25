# -*- coding: utf-8 -*-
"""
第 20 课：队列（Queue）—— 先进先出 FIFO
奶茶店「排队叫号」系统：先来先服务，早取的号先被叫到。

本课六段：
  【1】队列是什么：生活化排队，与上一课「栈」对照
  【2】用 list 做队列：append 入队 / pop(0) 出队，揭示头部弹出慢
  【3】队列常用操作：is_empty / peek 看队头 / size，含空队列边界
  【4】循环队列：固定格子 + 两个指针绕圈，解决头部弹出慢与「假满」
  【5】复杂度对照 + 标准库 deque 简介（了解）
  【6】实战：奶茶店排队叫号系统（FIFO 全流程）

运行方式：
    cd 算法/Python/代码
    python 第20课_队列.py
"""
from collections import deque  # 标准库双端队列，第 5 段了解用


def line(title):
    """打印分节标题，方便观察每段输出。"""
    print("\n" + "=" * 46)
    print(title)
    print("=" * 46)


# ============================================================
# 【1】队列是什么：生活化排队，与上一课「栈」对照
# ============================================================
line("【1】队列是什么：排队先来先服务（FIFO）")

print("奶茶店排队：先来的人先点单、先拿到饮品。")
print("队列（Queue）= 只允许从一头进、另一头出的结构。")
print("  - 入队 enqueue：新来的人排到队尾（队伍最后）")
print("  - 出队 dequeue：叫到号的人从队头离开（队伍最前）")
print("  - 队头 front：等待最久、最先服务的那一头")
print("  - 队尾 rear ：新来的人加入的那一头")
print()
print("与上一课「栈」对照：")
print("  栈：同一头进出 → 后进先出 LIFO（叠盘子，最后放的先拿）")
print("  队：两头分开进 → 先进先出 FIFO（排队，先来的先走）")


# ============================================================
# 【2】用 list 做队列：append 入队 / pop(0) 出队
# ============================================================
line("【2】用 list 做队列：尾部入队快，头部出队慢")

# list 尾部当队尾：append 入队（快，均摊 O(1)，承接第 16 课）
# list 头部当队头：pop(0) 出队（慢，要挪动后面所有元素 O(n)）
q = []
order_no = 1
for name in ["珍珠奶茶", "冰美式", "柠檬水"]:
    q.append(name)                       # 入队：排到队尾
    print("入队（取号 %d）：%s → 当前队伍 %s" % (order_no, name, q))
    order_no += 1

# 出队：从头拿走，先来的先服务
while q:
    served = q.pop(0)                    # 出队：队头离开
    print("出队（叫号服务）：%s ← 剩余队伍 %s" % (served, q))

print("结论：队伍顺序 = 入队顺序，先进先出，符合排队直觉。")
print("但 pop(0) 每叫一次号，要把后面每个人往前挪一格——人越多越慢。")

# 用「数挪动次数」量化 pop(0) 的成本（延续第 14 课数次数思路，不掐秒表）
for n in [5, 10, 20]:
    demo = list(range(n))                # 造 n 个人的队伍
    moves = 0
    while demo:
        moves += len(demo) - 1           # pop(0) 后，后面 len-1 个各挪一格
        demo.pop(0)
    print("队伍 %2d 人：pop(0) 全部出队共挪动 %3d 次" % (n, moves))


# ============================================================
# 【3】队列常用操作：is_empty / peek / size（含空队列边界）
# ============================================================
line("【3】队列常用操作与空队列边界")

def is_empty(queue):
    """判空：队伍里没人了吗？"""
    return len(queue) == 0


def peek(queue):
    """看队头是谁，但不叫号（不取走）。空队返回 None，不报错。"""
    if is_empty(queue):
        return None
    return queue[0]


def size(queue):
    """数队伍里还有几个人。"""
    return len(queue)


q2 = []
print("空队：is_empty=%s，peek=%s，size=%d" % (is_empty(q2), peek(q2), size(q2)))
q2.append("珍珠奶茶")
q2.append("冰美式")
print("入队两杯后：is_empty=%s，peek=%s（队头），size=%d" %
      (is_empty(q2), peek(q2), size(q2)))
served = q2.pop(0)
print("叫号一次：服务 %s，新的队头 peek=%s，size=%d" %
      (served, peek(q2), size(q2)))
print("提醒：peek / pop(0) 前先判空，空队列直接取会报错（见课程常见错误）。")


# ============================================================
# 【4】循环队列：固定格子 + 两个指针绕圈
# ============================================================
line("【4】循环队列：让头部出队也变成 O(1)")

"""
思路（生活化）：把队伍想成一圈固定座位（比如 4 个座位）。
  - head 指针指向「队头座位」，叫号从这里走；
  - tail 指针指向「下一个空座位」，新来的人坐这里；
  - 坐到最后一个座位后，下一个又绕回第 0 个座位（取模 % 实现绕圈）。
这样叫号只动 head 指针、入队只动 tail 指针，谁都不用挪座位 → 都 O(1)。

一个细节：空座位要留 1 个当「哨兵」，才能分清「队满」和「队空」。
  队空：head == tail
  队满：(tail + 1) % 容量 == head
  实际上最多装 容量-1 个人。
"""


class CircularQueue:
    """循环队列：固定容量，头尾指针绕圈，入队出队都 O(1)。"""

    def __init__(self, capacity):
        self.capacity = capacity          # 座位总数
        self.items = [None] * capacity    # 一圈固定座位
        self.head = 0                     # 队头座位编号
        self.tail = 0                     # 下一个空座位编号

    def is_empty(self):
        """队空：头和尾指向同一座位。"""
        return self.head == self.tail

    def is_full(self):
        """队满：tail 再往前一个就撞上 head（绕圈用 %）。"""
        return (self.tail + 1) % self.capacity == self.head

    def enqueue(self, value):
        """入队：坐到 tail 座位，tail 往前挪一格（绕圈）。"""
        if self.is_full():
            print("  队伍满了，%s 请等下一轮（容量 %d，实际最多装 %d）" %
                  (value, self.capacity, self.capacity - 1))
            return False
        self.items[self.tail] = value
        self.tail = (self.tail + 1) % self.capacity   # 关键：取模实现绕圈
        print("  入队 %s → head=%d, tail=%d, 座位 %s" %
              (value, self.head, self.tail, self.items))
        return True

    def dequeue(self):
        """出队：从 head 座位取走，head 往前挪一格（绕圈）。"""
        if self.is_empty():
            return None
        value = self.items[self.head]
        self.items[self.head] = None      # 座位清空，方便观察
        self.head = (self.head + 1) % self.capacity
        print("  出队 %s → head=%d, tail=%d, 座位 %s" %
              (value, self.head, self.tail, self.items))
        return value

    def peek(self):
        """看队头不取走。"""
        if self.is_empty():
            return None
        return self.items[self.head]


cq = CircularQueue(4)   # 4 个座位，最多装 3 人（留 1 个哨兵）
print("建循环队列：容量 4（座位 0/1/2/3），实际最多装 3 人")
print("先入队 3 人：")
cq.enqueue("珍珠奶茶")
cq.enqueue("冰美式")
cq.enqueue("柠檬水")
print("此时队满？%s，再入队试试：" % cq.is_full())
cq.enqueue("抹茶拿铁")   # 满队，应被拒
print("叫号 2 人（head 从 0 绕到 2）：")
cq.dequeue()
cq.dequeue()
print("再入队 2 人（tail 会从 3 绕回 0）：")
cq.enqueue("热可可")
cq.enqueue("龙珠奶茶")
print("队头 peek=%s，队空？%s" % (cq.peek(), cq.is_empty()))
print("把剩下的全部叫号：")
while not cq.is_empty():
    cq.dequeue()
print("全部服务完，队空？%s" % cq.is_empty())


# ============================================================
# 【5】复杂度对照 + 标准库 deque 简介（了解）
# ============================================================
line("【5】复杂度对照与标准库 deque（了解）")

print("队列两种实现的复杂度对照：")
print("  ┌──────────────┬────────────┬──────────────┐")
print("  │ 操作         │ list       │ 循环队列      │")
print("  ├──────────────┼────────────┼──────────────┤")
print("  │ 入队（队尾） │ 均摊 O(1)  │ O(1)         │")
print("  │ 出队（队头） │ O(n) 要挪  │ O(1) 只动指针│")
print("  │ 看队头 peek  │ O(1)       │ O(1)         │")
print("  │ 容量         │ 自动变长   │ 固定，满则拒 │")
print("  └──────────────┴────────────┴──────────────┘")
print("list 简单够用、人少时无所谓；频繁从队头出队就显出循环队列的价值。")
print()
print("标准库 collections.deque（双端队列，本课只了解）：")
dq = deque(["珍珠奶茶", "冰美式"])
dq.append("柠檬水")        # 队尾入队
print("  初始+尾部入队：%s" % list(dq))
print("  出队（队头）：%s" % dq.popleft())
print("  出队（队头）：%s" % dq.popleft())
print("  deque 两头进出都 O(1)，底层就是双向循环队列，以后工程里优先用它。")


# ============================================================
# 【6】实战：奶茶店排队叫号系统（FIFO 全流程）
# ============================================================
line("【6】实战：奶茶店排队叫号系统")

class CallSystem:
    """叫号系统：取号入队，叫号出队，先来先服务。"""

    def __init__(self):
        self.waiting = []       # 等待队列：先来的排前面
        self.next_no = 1        # 下一个要发的号

    def take_number(self, name):
        """取号：新客人排到队尾。"""
        no = self.next_no
        self.next_no += 1
        self.waiting.append((no, name))   # (号, 名字) 元组，第 7 课学过
        print("  【取号】%d 号 %s，前面还有 %d 人" %
              (no, name, len(self.waiting) - 1))
        return no

    def call_next(self):
        """叫号：队头客人被服务，先来先走。"""
        if not self.waiting:
            print("  【叫号】队伍空了，暂时没人可叫")
            return None
        no, name = self.waiting.pop(0)    # 出队：队头离开
        print("  【叫号】请 %d 号 %s 点单，剩余 %d 人" %
              (no, name, len(self.waiting)))
        return (no, name)

    def show(self):
        """显示当前排队情况。"""
        if not self.waiting:
            print("  当前无人排队")
        else:
            print("  当前排队：%s" %
                  " → ".join("%d号%s" % (n, nm) for n, nm in self.waiting))


shop = CallSystem()
print("开店，三位客人依次取号：")
shop.take_number("小明")
shop.take_number("小红")
shop.take_number("小刚")
shop.show()
print("店员开始叫号（先取的号先被叫）：")
shop.call_next()
shop.call_next()
shop.show()
print("又来一位客人取号，排在最后：")
shop.take_number("小丽")
shop.show()
print("继续叫号直到队伍清空：")
while shop.waiting:
    shop.call_next()
shop.show()
print("打烊：所有客人都按先来后到服务完毕。")
