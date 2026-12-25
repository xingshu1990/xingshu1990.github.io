---
title: "第8课｜函数 `def`：把一套动作打包成一个'按钮"
url: "/py-tech-stack/08-def/"
slug: "08-def"
date: 2026-12-08T00:00:07+08:00
description: "上节课（第 7 课）我们用前 6 课的所有零件，拼出了第一个实战项目——命令行通讯录。 但那个程序有个问题：它已经开始'烂'了。这节课就是来治这个病的。 --- 开场：你上周写的代码，已经开始烂了 回忆一下第 7 课的通…"
categories:
  - Python技术栈
tags:
  - 函数
  - 打包
  - Python技术栈
lesson: 8
---

> 上节课（[第 7 课](/py-tech-stack/07/)）我们用前 6 课的所有零件，拼出了第一个实战项目——命令行[通讯录](/py-tech-stack/07/)。
> 但那个程序有个问题：**它已经开始"烂"了**。这节课就是来治这个病的。

---

## 开场：你上周写的代码，已经开始烂了

回忆一下第 7 课的通讯录，`main` 里面是这样的（简化版）：

```python
while True:
    # 打印菜单（10 行）
    print("=" * 34)
    print("      通讯录 v1.0")
    print("=" * 34)
    print("  1. 添加联系人")
    # ... 还有 6 行

    choice = input("请选择：").strip()

    if choice == "1":
        # 添加功能的 25 行
        name = input("姓名：")
        # ...
    elif choice == "2":
        # 查看功能的 15 行
        # ...
```

**现在你发现菜单标题写错了**，想改成"我的通讯录"。你要改几个地方？

如果菜单只写了一次，改 1 处。但真实情况是：每个功能执行完，你都想再显示一次菜单，所以很多人的代码里菜单打印了 3 遍、5 遍。**改 1 个地方变成改 5 个地方，漏一个就出错。**

这还只是菜单。更麻烦的是：添加功能里要"检查名字有没有重复"，删除功能里也要"检查这个名字存不存在"，修改电话里还要"找到这个人"。这三段代码长得几乎一样，你复制粘贴了三遍。

复制粘贴有三个罪：

1. **改一处要改三处**，漏了就是 bug
2. **代码越写越长**，200 行、500 行，翻起来找不着北
3. **看不见主流程**，别人（包括三个月后的你）打开文件，第一眼完全不知道这程序在干嘛

[函数](/py-tech-stack/40-http-api/)就是来治这个的。

---

## 一、函数是什么：一个"按钮"，或者一张"菜谱"

想想你家里的洗衣机。

面板上有一个键叫「标准洗」。你按下去，洗衣机自己完成：进水 → 加洗涤剂 → 转 15 分钟 → 排水 → 脱水。**你不需要知道里面怎么转的，你只需要知道这个键叫什么、按下去会发生什么。**

这个「标准洗」键，就是<mark class="term-hl">函数</mark>。

- 你**第一次设置**这个程序 = **定义**函数
- 你以后每次**按这个键** = **调用**函数

再看一个更贴切的：**早餐店的套餐**。

你跟老板说"来一份 A 套餐"，老板就知道要做：煎蛋 + 豆浆 + 两个包子。你不用每次都把这三样念一遍。**"A 套餐"这三个字，打包了一整套动作。**

函数就是给一段代码起个名字，以后喊名字就行。

### 最小的函数，长这样

```python
def say_hello():
    print("  你好，欢迎光临！")
    print("  请问需要点什么？")
```

把它拆成四块看：

| 零件 | 写法 | 意思 |
|---|---|---|
| `def` | `def` | define 的缩写，"我要造一个新按钮" |
| 名字 | `say_hello` | 按钮上贴的标签，自己起，规矩和[变量](/py-tech-stack/01/)名一样（英文、下划线、不能数字开头） |
| 括号 | `()` | 投币口。现在先空着，第二节讲怎么往里放东西 |
| 冒号 + 缩进 | `:` 换行 4 空格 | 冒号说"下面是我的身体"，缩进圈出"哪些行归我管" |

### 最重要的一件事：`def` 写完，什么都不会发生

这是 90% 的初学者第一个卡点。请把这句话读三遍：

> **`def` 只是把菜谱写进本子里，还没人照着做。**

```python
def say_hello():
    print("你好")

print("我在这")     # 屏幕上只出现"我在这"，"你好"根本没打印
```

为什么？因为 Python 从上往下读，读到 `def say_hello():` 时，它做的事是：**"哦，记下来了，有个叫 say_hello 的按钮，按下去要做这些事。"** 记完就继续往下走了，它不会当场做。

要让它做，你得**按下去**：

```python
say_hello()      # 函数名 + 一对括号 = 按下按钮
```

就这一行，屏幕才出现"你好"。

### 定义一次，用无数次

```python
say_hello()
say_hello()
say_hello()
```

按三次，它就干三遍。这就是函数最值钱的地方：**写一次，用无数次；改一次，全都不一样。**

