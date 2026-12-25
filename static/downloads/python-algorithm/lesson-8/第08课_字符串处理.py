# -*- coding: utf-8 -*-
"""
第 08 课 · 字符串处理
实战：奶茶店「小票文字排版」+「订单流水按逗号拆分成列表」

本代码只用已学知识：变量、类型、运算、条件判断、循环、函数、
f-string、列表/字典（第 01—07 课）。
六段演示 + 一个综合实战，每段都用 print 打印过程，方便对照课程逐字核对。
"""

print("=" * 50)
print("        奶茶店 · 文字处理的日常")
print("=" * 50)

# ============================================================
# 【1】字符串是什么：用引号包起来的一串文字
# ============================================================
print("\n【1】字符串：用引号包起来的一串文字")
shop = "奶茶小店"
slogan = "每天一杯，快乐加倍"
print(f"  店名：{shop}")
print(f"  标语：{slogan}")
print(f"  店名长度：{len(shop)} 个字")        # len() 数的是字符个数
print(f"  标语长度：{len(slogan)} 个字")

# 拼接：用 + 把两段文字接起来
welcome = shop + " 欢迎你！"
print(f"  拼接欢迎语：{welcome}")

# 重复：用 * 把文字重复若干遍（小票分隔线就靠它）
line = "-" * 20
print(f"  重复 20 个横线：{line}")

# ============================================================
# 【2】索引与切片：取出文字的一部分
# ============================================================
print("\n【2】索引与切片：取出文字的一部分")
text = "珍珠奶茶"
print(f"  原文：{text}")
print(f"  第 1 个字 text[0]：{text[0]}")      # 下标从 0 开始
print(f"  第 2 个字 text[1]：{text[1]}")
print(f"  最后一个字 text[-1]：{text[-1]}")   # -1 是最后一个

# 切片 [开头:结尾]：含开头，不含结尾
print(f"  text[0:2]：{text[0:2]}")            # 珍珠
print(f"  text[2:4]：{text[2:4]}")            # 奶茶
print(f"  text[1:3]：{text[1:3]}")            # 珠奶
print(f"  text[:2]：{text[:2]}")              # 从头开始
print(f"  text[2:]：{text[2:]}")              # 直到结尾
print(f"  text[1:99]：{text[1:99]}")          # 超出也不报错，切到哪算哪
# 注意：下标越界会报错（与切片不同），下面这行注释掉
# print(text[10])   # IndexError: string index out of range

# ============================================================
# 【3】查找：这段文字里有没有某个词、在哪个位置、出现几次
# ============================================================
print("\n【3】查找：有没有、在哪、出现几次")
msg = "珍珠奶茶 12 元，珍珠奶茶真好喝"
print(f"  原文：{msg}")
print(f"  '珍珠' 在不在：{'珍珠' in msg}")
print(f"  '咖啡' 在不在：{'咖啡' in msg}")
print(f"  find('珍珠') 位置：{msg.find('珍珠')}")   # 找到给位置，找不到给 -1
print(f"  find('咖啡') 位置：{msg.find('咖啡')}")   # -1 表示没找到
print(f"  count('珍珠') 次数：{msg.count('珍珠')}") # 出现 2 次
# index 找不到会报错（与 find 不同），下面这行注释掉
# print(msg.index('咖啡'))   # ValueError: substring not found

# ============================================================
# 【4】替换与清理：改文字、去空格
# ============================================================
print("\n【4】替换与清理")
raw = "  珍珠奶茶  12元  "
print(f"  原始文字（带空格）：【{raw}】")
print(f"  strip() 去两边空格：【{raw.strip()}】")

dirty = "冰美式 好喝，冰美式 提神"
print(f"  原文：{dirty}")
print(f"  replace 替换全部：{dirty.replace('冰美式', '热美式')}")
print(f"  replace 只换 1 个：{dirty.replace('冰美式', '热美式', 1)}")
print(f"  英文转大写：{'hello'.upper()}，转小写：{'HELLO'.lower()}")
# 字符串写好不能改某个字，下面这行注释掉
# text[0] = "龙"   # TypeError: 'str' object does not support item assignment

# ============================================================
# 【5】拆分与合并：一段文字变成列表，列表拼回文字
# ============================================================
print("\n【5】拆分 split 与合并 join")
flow = "珍珠奶茶,冰美式,珍珠奶茶,柠檬水"
print(f"  订单流水（逗号分隔）：{flow}")
items = flow.split(",")                     # 按逗号拆成列表（第 07 课的列表）
print(f"  split 拆开后：{items}")
print(f"  一共 {len(items)} 条记录")

tags = "珍珠 奶茶 冰 美式"
print(f"  空格分隔：{tags} → {tags.split()}")  # 不写参数时按空白拆

names = ["珍珠奶茶", "冰美式", "柠檬水"]
print(f"  列表拼回文字：{' / '.join(names)}")   # join 是 split 的反操作

# ============================================================
# 【6】综合实战：小票文字排版 + 订单流水按逗号拆分成列表
# ============================================================
print("\n【6】综合实战：小票文字排版 + 流水拆分")

price = {"珍珠奶茶": 12.0, "冰美式": 10.0, "矿泉水": 8.0}


def make_receipt(order_text, price_table):
    """把逗号分隔的订单流水做成一张小票，返回应收合计。"""
    names = order_text.split(",")       # 按逗号拆成列表（本课 split）
    total = 0.0
    print("  " + "=" * 26)
    print("  " + " " * 8 + "奶茶小店 · 小票")
    print("  " + "=" * 26)
    for name in names:
        name = name.strip()              # 去掉两边可能带的空格（本课 strip）
        unit = price_table.get(name, 0.0)  # 查单价，没有当 0（第 07 课 get）
        if unit <= 0:
            print(f"  {name}：未上架，跳过")
            continue                     # 只跳本轮（第 05 课 continue）
        total += unit
        blanks = " " * (10 - len(name))  # 用空格补齐，让金额大致对齐
        print(f"  {name}{blanks}{unit} 元")
    print("  " + "-" * 26)
    print(f"  合计：{total} 元")
    print("  " + "=" * 26)
    return total


flow2 = "珍珠奶茶, 冰美式, 珍珠奶茶, 热可可"
paid = make_receipt(flow2, price)
print(f"  小票应收合计：{paid} 元")

print("\n" + "=" * 50)
print("           今日打烊 · 文字收好")
print("=" * 50)
