# -*- coding: utf-8 -*-
"""第18课 链表（第二阶段 · 数据结构）

数组/字符串都是「一排连续编号格子」：按编号一步到位快，但头上插一个要整体往后挪。
链表换一种思路：每个格子（节点）只记两件事——「自己的数据」+「下一格在哪」，
格子之间不用挨着，靠线索（指针）串起来。于是头部插入只需改两根线，快；
但按编号找只能从头顺着线索一步步摸，慢。
生活化比喻：寻宝线索卡——每张卡写着「宝藏名 + 下一张卡藏在哪」。
"""

# 分节标题工具：让运行结果清晰分段
def section(title):
    print("\n" + "=" * 46)
    print(title)
    print("=" * 46)


# 【1】节点 = 数据 + 下一张卡的线索
section("【1】节点（线索卡）：数据 + 下一张卡在哪")


class Node:
    """链表的一个格子（线索卡）。

    data：这一格装的数据（宝藏名）。
    next：下一格（节点）的引用；None 表示「到头了，没有下一张卡」。
    这个 next 就是「指针 / 引用」——记住另一个对象在哪的变量。
    """

    def __init__(self, data):
        self.data = data      # 本格数据
        self.next = None      # 一开始还没连下一格，先设空


n1 = Node("珍珠奶茶")
n2 = Node("冰美式")
print("n1.data =", n1.data, " n1.next =", n1.next)
print("n1、n2 是两块各自独立的格子？", n1 is not n2)

# 把 n1 的线索指向 n2：n1 → n2
n1.next = n2
print("连好后 n1.next.data =", n1.next.data)   # 顺着线索摸到下一格的数据


# 【2】把很多卡片串成链：head 指向第一张
section("【2】串成一条链：head 指向第一张，顺着 next 走到底")


def build_linked(values):
    """把一串数据做成链表，返回头节点 head（第 1 张卡的引用）。"""
    if not values:                 # 空列表：没有卡，头就是 None
        return None
    head = Node(values[0])         # 第一张卡
    cur = head                     # cur = 当前摸到的卡，从第一张开始
    for v in values[1:]:           # 剩下的逐个挂到尾巴后面
        cur.next = Node(v)         # 当前卡的下一格指向新卡
        cur = cur.next             # 再把「当前」挪到新卡上
    return head


def traverse(head):
    """从头顺着 next 遍历整条链，数走了几步。"""
    result = []
    steps = 0
    cur = head
    while cur is not None:         # 摸到 None 说明到头了
        result.append(cur.data)
        steps += 1
        cur = cur.next             # 沿线索走到下一张卡
    return result, steps


shop = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁"]
head = build_linked(shop)
items, steps = traverse(head)
print("遍历结果：", items)
print("一共摸了", steps, "张卡（n 个节点就走 n 步 → O(n)）")
print("空链表 head =", build_linked([]), "（None 表示一张卡都没有）")


# 【3】头部插入快：只改两根线，O(1)
section("【3】头部插入：链表改两根线 vs 数组整体往后挪")


def head_insert(head, new_data):
    """在头部插一张新卡：新卡指向旧头，头改指新卡。两步，与链多长无关。"""
    new = Node(new_data)
    new.next = head                # 第 1 步：新卡的下一格 = 旧的第一张
    return new                     # 第 2 步：新的第一张 = 新卡（返回新头）


def array_head_insert(values, new_data):
    """数组头部插入：新元素放第 0 格，后面每个元素都要往后挪一格。"""
    moved = 0
    arr = [new_data] + values      # Python 的 [x]+list 会造新表、逐个搬
    moved = len(values)            # 被往后挪的元素个数 = 原来的长度
    return arr, moved


head2 = head_insert(head, "热可可")
print("链表头插后：", traverse(head2)[0], " 改线 2 根（与原来 4 张无关）")
arr, moved = array_head_insert(shop, "热可可")
print("数组头插后：", arr, " 挪动了", moved, "个元素")

head3 = head_insert(head2, "龙珠奶茶")
head4 = head_insert(head3, "冰缤纷")
print("链表再头插两次：", traverse(head4)[0], " 每次都只改 2 根线")
print("→ 链表头插 O(1)；数组头插 O(n)，n 越大数组越吃亏")


# 【4】按编号找慢：只能从头顺藤摸瓜，O(n)
section("【4】按编号找：链表从头摸 i 步 vs 数组一步算地址")


def get_by_index(head, i):
    """取第 i 个节点（从 0 开始），同时数摸了几步。"""
    steps = 0
    cur = head
    while cur is not None and steps < i:
        cur = cur.next             # 没法跳，只能一格一格往后摸
        steps += 1
    if cur is None:
        return None, steps         # 没这么长，返回空
    return cur.data, steps


for i in [0, 2, 3]:
    val, steps = get_by_index(head, i)
    print("链表取第", i, "个 =", val, " 摸了", steps, "步")
print("对比：数组 shop[3] =", shop[3], " 一步到位（O(1)，第16课的地址公式）")


# 【5】删除节点 + 复杂度对照
section("【5】删除一张卡：找到前一个，改它的 next 跳过目标")


def delete_by_value(head, target):
    """删掉第一个值为 target 的节点，返回新头。"""
    cur = head
    prev = None                    # prev 记住前一个节点，用来「改线绕过」
    steps = 0
    while cur is not None:
        steps += 1
        if cur.data == target:
            if prev is None:       # 要删的就是头：头改指第二个
                return cur.next, steps
            prev.next = cur.next   # 关键：前一个直接连到后一个，跳过 cur
            return head, steps
        prev = cur
        cur = cur.next
    return head, steps             # 没找到，原链不变


h = build_linked(["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁"])
print("删除前：", traverse(h)[0])
h, s1 = delete_by_value(h, "柠檬水")
print("删「柠檬水」后：", traverse(h)[0], " 摸了", s1, "步才找到")
h, s2 = delete_by_value(h, "珍珠奶茶")   # 删头节点
print("删头「珍珠奶茶」后：", traverse(h)[0], " 摸了", s2, "步")
print("\n操作对照（n 个节点）：")
print("  按下标取值   数组 O(1)     链表 O(n)")
print("  头部插入     数组 O(n)     链表 O(1)")
print("  按值查找     数组 O(n)     链表 O(n)")
print("  删某节点     数组 O(n)     链表 O(n)（找到后改线 O(1)）")


# 【6】实战：奶茶店「最近下单」链表
section("【6】实战：最近下单清单（新订单插头部，随时看最近点了啥）")


def order_linked(orders):
    """把订单做成链表，最新的一单放头部——这样一抬头就看到最近的。"""
    link = None
    for o in orders:               # orders 按时间从早到晚
        link = head_insert(link, o)  # 每来一单就插到最前
    return link


orders = ["珍珠奶茶×2", "冰美式×1", "柠檬水×3", "抹茶拿铁×1"]
recent = order_linked(orders)
print("最近下单清单（最新在最前）：")
for idx, name in enumerate(traverse(recent)[0]):
    print("  ", idx, ".", name)

# 用链表也能算营业额：把每单金额拆出来累加（串第 08 课 split、第 05 课累加）
total = 0.0
for o in traverse(recent)[0]:
    name, cnt = o.split("×")
    price = {"珍珠奶茶": 12, "冰美式": 10, "柠檬水": 8, "抹茶拿铁": 16}[name]
    total += price * int(cnt)
print("按链表逐单累加营业额：", total, "元")
print("→ 场景：浏览器「历史记录」「最近文件」就是这种——新纪录插头部最快")
