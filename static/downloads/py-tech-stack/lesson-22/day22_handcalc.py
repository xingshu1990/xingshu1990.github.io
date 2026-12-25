# -*- coding: utf-8 -*-
"""
day22_handcalc.py —— 手算三件事（用 Fraction 存精确分数，不沾小数误差）

  ① 手算「求和成轴」：3 个词 → 2 维坐标
  ② 手算「随机投影」两个例子：
       ②a  3 维压成 2 维（真实小语料）—— 压太狠，会崩
       ②b  4 维压成 3 维（两个自造向量）—— 压得温和，余弦几乎不变
  ③ 手算「低维余弦」，和 3 维逐个对照

为什么用 Fraction？
  因为 1/3 这种数用小数写出来是 0.3333333333333333，乘几下就脏了。
  Fraction(1, 3) 永远精确，方便你拿计算器核对每一个数。

运行：python day22_handcalc.py
"""
import math
from fractions import Fraction

# ---------- 一个只有 3 个词的小语料（第 21 课的共现已经算好） ----------
VOCAB = ["番茄", "很甜", "便宜"]

# 共现矩阵：行是词，列是词，数字 = 一起出现过几次（窗口 1，对称）
MAT = {
    "番茄": [0, 2, 3],
    "很甜": [2, 0, 2],
    "便宜": [3, 2, 0],
}

# 两条轴：口感 = {很甜}（第 1 列），价格 = {便宜}（第 2 列）
AXES = {"口感": [1], "价格": [2]}

# 3 行 2 列的 ±1 矩阵：把 3 维压成 2 维的「格子配方」
R32 = [
    [1, -1],
    [1, 1],
    [-1, 1],
]

# 4 行 3 列的 ±1 矩阵：把 4 维压成 3 维的「格子配方」
R43 = [
    [1, 1, -1],
    [1, -1, 1],
    [-1, 1, 1],
    [1, 1, 1],
]

A4 = [1, 2, 3, 4]          # 自造向量 a
B4 = [2, 1, 4, 3]          # 自造向量 b


