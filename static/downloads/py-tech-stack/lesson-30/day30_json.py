# -*- coding: utf-8 -*-
"""
day30_json.py —— 第 30 课的「普通话补习班」：JSON 到底是什么

一句话：JSON 是「字典/列表」穿上一件**纯文字**的外衣，方便在程序之间传来传去。

    Python 里的字典           JSON 文字（一串字符）
    {"tool": "查价格", ...}  ←→  {"tool":"查价格","args":{"商品":"土豆"}}

    json.dumps(字典)  → 字符串   （dumps 的 s 读作「字符串」：dict → string）
    json.loads(字符串) → 字典     （loads 的 s 也是 string：string → dict）

三条最容易踩的坑（下面全部实跑给你看）：
    ① JSON 的字符串只能用**双引号** "，不能用单引号 '
    ② 最后一个元素后面**不能有逗号**（{"a":1,} 是错的）
    ③ json.dumps 默认把中文转成 \\uXXXX（加 ensure_ascii=False 才是人话）

运行：python day30_json.py
"""
import json

print("=" * 60)
print("① Python 字典 → JSON 字符串（dumps）")
print("=" * 60)
d = {"tool": "查价格", "args": {"商品": "土豆"}}
print("字典 d            ：", d)
print("type(d)           ：", type(d).__name__)
print("d['tool']         ：", d["tool"])
print("d['args']['商品'] ：", d["args"]["商品"])
print()

s_compact = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
print("紧凑版（无空格、中文不转义）：")
print("  ", s_compact)
print("type              ：", type(s_compact).__name__)
print("字符数            ：", len(s_compact))
print("UTF-8 字节数      ：", len(s_compact.encode("utf-8")))
print()

s_default = json.dumps(d, ensure_ascii=False)
print("默认版（逗号冒号后面带空格）：")
print("  ", s_default)
print("字符数            ：", len(s_default), "（比紧凑版多 %d 个空格）" % (len(s_default) - len(s_compact)))
print()

s_ascii = json.dumps(d)          # 默认 ensure_ascii=True
print("不写 ensure_ascii=False（中文变成 \\uXXXX）：")
print("  ", s_ascii)
print("字符数            ：", len(s_ascii), "（从 %d 涨到 %d，涨了 %.1f 倍）"
      % (len(s_compact), len(s_ascii), len(s_ascii) / len(s_compact)))
print("为什么在意？模型按 token 算钱 —— 这串东西会从 23 个 token 涨到 60 多个。")
print()

print("=" * 60)
print("② JSON 字符串 → Python 字典（loads）")
print("=" * 60)
back = json.loads(s_compact)
print("loads 之后        ：", back)
print("type              ：", type(back).__name__)
print("back == d         ：", back == d)
print("back['args']      ：", back["args"], "（又变成字典了）")
print()

print("loads 还能解析数字、布尔、null、列表：")
for text in ['123', '3.14', '"你好"', 'true', 'null', '[1, 2, 3]', '{"ok": true}']:
    v = json.loads(text)
    print("  %-12s → %-18r type=%s" % (text, v, type(v).__name__))
print("注意：json.loads('123') 返回的是整数，不是字典 —— 后面直接 .get() 会炸。")
print()

print("=" * 60)
print("③ str(字典) 不是 JSON！（最常见的偷懒写法）")
print("=" * 60)
py_text = str(d)
print("str(d)            ：", py_text)
print("json.dumps(d)     ：", s_default)
try:
    json.loads(py_text)
    print("json.loads(str(d))：居然成功了？")
except json.JSONDecodeError as e:
    print("json.loads(str(d)) 报错：%s" % e.msg)
print("原因：str() 用单引号，JSON 只认双引号；str() 还会写出 True/None，JSON 要 true/null。")
print("对比：")
for text in [str({"ok": True, "v": None}), json.dumps({"ok": True, "v": None})]:
    print("  ", text)
print()

print("=" * 60)
print("④ 五种坏 JSON：报错长什么样")
print("=" * 60)
bad_cases = [
    ("① 单引号", "{'tool':'查价格'}"),
    ("② 尾逗号", '{"tool":"查价格",}'),
    ("③ 少右括号", '{"tool":"查价格"'),
    ("④ 少引号", '{"tool":"查价格}'),
    ("⑤ 键没加引号", '{tool:"查价格"}'),
]
for label, text in bad_cases:
    try:
        json.loads(text)
        print("  %-10s → 居然没报错" % label)
    except json.JSONDecodeError as e:
        print("  %-10s → JSONDecodeError: %s（第 %d 行第 %d 列）"
              % (label, e.msg, e.lineno, e.colno))
print()

print("=" * 60)
print("⑤ 合法 JSON 的 6 种值")
print("=" * 60)
print("  JSON 对象 {}   → Python dict     {\"a\": 1}")
print("  JSON 数组 []   → Python list     [1, 2, 3]")
print("  JSON 字符串 \"\" → Python str      \"你好\"")
print("  JSON 数字       → Python int/float  123 / 3.14")
print("  JSON true/false → Python True/False")
print("  JSON null       → Python None")
print()
print("本课的办事单只用了其中 3 样：对象 {}、字符串 \"\"、嵌套对象。")
print("最外层是对象，里面两个键 tool / args；args 的值又是一个对象（键=参数名，值=参数值）。")
print()
print("一张办事单的解剖图：")
print("  {")
print('    "tool": "查价格",        ← 工具名（4 选 1）')
print('    "args": {                ← 参数包（一个对象）')
print('      "商品": "土豆"          ← 参数名: 参数值（键由工具决定）')
print("    }")
print("  }")