以后你想把"你好"改成"您好"，只改 `def` 里面那一行，三个地方全变了。这就是治"改一处要改三处"的药。

---

## 二、参数：给按钮装一个投币口

上面的 `say_hello()` 每次都喊同一句话，太死板。我们想让它能喊不同人的名字。

这就需要"投币口"——**参数**。

```python
def greet(name):
    print("  你好，" + name + "！")

greet("张伟")     # 屏幕：你好，张伟！
greet("李娜")     # 屏幕：你好，李娜！
```

`def greet(name):` 里那个 `name`，是个**占位符**。它的意思是："我这里待会儿会有人递一个东西进来，我先管它叫 name。"

调用时括号里放的 `"张伟"`，是**真东西**。

这两个东西有两个名字，你要分清，因为报错信息里会用到：

| 名字 | 在哪 | 是什么 | 记忆法 |
|---|---|---|---|
| **形参**（parameter） | `def` 那一行的括号里 | 占位符，空壳子 | **形**式上的，还没真东西 |
| **实参**（argument） | 调用那一行的括号里 | 真东西 | **实**打实的 |

### 多个参数：按顺序对号入座

```python
def make_receipt(item, price, count):
    total = price * count
    print("  " + item + " × " + str(count) + " 件，共 " + str(total) + " 元")

make_receipt("矿泉水", 2.5, 4)
```

递进去三个东西，按**位置**一一对应：

```
make_receipt("矿泉水", 2.5, 4)
              ↓        ↓    ↓
def make_receipt(item, price, count)
```

第一个给 `item`，第二个给 `price`，第三个给 `count`。这叫**位置参数**——靠站的位置认人。

那顺序错了会怎样？

```python
make_receipt(3, "面包", 2)     # 数字递给了 item，会报 TypeError
```

`item` 接到的是数字 `3`，然后代码里要 `"  " + item`，文字加数字 → `TypeError`。所以顺序必须对。

### 默认参数：不递就用我提前写好的

有时候某个参数大部分情况都一样，只有少数情况不同。比如打招呼，默认都是"你好"。

```python
def greet2(name, greeting="你好"):
    print("  " + greeting + "，" + name + "！")

greet2("张伟")                    # 没递第二个 → 用默认的"你好" → 你好，张伟！
greet2("张伟", "早上好")          # 递了 → 用"早上好" → 早上好，张伟！
```

`greeting="你好"` 这种写法叫**默认参数**：递了就用你递的，没递就用我提前写好的。

**一条铁规矩**：带默认值的参数，必须排在没默认值的参数**后面**。

```python
def f(a, b=1, c):     # ❌ 报错 SyntaxError
def f(a, c, b=1):     # ✅ 正确
```

为什么？因为位置参数是靠位置认人的。如果 `b` 有默认值可以跳过，Python 就不知道你递的第二个东西到底是给 `b` 还是给 `c` 了。

### 关键字参数：点名递，不怕顺序错

```python
greet2("张伟", greeting="晚上好")
```

`greeting=` 这种写法叫**关键字参数**（keyword argument）：不用站位置，直接喊名字。

好处有两个：
1. **不怕顺序错**，你写 `greet2(greeting="晚上好", name="张伟")` 也对
2. **代码更好读**，一眼看出这个 `True` 是给谁的

第二种好处在参数多的时候特别明显：

```python
shipping_fee(5.0, True, True)                       # 这俩 True 分别是啥？
shipping_fee(5.0, is_remote=True, is_vip=True)      # 一眼就懂
```

第二种写法多打 20 个字符，但省下三个月后你自己挠头的 20 分钟。**值。**

---

## 三、`return`：函数把成果交回来

这是本节课**第一大坑**，也是最多人学函数学废的地方。请慢一点看。

### `print` 和 `return` 到底差在哪

用一个生活场景：

- **`print`** = 你让徒弟去算账，徒弟算完**大声喊出来**："一共 88 块！"——你听见了，但**手里什么都没有**。你要拿这 88 块去干别的事，做不到。
- **`return`** = 你让徒弟去算账，徒弟算完**把一张写着 88 的纸条递到你手上**——你能拿着这张纸条去付款、去记账、去继续算。

看代码：

```python
def add_print(a, b):
    print(a + b)          # 只是喊出来

def add_return(a, b):
    return a + b          # 把结果递回来
```

用起来差别巨大：

```python
add_print(3, 5)              # 屏幕出现 8，但 8 这个数字没到你手上

result = add_return(3, 5)    # return 交回来的东西，被 result 接住了
print(result * 10)           # 80 —— 因为 result 真的是数字 8，能继续算
```

那如果我用 `print` 那个版本去接呢？

```python
x = add_print(3, 5)
print(x)         # 屏幕出现 None
```

为什么是 `None`？

**因为 `add_print` 里面根本没有 `return`。一个函数如果没写 `return`，Python 就默认让它交回 `None`。**

