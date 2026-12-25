---
title: "第13课｜常用标准库：Python 自带的工具箱"
url: "/python-algorithm/13/"
slug: "13"
date: 2026-12-14T00:00:01+08:00
description: "本课主题：标准库（Python 装好就自带、不用另外安装的工具模块）——日期时间 datetime、随机数 random、数学 math、文件路径 os。用「每日营业报表生成器」把前 12 课能力串成真实小工具，给第一阶…"
categories:
  - Python算法
tags:
  - 常用标准库
  - Python算法
lesson: 13
---

> 本课主题：标准库（Python 装好就自带、不用另外安装的工具模块）——日期时间 `datetime`、随机数 `random`、数学 `math`、文件路径 `os`。用「每日营业报表生成器」把前 12 课能力串成真实小工具，给第一阶段收官。
> 学习路线：第一阶段 · Python 编程基础第 13 课（阶段收官）。
> 学员背景：零基础、数学英语偏弱，术语先翻译成生活语言再出现。

---

## 一、本课学习目标

学完本课，你应该能：

1. 说出「<mark class="term-hl">标准库</mark>」是什么，以及它和「第三方库」的区别（标准库装好就有，第三方库要另外装）。
2. 用 `import 模块名` 借用标准库，用 `模块名.功能()` 调用里面的工具（第 11 课已学，本课落地到真实模块）。
3. 用 `datetime` 取年月日、算两个时间点的差、把日期格式化成文字。
4. 用 `random` 抽签、造随机数，理解「种子 seed」让结果可复现。
5. 用 `math` 做向上/向下取整、开平方、取圆周率。
6. 用 `os` 拼路径、判断文件夹是否存在、创建文件夹、列文件、查文件大小。
7. 把前面学的[变量](/python-algorithm/03/)、[循环](/python-algorithm/05/)、[函数](/python-algorithm/06/)、列表、文件、异常、模块综合起来，写出一个真正能用的小工具。
8. 看懂并排查 `ModuleNotFoundError`（模块名错）、`IndexError`（空列表抽签）、`TypeError`（传错类型）三类错误。

**本课必须掌握**：四个模块最常用的功能、`import` 调用方式、综合报表案例的思路。
**本课只需了解**：`strftime` 的格式模板、`random.seed` 的原理、`os.path` 家族其他函数。
**后续才深入**：第三方库的发现与评估、`timeit`/`cProfile` 性能分析、面向对象进阶——放到第二阶段及以后，本课不碰。

---

## 二、本课知识地图

```
Python 装好就自带的工具箱（标准库）
        │
        ├── datetime  日期时间 → 今天几号、营业多久、日期变文字
        ├── random    随机数   → 抽今日特价、造测试数据
        ├── math      数学     → 向上取整备货、开方、圆周率
        └── os        操作系统 → 拼路径、建文件夹、列文件、查大小
                     │
                     ▼  串起来用
        每日营业报表生成器（综合实战）
        函数算营业额(第06课) + 列表攒行(第07课)
        + 写文件(第09课) + 异常处理(第10课) + import模块(第11课)
```

---

## 三、生活化引入：开店要用的"现成工具"

开奶茶店，你不会自己造收银机、造秤、造日历——直接买现成的用。Python 也一样：装好 Python，就自带一大批"现成工具"，这就是**标准库**。

- 想知道今天几号、营业了多久 → 用 `datetime`（日历 + 钟表）。
- 想抽个今日特价、造点测试订单 → 用 `random`（抽奖箱）。
- 想算"45 杯原料要买几箱"（2.25 箱要买 3 箱）→ 用 `math`（计算器上的特殊键）。
- 想把报表存到某个文件夹、看看文件夹里有啥 → 用 `os`（文件柜管理员）。

**术语翻译**：

- **标准库（standard library）**：Python 官方随解释器一起[打包](/python-algorithm/12/)给你的模块集合。装好 Python 就能 `import`，不用下载、不用安装。类比：买手机时盒子里自带的充电器。
- **模块（module）**：一个 `.py` 文件，里面装着别人写好的功能，你 `import` 进来就能用（第 11 课已学）。
- **第三方库**：别人开发、需要你自己安装的工具（如 `pandas`、`requests`）。类比：应用商店里另外下载 App。本课只用标准库，不装任何东西。

一句话记住：**标准库 = 买手机自带的；第三方库 = 自己去应用商店装的。**

---

## 四、核心知识讲解

### 4.1 用 import 借用工具（复习第 11 课）

