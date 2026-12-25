---
title: "第12课｜模块与 import：把别人的工具箱借过来用"
url: "/py-tech-stack/12-import/"
slug: "12-import"
date: 2026-12-08T00:00:11+08:00
description: "本课定位：这是 Python 基础的最后一课。学完这一课，语法部分全部通关，下一课正式进入 Python 实战——第一个项目就是本课后半段已经带你跑通的「批量重命名文件」。 上一课回顾：第 11 课我们学会了洗文本（st…"
categories:
  - Python技术栈
tags:
  - import
  - 模块
  - Python技术栈
lesson: 12
---

> **本课定位**：这是 **Python 基础的最后一课**。学完这一课，语法部分全部通关，下一课正式进入 **Python 实战**——第一个项目就是本课后半段已经带你跑通的「[批量重命名](/py-tech-stack/13/)文件」。
>
> **上一课回顾**：[第 11 课](/py-tech-stack/11/)我们学会了洗文本（`strip` / `replace` / `split` / `join`）。今天要解决一个更现实的问题：**代码越写越长，一个文件装不下了**。

---

## 一、生活化引入：你不可能自己造一把螺丝刀

假设你要装一个宜家的书架。

- **第一层做法**：自己炼铁、自己打一把螺丝刀。——这就是"所有功能都自己写"。
- **第二层做法**：去五金店买一套工具箱，里面有螺丝刀、锤子、卷尺。——这就是"用别人写好的<mark class="term-hl">模块</mark>"。

现实里没人会为了装书架去炼铁。写程序一模一样：

| 你要干的事 | 自己写要多久 | 用现成模块 |
|---|---|---|
| 算平方根 | 要懂牛顿迭代法，写 20 行 | `math.sqrt(16)` 一行 |
| 随机抽一个人 | 要懂随机数发生器原理 | `random.choice(名单)` 一行 |
| 把 500 个文件改名 | 要懂操作系统文件系统接口 | `os.rename(旧, 新)` 一行 |
| 把数据存成 [JSON](/py-tech-stack/10-json/) | 要懂字符串转义规则 | `json.dump(...)` 一行 |

**第 10 课你已经用过 `json` 了，第 9 课你已经用过 `open` 了——其实你早就在用"模块"，只是没人告诉你它叫什么。**

再换个比喻，这个更好记：

> **模块 = 一个 .py 文件 = 一个专用工具袋。**
> `import` = 把这个工具袋挂到自己腰上。
> 挂上之后，喊「工具袋名.工具名」就能拿出来用。

---

## 二、模块到底是什么？三句话讲完

1. **一个 `.py` 文件，就是一个模块。** 你自己写的 `day12_tools.py` 是模块，Python 自带的 `math.py` 也是模块，没有高低贵贱。
2. **`import` 是"把这个文件里的东西搬进来用"**，中文直译"导入"。读音：/ɪmˈpɔːt/，「因坡特」。
3. **模块分三类**，这是本课的地图：

| 类别 | 谁写的 | 举例 | 要不要额外安装 |
|---|---|---|---|
| 标准库 | Python 官方，装 Python 时自带 | `math` `random` `os` `time` `json` | **不用装，直接 import** |
| 第三方库 | 全世界程序员写的，传到网上 | `requests` `pandas` `openpyxl` | **要 `pip install`** |
| 自己写的 | 你自己 | `day12_tools` | 不用装，同文件夹就能 import |

**先把标准库吃透**——标准库有 200 多个模块，够你用很久，而且永远不会有"装不上"的问题。

---

## 三、import 的四种写法（本课第一考点）

同一个 `math` 模块，有四种搬法。四种都能用，但适用场景不同。

### 写法 1：`import 模块名` —— 整袋搬

```python
import math
print(math.sqrt(16))      # 必须写 math. 前缀
```

- **优点**：一眼看出这个[函数](/py-tech-stack/08-def/)是从哪来的，不会跟自己的[变量](/py-tech-stack/01/)撞名。
- **缺点**：每次都要打前缀，模块名长的时候手酸。
- **本课推荐**：**日常首选这种**。

### 写法 2：`from 模块名 import 工具名` —— 只掏一件出来

```python
from math import sqrt
print(sqrt(16))           # 不用前缀了
```

- **优点**：短。
- **缺点**：掏出来的东西多了，就看不出它原本属于谁；而且**容易跟自己的函数重名**（后定义的会把先导入的盖掉，而且不报错）。
- **适用**：只用一个模块里的一两件工具时。

### 写法 3：`import 模块名 as 外号` —— 起个短名

```python
import math as m
print(m.pow(2, 10))
```

- **优点**：既保留前缀（知道来源），又短。
- **行业惯例**：`import numpy as np`、`import pandas as pd`——这两个是数据行业的"通用外号"，你以后一定会见到。

### 写法 4：`from 模块名 import *` —— 全部倒出来（**不推荐**）

```python
from math import *        # 把 math 里所有东西全倒进当前文件
```

- **为什么不推荐**：你根本不知道倒进来了多少个名字、都叫什么。万一跟你自己的变量重名，**不报错、直接覆盖**，排查起来能查一晚上。
- **规矩**：**自己写代码永远不用 `import *`**。看到别人这么写，心里要有数。

### 四种写法对比表

| 写法 | 调用方式 | 推荐度 | 什么时候用 |
|---|---|---|---|
| `import math` | `math.sqrt(16)` | ★★★★★ | 默认就用这个 |
| `from math import sqrt` | `sqrt(16)` | ★★★☆☆ | 只用一两件工具 |
| `import math as m` | `m.sqrt(16)` | ★★★★☆ | 模块名太长 |
| `from math import *` | `sqrt(16)` | ☆☆☆☆☆ | 别用 |

---

## 四、标准库四件宝

### 4.1 `math`：数学工具箱（顺便补数学）

这是本课唯一需要动脑算的地方，我们把每个概念摊开讲。

#### （1）平方根 `math.sqrt`

**平方根是什么？** 就是回答一个问题：**"哪个数自己乘自己，等于我给你的这个数？"**

- `sqrt(16)` = 4，因为 **4 × 4 = 16**
- `sqrt(25)` = 5，因为 **5 × 5 = 25**
- `sqrt(81)` = 9，因为 **9 × 9 = 81**

