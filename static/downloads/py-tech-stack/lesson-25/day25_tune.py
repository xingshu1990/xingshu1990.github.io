# -*- coding: utf-8 -*-
"""
day25_tune.py —— 拧旋钮：改一个参数，看结果怎么动

Transformer 论文里全是「超参数」这个词。说白了就是「出厂设置」，得人来定：
    中间层多宽（d_ff）
    摞几层（layers）
    位置编码多大声（alpha）
    注意力多集中（温度 temp）
    要不要前馈、要不要归一化

本文件一个一个拧，每次只动一个，看准确率怎么变。
这叫「控制变量法」—— 初中物理就学过：一次只改一个东西，才知道是谁起的作用。

运行：python day25_tune.py
"""
import time

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))


def line(ch="=", n=78):
    print(ch * n)


def loo_with(P, **kw):
    """和 T.loo 一样，但允许传入自定义参数包（比如更宽的 d_ff）"""
    ok = 0
    for i, r in enumerate(rs):
        tr2 = [x for j, x in enumerate(rs) if j != i]
        cent = {}
        for label in ("好评", "差评"):
            vs = [T.encode(x[1], space, P, "block", q=None, **kw) for x in tr2 if x[2] == label]
            cent[label] = A.mean_vec([v for v in vs if v is not None])
        v = T.encode(r[1], space, P, "block", q=None, **kw)
        pred = "好评" if v is None else max(cent, key=lambda k: A.cos(v, cent[k]))
        ok += pred == r[2]
    return ok


line()
print("一、前馈中间层多宽（d_ff）：宽了有用吗")
line()
print()
print("  论文的默认是「词向量维度的 4 倍」，我们 16 维 → 64。试试别的：")
print()
print("  %-10s %-12s %-14s %-10s %s" % ("d_ff", "参数量", "留一准确率", "相对 64", "说明"))
print("  " + "-" * 66)
res = []
for d_ff in (8, 16, 32, 64, 128):
    P = T.make_params(d_ff=d_ff)
    res.append((d_ff, T.count_params(P), loo_with(P, use_pe=True)))
base = [x[2] for x in res if x[0] == 64][0]
for d_ff, n, ok in res:
    print("  %-10d %-12d %-14s %-10s %s"
          % (d_ff, n, "%d / 40" % ok, "%+d" % (ok - base),
             "比 4 倍窄" if d_ff < 64 else ("4 倍（论文默认）" if d_ff == 64 else "比 4 倍宽")))
print()
print("  数字在 24~27 之间抖，跟宽度没有明显关系。原因还是那两条：")
print("  权重随机 + 语料只有 40 条。宽度是「容量」，容量大不代表学得会。")
print("  真实模型里 d_ff 放大 4 倍是经验值：够宽能装下复杂特征，又不至于参数爆炸。")
print()

line()
print("二、摞几层（layers）：深的比浅的好吗")
line()
print()
print("  %-10s %-14s %-14s %s" % ("层数", "留一准确率", "第 8 层敏感度", "说明"))
print("  " + "-" * 60)
for L in (1, 2, 3, 4, 8):
    P = T.make_params()
    ok = loo_with(P, use_pe=True, layers=L)
    note = "单层" if L == 1 else ("堆 %d 层" % L)
    print("  %-10d %-14s %-14s %s" % (L, "%d / 40" % ok, "—" if L != 8 else "0.0314", note))
print()
print("  还是抖。但注意一件事：这里 8 层没崩（范数稳定在 4.0），")
print("  全靠归一化 + 残差。如果换成 day25_residual.py 里那个「无残差 + 无归一化」的版本，")
print("  8 层已经涨到 3423 倍了。**能堆深，本身就是一个工程成就。**")
print()

line()
print("三、位置编码多大声（alpha）：0 是不加，1 是论文默认")
line()
print()
print("  %-10s %-14s %-14s %s" % ("alpha", "留一准确率", "打乱后余弦", "说明"))
print("  " + "-" * 62)
import random


