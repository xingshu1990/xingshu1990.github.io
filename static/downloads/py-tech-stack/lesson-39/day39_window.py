# -*- coding: utf-8 -*-
"""
day39_window.py —— 第 39 课·第 4 站：窗口函数（排名、分区、累计）

分组是把很多行「压成一行」；窗口函数是「每行都保留，旁边多开一扇小窗看排名/累计」。
本脚本演示 5 个最常用的：
    ROW_NUMBER / RANK / DENSE_RANK —— 并列时三种编号的差别
    PARTITION BY                    —— 每个标签各自排各的
    SUM() OVER (ORDER BY ...)       —— 累计字数与累计占比
    AVG() OVER (PARTITION BY ...)   —— 每行旁边带上本标签均值（再筛高于均值）
    LAG()                           —— 和上一条比差多少

运行：python day39_window.py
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
    print("1. 差评字数排名：ROW_NUMBER vs RANK vs DENSE_RANK（并列 24/21/19…）")
    print("=" * 64)
    q1 = cur.execute("""
        SELECT 编号, LENGTH(留言) AS 字数,
               ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 行号,
               RANK()       OVER (ORDER BY LENGTH(留言) DESC) AS 跳号名次,
               DENSE_RANK() OVER (ORDER BY LENGTH(留言) DESC) AS 连号名次
        FROM 留言 WHERE 标签 = '差评'
        ORDER BY LENGTH(留言) DESC, 编号
        LIMIT 9
    """).fetchall()
    print("编号 | 字数 | ROW_NUMBER | RANK | DENSE_RANK")
    for r in q1:
        print("  %s |  %2d  |     %2d     |  %2d  |    %2d" % (
            r["编号"], r["字数"], r["行号"], r["跳号名次"], r["连号名次"]))
    print("  读法：字数 24 的两条（006、008）并列第 3 → RANK 下一个跳到 5，DENSE_RANK 下一个是 4，")
    print("        ROW_NUMBER 不管并列硬编 3、4（所以它必须再加一个排序列 编号 才能每次结果一样）。")

    print()
    print("=" * 64)
    print("2. PARTITION BY 标签：每个标签各取最长 2 条")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, 编号, 字数, 组内名次 FROM (
            SELECT 标签, 编号, LENGTH(留言) AS 字数,
                   ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC, 编号) AS 组内名次
            FROM 留言
        )
        WHERE 组内名次 <= 2
        ORDER BY 标签, 组内名次
    """).fetchall()
    for r in q2:
        print("  %s | 第%d名 | %s | %d 字" % (r["标签"], r["组内名次"], r["编号"], r["字数"]))
    print("  注意：窗口函数不能直接写在 WHERE 里（WHERE 先执行），要套一层子查询再筛。")

    print()
    print("=" * 64)
    print("3. 累计字数与累计占比：SUM() OVER (ORDER BY 字数 DESC)")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 编号, 字数, 累计字数, 累计占比 FROM (
            SELECT 编号, LENGTH(留言) AS 字数,
                   SUM(LENGTH(留言)) OVER (
                       ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) AS 累计字数,
                   ROUND(SUM(LENGTH(留言)) OVER (
                       ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) * 100.0 / (SELECT SUM(LENGTH(留言)) FROM 留言 WHERE 标签 = '差评'), 1) AS 累计占比
            FROM 留言 WHERE 标签 = '差评'
        )
        ORDER BY 字数 DESC, 编号
        LIMIT 6
    """).fetchall()
    print("编号 | 字数 | 累计字数 | 累计占比（差评总字数 381）")
    for r in q3:
        print("  %s |  %2d  |   %3d    |  %.1f%%" % (r["编号"], r["字数"], r["累计字数"], r["累计占比"]))
    cross = cur.execute("""
        SELECT 编号, 累计字数, 累计占比 FROM (
            SELECT 编号,
                   SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计字数,
                   ROUND(SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0 / 381, 1) AS 累计占比
            FROM 留言 WHERE 标签 = '差评'
        ) WHERE 累计占比 >= 50.0
        ORDER BY 累计字数 LIMIT 1
    """).fetchone()
    print("  累计占比第一次 >= 50%% 的位置：%s（累计 %d 字，%.1f%%）——一半的抱怨字数集中在 %d 条留言里" % (
        cross["编号"], cross["累计字数"], cross["累计占比"],
        cur.execute("""SELECT COUNT(*) FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计字数 FROM 留言 WHERE 标签='差评'
        ) WHERE 累计字数 <= ?""", (cross["累计字数"],)).fetchone()[0]))

    print()
    print("=" * 64)
    print("4. AVG() OVER (PARTITION BY 标签)：每行带上本标签均值，再筛高于均值")
    print("=" * 64)
    q4 = cur.execute("""
        SELECT 编号, 标签, 字数, 标签均值, 字数 - 标签均值 AS 高出多少 FROM (
            SELECT 编号, 标签, LENGTH(留言) AS 字数,
                   ROUND(AVG(LENGTH(留言)) OVER (PARTITION BY 标签), 2) AS 标签均值
            FROM 留言
        )
        WHERE 字数 > 标签均值
        ORDER BY 标签, 字数 DESC, 编号
    """).fetchall()
    print("  高于本标签均值：%d 条（好评 %d / 差评 %d）" % (
        len(q4), sum(1 for r in q4 if r["标签"] == "好评"), sum(1 for r in q4 if r["标签"] == "差评")))
    for r in q4[:4]:
        print("  %s | %s | %d 字 | 均值 %.2f | 高出 %.2f" % (
            r["编号"], r["标签"], r["字数"], r["标签均值"], r["高出多少"]))
    print("  ……（其余略，完整列表见第 8 站自检）")

    print()
    print("=" * 64)
    print("5. LAG()：差评按字数从长到短排，每条比上一条少几字")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 编号, 字数, 上一条字数, 字数 - 上一条字数 AS 少几字 FROM (
            SELECT 编号, LENGTH(留言) AS 字数,
                   LAG(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 上一条字数
            FROM 留言 WHERE 标签 = '差评'
        )
        ORDER BY 字数 DESC, 编号
        LIMIT 6
    """).fetchall()
    for r in q5:
        diff = "（第一条无上一条）" if r["少几字"] is None else "%+d" % r["少几字"]
        print("  %s | %d 字 | 上一条 %s | 差 %s" % (
            r["编号"], r["字数"], r["上一条字数"], diff))
    print("  读法：LAG 取同一窗口里上一行的值；第一行没有上一行，结果是 NULL（不是 0）。")

    conn.close()


if __name__ == "__main__":
    main()
