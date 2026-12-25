# -*- coding: utf-8 -*-
"""
day24_avg.py —— 第一层：先把病看清楚（「平均」到底错在哪）

第 23 课结尾的诊断只有一句话：「平均把态度抹平了」。
这句话太抽象，本脚本把它拆成能看见的东西：

  ① 一句话 3 个词，平均 = 每个词各占 1/3。不管它是「压坏」还是「包装」。
  ② 把「贡献」算出来：贡献 = 权重 × 向量。三个贡献加起来才是句向量。
  ③ 用这个句向量去分类，看 025 那条错在哪一步。

运行：python day24_avg.py
"""
import day24_data as A

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
q = A.q_attitude(tr, space)


def line(ch="=", n=76):
    print(ch * n)


def show_contrib(text, mode="mean", temp=1.0):
    """
    打印一句话的「权重 + 贡献」明细。
    平均模式下权重全部是 1/n；加权模式下权重由 softmax 给出。
    """
    toks = A.tokens_of(text, space)
    vecs = A.vecs_of(toks, space)
    n = len(toks)
    if n == 0:
        print("  （一个词都没认出来）")
        return
    if mode == "mean":
        ws = [1.0 / n] * n
    else:
        ws = A.softmax([A.score(v, q) for v in vecs], temp)
    print("  原句：%s" % text)
    print("  分词：%s   （%d 个词，平均模式下每个词占 %.4f）" % (" / ".join(toks), n, 1.0 / n))
    print()
    print("  %-6s %10s %12s %14s" % ("词", "权重", "权重×第1位", "权重×第2位"))
    print("  " + "-" * 46)
    for w, x, v in zip(toks, ws, vecs):
        print("  %-6s %10.4f %12.4f %14.4f" % (w, x, x * v[0], x * v[1]))
    sv = [sum(x * v[i] for x, v in zip(ws, vecs)) for i in range(A.DIM)]
    print("  " + "-" * 46)
    print("  %-6s %10.4f %12.4f %14.4f  ← 句向量（前 2 位）"
          % ("合计", sum(ws), sv[0], sv[1]))
    print()


line()
print("一、平均 = 每个词一票，不管它说的是什么")
line()
print()
show_contrib("包装结实，苹果一个没压坏，放心", "mean")
print("  读这张表：三个词各占 0.3333，一模一样。")
print("  「压坏」是这句话里唯一带强烈负面色彩的内容词，它和「包装」的票数完全相同。")
print("  这就是「抹平」：不是算错了，是**投票规则**把强弱差别抹掉了。")
print()
show_contrib("蔬菜很新鲜，谢谢团长", "mean")
print("  这条也一样：0.5 和 0.5。人眼看，重点显然在「新鲜」。")
print()

line()
print("二、抹平的后果：025 被判成差评")
line()
print()
ok, bad = A.evaluate(tr, te, "mean")
print("  30 条训练 / 10 条测试，平均池化：%d / %d = %.0f%%" % (ok, len(te), 100 * ok / len(te)))
print("  判错的：%s" % "、".join("%s（真实%s→判成%s）" % b for b in bad))
print()
for num, text, label in te:
    if num == "025":
        toks = A.tokens_of(text, space)
        v = A.pool(toks, space, None, 1.0, "mean")
        print("  025 原文：%s" % text)
        print("        分词：%s" % " / ".join(toks))
        print("        真实标签：%s" % label)
        print()
        print("  为什么错？看这句话里三个词各自的「态度分」（与 q 的点积）：")
        for w in toks:
            s = A.score(space[w], q)
            print("      %-4s 态度分 %+.4f  →  %s" % (w, s, "偏好评" if s > 0 else "偏差评"))
        print()
        print("  三个词的态度分全是负的（都是差评里常见的词），平均之后还是负的。")
        print("  「没」这个否定词在第 16 课就被当停用词删掉了，")
        print("  于是「一个没压坏」在机器眼里等于「压坏」—— 这是上游挖的坑。")
        print()

line()
print("三、平均的上限：留一法 40 条")
line()
print()
ok_loo = A.loo("mean")
print("  平均池化：%d / 40 = %.1f%%" % (ok_loo, 100 * ok_loo / 40))
print("  第 18 课朴素贝叶斯（同一批数据）：9 / 10 = 90%")
print()
print("  差距 25 个百分点。第 23 课把原因归给「平均」，")
print("  但「平均」本身没有错 —— 错的是「每个词权重相同」这个假设。")
print()
print("  下一节要解决的问题：**权重能不能不算 1/n，让每个词自己报一个数？**")
