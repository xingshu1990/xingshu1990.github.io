---
title: "第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带目录的账本"
url: "/py-tech-stack/38-sqlite-sqlite3/"
slug: "38-sqlite-sqlite3"
date: 2026-12-20T00:00:03+08:00
description: "本课定位：Python 进阶②（第 37 课并发编程之后的第二课）。前 37 课的数据都存在 CSV / JSON / txt 文件里，靠 Python 循环一条条处理；本课解决一个问题：数据一多、问题一变，手写循环就撑…"
categories:
  - Python技术栈
tags:
  - SQLite
  - Python技术栈
lesson: 38
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果38.json`、`数据库数据38.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（1/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-01.jpg)
![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（2/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-02.jpg)
![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（3/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-03.jpg)
![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（4/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-04.jpg)
![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（5/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-05.jpg)
![第38课｜数据库入门：SQLite 与 sqlite3——把 40 条留言装进带（6/6）](/images/lessons/py-tech-stack/38-sqlite-sqlite3-06.jpg)

---

> 本课定位：Python 进阶②（[第 37 课](/py-tech-stack/37/)[并发编程](/py-tech-stack/37/)之后的第二课）。前 37 课的数据都存在 CSV / [JSON](/py-tech-stack/10-json/) / txt 文件里，靠 Python [循环](/py-tech-stack/02-for/)一条条处理；本课解决一个问题：**数据一多、问题一变，手写循环就撑不住了，怎么用「数据库 + [SQL](/py-tech-stack/39-sql/)」把查询变成一句话**。全程只用标准库 `sqlite3`，不装任何第三方包；代码全部在本机 Python 3.13.14 / SQLite 3.53.1 实跑，输出就是真实输出。

## 一句话说清本课的「最小可验证闭环」

**用 6 行代码打开一个库文件、建一张 4 列的学生表、插 3 行、`commit()`、再 `SELECT` 查回来**——亲眼看到 4 行数据（含 1 行默认值）从磁盘里回来，就算跑通。闭环跑通之前，不谈聚合、JOIN、事务和索引。

## 生活化引入：散页纸 vs 带目录的账本柜

小区团购的团长手里有 40 条邻居留言，最初记在一沓散页纸（CSV）上：

| 场景 | 散页纸（CSV / txt） | 带目录的账本柜（SQLite 数据库） |
|---|---|---|
| 数据放哪 | 一整个文件，一行一条，像一沓散页纸 | 一个 `.db` 文件，里面分「抽屉」（表），每张卡片是一行 |
| 找「提到退款的差评」 | 从第一页翻到最后一页，一条条看（全表扫） | 对账本说一句标准话（SQL），账本自己翻目录 |
| 换一个问题 | 重新写一段 for 循环 + if 判断 | 换一句 SQL，程序结构不用动 |
| 两个人同时改 | 后保存的覆盖先保存的 | 事务 + 锁：没提交的改动别人看不见 |
| 改到一半断电 | 文件写坏一半，数据说不清 | 事务回滚：要么全成，要么全不成 |
| 10 万行按手机号找人 | 从头扫到尾 | 给手机号编目录（索引），翻 17 次就定位 |

一句话记住：**CSV 是「记下来」，数据库是「记得住、找得快、改不乱」。**

## 构建顺序路线表（先看全貌，再一步步走）

| 步 | 解决什么 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | CSV 到底哪里不够用？ | 用纯 Python 循环回答 4 个问题，量 50 万行全表扫 | 好评 20 / 差评 20；平均 15.75 / 19.05；提到退款 8 条全是差评 | 8 分钟 |
| 2 | 数据库最小闭环怎么跑通？ | `connect` / `cursor` / `CREATE TABLE` / `INSERT` / `commit` / `SELECT` / `PRAGMA table_info` | 4 行学生查回来，库文件 12288 字节 | 10 分钟 |
| 3 | 日常增删改查怎么写？ | `executemany` / `WHERE` / `ORDER BY` / `LIMIT` / `UPDATE` / `DELETE` / `LIKE` / `sqlite3.Row` | 7 单删 1 剩 6 单；参数化挡住注入（0 行 vs 6 行） | 12 分钟 |
| 4 | 分组统计怎么写？ | `GROUP BY` / `COUNT` / `SUM` / `AVG` / `MIN` / `MAX` / `CASE WHEN` / `HAVING` | 4 个问题各 1 句 SQL，数字与第 1 步逐项一致 | 14 分钟 |
| 5 | 多张表怎么拼起来？ | 三张表拆分 / `INNER JOIN` / `LEFT JOIN` / `ON` 与 `WHERE` 的区别 | INNER 10 行、LEFT 40 行、未回复 30 行；差评未回复 15 条 | 14 分钟 |
| 6 | 改到一半出错怎么办？ | 事务 / `with conn` 自动提交回滚 / `BEGIN` `ROLLBACK` / 隔离性 / ACID | 中途崩溃后 A=700 B=300 总额仍 1000 | 12 分钟 |
| 7 | 10 万行怎么查得快？ | `EXPLAIN QUERY PLAN` / `CREATE INDEX` / 覆盖索引 / 选择性 | 5.318 毫秒 → 0.0296 毫秒（180 倍）；写入慢 1.63 倍 | 12 分钟 |
| 8 | 真实业务怎么落地？ | CSV 40 条导入 SQLite + 6 组查询 + 报告落盘 | 40 条 / 696 字 / 8 条退款 / 一致性 True | 12 分钟 |
| 9 | 这些数字怎么手算？ | 分数与百分比 / AVG 与 NULL / 整数除法 / log2 / 索引体积 / 写入放大 | log2(100000)≈16.61→17 次；索引约 1.62 MB | 10 分钟 |
| 10 | 写错了会怎样？ | 13 个高频坑现场复现 | 每个坑都有真实报错类型与原文 | 10 分钟 |
| 11 | 怎么证明我没说错？ | `day38_check.py` 83 条断言 + 作业脚本与复核 | 自检 83 / 83；作业复核 26 / 26 | 6 分钟 |

合计约 **120 分钟**。时间紧就先走第 2 → 3 → 4 步（约 36 分钟），先拿到「建表 → 增查 → 分组统计」的最小闭环；第 5~7 步是数据库真正的价值（关系、安全、速度），第 8~11 步是落地、手算、防错、证明。

## 先备好 16 个词（后面反复用，每个词一句话说清解决什么问题）

| 术语 | 中文直译 | 一句话大白话 | 解决什么问题 |
|---|---|---|---|
| database 数据库 | 数据库 | 一个 `.db` 文件，里面装着若干张表 | 把数据集中管起来 |
| SQLite | 嵌入式数据库 | 一个不需要装服务、随 Python 自带的小型数据库引擎 | 零配置就能用上真数据库 |
| sqlite3 | SQLite 的 Python 接口 | Python 标准库里的模块，负责「用 Python 跟 SQLite 说话」 | 不用装驱动 |
| table 表 | 表 | 一个抽屉，同一类东西放一起（学生表 / 订单表 / 留言表） | 分类存放 |
| row / record 行 | 行 / 记录 | 一张卡片，一条具体的数据（一个学生、一笔订单） | 一条数据 |
| column / field 列 | 列 / 字段 | 卡片上固定的一格（学号、姓名、年龄、城市） | 一条数据的某个属性 |
| primary key 主键 | 主键 | 一行的唯一编号，不许重复、不许为空 | 靠它精准找到某一行 |
| foreign key 外键 | 外键 | 这一行「指向」另一张表的主键（回复指向留言编号） | 防止出现「回复一条不存在的留言」 |
| SQL | 结构化查询语言 | 对数据库说的标准话：`SELECT` 查、`INSERT` 增、`UPDATE` 改、`DELETE` 删 | 换问题只换一句话 |
| query 查询 | 查询 | 一句 `SELECT` 语句，或者它返回的结果 | 从数据里取答案 |
| schema 表结构 | 模式 / 表结构 | 这张表有哪几列、什么类型、有什么约束 | 先定规矩再存数据 |
| NULL | 空值 | 「这里没填」，不等于 0、也不等于空字符串 | 表示缺失 |
| constraint 约束 | 约束 | 写进表结构的规矩：非空、唯一、范围检查、外键 | 脏数据从源头拦住 |
| index 索引 | 索引 | 给某一列编的目录（B 树），查的时候不用从头翻 | 把全表扫变成直接定位 |
| transaction 事务 | 事务 | 把几步操作[打包](/py-tech-stack/08-def/)：要么全成，要么全不成 | 防止改到一半留下烂账 |
| cursor 游标 | 游标 | 真正替你执行 SQL、把结果一行行拿回来的「手」 | 执行语句、取结果 |

## 英语小课堂：SQL 关键字怎么读、什么意思（先认脸，后面天天见）

| 关键字 | 读音提示 | 直译 | 一句话用途 |
|---|---|---|---|
| SELECT | 西-莱克特 /sɪˈlekt/ | 选择 | 查哪几列 |
| FROM | 弗若姆 /frɒm/ | 从 | 从哪张表查 |
| WHERE | 外尔 /weə/ | 哪里（在什么条件下） | 筛行 |
| INSERT INTO | 因-瑟特 因-图 /ɪnˈsɜːt/ | 插入到 | 增一行 |
| VALUES | 歪-柳斯 /ˈvæljuːz/ | 值 | 给每列填的值 |
| UPDATE | 阿普-戴特 /ʌpˈdeɪt/ | 更新 | 改行 |
| SET | 塞特 /set/ | 设置成 | 改成什么 |
| DELETE | 迪-利特 /dɪˈliːt/ | 删除 | 删行 |
| CREATE TABLE | 克瑞-埃特 /kriˈeɪt/ | 创建表 | 建表 |
| PRIMARY KEY | 普莱-么瑞 基 /ˈpraɪməri kiː/ | 主键 | 唯一编号 |
| GROUP BY | 格鲁普 拜 | 按…分组 | 分组统计 |
| ORDER BY | 奥-德 拜 | 按…排序 | 排序 |
| LIMIT | 利-米特 /ˈlɪmɪt/ | 限制 | 只要前几条 |
| JOIN | 卓因 /dʒɔɪn/ | 连接 | 把多张表拼起来 |
| COMMIT | 克-米特 /kəˈmɪt/ | 提交 | 把改动真正写进磁盘 |
| ROLLBACK | 柔-拜克 /ˈrəʊlbæk/ | 回滚 | 撤销没提交的改动 |
| INDEX | 因-戴克斯 /ˈɪndeks/ | 索引 | 目录 |
| NULL | 那尔 /nʌl/ | 空值 | 没填 |

## 数学小课堂：本课只用得到 5 种算术（不用怕，全是小学的）

1. **百分比**：百分之几 = 分子 ÷ 分母 × 100。例：8 ÷ 20 = 0.4 → 40%。
2. **平均数**：总和 ÷ 个数。例：好评 20 条共 315 字 → 315 ÷ 20 = 15.75 字。
3. **分数约分**：8/20 上下同除以 4 得 2/5；记分数比记小数更不容易错。
4. **对数（只用到一个）**：log2(100000) 问的是「2 的几次方等于 100000」。2^10 = 1024，2^16 = 65536，2^17 = 131072，所以答案在 16 和 17 之间（16.61），向上取整 17。它解释「为什么 10 万行查一个人只要翻 17 次目录」。
5. **单位换算**：1 秒 = 1000 毫秒 = 1,000,000 微秒；1 MB = 1024 KB。

后面第 9 步会把这 5 种算术逐段用 `Fraction` 精确算一遍，这里先混个脸熟。

---

## 第 1 步：先看 CSV 到底哪里不够用（约 8 分钟）

### 这一步解决什么问题

不讲「数据库更高级」这种空话。先用第 18 课的 40 条标注留言（好评 20 / 差评 20），拿纯 Python + CSV 回答 4 个真实问题，并把答案记下来当「标准答案」——后面 SQL 写出来必须和它一个数字不差。

### 新增或改动了什么

- 新增 `day38_baseline.py`：读 CSV → 4 段循环各回答一个问题 → 把 40 行复制成 50 万行量一次全表扫描。
- `csv.DictReader`：把每行变成字典，用列名取值（第 16 课用过）。
- `time.perf_counter()`：高精度秒表（第 37 课用过）。

### 验证点（看到这四行就算过）

- 好评 20 条、差评 20 条。
- 平均字数：好评 15.75 字（315 ÷ 20）、差评 19.05 字（381 ÷ 20）、全部 17.40 字（696 ÷ 40）。
- 提到「退款」共 8 条，8 条全是差评（占差评 40.0%）。
- 最长的 3 条差评：001（31 字）、009（30 字）、006（24 字）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_baseline.py —— 第 38 课·第 1 站：先看「用 CSV 手工统计」有多费劲

本课要解决什么问题？
    40 条标注留言存在 CSV 里（第 18 课做的）。想回答「好评几条、差评几条、平均多少字、
    差评里有多少条提到退款」——每换一个问题，就得重写一段 for 循环 + if 判断。

本脚本做两件事：
    1. 用纯 Python 把 4 个问题各写一遍，拿到「标准答案」（后面用 SQL 复现，数字必须一致）
    2. 量一下：读 40 行 CSV 很快，但如果 10 万行、每换一个问题都要全表扫一遍呢？

用法：
    python day38_baseline.py
