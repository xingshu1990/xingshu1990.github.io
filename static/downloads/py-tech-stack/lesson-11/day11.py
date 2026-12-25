# -*- coding: utf-8 -*-
"""
第 11 课 配套代码：字符串处理（文本清洗）
------------------------------------------------
运行方法（在 code 文件夹里打开命令行）：
    python day11.py

本文件一共 8 个部分，建议一段一段看、一段一段跑。
"""

# ============================================================
# 第 1 部分：字符串就是一串珠子（索引 / 切片 / len / in）
# ============================================================
print("=" * 62)
print("第 1 部分：字符串就是一串珠子")
print("=" * 62)

# 定义一个字符串变量。字符串就是"一串字符按顺序串起来的项链"
word = "Python"

# 打印原字符串，让你看清楚待会儿从哪儿切
print("原字符串：", word)

# 方括号里写数字 = 按编号取一个字符。编号从 0 开始数（和第 2 课列表一模一样）
print("第 0 个字符 word[0]：", word[0])        # 取出 P
print("第 1 个字符 word[1]：", word[1])        # 取出 y

# 负数编号 = 从右边往左数。-1 就是最后一个（这个超好用，不用管长度）
print("最后一个 word[-1]：", word[-1])        # 取出 n
print("倒数第二个 word[-2]：", word[-2])      # 取出 o

# len() 数一数这串珠子有几个。中文也算 1 个（不是 2 个字节）
print("长度 len(word)：", len(word))          # 6

# 切片：中括号里写 起点:终点。含起点、不含终点（和第 6 课列表切片同一套规矩）
print("前 3 个 word[0:3]：", word[0:3])       # Pyt（取 0、1、2，不取 3）
print("前 3 个 word[:3]：", word[:3])          # 起点不写 = 从头开始，结果一样
print("第 2 个到末尾 word[2:]：", word[2:])     # 终点不写 = 一直取到末尾
print("中间一段 word[1:4]：", word[1:4])       # yth

# in：问一句"这里面有没有这段文字"。答案是 True 或 False
print("有没有 'th'？", "th" in word)          # True
print("有没有 'TH'？", "TH" in word)          # False！大小写不同就是两回事

# 这是本课第一个要记住的点：电脑眼里 "Python" 和 "python" 是两个不同的东西
print("'Python' == 'python' 吗？", "Python" == "python")   # False


# ============================================================
# 第 2 部分：摘 —— strip() 去掉两头的脏东西
# ============================================================
print()
print("=" * 62)
print("第 2 部分：摘 —— strip() 去两头")
print("=" * 62)

# 模拟用户输入：前后各带了 3 个空格。这种人眼几乎看不出来
dirty = "   张伟   "

# 关键技巧：打印时用方括号把内容框起来，空格才"现形"
print("原始内容：[" + dirty + "]")
print("原始长度：", len(dirty))       # 8 个字符 = 3 个空格 + 2 个汉字 + 3 个空格

# strip()：把两头的空格（以及换行、Tab）全部摘掉，中间的一个都不动
clean = dirty.strip()
print("strip 之后：[" + clean + "]")
print("strip 之后长度：", len(clean))

# lstrip 只摘左边（l = left），rstrip 只摘右边（r = right）
print("只摘左边 lstrip：[" + dirty.lstrip() + "]")
print("只摘右边 rstrip：[" + dirty.rstrip() + "]")

# strip 还能指定"要摘掉哪些字符"，注意：它会把两头这些字符反复摘干净
mess = "。。。今天天气很好！！！"
print("原始：[" + mess + "]")
print("strip('。！') 之后：[" + mess.strip("。！") + "]")

# 重要：strip 只认"两头"，中间的绝对不碰
middle = "今天   天气   很好"
print("中间的空格 strip 管不管：[" + middle.strip() + "]")   # 原样不动，空格还在

# 这就是为什么第 7 课说"凡是 input 后面都跟 strip"——用户手一抖就多打个空格


# ============================================================
# 第 3 部分：洗 —— replace() 换掉不要的东西
# ============================================================
print()
print("=" * 62)
print("第 3 部分：洗 —— replace() 替换")
print("=" * 62)

