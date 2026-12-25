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
