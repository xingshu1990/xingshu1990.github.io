# -*- coding: utf-8 -*-
"""
第 06 课 · 函数（Python 单语言体系）
实战：奶茶店「点单打包小票机」

本课知识点：
1. 函数 = 给一段代码起名字，打包好，想用就喊名字
2. def 定义函数：def 名字(参数): + 冒号 + 缩进
3. 调用函数：名字(数据)
4. 参数：形参（定义时写的占位）vs 实参（调用时传进去的真数据）
5. 返回值 return：把函数算出的结果交出来
6. 默认参数：不传也有的值
7. 提前 return：满足条件就提前结束函数
8. 函数里调用函数：把小函数拼成大功能
9. 变量作用域：函数里的变量是「局部」的（了解）

说明：本课只用已学过的变量、类型、运算、条件、循环、f-string、print。
列表 [ ] 只当工具用，第 07 课「列表/元组/字典/集合」系统学。
"""

print("=" * 50)
print("        奶茶店 · 点单打包小票机")
print("=" * 50)

# ============ 1. 最简单的函数：打招呼 ============
# 没有函数时，每次打招呼都要重写一遍 print。
# 有了函数，写一次，喊名字就能用很多次。
print("\n【1】定义并调用函数")
def say_hello():
    """打招呼：一个最简单的函数，没有参数也没有返回值"""
    print("  欢迎光临，请问喝点什么？")

say_hello()          # 调用函数一次
say_hello()          # 再喊一次，代码不用重写


# ============ 2. 带参数的函数：算一杯的价格 ============
# 参数就是「留好的空位」，调用时把真实数据填进去。
print("\n【2】带参数的函数")

def cup_price(price, count):
    """算一杯饮品小计：price 单价，count 杯数"""
    total = price * count          # total 是局部变量，只在这个函数里能用
    print(f"  {price} 元 × {count} 杯 = {total} 元")
    return total                   # 把结果交出来

cup_price(12, 3)     # 12 元一杯，买 3 杯
cup_price(8, 2)      # 8 元一杯，买 2 杯

# 形参 vs 实参：
# 定义时的 price、count 叫「形参」（占位用的名字）
# 调用时的 12、3 叫「实参」（真正传进去的数据）




# ============ 3. 返回值 return：把结果拿出来接着用 ============
# 上一节只是「打印」出小计，程序自己拿不到这个数。
# return 把结果交出来，才能继续算账。
print("\n【3】return 返回值")

a = cup_price(12, 3)   # 函数返回 36，用变量 a 接住
b = cup_price(8, 2)    # 返回 16，用变量 b 接住
print(f"  两单合计：{a} + {b} = {a + b} 元")




# ============ 4. 默认参数：不传也有值 ============
# 大多数杯子是中杯，就把「中杯」设为默认值。
# 调用时不传就用默认值，传了就用传的值。
print("\n【4】默认参数")

def make_cup(name, size="中杯"):
    """做一杯饮品：name 品名，size 杯型（默认中杯）"""
    print(f"  做一杯 {size} {name}")

make_cup("珍珠奶茶")        # 没传 size → 用默认「中杯」
make_cup("芋泥啵啵", "大杯")  # 传了 size → 用「大杯」




# ============ 5. 提前 return：满足条件就收工 ============
# 会员打 9 折；不是会员直接按原价返回，函数到此结束。
print("\n【5】提前 return")

def final_price(amount, is_member):
    """算实付：会员打 9 折"""
    if is_member:
        return amount * 0.9       # 会员：打完折就返回，函数结束
    return amount                 # 非会员：原价返回

print(f"  会员 50 元 → 实付 {final_price(50, True)} 元")
print(f"  散客 50 元 → 实付 {final_price(50, False)} 元")




# ============ 6. 函数里调用函数：拼成大功能 ============
# 小票机 = 算小计 + 算实付 + 打印小票。
# 每个小步骤写成一个函数，再用一个大函数把它们串起来。
print("\n【6】函数里调用函数")

def print_receipt(name, price, count, is_member):
    """打包打印一张小票"""
    sub = cup_price(price, count)        # 调用算小计的函数
    paid = final_price(sub, is_member)   # 调用算实付的函数
    print(f"  品名：{name}")
    print(f"  小计：{sub} 元")
    print(f"  实付：{paid} 元")
    print("  --------------------")

print_receipt("珍珠奶茶", 12, 3, True)    # 一张会员小票
print_receipt("冰美式", 18, 1, False)     # 一张散客小票




# ============ 7. 作用域：函数里的变量是「局部」的（了解） ============
# 函数里定义的变量，出了函数就用不了。这叫「局部变量」。
print("\n【7】变量作用域（了解）")

shop_name = "奶茶小店"    # 这是全局变量，外面定义的

def show_scope():
    temp = "柜台"         # 这是局部变量，只在这个函数里活着
    print(f"  {shop_name} · {temp}")   # 函数里能读到全局变量 shop_name

show_scope()
# print(temp)            # 取消这行注释会报错：NameError，外面看不到 temp




print("\n" + "=" * 50)
print("           今日打烊 · 小票机下班")
print("=" * 50)