那 `sqrt(2)` 呢？1×1=1（小了），2×2=4（大了），所以答案在 1 和 2 之间。这个数是 **1.4142135623730951……**，小数点后无限位、永不[循环](/py-tech-stack/02-for/)，写不完。电脑只能给你前 16 位左右。

> **平方根在生活里干什么？** 算正方形面积的反向：一块正方形地 100 平方米，边长就是 `sqrt(100)` = 10 米。照片裁成正方形、装修铺砖、算对角线长度，都用它。

`sqrt` 读作 square root（平方根），`sqrt` 是 **sq**uare **r**oo**t** 的缩写。

#### （2）圆周率 `math.pi`

**π 是什么？** 任何一个圆，**周长 ÷ 直径** 都等于同一个数：**3.141592653589793……**

拿个杯子量一下就懂：
- 杯口直径 8 厘米
- 拿绳子绕杯口一圈，量出来约 25.13 厘米
- 25.13 ÷ 8 ≈ 3.14 ✓

不管圆大圆小，这个比值永远一样——所以它是个常数，Python 直接给你存好了：`math.pi`。注意**没有括号**，它是"值"不是"函数"（跟 `math.sqrt()` 的区别）。

#### （3）向上取整 / 向下取整 `ceil` / `floor`

| 函数 | 中文 | 比喻 | `3.2` | `3.8` |
|---|---|---|---|---|
| `math.ceil` | 向上取整 | 天花板，往上顶 | **4** | **4** |
| `math.floor` | 向下取整 | 地板，往下踩 | **3** | **3** |

`ceil` 读 /siːl/「西尔」，是 **ceiling**（天花板）的缩写；`floor` 是地板。**看名字就能记住方向**，不用背。

**什么时候用？** 装箱子：一箱装 6 个，13 个产品要几箱？`13 / 6 = 2.16`，箱子不能买 2.16 个，必须 `math.ceil(13/6)` = **3 箱**。

#### （4）四舍五入 `round` 的一个怪脾气

```python
round(3.5)   # 4
round(2.5)   # 2   ← 注意！不是 3
```

**为什么 `round(2.5)` 是 2 不是 3？** 因为 Python 用的是"银行家舍入"（banker's rounding）：**正好卡在 .5 的时候，往"偶数"那边靠**。

- 2.5 → 2 和 3 之间，2 是偶数 → 取 2
- 3.5 → 3 和 4 之间，4 是偶数 → 取 4

**对你有什么影响？** 算钱时如果金额正好是 x.5 分，可能跟你手算差 1 分。规避办法：**算钱统一用 `round(金额, 2)`，并且知道这个规则存在**，对账差一分钱时能想起来是它干的，不至于怀疑人生。

---

### 4.2 `random`：随机工具箱

| 函数 | 干什么 | 例子 |
|---|---|---|
| `random.randint(a, b)` | 在 a~b 之间随机取整数（**两头都能取到**） | `randint(1, 100)` |
| `random.choice(列表)` | 从列表里随机抽**一个** | `choice(["石头","剪刀","布"])` |
| `random.shuffle(列表)` | 把列表**原地**打乱（不返回新列表！） | `shuffle(deck)` |
| `random.sample(列表, n)` | 不重复地抽 **n 个**，返回新列表 | `sample(range(1,11), 3)` |

**`random.seed(数字)` 是什么？** `seed` 中文"种子"。电脑的"随机"其实是**算出来的假随机**：给一个起始数字（种子），按固定公式往下算出一串看起来乱、其实确定的数。

- **种下同一个种子，结果永远一样** → 方便测试、方便对答案（本课代码就用了 `seed(42)`，所以你跑出来的数字跟我文中一模一样）
- **不写 seed**，Python 每次用当前时间当种子 → 每次都不同

**这就是为什么本课文中能写出确定的随机结果**：不是我在编，是种子固定了。

---

### 4.3 `time` / `datetime`：时间工具箱

#### （1）时间戳 `time.time()`

它返回一个数字：**从 1970 年 1 月 1 日 08:00:00（北京时间）到现在，一共过了多少秒。**

**为什么从 1970 年算？** 因为早期 Unix 系统定下这个"零起点"，后来全世界都跟着用了，叫 **Unix 纪元**。没有特殊含义，就是个约定。

**这个数有多大？** 一年约 `365 × 24 × 3600 = 31,536,000` 秒（三千一百万）。所以：

```
1701388800 ÷ 31536000 ≈ 53.9 年
1970 + 53.9 ≈ 2023.9  →  2023 年底 ✓
```

本课代码里 `1701388800` 换算出来正好是 **2023-12-01 08:00:00**，跟手算对得上。**现在（2026 年）的时间戳是 10 位数**，大约 17.9 亿。10 位数这个范围大约覆盖 2001 年到 2286 年。

#### （2）`datetime.fromtimestamp(秒数)`

把时间戳翻译成人话。`from` = 从，`timestamp` = 时间戳。

#### （3）`strftime`：把时间变成文字

`strftime` 读作 "string format time"（字符串格式化时间）。**记住几个占位符就够**：

| 占位符 | 含义 | 例子 |
|---|---|---|
| `%Y` | 四位年份 | 2026 |
| `%m` | 两位月份 | 12 |
| `%d` | 两位日期 | 08 |
| `%H` | 24 小时制小时 | 20 |
| `%M` | 分钟 | 06 |
| `%S` | 秒 | 01 |

`datetime.now().strftime("%Y-%m-%d")` → `2026-12-08`。**命名文件时加时间戳，是行业标准做法**（`账单_2026-12-08.json`，一眼知道是哪天的）。

#### （4）`time.sleep(秒)`

让程序停一会儿。做限速（爬虫别把人服务器打挂）、做倒计时、做"假装在思考"，都靠它。

---

### 4.4 `os`：操作系统工具箱（**本课主角**）

`os` = **o**perating **s**ystem（操作系统）。这个模块让你能像在资源管理器里点鼠标一样操作文件。

