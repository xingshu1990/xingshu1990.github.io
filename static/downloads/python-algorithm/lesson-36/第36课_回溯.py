# -*- coding: utf-8 -*-
"""
第36课 回溯：试探一步，不行就退回来换条路
核心公式：回溯 = 递归 + 撤销选择
承接第35课递归：递归负责"往深处走"，回溯多了"走不通就退回来"。
本课全部只用前面学过的知识点：列表、函数、递归、for 循环。
"""

print("=" * 56)
print("第36课 回溯：试探一步，不行就退回来换条路")
print("=" * 56)

# ---------------------------------------------------------------
# 第 1 段：生活引入 —— 走迷宫，回溯就是"带撤销的递归"
# ---------------------------------------------------------------
print("\n【第1段】生活引入：走迷宫")
print("-" * 56)
print("走进迷宫，到一个岔路口：先挑一条路往前走；")
print("如果走到死胡同（此路不通），就退回到岔路口，换另一条再试。")
print("这就是回溯：做出选择 -> 继续深入 -> 不通就撤销选择、换一条。")
print()
print("回溯三件套（每一层递归都要做这三件事）：")
print("  1. 做选择：这一步选哪个")
print("  2. 递归：基于这个选择，继续往下走")
print("  3. 撤销选择：把刚才的选择拿掉，回到上一层换别的")
print("关键：撤销选择让「同一层」能尝试所有可能，这是普通递归没有的。")

# ---------------------------------------------------------------
# 第 2 段：全排列 —— 最经典的回溯模板（数"试探次数"）
# ---------------------------------------------------------------
print("\n【第2段】全排列：把 3 款饮品排出所有先后顺序")
print("-" * 56)

drinks = ["珍珠奶茶", "冰美式", "柠檬水"]

try_count = 0   # 统计一共做了多少次"选择"（试探）


def permute(path, remaining):
    """全排列：path 是已经排好的，remaining 是还没排的"""
    global try_count
    if not remaining:
        # 基线：没得选了，说明排完一种完整顺序
        print("  一种排列:", " -> ".join(path))
        return
    for i in range(len(remaining)):
        # 1. 做选择：挑 remaining[i]
        chosen = remaining[i]
        try_count += 1
        # 2. 递归：把它放进 path，从 remaining 里去掉
        permute(
            path + [chosen],
            remaining[:i] + remaining[i + 1:]
        )
        # 3. 撤销选择：这里其实没改原列表（用的是切片生成新列表），
        #    所以 for 下一轮自然又从完整的 remaining 里挑，等价于"撤销"。


print("对", drinks, "做全排列：")
permute([], drinks)
print("一共排出 6 种；实际做选择（试探）次数 =", try_count)

# ---------------------------------------------------------------
# 第 3 段：逐轮演示 —— 把递归树展开看一遍（只演示第一层分支）
# ---------------------------------------------------------------
print("\n【第3段】逐轮演示：看清楚「深入 -> 撤销 -> 换一条」")
print("-" * 56)


def trace_permute(path, remaining, depth):
    """带缩进的演示版，打印每一层的进入与撤销"""
    pad = "  " * depth
    if not remaining:
        print(pad + "到底了 -> " + " / ".join(path))
        return
    for i in range(len(remaining)):
        chosen = remaining[i]
        rest = remaining[:i] + remaining[i + 1:]
        print(pad + "第%d层：试探选【%s】，剩下 %s" % (depth + 1, chosen, rest))
        trace_permute(path + [chosen], rest, depth + 1)
        print(pad + "第%d层：撤销【%s】，换下一个" % (depth + 1, chosen))


print("只看第一层选『珍珠奶茶』这条枝，后面两层自动展开：")
# 为了演示不被刷屏，只对固定一条分支做完整 trace
def trace_one_branch():
    pad = "  "
    rest = ["冰美式", "柠檬水"]
    chosen = "珍珠奶茶"
    print(pad + "第1层：试探选【珍珠奶茶】，剩下 " + str(rest))
    trace_permute([chosen], rest, 1)
    print(pad + "第1层：撤销【珍珠奶茶】（第一层还有别的分支，此处略）")


