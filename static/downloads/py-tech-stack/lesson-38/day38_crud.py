# -*- coding: utf-8 -*-
"""
day38_crud.py —— 第 38 课·第 3 站：增删改查（CRUD）四句话 + 参数化防注入

CRUD 是数据库的全部日常：
    C 增 INSERT INTO 表 (列...) VALUES (?, ...)
    R 查 SELECT 列 FROM 表 WHERE 条件 ORDER BY 列 LIMIT n
    U 改 UPDATE 表 SET 列 = ? WHERE 条件
    D 删 DELETE FROM 表 WHERE 条件

本脚本用一家小店的「订单表」把这四句话各跑一遍，并现场对比：
    字符串拼接 SQL（危险：一行输入就能把全表拖出来） vs 参数化 ? 占位（安全）。

用法：
    python day38_crud.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "小店38.db")


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    print("=" * 64)
    print("一、建表：约束写进表结构，脏数据从源头拦住")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 订单 (
            单号 INTEGER PRIMARY KEY AUTOINCREMENT,   -- 自增主键：不写也会自动编号 1,2,3...
            客户 TEXT NOT NULL,                       -- 必须有客户名
            金额 REAL NOT NULL CHECK (金额 > 0),      -- 金额必须大于 0
            状态 TEXT NOT NULL DEFAULT '待付款',       -- 不给就用默认值
            备注 TEXT                                 -- 允许为空（NULL）
        )
    """)
    print("表「订单」已建好：单号(自增主键) / 客户 / 金额(CHECK>0) / 状态(默认待付款) / 备注(可空)")

    print()
    print("=" * 64)
    print("二、C 增：executemany 一次插 6 行")
    print("=" * 64)
    orders = [
        ("张三", 59.9, "待付款", None),
        ("李四", 128.0, "已付款", "加急"),
        ("张三", 35.5, "已付款", None),
        ("王五", 19.9, "已取消", "拍错了"),
        ("李四", 88.8, "已付款", "周末送"),
        ("赵六", 45.0, "待付款", None),
    ]
    cur.executemany(
        "INSERT INTO 订单 (客户, 金额, 状态, 备注) VALUES (?, ?, ?, ?)", orders)
    conn.commit()
    print("executemany 插入 %d 行 ｜ rowcount = %d" % (len(orders), cur.rowcount))

    # 单条插入：拿 lastrowid 看自增编号
    cur.execute("INSERT INTO 订单 (客户, 金额) VALUES (?, ?)", ("孙七", 66.0))
    print("单条插入「孙七 66.0」→ lastrowid = %d（第 7 号）｜ 状态默认 = %s" % (
        cur.lastrowid, cur.execute("SELECT 状态 FROM 订单 WHERE 单号=?", (cur.lastrowid,)).fetchone()[0]))
    conn.commit()

    print()
    print("=" * 64)
    print("三、R 查：SELECT + WHERE + ORDER BY + LIMIT")
    print("=" * 64)
    total = cur.execute("SELECT COUNT(*), ROUND(SUM(金额), 2) FROM 订单").fetchone()
    print("全部订单：%d 单 ｜ 金额合计 %.2f 元" % (total[0], total[1]))

    rows = cur.execute(
        "SELECT 单号, 客户, 金额, 状态 FROM 订单 WHERE 状态 = ? ORDER BY 金额 DESC",
        ("已付款",)).fetchall()
    print("已付款订单（金额从高到低）：")
    for r in rows:
        print("  #%d %s %.2f 元 %s" % r)

    top2 = cur.execute(
        "SELECT 客户, 金额 FROM 订单 ORDER BY 金额 DESC LIMIT 2").fetchall()
    print("金额最高的 2 单（LIMIT 2）：", top2)
    like = cur.execute(
        "SELECT 单号, 备注 FROM 订单 WHERE 备注 LIKE ? ORDER BY 单号", ("%送%",)).fetchall()
    print("备注里带「送」字的订单（LIKE）：", like)

    # row_factory = sqlite3.Row：让每行能按列名取值，像字典一样好读
    conn.row_factory = sqlite3.Row
    cur2 = conn.cursor()
    r = cur2.execute("SELECT 单号, 客户, 金额 FROM 订单 WHERE 单号 = 2").fetchone()
    print("Row 工厂：r['客户'] = %s ｜ r['金额'] = %s ｜ r[0] = %s" % (r["客户"], r["金额"], r[0]))
    conn.row_factory = None   # 演示完恢复默认（默认每行是 tuple）

    print()
    print("=" * 64)
    print("四、U 改：UPDATE ... SET ... WHERE（WHERE 写漏 = 全表被改）")
    print("=" * 64)
    cur.execute("UPDATE 订单 SET 状态 = ? WHERE 单号 = ?", ("已发货", 1))
    print("把 #1 改为已发货 → rowcount = %d（只影响 1 行）" % cur.rowcount)
    cur.execute("UPDATE 订单 SET 状态 = ? WHERE 状态 = ?", ("已发货", "已付款"))
    print("把所有「已付款」改为「已发货」→ rowcount = %d" % cur.rowcount)
    conn.commit()
    print("改后各状态数量：", cur.execute(
        "SELECT 状态, COUNT(*) FROM 订单 GROUP BY 状态 ORDER BY COUNT(*) DESC").fetchall())

    print()
    print("=" * 64)
    print("五、D 删：DELETE FROM ... WHERE（先 SELECT 确认再删）")
    print("=" * 64)
    to_del = cur.execute("SELECT 单号, 客户, 状态 FROM 订单 WHERE 状态 = ?",
                         ("已取消",)).fetchall()
    print("准备删除的订单（先查出来看一眼）：", to_del)
    cur.execute("DELETE FROM 订单 WHERE 状态 = ?", ("已取消",))
    conn.commit()
    print("DELETE 完毕 → rowcount = %d ｜ 剩余 %d 单" % (
        cur.rowcount, cur.execute("SELECT COUNT(*) FROM 订单").fetchone()[0]))

    print()
    print("=" * 64)
    print("六、安全：字符串拼接 vs 参数化（同一句 SQL，两种写法）")
    print("=" * 64)
    evil = "张三' OR '1'='1"
    # 危险写法：把用户输入直接拼进 SQL 字符串
    bad_sql = "SELECT 单号, 客户 FROM 订单 WHERE 客户 = '" + evil + "'"
    print("危险写法拼出来的 SQL：")
    print("  " + bad_sql)
    bad_rows = cur.execute(bad_sql).fetchall()
    print("  返回 %d 行（全表被拖出来！输入里的 ' 提前闭合了引号，OR '1'='1' 恒真）" % len(bad_rows))

    # 正确写法：SQL 用 ? 占位，输入永远只当「值」，不当「指令」
    good_rows = cur.execute("SELECT 单号, 客户 FROM 订单 WHERE 客户 = ?", (evil,)).fetchall()
    print("参数化写法：同样输入 → 返回 %d 行（把整串当成一个客户名去找，找不到）" % len(good_rows))
    normal = cur.execute("SELECT 单号, 客户 FROM 订单 WHERE 客户 = ?", ("张三",)).fetchall()
    print("参数化查正常输入「张三」→ %d 行：%s" % (len(normal), [tuple(x) for x in normal]))

    cur.close()
    conn.close()
    print()
    print("CRUD 小结：增 INSERT / 查 SELECT / 改 UPDATE / 删 DELETE；")
    print("  UPDATE 和 DELETE 永远先写 WHERE，并且先 SELECT 确认影响范围；所有输入一律用 ? 占位。")


if __name__ == "__main__":
    main()
