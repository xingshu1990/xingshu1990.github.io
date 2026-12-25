# -*- coding: utf-8 -*-
"""第43课 算法性能优化（第四阶段第 2 课）。
核心流程：找瓶颈(cProfile) -> 换算法/换结构 -> 减少重复计算 -> 保留正确性再对比。
承接第42课「先估阶数、再实测」的方法论，把它正式用于优化实践。
本课只用已学知识：print/f-string、列表、字典、集合、for/while、if、函数、
len、sorted、切片、time.perf_counter、cProfile、pstats，不引入新语法。
"""
import time
import random
import cProfile
import pstats
import io


def bench(fn, repeat=5):
    """重复 repeat 次取最小秒数，减小单次抖动。"""
    best = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


# ============================================================
# 段1：优化的整体思路 —— 别凭感觉，先测量
# 场景：奶茶店出餐慢，三步（贴单/摇茶/封口）到底卡在哪？
# ============================================================
print("=" * 68)
print("段1：优化第一步 —— 别猜瓶颈，先分段计时")
print("=" * 68)


def busy(work):
    """用一段固定循环模拟「干活耗时」，work 越大越慢。"""
    s = 0
    for i in range(work):
        s += i
    return s


def step_label():
    busy(3000)


def step_shake():
    busy(120000)     # 摇茶：真正的耗时大户


def step_seal():
    busy(9000)


steps = [("贴单", step_label), ("摇茶", step_shake), ("封口", step_seal)]
totals = {}
for name, fn in steps:
    t = bench(fn, repeat=3)
    totals[name] = t
    print(f"  {name}：{t:.6f}s")
worst = max(totals, key=lambda k: totals[k])
print(f"  瓶颈 = {worst}（{totals[worst]:.6f}s），占大头 -> 优化要盯它，别去抠贴单。")
print("  这就是优化第 1 步：测量定位瓶颈，而不是凭感觉改代码。")

# ============================================================
# 段2：找瓶颈工具 cProfile —— 标准库自带，逐函数统计调用次数与耗时
# 术语：cProfile = Python 自带的「性能分析仪」，记录每个函数被调了几次、花了多久
# ============================================================
print()
print("=" * 68)
print("段2：用 cProfile 找瓶颈（标准库，逐函数统计）")
print("=" * 68)


def serve_one_order():
    step_label()
    step_shake()
    step_seal()


def serve_day(n):
    for _ in range(n):
        serve_one_order()


prof = cProfile.Profile()
prof.enable()
serve_day(10)
prof.disable()
buf = io.StringIO()
pstats.Stats(prof, stream=buf).sort_stats("cumtime").print_stats(6)
report = buf.getvalue()
for line in report.splitlines():
    print("  " + line)
print("  读表：ncalls=调用次数，tottime=函数自身耗时，cumtime=含子调用的累计耗时。")
print("  step_shake 的 cumtime 最大 -> 与段1分段计时结论一致，瓶颈定位完成。")

# ============================================================
# 段3：优化手段一 —— 换数据结构（list 查重 -> set 查重）
# 承接第42课：以空间换时间，把 O(n²) 降到 O(n)
# ============================================================
print()
print("=" * 68)
print("段3：优化手段一 —— 换结构：list 查重 -> set 查重")
print("=" * 68)


def count_by_list(items):
    """结果列表里逐个比 -> 每个元素最坏 O(n)，整体 O(n²)。"""
    res = []
    for x in items:
        if x not in res:
            res.append(x)
    return res


def count_by_set(items):
    """借 seen 集合记住见过谁 -> 查重平均 O(1)，整体 O(n)。"""
    seen = set()
    res = []
    for x in items:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


random.seed(7)
raw = [random.randint(0, 500) for _ in range(3000)]
t_list = bench(lambda: count_by_list(raw), repeat=3)
t_set = bench(lambda: count_by_set(raw), repeat=3)
same = count_by_list(raw) == count_by_set(raw)
print(f"  3000 条数据：list 查重 {t_list:.6f}s | set 查重 {t_set:.6f}s | 快 {t_list / t_set:.0f} 倍")
print(f"  两版结果一致：{same}（优化不能改结果）")
print("  代价：set 版多占 O(n) 额外空间，换来时间 O(n²) -> O(n)，这是阶数级提升。")

