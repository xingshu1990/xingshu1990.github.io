# -*- coding: utf-8 -*-
"""
day38_handcalc.py —— 第 38 课·第 9 站：数学薄弱也能算明白的 8 段手算

用 fractions.Fraction 做精确分数（不写死小数），每段都对应数据库里的一个真实数字：
    ① 占比与分数：8/20、20/40、315/696
    ② 平均数：SUM ÷ COUNT（315÷20、381÷20、696÷40）
    ③ AVG 遇 NULL 怎么算：7 ÷ 4 而不是 7 ÷ 5
    ④ SQLite 整数除法陷阱：1/2 = 0，要写 1.0/2
    ⑤ 二分查找次数：log2(100000) ≈ 16.61 → 17 次
    ⑥ 索引体积估算：10 万行 × 每行约 17 字节 → 约 1.62 MB
    ⑦ 写入放大：0.093 → 0.152 秒，每行多花多少微秒
    ⑧ 事务守恒账：中途 600+300=900（少了 100）→ 回滚回 1000

用法：
    python day38_handcalc.py
"""
import math
import sqlite3
from fractions import Fraction


def pct(fr):
    return "%.4f%%" % (float(fr) * 100)


def main():
    print("=" * 64)
    print("① 占比与分数：把「几分之几」变成「百分之几」")
    print("=" * 64)
    for label, num, den in [("提到退款的差评占比", 8, 20), ("好评占全部", 20, 40),
                            ("好评字数占全部", 315, 696), ("差评字数占全部", 381, 696),
                            ("差评长留言占比", 7, 20), ("差评长留言里提到退款", 4, 7)]:
        fr = Fraction(num, den)
        print("  %s：%d ÷ %d = %s ≈ %s" % (label, num, den, fr, pct(fr)))
    print("  手算口诀：百分之几 = 分子 ÷ 分母 × 100，先写成分数再约分不容易错。")

    print()
    print("=" * 64)
    print("② 平均数：总和 ÷ 个数（和 CSV 统计、SQL AVG 完全一致）")
    print("=" * 64)
    for label, s, n in [("好评", 315, 20), ("差评", 381, 20), ("全部", 696, 40)]:
        fr = Fraction(s, n)
        print("  %s：%d ÷ %d = %s = %.2f 字" % (label, s, n, fr, float(fr)))
    diff = Fraction(381, 20) - Fraction(315, 20)
    print("  差评比好评平均多：%.2f − %.2f = %s = %.2f 字" % (
        381 / 20, 315 / 20, diff, float(diff)))
    print("  校验：差评平均 > 好评平均（19.05 > 15.75）→ 抱怨的人写得更长。")

    print()
    print("=" * 64)
    print("③ AVG 遇到 NULL：分母是「非 NULL 的个数」，不是总行数")
    print("=" * 64)
    vals = [1, 1, 2, None, 3]
    non_null = [v for v in vals if v is not None]
    s = sum(non_null)
    print("  5 行数据：%s" % vals)
    print("  COUNT(*) = %d（行数）｜ COUNT(x) = %d（非 NULL 个数）｜ SUM(x) = %d" % (
        len(vals), len(non_null), s))
    print("  AVG(x) = SUM ÷ COUNT(x) = %d ÷ %d = %s = %.2f" % (
        s, len(non_null), Fraction(s, len(non_null)), s / len(non_null)))
    print("  如果误用 5 当分母：%d ÷ 5 = %.2f（错！把 NULL 当成了 0）" % (s, s / 5))
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.executemany("INSERT INTO t VALUES (?)", [(v,) for v in vals])
    r = conn.execute("SELECT COUNT(*), COUNT(x), SUM(x), AVG(x) FROM t").fetchone()
    print("  SQLite 实测：COUNT(*)=%d ｜ COUNT(x)=%d ｜ SUM=%s ｜ AVG=%s" % r)
    conn.close()

    print()
    print("=" * 64)
    print("④ SQLite 的整数除法：7 * 100 / 20 会丢小数")
    print("=" * 64)
    conn = sqlite3.connect(":memory:")
    for expr in ["7 / 20", "7 * 100 / 20", "7 * 100.0 / 20", "1 / 2", "1.0 / 2", "ROUND(7 * 100.0 / 20, 1)"]:
        v = conn.execute("SELECT " + expr).fetchone()[0]
        print("  SELECT %-28s → %s（类型 %s）" % (expr, v, type(v).__name__))
    conn.close()
    print("  手算：7 ÷ 20 = 0.35；7 × 100 ÷ 20 = 35%。SQL 里 7*100/20 两个整数相除得 35 是整数，")
    print("        但 7/20 得 0（整数截断）；写 7 * 100.0 / 20 或 7.0 / 20 才有小数。")

    print()
    print("=" * 64)
    print("⑤ 二分查找：10 万行为什么只要约 17 次比较")
    print("=" * 64)
    for n in [1_000, 100_000, 1_000_000]:
        x = math.log2(n)
        print("  log2(%d) = %.4f → 向上取整 %d 次比较（2^%d = %d ≥ %d）" % (
            n, x, math.ceil(x), math.ceil(x), 2 ** math.ceil(x), n))
    print("  每翻一次目录，候选范围减半：100000 → 50000 → 25000 → … → 1，最多 17 步。")
    print("  手算：2^10 = 1024，2^16 = 65536，2^17 = 131072，所以 10 万落在 16 和 17 之间。")

    print()
    print("=" * 64)
    print("⑥ 索引体积估算：10 万行 × 每行约 17 字节")
    print("=" * 64)
    per_row = 11 + 6   # 手机号 11 字节 + 行号（rowid）6 字节
    est = 100_000 * per_row
    print("  理论：每行 手机号 11 字节 + 行号 6 字节 = %d 字节" % per_row)
    print("        %d 行 × %d 字节 = %d 字节 = %.2f MB" % (100_000, per_row, est, est / 1024 / 1024))
    actual = 1.89 * 1024 * 1024   # day38_index.py 实测索引增加约 1.89 MB
    print("  实测：库文件增加约 1.89 MB = %.0f 字节 → 每行约 %.1f 字节" % (actual, actual / 100_000))
    print("  多出的 %.1f 字节是 B 树节点的空隙与页头（索引不是零开销的）" % (actual / 100_000 - per_row))
    print("  换算成 KB：1.89 × 1024 = %.0f KB（day38_index.py 打印约 1936 KB）" % (1.89 * 1024))

    print()
    print("=" * 64)
    print("⑦ 写入放大：每插一行多花多少时间")
    print("=" * 64)
    t_no = 0.093     # 秒（day38_index.py 当次实测）
    t_yes = 0.152
    ratio = Fraction(152, 93)
    print("  无索引 %.3f 秒 ｜ 有索引 %.3f 秒" % (t_no, t_yes))
    print("  倍数 = %.3f ÷ %.3f = %s ≈ %.2f 倍" % (t_yes, t_no, ratio, float(ratio)))
    extra = (t_yes - t_no) * 1_000_000 / 100_000
    print("  多花 %.0f 毫秒 = %d 微秒；÷ 100,000 行 = 每行多 %.2f 微秒" % (
        (t_yes - t_no) * 1000, (t_yes - t_no) * 1_000_000, extra))
    print("  （1 秒 = 1000 毫秒 = 1,000,000 微秒；0.059 秒 = 59 毫秒 = 59,000 微秒）")
    print("  结论：单行看几乎免费，但批量导入百万行时 1.63 倍就很可观 → 大批量导入可先删索引、导完再建。")

    print()
    print("=" * 64)
    print("⑧ 事务守恒账：中途总额 900 ≠ 1000，所以必须回滚")
    print("=" * 64)
    a, b = 700, 300
    print("  开始：A=%d，B=%d，总额=%d" % (a, b, a + b))
    a2 = a - 100
    print("  只做了第 ① 步（A 减 100）：A=%d，B=%d，总额=%d ← 少了 %d，钱消失了！" % (
        a2, b, a2 + b, a + b - (a2 + b)))
    print("  回滚：A 回到 %d，B=%d，总额=%d ✓" % (a, b, a + b))
    print("  正常两步：A=%d，B=%d，总额=%d ✓（总额守恒）" % (a - 100, b + 100, a - 100 + b + 100))
    print("  手算：守恒等式「A + B = 1000」在事务前后都必须成立；中途破坏它 → 回滚。")

    print()
    print("=" * 64)
    print("⑨ 选择性：什么样的列值得建索引")
    print("=" * 64)
    import os
    idx_db = os.path.join(os.path.dirname(os.path.abspath(__file__)), "索引38.db")
    c2 = sqlite3.connect(idx_db)
    n_all = c2.execute("SELECT COUNT(*) FROM 大表").fetchone()[0]
    hz = c2.execute("SELECT COUNT(*) FROM 大表 WHERE 城市 = '杭州'").fetchone()[0]
    for col in ["手机号", "城市", "金额"]:
        distinct = c2.execute("SELECT COUNT(DISTINCT %s) FROM 大表" % col).fetchone()[0]
        sel = Fraction(distinct, n_all)
        print("  %s：去重值 %d 个 ÷ 总行 %d = %s（%.3f%%）" % (
            col, distinct, n_all, sel if distinct < n_all else "1", float(sel) * 100))
    c2.close()
    print("  手机号几乎唯一（选择性 100%）→ 查 1 个号只命中 1 行，索引最值；")
    print("  城市只有 5 个值 → 查「杭州」实测命中 %d 行（%.1f%%），走索引还要回表 %d 次，不如直接全表扫。" % (
        hz, hz / n_all * 100, hz))


if __name__ == "__main__":
    main()
