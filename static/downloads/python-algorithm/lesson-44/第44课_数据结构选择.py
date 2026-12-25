# -*- coding: utf-8 -*-
"""第44课 数据结构选择：把「换结构」上升为一套决策方法。

主线：看操作特点（查多改少 / 改多查少 / 要不要有序）选容器。
本课所有计时均为本机实测，随机器负载波动，看数量级与阶数差，不看小数点。
"""
import time
from collections import deque
import heapq

print("=" * 64)
print("第44课 数据结构选择 —— 按操作特点选容器")
print("=" * 64)

# ------------------------------------------------------------------
# 段 1：生活化引入 —— 一家小店，三种问题，三种容器
# ------------------------------------------------------------------
print("\n【段1】生活引入：同一家店，操作不同，该用的容器也不同")
print("-" * 64)
print("场景：奶茶店一天要处理三类事：")
print("  1) 会员进店，判断「是不是会员」——查得频繁、名单几乎不变 → 查多改少")
print("  2) 新客排队，队首接单、队尾排新客——两头进出频繁     → 改多查少(两端)")
print("  3) 销量榜，随时要报「卖得最好的前三名」——只要极值   → 取最值/有序")
print()
# 五种容器与它们「最擅长」的操作，先建立整体印象
overview = [
    ("list 列表", "按下标取、尾部追加", "按值查找 O(n)、头部插入 O(n)"),
    ("set 集合", "按值查重 / 去重 O(1)", "不保顺序、不能按下标取"),
    ("dict 字典", "按 key 存取值 O(1)、保插入序", "不能按值反查"),
    ("deque 双端队列", "头尾增删都 O(1)", "中间插入/按下标查慢"),
    ("heapq 堆", "每次取最小/最大 O(log n)", "不是全排序、不能遍历有序"),
]
print(f"{'容器':<14} | {'擅长':<30} | {'不擅长'}")
print("-" * 64)
for name, good, bad in overview:
    print(f"{name:<14} | {good:<30} | {bad}")
print("\n结论：没有「万能容器」，只有「最适合当前操作」的容器。")

# ------------------------------------------------------------------
# 段 2：查多改少 —— list vs set 成员判断（随规模拉大差距）
# ------------------------------------------------------------------
print("\n【段2】查多改少：判断「在不在名单里」，list 与 set 的差距")
print("-" * 64)


def member_bench(n, queries=300):
    """构造 n 个会员号，随机查 queries 次，分别用 list 和 set 做成员判断。"""
    members = list(range(n))
    member_set = set(members)
    # 查询目标：一半命中、一半不命中，固定可复现
    targets = [(i * 7919) % (n * 2) for i in range(queries)]

    t0 = time.perf_counter()
    hit_list = sum(1 for x in targets if x in members)
    t_list = time.perf_counter() - t0

    t0 = time.perf_counter()
    hit_set = sum(1 for x in targets if x in member_set)
    t_set = time.perf_counter() - t0

    assert hit_list == hit_set, "两种容器命中数必须一致"
    return t_list, t_set, hit_list


print(f"{'名单规模':<10} | {'list 耗时':>12} | {'set 耗时':>12} | {'list/set':>9} | 命中数")
print("-" * 64)
for n in (1000, 5000, 20000):
    tl, ts, hits = member_bench(n)
    ratio = tl / ts if ts > 0 else float("inf")
    print(f"{n:<10} | {tl:>10.6f}s | {ts:>10.6f}s | {ratio:>8.1f}x | {hits}")
print("读法：名单越大，list 越慢（要一个个往后翻 O(n)）；set 几乎不变（哈希直取 O(1)）。")
print("决策：只要经常问「在不在」，且不需要顺序 → 用 set，不用 list。")

# ------------------------------------------------------------------
# 段 3：改多查少 —— 头部插入，list vs deque（尾部两者一样快）
# ------------------------------------------------------------------
print("\n【段3】改多查少（两端）：list.insert(0) 与 deque.appendleft")
print("-" * 64)
N = 10000

t0 = time.perf_counter()
a = []
for i in range(N):
    a.insert(0, i)          # 头部插入：每插一次，后面所有元素都要往后挪一格
