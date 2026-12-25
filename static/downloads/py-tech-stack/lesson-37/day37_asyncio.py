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
