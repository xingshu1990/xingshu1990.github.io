# -*- coding: utf-8 -*-
"""
第 05 课 · 循环（Python 侧）
实战：奶茶店「批量处理订单」

本课知识点：
1. for 循环 —— 逐个处理列表里的每一单
2. range() —— 按次数重复
3. while 循环 —— 条件成立就一直做
4. break —— 提前喊停
5. continue —— 跳过本轮
6. 嵌套循环 —— 循环里再套循环（了解）

说明：列表 [ ] 和索引在这里只当工具用，第 07 课「列表/元组/字典/集合」系统学。
"""

print("=" * 48)
print("        奶茶店 · 批量订单处理系统")
print("=" * 48)

# ============ 1. for 循环：一单一单做 ============
# 昨天我们学会算一单的账。今天来了 4 单，难道把算账代码写 4 遍？
# 不用。for 循环帮你「从头到尾，每个都处理一遍」。
print("\n【1】for 循环：逐单结账")
orders = [12, 18, 8, 25]   # 今天 4 单的金额（元）
total = 0                   # 累计金额，先归零

for amount in orders:       # 每一轮，从 orders 拿出一单金额，放进 amount
    total = total + amount  # 累加（缩进的这两行都属于 for）
    print(f"  结账一单：{amount} 元，累计 {total} 元")

# 顶格的这行不属于 for，循环结束后才执行一次
print(f"  共 {len(orders)} 单，今日营业额 {total} 元")

# ============ 2. range()：按次数重复 ============
# range(1, 5) 生成 1、2、3、4 —— 含开头 1，不含结尾 5（「含头不含尾」）
print("\n【2】range()：按编号叫号")
for i in range(1, 5):
    print(f"  请 {i} 号顾客取餐")

# range(3) 从 0 开始，生成 0、1、2 —— 数数时常用
print("  -- 从 0 开始 --")
for i in range(3):
    print(f"  第 {i} 轮")

# ============ 3. while 循环：条件成立就一直做 ============
# for 适合「已知要几次」，while 适合「不知道几次，做到条件不成立为止」
print("\n【3】while 循环：开门倒计时")
countdown = 3
while countdown > 0:            # 只要倒计时大于 0 就继续
    print(f"  还有 {countdown} 秒开门")
    countdown = countdown - 1   # 关键：每轮改条件，否则永远停不下来（死循环）
print("  门开了！")

# ============ 4. break 与 continue ============
# break：找到目标就停手，后面的不看了
print("\n【4】break / continue：找单与跳过")
target = 18
for amount in orders:
    if amount == target:
        print(f"  找到 {target} 元的单，停止查找")
        break                    # 直接跳出整个 for
    print(f"  查看 {amount} 元，不是目标")

# continue：这一轮跳过，直接进下一轮（不跳出整个循环）
refund = 8
print("  -- 跳过退款单 --")
for amount in orders:
    if amount == refund:
        print(f"  {amount} 元是退款单，跳过")
        continue                 # 跳过本轮剩下的代码
    print(f"  正常结账 {amount} 元")

# ============ 5. 嵌套循环：多天营业额（了解） ============
# 循环里再放一个循环：外层数「第几天」，内层数「这一天的每一单」
print("\n【5】嵌套循环：三天营业额")
days = [
    [12, 18, 8],     # 第 1 天的 3 单
    [25, 10],        # 第 2 天的 2 单
    [6, 6, 6, 6],    # 第 3 天的 4 单
]

for day in range(len(days)):        # 外层：days 有 3 天 → 0、1、2
    day_total = 0                   # 每天重新归零
    for amount in days[day]:        # 内层：遍历这一天的每一单
        day_total = day_total + amount
    print(f"  第 {day + 1} 天：{len(days[day])} 单，营业额 {day_total} 元")

print("\n" + "=" * 48)
print("           今日营业结束 · 打烊")
print("=" * 48)
