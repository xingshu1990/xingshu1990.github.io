# -*- coding: utf-8 -*-
"""
第 02 课 · Python 部分
主题：变量与数据类型

实战案例：个人小店「库存便签」
用途：开店要记商品名、价格、数量、是否在卖。
      把这些信息贴好标签、装进盒子，程序才「记得住」东西，
      后面算账、改价、打印小票都靠它。

本课只用变量、print()、type()、len() 和 f-string 格式化：
不引入条件判断、循环、函数、列表（后续课程才讲）。
运行命令：python 第02课_变量与数据类型.py
"""

# ── 第 1 段：变量是什么 —— 给数据贴标签、装进盒子 ────────
# 变量 = 一个带名字的盒子，用「=」把右边的值装进左边的盒子。
# 注意：这里的「=」不是数学里的「等于」，而是「赋值」——把东西放进去。
# 生活类比：贴了「商品价格」标签的盒子，以后写这个名字就能拿到里面数。
print("=" * 44)
print("      个人小店 · 库存便签（Python）")
print("=" * 44)
print()

product = "矿泉水"     # 字符串 str：文字，用引号包起来
price = 2.5            # 浮点数 float：带小数点的数
count = 12             # 整数 int：不带小数点的数
on_sale = True         # 布尔 bool：只有 True(真) / False(假) 两种

# ── 第 2 段：把盒子里的东西取出来用 ──────────────────────
# f-string（在引号前加 f）：用 {} 挖个孔，把变量塞进去，显示时自动换成值。
# 这是第 01 课 print() 的自然升级——以前只能打印死文字，现在能打印变量值。
print("商品：", product)
print(f"单价：{price} 元")
print(f"数量：{count} 瓶")
print(f"在卖：{on_sale}")

# ── 第 3 段：type() —— 看看盒子里装的是哪一类东西 ────────
# type() 是「验类型」小工具：问它一句，它告诉你这是 str / float / int / bool。
# 为什么要分类型？因为不同类型能做的事不同：数字能加减，文字能拼长度。
print()
print("-" * 44)
print("四个盒子各装什么类型？")
print(f"  product → {type(product)}")
print(f"  price   → {type(price)}")
print(f"  count   → {type(count)}")
print(f"  on_sale → {type(on_sale)}")

# ── 第 4 段：Python 的变量「随时能改、换了值就换类型」 ────
# 卖出 3 瓶：把新结果重新装回 count 这个盒子（旧值 12 被覆盖）。
count = count - 3
# 更省事的写法是 count -= 3，效果一样，先写完整版更好懂。
print(f"卖出 3 瓶后，剩 {count} 瓶")
# Python 不锁定类型：同一个盒子原来装整数，现在也能改装文字。
count = "十二"  # 注意：这里故意把数字换成文字，演示「不锁类型」。
print(f"换个类型装进去：{count}，现在类型是 {type(count)}")
# 提醒：真实程序里别乱换类型，这里只为演示。要算账还得用回数字。
count = 9

# ── 第 5 段：类型转换 —— 把一种盒子倒进另一种盒子 ────────
# 生活类比：货架上的数字标签「12」是文字，要拿去算账得先转成真数字。
text_number = "12"          # 这是文字 str，不是数字，不能直接加减
real_number = int(text_number)  # int() 把文字转成整数
print()
print("-" * 44)
print("类型转换演示：")
print(f"  text_number = {text_number!r}  → 类型 {type(text_number)}")
print(f"  int(text_number) = {real_number} → 类型 {type(real_number)}")
print(f"  转完才能算：{real_number} + 8 = {real_number + 8}")
print(f"  str(2.5) = {str(2.5)!r}：数字也能转回文字")
print(f"  len('矿泉水') = {len('矿泉水')}：文字能数出几个字")

# ── 第 6 段：实战小结 —— 用变量算一算这批货值多少钱 ──────
total = price * count       # 单价 × 数量 = 总价（数字才能相乘）
print()
print("-" * 44)
print(f"算账：{price} 元 × {count} 瓶 = {total} 元")
print(f"    {product} 是否在卖：{on_sale}")
print("=" * 44)
print("结论：变量让程序「记得住」数据，是后面所有算法的基础。")
