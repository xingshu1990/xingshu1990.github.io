---
title: "本地文件索引：倒排增量与两阶段检索｜第56课"
url: "/python-algorithm/56/"
slug: "56"
date: 2026-12-31T05:26:36+08:00
description: "第五阶段第6课Python本地文件索引实战：os.walk原地剪枝、中文bigram分词、SQLite增量倒排、BLAKE2b内容指纹、两阶段检索与TF-IDF性能实测。"
categories:
  - Python算法
tags:
  - 本地文件索引
  - SQLite 倒排索引
  - 增量更新
  - 两阶段检索
  - 综合实战
lesson: 56
seo:
  images:
    - "/images/lessons/python-algorithm/56-01.webp"
---

![第56课 本地文件索引与快速搜索工具 概念图解（1/6）](/images/lessons/python-algorithm/56-01.webp)

本地文件索引 是先用安全遍历与中文分词把文件写成 SQLite 倒排表，再靠增量更新、词项粗筛与原文精验，在多文档知识库中快速定位准确命中的工程方法。

> **本课定位**：第五阶段 · 综合实战项目第 6 课（总第 56 课）。前置已学：第 07 课列表与字典、第 09—11 课文件/异常/模块、第 21 课哈希表去重、第 41 课字符串匹配、第 43 课性能优化（减少重复计算）、第 44 课数据结构选择、第 48 课流式与幂等、第 50 课项目交付六环、第 51 课 `os.walk` 原地切片剪枝、第 52 课漏斗守恒、第 53 课重叠 bigram 与 BLAKE2b 稳定指纹、第 54 课安全导出与 `utf-8-sig`、第 55 课合规采集与对账。本课全程只用 **Python 标准库**（`os` / `re` / `sqlite3` / `hashlib` / `csv` / `math` / `unittest` / `tracemalloc` / `time`），构建一套可增量更新、可持久化、可原文精验的本地文件搜索工具，不安装第三方库、不改动被索引目录中的任何原始文件。
> **项目位置**：主教学脚本与 file_index_tool 多模块工程包（本页底部下载卡片可下载）；运行自动生成 SQLite 索引库、命中 CSV 与实测输出。

---

## 一、本地文件索引学习目标

学完本课，你应该能做到（当前掌握状态记为「已学习、待独立练习验证」，不因读完课程自动标记为已掌握）：

1. 说清「本地文件索引」与「每次全盘 grep」的本质区别：前者把分词与词频**预先算好持久化**，后者每次重写全文；能用扫描漏斗守恒式 `候选 = 纳入 + 扩展名跳过 + 超大跳过 + 链接跳过 + 读取失败` 对账。
2. 写出 `os.walk` 的**原地切片剪枝** `dirs[:] = keep`，解释为什么 `dirs = keep` 重新赋值静默失效，并跳过符号链接防目录环。
3. 实现中英文混合分词：英文按 `[a-z0-9]+` 整词、中文按连续汉字串取**重叠二字词 bigram**（单字串退化为单字），并说明它与第 53 课倒排索引一脉相承。
4. 用标准库 `sqlite3` 设计四张表（`files` / `postings` / `terms` / `meta`），以 `(term, file_id)` 复合主键保证一条词项对一个文件只有一条倒排记录，并能用 `df` 与 `sum(tf)` 做索引完整性对账。
5. 实现**增量更新**：默认 `(size, mtime_ns)` 快筛跳过未变文件，必要时叠加 `BLAKE2b` 内容指纹解决「同字节数 + 同时间戳」改写漏更新；更新前先删旧倒排，删除文件时同步清倒排。
6. 实现**两阶段检索**：倒排交集粗筛 → 按词项一次取回倒排做 TF-IDF 排序 → 原文精验消除假阳性 → 生成带上下文的摘要片段，并与暴力逐行扫描 100% 对拍。
7. 解释实测性能规律：低频词 600 篇规模下索引比暴力快约 **88.7 倍**，高频泛词只快约 **1.5 倍**；按词项批量取倒排比逐文件查库显著降低 SQL 往返次数。
8. 处理真实边界：BOM `utf-8-sig`、GBK 回退、含 `NUL` 二进制剔除、空文件、超大文件、符号链接、CSV 防公式注入与重跑字节级幂等，并通过 `unittest` 10 个用例验证。

## 二、本地文件索引知识地图

![第56课 本地文件索引与快速搜索工具 概念图解（2/6）](/images/lessons/python-algorithm/56-02.webp)

| 模块 | 解决什么问题 | 核心工具与函数 | 一句话记忆 |
|---|---|---|---|
| 安全遍历 `walker.py` | 扫进 `.git`/`node_modules`、符号链接成环、超大文件拖垮索引 | `os.walk(followlinks=False)`、`dirs[:] = keep`、漏斗守恒 `assert` | 剪枝必须原地切片，候选数要对得上账 |
| 混合分词 `tokenizer.py` | 中文没有空格、英文数字混合、GBK/BOM/二进制混排 | `re.finditer`、`bigram`、`utf-8-sig`→`gbk` 回退、`NUL` 检测 | 中文切重叠二字词，编码先回退再分词 |
| 持久化索引 `indexer.py` | 每次重扫太慢、改了文件索引却没跟上 | SQLite 四表、`executemany` 批写、先删旧倒排、`BLAKE2b` 指纹 | 先删后写避免主键冲突，三判据防同大小同时间戳 |
| 两阶段检索 `searcher.py` | 倒排假阳性、逐文件查库慢、结果无法解释 | 词项倒排交集、TF-IDF、原文精验、摘要片段 | 粗筛省时间，精验保正确，按词项取回省往返 |
| 导出与对账 `pipeline.py` | 重复运行翻倍、Excel 打开乱码或公式注入 | `utf-8-sig` + `newline=""`、`safe_cell`、CSV 字节幂等 | 同样输入跑两遍，输出字节一模一样 |
| 集成测试 `test_file_index_tool.py` | 主脚本与工程包口径漂移、增量更新回归 | `unittest` 10 用例、跨实现 CSV 交叉核对 | 10 个用例守住分词/漏斗/增量/检索/幂等 |

## 三、本地文件索引的生活化引入与需求规格

### 生活化场景：总部知识库从「翻箱倒柜」升级为「图书目录卡」

在[文件批量处理与内容检索工具](/python-algorithm/51/) 的目录剪枝与编码回退基础上，连锁茶饮总部的知识库散落在 25 份配方、运营、物流、培训与公告文档里，还混着 `.git` 版本库、依赖包、二进制图标和超大日志。每次有人问「哪几份文件同时写了珍珠奶茶和会员折扣」，如果都派人逐页翻一遍，就像**每次找书都把整座仓库重新搬出来摊开**——书少时还能忍，书一多就慢得没法用。

本课的索引工具像给仓库配了一套**目录卡柜**：

- **建卡（建索引）**：先按清单筛出真正要登记的书（剪枝、跳链接、跳二进制与超大文件），再给每本书抄一张「词 → 出现在哪本书、出现几次」的卡片（倒排表）。
- **续卡（增量更新）**：只给换了内容或新到的书重抄卡片；书抽走了就把旧卡一并销毁，绝不留僵尸卡。
- **查卡（两阶段检索）**：先按目录卡把候选书快速圈出来，再翻开原书核对这句话是不是真的出现——因为目录卡上的「词片段」可能来自不同位置，**卡片候选不等于原文命中**。
- **防漏卡（内容指纹）**：如果有人把书里两个字换了、页数和上架时间却都没变，光看「页数 + 时间」会漏掉；再核一下书本内容的「防伪编号」（`BLAKE2b`）才万无一失。

### 需求规格（SRS）

| 编号 | 需求 | 验收标准 |
|---|---|---|
| R1 | 只读安全遍历 | 剪掉 `.git` / `node_modules` / `__pycache__` / `.venv` / 输出目录；跳符号链接；漏斗守恒 `assert` |
| R2 | 中英文混合分词 | `珍珠奶茶` → `珍珠/珠奶/奶茶`；`vip9527` → `vip9527`；单字 `茶` → `茶` |
| R3 | 持久化倒排 | SQLite 四表；`df` 与 `postings` 分组计数一致，`bad_df = 0` |
| R4 | 增量更新 | `(size, mtime_ns)` 快筛；可选 `BLAKE2b` 防同大小同时间戳；先删旧倒排再写新倒排 |
| R5 | 准确检索 | 倒排交集 + TF-IDF 排序 + 原文精验；4 组查询与暴力逐行扫描命中集合 100% 一致 |
| R6 | 性能可解释 | 同时测低频与高频词、600 篇规模对照、内存峰值独立用 `tracemalloc` 测 |
| R7 | 安全导出 | CSV `utf-8-sig` + `newline=""` + `safe_cell`；重复运行字节级幂等 |
| R8 | 测试覆盖 | `unittest` 10 用例全部 `OK`，主脚本 `ALL_ASSERTIONS_PASSED` |

## 四、本地文件索引核心知识讲解（含实测输出）

### 4.1 目录扫描与守恒漏斗（本地文件索引的安全入口）

![第56课 本地文件索引与快速搜索工具 概念图解（3/6）](/images/lessons/python-algorithm/56-03.webp)

`os.walk(root, followlinks=False)` 每到一个目录会交出 `(cur, dirs, names)` 三元组，其中 `dirs` 是**会被原地修改的列表**。剪枝的正确写法是 `dirs[:] = keep`：切片赋值改的是同一个列表对象；写成 `dirs = keep` 只是让局部变量指向新列表，外层 `os.walk` 仍按原列表往 `.git`、`node_modules` 里钻。

同时把「跳过的理由」全部计数，最后用一条守恒式兜底：只要候选数不等于各类之和，就说明有文件被无声吞掉或重复计入。

```text
=== 段1：目录扫描与守恒漏斗 ===
沙箱创建文件数: 36 | 符号链接: created
扫描漏斗: {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}
守恒校验: 候选 31 = 纳入 28 + 扩展名跳过 1 + 超大跳过 1 + 链接跳过 1 + 读取失败 0
纳入文件前 5 个: ['bom_note.txt', 'empty.txt', 'gbk_note.txt', '公告/门店公告_01.md', '公告/门店公告_02.md']
```

### 4.2 中英文混合分词与 SQLite 四表结构（本地文件索引存储）

中文没有天然空格，不能照搬英文按空白分词；[重复文件检测：哈希查重与倒排索引搜索](/python-algorithm/53/) 中的重叠 bigram 与 BLAKE2b 稳定指纹正是本课的直接前置。本课沿用第 53 课的**重叠二字词 bigram**：连续汉字串 `珍珠奶茶` 切成 `珍珠 / 珠奶 / 奶茶`，步长 1 而非词长 2；英文与数字按 `[a-z0-9]+` 整词提取；单字中文退化为单字，避免短文本漏索引。

SQLite 四表分工：`files` 存路径与元数据、唯一键 `rel`；`postings(term, file_id, tf)` 存倒排词频，复合主键 `(term, file_id)` 挡住重复写入；`terms(term, df)` 存文档频率供 IDF 使用；`meta` 存运行时间。每次增量结束用 `DELETE FROM terms` + `INSERT ... SELECT term, COUNT(*) FROM postings GROUP BY term` 重建 `df`，保证 `df` 与倒排永远同源，不会漂移。

```text
=== 段2：SQLite 倒排索引与增量更新 ===
首次建索引: {'walk': {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}, 'actions': {'added': 28, 'updated': 0, 'unchanged': 0, 'removed': 0, 'binary_or_unreadable': 0}, 'files': 28, 'terms': 484, 'postings': 750} | 耗时 0.023416 秒
二次增量: {'walk': {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}, 'actions': {'added': 0, 'updated': 0, 'unchanged': 28, 'removed': 0, 'binary_or_unreadable': 0}, 'files': 28, 'terms': 484, 'postings': 750} | 耗时 0.006651 秒
索引对账: {'bad_df': 0, 'sum_tf': 775}
高频词项 Top8: [('门店', 16), ('会员', 11), ('员折', 11), ('折扣', 11), ('冷链', 10), ('珍珠', 10), ('配送', 10), ('链配', 10)]
```

### 4.3 增量更新、内容指纹与两阶段检索（本地文件索引核心）

![第56课 本地文件索引与快速搜索工具 概念图解（4/6）](/images/lessons/python-algorithm/56-04.webp)

