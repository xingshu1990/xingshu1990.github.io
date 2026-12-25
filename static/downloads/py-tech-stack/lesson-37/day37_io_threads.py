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
