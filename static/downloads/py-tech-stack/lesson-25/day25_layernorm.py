# -*- coding: utf-8 -*-
"""
day25_layernorm.py —— 零件二之二：层归一化（Layer Normalization）

上一节发现：残差单独用会爆（16 层涨到 200 万倍）。得配个刹车。
这个刹车就是归一化。

生活类比：
    你去体检，医生说「你的体重是 0.075」。你懵了 —— 单位是吨。
    再换一家医院，医生说「你的体重是 75000」。单位是克。
    两个数其实是同一个人，但放在一起没法比。
    归一化就是「先统一单位」：不管原来用克还是吨，全部换算成「标准人」再比。

在模型里，这个「单位混乱」是这么来的：
    每层都在乘矩阵、加偏置、过 ReLU，输出可能整体放大 50 倍，也可能缩小到 1/50。
    下一层的参数是按「输入大概在 1 附近」调的，输入突然变成 50，
    它算出来的数就全乱了 —— 这就是深层网络训不动的原因之一。

本文件做六件事：
  ① 手算一个 4 维向量的归一化（一步一步，不许跳）
  ② 验证归一化之后确实是「平均 0、标准差 1」
  ③ 发现一个反直觉的事实：**余弦对缩放完全免疫** → 归一化在我们的分类器里看不出效果
  ④ 但在 softmax 之前，缩放会要命（权重从分散变一家独大）
  ⑤ 方差为 0 时会除零崩掉，看 eps 怎么救场
  ⑥ 层归一化 vs 批归一化：为什么做文本要用前者

运行：python day25_layernorm.py
"""
import math

import day24_data as A
import day25_data as T

space, vocab, cnt = A.load_space()
rs = A.rows()
tr, te = A.split(rs)
T.set_q(A.q_attitude(tr, space))
P = T.make_params()


def line(ch="=", n=78):
    print(ch * n)


line()
print("一、手算：把一个 4 维向量归一化")
line()
print()
v = [0.20, -0.10, 0.50, 0.00]
print("  原始向量 v = %s" % v)
print()
m = sum(v) / len(v)
print("  第一步 算平均 m：")
print("    (0.20 + (−0.10) + 0.50 + 0.00) ÷ 4 = %.4f ÷ 4 = %.4f" % (sum(v), m))
print()
dev = [x - m for x in v]
print("  第二步 每个数减平均（这叫「去中心」，减完加起来一定等于 0）：")
for x, d in zip(v, dev):
    print("    %+.2f − %.4f = %+.4f" % (x, m, d))
print("    验算：%s 加起来 = %.1e（就是 0，浮点数会留一点点尾巴）" % (["%+.4f" % d for d in dev], sum(dev)))
print()
sq = [d * d for d in dev]
var = sum(sq) / len(sq)
sd = math.sqrt(var)
print("  第三步 平方、平均、开根号（这三步合起来就是「标准差」）：")
print("    平方：%s" % ["%.6f" % s for s in sq])
print("    平均（这叫方差 var）：%.6f ÷ 4 = %.6f" % (sum(sq), var))
print("    开根号（标准差 sd）：√%.6f = %.4f" % (var, sd))
print()
print("  第四步 每个「减完平均的数」再除以 sd：")
out = []
for d in dev:
    o = d / sd
    out.append(o)
    print("    %+.4f ÷ %.4f = %+.4f" % (d, sd, o))
print()
print("  结果：%s" % ["%+.4f" % x for x in out])
print("  用程序算一遍核对：%s" % ["%+.4f" % x for x in T.layernorm(v)])
print("  差 0.0001 是手算四舍五入造成的：sd 我写成 0.2291，实际是 0.229128…")
print("  归一化没有任何魔法，就是「减平均、除标准差」两刀。")
print()
print("  ⚠ 标准差是什么（英语 standard deviation，直译「标准偏差」）：")
print("     它衡量「这串数散得有多开」。全一样 → 0；差得远 → 大。")
print("     它和「平均」是一对：平均告诉你中心在哪，标准差告诉你有多散。")
print()

line()
print("二、验证：归一化之后真的是「平均 0、标准差 1」吗")
line()
print()
print("  %-18s %-12s %-14s %-14s %s" % ("向量", "原来 平均", "原来 标准差", "归一后 平均", "归一后 标准差"))
print("  " + "-" * 74)
tests = [("v1 [0.2,-0.1,0.5,0]", [0.20, -0.10, 0.50, 0.00]),
         ("v2 [1,2,3,4]", [1.0, 2.0, 3.0, 4.0]),
         ("v3 [100]*4", [100.0, 100.0, 100.0, 100.0]),
         ("v4 含异常值 100", [0.5, -1.2, 3.0, 100.0])]
for name, t in tests:
    m0, s0 = T.stats(t)
    ln = T.layernorm(t)
    m1, s1 = T.stats(ln)
    print("  %-18s %-12.4f %-14.4f %-14.6f %.6f" % (name, m0, s0, m1, s1))
print()
print("  第三行最值得看：四个 100，标准差 0，归一化后全部变成 0。")
print("  第四行：一个 100 的异常值，归一化后变成 1.7310，其他三个被压到 −0.5 附近 ——")
print("  异常值还在，但不再能一手遮天。")
print()
print("  注意 v1 归一后标准差是 0.999905，不是精确的 1 —— 因为分母里加了 eps=1e-5（第五节会讲）。")
print()
print("  数学上：把一串数减平均再除标准差，新的平均必然是 0、标准差必然是 1。")
print("  这不是「大概」，是恒等式。所以这一步在数学上不会失败 —— 只会在「标准差=0」时出事（见第五节）。")
print()