增量判据分两档：默认 `(size, mtime_ns)` 是零读盘的快筛，二次运行 28 篇全部 `unchanged`，耗时从约 0.028 秒降到约 0.007 秒；开启 `use_hash=True` 时再比 `BLAKE2b` 8 字节内容指纹，用来挡「同字节数改写 + 时间戳被还原」的静默漏更新。

检索按词项**一次取回全部倒排**（`SELECT file_id, tf FROM postings WHERE term=?`），在 Python 里累加 TF-IDF 分数并求候选交集；相比「对每个候选文件分别查库」，SQL 往返次数从 `O(候选数 × 词项数)` 降到 `O(词项数)`。最后读回原文做 `all(kw in norm for kw in kws)` 精验并截取摘要。

```text
=== 段3：两阶段检索与暴力对拍 ===
查询「珍珠奶茶 会员折扣」候选 5 -> 命中 5 篇，暴力对拍 5 篇一致 True，精验滤除假阳性 0
  饮品配方/珍珠奶茶.md                 score=15.8955 | 珍珠奶茶配方：黑糖珍珠 80 克，鲜奶 250 毫升，茶汤 150 毫升。煮珍珠需小火 25 分
  bom_note.txt                 score=11.9567 | 珍珠奶茶 bom 编码测试，会员折扣生效。 
  公告/门店公告_01.md                score=11.9567 | 门店公告 01：下周起珍珠奶茶加料收费标准调整，会员折扣规则不变。 
  培训/新员工入职.md                  score=11.9567 | 新员工入职培训：先学收银防错与会员折扣口径，再学珍珠奶茶与冰美式的标准配方和出杯顺序。 
查询「冷链配送」候选 10 -> 命中 10 篇，暴力对拍 10 篇一致 True，精验滤除假阳性 0
查询「vip9527」候选 0 -> 命中 0 篇，暴力对拍 0 篇一致 True，精验滤除假阳性 0
查询「珍珠 奶盖」候选 0 -> 命中 0 篇，暴力对拍 0 篇一致 True，精验滤除假阳性 0
导出: search_hits.csv 722 B
```

### 4.4 性能实测：为什么高频词快不了几十倍（本地文件索引规律）

![第56课 本地文件索引与快速搜索工具 概念图解（5/6）](/images/lessons/python-algorithm/56-05.webp)

性能结论必须和词频一起讲，不能只背「索引一定快」：

- **低频词**：600 篇里 `bench0599` 只命中 1 篇，倒排只需看几个词项表，索引 0.000886 秒 vs 暴力逐行读 0.078587 秒，约 **88.7 倍**。
- **高频泛词**：`珍珠奶茶 会员折扣` 命中全部 600 篇，倒排候选集很大、还要逐篇读原文精验，索引 0.053230 秒 vs 暴力 0.078565 秒，仅约 **1.5 倍**——与第 53 课「低频快 417 倍、高频仅快 1.2 倍」同一规律。
- **分批写入**：`batch_size=8` 与逐条 `executemany` 在 28 篇小样本上耗时几乎相同（0.011480 vs 0.011556 秒），说明小样本下常数开销主导，不能凭一次实测宣称「批写必然快 N 倍」。
- **内存**：`tracemalloc` 只测内存峰值、不与计时混跑；600 篇规模索引检索 124,364 B vs 暴力全读 204,146 B，省约 1.6 倍。

```text
=== 段4：性能实测 ===
「vip9527」命中 0 | 索引 0.000126 秒 vs 暴力 0.003862 秒 | 加速 30.6 倍
「珍珠奶茶 会员折扣」命中 5 | 索引 0.000608 秒 vs 暴力 0.004495 秒 | 加速 7.4 倍
倒排写入 batch_size=8: 0.011480 秒 vs 逐条 executemany: 0.011556 秒
内存峰值: 索引检索 27145 B vs 暴力全读 27982 B | 省 1.0 倍
规模 600 篇「bench0599」命中 1 | 索引 0.000886 秒 vs 暴力 0.078587 秒 | 加速 88.7 倍
规模 600 篇「珍珠奶茶 会员折扣」命中 600 | 索引 0.053230 秒 vs 暴力 0.078565 秒 | 加速 1.5 倍
规模 600 篇内存峰值: 索引 124364 B vs 暴力全读 204146 B | 省 1.6 倍
```

### 4.5 增量变更、删除与真实边界（本地文件索引维护）

一次真实变更要同时覆盖「改内容、加文件、删文件」三件事，并且删文件必须把它的旧倒排一并清掉，否则 `terms.df` 会与 `postings` 不一致。编码边界按 `utf-8-sig` → `gbk` 回退，含 `NUL` 字节的 `assets/logo.bin` 判为二进制剔除，空文件正常纳入但词项数为 0，超过 `max_size` 的 `oversize.log` 进超大桶。

```text
=== 段5：增量变更与边界 ===
变更后增量: {'added': 1, 'updated': 1, 'unchanged': 26, 'removed': 1, 'binary_or_unreadable': 0} | 文件总数: 28
删除文件已清倒排: True
编码边界: bom_note.txt -> '珍珠奶茶 BOM 编码测试，会员折扣'
编码边界: gbk_note.txt -> '冰美式 GBK 编码测试，冷链配送正'
二进制边界: assets/logo.bin -> None
空文件边界: empty.txt -> ''
```

### 4.6 三错误隔离实测与正解（本地文件索引避坑）

![第56课 本地文件索引与快速搜索工具 概念图解（6/6）](/images/lessons/python-algorithm/56-06.webp)

| 错误 | 类型 | 现象与根因 | 正解 |
|---|---|---|---|
| 错误 1 | 崩溃 | 更新文件漏删旧 `postings`，主键 `(term, file_id)` 抛 `sqlite3.IntegrityError: UNIQUE constraint failed` | 更新前先 `DELETE FROM postings WHERE file_id = ?` |
| 错误 2 | 静默 | `dirs = keep` 重新赋值，剪枝失效，纳入 30 篇（含 `.git/notes.md`、`node_modules/pkg/README.md`），版本库内部笔记被索引 | 用 `dirs[:] = keep` 原地切片，纳入 28 篇 |
| 错误 3 | 静默 | 同字节数改写 + 还原 `mtime_ns`，`(size, mtime_ns)` 判 `unchanged=28`，新词「燕麦奶」命中 0 篇 | 叠加 `(size, mtime_ns, BLAKE2b)` 三判据，`updated=1`，新词命中 1 篇 |

```text
=== 段6：三错误隔离实测 ===
错误1 崩溃: sqlite3.IntegrityError: UNIQUE constraint failed: postings.term, postings.file_id
正解1: 先 DELETE 旧倒排再写新倒排，重建通过，bad_df = 0
错误2 静默: dirnames 重新赋值 -> 纳入 30 篇（剪掉 3 目录失效，.git/notes.md 被扫入）
正解2: dirnames[:] 原地切片 -> 纳入 28 篇，无 .git 文件
错误3 静默: 同大小同 mtime 改写 -> unchanged=28，新词「燕麦奶」命中 0 篇（漏检）；旧词靠原文精验未误报=True
正解3: (size, mtime_ns, BLAKE2b) 三判据 -> updated=1，新词命中 1 篇，索引与原文一致=True

ALL_ASSERTIONS_PASSED
```

## 五、完整 Python 实现（本地文件索引工具源码）

### 5.1 主教学脚本（自包含 6 段）

运行命令：`python 第56课_本地文件索引与快速搜索工具.py`

