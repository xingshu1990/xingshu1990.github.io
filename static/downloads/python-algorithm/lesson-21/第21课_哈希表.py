# -*- coding: utf-8 -*-
"""
第 21 课：哈希表（Hash Table）—— 按键一次定位
奶茶店「价目表」：报商品名直接报价格，不用从头翻订单本。

本课六段：
  【1】哈希表是什么：按名字找 vs 顺序查找（承接第 14 课字典查 1 次）
  【2】哈希函数：把「键」变成「下标」（字符编码求和取模）
  【3】哈希冲突：两个键挤同一格，链地址法
  【4】自己实现一个简易哈希表：put / get，数「看几个键」
  【5】为什么字典查找平均 O(1)：负载因子、扩容、内置 dict
  【6】实战：奶茶店价目表（增删改查 + get 安全取值）

运行方式：
    cd 算法/Python/代码
    python 第21课_哈希表.py
"""


def line(title):
    """打印分节标题，方便观察每段输出。"""
    print("\n" + "=" * 48)
    print(title)
    print("=" * 48)


# ============================================================
# 【1】哈希表是什么：按名字找价格，一次定位
# ============================================================
line("【1】哈希表是什么：按名字找，一次定位")

menu = [("珍珠奶茶", 12.0), ("冰美式", 10.0), ("柠檬水", 8.0), ("抹茶拿铁", 16.0)]
target = "抹茶拿铁"

# 顺序查找：从头一个个比（第 14 课学过的 find_by_scan）
steps = 0
price = None
for name, p in menu:
    steps += 1
    if name == target:
        price = p
        break
print("顺序查找 %s：看 %d 次，价格 %s 元" % (target, steps, price))

# 字典（哈希表）：按键直接定位（第 07 / 14 课埋的伏笔）
price_book = {"珍珠奶茶": 12.0, "冰美式": 10.0, "柠檬水": 8.0, "抹茶拿铁": 16.0}
print("字典查   %s：1 次定位，价格 %s 元" % (target, price_book[target]))
print("同样的答案，步数差很多——字典背后就是哈希表。")


# ============================================================
# 【2】哈希函数：把「键」变成「下标」
# ============================================================
line("【2】哈希函数：把「键」变成「下标」")


def hash_index(key, capacity):
    """极简哈希函数：把键每个字符的编码加起来，再对容量取模。

    真实的哈希函数复杂得多，这里只看「键 → 下标」的核心思路：
      - ord(字符)：把字符变成一个整数编码；
      - % 容量：把大数收进 0 ~ 容量-1 的下标范围。
    """
    total = 0
    for ch in key:
        total += ord(ch)              # ord：字符 → 编码数字
    return total % capacity           # 取模：收进下标范围

capacity = 8
for name in ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁"]:
    code_sum = sum(ord(ch) for ch in name)
    print("%s：编码和 %6d → 下标 %d" % (name, code_sum, hash_index(name, capacity)))
print("哈希函数就干一件事：给一个键，算出一个格子下标。")


# ============================================================
# 【3】哈希冲突：两个键挤到同一格
# ============================================================
line("【3】哈希冲突：两个键挤同一格怎么办")

names = ["珍珠奶茶", "冰美式", "柠檬水", "抹茶拿铁", "热可可", "龙珠奶茶", "布丁奶茶", "芋泥波波"]
buckets = {}
for name in names:
    idx = hash_index(name, 5)          # 容量故意用小，容易撞车
    if idx not in buckets:
        buckets[idx] = []
    buckets[idx].append(name)
for idx in sorted(buckets):
    print("下标 %d：%s" % (idx, " / ".join(buckets[idx])))
collisions = [(i, v) for i, v in buckets.items() if len(v) > 1]
if collisions:
    ci, cv = collisions[0]
    print("冲突例：%s 都落到下标 %d" % (" 和 ".join(cv), ci))
    print("处理办法（链地址法）：这一格里挂一个小列表，把撞车的键都串进去。")
print("冲突躲不掉：键可以有很多个，格子却有限，总会有两个键算到同一格。")


