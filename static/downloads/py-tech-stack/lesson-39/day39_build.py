# -*- coding: utf-8 -*-
"""
day39_build.py —— 第 39 课·第 1 站：建好本课要用的库「留言库39.db」

在 第 38 课 三张表（留言 40 / 标签说明 2 / 回复 10）的基础上，再加两张给「小助手」用的表：
    助手历史(消息编号 PK, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    运行日志(运行号自增, 批次说明, 条数, 总耗时毫秒, 记录时间)

数据来源（全部来自本目录已有文件，不联网、不手工编数）：
    留言 40 条   ← 标注留言.csv（第 18 课语料）
    回复 10 条   ← 第 38 课 day38_join.py 里写死的那 10 条
    助手历史 19 条 ← 助手记录.json（第 32 课批量验收产出）

运行：python day39_build.py
"""
import csv
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
ASSIST_JSON = os.path.join(HERE, "助手记录.json")
DB = os.path.join(HERE, "留言库39.db")

# 第 38 课用过的 2 条标签说明与 10 条回复（原样搬过来，保证两课数据一致）
LABEL_RULES = [
    ("好评", "点赞 / 表扬，无需回访", 0),
    ("差评", "需要回访处理", 2),
]
REPLIES = [
    ("002", "团长", "非常抱歉，已登记退款，今天处理。"),
    ("004", "团长", "缺货没提前通知是我们的问题，退款马上办。"),
    ("006", "客服", "压坏的苹果拍照发我，按个数赔付。"),
    ("008", "客服", "补发一盒鸡蛋，明天送到自提点。"),
    ("011", "团长", "已联系自提点整改，感谢反馈。"),
    ("003", "团长", "谢谢支持，蔬菜是今早到的。"),
    ("007", "客服", "感谢点赞，我们会继续保持。"),
    ("012", "团长", "喜欢就好，下周还有新水果。"),
    ("015", "客服", "谢谢夸奖，欢迎下次再来。"),
    ("020", "团长", "收到好评，已记入团长积分。"),
]


def load_messages():
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    return rows


def load_assistant_records():
    data = json.load(open(ASSIST_JSON, encoding="utf-8"))
    records = data["records"]
    avg_ms = data["metrics"]["elapsed_ms"] / len(records)   # JSON 只存整批耗时，这里平均分摊
    out = []
    for r in records:
        d = r.get("detail") or {}
        out.append((
            r["id"], r["input"], r["route"], r.get("intent") or "",
            d.get("sentiment") or "", r["reply"],
            int(d.get("n_steps") or 0),
            ",".join(d.get("tools") or []),
            round(avg_ms, 3),
        ))
    return out, data["metrics"]["elapsed_ms"]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,
            留言 TEXT NOT NULL,
            标签 TEXT NOT NULL CHECK (标签 IN ('好评', '差评'))
        )
    """)
    cur.execute("""
        CREATE TABLE 标签说明 (
            标签 TEXT PRIMARY KEY,
            说明 TEXT NOT NULL,
            处理时限天 INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE 回复 (
            回复编号 INTEGER PRIMARY KEY AUTOINCREMENT,
            留言编号 TEXT NOT NULL REFERENCES 留言(编号),
            回复人 TEXT NOT NULL,
            内容 TEXT NOT NULL
        )
    """)
    # 给第 32 课小助手用的「历史账本」：一条消息一行，消息编号是主键 → 重跑同一条不会翻倍
    cur.execute("""
        CREATE TABLE 助手历史 (
            消息编号 TEXT PRIMARY KEY,
            输入 TEXT NOT NULL,
            路由 TEXT NOT NULL,
            意图 TEXT DEFAULT '',
            情感 TEXT DEFAULT '',
            回复 TEXT NOT NULL,
            步骤数 INTEGER NOT NULL DEFAULT 0,
            工具 TEXT NOT NULL DEFAULT '',
            耗时毫秒 REAL NOT NULL DEFAULT 0,
            写入时间 TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)
    # 追加式运行日志：每跑一批就多一行，永远不覆盖旧行
    cur.execute("""
        CREATE TABLE 运行日志 (
            运行号 INTEGER PRIMARY KEY AUTOINCREMENT,
            批次说明 TEXT NOT NULL,
            条数 INTEGER NOT NULL,
            总耗时毫秒 REAL NOT NULL,
            记录时间 TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    msgs = load_messages()
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", msgs)
    cur.executemany("INSERT INTO 标签说明 (标签, 说明, 处理时限天) VALUES (?, ?, ?)", LABEL_RULES)
    cur.executemany("INSERT INTO 回复 (留言编号, 回复人, 内容) VALUES (?, ?, ?)", REPLIES)
    hist, total_ms = load_assistant_records()
    cur.executemany(
        "INSERT INTO 助手历史 (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", hist)

    cur.execute("CREATE INDEX idx_留言_标签 ON 留言 (标签)")
    cur.execute("CREATE INDEX idx_回复_留言编号 ON 回复 (留言编号)")
    cur.execute("CREATE INDEX idx_历史_路由 ON 助手历史 (路由)")
    conn.commit()

    print("=" * 64)
    print("建库完成：", os.path.basename(DB), "｜ %.1f KB" % (os.path.getsize(DB) / 1024))
    print("=" * 64)
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        n = cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        print("  表 %-6s → %2d 行" % (t, n))
    print("  第 32 课整批耗时（JSON 原值）：%.3f 毫秒 → 19 条平均分摊 %.3f 毫秒/条" % (
        total_ms, total_ms / len(hist)))
    print()
    print("sqlite_master 目录（type | name）：")
    for typ, name in cur.execute(
            "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"):
        print("  %-6s | %s" % (typ, name))
    print()
    print("表结构速览（PRAGMA table_info）：")
    for t in ("留言", "助手历史"):
        cols = cur.execute("PRAGMA table_info(%s)" % t).fetchall()
        print("  %s：%s" % (t, " / ".join("%s %s" % (c[1], c[2]) for c in cols)))
    print()
    print("助手历史前 3 行：")
    for r in cur.execute(
            "SELECT 消息编号, 路由, 意图, 情感, 步骤数, 工具 FROM 助手历史 ORDER BY 消息编号 LIMIT 3"):
        print(" ", r)
    print()
    print("integrity_check =", cur.execute("PRAGMA integrity_check").fetchone()[0])
    conn.close()


if __name__ == "__main__":
    main()