```python
import datetime   # 借日期时间工具箱
```

- `import datetime`：把 `datetime` 这个模块借进来。
- 用的时候写 `datetime.功能()`——前面加模块名，就像"用××牌子的工具"，不会和别的工具重名。

本课四个模块都在文件开头一次性 `import`：

```python
import datetime   # 日期时间：处理年月日、时分秒、时间差
import random     # 随机数：抽签、造测试数据
import math       # 数学：向上取整、开方、圆周率
import os         # 操作系统：路径、文件夹、文件
```

### 4.2 datetime：日期和时间

**它是什么**：Python 管日期和时间的工具箱。
**为什么需要**：算营业时长、给报表盖章日期，总不能自己数日子。
**解决什么问题**：取年月日、算时间差、日期和文字互转。

```python
today = datetime.date(2026, 12, 14)      # 只有日期的对象
print(today)                              # 2026-12-14
print(today.year, today.month, today.day)# 年 月 日分别取出来
```

- `datetime.date(年, 月, 日)`：造一个"只有日期"的对象。本课用固定日期 `2026-12-14`，保证每次运行结果一样、好核对。
- `today.year` / `.month` / `.day`：分别拿到年、月、日。

```python
open_time = datetime.datetime(2026, 12, 14, 9, 30)  # 日期+时间：开门 9:30
close_time = datetime.datetime(2026, 12, 14, 21, 0) # 打烊 21:00
work = close_time - open_time       # 两个时间点相减 → 时间差
print(work)                          # 11:30:00
print(work.total_seconds() / 3600)   # 11.5 小时
```

- `datetime.datetime(年,月,日,时,分)`：造一个"日期+时间"的对象。
- 两个时间点用减号 `-` 相减，得到**时间差**；`work` 显示 `11:30:00`（11 小时 30 分）。
- `work.total_seconds()` 把时间差换成总秒数，除以 3600（1 小时 = 3600 秒）得小时数 `11.5`。

```python
print(today.strftime("%Y年%m月%d日"))  # 2026年12月14日
```

- `strftime`：把日期对象按模板变成文字。`%Y`=四位年、`%m`=两位月、`%d`=两位日。第 11 课见过它，这里用来给报表盖章。

### 4.3 random：随机数

**它是什么**：Python 的"抽奖箱"。
**为什么需要**：抽今日特价、随机造测试数据，都需要"随手一抽"。
**解决什么问题**：从一堆东西里随机挑、生成随机整数。

```python
random.seed(42)                       # 固定种子：每次运行抽到同样的结果
drinks = ["珍珠奶茶", "冰美式", "柠檬水", "热可可"]
special = random.choice(drinks)       # 从列表里随机挑一个
print(special)                        # 珍珠奶茶
count = random.randint(1, 5)          # 随机整数，含两头 1~5
print(count)                          # 1
```

- `random.seed(42)`：**种子**。设了它，随机序列就固定下来——谁运行都抽到同样的结果。教学时方便核对；真实抽奖不要固定种子。类比：洗牌前先按固定的手法，每次洗出一样的牌序。
- `random.choice(列表)`：从列表里随机挑一个元素。
- `random.randint(1, 5)`：随机整数，**含两头**，可能抽到 1 到 5 的任意一个。

### 4.4 math：数学

**它是什么**：Python 的计算器工具箱。
**为什么需要**：备货算箱数时，2.25 箱不能买 2 箱（不够），必须买 3 箱。
**解决什么问题**：向上/向下取整、开方、圆周率等数学运算。

```python
need = 45      # 今天预估卖出 45 杯
per_box = 20   # 原料一箱可做 20 杯
boxes = math.ceil(need / per_box)   # 45/20=2.25 → 买 3 箱
print(boxes)                         # 3
```

- `math.ceil(x)`：**向上取整**。只要有小数就往上进一位——2.25 → 3，意思是"多买一箱才够卖"。
- `math.floor(2.9)`：**向下取整**，直接砍掉小数 → 2。和 ceil 是一对。
- `math.sqrt(9)`：开平方 → 3.0。
- `math.pi`：圆周率 3.1415926…；`round(math.pi, 4)` 保留 4 位 → 3.1416。

**术语翻译**：`ceil` 读"希尔"，像天花板往上顶；`floor` 是地板往下踩。记不住就看单词：ceil≈天花板，floor≈地板。

### 4.5 os / os.path：路径与文件夹

