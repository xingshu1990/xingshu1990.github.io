---
title: "CSV与JSON处理：脏数据清洗与嵌套转换｜第54课"
url: "/python-algorithm/54/"
slug: "54"
date: 2026-12-29T12:09:26+08:00
description: "第五阶段第4课CSV 与 JSON 处理实战：脏表格清洗、Decimal精度、嵌套扁平化与重复键拦截、双向类型恢复与守恒对账，附工程源码。"
categories:
  - Python算法
tags:
  - CSV与JSON处理
  - Python数据清洗
  - Decimal精度
  - 综合实战
lesson: 54
seo:
  images:
    - "/images/lessons/python-algorithm/54-01.webp"
---

![第54课 CSV、JSON 数据处理工具 概念图解（1/6）](/images/lessons/python-algorithm/54-01.webp)

CSV与JSON处理 是把异构的逗号分隔表格与嵌套对象数据清洗、扁平化、类型对齐并做双向转换与守恒对账的工程过程。

> **本课定位**：第五阶段 · 综合实战项目第 4 课（总第 54 课）。前置已学：第 07 课列表与字典、第 08 课字符串处理、第 09 课文件操作、第 10 课异常处理、第 11 课模块与包、第 12 课类与对象、第 21 课哈希表、第 48 课流式与幂等、第 50 课项目交付六环、第 51 课 CSV 三件套（utf-8-sig / newline="" / 防注入）与编码回退、第 52 课字段正则校验与漏斗守恒、第 53 课 `.get` 安全取值与只读安全。全程只用 Python 标准库，输入原文件只读不改。
> **项目位置**：多模块工程包在 `csv_json_tool` 工程包（模块源码见正文与工程包）（另附 `第54课_csv_json_tool_工程包.zip`）；主教学脚本在 `第54课_CSV与JSON数据处理工具.py`（本页底部下载卡片可下载）；运行产物（干净明细 CSV、坏行 CSV、合并 JSON、对账报告 md）自动生成在 第54课_CSV与JSON处理输出目录（随程序自动创建）。

---

## 一、本课学习目标

学完本课，你应该能做到（先学会、再独立做练习验证，本课结束默认状态为「已学习、待练习验证」）：

1. 解释为什么 CSV **绝不能直接用 `line.split(",")`**：说清引号内逗号、引号内换行、`""` 转义与 UTF-8 BOM（`\\ufeff`）的真实危害，掌握 `utf-8-sig` + `newline=""` + `csv.reader`/`csv.DictReader` 标准组合。
2. 用 `csv.DictReader` 的 `restkey` / `restval` 处理缺列与多列行，理解「逻辑记录数 ≠ 文件物理行数」（本课实测 13 条逻辑数据行对应 15 行物理文本）。
3. 编写不中断整批的**纯函数清洗器**（返回 `(clean_dict_or_None, errors_list)`），掌握千分位、`¥` 货币符号、布尔混写与空值字面量规范化，并用**漏斗守恒断言**保证一行不丢、一行不重。
4. 解释为什么财务金额必须用 `Decimal` 而不是 `float`（实测 `0.1 + 0.2 = 0.30000000000000004`），并能用 `Decimal` 精确汇总销售额。
5. 说清 Python 类型与 JSON 类型的映射关系，避开 `json.loads` 直接读带 BOM 字符串的 `JSONDecodeError` 陷阱，会用 `lineno` / `colno` 定位非法 JSON（如尾逗号）。
6. 理解 **JSON 重复键「后值覆盖前值」的静默篡改风险**（取消单被覆盖成完成单虚增 GMV），会用 `object_pairs_hook` 检出重复键并隔离拒收。
7. 对嵌套 JSON 做**扁平化（flatten）**与**数组展开（explode）**，处理 `null` 与缺键（`(o.get("coupon") or {})` 防御），并区分 `status` 业务过滤与格式解析。
8. 完成 **CSV ↔ JSON 双向转换**：按字段 `schema` 把 CSV 的全字符串恢复成 `int`/`Decimal`/`bool`，用 `default` 把 `Decimal` 序列化为字符串保精度，并用行数/金额/主键集合三重对账验证往返无损。

## 二、本课知识地图

| 模块 | 解决什么问题 | 核心工具与函数 | 一句话记忆 |
|---|---|---|---|
| CSV 读取 `csvio.py` | BOM 乱首列、引号内逗号换行拆裂、缺列多列 | `utf-8-sig`、`newline=""`、`csv.DictReader`（restkey/restval）、`iter_csv_rows` | 不碰 split，交给 csv 模块 |
| 清洗校验 `cleaner.py` | 千分位、¥ 符号、中文布尔、float 算钱误差、坏行中断 | `clean_text`、`parse_decimal`、`Decimal`、`clean_pos_row` | 纯函数出结果+原因，坏行进桶不连坐 |
| JSON 解析与展开 `jsonflat.py` | BOM 报错、重复键覆盖、嵌套深、null/缺键崩 | `object_pairs_hook`、`utf-8-sig`、`flatten_dict`、`order_to_item_rows` | 重复键先拦下，字典拍平数组展开 |
| 双向转换 `converter.py` | CSV 全是字符串、Decimal 不能 JSON 序列化 | `SCHEMA`/`restore_types`、`to_json_ready`、`decimal_default` | 类型按表恢复，金额用字符串保精度 |
| 流水线 `pipeline.py` | 格式转换后对不上账、输出自我污染 | `run_pipeline`、漏斗守恒 assert、三重往返对账 | 每个环节有守恒，跑两次结果一样 |

在 CSV与JSON处理工程里，CSV 导出时的防公式注入与目录剪枝基础我们在第 51 课已经练过；多编码读取与流式内存测量的方法来自第 52 课。本课把它们组合成一套真正的「异构数据清洗与转换工具」。

要做好CSV与JSON处理工具，底层的文件剪枝、编码回退与 CSV 防公式注入基本功可以先回看[CSV与JSON处理的编码容错与安全导出前置（第51课）](/python-algorithm/51/)，字段正则提取与守恒口径则承接[CSV与JSON处理的字段提取与对账前置（第52课日志分析）](/python-algorithm/52/)。

## 三、生活化引入与需求规格（SRS）

### 生活化场景：总部财务桌上的「两种账本」

连锁茶饮总部每天关账前收到两摞东西：

- **一摞是加盟商交来的 CSV 表格（Excel 导出）**：有的文件开头藏着肉眼看不见的 BOM；有店员在备注里写「去冰,少糖」，甚至换行写「少冰（换行）多加西米」；团购大单的数量写成 `"1,280"`（带千分位逗号）；单价写 `¥18.00`；优惠券一栏有人写「是」，有人写 `TRUE`，还有人写 `N/A`。更头疼的是 13 行数据里混着空订单号、负数杯数 `-3`、字母数量 `abc`、只填了半截的短行和多出一截垃圾尾巴的宽行。
- **一摞是外卖平台接口给的 JSON**：订单不像表格那样平——门店信息藏在 `shop` 字典里，优惠券藏在 `coupon` 里（有时 `coupon` 是 `null`，有时这个键干脆不存在），商品装在 `items` 列表里（一单买 2 杯不同饮品，列表里就有 2 条）。还有个阴险的坑：有一张单（W106）在原始文本里写了两次 `"status"`——前面写 `"cancelled"`（已取消），后面又写了一次 `"completed"`（已完成）！Python 默认解析只留最后一个，取消单就这样神不知鬼不觉地变成了有效营收。

如果工具像一台**不挑纸的收银点钞机 + 对账会计**，它应该怎么做？把粘连在一起的钱（引号内逗号）按银行标准拆开；把假钞（坏行、重复键冲突单、取消单）单独放进「待人工复核盒」，既不假装它们不存在，也不让它们混进真钱总数；最后两种账本合并成一份干净明细，既给财务导出 Excel 能看的 CSV，又给小程序后端导出 JSON，而且两边加起来一分钱不差。

### 需求规格（SRS）

| 项 | 具体要求 |
|---|---|
| 输入 CSV | UTF-8 带 BOM 的门店日报：`order_id, sku_name, qty, unit_price, use_coupon, note`；含逗号/换行/千分位与 5 类坏行 |
| 输入 JSON | 顶层对象含 `orders` 数组（6 单：4 正常完成、1 缺 coupon 键、1 券为 null、1 取消、1 含重复 status 键——其中有重叠，按流水线判定顺序归类） |
| 清洗规则 | 去首尾/全角空格；`""`/`null`/`None`/`N/A`/`-` 视为 None；金额剥 `¥`/`￥`/逗号转 `Decimal`；杯数正整数（兼容 `2.0`，拒 `0`/负数/`2.5`/`abc`）；布尔 `是/true/1` 为真、`否/false/0/空` 为假 |
| 业务口径 | 缺列、多列、主键空、数值非法进 `rejected` 桶；JSON 重复键订单拒收、`status != "completed"` 订单不计入有效 GMV |
| 漏斗守恒 | `CSV 逻辑数据行 13 = 有效 8 + 坏行 5`；`JSON 订单 6 = 完成有效 4 + 取消剔除 1 + 重复键拒收 1` |
| 输出与往返 | 干净 CSV（`utf-8-sig` BOM、`newline=""`、`safe_cell` 防注入）、合并 JSON（`ensure_ascii=False`、金额字符串）、坏行 CSV、对账报告；CSV→JSON→CSV 往返后行数、GMV、主键集合完全一致 |

## 四、CSV与JSON处理基础：CSV 不是按逗号切字符串

![第54课 CSV、JSON 数据处理工具 概念图解（2/6）](/images/lessons/python-algorithm/54-02.webp)

### 1. RFC 4180 与 Python csv 模块的规则

CSV（Comma-Separated Values，逗号分隔值）是一种用「纯文本表格」存数据的格式。它最权威的文字规范是 **RFC 4180**（IETF 发布的格式说明）。RFC 4180 规定了 4 条关键规则：

1. 每条记录占一行，字段之间用逗号分隔；
2. **字段里如果包含逗号、双引号或换行符，整个字段必须用双引号包起来**；
3. 字段里如果本身有一个双引号，要写成连续两个双引号 `""`（转义）；
4. 空格也是字段内容的一部分，不能随便吞掉。

Python 标准库 `csv` 模块就是这套规则的完整实现者。**为什么官方 csv 文档反复强调打开文件要传 `newline=""`？** 因为 CSV 规范允许字段内部含换行，如果不传 `newline=""`，Python 文本层的「通用换行转换」会提前把 `\\r\\n` 改写掉，干扰 `csv` 模块正确识别引号内换行。官方文档原话建议打开 CSV 文件时使用 `newline=''`。

```python
import csv

with open("门店日报.csv", "r", encoding="utf-8-sig", newline="") as f:
    rdr = csv.reader(f)
    header = next(rdr)          # 表头：['order_id', 'sku_name', ...]
    for row in rdr:             # 每次 yield 一条完整逻辑记录（list[str]）
        print(row)
```

### 2. BOM 是什么？为什么 `utf-8` 会翻车而 `utf-8-sig` 不会？

BOM（Byte Order Mark，字节顺序标记）是 Windows 记事本、Excel「另存为 CSV UTF-8」常在文件最开头写入的 3 个隐形字节 `EF BB BF`。它是给编辑器提示「这是 UTF-8 编码」用的标记，**不是表格内容**。

- 用 `encoding="utf-8"` 读：Python 把这 3 个字节解码成 Unicode 字符 `\\ufeff` 留在字符串开头，于是第一列表头变成了 `'\\ufefforder_id'`！你写 `row["order_id"]` 就找不到键（本课第 6 段真实复现 `KeyError: 'order_id'`）。
- 用 `encoding="utf-8-sig"` 读：`utf-8-sig` 解码器会在文件开头自动剥掉 BOM（如果有的话），如果文件本来就没 BOM，它也照常当普通 UTF-8 读——**一个编码名同时兼容两种文件**，这就是本课默认选它的原因（实跑输出首列名 `repr` 对比见运行结果章）。

### 3. `csv.reader` vs `csv.DictReader`：restkey 与 restval

`csv.reader` 给每行返回列表（按下标取），`csv.DictReader` 给每行返回字典（按列名取，更不易错位）。但当某行列数和表头对不上时，`DictReader` 的行为特别值得知道：