```python
# -*- coding: utf-8 -*-
"""第56课｜本地文件索引与快速搜索工具（自包含 6 段教学脚本，仅用 Python 标准库）。

运行：python 第56课_本地文件索引与快速搜索工具.py
只读演示沙箱与自建 SQLite 索引库，绝不改动历史课程与代码。
"""
import csv
import hashlib
import math
import os
import re
import shutil
import sqlite3
import sys
import time
import tracemalloc
from collections import Counter
from datetime import datetime

BASE = "E:/WorkBuddy AI/spaces/2026_12_09_08-19-29"
ROOT = BASE + "/算法/综合实战/项目/第56课_演示数据"
DB_PATH = BASE + "/本地索引输出目录file_index.sqlite3"
OUT_DIR = BASE + "/算法/综合实战/文档/第56课_本地索引输出"
RUN_OUT = BASE + "/run_out.txt 实测输出文件"

EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "第56课_本地索引输出"}
TEXT_EXTS = {".txt", ".md", ".py", ".json", ".csv", ".log"}
MAX_SIZE = 4096
BASE_MTIME_NS = 1767000000000000000

DOCS = {
    "饮品配方/珍珠奶茶.md": "珍珠奶茶配方：黑糖珍珠 80 克，鲜奶 250 毫升，茶汤 150 毫升。煮珍珠需小火 25 分钟，会员折扣不适用于加料。\n",
    "饮品配方/冰美式.md": "冰美式配方：浓缩咖啡 36 毫升，冰水 180 毫升，冰块 120 克。出杯温度控制在 4 摄氏度，门店巡检时核对萃取时间。\n",
    "饮品配方/芋泥波波.md": "芋泥波波配方：芋泥 90 克，鲜奶 220 毫升，波波 60 克。冷链配送到店后需冷藏保存，开封后 24 小时内使用。\n",
    "饮品配方/抹茶拿铁.md": "抹茶拿铁配方：抹茶粉 4 克，温水 40 毫升，鲜奶 220 毫升。禁止使用沸腾水冲调抹茶，避免发苦。\n",
    "门店运营/会员折扣规则.md": "会员折扣规则：银卡九折，金卡八五折，黑卡八折。第二杯半价活动与会员折扣不可叠加，收银系统按较高优惠自动选择。\n",
    "门店运营/早班巡检清单.md": "早班门店巡检清单：检查冰箱温度、咖啡机压力、珍珠锅清洁、价目牌与会员折扣海报是否一致。\n",
    "门店运营/晚班闭店流程.md": "晚班闭店流程：清点当日营收、冷链配送签收单、设备断电、垃圾清运并上传门店巡检照片。\n",
    "门店运营/设备维护记录.md": "设备维护记录：制冰机每两周除垢，咖啡机每日反冲洗，封口机每周检查温控。异常工单同步总部冷链配送群。\n",
    "物流通知/冷链配送周报.md": "冷链配送周报：本周 42 家门店准点率 97.6%，华东仓调拨 18 车次，鲜奶到店温度全部低于 6 摄氏度。\n",
    "物流通知/包材补货单.md": "包材补货单：珍珠奶茶杯 3000 只、冰美式杯 2000 只、吸管 5000 支，请门店在周五前确认收货。\n",
    "物流通知/华东仓调拨.md": "华东仓调拨：因冬季新品上市，向 12 家门店追加芋泥与波波库存，冷链配送车辆编号 A03。\n",
    "活动方案/第二杯半价.md": "第二杯半价活动：每周三 14 点至 17 点，珍珠奶茶与抹茶拿铁参与，会员折扣仍按原规则独立结算。\n",
    "活动方案/会员日.md": "会员日方案：每月 18 日黑卡会员双倍积分，会员折扣叠加赠品券，冰美式不参与第二杯半价。\n",
    "活动方案/冬季新品.md": "冬季新品：热芋泥波波与热珍珠奶茶上线，配合冷链配送调整鲜奶到店频次，门店巡检需核查保温桶。\n",
    "培训/新员工入职.md": "新员工入职培训：先学收银防错与会员折扣口径，再学珍珠奶茶与冰美式的标准配方和出杯顺序。\n",
    "培训/收银防错.md": "收银防错要点：核对杯型、加料与会员折扣，第二杯半价需两杯同品类，勿把冰美式误选成热美式。\n",
    "培训/客诉处理.md": "客诉处理：饮品温度不足或珍珠偏硬时先致歉重做，记录门店巡检编号并反馈冷链配送批次。\n",
    "公告/门店公告_01.md": "门店公告 01：下周起珍珠奶茶加料收费标准调整，会员折扣规则不变。\n",
    "公告/门店公告_02.md": "门店公告 02：华东仓冷链配送到达时间提前 30 分钟，请早班做好签收。\n",
    "公告/门店公告_03.md": "门店公告 03：冰美式萃取头更换完成，门店巡检请复核浓度。\n",
    "公告/门店公告_04.md": "门店公告 04：第二杯半价活动延长两周，会员折扣不可叠加。\n",
    "公告/门店公告_05.md": "门店公告 05：芋泥波波原料批次切换，冷链配送单随货附上检验报告。\n",
    "公告/门店公告_06.md": "门店公告 06：会员日积分系统升级，黑卡会员折扣额度不变。\n",
    "公告/门店公告_07.md": "门店公告 07：抹茶拿铁配方微调，门店巡检核对抹茶粉称量。\n",
    "公告/门店公告_08.md": "门店公告 08：冬季新品热饮上市，珍珠奶茶与芋泥波波备货翻倍。\n",
}
DECOYS = {
    ".git/config": "[core]\nrepositoryformatversion = 0\n",
    ".git/HEAD": "ref: refs/heads/main\n",
    ".git/notes.md": "GIT 内部笔记：珍珠奶茶与会员折扣配置存于版本库，禁止对外索引。\n",
    "node_modules/pkg/index.js": "module.exports = { name: 'decoy' };\n",
    "node_modules/pkg/README.md": "依赖包说明：冷链配送依赖示例，非总部知识库文档。\n",
    "__pycache__/module.pyc": "bytecode decoy\n",
    "assets/logo.bin": "BINARY\x00\x01\x02珍珠奶茶",
}
SPECIAL = {
    "bom_note.txt": ("\ufeff" + "珍珠奶茶 BOM 编码测试，会员折扣生效。\n", "utf-8"),
    "gbk_note.txt": ("冰美式 GBK 编码测试，冷链配送正常。\n", "gbk"),
    "empty.txt": ("", "utf-8"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY, rel TEXT UNIQUE, abs_path TEXT,
    size INTEGER, mtime_ns INTEGER, ext TEXT, token_count INTEGER, indexed_at TEXT,
    content_hash TEXT
);
CREATE TABLE IF NOT EXISTS postings (
    term TEXT, file_id INTEGER, tf INTEGER, PRIMARY KEY (term, file_id)
);
CREATE TABLE IF NOT EXISTS terms (term TEXT PRIMARY KEY, df INTEGER);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""


def normalize(text):
    return text.lower()


def tokenize(text):
    """英文整词 + 中文重叠二字词；中文单字串退化为单字。"""
    s = normalize(text)
    out = [m.group() for m in re.finditer(r"[a-z0-9]+", s)]
    for m in re.finditer(r"[\u4e00-\u9fff]+", s):
        run = m.group()
        out.extend([run] if len(run) == 1 else [run[i:i + 2] for i in range(len(run) - 1)])
    return out


def query_keywords(query):
    return [normalize(k) for k in query.strip().split() if k.strip()]


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    if b"\x00" in raw:
        return None
    for enc in ("utf-8-sig", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def file_digest(path):
    """BLAKE2b 8 字节稳定内容指纹（第53课迁移）：跨进程稳定，不随 Python 随机盐漂移。"""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    return hashlib.blake2b(raw, digest_size=8).hexdigest()


def walk_files(root, exclude_dirs=EXCLUDE_DIRS, text_exts=TEXT_EXTS, max_size=MAX_SIZE, prune_inplace=True):
    """扫描漏斗守恒；prune_inplace=False 演示重新赋值剪枝失效。"""
    files, stats = [], Counter()
    root = os.path.abspath(root)
    for cur, dirs, names in os.walk(root, followlinks=False):
        stats["scanned_dirs"] += 1
        before = len(dirs)
        keep = sorted(d for d in dirs if d not in exclude_dirs and not os.path.islink(os.path.join(cur, d)))
        if prune_inplace:
            dirs[:] = keep
        else:
            dirs = keep  # 静默错：os.walk 仍按原 dirs 列表深入被排除目录
        stats["pruned_dirs"] += before - len(keep)
        for name in sorted(names):
            p = os.path.join(cur, name)
            rel = os.path.relpath(p, root).replace("\\", "/")
            stats["candidates"] += 1
            if os.path.islink(p):
                stats["skipped_link"] += 1
                continue
            try:
                st = os.stat(p)
            except OSError:
                stats["read_errors"] += 1
                continue
            if not os.path.isfile(p):
                stats["skipped_link"] += 1
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext not in text_exts:
                stats["skipped_ext"] += 1
                continue
            if st.st_size > max_size:
                stats["skipped_size"] += 1
                continue
            files.append((rel, p, st.st_size, st.st_mtime_ns, ext))
            stats["included"] += 1
    assert stats["candidates"] == (stats["included"] + stats["skipped_ext"]
                                   + stats["skipped_size"] + stats["skipped_link"]
                                   + stats["read_errors"])
    return files, {**stats, "read_errors": stats.get("read_errors", 0)}


def build_demo(root, max_size=MAX_SIZE):
    """幂等重建确定性沙箱，固定 mtime_ns 保证结果可复现。"""
    if os.path.exists(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)
    idx = 0
    groups = [(DOCS, "utf-8"), (DECOYS, "utf-8"), (SPECIAL, None)]
    for mapping, _ in groups:
        for rel, val in mapping.items():
            p = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            content, enc = val if isinstance(val, tuple) else (val, "utf-8")
            if rel.endswith(".bin"):
                with open(p, "wb") as f:
                    f.write(content.encode("utf-8", errors="replace"))
            else:
                with open(p, "w", encoding=enc, newline="\n") as f:
                    f.write(content)
            ns = BASE_MTIME_NS + idx * 10 ** 9
            os.utime(p, ns=(ns, ns))
            idx += 1
    big = os.path.join(root, "oversize.log")
    with open(big, "wb") as f:
        f.write(b"x" * (max_size + 10))
    os.utime(big, ns=(BASE_MTIME_NS + idx * 10 ** 9,) * 2)
    idx += 1
    # 尝试建符号链接（Windows 无权限时如实跳过，不伪造）
    link = os.path.join(root, "shortcut_珍珠奶茶.md")
    try:
        os.symlink(os.path.join(root, "饮品配方", "珍珠奶茶.md"), link)
        link_status = "created"
    except OSError as e:
        link_status = "skipped:" + type(e).__name__
    return len(DOCS) + len(DECOYS) + len(SPECIAL) + 1, link_status


def init_db(conn):
    conn.executescript(SCHEMA)


def rebuild_terms(conn):
    conn.execute("DELETE FROM terms")
    conn.execute("INSERT INTO terms(term, df) SELECT term, COUNT(*) FROM postings GROUP BY term")


def index_directory(conn, root, batch_size=8, delete_old_postings=True, max_size=MAX_SIZE, use_hash=False):
    """增量更新：默认 (size, mtime_ns) 快筛；use_hash=True 再比 BLAKE2b 内容指纹防同大小同时间戳漏更新。"""
    files, stats = walk_files(root, max_size=max_size)
    existing = {rel: (size, mtime_ns, content_hash) for rel, size, mtime_ns, content_hash in
                conn.execute("SELECT rel, size, mtime_ns, content_hash FROM files")}
    seen, actions, batch = set(), Counter(), []
    for rel, abs_path, size, mtime_ns, ext in files:
        seen.add(rel)
        digest = file_digest(abs_path) if use_hash else None
        if rel in existing and existing[rel][:2] == (size, mtime_ns):
            if not use_hash or existing[rel][2] == digest:
                actions["unchanged"] += 1
                continue
        text = read_text(abs_path)
        if text is None:
            actions["binary_or_unreadable"] += 1
            continue
        toks = tokenize(text)
        tf = Counter(toks)
        cur = conn.execute("SELECT id FROM files WHERE rel = ?", (rel,)).fetchone()
        if cur is not None:
            if delete_old_postings:
                conn.execute("DELETE FROM postings WHERE file_id = ?", (cur[0],))
            fid = cur[0]
            conn.execute("UPDATE files SET abs_path=?,size=?,mtime_ns=?,ext=?,token_count=?,indexed_at=?,content_hash=? WHERE id=?",
                         (abs_path, size, mtime_ns, ext, len(toks),
                          datetime.now().isoformat(timespec="seconds"), digest, fid))
            action = "updated"
        else:
            c = conn.execute("INSERT INTO files(rel,abs_path,size,mtime_ns,ext,token_count,indexed_at,content_hash) VALUES(?,?,?,?,?,?,?,?)",
                             (rel, abs_path, size, mtime_ns, ext, len(toks),
                              datetime.now().isoformat(timespec="seconds"), digest))
            fid = c.lastrowid
            action = "added"
        batch.extend((term, fid, cnt) for term, cnt in tf.items())
        actions[action] += 1
        if len(batch) >= batch_size * 40:
            conn.executemany("INSERT INTO postings(term, file_id, tf) VALUES(?,?,?)", batch)
            batch.clear()
    if batch:
        conn.executemany("INSERT INTO postings(term, file_id, tf) VALUES(?,?,?)", batch)
    stale = sorted(set(existing) - seen)
    for rel in stale:
        row = conn.execute("SELECT id FROM files WHERE rel = ?", (rel,)).fetchone()
        if row:
            conn.execute("DELETE FROM postings WHERE file_id = ?", (row[0],))
            conn.execute("DELETE FROM files WHERE id = ?", (row[0],))
    actions["removed"] = len(stale)
    rebuild_terms(conn)
    conn.commit()
    return {"walk": stats,
            "actions": {k: actions.get(k, 0) for k in
                        ("added", "updated", "unchanged", "removed", "binary_or_unreadable")},
            "files": conn.execute("SELECT COUNT(*) FROM files").fetchone()[0],
            "terms": conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0],
            "postings": conn.execute("SELECT COUNT(*) FROM postings").fetchone()[0]}


def candidate_ids(conn, keyword):
    toks = tokenize(keyword)
    if not toks:
        return set()
    result = None
    for tok in toks:
        ids = {r[0] for r in conn.execute("SELECT file_id FROM postings WHERE term=?", (tok,))}
        result = ids if result is None else (result & ids)
        if not result:
            break
    return result or set()


def search(conn, query, limit=10, verify=True):
    """两阶段检索：按词项一次取回倒排 -> 交集粗筛 + TF-IDF 排序 -> 原文精验 -> 摘要。"""
    kws = query_keywords(query)
    if not kws:
        return {"hits": [], "candidates": 0, "false_positives": 0}
    N = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    toks = set(t for kw in kws for t in tokenize(kw))
    score_map, sets = Counter(), []
    for tok in toks:
        # 关键优化：按词项一次取回全部倒排，而不是逐文件查库（第43课「减重复」迁移）
        postings = conn.execute("SELECT file_id, tf FROM postings WHERE term=?", (tok,)).fetchall()
        sets.append({fid for fid, _ in postings})
        idf = math.log((N + 1) / (len(postings) + 1)) + 1.0
        for fid, tf in postings:
            score_map[fid] += tf * idf
    candidates = set.intersection(*sets) if sets else set()
    path_map = {fid: (rel, abs_path) for fid, rel, abs_path in
                conn.execute("SELECT id, rel, abs_path FROM files")}
    rows = [{"rel": path_map[fid][0], "abs_path": path_map[fid][1],
             "score": score_map[fid]} for fid in candidates if fid in path_map]
    rows.sort(key=lambda r: (-r["score"], r["rel"]))
    hits, fp = [], 0
    for r in rows:
        text = read_text(r["abs_path"])
        norm = normalize(text) if text is not None else ""
        if verify and not all(kw in norm for kw in kws):
            fp += 1
            continue
        first = min((norm.find(kw) for kw in kws if kw in norm), default=-1)
        r["snippet"] = norm[max(0, first - 20):first + 48].replace("\n", " ") if first >= 0 else ""
        hits.append(r)
        if len(hits) >= limit:
            break
    return {"hits": hits, "candidates": len(candidates), "false_positives": fp}


def brute_force_lines(root, query, max_size=MAX_SIZE):
    kws = query_keywords(query)
    files, _ = walk_files(root, max_size=max_size)
    out = {}
    for rel, abs_path, *_ in files:
        text = read_text(abs_path)
        if text is None:
            continue
        lines = [i + 1 for i, ln in enumerate(normalize(text).splitlines()) if all(kw in ln for kw in kws)]
        if lines:
            out[rel] = lines
    return out


def integrity_check(conn):
    bad_df = conn.execute("""
        SELECT COUNT(*) FROM terms t LEFT JOIN
        (SELECT term, COUNT(*) AS df FROM postings GROUP BY term) p
        ON t.term = p.term WHERE p.df IS NULL OR t.df != p.df
    """).fetchone()[0]
    sum_tf = conn.execute("SELECT COALESCE(SUM(tf),0) FROM postings").fetchone()[0]
    return {"bad_df": bad_df, "sum_tf": sum_tf}


def safe_cell(v):
    s = str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    buf = []
    def p(*args):
        line = " ".join(str(a) for a in args)
        buf.append(line)
        print(line)

    # ===== 段 1：生活化场景 + 沙箱 + 扫描漏斗 =====
    p("=== 段1：目录扫描与守恒漏斗 ===")
    total_files, link_status = build_demo(ROOT)
    p("沙箱创建文件数:", total_files, "| 符号链接:", link_status)
    files, stats = walk_files(ROOT)
    p("扫描漏斗:", stats)
    p("守恒校验: 候选 %d = 纳入 %d + 扩展名跳过 %d + 超大跳过 %d + 链接跳过 %d + 读取失败 %d" % (
        stats["candidates"], stats["included"], stats["skipped_ext"],
        stats["skipped_size"], stats["skipped_link"], stats.get("read_errors", 0)))
    assert stats["pruned_dirs"] == 3, "应剪掉 .git / node_modules / __pycache__ 三个目录"
    assert stats["skipped_size"] == 1 and stats["skipped_ext"] == 1
    p("纳入文件前 5 个:", [f[0] for f in files[:5]])
    assert ".git/config" not in [f[0] for f in files]

    # ===== 段 2：SQLite 倒排索引与增量更新 =====
    p("\n=== 段2：SQLite 倒排索引与增量更新 ===")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    t0 = time.perf_counter()
    info1 = index_directory(conn, ROOT)
    dt_cold = time.perf_counter() - t0
    p("首次建索引:", info1, "| 耗时 %.6f 秒" % dt_cold)
    t0 = time.perf_counter()
    info2 = index_directory(conn, ROOT)
    dt_warm = time.perf_counter() - t0
    p("二次增量:", info2, "| 耗时 %.6f 秒" % dt_warm)
    assert info2["actions"]["unchanged"] == info1["files"]
    assert info2["actions"]["added"] == 0 and info2["actions"]["updated"] == 0
    p("索引对账:", integrity_check(conn))
    assert integrity_check(conn)["bad_df"] == 0
    sample = conn.execute("SELECT term, df FROM terms ORDER BY df DESC, term LIMIT 8").fetchall()
    p("高频词项 Top8:", sample)

    # ===== 段 3：两阶段检索 + 暴力对拍 =====
    p("\n=== 段3：两阶段检索与暴力对拍 ===")
    queries = ["珍珠奶茶 会员折扣", "冷链配送", "vip9527", "珍珠 奶盖"]
    for q in queries:
        res = search(conn, q)
        bf = brute_force_lines(ROOT, q)
        hit_rels = [h["rel"] for h in res["hits"]]
        assert set(hit_rels) == set(bf), "检索与暴力对拍不一致: " + q
        p("查询「%s」候选 %d -> 命中 %d 篇，暴力对拍 %d 篇一致 True，精验滤除假阳性 %d" % (
            q, res["candidates"], len(hit_rels), len(bf), res["false_positives"]))
        if q == "珍珠奶茶 会员折扣":
            for h in res["hits"][:4]:
                p("  %-28s score=%.4f | %s" % (h["rel"], h["score"], h["snippet"]))
    csv_path = os.path.join(OUT_DIR, "search_hits.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "rel", "score", "snippet"])
        for i, h in enumerate(search(conn, queries[0])["hits"], 1):
            w.writerow([i, safe_cell(h["rel"]), "%.4f" % h["score"], safe_cell(h["snippet"])])
    p("导出:", os.path.basename(csv_path), os.path.getsize(csv_path), "B")

    # ===== 段 4：性能实测（低频/高频、全量/增量、批提交/逐条、内存） =====
    p("\n=== 段4：性能实测 ===")
    # 低频词 vs 高频词：索引与暴力耗时分别独立计时
    for q in ("vip9527", "珍珠奶茶 会员折扣"):
        t0 = time.perf_counter()
        r_idx = search(conn, q)
        dt_idx = time.perf_counter() - t0
        t0 = time.perf_counter()
        r_bf = brute_force_lines(ROOT, q)
        dt_bf = time.perf_counter() - t0
        assert set(h["rel"] for h in r_idx["hits"]) == set(r_bf)
        p("「%s」命中 %d | 索引 %.6f 秒 vs 暴力 %.6f 秒 | 加速 %.1f 倍" % (
            q, len(r_bf), dt_idx, dt_bf, dt_bf / max(dt_idx, 1e-9)))
    # 批提交 vs 逐条提交（独立临时库）
    batch_db = os.path.join(OUT_DIR, "_bench_batch.sqlite3")
    single_db = os.path.join(OUT_DIR, "_bench_single.sqlite3")
    for pth in (batch_db, single_db):
        if os.path.exists(pth):
            os.remove(pth)
    c1 = sqlite3.connect(batch_db); init_db(c1)
    t0 = time.perf_counter(); index_directory(c1, ROOT, batch_size=8); dt_batch = time.perf_counter() - t0
    c1.close()
    c2 = sqlite3.connect(single_db); init_db(c2)
    t0 = time.perf_counter(); index_directory(c2, ROOT, batch_size=0); dt_single = time.perf_counter() - t0
    c2.close()
    p("倒排写入 batch_size=8: %.6f 秒 vs 逐条 executemany: %.6f 秒" % (dt_batch, dt_single))
    # tracemalloc 只测内存峰值
    tracemalloc.start()
    r_mem = search(conn, "珍珠奶茶 会员折扣")
    _, peak_idx = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    tracemalloc.start()
    r_mem2 = brute_force_lines(ROOT, "珍珠奶茶 会员折扣")
    _, peak_bf = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert set(h["rel"] for h in r_mem["hits"]) == set(r_mem2)
    p("内存峰值: 索引检索 %d B vs 暴力全读 %d B | 省 %.1f 倍" % (
        peak_idx, peak_bf, peak_bf / max(peak_idx, 1)))
    # 规模化对照：600 篇 × 12 行合成语料，验证「低频极快、高频优势收窄」规律
    bench_root = "C:/rustbuild/lesson56/bench_corpus"
    if os.path.exists(bench_root):
        shutil.rmtree(bench_root)
    os.makedirs(bench_root, exist_ok=True)
    pool = [DOCS[k].strip() for k in sorted(DOCS)]
    for i in range(600):
        body = "\n".join(pool[(i + j) % len(pool)] for j in range(12))
        body += "\n专属核对码 bench%04d，仅供性能对照。\n" % i
        with open(os.path.join(bench_root, "doc_%04d.md" % i), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    bench_db = os.path.join(OUT_DIR, "_bench_scale.sqlite3")
    if os.path.exists(bench_db):
        os.remove(bench_db)
    cb = sqlite3.connect(bench_db); init_db(cb)
    index_directory(cb, bench_root, use_hash=True)
    for q in ("bench0599", "珍珠奶茶 会员折扣"):
        t0 = time.perf_counter(); r_idx = search(cb, q, limit=100000); dt_idx = time.perf_counter() - t0
        t0 = time.perf_counter(); r_bf = brute_force_lines(bench_root, q); dt_bf = time.perf_counter() - t0
        assert set(h["rel"] for h in r_idx["hits"]) == set(r_bf)
        p("规模 600 篇「%s」命中 %d | 索引 %.6f 秒 vs 暴力 %.6f 秒 | 加速 %.1f 倍" % (
            q, len(r_bf), dt_idx, dt_bf, dt_bf / max(dt_idx, 1e-9)))
    tracemalloc.start(); search(cb, "bench0599", limit=100000); _, pk_i = tracemalloc.get_traced_memory(); tracemalloc.stop()
    tracemalloc.start(); brute_force_lines(bench_root, "bench0599"); _, pk_b = tracemalloc.get_traced_memory(); tracemalloc.stop()
    p("规模 600 篇内存峰值: 索引 %d B vs 暴力全读 %d B | 省 %.1f 倍" % (
        pk_i, pk_b, pk_b / max(pk_i, 1)))
    cb.close()
    shutil.rmtree(bench_root, ignore_errors=True)
    os.remove(bench_db)

    # ===== 段 5：增量变更、删除与边界处理 =====
    p("\n=== 段5：增量变更与边界 ===")
    mod = os.path.join(ROOT, "饮品配方", "珍珠奶茶.md")
    with open(mod, "w", encoding="utf-8", newline="\n") as f:
        f.write("珍珠奶茶配方更新：新增燕麦奶版本，会员折扣仍适用，门店巡检请核对新价目牌。\n")
    new_ns = BASE_MTIME_NS + 999 * 10 ** 9
    os.utime(mod, ns=(new_ns, new_ns))
    added = os.path.join(ROOT, "公告", "门店公告_09.md")
    with open(added, "w", encoding="utf-8", newline="\n") as f:
        f.write("门店公告 09：新增 vip9527 内部核对码，仅限总部索引测试。\n")
    os.remove(os.path.join(ROOT, "公告", "门店公告_08.md"))
    info3 = index_directory(conn, ROOT)
    p("变更后增量:", info3["actions"], "| 文件总数:", info3["files"])
    assert info3["actions"]["updated"] == 1 and info3["actions"]["added"] == 1
    assert info3["actions"]["removed"] == 1 and info3["actions"]["unchanged"] == info1["files"] - 2
    assert integrity_check(conn)["bad_df"] == 0
    assert search(conn, "燕麦奶")["hits"][0]["rel"] == "饮品配方/珍珠奶茶.md"
    p("删除文件已清倒排:", "公告/门店公告_08.md" not in [h["rel"] for h in search(conn, "备货翻倍")["hits"]])
    p("编码边界: bom_note.txt ->", repr(read_text(os.path.join(ROOT, "bom_note.txt"))[:18]))
    p("编码边界: gbk_note.txt ->", repr(read_text(os.path.join(ROOT, "gbk_note.txt"))[:18]))
    p("二进制边界: assets/logo.bin ->", read_text(os.path.join(ROOT, "assets/logo.bin")))
    p("空文件边界: empty.txt ->", repr(read_text(os.path.join(ROOT, "empty.txt"))))
    assert read_text(os.path.join(ROOT, "assets/logo.bin")) is None
    assert read_text(os.path.join(ROOT, "bom_note.txt")).startswith("珍珠奶茶")
    assert read_text(os.path.join(ROOT, "gbk_note.txt")).startswith("冰美式")
    # 恢复沙箱，并开启内容指纹基线条目，供段6演示同大小同时间戳陷阱
    build_demo(ROOT)
    index_directory(conn, ROOT, use_hash=True)
    assert integrity_check(conn)["bad_df"] == 0

    # ===== 段 6：三错误隔离实测 + 正解 assert =====
    p("\n=== 段6：三错误隔离实测 ===")
    # 错误1（崩溃）：更新文件时漏删旧 postings，主键冲突
    err_db = os.path.join(OUT_DIR, "_err1.sqlite3")
    if os.path.exists(err_db):
        os.remove(err_db)
    ce = sqlite3.connect(err_db); init_db(ce)
    index_directory(ce, ROOT)
    touch = os.path.join(ROOT, "公告", "门店公告_01.md")
    st_touch = os.stat(touch)
    os.utime(touch, ns=(st_touch.st_mtime_ns + 10 ** 9,) * 2)
    try:
        index_directory(ce, ROOT, delete_old_postings=False)
        p("错误1 未触发（异常）")
    except sqlite3.IntegrityError as e:
        p("错误1 崩溃: sqlite3.IntegrityError:", e)
    os.utime(touch, ns=(st_touch.st_mtime_ns, st_touch.st_mtime_ns))
    ce.close()
    ce = sqlite3.connect(err_db)
    index_directory(ce, ROOT, delete_old_postings=True, use_hash=True)
    p("正解1: 先 DELETE 旧倒排再写新倒排，重建通过，bad_df =", integrity_check(ce)["bad_df"])
    assert integrity_check(ce)["bad_df"] == 0
    ce.close()
    # 错误2（静默）：dirnames 重新赋值剪枝失效，.git/notes.md 等被扫入
    bad_files, bad_stats = walk_files(ROOT, prune_inplace=False)
    p("错误2 静默: dirnames 重新赋值 -> 纳入 %d 篇（剪掉 %d 目录失效，.git/notes.md 被扫入）" % (
        bad_stats["included"], bad_stats["pruned_dirs"]))
    assert any(".git/notes.md" == f[0] for f in bad_files)
    p("正解2: dirnames[:] 原地切片 -> 纳入 %d 篇，无 .git 文件" % stats["included"])
    assert not any(".git/" in f[0] for f in files)
    # 错误3（静默）：同字节数改写 + 还原 mtime_ns，只用 (size, mtime_ns) 快筛会漏更新
    target = os.path.join(ROOT, "公告", "门店公告_01.md")
    st0 = os.stat(target)
    old_text = read_text(target)
    new_text = old_text.replace("珍珠", "燕麦")
    assert len(new_text.encode("utf-8")) == st0.st_size, "改写须保持字节数一致"
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_text)
    os.utime(target, ns=(st0.st_mtime_ns, st0.st_mtime_ns))
    info_bad = index_directory(conn, ROOT, use_hash=False)
    bad_new = search(conn, "燕麦奶")["hits"]
    bad_old = search(conn, "珍珠奶茶")["hits"]
    p("错误3 静默: 同大小同 mtime 改写 -> unchanged=%d，新词「燕麦奶」命中 %d 篇（漏检）；旧词靠原文精验未误报=%s" % (
        info_bad["actions"]["unchanged"], len(bad_new),
        "公告/门店公告_01.md" not in [h["rel"] for h in bad_old]))
    assert len(bad_new) == 0 and "公告/门店公告_01.md" not in [h["rel"] for h in bad_old]
    info_fix = index_directory(conn, ROOT, use_hash=True)
    fix_new = search(conn, "燕麦奶")["hits"]
    p("正解3: (size, mtime_ns, BLAKE2b) 三判据 -> updated=%d，新词命中 %d 篇，索引与原文一致=%s" % (
        info_fix["actions"]["updated"], len(fix_new),
        fix_new and fix_new[0]["rel"] == "公告/门店公告_01.md"))
    assert info_fix["actions"]["updated"] == 1
    assert len(fix_new) == 1 and fix_new[0]["rel"] == "公告/门店公告_01.md"
    assert integrity_check(conn)["bad_df"] == 0
    # 恢复沙箱与索引库，供工程包测试对拍
    build_demo(ROOT)
    index_directory(conn, ROOT, use_hash=True)
    assert integrity_check(conn)["bad_df"] == 0
    conn.close()
    for tmp in (batch_db, single_db, err_db):
        if os.path.exists(tmp):
            os.remove(tmp)
    p("\nALL_ASSERTIONS_PASSED")
    with open(RUN_OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(buf) + "\n")


if __name__ == "__main__":
    main()
```

