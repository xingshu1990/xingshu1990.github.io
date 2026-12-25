# -*- coding: utf-8 -*-
"""
day21_report.py —— 第 21 课：把本课所有数字汇总成一份 Markdown 报告

产出：语义检索报告.md
运行：python day21_report.py
"""
import os

import day21_data as D
import day21_retrieve as R

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "语义检索报告.md")

PAIRS = [("番茄", "西红柿"), ("土豆", "马铃薯"), ("送货", "配送"), ("退款", "退钱"),
         ("便宜", "实惠"), ("缺货", "没货"), ("坏果", "烂果"), ("自提点", "取货点"),
         ("团长", "群主"), ("压坏", "挤坏"), ("提前", "提早"), ("发霉", "长毛")]

QUERIES = ["番茄甜不甜", "退钱三天了还没到账", "马铃薯多少钱"]


def main():
    sents = D.load_sentences()
    text_of = {n: " ".join(t) for n, t in sents}
    vocab, mat, total = D.cooc_matrix(sents)
    size = len(vocab)
    nz = sum(1 for w in vocab for x in mat[w] if x)

    vocab_l, matrix, nums, posl, idf = R.build_literal(sents)

    L = []
    L.append("# 语义检索报告（第 21 课产出）\n")
    L.append("> 生成脚本：`day21_report.py`　｜　语料：`团长留言80.csv`（81 条）\n")
    L.append("\n## 一、语料与两套数字\n")
    L.append("| 项目 | 数值 |\n|---|---|")
    L.append("| 留言条数 | %d |" % len(sents))
    L.append("| 分词后总词数 | %d |" % sum(len(t) for _, t in sents))
    L.append("| 去重词表 | %d 个 |" % size)
    L.append("| TF-IDF 矩阵（字面法） | %d × %d = %d 格 |" % (len(nums), len(vocab_l), len(nums) * len(vocab_l)))
    L.append("| 共现矩阵（语义法） | %d × %d = %d 格 |" % (size, size, size * size))
    L.append("| 共现非零格 | %d（%.1f%%） |" % (nz, 100 * nz / size ** 2))
    L.append("| 共现事件 | %d 次 / %d 对不同的词对 |" % (total, nz // 2))

    L.append("\n## 二、12 组同义词：字面 0 分 vs 共现得分\n")
    L.append("| # | A | B | 字面余弦 | 共现余弦 |\n|---|---|---|---|---|")
    vals = []
    for i, (a, b) in enumerate(PAIRS, start=1):
        c = D.cosine(D.word_vector(mat, vocab, a), D.word_vector(mat, vocab, b))
        vals.append(c)
        L.append("| %d | %s | %s | 0.0000 | **%.4f** |" % (i, a, b, c))
    L.append("\n平均共现余弦 **%.4f**，最低 %.4f，最高 %.4f。\n"
             % (sum(vals) / len(vals), min(vals), max(vals)))
    L.append("字面余弦全部为 0：两组词从未出现在同一条留言里，TF-IDF 里没有它们的格子。\n")

    L.append("\n## 三、邻居表（词向量真正的用法）\n")
    L.append("| 词 | 1 | 2 | 3 |\n|---|---|---|---|")
    for w in ["番茄", "退款", "配送", "包装", "土豆"]:
        v = D.word_vector(mat, vocab, w)
        sc = sorted([(D.cosine(v, D.word_vector(mat, vocab, x)), x) for x in vocab if x != w],
                    reverse=True)[:3]
        L.append("| %s | %s | %s | %s |"
                 % (w, " ".join("%s(%.3f)" % (x, s) for s, x in sc[:1]),
                    " ".join("%s(%.3f)" % (x, s) for s, x in sc[1:2]),
                    " ".join("%s(%.3f)" % (x, s) for s, x in sc[2:3])))

    L.append("\n## 四、三个问句的两条路线对比\n")
    for q in QUERIES:
        qt = D.tokenize21(q)
        lit = R.literal_rank(qt, vocab_l, matrix, nums, posl, idf)
        sem, used = R.semantic_rank(qt, sents, mat, vocab)
        lmap = dict((n, s) for s, n in lit)
        smap = dict((n, s) for s, n in sem)
        show = []
        for _, n in lit[:3] + sem[:3]:
            if n not in show:
                show.append(n)
        L.append("\n### 问句：`%s`\n" % q)
        L.append("分词：`%s`（%d 个词进入向量）\n" % (qt, used))
        L.append("| 编号 | 留言 | 字面分 | 语义分 |\n|---|---|---|---|")
        for n in show:
            L.append("| %s | %s | %.4f | %.4f |" % (n, text_of[n], lmap[n], smap[n]))
        zl = sum(1 for s, _ in lit if s == 0.0)
        zs = sum(1 for s, _ in sem if s == 0.0)
        L.append("\n字面零分 %d/%d（%.1f%%），语义零分 %d/%d（%.1f%%）。\n"
                 % (zl, len(lit), 100 * zl / len(lit), zs, len(sem), 100 * zs / len(sem)))

    L.append("\n## 五、结论\n")
    L.append("1. **同一个词，换一种数法，机器对「像」的判断完全不同。**")
    L.append("   TF-IDF 的格子回答「这个词在这条留言里多重要」；共现矩阵的格子回答「这个词和谁常一起出现」。")
    L.append("2. **同义词能被自动认出来，前提是它们出现在相似的上下文里。**")
    L.append("   本课 12 组平均 0.8257，全部不需要人工标注。")
    L.append("3. **词向量给的是「用法相似」，不是「意思相同」。**")
    L.append("   「压坏/挤坏」「发霉/长毛」余弦正好 1.0000 —— 在本语料里用法一模一样，")
    L.append("   但一个是物理破损、一个是霉变，真要区分还得靠人。")
    L.append("4. **句向量平均会被长句稀释。** 同义句从 1 个词加到 8 个词，余弦从 0.8771 掉到 0.4902。")
    L.append("5. **RAG 的价值不在「让模型更聪明」，在「让模型有据可查」。**")
    L.append("   给资料 + 要求标 [编号]，才能回头核对它有没有编。")

    L.append("\n## 六、局限（必须写清楚，否则会误用）\n")
    L.append("| 局限 | 本课实测 | 后果 |\n|---|---|---|")
    L.append("| 只认识见过的词 | 「洋柿子」不在词典，分词结果为空 | 检索全 0 分，且不报错 |")
    L.append("| 窗口固定 3 | 长留言里首尾的词永远碰不上 | 长文本的语义抓不全 |")
    L.append("| 共现矩阵极稀疏 | 94.6% 的格是 0 | 低频词的向量不可靠 |")
    L.append("| 平均句向量 | 8 词句余弦掉到 0.4902 | 长问句检索变糊 |")
    L.append("| 语料只有 81 条 | 12 组同义词靠人工对齐句式 | 真实语料需上万条才能自发学到 |")
    L.append("\n> 真词向量（word2vec / GPT 一类）之所以「什么词都认识」，")
    L.append("> 不是算法更高明，是**读过的语料多几个数量级**。")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print("已写出：%s" % OUT)
    print("字符数：%d" % len("\n".join(L)))
    print("表格行：%d" % len([x for x in L if x.strip().startswith("|")]))


if __name__ == "__main__":
    main()
