# -*- coding: utf-8 -*-
"""
day38_join.py —— 第 38 课·第 5 站：多表与 JOIN（把一张大表拆成三张，再用 JOIN 拼回来）

为什么拆表？
    40 条留言如果都塞一张表：每条差评都要重复写「需要回访处理 / 2 天」；
    改一次规则要改 20 行，改漏一行就前后矛盾。拆成：
        留言（编号, 留言, 标签）  +  标签说明（标签, 说明, 处理时限天）  +  回复（回复编号, 留言编号, 回复人, 内容）

三种 JOIN：
    INNER JOIN  只留两边都配得上的行（交集）
    LEFT  JOIN  左边全留，右边配不上就填 NULL（左表是主角）
    （对照）在 WHERE 里写右表条件，会把 LEFT JOIN 悄悄变成 INNER JOIN —— 本脚本现场演示

用法：
    python day38_join.py
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言关系38.db")

# 只给 10 条留言写回复（5 条差评 + 5 条好评），其余 30 条没有回复 → 用来演示 LEFT JOIN 的 NULL
REPLIES = [
    ("002", "团长", "非常抱歉，已登记退款，今天处理。"),
    ("004", "团长", "缺货没提前通知是我们的问题，退款马上办。"),
    ("006", "客服", "压坏的苹果拍照发我，按个数赔付。"),
    ("008", "客服", "补发一盒鸡蛋，明天送到自提点。"),
    ("011", "团长", "已联系自提点整改，感谢反馈。"),
    ("003", "团长", "谢谢支持，蔬菜是今早到的。"),
    ("007", "客服", "感谢点赞，我们会继续保持。"),
    ("012", "团长", "喜欢就好，下周还有新水果。"),
    ("015", "客服", "谢谢夸奖，欢迎下次再来。"),
    ("020", "团长", "收到好评，已记入团长积分。"),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")   # SQLite 默认不检查外键，要手动打开
    cur = conn.cursor()

    cur.execute("CREATE TABLE 留言 (编号 TEXT PRIMARY KEY, 留言 TEXT NOT NULL, 标签 TEXT NOT NULL)")
    cur.execute("""
        CREATE TABLE 标签说明 (
            标签 TEXT PRIMARY KEY,
            说明 TEXT NOT NULL,
            处理时限天 INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE 回复 (
            回复编号 INTEGER PRIMARY KEY AUTOINCREMENT,
            留言编号 TEXT NOT NULL REFERENCES 留言(编号),
            回复人 TEXT NOT NULL,
            内容 TEXT NOT NULL
        )
    """)
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    cur.executemany("INSERT INTO 标签说明 (标签, 说明, 处理时限天) VALUES (?, ?, ?)", [
        ("好评", "点赞 / 表扬，无需回访", 0),
        ("差评", "需要回访处理", 2),
    ])
    cur.executemany("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)", REPLIES)
    conn.commit()
    print("三张表已就绪：留言 %d 行 ｜ 标签说明 2 行 ｜ 回复 %d 行" % (
        cur.execute("SELECT COUNT(*) FROM 留言").fetchone()[0],
        cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]))

    print()
    print("=" * 64)
    print("一、INNER JOIN：只留两边都配得上的行")
    print("=" * 64)
    q = """
        SELECT 留言.标签, 标签说明.说明, 标签说明.处理时限天, COUNT(*) AS 条数
        FROM 留言
        INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
        GROUP BY 留言.标签
        ORDER BY 留言.标签
    """
    print("留言 JOIN 标签说明（按标签汇总）：")
    for 标签, 说明, 时限, 条数 in cur.execute(q):
        print("  %s ｜ %s ｜ 时限 %d 天 ｜ %d 条" % (标签, 说明, 时限, 条数))
    print("表名.列名 的写法：两张表都有「标签」列，必须写清是哪张表的，否则报 ambiguous column name")

    n_inner = cur.execute(
        "SELECT COUNT(*) FROM 留言 INNER JOIN 回复 ON 留言.编号 = 回复.留言编号").fetchone()[0]
    print("留言 INNER JOIN 回复 → %d 行（只有写过回复的留言才出现）" % n_inner)

    print()
    print("=" * 64)
    print("二、LEFT JOIN：左边（留言）40 条全留，没回复的右边填 NULL")
    print("=" * 64)
    n_left = cur.execute(
        "SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号").fetchone()[0]
    n_null = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复编号 IS NULL
    """).fetchone()[0]
    print("留言 LEFT JOIN 回复 → %d 行 ｜ 其中回复编号为 NULL 的 %d 行（= 没回复的）" % (n_left, n_null))
    print("NULL 判断要用 IS NULL，不能写 = NULL（= NULL 永远不成立，结果恒为 0 行）")
    print("对照：WHERE 回复.回复编号 = NULL → %d 行（错误写法）" % cur.execute("""
        SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复编号 = NULL
    """).fetchone()[0])

    print()
    print("=" * 64)
    print("三、LEFT JOIN + GROUP BY：每个标签「已回复 / 未回复」各多少")
    print("=" * 64)
    q = """
        SELECT 留言.标签,
               COUNT(*) AS 留言数,
               COUNT(回复.回复编号) AS 已回复,
               SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) AS 未回复
        FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        GROUP BY 留言.标签
        ORDER BY 留言.标签
    """
    print("标签 | 留言数 | 已回复 | 未回复")
    for r in cur.execute(q):
        print("  %s | %d | %d | %d" % r)
    print("注意 COUNT(回复.回复编号)：NULL 不计数，所以它正好等于「已回复」条数。")

    print()
    print("=" * 64)
    print("四、三表连查：还没回复的差评（最该先处理的）")
    print("=" * 64)
    q = """
        SELECT 留言.编号, 留言.留言, 标签说明.处理时限天
        FROM 留言
        INNER JOIN 标签说明 ON 留言.标签 = 标签说明.标签
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 留言.标签 = '差评' AND 回复.回复编号 IS NULL
        ORDER BY 留言.编号
    """
    un = cur.execute(q).fetchall()
    print("未回复的差评共 %d 条（时限 %d 天），前 5 条：" % (len(un), un[0][2] if un else 0))
    for 编号, 留言, 时限 in un[:5]:
        print("  %s ｜ %s" % (编号, 留言))

    print()
    print("=" * 64)
    print("五、GROUP BY 回复人：谁回复得最多")
    print("=" * 64)
    for 回复人, 条数 in cur.execute("""
        SELECT 回复人, COUNT(*) AS 条数 FROM 回复 GROUP BY 回复人 ORDER BY 条数 DESC, 回复人
    """):
        print("  %s：%d 条" % (回复人, 条数))

    print()
    print("=" * 64)
    print("六、经典坑：把右表条件写进 WHERE，LEFT JOIN 会悄悄变成 INNER JOIN")
    print("=" * 64)
    # 写法 A：条件放在 ON 里（左表 40 行全保留，只是右表配不上的填 NULL）
    a = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号 AND 回复.回复人 = '团长'
    """).fetchone()[0]
    # 写法 B：条件放在 WHERE 里（回复人为 NULL 的行被过滤掉 → 退化成 INNER JOIN）
    b = cur.execute("""
        SELECT COUNT(*) FROM 留言
        LEFT JOIN 回复 ON 留言.编号 = 回复.留言编号
        WHERE 回复.回复人 = '团长'
    """).fetchone()[0]
    print("LEFT JOIN + ON 里加「回复人='团长'」   → %d 行（40 条留言全在）" % a)
    print("LEFT JOIN + WHERE 里加「回复人='团长'」→ %d 行（只剩团长回复过的留言）" % b)
    print("结论：LEFT JOIN 想保留左表全部行，右表的过滤条件必须写在 ON 里，不能写在 WHERE 里。")

    conn.close()
    print()
    print("JOIN 口诀：先想清楚「谁是主角」——主角全留就用 LEFT JOIN，只留配得上的就用 INNER JOIN；")
    print("          多表查询一定写「表名.列名」，外键约束要 PRAGMA foreign_keys = ON 才生效。")


if __name__ == "__main__":
    main()