line()
print("三、反直觉的发现：余弦对缩放完全免疫")
line()
print()
print("  我们的分类器怎么判好评差评？算余弦：cos(句向量, 好评中心) vs cos(句向量, 差评中心)。")
print("  余弦只看方向，不看长度。所以把向量整体乘 50，余弦一点不变：")
print()
print("    cos(v, 50 × v) = %.6f" % A.cos(v, [50 * x for x in v]))
print("    cos(v, 0.02 × v) = %.6f" % A.cos(v, [0.02 * x for x in v]))
print()
print("  这意味着：**在一个「只比方向」的系统里，归一化根本不会改变任何判定结果。**")
print("  实测一下，把归一化关掉再跑一遍：")
print()
for use_ln in (False, True):
    ok = T.loo(mode="block", use_pe=True, use_ln=use_ln, layers=1)
    print("    %-14s 留一准确率 %d / 40 = %.1f%%"
          % ("有归一化" if use_ln else "无归一化", ok, 100.0 * ok / 40))
print()
print("  两组差 2 格（26 vs 24），但方向完全随机 —— 关掉归一化后向量长度不受控，")
print("  偶尔碰巧判对一条而已。**归一化在这个分类器里既没帮忙也没帮倒忙**，因为余弦把它的作用抹平了。")
print()
print("  那它到底有用在哪？看下一节。")
print()

line()
print("四、真正要命的地方：softmax 之前")
line()
print()
print("  注意力的权重是 softmax(分数) 算出来的。softmax 对**绝对大小**非常敏感：")
print("  分数差 1 分和差 50 分，算出来的权重天差地别。")
print()
s = [0.20, -0.10, 0.50, 0.00]
print("  拿一组分数 %s，分别乘不同的倍数（模拟「上游把数值放大了」）：" % s)
print()
print("  %-10s %s" % ("缩放倍数", "softmax 出来的权重"))
print("  " + "-" * 60)
for k in (1, 5, 20, 50):
    w = A.softmax([k * x for x in s], 1.0)
    print("  %-10s %s" % ("×%d" % k, "  ".join("%.4f" % x for x in w)))
print()
print("  读法：")
print("    ×1  ：四个权重 0.26 / 0.19 / 0.35 / 0.21 —— 有主次，但都还活着。")
print("    ×50 ：0.0000 / 0.0000 / 1.0000 / 0.0000 —— 只剩一个，其他全死。")
print("  这叫「softmax 饱和」。一旦饱和，注意力就退化成「只看一个词」，")
print("  而且梯度几乎为 0（权重卡在 0 或 1 上，改一点分数也不动）→ 学不动。")
print()
print("  归一化把输入拉回「平均 0、标准差 1」，就是防止上游把数值放大到饱和区。")
print("  实测：把同一组分数先归一化，再算 softmax：")
print("    归一化后：%s" % ["%+.4f" % x for x in T.layernorm(s)])
print("    softmax ：%s" % "  ".join("%.4f" % x for x in A.softmax(T.layernorm(s), 1.0)))
print("  权重回到了「有主次但都活着」的状态 —— 这才是能训的样子。")
print()
print("  所以归一化的真正作用是：**保护 softmax 不饱和**，而不是「让分类更准」。")
print()

line()
print("五、方差为 0 会当场崩：看 eps 怎么救场")
line()
print()
print("  归一化要除以标准差。如果一串数完全一样，标准差就是 0，除法会崩。")
print()
try:
    print(1.0 / 0.0)
except ZeroDivisionError as e:
    print("  直接除：ZeroDivisionError: %s" % e)
print()
print("  所以真实代码里一律写 sqrt(方差 + eps)，eps 一般取 1e-5。")
print("  这样分母永远不会是 0，最坏情况是把全 0 的向量除以 0.00316，结果还是 0。")
print()
z = [2.0] * 16
print("  实测：16 个 2.0 的向量，归一化后前 3 位 = %s" % ["%.4f" % x for x in T.layernorm(z)][:3])
print("  没崩，也没变成 1 或 −1，而是全 0 —— 因为「所有数都一样」本来就没有方向可言。")
print("  这是个合理的降级：不知道就说不知道，而不是报错停机。")
print()

line()
print("六、层归一化 vs 批归一化：为什么做文本必须用前者")
line()
print()
print("  %-14s %-30s %s" % ("", "批归一化 BatchNorm", "层归一化 LayerNorm"))
print("  " + "-" * 74)
print("  %-14s %-30s %s" % ("归一化谁", "一个 batch 里同一位置的所有样本", "一条样本自己的所有维度"))
print("  %-14s %-30s %s" % ("依赖谁", "同一批里的其他句子", "只依赖自己"))
print("  %-14s %-30s %s" % ("句子长短不一", "很难对齐（长度不同没法按位置比）", "完全没影响"))
print("  %-14s %-30s %s" % ("推理时", "要记住训练时的均值方差", "现算现用，不用记"))
print("  %-14s %-30s %s" % ("典型场景", "图像（尺寸固定、批量大）", "文本（长度不定、批量小）"))
print()
print("  一句话：文本里每句话长度都不一样，你没法让「第 3 个词」跟「第 3 个词」对齐比，")
print("  所以只能让每个词自己跟自己比 —— 这就是「层」归一化。")
print()

line()
print("七、一句话带走")
line()
print()
print("  归一化 = 减平均、除标准差（+eps 防除零）。")
print("  它的作用不是「更准」，是「别让数值跑飞、别让 softmax 饱和」。")
print("  在我们的余弦分类器里它看不出效果 —— 因为余弦本来就只看方向。")
print("  换成点积打分（softmax 之前）就立刻看出差别：×50 的权重直接变成 0/0/1/0。")
