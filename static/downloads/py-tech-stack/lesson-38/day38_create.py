# -*- coding: utf-8 -*-
"""
day38_create.py —— 第 38 课·第 2 站：最小闭环「建库 → 建表 → 插 3 行 → 查回来」

最小可验证闭环：
    connect() 打开文件 → CREATE TABLE 建表 → INSERT 3 行 → commit 落盘 → SELECT 查回来打印。
    看到 3 行数据原样回来，就算跑通；后面的事务、索引、JOIN 都是在这个闭环上加东西。

用法：
    python day38_create.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "教学库38.db")


def main():
    # 每次从零开始：先删掉上次的库文件，保证输出可复现
    if os.path.exists(DB):
        os.remove(DB)

    print("=" * 64)
    print("一、打开数据库文件：connect")
    print("=" * 64)
    print("底层 SQLite 引擎版本：sqlite_version =", sqlite3.sqlite_version)
    print("（sqlite3.version 已弃用，3.14 将删除；看引擎版本只用 sqlite_version）")
    print("库文件路径：%s" % DB)

    # connect(路径)：文件不存在就新建；存在就打开。此时磁盘上还没有真正写入内容
    conn = sqlite3.connect(DB)
    cur = conn.cursor()          # 游标：真正替你跑 SQL、拿结果的「手」
    print("刚 connect 后库文件存在吗？%s ｜ 大小 %d 字节" % (
        os.path.exists(DB), os.path.getsize(DB) if os.path.exists(DB) else -1))

    print()
    print("=" * 64)
    print("二、建表：CREATE TABLE（表结构 = 列名 + 类型 + 约束）")
    print("=" * 64)
    # IF NOT EXISTS：表已存在就不报错（第一次建库可加可不加，养成习惯）
    cur.execute("""
        CREATE TABLE IF NOT EXISTS 学生 (
            学号 TEXT PRIMARY KEY,      -- 主键：唯一标识一行，不许重复、不许为空
            姓名 TEXT NOT NULL,         -- 非空：每行必须有名字
            年龄 INTEGER,               -- 整数；允许为空
            城市 TEXT DEFAULT '未知'    -- 默认值：插入时不给就用它
        )
    """)
    conn.commit()
    print("CREATE TABLE 学生 执行完毕 ｜ rowcount =", cur.rowcount)

    # PRAGMA table_info(表名)：查看表结构（SQLite 特有的「表结构说明书」）
    print()
    print("表结构 PRAGMA table_info(学生)：")
    print("  cid | name | type    | notnull | dflt_value | pk")
    for row in cur.execute("PRAGMA table_info(学生)").fetchall():
        print("  %-3d | %-4s | %-7s | %-7d | %-10s | %d" % (
            row[0], row[1], row[2], row[3], str(row[4]), row[5]))

    # sqlite_master：SQLite 自带的「目录表」，记录库里有哪些表
    tables = cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    print("库里现有的表：", [t[0] for t in tables])

    print()
    print("=" * 64)
    print("三、插入 3 行：INSERT INTO ... VALUES (?, ?, ?, ?)")
    print("=" * 64)
    # 参数化：SQL 里写 ? 占位，真实值作为第二个参数传进去（防注入、防引号转义麻烦）
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S001", "王小明", 28, "杭州"))
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S002", "李小红", 34, "成都"))
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄, 城市) VALUES (?, ?, ?, ?)",
                ("S003", "赵小刚", 22, "杭州"))
    print("插完 3 行，还没 commit：lastrowid =", cur.lastrowid, "｜ rowcount =", cur.rowcount)

    # 第 4 行：不给「城市」，看 DEFAULT 生效
    cur.execute("INSERT INTO 学生 (学号, 姓名, 年龄) VALUES (?, ?, ?)",
                ("S004", "钱小美", 41))
    print("第 4 行没给城市 → 查回来是：",
          cur.execute("SELECT 城市 FROM 学生 WHERE 学号='S004'").fetchone()[0])

    # commit：把改动真正写进磁盘文件。不 commit 就关连接 = 白干（后面报错课会现场演示）
    conn.commit()
    print("commit 完毕 ｜ 库文件大小 %d 字节" % os.path.getsize(DB))

    print()
    print("=" * 64)
    print("四、查回来：SELECT ... FROM ... ORDER BY ...")
    print("=" * 64)
    rows = cur.execute("SELECT 学号, 姓名, 年龄, 城市 FROM 学生 ORDER BY 学号").fetchall()
    print("SELECT 返回类型：", type(rows).__name__, "｜ 每行类型：", type(rows[0]).__name__)
    print("学号   | 姓名   | 年龄 | 城市")
    for r in rows:
        print("%-6s | %-5s | %-4d | %s" % (r[0], r[1], r[2], r[3]))
    print("共 %d 行" % len(rows))

    # 条件查询：WHERE 过滤 + 参数化
    hz = cur.execute("SELECT 姓名, 年龄 FROM 学生 WHERE 城市 = ? ORDER BY 年龄",
                     ("杭州",)).fetchall()
    print("杭州的学生（按年龄升序）：", hz)
    cnt = cur.execute("SELECT COUNT(*) FROM 学生").fetchone()[0]
    print("COUNT(*) =", cnt, "｜ 类型：", type(cnt).__name__)

    # 关连接：先关游标再关连接（顺序反了游标会失效，报错课演示）
    cur.close()
    conn.close()
    print("连接已关闭 ｜ 库文件最终大小 %d 字节" % os.path.getsize(DB))
    print()
    print("闭环验证：4 行数据（3 行显式 + 1 行默认值）已落盘，重新打开也能查到。")


if __name__ == "__main__":
    main()
