---
title: "Python 二叉搜索树 BST｜第23课"
url: "/python-algorithm/23/"
slug: "23"
date: 2026-12-17T00:00:03+08:00
description: "说清二叉搜索树（BST）是什么：二叉树 + 「左小右大」的规矩。"
categories:
  - Python算法
tags:
  - 二叉搜索树
  - Python算法
lesson: 23
seo:
  images:
    - "/images/lessons/python-algorithm/23-01.webp"
---

> 第二阶段 · 数据结构与算法基础
> 日期：2026-12-17 ｜ 上一课：[第22课](/python-algorithm/22/) [树与二叉树](/python-algorithm/22/) ｜ 下一课：[第24课](/python-algorithm/24/) [堆与优先队列](/python-algorithm/24/)
> 学员背景：零编程基础、数学与英语较弱，术语首次出现均配生活化解释。

## 本课学习目标

1. 说清<mark class="term-hl">二叉搜索树</mark>（BST）是什么：二叉树 + 「左小右大」的规矩。
2. 会手写插入 `insert`：按大小决定往左还是往右放。
3. 会手写查找 `search`：每层丢掉一半，并用计数器数比较次数。
4. 理解 BST 的招牌性质：中序遍历一定得到从小到大。
5. 说清复杂度：树均衡时查找 O(log n)，歪成一条链退化成 O(n)。
6. 完成实战：按价格秒查饮品 + 按价格区间筛选。

## 本课知识地图

![第23课 二叉搜索树（BST）（1/5）](/images/lessons/python-algorithm/23-01.webp)

| 说的什么 | 生活对照 | 程序里的名字 |
|---|---|---|
| 二叉树加一条大小规矩 | 排队按身高：矮的站左、高的站右 | 二叉搜索树 BST |
| 往树里放一个新数据 | 按大小找空位站进去 | 插入 insert |
| 按大小找数据 | 猜数字：大了往小半边猜 | 查找 search |
| 从左到右报价格 | 从小到大念一遍价目表 | 中序遍历 inorder |
| 树长得矮胖 vs 歪成一条 | 分岔多找得快 vs 排一队慢慢找 | O(log n) vs O(n) |

> 本课定位：[第22课](/python-algorithm/22/)学了二叉树（每个节点最多两个孩子，但没有大小规矩）。本课给它加一条「左小右大」的规矩，查找立刻变快。[递归](/python-algorithm/35/)继续只用到「自己调自己 + 到 None 就停」，完整递归原理第三阶段第 10 课再讲。

---

## 一、生活化引入：猜数字为什么那么快

![第23课 二叉搜索树（BST）（2/5）](/images/lessons/python-algorithm/23-02.webp)

心里想一个 1~16 的数字，让你猜。最笨的办法是从 1 开始一个一个猜，运气差要猜 16 次。聪明的办法是「先猜中间 8」：大了就知道在 9~16，小了就知道在 1~7——**一次就丢掉一半**。再在剩下的一半里猜中间，又丢掉一半。16 个数最多 4~5 次就能猜中。

第22课的菜单树只会「分叉」，节点里放什么随便，查找时只能从左到右一棵棵翻（上一课 `find_drinks` 就是先左子树、再右子树，最坏走遍整棵树）。如果给树加一条规矩——**左边都比自己小、右边都比自己大**——查找就能像猜数字一样每层丢掉一半。加了这条规矩的二叉树，就叫**二叉搜索树（BST，Binary Search Tree）**。

## 二、什么是二叉搜索树

二叉搜索树 = 二叉树 + 一条大小规矩。对每个节点：

1. **左子树**里所有数，都比这个节点**小**。
2. **右子树**里所有数，都比这个节点**大**。
3. 左右子树自己也得遵守这条规矩（递归定义）。

用奶茶店价目表当例子，把「价格」当用来比大小的**键（key）**、把「饮品名」当存着的**值（value）**（键值对的想法第07课字典里见过）。按这个顺序插入 6 杯饮品：

