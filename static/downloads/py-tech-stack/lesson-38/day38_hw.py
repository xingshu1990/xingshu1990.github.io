# -*- coding: utf-8 -*-
"""
day38_hw.py —— 第 38 课「今日作业」参考答案：自己建一张表，做 4 个查询，触发 2 个约束报错

作业要求（对应课文「今日作业」第 3 题）：
    1. 建库 作业38.db，建表 作业表38：
           学号 TEXT PRIMARY KEY ｜ 姓名 TEXT NOT NULL ｜ 分数 INTEGER NOT NULL CHECK (分数 BETWEEN 0 AND 100)
    2. 插入 5 行：S01 张三 88 / S02 李四 59 / S03 王五 72 / S04 赵六 45 / S05 孙七 95
    3. 查询：总人数、平均分、最高分、最低分、及格人数（>=60）、优秀人数（>=85）
    4. 故意插重复学号 S01 → 看 UNIQUE 报错；故意插分数 120 → 看 CHECK 报错
    5. 把结果写到 作业结果38.json，供 _hw38_check.py 复核

用法：
    python day38_hw.py
"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业38.db")
OUT = os.path.join(HERE, "作业结果38.json")

STUDENTS = [
    ("S01", "张三", 88),
    ("S02", "李四", 59),
    ("S03", "王五", 72),
    ("S04", "赵六", 45),
    ("S05", "孙七", 95),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE 作业表38 (
            学号 TEXT PRIMARY KEY,
            姓名 TEXT NOT NULL,
            分数 INTEGER NOT NULL CHECK (分数 BETWEEN 0 AND 100)
        )
    """)
    cur.executemany("INSERT INTO 作业表38 (学号, 姓名, 分数) VALUES (?, ?, ?)", STUDENTS)
    conn.commit()

    # 4 个查询
    total, avg_score, mx, mn = cur.execute(
        "SELECT COUNT(*), ROUND(AVG(分数), 2), MAX(分数), MIN(分数) FROM 作业表38").fetchone()
    passed = cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 60").fetchone()[0]
    excellent = cur.execute("SELECT COUNT(*) FROM 作业表38 WHERE 分数 >= 85").fetchone()[0]
    rows = cur.execute("SELECT 学号, 姓名, 分数 FROM 作业表38 ORDER BY 分数 DESC").fetchall()

    print("作业表38（按分数从高到低）：")
    for r in rows:
        print("  %s %s %d" % r)
    print("总人数 %d ｜ 平均分 %.2f ｜ 最高 %d ｜ 最低 %d ｜ 及格 %d ｜ 优秀 %d" % (
        total, avg_score, mx, mn, passed, excellent))

    # 故意触发 UNIQUE 约束
    err_unique = ""
    try:
        cur.execute("INSERT INTO 作业表38 VALUES ('S01', '重复的人', 77)")
    except sqlite3.IntegrityError as e:
        err_unique = "%s: %s" % (type(e).__name__, e)
        print("触发 UNIQUE：", err_unique)
    conn.rollback()

    # 故意触发 CHECK 约束
    err_check = ""
    try:
        cur.execute("INSERT INTO 作业表38 VALUES ('S06', '超分的人', 120)")
    except sqlite3.IntegrityError as e:
        err_check = "%s: %s" % (type(e).__name__, e)
        print("触发 CHECK：", err_check)
    conn.rollback()

    result = {
        "total": total,
        "avg": avg_score,
        "max": mx,
        "min": mn,
        "passed": passed,
        "excellent": excellent,
        "rows": [list(r) for r in rows],
        "err_unique": err_unique,
        "err_check": err_check,
        "final_count": cur.execute("SELECT COUNT(*) FROM 作业表38").fetchone()[0],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("已写出：%s" % OUT)
    conn.close()


if __name__ == "__main__":
    main()
