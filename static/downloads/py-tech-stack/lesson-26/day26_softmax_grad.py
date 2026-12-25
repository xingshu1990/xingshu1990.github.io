# -*- coding: utf-8 -*-
"""
day26_softmax_grad.py —— 零件一：softmax + 交叉熵，为什么梯度恰好是「预测减真值」

这是全套反向传播里最漂亮的一个结论，也是唯一一个值得背下来的公式：

        损失对「打分」（logits）的梯度  =  预测概率 − 真实标签

    预测 0.49、真实是好评（1.0） → 梯度 = 0.49 − 1.00 = −0.51
    预测 0.90、真实是好评（1.0） → 梯度 = 0.90 − 1.00 = −0.10
    预测 0.10、真实是好评（1.0） → 梯度 = 0.10 − 1.00 = −0.90

三个数放在一起看，信息量很大：
  · 梯度永远是负的（当真实是好评时）→ 参数会往「让好评分更高」的方向挪。
  · 猜得越离谱（0.10），梯度越大（−0.90），挪得越狠 —— 错得狠就学得快。
  · 猜得很准（0.90），梯度只剩 −0.10，几乎不动 —— 已经会了就别瞎改。

这个「自动调节力度」的性质，是交叉熵配 softmax 成为分类标配的原因。

本文件干三件事：
  ① 把公式推一遍（只用高中知识：链式法则 + e 的导数）
  ② 数值验证（拿笨办法对一遍）
  ③ 反过来看：如果 softmax 忘了归一化会怎样

运行：python day26_softmax_grad.py
"""
import math

import day24_data as A


def line(ch="=", n=78):
    print(ch * n)


def softmax_plain(s):
    """最朴素的 softmax：先减最大值防溢出，再取 e 的次方，再归一化"""
    m = max(s)
    ex = [math.exp(x - m) for x in s]
    tot = sum(ex)
    return [e / tot for e in ex]


def loss_of(s, y):
    """交叉熵：只看正确类那一项"""
    p = softmax_plain(s)
    return -math.log(max(p[y], 1e-12))


line()
print("一、先把两个零件摆出来")
line()
print()
s = [1.2, 0.4]
p = softmax_plain(s)
print("  打分（logits）：%s" % s)
print("  softmax 之后  ：%s   加起来 %.6f" % (["%.6f" % x for x in p], sum(p)))
print()
print("  softmax 干的事：把「任意两个数」变成「两个加起来等于 1 的正数」。")
print("    做法三步：① 每个数取 e 的次方（负数也变正）② 加起来 ③ 各自除以总和")
print("    为什么要取 e 而不是直接除以总和？因为直接除会出现负数，没法当概率；")
print("    而且 e 的次方有个好性质：差 1 就乘 e≈2.718，差距被「拉开」得很自然。")
print()
print("  交叉熵损失（真实标签 = 好评 = 第 0 类）：")
print("    L = −ln( p[0] ) = −ln(%.6f) = %.6f" % (p[0], -math.log(p[0])))
print()
print("  为什么是 −ln？三个数感受一下：")
for pp in (0.99, 0.5, 0.1, 0.01):
    print("    预测 %.2f → 罚分 %.4f" % (pp, -math.log(pp)))
print("  猜得越准罚得越少，猜反了罚分飙升 —— 而且永远不会到 0（ln 只在 1 处取 0）。")
print()

line()
print("二、推导：为什么梯度是 p − y")
line()
print()
print("  设两个类，打分 s0 / s1，概率 p0 / p1，真实标签 y0 / y1（好评就是 1, 0）。")
print()
print("  第 ①步  softmax 的定义：")
print("      p0 = e^s0 / (e^s0 + e^s1)        p1 = e^s1 / (e^s0 + e^s1)")
print()
print("  第 ②步  求「p0 对 s0 的导数」。这里要用除法求导，结果是个熟面孔：")
print("      dp0/ds0 = p0 · (1 − p0)")
print("      dp1/ds0 = −p1 · p0")
print("    合起来写：dp_i/ds_j = p_i · ( δ_ij − p_j )")
print("      （δ_ij 的意思是「i 和 j 是同一个就是 1，不是就是 0」）")
print()
print("  第 ③步  损失 L = −ln(p0)，对 p0 求导：")
print("      dL/dp0 = −1 / p0")
print()
print("  第 ④步  链式法则把两步接起来（对 s0 求导，i 只取 0）：")
print("      dL/ds0 = (dL/dp0) · (dp0/ds0)")
print("             = (−1/p0) · p0·(1 − p0)")
print("             = −(1 − p0)")
print("             = p0 − 1")
print()
print("  第 ⑤步  对 s1 求导（i 取 1，δ 为 0）：")
print("      dL/ds1 = (dL/dp0) · (dp1/ds0)")
print("             = (−1/p0) · (−p1·p0)")
print("             = p1")
print()
print("  合起来：")
print("      梯度 = [ p0 − 1,  p1 − 0 ] = [p0, p1] − [1, 0] = 预测 − 真值")
print()
print("  看到没：p0 和 p1 这两个「一坨 e 的次方除来除去」的东西，")
print("  在求导过程中被自己约掉了，最后只剩下这么干净的一行。")
print("  这不是巧合，是设计 —— 交叉熵就是专门挑出来跟 softmax 配对的。")
print()