"""
import csv
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")


def load_rows(path=CSV_PATH):
    """读 CSV：utf-8-sig 吃掉 BOM（第 18 课踩过的坑），newline="" 交给 csv 模块处理换行"""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def main():
    t0 = time.perf_counter()
    rows = load_rows()
    read_ms = (time.perf_counter() - t0) * 1000

    print("=" * 64)
    print("一、CSV 基线：40 条标注留言（第 18 课的语料）")
    print("=" * 64)
    print("文件：%s" % os.path.basename(CSV_PATH))
    print("行数：%d ｜ 字段：%s ｜ 读取耗时：%.2f 毫秒" % (
        len(rows), list(rows[0].keys()), read_ms))
    print("第一条：%s ｜ %s ｜ %s" % (rows[0]["编号"], rows[0]["留言"], rows[0]["标签"]))

    # ---------- 问题 1：好评几条、差评几条 ----------
    # 每换一个问题，就要重写一段循环 —— 这就是 CSV 方案的麻烦之处
    good = 0
    bad = 0
    for r in rows:
        if r["标签"] == "好评":
            good += 1
        elif r["标签"] == "差评":
            bad += 1
    print()
    print("问题 1：各标签条数 → 好评 %d 条 ｜ 差评 %d 条" % (good, bad))

    # ---------- 问题 2：平均每条多少字（按标签分开） ----------
    good_len = 0
    bad_len = 0
    for r in rows:
        n = len(r["留言"])
        if r["标签"] == "好评":
            good_len += n
        else:
            bad_len += n
    print("问题 2：平均字数 → 好评 %.2f 字（%d 字 ÷ %d 条）｜ 差评 %.2f 字（%d 字 ÷ %d 条）" % (
        good_len / good, good_len, good, bad_len / bad, bad_len, bad))
    all_len = good_len + bad_len
    print("        全部 %.2f 字（%d 字 ÷ %d 条）" % (all_len / len(rows), all_len, len(rows)))

    # ---------- 问题 3：差评里有多少条提到「退款」 ----------
    refund_total = 0
    refund_bad = 0
    for r in rows:
        if "退款" in r["留言"]:
            refund_total += 1
            if r["标签"] == "差评":
                refund_bad += 1
    print("问题 3：提到「退款」→ 共 %d 条，其中差评 %d 条（占差评 %.1f%%）" % (
        refund_total, refund_bad, refund_bad / bad * 100))

    # ---------- 问题 4：最长的 3 条差评 ----------
    bad_rows = []
    for r in rows:
        if r["标签"] == "差评":
            bad_rows.append(r)
    bad_rows.sort(key=lambda r: len(r["留言"]), reverse=True)
    print("问题 4：最长的 3 条差评")
    for r in bad_rows[:3]:
        print("        %s ｜ %d 字 ｜ %s" % (r["编号"], len(r["留言"]), r["留言"]))

    # ---------- 麻烦账：4 个问题 = 4 段各写各的循环 ----------
    print()
    print("=" * 64)
    print("二、麻烦账：为什么 CSV 撑不住")
    print("=" * 64)
    print("① 每换一个问题就要重写一段 for 循环 + if 判断（本脚本已写 4 段）")
    print("② 问题 4 的排序要自己写 sort + lambda，分页（第 2 页）还得自己切片")
    print("③ 两个问题要交叉统计（差评 × 是否提到退款）→ 要写两层字典，容易写错")
    print("④ 改一条数据：要整表重写 CSV；两个人同时改：后写的把先写的覆盖")
    print("⑤ 50 万行时每个问题都要从头扫到尾：下面实测全表扫一遍的代价")

    # ---------- 规模实验：把 40 行复制成 10 万行，量一次全表扫描 ----------
    N = 500_000
    big = []
    i = 0
    while len(big) < N:
        r = rows[i % len(rows)]
        big.append(r)
        i += 1
    t0 = time.perf_counter()
    hit = 0
    for r in big:
        if "退款" in r["留言"]:
            hit += 1
    scan_ms = (time.perf_counter() - t0) * 1000
    print()
    print("规模实验：%d 行（40 条 × 12500 份）纯 Python 全表扫「退款」" % N)
    print("  命中 %d 行 ｜ 扫描耗时 %.1f 毫秒（每换一个问题都要再扫一遍）" % (hit, scan_ms))
    print("  注意：50 万行扫一遍几十毫秒看着不快，但每换一个问题都要重扫，而且没有「按编号直接取」的捷径")
    print()
    print("本课结论预告：SQLite 把「数据 + 索引 + 查询语言」装进一个文件，")
    print("  同样 4 个问题各写 1 行 SQL；50 万行按手机号查人，建索引后从全表扫变成直接定位。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、CSV 基线：40 条标注留言（第 18 课的语料）
================================================================
文件：标注留言.csv
行数：40 ｜ 字段：['编号', '留言', '标签'] ｜ 读取耗时：0.21 毫秒
第一条：001 ｜ 团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。 ｜ 差评

问题 1：各标签条数 → 好评 20 条 ｜ 差评 20 条
问题 2：平均字数 → 好评 15.75 字（315 字 ÷ 20 条）｜ 差评 19.05 字（381 字 ÷ 20 条）
        全部 17.40 字（696 字 ÷ 40 条）
问题 3：提到「退款」→ 共 8 条，其中差评 8 条（占差评 40.0%）
问题 4：最长的 3 条差评
        001 ｜ 31 字 ｜ 团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。
        009 ｜ 30 字 ｜ 配送太慢了，说好五点到的，七点才到，饭都凉了。下次不敢买了。
        006 ｜ 24 字 ｜ 苹果收到了，包装破了，苹果压坏了三个，申请退款。

================================================================
二、麻烦账：为什么 CSV 撑不住
================================================================
① 每换一个问题就要重写一段 for 循环 + if 判断（本脚本已写 4 段）
② 问题 4 的排序要自己写 sort + lambda，分页（第 2 页）还得自己切片
③ 两个问题要交叉统计（差评 × 是否提到退款）→ 要写两层字典，容易写错
④ 改一条数据：要整表重写 CSV；两个人同时改：后写的把先写的覆盖
⑤ 50 万行时每个问题都要从头扫到尾：下面实测全表扫一遍的代价

规模实验：500000 行（40 条 × 12500 份）纯 Python 全表扫「退款」
  命中 100000 行 ｜ 扫描耗时 26.3 毫秒（每换一个问题都要再扫一遍）
  注意：50 万行扫一遍几十毫秒看着不快，但每换一个问题都要重扫，而且没有「按编号直接取」的捷径

本课结论预告：SQLite 把「数据 + 索引 + 查询语言」装进一个文件，
  同样 4 个问题各写 1 行 SQL；50 万行按手机号查人，建索引后从全表扫变成直接定位。
```

### 代码拆解

| 代码 | 它在干什么 | 为什么这么写 |
|---|---|---|
| `open(path, encoding="utf-8-sig", newline="")` | 读 CSV | `utf-8-sig` 吃掉文件开头的 BOM（第 18 课踩过的坑）；`newline=""` 让 `csv` 模块自己处理换行 |
| `csv.DictReader(f)` | 每行变字典 | 之后能用 `r["标签"]` 这种看得懂的名字取值 |
| 4 段 `for r in rows:` | 分别回答问题 1~4 | **重点不是这 4 段写得对不对，而是「每换一个问题就要再写一段」** |
| `bad_rows.sort(key=lambda r: len(r["留言"]), reverse=True)` | 按字数从长到短排 | 第 4 个问题就要自己写排序 + lambda；要分页还得自己切片 |
| `while len(big) < N: big.append(...)` | 把 40 行复制成 50 万行 | 模拟数据量变大后的样子 |
| `for r in big: if "退款" in r["留言"]` | 纯 Python 全表扫一遍 | 实测 28.3 毫秒 / 50 万行；每换一个问题都要重扫一遍 |

### 本步结论：CSV 的 5 笔麻烦账

1. **换问题 = 重写循环**：4 个问题写了 4 段各不相同的循环，代码越堆越长。
2. **排序、分页、交叉统计都要手写**：两层字典统计「差评 × 是否提到退款」很容易写错。
3. **改一条要整表重写**：CSV 没有「只改第 6 行」这回事。
4. **两个人同时改会互相覆盖**：没有锁，也没有「提交 / 回滚」。
5. **规模大了只能全表扫**：50 万行扫一遍 28 毫秒看着不快，但每个问题都要重扫，而且没有「按编号直接取」的捷径。

记住这 5 笔账。下面每一步，都是数据库对这 5 笔账的逐条回答。

---

## 第 2 步：最小闭环——建库、建表、插 4 行、查回来（约 10 分钟）

### 这一步解决什么问题

先不管「快不快、能不能分组」，先把数据库最核心的循环跑通：**打开文件 → 建一张表 → 插数据 → 提交 → 查回来**。看到数据原样回来，你就拥有了第一个能用的数据库。

### 新增或改动了什么

- 新增 `day38_create.py`：用 `sqlite3` 建 `教学库38.db`，建 `学生` 表（4 列），插 3 行 + 1 行用默认值，`SELECT` 查回 4 行。
- `sqlite3.connect(路径)`：打开（或新建）数据库文件，返回连接对象。
- `conn.cursor()`：拿一个游标，`cur.execute()` 跑 SQL、`fetchall()` / `fetchone()` 拿结果。
- `conn.commit()`：把改动真正写进磁盘；不提交就关连接 = 白干。
- `PRAGMA table_info(表名)`：查看表结构（<mark class="term-hl">SQLite</mark> 特有的说明书）。
- `sqlite_master`：SQLite 自带的目录表，记录库里有哪几张表。

### 验证点（看到这四行就算过）

- 刚 `connect` 后文件存在但 0 字节；`commit()` 后变成 **12288 字节**（SQLite 按页分配，一页 4096 字节，3 页）。
- 表结构 4 列：学号 TEXT 主键、姓名 TEXT 非空、年龄 INTEGER、城市 TEXT 默认 `'未知'`。
- 查回 4 行：S001 王小明 28 杭州 / S002 李小红 34 成都 / S003 赵小刚 22 杭州 / S004 钱小美 41 未知。
- 第 4 行没给城市，默认值 `'未知'` 自动填上。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_create.py —— 第 38 课·第 2 站：最小闭环「建库 → 建表 → 插 3 行 → 查回来」

最小可验证闭环：
    connect() 打开文件 → CREATE TABLE 建表 → INSERT 3 行 → commit 落盘 → SELECT 查回来打印。
    看到 3 行数据原样回来，就算跑通；后面的事务、索引、JOIN 都是在这个闭环上加东西。

用法：
    python day38_create.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "教学库38.db")


def main():
    # 每次从零开始：先删掉上次的库文件，保证输出可复现
    if os.path.exists(DB):
        os.remove(DB)

    print("=" * 64)
    print("一、打开数据库文件：connect")
    print("=" * 64)
    print("底层 SQLite 引擎版本：sqlite_version =", sqlite3.sqlite_version)
    print("（sqlite3.version 已弃用，3.14 将删除；看引擎版本只用 sqlite_version）")
    print("库文件路径：%s" % DB)

    # connect(路径)：文件不存在就新建；存在就打开。此时磁盘上还没有真正写入内容
    conn = sqlite3.connect(DB)
    cur = conn.cursor()          # 游标：真正替你跑 SQL、拿结果的「手」
    print("刚 connect 后库文件存在吗？%s ｜ 大小 %d 字节" % (
        os.path.exists(DB), os.path.getsize(DB) if os.path.exists(DB) else -1))

    print()
    print("=" * 64)
    print("二、建表：CREATE TABLE（表结构 = 列名 + 类型 + 约束）")
    print("=" * 64)
    # IF NOT EXISTS：表已存在就不报错（第一次建库可加可不加，养成习惯）
    cur.execute("""
        CREATE TABLE IF NOT EXISTS 学生 (
            学号 TEXT PRIMARY KEY,      -- 主键：唯一标识一行，不许重复、不许为空
            姓名 TEXT NOT NULL,         -- 非空：每行必须有名字
            年龄 INTEGER,               -- 整数；允许为空
            城市 TEXT DEFAULT '未知'    -- 默认值：插入时不给就用它
        )
    """)
    conn.commit()
    print("CREATE TABLE 学生 执行完毕 ｜ rowcount =", cur.rowcount)

    # PRAGMA table_info(表名)：查看表结构（SQLite 特有的「表结构说明书」）
    print()
    print("表结构 PRAGMA table_info(学生)：")
    print("  cid | name | type    | notnull | dflt_value | pk")
    for row in cur.execute("PRAGMA table_info(学生)").fetchall():
        print("  %-3d | %-4s | %-7s | %-7d | %-10s | %d" % (
            row[0], row[1], row[2], row[3], str(row[4]), row[5]))

    # sqlite_master：SQLite 自带的「目录表」，记录库里有哪些表
    tables = cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    print("库里现有的表：", [t[0] for t in tables])

    print()
    print("=" * 64)
    print("三、插入 3 行：INSERT INTO ... VALUES (?, ?, ?, ?)")
    print("=" * 64)
    # 参数化：SQL 里写 ? 占位，真实值作为第二个参数传进去（防注入、防引号转义麻烦）
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S001", "王小明", 28, "杭州"))
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S002", "李小红", 34, "成都"))
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S003", "赵小刚", 22, "杭州"))
    print("插完 3 行，还没 commit：lastrowid =", cur.lastrowid, "｜ rowcount =", cur.rowcount)

    # 第 4 行：不给「城市」，看 DEFAULT 生效
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄) VALUES (?, ?, ?)",
                ("S004", "钱小美", 41))
    print("第 4 行没给城市 → 查回来是：",
          cur.execute("SELECT 城市 FROM 学生 WHERE 学号='S004'").fetchone()[0])

    # commit：把改动真正写进磁盘文件。不 commit 就关连接 = 白干（后面报错课会现场演示）
    conn.commit()
    print("commit 完毕 ｜ 库文件大小 %d 字节" % os.path.getsize(DB))

    print()
    print("=" * 64)
    print("四、查回来：SELECT ... FROM ... ORDER BY ...")
    print("=" * 64)
    rows = cur.execute("SELECT 学号, 姓名, 年龄, 城市 FROM 学生 ORDER BY 学号").fetchall()
    print("SELECT 返回类型：", type(rows).__name__, "｜ 每行类型：", type(rows[0]).__name__)
    print("学号   | 姓名   | 年龄 | 城市")
    for r in rows:
        print("%-6s | %-5s | %-4d | %s" % (r[0], r[1], r[2], r[3]))
    print("共 %d 行" % len(rows))

    # 条件查询：WHERE 过滤 + 参数化
    hz = cur.execute("SELECT 姓名, 年龄 FROM 学生 WHERE 城市 = ? ORDER BY 年龄",
                     ("杭州",)).fetchall()
    print("杭州的学生（按年龄升序）：", hz)
    cnt = cur.execute("SELECT COUNT(*) FROM 学生").fetchone()[0]
    print("COUNT(*) =", cnt, "｜ 类型：", type(cnt).__name__)

    # 关连接：先关游标再关连接（顺序反了游标会失效，报错课演示）
    cur.close()
    conn.close()
    print("连接已关闭 ｜ 库文件最终大小 %d 字节" % os.path.getsize(DB))
    print()
    print("闭环验证：4 行数据（3 行显式 + 1 行默认值）已落盘，重新打开也能查到。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、打开数据库文件：connect
================================================================
底层 SQLite 引擎版本：sqlite_version = 3.53.1
（sqlite3.version 已弃用，3.14 将删除；看引擎版本只用 sqlite_version）
库文件路径：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\教学库38.db
刚 connect 后库文件存在吗？True ｜ 大小 0 字节

================================================================
二、建表：CREATE TABLE（表结构 = 列名 + 类型 + 约束）
================================================================
CREATE TABLE 学生 执行完毕 ｜ rowcount = -1

表结构 PRAGMA table_info(学生)：
  cid | name | type    | notnull | dflt_value | pk
  0   | 学号   | TEXT    | 0       | None       | 1
  1   | 姓名   | TEXT    | 1       | None       | 0
  2   | 年龄   | INTEGER | 0       | None       | 0
  3   | 城市   | TEXT    | 0       | '未知'       | 0
库里现有的表： ['学生']

================================================================
三、插入 3 行：INSERT INTO ... VALUES (?, ?, ?, ?)
================================================================
插完 3 行，还没 commit：lastrowid = 3 ｜ rowcount = 1
第 4 行没给城市 → 查回来是： 未知
commit 完毕 ｜ 库文件大小 12288 字节

================================================================
四、查回来：SELECT ... FROM ... ORDER BY ...
================================================================
SELECT 返回类型： list ｜ 每行类型： tuple
学号   | 姓名   | 年龄 | 城市
S001   | 王小明   | 28   | 杭州
S002   | 李小红   | 34   | 成都
S003   | 赵小刚   | 22   | 杭州
S004   | 钱小美   | 41   | 未知
共 4 行
杭州的学生（按年龄升序）： [('赵小刚', 22), ('王小明', 28)]
COUNT(*) = 4 ｜ 类型： int
连接已关闭 ｜ 库文件最终大小 12288 字节

闭环验证：4 行数据（3 行显式 + 1 行默认值）已落盘，重新打开也能查到。
```

### 代码拆解：每一句在数据库里对应什么

| Python 代码 | 对应 SQL / 概念 | 大白话解释 |
|---|---|---|
| `sqlite3.connect(DB)` | 打开数据库连接 | 文件不存在就新建（0 字节）；存在就打开。此时还没真正写盘 |
| `conn.cursor()` | 游标 | 你的「手」：`execute` 发指令，`fetchall` 把结果端回来 |
| `CREATE TABLE IF NOT EXISTS 学生 (...)` | DDL 建表语句 | `IF NOT EXISTS` = 表已存在就别报错；括号里每行是「列名 + 类型 + 约束」 |
| `学号 TEXT PRIMARY KEY` | 主键约束 | 唯一标识一行：不许重复、不许为空（SQLite 里主键列不允许 NULL） |
| `姓名 TEXT NOT NULL` | 非空约束 | 每行必须有姓名，插 `None` 会报 `IntegrityError` |
| `城市 TEXT DEFAULT '未知'` | 默认值 | 插入时不给这一列，就自动填 `'未知'` |
| `cur.execute("INSERT ... VALUES (?, ?, ?, ?)", (...))` | DML 插入 | `?` 是占位符，真实值放在第二个参数元组里（**参数化**，防注入） |
| `cur.lastrowid` | 最后插入行的 rowid | 自增主键时能拿到刚生成的编号（后面订单表会用到） |
| `cur.rowcount` | 上一条语句影响的行数 | 插入成功是 1；`CREATE TABLE` 是 -1（不适用） |
| `conn.commit()` | 提交事务 | 把内存里的改动写进磁盘文件；**不 commit 直接 close，改动就没了** |
| `cur.execute("SELECT ...").fetchall()` | 查询 | 返回列表，每行默认是一个元组（tuple） |
| `fetchone()` | 取一行 | 没有更多行时返回 `None` |
| `PRAGMA table_info(学生)` | 表结构查询 | 每行 6 个字段：cid / name / type / notnull / dflt_value / pk |
| `SELECT name FROM sqlite_master WHERE type='table'` | 查目录 | 看库里有哪些表（`sqlite_sequence` 是自增主键用的内部表） |
| `cur.close()` → `conn.close()` | 关闭 | 先关游标再关连接；反过来游标会失效 |

### 表结构三件套：列名、类型、约束

SQLite 只有 5 种「类型亲和性」（storage class，存储类别），比别的数据库简单得多：

| 声明类型 | 存什么 | 例子 | 生活化 |
|---|---|---|---|
| `INTEGER` | 整数 | 28、1000、-5 | 人数、余额、分数 |
| `REAL` | 小数（浮点） | 59.9、128.0 | 金额、价格 |
| `TEXT` | 文字（UTF-8） | `'王小明'`、`'S001'` | 姓名、编号、留言 |
| `BLOB` | 二进制原样存 | 图片、文件字节 | 少用 |
| `NULL` | 空值 | 没填的格子 | 「不知道 / 没填」 |

> **记住**：SQLite 是「动态类型」——列上写 `INTEGER` 但它不强制拒绝文字（除非你加 `STRICT` 表）。所以**真正帮你挡脏数据的是约束**（PRIMARY KEY / NOT NULL / UNIQUE / CHECK / FOREIGN KEY），不是类型。这也是为什么第 3 步要专门练约束。

### 常见约束速查（本课全部会用到）

| 约束 | 写法 | 拦什么 | 报错关键词 |
|---|---|---|---|
| 主键 | `学号 TEXT PRIMARY KEY` | 重复、为空 | `UNIQUE constraint failed` |
| 唯一 | `手机号 TEXT UNIQUE` | 重复（允许多个 NULL） | `UNIQUE constraint failed` |
| 非空 | `姓名 TEXT NOT NULL` | 插 NULL | `NOT NULL constraint failed` |
| 检查 | `金额 REAL CHECK (金额 > 0)` | 不满足条件 | `CHECK constraint failed` |
| 默认 | `状态 TEXT DEFAULT '待付款'` | 不给值时自动填 | 不报错，自动补 |
| 外键 | `留言编号 TEXT REFERENCES 留言(编号)` | 指向不存在的行 | `FOREIGN KEY constraint failed` |
| 自增 | `单号 INTEGER PRIMARY KEY AUTOINCREMENT` | 自动编号 1,2,3… | 不报错 |

---

## 第 3 步：增删改查（CRUD）——四句话 + 一条安全底线（约 12 分钟）

### 这一步解决什么问题

数据库的日常就是四件事：**增（INSERT）、查（SELECT）、改（UPDATE）、删（DELETE）**，合称 CRUD（Create / Read / Update / Delete）。这一步用一家小店的「订单表」把四句话各跑一遍，并且现场演示：**为什么 SQL 里绝不能把用户输入直接拼进字符串**。

### 新增或改动了什么

- 新增 `day38_crud.py`：建 `小店38.db` 的 `订单` 表，`executemany` 一次插 6 行 + 单条插 1 行 → 查 → 改 → 删 → 演示 SQL 注入。
- `executemany(sql, 列表)`：一次插多行，列表里每个元素是一个元组。
- `AUTOINCREMENT`：自增主键，不用手写单号。
- `ORDER BY ... DESC` / `LIMIT n` / `LIKE '%送%'`：排序、取前几条、模糊匹配。
- `conn.row_factory = sqlite3.Row`：让每行能按列名取值（像字典）。
- `?` 占位符 vs 字符串拼接：同一条查询，两种写法的结果天差地别。

### 验证点（看到这几行就算过）

- `executemany` 插入 6 行 `rowcount = 6`；单条插「孙七 66.0」`lastrowid = 7`，状态默认「待付款」。
- 全部 7 单金额合计 **443.10 元**；已付款 3 单（128.00 / 88.80 / 35.50）。
- `UPDATE` 改 #1 → `rowcount = 1`；批量改已付款 → `rowcount = 3`，改后已发货 4 / 待付款 2 / 已取消 1。
- `DELETE` 删已取消 1 单 → 剩 **6 单**（金额合计变成 423.20 元）。
- 危险拼接：输入 `张三' OR '1'='1` → 返回 **6 行（全表被拖出）**；参数化写法 → **0 行**。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_crud.py —— 第 38 课·第 3 站：增删改查（CRUD）四句话 + 参数化防注入

CRUD 是数据库的全部日常：
    C 增 INSERT INTO 表 (列...) VALUES (?, ...)
    R 查 SELECT 列 FROM 表 WHERE 条件 ORDER BY 列 LIMIT n
    U 改 UPDATE 表 SET 列 = ? WHERE 条件
    D 删 DELETE FROM 表 WHERE 条件

本脚本用一家小店的「订单表」把这四句话各跑一遍，并现场对比：
    字符串拼接 SQL（危险：一行输入就能把全表拖出来） vs 参数化 ? 占位（安全）。

用法：
    python day38_crud.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "小店38.db")


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    print("=" * 64)
    print("一、建表：约束写进表结构，脏数据从源头拦住")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 订单 (
            单号 INTEGER PRIMARY KEY AUTOINCREMENT,   -- 自增主键：不写也会自动编号 1,2,3...
            客户 TEXT NOT NULL,                       -- 必须有客户名
            金额 REAL NOT NULL CHECK (金额 > 0),      -- 金额必须大于 0
            状态 TEXT NOT NULL DEFAULT '待付款',       -- 不给就用默认值
            备注 TEXT                                 -- 允许为空（NULL）
        )
    """)
    print("表「订单」已建好：单号(自增主键) / 客户 / 金额(CHECK>0) / 状态(默认待付款) / 备注(可空)")

    print()
    print("=" * 64)
    print("二、C 增：executemany 一次插 6 行")
    print("=" * 64)
    orders = [
        ("张三", 59.9, "待付款", None),
        ("李四", 128.0, "已付款", "加急"),
        ("张三", 35.5, "已付款", None),
        ("王五", 19.9, "已取消", "拍错了"),
        ("李四", 88.8, "已付款", "周末送"),
        ("赵六", 45.0, "待付款", None),
    ]
    cur.executemany(
        "INSERT INTO 订单 (客户, 金额, 状态, 备注) VALUES (?, ?, ?, ?)", orders)
    conn.commit()
    print("executemany 插入 %d 行 ｜ rowcount = %d" % (len(orders), cur.rowcount))

    # 单条插入：拿 lastrowid 看自增编号
    cur.execute("INSERT INTO 订单 (客户, 金额) VALUES (?, ?)", ("孙七", 66.0))
    print("单条插入「孙七 66.0」→ lastrowid = %d（第 7 号）｜ 状态默认 = %s" % (
        cur.lastrowid, cur.execute("SELECT 状态 FROM 订单 WHERE 单号=?", (cur.lastrowid,)).fetchone()[0]))
    conn.commit()

    print()
    print("=" * 64)
    print("三、R 查：SELECT + WHERE + ORDER BY + LIMIT")
    print("=" * 64)
    total = cur.execute("SELECT COUNT(*), ROUND(SUM(金额), 2) FROM 订单").fetchone()
    print("全部订单：%d 单 ｜ 金额合计 %.2f 元" % (total[0], total[1]))

    rows = cur.execute(
        "SELECT 单号, 客户, 金额, 状态 FROM 订单 WHERE 状态 = ? ORDER BY 金额 DESC",
        ("已付款",)).fetchall()
    print("已付款订单（金额从高到低）：")
    for r in rows:
        print("  #%d %s %.2f 元 %s" % r)

    top2 = cur.execute(
        "SELECT 客户, 金额 FROM 订单 ORDER BY 金额 DESC LIMIT 2").fetchall()
    print("金额最高的 2 单（LIMIT 2）：", top2)
    like = cur.execute(
        "SELECT 单号, 备注 FROM 订单 WHERE 备注 LIKE ? ORDER BY 单号", ("%送%",)).fetchall()
    print("备注里带「送」字的订单（LIKE）：", like)

    # row_factory = sqlite3.Row：让每行能按列名取值，像字典一样好读
    conn.row_factory = sqlite3.Row
    cur2 = conn.cursor()
    r = cur2.execute("SELECT 单号, 客户, 金额 FROM 订单 WHERE 单号 = 2").fetchone()
    print("Row 工厂：r['客户'] = %s ｜ r['金额'] = %s ｜ r[0] = %s" % (r["客户"], r["金额"], r[0]))
    conn.row_factory = None   # 演示完恢复默认（默认每行是 tuple）

    print()
    print("=" * 64)
    print("四、U 改：UPDATE ... SET ... WHERE（WHERE 写漏 = 全表被改）")
    print("=" * 64)
    cur.execute("UPDATE 订单 SET 状态 = ? WHERE 单号 = ?", ("已发货", 1))
    print("把 #1 改为已发货 → rowcount = %d（只影响 1 行）" % cur.rowcount)
    cur.execute("UPDATE 订单 SET 状态 = ? WHERE 状态 = ?", ("已发货", "已付款"))
    print("把所有「已付款」改为「已发货」→ rowcount = %d" % cur.rowcount)
    conn.commit()
    print("改后各状态数量：", cur.execute(
        "SELECT 状态, COUNT(*) FROM 订单 GROUP BY 状态 ORDER BY COUNT(*) DESC").fetchall())

    print()
    print("=" * 64)
    print("五、D 删：DELETE FROM ... WHERE（先 SELECT 确认再删）")
    print("=" * 64)
    to_del = cur.execute("SELECT 单号, 客户, 状态 FROM 订单 WHERE 状态 = ?",
                         ("已取消",)).fetchall()
    print("准备删除的订单（先查出来看一眼）：", to_del)
    cur.execute("DELETE FROM 订单 WHERE 状态 = ?", ("已取消",))
    conn.commit()
    print("DELETE 完毕 → rowcount = %d ｜ 剩余 %d 单" % (
        cur.rowcount, cur.execute("SELECT COUNT(*) FROM 订单").fetchone()[0]))

    print()
    print("=" * 64)
    print("六、安全：字符串拼接 vs 参数化（同一句 SQL，两种写法）")
    print("=" * 64)
    evil = "张三' OR '1'='1"
    # 危险写法：把用户输入直接拼进 SQL 字符串
    bad_sql = "SELECT 单号, 客户 FROM 订单 WHERE 客户 = '" + evil + "'"
    print("危险写法拼出来的 SQL：")
    print("  " + bad_sql)
    bad_rows = cur.execute(bad_sql).fetchall()
    print("  返回 %d 行（全表被拖出来！输入里的 ' 提前闭合了引号，OR '1'='1' 恒真）" % len(bad_rows))

    # 正确写法：SQL 用 ? 占位，输入永远只当「值」，不当「指令」
    good_rows = cur.execute("SELECT 单号, 客户 FROM 订单 WHERE 客户 = ?", (evil,)).fetchall()
    print("参数化写法：同样输入 → 返回 %d 行（把整串当成一个客户名去找，找不到）" % len(good_rows))
    normal = cur.execute("SELECT 单号, 客户 FROM 订单 WHERE 客户 = ?", ("张三",)).fetchall()
    print("参数化查正常输入「张三」→ %d 行：%s" % (len(normal), [tuple(x) for x in normal]))

    cur.close()
    conn.close()
    print()
    print("CRUD 小结：增 INSERT / 查 SELECT / 改 UPDATE / 删 DELETE；")
    print("  UPDATE 和 DELETE 永远先写 WHERE，并且先 SELECT 确认影响范围；所有输入一律用 ? 占位。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、建表：约束写进表结构，脏数据从源头拦住
================================================================
表「订单」已建好：单号(自增主键) / 客户 / 金额(CHECK>0) / 状态(默认待付款) / 备注(可空)

================================================================
二、C 增：executemany 一次插 6 行
================================================================
executemany 插入 6 行 ｜ rowcount = 6
单条插入「孙七 66.0」→ lastrowid = 7（第 7 号）｜ 状态默认 = 待付款

================================================================
三、R 查：SELECT + WHERE + ORDER BY + LIMIT
================================================================
全部订单：7 单 ｜ 金额合计 443.10 元
已付款订单（金额从高到低）：
  #2 李四 128.00 元 已付款
  #5 李四 88.80 元 已付款
  #3 张三 35.50 元 已付款
金额最高的 2 单（LIMIT 2）： [('李四', 128.0), ('李四', 88.8)]
备注里带「送」字的订单（LIKE）： [(5, '周末送')]
Row 工厂：r['客户'] = 李四 ｜ r['金额'] = 128.0 ｜ r[0] = 2

================================================================
四、U 改：UPDATE ... SET ... WHERE（WHERE 写漏 = 全表被改）
================================================================
把 #1 改为已发货 → rowcount = 1（只影响 1 行）
把所有「已付款」改为「已发货」→ rowcount = 3
改后各状态数量： [('已发货', 4), ('待付款', 2), ('已取消', 1)]

================================================================
五、D 删：DELETE FROM ... WHERE（先 SELECT 确认再删）
================================================================
准备删除的订单（先查出来看一眼）： [(4, '王五', '已取消')]
DELETE 完毕 → rowcount = 1 ｜ 剩余 6 单

================================================================
六、安全：字符串拼接 vs 参数化（同一句 SQL，两种写法）
================================================================
危险写法拼出来的 SQL：
  SELECT 单号, 客户 FROM 订单 WHERE 客户 = '张三' OR '1'='1'
  返回 6 行（全表被拖出来！输入里的 ' 提前闭合了引号，OR '1'='1' 恒真）
参数化写法：同样输入 → 返回 0 行（把整串当成一个客户名去找，找不到）
参数化查正常输入「张三」→ 2 行：[(1, '张三'), (3, '张三')]

CRUD 小结：增 INSERT / 查 SELECT / 改 UPDATE / 删 DELETE；
  UPDATE 和 DELETE 永远先写 WHERE，并且先 SELECT 确认影响范围；所有输入一律用 ? 占位。
```

### 代码拆解

| 代码 | 作用 | 要点 |
|---|---|---|
| `单号 INTEGER PRIMARY KEY AUTOINCREMENT` | 自增主键 | 插入时不写单号，SQLite 自动给 1,2,3…；`lastrowid` 能拿到刚生成的号 |
| `金额 REAL NOT NULL CHECK (金额 > 0)` | 金额必须大于 0 | 想插 -5 会被当场拦下（第 10 步坑 6） |
| `状态 TEXT NOT NULL DEFAULT '待付款'` | 默认状态 | 插入时只给客户和金额，状态自动填「待付款」 |
| `executemany(sql, orders)` | 批量插入 | `orders` 是「元组的列表」，每个元组对应 4 个 `?` |
| `WHERE 状态 = ? ORDER BY 金额 DESC` | 条件 + 排序 | 先筛行，再按金额从高到低排 |
| `ORDER BY 金额 DESC LIMIT 2` | Top-N | 取金额最高的 2 单；分页时配合 `LIMIT 2 OFFSET 2` 取第 2 页 |
| `WHERE 备注 LIKE '%送%'` | 包含匹配 | `%` 代表任意多个字符；`_` 代表 1 个字符 |
| `conn.row_factory = sqlite3.Row` | 行变「可按名取值」 | `r["客户"]` 比 `r[1]` 好读；演示完记得恢复 `None` |
| `UPDATE ... SET 状态 = ? WHERE 单号 = ?` | 改指定行 | `rowcount = 1` 证明只改了 1 行 |
| `UPDATE ... WHERE 状态 = ?` | 批量改 | 影响 3 行；**WHERE 写漏 = 全表被改** |
| `DELETE FROM 订单 WHERE 状态 = ?` | 删行 | 先 `SELECT` 把要删的查出来看一眼，再删 |
| `"... WHERE 客户 = '" + evil + "'"` | 字符串拼接 | 输入里的 `'` 提前闭合引号，`OR '1'='1'` 恒真 → 全表泄露 |
| `"... WHERE 客户 = ?", (evil,)` | 参数化 | 输入永远只当「值」，不当「指令」→ 0 行 |

### SQL 语句的书写顺序 vs 执行顺序（先记这个，后面不迷路）

写 SQL 的顺序（人看的）：

```text
SELECT 列  FROM 表  WHERE 条件  GROUP BY 分组列  HAVING 组条件  ORDER BY 排序列  LIMIT 条数
```

数据库真正执行的顺序（机器走的）：

| 顺序 | 步骤 | 大白话 | 本课例子 |
|---|---|---|---|
| 1 | `FROM` | 先找到表，把数据搬出来 | `FROM 订单` |
| 2 | `WHERE` | 一行行筛，留下符合条件的行 | `WHERE 状态 = '已付款'` |
| 3 | `GROUP BY` | 把留下的行按某列分成几堆 | `GROUP BY 标签` |
| 4 | `HAVING` | 对「堆」再筛（整堆不要就扔掉） | `HAVING 次数 >= 5` |
| 5 | `SELECT` | 从每行 / 每堆里算出要显示的列 | `COUNT(*) AS 条数` |
| 6 | `ORDER BY` | 对结果排序 | `ORDER BY 金额 DESC` |
| 7 | `LIMIT` | 只取前几条 | `LIMIT 2` |

> **一句话记住**：**WHERE 筛行（分组前），HAVING 筛组（分组后）**。所以「按标签分组后只要条数 ≥ 5 的组」只能写 `HAVING`，写进 `WHERE` 会报错或逻辑不对。

### 安全底线：永远用 `?` 占位符

```python
# 错误（危险）：把输入拼进 SQL 字符串
cur.execute("SELECT * FROM 订单 WHERE 客户 = '" + name + "'")

# 正确（安全）：SQL 用 ? 占位，值单独传
cur.execute("SELECT * FROM 订单 WHERE 客户 = ?", (name,))
```

两个容易忽略的细节：

1. **参数要写成元组**：`(name,)` 末尾那个逗号不能省——`(name)` 只是加了括号的字符串，不是元组。只有一个参数时漏逗号会报 `ProgrammingError`。
2. **表名、列名不能用 `?` 占位**：占位符只能替代「值」。要动态选列，只能在代码里用白名单校验后拼接，绝不能直接把用户输入当列名。

### 小练习：把「金额最高的 2 单」换成「第 2 页」（先自己想，答案在下面）

题目：每页 2 条，按金额从高到低，取第 2 页（即第 3、4 名）。

**参考答案：**

```python
rows = cur.execute(
    "SELECT 单号, 客户, 金额 FROM 订单 ORDER BY 金额 DESC LIMIT 2 OFFSET 2"
).fetchall()
```

`OFFSET 2` = 跳过前 2 条。注意：**没有 `ORDER BY` 的 `LIMIT/OFFSET` 结果顺序不确定**，分页一定要带排序。

---

## 第 4 步：聚合——一句话替代一段循环（约 14 分钟）

### 这一步解决什么问题

第 1 步的 4 个问题各写了一段循环。这一步把 40 条留言装进 `留言统计38.db`，用 **`GROUP BY`（分组）+ 聚合函数（COUNT / SUM / AVG / MIN / MAX）** 把每个问题压成 1 句 SQL，并且要求结果和第 1 步逐项一致。

### 新增或改动了什么

- 新增 `day38_agg.py`：导入 40 条 → 7 组查询：分组计数与占比、字数统计、`LIKE` 找退款、`CASE WHEN` 交叉表、`HAVING` 筛组、`COUNT` 三兄弟对比、`ORDER BY + LIMIT`。
- 聚合函数：`COUNT` 数个数、`SUM` 求和、`AVG` 平均、`MIN` 最小、`MAX` 最大。
- `GROUP BY 列`：把行按这一列的值分成几堆，每堆算一个结果。
- `CASE WHEN 条件 THEN 值1 ELSE 值2 END`：SQL 里的 if / else。
- `HAVING`：分组之后再筛「堆」。
- `UNION ALL`：把几段查询结果上下拼起来（本课用来一次统计 8 个关键词）。

### 验证点（看到这几行就算过）

- 好评 20 条占 50.0%，差评 20 条占 50.0%。
- 字数：好评 315 字 / 平均 15.75 / 最短 10 / 最长 21；差评 381 字 / 平均 19.05 / 最短 14 / 最长 31；全部 696 字 / 平均 17.40。
- 提到「退款」的编号：002、004、006、008、011、029、037、040（共 8 条，全是差评）。
- 交叉表：好评 提到 0 / 未提 20；差评 提到 8 / 未提 12（占 40.0%）。
- 关键词命中 ≥ 5 次：团长 7、包装 6、配送 6、价格 5、新鲜 5、苹果 5。
- `COUNT(*) = 5`、`COUNT(x) = 4`、`COUNT(DISTINCT x) = 3`（演示表 1,1,2,NULL,3）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_agg.py —— 第 38 课·第 4 站：SQL 聚合（GROUP BY / COUNT / AVG / HAVING / CASE）

第 1 站用 Python 写了 4 段循环；本脚本把 40 条标注留言装进库，用 SQL 一句一句重做，
数字必须和第 1 站完全一致（后面自检脚本会逐项断言）。

重点：
    COUNT(*) 数行数；COUNT(列) 不数 NULL；COUNT(DISTINCT 列) 去重后数
    GROUP BY 分组；HAVING 对分组结果再筛选（WHERE 筛行，HAVING 筛组）
    CASE WHEN 在 SQL 里写 if/else；LIKE '%词%' 做包含匹配

用法：
    python day38_agg.py
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言统计38.db")


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,
            留言 TEXT NOT NULL,
            标签 TEXT NOT NULL
        )
    """)
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    conn.commit()
    print("已导入 %d 条留言到 留言统计38.db" % len(rows))

    print()
    print("=" * 64)
    print("一、GROUP BY：一句话替代第 1 站的问题 1")
    print("=" * 64)
    q = """
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1) AS 占比
        FROM 留言
        GROUP BY 标签
        ORDER BY 条数 DESC, 标签
    """
    print("SQL：按标签分组数条数 + 算占比")
    for 标签, 条数, 占比 in cur.execute(q):
        print("  %s ｜ %d 条 ｜ 占 %.1f%%" % (标签, 条数, 占比))
    print("（100.0 里的 .0 不能省：整数除整数在 SQLite 里会截成 0，乘 100.0 才变成小数）")

    print()
    print("=" * 64)
    print("二、AVG / SUM / MIN / MAX：一句话替代问题 2（平均字数）")
    print("=" * 64)
    q = """
        SELECT 标签, COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数,
               MIN(LENGTH(留言)) AS 最短, MAX(LENGTH(留言)) AS 最长
        FROM 留言
        GROUP BY 标签
        ORDER BY 标签
    """
    print("标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长")
    for r in cur.execute(q):
        print("  %s | %d | %d | %.2f | %d | %d" % r)
    r = cur.execute(
        "SELECT COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2) FROM 留言").fetchone()
    print("全部 | %d | %d | %.2f" % r)

    print()
    print("=" * 64)
    print("三、WHERE + LIKE：一句话替代问题 3（提到退款的留言）")
    print("=" * 64)
    ids = [r[0] for r in cur.execute(
        "SELECT 编号 FROM 留言 WHERE 留言 LIKE ? ORDER BY 编号", ("%退款%",))]
    print("提到「退款」的编号：%s（共 %d 条）" % ("、".join(ids), len(ids)))
    print("它们的标签分布：", cur.execute(
        "SELECT 标签, COUNT(*) FROM 留言 WHERE 留言 LIKE ? GROUP BY 标签",
        ("%退款%",)).fetchall())

    print()
    print("=" * 64)
    print("四、CASE WHEN + 交叉统计：差评 × 是否提到退款（第 18 课的列联表）")
    print("=" * 64)
    q = """
        SELECT 标签,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到退款,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 0 ELSE 1 END) AS 未提退款,
               COUNT(*) AS 合计
        FROM 留言
        GROUP BY 标签
        ORDER BY 标签
    """
    print("标签 | 提到退款 | 未提退款 | 合计 | 提到占比")
    for 标签, 提, 未, 合 in cur.execute(q):
        print("  %s | %d | %d | %d | %.1f%%" % (标签, 提, 未, 合, 提 / 合 * 100))
    print("SQL 版的「交叉表」：CASE WHEN 把条件变成 1/0，再用 SUM 加起来就是计数。")

    print()
    print("=" * 64)
    print("五、HAVING：对分组结果再筛（WHERE 筛行，HAVING 筛组）")
    print("=" * 64)
    q = """
        SELECT '团长' AS 关键词, COUNT(*) AS 次数 FROM 留言 WHERE 留言 LIKE '%团长%'
        UNION ALL SELECT '配送', COUNT(*) FROM 留言 WHERE 留言 LIKE '%配送%'
        UNION ALL SELECT '包装', COUNT(*) FROM 留言 WHERE 留言 LIKE '%包装%'
        UNION ALL SELECT '苹果', COUNT(*) FROM 留言 WHERE 留言 LIKE '%苹果%'
        UNION ALL SELECT '新鲜', COUNT(*) FROM 留言 WHERE 留言 LIKE '%新鲜%'
        UNION ALL SELECT '价格', COUNT(*) FROM 留言 WHERE 留言 LIKE '%价格%'
        UNION ALL SELECT '自提点', COUNT(*) FROM 留言 WHERE 留言 LIKE '%自提点%'
        UNION ALL SELECT '缺货', COUNT(*) FROM 留言 WHERE 留言 LIKE '%缺货%'
    """
    print("8 个关键词被多少条留言提到（按次数排序，HAVING 只留 >= 5 次）：")
    rows = cur.execute(
        "SELECT 关键词, 次数 FROM (" + q + ") WHERE 次数 >= 5 ORDER BY 次数 DESC, 关键词").fetchall()
    # 上面演示的是「子查询 + WHERE」；HAVING 的等价写法放在下面：
    rows2 = cur.execute(
        "SELECT 关键词, 次数 FROM (" + q + ") GROUP BY 关键词 HAVING 次数 >= 5 ORDER BY 次数 DESC, 关键词").fetchall()
    for kw, n in rows:
        print("  %s：%d 条" % (kw, n))
    print("两种写法结果一致？", rows == rows2)

    print()
    print("=" * 64)
    print("六、COUNT(*) vs COUNT(列) vs COUNT(DISTINCT 列)：NULL 和重复怎么数")
    print("=" * 64)
    cur.execute("CREATE TABLE 演示 (x INTEGER)")
    cur.executemany("INSERT INTO 演示 (x) VALUES (?)", [(1,), (1,), (2,), (None,), (3,)])
    conn.commit()
    print("演示表 5 行：1, 1, 2, NULL, 3")
    r = cur.execute("""
        SELECT COUNT(*), COUNT(x), COUNT(DISTINCT x) FROM 演示
    """).fetchone()
    print("COUNT(*) = %d（数行数，NULL 也算一行）" % r[0])
    print("COUNT(x) = %d（只数 x 非 NULL 的行）" % r[1])
    print("COUNT(DISTINCT x) = %d（非 NULL 再去重：1, 2, 3）" % r[2])

    print()
    print("=" * 64)
    print("七、ORDER BY + LIMIT：一句话替代问题 4（最长的 3 条差评）")
    print("=" * 64)
    for 编号, 字数, 留言 in cur.execute("""
        SELECT 编号, LENGTH(留言) AS 字数, 留言
        FROM 留言 WHERE 标签 = '差评'
        ORDER BY LENGTH(留言) DESC, 编号 LIMIT 3
    """):
        print("  %s ｜ %d 字 ｜ %s" % (编号, 字数, 留言))

    conn.close()
    print()
    print("对照第 1 站：好评 20 / 差评 20；平均 15.75 / 19.05 / 全部 17.40；提到退款 8 条全是差评。")
    print("Python 4 段循环 → SQL 4 句查询，数字一个不差。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
已导入 40 条留言到 留言统计38.db

================================================================
一、GROUP BY：一句话替代第 1 站的问题 1
================================================================
SQL：按标签分组数条数 + 算占比
  好评 ｜ 20 条 ｜ 占 50.0%
  差评 ｜ 20 条 ｜ 占 50.0%
（100.0 里的 .0 不能省：整数除整数在 SQLite 里会截成 0，乘 100.0 才变成小数）

================================================================
二、AVG / SUM / MIN / MAX：一句话替代问题 2（平均字数）
================================================================
标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长
  好评 | 20 | 315 | 15.75 | 10 | 21
  差评 | 20 | 381 | 19.05 | 14 | 31
全部 | 40 | 696 | 17.40

================================================================
三、WHERE + LIKE：一句话替代问题 3（提到退款的留言）
================================================================
提到「退款」的编号：002、004、006、008、011、029、037、040（共 8 条）
它们的标签分布： [('差评', 8)]

================================================================
四、CASE WHEN + 交叉统计：差评 × 是否提到退款（第 18 课的列联表）
================================================================
标签 | 提到退款 | 未提退款 | 合计 | 提到占比
  好评 | 0 | 20 | 20 | 0.0%
  差评 | 8 | 12 | 20 | 40.0%
SQL 版的「交叉表」：CASE WHEN 把条件变成 1/0，再用 SUM 加起来就是计数。

================================================================
五、HAVING：对分组结果再筛（WHERE 筛行，HAVING 筛组）
================================================================
8 个关键词被多少条留言提到（按次数排序，HAVING 只留 >= 5 次）：
  团长：7 条
  包装：6 条
  配送：6 条
  价格：5 条
  新鲜：5 条
  苹果：5 条
两种写法结果一致？ True

================================================================
六、COUNT(*) vs COUNT(列) vs COUNT(DISTINCT 列)：NULL 和重复怎么数
================================================================
演示表 5 行：1, 1, 2, NULL, 3
COUNT(*) = 5（数行数，NULL 也算一行）
COUNT(x) = 4（只数 x 非 NULL 的行）
COUNT(DISTINCT x) = 3（非 NULL 再去重：1, 2, 3）

================================================================
七、ORDER BY + LIMIT：一句话替代问题 4（最长的 3 条差评）
================================================================
  001 ｜ 31 字 ｜ 团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。
  009 ｜ 30 字 ｜ 配送太慢了，说好五点到的，七点才到，饭都凉了。下次不敢买了。
  006 ｜ 24 字 ｜ 苹果收到了，包装破了，苹果压坏了三个，申请退款。

对照第 1 站：好评 20 / 差评 20；平均 15.75 / 19.05 / 全部 17.40；提到退款 8 条全是差评。
Python 4 段循环 → SQL 4 句查询，数字一个不差。
```

### 代码拆解：GROUP BY 到底怎么分堆

拿查询 1 举例：

```text
SELECT 标签, COUNT(*) AS 条数, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1) AS 占比
FROM 留言
GROUP BY 标签
ORDER BY 条数 DESC, 标签
```

数据库在脑子里做的事：

| 阶段 | 发生了什么 | 结果 |
|---|---|---|
| ① 读表 | 40 行留言全拿出来 | 40 行 |
| ② 分堆（GROUP BY 标签） | 标签 = 好评 的放一堆，标签 = 差评 的放一堆 | 2 堆，各 20 行 |
| ③ 每堆算一个值（COUNT(*)） | 好评堆数出 20，差评堆数出 20 | 好评 20 / 差评 20 |
| ④ 算占比 | 20 × 100.0 ÷ 40 = 50.0 | 50.0% / 50.0% |
| ⑤ 排序 | 条数相同，按标签排 | 好评在前、差评在后 |

**规则**：`SELECT` 里出现的列，要么在 `GROUP BY` 里，要么被聚合函数（COUNT/SUM/AVG/MIN/MAX）包着；否则 SQLite 会随便从堆里挑一行给你，结果没有意义。

### 聚合函数速查表

| 函数 | 算什么 | 遇到 NULL 怎么办 | 本课真实数字 |
|---|---|---|---|
| `COUNT(*)` | 数行数 | NULL 行也数 | 40 条留言 |
| `COUNT(列)` | 数这一列非 NULL 的个数 | **跳过 NULL** | 演示表 4 个 |
| `COUNT(DISTINCT 列)` | 去重后再数非 NULL | 跳过 NULL | 演示表 3 个 |
| `SUM(列)` | 求和 | 跳过 NULL（全是 NULL 则返回 NULL） | 好评 315 字 |
| `AVG(列)` | 平均值 = SUM ÷ COUNT(列) | **分母不算 NULL** | 差评 19.05 字 |
| `MIN(列)` / `MAX(列)` | 最小 / 最大 | 跳过 NULL | 最短 10 / 最长 31 |
| `ROUND(x, n)` | 四舍五入保留 n 位小数 | — | 19.05 |
| `LENGTH(文本)` | 字符个数（中文 1 个字算 1） | NULL 得 NULL | 696 字 |
| `ABS(x)` | 绝对值 | — | 第 8 步可用 |

### NULL 的三值逻辑：不是「真 / 假」，而是「真 / 假 / 不知道」

| 表达式 | 结果 | 说明 |
|---|---|---|
| `NULL = NULL` | NULL（不知道） | 所以 `WHERE 年龄 = NULL` 永远查不到行 |
| `NULL IS NULL` | TRUE | 判空只能用 `IS NULL` / `IS NOT NULL` |
| `NULL + 1` | NULL | 任何算术碰到 NULL 都得 NULL |
| `COUNT(NULL)` | 0 | 聚合函数跳过 NULL |
| `AVG(x)` 在 1,1,2,NULL,3 上 | 7 ÷ 4 = 1.75 | 分母是 4 不是 5（第 9 步手算详讲） |
| `'abc' = NULL` | NULL | 字符串也一样 |

> **记住**：NULL 不是 0，也不是空字符串 `''`。它表示「这里没有值」。判空一律用 `IS NULL`；算平均时想清楚「没填的算不算进分母」——`AVG` 的默认答案是「不算」。

### SQLite 的整数除法：写占比一定要带 `.0`

```text
SELECT 7 / 20        → 0      （两个整数相除，小数被截掉）
SELECT 7 * 100 / 20  → 35     （刚好整除，看着对，其实是整数）
SELECT 7 * 100.0 / 20 → 35.0  （带 .0 变成小数除法）
```

所以课文里所有算占比的地方都写 `COUNT(*) * 100.0 / 总数`，而不是 `COUNT(*) * 100 / 总数`。**这一步不做，8 / 20 会得到 0，占比全变成 0.0%。**

### CASE WHEN：在 SQL 里写 if / else

交叉统计「标签 × 是否提到退款」：

```text
SELECT 标签,
       SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到退款,
       SUM(CASE WHEN 留言 LIKE '%退款%' THEN 0 ELSE 1 END) AS 未提退款,
       COUNT(*) AS 合计
FROM 留言 GROUP BY 标签
```

| 标签 | 提到退款 | 未提退款 | 合计 | 提到占比 |
|---|---|---|---|---|
| 好评 | 0 | 20 | 20 | 0.0% |
| 差评 | 8 | 12 | 20 | 40.0% |

大白话：`CASE WHEN 条件 THEN 1 ELSE 0 END` 把「是否满足条件」变成 1 或 0，外面套一个 `SUM` 就是「满足条件的行数」。这就是 SQL 版的第 18 课列联表——**提到退款的 8 条全是差评**，和当时用 Python 字典数出来的一模一样。

### WHERE 和 HAVING 的区别：筛行 vs 筛组

| 对比项 | WHERE | HAVING |
|---|---|---|
| 什么时候执行 | 分组之前（执行顺序第 2 步） | 分组之后（第 4 步） |
| 筛的对象 | 一行一行的原始数据 | 一堆一堆的分组结果 |
| 能不能用聚合函数 | 不能（如 `WHERE COUNT(*) > 5` 报错） | 能（如 `HAVING COUNT(*) >= 5`） |
| 本课例子 | `WHERE 留言 LIKE '%退款%'` | `HAVING 次数 >= 5` |

### 关键词命中统计：为什么用 UNION ALL 拼 8 段

8 个关键词各是一句 `SELECT '团长', COUNT(*) FROM 留言 WHERE 留言 LIKE '%团长%'`，用 `UNION ALL` 上下拼成一张 8 行的临时表，再统一排序 / 筛 `HAVING`。结果：

| 关键词 | 命中条数 |
|---|---|
| 团长 | 7 |
| 包装 | 6 |
| 配送 | 6 |
| 价格 | 5 |
| 新鲜 | 5 |
| 苹果 | 5 |
| 自提点 | 4 |
| 缺货 | 3 |

> **小提示**：真实项目里更常用「关键词表 + JOIN」或专门的全文索引（FTS5），这里用 `UNION ALL` 是为了让你一眼看懂每段在数什么。

### 本步结论

| 第 1 步的 Python 循环 | 第 4 步的 SQL | 结果 |
|---|---|---|
| 4 段各不相同的 for 循环 | 4 句 SELECT | 好评 20 / 差评 20；15.75 / 19.05 / 17.40；退款 8 条全差评；最长差评 001、009、006 |
| 换一个问题重写循环 | 换一句 SQL，程序不动 | 一致 |

SQL 的「声明式」就在这里：**你只说「我要什么」，不说「怎么一行行算」**，怎么算交给数据库。

---

## 第 5 步：多表与 JOIN——把一张大表拆成三张，再拼回来（约 14 分钟）

### 这一步解决什么问题

如果 40 条留言、标签规则、回复记录全塞进一张表：

- 每条差评都要重复写一遍「需要回访处理 / 2 天」——20 条差评就重复 20 遍；
- 哪天规则改成 3 天，要改 20 行，漏一行就前后矛盾；
- 一条留言有多条回复时，留言正文会被重复存很多遍。

数据库的正规做法：<strong>一类东西一张表，表之间用「主键 / 外键」连起来，查询时用 `JOIN` 拼回去。</strong>这一步把留言拆成三张表，练 `INNER JOIN` 和 `LEFT JOIN`，并现场演示一个经典坑：把右表条件写进 `WHERE`，`LEFT JOIN` 会悄悄变成 `INNER JOIN`。

### 新增或改动了什么

- 新增 `day38_join.py`：建 `留言关系38.db`，三张表：
  - `留言 (编号 PK, 留言, 标签)` —— 40 行；
  - `标签说明 (标签 PK, 说明, 处理时限天)` —— 2 行；
  - `回复 (回复编号 PK 自增, 留言编号 外键→留言.编号, 回复人, 内容)` —— 10 行（5 条差评 + 5 条好评，其余 30 条留言没回复）。
- `PRAGMA foreign_keys = ON`：SQLite 默认**不检查外键**，必须每个连接手动打开。
- `INNER JOIN ... ON 条件`：只留两边都配得上的行。
- `LEFT JOIN ... ON 条件`：左表全留，右表配不上就填 NULL。
- `表名.列名`：多表查询时写清列属于哪张表，避免 `ambiguous column name`。

### 验证点（看到这几行就算过）

- 三张表：留言 40 行 / 标签说明 2 行 / 回复 10 行。
- `INNER JOIN` 留言 × 回复 = **10 行**；`LEFT JOIN` = **40 行**，其中回复编号为 NULL 的 **30 行**。
- 每个标签：好评 20 条（已回复 5 / 未回复 15）；差评 20 条（已回复 5 / 未回复 15）。
- 未回复的差评 **15 条**（时限 2 天），前 5 条：001、005、009、029、030。
- 回复人统计：团长 6 条、客服 4 条。
- ON 里加「回复人 = '团长'」→ 40 行；WHERE 里加同样条件 → 6 行。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_join.py —— 第 38 课·第 5 站：多表与 JOIN（把一张大表拆成三张，再用 JOIN 拼回来）

为什么拆表？
    40 条留言如果都塞一张表：每条差评都要重复写「需要回访处理 / 2 天」；
    改一次规则要改 20 行，改漏一行就前后矛盾。拆成：
        留言（编号, 留言, 标签）  +  标签说明（标签, 说明, 处理时限天）  +  回复（回复编号, 留言编号, 回复人, 内容）

三种 JOIN：
    INNER JOIN  只留两边都配得上的行（交集）
    LEFT  JOIN  左边全留，右边配不上就填 NULL（左表是主角）
    （对照）在 WHERE 里写右表条件，会把 LEFT JOIN 悄悄变成 INNER JOIN —— 本脚本现场演示

用法：
    python day38_join.py
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言关系38.db")

# 只给 10 条留言写回复（5 条差评 + 5 条好评），其余 30 条没有回复 → 用来演示 LEFT JOIN 的 NULL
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


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")   # SQLite 默认不检查外键，要手动打开
    cur = conn.cursor()

    cur.execute("CREATE TABLE 留言 (编号 TEXT PRIMARY KEY, 留言 TEXT NOT NULL, 标签 TEXT NOT NULL)")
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
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    cur.executemany("INSERT INTO 标签说明 (标签, 说明, 处理时限天) VALUES (?, ?, ?)", [
        ("好评", "点赞 / 表扬，无需回访", 0),
        ("差评", "需要回访处理", 2),
    ])
    cur.executemany("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)", REPLIES)
    conn.commit()
    print("三张表已就绪：留言 %d 行 ｜ 标签说明 2 行 ｜ 回复 %d 行" % (
        cur.execute("SELECT COUNT(*) FROM 留言").fetchone()[0],
        cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]))

    print()
    print("=" * 64)
    print("一、INNER JOIN：只留两边都配得上的行")
    print("=" * 64)
    q = """
        SELECT 留言.标签, 标签说明.说明, 标签说明.处理时限天, COUNT(*) AS 条数
        FROM 留言
        INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
        GROUP BY 留言.标签
        ORDER BY 留言.标签
    """
    print("留言 JOIN 标签说明（按标签汇总）：")
    for 标签, 说明, 时限, 条数 in cur.execute(q):
        print("  %s ｜ %s ｜ 时限 %d 天 ｜ %d 条" % (标签, 说明, 时限, 条数))
    print("表名.列名 的写法：两张表都有「标签」列，必须写清是哪张表的，否则报 ambiguous column name")

    n_inner = cur.execute(
        "SELECT COUNT(*) FROM 留言 INNER JOIN 回复 ON 留言.编号 = 回复.留言编号").fetchone()[0]
    print("留言 INNER JOIN 回复 → %d 行（只有写过回复的留言才出现）" % n_inner)

    print()
    print("=" * 64)
    print("二、LEFT JOIN：左边（留言）40 条全留，没回复的右边填 NULL")
    print("=" * 64)
    n_left = cur.execute(
        "SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号").fetchone()[0]
    n_null = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复编号 IS NULL
    """).fetchone()[0]
    print("留言 LEFT JOIN 回复 → %d 行 ｜ 其中回复编号为 NULL 的 %d 行（= 没回复的）" % (n_left, n_null))
    print("NULL 判断要用 IS NULL，不能写 = NULL（= NULL 永远不成立，结果恒为 0 行）")
    print("对照：WHERE 回复.回复编号 = NULL → %d 行（错误写法）" % cur.execute("""
        SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复编号 = NULL
    """).fetchone()[0])

    print()
    print("=" * 64)
    print("三、LEFT JOIN + GROUP BY：每个标签「已回复 / 未回复」各多少")
    print("=" * 64)
    q = """
        SELECT 留言.标签,
               COUNT(*) AS 留言数,
               COUNT(回复.回复编号) AS 已回复,
               SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) AS 未回复
        FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        GROUP BY 留言.标签
        ORDER BY 留言.标签
    """
    print("标签 | 留言数 | 已回复 | 未回复")
    for r in cur.execute(q):
        print("  %s | %d | %d | %d" % r)
    print("注意 COUNT(回复.回复编号)：NULL 不计数，所以它正好等于「已回复」条数。")

    print()
    print("=" * 64)
    print("四、三表连查：还没回复的差评（最该先处理的）")
    print("=" * 64)
    q = """
        SELECT 留言.编号, 留言.留言, 标签说明.处理时限天
        FROM 留言
        INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 留言.标签 = '差评' AND 回复.回复编号 IS NULL
        ORDER BY 留言.编号
    """
    un = cur.execute(q).fetchall()
    print("未回复的差评共 %d 条（时限 %d 天），前 5 条：" % (len(un), un[0][2] if un else 0))
    for 编号, 留言, 时限 in un[:5]:
        print("  %s ｜ %s" % (编号, 留言))

    print()
    print("=" * 64)
    print("五、GROUP BY 回复人：谁回复得最多")
    print("=" * 64)
    for 回复人, 条数 in cur.execute("""
        SELECT 回复人, COUNT(*) AS 条数 FROM 回复 GROUP BY 回复人 ORDER BY 条数 DESC, 回复人
    """):
        print("  %s：%d 条" % (回复人, 条数))

    print()
    print("=" * 64)
    print("六、经典坑：把右表条件写进 WHERE，LEFT JOIN 会悄悄变成 INNER JOIN")
    print("=" * 64)
    # 写法 A：条件放在 ON 里（左表 40 行全保留，只是右表配不上的填 NULL）
    a = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号 AND 回复.回复人 = '团长'
    """).fetchone()[0]
    # 写法 B：条件放在 WHERE 里（回复人为 NULL 的行被过滤掉 → 退化成 INNER JOIN）
    b = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复人 = '团长'
    """).fetchone()[0]
    print("LEFT JOIN + ON 里加「回复人='团长'」   → %d 行（40 条留言全在）" % a)
    print("LEFT JOIN + WHERE 里加「回复人='团长'」→ %d 行（只剩团长回复过的留言）" % b)
    print("结论：LEFT JOIN 想保留左表全部行，右表的过滤条件必须写在 ON 里，不能写在 WHERE 里。")

    conn.close()
    print()
    print("JOIN 口诀：先想清楚「谁是主角」——主角全留就用 LEFT JOIN，只留配得上的就用 INNER JOIN；")
    print("          多表查询一定写「表名.列名」，外键约束要 PRAGMA foreign_keys = ON 才生效。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
三张表已就绪：留言 40 行 ｜ 标签说明 2 行 ｜ 回复 10 行

================================================================
一、INNER JOIN：只留两边都配得上的行
================================================================
留言 JOIN 标签说明（按标签汇总）：
  好评 ｜ 点赞 / 表扬，无需回访 ｜ 时限 0 天 ｜ 20 条
  差评 ｜ 需要回访处理 ｜ 时限 2 天 ｜ 20 条
表名.列名 的写法：两张表都有「标签」列，必须写清是哪张表的，否则报 ambiguous column name
留言 INNER JOIN 回复 → 10 行（只有写过回复的留言才出现）

================================================================
二、LEFT JOIN：左边（留言）40 条全留，没回复的右边填 NULL
================================================================
留言 LEFT JOIN 回复 → 40 行 ｜ 其中回复编号为 NULL 的 30 行（= 没回复的）
NULL 判断要用 IS NULL，不能写 = NULL（= NULL 永远不成立，结果恒为 0 行）
对照：WHERE 回复.回复编号 = NULL → 0 行（错误写法）

================================================================
三、LEFT JOIN + GROUP BY：每个标签「已回复 / 未回复」各多少
================================================================
标签 | 留言数 | 已回复 | 未回复
  好评 | 20 | 5 | 15
  差评 | 20 | 5 | 15
注意 COUNT(回复.回复编号)：NULL 不计数，所以它正好等于「已回复」条数。

================================================================
四、三表连查：还没回复的差评（最该先处理的）
================================================================
未回复的差评共 15 条（时限 2 天），前 5 条：
  001 ｜ 团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。
  005 ｜ 自提点太远了，能不能换一个近一点的自提点？
  009 ｜ 配送太慢了，说好五点到的，七点才到，饭都凉了。下次不敢买了。
  029 ｜ 蔬菜烂了一半，还有味，太差了，要退款。
  030 ｜ 鸡蛋破了四个，包装太差，失望。

================================================================
五、GROUP BY 回复人：谁回复得最多
================================================================
  团长：6 条
  客服：4 条

================================================================
六、经典坑：把右表条件写进 WHERE，LEFT JOIN 会悄悄变成 INNER JOIN
================================================================
LEFT JOIN + ON 里加「回复人='团长'」   → 40 行（40 条留言全在）
LEFT JOIN + WHERE 里加「回复人='团长'」→ 6 行（只剩团长回复过的留言）
结论：LEFT JOIN 想保留左表全部行，右表的过滤条件必须写在 ON 里，不能写在 WHERE 里。

JOIN 口诀：先想清楚「谁是主角」——主角全留就用 LEFT JOIN，只留配得上的就用 INNER JOIN；
          多表查询一定写「表名.列名」，外键约束要 PRAGMA foreign_keys = ON 才生效。
```

### 代码拆解：JOIN 到底在拼什么

#### 1. 主键与外键：表之间的「钩子」

| 表 | 主键 | 外键 | 关系 | 大白话 |
|---|---|---|---|---|
| 留言 | 编号 | — | 一 | 一条留言 |
| 标签说明 | 标签 | — | 一 | 每种标签的规则只有一份 |
| 回复 | 回复编号 | 留言编号 → 留言.编号 | 多 | 一条留言可以有多条回复 |

- `留言.标签 = 标签说明.标签`：多对一（20 条留言指向同一条「差评」规则）。
- `回复.留言编号 = 留言.编号`：一对多（一条留言可以收到多条回复）。
- 外键的作用：**不让你回复一条不存在的留言**。但 SQLite 默认关着检查，要写 `conn.execute("PRAGMA foreign_keys = ON")`（第 10 步坑 7 会现场演示关着和开着两种结果）。

#### 2. INNER JOIN：只留配得上的

```text
FROM 留言 INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
```

把两张表按 `ON` 后面的等式一行行配对：留言的「差评」去找标签说明里「差评」那一行，配上了就拼成一行输出。结果 40 行（每条留言都配得上一条标签说明），按标签分组后：

| 标签 | 说明 | 处理时限天 | 条数 |
|---|---|---|---|
| 好评 | 点赞 / 表扬，无需回访 | 0 | 20 |
| 差评 | 需要回访处理 | 2 | 20 |

`留言 INNER JOIN 回复` 只返回 **10 行**——因为只有 10 条留言有回复，另外 30 条被「配不上就丢掉」了。

#### 3. LEFT JOIN：左表是主角，配不上填 NULL

```text
FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
```

脑子里过一遍：

| 留言.编号 | 有没有回复？ | 拼出来的行 |
|---|---|---|
| 002 | 有（回复编号 1） | 002 + 团长 + 内容 |
| 001 | 没有 | 001 + NULL + NULL + NULL |
| 003 | 有 | 003 + 团长 + 内容 |
| 005 | 没有 | 005 + NULL + NULL + NULL |
| … | … | 共 40 行：10 行有回复，30 行右边全是 NULL |

所以 `LEFT JOIN` 之后总行数还是 40（左表一行不多一行不少），而 `WHERE 回复.回复编号 IS NULL` 恰好筛出「没回复的 30 条」。

> **为什么写 `IS NULL` 不写 `= NULL`**：NULL 表示「不知道」，`NULL = NULL` 的结果是 NULL 不是 TRUE，所以 `= NULL` 永远筛不出任何行（实测 0 行）。判空只能用 `IS NULL`。

#### 4. LEFT JOIN + GROUP BY：每个标签已回复 / 未回复

```text
SELECT 留言.标签,
       COUNT(*) AS 留言数,
       COUNT(回复.回复编号) AS 已回复,
       SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) AS 未回复
FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
GROUP BY 留言.标签
```

| 标签 | 留言数 | 已回复 | 未回复 |
|---|---|---|---|
| 好评 | 20 | 5 | 15 |
| 差评 | 20 | 5 | 15 |

这里藏着一个很妙的点：`COUNT(*)` 数的是行数（20），而 `COUNT(回复.回复编号)` **跳过 NULL**，所以它正好等于「已回复」的条数（5）。不用 `CASE WHEN` 也能数已回复，这是第 4 步「COUNT 三兄弟」的直接应用。

#### 5. 三表连查：还没回复的差评

```text
FROM 留言
INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
WHERE 留言.标签 = '差评' AND 回复.回复编号 IS NULL
```

先拿留言配标签说明（拿到「处理时限 2 天」），再左连回复（看有没有人回过），最后筛「差评 + 没回复」→ 15 条。业务含义：**这些是最该先处理的留言，已经拖了，而且有 2 天时限。**

#### 6. 经典坑：ON 里加条件 vs WHERE 里加条件

```text
-- 写法 A：条件放 ON 里
FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号 AND 回复.回复人 = '团长'   → 40 行

-- 写法 B：条件放 WHERE 里
FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号 WHERE 回复.回复人 = '团长'  → 6 行
```

| 写法 | 结果 | 为什么 |
|---|---|---|
| A：`ON ... AND 回复人='团长'` | **40 行** | 左表 40 条全留；只有「团长回复过的」能配上右表，其余 34 行的右表列填 NULL |
| B：`WHERE 回复人='团长'` | **6 行** | LEFT JOIN 先产生 40 行（含 34 行 NULL），接着 WHERE 把 `回复人` 为 NULL 的 34 行全过滤掉——效果等价于 INNER JOIN |

> **记住**：LEFT JOIN 想保留左表全部行，**右表的过滤条件必须写在 `ON` 里**；写在 `WHERE` 里等于把左连接降级成内连接。

### 常见 JOIN 类型速查（本课练前两种）

| 类型 | 保留什么 | 生活化 | 本课 |
|---|---|---|---|
| `INNER JOIN` | 两边都配得上 | 只留「有回复的留言」 | 10 行 |
| `LEFT JOIN` | 左表全留，右边填 NULL | 全部留言 + 有没有回复 | 40 行 |
| `RIGHT JOIN` | 右表全留（SQLite 3.39+ 支持；也可交换左右表用 LEFT JOIN 写） | 本课用不到 | — |
| `CROSS JOIN` | 笛卡尔积（每行 × 每行） | 排班组合，少用 | — |
| 自连接 | 自己和自己 JOIN | 员工表查「谁的上司是谁」 | 课后拓展 |

---

## 第 6 步：事务——要么全成，要么全不成（约 12 分钟）

### 这一步解决什么问题

转账要改两行：A 减 300、B 加 300。如果改完第一行程序崩了、断电了、抛异常了，钱就凭空消失。**事务（transaction）** 把这几步打包成一个原子操作：要么全部生效（COMMIT），要么全部撤销（ROLLBACK）。

### 新增或改动了什么

- 新增 `day38_tx.py`：建 `银行38.db` 的 `账户` 表（余额 `CHECK (余额 >= 0)`），演示 5 件事：
  1. 正常转账 300：A 1000 → 700，B 0 → 300，总额恒 1000；
  2. 余额不够（转 800）触发 CHECK 约束 → 自动回滚；
  3. 第 ① 步之后人为抛 `RuntimeError` → `with conn` 自动回滚，A 回到 700；
  4. 两个连接之间的隔离：没 commit 的改动，conn2 看不见；
  5. `isolation_level=None`（autocommit 模式）下手动 `BEGIN` / `ROLLBACK`。
- `with conn:`：Python `sqlite3` 的连接上下文管理器——**正常结束自动 commit，块里抛异常自动 rollback**。
- `conn.in_transaction`：当前是否还有没提交的事务。
- `conn.total_changes`：本连接累计改动行数。

### 验证点（看到这几行就算过）

- 正常转账后：`A=700  B=300 ｜ 总额 1000`。
- 转 800 被拦：`IntegrityError: CHECK constraint failed: 余额 >= 0`，回滚后仍是 `A=700 B=300 ｜ 总额 1000`。
- 中途抛异常：第 ① 步执行后 A 暂时变 600，异常后回滚到 `A=700 B=300 ｜ 总额 1000`。
- 隔离性：conn1 改了没提交，conn2 看到旧值 `A=700 B=300`；conn1 commit 后 conn2 才看到 `A=600 B=400`。
- 手动 `BEGIN` 减 50 后 `A=550 B=400 ｜ 总额 950`；`ROLLBACK` 后 `A=600 B=400 ｜ 总额 1000`。
- 关闭后重新打开：`A=600  B=400 ｜ 总额 1000`（commit 过的改动真的落盘了）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_tx.py —— 第 38 课·第 6 站：事务（transaction）——要么全成，要么全不成

生活场景：转账。A 转 300 给 B，数据库要做两步：
    ① A 的余额 -300   ② B 的余额 +300
如果第 ① 步做完程序崩了，钱就从世界上消失了（A 少了 300，B 没多）。
事务把这两步打包成一个「原子」：要么两步都生效（COMMIT），要么一步都不算（ROLLBACK）。

本脚本现场演示 5 件事：
    1. 正常转账：A 1000 → 700，B 0 → 300，总额恒 1000
    2. 余额不够触发 CHECK 约束 → 自动回滚，余额不变
    3. 第 ① 步之后人为抛异常 → with conn 自动回滚，钱不会凭空消失
    4. 两个连接之间的隔离：没 commit 的改动，别人看不见
    5. 手动 BEGIN / ROLLBACK（autocommit 模式）

用法：
    python day38_tx.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "银行38.db")


def show(conn, title):
    rows = conn.execute("SELECT 账号, 户名, 余额 FROM 账户 ORDER BY 账号").fetchall()
    total = sum(r[2] for r in rows)
    print("%s → %s ｜ 总额 %d" % (
        title, "  ".join("%s=%d" % (r[0], r[2]) for r in rows), total))
    return total


def transfer(conn, src, dst, amount):
    """正常转账：with conn 块里两条 UPDATE 同生共死。
    正常结束 → 自动 commit；块里抛异常 → 自动 rollback 并把异常继续往外抛。"""
    with conn:
        conn.execute("UPDATE 账户 SET 余额 = 余额 - ? WHERE 账号 = ?", (amount, src))
        conn.execute("UPDATE 账户 SET 余额 = 余额 + ? WHERE 账号 = ?", (amount, dst))


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE 账户 (
            账号 TEXT PRIMARY KEY,
            户名 TEXT NOT NULL,
            余额 INTEGER NOT NULL CHECK (余额 >= 0)
        )
    """)
    conn.executemany("INSERT INTO 账户 (账号, 户名, 余额) VALUES (?, ?, ?)", [
        ("A", "张三", 1000),
        ("B", "李四", 0),
    ])
    conn.commit()

    print("=" * 64)
    print("一、正常转账：A 转 300 给 B（with conn 自动提交）")
    print("=" * 64)
    show(conn, "转账前")
    transfer(conn, "A", "B", 300)
    show(conn, "转账后")
    print("in_transaction（是否还有没提交的事务）= ", conn.in_transaction)
    print("total_changes（本连接累计改动行数）= ", conn.total_changes)

    print()
    print("=" * 64)
    print("二、余额不够：CHECK 约束拦住，事务自动回滚")
    print("=" * 64)
    show(conn, "转账前")
    try:
        transfer(conn, "A", "B", 800)      # A 只有 700，-800 会变 -100
    except sqlite3.IntegrityError as e:
        print("捕获 IntegrityError：%s" % e)
    show(conn, "回滚后")
    print("结论：第 ① 步就被约束拦下，第 ② 步根本没执行；with conn 已自动回滚。")

    print()
    print("=" * 64)
    print("三、第 ① 步之后程序崩了：with conn 自动回滚，钱没丢")
    print("=" * 64)
    show(conn, "转账前")

    def broken_transfer():
        with conn:
            conn.execute("UPDATE 账户 SET 余额 = 余额 - 100 WHERE 账号 = 'A'")
            print("  第 ① 步已执行（A 暂时变成 %d），还没加给 B……" %
                  conn.execute("SELECT 余额 FROM 账户 WHERE 账号='A'").fetchone()[0])
            raise RuntimeError("模拟：转账中途程序崩溃 / 断电")

    try:
        broken_transfer()
    except RuntimeError as e:
        print("捕获 RuntimeError：%s" % e)
    show(conn, "异常后")
    print("结论：块内异常 → with conn 自动 ROLLBACK，A 回到 700，B 还是 300，总额 1000 一分不少。")

    print()
    print("=" * 64)
    print("四、隔离性：没 commit 的改动，另一个连接看不见")
    print("=" * 64)
    conn2 = sqlite3.connect(DB)
    show(conn2, "conn2 初始看到")
    # 默认 isolation_level 下，第一条 UPDATE/INSERT/DELETE 会自动开启事务
    conn.execute("UPDATE 账户 SET 余额 = 余额 - 100 WHERE 账号 = 'A'")
    conn.execute("UPDATE 账户 SET 余额 = 余额 + 100 WHERE 账号 = 'B'")
    print("conn1 已改但还没 commit ｜ conn1.in_transaction =", conn.in_transaction)
    show(conn, "conn1 自己看到")
    show(conn2, "conn2 此时看到（旧值）")
    conn.commit()
    show(conn2, "conn1 commit 后 conn2 再查（新值）")
    print("结论：别人只能看到「已提交」的数据；提交前你改的只是你自己的草稿。")

    print()
    print("=" * 64)
    print("五、手动 BEGIN / ROLLBACK（autocommit 模式 isolation_level=None）")
    print("=" * 64)
    conn3 = sqlite3.connect(DB, isolation_level=None)   # 关闭自动事务，每条语句立即生效，除非显式 BEGIN
    show(conn3, "开始前")
    conn3.execute("BEGIN")
    conn3.execute("UPDATE 账户 SET 余额 = 余额 - 50 WHERE 账号 = 'A'")
    show(conn3, "BEGIN 后减 50（未提交）")
    conn3.execute("ROLLBACK")
    show(conn3, "ROLLBACK 后")
    print("结论：autocommit 模式下要自己写 BEGIN / COMMIT / ROLLBACK；日常更推荐 with conn（少写不出错）。")

    conn3.close()
    conn2.close()
    conn.close()

    # 重新打开，确认落盘的是最终值
    check = sqlite3.connect(DB)
    show(check, "关闭后重新打开")
    check.close()
    print()
    print("事务四字诀 ACID：A 原子性（全成或全不成）｜ C 一致性（约束始终成立）｜")
    print("                  I 隔离性（没提交别人看不见）｜ D 持久性（commit 后关库也在）")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、正常转账：A 转 300 给 B（with conn 自动提交）
================================================================
转账前 → A=1000  B=0 ｜ 总额 1000
转账后 → A=700  B=300 ｜ 总额 1000
in_transaction（是否还有没提交的事务）=  False
total_changes（本连接累计改动行数）=  4

================================================================
二、余额不够：CHECK 约束拦住，事务自动回滚
================================================================
转账前 → A=700  B=300 ｜ 总额 1000
捕获 IntegrityError：CHECK constraint failed: 余额 >= 0
回滚后 → A=700  B=300 ｜ 总额 1000
结论：第 ① 步就被约束拦下，第 ② 步根本没执行；with conn 已自动回滚。

================================================================
三、第 ① 步之后程序崩了：with conn 自动回滚，钱没丢
================================================================
转账前 → A=700  B=300 ｜ 总额 1000
  第 ① 步已执行（A 暂时变成 600），还没加给 B……
捕获 RuntimeError：模拟：转账中途程序崩溃 / 断电
异常后 → A=700  B=300 ｜ 总额 1000
结论：块内异常 → with conn 自动 ROLLBACK，A 回到 700，B 还是 300，总额 1000 一分不少。

================================================================
四、隔离性：没 commit 的改动，另一个连接看不见
================================================================
conn2 初始看到 → A=700  B=300 ｜ 总额 1000
conn1 已改但还没 commit ｜ conn1.in_transaction = True
conn1 自己看到 → A=600  B=400 ｜ 总额 1000
conn2 此时看到（旧值） → A=700  B=300 ｜ 总额 1000
conn1 commit 后 conn2 再查（新值） → A=600  B=400 ｜ 总额 1000
结论：别人只能看到「已提交」的数据；提交前你改的只是你自己的草稿。

================================================================
五、手动 BEGIN / ROLLBACK（autocommit 模式 isolation_level=None）
================================================================
开始前 → A=600  B=400 ｜ 总额 1000
BEGIN 后减 50（未提交） → A=550  B=400 ｜ 总额 950
ROLLBACK 后 → A=600  B=400 ｜ 总额 1000
结论：autocommit 模式下要自己写 BEGIN / COMMIT / ROLLBACK；日常更推荐 with conn（少写不出错）。
关闭后重新打开 → A=600  B=400 ｜ 总额 1000

事务四字诀 ACID：A 原子性（全成或全不成）｜ C 一致性（约束始终成立）｜
                  I 隔离性（没提交别人看不见）｜ D 持久性（commit 后关库也在）
```