- **列少了**：多出来的键用 `restval` 参数的值补齐（默认是 `None`）。本课 P012 只有 2 列，`dict_rows` 里它的 `qty` 是 `None`。
- **列多了**：多出来的值被收进一个列表，放在 `restkey` 指定的键下（默认 `restkey` 就是字符串 `"None"`，作为字典的键很别扭，本课显式传 `restkey="__extra_columns__"`）。
- **重要实测细节**：`restkey` 键**只在那一行真的多列时才出现在字典里**！本课第一次实跑写 `dict_rows[-1]["__extra__"]` 时，因为那行没多列，字典里根本没这个键，当场抛了 `KeyError`——所以取它要用 `.get("__extra__")`。这个坑我们已经替你在本课开发时踩过并修复了（详见错题与复习记录）。

### 4. 物理行数 ≠ 逻辑记录数

本课沙箱 `门店日报_脏.csv` 的 `read_text().splitlines()` 有 **15 行**（物理行），但用 `csv.reader` 读出表头后只有 **13 条数据记录**（逻辑记录）。差出来的 1 行是因为 P004 的备注是 `"少冰\\n多加西米"`——引号里有一个换行符，它占了 2 个物理行，但只属于 1 条逻辑记录。

所以我们的坏行报告用「**逻辑记录序号**」而不是「物理行号」定位：表头算第 1 条记录，P001 是第 2 条，P004 是第 5 条（虽然跨了 2 行文本）。这就是后面坏行报告里空订单号那行序号是 10、而它的 `order_id` 后面一行才是 `P010`（序号 11）的原因。

## 五、CSV与JSON处理清洗规则：Decimal 精度与坏行漏斗

![第54课 CSV、JSON 数据处理工具 概念图解（3/6）](/images/lessons/python-algorithm/54-03.webp)

### 1. 为什么要用「纯函数 + 错误列表」而不是一个巨型 try-except？

如果我们在循环里写一个大 `try: ... except Exception: continue`，就像银行柜员看到任何填错一点的表格直接扔碎纸机——钱少了都不知道谁扔的。正确做法是**纯函数式的行清洗器**：输入一行原始字典，输出一个二元组 `(clean_dict, errors_list)`：

- 全部校验通过：`clean_dict` 是干净的业务字典，`errors_list` 是空列表 `[]`；
- 任何一个字段不合格：把所有错误原因收集进 `errors_list`（比如缺列行会同时报「qty 为空」和「unit_price 为空」，一次改全），`clean_dict` 返回 `None`，流水线把它放进坏行隔离桶并附上逻辑记录序号。

这样既不中断整批处理，又保留了**完整可复核的证据**（坏行单独导出 `rejected_rows.csv`，加盟商改完还能重导）。

### 2. 金额为什么必须用 Decimal？

计算机底层的 `float` 是二进制浮点数，很多十进制小数（比如 0.1）在二进制里是无穷循环小数，只能近似存储。本课实测：

```python
print(0.1 + 0.2)                              # 0.30000000000000004
print(0.1 + 0.2 == 0.3)                       # False
from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))        # 0.3
print(Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))  # True
```

`Decimal` 是 Python 标准库 `decimal` 模块里的**十进制精确小数**类型，用十进制基数做算术，`0.1` 就是精确的十分之一。金额计算最后统一用 `.quantize(Decimal("0.01"))` 保留两位小数。注意：`Decimal` 和 `float` 不能直接混着加（会抛 `TypeError`），比较或换算时统一先把字符串转成 `Decimal`；读取外部 JSON 里浮点金额时，推荐 `Decimal(str(price))` 而不是 `Decimal(price)`（避免把 float 的二进制近似尾巴一起搬进来）。

### 3. 解析规则里的「坑中坑」

| 字段 | 脏写法示例 | 清洗规则 | 边界取舍（为什么） |
|---|---|---|---|
| `qty` 数量 | `"1,280"`、`" 2 "`、`"2.0"` | 剥空格与逗号 → `Decimal` → 检查 `d == d.to_integral_value() and d > 0` → `int(d)` | `"2.0"` 数值上是整数 2，放行；`"2.5"` 半杯不存在且超精度，拒绝；`"0"`、`"-3"` 拒绝 |
| `unit_price` 单价 | `"¥18.00"`、`"￥16"`、`"abc"` | 剥 `¥`/`￥`/`,` 后 `Decimal(s2)`，捕获 `InvalidOperation` 转成业务 `ValueError` | `Decimal("nan")`、`Decimal("inf")` 也是合法构造！必须加 `d.is_finite()` 拦截 |
| 空值 | `""`、`" "`、`"null"`、`"None"`、`"N/A"`、`"-"` | 统一小写后比对 `NULL_TOKENS` 集合，归一为 Python `None` | `"0"` 不能当空值（0 杯/0 元是有意义的数值） |
| `use_coupon` 布尔 | `"是"`、`"TRUE"`、`"1"`、`"否"`、`"0"`、`""` | 映射到 `True`/`False`（空值约定 `False`），不在白名单里的报错 | 不能用 `bool("否")`——非空字符串在 Python 里 `bool()` 永远是 `True`！ |

### 4. 漏斗守恒断言

本课对 CSV 强制断言 `len(dict_rows) == len(csv_ok) + len(csv_bad)`，实跑结果是 `13 = 8 + 5 -> True`；5 条坏行原因全部落盘到 `rejected_rows.csv`。对 JSON 强制断言 `总订单数 == 完成有效 + 状态剔除 + 重复键拒收`，实跑 `6 = 4 + 1 + 1`。

## 六、CSV与JSON处理之 JSON 模型：BOM 与重复键陷阱

### 1. JSON 与 Python 的类型对照表

JSON（JavaScript Object Notation）原本来自 JavaScript，现在已成为跨语言数据交换标准，官方格式标准见 **RFC 8259**。Python 的 `json` 模块负责它和 Python 字典/列表之间的互相转换。

| JSON 类型 | 文本写法示例 | Python 对应类型 | 本课业务示例 |
|---|---|---|---|
| object（对象） | `{"a": 1}` | `dict` | 一个订单、一个 `shop` 地址对象 |
| array（数组） | `[1, 2]` | `list` | `items` 商品列表、`orders` 订单列表 |
| string（字符串） | `"abc"` | `str` | `"P001"`、`"珍珠奶茶"` |
| number（数字） | `12`、`12.5` | `int` 或 `float` | `qty: 2`（int）、`price: 12.0`（float） |
| true / false | `true` | `bool`（`True`/`False`，首字母大写！） | 开关字段 |
| null | `null` | `None` | `coupon: null` |

注意两个「跨界」坑：
- **JSON 里没有元组、集合和 Decimal**：Python 的 `set`/`tuple` 传给 `json.dumps` 会报 `TypeError`（`tuple` 默认转数组?——实测 `tuple` 会被 `json` 编码器当数组转成 JSON 数组，而 `set` 会报 `TypeError: Object of type set is not JSON serializable`！写代码时数组统一用 `list` 最稳）。准确地说：`json.dumps` 默认支持 `dict`、`list`、`tuple`、`str`、`int`、`float`、`bool`、`None`，不支持 `set` 和 `Decimal`（Decimal 实测报错见下文）。
- **JSON 的 true/false/null 是小写**：Python 写 `True`/`False`/`None` 再 `json.dumps` 会自动变成小写 `true`/`false`/`null`，别手写拼接字符串弄出大写 `True` 导致对方解析器报错。

### 2. `json.load` vs `json.loads`、BOM 与 `JSONDecodeError` 定位

- `json.load(f)`（无 s）：接收**文件对象**，从文件里读 JSON；
- `json.loads(s)`（带 s，s = string）：接收**字符串**，从字符串解析 JSON。

**BOM 陷阱实测**：`RFC 8259` 第 8.1 节规定 JSON 文本**不应**带 BOM，但解析器**可以**忽略它。Python 的 `json.loads()` 对字符串开头的 BOM 采取「严格拒绝并给出明确提示」策略。实跑原文：

```text
JSONDecodeError: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)
```

报错信息连解药都告诉你了（`decode using utf-8-sig`）！所以在文件读取函数 `read_json_file` 里，我们直接 `Path(path).read_text(encoding="utf-8-sig")` 再传给 `json.loads`——既符合 JSON 标准不主动写 BOM，又兼容 Windows 软件导出的带 BOM JSON 文件。

**坏 JSON 定位**：`json.JSONDecodeError` 对象自带 3 个属性——`lineno`（第几行）、`colno`（第几列）、`pos`（第几个字符）。本课故意构造末尾多一个逗号的 JSON `'{\\n  "order_no": "X1",\\n  "qty": 2,\\n}'`，Python 3.13 实测报 `lineno=3, colno=11, msg=Illegal trailing comma before end of object`（尾逗号定位精确到点）。排查线上 JSON 解析失败时，把 `e.lineno` 和 `e.colno` 打印出来比肉眼找半小时快得多。

### 3. JSON 重复键：最隐蔽的「静默篡改」

RFC 8259 第 4 节说对象里的键名「应该唯一」（SHOULD be unique），但不强制，遇到不唯一的键行为由解析器决定。Python 的默认行为是：**后出现的键值对直接覆盖前面的键**。

本课把这句原始 JSON 文本喂给默认 `json.loads`：
`{"order_no": "W106", "status": "cancelled", ..., "status": "completed"}`
实跑结果：`status` 变成了 `'completed'`！一张原本是取消状态的单子，因为上游系统 bug 多拼了一段重复字段，在解析后神不知鬼不觉地变成有效完成单，凭空多出 **76.00 元** 销售额（默认口径有效 GMV 变成 226.0 元，真实口径只有 150.00 元）。

**怎么拦住它？用 `object_pairs_hook`。** 这是 `json.loads` 的官方参数：每解析完一个 JSON 对象 `{}`，Python 不直接帮你建 `dict`，而是把该对象所有的 `(键, 值)` 二元组按原始出现顺序组成列表 `pairs` 传给你的函数，你返回什么，`json.loads` 就把什么当这个对象的结果。

利用「在 `hook` 里我能看到还没被覆盖的原始顺序」这一点，我们就能发现同一个键出现了两次：

```python
def make_dup_hook(dup_orders):
    def hook(pairs):
        d, dups = {}, []
        for k, v in pairs:
            if k in d:
                dups.append(k)   # 第二次见到同一个键名！
            d[k] = v             # 值仍按原样存（是否采用由上层决定）
        if "order_no" in d and dups:
            dup_orders[str(d["order_no"])] = dups
        return d
    return hook
```

流水线里我们对 `meta["dup_orders"]` 里的订单（如 W106）直接**拒收隔离**并写进报告，让人工去核实上游数据，绝不擅自猜哪个 `status` 是真的。

## 七、CSV与JSON处理嵌套转换：扁平化与数组展开

![第54课 CSV、JSON 数据处理工具 概念图解（4/6）](/images/lessons/python-algorithm/54-04.webp)

### 1. 为什么要扁平化和展开？

CSV 和关系型数据库表格都是「二维平面表格」：每行一个格子放一个值，不能格子里再塞一个小表格。而 JSON 是「树状结构」：订单下面挂门店字典、优惠券字典、商品列表，商品列表里每个元素又是一个字典。

把树状 JSON 变成表格行，要分两步走：

- **第一步：扁平化（flatten）**——把嵌套字典的键按路径拼起来。比如 `{"shop": {"city": "杭州"}}` 拍平成 `{"shop.city": "杭州"}`（本课代码用 `sep="."` 分隔，如 `shop.city`；也可以换成下划线 `shop_city`）。**注意分隔符冲突**：如果业务键名本身含 `.`，用 `.` 拼接后反向拆分会歧义；最稳的做法是拍平后直接把扁平键当字符串用，不再靠 `split(".")` 还原层级。
- **第二步：数组展开（explode）**——列表字段不能靠拍平成一行，否则一单买 3 种商品你就丢掉 2 种商品的信息。正确做法是把一个订单的 `items` 列表按元素逐个生成明细行：**1 个订单 N 个商品 → 展开成 N 行商品明细**，每行带上订单号、门店城市等公共字段。

展开后的行数守恒关系是：有效订单展开后的明细行数 = **各有效订单 `len(items)` 之和**。本课 4 个有效订单的 `items` 长度分别是 2、1、2、1，所以展开明细行数是 `2 + 1 + 2 + 1 = 6` 行（注意：3 个订单的 `coupon` 为空/缺键，`coupon_flag` 用 `bool(o.get("coupon"))` 统一判为 `False`）。

