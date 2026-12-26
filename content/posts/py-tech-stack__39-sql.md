---
title: "第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言小助手接上历史记录"
url: "/py-tech-stack/39-sql/"
slug: "39-sql"
date: 2026-12-21T00:00:05+08:00
description: "本课定位：Python 进阶③（第 38 课「数据库入门：SQLite 与 sqlite3」之后的第三课）。第 38 课把 40 条留言装进了库、会写单句查询；本课解决三个新问题：① 一个问题要同时看两个维度（标签 × …"
categories:
  - Python技术栈
tags:
  - SQL
  - Python技术栈
lesson: 39
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果39.json`、`数据39.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（1/6）](/images/lessons/py-tech-stack/39-sql-01.jpg)
![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（2/6）](/images/lessons/py-tech-stack/39-sql-02.jpg)
![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（3/6）](/images/lessons/py-tech-stack/39-sql-03.jpg)
![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（4/6）](/images/lessons/py-tech-stack/39-sql-04.jpg)
![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（5/6）](/images/lessons/py-tech-stack/39-sql-05.jpg)
![第39课｜SQL 进阶与项目接入：多列分组、子查询、视图，把查询封装成类，给留言（6/6）](/images/lessons/py-tech-stack/39-sql-06.jpg)

---

> 本课定位：Python 进阶③（[第 38 课](/py-tech-stack/38-sqlite-sqlite3/)「[数据库入门](/py-tech-stack/38-sqlite-sqlite3/)：SQLite 与 sqlite3」之后的第三课）。[第 38 课](/py-tech-stack/38-sqlite-sqlite3/)把 40 条留言装进了库、会写单句查询；本课解决三个新问题：**① 一个问题要同时看两个维度（标签 × 长度档）怎么办；② 一句话里要套另一句话（子查询）、常用查询想存成名字（视图）怎么办；③ SQL 散落在代码各处、[第 32 课](/py-tech-stack/32-nlp/)小助手的历史只存一个会被覆盖的 [JSON](/py-tech-stack/10-json/) 怎么办**。全程只用标准库 `sqlite3`，复用[第 32 课](/py-tech-stack/32-nlp/)的小助手模块；代码全部在本机 Python 3.13.14 / SQLite 3.53.1 实跑，输出就是真实输出。

## 一句话说清本课的「最小可验证闭环」

**先跑 `python day39_build.py`，看到 5 张表（留言 40 / 标签说明 2 / 回复 10 / 助手历史 19 / 运行[日志](/py-tech-stack/33/) 0）；再跑 `python day39_multigroup.py`，看到 标签×长度档 的 4 个格子（18 / 2 / 13 / 7）与第 2 站纯 Python 结果「逐格一致？ True」。** 这两个「亲眼看见」成立，闭环就跑通了——后面窗口、子查询、视图、仓库类、小助手历史，全是往这个闭环上加东西。

## 生活化引入：从「一张单子」到「格子账 + 办事窗口 + 流水账」

小区团购的团长有三本账：

| 场景 | 第 38 课的做法 | 第 39 课的做法 | 像生活里的什么 |
|---|---|---|---|
| 想看「差评里长留言是不是更爱提退款」 | 先 GROUP BY 标签，再 GROUP BY 长度档，两句话拼不出交叉格 | `GROUP BY 标签, 长度档` 一次切成 4 格（18 / 2 / 13 / 7） | 衣柜先按「季节」再按「长短」分格，一眼看出每格几件 |
| 想找「比本标签平均字数还长的留言」 | 先查均值 15.75 / 19.05，再手写第二句 | 一句话里套一句（子查询），或每行旁边开扇小窗（窗口[函数](/py-tech-stack/08-def/)） | 先称全组体重算平均，再让每个人站到平均线旁边比 |
| 常用查询每次重写 | 复制粘贴同一段 SQL | 起个名字存起来（视图），像贴一张「报表模板」在墙上 | 墙上贴好的体检表，每次照表填 |
| SQL 散落各处、连接忘关、注入风险 | 每个脚本自己 connect / execute / close | 收进 `留言仓库` 类，外面只调 `仓.搜索("退款")` | 把办事流程装进一个「办事窗口」，递材料就行 |
| 第 32 课小助手的历史 | 整包覆盖写 `助手记录.json`，重跑旧的就没了 | 接 SQLite：一条一行 UPSERT + 运行日志追加，可查可统计 | 从「每次重抄整本[通讯录](/py-tech-stack/07/)」变成「流水账本 + 目录」 |

一句话记住：**第 38 课学会「用 SQL 说话」，第 39 课学会「把话说得更准（多列分组 / 窗口 / 子查询）、把常用话做成模板（视图）、把说话方式收进办事窗口（类），并让真正的小助手用上它」。**

## 构建顺序路线表（先看全貌，再一步步走）

| 步 | 解决什么 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 本课的库从哪来？ | `day39_build.py` 建 5 张表 + 3 个索引，导入 40 留言 / 2 标签说明 / 10 回复 / 19 条小助手历史 | 60.0 KB，integrity ok，表行数 40/2/10/19/0 | 6 分钟 |
| 2 | 不进阶到底麻烦在哪？ | `day39_baseline.py` 纯 Python 回答 4 个问题，记标准答案 | 4 格 18/2/13/7；高于本标签均值 16 条；JSON 4 个短板 | 8 分钟 |
| 3 | 两个维度一起看怎么写？ | `GROUP BY 标签, 长度档` / `CASE WHEN` 分档 / `HAVING` / `GROUP_CONCAT` / `UNION ALL` 合计行 | 4 格与基线逐格一致 True；ROLLUP 真实报错 | 14 分钟 |
| 4 | 每行旁边想看排名和累计？ | 窗口函数 `ROW_NUMBER` / `RANK` / `DENSE_RANK` / `PARTITION BY` / `SUM() OVER` / `LAG` | 并列 24 字：RN 3,4 ｜ RANK 3,3 ｜ DENSE 3,3；累计过半在第 9 条 | 14 分钟 |
| 5 | 一句话里怎么套另一句话？ | 标量子查询 / 相关子查询 / 派生表 / `IN` / `EXISTS` / `WITH`（CTE） | 高于均值 16 条两种写法一致；NOT IN 遇 NULL 变 0 行 | 16 分钟 |
| 6 | 常用查询怎么存成名字？ | `CREATE VIEW` / 视图套视图 / `DROP VIEW` / 视图不存数据 | v_标签统计 差评 40.0%；改基表视图立刻变；建 3 视图 +0 字节 | 12 分钟 |
| 7 | SQL 怎么不散落在业务代码里？ | 4 个通用函数 + `class 留言仓库` + `with` 上下文 + `sqlite3.Row` + LIKE 转义 | 注入串 0 条、`%` 0 条、外键拦截、关连接报错 | 16 分钟 |
| 8 | 小助手怎么接上历史记录？ | `class 历史仓库` + UPSERT 幂等 + 运行日志 + 真调用第 32 课 `handle()` 2 批 | 历史仍 19 行、日志 2 行；6 组查询；与 JSON 对账 True | 18 分钟 |
| 9 | 这些数字怎么手算？ | 10 段手算：数格子 / 百分点 / 累计 / 排名并列 / 扫描行次 / 三值逻辑 / 页数 / 幂等 | 57.1% vs 30.8%、13/7≈1.86、1600÷80=20 倍 | 12 分钟 |
| 10 | 写错了会怎样？ | `day39_errors.py` 18 个坑现场复现 | 每个坑都有真实报错类型与原文 | 10 分钟 |
| 11 | 怎么证明我没说错？ | `day39_check.py` 84 条断言 + 作业脚本 + 复核 | 自检 84 / 84；作业复核 32 / 32 | 6 分钟 |

合计约 **132 分钟**。时间紧就先走第 1 → 3 → 5 → 7 步（约 52 分钟）：先拿到「多列分组 + 子查询 + 仓库类」三件最常用的本事；第 4、6、8 步是让 <mark class="term-hl">SQL</mark> 更好用、更像工程；第 9~11 步是手算、防错、证明。

## 先备好 18 个词（后面反复用，每个词一句话说清解决什么问题）

| 术语 | 中文直译 | 一句话大白话 | 解决什么问题 |
|---|---|---|---|
| multi-column GROUP BY 多列分组 | 按多列分组 | `GROUP BY 标签, 长度档`：先按标签分堆，每堆里再按长度档分小堆 | 两个维度一起看，得到「格子账」 |
| cross table 交叉表 | 交叉表 | 行是一个维度、列是另一个维度的格子表 | 一眼看出「谁和谁组合有多少」 |
| marginal 边缘汇总 | 单维度汇总 | 只按标签分（20/20）或只按长度档分（9/31） | 看单个维度的总数，不能代替交叉格 |
| scalar subquery 标量子查询 | 只吐一个格子的子查询 | 括号里的 SELECT 只返回一行一列，可以当普通值用 | 把一个小结果塞进条件或列里 |
| correlated subquery 相关子查询 | 跟外层有关的子查询 | 内层用到了外层的列（如 `m.标签`），外层每来一行内层就重算一次 | 拿「自己这一组的均值」来比 |
| derived table 派生表 | 临时小表 | 写在 `FROM (SELECT ...) a` 里的子查询，先算出一张小表再 JOIN | 先分组再拼回原表，只算一次 |
| IN / NOT IN | 在名单里 / 不在名单里 | `编号 IN (SELECT 留言编号 FROM 回复)` | 判断某个值在不在另一张表的名单里 |
| EXISTS / NOT EXISTS | 存在 / 不存在 | 只问「有没有配得上的行」，配上一行就停 | 找「没有回复的留言」，且不怕 NULL |
| CTE（WITH） | 公共表表达式 | `WITH 统计 AS (...) SELECT ...` 给子查询起个临时名字 | 把长 SQL 拆成「先算 A 再算 B」两步读 |
| window function 窗口函数 | 窗口函数 | 每行都保留，旁边多一列排名 / 累计 / 上一行 | 排名、Top-N、累计占比、环比 |
| PARTITION BY | 按…分区 | 窗口函数里「每个标签各自排各的」 | 分组内排名，但不把行压扁 |
| ROW_NUMBER / RANK / DENSE_RANK | 行号 / 跳号名次 / 连号名次 | 并列时：硬编号 1,2,3,4 ｜ 1,2,2,4 ｜ 1,2,2,3 | 并列到底算第几名 |
| view 视图 | 视图 | 给一句 SELECT 起个名字存进数据库目录，查它时才现场执行 | 常用查询复用、隐藏复杂 SQL |
| UPSERT / ON CONFLICT | 有则更新、无则插入 | `INSERT ... ON CONFLICT(消息编号) DO UPDATE SET ...` | 同一批重跑不翻倍（幂等） |
| idempotent 幂等 | 幂等 | 同一操作做 1 次和做 n 次，结果一样（历史表恒 19 行） | 重跑不产生重复数据 |
| context manager 上下文管理器 | 上下文管理器 | 实现 `__enter__` / `__exit__`，就能用 `with 仓库() as 仓:`，离开自动关连接 | 不写 finally 也不漏关连接 |
| repository class 仓库类 | 仓库类 | 把「留言」相关的 SQL 全收进一个类，外面只调方法 | SQL 集中管理、调用方不拼字符串 |
| LIKE escape 通配符转义 | 转义 | 用户输入里的 `% _ \` 先加反斜杠，再配 `ESCAPE '\'` | 防止用户输入 `%` 把全表搜出来 |
| row factory 行工厂 | 行工厂 | `conn.row_factory = sqlite3.Row`，查询结果可以按列名 `r["编号"]` 取值 | 不用记第几列 |

## 英语小课堂：本课新关键字怎么读、什么意思

| 关键字 | 读音提示 | 直译 | 一句话用途 |
|---|---|---|---|
| GROUP BY 两列 | 格鲁普 拜 | 按两列分组 | `GROUP BY 标签, 长度档` |
| HAVING | 哈-ving /ˈhævɪŋ/ | 拥有（分组后筛） | 筛「组」，不是筛行 |
| CASE WHEN | 凯斯 问 | 当…的时候（分情况） | 把连续字数分成「长 / 短」档 |
| GROUP_CONCAT | 格鲁普 康-凯特 | 组内拼接 | 把一格的编号串成 `001 004 …` |
| UNION ALL | 尤尼恩 奥 | 合并（保留重复） | 把明细行和合计行拼成一张表 |
| WITH | 维思 /wɪð/ | 带着（先定义） | `WITH 统计 AS (...)` 起临时名字 |
| EXISTS | 伊格-贼斯特 /ɪɡˈzɪst/ | 存在 | 配得上就返回真 |
| OVER | 欧-ver /ˈəʊvə/ | 在…之上（开窗） | 窗口函数的标志：`OVER (PARTITION BY … ORDER BY …)` |
| PARTITION BY | 帕-提-申 拜 | 按…分区 | 每个标签各排各的 |
| ROW_NUMBER | 肉 南-ber | 行号 | 1,2,3,4 硬编号 |
| RANK | 然克 /ræŋk/ | 名次（跳号） | 1,2,2,4 |
| DENSE_RANK | 登斯 然克 | 密集名次（不跳号） | 1,2,2,3 |
| LAG | 拉格 /læɡ/ | 滞后（上一行） | 和上一条比 |
| VIEW | 维尤 /vjuː/ | 视图 | 保存的 SELECT |
| DROP VIEW | 桌普 维尤 | 删视图 | 删掉保存的查询（不删数据） |
| UPSERT | 阿普-瑟特 | 更新或插入 | 有冲突就改 |
| ON CONFLICT | 昂 康-弗利克特 | 遇到冲突时 | 指定冲突列与处理方式 |
| ESCAPE | 伊-斯凯普 /ɪˈskeɪp/ | 转义符 | `LIKE ? ESCAPE '\'` |
| PRAGMA | 普拉格-吗 | 编译指示（设置开关） | `PRAGMA foreign_keys = ON` 打开外键检查 |

## 数学小课堂：本课只用 6 种小学算术（提前混个脸熟）

1. **乘法原理数格子**：两个维度各 2 种 → 2 × 2 = 4 格；三个维度 → 2 × 2 × 2 = 8 格；实际非零 6 格，空格率 2 ÷ 8 = 25%。
2. **百分比、百分点、倍数**：4 ÷ 7 = 57.1%，4 ÷ 13 = 30.8%；相减 57.1 − 30.8 = 26.3 个百分点；相除 (4/7) ÷ (4/13) = 13/7 ≈ 1.86 倍。比比例先看分母（7 vs 13）。
3. **累计求和与门槛**：差评总字数 381；前 8 条累计 190 字（190 ÷ 381 = 49.9%），门槛 381 × 50% = 190.5，没过；第 9 条累计 209 字（54.9%）跨过。
4. **排名并列**：字数 31,30,24,24,21… 并列第 3 的两条之后，RANK 跳到 5，DENSE_RANK 给 4，ROW_NUMBER 硬编 3、4。
5. **扫描行次（不是耗时）**：相关子查询 40 × 40 = 1600 行次；派生表 40 + 40 = 80 行次；1600 ÷ 80 = 20 倍。
6. **页数除法**：61440 字节 ÷ 4096 字节/页 = 15 页；建 3 个视图后仍是 15 页，新增 0 页。

后面第 9 站会用 `Fraction` 精确算一遍，这里不用背。

## 本课文件与运行顺序（都在解压后的目录）

| 顺序 | 脚本 | 作用 | 产出 |
|---|---|---|---|
| 1 | `day39_build.py` | 建 `留言库39.db`（5 表 3 索引 2 视图由下一脚本建） | `留言库39.db` |
| 2 | `day39_baseline.py` | 纯 Python 基线，记标准答案 | 屏幕输出 |
| 3 | `day39_multigroup.py` | 多列分组 + 合计行 + 对账 | 屏幕输出 |
| 4 | `day39_window.py` | 窗口函数 5 个用法 | 屏幕输出 |
| 5 | `day39_subquery.py` | 子查询 8 种用法 + NULL 陷阱 | 屏幕输出 |
| 6 | `day39_view.py` | 建视图 / 查视图 / 视图报错 | 库内 2 个视图 |
| 7 | `day39_store.py` | 函数版 + `留言仓库` 类 + 安全验证 | 屏幕输出 |
| 8 | `day39_history.py` | 小助手历史接入（真调用第 32 课） | `报告39.md`、`数据39.json` |
| 9 | `day39_handcalc.py` | 10 段手算 | 屏幕输出 |
| 10 | `day39_errors.py` | 18 个坑（副本 `报错39.db`） | 屏幕输出 |
| 11 | `day39_check.py` | 全课自检 | `自检结果：84 / 84 项通过` |
| 作业 | `day39_hw.py` + `_hw39_check.py` | 6 道作业（副本 `作业39.db`） | `作业结果39.json`、`作业复核：32 / 32 项通过` |

> 记住：脚本要按顺序跑。`day39_view.py` 建的 2 个视图（`v_留言概览`、`v_标签统计`）后面 `day39_store.py` 与 `day39_check.py` 都要用。

---

## 第 1 站：建好本课的库「留言库39.db」（约 6 分钟）

### 这一步解决什么问题

第 38 课的 `留言库38.db` 只有 1 张表（留言），`留言关系38.db` 有 3 张表（留言 / 标签说明 / 回复）。本课要讲「小助手接历史记录」，所以先建一个统一的库 `留言库39.db`：把第 38 课的三张表原样搬来，再加两张新表——`助手历史`（一条消息一行，主键是消息编号）和 `运行日志`（每跑一批追加一行）。数据全部来自本目录已有文件，不联网、不手编。

### 新增或改动了什么

- 新增 `day39_build.py`：删旧库 → 建 5 张表 → 导入 40 留言 / 2 标签说明 / 10 回复 / 19 条助手历史 → 建 3 个索引 → 打印表行数、目录、表结构、前 3 行、integrity_check。
- 新增两张表：
  - `助手历史`：`消息编号 TEXT PRIMARY KEY`、`输入`、`路由`、`意图`、`情感`、`回复`、`步骤数`、`工具`、`耗时毫秒`、`写入时间`。
  - `运行日志`：`运行号 INTEGER PRIMARY KEY AUTOINCREMENT`、`批次说明`、`条数`、`总耗时毫秒`、`记录时间`。
- 新增 `datetime('now', 'localtime')` 作为默认值：插入时不传时间，SQLite 自动填本地时间。
- 复用第 32 课的 `助手记录.json`：19 条记录，`metrics.elapsed_ms` 是整批耗时 18.193 毫秒，建库时平均分摊到每条（0.958 毫秒/条）——后面第 8 站会用真实逐条计时覆盖它。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_build.py —— 第 39 课·第 1 站：建好本课要用的库「留言库39.db」

