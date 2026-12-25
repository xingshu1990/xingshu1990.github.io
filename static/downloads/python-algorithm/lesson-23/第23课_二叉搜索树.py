# -*- coding: utf-8 -*-
"""
第23课 二叉搜索树（BST）—— 奶茶店按价格秒查价目表
第二阶段 · 数据结构与算法基础

本机运行：python 第23课_二叉搜索树.py

本课定位（承接第22课树与二叉树）：
- 给二叉树加一条"左小右大"规矩，就成了二叉搜索树 BST
- 插入 insert：按大小决定往左还是往右放
- 查找 search：每层丢掉一半，用计数器数比较次数（延续第14课"数次数不掐秒表"）
- 中序遍历 BST 一定得到从小到大有序序列（BST 最重要的性质）
- 复杂度：平衡 O(log n)、退化成一条链 O(n)
- 实战：按价格查饮品 + 按价格区间筛选
"""

from collections import deque  # 层序遍历展示树形（第20课学过的 deque）


# ==================== 第1段：什么是二叉搜索树 ====================
print("=" * 56)
print("【第1段】什么是二叉搜索树（BST）")
print("=" * 56)

# 第22课的菜单树只是"分叉"，节点放什么都行，没有大小规矩。
# 现在给二叉树加一条规矩：
#   对每个节点 —— 左子树所有数都比它小，右子树所有数都比它大。
# 加了这条规矩的二叉树，就叫「二叉搜索树」（BST, Binary Search Tree）。
# 好处：查找时能像猜数字一样"大了往左、小了往右"，每层丢掉一半。
print("普通二叉树：只管分叉，节点里放什么随便。")
print("二叉搜索树 BST：额外规定——左孩子比自己小，右孩子比自己大。")
print("有了大小规矩，查找就能'每层丢一半'：")
print("  猜 1~16 的数字，先猜 8，大了往小半边、小了往大半边，")
print("  16 个数最多猜 4~5 次——这就是 BST 查找快的原理（本课用价格演示）。")


# ==================== 第2段：BST 节点类 + 插入 ====================
print()
print("=" * 56)
print("【第2段】节点类 + 插入 insert（按大小往左或往右放）")
print("=" * 56)


class BSTNode:
    """BST 节点：价格 price 当'键'（用于比大小）+ 饮品名 drink 当'值'。复用第22课 TreeNode 思路。"""

    def __init__(self, price, drink):
        self.price = price      # 键：价格（数字，用来比大小）
        self.drink = drink      # 值：饮品名
        self.left = None        # 左孩子：装比自己便宜的
        self.right = None       # 右孩子：装比自己贵的

    def __repr__(self):
        return "节点(" + self.drink + "," + str(self.price) + ")"


def insert(node, price, drink):
    """插入一个饮品：按价格比大小，小的往左、大的往右，空位就放这。返回（可能换过的）子树根。"""
    if node is None:                 # 基线条件：走到空位，就在这儿造新节点
        return BSTNode(price, drink)
    if price < node.price:            # 比当前节点便宜 → 去左子树
        node.left = insert(node.left, price, drink)
    elif price > node.price:          # 比当前节点贵 → 去右子树
        node.right = insert(node.right, price, drink)
    else:                             # 价格相同 → 覆盖饮品名（本课价格不重复）
        node.drink = drink
    return node                       # 把（可能换了根的）子树交回上层


# 按这个顺序插入价格，能得到一棵比较"矮胖"的树
menu = [(12, "珍珠奶茶"), (8, "柠檬水"), (16, "抹茶拿铁"),
        (10, "冰美式"), (14, "热可可"), (13, "龙珠奶茶")]
root = None
for price, drink in menu:
    root = insert(root, price, drink)

print("插入顺序（价格, 饮品）：", menu)
print("插完后根节点：", root, " 根左：", root.left, " 根右：", root.right)


def level_prices(node):
    """层序遍历，只看价格，直观看出这棵树的形状。"""
    out = []
    if node is None:
        return out
    q = deque([node])
    while q:
        cur = q.popleft()
        out.append(cur.price)
        if cur.left is not None:
            q.append(cur.left)
        if cur.right is not None:
            q.append(cur.right)
    return out


print("层序看价格（从上到下）：", level_prices(root))
print("根节点 12：左边（8,10）都比它小，右边（16,14,13）都比它大——规矩成立。")


# ==================== 第3段：查找 search（每层丢一半） ====================
print()
print("=" * 56)
print("【第3段】查找 search：每层丢一半，数比较次数")
print("=" * 56)


def search(node, price, counter=None):
    """按价格找饮品，返回饮品名；找不到返回 None。counter 记录比了几次（延续第14课数次数）。"""
    if node is None:
        return None
    if counter is not None:
        counter[0] += 1               # 跟当前节点比了一次
    if price == node.price:           # 正好是这个价 → 找到
        return node.drink
    elif price < node.price:          # 比它便宜 → 只去左子树，右子树整片丢掉
        return search(node.left, price, counter)
    else:                             # 比它贵 → 只去右子树，左子树整片丢掉
        return search(node.right, price, counter)