### 代码拆解

| 代码 | 作用 | 要点 |
|---|---|---|
| `with conn:` | 自动事务块 | 正常退出 → `commit()`；抛异常 → `rollback()` 并把异常继续往外抛 |
| `conn.execute("UPDATE ...")` | 改一行 | 默认 `isolation_level=""` 下，第一条增删改会自动开启事务 |
| `conn.commit()` | 提交 | 把事务里的所有改动一次性写盘；提交后别的连接才看得见 |
| `conn.rollback()` | 回滚 | 撤销事务里所有改动，回到事务开始前的状态 |
| `conn.in_transaction` | 是否有未提交事务 | `True` 表示手里还攥着改动没写盘 |
| `isolation_level=None` | autocommit 模式 | 每条语句立即生效；要事务得自己写 `BEGIN` / `COMMIT` / `ROLLBACK` |
| `BEGIN IMMEDIATE` | 立刻拿写锁 | 多连接并发写时用；拿不到锁会等 `timeout` 秒然后报 `database is locked` |
| `sqlite3.connect(DB, timeout=0.05)` | 连接等待超时 | 默认 5 秒；调小可以更快暴露锁冲突（第 10 步坑 11 用到） |

### 事务四字诀 ACID（每个字都用本课实验对上号）

| 字母 | 英文 | 中文 | 大白话 | 本课哪一幕证明了它 |
|---|---|---|---|---|
| A | Atomicity | 原子性 | 要么全成，要么全不成 | 中途抛 `RuntimeError` → A 从 600 回滚到 700 |
| C | Consistency | 一致性 | 约束在事务前后都成立 | 转 800 被 `CHECK (余额 >= 0)` 拦下，余额不会变负 |
| I | Isolation | 隔离性 | 没提交的改动别人看不见 | conn1 未提交时 conn2 仍看到 700/300 |
| D | Durability | 持久性 | commit 之后关库、重开都在 | 关闭后重新打开仍是 600/400 |

### 两个连接同时写会怎样？（第 10 步坑 11 的预告）

SQLite 同一时刻只允许**一个写者**：

1. 连接 a 执行 `BEGIN IMMEDIATE`，拿到写锁；
2. 连接 b 这时想写，会等 `timeout`（默认 5 秒）；等不到就报 `OperationalError: database is locked`；
3. a `commit()` 或 `rollback()` 释放锁之后，b 才能写。

所以规则是：**事务要短**——拿了锁赶紧改完提交，别开着事务去等用户输入或做耗时计算。真遇到 `database is locked`，先查是不是有连接忘了 commit / 忘了 close。

### 什么时候用 `with conn`，什么时候手动？

| 场景 | 写法 | 原因 |
|---|---|---|
| 普通增删改、几步必须同生共死 | `with conn:` | 少写 commit / rollback，异常自动回滚 |
| 只想读 | 直接 `conn.execute("SELECT ...")` | 读不需要提交 |
| 需要精细控制锁（并发写） | `isolation_level=None` + 手动 `BEGIN IMMEDIATE` / `COMMIT` | 自己决定什么时候拿锁、放锁 |
| 大批量导入 | 一个事务里 `executemany` 几万行再 commit | 每条都提交会慢几十倍（每次都写盘） |

### 小练习：把「转 800 被拦」改成「先查余额再决定」（先想，答案在下面）

题目：写一个 `safe_transfer(conn, src, dst, amount)`：先查 src 余额，不够就打印「余额不足」并返回 False；够就调用 `with conn` 转账并返回 True。用它转 800，观察输出与余额。

**参考答案：**

```python
def safe_transfer(conn, src, dst, amount):
    bal = conn.execute("SELECT 余额 FROM 账户 WHERE 账号 = ?", (src,)).fetchone()[0]
    if bal < amount:
        print("余额不足：%s 只有 %d，要转 %d" % (src, bal, amount))
        return False
    with conn:
        conn.execute("UPDATE 账户 SET 余额 = 余额 - ? WHERE 账号 = ?", (amount, src))
        conn.execute("UPDATE 账户 SET 余额 = 余额 + ? WHERE 账号 = ?", (amount, dst))
    return True
```

注意：先查余额只是「体验更好」，**真正的安全底线仍然是数据库里的 `CHECK (余额 >= 0)`**——因为两个连接可能同时查到「余额够」，然后同时扣款；只有约束和事务能兜住并发。

---

## 第 7 步：索引——把「全表扫」变成「翻目录」（约 12 分钟）

### 这一步解决什么问题

10 万行里按手机号找一个人，如果手机号列没有索引，数据库只能从第 1 行读到第 100000 行逐行比对（全表扫，`SCAN`）。给手机号建一个索引，同一条 SQL 就从「翻遍整本书」变成「按目录直接翻到那一页」（`SEARCH ... USING INDEX`）。

### 新增或改动了什么

- 新增 `day38_index.py`：建 `索引38.db`，造 10 万行 `大表 (编号, 手机号, 城市, 金额)`：
  1. 无索引时按手机号查 `13800001234`，看执行计划 + 耗时（20 次取最快）；
  2. `CREATE INDEX idx_手机号 ON 大表 (手机号)`，再看同一条 SQL 的执行计划 + 耗时；
  3. 对比库文件大小、建索引耗时；
  4. 范围查询（1000 个号段）验证索引对 `>` `<` 也有效；
  5. 另建带索引的 `大表2`，插同样 10 万行，量「写入变慢多少」，最后删掉索引。
- `EXPLAIN QUERY PLAN 语句`：让 SQLite 告诉你它准备怎么执行这条 SQL（看有没有走索引）。
- `CREATE INDEX 索引名 ON 表 (列)` / `DROP INDEX 索引名`。
- `COVERING INDEX`（覆盖索引）：查询要的列索引里全有，连「回表」都省了。

### 验证点（看到这几行就算过）

- 插 10 万行（无索引）耗时 **0.093 秒**，库文件 **2.85 MB**。
- 无索引执行计划：`SCAN 大表`；20 次最快 **5.318 毫秒**。
- 建索引耗时 **43.0 毫秒**；库文件 2.85 MB → **4.74 MB**（多 1.89 MB ≈ 1936 KB，每行约 20 字节）。
- 有索引执行计划：`SEARCH 大表 USING INDEX idx_手机号 (手机号=?)`；最快 **0.0296 毫秒**（快 **180 倍**）。
- 范围查询：`SEARCH 大表 USING COVERING INDEX idx_手机号 (手机号>? AND 手机号<?)`，命中 1000 行，最快 0.059 毫秒。
- 写入代价：带索引插 10 万行 **0.152 秒**（慢 **1.63 倍**）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_index.py —— 第 38 课·第 7 站：索引（index）——把「全表扫」变成「翻目录」

实验设计：
    1. 建 10 万行的大表（编号, 手机号, 城市, 金额），先不建索引
    2. 按手机号查一个人：EXPLAIN QUERY PLAN 看执行计划 → SCAN（全表扫）
    3. CREATE INDEX 给手机号建索引 → 同一条查询 → SEARCH USING INDEX（走索引）
    4. 对比：耗时（取 20 次里最快的一次）、库文件大小、建索引耗时、写入变慢多少

用法：
    python day38_index.py