### 2. 缺键与 `null` 防御：为什么写 `(o.get("coupon") or {})`？

新手常写这两种代码，都会在脏数据上炸掉：
- `o["coupon"]["code"]`：遇到 W102 的 `"coupon": null`（解析后是 `None`），对 `None` 取下标直接 `TypeError: 'NoneType' object is not subscriptable`；遇到 W103 干脆没有 `coupon` 键，直接 `KeyError`。
- `(o.get("coupon", {}))["code"]`：看着用了 `.get` 给默认值 `{}`，但注意——**`dict.get` 的默认值只在「键不存在」时生效；如果键存在但值是 `null`（`None`），`.get` 返回的是 `None` 而不是 `{}`！**

所以最稳的写法是 **`(o.get("coupon") or {})`**：键不存在时 `.get` 给 `None`（falsy），键存在但值是 `None` 时也是 falsy，`or {}` 都会兜成空字典 `{}`；值是非空字典时 `or` 返回原字典。同理 `order.get("items") or []` 能同时防 `items` 缺键和 `"items": null`。

## 八、CSV与JSON处理双向转换：类型 schema 与精度

### 1. CSV 和 JSON 之间最大的鸿沟：类型

CSV 是**无类型的文本格式**：`csv.DictReader` 读出来的每一个值都是 `str`（字符串）。哪怕单元格里写的是 `1280`，读出来也是 `"1280"`；写的是 `True`，读出来也是 `"True"`；空单元格读出来是 `""`（空字符串），而不是 `None`。

如果直接把 CSV 字典原封不动 `json.dumps` 存成 JSON，后端收到的 JSON 就会是 `"qty": "2"`（字符串数量）和 `"coupon_flag": "False"`（字符串布尔——在 JavaScript 里 `Boolean("False")` 是 `true`！会酿成大错）。

所以我们引入**字段类型映射表（schema）**，在 CSV → JSON 前或 JSON 读回时统一恢复类型：

```python
SCHEMA = {
    "qty": int,                                      # 数量转整数
    "unit_price": lambda v: parse_decimal(v, "unit_price"),  # 单价转 Decimal
    "amount": lambda v: parse_decimal(v, "amount"),          # 金额转 Decimal
    "coupon_flag": lambda v: parse_bool(v, "coupon_flag"),   # 布尔按白名单解析
}
```

反向（JSON → CSV）时，字典/列表嵌套字段先用 `json.dumps(v, ensure_ascii=False)` 转成 JSON 字符串再放进单元格（不能写 Python 的 `str(v)`，否则单引号大写布尔非法 JSON 会混进表格）。

### 2. `Decimal` 不能直接 `json.dumps`——转字符串还是转 float？

实测直接执行 `json.dumps({"amount": Decimal("12.50")})` 抛出：
`TypeError: Object of type Decimal is not JSON serializable`

有两种常见解法：

| 方案 | 写法 | 优点 | 缺点与风险 |
|---|---|---|---|
| 转成 `float` | `default=lambda o: float(o)` | JSON 里看着是数字 `12.5` | 超大金额或多位小数可能引入二进制浮点精度损失（如 `0.1` 类精度问题回归） |
| **转成字符串（本课选择）** | `default=lambda o: format(o, "f")` 或预先 `format` | **十进制精度 100% 保留**，`"12.50"` 两位小数尾零也在 | JSON 里是字符串 `"amount": "12.50"`，消费方需按约定用十进制解析读取 |

金融/对账场景宁可多一步显式解析，也不让浮点误差混进钱账——这就是本课选字符串方案的理由（课程文档与项目文档均已写明这一约定，读回时用 `SCHEMA` 里的 `parse_decimal` 恢复 `Decimal`）。

### 3. 三重往返对账与 CSV 防公式注入

本课流水线做了完整闭环：干净记录 → 转 JSON 安全格式 → `json.dump` 直写文件（省一次巨型中间字符串内存）→ 重新读回 `json.loads` + `restore_types` 恢复类型 → 导出干净 CSV → 再用 `csv.DictReader` 读回 CSV 并 `restore_types`。

往返无损用三个断言锁死（全部实测通过）：
1. **行数相等**：`len(reread) == len(combined)`（14 行）；
2. **金额总和相等**：`sum(amount) == Decimal("4881.50")`；
3. **主键集合相等**：`{r["order_id"] for r in reread} == 原主键集合`（防某行被改名/覆盖后总数碰巧没变）。

同时导出 CSV 时对所有单元格过 `safe_cell`：如果字符串首字符是 `=`、`+`、`-`、`@`，前面补一个英文单引号 `'`。本课故意把 P008 的备注写成 `=SUM(1,2)`，导出后再读回验证单元格字符串是 `"'=SUM(1,2)"`——在 Excel 里它只会显示为文本 `'=SUM(1,2)` 而不会执行求和公式（财务表格若被插入 `=HYPERLINK(...)` 恶意公式，打开即可能触发外联风险）。

## 九、CSV与JSON处理完整 Python 实现与工程结构

### 1. 两套代码的关系

- **自包含主教学脚本**（`第54课_CSV与JSON数据处理工具.py`）：把 6 段核心逻辑写在一个文件里，方便从第一行读到最后一行、改参数做实验；运行后自动在 `第54课_演示数据/` 生成固定演示沙箱，并在输出目录写出干净 CSV、合并 JSON 与坏行 CSV。
- **多模块工程包**（`csv_json_tool/`）：把能力按职责拆成 5 个功能模块 + 1 个测试模块 + 1 个包初始化文件，用纯函数与依赖注入式参数组织，方便在别的项目里 `import` 复用。工程包 `pipeline.run_pipeline` 与主脚本在同一沙箱输入上的对账结果完全一致（单测第 10 用例锁死）。

| 工程包文件 | 职责 | 核心导出 |
|---|---|---|
| `csvio.py` | CSV 读写、BOM/换行/restkey 处理、防公式注入 | `safe_cell`、`read_csv_records`、`iter_csv_rows`、`write_csv_safe` |
| `cleaner.py` | 纯函数清洗、Decimal/正整数/布尔解析、行级错误收集 | `clean_text`、`parse_decimal`、`parse_positive_int`、`clean_pos_row` |
| `jsonflat.py` | JSON 重复键 hook 解析、BOM 兼容读文件、扁平化与订单展开 | `parse_json_strict`、`read_json_file`、`flatten_dict`、`order_to_item_rows` |
| `converter.py` | 类型 schema 恢复、Decimal 序列化、JSON 写盘 | `SCHEMA`、`restore_types`、`decimal_default`、`to_json_ready`、`dump_json_file` |
| `pipeline.py` | 串联两条源、双漏斗断言、三重对账与报告导出 | `run_pipeline` |
| `test_csv_json_tool.py` | 10 个 `unittest` 隔离测试用例 | `TestCsvJsonTool` |

### 2. 工程包核心模块源码（从磁盘文件直接读取注入，未手抄）

下面是 `cleaner.py`、`jsonflat.py` 与 `converter.py` 的真实源码（其余 `csvio.py`、`pipeline.py` 在工程包与附件 zip 中完整保留）：

```python
"""纯函数清洗层：字段规范化、Decimal 金额精度、正整数与布尔解析、行级错误隔离。"""
from decimal import Decimal, InvalidOperation

NULL_TOKENS = {"", "null", "none", "n/a", "na", "-"}

def clean_text(v):
    if v is None:
        return None
    s = str(v).strip().strip("\u3000").strip()
    return None if s.lower() in NULL_TOKENS else s

def parse_decimal(v, field="数值"):
    s = clean_text(v)
    if s is None:
        raise ValueError(f"{field}为空")
    s2 = s.replace("¥", "").replace("￥", "").replace(",", "").strip()
    try:
        d = Decimal(s2)
    except InvalidOperation:
        raise ValueError(f"{field}非合法数值: {s!r}") from None
    if not d.is_finite():
        raise ValueError(f"{field}不是有限数: {s!r}")
    return d

def parse_positive_int(v, field="数量"):
    d = parse_decimal(v, field)
    if d != d.to_integral_value() or d <= 0:
        raise ValueError(f"{field}必须为正整数: {v!r}")
    return int(d)

def parse_bool(v, field="布尔"):
    s = clean_text(v)
    if s is None:
        return False
    low = s.lower()
    if low in {"是", "true", "1", "yes", "y"}:
        return True
    if low in {"否", "false", "0", "no", "n"}:
        return False
    raise ValueError(f"{field}无法识别: {v!r}")

def clean_pos_row(row_dict, extra_key="__extra_columns__"):
    """清洗单行门店 CSV；返回 (clean_dict_or_None, errors_list)，绝不因单行脏数据中断整批。"""
    errs = []
    if row_dict.get(extra_key):
        errs.append("多余列: " + repr(row_dict[extra_key]))
    oid = clean_text(row_dict.get("order_id"))
    sku = clean_text(row_dict.get("sku_name"))
    if not oid:
        errs.append("order_id 为空")
    if not sku:
        errs.append("sku_name 为空")
    qty = price = None
    coupon = False
    try:
        qty = parse_positive_int(row_dict.get("qty"), "qty")
    except ValueError as e:
        errs.append(str(e))
    try:
        price = parse_decimal(row_dict.get("unit_price"), "unit_price")
        if price < 0:
            errs.append("unit_price 不能为负")
            price = None
    except ValueError as e:
        errs.append(str(e))
    try:
        coupon = parse_bool(row_dict.get("use_coupon"), "use_coupon")
    except ValueError as e:
        errs.append(str(e))
    if errs:
        return None, errs
    return {
        "order_id": oid,
        "channel": "门店POS",
        "sku_name": sku,
        "qty": qty,
        "unit_price": price,
        "amount": (price * qty).quantize(Decimal("0.01")),
        "coupon_flag": coupon,
        "note": clean_text(row_dict.get("note")) or "",
    }, []
```

```python
"""JSON 严格解析（重复键捕获）、编码容错、嵌套字典扁平化与数组展开。"""
import json
from pathlib import Path

def parse_json_strict(text):
    """解析 JSON 文本，返回 (data, meta)。

    meta = {'dup_orders': {order_no: [重复键...]}, 'all_dup_keys': sorted_set_list}
    默认 json.loads 对重复键静默后值覆盖前值；本函数借 object_pairs_hook 把重复键登记出来，
    供业务层决定拒收，避免取消单被后写的 completed 覆盖。
    """
    dup_orders = {}
    all_dups = []

    def hook(pairs):
        d = {}
        dups = []
        for k, v in pairs:
            if k in d:
                dups.append(k)
            d[k] = v
        for k in dups:
            if k not in all_dups:
                all_dups.append(k)
        if "order_no" in d and dups:
            dup_orders[str(d["order_no"])] = dups
        return d

    data = json.loads(text, object_pairs_hook=hook)
    return data, {"dup_orders": dup_orders, "all_dup_keys": all_dups}

def read_json_file(path):
    """读 JSON 文件：utf-8-sig 兼容 Windows 工具写出的 BOM（json.loads 直接吃带 BOM str 会报错）。"""
    text = Path(path).read_text(encoding="utf-8-sig")
    return parse_json_strict(text)

def flatten_dict(d, parent_key="", sep="."):
    """把嵌套 dict 按 sep 拼键拍平；list 原样保留交给 explode 处理。"""
    out = {}
    for k, v in (d or {}).items():
        nk = f"{parent_key}{sep}{k}" if parent_key else str(k)
        if isinstance(v, dict):
            out.update(flatten_dict(v, nk, sep=sep))
        else:
            out[nk] = v
    return out

def order_to_item_rows(order, channel="外卖平台"):
    """把一个外卖订单里的 items 数组展开为 N 条商品明细行（金额 Decimal）。"""
    from decimal import Decimal
    from .cleaner import parse_decimal, parse_positive_int

    ono = str(order.get("order_no"))
    shop = order.get("shop") or {}
    coupon = order.get("coupon") or {}
    disc = parse_decimal(coupon.get("discount", 0), "券减免") if coupon else parse_decimal(0)
    rows = []
    for it in order.get("items") or []:
        qty = parse_positive_int(it.get("qty"), "商品数量")
        price = parse_decimal(it.get("price", 0), "商品单价").quantize(Decimal("0.01"))
        rows.append({
            "order_id": ono,
            "channel": channel,
            "sku_name": str(it.get("sku") or ""),
            "qty": qty,
            "unit_price": price,
            "amount": (price * qty).quantize(Decimal("0.01")),
            "coupon_flag": bool(order.get("coupon")),
            "note": f"{shop.get('name', '')}/{shop.get('city', '')}/券减免{disc}",
        })
    return rows
```

