---
title: "第14课｜批量处理 Excel：45 行台账 → 一张能交差的月报"
url: "/py-tech-stack/14-excel/"
slug: "14-excel"
date: 2026-12-09T00:00:07+08:00
description: "本课定位：Python 实战②。第 12—13 课你处理的是「文件的名字」，今天处理「文件里的数字」。这是职场里需求量最大的一类自动化：把三张别人发来的表，合成一张老板要的表。 上一课回顾：第 13 课你把批量重命名升级…"
categories:
  - Python技术栈
tags:
  - Excel
  - Python技术栈
lesson: 14
---

> **本课定位**：Python 实战②。第 12—13 课你处理的是「文件的名字」，今天处理「文件里的数字」。这是职场里需求量最大的一类自动化：**把三张别人发来的表，合成一张老板要的表。**
>
> **上一课回顾**：[第 13 课](/py-tech-stack/13/)你把[批量重命名](/py-tech-stack/13/)升级到了 v2.0——`os.walk` 递归、按日期建目录、撞名避让、`--go` 干跑、[日志](/py-tech-stack/33/)回滚。那套「先算后做、留日志、交差前自检」的习惯，今天一字不改地搬过来用。
>
> **本课新东西**：第一个第三方库 `openpyxl`（要用 `pip install` 装）。之前 13 课用的 `os`、`json`、`sys` 都是 Python 自带的标准库，装了 Python 就有。`openpyxl` 不是——它得单独装。这是今天第一个坎。
>
> **本课路线**：搞懂 Excel 的三层结构 → 装库（pip）→ 拆 10 个零件 → 补 4 个数学公式 → 造 45 行假数据 → 写 100 行报表程序 → 回读自检 → 作业 + 自测。

---

## 一、生活化引入：月底那三张表

月底最后一天，店长把三个门店的销售台账发给你，微信上是三个文件：

```
城东店.xlsx    城西店.xlsx    城南店.xlsx
```

老板在群里说一句：「明早九点前，给我一张汇总，我要看哪个店在掉。」

你现在怎么做？大概率是这样：

1. 打开城东店.xlsx，Ctrl+A 全选，复制。
2. 新建一个表，粘贴。
3. 打开城西店.xlsx，Ctrl+A，复制，粘贴到刚才那张表下面。
4. 打开城南店.xlsx，重复。
5. 手工拉一列「小计 = 数量×单价」，往下拖 45 行。
6. 手工写 SUMIF 求每个店的合计。
7. 手工算占比、算增长率。
8. 调格式：加粗、填色、标红。

**45 行数据，熟手 25 分钟。** 三个店是这样，三十个店呢？八小时。

更麻烦的不是慢，是**这三个坑**：

| 坑 | 具体表现 | 后果 |
|---|---|---|
| 粘贴错位 | 三个表列顺序不一样，城西店的「单价」粘到了「数量」列 | 数字全错，但看起来很正常 |
| 漏行 | 城南店最后一行没选中（因为下面有个空行） | 少算一笔，合计对不上，你还找不到哪少了 |
| 下个月重来 | 所有手工步骤再走一遍，一个都不能省 | 每月固定消耗半天，且每次错的地方不一样 |

程序化之后是这样：

```
双击 run.bat（或敲一行命令）→ 3 秒 → 报表.xlsx 生成
```

三秒，零错位，下个月换掉三个文件再跑一次，代码一个字不改。

**这就是今天要拿到手的东西。** 不是「学会 openpyxl 的 20 个[函数](/py-tech-stack/08-def/)」，是「月底那半天，变成 3 秒」。

先把今天会反复出现的词翻译成人话，后面看到就不慌：

| 代码里的词 | 生活翻译 |
|---|---|
| `workbook`（工作簿） | 一整个 `.xlsx` 文件，就是一本账本 |
| `worksheet`（工作表） | 账本里的一张纸，底下那些「Sheet1」「门店汇总」标签 |
| `cell`（单元格） | 纸上的一格，比如 `B3` |
| `load_workbook` | 把账本从抽屉里拿出来翻开 |
| `iter_rows` | 手指顺着行一行一行往下划 |
| `append` | 在最后一行下面接着写一行 |
| `number_format` | 告诉 Excel「这格是钱，显示成 8,061.50」 |
| `pip` | Python 的「应用商店」，装第三方库用的 |
| 第三方库 | 别人写好的工具箱，不是 Python 自带，得自己装 |

---

## 二、先搞懂 Excel 的三层楼（不懂这个，代码一定写错）

写代码操作 <mark class="term-hl">Excel</mark> 之前，脑子里必须有一张结构图。Excel 文件是**三层**：

```
门店销售月报_2026-11.xlsx        ← 第 1 层：工作簿 workbook（整个文件）
├── 门店汇总                      ← 第 2 层：工作表 worksheet（底下那个标签页）
│   ├── A1: "门店"                ← 第 3 层：单元格 cell
│   ├── B1: "明细条数"
│   └── A2: "城东店"
├── 商品排行
└── 合并明细
```

对应到代码，就是三个词：`wb`（工作簿）、`ws`（工作表）、`cell`（单元格）。今天所有代码都是在这三层之间上下移动。

### 2.1 单元格地址 `B3` 是怎么来的

Excel 的格子地址是「**先列后行**」：`B3` = 第 B 列、第 3 行。

- 列用**字母**：A、B、C……Z、AA、AB
- 行用**数字**：1、2、3……

### 2.2 第一个大坑：Excel 从 1 开始数，Python 从 0 开始数

这是本课最容易错的地方，必须现在记住。

| | 第一个 | 第二个 |
|---|---|---|
| Excel 的格子 | `A1` | `A2` |
| Python 的列表 | `rows[0]` | `rows[1]` |

**所以：Excel 的「第 2 行」= 表头下面第一行数据 = Python 里的 `min_row=2`。**

你打开表格看到表头在第 1 行，数据从第 2 行开始。代码里写 `min_row=2` 就是「从第 2 行开始读」，跳过表头。**不用减 1**——`openpyxl` 的行号跟你在 Excel 里看到的一模一样。这一点跟列表索引不同，是它体贴的地方。

### 2.3 第二个大坑：`xlsx` 不是普通文本文件

`.txt` 你能用记事本打开看懂。`.xlsx` 用记事本打开是一堆乱码。

为什么？因为 `.xlsx` 本质是个**压缩包**（zip），里面装了一堆 XML 文件。所以：

- 不能用 `open("表.xlsx")` 直接读，读出来是乱码。
- 必须用 `openpyxl` 这种「懂 xlsx 结构」的工具去拆包。
- 把 `.txt` 改名成 `.xlsx` 也没用，程序会报 `BadZipFile`（后面报错表里有）。

**记住一句话：`.xlsx` 是压缩包，不是文本。所以必须有专门的库。**

---

## 三、第一个第三方库：`pip install` 到底在干什么

### 3.1 标准库 vs 第三方库

Python 装好之后自带一堆库，叫**标准库**。前 13 课你用的全是标准库：

| 库 | 干什么 | 哪课的 |
|---|---|---|
| `print`、`len`、`round` | 内置函数，连 [import](/py-tech-stack/12-import/) 都不用 | 第 1、2 课 |
| `os` | 管文件和文件夹 | 第 12、13 课 |
| `json` | 存结构化数据 | 第 10 课 |
| `sys` | 读命令行参数 | 第 13 课 |
| `datetime` | 处理日期时间 | 第 13 课 |

标准库的特点：**装了 Python 就有，`import` 一下直接能用。**

`openpyxl` 不在这张表里。它是**第三方库**——全世界某个程序员写好、发到网上的工具箱。要用，得先从网上下载装到你的电脑上。

### 3.2 `pip` 是什么

`pip` 是 Python 自带的「应用商店命令行版」。你敲一句，它去网上把库下载下来，塞进 Python 的 `site-packages` 文件夹，以后 `import` 就能找到。

安装命令（在命令行里敲，不是在 Python 里敲）：

```
python -m pip install openpyxl
```

拆开看这四个部分：

| 部分 | 意思 |
|---|---|
| `python` | 用哪个 Python（装了多个版本时很重要） |
| `-m pip` | 「用 Python 去运行 pip 这个模块」。写 `python -m pip` 比直接写 `pip` 稳，因为它保证用的是**同一个** Python |
| `install` | 装 |
| `openpyxl` | 装什么（库的名字，全小写，没有空格） |

### 3.3 国内网络必须加镜像源

`pip` 默认去 `pypi.org` 下载，这个服务器在国外。国内经常慢到超时，或者直接 SSL 报错。

本机实测（真实输出）：

```
C:\...>python -m pip install openpyxl
Requirement already satisfied: openpyxl in c:\users\administrator\...\site-packages (3.1.5)
Requirement already satisfied: et-xmlfile in c:\users\administrator\...\site-packages (from openpyxl) (2.0.0)
Could not fetch URL https://pypi.org/simple/pip/: There was a problem confirming the ssl certificate:
HTTPSConnectionPool(host='pypi.org', port=443): Max retries exceeded ... SSLError(SSLEOFError(8, ...))
```

看最后那行 `Could not fetch URL` —— 这就是「连不上国外服务器」。

**解决办法：加 `-i` 参数换国内镜像源。**

```
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple openpyxl
```

`-i` 就是「index，去哪儿找」。常用的国内镜像：

| 镜像 | 地址 |
|---|---|
| 清华（推荐） | `https://pypi.tuna.tsinghua.edu.cn/simple` |
| 阿里云 | `https://mirrors.aliyun.com/pypi/simple` |
| 中科大 | `https://pypi.mirrors.ustc.edu.cn/simple` |

加了镜像源的真实输出：

```
Looking in indexes: https://pypi.tuna.tsinghua.edu.cn/simple
Requirement already satisfied: openpyxl in c:\users\administrator\...\site-packages (3.1.5)
Requirement already satisfied: et-xmlfile in ...\site-packages (from openpyxl) (2.0.0)
```

第一行 `Looking in indexes` 就是在告诉你「我现在去清华源找了」。后面 `Requirement already satisfied` = **已经装过了，不用再装**。

