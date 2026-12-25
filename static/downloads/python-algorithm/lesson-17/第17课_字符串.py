# -*- coding: utf-8 -*-
"""第17课 字符串（第二阶段 · 数据结构视角）

字符串 = 一排连续编号的「字符格子」，但和数组不同——写好之后不能改某个字（不可变）。
本课把第16课数组的「按下标访问」迁移到字符串上，
讲透切片、查找、替换背后的原理，以及不可变带来的拼接代价。
"""

# 分节标题工具：让运行结果清晰分段
def section(title):
    print("\n" + "=" * 46)
    print(title)
    print("=" * 46)


# 【1】字符串 = 一排连续编号的字符格子
section("【1】字符串是一排编号格子")
shop = "奶茶小店"
print("整串：", shop, " 长度 len =", len(shop))
for i, ch in enumerate(shop):          # enumerate 同时拿「第几格」和「这一格的字」
    print("  第", i, "格 =", ch)


# 【2】按下标访问 + 不能改某个字（不可变）
section("【2】按下标访问 + 不能改某个字")
drink = "珍珠奶茶"
print("drink =", drink)
print("drink[0]  第 0 格 =", drink[0])
print("drink[-1] 最后一格 =", drink[-1])

# 对比：数组（list）能原地改某一格
nums = [1, 2, 3]
nums[0] = 99
print("数组 list 改第 0 格后：", nums)

# 字符串不能改某个字（drink[0] = "龙" 会 TypeError，见常见错误）
# 只能「造一个新串」：replace 返回新对象，原串不动
new_drink = drink.replace("珍", "龙")
print("字符串用 replace 造新串：", drink, "→", new_drink)
print("原串没被改、是新对象？", drink is not new_drink)


# 【3】切片原理：含头不含尾，返回新串（拷贝一份）
section("【3】切片原理：含头不含尾，返回新串")
text = "珍珠奶茶冰美式"
print("text =", text, " 长度 =", len(text))
print("text[0:4] 第0到4格(不含4) =", text[0:4])
print("text[4:]  第4格到末尾   =", text[4:])
print("text[:2]  开头到第2格   =", text[:2])
print("text[::2] 每隔1格取1个  =", text[::2])
print("切片越界 text[1:99] 不报错 =", text[1:99])
sub = text[0:4]
print("切片就是原串吗？", sub is text, " 是新对象？", sub is not text)


# 【4】查找原理：从头逐个看（顺序扫描，O(n)）
section("【4】查找原理：从头逐个看，O(n)")
def find_scan(s, target):
    """自己实现查找，数比较次数：从上到下逐个比，找到就停。"""
    steps = 0
    for i in range(len(s)):
        steps += 1
        if s[i] == target:
            return i, steps
    return -1, steps


menu = "珍珠奶茶冰美式柠檬水"       # 10 个字，下标 0~9
for kw in ["珍", "冰", "水", "不存在"]:
    pos, steps = find_scan(menu, kw)
    print("找", kw, "→ 位置", pos, " 比较了", steps, "次")

print("内置 in 判断 '冰' 在不在：", "冰" in menu)
print("内置 find('冰') =", menu.find("冰"))
print("内置 count('奶茶') =", menu.count("奶茶"))
try:
    menu.index("不存在")             # index 找不到会报错
except ValueError as e:
    print("内置 index 找不到报错：", e)


# 【5】不可变的代价：+= 拼接要反复造新串
section("【5】不可变的代价：拼接要反复造新串")
s = "珍珠奶茶"
r = s.replace("珍", "龙")
print("replace 后：", s, "→", r, " 原串未变？", s == "珍珠奶茶")

parts = ["珍珠奶茶", "冰美式", "柠檬水"] * 7   # 21 个片段


def plus_copy(p):
    """+= 拼接：每拼一次都要把「旧串 + 新片段」整体复制一遍。"""
    copied = 0
    cur = ""
    for seg in p:
        copied += len(cur) + len(seg)           # 本次复制的字符数
        cur = cur + seg
    return copied


def join_copy(p):
    """join 拼接：一次算好总长、只复制一遍全部字符。"""
    return sum(len(seg) for seg in p)


print("片段数 =", len(parts))
print("+= 逐次拼接：累计复制字符", plus_copy(parts), "个")
print("join 一次拼：累计复制字符", join_copy(parts), "个")
print("最终文字长度 =", len("".join(parts)))


# 【6】实战：小票排版 + 订单流水拆分
section("【6】实战：小票排版 + 订单流水拆分")
# 一份「流水单」：分号隔订单，逗号隔字段（第08课见过 split，这里讲透它怎么拆）
raw = "珍珠奶茶,12,2;冰美式,10,1;柠檬水,8,3"
lines = raw.split(";")
print("按分号拆成", len(lines), "条订单")

total = 0.0
receipt = ["==== 奶茶小店 小票 ===="]
for line in lines:
    name, price, count = line.split(",")        # 每条再按逗号拆成 3 个字段
    sub = float(price) * int(count)             # 拆出的是字符串，转回数字再算
    total += sub
    receipt.append(name + " x" + count + " = " + str(sub) + " 元")
receipt.append("-" * 20)                        #  "-" * 20 造分隔线
receipt.append("合计：" + str(total) + " 元")
print("\n".join(receipt))                       # join 把多行拼成一整张小票