def show(title):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def cos(a, b):
    """余弦：点积 ÷ 两个长度。用 Fraction 算点积，避免小数脏值。"""
    na = math.sqrt(sum(float(x) ** 2 for x in a))
    nb = math.sqrt(sum(float(x) ** 2 for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return float(sum(Fraction(x) * Fraction(y) for x, y in zip(a, b))) / (na * nb)


def project(v, R):
    """v 乘 R：新第 k 个数 = v 每格 × R 每行第 k 个数，全部加起来。"""
    return [sum(Fraction(v[i]) * R[i][k] for i in range(len(v))) for k in range(len(R[0]))]


def main():
    # ================= ① 求和成轴 =================
    show("① 手算「求和成轴」：把 3 个数压成 2 个数")
    print("共现矩阵（行 = 词，列 = 番茄 / 很甜 / 便宜）：")
    print("  %-4s %6s %6s %6s" % ("", *VOCAB))
    for w in VOCAB:
        print("  %-4s %6d %6d %6d" % (w, *MAT[w]))
    print()
    for w in VOCAB:
        coords = []
        for axis, cols in AXES.items():
            s = sum(MAT[w][j] for j in cols)
            print("  %s 的 %s 轴 = %s = %d"
                  % (w, axis, " + ".join(str(MAT[w][j]) for j in cols), s))
            coords.append(s)
        print("      → 2 维坐标 %s，长度 √(%d²+%d²) = %.6f"
              % (tuple(coords), coords[0], coords[1],
                 math.sqrt(coords[0] ** 2 + coords[1] ** 2)))
        print()

    # ================= ②a 随机投影 3→2 =================
    show("②a 手算「随机投影」：3 维 × 3×2 矩阵 = 2 维（压太狠）")
    print("格子配方 R（3 行 2 列，每格随机给 +1 或 -1）：")
    for i, row in enumerate(R32):
        print("  第 %d 行  [%+d, %+d]" % (i, row[0], row[1]))
    print()
    print("算法只有一句：新向量第 k 个数 = 老向量每格 × R 每行第 k 个数，全部加起来。")
    print()
    for w in VOCAB:
        v = MAT[w]
        print("  %s 的老向量 v = %s" % (w, v))
        for k in range(2):
            terms = ["%d×(%+d)" % (v[i], R32[i][k]) for i in range(3)]
            print("      新第 %d 维 = %s = %s"
                  % (k, " + ".join(terms),
                     sum(Fraction(v[i]) * R32[i][k] for i in range(3))))
        nv = project(v, R32)
        print("      → 新向量 (%s, %s)，长度 %.6f"
              % (nv[0], nv[1], math.sqrt(float(nv[0]) ** 2 + float(nv[1]) ** 2)))
        print()
    print("  注意 很甜 那一行：新向量 (0, 0) —— 长度 0。")
    print("  压成 2 维时，随机矩阵会把某些词「压平」成原点，这类词从此没资格比。")
    print("  这不是代码写错，是「压得太狠」的必然代价。")

    # ================= ②b 随机投影 4→3 =================
    show("②b 手算「随机投影」：4 维 × 4×3 矩阵 = 3 维（压得温和）")
    print("两个自造向量：a = %s，b = %s" % (A4, B4))
    print("格子配方 R（4 行 3 列）：")
    for i, row in enumerate(R43):
        print("  第 %d 行  [%+d, %+d, %+d]" % (i, row[0], row[1], row[2]))
    print()
    for name, v in [("a", A4), ("b", B4)]:
        print("  %s 的老向量 %s" % (name, v))
        for k in range(3):
            terms = ["%d×(%+d)" % (v[i], R43[i][k]) for i in range(4)]
            print("      新第 %d 维 = %s = %s"
                  % (k, " + ".join(terms),
                     sum(Fraction(v[i]) * R43[i][k] for i in range(4))))
        nv = project(v, R43)
        print("      → 新向量 (%s, %s, %s)" % tuple(nv))
        print()
    pa, pb = project(A4, R43), project(B4, R43)
    print("  4 维余弦 = %d / (√%d×√%d) = %.6f"
          % (sum(x * y for x, y in zip(A4, B4)), sum(x * x for x in A4),
             sum(x * x for x in B4), cos(A4, B4)))
    print("  3 维余弦 = %s / (√%s×√%s) = %.6f"
          % (sum(x * y for x, y in zip(pa, pb)),
             sum(x * x for x in pa), sum(x * x for x in pb), cos(pa, pb)))
    print("  差值 = %.6f —— 只差这么点，但坐标从 4 个数变成 3 个数。"
          % abs(cos(A4, B4) - cos(pa, pb)))
    print("  这就是随机投影的全部价值：**维数少一点，方向基本不变**。")

    # ================= ③ 余弦对照 =================
    show("③ 手算「低维余弦」：3 维 / 投影 2 维 / 轴 2 维 三个版本对照")
    print("  %-14s %12s %12s %12s" % ("词对", "3 维", "投影 2 维", "轴 2 维"))
    print("  " + "-" * 54)
    for a, b in [("番茄", "很甜"), ("番茄", "便宜"), ("很甜", "便宜")]:
        va, vb = MAT[a], MAT[b]
        ax = lambda v: [Fraction(sum(v[j] for j in cols)) for cols in AXES.values()]
        print("  %-14s %12.6f %12.6f %12.6f"
              % ("%s ↔ %s" % (a, b), cos(va, vb),
                 cos(project(va, R32), project(vb, R32)), cos(ax(va), ax(vb))))

    print()
    print("  手算示范（番茄 ↔ 很甜，3 维）：")
    a, b = MAT["番茄"], MAT["很甜"]
    d = sum(x * y for x, y in zip(a, b))
    print("    点积 = 0×0 + 2×2 + 3×2 = %d" % d)
    print("    长度 a = √(0+4+9) = √13 = %.6f" % math.sqrt(13))
    print("    长度 b = √(0+4+4) = √8  = %.6f" % math.sqrt(8))
    print("    余弦 = %d / (√13×√8) = %d / %.6f = %.6f"
          % (d, d, math.sqrt(13) * math.sqrt(8), d / (math.sqrt(13) * math.sqrt(8))))
    print()
    print("  三列对照看三件事：")
    print("    1. 投影 2 维：番茄↔很甜 变 0.000000（因为很甜被压成了原点）→ 压太狠会崩。")
    print("    2. 轴 2 维：番茄↔很甜 变 0.832050（比真值 0.588 还高）→ 格子太粗，虚高。")
    print("    3. 轴 2 维：很甜↔便宜 变 0.000000（两条轴各占一边）→ 信息直接丢光。")
    print("  所以：降维不是「随便少几个数」，比例和格子配方都得讲究。")


if __name__ == "__main__":
    main()
