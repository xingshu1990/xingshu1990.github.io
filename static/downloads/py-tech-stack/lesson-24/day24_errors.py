# -*- coding: utf-8 -*-
"""
day24_errors.py —— 第九层：六个会咬人的坑（报错排查）

这一节的代码故意写错，然后看它怎么坏、坏在哪一行、怎么改回来。
每个坑都配「症状 / 原因 / 修法」三行，方便你以后照着查。

运行：python day24_errors.py
"""
import math

import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)
TOKS = A.tokens_of("包装结实，苹果一个没压坏，放心", space)


def line(ch="=", n=76):
    print(ch * n)


def title(n, t):
    line()
    print("坑 %d：%s" % (n, t))
    line()
    print()


# ---------------- 坑 1 ----------------
title(1, "softmax 忘了除以总和 —— 不报错，但权重加起来不是 1")
try:
    ex = [math.exp(A.score(space[w], q)) for w in TOKS]
    print("  错误写法：只取指数，不除总和")
    print("  权重：%s" % ["%.4f" % x for x in ex])
    print("  加起来 = %.4f  ← 应该是 1.0" % sum(ex))
    print("  后果：句向量被放大 2.75 倍。跟类别中心算余弦时，长度不影响余弦，")
    print("        所以**这个错误在余弦下看不出来**，一换成点积或距离就全错。")
    print()
    print("  正确写法：先减最大值，再除总和")
    print("  权重：%s，合计 %.4f" % (["%.4f" % x for x in A.softmax([A.score(space[w], q) for w in TOKS])],
                                sum(A.softmax([A.score(space[w], q) for w in TOKS]))))
except Exception as e:
    print("  意外报错：%r" % e)
print()
print("  症状：不报错，权重和 ≠ 1。")
print("  原因：只做了「取指数」，漏了「归一化」这一步。")
print("  修法：用现成的 softmax()，或自己写时检查 sum(weights) ≈ 1.0。")
print()

# ---------------- 坑 2 ----------------
title(2, "不减去最大值 —— OverflowError: math range error")
try:
    big = [800.0, 801.0, 799.0]
    naive = [math.exp(x) for x in big]
    print("  %s" % naive)
except OverflowError as e:
    print("  输入 %s → 第一个数就崩：OverflowError: %s" % ([800.0, 801.0, 799.0], e))
print()
print("  症状：OverflowError: math range error")
print("  原因：e^800 超出浮点数上限（约 1.8e308），Python 的 float 装不下。")
print("  修法：先减最大值（平移不变，结果不变）：")
print("        %s" % ["%.4f" % x for x in A.softmax([800.0, 801.0, 799.0])])
print()

# ---------------- 坑 3 ----------------
title(3, "温度传 0 —— ZeroDivisionError: float division by zero")
try:
    A.softmax([1.0, 2.0], 0)
except ZeroDivisionError as e:
    print("  softmax([1,2], 0) → ZeroDivisionError: %s" % e)
print()
print("  症状：ZeroDivisionError")
print("  原因：(s - m) / temp，temp = 0 时直接除零。")
print("  修法：给温度加下限，比如 max(temp, 1e-6)；或干脆不接受 0。")
print("        softmax([1,2], 1e-6) = %s" % ["%.4f" % x for x in A.softmax([1.0, 2.0], 1e-6)])
print("        注意：温度趋近 0 时权重趋近 one-hot（0.0000 / 1.0000），")
print("        这不是「更准」，是「只剩一个词」，信息丢了。")
print()

# ---------------- 坑 4 ----------------
title(4, "空句 —— 三种崩法，一种静默")
print("  A. 一个词都没认出来，还去 max()：")
try:
    max([])
except ValueError as e:
    print("     max([]) → ValueError: %s" % e)
print()
print("  B. 直接算平均：")
try:
    A.mean_vec([])
    print("     A.mean_vec([]) → 返回 None（不报错）")
except Exception as e:
    print("     A.mean_vec([]) → %r" % e)
print("     然后把这个 None 塞进 sum()：")
try:
    sum([None])
except TypeError as e:
    print("     sum([None]) → TypeError: %s" % e)
print()
print("  C. 我们的 pool() 直接返回 None，调用方必须判空：")
v = A.pool([], space, q, 1.0, "attn")
print("     pool([], ...) = %r" % v)
print()
print("  症状：ValueError / TypeError，或者「静默返回 None」。")
print("  原因：分词后可能一个词都不剩（全是停用词、或全在词表外）。")
print("  修法：调用前 if not toks: 先处理；评估时 None 就按「先验」猜一个。")
print("        本课 evaluate() 里就是 v is None → 直接判「好评」（多数类）。")
print()

# ---------------- 坑 5 ----------------
title(5, "q 忘了传 —— TypeError: unsupported operand type(s)")
try:
    A.pool(TOKS, space, None, 1.0, "attn")
except TypeError as e:
    print("  pool(toks, space, None, 1.0, 'attn') → TypeError: %s" % e)
print()
print("  症状：TypeError，报在 zip(v, q) 那一行。")
print("  原因：q 是 None，None 不能跟 float 相乘。")
print("  修法：① 用 mode='mean' 时 q 可以为 None；")
print("        ② 用 mode='attn' 时必须传 q，且在函数开头就检查：")
print("           if mode == 'attn' and q is None: raise ValueError('attn 需要 q')")
print()

# ---------------- 坑 6 ----------------
title(6, "维度不一致 —— zip 静默截断，不报错")
a = [1.0, 2.0, 3.0]
b = [1.0, 1.0]
print("  zip([1,2,3], [1,1]) 长度只有 %d，第三个数被静默丢掉" % len(list(zip(a, b))))
print("  点积算出来 %.4f，看起来完全正常，其实是错的" % A.dot(a, b))
print()
print("  症状：不报错，结果偏小。")
print("  原因：zip 按最短的那个截断，长度不匹配时不会提醒你。")
print("  修法：算点积前断言长度：assert len(a) == len(b), (len(a), len(b))")
try:
    assert len(a) == len(b), (len(a), len(b))
except AssertionError as e:
    print("        加断言后：AssertionError: %s" % (e,))
print()

line()
print("六个坑的共同点")
line()
print()
print("  只有坑 2、3、4、5 会**报错**，坑 1 和坑 6 是**静默的**。")
print("  静默的错最贵：程序照跑、结果照出、数字是错的，可能几个月后才发现。")
print()
print("  所以写完注意力代码，固定跑三个体检：")
print("    ① sum(weights) 是否 ≈ 1.0")
print("    ② 向量维度是否都等于 DIM")
print("    ③ 空句 / 词表外 / q 为 None 是否都有兜底")
print("  这三条一过，剩下的错基本都是「模型不够好」，不是「代码有 bug」。")
