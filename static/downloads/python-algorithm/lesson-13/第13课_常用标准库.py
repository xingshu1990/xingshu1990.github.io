# -*- coding: utf-8 -*-
"""第13课 · 常用标准库：日期时间、随机数、数学、文件路径。

运行方式：在本文件所在目录执行  python 第13课_常用标准库.py
第一阶段收官课：把前 12 课（变量/循环/函数/列表/文件/异常/模块）接上真实工程场景——
奶茶店「每日营业报表生成器」：自动算出营业时长、抽特价、算备货箱数、拼路径存报表。
"""

import datetime   # 日期时间：处理年月日、时分秒、时间差
import random     # 随机数：抽签、造测试数据
import math       # 数学：向上取整、开方、圆周率
import os         # 操作系统：路径、文件夹、文件

print("=" * 46)
print("奶茶小店 · 常用标准库 · 每日营业报表")
print("=" * 46)

# 【段1】datetime：日期和时间
# datetime.date(年, 月, 日) 造一个「只有日期」的对象；用固定日期保证课程输出可核对
print("\n【1】datetime 日期时间")
today = datetime.date(2026, 12, 14)
print("  今天是：", today)
print("  年/月/日：", today.year, "/", today.month, "/", today.day)
# datetime.datetime(年,月,日,时,分) 造一个「日期+时间」的对象
open_time = datetime.datetime(2026, 12, 14, 9, 30)
close_time = datetime.datetime(2026, 12, 14, 21, 0)
work = close_time - open_time          # 两个时间点相减 → 得到时间差
print("  营业时间差：", work)          # 减法结果是 11:30:00
print("  营业小时数：", work.total_seconds() / 3600)
# strftime 把日期按指定格式变成文字（第11课见过）；%Y年%m月%d日 是格式模板
print("  格式化日期：", today.strftime("%Y年%m月%d日"))

# 【段2】random：随机数
print("\n【2】random 随机数")
random.seed(42)                       # 固定「种子」：每次运行抽到同样的结果，方便核对
drinks = ["珍珠奶茶", "冰美式", "柠檬水", "热可可"]
special = random.choice(drinks)       # choice：从列表里随机挑一个
print("  今日特价：", special)
count = random.randint(1, 5)          # randint：随机整数，含两头 1~5
print("  抽中的试喝杯数：", count)

# 【段3】math：数学
print("\n【3】math 数学")
need = 45                             # 今天预估卖出 45 杯
per_box = 20                          # 原料一箱可做 20 杯
boxes = math.ceil(need / per_box)     # ceil 向上取整：45/20=2.25 → 买 3 箱才够
print("  需要", need, "杯，每箱", per_box, "杯 → 买", boxes, "箱")
print("  向下取整 floor(2.9)：", math.floor(2.9))
print("  开平方 sqrt(9)：", math.sqrt(9))
print("  圆周率 pi：", round(math.pi, 4))

# 【段4】os / os.path：路径与文件夹
print("\n【4】os 文件路径")
base = os.path.dirname(os.path.abspath(__file__))   # 本文件所在文件夹（绝对路径）
report_dir = os.path.join(base, "第13课_报表")      # 拼出子文件夹路径，不用手写斜杠
print("  当前脚本目录：", base)
print("  报表文件夹路径：", report_dir)
print("  文件夹已存在？", os.path.exists(report_dir))  # exists 判断存在与否
if not os.path.exists(report_dir):
    os.makedirs(report_dir)                           # 不存在就创建，已存在则跳过
    print("  已创建报表文件夹")
print("  创建后存在？", os.path.exists(report_dir))

# 【段5】综合实战：每日营业报表生成器（把前 12 课能力串起来）
print("\n【5】综合实战：每日营业报表生成器")

# 用函数算营业额（第06课函数）
orders = [("珍珠奶茶", 12, 2), ("冰美式", 10, 1), ("柠檬水", 8, 3)]
def total_sales(items):
    """items 里每项是 (名字, 单价, 杯数)，返回总营业额。"""
    total = 0
    for name, price, qty in items:
        total += price * qty
    return total

revenue = total_sales(orders)

# 用列表攒行，最后一次性写入（第07课列表）
lines = []
lines.append("奶茶小店 · 每日营业报表")
lines.append("营业日期：" + today.strftime("%Y-%m-%d"))
lines.append("营业时长：" + str(work))
lines.append("今日特价：" + special + "，试喝 " + str(count) + " 杯")
lines.append("备货计划：" + str(need) + " 杯 = " + str(boxes) + " 箱")
lines.append("今日营业额：" + str(revenue) + " 元")

# 写文件 + 异常处理 + 读回验证（第09课文件操作、第10课异常处理）
report_path = os.path.join(report_dir, "营业报表.txt")
try:
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  报表已保存：", report_path)
    print("  文件大小：", os.path.getsize(report_path), "字节")
    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()
    print("  读回的行数：", len(content.splitlines()))
    for line in content.splitlines():
        print("   |", line)
except OSError as e:
    print("  写或读报表出错：", e)

# 【段6】os.listdir：看看文件夹里有什么（了解）
print("\n【6】os.listdir 列出文件夹内容")
files = os.listdir(report_dir)
print("  报表文件夹里的文件：", files)

print("=" * 46)