| 函数 | 干什么 | 中文直译 |
|---|---|---|
| `os.getcwd()` | 我现在站在哪个文件夹 | get current working directory |
| `os.listdir(文件夹)` | 列出里面所有名字 | list directory |
| `os.path.join(a, b)` | 拼路径 | join |
| `os.path.exists(路径)` | 这东西存在吗 | exists（存在） |
| `os.path.splitext(文件名)` | 劈成主干 + 扩展名 | split extension |
| `os.rename(旧, 新)` | 改名 | rename |
| `os.makedirs(文件夹)` | 建文件夹（多层一起建） | make directories |
| `os.remove(文件)` | 删文件（**没有回收站！**） | remove |

**三个必须记住的细节：**

**细节 1：`os.listdir()` 只给名字，不给路径。**

它返回 `['  DSC0001.JPG', '说明.txt']` 这样的**纯名字**。你想打开这些文件，必须自己 `os.path.join(文件夹, 名字)` 拼回去。**这是本课第一大坑**，后面有真实报错。

**细节 2：`os.path.join` 拼出来的分隔符跟着系统走。**

Windows 上是反斜杠 `照片\旅行照片_001.jpg`，Mac/Linux 上是斜杠 `照片/旅行照片_001.jpg`。**所以永远别自己手写 `"照片/" + 名字`**——在 Mac 上能跑，换 Windows 就出事。让 `join` 去拼，它知道该用什么符号。

**细节 3：`os.path.splitext` 返回的是"元组"。**

```python
os.path.splitext("IMG_001.jpg")   # ('IMG_001', '.jpg')
```

`split` = 劈开，`ext` = extension（扩展名）。劈出来的两半要用中括号取：`[0]` 是主干，`[1]` 是扩展名（**带点**）。

> 为什么不用 `split(".")`？因为 `我的.照片.备份.jpg` 里有两个点，`split(".")` 会切错。`splitext` **只从最后一个点切**，永远正确。

---

## 五、自己写一个模块：`day12_tools.py`

**模块没有门槛。你写一个 .py 文件，它就是一个模块。**

我们把第 8 课的运费函数、第 11 课的洗菜函数，原封不动搬进一个新文件 `day12_tools.py`，然后在 `day12.py` 里 import 它。

**文件位置很关键**：两个文件必须在**同一个文件夹**里。因为 Python 找模块时，第一个找的地方就是"当前脚本所在的文件夹"。

```python
# day12_tools.py 完整内容
# -*- coding: utf-8 -*-
"""day12_tools.py —— 我自己写的“工具箱”模块（第 12 课配套）"""

VERSION = "1.0"

print("【加载提示】day12_tools 模块被加载了")


def clean_text(text):
    """第 11 课的七步洗菜法：把脏文本洗成干净的一句话。"""
    if text is None:
        return ""
    text = text.strip()
    for ch in "，。！？；：、“”‘’（）《》":
        text = text.replace(ch, " ")
    for ch in ",.!?;:\"'()":
        text = text.replace(ch, " ")
    text = text.replace("\n", " ").replace("\t", " ").replace("\u3000", " ")
    text = text.lower()
    return " ".join(text.split())


def shipping_fee(weight, is_remote=False, is_vip=False):
    """第 8 课的快递费函数：首重 8 元，1~3kg 每 kg 加 3 元，超过 3kg 每 kg 加 2 元。"""
    if weight <= 1:
        fee = 8.0
    elif weight <= 3:
        fee = 8.0 + (weight - 1) * 3
    else:
        fee = 8.0 + 2 * 3 + (weight - 3) * 2
    if is_remote:
        fee = fee + 5
    if is_vip:
        fee = fee * 0.8
    return round(fee, 2)


def yuan(x):
    """把数字变成带两位小数的文字，方便拼进 print。"""
    return "%.2f 元" % x
```

然后 `day12.py` 里这样用：

```python
import day12_tools

print(day12_tools.VERSION)                       # 取模块里的“变量”
print(day12_tools.clean_text("  快递，到了！！  "))  # 取模块里的“函数”
```

**注意一个关键区别**：

| 模块里的东西 | 怎么取 |
|---|---|
| 变量（`VERSION`） | `day12_tools.VERSION`（**没有括号**） |
| 函数（`clean_text`） | `day12_tools.clean_text(...)`（**有括号，要传参**） |

忘了括号 → 你拿到的是"函数本身"，不是"函数算出来的结果"，打印出来是一串 `<function ...>`。

---

## 六、模块只被真正加载一次（模块缓存）

这是本课最容易被忽略、但极其实用的一个机制。

**现象**：`day12.py` 里 `import day12_tools` 写了两遍（第 6 部分和第 7 部分），但"加载提示"只打印了**一次**。

**原理**：Python 第一次 `import` 某个模块时，会把加载好的模块存进一个内存表格（`sys.modules`），**第二次 import 直接拿现成的，不重新执行文件**。

**这有什么用？**

1. **性能**：模块里的代码只跑一次，不管 import 多少遍，几乎不花时间。
2. **状态共享**：模块里的变量是"全程序共用一份"。A 文件改了 `day12_tools.VERSION`，B 文件 import 进来看到的是改过的值。这叫**单例**效果。
3. **坑**：你改了 `day12_tools.py` 的代码，但**程序没重启**，改动不会生效——因为内存里还是旧的。解决：**重启程序**（Jupyter 里要重启内核）。

> 顺便回收[第 8 课](/py-tech-stack/08-def/)第 16 条：`if __name__ == "__main__":` 就是为这件事准备的。模块被 import 时 `__name__` 不等于 `"__main__"`，所以**写在 `if __name__ == "__main__":` 里的测试代码不会被执行**。这是"既能当模块被导入、又能单独运行测试"的标准写法。

---

## 七、`pip install`：第三方库初识

标准库不够用时，去"应用商店"装。

```bash
pip install requests
```

- `pip` 是 Python 的包管理器（Package Installer for Python），装 Python 时一起装好了。
- `requests` 是发网络请求的库，标准库里没有，必须装。
- 装完就能 `import requests` 了。

**常用命令速查**（了解即可，本课不动手装）：

