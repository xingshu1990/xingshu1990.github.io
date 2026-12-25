# -*- coding: utf-8 -*-
"""
day23_errors.py —— 第九层：六个会咬人的坑（每个都真跑一遍给你看）

学 word2vec 最容易出的错，不是「公式记错」，而是**代码不报错但结果悄悄变坏**。
本脚本把六个坑逐个踩给你看：错误写法 → 真实报错/真实现象 → 正确写法。

运行：python day23_errors.py
"""
import json
import math
import os
import random

import day23_data as D
import day23_train as T

HERE = os.path.dirname(os.path.abspath(__file__))


def head(n, t):
    print()
    print("=" * 76)
    print("坑 %d：%s" % (n, t))
    print("=" * 76)


def catch(fn, *a, **kw):
    """执行 fn，把异常类型和信息抓出来打印（不中断脚本）"""
    try:
        return fn(*a, **kw)
    except Exception as e:
        print("    报错：%s: %s" % (type(e).__name__, e))
        return None


def main():
    sents, vocab, cnt = D.load()

    # ---------------- 坑 1 ----------------
    head(1, "zip 会「悄悄截断」，维度不一致也不报错")
    a = [1.0, 2.0, 3.0]
    b = [1.0, 2.0]
    print("  错误写法：sum(x*y for x, y in zip(a, b))，其中 a 有 3 个数、b 只有 2 个")
    print("    结果 = %.1f   ← 不报错！它只算了前 2 个，第 3 个数被默默丢掉"
          % sum(x * y for x, y in zip(a, b)))
    print("  正确写法：先检查长度")
    print("    if len(a) != len(b): raise ValueError(...)")
    print("  为什么危险：词向量 16 维、共现向量 50 维，混着用就会算出一个「半个答案」。")
    print("  本课所有函数都靠「同一个 space 字典」保证维度一致，不要手动拼两套向量。")

    # ---------------- 坑 2 ----------------
    head(2, "词不在词表里：一个报错，一个静默")
    _v0, _W0, _O0, _l0 = T.train_sg(sents, verbose=False)     # 只训一次
    space = {w: _W0[i] for i, w in enumerate(vocab)}
    print("  直接下标：space['贵']")
    catch(lambda: space["贵"])
    print("    → KeyError。这是「好事」：至少它告诉你出问题了。")
    print()
    print("  用 D.topk 查：D.topk(space, '贵', 3)")
    print("    结果 = %s   ← 返回空列表，不报错！" % D.topk(space, "贵", 3))
    print("  为什么危险：把空列表当成「没有相似词」，而不是「这个词不存在」，")
    print("  排查时会绕一大圈。正确做法是先 `if w not in space: ...`。")

    # ---------------- 坑 3 ----------------
    head(3, "0 向量：余弦返回 0.0，看起来像「毫无关系」")
    zero = [0.0] * 16
    v = space["番茄"]
    print("  一条留言全是词表外的词时，句向量会变成 0 向量（mean_vecs 返回全 0）。")
    print("  cosine(0 向量, 番茄) = %.4f" % D.cosine(zero, v))
    print("  这个 0.0 的含义是「无法比较」，不是「不相关」。")
    print("  正确做法：向量长度为 0 时直接判为「无效」，不要参与排序。")
    print("  否则所有 0 向量会挤在相似度 0 的位置上，把真正的结果顶掉。")

    # ---------------- 坑 4 ----------------
    head(4, "学习率太大：先爆炸，再溢出")
    print("  用 lr=5.0 跑 5 轮，看损失：")
    _v, _W, _O, losses = T.train_sg(sents, lr=5.0, epochs=5, verbose=False)
    print("    损失 = %s" % ["%.2f" % x for x in losses])
    print("  损失从 2.77 一路涨到 50 以上（正常应该往 1.3 掉），因为步子太大，")
    print("  向量被推到极端值，sigmoid 饱和成 0 或 1，")
    print("  梯度消失，之后再也拉不回来。")
    print()
    print("  再大一点会直接溢出：math.exp(1000)")
    catch(lambda: math.exp(1000))
    print("    → OverflowError。本课的 sigmoid 里做了 x>30 / x<-30 的截断，就是为了挡这个。")

    # ---------------- 坑 5 ----------------
    head(5, "负采样死循环：词表只剩 1 个词时")
    print("  错误写法：")
    print("    while len(negs) < 3:")
    print("        w = sample_neg(table)")
    print("        if w != ctx: negs.append(w)")
    print()
    print("  如果词表里只有 1 个词，w 永远等于 ctx，negs 永远填不满 → 死循环。")
    print("  演示（加了 100 次上限，0.01 秒就退出来，否则你就得按 Ctrl+C）：")
    cnt1 = {"番茄": 1}
    table = D.neg_table(cnt1)
    rng = random.Random(1)
    guard = 0
    while guard < 100:
        w = D.sample_neg(table, rng)
        if w != "番茄":
            break
        guard += 1
    print("    试了 %d 次，一个合法负样本都没抽到（因为词表只有「番茄」）。" % guard)
    print("  正确写法：给循环加上限，或者提前检查 `len(vocab) >= k_neg + 2`。")
    print("  本课 day23_train 里的 `guard < k_neg * 20` 就是这道保险。")

    # ---------------- 坑 6 ----------------
    head(6, "忘了固定随机种子：每次跑结果都不一样")
    def once(seed):
        v, W, _O, l = T.train_sg(sents, seed=seed, epochs=5, verbose=False)
        sp = {w: W[i] for i, w in enumerate(v)}
        return round(D.cosine(sp["番茄"], sp["西红柿"]), 6)

    print("  同一个 seed=20261213 跑两次：%.6f / %.6f" % (once(20261213), once(20261213)))
    print("  换 seed=7：%.6f" % once(7))
    print("  种子固定 → 结果可复现；种子不同 → 数字会漂。")
    print("  课文里写的每一个数字都带 seed，就是为了让你能跑出一样的答案。")
    print()
    print("  顺带一个更隐蔽的：用全局 random 而不是 random.Random(seed)。")
    print("  别人在别处调一次 random.shuffle，你的结果就变了 —— 而且找不到原因。")

    # ---------------- 收尾 ----------------
    print()
    print("=" * 76)
    print("六个坑的共性")
    print("=" * 76)
    print("  %-30s %s" % ("坑", "本质"))
    print("  " + "-" * 60)
    print("  %-30s %s" % ("zip 截断", "长度不一致不报错"))
    print("  %-30s %s" % ("词表外返回空", "空结果 ≠ 出错"))
    print("  %-30s %s" % ("0 向量返回 0.0", "无法比较被当成不相关"))
    print("  %-30s %s" % ("学习率过大", "数值不稳定，损失反向爆炸"))
    print("  %-30s %s" % ("负采样死循环", "循环条件永远不满足"))
    print("  %-30s %s" % ("没固定种子", "结果不可复现"))
    print()
    print("  一句话：**这六个坑里，只有第 4 个会明确报错，其余五个都是静默的。**")
    print("  所以本课每个脚本都自带「体检打印」，就是为了让静默的错露出水面。")


if __name__ == "__main__":
    main()