> **本机说明**：这台电脑上 `openpyxl 3.1.5` 已经装好了，所以上面显示的是 `already satisfied`。你第一次装的时候会看到 `Downloading...`、`Installing collected packages...`、`Successfully installed openpyxl-3.1.5` 这样的进度条，最后一行是 `Successfully installed`，那就成功了。

### 3.4 装完怎么验证

两条命令，任选：

```
python -c "import openpyxl; print(openpyxl.__version__)"
```

```
python -m pip show openpyxl
```

第二条的真实输出：

```
Name: openpyxl
Version: 3.1.5
Summary: A Python library to read/write Excel 2010 xlsx/xlsm files
Home-page: https://openpyxl.readthedocs.io
Author: See AUTHORS
```

`Version: 3.1.5` —— 装好了，版本 3.1.5。

**如果报 `ModuleNotFoundError: No module named 'openpyxl'`，只有一个原因：没装成功，或者装到了另一个 Python 上。** 见后面的报错急救表第 1 条。

### 3.5 一个必须知道的坑：装了多个 Python

如果你电脑上有 Python 3.9 和 3.10 两个版本，你在命令行敲 `pip install openpyxl`，可能装到了 3.9；但你双击 `.py` 文件运行时用的是 3.10，于是照样报 `ModuleNotFoundError`。

**解法**：永远用 `python -m pip install ...` 的形式，并且确认 `python` 命令指向的就是你运行代码的那个。查一下：

```
python -c "import sys; print(sys.executable)"
```

它打印出来的路径，就是当前 `python` 命令对应的解释器。装库和运行，必须用同一个。

---

## 四、十个零件，一个一个拆

下面每一段都来自 `code/` 里的真实文件，本机 Python 3.10 + openpyxl 3.1.5 实跑，输出就是真输出。

### 零件 1：`load_workbook`——把账本翻开

```python
from openpyxl import load_workbook

wb = load_workbook("销售数据/城东店.xlsx", read_only=True)
```

| 部分 | 意思 |
|---|---|
| `from openpyxl import load_workbook` | 从 openpyxl 这个工具箱里，只取出 `load_workbook` 这一件 |
| `load_workbook(...)` | 打开一个 xlsx，返回「工作簿对象」 |
| `read_only=True` | 只读模式：不把整个文件读进内存，几万行也不卡 |

`read_only=True` 的两个副作用要记住：

1. **读得快、省内存**，适合「只读不算格式」的场景。
2. **用完必须 `wb.close()`**，不然文件一直被占着，你想再删它就删不掉。

写报表的时候不能用 `read_only=True`（因为要改格式），这时候直接 `load_workbook(path)` 就行。

### 零件 2：`wb.sheetnames` / `wb["表名"]` / `wb.active`

```python
print(wb.sheetnames)        # 这个文件里有几张表
ws = wb["销售明细"]          # 按名字取表
```

真实输出：

```
这个文件里有几张表： ['销售明细']
表名： 销售明细
```

三个东西的区别：

| 写法 | 拿到什么 | 什么时候用 |
|---|---|---|
| `wb.sheetnames` | 一个列表，装着所有表名 | 不知道表叫什么，先看一眼 |
| `wb["销售明细"]` | 指定名字的那张表 | 表名固定时，**最推荐** |
| `wb.active` | 当前激活的那张表 | 新建文件时（只有一张表） |

**表名写错会报 `KeyError`**，这是本课高频错误，见报错表第 3 条。

### 零件 3：`max_row` / `max_column`——这张表有多大

```python
print("一共几行：", ws.max_row)
print("一共几列：", ws.max_column)
```

真实输出：

```
一共几行： 16
一共几列： 4
```

16 行 = 1 行表头 + 15 行数据。4 列 = 日期、商品、数量、单价。

**注意 `max_row` 的一个坑**：如果你曾经在第 100 行随便点过一个空格又删掉内容，`max_row` 可能变成 100，中间全是 `None`。所以读到 `None` 要跳过（主程序里就写了这个防御）。

### 零件 4：取单个格子——`ws["A1"]` 和 `ws.cell()`

```python
print("A1 格子：", ws["A1"].value)
print("第 2 行第 2 列：", ws.cell(row=2, column=2).value)
```

真实输出：

```
A1 格子： 日期
第 2 行第 2 列： 保温杯
```

两种写法完全等价：

| 写法 | 特点 | 适合 |
|---|---|---|
| `ws["B3"].value` | 短，像 Excel 地址 | 位置固定、写死的地方（比如表头） |
| `ws.cell(row=3, column=2).value` | 行列都是数字，能用[变量](/py-tech-stack/01/) | 循环里、要算位置的地方 |

**为什么必须写 `.value`？** 因为 `ws["A1"]` 拿到的是「格子对象」（带着字体、颜色、边框一大堆信息），`.value` 才是格子里那个值。忘了写 `.value`，你打印出来的是 `<Cell 'Sheet1'.A1>`，不是内容。

### 零件 5：`iter_rows`——本课最核心的一招

一行一行往下读，是处理表格 90% 的工作。最顺手的写法：

```python
for d, name, qty, price in ws.iter_rows(min_row=2, values_only=True):
    print(d, name, qty, price)
```

真实输出（前 3 行）：

```
2026-11-03 保温杯 12 89
2026-11-03 雨伞 8 45
2026-11-05 保温杯 6 89
```

参数解释：

| 参数 | 意思 |
|---|---|
| `min_row=2` | 从第 2 行开始（跳过表头） |
| `values_only=True` | 只要值，不要格子对象。**一定要加**，不然每行拿到的是 4 个 Cell 对象，还得一个个 `.value` |

**最妙的地方**：`for d, name, qty, price in ...` 这一行直接把一行的 4 个值拆给了 4 个变量。这叫「解包」（unpacking），你在第 8 课学函数返回多个值时见过。

它等价于：

```python
for row in ws.iter_rows(min_row=2, values_only=True):
    d = row[0]
    name = row[1]
    qty = row[2]
    price = row[3]
```

**列数变了怎么办？** 如果你给表加了一列，解包就会报 `ValueError: too many values to unpack`。所以主程序里我用的是「按位置命名」的写法配合固定列结构——**表格结构变了，代码必须跟着改**，这是无法避免的，但至少报错会立刻告诉你。

### 零件 6：读出来的到底是什么类型

这是第二个大坑。Excel 里没有「整数」和「小数」的区分，只有「数字」。`openpyxl` 读出来的时候会自己判断：

```python
print("B2 的值 =", ws["B2"].value, "类型 =", type(ws["B2"].value).__name__)
print("C2 的值 =", ws["C2"].value, "类型 =", type(ws["C2"].value).__name__)
print("D2 的值 =", ws["D2"].value, "类型 =", type(ws["D2"].value).__name__)
```

真实输出：

```
B2 的值 = 保温杯 类型 = str
C2 的值 = 12 类型 = int
D2 的值 = 89 类型 = int
```

注意 **D2 是 `89`，不是 `89.0`**。我在造数据的时候明明写的是 `89.0`，存进 Excel 再读出来就变成了整数 `89`。

**为什么？** 因为 Excel 单元格里只存「数字 89」，不存「这是 float 还是 int」。`openpyxl` 读的时候看到没有小数部分，就给你 `int`。

这带来两个后果：

1. **好事**：数字能直接算，不用像第 9 课读 txt 那样先 `float()`。
2. **要注意**：`89` 和 `89.0` 在 Python 里 `==` 是 `True`，做乘法结果一样。但如果你的代码写 `if price == "89"`（字符串），永远不成立——因为它是数字不是文字。

再看日期。如果你的 Excel 单元格是**真正的日期格式**（不是文字），读出来是 `datetime` 对象：

```
A3 日期： datetime.datetime(2026, 11, 3, 0, 0) datetime
```

要变成 `2026-11-03` 这种文字，得用第 13 课学过的 `strftime`：

```python
d.strftime("%Y-%m-%d")     # datetime(2026,11,3) → "2026-11-03"
```

**本课的假数据里日期是文字**（`"2026-11-03"` 带引号），所以读出来还是字符串，不用转。真实工作里两种都会遇到，看到 `datetime.datetime(...)` 别慌，那是日期对象。

空单元格读出来是 `None`：

```
空单元格 → None（类型 NoneType）
```

`None` 参与乘法会报 `TypeError`，这是报错表第 5 条。

### 零件 7：`Workbook()` / `append` / `save`——从零造一张表

```python
from openpyxl import Workbook

wb = Workbook()              # 新建一个工作簿（内存里，还没存盘）
ws = wb.active               # 拿到默认那张表
ws.title = "本月概览"         # 给它改个名

ws.append(["门店", "销售额", "增长率"])   # 写表头，一次一整行
ws.append(["城东店", 8061.5, 0.182])    # 写一行数据
ws.append(["城西店", 9235.0, 0.239])

wb.save("小试牛刀.xlsx")      # 存盘！不 save 等于白干
```

真实输出：

```
已生成 小试牛刀.xlsx，共 4 行
```

三个要点：

1. **`Workbook()` 是「新建」，`load_workbook()` 是「打开已有的」。** 别混。
2. **`append` 只能往最后一行后面加**，不能插在中间。想插中间得用 `ws.insert_rows(位置)` 再写。
3. **不 `save` 就什么都没有。** 程序跑完屏幕上有输出，但文件没生成——十有八九是忘了 `wb.save(...)`。

`append` 的另一个好处：传一个列表，它自动按列铺开。`ws.append([1,2,3])` = A 列 1、B 列 2、C 列 3。

### 零件 8：样式三件套——`Font` / `PatternFill` / `Alignment`

Excel 报表要「能交差」，光有数字不行，得好看。`openpyxl` 的样式都是「造一个样式对象，赋给格子」：

```python
from openpyxl.styles import Font, PatternFill, Alignment

head_font = Font(bold=True, color="FFFFFF", size=11)      # 加粗 + 白字 + 11 号
head_fill = PatternFill("solid", fgColor="1D4ED8")        # 纯色填充，深蓝
center = Alignment(horizontal="center", vertical="center") # 水平垂直都居中

for cell in ws[1]:          # ws[1] = 第 1 行的所有格子
    cell.font = head_font
    cell.fill = head_fill
    cell.alignment = center
```

