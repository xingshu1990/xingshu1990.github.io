# -*- coding: utf-8 -*-
"""第 47 课：异步编程（asyncio 单线程高并发，承接第 46 课多线程）

运行命令（在本文件所在目录执行）：
    python 第47课_异步编程.py

本课只用已学语法（函数、循环、列表、字典、字符串、f-string、if、import、assert）
加本课新知 asyncio（async def / await / create_task / gather / Semaphore / run）。
网络等待用 asyncio.sleep 在本地模拟，不依赖外网，结果可重复验证。
"""
import asyncio
import threading
import time

LINE = "=" * 64


# ---------------------------------------------------------------------------
# 段 1：生活引入 + 串行 vs 多线程 vs 异步协程（8 个任务，每个等网络 0.30 秒）
# ---------------------------------------------------------------------------
async def fetch_one(name, delay):
    """模拟一次网络请求：await asyncio.sleep 期间让出 CPU，不占着线程死等。"""
    await asyncio.sleep(delay)
    return name + "完成"


def thread_worker(name, delay, out, idx):
    """多线程版工人：time.sleep 会占用本线程，但会释放 GIL 让别的线程跑。"""
    time.sleep(delay)
    out[idx] = name + "完成"


def section1():
    print(LINE)
    print("段 1：生活引入——一个服务员照看 8 桌客人，三种方式等 8 份菜")
    print(LINE)
    jobs = [("订单" + str(i), 0.30) for i in range(1, 9)]  # 8 个任务，各等 0.30 秒

    # 方式一：串行，一个接一个等
    t0 = time.perf_counter()
    serial_res = []
    for name, d in jobs:
        time.sleep(d)
        serial_res.append(name + "完成")
    serial_t = time.perf_counter() - t0

    # 方式二：多线程，开 8 个线程同时等
    t0 = time.perf_counter()
    threads = []
    mt_res = [None] * len(jobs)
    for idx, (name, d) in enumerate(jobs):
        th = threading.Thread(target=thread_worker, args=(name, d, mt_res, idx))
        th.start()
        threads.append(th)
    for th in threads:
        th.join()  # 等所有线程收工
    mt_t = time.perf_counter() - t0

    # 方式三：异步协程，一个线程里靠 await 轮转 8 个任务
    async def run_async():
        t_start = time.perf_counter()
        res = await asyncio.gather(*[fetch_one(n, d) for n, d in jobs])
        return res, time.perf_counter() - t_start

    async_res, async_t = asyncio.run(run_async())

    print(f"串行：   {serial_t:.4f} 秒，完成 {len(serial_res)} 个")
    print(f"多线程： {mt_t:.4f} 秒，完成 {len(mt_res)} 个，线程数 {len(threads)}")
    print(f"异步：   {async_t:.4f} 秒，完成 {len(async_res)} 个，线程名 {threading.current_thread().name}")
    print(f"异步结果前 3 项：{async_res[:3]}")
    # 三种方式结果内容完全一致（顺序也一致）
    assert serial_res == mt_res == async_res
    print("核对：三种方式结果完全一致 True")


# ---------------------------------------------------------------------------
# 段 2：async def 与 await 真相 + 执行轨迹（看「切换」发生在哪里）
# ---------------------------------------------------------------------------
async def traced_worker(tag, delay, log, t0):
    log.append(f"{tag}开始@{time.perf_counter() - t0:.2f}s")
    await asyncio.sleep(delay)  # 让出点：这里等的时候，事件循环切去跑别人
    log.append(f"{tag}结束@{time.perf_counter() - t0:.2f}s")
    return tag + "结果"


def section2():
    print("\n" + LINE)
    print("段 2：async def 定义的是协程，await 才是「切出去让别人干」的开关")
    print(LINE)

    # 直接调用 async def 函数不会马上执行函数体，而是返回一个 coroutine 对象（点菜单）
    coro = fetch_one("演示", 0.01)
    print(f"直接调用 fetch_one 得到：类型 {type(coro).__name__}，内容 {coro}")
    coro.close()  # 本例只展示对象、不运行，关闭它避免未运行警告

    def normal_func():
        return 42

    print(f"普通函数 normal_func() 直接返回：{normal_func()}(int)")

    async def demo():
        t0 = time.perf_counter()
        log = []
        # gather 同时启动「甲(0.2s)」和「乙(0.1s)」
        res = await asyncio.gather(
            traced_worker("甲(0.2s)", 0.2, log, t0),
            traced_worker("乙(0.1s)", 0.1, log, t0),
        )
        return log, res

    log, res = asyncio.run(demo())
    print("执行轨迹（注意谁在 await 处先交出了话筒）：")
    for line in log:
        print("  " + line)
    print(f"返回值：{res}")


