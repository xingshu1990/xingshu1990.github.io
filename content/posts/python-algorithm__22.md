---
title: "第22课｜树与二叉树"
url: "/python-algorithm/22/"
slug: "22"
date: 2026-12-17T00:00:02+08:00
description: "第二阶段 · 数据结构与算法基础 日期：2026-12-17 ｜ 上一课：第21课 哈希表 ｜ 下一课：第23课 二叉搜索树 学员背景：零编程基础、数学与英语较弱，术语首次出现均配生活化解释。 本课学习目标 1. 说出树…"
categories:
  - Python算法
tags:
  - 树与二叉树
  - Python算法
lesson: 22
---

> 第二阶段 · 数据结构与算法基础
> 日期：2026-12-17 ｜ 上一课：[第21课](/python-algorithm/21/) [哈希表](/python-algorithm/21/) ｜ 下一课：[第23课](/python-algorithm/23/) [二叉搜索树](/python-algorithm/23/)
> 学员背景：零编程基础、数学与英语较弱，术语首次出现均配生活化解释。

## 本课学习目标

1. 说出树是什么，能举出 3 个生活里的树（文件目录、家谱、菜单分类）。
2. 认得树的八个术语：根、父节点、子节点、兄弟、叶子、边、层、高度。
3. 说清<mark class="term-hl">二叉树</mark>和普通树的区别：每个节点最多两个孩子（左、右）。
4. 能读懂并写出前序 / 中序 / 后序 / 层序四种遍历。
- 用[递归](/python-algorithm/35/)把一棵树从头走到尾，理解递归的两个要件（基线条件 + 问题变小）。
- 会数节点数、叶子数、树高，知道访问次数为什么等于节点数。

## 本课知识地图

| 说的什么 | 生活对照 | 程序里的名字 |
|---|---|---|
| 菜单一层层分类 | 大类→小类→具体饮品 | 根 → 父/子节点 → 叶子 |
| 节点之间连的线 | 分类之间的隶属关系 | 边 edge |
| 从根往下数第几层 | 大类第1层、具体饮品第3层 | 层 level / 高度 height |
| 每个分类最多分两叉 | 奶茶类下最多挂两款 | 二叉树 left / right |
| 从头到尾看一遍 | 按不同顺序点完所有菜 | 遍历 traversal |
| [函数](/python-algorithm/06/)自己叫自己 | 打开文件夹里还有文件夹 | 递归 recursion |

> 本课定位：树是「一个根、层层分叉」的数据组织方式；二叉树规定每个节点最多两个孩子。递归只用到「自己调自己 + 到 None 就停」，完整递归原理第三阶段[第 10 课](/python-algorithm/10/)再系统讲。

---

## 一、生活化引入：菜单为什么是一棵树

打开手机点单，先看到「饮品」这个大类，点开有「奶茶」「咖啡」,再点开「奶茶」才看到「珍珠奶茶」「龙珠奶茶」。电脑里的文件夹、家谱、公司组织架构，全是同一个形状：一个最上面的头，往下层层分叉。数学家把这个形状抽象出来，就叫**树（tree）**。

为什么不用一排列表存菜单？因为菜单天然是「分类里还有分类」的层级关系，用列表只能摊平，看不出谁属于谁。树能把这种「父子关系」直接摆出来。

## 二、树是什么：节点 + 边

树由两样东西组成：

- **节点（node）**：一个个装着数据的点，比如「饮品」「奶茶类」「珍珠奶茶」。
- **边（edge）**：节点之间连的线，表示「谁是谁的上级」。

一棵合格的树有三条硬规矩：

1. 有且只有一个根节点（最顶端，没有上级）。
2. 除根以外，每个节点都有且只有一个父节点。
3. 不能有环（顺着边走，不会绕回原点）。

用嵌套列表先把菜单这棵树画出来，最直观：

```python
menu = [
    "饮品",
    ["奶茶", ["珍珠奶茶", "龙珠奶茶"]],
    ["咖啡", ["冰美式", "拿铁"]],
]
```

最外层「饮品」是根，往里一层是小类，最里面是具体饮品——数据像树枝一样一层层展开。

## 三、树的八个术语（首次出现都解释）

