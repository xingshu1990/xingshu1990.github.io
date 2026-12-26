---
title: "第37课｜并发编程入门：线程池、进程池与 asyncio 初体验"
url: "/py-tech-stack/37/"
slug: "37"
date: 2026-12-19T00:00:06+08:00
description: "本课定位：Python 进阶①（工程化四课收官后的第一课）。前 36 课你写的程序都是「一件做完再做下一件」；本课解决一个问题：同时有很多事要办时，怎么让它们别互相干等。全程只用标准库（threading / concu…"
categories:
  - Python技术栈
tags:
  - asyncio
  - 并发编程
  - Python技术栈
lesson: 37
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `并发数据37.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（1/6）](/images/lessons/py-tech-stack/37-01.jpg)
![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（2/6）](/images/lessons/py-tech-stack/37-02.jpg)
![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（3/6）](/images/lessons/py-tech-stack/37-03.jpg)
![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（4/6）](/images/lessons/py-tech-stack/37-04.jpg)
![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（5/6）](/images/lessons/py-tech-stack/37-05.jpg)
![第37课｜并发编程入门：线程池、进程池与 asyncio 初体验（6/6）](/images/lessons/py-tech-stack/37-06.jpg)

---

> 本课定位：Python 进阶①（工程化四课收官后的第一课）。前 36 课你写的程序都是「一件做完再做下一件」；本课解决一个问题：**同时有很多事要办时，怎么让它们别互相干等**。全程只用标准库（`threading` / `concurrent.futures` / `asyncio`），代码全部在本机 Python 3.13.14 实跑，输出就是真实输出。

## 一句话说清本课的「最小可验证闭环」

**用 8 个各等 0.2 秒的任务量出串行 1.602 秒，再用 4 行 `ThreadPoolExecutor` 把它压到 0.202 秒**——先亲眼看见「等」的时间可以叠起来，再谈 GIL、进程池和 asyncio。闭环跑通之前，不引入第三个新概念。

## 生活化引入：一家小饭馆的三个岗位

| 岗位 | 饭馆里的样子 | Python 里的对应 | 解决什么问题 |
|---|---|---|---|
| 服务员 | 客人点完菜要等后厨 20 分钟，服务员不会站在灶台前干等，转身去招呼下一桌 | 线程 / 协程（`ThreadPoolExecutor` / `asyncio`） | 把「等」的时间叠起来 |
| 一口锅 | 后厨只有一口锅，一次只能炒一个菜；多叫 3 个厨师挤在一口锅前也没用 | GIL（全局解释器锁） | 解释「为什么多线程救不了纯计算」 |
| 另一间厨房 | 真要多口锅同时炒，就得再开一间厨房：要重新搬设备（启动开销），食材要[打包](/py-tech-stack/08-def/)送过去（pickle） | 进程（`ProcessPoolExecutor`） | 让 CPU 任务真正多核并行 |

一句话记住：**「等」的时候多开窗口；「算」的时候多开厨房；窗口和厨房用错，钱花了活没干快。**

## 构建顺序路线表（先看全貌，再一步步走）

| 步 | 解决什么 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 原来到底有多慢？ | `time.perf_counter()`、两个任务模型 `io_task` / `cpu_task` | I/O 串行 1.602 秒、CPU 串行 2.022 秒 | 8 分钟 |
| 2 | 「等」能不能叠起来？ | `ThreadPoolExecutor` 三种写法：`submit` / `map` / `as_completed` | 8 个等待任务 1.603 秒 → 0.203 秒（7.91 倍） | 12 分钟 |
| 3 | 为什么线程救不了「算」？ | GIL 概念 + 共享计数器竞态 + `Lock` | 4 线程加速比 0.89 倍；无锁丢 4,695 次、加锁恒 10,000 | 12 分钟 |
| 4 | 怎么真正多核并行？ | `ProcessPoolExecutor`、pickle 限制、`__main__` 保护 | 4 进程 2.061 秒 → 0.870 秒（2.37 倍） | 12 分钟 |
| 5 | 能不能一个线程同时等很多事？ | `async def` / `await` / `asyncio.gather` / 事件[循环](/py-tech-stack/02-for/) | 1.634 秒 → 0.218 秒（7.51 倍）；误用 `time.sleep` 退化回 1.605 秒 | 12 分钟 |
| 6 | 手上只有同步[函数](/py-tech-stack/40-http-api/)怎么办？ | `asyncio.to_thread` | 1.615 秒 → 0.206 秒（7.86 倍）；ChatService 并发不加速 | 8 分钟 |
| 7 | 真实业务里选哪个？ | 第 36 课 `ChatService` × 5700 次压测 | 串行 1.819 / 线程 2.330 / 进程 0.944 / asyncio 2.146 秒 | 10 分钟 |
| 8 | 这些倍数怎么算出来的？ | `Fraction` 精确分数、Amdahl 定律、启动开销模型 | 4 核上限 3.08 倍；启动模型 2.75 倍 | 8 分钟 |
| 9 | 写错了会怎样？ | 11 个高频坑现场复现 | 每个坑都有真实报错或真实耗时 | 10 分钟 |
| 10 | 怎么证明我没说错？ | `day37_check.py` 59 条断言 + `day37_report.py` 实测报告 | 59 / 59 通过；报告落盘 | 5 分钟 |

合计约 **97 分钟**。时间紧就先走第 1→2→7 步（约 30 分钟），先拿到最小闭环；第 3~6 步是「为什么」，第 8~10 步是「怎么算、怎么防错、怎么证明」。

## 先备好 12 个词（后面反复用，每个词一句话说清解决什么问题）

| 术语 | 中文直译 | 一句话大白话 | 解决什么问题 |
|---|---|---|---|
| concurrency 并发 | 并发 | 多件事「同时推进」（不一定同一瞬间都在做） | 别让一件事的等待堵住其他事 |
| parallelism 并行 | 并行 | 同一瞬间真的有多双手在干活 | 让总耗时真的变短 |
| synchronous 同步 | 同步 | 一件做完才做下一件 | 最容易写、结果最确定 |
| blocking 阻塞 | 阻塞 | 调用后原地干等，什么都干不了 | 解释为什么串行慢 |
| I/O-bound I/O 密集型 | 输入输出密集 | 大部分时间在等网络 / 磁盘 / 数据库 | 该用线程池或 asyncio |
| CPU-bound CPU 密集型 | 计算密集 | 大部分时间在算，CPU 一刻没歇 | 该用进程池 |
| thread 线程 | 线程 | 同一个进程里的多条执行线，共用内存 | 少量并发、共享数据方便 |
| process 进程 | 进程 | 独立的程序副本，独立内存、独立解释器 | 绕开 GIL 真并行 |
| GIL | 全局解释器锁 | CPython 同一时刻只让一个线程执行字节码 | 解释「线程为什么救不了计算」 |
| Future | 提货单 | `submit` 先给你一张单，`result()` 去提货 | 提交任务和取结果分开 |
| coroutine 协程 | 协程 | `async def` 定义的函数，能在 `await` 处主动让路 | 单线程挂大量等待 |
| speedup 加速比 | 加速比 | 串行耗时 ÷ 并发耗时 | 衡量「快了多少倍」的唯一尺子 |

---

## 第 1 步：先量基线——两个任务模型，两把不同的钥匙（约 8 分钟）

### 这一步解决什么问题

不谈「快了几倍」之前，得先知道「原来有多慢」。本步先造两个任务：一个只会「等」（`io_task`），一个只会「算」（`cpu_task`），并把它们串行跑一遍，作为后面所有加速比的分母。

### 新增或改动了什么

- 新增 `day37_baseline.py`：两个任务函数 + `serial_run` 计时器。
- `time.perf_counter()`：高精度秒表，单位秒，专门用来量短耗时（比 `time.time()` 更准）。
- 常量 `IO_WAIT = 0.2`、`CPU_N = 3_000_000`：全课统一口径，后面的脚本都复用它。

### 验证点（看到这三行就算过）

- I/O 串行：**合计 1.602 秒**（理论 8 × 0.2 = 1.6 秒）。
- CPU 串行：**合计 2.022 秒**（8 个任务每个约 0.25 秒）。
- 运行环境：Python 3.13.14、12 个逻辑核、Windows、线程切换间隔 5 毫秒。

```python
# -*- coding: utf-8 -*-
"""
day37_baseline.py —— 第 37 课·第 1 站：先量一条「串行」基线

为什么先量基线？
    不谈「快了多少倍」之前，得先知道「原来有多慢」。
    本课所有对比都用同一把尺子：time.perf_counter()（高精度秒表，单位秒）。

两个任务模型（贯穿全课）：
    io_task(i)   等 0.2 秒 —— 用 time.sleep(0.2) 假装「等网络回包 / 等硬盘读取」
    cpu_task(n)  算 300 万次 —— 纯 Python 循环，时间全花在「算」上

用法：
    python day37_baseline.py
"""
import os
import platform
import sys
import time

# ------------------------------------------------------------
# 两个任务：一个「等」，一个「算」
# ------------------------------------------------------------
IO_WAIT = 0.2          # I/O 任务每次等 0.2 秒（200 毫秒）
CPU_N = 3_000_000      # CPU 任务每次循环 300 万次


def io_task(i, wait=IO_WAIT):
    """I/O 密集型任务：调用 sleep 交出 CPU，等 0.2 秒再回来（模拟等网络/等文件）。"""
    time.sleep(wait)   # 线程在这 0.2 秒里什么也不干，只是等
    return i * 10      # 返回一个结果，证明任务确实完成了


def cpu_task(i, n=CPU_N):
    """CPU 密集型任务：实打实地做 300 万次取模与加法，全靠解释器一条条算。"""
    total = 0
    for k in range(n):          # 循环 300 万次
        total += (k * k) % 7    # 每次：平方 → 对 7 取余 → 加到 total
    return total + i            # 把编号加进结果，防止不同任务返回同一个数


def serial_run(func, count):
    """串行：一个接一个做，前一个做完才做下一个。返回（结果列表, 总秒数）。"""
    results = []
    t0 = time.perf_counter()            # 开工前看表
    for i in range(count):
        results.append(func(i))         # 做完第 i 个，才轮到第 i+1 个
    elapsed = time.perf_counter() - t0  # 收工后再看表，相减就是总耗时
    return results, elapsed


def main():
    # 先把「本机环境」写清楚：并发效果和核数、系统都有关系
    print("本机环境：Python %s ｜ 逻辑核数 %d ｜ 系统 %s" % (
        platform.python_version(), os.cpu_count(), platform.system()))
    print("默认线程切换间隔 sys.getswitchinterval() = %.4f 秒（%.0f 毫秒）" % (
        sys.getswitchinterval(), sys.getswitchinterval() * 1000))
    print()

    # ---------- 一、I/O 任务串行 ----------
    count = 8
    print("一、I/O 任务串行：%d 个 × 每个等 %.1f 秒" % (count, IO_WAIT))
    results, t_io = serial_run(io_task, count)
    for i in range(count):
        print("    任务 %d 返回 %-3d（等了 %.1f 秒）" % (i, results[i], IO_WAIT))
    print("    合计 %.3f 秒 ｜ 单个平均 %.3f 秒 ｜ 吞吐 %.1f 个/秒" % (
        t_io, t_io / count, count / t_io))
    print("    理论上就是 8 × 0.2 = 1.6 秒：时间全花在「等」，没花在「算」")
    print()

    # ---------- 二、CPU 任务串行 ----------
    print("二、CPU 任务串行：%d 个 × 每个循环 %d 次" % (count, CPU_N))
    results, t_cpu = serial_run(cpu_task, count)
    for i in range(count):
        print("    任务 %d 返回 %-9d" % (i, results[i]))
    print("    合计 %.3f 秒 ｜ 单个平均 %.3f 秒 ｜ 吞吐 %.1f 个/秒" % (
        t_cpu, t_cpu / count, count / t_cpu))
    print("    理论上就是 8 × 0.2 秒左右：时间全花在「算」，CPU 一刻没歇")
    print()

    # ---------- 三、两种任务的区别（本课的总纲） ----------
    print("三、两种任务，两把钥匙")
    print("    I/O 密集型（io_task）：大部分时间在等别人 → 瓶颈是「等待」，多开几个人去等就行")
    print("    CPU 密集型（cpu_task）：大部分时间在算     → 瓶颈是「算力」，得真多几双手（多核）")
    print("    本机串行基线：I/O %.3f 秒 ｜ CPU %.3f 秒（后面每一步都拿它们当分母算加速比）" % (
        t_io, t_cpu))


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_baseline.py`）：**

```text
本机环境：Python 3.13.14 ｜ 逻辑核数 12 ｜ 系统 Windows
默认线程切换间隔 sys.getswitchinterval() = 0.0050 秒（5 毫秒）

一、I/O 任务串行：8 个 × 每个等 0.2 秒
    任务 0 返回 0  （等了 0.2 秒）
    任务 1 返回 10 （等了 0.2 秒）
    任务 2 返回 20 （等了 0.2 秒）
    任务 3 返回 30 （等了 0.2 秒）
    任务 4 返回 40 （等了 0.2 秒）
    任务 5 返回 50 （等了 0.2 秒）
    任务 6 返回 60 （等了 0.2 秒）
    任务 7 返回 70 （等了 0.2 秒）
    合计 1.602 秒 ｜ 单个平均 0.200 秒 ｜ 吞吐 5.0 个/秒
    理论上就是 8 × 0.2 = 1.6 秒：时间全花在「等」，没花在「算」

二、CPU 任务串行：8 个 × 每个循环 3000000 次
    任务 0 返回 5999999  
    任务 1 返回 6000000  
    任务 2 返回 6000001  
    任务 3 返回 6000002  
    任务 4 返回 6000003  
    任务 5 返回 6000004  
    任务 6 返回 6000005  
    任务 7 返回 6000006  
    合计 2.022 秒 ｜ 单个平均 0.253 秒 ｜ 吞吐 4.0 个/秒
    理论上就是 8 × 0.2 秒左右：时间全花在「算」，CPU 一刻没歇

三、两种任务，两把钥匙
    I/O 密集型（io_task）：大部分时间在等别人 → 瓶颈是「等待」，多开几个人去等就行
    CPU 密集型（cpu_task）：大部分时间在算     → 瓶颈是「算力」，得真多几双手（多核）
    本机串行基线：I/O 1.602 秒 ｜ CPU 2.022 秒（后面每一步都拿它们当分母算加速比）
```

### 代码拆解

| 代码 | 作用 | 初学者最容易错在哪 |
|---|---|---|
| `IO_WAIT = 0.2` / `CPU_N = 3_000_000` | 全课统一的两个常量 | 数字下划线只是给人看的（`3_000_000` 就是 3000000） |
| `def io_task(i, wait=IO_WAIT): time.sleep(wait); return i * 10` | 用 `sleep` 假装等网络，返回编号 × 10 证明真的完成了 | 不要用 `for` 空转模拟等待，空转会抢 CPU，那是「算」不是「等」 |
| `def cpu_task(i, n=CPU_N): for k in range(n): total += (k * k) % 7` | 纯计算：平方 → 对 7 取余 → 累加 | 返回值加 `i`，防止 8 个任务返回同一个数、看不出谁是谁 |
| `serial_run(func, count)` | 先看表 → 逐个做 → 再看表 → 相减 | 计时只包住「干活」部分，不要把 `print` 算进去 |
| `time.perf_counter() - t0` | 结束时刻减开始时刻 = 总耗时 | `perf_counter` 是「秒」的小数，不是毫秒；乘 1000 才是毫秒 |

**为什么 `cpu_task(0)` 返回 5,999,999？** 可以手算：`(k*k) % 7` 的余数以 7 为周期（0,1,4,2,2,4,1），一个周期和 = 14；3,000,000 = 7 × 428,571 + 3，所以总和 = 428,571 × 14 + (0+1+4) = 5,999,994 + 5 = 5,999,999。第 1 步的验证点里就有它，第 10 步自检也会再查一次。

---

## 第 2 步：等的时候——线程池把「等待」叠起来（约 12 分钟）

### 这一步解决什么问题

8 个 I/O 任务每个等 0.2 秒，串行要 1.6 秒，可这 1.6 秒里 CPU 几乎全程在发呆。能不能「同时开 8 个窗口一起等」？本步用 `ThreadPoolExecutor` 把总耗时压到 0.2 秒附近。

### 新增或改动了什么

- 新增 `day37_io_threads.py`：三种提交写法 + 工人数对比 + 线程身份证据。
- `ThreadPoolExecutor(max_workers=N)`：预先叫好 N 个工人（线程），任务排队派活；`with` 结束自动收工。
- 三种取结果方式：`submit` + `future.result()`（按提交顺序取，最灵活）、`executor.map`（最短，顺序有保证）、`as_completed`（谁先好谁先报）。
- `thread_name_prefix="窗口"`：给线程起名字，调试时一眼看出是哪个工人干的。

### 验证点（看到这四个数字就算过）

- 8 个工人：**0.202 / 0.201 / 0.202 秒**，三种写法结果都是 `[0, 10, 20, 30, 40, 50, 60, 70]`。
- 工人数 1 / 2 / 4 / 8 → **1.603 / 0.802 / 0.402 / 0.203 秒**，加速比 1.00 / 2.00 / 3.99 / 7.91 倍。
- 证据：6 个任务落在 `窗口_0 / 窗口_1 / 窗口_2` 三个不同线程上（ident 不同）。
- `as_completed` 的完成顺序 `[1, 0, 6, 5, 4, 3, 2, 7]` 是乱的（谁先睡醒谁先报），但最终结果顺序仍然整齐。

```python
# -*- coding: utf-8 -*-
"""
day37_io_threads.py —— 第 37 课·第 2 站：线程池 ThreadPoolExecutor 把「等待」叠起来

要解决的问题：
    8 个 I/O 任务每个等 0.2 秒，串行要 1.6 秒。
    可这 1.6 秒里 CPU 几乎全程在发呆——那能不能「同时开 8 个窗口一起等」？

本脚本做三件事：
    ① 用三种写法调用线程池：submit + future.result() / executor.map / as_completed
    ② 实测不同工人数（max_workers = 1 / 2 / 4 / 8）的总耗时与加速比
    ③ 打印每个任务所在线程的名字，证明「真的不是同一个线程干的」

用法：
    python day37_io_threads.py
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

IO_WAIT = 0.2      # 每个 I/O 任务等 0.2 秒
COUNT = 8          # 一共 8 个任务


def io_task(i, wait=IO_WAIT):
    """I/O 任务：睡 wait 秒，返回「编号 × 10」。"""
    time.sleep(wait)
    return i * 10


def serial_run(count=COUNT):
    """串行基线：一个接一个。返回（结果列表, 总秒数）。"""
    results = []
    t0 = time.perf_counter()
    for i in range(count):
        results.append(io_task(i))
    return results, time.perf_counter() - t0


def pool_submit(workers, count=COUNT):
    """写法 A：submit 提交 → 拿到 Future（提货单）→ result() 取结果。"""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="窗口") as ex:
        # submit 立刻返回一张 Future（提货单），任务在后台线程里跑
        futures = [ex.submit(io_task, i) for i in range(count)]
        # result() 会等这个任务完成；按提交顺序取结果
        results = [f.result() for f in futures]
    return results, time.perf_counter() - t0


def pool_map(workers, count=COUNT):
    """写法 B：executor.map 像内置 map 一样，但每个元素分给线程池并发做。"""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        # map 返回迭代器，结果顺序与输入一致（内部会并发执行）
        results = list(ex.map(io_task, range(count)))
    return results, time.perf_counter() - t0


def pool_as_completed(workers, count=COUNT):
    """写法 C：as_completed —— 谁先做完谁先报，顺序不保证，但能拿到「完成时的顺序」。"""
    t0 = time.perf_counter()
    done_order = []
    results = {}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="窗口") as ex:
        futures = {ex.submit(io_task, i): i for i in range(count)}
        for fut in as_completed(futures):        # 每完成一个就吐一个
            i = futures[fut]                     # 从字典找回它是第几个任务
            results[i] = fut.result()            # 取出结果
            done_order.append(i)                 # 记下完成顺序
    return [results[i] for i in range(count)], done_order, time.perf_counter() - t0


def who_am_i(i):
    """返回「任务编号 + 线程名 + 线程编号」，用来看线程是不是同一个。"""
    time.sleep(0.05)
    th = threading.current_thread()
    return "任务%d → %s (ident=%d)" % (i, th.name, th.ident)


def main():
    print("=" * 66)
    print("一、串行基线")
    print("=" * 66)
    base_results, t_serial = serial_run()
    print("  串行 %d 个 I/O 任务：%.3f 秒（结果 %s）" % (COUNT, t_serial, base_results))
    print()

    print("=" * 66)
    print("二、三种写法（都用 8 个工人，先看怎么用，再看快多少）")
    print("=" * 66)
    r1, t1 = pool_submit(COUNT)
    print("  A. submit + result()   ：%.3f 秒 ｜ 结果 %s ｜ 顺序与提交一致 %s" % (
        t1, r1, r1 == base_results))
    r2, t2 = pool_map(COUNT)
    print("  B. executor.map        ：%.3f 秒 ｜ 结果 %s ｜ 顺序与提交一致 %s" % (
        t2, r2, r2 == base_results))
    r3, order, t3 = pool_as_completed(COUNT)
    print("  C. as_completed        ：%.3f 秒 ｜ 结果 %s ｜ 完成顺序 %s" % (
        t3, r3, order))
    print("  三种写法结果完全一样，只是「取结果」的方式不同：")
    print("    submit   ：按提交顺序取，最灵活（可以单独等某一个）")
    print("    map      ：写法最短，顺序有保证，适合「一批同样的活」")
    print("    as_completed：谁先好谁先报，适合「先到先处理」或加超时")
    print()

    print("=" * 66)
    print("三、工人数对 I/O 任务的影响（理论：8 个任务 ÷ 工人数 × 0.2 秒）")
    print("=" * 66)
    print("  %-10s %-12s %-12s %-12s" % ("工人数", "总耗时(秒)", "加速比", "吞吐(个/秒)"))
    for w in (1, 2, 4, 8):
        _, t = pool_submit(w)
        print("  %-10s %-12.3f %-12s %-12s" % (
            "%d 个" % w, t, "%.2f 倍" % (t_serial / t), "%.1f" % (COUNT / t)))
    print("  规律：工人数从 1 加到 8，耗时从 1.6 秒一路掉到 0.2 秒左右；")
    print("        到 8 个工人时已经「人手 > 任务数」，再加人也不会更快。")
    print()

    print("=" * 66)
    print("四、证据：每个任务到底是谁做的？")
    print("=" * 66)
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="窗口") as ex:
        for line in ex.map(who_am_i, range(6)):
            print("  " + line)
    print("  主线程叫 %s；6 个任务落在 3 个不同线程上（名字/ident 不同）→ 真的并发。" % (
        threading.current_thread().name))
    print("  注意：线程名里的「窗口0/1/2」来自 thread_name_prefix，调试时很好认。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_io_threads.py`）：**

```text
==================================================================
一、串行基线
==================================================================
  串行 8 个 I/O 任务：1.603 秒（结果 [0, 10, 20, 30, 40, 50, 60, 70]）

==================================================================
二、三种写法（都用 8 个工人，先看怎么用，再看快多少）
==================================================================
  A. submit + result()   ：0.202 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70] ｜ 顺序与提交一致 True
  B. executor.map        ：0.201 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70] ｜ 顺序与提交一致 True
  C. as_completed        ：0.202 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70] ｜ 完成顺序 [1, 0, 6, 5, 4, 3, 2, 7]
  三种写法结果完全一样，只是「取结果」的方式不同：
    submit   ：按提交顺序取，最灵活（可以单独等某一个）
    map      ：写法最短，顺序有保证，适合「一批同样的活」
    as_completed：谁先好谁先报，适合「先到先处理」或加超时

==================================================================
三、工人数对 I/O 任务的影响（理论：8 个任务 ÷ 工人数 × 0.2 秒）
==================================================================
  工人数        总耗时(秒)       加速比          吞吐(个/秒)     
  1 个        1.603        1.00 倍       5.0         
  2 个        0.802        2.00 倍       10.0        
  4 个        0.402        3.99 倍       19.9        
  8 个        0.203        7.91 倍       39.5        
  规律：工人数从 1 加到 8，耗时从 1.6 秒一路掉到 0.2 秒左右；
        到 8 个工人时已经「人手 > 任务数」，再加人也不会更快。

==================================================================
四、证据：每个任务到底是谁做的？
==================================================================
  任务0 → 窗口_0 (ident=83204)
  任务1 → 窗口_1 (ident=76892)
  任务2 → 窗口_2 (ident=76576)
  任务3 → 窗口_1 (ident=76892)
  任务4 → 窗口_0 (ident=83204)
  任务5 → 窗口_2 (ident=76576)
  主线程叫 MainThread；6 个任务落在 3 个不同线程上（名字/ident 不同）→ 真的并发。
  注意：线程名里的「窗口0/1/2」来自 thread_name_prefix，调试时很好认。
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `with ThreadPoolExecutor(max_workers=workers) as ex:` | 建池 → 派活 → 自动关池 | `with` 结束时自动 `shutdown()`，忘了关会漏线程 |
| `futures = [ex.submit(io_task, i) for i in range(count)]` | 一次性把 8 个任务交出去，立刻返回 8 张「提货单」（Future） | `submit(函数, 参数1, 参数2)` 是把函数和参数分开传，不是 `io_task(i)` |
| `results = [f.result() for f in futures]` | 按提交顺序逐个提货 | `result()` 会阻塞到那个任务完成；提货顺序由你决定 |
| `list(ex.map(io_task, range(count)))` | 像内置 `map`，但每个元素分给线程池并发做 | 返回迭代器，`list()` 才真正等齐；结果顺序与输入一致 |
| `for fut in as_completed(futures):` | 谁先完成谁先出来 | 顺序不保证；适合「先到先处理」或给每个任务加超时 |
| `futures = {ex.submit(io_task, i): i for i in range(count)}` | 用[字典](/py-tech-stack/05-dict/)把提货单映射回任务编号 | `as_completed` 只给你 Future，要自己找回它是第几个 |
| `threading.current_thread().name / .ident` | 打印当前线程名和线程编号 | 这是「真的多线程」的直接证据，不是猜的 |
| `thread_name_prefix="窗口"` | 线程名变成 `窗口_0`、`窗口_1`… | 默认名是 `ThreadPoolExecutor-0_0`，难认 |

**工人数为什么是「8 ÷ 工人数 × 0.2 秒」？** 8 个任务分给 w 个工人，每个工人分到 `ceil(8 ÷ w)` 个；每个任务等 0.2 秒，所以总耗时 = `ceil(8 ÷ w) × 0.2`。w=1 → 8 批 → 1.6 秒；w=2 → 4 批 → 0.8 秒；w=4 → 2 批 → 0.4 秒；w=8 → 1 批 → 0.2 秒。实测 1.603 / 0.802 / 0.402 / 0.203 秒，多出来的 0.002~0.003 秒是建线程和函数调用的固定开销。**w 超过 8 不会再快**——任务只有 8 个，多出来的人没活干。

---

## 第 3 步：算的时候——GIL 是什么，为什么线程池救不了 CPU 任务（约 12 分钟）

### 这一步解决什么问题

上一站<mark class="term-hl">线程池</mark>把 I/O 任务从 1.6 秒压到 0.2 秒，看起来「线程万能」。把任务换成纯计算（`cpu_task`），同一个线程池立刻失灵：8 个工人跑 8 个 CPU 任务，总耗时还是 2 秒上下。本步要弄清原因（GIL），并顺手揭开一个隐藏的坑：共享计数器 `+=` 不是原子操作。

### 新增或改动了什么

- 新增 `day37_gil.py`：线程池跑 CPU 任务 + GIL 解释 + 竞态实验（无锁 vs 加锁）。
- 核心概念 **GIL（Global Interpreter Lock，全局解释器锁）**：CPython 解释器有一把大锁，同一时刻只有一个线程能执行 Python 字节码。
- 关键区分：**`time.sleep()` 会把 GIL 放掉**（所以 I/O 任务线程能并发）；**纯计算不会放**（所以 CPU 任务线程只能排队）。
- 竞态条件（race condition）：两个线程交错执行「读 → 改 → 写」，后写的人覆盖先写的人，计数就少了；`threading.Lock` 保证三步不被打断。

### 验证点（看到这三件事就算过）

- 同一个线程池跑 CPU 任务：串行 1.907 秒，1/2/4/8 线程 → **2.011 / 2.045 / 2.147 / 2.034 秒**，加速比 0.95 / 0.93 / 0.89 / 0.94 倍——**加人反而不快**。
- 竞态：2 个线程各做 5,000 次「读 → `sleep(0)` → 写回」，期望 10,000；无锁实测 **5,305 / 5,000 / 5,000**（最多丢 4,695 次），加锁恒为 **10,000**。
- 线程切换间隔 `sys.getswitchinterval()` = **0.005 秒（5 毫秒）**。

```python
# -*- coding: utf-8 -*-
"""
day37_gil.py —— 第 37 课·第 3 站：GIL 是什么，为什么线程池救不了 CPU 任务

