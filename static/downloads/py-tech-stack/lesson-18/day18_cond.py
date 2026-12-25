# -*- coding: utf-8 -*-
"""
day18_cond.py —— 第 18 课「数学小灶」第一课：条件概率到底在算什么
不背公式，先数格子。数完了你自然就懂 P(A|B) 是什么。
运行：python day18_cond.py
"""
from collections import Counter
from day18_data import load_corpus, tokenize18, split_data
from day18_train import train, LABELS


def main():
    rows = load_corpus()
    train_rows, _ = split_data(rows)

    print("=" * 70)
    print("一、先不写公式，先数一张表")
    print("=" * 70)
    print("问题：一条提到『退款』的留言，有多大可能是差评？")
    print()

    has = [r for r in rows if "退款" in tokenize18(r[1])]
    no = [r for r in rows if "退款" not in tokenize18(r[1])]
    hb = sum(1 for r in has if r[2] == "差评")
    hg = sum(1 for r in has if r[2] == "好评")
    nb = sum(1 for r in no if r[2] == "差评")
    ng = sum(1 for r in no if r[2] == "好评")

    print("%-14s %-10s %-10s %-10s" % ("", "差评", "好评", "合计"))
    print("-" * 48)
    print("%-14s %-10d %-10d %-10d" % ("提到「退款」", hb, hg, hb + hg))
    print("%-14s %-10d %-10d %-10d" % ("没提到「退款」", nb, ng, nb + ng))
    print("-" * 48)
    print("%-14s %-10d %-10d %-10d" % ("合计", hb + nb, hg + ng, len(rows)))

    print()
    print("这张表叫『列联表』（contingency table），英文念 /kənˈtɪndʒənsi/。")
    print("所有条件概率都能从它上面读出来：")
    print()
    print("  P(差评 | 提到退款) = 提到退款且差评 ÷ 提到退款总数")
    print("                     = %d ÷ %d = %.4f  →  %.2f%%" % (hb, hb + hg, hb / (hb + hg), hb / (hb + hg) * 100))
    print("  P(差评 | 没提退款) = %d ÷ %d = %.4f  →  %.2f%%" % (nb, nb + ng, nb / (nb + ng), nb / (nb + ng) * 100))
    print()
    print("对比一下：%d%% 和 %d%%，差了 %d 个百分点。" % (
        round(hb / (hb + hg) * 100), round(nb / (nb + ng) * 100),
        round(hb / (hb + hg) * 100) - round(nb / (nb + ng) * 100)))
    print("这个差就是『退款』这个词携带的信息量。差得越大，这个词越好用。")

    print()
    print("=" * 70)
    print("二、竖线 | 的正确读法")
    print("=" * 70)
    print("  P(差评 | 退款)  读作「在已经知道提到退款的前提下，是差评的概率」")
    print("  不是「差评和退款同时发生的概率」，也不是「差评里有多少提到退款」")
    print()
    print("  最容易搞反的两个数：")
    print("    P(差评|退款) = %d/%d = %.4f  ← 提到退款的里面，差评占多少" % (hb, hb + hg, hb / (hb + hg)))
    print("    P(退款|差评) = %d/%d = %.4f  ← 差评里面，提到退款的占多少" % (hb, hb + nb, hb / (hb + nb)))
    print("  分母不一样！竖线左边的是「要找的东西」，竖线右边的是「已知的条件」。")
    print("  贝叶斯公式干的事，就是用后者（好数）去推前者（想知道的）。")

    print()
    print("=" * 70)
    print("三、为什么不能直接查表：组合爆炸")
    print("=" * 70)
    both = [r for r in rows if "退款" in tokenize18(r[1]) and "太慢" in tokenize18(r[1])]
    print("  想直接数 P(差评 | 退款 且 太慢)：")
    print("  同时提到「退款」和「太慢」的留言只有 %d 条 → 分母太小，比例没意义。" % len(both))
    print()
    print("  这不是语料小的问题。假设词典 76 个词，一条留言 5 个词，")
    print("  要查的组合数是 76 的 5 次方 = %d 种。" % (76 ** 5))
    print("  全世界的留言加起来也填不满这张表。")
    print()
    print("  贝叶斯公式的破局思路：把「5 个词一起看」拆成「5 个词各看各的，再乘起来」。")
    print("  要数的格子从 %d 个降到 76 × 2 = 152 个。" % (76 ** 5))
    print("  代价是假设词与词互不影响（朴素假设），换来的可行性。")

    print()
    print("=" * 70)
    print("四、贝叶斯公式，一句话版本")
    print("=" * 70)
    m = train(train_rows)
    print("  P(类|词) = P(类) × P(词|类) ÷ P(词)")
    print()
    print("  翻译成人话：")
    print("    后验  =  先验  ×  似然  ÷  证据")
    print("    「看到词之后  =  「原本的    ×  「这一类里    ÷  「这个词本来")
    print("     对类别的判断」   经验比例」    这个词多常见」   有多常见」")
    print()
    print("  关键：比大小的时候，分母 P(词) 两类都一样，可以整个扔掉。")
    print("        于是只剩 P(类) × P(词|类)，这就是我们代码里算的东西。")
    print()
    print("  用真数字验一遍（差评 vs 好评，看『退款』这一个词）：")
    print("    好评：P(好评) × P(退款|好评) = %.4f × %.6f = %.8f" % (
        m["prior"]["好评"], m["cond"]["好评"]["退款"], m["prior"]["好评"] * m["cond"]["好评"]["退款"]))
    print("    差评：P(差评) × P(退款|差评) = %.4f × %.6f = %.8f" % (
        m["prior"]["差评"], m["cond"]["差评"]["退款"], m["prior"]["差评"] * m["cond"]["差评"]["退款"]))
    r = (m["prior"]["差评"] * m["cond"]["差评"]["退款"]) / (m["prior"]["好评"] * m["cond"]["好评"]["退款"])
    print("    差评是好评的 %.1f 倍 → 光凭『退款』一个词，就已经强烈指向差评。" % r)
    print()
    print("  注意：这两个数都不是概率（加起来不等于 1），只是「分数」。")
    print("        要变成真概率还得除以 P(词)，但我们只比大小，不需要。")


if __name__ == "__main__":
    main()