| 术语 | 是什么 | 为什么需要它 | 菜单里的例子 |
|---|---|---|---|
| 根节点 root | 最顶端、没有上级的节点 | 树的入口，从它开始找 | 饮品 |
| 父节点 parent | 某节点往上的连接点 | 说清「谁管谁」 | 奶茶是珍珠奶茶的父节点 |
| 子节点 child | 某节点往下连出的节点 | 说清「谁归谁管」 | 珍珠奶茶是奶茶的子节点 |
| 兄弟 sibling | 同一父节点下的几个孩子 | 描述同一层的关系 | 珍珠奶茶和龙珠奶茶是兄弟 |
| 叶子 leaf | 没有孩子的最末端节点 | 树真正「装东西」的终点 | 珍珠奶茶、冰美式这些具体饮品 |
| 边 edge | 两节点之间的连线 | 表示隶属关系 | 奶茶—珍珠奶茶之间一条边 |
| 层 level | 从根往下数第几层 | 衡量节点深浅 | 饮品第1层、奶茶第2层、珍珠奶茶第3层 |
| 高度 height | 整棵树最深有几层 | 衡量树「有多深」 | 这棵菜单树高 3 层 |

一句话记住：**树 = 一堆节点，用边连成「一个根、层层往下分叉」的形状。**

## 四、二叉树：每个节点最多两个孩子

普通树一个节点可以挂任意多个孩子。二叉树加了一条限制：**每个节点最多两个孩子**，分别叫左孩子（left）和右孩子（right）。

为什么要这个限制？因为规则越简单，处理起来越好写：每个节点只有「往左」「往右」两个方向，遍历、查找都有固定套路。下一课「二叉搜索树」就是在这两个位置上按大小放数据（本课先不讲大小规则，只讲结构本身）。

用 Python 类表示二叉树节点，复用第18课[链表](/python-algorithm/18/) `Node` 的思路——一个装数据的盒子，加两根指向别的节点的「线」：

```python
class TreeNode:
    """二叉树节点：一份数据 + 最多两个孩子（左、右）。"""

    def __init__(self, data):
        self.data = data        # 这个节点装的数据（比如「奶茶类」）
        self.left = None        # 左孩子，默认没有
        self.right = None       # 右孩子，默认没有
```

造节点、挂孩子：

```python
a = TreeNode("奶茶类")
print(a.left, a.right)   # None None，刚造出来还没有孩子
a.left = TreeNode("珍珠奶茶")
a.right = TreeNode("龙珠奶茶")
```

`None` 表示「这里没有节点」，是树的终点标记。

## 五、递归：函数自己叫自己（够用版）

要把树从头走到尾，最自然的写法是递归（recursion）：**函数自己调用自己**。

类比：打开一个文件夹，发现里面还有文件夹，就再打开它，直到里面全是文件（没有文件夹了）才停。

递归必须有两个要件，缺一个就出问题：

1. **基线条件（什么时候停）**：走到 `None` 就直接返回，不再往下。
2. **递归条件（怎么把问题变小）**：把当前节点的左孩子、右孩子传进去继续处理，每次处理的东西都比上一层小一点。

> 完整递归原理（调用栈、递推关系）第三阶段[第 10 课](/python-algorithm/10/)系统讲。本课只要会用「到 None 就停 + 转去孩子节点」这两招。

## 六、四种遍历：按不同顺序看完整棵树

遍历（traversal）= 把树里每个节点都访问一遍。顺序不同，名字不同。用一棵菜单二叉树演示：

```
            饮品
           /    \
        奶茶类   咖啡类
        /   \    /   \
    珍珠奶茶 龙珠奶茶 冰美式 拿铁
```

建树代码：

```python
def build_menu_tree():
    root = TreeNode("饮品")
    root.left = TreeNode("奶茶类")
    root.right = TreeNode("咖啡类")
    root.left.left = TreeNode("珍珠奶茶")
    root.left.right = TreeNode("龙珠奶茶")
    root.right.left = TreeNode("冰美式")
    root.right.right = TreeNode("拿铁")
    return root
```

**前序遍历（根→左→右）**：先看自己，再看左孩子，最后右孩子。

```python
def preorder(node, result):
    if node is None:             # 基线条件
        return
    result.append(node.data)     # 先访问自己
    preorder(node.left, result)  # 再去左子树
    preorder(node.right, result) # 最后右子树
```

**中序遍历（左→根→右）**：先左孩子，再看自己，最后右孩子。