**它是什么**：Python 和操作系统（Windows / Mac）打交道的文件柜管理员。
**为什么需要**：报表要存到指定文件夹，路径不能写死（换台电脑就失效）。
**解决什么问题**：拼路径、判断/创建文件夹、列文件、查文件大小。

```python
base = os.path.dirname(os.path.abspath(__file__))  # 本文件所在文件夹（绝对路径）
report_dir = os.path.join(base, "第13课_报表")     # 拼出子文件夹路径
print(os.path.exists(report_dir))   # 文件夹是否存在 → True/False
if not os.path.exists(report_dir):
    os.makedirs(report_dir)          # 不存在就创建
```

- `__file__`：Python 内置变量，值是"当前这个 `.py` 文件的路径"。
- `os.path.abspath(路径)`：把相对路径变成**绝对路径**（从盘符开头的完整路径）。
- `os.path.dirname(路径)`：取路径的"所在文件夹"部分。
- `os.path.join(目录, 名字)`：**拼路径**。它会自动加正确的斜杠，不用你手写 `\` 或 `/`——换系统也不会错。
- `os.path.exists(路径)`：判断存在吗，返回 `True`/`False`。
- `os.makedirs(路径)`：创建文件夹（连上级一起建）；已存在会报错，所以先用 `exists` 判断。

```python
os.path.getsize(report_path)   # 文件大小，字节数
os.listdir(report_dir)         # 列出文件夹里所有文件/子文件夹，返回列表
```

---

## 五、完整代码

代码位置：`算法/Python/代码/第13课_常用标准库.py`

```python
# -*- coding: utf-8 -*-
"""第13课 · 常用标准库：日期时间、随机数、数学、文件路径。

运行方式：在本文件所在目录执行  python 第13课_常用标准库.py
第一阶段收官课：把前 12 课（变量/循环/函数/列表/文件/异常/模块）接上真实工程场景——
奶茶店「每日营业报表生成器」：自动算出营业时长、抽特价、算备货箱数、拼路径存报表。
"""

import datetime   # 日期时间：处理年月日、时分秒、时间差
import random     # 随机数：抽签、造测试数据
import math       # 数学：向上取整、开方、圆周率
import os         # 操作系统：路径、文件夹、文件

print("=" * 46)
print("奶茶小店 · 常用标准库 · 每日营业报表")
print("=" * 46)

# 【段1】datetime：日期和时间
# datetime.date(年, 月, 日) 造一个「只有日期」的对象；用固定日期保证课程输出可核对
print("\n【1】datetime 日期时间")
today = datetime.date(2026, 12, 14)
print("  今天是：", today)
print("  年/月/日：", today.year, "/", today.month, "/", today.day)
# datetime.datetime(年,月,日,时,分) 造一个「日期+时间」的对象
open_time = datetime.datetime(2026, 12, 14, 9, 30)
close_time = datetime.datetime(2026, 12, 14, 21, 0)
work = close_time - open_time          # 两个时间点相减 → 得到时间差
print("  营业时间差：", work)          # 减法结果是 11:30:00
print("  营业小时数：", work.total_seconds() / 3600)
# strftime 把日期按指定格式变成文字（第11课见过）；%Y年%m月%d日 是格式模板
print("  格式化日期：", today.strftime("%Y年%m月%d日"))

# 【段2】random：随机数
print("\n【2】random 随机数")
random.seed(42)                       # 固定「种子」：每次运行抽到同样的结果，方便核对
drinks = ["珍珠奶茶", "冰美式", "柠檬水", "热可可"]
special = random.choice(drinks)       # choice：从列表里随机挑一个
print("  今日特价：", special)
count = random.randint(1, 5)          # randint：随机整数，含两头 1~5
print("  抽中的试喝杯数：", count)

# 【段3】math：数学
print("\n【3】math 数学")
need = 45                             # 今天预估卖出 45 杯
per_box = 20                          # 原料一箱可做 20 杯
boxes = math.ceil(need / per_box)     # ceil 向上取整：45/20=2.25 → 买 3 箱才够
print("  需要", need, "杯，每箱", per_box, "杯 → 买", boxes, "箱")
print("  向下取整 floor(2.9)：", math.floor(2.9))
print("  开平方 sqrt(9)：", math.sqrt(9))
print("  圆周率 pi：", round(math.pi, 4))