trace_one_branch()

# ---------------------------------------------------------------
# 第 4 段：组合（子集）—— "选 or 不选"，剪枝 + 边界
# ---------------------------------------------------------------
print("\n【第4段】组合：每个饮品选或不选，凑出所有套餐")
print("-" * 56)


def subsets(items):
    """返回所有子集；用 index 表示当前考虑到第几个"""
    result = []

    def helper(index, path):
        if index == len(items):
            result.append(list(path))
            return
        # 选它
        path.append(items[index])
        helper(index + 1, path)
        # 撤销选择
        path.pop()
        # 不选它
        helper(index + 1, path)

    helper(0, [])
    return result


two_items = ["珍珠奶茶", "冰美式"]
all_subsets = subsets(two_items)
print("对", two_items, "的所有子集：")
for s in all_subsets:
    print("  ", s)
print("共", len(all_subsets), "个子集 = 2 的", len(two_items), "次方")

print("\n边界测试：")
print("  空列表 [] ->", subsets([]))
print("  单个元素 ['柠檬水'] ->", subsets(["柠檬水"]))

# ---------------------------------------------------------------
# 第 5 段：N 皇后 —— 经典回溯，看"冲突检测"如何剪枝
# ---------------------------------------------------------------
print("\n【第5段】N 皇后：4 个皇后互不攻击，有几种摆法？")
print("-" * 56)


def solve_n_queens(n):
    """在 n×n 棋盘放 n 个皇后，互不攻击；返回所有解"""
    solutions = []
    columns = []  # columns[row] = 该行皇后放在第几列

    def is_safe(row, col):
        # 检查前面每一行放的皇后：不能同列，也不能在同一斜线
        for r in range(row):
            c = columns[r]
            if c == col:                       # 同一列
                return False
            if abs(c - col) == row - r:        # 同一斜线（斜率 ±1）
                return False
        return True

    def place(row):
        if row == n:
            # 基线：每一行都放好了，记录一个解
            solutions.append(list(columns))
            return
        for col in range(n):
            if is_safe(row, col):
                columns.append(col)   # 做选择
                place(row + 1)        # 递归下一行
                columns.pop()         # 撤销选择

    place(0)
    return solutions


sol4 = solve_n_queens(4)
print("4 皇后共有", len(sol4), "个解（每行皇后的列号，列从 0 开始）：")
for sol in sol4:
    print("  ", sol)
print("验证：4 皇后答案应为 2 个解 ->", "正确" if len(sol4) == 2 else "有错")

# ---------------------------------------------------------------
# 第 6 段：实战 —— 奶茶店"凑单方案"，回溯列出所有搭配
# ---------------------------------------------------------------
print("\n【第6段】实战：凑单小助手 —— 列出所有正好凑够目标金额的组合")
print("-" * 56)

menu = [
    ("珍珠奶茶", 12),
    ("冰美式", 10),
    ("柠檬水", 8),
    ("热可可", 15),
    ("抹茶拿铁", 14),
]
target = 22  # 想正好花 22 元

plans = []


def find_plans(index, picked, total):
    """从 menu[index:] 里挑，凑到 target；每种饮品最多点一杯"""
    if total == target:
        plans.append(list(picked))
        return
    if total > target or index == len(menu):
        # 剪枝：超预算或没得选了，直接回头（不再往下试）
        return
    name, price = menu[index]
    # 选它
    picked.append(name)
    find_plans(index + 1, picked, total + price)
    # 撤销选择
    picked.pop()
    # 不选它
    find_plans(index + 1, picked, total)


find_plans(0, [], 0)
print("菜单:", menu)
print("目标金额:", target, "元")
print("正好凑够的方案：")
if plans:
    for p in plans:
        print("  ", " + ".join(p), "=", target, "元")
else:
    print("   无")
print("共", len(plans), "种方案")

print("\n" + "=" * 56)
print("本课结束：回溯 = 递归 + 撤销选择；冲突检测/超预算用于剪枝。")
print("=" * 56)