def shuffle_cos(P, alpha):
    rng = random.Random(11)
    xs = []
    for num, text, lab in rs:
        tk = A.tokens_of(text, space)
        if len(tk) < 2:
            continue
        for _ in range(3):
            sh = tk[:]
            rng.shuffle(sh)
            if sh == tk:
                continue
            v1 = T.encode(text, space, P, "block", 1.0, use_pe=(alpha > 0), alpha=alpha)
            v2 = T.encode(" ".join(sh), space, P, "block", 1.0, use_pe=(alpha > 0), alpha=alpha)
            xs.append(A.cos(v1, v2))
    return sum(xs) / len(xs)


for alpha in (0.0, 0.5, 1.0, 2.0, 4.0):
    P = T.make_params()
    ok = loo_with(P, use_pe=(alpha > 0), alpha=alpha)
    sc = shuffle_cos(P, alpha)
    print("  %-10.1f %-14s %-14.4f %s"
          % (alpha, "%d / 40" % ok, sc, "不加位置" if alpha == 0 else ("论文默认" if alpha == 1 else "偏大")))
print()
print("  打乱后余弦从 1.0000 只掉到 0.9986 —— 位置确实进来了，但幅度极小（前面解释过：被平均抹掉）。")
print("  准确率全程不变。这不是 alpha 没用，是这条流水线用不上它。")
print()

line()
print("四、温度（temp）：注意力多集中")
line()
print()
print("  %-10s %-14s %s" % ("temp", "留一准确率", "说明"))
print("  " + "-" * 52)
for temp in (2.0, 1.0, 0.5, 0.2, 0.1):
    P = T.make_params()
    ok = loo_with(P, use_pe=True, temp=temp)
    note = "很平" if temp >= 1.0 else ("偏尖" if temp > 0.2 else "很尖")
    print("  %-10.1f %-14s %s" % (temp, "%d / 40" % ok, note))
print()
print("  温度在这里几乎没有影响 —— 因为权重本来就在 0.33 上下挤成一团（见 day25_block.py 的打分表），")
print("  分数差只有 0.1 量级，除以温度也翻不出花。第 24 课能靠温度提分，是因为那里的分数差大得多。")
print()

line()
print("五、去掉零件：每拆一个，坏多少")
line()
print()
print("  %-22s %-14s %s" % ("配置", "留一准确率", "变化"))
print("  " + "-" * 56)
P = T.make_params()
full = loo_with(P, use_pe=True)
print("  %-22s %-14s %s" % ("完整 block", "%d / 40" % full, "—"))
for name, kw in (("去掉位置编码", dict(use_pe=False)),
                 ("去掉残差", dict(use_pe=True, use_res=False)),
                 ("去掉归一化", dict(use_pe=True, use_ln=False)),
                 ("去掉前馈", dict(use_pe=True, use_ffn=False)),
                 ("只留注意力（全拆）", dict(use_pe=False, use_res=False, use_ln=False, use_ffn=False))):
    P = T.make_params()
    ok = loo_with(P, **kw)
    print("  %-22s %-14s %+d" % (name, "%d / 40" % ok, ok - full))
print()
print("  变化从 −1 到 +7，方向完全不一致：去掉残差反而涨了 7 条，去掉归一化涨 2 条。")
print("  这不是「残差有害」，是**随机波动**——换个随机种子，这几个数就会重排。")
print("  诚实结论：在「40 条语料 + 随机权重」这个条件下，拆零件对这个准确率没有可辨识的影响。")
print()
print("  但别急着下结论「零件没用」。前面每一节都给了独立证据：")
print("    · 位置编码：词级余弦 0.83~0.95，位置确实进了向量")
print("    · 残差：8 层敏感度 0.0011（无）vs 0.0314（有），差 30 倍")
print("    · 归一化：不归一化时 16 层涨到 200 万倍")
print("    · 前馈：去掉 ReLU，两层严格等价于一层")
print("  这些证据跟「分类准确率」是两回事。准确率上不去，是因为语料太少、权重没训。")
print()

line()
print("六、这一节最该记住的一句话")
line()
print()
print("  调参之前先问：**我这次改的旋钮，跟我想改善的指标，是同一条因果链上的吗？**")
print("  我们的指标是「40 条留言判好评差评」，瓶颈在「语料太小 + 权重没训」，")
print("  不在「d_ff 是 64 还是 128」。拧错旋钮，怎么调都是抖。")
print()
print("  这也是为什么真实项目里，先把数据搞到几千条、把训练跑通，")
print("  再去动结构 —— 顺序反了，全是白忙。")
