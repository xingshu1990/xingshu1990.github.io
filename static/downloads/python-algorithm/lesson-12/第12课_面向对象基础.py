# -*- coding: utf-8 -*-
"""第12课 · 面向对象基础：用「类」描述一杯饮品，把数据和操作打包成对象。

运行方式：在本文件所在目录执行  python 第12课_面向对象基础.py
延续第 11 课奶茶店故事线：模块+包把代码分工，本课把「一杯饮品」做成一个对象。
"""

# 【1】定义类 class：一张「饮品配方卡」，规定每杯饮品有哪些数据、会做哪些事
class Drink:
    """一杯饮品。名字/单价/杯数是数据，算小计/打印小票行是操作。"""

    shop = "奶茶小店"  # 类属性：所有饮品共享的店名（本课了解）

    # __init__ 构造方法：建对象时 Python 自动调用，用来给对象装上自己的数据
    def __init__(self, name, price, count):
        self.name = name    # 实例属性：这杯饮品的名字（self = 这杯饮品自己）
        self.price = price  # 实例属性：单价
        self.count = count  # 实例属性：杯数

    # 方法：对象会做的第一件事——算这杯的小计
    def subtotal(self):
        return self.price * self.count

    # 方法：对象会做的第二件事——生成一行小票文字
    def receipt_line(self):
        return "  {} x {} = {:.1f} 元".format(self.name, self.count, self.subtotal())


print("=" * 42)
print(Drink.shop, "· 面向对象版收银系统")
print("=" * 42)

# 【段1】创建对象：类名(数据) 就做出一杯具体的饮品
print("\n【1】创建对象：按配方卡做出一杯饮品")
d1 = Drink("珍珠奶茶", 12, 2)
print("  做出第 1 杯：珍珠奶茶，单价 12 元，2 杯")
print("  名字属性：", d1.name)
print("  单价属性：", d1.price)
print("  杯数属性：", d1.count)

# 【段2】调用方法：对象.方法() 让对象自己算、自己排版
print("\n【2】调用方法：对象.方法()")
print("  小计：", d1.subtotal())
print("  小票行：", d1.receipt_line())

# 【段3】self 是什么：方法里的 self 就是「这杯饮品自己」
print("\n【3】self 的真相")
print("  写 d1.subtotal() 时，Python 自动把 d1 传成 self")
print("  手动写 Drink.subtotal(d1) 结果一样：", Drink.subtotal(d1))

# 【段4】多个对象：各有各的数据，共用同一套方法
print("\n【4】多杯饮品：数据各自一份，方法共用一套")
d2 = Drink("冰美式", 10, 1)
d3 = Drink("柠檬水", 8, 3)
for cup in (d1, d2, d3):
    print("  ", cup.name, "小计", cup.subtotal(), "元")

# 【段5】类属性 vs 实例属性（了解）
print("\n【5】类属性 vs 实例属性")
print("  类属性 Drink.shop（大家共享）：", Drink.shop)
print("  d1.shop（对象也能读到）：", d1.shop)

# 【段6】综合：把对象拼成一单收银（满 50 减 8，沿用第 11 课规则）
print("\n【6】综合：面向对象版收银一单")
total = 0
for cup in (d1, d2, d3):
    total += cup.subtotal()
    print(" ", cup.receipt_line())
pay = total - 8 if total >= 50 else total
print("  合计：", total, "元")
print("  满 50 减 8？", total >= 50, "实付：", pay, "元")
print("=" * 42)
