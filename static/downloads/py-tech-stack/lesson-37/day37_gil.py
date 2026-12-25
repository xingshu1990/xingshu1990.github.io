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
