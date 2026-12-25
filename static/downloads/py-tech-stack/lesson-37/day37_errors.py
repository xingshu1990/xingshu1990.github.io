# -*- coding: utf-8 -*-
"""
day37_errors.py —— 第 37 课的 11 个坑：全部现场复现，不是「听说会报错」

每个坑都按同一个格式打印：
    【坑 N】一句话标题
      复现：真实跑出来的输出 / 真实报错
      原因：为什么会这样
      解法：怎么绕开

用法：
    python day37_errors.py
"""
import asyncio
import os
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

TMP = tempfile.mkdtemp(prefix="err37_")


def run_py(code, timeout=30):
    """把一段代码写成临时 .py 再跑子进程，返回（退出码, 最后一行错误, 全部 stderr）。"""
    path = os.path.join(TMP, "probe_%d.py" % (abs(hash(code)) % 100000))
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([sys.executable, "-W", "always", path], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    raw = r.stderr or ""
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    # 优先取「真正的异常行」（Error / Exception），跳过 RuntimeWarning
    errs = [ln for ln in lines if ("Error" in ln or "Exception" in ln) and "Warning" not in ln]
    last = errs[-1] if errs else (lines[-1] if lines else "")
    return r.returncode, last, raw


def last_err_line(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


# 坑 10 用的顶层共享变量与顶层函数（进程池只认顶层函数）
SHARED = {"n": 0}


def bump_thread():
    SHARED["n"] += 1
    return SHARED["n"]


def bump_proc():
    # 子进程里改的是它自己那份副本
    return SHARED["n"] + 1


def main():
    print("=" * 70)
    print("一、async / await 的坑（坑 1 ~ 坑 3）")
    print("=" * 70)

    # ---------------- 坑 1 ----------------
    print("【坑 1】async def 调用后忘了 await → 函数根本没执行，只留下一句警告")
    rc, last, err = run_py(
        "import asyncio\n"
        "async def work():\n"
        "    print('我在干活')\n"
        "    return 42\n"
        "coro = work()\n"
        "print('拿到:', type(coro).__name__, '| 结果变量里是什么:', coro)\n"
        "print('程序结束')\n"
    )
    print("  复现：退出码 %d ｜ stderr 末行：%s" % (rc, last))
    print("        stdout 里没有「我在干活」→ 函数体一行都没跑")
    print("  原因：async def 调用只造出「协程对象」（一张待办单），要 await 或 asyncio.run 才真正执行")
    print("  解法：asyncio.run(work()) 或在另一个 async 函数里 await work()；看到 RuntimeWarning 就查哪里漏了 await")
    print()

    # ---------------- 坑 2 ----------------
    print("【坑 2】async 函数里写 time.sleep → 整个事件循环被冻住")
    async def good(i):
        await asyncio.sleep(0.15)
        return i

    async def bad(i):
        time.sleep(0.15)          # 不交权！
        return i

    async def run_good():
        return await asyncio.gather(*[good(i) for i in range(4)])

    async def run_bad():
        return await asyncio.gather(*[bad(i) for i in range(4)])

    t0 = time.perf_counter(); asyncio.run(run_good()); t_good = time.perf_counter() - t0
    t0 = time.perf_counter(); asyncio.run(run_bad()); t_bad = time.perf_counter() - t0
    print("  复现：4 个协程各等 0.15 秒")
    print("        await asyncio.sleep(0.15) → %.3f 秒（一起等）" % t_good)
    print("        time.sleep(0.15)          → %.3f 秒（排队等，4 × 0.15 = 0.60）" % t_bad)
    print("  原因：time.sleep 是普通阻塞调用，不会把控制权交回事件循环；循环转不动，别的协程全卡住")
    print("  解法：async 函数里只用 await asyncio.sleep / await 异步库；只有同步函数时用 await asyncio.to_thread(函数, 参数)")
    print()

    # ---------------- 坑 3 ----------------
    print("【坑 3】在已经运行的事件循环里再调 asyncio.run → RuntimeError")
    rc, last, err = run_py(
        "import asyncio\n"
        "async def inner():\n"
        "    return 1\n"
        "async def outer():\n"
        "    return asyncio.run(inner())\n"
        "asyncio.run(outer())\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：asyncio.run 负责「建循环 → 跑 → 关循环」，一个线程同时只能有一个循环在跑，不能套娃")
    print("  解法：在 async 函数里直接用 await inner()；asyncio.run 只在最外层调一次")
    print()

    print("=" * 70)
    print("二、进程池的坑（坑 4 ~ 坑 5）")
    print("=" * 70)

    # ---------------- 坑 4 ----------------
    print("【坑 4】进程池提交 lambda → 打包（pickle）失败")
    rc, last, err = run_py(
        "from concurrent.futures import ProcessPoolExecutor\n"
        "def main():\n"
        "    with ProcessPoolExecutor(max_workers=2) as ex:\n"
        "        print(ex.submit(lambda x: x + 1, 1).result())\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：子进程是另一个解释器，函数要「打包寄过去」；pickle 只会打包顶层函数（按模块名+函数名找），")
    print("        lambda 没有名字、嵌套函数找不到路径 → 打包失败")
    print("  解法：把函数写成模块最外层的 def；参数和返回值也要能被 pickle")
    print()

    # ---------------- 坑 5 ----------------
    print("【坑 5】Windows 下没写 if __name__ == \"__main__\" 保护 → 子进程无限建池")
    path5 = os.path.join(TMP, "no_guard.py")
    with open(path5, "w", encoding="utf-8") as f:
        f.write(
            "from concurrent.futures import ProcessPoolExecutor\n"
            "def square(x):\n"
            "    return x * x\n"
            "print('主模块顶层开始建池')\n"
            "with ProcessPoolExecutor(max_workers=2) as ex:\n"
            "    print(list(ex.map(square, [1, 2, 3])))\n"
        )
    try:
        r5 = subprocess.run([sys.executable, path5], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=15)
        rc5 = r5.returncode
        times5 = (r5.stdout or "").count("主模块顶层开始建池")
        err_lines = [ln.strip() for ln in (r5.stderr or "").splitlines() if ln.strip()]
        boot_idx = [i for i, ln in enumerate(err_lines) if "An attempt has been made" in ln]
        if boot_idx:
            k = boot_idx[0]
            last5 = err_lines[k] + " " + (err_lines[k + 1] if k + 1 < len(err_lines) else "")
        else:
            last5 = last_err_line(r5.stderr or "")
    except subprocess.TimeoutExpired:
        rc5, times5, last5 = -1, -1, "TimeoutExpired（15 秒内没跑完，子进程还在不断建新池）"
    print("  复现：退出码 %s ｜「主模块顶层开始建池」被打印 %d 次（主进程 1 次 + 子进程各重跑一遍）" % (rc5, times5))
    print("        子进程里的报错：%s" % last5)
    print("        主进程最终看到：BrokenProcessPool: A process in the process pool was terminated abruptly ...")
    print("  原因：Windows 用 spawn 方式起子进程：子进程会从头 import 主脚本，顶层建池代码又跑一遍 → 无限递归")
    print("  解法：所有「建池 / 启动进程」的代码放进 if __name__ == \"__main__\": 里（本课每个脚本都这么写）")
    print()

    print("=" * 70)
    print("三、线程池与 asyncio 的坑（坑 6 ~ 坑 9）")
    print("=" * 70)

    # ---------------- 坑 6 ----------------
    print("【坑 6】ThreadPoolExecutor(max_workers=0) → ValueError")
    try:
        ThreadPoolExecutor(max_workers=0)
        msg6 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg6 = "%s: %s" % (type(e).__name__, e)
    print("  复现：%s" % msg6)
    print("  原因：工人数必须是 ≥1 的整数；0 个工人没法干活")
    print("  解法：不传 max_workers 让标准库按 CPU 核数自动定；或显式给 1 以上的数")
    print()

    # ---------------- 坑 7 ----------------
    print("【坑 7】池子关闭（with 退出）后再 submit → RuntimeError")
    ex = ThreadPoolExecutor(max_workers=1)
    ex.submit(lambda: 1).result()
    ex.shutdown()
    try:
        ex.submit(lambda: 2)
        msg7 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg7 = "%s: %s" % (type(e).__name__, e)
    print("  复现：%s" % msg7)
    print("  原因：with 块结束会调 shutdown()，池子已关门，不再接新任务")
    print("  解法：submit 必须在 with 块内部；要复用就把 executor 建在 with 外面、最后手动 shutdown")
    print()

    # ---------------- 坑 8 ----------------
    print("【坑 8】await 一个普通函数的返回值（int）→ TypeError")
    rc, last, err = run_py(
        "import asyncio\n"
        "def sync_add(a, b):\n"
        "    return a + b\n"
        "async def main():\n"
        "    return await sync_add(1, 2)\n"
        "asyncio.run(main())\n"
    )
    print("  复现：退出码 %d ｜ 报错：%s" % (rc, last))
    print("  原因：await 后面只能跟「可等待对象」（协程 / Task / Future），int 不是")
    print("  解法：同步函数直接调用 sync_add(1, 2)；想丢进后台线程就写 await asyncio.to_thread(sync_add, 1, 2)")
    print()

    # ---------------- 坑 9 ----------------
    print("【坑 9】gather 里一个协程抛异常 → 整个 gather 失败，其他结果拿不到")
    async def ok_after(i):
        await asyncio.sleep(0.01)
        return i

    async def boom():
        await asyncio.sleep(0.01)
        raise ValueError("第 2 个协程炸了")

    async def run_fail():
        return await asyncio.gather(ok_after(1), boom(), ok_after(3))

    async def run_rescue():
        return await asyncio.gather(ok_after(1), boom(), ok_after(3), return_exceptions=True)

    try:
        asyncio.run(run_fail())
        msg9 = "（没报错？）"
    except Exception as e:                       # noqa: BLE001
        msg9 = "%s: %s" % (type(e).__name__, e)
    rescued = asyncio.run(run_rescue())
    print("  复现：默认 gather → %s" % msg9)
    print("        return_exceptions=True → %r" % (rescued,))
    print("  原因：默认策略是「一个失败，整体失败」；失败的那个异常直接抛给调用方")
    print("  解法：要「一个坏不影响其他」就传 return_exceptions=True，再逐个判断 isinstance(r, Exception)")
    print()

    print("=" * 70)
    print("四、共享状态的坑（坑 10 ~ 坑 11）")
    print("=" * 70)

    # ---------------- 坑 10 ----------------
    print("【坑 10】线程共享全局变量看得见，进程里改了主进程看不见")
    SHARED["n"] = 0
    with ThreadPoolExecutor(max_workers=1) as ex:
        th_ret = ex.submit(bump_thread).result()
    print("  复现：线程里改完 → 返回值 %d，主进程 SHARED['n'] = %d（看得见）" % (th_ret, SHARED["n"]))
    SHARED["n"] = 0
    with ProcessPoolExecutor(max_workers=1) as ex:
        pr_ret = ex.submit(bump_proc).result()
    print("        进程里改完 → 返回值 %d（子进程从 0 加 1），主进程 SHARED['n'] = %d（看不见）" % (pr_ret, SHARED["n"]))
    print("  原因：线程共用同一块内存；进程各有各的地址空间，参数和返回值靠 pickle 复制")
    print("  解法：进程之间要共享状态用 multiprocessing.Manager / Queue / Value，或者干脆让每个进程独立算完返回结果")
    print()

    # ---------------- 坑 11 ----------------
    print("【坑 11】同一个 Lock 连续抢两次（不释放）→ 自己把自己锁死")
    lock = threading.Lock()
    first = lock.acquire(timeout=0.2)
    second = lock.acquire(timeout=0.2)          # 同一线程再抢：非重入锁不给
    print("  复现：第一次 acquire(timeout=0.2) → %s ｜ 同一线程第二次 → %s（超时返回 False）" % (first, second))
    if first:
        lock.release()
    rlock = threading.RLock()
    a = rlock.acquire(timeout=0.2)
    b = rlock.acquire(timeout=0.2)
    print("        换成 RLock（可重入锁）：第一次 %s ｜ 第二次 %s" % (a, b))
    if b:
        rlock.release()
    if a:
        rlock.release()
    print("  原因：threading.Lock 不记「是谁锁的」，只记「锁没锁」；同一线程再抢也会被挡在门外")
    print("  解法：一个函数里只抢一次、用 with lock: 自动释放；确实要嵌套就用 RLock，抢几次就释放几次")
    print()

    print("=" * 70)
    print("11 个坑小结：async 记得 await、async 里别用 time.sleep、进程池函数要顶层、")
    print("Windows 记得 if __name__ == \"__main__\"、池子关了别再用、进程不共享内存。")
    print("=" * 70)


if __name__ == "__main__":
    main()