| 命令 | 作用 |
|---|---|
| `pip install 包名` | 装 |
| `pip install 包名 -i https://pypi.tuna.tsinghua.edu.cn/simple` | 用清华镜像装（国内快 10 倍） |
| `pip list` | 看装了哪些 |
| `pip uninstall 包名` | 卸 |

> **本课不装任何第三方库**。原因：装库依赖网络，网络一出问题整节课就卡住。先把标准库用熟——**标准库能解决 80% 的日常任务**。

---

## 八、五个高频坑（每个都有人栽过）

### 坑 1：文件名把自己的模块"遮住"了

**场景**：你写了个文件叫 `random.py`（想练随机数），然后在同文件夹里 `import random`。

**结果**：Python 找到的是**你自己那个** `random.py`，不是标准库的。

**真实报错**（本机实测）：

```
我是你自己写的 random.py，不是标准库那个
Traceback (most recent call last):
  File "demo.py", line 5, in <module>
    print(random.randint(1, 10))
AttributeError: module 'random' has no attribute 'randint'
```

**看懂这个报错**：`module 'random' has no attribute 'randint'` 意思是"这个叫 random 的模块里没有 randint 这个东西"。你第一反应会是"标准库怎么坏了"——其实是**加载到了你自己那个空壳文件**。

**铁律**：**永远不要用标准库的名字给文件命名**。黑名单：`random.py`、`math.py`、`os.py`、`time.py`、`json.py`、`re.py`、`email.py`、`types.py`。

> 实验说明：为了让这个坑在本机稳定复现，`code/坑_遮蔽/demo.py` 里先加了一行 `sys.modules.pop("random", None)`（把已经加载过的 random 从内存里清掉）。你自己的电脑上通常不用这一行也会直接踩到。

### 坑 2：`os.listdir()` 给的名字打不开文件

**真实报错**（本机实测）：

```
FileNotFoundError: [Errno 2] No such file or directory: '  DSC0001.JPG'
```

**为什么**：`listdir` 只给你 `'  DSC0001.JPG'` 这个**名字**，没给你 `照片/  DSC0001.JPG` 这个**路径**。程序站在 `code/` 目录下找一个叫 `  DSC0001.JPG` 的文件——当然找不到，它在 `照片/` 里。

**解法**：`os.path.join(文件夹, 名字)`。

### 坑 3：在错误的目录运行脚本

**真实报错**（本机实测，在 `code/` 的上一级运行 `code/day12_rename.py`）：

```
FileNotFoundError: [WinError 3] 系统找不到指定的路径。: '照片'
```

**为什么**：第 9 课讲过——**相对路径的"当前文件夹"是命令行所在的目录，不是 .py 文件所在的目录**。脚本在 `code/` 里，但你站在上一级，它就去上一级找 `照片`。

**解法**：先 `cd` 进 `code` 再运行。

### 坑 4：`os.remove()` 没有回收站

`os.remove()` 删掉的文件**直接消失**，不进回收站、不能撤销、没有确认弹窗。

**规矩**：**批量删文件的脚本，第一次跑必须把 `os.remove` 注释掉，只打印"我要删这些"。** 确认清单没问题，再打开。

### 坑 5：`shuffle()` 没有返回值

```python
deck = random.shuffle([1, 2, 3])    # 错！deck 变成 None 了
```

`shuffle` 是**原地打乱**（直接改原来那个列表），它不返回新列表，返回值是 `None`。正确写法：

```python
deck = [1, 2, 3]
random.shuffle(deck)                # 直接改 deck
```

> 跟[第 8 课](/py-tech-stack/08-def/)"`print` vs `return`"是同一个病根：**分不清"函数改了东西"和"函数交回东西"**。

---

## 九、实战项目：批量重命名文件

### 9.1 场景

从手机、微信、相机导出的照片，名字是这样的：

```
IMG_20231201_093012 (1).jpg
微信图片_20231201123456.jpg
  DSC0001.JPG
Screenshot_2023-12-01-09-30-12.png
　全角空格开头的照片.png
```

**四个病**：
1. 看不出是哪次旅行、第几张
2. 大小写混杂（`.JPG` 和 `.jpg`）
3. 有空格、全角空格、括号，排序时乱七八糟
4. 500 张手动改？改到天亮

**目标**：全部改成 `旅行照片_001.jpg`、`旅行照片_002.jpg`……按顺序排好，一眼看完。

### 9.2 先造一批乱名字（`day12_make_photos.py`）

```python
# -*- coding: utf-8 -*-
"""day12_make_photos.py —— 造一批“乱名字”的照片，供第 12 课重命名练习用。"""
import os

FOLDER = "照片"

# 故意做得很难看：有括号编号、有中文前缀、有全角空格开头、有大小写混杂的扩展名
MESSY_NAMES = [
    "IMG_20231201_093012.jpg",
    "IMG_20231201_093012 (1).jpg",
    "IMG_20231201_093012 (2).jpg",
    "微信图片_20231201123456.jpg",
    "微信图片_20231201123457.jpg",
    "  DSC0001.JPG",
    "DSC0002.JPG",
    "DSC0003.JPG",
    "Screenshot_2023-12-01-09-30-12.png",
    "Screenshot_2023-12-01-10-11-12.png",
    "photo (3).jpeg",
    "\u3000全角空格开头的照片.png",
    "说明.txt",          # 非图片，用来测试“该跳过的是否跳过”
]

os.makedirs(FOLDER, exist_ok=True)     # 文件夹不存在就建，存在也不报错

for name in MESSY_NAMES:
    path = os.path.join(FOLDER, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("假装这是一张照片：" + name)

print("已生成", len(MESSY_NAMES), "个文件到", FOLDER, "文件夹")
for name in sorted(os.listdir(FOLDER)):
    print("  ", repr(name))
```

**真实输出**：

```
已生成 13 个文件到 照片 文件夹
   '  DSC0001.JPG'
   'DSC0002.JPG'
   'DSC0003.JPG'
   'IMG_20231201_093012 (1).jpg'
   'IMG_20231201_093012 (2).jpg'
   'IMG_20231201_093012.jpg'
   'Screenshot_2023-12-01-09-30-12.png'
   'Screenshot_2023-12-01-10-11-12.png'
   'photo (3).jpeg'
   '\u3000全角空格开头的照片.png'
   '微信图片_20231201123456.jpg'
   '微信图片_20231201123457.jpg'
   '说明.txt'
```