```python
"""CSV <-> JSON 双向转换与类型 schema 恢复。"""
import json
from decimal import Decimal

from .cleaner import parse_bool, parse_decimal

SCHEMA = {
    "qty": int,
    "unit_price": lambda v: parse_decimal(v, "unit_price"),
    "amount": lambda v: parse_decimal(v, "amount"),
    "coupon_flag": lambda v: parse_bool(v, "coupon_flag"),
}

def restore_types(raw_dict, schema=SCHEMA):
    """CSV 读回或 JSON 金额字符串读回时，按字段 schema 恢复 int/Decimal/bool 类型。"""
    out = dict(raw_dict)
    for k, fn in schema.items():
        if k in out:
            out[k] = fn(out[k])
    return out

def decimal_default(obj):
    """json.dumps default 回调：Decimal 序列化成字符串，保留精确十进制表示。"""
    if isinstance(obj, Decimal):
        return format(obj, "f")
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

def to_json_ready(rec):
    """业务明细字典 -> JSON 安全字典（金额字符串保精度）。"""
    return {
        "order_id": str(rec["order_id"]),
        "channel": str(rec["channel"]),
        "sku_name": str(rec["sku_name"]),
        "qty": int(rec["qty"]),
        "unit_price": format(rec["unit_price"], "f"),
        "amount": format(rec["amount"], "f"),
        "coupon_flag": bool(rec["coupon_flag"]),
        "note": str(rec["note"]),
    }

def cell_to_jsonable(v):
    """任意 Python 值 -> JSON/CSV 单元格可安全表示的值（dict/list 转 JSON 字符串）。"""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, default=decimal_default)
    return v

def dump_json_file(path, obj):
    """直接写入文件句柄，避免在内存里再生成一整份巨型 JSON 字符串。"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=decimal_default)
```

### 3. 主教学脚本完整源码（自包含 6 段）

