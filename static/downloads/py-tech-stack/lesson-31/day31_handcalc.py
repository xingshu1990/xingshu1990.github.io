# -*- coding: utf-8 -*-
"""
day31_handcalc.py —— 第 31 课的「手算账」：为什么多步会越来越容易翻车

学员数学弱，这里把下面这件事用算式摊开：

  一件事要连做 3 步，每步 9 成把握（0.9），
  三步全对的概率是多少？
      不是 0.9，也不是 0.9×3，是 0.9 × 0.9 × 0.9 = 0.729
  → 步骤越多，整体成功率越低。这就是「链式衰减」。

  加一道「失败重试」（错一次允许再试一次），一步成功率怎么变？
      一次成功 = p
      第一次错、第二次对 = (1-p) × p
      合计 = p + (1-p)p = 1 - (1-p)²
      p=0.9 → 1 - 0.01 = 0.99

本课对应：Agent 每多调一次工具，就多一个可能出错的环节；
所以第 30 课「单步」实测 83%，第 31 课「多步」要更小心，
这正是为什么要 max_steps / 重试 / 结果入账三道护栏。

运行：python day31_handcalc.py
"""
from fractions import Fraction


def chain_success(p, n):
    """连做 n 步、每步成功率 p，全对的概率 = p 的 n 次方"""
    return p ** n


def with_retry(p, retry):
    """允许重试 retry 次，一步的最终成功率 = 1 - (1-p)^(retry+1)"""
    return 1 - (1 - p) ** (retry + 1)


if __name__ == "__main__":
    print("=" * 60)
    print("手算 1：三步链，每步 0.9 把握")
    print("=" * 60)
    p = 0.9
    for n in (1, 2, 3, 5, 10):
        print("  %2d 步全对 = 0.9^%-2d = %.4f（%.1f%%）"
              % (n, n, chain_success(p, n), chain_success(p, n) * 100))
    print("  → 3 步只有 72.9%，10 步只剩 34.9%：步骤越多越容易翻车")
    print()

    print("=" * 60)
    print("手算 2：加一道重试，一步成功率怎么变")
    print("=" * 60)
    for p in (0.9, 0.8, 0.5):
        print("  单步 p=%.1f：" % p)
        for r in (0, 1, 2):
            print("     重试 %d 次 → 1-(1-%.1f)^%d = %.4f（%.2f%%）"
                  % (r, p, r + 1, with_retry(p, r), with_retry(p, r) * 100))
    print()

    print("=" * 60)
    print("手算 3：精确分数（避免小数脏值）")
    print("=" * 60)
    pf = Fraction(9, 10)
    print("  (9/10)^3 = %s = %.4f" % (chain_success(pf, 3) ** 1, float(chain_success(pf, 3))))
    pr = 1 - (1 - pf) ** 2
    print("  1-(1/10)^2 = %s = %.4f" % (pr, float(pr)))
    print()

    print("=" * 60)
    print("手算 4：本课真实轨迹数一数")
    print("=" * 60)
    import day31_data as D
    import day31_agent as A
    for t in D.TASKS:
        r = A.run_task(t)
        calls = [x for x in r["trace"] if x["kind"] == "call"]
        ok_n = sum(1 for x in calls if x["ok"])
        print("  %-2s 预设%2d步 → 实走%2d步（成功%d / 失败%d）停于%s"
              % (t["id"], D.plan_len(t["intent"]), r["n_steps"], ok_n,
                 len(calls) - ok_n, r["stop_by"]))