t_list_head = time.perf_counter() - t0

t0 = time.perf_counter()
d = deque()
for i in range(N):
    d.appendleft(i)         # 双端队列：头插 O(1)，不必搬动别人
t_deque_head = time.perf_counter() - t0

# 尾部追加两者都是 O(1)，实测应接近——避免误以为「deque 全面更快」
t0 = time.perf_counter()
b = []
for i in range(N):
    b.append(i)
t_list_tail = time.perf_counter() - t0

t0 = time.perf_counter()
d2 = deque()
for i in range(N):
    d2.append(i)
t_deque_tail = time.perf_counter() - t0

assert list(d) == a and list(d2) == b, "两种实现结果必须一致"
print(f"头部插入 {N} 次：list.insert(0) {t_list_head:.6f}s | deque.appendleft {t_deque_head:.6f}s"
      f" | 快 {t_list_head / t_deque_head:.1f}x")
print(f"尾部追加 {N} 次：list.append    {t_list_tail:.6f}s | deque.append     {t_deque_tail:.6f}s"
      f" | 比值 {t_list_tail / t_deque_tail:.2f}x")
print("决策：只在尾部进出，list 就够；一旦频繁在头部增删（排队/撤销栈）→ deque。")

# ------------------------------------------------------------------
# 段 4：要不要有序 ——「有序」其实有三种不同含义
# ------------------------------------------------------------------
print("\n【段4】要不要有序：三种「有序」对应三种容器")
print("-" * 64)
# 同一批订单，(订单号, 饮品, 金额)
orders = [
    ("A01", "柠檬水", 6), ("A02", "珍珠奶茶", 14), ("A03", "柠檬水", 6),
    ("A04", "冰美式", 12), ("A05", "抹茶拿铁", 16), ("A06", "珍珠奶茶", 14),
]

# 需求 A：按首次出现顺序去重（保插入序）→ dict.fromkeys
drinks_in_order = list(dict.fromkeys(o[1] for o in orders))
# 需求 B：只要不重复，不在乎顺序 → set
drinks_unordered = set(o[1] for o in orders)
# 需求 C：每次只取金额最小的一笔 → heapq（只保堆序，能高效取极值）
amounts = [o[2] for o in orders]
heapq.heapify(amounts)
popped = [heapq.heappop(amounts) for _ in range(3)]  # 连续取 3 个最小值
# 需求 D：按金额从高到低完整排名 → sorted（全排序，保全部顺序）
ranked = sorted(orders, key=lambda o: o[2], reverse=True)

print("A 保插入序去重 (dict.fromkeys):", drinks_in_order)
print("B 只去重不保序 (set)          :", sorted(drinks_unordered), "（set 本身无序，这里排序只为好看）")
print("C 连续取 3 个最小金额 (heapq) :", popped)
print("D 按金额从高到低排名 (sorted) :", [(o[0], o[2]) for o in ranked])
print("决策：「有序」先问清是哪一种——保插入序用 dict，取极值用堆，全排序用 sorted，")
print("      根本不要顺序、只要去重查重用 set。")

# ------------------------------------------------------------------
# 段 5：综合实战 —— 订单分析，四类操作各选一个结构
# ------------------------------------------------------------------
print("\n【段5】实战：订单分析里，一次把四种结构选对")
print("-" * 64)
batch = [
    ("O001", "柠檬水", 6), ("O002", "珍珠奶茶", 14), ("O003", "柠檬水", 6),
    ("O004", "冰美式", 12), ("O005", "珍珠奶茶", 14), ("O006", "珍珠奶茶", 14),
    ("O007", "抹茶拿铁", 16), ("O008", "冰美式", 12), ("O009", "柠檬水", 6),
    ("O001", "柠檬水", 6),  # 重复订单号，用于演示查重
]

seen_ids = set()            # 操作①「这单处理过没」→ 查多改少 → set
sales = {}                  # 操作②「每种饮品卖几杯」→ 按 key 累加 → dict
amount_heap = []            # 操作③「随时取最小金额」→ 取极值 → heapq
duplicates = []

