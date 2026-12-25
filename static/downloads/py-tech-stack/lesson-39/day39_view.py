# -*- coding: utf-8 -*-
"""
day39_view.py —— 第 39 课·第 6 站：视图（把常用查询存成名字）

视图 = 给一句 SELECT 起个名字存进数据库目录。它不复制数据，每次被查到时才现场执行。
本脚本演示：
    1. 建 3 个视图：v_留言概览（加字数/退款两列）、v_标签统计（视图套视图）、v_未回复差评
    2. 像查表一样查视图；sqlite_master 里 type='view'
    3. 视图不存数据：改基表 → 视图立刻跟着变；回滚 → 又变回去
    4. 视图文件体积：建视图前后 .db 文件大小对比
    5. 视图不能带参数 → 想要「传关键字查」只能每次写 WHERE 或封装成函数（下一站）
    6. 三个真实报错：重复建、改聚合视图、查不存在的视图
    7. 清理：DROP VIEW（保留 v_留言概览 与 v_标签统计 给后面的脚本用）

运行：python day39_view.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


def main():
    size0 = os.path.getsize(DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 先清理同名视图，保证脚本可以重复运行
    for v in ("v_留言概览", "v_标签统计", "v_未回复差评", "v_不存在"):
        cur.execute("DROP VIEW IF EXISTS %s" % v)
    conn.commit()

    print("=" * 64)
    print("1. 建 3 个视图")
    print("=" * 64)
    cur.execute("""
        CREATE VIEW v_留言概览 AS
        SELECT 编号, 留言, 标签, LENGTH(留言) AS 字数,
               CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END AS 提及退款
        FROM 留言
    """)
    cur.execute("""
        CREATE VIEW v_标签统计 AS
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(AVG(字数), 2) AS 平均字数,
               SUM(提及退款) AS 退款条数,
               ROUND(SUM(提及退款) * 100.0 / COUNT(*), 1) AS 退款提及率
        FROM v_留言概览 GROUP BY 标签
    """)
    cur.execute("""
        CREATE VIEW v_未回复差评 AS
        SELECT 编号, 留言, LENGTH(留言) AS 字数
        FROM 留言 m
        WHERE 标签 = '差评'
          AND NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)
    """)
    conn.commit()
    print("  已建：v_留言概览 / v_标签统计 / v_未回复差评")
    for r in cur.execute("SELECT type, name FROM sqlite_master WHERE type = 'view' ORDER BY name"):
        print("  sqlite_master → %s | %s" % (r["type"], r["name"]))

    print()
    print("=" * 64)
    print("2. 像查表一样查视图")
    print("=" * 64)
    print("  v_标签统计：")
    for r in cur.execute("SELECT * FROM v_标签统计 ORDER BY 标签"):
        print("    %s | %d 条 | 平均 %.2f 字 | 退款 %d 条 | %.1f%%" % (
            r["标签"], r["条数"], r["平均字数"], r["退款条数"], r["退款提及率"]))
    print("  v_未回复差评：%d 条" % cur.execute("SELECT COUNT(*) FROM v_未回复差评").fetchone()[0])
    top = cur.execute("SELECT 编号, 字数 FROM v_未回复差评 ORDER BY 字数 DESC, 编号 LIMIT 3").fetchall()
    print("    最长 3 条：%s" % " / ".join("%s(%d字)" % (r["编号"], r["字数"]) for r in top))
    one = cur.execute("SELECT * FROM v_留言概览 WHERE 编号 = '002'").fetchone()
    print("  v_留言概览 002：%s | %d 字 | 提及退款=%d" % (one["标签"], one["字数"], one["提及退款"]))
    print("  视图也能继续筛：SELECT * FROM v_留言概览 WHERE 提及退款 = 1 AND 标签 = '差评' → %d 条" % (
        cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 提及退款 = 1 AND 标签 = '差评'").fetchone()[0]))

    print()
    print("=" * 64)
    print("3. 视图不存数据：基表一改，视图立刻变；回滚又变回去")
    print("=" * 64)
    before = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    conn.execute("BEGIN")
    conn.execute("UPDATE 留言 SET 留言 = 留言 || '（补录）' WHERE 编号 = '002'")
    mid = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    conn.rollback()
    after = cur.execute("SELECT 字数 FROM v_留言概览 WHERE 编号 = '002'").fetchone()[0]
    print("  002 字数：改前 %d → 未提交时查视图 %d → 回滚后再查 %d" % (before, mid, after))
    print("  结论：视图里没有存一份 40 行的副本，它只是「记住了一句 SQL」。")

    print()
    print("=" * 64)
    print("4. 建视图前后文件大小（视图不复制数据）")
    print("=" * 64)
    conn.commit()
    size1 = os.path.getsize(DB)
    print("  建 3 个视图前：%d 字节 ｜ 建完后：%d 字节 ｜ 差值：%+d 字节" % (size0, size1, size1 - size0))
    print("  （SQLite 按 4096 字节一页分配；视图只往目录 sqlite_master 里写几行 SQL 文本，")
    print("   原来的页还有空位时文件甚至一个字节都不长。）")

    print()
    print("=" * 64)
    print("5. 视图不能带参数：想传关键字只能自己写 WHERE")
    print("=" * 64)
    kw = "退款"
    n = cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 留言 LIKE ?", ("%" + kw + "%",)).fetchone()[0]
    print("  查 v_留言概览 里含「%s」的：%d 条（参数是查询时传的，不是视图定义里带的）" % (kw, n))
    print("  如果这个「按关键字 + 标签 + 分页查」被调用 5 次以上 → 该封装成 Python 函数/类方法了。")

    print()
    print("=" * 64)
    print("6. 三个真实报错")
    print("=" * 64)
    for label, sql in [
        ("重复建同名视图", "CREATE VIEW v_留言概览 AS SELECT 1"),
        ("改聚合视图", "UPDATE v_标签统计 SET 条数 = 1"),
        ("查不存在的视图", "SELECT * FROM v_不存在"),
    ]:
        try:
            cur.execute(sql)
            print("  %s：居然成功？" % label)
        except sqlite3.OperationalError as e:
            print("  %s → OperationalError: %s" % (label, e))

    print()
    print("=" * 64)
    print("7. DROP VIEW：删掉演示用的 v_未回复差评，保留前两个")
    print("=" * 64)
    cur.execute("DROP VIEW v_未回复差评")
    conn.commit()
    print("  剩余视图：", [r["name"] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type = 'view' ORDER BY name")])
    print("  最终库大小：%d 字节（初始 %d 字节）" % (os.path.getsize(DB), size0))

    conn.close()


if __name__ == "__main__":
    main()
