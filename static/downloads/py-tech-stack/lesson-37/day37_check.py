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
