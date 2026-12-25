# -*- coding: utf-8 -*-
"""
day38_tx.py —— 第 38 课·第 6 站：事务（transaction）——要么全成，要么全不成

生活场景：转账。A 转 300 给 B，数据库要做两步：
    ① A 的余额 -300   ② B 的余额 +300
如果第 ① 步做完程序崩了，钱就从世界上消失了（A 少了 300，B 没多）。
事务把这两步打包成一个「原子」：要么两步都生效（COMMIT），要么一步都不算（ROLLBACK）。

本脚本现场演示 5 件事：
    1. 正常转账：A 1000 → 700，B 0 → 300，总额恒 1000
    2. 余额不够触发 CHECK 约束 → 自动回滚，余额不变
    3. 第 ① 步之后人为抛异常 → with conn 自动回滚，钱不会凭空消失
    4. 两个连接之间的隔离：没 commit 的改动，别人看不见
    5. 手动 BEGIN / ROLLBACK（autocommit 模式）

用法：
    python day38_tx.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "银行38.db")


def show(conn, title):
    rows = conn.execute("SELECT 账号, 户名, 余额 FROM 账户 ORDER BY 账号").fetchall()
    total = sum(r[2] for r in rows)
    print("%s → %s ｜ 总额 %d" % (
        title, "  ".join("%s=%d" % (r[0], r[2]) for r in rows), total))
    return total


def transfer(conn, src, dst, amount):
    """正常转账：with conn 块里两条 UPDATE 同生共死。
    正常结束 → 自动 commit；块里抛异常 → 自动 rollback 并把异常继续往外抛。"""
    with conn:
        conn.execute("UPDATE 账户 SET 余额 = 余额 - ? WHERE 账号 = ?", (amount, src))
        conn.execute("UPDATE 账户 SET 余额 = 余额 + ? WHERE 账号 = ?", (amount, dst))


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE 账户 (
            账号 TEXT PRIMARY KEY,
            户名 TEXT NOT NULL,
            余额 INTEGER NOT NULL CHECK (余额 >= 0)
        )
    """)
    conn.executemany("INSERT INTO 账户 (账号, 户名, 余额) VALUES (?, ?, ?)", [
        ("A", "张三", 1000),
        ("B", "李四", 0),
    ])
    conn.commit()

    print("=" * 64)
    print("一、正常转账：A 转 300 给 B（with conn 自动提交）")
    print("=" * 64)
    show(conn, "转账前")
    transfer(conn, "A", "B", 300)
    show(conn, "转账后")
    print("in_transaction（是否还有没提交的事务）= ", conn.in_transaction)
    print("total_changes（本连接累计改动行数）= ", conn.total_changes)

    print()
    print("=" * 64)
    print("二、余额不够：CHECK 约束拦住，事务自动回滚")
    print("=" * 64)
    show(conn, "转账前")
    try:
        transfer(conn, "A", "B", 800)      # A 只有 700，-800 会变 -100
    except sqlite3.IntegrityError as e:
        print("捕获 IntegrityError：%s" % e)
    show(conn, "回滚后")
    print("结论：第 ① 步就被约束拦下，第 ② 步根本没执行；with conn 已自动回滚。")

    print()
    print("=" * 64)
    print("三、第 ① 步之后程序崩了：with conn 自动回滚，钱没丢")
    print("=" * 64)
    show(conn, "转账前")

    def broken_transfer():
        with conn:
            conn.execute("UPDATE 账户 SET 余额 = 余额 - 100 WHERE 账号 = 'A'")
            print("  第 ① 步已执行（A 暂时变成 %d），还没加给 B……" %
                  conn.execute("SELECT 余额 FROM 账户 WHERE 账号='A'").fetchone()[0])
            raise RuntimeError("模拟：转账中途程序崩溃 / 断电")

    try:
        broken_transfer()
    except RuntimeError as e:
        print("捕获 RuntimeError：%s" % e)
    show(conn, "异常后")
    print("结论：块内异常 → with conn 自动 ROLLBACK，A 回到 700，B 还是 300，总额 1000 一分不少。")

    print()
    print("=" * 64)
    print("四、隔离性：没 commit 的改动，另一个连接看不见")
    print("=" * 64)
    conn2 = sqlite3.connect(DB)
    show(conn2, "conn2 初始看到")
    # 默认 isolation_level 下，第一条 UPDATE/INSERT/DELETE 会自动开启事务
    conn.execute("UPDATE 账户 SET 余额 = 余额 - 100 WHERE 账号 = 'A'")
    conn.execute("UPDATE 账户 SET 余额 = 余额 + 100 WHERE 账号 = 'B'")
    print("conn1 已改但还没 commit ｜ conn1.in_transaction =", conn.in_transaction)
    show(conn, "conn1 自己看到")
    show(conn2, "conn2 此时看到（旧值）")
    conn.commit()
    show(conn2, "conn1 commit 后 conn2 再查（新值）")
    print("结论：别人只能看到「已提交」的数据；提交前你改的只是你自己的草稿。")

    print()
    print("=" * 64)
    print("五、手动 BEGIN / ROLLBACK（autocommit 模式 isolation_level=None）")
    print("=" * 64)
    conn3 = sqlite3.connect(DB, isolation_level=None)   # 关闭自动事务，每条语句立即生效，除非显式 BEGIN
    show(conn3, "开始前")
    conn3.execute("BEGIN")
    conn3.execute("UPDATE 账户 SET 余额 = 余额 - 50 WHERE 账号 = 'A'")
    show(conn3, "BEGIN 后减 50（未提交）")
    conn3.execute("ROLLBACK")
    show(conn3, "ROLLBACK 后")
    print("结论：autocommit 模式下要自己写 BEGIN / COMMIT / ROLLBACK；日常更推荐 with conn（少写不出错）。")

    conn3.close()
    conn2.close()
    conn.close()

    # 重新打开，确认落盘的是最终值
    check = sqlite3.connect(DB)
    show(check, "关闭后重新打开")
    check.close()
    print()
    print("事务四字诀 ACID：A 原子性（全成或全不成）｜ C 一致性（约束始终成立）｜")
    print("                  I 隔离性（没提交别人看不见）｜ D 持久性（commit 后关库也在）")


if __name__ == "__main__":
    main()