"""
import os
import sqlite3
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "索引38.db")
N = 100_000
CITIES = ["杭州", "成都", "上海", "北京", "广州"]


def make_rows(n=N):
    """生成 n 行测试数据：手机号 138 + 8 位序号，保证唯一"""
    rows = []
    for i in range(1, n + 1):
        rows.append((i, "138%08d" % i, CITIES[i % 5], (i * 37) % 500 + 10))
    return rows


def timed_query(conn, sql, params, repeat=20):
    """跑 repeat 次，返回（最快一次耗时毫秒，结果）"""
    best = 10 ** 9
    result = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = conn.execute(sql, params).fetchall()
        dt = (time.perf_counter() - t0) * 1000
        if dt < best:
            best = dt
    return best, result


def plan(conn, sql, params):
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    return " ｜ ".join(r[3] for r in rows)


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    print("=" * 64)
    print("一、造 10 万行数据（无索引）")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 大表 (
            编号 INTEGER PRIMARY KEY,
            手机号 TEXT NOT NULL,
            城市 TEXT NOT NULL,
            金额 INTEGER NOT NULL
        )
    """)
    rows = make_rows()
    t0 = time.perf_counter()
    cur.executemany("INSERT INTO 大表 (编号, 手机号, 城市, 金额) VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    insert_no_idx = time.perf_counter() - t0
    size0 = os.path.getsize(DB)
    print("插入 %d 行（无索引）耗时 %.3f 秒 ｜ 库文件 %.2f MB" % (N, insert_no_idx, size0 / 1024 / 1024))

    target = "13800001234"
    sql = "SELECT 编号, 手机号, 城市, 金额 FROM 大表 WHERE 手机号 = ?"

    print()
    print("=" * 64)
    print("二、没索引：按手机号查 1 个人 = 从头扫到尾（SCAN）")
    print("=" * 64)
    print("执行计划：", plan(conn, sql, (target,)))
    ms_scan, r1 = timed_query(conn, sql, (target,))
    print("查询结果：", r1)
    print("20 次里最快一次：%.3f 毫秒" % ms_scan)
    print("为什么慢：手机号列没有目录，只能从第 1 行读到第 100000 行，逐行比对。")

    print()
    print("=" * 64)
    print("三、建索引：CREATE INDEX（给手机号列编一本目录）")
    print("=" * 64)
    t0 = time.perf_counter()
    cur.execute("CREATE INDEX idx_手机号 ON 大表 (手机号)")
    conn.commit()
    create_ms = (time.perf_counter() - t0) * 1000
    size1 = os.path.getsize(DB)
    print("CREATE INDEX 耗时 %.1f 毫秒 ｜ 库文件 %.2f MB → %.2f MB（多了 %.2f MB）" % (
        create_ms, size0 / 1024 / 1024, size1 / 1024 / 1024, (size1 - size0) / 1024 / 1024))
    print("索引大小约 %.0f KB ≈ 每行 %.0f 字节（手机号 11 字节 + 行号 6 字节 + B 树开销）" % (
        (size1 - size0) / 1024, (size1 - size0) / N))

    print()
    print("=" * 64)
    print("四、有索引：同一条 SQL，执行计划从 SCAN 变 SEARCH")
    print("=" * 64)
    print("执行计划：", plan(conn, sql, (target,)))
    ms_idx, r2 = timed_query(conn, sql, (target,))
    print("查询结果：", r2)
    print("20 次里最快一次：%.4f 毫秒（比全表扫快 %.0f 倍）" % (ms_idx, ms_scan / ms_idx if ms_idx else 0))
    print("结果一致？", r1 == r2)
    print("原理：索引是一棵排好序的 B 树（≈ 字典的拼音目录），10 万行只需翻约 17 次就能定位。")

    # 索引对「范围查询 / 排序」也有效
    sql2 = "SELECT COUNT(*) FROM 大表 WHERE 手机号 >= ? AND 手机号 < ?"
    p2 = ("13800001000", "13800002000")
    print("范围查询（1000 个号段）：", plan(conn, sql2, p2))
    ms_range, cnt = timed_query(conn, sql2, p2, repeat=5)
    print("  命中 %d 行 ｜ 最快 %.3f 毫秒" % (cnt[0][0], ms_range))

    print()
    print("=" * 64)
    print("五、索引的代价：查询快了，写入慢了、占地大了")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 大表2 (
            编号 INTEGER PRIMARY KEY,
            手机号 TEXT NOT NULL,
            城市 TEXT NOT NULL,
            金额 INTEGER NOT NULL
        )
    """)
    cur.execute("CREATE INDEX idx2_手机号 ON 大表2 (手机号)")   # 先建索引再插数据
    conn.commit()
    t0 = time.perf_counter()
    cur.executemany("INSERT INTO 大表2 (编号, 手机号, 城市, 金额) VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    insert_with_idx = time.perf_counter() - t0
    print("插入同样 %d 行：无索引 %.3f 秒 ｜ 有索引 %.3f 秒（慢 %.2f 倍）" % (
        N, insert_no_idx, insert_with_idx, insert_with_idx / insert_no_idx))
    print("每插一行，数据库要同时更新「表」和「索引目录」两份 → 写多付一次工；")
    print("所以索引不是越多越好：只给「经常拿来查 / 排序 / 连接」的列建。")

    cur.execute("DROP INDEX idx2_手机号")
    conn.commit()
    conn.close()
    print()
    print("一句话记住：索引 = 用「写入变慢 + 占空间」换「查询变快」；")
    print("            WHERE / ORDER BY / JOIN 里常出现的列才建，建完用 EXPLAIN QUERY PLAN 验证真的走了索引。")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、造 10 万行数据（无索引）
================================================================
插入 100000 行（无索引）耗时 0.093 秒 ｜ 库文件 2.85 MB

================================================================
二、没索引：按手机号查 1 个人 = 从头扫到尾（SCAN）
================================================================
执行计划： SCAN 大表
查询结果： [(1234, '13800001234', '广州', 168)]
20 次里最快一次：5.318 毫秒
为什么慢：手机号列没有目录，只能从第 1 行读到第 100000 行，逐行比对。

================================================================
三、建索引：CREATE INDEX（给手机号列编一本目录）
================================================================
CREATE INDEX 耗时 43.0 毫秒 ｜ 库文件 2.85 MB → 4.74 MB（多了 1.89 MB）
索引大小约 1936 KB ≈ 每行 20 字节（手机号 11 字节 + 行号 6 字节 + B 树开销）

================================================================
四、有索引：同一条 SQL，执行计划从 SCAN 变 SEARCH
================================================================
执行计划： SEARCH 大表 USING INDEX idx_手机号 (手机号=?)
查询结果： [(1234, '13800001234', '广州', 168)]
20 次里最快一次：0.0296 毫秒（比全表扫快 180 倍）
结果一致？ True
原理：索引是一棵排好序的 B 树（≈ 字典的拼音目录），10 万行只需翻约 17 次就能定位。
范围查询（1000 个号段）： SEARCH 大表 USING COVERING INDEX idx_手机号 (手机号>? AND 手机号<?)
  命中 1000 行 ｜ 最快 0.059 毫秒

================================================================
五、索引的代价：查询快了，写入慢了、占地大了
================================================================
插入同样 100000 行：无索引 0.093 秒 ｜ 有索引 0.152 秒（慢 1.63 倍）
每插一行，数据库要同时更新「表」和「索引目录」两份 → 写多付一次工；
所以索引不是越多越好：只给「经常拿来查 / 排序 / 连接」的列建。

一句话记住：索引 = 用「写入变慢 + 占空间」换「查询变快」；
            WHERE / ORDER BY / JOIN 里常出现的列才建，建完用 EXPLAIN QUERY PLAN 验证真的走了索引。
```

### 代码拆解：索引为什么快

#### 1. 没有索引：SCAN（全表扫）

```text
SCAN 大表
```

意思是从第 1 行读到第 100000 行，每行拿 `手机号` 跟 `'13800001234'` 比一次，比中才停下。10 万行就是最多 10 万次比较，实测 5.318 毫秒。

#### 2. 有索引：SEARCH（走目录）

```text
SEARCH 大表 USING INDEX idx_手机号 (手机号=?)
```

索引是一棵排好序的 **B 树**（可以想成字典的拼音目录）：

- 每个目录条目存「手机号 + 这一行在表里的位置（rowid）」；
- 条目按手机号排好序，查找时每次比较都能排除一半，10 万行最多翻约 17 次（第 9 步手算）；
- 找到手机号后顺着 rowid 回表拿那一行的 `城市 / 金额`，不用从头读。

**`USING INDEX` 和 `USING COVERING INDEX` 的区别**（实测对比）：

| 查询 | 执行计划（实测） | 要不要回表 |
|---|---|---|
| `SELECT 编号, 手机号, 城市, 金额 ... WHERE 手机号 = ?` | `USING INDEX idx_手机号` | 要：索引里只有手机号和 rowid，`城市 / 金额` 得回表取 |
| `SELECT 编号 ... WHERE 手机号 = ?` | `USING COVERING INDEX idx_手机号` | 不用：`编号 INTEGER PRIMARY KEY` 就是 rowid 的别名，索引里全有 |
| `SELECT COUNT(*) ... WHERE 手机号 >= ? AND 手机号 < ?` | `USING COVERING INDEX idx_手机号` | 不用：数数只要看索引条目 |

「覆盖索引（covering index）」= 查询要的列索引里全有，连回表都省了，所以最快。判断有没有走索引只看两个词：**`SEARCH ... USING INDEX`（或 `USING COVERING INDEX`）= 走了；`SCAN` = 全表扫。**

#### 3. 范围查询也能走索引

```text
SELECT COUNT(*) FROM 大表 WHERE 手机号 >= ? AND 手机号 < ?
```

因为索引是按手机号排好序的，`13800001000` 到 `13800002000` 这一段在目录里是**连续的一段**，顺着扫过去即可，命中 1000 行只花 0.059 毫秒。排序（`ORDER BY 手机号`）同理可以省掉排序步骤。

#### 4. 索引的代价：查询快了，写入慢了、占地大了

| 指标 | 无索引 | 有索引 | 变化 |
|---|---|---|---|
| 按手机号查 1 人 | 5.318 毫秒（SCAN） | 0.0296 毫秒（SEARCH） | 快约 180 倍 |
| 插 10 万行 | 0.093 秒 | 0.152 秒 | 慢 1.63 倍 |
| 库文件 | 2.85 MB | 4.74 MB | 多 1.89 MB |

原因：每插一行，数据库要同时更新「表」和「索引目录」两份；目录本身也要占磁盘。所以**索引不是越多越好**。

#### 5. 什么样的列值得建索引？看「选择性」

选择性 = 这一列去重后有多少个不同的值 ÷ 总行数。

| 列 | 去重值 | 选择性 | 查一次命中多少行 | 值不值得建 |
|---|---|---|---|---|
| 手机号 | 100000 | 100% | 1 行 | 非常值得 |
| 金额 | 500 | 0.5% | 约 200 行 | 看情况 |
| 城市 | 5 | 0.005% | 20000 行（20%） | 不值得（回表 2 万次不如全表扫） |

**经验法则**：经常出现在 `WHERE` / `ORDER BY` / `JOIN ON` 里、且选择性高的列，才建索引；建完一定用 `EXPLAIN QUERY PLAN` 验证真的走了索引。

#### 6. 复合索引与最左前缀（拓展，了解即可）

如果经常按「城市 + 金额」一起查，可以建 `CREATE INDEX idx ON 表 (城市, 金额)`。它相当于先按城市排、同城市内再按金额排，所以：

- `WHERE 城市 = ? AND 金额 > ?` → 走索引；
- 只写 `WHERE 金额 > ?` → **不走**（跳过了最左边的城市列，像查字典不按拼音直接翻后面的字）。

---

## 第 8 步：综合实战——把 40 条标注留言存进 SQLite 做分组统计（约 12 分钟）

### 这一步解决什么问题

把第 1 步 CSV 里的 40 条留言完整搬进 `留言库38.db`，用 6 组真实查询回答业务问题，把结果和第 1 步的 Python 循环逐项对账，最后落盘一份 `数据库报告38.md` 和一份 `数据库数据38.json`。

### 新增或改动了什么

- 新增 `day38_import.py`：读 CSV → 建 `留言` 表（`CHECK (标签 IN ('好评','差评'))`）→ `executemany` 导入 → 建 `idx_留言_标签` 索引 → 跑 6 组查询 → 一致性校验 → 写报告与 JSON。
- 表结构：`编号 TEXT PRIMARY KEY` / `留言 TEXT NOT NULL` / `标签 TEXT NOT NULL CHECK (...)`。
- 6 组查询：标签分布与占比、字数统计、提到退款、8 个关键词 × 标签命中矩阵、最长 3 条差评、差评长留言 vs 短留言的退款提及率。
- 产物：`code/留言库38.db`、`code/数据库报告38.md`、`code/数据库数据38.json`。

### 验证点（看到这几行就算过）

- 导入 40 行，库文件 16.0 KB，`integrity_check = ok`，索引 `idx_留言_标签` 存在。
- 标签分布：好评 20（50.0%）/ 差评 20（50.0%）。
- 字数：好评 315 字 / 15.75；差评 381 字 / 19.05；全部 696 字 / 17.40（最短 10 / 最长 31）。
- 提到退款：8 条，好评 0 / 20（0.0%），差评 8 / 20（40.0%），编号 002、004、006、008、011、029、037、040。
- 关键词矩阵：团长 5/2/7（28.6% 差评）、苹果 2/3/5（60.0%）、配送 4/2/6（33.3%）、包装 3/3/6（50.0%）、自提点 1/3/4（75.0%）、新鲜 4/1/5（20.0%）、价格 4/1/5（20.0%）、缺货 1/2/3（66.7%）。
- 差评长留言（≥20 字）7 条，提到退款 4 条（57.1%）；短留言 13 条，提到退款 4 条（30.8%）。
- 一致性校验 6 项全部「一致」，`全部一致？ True`。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_import.py —— 第 38 课·第 8 站（综合实战）：把 40 条标注留言存进 SQLite，用 SQL 做分组统计

数据来源：code/标注留言.csv（第 18 课语料，40 条，好评 20 / 差评 20）
产出：
    code/留言库38.db       SQLite 数据库文件
    code/数据库报告38.md    实测报告（表格 + 结论）
    code/数据库数据38.json  全部关键数字（供自检与复盘）

用法：
    python day38_import.py
"""
import csv
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言库38.db")
REPORT = os.path.join(HERE, "数据库报告38.md")
DATA_JSON = os.path.join(HERE, "数据库数据38.json")

KEYWORDS = ["团长", "苹果", "配送", "包装", "自提点", "新鲜", "价格", "缺货"]


def load_csv():
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    return rows


def main():
    rows = load_csv()
    if os.path.exists(DB):
        os.remove(DB)

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,                          -- 001..040，主键唯一
            留言 TEXT NOT NULL,                             -- 正文
            标签 TEXT NOT NULL CHECK (标签 IN ('好评','差评'))  -- 只许两种标签
        )
    """)
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    conn.commit()
    cur.execute("CREATE INDEX idx_留言_标签 ON 留言 (标签)")
    conn.commit()

    integrity = cur.execute("PRAGMA integrity_check").fetchone()[0]
    total = cur.execute("SELECT COUNT(*) FROM 留言").fetchone()[0]
    size_kb = os.path.getsize(DB) / 1024
    print("=" * 64)
    print("一、导入：CSV 40 行 → SQLite 表「留言」")
    print("=" * 64)
    print("导入 %d 行 ｜ 库文件 %.1f KB ｜ integrity_check = %s" % (total, size_kb, integrity))
    print("表结构：")
    for r in cur.execute("PRAGMA table_info(留言)").fetchall():
        print("  %s %s notnull=%d pk=%d" % (r[1], r[2], r[3], r[5]))
    print("索引：", [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")])

    data = {"rows": total, "db_kb": round(size_kb, 1), "integrity": integrity}

    # ---------- 查询 1：标签分布 ----------
    print()
    print("=" * 64)
    print("二、查询 1：标签分布（GROUP BY + 占比）")
    print("=" * 64)
    q1 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1) AS 占比
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    for 标签, 条数, 占比 in q1:
        print("  %s：%d 条（%.1f%%）" % (标签, 条数, 占比))
    data["label_counts"] = {r[0]: r[1] for r in q1}

    # ---------- 查询 2：字数统计 ----------
    print()
    print("=" * 64)
    print("三、查询 2：字数统计（AVG / SUM / MIN / MAX + LENGTH）")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数,
               MIN(LENGTH(留言)) AS 最短, MAX(LENGTH(留言)) AS 最长
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    print("标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长")
    for r in q2:
        print("  %s | %d | %d | %.2f | %d | %d" % r)
    all_stat = cur.execute(
        "SELECT COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2), MIN(LENGTH(留言)), MAX(LENGTH(留言)) FROM 留言"
    ).fetchone()
    print("  全部 | %d | %d | %.2f | %d | %d" % all_stat)
    data["len_by_label"] = {r[0]: {"n": r[1], "sum": r[2], "avg": r[3], "min": r[4], "max": r[5]}
                            for r in q2}
    data["len_all"] = {"n": all_stat[0], "sum": all_stat[1], "avg": all_stat[2],
                       "min": all_stat[3], "max": all_stat[4]}

    # ---------- 查询 3：提到「退款」 ----------
    print()
    print("=" * 64)
    print("四、查询 3：提到「退款」的留言（WHERE + LIKE + 交叉统计）")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 标签,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到,
               COUNT(*) AS 合计
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    for 标签, 提, 合 in q3:
        print("  %s：提到退款 %d / %d 条（%.1f%%）" % (标签, 提, 合, 提 / 合 * 100))
    refund_ids = [r[0] for r in cur.execute(
        "SELECT 编号 FROM 留言 WHERE 留言 LIKE '%退款%' ORDER BY 编号")]
    print("  编号：%s" % "、".join(refund_ids))
    data["refund"] = {"by_label": {r[0]: {"hit": r[1], "total": r[2]} for r in q3},
                      "ids": refund_ids, "total": len(refund_ids)}

    # ---------- 查询 4：关键词 × 标签 命中矩阵 ----------
    print()
    print("=" * 64)
    print("五、查询 4：8 个关键词 × 标签 命中矩阵（SUM(CASE WHEN ...) 交叉表）")
    print("=" * 64)
    cols = ",\n               ".join(
        "SUM(CASE WHEN 标签 = '好评' AND 留言 LIKE '%%%s%%' THEN 1 ELSE 0 END) AS \"好评_%s\",\n"
        "               SUM(CASE WHEN 标签 = '差评' AND 留言 LIKE '%%%s%%' THEN 1 ELSE 0 END) AS \"差评_%s\""
        % (k, k, k, k) for k in KEYWORDS)
    matrix_rows = cur.execute("SELECT " + cols + " FROM 留言").fetchone()
    matrix = {}
    print("关键词 | 好评提及 | 差评提及 | 合计 | 差评占比")
    for i, k in enumerate(KEYWORDS):
        good_hit = matrix_rows[i * 2]
        bad_hit = matrix_rows[i * 2 + 1]
        tot = good_hit + bad_hit
        matrix[k] = {"好评": good_hit, "差评": bad_hit, "合计": tot}
        print("  %s | %d | %d | %d | %.1f%%" % (k, good_hit, bad_hit, tot, bad_hit / tot * 100))
    data["keyword_matrix"] = matrix

    # ---------- 查询 5：最长的 3 条差评 ----------
    print()
    print("=" * 64)
    print("六、查询 5：最长的 3 条差评（ORDER BY + LIMIT）")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 编号, LENGTH(留言), 留言 FROM 留言
        WHERE 标签 = '差评' ORDER BY LENGTH(留言) DESC, 编号 LIMIT 3
    """).fetchall()
    for 编号, 字数, 留言 in q5:
        print("  %s ｜ %d 字 ｜ %s" % (编号, 字数, 留言))
    data["top3_bad"] = [{"id": r[0], "len": r[1], "text": r[2]} for r in q5]

    # ---------- 查询 6：差评里的长留言（>=20 字）是否更爱提退款 ----------
    print()
    print("=" * 64)
    print("七、查询 6：差评里「长留言（>=20 字）」vs「短留言」的退款提及率")
    print("=" * 64)
    q6 = cur.execute("""
        SELECT CASE WHEN LENGTH(留言) >= 20 THEN '长留言(>=20字)' ELSE '短留言(<20字)' END AS 分组,
               COUNT(*) AS 条数,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到退款,
               ROUND(SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS 提及率
        FROM 留言 WHERE 标签 = '差评'
        GROUP BY 分组 ORDER BY 分组
    """).fetchall()
    for 分组, 条数, 提, 率 in q6:
        print("  %s：%d 条，提到退款 %d 条（%.1f%%）" % (分组, 条数, 提, 率))
    data["bad_long_short"] = {r[0]: {"n": r[1], "refund": r[2], "rate": r[3]} for r in q6}

    # ---------- 一致性：SQL 结果 vs 第 1 站 CSV 纯 Python 结果 ----------
    print()
    print("=" * 64)
    print("八、一致性校验：SQL 结果 == 第 1 站 CSV 纯 Python 结果")
    print("=" * 64)
    py_good = sum(1 for r in rows if r[2] == "好评")
    py_bad = sum(1 for r in rows if r[2] == "差评")
    py_refund = sum(1 for r in rows if "退款" in r[1])
    py_bad_len = sum(len(r[1]) for r in rows if r[2] == "差评")
    py_good_len = sum(len(r[1]) for r in rows if r[2] == "好评")
    checks = [
        ("好评条数", py_good, data["label_counts"]["好评"]),
        ("差评条数", py_bad, data["label_counts"]["差评"]),
        ("提到退款条数", py_refund, data["refund"]["total"]),
        ("好评总字数", py_good_len, data["len_by_label"]["好评"]["sum"]),
        ("差评总字数", py_bad_len, data["len_by_label"]["差评"]["sum"]),
        ("全部总字数", sum(len(r[1]) for r in rows), data["len_all"]["sum"]),
    ]
    all_same = True
    for name, a, b in checks:
        same = (a == b)
        all_same = all_same and same
        print("  %s：Python %d ｜ SQL %d ｜ %s" % (name, a, b, "一致" if same else "不一致！"))
    print("全部一致？", all_same)
    data["consistency_all_same"] = all_same

    conn.close()

    # ---------- 写 JSON ----------
    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------- 写 Markdown 报告 ----------
    md = []
    md.append("# 第 38 课实测报告：把 40 条标注留言存进 SQLite\n")
    md.append("- 数据源：`code/标注留言.csv`（40 条，好评 20 / 差评 20）")
    md.append("- 数据库：`code/留言库38.db`（%.1f KB，integrity_check = %s）" % (size_kb, integrity))
    md.append("- 运行：`python day38_import.py`（本机 Python %s / SQLite %s）\n" % (
        ".".join(str(x) for x in __import__("sys").version_info[:3]), sqlite3.sqlite_version))
    md.append("## 一、标签分布\n")
    md.append("| 标签 | 条数 | 占比 |")
    md.append("|---|---|---|")
    for 标签, 条数, 占比 in q1:
        md.append("| %s | %d | %.1f%% |" % (标签, 条数, 占比))
    md.append("\n## 二、字数统计\n")
    md.append("| 标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长 |")
    md.append("|---|---|---|---|---|---|")
    for r in q2:
        md.append("| %s | %d | %d | %.2f | %d | %d |" % r)
    md.append("| 全部 | %d | %d | %.2f | %d | %d |" % all_stat)
    md.append("\n## 三、提到「退款」的留言\n")
    md.append("- 共 **%d** 条，编号：%s" % (len(refund_ids), "、".join(refund_ids)))
    for 标签, 提, 合 in q3:
        md.append("- %s：%d / %d 条（%.1f%%）" % (标签, 提, 合, 提 / 合 * 100))
    md.append("\n## 四、关键词 × 标签 命中矩阵\n")
    md.append("| 关键词 | 好评提及 | 差评提及 | 合计 | 差评占比 |")
    md.append("|---|---|---|---|---|")
    for k in KEYWORDS:
        m = matrix[k]
        md.append("| %s | %d | %d | %d | %.1f%% |" % (
            k, m["好评"], m["差评"], m["合计"], m["差评"] / m["合计"] * 100))
    md.append("\n## 五、最长的 3 条差评\n")
    md.append("| 编号 | 字数 | 留言 |")
    md.append("|---|---|---|")
    for r in q5:
        md.append("| %s | %d | %s |" % r)
    md.append("\n## 六、差评长留言 vs 短留言\n")
    md.append("| 分组 | 条数 | 提到退款 | 提及率 |")
    md.append("|---|---|---|---|")
    for 分组, 条数, 提, 率 in q6:
        md.append("| %s | %d | %d | %.1f%% |" % (分组, 条数, 提, 率))
    md.append("\n## 七、结论\n")
    md.append("1. SQL 的 `GROUP BY` / `COUNT` / `AVG` / `CASE WHEN` 与第 1 站 Python 循环结果逐项一致（%s）。" % all_same)
    md.append("2. 「提到退款」%d 条全部是差评（第 18 课列联表的数据库版本）。" % len(refund_ids))
    md.append("3. 差评平均 %.2f 字，比好评 %.2f 字长 %.2f 字——抱怨的人写得更多。" % (
        data["len_by_label"]["差评"]["avg"], data["len_by_label"]["好评"]["avg"],
        data["len_by_label"]["差评"]["avg"] - data["len_by_label"]["好评"]["avg"]))
    md.append("4. 同样 4 个问题：CSV 方案写了 4 段循环，SQL 方案写了 4 句查询，且换新问题只需改 SQL 不用改程序结构。\n")
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md))

    print()
    print("已写出：%s" % REPORT)
    print("已写出：%s" % DATA_JSON)


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
一、导入：CSV 40 行 → SQLite 表「留言」
================================================================
导入 40 行 ｜ 库文件 16.0 KB ｜ integrity_check = ok
表结构：
  编号 TEXT notnull=0 pk=1
  留言 TEXT notnull=1 pk=0
  标签 TEXT notnull=1 pk=0
索引： ['idx_留言_标签']

================================================================
二、查询 1：标签分布（GROUP BY + 占比）
================================================================
  好评：20 条（50.0%）
  差评：20 条（50.0%）

================================================================
三、查询 2：字数统计（AVG / SUM / MIN / MAX + LENGTH）
================================================================
标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长
  好评 | 20 | 315 | 15.75 | 10 | 21
  差评 | 20 | 381 | 19.05 | 14 | 31
  全部 | 40 | 696 | 17.40 | 10 | 31

================================================================
四、查询 3：提到「退款」的留言（WHERE + LIKE + 交叉统计）
================================================================
  好评：提到退款 0 / 20 条（0.0%）
  差评：提到退款 8 / 20 条（40.0%）
  编号：002、004、006、008、011、029、037、040

================================================================
五、查询 4：8 个关键词 × 标签 命中矩阵（SUM(CASE WHEN ...) 交叉表）
================================================================
关键词 | 好评提及 | 差评提及 | 合计 | 差评占比
  团长 | 5 | 2 | 7 | 28.6%
  苹果 | 2 | 3 | 5 | 60.0%
  配送 | 4 | 2 | 6 | 33.3%
  包装 | 3 | 3 | 6 | 50.0%
  自提点 | 1 | 3 | 4 | 75.0%
  新鲜 | 4 | 1 | 5 | 20.0%
  价格 | 4 | 1 | 5 | 20.0%
  缺货 | 1 | 2 | 3 | 66.7%

================================================================
六、查询 5：最长的 3 条差评（ORDER BY + LIMIT）
================================================================
  001 ｜ 31 字 ｜ 团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。
  009 ｜ 30 字 ｜ 配送太慢了，说好五点到的，七点才到，饭都凉了。下次不敢买了。
  006 ｜ 24 字 ｜ 苹果收到了，包装破了，苹果压坏了三个，申请退款。

