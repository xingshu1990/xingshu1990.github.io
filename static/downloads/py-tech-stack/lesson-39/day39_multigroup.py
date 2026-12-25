# -*- coding: utf-8 -*-
"""
day39_multigroup.py —— 第 39 课·第 3 站：多列分组（两个维度一起看）

一个维度不够用：只看标签（好评/差评）看不出「长留言是不是更爱退款」；
把 标签 × 长度档 两个维度一起 GROUP BY，一张表就变成「格子账」。
本脚本演示：
    1. 单列分组（标签 / 长度档）各自看
    2. 两列分组：标签 × 长度档（4 格）
    3. 两列分组：标签 × 是否提及退款（4 格）
    4. 三列分组：标签 × 长度档 × 是否提及退款（8 格里 6 格非零）
    5. HAVING 筛组：只留条数 >= 5 的格子
    6. GROUP_CONCAT：把每格的留言编号串成一列
    7. UNION ALL 拼「合计行」（SQLite 没有 ROLLUP，顺手看真实报错）
    8. 与 day39_baseline.py 的纯 Python 结果逐格对账

运行：python day39_multigroup.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")

BUCKET = "CASE WHEN LENGTH(留言) >= 20 THEN '长(>=20字)' ELSE '短(<20字)' END"
REFUND = "CASE WHEN 留言 LIKE '%退款%' THEN '提及退款' ELSE '未提及' END"


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=" * 64)
    print("1. 单列分组：标签（2 行）、长度档（2 行）——各看各的")
    print("=" * 64)
    for r in cur.execute("SELECT 标签, COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数 "
                         "FROM 留言 GROUP BY 标签 ORDER BY 标签"):
        print("  标签 %s：%2d 条，平均 %.2f 字" % (r["标签"], r["条数"], r["平均字数"]))
    for r in cur.execute("SELECT %s AS 长度档, COUNT(*) AS 条数 FROM 留言 GROUP BY 长度档 ORDER BY 长度档" % BUCKET):
        print("  %s：%2d 条" % (r["长度档"], r["条数"]))

    print()
    print("=" * 64)
    print("2. 两列分组：标签 × 长度档（4 格）——和 baseline A 对账")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, %s AS 长度档,
               COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
        FROM 留言
        GROUP BY 标签, 长度档
        ORDER BY 标签, 长度档
    """ % BUCKET).fetchall()
    print("标签 | 长度档 | 条数 | 总字数 | 平均字数")
    for r in q2:
        print("  %s | %s | %2d | %3d | %.2f" % (
            r["标签"], r["长度档"], r["条数"], r["总字数"], r["平均字数"]))
    print("  行数 = %d（= 2 标签 × 2 长度档）" % len(q2))

    print()
    print("=" * 64)
    print("3. 两列分组：标签 × 是否提及退款（4 格）")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 标签, %s AS 退款,
               COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言 m2 WHERE m2.标签 = m.标签), 1) AS 占本标签百分比
        FROM 留言 m
        GROUP BY 标签, 退款
        ORDER BY 标签, 退款
    """ % REFUND).fetchall()
    for r in q3:
        print("  %s | %s | %2d 条 | 占本标签 %.1f%%" % (
            r["标签"], r["退款"], r["条数"], r["占本标签百分比"]))
    print("  实际返回 %d 行：好评×提及退款 0 条 → 这个格子根本不出现（GROUP BY 不会补 0 行）" % len(q3))

    print()
    print("=" * 64)
    print("4. 三列分组：标签 × 长度档 × 是否退款（理论 2×2×2=8 格）")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT 标签, %s AS 长度档, %s AS 退款, COUNT(*) AS 条数
        FROM 留言
        GROUP BY 标签, 长度档, 退款
        ORDER BY 标签, 长度档, 退款
    """ % (BUCKET, REFUND)).fetchall()
    for r in q4:
        print("  %s | %s | %s | %d 条" % (r["标签"], r["长度档"], r["退款"], r["条数"]))
    print("  实际返回 %d 行（8 个格子里只有 %d 个非空格）" % (len(q4), len(q4)))

    print()
    print("=" * 64)
    print("5. HAVING 筛组：只留条数 >= 5 的格子")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 标签, %s AS 长度档, COUNT(*) AS 条数
        FROM 留言
        GROUP BY 标签, 长度档
        HAVING COUNT(*) >= 5
        ORDER BY 条数 DESC, 标签
    """ % BUCKET).fetchall()
    for r in q5:
        print("  %s | %s | %d 条" % (r["标签"], r["长度档"], r["条数"]))
    print("  被筛掉的格子：好评 长(>=20字) 2 条（不足 5 条）")

    print()
    print("=" * 64)
    print("6. GROUP_CONCAT：把每格的留言编号串成一列")
    print("=" * 64)
    q6 = cur.execute("""
        SELECT 标签, %s AS 长度档, COUNT(*) AS 条数, GROUP_CONCAT(编号, ' ') AS 编号串
        FROM 留言
        GROUP BY 标签, 长度档
        ORDER BY 标签, 长度档
    """ % BUCKET).fetchall()
    for r in q6:
        print("  %s | %s | %d 条 | %s" % (r["标签"], r["长度档"], r["条数"], r["编号串"]))

    print()
    print("=" * 64)
    print("7. 合计行：UNION ALL 拼一行（SQLite 没有 ROLLUP）")
    print("=" * 64)
    q7 = cur.execute("""
        SELECT 标签, 长度档, 条数 FROM (
            SELECT 标签, %s AS 长度档, COUNT(*) AS 条数, 0 AS 排序键
            FROM 留言 GROUP BY 标签, 长度档
            UNION ALL
            SELECT '合计', '全部', COUNT(*), 1 FROM 留言
        )
        ORDER BY 排序键, 标签, 长度档
    """ % BUCKET).fetchall()
    for r in q7:
        print("  %s | %s | %d 条" % (r["标签"], r["长度档"], r["条数"]))
    try:
        cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY ROLLUP(标签)").fetchall()
    except sqlite3.OperationalError as e:
        print("  试写 GROUP BY ROLLUP(标签) → OperationalError: %s" % e)

    print()
    print("=" * 64)
    print("8. 与纯 Python 结果逐格对账")
    print("=" * 64)
    import csv
    py_cells = {}
    with open(os.path.join(HERE, "标注留言.csv"), encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            b = "长(>=20字)" if len(row["留言"]) >= 20 else "短(<20字)"
            key = (row["标签"], b)
            py_cells[key] = py_cells.get(key, 0) + 1
    sql_cells = {(r["标签"], r["长度档"]): r["条数"] for r in q2}
    same = (py_cells == sql_cells)
    print("  Python 4 格：", dict(sorted(py_cells.items())))
    print("  SQL    4 格：", dict(sorted(sql_cells.items())))
    print("  逐格一致？", same)

    conn.close()


if __name__ == "__main__":
    main()
