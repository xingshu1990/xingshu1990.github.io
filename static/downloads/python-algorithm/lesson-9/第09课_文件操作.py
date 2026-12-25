# -*- coding: utf-8 -*-
"""
第 09 课 · 文件操作
实战：奶茶店「订单存盘 + 读回统计」小工具

只用已学知识：变量、类型、运算、条件判断、循环、函数、
f-string、列表/字典（第 01—07 课）、字符串 split/strip（第 08 课）。
本课新增：open() 打开文件、写入/读取、encoding 编码、with 语句。
"""

import os  # 标准库：用来查看文件大小（本课只需 getsize 一个功能）

# 账本文件放在本代码同目录；运行后会在磁盘上真实生成这个文件
DATA_FILE = "第09课_账本.txt"

print("=" * 50)
print("        奶茶店 · 账本存盘与读回")
print("=" * 50)

# ============================================================
# 【1】写入文件：open(文件, "w") + write()，encoding 指定编码
# ============================================================
print("\n【1】写文件：open(文件, 'w') 覆盖写 + encoding='utf-8'")
with open(DATA_FILE, "w", encoding="utf-8") as f:
    f.write("珍珠奶茶,12.0,2\n")
    f.write("冰美式,10.0,1\n")
    f.write("柠檬水,8.0,3\n")
print(f"  已写入账本：{DATA_FILE}")
print(f"  文件大小：{os.path.getsize(DATA_FILE)} 字节")

# ============================================================
# 【2】读回文件：open(文件, "r") + read() 一次读完
# ============================================================
print("\n【2】读文件：open(文件, 'r') + f.read() 一次读全部")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    content = f.read()               # read() 把全文读成一个字符串
print("  账本原文：")
print(content, end="")               # content 自带末尾换行，end="" 避免多出空行

# ============================================================
# 【3】with 语句：出缩进自动关文件，不用手动 f.close()
# ============================================================
print("\n【3】with 语句：离开缩进自动关文件")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    first = f.readline()             # 只读一行
print(f"  第一行：{first.strip()}")   # strip() 去掉行尾换行（第 08 课）

# ============================================================
# 【4】逐行读取 + split：把每行拆成字段（串第 08 课）
# ============================================================
print("\n【4】逐行读 readlines() + split(',') 拆字段")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    lines = f.readlines()            # 读成列表，一行一个元素
print(f"  一共 {len(lines)} 行")
for line in lines:
    parts = line.strip().split(",")  # 第 08 课：strip 去换行 + split 按逗号拆
    print(f"  拆开：{parts}")

# ============================================================
# 【5】追加模式 a：在末尾加，不覆盖原来的内容
# ============================================================
print("\n【5】追加：open(文件, 'a') 在末尾加一行，不覆盖")
with open(DATA_FILE, "a", encoding="utf-8") as f:
    f.write("热可可,15.0,1\n")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    print(f"  追加后共 {len(f.readlines())} 行（原来 3 行 + 新 1 行）")

# ============================================================
# 【6】综合实战：把订单列表存盘，再读回统计营业额
# ============================================================
print("\n【6】综合实战：订单存盘 + 读回统计")


def save_orders(filename, orders):
    """把订单存到文件。orders 形如 [(名字, 单价, 数量), ...]。"""
    with open(filename, "w", encoding="utf-8") as f:
        for name, price, count in orders:
            f.write(f"{name},{price},{count}\n")   # 用逗号拼成一行（第 08 课拼接）
    print(f"  已存盘 {len(orders)} 笔订单 → {filename}")


def stat_orders(filename):
    """从账本读回，统计总杯数与营业额，返回 (营业额, 杯数)。"""
    total = 0.0
    cups = 0
    with open(filename, "r", encoding="utf-8") as f:
        for line in f:                       # 文件可直接 for 逐行遍历
            line = line.strip()
            if not line:                     # 空行跳过，避免拆错
                continue
            name, price, count = line.split(",")   # 第 08 课 split
            total += float(price) * int(count)     # 第 02 课类型转换 + 第 03 课运算
            cups += int(count)
    return total, cups


today_orders = [("珍珠奶茶", 12.0, 2), ("冰美式", 10.0, 1), ("柠檬水", 8.0, 3)]
save_orders(DATA_FILE, today_orders)
revenue, total_cups = stat_orders(DATA_FILE)
print(f"  读回统计：共 {total_cups} 杯，营业额 {revenue} 元")

print("\n" + "=" * 50)
print("           今日打烊 · 账本已存好")
print("=" * 50)