`None` 是 Python 里的一个特殊值，中文意思是"什么都没有"。它**不是 0**，**不是空字符串**，**不是 False**，就是"空"。

一句话记住：

> **`print` 是给人看的，`return` 是给程序用的。**

### 什么时候用哪个

| 你想要的效果 | 用哪个 |
|---|---|
| 只是想让屏幕上出现一行字（提示、菜单、分隔线） | `print` |
| 算出一个结果，后面还要拿它继续算 | `return` |
| 算出一个结果，既要显示又要继续用 | 先 `return`，在外面 `print` |

看最后一条的正确写法：

```python
def shipping_fee(weight):
    # ... 算 fee ...
    return fee            # 函数只管交回结果，不管显示

fee = shipping_fee(2.0)   # 接住
print("运费：", fee)       # 在外面决定怎么显示
```

这样写的好处：`shipping_fee` 变成了一个纯粹的"计算器"，以后你要把运费写进文件、写进邮件、参与求和，都能直接用。如果它在里面就 `print` 掉了，你就只能干看着。

### `return` 一执行，函数立刻结束

```python
def check_score(score):
    if score >= 60:
        return "及格"
        print("这句话永远不会被打印")     # 死代码
    return "不及格"
```

执行到 `return "及格"` 的那一瞬间，函数**当场下班**，后面所有行全部跳过。所以那行 `print` 永远不会执行，这叫**死代码**。

这个特性很有用，可以当"提前撤退"用。看通讯录的 `add_contact`：

```python
def add_contact():
    name = input("  姓名：").strip()
    if name == "":
        print("  姓名不能为空，已取消。")
        return                    # ← 名字空着？直接撤退，不往下走了
    if find_person(name) is not None:
        print("  已经有这个人了。")
        return                    # ← 重名？也撤退
    # 只有前面两道关都过了，才走到这里
    contacts.append(...)
```

一个函数里可以写很多个 `return`，但**每次运行只会走其中一条**。

### 顺便说：一个函数能交回多件东西

```python
def split_bill(total, people):
    each = round(total / people, 2)
    return each, total        # 用逗号隔开，交回两样

per, tot = split_bill(200, 3)    # 左边也用逗号接，一一对应
print(per, tot)                  # 66.67 200
```

`return each, total` 交回来的其实是一个"元组"（tuple，就是"一小串东西"），你现在不用深究，知道**用逗号能一次交回多个、用逗号能一次接住多个**就够了。

---

## 四、局部变量：函数是一间关着门的房间

这条规则很短，但很重要。

**函数里面创建的变量，出了函数就没了。**

```python
def calc():
    secret = 100
    print("房间里面能看到 secret =", secret)   # ✅ 能

calc()
print(secret)      # ❌ NameError: name 'secret' is not defined
```

想象函数是一间**关着门的房间**：

- 你在房间里放了个箱子叫 `secret`，房间里的人都能拿到
- 但门一关，外面的人根本不知道房间里有个箱子

这叫**局部变量**（local variable）——"只在局部有效"。

反过来是通的：**函数能看见外面的变量**。

```python
price_outside = 12.0

def show_price():
    print("函数里能看见外面的 =", price_outside)   # ✅ 能读到

show_price()
```

但**只能看，改不动**。你在函数里写 `price_outside = 99`，Python 会在房间里**新建**一个同名的箱子，外面那个一点没变。这个坑很深，你现在只要记住一句话：

> **函数要用外面的数据，就通过参数递进去；算完的结果，通过 `return` 递出来。别指望在函数里偷偷改外面的东西。**

这个规矩听起来麻烦，其实是保护你：函数变成了一个"黑盒子"，进去什么、出来什么，一目了然，不会在你不知道的地方把别处的数据搞乱。

---

## 五、实战 A：快递费计算器

先看一个短小但完整的例子，把参数 + `return` + `if` 全用上。

### 业务规则（就是一张价目表）

| 重量 | 基础运费 |
|---|---|
| 1 公斤以内（含） | 8 元（首重） |
| 1~3 公斤 | 8 元 + 超出部分每公斤 3 元 |
| 3 公斤以上 | 8 元 + 2×3 元 + 再超出部分每公斤 2 元 |

另外：偏远地区加 5 元；会员打八折。

### 完整代码

