---
title: "多线程批量任务处理：线程池、锁与断点续跑｜第57课"
url: "/python-algorithm/57/"
slug: "57"
date: 2026-12-31T13:16:00+08:00
description: "第五阶段第7课Python多线程批量任务处理实战：ThreadPoolExecutor并行I/O、as_completed异常隔离、threading.Lock与SQLite并发写、GIL边界、BLAKE2b指纹断点续跑与实测加速比。"
categories:
  - Python算法
tags:
  - 多线程批量任务处理
  - ThreadPoolExecutor
  - 线程锁
  - 断点续跑
  - 综合实战
lesson: 57
seo:
  images:
    - "/images/lessons/python-algorithm/57-01.webp"
---

![第57课 多线程批量任务处理工具 概念图解（1/6）](/images/lessons/python-algorithm/57-01.webp)

多线程批量任务处理 是把大批独立工作拆成任务单元交给线程池并行执行，并用锁保护共享状态、失败桶隔离坏任务、编号与指纹配合断点续跑的工程方法。

> **本课定位**：第五阶段 · 综合实战项目第 7 课（总第 57 课）。前置已学：第 07 课列表与字典、第 09—11 课文件/异常/模块、第 10 课异常兜底、第 21 课哈希表去重、第 46 课并发与多线程（线程/GIL/锁入门）、第 48 课流式与幂等、第 50 课项目交付六环、第 51 课 `os.walk` 剪枝、第 52 课漏斗守恒、第 53 课 BLAKE2b 稳定指纹、第 54 课安全导出与 `Decimal`、第 55 课对账闭环、第 56 课 SQLite 增量倒排。本课全程只用 **Python 标准库**（`concurrent.futures` / `threading` / `sqlite3` / `hashlib` / `csv` / `time` / `decimal` / `unittest`），把第 56 课的单线程本地扫描升级为可并行、可隔离、可续跑的批量任务处理工具，不安装第三方库，扫描阶段不改动演示沙箱中的原始订单文件。
> **项目位置**：主教学脚本与 batch_workers 多模块工程包（本页底部下载卡片可下载）；运行自动生成 SQLite 状态库、结果 CSV 与实测输出。

---

## 一、多线程批量任务处理学习目标

学完本课，你应该能做到（当前掌握状态记为「已学习、待独立练习验证」，不因读完课程自动标记为已掌握）：

1. 说清「多线程批量任务处理」解决什么问题：把独立的 I/O 等待重叠起来，用 `ThreadPoolExecutor` 让 29 个订单文件的处理从串行 0.5945 秒降到 8 线程 0.0833 秒（约 **7.13 倍**），并能解释为什么线程数不是越多越好。
2. 用 `as_completed` + 每个 `Future` 单独 `try/except` 做**异常隔离**，让 3 个损坏任务进失败桶而不拖垮其余 29 个，并用漏斗守恒式 `提交 = 成功 + 失败` 对账；能说明 `executor.map` 为什么不隔离异常。
3. 解释竞态「读-改-写」丢更新：无锁时 87 次自增只剩 12 次（丢 75），用 `threading.Lock` 后精确 87 次；并说清 SQLite 连接默认 `check_same_thread=True` 跨线程报错的成因与 `check_same_thread=False` + 写锁的配对用法。
4. 区分 **I/O 密集**与 **CPU 密集**：I/O 等待会释放 GIL，线程能提速；纯 Python 计算（试除判素数）受 GIL 限制，串行 0.0553 秒 vs 4 线程 0.0565 秒（加速 0.98 倍），不能靠多线程提速。
5. 实现**断点续跑**：SQLite `done` 表记录 `task_id` + `BLAKE2b` 指纹 + 状态，二次运行只补 3 个修复后的失败任务并跳过 29 个已完成；全完成三次运行 `processed=0`；文件内容改写时指纹变化触发 `updated=1`，新词「燕麦奶」被重新索引。
6. 处理真实工程边界：编码回退 `utf-8-sig`→`gbk`、二进制 `NUL` 剔除、CSV `utf-8-sig` + `newline=""` + `safe_cell` 防公式注入、两轮导出字节级幂等，并通过工程包 `unittest` 10 个用例。

## 二、多线程批量任务处理知识地图

![第57课 多线程批量任务处理工具 概念图解（2/6）](/images/lessons/python-algorithm/57-02.webp)



| 模块 | 解决什么问题 | 核心工具与函数 | 一句话记忆 |
|---|---|---|---|
| 沙箱与任务 `demo_data.py` / `tasks.py` | 任务切分粒度、确定性复现、损坏文件识别 | `BLAKE2b(digest_size=8)`、`utf-8-sig`→`gbk`、`FAIL_ME` 校验 | 一文件一任务，指纹当身份证 |
| 并发执行 `pool.py` | 单线程干等、坏任务炸掉整批 | `ThreadPoolExecutor`、`as_completed`、`Future.result`、`map` 对照 | 池子管线程，`as_completed` 管异常 |
| 锁与共享状态 `pool.py` / `state.py` | 共享计数器丢更新、跨线程写 SQLite 报错 | `threading.Lock`、`check_same_thread=False`、短临界区 `commit` | 计算在锁外，写库在锁内 |
| 断点续跑 `state.py` | 中途失败后全量重来、内容改了却跳过 | SQLite `done` 表、`task_id` + `BLAKE2b` 双判据、`INSERT OR REPLACE` | 只认编号会漏改，加上指纹才新鲜 |
| 导出与对账 `report.py` / `pipeline.py` | 重复运行翻倍、Excel 公式注入、两实现口径漂移 | `safe_cell`、`utf-8-sig`、CSV 字节幂等、与串行金额对账 | 同样输入跑两遍，输出字节一模一样 |
| 集成测试 `test_batch_workers.py` | 并发时序偶发回归、锁与续跑被改坏 | `unittest` 10 用例、主脚本/工程包 CSV 交叉核对 | 10 个用例守住沙箱/并发/锁/断点/幂等 |

## 三、多线程批量任务处理的生活化引入与需求

### 生活化场景：总部月末对账从「一个窗口排队」到「多窗口并行」

连锁茶饮总部每月要核对 8 家门店、每家 4 张订单底单。旧办法是**一名店员逐个窗口跑**：走到门店（相当于磁盘 I/O 等待）、等店员翻单、登记金额、回总部入账；遇到一张写坏的单子就整个人停住，剩下的单子全不处理。

在[多线程批量任务处理的 GIL 前置知识](/python-algorithm/46/) 基础上，新办法像开**多线程窗口**：

- **拆单（任务分解）**：把 32 张底单拆成 32 个独立任务，每张单有「防伪编号」（`BLAKE2b` 指纹）和「当前进度卡」（SQLite `done` 表）。
- **多窗口并行（线程池）**：开 4—8 个窗口同时跑，A 窗口等店员翻单时，B 窗口照常登记，互不耽误——这是 **I/O 密集**能提速的原因。
- **共享账本加锁（写锁）**：所有窗口都要往同一本总账写一行，必须排队用同一支笔（`threading.Lock`），否则两个窗口同时读到「第 10 行」、都写「第 11 行」，就少记了一笔。
- **坏单隔离（异常桶）**：3 张写坏的单子单独放进「待人工核对」筐，其余 29 张照常入账；伤好了（修复文件）只需重跑这 3 张，已入账的 29 张直接跳过。
- **改单识别（指纹续跑）**：如果某张已入账单被偷偷换了内容，防伪编号就变了，续跑时必须重算这一张，不能因为它「已经登记过」就放过。

### 需求规格（SRS）

| 编号 | 需求 | 验收标准 |
|---|---|---|
| R1 | 任务分解与串行基线 | 8 门店 × 4 单 = 32 任务；`BLAKE2b` 指纹唯一；漏斗 `32 = 29 + 3`，成功金额 506.50 元 |
| R2 | I/O 密集并行 | `ThreadPoolExecutor` workers 1/4/8/16 实测结果与串行金额集合一致，8 线程加速 ≥2 倍 |
| R3 | 锁保护共享状态 | 无锁自增出现丢更新；加锁后精确 87/87；SQLite 默认跨线程连接 `ProgrammingError` 实测并修复 |
| R4 | 异常隔离 | `map` 异常中断对照；`as_completed` 得 29 成功 + 3 失败，漏斗守恒 |
| R5 | 区分 I/O 与 CPU | 试除判素数串行与 4 线程结果相同、加速约 1 倍，说明 GIL 边界 |
| R6 | 断点续跑与指纹 | 首轮 29/3 → 修复后仅补 3 → 三轮 0 处理；内容变化 `updated=1` 且新词命中 |
| R7 | 安全导出与幂等 | `utf-8-sig` + `newline=""` + `safe_cell`；两轮 CSV 字节一致；与串行结果交叉对账 |
| R8 | 测试覆盖 | `unittest` 10 用例全 `OK`，主脚本末行 `ALL_ASSERTIONS_PASSED` |

## 四、多线程批量任务处理核心知识讲解（含实测输出）

### 4.1 任务分解与串行基线

先把「批量处理」拆成可独立执行的最小单元：**一个订单文件 = 一个任务**，任务字典带 `task_id`（相对路径）、`path`（文件路径）与 `fingerprint`（`BLAKE2b(raw, digest_size=8)` 的十六进制串）。指纹既用于续跑判重，也用来发现「路径没变但内容变了」。