for oid, drink, money in batch:
    if oid in seen_ids:      # set 成员判断 O(1)
        duplicates.append(oid)
        continue
    seen_ids.add(oid)
    sales[drink] = sales.get(drink, 0) + 1   # dict 按 key 累加 O(1)
    heapq.heappush(amount_heap, money)       # 小顶堆_push O(log n)

print("有效订单数:", len(seen_ids), "| 重复订单:", duplicates)
print("各饮品销量:", sales)
print("最便宜的三笔金额:", [heapq.heappop(amount_heap) for _ in range(3)])
# 操作④「输出销量榜前三」→ 全排序 → sorted
top = sorted(sales.items(), key=lambda kv: kv[1], reverse=True)[:3]
print("销量榜前三:", top)
print("复盘：查重用 set、计数用 dict、取最小用 heapq、出榜用 sorted —— 各司其职。")

# ------------------------------------------------------------------
# 段 6：边界 + 三类真实错误实测（1 崩溃 + 2 静默）
# ------------------------------------------------------------------
print("\n【段6】常见错误实测：选错结构的三种代价")
print("-" * 64)

# 边界：空容器
empty_set, empty_heap, empty_dict = set(), [], {}
print("边界：空 set 查重 ->", "x" in empty_set,
      "| 空堆取最小值 ->", "空，须先判断",
      "| 空 dict get ->", empty_dict.get("x", 0))

# 错误 1（崩溃）：set 去重后想按下标取第一个
print("\n[错误1 崩溃] 把 set 当 list 按下标取：")
try:
    uniq = set(["柠檬水", "冰美式", "抹茶拿铁"])
    _ = uniq[0]                       # set 不支持下标访问
except Exception as e:
    print("  报错:", type(e).__name__ + ":", e)
print("  正解: 需要按下标取 → 转 list 再取；如 sorted(uniq)[0] =", sorted(uniq)[0],
      "（set 顺序不固定，故先排序使其可复现）")

# 错误 2（静默）：本要保住「进店先后顺序」，却用了 set，顺序丢了
raw = ["A01", "A02", "A03", "A02", "A01"]
wrong2 = set(raw)                    # 顺序被打乱，程序不报错
right2 = list(dict.fromkeys(raw))    # 保插入序去重
print("\n[错误2 静默] 要保进店顺序却用 set:")
print("  错(set 不保序): 类型", type(wrong2).__name__, "、长度", len(wrong2),
      "—— 内容没错，但遍历顺序不保证等于进店顺序")
print("  正解(list+dict.fromkeys 保序):", right2)
assert set(right2) == wrong2 and right2 == ["A01", "A02", "A03"]

# 错误 3（静默慢）：反复「弹出最小值」用 list.remove(min(xs))，结果对但 O(n)
M = 4000
src = list(range(M))
xs_wrong = src[:]
t0 = time.perf_counter()
for _ in range(1500):
    m = min(xs_wrong)
    xs_wrong.remove(m)               # 每次先扫一遍找最小 O(n)，再挪动元素 O(n)
t_wrong = time.perf_counter() - t0

xs_right = src[:]
heapq.heapify(xs_right)
t0 = time.perf_counter()
for _ in range(1500):
    heapq.heappop(xs_right)          # 每次 O(log n)
t_right = time.perf_counter() - t0

assert sorted(xs_wrong) == sorted(xs_right), "两种实现剩余元素集合必须一致（堆内部顺序不一定是升序）"
print("\n[错误3 静默慢] 反复弹最小值：list.remove(min) vs heapq.heappop")
print(f"  错误写法 {t_wrong:.6f}s | 堆写法 {t_right:.6f}s | 慢 {t_wrong / t_right:.1f}x（结果却完全一样）")
print("  决策：只要反复取最值，就用堆；list 写法不会报错，只会悄悄变慢。")

print("\n" + "=" * 64)
print("本课一句话：先看清「查 / 改 / 要不要序」三类操作，再定容器。")
print("  查多改少→set/dict ｜ 两端改→deque ｜ 取极值→heapq ｜ 全排序→sorted")
print("=" * 64)
