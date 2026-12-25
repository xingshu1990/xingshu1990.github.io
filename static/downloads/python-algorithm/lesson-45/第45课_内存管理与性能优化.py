# -*- coding: utf-8 -*-
"""
第45课 内存管理与性能优化（第四阶段 · 算法优化与综合应用 · 第 4 课）
承接第44课「以空间换时间」选 set/dict 带来内存成本：
本课用 tracemalloc 实测不同结构的真实内存，理解引用计数、对象开销与生成器，
在「快」与「省」之间做有依据的取舍。

只使用已学语法与本课新知：print、f-string、列表/集合/字典/元组、函数、循环、
if、import sys/tracemalloc、列表推导、生成器表达式、yield、del、assert。
"""

import sys
import tracemalloc
import time


def line(tag):
    print("\n" + "=" * 62)
    print(tag)
    print("=" * 62)


# ============================================================
# 段1：生活引入 + 对象开销（sys.getsizeof）
# ============================================================
line("段1 · 生活引入：容器本身也有重量（对象开销 sys.getsizeof）")
print(" analogy：货架装货前，空货架自己就有重量；Python 每个对象也有固定开销。")
print(" 一个整数不是只存 4 字节数字，还带类型、引用计数等「包装」。\n")

samples = [
    ("整数 0", 0),
    ("整数 123456", 123456),
    ("空字符串 ''", ""),
    ("字符串 'hello'", "hello"),
    ("空列表 []", []),
    ("空集合 set()", set()),
    ("空字典 {}", {}),
    ("空元组 ()", ()),
    ("10万个整数的列表", list(range(100000))),
]
for name, obj in samples:
    print("  %-22s -> %8d 字节" % (name, sys.getsizeof(obj)))

print("\n 关键：list 里装的不是整数本体，而是「指向整数的指针」（每个 8 字节）。")
print(" 100000 个整数 = 列表骨架 + 100000 个指针 + 100000 个整数对象开销。")
print(" 但 getsizeof 只算「货架骨架」，不含货架上每个「整数盒子」本身：")
shared = [0] * 100000          # 10 万个指针都指向同一个整数 0
distinct = list(range(100000)) # 10 万个指针指向 10 万个不同整数对象
print("  [0]*100000 骨架 -> %8d 字节" % sys.getsizeof(shared))
print("  list(range)骨架 -> %8d 字节（两者骨架一样大，差别在里面的整数对象）" % sys.getsizeof(distinct))
print(" 想知道「连里面对象一起算」的真实内存，就得用下一节的 tracemalloc。")


# ============================================================
# 段2：tracemalloc 实测五种容器真实内存
# ============================================================
line("段2 · tracemalloc 实测：同样 10 万个整数，五种容器各占多少内存")

N = 100000

def measure(label, fn):
    """用 tracemalloc 测当前增量内存与峰值内存，返回 (当前字节, 峰值字节, 耗时秒)。"""
    tracemalloc.start()
    tracemalloc.reset_peak()
    before, _ = tracemalloc.get_traced_memory()
    t0 = time.perf_counter()
    holder = fn()                      # 建容器并持有，防止被回收
    elapsed = time.perf_counter() - t0
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    delta = cur - before
    print("  %-16s 当前 %9d B (%7.2f KB) | 峰值 %9d B | 建表 %.4f s"
          % (label, delta, delta / 1024, peak, elapsed))
    return delta, peak, elapsed, holder

r_list = measure("list", lambda: list(range(N)))
r_tuple = measure("tuple", lambda: tuple(range(N)))
r_set = measure("set", lambda: set(range(N)))
r_dict = measure("dict", lambda: {i: i for i in range(N)})
r_gen = measure("生成器表达式", lambda: (i for i in range(N)))

print("\n 读法：生成器几乎不占内存（还没算，只是记了配方）；")
print("        list 最省空间但按下标取快，set/dict 用哈希表占内存换 O(1) 查询；")
print("        dict 最费（每个键+值+哈希槽），这正是第44课「以空间换时间」的代价。")
print(" 倍数：set 是 list 的 %.2f 倍，dict 是 list 的 %.2f 倍"
      % (r_set[0] / r_list[0], r_dict[0] / r_list[0]))