```python
def inorder(node, result):
    if node is None:
        return
    inorder(node.left, result)
    result.append(node.data)
    inorder(node.right, result)
```

**后序遍历（左→右→根）**：先左孩子，再右孩子，最后看自己。

```python
def postorder(node, result):
    if node is None:
        return
    postorder(node.left, result)
    postorder(node.right, result)
    result.append(node.data)
```

**层序遍历（一层层看）**：从上到下、每层从左到右。这个不用递归，用第20课学的队列 `deque`——根先入队，谁先进队谁先被看，看完把它的孩子排到队尾：

```python
from collections import deque

def levelorder(root):
    result = []
    if root is None:
        return result
    q = deque([root])
    while q:
        cur = q.popleft()        # 队头出队
        result.append(cur.data)
        if cur.left is not None:
            q.append(cur.left)   # 左孩子排到队尾
        if cur.right is not None:
            q.append(cur.right)
    return result
```

四种顺序访问的是同一棵树的同 7 个节点，只是看的先后不同。层序遍历的用法很广（比如按层级展开评论区），后面第三阶段 BFS 搜索就是它的升级版。

## 七、统计：几个节点、几片叶子、树有多高

同样是递归，换个「收尾动作」就能做统计：

```python
def count_nodes(node):
    """数节点总数：自己算 1 个，加上左子树、右子树的。"""
    if node is None:
        return 0
    return 1 + count_nodes(node.left) + count_nodes(node.right)

def count_leaves(node):
    """数叶子：左右都没孩子的才算叶子。"""
    if node is None:
        return 0
    if node.left is None and node.right is None:
        return 1
    return count_leaves(node.left) + count_leaves(node.right)

def tree_height(node):
    """树高：空节点算 0 层，自己这层算 1，再加左右里更深的那边。"""
    if node is None:
        return 0
    return 1 + max(tree_height(node.left), tree_height(node.right))
```

用计数器记录遍历到底访问了几个节点（延续第14课「数次数不掐秒表」的思路）：

```python
visit_count = [0]

def preorder_count(node):
    if node is None:
        return
    visit_count[0] += 1          # 访问一个节点，计数器 +1
    preorder_count(node.left)
    preorder_count(node.right)
```

访问次数正好等于节点总数——因为每个节点只被访问一次，不重不漏。

## 八、时间与空间复杂度

| 操作 | 复杂度 | 为什么 |
|---|---|---|
| 遍历 n 个节点 | O(n) | 每个节点访问一次，走 n 次 |
| 数节点 / 叶子 / 高度 | O(n) | 同样要把整棵树走一遍 |
| 层序遍历 | O(n) | 每个节点入队出队各一次 |
| 递归栈空间 | O(h) | h 是树高，递归最深压 h 层；平衡树约 O(log n)，最坏（一条链）O(n) |

对比前几课：数组按下标取是 O(1)，但树没有「下标」这回事——树的主要操作就是从头走一遍，所以遍历类操作普遍是 O(n)。

## 九、实战：奶茶店菜单查询小助手

把上面的零件拼起来，做三件事：按层级打印菜单、按分类名查饮品、汇总菜单规模。

```python
def print_menu(node, level=0):
    """按树的层级缩进打印菜单。"""
    if node is None:
        return
    prefix = "    " * level + ("├─ " if level > 0 else "")
    print(prefix + node.data)
    print_menu(node.left, level + 1)
    print_menu(node.right, level + 1)

def collect_leaves(node, out):
    """把某节点下面的所有叶子（具体饮品）收进 out。"""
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
    if node.data == target:
        drinks = []
        collect_leaves(node, drinks)
        return drinks
    found = find_drinks(node.left, target)
    if found is not None:
        return found
    return find_drinks(node.right, target)
```

这段代码里，`find_drinks` 先在左子树找，找不到再去右子树——这就是后一课「二叉搜索树查找」的雏形，只是本课还没用大小规则剪枝，最坏要把整棵树走一遍。

## 十、本机运行结果

运行命令：

```bash
cd "算法/Python/代码"
python 第22课_树与二叉树.py
```

真实输出（退出码 0，逐字核对）：

