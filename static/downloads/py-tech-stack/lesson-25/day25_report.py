# -*- coding: utf-8 -*-
"""
day25_report.py —— 把本课所有实测数字整理成一份 Markdown 报告

为什么要写报告：这些数字散在 6 个脚本的输出里，过两周就找不到了。
报告是「结论的存档」，以后想引用「残差到底提了多少敏感度」，翻这一页就够。

输出：code/Transformer骨架报告.md
运行：python day25_report.py
"""
import random

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()
OUT = "Transformer骨架报告.md"

L = []
L.append("# Transformer 骨架 · 实测报告")
L.append("")
L.append("> 第 25 课配套报告。所有数字由 `day25_*.py` 在本机实跑得出（Python 3.13.14，纯标准库）。")
L.append("> 语料：40 条标注留言（训练 30 / 测试 10）；词向量：103 词 × 16 维（第 23 课 Skip-gram）。")
L.append("")

L.append("## 1. 一个 block 的配置与参数量")
L.append("")
L.append("| 项目 | 数值 |")
L.append("|---|---|")
L.append("| 词向量维度 dim | %d |" % T.DIM)
L.append("| 前馈中间层 d_ff | %d（4 倍） |" % T.D_FF)
L.append("| 注意力参数（Wq/Wk/Wv/Wo） | %d |" % (4 * T.DIM * T.DIM))
ffn = T.DIM * T.D_FF + T.D_FF + T.D_FF * T.DIM + T.DIM
L.append("| 前馈参数（W1/b1/W2/b2） | %d（%.1f%%） |" % (ffn, 100.0 * ffn / T.count_params(P)))
L.append("| 单 block 合计 | %d |" % T.count_params(P))
L.append("")

L.append("## 2. 四个零件的证据")
L.append("")
L.append("| 零件 | 解决的问题 | 实测证据 |")
L.append("|---|---|---|")
L.append("| 位置编码 | 注意力对词序不敏感 | 同一词不同座位余弦 0.8344~0.9509；但句级被平均抹掉（打乱后仍 0.9997） |")
L.append("| 残差 | 深了训不动（梯度消失） | 8 层敏感度：无残差 0.0011（剩 0.6%），有残差 0.0314（剩 19%） |")
L.append("| 归一化 | 数值跑飞 / softmax 饱和 | 无 LN 时 16 层长度涨到 2,029,662（输入的近 100 万倍）；×50 后 softmax 变 0/0/1/0 |")
L.append("| 前馈 | 注意力只能搬运凸组合 | 去掉 ReLU 后两层严格等价于一层（最大差 2.2e-16） |")
L.append("")

L.append("## 3. 位置编码：三条数学性质（实测）")
L.append("")
pe = T.pe_table(50)
L.append("| 性质 | 实测 |")
L.append("|---|---|")
L.append("| 每个座位长度恒为 √8 | 座位 0/1/7/23/49 全部 2.828427（误差 0.00e+00） |")
L.append("| 点积只跟距离有关 | (0,1) 与 (5,6) 点积都是 2.543，距离 8 时降到 −0.66 |")
L.append("| 座位 i+1 可由固定旋转得到 | 50 个座位逐个推，最大误差 %.2e |" % T.pe_rotate_error())
L.append("| 弧度不是角度 | sin(1) = 0.841471（1 弧度 = 57.3 度） |")
L.append("")

L.append("## 4. 位置编码为什么「加了像没加」")
L.append("")
L.append("平均收口时：`平均(v + PE) = 平均(v) + 平均(PE)`，后半只跟「用了哪几个座位」有关，")
L.append("跟「谁坐哪」无关 → 位置信息被精确抵消。")
L.append("")
L.append("| 口径 | 打乱词序后的平均余弦 |")
L.append("|---|---|")
L.append("| 无位置编码 + 平均池化 | 1.000000 |")
L.append("| 有位置编码 + 平均池化 | 0.999762 |")
L.append("| 有位置编码 + 注意力池化 | 0.992347 |")
L.append("")
L.append("结论：位置编码要求后面保留「逐位置」的向量；一旦整句平均成一个点，它必然被抹掉。")
L.append("真实做法是保留 n×d 矩阵、用 [CLS] 位、或让池化也参与训练。")
L.append("")

