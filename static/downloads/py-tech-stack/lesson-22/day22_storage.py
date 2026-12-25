# -*- coding: utf-8 -*-
"""
day22_storage.py —— 算账：为什么「维度 = 词表大小」这条路走不通

第 21 课的向量是 103 维，因为词表里正好 103 个词。
如果词表是 10 万个词呢？向量就是 10 万维。这个文件把这笔账算给你看。

三笔账：
  ① 共现矩阵有多大（N 个词 → N×N 格）
  ② 100 万条向量要多少内存（不同维数、不同精度）
  ③ 量化（把 float32 压成 int8）能省多少，代价是什么

运行：python day22_storage.py
"""
import random

import day22_data as D

# 常见维数：本课语料 / 词袋 / word2vec 常用 / BERT 常用
DIMS = [4, 50, 103, 300, 768]

# 常见语料规模
SIZES = [103, 1000, 10000, 100000]


def mb(nbytes):
    """字节数转成好读的单位"""
    if nbytes >= 1024 ** 3:
        return "%.1f GB" % (nbytes / 1024 ** 3)
    if nbytes >= 1024 ** 2:
        return "%.0f MB" % (nbytes / 1024 ** 2)
    if nbytes >= 1024:
        return "%.0f KB" % (nbytes / 1024)
    return "%d 字节" % nbytes


def main():
    sents, vocab, mat, pos = D.load()
    n = len(vocab)
    nz = sum(1 for w in vocab for x in mat[w] if x)

    print("=" * 78)
    print("第一笔账：共现矩阵有多大（N 个词 → N×N 格）")
    print("=" * 78)
    print("  本课实测：%d 个词 → %d 格，其中非零 %d 格（%.1f%%）"
          % (n, n * n, nz, 100 * nz / (n * n)))
    print()
    print("  %-10s %18s %12s %12s" % ("词表规模", "格子数", "float32 内存", "稀疏后（按 5%）"))
    print("  " + "-" * 58)
    for s in SIZES:
        cells = s * s
        full = cells * 4
        print("  %-10s %18s %12s %12s"
              % ("%d 词" % s, "{:,}".format(cells), mb(full), mb(full * 0.05)))
    print()
    print("  读法：10 万个词的共现矩阵是 %s —— 一张表就把内存吃光，"
          % mb(100000 * 100000 * 4))
    print("        而且这还是「只有 10 万个词」的玩具规模。")
    print("  稀疏存储能救内存，但救不了另一件事：**每条留言的向量长度还是 10 万**，")
    print("  算一次余弦要乘 10 万下。所以必须降维，把「长度」也压下来。")

    print()
    print("=" * 78)
    print("第二笔账：100 万条向量要多少内存（float32，每条 4 字节/维）")
    print("=" * 78)
    print("  %-8s %14s %14s %14s" % ("维数", "float32", "int8 量化", "4bit 量化"))
    print("  " + "-" * 54)
    for d in DIMS:
        base = 1000000 * d * 4
        print("  %-8d %14s %14s %14s"
              % (d, mb(base), mb(base / 4), mb(base / 8)))
    print()
    print("  注意：4 维只占 %s，可它检索已经废了（上一节实测 Top1 一致 0/5）。"
          % mb(1000000 * 4 * 4))
    print("  768 维（BERT 那种）占 %s，这才是真实业务里「必须上向量库」的原因。"
          % mb(1000000 * 768 * 4))

    print()
    print("=" * 78)
    print("第三笔账：量化（float32 → int8）省 75% 内存，代价多大")
    print("=" * 78)

    def quant(v, lo, hi, levels):
        """把每个数压到 0~levels-1 的整数格子里，再还原成小数"""
        span = hi - lo
        if span == 0:
            return list(v)
        step = span / (levels - 1)
        return [lo + round((x - lo) / step) * step for x in v]

    def measure(vectors, tag):
        lo = min(min(v) for v in vectors)
        hi = max(max(v) for v in vectors)
        print("  %s（%d 条 × %d 维，取值范围 %.2f ~ %.2f）"
              % (tag, len(vectors), len(vectors[0]), lo, hi))
        for levels, name, bits in [(65536, "16 位", 16), (256, "8 位", 8), (16, "4 位", 4)]:
            errs = []
            for i in range(len(vectors)):
                for j in range(i + 1, len(vectors)):
                    a = quant(vectors[i], lo, hi, levels)
                    b = quant(vectors[j], lo, hi, levels)
                    errs.append(abs(D.cosine(vectors[i], vectors[j]) - D.cosine(a, b)))
            print("      %-6s 每维 %2d 位 → 余弦平均误差 %.5f，最大 %.5f"
                  % (name, bits, sum(errs) / len(errs), max(errs)))
        print()

    # 第一组：本课的共现向量（数据本来就是 0~4 的整数）
    allv = [D.vec(mat, w) for w in vocab]
    measure(allv, "本课共现向量")

    # 第二组：模拟真实 embedding（小数，取值 0~1）
    rng = random.Random(7)
    fake = [[rng.random() for _ in range(50)] for _ in range(120)]
    measure(fake, "模拟真实 embedding")

    print("  对比两组就懂了：本课的向量本来就是整数，量化几乎不掉分（误差 0.0000x）；")
    print("  真实 embedding 是小数值，8 位量化误差才到 0.00x 级，4 位开始明显掉精度。")
    print("  结论：**int8 存、查询时还原**，省 75% 内存，代价小到可以忽略；")
    print("        再往 4 位压就进入「省内存但开始错」的区间，要看业务能不能接受。")

    print()
    print("=" * 78)
    print("三笔账合起来，本课的结论")
    print("=" * 78)
    print("  1. 维度不能等于词表大小 —— 词表一大，内存和计算同时爆炸。")
    print("  2. 降到 50～300 维，检索质量几乎不掉（实测 Top3 重合 87%）。")
    print("  3. 存的时候还能再压：int8 量化省 75%，误差 0.00x 级。")
    print("  4. 找的时候靠分桶：只算同桶的，倍数≈候选比例，与规模无关。")
    print("  这四条合起来，就是「向量数据库」这门生意的全部底层逻辑。")


if __name__ == "__main__":
    main()
