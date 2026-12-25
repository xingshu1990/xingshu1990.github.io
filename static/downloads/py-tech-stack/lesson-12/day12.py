# -*- coding: utf-8 -*-
"""day12.py —— 第 12 课：模块与 import

运行方式（命令行进到 code 目录）：
    python day12.py
"""

# ============================================================
# 第 1 部分：import 模块，用“模块名.函数名”调用
# ============================================================
print("=== 第 1 部分：import math（数学工具箱）===")

# import 的意思是“把一整个工具箱搬进来”。math 是 Python 自带的标准库，不用装。
import math

# 用的时候必须写“工具箱名.工具名”，中间那个点读作“的”
print("16 的平方根 =", math.sqrt(16))
print("2 的平方根 =", math.sqrt(2))
print("圆周率 π =", math.pi)
# ceil = 向上取整（天花板），floor = 向下取整（地板）
print("3.2 向上取整 =", math.ceil(3.2), "｜3.8 向下取整 =", math.floor(3.8))
# round 是四舍五入，但它有个“银行家舍入”的怪脾气：.5 的时候往偶数那边靠
print("round(3.5) =", round(3.5), "｜round(2.5) =", round(2.5))


# ============================================================
# 第 2 部分：from ... import ...，把工具单独拿出来
# ============================================================
print()
print("=== 第 2 部分：from math import sqrt（只拿一件工具）===")

# 只搬 sqrt 和 pi 这两件，不搬整个工具箱
from math import sqrt, pi

# 因为已经“拿出来放在手边”了，所以直接喊名字就行，不用再写 math.
print("25 的平方根 =", sqrt(25))
print("π 保留两位 =", round(pi, 2))

# as = “给它起个外号”。工具箱名太长时特别有用
import math as m
print("2 的 10 次方 =", m.pow(2, 10))

# 外号还能起中文（Python 3 允许中文变量名，好玩但正式项目别这么干）
from math import sqrt as 开方
print("81 的平方根 =", 开方(81))


# ============================================================
# 第 3 部分：random 随机工具箱
# ============================================================
print()
print("=== 第 3 部分：random（随机工具箱）===")

import random

# seed = 种子。种下同一个数字，随机出来的结果就固定不变（方便测试、方便对答案）
random.seed(42)

# randint(a, b)：在 a 到 b 之间随机取一个整数，两头都能取到
print("1~100 随机整数 =", random.randint(1, 100))

# choice(列表)：从列表里随机抽一个
print("石头剪刀布随机出手 =", random.choice(["石头", "剪刀", "布"]))

# shuffle(列表)：把列表原地打乱（注意：它不返回新列表，直接改原来那个）
deck = [1, 2, 3, 4, 5]
random.shuffle(deck)
print("打乱后的 1~5 =", deck)

# sample(列表, 个数)：不重复地抽几个，抽出来的是新列表
print("从 1~10 里抽 3 个不重复的 =", random.sample(range(1, 11), 3))


# ============================================================
# 第 4 部分：time 与 datetime，跟时间打交道
# ============================================================
print()
print("=== 第 4 部分：time / datetime（时间工具箱）===")

import time
from datetime import datetime

# time.time() 拿到“时间戳”：从 1970-01-01 08:00:00（北京时间）到现在，一共过了多少秒
# 这个数字每次运行都不一样，所以这里只打印它的“整数部分有多少位”
stamp = time.time()
print("时间戳是一个", len(str(int(stamp))), "位的整数")

# fromtimestamp(秒数)：把时间戳翻译成人看得懂的日期时间
print("1701388800 是 →", datetime.fromtimestamp(1701388800))

# strftime = string format time，“把时间格式化成文字”
# %Y 年 %m 月 %d 日 %H 时 %M 分 %S 秒
print("今天日期 →", datetime.now().strftime("%Y-%m-%d"))
print("现在时刻 →", datetime.now().strftime("%H:%M:%S"))