### 5.2 工程包模块源码

工程包目录 `file_index_tool/` 共 9 个 `.py`，其中 `test_file_index_tool.py` 为 10 个 `unittest` 用例。运行命令：`python -m unittest file_index_tool.test_file_index_tool -v`

#### __init__.py

```python
# -*- coding: utf-8 -*-
"""本地文件索引与快速搜索工具包（Python 标准库实现）。"""
from . import indexer, pipeline, searcher, tokenizer, walker

__all__ = ["indexer", "pipeline", "searcher", "tokenizer", "walker"]
``` #### tokenizer.py

```python
# -*- coding: utf-8 -*-
"""中英文混合分词：英文整词 + 中文重叠二字词（bigram），并保留用于原文精验的关键词切分。"""
import re

ASCII_WORD = re.compile(r"[a-z0-9]+")
CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")


def normalize(text: str) -> str:
    """统一小写，供倒排词项与原文精验共用同一口径。"""
    return text.lower()


def tokenize(text: str) -> list:
    """把一段文本切成倒排索引词项。中文单字成串时退化为单字，避免短文本漏索引。"""
    s = normalize(text)
    out = []
    for m in ASCII_WORD.finditer(s):
        out.append(m.group())
    for m in CJK_RUN.finditer(s):
        run = m.group()
        if len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i:i + 2] for i in range(len(run) - 1))
    return out


def query_keywords(query: str) -> list:
    """把用户查询按空白拆成关键词；每个关键词整体参与原文精验。"""
    return [normalize(k) for k in query.strip().split() if k.strip()]


def read_text(path: str):
    """按 utf-8-sig -> gbk 顺序回退读取纯文本；含 NUL 字节判为二进制返回 None。"""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if b"\x00" in raw:
        return None
    for enc in ("utf-8-sig", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return None
``` #### walker.py