```python
def shipping_fee(weight, is_remote=False, is_vip=False):
    """
    计算一笔快递费，把结果交回来（return）。

    weight     重量，单位：公斤
    is_remote  是否偏远地区，默认 False（不偏远）
    is_vip     是否会员，默认 False（不是会员）
    """
    # 第一步：按重量算基础运费
    if weight <= 1:
        fee = 8.0                       # 1 公斤以内，首重 8 元
    elif weight <= 3:
        fee = 8.0 + (weight - 1) * 3.0  # 1~3 公斤，超出部分每公斤 3 元
    else:
        fee = 8.0 + 2 * 3.0 + (weight - 3) * 2.0   # 3 公斤以上，再超出每公斤 2 元

    # 第二步：偏远地区加价
    if is_remote:
        fee = fee + 5.0

    # 第三步：会员打八折
    if is_vip:
        fee = fee * 0.8

    # 第四步：把算好的数字交回去（注意是 return，不是 print）
    return round(fee, 2)


# 一张价目对照表，把各种情况一次性打出来
print("  重量   偏远   会员   运费")
print("  " + "-" * 30)
print("  0.5kg   否     否   ", shipping_fee(0.5), "元")
print("  2.0kg   否     否   ", shipping_fee(2.0), "元")
print("  5.0kg   否     否   ", shipping_fee(5.0), "元")
print("  5.0kg   是     否   ", shipping_fee(5.0, True), "元")
print("  5.0kg   是     是   ", shipping_fee(5.0, True, True), "元")

# 因为 shipping_fee 是"交回来"的，所以可以拿来做统计
total = 0
for w in [0.5, 2.0, 5.0]:
    total = total + shipping_fee(w)
print("\n  三单合计：", round(total, 2), "元")
```

### 真实运行结果（我在本机跑过，一字不差）

```
  重量   偏远   会员   运费
  ------------------------------
  0.5kg   否     否    8.0 元
  2.0kg   否     否    11.0 元
  5.0kg   否     否    18.0 元
  5.0kg   是     否    23.0 元
  5.0kg   是     是    18.4 元

  三单合计： 37.0 元
```

### 代码拆解：一行一行看它怎么跑的

**① `def shipping_fee(weight, is_remote=False, is_vip=False):`**

造一个按钮叫 `shipping_fee`（运费）。投币口三个：
- `weight` 必填，没默认值
- `is_remote` 可跳过，默认 `False`
- `is_vip` 可跳过，默认 `False`

**② 为什么 `shipping_fee(5.0)` 能跑？**

因为后面两个都有默认值。你只递了 `weight=5.0`，Python 自动补上 `is_remote=False, is_vip=False`。所以 `5.0kg 否 否 → 18.0`。

**③ `shipping_fee(5.0, True)` 为什么是 23 元？**

- 先算基础：`weight=5.0`，5 > 3，走 `else` 分支
  - `8.0 + 2*3.0 + (5.0-3)*2.0`
  - `= 8.0 + 6.0 + 2*2.0`
  - `= 8.0 + 6.0 + 4.0`
  - `= 18.0`
- 再判断偏远：`is_remote=True` 成立 → `18.0 + 5.0 = 23.0`
- 再判断会员：`is_vip=False` 不成立 → 跳过
- `return round(23.0, 2)` → `23.0`

**④ `shipping_fee(5.0, True, True)` 为什么是 18.4 而不是 18？**

- 基础 18.0
- 偏远 +5 → 23.0
- 会员 × 0.8 → `23.0 × 0.8 = 18.4`
- 注意：**折扣是在加完偏远费之后才打的**。如果先打折再加偏远，就是 `18.0×0.8+5 = 19.4`。**业务顺序决定代码顺序**，这是第 3 课讲过的道理，在这里又出现了一次。

**⑤ `round(fee, 2)` 为什么要包一层？**

因为 `× 0.8` 会产生浮点数误差（第 2 课讲过 `168.90000000000003` 那种）。算钱必须 `round` 到 2 位，否则界面上会出现 `18.400000000000002`。

**⑥ `total = total + shipping_fee(w)` 这行为什么能成立？**

因为 `shipping_fee` 是 `return` 出来的**数字**。数字才能参与加法。如果它里面写的是 `print(fee)`，那 `shipping_fee(w)` 的值就是 `None`，`total + None` 会直接报 `TypeError`。

**这就是 `return` 和 `print` 的分水岭：`return` 的东西能继续用，`print` 的东西不能。**

---

## 六、实战 B：把第 7 课的通讯录改造成函数版

现在做真正有价值的事：**用函数重构你自己的代码**。

### 改造前后的对比

| | 第 7 课 v1.0 | 第 8 课 v2.0 |
|---|---|---|
| `main` 有多少行 | 200+ 行，全堆在一起 | **10 行**，只剩"按几做几" |
| 菜单改一次要改几处 | 多处 | **1 处**（`show_menu`） |
| "找人"的逻辑写了几遍 | 3 遍（查重/删除/修改各一遍） | **1 遍**（`find_person`） |
| 想知道程序在干嘛 | 从头读到尾 | **看 `main` 那 10 行就够了** |

### 核心思路：先抽"公共动作"，再拆"独立功能"

改造分三步走，这三步是可以套用到任何代码上的通用方法：

**第一步：找出重复出现的段落** → 菜单打印 → 抽成 `show_menu()`

**第二步：找出被多处调用的逻辑** → "按名字找到那个人" → 抽成 `find_person(name)`，用 `return` 交回结果