| 对象 | 管什么 | 常用参数 |
|---|---|---|
| `Font` | 字体 | `bold=True` 加粗、`color="C00000"` 红字、`size=14` 字号 |
| `PatternFill` | 背景色 | 第一个参数固定写 `"solid"`，`fgColor="1D4ED8"` 是颜色 |
| `Alignment` | 对齐 | `horizontal="center"`、`vertical="center"`、`wrap_text=True` 自动换行 |
| `Border` + `Side` | 边框 | 见零件 9 |

**颜色是 6 位十六进制**，跟网页颜色一样：`"1D4ED8"` 深蓝、`"C00000"` 深红、`"F1F5F9"` 浅灰、`"FFFFFF"` 白。

一个小技巧：`ws[1]` 直接就是「第 1 行的所有格子」，可以 `for cell in ws[1]` 遍历。`ws[1]` 等价于 `ws["1:1"]`。

### 零件 9：`Border` + `Side`——加细边框

```python
from openpyxl.styles import Border, Side

thin = Side(style="thin", color="BFBFBF")        # 一根细线，浅灰
box = Border(left=thin, right=thin, top=thin, bottom=thin)   # 四条边都用它

for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=3):
    for cell in row:
        cell.border = box
```

`Side` 是「一条边」，`Border` 是「四条边凑一起」。必须先造 `Side` 再造 `Border`，不能直接给 `Border` 传字符串。

### 零件 10：`number_format`——让 8061.5 显示成 8,061.50

**这是本课最值钱的一个知识点。** 因为新手最容易把「格式化」和「改数值」搞混。

```python
ws.cell(row=r, column=2).number_format = "#,##0.00"
ws.cell(row=r, column=3).number_format = "0.0%"
```

| 格式代码 | 效果 | 例子 |
|---|---|---|
| `#,##0.00` | 千分位 + 两位小数 | `8061.5` → `8,061.50` |
| `0.0%` | 显示成百分比，一位小数 | `0.182` → `18.2%` |
| `+0.0%;-0.0%;0.0%` | 正数带 `+`，负数带 `-` | `0.182` → `+18.2%`，`-0.0698` → `-7.0%` |
| `0` | 整数 | `89.0` → `89` |

**关键理解：`number_format` 只改「看起来什么样」，不改「实际是多少」。**

`0.182` 加了 `0.0%` 格式，格子里显示 `18.2%`，但它的值**仍然是 0.182**。你用 `openpyxl` 再读回来，拿到的还是 `0.182`。

这跟第 11 课的 `strip()` 一个道理：**显示层和存储层是两件事。** 你在 Excel 里看到 `18.2%`，那是 Excel 帮你画的，底层是 0.182。

所以：**算的时候用小数（0.182），显示的时候用格式（18.2%）。** 千万别自己 `round(x*100, 1)` 再拼个 `"%"` 字符串——那样格子里就是文字了，Excel 没法再拿它算。

### 附赠零件：`freeze_panes` / `column_dimensions` / `merge_cells` / `auto_filter`

这四个是「让人用得舒服」的小功能，各一行代码：

```python
ws.freeze_panes = "A2"                       # 冻结首行：往下滚表头不跑
ws.column_dimensions["A"].width = 12         # A 列宽 12 个字符
ws.merge_cells("A1:I1")                      # 把 A1 到 I1 合成一格做大标题
ws.auto_filter.ref = "A1:F46"                # 给这块加筛选按钮（下拉小箭头）
```

| 功能 | 效果 | 代码 |
|---|---|---|
| 冻结窗格 | 滚到第 40 行，表头还在顶上 | `freeze_panes = "A2"`（A2 = 从这格往上的都冻住） |
| 列宽 | 列不至于挤成一团 | `column_dimensions["B"].width = 14` |
| 合并单元格 | 大标题横跨整行 | `merge_cells("A1:I1")` |
| 自动筛选 | 表头出现下拉箭头，能点着筛 | `auto_filter.ref = "A1:F46"` |

**合并单元格的坑**：合并后只有**左上角**那一格有值，其他格变成 `None`。所以读表的时候如果遇到合并单元格，只有第一格能取到内容。

---

## 五、数学补课：本课只用四个公式，但必须算得清

你的数学基础弱，这一节我把每个公式都摊开算一遍，用本课真实数字。**这一节看懂了，报表里所有数字你都能自己核对。**

### 公式 1：小计 = 数量 × 单价

最简单的一个。城东店第一行：保温杯 12 个，每个 89 元。

```
12 × 89 = 1068（元）
```

城东店 15 行全算一遍（这就是 `总销售额` 的来源）：

| 行 | 商品 | 数量 | 单价 | 小计 |
|---|---|---|---|---|
| 1 | 保温杯 | 12 | 89 | 1068 |
| 2 | 雨伞 | 8 | 45 | 360 |
| 3 | 保温杯 | 6 | 89 | 534 |
| 4 | 帆布袋 | 20 | 25 | 500 |
| 5 | 雨伞 | 15 | 45 | 675 |
| 6 | 笔记本 | 30 | 12.5 | 375 |
| 7 | 保温杯 | 9 | 89 | 801 |
| 8 | 台灯 | 4 | 159 | 636 |
| 9 | 帆布袋 | 18 | 25 | 450 |
| 10 | 雨伞 | 11 | 45 | 495 |
| 11 | 台灯 | 3 | 159 | 477 |
| 12 | 笔记本 | 25 | 12.5 | 312.5 |
| 13 | 保温杯 | 7 | 89 | 623 |
| 14 | 雨伞 | 9 | 45 | 405 |
| 15 | 帆布袋 | 14 | 25 | 350 |

加总：1068 + 360 + 534 + 500 + 675 + 375 + 801 + 636 + 450 + 495 + 477 + 312.5 + 623 + 405 + 350 = **8061.5**

跟程序输出 `销售额 8061.50 元` 对上了。**这就是「核对」——不是相信程序，是自己能算一遍。**

### 公式 2：占比 = 这一部分 ÷ 总体

城东店占三个店的比例：

```
8061.5 ÷ 25974.5 = 0.31040...
```

小数 `0.3104` 换成百分数：**小数点往右移两位，加个 %** → `31.04%` → 保留一位 → **31.0%**

三个店都算一遍：

| 门店 | 销售额 | 除以总额 25974.5 | 小数 | 百分数 |
|---|---|---|---|---|
| 城东店 | 8061.5 | 8061.5 ÷ 25974.5 | 0.3104 | 31.0% |
| 城南店 | 8929.5 | 8929.5 ÷ 25974.5 | 0.3438 | 34.4% |
| 城西店 | 8983.5 | 8983.5 ÷ 25974.5 | 0.3459 | 34.6% |

**三个加起来：31.0 + 34.4 + 34.6 = 100.0%。** 刚好。

> 但如果你用更精确的 `31.04 + 34.38 + 34.59 = 100.01`，会多出 0.01。这不是算错，是**四舍五入的必然结果**。报表里所有百分比加起来经常不等于 100%，这是正常的，别去找那 0.01。

### 公式 3：环比增长率 =（这个月 − 上个月）÷ 上个月

「环比」就是「跟上一个月比」。这是老板最爱看的数字，也是本课唯一的减法公式。

城东店：本月 8061.5，上月 6820。

**第一步，算差多少：**

```
8061.5 − 6820 = 1241.5
```

**第二步，看这个差是上个月的几成：**

```
1241.5 ÷ 6820 = 0.18204...
```

**第三步，换成百分数：**

```
0.18204 → 18.2%
```

**读法：「比上月涨了 18.2%」。**

三个店一起看，注意正负号：

| 门店 | 本月 | 上月 | 差值 | 差值 ÷ 上月 | 百分数 | 读法 |
|---|---|---|---|---|---|---|
| 城东店 | 8061.5 | 6820 | +1241.5 | +0.1820 | **+18.2%** | 涨了一成八 |
| 城西店 | 8983.5 | 8900 | +83.5 | +0.0094 | **+0.9%** | 基本没动 |
| 城南店 | 8929.5 | 9600 | −670.5 | −0.0698 | **−7.0%** | 掉了 7% |

**城南店就是老板说的「在掉」的那个店。**

这里有个反直觉的地方要讲清：**城南店销售额其实不是最低的**（8929.5，比城东店的 8061.5 还高），但它**比上个月掉了 7%**。所以：

- 「现在谁最差」看**销售额绝对值** → 城东店最低
- 「谁在恶化」看**增长率** → 城南店

**两个指标必须一起看。** 只看一个会误判。这就是为什么报表要同时放这两列。

### 公式 4：单均金额 = 总额 ÷ 条数

「平均每一单多少钱」。城东店 15 条明细，总 8061.5：

```
8061.5 ÷ 15 = 537.4333... → 537.43
```

三个店：

| 门店 | 总额 | 条数 | 单均 |
|---|---|---|---|
| 城东店 | 8061.5 | 15 | 537.43 |
| 城南店 | 8929.5 | 15 | 595.30 |
| 城西店 | 8983.5 | 15 | 598.90 |

**注意分母是「条数」不是「件数」。** 城南店 232 件但只有 15 条，说明它单笔件数多（平均 15.5 件/条），单价偏低（帆布袋、笔记本卖得多）。这就是「件数多但金额不高」的典型。

### 补充：为什么不能直接把百分比相加

新手常犯的错：想算「总增长率」，把三个店的增长率加起来 `18.2 + 0.9 + (−7.0) = 12.1%`。**这是错的。**

正确算法：**先把金额加总，再算增长率。**

```
本月合计 = 8061.5 + 8929.5 + 8983.5 = 25974.5
上月合计 = 6820 + 8900 + 9600 = 25320
增长率 = (25974.5 − 25320) ÷ 25320 = 654.5 ÷ 25320 = 0.02585 → +2.6%
```

**正确答案是 +2.6%，不是 +12.1%。**

为什么差这么多？因为三个店的「基数」不一样。城南店掉 7% 是在 9600 的基数上掉，城东店涨 18.2% 是在 6820 的基数上涨。**百分比不能直接相加，必须先回到「元」这个共同单位。**

这条规则叫「**加权平均**」，你不用记这个名字，记住这句话就够：**算比率，先加总原始数字。**