串行基线是所有并发优化的对照物：必须用完全相同的输入、相同的处理函数、相同的口径测出时间与结果，后面加速比才有意义。演示沙箱含 3 个 `FAIL_ME` 损坏任务，串行跑出 `29 成功 + 3 失败`、成功金额 506.50 元、漏斗守恒 `True`。

```text
=== 段1：任务分解与串行基线 ===
演示沙箱: 8 家门店 × 4 单 = 32 个任务文件 | 只读扫描
任务指纹: BLAKE2b(digest_size=8) 例 门店01/订单_01.txt -> 0455c813326fe636
串行结果: 耗时 0.6560s | 成功 29 | 失败 3 | 漏斗守恒 True
成功订单金额合计: 506.50 元 | 失败任务: 门店02/订单_03.txt,门店05/订单_01.txt,门店07/订单_04.txt
```

### 4.2 I/O 密集并行与 workers 选择

![第57课 多线程批量任务处理工具 概念图解（3/6）](/images/lessons/python-algorithm/57-03.webp)



`ThreadPoolExecutor(max_workers=N)` 维护 N 个复用线程；`submit` 把任务交给池子，返回 `Future` 对象；`as_completed` 按「谁先完成先返回谁」产出。每个任务里有 `time.sleep(0.02)` 模拟磁盘/网络 I/O 等待，等待期间线程会释放 GIL，其它线程得以继续干活，于是 29 个任务的总等待时间被重叠。

实测规律：workers=1 与串行几乎相同（0.99 倍），workers=4 加速 3.59 倍，workers=8 加速 7.13 倍，workers=16 加速 13.79 倍。任务总数只有 29 时，16 线程意味着大约 2 波就跑完，所以还能继续缩短；但波次数降到 1 后，再加线程只会增加创建与切换开销，**线程数不是越多越好**。

```text
=== 段2：ThreadPoolExecutor 并行 I/O 密集实测 ===
纯成功任务 29 个，模拟 I/O 等待 0.020s/任务 | 串行基线 0.5945s
workers= 1 | 耗时 0.5995s | 加速 0.99 倍 | 成功 29
workers= 4 | 耗时 0.1657s | 加速 3.59 倍 | 成功 29
workers= 8 | 耗时 0.0833s | 加速 7.13 倍 | 成功 29
workers=16 | 耗时 0.0431s | 加速 13.79 倍 | 成功 29
结论: I/O 等待可重叠，workers 8 加速 7.13 倍、16 加速 13.79 倍；任务数固定后收益受波次数与切换开销限制，不会无限线性放大
```

### 4.3 锁保护共享状态与 SQLite 并发写入

![第57课 多线程批量任务处理工具 概念图解（4/6）](/images/lessons/python-algorithm/57-04.webp)



并发最隐蔽的坑不是崩溃，而是「不报错但算错」。共享计数器 `counter["v"] += 1` 实际是三步：**读旧值 → 算新值 → 写回**。无锁时线程 A 读到 11、线程 B 也读到 11，两人分别写回 12，总额就少 1；本例 87 次自增只剩 12 次，丢了 75 次。用 `threading.Lock` 把三步围成临界区后精确 87 次。

SQLite 还有一条线程规则：默认 `sqlite3.connect()` 设了 `check_same_thread=True`，跨线程使用同一连接直接抛 `ProgrammingError`。正确配对是 `check_same_thread=False` + 一把 `write_lock`：文件解析、正则、金额汇总全部在锁外并行做，只有 `INSERT` + `commit` 这几十微秒进锁，既安全又不把并行度锁死。实测并发写 29 行、耗时 0.0335 秒、金额 506.50 元与串行完全一致。

```text
=== 段3：锁保护共享状态与 SQLite 并发写入 ===
无锁共享计数: 期望 87 | 实际 12 | 丢更新 75
加锁共享计数: 期望 87 | 实际 87 | 丢更新 0
跨线程共享默认 SQLite 连接: ProgrammingError: SQLite objects created in a thread can only be used in that same thread. The object was created in thr
加锁并发写 SQLite: 29 行 | 耗时 0.0335s | 金额 506.50 元 | 与串行一致 True
```

### 4.4 异常隔离与漏斗守恒

`executor.map` 的语义是「按顺序产出结果」，一旦某个任务抛异常，调用端迭代到它就会抛出并中断剩余结果收集；本例被 `门店02/订单_03.txt` 的 `ValueError` 直接打断。

工程上更稳的写法是 `as_completed` + 每个 `Future.result()` 单独 `try/except`：把成功记录进 `ok` 列表、把异常按 `task_id` 收进 `bad` 失败桶，最后用 `提交数 = 成功数 + 失败数` 守恒断言兜底。实测 `32 = 29 + 3 -> True`，三个坏任务原因全部可追溯。

```text
=== 段4：异常隔离与漏斗守恒 ===
ThreadPoolExecutor.map 未隔离: 主流程被 任务文件含损坏标记 FAIL_ME: 门店02/订单_03.txt 中断，其余结果丢失
as_completed + try/except: 耗时 0.0837s | 成功 29 | 失败 3 | 漏斗 32=29+3 -> True
失败桶明细: 门店02/订单_03.txt ValueError | 门店05/订单_01.txt ValueError | 门店07/订单_04.txt ValueError
```

### 4.5 CPU 密集与 GIL 实测 + 断点续跑

![第57课 多线程批量任务处理工具 概念图解（5/6）](/images/lessons/python-algorithm/57-05.webp)



第 46 课讲过 GIL（全局解释器锁）：同一时刻只有一个线程执行 Python 字节码。I/O 等待会释放它，纯计算不会。用 `count_primes(20000 + seed*60)` 做 4 个试除判素数任务，串行 0.0553 秒、4 线程 0.0565 秒、加速 0.98 倍——**CPU 密集不要指望 Python 多线程提速**，应改用 `multiprocessing` 或把计算交给释放 GIL 的扩展库。

断点续跑用 SQLite `done(task_id, fingerprint, status, amount, keywords, error)` 表持久化每个任务的结局：

1. **首轮**：32 个任务全处理，29 成功落 `status='done'`、3 失败落 `status='failed'`。
2. **补跑**：修复 3 个损坏文件后重跑，只处理 `status != 'done'` 的 3 个，`skipped_done=29`，3 个全部成功。
3. **全完成**：第三轮 `processed=0`、`skipped_done=32`，零文件解析。
4. **内容变更**：把一份已完成订单加上「燕麦奶」后，指纹与库里记录不符，触发 `fingerprint_updated=1`，新词被写入 `keywords`。

```text
=== 段5：CPU 密集与 GIL 实测 + 断点续跑 ===
CPU 密集(count_primes): 串行 0.0553s | 4线程 0.0565s | 加速 0.98 倍
结论: GIL 让纯 Python CPU 密集任务无法靠多线程提速（串行 0.0553s vs 4线程 0.0565s，加速 0.98 倍），额外线程切换只增加开销
断点第1轮(首次，3任务损坏): {'processed': 32, 'ok': 29, 'failed': 3, 'skipped_done': 0, 'fingerprint_updated': 0}
断点第2轮(修复后仅补3个失败): {'processed': 3, 'ok': 3, 'failed': 0, 'skipped_done': 29, 'fingerprint_updated': 0}
断点第3轮(全完成零处理): {'processed': 0, 'ok': 0, 'failed': 0, 'skipped_done': 32, 'fingerprint_updated': 0}
指纹变化重跑: {'processed': 1, 'ok': 1, 'failed': 0, 'skipped_done': 31, 'fingerprint_updated': 1} | 新词燕麦奶已索引 True
```

### 4.6 三错误隔离实测与正解

![第57课 多线程批量任务处理工具 概念图解（6/6）](/images/lessons/python-algorithm/57-06.webp)



| 错误 | 类型 | 现象与根因 | 正解 |
|---|---|---|---|
| 错误 1 | 崩溃 | `ThreadPoolExecutor.map` 不隔离任务异常，`ValueError: FAIL_ME` 抛给主流程，后续结果丢失 | `as_completed` + 每 `Future` 单独 `try/except`，29 成功 + 3 失败 |
| 错误 2 | 静默 | 共享计数器无锁读-改-写，48 次自增只剩 7 次（丢 41） | `threading.Lock` 包住读-改-写，精确 48 |
| 错误 3 | 静默 | 断点续跑只按 `task_id` 判 done，订单加了「燕麦奶」仍跳过，`updated=0` 新词命中 `False` | `task_id` + `BLAKE2b` 双判据，`updated=1` 新词命中 `True` |

```text
=== 段6：综合实战、安全导出与三错误隔离 ===
安全导出: 32 行 | utf-8-sig + newline='' + safe_cell | 两轮字节一致 True | 3058 字节
错误1 崩溃: ValueError: 任务文件含损坏标记 FAIL_ME: 门店02/订单_03.txt | 正解 as_completed 成功 29 失败 3
错误2 静默: 无锁计数 7 != 48（丢 41）| 正解 threading.Lock 得 48
错误3 静默: 只按 id 续跑 updated=0 新词命中=False | 正解 id+指纹 updated=1 新词命中=True
交叉对账: 并发结果与串行金额集合完全一致 | 成功 29 笔 506.50 元
ALL_ASSERTIONS_PASSED
```

**开发自踩坑（已入错题库）**：① 修复损坏文件时最初用 `bytes.replace` 写中文常量触发 `SyntaxError: bytes can only contain ASCII literal characters`，改为只替换 ASCII 标记 `b"FAIL_ME"` → `b"REPAIRED"`；② 断点续跑把「失败桶」也当作已完成后无法补跑，修正为只有 `status='done'` 才跳过；③ 工程包 `pipeline.run_pipeline` 首版未修复坏文件就断言第二轮 3 个成功，与真实损坏文件矛盾，补入备份-修复-还原逻辑后通过。

