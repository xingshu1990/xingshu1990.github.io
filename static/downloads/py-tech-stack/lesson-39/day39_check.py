# -*- coding: utf-8 -*-
"""
day39_check.py —— 第 39 课·第 11 站：全课自检（逐条断言，不靠「我觉得没问题」）

覆盖 7 组：库结构 / 多列分组 / 窗口函数 / 子查询 / 视图 / 仓库封装 / 小助手历史接入。
每通过一条计数 +1；最后打印「自检结果：N / N 项通过」，有失败则逐条列出并非零退出。

运行：python day39_check.py
"""
import json
import os
import sqlite3
import sys

import day39_store as S

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")
DATA = os.path.join(HERE, "数据39.json")

PASS = 0
FAIL = []


def ok(name, cond, detail=""):
    global PASS
    if cond:
        PASS += 1
    else:
        FAIL.append("%s %s" % (name, detail))
    return cond


def main():
    conn = S.连接(DB)
    cur = conn.cursor()

    # ================= A. 库结构（10 条） =================
    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        ok("A/表存在:" + t, t in tables)
    counts = {t: cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in tables if not t.startswith("sqlite_")}
    ok("A/行数", counts == {"留言": 40, "标签说明": 2, "回复": 10, "助手历史": 19, "运行日志": 2}, str(counts))
    views = sorted(r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='view'"))
    ok("A/视图", views == ["v_标签统计", "v_留言概览"], str(views))
    idx = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")}
    ok("A/索引", {"idx_留言_标签", "idx_回复_留言编号", "idx_历史_路由"} <= idx, str(idx))
    ok("A/完整性", cur.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    cols = [r[1] for r in cur.execute("PRAGMA table_info(助手历史)")]
    ok("A/历史列", len(cols) == 10 and "路由" in cols and "耗时毫秒" in cols)
    ok("A/外键已开", cur.execute("PRAGMA foreign_keys").fetchone()[0] == 1)
    ok("A/文件大小", os.path.getsize(DB) == 61440, str(os.path.getsize(DB)))
    logs = cur.execute("SELECT 批次说明, 条数 FROM 运行日志 ORDER BY 运行号").fetchall()
    ok("A/日志2批", len(logs) == 2 and all(r[1] == 19 for r in logs) and logs[0][0] != logs[1][0])

    # ================= B. 多列分组（12 条） =================
    b1 = dict(cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY 标签").fetchall())
    ok("B/标签", b1 == {"好评": 20, "差评": 20}, str(b1))
    b2 = dict(cur.execute("SELECT CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END, COUNT(*) FROM 留言 GROUP BY 1").fetchall())
    ok("B/长度档", b2 == {"长": 9, "短": 31}, str(b2))
    cells = {(r[0], r[1]): (r[2], r[3], r[4]) for r in cur.execute("""
        SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档,
               COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2)
        FROM 留言 GROUP BY 标签, 档""")}
    ok("B/四格条数", {(k): v[0] for k, v in cells.items()} == {
        ("好评", "短"): 18, ("好评", "长"): 2, ("差评", "短"): 13, ("差评", "长"): 7})
    ok("B/四格总字数", {k: v[1] for k, v in cells.items()} == {
        ("好评", "短"): 273, ("好评", "长"): 42, ("差评", "短"): 210, ("差评", "长"): 171})
    ok("B/四格均值", {k: v[2] for k, v in cells.items()} == {
        ("好评", "短"): 15.17, ("好评", "长"): 21.0, ("差评", "短"): 16.15, ("差评", "长"): 24.43})
    ok("B/四格合计40", sum(v[0] for v in cells.values()) == 40)
    r3 = cur.execute("""SELECT 标签, CASE WHEN 留言 LIKE '%退款%' THEN '提及' ELSE '未提及' END AS 退, COUNT(*)
                        FROM 留言 GROUP BY 标签, 退 ORDER BY 标签, 退""").fetchall()
    ok("B/退款三行", [(x[0], x[1], x[2]) for x in r3] == [("好评", "未提及", 20), ("差评", "提及", 8), ("差评", "未提及", 12)])
    r4 = cur.execute("""SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档,
                               CASE WHEN 留言 LIKE '%退款%' THEN '提' ELSE '未' END AS 退, COUNT(*)
                        FROM 留言 GROUP BY 标签, 档, 退""").fetchall()
    d4 = {(x[0], x[1], x[2]): x[3] for x in r4}
    ok("B/三列6行", len(r4) == 6)
    ok("B/三列值", d4 == {("好评", "短", "未"): 18, ("好评", "长", "未"): 2, ("差评", "短", "提"): 4,
                          ("差评", "短", "未"): 9, ("差评", "长", "提"): 4, ("差评", "长", "未"): 3}, str(d4))
    hv = cur.execute("""SELECT 标签, CASE WHEN LENGTH(留言)>=20 THEN '长' ELSE '短' END AS 档, COUNT(*)
                        FROM 留言 GROUP BY 标签, 档 HAVING COUNT(*) >= 5""").fetchall()
    ok("B/HAVING", sorted((x[0], x[1], x[2]) for x in hv) == sorted([("好评", "短", 18), ("差评", "长", 7), ("差评", "短", 13)]))
    gc = cur.execute("""SELECT GROUP_CONCAT(编号, ' ') FROM 留言
                        WHERE 标签='差评' AND LENGTH(留言)>=20""").fetchone()[0]
    ok("B/GROUP_CONCAT", gc == "001 004 005 006 008 009 011", gc)
    try:
        cur.execute("SELECT 标签, COUNT(*) FROM 留言 GROUP BY ROLLUP(标签)").fetchall()
        ok("B/ROLLUP报错", False)
    except sqlite3.OperationalError as e:
        ok("B/ROLLUP报错", "rollup" in str(e).lower(), str(e))

    # ================= C. 窗口函数（10 条） =================
    w = {r[0]: (r[1], r[2], r[3]) for r in cur.execute("""
        SELECT 编号, ROW_NUMBER() OVER (ORDER BY LENGTH(留言) DESC, 编号),
               RANK() OVER (ORDER BY LENGTH(留言) DESC),
               DENSE_RANK() OVER (ORDER BY LENGTH(留言) DESC)
        FROM 留言 WHERE 标签='差评'""")}
    ok("C/006", w["006"] == (3, 3, 3), str(w["006"]))
    ok("C/008", w["008"] == (4, 3, 3), str(w["008"]))
    ok("C/005", w["005"] == (5, 5, 4), str(w["005"]))
    ok("C/004", w["004"] == (7, 7, 5), str(w["004"]))
    top2 = cur.execute("""SELECT 标签, 编号 FROM (
            SELECT 标签, 编号, ROW_NUMBER() OVER (PARTITION BY 标签 ORDER BY LENGTH(留言) DESC, 编号) rn FROM 留言)
        WHERE rn <= 2 ORDER BY 标签, rn""").fetchall()
    ok("C/分区Top2", [(x[0], x[1]) for x in top2] == [("好评", "021"), ("好评", "026"), ("差评", "001"), ("差评", "009")])
    cum = cur.execute("""SELECT 编号, 累计 FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计
            FROM 留言 WHERE 标签='差评') WHERE 编号 IN ('001','006','008','038')""").fetchall()
    dcum = {r[0]: r[1] for r in cum}
    ok("C/累计值", dcum == {"001": 31, "006": 85, "008": 109, "038": 209}, str(dcum))
    first50 = cur.execute("""SELECT 编号, 累计 FROM (
            SELECT 编号, SUM(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS 累计
            FROM 留言 WHERE 标签='差评') WHERE 累计 >= 190.5 ORDER BY 累计 LIMIT 1""").fetchone()
    ok("C/过半位置", first50[0] == "038" and first50[1] == 209, str(first50))
    above = cur.execute("""SELECT 标签, COUNT(*) FROM (
            SELECT 标签, LENGTH(留言) AS n, AVG(LENGTH(留言)) OVER (PARTITION BY 标签) AS a FROM 留言)
        WHERE n > a GROUP BY 标签""").fetchall()
    ok("C/窗口高于均值", sorted((x[0], x[1]) for x in above) == [("好评", 9), ("差评", 7)])
    lag = cur.execute("""SELECT 编号, 字数 - 上一条 FROM (
            SELECT 编号, LENGTH(留言) AS 字数, LAG(LENGTH(留言)) OVER (ORDER BY LENGTH(留言) DESC, 编号) AS 上一条
            FROM 留言 WHERE 标签='差评') WHERE 编号 IN ('001','009','008')""").fetchall()
    dlag = {r[0]: r[1] for r in lag}
    ok("C/LAG", dlag["001"] is None and dlag["009"] == -1 and dlag["008"] == 0, str(dlag))

    # ================= D. 子查询（12 条） =================
    ok("D/全表均值", cur.execute("SELECT ROUND(AVG(LENGTH(留言)),2) FROM 留言").fetchone()[0] == 17.4)
    ok("D/全表字数", cur.execute("SELECT SUM(LENGTH(留言)) FROM 留言").fetchone()[0] == 696)
    corr = [r[0] for r in cur.execute("""SELECT 编号 FROM 留言 m WHERE LENGTH(m.留言) >
            (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签 = m.标签) ORDER BY 编号""")]
    ok("D/相关子查询16条", len(corr) == 16, str(len(corr)))
    ok("D/相关子查询名单", corr == ["001", "003", "004", "005", "006", "008", "009", "010", "011", "012",
                                 "017", "020", "021", "022", "025", "026"], str(corr))
    derived = [r[0] for r in cur.execute("""SELECT m.编号 FROM 留言 m
            JOIN (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签) a ON a.标签 = m.标签
            WHERE LENGTH(m.留言) > a.均值 ORDER BY m.编号""")]
    ok("D/派生表一致", derived == corr)
    ok("D/IN有回复10", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 10)
    ok("D/NOT IN 30", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 30)
    ok("D/差评未回复15", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评' AND 编号 NOT IN (SELECT 留言编号 FROM 回复)").fetchone()[0] == 15)
    ok("D/NULL比较1", cur.execute("SELECT 'A' NOT IN ('A', NULL)").fetchone()[0] == 0)
    ok("D/NULL比较2", cur.execute("SELECT 'B' NOT IN ('A', NULL)").fetchone()[0] is None)
    ok("D/NOT IN遇NULL0行", cur.execute("SELECT COUNT(*) FROM 留言 WHERE 编号 NOT IN (SELECT 留言编号 FROM 回复 UNION ALL SELECT NULL)").fetchone()[0] == 0)
    ok("D/NOT EXISTS 30", cur.execute("SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS (SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)").fetchone()[0] == 30)
    hav = cur.execute("""SELECT 标签, ROUND(AVG(LENGTH(留言)),2) FROM 留言 GROUP BY 标签
                         HAVING AVG(LENGTH(留言)) > (SELECT AVG(LENGTH(留言)) FROM 留言)""").fetchall()
    ok("D/HAVING子查询", [(x[0], x[1]) for x in hav] == [("差评", 19.05)], str(hav))
    cte = dict(cur.execute("""WITH 统计 AS (SELECT 标签, AVG(LENGTH(留言)) AS 均值 FROM 留言 GROUP BY 标签)
        SELECT t.标签, (SELECT COUNT(*) FROM 留言 m WHERE m.标签=t.标签 AND LENGTH(m.留言) > t.均值)
        FROM 统计 t""").fetchall())
    ok("D/CTE", cte == {"好评": 9, "差评": 7}, str(cte))
    scalar = cur.execute("SELECT (SELECT 留言 FROM 留言 WHERE 标签='差评') FROM 留言 WHERE 编号='003'").fetchone()[0]
    ok("D/标量静默取首行", scalar.startswith("团长你好"), scalar[:10])
    diff = cur.execute("""SELECT ROUND(LENGTH(m.留言) - (SELECT AVG(LENGTH(m2.留言)) FROM 留言 m2 WHERE m2.标签=m.标签), 2)
                          FROM 留言 m WHERE 编号='001'""").fetchone()[0]
    ok("D/标量差值", diff == 11.95, str(diff))

    # ================= E. 视图（8 条） =================
    ok("E/视图数2", cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0] == 2)
    vs = {r[0]: (r[1], r[2], r[3], r[4]) for r in cur.execute("SELECT * FROM v_标签统计")}
    ok("E/好评视图", vs["好评"] == (20, 15.75, 0, 0.0), str(vs.get("好评")))
    ok("E/差评视图", vs["差评"] == (20, 19.05, 8, 40.0), str(vs.get("差评")))
    ov = cur.execute("SELECT 标签, 字数, 提及退款 FROM v_留言概览 WHERE 编号='002'").fetchone()
    ok("E/概览002", tuple(ov) == ("差评", 18, 1), str(tuple(ov)))
    ok("E/概览筛退款", cur.execute("SELECT COUNT(*) FROM v_留言概览 WHERE 提及退款=1 AND 标签='差评'").fetchone()[0] == 8)
    try:
        cur.execute("UPDATE v_标签统计 SET 条数 = 1")
        ok("E/聚合视图只读", False)
    except sqlite3.OperationalError as e:
        ok("E/聚合视图只读", "cannot modify" in str(e), str(e))
    try:
        cur.execute("SELECT * FROM v_不存在")
        ok("E/不存在视图报错", False)
    except sqlite3.OperationalError as e:
        ok("E/不存在视图报错", "no such table" in str(e), str(e))
    try:
        cur.execute("CREATE VIEW v_留言概览 AS SELECT 1")
        ok("E/重复建视图报错", False)
    except sqlite3.OperationalError as e:
        ok("E/重复建视图报错", "already exists" in str(e), str(e))

    # ================= F. 仓库封装（12 条） =================
    with S.留言仓库(DB) as 仓:
        ov2 = 仓.概览()
        ok("F/概览", ov2 == {"留言数": 40, "回复数": 10, "未回复": 30, "退款条数": 8, "全表平均字数": 17.4}, str(ov2))
        ok("F/按标签统计", [(r["标签"], r["条数"], r["平均字数"]) for r in 仓.按标签统计()] ==
           [("好评", 20, 15.75), ("差评", 20, 19.05)])
        ok("F/标签长度4行", len(仓.按标签长度分组()) == 4)
        sr = 仓.搜索("退款", 上限=20)
        ok("F/搜索退款8", [r["编号"] for r in sr] == ["002", "004", "006", "008", "011", "029", "037", "040"], str(len(sr)))
        ok("F/搜索退款好评0", len(仓.搜索("退款", 标签="好评")) == 0)
        ok("F/注入0", len(仓.搜索("' OR '1'='1")) == 0)
        ok("F/百分号转义0", len(仓.搜索("%")) == 0)
        ok("F/下划线转义0", len(仓.搜索("_")) == 0)
        ok("F/最长差评", [(r["编号"], r["字数"]) for r in 仓.最长差评(3)] == [("001", 31), ("009", 30), ("006", 24)])
        try:
            仓.加回复("999", "团长", "x")
            ok("F/外键拦截", False)
        except sqlite3.IntegrityError as e:
            ok("F/外键拦截", "FOREIGN KEY" in str(e), str(e))
        ok("F/外键失败后仍10", 仓.概览()["回复数"] == 10)
        nid, _ = 仓.加回复("001", "团长", "已核实，今天下午补送。")
        after = 仓.概览()["回复数"]
        S.执行(仓.conn, "DELETE FROM 回复 WHERE 回复编号 = ?", (nid,))
        ok("F/加回复11再删回10", nid >= 11 and after == 11 and 仓.概览()["回复数"] == 10)
    try:
        仓.条数()
        ok("F/关连接报错", False)
    except sqlite3.ProgrammingError as e:
        ok("F/关连接报错", "closed" in str(e), str(e))
    ok("F/查一行None", S.查一行(conn, "SELECT * FROM 留言 WHERE 编号=?", ("999",)) is None)

    # ================= G. 小助手历史接入（12 条） =================
    ok("G/历史19行", cur.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0] == 19)
    ok("G/日志2行", cur.execute("SELECT COUNT(*) FROM 运行日志").fetchone()[0] == 2)
    rt = {r[0]: r[1] for r in cur.execute("SELECT 路由, COUNT(*) FROM 助手历史 GROUP BY 路由")}
    ok("G/路由分布", rt == {"task": 8, "feedback": 8, "chat": 2, "clarify": 1}, str(rt))
    se = {r[0]: r[1] for r in cur.execute("SELECT 情感, COUNT(*) FROM 助手历史 WHERE 路由='feedback' GROUP BY 情感")}
    ok("G/情感4比4", se == {"好评": 4, "差评": 4}, str(se))
    tools = {}
    for t in ("查价格", "查库存", "算运费", "查订单"):
        tools[t] = cur.execute("SELECT COALESCE(SUM((LENGTH(工具)-LENGTH(REPLACE(工具, ?, '')))/LENGTH(?)),0) FROM 助手历史", (t, t)).fetchone()[0]
    ok("G/工具次数", tools == {"查价格": 8, "查库存": 4, "算运费": 5, "查订单": 2}, str(tools))
    ok("G/工具合计19", sum(tools.values()) == 19)
    m05 = cur.execute("SELECT 路由, 意图, 步骤数, 工具 FROM 助手历史 WHERE 消息编号='M05'").fetchone()
    ok("G/M05", tuple(m05) == ("task", "order_and_freight", 2, "查订单,算运费"), str(tuple(m05)))
    ok("G/搜退款M11", [r[0] for r in cur.execute("SELECT 消息编号 FROM 助手历史 WHERE 输入 LIKE '%退款%'")] == ["M11"])
    rec = [r[0] for r in cur.execute("SELECT 消息编号 FROM 助手历史 ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT 3")]
    ok("G/最近3条", rec == ["M19", "M18", "M17"], str(rec))
    ok("G/写入时间非空", cur.execute("SELECT COUNT(*) FROM 助手历史 WHERE 写入时间 IS NULL OR 写入时间=''").fetchone()[0] == 0)
    data = json.load(open(DATA, encoding="utf-8"))
    ok("G/JSON对账", data["json_vs_sqlite_all_same"] is True and data["assistant_rows"] == 19 and data["run_log_rows"] == 2)
    ok("G/日志均19条", cur.execute("SELECT COUNT(*) FROM 运行日志 WHERE 条数=19").fetchone()[0] == 2)

    conn.close()

    total = PASS + len(FAIL)
    print("=" * 64)
    print("第 39 课自检（库结构 / 多列分组 / 窗口 / 子查询 / 视图 / 仓库 / 历史接入）")
    print("=" * 64)
    for f in FAIL:
        print("  [FAIL]", f)
    print("自检结果：%d / %d 项通过" % (PASS, total))
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