```python
# -*- coding: utf-8 -*-
"""安全目录遍历：原地切片剪枝、跳符号链接、按扩展名与大小过滤，并给出守恒漏斗。"""
import os
from collections import Counter

DEFAULT_EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "第56课_本地索引输出"}
DEFAULT_TEXT_EXTS = {".txt", ".md", ".py", ".json", ".csv", ".log"}
DEFAULT_MAX_SIZE = 2 * 1024 * 1024


def walk_files(root, exclude_dirs=None, text_exts=None, max_size=None):
    """返回 (files, stats)。

    files: [(rel, abs_path, size, mtime_ns, ext)]，rel 使用正斜杠相对路径。
    stats: 扫描漏斗计数，保证 `候选 = 纳入 + 扩展名跳过 + 超大跳过 + 链接跳过 + 读取失败`。
    """
    exclude_dirs = DEFAULT_EXCLUDE_DIRS if exclude_dirs is None else set(exclude_dirs)
    text_exts = DEFAULT_TEXT_EXTS if text_exts is None else set(text_exts)
    max_size = DEFAULT_MAX_SIZE if max_size is None else max_size
    files, stats = [], Counter()
    root = os.path.abspath(root)
    for cur, dirs, names in os.walk(root, followlinks=False):
        stats["scanned_dirs"] += 1
        before = len(dirs)
        # 关键：必须原地切片，dirnames[:] = ...，重新赋值剪枝不生效
        dirs[:] = sorted(d for d in dirs if d not in exclude_dirs and not os.path.islink(os.path.join(cur, d)))
        stats["pruned_dirs"] += before - len(dirs)
        for name in sorted(names):
            abs_path = os.path.join(cur, name)
            rel = os.path.relpath(abs_path, root).replace("\\", "/")
            stats["candidates"] += 1
            if os.path.islink(abs_path):
                stats["skipped_link"] += 1
                continue
            try:
                st = os.stat(abs_path)
            except OSError:
                stats["read_errors"] += 1
                continue
            if not os.path.isfile(abs_path):
                stats["skipped_link"] += 1
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext not in text_exts:
                stats["skipped_ext"] += 1
                continue
            if st.st_size > max_size:
                stats["skipped_size"] += 1
                continue
            files.append((rel, abs_path, st.st_size, st.st_mtime_ns, ext))
            stats["included"] += 1
    assert stats["candidates"] == (stats["included"] + stats["skipped_ext"]
                                   + stats["skipped_size"] + stats["skipped_link"]
                                   + stats["read_errors"]), "扫描漏斗不守恒"
    return files, {k: stats.get(k, 0) for k in (
        "scanned_dirs", "pruned_dirs", "candidates", "included",
        "skipped_ext", "skipped_size", "skipped_link", "read_errors")}
``` #### indexer.py

```python
# -*- coding: utf-8 -*-
"""SQLite 持久化倒排索引：增量更新（size + mtime_ns 双判据）、批量提交、词项频次表重建。"""
import hashlib
import os
import sqlite3
from collections import Counter
from datetime import datetime

from . import tokenizer, walker

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY,
    rel TEXT UNIQUE,
    abs_path TEXT,
    size INTEGER,
    mtime_ns INTEGER,
    ext TEXT,
    token_count INTEGER,
    indexed_at TEXT,
    content_hash TEXT
);
CREATE TABLE IF NOT EXISTS postings (
    term TEXT,
    file_id INTEGER,
    tf INTEGER,
    PRIMARY KEY (term, file_id)
);
CREATE TABLE IF NOT EXISTS terms (
    term TEXT PRIMARY KEY,
    df INTEGER
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def open_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def rebuild_terms(conn):
    """由 postings 表重建 terms.df，保证 df 与倒排记录永远一致。"""
    conn.execute("DELETE FROM terms")
    conn.execute("INSERT INTO terms(term, df) SELECT term, COUNT(*) FROM postings GROUP BY term")


def file_digest(path):
    """BLAKE2b 8 字节稳定指纹：防同大小同 mtime 改写漏更新。"""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    return hashlib.blake2b(raw, digest_size=8).hexdigest()


def index_directory(conn, root, batch_size=8, use_hash=False, **walk_kwargs):
    """扫描 root 并增量更新索引，返回统计字典。"""
    files, stats = walker.walk_files(root, **walk_kwargs)
    existing = {rel: (size, mtime_ns, content_hash) for rel, size, mtime_ns, content_hash in
                conn.execute("SELECT rel, size, mtime_ns, content_hash FROM files")}
    seen = set()
    actions = Counter()
    total_tokens = 0
    batch = []
    for rel, abs_path, size, mtime_ns, ext in files:
        seen.add(rel)
        digest = file_digest(abs_path) if use_hash else None
        if rel in existing and existing[rel][:2] == (size, mtime_ns):
            if not use_hash or existing[rel][2] == digest:
                actions["unchanged"] += 1
                continue
        action = "updated" if rel in existing else "added"
        text = tokenizer.read_text(abs_path)
        if text is None:
            actions["binary_or_unreadable"] += 1
            continue
        toks = tokenizer.tokenize(text)
        tf = Counter(toks)
        cur = conn.execute("SELECT id FROM files WHERE rel = ?", (rel,)).fetchone()
        if cur is not None:
            # 必须先删旧倒排：否则主键 (term, file_id) 触发 IntegrityError
            conn.execute("DELETE FROM postings WHERE file_id = ?", (cur[0],))
            file_id = cur[0]
            conn.execute("UPDATE files SET abs_path=?, size=?, mtime_ns=?, ext=?, token_count=?, indexed_at=?, content_hash=? WHERE id=?",
                         (abs_path, size, mtime_ns, ext, len(toks),
                          datetime.now().isoformat(timespec="seconds"), digest, file_id))
        else:
            c = conn.execute("INSERT INTO files(rel, abs_path, size, mtime_ns, ext, token_count, indexed_at, content_hash) VALUES(?,?,?,?,?,?,?,?)",
                             (rel, abs_path, size, mtime_ns, ext, len(toks),
                              datetime.now().isoformat(timespec="seconds"), digest))
            file_id = c.lastrowid
        batch.extend((term, file_id, count) for term, count in tf.items())
        total_tokens += len(toks)
        actions[action] += 1
        if len(batch) >= batch_size * 40:
            conn.executemany("INSERT INTO postings(term, file_id, tf) VALUES(?,?,?)", batch)
            batch.clear()
    if batch:
        conn.executemany("INSERT INTO postings(term, file_id, tf) VALUES(?,?,?)", batch)
    stale = sorted(set(existing) - seen)
    for rel in stale:
        row = conn.execute("SELECT id FROM files WHERE rel = ?", (rel,)).fetchone()
        if row:
            conn.execute("DELETE FROM postings WHERE file_id = ?", (row[0],))
            conn.execute("DELETE FROM files WHERE id = ?", (row[0],))
    actions["removed"] = len(stale)
    rebuild_terms(conn)
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('last_run', ?)",
                 (datetime.now().isoformat(timespec="seconds"),))
    conn.commit()
    return {
        "walk": stats,
        "actions": {k: actions.get(k, 0) for k in
                    ("added", "updated", "unchanged", "removed", "binary_or_unreadable")},
        "indexed_tokens": total_tokens,
        "files": conn.execute("SELECT COUNT(*) FROM files").fetchone()[0],
        "terms": conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0],
        "postings": conn.execute("SELECT COUNT(*) FROM postings").fetchone()[0],
    }


def integrity_check(conn):
    """对账：df == postings 分组计数、sum(tf) == 全库词项总数。"""
    bad_df = conn.execute("""
        SELECT COUNT(*) FROM terms t LEFT JOIN
        (SELECT term, COUNT(*) AS df FROM postings GROUP BY term) p
        ON t.term = p.term WHERE p.df IS NULL OR t.df != p.df
    """).fetchone()[0]
    sum_tf = conn.execute("SELECT COALESCE(SUM(tf), 0) FROM postings").fetchone()[0]
    return {"bad_df": bad_df, "sum_tf": sum_tf}
``` #### searcher.py

