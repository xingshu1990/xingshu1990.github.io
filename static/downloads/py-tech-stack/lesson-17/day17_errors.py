# -*- coding: utf-8 -*-
"""
day17_errors.py —— 第 17 课：6 个真实报错，逐个复现 + 说明怎么改
运行：python day17_errors.py
"""
import math
from day17_data import load_docs, build_vocab, make_pos


def show(no, title, fn, why, fix):
    print("=" * 66)
    print("第 %d 例：%s" % (no, title))
    print("=" * 66)
    try:
        fn()
        print("（没报错——说明这个坑很隐蔽）")
    except Exception as e:
        print("报错类型：%s" % type(e).__name__)
        print("报错原文：%s" % e)
    print("原因：%s" % why)
    print("改法：%s" % fix)
    print()


pairs = load_docs()
docs = [t for _, t in pairs]
vocab = build_vocab(docs)
pos = make_pos(vocab)

# ---------- 例 1：忘了 import math ----------
def e1():
    math = None                       # 假装没 import，名字被占成 None
    math.log(2)


# ---------- 例 2：拿列表当字典的键 ----------
def e2():
    d = {}
    d[vocab] = 1                      # 列表不可哈希，不能当键


# ---------- 例 3：除以 0 ----------
def e3():
    tokens = []
    tf = 1 / len(tokens)


# ---------- 例 4：log(0) ----------
def e4():
    math.log(0)


# ---------- 例 5：维度不一致，zip 静默截断（不报错，但结果错） ----------
def e5():
    a = [1, 2, 3]
    b = [1, 2]                        # 少一位
    print("  点积算出：%d   ← 程序不报错，但第 3 位被悄悄丢掉了" % sum(x * y for x, y in zip(a, b)))


# ---------- 例 6：词典里没有的词 ----------
def e6():
    w = "好评"                        # 这个词不在 36 个词的词典里
    print("  列号：%d" % pos[w])


def main():
    print("本课 6 个真实报错，全部在本机实际跑出来的原文\n")
    show(1, "用了 math.log 但忘了 import math",
         e1,
         "math 这个名字在你代码里等于 None，None 没有 log 这个方法",
         "文件开头写 import math；检查是否自己起了一个叫 math 的变量把模块遮住了")
    show(2, "把列表当成字典的键",
         e2,
         "字典的键必须不可变（数字/字符串/元组），列表可以随便改，所以不许当键",
         "用词本身当键：pos['退款']，不要用整个 vocab 列表")
    show(3, "空文档算 TF，除以 0",
         e3,
         "len([]) 是 0，除法分母为 0",
         "先判断 if not tokens: return {}（第 16 课就埋了这个防御）")
    show(4, "对 0 取对数",
         e4,
         "log(0) 要问「底数乘几次等于 0」，永远乘不到 0，数学上无解",
         "idf 公式加 1 就是为了避开这个：df 再大，N/df 最小也是 1，ln(1)=0，不会取到负数")
    show(5, "两个向量长度不一样，zip 悄悄截断",
         e5,
         "zip 按最短的那个停，多出来的元素直接丢掉，程序不报错、结果却错了",
         "算之前断言长度一致：assert len(a) == len(b)，或者用同一个 vocab 生成所有向量")
    show(6, "词典里查不到的词",
         e6,
         "pos 只收录了训练语料里出现过的 36 个词，新词不在里面",
         "用 pos.get(w, -1) 先判断，或者遇到新词就扩充词典（工业上叫 OOV 问题）")

    print("=" * 66)
    print("总结：前 4 个会当场报错，第 5、6 个最危险——它们不报错，只是算错。")
    print("所以每节课都要有 day17_check.py 这样的自检脚本，用代码验算结果。")
    print("=" * 66)


if __name__ == "__main__":
    main()