**第三步：把每个菜单项对应的功能各切一块** → `add_contact()` / `list_contacts()` / `search_contacts()` / `delete_contact()` / `edit_phone()`

最后 `main()` 只剩下分派。

### 完整代码（`day08_contacts.py`）

```python
# -*- coding: utf-8 -*-
"""第 8 课 实战案例 B：通讯录 v2.0（函数版）"""

# 全局数据：整个程序共用的一本通讯录
# 它写在所有函数外面（顶格），所以每个函数都能看见它
contacts = []


# 函数 1：打印菜单
# 好处：以后想改菜单的样子，只改这一个地方
def show_menu():
    print()
    print("=" * 34)
    print("        通讯录 v2.0")
    print("=" * 34)
    print("  1. 添加联系人")
    print("  2. 查看全部")
    print("  3. 查找（支持只输一个字）")
    print("  4. 删除联系人")
    print("  5. 修改电话")
    print("  0. 退出")
    print("=" * 34)


# 函数 2：按名字精确查找
# 找到 → 交回那个字典；找不到 → 交回 None
# 有了它，下面 4 个功能都不用自己写循环了
def find_person(name):
    for person in contacts:            # 挨个看
        if person["姓名"] == name:     # 名字对上了
            return person              # 立刻交回这个人，函数当场结束
    return None                        # 一圈看完全没找到，交回 None


# 函数 3：添加联系人
# 注意里面用了 3 次 return —— 但每次运行只会走其中一条
def add_contact():
    name = input("  姓名：").strip()

    # 护栏 1：姓名不能为空
    if name == "":
        print("  姓名不能为空，已取消。")
        return                         # 直接结束 add_contact，回到菜单

    # 护栏 2：不许重名（调用了上面的 find_person）
    if find_person(name) is not None:
        print("  通讯录里已经有「" + name + "」了，没有重复添加。")
        return

    phone = input("  电话：").strip()
    note = input("  备注（直接回车跳过）：").strip()

    # 把三个信息装进一个字典，再塞进列表
    contacts.append({"姓名": name, "电话": phone, "备注": note})
    print("  已添加：" + name + "，当前共 " + str(len(contacts)) + " 位联系人。")


# 函数 4：查看全部（只负责打印，所以没有 return）
def list_contacts():
    if len(contacts) == 0:
        print("  通讯录是空的，先按 1 添加一位吧。")
        return                         # 空的时候直接结束，不用往下走

    print("  共 " + str(len(contacts)) + " 位联系人：")
    for i, person in enumerate(contacts, start=1):
        if person["备注"] == "":
            note_text = "（无备注）"
        else:
            note_text = person["备注"]
        print("  " + str(i) + ". " + person["姓名"]
              + " | " + person["电话"] + " | " + note_text)


# 函数 5：模糊查找（输入一个字就能搜到）
def search_contacts():
    keyword = input("  输入要查找的名字（可只输一个字）：").strip()
    hits = 0                           # 计数器：找到了几个
    for person in contacts:
        if keyword in person["姓名"]:   # in 用于文字 = 包含就算命中
            hits = hits + 1
            print("  找到：" + person["姓名"] + " | " + person["电话"])
    if hits == 0:
        print("  没有找到包含「" + keyword + "」的联系人。")


# 函数 6：删除（带二次确认）
def delete_contact():
    name = input("  要删除谁？").strip()
    target = find_person(name)         # 先找，找不到就不用往下走
    if target is None:
        print("  通讯录里没有「" + name + "」。")
        return

    confirm = input("  确认删除 " + name + " 吗？(y/n)：").strip()
    if confirm != "y":
        print("  已取消，没有删除。")
        return

    contacts.remove(target)            # remove 要的是"那个字典本身"
    print("  已删除：" + name + "，还剩 " + str(len(contacts)) + " 位联系人。")


# 函数 7：修改电话
# 字典是"可就地修改"的，所以改 target 就等于改到了列表里的真数据
def edit_phone():
    name = input("  要改谁的电话？").strip()
    target = find_person(name)
    if target is None:
        print("  通讯录里没有「" + name + "」。")
        return

    new_phone = input("  新电话：").strip()
    if new_phone == "":
        print("  电话不能为空，已取消。")
        return

    old_phone = target["电话"]
    target["电话"] = new_phone
    print("  已更新：" + name + "：" + old_phone + " → " + new_phone)


# 函数 8：总调度
# 现在 main 里面只剩"按几做几"，一个功能一行，一眼就能看懂
def main():
    print("通讯录 v2.0 已启动")
    while True:
        show_menu()
        choice = input("请选择（0-5）：").strip()

        if choice == "1":
            add_contact()
        elif choice == "2":
            list_contacts()
        elif choice == "3":
            search_contacts()
        elif choice == "4":
            delete_contact()
        elif choice == "5":
            edit_phone()
        elif choice == "0":
            print("再见！")
            break
        else:
            print("没有「" + choice + "」这个选项，请重新输入。")


# 下面这两行是 Python 的固定写法，照抄就行
if __name__ == "__main__":
    main()
```