# ---------------------------------------------------------------------------
# 段 3：create_task 建任务 + gather 收结果「按传入顺序，不按完成先后」
# ---------------------------------------------------------------------------
async def job_with_done_log(tag, delay, done_list):
    await asyncio.sleep(delay)
    done_list.append(tag)  # 谁先醒谁先把名字写进完成榜
    return tag + "的数据"


async def demo_tasks():
    done_list = []
    specs = [("甲(0.30s)", 0.30), ("乙(0.10s)", 0.10), ("丙(0.25s)", 0.25), ("丁(0.05s)", 0.05)]
    # create_task：把协程包成「已经排进事件循环任务表」的任务
    tasks = [asyncio.create_task(job_with_done_log(tag, d, done_list)) for tag, d in specs]
    res = await asyncio.gather(*tasks)
    return done_list, res


def section3():
    print("\n" + LINE)
    print("段 3：create_task 与 gather——谁先做完和返回顺序是两回事")
    print(LINE)
    done_list, res = asyncio.run(demo_tasks())
    print(f"实际完成先后：{done_list}")
    print(f"gather 返回顺序：{res}")
    # 返回顺序严格等于传入顺序（甲、乙、丙、丁）
    assert res == ["甲(0.30s)的数据", "乙(0.10s)的数据", "丙(0.25s)的数据", "丁(0.05s)的数据"]
    print("核对：gather 按传入顺序排列结果 True（即使丁最先做完）")


# ---------------------------------------------------------------------------
# 段 4：限流闸门 asyncio.Semaphore + 为什么协程里统计计数不用 Lock
# ---------------------------------------------------------------------------
async def limited_fetch(name, delay, sem, stat):
    async with sem:  # 拿到一个名额才进门；名额满时在门口 await 排队，不占 CPU
        stat["active"] += 1  # 普通代码，从上一句到这里没有 await，不会被切走
        if stat["active"] > stat["max_active"]:
            stat["max_active"] = stat["active"]
        await asyncio.sleep(delay)  # 切换点：别的协程可能趁现在进来
        stat["active"] -= 1
        return name + "完成"


async def demo_semaphore(limit_n):
    sem = asyncio.Semaphore(limit_n)  # 闸门宽 limit_n：同时最多放 limit_n 个进去
    stat = {"active": 0, "max_active": 0}
    t0 = time.perf_counter()
    names = ["请求" + str(i) for i in range(20)]
    res = await asyncio.gather(*[limited_fetch(n, 0.05, sem, stat) for n in names])
    elapsed = time.perf_counter() - t0
    return res, stat["max_active"], elapsed


def section4():
    print("\n" + LINE)
    print("段 4：并发闸门 Semaphore——100 个客人也别一下挤爆柜台")
    print(LINE)
    res_all, max_all, t_all = asyncio.run(demo_semaphore(20))  # 闸门开 20 = 全放
    res_lim, max_lim, t_lim = asyncio.run(demo_semaphore(4))   # 闸门开 4 = 分批放

    print(f"不限流(开20)：耗时 {t_all:.4f}s，同一时刻最多在跑 {max_all} 个")
    print(f"限流(开4)：  耗时 {t_lim:.4f}s，同一时刻最多在跑 {max_lim} 个")
    print(f"限流结果前 4 项：{res_lim[:4]}")
    assert res_all == res_lim and max_all == 20 and max_lim == 4
    print("核对：限流最多同时在跑恰为 4，结果与不限流一致 True")


# ---------------------------------------------------------------------------
# 段 5：异步不是加速器——CPU 密集不提速 + 多线程与异步适用场景对比
# ---------------------------------------------------------------------------
def cpu_heavy(n):
    """纯 Python 计算：一直占着 CPU，没有 I/O 等待。"""
    total = 0
    for i in range(n):
        total += (i * i) % 7
    return total