# sleep(秒)：让程序“睡一会儿”再往下走，做限速、做倒计时都靠它
start = time.time()
time.sleep(0.1)                       # 睡 0.1 秒
print("睡了 %.2f 秒" % (time.time() - start))


# ============================================================
# 第 5 部分：os 工具箱 —— 管文件、管路径（本课的主角）
# ============================================================
print()
print("=== 第 5 部分：os（操作系统工具箱）===")

import os

# getcwd = get current working directory，“我现在站在哪个文件夹”
# basename 只取最后一段，避免把整条路径打出来（每个人电脑上的路径都不一样）
print("当前所在文件夹名 =", os.path.basename(os.getcwd()))

# path.join：拼路径。别自己写 "照片/" + 文件名，Windows 和 Mac 的分隔符不一样
print("拼出来的路径 =", os.path.join("照片", "旅行照片_001.jpg"))

# path.exists：问一句“这个文件/文件夹存在吗”，返回 True / False
print("day12.py 存在吗 =", os.path.exists("day12.py"))
print("不存在的文件存在吗 =", os.path.exists("根本没有这个文件.txt"))

# splitext：把一个文件名劈成“主干”和“扩展名”两半，返回的是一个元组
print("劈开 IMG_001.jpg =", os.path.splitext("IMG_001.jpg"))

# listdir：列出文件夹里的所有名字（只有名字，不带路径，也不分文件和文件夹）
print("照片文件夹里有", len(os.listdir("照片")), "个条目")


# ============================================================
# 第 6 部分：import 自己写的模块
# ============================================================
print()
print("=== 第 6 部分：import 自己写的 day12_tools ===")

# day12_tools 是我自己写的一个 .py 文件，和本文件在同一个文件夹里
# 只要在同一个文件夹，import 的时候不用写 .py 后缀
import day12_tools

# 模块里的“变量”也能取到
print("工具箱版本号 =", day12_tools.VERSION)

# 模块里的函数，用法和标准库一模一样
dirty = "   快递，到了吗！！  "
print("洗之前 = 【%s】" % dirty)
print("洗之后 = 【%s】" % day12_tools.clean_text(dirty))

# 也可以只从自己的模块里拿一件工具出来
from day12_tools import shipping_fee, yuan

print("2.5kg 普通件运费 =", yuan(shipping_fee(2.5)))
print("5kg 偏远会员件运费 =", yuan(shipping_fee(5, is_remote=True, is_vip=True)))


# ============================================================
# 第 7 部分：模块只被真正加载一次
# ============================================================
print()
print("=== 第 7 部分：再 import 一次，看会不会重复加载 ===")

# 下面这行再写一次 import，但上面第 6 部分已经加载过了
# Python 会把加载过的模块记在内存里，第二次 import 直接拿现成的，不重新执行
import day12_tools

print("第二次 import 之后，版本号还是 =", day12_tools.VERSION)
print("（如果上面没有再出现一次【加载提示】，就说明模块只加载了一次）")


# ============================================================
# 第 8 部分：把零件串起来 —— 从通讯录里随机抽一位幸运客户
# ============================================================
print()
print("=== 第 8 部分：综合小案例（random + json + 自己的模块）===")

import json

# 读第 10 课存下来的通讯录（如果文件不在就跳过这一部分，不让程序崩）
if os.path.exists("contacts.json"):
    with open("contacts.json", "r", encoding="utf-8") as f:
        contacts = json.load(f)

    # 只保留“名字不为空”的人，避免抽到一个空名字
    lucky_pool = []
    for person in contacts:
        name = day12_tools.clean_text(person.get("姓名"))
        if name != "":
            lucky_pool.append(name)

    print("参与抽奖的人数 =", len(lucky_pool))
    if lucky_pool:
        print("今天的幸运客户 =", random.choice(lucky_pool))
else:
    print("没找到 contacts.json，先跑一遍第 10 课的 day10_contacts.py 再回来")

print()
print("=== day12.py 全部跑完 ===")