# replace(旧的, 新的)：把字符串里所有的"旧的"换成"新的"
sentence = "我 我 今天 今天 加班"
print("原句：", sentence)
print("把'今天'换成'休息'：", sentence.replace("今天", "休息"))
print("把空格全删掉：", sentence.replace(" ", ""))       # 新的写成空字符串 = 删除
print("把'今天'直接删掉：", sentence.replace("今天", ""))

# 第三个参数控制"只换前几个"。不给就全换
print("只换第 1 个'今天'：", sentence.replace("今天", "休息", 1))

# 实战味道：把中文标点换成空格，句子就被"打散"了
punct_demo = "快递，到了。请取件！"
print("原句：", punct_demo)
step1 = punct_demo.replace("，", " ")     # 中文逗号换空格
step2 = step1.replace("。", " ")          # 中文句号换空格
step3 = step2.replace("！", " ")          # 中文感叹号换空格
print("三步换完：[" + step3 + "]")
print("现在按空格切开：", step3.split())   # split() 不传参数会自动忽略多余空格


# ============================================================
# 第 4 部分：切与摆盘 —— split() 与 join()
# ============================================================
print()
print("=" * 62)
print("第 4 部分：切 split() 与 拼 join()")
print("=" * 62)

# split(分隔符)：拿刀沿着分隔符切，切完交给你一个【列表】
line = "张伟|13800001111|楼下修车"
parts = line.split("|")
print("原行：", line)
print("split('|') 结果：", parts)
print("结果是什么类型：", type(parts))       # <class 'list'>，列表！可以用 parts[0] 取

# 神奇之处：split() 括号里什么都不写 = 按"任意空白"切，并且自动把多余空格吃掉
spaced = "  今天   天气     很好  "
print("原串：[" + spaced + "]")
print("split() 结果：", spaced.split())      # ['今天', '天气', '很好']，空格全没了

# 这一步极其重要：它等于"去空格 + 切词"一步到位，后面做词频统计全靠它
print("切完有几个词：", len(spaced.split()))

# join(列表)：split 的反方向——把列表里的东西用某个符号粘成一整串
date_parts = ["2026", "12", "08"]
print("列表：", date_parts)
print("用 '-' 粘起来：", "-".join(date_parts))
print("用 '' 粘起来：", "".join(date_parts))     # 空字符串 = 什么都不加，直接贴

# 坑：join 只能粘"文字"，列表里有数字就报 TypeError
mixed = ["第11课", 11]
print("准备粘一个带数字的列表……")
try:
    print("|".join(mixed))
except TypeError as e:
    print("报错了：", e)     # sequence item 1: expected str instance, int found


# ============================================================
# 第 5 部分：统一着装 —— lower() / upper()
# ============================================================
print()
print("=" * 62)
print("第 5 部分：统一大小写 lower() / upper()")
print("=" * 62)

mail = "  ZhangWei@139.COM  "
print("用户输入的邮箱：[" + mail + "]")

# 第 1 步摘掉空格，第 2 步统一成小写 —— 邮箱"实际"不分大小写，但电脑分
mail_clean = mail.strip().lower()      # 链式写法：先 strip 再 lower，一行干两件事
print("清洗之后：[" + mail_clean + "]")

# 为什么必须统一：不统一的话，同一个人会被存成两份
print("'A@139.com' == 'a@139.com' 吗？", "A@139.com" == "a@139.com")     # False
print("统一小写后相等吗？", "A@139.com".lower() == "a@139.com".lower())  # True

print("转大写 upper()：", "abc".upper())
print("首字母大写 capitalize()：", "zhang wei".capitalize())   # 只有第一个字母大写
print("每个词首字母大写 title()：", "zhang wei".title())


# ============================================================
# 第 6 部分：看开头看结尾 —— startswith() / endswith()
# ============================================================
print()
print("=" * 62)
print("第 6 部分：startswith() / endswith()")
print("=" * 62)

files = ["报表2026.xlsx", "照片.jpg", "账单.csv", "备份.zip", "备注.txt"]
print("文件夹里的一堆文件：")
for f in files:
    # endswith(".xlsx")：问一句"这个文件名是不是以 .xlsx 结尾"
    if f.endswith(".xlsx") or f.endswith(".csv"):
        print("   ", f, "→ 表格文件，我要处理")
    else:
        print("   ", f, "→ 跳过")

