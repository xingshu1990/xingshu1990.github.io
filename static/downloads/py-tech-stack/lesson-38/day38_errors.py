# -*- coding: utf-8 -*-
"""
day38_errors.py —— 第 38 课·第 10 站：13 个高频坑现场复现（每个都拿到真实报错）

学习方式：先看「坑名 + 错代码」，猜会报什么错，再看本脚本跑出来的真实报错。
    坑 1  表名写错 → no such table
    坑 2  重复建表 → table already exists
    坑 3  关键字拼错 → syntax error
    坑 4  主键重复 → UNIQUE constraint failed
    坑 5  非空列为 None → NOT NULL constraint failed
    坑 6  CHECK 约束 → CHECK constraint failed
    坑 7  外键不存在 → FOREIGN KEY constraint failed
    坑 8  占位符个数不匹配 → Incorrect number of bindings supplied
    坑 9  游标 / 连接已关闭 → Cannot operate on a closed cursor / database
    坑 10 忘了 commit 就关连接 → 数据消失
    坑 11 两个连接抢写 → database is locked
    坑 12 字符串拼接 SQL → 被注入拖出全表
    坑 13 用 = NULL 判空 → 永远 0 行

用法：
    python day38_errors.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "报错38.db")
DB2 = os.path.join(HERE, "忘提交38.db")


def show_err(title, fn):
    print()
    print("-" * 64)
    print("【%s】" % title)
    try:
        r = fn()
        print("  结果：%r" % (r,))
    except Exception as e:
        print("  %s: %s" % (type(e).__name__, e))


def main():
    for p in (DB, DB2):
        if os.path.exists(p):
            os.remove(p)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("CREATE TABLE 学生 (学号 TEXT PRIMARY KEY, 姓名 TEXT NOT NULL, 年龄 INTEGER)")
    conn.execute("CREATE TABLE 订单 (单号 INTEGER PRIMARY KEY, 金额 REAL NOT NULL CHECK (金额 > 0))")
    conn.execute("CREATE TABLE 留言 (编号 TEXT PRIMARY KEY, 内容 TEXT)")
    conn.execute("""
        CREATE TABLE 回复 (
            回复编号 INTEGER PRIMARY KEY,
            留言编号 TEXT NOT NULL REFERENCES 留言(编号),
            内容 TEXT
        )
    """)
    conn.execute("INSERT INTO 学生 VALUES ('S001', '王小明', 28)")
    conn.execute("INSERT INTO 订单 VALUES (1, 59.9)")
    conn.execute("INSERT INTO 留言 VALUES ('001', '要退款')")
    conn.commit()
    print("准备完毕：报错38.db 已建好 学生 / 订单 / 留言 / 回复 四张表")

    # 坑 1
    show_err("坑 1：表名写错（学生 写成 学生表）",
             lambda: conn.execute("SELECT * FROM 学生表").fetchall())

    # 坑 2
    show_err("坑 2：重复建表（CREATE TABLE 学生 再执行一次）",
             lambda: conn.execute("CREATE TABLE 学生 (学号 TEXT PRIMARY KEY)"))

    # 坑 3
    show_err("坑 3：关键字拼错（SELECT 写成 SELEC）",
             lambda: conn.execute("SELEC * FROM 学生").fetchall())

    # 坑 4
    show_err("坑 4：主键重复（再插一次 S001）",
             lambda: conn.execute("INSERT INTO 学生 VALUES ('S001', '冒名者', 30)"))

    # 坑 5
    show_err("坑 5：非空列传 None（姓名 NOT NULL）",
             lambda: conn.execute("INSERT INTO 学生 VALUES ('S002', NULL, 30)"))

    # 坑 6
    show_err("坑 6：CHECK 约束（金额 -5 不满足 金额 > 0）",
             lambda: conn.execute("INSERT INTO 订单 VALUES (2, -5)"))

    # 坑 7
    show_err("坑 7：外键约束（回复一条不存在的留言 999）",
             lambda: conn.execute("INSERT INTO 回复 VALUES (1, '999', '抱歉')"))

    # 坑 8
    show_err("坑 8：占位符 2 个、只给 1 个值",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 = ? AND 姓名 = ?", ("S001",)).fetchall())
    show_err("坑 8b：占位符 1 个、给了 2 个值",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 = ?", ("S001", "多余")).fetchall())
    show_err("坑 8c：executemany 里混进一个字符串（应该传元组）",
             lambda: conn.executemany("INSERT INTO 学生 VALUES (?, ?, ?)", [("S003", "李小红", 34), "S004,赵小刚,22"]))

    # 坑 9
    cur = conn.cursor()
    cur.close()
    show_err("坑 9a：游标已关闭还 execute",
             lambda: cur.execute("SELECT 1").fetchall())
    conn_tmp = sqlite3.connect(DB)
    conn_tmp.close()
    show_err("坑 9b：连接已关闭还 execute",
             lambda: conn_tmp.execute("SELECT 1").fetchall())

    # 坑 10：忘了 commit
    print()
    print("-" * 64)
    print("【坑 10：忘了 commit 就关连接 → 数据消失】")
    c10 = sqlite3.connect(DB2)
    c10.execute("CREATE TABLE 记账 (项目 TEXT, 金额 INTEGER)")
    c10.commit()                                   # 建表提交了
    c10.execute("INSERT INTO 记账 VALUES ('午饭', 25)")   # 插入没 commit
    print("  插入后、关闭前，本连接能查到：", c10.execute("SELECT * FROM 记账").fetchall())
    c10.close()                                    # 直接关，不 commit
    c10b = sqlite3.connect(DB2)
    print("  重新打开后查到：", c10b.execute("SELECT * FROM 记账").fetchall(), "← 插入的那行没了！")
    c10b.close()

    # 坑 11：两个连接抢写
    print()
    print("-" * 64)
    print("【坑 11：两个连接抢写 → database is locked】")
    conn.rollback()   # 前面失败的 INSERT 让 conn 还挂着一个事务，先释放它，否则 a 拿不到锁
    a = sqlite3.connect(DB)
    a.execute("BEGIN IMMEDIATE")                   # a 先拿到写锁
    a.execute("UPDATE 学生 SET 年龄 = 29 WHERE 学号 = 'S001'")
    b = sqlite3.connect(DB, timeout=0.05)          # b 最多等 50 毫秒
    try:
        b.execute("UPDATE 学生 SET 年龄 = 30 WHERE 学号 = 'S001'")
        print("  没报错（少见）")
    except sqlite3.OperationalError as e:
        print("  OperationalError: %s" % e)
        print("  原因：a 开着事务没提交，b 等 50 毫秒拿不到写锁；a.commit() 或 a.rollback() 后 b 才能写。")
    a.rollback()
    b.execute("UPDATE 学生 SET 年龄 = 30 WHERE 学号 = 'S001'")
    b.commit()
    print("  a 回滚释放锁后，b 再写成功：", b.execute("SELECT 年龄 FROM 学生 WHERE 学号='S001'").fetchone())
    a.close()
    b.close()

    # 坑 12：字符串拼接被注入
    print()
    print("-" * 64)
    print("【坑 12：字符串拼接 SQL → 被注入拖出全表】")
    evil = "' OR '1'='1"
    bad = "SELECT 编号 FROM 留言 WHERE 编号 = '" + evil + "'"
    print("  拼接 SQL：", bad)
    print("  返回行数：", len(conn.execute(bad).fetchall()), "（全表 1 行被拖出来；数据多了就是全库泄露）")
    print("  参数化写法返回行数：", len(conn.execute("SELECT 编号 FROM 留言 WHERE 编号 = ?", (evil,)).fetchall()))

    # 坑 13：= NULL
    print()
    print("-" * 64)
    print("【坑 13：用 = NULL 判空 → 永远 0 行】")
    conn.execute("INSERT INTO 学生 VALUES ('S005', '钱小美', NULL)")
    conn.commit()
    print("  年龄为 NULL 的学生：WHERE 年龄 = NULL →",
          conn.execute("SELECT 学号 FROM 学生 WHERE 年龄 = NULL").fetchall())
    print("  正确写法：WHERE 年龄 IS NULL →",
          conn.execute("SELECT 学号 FROM 学生 WHERE 年龄 IS NULL").fetchall())

    # 附：全角标点
    show_err("附：SQL 里混进全角等号 ＝",
             lambda: conn.execute("SELECT * FROM 学生 WHERE 学号 ＝ 'S001'").fetchall())
    show_err("附：列名写错（年龄2）",
             lambda: conn.execute("SELECT 年龄2 FROM 学生").fetchall())

    conn.close()
    print()
    print("=" * 64)
    print("13 个坑全部复现完毕。排查顺序建议：")
    print("  ① 看报错类型：OperationalError=SQL/表/锁问题 ｜ IntegrityError=约束 ｜ ProgrammingError=调用方式")
    print("  ② 看报错信息里点名的表名 / 列名 / 约束名，先回去核对拼写")
    print("  ③ 数据「不见了」先想 commit；查询「查不到」先想 NULL 和参数个数")


if __name__ == "__main__":
    main()
