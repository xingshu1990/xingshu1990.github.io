# -*- coding: utf-8 -*-
"""
第 9 课 附赠演示：中文乱码是怎么来的

同一段中文，用不同的"字体表"（编码）读写，就会出错或变乱码。
这个文件故意让它报错，就是为了让你亲眼看见那个报错长什么样。

运行：python day09_encoding.py
"""

print("第 1 步：用 gbk 写一个文件（gbk 是 Windows 中文版的老默认编码）")
with open("编码演示_gbk.txt", "w", encoding="gbk") as f:
    f.write("今天天气不错\n")
print("  写好了。")

print()
print("第 2 步：用 gbk 读回来 —— 正常，因为写和读用的是同一套字体表")
with open("编码演示_gbk.txt", "r", encoding="gbk") as f:
    print("  读到：", f.read().strip())

print()
print("第 3 步：换成 utf-8 去读同一个文件 —— 电脑读不懂，报错")
with open("编码演示_gbk.txt", "r", encoding="utf-8") as f:
    print("  读到：", f.read().strip())

print()
print("（如果上面出现了 UnicodeDecodeError，那正是我们想让你看到的）")