## 五、多线程批量任务处理完整 Python 实现

### 5.1 主教学脚本（自包含 6 段）

运行命令：`python 第57课_多线程批量任务处理工具.py`

```python
# -*- coding: utf-8 -*-
"""第57课｜多线程批量任务处理工具（第五阶段 · 综合实战项目第 7 课）

全程只用 Python 标准库。把第 56 课的单线程本地扫描升级为并发批量任务：
ThreadPoolExecutor 并行处理 I/O 密集任务、threading.Lock 保护共享状态与 SQLite 写入、
as_completed 做异常隔离、区分 I/O 与 CPU 密集（GIL）、id + BLAKE2b 指纹实现断点续跑。
演示沙箱由本脚本确定性生成，扫描阶段只读不改；输出目录与沙箱隔离。
"""
from __future__ import annotations

import concurrent.futures as cf
import csv
import hashlib
import os
import re
import sqlite3
import sys
import threading
import time
from decimal import Decimal
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BASE = Path("E:/WorkBuddy AI/spaces/2026_12_09_08-19-29")
DEMO = BASE / "算法/综合实战/项目/第57课_演示数据"
OUT = BASE / "算法/综合实战/文档/第57课_并发输出"
DB = OUT / "batch_state.db"
CSV_OUT = OUT / "batch_results.csv"
KEYWORDS = ("珍珠奶茶", "冰美式", "会员折扣", "燕麦奶")
STORES = 8
FILES_PER_STORE = 4
IO_DELAY = 0.02


def read_text_smart(path: Path) -> str:
    """编码回退：utf-8-sig 剥 BOM，失败再退 gbk。"""
    raw = path.read_bytes()
    if b"\x00" in raw:
        raise ValueError("二进制文件不可按文本解析")
    for enc in ("utf-8-sig", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("demo", raw, 0, 1, "无法解码")


def setup_demo(force: bool = False) -> list[dict]:
    """确定性生成 8 家门店 × 4 个订单文件；其中 3 个含 FAIL_ME 损坏标记。"""
    if force or not DEMO.exists() or not any(DEMO.rglob("*.txt")):
        if DEMO.exists():
            for p in DEMO.rglob("*"):
                if p.is_file():
                    p.unlink()
            for p in sorted(DEMO.rglob("*"), reverse=True):
                if p.is_dir():
                    p.rmdir()
        for s in range(1, STORES + 1):
            d = DEMO / ("门店%02d" % s)
            d.mkdir(parents=True, exist_ok=True)
            for k in range(1, FILES_PER_STORE + 1):
                amount = Decimal("10.00") + Decimal(s) * Decimal("1.25") + Decimal(k) * Decimal("0.75")
                content = (
                    "门店%02d 第%d单\n" % (s, k)
                    + "商品: 珍珠奶茶 冰美式 会员折扣\n"
                    + "金额:%.2f\n" % amount
                )
                if (s, k) in ((2, 3), (5, 1), (7, 4)):
                    content += "备注: FAIL_ME 损坏数据\n"
                else:
                    content += "备注: 正常订单\n"
                (d / ("订单_%02d.txt" % k)).write_text(content, encoding="utf-8")
    tasks = []
    for p in sorted(DEMO.rglob("*.txt")):
        raw = p.read_bytes()
        tasks.append({
            "task_id": p.relative_to(DEMO).as_posix(),
            "path": p,
            "fingerprint": hashlib.blake2b(raw, digest_size=8).hexdigest(),
        })
    return tasks


def process_task(task: dict, io_delay: float = IO_DELAY) -> dict:
    """单个批量任务：模拟 I/O 等待 -> 读文件 -> 校验 -> 抽取金额与关键词。"""
    if io_delay:
        time.sleep(io_delay)
    text = read_text_smart(task["path"])
    if "FAIL_ME" in text:
        raise ValueError("任务文件含损坏标记 FAIL_ME: " + task["task_id"])
    m = re.search(r"金额:(\d+\.\d{2})", text)
    if m is None:
        raise ValueError("缺少金额字段: " + task["task_id"])
    return {
        "task_id": task["task_id"],
        "amount": m.group(1),
        "keywords": ",".join(kw for kw in KEYWORDS if kw in text),
        "fingerprint": task["fingerprint"],
    }


def run_serial(tasks: list[dict]) -> tuple[list[dict], list[dict], float]:
    t0 = time.perf_counter()
    ok, bad = [], []
    for task in tasks:
        try:
            ok.append(process_task(task))
        except Exception as e:
            bad.append({"task_id": task["task_id"], "error": "%s: %s" % (type(e).__name__, e)})
    return ok, bad, time.perf_counter() - t0


def run_pool(tasks: list[dict], workers: int, io_delay: float = IO_DELAY) -> tuple[list[dict], list[dict], float]:
    """as_completed + 每任务 try/except：坏任务进失败桶，不拖垮整批。"""
    t0 = time.perf_counter()
    ok, bad = [], []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(process_task, t, io_delay): t["task_id"] for t in tasks}
        for fut in cf.as_completed(futures):
            tid = futures[fut]
            try:
                ok.append(fut.result())
            except Exception as e:
                bad.append({"task_id": tid, "error": "%s: %s" % (type(e).__name__, e)})
    ok.sort(key=lambda r: r["task_id"])
    bad.sort(key=lambda r: r["task_id"])
    return ok, bad, time.perf_counter() - t0


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS done (
        task_id TEXT PRIMARY KEY, fingerprint TEXT, status TEXT,
        amount TEXT, keywords TEXT, error TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS runs (
        run_id INTEGER PRIMARY KEY AUTOINCREMENT, worker_count INTEGER,
        processed INTEGER, skipped_done INTEGER, updated INTEGER)""")
    conn.commit()
    return conn


def load_done(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    conn.row_factory = sqlite3.Row
    return {r["task_id"]: r for r in conn.execute("SELECT * FROM done")}


def run_checkpoint(tasks: list[dict], conn: sqlite3.Connection, write_lock: threading.Lock,
                   workers: int = 4, use_fingerprint: bool = True,
                   record_failed: bool = True, io_delay: float = IO_DELAY) -> dict:
    """断点续跑：按 task_id + 可选指纹决定跳过/重跑，短临界区内完成 SQLite 写入。"""
    done = load_done(conn)
    pending = []
    skipped = updated = 0
    for t in tasks:
        row = done.get(t["task_id"])
        if row is not None and row["status"] == "done":
            if use_fingerprint and row["fingerprint"] != t["fingerprint"]:
                updated += 1
                pending.append(t)
            else:
                skipped += 1
        else:
            pending.append(t)
    succeeded, failed = [], []
    if pending:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            fut_map = {ex.submit(process_task, t, io_delay): t for t in pending}
            for fut in cf.as_completed(fut_map):
                t = fut_map[fut]
                try:
                    succeeded.append(fut.result())
                except Exception as e:
                    failed.append({"task_id": t["task_id"], "error": "%s: %s" % (type(e).__name__, e)})
        with write_lock:
            for r in succeeded:
                conn.execute(
                    "INSERT OR REPLACE INTO done VALUES (?,?,?,?,?,?)",
                    (r["task_id"], r["fingerprint"], "done", r["amount"], r["keywords"], None))
            for r in failed:
                if record_failed:
                    conn.execute(
                        "INSERT OR REPLACE INTO done VALUES (?,?,?,?,?,?)",
                        (r["task_id"], t_fingerprint(tasks, r["task_id"]), "failed", None, None, r["error"]))
            conn.execute("INSERT INTO runs(worker_count,processed,skipped_done,updated) VALUES (?,?,?,?)",
                         (workers, len(succeeded) + len(failed), skipped, updated))
            conn.commit()
    return {"processed": len(pending), "ok": len(succeeded), "failed": len(failed),
            "skipped_done": skipped, "fingerprint_updated": updated}


def t_fingerprint(tasks: list[dict], task_id: str) -> str:
    for t in tasks:
        if t["task_id"] == task_id:
            return t["fingerprint"]
    return ""


def safe_cell(v) -> str:
    """CSV 公式注入防护：以 = + - @ 开头的值前置单引号。"""
    s = "" if v is None else str(v)
    return "'" + s if s and s[0] in "=+-@" else s


def export_csv(rows: list[dict], path: Path) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "status", "amount", "keywords", "fingerprint", "error"])
        for r in sorted(rows, key=lambda x: x["task_id"]):
            w.writerow([safe_cell(r.get("task_id")), safe_cell(r.get("status", "done")),
                        safe_cell(r.get("amount")), safe_cell(r.get("keywords")),
                        safe_cell(r.get("fingerprint")), safe_cell(r.get("error"))])
    return path.read_bytes()


def count_primes(limit: int) -> int:
    """纯 Python CPU 密集任务：受 GIL 限制，多线程不会线性加速。"""
    cnt = 0
    for n in range(2, limit):
        for d in range(2, int(n ** 0.5) + 1):
            if n % d == 0:
                break
        else:
            cnt += 1
    return cnt


def cpu_task(seed: int) -> tuple[int, int]:
    return seed, count_primes(20000 + seed * 60)


def race_increment(counter: dict, n: int) -> None:
    """无锁读-改-写：sleep 强制发生线程切换，稳定复现丢更新。"""
    for _ in range(n):
        tmp = counter["v"]
        time.sleep(0.0003)
        counter["v"] = tmp + 1


def seg1(tasks: list[dict]) -> tuple[list[dict], list[dict], float]:
    print("=== 段1：任务分解与串行基线 ===")
    print("演示沙箱: 8 家门店 × 4 单 = %d 个任务文件 | 只读扫描" % len(tasks))
    print("任务指纹: BLAKE2b(digest_size=8) 例 %s -> %s" % (tasks[0]["task_id"], tasks[0]["fingerprint"]))
    ok, bad, dt = run_serial(tasks)
    funnel = len(tasks) == len(ok) + len(bad)
    total = sum(Decimal(r["amount"]) for r in ok)
    print("串行结果: 耗时 %.4fs | 成功 %d | 失败 %d | 漏斗守恒 %s" % (dt, len(ok), len(bad), funnel))
    print("成功订单金额合计: %.2f 元 | 失败任务: %s" % (total, ",".join(b["task_id"] for b in bad)))
    assert funnel and len(ok) == 29 and len(bad) == 3
    print("")
    return ok, bad, dt


def seg2(tasks: list[dict], serial_ok: list[dict], serial_dt: float) -> None:
    print("=== 段2：ThreadPoolExecutor 并行 I/O 密集实测 ===")
    good = [t for t in tasks if "FAIL_ME" not in read_text_smart(t["path"])]
    baseline = serial_dt * len(good) / len(tasks)
    print("纯成功任务 %d 个，模拟 I/O 等待 %.3fs/任务 | 串行基线 %.4fs" % (len(good), IO_DELAY, baseline))
    speeds = {}
    for w in (1, 4, 8, 16):
        ok, bad, dt = run_pool(good, w)
        assert not bad and ok == sorted(serial_ok, key=lambda r: r["task_id"])
        speeds[w] = baseline / dt
        print("workers=%2d | 耗时 %.4fs | 加速 %.2f 倍 | 成功 %d" % (w, dt, speeds[w], len(ok)))
    print("结论: I/O 等待可重叠，workers 8 加速 %.2f 倍、16 加速 %.2f 倍；任务数固定后收益受波次数与切换开销限制，不会无限线性放大"
          % (speeds[8], speeds[16]))
    print("")


def seg3(tasks: list[dict], serial_ok: list[dict]) -> sqlite3.Connection:
    print("=== 段3：锁保护共享状态与 SQLite 并发写入 ===")
    good = [t for t in tasks if "FAIL_ME" not in read_text_smart(t["path"])]
    counter = {"v": 0}
    expected = len(good) * 3

    def race_worker(t):
        for _ in range(3):
            tmp = counter["v"]
            time.sleep(0.0004)
            counter["v"] = tmp + 1

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(race_worker, good))
    unlocked = counter["v"]
    print("无锁共享计数: 期望 %d | 实际 %d | 丢更新 %d" % (expected, unlocked, expected - unlocked))
    assert unlocked < expected, "本例应观测到竞态丢更新"

    counter["v"] = 0
    lock = threading.Lock()

    def safe_worker(t):
        for _ in range(3):
            with lock:
                tmp = counter["v"]
                time.sleep(0.0004)
                counter["v"] = tmp + 1

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(safe_worker, good))
    print("加锁共享计数: 期望 %d | 实际 %d | 丢更新 %d" % (expected, counter["v"], expected - counter["v"]))
    assert counter["v"] == expected

    # 跨线程使用默认 check_same_thread=True 的连接会直接报错
    bad_conn = sqlite3.connect(":memory:")
    cross_err = ""
    try:
        with cf.ThreadPoolExecutor(max_workers=1) as ex:
            ex.submit(lambda: bad_conn.execute("SELECT 1").fetchone()).result()
    except Exception as e:
        cross_err = "%s: %s" % (type(e).__name__, e)
    bad_conn.close()
    print("跨线程共享默认 SQLite 连接: %s" % cross_err[:120])
    assert "ProgrammingError" in cross_err

    conn = init_db(DB)
    conn.execute("DELETE FROM done")
    conn.commit()
    write_lock = threading.Lock()

    def write_one(t):
        r = process_task(t, io_delay=0)
        with write_lock:
            conn.execute("INSERT OR REPLACE INTO done VALUES (?,?,?,?,?,?)",
                         (r["task_id"], r["fingerprint"], "done", r["amount"], r["keywords"], None))
            conn.commit()

    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(write_one, good))
    dt = time.perf_counter() - t0
    rows = load_done(conn)
    db_sum = sum(Decimal(r["amount"]) for r in rows.values() if r["status"] == "done")
    exp_sum = sum(Decimal(r["amount"]) for r in serial_ok)
    print("加锁并发写 SQLite: %d 行 | 耗时 %.4fs | 金额 %.2f 元 | 与串行一致 %s"
          % (len(rows), dt, db_sum, db_sum == exp_sum))
    assert len(rows) == 29 and db_sum == exp_sum
    conn.close()
    print("")


def seg4(tasks: list[dict]) -> None:
    print("=== 段4：异常隔离与漏斗守恒 ===")
    try:
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(process_task, tasks))
        raise AssertionError("map 应当把坏任务异常抛给主流程")
    except ValueError as e:
        print("ThreadPoolExecutor.map 未隔离: 主流程被 %s 中断，其余结果丢失" % str(e)[:70])

    ok, bad, dt = run_pool(tasks, workers=8)
    funnel = len(tasks) == len(ok) + len(bad)
    print("as_completed + try/except: 耗时 %.4fs | 成功 %d | 失败 %d | 漏斗 %d=%d+%d -> %s"
          % (dt, len(ok), len(bad), len(tasks), len(ok), len(bad), funnel))
    print("失败桶明细: %s" % " | ".join(b["task_id"] + " " + b["error"].split(":")[0] for b in bad))
    assert funnel and len(ok) == 29 and len(bad) == 3
    print("")


def seg5(tasks: list[dict]) -> None:
    print("=== 段5：CPU 密集与 GIL 实测 + 断点续跑 ===")
    seeds = [1, 2, 3, 4]
    t0 = time.perf_counter()
    serial_cpu = [cpu_task(s) for s in seeds]
    cpu_serial_dt = time.perf_counter() - t0
    t1 = time.perf_counter()
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        thread_cpu = list(ex.map(cpu_task, seeds))
    cpu_thread_dt = time.perf_counter() - t1
    assert serial_cpu == thread_cpu
    print("CPU 密集(count_primes): 串行 %.4fs | 4线程 %.4fs | 加速 %.2f 倍"
          % (cpu_serial_dt, cpu_thread_dt, cpu_serial_dt / cpu_thread_dt))
    print("结论: GIL 让纯 Python CPU 密集任务无法靠多线程提速（串行 %.4fs vs 4线程 %.4fs，加速 %.2f 倍），额外线程切换只增加开销"
          % (cpu_serial_dt, cpu_thread_dt, cpu_serial_dt / cpu_thread_dt))

    conn = init_db(DB)
    lock = threading.Lock()
    conn.execute("DELETE FROM done")
    conn.execute("DELETE FROM runs")
    conn.commit()
    r1 = run_checkpoint(tasks, conn, lock, workers=4, io_delay=IO_DELAY)
    poison = [t["path"] for t in tasks if "FAIL_ME" in read_text_smart(t["path"])]
    backups = {p: p.read_bytes() for p in poison}
    try:
        for p in poison:
            p.write_bytes(p.read_bytes().replace(b"FAIL_ME", b"REPAIRED"))
        repaired = setup_demo()
        r2 = run_checkpoint(repaired, conn, lock, workers=4, io_delay=0)
        r3 = run_checkpoint(repaired, conn, lock, workers=4, io_delay=0)
        print("断点第1轮(首次，3任务损坏): %s" % r1)
        print("断点第2轮(修复后仅补3个失败): %s" % r2)
        print("断点第3轮(全完成零处理): %s" % r3)
        assert r1["ok"] == 29 and r1["failed"] == 3 and r1["skipped_done"] == 0
        assert r2["processed"] == 3 and r2["ok"] == 3 and r2["skipped_done"] == 29
        assert r3["processed"] == 0 and r3["skipped_done"] == 32

        # 改写一份已完成订单内容（含新词燕麦奶），指纹变化应触发重跑
        target = tasks[0]["path"]
        original = target.read_bytes()
        try:
            target.write_bytes((read_text_smart(target) + "加料: 燕麦奶\n").encode("utf-8"))
            changed_tasks = setup_demo()
            r4 = run_checkpoint(changed_tasks, conn, lock, workers=4, io_delay=0)
            row = load_done(conn)[tasks[0]["task_id"]]
            print("指纹变化重跑: %s | 新词燕麦奶已索引 %s" % (r4, "燕麦奶" in (row["keywords"] or "")))
            assert r4["fingerprint_updated"] == 1 and "燕麦奶" in (row["keywords"] or "")
        finally:
            target.write_bytes(original)
    finally:
        for p, raw in backups.items():
            p.write_bytes(raw)
    conn.close()
    print("")


def seg6(tasks: list[dict], serial_ok: list[dict]) -> None:
    print("=== 段6：综合实战、安全导出与三错误隔离 ===")
    conn = init_db(DB)
    lock = threading.Lock()
    conn.execute("DELETE FROM done")
    conn.execute("DELETE FROM runs")
    conn.commit()
    run_checkpoint(tasks, conn, lock, workers=4, io_delay=IO_DELAY)
    run_checkpoint(tasks, conn, lock, workers=4, io_delay=0)
    rows = [dict(r) for r in load_done(conn).values()]
    assert len(rows) == 32 and sum(1 for r in rows if r["status"] == "done") == 29
    b1 = export_csv(rows, CSV_OUT)
    b2 = export_csv(rows, CSV_OUT)
    print("安全导出: %d 行 | utf-8-sig + newline='' + safe_cell | 两轮字节一致 %s | %d 字节"
          % (len(rows), b1 == b2, len(b1)))
    assert b1 == b2
    assert safe_cell("=SUM(1,2)") == "'=SUM(1,2)"
    conn.close()

    # 错误1（崩溃）：map 不隔离异常
    err1 = ""
    try:
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(process_task, tasks))
    except ValueError as e:
        err1 = "%s: %s" % (type(e).__name__, str(e)[:60])
    ok1, bad1, _ = run_pool(tasks, 4, io_delay=0)
    print("错误1 崩溃: %s | 正解 as_completed 成功 %d 失败 %d" % (err1, len(ok1), len(bad1)))
    assert "ValueError" in err1 and len(ok1) == 29 and len(bad1) == 3

    # 错误2（静默）：无锁丢更新
    c = {"v": 0}
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda _: race_increment(c, 1), range(48)))
    wrong = c["v"]
    right = 48
    print("错误2 静默: 无锁计数 %d != %d（丢 %d）| 正解 threading.Lock 得 %d"
          % (wrong, right, right - wrong, right))
    assert wrong < right

    # 错误3（静默）：断点续跑只认 task_id 不验指纹
    db3 = OUT / "fingerprint_test.db"
    conn3 = init_db(db3)
    lock3 = threading.Lock()
    conn3.execute("DELETE FROM done")
    conn3.commit()
    run_checkpoint(tasks, conn3, lock3, workers=4, use_fingerprint=False, io_delay=0)
    target = tasks[0]["path"]
    original = target.read_bytes()
    try:
        target.write_bytes((read_text_smart(target) + "加料: 燕麦奶\n").encode("utf-8"))
        changed = setup_demo()
        r_wrong = run_checkpoint(changed, conn3, lock3, workers=4, use_fingerprint=False, io_delay=0)
        kw_wrong = "燕麦奶" in (load_done(conn3)[tasks[0]["task_id"]]["keywords"] or "")
        r_right = run_checkpoint(changed, conn3, lock3, workers=4, use_fingerprint=True, io_delay=0)
        kw_right = "燕麦奶" in (load_done(conn3)[tasks[0]["task_id"]]["keywords"] or "")
        print("错误3 静默: 只按 id 续跑 updated=%d 新词命中=%s | 正解 id+指纹 updated=%d 新词命中=%s"
              % (r_wrong["fingerprint_updated"], kw_wrong, r_right["fingerprint_updated"], kw_right))
        assert (r_wrong["fingerprint_updated"], kw_wrong) == (0, False)
        assert (r_right["fingerprint_updated"], kw_right) == (1, True)
    finally:
        target.write_bytes(original)
        conn3.close()
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(db3) + suffix)
            if p.exists():
                p.unlink()

    # 与串行结果交叉校验（金额集合与总数）
    db_rows = [r for r in rows if r["status"] == "done"]
    assert sorted(r["amount"] for r in db_rows) == sorted(r["amount"] for r in serial_ok)
    print("交叉对账: 并发结果与串行金额集合完全一致 | 成功 %d 笔 %.2f 元"
          % (len(db_rows), sum(Decimal(r["amount"]) for r in db_rows)))
    print("ALL_ASSERTIONS_PASSED")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = setup_demo()
    serial_ok, serial_bad, serial_dt = seg1(tasks)
    seg2(tasks, serial_ok, serial_dt)
    seg3(tasks, serial_ok)
    seg4(tasks)
    seg5(tasks)
    seg6(tasks, serial_ok)


if __name__ == "__main__":
    main()
```

