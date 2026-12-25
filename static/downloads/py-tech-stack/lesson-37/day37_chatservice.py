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