# 【段4】os / os.path：路径与文件夹
print("\n【4】os 文件路径")
base = os.path.dirname(os.path.abspath(__file__))   # 本文件所在文件夹（绝对路径）
report_dir = os.path.join(base, "第13课_报表")      # 拼出子文件夹路径，不用手写斜杠
print("  当前脚本目录：", base)
print("  报表文件夹路径：", report_dir)
print("  文件夹已存在？", os.path.exists(report_dir))  # exists 判断存在与否
if not os.path.exists(report_dir):
    os.makedirs(report_dir)                           # 不存在就创建，已存在则跳过
    print("  已创建报表文件夹")
print("  创建后存在？", os.path.exists(report_dir))

# 【段5】综合实战：每日营业报表生成器（把前 12 课能力串起来）
print("\n【5】综合实战：每日营业报表生成器")

# 用函数算营业额（第06课函数）
orders = [("珍珠奶茶", 12, 2), ("冰美式", 10, 1), ("柠檬水", 8, 3)]
def total_sales(items):
    """items 里每项是 (名字, 单价, 杯数)，返回总营业额。"""
    total = 0
    for name, price, qty in items:
        total += price * qty
    return total

revenue = total_sales(orders)

# 用列表攒行，最后一次性写入（第07课列表）
lines = []
lines.append("奶茶小店 · 每日营业报表")
lines.append("营业日期：" + today.strftime("%Y-%m-%d"))
lines.append("营业时长：" + str(work))
lines.append("今日特价：" + special + "，试喝 " + str(count) + " 杯")
lines.append("备货计划：" + str(need) + " 杯 = " + str(boxes) + " 箱")
lines.append("今日营业额：" + str(revenue) + " 元")

# 写文件 + 异常处理 + 读回验证（第09课文件操作、第10课异常处理）
report_path = os.path.join(report_dir, "营业报表.txt")
try:
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  报表已保存：", report_path)
    print("  文件大小：", os.path.getsize(report_path), "字节")
    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()
    print("  读回的行数：", len(content.splitlines()))
    for line in content.splitlines():
        print("   |", line)
except OSError as e:
    print("  写或读报表出错：", e)

# 【段6】os.listdir：看看文件夹里有什么（了解）
print("\n【6】os.listdir 列出文件夹内容")
files = os.listdir(report_dir)
print("  报表文件夹里的文件：", files)

print("=" * 46)
```

**运行命令**（在 `算法/Python/代码` 目录下）：

```bash
cd 算法/Python/代码
python 第13课_常用标准库.py
```

---

## 六、逐段代码解析

| 段落 | 用到什么 | 作用 | 关联旧课 |
|---|---|---|---|
| 段1 | `datetime.date` / `datetime.datetime` / 相减 / `strftime` | 取日期、算营业时长、日期变文字 | 第 02 课变量、第 11 课 strftime |
| 段2 | `random.seed` / `choice` / `randint` | 抽特价、抽试喝杯数 | 第 07 课列表 |
| 段3 | `math.ceil` / `floor` / `sqrt` / `pi` | 算备货箱数与数学运算 | 第 03 课运算符 |
| 段4 | `os.path.abspath/dirname/join/exists`、`os.makedirs` | 拼路径、建文件夹 | 第 11 课 import |
| 段5 | 函数 + 列表 + 文件 + 异常 + `os` | 综合成营业报表生成器 | 第 06/07/09/10 课 |
| 段6 | `os.listdir` | 列出文件夹内容 | 第 07 课列表 |

**关键解析**：

1. **为什么用固定日期和固定种子？** `today = datetime.date(2026,12,14)` 和 `random.seed(42)` 让每次运行结果完全一样。教学阶段这样做，你才拿课程文档逐字对照；真实项目里日期该用 `date.today()`，抽奖不该固定种子。

2. **`work = close_time - open_time` 为什么能相减？** 两个 `datetime` 对象相减，Python 自动返回一个"时间差"对象，直接 `print` 显示 `11:30:00`。`.total_seconds()` 把它变成秒数，再除以 3600 就是小时。

3. **报表为什么要 `os.path.join` 拼路径？** 如果写死 `"E:\\xxx\\报表"`，换台电脑或换个盘就找不到。用 `abspath(__file__)` 先找到"这个脚本在哪"，再 `join` 上子文件夹名，程序搬到哪都能跑。

4. **`try...except OSError` 兜什么？** 写文件、读文件都有可能在系统层面出错（磁盘满、没权限、路径被占用）。用 `OSError` 一次性兜住这类操作系统错误，让程序"出错也不崩，只提示"（第 10 课思想）。

5. **综合段怎么串起前 12 课？** `total_sales` 是函数（第 6 课），`orders` 和 `lines` 是列表/元组（第 7 课），`str` 拼接是[字符串](/python-algorithm/17/)（第 8 课），`with open` 写文件（第 9 课），`try/except` 兜错（第 10 课），`import datetime` 等是模块（第 11 课）——这就是"把学过的工具一起用"。

---

## 七、复杂度分析

本课以"用模块"为主，不讲算法复杂度推导，只给直觉：

| 操作 | 时间直觉 | 说明 |
|---|---|---|
| `datetime` 取字段、算差 | O(1) | 拿年月日、相减都是固定几步 |
| `random.choice` / `randint` | O(1) | 抽一个随机数跟列表多长基本无关 |
| `math.ceil` / `floor` / `sqrt` | O(1) | 一次数学运算 |
| `os.path.join` / `exists` | O(1) | 拼字符串、问一句"在不在" |
| `os.makedirs` / `getsize` / `listdir` | 看磁盘/文件系统 | 要真去访问硬盘，比内存运算慢一些 |

**要点**：`import` 模块本身有一点点加载开销，但只发生一次；真正常见的性能瓶颈在读写文件和大量循环，不在这些标准库函数。以后学 `timeit`、`cProfile` 再实测，别凭感觉判断快慢。

---

## 八、本机运行结果（真实执行，逐字核对）

`cd 算法/Python/代码` 后执行 `python 第13课_常用标准库.py`，退出码 **0**，真实输出：

```
==============================================
奶茶小店 · 常用标准库 · 每日营业报表
==============================================

