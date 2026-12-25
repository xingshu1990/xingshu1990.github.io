# -*- coding: utf-8 -*-
"""
day39_history.py —— 第 39 课·第 8 站（项目接入）：给第 32 课留言小助手接上 SQLite 历史记录

第 32 课的小助手每次跑完把 19 条记录整包写进 助手记录.json：重跑一次旧的就没了，也没法按条件查。
本脚本做的事：
    1. 定义 class 历史仓库：把「一条记录入账 / 一批记日志 / 按路由统计 / 按工具计数 / 搜历史」收进类里
    2. 真调用第 32 课 day32_assistant.handle() 跑 19 条消息，每条计时后写入 助手历史 表（UPSERT）
    3. 再跑第二遍：助手历史 仍 19 行（幂等），运行日志 2 行（追加）——JSON 做不到的两件事
    4. 6 组历史查询 + 与 助手记录.json 逐项对账
    5. 写 报告39.md 与 数据39.json

运行：python day39_history.py
"""
import json
import os
import sqlite3
import time

import day32_assistant as A
import day32_data as D
import day39_store as S

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "留言库39.db")
REPORT = os.path.join(HERE, "报告39.md")
DATA_JSON = os.path.join(HERE, "数据39.json")

UPSERT = """
    INSERT INTO 助手历史
        (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))
    ON CONFLICT(消息编号) DO UPDATE SET
        输入 = excluded.输入, 路由 = excluded.路由, 意图 = excluded.意图, 情感 = excluded.情感,
        回复 = excluded.回复, 步骤数 = excluded.步骤数, 工具 = excluded.工具,
        耗时毫秒 = excluded.耗时毫秒, 写入时间 = datetime('now', 'localtime')
"""


class 历史仓库:
    """小助手历史账本：一条消息一行（主键=消息编号），每跑一批往运行日志追加一行。"""

    def __init__(self, db_path=DB):
        self.conn = S.连接(db_path)

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def 记一批(self, 记录列表, 耗时列表, 批次说明):
        """一批写入：19 条记录 UPSERT + 1 条运行日志，全在同一个事务里。"""
        with self.conn:
            for rec, ms in zip(记录列表, 耗时列表):
                d = rec.get("detail") or {}
                self.conn.execute(UPSERT, (
                    rec["id"], rec["input"], rec["route"], rec.get("intent") or "",
                    d.get("sentiment") or "", rec["reply"], int(d.get("n_steps") or 0),
                    ",".join(d.get("tools") or []), round(ms, 3)))
            self.conn.execute(
                "INSERT INTO 运行日志 (批次说明, 条数, 总耗时毫秒) VALUES (?, ?, ?)",
                (批次说明, len(记录列表), round(sum(耗时列表), 3)))

    def 总数(self):
        return S.查一个值(self.conn, "SELECT COUNT(*) FROM 助手历史")

    def 日志条数(self):
        return S.查一个值(self.conn, "SELECT COUNT(*) FROM 运行日志")

    def 按路由统计(self):
        return S.查多行(self.conn, """
            SELECT 路由, COUNT(*) AS 条数, ROUND(AVG(耗时毫秒), 3) AS 平均毫秒,
                   ROUND(MAX(耗时毫秒), 3) AS 最慢毫秒
            FROM 助手历史 GROUP BY 路由 ORDER BY 条数 DESC, 路由
        """)

    def 按情感统计(self):
        return S.查多行(self.conn, """
            SELECT 情感, COUNT(*) AS 条数 FROM 助手历史
            WHERE 路由 = 'feedback' GROUP BY 情感 ORDER BY 情感
        """)

    def 工具次数(self, 工具名):
        return S.查一个值(self.conn, """
            SELECT COALESCE(SUM((LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)), 0)
            FROM 助手历史
        """, (工具名, 工具名))

    def 查一条(self, 消息编号):
        return S.查一行(self.conn, "SELECT * FROM 助手历史 WHERE 消息编号 = ?", (消息编号,))

    def 搜索(self, 关键字, 路由=None, 上限=10):
        转义 = 关键字.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql = "SELECT 消息编号, 路由, 输入 FROM 助手历史 WHERE 输入 LIKE ? ESCAPE '\\'"
        参数 = ["%" + 转义 + "%"]
        if 路由 is not None:
            sql += " AND 路由 = ?"
            参数.append(路由)
        sql += " ORDER BY 消息编号 LIMIT ?"
        参数.append(上限)
        return S.查多行(self.conn, sql, 参数)

    def 最近(self, n=3):
        return S.查多行(self.conn, "SELECT 消息编号, 路由, 输入, 写入时间 FROM 助手历史 "
                                  "ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT ?", (n,))

    def 运行日志(self):
        return S.查多行(self.conn, "SELECT 运行号, 批次说明, 条数, 总耗时毫秒, 记录时间 "
                                  "FROM 运行日志 ORDER BY 运行号")