### 真实运行结果（我用脚本模拟输入跑过全流程）

```
请选择（0-5）：  姓名：  电话：  备注（直接回车跳过）：  已添加：张伟，当前共 1 位联系人。
请选择（0-5）：  姓名：  电话：  备注（直接回车跳过）：  已添加：李娜，当前共 2 位联系人。
请选择（0-5）：  姓名：  通讯录里已经有「张伟」了，没有重复添加。
请选择（0-5）：  共 2 位联系人：
  1. 张伟 | 13800000001 | 同事
  2. 李娜 | 13800000002 | （无备注）
请选择（0-5）：  输入要查找的名字（可只输一个字）：  找到：张伟 | 13800000001
请选择（0-5）：  要删除谁？  确认删除 李娜 吗？(y/n)：  已取消，没有删除。
请选择（0-5）：  要删除谁？  确认删除 李娜 吗？(y/n)：  已删除：李娜，还剩 1 位联系人。
请选择（0-5）：  要改谁的电话？  新电话：  已更新：张伟：13800000001 → 13900000009
请选择（0-5）：  共 1 位联系人：
  1. 张伟 | 13900000009 | 同事
请选择（0-5）：没有「9」这个选项，请重新输入。
请选择（0-5）：再见！
```

### 代码拆解：为什么这么写

**① `contacts = []` 为什么写在最上面、顶格？**

因为它是"全局数据"——整个程序共用的一本通讯录。写在所有函数外面（顶格），每个函数都能看见它、都能往里加人。如果写进某个函数里面，就只有那个函数能用，别的函数看不见（局部变量规则）。

**② `find_person` 为什么这么值钱？**

看它的结构：

```python
def find_person(name):
    for person in contacts:
        if person["姓名"] == name:
            return person        # 找到就交回，循环自然结束
    return None                  # 循环跑完还没交回，说明没找到
```

注意最后那个 `return None` 是**顶格**的（在 `for` 外面），所以只有"一圈全看完还没 return"才会执行到它。这个位置一旦写错缩进到 `for` 里面，就变成"看第一个人，不是他就返回 None"，永远找不到第二个人。

这是第 7 课"状态开关"那个坑的函数版。**用 `return` 写，比用 `exists = False` 开关写更短、更不容易错。**

**③ 一个 `find_person` 服务了 4 个功能**

`add_contact` 用它查重、`delete_contact` 用它定位、`edit_phone` 用它定位、以后想加"查看某人详情"也用它。

**写一遍，用四处。** 这就是函数省下来的东西。而且以后逻辑要变（比如改成按电话查找），只改这一个函数，四个功能同时生效。

**④ `if name == "": return` 这种写法叫"守卫"**

先检查最坏的情况，不合格就立刻撤退，让主逻辑保持在最外层、不缩进。这叫**提前返回**（early return），是写函数最常用的手法。

对比一下不用守卫的写法：

```python
if name != "":          # 名字不空
    if find_person(name) is None:    # 而且不重名
        contacts.append(...)          # 才添加
        # 后面所有逻辑都要再缩进一层
```

嵌套一层层加深，三层以上就看不清了。**能提前撤退就别往深里缩。**

**⑤ `main()` 里的 6 个 `elif`，每一行都是一个按钮**

```python
if choice == "1":
    add_contact()
```

**整个功能被压缩成一行。** 你现在看 `main`，一眼就知道这个程序有 6 个功能。至于每个功能内部怎么实现的，需要的时候再翻到对应的函数去看。

这就是函数最大的价值：**把复杂藏进按钮里，让主流程变清爽。**

**⑥ `if __name__ == "__main__":` 是什么？**

先照抄，不用深究。它的意思大致是："如果这个文件是被你**直接运行**的，就执行 `main()`；如果它是被别的文件 `import` 进来的，就不要自动跑。"

为什么需要它？因为你写的函数，以后可能会被别的程序拿去用。那时候你只想要 `find_person` 这个功能，不想要它一被引用就弹出一堆菜单。加上这两行就安全了。

**记法：每个可运行的程序文件，末尾都写上这两行。**

---

## 七、写函数的 4 条土规矩

这四条不是语法，是经验。照着做，你的函数会好用很多。

**1. 一个函数只干一件事**

`add_contact` 只负责添加。它不负责打印菜单，也不负责退出程序。如果一个函数名字里出现了"并且"（比如 `add_and_show`），就该拆成两个。

**2. 名字用"动词"开头**

`show_menu`（显示菜单）、`find_person`（找人）、`add_contact`（添加）、`list_contacts`（列出）。看到名字就知道它干什么，不用点进去看。

**3. 要给别人用的结果，用 `return`；只是给人看的，用 `print`**

`shipping_fee` 算钱 → `return`。`show_menu` 显示菜单 → `print`。

**4. 参数别超过 4 个**