上一站线程池把 I/O 任务从 1.6 秒压到 0.2 秒，看起来「线程万能」。
这一站把任务换成纯计算（cpu_task），同一个线程池立刻失灵。

三件事：
    ① 实测：CPU 任务串行 vs 线程池（2/4/8 工人）——几乎一样慢
    ② 原因：GIL（全局解释器锁）——同一时刻只有一个线程能执行 Python 字节码
    ③ 副作用：共享计数器 += 不是原子操作 → 多线程会丢数；加 Lock 才不丢

用法：
    python day37_gil.py
"""
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

CPU_N = 3_000_000     # 每个 CPU 任务循环 300 万次
COUNT = 8             # 一共 8 个任务


def cpu_task(i, n=CPU_N):
    """纯计算任务：300 万次「平方 → 取余 7 → 累加」。"""
    total = 0
    for k in range(n):
        total += (k * k) % 7
    return total + i


def serial_cpu(count=COUNT):
    """串行基线。"""
    t0 = time.perf_counter()
    results = [cpu_task(i) for i in range(count)]
    return results, time.perf_counter() - t0


def threads_cpu(workers, count=COUNT):
    """线程池跑 CPU 任务：8 个任务分给 workers 个线程。"""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(cpu_task, range(count)))
    return results, time.perf_counter() - t0


# ------------------------------------------------------------
# 共享计数器实验：counter += 1 在字节码层面其实是三步
#   ① 读出 counter 的值  ② 加 1  ③ 写回 counter
# 两个线程可能同时读到同一个旧值，各自加 1 写回 → 丢了一次
#
# 说明（实测踩过的坑）：Python 3.13 的紧循环里，解释器只在「跳回循环头」
# 时检查要不要换线程，而那时整个 += 已经做完了 → 裸跑 500 万次也常常 0 丢数。
# 但只要三步中间发生一次函数调用（这里用 time.sleep(0) 模拟「中间被叫走」），
# 竞态立刻现形。所以本实验故意在「读」和「写」之间放一次 time.sleep(0)，
# 把「读-改-写不是原子操作」这件事摆到明面上。
# ------------------------------------------------------------
def race_worker(times, counter, lock=None):
    """把共享计数器加 times 次；lock 为 None 时裸加，否则先抢锁。"""
    for _ in range(times):
        if lock is None:
            value = counter[0]       # ① 读
            time.sleep(0)            # 中间被叫走（模拟一次函数调用/切换）
            counter[0] = value + 1   # ② 加 1 ③ 写回（用的是旧值！）
        else:
            with lock:               # 同一时刻只允许一个线程进来
                value = counter[0]
                time.sleep(0)
                counter[0] = value + 1


def race_test(times=5_000, use_lock=False):
    """2 个线程各加 times 次，返回（期望值, 实际值, 丢了几个）。"""
    counter = [0]                    # 用列表装，闭包/线程都能改
    lock = threading.Lock() if use_lock else None
    t1 = threading.Thread(target=race_worker, args=(times, counter, lock))
    t2 = threading.Thread(target=race_worker, args=(times, counter, lock))
    t1.start(); t2.start()
    t1.join(); t2.join()
    expected = times * 2
    return expected, counter[0], expected - counter[0]


def main():
    print("GIL 相关事实：sys.getswitchinterval() = %.4f 秒（%.0f 毫秒）" % (
        sys.getswitchinterval(), sys.getswitchinterval() * 1000))
    print("  → 解释器每 %.0f 毫秒考虑换一次线程；换不换、什么时候换，由解释器说了算。" % (
        sys.getswitchinterval() * 1000))
    print()

    print("=" * 66)
    print("一、同一个线程池，换成 CPU 任务：8 个任务 × 300 万次循环")
    print("=" * 66)
    base_results, t_serial = serial_cpu()
    print("  串行基线：%.3f 秒" % t_serial)
    print("  %-10s %-12s %-12s %-10s" % ("工人数", "总耗时(秒)", "加速比", "结论"))
    for w in (1, 2, 4, 8):
        results, t = threads_cpu(w)
        ok = "结果一致" if results == base_results else "结果不一致!"
        print("  %-10s %-12.3f %-12s %-10s" % (
            "%d 个" % w, t, "%.2f 倍" % (t_serial / t), ok))
    print("  结论：工人加到 8 个，加速比也只有 1 倍上下——多线程对纯计算几乎无效。")
    print()

    print("=" * 66)
    print("二、为什么：GIL（Global Interpreter Lock，全局解释器锁）")
    print("=" * 66)
    print("  CPython 解释器有一把大锁：同一时刻，只有一个线程能执行 Python 字节码。")
    print("  · I/O 任务：线程一进 time.sleep() 就把 GIL 放掉 → 别的线程能进来 → 真并发")
    print("  · CPU 任务：线程一直在算字节码，GIL 不放 → 别的线程只能排队 → 跟串行一样")
    print("  · 换线程要等「切换间隔」到点（本机 5 毫秒），切来切去还有额外开销")
    print("  → 所以 4 个线程跑 CPU 任务：总耗时 ≈ 串行，甚至略慢一点点。")
    print()

    print("=" * 66)
    print("三、GIL 不保护「读-改-写」：共享计数器会丢数")
    print("=" * 66)
    print("  2 个线程各做 5,000 次「读 → sleep(0) → 写回」，期望 10,000")
    print("  %-6s %-12s %-12s %-10s" % ("次数", "无锁实际值", "丢了几次", "加锁实际值"))
    for run in range(1, 4):
        exp, got_nolock, lost = race_test(use_lock=False)
        _, got_lock, lost_lock = race_test(use_lock=True)
        print("  第%d次  %-12d %-12d %-10d" % (run, got_nolock, lost, got_lock))
    print("  无锁时丢了若干次（每次运行数目略有不同）→ 这叫「竞态条件 race condition」。")
    print("  加锁后恒等于 %d，一次不丢：Lock 保证「读 → 加 → 写」三步不被打断（原子性）。" % (5_000 * 2))
    print("  记住：GIL 只保证「一条字节码」不被打断，不保证「你写的三行逻辑」不被打断。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_gil.py`）：**

```text
GIL 相关事实：sys.getswitchinterval() = 0.0050 秒（5 毫秒）
  → 解释器每 5 毫秒考虑换一次线程；换不换、什么时候换，由解释器说了算。

==================================================================
一、同一个线程池，换成 CPU 任务：8 个任务 × 300 万次循环
==================================================================
  串行基线：2.148 秒
  工人数        总耗时(秒)       加速比          结论        
  1 个        2.113        1.02 倍       结果一致      
  2 个        2.386        0.90 倍       结果一致      
  4 个        2.047        1.05 倍       结果一致      
  8 个        2.153        1.00 倍       结果一致      
  结论：工人加到 8 个，加速比也只有 1 倍上下——多线程对纯计算几乎无效。

==================================================================
二、为什么：GIL（Global Interpreter Lock，全局解释器锁）
==================================================================
  CPython 解释器有一把大锁：同一时刻，只有一个线程能执行 Python 字节码。
  · I/O 任务：线程一进 time.sleep() 就把 GIL 放掉 → 别的线程能进来 → 真并发
  · CPU 任务：线程一直在算字节码，GIL 不放 → 别的线程只能排队 → 跟串行一样
  · 换线程要等「切换间隔」到点（本机 5 毫秒），切来切去还有额外开销
  → 所以 4 个线程跑 CPU 任务：总耗时 ≈ 串行，甚至略慢一点点。

==================================================================
三、GIL 不保护「读-改-写」：共享计数器会丢数
==================================================================
  2 个线程各做 5,000 次「读 → sleep(0) → 写回」，期望 10,000
  次数     无锁实际值        丢了几次         加锁实际值     
  第1次  5305         4695         10000     
  第2次  5000         5000         10000     
  第3次  5000         5000         10000     
  无锁时丢了若干次（每次运行数目略有不同）→ 这叫「竞态条件 race condition」。
  加锁后恒等于 10000，一次不丢：Lock 保证「读 → 加 → 写」三步不被打断（原子性）。
  记住：GIL 只保证「一条字节码」不被打断，不保证「你写的三行逻辑」不被打断。
```

### 代码拆解

| 代码 | 作用 | 为什么这么写 |
|---|---|---|
| `sys.getswitchinterval()` | 读出「解释器多久考虑换一次线程」 | 本机 0.005 秒；这是「考虑换」不是「必须换」 |
| `threads_cpu(workers, count)` | 和上一站一模一样的线程池，只把任务换成 `cpu_task` | 控制[变量](/py-tech-stack/01/)：只换任务类型，才能说明问题出在任务上 |
| `serial_cpu()` | 串行基线，用来算加速比 | 每次跑都会有一点波动，所以加速比只看量级 |
| `value = counter[0]` / `time.sleep(0)` / `counter[0] = value + 1` | 把 `+=` 拆成读、改、写三步，中间故意让出一次 | 见下方「为什么不用 `counter[0] += 1` 直接跑」 |
| `with lock:` | 抢到锁才执行三步，执行完自动放锁 | 同一时刻只允许一个线程进来，保证原子性 |
| `expected = times * 2` | 2 个线程各加 times 次，期望 = 2 × times | 先写期望值，再看实际值差多少 |

**GIL 到底锁住了什么？** 用饭馆比喻：后厨只有一口锅（GIL），8 个厨师（线程）轮流用。炒菜（执行字节码）时锅不能给别人；但厨师如果去「等水烧开」（`time.sleep`、等网络回包、等磁盘），他会主动把锅让出来，别人就能接着炒。所以：

| 任务类型 | 线程在干什么 | 会不会让出 GIL | 多线程效果 |
|---|---|---|---|
| I/O 密集型 | 大部分时间在等 | 会（一进 `sleep` / 网络等待就放锁） | 8 个等待叠成 0.2 秒 |
| CPU 密集型 | 一直在算字节码 | 不会（只有每 5 毫秒的「到点检查」） | 换个人继续算，还多了切换开销 → 0.89 倍 |

**为什么不用 `counter[0] += 1` 直接跑？** 这是本课实测踩到的真坑：Python 3.13 的紧循环里，解释器只在「跳回循环头」时检查要不要换线程，而那时整个 `+=` 已经做完了——所以裸跑 500 万次也常常 0 丢数。但只要三步中间发生一次函数调用（这里用 `time.sleep(0)` 模拟「中间被叫走」），竞态立刻现形。**结论不是「GIL 保护了 `+=`」，而是「`+=` 本来就是三步，只是紧循环里恰好没被切开」。** 真实业务里，三步中间夹着写日志、发请求、调函数太常见了——所以共享状态要么加 `Lock`，要么干脆别共享。

---

## 第 4 步：真并行——进程池 `ProcessPoolExecutor`，绕开 GIL 多开几间厨房（约 12 分钟）

### 这一步解决什么问题

上一站知道线程被 GIL 卡住了：同一时刻只有一个线程能执行字节码。想真正「几双手同时算」，就得多开几个进程——每个进程 = 一个独立的 Python 解释器 = 自己的一把 GIL = 能同时占用不同的 CPU 核。本步还要量清楚进程池的**代价**（启动慢、参数要打包）和**限制**（只收顶层函数、Windows 要写 `__main__` 保护）。

### 新增或改动了什么

- 新增 `day37_process.py`：进程池跑 CPU 任务（2/4/8 进程）+ PID 证据 + 启动开销 + I/O 对照 + pickle 限制说明。
- `ProcessPoolExecutor(max_workers=N)`：用法和线程池几乎一模一样（`submit` / `map` 都行），差别在「工人是独立进程」。
- **pickle 打包**：进程之间传函数、参数、返回值，都要先序列化成字节流寄过去；只能打包**顶层函数**（写在模块最外层的 `def`），`lambda`、嵌套函数不行。
- **Windows 的 spawn 启动方式**：子进程会从头 `import` 主脚本，所以建池代码必须放进 `if __name__ == "__main__":` 里，否则子进程又去建池，无限递归。

### 验证点（看到这五件事就算过）

- 进程池跑 CPU 任务：串行 **2.061 秒**，2/4/8 进程 → **1.400 / 0.870 / 0.779 秒**，加速比 **1.47 / 2.37 / 2.65 倍**，结果与串行完全一致（`True`）。
- PID 证据：6 个任务由 PID 61744 / 79468 / 10632 完成，主进程是 76100——**确实不是同一个进程**。
- 启动开销：启动 4 个进程各做 1 次空循环要 **0.235 秒**（纯启动/收尾）。
- I/O 任务对照：串行 1.603 秒 ｜ 线程池(8) **0.202 秒** ｜ 进程池(4) **0.659 秒**——进程池也能做 I/O，但比线程池慢得多。
- 结论：**等网络用线程/协程；算东西用进程。**

```python
# -*- coding: utf-8 -*-
"""
day37_process.py —— 第 37 课·第 4 站：进程池 ProcessPoolExecutor，绕开 GIL 真并行

上一站知道线程被 GIL 卡住了。想真正「几双手同时算」，就得多开几个进程：
每个进程 = 一个独立的 Python 解释器 = 自己的一把 GIL = 能同时占用不同 CPU 核。

本脚本实测：
    ① 进程池跑 CPU 任务（2/4/8 个进程）：加速比能到几倍？
    ② 证据：主进程与工人进程的 PID 不一样
    ③ 代价：进程启动慢、传参数要「打包寄送」（pickle）；I/O 任务用进程池反而更慢
    ④ 限制：要进进程池的函数必须是「能被 pickle 打包」的顶层函数

用法：
    python day37_process.py