================================================================
七、查询 6：差评里「长留言（>=20 字）」vs「短留言」的退款提及率
================================================================
  短留言(<20字)：13 条，提到退款 4 条（30.8%）
  长留言(>=20字)：7 条，提到退款 4 条（57.1%）

================================================================
八、一致性校验：SQL 结果 == 第 1 站 CSV 纯 Python 结果
================================================================
  好评条数：Python 20 ｜ SQL 20 ｜ 一致
  差评条数：Python 20 ｜ SQL 20 ｜ 一致
  提到退款条数：Python 8 ｜ SQL 8 ｜ 一致
  好评总字数：Python 315 ｜ SQL 315 ｜ 一致
  差评总字数：Python 381 ｜ SQL 381 ｜ 一致
  全部总字数：Python 696 ｜ SQL 696 ｜ 一致
全部一致？ True

已写出：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\数据库报告38.md
已写出：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\数据库数据38.json
```

### 代码拆解

| 代码 / 查询 | 作用 | 要点 |
|---|---|---|
| `CREATE TABLE 留言 (... CHECK (标签 IN ('好评','差评')))` | 建表 + 标签白名单 | 想插「中评」直接被拦下（自检 G3 验证） |
| `executemany("INSERT INTO 留言 ...", rows)` | 40 行一次性导入 | `rows` 是 `(编号, 留言, 标签)` 元组列表 |
| `CREATE INDEX idx_留言_标签 ON 留言 (标签)` | 给标签建索引 | 分组 / 筛选标签时可用；小表提升不明显，但结构上先养成习惯 |
| `PRAGMA integrity_check` | 体检 | 返回 `ok` 表示库文件结构没坏 |
| `ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1)` | 占比 | 子查询算出总数 40；`100.0` 防整数除法 |
| `SUM(CASE WHEN 标签='好评' AND 留言 LIKE '%团长%' THEN 1 ELSE 0 END)` | 交叉表的一格 | 8 个关键词 × 2 个标签 = 16 个这样的 SUM，拼成一行 16 列 |
| `CASE WHEN LENGTH(留言) >= 20 THEN '长留言(>=20字)' ELSE '短留言(<20字)' END` | 分组前先打标签 | 可以 GROUP BY 一个「算出来的列」 |
| `json.dump(data, f, ensure_ascii=False, indent=2)` | 写 JSON | `ensure_ascii=False` 中文不转义（第 10 课） |
| `open(REPORT, "w", encoding="utf-8", newline="\n")` | 写报告 | `newline="\n"` 固定 LF，避免 Windows 的 CRLF 让字节数飘 |

### 业务结论：数据库帮你看出来的 4 件事

1. **SQL 与 Python 结果逐项一致**：好评 20、差评 20、退款 8、好评 315 字、差评 381 字、全部 696 字——6 项全对。说明 SQL 不是「另一套答案」，只是换一种方式算同一件事。
2. **提到退款的 8 条全是差评**（第 18 课列联表的数据库版本）：好评 0 条提到退款，差评 40% 提到退款——「退款」是差评的强信号。
3. **差评平均比好评长 3.30 字**（19.05 vs 15.75）：抱怨的人写得更多。进一步分组：差评里 ≥20 字的长留言 7 条，退款提及率 57.1%；<20 字的短留言 13 条，退款提及率 30.8%——**写得越长，越可能在要求退款**。
4. **关键词的情绪倾向一目了然**：自提点 75.0% 是差评、缺货 66.7% 是差评、苹果 60.0% 是差评；而新鲜、价格只有 20.0% 是差评（80% 是好评）。这张矩阵如果换回 CSV 手写，要写 16 段计数循环；SQL 只要一行 16 个 `SUM(CASE WHEN ...)`。

### 第 1 步 CSV vs 第 8 步 SQLite 对照总表

| 维度 | CSV + Python 循环 | SQLite + SQL |
|---|---|---|
| 回答 4 个问题的代码量 | 4 段循环（约 60 行） | 4 句 SQL（约 25 行，且不含缩进逻辑） |
| 换一个新问题 | 重写循环 | 改一句 SQL |
| 交叉统计 | 两层字典，易错 | `SUM(CASE WHEN ...)` 一行一列 |
| 排序 + Top-N | `sort(key=lambda ...)` + 切片 | `ORDER BY ... LIMIT n` |
| 分页 | 自己算切片 | `LIMIT n OFFSET m` |
| 改一条数据 | 整表重写 | `UPDATE ... WHERE 编号 = ?` |
| 并发写 | 互相覆盖 | 事务 + 锁 |
| 10 万行按手机号查 | 全表扫 | 索引后快约 180 倍 |
| 数据校验 | 靠自觉 | `PRIMARY KEY` / `CHECK` / `NOT NULL` / `integrity_check` |

### 小练习：给报告加第 7 个查询（先想，答案在下面）

题目：查「每条留言的字数」并统计「字数 ≥ 25 的留言有几条，其中差评几条」。

**参考答案：**

```python
rows = cur.execute("""
    SELECT COUNT(*) AS 条数,
           SUM(CASE WHEN 标签 = '差评' THEN 1 ELSE 0 END) AS 差评数
    FROM 留言 WHERE LENGTH(留言) >= 25
""").fetchone()
print(rows)
```

实测（在 `留言库38.db` 上跑）：字数 ≥ 25 的留言共 **2 条**（001 31 字、009 30 字），两条都是差评。如果把门槛降到 24 字，会多出 006 和 008（各 24 字），共 4 条——所以边界条件 `>=` 还是 `>` 一定要写清楚。

---

## 第 9 步：数学手算——9 段小账，把数据库的数字算明白（约 10 分钟）

### 这一步解决什么问题

数学薄弱不怕，本课用到的全是小学算术 + 一个 log2。这一步用 `fractions.Fraction` 做精确分数（不写死小数），把前面所有关键数字亲手推一遍：占比、平均数、NULL 的分母、整数除法、二分次数、索引体积、写入放大、事务守恒、选择性。

### 新增或改动了什么

- 新增 `day38_handcalc.py`：9 段手算，每段对应数据库里的一个真实数字。
- `Fraction(分子, 分母)`：精确分数，`Fraction(381, 20)` 直接打印 `381/20`，不会变成 19.049999。
- `math.log2(n)`：以 2 为底的对数；`math.ceil` 向上取整。

### 验证点（看到这几行就算过）

- 8 ÷ 20 = 2/5 = 40.0000%；315 ÷ 696 = 105/232 ≈ 45.2586%。
- 好评 315 ÷ 20 = 63/4 = 15.75；差评 381 ÷ 20 = 19.05；全部 696 ÷ 40 = 87/5 = 17.40；差 − 好 = 33/10 = 3.30 字。
- AVG 在 1,1,2,NULL,3 上 = 7 ÷ 4 = 1.75（不是 7 ÷ 5 = 1.40）。
- `SELECT 7/20` → 0；`SELECT 7*100.0/20` → 35.0。
- log2(100000) = 16.6096 → 向上取整 **17 次**；log2(1000000) = 19.9316 → 20 次。
- 索引理论体积 100000 × 17 = 1,700,000 字节 = 1.62 MB；实测约 1.89 MB（每行 19.8 字节）。
- 写入放大 0.152 ÷ 0.093 = 152/93 ≈ 1.63 倍；每行多 0.59 微秒。
- 事务中途 600 + 300 = 900（少 100）→ 回滚回 1000。
- 选择性：手机号 100.000%、金额 0.500%、城市 0.005%（查杭州命中 20000 行 = 20.0%）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_handcalc.py —— 第 38 课·第 9 站：数学薄弱也能算明白的 8 段手算

用 fractions.Fraction 做精确分数（不写死小数），每段都对应数据库里的一个真实数字：
    ① 占比与分数：8/20、20/40、315/696
    ② 平均数：SUM ÷ COUNT（315÷20、381÷20、696÷40）
    ③ AVG 遇 NULL 怎么算：7 ÷ 4 而不是 7 ÷ 5
    ④ SQLite 整数除法陷阱：1/2 = 0，要写 1.0/2
    ⑤ 二分查找次数：log2(100000) ≈ 16.61 → 17 次
    ⑥ 索引体积估算：10 万行 × 每行约 17 字节 → 约 1.62 MB
    ⑦ 写入放大：0.093 → 0.152 秒，每行多花多少微秒
    ⑧ 事务守恒账：中途 600+300=900（少了 100）→ 回滚回 1000

用法：
    python day38_handcalc.py
"""
import math
import sqlite3
from fractions import Fraction


def pct(fr):
    return "%.4f%%" % (float(fr) * 100)


def main():
    print("=" * 64)
    print("① 占比与分数：把「几分之几」变成「百分之几」")
    print("=" * 64)
    for label, num, den in [("提到退款的差评占比", 8, 20), ("好评占全部", 20, 40),
                            ("好评字数占全部", 315, 696), ("差评字数占全部", 381, 696),
                            ("差评长留言占比", 7, 20), ("差评长留言里提到退款", 4, 7)]:
        fr = Fraction(num, den)
        print("  %s：%d ÷ %d = %s ≈ %s" % (label, num, den, fr, pct(fr)))
    print("  手算口诀：百分之几 = 分子 ÷ 分母 × 100，先写成分数再约分不容易错。")

    print()
    print("=" * 64)
    print("② 平均数：总和 ÷ 个数（和 CSV 统计、SQL AVG 完全一致）")
    print("=" * 64)
    for label, s, n in [("好评", 315, 20), ("差评", 381, 20), ("全部", 696, 40)]:
        fr = Fraction(s, n)
        print("  %s：%d ÷ %d = %s = %.2f 字" % (label, s, n, fr, float(fr)))
    diff = Fraction(381, 20) - Fraction(315, 20)
    print("  差评比好评平均多：%.2f − %.2f = %s = %.2f 字" % (
        381 / 20, 315 / 20, diff, float(diff)))
    print("  校验：差评平均 > 好评平均（19.05 > 15.75）→ 抱怨的人写得更长。")

    print()
    print("=" * 64)
    print("③ AVG 遇到 NULL：分母是「非 NULL 的个数」，不是总行数")
    print("=" * 64)
    vals = [1, 1, 2, None, 3]
    non_null = [v for v in vals if v is not None]
    s = sum(non_null)
    print("  5 行数据：%s" % vals)
    print("  COUNT(*) = %d（行数）｜ COUNT(x) = %d（非 NULL 个数）｜ SUM(x) = %d" % (
        len(vals), len(non_null), s))
    print("  AVG(x) = SUM ÷ COUNT(x) = %d ÷ %d = %s = %.2f" % (
        s, len(non_null), Fraction(s, len(non_null)), s / len(non_null)))
    print("  如果误用 5 当分母：%d ÷ 5 = %.2f（错！把 NULL 当成了 0）" % (s, s / 5))
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.executemany("INSERT INTO t VALUES (?)", [(v,) for v in vals])
    r = conn.execute("SELECT COUNT(*), COUNT(x), SUM(x), AVG(x) FROM t").fetchone()
    print("  SQLite 实测：COUNT(*)=%d ｜ COUNT(x)=%d ｜ SUM=%s ｜ AVG=%s" % r)
    conn.close()

    print()
    print("=" * 64)
    print("④ SQLite 的整数除法：7 * 100 / 20 会丢小数")
    print("=" * 64)
    conn = sqlite3.connect(":memory:")
    for expr in ["7 / 20", "7 * 100 / 20", "7 * 100.0 / 20", "1 / 2", "1.0 / 2", "ROUND(7 * 100.0 / 20, 1)"]:
        v = conn.execute("SELECT " + expr).fetchone()[0]
        print("  SELECT %-28s → %s（类型 %s）" % (expr, v, type(v).__name__))
    conn.close()
    print("  手算：7 ÷ 20 = 0.35；7 × 100 ÷ 20 = 35%。SQL 里 7*100/20 两个整数相除得 35 是整数，")
    print("        但 7/20 得 0（整数截断）；写 7 * 100.0 / 20 或 7.0 / 20 才有小数。")

    print()
    print("=" * 64)
    print("⑤ 二分查找：10 万行为什么只要约 17 次比较")
    print("=" * 64)
    for n in [1_000, 100_000, 1_000_000]:
        x = math.log2(n)
        print("  log2(%d) = %.4f → 向上取整 %d 次比较（2^%d = %d ≥ %d）" % (
            n, x, math.ceil(x), math.ceil(x), 2 ** math.ceil(x), n))
    print("  每翻一次目录，候选范围减半：100000 → 50000 → 25000 → … → 1，最多 17 步。")
    print("  手算：2^10 = 1024，2^16 = 65536，2^17 = 131072，所以 10 万落在 16 和 17 之间。")

    print()
    print("=" * 64)
    print("⑥ 索引体积估算：10 万行 × 每行约 17 字节")
    print("=" * 64)
    per_row = 11 + 6   # 手机号 11 字节 + 行号（rowid）6 字节
    est = 100_000 * per_row
    print("  理论：每行 手机号 11 字节 + 行号 6 字节 = %d 字节" % per_row)
    print("        %d 行 × %d 字节 = %d 字节 = %.2f MB" % (100_000, per_row, est, est / 1024 / 1024))
    actual = 1.89 * 1024 * 1024   # day38_index.py 实测索引增加约 1.89 MB
    print("  实测：库文件增加约 1.89 MB = %.0f 字节 → 每行约 %.1f 字节" % (actual, actual / 100_000))
    print("  多出的 %.1f 字节是 B 树节点的空隙与页头（索引不是零开销的）" % (actual / 100_000 - per_row))
    print("  换算成 KB：1.89 × 1024 = %.0f KB（day38_index.py 打印约 1936 KB）" % (1.89 * 1024))

    print()
    print("=" * 64)
    print("⑦ 写入放大：每插一行多花多少时间")
    print("=" * 64)
    t_no = 0.093     # 秒（day38_index.py 当次实测）
    t_yes = 0.152
    ratio = Fraction(152, 93)
    print("  无索引 %.3f 秒 ｜ 有索引 %.3f 秒" % (t_no, t_yes))
    print("  倍数 = %.3f ÷ %.3f = %s ≈ %.2f 倍" % (t_yes, t_no, ratio, float(ratio)))
    extra = (t_yes - t_no) * 1_000_000 / 100_000
    print("  多花 %.0f 毫秒 = %d 微秒；÷ 100,000 行 = 每行多 %.2f 微秒" % (
        (t_yes - t_no) * 1000, (t_yes - t_no) * 1_000_000, extra))
    print("  （1 秒 = 1000 毫秒 = 1,000,000 微秒；0.059 秒 = 59 毫秒 = 59,000 微秒）")
    print("  结论：单行看几乎免费，但批量导入百万行时 1.63 倍就很可观 → 大批量导入可先删索引、导完再建。")

    print()
    print("=" * 64)
    print("⑧ 事务守恒账：中途总额 900 ≠ 1000，所以必须回滚")
    print("=" * 64)
    a, b = 700, 300
    print("  开始：A=%d，B=%d，总额=%d" % (a, b, a + b))
    a2 = a - 100
    print("  只做了第 ① 步（A 减 100）：A=%d，B=%d，总额=%d ← 少了 %d，钱消失了！" % (
        a2, b, a2 + b, a + b - (a2 + b)))
    print("  回滚：A 回到 %d，B=%d，总额=%d ✓" % (a, b, a + b))
    print("  正常两步：A=%d，B=%d，总额=%d ✓（总额守恒）" % (a - 100, b + 100, a - 100 + b + 100))
    print("  手算：守恒等式「A + B = 1000」在事务前后都必须成立；中途破坏它 → 回滚。")

    print()
    print("=" * 64)
    print("⑨ 选择性：什么样的列值得建索引")
    print("=" * 64)
    import os
    idx_db = os.path.join(os.path.dirname(os.path.abspath(__file__)), "索引38.db")
    c2 = sqlite3.connect(idx_db)
    n_all = c2.execute("SELECT COUNT(*) FROM 大表").fetchone()[0]
    hz = c2.execute("SELECT COUNT(*) FROM 大表 WHERE 城市 = '杭州'").fetchone()[0]
    for col in ["手机号", "城市", "金额"]:
        distinct = c2.execute("SELECT COUNT(DISTINCT %s) FROM 大表" % col).fetchone()[0]
        sel = Fraction(distinct, n_all)
        print("  %s：去重值 %d 个 ÷ 总行 %d = %s（%.3f%%）" % (
            col, distinct, n_all, sel if distinct < n_all else "1", float(sel) * 100))
    c2.close()
    print("  手机号几乎唯一（选择性 100%）→ 查 1 个号只命中 1 行，索引最值；")
    print("  城市只有 5 个值 → 查「杭州」实测命中 %d 行（%.1f%%），走索引还要回表 %d 次，不如直接全表扫。" % (
        hz, hz / n_all * 100, hz))


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
================================================================
① 占比与分数：把「几分之几」变成「百分之几」
================================================================
  提到退款的差评占比：8 ÷ 20 = 2/5 ≈ 40.0000%
  好评占全部：20 ÷ 40 = 1/2 ≈ 50.0000%
  好评字数占全部：315 ÷ 696 = 105/232 ≈ 45.2586%
  差评字数占全部：381 ÷ 696 = 127/232 ≈ 54.7414%
  差评长留言占比：7 ÷ 20 = 7/20 ≈ 35.0000%
  差评长留言里提到退款：4 ÷ 7 = 4/7 ≈ 57.1429%
  手算口诀：百分之几 = 分子 ÷ 分母 × 100，先写成分数再约分不容易错。

================================================================
② 平均数：总和 ÷ 个数（和 CSV 统计、SQL AVG 完全一致）
================================================================
  好评：315 ÷ 20 = 63/4 = 15.75 字
  差评：381 ÷ 20 = 381/20 = 19.05 字
  全部：696 ÷ 40 = 87/5 = 17.40 字
  差评比好评平均多：19.05 − 15.75 = 33/10 = 3.30 字
  校验：差评平均 > 好评平均（19.05 > 15.75）→ 抱怨的人写得更长。

================================================================
③ AVG 遇到 NULL：分母是「非 NULL 的个数」，不是总行数
================================================================
  5 行数据：[1, 1, 2, None, 3]
  COUNT(*) = 5（行数）｜ COUNT(x) = 4（非 NULL 个数）｜ SUM(x) = 7
  AVG(x) = SUM ÷ COUNT(x) = 7 ÷ 4 = 7/4 = 1.75
  如果误用 5 当分母：7 ÷ 5 = 1.40（错！把 NULL 当成了 0）
  SQLite 实测：COUNT(*)=5 ｜ COUNT(x)=4 ｜ SUM=7 ｜ AVG=1.75

================================================================
④ SQLite 的整数除法：7 * 100 / 20 会丢小数
================================================================
  SELECT 7 / 20                       → 0（类型 int）
  SELECT 7 * 100 / 20                 → 35（类型 int）
  SELECT 7 * 100.0 / 20               → 35.0（类型 float）
  SELECT 1 / 2                        → 0（类型 int）
  SELECT 1.0 / 2                      → 0.5（类型 float）
  SELECT ROUND(7 * 100.0 / 20, 1)     → 35.0（类型 float）
  手算：7 ÷ 20 = 0.35；7 × 100 ÷ 20 = 35%。SQL 里 7*100/20 两个整数相除得 35 是整数，
        但 7/20 得 0（整数截断）；写 7 * 100.0 / 20 或 7.0 / 20 才有小数。

================================================================
⑤ 二分查找：10 万行为什么只要约 17 次比较
================================================================
  log2(1000) = 9.9658 → 向上取整 10 次比较（2^10 = 1024 ≥ 1000）
  log2(100000) = 16.6096 → 向上取整 17 次比较（2^17 = 131072 ≥ 100000）
  log2(1000000) = 19.9316 → 向上取整 20 次比较（2^20 = 1048576 ≥ 1000000）
  每翻一次目录，候选范围减半：100000 → 50000 → 25000 → … → 1，最多 17 步。
  手算：2^10 = 1024，2^16 = 65536，2^17 = 131072，所以 10 万落在 16 和 17 之间。

================================================================
⑥ 索引体积估算：10 万行 × 每行约 17 字节
================================================================
  理论：每行 手机号 11 字节 + 行号 6 字节 = 17 字节
        100000 行 × 17 字节 = 1700000 字节 = 1.62 MB
  实测：库文件增加约 1.89 MB = 1981809 字节 → 每行约 19.8 字节
  多出的 2.8 字节是 B 树节点的空隙与页头（索引不是零开销的）
  换算成 KB：1.89 × 1024 = 1935 KB（day38_index.py 打印约 1936 KB）

================================================================
⑦ 写入放大：每插一行多花多少时间
================================================================
  无索引 0.093 秒 ｜ 有索引 0.152 秒
  倍数 = 0.152 ÷ 0.093 = 152/93 ≈ 1.63 倍
  多花 59 毫秒 = 59000 微秒；÷ 100,000 行 = 每行多 0.59 微秒
  （1 秒 = 1000 毫秒 = 1,000,000 微秒；0.059 秒 = 59 毫秒 = 59,000 微秒）
  结论：单行看几乎免费，但批量导入百万行时 1.63 倍就很可观 → 大批量导入可先删索引、导完再建。

================================================================
⑧ 事务守恒账：中途总额 900 ≠ 1000，所以必须回滚
================================================================
  开始：A=700，B=300，总额=1000
  只做了第 ① 步（A 减 100）：A=600，B=300，总额=900 ← 少了 100，钱消失了！
  回滚：A 回到 700，B=300，总额=1000 ✓
  正常两步：A=600，B=400，总额=1000 ✓（总额守恒）
  手算：守恒等式「A + B = 1000」在事务前后都必须成立；中途破坏它 → 回滚。

================================================================
⑨ 选择性：什么样的列值得建索引
================================================================
  手机号：去重值 100000 个 ÷ 总行 100000 = 1（100.000%）
  城市：去重值 5 个 ÷ 总行 100000 = 1/20000（0.005%）
  金额：去重值 500 个 ÷ 总行 100000 = 1/200（0.500%）
  手机号几乎唯一（选择性 100%）→ 查 1 个号只命中 1 行，索引最值；
  城市只有 5 个值 → 查「杭州」实测命中 20000 行（20.0%），走索引还要回表 20000 次，不如直接全表扫。
```

### 手算拆解：最容易错的 3 个地方

#### 错点 1：AVG 的分母不是总行数

| 行 | x 的值 | 算不算进分母 |
|---|---|---|
| 1 | 1 | 算 |
| 2 | 1 | 算 |
| 3 | 2 | 算 |
| 4 | NULL | **不算** |
| 5 | 3 | 算 |

`COUNT(*) = 5`，`COUNT(x) = 4`，`SUM(x) = 7`，所以 `AVG(x) = 7 ÷ 4 = 1.75`。把 NULL 当 0 会算成 7 ÷ 5 = 1.40——这就是「没填」和「填了 0」的区别。

#### 错点 2：SQLite 的整数除法会截断

| 写法 | 结果 | 为什么 |
|---|---|---|
| `7 / 20` | 0 | 两个都是整数，结果只留整数部分 |
| `7 * 100 / 20` | 35 | 刚好整除，看不出问题 |
| `7 * 100.0 / 20` | 35.0 | 有一个是小数，走小数除法 |
| `1 / 2` | 0 | 经典坑：算一半变成 0 |
| `1.0 / 2` | 0.5 | 正确 |

**口诀**：算比例、算占比，分子先乘 `100.0`（带小数点）。

#### 错点 3：log2 是「2 的几次方」，不是「除以 2 几次」

| n | log2(n) | 向上取整 | 含义 |
|---|---|---|---|
| 1,000 | 9.9658 | 10 | 2^10 = 1024 ≥ 1000 |
| 100,000 | 16.6096 | 17 | 2^17 = 131072 ≥ 100000 |
| 1,000,000 | 19.9316 | 20 | 2^20 = 1048576 ≥ 1000000 |

手算方法：记住 2^10 = 1024，2^20 ≈ 100 万；10 万在 2^16（65536）和 2^17（131072）之间，所以取 17。

#### 索引体积：17 字节从哪来

| 组成 | 字节数 | 说明 |
|---|---|---|
| 手机号 | 11 | 11 位数字，按 UTF-8 每个数字 1 字节 |
| 行号 rowid | 6 | 10 万以内的整数最多占 3 字节，加上变长编码与页内指针约 6 字节 |
| 合计 | 17 | 理论值；实测每行 19.8 字节，多出的 2.8 字节是 B 树页头与空隙 |

---

## 第 10 步：13 个高频坑现场复现（约 10 分钟）

### 这一步解决什么问题

数据库的报错信息其实非常直白，难的是「没见过」。这一步把初学者最常踩的 13 个坑逐个触发一遍，每个坑都打印**真实的异常类型 + 原文**，并给出排查方向。

### 新增或改动了什么

- 新增 `day38_errors.py`：用 `show_err(标题, 函数)` 包住每条错误语句，打印 `异常类型: 原文`；另有两个特殊坑（忘 commit、抢锁）单独演示。
- 学会看三类异常：`OperationalError`（SQL / 表 / 锁）、`IntegrityError`（约束）、`ProgrammingError`（调用方式）。

### 13 个坑速查表（报错原文来自实跑）