# ============================================================
# 【4】自己实现一个简易哈希表（链地址法）
# ============================================================
line("【4】自己实现一个简易哈希表")


class SimpleHashTable:
    """简易哈希表：一个桶数组，冲突用列表串起来（链地址法）。"""

    def __init__(self, capacity):
        self.capacity = capacity
        self.buckets = [[] for _ in range(capacity)]   # 每格是一个空列表
        self.probes = 0        # 数「本格看了几个键」，验证查找快慢

    def put(self, key, value):
        """存：先算下标，进那一格；键已存在就改值。"""
        idx = hash_index(key, self.capacity)
        bucket = self.buckets[idx]
        for pair in bucket:
            if pair[0] == key:         # 同一个键 → 改
                pair[1] = value
                return
        bucket.append([key, value])    # 新键 → 加进这一格

    def get(self, key):
        """取：先算下标，只在这一格里找；找到返回值，没找到返回 None。"""
        idx = hash_index(key, self.capacity)
        bucket = self.buckets[idx]
        self.probes = 0
        for pair in bucket:
            self.probes += 1
            if pair[0] == key:
                return pair[1]
        return None


t = SimpleHashTable(8)
for name, p in menu:
    t.put(name, p)
print("存入 %d 样饮品，8 个桶的分布：" % len(menu))
for i, b in enumerate(t.buckets):
    if b:
        print("  下标 %d：%s" % (i, b))
for name in ["珍珠奶茶", "抹茶拿铁", "不存在的饮品"]:
    v = t.get(name)
    print("查 %-7s：值 %-5s，本格只看了 %d 个键" % (name, v, t.probes))
t.put("珍珠奶茶", 13.0)
print("改价后查珍珠奶茶：%s（同一个键改值，不会多存一份）" % t.get("珍珠奶茶"))


# ============================================================
# 【5】为什么字典查找平均 O(1)
# ============================================================
line("【5】为什么字典查找平均 O(1)")

# 数次数对比（延续第 14 课「数次数不掐秒表」）
for n in [8, 100, 1000]:
    scan_steps = n                 # 顺序查找最坏看满 n 个
    hash_steps = 1 + 1             # 哈希：算 1 次下标 + 本格比 1 次
    print("%4d 个元素：顺序查找最坏 %4d 次 vs 哈希约 %d 次" % (n, scan_steps, hash_steps))
print("关键：哈希先算下标，只翻那一小格；东西变多时，格子里通常还是没几个。")
print("但格子太少、装太满（负载因子高）时冲突变多就慢了 → 字典会自动扩容。")
print("Python 内置 dict 就是优化过的哈希表：平均 O(1)，最坏 O(n)（第 7 课用的就是它）。")


# ============================================================
# 【6】实战：奶茶店价目表（按名字秒查）
# ============================================================
line("【6】实战：奶茶店价目表（按名字秒查）")

price_book = {"珍珠奶茶": 12.0, "冰美式": 10.0, "柠檬水": 8.0, "抹茶拿铁": 16.0}
print("开店价目表：")
for name, p in price_book.items():
    print("  %s → %.1f 元" % (name, p))

order = ["珍珠奶茶", "抹茶拿铁", "珍珠奶茶", "冰美式"]
total = 0.0
print("顾客点单：")
for name in order:
    p = price_book.get(name)         # get 安全取值：没有返回 None，不崩（第 7 课）
    if p is None:
        print("  %s：今天不卖，跳过" % name)
        continue
    total += p
    print("  %s：%.1f 元" % (name, p))
print("本单合计：%.1f 元" % total)

price_book["柠檬水"] = 9.0           # 改价
price_book["热可可"] = 15.0          # 上新
del price_book["冰美式"]             # 下架
print("调价上新后：珍珠奶茶 %.1f 元 / 热可可 %.1f 元" %
      (price_book["珍珠奶茶"], price_book["热可可"]))
print("冰美式还在卖吗？%s" % ("冰美式" in price_book))
print("提醒：只有不可变的东西才能当键（第 17 课）——字符串、数字、元组可以，列表不行。")
