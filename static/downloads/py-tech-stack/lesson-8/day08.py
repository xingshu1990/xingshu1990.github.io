# -*- coding: utf-8 -*-
"""
第 8 课：函数 def —— 把一套动作打包成一个"按钮"

本文件分 6 个部分，建议从上到下按顺序运行，不要跳。
运行方法（Windows 命令行）：
    python day08.py
"""

# ============================================================
# 第一部分：定义 vs 调用 —— 写菜谱 和 照着做，是两件事
# ============================================================
print("=" * 46)
print("第 8 课：函数 def")
print("=" * 46)

print("\n【1】先定义一个函数，看看会不会马上执行")


# def 是 define（定义）的缩写，意思是"我要造一个新按钮"
# say_hello 是给这个按钮起的名字，自己起，规矩和变量名一样
# 名字后面必须跟一对英文括号 ()，最后是英文冒号 :
def say_hello():
    # 下面缩进 4 个空格的这几行，就是这个按钮被按下时要做的事
    print("  你好，欢迎光临！")
    print("  请问需要点什么？")


# 注意：上面这段代码跑过去了，但屏幕上什么也没多出来。
# 因为 def 只是"把菜谱写进本子里"，还没人照着做。
print("--- 上面 def 已经写完了，但屏幕没有多出任何字 ---")
print("--- 因为定义只是记账，不是执行 ---")

print("\n--- 现在开始「按下按钮」（专业说法叫「调用」）---")
# 调用 = 写函数名 + 一对括号。括号就是那个"按下去"的动作
say_hello()
say_hello()  # 再按一次，它就再干一遍。这就是函数最值钱的地方：写一次，用无数次


# ============================================================
# 第二部分：参数 —— 给按钮加一个"投币口"
# ============================================================
print("\n【2】参数：让同一个按钮处理不同的东西")


# 括号里写的 name 叫"参数"（parameter），中文直译"参数量"
# 它就是个占位符，意思是"这里待会儿会有人递一个东西进来，我先叫它 name"
def greet(name):
    print("  你好，" + name + "！")


# 调用时把真东西放进括号，这个真东西叫"实参"（argument）
greet("张伟")   # name 这个位置接到了 "张伟"
greet("李娜")   # 同一个按钮，换个东西递进去，结果就变了


print("\n--- 多个参数：按顺序对号入座 ---")


# 三个参数，调用时就得按 name → price → count 的顺序递三个
def make_receipt(item, price, count):
    total = price * count
    print("  " + item + " × " + str(count) + " 件，共 " + str(total) + " 元")


make_receipt("矿泉水", 2.5, 4)   # item=矿泉水  price=2.5  count=4
make_receipt("方便面", 5.0, 2)   # 顺序错了就会张冠李戴，见下面这行


print("\n--- 顺序递错会怎样？（下面这行是故意写错的示范，会报错）---")
# make_receipt(3, "面包", 2)      # 把数字递给了 item，会报 TypeError
# 把上面这行前面的 # 去掉，你就能亲眼看到报错长什么样


print("\n--- 默认参数：不递就用我提前写好的 ---")


# greeting="你好" 这种写法叫"默认参数"：调用时递了就用你递的，没递就用"你好"
# 规矩：带默认值的参数，必须排在没默认值的参数后面
def greet2(name, greeting="你好"):
    print("  " + greeting + "，" + name + "！")


greet2("张伟")                    # 没递第二个 → 用默认的"你好"
greet2("张伟", "早上好")          # 递了 → 用"早上好"
greet2("张伟", greeting="晚上好") # 点名递（关键字参数），更清楚，不怕顺序错


# ============================================================
# 第三部分：return —— 函数把成果"交回来"
# ============================================================
print("\n【3】print 和 return 的区别（本课第一大坑）")


# 这个函数只是"喊出来"给你看，喊完手里什么也没留下
def add_print(a, b):
    print("  [add_print 喊了一声] 结果是", a + b)


# 这个函数是"把结果递回来"，递回来的东西可以被接住、被继续用
def add_return(a, b):
    return a + b