> **为什么用 `repr()` 打印？** `repr` 会把"看不见的字符"显示出来：`'  DSC0001.JPG'` 开头的两个空格、`'\u3000'`（全角空格）。用普通 `print` 你根本看不出这两个坑，还以为是正常名字。
>
> **`\u3000` 就是[第 11 课](/py-tech-stack/11/)讲的全角空格**——"看着像空格但不是空格"的头号元凶，在这里又出现了。

### 9.3 主脚本 `day12_rename.py`（完整可运行，逐行注释）

```python
# -*- coding: utf-8 -*-
"""day12_rename.py —— 第 12 课实战项目：批量重命名文件

安全设计（比“能改”更重要）：
      1. 先 PREVIEW 预览，只打印“谁要改成谁”，一个字节都不动
      2. 确认没问题再把 PREVIEW 改成 False 真改
      3. 每改一个都记进 rename_log.json，改错了能一键回滚
"""

import os
import json

# ---------- 配置区：要改什么，全在这里改 ----------
FOLDER = "照片"            # 要处理的文件夹（相对当前命令行目录）
PREFIX = "旅行照片"        # 新名字的开头
IMG_EXTS = (".jpg", ".jpeg", ".png")   # 只处理这几种图片，别的文件一律不碰
PREVIEW = True             # True = 只看不改；False = 真的改


# ---------- 函数 1：扫出文件夹里所有的“文件名” ----------
def scan(folder):
    """返回排好序的文件名列表（不含子文件夹）。"""
    names = []
    for name in os.listdir(folder):              # listdir 只给名字，不给路径
        full = os.path.join(folder, name)        # 拼出完整路径才能判断类型
        if os.path.isfile(full):                 # 只要文件，不要子文件夹
            names.append(name)
    return sorted(names)                         # 排序，保证每次跑顺序一样


# ---------- 函数 2：判断是不是我们要处理的图片 ----------
def is_image(name):
    """扩展名在名单里才算图片。lower() 是为了让 .JPG 也能被认出来。"""
    ext = os.path.splitext(name)[1].lower()      # splitext 劈成 (主干, 扩展名)
    return ext in IMG_EXTS


# ---------- 函数 3：只算不动手，先把“改名计划”列出来 ----------
def build_plan(names):
    """返回一个列表，每一项是 {"old": 旧名, "new": 新名}。"""
    plan = []
    number = 0                                   # 序号从 0 开始，遇到图片才加一
    for name in names:
        if not is_image(name):                   # 不是图片，直接跳过（说明.txt 就走这里）
            continue
        number = number + 1
        ext = os.path.splitext(name)[1].lower()  # 扩展名统一小写
        # %03d 的意思是“整数占 3 位，不够前面补 0”：1 → 001，12 → 012
        new_name = "%s_%03d%s" % (PREFIX, number, ext)
        plan.append({"old": name, "new": new_name})
    return plan


# ---------- 函数 4：把计划打印成一张表 ----------
def show_plan(plan):
    """打印预览表，让眼睛先过一遍。"""
    print("序号  旧名字 → 新名字")
    print("-" * 58)
    for i, item in enumerate(plan, start=1):
        print("%2d.  %s → %s" % (i, item["old"], item["new"]))


# ---------- 函数 5：真改，并写下改名日志 ----------
def do_rename(folder, plan):
    """按计划改名，返回真正改成功的记录。"""
    log = []
    for item in plan:
        old_path = os.path.join(folder, item["old"])
        new_path = os.path.join(folder, item["new"])
        # 先检查，后动手：新名字已经存在就别改，否则会把别人的文件覆盖掉
        if os.path.exists(new_path):
            print("跳过（新名字已被占用）：", item["new"])
            continue
        os.rename(old_path, new_path)            # rename = 改名（同一文件夹内）
        log.append(item)
    return log


# ---------- 主流程 ----------
print("=" * 58)
print("批量重命名工具 v1.0")
print("=" * 58)

names = scan(FOLDER)
plan = build_plan(names)

print("文件夹里一共 %d 个文件，其中图片 %d 张，跳过 %d 个"
      % (len(names), len(plan), len(names) - len(plan)))
print()

show_plan(plan)
print()

if PREVIEW:
    print("【预览模式】以上只是算出来的结果，文件一个都没动。")
    print("确认无误后，把文件顶部的 PREVIEW = True 改成 False，再跑一次。")
else:
    print("【执行模式】开始改名 ……")
    log = do_rename(FOLDER, plan)
    print("改名完成，成功 %d 个，失败/跳过 %d 个"
          % (len(log), len(plan) - len(log)))

    # 日志落盘：万一改错了，还能照着它改回来
    with open("rename_log.json", "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print("改名日志已存到 rename_log.json（共 %d 条）" % len(log))

    print()
    print("改完之后文件夹里是这样：")
    for name in scan(FOLDER):
        print("  ", name)
```

### 9.4 第一次运行：预览模式（`PREVIEW = True`）

**真实输出**：

```
==========================================================
批量重命名工具 v1.0
==========================================================
文件夹里一共 13 个文件，其中图片 12 张，跳过 1 个

序号  旧名字 → 新名字
----------------------------------------------------------
 1.    DSC0001.JPG → 旅行照片_001.jpg
 2.  DSC0002.JPG → 旅行照片_002.jpg
 3.  DSC0003.JPG → 旅行照片_003.jpg
 4.  IMG_20231201_093012 (1).jpg → 旅行照片_004.jpg
 5.  IMG_20231201_093012 (2).jpg → 旅行照片_005.jpg
 6.  IMG_20231201_093012.jpg → 旅行照片_006.jpg
 7.  Screenshot_2023-12-01-09-30-12.png → 旅行照片_007.png
 8.  Screenshot_2023-12-01-10-11-12.png → 旅行照片_008.png
 9.  photo (3).jpeg → 旅行照片_009.jpeg
10.  　全角空格开头的照片.png → 旅行照片_010.png
11.  微信图片_20231201123456.jpg → 旅行照片_011.jpg
12.  微信图片_20231201123457.jpg → 旅行照片_012.jpg

【预览模式】以上只是算出来的结果，文件一个都没动。
确认无误后，把文件顶部的 PREVIEW = True 改成 False，再跑一次。
```

