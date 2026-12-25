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