超过 4 个，调用时你自己都会搞混顺序。这时候应该把参数打包成一个[字典](/py-tech-stack/05-dict/)传进去。

---

## 八、报错急救表

| 报错 | 中文意思 | 你干了什么 | 怎么改 |
|---|---|---|---|
| `NameError: name 'say_hello' is not defined` | 找不到这个名字 | ① 函数名拼错了<br>② `def` 写在调用之后（Python 从上往下读，用之前必须先定义） | 检查拼写；把 `def` 挪到调用前面 |
| `TypeError: greet() missing 1 required positional argument: 'name'` | 少递了一个必填参数 | 调用时括号里空着 | `greet("张伟")`，把东西递进去 |
| `TypeError: greet() takes 1 positional argument but 2 were given` | 递多了 | 函数只要 1 个，你递了 2 个 | 数一数 `def` 括号里有几个 |
| `TypeError: can only concatenate str (not "int") to str` | 文字不能加数字 | `"共" + 3` | 用 `str(3)` 转成文字 |
| `IndentationError: expected an indented block` | 该缩进没缩进 | `def` 下面那行顶格了 | `def` 下面所有行缩进 4 空格 |
| `IndentationError: unindent does not match` | 缩进对不齐 | 有的 4 空格有的 2 空格 | 统一 4 个空格，别用 Tab |
| `SyntaxError: invalid syntax` | 语法错 | ① 中文括号 `（）`<br>② 中文冒号 `：`<br>③ 漏了 `def` 后面的冒号 | 全部换成英文半角 |
| `UnboundLocalError: local variable 'x' referenced before assignment` | 在函数里改了外面的变量 | 函数里写了 `x = ...` 又想用外面的 `x` | 用参数传进去，用 `return` 传出来 |
| 程序跑完什么都没输出 | 定义了但没调用 | 只写了 `def`，忘了按按钮 | 在下面加一行 `函数名()` |

---

## 九、英语小词表（本课 12 个）

| 单词 | 读音提示 | 意思 | 在代码里 |
|---|---|---|---|
| `def` | 黛夫 | define（定义）的缩写 | 造函数的开头 |
| `define` | 迪梵 | 定义 | `def` 的全称 |
| `function` | 芳克션 | 函数、功能 | 函数的英文名 |
| `parameter` | 泼拉米特 | 形参（占位符） | `def` 括号里的 |
| `argument` | 阿Q门特 | 实参（真东西） | 调用时括号里的 |
| `return` | 瑞特恩 | 返回、交回 | 把结果递出来 |
| `None` | 难 | 什么都没有 | 没写 return 时的默认返回值 |
| `call` | 扣 | 调用 | "调用函数" = call a function |
| `local` | 楼扣 | 局部的 | 局部变量 local variable |
| `global` | 格楼波 | 全局的 | 全局变量 global variable |
| `default` | 迪佛特 | 默认 | 默认参数 default parameter |
| `main` | 妹恩 | 主要的 | 主函数，程序的入口 |

---

## 十、五个高频坑对照表

| 坑 | 错误写法 | 正确写法 | 症状 |
|---|---|---|---|
| **定义完忘了调用** | 只有 `def`，没有 `函数名()` | 末尾加 `say_hello()` | 程序跑完一个字都不出，你以为电脑坏了 |
| **`print` 当 `return` 用** | `x = add_print(3,5)` 得到 `None` | 函数里写 `return a+b` | 后面一算就 `TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'` |
| **`return` 写在[循环](/py-tech-stack/02-for/)里位置错了** | `find_person` 的 `return None` 缩进到 `for` 里 | `return None` 顶格，在 `for` 外面 | 永远只检查第一个人，后面的全找不到 |
| **在函数里改全局变量** | 函数内 `count = count + 1` | 用 `return` 交回新值，外面接住 | `UnboundLocalError` |
| **中文标点** | `def greet（name）：` | `def greet(name):` | `SyntaxError: invalid character` |

---

## 十一、自测 5 题

**第 1 题**：下面这段代码，屏幕上会出现几行字？

```python
def hi():
    print("A")

print("B")
hi()
```

<details>
<summary>答案</summary>
出现 2 行：先 B，再 A。因为 Python 从上往下读，`def` 只是记账不执行，所以先执行 `print("B")`，再调用 `hi()` 打印 A。
</details>

**第 2 题**：`x` 的值是什么？

```python
def add(a, b):
    print(a + b)

x = add(2, 3)
```

<details>
<summary>答案</summary>
`x` 是 `None`。因为 `add` 里面只有 `print`，没有 `return`。屏幕会显示 5，但 5 没交到 `x` 手上。
</details>

**第 3 题**：这段代码哪里错了？

```python
def greet(greeting="你好", name):
    print(greeting, name)

greet("张伟")
```