```python
menu = [(12, "珍珠奶茶"), (8, "柠檬水"), (16, "抹茶拿铁"),
        (10, "冰美式"), (14, "热可可"), (13, "龙珠奶茶")]
```

插完后树长这样（价格）：

```text
        12
       /  \
      8    16
       \   /
       10 14
          /
         13
```

核对规矩：根 12 的左边是 8、10（都比 12 小），右边是 16、14、13（都比 12 大）；节点 16 的左孩子 14 也比 16 小。层层都守规矩，这就是一棵合法 BST。

## 三、节点类 + 插入 insert

![第23课 二叉搜索树（BST）（3/5）](/images/lessons/python-algorithm/23-03.webp)

节点类复用第22课 `TreeNode` 的思路，只是把装的数据拆成「价格 + 饮品名」两份：

```python
class BSTNode:
    def __init__(self, price, drink):
        self.price = price      # 键：价格（数字，用来比大小）
        self.drink = drink      # 值：饮品名
        self.left = None        # 左孩子：装比自己便宜的
        self.right = None       # 右孩子：装比自己贵的
```

插入 `insert` 的逻辑，就是「按大小找空位」：

1. 走到 `None`（空位）→ 在这儿造一个新节点，返回它。
2. 新价格比当前节点**小** → 递归去**左**子树插。
3. 新价格比当前节点**大** → 递归去**右**子树插。
4. 价格相同 → 覆盖饮品名（本课价格不重复）。

```python
def insert(node, price, drink):
    if node is None:                          # 空位，造新节点
        return BSTNode(price, drink)
    if price < node.price:                    # 便宜 → 去左边
        node.left = insert(node.left, price, drink)
    elif price > node.price:                  # 贵 → 去右边
        node.right = insert(node.right, price, drink)
    else:                                     # 同价 → 覆盖
        node.drink = drink
    return node                               # 把子树交回上层
```

注意 `node.left = insert(...)` 这一句：递归返回的新节点要**接回**父节点的左/右指针上，tree 才连得起来（第22课搭树时也是这么挂的）。

## 四、查找 search：每层丢一半

查找就是「拿着价格跟当前节点比，小了往左、大了往右，每层丢掉一半」：

```python
def search(node, price, counter=None):
    if node is None:
        return None                           # 走到空位，没找到
    if counter is not None:
        counter[0] += 1                       # 比一次记一次（延续第14课数次数）
    if price == node.price:
        return node.drink                     # 找到
    elif price < node.price:
        return search(node.left, price, counter)   # 只去左，右半边丢掉
    else:
        return search(node.right, price, counter)  # 只去右，左半边丢掉
```

计数器用 `[0]` 这样的列表装（延续第22课 `visit_count` 的做法）：递归里改列表里的数，比用普通[变量](/python-algorithm/03/)方便。

和顺序查找（第14课从头翻到尾）对比，真实运行结果：

| 查的价格 | BST 比较次数 | 顺序查找比较次数 |
|---|---|---|
| 13（龙珠奶茶） | 4 | 6 |
| 8（柠檬水） | 2 | 2 |
| 16（抹茶拿铁） | 2 | 3 |
| 99（不存在） | 2 | 6 |

看出门道：BST 一比就知道往哪边走，丢掉一半；顺序查找没头没脑从头翻到尾。找不存在的值时差距尤其明显。

## 五、招牌性质：中序遍历必然有序

第22课学过中序遍历（左 → 根 → 右）。对普通二叉树，中序结果没什么特别；但对 BST，中序遍历**一定得到从小到大的序列**——因为左子树都比根小、右子树都比根大，按「左、根、右」念出来正好排好序。

```python
def inorder(node, out):
    if node is None:
        return
    inorder(node.left, out)
    out.append((node.price, node.drink))
    inorder(node.right, out)
```

本机中序遍历结果：

