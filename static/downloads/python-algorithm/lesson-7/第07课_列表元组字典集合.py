# -*- coding: utf-8 -*-
"""
第 07 课 · 列表、元组、字典与集合
实战：奶茶店「订单本 + 库存表」——把一堆数据装进一个盒子

本代码只用已学知识：变量、类型、运算、条件判断、循环、函数、f-string。
四段演示 + 一个综合实战，每段都用 print 打印过程，方便对照课程逐字核对。
"""

print("=" * 50)
print("        奶茶店 · 订单本与库存表")
print("=" * 50)

# ============================================================
# 【1】列表 list：把一串数据按顺序装进一个盒子
# ============================================================
print("\n【1】列表：按顺序装一串数据")
orders = ["珍珠奶茶", "冰美式", "芋泥啵啵", "杨枝甘露"]  # 方括号 [] 建列表
print(f"  今天的订单：{orders}")
print(f"  一共 {len(orders)} 单")                 # len() 数个数
print(f"  第 1 单：{orders[0]}")                  # 索引从 0 开始
print(f"  第 2 单：{orders[1]}")
print(f"  最后一单：{orders[-1]}")               # -1 是最后一个

# 改：按下标改某一单
orders[1] = "热美式"                             # 冰美式卖完了，换成热美式
print(f"  改过之后：{orders}")

# 增：append 在末尾追加，insert 在指定位置插入
orders.append("柠檬水")                          # 末尾加一单
orders.insert(0, "抹茶拿铁")                     # 排到第 0 位（最前面）
print(f"  加单之后：{orders}")

# 删：pop 按位置删（不写位置删最后一个），remove 按内容删
last = orders.pop()                              # 删掉最后一单，并把它交出来
print(f"  删掉的最后一单是：{last}")
orders.remove("杨枝甘露")                        # 按名字删掉这一单
print(f"  删过之后：{orders}")

# 查：in 判断在不在
print(f"  '柠檬水' 在订单里吗：{'柠檬水' in orders}")
print(f"  '杨枝甘露' 在订单里吗：{'杨枝甘露' in orders}")

# ============================================================
# 【2】列表遍历：用 for 逐个处理（第 05 课的循环）
# ============================================================
print("\n【2】列表遍历：逐单叫号")
for i, name in enumerate(orders):                # enumerate 同时拿到序号和内容
    print(f"  第 {i + 1} 号：{name}")

# 不用 enumerate 也能遍历，直接拿内容
print("  只报品名：", end="")
for name in orders:
    print(name, end=" / ")
print()

# ============================================================
# 【3】元组 tuple：装好后不打算改的清单（用圆括号 ()）
# ============================================================
print("\n【3】元组：写好就不改的配方")
recipe = ("珍珠奶茶", 12.0, "中杯")              # 圆括号 () 建元组
print(f"  配方：{recipe}")
print(f"  品名：{recipe[0]}，单价：{recipe[1]}，杯型：{recipe[2]}")
print(f"  元组也能 len 和 in：{len(recipe)} 项，'中杯' 在不在 → {'中杯' in recipe}")
# 元组一旦写好就不能改（下面这行会报错，所以注释掉）
# recipe[1] = 15.0   # TypeError: 'tuple' object does not support item assignment

# ============================================================
# 【4】字典 dict：用「名字」当标签找东西（键值对）
# ============================================================
print("\n【4】字典：库存表（品名 → 剩余杯数）")
stock = {"珍珠奶茶": 20, "冰美式": 15, "芋泥啵啵": 8, "杨枝甘露": 0}
print(f"  库存表：{stock}")
print(f"  珍珠奶茶还剩：{stock['珍珠奶茶']} 杯")   # 用键取值，方括号里写键
print(f"  杨枝甘露还剩：{stock['杨枝甘露']} 杯")

# 改：按键改值
stock["芋泥啵啵"] = 30                            # 进货了
print(f"  进货后芋泥啵啵：{stock['芋泥啵啵']} 杯")

# 增：写一个不存在的键就是新增
stock["柠檬水"] = 12
print(f"  新增柠檬水后：{stock}")

# 删：del 按键删
del stock["杨枝甘露"]                            # 卖光下架
print(f"  下架杨枝甘露后：{stock}")

# 查：get 取值更保险——键不存在时给默认值，不报错
print(f"  冰美式还剩：{stock.get('冰美式', 0)} 杯")
print(f"  矿泉水（没有）剩：{stock.get('矿泉水', 0)} 杯")  # 不报错，返回 0

# 遍历字典：items() 同时拿键和值
print("  逐项看库存：")
for name, count in stock.items():
    print(f"    {name}：{count} 杯")

# ============================================================
# 【5】集合 set：去掉重复的东西（用花括号 {}）
# ============================================================
print("\n【5】集合：今天卖过的品类（自动去重）")
sold = ["珍珠奶茶", "冰美式", "珍珠奶茶", "芋泥啵啵", "冰美式", "珍珠奶茶"]
print(f"  原始订单流水：{sold}")
kinds = set(sold)                                # set() 去掉重复
print(f"  卖过几种（去重后）：{kinds}")
print(f"  一共 {len(kinds)} 种")

# 集合的常见用途：交、并、差（了解）
today = {"珍珠奶茶", "冰美式", "芋泥啵啵"}
yesterday = {"冰美式", "杨枝甘露"}
print(f"  两天都卖过的（交集）：{today & yesterday}")
print(f"  两天合起来卖过的（并集）：{today | yesterday}")
print(f"  今天新卖的（差集）：{today - yesterday}")

# ============================================================
# 【6】综合实战：用函数把「列表 + 字典」串成订单结算
# ============================================================
print("\n【6】综合实战：订单本 + 库存表联动结账")

price = {"珍珠奶茶": 12.0, "冰美式": 10.0, "芋泥啵啵": 14.0, "柠檬水": 8.0}


def check_out(buy_list, stock_table, price_table):
    """按订单本结账：查库存、算总价、扣库存。"""
    total = 0.0
    for name in buy_list:
        left = stock_table.get(name, 0)           # 查库存，没有当 0
        if left <= 0:
            print(f"  {name}：卖光了，跳过")
            continue
        unit = price_table.get(name, 0.0)         # 查单价
        total += unit                             # 累加到总价
        stock_table[name] = left - 1              # 库存减 1
        print(f"  {name}：{unit} 元，剩 {left - 1} 杯")
    return total


my_order = ["珍珠奶茶", "冰美式", "珍珠奶茶", "矿泉水"]
print("  客人点的单：", my_order)
paid = check_out(my_order, stock, price)
print(f"  应收合计：{paid} 元")
print(f"  结账后库存：{stock}")

print("\n" + "=" * 50)
print("           今日打烊 · 盒子收好")
print("=" * 50)