<details>
<summary>答案</summary>
两处错。① 带默认值的参数 `greeting` 排在了没默认值的 `name` 前面，会报 `SyntaxError: non-default argument follows default argument`。正确顺序是 `def greet(name, greeting="你好")`。② 即使顺序对了，`greet("张伟")` 也会把 "张伟" 递给第一个参数，需要改成 `greet("张伟")` 配合新顺序才对。
</details>

**第 4 题**：这个函数能正确找到"李娜"吗？

```python
def find(name):
    for p in ["张伟", "李娜", "王强"]:
        if p == name:
            return p
        return None
```

<details>
<summary>答案</summary>
不能。`return None` 缩进到了 `for` 里面，所以第一圈 `p="张伟"` 不等于 "李娜"，就直接 `return None` 结束了。正确写法是把 `return None` 顶格，放在 `for` 外面（缩进 4 空格，和 `for` 对齐）。
</details>

**第 5 题**：`main()` 里那 6 个 `elif`，如果我把 `add_contact()` 写成 `add_contact`（去掉括号）会怎样？

<details>
<summary>答案</summary>
不会报错，但什么都不会发生。因为 `add_contact` 只是"这个按钮的名字"，不加括号就等于"我把按钮指给你看"，而不是"按下按钮"。这就是"忘了调用"这个坑的另一种形态，而且它不报错，最难查。
</details>

---

## 十二、今日作业

### 作业 1（必做，2 分钟）：改一个数字，看整张表怎么变

打开 `day08.py`，找到这一行（在 `shipping_fee` 里面）：

```python
        fee = 8.0                       # 1 公斤以内，首重 8 元
```

把 `8.0` 改成 `10.0`，**只改这一处**，然后重新运行。

**你要观察**：下面 5 行价目表的运费是不是**全部都变了**？三单合计变成多少？

> 预期：5 组变成 `10.0 / 13.0 / 20.0 / 25.0 / 20.0`，合计 `43.0 元`。
> **重点体会**：你只改了 1 个地方，5 个结果全跟着变。如果不用函数，你得改 5 遍，还得保证 5 遍都改对。

### 作业 2（必做，3 分钟）：改会员折扣

把这一行：

```python
    if is_vip:
        fee = fee * 0.8
```

改成 `fee = fee * 0.5`（五折）。

**你要观察**：哪几行的运费变了？哪几行**没变**？为什么？

> 预期：只有最后一行 `5.0kg 是 是` 从 `18.4` 变成 `11.5`，前四行完全不变。
> **重点体会**：因为只有最后一行的 `is_vip` 是 `True`。前四行 `is_vip` 是默认的 `False`，那段 `if` 根本没进去。

### 作业 3（挑战，5 分钟）：给函数加一个新参数

现在给 `shipping_fee` 加一个"节假日加价"：节假日每单加 3 元。

提示：照抄 `is_remote` 那三行的写法。

```python
def shipping_fee(weight, is_remote=False, is_vip=False, is_holiday=False):
    # ... 前面不变 ...

    # 在这里加一段：如果 is_holiday 就 fee = fee + 3.0
    # 注意顺序：加价要在打折之前，否则折扣打完再加，会员就吃亏了

    return round(fee, 2)
```

然后加一行测试：

```python
print("  5.0kg   否     是（节假日）", shipping_fee(5.0, is_holiday=True), "元")
```

> 预期：`16.8 元`（18.0 加 3 等于 21.0，会员八折 16.8）。
> 如果你把加价写在打折后面，会得到 `17.4`——这就是顺序错了。

### 作业 4（选做，10 分钟）：给通讯录加一个功能

在 `day08_contacts.py` 里加第 6 个功能：**统计**。

按 6 的时候，显示：总共几位联系人、有几位没写备注。

提示：
- 在 `show_menu` 里加一行 `print("  6. 统计")`
- 写一个新函数 `def show_stats():`，里面用 `len(contacts)` 拿总数
- 用 `for` 循环数一下 `person["备注"] == ""` 的有几个
- 在 `main` 里加 `elif choice == "6": show_stats()`

**做这一步的时候你会亲身体会到函数的好处**：你只需要在 3 个地方各加 1 行，不用动其他任何功能。

---

## 下节课预告

**第 9 课：[文件读写](/py-tech-stack/09/)。**

现在通讯录一关掉，数据全没了——每次重开都是空的。下节课我们让程序学会"存到硬盘上"，关掉再打开，人还在。

技术上是三行：`open()` / `write()` / `read()`。但坑很多：中文乱码、路径写错、忘了关文件、文件不存在。

---

> **本课小结（记住这 5 句就够）**
>
> 1. `def` 是记账，不是执行。定义完必须 `函数名()` 才算按下按钮。
> 2. 参数是投币口，形参是占位符，实参是真东西，靠位置对号入座。
> 3. `print` 是喊出来给人看，`return` 是递回来给程序用。要接着算的，必须 `return`。
> 4. 没写 `return` 的函数交回 `None`；`return` 一执行，函数当场下班。
> 5. 函数里的变量外面看不见；要用外面的数据，用参数递进去，用 `return` 递出来。