```text
[(8, '柠檬水'), (10, '冰美式'), (12, '珍珠奶茶'),
 (13, '龙珠奶茶'), (14, '热可可'), (16, '抹茶拿铁')]
只看价格：[8, 10, 12, 13, 14, 16] —— 从小到大，True
```

这条性质还能反过来用：把一棵树中序遍历一遍，看结果是否有序，就能**验证它是不是合法 BST**。课程代码里的 `is_sorted(root)` 就是这么做的，本机返回 `True`。

> 顺带一提：想要一个有序列表，对 BST 做一次中序遍历就得到了。这也解释了为什么后面学排序时，树是一种自然的思路（[第24课](/python-algorithm/24/)之后会逐步接触）。本课不展开。

## 六、复杂度：均衡 O(log n)，退化 O(n)

![第23课 二叉搜索树（BST）（4/5）](/images/lessons/python-algorithm/23-04.webp)

查找最坏要比几次？答案就是**树的高度**（从第1层走到最深层）。

- 上面那棵价目表树高 **4 层**，所以查任何价格最多比 4 次。
- 但如果**按从小到大**的顺序插入 6 杯饮品，树会歪成一条向右的链（高 6 层），查找最多要比 6 次。

```python
chain = None
for price, drink in sorted(menu):     # 故意按升序插入
    chain = insert(chain, price, drink)
```

本机对比结果：

```text
升序插入后层序看价格（歪成一条链）：[8, 10, 12, 13, 14, 16]
矮胖树高 4 层；歪链高 6 层（都是 6 个数据）
查找最坏次数 = 树高：矮胖树最多 4 次 vs 歪链最多 6 次
具体查 16（恰好在浅层）：矮胖树比 2 次；歪链比 6 次
```

所以：

| 情况 | 查找[时间复杂度](/python-algorithm/15/) | 说明 |
|---|---|---|
| 树长得均衡 | O(log n) | 每层丢一半，层数是 log₂n 量级 |
| 歪成一条链 | O(n) | 退化成顺序查找，从第一个查到最后一个 |

[空间复杂度](/python-algorithm/42/)：每个节点存一份数据 + 两根线，装 n 个数就是 O(n)；查找过程只借几个临时变量，额外空间 O(1)。

**怎么让树自己保持均衡？** 这是更高级的「平衡二叉搜索树」（AVL 树、红黑树）要解决的问题，课程路线后面会提到，本课只需知道「歪了会变慢」这个结论。

> 提醒：[第15课](/python-algorithm/15/)讲过，O() 说的是**增长趋势**，不是本机秒表。这里用「数比较次数」而不是掐秒表，正是延续[第14课](/python-algorithm/14/)的思路——次数不受电脑快慢影响，能看清增长趋势。

## 七、实战：按价格查 + 区间筛选

生活场景：顾客报一个预算区间（比如 10~15 元），店员要快速列出这个价位的所有饮品。BST 借大小规矩可以**剪枝**——当前价格比下限还小，左子树（更小）不用去；比上限还大，右子树（更大）不用去。

```python
def price_range(node, low, high, out):
    if node is None:
        return
    if low < node.price:                       # 左边可能有命中，去左子树
        price_range(node.left, low, high, out)
    if low <= node.price <= high:              # 当前价在区间里，收下
        out.append((node.price, node.drink))
    if high > node.price:                      # 右边可能有命中，去右子树
        price_range(node.right, low, high, out)
```

运行结果：

```text
今日价目表（按价格从低到高）：
   8 元 —— 柠檬水
   10 元 —— 冰美式
   12 元 —— 珍珠奶茶
   13 元 —— 龙珠奶茶
   14 元 —— 热可可
   16 元 —— 抹茶拿铁
按价格查：12 元的是 珍珠奶茶；99 元的是 None（没有这价）
预算 10~15 元能买的：[(10, '冰美式'), (12, '珍珠奶茶'),
                    (13, '龙珠奶茶'), (14, '热可可')]（共 4 款）
```