在 第 38 课 三张表（留言 40 / 标签说明 2 / 回复 10）的基础上，再加两张给「小助手」用的表：
    助手历史(消息编号 PK, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    运行日志(运行号自增, 批次说明, 条数, 总耗时毫秒, 记录时间)

数据来源（全部来自本目录已有文件，不联网、不手工编数）：
    留言 40 条   ← 标注留言.csv（第 18 课语料）
    回复 10 条   ← 第 38 课 day38_join.py 里写死的那 10 条
    助手历史 19 条 ← 助手记录.json（第 32 课批量验收产出）

运行：python day39_build.py
"""
import csv
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
ASSIST_JSON = os.path.join(HERE, "助手记录.json")
DB = os.path.join(HERE, "留言库39.db")

# 第 38 课用过的 2 条标签说明与 10 条回复（原样搬过来，保证两课数据一致）
LABEL_RULES = [
    ("好评", "点赞 / 表扬，无需回访", 0),
    ("差评", "需要回访处理", 2),
]
REPLIES = [
    ("002", "团长", "非常抱歉，已登记退款，今天处理。"),
    ("004", "团长", "缺货没提前通知是我们的问题，退款马上办。"),
    ("006", "客服", "压坏的苹果拍照发我，按个数赔付。"),
    ("008", "客服", "补发一盒鸡蛋，明天送到自提点。"),
    ("011", "团长", "已联系自提点整改，感谢反馈。"),
    ("003", "团长", "谢谢支持，蔬菜是今早到的。"),
    ("007", "客服", "感谢点赞，我们会继续保持。"),
    ("012", "团长", "喜欢就好，下周还有新水果。"),
    ("015", "客服", "谢谢夸奖，欢迎下次再来。"),
    ("020", "团长", "收到好评，已记入团长积分。"),
]


def load_messages():
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    return rows


def load_assistant_records():
    data = json.load(open(ASSIST_JSON, encoding="utf-8"))
    records = data["records"]
    avg_ms = data["metrics"]["elapsed_ms"] / len(records)   # JSON 只存整批耗时，这里平均分摊
    out = []
    for r in records:
        d = r.get("detail") or {}
        out.append((
            r["id"], r["input"], r["route"], r.get("intent") or "",
            d.get("sentiment") or "", r["reply"],
            int(d.get("n_steps") or 0),
            ",".join(d.get("tools") or []),
            round(avg_ms, 3),
        ))
    return out, data["metrics"]["elapsed_ms"]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,
            留言 TEXT NOT NULL,
            标签 TEXT NOT NULL CHECK (标签 IN ('好评', '差评'))
        )
    """)
    cur.execute("""
        CREATE TABLE 标签说明 (
            标签 TEXT PRIMARY KEY,
            说明 TEXT NOT NULL,
            处理时限天 INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE 回复 (
            回复编号 INTEGER PRIMARY KEY AUTOINCREMENT,
            留言编号 TEXT NOT NULL REFERENCES 留言(编号),
            回复人 TEXT NOT NULL,
            内容 TEXT NOT NULL
        )
    """)
    # 给第 32 课小助手用的「历史账本」：一条消息一行，消息编号是主键 → 重跑同一条不会翻倍
    cur.execute("""
        CREATE TABLE 助手历史 (
            消息编号 TEXT PRIMARY KEY,
            输入 TEXT NOT NULL,
            路由 TEXT NOT NULL,
            意图 TEXT DEFAULT '',
            情感 TEXT DEFAULT '',
            回复 TEXT NOT NULL,
            步骤数 INTEGER NOT NULL DEFAULT 0,
            工具 TEXT NOT NULL DEFAULT '',
            耗时毫秒 REAL NOT NULL DEFAULT 0,
            写入时间 TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)
    # 追加式运行日志：每跑一批就多一行，永远不覆盖旧行
    cur.execute("""
        CREATE TABLE 运行日志 (
            运行号 INTEGER PRIMARY KEY AUTOINCREMENT,
            批次说明 TEXT NOT NULL,
            条数 INTEGER NOT NULL,
            总耗时毫秒 REAL NOT NULL,
            记录时间 TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    msgs = load_messages()
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", msgs)
    cur.executemany("INSERT INTO 标签说明 (标签, 说明, 处理时限天) VALUES (?, ?, ?)", LABEL_RULES)
    cur.executemany("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)", REPLIES)
    hist, total_ms = load_assistant_records()
    cur.executemany(
        "INSERT INTO 助手历史 (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", hist)

    cur.execute("CREATE INDEX idx_留言_标签 ON 留言 (标签)")
    cur.execute("CREATE INDEX idx_回复_留言编号 ON 回复 (留言编号)")
    cur.execute("CREATE INDEX idx_历史_路由 ON 助手历史 (路由)")
    conn.commit()

    print("=" * 64)
    print("建库完成：", os.path.basename(DB), "｜ %.1f KB" % (os.path.getsize(DB) / 1024))
    print("=" * 64)
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        n = cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        print("  表 %-6s → %2d 行" % (t, n))
    print("  第 32 课整批耗时（JSON 原值）：%.3f 毫秒 → 19 条平均分摊 %.3f 毫秒/条" % (
        total_ms, total_ms / len(hist)))
    print()
    print("sqlite_master 目录（type | name）：")
    for typ, name in cur.execute(
            "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"):
        print("  %-6s | %s" % (typ, name))
    print()
    print("表结构速览（PRAGMA table_info）：")
    for t in ("留言", "助手历史"):
        cols = cur.execute("PRAGMA table_info(%s)" % t).fetchall()
        print("  %s：%s" % (t, " / ".join("%s %s" % (c[1], c[2]) for c in cols)))
    print()
    print("助手历史前 3 行：")
    for r in cur.execute(
            "SELECT 消息编号, 路由, 意图, 情感, 步骤数, 工具 FROM 助手历史 ORDER BY 消息编号 LIMIT 3"):
        print(" ", r)
    print()
    print("integrity_check =", cur.execute("PRAGMA integrity_check").fetchone()[0])
    conn.close()


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
建库完成： 留言库39.db ｜ 60.0 KB
================================================================
  表 留言     → 40 行
  表 标签说明   →  2 行
  表 回复     → 10 行
  表 助手历史   → 19 行
  表 运行日志   →  0 行
  第 32 课整批耗时（JSON 原值）：18.193 毫秒 → 19 条平均分摊 0.958 毫秒/条

sqlite_master 目录（type | name）：
  index  | idx_历史_路由
  index  | idx_回复_留言编号
  index  | idx_留言_标签
  table  | 助手历史
  table  | 回复
  table  | 标签说明
  table  | 留言
  table  | 运行日志

表结构速览（PRAGMA table_info）：
  留言：编号 TEXT / 留言 TEXT / 标签 TEXT
  助手历史：消息编号 TEXT / 输入 TEXT / 路由 TEXT / 意图 TEXT / 情感 TEXT / 回复 TEXT / 步骤数 INTEGER / 工具 TEXT / 耗时毫秒 REAL / 写入时间 TEXT

助手历史前 3 行：
  ('M01', 'task', 'cost_and_stock', '', 3, '查价格,查库存,算运费')
  ('M02', 'task', 'cheapest', '', 2, '查价格,查价格')
  ('M03', 'task', 'stock_check', '', 1, '查库存')

integrity_check = ok
```

### 验证点（看到这四行就算过）

- 库文件 `留言库39.db` 60.0 KB，`integrity_check = ok`。
- 5 张表行数：留言 40 / 标签说明 2 / 回复 10 / 助手历史 19 / 运行日志 0。
- `sqlite_master` 目录里有 3 个索引：`idx_历史_路由`、`idx_回复_留言编号`、`idx_留言_标签`。
- `助手历史` 前 3 行：M01 task / M02 cheapest / M03 stock_check，工具列是逗号分隔的 `查价格,查库存,算运费`。

### 代码拆解（为什么这么写）

| 设计 | 为什么 | 不这样会怎样 |
|---|---|---|
| 先 `os.remove(DB)` 再建 | 脚本可以反复跑，每次都得到干净的库 | 第二次跑报 `table 留言 already exists` |
| `PRAGMA foreign_keys = ON` 在建表后立刻执行 | 外键检查默认是关的，回复表才能拦住「回复不存在的留言」 | 孤儿回复能插进去（第 10 站坑 14 实测） |
| `助手历史` 用 `消息编号` 做主键 | 后面 UPSERT 靠主键判「同一条」 | 重跑一次 19 条变 38 条 |
| `运行日志` 用自增主键、每次 INSERT | 它是「流水账」，不幂等，跑一批就该多一行 | 没法知道小助手跑过几批 |
| `耗时毫秒` 先填平均值 | JSON 里只有整批总耗时，没有逐条；先诚实标注「分摊」 | 编一个假数字，对账对不上 |
| 建 3 个索引 | 按标签、按留言编号、按路由查得多 | 小表无所谓，大表全表扫（第 38 课 180 倍） |

### 小练习（1 分钟）

打开 `code/助手记录.json`，找到 `"elapsed_ms"` 的值（18.193…），用计算器算 18.193 ÷ 19 ≈ 0.958，确认输出里「19 条平均分摊 0.958 毫秒/条」对得上。

---

## 第 2 站：先量一量「不进阶」的麻烦账（约 8 分钟）

### 这一步解决什么问题

不讲空话。先用纯 Python 循环（不写 SQL）回答 4 个问题，把答案记下来当「标准答案」——后面每一步 SQL 写出来都必须和它一个数字不差。同时看清第 32 课的 JSON 到底差在哪。

### 新增或改动了什么

- 新增 `day39_baseline.py`：A. 标签 × 长度档 的 4 格；B. 高于本标签平均字数的留言；C. 每个标签最长的留言；D. 小助手 JSON 的分布与 4 个短板。
- 用到的都是旧知识：`csv.DictReader`（第 16 课）、字典累加（第 5 课）、`max()`、`json.load`（第 10 课）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_baseline.py —— 第 39 课·第 2 站：先量一量「不进阶」的麻烦账

用纯 Python 循环（不写 SQL）回答 4 个问题，记下标准答案，后面每一步 SQL 都要和它对得上：
    A. 两个维度一起看：标签 × 长度档（长 = 字数 >= 20）各几格、各多少条、平均字数
    B. 高于「本标签平均字数」的留言有几条
    C. 每个标签里最长的留言是哪一条
    D. 第 32 课小助手记录：19 条按路由 / 情感分布，JSON 结构能回答什么、不能回答什么

运行：python day39_baseline.py
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
ASSIST_JSON = os.path.join(HERE, "助手记录.json")


def load_rows():
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        return [(r["编号"], r["留言"], r["标签"]) for r in csv.DictReader(f)]


def main():
    rows = load_rows()
    print("=" * 64)
    print("A. 两个维度一起看：标签 × 长度档（纯 Python 循环）")
    print("=" * 64)
    cells = {}                                  # (标签, 长度档) -> [条数, 总字数]
    for 编号, 留言, 标签 in rows:
        bucket = "长(>=20字)" if len(留言) >= 20 else "短(<20字)"
        cnt, tot = cells.get((标签, bucket), (0, 0))
        cells[(标签, bucket)] = (cnt + 1, tot + len(留言))
    print("标签 | 长度档 | 条数 | 总字数 | 平均字数")
    for 标签 in ("好评", "差评"):
        for bucket in ("长(>=20字)", "短(<20字)"):
            cnt, tot = cells.get((标签, bucket), (0, 0))
            avg = tot / cnt if cnt else 0.0
            print("  %s | %s | %2d | %3d | %.2f" % (标签, bucket, cnt, tot, avg))
    print("  非零格子数：%d（2 标签 × 2 长度档 = 4 个格子）" % sum(1 for v in cells.values() if v[0]))

    print()
    print("=" * 64)
    print("B. 高于「本标签平均字数」的留言（纯 Python 循环）")
    print("=" * 64)
    avg_of = {}
    for 标签 in ("好评", "差评"):
        lens = [len(t) for _, t, lb in rows if lb == 标签]
        avg_of[标签] = sum(lens) / len(lens)
    print("  标签均值：好评 %.2f 字 ｜ 差评 %.2f 字" % (avg_of["好评"], avg_of["差评"]))
    above = [(编号, lb, len(t)) for 编号, t, lb in rows if len(t) > avg_of[lb]]
    print("  高于本标签均值：%d 条" % len(above))
    for 标签 in ("好评", "差评"):
        ids = [x[0] for x in above if x[1] == 标签]
        print("    %s %d 条：%s" % (标签, len(ids), " ".join(ids)))

    print()
    print("=" * 64)
    print("C. 每个标签里最长的留言（纯 Python 循环）")
    print("=" * 64)
    for 标签 in ("好评", "差评"):
        cand = [(len(t), 编号) for 编号, t, lb in rows if lb == 标签]
        best = max(cand)
        print("  %s：%s（%d 字）" % (标签, best[1], best[0]))

    print()
    print("=" * 64)
    print("D. 第 32 课小助手记录：JSON 能回答什么、不能回答什么")
    print("=" * 64)
    data = json.load(open(ASSIST_JSON, encoding="utf-8"))
    recs = data["records"]
    print("  文件大小：%d 字节 ｜ 顶层键：%s ｜ 记录数：%d" % (
        os.path.getsize(ASSIST_JSON), list(data.keys()), len(recs)))
    route_cnt = {}
    for r in recs:
        route_cnt[r["route"]] = route_cnt.get(r["route"], 0) + 1
    print("  按路由：", " / ".join("%s %d" % (k, v) for k, v in route_cnt.items()))
    fb = [r for r in recs if r["route"] == "feedback"]
    senti = {}
    for r in fb:
        s = r["detail"]["sentiment"]
        senti[s] = senti.get(s, 0) + 1
    print("  反馈 8 条按情感：", " / ".join("%s %d" % (k, v) for k, v in senti.items()))
    task = [r for r in recs if r["route"] == "task"]
    print("  办事 %d 条，工具调用合计 %d 次" % (
        len(task), sum(len(r["detail"]["tools"]) for r in task)))
    print()
    print("  JSON 的 4 个短板：")
    print("   1) 只有一批：整包覆盖写，重跑一次旧记录就没了，没有「运行日志」")
    print("   2) 不能按条件查：想找「反馈且差评」得把 19 条全读进来再写 for + if")
    print("   3) 不能分组统计：按路由、按情感、按工具次数都要自己数")
    print("   4) 没有约束：字段拼错、路由写成 'tsak' 也照样存进去")


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
A. 两个维度一起看：标签 × 长度档（纯 Python 循环）
================================================================
标签 | 长度档 | 条数 | 总字数 | 平均字数
  好评 | 长(>=20字) |  2 |  42 | 21.00
  好评 | 短(<20字) | 18 | 273 | 15.17
  差评 | 长(>=20字) |  7 | 171 | 24.43
  差评 | 短(<20字) | 13 | 210 | 16.15
  非零格子数：4（2 标签 × 2 长度档 = 4 个格子）

================================================================
B. 高于「本标签平均字数」的留言（纯 Python 循环）
================================================================
  标签均值：好评 15.75 字 ｜ 差评 19.05 字
  高于本标签均值：16 条
    好评 9 条：003 010 012 017 020 021 022 025 026
    差评 7 条：001 004 005 006 008 009 011

================================================================
C. 每个标签里最长的留言（纯 Python 循环）
================================================================
  好评：026（21 字）
  差评：001（31 字）

================================================================
D. 第 32 课小助手记录：JSON 能回答什么、不能回答什么
================================================================
  文件大小：22181 字节 ｜ 顶层键：['metrics', 'records'] ｜ 记录数：19
  按路由： task 8 / clarify 1 / feedback 8 / chat 2
  反馈 8 条按情感： 差评 4 / 好评 4
  办事 8 条，工具调用合计 19 次

  JSON 的 4 个短板：
   1) 只有一批：整包覆盖写，重跑一次旧记录就没了，没有「运行日志」
   2) 不能按条件查：想找「反馈且差评」得把 19 条全读进来再写 for + if
   3) 不能分组统计：按路由、按情感、按工具次数都要自己数
   4) 没有约束：字段拼错、路由写成 'tsak' 也照样存进去
```

### 验证点（看到这四行就算过）

- 4 个格子：好评-短 18 条（273 字，均值 15.17）、好评-长 2 条（42 字，21.00）、差评-短 13 条（210 字，16.15）、差评-长 7 条（171 字，24.43）。
- 高于本标签均值 16 条：好评 9 条（003 010 012 017 020 021 022 025 026），差评 7 条（001 004 005 006 008 009 011）。
- 每个标签最长：好评 026（21 字，和 021 并列 21 字，`max` 按编号取了大号的那个）；差评 001（31 字）。
- 小助手 JSON：19 条，路由 task 8 / clarify 1 / feedback 8 / chat 2；反馈 8 条里 差评 4 / 好评 4；办事 8 条共调用工具 19 次；JSON 的 4 个短板。

### 代码拆解（一个必须看懂的小坑）

| 代码 | 说明 |
|---|---|
| `cells.get((标签, bucket), (0, 0))` | 字典里没这个格子就先当 `(0, 0)`，再 +1 / +字数；这就是「多列分组」在 Python 里的手写版 |
| `avg_of[标签] = sum(lens) / len(lens)` | 均值 = 总和 ÷ 个数；好评 315 ÷ 20 = 15.75，差评 381 ÷ 20 = 19.05 |
| `above = [(编号, lb, len(t)) for 编号, t, lb in rows if len(t) > avg_of[lb]]` | 这里第二个元素必须是循环变量 `lb`（这一行的标签），不是外层的 `标签`。写错的话 16 条会全算到一个标签头上（写本课时就踩过，输出「好评 0 条 / 差评 16 条」，一眼看出不对） |
| `best = max(cand)`，`cand` 是 `(字数, 编号)` | 元组比较：先比字数，字数相同比编号；所以 021 和 026 都 21 字时取了 026。SQL 里要避免这种「偷偷破并列」，要么写清 `ORDER BY 字数 DESC, 编号`，要么用 `RANK()` 保留并列 |
| `json.load(...)["records"]` | JSON 只有 `metrics` 和 `records` 两个顶层键：一批记录 + 一批指标，没有「第几次运行」的概念 |

### 对账表（后面 SQL 必须逐项对上）

| 项目 | 纯 Python 基线（第 2 站） | 第 3 站 SQL 要得到 |
|---|---|---|
| 好评-短 | 18 条 / 273 字 / 15.17 | 18 / 273 / 15.17 |
| 好评-长 | 2 条 / 42 字 / 21.00 | 2 / 42 / 21.00 |
| 差评-短 | 13 条 / 210 字 / 16.15 | 13 / 210 / 16.15 |
| 差评-长 | 7 条 / 171 字 / 24.43 | 7 / 171 / 24.43 |
| 高于本标签均值 | 16 条（9 + 7） | 16 条（第 4、5 站两种写法各算一次） |
| 小助手 19 条 | task 8 / feedback 8 / chat 2 / clarify 1 | 第 8 站从 SQLite 查出来一样 |

---

## 第 3 站：多列分组——两个维度一起看，一张表变「格子账」（约 14 分钟）

### 这一步解决什么问题

第 38 课的 `GROUP BY 标签` 只把 40 条分成两堆（20 / 20），`GROUP BY 长度档` 只分成两堆（9 / 31）——这两句各看各的，拼不出「差评里长留言有几条、平均多少字」。想知道「差评里长留言是不是更爱提退款」，必须把 **标签 和 长度档 两个维度一起写进 GROUP BY**，40 条被切成 4 个格子：好评-短 18 / 好评-长 2 / 差评-短 13 / 差评-长 7。

生活里的类比：整理衣柜，只按「季节」分是 2 堆（夏装 / 冬装），只按「长短」分是 2 堆（长袖 / 短袖）；只有同时按「季节 + 长短」分，才有「夏天的短袖」「冬天的长袖」这 4 个格子。

### 新增或改动了什么

- 新增 `day39_multigroup.py`：8 段演示——单列分组、两列分组（标签×长度档）、两列分组（标签×是否退款）、三列分组、HAVING 筛组、GROUP_CONCAT、UNION ALL 合计行 + ROLLUP 报错、与基线逐格对账。
- 新语法：
  - `GROUP BY 标签, 长度档`：多个列用英文逗号分隔。
  - `CASE WHEN LENGTH(留言) >= 20 THEN '长(>=20字)' ELSE '短(<20字)' END AS 长度档`：在 SELECT 里现场造一个新列（分档）。
  - `GROUP BY` 可以直接写 SELECT 里的别名 `长度档`（SQLite 支持；标准 SQL 里更稳妥是重复写 CASE 表达式，或者用子查询/视图）。
  - `HAVING COUNT(*) >= 5`：分组之后再筛「组」。
  - `GROUP_CONCAT(编号, ' ')`：把组内的编号用空格串起来。
  - `UNION ALL`：把明细 4 行和合计 1 行上下拼起来，再用 `排序键` 把合计放到最后。
- 顺手看见：SQLite **没有** `ROLLUP`，写 `GROUP BY ROLLUP(标签)` 的真实报错是 `OperationalError: no such function: ROLLUP`。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_multigroup.py —— 第 39 课·第 3 站：多列分组（两个维度一起看）

一个维度不够用：只看标签（好评/差评）看不出「长留言是不是更爱退款」；
把 标签 × 长度档 两个维度一起 GROUP BY，一张表就变成「格子账」。
本脚本演示：
    1. 单列分组（标签 / 长度档）各自看
    2. 两列分组：标签 × 长度档（4 格）
    3. 两列分组：标签 × 是否提及退款（4 格）
    4. 三列分组：标签 × 长度档 × 是否提及退款（8 格里 6 格非零）
    5. HAVING 筛组：只留条数 >= 5 的格子
    6. GROUP_CONCAT：把每格的留言编号串成一列
    7. UNION ALL 拼「合计行」（SQLite 没有 ROLLUP，顺手看真实报错）
    8. 与 day39_baseline.py 的纯 Python 结果逐格对账

运行：python day39_multigroup.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")

BUCKET = "CASE WHEN LENGTH(留言) >= 20 THEN '长(>=20字)' ELSE '短(<20字)' END"
REFUND = "CASE WHEN 留言 LIKE '%退款%' THEN '提及退款' ELSE '未提及' END"


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=" * 64)
    print("1. 单列分组：标签（2 行）、长度档（2 行）——各看各的")
    print("=" * 64)
    for r in cur.execute("SELECT 标签, COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数 "
                         "FROM 留言 GROUP BY 标签 ORDER BY 标签"):
        print("  标签 %s：%2d 条，平均 %.2f 字" % (r["标签"], r["条数"], r["平均字数"]))
    for r in cur.execute("SELECT %s AS 长度档, COUNT(*) AS 条数 FROM 留言 GROUP BY 长度档 ORDER BY 长度档" % BUCKET):
        print("  %s：%2d 条" % (r["长度档"], r["条数"]))

    print()
    print("=" * 64)
    print("2. 两列分组：标签 × 长度档（4 格）——和 baseline A 对账")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, %s AS 长度档,
               COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
        FROM 留言
        GROUP BY 标签, 长度档
        ORDER BY 标签, 长度档
    """ % BUCKET).fetchall()
    print("标签 | 长度档 | 条数 | 总字数 | 平均字数")
    for r in q2:
        print("  %s | %s | %2d | %3d | %.2f" % (
            r["标签"], r["长度档"], r["条数"], r["总字数"], r["平均字数"]))
    print("  行数 = %d（= 2 标签 × 2 长度档）" % len(q2))

    print()
    print("=" * 64)
    print("3. 两列分组：标签 × 是否提及退款（4 格）")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 标签, %s AS 退款,
               COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言 m2 WHERE m2.标签 = m.标签), 1) AS 占本标签百分比
        FROM 留言 m
        GROUP BY 标签, 退款
        ORDER BY 标签, 退款
    """ % REFUND).fetchall()
    for r in q3:
        print("  %s | %s | %2d 条 | 占本标签 %.1f%%" % (
            r["标签"], r["退款"], r["条数"], r["占本标签百分比"]))
    print("  实际返回 %d 行：好评×提及退款 0 条 → 这个格子根本不出现（GROUP BY 不会补 0 行）" % len(q3))

    print()
    print("=" * 64)
    print("4. 三列分组：标签 × 长度档 × 是否退款（理论 2×2×2=8 格）")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT 标签, %s AS 长度档, %s AS 退款, COUNT(*) AS 条数
        FROM 留言
        GROUP BY 标签, 长度档, 退款
        ORDER BY 标签, 长度档, 退款
    """ % (BUCKET, REFUND)).fetchall()
    for r in q4:
        print("  %s | %s | %s | %d 条" % (r["标签"], r["长度档"], r["退款"], r["条数"]))
    print("  实际返回 %d 行（8 个格子里只有 %d 个非空格）" % (len(q4), len(q4)))

    print()
    print("=" * 64)
    print("5. HAVING 筛组：只留条数 >= 5 的格子")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 标签, %s AS 长度档, COUNT(*) AS 条数
        FROM 留言
        GROUP BY 标签, 长度档
        HAVING COUNT(*) >= 5
        ORDER BY 条数 DESC, 标签
    """ % BUCKET).fetchall()
    for r in q5:
        print("  %s | %s | %d 条" % (r["标签"], r["长度档"], r["条数"]))
    print("  被筛掉的格子：好评 长(>=20字) 2 条（不足 5 条）")

    print()
    print("=" * 64)
    print("6. GROUP_CONCAT：把每格的留言编号串成一列")
    print("=" * 64)
    q6 = cur.execute("""
        SELECT 标签, %s AS 长度档, COUNT(*) AS 条数, GROUP_CONCAT(编号, ' ') AS 编号串
        FROM 留言
        GROUP BY 标签, 长度档
        ORDER BY 标签, 长度档
    """ % BUCKET).fetchall()
    for r in q6:
        print("  %s | %s | %d 条 | %s" % (r["标签"], r["长度档"], r["条数"], r["编号串"]))

    print()
    print("=" * 64)
    print("7. 合计行：UNION ALL 拼一行（SQLite 没有 ROLLUP）")
    print("=" * 64)
    q7 = cur.execute("""
        SELECT 标签, 长度档, 条数 FROM (
            SELECT 标签, %s AS 长度档, COUNT(*) AS 条数, 0 AS 排序键
            FROM 留言 GROUP BY 标签, 长度档
            UNION ALL
            SELECT '合计', '全部', COUNT(*), 1 FROM 留言
        )
        ORDER BY 排序键, 标签, 长度档
    """ % BUCKET).fetchall()
    for r in q7:
        print("  %s | %s | %d 条" % (r["标签"], r["长度档"], r["条数"]))
    try:
        cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY ROLLUP(标签)").fetchall()
    except sqlite3.OperationalError as e:
        print("  试写 GROUP BY ROLLUP(标签) → OperationalError: %s" % e)

    print()
    print("=" * 64)
    print("8. 与纯 Python 结果逐格对账")
    print("=" * 64)
    import csv
    py_cells = {}
    with open(os.path.join(HERE, "标注留言.csv"), encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            b = "长(>=20字)" if len(row["留言"]) >= 20 else "短(<20字)"
            key = (row["标签"], b)
            py_cells[key] = py_cells.get(key, 0) + 1
    sql_cells = {(r["标签"], r["长度档"]): r["条数"] for r in q2}
    same = (py_cells == sql_cells)
    print("  Python 4 格：", dict(sorted(py_cells.items())))
    print("  SQL    4 格：", dict(sorted(sql_cells.items())))
    print("  逐格一致？", same)

    conn.close()


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
1. 单列分组：标签（2 行）、长度档（2 行）——各看各的
================================================================
  标签 好评：20 条，平均 15.75 字
  标签 差评：20 条，平均 19.05 字
  短(<20字)：31 条
  长(>=20字)： 9 条

================================================================
2. 两列分组：标签 × 长度档（4 格）——和 baseline A 对账
================================================================
标签 | 长度档 | 条数 | 总字数 | 平均字数
  好评 | 短(<20字) | 18 | 273 | 15.17
  好评 | 长(>=20字) |  2 |  42 | 21.00
  差评 | 短(<20字) | 13 | 210 | 16.15
  差评 | 长(>=20字) |  7 | 171 | 24.43
  行数 = 4（= 2 标签 × 2 长度档）

================================================================
3. 两列分组：标签 × 是否提及退款（4 格）
================================================================
  好评 | 未提及 | 20 条 | 占本标签 100.0%
  差评 | 提及退款 |  8 条 | 占本标签 40.0%
  差评 | 未提及 | 12 条 | 占本标签 60.0%
  实际返回 3 行：好评×提及退款 0 条 → 这个格子根本不出现（GROUP BY 不会补 0 行）

================================================================
4. 三列分组：标签 × 长度档 × 是否退款（理论 2×2×2=8 格）
================================================================
  好评 | 短(<20字) | 未提及 | 18 条
  好评 | 长(>=20字) | 未提及 | 2 条
  差评 | 短(<20字) | 提及退款 | 4 条
  差评 | 短(<20字) | 未提及 | 9 条
  差评 | 长(>=20字) | 提及退款 | 4 条
  差评 | 长(>=20字) | 未提及 | 3 条
  实际返回 6 行（8 个格子里只有 6 个非空格）

================================================================
5. HAVING 筛组：只留条数 >= 5 的格子
================================================================
  好评 | 短(<20字) | 18 条
  差评 | 短(<20字) | 13 条
  差评 | 长(>=20字) | 7 条
  被筛掉的格子：好评 长(>=20字) 2 条（不足 5 条）

================================================================
6. GROUP_CONCAT：把每格的留言编号串成一列
================================================================
  好评 | 短(<20字) | 18 条 | 003 007 010 012 013 014 015 016 017 018 019 020 022 023 024 025 027 028
  好评 | 长(>=20字) | 2 条 | 021 026
  差评 | 短(<20字) | 13 条 | 002 029 030 031 032 033 034 035 036 037 038 039 040
  差评 | 长(>=20字) | 7 条 | 001 004 005 006 008 009 011

================================================================
7. 合计行：UNION ALL 拼一行（SQLite 没有 ROLLUP）
================================================================
  好评 | 短(<20字) | 18 条
  好评 | 长(>=20字) | 2 条
  差评 | 短(<20字) | 13 条
  差评 | 长(>=20字) | 7 条
  合计 | 全部 | 40 条
  试写 GROUP BY ROLLUP(标签) → OperationalError: no such function: ROLLUP

================================================================
8. 与纯 Python 结果逐格对账
================================================================
  Python 4 格： {('好评', '短(<20字)'): 18, ('好评', '长(>=20字)'): 2, ('差评', '短(<20字)'): 13, ('差评', '长(>=20字)'): 7}
  SQL    4 格： {('好评', '短(<20字)'): 18, ('好评', '长(>=20字)'): 2, ('差评', '短(<20字)'): 13, ('差评', '长(>=20字)'): 7}
  逐格一致？ True
```

### 验证点（看到这五行就算过）

- 两列分组返回 4 行：好评-短 18（273 字，15.17）、好评-长 2（42 字，21.00）、差评-短 13（210 字，16.15）、差评-长 7（171 字，24.43）。
- 标签×是否退款只返回 **3 行**：好评-未提及 20（100.0%）、差评-提及 8（40.0%）、差评-未提及 12（60.0%）——好评-提及退款 0 条，这个格子**根本不出现**（GROUP BY 不会给你补一行 0）。
- 三列分组理论 8 格，实际 6 行：好评-长-提及退款 与 好评-短-提及退款 两格为 0 不出现；差评-长-提及 4、差评-长-未提及 3、差评-短-提及 4、差评-短-未提及 9。
- HAVING 条数 >= 5 筛掉「好评-长 2 条」，剩 3 格。
- 最后一行：`逐格一致？ True`。

### 代码拆解（逐段说清）

| 段落 | 写法 | 为什么这样写 | 容易错在哪 |
|---|---|---|---|
| 1. 单列分组 | `GROUP BY 标签` / `GROUP BY 长度档` | 先看两个维度各自的汇总（边缘汇总）：好评 20 / 差评 20；长 9 / 短 31 | 以为「20/20 + 9/31」就是交叉格——不是，交叉格是 18/2/13/7 |
| 2. 两列分组 | `GROUP BY 标签, 长度档` | SELECT 里非聚合列（标签、长度档）必须都出现在 GROUP BY 里 | 漏写 `长度档` → SQLite 不报错，随便挑一行（第 10 站坑 01：好评被写成「短 20 条」） |
| 3. 占比 | `COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言 m2 WHERE m2.标签 = m.标签)` | 括号里的子查询是「相关子查询」预览：外层每一行拿自己的标签去算本标签总数；`* 100.0` 防止整数除法 | 写 `* 100 /` → SQLite 整数除法得 0（第 38 课坑）；分母写成全表 40 → 那是「占全表」不是「占本标签」 |
| 4. 三列分组 | `GROUP BY 标签, 长度档, 退款` | 三个维度各 2 种，理论 8 格；返回行数 = 非零格子数 | 以为「返回 6 行 = 只有 6 种组合」；其实是 2 格为 0 不出现。要补 0 行得自己 LEFT JOIN 一张「全组合表」 |
| 5. HAVING | `HAVING COUNT(*) >= 5` | WHERE 筛行（分组前），HAVING 筛组（分组后）；HAVING 可以用聚合函数和 SELECT 别名 | 把 `HAVING` 写成 `WHERE COUNT(*) >= 5` → `misuse of aggregate: COUNT()` |
| 6. GROUP_CONCAT | `GROUP_CONCAT(编号, ' ')` | 每格的编号串成一列，方便核对「这 7 条到底是哪 7 条」：`001 004 005 006 008 009 011` | 分隔符不写默认是英文逗号；结果顺序不保证，要稳定得配合排序（本课数据扫描顺序恰好是编号顺序） |
| 7. 合计行 | 明细 `UNION ALL` 合计行，外层 `ORDER BY 排序键, 标签, 长度档` | SQLite 没有 ROLLUP；用 UNION ALL 手工拼一行「合计 | 全部 | 40」，用 `排序键` 0/1 保证合计在最后 | 直接 `ORDER BY 标签`：汉字按 Unicode 排，「合计」(U+5408) 会排在「好评」(U+597D) 前面 |
| 8. 对账 | Python 字典 == SQL 字典 | 两条路算同一个东西，相等才算没写错 | 只对总数不对每格，漏掉「格子错位」 |

### 关于「返回 3 行不是 4 行」的深入解释

SQL 的 GROUP BY 只做一件事：**把表里实际存在的行分堆，有几堆就返回几行**。它不会凭空造一个「好评 × 提及退款」的堆，因为表里没有一行同时满足这两个条件。想要「4 格都出现、没有的补 0」，有两种常见写法（本课不展开，知道有这回事即可）：

1. 建一张「全组合小表」（好评/差评 × 提及/未提及，4 行），再 `LEFT JOIN` 实际统计结果，用 `COALESCE(条数, 0)` 补 0；
2. 在 Python 里把 SQL 结果转成字典，遍历全组合补 0。

> 记住一句话：**GROUP BY 只回答「有的格子是多少」，不回答「没有的格子是 0」。** 第 9 站手算空格率 2/8 = 25% 就是在数这些「不出现的格子」。

### 多列分组的语法骨架（背下来）

```text
SELECT  列1, 列2, 聚合函数(列3)
FROM    表
WHERE   行条件            ← 分组前筛行（不能用聚合函数）
GROUP BY 列1, 列2          ← SELECT 里的非聚合列都要写进来
HAVING  组条件             ← 分组后筛组（可以用 COUNT/AVG/SUM）
ORDER BY 列1, 列2
LIMIT   n
```

### 小练习（3 分钟）

把第 4 段的 `GROUP BY 标签, 长度档, 退款` 改成只写 `GROUP BY 标签, 长度档`，但 SELECT 里仍保留 `退款` 这一列，跑一遍看返回什么、为什么答案不可信（提示：这就是坑 01 的放大版）。

---

## 第 4 站：窗口函数——每行都保留，旁边多开一扇小窗（约 14 分钟）

### 这一步解决什么问题

GROUP BY 会把很多行「压扁成一行」：20 条差评只剩 2 行汇总，看不到「哪一条排第几」「前几条累计占了多少」。窗口函数（window function）解决的是另一类问题：**每一行都保留，在它旁边多出一列——排名、累计、本组均值、上一条的值**。像体检时每个人都在队伍里，但每个人手上多了一张小条：「你在本组排第 3」「你前面的人累计体重 130 公斤」。

### 新增或改动了什么

- 新增 `day39_window.py`：5 段演示——三种排名对比、PARTITION BY 每组取 Top2、累计字数与累计占比、AVG() OVER 每行带本标签均值再筛高于均值、LAG 和上一条比差多少。
- 新语法：
  - `ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号)`：硬编号 1,2,3,4…
  - `RANK() OVER (ORDER BY LENGTH(留言) DESC)`：并列跳号 1,2,2,4…
  - `DENSE_RANK() OVER (ORDER BY LENGTH(留言) DESC)`：并列不跳号 1,2,2,3…
  - `PARTITION BY 标签`：每个标签各自开一个窗口各排各的。
  - `SUM(LENGTH(留言)) OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`：从第一行累加到当前行。
  - `AVG(LENGTH(留言)) OVER (PARTITION BY 标签)`：每行旁边带上本标签均值。
  - `LAG(LENGTH(留言)) OVER (ORDER BY ...)`：取同一窗口里上一行的值，第一行是 NULL。
- 关键规则：**窗口函数不能写在 WHERE 里**（WHERE 比 SELECT 先执行，那时窗口还没开），必须套一层子查询 `SELECT * FROM (…) WHERE 名次 <= 2`。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_window.py —— 第 39 课·第 4 站：窗口函数（排名、分区、累计）

分组是把很多行「压成一行」；窗口函数是「每行都保留，旁边多开一扇小窗看排名/累计」。
本脚本演示 5 个最常用的：
    ROW_NUMBER / RANK / DENSE_RANK —— 并列时三种编号的差别
    PARTITION BY                    —— 每个标签各自排各的
    SUM() OVER (ORDER BY ...)       —— 累计字数与累计占比
    AVG() OVER (PARTITION BY ...)   —— 每行旁边带上本标签均值（再筛高于均值）
    LAG()                           —— 和上一条比差多少

运行：python day39_window.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=" * 64)
    print("1. 差评字数排名：ROW_NUMBER vs RANK vs DENSE_RANK（并列 24/21/19…）")
    print("=" * 64)
    q1 = cur.execute("""
        SELECT 编号, LENGTH(留言) AS 字数,
               ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 行号,
               RANK()       OVER (ORDER BY LENGTH(留言) DESC) AS 跳号名次,
               DENSE_RANK() OVER (ORDER BY LENGTH(留言) DESC) AS 连号名次
        FROM 留言 WHERE 标签 = '差评'
        ORDER BY LENGTH(留言) DESC, 编号
        LIMIT 9
    """).fetchall()
    print("编号 | 字数 | ROW_NUMBER | RANK | DENSE_RANK")
    for r in q1:
        print("  %s |  %2d  |     %2d     |  %2d  |    %2d" % (
            r["编号"], r["字数"], r["行号"], r["跳号名次"], r["连号名次"]))
    print("  读法：字数 24 的两条（006、008）并列第 3 → RANK 下一个跳到 5，DENSE_RANK 下一个是 4，")
    print("        ROW_NUMBER 不管并列硬编 3、4（所以它必须再加一个排序列 编号 才能每次结果一样）。")

    print()
    print("=" * 64)
    print("2. PARTITION BY 标签：每个标签各取最长 2 条")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, 编号, 字数, 组内名次 FROM (
            SELECT 标签, 编号, LENGTH(留言) AS 字数,
                   ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC, 编号) AS 组内名次
            FROM 留言
        )
        WHERE 组内名次 <= 2
        ORDER BY 标签, 组内名次
    """).fetchall()
    for r in q2:
        print("  %s | 第%d名 | %s | %d 字" % (r["标签"], r["组内名次"], r["编号"], r["字数"]))
    print("  注意：窗口函数不能直接写在 WHERE 里（WHERE 先执行），要套一层子查询再筛。")

    print()
    print("=" * 64)
    print("3. 累计字数与累计占比：SUM() OVER (ORDER BY 字数 DESC)")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 编号, 字数, 累计字数, 累计占比 FROM (
            SELECT 编号, LENGTH(留言) AS 字数,
                   SUM(LENGTH(留言)) OVER (
                       ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) AS 累计字数,
                   ROUND(SUM(LENGTH(留言)) OVER (
                       ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) * 100.0 / (SELECT SUM(LENGTH(留言)) FROM 留言 WHERE 标签 = '差评'), 1) AS 累计占比
            FROM 留言 WHERE 标签 = '差评'
        )
        ORDER BY 字数 DESC, 编号
        LIMIT 6
    """).fetchall()
    print("编号 | 字数 | 累计字数 | 累计占比（差评总字数 381）")
    for r in q3:
        print("  %s |  %2d  |   %3d    |  %.1f%%" % (r["编号"], r["字数"], r["累计字数"], r["累计占比"]))
    cross = cur.execute("""
        SELECT 编号, 累计字数, 累计占比 FROM (
            SELECT 编号,
                   SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计字数,
                   ROUND(SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0 / 381, 1) AS 累计占比
            FROM 留言 WHERE 标签 = '差评'
        ) WHERE 累计占比 >= 50.0
        ORDER BY 累计字数 LIMIT 1
    """).fetchone()
    print("  累计占比第一次 >= 50%% 的位置：%s（累计 %d 字，%.1f%%）——一半的抱怨字数集中在 %d 条留言里" % (
        cross["编号"], cross["累计字数"], cross["累计占比"],
        cur.execute("""SELECT COUNT(*) FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计字数 FROM 留言 WHERE 标签='差评'
        ) WHERE 累计字数 <= ?""", (cross["累计字数"],)).fetchone()[0]))

    print()
    print("=" * 64)
    print("4. AVG() OVER (PARTITION BY 标签)：每行带上本标签均值，再筛高于均值")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT 编号, 标签, 字数, 标签均值, 字数 - 标签均值 AS 高出多少 FROM (
            SELECT 编号, 标签, LENGTH(留言) AS 字数,
                   ROUND(AVG(LENGTH(留言)) OVER (PARTITION BY 标签), 2) AS 标签均值
            FROM 留言
        )
        WHERE 字数 > 标签均值
        ORDER BY 标签, 字数 DESC, 编号
    """).fetchall()
    print("  高于本标签均值：%d 条（好评 %d / 差评 %d）" % (
        len(q4), sum(1 for r in q4 if r["标签"] == "好评"), sum(1 for r in q4 if r["标签"] == "差评")))
    for r in q4[:4]:
        print("  %s | %s | %d 字 | 均值 %.2f | 高出 %.2f" % (
            r["编号"], r["标签"], r["字数"], r["标签均值"], r["高出多少"]))
    print("  ……（其余略，完整列表见第 8 站自检）")

    print()
    print("=" * 64)
    print("5. LAG()：差评按字数从长到短排，每条比上一条少几字")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 编号, 字数, 上一条字数, 字数 - 上一条字数 AS 少几字 FROM (
            SELECT 编号, LENGTH(留言) AS 字数,
                   LAG(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 上一条字数
            FROM 留言 WHERE 标签 = '差评'
        )
        ORDER BY 字数 DESC, 编号
        LIMIT 6
    """).fetchall()
    for r in q5:
        diff = "（第一条无上一条）" if r["少几字"] is None else "%+d" % r["少几字"]
        print("  %s | %d 字 | 上一条 %s | 差 %s" % (
            r["编号"], r["字数"], r["上一条字数"], diff))
    print("  读法：LAG 取同一窗口里上一行的值；第一行没有上一行，结果是 NULL（不是 0）。")

    conn.close()


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
1. 差评字数排名：ROW_NUMBER vs RANK vs DENSE_RANK（并列 24/21/19…）
================================================================
编号 | 字数 | ROW_NUMBER | RANK | DENSE_RANK
  001 |  31  |      1     |   1  |     1
  009 |  30  |      2     |   2  |     2
  006 |  24  |      3     |   3  |     3
  008 |  24  |      4     |   3  |     3
  005 |  21  |      5     |   5  |     4
  011 |  21  |      6     |   5  |     4
  004 |  20  |      7     |   7  |     5
  029 |  19  |      8     |   8  |     6
  038 |  19  |      9     |   8  |     6
  读法：字数 24 的两条（006、008）并列第 3 → RANK 下一个跳到 5，DENSE_RANK 下一个是 4，
        ROW_NUMBER 不管并列硬编 3、4（所以它必须再加一个排序列 编号 才能每次结果一样）。

================================================================
2. PARTITION BY 标签：每个标签各取最长 2 条
================================================================
  好评 | 第1名 | 021 | 21 字
  好评 | 第2名 | 026 | 21 字
  差评 | 第1名 | 001 | 31 字
  差评 | 第2名 | 009 | 30 字
  注意：窗口函数不能直接写在 WHERE 里（WHERE 先执行），要套一层子查询再筛。

================================================================
3. 累计字数与累计占比：SUM() OVER (ORDER BY 字数 DESC)
================================================================
编号 | 字数 | 累计字数 | 累计占比（差评总字数 381）
  001 |  31  |    31    |  8.1%
  009 |  30  |    61    |  16.0%
  006 |  24  |    85    |  22.3%
  008 |  24  |   109    |  28.6%
  005 |  21  |   130    |  34.1%
  011 |  21  |   151    |  39.6%
  累计占比第一次 >= 50% 的位置：038（累计 209 字，54.9%）——一半的抱怨字数集中在 9 条留言里

================================================================
4. AVG() OVER (PARTITION BY 标签)：每行带上本标签均值，再筛高于均值
================================================================
  高于本标签均值：16 条（好评 9 / 差评 7）
  021 | 好评 | 21 字 | 均值 15.75 | 高出 5.25
  026 | 好评 | 21 字 | 均值 15.75 | 高出 5.25
  003 | 好评 | 19 字 | 均值 15.75 | 高出 3.25
  012 | 好评 | 19 字 | 均值 15.75 | 高出 3.25
  ……（其余略，完整列表见第 8 站自检）

================================================================
5. LAG()：差评按字数从长到短排，每条比上一条少几字
================================================================
  001 | 31 字 | 上一条 None | 差 （第一条无上一条）
  009 | 30 字 | 上一条 31 | 差 -1
  006 | 24 字 | 上一条 30 | 差 -6
  008 | 24 字 | 上一条 24 | 差 +0
  005 | 21 字 | 上一条 24 | 差 -3
  011 | 21 字 | 上一条 21 | 差 +0
  读法：LAG 取同一窗口里上一行的值；第一行没有上一行，结果是 NULL（不是 0）。
```

