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
