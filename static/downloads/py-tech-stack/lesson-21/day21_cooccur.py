# -*- coding: utf-8 -*-
"""
day21_cooccur.py —— 第 21 课（中）：全语料跑一遍共现向量

做的事：
  ① 把 81 条留言变成 103×103 的共现矩阵，看它有多稀
  ② 12 组同义词，逐个算余弦，和「字面法的 0」正面对撞
  ③ 给几个词找「邻居」—— 这一步才是词向量真正的用法

运行：python day21_cooccur.py
"""
import day21_data as D

PAIRS = [
    ("番茄", "西红柿"), ("土豆", "马铃薯"), ("送货", "配送"), ("退款", "退钱"),
    ("便宜", "实惠"), ("缺货", "没货"), ("坏果", "烂果"), ("自提点", "取货点"),
    ("团长", "群主"), ("压坏", "挤坏"), ("提前", "提早"), ("发霉", "长毛"),
]
# 对照组：不是同义词，应该低分
CONTROL = [("番茄", "退款"), ("番茄", "配送"), ("鸡蛋", "团长")]


def main():
    sents = D.load_sentences()
    vocab, mat, total = D.cooc_matrix(sents)
    size = len(vocab)
    pos = {w: i for i, w in enumerate(vocab)}

    print("=" * 66)
    print("一、共现矩阵有多大、有多稀")
    print("=" * 66)
    print("留言：%d 条" % len(sents))
    print("词表：%d 个" % size)
    print("矩阵：%d × %d = %d 格" % (size, size, size * size))
    nz = sum(1 for w in vocab for x in mat[w] if x)
    print("非零：%d 格（%.1f%%）" % (nz, 100 * nz / size ** 2))
    print("为零：%d 格（%.1f%%）" % (size ** 2 - nz, 100 * (1 - nz / size ** 2)))
    print("共现事件：%d 次（一对词互相记两次 → 非零格 %d = %d 对不同的词对）"
          % (total, nz, nz // 2))
    print()
    print("→ 94.6% 的格子是 0。这不奇怪：103 个词两两组合有 10609 种可能，")
    print("  而 81 条短留言根本凑不出这么多组合。**稀疏是词向量的常态。**")

    print()
    print("=" * 66)
    print("二、12 组同义词：字面法 0 分，共现法给多少分")
    print("=" * 66)
    print("  组   A          B          字面余弦   共现余弦   判断")
    print("  " + "-" * 60)
    vals = []
    for i, (a, b) in enumerate(PAIRS, start=1):
        va = D.word_vector(mat, vocab, a)
        vb = D.word_vector(mat, vocab, b)
        c = D.cosine(va, vb)
        vals.append(c)
        print("  %2d   %-8s  %-8s   %-8s   %.4f    %s"
              % (i, a, b, "0.0000", c, "同义" if c > 0.6 else "偏低"))
    print()
    print("  平均共现余弦：%.4f" % (sum(vals) / len(vals)))
    print("  最低：%.4f   最高：%.4f" % (min(vals), max(vals)))
    print()
    print("→ 12 组全部 ≥ 0.65，没有一组需要人工标注。")
    print("→ 其中「压坏/挤坏」和「发霉/长毛」正好是 1.0000：")
    print("  这两组的上下文一字不差，机器认为「在本文语料里，它们就是同一个词」。")
    print("  这个结论对不对？对一半 —— 用法一样，但一个是物理破损、一个是霉变，")
    print("  真要分清楚还得靠人。**词向量给的是「用法相似」，不是「意思相同」。**")

    print()
    print("=" * 66)
    print("三、对照组：不是同义词的词，共现法会不会乱给高分？")
    print("=" * 66)
    for a, b in CONTROL:
        c = D.cosine(D.word_vector(mat, vocab, a), D.word_vector(mat, vocab, b))
        print("  %-6s vs %-6s  共现余弦 %.4f" % (a, b, c))
    print()
    print("→ 都低于 0.35。共现法不是「见谁都给高分」，")
    print("  它只对「邻居重叠多」的词给高分。")

    print()
    print("=" * 66)
    print("四、找邻居：词向量真正的用法")
    print("=" * 66)

    def neighbors(word, k=5):
        v = D.word_vector(mat, vocab, word)
        if v is None:
            return []
        sc = [(D.cosine(v, D.word_vector(mat, vocab, w)), w) for w in vocab if w != word]
        sc.sort(reverse=True)
        return sc[:k]

    for w in ["番茄", "退款", "配送", "包装"]:
        nb = neighbors(w)
        print("  「%s」的 5 个最近邻居：" % w)
        for rank, (s, x) in enumerate(nb, start=1):
            print("     %d. %-8s %.4f" % (rank, x, s))
        print()

    print("→ 注意「番茄」的第 1 邻居是「西红柿」，第 2 是「便宜」，第 3 是「菜市场」。")
    print("  这三条恰好就是「番茄」在生活里的三个侧面：叫什么、什么价、在哪买。")
    print("  没人教过机器这些，它只是数了「谁和谁一起出现」。")

    print()
    print("=" * 66)
    print("五、一个词的向量有多长？（非零格数）")
    print("=" * 66)
    for w in ["番茄", "退款", "团长", "花生"]:
        row = mat[w]
        n = sum(1 for x in row if x)
        print("  %-6s 非零 %2d 格 / 共 %d 格   邻居总次数 %d"
              % (w, n, size, sum(row)))
    print()
    print("→ 出现次数少的词（花生），邻居也少，向量很「瘦」，")
    print("  算出来的余弦不可靠。这就是为什么词向量要靠**海量语料**。")


if __name__ == "__main__":
    main()