L.append("## 5. 残差与归一化：堆层行为")
L.append("")
L.append("| 层数 | 无残差 长度 | 有残差 长度（无 LN） | 无残差 敏感度 | 有残差 敏感度 |")
L.append("|---|---|---|---|---|")
X0 = [space[w] for w in ["包装", "苹果", "压坏", "团长"]]


def sens(layers, use_res):
    base, _ = T.stack(X0, P, layers, use_pe=True, use_res=use_res)
    b = A.mean_vec(base)
    tot = 0.0
    for d in range(T.DIM):
        X2 = [list(x) for x in X0]
        X2[0][d] += 1e-3
        z2, _ = T.stack(X2, P, layers, use_pe=True, use_res=use_res)
        tot += A.norm([a - c for a, c in zip(A.mean_vec(z2), b)]) / 1e-3
    return tot / T.DIM


for layers in (1, 2, 4, 8, 16):
    z0, _ = T.stack(X0, P, layers, use_pe=True, use_res=False, use_ln=False)
    z1, _ = T.stack(X0, P, layers, use_pe=True, use_res=True, use_ln=False)
    L.append("| %d | %.4f | %.4f | %.6f | %.6f |"
             % (layers, T.mean_norm(z0), T.mean_norm(z1), sens(layers, False), sens(layers, True)))
L.append("")
L.append("读法：无残差会慢慢缩水（3.37→2.27）；有残差会雪球式放大（8.86→2,029,662），必须配归一化。")
L.append("敏感度 = 「输入动 0.001，输出挪多远 ÷ 0.001」，是梯度的直观版。")
L.append("")

L.append("## 6. 准确率对比（留一法 40 条）")
L.append("")
L.append("| 做法 | 准确率 | 说明 |")
L.append("|---|---|---|")
L.append("| 第 23 课 平均池化 + 最近质心 | 26 / 40 = 65.0% | 每个词各占 1/n |")
L.append("| 第 24 课 注意力池化 + 最近质心 | 32 / 40 = 80.0% | 本课最高 |")
L.append("| 第 25 课 block（随机权重）+ 最近质心 | 24 / 40 = 60.0% | 结构对、权重没训 |")
L.append("| 第 25 课 block + 训练过的线性头 | 27 / 40 = 67.5% | 只训最后 34 个参数 |")
L.append("| 第 25 课 block + 训练过的两层头 | 20 / 40 = 50.0% | 154 参数 / 39 样本，过拟合 |")
L.append("")

L.append("## 7. 调参扫描（每行只动一个旋钮）")
L.append("")
L.append("| 旋钮 | 取值 → 准确率 | 结论 |")
L.append("|---|---|---|")
L.append("| d_ff | 8/16/32/64/128 → 26/27/25/24/25 | 与宽度无关，随机波动 |")
L.append("| 层数 | 1/2/3/4/8 → 24/21/24/26/26 | 与深度无关，8 层不崩即达标 |")
L.append("| alpha | 0/0.5/1/2/4 → 24/24/24/24/23 | 位置编码对准确率无影响 |")
L.append("| 温度 | 2/1/0.5/0.2/0.1 → 24/24/24/24/24 | 分数差太小，温度翻不出花 |")
L.append("| 拆零件 | 去 PE +0 / 去残差 +7 / 去 LN +2 / 去 FFN +1 | 全部随机波动，无可辨识方向 |")
L.append("")

L.append("## 8. 结论")
L.append("")
L.append("1. 四个零件的**机制**都能被实测证明（见第 2 节），这部分是硬的。")
L.append("2. 但它们**拼起来对这个 40 条语料的分类准确率没有帮助** —— 瓶颈在语料规模和权重训练，不在结构。")
L.append("3. 「结构是潜力，训练是兑现」。第 24 课那个简单做法（32/40）赢在参数少、方向来自语料。")
L.append("4. 调参前先确认：这个旋钮和要改善的指标，是否在同一条因果链上。")
L.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("已写出：%s" % OUT)
print("行数：%d" % len(L))
print("字符数：%d" % len("\n".join(L)))
