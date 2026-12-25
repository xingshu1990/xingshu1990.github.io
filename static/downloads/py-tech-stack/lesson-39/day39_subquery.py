# -*- coding: utf-8 -*-
"""
day39_subquery.py —— 第 39 课·第 5 站：子查询（一句话里套一句话）

把「先算一个小结果，再拿它当条件/当表」写成一句 SQL。本脚本演示 7 种用法 + 1 个 NULL 陷阱：
    1. 标量子查询：整表平均字数 17.40
    2. 相关子查询：每行去比「本标签自己的均值」（高于均值 16 条）
    3. SELECT 列表里的标量子查询：每行旁边显示本标签均值与差值
    4. FROM 里的子查询（派生表）：先 GROUP BY 再 JOIN 回原表，结果与 2 一致
    5. IN / NOT IN：有回复 10 条 / 无回复 30 条
    6. NOT IN 遇 NULL 的坑：返回 0 行；换成 NOT EXISTS 得 30 行
    7. HAVING 里的子查询：平均字数高于全表均值的标签（只有差评）
    8. WITH（CTE）：给子查询起个临时名字，读起来像步骤说明

运行：python day39_subquery.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=" * 64)
    print("1. 标量子查询：只吐一个格子（一行一列）")
    print("=" * 64)
    r = cur.execute("SELECT COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数, "
                    "ROUND(AVG(LENGTH(留言)), 2) AS 平均字数 FROM 留言").fetchone()
    print("  全表：%d 条 / %d 字 / 平均 %.2f 字" % (r["条数"], r["总字数"], r["平均字数"]))
    r2 = cur.execute("SELECT (SELECT COUNT(*) FROM 留言) AS 留言数, "
                     "(SELECT COUNT(*) FROM 回复) AS 回复数, "
                     "(SELECT COUNT(*) FROM 助手历史) AS 历史数").fetchone()
    print("  SELECT 列表里放三个标量子查询：留言 %d / 回复 %d / 助手历史 %d" % (
        r2["留言数"], r2["回复数"], r2["历史数"]))

    print()
    print("=" * 64)
    print("2. 相关子查询：每行都拿「自己标签」的均值来比")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 编号, 标签, LENGTH(留言) AS 字数 FROM 留言 m
        WHERE LENGTH(m.留言) > (
            SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签
        )
        ORDER BY 标签, 字数 DESC, 编号
    """).fetchall()
    good = [r["编号"] for r in q2 if r["标签"] == "好评"]
    bad = [r["编号"] for r in q2 if r["标签"] == "差评"]
    print("  高于本标签均值：%d 条（好评 %d / 差评 %d）" % (len(q2), len(good), len(bad)))
    print("    好评：%s" % " ".join(good))
    print("    差评：%s" % " ".join(bad))
    print("  内层子查询用了外层 m.标签 → 外层每来一行，内层就重算一次（40 行就重算 40 次）。")

    print()
    print("=" * 64)
    print("3. SELECT 列表里的标量子查询：每行旁边带上本标签均值")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 编号, 标签, LENGTH(留言) AS 字数,
               (SELECT ROUND(AVG(LENGTH(m2.留言)), 2) FROM 留言 m2 WHERE m2.标签 = m.标签) AS 标签均值,
               ROUND(LENGTH(m.留言) - (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签), 2) AS 高出
        FROM 留言 m
        WHERE 编号 IN ('001', '009', '021', '024')
        ORDER BY 编号
    """).fetchall()
    for r in q3:
        print("  %s | %s | %2d 字 | 均值 %.2f | 高出 %+.2f" % (
            r["编号"], r["标签"], r["字数"], r["标签均值"], r["高出"]))

    print()
    print("=" * 64)
    print("4. FROM 里的子查询（派生表）：先分组，再 JOIN 回原表")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT m.编号, m.标签, LENGTH(m.留言) AS 字数, ROUND(a.均值, 2) AS 标签均值
        FROM 留言 m
        JOIN (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a
          ON a.标签 = m.标签
        WHERE LENGTH(m.留言) > a.均值
        ORDER BY m.标签, 字数 DESC, m.编号
    """).fetchall()
    same_ids = [r["编号"] for r in q4] == [r["编号"] for r in q2]
    print("  派生表版本同样得到 %d 条，与第 2 步逐条一致？ %s" % (len(q4), same_ids))
    print("  区别：派生表只分组算 1 次（2 行），再 JOIN 40 行；相关子查询要算 40 次。")

    print()
    print("=" * 64)
    print("5. IN / NOT IN：有回复 10 条，无回复 30 条")
    print("=" * 64)
    replied = cur.execute("SELECT 编号 FROM 留言 WHERE 编号 IN (SELECT 留言编号 FROM 回复) ORDER BY 编号").fetchall()
    noreply = cur.execute("SELECT 编号 FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复) ORDER BY 编号").fetchall()
    print("  有回复 %d 条：%s" % (len(replied), " ".join(r["编号"] for r in replied)))
    print("  无回复 %d 条（前 10 个）：%s" % (len(noreply), " ".join(r["编号"] for r in noreply[:10])))
    print("  差评里未回复：%d 条" % cur.execute(
        "SELECT COUNT(*) FROM 留言 WHERE 标签 = '差评' AND 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0])

    print()
    print("=" * 64)
    print("6. NULL 陷阱：NOT IN 的名单里只要混进一个 NULL，整句就 0 行")
    print("=" * 64)
    print("  SELECT 'A' NOT IN ('A', NULL) →", cur.execute("SELECT 'A' NOT IN ('A', NULL)").fetchone()[0])
    print("  SELECT 'B' NOT IN ('A', NULL) →", cur.execute("SELECT 'B' NOT IN ('A', NULL)").fetchone()[0])
    bad_null = cur.execute("""
        SELECT COUNT(*) FROM 留言
        WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)
    """).fetchone()[0]
    good_exists = cur.execute("""
        SELECT COUNT(*) FROM 留言 m
        WHERE NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)
    """).fetchone()[0]
    print("  NOT IN（名单里混 NULL）→ %d 行（全被吞了！）" % bad_null)
    print("  NOT EXISTS 同样的问题      → %d 行（正确）" % good_exists)
    print("  原因：x NOT IN ('A', NULL) 等价于 x<>'A' AND x<>NULL，而 x<>NULL 结果是 NULL（不知道），")
    print("        WHERE 只留结果为 True 的行 → 一行都不留。")

    print()
    print("=" * 64)
    print("7. HAVING 里的子查询：平均字数高于全表均值的标签")
    print("=" * 64)
    q7 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
        FROM 留言
        GROUP BY 标签
        HAVING AVG(LENGTH(留言)) > (SELECT AVG(LENGTH(留言)) FROM 留言)
        ORDER BY 平均字数 DESC
    """).fetchall()
    for r in q7:
        print("  %s：%d 条，平均 %.2f 字（全表均值 17.40）" % (r["标签"], r["条数"], r["平均字数"]))

    print()
    print("=" * 64)
    print("8. WITH（CTE）：给子查询起个临时名字，一句拆成两步读")
    print("=" * 64)
    q8 = cur.execute("""
        WITH 标签统计 AS (
            SELECT 标签, COUNT(*) AS 条数, AVG(LENGTH(留言)) AS 均值
            FROM 留言 GROUP BY 标签
        )
        SELECT t.标签, t.条数, ROUND(t.均值, 2) AS 均值,
               (SELECT COUNT(*) FROM 留言 m WHERE m.标签 = t.标签 AND LENGTH(m.留言) > t.均值) AS 高于均值条数
        FROM 标签统计 t ORDER BY t.标签
    """).fetchall()
    for r in q8:
        print("  %s：%d 条，均值 %.2f，高于均值 %d 条" % (r["标签"], r["条数"], r["均值"], r["高于均值条数"]))

    conn.close()


if __name__ == "__main__":
    main()