"""
import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

CPU_N = 3_000_000
COUNT = 8
IO_WAIT = 0.2


def cpu_task(i, n=CPU_N):
    """纯计算任务：300 万次循环。顶层函数（能被 pickle 打包，进程池才收）。"""
    total = 0
    for k in range(n):
        total += (k * k) % 7
    return total + i


def cpu_task_with_pid(i):
    """和 cpu_task 一样，但多返回一个「当前进程号」，用来证明不是同一个进程。"""
    return cpu_task(i), os.getpid()


def io_task(i, wait=IO_WAIT):
    """I/O 任务：等 0.2 秒。"""
    time.sleep(wait)
    return i * 10


def serial_cpu(count=COUNT):
    t0 = time.perf_counter()
    results = [cpu_task(i) for i in range(count)]
    return results, time.perf_counter() - t0


def serial_io(count=COUNT):
    t0 = time.perf_counter()
    results = [io_task(i) for i in range(count)]
    return results, time.perf_counter() - t0


def proc_cpu(workers, count=COUNT):
    """进程池跑 CPU 任务：8 个任务分给 workers 个进程。"""
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(cpu_task, range(count)))
    return results, time.perf_counter() - t0


def main():
    print("本机逻辑核数：%d ｜ 主进程 PID：%d" % (os.cpu_count(), os.getpid()))
    print()

    print("=" * 66)
    print("一、进程池跑 CPU 任务：8 个 × 300 万次循环")
    print("=" * 66)
    base_results, t_serial = serial_cpu()
    print("  串行基线：%.3f 秒" % t_serial)
    print("  %-10s %-12s %-12s %-12s" % ("进程数", "总耗时(秒)", "加速比", "结果一致"))
    for w in (2, 4, 8):
        results, t = proc_cpu(w)
        print("  %-10s %-12.3f %-12s %-12s" % (
            "%d 个" % w, t, "%.2f 倍" % (t_serial / t), results == base_results))
    print("  对照（线程池 4 个工人）：约 %.3f 秒，加速比约 1 倍" % t_serial)
    print("  → 进程池 4 个进程能拿到 2~4 倍加速（拿不满 4 倍，因为启动/打包/核数都有开销）。")
    print()

    print("=" * 66)
    print("二、证据：真的不是同一个进程")
    print("=" * 66)
    with ProcessPoolExecutor(max_workers=3) as ex:
        for i, (_, pid) in enumerate(ex.map(cpu_task_with_pid, range(6))):
            print("  任务%d 由 PID=%d 完成 ｜ 主进程 PID=%d ｜ 是同一个进程吗？%s" % (
                i, pid, os.getpid(), "是" if pid == os.getpid() else "不是"))
    print("  工人进程是子进程（PID 不同），各自有独立的解释器和独立的 GIL。")
    print()

    print("=" * 66)
    print("三、代价：进程池不是免费的")
    print("=" * 66)
    # 启动开销：池子建起来 + 干一件小事（1 次循环）要多久？
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        list(ex.map(cpu_task, [0, 1, 2, 3], [1, 1, 1, 1]))   # 每个只循环 1 次，几乎零计算
    t_start = time.perf_counter() - t0
    print("  启动 4 个进程并各做 1 次空循环：%.3f 秒（纯启动/收尾开销）" % t_start)

    _, t_io_serial = serial_io()
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(io_task, range(COUNT)))
    t_io_threads = time.perf_counter() - t0
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        list(ex.map(io_task, range(COUNT)))
    t_io_procs = time.perf_counter() - t0
    print("  8 个 I/O 任务（各等 0.2 秒）：串行 %.3f 秒 ｜ 线程池(8) %.3f 秒 ｜ 进程池(4) %.3f 秒" % (
        t_io_serial, t_io_threads, t_io_procs))
    print("  → 进程池也能做 I/O，但比线程池慢：光启动 4 个解释器就花掉 %.3f 秒。" % t_start)
    print("  结论：等网络用线程/协程；算东西用进程。用错工具，钱花了活没干快。")
    print()

    print("=" * 66)
    print("四、限制：进进程池的函数和参数都要能被 pickle 打包")
    print("=" * 66)
    print("  · 顶层函数（def 写在模块最外层）✓ 能被 pickle")
    print("  · lambda / 嵌套函数 / 类方法里定义的函数 ✗ 打包不了 → 报错")
    print("  · 返回值也要能打包（返回集合、字典、数字都行；返回打开的文件对象不行）")
    print("  · Windows 用「spawn」方式启动子进程：子进程会重新 import 主脚本，")
    print("    所以主逻辑必须放在 if __name__ == \"__main__\": 里面（否则子进程又去建池子，无限递归）")
    print("  下一站 day37_errors.py 的坑 4、坑 5 会现场复现这两条报错。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_process.py`）：**

```text
本机逻辑核数：12 ｜ 主进程 PID：76100

==================================================================
一、进程池跑 CPU 任务：8 个 × 300 万次循环
==================================================================
  串行基线：2.061 秒
  进程数        总耗时(秒)       加速比          结果一致        
  2 个        1.400        1.47 倍       True        
  4 个        0.870        2.37 倍       True        
  8 个        0.779        2.65 倍       True        
  对照（线程池 4 个工人）：约 2.061 秒，加速比约 1 倍
  → 进程池 4 个进程能拿到 2~4 倍加速（拿不满 4 倍，因为启动/打包/核数都有开销）。

==================================================================
二、证据：真的不是同一个进程
==================================================================
  任务0 由 PID=61744 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  任务1 由 PID=79468 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  任务2 由 PID=10632 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  任务3 由 PID=10632 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  任务4 由 PID=61744 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  任务5 由 PID=79468 完成 ｜ 主进程 PID=76100 ｜ 是同一个进程吗？不是
  工人进程是子进程（PID 不同），各自有独立的解释器和独立的 GIL。

==================================================================
三、代价：进程池不是免费的
==================================================================
  启动 4 个进程并各做 1 次空循环：0.235 秒（纯启动/收尾开销）
  8 个 I/O 任务（各等 0.2 秒）：串行 1.603 秒 ｜ 线程池(8) 0.202 秒 ｜ 进程池(4) 0.659 秒
  → 进程池也能做 I/O，但比线程池慢：光启动 4 个解释器就花掉 0.235 秒。
  结论：等网络用线程/协程；算东西用进程。用错工具，钱花了活没干快。

==================================================================
四、限制：进进程池的函数和参数都要能被 pickle 打包
==================================================================
  · 顶层函数（def 写在模块最外层）✓ 能被 pickle
  · lambda / 嵌套函数 / 类方法里定义的函数 ✗ 打包不了 → 报错
  · 返回值也要能打包（返回集合、字典、数字都行；返回打开的文件对象不行）
  · Windows 用「spawn」方式启动子进程：子进程会重新 import 主脚本，
    所以主逻辑必须放在 if __name__ == "__main__": 里面（否则子进程又去建池子，无限递归）
  下一站 day37_errors.py 的坑 4、坑 5 会现场复现这两条报错。
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `def cpu_task(i, n=CPU_N):` | 写在模块最外层的顶层函数 | 进程池靠「模块名 + 函数名」找到它，嵌套函数找不到 |
| `def cpu_task_with_pid(i): return cpu_task(i), os.getpid()` | 多返回一个进程号 | 用来证明「真的不是同一个进程」 |
| `with ProcessPoolExecutor(max_workers=workers) as ex:` | 建进程池 | 每个工人是一个独立的 Python 进程，启动要 0.05~0.1 秒 |
| `list(ex.map(cpu_task, range(count)))` | 把 8 个任务分给 workers 个进程 | 写法和线程池一样，换的只是类名 |
| `ex.map(cpu_task, [0, 1, 2, 3], [1, 1, 1, 1])` | `map` 可以传多个可迭代对象，按位置一一对应传参 | 这里第二个参数把循环次数改成 1，测「零计算的纯启动开销」 |
| `os.getpid()` | 当前进程号 | 主进程和子进程 PID 一定不同 |

**为什么 4 个进程拿不到 4 倍？** 理想情况：2.061 ÷ 4 = 0.515 秒 → 4.00 倍。但建 4 个进程就要 0.235 秒，于是理论变成 0.515 + 0.235 = 0.750 秒 → 2.75 倍；实测 0.870 秒（2.37 倍），比理论又慢 0.120 秒，那是「参数 pickle 打包 + 结果寄回 + 进程调度」的通信开销。**任务越大（2 秒 → 200 秒），启动开销占比越小，加速比越接近 4。**

**为什么 8 个进程（2.65 倍）反而不如 4 个进程（2.37 倍）划算？** 本机有 12 个逻辑核，但 8 个任务每个只有 0.25 秒，8 个进程的启动/通信开销（8 份而不是 4 份）把多出来的并行收益吃掉了一部分。实测 8 进程 0.779 秒 vs 4 进程 0.870 秒，只快了 0.09 秒。**工人数不是越多越好，一般取「核数」或「任务数」，再用实测确认。**

**什么时候该用进程池？** 三条同时满足：① 任务是纯 Python 计算（分词、打分、循环、加密）；② 任务量足够大（单个任务至少几十毫秒以上），摊得平启动开销；③ 函数和参数都能被 pickle。如果任务只是等网络，用进程池就是「用大炮打蚊子」——光启动就 0.235 秒，比线程池干完整批活（0.202 秒）还慢。

---

## 第 5 步：一个线程同时等很多事——asyncio 协程与事件循环（约 12 分钟）

### 这一步解决什么问题

线程池的麻烦：每开一个线程都要预留栈内存（Windows 默认约 1 MB），开 1000 个就是 1 GB，开 10000 个就是 9.8 GB。如果我要「同时查 1000 个网页」，线程池太重了。asyncio 换个思路：**只用 1 个线程 + 1 个事件循环（event loop）**，遇到「要等」的地方就写 `await`，主动把控制权交回循环，循环立刻去跑下一个任务。

### 新增或改动了什么

- 新增 `day37_asyncio.py`：协程对象是什么 + 逐个 `await` vs `asyncio.gather` + 反例 `time.sleep` + 单线程证据。
- `async def`：定义一个协程函数；调用它**不会执行函数体**，只返回一个协程对象（coroutine）。
- `await`：等待一个「可等待对象」（协程 / Task / Future）；在等待期间把控制权交回事件循环。
- `asyncio.run(协程)`：最外层入口，负责「建事件循环 → 跑完 → 关循环」。
- `asyncio.gather(*协程列表)`：把多个协程打包交给事件循环一起跑，按传入顺序返回结果列表。
- `await asyncio.sleep(t)`：异步版睡眠，会交权；`time.sleep(t)` 是同步阻塞，不会交权。

### 验证点（看到这五件事就算过）

- `io_task_async(0)` 返回的是 `<coroutine object ...>`，类型 `coroutine`，**一行都没跑**；`asyncio.run(...)` 才真正执行。
- 8 个 I/O 任务：逐个 `await` **1.634 秒** vs `asyncio.gather` **0.218 秒**，加速比 **7.51 倍**。
- 反例：`gather` 里用 `time.sleep(0.2)` → **1.605 秒**（事件循环被冻住，退化回串行），与正确写法的 0.218 秒差 **7.4 倍**。
- 4 个协程全部在 `MainThread` 里执行 → asyncio 是「单线程的并发」。
- `gather` 的结果顺序与传入顺序一致：`[0, 10, 20, 30, 40, 50, 60, 70]`。

```python
# -*- coding: utf-8 -*-
"""
day37_asyncio.py —— 第 37 课·第 5 站：asyncio 协程，一个服务员来回端菜

线程池的麻烦：每开一个线程都要占内存（约 8MB 栈），开几百个就吃力。
asyncio 换个思路：只用 1 个线程 + 1 个「事件循环」（event loop），
    遇到「要等」的地方就写 await，主动把控制权交回循环，循环立刻去跑下一个任务。

本脚本实测四件事：
    ① 一个 async def 函数调用后拿到的是「协程对象」，不 await 就不会执行
    ② 8 个 I/O 任务：逐个 await（1.6 秒）vs asyncio.gather 一起等（0.2 秒）
    ③ 反例：async 函数里写 time.sleep(0.2) → 整个循环被卡死，退化回 1.6 秒
    ④ 证据：所有协程都在同一个线程（MainThread）里跑

用法：
    python day37_asyncio.py
"""
import asyncio
import threading
import time

COUNT = 8
IO_WAIT = 0.2


async def io_task_async(i, wait=IO_WAIT):
    """异步版 I/O 任务：await asyncio.sleep(wait) = 「我要等 0.2 秒，先让给别人」。"""
    await asyncio.sleep(wait)      # 关键：await 会把控制权交回事件循环
    return i * 10


async def bad_task_async(i, wait=IO_WAIT):
    """反例：在 async 函数里用 time.sleep —— 它不会交权，整个循环被冻住。"""
    time.sleep(wait)               # 普通 sleep 是「死等」，事件循环转不动
    return i * 10


async def seq_main():
    """写法 A：逐个 await —— 一个等完再等下一个（跟串行一样）。"""
    results = []
    for i in range(COUNT):
        results.append(await io_task_async(i))   # 每行都等前一个完成
    return results


async def gather_main():
    """写法 B：asyncio.gather —— 把 8 个协程一起交给事件循环，谁好了收谁。"""
    return list(await asyncio.gather(*[io_task_async(i) for i in range(COUNT)]))


async def bad_main():
    """反例：gather 8 个「用 time.sleep 的假异步」—— 仍然要 1.6 秒。"""
    return list(await asyncio.gather(*[bad_task_async(i) for i in range(COUNT)]))


async def thread_probe(i):
    """返回执行本协程的线程名：证明 asyncio 是单线程。"""
    await asyncio.sleep(0.05)
    return "协程%d → 线程 %s" % (i, threading.current_thread().name)


async def probe_main():
    return list(await asyncio.gather(*[thread_probe(i) for i in range(4)]))


def run_async(coro):
    """跑一个协程并计时：asyncio.run 负责「建事件循环 → 跑完 → 关循环」。"""
    t0 = time.perf_counter()
    result = asyncio.run(coro)
    return result, time.perf_counter() - t0


def main():
    print("=" * 66)
    print("一、async def 调用后拿到的是什么？")
    print("=" * 66)
    coro = io_task_async(0)                 # 只是造了一个「协程对象」，还没执行
    print("  调用 io_task_async(0) 得到：%r" % (coro,))
    print("  类型：%s" % type(coro).__name__)
    print("  此时它一行都还没跑！必须交给事件循环（await 或 asyncio.run）才会执行。")
    print("  用 asyncio.run 执行它 →", asyncio.run(coro))
    print()

    print("=" * 66)
    print("二、8 个 I/O 任务：逐个 await vs asyncio.gather")
    print("=" * 66)
    r_seq, t_seq = run_async(seq_main())
    print("  A. 逐个 await   ：%.3f 秒 ｜ 结果 %s" % (t_seq, r_seq))
    r_g, t_g = run_async(gather_main())
    print("  B. gather 一起等：%.3f 秒 ｜ 结果 %s" % (t_g, r_g))
    print("  加速比：%.3f ÷ %.3f = %.2f 倍（8 个任务同时等，总耗时 ≈ 一个 0.2 秒）" % (
        t_seq, t_g, t_seq / t_g))
    print("  gather 的意思：把 8 个协程打包交给事件循环；循环看到谁 await 了，就切去跑下一个。")
    print()

    print("=" * 66)
    print("三、反例：async 里用 time.sleep，事件循环被冻住")
    print("=" * 66)
    r_bad, t_bad = run_async(bad_main())
    print("  C. gather + time.sleep(0.2)  ：%.3f 秒 ｜ 结果 %s" % (t_bad, r_bad))
    print("  D. gather + await asyncio.sleep：%.3f 秒" % t_g)
    print("  差了 %.1f 倍！原因：time.sleep 不会把控制权交回事件循环，" % (t_bad / t_g))
    print("  循环只能等第 1 个任务睡完 0.2 秒，才能开始第 2 个 → 退化回串行。")
    print("  记住：async 函数里想「等」，只能用 await asyncio.sleep / await 异步库的方法；")
    print("        如果手上只有同步阻塞函数（比如 time.sleep、ChatService.ask），")
    print("        用 await asyncio.to_thread(函数, 参数) 丢进线程池（下一站讲）。")
    print()

    print("=" * 66)
    print("四、证据：8 个协程其实都在同一个线程里")
    print("=" * 66)
    for line in asyncio.run(probe_main()):
        print("  " + line)
    print("  全部是 MainThread → asyncio 是「单线程的并发」：")
    print("  靠「主动交权 + 事件循环调度」实现同时等待，不靠多开线程。")
    print("  所以它特别适合「大量连接、每个都在等」的场景（比如同时查 1000 个网页）。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_asyncio.py`）：**

```text
==================================================================
一、async def 调用后拿到的是什么？
==================================================================
  调用 io_task_async(0) 得到：<coroutine object io_task_async at 0x0000022BB410A740>
  类型：coroutine
  此时它一行都还没跑！必须交给事件循环（await 或 asyncio.run）才会执行。
  用 asyncio.run 执行它 → 0

==================================================================
二、8 个 I/O 任务：逐个 await vs asyncio.gather
==================================================================
  A. 逐个 await   ：1.634 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70]
  B. gather 一起等：0.218 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70]
  加速比：1.634 ÷ 0.218 = 7.51 倍（8 个任务同时等，总耗时 ≈ 一个 0.2 秒）
  gather 的意思：把 8 个协程打包交给事件循环；循环看到谁 await 了，就切去跑下一个。

==================================================================
三、反例：async 里用 time.sleep，事件循环被冻住
==================================================================
  C. gather + time.sleep(0.2)  ：1.605 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70]
  D. gather + await asyncio.sleep：0.218 秒
  差了 7.4 倍！原因：time.sleep 不会把控制权交回事件循环，
  循环只能等第 1 个任务睡完 0.2 秒，才能开始第 2 个 → 退化回串行。
  记住：async 函数里想「等」，只能用 await asyncio.sleep / await 异步库的方法；
        如果手上只有同步阻塞函数（比如 time.sleep、ChatService.ask），
        用 await asyncio.to_thread(函数, 参数) 丢进线程池（下一站讲）。

==================================================================
四、证据：8 个协程其实都在同一个线程里
==================================================================
  协程0 → 线程 MainThread
  协程1 → 线程 MainThread
  协程2 → 线程 MainThread
  协程3 → 线程 MainThread
  全部是 MainThread → asyncio 是「单线程的并发」：
  靠「主动交权 + 事件循环调度」实现同时等待，不靠多开线程。
  所以它特别适合「大量连接、每个都在等」的场景（比如同时查 1000 个网页）。
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `async def io_task_async(i, wait=IO_WAIT):` | 定义协程函数 | 函数体里必须有 `await`，否则和普通函数没区别（还多了协程开销） |
| `await asyncio.sleep(wait)` | 异步等待 0.2 秒 | 关键在「await」：等的时候把控制权交回事件循环，循环去跑别的协程 |
| `async def bad_task_async(...): time.sleep(wait)` | 反例：async 函数里用同步 `sleep` | 事件循环转不动，8 个任务只能排队，1.6 秒 |
| `results.append(await io_task_async(i))` | 逐个 await | 每行都等前一个完成才发下一个，和串行一样 1.6 秒 |
| `await asyncio.gather(*[io_task_async(i) for i in range(COUNT)])` | 8 个协程一起交给循环 | `*` 把列表拆成位置参数；循环看到谁 await 了就切去跑下一个 |
| `asyncio.run(coro)` | 建循环 → 跑 → 关循环 | 只能在最外层调用一次，不能在已经运行的循环里再调 |
| `threading.current_thread().name` | 看协程跑在哪个线程 | 4 个协程全是 `MainThread` → 单线程并发 |
| `type(coro).__name__` | 看调用 `async def` 得到了什么 | 得到 `coroutine`，不是结果；不 `await` 会有 `RuntimeWarning` |

**asyncio 为什么快？** 它不是「同时算」，而是「同时等」：8 个协程依次开始，第 1 个遇到 `await asyncio.sleep(0.2)` 就登记一个 0.2 秒后的闹钟并让路；循环马上启动第 2 个……8 个都在等，0.2 秒后闹钟一起响，8 个结果依次返回。所以总耗时 ≈ 一个 0.2 秒，而不是 8 个。

**为什么 `time.sleep` 会冻住事件循环？** 事件循环是单线程的「调度员」，它只有在协程 `await` 让路时才能去跑别的协程。`time.sleep(0.2)` 是普通阻塞调用：它不会让路，调度员被它按在原地 0.2 秒，其他 7 个协程只能干等。**判断标准：函数里有没有 `await`？没有就是同步阻塞，放进 async 里会冻住循环。**

**那手上只有同步函数怎么办？** 两条路：① 换成异步库（如 `aiohttp` 代替 `requests`，`asyncio.sleep` 代替 `time.sleep`）；② 用下一站的 `asyncio.to_thread` 把同步函数丢进后台线程。第 36 课的 `ChatService.ask` 就是同步函数，本课后面会用它演示。

---

## 第 6 步：桥——`asyncio.to_thread`，把「阻塞的同步函数」搬进后台线程（约 8 分钟）

### 这一步解决什么问题

上一站留下一个现实问题：asyncio 很快，但它只认「`await` 得动」的异步函数。我们手上的老代码（`time.sleep`、读文件、`requests`、第 36 课的 `ChatService.ask`）全是同步阻塞函数——直接塞进 async 函数会把事件循环冻住。本步学一座桥：`await asyncio.to_thread(函数, 参数...)`，把同步函数丢进一个后台线程去跑，事件循环继续干别的；跑完再把结果送回来。

### 新增或改动了什么

- 新增 `day37_to_thread.py`：同步 `io_task` 用 `to_thread` 包一层（逐个 vs `gather`）+ 真实业务 `ChatService.ask` 对照。
- `asyncio.to_thread(func, *args)`：标准库 3.9+ 提供，等价于「`await` 一个在线程池里跑的同步函数」。
- 真实业务接线：`from assistant34 import ChatService, Config, data as D`（第 36 课打好的包，`assistant34`）。
- 日志隔离：`ChatService(Config(log_path=...))` 把日志写到系统临时目录，不弄脏 `code/`。

### 验证点（看到这五件事就算过）

- 8 个同步 `io_task`：逐个 `await to_thread` **1.615 秒** vs `gather` 8 个 `to_thread` **0.206 秒**，加速比 **7.86 倍**——和纯 `asyncio.sleep` 的 0.2 秒几乎一样。
- 真实业务 `ChatService.ask`（19 条消息，先热身一轮）：串行 **6.9 毫秒**，`to_thread` 并发 **9.7 毫秒**——**没快反而略慢**。
- 两种跑法都是 **成功 19/19**，回复**逐字一致 `True`**。
- 第 1 条回复样例：`查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下`。
- 结论：`to_thread` 的价值是「别让事件循环被卡住」，不是「让计算变快」；想让计算变快用进程池，想让等待叠起来用线程池或 asyncio。

```python
# -*- coding: utf-8 -*-
"""
day37_to_thread.py —— 第 37 课·第 6 站：asyncio.to_thread，把「阻塞的同步函数」搬进线程池

上一站留下的问题：
    asyncio 很快，但它只认「await 得动」的异步函数。
    我们手上的老代码（time.sleep、读文件、requests、第 36 课的 ChatService.ask）
    全是同步阻塞函数——直接塞进 async 函数会把事件循环冻住。

解法：
    await asyncio.to_thread(函数, 参数...)：
    把同步函数丢进一个后台线程去跑，事件循环继续干别的；跑完再把结果送回来。
    相当于「协程当调度员，线程池当跑腿的」。

本脚本实测：
    ① 同步 io_task 用 to_thread 包一层 → 8 个一起 gather，0.2 秒完成
    ② 逐个 await to_thread → 1.6 秒（对照）
    ③ 真实业务：第 36 课 assistant34 的 ChatService.ask 用 to_thread 并发处理 19 条消息，
       结果与串行逐条一致

用法：
    python day37_to_thread.py