### 验证点（看到这五行就算过）

- 差评字数前 9 条：001(31) 名次 1/1/1；009(30) 2/2/2；006(24) 3/3/3；008(24) 4/3/3；005(21) 5/5/4；011(21) 6/5/4；004(20) 7/7/5；029(19) 8/8/6；038(19) 9/8/6。
- 每组最长 2 条：好评 021、026（都 21 字）；差评 001（31）、009（30）。
- 累计占比：001 31 字 8.1%；009 61 字 16.0%；006 85 字 22.3%；008 109 字 28.6%；005 130 字 34.1%；011 151 字 39.6%；第一次 >= 50% 是 038（累计 209 字，54.9%），一共 9 条。
- AVG() OVER 筛高于本标签均值：16 条（好评 9 / 差评 7），与第 2 站纯 Python 的 16 条一致。
- LAG：001 上一条 None；009 差 -1；006 差 -6；008 差 +0。

### 三种排名到底差在哪（一张表看懂）

| 字数 | 排序位置 | ROW_NUMBER | RANK | DENSE_RANK | 说明 |
|---|---|---|---|---|---|
| 31 | 1 | 1 | 1 | 1 | 正常 |
| 30 | 2 | 2 | 2 | 2 | 正常 |
| 24 | 3 | 3 | 3 | 3 | 并列开始 |
| 24 | 4 | 4 | 3 | 3 | 并列同名次 |
| 21 | 5 | 5 | 5 | 4 | RANK 跳过 4（因为占了 3、4 两个位置）；DENSE_RANK 不跳号 |
| 20 | 7 | 7 | 7 | 5 | 前面 7 条占了 7 个位置，RANK 给 7 |
| 19 | 8 | 8 | 8 | 6 | 019 和 038 并列 |
| 19 | 9 | 9 | 8 | 6 | 并列 |
| 14（3 条） | 18-20 | 18,19,20 | 18,18,18 | 10 | 差评共 10 种不同字数 → DENSE_RANK 最大 10；RANK 最大 18 |

选择口诀：

- **要「每组取前 N 条」且不想并列多拿** → `ROW_NUMBER()` + 明确第二排序键（如 `编号`），保证每次结果稳定；
- **要保留并列（两个 21 字都算第一）** → `RANK()`（第 39 课作业题 2 就用它，好评 021 和 026 都保留）；
- **要「一共有几个档次」** → `DENSE_RANK()`。

### 代码拆解（重点看 4 个地方）

| 地方 | 说明 |
|---|---|
| `ORDER BY LENGTH(留言) DESC, 编号` | 窗口里排序为什么加 `编号`？因为 006 和 008 都是 24 字，不加第二排序键时 SQLite 可能这次给 006 行号 3、下次给 008 行号 3，结果不稳定。加上 `编号` 后顺序固定，可复现 |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | 明确告诉 SQLite「累计窗口 = 从第一行到当前行」。不写这句时，默认行为在有并列排序值时会「把并列的一起算进去」（RANGE 语义），累计数会对不上 |
| 累计占比的分母 `(SELECT SUM(LENGTH(留言)) FROM 留言 WHERE 标签='差评')` | 分母是固定的 381，不随窗口变化；如果写成 `SUM(SUM(...)) OVER ()` 是另一种写法，本课用标量子查询更直白 |
| 筛「第一次 >= 50%」 | 外面再套一层 `WHERE 累计占比 >= 50.0 ORDER BY 累计字数 LIMIT 1`，就能找到跨过门槛的那一条：038，累计 209 字，9 条。这也是「窗口函数不能写 WHERE」的正规绕法 |
| `AVG(LENGTH(留言)) OVER (PARTITION BY 标签)` | 注意与 GROUP BY 的区别：这里 40 行一行不少，每行多一列「本标签均值」（好评 15.75 / 差评 19.05）；再在外层 `WHERE 字数 > 标签均值` 筛出 16 条 |
| `LAG(...)` 第一行是 NULL | 第一行没有「上一条」，SQLite 返回 NULL，不是 0；打印时用 `None` 判断单独显示「第一条无上一条」 |

### 窗口函数语法骨架（背下来）

```text
函数名() OVER (
    PARTITION BY 分组列        ← 可选：每个组各自开窗
    ORDER BY 排序列 DESC       ← 可选：窗口内排序
    ROWS BETWEEN ... AND ...   ← 可选：窗口范围（累计时写 UNBOUNDED PRECEDING AND CURRENT ROW）
)
```

常用函数只有 6 个先记住：`ROW_NUMBER`、`RANK`、`DENSE_RANK`、`SUM`、`AVG`、`LAG`。

### 小练习（3 分钟）

把第 1 段的 `RANK()` 改成 `DENSE_RANK()`，再跑一遍，看 004（20 字）的「连号名次」是不是从 7 变成 5？再把 `ORDER BY LENGTH(留言) DESC` 改成 `ORDER BY LENGTH(留言) ASC`，看第 1 名变成谁（提示：最短的差评 14 字，001 变成第 20 名）。

---

## 第 5 站：子查询——一句话里套另一句话（约 16 分钟）

### 这一步解决什么问题

很多问题不是「一句 SELECT 能直接查出来」的，而是「**先算出一个小结果，再拿它当条件 / 当表 / 当一列**」。比如「找出比本标签平均字数还长的留言」：先得知道好评均值 15.75、差评均值 19.05，再拿每条去比。子查询就是把这个「先算的小结果」直接写进同一句话里，不用分两次跑、也不用把数字抄进 Python。

生活里的类比：去银行办事，「请提供你名下所有账户的流水」——柜员先查「你名下的账户号名单」（子查询），再拿这个名单去查流水（外层查询）；名单不是提前抄好的，是现场算出来的。

### 新增或改动了什么

- 新增 `day39_subquery.py`：8 段演示，覆盖子查询能出现的 4 个位置（WHERE / SELECT 列表 / FROM / HAVING）和 3 种形态（标量 / 名单 IN / 派生表），外加相关子查询、EXISTS、WITH（CTE）、NOT IN 的 NULL 陷阱。
- 新语法：
  - 标量子查询：`SELECT (SELECT COUNT(*) FROM 留言) AS 留言数`——括号里只返回一行一列。
  - 相关子查询：`WHERE LENGTH(m.留言) > (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签)`——内层用了外层的 `m.标签`。
  - 派生表：`FROM (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a`——FROM 后面直接跟一个括号 SELECT，起个别名 `a`。
  - `IN (SELECT 留言编号 FROM 回复)` / `NOT IN (...)`。
  - `EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)` / `NOT EXISTS (...)`。
  - `WITH 标签统计 AS (...) SELECT ... FROM 标签统计`——给子查询起个临时名字，只在这一句里有效。
- 关键陷阱：**`NOT IN` 的名单里只要混进一个 NULL，整句返回 0 行**；换 `NOT EXISTS` 就对了。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_subquery.py —— 第 39 课·第 5 站：子查询（一句话里套一句话）

把「先算一个小结果，再拿它当条件/当表」写成一句 SQL。本脚本演示 7 种用法 + 1 个 NULL 陷阱：
    1. 标量子查询：整表平均字数 17.40
    2. 相关子查询：每行去比「本标签自己的均值」（高于均值 16 条）
    3. SELECT 列表里的标量子查询：每行旁边显示本标签均值与差值
    4. FROM 里的子查询（派生表）：先 GROUP BY 再 JOIN 回原表，结果与 2 一致
    5. IN / NOT IN：有回复 10 条 / 无回复 30 条
    6. NOT IN 遇 NULL 的坑：返回 0 行；换成 NOT EXISTS 得 30 行
    7. HAVING 里的子查询：平均字数高于全表均值的标签（只有差评）
    8. WITH（CTE）：给子查询起个临时名字，读起来像步骤说明

运行：python day39_subquery.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=" * 64)
    print("1. 标量子查询：只吐一个格子（一行一列）")
    print("=" * 64)
    r = cur.execute("SELECT COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数, "
                    "ROUND(AVG(LENGTH(留言)), 2) AS 平均字数 FROM 留言").fetchone()
    print("  全表：%d 条 / %d 字 / 平均 %.2f 字" % (r["条数"], r["总字数"], r["平均字数"]))
    r2 = cur.execute("SELECT (SELECT COUNT(*) FROM 留言) AS 留言数, "
                     "(SELECT COUNT(*) FROM 回复) AS 回复数, "
                     "(SELECT COUNT(*) FROM 助手历史) AS 历史数").fetchone()
    print("  SELECT 列表里放三个标量子查询：留言 %d / 回复 %d / 助手历史 %d" % (
        r2["留言数"], r2["回复数"], r2["历史数"]))

    print()
    print("=" * 64)
    print("2. 相关子查询：每行都拿「自己标签」的均值来比")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 编号, 标签, LENGTH(留言) AS 字数 FROM 留言 m
        WHERE LENGTH(m.留言) > (
            SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签
        )
        ORDER BY 标签, 字数 DESC, 编号
    """).fetchall()
    good = [r["编号"] for r in q2 if r["标签"] == "好评"]
    bad = [r["编号"] for r in q2 if r["标签"] == "差评"]
    print("  高于本标签均值：%d 条（好评 %d / 差评 %d）" % (len(q2), len(good), len(bad)))
    print("    好评：%s" % " ".join(good))
    print("    差评：%s" % " ".join(bad))
    print("  内层子查询用了外层 m.标签 → 外层每来一行，内层就重算一次（40 行就重算 40 次）。")

    print()
    print("=" * 64)
    print("3. SELECT 列表里的标量子查询：每行旁边带上本标签均值")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 编号, 标签, LENGTH(留言) AS 字数,
               (SELECT ROUND(AVG(LENGTH(m2.留言)), 2) FROM 留言 m2 WHERE m2.标签 = m.标签) AS 标签均值,
               ROUND(LENGTH(m.留言) - (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签), 2) AS 高出
        FROM 留言 m
        WHERE 编号 IN ('001', '009', '021', '024')
        ORDER BY 编号
    """).fetchall()
    for r in q3:
        print("  %s | %s | %2d 字 | 均值 %.2f | 高出 %+.2f" % (
            r["编号"], r["标签"], r["字数"], r["标签均值"], r["高出"]))

    print()
    print("=" * 64)
    print("4. FROM 里的子查询（派生表）：先分组，再 JOIN 回原表")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT m.编号, m.标签, LENGTH(m.留言) AS 字数, ROUND(a.均值, 2) AS 标签均值
        FROM 留言 m
        JOIN (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a
          ON a.标签 = m.标签
        WHERE LENGTH(m.留言) > a.均值
        ORDER BY m.标签, 字数 DESC, m.编号
    """).fetchall()
    same_ids = [r["编号"] for r in q4] == [r["编号"] for r in q2]
    print("  派生表版本同样得到 %d 条，与第 2 步逐条一致？ %s" % (len(q4), same_ids))
    print("  区别：派生表只分组算 1 次（2 行），再 JOIN 40 行；相关子查询要算 40 次。")

    print()
    print("=" * 64)
    print("5. IN / NOT IN：有回复 10 条，无回复 30 条")
    print("=" * 64)
    replied = cur.execute("SELECT 编号 FROM 留言 WHERE 编号 IN (SELECT 留言编号 FROM 回复) ORDER BY 编号").fetchall()
    noreply = cur.execute("SELECT 编号 FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复) ORDER BY 编号").fetchall()
    print("  有回复 %d 条：%s" % (len(replied), " ".join(r["编号"] for r in replied)))
    print("  无回复 %d 条（前 10 个）：%s" % (len(noreply), " ".join(r["编号"] for r in noreply[:10])))
    print("  差评里未回复：%d 条" % cur.execute(
        "SELECT COUNT(*) FROM 留言 WHERE 标签 = '差评' AND 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0])

    print()
    print("=" * 64)
    print("6. NULL 陷阱：NOT IN 的名单里只要混进一个 NULL，整句就 0 行")
    print("=" * 64)
    print("  SELECT 'A' NOT IN ('A', NULL) →", cur.execute("SELECT 'A' NOT IN ('A', NULL)").fetchone()[0])
    print("  SELECT 'B' NOT IN ('A', NULL) →", cur.execute("SELECT 'B' NOT IN ('A', NULL)").fetchone()[0])
    bad_null = cur.execute("""
        SELECT COUNT(*) FROM 留言
        WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)
    """).fetchone()[0]
    good_exists = cur.execute("""
        SELECT COUNT(*) FROM 留言 m
        WHERE NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)
    """).fetchone()[0]
    print("  NOT IN（名单里混 NULL）→ %d 行（全被吞了！）" % bad_null)
    print("  NOT EXISTS 同样的问题      → %d 行（正确）" % good_exists)
    print("  原因：x NOT IN ('A', NULL) 等价于 x<>'A' AND x<>NULL，而 x<>NULL 结果是 NULL（不知道），")
    print("        WHERE 只留结果为 True 的行 → 一行都不留。")

    print()
    print("=" * 64)
    print("7. HAVING 里的子查询：平均字数高于全表均值的标签")
    print("=" * 64)
    q7 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
        FROM 留言
        GROUP BY 标签
        HAVING AVG(LENGTH(留言)) > (SELECT AVG(LENGTH(留言)) FROM 留言)
        ORDER BY 平均字数 DESC
    """).fetchall()
    for r in q7:
        print("  %s：%d 条，平均 %.2f 字（全表均值 17.40）" % (r["标签"], r["条数"], r["平均字数"]))

    print()
    print("=" * 64)
    print("8. WITH（CTE）：给子查询起个临时名字，一句拆成两步读")
    print("=" * 64)
    q8 = cur.execute("""
        WITH 标签统计 AS (
            SELECT 标签, COUNT(*) AS 条数, AVG(LENGTH(留言)) AS 均值
            FROM 留言 GROUP BY 标签
        )
        SELECT t.标签, t.条数, ROUND(t.均值, 2) AS 均值,
               (SELECT COUNT(*) FROM 留言 m WHERE m.标签 = t.标签 AND LENGTH(m.留言) > t.均值) AS 高于均值条数
        FROM 标签统计 t ORDER BY t.标签
    """).fetchall()
    for r in q8:
        print("  %s：%d 条，均值 %.2f，高于均值 %d 条" % (r["标签"], r["条数"], r["均值"], r["高于均值条数"]))

    conn.close()


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
1. 标量子查询：只吐一个格子（一行一列）
================================================================
  全表：40 条 / 696 字 / 平均 17.40 字
  SELECT 列表里放三个标量子查询：留言 40 / 回复 10 / 助手历史 19

================================================================
2. 相关子查询：每行都拿「自己标签」的均值来比
================================================================
  高于本标签均值：16 条（好评 9 / 差评 7）
    好评：021 026 003 012 017 010 020 022 025
    差评：001 009 006 008 005 011 004
  内层子查询用了外层 m.标签 → 外层每来一行，内层就重算一次（40 行就重算 40 次）。

================================================================
3. SELECT 列表里的标量子查询：每行旁边带上本标签均值
================================================================
  001 | 差评 | 31 字 | 均值 19.05 | 高出 +11.95
  009 | 差评 | 30 字 | 均值 19.05 | 高出 +10.95
  021 | 好评 | 21 字 | 均值 15.75 | 高出 +5.25
  024 | 好评 | 10 字 | 均值 15.75 | 高出 -5.75

================================================================
4. FROM 里的子查询（派生表）：先分组，再 JOIN 回原表
================================================================
  派生表版本同样得到 16 条，与第 2 步逐条一致？ True
  区别：派生表只分组算 1 次（2 行），再 JOIN 40 行；相关子查询要算 40 次。

================================================================
5. IN / NOT IN：有回复 10 条，无回复 30 条
================================================================
  有回复 10 条：002 003 004 006 007 008 011 012 015 020
  无回复 30 条（前 10 个）：001 005 009 010 013 014 016 017 018 019
  差评里未回复：15 条

================================================================
6. NULL 陷阱：NOT IN 的名单里只要混进一个 NULL，整句就 0 行
================================================================
  SELECT 'A' NOT IN ('A', NULL) → 0
  SELECT 'B' NOT IN ('A', NULL) → None
  NOT IN（名单里混 NULL）→ 0 行（全被吞了！）
  NOT EXISTS 同样的问题      → 30 行（正确）
  原因：x NOT IN ('A', NULL) 等价于 x<>'A' AND x<>NULL，而 x<>NULL 结果是 NULL（不知道），
        WHERE 只留结果为 True 的行 → 一行都不留。

================================================================
7. HAVING 里的子查询：平均字数高于全表均值的标签
================================================================
  差评：20 条，平均 19.05 字（全表均值 17.40）

================================================================
8. WITH（CTE）：给子查询起个临时名字，一句拆成两步读
================================================================
  好评：20 条，均值 15.75，高于均值 9 条
  差评：20 条，均值 19.05，高于均值 7 条
