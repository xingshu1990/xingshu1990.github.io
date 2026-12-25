# -*- coding: utf-8 -*-
"""
第46课 并发与多线程（第四阶段 · 算法优化与综合应用 · 第 5 课）
承接第45课「一份数据怎么省内存」，本课换一个维度：
一个任务太慢，能不能「同时干几件事」？

用 threading 从「串行下载 vs 多线程下载」切入，讲清：
线程与进程、并发与并行、GIL、I/O 密集型与 CPU 密集型、线程安全与锁、线程池。

只使用已学语法与本课新知：print、f-string、列表/字典、函数、循环、if、
import threading/time/concurrent.futures、assert、try/except、lambda。
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def line(tag):
    print("\n" + "=" * 62)
    print(tag)
    print("=" * 62)


# ============================================================
# 段1：生活引入 —— 串行 vs 多线程（I/O 密集型，用 sleep 模拟网络等待）
# ============================================================
line("段1 · 生活引入：一个人挨个烧水，和同时开几个锅")

FILES = [
    ("报告A.pdf", 0.30),
    ("报告B.pdf", 0.30),
    ("图片C.png", 0.30),
    ("图片D.png", 0.30),
    ("视频E.mp4", 0.30),
    ("视频F.mp4", 0.30),
    ("数据G.csv", 0.30),
    ("数据H.csv", 0.30),
]


def download(name, delay):
    """模拟下载一个文件：真正耗时的是「等网络」，用 sleep 代替。"""
    time.sleep(delay)          # 等待期间线程会释放 GIL，别的线程可以干活
    return name


# --- 串行：一个接一个 ---
t0 = time.perf_counter()
serial_done = []
for name, delay in FILES:
    serial_done.append(download(name, delay))
serial_time = time.perf_counter() - t0

# --- 多线程：同时发起 8 个下载 ---
t0 = time.perf_counter()
thread_done = []
threads = []
for name, delay in FILES:
    th = threading.Thread(
        target=lambda n=name, d=delay: thread_done.append(download(n, d))
    )
    threads.append(th)
    th.start()                 # 启动线程，主线程不等待，继续往下发下一个
for th in threads:
    th.join()                  # 等所有线程都干完，主线程才继续
thread_time = time.perf_counter() - t0

print(" 8 个文件，每个「等网络」0.30 秒（用 time.sleep 模拟）：")
print("  串行下载   耗时 %.6f 秒，完成 %d 个" % (serial_time, len(serial_done)))
print("  多线程下载 耗时 %.6f 秒，完成 %d 个" % (thread_time, len(thread_done)))
print("  多线程约快 %.2f 倍" % (serial_time / thread_time))
print("  结果一致（集合比较）：%s" % (set(serial_done) == set(thread_done)))
print(" 关键：等待网络时线程会『让出 GIL』，所以多个等待能重叠进行。")


# ============================================================
# 段2：threading.Thread 基本用法 + join 的作用
# ============================================================
line("段2 · 线程三件套：创建 Thread / start 启动 / join 等待")


def cook(dish, seconds):
    print("  [%s] 开始做 %s（等 %.2f 秒）" % (threading.current_thread().name, dish, seconds))
    time.sleep(seconds)
    print("  [%s] 完成 %s" % (threading.current_thread().name, dish))


t0 = time.perf_counter()
chefs = [
    threading.Thread(target=cook, args=("烧水", 0.40), name="帮手1"),
    threading.Thread(target=cook, args=("洗菜", 0.40), name="帮手2"),
    threading.Thread(target=cook, args=("切肉", 0.40), name="帮手3"),
]
for c in chefs:
    c.start()
print(" 主线程：三个帮手都派活了，我先等他们（join）...")
for c in chefs:
    c.join()
print(" 主线程：全部完成，总耗时 %.6f 秒" % (time.perf_counter() - t0))
print(" 若没有 join，主线程可能先打印『全部完成』，帮手还在后台干活。")


# ============================================================
# 段3：GIL 实证 —— I/O 密集型有效，CPU 密集型未必更快
# ============================================================
line("段3 · GIL 是什么：为什么下载能加速，纯计算却不行")

print(" GIL（全局解释器锁）：CPython 同一时刻只允许『一个线程执行 Python 字节码』。")
print(" 类比：厨房只有一口灶（GIL），多个帮手（线程）不能同时炒菜，")
print(" 但『等水烧开』时不用占灶，可以换人炒别的 → I/O 等待能重叠。\n")


def cpu_work(n):
    """纯 Python 计算：全程占用 GIL，无法被别的线程同时执行。"""
    total = 0
    for i in range(n):
        total += i * i
    return total


N = 1_200_000
TASKS = 4

# 单线程做 4 份纯计算
t0 = time.perf_counter()
cpu_serial = [cpu_work(N) for _ in range(TASKS)]
cpu_serial_time = time.perf_counter() - t0

# 4 线程做同样 4 份纯计算
t0 = time.perf_counter()
cpu_results = []
cpu_threads = [
    threading.Thread(
        target=lambda: cpu_results.append(cpu_work(N))
    )
    for _ in range(TASKS)
]
for th in cpu_threads:
    th.start()
for th in cpu_threads:
    th.join()
cpu_thread_time = time.perf_counter() - t0

print(" 4 份 × %d 次纯 Python 计算：" % N)
print("  单线程 耗时 %.6f 秒" % cpu_serial_time)
print("  4 线程 耗时 %.6f 秒（%.2f 倍，≈1 说明没提速）"
      % (cpu_thread_time, cpu_serial_time / cpu_thread_time))
print("  结果一致：%s" % (cpu_serial == cpu_results))
print(" 结论：I/O 密集型（下载/读文件/网络）→ 多线程有效（本例快约 8 倍）；")
print("       CPU 密集型（纯计算）→ 多线程受 GIL 限制，本次 ≈1 倍无实质提速，")
print("       某些场景还会因线程切换略慢。CPU 密集要真并行，得用 multiprocessing（后续课程）。")


# ============================================================
# 段4：线程安全与 Lock（共享变量 += 不是原子操作）
# ============================================================
line("段4 · 线程安全：为什么『同时加 1』会丢数，加锁怎么修")

counter = 0
LOCK = threading.Lock()
BARRIER = threading.Barrier(20)   # 让 20 个线程同时起跑，放大竞态
ADD_TIMES = 300                   # 每个线程加的次数


def add_unsafe():
    """不加锁：读-改-写三步，中间主动让出 GIL，放大被打断的机会。"""
    global counter
    BARRIER.wait()
    for _ in range(ADD_TIMES):
        tmp = counter              # 读
        time.sleep(0)              # 主动让出 GIL，模拟恰好在这里被切换
        counter = tmp + 1          # 写（可能覆盖别的线程刚写的新值）


def add_safe():
    """加锁：同一时刻只允许一个线程执行完整『读-改-写』。"""
    global counter
    BARRIER.wait()
    for _ in range(ADD_TIMES):
        with LOCK:
            tmp = counter
            counter = tmp + 1


EXPECT4 = 20 * ADD_TIMES

# 不加锁
counter = 0
BARRIER = threading.Barrier(20)
ts = [threading.Thread(target=add_unsafe) for _ in range(20)]
for t in ts:
    t.start()
for t in ts:
    t.join()
unsafe_result = counter
print(" 20 个线程各加 %d 次，期望 %d：" % (ADD_TIMES, EXPECT4))
print("  不加锁 -> %d（丢了 %d 次）" % (unsafe_result, EXPECT4 - unsafe_result))

# 加锁
counter = 0
BARRIER = threading.Barrier(20)
ts = [threading.Thread(target=add_safe) for _ in range(20)]
for t in ts:
    t.start()
for t in ts:
    t.join()
safe_result = counter
print("  加 Lock -> %d（正确，assert 通过）" % safe_result)
assert safe_result == EXPECT4
print(" 关键：+= 拆成『取旧值→加1→写回』三步，中间可能被切换，必须加锁保护。")


# ============================================================
# 段5：实战 —— ThreadPoolExecutor 线程池批量下载
# ============================================================
line("段5 · 实战：线程池批量下载 + 汇总结果（不用手动建/管线程）")

TASKS2 = [
    ("首页.html", 0.20),
    ("样式.css", 0.10),
    ("脚本.js", 0.15),
    ("图标.png", 0.25),
    ("配置.json", 0.10),
    ("字体.woff2", 0.20),
    ("数据.csv", 0.15),
    ("说明.md", 0.10),
]

t0 = time.perf_counter()
pool_results = {}
with ThreadPoolExecutor(max_workers=4) as pool:
    # submit 提交任务，得到 future 句柄；as_completed 谁先完成先收谁
    futures = {
        pool.submit(download, name, delay): name
        for name, delay in TASKS2
    }
    for fut in as_completed(futures):
        name = fut.result()
        pool_results[name] = "OK"
pool_time = time.perf_counter() - t0

print(" 8 个资源，最多 4 个同时下载，耗时 %.6f 秒" % pool_time)
print(" 串行理论耗时 %.2f 秒，线程池约快 %.2f 倍"
      % (sum(d for _, d in TASKS2), sum(d for _, d in TASKS2) / pool_time))
print(" 下载结果（%d 个）：%s" % (len(pool_results), sorted(pool_results.keys())))
assert len(pool_results) == 8
print(" 线程池好处：自动复用线程、限制并发数、as_completed 按完成顺序收结果。")


# ============================================================
# 段6：边界 + 三个典型错误实测
# ============================================================
line("段6 · 边界与三个静默/崩溃错误实测")

# 边界：空任务列表、单任务
empty = []
t0 = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    empty_out = list(pool.map(lambda x: x, empty))
print(" 边界1 空任务 -> %s，耗时 %.6f 秒" % (empty_out, time.perf_counter() - t0))
with ThreadPoolExecutor(max_workers=4) as pool:
    one_out = list(pool.map(lambda x: x * 2, [21]))
print(" 边界2 单任务 -> %s" % one_out)
assert empty_out == [] and one_out == [42]

# 三个错误：用独立作用域逐个实测，避免互相污染全局状态
print("\n --- 错误1：忘记 join，主线程先结束（静默错）---")
g1 = {}
code1 = """
import threading, time
def work():
    time.sleep(0.15)
    res.append('done')