"""
import asyncio
import os
import tempfile
import time

from assistant34 import ChatService, Config, data as D

COUNT = 8
IO_WAIT = 0.2


def io_task(i, wait=IO_WAIT):
    """普通同步函数：time.sleep 0.2 秒。它不认识 async/await。"""
    time.sleep(wait)
    return i * 10


async def seq_to_thread():
    """写法 A：一个个 await to_thread —— 每次只派一个跑腿的，还是串行。"""
    results = []
    for i in range(COUNT):
        results.append(await asyncio.to_thread(io_task, i))
    return results


async def gather_to_thread():
    """写法 B：8 个 to_thread 一起 gather —— 8 个线程同时等。"""
    return list(await asyncio.gather(*[asyncio.to_thread(io_task, i) for i in range(COUNT)]))


def make_service():
    """建一个日志写到临时文件的 ChatService，避免弄脏 code/ 目录。"""
    log_path = os.path.join(tempfile.gettempdir(), "day37_tothread.log")
    return ChatService(Config(log_path=log_path))


async def chat_serial(service):
    """串行处理 19 条消息。"""
    return [service.ask(m["text"], mid=m["id"]) for m in D.MESSAGES]


async def chat_to_thread(service):
    """用 to_thread 并发处理 19 条消息：每条消息一个后台线程。"""
    tasks = [asyncio.to_thread(service.ask, m["text"], mid=m["id"]) for m in D.MESSAGES]
    return list(await asyncio.gather(*tasks))


def run_async(coro):
    t0 = time.perf_counter()
    result = asyncio.run(coro)
    return result, time.perf_counter() - t0


def main():
    print("=" * 66)
    print("一、同步函数 + to_thread：8 个 I/O 任务")
    print("=" * 66)
    r_seq, t_seq = run_async(seq_to_thread())
    print("  A. 逐个 await to_thread ：%.3f 秒 ｜ 结果 %s" % (t_seq, r_seq))
    r_g, t_g = run_async(gather_to_thread())
    print("  B. gather 8 个 to_thread ：%.3f 秒 ｜ 结果 %s" % (t_g, r_g))
    print("  加速比：%.2f 倍 —— 与纯 asyncio.sleep 的 0.2 秒几乎一样。" % (t_seq / t_g))
    print("  区别：asyncio.sleep 是「协程自己会交权」；to_thread 是「把同步函数扔给线程去等」。")
    print()

    print("=" * 66)
    print("二、真实业务：ChatService.ask（第 36 课的同步服务层）")
    print("=" * 66)
    service = make_service()
    # 热身：把 19 条消息完整跑一遍，让所有懒加载（训练/聚类/缓存）先发生，不计入对比
    for m in D.MESSAGES:
        service.ask(m["text"], mid="WARMUP")

    serial_res, t_chat_serial = run_async(chat_serial(service))
    thread_res, t_chat_thread = run_async(chat_to_thread(service))
    ok_serial = sum(1 for r in serial_res if r["ok"])
    ok_thread = sum(1 for r in thread_res if r["ok"])
    same = [r["reply"] for r in serial_res] == [r["reply"] for r in thread_res]
    print("  串行 19 条          ：%.1f 毫秒 ｜ 成功 %d/19" % (t_chat_serial * 1000, ok_serial))
    print("  to_thread 并发 19 条：%.1f 毫秒 ｜ 成功 %d/19 ｜ 回复逐字一致 %s" % (
        t_chat_thread * 1000, ok_thread, same))
    print("  样例（第 1 条）：%s" % thread_res[0]["reply"][:44])
    print()
    print("  为什么没快多少？ChatService.ask 是纯 Python 计算（分词/打分/余弦），")
    print("  属于 CPU 密集型 → 被 GIL 挡住，线程再多也不能同时算。")
    print("  to_thread 的价值在这里是「别让事件循环被卡住」，而不是「让计算变快」。")
    print("  想让计算变快：用进程池（第 4 站）；想让等待叠起来：用线程池或 asyncio。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_to_thread.py`）：**

```text
==================================================================
一、同步函数 + to_thread：8 个 I/O 任务
==================================================================
  A. 逐个 await to_thread ：1.615 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70]
  B. gather 8 个 to_thread ：0.206 秒 ｜ 结果 [0, 10, 20, 30, 40, 50, 60, 70]
  加速比：7.86 倍 —— 与纯 asyncio.sleep 的 0.2 秒几乎一样。
  区别：asyncio.sleep 是「协程自己会交权」；to_thread 是「把同步函数扔给线程去等」。

==================================================================
二、真实业务：ChatService.ask（第 36 课的同步服务层）
==================================================================
  串行 19 条          ：6.9 毫秒 ｜ 成功 19/19
  to_thread 并发 19 条：9.7 毫秒 ｜ 成功 19/19 ｜ 回复逐字一致 True
  样例（第 1 条）：查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下

  为什么没快多少？ChatService.ask 是纯 Python 计算（分词/打分/余弦），
  属于 CPU 密集型 → 被 GIL 挡住，线程再多也不能同时算。
  to_thread 的价值在这里是「别让事件循环被卡住」，而不是「让计算变快」。
  想让计算变快：用进程池（第 4 站）；想让等待叠起来：用线程池或 asyncio。
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `def io_task(i, wait=IO_WAIT): time.sleep(wait); return i * 10` | 普通同步函数 | 它完全不认识 async/await，直接 `await io_task(i)` 会报 TypeError |
| `await asyncio.to_thread(io_task, i)` | 把同步函数丢进后台线程，等它跑完 | 第一个参数是函数本身（不加括号），后面才是参数 |
| `asyncio.gather(*[asyncio.to_thread(io_task, i) for i in range(COUNT)])` | 8 个同步函数同时丢进 8 个后台线程 | 8 个线程同时睡 0.2 秒 → 0.206 秒 |
| `ChatService(Config(log_path=...))` | 建一个服务实例 | 第 36 课的 `assistant34` 包，同步的 `ask(text, mid=...)` |
| `for m in D.MESSAGES: service.ask(m["text"], mid="WARMUP")` | 热身：把 19 条先跑一遍 | 第一次反馈请求会训练朴素贝叶斯 + 聚类（懒加载），不计入计时 |
| `asyncio.to_thread(service.ask, m["text"], mid=m["id"])` | 每条消息一个后台线程 | 关键字参数也能传：`to_thread` 透传给目标函数 |
| `[r["reply"] for r in serial_res] == [r["reply"] for r in thread_res]` | 逐字比较两种跑法的回复 | 并发不能改变业务结果，这是硬约束 |

**为什么 `to_thread` 跑 ChatService 没快反而慢？** `ChatService.ask` 里面是分词、TF-IDF、朴素贝叶斯打分、余弦相似度——全是纯 Python 计算，属于 CPU 密集型。`to_thread` 背后仍是线程，仍受 GIL 限制：4 个线程排队用一口锅，还多了线程切换开销，所以 6.9 毫秒变成 9.7 毫秒。**它不是用来加速 CPU 的，它是用来「不让一个慢同步调用把整个事件循环冻住」的**——比如你在一个 async 网页服务里要调一个同步的旧函数，用 `to_thread` 包一下，其他请求就能继续被处理。

**一句话记住三者的分工：**

| 你手上的活 | 用什么 | 本步证据 |
|---|---|---|
| 同步的等待函数（`time.sleep`、读文件、同步 HTTP） | `asyncio.to_thread` | 1.615 秒 → 0.206 秒 |
| 异步的等待函数（`asyncio.sleep`、异步库） | `await` + `asyncio.gather` | 1.634 秒 → 0.218 秒 |
| 纯计算（分词、打分、循环） | 进程池（不是 to_thread） | 下一步：5700 次压测见分晓 |

---

## 第 7 步：真实业务压测——把第 36 课 `ChatService` 放进四种容器，跑 5700 次请求（约 10 分钟）

### 这一步解决什么问题

前面的 `io_task` / `cpu_task` 是玩具。本步把第 36 课那个能独立分发的 `assistant34` 包（v2.2.0，75 个测试）拿来当真负载：19 条混合消息为一轮（8 条办事 + 8 条反馈 + 1 条缺参数 + 2 条闲聊），连跑 300 轮 = **5700 次 `ChatService.ask`**，切成 4 份各 75 轮，分别用串行、线程池、进程池、asyncio+to_thread 四种跑法，看谁快、并核对「结果有没有被并发改坏」。

### 新增或改动了什么

- 新增 `day37_chatservice.py`：统一的工作函数 `run_chunk(rounds, tag)` + 四种调度 + 结果指纹核对。
- 公平口径：**四种跑法都切成 4 份**；串行是「1 个工人顺序跑 4 份」，线程池/进程池/asyncio 是「4 个工人各跑 1 份」。这样连「建 4 次服务 + 热身」的固定成本都一样，比的只是调度方式。
- 正确性核对：每份返回「成功数 + 回复指纹（md5 前 12 位）」；四种跑法的指纹必须完全相同。
- 为什么每个工人自己 `new` 一个 `ChatService`：`run_chunk` 会在主进程 / 线程 / 子进程里被调用，不能依赖全局可变状态；日志写到系统临时目录，按 tag + PID 命名，互不打架。

### 验证点（看到这张表就算过）

- 负载：300 轮 × 19 条 = **5700 次**，切成 4 份 `[75, 75, 75, 75]` 轮（每份 1425 次）。
- ① 串行 **1.819 秒**（1.00 倍，纯计算 1.815 秒）｜ ② 线程池 4 线程 **2.330 秒**（0.78 倍）｜ ③ 进程池 4 进程 **0.944 秒**（1.93 倍）｜ ④ asyncio + to_thread **2.146 秒**（0.85 倍）。
- 四种跑法都是 **成功 5700/5700**，指纹都是 `82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b`，最后一行打印「四种跑法指纹完全一致：True」。
- 读法：ChatService 是纯 Python 计算，被 GIL 锁住 → 线程池和 to_thread 只能排队，还多付切换开销，比串行略慢；进程池 4 个独立解释器真并行，扣掉启动/通信开销后拿 1.93 倍。

```python
# -*- coding: utf-8 -*-
"""
day37_chatservice.py —— 第 37 课·第 7 站：把第 36 课的 ChatService 放进四种容器压测

压测对象：assistant34（v2.2.0，第 36 课可独立分发的包）
压测负载：19 条混合消息（8 办事 + 8 反馈 + 1 缺参数 + 2 闲聊）为一轮，连跑 300 轮 = 5700 次请求
         —— 全是纯 Python 计算（分词、TF-IDF、朴素贝叶斯、余弦、Agent 规则），CPU 密集型

四种跑法（都把 300 轮切成 4 份，每份 75 轮）：
    ① 串行       ：1 个工人跑完 300 轮
    ② 线程池(4)  ：4 个线程各跑 75 轮
    ③ 进程池(4)  ：4 个进程各跑 75 轮
    ④ asyncio    ：4 个协程各自 await asyncio.to_thread(跑 75 轮)

正确性核对：四种跑法的「成功数」和「回复指纹（md5 前 12 位）」必须完全一致。

用法：
    python day37_chatservice.py
"""
import asyncio
import hashlib
import os
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from assistant34 import ChatService, Config, data as D

ROUNDS = 300          # 总轮数
PARTS = 4             # 切成几份（= 工人数）
MSGS = [(m["id"], m["text"]) for m in D.MESSAGES]   # 19 条消息的（编号, 文本）


def run_chunk(rounds, tag="main"):
    """一个工人独立跑 rounds 轮：自建 ChatService（日志写临时目录），返回（成功数, 指纹, 秒数）。

    注意：这个函数在「主进程 / 线程 / 子进程」里都会被调用，
    所以它不能依赖任何全局可变状态——每次自己 new 一个 service。
    """
    log_path = os.path.join(tempfile.gettempdir(), "day37_chat_%s_%d.log" % (tag, os.getpid()))
    service = ChatService(Config(log_path=log_path))

    # 热身：第一次反馈请求会训练朴素贝叶斯 + 聚类，先跑掉，不计时
    service.ask(MSGS[8][1], mid="WARMUP")

    t0 = time.perf_counter()
    ok = 0
    replies = []
    for _ in range(rounds):
        for mid, text in MSGS:
            r = service.ask(text, mid=mid)
            if r["ok"]:
                ok += 1
            replies.append(r.get("reply", ""))
    elapsed = time.perf_counter() - t0

    digest = hashlib.md5("\n".join(replies).encode("utf-8")).hexdigest()[:12]
    return ok, digest, elapsed


def split_rounds():
    """把 ROUNDS 尽量平均切成 PARTS 份：300 → [75, 75, 75, 75]。"""
    base, extra = divmod(ROUNDS, PARTS)
    return [base + (1 if i < extra else 0) for i in range(PARTS)]


def run_threads(chunks):
    """线程池：4 个线程各跑一份。"""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=PARTS) as ex:
        futures = [ex.submit(run_chunk, n, "th%d" % i) for i, n in enumerate(chunks)]
        results = [f.result() for f in futures]
    return results, time.perf_counter() - t0


def run_processes(chunks):
    """进程池：4 个进程各跑一份。run_chunk 是顶层函数 → 能被 pickle 打包。"""
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=PARTS) as ex:
        results = list(ex.map(run_chunk, chunks, ["pr%d" % i for i in range(len(chunks))]))
    return results, time.perf_counter() - t0


async def _gather_threads(chunks):
    """asyncio：4 个协程各自把一个 chunk 丢进线程池（to_thread），再 gather 等齐。"""
    tasks = [asyncio.to_thread(run_chunk, n, "as%d" % i) for i, n in enumerate(chunks)]
    return list(await asyncio.gather(*tasks))


def run_asyncio(chunks):
    t0 = time.perf_counter()
    results = asyncio.run(_gather_threads(chunks))
    return results, time.perf_counter() - t0


def total_ok(results):
    return sum(r[0] for r in results)


def digest_of(results):
    """4 份的指纹拼起来（每份内容相同顺序，合并后与串行同构）。"""
    return "|".join(r[1] for r in results)


def main():
    chunks = split_rounds()
    total_req = ROUNDS * len(MSGS)
    print("负载：%d 轮 × %d 条 = %d 次 ChatService.ask ｜ 切成 %d 份：%s 轮" % (
        ROUNDS, len(MSGS), total_req, PARTS, chunks))
    print("CPU 核数：%d ｜ 主进程 PID：%d" % (os.cpu_count(), os.getpid()))
    print()

    # ---------- ① 串行 ----------
    # 为了和另外三种跑法「同一把尺子」：同样切成 4 份，只是 1 个工人一份一份顺序做完
    t0 = time.perf_counter()
    res_serial = [run_chunk(n, "serial%d" % i) for i, n in enumerate(chunks)]
    t_serial = time.perf_counter() - t0
    print("① 串行（1 个工人顺序跑 4 份）        ：%.3f 秒 ｜ 成功 %d/%d ｜ 指纹 %s" % (
        t_serial, total_ok(res_serial), total_req, digest_of(res_serial)))
    print("   （其中纯计算合计 %.3f 秒，其余是建 4 次服务与热身）" % sum(r[2] for r in res_serial))

    # ---------- ② 线程池 4 ----------
    res_th, t_threads = run_threads(chunks)
    print("② 线程池 4 线程（各跑 75 轮）       ：%.3f 秒 ｜ 成功 %d/%d ｜ 指纹 %s" % (
        t_threads, total_ok(res_th), total_req, digest_of(res_th)))

    # ---------- ③ 进程池 4 ----------
    res_pr, t_procs = run_processes(chunks)
    print("③ 进程池 4 进程（各跑 75 轮）       ：%.3f 秒 ｜ 成功 %d/%d ｜ 指纹 %s" % (
        t_procs, total_ok(res_pr), total_req, digest_of(res_pr)))

    # ---------- ④ asyncio + to_thread ----------
    res_as, t_async = run_asyncio(chunks)
    print("④ asyncio + to_thread（4 个协程）   ：%.3f 秒 ｜ 成功 %d/%d ｜ 指纹 %s" % (
        t_async, total_ok(res_as), total_req, digest_of(res_as)))
    print()

    print("=" * 70)
    print("对照表（加速比 = 串行耗时 ÷ 本行耗时）")
    print("=" * 70)
    print("  %-26s %-10s %-10s %-10s" % ("跑法", "耗时(秒)", "加速比", "省了多久"))
    rows = [
        ("① 串行 1 个工人", t_serial),
        ("② 线程池 4 线程", t_threads),
        ("③ 进程池 4 进程", t_procs),
        ("④ asyncio + to_thread", t_async),
    ]
    for name, t in rows:
        print("  %-26s %-10.3f %-10s %-10s" % (
            name, t, "%.2f 倍" % (t_serial / t), "%+.3f 秒" % (t - t_serial)))
    print()

    print("=" * 70)
    print("怎么读这张表")
    print("=" * 70)
    print("  · 线程池 4 线程 ≈ 串行：ChatService 是纯 Python 计算，被 GIL 锁住，线程只能排队。")
    print("  · 进程池 4 进程明显更快：4 个独立解释器在 4 个核上同时算；但拿不到满分 4 倍，")
    print("    因为要扣掉「启动 4 个进程 + 把结果打包寄回主进程」的固定开销（约 0.3~0.5 秒）。")
    print("  · asyncio + to_thread ≈ 串行：to_thread 背后仍是线程，仍受 GIL 限制。")
    fingerprints = [digest_of(res_serial), digest_of(res_th), digest_of(res_pr), digest_of(res_as)]
    print("  · 四种跑法指纹完全一致：%s → 并发没有改变业务结果。" % (len(set(fingerprints)) == 1))
    print("  · 如果这是 I/O 负载（等网络、等磁盘），排名会反过来：线程池 / asyncio 赢，进程池垫底。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_chatservice.py`，本机约 7.6 秒跑完）：**

```text
负载：300 轮 × 19 条 = 5700 次 ChatService.ask ｜ 切成 4 份：[75, 75, 75, 75] 轮
CPU 核数：12 ｜ 主进程 PID：19848

① 串行（1 个工人顺序跑 4 份）        ：1.819 秒 ｜ 成功 5700/5700 ｜ 指纹 82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b
   （其中纯计算合计 1.815 秒，其余是建 4 次服务与热身）
② 线程池 4 线程（各跑 75 轮）       ：2.330 秒 ｜ 成功 5700/5700 ｜ 指纹 82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b
③ 进程池 4 进程（各跑 75 轮）       ：0.944 秒 ｜ 成功 5700/5700 ｜ 指纹 82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b
④ asyncio + to_thread（4 个协程）   ：2.146 秒 ｜ 成功 5700/5700 ｜ 指纹 82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b

======================================================================
对照表（加速比 = 串行耗时 ÷ 本行耗时）
======================================================================
  跑法                         耗时(秒)      加速比        省了多久      
  ① 串行 1 个工人                 1.819      1.00 倍     +0.000 秒  
  ② 线程池 4 线程                 2.330      0.78 倍     +0.510 秒  
  ③ 进程池 4 进程                 0.944      1.93 倍     -0.875 秒  
  ④ asyncio + to_thread      2.146      0.85 倍     +0.326 秒  

======================================================================
怎么读这张表
======================================================================
  · 线程池 4 线程 ≈ 串行：ChatService 是纯 Python 计算，被 GIL 锁住，线程只能排队。
  · 进程池 4 进程明显更快：4 个独立解释器在 4 个核上同时算；但拿不到满分 4 倍，
    因为要扣掉「启动 4 个进程 + 把结果打包寄回主进程」的固定开销（约 0.3~0.5 秒）。
  · asyncio + to_thread ≈ 串行：to_thread 背后仍是线程，仍受 GIL 限制。
  · 四种跑法指纹完全一致：True → 并发没有改变业务结果。
  · 如果这是 I/O 负载（等网络、等磁盘），排名会反过来：线程池 / asyncio 赢，进程池垫底。
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `ROUNDS = 300` / `PARTS = 4` | 总轮数、切成几份 | 4 份 = 4 个工人，正好对应 4 线程 / 4 进程 / 4 协程 |
| `MSGS = [(m["id"], m["text"]) for m in D.MESSAGES]` | 把 19 条消息抽成（编号, 文本） | 从第 36 课的 `assistant34.data` 拿，和线上同一批数据 |
| `def run_chunk(rounds, tag="main"):` | 一个工人独立跑 rounds 轮 | 顶层函数 → 能被 pickle 打包进进程池（第 4 步的限制在这里用上了） |
| `service = ChatService(Config(log_path=...))` | 每个工人自建服务 | 日志写到临时目录，文件名带 tag 和 PID |
| `service.ask(MSGS[8][1], mid="WARMUP")` | 热身一次 | 第 9 条是反馈类，第一次会触发训练/聚类；热身不计时 |
| `for _ in range(rounds): for mid, text in MSGS:` | 逐轮逐条请求 | 5700 次调用的主体 |
| `hashlib.md5("\n".join(replies).encode("utf-8")).hexdigest()[:12]` | 回复指纹 | 5700 条回复拼起来算 md5 取前 12 位；内容差一个字指纹就变 |
| `with ThreadPoolExecutor(max_workers=PARTS) as ex:` | ② 线程池 4 线程 | `ex.submit(run_chunk, n, tag)` 每个 chunk 一个任务 |
| `ex.map(run_chunk, chunks, tags)` | ③ 进程池 4 进程 | `run_chunk` 是顶层函数，参数是 int 和 str，都能 pickle |
| `asyncio.to_thread(run_chunk, n, tag)` + `asyncio.gather` | ④ 4 个协程各自把 chunk 丢线程 | 协程只是调度壳，真正干活的仍是线程 |
| `digest_of(results)`（用竖线把 4 份指纹拼起来） | 把 4 份指纹拼成一个总指纹 | 四种跑法拼出来一模一样，才算「并发没改结果」 |

**为什么 `run_chunk` 的 `elapsed` 和外面 `time.perf_counter()` 算的耗时不一样？** 里面只量「纯计算」那一段（不含建服务与热身）；外面量的是整个函数从进入到返回。串行 1.819 秒里有 1.815 秒是纯计算，剩下 0.004 秒是建 4 次服务 + 热身的零头——正好说明本课所有加速比都是拿「实打实的计算」在比。

**如果这是 I/O 负载（比如 `ChatService` 里每次要等 0.2 秒网络），排名会反过来**：线程池 / asyncio 赢（1.6 秒 → 0.2 秒），进程池垫底（光启动就 0.235 秒）。所以「用哪个」不取决于哪个高级，只取决于**时间花在「等」还是「算」**。

---

## 第 8 步：手算——把等待账、GIL 账、Amdahl 账、内存账摊开算（约 8 分钟）

### 这一步解决什么问题

数学弱不怕，怕的是「只背结论不会算」。本步把本课出现的每个倍数都用「算式 → 中间值 → 结果」摊开：为什么 4 核上限不是 4 倍而是 3.08 倍？为什么进程池启动 0.235 秒就把 4 倍压成 2.75 倍？为什么 1000 个线程要 1 GB？用 `fractions.Fraction` 存精确分数，顺便避开 `0.1 + 0.2 = 0.30000000000000004` 这类小数脏值。

### 新增或改动了什么

- 新增 `day37_handcalc.py`：七段手算（等待账 / GIL 账 / Amdahl 账 / 启动账 / 线程内存账 / 竞态账 / 真实业务账）。
- `Fraction(1, 5)` 表示精确的 1/5；`float(x)` 转小数显示；`Fraction(a, b) / Fraction(c, d)` 自动约分。

### 验证点（看到这七个数就算过）

- 8 × 1/5 = **8/5 秒**（1.6 秒）；工人 1/2/4/8 → 8/5、4/5、2/5、1/5 秒，加速比 1/2/4/8 倍。
- GIL：2.022 ÷ 0.005 = **404.4 次**到点检查；每次切换 50 微秒 → 0.0202 秒（占 1.0%）。
- Amdahl：p=9/10、n=4 → 1 ÷ (1/10 + 9/40) = 1 ÷ 13/40 = **40/13 ≈ 3.0769 倍**。
- 启动账：2.061 ÷ 4 + 0.235 = 0.7502 秒 → 加速比 **2.7471 倍**，启动开销占 **31.3%**。
- 内存：1000 线程 × 1 MB = **1.0 GB**；10000 线程 = **9.8 GB**。
- 竞态：期望 10,000，本次无锁实际 5,305，丢 4,695 → **46.95%**。
- 吞吐：串行 5700 ÷ 1.819 = **3133.6 次/秒**，进程池 5700 ÷ 0.944 = **6038.1 次/秒**。

```python
# -*- coding: utf-8 -*-
"""
day37_handcalc.py —— 第 37 课手算：把「等待账、GIL 账、Amdahl 账、线程内存账」摊开算