```python
"""第54课：CSV、JSON 数据处理工具（自包含主教学脚本，6 段，仅用 Python 标准库）。

运行命令：
    python 第54课_CSV与JSON数据处理工具.py

业务背景：连锁茶饮总部每天收到两类格式完全不同的数据——
1. 加盟商从 Excel 导出的「门店日报.csv」：带 UTF-8 BOM、备注里含逗号与换行、
   团购数量带千分位 "1,280"、金额带 ¥ 符号、布尔值写「是 / TRUE / N/A」、
   存在缺单号、负杯数、缺列、多列等脏行；
2. 外卖平台导出的「订单嵌套.json」：订单里嵌套 shop/customer/coupon 字典与 items
   商品数组，coupon 可能为 null 或干脆缺键，取消单 status=cancelled，甚至有一条
   订单在原始 JSON 文本里出现了两个同名键 "status"（后值覆盖前值静默篡改状态）。

本脚本演示如何把它们清洗、扁平化、展开、类型对齐并双向转换（CSV <-> JSON），
同时用漏斗守恒断言、Decimal 精度、重复键检测、防公式注入与流式内存测量保证质量。
所有演示文件只写本课专属沙箱目录，不改动任何历史数据。
"""

import csv
import io
import json
import time
import tracemalloc
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]  # 工作区根目录（parents[0]=代码, [1]=Python, [2]=算法, [3]=根目录）
SANDBOX = BASE / "算法" / "综合实战" / "项目" / "第54课_演示数据"
OUT_DIR = BASE / "算法" / "综合实战" / "文档" / "第54课_CSV与JSON处理输出"
SANDBOX.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

NULL_TOKENS = {"", "null", "none", "n/a", "na", "-"}  # 统一视为空值的字面量（小写比较）

def p(title):
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)

def clean_text(v):
    """去首尾半角/全角空格；空值字面量归一为 None。"""
    if v is None:
        return None
    s = str(v).strip().strip("　").strip()
    if s.lower() in NULL_TOKENS:
        return None
    return s

def parse_decimal(v, field="数值"):
    """解析金额：剥离 ¥ / ￥ / 千分位逗号后用 Decimal 精确表示，拒绝非数字。"""
    s = clean_text(v)
    if s is None:
        raise ValueError(f"{field}为空")
    s2 = s.replace("¥", "").replace("￥", "").replace(",", "").strip()
    try:
        d = Decimal(s2)
    except InvalidOperation:
        raise ValueError(f"{field}非合法数值: {s!r}") from None
    if not d.is_finite():
        raise ValueError(f"{field}不是有限数: {s!r}")
    return d

def parse_positive_int(v, field="数量"):
    """正整数校验：兼容 '1,280' 与 '2.0'，拒绝 0、负数与小数杯数如 '2.5'。"""
    d = parse_decimal(v, field)
    if d != d.to_integral_value() or d <= 0:
        raise ValueError(f"{field}必须为正整数: {v!r}")
    return int(d)

def parse_bool(v, field="布尔"):
    """布尔解析：是/true/1/yes -> True；否/false/0/no -> False；空 -> False。"""
    s = clean_text(v)
    if s is None:
        return False
    low = s.lower()
    if low in {"是", "true", "1", "yes", "y"}:
        return True
    if low in {"否", "false", "0", "no", "n"}:
        return False
    raise ValueError(f"{field}无法识别: {v!r}")

def safe_cell(v):
    """CSV 防公式注入：以 = + - @ 开头的字符串前补单引号，防 Excel 当公式执行。"""
    if v is None:
        return ""
    s = str(v)
    if s and s[0] in ("=", "+", "-", "@"):
        return "'" + s
    return s

p("第 1 段：CSV 结构真相（BOM / 引号内逗号与换行 / newline=''）")

csv_path = SANDBOX / "门店日报_脏.csv"
csv_header = ["order_id", "sku_name", "qty", "unit_price", "use_coupon", "note"]
csv_rows_raw = [
    ["P001", " 珍珠奶茶 ", "2", "12.00", "否", "正常"],
    ["P002", "草莓,奶盖", "3", "16.5", "是", "去冰,少糖"],
    ["P003", "团购柠檬水", "1,280", "3.50", "否", "公司下午茶团购"],
    ["P004", "杨枝甘露", "4", "18.00", "true", "少冰\n多加西米"],
    ["P005", "冰美式", " 2 ", "¥18.00", "是", "优惠券抵扣"],
    ["P006", "抹茶拿铁", "1", "16", "TRUE", ""],
    ["P007", "热可可", "2.0", "14.00", "0", "堂食"],
    ["P008", "满杯红柚", "2", "13.00", "否", "=SUM(1,2)"],
    ["", "芝士葡萄", "2", "15.00", "否", "缺单号坏行"],
    ["P010", "抹茶拿铁", "-3", "19.00", "否", "负数杯数坏行"],
    ["P011", "生椰拿铁", "abc", "18.00", "否", "数量非数字坏行"],
    ["P012", "桂花乌龙"],  # 故意只有 2 列（缺 4 列）
    ["P013", "柠檬红茶", "1", "11.00", "否", "正常", "多出的垃圾列"],  # 故意 7 列（多 1 列）
]
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(csv_header)
    w.writerows(csv_rows_raw)

raw_text_utf8 = csv_path.read_text(encoding="utf-8")  # 故意用 utf-8 读看 BOM 残留
first_field = raw_text_utf8.splitlines()[0].split(",")[0]
print("用 utf-8 读 BOM 文件首列名 repr：", repr(first_field))
print("逻辑数据行数（csv.reader 减表头）：", end="")
with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
    rdr = csv.reader(f)
    hdr = next(rdr)
    parsed_rows = list(rdr)
logical_n = len(parsed_rows)
physical_n = len(raw_text_utf8.splitlines())
print(f"{logical_n} 行；文件物理行数：{physical_n} 行（差值来自引号内换行）")
print("表头读取（utf-8-sig）：", hdr)
p002 = parsed_rows[1]
print("P002 含逗号字段：sku_name =", repr(p002[1]), "| note =", repr(p002[5]))
print("P004 含换行备注：note =", repr(parsed_rows[3][5]))

with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
    dict_rows = list(csv.DictReader(f, restkey="__extra__", restval=None))
print("DictReader 缺列行（倒数第 2 行 P012）补 None 后的 qty 值：", repr(dict_rows[-2]["qty"]))
print("DictReader 多列行（最后一行 P013）restkey '__extra__' 值：", dict_rows[-1].get("__extra__"))

p("第 2 段：字段清洗、Decimal 金额精度与坏行隔离漏斗")

print("浮点对比：0.1 + 0.2 =", repr(0.1 + 0.2), "等于 0.3 吗？", 0.1 + 0.2 == 0.3)
print("Decimal 对比：Decimal('0.1') + Decimal('0.2') =",
      Decimal("0.1") + Decimal("0.2"), "等于 0.3 吗？",
      Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))
print("千分位与货币符号解析：'1,280' ->", parse_positive_int("1,280"),
      "| '¥18.00' ->", parse_decimal("¥18.00"))

def clean_pos_row(row_dict):
    """清洗单行门店 CSV；返回 (clean_dict_or_None, errors_list)。"""
    errs = []
    if row_dict.get("__extra__"):
        errs.append("多余列: " + repr(row_dict["__extra__"]))
    oid = clean_text(row_dict.get("order_id"))
    sku = clean_text(row_dict.get("sku_name"))
    if not oid:
        errs.append("order_id 为空")
    if not sku:
        errs.append("sku_name 为空")
    qty = None
    price = None
    coupon = False
    try:
        qty = parse_positive_int(row_dict.get("qty"), "qty")
    except ValueError as e:
        errs.append(str(e))
    try:
        price = parse_decimal(row_dict.get("unit_price"), "unit_price")
        if price < 0:
            errs.append("unit_price 不能为负")
            price = None
    except ValueError as e:
        errs.append(str(e))
    try:
        coupon = parse_bool(row_dict.get("use_coupon"), "use_coupon")
    except ValueError as e:
        errs.append(str(e))
    if errs:
        return None, errs
    amount = (price * qty).quantize(Decimal("0.01"))
    return {
        "order_id": oid,
        "channel": "门店POS",
        "sku_name": sku,
        "qty": qty,
        "unit_price": price,
        "amount": amount,
        "coupon_flag": coupon,
        "note": clean_text(row_dict.get("note")) or "",
    }, []

csv_ok, csv_bad = [], []
for idx, r in enumerate(dict_rows, start=2):  # 逻辑记录序号（从第 2 条记录起为数据行）
    c, errs = clean_pos_row(r)
    if c is not None:
        csv_ok.append(c)
    else:
        csv_bad.append((idx, r.get("order_id"), "; ".join(errs)))

print(f"CSV 清洗漏斗：总逻辑数据行 {len(dict_rows)} = 有效 {len(csv_ok)} + 坏行 {len(csv_bad)} ->",
      len(dict_rows) == len(csv_ok) + len(csv_bad))
for ln, oid, msg in csv_bad:
    print(f"  坏行明细（逻辑记录序 {ln}）：order_id={oid!r}，原因：{msg}")
csv_qty_sum = sum(r["qty"] for r in csv_ok)
csv_amt_sum = sum((r["amount"] for r in csv_ok), Decimal("0.00"))
print(f"CSV 有效合计：杯数 {csv_qty_sum}，销售额 {csv_amt_sum} 元")

p("第 3 段：JSON 解析（BOM / 重复键 / 类型映射）与嵌套订单展开")

json_raw_text = """{
  "platform": "外卖平台A",
  "orders": [
    {"order_no": "W101", "status": "completed", "shop": {"name": "万达店", "city": "杭州"},
     "coupon": {"code": "NEW5", "discount": 5}, "items": [
       {"sku": "珍珠奶茶", "qty": 2, "price": 12.0}, {"sku": "冰美式", "qty": 1, "price": 15.0}]},
    {"order_no": "W102", "status": "completed", "shop": {"name": "滨江店", "city": "杭州"},
     "coupon": null, "items": [{"sku": "柠檬水", "qty": 3, "price": 5}]},
    {"order_no": "W103", "status": "completed", "shop": {"name": "西湖店", "city": "杭州"},
     "items": [{"sku": "草莓奶盖", "qty": 1, "price": 18}, {"sku": "杨枝甘露", "qty": 2, "price": 20}]},
    {"order_no": "W104", "status": "cancelled", "shop": {"name": "万达店", "city": "杭州"},
     "coupon": null, "items": [{"sku": "珍珠奶茶", "qty": 10, "price": 12}]},
    {"order_no": "W105", "status": "completed", "shop": {"name": "城西店", "city": "宁波"},
     "coupon": {"code": "VIP3", "discount": 3}, "items": [{"sku": "生椰拿铁", "qty": 2, "price": 19}]},
    {"order_no": "W106", "status": "cancelled", "shop": {"name": "万达店", "city": "杭州"},
     "items": [{"sku": "生椰拿铁", "qty": 4, "price": 19}], "status": "completed"}
  ]
}"""
json_path = SANDBOX / "外卖订单_嵌套.json"
json_path.write_text(json_raw_text, encoding="utf-8")

dup_records = []

def recording_pairs_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d and k not in dup_records:
            dup_records.append(k)  # 记录重复键名（本例只关心 status 重复）
        d[k] = v
    return d

dup_records.clear()
data_default = json.loads(json_raw_text, object_pairs_hook=recording_pairs_hook)  # 取值规则与默认一致（后值覆盖），顺带记录重复键名
naive_orders = data_default["orders"]
w106_naive = [o for o in naive_orders if o["order_no"] == "W106"][0]
print("默认 json.loads 看 W106 的 status：", w106_naive["status"], "（原始文本里它第一次写的是 cancelled！）")
print("本 JSON 中出现过重复键的键名列表（object_pairs_hook 捕获）：", dup_records)

try:
    json.loads("﻿" + '{"a": 1}')
except json.JSONDecodeError as e:
    print("JSON 带 BOM 用 json.loads 直接解析异常：", type(e).__name__ + ":", str(e))

bad_order_nos = set()
order_nos_in_dups = []

def order_aware_hook(pairs):
    d = {}
    dups = []
    for k, v in pairs:
        if k in d:
            dups.append(k)
        d[k] = v
    # 若这个字典本身是订单对象（含 order_no），把重复键信息登记到订单号上
    if "order_no" in d and dups:
        bad_order_nos.add(d["order_no"])
        order_nos_in_dups.append((d["order_no"], list(dups)))
    return d

data_strict = json.loads(json_raw_text, object_pairs_hook=order_aware_hook)
print("含重复键被标记的订单与重复键名：", order_nos_in_dups)

def flatten_dict(d, parent_key="", sep="."):
    """把嵌套字典拍平成一层（列表不在这里展开，单独 explode）。"""
    out = {}
    for k, v in (d or {}).items():
        nk = f"{parent_key}{sep}{k}" if parent_key else str(k)
        if isinstance(v, dict):
            out.update(flatten_dict(v, nk, sep=sep))
        else:
            out[nk] = v
    return out

json_item_rows, json_order_funnel = [], {"completed_ok": 0, "status_excluded": 0, "dup_key_rejected": 0}
for o in data_strict["orders"]:
    ono = o.get("order_no")
    if ono in bad_order_nos:
        json_order_funnel["dup_key_rejected"] += 1
        continue
    if o.get("status") != "completed":
        json_order_funnel["status_excluded"] += 1
        continue
    json_order_funnel["completed_ok"] += 1
    shop_city = (o.get("shop") or {}).get("city")
    coupon_disc = Decimal(str((o.get("coupon") or {}).get("discount", 0)))
    for it in o.get("items") or []:  # 数组展开（explode）：1 订单 N 商品 -> N 行明细
        qty = int(it.get("qty") or 0)
        price = Decimal(str(it.get("price") or 0)).quantize(Decimal("0.01"))
        json_item_rows.append({
            "order_id": ono,
            "channel": "外卖平台",
            "sku_name": it.get("sku"),
            "qty": qty,
            "unit_price": price,
            "amount": (price * qty).quantize(Decimal("0.01")),
            "coupon_flag": bool(o.get("coupon")),
            "note": f"{o.get('shop', {}).get('name', '')}/{shop_city}/券减免{coupon_disc}",
        })

total_orders = len(data_strict["orders"])
f_sum = sum(json_order_funnel.values())
assert total_orders == f_sum
json_amt_sum = sum((r["amount"] for r in json_item_rows), Decimal("0.00"))
json_qty_sum = sum(r["qty"] for r in json_item_rows)
naive_gmv = sum(
    Decimal(str(it["price"])) * int(it["qty"])
    for o in naive_orders if o["status"] == "completed"
    for it in o["items"]
)
print(f"JSON 订单漏斗：总订单 {total_orders} = 有效完成 {json_order_funnel['completed_ok']} + "
      f"取消剔除 {json_order_funnel['status_excluded']} + 重复键拒收 {json_order_funnel['dup_key_rejected']}")
print(f"JSON 展开后有效商品明细行数：{len(json_item_rows)} 行，杯数 {json_qty_sum}，金额 {json_amt_sum} 元")
print(f"若相信默认重复键覆盖：有效 GMV 会变成 {naive_gmv} 元（虚增 {naive_gmv - json_amt_sum} 元）")
demo_flat = flatten_dict((data_strict["orders"][0]).get("shop") or {}, parent_key="shop", sep=".")
print("shop 扁平化示例：", demo_flat, "| 第 3 单缺 coupon 时 .get 取值：",
      (data_strict["orders"][2].get("coupon") or {}).get("discount"))

p("第 4 段：CSV 与 JSON 双向转换（类型 schema / Decimal 序列化 / 防注入）")

combined_rows = csv_ok + json_item_rows
comb_amt_sum = sum((r["amount"] for r in combined_rows), Decimal("0.00"))
comb_qty_sum = sum(r["qty"] for r in combined_rows)
print(f"合并经营明细：{len(csv_ok)} + {len(json_item_rows)} = {len(combined_rows)} 行，"
      f"总杯数 {comb_qty_sum}，总 GMV {comb_amt_sum} 元")

def to_json_ready(rec):
    """把含 Decimal 的 Python 字典转成 JSON 安全类型：金额用字符串保精度，数量 int，布尔 bool。"""
    return {
        "order_id": str(rec["order_id"]),
        "channel": str(rec["channel"]),
        "sku_name": str(rec["sku_name"]),
        "qty": int(rec["qty"]),
        "unit_price": format(rec["unit_price"], "f"),
        "amount": format(rec["amount"], "f"),
        "coupon_flag": bool(rec["coupon_flag"]),
        "note": str(rec["note"]),
    }

def decimal_default(obj):
    """json.dumps 的 default 兜底：Decimal 转字符串而不是 float，避免二次精度损失。"""
    if isinstance(obj, Decimal):
        return format(obj, "f")
    raise TypeError(f"不支持的类型: {type(obj).__name__}")

try:
    json.dumps({"amount": Decimal("12.50")}, ensure_ascii=False)
except TypeError as e:
    print("直接序列化 Decimal 异常：", type(e).__name__ + ":", str(e))
print("用 default 序列化 Decimal：", json.dumps({"amount": Decimal("12.50")}, default=decimal_default, ensure_ascii=False))

merged_json_path = OUT_DIR / "merged_clean.json"
with open(merged_json_path, "w", encoding="utf-8") as f:
    json.dump([to_json_ready(r) for r in combined_rows], f, ensure_ascii=False, indent=2)

SCHEMA = {
    "qty": lambda v: int(v),
    "unit_price": lambda v: parse_decimal(v, "unit_price"),
    "amount": lambda v: parse_decimal(v, "amount"),
    "coupon_flag": lambda v: parse_bool(v, "coupon_flag"),
}

def restore_types(raw_dict, schema=SCHEMA):
    out = dict(raw_dict)
    for k, fn in schema.items():
        if k in out:
            out[k] = fn(out[k])
    return out

reloaded = [restore_types(r) for r in json.loads(merged_json_path.read_text(encoding="utf-8"))]
assert len(reloaded) == len(combined_rows)
assert sum((r["amount"] for r in reloaded), Decimal("0")) == comb_amt_sum
assert {r["order_id"] for r in reloaded} == {r["order_id"] for r in combined_rows}
assert isinstance(reloaded[0]["qty"], int) and isinstance(reloaded[0]["coupon_flag"], bool)

clean_csv_path = OUT_DIR / "clean_sales_detail.csv"
fields = ["order_id", "channel", "sku_name", "qty", "unit_price", "amount", "coupon_flag", "note"]
with open(clean_csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in reloaded:
        w.writerow({k: safe_cell(r[k]) for k in fields})

with open(clean_csv_path, "r", encoding="utf-8-sig", newline="") as f:
    reread_csv = [restore_types(r) for r in csv.DictReader(f)]
assert len(reread_csv) == len(combined_rows)
assert sum((r["amount"] for r in reread_csv), Decimal("0")) == comb_amt_sum
assert {r["order_id"] for r in reread_csv} == {r["order_id"] for r in combined_rows}
with open(clean_csv_path, encoding="utf-8-sig", newline="") as f:
    raw_injection_cell = [r["note"] for r in csv.DictReader(f) if r["order_id"] == "P008"][0]
print("往返对账：CSV -> JSON -> CSV 行数/GMV/主键集合完全一致 -> True")
print("P008 备注原值 '=SUM(1,2)' 导出防注入后单元格值 repr：", repr(raw_injection_cell))
print("合并 JSON 文件字节数：", merged_json_path.stat().st_size,
      "| 干净 CSV 字节数：", clean_csv_path.stat().st_size)

rej_csv_path = OUT_DIR / "rejected_rows.csv"
with open(rej_csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["logical_row_no", "order_id", "reasons"])
    for ln, oid, msg in csv_bad:
        w.writerow([ln, safe_cell(oid or ""), safe_cell(msg)])

p("第 5 段：大文件内存与耗时实测（tracemalloc 与计时分开测）")

big_csv = SANDBOX / "大表_20万行.csv"
N_BIG = 200_000
with open(big_csv, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["oid", "qty", "price"])
    for i in range(N_BIG):
        w.writerow([f"B{i}", (i % 5) + 1, "10.50"])
print("20 万行 CSV 文件大小（MB）：", round(big_csv.stat().st_size / 1024 / 1024, 2))

def naive_load_all_csv(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))  # 20 万个 dict 全进内存
    return sum(Decimal(r["price"]) * int(r["qty"]) for r in rows)

def stream_csv(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f)
        next(rdr, None)
        return sum(Decimal(r[2]) * int(r[1]) for r in rdr)  # 每次只驻留当前一行

tracemalloc.start()
naive_load_all_csv(big_csv)
_, peak_all = tracemalloc.get_traced_memory()
tracemalloc.stop()

tracemalloc.start()
res_stream = stream_csv(big_csv)
_, peak_stream = tracemalloc.get_traced_memory()
tracemalloc.stop()

t0 = time.perf_counter()
res_all = naive_load_all_csv(big_csv)
t_all = time.perf_counter() - t0
t0 = time.perf_counter()
stream_csv(big_csv)
t_stream = time.perf_counter() - t0

assert res_all == res_stream
print(f"20 万行 CSV 结果一致 True（合计 {res_all} 元）")
print(f"tracemalloc 峰值内存：整读 list[dict] {peak_all:,} B vs 流式逐行 {peak_stream:,} B "
      f"（省约 {peak_all / peak_stream:.1f} 倍）")
print(f"独立耗时（未开 tracemalloc，单次实测有波动）：整读 {t_all:.4f}s vs 流式 {t_stream:.4f}s")

big_json = SANDBOX / "大数组_5万单.json"
big_jsonl = SANDBOX / "大数组_5万单.jsonl"
N_J = 50_000
orders_big = [{"id": i, "amt": round((i % 20) + 0.5, 2)} for i in range(N_J)]
big_json.write_text(json.dumps(orders_big), encoding="utf-8")
with open(big_jsonl, "w", encoding="utf-8") as f:
    for o in orders_big:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")

tracemalloc.start()
with open(big_json, encoding="utf-8") as f:
    all_j = json.load(f)  # 标准库 json 一次性反序列化整个数组进内存
s1 = sum(Decimal(str(o["amt"])) for o in all_j)
_, peak_j = tracemalloc.get_traced_memory()
tracemalloc.stop()

tracemalloc.start()
s2 = Decimal("0")
n_jl = 0
with open(big_jsonl, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        s2 += Decimal(str(json.loads(line)["amt"]))
        n_jl += 1
_, peak_jl = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert s1 == s2 and n_jl == N_J
print(f"5 万单 JSON：标准库整读数组峰值 {peak_j:,} B vs JSON Lines 逐行流式 {peak_jl:,} B "
      f"（省约 {peak_j / peak_jl:.1f} 倍，金额一致 True）")

p("第 6 段：三错误隔离实测与正解断言")

try:
    with open(csv_path, encoding="utf-8", newline="") as f:
        r = next(csv.DictReader(f))
        _ = r["order_id"]  # 触发 KeyError
    print("错误 1 未触发（异常）")
except Exception as e:
    print(f"错误 1（BOM 致列名错位崩溃）：{type(e).__name__}: {e}")
with open(csv_path, encoding="utf-8-sig", newline="") as f:
    r_good = next(csv.DictReader(f))
assert r_good["order_id"] == "P001"

mini_csv = SANDBOX / "极简三列对账.csv"
mini_csv.write_text('order_id,qty,note\nA1,2,正常\nA2,"1,280",团购大单\nA3,3,"少冰,多糖"\n', encoding="utf-8-sig")
naive_cups = 0
with open(mini_csv, encoding="utf-8-sig", newline="") as f:
    lines = f.read().splitlines()[1:]  # 跳过表头，逐行硬 split(',')
    for ln in lines:
        parts = ln.split(",")
        naive_cups += int(parts[1].strip('"'))  # A2 行 parts[1] 是 '"1' -> 1，不报错！
with open(mini_csv, encoding="utf-8-sig", newline="") as f:
    good_cups = sum(parse_positive_int(row["qty"]) for row in csv.DictReader(f))
print(f"错误 2（split(',') 拆裂千分位，静默少算）：朴素得 {naive_cups} 杯 vs 正解 {good_cups} 杯（漏算 {good_cups - naive_cups} 杯）")
assert naive_cups == 6 and good_cups == 1285 and naive_cups != good_cups

naive_w106_in = w106_naive["status"] == "completed"
strict_w106_rejected = "W106" in bad_order_nos
print(f"错误 3（JSON 重复键后值静默覆盖）：默认解析把 W106 当作有效完成单={naive_w106_in}；"
      f"正解重复键拦截并拒收 W106={strict_w106_rejected}")
assert naive_w106_in is True and strict_w106_rejected is True and json_amt_sum == Decimal("150.00")

try:
    json.loads('{\n  "order_no": "X1",\n  "qty": 2,\n}')
except json.JSONDecodeError as e:
    print(f"附加边界：尾逗号非法 JSON 定位（lineno={e.lineno}, colno={e.colno}, msg={e.msg}）")

print("\nALL_ASSERTIONS_PASSED")
```