# ============================================================
# 段4：优化手段二 —— 减少重复计算（用字典缓存中间结果）
# 场景：天天算同一批订单的营业额，每次都从头加 -> 记住上次结果
# ============================================================
print()
print("=" * 68)
print("段4：优化手段二 —— 减少重复计算（缓存 / 记忆化）")
print("=" * 68)

calls = {"slow": 0, "fast": 0}


def prefix_sum_slow(nums, k):
    """每次都从头累加前 k 个：查 q 次就是 O(q·k)。"""
    calls["slow"] += 1
    return sum(nums[:k])


def prefix_sum_fast(cache, nums, k):
    """第一次算完存进 cache，之后再查直接取：O(1)。"""
    calls["fast"] += 1
    if k not in cache:
        cache[k] = sum(nums[:k])
    return cache[k]


nums = [random.randint(1, 100) for _ in range(2000)]
queries = [10, 500, 1999, 500, 10, 1999, 500]   # 有重复查询

t_slow = bench(lambda: [prefix_sum_slow(nums, k) for k in queries], repeat=3)
cache = {}
t_fast = bench(lambda: [prefix_sum_fast(cache, nums, k) for k in queries], repeat=3)
vals_slow = [prefix_sum_slow(nums, k) for k in queries]
vals_fast = [prefix_sum_fast({}, nums, k) for k in queries]
print(f"  7 次前缀和查询：每次重算 {t_slow:.6f}s | 缓存版 {t_fast:.6f}s | 快 {t_slow / t_fast:.1f} 倍")
print(f"  结果一致：{vals_slow == vals_fast}")
print("  思路：重复的问题只算一次、把答案存起来（字典），下次直接查 -> 减少重复计算。")
print("  关联：第39课动态规划的 dp 表、第41课 KMP 的 lps 表，本质都是「记住算过的」。")

# ============================================================
# 段5：优化手段三 —— 选对算法（同样是排序，机制不同差距巨大）
# 承接第42课：sorted 是 C 实现的 Timsort，常数因子极小
# ============================================================
print()
print("=" * 68)
print("段5：优化手段三 —— 选对现成算法：手写冒泡 vs 内置 sorted")
print("=" * 68)


def bubble_sort(a):
    a = a[:]
    n = len(a)
    for i in range(n - 1):
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    return a


random.seed(42)
for n in (100, 500, 1000):
    data = [random.randint(0, 100000) for _ in range(n)]
    t_b = bench(lambda: bubble_sort(data), repeat=3)
    t_s = bench(lambda: sorted(data), repeat=3)
    same = bubble_sort(data) == sorted(data)
    print(f"  n={n:>4}：冒泡 {t_b:.6f}s | sorted {t_s:.6f}s | 快 {t_b / t_s:.0f} 倍 | 结果一致 {same}")
print("  sorted 既低阶 O(n log n)、又是 C 实现常数极小 -> 能用手写就别乱造轮子。")

# ============================================================
# 段6：把流程串起来 —— 完整优化实战：统计订单里出现最多的商品
# 需求：给一堆订单商品名，找出出现次数最多的那个（并列时取先达到的）
# ============================================================
print()
print("=" * 68)
print("段6：优化实战 —— 找最热销商品（慢版 -> 快版，逐步验证）")
print("=" * 68)


def hot_item_slow(items):
    """版本A：列表计数 + 每轮扫描求最大，整体 O(n·k)。"""
    res = []                       # [[商品名, 次数], ...]
    for x in items:
        found = False
        for p in res:              # 每个订单都要扫一遍已记录的商品 -> O(k)
            if p[0] == x:
                p[1] += 1
                found = True
                break
        if not found:
            res.append([x, 1])
    best, best_cnt = None, 0
    for p in res:
        if p[1] > best_cnt:
            best, best_cnt = p[0], p[1]
    return best, best_cnt


def hot_item_mid(items):
    """版本B：字典计数 O(n)，最后再求最大 O(k)。"""
    cnt = {}
    for x in items:
        cnt[x] = cnt.get(x, 0) + 1
    best, best_cnt = None, 0
    for name, c in cnt.items():
        if c > best_cnt:
            best, best_cnt = name, c
    return best, best_cnt