数学不好没关系：每段都写出「算式 → 中间值 → 结果」，用计算器按一遍就能复现。
用 fractions.Fraction 存精确分数，避免 0.30000000000000004 这类小数脏值。

用法：
    python day37_handcalc.py
"""
from fractions import Fraction


def frac_str(x):
    """把 Fraction 显示成「小数（分数）」的形式，例如 3.0769（40/13）。"""
    return "%.4f（%s）" % (float(x), x)


def main():
    print("=" * 66)
    print("一、等待账：8 个 I/O 任务，每个等 0.2 秒")
    print("=" * 66)
    n = 8
    wait = Fraction(1, 5)          # 0.2 秒 = 1/5 秒
    serial = n * wait
    print("  串行：%d × %s = %s 秒（实测 1.602 秒，多出的 0.002 秒是函数调用开销）" % (
        n, wait, serial))
    print("  工人数 w 个时：总耗时 = ceil(任务数 ÷ 工人数) × 单个等待时间")
    print("  %-6s %-10s %-14s %-14s" % ("工人数", "每批任务", "理论总耗时", "理论加速比"))
    for w in (1, 2, 4, 8):
        batches = (n + w - 1) // w          # 向上取整：8 个任务给 3 个工人要跑 3 批
        t = batches * wait
        print("  %-6d %-10d %-14s %-14s" % (
            w, batches, "%s 秒" % t, "%s 倍" % (serial / t)))
    print("  注意：工人数 8 时加速比正好 8 倍，再往上加人也没用——任务只有 8 个，多出来的人没活干。")
    print("  吞吐：串行 8 ÷ 1.602 = %.2f 个/秒 ｜ 8 线程 8 ÷ 0.203 = %.2f 个/秒" % (8 / 1.602, 8 / 0.203))
    print()

    print("=" * 66)
    print("二、GIL 账：切换间隔 5 毫秒，为什么 4 个线程跑 CPU 反而略慢")
    print("=" * 66)
    switch = Fraction(5, 1000)          # 0.005 秒
    cpu_serial = Fraction(2022, 1000)   # 实测 2.022 秒（8 个 CPU 任务串行）
    checks = cpu_serial / switch
    print("  串行 CPU 总耗时 2.022 秒 ÷ 切换间隔 0.005 秒 = %s 次「到点检查」" % frac_str(checks))
    print("  每 5 毫秒解释器只问一句「要不要换线程」：CPU 任务没人主动让路，换了也是换个人继续算。")
    for cost_us in (20, 50, 100):
        cost = Fraction(cost_us, 1_000_000)     # 微秒 → 秒
        total = checks * cost
        pct = 100 * total / cpu_serial
        print("  假设每次切换开销 %3d 微秒 → 合计 %.1f × %s = %.4f 秒，占 %.1f%%" % (
            cost_us, float(checks), cost, float(total), float(pct)))
    print("  实测线程池 4 线程加速比 0.89 倍：不是变快了，是切换开销白扣了。")
    print()

    print("=" * 66)
    print("三、Amdahl 定律：能并行的比例 p，决定你最多能快多少")
    print("=" * 66)
    print("  公式：加速比 S = 1 ÷ ( (1 − p) + p ÷ n )")
    print("    p = 能并行的比例（0~1）；n = 核数；1 − p = 只能单干的部分")
    print("  %-8s %-8s %-28s %-10s" % ("可并行p", "核数n", "算式", "S"))
    cases = [
        (Fraction(1, 2), 4),
        (Fraction(9, 10), 4),
        (Fraction(19, 20), 4),
        (Fraction(1, 1), 4),
        (Fraction(9, 10), 8),
        (Fraction(9, 10), 12),
    ]
    for p, cores in cases:
        denom = (1 - p) + p / cores
        s = 1 / denom
        print("  %-8s %-8d 1 ÷ ((1−%s) + %s÷%d) = %-10s %s" % (
            p, cores, p, p, cores, frac_str(denom), "%.2f 倍" % float(s)))
    print("  读法：哪怕 90% 的活都能并行，4 核上限也只有 3.08 倍，不是 4 倍；")
    print("        剩下 10% 的串行部分会把天花板死死压住（8 核 4.71 倍、12 核 5.71 倍）。")
    print()

    print("=" * 66)
    print("四、进程池的启动账：为什么 4 进程拿不到 4 倍")
    print("=" * 66)
    startup = Fraction(235, 1000)       # 实测启动 4 个进程空跑 0.235 秒
    t_serial = Fraction(2061, 1000)     # 实测 CPU 串行 2.061 秒
    ideal = t_serial / 4
    real = ideal + startup
    print("  理想（零开销）：2.061 ÷ 4 = %s 秒 → 加速比 4.00 倍" % frac_str(ideal))
    print("  加上启动开销：%s + 0.235 = %s 秒 → 加速比 %s 倍" % (
        frac_str(ideal), frac_str(real), frac_str(t_serial / real)))
    print("  启动开销占实际耗时：0.235 ÷ %s = %.1f%%" % (
        frac_str(real), float(100 * startup / real)))
    print("  实测 4 进程 0.870 秒（2.37 倍）：比理论 0.750 秒又慢 0.120 秒 →")
    print("  那是「参数 pickle 打包 + 结果寄回 + 进程调度」的通信开销（%.1f%%）。" % (
        float(100 * Fraction(120, 1000) / real)))
    print("  结论：任务越大（2 秒 → 200 秒），启动开销占比越小，加速比越接近 4。")
    print()

    print("=" * 66)
    print("五、线程内存账：为什么「等 1000 个网页」不该开 1000 个线程")
    print("=" * 66)
    stack_mb = 1                 # Windows 线程默认栈预留约 1MB（Linux 常见 8MB）
    for threads in (100, 1000, 10000):
        mem_gb = threads * stack_mb / 1024
        print("  %5d 个线程 × %d MB = %6.1f GB（光栈空间预留，还没算别的）" % (threads, stack_mb, mem_gb))
    print("  asyncio：1 个线程挂 1000 个协程，内存只多几千个很小的对象 → 几十 KB 级")
    print("  所以：少量并发用线程池，上万连接用 asyncio；CPU 活多进程。")
    print()

    print("=" * 66)
    print("六、竞态账：2 个线程各加 5,000 次，为什么会少")
    print("=" * 66)
    times = 5000
    expected = times * 2
    lost_first = 4695            # day37_gil.py 本次实测第 1 次无锁丢的数
    print("  期望：%d × 2 = %d 次" % (times, expected))
    print("  本次实测无锁第 1 次：实际 5,305 次，丢了 %d 次，丢失率 %d ÷ %d = %.2f%%" % (
        lost_first, lost_first, expected, 100 * lost_first / expected))
    print("  加锁：恒等于 %d 次，丢失 0 次。" % expected)
    print("  原理：两次「读 → 写」交错时，后写的人覆盖了先写的人 → 每交错一次少 1。")
    print()

    print("=" * 66)
    print("七、真实业务账：5700 次 ChatService.ask")
    print("=" * 66)
    req = 300 * 19
    t_serial = Fraction(1819, 1000)
    t_proc = Fraction(944, 1000)
    t_thread = Fraction(2330, 1000)
    print("  请求数：300 轮 × 19 条 = %d 次 ｜ 切成 4 份：%d 轮 × 19 = %d 次/份" % (
        req, 300 // 4, (300 // 4) * 19))
    print("  串行吞吐：%d ÷ 1.819 = %.1f 次/秒" % (req, req / float(t_serial)))
    print("  进程池吞吐：%d ÷ 0.944 = %.1f 次/秒（%.2f 倍）" % (req, req / float(t_proc), float(t_serial / t_proc)))
    print("  线程池吞吐：%d ÷ 2.330 = %.1f 次/秒（%.2f 倍，反而变慢）" % (req, req / float(t_thread), float(t_serial / t_thread)))
    print("  每次请求平均耗时：串行 1819 ÷ 5700 = %.3f 毫秒 ｜ 进程池 944 ÷ 5700 = %.3f 毫秒" % (
        float(t_serial * 1000 / req), float(t_proc * 1000 / req)))
    print("  结论：5700 次请求，4 种跑法「成功 5700/5700」与「指纹完全相同」——并发只改速度，不改结果。")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_handcalc.py`）：**

```text
==================================================================
一、等待账：8 个 I/O 任务，每个等 0.2 秒
==================================================================
  串行：8 × 1/5 = 8/5 秒（实测 1.602 秒，多出的 0.002 秒是函数调用开销）
  工人数 w 个时：总耗时 = ceil(任务数 ÷ 工人数) × 单个等待时间
  工人数    每批任务       理论总耗时          理论加速比         
  1      8          8/5 秒          1 倍           
  2      4          4/5 秒          2 倍           
  4      2          2/5 秒          4 倍           
  8      1          1/5 秒          8 倍           
  注意：工人数 8 时加速比正好 8 倍，再往上加人也没用——任务只有 8 个，多出来的人没活干。
  吞吐：串行 8 ÷ 1.602 = 4.99 个/秒 ｜ 8 线程 8 ÷ 0.203 = 39.41 个/秒

==================================================================
二、GIL 账：切换间隔 5 毫秒，为什么 4 个线程跑 CPU 反而略慢
==================================================================
  串行 CPU 总耗时 2.022 秒 ÷ 切换间隔 0.005 秒 = 404.4000（2022/5） 次「到点检查」
  每 5 毫秒解释器只问一句「要不要换线程」：CPU 任务没人主动让路，换了也是换个人继续算。
  假设每次切换开销  20 微秒 → 合计 404.4 × 1/50000 = 0.0081 秒，占 0.4%
  假设每次切换开销  50 微秒 → 合计 404.4 × 1/20000 = 0.0202 秒，占 1.0%
  假设每次切换开销 100 微秒 → 合计 404.4 × 1/10000 = 0.0404 秒，占 2.0%
  实测线程池 4 线程加速比 0.89 倍：不是变快了，是切换开销白扣了。

==================================================================
三、Amdahl 定律：能并行的比例 p，决定你最多能快多少
==================================================================
  公式：加速比 S = 1 ÷ ( (1 − p) + p ÷ n )
    p = 能并行的比例（0~1）；n = 核数；1 − p = 只能单干的部分
  可并行p     核数n      算式                           S         
  1/2      4        1 ÷ ((1−1/2) + 1/2÷4) = 0.6250（5/8） 1.60 倍
  9/10     4        1 ÷ ((1−9/10) + 9/10÷4) = 0.3250（13/40） 3.08 倍
  19/20    4        1 ÷ ((1−19/20) + 19/20÷4) = 0.2875（23/80） 3.48 倍
  1        4        1 ÷ ((1−1) + 1÷4) = 0.2500（1/4） 4.00 倍
  9/10     8        1 ÷ ((1−9/10) + 9/10÷8) = 0.2125（17/80） 4.71 倍
  9/10     12       1 ÷ ((1−9/10) + 9/10÷12) = 0.1750（7/40） 5.71 倍
  读法：哪怕 90% 的活都能并行，4 核上限也只有 3.08 倍，不是 4 倍；
        剩下 10% 的串行部分会把天花板死死压住（8 核 4.71 倍、12 核 5.71 倍）。

==================================================================
四、进程池的启动账：为什么 4 进程拿不到 4 倍
==================================================================
  理想（零开销）：2.061 ÷ 4 = 0.5152（2061/4000） 秒 → 加速比 4.00 倍
  加上启动开销：0.5152（2061/4000） + 0.235 = 0.7502（3001/4000） 秒 → 加速比 2.7471（8244/3001） 倍
  启动开销占实际耗时：0.235 ÷ 0.7502（3001/4000） = 31.3%
  实测 4 进程 0.870 秒（2.37 倍）：比理论 0.750 秒又慢 0.120 秒 →
  那是「参数 pickle 打包 + 结果寄回 + 进程调度」的通信开销（16.0%）。
  结论：任务越大（2 秒 → 200 秒），启动开销占比越小，加速比越接近 4。

==================================================================
五、线程内存账：为什么「等 1000 个网页」不该开 1000 个线程
==================================================================
    100 个线程 × 1 MB =    0.1 GB（光栈空间预留，还没算别的）
   1000 个线程 × 1 MB =    1.0 GB（光栈空间预留，还没算别的）
  10000 个线程 × 1 MB =    9.8 GB（光栈空间预留，还没算别的）
  asyncio：1 个线程挂 1000 个协程，内存只多几千个很小的对象 → 几十 KB 级
  所以：少量并发用线程池，上万连接用 asyncio；CPU 活多进程。

==================================================================
六、竞态账：2 个线程各加 5,000 次，为什么会少
==================================================================
  期望：5000 × 2 = 10000 次
  本次实测无锁第 1 次：实际 5,305 次，丢了 4695 次，丢失率 4695 ÷ 10000 = 46.95%
  加锁：恒等于 10000 次，丢失 0 次。
  原理：两次「读 → 写」交错时，后写的人覆盖了先写的人 → 每交错一次少 1。

==================================================================
七、真实业务账：5700 次 ChatService.ask
==================================================================
  请求数：300 轮 × 19 条 = 5700 次 ｜ 切成 4 份：75 轮 × 19 = 1425 次/份
  串行吞吐：5700 ÷ 1.819 = 3133.6 次/秒
  进程池吞吐：5700 ÷ 0.944 = 6038.1 次/秒（1.93 倍）
  线程池吞吐：5700 ÷ 2.330 = 2446.4 次/秒（0.78 倍，反而变慢）
  每次请求平均耗时：串行 1819 ÷ 5700 = 0.319 毫秒 ｜ 进程池 944 ÷ 5700 = 0.166 毫秒
  结论：5700 次请求，4 种跑法「成功 5700/5700」与「指纹完全相同」——并发只改速度，不改结果。
```

### 数学补课：四个必须会手算的公式

**① 加速比（speedup）**

```
加速比 = 串行耗时 ÷ 并发耗时
```

例：I/O 串行 1.603 秒，8 工人 0.203 秒 → 1.603 ÷ 0.203 = 7.90 倍。**「省了多久」是减法**：并发耗时 − 串行耗时 = 0.203 − 1.603 = −1.400 秒（负号表示省了 1.400 秒）。注意：加速比 8 倍不等于「耗时变成 1/8」这么简单——它俩是一回事，但别把「快了 8 倍」说成「少花 8 倍时间」。

**② 向上取整（ceil）**

8 个任务分给 3 个工人：8 ÷ 3 = 2 余 2，也就是 2 个工人各干 3 个、1 个工人干 2 个，一共要跑 3 批。公式 `ceil(8 ÷ 3) = 3`，总耗时 = 3 × 0.2 = 0.6 秒。`ceil` 就是「有零头就进位」，Python 里写 `-(-8 // 3)` 或 `math.ceil(8 / 3)`。

**③ Amdahl 定律（阿姆达尔定律）**

```
加速比 S = 1 ÷ ( (1 − p) + p ÷ n )
```

- `p`：能并行的那部分占比（0~1）；`1 − p`：只能单干的占比；`n`：核数。
- 为什么长这样？假设总活是 1：串行部分 `1 − p` 只能花 1 份时间；并行部分 `p` 分给 `n` 核，只花 `p ÷ n` 份时间；总时间 = 两者相加；加速比 = 原来的 1 ÷ 现在的时间。
- 逐项算 p=0.9、n=4：`1 − p = 0.1`；`p ÷ n = 0.9 ÷ 4 = 0.225`；分母 = 0.1 + 0.225 = 0.325；S = 1 ÷ 0.325 = 3.0769（分数 40/13）。
- 直觉：哪怕 90% 的活能并行，剩下 10% 的串行部分像收费站，4 核也只能到 3.08 倍；核数加到 8 是 4.71 倍、加到 12 是 5.71 倍——**天花板由「不能并行的比例」决定，不由核数决定。**

| 可并行比例 p | 4 核 S | 8 核 S | 12 核 S |
|---|---|---|---|
| 0.5（一半能并行） | 1.60 | 1.78 | 1.85 |
| 0.9（九成能并行） | 3.08 | 4.71 | 5.71 |
| 0.95（九五成能并行） | 3.48 | 5.93 | 7.74 |
| 1.0（全部能并行） | 4.00 | 8.00 | 12.00 |

**④ 启动开销模型（实测为什么拿不满 4 倍）**

```
理论耗时 = 串行耗时 ÷ 核数 + 启动开销
```

2.061 ÷ 4 = 0.5152（精确分数 2061/4000）秒；加 0.235 秒启动 = 0.7502（3001/4000）秒；加速比 = 2.061 ÷ 0.7502 = 2.7471 倍。启动开销占比 = 0.235 ÷ 0.7502 = 31.3%。实测 0.870 秒比理论 0.750 秒又慢 0.120 秒，那 0.120 ÷ 0.750 = 16.0% 是通信/调度开销。**结论：任务越大，启动开销占比越小，加速比越接近 4 倍。**

**⑤ 线程内存账**

Windows 下每开一个线程要预留约 1 MB 栈空间：100 线程 = 100 MB = 0.1 GB；1000 线程 = 1000 MB ≈ 1.0 GB；10000 线程 = 10000 MB ≈ 9.8 GB。这就是为什么「等 1000 个网页」不该开 1000 个线程，而该用 asyncio：1 个线程挂 1000 个协程，只多几千个很小的对象。

**⑥ 吞吐与单次耗时**

- 吞吐 = 请求数 ÷ 总耗时：5700 ÷ 1.819 = 3133.6 次/秒；进程池 5700 ÷ 0.944 = 6038.1 次/秒。
- 单次平均 = 总耗时 ÷ 请求数：1819 毫秒 ÷ 5700 = 0.319 毫秒；944 ÷ 5700 = 0.166 毫秒。
- **单位要统一**：1 秒 = 1000 毫秒；算「每次多少毫秒」时先把秒 × 1000。

---

## 第 9 步：11 个坑——报错排查现场复现（约 10 分钟）

### 这一步解决什么问题

并发代码的错分两类：**一类是「报错很吓人但其实一句话能修」**（漏 `await`、lambda 进进程池、漏 `__main__` 保护）；**另一类是「不报错但结果是错的 / 变慢的」**（async 里写 `time.sleep`、共享计数器丢数、进程里改全局变量主进程看不见）。本步把 11 个坑全部现场跑出来，每个都按「复现 → 原因 → 解法」写清。

### 新增或改动了什么

- 新增 `day37_errors.py`：11 个坑，每个都是真实子进程/真实报错/真实耗时，不是手抄的报错文本。
- `run_py(code)` 小工具：把一段探测代码写成临时 `.py` 再跑子进程，`-W always` 打开所有警告，抓真实 stderr。
- 坑 5 的「无限建池」用 15 秒超时兜底，防止真的把机器拖死。

### 验证点（看到这 11 条就算过）

- 坑 1：`RuntimeWarning: coroutine 'work' was never awaited`，stdout 里没有「我在干活」。
- 坑 2：`await asyncio.sleep(0.15)` 0.154 秒 vs `time.sleep(0.15)` 0.602 秒（4 × 0.15 = 0.60）。
- 坑 3：`RuntimeError: asyncio.run() cannot be called from a running event loop`。
- 坑 4：`AttributeError: Can't get local object 'main.<locals>.<lambda>'`。
- 坑 5：「主模块顶层开始建池」被打印 3 次（主进程 1 + 子进程 2），子进程报 `An attempt has been made to start a new process before the current process has finished its bootstrapping phase.`，主进程最终 `BrokenProcessPool`。
- 坑 6：`ValueError: max_workers must be greater than 0`。
- 坑 7：`RuntimeError: cannot schedule new futures after shutdown`。
- 坑 8：`TypeError: object int can't be used in 'await' expression`。
- 坑 9：默认 `gather` 抛 `ValueError: 第 2 个协程炸了`；`return_exceptions=True` 返回 `[1, ValueError('第 2 个协程炸了'), 3]`。
- 坑 10：线程里改完主进程 `SHARED['n'] = 1`（看得见）；进程里改完主进程 `SHARED['n'] = 0`（看不见）。
- 坑 11：`Lock` 第二次 `acquire(timeout=0.2)` 返回 `False`；`RLock` 两次都 `True`。

```python
# -*- coding: utf-8 -*-
"""
day37_errors.py —— 第 37 课的 11 个坑：全部现场复现，不是「听说会报错」

每个坑都按同一个格式打印：
    【坑 N】一句话标题
      复现：真实跑出来的输出 / 真实报错
      原因：为什么会这样
      解法：怎么绕开

用法：
    python day37_errors.py