### 5.2 工程包模块源码

工程包目录 `batch_workers/` 共 9 个 `.py`，其中 `test_batch_workers.py` 为 10 个 `unittest` 用例。测试命令：`python -m unittest batch_workers.test_batch_workers -v`；入口命令：`python -m batch_workers.main`。

#### __init__.py

```python
# -*- coding: utf-8 -*-
"""第57课 batch_workers：多线程批量任务处理工具工程包（仅标准库）。"""
from .pipeline import run_pipeline
from .tasks import process_task, safe_cell
from .pool import run_serial, run_pool
from .state import init_db, load_done, run_checkpoint

__all__ = ["run_pipeline", "process_task", "safe_cell", "run_serial",
           "run_pool", "init_db", "load_done", "run_checkpoint"]
```

#### demo_data.py

```python
# -*- coding: utf-8 -*-
"""确定性演示沙箱：8 家门店 × 4 单，3 个含 FAIL_ME 损坏标记；扫描阶段只读。"""
from decimal import Decimal
from pathlib import Path

BASE = Path("E:/WorkBuddy AI/spaces/2026_12_09_08-19-29")
DEMO = BASE / "算法/综合实战/项目/第57课_演示数据"
STORES = 8
FILES_PER_STORE = 4
POISON = ((2, 3), (5, 1), (7, 4))


def read_text_smart(path):
    """编码回退 utf-8-sig -> gbk，含 NUL 判二进制。"""
    raw = Path(path).read_bytes()
    if b"\x00" in raw:
        raise ValueError("二进制文件不可按文本解析")
    for enc in ("utf-8-sig", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("demo", raw, 0, 1, "无法解码")


def setup_demo(force=False):
    """首次或 force 时重建沙箱；返回任务清单（task_id/path/fingerprint）。"""
    import hashlib
    if force or not DEMO.exists() or not any(DEMO.rglob("*.txt")):
        if DEMO.exists():
            for p in DEMO.rglob("*"):
                if p.is_file():
                    p.unlink()
            for p in sorted(DEMO.rglob("*"), reverse=True):
                if p.is_dir():
                    p.rmdir()
        for s in range(1, STORES + 1):
            d = DEMO / ("门店%02d" % s)
            d.mkdir(parents=True, exist_ok=True)
            for k in range(1, FILES_PER_STORE + 1):
                amount = Decimal("10.00") + Decimal(s) * Decimal("1.25") + Decimal(k) * Decimal("0.75")
                txt = ("门店%02d 第%d单\n" % (s, k)
                       + "商品: 珍珠奶茶 冰美式 会员折扣\n"
                       + "金额:%.2f\n" % amount)
                txt += "备注: FAIL_ME 损坏数据\n" if (s, k) in POISON else "备注: 正常订单\n"
                (d / ("订单_%02d.txt" % k)).write_text(txt, encoding="utf-8")
    tasks = []
    for p in sorted(DEMO.rglob("*.txt")):
        tasks.append({"task_id": p.relative_to(DEMO).as_posix(), "path": p,
                      "fingerprint": hashlib.blake2b(p.read_bytes(), digest_size=8).hexdigest()})
    return tasks
```

