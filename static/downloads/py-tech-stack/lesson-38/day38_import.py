# -*- coding: utf-8 -*-
"""
day38_import.py —— 第 38 课·第 8 站（综合实战）：把 40 条标注留言存进 SQLite，用 SQL 做分组统计

数据来源：code/标注留言.csv（第 18 课语料，40 条，好评 20 / 差评 20）
产出：
    code/留言库38.db       SQLite 数据库文件
    code/数据库报告38.md    实测报告（表格 + 结论）
    code/数据库数据38.json  全部关键数字（供自检与复盘）

用法：
    python day38_import.py
"""
import csv
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
DB = os.path.join(HERE, "留言库38.db")
REPORT = os.path.join(HERE, "数据库报告38.md")
DATA_JSON = os.path.join(HERE, "数据库数据38.json")

KEYWORDS = ["团长", "苹果", "配送", "包装", "自提点", "新鲜", "价格", "缺货"]


def load_csv():
    rows = []
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["编号"], r["留言"], r["标签"]))
    return rows


def main():
    rows = load_csv()
    if os.path.exists(DB):
        os.remove(DB)

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 留言 (
            编号 TEXT PRIMARY KEY,                          -- 001..040，主键唯一
            留言 TEXT NOT NULL,                             -- 正文
            标签 TEXT NOT NULL CHECK (标签 IN ('好评','差评'))  -- 只许两种标签
        )
    """)
    cur.executemany("INSERT INTO 留言 (编号, 留言, 标签) VALUES (?, ?, ?)", rows)
    conn.commit()
    cur.execute("CREATE INDEX idx_留言_标签 ON 留言 (标签)")
    conn.commit()

    integrity = cur.execute("PRAGMA integrity_check").fetchone()[0]
    total = cur.execute("SELECT COUNT(*) FROM 留言").fetchone()[0]
    size_kb = os.path.getsize(DB) / 1024
    print("=" * 64)
    print("一、导入：CSV 40 行 → SQLite 表「留言」")
    print("=" * 64)
    print("导入 %d 行 ｜ 库文件 %.1f KB ｜ integrity_check = %s" % (total, size_kb, integrity))
    print("表结构：")
    for r in cur.execute("PRAGMA table_info(留言)").fetchall():
        print("  %s %s notnull=%d pk=%d" % (r[1], r[2], r[3], r[5]))
    print("索引：", [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")])

    data = {"rows": total, "db_kb": round(size_kb, 1), "integrity": integrity}

    # ---------- 查询 1：标签分布 ----------
    print()
    print("=" * 64)
    print("二、查询 1：标签分布（GROUP BY + 占比）")
    print("=" * 64)
    q1 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM 留言), 1) AS 占比
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    for 标签, 条数, 占比 in q1:
        print("  %s：%d 条（%.1f%%）" % (标签, 条数, 占比))
    data["label_counts"] = {r[0]: r[1] for r in q1}

    # ---------- 查询 2：字数统计 ----------
    print()
    print("=" * 64)
    print("三、查询 2：字数统计（AVG / SUM / MIN / MAX + LENGTH）")
    print("=" * 64)
    q2 = cur.execute("""
        SELECT 标签, COUNT(*) AS 条数, SUM(LENGTH(留言)) AS 总字数,
               ROUND(AVG(LENGTH(留言)), 2) AS 平均字数,
               MIN(LENGTH(留言)) AS 最短, MAX(LENGTH(留言)) AS 最长
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    print("标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长")
    for r in q2:
        print("  %s | %d | %d | %.2f | %d | %d" % r)
    all_stat = cur.execute(
        "SELECT COUNT(*), SUM(LENGTH(留言)), ROUND(AVG(LENGTH(留言)), 2), MIN(LENGTH(留言)), MAX(LENGTH(留言)) FROM 留言"
    ).fetchone()
    print("  全部 | %d | %d | %.2f | %d | %d" % all_stat)
    data["len_by_label"] = {r[0]: {"n": r[1], "sum": r[2], "avg": r[3], "min": r[4], "max": r[5]}
                            for r in q2}
    data["len_all"] = {"n": all_stat[0], "sum": all_stat[1], "avg": all_stat[2],
                       "min": all_stat[3], "max": all_stat[4]}

    # ---------- 查询 3：提到「退款」 ----------
    print()
    print("=" * 64)
    print("四、查询 3：提到「退款」的留言（WHERE + LIKE + 交叉统计）")
    print("=" * 64)
    q3 = cur.execute("""
        SELECT 标签,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到,
               COUNT(*) AS 合计
        FROM 留言 GROUP BY 标签 ORDER BY 标签
    """).fetchall()
    for 标签, 提, 合 in q3:
        print("  %s：提到退款 %d / %d 条（%.1f%%）" % (标签, 提, 合, 提 / 合 * 100))
    refund_ids = [r[0] for r in cur.execute(
        "SELECT 编号 FROM 留言 WHERE 留言 LIKE '%退款%' ORDER BY 编号")]
    print("  编号：%s" % "、".join(refund_ids))
    data["refund"] = {"by_label": {r[0]: {"hit": r[1], "total": r[2]} for r in q3},
                      "ids": refund_ids, "total": len(refund_ids)}

    # ---------- 查询 4：关键词 × 标签 命中矩阵 ----------
    print()
    print("=" * 64)
    print("五、查询 4：8 个关键词 × 标签 命中矩阵（SUM(CASE WHEN ...) 交叉表）")
    print("=" * 64)
    cols = ",\n               ".join(
        "SUM(CASE WHEN 标签 = '好评' AND 留言 LIKE '%%%s%%' THEN 1 ELSE 0 END) AS \"好评_%s\",\n"
        "               SUM(CASE WHEN 标签 = '差评' AND 留言 LIKE '%%%s%%' THEN 1 ELSE 0 END) AS \"差评_%s\""
        % (k, k, k, k) for k in KEYWORDS)
    matrix_rows = cur.execute("SELECT " + cols + " FROM 留言").fetchone()
    matrix = {}
    print("关键词 | 好评提及 | 差评提及 | 合计 | 差评占比")
    for i, k in enumerate(KEYWORDS):
        good_hit = matrix_rows[i * 2]
        bad_hit = matrix_rows[i * 2 + 1]
        tot = good_hit + bad_hit
        matrix[k] = {"好评": good_hit, "差评": bad_hit, "合计": tot}
        print("  %s | %d | %d | %d | %.1f%%" % (k, good_hit, bad_hit, tot, bad_hit / tot * 100))
    data["keyword_matrix"] = matrix

    # ---------- 查询 5：最长的 3 条差评 ----------
    print()
    print("=" * 64)
    print("六、查询 5：最长的 3 条差评（ORDER BY + LIMIT）")
    print("=" * 64)
    q5 = cur.execute("""
        SELECT 编号, LENGTH(留言), 留言 FROM 留言
        WHERE 标签 = '差评' ORDER BY LENGTH(留言) DESC, 编号 LIMIT 3
    """).fetchall()
    for 编号, 字数, 留言 in q5:
        print("  %s ｜ %d 字 ｜ %s" % (编号, 字数, 留言))
    data["top3_bad"] = [{"id": r[0], "len": r[1], "text": r[2]} for r in q5]

    # ---------- 查询 6：差评里的长留言（>=20 字）是否更爱提退款 ----------
    print()
    print("=" * 64)
    print("七、查询 6：差评里「长留言（>=20 字）」vs「短留言」的退款提及率")
    print("=" * 64)
    q6 = cur.execute("""
        SELECT CASE WHEN LENGTH(留言) >= 20 THEN '长留言(>=20字)' ELSE '短留言(<20字)' END AS 分组,
               COUNT(*) AS 条数,
               SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) AS 提到退款,
               ROUND(SUM(CASE WHEN 留言 LIKE '%退款%' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS 提及率
        FROM 留言 WHERE 标签 = '差评'
        GROUP BY 分组 ORDER BY 分组
    """).fetchall()
    for 分组, 条数, 提, 率 in q6:
        print("  %s：%d 条，提到退款 %d 条（%.1f%%）" % (分组, 条数, 提, 率))
    data["bad_long_short"] = {r[0]: {"n": r[1], "refund": r[2], "rate": r[3]} for r in q6}

    # ---------- 一致性：SQL 结果 vs 第 1 站 CSV 纯 Python 结果 ----------
    print()
    print("=" * 64)
    print("八、一致性校验：SQL 结果 == 第 1 站 CSV 纯 Python 结果")
    print("=" * 64)
    py_good = sum(1 for r in rows if r[2] == "好评")
    py_bad = sum(1 for r in rows if r[2] == "差评")
    py_refund = sum(1 for r in rows if "退款" in r[1])
    py_bad_len = sum(len(r[1]) for r in rows if r[2] == "差评")
    py_good_len = sum(len(r[1]) for r in rows if r[2] == "好评")
    checks = [
        ("好评条数", py_good, data["label_counts"]["好评"]),
        ("差评条数", py_bad, data["label_counts"]["差评"]),
        ("提到退款条数", py_refund, data["refund"]["total"]),
        ("好评总字数", py_good_len, data["len_by_label"]["好评"]["sum"]),
        ("差评总字数", py_bad_len, data["len_by_label"]["差评"]["sum"]),
        ("全部总字数", sum(len(r[1]) for r in rows), data["len_all"]["sum"]),
    ]
    all_same = True
    for name, a, b in checks:
        same = (a == b)
        all_same = all_same and same
        print("  %s：Python %d ｜ SQL %d ｜ %s" % (name, a, b, "一致" if same else "不一致！"))
    print("全部一致？", all_same)
    data["consistency_all_same"] = all_same

    conn.close()

    # ---------- 写 JSON ----------
    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------- 写 Markdown 报告 ----------
    md = []
    md.append("# 第 38 课实测报告：把 40 条标注留言存进 SQLite\n")
    md.append("- 数据源：`code/标注留言.csv`（40 条，好评 20 / 差评 20）")
    md.append("- 数据库：`code/留言库38.db`（%.1f KB，integrity_check = %s）" % (size_kb, integrity))
    md.append("- 运行：`python day38_import.py`（本机 Python %s / SQLite %s）\n" % (
        ".".join(str(x) for x in __import__("sys").version_info[:3]), sqlite3.sqlite_version))
    md.append("## 一、标签分布\n")
    md.append("| 标签 | 条数 | 占比 |")
    md.append("|---|---|---|")
    for 标签, 条数, 占比 in q1:
        md.append("| %s | %d | %.1f%% |" % (标签, 条数, 占比))
    md.append("\n## 二、字数统计\n")
    md.append("| 标签 | 条数 | 总字数 | 平均字数 | 最短 | 最长 |")
    md.append("|---|---|---|---|---|---|")
    for r in q2:
        md.append("| %s | %d | %d | %.2f | %d | %d |" % r)
    md.append("| 全部 | %d | %d | %.2f | %d | %d |" % all_stat)
    md.append("\n## 三、提到「退款」的留言\n")
    md.append("- 共 **%d** 条，编号：%s" % (len(refund_ids), "、".join(refund_ids)))
    for 标签, 提, 合 in q3:
        md.append("- %s：%d / %d 条（%.1f%%）" % (标签, 提, 合, 提 / 合 * 100))
    md.append("\n## 四、关键词 × 标签 命中矩阵\n")
    md.append("| 关键词 | 好评提及 | 差评提及 | 合计 | 差评占比 |")
    md.append("|---|---|---|---|---|")
    for k in KEYWORDS:
        m = matrix[k]
        md.append("| %s | %d | %d | %d | %.1f%% |" % (
            k, m["好评"], m["差评"], m["合计"], m["差评"] / m["合计"] * 100))
    md.append("\n## 五、最长的 3 条差评\n")
    md.append("| 编号 | 字数 | 留言 |")
    md.append("|---|---|---|")
    for r in q5:
        md.append("| %s | %d | %s |" % r)
    md.append("\n## 六、差评长留言 vs 短留言\n")
    md.append("| 分组 | 条数 | 提到退款 | 提及率 |")
    md.append("|---|---|---|---|")
    for 分组, 条数, 提, 率 in q6:
        md.append("| %s | %d | %d | %.1f%% |" % (分组, 条数, 提, 率))
    md.append("\n## 七、结论\n")
    md.append("1. SQL 的 `GROUP BY` / `COUNT` / `AVG` / `CASE WHEN` 与第 1 站 Python 循环结果逐项一致（%s）。" % all_same)
    md.append("2. 「提到退款」%d 条全部是差评（第 18 课列联表的数据库版本）。" % len(refund_ids))
    md.append("3. 差评平均 %.2f 字，比好评 %.2f 字长 %.2f 字——抱怨的人写得更多。" % (
        data["len_by_label"]["差评"]["avg"], data["len_by_label"]["好评"]["avg"],
        data["len_by_label"]["差评"]["avg"] - data["len_by_label"]["好评"]["avg"]))
    md.append("4. 同样 4 个问题：CSV 方案写了 4 段循环，SQL 方案写了 4 句查询，且换新问题只需改 SQL 不用改程序结构。\n")
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md))

    print()
    print("已写出：%s" % REPORT)
    print("已写出：%s" % DATA_JSON)


if __name__ == "__main__":
    main()