add_print(3, 5)                 # 屏幕上出现一行字，但结果没交到你手上

result = add_return(3, 5)       # return 交回来的东西，被 result 接住了
print("  add_return 交回来的东西是：", result)
print("  既然是数字，就能继续算：result × 10 =", result * 10)


print("\n--- 没写 return 的函数，交回来的是什么？---")
x = add_print(3, 5)             # add_print 里没有 return
print("  接住 add_print 的结果，得到的是：", x)   # 会得到 None
print("  None 的意思是「什么都没有」，不是 0，也不是空字符串")


print("\n--- return 后面的代码不会执行（提前下班）---")


def check_score(score):
    if score >= 60:
        return "及格"           # 一执行到 return，函数立刻结束，下面全跳过
        print("  这句话永远不会被打印")   # 这行叫"死代码"
    return "不及格"


print("  59 分 →", check_score(59))
print("  85 分 →", check_score(85))


# ============================================================
# 第四部分：局部变量 —— 函数是一间"关着门的房间"
# ============================================================
print("\n【4】函数里的变量，外面看不见")


def calc():
    secret = 100                # secret 只在 calc 这间房里存在
    print("  房间里面能看到 secret =", secret)


calc()
print("  出了房间，secret 就没了。下面这行如果打开，会报 NameError：")
# print(secret)

# 但反方向是通的：函数可以"看见"外面的变量
price_outside = 12.0


def show_price():
    print("  函数里能看见外面的 price_outside =", price_outside)


show_price()


# ============================================================
# 第五部分：实战案例 —— 快递费计算器
# ============================================================
print("\n" + "=" * 46)
print("【5】实战：快递费计算器")
print("=" * 46)


def shipping_fee(weight, is_remote=False, is_vip=False):
    """
    计算一笔快递费，把结果"交回来"（return）。

    weight     首重/续重用的重量，单位：公斤
    is_remote  是否偏远地区，默认 False（不偏远）
    is_vip     是否会员，默认 False（不是会员）
    """
    # 第一步：按重量算基础运费
    if weight <= 1:
        fee = 8.0                       # 1 公斤以内，首重 8 元
    elif weight <= 3:
        fee = 8.0 + (weight - 1) * 3.0  # 1~3 公斤，超出部分每公斤 3 元
    else:
        fee = 8.0 + 2 * 3.0 + (weight - 3) * 2.0   # 3 公斤以上，再超出部分每公斤 2 元

    # 第二步：偏远地区加价
    if is_remote:
        fee = fee + 5.0

    # 第三步：会员打八折
    if is_vip:
        fee = fee * 0.8

    # 第四步：把算好的数字交回去（不是 print！）
    return round(fee, 2)


# 一张价目对照表，把各种情况一次性打出来
print("  重量   偏远   会员   运费")
print("  " + "-" * 30)
print("  0.5kg   否     否   ", shipping_fee(0.5), "元")
print("  2.0kg   否     否   ", shipping_fee(2.0), "元")
print("  5.0kg   否     否   ", shipping_fee(5.0), "元")
print("  5.0kg   是     否   ", shipping_fee(5.0, True), "元")
print("  5.0kg   是     是   ", shipping_fee(5.0, True, True), "元")

# 因为 shipping_fee 是"交回来"的，所以可以拿来做统计
total = 0
for w in [0.5, 2.0, 5.0]:
    total = total + shipping_fee(w)
print("\n  三单合计：", round(total, 2), "元")
print("  ↑ 这就是 return 的价值：结果能接着参与计算，print 做不到")


# ============================================================
# 第六部分：一个函数能不能交回多件东西
# ============================================================
print("\n【6】一次交回多个结果")


def split_bill(total, people):
    """把总金额按人数平摊，交回（每人金额, 总金额）两样东西"""
    each = round(total / people, 2)
    return each, total          # 用逗号隔开，就是交回一个"元组"


per, tot = split_bill(200, 3)   # 左边也用逗号接，一一对应
print("  总", tot, "元，3 人平摊，每人", per, "元")

print("\n" + "=" * 46)
print("第 8 课演示结束。下一课：文件读写。")
print("=" * 46)
