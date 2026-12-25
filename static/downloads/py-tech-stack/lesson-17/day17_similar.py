# -*- coding: utf-8 -*-
"""
day17_similar.py —— 第 17 课：用向量算"两条留言有多像"（余弦相似度）+ 情感打分打底
运行：python day17_similar.py
"""
import math
from day17_data import load_docs, build_vocab, doc_freq, compute_idf, make_pos, to_vector
from day17_tfidf import compute_tf, compute_tfidf


# ---------- 1. 向量三件套：点积、长度、夹角余弦 ----------
def dot(a, b):
    """点积：对应位置相乘，再全部加起来"""
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    """长度（模）：每个数平方 → 加起来 → 开根号"""
    return math.sqrt(sum(x * x for x in a))


def cosine(a, b):
    """余弦相似度 = 点积 ÷ (长度A × 长度B)，结果一定在 0~1 之间（全是正数时）"""
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return dot(a, b) / (na * nb)


def part1_math_demo():
    print("=" * 66)
    print("一、先用两个 3 位数的手算例子，把公式拆开")
    print("=" * 66)
    a = [3, 1, 0]
    b = [2, 1, 1]
    print("向量 A =", a)
    print("向量 B =", b)
    print()
    print("第 1 步 点积（对应位置相乘再相加）：")
    print("  3×2 + 1×1 + 0×1 = %d + %d + %d = %d" % (3 * 2, 1 * 1, 0 * 1, dot(a, b)))
    print("第 2 步 A 的长度（平方和开根号）：")
    print("  3²+1²+0² = 9+1+0 = 10 → √10 = %.4f" % norm(a))
    print("第 3 步 B 的长度：")
    print("  2²+1²+1² = 4+1+1 = 6 → √6 = %.4f" % norm(b))
    print("第 4 步 相除：")
    print("  %d ÷ (%.4f × %.4f) = %d ÷ %.4f = %.4f" % (dot(a, b), norm(a), norm(b), dot(a, b), norm(a) * norm(b), cosine(a, b)))
    print()
    print("为什么叫「余弦」：这个数正好等于两个向量夹角的余弦值。")
    print("  夹角 0°   → 方向完全一致 → 余弦 = 1.0000（一模一样）")
    print("  夹角 90°  → 完全无关     → 余弦 = 0.0000")
    print("  所以 0~1 就是「像不像」的分数，越大越像。")


def main():
    part1_math_demo()

    pairs = load_docs()
    names = [n for n, _ in pairs]
    docs = [t for _, t in pairs]
    vocab = build_vocab(docs)
    pos = make_pos(vocab)
    df = doc_freq(docs)
    idf = compute_idf(df, len(docs))

    # 每条留言的 TF-IDF 向量（用 TF-IDF 比用原始词频更公平）
    vectors = []
    for t in docs:
        row = compute_tfidf(compute_tf(t), idf)
        vectors.append([row.get(w, 0.0) for w in vocab])

    print()
    print("=" * 66)
    print("二、12 条留言两两比一遍（共 %d 对）" % (len(docs) * (len(docs) - 1) // 2))
    print("=" * 66)
    sims = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            sims.append((cosine(vectors[i], vectors[j]), i, j))
    sims.sort(reverse=True)

    print("最像的 3 对：")
    for s, i, j in sims[:3]:
        print("  %.4f  %s  ×  %s" % (s, names[i][:16], names[j][:16]))
    print()
    print("最不像的 3 对（分数 0 表示一个共同的词都没有）：")
    for s, i, j in sims[-3:]:
        print("  %.4f  %s  ×  %s" % (s, names[i][:16], names[j][:16]))

    # ---------- 手算最像的那一对 ----------
    s, i, j = sims[0]
    print()
    print("=" * 66)
    print("三、手算最像的那一对：%s 与 %s" % (names[i], names[j]))
    print("=" * 66)
    va, vb = vectors[i], vectors[j]
    shared = [w for k, w in enumerate(vocab) if va[k] > 0 and vb[k] > 0]
    print("两条共同的词：", shared if shared else "（无）")
    print()
    print("点积的每一项（只有共同的词那一格不是 0）：")
    total = 0.0
    for w in shared:
        k = pos[w]
        prod = va[k] * vb[k]
        total += prod
        print("  %-8s  %.4f × %.4f = %.4f" % (w, va[k], vb[k], prod))
    print("  点积合计 = %.4f" % total)
    print()
    print("A 的长度 = √(各格平方和) = %.4f" % norm(va))
    print("B 的长度 = √(各格平方和) = %.4f" % norm(vb))
    print("余弦 = %.4f ÷ (%.4f × %.4f) = %.4f" % (total, norm(va), norm(vb), cosine(va, vb)))
    print()
    print("注意：这个数不是「概率」，是「相似度」。0.41 的意思不是 41%，而是：")
    print("在 0~1 这把尺子上，它们只有 0.41 那么像。")

    # ---------- 情感打分：为 NLP 情感分类打底 ----------
    print()
    print("=" * 66)
    print("四、情感打分打底：正面词加分，负面词减分")
    print("=" * 66)
    POS = {"新鲜", "很好", "很快", "点赞", "便宜", "服务", "回复", "补发", "提前", "无接触"}
    NEG = {"退款", "坏果", "烂了", "压坏", "缺货", "太慢", "太远", "凉了", "没动静", "质量", "包装"}
    print("正面词表：", "、".join(sorted(POS)))
    print("负面词表：", "、".join(sorted(NEG)))
    print()
    print("%-22s %8s %8s %9s  %s" % ("文件", "正分", "负分", "净分", "判定"))
    print("-" * 60)
    for name, t in zip(names, docs):
        p = sum(idf[w] for w in t if w in POS)      # 加分也按 IDF 加权：稀有的情绪词更值钱
        q = sum(idf[w] for w in t if w in NEG)
        net = p - q
        if net > 0.3:
            label = "正面"
        elif net < -0.3:
            label = "负面"
        else:
            label = "中性"
        print("%-22s %8.4f %8.4f %9.4f  %s" % (name, p, q, net, label))
    print()
    print("这就是最朴素的情感分类：词表 + 权重 + 阈值。")
    print("它的毛病很明显：'不退款了' 会被判成负面，'太好了终于退款' 会被判成负面。")
    print("所以工业界要上机器学习——那正是 NLP 入门第 2 步的事。")


if __name__ == "__main__":
    main()
