# -*- coding: utf-8 -*-
"""
day39_errors.py —— 第 39 课·第 10 站：16 个高频坑，每个都现场复现真实报错

原则：不背「要注意什么」，而是亲眼看到报错长什么样、为什么、怎么改。
全部在副本 报错39.db 上做，不污染 留言库39.db。

运行：python day39_errors.py
"""
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "报错39.db")


def show(no, title, fn):
    print("-" * 64)
    print("坑 %02d：%s" % (no, title))
    try:
        r = fn()
        print("  → 没报错，结果：%s" % (r,))
    except Exception as e:
        print("  → %s: %s" % (type(e).__name__, e))


def main():
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # 01 GROUP BY 缺列：不报错但答案没有意义
    def p01():
        rows = cur.execute("""
            SELECT 标签, CASE WHEN LENGTH(留言) >= 20 THEN '长' ELSE '短' END AS 长度档,
                   COUNT(*) AS 条数
            FROM 留言 GROUP BY 标签 ORDER BY 标签
        """).fetchall()
        return [(r["标签"], r["长度档"], r["条数"]) for r in rows]
    show(1, "GROUP BY 缺列（SQLite 不报错，随便挑一行的值，答案误导）", p01)
    print("  改法：SELECT 里的非聚合列必须全部写进 GROUP BY → GROUP BY 标签, 长度档")

    # 02 WHERE 里用聚合函数
    def p02():
        return cur.execute("SELECT 标签, COUNT(*) FROM 留言 WHERE COUNT(*) > 5 GROUP BY 标签").fetchall()
    show(2, "WHERE 里写聚合函数 COUNT(*)（WHERE 比 GROUP BY 先执行）", p02)
    print("  改法：筛组用 HAVING COUNT(*) > 5（HAVING 在分组之后执行）")

    # 03 WHERE 里引用 SELECT 的别名
    def p03():
        return cur.execute("SELECT 标签, COUNT(*) AS 条数 FROM 留言 WHERE 条数 > 5 GROUP BY 标签").fetchall()
    show(3, "WHERE 里用 SELECT 的别名「条数」", p03)
    print("  改法：别名在 SELECT 阶段才产生，WHERE 看不到；把条件写进 HAVING（SQLite 支持 HAVING 用别名）")

    # 04 HAVING 用别名：可以
    def p04():
        rows = cur.execute("SELECT 标签, COUNT(*) AS 条数 FROM 留言 GROUP BY 标签 HAVING 条数 >= 20 ORDER BY 标签").fetchall()
        return [(r["标签"], r["条数"]) for r in rows]
    show(4, "对照：HAVING 用别名「条数」——可以", p04)

    # 05 标量子查询返回多行：不报错，静默取第一行
    def p05():
        r = cur.execute("""
            SELECT 编号, 标签, (SELECT 留言 FROM 留言 WHERE 标签 = '差评') AS 随便一条
            FROM 留言 WHERE 编号 = '003'
        """).fetchone()
        return (r["编号"], r["标签"], r["随便一条"][:20])
    show(5, "标量子查询返回多行（不报错，静默拿第一行，还不是 003 自己的）", p05)
    print("  改法：标量子查询必须保证只返回 1 行（加 LIMIT 1 或聚合 COUNT/MAX）")

    # 06 NOT IN 名单里混进 NULL
    def p06():
        return cur.execute("""
            SELECT COUNT(*) FROM 留言
            WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)
        """).fetchone()[0]
    show(6, "NOT IN 的子查询结果里混进 NULL（整句 0 行）", p06)
    print("  改法：改用 NOT EXISTS，或在子查询里加 WHERE 留言编号 IS NOT NULL")

    # 07 窗口函数写在 WHERE 里（别名）
    def p07():
        return cur.execute("""
            SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC) AS rn
            FROM 留言 WHERE rn <= 3
        """).fetchall()
    show(7, "窗口函数别名写在 WHERE 里", p07)
    print("  改法：套一层子查询 SELECT * FROM (…) WHERE rn <= 3")

    # 08 窗口函数写在 WHERE 里（直接写函数）
    def p08():
        return cur.execute("""
            SELECT 编号 FROM 留言
            WHERE ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC) <= 3
        """).fetchall()
    show(8, "窗口函数直接写在 WHERE 里", p08)

    # 09 窗口函数漏写 OVER
    def p09():
        return cur.execute("SELECT 编号, ROW_NUMBER() FROM 留言 LIMIT 3").fetchall()
    show(9, "用了 ROW_NUMBER() 却漏写 OVER (…)", p09)

    # 10 视图重复建
    def p10():
        return cur.execute("CREATE VIEW v_留言概览 AS SELECT 1").fetchall()
    show(10, "重复建同名视图（报错原文说的是 view … already exists）", p10)
    print("  改法：CREATE VIEW IF NOT EXISTS …，或先 DROP VIEW IF EXISTS")

    # 11 改聚合视图
    def p11():
        return cur.execute("UPDATE v_标签统计 SET 条数 = 1").fetchall()
    show(11, "UPDATE 一个带 GROUP BY 的视图", p11)
    print("  改法：视图只是保存的 SELECT，聚合视图只读；要改就改基表 留言")

    # 12 查不存在的视图
    def p12():
        return cur.execute("SELECT * FROM v_不存在").fetchall()
    show(12, "查一个不存在的视图（SQLite 报 no such table，不是 no such view）", p12)

    # 13 视图的底层表被删
    def p13():
        m = sqlite3.connect(":memory:")
        m.execute("CREATE TABLE t (x INTEGER)")
        m.execute("CREATE VIEW v AS SELECT x FROM t")
        m.execute("DROP TABLE t")
        return m.execute("SELECT * FROM v").fetchall()
    show(13, "底层表被 DROP 后再查视图", p13)
    print("  改法：视图依赖基表；删表前先 DROP VIEW，或改名重建")

    # 14 外键检查没打开：孤儿回复居然能插进去
    def p14():
        c2 = sqlite3.connect(DB)          # 故意不写 PRAGMA foreign_keys = ON
        cur2 = c2.cursor()
        cur2.execute("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES ('999', '团长', '孤儿回复')")
        c2.commit()
        n = cur2.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
        cur2.execute("DELETE FROM 回复 WHERE 留言编号 = '999'")
        c2.commit()
        c2.close()
        return "外键关着时插入成功，回复数变成 %d（已删掉复原）" % n
    show(14, "外键检查没打开：给不存在的留言 999 加回复居然成功", p14)
    print("  改法：每次连接后立刻 conn.execute('PRAGMA foreign_keys = ON')（SQLite 默认是关的！）")

    # 15 LIKE 通配符没转义
    def p15():
        return cur.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE ?", ("%" + "%" + "%",)).fetchone()[0]
    show(15, "用户输入的关键字是 %，直接拼进 LIKE 变成「匹配全部」", p15)
    print("  改法：先转义 \\ % _ 三个字符，再写 LIKE ? ESCAPE '\\' → 返回 0 条")

    # 16 参数个数对不上
    def p16():
        return cur.execute("SELECT * FROM 留言 WHERE 编号 = ? AND 标签 = ?", ("001",)).fetchall()
    show(16, "SQL 里 2 个 ?，只给了 1 个参数", p16)

    # 17 Row 按不存在的列名取值
    def p17():
        r = cur.execute("SELECT 编号, 标签 FROM 留言 WHERE 编号 = '001'").fetchone()
        return r["字数"]
    show(17, "sqlite3.Row 取一个 SELECT 里没有的列名", p17)

    # 18 类没实例化就调实例方法
    def p18():
        class 仓库:
            def 条数(self):
                return 40
        return 仓库.条数()
    show(18, "类没实例化就调实例方法（忘了 () 建对象）", p18)
    print("  改法：先 仓 = 仓库() 再 仓.条数()；或者用 with 仓库() as 仓:")

    conn.close()
    print("-" * 64)
    print("18 个坑复现完毕（全部在副本 报错39.db 上做，主库 留言库39.db 未受影响）")


if __name__ == "__main__":
    main()