line()
print("三、数值验证：拿笨办法对一遍")
line()
print()
eps = 1e-6
for y in (0, 1):
    hand = [p[i] - (1.0 if i == y else 0.0) for i in range(2)]
    num = []
    for k in range(2):
        sp = list(s)
        sp[k] += eps
        sm = list(s)
        sm[k] -= eps
        num.append((loss_of(sp, y) - loss_of(sm, y)) / (2 * eps))
    print("  真实标签 = %d" % y)
    print("    手写公式 p − y ：%s" % ["%+.8f" % v for v in hand])
    print("    数值微分       ：%s" % ["%+.8f" % v for v in num])
    print("    最大误差       ：%.2e" % max(abs(a - b) for a, b in zip(hand, num)))
print()
print("  完全对上。所以分类头那一层的反向，一行就够：")
print("      dlogits = [p[0] − 1, p[1] − 0]     （当真实是好评时）")
print()

line()
print("四、反过来看：如果 softmax 忘了归一化")
line()
print()


def softmax_no_norm(s):
    """忘了除以总和：只取 e 的次方"""
    m = max(s)
    return [math.exp(x - m) for x in s]


nn = softmax_no_norm(s)
print("  打分 %s → 「忘了归一化」的输出：%s" % (s, ["%.6f" % x for x in nn]))
print("  加起来 = %.6f，根本不是概率。" % sum(nn))
print()
print("  后果有三层，一层比一层坑：")
print("    ① 直接看不出错。两个数都是正的、大小顺序也对，肉眼看不出毛病。")
print("    ② 交叉熵还能算（拿第一个数当概率），损失照样往下降一点。")
print("    ③ 但 p − y 这个公式**整个失效**了，梯度是错的。")
print()
print("  这就是第 24 课说的「静默错」：不报错、能跑、结果不对。")
print("  唯一能抓住它的办法，就是本文件第三节那种数值微分校验。")
print()

line()
print("五、温度在这里干什么")
line()
print()
print("  第 24 课学过：温度 T 小 → 权重更集中。从梯度的角度看同一件事：")
print()
print("  %-8s %-30s %-16s %s" % ("温度", "概率", "梯度 p−y", "梯度范数"))
print("  " + "-" * 74)
for t in (4.0, 1.0, 0.25, 0.05):
    pt = A.softmax(s, t)
    gt = [pt[0] - 1.0, pt[1] - 0.0]
    print("  %-8.2f %-30s %-16s %.6f"
          % (t, str(["%.4f" % x for x in pt]), str(["%+.4f" % x for x in gt]),
             math.sqrt(sum(x * x for x in gt))))
print()
print("  ⚠ 注意方向，很容易想反：温度越低，梯度**越小**，不是越大。")
print("    原因是「自信过头」：T=0.05 时概率已经是 1.0000，")
print("    预测和真值几乎一样，p − y ≈ 0，梯度就没了。")
print()
print("  这就是第 25 课说的 softmax 饱和的另一面：")
print("    · 正向：×50 之后权重变成 0/0/1/0，看上去「很果断」；")
print("    · 反向：梯度也一起变成 0，这个位置再也学不动了。")
print()
print("  所以「温度」不是越低越好：")
print("    T 太大 → 概率都挤在 0.5 附近，梯度虽大但方向没信息（学不出区别）")
print("    T 太小 → 概率饱和到 1/0，梯度消失（学不动）")
print("    中间那个「梯度既大又有方向」的区间，才是能训的区间。")
print("  这就是为什么真实模型要调学习率、要 warmup、要梯度裁剪 ——")
print("  全都在处理「梯度太小」和「梯度太大」这两头。")
print()
