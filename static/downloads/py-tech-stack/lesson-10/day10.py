# -*- coding: utf-8 -*-
# ============================================================
# 第 10 课 配套代码：JSON —— 把"整箱行李"原封不动存进文件
# 运行方法：在命令行里输入  python day10.py
# ============================================================

# import 是"进货"：把 Python 自带的一个工具箱搬进来用。
# json 这个工具箱里装着 dump / load / dumps / loads 四把工具。
# 注意：json 是 Python 自带的（标准库），不用 pip 安装，直接 import 就能用。
import json

print("=" * 50)
print("第 1 部分：先看看 JSON 到底长什么样")
print("=" * 50)

# 这是一个普通的 Python 字典：一个人 + 他的一项爱好（列表）
# 注意这里面有四种不同的东西：文字、数字、布尔值(True)、列表
person = {
    "姓名": "张伟",          # 文字（字符串）
    "年龄": 32,              # 整数
    "会员": True,            # 布尔值
    "余额": 88.5,            # 小数
    "爱好": ["钓鱼", "下棋"], # 列表
}

# json.dumps() 的 dumps 读作 "dump-s"，末尾的 s = string（字符串）。
# 作用：把内存里的字典，"翻译"成一串字符（这串字符的格式就是 JSON）。
# 参数 ensure_ascii=False：不加这句，中文会变成 \u5f20\u4f1f 这种鬼画符。
# 参数 indent=2：让输出带缩进（每层空 2 格），人能看懂；不加就挤成一行。
text = json.dumps(person, ensure_ascii=False, indent=2)

print("【翻译成的 JSON 文字】")
print(text)
print()

# type() 是"查户口"函数，告诉你这个东西到底是什么类型
print("这串文字的类型是：", type(text))

print()
print("=" * 50)
print("第 2 部分：再翻译回来（字符串 → 字典）")
print("=" * 50)

# json.loads() 的 loads 读作 "load-s"，s 同样是 string。
# 作用：把一串符合 JSON 格式的文字，翻译回 Python 的字典/列表。
# 这一对 dumps / loads 是"打包"和"拆包"，一去一回。
back = json.loads(text)

print("翻译回来的类型是：", type(back))
print("取出姓名：", back["姓名"])          # 用中括号按键取值，跟第 5 课的字典一模一样
print("取出年龄：", back["年龄"])
print("取出年龄 + 8：", back["年龄"] + 8)   # 关键！它还是数字，能直接做加法

print()
print("=" * 50)
print("第 3 部分：真正存进硬盘（dump / load，没有 s）")
print("=" * 50)

# json.dump(对象, 文件) —— 注意没有 s，它直接跟"文件"打交道，不是跟字符串。
# 所以这里不需要 open().write()，dump 自己会写。
# 但"开门关门"还是得我们自己来，所以用 with open(...) as f 最省心。
with open("person.json", "w", encoding="utf-8") as f:
    # 第一个参数：要存的 Python 对象（字典、列表都行）
    # 第二个参数：往哪个文件里写（f 就是那个文件）
    # ensure_ascii=False：中文原样写，别转成 \uXXXX
    # indent=2：每层缩进 2 格，方便你用记事本打开看
    json.dump(person, f, ensure_ascii=False, indent=2)

print("已写入 person.json，去文件夹里双击打开看看，中文是能直接看懂的。")
print()

# json.load(文件) —— 没有 s，直接从文件读到 Python 对象。
# 一行就把"开门、读全部、拆包、关门"全干完了，比第 9 课的 readlines + split 省事得多。
with open("person.json", "r", encoding="utf-8") as f:
    loaded = json.load(f)

print("从文件读回来：", loaded)
print("读回来还是字典吗？", type(loaded))
print("读回来的爱好列表：", loaded["爱好"])
print("第二个爱好是：", loaded["爱好"][1])   # 列表按编号取，编号从 0 开始，所以 1 是第二个

print()
print("=" * 50)
print("第 4 部分：实战——记账本（JSON 版）")
print("=" * 50)

# 这是一个"列表套字典"：列表管"有几笔"，字典管"这一笔有什么"。
# 第 9 课用纯文本存这种结构要自己拼 split("|")，字段一多就乱；JSON 一行搞定。
bills = [
    {"项目": "早餐", "金额": 12.5},
    {"项目": "午餐", "金额": 28.0},
    {"项目": "打车", "金额": 35.5},
]


def save_bills(data, filename="账单.json"):
    """把账单列表整个存进文件。data 是外面递进来的列表。"""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_bills(filename="账单.json"):
    """把账单从文件读回成列表。
    注意：文件不存在时 open 会报 FileNotFoundError，所以先问一句在不在。
    """
    # os.path.exists 需要 import os，这里为了少引入一个库，用 try 兜底
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        # 文件不存在（第一次运行就是这样），返回一个空列表，程序照样能跑
        return []


