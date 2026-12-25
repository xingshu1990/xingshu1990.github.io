# -*- coding: utf-8 -*-
"""
day17_bow.py —— 第 17 课：词袋模型（Bag of Words）
作用：把一堆句子变成"一排一排的数字"（向量），让电脑能算。
运行：python day17_bow.py
"""
from day17_data import load_docs, build_vocab, make_pos, to_vector


# ---------- 打印一个"看得见的小窗口" ----------
def show_matrix(rows, vocab, max_col=8, max_row=6):
    """矩阵太宽太长，只打印左上角一小块，方便眼睛看"""
    print("行=留言，列=词（只显示前 %d 列、前 %d 行）" % (max_col, max_row))
    head = "%-20s" % "文件名"
    for w in vocab[:max_col]:
        head += "%5s" % w
    print(head)
    print("-" * (len(head) + 8))
    for name, vec in rows[:max_row]:
        line = "%-20s" % name[:20]
        for v in vec[:max_col]:
            line += "%5d" % v
        print(line)


def main():
    # ===== 第一部分：三个小句子，先手算 =====
    print("=" * 64)
    print("一、最小例子：3 句话，按「字」切，先看清原理")
    print("=" * 64)
    sents = ["我要退款", "苹果坏了要退款", "苹果很新鲜"]
    print("句子：", sents)

    docs = [list(s) for s in sents]       # 中文没空格，这里按单字切，只为看清原理
    vocab = build_vocab(docs)
    pos = make_pos(vocab)
    print("词典：", vocab)
    print("共 %d 列（词典里几个词，向量就有几位）" % len(vocab))
    print()
    for s, tokens in zip(sents, docs):
        vec = to_vector(tokens, pos, len(vocab))
        print("  %-8s → %s" % (s, vec))
    print()
    print("怎么读这一排数字：'款' 排在第 7 列，第 1 句的第 7 格是 1 → 说明第 1 句含 '款'。")
    print("第 2 句 '苹果坏了要退款' 有 6 个字，所以有 6 个位置是 1，其余全 0。")
    print()
    print("注意：这里丢了语序——'我打你' 和 '你打我' 会变成同一排数字。")
    print("这就是'词袋'（bag of words）的由来：词被扔进袋子，顺序不管了。")

    # ===== 第二部分：真实留言 =====
    print()
    print("=" * 64)
    print("二、真实数据：12 条客服留言")
    print("=" * 64)
    pairs = load_docs()
    docs = [tokens for _, tokens in pairs]
    vocab = build_vocab(docs)
    pos = make_pos(vocab)

    print("留言条数：%d" % len(docs))
    print("词典大小：%d 个词（= 矩阵的列数）" % len(vocab))
    print("矩阵形状：%d 行 × %d 列 = %d 个格子" % (len(docs), len(vocab), len(docs) * len(vocab)))
    print()
    print("词典全貌：")
    print("  " + " ".join(vocab))
    print()

    rows = [(pairs[i][0], to_vector(docs[i], pos, len(vocab))) for i in range(len(docs))]
    show_matrix(rows, vocab)

    # 统计"0 的比例"——稀疏度
    total = len(docs) * len(vocab)
    zeros = sum(v.count(0) for _, v in rows)
    print()
    print("零的个数：%d / %d = %.1f%%" % (zeros, total, zeros / total * 100))
    print("这种「大部分是 0」的表格，专业叫法：稀疏矩阵（sparse matrix）。")
    print("真实场景几万条留言 × 几万个词，99% 以上都是 0，所以工业界有专门的稀疏存储格式。")


if __name__ == "__main__":
    main()
