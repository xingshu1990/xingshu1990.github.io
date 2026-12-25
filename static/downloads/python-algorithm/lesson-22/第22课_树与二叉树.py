# -*- coding: utf-8 -*-
"""
第22课 树与二叉树 —— 奶茶店菜单分类树
第二阶段 · 数据结构与算法基础

本机运行：python 第22课_树与二叉树.py

本课定位：
- 树是什么、为什么文件目录/家谱/菜单分类都是树
- 树的术语（根/父子/叶子/层/高度）
- 二叉树：每个节点最多两个孩子
- 递归遍历（前序/中序/后序/层序）+ 统计节点数与高度
- 递归只讲"函数自己调自己 + 基线条件"够用为止，完整原理第三阶段第10课再讲
"""

from collections import deque  # 层序遍历要用到队列（第20课学过的 deque）


# ==================== 第1段：树是什么 ====================
print("=" * 56)
print("【第1段】树是什么：从奶茶店菜单分类说起")
print("=" * 56)

# 生活里的"树"到处都是：电脑文件夹一层套一层、家谱、公司组织架构、
# 奶茶店菜单——一个大类往下分小类，小类再往下是具体某杯饮品。
# 先用嵌套列表把菜单"一层套一层"的样子画出来，直观看出树的形状。
menu = [
    "饮品",
    ["奶茶", ["珍珠奶茶", "龙珠奶茶"]],
    ["咖啡", ["冰美式", "拿铁"]],
]
print("菜单分类写成嵌套列表：")
print(menu)
print("最外层是根节点「饮品」，往里一层是小类，最里面是具体饮品。")
print("数据像树枝一样一层层分叉展开——这就是一棵树（tree）。")


# ==================== 第2段：树的术语 ====================
print()
print("=" * 56)
print("【第2段】树的术语（用上面这棵菜单树对照）")
print("=" * 56)

terms = [
    ("根节点 root", "最顶端、没有上级的那个节点", "饮品"),
    ("父节点 parent", "某节点往上的那个连接点", "奶茶是珍珠奶茶的父节点"),
    ("子节点 child", "某节点往下连出来的节点", "珍珠奶茶是奶茶的子节点"),
    ("兄弟 sibling", "同一个父节点下的几个孩子", "珍珠奶茶和龙珠奶茶是兄弟"),
    ("叶子 leaf", "没有孩子的最末端节点", "珍珠奶茶、冰美式这些具体饮品"),
    ("边 edge", "两个节点之间那根连线", "奶茶—珍珠奶茶之间有一条边"),
    ("层 level", "从根往下数第几层", "饮品第1层，奶茶第2层，珍珠奶茶第3层"),
    ("高度 height", "整棵树最深有几层", "这棵菜单树高 3 层"),
]
for name, meaning, example in terms:
    print(name + " ｜ " + meaning + " ｜ 例：" + example)

print("一句话：树 = 一堆节点，用边连成「一个根、层层往下分叉」的形状。")


# ==================== 第3段：二叉树节点类 ====================
print()
print("=" * 56)
print("【第3段】二叉树：每个节点最多两个孩子")
print("=" * 56)

# 普通树一个节点可以有好几个孩子；二叉树规定最多两个，
# 分别叫「左孩子 left」和「右孩子 right」。规则简单、遍历好写，
# 下一课「二叉搜索树」就是在这两个位置上按大小放数据（本课不讲大小规则）。


class TreeNode:
    """二叉树节点：一份数据 + 最多两个孩子（左、右）。复用第18课 Node 的思路。"""

    def __init__(self, data):
        self.data = data        # 这个节点装的数据（比如「奶茶类」）
        self.left = None        # 左孩子，默认没有（None）
        self.right = None       # 右孩子，默认没有（None）

    def __repr__(self):
        # 让打印节点时看得清装的是什么
        return "TreeNode(" + self.data + ")"


# 造两个节点看看默认状态
a = TreeNode("奶茶类")
b = TreeNode("咖啡类")
print("造两个节点：a =", a, " b =", b)
print("刚造出来时 a.left =", a.left, " a.right =", a.right, "（都还没有孩子）")
a.left = TreeNode("珍珠奶茶")
a.right = TreeNode("龙珠奶茶")
print("给 a 挂上两个孩子后：a.left =", a.left, " a.right =", a.right)
print("二叉树就靠 left / right 两根「线」把节点串成一棵树。")


# ==================== 第4段：建树 + 递归遍历 ====================
print()
print("=" * 56)
print("【第4段】递归遍历：前序 / 中序 / 后序 / 层序")
print("=" * 56)


def build_menu_tree():
    """手工搭一棵菜单二叉树：每个分类最多两个孩子。"""
    root = TreeNode("饮品")
    root.left = TreeNode("奶茶类")
    root.right = TreeNode("咖啡类")
    root.left.left = TreeNode("珍珠奶茶")     # 奶茶类的左孩子
    root.left.right = TreeNode("龙珠奶茶")    # 奶茶类的右孩子
    root.right.left = TreeNode("冰美式")      # 咖啡类的左孩子
    root.right.right = TreeNode("拿铁")       # 咖啡类的右孩子
    return root