## 十、运行方法与项目文档

### 1. 命令行运行

在代码所在目录打开终端运行（也可直接写完整路径）：

```bash
python 第54课_CSV与JSON数据处理工具.py
```

运行工程包单元测试（在工程包上级目录，即 `项目/` 目录下执行）：

```bash
python -m unittest csv_json_tool.test_csv_json_tool -v
```

### 2. 自动生成的产物

- 演示沙箱 第54课_演示数据目录（随程序自动创建）：`门店日报_脏.csv`（utf-8-sig 带 BOM）、`外卖订单_嵌套.json`（含重复键 W106）、`极简三列对账.csv`（错误 2 专用）、`大表_20万行.csv`、`大数组_5万单.json`、`大数组_5万单.jsonl`；
- 输出目录 第54课_CSV与JSON处理输出目录（随程序自动创建）：`clean_sales_detail.csv`（1,031 B）、`merged_clean.json`（3,169 B）、`rejected_rows.csv`（209 B）、`report.md`（446 B）；
- 打包源码：`第54课_csv_json_tool_工程包.zip`（9276 B）；
- 13 要素项目文档：随课生成的 13 要素项目文档。

## 十一、CSV与JSON处理的性能与内存实测取舍

### 1. 理论复杂度

- **CSV 读取与清洗**：文件有 N 条逻辑数据记录、每行固定 C 个字段（C 很小可视为常数）。逐行处理时间复杂度 **O(N·C) = O(N)**；只保留当前行或只累加合计时额外空间复杂度 **O(1)**（相对行数 N 而言）；若像 `list(DictReader)` 一样把全部字典存进列表，空间复杂度 **O(N)**（且每行是一个含多个键值对引用和哈希桶的 dict，单对象开销远大于 CSV 原始文本字节数）。
- **JSON 解析与扁平化展开**：输入 JSON 文本长度为 B 字节，`json.loads` 时间复杂度 **O(B)**、空间复杂度 **O(B)**（解析树+字符串对象+缩进文档结构）；`flatten_dict` 处理总键数 K，复杂度 **O(K)**；数组展开 `order_to_item_rows` 处理总商品项 M，输出明细行列表本身就要占 **O(M)** 空间——**如果导出目标是 CSV，完全可以逐订单 yield 明细行而不攒 `item_rows` 列表**，进一步压到 O(1) 驻留。本课为了教学展示和对账断言方便保留了列表，大文件生产环境建议改成生成器 `yield`。

### 2. 实测（内存与耗时分开测）

为什么分开测？因为 `tracemalloc` 会给每次内存分配挂钩子统计调用栈，开着它测耗时会让 Python 代码慢好几倍且扭曲对比。所以正确流程是：**先开 `tracemalloc` 只记峰值内存然后停掉，再在不开 `tracemalloc` 的情况下用 `time.perf_counter()` 单独计时**。

| 测试场景（2026-12-29 实测） | 方案 A（一次性全量进内存） | 方案 B（流式逐行/逐条） | 峰值内存差距 | 结果一致性 |
|---|---|---|---|---|
| 20 万行 CSV（3.14 MB） | `list(csv.DictReader(f))`：峰值 **57,147,313 B**，独立耗时 0.4360s | `csv.reader` 逐行生成器：峰值 **51,237 B**，独立耗时 0.2105s | 省约 **1,115.4 倍** | 金额合计均 `6,300,000.00` 元（True） |
| 5 万单 JSON | `json.load` 整读大数组：峰值 **13,611,752 B** | **JSON Lines**（.jsonl 每行独立一条 JSON）逐行 `json.loads`：峰值 **34,408 B** | 省约 **395.6 倍** | 金额合计完全一致（True），行数 50,000 |

**为什么标准库 `json` 读不了「边下载边解析」的巨型 JSON 数组？** 因为合法 JSON 数组 `[{...}, {...}]` 在语法上是一个整体值，标准库 `json` 是「完整文档解析器」，必须拿到闭合括号才能确认结构合法（不提供增量解析接口）。工程界的标准解法有两种：
1. 交换格式改用 **JSON Lines（也叫 NDJSON，每行是一个独立完整的 JSON 对象）**——每行单独 `json.loads` 就能流式处理，本课实测就是这么做的；
2. 必须用标准 JSON 数组格式且文件特别大时，引入专门的第三方流式解析库（如 `ijson`）按事件逐步解析。

注意上表单次计时（0.4360s vs 0.2105s）有系统调度波动，不能当成恒定倍率背下来；**内存差距（上千倍 / 数百倍）才是稳定、可复现的结构性差距**。这与第 15 课、第 52 课学到的原则一致：区分 Big O 复杂度与常数因子，内存和耗时分开独立测量。

## 十二、CSV与JSON处理运行结果（逐字核对）

![第54课 CSV、JSON 数据处理工具 概念图解（5/6）](/images/lessons/python-algorithm/54-05.webp)

下面是 `python 第54课_CSV与JSON数据处理工具.py` 在本机 Python 3.13.14 下的**完整真实标准输出**（本 Markdown 由脚本直接读取实跑落盘的 `run_out.txt` 注入，未经手抄，末尾 `ALL_ASSERTIONS_PASSED` 证明所有断言通过、进程退出码为 0）：

```text
================================================================
第 1 段：CSV 结构真相（BOM / 引号内逗号与换行 / newline=''）
================================================================
用 utf-8 读 BOM 文件首列名 repr： '\ufefforder_id'
逻辑数据行数（csv.reader 减表头）：13 行；文件物理行数：15 行（差值来自引号内换行）
表头读取（utf-8-sig）： ['order_id', 'sku_name', 'qty', 'unit_price', 'use_coupon', 'note']
P002 含逗号字段：sku_name = '草莓,奶盖' | note = '去冰,少糖'
P004 含换行备注：note = '少冰\n多加西米'
DictReader 缺列行（倒数第 2 行 P012）补 None 后的 qty 值： None
DictReader 多列行（最后一行 P013）restkey '__extra__' 值： ['多出的垃圾列']

================================================================
第 2 段：字段清洗、Decimal 金额精度与坏行隔离漏斗
================================================================
浮点对比：0.1 + 0.2 = 0.30000000000000004 等于 0.3 吗？ False
Decimal 对比：Decimal('0.1') + Decimal('0.2') = 0.3 等于 0.3 吗？ True
千分位与货币符号解析：'1,280' -> 1280 | '¥18.00' -> 18.00
CSV 清洗漏斗：总逻辑数据行 13 = 有效 8 + 坏行 5 -> True
  坏行明细（逻辑记录序 10）：order_id=''，原因：order_id 为空
  坏行明细（逻辑记录序 11）：order_id='P010'，原因：qty必须为正整数: '-3'
  坏行明细（逻辑记录序 12）：order_id='P011'，原因：qty非合法数值: 'abc'
  坏行明细（逻辑记录序 13）：order_id='P012'，原因：qty为空; unit_price为空
  坏行明细（逻辑记录序 14）：order_id='P013'，原因：多余列: ['多出的垃圾列']
CSV 有效合计：杯数 1296，销售额 4731.50 元

================================================================
第 3 段：JSON 解析（BOM / 重复键 / 类型映射）与嵌套订单展开
================================================================
默认 json.loads 看 W106 的 status： completed （原始文本里它第一次写的是 cancelled！）
本 JSON 中出现过重复键的键名列表（object_pairs_hook 捕获）： ['status']
JSON 带 BOM 用 json.loads 直接解析异常： JSONDecodeError: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)
含重复键被标记的订单与重复键名： [('W106', ['status'])]
JSON 订单漏斗：总订单 6 = 有效完成 4 + 取消剔除 1 + 重复键拒收 1
JSON 展开后有效商品明细行数：6 行，杯数 11，金额 150.00 元
若相信默认重复键覆盖：有效 GMV 会变成 226.0 元（虚增 76.00 元）
shop 扁平化示例： {'shop.name': '万达店', 'shop.city': '杭州'} | 第 3 单缺 coupon 时 .get 取值： None

================================================================
第 4 段：CSV 与 JSON 双向转换（类型 schema / Decimal 序列化 / 防注入）
================================================================
合并经营明细：8 + 6 = 14 行，总杯数 1307，总 GMV 4881.50 元
直接序列化 Decimal 异常： TypeError: Object of type Decimal is not JSON serializable
用 default 序列化 Decimal： {"amount": "12.50"}
往返对账：CSV -> JSON -> CSV 行数/GMV/主键集合完全一致 -> True
P008 备注原值 '=SUM(1,2)' 导出防注入后单元格值 repr： "'=SUM(1,2)"
合并 JSON 文件字节数： 3169 | 干净 CSV 字节数： 1031

================================================================
第 5 段：大文件内存与耗时实测（tracemalloc 与计时分开测）
================================================================
20 万行 CSV 文件大小（MB）： 3.14
20 万行 CSV 结果一致 True（合计 6300000.00 元）
tracemalloc 峰值内存：整读 list[dict] 57,147,313 B vs 流式逐行 51,237 B （省约 1115.4 倍）
独立耗时（未开 tracemalloc，单次实测有波动）：整读 0.3905s vs 流式 0.2281s
5 万单 JSON：标准库整读数组峰值 13,611,752 B vs JSON Lines 逐行流式 34,408 B （省约 395.6 倍，金额一致 True）

================================================================
第 6 段：三错误隔离实测与正解断言
================================================================
错误 1（BOM 致列名错位崩溃）：KeyError: 'order_id'
错误 2（split(',') 拆裂千分位，静默少算）：朴素得 6 杯 vs 正解 1285 杯（漏算 1279 杯）
错误 3（JSON 重复键后值静默覆盖）：默认解析把 W106 当作有效完成单=True；正解重复键拦截并拒收 W106=True
附加边界：尾逗号非法 JSON 定位（lineno=3, colno=11, msg=Illegal trailing comma before end of object）

ALL_ASSERTIONS_PASSED
```