程序里合计行的增长率就是这么算的：

```python
round((grand_total - sum(r["last"] for r in store_rows)) / sum(r["last"] for r in store_rows), 4)
```

先 `sum` 出两个总额，再相减相除。**永远不在百分比上做加减。**

---

## 六、实战：三步走，45 行台账 → 一张月报

今天四个文件，按顺序跑：

| 文件 | 干什么 | 什么时候跑 |
|---|---|---|
| `day14_make_sales.py` | 造 3 个门店的假数据 | 第一次，跑一次就够 |
| `day14_read.py` | 读一个表，看清结构 | 学习用，随便跑 |
| `day14_write.py` | 从零写一张带格式的表 | 学习用，随便跑 |
| `day14_report.py` | **主程序**：读 3 个表 → 出月报 | 每次要报表时跑 |
| `day14_check.py` | 回读自检，核对结果 | 交差前跑 |

### 第一步：造数据（`code/day14_make_sales.py`）

真实工作里这三个文件是同事发你的。学习时我们得先造出来。

```python
# -*- coding: utf-8 -*-
"""
day14_make_sales.py —— 造 3 个门店的销售明细 Excel（练习素材）
运行：python day14_make_sales.py
产出：销售数据/城东店.xlsx、城西店.xlsx、城南店.xlsx
"""
import os
from openpyxl import Workbook

# 三个门店的原始数据：(日期, 商品, 数量, 单价)
# 故意写成"手打台账"的样子：没有表头格式、没有合计、数字就是数字
DATA = {
    "城东店": [
        ("2026-11-03", "保温杯", 12, 89.0),
        ("2026-11-03", "雨伞", 8, 45.0),
        ("2026-11-05", "保温杯", 6, 89.0),
        ("2026-11-05", "帆布袋", 20, 25.0),
        ("2026-11-08", "雨伞", 15, 45.0),
        ("2026-11-08", "笔记本", 30, 12.5),
        ("2026-11-12", "保温杯", 9, 89.0),
        ("2026-11-12", "台灯", 4, 159.0),
        ("2026-11-15", "帆布袋", 18, 25.0),
        ("2026-11-18", "雨伞", 11, 45.0),
        ("2026-11-21", "台灯", 3, 159.0),
        ("2026-11-24", "笔记本", 25, 12.5),
        ("2026-11-27", "保温杯", 7, 89.0),
        ("2026-11-29", "雨伞", 9, 45.0),
        ("2026-11-30", "帆布袋", 14, 25.0),
    ],
    "城西店": [
        ("2026-11-02", "保温杯", 20, 89.0),
        ("2026-11-04", "笔记本", 40, 12.5),
        ("2026-11-06", "雨伞", 6, 45.0),
        ("2026-11-09", "台灯", 5, 159.0),
        ("2026-11-09", "保温杯", 10, 89.0),
        ("2026-11-13", "帆布袋", 22, 25.0),
        ("2026-11-14", "雨伞", 13, 45.0),
        ("2026-11-17", "笔记本", 35, 12.5),
        ("2026-11-20", "保温杯", 8, 89.0),
        ("2026-11-22", "台灯", 2, 159.0),
        ("2026-11-25", "帆布袋", 16, 25.0),
        ("2026-11-26", "雨伞", 7, 45.0),
        ("2026-11-28", "笔记本", 28, 12.5),
        ("2026-11-29", "保温杯", 5, 89.0),
        ("2026-11-30", "台灯", 4, 159.0),
    ],
    "城南店": [
        ("2026-11-01", "雨伞", 30, 45.0),
        ("2026-11-03", "帆布袋", 25, 25.0),
        ("2026-11-05", "保温杯", 4, 89.0),
        ("2026-11-07", "笔记本", 18, 12.5),
        ("2026-11-10", "台灯", 6, 159.0),
        ("2026-11-11", "雨伞", 22, 45.0),
        ("2026-11-13", "保温杯", 11, 89.0),
        ("2026-11-16", "帆布袋", 19, 25.0),
        ("2026-11-18", "笔记本", 21, 12.5),
        ("2026-11-20", "雨伞", 14, 45.0),
        ("2026-11-23", "台灯", 1, 159.0),
        ("2026-11-24", "保温杯", 6, 89.0),
        ("2026-11-26", "帆布袋", 12, 25.0),
        ("2026-11-28", "笔记本", 26, 12.5),
        ("2026-11-30", "雨伞", 17, 45.0),
    ],
}

# 上月（10 月）各店销售额，用来算"环比增长率"
LAST_MONTH = {"城东店": 6820.0, "城西店": 8900.0, "城南店": 9600.0}

OUT_DIR = "销售数据"

os.makedirs(OUT_DIR, exist_ok=True)   # 文件夹不存在就建，已存在也不报错

for store, rows in DATA.items():
    wb = Workbook()                   # 新建一个工作簿（相当于新建一个 xlsx 文件）
    ws = wb.active                    # 拿到默认那张表
    ws.title = "销售明细"              # 给表改名字

    ws.append(["日期", "商品", "数量", "单价"])   # 表头：一次写一整行

    for d, name, qty, price in rows:
        ws.append([d, name, qty, price])          # 每循环一次追加一行

    path = os.path.join(OUT_DIR, store + ".xlsx")
    wb.save(path)                     # 存盘
    print("已生成：%s（%d 行数据）" % (path, len(rows)))

print("上月销售额（写在代码里的对照数）：", LAST_MONTH)
```

真实输出：

```
已生成：销售数据\城东店.xlsx（15 行数据）
已生成：销售数据\城西店.xlsx（15 行数据）
已生成：销售数据\城南店.xlsx（15 行数据）
上月销售额（写在代码里的对照数）： {'城东店': 6820.0, '城西店': 8900.0, '城南店': 9600.0}
```

**注意 `os.makedirs(OUT_DIR, exist_ok=True)`**：`exist_ok=True` 是第 13 课学的，意思是「文件夹已经有了就算了，别报错」。没有它，第二次运行会报 `FileExistsError`。

**注意 `wb.save(path)` 在循环里**：每个店存成独立文件。如果放在循环外，只会存最后一个（后面会覆盖前面的 `wb` 变量）。

### 第二步：读表（`code/day14_read.py`）

先只读一个文件，把结构摸清，再谈汇总。

```python
# -*- coding: utf-8 -*-
"""
day14_read.py —— 打开一个 Excel，看清楚它里面到底是什么
运行：python day14_read.py
前置：先跑过 day14_make_sales.py
"""
from openpyxl import load_workbook

path = "销售数据/城东店.xlsx"

# 1) 打开工作簿。read_only=True 表示"只读打开"，不占内存，适合几万行的大表
wb = load_workbook(path, read_only=True)

print("这个文件里有几张表：", wb.sheetnames)

ws = wb["销售明细"]          # 按名字取表
print("表名：", ws.title)
print("一共几行：", ws.max_row)
print("一共几列：", ws.max_column)

# 2) 取单个格子：两种写法等价
print("A1 格子：", ws["A1"].value)
print("第 2 行第 2 列：", ws.cell(row=2, column=2).value)

# 3) 看类型：Excel 里的数字取出来就是数字，文字取出来就是文字
print("B2 的值 =", ws["B2"].value, "类型 =", type(ws["B2"].value).__name__)
print("C2 的值 =", ws["C2"].value, "类型 =", type(ws["C2"].value).__name__)
print("D2 的值 =", ws["D2"].value, "类型 =", type(ws["D2"].value).__name__)

# 4) 最常用的一招：跳过表头，一行一行读，只要值不要格子对象
print("\n--- 前 3 行数据 ---")
count = 0
for row in ws.iter_rows(min_row=2, values_only=True):
    print(row)                       # row 是一个元组：(日期, 商品, 数量, 单价)
    count += 1
    if count == 3:
        break

# 5) 真正的汇总：读全部行，边读边累加
total = 0.0        # 总销售额
qty_all = 0        # 总件数
rows_all = 0       # 明细条数
for d, name, qty, price in ws.iter_rows(min_row=2, values_only=True):
    total = total + qty * price      # 这一行的销售额
    qty_all = qty_all + qty
    rows_all = rows_all + 1

print("\n明细条数：", rows_all)
print("总件数：", qty_all)
print("总销售额：", total)

wb.close()            # 只读模式要手动关，不然文件一直被占着
```

真实输出：

```
这个文件里有几张表： ['销售明细']
表名： 销售明细
一共几行： 16
一共几列： 4
A1 格子： 日期
第 2 行第 2 列： 保温杯
B2 的值 = 保温杯 类型 = str
C2 的值 = 12 类型 = int
D2 的值 = 89 类型 = int

--- 前 3 行数据 ---
('2026-11-03', '保温杯', 12, 89)
('2026-11-03', '雨伞', 8, 45)
('2026-11-05', '保温杯', 6, 89)

明细条数： 15
总件数： 191
总销售额： 8061.5
```

**这一段最值得看的是最后三行。** 15 条、191 件、8061.5 元——这就是「一个店的三个基本数字」。后面主程序要做的，就是把这段逻辑复制三遍，再排个版。

注意 `total = total + qty * price` 这一行，是第 2 课「累加器」的第 N 次复用。**你现在应该已经条件反射了：一个 `total = 0` 开头，循环里 `total = total + 新的`，循环外打印。**

### 第三步：写表（`code/day14_write.py`）

小试牛刀，先写一张只有 3 行数据的表，把格式玩一遍。