【1】datetime 日期时间
  今天是： 2026-12-14
  年/月/日： 2026 / 12 / 14
  营业时间差： 11:30:00
  营业小时数： 11.5
  格式化日期： 2026年12月14日

【2】random 随机数
  今日特价： 珍珠奶茶
  抽中的试喝杯数： 1

【3】math 数学
  需要 45 杯，每箱 20 杯 → 买 3 箱
  向下取整 floor(2.9)： 2
  开平方 sqrt(9)： 3.0
  圆周率 pi： 3.1416

【4】os 文件路径
  当前脚本目录： E:\WorkBuddy AI\spaces\2026_12_09_08-19-29\算法\Python\代码
  报表文件夹路径： E:\WorkBuddy AI\spaces\2026_12_09_08-19-29\算法\Python\代码\第13课_报表
  文件夹已存在？ True
  创建后存在？ True

【5】综合实战：每日营业报表生成器
  报表已保存： E:\WorkBuddy AI\spaces\2026_12_09_08-19-29\算法\Python\代码\第13课_报表\营业报表.txt
  文件大小： 187 字节
  读回的行数： 6
   | 奶茶小店 · 每日营业报表
   | 营业日期：2026-12-14
   | 营业时长：11:30:00
   | 今日特价：珍珠奶茶，试喝 1 杯
   | 备货计划：45 杯 = 3 箱
   | 今日营业额：58 元

【6】os.listdir 列出文件夹内容
  报表文件夹里的文件： ['营业报表.txt']