注意 `out` 列表从函数外面传进来、在函数里往里加（第22课 `collect_leaves` 的用法）：多个递归分支共用同一个结果列表，比每次返回新列表更省事。

## 八、常见错误与解决方法

![第23课 二叉搜索树（BST）（5/5）](/images/lessons/python-algorithm/23-05.webp)

以下三个错误都在本机**实测触发**（退出码 1），报错原文逐字抄录：

**错误 1：把 BST 节点当列表/字典下标取**

```python
print(root[0])
```

```text
TypeError: 'N' object is not subscriptable
```

原因：节点是自定义对象，不是列表，不能用 `[0]` 取。要读数据得用属性：`root.price`、`root.drink`。

**错误 2：访问空孩子的属性（没判空）**

```python
print(root.right.v)   # root.right 是 None（没有右孩子）
```

```text
AttributeError: 'NoneType' object has no attribute 'v'
```

原因：`None` 没有任何属性。碰孩子节点前先判空：`if root.right is not None:`，这也是递归基线条件的意义。

**错误 3：往 BST 里插入混合类型（价格传文字）**

```python
insert(root, "abc", "坏价格")   # 价格本该是数字
```

```text
TypeError: '<' not supported between instances of 'str' and 'int'
```

原因：`"abc" < 12` 时 Python 不知道文字和数字怎么比大小，直接报错。BST 的键必须能互相比较——本课价格统一用数字，不要混入文字。

## 九、本课重点回顾

1. BST = 二叉树 + 「左小右大」规矩：左子树都比自己小、右子树都比自己大。
2. 插入 `insert`：按大小往左/往右，走到空位造新节点，返回后要接回父节点指针。
3. 查找 `search`：每层丢一半，找不到返回 `None`；计数器放循环/递归外统计次数。
4. 中序遍历 BST 必然有序——这是招牌性质，还能反过来验证树是否合法。
5. 复杂度：均衡 O(log n)、歪成链 O(n)；查找最坏次数 = 树高。
6. 键要能比大小（统一用数字），碰孩子前先判空，节点别当下标。

## 十、课后练习

1. 在课程代码第2段的 `menu` 里，把插入顺序改成从小到大，重跑第2段，看层序价格是不是变成一条链，再跑第5段确认查找次数变化。
2. 不运行代码，先自己画出插入 `[(20,"A"),(10,"B"),(30,"C"),(15,"D")]` 后的树，再写中序遍历，核对是不是 `[10,15,20,30]`。
3. 写一个函数 `count_nodes(node)` 数 BST 有多少个节点（用第22课的方法：自己算 1 + 左子树 + 右子树），对本课 `root` 验证结果应为 6。
4. 把错误 2 改成判空的安全写法：查一个不存在的价格时，先判断 `node is None` 再读属性，确认不再报 `AttributeError`。
5. 挑战：给 `price_range` 加一个参数，只返回最便宜的那一款，思考在 BST 里「找最小」应该往哪边一路走下去（提示：一直往左）。

<details>
<summary>点击看自测参考答案</summary>

1. 升序插入会歪成一条向右的链，层序价格 `[8,10,12,13,14,16]`，查找最坏次数从 4 变 6。
2. 树：根 20，左 10（右 15），右 30；中序 `[10,15,20,30]`，有序。
3. `count_nodes(None)=0`，否则 `1+count_nodes(left)+count_nodes(right)`；本课树返回 6。
4. 查找函数里 `if node is None: return None` 已拦住空节点，不要在外部直接 `root.right.v`；要先判空。
5. BST 里最小值在**最左边**：从根一路 `while node.left: node = node.left`，走到头就是最小。最大值则一路往右。

</details>

## 十一、下一课预告

第24课 **堆与优先队列**：树还能当「优先队列」用——堆是一棵特殊的完全二叉树，父节点总比孩子小（或大），能快速拿到「最急的那一个」。奶茶店「最快出餐订单」就是它的生活例子。我们会用列表来存堆，看到「父子下标怎么算出来」的巧妙。