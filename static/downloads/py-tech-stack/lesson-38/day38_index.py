# -*- coding: utf-8 -*-
"""
day38_index.py —— 第 38 课·第 7 站：索引（index）——把「全表扫」变成「翻目录」

实验设计：
    1. 建 10 万行的大表（编号, 手机号, 城市, 金额），先不建索引
    2. 按手机号查一个人：EXPLAIN QUERY PLAN 看执行计划 → SCAN（全表扫）
    3. CREATE INDEX 给手机号建索引 → 同一条查询 → SEARCH USING INDEX（走索引）
    4. 对比：耗时（取 20 次里最快的一次）、库文件大小、建索引耗时、写入变慢多少

用法：
    python day38_index.py
"""
import os
import sqlite3
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "索引38.db")
N = 100_000
CITIES = ["杭州", "成都", "上海", "北京", "广州"]


def make_rows(n=N):
    """生成 n 行测试数据：手机号 138 + 8 位序号，保证唯一"""
    rows = []
    for i in range(1, n + 1):
        rows.append((i, "138%08d" % i, CITIES[i % 5], (i * 37) % 500 + 10))
    return rows


def timed_query(conn, sql, params, repeat=20):
    """跑 repeat 次，返回（最快一次耗时毫秒，结果）"""
    best = 10 ** 9
    result = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = conn.execute(sql, params).fetchall()
        dt = (time.perf_counter() - t0) * 1000
        if dt < best:
            best = dt
    return best, result


def plan(conn, sql, params):
    rows = conn.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
    return " ｜ ".join(r[3] for r in rows)


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    print("=" * 64)
    print("一、造 10 万行数据（无索引）")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 大表 (
            编号 INTEGER PRIMARY KEY,
            手机号 TEXT NOT NULL,
            城市 TEXT NOT NULL,
            金额 INTEGER NOT NULL
        )
    """)
    rows = make_rows()
    t0 = time.perf_counter()
    cur.executemany("INSERT INTO 大表 (编号, 手机号, 城市, 金额) VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    insert_no_idx = time.perf_counter() - t0
    size0 = os.path.getsize(DB)
    print("插入 %d 行（无索引）耗时 %.3f 秒 ｜ 库文件 %.2f MB" % (N, insert_no_idx, size0 / 1024 / 1024))

    target = "13800001234"
    sql = "SELECT 编号, 手机号, 城市, 金额 FROM 大表 WHERE 手机号 = ?"

    print()
    print("=" * 64)
    print("二、没索引：按手机号查 1 个人 = 从头扫到尾（SCAN）")
    print("=" * 64)
    print("执行计划：", plan(conn, sql, (target,)))
    ms_scan, r1 = timed_query(conn, sql, (target,))
    print("查询结果：", r1)
    print("20 次里最快一次：%.3f 毫秒" % ms_scan)
    print("为什么慢：手机号列没有目录，只能从第 1 行读到第 100000 行，逐行比对。")

    print()
    print("=" * 64)
    print("三、建索引：CREATE INDEX（给手机号列编一本目录）")
    print("=" * 64)
    t0 = time.perf_counter()
    cur.execute("CREATE INDEX idx_手机号 ON 大表 (手机号)")
    conn.commit()
    create_ms = (time.perf_counter() - t0) * 1000
    size1 = os.path.getsize(DB)
    print("CREATE INDEX 耗时 %.1f 毫秒 ｜ 库文件 %.2f MB → %.2f MB（多了 %.2f MB）" % (
        create_ms, size0 / 1024 / 1024, size1 / 1024 / 1024, (size1 - size0) / 1024 / 1024))
    print("索引大小约 %.0f KB ≈ 每行 %.0f 字节（手机号 11 字节 + 行号 6 字节 + B 树开销）" % (
        (size1 - size0) / 1024, (size1 - size0) / N))

    print()
    print("=" * 64)
    print("四、有索引：同一条 SQL，执行计划从 SCAN 变 SEARCH")
    print("=" * 64)
    print("执行计划：", plan(conn, sql, (target,)))
    ms_idx, r2 = timed_query(conn, sql, (target,))
    print("查询结果：", r2)
    print("20 次里最快一次：%.4f 毫秒（比全表扫快 %.0f 倍）" % (ms_idx, ms_scan / ms_idx if ms_idx else 0))
    print("结果一致？", r1 == r2)
    print("原理：索引是一棵排好序的 B 树（≈ 字典的拼音目录），10 万行只需翻约 17 次就能定位。")

    # 索引对「范围查询 / 排序」也有效
    sql2 = "SELECT COUNT(*) FROM 大表 WHERE 手机号 >= ? AND 手机号 < ?"
    p2 = ("13800001000", "13800002000")
    print("范围查询（1000 个号段）：", plan(conn, sql2, p2))
    ms_range, cnt = timed_query(conn, sql2, p2, repeat=5)
    print("  命中 %d 行 ｜ 最快 %.3f 毫秒" % (cnt[0][0], ms_range))

    print()
    print("=" * 64)
    print("五、索引的代价：查询快了，写入慢了、占地大了")
    print("=" * 64)
    cur.execute("""
        CREATE TABLE 大表2 (
            编号 INTEGER PRIMARY KEY,
            手机号 TEXT NOT NULL,
            城市 TEXT NOT NULL,
            金额 INTEGER NOT NULL
        )
    """)
    cur.execute("CREATE INDEX idx2_手机号 ON 大表2 (手机号)")   # 先建索引再插数据
    conn.commit()
    t0 = time.perf_counter()
    cur.executemany("INSERT INTO 大表2 (编号, 手机号, 城市, 金额) VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    insert_with_idx = time.perf_counter() - t0
    print("插入同样 %d 行：无索引 %.3f 秒 ｜ 有索引 %.3f 秒（慢 %.2f 倍）" % (
        N, insert_no_idx, insert_with_idx, insert_with_idx / insert_no_idx))
    print("每插一行，数据库要同时更新「表」和「索引目录」两份 → 写多付一次工；")
    print("所以索引不是越多越好：只给「经常拿来查 / 排序 / 连接」的列建。")

    cur.execute("DROP INDEX idx2_手机号")
    conn.commit()
    conn.close()
    print()
    print("一句话记住：索引 = 用「写入变慢 + 占空间」换「查询变快」；")
    print("            WHERE / ORDER BY / JOIN 里常出现的列才建，建完用 EXPLAIN QUERY PLAN 验证真的走了索引。")


if __name__ == "__main__":
    main()