```python
# -*- coding: utf-8 -*-
"""
day14_write.py —— 从零造一张"能交出去"的 Excel
运行：python day14_write.py
产出：小试牛刀.xlsx
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

wb = Workbook()
ws = wb.active
ws.title = "本月概览"

# 1) 写表头：一次追加一整行
ws.append(["门店", "销售额", "增长率"])

# 2) 写数据
ws.append(["城东店", 8061.5, 0.182])
ws.append(["城西店", 9235.0, 0.239])
ws.append(["城南店", 6120.0, -0.175])

# 3) 让表头好看：加粗 + 白字 + 深蓝底 + 居中
head_font = Font(bold=True, color="FFFFFF", size=11)
head_fill = PatternFill("solid", fgColor="1D4ED8")
center = Alignment(horizontal="center", vertical="center")
for cell in ws[1]:                      # ws[1] = 第 1 行的所有格子
    cell.font = head_font
    cell.fill = head_fill
    cell.alignment = center

# 4) 数字格式：金额带千分位、保留两位；增长率显示成百分比
for r in range(2, ws.max_row + 1):
    ws.cell(row=r, column=2).number_format = "#,##0.00"   # 8,061.50
    ws.cell(row=r, column=3).number_format = "0.0%"       # 18.2%

# 5) 负增长标红：让老板一眼看到问题店
for r in range(2, ws.max_row + 1):
    if ws.cell(row=r, column=3).value < 0:
        ws.cell(row=r, column=3).font = Font(color="C00000", bold=True)

# 6) 列宽 + 冻结首行（往下滚表头不跑）
ws.column_dimensions["A"].width = 12
ws.column_dimensions["B"].width = 14
ws.column_dimensions["C"].width = 10
ws.freeze_panes = "A2"

# 7) 细边框：四条边各一根细线
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=3):
    for cell in row:
        cell.border = box

wb.save("小试牛刀.xlsx")
print("已生成 小试牛刀.xlsx，共", ws.max_row, "行")
```

真实输出：

```
已生成 小试牛刀.xlsx，共 4 行
```

跑完去文件夹里双击 `小试牛刀.xlsx`，你会看到：深蓝表头白字、金额带千分位、`-17.5%` 是红的、首行冻结。

**这一步的意义**：先在小文件上把「格式」玩熟，再套到 45 行的真报表上。不要一上来就写 100 行，出了错你不知道是数据错还是格式错。

### 第四步：主程序（`code/day14_report.py`）

这是今天的核心，100 行，读完你就掌握了「表格自动化」的全部套路。

```python
# -*- coding: utf-8 -*-
"""
day14_report.py —— 门店销售月报自动生成器（Python 实战② 主程序）
运行：python day14_report.py
前置：先跑 day14_make_sales.py 生成 销售数据/ 里的 3 个门店表
产出：门店销售月报_2026-11.xlsx（3 张表：门店汇总 / 商品排行 / 合并明细）
"""
import os
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ============ 0. 配置区：以后换月份只改这里 ============
DATA_DIR = "销售数据"                       # 明细表放在哪个文件夹
OUT_FILE = "门店销售月报_2026-11.xlsx"        # 报表存成什么名字
LAST_MONTH = {"城东店": 6820.0, "城西店": 8900.0, "城南店": 9600.0}

# ============ 1. 找出文件夹里所有 xlsx ============
files = []
for name in sorted(os.listdir(DATA_DIR)):   # sorted 让顺序固定，每次跑结果一样
    if name.endswith(".xlsx") and not name.startswith("~$"):
        files.append(name)                  # ~$ 开头是 Excel 打开时生成的临时文件，必须跳过

print("发现 %d 个明细文件：%s" % (len(files), files))

# ============ 2. 逐个文件读取并统计 ============
store_rows = []        # 每个门店一行的统计结果（列表里套字典）
all_detail = []        # 所有明细，后面写「合并明细」表用
goods = {}             # 商品维度汇总：{"保温杯": [件数, 销售额], ...}
grand_total = 0.0      # 全部门店销售额合计

for fname in files:
    store = fname.replace(".xlsx", "")          # 文件名去掉后缀就是店名
    path = os.path.join(DATA_DIR, fname)

    wb = load_workbook(path, read_only=True)
    ws = wb["销售明细"]

    total = 0.0        # 本店销售额
    qty_all = 0        # 本店件数
    n = 0              # 本店明细条数

    # min_row=2 跳过表头；values_only=True 只取值，不要格子对象
    for d, gname, qty, price in ws.iter_rows(min_row=2, values_only=True):
        if qty is None or price is None:        # 空行防御：宁可跳过，不要让程序崩
            continue
        sub = qty * price                       # 这一行的小计
        total = total + sub
        qty_all = qty_all + qty
        n = n + 1

        all_detail.append([store, d, gname, qty, price, sub])

        # 商品累加：先看字典里有没有这个商品，没有就先开一个 [0, 0]
        if gname not in goods:
            goods[gname] = [0, 0.0]
        goods[gname][0] = goods[gname][0] + qty
        goods[gname][1] = goods[gname][1] + sub

    wb.close()                                  # 只读模式用完要关

    last = LAST_MONTH.get(store, 0)             # 上月数；没有就按 0 处理
    if last > 0:
        growth = (total - last) / last          # 环比增长率：涨了多少，占上月的几成
    else:
        growth = 0.0
    avg = total / n if n > 0 else 0             # 单均金额（客单价）

    store_rows.append({
        "store": store, "n": n, "qty": qty_all,
        "total": total, "avg": avg, "last": last, "growth": growth,
    })
    grand_total = grand_total + total
    print("  %s：%2d 条，%3d 件，销售额 %9.2f 元" % (store, n, qty_all, total))

print("全部门店合计：%.2f 元" % grand_total)

# ============ 3. 算占比、排商品名次 ============
for r in store_rows:
    r["share"] = r["total"] / grand_total if grand_total > 0 else 0

# 商品按销售额从高到低排序：sorted + key 指定"按哪一列比"
goods_rank = sorted(goods.items(), key=lambda pair: pair[1][1], reverse=True)

# ============ 4. 开始写报表 ============
wb = Workbook()

# ---------- 样式素材（先备好，后面反复用） ----------
HEAD_FONT = Font(bold=True, color="FFFFFF", size=11)
HEAD_FILL = PatternFill("solid", fgColor="1D4ED8")
TITLE_FONT = Font(bold=True, size=14, color="1D4ED8")
CENTER = Alignment(horizontal="center", vertical="center")
RIGHT = Alignment(horizontal="right", vertical="center")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(ws, ncol, row=1):
    """把指定行做成表头样式（默认第 1 行；有合并标题的表要传 row=2）"""
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.alignment = CENTER
    ws.freeze_panes = "A2"          # 冻结首行


def box_all(ws, nrow, ncol):
    """给整块数据加细边框"""
    for row in ws.iter_rows(min_row=1, max_row=nrow, max_col=ncol):
        for cell in row:
            cell.border = BOX


# ---------- 表 1：门店汇总 ----------
ws1 = wb.active
ws1.title = "门店汇总"
ws1["A1"] = "2026 年 11 月 门店销售汇总"
ws1["A1"].font = TITLE_FONT
ws1.merge_cells("A1:I1")            # 合并 A1 到 I1 九个格子做标题
ws1["A1"].alignment = CENTER

ws1.append(["门店", "明细条数", "总件数", "总销售额", "单均金额",
            "销售额占比", "上月销售额", "环比增长率", "评级"])

for r in store_rows:
    if r["growth"] >= 0.10:
        level = "优秀"
    elif r["growth"] >= 0:
        level = "达标"
    else:
        level = "预警"
    ws1.append([r["store"], r["n"], r["qty"], round(r["total"], 2), round(r["avg"], 2),
                round(r["share"], 4), r["last"], round(r["growth"], 4), level])

# 合计行
ws1.append(["合计", sum(r["n"] for r in store_rows), sum(r["qty"] for r in store_rows),
            round(grand_total, 2), "", 1.0, sum(r["last"] for r in store_rows),
            round((grand_total - sum(r["last"] for r in store_rows)) / sum(r["last"] for r in store_rows), 4), ""])

# 数字格式
for r in range(2, ws1.max_row + 1):
    ws1.cell(row=r, column=4).number_format = "#,##0.00"
    ws1.cell(row=r, column=5).number_format = "#,##0.00"
    ws1.cell(row=r, column=6).number_format = "0.0%"
    ws1.cell(row=r, column=7).number_format = "#,##0.00"
    ws1.cell(row=r, column=8).number_format = "+0.0%;-0.0%;0.0%"
    if isinstance(ws1.cell(row=r, column=8).value, (int, float)) and ws1.cell(row=r, column=8).value < 0:
        ws1.cell(row=r, column=8).font = Font(color="C00000", bold=True)
        ws1.cell(row=r, column=9).font = Font(color="C00000", bold=True)

# 合计行加粗、加浅灰底
for c in range(1, 10):
    cell = ws1.cell(row=ws1.max_row, column=c)
    cell.font = Font(bold=True)
    cell.fill = PatternFill("solid", fgColor="F1F5F9")

for col, w in zip("ABCDEFGHI", [12, 11, 10, 14, 12, 12, 13, 13, 8]):
    ws1.column_dimensions[col].width = w
style_header(ws1, 9, row=2)
box_all(ws1, ws1.max_row, 9)

# ---------- 表 2：商品排行 ----------
ws2 = wb.create_sheet("商品排行")
ws2.append(["名次", "商品", "总件数", "销售额", "销售额占比"])
for i, (gname, vals) in enumerate(goods_rank, start=1):
    ws2.append([i, gname, vals[0], round(vals[1], 2), round(vals[1] / grand_total, 4)])

for r in range(2, ws2.max_row + 1):
    ws2.cell(row=r, column=4).number_format = "#,##0.00"
    ws2.cell(row=r, column=5).number_format = "0.0%"
for col, w in zip("ABCDE", [8, 12, 10, 14, 12]):
    ws2.column_dimensions[col].width = w
style_header(ws2, 5)
box_all(ws2, ws2.max_row, 5)

# ---------- 表 3：合并明细 ----------
ws3 = wb.create_sheet("合并明细")
ws3.append(["门店", "日期", "商品", "数量", "单价", "小计"])
for row in all_detail:
    ws3.append(row)

for r in range(2, ws3.max_row + 1):
    ws3.cell(row=r, column=5).number_format = "#,##0.00"
    ws3.cell(row=r, column=6).number_format = "#,##0.00"
for col, w in zip("ABCDEF", [12, 12, 12, 8, 10, 12]):
    ws3.column_dimensions[col].width = w
ws3.auto_filter.ref = "A1:F%d" % ws3.max_row      # 给明细加筛选按钮
style_header(ws3, 6)
box_all(ws3, ws3.max_row, 6)

wb.save(OUT_FILE)
print("\n报表已生成：%s" % OUT_FILE)
print("包含工作表：%s" % wb.sheetnames)
```