```

### 验证点（看到这六行就算过）

- 全表 40 条 / 696 字 / 平均 17.40 字；三个标量子查询：留言 40 / 回复 10 / 助手历史 19。
- 相关子查询高于本标签均值：16 条（好评 9 条：021 026 003 012 017 010 020 022 025；差评 7 条：001 009 006 008 005 011 004），与第 2 站基线一致。
- 派生表版本同样 16 条，逐条一致 True。
- IN 有回复 10 条（002 003 004 006 007 008 011 012 015 020）；NOT IN 无回复 30 条；差评里未回复 15 条。
- `'A' NOT IN ('A', NULL)` 返回 0；`'B' NOT IN ('A', NULL)` 返回 None；NOT IN 名单混 NULL 返回 0 行；NOT EXISTS 返回 30 行。
- HAVING 子查询只留「差评 20 条，平均 19.05 字」；CTE 得到 好评高于均值 9 条 / 差评 7 条。

### 子查询的 4 个位置（一张表分清）

| 位置 | 长什么样 | 本课例子 | 返回形态要求 |
|---|---|---|---|
| WHERE 里 | `WHERE 列 > (SELECT ...)` / `IN (SELECT ...)` | 高于本标签均值；有回复的留言 | 标量（1 行 1 列）或名单（1 列多行） |
| SELECT 列表里 | `SELECT 列, (SELECT ...) AS 别名` | 每行旁边带上本标签均值 | 必须是标量（每个外层行只对应 1 个值） |
| FROM 里（派生表） | `FROM (SELECT ... GROUP BY ...) a` | 先按标签算均值再 JOIN 回留言 | 一张小表，必须起别名 |
| HAVING 里 | `HAVING AVG(...) > (SELECT ...)` | 平均字数高于全表的标签 | 标量 |

### 相关子查询 vs 派生表（同一件事的两种写法）

| 对比项 | 相关子查询（第 2 段） | 派生表 + JOIN（第 4 段） |
|---|---|---|
| 写法 | 子查询写在 WHERE 里，用外层 `m.标签` | 子查询写在 FROM 里，先算出 2 行均值表，再 JOIN |
| 执行思路 | 外层每来一行，内层就重算一次：40 行 × 扫 40 行 = **1600 行次** | 先 GROUP BY 扫 40 行算 2 行，再 JOIN 扫 40 行 = **80 行次** |
| 结果 | 16 条 | 16 条，逐条一致 |
| 适合 | 逻辑直白、外层行数少；或需要「每行各自的条件」 | 外层行数多、子查询结果能被多行复用 |
| 代价提醒 | 数据 10 万行时 100000² = 100 亿行次，可能从毫秒变分钟 | 10 万行时约 20 万行次，线性增长 |

> 注意：1600 vs 80 是「扫描行次」的理论计算（第 9 站第 6 段手算），不是毫秒实测。40 行太小，两种写法耗时都不到 0.1 毫秒；这里比的是「数据变大后谁会先撑不住」。

### NULL 陷阱：三值逻辑一次说透

SQL 的布尔值不是两种，而是三种：**TRUE / FALSE / NULL（不知道）**。

| 表达式 | 结果 | 为什么 |
|---|---|---|
| `'A' IN ('A', NULL)` | TRUE（1） | 名单里找到 'A' |
| `'A' NOT IN ('A', NULL)` | FALSE（0） | 找到 'A'，取反为假 |
| `'B' NOT IN ('A', NULL)` | **NULL** | 等价于 `'B' <> 'A' AND 'B' <> NULL`；`'B' <> NULL` 是 NULL（不知道等不等于空），TRUE AND NULL = NULL |
| `WHERE` 遇到 NULL | 丢弃该行 | WHERE 只保留结果为 TRUE 的行 |

所以 `编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)` 里，对每一条留言来说结果要么是 FALSE 要么是 NULL，**没有一条是 TRUE**，整句 0 行。正确写法是 `NOT EXISTS`（它只问「配得上的行存不存在」，不产生 NULL 比较），或者子查询里加 `WHERE 留言编号 IS NOT NULL`。

### EXISTS 与 IN 怎么选

| 场景 | 推荐 | 原因 |
|---|---|---|
| 子查询结果可能有 NULL | `NOT EXISTS` | 不受三值逻辑影响 |
| 子查询结果是一列干净的值（NOT NULL） | `IN` / `NOT IN` | 读起来最接近自然语言 |
| 只关心「有没有」、不关心具体值 | `EXISTS` | 配上一行就停，不用把名单全部取出来 |
| 子查询列很多、只想判断存在 | `EXISTS (SELECT 1 FROM ...)` | 写 `SELECT 1` 是习惯，写 `SELECT *` 也一样 |

### WITH（CTE）：把长句子拆成「第一步、第二步」

```text
WITH 标签统计 AS (
    SELECT 标签, COUNT(*) AS 条数, AVG(LENGTH(留言)) AS 均值
    FROM 留言 GROUP BY 标签
)
SELECT t.标签, t.条数, ... FROM 标签统计 t ORDER BY t.标签
```

`WITH` 定义的 `标签统计` 就像「先算好的一张小表」，只在这一句里有效，执行完就消失。它和视图的区别是：**CTE 用完即弃，视图存进数据库目录长期复用**——这就是下一站要讲的视图。

### 小练习（3 分钟）

把第 6 段的 `NOT IN` 子查询改成 `SELECT 留言编号 FROM 回复 WHERE 留言编号 IS NOT NULL UNION ALL SELECT NULL`，猜一猜结果还是 0 行吗？（提示：只要名单里还有一个 NULL，`NOT IN` 就还是 0 行。）再改成 `NOT EXISTS` 确认得到 30 行。

---

## 第 6 站：视图——把常用查询存成名字（约 12 分钟）

### 这一步解决什么问题

第 5 站的 CTE 用完就消失；如果一句查询（比如「留言概览：带字数和是否提及退款」）每天要用十次，每次重写一遍既啰嗦又容易写错。视图（view）就是**给一句 SELECT 起个名字存进数据库目录**：以后 `SELECT * FROM v_留言概览` 就像查一张表，但视图里**不存数据**，每次被查到时才现场执行那句 SELECT。

生活里的类比：公司墙上贴的「报销单填写模板」——模板本身不是报销记录，只是一张印好的格式；你每次照着填，填进去的内容随时会变，模板还是那张模板。

### 新增或改动了什么

- 新增 `day39_view.py`：建 3 个视图、像查表一样查、验证视图不存数据、量文件大小、演示「视图不能带参数」、3 个真实报错、清理演示视图。
- 3 个视图：
  - `v_留言概览`：在 `留言` 基础上多算两列——`LENGTH(留言) AS 字数`、`CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END AS 提及退款`。
  - `v_标签统计`：**视图套视图**——从 `v_留言概览` 里按标签分组，算条数 / 平均字数 / 退款条数 / 退款提及率。
  - `v_未回复差评`：差评里 `NOT EXISTS` 没有回复的 15 条（演示用，最后删掉）。
- 新语法：`CREATE VIEW 名字 AS SELECT ...`、`DROP VIEW IF EXISTS 名字`、`SELECT name FROM sqlite_master WHERE type='view'`。
- 新事实：
  - 视图只是目录里的一行 SQL 文本，**不复制数据**：建 3 个视图前后 `.db` 都是 61440 字节（差 0 字节）。
  - 改基表（未提交）→ 立刻查视图，字数 18 变 22；回滚 → 又变回 18。
  - 视图定义里**不能带参数**（不能写 `v_标签统计(标签 => '差评')`）；想按关键字查，只能查询时自己写 `WHERE 留言 LIKE ?`——如果这种「带参数的查询」被调用很多次，就该封装成函数/类方法（第 7 站）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_view.py —— 第 39 课·第 6 站：视图（把常用查询存成名字）

视图 = 给一句 SELECT 起个名字存进数据库目录。它不复制数据，每次被查到时才现场执行。
本脚本演示：
    1. 建 3 个视图：v_留言概览（加字数/退款两列）、v_标签统计（视图套视图）、v_未回复差评
    2. 像查表一样查视图；sqlite_master 里 type='view'
    3. 视图不存数据：改基表 → 视图立刻跟着变；回滚 → 又变回去
    4. 视图文件体积：建视图前后 .db 文件大小对比
    5. 视图不能带参数 → 想要「传关键字查」只能每次写 WHERE 或封装成函数（下一站）
    6. 三个真实报错：重复建、改聚合视图、查不存在的视图
    7. 清理：DROP VIEW（保留 v_留言概览 与 v_标签统计 给后面的脚本用）

运行：python day39_view.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


def main():
    size0 = os.path.getsize(DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 先清理同名视图，保证脚本可以重复运行
    for v in ("v_留言概览", "v_标签统计", "v_未回复差评", "v_不存在"):
        cur.execute("DROP VIEW IF EXISTS %s" % v)
    conn.commit()

    print("=" * 64)
    print("1. 建 3 个视图")
    print("=" * 64)
    cur.execute("""
        CREATE VIEW v_留言概览 AS
        SELECT 编号, 留言, 标签, LENGTH(留言) AS 字数,
               CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END AS 提及退款
        FROM 留言
    """)
    cur.execute("""
        CREATE VIEW v_标签统计 AS
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(AVG(字数), 2) AS 平均字数,
               SUM(提及退款) AS 退款条数,
               ROUND(SUM(提及退款) * 100.0 / COUNT(*), 1) AS 退款提及率
        FROM v_留言概览 GROUP BY 标签
    """)
    cur.execute("""
        CREATE VIEW v_未回复差评 AS
        SELECT 编号, 留言, LENGTH(留言) AS 字数
        FROM 留言 m
        WHERE 标签 = '差评'
          AND NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)
    """)
    conn.commit()
    print("  已建：v_留言概览 / v_标签统计 / v_未回复差评")
    for r in cur.execute("SELECT type, name FROM sqlite_master WHERE type = 'view' ORDER BY name"):
        print("  sqlite_master → %s | %s" % (r["type"], r["name"]))

    print()
    print("=" * 64)
    print("2. 像查表一样查视图")
    print("=" * 64)
    print("  v_标签统计：")
    for r in cur.execute("SELECT * FROM v_标签统计 ORDER BY 标签"):
        print("    %s | %d 条 | 平均 %.2f 字 | 退款 %d 条 | %.1f%%" % (
            r["标签"], r["条数"], r["平均字数"], r["退款条数"], r["退款提及率"]))
    print("  v_未回复差评：%d 条" % cur.execute("SELECT COUNT(*) FROM v_未回复差评").fetchone()[0])
    top = cur.execute("SELECT 编号, 字数 FROM v_未回复差评 ORDER BY 字数 DESC, 编号 LIMIT 3").fetchall()
    print("    最长 3 条：%s" % " / ".join("%s(%d字)" % (r["编号"], r["字数"]) for r in top))
    one = cur.execute("SELECT * FROM v_留言概览 WHERE 编号 = '002'").fetchone()
    print("  v_留言概览 002：%s | %d 字 | 提及退款=%d" % (one["标签"], one["字数"], one["提及退款"]))
    print("  视图也能继续筛：SELECT * FROM v_留言概览 WHERE 提及退款 = 1 AND 标签 = '差评' → %d 条" % (
        cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 提及退款 = 1 AND 标签 = '差评'").fetchone()[0]))

    print()
    print("=" * 64)
    print("3. 视图不存数据：基表一改，视图立刻变；回滚又变回去")
    print("=" * 64)
    before = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    conn.execute("BEGIN")
    conn.execute("UPDATE 留言 SET 留言 = 留言 || '（补录）' WHERE 编号 = '002'")
    mid = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    conn.rollback()
    after = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    print("  002 字数：改前 %d → 未提交时查视图 %d → 回滚后再查 %d" % (before, mid, after))
    print("  结论：视图里没有存一份 40 行的副本，它只是「记住了一句 SQL」。")

    print()
    print("=" * 64)
    print("4. 建视图前后文件大小（视图不复制数据）")
    print("=" * 64)
    conn.commit()
    size1 = os.path.getsize(DB)
    print("  建 3 个视图前：%d 字节 ｜ 建完后：%d 字节 ｜ 差值：%+d 字节" % (size0, size1, size1 - size0))
    print("  （SQLite 按 4096 字节一页分配；视图只往目录 sqlite_master 里写几行 SQL 文本，")
    print("   原来的页还有空位时文件甚至一个字节都不长。）")

    print()
    print("=" * 64)
    print("5. 视图不能带参数：想传关键字只能自己写 WHERE")
    print("=" * 64)
    kw = "退款"
    n = cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 留言 LIKE ?", ("%" + kw + "%",)).fetchone()[0]
    print("  查 v_留言概览 里含「%s」的：%d 条（参数是查询时传的，不是视图定义里带的）" % (kw, n))
    print("  如果这个「按关键字 + 标签 + 分页查」被调用 5 次以上 → 该封装成 Python 函数/类方法了。")

    print()
    print("=" * 64)
    print("6. 三个真实报错")
    print("=" * 64)
    for label, sql in [
        ("重复建同名视图", "CREATE VIEW v_留言概览 AS SELECT 1"),
        ("改聚合视图", "UPDATE v_标签统计 SET 条数 = 1"),
        ("查不存在的视图", "SELECT * FROM v_不存在"),
    ]:
        try:
            cur.execute(sql)
            print("  %s：居然成功？" % label)
        except sqlite3.OperationalError as e:
            print("  %s → OperationalError: %s" % (label, e))

    print()
    print("=" * 64)
    print("7. DROP VIEW：删掉演示用的 v_未回复差评，保留前两个")
    print("=" * 64)
    cur.execute("DROP VIEW v_未回复差评")
    conn.commit()
    print("  剩余视图：", [r["name"] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type = 'view' ORDER BY name")])
    print("  最终库大小：%d 字节（初始 %d 字节）" % (os.path.getsize(DB), size0))

    conn.close()


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
1. 建 3 个视图
================================================================
  已建：v_留言概览 / v_标签统计 / v_未回复差评
  sqlite_master → view | v_未回复差评
  sqlite_master → view | v_标签统计
  sqlite_master → view | v_留言概览

================================================================
2. 像查表一样查视图
================================================================
  v_标签统计：
    好评 | 20 条 | 平均 15.75 字 | 退款 0 条 | 0.0%
    差评 | 20 条 | 平均 19.05 字 | 退款 8 条 | 40.0%
  v_未回复差评：15 条
    最长 3 条：001(31字) / 009(30字) / 005(21字)
  v_留言概览 002：差评 | 18 字 | 提及退款=1
  视图也能继续筛：SELECT * FROM v_留言概览 WHERE 提及退款 = 1 AND 标签 = '差评' → 8 条

================================================================
3. 视图不存数据：基表一改，视图立刻变；回滚又变回去
================================================================
  002 字数：改前 18 → 未提交时查视图 22 → 回滚后再查 18
  结论：视图里没有存一份 40 行的副本，它只是「记住了一句 SQL」。

================================================================
4. 建视图前后文件大小（视图不复制数据）
================================================================
  建 3 个视图前：61440 字节 ｜ 建完后：61440 字节 ｜ 差值：+0 字节
  （SQLite 按 4096 字节一页分配；视图只往目录 sqlite_master 里写几行 SQL 文本，
   原来的页还有空位时文件甚至一个字节都不长。）

================================================================
5. 视图不能带参数：想传关键字只能自己写 WHERE
================================================================
  查 v_留言概览 里含「退款」的：8 条（参数是查询时传的，不是视图定义里带的）
  如果这个「按关键字 + 标签 + 分页查」被调用 5 次以上 → 该封装成 Python 函数/类方法了。

================================================================
6. 三个真实报错
================================================================
  重复建同名视图 → OperationalError: view v_留言概览 already exists
  改聚合视图 → OperationalError: cannot modify v_标签统计 because it is a view
  查不存在的视图 → OperationalError: no such table: v_不存在

================================================================
7. DROP VIEW：删掉演示用的 v_未回复差评，保留前两个
================================================================
  剩余视图： ['v_标签统计', 'v_留言概览']
  最终库大小：61440 字节（初始 61440 字节）
```

### 验证点（看到这六行就算过）

- `sqlite_master` 里 3 个 `view`：v_未回复差评、v_标签统计、v_留言概览。
- 查 `v_标签统计`：好评 20 条 / 平均 15.75 / 退款 0 条 / 0.0%；差评 20 条 / 平均 19.05 / 退款 8 条 / 40.0%。
- 查 `v_未回复差评`：15 条；最长 3 条：001(31 字) / 009(30 字) / 005(21 字)。
- 002 字数：改前 18 → 未提交时查视图 22 → 回滚后再查 18。
- 建视图前后都是 61440 字节，差值 +0 字节。
- 3 个真实报错：`view v_留言概览 already exists`、`cannot modify v_标签统计 because it is a view`、`no such table: v_不存在`。
- 最后只剩 2 个视图：`['v_标签统计', 'v_留言概览']`。

### 代码拆解（为什么这么写）

| 地方 | 说明 |
|---|---|
| `DROP VIEW IF EXISTS` 先清一遍 | 视图名在库里必须唯一；脚本要能反复跑，先删再建 |
| `v_标签统计` 直接 `FROM v_留言概览` | 视图可以套视图：先定义「干净的一行留言长什么样」，再在它上面分组，SQL 不重复写 `LENGTH` 和 `CASE WHEN` |
| `CREATE VIEW v_未回复差评 AS ... NOT EXISTS (...)` | 视图定义里可以用子查询、JOIN、GROUP BY、CASE WHEN——只要是一句 SELECT 就行 |
| `SELECT type, name FROM sqlite_master WHERE type='view'` | 视图和表、索引都记在 `sqlite_master` 目录里，用 `type='view'` 过滤 |
| `conn.execute("BEGIN")` → UPDATE → 查视图 → `conn.rollback()` | 用事务做「临时改一下看效果再撤回」，不留下脏数据；这也是第 38 课事务知识的复用 |
| 文件大小 `os.path.getsize(DB)` | SQLite 按 4096 字节一页分配；视图只往目录页写几行文本，原来那页还有空位 → 文件一字节都不长 |
| 报错 1：`view v_留言概览 already exists` | 注意报错说的是 **view** … already exists（不是 table），说明 SQLite 知道它是视图 |
| 报错 2：`cannot modify v_标签统计 because it is a view` | 带 GROUP BY / 聚合的视图只读；想改数据只能改基表 `留言` |
| 报错 3：`no such table: v_不存在` | SQLite 报「no such table」而不是「no such view」——它把视图当表来查，找不到就按表的说法报错，别被「table」这个词带偏 |
| `DROP VIEW v_未回复差评` | 删视图只删「保存的那句 SQL」，不删 `留言` 或 `回复` 里的任何一行数据 |

### 视图 vs 子查询 vs 临时表 vs 表（一张表分清）

| 对比项 | 表（table） | 视图（view） | CTE（WITH） | 子查询（派生表） |
|---|---|---|---|---|
| 存不存数据 | 存，占磁盘 | 不存，只存一句 SQL | 不存，语句内临时 | 不存，语句内临时 |
| 活多久 | 永久 | 永久（直到 DROP VIEW） | 这一句执行完就没了 | 这一句执行完就没了 |
| 能不能复用 | 能 | 能（跨脚本、跨连接） | 只在同一句里 | 只在同一句里 |
| 能不能带参数 | 不适用 | **不能** | 不能 | 不能（但外层可传 ?） |
| 能不能改数据 | 能 | 聚合视图只读；简单视图有条件可改（不建议） | 不能 | 不能 |
| 适合什么 | 存事实数据 | 存「大家都要用的报表口径」 | 把长 SQL 拆成两步读 | 一次性中间结果 |

### 什么时候该建视图（3 条判断）

1. **同一段复杂 SQL 被 2 个以上脚本/查询重复写** → 建视图，口径只维护一份；
2. **口径容易变**（比如「字数」以后改成「去掉标点后的字数」）→ 建视图，改一处全部生效；
3. **要给不写 SQL 的人看**（比如报表工具、BI）→ 视图就是一张「看得懂的表」。

反例：只在一个脚本里用一次、还要传不同参数（关键字、标签、分页）的查询——**不要硬做成视图**，做成第 7 站的仓库方法更合适。

### 小练习（3 分钟）

在 `day39_view.py` 里临时加一个视图 `v_退款留言 AS SELECT 编号, 留言 FROM 留言 WHERE 留言 LIKE '%退款%'`，查它返回 8 行；再执行 `DROP VIEW v_退款留言`，确认 `SELECT COUNT(*) FROM 留言` 还是 40（删视图不影响数据）。

---

## 第 7 站：把「连接 + 参数化查询 + 事务」封装成函数与类（约 16 分钟）

### 这一步解决什么问题

到第 6 站为止，每个脚本都在重复这几件事：`connect` → 设 `row_factory` → 设 `PRAGMA foreign_keys` → `execute` → `fetchall` → 记得 `close`；SQL 字符串散落在各个脚本里，改一个表名要全局搜索。更危险的是：只要有一次忘了参数化、忘了转义 `%`、忘了打开外键，就会埋雷。

这一站把重复动作收进两个层次：

1. **4 个通用函数**：`连接()`、`查多行()`、`查一行()`、`查一个值()`、`执行()`——所有脚本共用，连接设置只写一次；
2. **`class 留言仓库`**：把「留言」相关的 7 个查询/写入收进一个类，外面只调 `仓.搜索("退款")`、`仓.概览()`，**不碰 SQL 字符串**。

生活里的类比：小区快递站以前是「谁寄件谁自己去仓库翻货架」（每个脚本自己写 SQL）；现在设了一个**办事窗口**（仓库类），你只要递一张单子说「查退款」「加一条回复」，窗口里面怎么翻货架你不用管，也不会把货架翻乱。

### 新增或改动了什么

- 新增 `day39_store.py`：
  - 第 1 层 5 个函数：`连接(路径)`、`查多行(conn, sql, 参数)`、`查一行(...)`、`查一个值(...)`、`执行(...)`。
  - 第 2 层 `class 留言仓库`：`__init__` / `close` / `__enter__` / `__exit__`，读方法 `条数`、`按标签统计`、`按标签长度分组`、`搜索`、`最长差评`、`概览`，写方法 `加回复`。
  - 第 3 层 4 个安全验证：正常搜索、注入串与通配符转义、外键拦截、正常加回复再删除复原。
- 新语法 / 新机制：
  - `conn.row_factory = sqlite3.Row`：查询结果按列名取值 `r["编号"]`，`dict(r)` 转普通字典。
  - `with conn:` 是**事务**上下文（正常 commit、异常 rollback），**不会关连接**；`with 留言仓库() as 仓:` 才是**关连接**的上下文（`__exit__` 里 `self.close()`）。
  - `LIKE ? ESCAPE '\'` + 先把 `\`、`%`、`_` 三个字符转义：用户输入 `%` 不会变成「匹配全部」。
  - `PRAGMA foreign_keys = ON` 放在 `连接()` 里：每次连接都自动打开外键检查。
  - `lastrowid`（INSERT 后新行的自增编号）与 `rowcount`（上一条语句影响几行；UPDATE 命中 1 行返回 1，UPDATE 的 lastrowid 是 0）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_store.py —— 第 39 课·第 7 站：把「连接 + 参数化查询 + 事务」封装成函数与类

第 38 课每写一个查询都要：connect → cursor → execute → fetchall → close，SQL 还散落在各处。
本脚本分三层递进：
    第 1 层  4 个通用函数：查多行 / 查一行 / 查一个值 / 执行（自动 commit 或 rollback）
    第 2 层  class 留言仓库：把「留言」相关的 7 个查询收进一个类，外部只调方法不写 SQL
    第 3 层  安全与事务验证：注入串 0 行、LIKE 通配符转义、外键拦截、with 自动关连接

运行：python day39_store.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


# ======================= 第 1 层：4 个通用函数 =======================
def 连接(路径=DB):
    """打开连接并统一设置：行工厂用 Row（可按列名取值）+ 打开外键检查。"""
    conn = sqlite3.connect(路径)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def 查多行(conn, sql, 参数=()):
    """查多行：返回 [dict, ...]；参数一律用 ? 占位，绝不拼字符串。"""
    return [dict(r) for r in conn.execute(sql, 参数).fetchall()]


def 查一行(conn, sql, 参数=()):
    """查一行：没查到返回 None。"""
    r = conn.execute(sql, 参数).fetchone()
    return dict(r) if r is not None else None


def 查一个值(conn, sql, 参数=()):
    """查一个格子（如 COUNT(*)）。"""
    r = conn.execute(sql, 参数).fetchone()
    return r[0] if r is not None else None


def 执行(conn, sql, 参数=()):
    """写操作：用 with conn 包住——正常自动 commit，抛异常自动 rollback。返回 (lastrowid, rowcount)。"""
    with conn:
        cur = conn.execute(sql, 参数)
        return cur.lastrowid, cur.rowcount


# ======================= 第 2 层：留言仓库类 =======================
class 留言仓库:
    """所有「留言库」的 SQL 都收在这个类里；外面只调方法，不碰 SQL 字符串。"""

    def __init__(self, db_path=DB):
        self.db_path = db_path
        self.conn = 连接(db_path)

    def close(self):
        self.conn.close()

    def __enter__(self):          # with 留言仓库() as 仓: → 进入时返回仓库本身
        return self

    def __exit__(self, exc_type, exc, tb):   # 离开 with 块时无论成败都关连接
        self.close()

    # ---- 读 ----
    def 条数(self):
        return 查一个值(self.conn, "SELECT COUNT(*) FROM 留言")

    def 按标签统计(self):
        return 查多行(self.conn, "SELECT 标签, 条数, 平均字数, 退款条数, 退款提及率 "
                                "FROM v_标签统计 ORDER BY 标签")

    def 按标签长度分组(self):
        return 查多行(self.conn, """
            SELECT 标签,
                   CASE WHEN LENGTH(留言) >= 20 THEN '长(>=20字)' ELSE '短(<20字)' END AS 长度档,
                   COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
            FROM 留言 GROUP BY 标签, 长度档 ORDER BY 标签, 长度档
        """)

    def 搜索(self, 关键字, 标签=None, 上限=10):
        """按关键字搜留言：LIKE 的 % _ \\ 三个通配符先转义，再参数化传入。"""
        转义 = (关键字.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_"))
        sql = "SELECT 编号, 标签, 留言 FROM 留言 WHERE 留言 LIKE ? ESCAPE '\\'"
        参数 = ["%" + 转义 + "%"]
        if 标签 is not None:
            sql += " AND 标签 = ?"
            参数.append(标签)
        sql += " ORDER BY 编号 LIMIT ?"
        参数.append(上限)
        return 查多行(self.conn, sql, 参数)

    def 最长差评(self, 前几条=3):
        return 查多行(self.conn, "SELECT 编号, LENGTH(留言) AS 字数 FROM 留言 "
                                "WHERE 标签 = '差评' ORDER BY 字数 DESC, 编号 LIMIT ?", (前几条,))

    def 概览(self):
        return {
            "留言数": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言"),
            "回复数": 查一个值(self.conn, "SELECT COUNT(*) FROM 回复"),
            "未回复": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                                        "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)"),
            "退款条数": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'"),
            "全表平均字数": 查一个值(self.conn, "SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言"),
        }

    # ---- 写 ----
    def 加回复(self, 留言编号, 回复人, 内容):
        """新增一条回复：外键检查已开，留言编号不存在会被数据库拦住并自动回滚。"""
        return 执行(self.conn, "INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)",
                  (留言编号, 回复人, 内容))


def main():
    print("=" * 64)
    print("第 1 层：函数版——4 个函数各管一件事")
    print("=" * 64)
    conn = 连接()
    print("  留言条数：", 查一个值(conn, "SELECT COUNT(*) FROM 留言"))
    rows = 查多行(conn, "SELECT 标签, COUNT(*) AS 条数 FROM 留言 GROUP BY 标签 ORDER BY 标签")
    print("  按标签：", rows)
    one = 查一行(conn, "SELECT 编号, 标签, LENGTH(留言) AS 字数 FROM 留言 WHERE 编号 = ?", ("001",))
    print("  查 001：", one)
    print("  查不存在的 999：", 查一行(conn, "SELECT * FROM 留言 WHERE 编号 = ?", ("999",)))
    new_id, affected = 执行(conn, "UPDATE 留言 SET 标签 = 标签 WHERE 编号 = ?", ("001",))
    print("  执行一条 UPDATE（值不变，只为看返回值）：lastrowid=%s rowcount=%d" % (new_id, affected))
    conn.close()

    print()
    print("=" * 64)
    print("第 2 层：类版——留言仓库，调用方一行拿结果")
    print("=" * 64)
    with 留言仓库() as 仓:
        print("  概览：", 仓.概览())
        print("  按标签统计：")
        for r in 仓.按标签统计():
            print("    %s | %d 条 | 平均 %.2f 字 | 退款 %d 条 | %.1f%%" % (
                r["标签"], r["条数"], r["平均字数"], r["退款条数"], r["退款提及率"]))
        print("  标签×长度档：")
        for r in 仓.按标签长度分组():
            print("    %s | %s | %d 条 | 平均 %.2f" % (r["标签"], r["长度档"], r["条数"], r["平均字数"]))
        print("  最长差评 Top3：", [(r["编号"], r["字数"]) for r in 仓.最长差评(3)])

    print()
    print("=" * 64)
    print("第 3 层：安全与事务——4 个验证")
    print("=" * 64)
    with 留言仓库() as 仓:
        print("  [1] 正常搜索：关键字「退款」→ %d 条" % len(仓.搜索("退款")))
        print("      关键字「退款」+ 标签「差评」→ %d 条" % len(仓.搜索("退款", 标签="差评")))
        print("      关键字「退款」+ 标签「好评」→ %d 条" % len(仓.搜索("退款", 标签="好评")))
        evil = "' OR '1'='1"
        print("  [2] 注入串 %r → %d 条（参数化把整串当普通文字找，找不到）" % (evil, len(仓.搜索(evil))))
        print("      通配符 %r（不转义会命中全部 40 条）→ %d 条" % ("%", len(仓.搜索("%"))))
        print("      下划线 %r（不转义会命中任意 1 个字）→ %d 条" % ("_", len(仓.搜索("_"))))
        before = 仓.概览()["回复数"]
        try:
            仓.加回复("999", "团长", "回复一条不存在的留言")
        except sqlite3.IntegrityError as e:
            print("  [3] 给不存在的留言 999 加回复 → IntegrityError: %s" % e)
        after_fail = 仓.概览()["回复数"]
        new_id, n = 仓.加回复("001", "团长", "已核实，今天下午补送。")
        after_ok = 仓.概览()["回复数"]
        print("  [4] 回复数：操作前 %d → 外键拦截后 %d → 正常加一条后 %d（新回复编号 %d）" % (
            before, after_fail, after_ok, new_id))
        # 把演示加的这条删掉，保证后面的脚本看到的数据还是 10 条回复
        执行(仓.conn, "DELETE FROM 回复 WHERE 回复编号 = ?", (new_id,))
        print("      演示完删掉（按回复编号 %d 精准删）→ 回复数回到 %d" % (new_id, 仓.概览()["回复数"]))

    print()
    print("=" * 64)
    print("离开 with 之后再调用：连接已关")
    print("=" * 64)
    try:
        仓.条数()
    except sqlite3.ProgrammingError as e:
        print("  ProgrammingError: %s" % e)


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
第 1 层：函数版——4 个函数各管一件事
================================================================
  留言条数： 40
  按标签： [{'标签': '好评', '条数': 20}, {'标签': '差评', '条数': 20}]
  查 001： {'编号': '001', '标签': '差评', '字数': 31}
  查不存在的 999： None
  执行一条 UPDATE（值不变，只为看返回值）：lastrowid=0 rowcount=1

================================================================
第 2 层：类版——留言仓库，调用方一行拿结果
================================================================
  概览： {'留言数': 40, '回复数': 10, '未回复': 30, '退款条数': 8, '全表平均字数': 17.4}
  按标签统计：
    好评 | 20 条 | 平均 15.75 字 | 退款 0 条 | 0.0%
    差评 | 20 条 | 平均 19.05 字 | 退款 8 条 | 40.0%
  标签×长度档：
    好评 | 短(<20字) | 18 条 | 平均 15.17
    好评 | 长(>=20字) | 2 条 | 平均 21.00
    差评 | 短(<20字) | 13 条 | 平均 16.15
    差评 | 长(>=20字) | 7 条 | 平均 24.43
  最长差评 Top3： [('001', 31), ('009', 30), ('006', 24)]

================================================================
第 3 层：安全与事务——4 个验证
================================================================
  [1] 正常搜索：关键字「退款」→ 8 条
      关键字「退款」+ 标签「差评」→ 8 条
      关键字「退款」+ 标签「好评」→ 0 条
  [2] 注入串 "' OR '1'='1" → 0 条（参数化把整串当普通文字找，找不到）
      通配符 '%'（不转义会命中全部 40 条）→ 0 条
      下划线 '_'（不转义会命中任意 1 个字）→ 0 条
  [3] 给不存在的留言 999 加回复 → IntegrityError: FOREIGN KEY constraint failed
  [4] 回复数：操作前 10 → 外键拦截后 10 → 正常加一条后 11（新回复编号 11）
      演示完删掉（按回复编号 11 精准删）→ 回复数回到 10

================================================================
离开 with 之后再调用：连接已关
================================================================
  ProgrammingError: Cannot operate on a closed database.
```