#### tasks.py

```python
# -*- coding: utf-8 -*-
"""任务执行与 CSV 安全单元格。"""
import re
import time
from .demo_data import read_text_smart

KEYWORDS = ("珍珠奶茶", "冰美式", "会员折扣", "燕麦奶")
IO_DELAY = 0.02


def process_task(task, io_delay=IO_DELAY):
    """模拟 I/O 等待 -> 读文件 -> 校验 FAIL_ME -> 抽取金额与关键词。"""
    if io_delay:
        time.sleep(io_delay)
    text = read_text_smart(task["path"])
    if "FAIL_ME" in text:
        raise ValueError("任务文件含损坏标记 FAIL_ME: " + task["task_id"])
    m = re.search(r"金额:(\d+\.\d{2})", text)
    if m is None:
        raise ValueError("缺少金额字段: " + task["task_id"])
    return {"task_id": task["task_id"], "amount": m.group(1),
            "keywords": ",".join(kw for kw in KEYWORDS if kw in text),
            "fingerprint": task["fingerprint"]}


def safe_cell(v):
    """以 = + - @ 开头的值前置单引号，防 Excel 公式注入。"""
    s = "" if v is None else str(v)
    return "'" + s if s and s[0] in "=+-@" else s
```

#### pool.py

```python
# -*- coding: utf-8 -*-
"""串行基线、线程池异常隔离、锁与 GIL 对比工具。"""
import concurrent.futures as cf
import threading
import time
from .tasks import process_task


def run_serial(tasks, io_delay=0.02):
    ok, bad = [], []
    t0 = time.perf_counter()
    for t in tasks:
        try:
            ok.append(process_task(t, io_delay))
        except Exception as e:
            bad.append({"task_id": t["task_id"], "error": "%s: %s" % (type(e).__name__, e)})
    return ok, bad, time.perf_counter() - t0


def run_pool(tasks, workers=4, io_delay=0.02):
    """as_completed + 每任务 try/except：坏任务进失败桶，漏斗守恒。"""
    ok, bad = [], []
    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        fmap = {ex.submit(process_task, t, io_delay): t["task_id"] for t in tasks}
        for fut in cf.as_completed(fmap):
            tid = fmap[fut]
            try:
                ok.append(fut.result())
            except Exception as e:
                bad.append({"task_id": tid, "error": "%s: %s" % (type(e).__name__, e)})
    ok.sort(key=lambda r: r["task_id"])
    bad.sort(key=lambda r: r["task_id"])
    return ok, bad, time.perf_counter() - t0


def race_increment(counter, n, lock=None):
    """读-改-写竞态演示；传 lock 则为线程安全版本。"""
    for _ in range(n):
        if lock is None:
            tmp = counter["v"]
            time.sleep(0.0003)
            counter["v"] = tmp + 1
        else:
            with lock:
                tmp = counter["v"]
                time.sleep(0.0003)
                counter["v"] = tmp + 1


def count_primes(limit):
    cnt = 0
    for n in range(2, limit):
        for d in range(2, int(n ** 0.5) + 1):
            if n % d == 0:
                break
        else:
            cnt += 1
    return cnt
```