真实输出：

```
发现 3 个明细文件：['城东店.xlsx', '城南店.xlsx', '城西店.xlsx']
  城东店：15 条，191 件，销售额   8061.50 元
  城南店：15 条，232 件，销售额   8929.50 元
  城西店：15 条，221 件，销售额   8983.50 元
全部门店合计：25974.50 元

报表已生成：门店销售月报_2026-11.xlsx
包含工作表：['门店汇总', '商品排行', '合并明细']
```

**三秒钟，六行输出，一个文件。** 你现在可以打开 `门店销售月报_2026-11.xlsx` 看效果了。

### 第五步：回读自检（`code/day14_check.py`）

这是第 13 课「交差前自检」习惯的延续：**报表生成完，一定要读回来核对一遍，不能只看程序没报错就交。**

```python
# -*- coding: utf-8 -*-
"""
day14_check.py —— 交差前自检：把生成的报表读回来，逐格核对
运行：python day14_check.py
"""
from openpyxl import load_workbook

wb = load_workbook("门店销售月报_2026-11.xlsx")
print("工作表：", wb.sheetnames)

for name in wb.sheetnames:
    ws = wb[name]
    print("\n===== %s（%d 行 x %d 列）=====" % (name, ws.max_row, ws.max_column))
    for row in ws.iter_rows(values_only=True):
        print(row)

ws = wb["门店汇总"]
print("\n--- 格式抽查 ---")
print("D2 数字格式：", ws["D2"].number_format)
print("F2 数字格式：", ws["F2"].number_format)
print("H2 数字格式：", ws["H2"].number_format)
print("A1 是否合并：", ws.merged_cells.ranges)
```

真实输出（节选，明细表只贴前几行）：

```
工作表： ['门店汇总', '商品排行', '合并明细']

===== 门店汇总（6 行 x 9 列）=====
('2026 年 11 月 门店销售汇总', None, None, None, None, None, None, None, None)
('门店', '明细条数', '总件数', '总销售额', '单均金额', '销售额占比', '上月销售额', '环比增长率', '评级')
('城东店', 15, 191, 8061.5, 537.43, 0.3104, 6820, 0.182, '优秀')
('城南店', 15, 232, 8929.5, 595.3, 0.3438, 9600, -0.0698, '预警')
('城西店', 15, 221, 8983.5, 598.9, 0.3459, 8900, 0.0094, '达标')
('合计', 45, 644, 25974.5, None, 1, 25320, 0.0258, None)

===== 商品排行（6 行 x 5 列）=====
('名次', '商品', '总件数', '销售额', '销售额占比')
(1, '保温杯', 98, 8722, 0.3358)
(2, '雨伞', 152, 6840, 0.2633)
(3, '台灯', 25, 3975, 0.153)
(4, '帆布袋', 146, 3650, 0.1405)
(5, '笔记本', 223, 2787.5, 0.1073)

===== 合并明细（46 行 x 6 列）=====
('门店', '日期', '商品', '数量', '单价', '小计')
('城东店', '2026-11-03', '保温杯', 12, 89, 1068)
('城东店', '2026-11-03', '雨伞', 8, 45, 360)
('城东店', '2026-11-05', '保温杯', 6, 89, 534)
('城东店', '2026-11-05', '帆布袋', 20, 25, 500)
...

--- 格式抽查 ---
D2 数字格式： #,##0.00
F2 数字格式： 0.0%
H2 数字格式： +0.0%;-0.0%;0.0%
A1 是否合并： {<MergedCellRange A1:I1>}
```

**这段输出要会看三件事：**

1. **数字对得上手算。** 8061.5 / 8929.5 / 8983.5，和第五节你自己算的一模一样。**对不上就说明程序错了，不是「大概对」。**
2. **占比三行加起来 0.3104 + 0.3438 + 0.3459 = 1.0001**，多出 0.0001，这就是前面说的四舍五入。合计行写死 `1`，不参与相加。
3. **`round(x, 4)` 只保留 4 位**，所以 `0.182` 不是 `0.182038`。报表里 4 位足够精确到 0.01%，再多的位数没意义还占地方。

**注意：`门店汇总` 只有 6 行**（1 标题 + 1 表头 + 3 门店 + 1 合计）。但标题占的是第 1 行，表头是第 2 行。

**这里有一个我写这课时真实踩到的坑，值得讲。**

第一版代码里 `style_header(ws, ncol)` 把样式固定加在 `row=1`。表 2、表 3 的表头正好在第 1 行，没问题；但表 1 的第 1 行是**合并后的大标题**，表头在第 2 行。结果打开文件一看：**大标题是蓝底白字，真正的表头行反而一点样式都没有。**

程序没报错，`day14_check.py` 打印出来的数字也全对。**这个错只有「打开文件用眼睛看」或者「回读检查格式」才能发现。**

**修法**：让 `style_header` 接受一个 `row` 参数，表 1 显式传 `row=2`：

```python
def style_header(ws, ncol, row=1):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        ...
```

```python
style_header(ws1, 9, row=2)      # 表 1：表头在第 2 行
style_header(ws2, 5)             # 表 2：默认 row=1
style_header(ws3, 6)             # 表 3：默认 row=1
```

（上面贴的完整代码已经是修好的版本。）

**这件事的教训**：`day14_check.py` 里那句 `print("D2 数字格式：", ws["D2"].number_format)` 只查了数字格式，没查填充色。**自检清单要跟着你的改动一起长**——你加了格式，就得检查格式。这就是为什么第 13 课我说「交差前自检」不是走形式。

### 报表长什么样

三张表，各有各的用处：

**表 1「门店汇总」——老板看的**

```
        2026 年 11 月 门店销售汇总
门店    明细条数  总件数  总销售额   单均金额  销售额占比  上月销售额  环比增长率  评级
城东店    15      191   8,061.50   537.43    31.0%    6,820.00   +18.2%   优秀
城南店    15      232   8,929.50   595.30    34.4%    9,600.00    -7.0%   预警
城西店    15      221   8,983.50   598.90    34.6%    8,900.00    +0.9%   达标
合计      45      644  25,974.50             100.0%   25,320.00   +2.6%
```

**表 2「商品排行」——采购看的**

```
名次  商品     总件数   销售额    销售额占比
1    保温杯     98    8,722.00   33.6%
2    雨伞      152    6,840.00   26.3%
3    台灯       25    3,975.00   15.3%
4    帆布袋    146    3,650.00   14.1%
5    笔记本    223    2,787.50   10.7%
```

**表 3「合并明细」——你对账用的**

46 行全量明细，带筛选按钮，谁问「这笔怎么算的」你就点筛选给他看。

**三张表的分工，就是一份合格报表的标准结构：**

| 表 | 给谁看 | 回答什么问题 |
|---|---|---|
| 汇总 | 老板 | 谁好谁坏，趋势如何 |
| 排行 | 采购/运营 | 什么卖得好，该补什么货 |
| 明细 | 你自己/财务 | 这个数字怎么来的 |

**只有汇总没有明细，别人会怀疑你；只有明细没有汇总，老板不会看。**

---

## 七、代码拆解：为什么这么写

代码你能照着敲，但「为什么这么写」才是能迁移到下一个项目的东西。

### 7.1 为什么 `sorted(os.listdir(...))`

`os.listdir` 返回的顺序是**文件系统给的，不保证**。同样三个文件，今天读出来是「城东、城西、城南」，明天可能是「城南、城东、城西」。

不排序的后果：报表里门店顺序每次不一样。**看起来能用，但没法对比两个月。**

`sorted()` 让它按文件名拼音排，**每次跑结果完全一致**。这在工程上叫「可复现」（reproducible）——同一份输入，永远同一份输出。

### 7.2 为什么要跳过 `~$` 开头的文件

你打开一个 Excel 时，Windows 会在同目录生成一个隐藏临时文件：`~$城东店.xlsx`。

它也是 `.xlsx` 结尾，也会被 `os.listdir` 扫到。如果你不跳过，程序会去读它，然后报错（这个临时文件结构不完整）。

```python
if name.endswith(".xlsx") and not name.startswith("~$"):
```

**两个条件缺一不可。** 这是第 13 课「先看清楚再动手」的又一次应用：**扫到的文件不等于能处理的文件。**

### 7.3 为什么 `goods` 用 `[0, 0.0]` 这种「列表套两个数」

需求：统计每个商品的「总件数」和「总销售额」。一个商品要存两个数。

三种写法对比：

| 写法 | 代码 | 问题 |
|---|---|---|
| 两个字典 | `goods_qty[name]` + `goods_amt[name]` | 要维护两份，容易漏 |
| 字典套字典 | `goods[name]["qty"]` | 啰嗦，每次要写键名 |
| **字典套列表** | `goods[name][0]` / `goods[name][1]` | **短，且顺序固定** |

```python
if gname not in goods:          # 第一次见这个商品
    goods[gname] = [0, 0.0]     # 先开一个空账本：[件数, 金额]
goods[gname][0] = goods[gname][0] + qty      # 第 0 位加件数
goods[gname][1] = goods[gname][1] + sub      # 第 1 位加金额
```

**「先看有没有，没有就开一个」**——这个模式在第 6 课词频统计里出现过（`counts[word] = counts.get(word, 0) + 1`），今天又用了一次。**这是所有「分类汇总」的通用套路，值得背下来。**

### 7.4 为什么排序要写 `key=lambda pair: pair[1][1]`

```python
goods_rank = sorted(goods.items(), key=lambda pair: pair[1][1], reverse=True)
```

拆开看：

1. `goods.items()` → 变成 `[("保温杯", [98, 8722.0]), ("雨伞", [152, 6840.0]), ...]`，每一项是「(键, 值)」对。
2. `pair` 就是其中一个对，比如 `("保温杯", [98, 8722.0])`。
3. `pair[1]` = `[98, 8722.0]`（那个列表）。
4. `pair[1][1]` = `8722.0`（列表第 1 位 = 销售额）。
5. `key=...` 告诉 `sorted`：「按这个值来比大小」。
6. `reverse=True` = 从大到小。