**注意三件事**：

1. `说明.txt` **没出现在表里**——因为它不是图片，被 `continue` 跳过了。这就是 `if not is_image(name): continue` 的功劳。
2. `  DSC0001.JPG` 的 `.JPG` 变成 `.jpg` 了——`lower()` 干的。
3. 序号是 `001` 到 `012`，**补零到三位**。为什么要补零？因为文件名排序是**按字符**排的：不补零的话 `10` 会排在 `2` 前面（`1` < `2`），照片顺序全乱。

### 9.5 第二次运行：执行模式（`PREVIEW = False`）

把 `PREVIEW = True` 改成 `PREVIEW = False`，再跑一次。**真实输出**（前半段预览表一样，这里只贴后半段）：

```
【执行模式】开始改名 ……
改名完成，成功 12 个，失败/跳过 0 个
改名日志已存到 rename_log.json（共 12 条）

改完之后文件夹里是这样：
   旅行照片_001.jpg
   旅行照片_002.jpg
   旅行照片_003.jpg
   旅行照片_004.jpg
   旅行照片_005.jpg
   旅行照片_006.jpg
   旅行照片_007.png
   旅行照片_008.png
   旅行照片_009.jpeg
   旅行照片_010.png
   旅行照片_011.jpg
   旅行照片_012.jpg
   说明.txt
```

**12 张全改完，`说明.txt` 原地不动。** 500 张也是这个脚本，只是数字变成 500——**这就是"程序"和"手工"的差别**。

### 9.6 后悔药：`day12_undo.py`

```python
# -*- coding: utf-8 -*-
"""day12_undo.py —— 后悔药：照着 rename_log.json 把名字改回去"""
import os
import json

FOLDER = "照片"
LOG_FILE = "rename_log.json"

with open(LOG_FILE, "r", encoding="utf-8") as f:
    log = json.load(f)

print("日志里有 %d 条记录，开始往回改 ……" % len(log))

count = 0
for item in log:
    new_path = os.path.join(FOLDER, item["new"])   # 现在叫这个名
    old_path = os.path.join(FOLDER, item["old"])   # 要改回这个名
    if not os.path.exists(new_path):               # 文件已经不在了就跳过
        print("找不到，跳过：", item["new"])
        continue
    os.rename(new_path, old_path)                  # 反着改一次
    count = count + 1

print("已还原 %d 个文件" % count)
print()
print("还原后的文件夹：")
for name in sorted(os.listdir(FOLDER)):
    print("  ", name)
```

**真实输出**：

```
日志里有 12 条记录，开始往回改 ……
已还原 12 个文件

还原后的文件夹：
     DSC0001.JPG
   DSC0002.JPG
   DSC0003.JPG
   IMG_20231201_093012 (1).jpg
   IMG_20231201_093012 (2).jpg
   IMG_20231201_093012.jpg
   Screenshot_2023-12-01-09-30-12.png
   Screenshot_2023-12-01-10-11-12.png
   photo (3).jpeg
   　全角空格开头的照片.png
   微信图片_20231201123456.jpg
   微信图片_20231201123457.jpg
   说明.txt
```

**一个字节不差地还原了。**

`rename_log.json` 的真身长这样：

```json
[
  {
    "old": "  DSC0001.JPG",
    "new": "旅行照片_001.jpg"
  },
  {
    "old": "DSC0002.JPG",
    "new": "旅行照片_002.jpg"
  }
]
```

第 10 课的 JSON 在这里派上大用场：**列表套字典，一条记录一件事，`ensure_ascii=False` 让中文能读**。

---

## 十、代码拆解：这 100 行到底在干什么

### 10.1 为什么分成 5 个函数？（第 8 课的重构思想）

| 函数 | 只干一件事 | 如果混在一起会怎样 |
|---|---|---|
| `scan` | 列出文件名 | 改代码时不知道哪行在列文件、哪行在改名 |
| `is_image` | 判断是不是图片 | 判断逻辑复制 3 遍，改规则要改 3 处 |
| `build_plan` | 算出"谁改成谁" | **不能预览**，只能直接改，改错没救 |
| `show_plan` | 打印表格 | 打印和改名搅在一起，想只看不改做不到 |
| `do_rename` | 真改 + 记日志 | 改到一半崩了，不知道改到哪了 |

**核心思想：把"算"和"做"分开。**

- `build_plan` **只算不改**，返回一个计划表。
- `do_rename` **只按计划执行**，不关心计划怎么来的。

**这就是"预览模式"能实现的根本原因**——因为"算"和"做"是两个函数，你可以只调第一个不调第二个。**这个设计模式叫"干跑（dry run）"**，所有危险操作（批量删除、批量改数据库、批量发邮件）都该这么写。

### 10.2 三个关键技术点

#### （1）`"%s_%03d%s" % (PREFIX, number, ext)` 补零

`%03d` 拆开看：

- `%d` = 这里要放一个**整数**
- `0` = 不够位数时**补 0**（不写 0 就补空格）
- `3` = **总共占 3 位**

所以：`1 → 001`、`12 → 012`、`123 → 123`、`1234 → 1234`（超了不截断）。

> **新版写法**（Python 3.6+ 的 f-string，效果一样，可以选一种记）：
> `new_name = f"{PREFIX}_{number:03d}{ext}"`

#### （2）`if not is_image(name): continue`

第 4 课的 `continue` 在这里终于有了正经用途：**不是图片就跳过这一圈，直接看下一个**。

写成 `if is_image(name): ...` 套一层也行，但会多一层缩进。**"提前跳过"（guard clause）能让主逻辑保持顶格**——第 8 课第 13 条讲过，这里再用一次。

#### （3）`if os.path.exists(new_path): continue`

**这是整个脚本最保命的一行。**

假设你已经改过一次名（生成了 `旅行照片_001.jpg`），又把原始文件放回文件夹，再跑一次——如果没有这一行，`os.rename` 会**直接覆盖**已存在的 `旅行照片_001.jpg`，**你的照片就没了，回收站也没有**。