#### state.py

```python
# -*- coding: utf-8 -*-
"""SQLite 断点续跑状态：短临界区写入，task_id + BLAKE2b 指纹双判据。"""
import concurrent.futures as cf
import sqlite3
import threading
from .tasks import process_task


def init_db(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS done (
        task_id TEXT PRIMARY KEY, fingerprint TEXT, status TEXT,
        amount TEXT, keywords TEXT, error TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS runs (
        run_id INTEGER PRIMARY KEY AUTOINCREMENT, worker_count INTEGER,
        processed INTEGER, skipped_done INTEGER, updated INTEGER)""")
    conn.commit()
    return conn


def load_done(conn):
    conn.row_factory = sqlite3.Row
    return {r["task_id"]: r for r in conn.execute("SELECT * FROM done")}


def run_checkpoint(tasks, conn, write_lock, workers=4, use_fingerprint=True,
                   record_failed=True, io_delay=0.02):
    done = load_done(conn)
    pending, skipped, updated = [], 0, 0
    fp_map = {t["task_id"]: t["fingerprint"] for t in tasks}
    for t in tasks:
        row = done.get(t["task_id"])
        if row is not None and row["status"] == "done":
            if use_fingerprint and row["fingerprint"] != t["fingerprint"]:
                updated += 1
                pending.append(t)
            else:
                skipped += 1
        else:
            pending.append(t)
    succeeded, failed = [], []
    if pending:
        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
            fmap = {ex.submit(process_task, t, io_delay): t for t in pending}
            for fut in cf.as_completed(fmap):
                t = fmap[fut]
                try:
                    succeeded.append(fut.result())
                except Exception as e:
                    failed.append({"task_id": t["task_id"], "error": "%s: %s" % (type(e).__name__, e)})
        with write_lock:
            for r in succeeded:
                conn.execute("INSERT OR REPLACE INTO done VALUES (?,?,?,?,?,?)",
                             (r["task_id"], r["fingerprint"], "done", r["amount"], r["keywords"], None))
            for r in failed:
                if record_failed:
                    conn.execute("INSERT OR REPLACE INTO done VALUES (?,?,?,?,?,?)",
                                 (r["task_id"], fp_map[r["task_id"]], "failed", None, None, r["error"]))
            conn.execute("INSERT INTO runs(worker_count,processed,skipped_done,updated) VALUES (?,?,?,?)",
                         (workers, len(succeeded) + len(failed), skipped, updated))
            conn.commit()
    return {"processed": len(pending), "ok": len(succeeded), "failed": len(failed),
            "skipped_done": skipped, "fingerprint_updated": updated}
```

#### report.py

```python
# -*- coding: utf-8 -*-
"""安全导出与 CSV 交叉对账。"""
import csv
from .tasks import safe_cell


def export_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "status", "amount", "keywords", "fingerprint", "error"])
        for r in sorted(rows, key=lambda x: x["task_id"]):
            w.writerow([safe_cell(r.get("task_id")), safe_cell(r.get("status", "done")),
                        safe_cell(r.get("amount")), safe_cell(r.get("keywords")),
                        safe_cell(r.get("fingerprint")), safe_cell(r.get("error"))])
    return path.read_bytes()


def read_csv_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
```

#### pipeline.py

```python
# -*- coding: utf-8 -*-
"""端到端流水线：扫描 -> 线程池 -> 锁保护 SQLite -> 断点续跑 -> 安全导出。"""
import threading
from decimal import Decimal
from .demo_data import setup_demo, read_text_smart
from .state import init_db, load_done, run_checkpoint
from .report import export_csv


def run_pipeline(out_dir, workers=4, io_delay=0.02):
    tasks = setup_demo()
    conn = init_db(out_dir / "batch_state.db")
    lock = threading.Lock()
    conn.execute("DELETE FROM done")
    conn.execute("DELETE FROM runs")
    conn.commit()
    try:
        first = run_checkpoint(tasks, conn, lock, workers, io_delay=io_delay)
        poison = [t["path"] for t in tasks if "FAIL_ME" in read_text_smart(t["path"])]
        backs = {p: p.read_bytes() for p in poison}
        try:
            for p in poison:
                p.write_bytes(p.read_bytes().replace(b"FAIL_ME", b"REPAIRED"))
            repaired = setup_demo()
            second = run_checkpoint(repaired, conn, lock, workers, io_delay=0)
        finally:
            for p, raw in backs.items():
                p.write_bytes(raw)
        rows = [dict(r) for r in load_done(conn).values()]
        b1 = export_csv(rows, out_dir / "batch_results.csv")
        b2 = export_csv(rows, out_dir / "batch_results.csv")
        assert b1 == b2, "CSV 幂等断言失败"
        assert len(rows) == 32
        assert first["ok"] == 29 and first["failed"] == 3
        assert second["processed"] == 3 and second["ok"] == 3 and second["skipped_done"] == 29
        total = sum(Decimal(r["amount"]) for r in rows if r["status"] == "done" and r["amount"])
        return {"first": first, "second": second, "rows": rows,
                "total_amount": "%.2f" % total, "csv_sha_equal": True}
    finally:
        conn.close()
```

#### main.py

```python
# -*- coding: utf-8 -*-
"""工程包命令行入口：python -m batch_workers.main"""
from pathlib import Path
from .pipeline import run_pipeline

BASE = Path("E:/WorkBuddy AI/spaces/2026_12_09_08-19-29")
OUT = BASE / "第57课并发输出目录pkg_out"


def main():
    res = run_pipeline(OUT, workers=4, io_delay=0.02)
    print("PKG_RUN_OK", res["first"], res["second"],
          "rows", len(res["rows"]), "amount", res["total_amount"],
          "csv_idempotent", res["csv_sha_equal"])


if __name__ == "__main__":
    main()
```

#### test_batch_workers.py