# 顺序查找（第14课的老办法）：从头到尾逐个比，作为对照
def linear_search(items, price, counter=None):
    for p, name in items:
        if counter is not None:
            counter[0] += 1
        if p == price:
            return name
    return None


for target in [13, 8, 16, 99]:
    c1 = [0]                          # 用列表装计数器，递归里才能改（延续第22课 visit_count）
    got1 = search(root, target, c1)
    c2 = [0]
    got2 = linear_search(menu, target, c2)
    print("查价格", target,
          "｜ BST：", got1, "比", c1[0], "次",
          "｜ 顺序查找：", got2, "比", c2[0], "次")

print("看出门道：BST 一比就知道往哪边走，丢掉一半；顺序查找没头没脑从头翻到尾。")


# ==================== 第4段：中序遍历 = 有序序列（BST 核心性质） ====================
print()
print("=" * 56)
print("【第4段】中序遍历 BST，一定得到从小到大")
print("=" * 56)


def inorder(node, out):
    """中序遍历：左 → 根 → 右（第22课学过）。对 BST 来说，结果必然是有序的。"""
    if node is None:
        return
    inorder(node.left, out)
    out.append((node.price, node.drink))
    inorder(node.right, out)


ordered = []
inorder(root, ordered)
print("中序遍历（价格, 饮品）：", ordered)
prices_only = [p for p, _ in ordered]
print("只看价格：", prices_only)
print("是不是从小到大？", prices_only == sorted(prices_only), "—— BST 中序必然有序，这是它的招牌性质。")


def is_sorted(node):
    """借'中序是否有序'反过来验证这棵树是不是合法 BST。"""
    seq = []
    inorder(node, seq)
    vals = [p for p, _ in seq]
    return vals == sorted(vals)


print("验证当前树是合法 BST：", is_sorted(root))


# ==================== 第5段：复杂度 + 退化成链 ====================
print()
print("=" * 56)
print("【第5段】复杂度：理想 O(log n)，退化 O(n)")
print("=" * 56)

# 上面那棵树高 4 层，查 13 只比了 4 次——大约就是 log2(6) 的量级。
# 但如果按从小到大的顺序插入，树会歪成一条向右的链，查找就退化成顺序查找。
def tree_height(node):
    """树高（第22课学过）：空节点 0 层，自己算 1 层，再加左右更深那边。查找最坏就要比'树高'次。"""
    if node is None:
        return 0
    return 1 + max(tree_height(node.left), tree_height(node.right))


chain = None
for price, drink in sorted(menu):     # 故意按升序插入
    chain = insert(chain, price, drink)

print("升序插入后，层序看价格（歪成一条链）：", level_prices(chain))
print("矮胖树高", tree_height(root), "层；歪链高", tree_height(chain), "层（都是 6 个数据）")
print("查找最坏次数 = 树高：矮胖树最多", tree_height(root), "次 vs 歪链最多", tree_height(chain), "次")

c_good = [0]
search(root, 16, c_good)
c_bad = [0]
search(chain, 16, c_bad)
print("具体查 16（恰好在浅层）：矮胖树比", c_good[0], "次；歪链比", c_bad[0], "次")

print("结论：BST 查找理想 O(log n)（每层丢一半）；")
print("      最坏 O(n)（插成一条链，退化成顺序查找）。")
print("      所以'树要长得均衡'才快——怎么自动保持均衡，是更高级的平衡树（AVL/红黑树），以后学。")
print("      空间：每个节点存一份数据 + 两根线，O(n)；查找只用几个临时变量，额外 O(1)。")


# ==================== 第6段：实战 按价格查 + 区间筛选 ====================
print()
print("=" * 56)
print("【第6段】实战：奶茶店价目表（按价格查 + 区间筛选）")
print("=" * 56)


def price_range(node, low, high, out):
    """按价格区间[low, high]筛饮品，借大小规矩剪枝：太小不去左、太大不去右。"""
    if node is None:
        return
    if low < node.price:              # 当前价都比下限大，左子树（更小）不可能命中？不——左子树可能仍有 >=low 的
        price_range(node.left, low, high, out)
    if low <= node.price <= high:     # 当前节点在区间里 → 收下
        out.append((node.price, node.drink))
    if high > node.price:             # 还有更大的可能命中 → 去右子树
        price_range(node.right, low, high, out)


print("今日价目表（按价格从低到高）：")
for p, name in ordered:
    print("  ", p, "元 ——", name)

print("\n按价格查：12 元的是", search(root, 12), "；99 元的是", search(root, 99), "（没有这价）")

picked = []
price_range(root, 10, 15, picked)
print("预算 10~15 元能买的：", picked, "（共", len(picked), "款）")

print("=" * 56)
print("本课结束：BST = 二叉树 + 左小右大；查找每层丢一半，中序遍历必然有序；")
print("树均衡才快（O(log n)），歪成链就慢（O(n)）。")