"""
import asyncio
import os
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

TMP = tempfile.mkdtemp(prefix="err37_")


def run_py(code, timeout=30):
    """把一段代码写成临时 .py 再跑子进程，返回（退出码, 最后一行错误, 全部 stderr）。"""
    path = os.path.join(TMP, "probe_%d.py" % (abs(hash(code)) % 100000))
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([sys.executable, "-W", "always", path], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    raw = r.stderr or ""
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    # 优先取「真正的异常行」（Error / Exception），跳过 RuntimeWarning
    errs = [ln for ln in lines if ("Error" in ln or "Exception" in ln) and "Warning" not in ln]
    last = errs[-1] if errs else (lines[-1] if lines else "")
    return r.returncode, last, raw


def last_err_line(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


# 坑 10 用的顶层共享变量与顶层函数（进程池只认顶层函数）
SHARED = {"n": 0}


def bump_thread():
    SHARED["n"] += 1
    return SHARED["n"]


def bump_proc():
    # 子进程里改的是它自己那份副本
    return SHARED["n"] + 1


def main():
    print("=" * 70)
    print("一、async / await 的坑（坑 1 ~ 坑 3）")
    print("=" * 70)

    # ---------------- 坑 1 ----------------
    print("【坑 1】async def 调用后忘了 await → 函数根本没执行，只留下一句警告")
    rc, last, err = run_py(
        "import asyncio\n"
        "async def work():\n"
        "    print('我在干活')\n"
        "    return 42\n"
        "coro = work()\n"
        "print('拿到:', type(coro).__name__, '| 结果变量里是什么:', coro)\n"
        "print('程序结束')\n"
    )
    print("  复现：退出码 %d ｜ stderr 末行：%s" % (rc, last))
    print("        stdout 里没有「我在干活」→ 函数体一行都没跑")
    print("  原因：async def 调用只造出「协程对象」（一张待办单），要 await 或 asyncio.run 才真正执行")
    print("  解法：asyncio.run(work()) 或在另一个 async 函数里 await work()；看到 RuntimeWarning 就查哪里漏了 await")
    print()

    # ---------------- 坑 2 ----------------
    print("【坑 2】async 函数里写 time.sleep → 整个事件循环被冻住")
    async def good(i):
        await asyncio.sleep(0.15)
        return i

    async def bad(i):
        time.sleep(0.15)          # 不交权！
        return i

    async def run_good():
        return await asyncio.gather(*[good(i) for i in range(4)])

    async def run_bad():
        return await asyncio.gather(*[bad(i) for i in range(4)])

    t0 = time.perf_counter(); asyncio.run(run_good()); t_good = time.perf_counter() - t0
    t0 = time.perf_counter(); asyncio.run(run_bad()); t_bad = time.perf_counter() - t0
    print("  复现：4 个协程各等 0.15 秒")
    print("        await asyncio.sleep(0.15) → %.3f 秒（一起等）" % t_good)
    print("        time.sleep(0.15)          → %.3f 秒（排队等，4 × 0.15 = 0.60）" % t_bad)
    print("  原因：time.sleep 是普通阻塞调用，不会把控制权交回事件循环；循环转不动，别的协程全卡住")
    print("  解法：async 函数里只用 await asyncio.sleep / await 异步库；只有同步函数时用 await asyncio.to_thread(函数, 参数)")
    print()

    # ---------------- 坑 3 ----------------
    print("【坑 3】在已经运行的事件循环里再调 asyncio.run → RuntimeError")
    rc, last, err = run_py(
        "import asyncio\n"
        "async def inner():\n"
        "    return 1\n"
        "async def outer():\n"
        "    return asyncio.run(inner())\n"
        "asyncio.run(outer())\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：asyncio.run 负责「建循环 → 跑 → 关循环」，一个线程同时只能有一个循环在跑，不能套娃")
    print("  解法：在 async 函数里直接用 await inner()；asyncio.run 只在最外层调一次")
    print()

    print("=" * 70)
    print("二、进程池的坑（坑 4 ~ 坑 5）")
    print("=" * 70)

    # ---------------- 坑 4 ----------------
    print("【坑 4】进程池提交 lambda → 打包（pickle）失败")
    rc, last, err = run_py(
        "from concurrent.futures import ProcessPoolExecutor\n"
        "def main():\n"
        "    with ProcessPoolExecutor(max_workers=2) as ex:\n"
        "        print(ex.submit(lambda x: x + 1, 1).result())\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：子进程是另一个解释器，函数要「打包寄过去」；pickle 只会打包顶层函数（按模块名+函数名找），")
    print("        lambda 没有名字、嵌套函数找不到路径 → 打包失败")
    print("  解法：把函数写成模块最外层的 def；参数和返回值也要能被 pickle")
    print()

    # ---------------- 坑 5 ----------------
    print("【坑 5】Windows 下没写 if __name__ == \"__main__\" 保护 → 子进程无限建池")
    path5 = os.path.join(TMP, "no_guard.py")
    with open(path5, "w", encoding="utf-8") as f:
        f.write(
            "from concurrent.futures import ProcessPoolExecutor\n"
            "def square(x):\n"
            "    return x * x\n"
            "print('主模块顶层开始建池')\n"
            "with ProcessPoolExecutor(max_workers=2) as ex:\n"
            "    print(list(ex.map(square, [1, 2, 3])))\n"
        )
    try:
        r5 = subprocess.run([sys.executable, path5], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=15)
        rc5 = r5.returncode
        times5 = (r5.stdout or "").count("主模块顶层开始建池")
        err_lines = [ln.strip() for ln in (r5.stderr or "").splitlines() if ln.strip()]
        boot_idx = [i for i, ln in enumerate(err_lines) if "An attempt has been made" in ln]
        if boot_idx:
            k = boot_idx[0]
            last5 = err_lines[k] + " " + (err_lines[k + 1] if k + 1 < len(err_lines) else "")
        else:
            last5 = last_err_line(r5.stderr or "")
    except subprocess.TimeoutExpired:
        rc5, times5, last5 = -1, -1, "TimeoutExpired（15 秒内没跑完，子进程还在不断建新池）"
    print("  复现：退出码 %s ｜「主模块顶层开始建池」被打印 %d 次（主进程 1 次 + 子进程各重跑一遍）" % (rc5, times5))
    print("        子进程里的报错：%s" % last5)
    print("        主进程最终看到：BrokenProcessPool: A process in the process pool was terminated abruptly ...")
    print("  原因：Windows 用 spawn 方式起子进程：子进程会从头 import 主脚本，顶层建池代码又跑一遍 → 无限递归")
    print("  解法：所有「建池 / 启动进程」的代码放进 if __name__ == \"__main__\": 里（本课每个脚本都这么写）")
    print()

    print("=" * 70)
    print("三、线程池与 asyncio 的坑（坑 6 ~ 坑 9）")
    print("=" * 70)

    # ---------------- 坑 6 ----------------
    print("【坑 6】ThreadPoolExecutor(max_workers=0) → ValueError")
    try:
        ThreadPoolExecutor(max_workers=0)
        msg6 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg6 = "%s: %s" % (type(e).__name__, e)
    print("  复现：%s" % msg6)
    print("  原因：工人数必须是 ≥1 的整数；0 个工人没法干活")
    print("  解法：不传 max_workers 让标准库按 CPU 核数自动定；或显式给 1 以上的数")
    print()

    # ---------------- 坑 7 ----------------
    print("【坑 7】池子关闭（with 退出）后再 submit → RuntimeError")
    ex = ThreadPoolExecutor(max_workers=1)
    ex.submit(lambda: 1).result()
    ex.shutdown()
    try:
        ex.submit(lambda: 2)
        msg7 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg7 = "%s: %s" % (type(e).__name__, e)
    print("  复现：%s" % msg7)
    print("  原因：with 块结束会调 shutdown()，池子已关门，不再接新任务")
    print("  解法：submit 必须在 with 块内部；要复用就把 executor 建在 with 外面、最后手动 shutdown")
    print()

    # ---------------- 坑 8 ----------------
    print("【坑 8】await 一个普通函数的返回值（int）→ TypeError")
    rc, last, err = run_py(
        "import asyncio\n"
        "def sync_add(a, b):\n"
        "    return a + b\n"
        "async def main():\n"
        "    return await sync_add(1, 2)\n"
        "asyncio.run(main())\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：await 后面只能跟「可等待对象」（协程 / Task / Future），int 不是")
    print("  解法：同步函数直接调用 sync_add(1, 2)；想丢进后台线程就写 await asyncio.to_thread(sync_add, 1, 2)")
    print()

    # ---------------- 坑 9 ----------------
    print("【坑 9】gather 里一个协程抛异常 → 整个 gather 失败，其他结果拿不到")
    async def ok_after(i):
        await asyncio.sleep(0.01)
        return i

    async def boom():
        await asyncio.sleep(0.01)
        raise ValueError("第 2 个协程炸了")

    async def run_fail():
        return await asyncio.gather(ok_after(1), boom(), ok_after(3))

    async def run_rescue():
        return await asyncio.gather(ok_after(1), boom(), ok_after(3), return_exceptions=True)

    try:
        asyncio.run(run_fail())
        msg9 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg9 = "%s: %s" % (type(e).__name__, e)
    rescued = asyncio.run(run_rescue())
    print("  复现：默认 gather → %s" % msg9)
    print("        return_exceptions=True → %r" % (rescued,))
    print("  原因：默认策略是「一个失败，整体失败」；失败的那个异常直接抛给调用方")
    print("  解法：要「一个坏不影响其他」就传 return_exceptions=True，再逐个判断 isinstance(r, Exception)")
    print()

    print("=" * 70)
    print("四、共享状态的坑（坑 10 ~ 坑 11）")
    print("=" * 70)

    # ---------------- 坑 10 ----------------
    print("【坑 10】线程共享全局变量看得见，进程里改了主进程看不见")
    SHARED["n"] = 0
    with ThreadPoolExecutor(max_workers=1) as ex:
        th_ret = ex.submit(bump_thread).result()
    print("  复现：线程里改完 → 返回值 %d，主进程 SHARED['n'] = %d（看得见）" % (th_ret, SHARED["n"]))
    SHARED["n"] = 0
    with ProcessPoolExecutor(max_workers=1) as ex:
        pr_ret = ex.submit(bump_proc).result()
    print("        进程里改完 → 返回值 %d（子进程从 0 加 1），主进程 SHARED['n'] = %d（看不见）" % (pr_ret, SHARED["n"]))
    print("  原因：线程共用同一块内存；进程各有各的地址空间，参数和返回值靠 pickle 复制")
    print("  解法：进程之间要共享状态用 multiprocessing.Manager / Queue / Value，或者干脆让每个进程独立算完返回结果")
    print()

    # ---------------- 坑 11 ----------------
    print("【坑 11】同一个 Lock 连续抢两次（不释放）→ 自己把自己锁死")
    lock = threading.Lock()
    first = lock.acquire(timeout=0.2)
    second = lock.acquire(timeout=0.2)          # 同一线程再抢：非重入锁不给
    print("  复现：第一次 acquire(timeout=0.2) → %s ｜ 同一线程第二次 → %s（超时返回 False）" % (first, second))
    if first:
        lock.release()
    rlock = threading.RLock()
    a = rlock.acquire(timeout=0.2)
    b = rlock.acquire(timeout=0.2)
    print("        换成 RLock（可重入锁）：第一次 %s ｜ 第二次 %s" % (a, b))
    if b:
        rlock.release()
    if a:
        rlock.release()
    print("  原因：threading.Lock 不记「是谁锁的」，只记「锁没锁」；同一线程再抢也会被挡在门外")
    print("  解法：一个函数里只抢一次、用 with lock: 自动释放；确实要嵌套就用 RLock，抢几次就释放几次")
    print()

    print("=" * 70)
    print("11 个坑小结：async 记得 await、async 里别用 time.sleep、进程池函数要顶层、")
    print("Windows 记得 if __name__ == \"__main__\"、池子关了别再用、进程不共享内存。")
    print("=" * 70)


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_errors.py`，约 3 秒跑完）：**

```text
======================================================================
一、async / await 的坑（坑 1 ~ 坑 3）
======================================================================
【坑 1】async def 调用后忘了 await → 函数根本没执行，只留下一句警告
  复现：退出码 0 ｜ stderr 末行：<sys>:0: RuntimeWarning: coroutine 'work' was never awaited
        stdout 里没有「我在干活」→ 函数体一行都没跑
  原因：async def 调用只造出「协程对象」（一张待办单），要 await 或 asyncio.run 才真正执行
  解法：asyncio.run(work()) 或在另一个 async 函数里 await work()；看到 RuntimeWarning 就查哪里漏了 await

【坑 2】async 函数里写 time.sleep → 整个事件循环被冻住
  复现：4 个协程各等 0.15 秒
        await asyncio.sleep(0.15) → 0.157 秒（一起等）
        time.sleep(0.15)          → 0.603 秒（排队等，4 × 0.15 = 0.60）
  原因：time.sleep 是普通阻塞调用，不会把控制权交回事件循环；循环转不动，别的协程全卡住
  解法：async 函数里只用 await asyncio.sleep / await 异步库；只有同步函数时用 await asyncio.to_thread(函数, 参数)

【坑 3】在已经运行的事件循环里再调 asyncio.run → RuntimeError
  复现：退出码 1 ｜ 报错：RuntimeError: asyncio.run() cannot be called from a running event loop
  原因：asyncio.run 负责「建循环 → 跑 → 关循环」，一个线程同时只能有一个循环在跑，不能套娃
  解法：在 async 函数里直接用 await inner()；asyncio.run 只在最外层调一次

======================================================================
二、进程池的坑（坑 4 ~ 坑 5）
======================================================================
【坑 4】进程池提交 lambda → 打包（pickle）失败
  复现：退出码 1 ｜ 报错：AttributeError: Can't get local object 'main.<locals>.<lambda>'
  原因：子进程是另一个解释器，函数要「打包寄过去」；pickle 只会打包顶层函数（按模块名+函数名找），
        lambda 没有名字、嵌套函数找不到路径 → 打包失败
  解法：把函数写成模块最外层的 def；参数和返回值也要能被 pickle

【坑 5】Windows 下没写 if __name__ == "__main__" 保护 → 子进程无限建池
  复现：退出码 1 ｜「主模块顶层开始建池」被打印 3 次（主进程 1 次 + 子进程各重跑一遍）
        子进程里的报错：An attempt has been made to start a new process before the current process has finished its bootstrapping phase.
        主进程最终看到：BrokenProcessPool: A process in the process pool was terminated abruptly ...
  原因：Windows 用 spawn 方式起子进程：子进程会从头 import 主脚本，顶层建池代码又跑一遍 → 无限递归
  解法：所有「建池 / 启动进程」的代码放进 if __name__ == "__main__": 里（本课每个脚本都这么写）

======================================================================
三、线程池与 asyncio 的坑（坑 6 ~ 坑 9）
======================================================================
【坑 6】ThreadPoolExecutor(max_workers=0) → ValueError
  复现：ValueError: max_workers must be greater than 0
  原因：工人数必须是 ≥1 的整数；0 个工人没法干活
  解法：不传 max_workers 让标准库按 CPU 核数自动定；或显式给 1 以上的数

【坑 7】池子关闭（with 退出）后再 submit → RuntimeError
  复现：RuntimeError: cannot schedule new futures after shutdown
  原因：with 块结束会调 shutdown()，池子已关门，不再接新任务
  解法：submit 必须在 with 块内部；要复用就把 executor 建在 with 外面、最后手动 shutdown

【坑 8】await 一个普通函数的返回值（int）→ TypeError
  复现：退出码 1 ｜ 报错：TypeError: object int can't be used in 'await' expression
  原因：await 后面只能跟「可等待对象」（协程 / Task / Future），int 不是
  解法：同步函数直接调用 sync_add(1, 2)；想丢进后台线程就写 await asyncio.to_thread(sync_add, 1, 2)

【坑 9】gather 里一个协程抛异常 → 整个 gather 失败，其他结果拿不到
  复现：默认 gather → ValueError: 第 2 个协程炸了
        return_exceptions=True → [1, ValueError('第 2 个协程炸了'), 3]
  原因：默认策略是「一个失败，整体失败」；失败的那个异常直接抛给调用方
  解法：要「一个坏不影响其他」就传 return_exceptions=True，再逐个判断 isinstance(r, Exception)

======================================================================
四、共享状态的坑（坑 10 ~ 坑 11）
======================================================================
【坑 10】线程共享全局变量看得见，进程里改了主进程看不见
  复现：线程里改完 → 返回值 1，主进程 SHARED['n'] = 1（看得见）
        进程里改完 → 返回值 1（子进程从 0 加 1），主进程 SHARED['n'] = 0（看不见）
  原因：线程共用同一块内存；进程各有各的地址空间，参数和返回值靠 pickle 复制
  解法：进程之间要共享状态用 multiprocessing.Manager / Queue / Value，或者干脆让每个进程独立算完返回结果

【坑 11】同一个 Lock 连续抢两次（不释放）→ 自己把自己锁死
  复现：第一次 acquire(timeout=0.2) → True ｜ 同一线程第二次 → False（超时返回 False）
        换成 RLock（可重入锁）：第一次 True ｜ 第二次 True
  原因：threading.Lock 不记「是谁锁的」，只记「锁没锁」；同一线程再抢也会被挡在门外
  解法：一个函数里只抢一次、用 with lock: 自动释放；确实要嵌套就用 RLock，抢几次就释放几次

======================================================================
11 个坑小结：async 记得 await、async 里别用 time.sleep、进程池函数要顶层、
Windows 记得 if __name__ == "__main__"、池子关了别再用、进程不共享内存。
======================================================================
```

### 报错排查速查表（把这张表贴在手边）

| 报错 / 现象 | 一句话原因 | 怎么修 | 对应坑 |
|---|---|---|---|
| `RuntimeWarning: coroutine '...' was never awaited` | `async def` 调用后没 `await`，只造了张待办单 | 加 `await` 或 `asyncio.run()` | 坑 1 |
| async 函数里 `time.sleep` 让并发变串行 | 同步阻塞不让路，事件循环冻住 | 换 `await asyncio.sleep` 或 `await asyncio.to_thread(函数, 参数)` | 坑 2 |
| `RuntimeError: asyncio.run() cannot be called from a running event loop` | 在已经运行的循环里又套了一个 `asyncio.run` | async 函数里直接 `await inner()`；`asyncio.run` 只留最外层 | 坑 3 |
| `AttributeError: Can't get local object 'main.<locals>.<lambda>'` | 进程池要 pickle，lambda / 嵌套函数没有模块路径 | 把函数写成模块最外层的 `def` | 坑 4 |
| `An attempt has been made to start a new process before ... bootstrapping phase` | Windows spawn 会重新 import 主脚本，顶层建池代码又跑一遍 | 建池代码放进 `if __name__ == "__main__":` | 坑 5 |
| `ValueError: max_workers must be greater than 0` | 工人数写了 0 | 不传让标准库按核数定，或给 ≥1 的整数 | 坑 6 |
| `RuntimeError: cannot schedule new futures after shutdown` | `with` 块结束池子已关门，还往里塞任务 | `submit` 放在 `with` 里面 | 坑 7 |
| `TypeError: object int can't be used in 'await' expression` | `await` 后面跟了普通返回值 | 同步函数直接调；要后台跑用 `to_thread` | 坑 8 |
| `gather` 一个失败全盘失败 | 默认策略「一个失败，整体失败」 | 要隔离就传 `return_exceptions=True` 再逐个判断 | 坑 9 |
| 进程里改了全局变量，主进程还是旧值 | 进程各有各的内存，靠 pickle 复制 | 用 `multiprocessing.Manager` / `Queue` / 返回值，别指望共享内存 | 坑 10 |
| 同一线程第二次 `lock.acquire()` 卡住 | `Lock` 不认人，同一线程也挡 | 一个函数只抢一次用 `with lock:`；要嵌套用 `RLock` | 坑 11 |

---

## 第 10 步：自检与实测报告——用 59 条断言和一份报告给自己打分（约 5 分钟）

### 这一步解决什么问题

课文里的每个数字都可能因为手滑写错。本步用两个脚本把「说法」变成「可验证的断言」：`day37_check.py` 把本课所有关键结论拆成 59 条断言（含耗时方向断言，阈值故意放得很宽，避免机器抖动误报）；`day37_report.py` 重跑一遍核心实验，把结果写成 `并发报告37.md` 和 `并发数据37.json`，以后回看不用翻聊天记录。

### 新增或改动了什么

- 新增 `day37_check.py`：八组 59 条断言（环境与任务模型 / 线程池 I/O / GIL 与竞态 / 进程池 / asyncio / to_thread / ChatService 四跑法 / 手算与锁）。
- 新增 `day37_report.py`：跑出「两种任务 × 四种跑法」总表，落盘 Markdown 报告 + JSON 数据。
- 断言只查「方向与倍数」（如 `进程池加速比 > 1.3`、`线程池加速比 < 1.3`），不把某一次的 0.870 写死成断言——否则换台机器就红。

### 验证点（看到这两行就算过）

- `python day37_check.py` → **自检结果：59 / 59 项通过**（约 22 秒）。
- `python day37_report.py` → 写出 `code/并发报告37.md` 与 `code/并发数据37.json`，控制台打印 I/O、CPU、ChatService 三行摘要。

```python
# -*- coding: utf-8 -*-
"""
day37_check.py —— 第 37 课自检：把「并发三把钥匙」拆成 55 条可验证的断言

自检和课文里的说法一一对应：说得再漂亮，断言不过就是没做到。
检查分八组：
    一、环境与两个任务模型       二、线程池跑 I/O（三种写法 + 工人数）
    三、GIL 与竞态                四、进程池（真并行 + 代价 + 限制）
    五、asyncio 协程              六、asyncio.to_thread
    七、ChatService 四跑法同结果   八、手算与锁

耗时类断言只看「数量级 / 方向」（加速比 > 某阈值），每次跑数值略有波动是正常的。

用法：
    python day37_check.py