| 坑 | 错误写法 | 真实报错 | 怎么改 |
|---|---|---|---|
| 1 表名写错 | `SELECT * FROM 学生表` | `OperationalError: no such table: 学生表` | 核对表名；`sqlite_master` 查现有表 |
| 2 重复建表 | 再跑一次 `CREATE TABLE 学生` | `OperationalError: table 学生 already exists` | 加 `IF NOT EXISTS` |
| 3 关键字拼错 | `SELEC * FROM 学生` | `OperationalError: near "SELEC": syntax error` | 检查拼写，看 `near "..."` 点名 |
| 4 主键重复 | 再插 `S001` | `IntegrityError: UNIQUE constraint failed: 学生.学号` | 换编号，或 `INSERT OR REPLACE` / `UPDATE` |
| 5 非空列传 None | `INSERT ... ('S002', NULL, 30)` | `IntegrityError: NOT NULL constraint failed: 学生.姓名` | 补值，或表结构允许为空 |
| 6 CHECK 约束 | `INSERT INTO 订单 VALUES (2, -5)` | `IntegrityError: CHECK constraint failed: 金额 > 0` | 修正数据；约束是底线别绕 |
| 7 外键不存在 | 回复留言 `'999'`（不存在） | `IntegrityError: FOREIGN KEY constraint failed` | 先确认留言存在；记得 `PRAGMA foreign_keys = ON` |
| 8 占位符数量不对 | 2 个 `?` 只给 1 个值 | `ProgrammingError: Incorrect number of bindings supplied. The current statement uses 2, and there are 1 supplied.` | 数清 `?` 个数，参数用元组；单参数写 `(x,)` |
| 8b 值给多了 | 1 个 `?` 给 2 个值 | `... uses 1, and there are 2 supplied.` | 同上 |
| 8c executemany 混进字符串 | 列表里放 `"S004,赵小刚,22"` | `... uses 3, and there are 11 supplied.` | 每行必须是元组 `("S004", "赵小刚", 22)`（字符串被当成 11 个字符） |
| 9a 游标已关闭 | `cur.close()` 后再 `cur.execute` | `ProgrammingError: Cannot operate on a closed cursor.` | 别复用已关闭的游标 |
| 9b 连接已关闭 | `conn.close()` 后再 `conn.execute` | `ProgrammingError: Cannot operate on a closed database.` | 检查代码顺序：先查完再关 |
| 10 忘了 commit | `execute` 插入后直接 `close()` | 不报错！重新打开查到 `[]` | 增删改后 `conn.commit()`，或用 `with conn:` |
| 11 两个连接抢写 | a 开着事务不提交，b 写 | `OperationalError: database is locked` | 事务要短；a commit/rollback 释放锁；加大 timeout |
| 12 拼接 SQL | `"... WHERE 编号 = '" + evil + "'"` | 不报错，但返回全表 | 永远用 `?` 参数化 |
| 13 `= NULL` 判空 | `WHERE 年龄 = NULL` | 不报错，但返回 `[]` | 改 `WHERE 年龄 IS NULL` |
| 附 全角标点 | `WHERE 学号 ＝ 'S001'` | `OperationalError: near "＝": syntax error` | SQL 里标点必须英文半角 |
| 附 列名写错 | `SELECT 年龄2 FROM 学生` | `OperationalError: no such column: 年龄2` | 用 `PRAGMA table_info` 核对列名 |

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day38_errors.py —— 第 38 课·第 10 站：13 个高频坑现场复现（每个都拿到真实报错）

学习方式：先看「坑名 + 错代码」，猜会报什么错，再看本脚本跑出来的真实报错。
    坑 1  表名写错 → no such table
    坑 2  重复建表 → table already exists
    坑 3  关键字拼错 → syntax error
    坑 4  主键重复 → UNIQUE constraint failed
    坑 5  非空列为 None → NOT NULL constraint failed
    坑 6  CHECK 约束 → CHECK constraint failed
    坑 7  外键不存在 → FOREIGN KEY constraint failed
    坑 8  占位符个数不匹配 → Incorrect number of bindings supplied
    坑 9  游标 / 连接已关闭 → Cannot operate on a closed cursor / database
    坑 10 忘了 commit 就关连接 → 数据消失
    坑 11 两个连接抢写 → database is locked
    坑 12 字符串拼接 SQL → 被注入拖出全表
    坑 13 用 = NULL 判空 → 永远 0 行

用法：
    python day38_errors.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "报错38.db")
DB2 = os.path.join(HERE, "忘提交38.db")


def show_err(title, fn):
    print()
    print("-" * 64)
    print("【%s】" % title)
    try:
        r = fn()
        print("  结果：%r" % (r,))
    except Exception as e:
        print("  %s: %s" % (type(e).__name__, e))


