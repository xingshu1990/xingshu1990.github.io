# -*- coding: utf-8 -*-
"""
day28_prompt.py —— 提示词模板实验：训练用什么模板，推理就得用什么模板

同一个训练好的模型（问答模型28.json），一个字都不改，
只把「喂给模型的前缀」换成 5 种写法：

  qa     <Q> 问题 <A>         ← 训练时用的标准模板
  no_Q   问题 <A>             ← 少了开头的 <Q>
  no_A   <Q> 问题             ← 少了答案开关 <A>
  swap   <A> 问题 <Q>         ← <Q> 和 <A> 写反
  rev    <Q> 问题倒序 <A>     ← 问题里的词倒着写

看两个数：训练集 44 条、留出集 10 条的整句命中率。
结论先写在这里：**模板不一致，训练集从 95.5% 直接掉到个位数/五成。**

运行：python day28_prompt.py   （读取 问答模型28.json，不重训）
"""
import os

import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=76):
    print(ch * n)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.load_params(CKPT)
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")

NAMES = [
    ("qa",   "标准：<Q> 问题 <A>", "训练时用的就是它"),
    ("no_Q", "少了 <Q>：问题 <A>", "开头没告诉模型「题目开始了」"),
    ("no_A", "少了 <A>：<Q> 问题", "没告诉模型「该开始答了」"),
    ("swap", "<Q> <A> 写反", "开关顺序颠倒"),
    ("rev",  "问题词倒序", "词序被打乱"),
]

line()
print("一、五种模板的整句命中率（同一个模型，只换喂法）")
line()
print()
print("  %-6s %-28s %-12s %-12s %s" % ("模板", "写法", "训练集 44", "留出集 10", "说明"))
print("  " + "-" * 82)
rows = {}
for key, desc, note in NAMES:
    r_tr = L.answer_all(tr_pairs, space, P, template=key)
    r_te = L.answer_all(te_pairs, space, P, template=key)
    ok_tr = sum(r["exact"] for r in r_tr)
    ok_te = sum(r["exact"] for r in r_te)
    rows[key] = (r_tr, r_te, ok_tr, ok_te)
    print("  %-6s %-28s %-12s %-12s %s"
          % (key, desc, "%d / 44 = %.1f%%" % (ok_tr, 100.0 * ok_tr / 44),
             "%d / 10 = %.0f%%" % (ok_te, 100.0 * ok_te / 10), note))
print()
print("  标准模板训练集 42/44，一换模板立刻掉到 5/44、4/44、22/44、26/44。")
print("  最惨的是 no_Q 和 no_A：模型根本不知道从哪开始答、该不该开始答。")
print()

line()
print("二、同一条问题，五种模板各答成什么")
line()
print()
q = te_pairs[0]["q"]          # 退钱 几天 到账
print("  问题：「%s」（标准答案：%s）" % (" ".join(q), " ".join(te_pairs[0]["a"])))
print()
for key, desc, _note in NAMES:
    r = rows[key][1][0]
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    print("    %-6s → %-36s %s" % (key, ans, "对" if r["exact"] else "错"))
print()
print("  为什么 rev（倒序）还能对 26/44？按问题长度拆开看（标准模板 vs 倒序）：")
print("  %-10s %-12s %-12s %s" % ("问题词数", "训练题数", "倒序答对", "答对率"))
print("  " + "-" * 52)
rev_tr = rows["rev"][0]
for nlen in (1, 2, 3, 4, 5):
    sub = [r for r in rev_tr if len(r["q"]) == nlen]
    if not sub:
        continue
    ok = sum(r["exact"] for r in sub)
    print("  %-10d %-12d %-12d %.1f%%" % (nlen, len(sub), ok, 100.0 * ok / len(sub)))
print()
print("  短问题（1～2 个词）倒序和正序差不多，所以还能对；")
print("  4～5 个词的问题，词序一乱，模型就把题看成了另一道题（4 词只对 4/14，5 词 0/2）。")
print("  结论：词序是模型理解问题的关键信息，模板里不要随意调换词的位置。")
print()

line()
print("三、模板错了，为什么模型「不报错、直接答错」？")
line()
print()
print("  模型只认识数字：它看到的输入是「前缀里每个词的 16 维向量」。")
print("  <Q> 和 <A> 也是两个普通的词，各有一串随机向量，")
print("  它们的位置是模型判断「这是问题段还是答案段」的唯一路标。")
print("  训练时 237 道题的前缀永远以 <A> 结尾、<Q> 开头；")
print("  推理时你把 <Q> 拿掉，等于把路标拆了 —— 模型不会报错，只会按最像的那条路瞎走。")
print()
print("  所以提示词模板不是「格式美观」，是模型输入的一部分：")
print("  训练和推理必须「逐字符一致」（空格、换行、标点、大小写都算）。")
print("  真实大模型也一样：微调时用什么模板，上线就得用什么模板。")