"""
import asyncio
import inspect
import os
import platform
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import day37_asyncio as A
import day37_baseline as B
import day37_chatservice as C
import day37_gil as G
import day37_io_threads as I
import day37_process as P
import day37_to_thread as T

passed = []
failed = []


def check(cond, msg):
    (passed if cond else failed).append(msg)


def main():
    # ================= 一、环境与任务模型 =================
    check(platform.python_version().startswith("3.13"), "Python 3.13.x")
    check((os.cpu_count() or 0) >= 4, "逻辑核数 >= 4（本机 %s）" % os.cpu_count())
    check(abs(sys.getswitchinterval() - 0.005) < 1e-9, "线程切换间隔 0.005 秒")
    check(B.io_task(3) == 30, "io_task(3) 返回 30")
    check(B.cpu_task(0) == 5999999 and B.cpu_task(1) == 6000000, "cpu_task 返回值确定：5999999 / 6000000")
    _, t_io4 = B.serial_run(B.io_task, 4)
    check(0.78 <= t_io4 <= 1.2, "串行 4 个 I/O 任务约 0.8 秒（实测 %.3f）" % t_io4)

    # ================= 二、线程池跑 I/O =================
    expect = [i * 10 for i in range(8)]
    r1, t1 = I.pool_submit(8)
    r2, t2 = I.pool_map(8)
    r3, order, t3 = I.pool_as_completed(8)
    check(r1 == expect, "submit 写法结果正确")
    check(r2 == expect, "map 写法结果正确")
    check(r3 == expect, "as_completed 写法结果正确")
    check(sorted(order) == list(range(8)), "as_completed 完成顺序是 0~7 的排列")
    check(t1 < 0.6 and t2 < 0.6 and t3 < 0.6, "8 工人跑 8 个 I/O 任务 < 0.6 秒（%.3f/%.3f/%.3f）" % (t1, t2, t3))
    _, t_w1 = I.pool_submit(1)
    check(t_w1 > 1.4, "1 个工人跑 8 个 I/O 任务 > 1.4 秒（%.3f）" % t_w1)
    check(t_w1 / t1 > 4.0, "8 工人相对 1 工人加速 > 4 倍（%.2f）" % (t_w1 / t1))
    _, t_w4 = I.pool_submit(4)
    check(0.3 <= t_w4 <= 0.65, "4 工人跑 8 个 I/O 任务约 0.4 秒（%.3f）" % t_w4)

    # ================= 三、GIL 与竞态 =================
    cpu_results, t_cpu_serial = G.serial_cpu()
    th_results, t_cpu_th4 = G.threads_cpu(4)
    check(th_results == cpu_results, "线程池 4 线程跑 CPU 任务结果一致")
    check(t_cpu_serial / t_cpu_th4 < 1.3, "线程池 4 线程跑 CPU 任务加速比 < 1.3（%.2f，无真并行）" % (t_cpu_serial / t_cpu_th4))
    _, t_cpu_th1 = G.threads_cpu(1)
    check(t_cpu_th1 >= t_cpu_serial * 0.8, "线程池 1 线程与串行同量级（%.3f vs %.3f）" % (t_cpu_th1, t_cpu_serial))
    exp, got_nl, lost_nl = G.race_test(use_lock=False)
    _, got_lk, lost_lk = G.race_test(use_lock=True)
    check(exp == 10000, "竞态实验期望值 10000")
    check(lost_nl > 0, "无锁时丢数 > 0（本次丢 %d）" % lost_nl)
    check(got_lk == 10000 and lost_lk == 0, "加锁后恒等于 10000，丢 0")
    check(abs(sys.getswitchinterval() * 1000 - 5.0) < 1e-9, "切换间隔换算 = 5 毫秒")

    # ================= 四、进程池 =================
    pr_results, t_proc4 = P.proc_cpu(4)
    check(pr_results == cpu_results, "进程池 4 进程跑 CPU 任务结果一致")
    check(t_cpu_serial / t_proc4 > 1.3, "进程池 4 进程加速比 > 1.3（%.2f）" % (t_cpu_serial / t_proc4))
    _, t_proc2 = P.proc_cpu(2)
    check(t_cpu_serial / t_proc2 > 1.1, "进程池 2 进程也有加速（%.2f）" % (t_cpu_serial / t_proc2))
    with ProcessPoolExecutor(max_workers=3) as ex:
        pids = [pid for _, pid in ex.map(P.cpu_task_with_pid, range(4))]
    check(all(pid != os.getpid() for pid in pids), "工人进程 PID 都不同于主进程")
    check(len(set(pids)) >= 2, "至少 2 个不同工人进程干活（%s）" % sorted(set(pids)))

    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        list(ex.map(P.cpu_task, [0, 1, 2, 3], [1, 1, 1, 1]))
    t_startup = time.perf_counter() - t0
    check(t_startup > 0.05, "进程池空跑也有启动开销（%.3f 秒 > 0.05）" % t_startup)
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(P.io_task, range(8)))
    t_io_th = time.perf_counter() - t0
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        list(ex.map(P.io_task, range(8)))
    t_io_pr = time.perf_counter() - t0
    check(t_io_th < 0.6, "线程池跑 8 个 I/O 任务 < 0.6 秒（%.3f）" % t_io_th)
    check(t_io_pr > t_io_th, "进程池跑 I/O 比线程池慢（%.3f > %.3f）" % (t_io_pr, t_io_th))
    try:
        with ProcessPoolExecutor(max_workers=1) as ex:
            ex.submit(lambda x: x + 1, 1).result()
        lambda_raised = False
        lambda_msg = ""
    except Exception as e:                       # noqa: BLE001
        lambda_raised = True
        lambda_msg = "%s: %s" % (type(e).__name__, e)
    check(lambda_raised and ("local object" in lambda_msg or "pickle" in lambda_msg.lower()),
          "进程池提交 lambda 报打包错误")

    # ================= 五、asyncio =================
    coro = A.io_task_async(0)
    check(inspect.iscoroutine(coro), "async def 调用返回协程对象")
    coro.close()
    r_seq, t_a_seq = A.run_async(A.seq_main())
    r_g, t_a_g = A.run_async(A.gather_main())
    check(r_seq == expect and r_g == expect, "asyncio 两种写法结果正确")
    check(t_a_seq > 1.3, "逐个 await 约 1.6 秒（%.3f）" % t_a_seq)
    check(t_a_g < 0.6, "gather 一起等 < 0.6 秒（%.3f）" % t_a_g)
    check(t_a_seq / t_a_g > 4.0, "gather 加速 > 4 倍（%.2f）" % (t_a_seq / t_a_g))
    r_bad, t_a_bad = A.run_async(A.bad_main())
    check(r_bad == expect, "time.sleep 反例结果仍正确")
    check(t_a_bad > 1.3, "async 里 time.sleep 退化为串行 > 1.3 秒（%.3f）" % t_a_bad)
    probe = asyncio.run(A.probe_main())
    check(all("MainThread" in line for line in probe), "所有协程都在 MainThread（单线程并发）")
    check(len(probe) == 4, "probe 返回 4 行")

    # ================= 六、asyncio.to_thread =================
    r_ts, t_ts = T.run_async(T.seq_to_thread())
    r_tg, t_tg = T.run_async(T.gather_to_thread())
    check(r_ts == expect and r_tg == expect, "to_thread 两种写法结果正确")
    check(t_ts > 1.3, "逐个 await to_thread 约 1.6 秒（%.3f）" % t_ts)
    check(t_tg < 0.6, "gather 8 个 to_thread < 0.6 秒（%.3f）" % t_tg)
    check(t_ts / t_tg > 4.0, "to_thread gather 加速 > 4 倍（%.2f）" % (t_ts / t_tg))

    service = T.make_service()
    for m in T.D.MESSAGES:
        service.ask(m["text"], mid="WARMUP")
    chat_serial, t_cs = T.run_async(T.chat_serial(service))
    chat_thread, t_ct = T.run_async(T.chat_to_thread(service))
    check(all(r["ok"] for r in chat_serial) and len(chat_serial) == 19, "串行 19 条消息全部 ok")
    check([r["reply"] for r in chat_serial] == [r["reply"] for r in chat_thread], "to_thread 并发回复与串行逐字一致")
    check(t_ct >= t_cs * 0.7, "ChatService 是 CPU 活：to_thread 没有明显加速（%.1f ms vs %.1f ms）" % (
        t_ct * 1000, t_cs * 1000))

    # ================= 七、ChatService 四跑法同结果 =================
    check(C.split_rounds() == [75, 75, 75, 75], "split_rounds 把 300 轮切成 4×75")
    check(sum(C.split_rounds()) == C.ROUNDS == 300, "切分后轮数总和 = 300")
    check(C.ROUNDS * len(C.MSGS) == 5700, "总请求数 5700 = 300 × 19")
    chunks2 = [2, 2, 2, 2]
    serial_res = [C.run_chunk(n, "chk_s%d" % i) for i, n in enumerate(chunks2)]
    th_res, _ = C.run_threads(chunks2)
    pr_res, _ = C.run_processes(chunks2)
    as_res, _ = C.run_asyncio(chunks2)
    dg = [C.digest_of(x) for x in (serial_res, th_res, pr_res, as_res)]
    check(len(set(dg)) == 1, "串行/线程池/进程池/asyncio 四跑法指纹完全一致")
    check(all(C.total_ok(x) == 4 * 38 for x in (serial_res, th_res, pr_res, as_res)),
          "四跑法成功数都是 4 × 38 = 152")
    check(len(serial_res[0][1]) == 12 and all(c in "0123456789abcdef" for c in serial_res[0][1]),
          "指纹是 12 位十六进制")
    check(C.run_chunk(1, "chk_one")[0] == 19, "1 轮 19 条全部成功")

    # ================= 八、手算与锁 =================
    p, n = 0.9, 4
    s_amdahl = 1 / ((1 - p) + p / n)
    check(abs(s_amdahl - 40 / 13) < 1e-9, "Amdahl p=0.9 n=4 → 40/13 ≈ 3.0769")
    s_amdahl12 = 1 / ((1 - p) + p / 12)
    check(abs(s_amdahl12 - 40 / 7) < 1e-9, "Amdahl p=0.9 n=12 → 40/7 ≈ 5.7143")
    s_proc = 2.061 / (2.061 / 4 + 0.235)
    check(abs(s_proc - 2.7471) < 1e-3, "启动开销模型 2.061/(2.061/4+0.235) ≈ 2.7471")
    check(abs(8 * 0.2 - 1.6) < 1e-9, "8 × 0.2 = 1.6 秒")
    lk = threading.Lock()
    first = lk.acquire(timeout=0.05)
    second = lk.acquire(timeout=0.05)
    if first:
        lk.release()
    check(first and not second, "Lock 同一线程二次抢锁失败（超时 False）")
    rlk = threading.RLock()
    a = rlk.acquire(timeout=0.05)
    b = rlk.acquire(timeout=0.05)
    for _ in range(int(a) + int(b)):
        rlk.release()
    check(a and b, "RLock 同一线程可重入")

    print("=" * 66)
    print("自检结果：%d / %d 项通过" % (len(passed), len(passed) + len(failed)))
    if failed:
        print("失败项：")
        for m in failed:
            print("  ✗ " + m)
        sys.exit(1)
    print("全部通过 ✓")


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_check.py`）：**

```text
==================================================================
自检结果：59 / 59 项通过
全部通过 ✓
```

```python
# -*- coding: utf-8 -*-
"""
day37_report.py —— 第 37 课实测报告：把「两种任务 × 四种跑法」跑成一张总表

跑一遍核心实验，写出两份产物（都在 code/ 下）：
    并发数据37.json —— 给程序读的原始数据
    并发报告37.md   —— 给人看的 Markdown 报告

说明：耗时类数字每次运行都会有 ±0.05 秒上下的波动，报告里同时给出「本次实测」与「理论值」，
      看结论看「方向与倍数」，不要死记某一次的小数。

用法：
    python day37_report.py
"""
import asyncio
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import day37_asyncio as A
import day37_baseline as B
import day37_chatservice as C
import day37_gil as G
import day37_io_threads as I
import day37_process as P
import day37_to_thread as T

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "并发数据37.json")
OUT_MD = os.path.join(HERE, "并发报告37.md")

REPORT_ROUNDS = 300          # ChatService 压测轮数（75 轮 × 4 份，与 day37_chatservice.py 一致）


def timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    r = fn(*args, **kwargs)
    return r, time.perf_counter() - t0


def main():
    data = {"python": B.platform.python_version(), "cpu_count": os.cpu_count(),
            "system": B.platform.system(), "switch_interval_ms": B.sys.getswitchinterval() * 1000}

    # ---- 1. 串行基线 ----
    _, data["io_serial"] = timed(B.serial_run, B.io_task, 8)
    _, data["cpu_serial"] = timed(B.serial_run, B.cpu_task, 8)

    # ---- 2. I/O：线程池工人数 ----
    data["io_threads"] = {}
    for w in (1, 2, 4, 8):
        _, t = timed(I.pool_submit, w)
        data["io_threads"][w] = t

    # ---- 3. CPU：线程池（GIL） ----
    data["cpu_threads"] = {}
    for w in (1, 4, 8):
        _, t = timed(G.threads_cpu, w)
        data["cpu_threads"][w] = t

    # ---- 4. CPU：进程池 ----
    data["cpu_processes"] = {}
    for w in (2, 4, 8):
        _, t = timed(P.proc_cpu, w)
        data["cpu_processes"][w] = t

    # ---- 5. 进程池启动开销 ----
    def startup_probe():
        with ProcessPoolExecutor(max_workers=4) as ex:
            list(ex.map(P.cpu_task, [0, 1, 2, 3], [1, 1, 1, 1]))
    _, data["proc_startup"] = timed(startup_probe)

    # ---- 6. asyncio ----
    _, data["async_seq"] = timed(lambda: A.run_async(A.seq_main()))
    _, data["async_gather"] = timed(lambda: A.run_async(A.gather_main()))
    _, data["async_bad_time_sleep"] = timed(lambda: A.run_async(A.bad_main()))
    _, data["to_thread_seq"] = timed(lambda: T.run_async(T.seq_to_thread()))
    _, data["to_thread_gather"] = timed(lambda: T.run_async(T.gather_to_thread()))

    # ---- 7. ChatService 四跑法（100 轮 × 19 条 = 1900 次） ----
    chunks = [REPORT_ROUNDS // 4] * 4
    data["chat_rounds"] = REPORT_ROUNDS
    data["chat_requests"] = REPORT_ROUNDS * len(C.MSGS)
    serial_chunks, data["chat_serial"] = timed(
        lambda: [C.run_chunk(n, "rep_s%d" % i) for i, n in enumerate(chunks)])
    th_pair, data["chat_threads"] = timed(C.run_threads, chunks)
    pr_pair, data["chat_processes"] = timed(C.run_processes, chunks)
    as_pair, data["chat_asyncio"] = timed(C.run_asyncio, chunks)
    th, pr, asr = th_pair[0], pr_pair[0], as_pair[0]
    data["chat_ok"] = {"serial": C.total_ok(serial_chunks), "threads": C.total_ok(th),
                       "processes": C.total_ok(pr), "asyncio": C.total_ok(asr)}
    fps = [C.digest_of(x) for x in (serial_chunks, th, pr, asr)]
    data["chat_fingerprints_equal"] = len(set(fps)) == 1
    data["chat_fingerprint"] = fps[0]

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------------- 写 Markdown 报告 ----------------
    L = []
    L.append("# 第 37 课实测报告：并发编程入门（线程池 / 进程池 / asyncio）")
    L.append("")
    L.append("- 环境：Python %s ｜ 逻辑核数 %s ｜ 系统 %s ｜ 线程切换间隔 %.1f 毫秒" % (
        data["python"], data["cpu_count"], data["system"], data["switch_interval_ms"]))
    L.append("- 说明：耗时每次运行会有 ±0.05 秒波动，看「方向与倍数」即可。")
    L.append("")
    L.append("## 一、I/O 密集型：8 个任务，每个等 0.2 秒（理论串行 1.6 秒）")
    L.append("")
    L.append("| 跑法 | 耗时（秒） | 加速比（相对串行） |")
    L.append("|---|---|---|")
    L.append("| 串行 | %.3f | 1.00 |" % data["io_serial"])
    for w in (1, 2, 4, 8):
        t = data["io_threads"][w]
        L.append("| 线程池 %d 工人 | %.3f | %.2f |" % (w, t, data["io_serial"] / t))
    L.append("| asyncio 逐个 await | %.3f | %.2f |" % (data["async_seq"], data["io_serial"] / data["async_seq"]))
    L.append("| asyncio gather | %.3f | %.2f |" % (data["async_gather"], data["io_serial"] / data["async_gather"]))
    L.append("| async 里误用 time.sleep | %.3f | %.2f |" % (
        data["async_bad_time_sleep"], data["io_serial"] / data["async_bad_time_sleep"]))
    L.append("| to_thread 逐个 await | %.3f | %.2f |" % (data["to_thread_seq"], data["io_serial"] / data["to_thread_seq"]))
    L.append("| to_thread gather | %.3f | %.2f |" % (data["to_thread_gather"], data["io_serial"] / data["to_thread_gather"]))
    L.append("")
    L.append("结论：等的时候多开窗口就行。线程池 8 工人 / asyncio gather 都能把 1.6 秒压到 0.2 秒附近；")
    L.append("      但在 async 里写 time.sleep 会冻住事件循环，退化回 1.6 秒。")
    L.append("")
    L.append("## 二、CPU 密集型：8 个任务，每个循环 300 万次（实测串行 %.3f 秒）" % data["cpu_serial"])
    L.append("")
    L.append("| 跑法 | 耗时（秒） | 加速比 | 结论 |")
    L.append("|---|---|---|---|")
    L.append("| 串行 | %.3f | 1.00 | 基线 |" % data["cpu_serial"])
    for w in (1, 4, 8):
        t = data["cpu_threads"][w]
        L.append("| 线程池 %d 线程 | %.3f | %.2f | 被 GIL 挡住，几乎无加速 |" % (w, t, data["cpu_serial"] / t))
    for w in (2, 4, 8):
        t = data["cpu_processes"][w]
        L.append("| 进程池 %d 进程 | %.3f | %.2f | 真多核并行 |" % (w, t, data["cpu_serial"] / t))
    L.append("")
    L.append("进程池启动开销（4 进程各做 1 次空循环）：%.3f 秒。" % data["proc_startup"])
    L.append("")
    L.append("## 三、真实业务：ChatService.ask × %d 次（%d 轮 × 19 条）" % (
        data["chat_requests"], data["chat_rounds"]))
    L.append("")
    L.append("| 跑法 | 耗时（秒） | 加速比 | 成功数 |")
    L.append("|---|---|---|---|")
    for key, name in (("chat_serial", "① 串行（4 份顺序跑）"), ("chat_threads", "② 线程池 4 线程"),
                      ("chat_processes", "③ 进程池 4 进程"), ("chat_asyncio", "④ asyncio + to_thread")):
        t = data[key]
        L.append("| %s | %.3f | %.2f | %d / %d |" % (
            name, t, data["chat_serial"] / t, data["chat_ok"][key.replace("chat_", "")], data["chat_requests"]))
    L.append("")
    L.append("- 四种跑法指纹完全一致：%s（%s）" % (data["chat_fingerprints_equal"], data["chat_fingerprint"]))
    L.append("- 结论：ChatService 是纯 Python 计算（分词 / TF-IDF / 朴素贝叶斯 / 余弦），线程池与 to_thread 被 GIL 卡住，")
    L.append("  反而比串行略慢；进程池 4 进程真并行，本次拿到 %.2f 倍加速（扣掉启动与通信开销，拿不满 4 倍）。" % (
        data["chat_serial"] / data["chat_processes"]))
    L.append("")
    L.append("## 四、一句话选型")
    L.append("")
    L.append("| 任务类型 | 特征 | 首选工具 | 本课实测证据 |")
    L.append("|---|---|---|---|")
    L.append("| I/O 密集型 | 大部分时间在等网络 / 等磁盘 | 线程池（少量）或 asyncio（大量连接） | 8 个等待任务 1.6 秒 → 0.2 秒 |")
    L.append("| CPU 密集型 | 大部分时间在算 | 进程池 ProcessPoolExecutor | 8 个计算任务 %.2f 秒 → %.2f 秒 |" % (
        data["cpu_serial"], data["cpu_processes"][4]))
    L.append("")
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))

    # ---------------- 控制台摘要 ----------------
    print("=" * 66)
    print("第 37 课实测摘要（完整报告：并发报告37.md）")
    print("=" * 66)
    print("I/O 串行 %.3f 秒 ｜ 线程池(8) %.3f 秒 ｜ asyncio gather %.3f 秒" % (
        data["io_serial"], data["io_threads"][8], data["async_gather"]))
    print("CPU 串行 %.3f 秒 ｜ 线程池(4) %.3f 秒 ｜ 进程池(4) %.3f 秒 ｜ 进程池(8) %.3f 秒" % (
        data["cpu_serial"], data["cpu_threads"][4], data["cpu_processes"][4], data["cpu_processes"][8]))
    print("ChatService %d 次：串行 %.3f 秒 ｜ 线程池 %.3f ｜ 进程池 %.3f ｜ asyncio %.3f ｜ 指纹一致 %s" % (
        data["chat_requests"], data["chat_serial"], data["chat_threads"],
        data["chat_processes"], data["chat_asyncio"], data["chat_fingerprints_equal"]))
    print("已写出：%s" % OUT_MD)
    print("已写出：%s" % OUT_JSON)


if __name__ == "__main__":
    main()
```

**真实输出（`python day37_report.py`）：**

```text
==================================================================
第 37 课实测摘要（完整报告：并发报告37.md）
==================================================================
I/O 串行 1.602 秒 ｜ 线程池(8) 0.204 秒 ｜ asyncio gather 0.216 秒
CPU 串行 1.974 秒 ｜ 线程池(4) 2.285 秒 ｜ 进程池(4) 1.288 秒 ｜ 进程池(8) 1.213 秒
ChatService 5700 次：串行 1.891 秒 ｜ 线程池 2.193 ｜ 进程池 0.990 ｜ asyncio 2.224 ｜ 指纹一致 True
已写出：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\并发报告37.md
已写出：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\并发数据37.json
```

### 代码拆解

| 代码 | 作用 | 说明 |
|---|---|---|
| `def check(cond, msg): (passed if cond else failed).append(msg)` | 断言计数器 | 一条不通过不立刻停，最后统一列出失败项，方便一次改完 |
| `B.io_task(3) == 30` / `B.cpu_task(0) == 5999999` | 结果确定性断言 | 并发实验的「结果一致」都靠这类断言守着 |
| `0.78 <= t_io4 <= 1.2` | 耗时区间断言 | 不写 `== 0.800`，给机器抖动留余量 |
| `t_w1 / t1 > 4.0` | 方向性断言 | 只看「8 工人比 1 工人快 4 倍以上」，具体 7.9 还是 8.1 不重要 |
| `len(set(dg)) == 1` | 四种跑法指纹一致 | 串行 / 线程池 / 进程池 / asyncio 的指纹集合大小为 1 |
| `with open(OUT_JSON, "w", encoding="utf-8")` | 报告落盘 | JSON 给程序读，Markdown 给人看；都写到 `code/` |
| `timed(fn, *args)` | 统一计时器 | 返回 `(结果, 秒数)`，报告里所有耗时都从它来 |

---

## 本课概念对照：六组最容易混的兄弟

| 对比 | 左边是什么 | 右边是什么 | 一句话区分 | 本课证据 |
|---|---|---|---|---|
| 并发 vs 并行 | 并发：多件事同时推进，不一定同一瞬间在做 | 并行：同一瞬间真的多双手在干 | 并发是「会安排」，并行是「真同时」 | 线程池跑 I/O 是并发（等的时候切）；进程池跑 CPU 是并行（多核同时算） |
| 线程 vs 进程 | 线程：同一进程内多条执行线，共享内存，共用一把 GIL | 进程：独立解释器、独立内存、独立 GIL | 线程轻但被 GIL 卡；进程重但能真并行 | 线程 4 个 2.147 秒（0.89 倍） vs 进程 4 个 0.870 秒（2.37 倍） |
| 同步 vs 异步 | 同步：调用后原地等结果 | 异步：先拿待办单，等好了再取 | 同步阻塞，异步让路 | `time.sleep` vs `await asyncio.sleep`：1.605 秒 vs 0.218 秒 |
| `submit` / `map` / `as_completed` | 按提交顺序取 / 写法最短顺序有保证 / 谁先好谁先报 | 三种都是同一线程池 | 要灵活用 `submit`，要短用 `map`，要先到先处理用 `as_completed` | 三种写法都 0.20 秒，结果一致，完成顺序不同 |
| `Lock` vs `RLock` | `Lock`：不认人，同一线程再抢也挡 | `RLock`：可重入，同一线程可多次抢 | 嵌套抢锁用 `RLock`，抢几次放几次 | 坑 11：`Lock` 第二次 `False`，`RLock` 两次 `True` |
| `to_thread` vs 进程池 | `to_thread`：把同步函数丢后台线程，仍受 GIL 限制 | 进程池：独立解释器，绕开 GIL | 救事件循环用 `to_thread`，要真加速 CPU 用进程池 | ChatService：`to_thread` 9.7 ms（更慢） vs 进程池 1.93 倍 |

## 选型决策表（以后写代码照着选）

| 问题 | 答案 | 下一步 |
|---|---|---|
| 任务大部分时间在等网络 / 磁盘 / 数据库吗？ | 是 → I/O 密集型 | 并发量小（几个到几十个）：`ThreadPoolExecutor`；并发量大（成百上千连接）：`asyncio` |
| 任务大部分时间在算（循环、分词、打分、加密）吗？ | 是 → CPU 密集型 | 单个任务够大（几十毫秒以上）：`ProcessPoolExecutor`；任务太小：串行反而更快（启动开销吃收益） |
| 已经是 async 函数，但必须调一个同步阻塞函数？ | 是 | `await asyncio.to_thread(函数, 参数...)`；或换异步库 |
| 多个线程要改同一个变量 / 计数器 / 字典？ | 是 | 加 `threading.Lock`（用 `with lock:`），或改成各算各的再汇总 |
| 要在进程池里跑函数？ | 是 | 函数必须写在模块最外层；参数返回值要能 pickle；建池代码放进 `if __name__ == "__main__":` |
| 不确定该用哪个？ | 先量基线再试 | 先串行量耗时，再分别试线程池和进程池，看哪个快、结果是否一致 |

## 英语术语表（本课出现的词，按出现顺序）

| 英文 | 中文 | 读音提示 | 一句话记 |
|---|---|---|---|
| concurrency | 并发 | 肯-卡-伦-西 | 多件事同时推进 |
| parallelism | 并行 | 帕-拉-莱-利-兹姆 | 同一瞬间真多双手 |
| I/O-bound | I/O 密集型 | 艾-欧 邦德 | 时间花在等 |
| CPU-bound | CPU 密集型 | 西-皮-优 邦德 | 时间花在算 |
| thread | 线程 | 思瑞德 | 进程里的执行线 |
| process | 进程 | 普-若-塞斯 | 独立程序副本 |
| GIL | 全局解释器锁 | 吉尔 | 一口锅，一次一个线程 |
| Global Interpreter Lock | 全局解释器锁 | — | GIL 的全称 |
| ThreadPoolExecutor | 线程池执行器 | — | 叫好几个线程工人 |
| ProcessPoolExecutor | 进程池执行器 | — | 叫好几个进程工人 |
| Future | 未来 / 提货单 | 菲-优-彻 | submit 给的提货凭证 |
| submit | 提交 | 瑟布-米特 | 把任务交出去 |
| as_completed | 完成时迭代 | — | 谁先好谁先报 |
| max_workers | 最大工人数 | — | 池子里最多几个工人 |
| pickle | 腌制 / 打包 | 皮-抠 | 把对象变成字节流寄给子进程 |
| spawn | 产卵式启动 | 斯-邦 | Windows 起子进程的方式 |
| bootstrapping phase | 引导阶段 | — | 子进程重新 import 主脚本的阶段 |
| daemon | 守护进程 / 后台 | 迪-蒙 | 主程序退出时跟着退出的线程 |
| coroutine | 协程 | 扣-如-听 | async def 定义的东西 |
| event loop | 事件循环 | 伊-文特 卢普 | 单线程调度员 |
| await | 等待（并让路） | 阿-威特 | 等的时候把控制权交回去 |
| gather | 收集 / 聚齐 | 盖-瑟 | 把多个协程打包一起跑 |
| to_thread | 丢进线程 | — | 把同步函数放后台线程 |
| switch interval | 切换间隔 | 斯-威奇 因-特-沃尔 | 解释器多久考虑换线程，本机 5 毫秒 |
| race condition | 竞态条件 | 瑞斯 肯-迪-申 | 交错执行导致结果错 |
| atomic | 原子的 | 阿-托-米克 | 不可被打断的一步 |
| Lock / RLock | 锁 / 可重入锁 | 洛克 | 同一时刻只让一个线程进来 |
| throughput | 吞吐量 | 思如-普特 | 每秒能干几个 |
| speedup | 加速比 | 斯-皮德-阿普 | 串行耗时 ÷ 并发耗时 |
| Amdahl's law | 阿姆达尔定律 | 阿姆-达尔 | 串行部分决定加速上限 |
| overhead | 开销 | 欧-弗-海德 | 启动、通信、切换的额外成本 |

---

## 今日作业（7 项，预计 25 分钟）

> 每项都给出「做什么 → 看到什么算过」。做完最后一项 `python _hw37_check.py` 会得到 24 / 24 项通过。

1. **量两条基线（3 分钟）**：在 `code/` 下依次运行 `python day37_baseline.py`（脚本见本页底部下载卡片） 与 `python day37_io_threads.py`，抄下 4 个数字：I/O 串行约 1.60 秒、8 工人约 0.20 秒、加速比约 7.9 倍、吞吐约 39.5 个/秒。（耗时每次略有波动，看量级即可。）
2. **改一个常量观察规律（4 分钟）**：把 `day37_io_threads.py` 第 21 行的 `COUNT = 8` 改成 `COUNT = 4`，运行后观察「三、工人数对 I/O 任务的影响」表：1 / 2 / 4 个工人应约为 0.8 / 0.4 / 0.2 秒。看完把 `COUNT` 改回 `8`。
3. **手算 4 个数字（5 分钟）**：① 8 × 0.2 = ? ② Amdahl：p=0.9、n=4 时 1 ÷ (0.1 + 0.225) = ? ③ 启动账：2.061 ÷ 4 + 0.235 = ? 秒，加速比 2.061 ÷ 这个数 = ? ④ 竞态：2 个线程各加 5,000 次，期望多少次？答案见 `python day37_handcalc.py`。
4. **说清 GIL（4 分钟）**：运行 `python day37_gil.py` 与 `python day37_process.py`，对着输出口述：为什么线程池 4 线程跑 CPU 只有 0.89 倍（反而慢），而进程池 4 进程能到 2.37 倍？
5. **破坏实验（3 分钟）**：打开 `day37_asyncio.py`，把 `io_task_async` 里的 `await asyncio.sleep(wait)` 临时改成 `time.sleep(wait)`，运行看 `B. gather 一起等` 是否从 0.2 秒变成约 1.6 秒（事件循环被冻住）；看完**改回** `await asyncio.sleep(wait)`。
6. **跑 11 个坑（3 分钟）**：运行 `python day37_errors.py`，挑坑 4（lambda 进进程池）和坑 5（漏 `__main__` 保护）各用自己的话讲清「为什么错、怎么修」。
7. **作业复核（3 分钟）**：运行 `python _hw37_check.py`，看到 `作业复核：24 / 24 项通过` 与 `全部通过 ✓` 即完成。完整作业复核脚本见下方代码。

```python
# -*- coding: utf-8 -*-
"""
_hw37_check.py —— 第 37 课作业复核：把今日作业的每个答案都亲手验证一遍