```python
# -*- coding: utf-8 -*-
"""两阶段检索：倒排交集粗筛 + TF-IDF 排序 + 原文精验 + 摘要片段。"""
import math
from collections import Counter

from . import tokenizer, walker


def candidate_ids(conn, keyword):
    """用关键词的分词结果在倒排表求候选文件集合（粗筛）。"""
    toks = tokenizer.tokenize(keyword)
    if not toks:
        return set()
    result = None
    for tok in toks:
        ids = {r[0] for r in conn.execute("SELECT file_id FROM postings WHERE term = ?", (tok,))}
        result = ids if result is None else (result & ids)
        if not result:
            break
    return result or set()


def search(conn, query, limit=10, verify=True):
    """多关键词 AND 检索；verify=False 演示跳过原文精验的假阳性。"""
    kws = tokenizer.query_keywords(query)
    if not kws:
        return {"hits": [], "candidates": 0, "false_positives": 0, "query": query}
    N = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    toks = set(t for kw in kws for t in tokenizer.tokenize(kw))
    score_map, sets = Counter(), []
    for tok in toks:
        postings = conn.execute("SELECT file_id, tf FROM postings WHERE term=?", (tok,)).fetchall()
        sets.append({fid for fid, _ in postings})
        idf = math.log((N + 1) / (len(postings) + 1)) + 1.0
        for fid, tf in postings:
            score_map[fid] += tf * idf
    candidates = set.intersection(*sets) if sets else set()
    path_map = {fid: (rel, abs_path) for fid, rel, abs_path in
                conn.execute("SELECT id, rel, abs_path FROM files")}
    rows = [{"file_id": fid, "rel": path_map[fid][0], "abs_path": path_map[fid][1],
             "score": score_map[fid]} for fid in candidates if fid in path_map]
    rows.sort(key=lambda r: (-r["score"], r["rel"]))
    hits, false_positives = [], 0
    for r in rows:
        text = tokenizer.read_text(r["abs_path"])
        norm = tokenizer.normalize(text) if text is not None else ""
        if verify and not all(kw in norm for kw in kws):
            false_positives += 1
            continue
        first = min((norm.find(kw) for kw in kws if kw in norm), default=-1)
        snippet = norm[max(0, first - 24): first + 56].replace("\n", " ") if first >= 0 else ""
        r["snippet"] = snippet
        hits.append(r)
        if len(hits) >= limit:
            break
    return {"hits": hits, "candidates": len(candidates),
            "false_positives": false_positives if verify else 0, "query": query}


def brute_force_lines(root, query, **walk_kwargs):
    """暴力逐行扫描，作为检索结果的对拍基准（返回相对路径 -> 命中行号列表）。"""
    kws = tokenizer.query_keywords(query)
    files, _ = walker.walk_files(root, **walk_kwargs)
    out = {}
    for rel, abs_path, *_ in files:
        text = tokenizer.read_text(abs_path)
        if text is None:
            continue
        norm = tokenizer.normalize(text)
        lines = [i + 1 for i, ln in enumerate(norm.splitlines()) if all(kw in ln for kw in kws)]
        if lines:
            out[rel] = lines
    return out
``` #### pipeline.py

```python
# -*- coding: utf-8 -*-
"""工程包入口：建索引 -> 检索 -> 输出对账报告。"""
import csv
import json
import os
import time
import tracemalloc

from . import indexer, searcher, tokenizer, walker


def safe_cell(value):
    """CSV 导出防公式注入。"""
    s = str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def write_report(out_dir, info, hits, query):
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, "search_hits.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "rel", "score", "snippet"])
        for i, h in enumerate(hits, 1):
            w.writerow([i, safe_cell(h["rel"]), "%.4f" % h["score"], safe_cell(h["snippet"])])
    summary = {"query": query, "index": info, "hits": [
        {"rel": h["rel"], "score": round(h["score"], 4), "snippet": h["snippet"]} for h in hits]}
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return csv_path


def run_pipeline(root, db_path, out_dir, query="珍珠奶茶 会员折扣", max_size=4096):
    conn = indexer.open_db(db_path)
    try:
        info = indexer.index_directory(conn, root, max_size=max_size)
        res = searcher.search(conn, query)
        csv_path = write_report(out_dir, info, res["hits"], query)
        return {"index": info, "search": res, "csv": csv_path,
                "integrity": indexer.integrity_check(conn)}
    finally:
        conn.close()


def measure_search_memory(conn, root, query, max_size=4096):
    """分开测内存与耗时：tracemalloc 只用于内存峰值。"""
    tracemalloc.start()
    r1 = searcher.search(conn, query)
    _, peak_index = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    t0 = time.perf_counter()
    r2 = searcher.brute_force_lines(root, query, max_size=max_size)
    dt_brute = time.perf_counter() - t0
    t0 = time.perf_counter()
    r3 = searcher.search(conn, query)
    dt_index = time.perf_counter() - t0
    return {"peak_index_bytes": peak_index, "dt_index": dt_index,
            "dt_brute": dt_brute, "files": r1["hits"], "brute": r2,
            "recheck": r3["hits"]}
``` #### demo_data.py

```python
# -*- coding: utf-8 -*-
"""确定性演示沙箱：连锁茶饮总部知识库 + 剪枝诱饵 + 编码/二进制/超大边界。"""
import os

BASE_MTIME_NS = 1767000000000000000

DOCS = {
    "饮品配方/珍珠奶茶.md": "珍珠奶茶配方：黑糖珍珠 80 克，鲜奶 250 毫升，茶汤 150 毫升。煮珍珠需小火 25 分钟，会员折扣不适用于加料。\n",
    "饮品配方/冰美式.md": "冰美式配方：浓缩咖啡 36 毫升，冰水 180 毫升，冰块 120 克。出杯温度控制在 4 摄氏度，门店巡检时核对萃取时间。\n",
    "饮品配方/芋泥波波.md": "芋泥波波配方：芋泥 90 克，鲜奶 220 毫升，波波 60 克。冷链配送到店后需冷藏保存，开封后 24 小时内使用。\n",
    "饮品配方/抹茶拿铁.md": "抹茶拿铁配方：抹茶粉 4 克，温水 40 毫升，鲜奶 220 毫升。禁止使用沸腾水冲调抹茶，避免发苦。\n",
    "门店运营/会员折扣规则.md": "会员折扣规则：银卡九折，金卡八五折，黑卡八折。第二杯半价活动与会员折扣不可叠加，收银系统按较高优惠自动选择。\n",
    "门店运营/早班巡检清单.md": "早班门店巡检清单：检查冰箱温度、咖啡机压力、珍珠锅清洁、价目牌与会员折扣海报是否一致。\n",
    "门店运营/晚班闭店流程.md": "晚班闭店流程：清点当日营收、冷链配送签收单、设备断电、垃圾清运并上传门店巡检照片。\n",
    "门店运营/设备维护记录.md": "设备维护记录：制冰机每两周除垢，咖啡机每日反冲洗，封口机每周检查温控。异常工单同步总部冷链配送群。\n",
    "物流通知/冷链配送周报.md": "冷链配送周报：本周 42 家门店准点率 97.6%，华东仓调拨 18 车次，鲜奶到店温度全部低于 6 摄氏度。\n",
    "物流通知/包材补货单.md": "包材补货单：珍珠奶茶杯 3000 只、冰美式杯 2000 只、吸管 5000 支，请门店在周五前确认收货。\n",
    "物流通知/华东仓调拨.md": "华东仓调拨：因冬季新品上市，向 12 家门店追加芋泥与波波库存，冷链配送车辆编号 A03。\n",
    "活动方案/第二杯半价.md": "第二杯半价活动：每周三 14 点至 17 点，珍珠奶茶与抹茶拿铁参与，会员折扣仍按原规则独立结算。\n",
    "活动方案/会员日.md": "会员日方案：每月 18 日黑卡会员双倍积分，会员折扣叠加赠品券，冰美式不参与第二杯半价。\n",
    "活动方案/冬季新品.md": "冬季新品：热芋泥波波与热珍珠奶茶上线，配合冷链配送调整鲜奶到店频次，门店巡检需核查保温桶。\n",
    "培训/新员工入职.md": "新员工入职培训：先学收银防错与会员折扣口径，再学珍珠奶茶与冰美式的标准配方和出杯顺序。\n",
    "培训/收银防错.md": "收银防错要点：核对杯型、加料与会员折扣，第二杯半价需两杯同品类，勿把冰美式误选成热美式。\n",
    "培训/客诉处理.md": "客诉处理：饮品温度不足或珍珠偏硬时先致歉重做，记录门店巡检编号并反馈冷链配送批次。\n",
    "公告/门店公告_01.md": "门店公告 01：下周起珍珠奶茶加料收费标准调整，会员折扣规则不变。\n",
    "公告/门店公告_02.md": "门店公告 02：华东仓冷链配送到达时间提前 30 分钟，请早班做好签收。\n",
    "公告/门店公告_03.md": "门店公告 03：冰美式萃取头更换完成，门店巡检请复核浓度。\n",
    "公告/门店公告_04.md": "门店公告 04：第二杯半价活动延长两周，会员折扣不可叠加。\n",
    "公告/门店公告_05.md": "门店公告 05：芋泥波波原料批次切换，冷链配送单随货附上检验报告。\n",
    "公告/门店公告_06.md": "门店公告 06：会员日积分系统升级，黑卡会员折扣额度不变。\n",
    "公告/门店公告_07.md": "门店公告 07：抹茶拿铁配方微调，门店巡检核对抹茶粉称量。\n",
    "公告/门店公告_08.md": "门店公告 08：冬季新品热饮上市，珍珠奶茶与芋泥波波备货翻倍。\n",
}

DECOYS = {
    ".git/config": "[core]\nrepositoryformatversion = 0\n",
    ".git/HEAD": "ref: refs/heads/main\n",
    ".git/notes.md": "GIT 内部笔记：珍珠奶茶与会员折扣配置存于版本库，禁止对外索引。\n",
    "node_modules/pkg/index.js": "module.exports = { name: 'decoy' };\n",
    "node_modules/pkg/README.md": "依赖包说明：冷链配送依赖示例，非总部知识库文档。\n",
    "__pycache__/module.pyc": "bytecode decoy\n",
    "assets/logo.bin": "BINARY\x00\x01\x02珍珠奶茶",
}

SPECIAL = {
    "bom_note.txt": ("\ufeff" + "珍珠奶茶 BOM 编码测试，会员折扣生效。\n", "utf-8"),
    "gbk_note.txt": ("冰美式 GBK 编码测试，冷链配送正常。\n", "gbk"),
    "empty.txt": ("", "utf-8"),
}


def build_demo(root, max_size=4096):
    """幂等重建演示沙箱；返回实际文件数。"""
    os.makedirs(root, exist_ok=True)
    base_ns = BASE_MTIME_NS
    idx = 0
    for rel, content in DOCS.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.utime(p, ns=(base_ns + idx * 10 ** 9, base_ns + idx * 10 ** 9))
        idx += 1
    for rel, content in DECOYS.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(content.encode("utf-8", errors="replace"))
        os.utime(p, ns=(base_ns + idx * 10 ** 9, base_ns + idx * 10 ** 9))
        idx += 1
    for rel, (content, enc) in SPECIAL.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding=enc, newline="\n") as f:
            f.write(content)
        os.utime(p, ns=(base_ns + idx * 10 ** 9, base_ns + idx * 10 ** 9))
        idx += 1
    big = os.path.join(root, "oversize.log")
    with open(big, "wb") as f:
        f.write(b"x" * (max_size + 10))
    os.utime(big, ns=(base_ns + idx * 10 ** 9, base_ns + idx * 10 ** 9))
    idx += 1
    return len(DOCS) + len(DECOYS) + len(SPECIAL) + 1
``` #### main.py

