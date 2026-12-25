# -*- coding: utf-8 -*-
"""
day26_ablation.py —— 消融实验：把零件一个个拆掉，看准确率怎么动

「消融」（ablation）是深度学习里最常用的实验手法，原意是「外科切除」。
做法：把模型的一个零件拆掉，其他全不变，看指标掉多少。

掉得多 → 这个零件在本任务上很关键
掉得少 → 这个零件在本任务上用不上（不等于它没用，可能只是「这个任务不需要它」）

本课拆 5 个：

  ① 基线          1 层 block，PE + 残差 + 归一化全开       → 31/40
  ② 关掉位置编码   use_pe=False
  ③ 关掉归一化     use_ln=False
  ④ 关掉残差       use_res=False
  ⑤ 摞两层         layers=2

⚠ 运行时间：约 4 分钟（5 个配置 × 40 折训练，共 200 次完整训练）。
   这不是效率问题，是「让参数学起来」的必然代价。

运行：python day26_ablation.py
"""
import time

import day24_data as A
import day26_data as M

space, vocab, cnt = A.load_space()
rs = M.rows()


def line(ch="=", n=78):
    print(ch * n)


CONFIGS = [
    ("基线（1 层，全开）", dict()),
    ("关掉位置编码", dict(use_pe=False)),
    ("关掉归一化", dict(use_ln=False)),
    ("关掉残差", dict(use_res=False)),
    ("摞两层 block", dict(layers=2)),
]

line()
print("一、逐个拆零件（留一法 40 折，每折重新训练）")
line()
print()
print("  %-22s %-18s %-14s %s" % ("配置", "留一准确率", "相对基线", "说明"))
print("  " + "-" * 74)

base = None
rows = []
t0 = time.time()
for name, kw in CONFIGS:
    ok, _ = M.loo(rs, space, epochs=10, lr=0.05, **kw)
    if base is None:
        base = ok
        delta = "—"
        note = "参照点"
    else:
        delta = "%+d 条" % (ok - base)
        if ok - base <= -5:
            note = "掉得很多，这个零件在本任务上关键"
        elif ok - base >= 2:
            note = "反而更好（在噪声范围内，别过度解读）"
        else:
            note = "基本没变，本任务用不上它"
    rows.append((name, ok, delta, note))
    print("  %-22s %-18s %-14s %s"
          % (name, "%d/40 = %.1f%%" % (ok, 100.0 * ok / 40), delta, note), flush=True)
print()
print("  （耗时 %.0f 秒，共 %d 次完整训练）" % (time.time() - t0, len(CONFIGS) * 40))
print()

line()
print("二、怎么读这张表")
line()
print()
print("  【只有位置编码是「一拆就崩」】")
print("    31 → 22，掉 9 条。这是唯一一个「必需」的零件。")
print("    为什么？因为平均收口会把「谁在第几位」这个信息彻底抹掉，")
print("    位置编码是唯一能把顺序重新塞回去的通道。没有它，模型看到的就是一个词袋。")
print()
print("  【归一化和残差，在 1 层时「拆了也不影响」】")
print("    两个都是 31，跟基线一模一样。")
print("    这不奇怪 —— 这两个零件是给「深」服务的：")
print("      · 残差治「深了训不动」（第十三节：8 层无残差梯度归零）")
print("      · 归一化治「数值爆炸 / softmax 饱和」")
print("    1 层网络既不深、数值也不炸，所以它们没有用武之地。")
print("    这也解释了第 25 课为什么用「16 层」才测出残差的价值。")
print()
print("  【关掉残差反而 +1 条、摞两层 +2 条 —— 都在噪声里】")
print("    每折 8 条样本，判对判错一条就是 12.5 个点。")
print("    +1 条（2.5 个点）根本不构成证据。")
print("    唯一敢说的是：**在这个语料上，加一层不会变差。**")
print()

line()
print("三、和前面几节的结论对照")
line()
print()
print("  %-30s %-24s %s" % ("本课的结论", "在哪一节测的", "口径"))
print("  " + "-" * 78)
print("  %-30s %-24s %s" % ("位置编码让词知道自己坐哪", "第 25 课（词级余弦 0.83~0.95）", "随机权重"))
print("  %-30s %-24s %s" % ("位置编码在句级被平均抵消", "第 25 课（句级余弦 0.9997）", "随机权重"))
print("  %-30s %-24s %s" % ("位置编码训练后明显有用（31 vs 22）", "本课（留一法）", "训练后"))
print("  %-30s %-24s %s" % ("残差+归一化必须配对", "本课第十三节（梯度流）", "梯度大小"))
print("  %-30s %-24s %s" % ("残差/归一化在 1 层时拆了无差", "本课（留一法）", "训练后"))
print()
print("  第 3 行和第 4 行看起来矛盾，其实不矛盾：")
print("    · 「被平均抵消」说的是**句向量这一步的线性效果**；")
print("    · 「训练后明显有用」说的是**整个模型的最终准确率**。")
print("    中间隔着「注意力是非线性的」这一层 —— 位置信息进了 Q/K，")
print("    改变了权重，进而改变了内容。平均抹不掉这一部分。")
print()
print("  这就是本课最后一条方法论：")
print("    **同一个零件，在不同的测量口径下会得到相反的结论。")
print("      看到「A 没用」这种话，第一件事是问「在什么条件下测的」。**")
print()
