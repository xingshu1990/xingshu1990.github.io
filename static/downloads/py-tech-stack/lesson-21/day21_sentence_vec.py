# -*- coding: utf-8 -*-
"""
day21_sentence_vec.py —— 第 21 课（中）：从「词向量」到「句向量」

三个实验：
  ① 一条留言的句向量到底怎么算出来的（逐步打印）
  ② 句子越长，余弦越低？—— 稀释实验
  ③ 求和 vs 平均，对余弦有没有影响？（预期有，实测无）

运行：python day21_sentence_vec.py
"""
import day21_data as D


def main():
    sents = D.load_sentences()
    vocab, mat, _ = D.cooc_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}

    print("=" * 66)
    print("一、一条留言的句向量：词向量加起来，再除以词数")
    print("=" * 66)
    target = "007"
    toks = next(t for n, t in sents if n == target)
    print("留言 %s：%s" % (target, " ".join(toks)))
    print()
    acc = [0.0] * len(vocab)
    for w in toks:
        v = D.word_vector(mat, vocab, w)
        nz = [(vocab[i], int(x)) for i, x in enumerate(v) if x]
        print("  %-6s 非零 %d 格：%s" % (w, len(nz), nz))
        for i, x in enumerate(v):
            acc[i] += x
    avg = [x / len(toks) for x in acc]
    print()
    print("  相加后非零 %d 格，除以 %d 之后最大值 %.4f"
          % (sum(1 for x in acc if x), len(toks), max(avg)))
    print("  → 一条留言最后被压成「一排 103 个数」。")
    print("  → 这排数的每一格，含义是「这条留言里的词，平均下来和某个词有多熟」。")

    print()
    print("=" * 66)
    print("二、稀释实验：句子越长，余弦会掉吗？")
    print("=" * 66)
    q = ["番茄"]
    qv, _ = D.sentence_vector(q, mat, vocab, skip_oov=True)
    print("问句：番茄")
    print()
    print("  句子                                      词数   与「番茄」的余弦")
    print("  " + "-" * 62)
    cases = [
        ["西红柿"],
        ["西红柿", "新鲜"],
        ["西红柿", "新鲜", "便宜"],
        ["西红柿", "新鲜", "便宜", "到货"],
        ["西红柿", "新鲜", "便宜", "到货", "慢"],
        ["西红柿", "新鲜", "便宜", "到货", "慢", "白跑", "一趟", "失望"],
    ]
    for toks in cases:
        sv, used = D.sentence_vector(toks, mat, vocab, skip_oov=True)
        c = D.cosine(qv, sv)
        print("  %-40s %2d    %.4f" % (" ".join(toks), len(toks), c))
    print()
    print("→ 词数从 1 涨到 8，余弦从 0.8771 掉到 0.4902，掉了 44%。")
    print("→ 注意第 4 行和第 5 行**一模一样**：因为「慢」这个词在本语料里从没出现过，")
    print("  被 skip_oov 静默跳过了。屏幕上没有任何提示 —— 这就是「静默失败」。")
    print("→ 掉分的原因不是「不相关」，是**平均把方向摊平了**：")
    print("  每加一个和「番茄」没关系的词，那部分方向就多一份噪声。")
    print("→ 这是「词向量平均」这条路线的根本缺陷。")
    print("  后面讲的真句向量模型（BERT 一类）就是为了解决这个问题。")

    print()
    print("=" * 66)
    print("三、求和 vs 平均：对余弦有影响吗？（先猜，再看）")
    print("=" * 66)
    toks = ["西红柿", "新鲜", "便宜", "到货"]
    total = [0.0] * len(vocab)
    for w in toks:
        for i, x in enumerate(D.word_vector(mat, vocab, w)):
            total[i] += x
    mean = [x / len(toks) for x in total]
    c_sum = D.cosine(qv, total)
    c_mean = D.cosine(qv, mean)
    print("  求和向量：|v| = %.6f   余弦 = %.16f" % (D.norm(total), c_sum))
    print("  平均向量：|v| = %.6f   余弦 = %.16f" % (D.norm(mean), c_mean))
    print("  差值：%.2e" % abs(c_sum - c_mean))
    print()
    print("→ 一模一样。因为余弦的公式里长度在分母，**除不除都被约掉了**。")
    print("→ 所以「平均」在余弦这套算法里其实是白除的。那为什么还除？")
    print("   ① 换成欧氏距离时，长度就有意义了，不除会偏向长句；")
    print("   ② 要把「相似度」和别的分数（比如价格、时间）加权相加时，")
    print("      量纲要统一，不除会失控。")
    print("→ 记住这个反直觉：**你以为是「平均」在起作用，其实起作用的是「方向」。**")

    print()
    print("=" * 66)
    print("四、空向量的坑：整句都是生词会怎样")
    print("=" * 66)
    for qq in ["洋柿子咋样", "洋柿子", "番茄咋样"]:
        toks = D.tokenize21(qq)
        v, used = D.sentence_vector(toks, mat, vocab, skip_oov=True)
        print("  「%s」→ 分词 %s → 用上 %d 个词 → |v| = %.4f"
              % (qq, toks, used, D.norm(v)))
    print()
    print("→ 「洋柿子咋样」分词结果是空列表：词典里没有这个词，单字又被过滤。")
    print("→ 句向量全 0，和任何句子的余弦都是 0.0000 —— 检索彻底失效，且**不报错**。")
    print("→ 这是本课最危险的坑：程序照跑，结果全错，屏幕上没有任何红字。")


if __name__ == "__main__":
    main()
