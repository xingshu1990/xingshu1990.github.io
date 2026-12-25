# -*- coding: utf-8 -*-
"""
第 6 课 · 字典进阶：数数、排序、套娃
场景一：统计一段留言里每个词出现了几次（词频统计）
场景二：班级成绩单（字典里装字典）+ 通讯录雏形（列表里装字典）
运行：python day06.py
"""

print("=" * 46)
print("场景一：一段留言的高频词统计")
print("=" * 46)

# ---------- 1) 准备一段"已经切好词"的文字 ----------
# split() 会把一句话按空格切成一个列表（第 2 课的列表）
# 中文分词后面 Python 实战再讲，今天先用空格隔开，专心练字典
text = "快递 快递 到了 快递 驿站 驿站 取件 取件 取件 谢谢"
words = text.split()
print("切出来的词：", words)
print("一共", len(words), "个词")

# ---------- 2) 核心套路：用字典当"计分板" ----------
# counter 一开始是空字典 {}，还没开始数
counter = {}

for word in words:
    # counter.get(word, 0) 的意思是：这个词以前数过吗？
    #   数过 → 拿到之前的次数
    #   没数过 → 拿到 0（这是 get 的第二个参数，兜底值）
    # 然后 +1，再存回同一个词下面
    counter[word] = counter.get(word, 0) + 1

print("\n【1】数完的结果（字典原样）：", counter)

# ---------- 3) 按"次数"从多到少排序 ----------
# sorted() 是 Python 自带的排序函数，我们没学过也能直接用
# counter.items() 给出一对一对的 (词, 次数)
# key=lambda pair: pair[1] 的意思是：排序时看每一对的第 2 个东西（次数）
#   （pair[0] 是词，pair[1] 是次数；编号还是从 0 开始）
# reverse=True 的意思是：倒过来排，大的在前
ranked = sorted(counter.items(), key=lambda pair: pair[1], reverse=True)

print("\n【2】高频词排行榜：")
# enumerate(..., start=1) 会一边给东西一边给序号，序号从 1 开始
for rank, pair in enumerate(ranked, start=1):
    word = pair[0]     # 词
    times = pair[1]    # 次数
    print("  第", rank, "名：", word, "出现了", times, "次")

# ---------- 4) 只取前 3 名：切片 ranked[:3] ----------
print("\n【3】只看前 3 名：")
for word, times in ranked[:3]:   # [:3] = 从头开始，要 3 个
    print("  ", word, "→", times, "次")

# ---------- 5) 字典里装字典（套娃） ----------
print("\n" + "=" * 46)
print("场景二：班级成绩单")
print("=" * 46)

# 外层字典：键是学生名字，值是"另一本小字典"（三科成绩）
scores = {
    "张伟": {"语文": 88, "数学": 95, "英语": 72},
    "李娜": {"语文": 92, "数学": 78, "英语": 90},
    "王强": {"语文": 65, "数学": 88, "英语": 81},
}

# 取法：一层一层往里走，两个中括号
print("张伟的数学成绩：", scores["张伟"]["数学"])

# 遍历外层，再遍历内层
print("\n【4】每人总分与平均分：")
for name, subjects in scores.items():      # name 是人名，subjects 是那本小字典
    total = sum(subjects.values())         # sum() = 把一串数字加起来
    average = total / len(subjects)        # 第 2 课学过：总数 / 个数
    print("  ", name, "总分", total, "平均", round(average, 2))

# ---------- 6) 给套娃字典新增一门课 ----------
scores["张伟"]["物理"] = 91
print("\n【5】给张伟加了一门物理 91，他的总分变成：", sum(scores["张伟"].values()))

# ---------- 7) 列表里装字典：通讯录的雏形 ----------
print("\n" + "=" * 46)
print("场景三：列表里装字典（下一课的项目雏形）")
print("=" * 46)

contacts = [
    {"姓名": "张伟", "电话": "13800001111", "备注": "同事"},
    {"姓名": "李娜", "电话": "13900002222", "备注": "客户"},
]

print("【6】通讯录里共有", len(contacts), "个人")
for person in contacts:                    # 列表里一个一个拿出来，每个都是字典
    print("  ", person["姓名"], "｜", person["电话"], "｜", person["备注"])

# ---------- 8) 按名字找人：逐个看，名字对上就留下 ----------
target = "李娜"
print("\n【7】查找「", target, "」：")
found = False                              # 先假设没找到（第 4 课的状态开关）
for person in contacts:
    if person["姓名"] == target:           # 逐个比对
        print("   找到啦：", person["电话"])
        found = True                       # 找到了就翻牌
if not found:
    print("   通讯录里没有这个人")

# ---------- 9) 两个字典合并：update() ----------
extra = {"微信": "zw_2026", "邮箱": "zw@example.com"}
contacts[0].update(extra)                  # 把 extra 里的键值对并进第一个人的字典
print("\n【8】合并后张伟的资料：", contacts[0])

print("\n" + "=" * 46)
print("今日小结：字典能数数、能排序、能套娃")
print("=" * 46)