async def cpu_async(n):
    # 注意：这里没有 await，协程一旦开始就会一口气算完才交还话筒
    return cpu_heavy(n)


def section5():
    print("\n" + LINE)
    print("段 5：复杂度与边界——异步省的是「等待与线程开销」，不是计算本身")
    print(LINE)
    n = 300000
    t0 = time.perf_counter()
    sync_res = [cpu_heavy(n) for _ in range(4)]
    t_sync = time.perf_counter() - t0

    async def run_cpu_async():
        t_s = time.perf_counter()
        r = await asyncio.gather(cpu_async(n), cpu_async(n), cpu_async(n), cpu_async(n))
        return r, time.perf_counter() - t_s

    async_res, t_async = asyncio.run(run_cpu_async())
    ratio = t_async / t_sync
    print(f"4 份纯计算({n}次循环)：同步 {t_sync:.4f}s vs 异步 {t_async:.4f}s（比值 {ratio:.2f}x，无提速）")
    assert sync_res == async_res

    # 同样是 100 个轻 I/O 等待（0.03s），多线程池 vs 异步
    def mt_job():
        time.sleep(0.03)
        return 1

    t0 = time.perf_counter()
    ths = [threading.Thread(target=mt_job) for _ in range(100)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    t_mt100 = time.perf_counter() - t0

    async def io100():
        t_s = time.perf_counter()
        await asyncio.gather(*[fetch_one(str(i), 0.03) for i in range(100)])
        return time.perf_counter() - t_s

    t_io100 = asyncio.run(io100())
    print(f"100 个 I/O 等待(0.03s)：多线程 100 个 Thread 耗时 {t_mt100:.4f}s vs 异步协程 {t_io100:.4f}s")
    print("选型口诀：少量并发 I/O 用多线程省事；海量并发 I/O 用异步轻省；纯计算两者都不提速。")


# ---------------------------------------------------------------------------
# 段 6：实战「限流并发拉取 15 家门店订单」+ 边界 + 三错误与正解实测
# ---------------------------------------------------------------------------
STORES = [
    ("门店A", 320, 0.08), ("门店B", 580, 0.05), ("门店C", 210, 0.12),
    ("门店D", 900, 0.06), ("门店E", 450, 0.10), ("门店F", 760, 0.04),
    ("门店G", 180, 0.09), ("门店H", 640, 0.07), ("门店I", 520, 0.11),
    ("门店J", 330, 0.05), ("门店K", 410, 0.08), ("门店L", 870, 0.06),
    ("门店M", 260, 0.09), ("门店N", 690, 0.07), ("门店O", 150, 0.04),
]


async def query_store(shop, amount, delay, sem):
    """带限流闸门的单店查询协程；返回字典保持已学结构。"""
    async with sem:
        await asyncio.sleep(delay)
        return {"shop": shop, "amount": amount}


async def fetch_all_stores(limit_n):
    sem = asyncio.Semaphore(limit_n)
    tasks = [query_store(s, a, d, sem) for s, a, d in STORES]
    return await asyncio.gather(*tasks)


def section6():
    print("\n" + LINE)
    print("段 6：实战——并发拉取 15 家门店营业额（限流 5 个）+ 边界与三错误实测")
    print(LINE)

    # 基准：串行查询（正确性基准）
    t0 = time.perf_counter()
    base_rows = []
    for s, a, d in STORES:
        time.sleep(d)
        base_rows.append({"shop": s, "amount": a})
    t_serial = time.perf_counter() - t0

    # 异步限流并发查询
    t0 = time.perf_counter()
    rows = asyncio.run(fetch_all_stores(5))
    t_conc = time.perf_counter() - t0

    total = sum(r["amount"] for r in rows)
    top3 = sorted(rows, key=lambda r: r["amount"], reverse=True)[:3]
    top3_txt = "、".join(f"{r['shop']}({r['amount']}元)" for r in top3)
    print(f"串行拉取：{t_serial:.4f}s；异步限流 5 并发：{t_conc:.4f}s（约快 {t_serial / t_conc:.2f} 倍）")
    print(f"门店数 {len(rows)}，总营业额 {total} 元，营业额前三：{top3_txt}")
    assert rows == base_rows  # 结果与串行逐字一致

    # 边界：空任务列表与零等待立即返回值
    async def boundary_demo():
        empty = await asyncio.gather()  # 在运行中的事件循环里调用，传 0 个任务
        val = await asyncio.sleep(0, result=42)  # sleep(0) 只让出一次调度立刻回来
        return empty, val

    empty_res, val42 = asyncio.run(boundary_demo())
    print(f"边界：gather 空任务返回 {empty_res}；sleep(0, result=42) 返回 {val42}")

    # 三个错误用独立 globals 分别 compile + exec 实测
    print("三错误实测（独立作用域运行）：")

    # 错误 1（崩溃型）：协程里再调 asyncio.run 嵌套启动事件循环 → RuntimeError
    src1 = (
        "async def inner():\n"
        "    return 1\n"
        "async def outer():\n"
        "    c = inner()\n"
        "    try:\n"
        "        return asyncio.run(c)\n"
        "    finally:\n"
        "        c.close()\n"
        "asyncio.run(outer())\n"
    )
    try:
        exec(compile(src1, "<错误1>", "exec"), {"asyncio": asyncio})
        print("  错误1 意外未报错")
    except Exception as e:
        print(f"  错误1(崩溃) {type(e).__name__}: {e}")

    # 错误 2（静默错）：调用协程忘写 await，拿到 coroutine 对象而不是真实结果
    src2 = (
        "async def fetch():\n"
        "    await asyncio.sleep(0.01)\n"
        "    return 99\n"
        "async def main():\n"
        "    r = fetch()\n"
        "    t = type(r).__name__\n"
        "    r.close()\n"
        "    return t\n"
        "result = asyncio.run(main())\n"
    )
    g2 = {"asyncio": asyncio}
    exec(compile(src2, "<错误2>", "exec"), g2)
    print(f"  错误2(静默) 忘 await 得到变量 r 的类型是 {g2['result']!r}（期望 99，结果悄悄错）")

    # 错误 3（静默错·慢）：协程里用阻塞的 time.sleep 代替 await asyncio.sleep，并发退化成串行
    src3 = (
        "def make_job(is_bad):\n"
        "    async def job():\n"
        "        if is_bad:\n"
        "            time.sleep(0.15)\n"
        "        else:\n"
        "            await asyncio.sleep(0.15)\n"
        "        return 1\n"
        "    return job\n"
        "async def main(is_bad):\n"
        "    job = make_job(is_bad)\n"
        "    t0 = time.perf_counter()\n"
        "    res = await asyncio.gather(job(), job(), job(), job())\n"
        "    return round(time.perf_counter() - t0, 3), res\n"
        "bad = asyncio.run(main(True))\n"
        "good = asyncio.run(main(False))\n"
    )
    g3 = {"asyncio": asyncio, "time": time}
    exec(compile(src3, "<错误3>", "exec"), g3)
    bad_t, bad_res = g3["bad"]
    good_t, good_res = g3["good"]
    print(f"  错误3(静默) 用 time.sleep：4 个任务耗时 {bad_t:.3f}s，结果 {bad_res}")
    print(f"  正解3 用 await asyncio.sleep：耗时 {good_t:.3f}s，结果 {good_res}")

    # 三个正解核对（错误1 正解：外层统一一个 asyncio.run，内部只 await）
    src1_fix = (
        "async def inner():\n"
        "    await asyncio.sleep(0)\n"
        "    return 1\n"
        "async def outer():\n"
        "    return await inner()\n"
        "result = asyncio.run(outer())\n"
    )
    g1f = {"asyncio": asyncio}
    exec(compile(src1_fix, "<正解1>", "exec"), g1f)
    assert g1f["result"] == 1

    src2_fix = (
        "async def fetch():\n"
        "    await asyncio.sleep(0.01)\n"
        "    return 99\n"
        "async def main():\n"
        "    return await fetch()\n"
        "result = asyncio.run(main())\n"
    )
    g2f = {"asyncio": asyncio}
    exec(compile(src2_fix, "<正解2>", "exec"), g2f)
    assert g2f["result"] == 99
    assert bad_res == good_res and good_t < bad_t * 0.5
    print("核对：三个正解 assert 全部通过，总耗时断言通过")


if __name__ == "__main__":
    section1()
    section2()
    section3()
    section4()
    section5()
    section6()
    print("\n全部 6 段运行完毕，退出码 0。")
