# -*- coding: utf-8 -*-
"""
day38_agg.py —— 第 38 课·第 4 站：SQL 聚合（GROUP BY / COUNT / AVG / HAVING / CASE）

第 1 站用 Python 写了 4 段循环；本脚本把 40 条标注留言装进库，用 SQL 一句一句重做，
数字必须和第 1 站完全一致（后面自检脚本会逐项断言）。

重点：
    COUNT(*) 数行数；COUNT(列) 不数 NULL；COUNT(DISTINCT 列) 去重后数
    GROUP BY 分组；HAVING 对分组结果再筛选（WHERE 筛行，HAVING 筛组）
    CASE WHEN 在 SQL 里写 if/else；LIKE '%词%' 做包含匹配

用法：
    python day38_agg.py
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言统计38.db")


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,
            留言 TEXT NOT NULL,
            标签 TEXT NOT NULL
        )
    """)
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    conn.commit()
    print("已导入 %d 条留言到 留言统计38.db" % len(rows))

    print()
    print("=" * 64)
    print("一、GROUP BY：一句话替代第 1 站的问题 1")
    print("=" * 64)
    q = """
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1) AS 占比
        FROM 留言
        GROUP BY 标签
        ORDER BY 条数 DESC, 标签
    """
    print("SQL：按标签分组数条数 + 算占比")
    for 标签, 条数, 占比 in cur.execute(q):
        print("  %s ｜ %d 条 ｜ 占 %.1f%%" % (标签, 条数, 占比))
    print("（100.0 里的 .0 不能省：整数除整数在 SQLite 里会截成 0，乘 100.0 才变成小数）")

    print()
    print("=" * 64)
    print("二、AVG / SUM / MIN / MAX：一句话替代问题 2（平均字数）")
    print("=" * 64)
    q = """
        SELECT 标签, COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数,
               MIN(LENGTH(留言)) AS 最短, MAX(LENGTH(留言)) AS 最长
        FROM 留言
        GROUP BY 标签
        ORDER BY 标签
    """
    print("标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长")
    for r in cur.execute(q):
        print("  %s | %d | %d | %.2f | %d | %d" % r)
    r = cur.execute(
        "SELECT COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2) FROM 留言").fetchone()
    print("全部 | %d | %d | %.2f" % r)

    print()
    print("=" * 64)
    print("三、WHERE + LIKE：一句话替代问题 3（提到退款的留言）")
    print("=" * 64)
    ids = [r[0] for r in cur.execute(
        "SELECT 编号 FROM 留言 WHERE 留言 LIKE ? ORDER BY 编号", ("%退款%",))]
    print("提到「退款」的编号：%s（共 %d 条）" % ("、".join(ids), len(ids)))
    print("它们的标签分布：", cur.execute(
        "SELECT 标签, COUNT(*) FROM 留言 WHERE 留言 LIKE ? GROUP BY 标签",
        ("%退款%",)).fetchall())

    print()
    print("=" * 64)
    print("四、CASE WHEN + 交叉统计：差评 × 是否提到退款（第 18 课的列联表）")
    print("=" * 64)
    q = """
        SELECT 标签,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到退款,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 0 ELSE 1 END) AS 未提退款,
               COUNT(*) AS 合计
        FROM 留言
        GROUP BY 标签
        ORDER BY 标签
    """
    print("标签 | 提到退款 | 未提退款 | 合计 | 提到占比")
    for 标签, 提, 未, 合 in cur.execute(q):
        print("  %s | %d | %d | %d | %.1f%%" % (标签, 提, 未, 合, 提 / 合 * 100))
    print("SQL 版的「交叉表」：CASE WHEN 把条件变成 1/0，再用 SUM 加起来就是计数。")

    print()
    print("=" * 64)
    print("五、HAVING：对分组结果再筛（WHERE 筛行，HAVING 筛组）")
    print("=" * 64)
    q = """
        SELECT '团长' AS 关键词, COUNT(*) AS 次数 FROM 留言 WHERE 留言 LIKE '%团长%'
        UNION ALL SELECT '配送', COUNT(*) FROM 留言 WHERE 留言 LIKE '%配送%'
        UNION ALL SELECT '包装', COUNT(*) FROM 留言 WHERE 留言 LIKE '%包装%'
        UNION ALL SELECT '苹果', COUNT(*) FROM 留言 WHERE 留言 LIKE '%苹果%'
        UNION ALL SELECT '新鲜', COUNT(*) FROM 留言 WHERE 留言 LIKE '%新鲜%'
        UNION ALL SELECT '价格', COUNT(*) FROM 留言 WHERE 留言 LIKE '%价格%'
        UNION ALL SELECT '自提点', COUNT(*) FROM 留言 WHERE 留言 LIKE '%自提点%'
        UNION ALL SELECT '缺货', COUNT(*) FROM 留言 WHERE 留言 LIKE '%缺货%'
    """
    print("8 个关键词被多少条留言提到（按次数排序，HAVING 只留 >= 5 次）：")
    rows = cur.execute(
        "SELECT 关键词, 次数 FROM (" + q + ") WHERE 次数 >= 5 ORDER BY 次数 DESC, 关键词").fetchall()
    # 上面演示的是「子查询 + WHERE」；HAVING 的等价写法放在下面：
    rows2 = cur.execute(
        "SELECT 关键词, 次数 FROM (" + q + ") GROUP BY 关键词 HAVING 次数 >= 5 ORDER BY 次数 DESC, 关键词").fetchall()
    for kw, n in rows:
        print("  %s：%d 条" % (kw, n))
    print("两种写法结果一致？", rows == rows2)

    print()
    print("=" * 64)
    print("六、COUNT(*) vs COUNT(列) vs COUNT(DISTINCT 列)：NULL 和重复怎么数")
    print("=" * 64)
    cur.execute("CREATE TABLE 演示 (x INTEGER)")
    cur.executemany("INSERT INTO 演示 (x) VALUES (?)", [(1,), (1,), (2,), (None,), (3,)])
    conn.commit()
    print("演示表 5 行：1, 1, 2, NULL, 3")
    r = cur.execute("""
        SELECT COUNT(*), COUNT(x), COUNT(DISTINCT x) FROM 演示
    """).fetchone()
    print("COUNT(*) = %d（数行数，NULL 也算一行）" % r[0])
    print("COUNT(x) = %d（只数 x 非 NULL 的行）" % r[1])
    print("COUNT(DISTINCT x) = %d（非 NULL 再去重：1, 2, 3）" % r[2])

    print()
    print("=" * 64)
    print("七、ORDER BY + LIMIT：一句话替代问题 4（最长的 3 条差评）")
    print("=" * 64)
    for 编号, 字数, 留言 in cur.execute("""
        SELECT 编号, LENGTH(留言) AS 字数, 留言
        FROM 留言 WHERE 标签 = '差评'
        ORDER BY LENGTH(留言) DESC, 编号 LIMIT 3
    """):
        print("  %s ｜ %d 字 ｜ %s" % (编号, 字数, 留言))

    conn.close()
    print()
    print("对照第 1 站：好评 20 / 差评 20；平均 15.75 / 19.05 / 全部 17.40；提到退款 8 条全是差评。")
    print("Python 4 段循环 → SQL 4 句查询，数字一个不差。")


if __name__ == "__main__":
    main()