def main():
    for p in (DB, DB2):
        if os.path.exists(p):
            os.remove(p)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("CREATE TABLE 学生 (学号 TEXT PRIMARY KEY, 姓名 TEXT NOT NULL, 年龄 INTEGER)")
    conn.execute("CREATE TABLE 订单 (单号 INTEGER PRIMARY KEY, 金额 REAL NOT NULL CHECK (金额 > 0))")
    conn.execute("CREATE TABLE 留言 (编号 TEXT PRIMARY KEY, 内容 TEXT)")
    conn.execute("""
        CREATE TABLE 回复 (
            回复编号 INTEGER PRIMARY KEY,
            留言编号 TEXT NOT NULL REFERENCES 留言(编号),
            内容 TEXT
        )
    """)
    conn.execute("INSERT INTO 学生 VALUES ('S001', '王小明', 28)")
    conn.execute("INSERT INTO 订单 VALUES (1, 59.9)")
    conn.execute("INSERT INTO 留言 VALUES ('001', '要退款')")
    conn.commit()
    print("准备完毕：报错38.db 已建好 学生 / 订单 / 留言 / 回复 四张表")

    # 坑 1
    show_err("坑 1：表名写错（学生 写成 学生表）",
             lambda: conn.execute("SELECT * FROM 学生表").fetchall())

    # 坑 2
    show_err("坑 2：重复建表（CREATE TABLE 学生 再执行一次）",
             lambda: conn.execute("CREATE TABLE 学生 (学号 TEXT PRIMARY KEY)"))

    # 坑 3
    show_err("坑 3：关键字拼错（SELECT 写成 SELEC）",
             lambda: conn.execute("SELEC * FROM 学生").fetchall())

    # 坑 4
    show_err("坑 4：主键重复（再插一次 S001）",
             lambda: conn.execute("INSERT INTO 学生 VALUES ('S001', '冒名者', 30)"))

    # 坑 5
    show_err("坑 5：非空列传 None（姓名 NOT NULL）",
             lambda: conn.execute("INSERT INTO 学生 VALUES ('S002', NULL, 30)"))

    # 坑 6
    show_err("坑 6：CHECK 约束（金额 -5 不满足 金额 > 0）",
             lambda: conn.execute("INSERT INTO 订单 VALUES (2, -5)"))

    # 坑 7
    show_err("坑 7：外键约束（回复一条不存在的留言 999）",
             lambda: conn.execute("INSERT INTO 回复 VALUES (1, '999', '抱歉')"))

    # 坑 8
    show_err("坑 8：占位符 2 个、只给 1 个值",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 = ? AND 姓名 = ?", ("S001",)).fetchall())
    show_err("坑 8b：占位符 1 个、给了 2 个值",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 = ?", ("S001", "多余")).fetchall())
    show_err("坑 8c：executemany 里混进一个字符串（应该传元组）",
             lambda: conn.executemany("INSERT INTO 学生 VALUES (?, ?, ?)", [("S003", "李小红", 34), "S004,赵小刚,22"]))

    # 坑 9
    cur = conn.cursor()
    cur.close()
    show_err("坑 9a：游标已关闭还 execute",
             lambda: cur.execute("SELECT 1").fetchall())
    conn_tmp = sqlite3.connect(DB)
    conn_tmp.close()
    show_err("坑 9b：连接已关闭还 execute",
             lambda: conn_tmp.execute("SELECT 1").fetchall())

    # 坑 10：忘了 commit
    print()
    print("-" * 64)
    print("【坑 10：忘了 commit 就关连接 → 数据消失】")
    c10 = sqlite3.connect(DB2)
    c10.execute("CREATE TABLE 记账 (项目 TEXT, 金额 INTEGER)")
    c10.commit()                                   # 建表提交了
    c10.execute("INSERT INTO 记账 VALUES ('午饭', 25)")   # 插入没 commit
    print("  插入后、关闭前，本连接能查到：", c10.execute("SELECT * FROM 记账").fetchall())
    c10.close()                                    # 直接关，不 commit
    c10b = sqlite3.connect(DB2)
    print("  重新打开后查到：", c10b.execute("SELECT * FROM 记账").fetchall(), "← 插入的那行没了！")
    c10b.close()

    # 坑 11：两个连接抢写
    print()
    print("-" * 64)
    print("【坑 11：两个连接抢写 → database is locked】")
    conn.rollback()   # 前面失败的 INSERT 让 conn 还挂着一个事务，先释放它，否则 a 拿不到锁
    a = sqlite3.connect(DB)
    a.execute("BEGIN IMMEDIATE")                   # a 先拿到写锁
    a.execute("UPDATE 学生 SET 年龄 = 29 WHERE 学号 = 'S001'")
    b = sqlite3.connect(DB, timeout=0.05)          # b 最多等 50 毫秒
    try:
        b.execute("UPDATE 学生 SET 年龄 = 30 WHERE 学号 = 'S001'")
        print("  没报错（少见）")
    except sqlite3.OperationalError as e:
        print("  OperationalError: %s" % e)
        print("  原因：a 开着事务没提交，b 等 50 毫秒拿不到写锁；a.commit() 或 a.rollback() 后 b 才能写。")
    a.rollback()
    b.execute("UPDATE 学生 SET 年龄 = 30 WHERE 学号 = 'S001'")
    b.commit()
    print("  a 回滚释放锁后，b 再写成功：", b.execute("SELECT 年龄 FROM 学生 WHERE 学号='S001'").fetchone())
    a.close()
    b.close()

    # 坑 12：字符串拼接被注入
    print()
    print("-" * 64)
    print("【坑 12：字符串拼接 SQL → 被注入拖出全表】")
    evil = "' OR '1'='1"
    bad = "SELECT 编号 FROM 留言 WHERE 编号 = '" + evil + "'"
    print("  拼接 SQL：", bad)
    print("  返回行数：", len(conn.execute(bad).fetchall()), "（全表 1 行被拖出来；数据多了就是全库泄露）")
    print("  参数化写法返回行数：", len(conn.execute("SELECT 编号 FROM 留言 WHERE 编号 = ?", (evil,)).fetchall()))

    # 坑 13：= NULL
    print()
    print("-" * 64)
    print("【坑 13：用 = NULL 判空 → 永远 0 行】")
    conn.execute("INSERT INTO 学生 VALUES ('S005', '钱小美', NULL)")
    conn.commit()
    print("  年龄为 NULL 的学生：WHERE 年龄 = NULL →",
          conn.execute("SELECT 学号 FROM 学生 WHERE 年龄 = NULL").fetchall())
    print("  正确写法：WHERE 年龄 IS NULL →",
          conn.execute("SELECT 学号 FROM 学生 WHERE 年龄 IS NULL").fetchall())

    # 附：全角标点
    show_err("附：SQL 里混进全角等号 ＝",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 ＝ 'S001'").fetchall())
    show_err("附：列名写错（年龄2）",
             lambda: conn.execute("SELECT 年龄2 FROM 学生").fetchall())

    conn.close()
    print()
    print("=" * 64)
    print("13 个坑全部复现完毕。排查顺序建议：")
    print("  ① 看报错类型：OperationalError=SQL/表/锁问题 ｜ IntegrityError=约束 ｜ ProgrammingError=调用方式")
    print("  ② 看报错信息里点名的表名 / 列名 / 约束名，先回去核对拼写")
    print("  ③ 数据「不见了」先想 commit；查询「查不到」先想 NULL 和参数个数")


if __name__ == "__main__":
    main()
```

### 真实运行输出（本机 Python 3.13.14 实跑，原样粘贴）

```text
准备完毕：报错38.db 已建好 学生 / 订单 / 留言 / 回复 四张表

----------------------------------------------------------------
【坑 1：表名写错（学生 写成 学生表）】
  OperationalError: no such table: 学生表

----------------------------------------------------------------
【坑 2：重复建表（CREATE TABLE 学生 再执行一次）】
  OperationalError: table 学生 already exists

----------------------------------------------------------------
【坑 3：关键字拼错（SELECT 写成 SELEC）】
  OperationalError: near "SELEC": syntax error

----------------------------------------------------------------
【坑 4：主键重复（再插一次 S001）】
  IntegrityError: UNIQUE constraint failed: 学生.学号

----------------------------------------------------------------
【坑 5：非空列传 None（姓名 NOT NULL）】
  IntegrityError: NOT NULL constraint failed: 学生.姓名

----------------------------------------------------------------
【坑 6：CHECK 约束（金额 -5 不满足 金额 > 0）】
  IntegrityError: CHECK constraint failed: 金额 > 0

----------------------------------------------------------------
【坑 7：外键约束（回复一条不存在的留言 999）】
  IntegrityError: FOREIGN KEY constraint failed

----------------------------------------------------------------
【坑 8：占位符 2 个、只给 1 个值】
  ProgrammingError: Incorrect number of bindings supplied. The current statement uses 2, and there are 1 supplied.

----------------------------------------------------------------
【坑 8b：占位符 1 个、给了 2 个值】
  ProgrammingError: Incorrect number of bindings supplied. The current statement uses 1, and there are 2 supplied.

----------------------------------------------------------------
【坑 8c：executemany 里混进一个字符串（应该传元组）】
  ProgrammingError: Incorrect number of bindings supplied. The current statement uses 3, and there are 11 supplied.

----------------------------------------------------------------
【坑 9a：游标已关闭还 execute】
  ProgrammingError: Cannot operate on a closed cursor.

----------------------------------------------------------------
【坑 9b：连接已关闭还 execute】
  ProgrammingError: Cannot operate on a closed database.

----------------------------------------------------------------
【坑 10：忘了 commit 就关连接 → 数据消失】
  插入后、关闭前，本连接能查到： [('午饭', 25)]
  重新打开后查到： [] ← 插入的那行没了！

----------------------------------------------------------------
【坑 11：两个连接抢写 → database is locked】
  OperationalError: database is locked
  原因：a 开着事务没提交，b 等 50 毫秒拿不到写锁；a.commit() 或 a.rollback() 后 b 才能写。
  a 回滚释放锁后，b 再写成功： (30,)

----------------------------------------------------------------
【坑 12：字符串拼接 SQL → 被注入拖出全表】
  拼接 SQL： SELECT 编号 FROM 留言 WHERE 编号 = '' OR '1'='1'
  返回行数： 1 （全表 1 行被拖出来；数据多了就是全库泄露）
  参数化写法返回行数： 0

----------------------------------------------------------------
【坑 13：用 = NULL 判空 → 永远 0 行】
  年龄为 NULL 的学生：WHERE 年龄 = NULL → []
  正确写法：WHERE 年龄 IS NULL → [('S005',)]

----------------------------------------------------------------
【附：SQL 里混进全角等号 ＝】
  OperationalError: near "＝": syntax error

----------------------------------------------------------------
【附：列名写错（年龄2）】
  OperationalError: no such column: 年龄2

================================================================
13 个坑全部复现完毕。排查顺序建议：
  ① 看报错类型：OperationalError=SQL/表/锁问题 ｜ IntegrityError=约束 ｜ ProgrammingError=调用方式
  ② 看报错信息里点名的表名 / 列名 / 约束名，先回去核对拼写
  ③ 数据「不见了」先想 commit；查询「查不到」先想 NULL 和参数个数
```

### 报错排查三步法

1. **先看异常类型**：`OperationalError` 多半是 SQL 写错、表/列名错、锁；`IntegrityError` 是数据违反约束；`ProgrammingError` 是你调用 `execute` 的方式不对（参数个数、对象已关闭）。
2. **再读报错信息里点名的东西**：`no such table: X` 就去看表名；`near "X": syntax error` 就看 X 附近；`constraint failed: 表.列` 就看那一列的数据；`uses 2, and there are 1 supplied` 就数 `?`。
3. **最后查「不报错但结果不对」的三类**：忘了 `commit`（数据没了）、`= NULL`（查不到）、字符串拼接（被注入）——这三类不会抛异常，最危险。

---

## 第 11 步：自检与作业复核（约 6 分钟）

### 这一步解决什么问题

前面 10 步的数字散落在 10 个脚本里。这一步用 `day38_check.py` 把**所有确定值**（行数、字数、约束、执行计划关键词、JSON 字段）写成 83 条断言，一条命令全跑一遍；再用 `_hw38_check.py` 复核今日作业的 26 项。

### 新增或改动了什么

- 新增 `day38_check.py`：A 建表 8 条 + B CRUD 9 条 + C 聚合 15 条 + D JOIN 12 条 + E 事务 7 条 + F 索引 9 条 + G 综合实战 15 条 + H 报告与手算 8 条 = **83 条**。
- 新增 `day38_hw.py`（作业参考答案）与 `_hw38_check.py`（作业复核 26 条）。

### 验证点（看到最后一行就算过）

- `自检结果：83 / 83 项通过`
- `作业复核：26 / 26 项通过`

### 自检脚本完整代码

```python
# -*- coding: utf-8 -*-
"""
day38_check.py —— 第 38 课·第 11 站：自检脚本（断言本课所有实测数字与数据库状态）

跑法：
    python day38_check.py
通过时最后一行输出：自检结果：N / N 项通过

说明：断言只查「结构 + 确定值」（行数、字数、约束名、执行计划关键词），不写死耗时（耗时每次跑都不同）。
"""
import json
import math
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def db(name):
    return sqlite3.connect(os.path.join(HERE, name))


results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


def main():
    # ================= A. 环境与建表 =================
    c = db("教学库38.db")
    check("A1 sqlite3.sqlite_version 以 3. 开头", sqlite3.sqlite_version.startswith("3."))
    check("A2 教学库38.db 存在且非空", os.path.getsize(os.path.join(HERE, "教学库38.db")) > 0)
    check("A3 学生表共 4 行", c.execute("SELECT COUNT(*) FROM 学生").fetchone()[0] == 4)
    check("A4 S004 的城市用了默认值「未知」",
          c.execute("SELECT 城市 FROM 学生 WHERE 学号='S004'").fetchone()[0] == "未知")
    info = c.execute("PRAGMA table_info(学生)").fetchall()
    check("A5 学生表 4 列", len(info) == 4)
    check("A6 学号是主键（pk=1）", [r for r in info if r[1] == "学号"][0][5] == 1)
    check("A7 姓名 NOT NULL（notnull=1）", [r for r in info if r[1] == "姓名"][0][3] == 1)
    check("A8 杭州学生 2 人", c.execute("SELECT COUNT(*) FROM 学生 WHERE 城市='杭州'").fetchone()[0] == 2)
    c.close()

    # ================= B. CRUD =================
    c = db("小店38.db")
    check("B1 订单表剩 6 行（插 7 行删 1 行）", c.execute("SELECT COUNT(*) FROM 订单").fetchone()[0] == 6)
    check("B2 金额合计 423.20（原 443.10 删掉 19.9 那单）",
          abs(c.execute("SELECT SUM(金额) FROM 订单").fetchone()[0] - 423.20) < 1e-6)
    check("B3 已发货 4 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='已发货'").fetchone()[0] == 4)
    check("B4 待付款 2 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='待付款'").fetchone()[0] == 2)
    check("B5 已取消 0 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='已取消'").fetchone()[0] == 0)
    check("B6 李四 2 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 客户='李四'").fetchone()[0] == 2)
    check("B7 单号 2 的客户是李四、金额 128.0",
          c.execute("SELECT 客户, 金额 FROM 订单 WHERE 单号=2").fetchone() == ("李四", 128.0))
    check("B8 参数化查询挡住注入（返回 0 行）",
          len(c.execute("SELECT * FROM 订单 WHERE 客户 = ?", ("张三' OR '1'='1",)).fetchall()) == 0)
    check("B9 金额最高的单是 128.0",
          c.execute("SELECT MAX(金额) FROM 订单").fetchone()[0] == 128.0)
    c.close()

    # ================= C. 聚合 =================
    c = db("留言统计38.db")
    check("C1 留言表 40 行", c.execute("SELECT COUNT(*) FROM 留言").fetchone()[0] == 40)
    check("C2 好评 20 条", c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='好评'").fetchone()[0] == 20)
    check("C3 差评 20 条", c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评'").fetchone()[0] == 20)
    g = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言 WHERE 标签='好评'").fetchone()
    check("C4 好评总字数 315", g[0] == 315)
    check("C5 好评平均 15.75", abs(g[1] - 15.75) < 1e-9)
    b = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言 WHERE 标签='差评'").fetchone()
    check("C6 差评总字数 381", b[0] == 381)
    check("C7 差评平均 19.05", abs(b[1] - 19.05) < 1e-9)
    a = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言").fetchone()
    check("C8 全部 696 字、平均 17.40", a[0] == 696 and abs(a[1] - 17.4) < 1e-9)
    ids = [r[0] for r in c.execute("SELECT 编号 FROM 留言 WHERE 留言 LIKE '%退款%' ORDER BY 编号")]
    check("C9 提到退款 8 条", len(ids) == 8)
    check("C10 退款编号正确（002/004/006/008/011/029/037/040）",
          ids == ["002", "004", "006", "008", "011", "029", "037", "040"])
    check("C11 提到退款的好评 0 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='好评' AND 留言 LIKE '%退款%'").fetchone()[0] == 0)
    check("C12 提到退款的差评 8 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评' AND 留言 LIKE '%退款%'").fetchone()[0] == 8)
    check("C13 团长命中 7 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%团长%'").fetchone()[0] == 7)
    check("C14 包装 6 条、配送 6 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%包装%'").fetchone()[0] == 6 and
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%配送%'").fetchone()[0] == 6)
    check("C15 最长的差评是 001（31 字）",
          c.execute("SELECT 编号 FROM 留言 WHERE 标签='差评' ORDER BY LENGTH(留言) DESC, 编号 LIMIT 1").fetchone()[0] == "001")
    c.close()

    # ================= D. JOIN =================
    c = db("留言关系38.db")
    check("D1 回复表 10 行", c.execute("SELECT COUNT(*) FROM 回复").fetchone()[0] == 10)
    check("D2 INNER JOIN 留言×回复 = 10 行",
          c.execute("SELECT COUNT(*) FROM 留言 INNER JOIN 回复 ON 留言.编号=回复.留言编号").fetchone()[0] == 10)
    check("D3 LEFT JOIN 留言×回复 = 40 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号").fetchone()[0] == 40)
    check("D4 没回复的 30 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 回复.回复编号 IS NULL").fetchone()[0] == 30)
    check("D5 好评：已回复 5 / 未回复 15",
          c.execute("SELECT COUNT(回复.回复编号), SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='好评'").fetchone() == (5, 15))
    check("D6 差评：已回复 5 / 未回复 15",
          c.execute("SELECT COUNT(回复.回复编号), SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='差评'").fetchone() == (5, 15))
    check("D7 未回复的差评 15 条",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='差评' AND 回复.回复编号 IS NULL").fetchone()[0] == 15)
    check("D8 团长回复 6 条、客服 4 条",
          dict(c.execute("SELECT 回复人, COUNT(*) FROM 回复 GROUP BY 回复人").fetchall()) == {"团长": 6, "客服": 4})
    check("D9 ON 里加条件保留 40 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 AND 回复.回复人='团长'").fetchone()[0] == 40)
    check("D10 WHERE 里加条件退化成 6 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 回复.回复人='团长'").fetchone()[0] == 6)
    check("D11 标签说明 2 行",
          c.execute("SELECT COUNT(*) FROM 标签说明").fetchone()[0] == 2)
    check("D12 差评处理时限 2 天",
          c.execute("SELECT 处理时限天 FROM 标签说明 WHERE 标签='差评'").fetchone()[0] == 2)
    c.close()

    # ================= E. 事务 =================
    c = db("银行38.db")
    bal = dict(c.execute("SELECT 账号, 余额 FROM 账户").fetchall())
    check("E1 最终 A=600、B=400", bal == {"A": 600, "B": 400})
    check("E2 总额守恒 1000", sum(bal.values()) == 1000)
    check("E3 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    ok_check = False
    try:
        c.execute("INSERT INTO 账户 VALUES ('C', '测试', -1)")
    except sqlite3.IntegrityError as e:
        ok_check = "CHECK constraint failed" in str(e)
    check("E4 CHECK(余额>=0) 仍然生效", ok_check)
    c.rollback()
    c.close()
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE t (x INTEGER)")
    c.executemany("INSERT INTO t VALUES (?)", [(1,), (1,), (2,), (None,), (3,)])
    r = c.execute("SELECT COUNT(*), COUNT(x), COUNT(DISTINCT x), AVG(x) FROM t").fetchone()
    check("E5 COUNT(*)=5 / COUNT(x)=4 / DISTINCT=3 / AVG=1.75",
          r == (5, 4, 3, 1.75))
    c.close()
    c = sqlite3.connect(":memory:")
    check("E6 SQL 整数除法 7/20 = 0", c.execute("SELECT 7/20").fetchone()[0] == 0)
    check("E7 SQL 小数除法 7*100.0/20 = 35.0", c.execute("SELECT 7*100.0/20").fetchone()[0] == 35.0)
    c.close()

    # ================= F. 索引 =================
    c = db("索引38.db")
    check("F1 大表 100000 行", c.execute("SELECT COUNT(*) FROM 大表").fetchone()[0] == 100000)
    check("F2 大表2 100000 行", c.execute("SELECT COUNT(*) FROM 大表2").fetchone()[0] == 100000)
    idx = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")]
    check("F3 索引 idx_手机号 存在", "idx_手机号" in idx)
    check("F4 索引 idx2_手机号 已删除", "idx2_手机号" not in idx)
    plan = " ".join(r[3] for r in c.execute(
        "EXPLAIN QUERY PLAN SELECT 编号 FROM 大表 WHERE 手机号 = ?", ("13800001234",)))
    check("F5 执行计划走索引（SEARCH ... USING COVERING INDEX idx_手机号）",
          "SEARCH" in plan and "INDEX" in plan and "idx_手机号" in plan and "COVERING" in plan)
    check("F6 按手机号查到 1234 号",
          c.execute("SELECT 编号, 城市, 金额 FROM 大表 WHERE 手机号='13800001234'").fetchone() == (1234, "广州", 168))
    check("F7 号段范围命中 1000 行",
          c.execute("SELECT COUNT(*) FROM 大表 WHERE 手机号 >= '13800001000' AND 手机号 < '13800002000'").fetchone()[0] == 1000)
    check("F8 索引库 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    check("F9 索引库文件大于 3 MB", os.path.getsize(os.path.join(HERE, "索引38.db")) > 3 * 1024 * 1024)
    c.close()

    # ================= G. 综合实战 =================
    c = db("留言库38.db")
    check("G1 留言库38.db 40 行", c.execute("SELECT COUNT(*) FROM 留言").fetchone()[0] == 40)
    check("G2 留言库 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    try:
        c.execute("INSERT INTO 留言 VALUES ('099', '测试', '中评')")
        check("G3 标签 CHECK 约束存在（插「中评」失败）", False)
    except sqlite3.IntegrityError as e:
        check("G3 标签 CHECK 约束存在（插「中评」失败）", "CHECK constraint failed" in str(e))
    c.rollback()
    check("G4 索引 idx_留言_标签 存在",
          c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='idx_留言_标签'").fetchone()[0] == 1)
    c.close()

    with open(os.path.join(HERE, "数据库数据38.json"), encoding="utf-8") as f:
        data = json.load(f)
    check("G5 JSON rows=40", data["rows"] == 40)
    check("G6 JSON 标签 20/20", data["label_counts"] == {"好评": 20, "差评": 20})
    check("G7 JSON 好评 315 字 / 差评 381 字",
          data["len_by_label"]["好评"]["sum"] == 315 and data["len_by_label"]["差评"]["sum"] == 381)
    check("G8 JSON 全部平均 17.4", abs(data["len_all"]["avg"] - 17.4) < 1e-9)
    check("G9 JSON 退款 8 条且全是差评",
          data["refund"]["total"] == 8 and data["refund"]["by_label"]["好评"]["hit"] == 0 and data["refund"]["by_label"]["差评"]["hit"] == 8)
    check("G10 JSON 关键词矩阵 团长 5/2/7",
          data["keyword_matrix"]["团长"] == {"好评": 5, "差评": 2, "合计": 7})
    check("G11 JSON 关键词矩阵 自提点 1/3/4",
          data["keyword_matrix"]["自提点"] == {"好评": 1, "差评": 3, "合计": 4})
    check("G12 JSON Top3 差评 001/009/006",
          [x["id"] for x in data["top3_bad"]] == ["001", "009", "006"])
    check("G13 JSON 差评长留言 7 条、退款 4 条（57.1%）",
          data["bad_long_short"]["长留言(>=20字)"] == {"n": 7, "refund": 4, "rate": 57.1})
    check("G14 JSON 差评短留言 13 条、退款 4 条（30.8%）",
          data["bad_long_short"]["短留言(<20字)"] == {"n": 13, "refund": 4, "rate": 30.8})
    check("G15 JSON 一致性校验通过", data["consistency_all_same"] is True)

    # ================= H. 报告与手算 =================
    rp = os.path.join(HERE, "数据库报告38.md")
    txt = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    check("H1 数据库报告38.md 存在且 > 1000 字节", len(txt.encode("utf-8")) > 1000)
    check("H2 报告含标题「第 38 课实测报告」", "第 38 课实测报告" in txt)
    check("H3 报告含「提到退款」编号列表", "002、004、006、008、011、029、037、040" in txt)
    check("H4 log2(100000) 向上取整 = 17", math.ceil(math.log2(100000)) == 17)
    check("H5 8/20 = 40%", abs(8 / 20 * 100 - 40.0) < 1e-9)
    check("H6 2^17 = 131072 ≥ 100000 > 2^16 = 65536", 2 ** 16 < 100000 <= 2 ** 17)
    check("H7 数据 JSON 可被 json.load 解析", isinstance(data, dict))
    check("H8 报告里差评平均 19.05 比好评 15.75 长 3.30 字",
          "19.05" in txt and "15.75" in txt)

    # ================= 汇总 =================
    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print()
    print("=" * 64)
    print("自检结果：%d / %d 项通过" % (passed, total))
    if passed != total:
        print("未通过项：")
        for name, ok in results:
            if not ok:
                print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

### 自检真实输出（末尾汇总）

```text
PASS  A1 sqlite3.sqlite_version 以 3. 开头
PASS  A2 教学库38.db 存在且非空
PASS  A3 学生表共 4 行
PASS  A4 S004 的城市用了默认值「未知」
PASS  A5 学生表 4 列
PASS  A6 学号是主键（pk=1）
PASS  A7 姓名 NOT NULL（notnull=1）
PASS  A8 杭州学生 2 人
PASS  B1 订单表剩 6 行（插 7 行删 1 行）
PASS  B2 金额合计 423.20（原 443.10 删掉 19.9 那单）
PASS  B3 已发货 4 单
PASS  B4 待付款 2 单
PASS  B5 已取消 0 单
PASS  B6 李四 2 单
PASS  B7 单号 2 的客户是李四、金额 128.0
PASS  B8 参数化查询挡住注入（返回 0 行）
PASS  B9 金额最高的单是 128.0
PASS  C1 留言表 40 行
PASS  C2 好评 20 条
PASS  C3 差评 20 条
PASS  C4 好评总字数 315
PASS  C5 好评平均 15.75
PASS  C6 差评总字数 381
PASS  C7 差评平均 19.05
PASS  C8 全部 696 字、平均 17.40
PASS  C9 提到退款 8 条
PASS  C10 退款编号正确（002/004/006/008/011/029/037/040）
PASS  C11 提到退款的好评 0 条
PASS  C12 提到退款的差评 8 条
PASS  C13 团长命中 7 条
PASS  C14 包装 6 条、配送 6 条
PASS  C15 最长的差评是 001（31 字）
PASS  D1 回复表 10 行
PASS  D2 INNER JOIN 留言×回复 = 10 行
PASS  D3 LEFT JOIN 留言×回复 = 40 行
PASS  D4 没回复的 30 行
PASS  D5 好评：已回复 5 / 未回复 15
PASS  D6 差评：已回复 5 / 未回复 15
PASS  D7 未回复的差评 15 条
PASS  D8 团长回复 6 条、客服 4 条
PASS  D9 ON 里加条件保留 40 行
PASS  D10 WHERE 里加条件退化成 6 行
PASS  D11 标签说明 2 行
PASS  D12 差评处理时限 2 天
PASS  E1 最终 A=600、B=400
PASS  E2 总额守恒 1000
PASS  E3 integrity_check = ok
PASS  E4 CHECK(余额>=0) 仍然生效
PASS  E5 COUNT(*)=5 / COUNT(x)=4 / DISTINCT=3 / AVG=1.75
PASS  E6 SQL 整数除法 7/20 = 0
PASS  E7 SQL 小数除法 7*100.0/20 = 35.0
PASS  F1 大表 100000 行
PASS  F2 大表2 100000 行
PASS  F3 索引 idx_手机号 存在
PASS  F4 索引 idx2_手机号 已删除
PASS  F5 执行计划走索引（SEARCH ... USING COVERING INDEX idx_手机号）
PASS  F6 按手机号查到 1234 号
PASS  F7 号段范围命中 1000 行
PASS  F8 索引库 integrity_check = ok
PASS  F9 索引库文件大于 3 MB
PASS  G1 留言库38.db 40 行
PASS  G2 留言库 integrity_check = ok
PASS  G3 标签 CHECK 约束存在（插「中评」失败）
PASS  G4 索引 idx_留言_标签 存在
PASS  G5 JSON rows=40
PASS  G6 JSON 标签 20/20
PASS  G7 JSON 好评 315 字 / 差评 381 字
PASS  G8 JSON 全部平均 17.4
PASS  G9 JSON 退款 8 条且全是差评
PASS  G10 JSON 关键词矩阵 团长 5/2/7
PASS  G11 JSON 关键词矩阵 自提点 1/3/4
PASS  G12 JSON Top3 差评 001/009/006
PASS  G13 JSON 差评长留言 7 条、退款 4 条（57.1%）
PASS  G14 JSON 差评短留言 13 条、退款 4 条（30.8%）
PASS  G15 JSON 一致性校验通过
PASS  H1 数据库报告38.md 存在且 > 1000 字节
PASS  H2 报告含标题「第 38 课实测报告」
PASS  H3 报告含「提到退款」编号列表
PASS  H4 log2(100000) 向上取整 = 17
PASS  H5 8/20 = 40%
PASS  H6 2^17 = 131072 ≥ 100000 > 2^16 = 65536
PASS  H7 数据 JSON 可被 json.load 解析
PASS  H8 报告里差评平均 19.05 比好评 15.75 长 3.30 字

================================================================
自检结果：83 / 83 项通过
```

---

## 今日作业（约 25 分钟，全部动手做一遍）

1. 跑 `python day38_create.py`，抄下 4 行学生（S001 王小明 28 杭州 / S002 李小红 34 成都 / S003 赵小刚 22 杭州 / S004 钱小美 41 未知）和库文件大小（12288 字节），说出「为什么刚 connect 时是 0 字节」。
2. 跑 `python day38_agg.py`，抄 3 组数字：好评 20 / 差评 20；平均 15.75 / 19.05 / 17.40；提到退款 8 条全是差评。
3. 跑 `python day38_hw.py`（或自己照题目手写一遍）：建 `作业表38 (学号 PK, 姓名 NOT NULL, 分数 CHECK 0~100)`，插 5 行（S01 张三 88 / S02 李四 59 / S03 王五 72 / S04 赵六 45 / S05 孙七 95），查出总人数 5、平均 71.80、最高 95、最低 45、及格 3、优秀 2；再故意插重复学号 S01 和分数 120，抄下两条 `IntegrityError` 原文。
4. 手算（不许用计算器）：8 ÷ 20 = 40%；315 ÷ 20 = 15.75；log2(100000) 在 2^16 和 2^17 之间 → 向上取整 17 次；10 万行 × 17 字节 = 1.62 MB。
5. 跑 `python day38_errors.py`，能用自己的话说清坑 4（UNIQUE 约束）与坑 10（忘 commit 数据消失）的成因和改法。
6. 跑 `python day38_index.py`，指出输出里哪一行是 `SCAN`、哪一行是 `SEARCH ... USING INDEX`，并说出「为什么有索引反而插入慢了 1.63 倍」。
7. 跑 `python _hw38_check.py`，看到 `作业复核：26 / 26 项通过` 就算作业完成。

### 作业参考答案脚本与输出

```python
# -*- coding: utf-8 -*-
"""
day38_hw.py —— 第 38 课「今日作业」参考答案：自己建一张表，做 4 个查询，触发 2 个约束报错

作业要求（对应课文「今日作业」第 3 题）：
    1. 建库 作业38.db，建表 作业表38：
           学号 TEXT PRIMARY KEY ｜ 姓名 TEXT NOT NULL ｜ 分数 INTEGER NOT NULL CHECK (分数 BETWEEN 0 AND 100)
    2. 插入 5 行：S01 张三 88 / S02 李四 59 / S03 王五 72 / S04 赵六 45 / S05 孙七 95
    3. 查询：总人数、平均分、最高分、最低分、及格人数（>=60）、优秀人数（>=85）
    4. 故意插重复学号 S01 → 看 UNIQUE 报错；故意插分数 120 → 看 CHECK 报错
    5. 把结果写到 作业结果38.json，供 _hw38_check.py 复核

用法：
    python day38_hw.py
"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业38.db")
OUT = os.path.join(HERE, "作业结果38.json")

STUDENTS = [
    ("S01", "张三", 88),
    ("S02", "李四", 59),
    ("S03", "王五", 72),
    ("S04", "赵六", 45),
    ("S05", "孙七", 95),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 作业表38 (
            学号 TEXT PRIMARY KEY,
            姓名 TEXT NOT NULL,
            分数 INTEGER NOT NULL CHECK (分数 BETWEEN 0 AND 100)
        )
    """)
    cur.executemany("INSERT INTO 作业表38 (学号, 姓名, 分数) VALUES (?, ?, ?)", STUDENTS)
    conn.commit()

    # 4 个查询
    total, avg_score, mx, mn = cur.execute(
        "SELECT COUNT(*), ROUND(AVG(分数), 2), MAX(分数), MIN(分数) FROM 作业表38").fetchone()
    passed = cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 60").fetchone()[0]
    excellent = cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 85").fetchone()[0]
    rows = cur.execute("SELECT 学号, 姓名, 分数 FROM 作业表38 ORDER BY 分数 DESC").fetchall()

    print("作业表38（按分数从高到低）：")
    for r in rows:
        print("  %s %s %d" % r)
    print("总人数 %d ｜ 平均分 %.2f ｜ 最高 %d ｜ 最低 %d ｜ 及格 %d ｜ 优秀 %d" % (
        total, avg_score, mx, mn, passed, excellent))

    # 故意触发 UNIQUE 约束
    err_unique = ""
    try:
        cur.execute("INSERT INTO 作业表38 VALUES ('S01', '重复的人', 77)")
    except sqlite3.IntegrityError as e:
        err_unique = "%s: %s" % (type(e).__name__, e)
        print("触发 UNIQUE：", err_unique)
    conn.rollback()

    # 故意触发 CHECK 约束
    err_check = ""
    try:
        cur.execute("INSERT INTO 作业表38 VALUES ('S06', '超分的人', 120)")
    except sqlite3.IntegrityError as e:
        err_check = "%s: %s" % (type(e).__name__, e)
        print("触发 CHECK：", err_check)
    conn.rollback()

    result = {
        "total": total,
        "avg": avg_score,
        "max": mx,
        "min": mn,
        "passed": passed,
        "excellent": excellent,
        "rows": [list(r) for r in rows],
        "err_unique": err_unique,
        "err_check": err_check,
        "final_count": cur.execute("SELECT COUNT(*) FROM 作业表38").fetchone()[0],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("已写出：%s" % OUT)
    conn.close()


if __name__ == "__main__":
    main()
```

```text
作业表38（按分数从高到低）：
  S05 孙七 95
  S01 张三 88
  S03 王五 72
  S02 李四 59
  S04 赵六 45
总人数 5 ｜ 平均分 71.80 ｜ 最高 95 ｜ 最低 45 ｜ 及格 3 ｜ 优秀 2
触发 UNIQUE： IntegrityError: UNIQUE constraint failed: 作业表38.学号
触发 CHECK： IntegrityError: CHECK constraint failed: 分数 BETWEEN 0 AND 100
已写出：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\作业结果38.json
```

### 作业复核脚本与输出

```python
# -*- coding: utf-8 -*-
"""
_hw38_check.py —— 第 38 课「今日作业」复核脚本（检查 day38_hw.py 的产物）

跑法：
    python _hw38_check.py
通过时最后一行：作业复核：24 / 24 项通过
"""
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业38.db")
OUT = os.path.join(HERE, "作业结果38.json")

checks = []


def ck(name, cond):
    checks.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


def main():
    ck("作业38.db 存在", os.path.exists(DB))
    ck("作业结果38.json 存在", os.path.exists(OUT))
    data = json.load(open(OUT, encoding="utf-8"))
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # 表结构
    info = cur.execute("PRAGMA table_info(作业表38)").fetchall()
    ck("作业表38 有 3 列", len(info) == 3)
    ck("学号是主键", [r for r in info if r[1] == "学号"][0][5] == 1)
    ck("姓名 NOT NULL", [r for r in info if r[1] == "姓名"][0][3] == 1)
    ck("分数 NOT NULL", [r for r in info if r[1] == "分数"][0][3] == 1)

    # 数据
    ck("表里最终 5 行（两次失败插入没留下脏数据）", cur.execute("SELECT COUNT(*) FROM 作业表38").fetchone()[0] == 5)
    ck("最终行数记录 = 5", data["final_count"] == 5)
    rows = cur.execute("SELECT 学号, 姓名, 分数 FROM 作业表38 ORDER BY 学号").fetchall()
    ck("5 行数据与题目一致", rows == [("S01", "张三", 88), ("S02", "李四", 59), ("S03", "王五", 72),
                                   ("S04", "赵六", 45), ("S05", "孙七", 95)])
    ck("按分数降序第 1 名孙七 95", data["rows"][0] == ["S05", "孙七", 95])
    ck("按分数降序第 2 名张三 88", data["rows"][1] == ["S01", "张三", 88])

    # 查询结果
    ck("总人数 = 5", data["total"] == 5)
    ck("平均分 = 71.8", abs(data["avg"] - 71.8) < 1e-9)
    ck("最高分 = 95", data["max"] == 95)
    ck("最低分 = 45", data["min"] == 45)
    ck("及格人数 = 3（88/72/95）", data["passed"] == 3)
    ck("优秀人数 = 2（88/95）", data["excellent"] == 2)
    ck("SQL 复算平均分 = 71.8", abs(cur.execute("SELECT AVG(分数) FROM 作业表38").fetchone()[0] - 71.8) < 1e-9)
    ck("SQL 复算及格 3 人", cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 60").fetchone()[0] == 3)
    ck("SQL 复算优秀 2 人", cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 85").fetchone()[0] == 2)

    # 约束报错
    ck("UNIQUE 报错类型是 IntegrityError", data["err_unique"].startswith("IntegrityError"))
    ck("UNIQUE 报错点名 作业表38.学号", "UNIQUE constraint failed: 作业表38.学号" in data["err_unique"])
    ck("CHECK 报错类型是 IntegrityError", data["err_check"].startswith("IntegrityError"))
    ck("CHECK 报错是 CHECK constraint failed", "CHECK constraint failed" in data["err_check"])
    ck("数据库 integrity_check = ok", cur.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    ck("作业表38 的 CHECK 仍生效（插 -1 失败）", _check_still_works(cur))
    conn.rollback()
    conn.close()

    passed = sum(1 for _, ok in checks if ok)
    print()
    print("作业复核：%d / %d 项通过" % (passed, len(checks)))
    if passed != len(checks):
        sys.exit(1)


def _check_still_works(cur):
    try:
        cur.execute("INSERT INTO 作业表38 VALUES ('S99', '负数', -1)")
        return False
    except sqlite3.IntegrityError as e:
        return "CHECK constraint failed" in str(e)


if __name__ == "__main__":
    main()
```

```text
PASS  作业38.db 存在
PASS  作业结果38.json 存在
PASS  作业表38 有 3 列
PASS  学号是主键
PASS  姓名 NOT NULL
PASS  分数 NOT NULL
PASS  表里最终 5 行（两次失败插入没留下脏数据）
PASS  最终行数记录 = 5
PASS  5 行数据与题目一致
PASS  按分数降序第 1 名孙七 95
PASS  按分数降序第 2 名张三 88
PASS  总人数 = 5
PASS  平均分 = 71.8
PASS  最高分 = 95
PASS  最低分 = 45
PASS  及格人数 = 3（88/72/95）
PASS  优秀人数 = 2（88/95）
PASS  SQL 复算平均分 = 71.8
PASS  SQL 复算及格 3 人
PASS  SQL 复算优秀 2 人
PASS  UNIQUE 报错类型是 IntegrityError
PASS  UNIQUE 报错点名 作业表38.学号
PASS  CHECK 报错类型是 IntegrityError
PASS  CHECK 报错是 CHECK constraint failed
PASS  数据库 integrity_check = ok
PASS  作业表38 的 CHECK 仍生效（插 -1 失败）

作业复核：26 / 26 项通过
```

---

## 自测（10 题，含 5 道报错排查；先自己做，答案紧跟每题）

### 第 1 题（概念辨析）

什么时候该从 CSV 换成 SQLite？下面四种情况分别选 CSV 还是 SQLite，并说一句理由：
① 存 20 个配置项，程序启动读一次；② 存 10 万条订单，每天按手机号查 5000 次；③ 两个人同时改同一份数据；④ 要按标签分组统计并算平均字数。

**参考答案：** ① CSV（数据少、只读、人也要打开看）；② SQLite（数据量大 + 高频按列查，需要索引）；③ SQLite（事务 + 锁，CSV 会互相覆盖）；④ SQLite（`GROUP BY` + `AVG` 一句话，CSV 要手写循环）。

### 第 2 题（读 SQL）

```text
SELECT 标签, COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%' GROUP BY 标签
```

在 40 条留言上返回什么？

**参考答案：** 只有一行：`差评 | 8`。因为提到「退款」的 8 条全是差评，好评一条都没有（`WHERE` 先把好评全筛掉了，所以结果里不会出现「好评 | 0」）。

### 第 3 题（写 SQL）

写一句 SQL：查 `留言` 表里字数最长的 3 条好评，输出 `编号`、字数、`留言`。

**参考答案：**

```text
SELECT 编号, LENGTH(留言) AS 字数, 留言
FROM 留言
WHERE 标签 = '好评'
ORDER BY LENGTH(留言) DESC, 编号
LIMIT 3
```

（`ORDER BY` 里可以直接用表达式 `LENGTH(留言)`；加 `编号` 是为了字数相同时顺序稳定。）

### 第 4 题（报错排查：表不存在）

运行后报 `sqlite3.OperationalError: no such table: 留言s`。最可能的原因是什么？怎么快速确认库里到底有哪些表？

**参考答案：** 表名写错了（多写了一个 s，实际表名是 `留言`）。用 `SELECT name FROM sqlite_master WHERE type='table'` 列出所有表核对；或 `PRAGMA table_info(留言)` 看列。

### 第 5 题（报错排查：约束）

报 `sqlite3.IntegrityError: UNIQUE constraint failed: 学生.学号`。这说明什么？如果业务上确实是「同一个学号要更新信息」，该写什么语句？

**参考答案：** 插入的学号在表里已经存在，违反主键 / 唯一约束。要「有则更新、无则插入」可以用 `INSERT INTO 学生 (学号, 姓名, 年龄) VALUES (?, ?, ?) ON CONFLICT(学号) DO UPDATE SET 姓名 = excluded.姓名, 年龄 = excluded.年龄`，或者先 `UPDATE ... WHERE 学号 = ?` 再判断 `rowcount`。

### 第 6 题（报错排查：参数个数）

报 `sqlite3.ProgrammingError: Incorrect number of bindings supplied. The current statement uses 2, and there are 1 supplied.`。代码大概长什么样？怎么改？

**参考答案：** SQL 里有 2 个 `?`，但第二个参数只给了 1 个值，例如 `cur.execute("SELECT * FROM 学生 WHERE 学号 = ? AND 姓名 = ?", ("S001",))`。补齐成 `("S001", "王小明")`；如果 SQL 只有 1 个 `?`，单参数元组要写 `("S001",)`，末尾逗号不能省。

### 第 7 题（报错排查：数据消失）

程序里 `INSERT` 没报错，运行完也没异常，但重新打开数据库却查不到刚插的那行。原因是什么？两种改法？

**参考答案：** 忘了 `commit()` 就 `close()`，未提交的事务被回滚了。改法：① 插入后调用 `conn.commit()`；② 把增删改放进 `with conn:` 块里，正常退出自动提交。

### 第 8 题（报错排查：锁）

程序报 `sqlite3.OperationalError: database is locked`。常见原因与处理办法？

**参考答案：** 另一个连接（或同一个程序的另一个线程）正开着写事务没提交，当前连接等 `timeout`（默认 5 秒）拿不到写锁。处理：检查是不是有连接忘了 `commit()` / `close()`；把事务写短（拿锁后立刻改完提交）；必要时给 `connect(..., timeout=10)` 加等待时间。不要靠无限重试掩盖问题。

### 第 9 题（计算）

① 无索引查一次 5.318 毫秒，有索引 0.0296 毫秒，快了多少倍（保留整数）？② 演示表 5 行：1, 1, 2, NULL, 3，`AVG(x)` 是多少？③ `SELECT 7 * 100 / 20` 和 `SELECT 7 * 100.0 / 20` 分别返回什么？

**参考答案：** ① 5.318 ÷ 0.0296 ≈ 179.7 → 约 **180 倍**；② 7 ÷ 4 = **1.75**（NULL 不进分母）；③ 35（整数）和 35.0（小数）。

### 第 10 题（JOIN 与索引）

① `留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号 WHERE 回复.回复人 = '团长'` 为什么只返回 6 行，而把条件写进 `ON` 里却返回 40 行？② 为什么给「城市」列建索引通常不划算？

**参考答案：** ① 写在 `WHERE` 里时，LEFT JOIN 先把没回复的 30 行右表填成 NULL，接着 `WHERE 回复人 = '团长'` 把 NULL 行全部过滤掉，只剩团长回复过的 6 行（退化成 INNER JOIN）；写在 `ON` 里时左表 40 行全保留，只是配不上的右表列为 NULL。② 城市只有 5 个值（选择性 0.005%），查「杭州」会命中 20% 的行（20000 行），走索引后还要回表 20000 次，比直接全表扫还慢；索引适合手机号这种几乎唯一、一次只命中几行的列。

---

## 本课小结（一张表带走）

| 主题 | 一句话记住 | 本课真实数字 |
|---|---|---|
| 最小闭环 | `connect → CREATE TABLE → INSERT → commit → SELECT` | 4 行学生，库 12288 字节 |
| CRUD | 增 `INSERT` / 查 `SELECT` / 改 `UPDATE` / 删 `DELETE`，改删必带 `WHERE` | 7 单 → 删 1 剩 6 单，423.20 元 |
| 安全 | 永远用 `?` 参数化，不拼字符串 | 注入 6 行 vs 参数化 0 行 |
| 聚合 | `GROUP BY` 分堆 + `COUNT/SUM/AVG/MIN/MAX` 算堆 | 好评 20 / 差评 20；15.75 / 19.05 / 17.40 |
| NULL | 不是 0 不是空串，判空用 `IS NULL`，`AVG` 分母不算 NULL | `COUNT(*)`5 / `COUNT(x)`4 / `AVG`1.75 |
| JOIN | 主角全留用 `LEFT JOIN`，只留配得上用 `INNER JOIN` | 40 行 vs 10 行；未回复 30 行 |
| 事务 | 要么全成要么全不成；`with conn` 自动提交/回滚 | 中途崩溃总额仍 1000 |
| 索引 | 用写入变慢 + 占空间换查询快；建完看 `EXPLAIN QUERY PLAN` | 5.318 → 0.0296 毫秒（180 倍）；写慢 1.63 倍 |
| 自检 | 确定值写断言，耗时只看方向 | 自检 83 / 83；作业 26 / 26 |

## 下一站

**Python 进阶③：SQL 进阶与项目接入**——多列分组、子查询、视图、把「连接 + 参数化查询」封装成函数 / 类，并把第 32 课的留言小助手接上 SQLite 历史记录（以届时 `progress_tech.md` 的「下一站」为准）。

> 本课图解：`第38课_数据库入门SQLite与sqlite3_图解.excalidraw` / `.png` / `.jpg`。视觉论点：**数据库把「散页账本」变成「带目录的账本柜」——SQL 让查询从手写循环变成一句话，事务保证改到一半不烂账，索引让 10 万行从全表扫（5.318 毫秒）变成翻 17 次目录（0.0296 毫秒，180 倍），代价是写入慢 1.63 倍、多占 1.89 MB。**