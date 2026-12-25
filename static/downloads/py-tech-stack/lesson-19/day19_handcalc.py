# -*- coding: utf-8 -*-
"""
day19_handcalc.py —— 第 19 课：用纸笔也能算出来的 4 个词小图
为什么要手算？因为电脑算出来的 2.803311 你看不出对错。
把这套公式在一张只有 4 个词的小图上走 3 轮，你就知道每个数字是从哪来的。
运行：python day19_handcalc.py
"""
from fractions import Fraction as F

# ---------- 1. 手工造一张小图（4 个词，5 条边） ----------
# 边的数字 = 一起出现的次数（权重）
TOY = {
    "苹果": {"包装": 1, "压坏": 1},
    "包装": {"苹果": 1, "压坏": 2, "退款": 1},
    "压坏": {"苹果": 1, "包装": 2},
    "退款": {"包装": 1},
}

D = F(85, 100)          # 0.85，用分数存，避免 0.85000000001 这种脏数字
ROUNDS = 3


def show_graph():
    print("=" * 66)
    print("一、这张小图长什么样")
    print("=" * 66)
    for w, nb in TOY.items():
        total = sum(nb.values())
        print("  %-4s 邻居：%s   自己的边权合计 = %d" % (
            w, "，".join("%s(%d)" % (k, v) for k, v in nb.items()), total))
    print()
    print("注意：边是无向的，苹果→包装 写了一次，包装→苹果 也写了一次，权重相同。")


def one_round(score, show=True):
    """走一轮，打印每个词的每一项票"""
    new = {}
    for w, nb in TOY.items():
        parts = []
        votes = F(0)
        for other, weight in nb.items():
            total = sum(TOY[other].values())
            piece = F(weight, total) * score[other]
            votes += piece
            parts.append("%s(%d/%d×%s=%s)" % (other, weight, total, score[other], piece))
        new[w] = (1 - D) + D * votes
        if show:
            print("  %-4s = 0.15 + 0.85 × [%s]" % (w, " + ".join(parts)))
            print("       = 0.15 + 0.85 × %s = %s ≈ %.6f" % (votes, new[w], float(new[w])))
    return new


def main():
    show_graph()

    print("=" * 66)
    print("二、起手：4 个词每人 1 分，总分 4")
    print("=" * 66)
    score = {w: F(1) for w in TOY}
    print("  %s" % {k: str(v) for k, v in score.items()})

    for r in range(1, ROUNDS + 1):
        print()
        print("=" * 66)
        print("三、第 %d 轮（括号里是「邻居按边权比例分给我的那一份」）" % r)
        print("=" * 66)
        score = one_round(score)
        total = sum(score.values())
        print()
        print("  本轮结果：%s" % {k: "%.6f" % float(v) for k, v in score.items()})
        print("  总分 = %s = %.6f   ← 每轮都必须等于 4，少一分就是算错了" % (total, float(total)))

    print()
    print("=" * 66)
    print("四、结果与解读")
    print("=" * 66)
    order = sorted(score.items(), key=lambda kv: -kv[1])
    for i, (w, s) in enumerate(order, 1):
        print("  第 %d 名  %-4s %.6f" % (i, w, s, ))
    print()
    print("包装第一，原因不是它出现最多（4 个词里它出现 1 次而已），而是：")
    print("  ① 它有 3 个邻居（度最大）；② 跟压坏之间是「双份关系」（权重 2）。")
    print("  ③ 反过来，退款只有一个邻居、权重只有 1，分到的票最少 → 垫底。")
    print()
    print("这就是 TextRank 的全部秘密：谁被「重要的邻居」反复提到，谁就重要。")

    # ---------- 3 轮够不够？继续跑到稳定 ----------
    print()
    print("=" * 66)
    print("五、3 轮够了吗？继续跑到稳定（看包装的分怎么晃）")
    print("=" * 66)
    s = dict(score)
    for it in range(4, 61):
        s = one_round(s, show=False)
        if it in (4, 5, 10, 20, 40, 60):
            print("  第 %2d 轮  包装 = %.6f   苹果 = %.6f   压坏 = %.6f   退款 = %.6f" % (
                it, s["包装"], s["苹果"], s["压坏"], s["退款"]))
    print()
    print("  包装：1.991667 → 1.299271 → 1.721482 → 1.62 → 1.55 → 1.5564")
    print("  它不是一路往下，是「荡秋千」式地逼近。这叫振荡收敛。")
    print("  所以「跑几轮」不能凭感觉，要看「每轮最大变化量」小到可以忽略才停。")

    print()
    print("=" * 66)
    print("六、为什么总分一定等于 4（这是验算你手算对不对的尺子）")
    print("=" * 66)
    print("  每轮：Σ新分 = Σ0.15 + 0.85 × Σ(每个词传出去的票)")
    print("  而每个词传出去的票 = 它自己的分 × (权重/权重合计) 加起来 = 它自己的分")
    print("  所以：Σ新分 = 4×0.15 + 0.85×Σ旧分 = 0.6 + 0.85×Σ旧分")
    print("  稳定时 Σ = 0.6 ÷ (1-0.85) = 4。和你刚才算的 4 对上，说明每一步都没错。")


if __name__ == "__main__":
    main()