### 输出要点核对

- CSV 首列名 `repr` 对比：用 `utf-8` 读是 `'\\ufefforder_id'`，用 `utf-8-sig` 读表头第 1 项是 `'order_id'`；物理行 15 vs 逻辑数据行 13；P002 的 `'草莓,奶盖'` 和 `'去冰,少糖'` 完整保留在一个字段里；P004 的 `'少冰\\n多加西米'` 完整保留换行。
- 5 条坏行隔离原因与序号全部打印，漏斗 `13 = 有效 8 + 坏行 5`；有效杯数 1,296、金额 `4731.50` 元。
- W106 默认解析 `status` 为 `completed`，hook 捕获重复键 `['status']` 并精确标记到 `W106`；严格口径 GMV `150.00` 元 vs 默认被篡改口径 `226.0` 元（虚增 `76.00` 元）。
- 合并后 14 行、1,307 杯、`4881.50` 元；三重往返对账一致 True；防注入后单元格值 `"'=SUM(1,2)"`；三错误全部按预期复现（1 崩溃 `KeyError: 'order_id'`、2 静默 6 杯 vs 1285 杯、3 静默 W106 被洗成完成单 True 且正解拒收 True）。

## 十三、CSV与JSON处理单元测试与项目验收

### 1. 单元测试实跑结果

在 `项目/` 目录执行 `python -m unittest csv_json_tool.test_csv_json_tool -v`，实跑退出码 0，完整输出如下（测试框架输出到 stderr，已合并捕获核对）：

```text
test_01_bom_and_multiline_csv (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_01_bom_and_multiline_csv) ... ok
test_02_decimal_and_positive_int (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_02_decimal_and_positive_int) ... ok
test_03_clean_row_buckets (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_03_clean_row_buckets) ... ok
test_04_restkey_restval_and_stream (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_04_restkey_restval_and_stream) ... ok
test_05_json_bom_and_error_position (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_05_json_bom_and_error_position) ... ok
test_06_duplicate_key_detection (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_06_duplicate_key_detection) ... ok
test_07_flatten_and_missing_keys (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_07_flatten_and_missing_keys) ... ok
test_08_csv_json_roundtrip_and_injection (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_08_csv_json_roundtrip_and_injection) ... ok
test_09_empty_and_boundary_inputs (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_09_empty_and_boundary_inputs) ... ok
test_10_full_pipeline_and_no_self_pollution (csv_json_tool.test_csv_json_tool.TestCsvJsonTool.test_10_full_pipeline_and_no_self_pollution) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.027s

OK
```

### 2. 10 个测试用例覆盖了什么？

| 用例 | 验证点 | 关键断言 |
|---|---|---|
| `test_01` | UTF-8 BOM 与引号内换行/逗号 | `utf-8` 读首字符为 `\\ufeff`；`utf-8-sig` 表头干净；备注含换行与逗号原样保留；物理 3 行仅 1 条数据 |
| `test_02` | Decimal 精度、千分位、非法数量边界 | `1,280→1280`、`2.0→2`、`¥18.00→Decimal('18.00')`；`0/-3/2.5/abc/空` 全部抛 `ValueError` |
| `test_03` | 行清洗纯函数与错误收集 | 空 order_id、多余列返回 `None`；正常行金额 `11.00`、`"TRUE"` 解析为 `True` |
| `test_04` | `restkey`/`restval` 与流式迭代 | 缺列补 `None`、多列进 `extra` 列表；`iter_csv_rows` 产出 2 行 |
| `test_05` | JSON BOM 报错原文与 `lineno` 定位 | 默认 `json.loads` 带 BOM 抛 `JSONDecodeError` 且含 `BOM`；尾逗号 `lineno=2`；`read_json_file` 兼容 BOM 文件 |
| `test_06` | 重复键默认覆盖 vs hook 捕获 | 默认解析得 `completed`；严格解析 `dup_orders == {'W1': ['status']}` |
| `test_07` | 嵌套扁平化与缺键安全 | `flatten_dict` 拼路径 `root.shop.addr.city`、列表原样保留；空字典 `.get` 返回 `None` |
| `test_08` | 公式注入与 schema 类型恢复 | `=SUM(1,2)` 导出变 `'=SUM(1,2)`；`"+86"` 加单引号；`"2"/"10.50"/"true"` 恢复成 `int/Decimal/bool` |
| `test_09` | 空输入边界 | 只有表头的 CSV 返回 `[]`；空字典扁平化 `{}`；`{"orders": []}` 正常解析 |
| `test_10` | 完整流水线对账、幂等与防自我污染 | 连跑两次（同一 `out_dir`）summary 字典完全相等；13/8/5、4731.50、6 单 150.00、合并 14 行 4881.50 全部精确匹配 |

测试文件全部使用 `tempfile.TemporaryDirectory()` 临时目录写输出，`test_10` 故意在同一个 `out_dir` 连续跑两次流水线验证幂等且不自我污染——吸取了第 51 课「测试输出目录混进被搜索目录导致二次搜索命中翻倍」的教训。

## 十四、CSV与JSON处理常见错误与解决方法

![第54课 CSV、JSON 数据处理工具 概念图解（6/6）](/images/lessons/python-algorithm/54-06.webp)

### 1. 本课重点三错误（已在主脚本第 6 段隔离实跑复现）

- **错误 1（崩溃型）：CSV 带 BOM 却用 `utf-8` 打开**
  - 错误写法：`open(csv_path, encoding="utf-8")` 后 `csv.DictReader(f)` 再 `row["order_id"]`。
  - 实跑报错：`KeyError: 'order_id'`（因为真实键名是 `'\\ufefforder_id'`）。
  - 正解与断言：`open(csv_path, encoding="utf-8-sig", newline="")` → `row["order_id"] == "P001"` 断言通过。同类教训在 JSON 文件里对应「带 BOM 字符串直接 `json.loads` 抛 `JSONDecodeError`」，解法是读文件统一 `utf-8-sig`。

- **错误 2（静默型）：用 `line.split(",")` 硬切 CSV**
  - 错误写法：在 `order_id,qty,note` 三列文件里用 `parts = ln.split(",")` 再 `int(parts[1].strip('"'))` 统计总杯数。
  - 实跑结果：A2 行 `"1,280"` 被拆成 `'"1'` 和 `'280"'`，`int('1')` 算成 1 杯——程序**不报错、不抛异常，平静地给出错误答案**：朴素合计 **6 杯**，正解合计 **1,285 杯**，悄悄漏算 **1,279 杯**！如果备注里还有逗号，后面的列全部错位。
  - 正解与断言：`csv.DictReader` + `parse_positive_int` → `good_cups == 1285`，断言 `naive_cups != good_cups` 验证错误确实复现（而不是靠脑补说它会错）。

- **错误 3（静默型）：盲信默认 `json.loads` 处理重复键 JSON**
  - 错误写法：直接 `data = json.loads(text)` 然后按 `o["status"] == "completed"` 汇总 GMV。
  - 实跑结果：W106 原始文本先写 `"cancelled"` 后写 `"completed"`，默认解析后值覆盖前值，W106 被当成有效完成单（布尔检查为 `True`），GMV 从 `150.00` 虚增到 `226.0` 元。
  - 正解与断言：用带 `object_pairs_hook` 的严格解析器捕获含重复键的订单号，拒收 W106 → 断言 `"W106" in bad_order_nos` 且严格 GMV `== Decimal("150.00")` 通过。

### 2. 其他高频坑速查表

| 常见坑 | 后果 | 正确做法 |
|---|---|---|
| 读 CSV 不传 `newline=""` | 引号内换行处理异常、多余空行 | `open(path, newline="", encoding="utf-8-sig")` |
| `bool("False")` 或 `bool("否")` 转布尔 | 非空字符串全是 `True` | 用白名单映射 `true/1/yes/是` 与 `false/0/no/否` |
| 直接用 `float` 累加金额 | 出现 `xxx.999999` 尾差、对账差几分钱 | `Decimal` + `quantize(Decimal("0.01"))` |
| `Decimal(x)` 直接吃 float | 把二进制浮点近似误差（如 `Decimal(0.1)` 的长尾巴）带进来 | `Decimal(str(x))` 或先解析字符串 |
| 只写 `.get("coupon", {})` 防 null | 键存在但值为 `null` 时仍返回 `None` 崩 `TypeError` | 用 `(o.get("coupon") or {})` 同时兜缺键和 null |
| 把 JSON 键名含 `.` 的拍平结果再 `split(".")` | 键名错位、还原层级失败 | 拍平键只作扁平列名用，或改用非业务分隔符并做转义约定 |
| `json.dumps` 默认 `ensure_ascii=True` | 中文全变 `\\u73e0\\u73e0` 转义，可读性差、体积变大 | 面向人或中文系统传 `ensure_ascii=False` |
| 手写字符串拼接 JSON | 引号没转义、出现大写 `True` 导致对方解析失败 | 一律用 `json.dumps` / `json.dump` |
| 导出 CSV 不防 `=+-@` 开头值 | Excel 打开触发公式执行（公式注入） | `safe_cell` 前置英文单引号 `'`，配 `utf-8-sig` 和 `newline=""` |
| 开着 `tracemalloc` 测运行耗时 | 耗时被测量器严重放大、结论失真 | 内存与耗时分开跑（先测内存关栈，再独立计时） |

## 十五、实际应用场景与第三方库对照（了解）

### 1. 本课工具的真实落地场景

- **连锁门店/电商财务对账**：各分店 Excel 日报（CSV）与平台接口 JSON 订单合并成统一明细账，自动隔离坏行给运营返修，杜绝取消单、重复单虚增收款。
- **数据接口落库前的 ETL 清洗**：后端或数仓在把外部 API JSON 写入数据库前，先做嵌套扁平化、字段类型恢复和必填校验，避免脏数据污染下游报表。
- **日志与埋点大数据处理**：超大数据文件用 JSON Lines（.jsonl）逐行 `json.loads` 或 CSV 逐行 `csv.reader` 流式聚合，单机几 GB 内存也能处理几十 GB 日志。
- **跨部门安全报表分发**：导出给业务同事的 CSV 统一带 BOM 且防公式注入，避免对方双击打开乱码或被恶意单元格公式攻击。

### 2. 第三方库对照（本课未安装，仅作后续选型参考）

第 9 节学过评估第三方库不能只看 Stars 和宣传性能，要看官方文档、维护频率、Python 3.13 兼容性与测试生态。以下库在数据处理领域很常见，**本课没有安装它们，也没有实测它们的性能，下面只列出设计定位供你日后选型时去官方文档核对**：

| 第三方库 | 定位与解决什么问题 | 与本课标准库方案的区别 | 何时考虑引入 |
|---|---|---|---|
| `pandas` | 表格数据分析与处理框架（DataFrame），读写 CSV/JSON/Excel，做透视表、缺失值填充、分组聚合 | 一把梭但依赖较重（含 numpy 等），默认浮点/NaN 口径与财务精确 `Decimal` 口径不同，要注意 `dtype` 与类型转换 | 需要复杂交互式分析、多维透视、拼表且团队熟悉 pandas 时 |
| `polars` | Rust 编写的高速 DataFrame 引擎，惰性执行与多线程并行 | 性能定位强、表达式 API 现代化，但属于额外编译型依赖，需确认平台与版本兼容 | 数据量上千万行且 pandas 成为明显瓶颈时 |
| `orjson` | 用 Rust 实现的快速 JSON 序列化/反序列化库 | 速度快、原生支持输出 bytes，但接口与标准库 `json` 有细节差异（如不支持所有 `default` 场景、默认输出紧凑格式） | JSON 编解码本身成为已实测确认的 CPU 瓶颈时 |
| `ijson` | 流式（迭代式）JSON 解析器，支持对标准 JSON 数组边读边 `yield` 元素 | 补上了标准库 `json` 不能流式读巨型 JSON 数组的短板，代价是纯 Python 解析器速度较慢（另有 yajl 后端） | 必须读入第三方固定的大 JSON 数组且内存不够时 |

