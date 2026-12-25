# -*- coding: utf-8 -*-
"""
day18_train.py —— 第 18 课核心：手写朴素贝叶斯「训练」
训练 = 只做两件事：① 数每类各几条（先验）② 数每个词在每类里出现几次（似然）
本脚本不预测，只把"学到的数字"打印出来给你看。
运行：python day18_train.py
"""
import math
from collections import Counter
from day18_data import load_corpus, split_data, tokenize18, WORD_DICT18

LABELS = ["好评", "差评"]


def train(train_rows, vocab_size=None):
    """
    输入：训练集 [(编号, 留言, 标签), ...]
    输出：一个 model 字典，里面装着先验概率和每个词的条件概率（都已取 log）
    """
    vocab_size = vocab_size or len(WORD_DICT18)

    # ---------- 第 1 步：数数 ----------
    doc_count = Counter()          # 每类有几条留言
    word_count = {lb: Counter() for lb in LABELS}   # 每类里每个词出现几次
    total_words = Counter()        # 每类一共有多少个词（分母要用）

    for _, text, label in train_rows:
        tokens = tokenize18(text)
        doc_count[label] += 1
        word_count[label].update(tokens)   # Counter 的 update 是"累加"，不是覆盖
        total_words[label] += len(tokens)

    n_docs = len(train_rows)

    # ---------- 第 2 步：先验概率 P(好评) ----------
    # 先验 = "还没看留言内容，光凭经验猜"的概率
    prior = {lb: doc_count[lb] / n_docs for lb in LABELS}

    # ---------- 第 3 步：条件概率 P(词 | 类)，带拉普拉斯平滑 ----------
    # 不平滑：(该词次数 + 0) / (该类总词数 + 0) → 没见过的词概率是 0 → 整条乘积归零
    # 平滑后：(该词次数 + 1) / (该类总词数 + 词典大小) → 每个词至少有一丝概率
    cond = {}
    for lb in LABELS:
        denom = total_words[lb] + vocab_size
        cond[lb] = {w: (word_count[lb][w] + 1) / denom for w in WORD_DICT18}

    # ---------- 第 4 步：取 log ----------
    # 十几个小数相乘会下溢成 0；log 把乘法变成加法，数值稳、算得快
    log_prior = {lb: math.log(prior[lb]) for lb in LABELS}
    log_cond = {lb: {w: math.log(p) for w, p in cond[lb].items()} for lb in LABELS}

    return {
        "doc_count": doc_count,
        "word_count": word_count,
        "total_words": total_words,
        "n_docs": n_docs,
        "vocab_size": vocab_size,
        "prior": prior,
        "cond": cond,
        "log_prior": log_prior,
        "log_cond": log_cond,
    }


def main():
    rows = load_corpus()
    train_rows, test_rows = split_data(rows)
    m = train(train_rows)

    print("=" * 68)
    print("一、训练集概况")
    print("=" * 68)
    print("训练条数：%d（好评 %d / 差评 %d）" % (
        m["n_docs"], m["doc_count"]["好评"], m["doc_count"]["差评"]))
    print("好评一共 %d 个词，差评一共 %d 个词" % (
        m["total_words"]["好评"], m["total_words"]["差评"]))
    print("词典大小 V = %d（平滑公式的分母要加它）" % m["vocab_size"])

    print()
    print("=" * 68)
    print("二、先验概率：不看内容，先按经验押一个")
    print("=" * 68)
    for lb in LABELS:
        print("P(%s) = %d / %d = %.4f     log = %.4f" % (
            lb, m["doc_count"][lb], m["n_docs"], m["prior"][lb], m["log_prior"][lb]))
    print()
    print("注意：先验加起来 = %.1f，这是「必须成立」的检查" % sum(m["prior"].values()))
    print("它的作用：如果两类词都差不多，就先判给条数多的那一类。")

    print()
    print("=" * 68)
    print("三、两类各自最常出现的 12 个词")
    print("=" * 68)
    print("%-4s %-26s %-26s" % ("", "好评类词频", "差评类词频"))
    print("-" * 60)
    top_good = m["word_count"]["好评"].most_common(12)
    top_bad = m["word_count"]["差评"].most_common(12)
    for i in range(12):
        a = "%s(%d)" % top_good[i] if i < len(top_good) else ""
        b = "%s(%d)" % top_bad[i] if i < len(top_bad) else ""
        print("%-4d %-26s %-26s" % (i + 1, a, b))
    print()
    print("看出来了吗：好评那边全是 新鲜/满意/很快，差评那边全是 退款/太慢/缺货。")
    print("朴素贝叶斯学的就是这个——它自己数的，没人告诉它哪个词好哪个词坏。")

    print()
    print("=" * 68)
    print("四、条件概率表 P(词 | 类)：平滑之后长什么样")
    print("=" * 68)
    print("%-10s %10s %10s %12s %12s" % ("词", "好评次数", "差评次数", "P(词|好评)", "P(词|差评)"))
    print("-" * 60)
    show = ["退款", "新鲜", "满意", "太慢", "缺货", "点赞", "苹果", "团长", "一般", "补发", "包装", "自提点"]
    for w in show:
        print("%-10s %10d %10d %12.6f %12.6f" % (
            w, m["word_count"]["好评"][w], m["word_count"]["差评"][w],
            m["cond"]["好评"][w], m["cond"]["差评"][w]))

    print()
    print("=" * 68)
    print("五、手算一个格子：P(退款 | 差评)")
    print("=" * 68)
    c = m["word_count"]["差评"]["退款"]
    tot = m["total_words"]["差评"]
    v = m["vocab_size"]
    print("  分子 = 差评里 '退款' 出现次数 + 1 = %d + 1 = %d" % (c, c + 1))
    print("  分母 = 差评总词数 + 词典大小 = %d + %d = %d" % (tot, v, tot + v))
    print("  P(退款|差评) = %d / %d = %.6f" % (c + 1, tot + v, (c + 1) / (tot + v)))
    print("  取 log 后 = %.4f" % math.log((c + 1) / (tot + v)))
    print()
    print("再算一个没出现过的词，验证平滑真的在干活：")
    w = "邻居"
    print("  '邻居' 在好评出现 %d 次、差评出现 %d 次" % (
        m["word_count"]["好评"][w], m["word_count"]["差评"][w]))
    print("  不平滑的话差评那边就是 0/分母 = 0，一条留言只要带这个词，差评得分直接变 0")
    print("  平滑之后 = (0+1)/(%d+%d) = %.6f，还有一丝概率，不会一票否决" % (
        m["total_words"]["差评"], v, 1 / (m["total_words"]["差评"] + v)))


if __name__ == "__main__":
    main()