**如果按件数排**，改成 `pair[1][0]` 就行。**如果按商品名排**，用 `key=lambda pair: pair[0]`。

第 6 课你已经照抄过 `key=lambda pair: pair[1]` 做词频排序，今天多了一层 `[1]`，道理完全一样：**`lambda` 就是一个「临时小函数」，告诉排序按哪个位置比。** 不需要理解 lambda 的原理，会改这个数字就够了。

### 7.5 为什么合计行用 `sum(r["n"] for r in store_rows)`

```python
sum(r["n"] for r in store_rows)
```

这行等价于：

```python
total_n = 0
for r in store_rows:
    total_n = total_n + r["n"]
```

`sum(... for ... in ...)` 是「生成器表达式」，是 Python 里写求和的简写。**你已经会了累加器，这只是一个更短的写法。**

**为什么合计行的销售额用 `grand_total` 而不是 `sum(r["total"] ...)`？** 因为 `grand_total` 在循环里已经一路加过来了，再 `sum` 一遍是重复劳动。**能复用的就别重算。**

### 7.6 为什么 `round` 要写两次

```python
round(r["total"], 2)        # 金额保留 2 位
round(r["share"], 4)        # 占比保留 4 位
```

金额 2 位（分），占比 4 位（0.01% 精度）。**不同含义的数字，精度要求不一样。**

**为什么要 round？** 第 2 课讲过浮点数误差：`0.1 + 0.2 = 0.30000000000000004`。销售额一路加下来，尾数可能带一堆小数。不 `round` 的话，Excel 里存的是 `8061.499999999999`，虽然显示成 `8,061.50` 看不出来，但**一旦有人拿去再算，误差会放大**。

**规矩：写进 Excel 的数字，先 `round`。** 显示格式是给人看的，`round` 是给后续计算留干净的底子。

### 7.7 为什么 `if qty is None or price is None: continue`

```python
if qty is None or price is None:
    continue
```

这是**防御性编程**。真实表格里一定有：空行、合并单元格留下的 `None`、别人手滑删了一半的行。

不加这一行，遇到 `None` 就会：

```
TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'
```

**整个程序在第 20 行崩掉，前面 19 行白算。**

加了这一行：跳过那一行，继续算完，最后告诉你「45 条明细」。**你可能少算了一行，但你知道你算完了。**

> 更严谨的做法是「跳过并记录」：把跳过的行号收集起来，最后打印「第 23 行数据不全，已跳过」。这是[第 13 课](/py-tech-stack/13/)「留日志」的思路。今天的代码简化了，你知道有这回事就行。

**记住这条原则：处理别人的数据，永远假设它是脏的。**

### 7.8 为什么先算完再一次性写表

看代码顺序：**第 2 步读完全部数据 → 第 3 步算占比排序 → 第 4 步才建 `Workbook()` 开始写。**

为什么不一边读一边写？

1. **占比需要总额**：写第一行的时候，你还不知道总额（要读完才知道）。所以必须**先读完再写**。
2. **排序需要全部数据**：商品排行要按销售额降序，也得等全部读完。
3. **出错好回退**：算的过程崩了，一个文件都没写，不会留下半成品。

这就是第 13 课「先算后做」的同一个思想：**计算和写入分开，算清楚了再动手。** 区别是那次是「干跑预览」，这次是「先算后写」。

---

## 八、英语小词表（本课 14 个）

| 单词 | 读音提示 | 意思 | 在哪出现 |
|---|---|---|---|
| workbook | 沃克-布克 | 工作簿（整个 xlsx 文件） | `load_workbook` |
| worksheet | 沃克-希特 | 工作表（一张标签页） | `ws.title` |
| sheet | 希特 | 表（worksheet 的简称） | `wb.sheetnames` |
| cell | 塞尔 | 单元格 | `ws.cell()` |
| row | 柔 | 行 | `min_row` |
| column | 卡勒姆 | 列 | `max_column` |
| append | 阿-盆德 | 追加（加在末尾） | `ws.append()` |
| iter | 伊特（iterate 的缩写） | 迭代、逐个过 | `iter_rows` |
| values | 瓦留斯 | 值（复数） | `values_only` |
| font | 方特 | 字体 | `Font` |
| fill | 费尔 | 填充（背景色） | `PatternFill` |
| alignment | 阿-莱恩-门特 | 对齐 | `Alignment` |
| border | 波德 | 边框 | `Border` |
| format | 佛-麦特 | 格式 | `number_format` |

顺带三个读代码时会遇到的：

| 词 | 意思 |
|---|---|
| `install` | 安装 |
| `satisfied` | 满足（`already satisfied` = 已经装过了） |
| `Permission denied` | 权限被拒绝（文件被占用） |

---

## 九、报错急救表（7 条，全是真实报错）

### 1. `ModuleNotFoundError: No module named 'openpyxl'`

**完整报错：**

```
ModuleNotFoundError: No module named 'openpyxl'
```

**意思**：Python 找不到 openpyxl 这个库。

**三个原因，按顺序排查：**

1. **根本没装**。跑 `python -m pip install openpyxl`。
2. **装到了另一个 Python 上**。跑 `python -c "import sys; print(sys.executable)"` 看当前用的是哪个 Python，然后用**同一个**去装：`那个路径\python.exe -m pip install openpyxl`。
3. **拼写错**。是 `openpyxl`（open + py + xl），不是 `openpyxel`、不是 `openpyxl3`、不是 `openexcel`。

**注意**：`No module named 'openpyxlx'` 这种带 x 的，一定是名字打错了。

### 2. `FileNotFoundError: [Errno 2] No such file or directory: '销售数据/城北店.xlsx'`

**意思**：这个路径上没有这个文件。

**三个原因：**

1. 文件名打错（`城北店` 你根本没有这个店）。
2. **当前工作目录不对**。这是第 9 课讲过的坑：`销售数据/城东店.xlsx` 是**相对路径**，「相对于你敲命令时所在的那个文件夹」，**不是相对于 .py 文件所在的文件夹**。
3. 文件真不在那儿。去资源管理器里看一眼。

**最稳的解法**：命令行先 `cd` 到 `code` 目录，再 `python day14_report.py`。或者用绝对路径。

### 3. `KeyError: 'Worksheet 销售表 does not exist.'`

**完整报错：**

```
KeyError: 'Worksheet 销售表 does not exist.'
```

**意思**：这个工作簿里没有叫「销售表」的表。

**原因**：`wb["销售明细"]` 里的名字必须跟 Excel 底下的标签**一模一样**，包括空格。`"销售明细"` 和 `"销售 明细"`（中间多个空格）是两个不同的表。

**排查**：先打印 `print(wb.sheetnames)`，看清楚到底叫什么。**这一步能解决 90% 的 KeyError。**

### 4. `BadZipFile: File is not a zip file`

**意思**：这个文件不是真正的 xlsx。

**两个原因：**

1. **把 txt/csv 改名成了 .xlsx**。改后缀不改内容，里面还是文本，不是压缩包。
2. **文件损坏**（下载中断、U 盘拔太快）。

**排查**：用 Excel 打开看一眼能不能正常显示。打不开就是文件本身坏了。如果是 csv 改名，直接用 `csv` 模块读，别走 openpyxl。

### 5. `TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'`

**意思**：你拿 `None` 去乘一个整数了。

**原因**：某个单元格是空的，读出来是 `None`，然后 `qty * price` 里 `qty` 是 `None`。

**修法**：加防御，就是 7.7 节那三行：

```python
if qty is None or price is None:
    continue
```

**这类报错的关键词是 `'NoneType'`**。看到它，就去想「哪个变量可能是空」。

### 6. `PermissionError: [Errno 13] Permission denied`

**完整报错（本机实测）：**

```
PermissionError: [Errno 13] Permission denied
```

**意思**：文件被别的程序占着，不让你写。

**原因**：**你正用 Excel 打开着这个文件**。Windows 下 Excel 会锁住文件，Python 存盘时被拒绝。

**修法**：关掉 Excel，再跑一次。

**预防**：`wb.save()` 之前不要用 Excel 打开目标文件。这是**最高频的「莫名其妙失败」**——代码没错，就是文件被占着。

### 7. `InvalidFileException: openpyxl does not support the old .xls file format`

**完整报错：**

```
InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the more recent .xlsx file format.
```

**意思**：`openpyxl` **只认 `.xlsx`，不认老的 `.xls`**。

**原因**：`.xls` 是 Excel 2003 的格式，跟 `.xlsx` 完全不同的内部结构。老公司、老系统导出的表经常是 `.xls`。

**两个解法：**

1. **用 Excel 打开，另存为 `.xlsx`**（推荐，最简单）。
2. 装 `xlrd` 库读 `.xls`（`pip install xlrd`），但只能读不能写。

**记住：`.xlsx` 和 `.xls` 是两个物种，不是一个东西的两个名字。**

### 附：两个「不报错但结果不对」的坑

这类问题比报错更难查，因为程序「成功」了。

**坑 A：公式读出来是字符串**

如果你的表里 `C2` 是公式 `=A2*B2`，读出来是这样（本机实测）：

```
默认读 C2： '=A2*B2'
data_only 读 C2： None
```

**默认读到的是公式本身**（字符串 `"=A2*B2"`），不是计算结果。加 `data_only=True` 想读结果，但**只有这个文件被 Excel 打开并保存过**才有缓存值，否则是 `None`。

**结论**：**别指望 openpyxl 帮你算公式。** 要算就在 Python 里算（本课就是这么做的：`sub = qty * price`）。

**坑 B：`max_row` 比实际行数大**

你在第 100 行点过一个空格再删掉内容，`max_row` 可能变成 100。于是循环读到一堆 `(None, None, None, None)`。

**这就是为什么必须有 7.7 节的 `None` 防御。** 它不只防手滑，还防这个。

---

## 十、今日作业（3 个，都能自己验证）

### 作业 1（必做）：改一个单价，看报表怎么变

打开 `code/day14_make_sales.py`，找到城西店的三行台灯数据，把单价 `159.0` 全改成 `199.0`：

