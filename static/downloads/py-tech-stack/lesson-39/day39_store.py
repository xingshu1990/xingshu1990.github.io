# -*- coding: utf-8 -*-
"""
day39_store.py —— 第 39 课·第 7 站：把「连接 + 参数化查询 + 事务」封装成函数与类

第 38 课每写一个查询都要：connect → cursor → execute → fetchall → close，SQL 还散落在各处。
本脚本分三层递进：
    第 1 层  4 个通用函数：查多行 / 查一行 / 查一个值 / 执行（自动 commit 或 rollback）
    第 2 层  class 留言仓库：把「留言」相关的 7 个查询收进一个类，外部只调方法不写 SQL
    第 3 层  安全与事务验证：注入串 0 行、LIKE 通配符转义、外键拦截、with 自动关连接

运行：python day39_store.py
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")


# ======================= 第 1 层：4 个通用函数 =======================
def 连接(路径=DB):
    """打开连接并统一设置：行工厂用 Row（可按列名取值）+ 打开外键检查。"""
    conn = sqlite3.connect(路径)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def 查多行(conn, sql, 参数=()):
    """查多行：返回 [dict, ...]；参数一律用 ? 占位，绝不拼字符串。"""
    return [dict(r) for r in conn.execute(sql, 参数).fetchall()]


def 查一行(conn, sql, 参数=()):
    """查一行：没查到返回 None。"""
    r = conn.execute(sql, 参数).fetchone()
    return dict(r) if r is not None else None


def 查一个值(conn, sql, 参数=()):
    """查一个格子（如 COUNT(*)）。"""
    r = conn.execute(sql, 参数).fetchone()
    return r[0] if r is not None else None


def 执行(conn, sql, 参数=()):
    """写操作：用 with conn 包住——正常自动 commit，抛异常自动 rollback。返回 (lastrowid, rowcount)。"""
    with conn:
        cur = conn.execute(sql, 参数)
        return cur.lastrowid, cur.rowcount


# ======================= 第 2 层：留言仓库类 =======================
class 留言仓库:
    """所有「留言库」的 SQL 都收在这个类里；外面只调方法，不碰 SQL 字符串。"""

    def __init__(self, db_path=DB):
        self.db_path = db_path
        self.conn = 连接(db_path)

    def close(self):
        self.conn.close()

    def __enter__(self):          # with 留言仓库() as 仓: → 进入时返回仓库本身
        return self

    def __exit__(self, exc_type, exc, tb):   # 离开 with 块时无论成败都关连接
        self.close()

    # ---- 读 ----
    def 条数(self):
        return 查一个值(self.conn, "SELECT COUNT(*) FROM 留言")

    def 按标签统计(self):
        return 查多行(self.conn, "SELECT 标签, 条数, 平均字数, 退款条数, 退款提及率 "
                                "FROM v_标签统计 ORDER BY 标签")

    def 按标签长度分组(self):
        return 查多行(self.conn, """
            SELECT 标签,
                   CASE WHEN LENGTH(留言) >= 20 THEN '长(>=20字)' ELSE '短(<20字)' END AS 长度档,
                   COUNT(*) AS 条数, ROUND(AVG(LENGTH(留言)), 2) AS 平均字数
            FROM 留言 GROUP BY 标签, 长度档 ORDER BY 标签, 长度档
        """)

    def 搜索(self, 关键字, 标签=None, 上限=10):
        """按关键字搜留言：LIKE 的 % _ \\ 三个通配符先转义，再参数化传入。"""
        转义 = (关键字.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_"))
        sql = "SELECT 编号, 标签, 留言 FROM 留言 WHERE 留言 LIKE ? ESCAPE '\\'"
        参数 = ["%" + 转义 + "%"]
        if 标签 is not None:
            sql += " AND 标签 = ?"
            参数.append(标签)
        sql += " ORDER BY 编号 LIMIT ?"
        参数.append(上限)
        return 查多行(self.conn, sql, 参数)

    def 最长差评(self, 前几条=3):
        return 查多行(self.conn, "SELECT 编号, LENGTH(留言) AS 字数 FROM 留言 "
                                "WHERE 标签 = '差评' ORDER BY 字数 DESC, 编号 LIMIT ?", (前几条,))

    def 概览(self):
        return {
            "留言数": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言"),
            "回复数": 查一个值(self.conn, "SELECT COUNT(*) FROM 回复"),
            "未回复": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                                        "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)"),
            "退款条数": 查一个值(self.conn, "SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'"),
            "全表平均字数": 查一个值(self.conn, "SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言"),
        }

    # ---- 写 ----
    def 加回复(self, 留言编号, 回复人, 内容):
        """新增一条回复：外键检查已开，留言编号不存在会被数据库拦住并自动回滚。"""
        return 执行(self.conn, "INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)",
                  (留言编号, 回复人, 内容))


def main():
    print("=" * 64)
    print("第 1 层：函数版——4 个函数各管一件事")
    print("=" * 64)
    conn = 连接()
    print("  留言条数：", 查一个值(conn, "SELECT COUNT(*) FROM 留言"))
    rows = 查多行(conn, "SELECT 标签, COUNT(*) AS 条数 FROM 留言 GROUP BY 标签 ORDER BY 标签")
    print("  按标签：", rows)
    one = 查一行(conn, "SELECT 编号, 标签, LENGTH(留言) AS 字数 FROM 留言 WHERE 编号 = ?", ("001",))
    print("  查 001：", one)
    print("  查不存在的 999：", 查一行(conn, "SELECT * FROM 留言 WHERE 编号 = ?", ("999",)))
    new_id, affected = 执行(conn, "UPDATE 留言 SET 标签 = 标签 WHERE 编号 = ?", ("001",))
    print("  执行一条 UPDATE（值不变，只为看返回值）：lastrowid=%s rowcount=%d" % (new_id, affected))
    conn.close()

    print()
    print("=" * 64)
    print("第 2 层：类版——留言仓库，调用方一行拿结果")
    print("=" * 64)
    with 留言仓库() as 仓:
        print("  概览：", 仓.概览())
        print("  按标签统计：")
        for r in 仓.按标签统计():
            print("    %s | %d 条 | 平均 %.2f 字 | 退款 %d 条 | %.1f%%" % (
                r["标签"], r["条数"], r["平均字数"], r["退款条数"], r["退款提及率"]))
        print("  标签×长度档：")
        for r in 仓.按标签长度分组():
            print("    %s | %s | %d 条 | 平均 %.2f" % (r["标签"], r["长度档"], r["条数"], r["平均字数"]))
        print("  最长差评 Top3：", [(r["编号"], r["字数"]) for r in 仓.最长差评(3)])

    print()
    print("=" * 64)
    print("第 3 层：安全与事务——4 个验证")
    print("=" * 64)
    with 留言仓库() as 仓:
        print("  [1] 正常搜索：关键字「退款」→ %d 条" % len(仓.搜索("退款")))
        print("      关键字「退款」+ 标签「差评」→ %d 条" % len(仓.搜索("退款", 标签="差评")))
        print("      关键字「退款」+ 标签「好评」→ %d 条" % len(仓.搜索("退款", 标签="好评")))
        evil = "' OR '1'='1"
        print("  [2] 注入串 %r → %d 条（参数化把整串当普通文字找，找不到）" % (evil, len(仓.搜索(evil))))
        print("      通配符 %r（不转义会命中全部 40 条）→ %d 条" % ("%", len(仓.搜索("%"))))
        print("      下划线 %r（不转义会命中任意 1 个字）→ %d 条" % ("_", len(仓.搜索("_"))))
        before = 仓.概览()["回复数"]
        try:
            仓.加回复("999", "团长", "回复一条不存在的留言")
        except sqlite3.IntegrityError as e:
            print("  [3] 给不存在的留言 999 加回复 → IntegrityError: %s" % e)
        after_fail = 仓.概览()["回复数"]
        new_id, n = 仓.加回复("001", "团长", "已核实，今天下午补送。")
        after_ok = 仓.概览()["回复数"]
        print("  [4] 回复数：操作前 %d → 外键拦截后 %d → 正常加一条后 %d（新回复编号 %d）" % (
            before, after_fail, after_ok, new_id))
        # 把演示加的这条删掉，保证后面的脚本看到的数据还是 10 条回复
        执行(仓.conn, "DELETE FROM 回复 WHERE 回复编号 = ?", (new_id,))
        print("      演示完删掉（按回复编号 %d 精准删）→ 回复数回到 %d" % (new_id, 仓.概览()["回复数"]))

    print()
    print("=" * 64)
    print("离开 with 之后再调用：连接已关")
    print("=" * 64)
    try:
        仓.条数()
    except sqlite3.ProgrammingError as e:
        print("  ProgrammingError: %s" % e)


if __name__ == "__main__":
    main()
