# -*- coding: utf-8 -*-
"""第11课 · 模块与包：奶茶店分工协作版收银系统。

前 10 课都把代码写在一个文件里，越写越长。
本课把代码拆成多个文件（模块 + 包），主程序只负责「喊人干活」。
运行方式：在本文件所在目录执行  python 第11课_模块与包.py
"""

# 【1】导入标准库：Python 自带的现成工具箱，不用自己写
import random                       # 随机数工具：抽今日特价
from datetime import datetime       # 从 datetime 模块里只拿 datetime 这个类

# 【2】导入自定义模块（用 as 起别名，写起来短）
import 第11课_奶茶工具 as tools                       # 整个模块拿进来，用 tools.函数() 调用
from 第11课_奶茶工具 import calc_subtotal, apply_discount   # 只拿两个函数，直接用函数名

# 【3】从「包」里导入模块
import 第11课_奶茶包 as tea_pkg                       # 包本身
from 第11课_奶茶包 import 库存模块                     # 包里的库存模块

print("=" * 42)
print(tools.SHOP_NAME, "· 分工版收银系统")
print("=" * 42)

# 【段1】借标准库的现成工具
print("\n【1】借标准库的现成工具")
random.seed(2026)                                   # 固定种子，让每次运行结果一样，方便核对
today = datetime(2026, 12, 13)                      # 造一个固定日期，输出可复现
specials = ["珍珠奶茶", "冰美式", "柠檬水", "热可可"]
lucky = random.choice(specials)                     # 从列表里随机抽一个
print("  营业日期：", today.strftime("%Y-%m-%d"))
print("  今日抽签特价：", lucky)

# 【段2】import 模块：用「模块名.函数()」调用
print("\n【2】import 模块：用 模块名.函数() 调用")
s1 = tools.calc_subtotal(12, 2)
print("  工具模块里的店名：", tools.SHOP_NAME)
print("  珍珠奶茶 12 元 x 2 杯小计：", s1)
print("  满减后：", tools.apply_discount(s1))

# 【段3】from 模块 import 函数：直接用函数名，不用带模块名
print("\n【3】from 模块 import 函数：直接用函数名")
s2 = calc_subtotal(10, 3)
pay2, hit2 = apply_discount(s2)
print("  冰美式 10 元 x 3 杯小计：", s2)
print("  是否享受满减：", hit2, "实付：", pay2)
print("  格式化小票行：", tools.format_line("珍珠奶茶", 12, 2))

# 【段4】__name__ 演示：被 import 的模块，自测段不会执行
print("\n【4】__name__ 演示")
print("  主程序自己的 __name__ =", __name__)
print("  工具模块被导入后的 __name__ =", tools.__name__)
print("  所以工具模块末尾的自测段没有打印（被导入 ≠ 直接运行）")

# 【段5】从包里导入模块：库存管理
print("\n【5】从包导入模块：库存管理")
print("  包的版本号：", tea_pkg.PACKAGE_VERSION)
print("  初始库存：", 库存模块.STOCK)
ok = 库存模块.sell("珍珠奶茶", 2)
print("  卖出珍珠奶茶 2 杯成功？", ok)
print("  卖后库存：", 库存模块.STOCK)

# 【段6】综合：把模块、包、标准库拼成一单完整收银
print("\n【6】综合：分工版收银一单")
order = [("珍珠奶茶", 12, 2), ("冰美式", 10, 1), ("柠檬水", 8, 3)]
total = 0
for name, price, count in order:
    total += calc_subtotal(price, count)
    print(tools.format_line(name, price, count))
pay, hit = apply_discount(total)
print("  合计：", total, "元")
print("  满 50 减 8？", hit, "实付：", pay, "元")
print("=" * 42)