```python
# -*- coding: utf-8 -*-
"""命令行入口：python -m file_index_tool <root> <db_path> <query>"""
import json
import sys

from . import pipeline


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root, db_path, query = argv[0], argv[1], argv[2]
    out_dir = argv[3] if len(argv) > 3 else "."
    res = pipeline.run_pipeline(root, db_path, out_dir, query)
    print(json.dumps({"index": res["index"], "hits": res["search"]["hits"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
``` #### test_file_index_tool.py

```python
# -*- coding: utf-8 -*-
"""第56课工程包 unittest：10 个集成用例，覆盖分词/遍历/增量/检索/对账/跨实现交叉核对。"""
import os
import shutil
import sqlite3
import tempfile
import unittest

from . import demo_data, indexer, pipeline, searcher, tokenizer, walker

BASE = "E:/WorkBuddy AI/spaces/2026_12_09_08-19-29"
MAIN_OUT = BASE + "/算法/综合实战/文档/第56课_本地索引输出"
MAIN_SANDBOX = BASE + "/算法/综合实战/项目/第56课_演示数据"


class TestFileIndexTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="lesson56_test_")
        cls.root = os.path.join(cls.tmp, "docs")
        demo_data.build_demo(cls.root)
        cls.db = os.path.join(cls.tmp, "idx.sqlite3")
        cls.conn = indexer.open_db(cls.db)
        cls.info = indexer.index_directory(cls.conn, cls.root, use_hash=True, max_size=4096)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_tokenizer_ascii_and_cjk_bigram(self):
        toks = tokenizer.tokenize("珍珠奶茶 Vip9527 冰美式")
        self.assertIn("珍珠", toks)
        self.assertIn("珠奶", toks)
        self.assertIn("奶茶", toks)
        self.assertIn("vip9527", toks)
        self.assertIn("冰美", toks)
        self.assertEqual(tokenizer.tokenize("茶"), ["茶"])

    def test_02_query_keywords_and_normalize(self):
        self.assertEqual(tokenizer.query_keywords("  珍珠奶茶  VIP9527  "), ["珍珠奶茶", "vip9527"])
        self.assertEqual(tokenizer.normalize("ABC"), "abc")
        self.assertEqual(tokenizer.query_keywords("   "), [])

    def test_03_read_text_encodings_and_binary(self):
        self.assertTrue(tokenizer.read_text(os.path.join(self.root, "bom_note.txt")).startswith("珍珠奶茶"))
        self.assertTrue(tokenizer.read_text(os.path.join(self.root, "gbk_note.txt")).startswith("冰美式"))
        self.assertEqual(tokenizer.read_text(os.path.join(self.root, "empty.txt")), "")
        self.assertIsNone(tokenizer.read_text(os.path.join(self.root, "assets", "logo.bin")))

    def test_04_walk_funnel_and_pruning(self):
        files, stats = walker.walk_files(self.root)
        self.assertEqual(stats["pruned_dirs"], 3)
        self.assertEqual(stats["candidates"], stats["included"] + stats["skipped_ext"]
                         + stats["skipped_size"] + stats["skipped_link"] + stats["read_errors"])
        self.assertFalse(any(".git/" in r for r, *_ in files))
        # 工程包 walker 固定原地切片；剪枝失效由主教学脚本隔离实测

    def test_05_first_build_counts_and_integrity(self):
        self.assertEqual(self.info["actions"]["added"], 28)
        self.assertEqual(self.info["files"], 28)
        self.assertEqual(indexer.integrity_check(self.conn)["bad_df"], 0)
        self.assertEqual(self.info["terms"], self.conn.execute("SELECT COUNT(*) FROM terms").fetchone()[0])

    def test_06_incremental_unchanged(self):
        info = indexer.index_directory(self.conn, self.root, use_hash=True, max_size=4096)
        self.assertEqual(info["actions"]["unchanged"], 28)
        self.assertEqual(info["actions"]["added"], 0)
        self.assertEqual(info["actions"]["updated"], 0)

    def test_07_incremental_update_add_remove(self):
        # 在临时副本上操作，不污染 setUpClass 的共享库
        tmp2 = tempfile.mkdtemp(prefix="lesson56_inc_")
        try:
            root2 = os.path.join(tmp2, "docs")
            demo_data.build_demo(root2)
            db2 = os.path.join(tmp2, "i.sqlite3")
            c = indexer.open_db(db2)
            indexer.index_directory(c, root2, use_hash=True, max_size=4096)
            mod = os.path.join(root2, "饮品配方", "珍珠奶茶.md")
            with open(mod, "w", encoding="utf-8", newline="\n") as f:
                f.write("珍珠奶茶配方更新：新增燕麦奶版本，会员折扣仍适用。\n")
            os.utime(mod, ns=(demo_data.BASE_MTIME_NS + 999 * 10 ** 9,) * 2)
            with open(os.path.join(root2, "公告", "门店公告_09.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write("门店公告 09：新增 vip9527 内部核对码。\n")
            os.remove(os.path.join(root2, "公告", "门店公告_08.md"))
            info = indexer.index_directory(c, root2, use_hash=True, max_size=4096)
            self.assertEqual((info["actions"]["updated"], info["actions"]["added"], info["actions"]["removed"]), (1, 1, 1))
            self.assertEqual(indexer.integrity_check(c)["bad_df"], 0)
            self.assertEqual(searcher.search(c, "燕麦奶")["hits"][0]["rel"], "饮品配方/珍珠奶茶.md")
            self.assertFalse(any(h["rel"] == "公告/门店公告_08.md" for h in searcher.search(c, "备货翻倍")["hits"]))
            c.close()
        finally:
            shutil.rmtree(tmp2, ignore_errors=True)

    def test_08_two_stage_search_vs_brute_force(self):
        for q in ("珍珠奶茶 会员折扣", "冷链配送", "vip9527"):
            res = searcher.search(self.conn, q, limit=100000)
            bf = searcher.brute_force_lines(self.root, q, max_size=4096)
            self.assertEqual(set(h["rel"] for h in res["hits"]), set(bf), q)
            self.assertGreaterEqual(res["false_positives"], 0)

    def test_09_ranking_and_snippet(self):
        res = searcher.search(self.conn, "珍珠奶茶 会员折扣")
        self.assertEqual(res["hits"][0]["rel"], "饮品配方/珍珠奶茶.md")
        self.assertGreater(res["hits"][0]["score"], res["hits"][1]["score"])
        self.assertTrue(res["hits"][0]["snippet"])

    def test_10_cross_check_with_main_and_idempotent_export(self):
        out = os.path.join(self.tmp, "out")
        res1 = pipeline.run_pipeline(self.root, self.db, out, "珍珠奶茶 会员折扣")
        with open(os.path.join(out, "search_hits.csv"), "rb") as f:
            c1 = f.read()
        res2 = pipeline.run_pipeline(self.root, self.db, out, "珍珠奶茶 会员折扣")
        with open(os.path.join(out, "search_hits.csv"), "rb") as f:
            c2 = f.read()
        self.assertEqual(c1, c2, "重复运行必须字节级幂等")
        self.assertEqual(res1["integrity"]["bad_df"], 0)
        # 与自包含主脚本落盘结果交叉核对
        main_csv = os.path.join(MAIN_OUT, "search_hits.csv")
        if os.path.exists(main_csv):
            with open(main_csv, encoding="utf-8-sig", newline="") as f:
                main_rels = [r[1] for r in list(__import__("csv").reader(f))[1:]]
            self.assertEqual(main_rels, [h["rel"] for h in res1["search"]["hits"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

## 六、逐段代码解析

1. **段 1（沙箱 + 漏斗）**：`build_demo` 用固定 `BASE_MTIME_NS` 逐文件 `os.utime`，保证跨机器复现；`walk_files` 统计八个计数字段并 `assert` 漏斗守恒，`pruned_dirs == 3` 证明三个诱饵目录确实被剪掉。
2. **段 2（建索引）**：`init_db` 建四表；`index_directory` 用 `existing` 字典缓存 `(size, mtime_ns, content_hash)`，命中则 `unchanged`；`executemany` 批量写 `postings`；`rebuild_terms` 由 `postings` 反推 `df`；`integrity_check` 校验 `bad_df == 0`。
3. **段 3（检索与对拍）**：`tokenize` 决定候选词项，`search` 按词项批量取倒排并累加 TF-IDF，`all(kw in norm)` 保证原文精验；`brute_force_lines` 逐行读取作为独立基准，4 组查询命中集合全等。
4. **段 4（性能）**：先在小样本上分别测低频/高频，再生成 600 篇合成语料放大差距；计时与 `tracemalloc` 分开跑；`batch_size` 对照如实报告「小样本无明显差异」。
5. **段 5（增量与边界）**：修改 `珍珠奶茶.md` 并推进时间戳、新增 `门店公告_09.md`、删除 `门店公告_08.md`，一次增量得到 `updated=1 / added=1 / removed=1 / unchanged=26`；随后恢复沙箱并开启内容指纹基线。
6. **段 6（三错误）**：三错分别用独立临时库或独立 `walk_files(prune_inplace=False)` 隔离触发，不污染主索引库；正解均用 `assert` 验证。

## 七、本地文件索引复杂度分析

| 操作 | 时间复杂度 | 空间复杂度 | 说明 |
|---|---|---|---|
| 目录扫描 `walk_files` | `O(F + D)` | `O(F)` | F 为候选文件数，D 为目录数；跳符号链接避免环 |
| 单文件分词 | `O(L)` | `O(L)` | L 为文本长度；bigram 数量与中文串长线性 |
| 首次全量建索引 | `O(ΣL)` | `O(T)` | T 为去重词项数；`executemany` 降 SQL 往返常数 |
| 增量建索引（快筛） | `O(F + ΣL_changed)` | `O(T)` | 仅读未变文件的元数据，不读全文 |
| 增量建索引（指纹） | `O(F + ΣL_all)` | `O(T)` | 读全部文件算指纹换绝对准确，读盘省不掉 |
| 倒排粗筛 + TF-IDF | `O(Σ P_t)` | `O(Σ P_t)` | P_t 为词项 t 的倒排长度；高频词 P_t 大故优势收窄 |
| 原文精验与摘要 | `O(C × L_file)` | `O(L_file)` | C 为候选文件数；逐篇读原文，是高频查询的主要成本 |
| 暴力逐行扫描 | `O(F × L_file)` | `O(L_file)` | 每次全量读盘，与索引库规模无关 |

## 八、实际运行结果

完整逐字输出由程序自动生成；末行 `ALL_ASSERTIONS_PASSED`。工程包 `unittest` 10 个用例全部 `OK`（`Ran 10 tests ... OK`）。

```text
=== 段1：目录扫描与守恒漏斗 ===
沙箱创建文件数: 36 | 符号链接: created
扫描漏斗: {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}
守恒校验: 候选 31 = 纳入 28 + 扩展名跳过 1 + 超大跳过 1 + 链接跳过 1 + 读取失败 0
纳入文件前 5 个: ['bom_note.txt', 'empty.txt', 'gbk_note.txt', '公告/门店公告_01.md', '公告/门店公告_02.md']

=== 段2：SQLite 倒排索引与增量更新 ===
首次建索引: {'walk': {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}, 'actions': {'added': 28, 'updated': 0, 'unchanged': 0, 'removed': 0, 'binary_or_unreadable': 0}, 'files': 28, 'terms': 484, 'postings': 750} | 耗时 0.023416 秒
二次增量: {'walk': {'scanned_dirs': 8, 'pruned_dirs': 3, 'candidates': 31, 'included': 28, 'skipped_size': 1, 'skipped_link': 1, 'skipped_ext': 1, 'read_errors': 0}, 'actions': {'added': 0, 'updated': 0, 'unchanged': 28, 'removed': 0, 'binary_or_unreadable': 0}, 'files': 28, 'terms': 484, 'postings': 750} | 耗时 0.006651 秒
索引对账: {'bad_df': 0, 'sum_tf': 775}
高频词项 Top8: [('门店', 16), ('会员', 11), ('员折', 11), ('折扣', 11), ('冷链', 10), ('珍珠', 10), ('配送', 10), ('链配', 10)]