==============================================
```

生成的报表文件 `第13课_报表/营业报表.txt` 内容（6 行）：

```
奶茶小店 · 每日营业报表
营业日期：2026-12-14
营业时长：11:30:00
今日特价：珍珠奶茶，试喝 1 杯
备货计划：45 杯 = 3 箱
今日营业额：58 元
```

**结果核对**：营业额 58 元 = 珍珠奶茶 12×2 + 冰美式 10×1 + 柠檬水 8×3 = 24+10+24；备货 45 杯 → `ceil(45/20)=3` 箱；营业时长 21:00−9:30 = 11:30。全部自洽。

> 说明：第一次运行时 `第13课_报表` 文件夹不存在，`os.makedirs` 会创建它并打印"已创建报表文件夹"；此后文件夹已存在，就跳过创建（输出如上，显示"文件夹已存在？True"）。两种情形都正确。

---

## 九、实际应用场景

| 模块 | 真实用途 |
|---|---|
| `datetime` | 账单日期、日志记录时间、算会员有效期、定时任务的启动时间 |
| `random` | 抽奖活动、验证码、随机抽样、造测试数据、游戏 |
| `math` | 财务向上取整备货、图形计算、统计里的开方与对数 |
| `os` | 批量整理文件、按日期建文件夹、找某个目录下的所有报表、跨平台路径处理 |

本课报表生成器本身就是一个能用的小工具雏形：改改 `orders` 数据、接上真实文件，就能给小店每天自动出报表。第二阶段的文件批量处理、日志分析项目都是这个思路的延伸。

---

## 十、常见错误与解决方法（本机实测，退出码 1）

**错误 1：模块名拼错 → `ModuleNotFoundError`**

```bash
python -c "import datetim"
```

```
ModuleNotFoundError: No module named 'datetim'
```

- **原因**：把 `datetime` 打成 `datetim`，Python 找不到这个模块。
- **解决**：模块名逐字核对；标准库名字记不准就查官方文档。

**错误 2：从空列表抽签 → `IndexError`**

```bash
python -c "import random; random.choice([])"
```

```
IndexError: Cannot choose from an empty sequence
```

- **原因**：`random.choice([])` 里列表是空的，没东西可抽。
- **解决**：抽签前先确认列表非空；可能为空时先判断 `if drinks:` 再抽。

**错误 3：给 math 函数传文字 → `TypeError`**

```bash
python -c "import math; math.ceil('20')"
```

```
TypeError: must be real number, not str
```

- **原因**：`'20'` 是文字（字符串），`math.ceil` 要的是数字。注意 Python 不会自动把数字文字转成数字。
- **解决**：先转换——`math.ceil(float('20'))` 或 `math.ceil(int('20'))`（第 02 课类型转换）。

**共性提醒**：`import` 拼错、传错类型、空容器操作，是新手用标准库最高频的三类错。看到报错先读最后一行——它直接告诉你"错在哪、什么类型"。

---

## 十一、本课重点回顾

1. **标准库** = Python 装好就自带、不用安装的工具；和要另外装的第三方库区分开。
2. `import 模块名`，用 `模块名.功能()` 调用；模块名逐字写对。
3. `datetime`：取年月日（`date`）、算时间差（两个 `datetime` 相减）、`strftime` 变文字。
4. `random`：`seed` 固定结果方便核对、`choice` 抽一个、`randint(a,b)` 含两头。
5. `math`：`ceil` 向上取整（备货多买）、`floor` 向下取整、`sqrt` 开方、`pi` 圆周率。
6. `os`：`join` 拼路径、`exists` 判断、`makedirs` 建文件夹、`getsize` 查大小、`listdir` 列文件。
7. 综合案例把第 6—11 课串起来：函数算账、列表攒行、字符串拼接、写文件、异常兜底、模块借用。
8. 三类高频错误：`ModuleNotFoundError` / `IndexError` / `TypeError`。

---

## 十二、课后练习（今天动手做）

极简任务，复制到代码末尾或新文件运行，观察结果：

1. **改日期**：把 `today = datetime.date(2026, 12, 14)` 改成你自己的生日，重跑，看报表"营业日期"变了没。
2. **换种子**：把 `random.seed(42)` 改成 `random.seed(7)`，重跑，看"今日特价"和"试喝杯数"变成什么。再改回 42，确认结果又变回珍珠奶茶——这就是种子的作用。
3. **加一列订单**：在 `orders` 列表里加一项你喜欢的饮品，比如 `("红豆奶茶", 11, 4)`，重跑，看营业额从 58 变成多少（答案：58+44=102）。
4. **抄报错**：单独运行 `python -c "import math; math.ceil('abc')"`，把最后一行报错原文抄写一遍。
5. **自测 3 题**：
   - 标准库和第三方库的区别是什么？（提示：自带 vs 另装）
   - `math.ceil(2.25)` 得几？`math.floor(2.9)` 得几？（答案：3、2）
   - 为什么 `os.path.join` 比手写 `"文件夹\\文件.txt"` 好？（提示：自动加对斜杠、跨平台）

<details>
<summary>参考答案（做完再看）</summary>

1. 标准库装好 Python 就有、不用安装；第三方库要自己下载安装。
2. `math.ceil(2.25)=3`（向上），`math.floor(2.9)=2`（向下）。
3. `os.path.join` 自动用当前系统的路径分隔符拼接，Windows 用反斜杠、Mac/Linux 用正斜杠，程序换平台也不用改路径字符串。

</details>

---

## 十三、下一课预告

第一阶段到此收官——你已经能从变量、循环、函数一路写到面向对象，再用标准库拼出实用小工具。

**第 14 课进入第二阶段：数据结构与算法基础**，从「算法的基本概念」开始：什么是算法、怎么衡量一个算法好不好、为什么同样的任务不同写法快慢差很多。为后面的时间复杂度、数组、链表、查找排序打底。

下一课见。