**第三方库研究的正确姿势**：先确认官方仓库/文档地址（如 `https://pypi.org/project/pandas/`、`https://pypi.org/project/ijson/`）的最近发布日期、CI 测试与 Python 版本支持矩阵，在**虚拟环境（venv）**里安装，用 `timeit`/`tracemalloc` 在**同一份输入数据、同一个功能口径**下跑基准对比，绝不把宣传页的倍数写成自己验证过的结论。

## 十六、本课重点回顾

### 1. 难度分层（本课必须掌握 / 只需了解 / 后续深入）

| 层级 | 内容 |
|---|---|
| **本课必须掌握** | CSV 用 `utf-8-sig` + `newline=""` + `csv` 模块；不 `split(',')`；BOM 与引号内逗号/换行原理；`restkey`/`restval`；用 `Decimal` 算钱；纯函数清洗 + 坏行隔离 + 漏斗守恒断言；JSON 6 种类型映射、`utf-8-sig` 读文件、`.get` 配 `or` 防 null/缺键；`object_pairs_hook` 查重复键思想；按 schema 恢复 CSV 类型、Decimal 用字符串保精度序列化、`safe_cell` 防注入 |
| **本课只需了解** | RFC 4180 与 RFC 8259 的标准条款细节；`json.dump` 直接写文件句柄省中间字符串；JSON Lines 格式规范与适用边界；`default` 参数处理自定义类型 |
| **后续课程深入** | 用 `urllib.request`/`requests` 拉取网络 JSON 接口数据（第 55 课网络请求与数据采集）；`argparse` 做正式命令行工具参数解析（第 58 课自动化命令行工具）；多线程并发批量转换大文件（第 57 课）；第三方 pandas/ijson/orjson 选型基准测试 |

### 2. 十句话背下本课核心

1. CSV 不是按逗号硬切字符串——引号里的逗号和换行都是合法字段内容，交给 `csv` 模块处理。
2. 读写 CSV 固定三件套：`encoding="utf-8-sig"`、`newline=""`、`with open`。
3. `csv.DictReader` 缺列看 `restval`、多列看 `restkey`，取 `restkey` 用 `.get()` 防不存在。
4. 金额只用 `Decimal`，永远不要拿 `float` 累加钱。
5. 坏行要进「带原因、带逻辑记录序号的隔离桶」，既不中断整批，也不静默蒸发。
6. `json.load` 读文件、`json.loads` 读字符串；带 BOM 文件用 `utf-8-sig` 解码后再 `json.loads`。
7. `object_pairs_hook` 能在重复键被覆盖前看到原始键值对，是对付 JSON 重复键静默篡改的武器。
8. 嵌套字典拍平叫 flatten，数组列表拆成多行叫 explode；防 null 和防缺键一起用 `(d.get(k) or default)`。
9. CSV 读回全是字符串，转 JSON 前必须按 schema 恢复 `int`/`Decimal`/`bool`；Decimal 序列化成字符串最稳。
10. 转换是否成功不看「程序没崩」，看**漏斗守恒断言 + 往返行数/金额/主键三重对账**。

## 十七、课后练习（建议先独立写 20—30 分钟再看答案）

1. **手算漏斗与金额**：某 CSV 表头为 `order_id,qty,price`（不计 BOM，正常用 `csv.DictReader` 读取），共 6 条逻辑数据记录：
   - `R1,2,12.00`；`R2,1,15.00`；`"" ,2,10.00`（order_id 为空）；`R4,-1,8.00`；`R5,3,5.00`；`R6,2,18.00`。
   写出清洗漏斗等式（总逻辑行 = 有效 + 坏行）、两条坏行各自的原因，以及有效行的总销售额（用 Decimal 手算）。
2. **手算数组展开与 coupon_flag**：某 JSON 的 `orders` 有 2 单（均为 `status="completed"`，且无重复键）：甲单 `coupon` 为 `null`、`items` 有 2 件商品；乙单**没有 `coupon` 键**、`items` 有 3 件商品。若代码里写 `coupon_flag = bool(o.get("coupon"))` 并按 `o.get("items") or []` 展开，问展开后共多少行明细？两单展开行的 `coupon_flag` 各是什么？如果把代码错写成 `o["coupon"]["code"]` 会先在哪一单抛什么异常类型？
3. **改业务阈值预测重跑结果**：在现有规则上再加一条「单笔数量 `qty > 500` 属异常团购需人工复核，直接进坏行桶」。预测在原 13 行沙箱上重跑后：CSV 有效行数从 8 变成几？坏行数从 5 变成几？有效总杯数（原 1,296）和有效销售额（原 4,731.50 元）各变成多少？写代码跑一遍验证你的预测。
4. **补全严格 JSON 读取函数**：动手写一个函数 `load_strict_orders(text)`，要求：① 用 `object_pairs_hook` 找出所有**含有重复键**的订单号（订单字典里有 `order_no` 键才算订单对象）；② 返回 `(有效订单列表, 被拒订单号及重复键字典)`，其中「有效」还要排除 `status != "completed"` 的订单，并用第三个返回值单独统计被取消剔除的订单数。断言对 W106 样例文本能把它拒掉且取消剔除数正确。
5. **自测 3 判断（对/错并说一句话理由）**：
   - ① 「用 `dict.get("coupon", {})` 就能保证 `coupon` 为 JSON `null` 时也不会崩」。
   - ② 「把 CSV 导出 JSON 时只要把字符串直接写进 JSON 就是类型正确的，因为 JSON 也分数字和字符串」。
   - ③ 「`Decimal` 默认不能直接 `json.dumps`，转成 `float` 或字符串都可以，但对账场景字符串更稳」。

<details>
<summary>点击查看课后练习参考答案</summary>
1. 漏斗：6 条逻辑记录 = 4 条有效（R1、R2、R5、R6）+ 2 条坏行。坏行原因：第 3 条（order_id 为空）、第 4 条 R4（qty 为负数 -1，非正整数）。有效销售额手算：R1 是 2×12.00=24.00 元，R2 是 1×15.00=15.00 元，R5 是 3×5.00=15.00 元，R6 是 2×18.00=36.00 元，合计 24.00+15.00+15.00+36.00 = 90.00 元（脚本已核对 q1_amt = Decimal('90')）。
2. 展开后明细共 2 + 3 = 5 行；因为两单 `o.get("coupon")` 都拿到 `None`（甲的值是 None、乙缺键 `.get` 默认也是 None），所以 `bool(None)` 为 `False`，两单展开行的 `coupon_flag` 全是 `False`。若错写 `o["coupon"]["code"]`：处理到甲单时，`o["coupon"]` 是 `None`，对 `None` 取 `["code"]` 会先抛 `TypeError`（`'NoneType' object is not subscriptable`）；如果是处理到乙单（缺键），会先抛 `KeyError: 'coupon'`。
3. 加 `qty > 500` 拦截后，原 8 条有效行里只有 P003 团购柠檬水（qty=1,280）超过 500，它从有效掉进坏行。因此：有效行数 8 → 7，坏行数 5 → 6（守恒 13 = 7 + 6 不变）；有效总杯数从 1,296 变为 1,296 - 1,280 = 16 杯；有效销售额从 4,731.50 元减去 P003 的 1,280×3.50 = 4,480.00 元，变成 4,731.50 - 4,480.00 = 251.50 元（脚本已核对 Decimal 差值 251.50 与剩余 7 行合计一致）。写代码只需在 `clean_pos_row` 里加 `if qty is not None and qty > 500: errs.append("单笔超 500 杯待复核")` 并复跑断言核对。
4. 参考实现要点：定义闭包或外部字典收集 `dup_map`；在 `hook(pairs)` 里用循环判断 `k in d` 记录 `dups`，若 `"order_no" in d and dups` 则 `dup_map[str(d["order_no"])] = dups`，最后 `return d`；`json.loads(text, object_pairs_hook=hook)` 后遍历 `data["orders"]`，先用 `if str(o.get("order_no")) in dup_map` 归入拒收（别和取消单混在一起），再判 `status != "completed"` 计入取消剔除数，其余进有效列表。返回 `(ok_list, dup_map_of_rejected, cancelled_count)`。用本课 `json_raw_text` 测应得到有效订单 4 个（W101/W102/W103/W105）、被拒字典只含 `W106: ['status']`、取消剔除数 1。
5. ① 错：`dict.get` 的默认值只在「键不存在」时给，键存在但值是 `None`（JSON null）时仍返回 `None`，继续 `["code"]` 会崩 `TypeError`；必须写 `(o.get("coupon") or {})`。② 错：CSV 读出来全是字符串，若不做 schema 类型恢复，数字 `"2"` 和布尔 `"False"` 进 JSON 后还是字符串 `"2"` 和 `"False"`，消费方拿到类型全错。③ 对：`json.dumps` 对 `Decimal` 默认抛 `TypeError: Object of type Decimal is not JSON serializable`；`float` 方案简单但可能丢十进制精度，转字符串能 100% 保住精确数值和两位小数格式（消费方按字符串金额解析即可）。
</details>

## 十八、下一课预告

下一站是**第 55 课：网络请求与数据采集程序**（第五阶段第 5 课）。前面 4 课处理的都是本地磁盘上的文件，下一课我们要把数据触角伸到互联网上——学习用标准库 `urllib.request`（并对照介绍第三方库 `requests` 的适用场景）发起 HTTP 请求、看懂状态码与请求头、设置超时与有限重试（指数退避思想）、解析网络返回的 JSON 数据，同时讲清「礼貌采集三底线」：检查服务条款与 robots 协议、控制请求频率与并发、不抓取或传播敏感隐私数据。本课学的 JSON 清洗、Decimal 精度与漏斗守恒会直接用于清洗抓回来的网络数据。

## CSV与JSON处理常见问题 FAQ

### Q1：CSV与JSON处理中为什么不能直接用 split 逗号拆分 CSV 行？

RFC 4180 允许双引号字段内含逗号和换行。硬切会拆裂字段并导致后续列错位且不报错，必须交给标准库 csv 模块解析。

### Q2：CSV与JSON处理读取文件时为什么要选 utf-8-sig 编码？

文件常带隐形 BOM 头，普通编码读取会让首列名带异常前缀。utf-8-sig 能自动剥掉 BOM，也兼容普通 UTF-8。

### Q3：CSV与JSON处理转换后，为什么金额在 JSON 里存成字符串而不是数字？

Decimal 不能被默认序列化器处理，转浮点数又有精度误差。存成两位小数字符串可完整保留金额，读取方再按十进制解析。

### Q4：CSV与JSON处理遇到含重复键的 JSON 订单该怎么处理？

默认解析会用后面的值静默覆盖同名键。应通过 object_pairs_hook 检测重复键并标记订单号，拒收隔离后人工核实。
---

## CSV与JSON处理参考资料与实测说明

1. **RFC 4180：Common Format and MIME Type for Comma-Separated Values (CSV) Files**（IETF 官方标准文本，2026-12-29 核对链接可达 HTTP 200）：https://datatracker.ietf.org/doc/html/rfc4180 —— 本课第 4 章引号转义、引号内逗号与换行规则依据。
2. **RFC 8259：The JavaScript Object Notation (JSON) Data Interchange Format**（IETF 官方标准文本，2026-12-29 核对 HTTP 200）：https://datatracker.ietf.org/doc/html/rfc8259 —— 第 4 节对象键名唯一性建议、第 8.1 节 JSON 文本不应带 BOM 与编码规定依据。
3. **Python 3 官方文档 — csv 模块**（https://docs.python.org/3/library/csv.html，2026-12-29 核对 HTTP 200）与 **json 模块**（https://docs.python.org/3/library/json.html，HTTP 200）以及 **decimal 模块**（https://docs.python.org/3/library/decimal.html，HTTP 200）：`newline=''` 打开约定、`restkey`/`restval` 行为、`object_pairs_hook` 参数、`Decimal` 精度规则官方出处。
4. **本课实测环境与日期**：Windows 11 / Python 3.13.14（解释器 `python`），实测日期 **2026-12-29**。主脚本与 10 个 unittest 用例均在实跑通过（退出码 0）；所有输出块由程序直接注入实测输出文件，非手工填写；性能数据为单次实跑结果，已注明波动性与内存/计时分离原则。