```python
# -*- coding: utf-8 -*-
"""第57课工程包 unittest：10 用例，覆盖沙箱、编码、并发、锁、断点、指纹与幂等。"""
import concurrent.futures as cf
import sqlite3
import tempfile
import threading
import unittest
from decimal import Decimal
from pathlib import Path

from .demo_data import setup_demo, read_text_smart
from .pool import race_increment, run_pool, run_serial, count_primes
from .report import export_csv, read_csv_rows
from .state import init_db, load_done, run_checkpoint
from .tasks import process_task, safe_cell


class TestBatchWorkers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = setup_demo()

    def test_01_demo_deterministic(self):
        self.assertEqual(len(self.tasks), 32)
        self.assertEqual(len({t["task_id"] for t in self.tasks}), 32)
        self.assertEqual(len({t["fingerprint"] for t in self.tasks}), 32)

    def test_02_encoding_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bom.txt"
            p.write_bytes("金额:1.00".encode("utf-8-sig"))
            self.assertEqual(read_text_smart(p), "金额:1.00")
            p.write_bytes("金额:2.00".encode("gbk"))
            self.assertEqual(read_text_smart(p), "金额:2.00")
            p.write_bytes(b"a\x00b")
            with self.assertRaises(ValueError):
                read_text_smart(p)

    def test_03_process_task_ok_and_poison(self):
        ok = process_task(self.tasks[0], io_delay=0)
        self.assertEqual(ok["amount"], "12.00")
        self.assertIn("珍珠奶茶", ok["keywords"])
        poison = next(t for t in self.tasks if "FAIL_ME" in read_text_smart(t["path"]))
        with self.assertRaisesRegex(ValueError, "FAIL_ME"):
            process_task(poison, io_delay=0)

    def test_04_serial_funnel_and_sum(self):
        ok, bad, _ = run_serial(self.tasks, io_delay=0)
        self.assertEqual((len(ok), len(bad)), (29, 3))
        self.assertEqual(sum(Decimal(r["amount"]) for r in ok), Decimal("506.50"))

    def test_05_pool_matches_serial(self):
        sok, _, _ = run_serial(self.tasks, io_delay=0)
        pok, pbad, _ = run_pool(self.tasks, workers=8, io_delay=0)
        self.assertEqual((len(pok), len(pbad)), (29, 3))
        self.assertEqual(sorted(r["amount"] for r in sok), sorted(r["amount"] for r in pok))

    def test_06_io_parallel_speedup(self):
        _, _, serial_dt = run_serial(self.tasks, io_delay=0.01)
        _, _, pool_dt = run_pool(self.tasks, workers=8, io_delay=0.01)
        self.assertLess(pool_dt, serial_dt)

    def test_07_lock_prevents_lost_update(self):
        c1 = {"v": 0}
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(lambda _: race_increment(c1, 1), range(48)))
        self.assertLess(c1["v"], 48)
        c2, lock = {"v": 0}, threading.Lock()
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(lambda _: race_increment(c2, 1, lock), range(48)))
        self.assertEqual(c2["v"], 48)

    def test_08_checkpoint_repair_resume(self):
        with tempfile.TemporaryDirectory() as td:
            conn = init_db(Path(td) / "s.db")
            lock = threading.Lock()
            try:
                r1 = run_checkpoint(self.tasks, conn, lock, workers=4, io_delay=0)
                poison = [t["path"] for t in self.tasks if "FAIL_ME" in read_text_smart(t["path"])]
                backs = {p: p.read_bytes() for p in poison}
                try:
                    for p in poison:
                        p.write_bytes(p.read_bytes().replace(b"FAIL_ME", b"REPAIRED"))
                    rep = setup_demo()
                    r2 = run_checkpoint(rep, conn, lock, workers=4, io_delay=0)
                    r3 = run_checkpoint(rep, conn, lock, workers=4, io_delay=0)
                    self.assertEqual((r1["ok"], r1["failed"]), (29, 3))
                    self.assertEqual((r2["processed"], r2["ok"], r2["skipped_done"]), (3, 3, 29))
                    self.assertEqual((r3["processed"], r3["skipped_done"]), (0, 32))
                finally:
                    for p, raw in backs.items():
                        p.write_bytes(raw)
            finally:
                conn.close()

    def test_09_fingerprint_change_triggers_update(self):
        with tempfile.TemporaryDirectory() as td:
            conn = init_db(Path(td) / "f.db")
            lock = threading.Lock()
            try:
                run_checkpoint(self.tasks, conn, lock, workers=4, io_delay=0)
                p = self.tasks[0]["path"]
                raw = p.read_bytes()
                try:
                    p.write_bytes((read_text_smart(p) + "加料: 燕麦奶\n").encode("utf-8"))
                    changed = setup_demo()
                    rw = run_checkpoint(changed, conn, lock, workers=4,
                                        use_fingerprint=False, io_delay=0)
                    kw_w = "燕麦奶" in (load_done(conn)[self.tasks[0]["task_id"]]["keywords"] or "")
                    rr = run_checkpoint(changed, conn, lock, workers=4,
                                        use_fingerprint=True, io_delay=0)
                    kw_r = "燕麦奶" in (load_done(conn)[self.tasks[0]["task_id"]]["keywords"] or "")
                    self.assertEqual((rw["fingerprint_updated"], kw_w), (0, False))
                    self.assertEqual((rr["fingerprint_updated"], kw_r), (1, True))
                finally:
                    p.write_bytes(raw)
            finally:
                conn.close()

    def test_10_safe_csv_idempotent_and_cross_check(self):
        self.assertEqual(safe_cell("=SUM(1,2)"), "'=SUM(1,2)")
        with tempfile.TemporaryDirectory() as td:
            conn = init_db(Path(td) / "x.db")
            lock = threading.Lock()
            try:
                run_checkpoint(self.tasks, conn, lock, workers=4, io_delay=0)
                rows = [dict(r) for r in load_done(conn).values()]
                b1 = export_csv(rows, Path(td) / "r.csv")
                b2 = export_csv(rows, Path(td) / "r.csv")
                self.assertEqual(b1, b2)
                main_csv = Path("E:/WorkBuddy AI/spaces/2026_12_09_08-19-29/第57课并发输出目录batch_results.csv")
                if main_csv.exists():
                    self.assertEqual(read_csv_rows(main_csv), read_csv_rows(Path(td) / "r.csv"))
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

## 六、逐段代码解析

1. **段 1（任务分解 + 串行基线）**：`setup_demo` 确定性生成 8×4 个订单文件并计算 `BLAKE2b` 指纹；`run_serial` 顺序调用 `process_task`，坏文件抛 `ValueError` 进 `bad` 桶，得出 29/3 与 506.50 元基线。
2. **段 2（I/O 并行）**：`run_pool` 用 `as_completed` 收集 4 档 workers 的结果，并断言每组金额/关键词与串行排序后全等，防止「跑得快但算错」。
3. **段 3（锁与 SQLite）**：同一临界区分别演示无锁与加锁自增；再演示默认 SQLite 连接跨线程 `ProgrammingError`，最后用 `check_same_thread=False` + `write_lock` 并发写 29 行与串行金额对账。
4. **段 4（异常隔离）**：先实跑 `map` 捕捉中断，再实跑 `as_completed` 成功 29 + 失败 3，用守恒断言收尾。
5. **段 5（GIL 与续跑）**：`count_primes` 对照串行/4 线程；`run_checkpoint` 依次完成首轮、修复补跑、零处理与指纹变更重跑四阶段，最后还原沙箱。
6. **段 6（综合与三错误）**：端到端跑完并导出 CSV 两轮比对字节；三错逐项隔离触发并给出正解 `assert`；末行 `ALL_ASSERTIONS_PASSED`。

## 七、多线程批量任务处理复杂度分析

| 操作 | 时间复杂度 | 空间复杂度 | 说明 |
|---|---|---|---|
| 任务分解 + 指纹 | `O(ΣL)` | `O(N)` | N 为任务数、L 为单文件大小；BLAKE2b 线性扫描 |
| 串行处理 | `O(N × (I/O + P))` | `O(N)` | P 为单任务解析耗时 |
| W 线程并行 I/O | `O(⌈N/W⌉ × (I/O + P))` | `O(N + W)` | 仅 I/O 等待可重叠；W 过大切换开销反升 |
| W 线程并行 CPU（GIL） | `≈ O(N × P)` | `O(N + W)` | 纯 Python 计算无法靠多线程缩短墙钟时间 |
| 无锁/加锁共享计数 | `O(N × 重复次数)` | `O(1)` | 无锁结果不可靠；加锁串行化临界区 |
| 断点续跑判定 | `O(N)` | `O(N)` | 读 `done` 表一次哈希查找；指纹变化才重跑 |
| SQLite 并发写 | `O(N)` | `O(N)` | 计算在锁外并行，写事务在锁内串行 |

## 八、实际运行结果

完整逐字输出由程序自动生成；末行 `ALL_ASSERTIONS_PASSED`。工程包 `unittest` 10 个用例全部 `OK`：

```text
..........
----------------------------------------------------------------------
Ran 10 tests in 0.520s

OK
```

主教学脚本完整实测输出：

```text
=== 段1：任务分解与串行基线 ===
演示沙箱: 8 家门店 × 4 单 = 32 个任务文件 | 只读扫描
任务指纹: BLAKE2b(digest_size=8) 例 门店01/订单_01.txt -> 0455c813326fe636
串行结果: 耗时 0.6560s | 成功 29 | 失败 3 | 漏斗守恒 True
成功订单金额合计: 506.50 元 | 失败任务: 门店02/订单_03.txt,门店05/订单_01.txt,门店07/订单_04.txt

=== 段2：ThreadPoolExecutor 并行 I/O 密集实测 ===
纯成功任务 29 个，模拟 I/O 等待 0.020s/任务 | 串行基线 0.5945s
workers= 1 | 耗时 0.5995s | 加速 0.99 倍 | 成功 29
workers= 4 | 耗时 0.1657s | 加速 3.59 倍 | 成功 29
workers= 8 | 耗时 0.0833s | 加速 7.13 倍 | 成功 29
workers=16 | 耗时 0.0431s | 加速 13.79 倍 | 成功 29
结论: I/O 等待可重叠，workers 8 加速 7.13 倍、16 加速 13.79 倍；任务数固定后收益受波次数与切换开销限制，不会无限线性放大

=== 段3：锁保护共享状态与 SQLite 并发写入 ===
无锁共享计数: 期望 87 | 实际 12 | 丢更新 75
加锁共享计数: 期望 87 | 实际 87 | 丢更新 0
跨线程共享默认 SQLite 连接: ProgrammingError: SQLite objects created in a thread can only be used in that same thread. The object was created in thr
加锁并发写 SQLite: 29 行 | 耗时 0.0335s | 金额 506.50 元 | 与串行一致 True

=== 段4：异常隔离与漏斗守恒 ===
ThreadPoolExecutor.map 未隔离: 主流程被 任务文件含损坏标记 FAIL_ME: 门店02/订单_03.txt 中断，其余结果丢失
as_completed + try/except: 耗时 0.0837s | 成功 29 | 失败 3 | 漏斗 32=29+3 -> True
失败桶明细: 门店02/订单_03.txt ValueError | 门店05/订单_01.txt ValueError | 门店07/订单_04.txt ValueError

=== 段5：CPU 密集与 GIL 实测 + 断点续跑 ===
CPU 密集(count_primes): 串行 0.0553s | 4线程 0.0565s | 加速 0.98 倍
结论: GIL 让纯 Python CPU 密集任务无法靠多线程提速（串行 0.0553s vs 4线程 0.0565s，加速 0.98 倍），额外线程切换只增加开销
断点第1轮(首次，3任务损坏): {'processed': 32, 'ok': 29, 'failed': 3, 'skipped_done': 0, 'fingerprint_updated': 0}
断点第2轮(修复后仅补3个失败): {'processed': 3, 'ok': 3, 'failed': 0, 'skipped_done': 29, 'fingerprint_updated': 0}
断点第3轮(全完成零处理): {'processed': 0, 'ok': 0, 'failed': 0, 'skipped_done': 32, 'fingerprint_updated': 0}
指纹变化重跑: {'processed': 1, 'ok': 1, 'failed': 0, 'skipped_done': 31, 'fingerprint_updated': 1} | 新词燕麦奶已索引 True