=== 段3：两阶段检索与暴力对拍 ===
查询「珍珠奶茶 会员折扣」候选 5 -> 命中 5 篇，暴力对拍 5 篇一致 True，精验滤除假阳性 0
  饮品配方/珍珠奶茶.md                 score=15.8955 | 珍珠奶茶配方：黑糖珍珠 80 克，鲜奶 250 毫升，茶汤 150 毫升。煮珍珠需小火 25 分
  bom_note.txt                 score=11.9567 | 珍珠奶茶 bom 编码测试，会员折扣生效。 
  公告/门店公告_01.md                score=11.9567 | 门店公告 01：下周起珍珠奶茶加料收费标准调整，会员折扣规则不变。 
  培训/新员工入职.md                  score=11.9567 | 新员工入职培训：先学收银防错与会员折扣口径，再学珍珠奶茶与冰美式的标准配方和出杯顺序。 
查询「冷链配送」候选 10 -> 命中 10 篇，暴力对拍 10 篇一致 True，精验滤除假阳性 0
查询「vip9527」候选 0 -> 命中 0 篇，暴力对拍 0 篇一致 True，精验滤除假阳性 0
查询「珍珠 奶盖」候选 0 -> 命中 0 篇，暴力对拍 0 篇一致 True，精验滤除假阳性 0
导出: search_hits.csv 722 B

=== 段4：性能实测 ===
「vip9527」命中 0 | 索引 0.000126 秒 vs 暴力 0.003862 秒 | 加速 30.6 倍
「珍珠奶茶 会员折扣」命中 5 | 索引 0.000608 秒 vs 暴力 0.004495 秒 | 加速 7.4 倍
倒排写入 batch_size=8: 0.011480 秒 vs 逐条 executemany: 0.011556 秒
内存峰值: 索引检索 27145 B vs 暴力全读 27982 B | 省 1.0 倍
规模 600 篇「bench0599」命中 1 | 索引 0.000886 秒 vs 暴力 0.078587 秒 | 加速 88.7 倍
规模 600 篇「珍珠奶茶 会员折扣」命中 600 | 索引 0.053230 秒 vs 暴力 0.078565 秒 | 加速 1.5 倍
规模 600 篇内存峰值: 索引 124364 B vs 暴力全读 204146 B | 省 1.6 倍

=== 段5：增量变更与边界 ===
变更后增量: {'added': 1, 'updated': 1, 'unchanged': 26, 'removed': 1, 'binary_or_unreadable': 0} | 文件总数: 28
删除文件已清倒排: True
编码边界: bom_note.txt -> '珍珠奶茶 BOM 编码测试，会员折扣'
编码边界: gbk_note.txt -> '冰美式 GBK 编码测试，冷链配送正'
二进制边界: assets/logo.bin -> None
空文件边界: empty.txt -> ''

=== 段6：三错误隔离实测 ===
错误1 崩溃: sqlite3.IntegrityError: UNIQUE constraint failed: postings.term, postings.file_id
正解1: 先 DELETE 旧倒排再写新倒排，重建通过，bad_df = 0
错误2 静默: dirnames 重新赋值 -> 纳入 30 篇（剪掉 3 目录失效，.git/notes.md 被扫入）
正解2: dirnames[:] 原地切片 -> 纳入 28 篇，无 .git 文件
错误3 静默: 同大小同 mtime 改写 -> unchanged=28，新词「燕麦奶」命中 0 篇（漏检）；旧词靠原文精验未误报=True
正解3: (size, mtime_ns, BLAKE2b) 三判据 -> updated=1，新词命中 1 篇，索引与原文一致=True

ALL_ASSERTIONS_PASSED
```

## 九、本地文件索引实际应用场景

- **企业知识库 / 内网文档搜索**：配方、SOP、公告、合同、工单本地检索，不把敏感文档上传第三方搜索服务。
- **代码仓库辅助定位**：按函数/配置项/lint 规则建本地索引，配合剪枝跳过 `.git`、`node_modules`、`.venv`。
- **日志与工单归档检索**：按日期分库增量建索引，配合第 52 课日志正则与第 51 课文件批量处理。
- **离线合规审计**：用 `BLAKE2b` 指纹发现「大小与时间未变但内容被改」的隐蔽替换，与第 53 课查重工具互补。
- **桌面文件快速查找**：低内存、零依赖、可随程序分发，适合无外网环境。

## 十、常见错误与解决方法

| 常见错误 | 后果 | 正确做法 |
|---|---|---|
| `dirs = keep` 重新赋值 | 剪枝静默失效，扫进 `.git`/依赖包 | `dirs[:] = keep` 原地切片 |
| 更新前不删旧 `postings` | `UNIQUE constraint failed` 崩溃 | 先 `DELETE FROM postings WHERE file_id = ?` |
| 只按 `mtime_ns` 判变更 | 同大小同时间戳改写漏更新 | `(size, mtime_ns, BLAKE2b)` 三判据 |
| 删除文件不清倒排 | `terms.df` 虚高、搜索命中幽灵文件 | 删除 `files` 行前先删其 `postings` |
| 逐候选文件查库算 TF-IDF | SQL 往返随候选数线性膨胀 | 按词项一次取回倒排，Python 内累加 |
| 只做倒排交集不做原文精验 | 跨位置 bigram 组合产生假阳性 | 读回原文 `all(kw in norm)` 精验 |
| 不跳符号链接 | 目录软链成环或越界索引外部目录 | `os.walk(..., followlinks=False)` + `os.path.islink` |
| 默认 UTF-8 硬读 GBK/BOM | `UnicodeDecodeError` 或首列带 BOM | `utf-8-sig` → `gbk` 回退，失败进隔离桶 |
| 二进制含 `NUL` 直接分词 | 垃圾词项污染倒排 | `b"\x00" in raw` 判二进制跳过 |
| CSV 不防公式注入 | Excel 打开执行 `=HYPERLINK(...)` | `safe_cell` 前置单引号 + `utf-8-sig` |

**开发自踩坑（已入错题库）**：① `Counter` 转普通 `dict` 后零值键消失，导致 `stats["read_errors"]` 与 `actions["added"]` 报 `KeyError`，修法为显式补齐全部键；② 诱饵目录里最初只放 `.git/config` 等无扩展名文件，被扩展名过滤挡住，掩盖了剪枝失效，补入 `.git/notes.md` 等 `.md` 诱饵后才真实暴露；③ 600 篇规模对拍时 `search` 默认 `limit=10` 导致集合不等，改为 `limit=100000` 后对拍成立；④ 工程包 `walker.DEFAULT_MAX_SIZE` 与主脚本 `MAX_SIZE=4096` 不一致导致 29 vs 28，统一测试口径为 `max_size=4096`。

## 十一、本课重点回顾

1. 索引的本质是**把计算从查询时搬到写入时**：持久化倒排换查询速度，增量更新维护新鲜度。
2. 安全遍历靠 `dirs[:] = keep` + `followlinks=False` + 漏斗守恒断言，三者缺一不可。
3. 中文 bigram 让无空格文本也能建倒排，但**候选≠命中**，必须原文精验。
4. 增量判据三档：快筛 `(size, mtime_ns)`、精确 `BLAKE2b`、更新时先删旧倒排。
5. 性能要看词频：低频词快约 88.7 倍，高频词只快约 1.5 倍；内存与耗时必须分开测。

## 十二、课后练习

1. **手算分词**：写出 `会员日方案：黑卡八折` 的 bigram 词项序列（去标点、连续汉字串切重叠二字词），并说明为什么 `会员折扣` 的候选集可能比真实命中多。
2. **手算漏斗**：演示沙箱 36 个创建文件，剪掉 3 个目录共 5 个诱饵文件，再加 1 个符号链接、1 个二进制、1 个超大文件，推导出 `candidates / included / skipped_ext / skipped_size / skipped_link`。
3. **改错**：把 `walk_files` 中 `dirs[:] = keep` 改成 `dirs = keep`，预测会多纳入哪两个文件；把 `index_directory` 的 `DELETE FROM postings` 注释掉，预测触发什么异常。
4. **扩展实现**：为 `files` 表增加 `sha256` 列，把默认快筛改成「`size` 变化时必算指纹、未变时跳过」，并论证它与全量 `BLAKE2b` 在准确性与读盘成本上的取舍。
5. **自测判断**（答案见下方折叠块）：① 高频词为什么加速比会掉到 1.5 倍？② 原文精验能否补救索引漏更新？③ 为什么 `terms.df` 要由 `postings` 反推而不是手动加减？

<details>
1. 词项含 `会员/员日/日方/方案/黑卡/卡八/八折`（纯汉字串按重叠二字词）；`会员折扣` 的候选是「含全部 bigram 的文件」，若这些 bigram 分散在不同位置，倒排交集仍给出候选，必须原文精验才能排除假阳性。
2. 漏斗：`36 - 5（剪枝目录内诱饵） = 31 candidates`；`31 = 28 included + 1 skipped_ext（assets/logo.bin）+ 1 skipped_size（oversize.log）+ 1 skipped_link（shortcut_珍珠奶茶.md）+ 0 read_errors`。3. 剪枝失效多纳入 `.git/notes.md` 与 `node_modules/pkg/README.md`（30 篇）；漏删旧倒排抛 `sqlite3.IntegrityError: UNIQUE constraint failed: postings.term, postings.file_id`。
4. 高频词的倒排表长、候选集大，按词项取回与逐篇原文精验的开销接近暴力全读；只有高频泛词命中极多、摘要与精验成为瓶颈，故加速比收窄到约 1.5 倍，与第 53 课规律一致。
5. 原文精验只能挡住「旧词误报」，挡不住「新词漏检」：索引没写入新词时，候选集根本不含该文件，精验无从补救，必须靠内容指纹或 mtime 纠正。
6. 手动加减 `df` 在「更新文件、删文件、写入失败回滚」等分支极易漂移；由 `postings` 分组计数重建 `terms` 是单一事实来源，`integrity_check` 才能永远保证 `bad_df = 0`。
</details>


## 参考资料与实测口径

- Python 官方文档 `os.walk` 与目录遍历：https://docs.python.org/3/library/os.html#os.walk （原地修改 `dirnames` 才能剪枝，`followlinks=False` 不跟随符号链接）。
- Python 官方文档 `sqlite3` 与 `hashlib`：https://docs.python.org/3/library/sqlite3.html 、https://docs.python.org/3/library/hashlib.html （`executemany` 批写与 BLAKE2b 稳定摘要）。
- 本文全部耗时、内存峰值与命中数均为 2026-12-31 在 Python 3.13.14 上对确定性演示沙箱（28 篇纳入文档 + 600 篇合成语料）的实测结果；单次运行存在常数波动，文中倍数仅供同机同口径参考。

## 常见问题 FAQ

**Q1：本地文件索引和每次直接 grep 全文有什么区别？**
A：索引把分词与词频预先生写成 SQLite 倒排表，查询时只扫相关词项并回原文精验；暴力 grep 每次重读全部文件，600 篇低频词实测索引快约 88.7 倍，但高频词优势会收窄到约 1.5 倍。

**Q2：为什么中文要用重叠二字词 bigram 而不是按空格分词？**
A：中文句内没有空格，按空白切会把整段当成一个巨大词项；重叠 bigram 步长 1 能让「珍珠奶茶」生成「珍珠/珠奶/奶茶」，兼顾召回与词项粒度，再用原文精验排除词片段分散造成的假阳性。

**Q3：文件大小和修改时间都没变，为什么索引还是可能过期？**
A：同字节数改写并把时间戳还原时，两个代理信号同时失效，增量快筛会误判 unchanged 导致新词漏检；叠加 BLAKE2b 内容指纹构成三判据后，实测可精准捕获 updated 1，代价是每次增量需读全部候选文件。

**Q4：更新已索引文件时为什么必须先删除旧倒排？**
A：postings 表以词项与文件编号为复合主键，内容是替换而非追加；若只写新倒排，同一主键重复插入会抛 sqlite3.IntegrityError 并中断整批更新，先按文件编号删除旧记录再写新记录即可保持对账一致。

## 十三、下一课预告

**第 57 课｜多线程批量任务处理**：把本课「本地索引 + 多目录扫描」升级为并发批量任务——用 `ThreadPoolExecutor` 并行扫描与建索引、用锁保护共享索引库写入、区分 I/O 密集与 CPU 密集（回看第 46 课 GIL），并给批量任务加进度、异常隔离与断点续跑。