### 验证点（看到这六行就算过）

- 函数版：留言 40；按标签 `[{'标签': '好评', '条数': 20}, {'标签': '差评', '条数': 20}]`；001 是差评 31 字；查 999 返回 None；UPDATE 返回值 `lastrowid=0 rowcount=1`。
- 类版 `概览()`：`{'留言数': 40, '回复数': 10, '未回复': 30, '退款条数': 8, '全表平均字数': 17.4}`。
- 搜索「退款」8 条；「退款」+ 差评 8 条；「退款」+ 好评 0 条。
- 注入串 `"' OR '1'='1"` 返回 0 条；`%` 返回 0 条；`_` 返回 0 条。
- 给不存在的留言 999 加回复 → `IntegrityError: FOREIGN KEY constraint failed`；回复数 10 → 10 → 正常加一条 11（新编号 11）→ 删掉回到 10。
- 离开 `with` 后调用 `仓.条数()` → `ProgrammingError: Cannot operate on a closed database.`

### 代码拆解（逐块说清）

| 代码块 | 为什么这么写 | 不这样会怎样 |
|---|---|---|
| `连接()` 里统一设 `row_factory = sqlite3.Row` 与 `PRAGMA foreign_keys = ON` | 每个脚本各自 connect 时最容易漏掉外键开关 | 漏掉后孤儿回复能插进去（第 10 站坑 14） |
| `查多行` 返回 `[dict(r) for r in ...]` | 返回普通字典，后面转 JSON、打印都方便，不依赖连接生命周期 | 直接返回 Row 对象，连接关了以后取值会出问题 |
| `执行()` 里 `with conn:` 包住 execute | 正常自动 commit，异常自动 rollback，不用手写 try/except/rollback | 改到一半抛异常，前几步留在事务里忘了回滚 |
| `搜索()` 先做 `转义` 再拼 `%...%`，SQL 用 `?` + `ESCAPE '\'` | 参数化只防「引号注入」，不防 `%` `_` 通配符；两个都要做 | 用户搜 `%` 返回全部 40 条（坑 15） |
| `上限=10` 走 `LIMIT ?` | SQLite 支持 `LIMIT ?` 参数化，不用把数字拼进 SQL | 拼字符串虽然这里安全，但养成坏习惯 |
| `加回复()` 用 `执行()` | 外键失败时抛 `IntegrityError`，`with conn` 自动回滚 | 忘了回滚，连接一直挂着事务 |
| `__enter__` 返回 `self`、`__exit__` 调 `close()` | 让调用方写 `with 留言仓库() as 仓:`，离开自动关连接 | 忘了 close 会占着文件句柄；Windows 上甚至删不掉 `.db` 文件 |
| 演示加回复后按 `回复编号` 删掉 | 让脚本可重复运行、不污染后面的自检数据（仍是 10 条回复） | 每跑一次多一条回复，自检「回复数 10」失败 |
| `仓.加回复("999", ...)` 用 try/except 接住 | 这是「故意触发」的验证，接住后打印真实报错类型 | 不接住脚本直接崩，看不到后面的验证 |

### 函数版 vs 类版：什么时候用哪个

| 对比项 | 4 个通用函数 | `留言仓库` 类 |
|---|---|---|
| 适合 | 一次性脚本、临时分析、写作业 | 会被反复调用的业务代码、多个脚本共用 |
| 调用方要写什么 | 要自己写 SQL 字符串 | 只调方法：`仓.搜索("退款", 标签="差评")` |
| SQL 放哪 | 散在调用处 | 全部集中在类里，改一处生效 |
| 连接管理 | 调用方自己 connect / close | `with 留言仓库() as 仓:` 自动关 |
| 安全 | 靠调用方记得参数化和转义 | 类里统一处理，调用方想犯错都难 |
| 代价 | 轻量、灵活 | 多写一个类；需求一变要改类方法 |

> 一句话：**函数是「工具箱」，类是「办事窗口」。** 小脚本用工具箱；一旦同一套查询被第 2 个脚本复用，就该收进窗口。

### 关于 `with conn` 与 `with 留言仓库()` 的区别（必须分清）

```text
with conn:            ← 事务上下文：正常 commit / 异常 rollback；不关连接
    conn.execute(...)

with 留言仓库() as 仓:  ← 连接上下文：进入返回仓，离开调用 仓.close()
    仓.搜索(...)
```

`sqlite3.Connection` 自带事务上下文协议，但**没有**实现「离开就关闭」；我们的 `留言仓库` 自己实现了 `__enter__` / `__exit__`，所以能做到「离开 with 自动关连接」。两者名字都叫 `with`，管的事不一样。

### 小练习（3 分钟）

在 `留言仓库` 里加一个方法 `按关键字计数(self, 关键字)`，返回 `SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE ? ESCAPE '\'` 的整数；然后分别传 `"退款"`（应得 8）、`"%"`（应得 0）、`"' OR '1'='1"`（应得 0）验证。

---

## 第 8 站（项目接入）：给第 32 课留言小助手接上 SQLite 历史记录（约 18 分钟）

### 这一步解决什么问题

第 32 课的小助手 `day32_assistant.handle(mid, text)` 每次处理一条消息返回一条记录 `rec`，批量跑完 19 条后整包写进 `助手记录.json`。这有两个硬伤：

1. **重跑一次，旧记录就被整包覆盖**——没有「第 1 次跑、第 2 次跑」的流水账；
2. **想按条件查（反馈且差评、含退款的历史、某工具用了几次）只能把 19 条全读进来写 for + if**。

这一站不动第 32 课的 `handle()` 一行代码（**行为一字不改**），只在它外面加一个 `历史仓库`：每处理一条就入账一条（UPSERT，消息编号做主键），每跑一批就往 `运行日志` 追加一行。这样既保留第 32 课的输出与评测逻辑，又让历史变得可查、可统计、可重跑。

生活里的类比：以前小助手每接待完一批客人，就把**整本登记簿撕掉重写**；现在换成一个**带编号的流水账本**：同一个客人（消息编号 M01）来第二次，只更新他那一行；每开门营业一次，就在「营业日志」上添一行「今天接待 19 位」。

### 新增或改动了什么

- 新增 `day39_history.py`：
  - `class 历史仓库`：`记一批(记录列表, 耗时列表, 批次说明)`、`总数`、`日志条数`、`按路由统计`、`按情感统计`、`工具次数`、`查一条`、`搜索`、`最近`、`运行日志`，以及 `__enter__` / `__exit__`。
  - 复用 `day39_store` 的 `连接 / 查多行 / 查一行 / 查一个值`，不重复造轮子。
  - 真调用第 32 课 `day32_assistant.handle()` 与 `day32_data.MESSAGES`，跑 2 批 × 19 条，逐条用 `time.perf_counter()` 计时。
  - 6 组历史查询 + 与 `助手记录.json` 逐项对账 + 写 `报告39.md` 与 `数据39.json`。
- 新 SQL 语法：
  - **UPSERT**：`INSERT INTO 助手历史 (...) VALUES (...) ON CONFLICT(消息编号) DO UPDATE SET 输入 = excluded.输入, ...`——`excluded` 指「这次本来要插入的那一行」，冲突时用它来更新旧行。
  - `REPLACE(工具, '查价格', '')` 配合 `LENGTH` 差值数某个工具出现几次：`(LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)`。
  - `datetime('now', 'localtime')` 在 UPSERT 时刷新写入时间。
- 新概念：**幂等**（同一批跑 1 次和跑 2 次，`助手历史` 都 19 行）与**流水账**（`运行日志` 跑 2 次就 2 行，不幂等）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_history.py —— 第 39 课·第 8 站（项目接入）：给第 32 课留言小助手接上 SQLite 历史记录

第 32 课的小助手每次跑完把 19 条记录整包写进 助手记录.json：重跑一次旧的就没了，也没法按条件查。
本脚本做的事：
    1. 定义 class 历史仓库：把「一条记录入账 / 一批记日志 / 按路由统计 / 按工具计数 / 搜历史」收进类里
    2. 真调用第 32 课 day32_assistant.handle() 跑 19 条消息，每条计时后写入 助手历史 表（UPSERT）
    3. 再跑第二遍：助手历史 仍 19 行（幂等），运行日志 2 行（追加）——JSON 做不到的两件事
    4. 6 组历史查询 + 与 助手记录.json 逐项对账
    5. 写 报告39.md 与 数据39.json

运行：python day39_history.py
"""
import json
import os
import sqlite3
import time

import day32_assistant as A
import day32_data as D
import day39_store as S

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")
REPORT = os.path.join(HERE, "报告39.md")
DATA_JSON = os.path.join(HERE, "数据39.json")

UPSERT = """
    INSERT INTO 助手历史
        (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))
    ON CONFLICT(消息编号) DO UPDATE SET
        输入 = excluded.输入, 路由 = excluded.路由, 意图 = excluded.意图, 情感 = excluded.情感,
        回复 = excluded.回复, 步骤数 = excluded.步骤数, 工具 = excluded.工具,
        耗时毫秒 = excluded.耗时毫秒, 写入时间 = datetime('now', 'localtime')
"""


class 历史仓库:
    """小助手历史账本：一条消息一行（主键=消息编号），每跑一批往运行日志追加一行。"""

    def __init__(self, db_path=DB):
        self.conn = S.连接(db_path)

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def 记一批(self, 记录列表, 耗时列表, 批次说明):
        """一批写入：19 条记录 UPSERT + 1 条运行日志，全在同一个事务里。"""
        with self.conn:
            for rec, ms in zip(记录列表, 耗时列表):
                d = rec.get("detail") or {}
                self.conn.execute(UPSERT, (
                    rec["id"], rec["input"], rec["route"], rec.get("intent") or "",
                    d.get("sentiment") or "", rec["reply"], int(d.get("n_steps") or 0),
                    ",".join(d.get("tools") or []), round(ms, 3)))
            self.conn.execute(
                "INSERT INTO 运行日志 (批次说明, 条数, 总耗时毫秒) VALUES (?, ?, ?)",
                (批次说明, len(记录列表), round(sum(耗时列表), 3)))

    def 总数(self):
        return S.查一个值(self.conn, "SELECT COUNT(*) FROM 助手历史")

    def 日志条数(self):
        return S.查一个值(self.conn, "SELECT COUNT(*) FROM 运行日志")

    def 按路由统计(self):
        return S.查多行(self.conn, """
            SELECT 路由, COUNT(*) AS 条数, ROUND(AVG(耗时毫秒), 3) AS 平均毫秒,
                   ROUND(MAX(耗时毫秒), 3) AS 最慢毫秒
            FROM 助手历史 GROUP BY 路由 ORDER BY 条数 DESC, 路由
        """)

    def 按情感统计(self):
        return S.查多行(self.conn, """
            SELECT 情感, COUNT(*) AS 条数 FROM 助手历史
            WHERE 路由 = 'feedback' GROUP BY 情感 ORDER BY 情感
        """)

    def 工具次数(self, 工具名):
        return S.查一个值(self.conn, """
            SELECT COALESCE(SUM((LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)), 0)
            FROM 助手历史
        """, (工具名, 工具名))

    def 查一条(self, 消息编号):
        return S.查一行(self.conn, "SELECT * FROM 助手历史 WHERE 消息编号 = ?", (消息编号,))

    def 搜索(self, 关键字, 路由=None, 上限=10):
        转义 = 关键字.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql = "SELECT 消息编号, 路由, 输入 FROM 助手历史 WHERE 输入 LIKE ? ESCAPE '\\'"
        参数 = ["%" + 转义 + "%"]
        if 路由 is not None:
            sql += " AND 路由 = ?"
            参数.append(路由)
        sql += " ORDER BY 消息编号 LIMIT ?"
        参数.append(上限)
        return S.查多行(self.conn, sql, 参数)

    def 最近(self, n=3):
        return S.查多行(self.conn, "SELECT 消息编号, 路由, 输入, 写入时间 FROM 助手历史 "
                                  "ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT ?", (n,))

    def 运行日志(self):
        return S.查多行(self.conn, "SELECT 运行号, 批次说明, 条数, 总耗时毫秒, 记录时间 "
                                  "FROM 运行日志 ORDER BY 运行号")


def 跑一批(仓库, 批次说明):
    """真调用第 32 课的 handle()，逐条计时并写入历史。"""
    recs, times = [], []
    for m in D.MESSAGES:
        t0 = time.perf_counter()
        rec = A.handle(m["id"], m["text"])
        ms = (time.perf_counter() - t0) * 1000
        recs.append(rec)
        times.append(ms)
    仓库.记一批(recs, times, 批次说明)
    return recs, times


def main():
    data = {}
    with 历史仓库() as 仓:
        print("=" * 64)
        print("1. 第 1 次批量：真调用 day32_assistant.handle() 19 条 → 入账")
        print("=" * 64)
        print("  入账前：助手历史 %d 行 ｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))
        recs1, times1 = 跑一批(仓, "第 1 次批量：第 32 课 19 条混合消息")
        print("  本批 19 条耗时 %.3f 毫秒（平均 %.3f 毫秒/条，最慢 %.3f 毫秒）" % (
            sum(times1), sum(times1) / len(times1), max(times1)))
        print("  入账后：助手历史 %d 行 ｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))

        print()
        print("=" * 64)
        print("2. 第 2 次批量：重跑同一批 19 条 → 历史不翻倍，日志多一行")
        print("=" * 64)
        recs2, times2 = 跑一批(仓, "第 2 次批量：重跑验证幂等（UPSERT）")
        print("  重跑后：助手历史 %d 行（仍是 19，不是 38）｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))
        print("  两批回复逐条一致？", all(a["reply"] == b["reply"] for a, b in zip(recs1, recs2)))

        print()
        print("=" * 64)
        print("3. 历史查询 1：按路由分组（GROUP BY）")
        print("=" * 64)
        q_route = 仓.按路由统计()
        for r in q_route:
            print("  %-8s | %2d 条 | 平均 %.3f 毫秒 | 最慢 %.3f 毫秒" % (
                r["路由"], r["条数"], r["平均毫秒"], r["最慢毫秒"]))

        print()
        print("=" * 64)
        print("4. 历史查询 2：反馈 8 条按情感分（WHERE + GROUP BY）")
        print("=" * 64)
        q_senti = 仓.按情感统计()
        for r in q_senti:
            print("  %s：%d 条" % (r["情感"], r["条数"]))

        print()
        print("=" * 64)
        print("5. 历史查询 3：每个工具被调用了几次（REPLACE 计数）")
        print("=" * 64)
        工具表 = {}
        for tool in ("查价格", "查库存", "算运费", "查订单"):
            工具表[tool] = 仓.工具次数(tool)
            print("  %s：%d 次" % (tool, 工具表[tool]))
        print("  合计 %d 次（与 JSON 里 8 条办事记录的 tools 总数对账）" % sum(工具表.values()))

        print()
        print("=" * 64)
        print("6. 历史查询 4：按编号查一条完整记录（参数化 ?）")
        print("=" * 64)
        one = 仓.查一条("M05")
        print("  M05 路由=%s ｜ 意图=%s ｜ 步骤=%d ｜ 工具=%s" % (
            one["路由"], one["意图"], one["步骤数"], one["工具"]))
        print("  输入：%s" % one["输入"])
        print("  回复：%s" % one["回复"])

        print()
        print("=" * 64)
        print("7. 历史查询 5：搜含「退款」的历史记录（LIKE 转义 + 参数化）")
        print("=" * 64)
        q_kw = 仓.搜索("退款")
        for r in q_kw:
            print("  %s | %s | %s" % (r["消息编号"], r["路由"], r["输入"]))
        print("  共 %d 条；搜 %r → %d 条" % (len(q_kw), "' OR '1'='1", len(仓.搜索("' OR '1'='1"))))

        print()
        print("=" * 64)
        print("8. 历史查询 6：最近 3 条（ORDER BY 写入时间 DESC）+ 运行日志")
        print("=" * 64)
        for r in 仓.最近(3):
            print("  %s | %s | %s | %s" % (r["消息编号"], r["路由"], r["输入"][:18], r["写入时间"]))
        print("  运行日志：")
        for r in 仓.运行日志():
            print("    #%d %s ｜ %d 条 ｜ %.3f 毫秒 ｜ %s" % (
                r["运行号"], r["批次说明"], r["条数"], r["总耗时毫秒"], r["记录时间"]))

        print()
        print("=" * 64)
        print("9. 与第 32 课 助手记录.json 对账")
        print("=" * 64)
        j = json.load(open(os.path.join(HERE, "助手记录.json"), encoding="utf-8"))
        jrecs = j["records"]
        j_route = {}
        for r in jrecs:
            j_route[r["route"]] = j_route.get(r["route"], 0) + 1
        s_route = {r["路由"]: r["条数"] for r in q_route}
        j_senti = {}
        for r in jrecs:
            if r["route"] == "feedback":
                s = r["detail"]["sentiment"]
                j_senti[s] = j_senti.get(s, 0) + 1
        s_senti = {r["情感"]: r["条数"] for r in q_senti}
        j_tools = sum(len(r["detail"].get("tools") or []) for r in jrecs)
        checks = [
            ("记录总数", len(jrecs), 仓.总数()),
            ("按路由分布", j_route, s_route),
            ("反馈情感分布", j_senti, s_senti),
            ("工具调用总数", j_tools, sum(工具表.values())),
        ]
        all_same = True
        for name, a, b in checks:
            same = (a == b)
            all_same = all_same and same
            print("  %s：JSON %s ｜ SQLite %s ｜ %s" % (name, a, b, "一致" if same else "不一致！"))
        print("  全部一致？", all_same)

        data = {
            "assistant_rows": 仓.总数(),
            "run_log_rows": 仓.日志条数(),
            "route_stats": q_route,
            "sentiment_stats": q_senti,
            "tool_counts": 工具表,
            "tools_total": sum(工具表.values()),
            "refund_search": [r["消息编号"] for r in q_kw],
            "json_vs_sqlite_all_same": all_same,
            "batch1_ms": round(sum(times1), 3),
            "batch2_ms": round(sum(times2), 3),
        }

    # ---------- 写 JSON ----------
    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------- 写报告 ----------
    md = []
    md.append("# 第 39 课实测报告：SQL 进阶与项目接入\n")
    md.append("- 数据库：`code/留言库39.db`（留言 40 / 标签说明 2 / 回复 10 / 助手历史 19 / 运行日志 2）")
    md.append("- 助手模块：第 32 课 `day32_assistant.handle()` 真调用 2 批 × 19 条")
    md.append("- 运行：`python day39_history.py`（本机 Python %s / SQLite %s）\n" % (
        ".".join(str(x) for x in __import__("sys").version_info[:3]), sqlite3.sqlite_version))
    md.append("## 一、历史查询结果\n")
    md.append("### 1. 按路由统计\n")
    md.append("| 路由 | 条数 | 平均耗时（毫秒） | 最慢（毫秒） |")
    md.append("|---|---|---|---|")
    for r in q_route:
        md.append("| %s | %d | %.3f | %.3f |" % (r["路由"], r["条数"], r["平均毫秒"], r["最慢毫秒"]))
    md.append("\n### 2. 反馈 8 条按情感\n")
    md.append("| 情感 | 条数 |")
    md.append("|---|---|")
    for r in q_senti:
        md.append("| %s | %d |" % (r["情感"], r["条数"]))
    md.append("\n### 3. 工具调用次数\n")
    md.append("| 工具 | 次数 |")
    md.append("|---|---|")
    for k, v in 工具表.items():
        md.append("| %s | %d |" % (k, v))
    md.append("\n## 二、JSON vs SQLite\n")
    md.append("| 项目 | 助手记录.json（第 32 课） | 助手历史表（第 39 课） |")
    md.append("|---|---|---|")
    md.append("| 存储方式 | 整包覆盖写 | 一条一行 UPSERT + 运行日志追加 |")
    md.append("| 重跑一批 | 旧记录被覆盖，只剩 19 条 | 历史仍 19 条，日志 +1 行 |")
    md.append("| 按条件查 | 全读进来写 for + if | 一句 SQL（GROUP BY / WHERE / LIKE） |")
    md.append("| 约束 | 无 | 主键 / NOT NULL / 索引 |")
    md.append("| 对账 | 路由 %s ｜ 情感 %s ｜ 工具 %d 次 | 一致：%s |" % (
        j_route, j_senti, j_tools, all_same))
    md.append("\n## 三、结论\n")
    md.append("- 历史表用消息编号做主键 + UPSERT：同一批重跑多少次都只有 19 行；运行日志单独追加，能看出跑过几批。")
    md.append("- 查询入口全部收在 `历史仓库` 类里：搜索用参数化 + LIKE 转义，注入串 `' OR '1'='1` 返回 0 条。")
    md.append("- 19 条小样本下 SQLite 文件（%.1f KB）比 JSON（%.1f KB）大，这是「固定页 + 索引」的启动成本；"
              "数据一多、查询一多，SQLite 的优势才拉开。" % (os.path.getsize(DB) / 1024, os.path.getsize(os.path.join(HERE, "助手记录.json")) / 1024))
    open(REPORT, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print()
    print("已写出：%s / %s" % (os.path.basename(REPORT), os.path.basename(DATA_JSON)))


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
1. 第 1 次批量：真调用 day32_assistant.handle() 19 条 → 入账
================================================================
  入账前：助手历史 19 行 ｜ 运行日志 0 行
  本批 19 条耗时 19.701 毫秒（平均 1.037 毫秒/条，最慢 14.007 毫秒）
  入账后：助手历史 19 行 ｜ 运行日志 1 行

================================================================
2. 第 2 次批量：重跑同一批 19 条 → 历史不翻倍，日志多一行
================================================================
  重跑后：助手历史 19 行（仍是 19，不是 38）｜ 运行日志 2 行
  两批回复逐条一致？ True

================================================================
3. 历史查询 1：按路由分组（GROUP BY）
================================================================
  feedback |  8 条 | 平均 0.514 毫秒 | 最慢 0.555 毫秒
  task     |  8 条 | 平均 0.066 毫秒 | 最慢 0.157 毫秒
  chat     |  2 条 | 平均 0.015 毫秒 | 最慢 0.018 毫秒
  clarify  |  1 条 | 平均 0.064 毫秒 | 最慢 0.064 毫秒

================================================================
4. 历史查询 2：反馈 8 条按情感分（WHERE + GROUP BY）
================================================================
  好评：4 条
  差评：4 条

================================================================
5. 历史查询 3：每个工具被调用了几次（REPLACE 计数）
================================================================
  查价格：8 次
  查库存：4 次
  算运费：5 次
  查订单：2 次
  合计 19 次（与 JSON 里 8 条办事记录的 tools 总数对账）

================================================================
6. 历史查询 4：按编号查一条完整记录（参数化 ?）
================================================================
  M05 路由=task ｜ 意图=order_and_freight ｜ 步骤=2 ｜ 工具=查订单,算运费
  输入：订单 A1024 到哪了？送到公司运费多少？
  回复：查订单(A1024)=订单 A1024 已 发货；算运费(公司)=公司 运费 五元

================================================================
7. 历史查询 5：搜含「退款」的历史记录（LIKE 转义 + 参数化）
================================================================
  M11 | feedback | 退款到账了吗？昨天申请的退款到现在没动静。
  共 1 条；搜 "' OR '1'='1" → 0 条

================================================================
8. 历史查询 6：最近 3 条（ORDER BY 写入时间 DESC）+ 运行日志
================================================================
  M19 | chat | 谢谢啦 | 2026-12-21 00:05:40
  M18 | chat | 你好，在吗？ | 2026-12-21 00:05:40
  M17 | feedback | 今天的蔬菜很新鲜，谢谢团长，下次还买 | 2026-12-21 00:05:40
  运行日志：
    #1 第 1 次批量：第 32 课 19 条混合消息 ｜ 19 条 ｜ 19.701 毫秒 ｜ 2026-12-21 00:05:40
    #2 第 2 次批量：重跑验证幂等（UPSERT） ｜ 19 条 ｜ 4.730 毫秒 ｜ 2026-12-21 00:05:40

================================================================
9. 与第 32 课 助手记录.json 对账
================================================================
  记录总数：JSON 19 ｜ SQLite 19 ｜ 一致
  按路由分布：JSON {'task': 8, 'clarify': 1, 'feedback': 8, 'chat': 2} ｜ SQLite {'feedback': 8, 'task': 8, 'chat': 2, 'clarify': 1} ｜ 一致
  反馈情感分布：JSON {'差评': 4, '好评': 4} ｜ SQLite {'好评': 4, '差评': 4} ｜ 一致
  工具调用总数：JSON 19 ｜ SQLite 19 ｜ 一致
  全部一致？ True

已写出：报告39.md / 数据39.json
```

### 验证点（看到这六行就算过）

- 第 1 批入账前：助手历史 19 行 / 运行日志 0 行；入账后：助手历史 19 行 / 运行日志 1 行。本批 19 条耗时约 19.7 毫秒（平均 1.037 毫秒/条，最慢 14.007 毫秒——第一次走反馈专线要初始化情感模型，所以 M10 最慢）。
- 第 2 批重跑后：助手历史 **仍 19 行**（不是 38）｜ 运行日志 **2 行**；两批回复逐条一致 True。
- 按路由：feedback 8 条（平均 0.514 毫秒）/ task 8 条（0.066）/ chat 2 条（0.015）/ clarify 1 条（0.064）。
- 反馈 8 条按情感：好评 4 / 差评 4。
- 工具次数：查价格 8 / 查库存 4 / 算运费 5 / 查订单 2，合计 19 次。
- 查 M05：task / order_and_freight / 2 步 / `查订单,算运费`；回复「查订单(A1024)=订单 A1024 已 发货；算运费(公司)=公司 运费 五元」。
- 搜「退款」命中 M11 一条；搜注入串 `"' OR '1'='1"` 返回 0 条。
- 最近 3 条：M19、M18、M17；运行日志 2 行（#1 与 #2，各 19 条）。
- 对账：记录总数 19 = 19；路由分布一致；情感分布一致；工具总数 19 = 19；`全部一致？ True`。

> 说明：耗时数字随机器和当次运行会变（本课输出是本机 2026-12-21 00:05 那次实跑）；结构性的数字（19 行、2 行、8/8/2/1、4/4、8/4/5/2、19 次）每次都一样，`day39_check.py` 只对结构性数字做断言，不对耗时做断言。

### 数据是怎么流的（一张图看懂）

```text
day32_data.MESSAGES（19 条输入）
        │
        ▼
day32_assistant.handle(mid, text)   ← 第 32 课原代码，一字不改
        │  返回 rec = {id, input, route, intent, detail:{sentiment, n_steps, tools,...}, reply}
        ▼
历史仓库.记一批(recs, times, 批次说明)
        │  with self.conn:  ← 一个事务里做完两件事
        ├── 19 次 UPSERT 助手历史（消息编号 冲突 → 更新；否则插入）
        └── 1 次 INSERT 运行日志（批次说明 / 条数 / 总耗时毫秒 / 时间）
        ▼
留言库39.db：助手历史 19 行（幂等） + 运行日志 n 行（追加）
        │
        ▼
历史仓库 的 6 个查询方法 → 按路由 / 按情感 / 按工具 / 查一条 / 搜关键字 / 最近 N 条
```

### 代码拆解（重点看 5 个地方）

| 地方 | 说明 |
|---|---|
| `UPSERT` 里 `ON CONFLICT(消息编号) DO UPDATE SET ...` | 冲突目标必须是主键或唯一索引；`excluded.列名` 代表「这次想插入但被冲突挡住的那一行」。效果：M01 第二次来，覆盖它的输入/路由/回复/耗时/写入时间，但不会多出一行 |
| `记一批` 用 `with self.conn:` 包住 19 条 UPSERT + 1 条日志 | 要么整批都成功，要么整批回滚；不会出现「历史更新了一半、日志没记」 |
| `历史仓库` 复用 `day39_store` 的函数 | 连接设置（Row、外键）只写一份；两个仓库共用同一套查/写工具 |
| `工具次数` 的 `REPLACE` 计数 | 工具列是逗号分隔的 `查价格,查库存,算运费`，没有拆成子表；用「原长度 − 删掉工具名后的长度」÷ 工具名长度 = 出现次数。19 次与 JSON 对账一致。数据再复杂就该拆一张「调用明细表」（第 38 课拆表思想） |
| 搜索用 `LIKE ? ESCAPE '\'` + 转义 | 与 `留言仓库.搜索` 同一套写法；注入串返回 0 条，M11 正常命中 |
| 对账用 `all_same` 汇总 4 项 | 迁移/接入旧系统时，「新旧两条路结果一致」是最重要的验收标准；第 32 课是 19/19 路由、8/8 办事、7/8 情感，本课只对「记录分布」对账，不改判定 |

### JSON 与 SQLite 并存：谁管什么

| 数据 | 存哪 | 为什么 |
|---|---|---|
| 小助手**当前这一批**的完整输出（含 detail 里的相似留言、主题堆等大字段） | 仍写 `助手记录.json`（第 32 课原逻辑不动） | 给别的程序读、给人看、当备份；一次写一份 |
| 小助手**历史流水**（每条消息一行 + 每批日志） | `留言库39.db` 的 `助手历史` / `运行日志` | 长期累积、按条件查、分组统计、重跑幂等 |
| 留言、回复、标签说明 | `留言库39.db` 的 3 张表 | 与第 38 课同一套数据，本课加了视图与仓库类 |

> 记住：**不是「有了 SQLite 就删掉 JSON」**。JSON 适合「整包交换、一次写一份」；SQLite 适合「长期累积、按条件查、多脚本共享」。各管各的，用对地方。

### 小练习（3 分钟）

打开 `code/报告39.md`，找到「JSON vs SQLite」那张表，用自己的话向别人解释「为什么历史表用消息编号做主键，而运行日志用自增主键」。（提示：历史表要「同一条消息只留一行」，日志要「每跑一次多一行」。）

---

## 第 9 站：手算 10 段——数学薄弱也能把账算明白（约 12 分钟）

### 这一步解决什么问题

SQL 算出来的数字，如果自己不会手算复核，就只能「它说多少我信多少」。这一站用 10 段小学算术把本课的关键数字全部手算一遍：数格子、百分比与百分点、组内占比与全表占比、累计占比、排名并列、扫描行次、三值逻辑、页数除法、幂等、小样本体积。代码用 `fractions.Fraction` 精确算，不靠浮点四舍五入的运气。

### 新增或改动了什么

- 新增 `day39_handcalc.py`：10 段，每段先写算式再给结果。
- `Fraction(分子, 分母)`：精确分数，`float(Fraction(4, 7)) * 100 = 57.14…`，打印时统一保留 1 位小数。
- 关键结论：
  - 2 × 2 = 4 格；三列 2 × 2 × 2 = 8 格，非零 6 格，空格率 25.0%。
  - 差评长留言退款提及率 4/7 = 57.1%；短留言 4/13 = 30.8%；相差 26.3 个百分点；相对 13/7 ≈ 1.86 倍。
  - 累计：前 1 条 8.1%、前 3 条 22.3%、前 8 条 49.9%（190 字，没过 190.5 门槛）、前 9 条 54.9%（209 字，跨过）。
  - 排名：差评 10 种不同字数 → DENSE_RANK 最大 10；最后 3 条并列 14 字，前面 17 条 → RANK 从 18 开始，最大 18；ROW_NUMBER 最大 20。
  - 扫描行次：40 × 40 = 1600 vs 40 + 40 = 80 → 20 倍（理论值，不是耗时）。
  - 三值逻辑：NOT IN 混 NULL 正确率 0/30 = 0.0%；NOT EXISTS 30/30 = 100.0%。
  - 页数：61440 ÷ 4096 = 15 页；建 3 视图新增 0 页（0.0%）。
  - 幂等：跑 1/2/3/10 批，历史恒 19 行、日志 1/2/3/10 行；不去重则 19/38/57/190 行；第 2 批少存 50.0%。
  - 体积：JSON 22181 ÷ 19 = 1167.4 字节/条；整库 61440 ÷ 73 行 = 841.6 字节/行；整库是 JSON 的 2.77 倍——小样本 SQLite 反而更大。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_handcalc.py —— 第 39 课·第 9 站：手算 10 段（用 Fraction 精确算，不靠计算器）

数学薄弱不用怕：本课只用 6 种小学算术 —— 乘法数格子、百分比、平均数、分数比较、累计求和、页数除法。
每段先写算式，再给结果；结果与 SQL 实测逐项一致。

运行：python day39_handcalc.py
"""
from fractions import Fraction