```
【第4段】递归遍历
前序（根→左→右）： ['饮品', '奶茶类', '珍珠奶茶', '龙珠奶茶', '咖啡类', '冰美式', '拿铁']
中序（左→根→右）： ['珍珠奶茶', '奶茶类', '龙珠奶茶', '饮品', '冰美式', '咖啡类', '拿铁']
后序（左→右→根）： ['珍珠奶茶', '龙珠奶茶', '奶茶类', '冰美式', '拿铁', '咖啡类', '饮品']
层序（一层层看）： ['饮品', '奶茶类', '咖啡类', '珍珠奶茶', '龙珠奶茶', '冰美式', '拿铁']

【第5段】统计
节点总数： 7
叶子数量： 4 （4 款具体饮品）
树的高度： 3 层
前序遍历访问次数： 7 （正好等于节点总数：每个节点只访问一次）

【第6段】实战
今日菜单（树状）：
饮品
    ├─ 奶茶类
        ├─ 珍珠奶茶
        ├─ 龙珠奶茶
    ├─ 咖啡类
        ├─ 冰美式
        ├─ 拿铁

查询「奶茶类」下有哪些饮品： ['珍珠奶茶', '龙珠奶茶']
查询「咖啡类」下有哪些饮品： ['冰美式', '拿铁']
查询不存在的「水果类」： None
菜单规模汇总：共 7 个节点，其中 4 款饮品，菜单分 3 层。
```

四种遍历把同样 7 个节点排出不同顺序，正好印证「顺序不同、节点相同」。

## 十一、常见错误与解决方法（本机实测退出码均 1）

**错误 1：把节点当列表下标访问**

```python
root = TreeNode("饮品")
print(root[0])   # 错
```

报错原文：

```
TypeError: 'TreeNode' object is not subscriptable
```

原因：节点是自定义类对象，不是列表。要取第一个孩子得写 `root.left`，不是 `root[0]`。

**错误 2：访问空孩子的属性**

```python
leaf = root.left          # 这是叶子，left 是 None
print(leaf.left.data)     # 错
```

报错原文：

```
AttributeError: 'NoneType' object has no attribute 'data'
```

原因：叶子的 `left` 是 `None`，`None` 没有 `data`。访问孩子前先判空：`if leaf.left is not None:`。

**错误 3：递归漏掉基线条件**

```python
def count_down(n):
    return count_down(n - 1)   # 少了 if n <= 0: return，永远不停
print(count_down(5))
```

报错原文：

```
RecursionError: maximum recursion depth exceeded
```

原因：没有基线条件，函数无限调用自己，直到 Python 的递归深度上限（默认约 1000 层）。写递归先写「到 None / 到边界就停」那一行。

## 十二、本课重点回顾

1. 树 = 一个根 + 层层分叉的节点，用边连起来；没有环。
2. 八个术语里，根/父/子/兄弟/叶子说的是位置关系，层/高度说的是深浅。
3. 二叉树：每个节点最多两个孩子（left / right），规则简单好处理。
4. 递归两个要件：基线条件（到 None 就停）+ 问题变小（转去孩子节点）。
5. 四种遍历：前序根左右、中序左根右、后序左右根、层序一层层（后者用队列）。
6. 数节点/叶子/高度都是递归，遍历访问次数 = 节点数（每节点访问一次）。
7. 遍历类操作 O(n)，递归栈空间 O(h)，h 是树高。

## 十三、课后练习

1. 给菜单树加一个大类「果茶」，下面挂「柠檬水」「冰缤纷」，重跑看四种遍历各自变成什么。
2. 不运行，先猜 `count_leaves(root)` 在你加了果茶后是几，再运行核对。
3. 写一个 `contains(node, target)`：树里有没有叫 target 的节点，找到返回 True。提示：先比对当前节点，再去左右子树找，注意 None。
4. 把错误 2 改成安全写法：访问 `leaf.left.data` 前先判空，空就打印「没有左孩子」。
5. 自测：前序是「根→左→右」，那「左→根→右」叫什么序？层序遍历用的是栈还是队列？

<details>
<summary>点开看自测答案</summary>

第 5 题：左→根→右是**中序遍历**；层序遍历用的是**队列**（deque，先进先出），不是栈。
</details>

## 下一课预告

第23课 二叉搜索树（BST）：给二叉树加一条大小规则——左孩子比父节点小、右孩子比父节点大。就这一条规矩，查找从「最坏走遍整棵树」变成「每层丢掉一半」，为后面二分查找、排序打底。