def hot_item_fast(items):
    """版本C：字典计数 + 一次遍历顺带更新最大值，减少一遍扫描。"""
    cnt = {}
    best, best_cnt = None, 0
    for x in items:
        cnt[x] = cnt.get(x, 0) + 1
        if cnt[x] > best_cnt:
            best, best_cnt = x, cnt[x]
    return best, best_cnt


goods = [f"商品{i:03d}" for i in range(200)]   # 200 种商品 -> 列表版每单要扫很多
random.seed(3)
orders = [random.choice(goods) for _ in range(1200)]
orders += ["明星商品"] * 150                   # 人为造一个明确的热销商品

r_a = hot_item_slow(orders)
r_b = hot_item_mid(orders)
r_c = hot_item_fast(orders)
print(f"  慢版A(列表)   -> {r_a}")
print(f"  中版B(字典)   -> {r_b}")
print(f"  快版C(一次过) -> {r_c}")
print(f"  三版结果一致：{r_a == r_b == r_c}")
t_a = bench(lambda: hot_item_slow(orders), repeat=3)
t_b = bench(lambda: hot_item_mid(orders), repeat=3)
t_c = bench(lambda: hot_item_fast(orders), repeat=3)
print(f"  耗时：A {t_a:.6f}s | B {t_b:.6f}s | C {t_c:.6f}s | A 比 B 慢 {t_a / t_b:.0f} 倍")
print("  反直觉发现：C「一次过」并没有比 B 快——循环里多做的比较判断抵消了少扫一遍的收益。")
print("  所以「看似少一次遍历」不等于更快，一切以实测为准；真正的大提升来自换结构(A->B)。")
print("  安全优化：每改一步都和原版对比结果，三版一致才保留。")

# 边界验证
print("  边界：")
for case in ([], ["柠檬水"], ["珍珠奶茶"] * 5):
    print(f"    {case[:3]}{'...' if len(case) > 3 else ''} -> {hot_item_fast(case)}")

# ============================================================
# 段7：常见错误实测（compile 传独立 globals，避免污染主流程）
# ============================================================
print()
print("=" * 68)
print("段7：三个真实错误（1 崩溃 + 2 静默，均已本机实测）")
print("=" * 68)

err1 = """
def sum_ranks(items):
    rank = {}
    for idx, name in enumerate(items, start=1):
        rank[name] = idx + rank[name-1]   # 错：用 name-1 当下标，字符串无法减 1
    return rank
sum_ranks(['a','b'])
"""
err2 = """
def dedup(items):
    seen = []
    for x in items:
        if x not in seen:
            seen.append(x)
    return seen
# 错：本该用 set，结果对了但 3000 条静默慢
d = dedup(list(range(3000)))
RESULT = len(d)
"""
err3 = """
def top(items):
    cnt = {}
    for x in items:
        cnt[x] = cnt.get(x, 0) + 1
    best, best_cnt = None, 0
    for name, c in cnt.items():
        if c >= best_cnt:   # 错：> 写成 >=，并列时取到最后一个 -> 静默错
            best, best_cnt = name, c
    return best
RESULT = top(['柠檬水','冰美式','柠檬水','冰美式'])
"""

for label, code in [("错误1", err1), ("错误2", err2), ("错误3", err3)]:
    g = {}
    try:
        exec(compile(code, "<" + label + ">", "exec"), g)
        print(f"  {label}：未报错，RESULT={g.get('RESULT', '无')}")
    except Exception as ex:
        print(f"  {label}：{type(ex).__name__}: {ex}")

t_bad = bench(lambda: count_by_list(raw), repeat=1)
t_good = bench(lambda: count_by_set(raw), repeat=1)
print(f"  错误2对照：list 版 {t_bad:.6f}s vs set 版 {t_good:.6f}s（结果都对，速度差 {t_bad / t_good:.0f} 倍）")
print("  错误1 崩溃（字符串减 1 TypeError）；错误2 静默慢（结果对但 O(n²)）；错误3 静默错（> 写成 >= 并列取错）。")
