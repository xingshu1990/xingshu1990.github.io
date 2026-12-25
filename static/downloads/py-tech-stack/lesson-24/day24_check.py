# -*- coding: utf-8 -*-
"""
day24_check.py —— 第十一层：自检清单（把这一课所有结论验一遍）

前面十节讲了很多数字。这一节不教新东西，只做一件事：
把每个结论都变成一条「能自动判对错」的检查，全过才算这一课真的跑通了。

分五组：
  A 底座（向量、词表、语料）
  B softmax（和为 1、平移不变、温度、边界）
  C 池化（平均 / 加权 / 取最大，逐位核对）
  D 准确率（留一法、30/10、全零 q 退化）
  E 报错与边界（该崩的必须崩，该返回 None 的必须返回 None）

运行：python day24_check.py
"""
import math

import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)

PASS = 0
FAIL = 0
N = 0


def ck(name, cond, extra=""):
    global PASS, FAIL, N
    N += 1
    if cond:
        PASS += 1
        print("  [%02d] 通过  %s%s" % (N, name, ("  " + extra) if extra else ""))
    else:
        FAIL += 1
        print("  [%02d] 失败  %s%s" % (N, name, ("  " + extra) if extra else ""))


def line(ch="=", n=76):
    print(ch * n)


line()
print("A 底座")
line()
ck("词向量有 103 个词", len(space) == 103, "实际 %d" % len(space))
ck("每个词 16 维", all(len(v) == 16 for v in space.values()))
ck("词表与 space 一致", set(vocab) == set(space))
ck("标注语料 40 条", len(rs) == 40, "实际 %d" % len(rs))
ck("训练 30 / 测试 10", (len(tr), len(te)) == (30, 10))
ck("√16 = 4.0", A.SQRT_DIM == 4.0)
ck("q 是 16 维", len(q) == 16)
ck("q 不是零向量", A.norm(q) > 1e-6, "范数 %.4f" % A.norm(q))
ck("分词会丢词表外的词", "放心" not in A.tokens_of("包装结实，苹果一个没压坏，放心", space))
ck("「没」被停用词删掉", "没" not in A.tokens_of("一个没压坏", space))
print()

line()
print("B softmax")
line()
ck("softmax 和为 1", abs(sum(A.softmax([0.3, -1.2, 2.5])) - 1.0) < 1e-12)
ck("softmax 全为正", all(x > 0 for x in A.softmax([0.3, -1.2, 2.5])))
ck("softmax 空列表返回空", A.softmax([]) == [])
ck("softmax 单元素返回 [1.0]", A.softmax([7.7]) == [1.0])
ck("softmax 相等输入 → 均匀", [round(x, 10) for x in A.softmax([2.0, 2.0, 2.0])] == [round(1 / 3, 10)] * 3)
s1 = A.softmax([1.0, 2.0, 3.0])
s2 = A.softmax([101.0, 102.0, 103.0])
ck("平移不变（+100 结果相同）", all(abs(a - b) < 1e-12 for a, b in zip(s1, s2)))
ck("平移不变（-1000 结果相同）",
   all(abs(a - b) < 1e-12 for a, b in zip(s1, A.softmax([-999.0, -998.0, -997.0]))))
ck("温度 0.25 比 1.0 更尖", max(A.softmax([1, 2, 3], 0.25)) > max(A.softmax([1, 2, 3], 1.0)))
ck("温度 4.0 比 1.0 更平", max(A.softmax([1, 2, 3], 4.0)) < max(A.softmax([1, 2, 3], 1.0)))
ck("温度不改变排序",
   A.softmax([1, 2, 3], 0.05).index(max(A.softmax([1, 2, 3], 0.05))) ==
   A.softmax([1, 2, 3], 4.0).index(max(A.softmax([1, 2, 3], 4.0))))
ck("大数不溢出（800~801）", abs(sum(A.softmax([800.0, 801.0, 799.0])) - 1.0) < 1e-12)
ck("缩放等价于温度 ×4",
   all(abs(a - b) < 1e-12 for a, b in zip(A.softmax([1.0, 2.0, 3.0], 4.0),
                                         A.softmax([0.25, 0.5, 0.75], 1.0))))
print()

line()
print("C 池化")
line()
TOKS = A.tokens_of("包装结实，苹果一个没压坏，放心", space)
VECS = A.vecs_of(TOKS, space)
ck("025 分词剩 3 个词", len(TOKS) == 3, " / ".join(TOKS))
mean_v = A.pool(TOKS, space, None, 1.0, "mean")
ck("平均 = 逐位算术平均",
   all(abs(mean_v[i] - sum(v[i] for v in VECS) / 3) < 1e-12 for i in range(16)))
max_v = A.pool(TOKS, space, None, 1.0, "max")
ck("取最大 = 逐位最大值",
   all(abs(max_v[i] - max(v[i] for v in VECS)) < 1e-12 for i in range(16)))
