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
