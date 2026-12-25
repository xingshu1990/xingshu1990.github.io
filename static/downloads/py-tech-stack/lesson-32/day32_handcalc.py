# -*- coding: utf-8 -*-
"""
day32_handcalc.py —— 第 32 课·数学补课：把收官项目的关键数字亲手算一遍

六段手算（每段都能用计算器复核）：
    ① 验收率：19 条里对了几条，占比多少（Fraction 精确分数）
    ② 链式成功率：三个 0.95 串起来为什么只剩 0.857（「而且」= 乘）
    ③ 朴素贝叶斯手算 025：先验 + 四个词的 log 概率 → -18.078 / -17.085
    ④ TF-IDF 手算「放心」：tf 1/4 × idf(ln20+1) = 0.9989
    ⑤ 余弦手算 025 vs 006：点积 ÷ (长度 × 长度) = 0.6628
    ⑥ 聚类平均相似度：堆1 的 11 个成员取平均 = 0.2702
运行：python day32_handcalc.py
"""
import math
from fractions import Fraction

import day32_feedback as FB
import day32_assistant as AS
import day32_data as D


def frac_str(f):
    return "%d/%d = %.6f" % (f.numerator, f.denominator, float(f))


def main():
    A = FB.FeedbackAnalyzer()

    print("=" * 70)
    print("① 验收率：把「对了几条」写成分数")
    print("=" * 70)
    recs, met = AS.batch(write=False)
    print("路由正确  = %d/%d = %.4f（约分后 %s）" % (
        met["route_ok"], met["n"], met["route_ok"] / met["n"],
        frac_str(Fraction(met["route_ok"], met["n"]))))
    print("办事通过  = %d/%d = %.4f" % (
        met["task_ok"], met["task"], met["task_ok"] / met["task"]))
    print("反馈情感  = %d/%d = %s = %.2f%%（错的那条是 M10 = 语料 025）" % (
        met["fb_ok"], met["fb"], frac_str(Fraction(met["fb_ok"], met["fb"])),
        100.0 * met["fb_ok"] / met["fb"]))
    total_ok = met["task_ok"] + met["fb_ok"] + met["chat_ok"]
    print("端到端合计 = %d/%d = %s = %.2f%%" % (
        total_ok, met["n"], frac_str(Fraction(total_ok, met["n"])),
        100.0 * total_ok / met["n"]))
    print()

    print("=" * 70)
    print("② 链式成功率：每一步 0.95，串三步还剩多少")
    print("=" * 70)
    p = Fraction(95, 100)
    for k in range(1, 5):
        print("  %d 步全对 = 0.95^%d = %s = %.6f" % (k, k, p ** k, float(p ** k)))
    print("  三步 0.857375 比单步 0.95 少了 %.4f（掉 9.75%%）" % (0.95 - float(p ** 3)))
    print("  反过来：每步 0.9 串 3 步 = %.4f；串 10 步 = %.4f（第 31 课算过）" % (
        0.9 ** 3, 0.9 ** 10))
    print("  结论：能合并的工序别硬拆；能用规则 100% 稳拿的，别换成 90% 的模型。")
    print()

    print("=" * 70)
    print("③ 朴素贝叶斯手算 025：包装 / 苹果 / 压坏 / 放心")
    print("=" * 70)
    m = A.nb
    text = "包装结实，苹果一个没压坏，放心。"
    tokens = A.analyze(text)["tokens"]
    print("分词：%s" % " ".join(tokens))
    print("训练集：好评 %d 条 / 差评 %d 条，共 %d 条" % (
        m["doc_count"]["好评"], m["doc_count"]["差评"], m["n_docs"]))
    print("先验：P(好评)=%d/%d=%.6f → log=%.6f" % (
        m["doc_count"]["好评"], m["n_docs"], m["prior"]["好评"], m["log_prior"]["好评"]))
    print("      P(差评)=%d/%d=%.6f → log=%.6f" % (
        m["doc_count"]["差评"], m["n_docs"], m["prior"]["差评"], m["log_prior"]["差评"]))
    print("两类总词数：好评 %d / 差评 %d；平滑分母 = 总词数 + 词典 %d" % (
        m["total_words"]["好评"], m["total_words"]["差评"], m["vocab_size"]))
    for lb in ("好评", "差评"):
        acc = m["log_prior"][lb]
        parts = ["%.3f(先验)" % acc]
        for t in tokens:
            c = m["word_count"][lb][t]
            denom = m["total_words"][lb] + m["vocab_size"]
            p_word = Fraction(c + 1, denom)
            lv = math.log(float(p_word))
            acc += lv
            parts.append("%.3f(%s:%d/%d)" % (lv, t, c + 1, denom))
        print("  %s = %s" % (lb, " + ".join(parts)))
        print("        = %.3f" % acc)
    r = A.analyze(text)
    print("  程序值：好评 %.3f / 差评 %.3f → 判【%s】（差评只领先 %.3f）" % (
        r["good_score"], r["bad_score"], r["sentiment"],
        r["bad_score"] - r["good_score"]))
    print()

    print("=" * 70)
    print("④ TF-IDF 手算「放心」：为什么它排 025 关键词第 1")
    print("=" * 70)
    df_fx = sum(1 for toks in A.docs if "放心" in toks)
    idf_fx = math.log(len(A.docs) / df_fx) + 1
    tf_fx = Fraction(1, len(tokens))
    print("tf = 出现 1 次 / 这条共 %d 个词 = %s = %.4f" % (
        len(tokens), tf_fx, float(tf_fx)))
    print("df = 40 条里有 %d 条含「放心」（025、017）" % df_fx)
    print("idf = ln(40/%d) + 1 = ln(%.1f) + 1 = %.4f + 1 = %.4f" % (
        df_fx, 40 / df_fx, math.log(40 / df_fx), idf_fx))
    print("TF-IDF = %.4f × %.4f = %.4f" % (float(tf_fx), idf_fx, float(tf_fx) * idf_fx))
    print("程序值：%.4f" % r["keywords"][0][1])
    print()

    print("=" * 70)
    print("⑤ 余弦手算 025 vs 006：为什么最像 006")
    print("=" * 70)
    i25 = A.nums.index("025")
    i06 = A.nums.index("006")
    v1, v2 = A.vectors[i25], A.vectors[i06]
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    print("025 非零格：%s" % ", ".join("%s=%.4f" % (w, v) for w, v in zip(A.vocab, v1) if v > 0))
    print("006 非零格：%s" % ", ".join("%s=%.4f" % (w, v) for w, v in zip(A.vocab, v2) if v > 0))
    print("共同非零：%s" % ", ".join(
        "%s(%.4f×%.4f)" % (w, a, b) for w, a, b in zip(A.vocab, v1, v2) if a > 0 and b > 0))
    print("点积 = %.6f" % dot)
    print("|025| = %.6f    |006| = %.6f" % (n1, n2))
    print("余弦 = %.6f ÷ (%.6f × %.6f) = %.6f" % (dot, n1, n2, dot / (n1 * n2)))
    print("程序值：%.4f（距离 = 1 - 余弦 = %.4f）" % (
        r["similar"][1]["sim"], 1 - r["similar"][1]["sim"]))
    print()

    print("=" * 70)
    print("⑥ 聚类平均相似度：025 为什么归 堆1")
    print("=" * 70)
    print("第 20 课的规矩：和哪一堆的「平均相似度」最高就归哪堆")
    print("%-4s %-14s %4s %10s %10s" % ("堆", "主题", "条数", "平均相似", "最高成员"))
    sims = [A.cosine(v1, v) for v in A.vectors]
    for k, members in enumerate(A.clusters, 1):
        avg = sum(sims[i] for i in members) / len(members)
        best_i = max(members, key=lambda i: sims[i])
        print("%-4d %-14s %4d %10.6f %6s(%.4f)" % (
            k, D.CLUSTER_NAMES[k], len(members), avg, A.nums[best_i], sims[best_i]))
    print("手算堆1：%d 个成员的相似度相加 ÷ %d = %.6f" % (
        len(A.clusters[0]), len(A.clusters[0]),
        sum(sims[i] for i in A.clusters[0]) / len(A.clusters[0])))
    print()

    print("=" * 70)
    print("⑦ 成本账：省了多少人工")
    print("=" * 70)
    import time
    t0 = time.perf_counter()
    for m in D.MESSAGES:
        AS.handle(m["id"], m["text"])
    ms = (time.perf_counter() - t0) * 1000
    per = ms / len(D.MESSAGES)
    print("19 条批量耗时 %.1f ms → 平均 %.2f ms/条（每次跑会略有不同，只看数量级）" % (ms, per))
    print("人工看一条留言按 3 分钟 = 180 秒 = 180000 ms 估")
    print("机器比人快约 %.0f 倍（180000 ÷ %.2f；耗时每次不同，只看数量级）" % (180000 / per, per))
    print("1000 条留言：人工 1000×3 分钟 = 3000 分钟 = 50 小时；机器 %.2f 秒" % (1000 * per / 1000))


if __name__ == "__main__":
    main()