**"先检查，后动手"**——第 4 课第 12 条（扣款前先查余额）在这里的翻版。**凡是不可逆操作，前面必须有一个 `if`。**

### 10.3 一个进阶问题：如果新名字跟旧名字撞了怎么办？

比如你要把 `a.jpg` 改成 `b.jpg`，同时把 `b.jpg` 改成 `c.jpg`。按顺序执行：第一步 `a→b` 时 `b` 还在，会被跳过或覆盖。

**行业标准解法是"两趟走"**：

1. 第一趟：全部改成临时名 `__tmp_001`、`__tmp_002`……（此时所有原名都空出来了）
2. 第二趟：临时名 → 最终名

本项目的目标名（`旅行照片_xxx`）跟原名完全不重叠，所以一趟就够。但**你以后处理"循环改名"时必须想到两趟走**。

---

## 十一、今日作业

**必做 1：跑通全流程（约 10 分钟）**

1. 进 `code` 目录，运行 `python day12.py`，对照文中输出逐段核对。
2. 运行 `python day12_make_photos.py`（造乱名文件）。
3. 运行 `python day12_rename.py` —— 应该看到**预览表**，文件没变。
4. 把 `PREVIEW = True` 改成 `PREVIEW = False`，再跑一次 —— 应该看到"成功 12 个"。
5. 运行 `python day12_undo.py` —— 应该"已还原 12 个文件"。

**必做 2：改前缀（约 2 分钟）**

把 `PREFIX = "旅行照片"` 改成 `PREFIX = "三亚2023"`，先预览再执行。**预期**：新名字变成 `三亚2023_001.jpg` 到 `三亚2023_012.jpg`（已验证）。

**必做 3：故意让 png 被跳过（约 3 分钟）**

把 `IMG_EXTS` 改成 `(".jpg", ".jpeg")`（删掉 `.png`），跑预览。

**预期**：`图片 9 张，跳过 4 个`（2 个 png + 1 个全角空格 png + 说明.txt）。**已验证**，表里只剩 9 行。

> 想一想：为什么跳过数从 1 变成 4？**因为 `is_image` 是唯一的"准入关卡"，改一处，整条流水线都跟着变**——这就是把判断抽成函数的收益。

**加分挑战：给新名字加上日期**

把新名字改成 `旅行照片_20231201_001.jpg` 这种格式，日期从**原文件名的修改时间**取。提示：

```python
import time
mtime = os.path.getmtime(path)                          # 拿到修改时间戳
day = time.strftime("%Y%m%d", time.localtime(mtime))    # 变成 20231201
```

**选做：把这个脚本用到你自己的文件夹上**

先改 `FOLDER` 指向一个**测试文件夹**（放几个复制出来的文件），`PREVIEW` 保持 `True`，**看清楚预览表再动手**。**永远不要拿唯一一份数据做第一次实验。**

---

## 十二、自测（6 题，含报错排查）

### 第 1 题（import 写法）

下面四行，哪一行**运行时会报错**？

```python
import math
print(math.sqrt(16))

from math import sqrt
print(sqrt(25))

import math as m
print(m.sqrt(36))

from math import sqrt
print(math.sqrt(49))
```

**答案：第 4 段报错。**

```
NameError: name 'math' is not defined
```

**为什么**：`from math import sqrt` 只把 `sqrt` 这一个名字搬进来，**`math` 这个名字根本没被搬进来**。所以后面写 `math.sqrt(49)` 时，Python 不认识 `math`。

**一句话记**：`from X import Y` 之后，**只有 `Y` 能用，`X` 不能用**。要么用 `sqrt(49)`，要么改成 `import math`。

---

### 第 2 题（数学）

`math.ceil(2.1)` 和 `math.floor(2.9)` 分别是多少？`round(4.5)` 又是多少？

**答案**：`ceil(2.1)` = **3**，`floor(2.9)` = **2**，`round(4.5)` = **4**。

**逐个讲**：

- `ceil` 是天花板，**只要有一点小数就往上顶一格**：2.1 → 3。
- `floor` 是地板，**小数全部砍掉**：2.9 → 2。
- `round(4.5)`：卡在 .5，按"银行家舍入"往偶数靠，4 和 5 里 4 是偶数 → **4**。

**易错点**：很多人以为 `round(4.5)` 是 5。这是本课唯一一个"反直觉"的数学结论，记住规则就行。

---

### 第 3 题（os 路径）

`os.listdir("照片")` 返回的第一个元素是 `'  DSC0001.JPG'`。下面哪一行能正确读到这个文件？

A. `open("  DSC0001.JPG", encoding="utf-8")`
B. `open("照片/" + "  DSC0001.JPG", encoding="utf-8")`
C. `open(os.path.join("照片", "  DSC0001.JPG"), encoding="utf-8")`
D. B 和 C 都对

**答案：C。**

**为什么**：

- A 错：缺了文件夹，报 `FileNotFoundError`（本课坑 2 的真实报错）。
- B 在 Windows 上**碰巧能跑**（Windows 认 `/`），但在某些场景下不稳；而且**换到别的系统或路径拼接更复杂时容易出错**。
- C 对：`os.path.join` 会按当前系统选正确分隔符，**跨平台安全**。

**规矩**：**拼路径永远用 `os.path.join`，永远不手写斜杠。**

---

### 第 4 题（报错排查 · 重点）

小王写了这段代码，运行后报错。**请说出两个问题，并给出改法。**

```python
import os
for name in os.listdir("照片"):
    f = open(name, "r", encoding="utf-8")
    print(f.read())
```

**真实报错**：

```
FileNotFoundError: [Errno 2] No such file or directory: '  DSC0001.JPG'
```

**问题 1：缺路径。** `listdir` 给的是纯名字，`open` 需要能定位到文件的路径。**改法**：`open(os.path.join("照片", name), ...)`。

**问题 2：没关文件。** `open` 之后没有 `close()`，也没用 `with`。跑 500 个文件会积累 500 个没关的文件句柄，最终报 `OSError: [Errno 24] Too many open files`。**改法**：用 `with open(...) as f:`（第 9 课第 7 条）。

**改好的版本**：

