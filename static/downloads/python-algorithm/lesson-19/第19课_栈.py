# -*- coding: utf-8 -*-
"""第19课 栈（第二阶段 · 数据结构）

上一课链表：每个格子记「数据 + 下一格在哪」，格子不用挨着。
本课「栈」：给结构加一条规矩——只准从同一头进出，后进的先出（LIFO）。
生活化：叠盘子（最后放上去的盘子最先拿走）、浏览器「返回上一页」、Ctrl+Z 撤销。
重点：栈不是全新的东西，list 末尾当栈顶就是栈；链表只从头进出也就成了栈。
"""

# 分节标题工具：让运行结果清晰分段
def section(title):
    print("\n" + "=" * 46)
    print(title)
    print("=" * 46)


# 【1】栈是什么：只能从一头进出的「叠盘子」
section("【1】栈：只能从一头进出的「叠盘子」")
print("生活场景：洗好的盘子一个个往上叠（放 = 压栈），用的时候从最上面拿（取 = 弹栈）。")
print("          最后放上去的那个盘子，最先被拿走 —— 这就是「后进先出 LIFO」。")
print("生活场景：浏览器点开 A→B→C 三个网页，按「返回」先回到 B，再回到 A —— 也是栈。")
print("一句话：栈 = 只允许从同一端放入和取出的结构，后进的先出来（Last In First Out）。")


# 【2】顺序栈：用 list 的 append/pop 实现压栈弹栈
section("【2】顺序栈：list 末尾当栈顶，append 压栈 / pop 弹栈")
stack = []                       # 空栈：一个空列表
steps = 0
for drink in ["珍珠奶茶", "冰美式", "柠檬水"]:
    stack.append(drink)          # append = 压栈 push：放到末尾（栈顶）
    steps += 1
print("依次压入：珍珠奶茶 → 冰美式 → 柠檬水")
print("当前栈（右边末尾是栈顶）：", stack)
print("压栈", steps, "次；栈顶 =", stack[-1], "（最后压入的柠檬水）")

popped = []
steps = 0
while stack:                     # 只要栈里还有东西就继续弹
    popped.append(stack.pop())   # pop = 弹栈：从末尾取出（无需挪动其他元素）
    steps += 1
print("依次弹出：", popped)
print("→ 后进先出：最后压入的柠檬水最先出来；弹栈", steps, "次；弹完栈为空：", stack)


# 【3】栈的常用操作 + 边界：判空 / 看栈顶 / 数个数
section("【3】栈的常用操作：压栈 / 弹栈 / 看栈顶 / 判空 / 数个数")


def is_empty(s):
    """判空：栈里没有元素返回 True。"""
    return len(s) == 0


def peek(s):
    """看栈顶但不取出：空栈返回 None，不报错（边界保护）。"""
    if is_empty(s):
        return None
    return s[-1]


def size(s):
    """数栈里有几个元素。"""
    return len(s)


s = []
print("空栈     → is_empty:", is_empty(s), " peek:", peek(s), " size:", size(s))
s.append("珍珠奶茶")
s.append("冰美式")
print("压两杯后 → is_empty:", is_empty(s), " peek:", peek(s), " size:", size(s))
top = s.pop()
print("弹一次   → 弹出:", top, " 栈顶变:", peek(s), " size:", size(s))
while s:
    s.pop()
print("弹空后   → is_empty:", is_empty(s), " peek(保护):", peek(s))
print("→ 关键边界：弹栈/看栈顶前先判空，空栈不能直接 pop（会报错，见常见错误）。")


# 【4】链式栈：给链表加限制，只准从头进出
section("【4】链式栈：复用上一课 Node，只允许从头进出")


class Node:
    """链表节点（复用第18课写法）：data 存数据，next 指向下一格。"""

    def __init__(self, data):
        self.data = data      # 本格数据
        self.next = None      # 下一格引用，初始为空


def chain_push(top, data):
    """压栈：新节点放到最前面当新栈顶（就是第18课的头部插入）。"""
    new = Node(data)
    new.next = top            # 新节点指向旧栈顶
    return new                # 返回新节点当新栈顶


def chain_pop(top):
    """弹栈：取走栈顶，第二个节点顶上来当新栈顶（就是第18课的删头节点）。"""
    if top is None:           # 空栈：没有可弹的
        return None, None
    return top.data, top.next  # 弹出栈顶数据，返回新的栈顶引用


top = None                    # 链式栈的栈顶指针，None 表示空栈
for drink in ["珍珠奶茶", "冰美式", "柠檬水"]:
    top = chain_push(top, drink)
print("链式栈从头压入三杯，当前栈顶:", top.data, "（柠檬水）")
a, top = chain_pop(top)
b, top = chain_pop(top)
c, top = chain_pop(top)
print("弹出顺序:", a, "→", b, "→", c, "（后进先出，和顺序栈一样）")
print("弹空后栈顶:", top, "（None 表示空栈）")
print("→ 结论：链表只允许「从头进、从头出」，就变成了栈。栈是链表的 restricted 版。")


# 【5】复杂度对照 + 顺序栈 vs 链式栈
section("【5】复杂度：压栈/弹栈为什么都是 O(1)")
print("  顺序栈(list)：末尾 append / 末尾 pop —— 不用挪动任何元素        → O(1)")
print("  链式栈(链表)：头部加新节点 / 删头节点 —— 只改一两根线          → O(1)")
print("  看栈顶 peek ：list 用 [-1] / 链表用 top.data —— 直接拿到       → O(1)")
print("  空间        ：压进 n 个元素就占 n 个格子                        → O(n)")
print("  对照下一课「队列」：栈是同一头进出（后进先出），队列是一头进另一头出（先进先出）。")
print("  补充：list 偶尔扩容会搬一次家（第16课），但不常发生，均摊下来每次压栈仍算 O(1)。")


# 【6】实战：点单「撤销 / 重做」—— 浏览器返回键同款
section("【6】实战：奶茶店点单「撤销 / 重做」（Ctrl+Z 同款）")

history = []                  # 操作历史栈：每点一单压入，撤销就弹出


def add_order(name):
    """点一单：压入历史栈。"""
    history.append(name)
    print("  点单:", name, "→ 历史深度", len(history))


def undo():
    """撤销一步：弹出历史栈顶；栈空则提示。"""
    if is_empty(history):
        print("  没有可撤销的操作了")
        return
    gone = history.pop()
    print("  撤销:", gone, "→ 剩", len(history), "步")


add_order("珍珠奶茶")
add_order("冰美式×2")
add_order("柠檬水")
print("当前点单历史:", history)
undo()
undo()
print("撤销两次后:", history)

# 重做：需要第二个栈暂存「刚撤销掉的操作」
redo_stack = []
one_more = history.pop()
redo_stack.append(one_more)
print("再撤销一步:", history, " 暂存重做栈:", redo_stack)
history.append(redo_stack.pop())
print("点「重做」后:", history)
print("→ 撤销/重做、浏览器前进后退，底层都是两个栈在配合。下一课学「队列」：排队先来先服务。")