def add_bill(name, money, filename="账单.json"):
    """记一笔账：先读出来，追加一条，再整体写回去。"""
    data = load_bills(filename)          # 第一步：把老账本读进内存
    data.append({"项目": name, "金额": money})  # 第二步：在内存里追加一笔
    save_bills(data, filename)           # 第三步：整个写回硬盘
    return len(data)                     # 返回"现在一共几笔"，方便外面打印


def report(filename="账单.json"):
    """出一张对账单：笔数、总额、平均。"""
    data = load_bills(filename)
    if len(data) == 0:                   # 空账本要先挡住，否则下面除以 0 会报错
        print("账本是空的。")
        return

    total = 0                            # 累加器，从 0 开始
    for bill in data:                    # 一笔一笔看
        total = total + bill["金额"]      # 把这一笔的金额加到总额上
    average = round(total / len(data), 2) # 平均 = 总额 ÷ 笔数；round 保留 2 位小数

    print("共", len(data), "笔，合计", total, "元，平均", average, "元")
    for bill in data:                    # 再逐笔列一遍，让你看到明细
        print("  -", bill["项目"], bill["金额"], "元")


print("第一次运行，账本还不存在：", load_bills())
print("记第 1 笔，现在共", add_bill("早餐", 12.5), "笔")
print("记第 2 笔，现在共", add_bill("午餐", 28.0), "笔")
print("记第 3 笔，现在共", add_bill("打车", 35.5), "笔")
report()

print()
print("关键对比：第 9 课从纯文本读出来是文字，要 float() 才能算；")
print("JSON 读出来直接就是数字，拿来就能加：")
first_money = load_bills()[0]["金额"]
print("  第一笔金额 =", first_money, "，类型是", type(first_money))

print()
print("=" * 50)
print("第 5 部分：四个必踩的坑（现场演示，别怕报错）")
print("=" * 50)

# 坑 1：空文件不是合法 JSON。
# 第 9 课的空文件读出来是空字符串 ""，但 JSON 说"空的不算数"，会抛 JSONDecodeError。
with open("空文件.json", "w", encoding="utf-8") as f:
    pass                                  # pass 的意思是"什么都不做"，用来占位
try:
    with open("空文件.json", "r", encoding="utf-8") as f:
        json.load(f)
except json.JSONDecodeError as e:
    print("坑1 空文件：", type(e).__name__, "->", e)

# 坑 2：JSON 只认双引号，单引号是非法的。
# 在 Python 里 {'a': 1} 完全合法，但写进 JSON 就错了，因为 JSON 的规矩是"必须双引号"。
try:
    json.loads("{'姓名': '张伟'}")
except json.JSONDecodeError as e:
    print("坑2 单引号：", type(e).__name__, "->", e)

# 坑 3：True / False / None 在 JSON 里必须写成小写的 true / false / null。
# 这是两套语言的写法差异，跟"中文的'是'和英文的 yes"一个道理。
print("坑3 大小写：json.dumps(True) =", json.dumps(True), "，json.dumps(None) =", json.dumps(None))

# 坑 4：字典的键会被强制变成"文字"。
# Python 允许 {1: "一"}（数字做键），但 JSON 的规矩是"键必须是字符串"，
# 所以存进去时 1 变成 "1"，读回来键就成文字了 —— 再用 [1] 取就取不到。
weird = {1: "一", 2: "二"}
saved = json.dumps(weird, ensure_ascii=False)
print("坑4 数字键：存成", saved, "，读回来是", json.loads(saved))
print("        用 [1] 取会怎样？")
try:
    print(json.loads(saved)[1])
except KeyError as e:
    print("        KeyError：", e, "（键已经变成文字 \"1\" 了）")

# 坑 5：不是所有东西都能变成 JSON。函数、集合(set)、日期对象都不行。
try:
    json.dumps({"动作": print})
except TypeError as e:
    print("坑5 存不了函数：", type(e).__name__, "->", e)

print()
print("=" * 50)
print("第 6 部分：中文被转义的现场（为什么必须 ensure_ascii=False）")
print("=" * 50)
# 默认情况下 ensure_ascii=True，意思是"只用英文字符"，中文会被拆成 \uXXXX 编码。
# \u 后面 4 位十六进制数，是"这个汉字在 Unicode 字库里的门牌号"。
print("不加参数：", json.dumps({"姓名": "张伟"}))
print("加了参数：", json.dumps({"姓名": "张伟"}, ensure_ascii=False))
print("这两个是同一份数据，只是'写不写门牌号'的区别。")

print()
print("=" * 50)
print("全部演示结束。去看一眼 person.json 和 账单.json 吧。")
print("=" * 50)
