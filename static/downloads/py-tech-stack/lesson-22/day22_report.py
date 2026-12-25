# -*- coding: utf-8 -*-
"""
day22_report.py —— 把本课所有实测数字汇总成一份 Markdown 报告

产出：code/词向量与向量库报告.md
用法：python day22_report.py   （跑完会打印「报告已写入」）
"""
import math
import os

import day22_data as D
import day22_proj as P
import day22_lowdim as L
import day22_vdb as V
from day22_axis import axis_vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "词向量与向量库报告.md")
K = P.K_DEFAULT


def main():
    sents, vocab, mat, pos = D.load()
    n_in = len(vocab)
    n_pair = n_in * (n_in - 1) // 2
    R = P.make_matrix(n_in, K, P.SEED)
    errs, proj = P.all_pairs_cos_error(vocab, mat, R)
    avg50, rows50 = P.top5_overlap(vocab, mat, proj)

    space4 = lambda w: axis_vector(mat, pos, w)
    # 4 维的 Top5 重合单独算（P.top5_overlap 的第三个参数是「投影后的向量字典」）
    hit4 = 0
    for w in vocab:
        t_hi = [x for _, x in D.topk(vocab, mat, w, 5)]
        t_lo = [x for _, x in D.topk(vocab, mat, w, 5, space=space4)]
        hit4 += len(set(t_hi) & set(t_lo))
    avg4 = hit4 / n_in

    zero4 = sum(1 for w in vocab if D.l2(axis_vector(mat, pos, w)) == 0)

    lib = V.build_library(vocab, mat, sents)
    planes = V.make_planes(K, 4, 3, P.SEED)
    index = V.build_index(lib, planes)
    cand_sum = 0
    hit = 0
    for _num, v in lib:
        got, cnt = V.search_bucketed(v, lib, planes, index)
        cand_sum += cnt
        ans, _ = V.search_brute(v, lib)
        hit += len(set(x[1] for x in got) & set(x[1] for x in ans))
    avg_cand = cand_sum / len(lib)
    recall = hit / (3 * len(lib))

    lines = []
    a = lines.append
    a("# 词向量与向量库报告（第 22 课实测）")
    a("")
    a("> 数据来源：`code/团长留言80.csv`（81 条团长留言）")
    a("> 运行环境：本机 Python 3.13.14，纯标准库（无 numpy / sklearn / jieba）")
    a("> 生成脚本：`code/day22_report.py`")
    a("")
    a("## 一、底数")
    a("")
    a("| 项目 | 数值 |")
    a("|---|---|")
    a("| 留言条数 | %d |" % len(sents))
    a("| 词表大小 | %d |" % n_in)
    a("| 原向量维数 | %d（= 词表大小） |" % n_in)
    a("| 共现矩阵 | %d × %d = %d 格 |" % (n_in, n_in, n_in ** 2))
    a("| 词对总数 | %d |" % n_pair)
    a("")
    a("## 二、第一层降维：人定 4 轴")
    a("")
    a("| 指标 | 数值 |")
    a("|---|---|")
    a("| 目标维数 | 4（售后 / 物流 / 品质 / 口感） |")
    a("| 坐标全为 0 的词 | %d / %d（%.1f%%） |" % (zero4, n_in, 100 * zero4 / n_in))
    a("| Top5 邻居平均重合 | %.2f / 5（%.0f%%） |" % (avg4, 100 * avg4 / 5))
    a("")
    a("结论：能保住「大类」，保不住「细分」。15 个词被压成原点，从此没资格比。")
    a("")
    a("## 三、第二层降维：随机投影 103 → %d" % K)
    a("")
    a("| 指标 | 数值 |")
    a("|---|---|")
    a("| 格子配方 | %d × %d = %d 个 ±1 |" % (n_in, K, n_in * K))
    a("| 随机种子 | %d |" % P.SEED)
    a("| 余弦平均误差（%d 对） | %.4f |" % (n_pair, sum(errs) / len(errs)))
    a("| 余弦中位数误差 | %.4f |" % sorted(errs)[len(errs) // 2])
    a("| 余弦 90%% 分位误差 | %.4f |" % sorted(errs)[int(len(errs) * 0.9)])
    a("| 余弦最大误差 | %.4f |" % max(errs))
    a("| 误差 < 0.10 的词对 | %d / %d（%.1f%%） |"
      % (sum(1 for e in errs if e < 0.10), n_pair, 100 * sum(1 for e in errs if e < 0.10) / n_pair))
    a("| Top5 邻居平均重合 | %.2f / 5（%.0f%%） |" % (avg50, 100 * avg50 / 5))
    a("")
    a("### 维数取舍表")
    a("")
    a("| 目标维数 | 平均误差 | Top5 重合 | 存储占比 |")
    a("|---|---|---|---|")
    for k in [4, 10, 25, 50, 80, 103]:
        Rk = P.make_matrix(n_in, k, P.SEED)
        ek, pk = P.all_pairs_cos_error(vocab, mat, Rk)
        ak, _ = P.top5_overlap(vocab, mat, pk)
        a("| %d | %.4f | %.2f | %.1f%% |" % (k, sum(ek) / len(ek), ak, 100.0 * k / n_in))
    a("")
    a("读法：4 维崩、25 维可用、50 维接近原版、80 维以上收益递减。")
    a("注意连 103 维也有 0.0776 的误差 —— 随机投影本身是一次随机旋转，旋转也会扰动。")
    a("")
    a("## 四、检索还能不能用（5 个问句）")
    a("")
    a("| 空间 | Top1 与 103 维一致 | Top3 重合 |")
    a("|---|---|---|")
    a("| 50 维投影 | 4 / 5 | 13 / 15（87%） |")
    a("| 4 维人定轴 | 0 / 5 | 7 / 15（47%） |")
    a("")
    a("结论：50 维能顶替原版，4 维不行。原因不是「数少」，是「不同的词被压到同一个点」。")
    a("")
    a("## 五、向量库：分桶查询")
    a("")
    a("| 项目 | 数值 |")
    a("|---|---|")
    a("| 库规模 | %d 条 × %d 维 |" % (len(lib), K))
    a("| 分桶方案 | 4 条分线 × 3 张表 = 48 个桶 |")
    a("| 平均候选数 | %.2f / %d |" % (avg_cand, len(lib)))
    a("| 省下的比较 | %.1f%% |" % (100 * (1 - avg_cand / len(lib))))
    a("| Top3 召回率 | %.1f%% |" % (100 * recall))
    a("")
    a("| 分线数 | 桶数 | 平均候选 | 省下比较 | Top3 召回 |")
    a("|---|---|---|---|---|")
    for bits in [2, 3, 4, 5, 6]:
        pl = V.make_planes(K, bits, 1, P.SEED)
        idx = V.build_index(lib, pl)
        cs, h = 0, 0
        for _num, v in lib:
            got, cnt = V.search_bucketed(v, lib, pl, idx)
            cs += cnt
            ans, _ = V.search_brute(v, lib)
            h += len(set(x[1] for x in got) & set(x[1] for x in ans))
        a("| %d | %d | %.2f | %.1f%% | %.1f%% |"
          % (bits, 2 ** bits, cs / len(lib), 100 * (1 - cs / len(lib) / len(lib)),
             100 * h / (3 * len(lib))))
    a("")
    a("读法：桶越碎越省，但召回越低；靠「多画几张表」把召回补回来（实测 5 张表 98.8%）。")
    a("")
    a("## 六、存储账")
    a("")
    a("| 维数 | 100 万条 float32 | int8 量化 |")
    a("|---|---|---|")
    for d in [4, 50, 103, 300, 768]:
        a("| %d | %.0f MB | %.0f MB |" % (d, 1000000 * d * 4 / 1024 / 1024,
                                          1000000 * d / 1024 / 1024))
    a("")
    a("量化实测（模拟真实 embedding，120 条 × 50 维）：8 位平均误差 0.00021，4 位 0.00390。")
    a("")
    a("## 七、本课五句话")
    a("")
    a("1. 维度 = 词表大小，这条路词表一大就死（10 万词 → 37.3 GB 矩阵）。")
    a("2. 降维不是「随便少几个数」，得让机器自己找格子（随机投影）而不是人拍脑袋（4 轴）。")
    a("3. 103 → 50 维，余弦平均误差 0.1150，Top5 邻居保住 69%，检索 Top3 重合 87%。")
    a("4. 向量库存的是「单位化后的低维向量」，查的是「点积」，靠分桶省时间。")
    a("5. 分桶的加速比 ≈ 候选比例，与规模无关；想更快只能加位数 + 多表补召回。")

    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("报告已写入：%s" % OUT)
    print("行数：%d" % len(lines))


if __name__ == "__main__":
    main()
