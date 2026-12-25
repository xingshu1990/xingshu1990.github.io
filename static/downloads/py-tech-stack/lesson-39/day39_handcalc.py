# -*- coding: utf-8 -*-
"""
day39_handcalc.py —— 第 39 课·第 9 站：手算 10 段（用 Fraction 精确算，不靠计算器）

数学薄弱不用怕：本课只用 6 种小学算术 —— 乘法数格子、百分比、平均数、分数比较、累计求和、页数除法。
每段先写算式，再给结果；结果与 SQL 实测逐项一致。

运行：python day39_handcalc.py
"""
from fractions import Fraction


def pct(fr):
    """把分数变成保留 1 位小数的百分比字符串。"""
    return "%.1f%%" % (float(fr) * 100)


def main():
    print("=" * 64)
    print("第 1 段：乘法数格子——两个维度一起看有几格")
    print("=" * 64)
    print("  标签 2 种（好评/差评）× 长度档 2 种（长/短）= %d 格" % (2 * 2))
    print("  三列：标签 2 × 长度档 2 × 是否退款 2 = %d 格；实际非零 6 格 → 空格 2 格，空格率 2/8 = %s" % (
        2 * 2 * 2, pct(Fraction(2, 8))))
    print("  单看标签 2 行 + 单看长度档 2 行 = 4 行，但这是「各自汇总」，不是「交叉格子」：")
    print("    标签汇总：好评 20 / 差评 20；长度档汇总：长 9 / 短 31；交叉格子：18 / 2 / 13 / 7")
    print("  验算：18 + 2 + 13 + 7 = %d（= 40 条，一条不多一条不少）" % (18 + 2 + 13 + 7))

    print()
    print("=" * 64)
    print("第 2 段：百分比与百分点——差评里长留言更爱提退款吗")
    print("=" * 64)
    long_rate = Fraction(4, 7)
    short_rate = Fraction(4, 13)
    all_bad = Fraction(8, 20)
    print("  差评长留言（>=20 字）：4 / 7 = %s（%.2f%%）" % (long_rate, float(long_rate) * 100))
    print("  差评短留言（<20 字）：4 / 13 = %s（%.2f%%）" % (short_rate, float(short_rate) * 100))
    print("  差多少个百分点：57.1 - 30.8 = 26.3 个百分点（直接相减，叫「百分点」；精确值 26.37 个百分点）")
    print("  相对是几倍：(4/7) ÷ (4/13) = 13/7 = %.4f ≈ 1.86 倍（相除，叫「倍」）" % float(long_rate / short_rate))
    print("  全部差评退款率：8 / 20 = %s（%s）" % (all_bad, pct(all_bad)))
    print("  注意：长留言 7 条里 4 条提退款，短留言 13 条里 4 条提退款——条数一样，比例差 1.86 倍，")
    print("        因为分母不同（7 vs 13）。比比例一定要看分母。")

    print()
    print("=" * 64)
    print("第 3 段：组内占比 vs 全表占比")
    print("=" * 64)
    cells = [("好评-长", 2), ("好评-短", 18), ("差评-长", 7), ("差评-短", 13)]
    for name, n in cells:
        label = name.split("-")[0]
        label_total = 20
        print("  %s：%2d 条 ｜ 占本标签 %s（%d/20）｜ 占全表 %s（%d/40）" % (
            name, n, pct(Fraction(n, label_total)), n, pct(Fraction(n, 40)), n))
    print("  占全表合计：5.0%% + 45.0%% + 17.5%% + 32.5%% = %s" % pct(
        Fraction(2, 40) + Fraction(18, 40) + Fraction(7, 40) + Fraction(13, 40)))
    print("  占本标签合计：好评 10% + 90% = 100%；差评 35% + 65% = 100%")

    print()
    print("=" * 64)
    print("第 4 段：累计占比——一半的抱怨字数集中在几条里")
    print("=" * 64)
    total = 381
    lens = [31, 30, 24, 24, 21, 21, 20, 19, 19, 18, 18, 18, 16, 15, 15, 15, 15, 14, 14, 14]
    assert sum(lens) == total and len(lens) == 20
    cum = 0
    for i, x in enumerate(lens[:9], start=1):
        cum += x
        if i in (1, 3, 8, 9):
            print("  前 %d 条：累计 %3d 字 / 381 = %s（%.2f%%）" % (
                i, cum, pct(Fraction(cum, total)), cum / total * 100))
    print("  50%% 的门槛：381 × 50%% = %.1f 字；前 8 条累计 190 字（%s）没过线，第 9 条跨过 → 9 条" % (
        total * 0.5, pct(Fraction(190, total))))

    print()
    print("=" * 64)
    print("第 5 段：窗口排名——并列时 RANK / DENSE_RANK / ROW_NUMBER 各给几号")
    print("=" * 64)
    from collections import Counter
    cnt = Counter(lens)
    print("  差评字数分布（字:条数）：", dict(sorted(cnt.items(), reverse=True)))
    distinct = len(cnt)
    print("  不同字数有 %d 种 → DENSE_RANK 最大名次 = %d" % (distinct, distinct))
    print("  并列的 14 字有 3 条，排在最后：前面 17 条 → RANK 从第 18 名开始，3 条并列第 18 → RANK 最大 = 18")
    print("  验算前面 17 条：%d" % (len(lens) - cnt[14]))
    print("  ROW_NUMBER 不管并列：1..20，最大 = 20")
    print("  三条并列 24 字的例子：ROW_NUMBER 3、4 ｜ RANK 3、3 ｜ DENSE_RANK 3、3（下一条 21 字：RANK 5，DENSE 4）")

    print()
    print("=" * 64)
    print("第 6 段：相关子查询要算多少次（理论比较次数，不是耗时）")
    print("=" * 64)
    n = 40
    corr = n * n
    derived = n + n
    print("  相关子查询：外层 40 行，每行内层扫 40 行求均值 → 40 × 40 = %d 行次" % corr)
    print("  派生表：先 GROUP BY 扫 40 行算出 2 行均值，再 JOIN 扫 40 行 → 40 + 40 = %d 行次" % derived)
    print("  倍数：%d ÷ %d = %d 倍" % (corr, derived, corr // derived))
    print("  说明：这是「扫描行次」的理论值，不是毫秒实测；40 行太小，两者耗时都不到 0.1 毫秒，")
    print("        但数据涨到 10 万行时，100000² = 100 亿 vs 200000，差距会变成灾难。")

    print()
    print("=" * 64)
    print("第 7 段：三值逻辑——NOT IN 遇 NULL 吞掉多少行")
    print("=" * 64)
    print("  未回复留言正确数量：40 - 10 = 30 条")
    print("  NOT IN（名单 10 个编号 + 1 个 NULL）：返回 0 行，吞掉 30 条，正确率 0/30 = %s" % pct(Fraction(0, 30)))
    print("  NOT EXISTS：返回 30 行，正确率 30/30 = %s" % pct(Fraction(30, 30)))
    print("  单个值试算：'B' NOT IN ('A', NULL) = ('B'<>'A') AND ('B'<>NULL) = TRUE AND NULL = NULL")
    print("  WHERE 只留 TRUE → NULL 被丢；TRUE 的 1 个值（'A'）也被 <>'A' 否掉 → 整句 0 行")

    print()
    print("=" * 64)
    print("第 8 段：视图占多少空间——页数除法")
    print("=" * 64)
    size = 61440
    page = 4096
    print("  建视图前后库大小都是 %d 字节 → 差 0 字节" % size)
    print("  %d ÷ %d = %d 页（每页 4096 字节）" % (size, page, size // page))
    print("  3 个视图只往目录 sqlite_master 写 3 行 SQL 文本（约 300 字节），原页还有空位 → 新增 0 页，占 0.0%")
    print("  对比：如果视图复制 40 行数据，按每行约 60 字节算 → 40 × 60 = %d 字节，约 0.6 页" % (40 * 60))

    print()
    print("=" * 64)
    print("第 9 段：幂等——UPSERT 跑 n 批后历史表几行")
    print("=" * 64)
    for batches in (1, 2, 3, 10):
        print("  跑 %2d 批：助手历史 %d 行（主键去重）｜ 运行日志 %d 行（追加）｜ 若普通 INSERT 且不去重：%d 行" % (
            batches, 19, batches, 19 * batches))
    print("  第 2 批对比：UPSERT 19 行 vs 不去重 38 行，少存 19 行 = 50.0%")
    print("  幂等 = 同一操作做 1 次和做 n 次，结果一样（19 = 19）；日志不幂等，它是「流水账」，必须每次 +1。")

    print()
    print("=" * 64)
    print("第 10 段：小样本下 SQLite 比 JSON 大——除法与直觉")
    print("=" * 64)
    json_size = 22181
    db_size = 61440
    print("  助手记录.json：%d 字节 ÷ 19 条 = %.1f 字节/条" % (json_size, json_size / 19))
    print("  留言库39.db：%d 字节（含 40 留言 + 2 标签说明 + 10 回复 + 19 历史 + 2 日志 + 3 索引 + 2 视图）" % db_size)
    print("  整库 ÷ 73 行数据 = %.1f 字节/行（索引与页头也摊在里面）" % (db_size / 73))
    print("  整库是 JSON 的 %.2f 倍（61440 ÷ 22181）——小样本下 SQLite 反而更占地方。" % (db_size / json_size))
    print("  为什么还选它：页是固定的 4096 字节，数据从 19 条涨到 19000 条，库大约线性涨；")
    print("  而 JSON 每次查询都要整包读进内存、每次写入都要整包重写。小数据比体积，大数据比「查得快、改不乱」。")


if __name__ == "__main__":
    main()
