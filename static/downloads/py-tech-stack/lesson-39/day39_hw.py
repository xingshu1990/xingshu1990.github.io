# -*- coding: utf-8 -*-
"""
day39_hw.py —— 第 39 课今日作业（在副本 作业39.db 上做，不动主库）

6 道题：
    1. 多列分组：标签 × 是否提及退款（3 行）
    2. 窗口函数：每个标签内最长的留言（RANK 保留并列）
    3. 视图：建 v_差评长留言，查条数/编号/平均字数
    4. 参数化搜索：苹果 5 条；注入串 0 条；% 0 条
    5. 事务与幂等：加回复后回滚回到 10；UPSERT 同一条两次仍只 1 行
    6. 手算 6 个数字

运行：python day39_hw.py  →  写出 作业结果39.json
"""
import json
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "作业39.db")
OUT = os.path.join(HERE, "作业结果39.json")

UPSERT = """
    INSERT INTO 助手历史 (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(消息编号) DO UPDATE SET 输入 = excluded.输入, 回复 = excluded.回复
"""


def main():
    shutil.copyfile(SRC, DB)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()
    R = {}

    # ---- 题 1：标签 × 是否提及退款 ----
    q1 = cur.execute("""
        SELECT 标签, CASE WHEN 留言 LIKE '%退款%' THEN '提及退款' ELSE '未提及' END AS 退款, COUNT(*) AS 条数
        FROM 留言 GROUP BY 标签, 退款 ORDER BY 标签, 条数
    """).fetchall()
    R["q1_cells"] = [[r["标签"], r["退款"], r["条数"]] for r in q1]

    # ---- 题 2：每个标签内最长留言（RANK 保留并列） ----
    q2 = cur.execute("""
        SELECT 标签, 编号, 字数 FROM (
            SELECT 标签, 编号, LENGTH(留言) AS 字数,
                   RANK() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC) AS rk
            FROM 留言
        ) WHERE rk = 1 ORDER BY 标签, 编号
    """).fetchall()
    R["q2_longest"] = [[r["标签"], r["编号"], r["字数"]] for r in q2]

    # ---- 题 3：视图 v_差评长留言 ----
    cur.execute("DROP VIEW IF EXISTS v_差评长留言")
    cur.execute("""
        CREATE VIEW v_差评长留言 AS
        SELECT 编号, 留言, LENGTH(留言) AS 字数 FROM 留言
        WHERE 标签 = '差评' AND LENGTH(留言) >= 20
    """)
    conn.commit()
    v = cur.execute("SELECT 编号, 字数 FROM v_差评长留言 ORDER BY 编号").fetchall()
    R["q3_view_rows"] = len(v)
    R["q3_view_ids"] = [r["编号"] for r in v]
    R["q3_view_avg"] = cur.execute("SELECT ROUND(AVG(字数), 2) FROM v_差评长留言").fetchone()[0]
    R["q3_view_in_master"] = cur.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='view' AND name='v_差评长留言'").fetchone()[0] == 1

    # ---- 题 4：参数化搜索 ----
    def 搜(kw):
        return [r["编号"] for r in cur.execute(
            "SELECT 编号 FROM 留言 WHERE 留言 LIKE ? ESCAPE '\\' ORDER BY 编号",
            ("%" + kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%",))]
    R["q4_apple"] = 搜("苹果")
    R["q4_inject"] = 搜("' OR '1'='1")
    R["q4_percent"] = 搜("%")

    # ---- 题 5：事务回滚 + UPSERT 幂等 ----
    before = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    conn.execute("BEGIN")
    conn.execute("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES ('002', '客服', '已退款，请查收。')")
    mid = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    conn.rollback()
    after = cur.execute("SELECT COUNT(*) FROM 回复").fetchone()[0]
    R["q5_replies"] = [before, mid, after]

    for _ in range(2):
        cur.execute(UPSERT, ("H01", "测试消息：你好", "chat", "", "", "测试回复", 0, "", 0.0))
    conn.commit()
    R["q5_upsert_rows"] = cur.execute("SELECT COUNT(*) FROM 助手历史 WHERE 消息编号='H01'").fetchone()[0]
    R["q5_history_total"] = cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0]
    cur.execute("DELETE FROM 助手历史 WHERE 消息编号='H01'")
    conn.commit()
    R["q5_history_after_delete"] = cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0]

    # ---- 题 6：手算 ----
    from fractions import Fraction
    R["q6"] = {
        "long_rate": round(float(Fraction(4, 7)) * 100, 1),
        "short_rate": round(float(Fraction(4, 13)) * 100, 1),
        "ratio": round(float(Fraction(4, 7) / Fraction(4, 13)), 2),
        "cum8": round(float(Fraction(190, 381)) * 100, 1),
        "scan_ratio": (40 * 40) // (40 + 40),
        "upsert_save_pct": round((38 - 19) / 38 * 100, 1),
    }

    conn.close()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=2)

    print("=" * 64)
    print("第 39 课作业结果（作业39.db + 作业结果39.json）")
    print("=" * 64)
    print("题1 标签×退款：", R["q1_cells"])
    print("题2 各标签最长：", R["q2_longest"])
    print("题3 视图 v_差评长留言：%d 条 ｜ %s ｜ 平均 %.2f 字 ｜ 目录里有视图=%s" % (
        R["q3_view_rows"], " ".join(R["q3_view_ids"]), R["q3_view_avg"], R["q3_view_in_master"]))
    print("题4 搜苹果：%s（%d 条）｜ 注入串：%d 条 ｜ %%：%d 条" % (
        " ".join(R["q4_apple"]), len(R["q4_apple"]), len(R["q4_inject"]), len(R["q4_percent"])))
    print("题5 回复数：操作前 %d → 事务中 %d → 回滚后 %d ｜ UPSERT 两次仍 %d 行（历史共 %d 行）｜ 删 H01 后 %d 行" % (
        R["q5_replies"][0], R["q5_replies"][1], R["q5_replies"][2],
        R["q5_upsert_rows"], R["q5_history_total"], R["q5_history_after_delete"]))
    print("题6 手算：", R["q6"])
    print("已写出：作业结果39.json")


if __name__ == "__main__":
    main()