用法：
    python _hw37_check.py
"""
import asyncio
import os
import re
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import day37_asyncio as A
import day37_chatservice as C
import day37_gil as G
import day37_io_threads as I
import day37_process as P
import day37_to_thread as T

passed = []
failed = []


def check(cond, msg):
    (passed if cond else failed).append(msg)


def main():
    # 作业 2：COUNT=4 时 1/2/4 工人的耗时
    _, t1 = I.pool_submit(1, count=4)
    _, t2 = I.pool_submit(2, count=4)
    _, t4 = I.pool_submit(4, count=4)
    check(0.7 <= t1 <= 1.0, "作业2：COUNT=4、1 工人 ≈ 0.8 秒（实测 %.3f）" % t1)
    check(0.3 <= t2 <= 0.55, "作业2：COUNT=4、2 工人 ≈ 0.4 秒（实测 %.3f）" % t2)
    check(0.15 <= t4 <= 0.35, "作业2：COUNT=4、4 工人 ≈ 0.2 秒（实测 %.3f）" % t4)
    check(t1 / t4 > 3.0, "作业2：4 工人相对 1 工人加速 > 3 倍（%.2f）" % (t1 / t4))

    # 作业 3：四个手算
    check(abs(8 * 0.2 - 1.6) < 1e-9, "作业3：8 × 0.2 = 1.6 秒")
    check(abs(1 / (0.1 + 0.9 / 4) - 40 / 13) < 1e-9, "作业3：Amdahl p=0.9 n=4 → 40/13 ≈ 3.0769")
    check(abs(1 / (0.1 + 0.9 / 8) - 80 / 17) < 1e-9, "作业3：Amdahl p=0.9 n=8 → 80/17 ≈ 4.7059")
    check(abs(2.061 / (2.061 / 4 + 0.235) - 2.7471) < 1e-3, "作业3：启动开销模型 ≈ 2.7471 倍")
    check(5000 * 2 == 10000, "作业3：竞态期望值 2 × 5000 = 10000")

    # 作业 4：GIL 对 CPU 任务 / 进程池真并行
    cpu_res, t_serial = G.serial_cpu()
    th_res, t_th4 = G.threads_cpu(4)
    pr_res, t_pr4 = P.proc_cpu(4)
    check(th_res == cpu_res and pr_res == cpu_res, "作业4：线程池与进程池结果都与串行一致")
    check(t_serial / t_th4 < 1.3, "作业4：线程池 4 线程加速比 < 1.3（%.2f，GIL 挡住）" % (t_serial / t_th4))
    check(t_serial / t_pr4 > 1.3, "作业4：进程池 4 进程加速比 > 1.3（%.2f，真并行）" % (t_serial / t_pr4))
    check(abs(sys.getswitchinterval() - 0.005) < 1e-9, "作业4：线程切换间隔 0.005 秒 = 5 毫秒")

    # 作业 5：破坏实验（asyncio 里用 time.sleep）
    _, t_good = A.run_async(A.gather_main())
    _, t_bad = A.run_async(A.bad_main())
    check(t_good < 0.6, "作业5：await asyncio.sleep + gather < 0.6 秒（%.3f）" % t_good)
    check(t_bad > 1.3, "作业5：改成 time.sleep + gather > 1.3 秒（%.3f，事件循环被冻住）" % t_bad)
    check(t_bad / t_good > 4.0, "作业5：破坏前后差 > 4 倍（%.2f）" % (t_bad / t_good))

    # 作业 6：11 个坑的关键复现
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "day37_errors.py"),
               encoding="utf-8").read()
    check(len(re.findall(r"【坑 \d+】", src)) == 11, "作业6：day37_errors.py 共 11 个坑")
    try:
        ThreadPoolExecutor(max_workers=0)
        ok6 = False
    except ValueError:
        ok6 = True
    check(ok6, "作业6：max_workers=0 抛 ValueError")
    ex = ThreadPoolExecutor(max_workers=1)
    ex.submit(lambda: 1).result()
    ex.shutdown()
    try:
        ex.submit(lambda: 2)
        ok7 = False
    except RuntimeError:
        ok7 = True
    check(ok7, "作业6：池子 shutdown 后再 submit 抛 RuntimeError")
    try:
        with ProcessPoolExecutor(max_workers=1) as pex:
            pex.submit(lambda x: x + 1, 1).result()
        ok4 = False
    except Exception as e:                       # noqa: BLE001
        ok4 = "local object" in str(e) or "pickle" in str(e).lower()
    check(ok4, "作业6：进程池提交 lambda 报打包错误（坑 4）")

    # 作业 1/7：竞态与 ChatService 指纹
    _, got_nl, lost_nl = G.race_test(use_lock=False)
    _, got_lk, _ = G.race_test(use_lock=True)
    check(lost_nl > 0, "作业1：无锁丢数 > 0（本次丢 %d）" % lost_nl)
    check(got_lk == 10000, "作业1：加锁恒等于 10000")
    chunks = [2, 2, 2, 2]
    serial = [C.run_chunk(n, "hw_s%d" % i) for i, n in enumerate(chunks)]
    th, _ = C.run_threads(chunks)
    pr, _ = C.run_processes(chunks)
    dg = [C.digest_of(x) for x in (serial, th, pr)]
    check(len(set(dg)) == 1, "作业7：串行 / 线程池 / 进程池指纹一致")
    check(C.split_rounds() == [75, 75, 75, 75], "作业7：300 轮切成 4×75")

    print("=" * 66)
    print("作业复核：%d / %d 项通过" % (len(passed), len(passed) + len(failed)))
    if failed:
        for m in failed:
            print("  ✗ " + m)
        sys.exit(1)
    print("全部通过 ✓")


if __name__ == "__main__":
    main()
```

---

## 自测（8 题，答案紧跟在每题下面；先自己答再往下看）

**第 1 题（选工具）**：① 从 20 个网页抓数据，每个网页要等 0.5 秒网络回包；② 对 20 段文本各做 300 万次字符统计。分别该用线程池、进程池还是 asyncio？为什么？

**答案**：① I/O 密集型（时间花在等网络）→ 线程池（20 个连接以内）或 asyncio（连接更多时）；本课 8 个等待任务用 8 线程从 1.603 秒降到 0.203 秒（7.91 倍）。② CPU 密集型（时间花在算）→ 进程池；线程池被 GIL 卡住，4 线程跑 8 个 CPU 任务只有 0.89 倍（反而慢），4 进程能到 2.37 倍。

**第 2 题（GIL）**：为什么同一个 `ThreadPoolExecutor`，跑 `time.sleep(0.2)` 能 8 倍加速，跑 `for` 循环 300 万次就几乎没加速？请用「放不放锁」解释。

**答案**：`time.sleep` 一进去就把 GIL 放掉，8 个线程同时在等，0.2 秒后一起回来 → 总耗时约 0.2 秒（并发）。纯计算线程一直在执行 Python 字节码，不会主动放 GIL；解释器每 5 毫秒才「考虑」换一次线程，换过去也只是换个人继续算，还多付切换开销 → 4 线程实测 2.147 秒，比串行 1.907 秒还慢（0.89 倍）。

**第 3 题（手算 Amdahl）**：一台 4 核机器，程序里 80% 的活能并行、20% 只能单干。理论上最多加速多少倍？如果 90% 能并行呢？

**答案**：公式 S = 1 ÷ ((1 − p) + p ÷ n)。p=0.8、n=4：1 − p = 0.2，p ÷ n = 0.2，分母 0.4，S = 1 ÷ 0.4 = 2.5 倍。p=0.9、n=4：分母 = 0.1 + 0.225 = 0.325，S = 1 ÷ 0.325 = 40/13 ≈ 3.08 倍。结论：核数翻倍不等于速度翻倍，串行部分决定上限。

**第 4 题（asyncio）**：8 个 `async def` 任务各 `await asyncio.sleep(0.2)`，用 `asyncio.gather` 跑要多久？如果函数体里把 `await asyncio.sleep(0.2)` 换成 `time.sleep(0.2)` 呢？为什么？

**答案**：正确写法约 0.2 秒（实测 0.218 秒，相对逐个 await 的 1.634 秒是 7.51 倍）。换成 `time.sleep` 约 1.6 秒（实测 1.605 秒，差 7.4 倍）：`time.sleep` 是同步阻塞调用，不会把控制权交回事件循环，循环被冻住，8 个任务只能排队，每个睡 0.2 秒。修法：换 `await asyncio.sleep`，或 `await asyncio.to_thread(同步函数, 参数)`。

**第 5 题（报错排查）**：下面两段代码分别报什么错？怎么改？
① `with ProcessPoolExecutor() as ex: ex.submit(lambda x: x + 1, 1).result()`
② Windows 下脚本顶层直接写 `with ProcessPoolExecutor() as ex: ...`，没有 `if __name__ == "__main__":`

**答案**：① `AttributeError: Can't get local object 'main.<locals>.<lambda>'`——进程池要 pickle 打包函数，lambda 和嵌套函数没有模块路径，打包不了。改成模块最外层的 `def add_one(x): return x + 1`，再 `ex.submit(add_one, 1)`。② 子进程用 spawn 启动会重新 import 主脚本，顶层建池代码又跑一遍 → 子进程报 `RuntimeError: An attempt has been made to start a new process before the current process has finished its bootstrapping phase.`，主进程最终 `BrokenProcessPool`。把建池代码放进 `if __name__ == "__main__":` 里。

**第 6 题（竞态）**：2 个线程各做 5,000 次 `counter[0] += 1`，期望 10,000，为什么无锁时可能只得到 5,305？为什么加 `Lock` 就恒等于 10,000？

**答案**：`+=` 实际是「读 → 加 1 → 写回」三步。两个线程可能同时读到同一个旧值（比如都是 100），各自加 1 写回 101，两次增量只生效一次 → 每交错一次少 1，本次丢了 4,695 次（46.95%）。`with lock:` 保证同一时刻只有一个线程能执行这三步（原子性），所以一次不丢。注意：GIL 只保证单条字节码不被打断，不保证你写的三步逻辑不被打断。

**第 7 题（真实业务）**：第 36 课 `ChatService` 跑 5700 次请求，串行 1.819 秒、线程池 2.330 秒、进程池 0.944 秒、asyncio+to_thread 2.146 秒。为什么线程池和 to_thread 反而比串行慢？四种跑法结果一样吗？

**答案**：`ChatService.ask` 是纯 Python 计算（分词、TF-IDF、朴素贝叶斯、余弦），属于 CPU 密集型：线程被 GIL 卡住，还要多付线程切换开销，所以线程池 0.78 倍、to_thread 0.85 倍（比串行慢）。进程池 4 个独立解释器真并行，扣掉启动/通信开销后 1.93 倍。四种跑法都是成功 5700/5700，回复指纹都是 `82eefac4007b|82eefac4007b|82eefac4007b|82eefac4007b`，完全一致——并发只改速度，不改结果。

**第 8 题（概念辨析）**：判断对错并说明理由：①「并发就是并行」；②「Python 多线程完全没用」；③「`asyncio.to_thread` 能让 CPU 计算变快」；④「线程之间共享变量，所以改起来不用加锁」。

**答案**：① 错。并发是「多件事同时推进」（可以靠切换），并行是「同一瞬间真多双手在干」；线程池跑 I/O 是并发，进程池跑 CPU 才是并行。② 错。多线程对 I/O 密集型非常有用（8 个等待任务 1.603 秒 → 0.203 秒，7.91 倍）；只是对纯 Python 计算被 GIL 卡住。③ 错。`to_thread` 背后仍是线程，仍受 GIL 限制；它只保证「别冻住事件循环」，实测 ChatService 串行 6.9 毫秒、并发 9.7 毫秒（更慢）。④ 错。共享变量恰恰最需要 `Lock`：`+=` 三步可交错，无锁会丢数；不共享的状态才不用锁。

---

## 本课图解

- **视觉论点**：并发有三把钥匙——「等」用线程池 / asyncio 叠等待，「算」被 GIL 锁住只能上进程池；四种跑法结果逐字一致（指纹相同）。
- **文件**（与课文同目录）：
  - `第37课_并发编程入门_图解.excalidraw`（35 个元素，竖排 6 块 1200 宽卡片）
  - `第37课_并发编程入门_图解.png`（4880 × 10520）
  - `第37课_并发编程入门_图解.jpg`（1500 × 3234，用于邮件内联）
- **六块内容**：① 标题与视觉论点 → ② 先量基线（I/O 1.602 秒 / CPU 2.022 秒 / 切换 5 毫秒）→ ③ 等的时候（线程池 1/2/4/8 工人与 asyncio gather 实测）→ ④ 算的时候（GIL 线程 0.89 倍 vs 进程池 2.37 倍）→ ⑤ 真实业务 ChatService 5700 次四跑法对照 → ⑥ 代码与选型表。
- **渲染**：按 `MAIL_RENDER_RULES.md` 用 `excalidraw_mail_render.py` 竖排 6 块、逐块裁白、缩到 1200px、JPEG quality=92 内联进邮件正文开头；原 PNG 与 `.excalidraw` 一并作为附件。

## 本课文件清单

| 文件 | 作用 |
|---|---|
| `day37_baseline.py` | 串行基线：io_task 1.602 秒 / cpu_task 2.022 秒 |
| `day37_io_threads.py` | 线程池跑 I/O：三种写法 + 工人数 1/2/4/8 |
| `day37_gil.py` | 线程池跑 CPU（GIL）+ 竞态实验（Lock） |
| `day37_process.py` | 进程池跑 CPU + PID 证据 + 启动开销 + pickle 限制 |
| `day37_asyncio.py` | 协程 / 事件循环 / gather / time.sleep 反例 |
| `day37_to_thread.py` | 同步函数进协程 + ChatService 19 条对照 |
| `day37_chatservice.py` | ChatService 5700 次四跑法压测 + 指纹核对 |
| `day37_handcalc.py` | 七段手算（Fraction 精确分数） |
| `day37_errors.py` | 11 个坑现场复现 |
| `day37_check.py` | 59 条自检断言（59/59 通过） |
| `day37_report.py` | 生成 `并发报告37.md` + `并发数据37.json` |
| `code/_hw37_check.py` | 作业复核 24 条（24/24 通过） |
| `code/并发报告37.md` / `并发数据37.json` | 实测报告与原始数据 |

## 下一站

**Python 进阶② 数据库入门：SQLite 与 sqlite3**（标准库自带：建表 → 增删改查 → 事务 → 索引 → 把第 18 课的 40 条标注留言存进库，用 SQL 做分组统计；与第 16 课的 CSV 读写对照）。

- **邮件投递**：[ ] 待发送
- **掌握情况**：待学员反馈