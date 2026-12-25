# -*- coding: utf-8 -*-
"""
day20_errors.py —— 第 20 课：聚类代码的 4 个真报错 + 6 个不报错的坑

真报错的好处：它拦住你，你立刻知道错了。
不报错的坑才要命：程序一路跑完，结果错得无声无息。

运行：python day20_errors.py
"""
import math


def demo(name, fn):
    """统一的演示外壳：跑一下，把报错原样打出来"""
    print("-" * 72)
    print("【%s】" % name)
    try:
        fn()
        print("  → 没有报错")
    except Exception as e:
        print("  → %s: %s" % (type(e).__name__, e))


# ============ 一、会报错的 5 个 ============
def e1_index_error():
    """矩阵只建了 39 行，却去取第 40 行"""
    n = 40
    dist = [[0.0] * 39 for _ in range(39)]      # 手滑：写成了 39
    print("  矩阵实际大小：%d × %d" % (len(dist), len(dist[0])))
    print("  现在去取 dist[39][39] …")
    print("  %s" % dist[39][39])


def e2_zero_division():
    """平均连接时，其中一堆是空的 → 除以 0"""
    ca = []                                     # 空堆（正常算法不会产生，但删除逻辑写错就会）
    cb = [1, 2]
    d = 0.0
    for i in ca:
        for j in cb:
            d += 1.0
    print("  左堆 %d 个成员，右堆 %d 个成员" % (len(ca), len(cb)))
    print("  平均 = %.1f ÷ (%d×%d)" % (d, len(ca), len(cb)))
    print("  %s" % (d / (len(ca) * len(cb))))


def e3_key_error():
    """用编号查标签，编号格式不一致（'1' vs '001'）"""
    labels = {"001": "好评", "002": "差评"}
    num = "1"                                   # 少了前导零
    print("  字典里有：%s" % list(labels))
    print("  现在查 key = '%s'" % num)
    print("  %s" % labels[num])


def e4_value_error():
    """link 参数拼错（本课代码里我们主动 raise 的那一个）"""
    link = "averge"                             # 少了个 a
    if link not in ("average", "single", "complete"):
        raise ValueError("link 只能是 average / single / complete，收到：" + str(link))
    print("  不该走到这里")


# ============ 二、不报错的 5 个坑 ============
def t1_wrong_delete_order():
    """删除两个下标时顺序写错 → 删掉了错误的那一堆"""
    clusters = ["A", "B", "C", "D", "E"]
    a, b = 1, 3                                 # 想删 B 和 D
    wrong = list(clusters)
    for idx in [a, b]:                          # 从小到大删：删完 a 后，b 的位置往前挪了
        wrong.pop(idx)
    right = list(clusters)
    for idx in sorted([a, b], reverse=True):    # 从大到小删才对
        right.pop(idx)
    print("  原列表：%s" % clusters)
    print("  想删下标 1 和 3（B 和 D）")
    print("  顺序删（错）：%s   ← 该删的 D 留下了，不该删的 E 被删了" % wrong)
    print("  倒序删（对）：%s" % right)
    print("  ★ 没有报错，但结果完全错了")


def t2_asymmetric_matrix():
    """距离矩阵只填了一半 → 用的时候方向不同结果不同"""
    n = 4
    bad = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            bad[i][j] = 0.5                     # 只填上三角，忘了 bad[j][i]
    print("  bad[0][1] = %.1f，bad[1][0] = %.1f" % (bad[0][1], bad[1][0]))
    print("  于是「0 到 1 的距离」是 0.5，「1 到 0 的距离」是 0.0")
    print("  ★ 聚类时谁在前谁在后会影响结果，且完全不报错")


def t3_float_equal():
    """用 == 比较浮点距离 → 该判相等的地方判不相等"""
    a = 0.1 + 0.2
    b = 0.3
    print("  0.1 + 0.2 = %.17f" % a)
    print("  0.3       = %.17f" % b)
    print("  a == b → %s" % (a == b))
    print("  abs(a-b) < 1e-9 → %s（本课所有距离比较都这么写）" % (abs(a - b) < 1e-9))