res = []
for _ in range(3):
    threading.Thread(target=work).start()
# 故意漏掉 join
snapshot = len(res)
"""
exec(compile(code1, "err1", "exec"), g1)
print("  主线程立刻看结果 -> 完成 %d 个（应为 3，实际后台还在跑）" % g1["snapshot"])
time.sleep(0.20)   # 等后台线程跑完，确认它们其实完成了
print("  等 0.20 秒后再看 -> 完成 %d 个（证明是没等，不是没干活）" % len(g1["res"]))

print("\n --- 错误2：共享变量不加锁并发 +=（静默错）---")
g2 = {}
code2 = """
import threading, time
c = 0
def add():
    global c
    for _ in range(2000):
        tmp = c
        time.sleep(0)      # 放大读-改-写被打断的窗口
        c = tmp + 1
ts = [threading.Thread(target=add) for _ in range(4)]
for t in ts: t.start()
for t in ts: t.join()
out = c
"""
exec(compile(code2, "err2", "exec"), g2)
print("  4 线程各加 2000 次，期望 8000，实际 -> %d（丢了 %d 次）"
      % (g2["out"], 8000 - g2["out"]))

print("\n --- 错误3：以为 append 一行就线程安全，「检查后写入」竞态（静默错）---")
g3 = {}
code3 = """
import threading
items = []
barrier = threading.Barrier(5)
def push(x):
    # 5 个线程都先通过 not in 检查，在屏障处等齐，再一起 append
    if x not in items:
        barrier.wait()
        items.append(x)
ts = [threading.Thread(target=push, args=(7,)) for _ in range(5)]
for t in ts: t.start()
for t in ts: t.join()
out = items
"""
exec(compile(code3, "err3", "exec"), g3)
print("  5 线程都推入同一个值 7，期望 1 条，实际 -> %d 条 %s（重复写入）"
      % (len(g3["out"]), g3["out"]))
print(" 正解对照：用 Lock 包住『检查+写入』，或直接用线程安全队列 queue.Queue。")

# 正解 assert 核对（错误2补锁、错误3补锁）
g_ok = {}
code_ok = """
import threading
c = 0
lock = threading.Lock()
def add():
    global c
    for _ in range(2000):
        with lock:
            c += 1
ts = [threading.Thread(target=add) for _ in range(4)]
for t in ts: t.start()
for t in ts: t.join()
out = c
"""
exec(compile(code_ok, "ok", "exec"), g_ok)
assert g_ok["out"] == 8000
print(" 正解（加 Lock）-> %d，assert 通过" % g_ok["out"])

print("\n" + "=" * 62)
print("本课全部段落执行完毕")
print("=" * 62)