# 递归（recursion）= 函数自己调用自己。
# 两个要件：① 基线条件——什么时候停（node 是 None 就返回）；
#           ② 递归条件——怎么把问题变小（转到孩子节点继续）。
# 类比：打开一个文件夹，里面还有文件夹就继续打开，直到里面全是文件。

def preorder(node, result):
    """前序遍历：先看自己，再看左孩子，最后看右孩子（根→左→右）。"""
    if node is None:            # 基线条件：空节点，什么都不做
        return
    result.append(node.data)    # 先访问自己
    preorder(node.left, result)  # 再去左子树（问题变小）
    preorder(node.right, result)  # 最后去右子树


def inorder(node, result):
    """中序遍历：先左孩子，再看自己，最后右孩子（左→根→右）。"""
    if node is None:
        return
    inorder(node.left, result)
    result.append(node.data)
    inorder(node.right, result)


def postorder(node, result):
    """后序遍历：先左孩子，再右孩子，最后看自己（左→右→根）。"""
    if node is None:
        return
    postorder(node.left, result)
    postorder(node.right, result)
    result.append(node.data)


def levelorder(root):
    """层序遍历：从上到下一层一层看。用第20课的队列 deque 实现。"""
    result = []
    if root is None:
        return result
    q = deque([root])            # 根先入队
    while q:
        cur = q.popleft()        # 队头出队，先来的先看
        result.append(cur.data)
        if cur.left is not None:  # 左孩子入队，留到后面看
            q.append(cur.left)
        if cur.right is not None:  # 右孩子入队
            q.append(cur.right)
    return result


root = build_menu_tree()

pre = []
preorder(root, pre)
print("前序（根→左→右）：", pre)

mid = []
inorder(root, mid)
print("中序（左→根→右）：", mid)

post = []
postorder(root, post)
print("后序（左→右→根）：", post)

lev = levelorder(root)
print("层序（一层层看）：", lev)

print("四种顺序访问的是同一棵树的同 7 个节点，只是看的先后不同。")


# ==================== 第5段：统计节点数 / 叶子 / 高度 ====================
print()
print("=" * 56)
print("【第5段】统计：几个节点、几片叶子、树有多高")
print("=" * 56)


def count_nodes(node):
    """数节点总数：自己算 1 个，加上左子树、右子树的。"""
    if node is None:
        return 0
    return 1 + count_nodes(node.left) + count_nodes(node.right)


def count_leaves(node):
    """数叶子：没有孩子的节点才算叶子。"""
    if node is None:
        return 0
    if node.left is None and node.right is None:  # 左右都没孩子 = 叶子
        return 1
    return count_leaves(node.left) + count_leaves(node.right)


def tree_height(node):
    """树高：空节点算 0 层，自己这层算 1，再加左右里更深的那边。"""
    if node is None:
        return 0
    return 1 + max(tree_height(node.left), tree_height(node.right))


# 用计数器记录前序遍历到底访问了几个节点（延续第14课"数次数"的思路）
visit_count = [0]


def preorder_count(node):
    if node is None:
        return
    visit_count[0] += 1          # 访问一个节点，计数器 +1
    preorder_count(node.left)
    preorder_count(node.right)


preorder_count(root)

print("节点总数：", count_nodes(root))
print("叶子数量：", count_leaves(root), "（4 款具体饮品）")
print("树的高度：", tree_height(root), "层")
print("前序遍历访问次数：", visit_count[0], "（正好等于节点总数：每个节点只访问一次）")


# ==================== 第6段：实战 菜单查询小助手 ====================
print()
print("=" * 56)
print("【第6段】实战：奶茶店菜单查询小助手")
print("=" * 56)


def print_menu(node, level=0):
    """按树的层级缩进打印菜单，一眼看清分类结构。"""
    if node is None:
        return
    prefix = "    " * level + ("├─ " if level > 0 else "")
    print(prefix + node.data)
    print_menu(node.left, level + 1)
    print_menu(node.right, level + 1)


def collect_leaves(node, out):
    """把某个节点下面的所有叶子（具体饮品）收集到 out 列表。"""
    if node is None:
        return
    if node.left is None and node.right is None:
        out.append(node.data)
        return
    collect_leaves(node.left, out)
    collect_leaves(node.right, out)


def find_drinks(node, target):
    """按分类名查找，返回该分类下所有饮品；找不到返回 None。"""
    if node is None:
        return None
    if node.data == target:         # 找到这个分类
        drinks = []
        collect_leaves(node, drinks)
        return drinks
    found = find_drinks(node.left, target)   # 先去左子树找
    if found is not None:
        return found
    return find_drinks(node.right, target)   # 再去右子树找


print("今日菜单（树状）：")
print_menu(root)

print("\n查询「奶茶类」下有哪些饮品：", find_drinks(root, "奶茶类"))
print("查询「咖啡类」下有哪些饮品：", find_drinks(root, "咖啡类"))
print("查询不存在的「水果类」：", find_drinks(root, "水果类"))

print("\n菜单规模汇总：共", count_nodes(root), "个节点，其中",
      count_leaves(root), "款饮品，菜单分", tree_height(root), "层。")
print("=" * 56)
print("本课结束：树像菜单一样层层分叉，二叉树每个节点最多两个孩子，")
print("递归遍历就是从根出发，按不同先后把每个节点看一遍。")