assert r_gen[0] < r_list[0] / 100, "生成器应几乎不占内存"
assert r_dict[0] > r_set[0] > r_list[0], "空间 dict > set > list"


# ============================================================
# 段3：引用计数（sys.getrefcount）与 del
# ============================================================
line("段3 · 引用计数：为什么 del 了，内存却没降？")

obj = [1, 2, 3]
print("  建一个列表对象，初始引用数：", sys.getrefcount(obj), "（getrefcount 自己会临时 +1）")
a = obj
b = obj
print("  a = obj; b = obj 后引用数：", sys.getrefcount(obj))
del a
print("  del a 后引用数：", sys.getrefcount(obj))
del b
print("  del b 后引用数：", sys.getrefcount(obj), "（只剩 obj 自己）")
del obj
print("  del obj 后，没有任何名字指向它 -> 引用数归零，对象被自动回收。")

print("\n 生活类比：一个快递箱贴了几张取件单（名字），每撕一张引用数 -1；")
print(" 撕到一张不剩，箱子才被清走。del 撕的是「单」，不是「箱子」。")

# 实测：别名还在时 del 一个名字，内存不降
tracemalloc.start()
tracemalloc.reset_peak()
big = [i for i in range(200000)]
_, p1 = tracemalloc.get_traced_memory()
alias = big                       # 再贴一张取件单
del big                           # 只撕掉 big 这张
cur2, _ = tracemalloc.get_traced_memory()
del alias                         # 全撕掉
cur3, _ = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("\n 实测 tracemalloc 当前内存：")
print("  建 big 后           : %9d B" % p1)
print("  alias=big; del big  : %9d B（几乎没降！alias 还指着）" % cur2)
print("  del alias 后        : %9d B（归零，对象回收）" % cur3)
assert cur2 > p1 * 0.9, "别名仍在时内存不该大幅下降"
assert cur3 < cur2 / 10, "全部 del 后内存应大幅下降"


# ============================================================
# 段4：生成器（惰性计算，省内存的核心武器）
# ============================================================
line("段4 · 生成器：不一次造全部，而是「要一个产一个」")

M = 500000

def sum_list(n):
    return sum([i for i in range(n)])          # 先造出整张列表

def sum_gen(n):
    return sum(i for i in range(n))            # 生成器表达式，边产边加

tracemalloc.start()
tracemalloc.reset_peak()
s1 = sum_list(M)
_, peak_list = tracemalloc.get_traced_memory()
tracemalloc.stop()

tracemalloc.start()
tracemalloc.reset_peak()
s2 = sum_gen(M)
_, peak_gen = tracemalloc.get_traced_memory()
tracemalloc.stop()

print("  求和 0..%d 的结果：列表版 %d，生成器版 %d，相等=%s"
      % (M, s1, s2, s1 == s2))
print("  峰值内存：列表版 %d B (%.2f KB) ｜ 生成器版 %d B (%.2f KB)"
      % (peak_list, peak_list / 1024, peak_gen, peak_gen / 1024))
print("  生成器峰值只有列表的 %.4f%%（省内存，但耗时未必更少）" % (100.0 * peak_gen / peak_list))
assert s1 == s2
assert peak_gen < peak_list / 50, "生成器峰值应远小于列表"

# yield 手写生成器：演示惰性
def squares(n):
    """逐个产出平方数，调用一次产一个，不占整张列表。"""
    for i in range(n):
        yield i * i

g = squares(5)
print("\n  yield 生成器 squares(5)：")
print("  第一次 next(g) =", next(g), "（只算了第 1 个）")
print("  第二次 next(g) =", next(g))
print("  剩下的用 for 接着取：", [x for x in g])
print("  取完后再 next(g) 会抛 StopIteration（生成器是一次性的）。")


# ============================================================
# 段5：实战 —— 大日志逐行统计（流式 vs 全读）
# ============================================================
line("段5 · 实战：一份 10 万行访问日志，流式读 vs 一次性全读")