ws = A.softmax([A.score(v, q) for v in VECS], 0.1)
attn_v = A.pool(TOKS, space, q, 0.1, "attn")
ck("加权 = Σ 权重×向量",
   all(abs(attn_v[i] - sum(w * v[i] for w, v in zip(ws, VECS))) < 1e-12 for i in range(16)))
ck("权重和 = 1", abs(sum(ws) - 1.0) < 1e-12)
ck("025 的 Top1 是「压坏」", TOKS[max(range(3), key=lambda i: ws[i])] == "压坏")
ck("手算第 1 维 = 程序第 1 维",
   abs(sum(w * v[0] for w, v in zip(ws, VECS)) - attn_v[0]) < 1e-15)
# 全零 q → 均匀权重 → 等于平均
w0 = A.softmax([A.score(v, [0.0] * 16) for v in VECS], 1.0)
ck("全零 q → 权重全为 1/3", all(abs(x - 1 / 3) < 1e-12 for x in w0))
attn0 = A.pool(TOKS, space, [0.0] * 16, 1.0, "attn")
ck("全零 q 的句向量 = 平均句向量", all(abs(a - b) < 1e-12 for a, b in zip(attn0, mean_v)))
ck("空句 pool 返回 None", A.pool([], space, q, 1.0, "attn") is None)
ck("空句 weights_of 返回空", A.weights_of("", space, q) == ([], []))
ck("单元素 softmax 权重 = 1", A.weights_of("退款", space, q)[1] == [1.0])
print()

line()
print("D 准确率")
line()
ck("平均 30/10 = 7/10", A.evaluate(tr, te, "mean")[0] == 7)
ck("平均留一 = 26/40", A.loo("mean") == 26, "实际 %d" % A.loo("mean"))
ck("加权 0.25 留一 = 30/40", A.loo("attn", 0.25) == 30, "实际 %d" % A.loo("attn", 0.25))
ck("加权 0.10 留一 = 32/40", A.loo("attn", 0.1) == 32, "实际 %d" % A.loo("attn", 0.1))
ck("取最大留一 = 29/40", A.loo("max", 1.0) == 29, "实际 %d" % A.loo("max", 1.0))
ck("加权 0.10 优于平均", A.loo("attn", 0.1) > A.loo("mean"))
# 全零 q 留一（用极小的 q 模拟）
zero_ok = 0
for i, r in enumerate(rs):
    trn = [x for j, x in enumerate(rs) if j != i]
    cent = {}
    for label in ("好评", "差评"):
        vs = [A.pool(A.tokens_of(x[1], space), space, [0.0] * 16, 1.0, "attn")
              for x in trn if x[2] == label]
        cent[label] = A.mean_vec(vs)
    v = A.pool(A.tokens_of(r[1], space), space, [0.0] * 16, 1.0, "attn")
    pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
    zero_ok += pred == r[2]
ck("全零 q 留一 = 26/40（退化成平均）", zero_ok == 26, "实际 %d" % zero_ok)
# 30/10 上加权没超过平均
ck("30/10 上加权仍是 7/10", A.evaluate(tr, te, "attn", 0.1)[0] == 7)
ck("025 三种池化全判错",
   all(A.evaluate(tr, te, m, t)[1].count(("025", "好评", "差评")) == 1
       for m, t in [("mean", 1.0), ("attn", 1.0), ("attn", 0.1)]))
print()

line()
print("E 报错与边界")
line()
try:
    math.exp(1000)
    ck("math.exp(1000) 应报 OverflowError", False)
except OverflowError:
    ck("math.exp(1000) 报 OverflowError", True)
try:
    A.softmax([1.0, 2.0], 0)
    ck("温度 0 应报 ZeroDivisionError", False)
except ZeroDivisionError:
    ck("温度 0 报 ZeroDivisionError", True)
try:
    A.pool(TOKS, space, None, 1.0, "attn")
    ck("q=None 应报 TypeError", False)
except TypeError:
    ck("q=None 报 TypeError", True)
try:
    A.pool(TOKS, space, q, 1.0, "bad_mode")
    ck("非法 mode 应报 ValueError", False)
except ValueError:
    ck("非法 mode 报 ValueError", True)
ck("zip 静默截断", len(list(zip([1, 2, 3], [1, 1]))) == 2)
ck("点积交换律", abs(A.dot([1.0, 2.0], [3.0, 4.0]) - A.dot([3.0, 4.0], [1.0, 2.0])) < 1e-12)
ck("余弦自比 ≈ 1", abs(A.cos([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) - 1.0) < 1e-12)
ck("零向量余弦 = 0.0", A.cos([0.0, 0.0], [1.0, 1.0]) == 0.0)
ck("维度不匹配的点积偏小（静默错）", A.dot([1.0, 2.0, 3.0], [1.0, 1.0]) == 3.0)
print()

line()
print("结果：%d 项检查，通过 %d，失败 %d" % (N, PASS, FAIL))
line()
if FAIL == 0:
    print("  全部通过。这一课的数字可以放心引用。")
else:
    print("  有 %d 项没过，先别引用任何数字，回去查。" % FAIL)