```python
import os
for name in os.listdir("照片"):
    path = os.path.join("照片", name)
    if not os.path.isfile(path):        # 顺手把子文件夹挡掉
        continue
    with open(path, "r", encoding="utf-8") as f:
        print(f.read())
```

---

### 第 5 题（报错排查 · 文件名遮蔽）

小李新建了一个文件叫 `time.py`（想练时间函数），在里面写：

```python
import time
print(time.time())
```

结果报错：

```
AttributeError: module 'time' has no attribute 'time'
```

**为什么？怎么改？**

**答案**：`time.py` 这个文件名**把自己的模块遮住了**。Python 找模块时先看当前文件夹，找到 `time.py`（就是小李自己写的这个文件）就停下了，**永远找不到标准库的 `time`**。于是 `time` 指向的是"正在运行的这个文件自己"，里面当然没有 `time()` 这个函数。

**改法**：把 `time.py` **改名**成 `my_time_test.py` 之类的名字，然后**删掉同目录下生成的 `__pycache__` 文件夹**（里面有旧的 `time.cpython-310.pyc` 缓存），再运行。

**一句话记**：**文件名不能跟标准库重名**。黑名单：`random.py`、`math.py`、`os.py`、`time.py`、`json.py`。

---

### 第 6 题（概念辨析）

下面说法哪个**错**？

A. 一个 `.py` 文件就是一个模块
B. `import` 同一个模块两次，模块里的代码会执行两次
C. `os.rename` 改名后，原文件名就不存在了
D. `random.seed(42)` 之后，每次运行得到的随机数都一样

**答案：B 错。**

**为什么**：模块有缓存。第一次 import 时执行模块代码并存进内存，**第二次 import 直接拿现成的，不重新执行**。本课 `day12.py` 里 import 了两次 `day12_tools`，"加载提示"只打印一次，就是这个机制。

**其余三个为什么对**：

- A 对：模块的物理形态就是一个 .py 文件。
- C 对：`rename` 是"搬过去"，不是"复制一份"。原名字消失。
- D 对：种子固定，随机序列就固定——所以本课文中能写出确定的随机结果（82、石头、李娜）。

---

## 十三、英语小词表（12 个）

| 单词 | 读音提示 | 中文 | 出现位置 |
|---|---|---|---|
| module | 「摩久」/ˈmɒdjuːl/ | 模块 | 本课主题 |
| import | 「因坡特」/ɪmˈpɔːt/ | 导入 | `import math` |
| math | 「麦斯」 | 数学 | `math.sqrt` |
| sqrt | 「斯快尔-特」 | 平方根（square root） | `math.sqrt` |
| ceil | 「西尔」 | 天花板→向上取整 | `math.ceil` |
| floor | 「弗洛尔」 | 地板→向下取整 | `math.floor` |
| random | 「软登」 | 随机 | `random.choice` |
| seed | 「西德」 | 种子 | `random.seed` |
| choice | 「巧伊斯」 | 选择 | `random.choice` |
| shuffle | 「沙否」 | 洗牌 | `random.shuffle` |
| os | 「欧-艾斯」 | 操作系统（operating system） | `import os` |
| rename | 「瑞-内姆」 | 改名 | `os.rename` |

**顺手记住的组合词**：

- `listdir` = **list**（列出）+ **dir**ectory（目录）
- `splitext` = **split**（劈开）+ **ext**ension（扩展名）
- `exists` = 存在
- `path` = 路径
- `timestamp` = 时间戳

---

## 十四、报错急救表（本课新增 6 条）

| 报错 | 真实含义 | 怎么修 |
|---|---|---|
| `NameError: name 'math' is not defined` | 用了 `from ... import` 却还写模块名前缀 | 去掉 `math.`，或改成 `import math` |
| `AttributeError: module 'random' has no attribute 'randint'` | **加载到了同名的自己写的文件** | 给自己的文件改名，删 `__pycache__` |
| `FileNotFoundError: [Errno 2] No such file or directory: '  DSC0001.JPG'` | `listdir` 给的是名字不是路径 | `os.path.join(文件夹, 名字)` |
| `FileNotFoundError: [WinError 3] 系统找不到指定的路径。: '照片'` | 在错误的目录运行脚本 | 先 `cd` 进脚本所在目录 |
| `ModuleNotFoundError: No module named 'xxx'` | 模块不存在 / 没装 / 拼错 | 检查拼写；第三方库要 `pip install` |
| `TypeError: 'NoneType' object is not iterable` | `shuffle` 之类的原地函数被当返回值用了 | 先建列表，再 `random.shuffle(列表)` |

---

## 十五、本课小结

**你今天真正拿到手的能力**：

1. **会借工具**：`import` 四种写法 + 该用哪种。
2. **认识四个宝库**：`math`（算）、`random`（抽）、`time`（记）、`os`（管文件）。
3. **会造工具**：自己写的 .py 文件就是模块，同文件夹就能 import。
4. **懂一个机制**：模块只加载一次（缓存），改了代码要重启。
5. **干完一个真项目**：批量重命名 12 个文件 + 一键回滚。**500 个也是同一个脚本。**

**比语法更值钱的三条工程习惯**：

- **干跑（dry run）**：危险操作先算不改，看清楚再动手。
- **先检查后动手**：`if os.path.exists(...)` 挡在 `os.rename` 前面。
- **留日志**：`rename_log.json` 让你永远有后悔药。

**Python 基础部分到此全部通关。** 你走过的路：

```
输出与变量 ✅ → 列表与 for ✅ → 条件判断 ✅ → while ✅ → 字典 ✅
→ 通讯录 v1.0 ✅ → 函数 def ✅ → 文件读写 ✅ → JSON ✅ → 字符串清洗 ✅
→ 模块与 import ✅
```

**下一站：Python 实战。** 第一个项目就是今天这个批量重命名——下一课我们会把它升级成"能处理 500 个文件、能按日期分组、能处理子文件夹"的正式工具，然后进入 **Excel 批量处理**。

---

> **学习提示**：本课代码全部在 `code/` 目录，已在本机 Python 3.10 实跑验证，文中每一段输出都是真实输出（唯一例外是"现在时刻"那一行，每次运行都不同）。