```
("2026-11-09", "台灯", 5, 159.0)   →   ("2026-11-09", "台灯", 5, 199.0)
("2026-11-22", "台灯", 2, 159.0)   →   ("2026-11-22", "台灯", 2, 199.0)
("2026-11-30", "台灯", 4, 159.0)   →   ("2026-11-30", "台灯", 4, 199.0)
```

然后按顺序跑：

```
python day14_make_sales.py
python day14_report.py
python day14_check.py
```

**你应该看到（已实测，必须对上）：**

| 项目 | 改之前 | 改之后 |
|---|---|---|
| 城西店销售额 | 8983.50 | **9423.50** |
| 城西店环比增长率 | +0.9% | **+5.9%** |
| 全部门店合计 | 25974.50 | **26414.50** |
| 城西店评级 | 达标 | 达标（5.9% 还没到 10%） |

**算一遍为什么是 9423.5**：台灯共 5+2+4 = 11 件，每件涨 40 元，多赚 11 × 40 = 440 元。8983.5 + 440 = 9423.5。

**顺带观察一件事**：改完之后，**城西店（9423.5）超过了城东店（8061.5）**，成了第一名。但它的增长率只有 5.9%，还是「达标」不是「优秀」。

**这说明：销售额第一 ≠ 表现最好。** 老板看的是增长率，你交报表的时候要能解释这个区别。

### 作业 2（必做）：加一列「单均件数」

在「门店汇总」表里加一列「单均件数」= 总件数 ÷ 明细条数，插在「单均金额」后面。

**提示**：

1. 表头列表里加 `"单均件数"`（位置在 `"单均金额"` 后面）。
2. `append` 的数据里加 `round(r["qty"] / r["n"], 2)`。
3. 后面的列号全部往后挪一位——**这是最容易错的地方**，`number_format` 那一段的 `column=` 要跟着改。

**你应该得到（已实测）：**

| 门店 | 总件数 | 条数 | 单均件数 |
|---|---|---|---|
| 城东店 | 191 | 15 | **12.73** |
| 城南店 | 232 | 15 | **15.47** |
| 城西店 | 221 | 15 | **14.73** |

**看出来的结论**：城南店单均件数最高（15.47），但销售额不是最高——因为它卖的多是便宜的帆布袋、笔记本。**「卖得多」和「卖得贵」是两件事。**

### 作业 3（必做）：亲手制造三个报错

**这一步比前两个作业重要。** 你要亲眼见过报错，下次遇到才不慌。

**① 制造 `KeyError`**

把 `day14_report.py` 里的 `ws = wb["销售明细"]` 改成 `ws = wb["销售表"]`，跑一次。

**你会看到**：`KeyError: 'Worksheet 销售表 does not exist.'`

**然后改回来**，并在改动的那一行上面加一句 `print(wb.sheetnames)`，再跑——你会看到正确的表名被打印出来。**这就是排查 KeyError 的标准动作。**

**② 制造 `PermissionError`**

1. 双击打开 `门店销售月报_2026-11.xlsx`（**别关**）。
2. 命令行跑 `python day14_report.py`。

**你会看到**：`PermissionError: [Errno 13] Permission denied: '门店销售月报_2026-11.xlsx'`

**然后关掉 Excel，再跑一次**——成功了。**记住这个感觉：代码没错，是文件被占着。**

**③ 制造 `BadZipFile`**

在 `code` 目录下新建一个文本文件，随便写几个字，把文件名改成 `假表.xlsx`。然后跑：

```
python -c "from openpyxl import load_workbook; load_workbook('假表.xlsx')"
```

**你会看到**：`BadZipFile: File is not a zip file`

**这就是「改后缀不改内容」的下场。**

---

## 十一、自测（6 题，答案在题下）

### 第 1 题（概念）

Excel 里的「第 3 行第 2 列」，用 `ws.cell()` 怎么写？在 Excel 界面里它的地址是什么？

**答案**：`ws.cell(row=3, column=2)`，地址是 `B3`。

**关键点**：`row` 是行号（数字），`column` 是列号（**也是数字**，B 列 = 2）。`openpyxl` 的行列号跟 Excel 界面完全一致，**都从 1 开始，不用减 1**。这是它跟 Python 列表索引（从 0 开始）最大的区别。

### 第 2 题（概念）

`ws["A1"]` 和 `ws["A1"].value` 有什么区别？如果只写 `print(ws["A1"])` 会打印出什么？

**答案**：

- `ws["A1"]` 是**格子对象**（带着字体、颜色、边框等全部信息）。
- `ws["A1"].value` 是**格子里的值**（文字或数字）。
- `print(ws["A1"])` 打印出来是类似 `<Cell 'Sheet1'.A1>` 的东西，**不是内容**。

**记住**：想拿内容，永远加 `.value`。

### 第 3 题（计算）

某店本月销售额 12000 元，上月 10000 元。环比增长率是多少？如果另一个店本月 8000、上月 9000，两个店的「总增长率」是不是 (20% + (−11.1%)) ÷ 2 = 4.45%？

**答案**：

第一个店：`(12000 − 10000) ÷ 10000 = 2000 ÷ 10000 = 0.2 = +20%`

第二个店：`(8000 − 9000) ÷ 9000 = −1000 ÷ 9000 = −0.1111 = −11.1%`

**总增长率不是 4.45%**。正确算法是先加总再算：

```
本月合计 = 12000 + 8000 = 20000
上月合计 = 10000 + 9000 = 19000
增长率 = (20000 − 19000) ÷ 19000 = 1000 ÷ 19000 = 0.0526 = +5.3%
```

**关键点**：百分比不能直接相加或平均，必须先回到「元」。这就是第五节讲的「加权」。

### 第 4 题（报错排查）

运行时报这个错，怎么排查？

```
KeyError: 'Worksheet 销售表 does not exist.'
```

**答案**：工作簿里没有叫「销售表」的表。三步：

1. 在报错的那行上面加 `print(wb.sheetnames)`，看真实的表名是什么。
2. 检查是不是打错字、多了空格（`"销售明细"` vs `"销售 明细"`）。
3. 检查是不是打开了错误的文件（比如打开的是汇总表而不是明细表）。

**这类错误 90% 靠第 1 步就能解决。**

### 第 5 题（报错排查）

这个错是什么原因？怎么改？

```
TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'
```

**答案**：某个单元格是空的，读出来是 `None`，然后拿 `None` 去乘数字了。

**关键词 `'NoneType'`** 就是线索——有个变量是 `None`。

**修法**：循环里加防御：

```python
if qty is None or price is None:
    continue
```

**根本原因**：真实表格一定有空格、空行、合并单元格留下的 `None`。**处理别人的数据，永远假设它是脏的。**

### 第 6 题（概念 + 陷阱）

下面这段代码，Excel 里 C 列显示的是 `18.2%`。那么 `openpyxl` 读回来的时候，`ws["C2"].value` 是多少？

```python
ws.cell(row=2, column=3).value = 0.182
ws.cell(row=2, column=3).number_format = "0.0%"
```

**答案**：`0.182`。

**关键点**：`number_format` 只改**显示**，不改**存储**。你在 Excel 里看到 `18.2%`，那是 Excel 按格式画出来的；底层存的一直是 `0.182`。

**延伸**：所以千万不要自己写 `str(round(x*100,1)) + "%"` 存进去——那样格子里就变成**文字** `"18.2%"`，Excel 再也没法拿它做计算了。**算的时候用小数，显示的时候用格式。**

---

## 十二、本课小结

### 你今天拿到的能力

| 能力 | 具体表现 |
|---|---|
| 装第三方库 | `python -m pip install -i 镜像源 库名`，会验证、会排查 `ModuleNotFoundError` |
| 读懂 Excel 结构 | 工作簿 / 工作表 / 单元格三层，行列从 1 开始 |
| 批量读表 | `load_workbook` + `iter_rows(min_row=2, values_only=True)` |
| 批量写表 | `Workbook` + `append` + `save` |
| 做能交差的格式 | 表头配色、数字格式、负值标红、冻结首行、列宽、边框、筛选 |
| 算业务指标 | 小计、占比、环比增长率、单均，且知道百分比不能直接相加 |
| 排查真实故障 | 7 类报错，尤其 `PermissionError`（文件被 Excel 占着）和 `NoneType` |

### 三个最值钱的认知

1. **显示和存储是两件事。** `number_format` 只管好看，值还是那个值。跟第 11 课 `strip()` 只管两头一个道理。
2. **算比率，先加总原始数字。** 百分比不能相加、不能平均。
3. **处理别人的数据，永远假设它是脏的。** `None` 防御不是可选项。

### 你现在会的东西（累计）

```
第 1—11 课：变量、列表、if、while、字典、函数、文件、JSON、字符串
第 12 课：模块与 import（Python 基础收官）
第 13 课：批量重命名 v2.0（实战①交付）
第 14 课：批量处理 Excel（实战②交付）← 今天
```

**你已经有能力接一个真实的兼职需求了**：帮人做「每月销售汇总自动化」，收几百块，一小时交付。这不是玩笑——今天这套代码改改列名就能用。

### 下一站

**Python 实战③ 批量发送个性化邮件/生成 Word 通知单。**

预告一下要学什么：

| 新东西 | 干什么 |
|---|---|
| `docx`（python-docx） | 用代码生成 Word 文件，把 Excel 的数据填进模板 |
| `smtplib` + `email` | Python 直接发邮件（标准库，不用装） |
| 模板占位符 | `尊敬的{姓名}，您本月业绩为{金额}` 批量替换 |
| 附件 | 把生成的 Word/Excel 挂到邮件上 |

**串起来就是**：读 Excel → 每人生成一份 Word → 自动发邮件。这是「报表自动化」的完整闭环，也是行政、人事、销售岗位最常被要求的自动化。

### 课后必做清单

1. 跑通 `day14_make_sales.py` → `day14_report.py` → `day14_check.py` 三个文件。
2. 完成作业 1，确认城西店变成 9423.50。
3. 完成作业 3 的三个报错实验（**最重要**，必须亲眼看到 `PermissionError`）。
4. 用 Excel 打开生成的报表，看格式对不对：表头是不是蓝底白字、负增长是不是红的、首行有没有冻结。
5. 自测 6 题做完，第 3 题（加权）和第 6 题（number_format）重点确认。