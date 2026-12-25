# -*- coding: utf-8 -*-
"""
day25_errors.py —— 六个真会遇到的坑（每个都现场跑一遍，看真实报错）

这一节不写新功能，专门制造错误。
学编程最快的两条路：① 把别人的代码跑通；② 把自己的代码跑崩，然后看懂报错。

本课的坑有一个共同点：**大多不报错，只是悄悄算错。**
那种才最要命 —— 程序跑完了，结果不对，你还不知道从哪查。

运行：python day25_errors.py
"""
import math
import traceback

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
P = T.make_params()


def line(ch="=", n=78):
    print(ch * n)


def demo(title, cause, fix, fn):
    print()
    line("-")
    print("【%s】" % title)
    print("  为什么会撞上：%s" % cause)
    print("  代码：")
    try:
        fn()
        print("  （没有报错 —— 这就是最危险的情况，见下方说明）")
    except Exception as e:
        print("  报错：%s: %s" % (type(e).__name__, e))
        tb = traceback.format_exc().strip().split("\n")
        print("  出错位置：%s" % tb[-3].strip())
    print("  怎么修：%s" % fix)


line()
print("一、矩阵乘向量：长度对不上")
line()
def dim_mismatch():
    x16 = [1.0] * 16
    x8 = [1.0] * 8
    y16 = T.matvec(P["W1"], x16)
    y8 = T.matvec(P["W1"], x8)
    print("    喂 16 维：输出 %d 个数，前 3 位 %s" % (len(y16), ["%+.4f" % v for v in y16[:3]]))
    print("    喂  8 维：输出 %d 个数，前 3 位 %s" % (len(y8), ["%+.4f" % v for v in y8[:3]]))
    print("    两组结果差得很远，但**没有任何报错**")


demo("维度不匹配（静默版）",
     "W1 是 64×16，本该吃 16 维。但 matvec 里写的是 range(len(x))，喂 8 维它就只乘前 8 列，"
     "剩下 8 列权重直接被忽略。",
     "乘法前先断言 len(x) == len(W[0])。真实库（numpy/torch）会直接报错，我们手写的不会。",
     dim_mismatch)

line()
print()
print("二、最阴的坑：用 zip 做向量加法，长度不同不报错")
line()
print()


def zip_trap():
    a = [1.0, 2.0, 3.0]
    b = [10.0, 20.0]
    print("    [1,2,3] + [10,20] 用 zip 加：%s" % [x + y for x, y in zip(a, b)])
    print("    长度从 3 变成 %d，第三个数凭空消失" % len([x + y for x, y in zip(a, b)]))


demo("zip 静默截断",
     "zip 只走到最短的那个为止。残差相加时两个向量长度不一致，就会悄悄丢维度。",
     "① 用 assert len(a) == len(b)；② 或者写成 [a[i] + b[i] for i in range(len(a))]，长度不对会直接 IndexError。",
     zip_trap)
print()
print("  为什么这条最危险：它不抛异常。程序继续跑，句向量少了一位，")
print("  后面所有余弦都在 15 维上算 —— 结果全错，但没有任何提示。")
print("  本课所有向量都是 16 维，靠的就是「同一个 dim 常量到处传」。")

line()
print()
print("三、位置编码表不够长")
line()
demo("座位越界",
     "pe_table(8) 只造了 8 个座位。句子有 10 个词，第 9 个词就找不到座位了。",
     "pe_table 的长度要按「这句话有几个词」现算：T.add_pe 内部就是 pe_table(len(vecs))。",
     lambda: [T.pe_table(8)[i] for i in range(10)])

line()
print()
print("四、归一化忘了加 eps")
line()
demo("除零",
     "一串数完全一样时标准差是 0，除以 0 当场崩。",
     "分母写 sqrt(方差 + 1e-5)。T.layernorm 里就是这个写法，所以它对 [2.0]*16 不会崩。",
     lambda: [x / 0.0 for x in [1.0, 2.0]])
print()
print("  对照：T.layernorm([2.0]*16) 的结果前 3 位 = %s（没崩，全 0）"
      % ["%.4f" % x for x in T.layernorm([2.0] * 16)][:3])

line()
print()
print("五、softmax 忘了减最大值")
line()
demo("指数溢出",
     "math.exp(800) 超出浮点数上限（约 1.8e308），直接 OverflowError。",
     "先减去最大值：exp(x - max) 最大就是 exp(0)=1，永远不会溢出，且结果不变。",
     lambda: [math.exp(x) for x in [800.0, 801.0]])
print()
print("  对照：T.softmax([800, 801, 802]) = %s（没崩，结果正常）"
      % ["%.4f" % x for x in A.softmax([800.0, 801.0, 802.0])])
print("  再对照：A.softmax([0, 1, 2]) = %s —— 一模一样，这就是「平移不变」"
      % ["%.4f" % x for x in A.softmax([0.0, 1.0, 2.0])])

line()
print()
print("六、残差相加：Python 的 + 对列表是「拼接」，不是「逐位相加」")
line()
print()


def list_plus():
    a = [1.0, 2.0, 3.0]
    b = [10.0, 20.0, 30.0]
    print("    [1,2,3] + [10,20,30] = %s  ← 长度 %d，不是 3" % (a + b, len(a + b)))
    print("    想要逐位相加必须写：[x + y for x, y in zip(a, b)] = %s" % [x + y for x, y in zip(a, b)])


demo("列表 + 是拼接",
     "残差写 Z = X + F(X) 时，如果 X 和 F 都是 list，+ 会拼成 6 个元素，形状悄悄变了。",
     "永远写逐位相加的列表推导，或者用本课的 block_forward（内部已经是逐位加）。",
     list_plus)
print()
print("  这个坑和第 2 条是一对：一个悄悄变短，一个悄悄变长，都不报错。")
print("  所以真实项目里，向量运算库（numpy / torch）第一件事就是**检查形状**。")
print("  我们不用库，就得自己检查 —— 这也是 day25_check.py 存在的理由。")

line()
print()
print("七、报错急救表（本课六个坑的速查）")
line()
print()
print("  %-24s %-26s %s" % ("报错 / 现象", "真实原因", "一句话修法"))
print("  " + "-" * 76)
print("  %-24s %-26s %s" % ("（不报错）矩阵只乘了前几列", "matvec 按 len(x) 循环", "先 assert len(x)==len(W[0])"))
print("  %-24s %-26s %s" % ("（不报错）结果偏小/维度变少", "zip 按最短截断", "改 range(len(a)) 或先断言"))
print("  %-24s %-26s %s" % ("（不报错）向量长度变 2 倍", "list 的 + 是拼接", "逐位相加的列表推导"))
print("  %-24s %-26s %s" % ("ZeroDivisionError", "标准差为 0", "分母加 eps=1e-5"))
print("  %-24s %-26s %s" % ("OverflowError: math range error", "exp 太大", "softmax 先减最大值"))
print("  %-24s %-26s %s" % ("IndexError（位置编码）", "座位表比句子短", "pe_table(len(句子))"))
print()
print("  记一句话：**报错是礼物，静默是陷阱。**")
print("  每次写完向量运算，先打印 len() 和范数看一眼，比 debug 半小时划算。")