def pct(fr):
    """把分数变成保留 1 位小数的百分比字符串。"""
    return "%.1f%%" % (float(fr) * 100)


def main():
    print("=" * 64)
    print("第 1 段：乘法数格子——两个维度一起看有几格")
    print("=" * 64)
    print("  标签 2 种（好评/差评）× 长度档 2 种（长/短）= %d 格" % (2 * 2))
    print("  三列：标签 2 × 长度档 2 × 是否退款 2 = %d 格；实际非零 6 格 → 空格 2 格，空格率 2/8 = %s" % (
        2 * 2 * 2, pct(Fraction(2, 8))))
    print("  单看标签 2 行 + 单看长度档 2 行 = 4 行，但这是「各自汇总」，不是「交叉格子」：")
    print("    标签汇总：好评 20 / 差评 20；长度档汇总：长 9 / 短 31；交叉格子：18 / 2 / 13 / 7")
    print("  验算：18 + 2 + 13 + 7 = %d（= 40 条，一条不多一条不少）" % (18 + 2 + 13 + 7))

    print()
    print("=" * 64)
    print("第 2 段：百分比与百分点——差评里长留言更爱提退款吗")
    print("=" * 64)
    long_rate = Fraction(4, 7)
    short_rate = Fraction(4, 13)
    all_bad = Fraction(8, 20)
    print("  差评长留言（>=20 字）：4 / 7 = %s（%.2f%%）" % (long_rate, float(long_rate) * 100))
    print("  差评短留言（<20 字）：4 / 13 = %s（%.2f%%）" % (short_rate, float(short_rate) * 100))
    print("  差多少个百分点：57.1 - 30.8 = 26.3 个百分点（直接相减，叫「百分点」；精确值 26.37 个百分点）")
    print("  相对是几倍：(4/7) ÷ (4/13) = 13/7 = %.4f ≈ 1.86 倍（相除，叫「倍」）" % float(long_rate / short_rate))
    print("  全部差评退款率：8 / 20 = %s（%s）" % (all_bad, pct(all_bad)))
    print("  注意：长留言 7 条里 4 条提退款，短留言 13 条里 4 条提退款——条数一样，比例差 1.86 倍，")
    print("        因为分母不同（7 vs 13）。比比例一定要看分母。")

    print()
    print("=" * 64)
    print("第 3 段：组内占比 vs 全表占比")
    print("=" * 64)
    cells = [("好评-长", 2), ("好评-短", 18), ("差评-长", 7), ("差评-短", 13)]
    for name, n in cells:
        label = name.split("-")[0]
        label_total = 20
        print("  %s：%2d 条 ｜ 占本标签 %s（%d/20）｜ 占全表 %s（%d/40）" % (
            name, n, pct(Fraction(n, label_total)), n, pct(Fraction(n, 40)), n))
    print("  占全表合计：5.0%% + 45.0%% + 17.5%% + 32.5%% = %s" % pct(
        Fraction(2, 40) + Fraction(18, 40) + Fraction(7, 40) + Fraction(13, 40)))
    print("  占本标签合计：好评 10% + 90% = 100%；差评 35% + 65% = 100%")

    print()
    print("=" * 64)
    print("第 4 段：累计占比——一半的抱怨字数集中在几条里")
    print("=" * 64)
    total = 381
    lens = [31, 30, 24, 24, 21, 21, 20, 19, 19, 18, 18, 18, 16, 15, 15, 15, 15, 14, 14, 14]
    assert sum(lens) == total and len(lens) == 20
    cum = 0
    for i, x in enumerate(lens[:9], start=1):
        cum += x
        if i in (1, 3, 8, 9):
            print("  前 %d 条：累计 %3d 字 / 381 = %s（%.2f%%）" % (
                i, cum, pct(Fraction(cum, total)), cum / total * 100))
    print("  50%% 的门槛：381 × 50%% = %.1f 字；前 8 条累计 190 字（%s）没过线，第 9 条跨过 → 9 条" % (
        total * 0.5, pct(Fraction(190, total))))

    print()
    print("=" * 64)
    print("第 5 段：窗口排名——并列时 RANK / DENSE_RANK / ROW_NUMBER 各给几号")
    print("=" * 64)
    from collections import Counter
    cnt = Counter(lens)
    print("  差评字数分布（字:条数）：", dict(sorted(cnt.items(), reverse=True)))
    distinct = len(cnt)
    print("  不同字数有 %d 种 → DENSE_RANK 最大名次 = %d" % (distinct, distinct))
    print("  并列的 14 字有 3 条，排在最后：前面 17 条 → RANK 从第 18 名开始，3 条并列第 18 → RANK 最大 = 18")
    print("  验算前面 17 条：%d" % (len(lens) - cnt[14]))
    print("  ROW_NUMBER 不管并列：1..20，最大 = 20")
    print("  三条并列 24 字的例子：ROW_NUMBER 3、4 ｜ RANK 3、3 ｜ DENSE_RANK 3、3（下一条 21 字：RANK 5，DENSE 4）")

    print()
    print("=" * 64)
    print("第 6 段：相关子查询要算多少次（理论比较次数，不是耗时）")
    print("=" * 64)
    n = 40
    corr = n * n
    derived = n + n
    print("  相关子查询：外层 40 行，每行内层扫 40 行求均值 → 40 × 40 = %d 行次" % corr)
    print("  派生表：先 GROUP BY 扫 40 行算出 2 行均值，再 JOIN 扫 40 行 → 40 + 40 = %d 行次" % derived)
    print("  倍数：%d ÷ %d = %d 倍" % (corr, derived, corr // derived))
    print("  说明：这是「扫描行次」的理论值，不是毫秒实测；40 行太小，两者耗时都不到 0.1 毫秒，")
    print("        但数据涨到 10 万行时，100000² = 100 亿 vs 200000，差距会变成灾难。")

    print()
    print("=" * 64)
    print("第 7 段：三值逻辑——NOT IN 遇 NULL 吞掉多少行")
    print("=" * 64)
    print("  未回复留言正确数量：40 - 10 = 30 条")
    print("  NOT IN（名单 10 个编号 + 1 个 NULL）：返回 0 行，吞掉 30 条，正确率 0/30 = %s" % pct(Fraction(0, 30)))
    print("  NOT EXISTS：返回 30 行，正确率 30/30 = %s" % pct(Fraction(30, 30)))
    print("  单个值试算：'B' NOT IN ('A', NULL) = ('B'<>'A') AND ('B'<>NULL) = TRUE AND NULL = NULL")
    print("  WHERE 只留 TRUE → NULL 被丢；TRUE 的 1 个值（'A'）也被 <>'A' 否掉 → 整句 0 行")

    print()
    print("=" * 64)
    print("第 8 段：视图占多少空间——页数除法")
    print("=" * 64)
    size = 61440
    page = 4096
    print("  建视图前后库大小都是 %d 字节 → 差 0 字节" % size)
    print("  %d ÷ %d = %d 页（每页 4096 字节）" % (size, page, size // page))
    print("  3 个视图只往目录 sqlite_master 写 3 行 SQL 文本（约 300 字节），原页还有空位 → 新增 0 页，占 0.0%")
    print("  对比：如果视图复制 40 行数据，按每行约 60 字节算 → 40 × 60 = %d 字节，约 0.6 页" % (40 * 60))

    print()
    print("=" * 64)
    print("第 9 段：幂等——UPSERT 跑 n 批后历史表几行")
    print("=" * 64)
    for batches in (1, 2, 3, 10):
        print("  跑 %2d 批：助手历史 %d 行（主键去重）｜ 运行日志 %d 行（追加）｜ 若普通 INSERT 且不去重：%d 行" % (
            batches, 19, batches, 19 * batches))
    print("  第 2 批对比：UPSERT 19 行 vs 不去重 38 行，少存 19 行 = 50.0%")
    print("  幂等 = 同一操作做 1 次和做 n 次，结果一样（19 = 19）；日志不幂等，它是「流水账」，必须每次 +1。")

    print()
    print("=" * 64)
    print("第 10 段：小样本下 SQLite 比 JSON 大——除法与直觉")
    print("=" * 64)
    json_size = 22181
    db_size = 61440
    print("  助手记录.json：%d 字节 ÷ 19 条 = %.1f 字节/条" % (json_size, json_size / 19))
    print("  留言库39.db：%d 字节（含 40 留言 + 2 标签说明 + 10 回复 + 19 历史 + 2 日志 + 3 索引 + 2 视图）" % db_size)
    print("  整库 ÷ 73 行数据 = %.1f 字节/行（索引与页头也摊在里面）" % (db_size / 73))
    print("  整库是 JSON 的 %.2f 倍（61440 ÷ 22181）——小样本下 SQLite 反而更占地方。" % (db_size / json_size))
    print("  为什么还选它：页是固定的 4096 字节，数据从 19 条涨到 19000 条，库大约线性涨；")
    print("  而 JSON 每次查询都要整包读进内存、每次写入都要整包重写。小数据比体积，大数据比「查得快、改不乱」。")


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
第 1 段：乘法数格子——两个维度一起看有几格
================================================================
  标签 2 种（好评/差评）× 长度档 2 种（长/短）= 4 格
  三列：标签 2 × 长度档 2 × 是否退款 2 = 8 格；实际非零 6 格 → 空格 2 格，空格率 2/8 = 25.0%
  单看标签 2 行 + 单看长度档 2 行 = 4 行，但这是「各自汇总」，不是「交叉格子」：
    标签汇总：好评 20 / 差评 20；长度档汇总：长 9 / 短 31；交叉格子：18 / 2 / 13 / 7
  验算：18 + 2 + 13 + 7 = 40（= 40 条，一条不多一条不少）

================================================================
第 2 段：百分比与百分点——差评里长留言更爱提退款吗
================================================================
  差评长留言（>=20 字）：4 / 7 = 4/7（57.14%）
  差评短留言（<20 字）：4 / 13 = 4/13（30.77%）
  差多少个百分点：57.1 - 30.8 = 26.3 个百分点（直接相减，叫「百分点」；精确值 26.37 个百分点）
  相对是几倍：(4/7) ÷ (4/13) = 13/7 = 1.8571 ≈ 1.86 倍（相除，叫「倍」）
  全部差评退款率：8 / 20 = 2/5（40.0%）
  注意：长留言 7 条里 4 条提退款，短留言 13 条里 4 条提退款——条数一样，比例差 1.86 倍，
        因为分母不同（7 vs 13）。比比例一定要看分母。

================================================================
第 3 段：组内占比 vs 全表占比
================================================================
  好评-长： 2 条 ｜ 占本标签 10.0%（2/20）｜ 占全表 5.0%（2/40）
  好评-短：18 条 ｜ 占本标签 90.0%（18/20）｜ 占全表 45.0%（18/40）
  差评-长： 7 条 ｜ 占本标签 35.0%（7/20）｜ 占全表 17.5%（7/40）
  差评-短：13 条 ｜ 占本标签 65.0%（13/20）｜ 占全表 32.5%（13/40）
  占全表合计：5.0% + 45.0% + 17.5% + 32.5% = 100.0%
  占本标签合计：好评 10% + 90% = 100%；差评 35% + 65% = 100%

================================================================
第 4 段：累计占比——一半的抱怨字数集中在几条里
================================================================
  前 1 条：累计  31 字 / 381 = 8.1%（8.14%）
  前 3 条：累计  85 字 / 381 = 22.3%（22.31%）
  前 8 条：累计 190 字 / 381 = 49.9%（49.87%）
  前 9 条：累计 209 字 / 381 = 54.9%（54.86%）
  50% 的门槛：381 × 50% = 190.5 字；前 8 条累计 190 字（49.9%）没过线，第 9 条跨过 → 9 条

================================================================
第 5 段：窗口排名——并列时 RANK / DENSE_RANK / ROW_NUMBER 各给几号
================================================================
  差评字数分布（字:条数）： {31: 1, 30: 1, 24: 2, 21: 2, 20: 1, 19: 2, 18: 3, 16: 1, 15: 4, 14: 3}
  不同字数有 10 种 → DENSE_RANK 最大名次 = 10
  并列的 14 字有 3 条，排在最后：前面 17 条 → RANK 从第 18 名开始，3 条并列第 18 → RANK 最大 = 18
  验算前面 17 条：17
  ROW_NUMBER 不管并列：1..20，最大 = 20
  三条并列 24 字的例子：ROW_NUMBER 3、4 ｜ RANK 3、3 ｜ DENSE_RANK 3、3（下一条 21 字：RANK 5，DENSE 4）

================================================================
第 6 段：相关子查询要算多少次（理论比较次数，不是耗时）
================================================================
  相关子查询：外层 40 行，每行内层扫 40 行求均值 → 40 × 40 = 1600 行次
  派生表：先 GROUP BY 扫 40 行算出 2 行均值，再 JOIN 扫 40 行 → 40 + 40 = 80 行次
  倍数：1600 ÷ 80 = 20 倍
  说明：这是「扫描行次」的理论值，不是毫秒实测；40 行太小，两者耗时都不到 0.1 毫秒，
        但数据涨到 10 万行时，100000² = 100 亿 vs 200000，差距会变成灾难。

================================================================
第 7 段：三值逻辑——NOT IN 遇 NULL 吞掉多少行
================================================================
  未回复留言正确数量：40 - 10 = 30 条
  NOT IN（名单 10 个编号 + 1 个 NULL）：返回 0 行，吞掉 30 条，正确率 0/30 = 0.0%
  NOT EXISTS：返回 30 行，正确率 30/30 = 100.0%
  单个值试算：'B' NOT IN ('A', NULL) = ('B'<>'A') AND ('B'<>NULL) = TRUE AND NULL = NULL
  WHERE 只留 TRUE → NULL 被丢；TRUE 的 1 个值（'A'）也被 <>'A' 否掉 → 整句 0 行

================================================================
第 8 段：视图占多少空间——页数除法
================================================================
  建视图前后库大小都是 61440 字节 → 差 0 字节
  61440 ÷ 4096 = 15 页（每页 4096 字节）
  3 个视图只往目录 sqlite_master 写 3 行 SQL 文本（约 300 字节），原页还有空位 → 新增 0 页，占 0.0%
  对比：如果视图复制 40 行数据，按每行约 60 字节算 → 40 × 60 = 2400 字节，约 0.6 页

================================================================
第 9 段：幂等——UPSERT 跑 n 批后历史表几行
================================================================
  跑  1 批：助手历史 19 行（主键去重）｜ 运行日志 1 行（追加）｜ 若普通 INSERT 且不去重：19 行
  跑  2 批：助手历史 19 行（主键去重）｜ 运行日志 2 行（追加）｜ 若普通 INSERT 且不去重：38 行
  跑  3 批：助手历史 19 行（主键去重）｜ 运行日志 3 行（追加）｜ 若普通 INSERT 且不去重：57 行
  跑 10 批：助手历史 19 行（主键去重）｜ 运行日志 10 行（追加）｜ 若普通 INSERT 且不去重：190 行
  第 2 批对比：UPSERT 19 行 vs 不去重 38 行，少存 19 行 = 50.0%
  幂等 = 同一操作做 1 次和做 n 次，结果一样（19 = 19）；日志不幂等，它是「流水账」，必须每次 +1。

================================================================
第 10 段：小样本下 SQLite 比 JSON 大——除法与直觉
================================================================
  助手记录.json：22181 字节 ÷ 19 条 = 1167.4 字节/条
  留言库39.db：61440 字节（含 40 留言 + 2 标签说明 + 10 回复 + 19 历史 + 2 日志 + 3 索引 + 2 视图）
  整库 ÷ 73 行数据 = 841.6 字节/行（索引与页头也摊在里面）
  整库是 JSON 的 2.77 倍（61440 ÷ 22181）——小样本下 SQLite 反而更占地方。
  为什么还选它：页是固定的 4096 字节，数据从 19 条涨到 19000 条，库大约线性涨；
  而 JSON 每次查询都要整包读进内存、每次写入都要整包重写。小数据比体积，大数据比「查得快、改不乱」。
```

### 逐段讲解（数学点 + 易错点）

| 段 | 数学点 | 算式 | 易错点 |
|---|---|---|---|
| 1 数格子 | 乘法原理 | 2×2=4；2×2×2=8；空格率 2/8=25.0% | 把「单看标签 2 行 + 单看长度档 2 行 = 4 行」误当成交叉 4 格——数字碰巧都是 4，含义完全不同 |
| 2 百分比 | 百分比 / 百分点 / 倍数 | 4/7=57.1%；4/13=30.8%；差 26.3 个百分点；13/7≈1.86 倍 | 把「百分点」说成「百分之」；比比例不看分母（7 vs 13 条数一样，比例差 1.86 倍） |
| 3 占比 | 组内占比 vs 全表占比 | 2/20=10% 但 2/40=5%；四格占全表 5+45+17.5+32.5=100% | 分母搞混：说「好评长留言占 5%」时，要想清楚是占好评（10%）还是占全表（5%） |
| 4 累计 | 累计求和 + 门槛 | 381×50%=190.5；前 8 条 190（49.9%）没过，第 9 条 209（54.9%）过 | 用四舍五入后的 49.9% 判断「过没过 50%」——必须用原始数字 190 < 190.5 判断 |
| 5 排名并列 | 三种名次的定义 | 并列 24 两条占 3、4 位；21 字从第 5 位开始（RANK 5 / DENSE 4） | 以为 RANK 和 DENSE_RANK 一样；ROW_NUMBER 不加第二排序键导致每次结果不同 |
| 6 扫描行次 | 乘法 vs 加法 | 40×40=1600；40+40=80；1600÷80=20 | 把「行次」说成「毫秒」；本课 40 行太小，实测耗时都 <0.1 毫秒，不能拿理论值冒充实测 |
| 7 三值逻辑 | TRUE / FALSE / NULL | `'B'<>NULL` 是 NULL；TRUE AND NULL = NULL；WHERE 丢 NULL | 以为 `NOT IN` 就是「不在名单里」；名单有 NULL 时它变成「什么都不敢确定」 |
| 8 页数 | 除法与页分配 | 61440÷4096=15 页；新增 0 页 | 以为视图存了 40 行副本；其实只往目录写了几百字节 SQL 文本，原来那页还有空位 |
| 9 幂等 | 函数 y=19（常数） vs y=n | 历史恒 19；日志 = 批数；不去重 19×批数 | 把「日志」也做成幂等（那就看不到跑过几批了）；把「历史」做成追加（那就 38、57 行重复了） |
| 10 体积 | 除法与直觉 | 22181÷19=1167.4；61440÷73=841.6；61440÷22181=2.77 倍 | 以为「数据库一定更省空间」；小样本下页头、索引、空闲页摊下来反而更大，优势在「查得快、改不乱、能约束」 |

### 三个最值得背下来的算式

```text
百分比 = 分子 ÷ 分母 × 100（保留 1 位小数）
百分点 = 两个百分比直接相减；倍数 = 两个百分比相除
占比分母要看清：占本标签（÷20）还是占全表（÷40）
```

### 小练习（2 分钟）

不看输出，自己用纸算：差评 20 条里长留言 7 条占差评的百分之几？（7 ÷ 20 = 35.0%）长留言里提及退款的 4 条占长留言的百分之几？（4 ÷ 7 = 57.1%）这两个百分比的分母分别是多少？（20 和 7）

---

## 第 10 站：18 个坑——每个都现场复现真实报错（约 10 分钟）

### 这一步解决什么问题

SQL 进阶的坑有两类：**一类会报错**（看报错原文就能定位），**一类不报错但结果错**（更危险：GROUP BY 缺列、标量子查询返回多行、NOT IN 遇 NULL、外键没开、LIKE 通配符没转义）。这一站把 18 个坑在副本 `报错39.db` 上逐个复现，让你亲眼看到「报错长什么样」或「不报错时错在哪」。

### 新增或改动了什么

- 新增 `day39_errors.py`：18 个坑，每个用 `show(编号, 标题, 函数)` 包住，成功就打印结果、抛异常就打印「异常类型: 原文」。
- 先 `shutil.copyfile(留言库39.db, 报错39.db)`：所有破坏性实验都在副本上做，主库不受影响。
- 每个坑后面跟一行「改法」，把「看到报错 → 知道怎么改」连起来。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_errors.py —— 第 39 课·第 10 站：16 个高频坑，每个都现场复现真实报错

原则：不背「要注意什么」，而是亲眼看到报错长什么样、为什么、怎么改。
全部在副本 报错39.db 上做，不污染 留言库39.db。

运行：python day39_errors.py
"""
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "报错39.db")


def show(no, title, fn):
    print("-" * 64)
    print("坑 %02d：%s" % (no, title))
    try:
        r = fn()
        print("  → 没报错，结果：%s" % (r,))
    except Exception as e:
        print("  → %s: %s" % (type(e).__name__, e))


def main():
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # 01 GROUP BY 缺列：不报错但答案没有意义
    def p01():
        rows = cur.execute("""
            SELECT 标签, CASE WHEN LENGTH(留言) >= 20 THEN '长' ELSE '短' END AS 长度档,
                   COUNT(*) AS 条数
            FROM 留言 GROUP BY 标签 ORDER BY 标签
        """).fetchall()
        return [(r["标签"], r["长度档"], r["条数"]) for r in rows]
    show(1, "GROUP BY 缺列（SQLite 不报错，随便挑一行的值，答案误导）", p01)
    print("  改法：SELECT 里的非聚合列必须全部写进 GROUP BY → GROUP BY 标签, 长度档")

    # 02 WHERE 里用聚合函数
    def p02():
        return cur.execute("SELECT 标签, COUNT(*) FROM 留言 WHERE COUNT(*) > 5 GROUP BY 标签").fetchall()
    show(2, "WHERE 里写聚合函数 COUNT(*)（WHERE 比 GROUP BY 先执行）", p02)
    print("  改法：筛组用 HAVING COUNT(*) > 5（HAVING 在分组之后执行）")

    # 03 WHERE 里引用 SELECT 的别名
    def p03():
        return cur.execute("SELECT 标签, COUNT(*) AS 条数 FROM 留言 WHERE 条数 > 5 GROUP BY 标签").fetchall()
    show(3, "WHERE 里用 SELECT 的别名「条数」", p03)
    print("  改法：别名在 SELECT 阶段才产生，WHERE 看不到；把条件写进 HAVING（SQLite 支持 HAVING 用别名）")

    # 04 HAVING 用别名：可以
    def p04():
        rows = cur.execute("SELECT 标签, COUNT(*) AS 条数 FROM 留言 GROUP BY 标签 HAVING 条数 >= 20 ORDER BY 标签").fetchall()
        return [(r["标签"], r["条数"]) for r in rows]
    show(4, "对照：HAVING 用别名「条数」——可以", p04)

    # 05 标量子查询返回多行：不报错，静默取第一行
    def p05():
        r = cur.execute("""
            SELECT 编号, 标签, (SELECT 留言 FROM 留言 WHERE 标签 = '差评') AS 随便一条
            FROM 留言 WHERE 编号 = '003'
        """).fetchone()
        return (r["编号"], r["标签"], r["随便一条"][:20])
    show(5, "标量子查询返回多行（不报错，静默拿第一行，还不是 003 自己的）", p05)
    print("  改法：标量子查询必须保证只返回 1 行（加 LIMIT 1 或聚合 COUNT/MAX）")

    # 06 NOT IN 名单里混进 NULL
    def p06():
        return cur.execute("""
            SELECT COUNT(*) FROM 留言
            WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)
        """).fetchone()[0]
    show(6, "NOT IN 的子查询结果里混进 NULL（整句 0 行）", p06)
    print("  改法：改用 NOT EXISTS，或在子查询里加 WHERE 留言编号 IS NOT NULL")

    # 07 窗口函数写在 WHERE 里（别名）
    def p07():
        return cur.execute("""
            SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC) AS rn
            FROM 留言 WHERE rn <= 3
        """).fetchall()
    show(7, "窗口函数别名写在 WHERE 里", p07)
    print("  改法：套一层子查询 SELECT * FROM (…) WHERE rn <= 3")

    # 08 窗口函数写在 WHERE 里（直接写函数）
    def p08():
        return cur.execute("""
            SELECT 编号 FROM 留言
            WHERE ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC) <= 3
        """).fetchall()
    show(8, "窗口函数直接写在 WHERE 里", p08)

    # 09 窗口函数漏写 OVER
    def p09():
        return cur.execute("SELECT 编号, ROW_NUMBER() FROM 留言 LIMIT 3").fetchall()
    show(9, "用了 ROW_NUMBER() 却漏写 OVER (…)", p09)

    # 10 视图重复建
    def p10():
        return cur.execute("CREATE VIEW v_留言概览 AS SELECT 1").fetchall()
    show(10, "重复建同名视图（报错原文说的是 view … already exists）", p10)
    print("  改法：CREATE VIEW IF NOT EXISTS …，或先 DROP VIEW IF EXISTS")

    # 11 改聚合视图
    def p11():
        return cur.execute("UPDATE v_标签统计 SET 条数 = 1").fetchall()
    show(11, "UPDATE 一个带 GROUP BY 的视图", p11)
    print("  改法：视图只是保存的 SELECT，聚合视图只读；要改就改基表 留言")

    # 12 查不存在的视图
    def p12():
        return cur.execute("SELECT * FROM v_不存在").fetchall()
    show(12, "查一个不存在的视图（SQLite 报 no such table，不是 no such view）", p12)

    # 13 视图的底层表被删
    def p13():
        m = sqlite3.connect(":memory:")
        m.execute("CREATE TABLE t (x INTEGER)")
        m.execute("CREATE VIEW v AS SELECT x FROM t")
        m.execute("DROP TABLE t")
        return m.execute("SELECT * FROM v").fetchall()
    show(13, "底层表被 DROP 后再查视图", p13)
    print("  改法：视图依赖基表；删表前先 DROP VIEW，或改名重建")

    # 14 外键检查没打开：孤儿回复居然能插进去
    def p14():
        c2 = sqlite3.connect(DB)          # 故意不写 PRAGMA foreign_keys = ON
        cur2 = c2.cursor()
        cur2.execute("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES ('999', '团长', '孤儿回复')")
        c2.commit()
        n = cur2.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
        cur2.execute("DELETE FROM 回复 WHERE 留言编号 = '999'")
        c2.commit()
        c2.close()
        return "外键关着时插入成功，回复数变成 %d（已删掉复原）" % n
    show(14, "外键检查没打开：给不存在的留言 999 加回复居然成功", p14)
    print("  改法：每次连接后立刻 conn.execute('PRAGMA foreign_keys = ON')（SQLite 默认是关的！）")

    # 15 LIKE 通配符没转义
    def p15():
        return cur.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE ?", ("%" + "%" + "%",)).fetchone()[0]
    show(15, "用户输入的关键字是 %，直接拼进 LIKE 变成「匹配全部」", p15)
    print("  改法：先转义 \\ % _ 三个字符，再写 LIKE ? ESCAPE '\\' → 返回 0 条")

    # 16 参数个数对不上
    def p16():
        return cur.execute("SELECT * FROM 留言 WHERE 编号 = ? AND 标签 = ?", ("001",)).fetchall()
    show(16, "SQL 里 2 个 ?，只给了 1 个参数", p16)

    # 17 Row 按不存在的列名取值
    def p17():
        r = cur.execute("SELECT 编号, 标签 FROM 留言 WHERE 编号 = '001'").fetchone()
        return r["字数"]
    show(17, "sqlite3.Row 取一个 SELECT 里没有的列名", p17)

    # 18 类没实例化就调实例方法
    def p18():
        class 仓库:
            def 条数(self):
                return 40
        return 仓库.条数()
    show(18, "类没实例化就调实例方法（忘了 () 建对象）", p18)
    print("  改法：先 仓 = 仓库() 再 仓.条数()；或者用 with 仓库() as 仓:")

    conn.close()
    print("-" * 64)
    print("18 个坑复现完毕（全部在副本 报错39.db 上做，主库 留言库39.db 未受影响）")


if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
----------------------------------------------------------------
坑 01：GROUP BY 缺列（SQLite 不报错，随便挑一行的值，答案误导）
  → 没报错，结果：[('好评', '短', 20), ('差评', '长', 20)]
  改法：SELECT 里的非聚合列必须全部写进 GROUP BY → GROUP BY 标签, 长度档
----------------------------------------------------------------
坑 02：WHERE 里写聚合函数 COUNT(*)（WHERE 比 GROUP BY 先执行）
  → OperationalError: misuse of aggregate: COUNT()
  改法：筛组用 HAVING COUNT(*) > 5（HAVING 在分组之后执行）
----------------------------------------------------------------
坑 03：WHERE 里用 SELECT 的别名「条数」
  → OperationalError: misuse of aggregate: COUNT()
  改法：别名在 SELECT 阶段才产生，WHERE 看不到；把条件写进 HAVING（SQLite 支持 HAVING 用别名）
----------------------------------------------------------------
坑 04：对照：HAVING 用别名「条数」——可以
  → 没报错，结果：[('好评', 20), ('差评', 20)]
----------------------------------------------------------------
坑 05：标量子查询返回多行（不报错，静默拿第一行，还不是 003 自己的）
  → 没报错，结果：('003', '好评', '团长你好！！我订的苹果什么时候到？自提点')
  改法：标量子查询必须保证只返回 1 行（加 LIMIT 1 或聚合 COUNT/MAX）
----------------------------------------------------------------
坑 06：NOT IN 的子查询结果里混进 NULL（整句 0 行）
  → 没报错，结果：0
  改法：改用 NOT EXISTS，或在子查询里加 WHERE 留言编号 IS NOT NULL
----------------------------------------------------------------
坑 07：窗口函数别名写在 WHERE 里
  → OperationalError: misuse of aliased window function rn
  改法：套一层子查询 SELECT * FROM (…) WHERE rn <= 3
----------------------------------------------------------------
坑 08：窗口函数直接写在 WHERE 里
  → OperationalError: misuse of window function ROW_NUMBER()
----------------------------------------------------------------
坑 09：用了 ROW_NUMBER() 却漏写 OVER (…)
  → OperationalError: misuse of window function ROW_NUMBER()
----------------------------------------------------------------
坑 10：重复建同名视图（报错原文说的是 view … already exists）
  → OperationalError: view v_留言概览 already exists
  改法：CREATE VIEW IF NOT EXISTS …，或先 DROP VIEW IF EXISTS
----------------------------------------------------------------
坑 11：UPDATE 一个带 GROUP BY 的视图
  → OperationalError: cannot modify v_标签统计 because it is a view
  改法：视图只是保存的 SELECT，聚合视图只读；要改就改基表 留言
----------------------------------------------------------------
坑 12：查一个不存在的视图（SQLite 报 no such table，不是 no such view）
  → OperationalError: no such table: v_不存在
----------------------------------------------------------------
坑 13：底层表被 DROP 后再查视图
  → OperationalError: no such table: main.t
  改法：视图依赖基表；删表前先 DROP VIEW，或改名重建
----------------------------------------------------------------
坑 14：外键检查没打开：给不存在的留言 999 加回复居然成功
  → 没报错，结果：外键关着时插入成功，回复数变成 11（已删掉复原）
  改法：每次连接后立刻 conn.execute('PRAGMA foreign_keys = ON')（SQLite 默认是关的！）
----------------------------------------------------------------
坑 15：用户输入的关键字是 %，直接拼进 LIKE 变成「匹配全部」
  → 没报错，结果：40
  改法：先转义 \ % _ 三个字符，再写 LIKE ? ESCAPE '\' → 返回 0 条
----------------------------------------------------------------
坑 16：SQL 里 2 个 ?，只给了 1 个参数
  → ProgrammingError: Incorrect number of bindings supplied. The current statement uses 2, and there are 1 supplied.
----------------------------------------------------------------
坑 17：sqlite3.Row 取一个 SELECT 里没有的列名
  → IndexError: No item with that key
----------------------------------------------------------------
坑 18：类没实例化就调实例方法（忘了 () 建对象）
  → TypeError: main.<locals>.p18.<locals>.仓库.条数() missing 1 required positional argument: 'self'
  改法：先 仓 = 仓库() 再 仓.条数()；或者用 with 仓库() as 仓:
----------------------------------------------------------------
18 个坑复现完毕（全部在副本 报错39.db 上做，主库 留言库39.db 未受影响）
```

### 18 个坑速查表（类型 / 原文 / 改法）

| # | 坑 | 结果类型 | 真实原文（摘要） | 改法 |
|---|---|---|---|---|
| 01 | GROUP BY 缺列 | **不报错** | 返回 `[('好评','短',20), ('差评','长',20)]`——长度档是随便挑的一行 | SELECT 里非聚合列全部写进 GROUP BY |
| 02 | WHERE 里用聚合函数 | OperationalError | `misuse of aggregate: COUNT()` | 筛组用 HAVING |
| 03 | WHERE 里用 SELECT 别名 | OperationalError | `misuse of aggregate: COUNT()` | 别名在 SELECT 阶段才产生；条件放 HAVING |
| 04 | HAVING 用别名（对照） | 正常 | `[('好评', 20), ('差评', 20)]` | SQLite 允许 HAVING 用别名 |
| 05 | 标量子查询返回多行 | **不报错** | 查 003 却静默拿到 001 的留言（子查询第一行） | 标量子查询必须只返回 1 行（LIMIT 1 或聚合） |
| 06 | NOT IN 名单混 NULL | **不报错** | 返回 0（应 30） | 改用 NOT EXISTS，或子查询加 IS NOT NULL |
| 07 | 窗口别名写 WHERE | OperationalError | `misuse of aliased window function rn` | 套一层子查询再筛 |
| 08 | 窗口函数直接写 WHERE | OperationalError | `misuse of window function ROW_NUMBER()` | 同上 |
| 09 | 窗口函数漏 OVER | OperationalError | `misuse of window function ROW_NUMBER()` | 补 `OVER (ORDER BY ...)` |
| 10 | 重复建同名视图 | OperationalError | `view v_留言概览 already exists` | `CREATE VIEW IF NOT EXISTS` 或先 `DROP VIEW IF EXISTS` |
| 11 | 改聚合视图 | OperationalError | `cannot modify v_标签统计 because it is a view` | 视图只读，改基表 |
| 12 | 查不存在的视图 | OperationalError | `no such table: v_不存在` | 注意 SQLite 说的是 table；检查视图名/是否已 DROP |
| 13 | 视图底层表被删 | OperationalError | `no such table: main.t` | 删表前先 DROP VIEW |
| 14 | 外键没打开 | **不报错** | 给不存在的留言 999 加回复成功，回复数变 11 | 每次连接后 `PRAGMA foreign_keys = ON`（默认关） |
| 15 | LIKE 通配符没转义 | **不报错** | 搜 `%` 返回 40 条（全表） | 转义 `\ % _` + `LIKE ? ESCAPE '\'` → 0 条 |
| 16 | 参数个数对不上 | ProgrammingError | `Incorrect number of bindings supplied. The current statement uses 2, and there are 1 supplied.` | 数清 `?` 个数，元组长度对上；单参数写 `(x,)` |
| 17 | Row 取不存在的列 | IndexError | `No item with that key` | 检查 SELECT 里有没有这一列（或拼写） |
| 18 | 类没实例化就调方法 | TypeError | `…仓库.条数() missing 1 required positional argument: 'self'` | 先 `仓 = 仓库()` 再调；或用 `with 仓库() as 仓:` |

### 按「会不会报错」分成两堆看

| 会报错（9 个） | 不报错但结果错（5 个） |
|---|---|
| 02 WHERE 用聚合、03 WHERE 用别名、07/08/09 窗口函数位置、10 重复建视图、11 改聚合视图、12/13 视图不存在/底层表没了、16 参数个数、17 Row 列名、18 类没实例化 | **01 GROUP BY 缺列**、**05 标量多行取首行**、**06 NOT IN 遇 NULL**、**14 外键没开**、**15 LIKE 通配符没转义** |

> 第 4 个（HAVING 用别名）是「对照实验」，不算坑。真正要命的是右边这 5 个：脚本不崩、数字照出，但答案是错的。**防它们的办法不是背，而是「对账」**——拿另一条路（纯 Python 基线、手算、总数校验）去比，对不上就抓出来。

### 报错排查三步法（遇到红字先做这三步）

1. **看异常类型**：`OperationalError`（SQL 写法/对象不存在/约束触发）｜ `IntegrityError`（UNIQUE / NOT NULL / CHECK / FOREIGN KEY 约束）｜ `ProgrammingError`（参数个数、连接已关、表结构不对）｜ `IndexError` / `TypeError`（Python 侧取值、调用错）。
2. **读报错点名的东西**：点名的表名（`no such table: v_不存在`）、列名（`no such column`）、约束名（`FOREIGN KEY constraint failed`）、参数个数（`uses 2, and there are 1 supplied`）、函数名（`misuse of aggregate: COUNT()`）。
3. **查「不报错但结果不对」三类**：忘 commit / 忘开外键 / 忘转义通配符；GROUP BY 是否漏列；`NOT IN` 名单是否有 NULL；标量子查询是否可能多行。用「总数 = 各格之和」「与基线对账」「手算」三把尺子量。

### 小练习（3 分钟）

把坑 01 的 SQL 改成正确的 `GROUP BY 标签, 长度档`，跑一遍应该得到 4 行（18/2/13/7）；再把坑 06 的 `NOT IN` 改成 `NOT EXISTS`，确认返回 30。

---

## 第 11 站：全课自检 + 今日作业（约 6 分钟）

### 这一步解决什么问题

代码跑出数字不等于数字对。这一站用 `day39_check.py` 的 84 条断言把全课 7 组结论逐条钉死：库结构（10 条）、多列分组（12 条）、窗口函数（10 条）、子查询（12 条）、视图（8 条）、仓库封装（12 条）、小助手历史接入（12 条）。再配 6 道作业（副本 `作业39.db`）和 32 条作业复核。

### 新增或改动了什么

- `day39_check.py`：连接主库 → 逐组 `ok(名称, 条件, 细节)` 断言 → 打印「自检结果：N / N 项通过」，有失败逐条列出并非零退出。
- `day39_hw.py`：复制主库到 `作业39.db` → 6 道题 → 写 `作业结果39.json`。
- `_hw39_check.py`：读 `作业结果39.json` 并回查 `作业39.db` → 打印「作业复核：N / N 项通过」。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day39_check.py —— 第 39 课·第 11 站：全课自检（逐条断言，不靠「我觉得没问题」）

覆盖 7 组：库结构 / 多列分组 / 窗口函数 / 子查询 / 视图 / 仓库封装 / 小助手历史接入。
每通过一条计数 +1；最后打印「自检结果：N / N 项通过」，有失败则逐条列出并非零退出。

运行：python day39_check.py
"""
import json
import os
import sqlite3
import sys

import day39_store as S

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")
DATA = os.path.join(HERE, "数据39.json")

PASS = 0
FAIL = []


def ok(name, cond, detail=""):
    global PASS
    if cond:
        PASS += 1
    else:
        FAIL.append("%s %s" % (name, detail))
    return cond


def main():
    conn = S.连接(DB)
    cur = conn.cursor()

    # ================= A. 库结构（10 条） =================
    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        ok("A/表存在:" + t, t in tables)
    counts = {t: cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in tables if not t.startswith("sqlite_")}
    ok("A/行数", counts == {"留言": 40, "标签说明": 2, "回复": 10, "助手历史": 19, "运行日志": 2}, str(counts))
    views = sorted(r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='view'"))
    ok("A/视图", views == ["v_标签统计", "v_留言概览"], str(views))
    idx = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")}
    ok("A/索引", {"idx_留言_标签", "idx_回复_留言编号", "idx_历史_路由"} <= idx, str(idx))
    ok("A/完整性", cur.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    cols = [r[1] for r in cur.execute("PRAGMA table_info(助手历史)")]
    ok("A/历史列", len(cols) == 10 and "路由" in cols and "耗时毫秒" in cols)
    ok("A/外键已开", cur.execute("PRAGMA foreign_keys").fetchone()[0] == 1)
    ok("A/文件大小", os.path.getsize(DB) == 61440, str(os.path.getsize(DB)))
    logs = cur.execute("SELECT 批次说明, 条数 FROM 运行日志 ORDER BY 运行号").fetchall()
    ok("A/日志2批", len(logs) == 2 and all(r[1] == 19 for r in logs) and logs[0][0] != logs[1][0])

    # ================= B. 多列分组（12 条） =================
    b1 = dict(cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY 标签").fetchall())
    ok("B/标签", b1 == {"好评": 20, "差评": 20}, str(b1))
    b2 = dict(cur.execute("SELECT CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END, COUNT(*) FROM 留言 GROUP BY 1").fetchall())
    ok("B/长度档", b2 == {"长": 9, "短": 31}, str(b2))
    cells = {(r[0], r[1]): (r[2], r[3], r[4]) for r in cur.execute("""
        SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档,
               COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2)
        FROM 留言 GROUP BY 标签, 档""")}
    ok("B/四格条数", {(k): v[0] for k, v in cells.items()} == {
        ("好评", "短"): 18, ("好评", "长"): 2, ("差评", "短"): 13, ("差评", "长"): 7})
    ok("B/四格总字数", {k: v[1] for k, v in cells.items()} == {
        ("好评", "短"): 273, ("好评", "长"): 42, ("差评", "短"): 210, ("差评", "长"): 171})
    ok("B/四格均值", {k: v[2] for k, v in cells.items()} == {
        ("好评", "短"): 15.17, ("好评", "长"): 21.0, ("差评", "短"): 16.15, ("差评", "长"): 24.43})
    ok("B/四格合计40", sum(v[0] for v in cells.values()) == 40)
    r3 = cur.execute("""SELECT 标签, CASE WHEN 留言 LIKE '%退款%' THEN '提及' ELSE '未提及' END AS 退, COUNT(*)
                        FROM 留言 GROUP BY 标签, 退 ORDER BY 标签, 退""").fetchall()
    ok("B/退款三行", [(x[0], x[1], x[2]) for x in r3] == [("好评", "未提及", 20), ("差评", "提及", 8), ("差评", "未提及", 12)])
    r4 = cur.execute("""SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档,
                               CASE WHEN 留言 LIKE '%退款%' THEN '提' ELSE '未' END AS 退, COUNT(*)
                        FROM 留言 GROUP BY 标签, 档, 退""").fetchall()
    d4 = {(x[0], x[1], x[2]): x[3] for x in r4}
    ok("B/三列6行", len(r4) == 6)
    ok("B/三列值", d4 == {("好评", "短", "未"): 18, ("好评", "长", "未"): 2, ("差评", "短", "提"): 4,
                          ("差评", "短", "未"): 9, ("差评", "长", "提"): 4, ("差评", "长", "未"): 3}, str(d4))
    hv = cur.execute("""SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档, COUNT(*)
                        FROM 留言 GROUP BY 标签, 档 HAVING COUNT(*) >= 5""").fetchall()
    ok("B/HAVING", sorted((x[0], x[1], x[2]) for x in hv) == sorted([("好评", "短", 18), ("差评", "长", 7), ("差评", "短", 13)]))
    gc = cur.execute("""SELECT GROUP_CONCAT(编号, ' ') FROM 留言
                        WHERE 标签='差评' AND LENGTH(留言)>=20""").fetchone()[0]
    ok("B/GROUP_CONCAT", gc == "001 004 005 006 008 009 011", gc)
    try:
        cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY ROLLUP(标签)").fetchall()
        ok("B/ROLLUP报错", False)
    except sqlite3.OperationalError as e:
        ok("B/ROLLUP报错", "rollup" in str(e).lower(), str(e))

    # ================= C. 窗口函数（10 条） =================
    w = {r[0]: (r[1], r[2], r[3]) for r in cur.execute("""
        SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号),
               RANK() OVER (ORDER BY LENGTH(留言) DESC),
               DENSE_RANK() OVER (ORDER BY LENGTH(留言) DESC)
        FROM 留言 WHERE 标签='差评'""")}
    ok("C/006", w["006"] == (3, 3, 3), str(w["006"]))
    ok("C/008", w["008"] == (4, 3, 3), str(w["008"]))
    ok("C/005", w["005"] == (5, 5, 4), str(w["005"]))
    ok("C/004", w["004"] == (7, 7, 5), str(w["004"]))
    top2 = cur.execute("""SELECT 标签, 编号 FROM (
            SELECT 标签, 编号, ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC, 编号) rn FROM 留言)
        WHERE rn <= 2 ORDER BY 标签, rn""").fetchall()
    ok("C/分区Top2", [(x[0], x[1]) for x in top2] == [("好评", "021"), ("好评", "026"), ("差评", "001"), ("差评", "009")])
    cum = cur.execute("""SELECT 编号, 累计 FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计
            FROM 留言 WHERE 标签='差评') WHERE 编号 IN ('001','006','008','038')""").fetchall()
    dcum = {r[0]: r[1] for r in cum}
    ok("C/累计值", dcum == {"001": 31, "006": 85, "008": 109, "038": 209}, str(dcum))
    first50 = cur.execute("""SELECT 编号, 累计 FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计
            FROM 留言 WHERE 标签='差评') WHERE 累计 >= 190.5 ORDER BY 累计 LIMIT 1""").fetchone()
    ok("C/过半位置", first50[0] == "038" and first50[1] == 209, str(first50))
    above = cur.execute("""SELECT 标签, COUNT(*) FROM (
            SELECT 标签, LENGTH(留言) AS n, AVG(LENGTH(留言)) OVER (PARTITION BY 标签) AS a FROM 留言)
        WHERE n > a GROUP BY 标签""").fetchall()
    ok("C/窗口高于均值", sorted((x[0], x[1]) for x in above) == [("好评", 9), ("差评", 7)])
    lag = cur.execute("""SELECT 编号, 字数 - 上一条 FROM (
            SELECT 编号, LENGTH(留言) AS 字数, LAG(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 上一条
            FROM 留言 WHERE 标签='差评') WHERE 编号 IN ('001','009','008')""").fetchall()
    dlag = {r[0]: r[1] for r in lag}
    ok("C/LAG", dlag["001"] is None and dlag["009"] == -1 and dlag["008"] == 0, str(dlag))

    # ================= D. 子查询（12 条） =================
    ok("D/全表均值", cur.execute("SELECT ROUND(AVG(LENGTH(留言)),2) FROM 留言").fetchone()[0] == 17.4)
    ok("D/全表字数", cur.execute("SELECT SUM(LENGTH(留言)) FROM 留言").fetchone()[0] == 696)
    corr = [r[0] for r in cur.execute("""SELECT 编号 FROM 留言 m WHERE LENGTH(m.留言) >
            (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签) ORDER BY 编号""")]
    ok("D/相关子查询16条", len(corr) == 16, str(len(corr)))
    ok("D/相关子查询名单", corr == ["001", "003", "004", "005", "006", "008", "009", "010", "011", "012",
                                 "017", "020", "021", "022", "025", "026"], str(corr))
    derived = [r[0] for r in cur.execute("""SELECT m.编号 FROM 留言 m
            JOIN (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a ON a.标签 = m.标签
            WHERE LENGTH(m.留言) > a.均值 ORDER BY m.编号""")]
    ok("D/派生表一致", derived == corr)
    ok("D/IN有回复10", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 10)
    ok("D/NOT IN 30", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 30)
    ok("D/差评未回复15", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评' AND 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 15)
    ok("D/NULL比较1", cur.execute("SELECT 'A' NOT IN ('A', NULL)").fetchone()[0] == 0)
    ok("D/NULL比较2", cur.execute("SELECT 'B' NOT IN ('A', NULL)").fetchone()[0] is None)
    ok("D/NOT IN遇NULL0行", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)").fetchone()[0] == 0)
    ok("D/NOT EXISTS 30", cur.execute("SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)").fetchone()[0] == 30)
    hav = cur.execute("""SELECT 标签, ROUND(AVG(LENGTH(留言)),2) FROM 留言 GROUP BY 标签
                         HAVING AVG(LENGTH(留言)) > (SELECT AVG(LENGTH(留言)) FROM 留言)""").fetchall()
    ok("D/HAVING子查询", [(x[0], x[1]) for x in hav] == [("差评", 19.05)], str(hav))
    cte = dict(cur.execute("""WITH 统计 AS (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签)
        SELECT t.标签, (SELECT COUNT(*) FROM 留言 m WHERE m.标签=t.标签 AND LENGTH(m.留言) > t.均值)
        FROM 统计 t""").fetchall())
    ok("D/CTE", cte == {"好评": 9, "差评": 7}, str(cte))
    scalar = cur.execute("SELECT (SELECT 留言 FROM 留言 WHERE 标签='差评') FROM 留言 WHERE 编号='003'").fetchone()[0]
    ok("D/标量静默取首行", scalar.startswith("团长你好"), scalar[:10])
    diff = cur.execute("""SELECT ROUND(LENGTH(m.留言) - (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签=m.标签), 2)
                          FROM 留言 m WHERE 编号='001'""").fetchone()[0]
    ok("D/标量差值", diff == 11.95, str(diff))

    # ================= E. 视图（8 条） =================
    ok("E/视图数2", cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0] == 2)
    vs = {r[0]: (r[1], r[2], r[3], r[4]) for r in cur.execute("SELECT * FROM v_标签统计")}
    ok("E/好评视图", vs["好评"] == (20, 15.75, 0, 0.0), str(vs.get("好评")))
    ok("E/差评视图", vs["差评"] == (20, 19.05, 8, 40.0), str(vs.get("差评")))
    ov = cur.execute("SELECT 标签, 字数, 提及退款 FROM v_留言概览 WHERE 编号='002'").fetchone()
    ok("E/概览002", tuple(ov) == ("差评", 18, 1), str(tuple(ov)))
    ok("E/概览筛退款", cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 提及退款=1 AND 标签='差评'").fetchone()[0] == 8)
    try:
        cur.execute("UPDATE v_标签统计 SET 条数 = 1")
        ok("E/聚合视图只读", False)
    except sqlite3.OperationalError as e:
        ok("E/聚合视图只读", "cannot modify" in str(e), str(e))
    try:
        cur.execute("SELECT * FROM v_不存在")
        ok("E/不存在视图报错", False)
    except sqlite3.OperationalError as e:
        ok("E/不存在视图报错", "no such table" in str(e), str(e))
    try:
        cur.execute("CREATE VIEW v_留言概览 AS SELECT 1")
        ok("E/重复建视图报错", False)
    except sqlite3.OperationalError as e:
        ok("E/重复建视图报错", "already exists" in str(e), str(e))

    # ================= F. 仓库封装（12 条） =================
    with S.留言仓库(DB) as 仓:
        ov2 = 仓.概览()
        ok("F/概览", ov2 == {"留言数": 40, "回复数": 10, "未回复": 30, "退款条数": 8, "全表平均字数": 17.4}, str(ov2))
        ok("F/按标签统计", [(r["标签"], r["条数"], r["平均字数"]) for r in 仓.按标签统计()] ==
           [("好评", 20, 15.75), ("差评", 20, 19.05)])
        ok("F/标签长度4行", len(仓.按标签长度分组()) == 4)
        sr = 仓.搜索("退款", 上限=20)
        ok("F/搜索退款8", [r["编号"] for r in sr] == ["002", "004", "006", "008", "011", "029", "037", "040"], str(len(sr)))
        ok("F/搜索退款好评0", len(仓.搜索("退款", 标签="好评")) == 0)
        ok("F/注入0", len(仓.搜索("' OR '1'='1")) == 0)
        ok("F/百分号转义0", len(仓.搜索("%")) == 0)
        ok("F/下划线转义0", len(仓.搜索("_")) == 0)
        ok("F/最长差评", [(r["编号"], r["字数"]) for r in 仓.最长差评(3)] == [("001", 31), ("009", 30), ("006", 24)])
        try:
            仓.加回复("999", "团长", "x")
            ok("F/外键拦截", False)
        except sqlite3.IntegrityError as e:
            ok("F/外键拦截", "FOREIGN KEY" in str(e), str(e))
        ok("F/外键失败后仍10", 仓.概览()["回复数"] == 10)
        nid, _ = 仓.加回复("001", "团长", "已核实，今天下午补送。")
        after = 仓.概览()["回复数"]
        S.执行(仓.conn, "DELETE FROM 回复 WHERE 回复编号 = ?", (nid,))
        ok("F/加回复11再删回10", nid >= 11 and after == 11 and 仓.概览()["回复数"] == 10)
    try:
        仓.条数()
        ok("F/关连接报错", False)
    except sqlite3.ProgrammingError as e:
        ok("F/关连接报错", "closed" in str(e), str(e))
    ok("F/查一行None", S.查一行(conn, "SELECT * FROM 留言 WHERE 编号=?", ("999",)) is None)

    # ================= G. 小助手历史接入（12 条） =================
    ok("G/历史19行", cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0] == 19)
    ok("G/日志2行", cur.execute("SELECT COUNT(*) FROM 运行日志").fetchone()[0] == 2)
    rt = {r[0]: r[1] for r in cur.execute("SELECT 路由, COUNT(*) FROM 助手历史 GROUP BY 路由")}
    ok("G/路由分布", rt == {"task": 8, "feedback": 8, "chat": 2, "clarify": 1}, str(rt))
    se = {r[0]: r[1] for r in cur.execute("SELECT 情感, COUNT(*) FROM 助手历史 WHERE 路由='feedback' GROUP BY 情感")}
    ok("G/情感4比4", se == {"好评": 4, "差评": 4}, str(se))
    tools = {}
    for t in ("查价格", "查库存", "算运费", "查订单"):
        tools[t] = cur.execute("SELECT COALESCE(SUM((LENGTH(工具)-LENGTH(REPLACE(工具, ?, '')))/LENGTH(?)),0) FROM 助手历史", (t, t)).fetchone()[0]
    ok("G/工具次数", tools == {"查价格": 8, "查库存": 4, "算运费": 5, "查订单": 2}, str(tools))
    ok("G/工具合计19", sum(tools.values()) == 19)
    m05 = cur.execute("SELECT 路由, 意图, 步骤数, 工具 FROM 助手历史 WHERE 消息编号='M05'").fetchone()
    ok("G/M05", tuple(m05) == ("task", "order_and_freight", 2, "查订单,算运费"), str(tuple(m05)))
    ok("G/搜退款M11", [r[0] for r in cur.execute("SELECT 消息编号 FROM 助手历史 WHERE 输入 LIKE '%退款%'")] == ["M11"])
    rec = [r[0] for r in cur.execute("SELECT 消息编号 FROM 助手历史 ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT 3")]
    ok("G/最近3条", rec == ["M19", "M18", "M17"], str(rec))
    ok("G/写入时间非空", cur.execute("SELECT COUNT(*) FROM 助手历史 WHERE 写入时间 IS NULL OR 写入时间=''").fetchone()[0] == 0)
    data = json.load(open(DATA, encoding="utf-8"))
    ok("G/JSON对账", data["json_vs_sqlite_all_same"] is True and data["assistant_rows"] == 19 and data["run_log_rows"] == 2)
    ok("G/日志均19条", cur.execute("SELECT COUNT(*) FROM 运行日志 WHERE 条数=19").fetchone()[0] == 2)

    conn.close()

    total = PASS + len(FAIL)
    print("=" * 64)
    print("第 39 课自检（库结构 / 多列分组 / 窗口 / 子查询 / 视图 / 仓库 / 历史接入）")
    print("=" * 64)
    for f in FAIL:
        print("  [FAIL]", f)
    print("自检结果：%d / %d 项通过" % (PASS, total))
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
```

### 自检真实运行输出

```text
================================================================
第 39 课自检（库结构 / 多列分组 / 窗口 / 子查询 / 视图 / 仓库 / 历史接入）
================================================================
自检结果：84 / 84 项通过
```

### 作业完整代码

```python
# -*- coding: utf-8 -*-
"""
day39_hw.py —— 第 39 课今日作业（在副本 作业39.db 上做，不动主库）

6 道题：
    1. 多列分组：标签 × 是否提及退款（3 行）
    2. 窗口函数：每个标签内最长的留言（RANK 保留并列）
    3. 视图：建 v_差评长留言，查条数/编号/平均字数
    4. 参数化搜索：苹果 5 条；注入串 0 条；% 0 条
    5. 事务与幂等：加回复后回滚回到 10；UPSERT 同一条两次仍只 1 行
    6. 手算 6 个数字

运行：python day39_hw.py  →  写出 作业结果39.json
"""
import json
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "作业39.db")
OUT = os.path.join(HERE, "作业结果39.json")

UPSERT = """
    INSERT INTO 助手历史 (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(消息编号) DO UPDATE SET 输入 = excluded.输入, 回复 = excluded.回复
"""


def main():
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()
    R = {}

    # ---- 题 1：标签 × 是否提及退款 ----
    q1 = cur.execute("""
        SELECT 标签, CASE WHEN 留言 LIKE '%退款%' THEN '提及退款' ELSE '未提及' END AS 退款, COUNT(*) AS 条数
        FROM 留言 GROUP BY 标签, 退款 ORDER BY 标签, 条数
    """).fetchall()
    R["q1_cells"] = [[r["标签"], r["退款"], r["条数"]] for r in q1]

    # ---- 题 2：每个标签内最长留言（RANK 保留并列） ----
    q2 = cur.execute("""
        SELECT 标签, 编号, 字数 FROM (
            SELECT 标签, 编号, LENGTH(留言) AS 字数,
                   RANK() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC) AS rk
            FROM 留言
        ) WHERE rk = 1 ORDER BY 标签, 编号
    """).fetchall()
    R["q2_longest"] = [[r["标签"], r["编号"], r["字数"]] for r in q2]

    # ---- 题 3：视图 v_差评长留言 ----
    cur.execute("DROP VIEW IF EXISTS v_差评长留言")
    cur.execute("""
        CREATE VIEW v_差评长留言 AS
        SELECT 编号, 留言, LENGTH(留言) AS 字数 FROM 留言
        WHERE 标签 = '差评' AND LENGTH(留言) >= 20
    """)
    conn.commit()
    v = cur.execute("SELECT 编号, 字数 FROM v_差评长留言 ORDER BY 编号").fetchall()
    R["q3_view_rows"] = len(v)
    R["q3_view_ids"] = [r["编号"] for r in v]
    R["q3_view_avg"] = cur.execute("SELECT ROUND(AVG(字数), 2) FROM v_差评长留言").fetchone()[0]
    R["q3_view_in_master"] = cur.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='view' AND name='v_差评长留言'").fetchone()[0] == 1

    # ---- 题 4：参数化搜索 ----
    def 搜(kw):
        return [r["编号"] for r in cur.execute(
            "SELECT 编号 FROM 留言 WHERE 留言 LIKE ? ESCAPE '\\' ORDER BY 编号",
            ("%" + kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%",))]
    R["q4_apple"] = 搜("苹果")
    R["q4_inject"] = 搜("' OR '1'='1")
    R["q4_percent"] = 搜("%")

    # ---- 题 5：事务回滚 + UPSERT 幂等 ----
    before = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    conn.execute("BEGIN")
    conn.execute("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES ('002', '客服', '已退款，请查收。')")
    mid = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    conn.rollback()
    after = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    R["q5_replies"] = [before, mid, after]

    for _ in range(2):
        cur.execute(UPSERT, ("H01", "测试消息：你好", "chat", "", "", "测试回复", 0, "", 0.0))
    conn.commit()
    R["q5_upsert_rows"] = cur.execute("SELECT COUNT(*) FROM 助手历史 WHERE 消息编号='H01'").fetchone()[0]
    R["q5_history_total"] = cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0]
    cur.execute("DELETE FROM 助手历史 WHERE 消息编号='H01'")
    conn.commit()
    R["q5_history_after_delete"] = cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0]

    # ---- 题 6：手算 ----
    from fractions import Fraction
    R["q6"] = {
        "long_rate": round(float(Fraction(4, 7)) * 100, 1),
        "short_rate": round(float(Fraction(4, 13)) * 100, 1),
        "ratio": round(float(Fraction(4, 7) / Fraction(4, 13)), 2),
        "cum8": round(float(Fraction(190, 381)) * 100, 1),
        "scan_ratio": (40 * 40) // (40 + 40),
        "upsert_save_pct": round((38 - 19) / 38 * 100, 1),
    }

    conn.close()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=2)

    print("=" * 64)
    print("第 39 课作业结果（作业39.db + 作业结果39.json）")
    print("=" * 64)
    print("题1 标签×退款：", R["q1_cells"])
    print("题2 各标签最长：", R["q2_longest"])
    print("题3 视图 v_差评长留言：%d 条 ｜ %s ｜ 平均 %.2f 字 ｜ 目录里有视图=%s" % (
        R["q3_view_rows"], " ".join(R["q3_view_ids"]), R["q3_view_avg"], R["q3_view_in_master"]))
    print("题4 搜苹果：%s（%d 条）｜ 注入串：%d 条 ｜ %%：%d 条" % (
        " ".join(R["q4_apple"]), len(R["q4_apple"]), len(R["q4_inject"]), len(R["q4_percent"])))
    print("题5 回复数：操作前 %d → 事务中 %d → 回滚后 %d ｜ UPSERT 两次仍 %d 行（历史共 %d 行）｜ 删 H01 后 %d 行" % (
        R["q5_replies"][0], R["q5_replies"][1], R["q5_replies"][2],
        R["q5_upsert_rows"], R["q5_history_total"], R["q5_history_after_delete"]))
    print("题6 手算：", R["q6"])
    print("已写出：作业结果39.json")


if __name__ == "__main__":
    main()
```

```python
# -*- coding: utf-8 -*-
"""
_hw39_check.py —— 第 39 课作业复核（逐项核对 作业结果39.json 与 作业39.db）

运行：python _hw39_check.py  →  打印「作业复核：N / N 项通过」
"""
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "作业结果39.json")
DB = os.path.join(HERE, "作业39.db")

PASS = 0
FAIL = []


def ok(name, cond, detail=""):
    global PASS
    if cond:
        PASS += 1
    else:
        FAIL.append("%s %s" % (name, detail))


def main():
    R = json.load(open(OUT, encoding="utf-8"))
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # 题 1（5 项）
    cells = {(a, b): c for a, b, c in R["q1_cells"]}
    ok("1/行数3", len(R["q1_cells"]) == 3, str(len(R["q1_cells"])))
    ok("1/好评未提及20", cells.get(("好评", "未提及")) == 20)
    ok("1/差评提及8", cells.get(("差评", "提及退款")) == 8)
    ok("1/差评未提及12", cells.get(("差评", "未提及")) == 12)
    ok("1/合计40", sum(cells.values()) == 40)

    # 题 2（5 项）
    q2 = R["q2_longest"]
    ok("2/共3条", len(q2) == 3, str(len(q2)))
    ok("2/好评021", ["好评", "021", 21] in q2)
    ok("2/好评026", ["好评", "026", 21] in q2)
    ok("2/差评001", ["差评", "001", 31] in q2)
    ok("2/并列都保留", sum(1 for x in q2 if x[0] == "好评") == 2)

    # 题 3（5 项）
    ok("3/视图7条", R["q3_view_rows"] == 7, str(R["q3_view_rows"]))
    ok("3/视图编号", R["q3_view_ids"] == ["001", "004", "005", "006", "008", "009", "011"])
    ok("3/视图均值24.43", R["q3_view_avg"] == 24.43, str(R["q3_view_avg"]))
    ok("3/视图在目录", R["q3_view_in_master"] is True)
    n = cur.execute("SELECT COUNT(*) FROM v_差评长留言").fetchone()[0]
    ok("3/回查视图7行", n == 7, str(n))

    # 题 4（4 项）
    ok("4/苹果5条", R["q4_apple"] == ["001", "006", "013", "025", "037"], str(R["q4_apple"]))
    ok("4/注入0", R["q4_inject"] == [])
    ok("4/百分号0", R["q4_percent"] == [])
    ok("4/苹果条数", len(R["q4_apple"]) == 5)

    # 题 5（5 项）
    ok("5/回复前10", R["q5_replies"][0] == 10, str(R["q5_replies"]))
    ok("5/事务中11", R["q5_replies"][1] == 11)
    ok("5/回滚后10", R["q5_replies"][2] == 10)
    ok("5/UPSERT仍1行", R["q5_upsert_rows"] == 1 and R["q5_history_total"] == 20, str(R))
    ok("5/删后19行", R["q5_history_after_delete"] == 19)
    ok("5/回查回复10", cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0] == 10)
    ok("5/回查历史19", cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0] == 19)

    # 题 6（6 项）
    q6 = R["q6"]
    ok("6/57.1", q6["long_rate"] == 57.1, str(q6))
    ok("6/30.8", q6["short_rate"] == 30.8)
    ok("6/1.86", q6["ratio"] == 1.86)
    ok("6/49.9", q6["cum8"] == 49.9)
    ok("6/20倍", q6["scan_ratio"] == 20)
    ok("6/50.0", q6["upsert_save_pct"] == 50.0)

    conn.close()
    total = PASS + len(FAIL)
    for f in FAIL:
        print("  [FAIL]", f)
    print("作业复核：%d / %d 项通过" % (PASS, total))
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
```

### 作业真实运行输出

```text
================================================================
第 39 课作业结果（作业39.db + 作业结果39.json）
================================================================
题1 标签×退款： [['好评', '未提及', 20], ['差评', '提及退款', 8], ['差评', '未提及', 12]]
题2 各标签最长： [['好评', '021', 21], ['好评', '026', 21], ['差评', '001', 31]]
题3 视图 v_差评长留言：7 条 ｜ 001 004 005 006 008 009 011 ｜ 平均 24.43 字 ｜ 目录里有视图=True
题4 搜苹果：001 006 013 025 037（5 条）｜ 注入串：0 条 ｜ %：0 条
题5 回复数：操作前 10 → 事务中 11 → 回滚后 10 ｜ UPSERT 两次仍 1 行（历史共 20 行）｜ 删 H01 后 19 行
题6 手算： {'long_rate': 57.1, 'short_rate': 30.8, 'ratio': 1.86, 'cum8': 49.9, 'scan_ratio': 20, 'upsert_save_pct': 50.0}
已写出：作业结果39.json
```

```text
作业复核：32 / 32 项通过
```

### 验证点（看到这两行就算过）

- `自检结果：84 / 84 项通过`
- `作业复核：32 / 32 项通过`

---

## 今日作业（照着做，约 25 分钟）

> 所有作业都在解压后的目录下用 `python` 运行；作业脚本只改副本 `作业39.db`，不会污染主库 `留言库39.db`。

1. **按顺序跑通全课**（8 分钟）：`day39_build.py` → `day39_baseline.py` → `day39_multigroup.py` → `day39_window.py` → `day39_subquery.py` → `day39_view.py` → `day39_store.py` → `day39_history.py`。每跑完一个，对照课文「验证点」里的数字看一遍，对不上就停下来查。
2. **作业 1 多列分组**（2 分钟）：在 `day39_hw.py` 里看题 1 的 SQL，自己手写一遍 `标签 × 是否提及退款`，确认结果是 3 行：好评-未提及 20、差评-提及 8、差评-未提及 12；能说清「好评-提及」0 条为什么不出现。
3. **作业 2 窗口并列**（2 分钟）：题 2 用 `RANK()` 取每组最长，结果 3 条（好评 021、026 都 21 字；差评 001 31 字）。把 `RANK()` 改成 `ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC)`（不加 编号），看结果变成 2 条——说清并列为什么只剩一条。
4. **作业 3 视图**（2 分钟）：题 3 建 `v_差评长留言`，查得 7 条（001 004 005 006 008 009 011），平均 24.43 字。自己再加一句 `DROP VIEW v_差评长留言` 再查，确认报 `no such table: v_差评长留言`，然后重新跑 `day39_hw.py` 恢复。
5. **作业 4 参数化与转义**（2 分钟）：题 4 搜「苹果」5 条；注入串 0 条；`%` 0 条。把 `ESCAPE '\'` 和转义那一行临时去掉，再搜 `%`，看是不是变成 40 条，然后改回来。
6. **作业 5 事务与幂等**（3 分钟）：题 5 里 `BEGIN` → 加回复（回复数 11）→ `ROLLBACK` → 回到 10；UPSERT 同一条 `H01` 两次仍 1 行（历史共 20 行），删掉后回 19。用自己的话解释「为什么历史表幂等、运行日志不幂等」。
7. **作业 6 手算**（2 分钟）：不看答案，用纸算 4/7、4/13、13/7、190/381、1600÷80、19 vs 38 少百分之几；再对照 `day39_hw.py` 输出的 `题6 手算` 那行。
8. **跑作业复核**（1 分钟）：`python day39_hw.py` → `python _hw39_check.py`，看到 `作业复核：32 / 32 项通过`。
9. **加分**（3 分钟）：打开 `day39_errors.py`，挑坑 01、05、06、14、15 这 5 个「不报错但结果错」的坑，各用自己的话写一句「为什么会错、怎么改」。

---

## 自测（8 题，含报错排查；先自己答，再看答案）

**第 1 题（多列分组）** 某表有「标签」2 种、「长度档」3 种。两列 `GROUP BY 标签, 长度档` 理论有几格？如果某一格实际 0 条，结果里会出现一行 0 吗？

<details>
<summary>答案</summary>
理论 2 × 3 = 6 格。实际 0 条的格子不会出现——GROUP BY 只把表里存在的行分堆，有几堆返回几行，不会补 0 行；要补 0 得自己用「全组合小表 LEFT JOIN」或回到 Python 补。
</details>

**第 2 题（窗口排名）** 6 条数据的字数从大到小是 10, 9, 9, 8, 8, 8。分别写出 ROW_NUMBER、RANK、DENSE_RANK 给出的编号序列。

<details>
<summary>答案</summary>
ROW_NUMBER：1, 2, 3, 4, 5, 6（不管并列硬编号）。RANK：1, 2, 2, 4, 4, 4（并列占位、后面跳号：9 占 2、3 位，下一个 8 从 4 开始；三个 8 并列第 4）。DENSE_RANK：1, 2, 2, 3, 3, 3（不跳号，只有 3 种不同字数，最大名次 3）。
</details>

**第 3 题（报错排查 · NOT IN）** 同事写 `SELECT COUNT(*) FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)`，想数「未回复留言」，结果返回 0，但实际有 30 条。原因是什么？给出两种改法。

<details>
<summary>答案</summary>
原因：NOT IN 的名单里混进了一个 NULL。对任意编号 x，`x NOT IN (..., NULL)` 等价于 `x<>... AND x<>NULL`，而 `x<>NULL` 结果是 NULL（不知道），整个 AND 结果不是 TRUE 就是 NULL；WHERE 只保留 TRUE，所以一行都不剩，返回 0。改法一：改用 `NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)`（返回 30）。改法二：子查询里加 `WHERE 留言编号 IS NOT NULL` 再去掉 UNION ALL SELECT NULL。
</details>

**第 4 题（报错排查 · 两个典型报错）** 看到下面两个报错，分别怎么改？① `OperationalError: misuse of aggregate: COUNT()`（SQL 是 `SELECT 标签, COUNT(*) FROM 留言 WHERE COUNT(*) > 5 GROUP BY 标签`）；② `OperationalError: misuse of aliased window function rn`（SQL 是 `SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC) AS rn FROM 留言 WHERE rn <= 3`）。

<details>
<summary>答案</summary>
① WHERE 在 GROUP BY 之前执行，那时还没有「组」，不能用聚合函数筛组。把条件挪到 `HAVING COUNT(*) > 5`（放在 GROUP BY 后面）。② WHERE 在 SELECT 之前执行，别名 rn 和窗口都还没产生。套一层子查询：`SELECT * FROM (SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号) AS rn FROM 留言) WHERE rn <= 3`。
</details>

**第 5 题（视图）** 建了 3 个视图后，`.db` 文件一个字节都没长，为什么？视图定义里能不能写参数（比如按关键字筛）？如果「按关键字 + 标签 + 分页」的查询要被调用很多次，应该做成视图还是什么？

<details>
<summary>答案</summary>
视图只是在目录 sqlite_master 里存了一句 SELECT 的文本，不复制任何数据行；SQLite 按 4096 字节一页分配，原来那页还有空位，所以文件不长大（第 6 站实测 61440 → 61440，差 0 字节）。视图定义里不能带参数，查询时只能自己写 `WHERE 留言 LIKE ?`。被反复调用、需要传参的查询不该硬做成视图，应该封装成仓库类的方法（如 `留言仓库.搜索(关键字, 标签=None, 上限=10)`），类里统一做参数化与通配符转义。
</details>

**第 6 题（数学 · 百分比）** 差评长留言 7 条里 4 条提退款，短留言 13 条里 4 条提退款。两者相差几个百分点？相对是几倍？两个百分比的分母分别是什么？

<details>
<summary>答案</summary>
长留言 4 ÷ 7 = 57.1%，短留言 4 ÷ 13 = 30.8%；相差 57.1 − 30.8 = 26.3 个百分点（精确 26.37）。相对倍数 (4/7) ÷ (4/13) = 13/7 ≈ 1.86 倍。分母分别是 7 和 13（不是 20 也不是 40）。注意两边分子都是 4 条，但分母不同，比例才差这么多。
</details>

**第 7 题（安全 · LIKE 转义）** 用户输入的关键字是 `%`，`留言仓库.搜索("%")` 返回 0 条。如果把类里的转义和 `ESCAPE '\'` 去掉，只保留 `?` 参数化，会返回几条？为什么参数化挡不住它？

<details>
<summary>答案</summary>
会返回 40 条（全部留言）。`?` 参数化防的是「引号注入」（把输入当 SQL 代码执行），但 `%` 和 `_` 是 LIKE 自己的通配符，即使作为普通参数传进去，SQLite 仍会把 `%` 当「任意多个字符」解释，`LIKE '%%%'` 匹配所有行。所以必须先转义 `\` `%` `_`（变成 `\%`），再配 `LIKE ? ESCAPE '\'`，这样 `%` 被当普通字符，返回 0 条。
</details>

**第 8 题（项目设计 · 幂等）** 为什么 `助手历史` 用「消息编号做主键 + UPSERT」，而 `运行日志` 用「自增主键 + 每次 INSERT」？如果把运行日志也做成按批次说明 UPSERT，会丢什么信息？

<details>
<summary>答案</summary>
助手历史要「同一条消息只留最新一行」：重跑同一批 19 条不应变 38 条，所以用消息编号做主键，冲突就更新（幂等，跑 1 次和跑 n 次都 19 行）。运行日志是「流水账」，要记录「跑过几次、每次多久」，所以每次 INSERT 新行（不幂等，跑 2 次就 2 行）。如果把运行日志也按批次说明 UPSERT，同一批次重跑会把旧的耗时/时间覆盖掉，就看不到「第 1 次 19.701 毫秒、第 2 次 4.730 毫秒」这种历史对比，也数不出跑过几批。
</details>

---

## 本课一页纸速查表

### SQL 进阶 10 句

```text
-- 1. 多列分组
SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档, COUNT(*)
FROM 留言 GROUP BY 标签, 档 HAVING COUNT(*) >= 5 ORDER BY 标签, 档;

-- 2. 每组取前 N（窗口函数套子查询）
SELECT * FROM (SELECT 编号, 标签,
       ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC, 编号) AS rn
       FROM 留言) WHERE rn <= 2;

-- 3. 累计占比
SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计 FROM 留言 WHERE 标签='差评';

-- 4. 相关子查询：高于本组均值
SELECT 编号 FROM 留言 m WHERE LENGTH(m.留言) >
       (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签);

-- 5. 派生表：先分组再 JOIN（只算一次）
SELECT m.编号 FROM 留言 m JOIN (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a
       ON a.标签 = m.标签 WHERE LENGTH(m.留言) > a.均值;

-- 6. 不存在（不怕 NULL）
SELECT 编号 FROM 留言 m WHERE NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号);

-- 7. WITH（CTE）
WITH 统计 AS (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签)
SELECT * FROM 统计;

-- 8. 视图
CREATE VIEW IF NOT EXISTS v_留言概览 AS SELECT 编号, 留言, LENGTH(留言) AS 字数 FROM 留言;
DROP VIEW IF EXISTS v_留言概览;

-- 9. UPSERT（幂等）
INSERT INTO 助手历史 (消息编号, 输入, 回复) VALUES (?, ?, ?)
ON CONFLICT(消息编号) DO UPDATE SET 输入 = excluded.输入, 回复 = excluded.回复;

-- 10. 安全搜索（参数化 + LIKE 转义）
SELECT * FROM 留言 WHERE 留言 LIKE ? ESCAPE '\';   -- 参数：'%' + 转义后的关键字 + '%'
```

### Python 封装 8 句

```text
conn = sqlite3.connect(路径); conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")
with conn: conn.execute(sql, 参数)          # 事务：自动 commit / rollback，不关连接
with 留言仓库() as 仓: ...                  # 自定义上下文：离开自动 close
查多行 / 查一行 / 查一个值 / 执行             # 4 个通用函数
仓.搜索("退款", 标签="差评")                 # 类方法：参数化 + 通配符转义 + LIMIT ?
转义 = kw.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")
工具次数： (LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)
```

### 英语词根小结

- `GROUP BY` 分组、`HAVING` 组条件、`PARTITION BY` 分区、`OVER` 开窗、`RANK` 名次、`DENSE` 密集、`LAG` 滞后、`VIEW` 视图、`CONFLICT` 冲突、`EXCLUDED` 被排除的（这次要插的行）、`ESCAPE` 转义、`EXISTS` 存在。

---

## 本课图解

- 文件：`第39课_SQL进阶与项目接入_图解.excalidraw`（源文件）、同名 `.png`（高清预览）、同名 `.jpg`（邮件内联用）。
- 视觉论点：**SQL 进阶不是多背几句语法，而是三层放大——多列分组把 40 条切成 4 个格子（18/2/13/7）看交叉；窗口函数让每行保留还能排名（并列 24 字：RN 3,4 ｜ RANK 3,3 ｜ DENSE 3,3）；子查询与视图把复杂问题拆成可复用的名字；最后仓库类把 SQL 关进 5 个方法里，小助手从「整包覆盖 JSON」变成「19 行历史 + 2 行日志，注入 0 行、对账 True」。**
- 图解是附加产物，不替代本课课文、代码、自检与作业；邮件正文已把图解按 1200px 竖排 6 块内联在开头。

---

## 本课文件清单（`code/` 目录）

| 文件 | 说明 |
|---|---|
| `day39_build.py` | 建 `留言库39.db`（5 表 3 索引，导入 40/2/10/19） |
| `day39_baseline.py` | 纯 Python 基线（4 个问题 + JSON 短板） |
| `day39_multigroup.py` | 多列分组 8 段（含 ROLLUP 报错与对账） |
| `day39_window.py` | 窗口函数 5 段 |
| `day39_subquery.py` | 子查询 8 段 + NULL 陷阱 |
| `day39_view.py` | 视图 7 段（建 2 个长期视图） |
| `day39_store.py` | 函数版 + `留言仓库` 类 + 安全验证 |
| `day39_history.py` | 小助手历史接入（2 批 × 19 条） |
| `day39_handcalc.py` | 10 段手算 |
| `day39_errors.py` | 18 个坑（副本 `报错39.db`） |
| `day39_check.py` | 全课自检 84 条 |
| `day39_hw.py` | 今日作业 6 题（副本 `作业39.db`） |
| `_hw39_check.py` | 作业复核 32 条 |
| `留言库39.db` | 主库（留言 40 / 标签说明 2 / 回复 10 / 助手历史 19 / 运行日志 2 / 2 视图） |
| `报错39.db`、`作业39.db` | 报错演示副本、作业副本 |
| `报告39.md`、`数据39.json` | 第 8 站实测报告与关键数字 |
| `作业结果39.json` | 作业结果（供 `_hw39_check.py` 复核） |

## 下一站预告

**Python 进阶④ 综合项目：给留言小助手接上 HTTP API**——把本课的 `留言仓库` / `历史仓库` 暴露成 3 个接口：`POST /ask`（收一句话 → 调第 32 课 `handle()` → 入历史 → 返回 JSON）、`GET /history`（按路由/关键字查历史）、`GET /stats`（返回视图 `v_标签统计` 与运行日志）。第 35 课的「标准库 HTTP 门面 / Flask / FastAPI 对照」和第 39 课的「仓库类 + 历史表」会在这里合流：浏览器或别的程序只要发一个 HTTP 请求，就能用上你写的留言小助手。以届时 `progress_tech.md` 的「下一站」为准。