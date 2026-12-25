# -*- coding: utf-8 -*-
"""
day40_build.py —— 第 40 课·第 1 站：准备本课要用的库「留言库40.db」

做法很朴素：把第 39 课做好的 留言库39.db 原样复制一份，改名 留言库40.db，
再把日志模式切到 WAL（Write-Ahead Logging，预写日志），为后面的「多线程同时写」做准备。

为什么复制而不是直接改 留言库39.db？
    第 39 课的产物是历史证据，保持原样；本课所有新增请求都写进 40 号库，互不污染。

运行：python day40_build.py
"""
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "留言库40.db")


def 准备库(db_path=None):
    """把 留言库39.db 复制成一份全新的库并切到 WAL；默认 留言库40.db，返回目标路径。"""
    dest = db_path or DB
    if not os.path.exists(SRC):
        raise SystemExit("缺少 留言库39.db，请先运行 python day39_build.py")
    # 复制前先清掉目标库可能残留的 WAL 旁路文件，保证每次从干净的 39 号库开始
    for suffix in ("", "-wal", "-shm"):
        p = dest + suffix
        if os.path.exists(p):
            os.remove(p)
    shutil.copyfile(SRC, dest)
    conn = sqlite3.connect(dest)
    conn.execute("PRAGMA journal_mode = WAL")     # 返回切换后的模式名：wal
    conn.execute("PRAGMA busy_timeout = 5000")    # 别的连接正在写时，最多等 5000 毫秒
    conn.close()
    return dest


def main():
    准备库()
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA busy_timeout = 5000")
    cur = conn.cursor()

    print("=" * 64)
    print("建库完成：", os.path.basename(DB), "｜ %.1f KB" % (os.path.getsize(DB) / 1024))
    print("=" * 64)
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        n = cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        print("  表 %-6s → %2d 行" % (t, n))
    print("  journal_mode =", cur.execute("PRAGMA journal_mode").fetchone()[0])
    print("  busy_timeout =", cur.execute("PRAGMA busy_timeout").fetchone()[0], "毫秒")
    print("  integrity_check =", cur.execute("PRAGMA integrity_check").fetchone()[0])
    print()
    print("sqlite_master 目录（type | name）：")
    for typ, name in cur.execute(
            "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"):
        print("  %-6s | %s" % (typ, name))
    print()
    print("助手历史最后 3 行（按编号）：")
    for r in cur.execute(
            "SELECT 消息编号, 路由, 意图, 情感, 步骤数, 工具 FROM 助手历史 ORDER BY 消息编号 DESC LIMIT 3"):
        print(" ", r)
    conn.close()


if __name__ == "__main__":
    main()