# startswith：看开头。常用于判断手机号段、网址协议
phones = ["13800001111", "13900003333", "17700005555"]
for p in phones:
    if p.startswith("13"):
        print(p, "→ 是老号段（13 开头）")
    else:
        print(p, "→ 不是 13 开头")


# ============================================================
# 第 7 部分：把七个动作串成一个函数 —— clean_text()
# ============================================================
print()
print("=" * 62)
print("第 7 部分：clean_text() 七步洗菜法")
print("=" * 62)


def clean_text(text):
    """把一段脏文本洗干净，返回干净的文字。七步，一步都不能少。"""
    # 第 0 步：防御——万一是 None（从 JSON 里读出来可能是空），先换成空字符串
    if text is None:
        return ""

    # 第 1 步：摘——去掉两头的空格、换行、Tab
    text = text.strip()

    # 第 2 步：洗——把中文标点全换成空格（不能直接删，删了会把两个词粘成一个）
    for p in ["，", "。", "！", "？", "、", "；", "：", "（", "）", "“", "”", "…"]:
        text = text.replace(p, " ")

    # 第 3 步：洗——英文标点同样换成空格
    for p in [",", ".", "!", "?", ";", ":", "(", ")", "\"", "'", "-"]:
        text = text.replace(p, " ")

    # 第 4 步：洗——把换行、Tab、全角空格也换成普通空格（不然 split 切不开）
    text = text.replace("\n", " ").replace("\t", " ").replace("\u3000", " ")

    # 第 5 步：统一着装——全部转小写（英文单词才需要，中文不受影响）
    text = text.lower()

    # 第 6 步：收尾——把连续多个空格压成一个（split 再 join 是标准做法）
    text = " ".join(text.split())

    # 第 7 步：把洗好的结果交回去
    return text


# 拿一段"从微信里复制出来的"脏文本试试
raw = """
　　快递   快递！！到了吗？？
  驿站 驿站 驿站 。。。
  取件码 是 8848 ，  谢谢 ！！！
"""

print("--- 清洗前（注意看那些看不见的空格和换行）---")
print("[" + raw + "]")
print("清洗前长度：", len(raw))

washed = clean_text(raw)
print("--- 清洗后 ---")
print("[" + washed + "]")
print("清洗后长度：", len(washed))

# 洗完之后 split 就特别好用：一句 " " 就切出干净的词表
words = washed.split(" ")
print("切出来的词：", words)


# ============================================================
# 第 8 部分：实战 —— 脏留言洗成高频词排行榜（存进 JSON）
# ============================================================
print()
print("=" * 62)
print("第 8 部分：实战 —— 高频词排行榜")
print("=" * 62)

import json   # 第 10 课的老朋友，用来把结果存成文件

# 停用词：这些词到处都是、但没有信息量，统计前先扔掉
# （这就是 NLP 里"停用词表 stopwords"的雏形，下阶段会正式学）
stopwords = ["的", "了", "是", "吗", "呢", "啊", "在", "和", "就", "我", "你", "他"]

# 计数器：键 = 词，值 = 出现次数。这就是第 6 课那个"计分板"
counter = {}

for w in words:                 # 挨个看洗好的每个词
    if w == "":                 # 空字符串跳过（防止切出空壳）
        continue
    if w in stopwords:          # 是停用词就扔掉，不计数
        continue
    # 第 6 课黄金一行：问有没有 → 拿底数（没有就是 0）→ 加一 → 存回去
    counter[w] = counter.get(w, 0) + 1

print("计数结果（原始字典，顺序是乱的）：")
print(counter)

# 排序：按次数从大到小。key=lambda pair: pair[1] 就是"按每对的第 2 个（次数）排"
rank = sorted(counter.items(), key=lambda pair: pair[1], reverse=True)

print()
print("--- 高频词排行榜 TOP 3 ---")
for i, (w, c) in enumerate(rank[:3], start=1):    # enumerate 从 1 开始报序号
    print("第", i, "名：", w, "出现", c, "次")

# 存成 JSON，明天再打开也还在（第 10 课的知识点，这里直接复用）
result = {
    "原文长度": len(raw),
    "清洗后长度": len(washed),
    "总词数": len(words),
    "排行榜": rank,
}
with open("词频报告.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print()
print("已保存到 词频报告.json，用记事本打开看看长什么样")

print()
print("=" * 62)
print("全部跑完，恭喜你：文本清洗这一关过了")
print("=" * 62)