def t4_wrong_average_denominator():
    """平均连接除以「成员数」而不是「对数」→ 距离整体偏大"""
    ca = [0, 1]
    cb = [2]
    d = [0.4, 0.8]                              # 两个跨堆距离
    right = sum(d) / (len(ca) * len(cb))
    wrong = sum(d) / (len(ca) + len(cb))
    print("  跨堆距离：%s" % d)
    print("  除以对数 2×1=2 → %.4f（正确）" % right)
    print("  除以成员数 2+1=3 → %.4f（错误，偏小）" % wrong)
    print("  ★ 两种写法都能跑通，但后续合并顺序会全变")


def t5_off_by_one_k():
    """把 k 当成「合并次数」→ 分出来的堆数差 1"""
    n = 40
    k_want = 6
    merges = k_want                             # 错：以为合并 k 次就剩 k 堆
    left_wrong = n - merges
    left_right = n - (n - k_want)
    print("  想要 %d 堆，共 %d 条" % (k_want, n))
    print("  合并 %d 次后剩 %d 堆（错）" % (merges, left_wrong))
    print("  合并 %d 次后剩 %d 堆（对）" % (n - k_want, left_right))
    print("  ★ 差一位，报告里写「6 堆」实际给了 34 堆，而且不报错")


def t6_single_member_silhouette():
    """单成员堆算轮廓系数 → 除以 (1-1) = 0"""
    cl = [7]
    i = 7
    a = sum(0.0 for j in cl if j != i) / (len(cl) - 1)
    print("  堆里只有 1 个成员，a 的分母 = %d" % (len(cl) - 1))
    print("  %s" % a)


def main():
    print("=" * 72)
    print("一、会报错的 5 个（报错是好事：立刻知道错在哪一行）")
    print("=" * 72)
    demo("IndexError：矩阵建小了", e1_index_error)
    demo("ZeroDivisionError：空堆求平均", e2_zero_division)
    demo("KeyError：编号格式不一致", e3_key_error)
    demo("ValueError：参数拼错", e4_value_error)
    demo("ZeroDivisionError：单成员堆算轮廓系数", t6_single_member_silhouette)

    print()
    print("=" * 72)
    print("二、不报错的 5 个坑（程序跑完了，结果却是错的）")
    print("=" * 72)
    demo("坑 1：删除下标顺序", t1_wrong_delete_order)
    demo("坑 2：距离矩阵不对称", t2_asymmetric_matrix)
    demo("坑 3：浮点数用 ==", t3_float_equal)
    demo("坑 4：平均连接除错分母", t4_wrong_average_denominator)
    demo("坑 5：k 与合并次数差一位", t5_off_by_one_k)

    print()
    print("=" * 72)
    print("三、对照表：怎么提前发现「不报错」的坑")
    print("=" * 72)
    print("%-26s %-30s %s" % ("坑", "症状", "自检办法"))
    print("-" * 72)
    rows = [
        ("删除下标顺序", "堆里成员数对不上总数", "sum(len(c)) == n"),
        ("矩阵不对称", "A→B 与 B→A 距离不同", "dist[i][j] == dist[j][i] 全表检查"),
        ("浮点用 ==", "该合并的没合并", "abs(a-b) < 1e-9"),
        ("平均连接分母", "距离整体偏小", "手算 4 条小例子对答案"),
        ("k 与合并次数", "堆数差 1", "assert len(clusters) == k"),
        ("单成员堆轮廓", "直接崩溃", "len(cl)==1 时先返回 0.0 再算"),
    ]
    for a, b, c in rows:
        print("%-26s %-30s %s" % (a, b, c))
    print()
    print("这 5 条自检，全部写在 day20_check.py 里，跑一遍就知道有没有踩。")


if __name__ == "__main__":
    main()
