# -*- coding: utf-8 -*-
"""
day18_handcalc.py —— 第 18 课「数学小灶」：把一条留言的判定过程全部摊开
目标：不让你记公式，让你看见每个数字从哪来、怎么加、为什么这样比。
运行：python day18_handcalc.py
"""
import math
from day18_data import load_corpus, split_data, tokenize18
from day18_train import train, LABELS

DEMO = "缺货为什么不提前说？我等了两天！要退款。"


def main():
    rows = load_corpus()
    train_rows, _ = split_data(rows)
    m = train(train_rows)
    tokens = tokenize18(DEMO)

    print("=" * 70)
    print("第 0 步：拿到一条留言，先切成词")
    print("=" * 70)
    print("原文：%s" % DEMO)
    print("分词：%s" % tokens)
    print("词数：%d" % len(tokens))
    print()
    print("注意：'不' 和 '为什么' 都被停用词表删掉了（第 16 课那张表里就有它们）。")
    print("      这一条删了没事，但换个句子就会出大事——后面 day18_predict.py 里")
    print("      '一个没压坏' 被切成 '压坏'，模型就判成了差评。先记着这件事。")

    print()
    print("=" * 70)
    print("第 1 步：先验概率——还没看内容，先按经验押")
    print("=" * 70)
    for lb in LABELS:
        print("  P(%s) = 该类条数 %d ÷ 训练总数 %d = %.4f" % (
            lb, m["doc_count"][lb], m["n_docs"], m["prior"][lb]))
    print()
    print("  含义：训练集里好评 16 条、差评 14 条，所以随便抓一条，")
    print("        先猜好评的胜率是 53.33%，猜差评是 46.67%。")

    print()
    print("=" * 70)
    print("第 2 步：条件概率 P(词|类)——这个词在某一类里有多常见")
    print("=" * 70)
    v = m["vocab_size"]
    print("公式（带平滑）：P(词|类) = (该类里该词出现次数 + 1) ÷ (该类总词数 + 词典大小)")
    print()
    print("%-8s %-8s %-30s %-30s" % ("词", "", "P(词|好评)", "P(词|差评)"))
    print("-" * 76)
    for t in tokens:
        cg = m["word_count"]["好评"][t]
        cb = m["word_count"]["差评"][t]
        tg = m["total_words"]["好评"]
        tb = m["total_words"]["差评"]
        pg = (cg + 1) / (tg + v)
        pb = (cb + 1) / (tb + v)
        print("%-8s %-8s (%d+1)/(%d+%d)=%.6f  (%d+1)/(%d+%d)=%.6f" % (
            t, "", cg, tg, v, pg, cb, tb, v, pb))
    print()
    print("一眼就能看出方向：'退款' 在差评里 5 次、好评里 0 次，")
    print("所以 P(退款|差评)=0.0458 是 P(退款|好评)=0.0068 的 6.7 倍。这就是模型学到的『知识』。")

    print()
    print("=" * 70)
    print("第 3 步：贝叶斯公式——把三个词的概率乘起来")
    print("=" * 70)
    print("  朴素假设：假装词和词互不影响（这就是『朴素』两个字的由来）")
    print("  于是：P(差评|留言) ∝ P(差评) × P(缺货|差评) × P(提前|差评) × P(退款|差评)")
    print()
    for lb in LABELS:
        vals = [m["prior"][lb]] + [m["cond"][lb][t] for t in tokens]
        prod = 1.0
        for x in vals:
            prod *= x
        print("  %s：%.4f × %s" % (lb, vals[0], " × ".join("%.6f" % x for x in vals[1:])))
        print("        = %.12f" % prod)
    print()
    print("  这个数小得离谱（小数点后 6 个 0）。再看下一行的对比：")
    a = m["prior"]["好评"] * 1.0
    b = m["prior"]["差评"] * 1.0
    for t in tokens:
        a *= m["cond"]["好评"][t]
        b *= m["cond"]["差评"][t]
    print("  好评 %.12f  vs  差评 %.12f" % (a, b))
    print("  谁大？差评大 %.1f 倍。判差评，正确。" % (b / a))
    print()
    print("  但真正的麻烦来了：40 个词相乘会怎样？")

    print()
    print("=" * 70)
    print("第 4 步：为什么要取 log（这是本课第一个必须想通的地方）")
    print("=" * 70)
    print("  概率都小于 1，越乘越小。拿 0.0076（一个典型的平滑后概率）连乘：")
    x = 0.0076
    for n in (5, 10, 20, 80, 150, 200):
        print("    0.0076 的 %3d 次方 = %.3e" % (n, x ** n))
    print()
    print("  连乘到 200 个词，电脑已经存不下这个数了，直接变 0.0（这叫『下溢』）。")
    print("  一旦变 0，好评和差评都是 0，就没法比大小了。一条长留言就能让整个模型失效。")
    print()
    print("  解法：log 有个性质  log(A×B) = log(A) + log(B)")
    print("        乘法 → 加法，数字就不会越来越小，只会越来越负。")
    print("        而且 log 是单调递增的，谁大谁小不会变，比大小照样有效。")
    print()
    print("  验证一下这个性质（拿真数字）：")
    p1, p2 = m["cond"]["差评"]["缺货"], m["cond"]["差评"]["退款"]
    print("    %.6f × %.6f = %.8f" % (p1, p2, p1 * p2))
    print("    log(%.8f) = %.6f" % (p1 * p2, math.log(p1 * p2)))
    print("    log(%.6f) + log(%.6f) = %.6f + %.6f = %.6f" % (
        p1, p2, math.log(p1), math.log(p2), math.log(p1) + math.log(p2)))
    print("    两条路结果一模一样 → 以后一律走加法。")

    print()
    print("=" * 70)
    print("第 5 步：log 版总分，逐个词累加")
    print("=" * 70)
    for lb in LABELS:
        print()
        print("  【%s】" % lb)
        print("    起点（先验）        %+.4f" % m["log_prior"][lb])
        acc = m["log_prior"][lb]
        for t in tokens:
            acc += m["log_cond"][lb][t]
            print("    + log P(%-4s|%s)  %+.4f   → 累计 %+.4f" % (t, lb, m["log_cond"][lb][t], acc))
        print("    总分 = %+.4f" % acc)
    print()
    print("  好评 -15.579，差评 -12.903。差评更高（扣分更少）→ 判差评。")

    print()
    print("=" * 70)
    print("第 6 步：想不通的地方——为什么『总分高』其实是『扣分少』")
    print("=" * 70)
    print("  log 的输入是 0~1 之间的概率，输出一定是负数。")
    print("  log(1.0)=0、log(0.5)=-0.69、log(0.01)=-4.61、log(0.0001)=-9.21")
    print("  所以总分永远是负的，『更大』=『离 0 更近』=『这一类的词更像』。")
    print("  这不是 bug，是正常现象。看到 -15 不要以为算错了。")

    print()
    print("=" * 70)
    print("第 7 步：朴素贝叶斯的『朴素』到底朴素在哪")
    print("=" * 70)
    print("  真实世界里『缺货』和『退款』是相关的——缺货的人更容易退款。")
    print("  但公式里我们把它们当独立事件直接相乘，等于把这份关联算了两遍，")
    print("  所以概率值本身是错的（不校准）。")
    print("  可我们只用它比大小、不用它当真实概率，所以分类结果照样好用。")
    print("  这就是它活了 60 年还在用的原因：假设明显是错的，效果却出奇地稳。")


if __name__ == "__main__":
    main()