=== 段6：综合实战、安全导出与三错误隔离 ===
安全导出: 32 行 | utf-8-sig + newline='' + safe_cell | 两轮字节一致 True | 3058 字节
错误1 崩溃: ValueError: 任务文件含损坏标记 FAIL_ME: 门店02/订单_03.txt | 正解 as_completed 成功 29 失败 3
错误2 静默: 无锁计数 7 != 48（丢 41）| 正解 threading.Lock 得 48
错误3 静默: 只按 id 续跑 updated=0 新词命中=False | 正解 id+指纹 updated=1 新词命中=True
交叉对账: 并发结果与串行金额集合完全一致 | 成功 29 笔 506.50 元
ALL_ASSERTIONS_PASSED
```

## 九、多线程批量任务处理实际应用场景

- **多门店批量对账 / 报表生成**：每店一任务并行读取、汇总金额，损坏文件进失败桶并支持修复后续跑（本课直接场景）。
- **批量图片/文档预处理**：缩图、OCR、格式转换等 I/O 与等待密集任务，用 `ThreadPoolExecutor` 重叠等待，线程数按磁盘/网络吞吐调。
- **批量接口采集**：配合第 55 课超时、白名单退避与限速，用线程池控制并发度，锁保护 `robots.txt` 限速计时器与落盘。
- **与[多线程批量任务处理可衔接的本地文件索引实践](/python-algorithm/56/)联动**：把多个目录的扫描拆成任务并行产出词项，再串行或加锁批量写 SQLite 倒排表。
- **离线批处理断点保护**：长任务中途断电/崩溃后只补未完成项，`task_id` + 指纹双判据防止内容变更被漏掉。

## 十、多线程批量任务处理常见错误与解决方法

| 常见错误 | 后果 | 正确做法 |
|---|---|---|
| 用 `executor.map` 处理可能失败的任务 | 第一个异常打断主流程，其余结果丢失 | `as_completed` + 每 `Future` 单独 `try/except` |
| 共享计数器直接 `+= 1` | 读-改-写竞态，静默丢更新 | `threading.Lock` 包住整个读-改-写 |
| 锁内做文件读取/耗时解析 | 临界区过长，并行退化为串行 | 计算在锁外，只把写库放进锁内 |
| 跨线程复用默认 SQLite 连接 | `ProgrammingError: created in a different thread` | `check_same_thread=False` + 写锁，或每线程独享连接 |
| 把 CPU 密集任务塞进线程池 | GIL 限制下无加速还多切换开销 | 用 `multiprocessing` 或释放 GIL 的扩展库 |
| 断点续跑只按 `task_id` 判完成 | 文件内容变更被静默跳过 | `task_id` + `BLAKE2b` 指纹双判据 |
| 把 `status='failed'` 也当已完成 | 修复后永远不补跑 | 只有 `status='done'` 才跳过 |
| `max_workers` 盲目设很大 | 线程创建/切换开销与资源占用上升 | 按 I/O 等待占比实测 1/4/8/16 选拐点 |
| CSV 不防公式注入 | Excel 打开执行 `=SUM(...)` | `safe_cell` 前置单引号 + `utf-8-sig` + `newline=""` |
| 失败不记原因 | 事后无法区分坏文件与程序 bug | 失败桶记录 `task_id` 与 `type(e).__name__: message` |

多线程批量任务处理的价值在于把独立等待重叠，同时用失败桶与续跑守住正确性。
评估多线程批量任务处理是否健康，先看漏斗守恒与并发结果是否和串行一致。
多线程批量任务处理的写锁只保护共享状态，不包住文件解析，避免并行退化为串行。
多线程批量任务处理的线程数应实测 1、4、8、16 选拐点，而非凭经验拍脑袋。
多线程批量任务处理的断点记录必须区分完成与失败，失败任务修复后要能补跑。
多线程批量任务处理导出的结果 CSV 仍需防公式注入，并保证两次运行字节一致。
多线程批量任务处理的每个任务都要有稳定指纹，内容改写时才能触发精准重跑。

## 十一、本课重点回顾

1. 批量任务的正确粒度是「可独立失败、可独立重跑」的一个工作单元，配稳定指纹做身份证。
2. I/O 密集靠重叠等待提速；CPU 密集受 GIL 限制，多线程不提速（本课实测 0.98 倍）。
3. `as_completed` + 逐 `Future` `try/except` 是异常隔离标准姿势，漏斗 `提交 = 成功 + 失败` 必须对账。
4. 共享状态靠锁，SQLite 靠 `check_same_thread=False` + 短临界区写锁；计算在锁外、写库在锁内。
5. 断点续跑 = `task_id` 判「做没做过」+ 指纹判「内容变没变」+ 失败桶支持修复补跑。

## 十二、课后练习

1. **手算加速比**：若 29 个任务每个模拟 I/O 等待 0.03 秒，串行约 0.87 秒，8 线程理想情况约几波、多少秒？为什么实测往往略慢于理想值？
2. **手算续跑次数**：演示沙箱 32 个任务里 3 个含 `FAIL_ME`，首轮成功 29 笔合计 506.50 元；修复这 3 个损坏文件后，第二轮与第三轮续跑的 `processed / ok / skipped_done` 各是多少？
3. **改错**：把 `run_checkpoint` 的 `use_fingerprint` 关掉并改写一份已完成任务，预测 `updated` 与新词命中；把 `as_completed` 换回 `map`，预测坏任务出现时的现象。
4. **扩展实现**：给 `done` 表加 `attempts` 列，对连续失败 3 次的任务不再自动重试而转入人工复核队列，并说明它与现有 `record_failed` 的兼容方式。
5. **自测判断**（答案见下方折叠块）：① 为什么 I/O 密集多线程能提速而 CPU 密集不能？② `check_same_thread=False` 之后为什么还必须加锁？③ 只按 `task_id` 续跑在哪种真实场景下会静默产出过期结果？

<details>
1. 29 个任务 / 8 线程 = 4 波（3×8 + 5），理想 4×0.03 = 0.12 秒、约 7.25 倍；实测还有文件读取、正则、线程调度与每波长短不齐的尾延迟，因此略慢于理想值。
2. 只有 `status='done'` 的 29 个任务会被跳过；第二轮 `processed=3 / ok=3 / skipped_done=29`，全部完成后第三轮 `processed=0 / ok=0 / skipped_done=32`，与段 5 实测逐字一致。
3. `use_fingerprint=False` 时已完成任务被直接跳过，改写后的新词不会进入 `keywords`，`updated=0`；换回 `map` 后第一个 `FAIL_ME` 任务抛 `ValueError` 中断主流程，其余成功结果无法收集。
4. GIL 只允许一个线程执行 Python 字节码，但 I/O 等待期间线程会释放 GIL，其他线程可继续推进，故 I/O 密集可重叠等待；纯 Python CPU 计算全程持 GIL，4 线程与串行墙钟时间基本相同（0.0565s vs 0.0553s）。
5. 关掉线程检查只是让 SQLite 不再拒绝跨线程调用，并不保证并发事务互不冲突：多个线程同时 `INSERT`/`commit` 可能抛 `database is locked` 或让状态交错，仍须用一把写锁把写事务串行化。
6. 「同路径文件被覆盖更新」时，仅凭 `task_id` 会误判已完成而跳过，结果表保留旧金额与旧关键词；叠加 `BLAKE2b` 指纹后能发现内容变化并触发 `updated=1` 重跑，与第 56 课索引增量同一防线。
</details>


## 参考资料与实测口径

- Python 官方文档 `concurrent.futures`：https://docs.python.org/3/library/concurrent.futures.html （`ThreadPoolExecutor`、`Future.result` 与 `as_completed` 的异常语义）。
- Python 官方文档 `threading` 与 `sqlite3`：https://docs.python.org/3/library/threading.html 、https://docs.python.org/3/library/sqlite3.html （`Lock` 临界区与 `check_same_thread` 线程约束）。
- 本文全部耗时、加速比、丢更新数与断点续跑统计均为 2026-12-31 在 Python 3.13.14 上对确定性 8 门店 × 4 单演示沙箱的实测结果；单次运行存在常数波动，倍数仅供同机同口径参考。

## 常见问题 FAQ

**Q1：多线程批量任务处理什么时候能提速，什么时候不能？**
A：任务主要耗在磁盘或网络 I/O 等待时，等待期间线程释放 GIL，多线程可重叠等待，实测 8 线程加速 7.13 倍；纯 Python CPU 计算受 GIL 限制，4 线程与串行几乎一致，仅 0.98 倍。

**Q2：为什么用 as_completed 而不用 executor.map 收集结果？**
A：map 按顺序产出结果，遇到第一个坏任务抛异常就会中断整批；as_completed 按完成顺序返回 Future，逐项捕获异常放进失败桶，实测 32 个任务稳定得到 29 成功与 3 失败，漏斗守恒。

**Q3：共享计数器加 SQLite 写入为什么要配一把锁？**
A：自增「读旧值、算新值、写回」三步不是原子操作，无锁时 87 次只剩 12 次；SQLite 默认连接还禁止跨线程使用。用 check_same_thread=False 加写锁并只把写事务放进临界区，才能既安全又保留并行度。

**Q4：断点续跑只记录任务编号为什么不够？**
A：任务编号只能说明路径处理过，不能证明内容没变。文件被覆盖后沿用旧结果会静默过期；同时记录 BLAKE2b 指纹，内容变化即触发重跑，实测新词燕麦奶被正确索引，只按编号则命中为零。

## 十三、下一课预告

**第 58 课｜自动化命令行工具**：把前七课的文件批量处理、日志统计、查重、CSV/JSON 清洗、采集与并发调度整合成一个可配置、可自助使用的 `argparse` 命令行工具箱，讲清子命令、参数校验、进度反馈、退出码与帮助文档。