def 跑一批(仓库, 批次说明):
    """真调用第 32 课的 handle()，逐条计时并写入历史。"""
    recs, times = [], []
    for m in D.MESSAGES:
        t0 = time.perf_counter()
        rec = A.handle(m["id"], m["text"])
        ms = (time.perf_counter() - t0) * 1000
        recs.append(rec)
        times.append(ms)
    仓库.记一批(recs, times, 批次说明)
    return recs, times


def main():
    data = {}
    with 历史仓库() as 仓:
        print("=" * 64)
        print("1. 第 1 次批量：真调用 day32_assistant.handle() 19 条 → 入账")
        print("=" * 64)
        print("  入账前：助手历史 %d 行 ｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))
        recs1, times1 = 跑一批(仓, "第 1 次批量：第 32 课 19 条混合消息")
        print("  本批 19 条耗时 %.3f 毫秒（平均 %.3f 毫秒/条，最慢 %.3f 毫秒）" % (
            sum(times1), sum(times1) / len(times1), max(times1)))
        print("  入账后：助手历史 %d 行 ｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))

        print()
        print("=" * 64)
        print("2. 第 2 次批量：重跑同一批 19 条 → 历史不翻倍，日志多一行")
        print("=" * 64)
        recs2, times2 = 跑一批(仓, "第 2 次批量：重跑验证幂等（UPSERT）")
        print("  重跑后：助手历史 %d 行（仍是 19，不是 38）｜ 运行日志 %d 行" % (仓.总数(), 仓.日志条数()))
        print("  两批回复逐条一致？", all(a["reply"] == b["reply"] for a, b in zip(recs1, recs2)))

        print()
        print("=" * 64)
        print("3. 历史查询 1：按路由分组（GROUP BY）")
        print("=" * 64)
        q_route = 仓.按路由统计()
        for r in q_route:
            print("  %-8s | %2d 条 | 平均 %.3f 毫秒 | 最慢 %.3f 毫秒" % (
                r["路由"], r["条数"], r["平均毫秒"], r["最慢毫秒"]))

        print()
        print("=" * 64)
        print("4. 历史查询 2：反馈 8 条按情感分（WHERE + GROUP BY）")
        print("=" * 64)
        q_senti = 仓.按情感统计()
        for r in q_senti:
            print("  %s：%d 条" % (r["情感"], r["条数"]))

        print()
        print("=" * 64)
        print("5. 历史查询 3：每个工具被调用了几次（REPLACE 计数）")
        print("=" * 64)
        工具表 = {}
        for tool in ("查价格", "查库存", "算运费", "查订单"):
            工具表[tool] = 仓.工具次数(tool)
            print("  %s：%d 次" % (tool, 工具表[tool]))
        print("  合计 %d 次（与 JSON 里 8 条办事记录的 tools 总数对账）" % sum(工具表.values()))

        print()
        print("=" * 64)
        print("6. 历史查询 4：按编号查一条完整记录（参数化 ?）")
        print("=" * 64)
        one = 仓.查一条("M05")
        print("  M05 路由=%s ｜ 意图=%s ｜ 步骤=%d ｜ 工具=%s" % (
            one["路由"], one["意图"], one["步骤数"], one["工具"]))
        print("  输入：%s" % one["输入"])
        print("  回复：%s" % one["回复"])

        print()
        print("=" * 64)
        print("7. 历史查询 5：搜含「退款」的历史记录（LIKE 转义 + 参数化）")
        print("=" * 64)
        q_kw = 仓.搜索("退款")
        for r in q_kw:
            print("  %s | %s | %s" % (r["消息编号"], r["路由"], r["输入"]))
        print("  共 %d 条；搜 %r → %d 条" % (len(q_kw), "' OR '1'='1", len(仓.搜索("' OR '1'='1"))))

        print()
        print("=" * 64)
        print("8. 历史查询 6：最近 3 条（ORDER BY 写入时间 DESC）+ 运行日志")
        print("=" * 64)
        for r in 仓.最近(3):
            print("  %s | %s | %s | %s" % (r["消息编号"], r["路由"], r["输入"][:18], r["写入时间"]))
        print("  运行日志：")
        for r in 仓.运行日志():
            print("    #%d %s ｜ %d 条 ｜ %.3f 毫秒 ｜ %s" % (
                r["运行号"], r["批次说明"], r["条数"], r["总耗时毫秒"], r["记录时间"]))

        print()
        print("=" * 64)
        print("9. 与第 32 课 助手记录.json 对账")
        print("=" * 64)
        j = json.load(open(os.path.join(HERE, "助手记录.json"), encoding="utf-8"))
        jrecs = j["records"]
        j_route = {}
        for r in jrecs:
            j_route[r["route"]] = j_route.get(r["route"], 0) + 1
        s_route = {r["路由"]: r["条数"] for r in q_route}
        j_senti = {}
        for r in jrecs:
            if r["route"] == "feedback":
                s = r["detail"]["sentiment"]
                j_senti[s] = j_senti.get(s, 0) + 1
        s_senti = {r["情感"]: r["条数"] for r in q_senti}
        j_tools = sum(len(r["detail"].get("tools") or []) for r in jrecs)
        checks = [
            ("记录总数", len(jrecs), 仓.总数()),
            ("按路由分布", j_route, s_route),
            ("反馈情感分布", j_senti, s_senti),
            ("工具调用总数", j_tools, sum(工具表.values())),
        ]
        all_same = True
        for name, a, b in checks:
            same = (a == b)
            all_same = all_same and same
            print("  %s：JSON %s ｜ SQLite %s ｜ %s" % (name, a, b, "一致" if same else "不一致！"))
        print("  全部一致？", all_same)

        data = {
            "assistant_rows": 仓.总数(),
            "run_log_rows": 仓.日志条数(),
            "route_stats": q_route,
            "sentiment_stats": q_senti,
            "tool_counts": 工具表,
            "tools_total": sum(工具表.values()),
            "refund_search": [r["消息编号"] for r in q_kw],
            "json_vs_sqlite_all_same": all_same,
            "batch1_ms": round(sum(times1), 3),
            "batch2_ms": round(sum(times2), 3),
        }

    # ---------- 写 JSON ----------
    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------- 写报告 ----------
    md = []
    md.append("# 第 39 课实测报告：SQL 进阶与项目接入\n")
    md.append("- 数据库：`code/留言库39.db`（留言 40 / 标签说明 2 / 回复 10 / 助手历史 19 / 运行日志 2）")
    md.append("- 助手模块：第 32 课 `day32_assistant.handle()` 真调用 2 批 × 19 条")
    md.append("- 运行：`python day39_history.py`（本机 Python %s / SQLite %s）\n" % (
        ".".join(str(x) for x in __import__("sys").version_info[:3]), sqlite3.sqlite_version))
    md.append("## 一、历史查询结果\n")
    md.append("### 1. 按路由统计\n")
    md.append("| 路由 | 条数 | 平均耗时（毫秒） | 最慢（毫秒） |")
    md.append("|---|---|---|---|")
    for r in q_route:
        md.append("| %s | %d | %.3f | %.3f |" % (r["路由"], r["条数"], r["平均毫秒"], r["最慢毫秒"]))
    md.append("\n### 2. 反馈 8 条按情感\n")
    md.append("| 情感 | 条数 |")
    md.append("|---|---|")
    for r in q_senti:
        md.append("| %s | %d |" % (r["情感"], r["条数"]))
    md.append("\n### 3. 工具调用次数\n")
    md.append("| 工具 | 次数 |")
    md.append("|---|---|")
    for k, v in 工具表.items():
        md.append("| %s | %d |" % (k, v))
    md.append("\n## 二、JSON vs SQLite\n")
    md.append("| 项目 | 助手记录.json（第 32 课） | 助手历史表（第 39 课） |")
    md.append("|---|---|---|")
    md.append("| 存储方式 | 整包覆盖写 | 一条一行 UPSERT + 运行日志追加 |")
    md.append("| 重跑一批 | 旧记录被覆盖，只剩 19 条 | 历史仍 19 条，日志 +1 行 |")
    md.append("| 按条件查 | 全读进来写 for + if | 一句 SQL（GROUP BY / WHERE / LIKE） |")
    md.append("| 约束 | 无 | 主键 / NOT NULL / 索引 |")
    md.append("| 对账 | 路由 %s ｜ 情感 %s ｜ 工具 %d 次 | 一致：%s |" % (
        j_route, j_senti, j_tools, all_same))
    md.append("\n## 三、结论\n")
    md.append("- 历史表用消息编号做主键 + UPSERT：同一批重跑多少次都只有 19 行；运行日志单独追加，能看出跑过几批。")
    md.append("- 查询入口全部收在 `历史仓库` 类里：搜索用参数化 + LIKE 转义，注入串 `' OR '1'='1` 返回 0 条。")
    md.append("- 19 条小样本下 SQLite 文件（%.1f KB）比 JSON（%.1f KB）大，这是「固定页 + 索引」的启动成本；"
              "数据一多、查询一多，SQLite 的优势才拉开。" % (os.path.getsize(DB) / 1024, os.path.getsize(os.path.join(HERE, "助手记录.json")) / 1024))
    open(REPORT, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print()
    print("已写出：%s / %s" % (os.path.basename(REPORT), os.path.basename(DATA_JSON)))


if __name__ == "__main__":
    main()