# 生成模拟日志到临时文件（真实写盘再读）
log_path = "C:/rustbuild/lesson45/access.log"
levels = ["INFO", "INFO", "INFO", "WARN", "ERROR"]
with open(log_path, "w", encoding="utf-8") as f:
    for i in range(100000):
        f.write("2026-12-24 %s request %d\n" % (levels[i % len(levels)], i))

def count_stream(path):
    """流式：一行一行读，内存里永远只有一行。"""
    counts = {}
    with open(path, encoding="utf-8") as f:
        for ln in f:                       # 文件对象本身就是惰性迭代器
            parts = ln.split()
            counts[parts[1]] = counts.get(parts[1], 0) + 1
    return counts

def count_all(path):
    """全读：readlines 一次性把 10 万行全装进内存。"""
    counts = {}
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()              # 一次造出 10 万行列表
    for ln in lines:
        parts = ln.split()
        counts[parts[1]] = counts.get(parts[1], 0) + 1
    return counts

tracemalloc.start()
tracemalloc.reset_peak()
c_stream = count_stream(log_path)
_, peak_stream = tracemalloc.get_traced_memory()
tracemalloc.stop()

tracemalloc.start()
tracemalloc.reset_peak()
c_all = count_all(log_path)
_, peak_all = tracemalloc.get_traced_memory()
tracemalloc.stop()

print("  统计结果：", c_stream)
print("  两法结果一致：", c_stream == c_all)
print("  峰值内存：流式 %d B (%.2f KB) ｜ 全读 %d B (%.2f KB)"
      % (peak_stream, peak_stream / 1024, peak_all, peak_all / 1024))
print("  流式省内存约 %.1f 倍；计数只用 4 个键的字典，不随行数增长。"
      % (peak_all / peak_stream))
assert c_stream == c_all
assert peak_stream < peak_all / 10, "流式峰值应远小于全读"


# ============================================================
# 段6：三个真实错误实测（1 崩溃 + 2 静默）+ 正解核对
# ============================================================
line("段6 · 三个真实错误（本机实测：1 崩溃 + 2 静默）")

ERR1 = """
def f():
    g = (i for i in range(5))
    return g[0]   # 生成器不支持下标
print(f())
"""
ERR2 = """
def f():
    g = (i for i in range(5))
    s1 = sum(g)   # 第一次把生成器耗尽
    s2 = sum(g)   # 第二次为空，静默得 0
    return s1, s2
print(f())
"""
ERR3 = """
import tracemalloc
def f():
    tracemalloc.start()
    tracemalloc.reset_peak()
    big = [i for i in range(200000)]
    alias = big      # 多贴一张取件单
    del big          # 以为 del 就释放了
    cur, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return cur       # 别名还在，内存没降
print(f())
"""

for tag, code in [("错误1 崩溃", ERR1), ("错误2 静默", ERR2), ("错误3 静默", ERR3)]:
    print("\n  ---", tag, "---")
    try:
        exec(compile(code, "<err>", "exec"), {"__name__": "__main__"})
    except Exception as e:
        print("  抛出：%s: %s" % (type(e).__name__, e))

print("\n  --- 三正解核对 ---")
# 正解1：生成器要按下标，先转 list 或直接用 range
g1 = list(i for i in range(5))
print("  正解1：list(...)[0] =", g1[0], "（或干脆用 range(5)[0]=0，别用生成器索引）")
# 正解2：要重复用，就造列表/元组，或每次重新造生成器
print("  正解2：s1 = sum(list) 或每次 sum(i for i in range(5)) ->",
      sum(i for i in range(5)), sum(i for i in range(5)))
# 正解3：所有别名都 del，或一开始不留别名
tracemalloc.start()
tracemalloc.reset_peak()
big = [i for i in range(200000)]
del big
cur_ok, _ = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("  正解3：不建别名，del big 后当前内存 =", cur_ok, "B（对象已回收）")
assert g1[0] == 0
assert cur_ok < 100000

print("\n" + "=" * 62)
print("第45课全部代码段运行完毕，退出码 0")
print("=" * 62)
