# -*- coding: utf-8 -*-
"""
day38_check.py —— 第 38 课·第 11 站：自检脚本（断言本课所有实测数字与数据库状态）

跑法：
    python day38_check.py
通过时最后一行输出：自检结果：N / N 项通过

说明：断言只查「结构 + 确定值」（行数、字数、约束名、执行计划关键词），不写死耗时（耗时每次跑都不同）。
"""
import json
import math
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def db(name):
    return sqlite3.connect(os.path.join(HERE, name))


results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


def main():
    # ================= A. 环境与建表 =================
    c = db("教学库38.db")
    check("A1 sqlite3.sqlite_version 以 3. 开头", sqlite3.sqlite_version.startswith("3."))
    check("A2 教学库38.db 存在且非空", os.path.getsize(os.path.join(HERE, "教学库38.db")) > 0)
    check("A3 学生表共 4 行", c.execute("SELECT COUNT(*) FROM 学生").fetchone()[0] == 4)
    check("A4 S004 的城市用了默认值「未知」",
          c.execute("SELECT 城市 FROM 学生 WHERE 学号='S004'").fetchone()[0] == "未知")
    info = c.execute("PRAGMA table_info(学生)").fetchall()
    check("A5 学生表 4 列", len(info) == 4)
    check("A6 学号是主键（pk=1）", [r for r in info if r[1] == "学号"][0][5] == 1)
    check("A7 姓名 NOT NULL（notnull=1）", [r for r in info if r[1] == "姓名"][0][3] == 1)
    check("A8 杭州学生 2 人", c.execute("SELECT COUNT(*) FROM 学生 WHERE 城市='杭州'").fetchone()[0] == 2)
    c.close()

    # ================= B. CRUD =================
    c = db("小店38.db")
    check("B1 订单表剩 6 行（插 7 行删 1 行）", c.execute("SELECT COUNT(*) FROM 订单").fetchone()[0] == 6)
    check("B2 金额合计 423.20（原 443.10 删掉 19.9 那单）",
          abs(c.execute("SELECT SUM(金额) FROM 订单").fetchone()[0] - 423.20) < 1e-6)
    check("B3 已发货 4 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='已发货'").fetchone()[0] == 4)
    check("B4 待付款 2 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='待付款'").fetchone()[0] == 2)
    check("B5 已取消 0 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 状态='已取消'").fetchone()[0] == 0)
    check("B6 李四 2 单",
          c.execute("SELECT COUNT(*) FROM 订单 WHERE 客户='李四'").fetchone()[0] == 2)
    check("B7 单号 2 的客户是李四、金额 128.0",
          c.execute("SELECT 客户, 金额 FROM 订单 WHERE 单号=2").fetchone() == ("李四", 128.0))
    check("B8 参数化查询挡住注入（返回 0 行）",
          len(c.execute("SELECT * FROM 订单 WHERE 客户 = ?", ("张三' OR '1'='1",)).fetchall()) == 0)
    check("B9 金额最高的单是 128.0",
          c.execute("SELECT MAX(金额) FROM 订单").fetchone()[0] == 128.0)
    c.close()

    # ================= C. 聚合 =================
    c = db("留言统计38.db")
    check("C1 留言表 40 行", c.execute("SELECT COUNT(*) FROM 留言").fetchone()[0] == 40)
    check("C2 好评 20 条", c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='好评'").fetchone()[0] == 20)
    check("C3 差评 20 条", c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评'").fetchone()[0] == 20)
    g = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言 WHERE 标签='好评'").fetchone()
    check("C4 好评总字数 315", g[0] == 315)
    check("C5 好评平均 15.75", abs(g[1] - 15.75) < 1e-9)
    b = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言 WHERE 标签='差评'").fetchone()
    check("C6 差评总字数 381", b[0] == 381)
    check("C7 差评平均 19.05", abs(b[1] - 19.05) < 1e-9)
    a = c.execute("SELECT SUM(LENGTH(留言)), AVG(LENGTH(留言)) FROM 留言").fetchone()
    check("C8 全部 696 字、平均 17.40", a[0] == 696 and abs(a[1] - 17.4) < 1e-9)
    ids = [r[0] for r in c.execute("SELECT 编号 FROM 留言 WHERE 留言 LIKE '%退款%' ORDER BY 编号")]
    check("C9 提到退款 8 条", len(ids) == 8)
    check("C10 退款编号正确（002/004/006/008/011/029/037/040）",
          ids == ["002", "004", "006", "008", "011", "029", "037", "040"])
    check("C11 提到退款的好评 0 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='好评' AND 留言 LIKE '%退款%'").fetchone()[0] == 0)
    check("C12 提到退款的差评 8 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 标签='差评' AND 留言 LIKE '%退款%'").fetchone()[0] == 8)
    check("C13 团长命中 7 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%团长%'").fetchone()[0] == 7)
    check("C14 包装 6 条、配送 6 条",
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%包装%'").fetchone()[0] == 6 and
          c.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%配送%'").fetchone()[0] == 6)
    check("C15 最长的差评是 001（31 字）",
          c.execute("SELECT 编号 FROM 留言 WHERE 标签='差评' ORDER BY LENGTH(留言) DESC, 编号 LIMIT 1").fetchone()[0] == "001")
    c.close()

    # ================= D. JOIN =================
    c = db("留言关系38.db")
    check("D1 回复表 10 行", c.execute("SELECT COUNT(*) FROM 回复").fetchone()[0] == 10)
    check("D2 INNER JOIN 留言×回复 = 10 行",
          c.execute("SELECT COUNT(*) FROM 留言 INNER JOIN 回复 ON 留言.编号=回复.留言编号").fetchone()[0] == 10)
    check("D3 LEFT JOIN 留言×回复 = 40 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号").fetchone()[0] == 40)
    check("D4 没回复的 30 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 回复.回复编号 IS NULL").fetchone()[0] == 30)
    check("D5 好评：已回复 5 / 未回复 15",
          c.execute("SELECT COUNT(回复.回复编号), SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='好评'").fetchone() == (5, 15))
    check("D6 差评：已回复 5 / 未回复 15",
          c.execute("SELECT COUNT(回复.回复编号), SUM(CASE WHEN 回复.回复编号 IS NULL THEN 1 ELSE 0 END) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='差评'").fetchone() == (5, 15))
    check("D7 未回复的差评 15 条",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 留言.标签='差评' AND 回复.回复编号 IS NULL").fetchone()[0] == 15)
    check("D8 团长回复 6 条、客服 4 条",
          dict(c.execute("SELECT 回复人, COUNT(*) FROM 回复 GROUP BY 回复人").fetchall()) == {"团长": 6, "客服": 4})
    check("D9 ON 里加条件保留 40 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 AND 回复.回复人='团长'").fetchone()[0] == 40)
    check("D10 WHERE 里加条件退化成 6 行",
          c.execute("SELECT COUNT(*) FROM 留言 LEFT JOIN 回复 ON 留言.编号=回复.留言编号 WHERE 回复.回复人='团长'").fetchone()[0] == 6)
    check("D11 标签说明 2 行",
          c.execute("SELECT COUNT(*) FROM 标签说明").fetchone()[0] == 2)
    check("D12 差评处理时限 2 天",
          c.execute("SELECT 处理时限天 FROM 标签说明 WHERE 标签='差评'").fetchone()[0] == 2)
    c.close()

    # ================= E. 事务 =================
    c = db("银行38.db")
    bal = dict(c.execute("SELECT 账号, 余额 FROM 账户").fetchall())
    check("E1 最终 A=600、B=400", bal == {"A": 600, "B": 400})
    check("E2 总额守恒 1000", sum(bal.values()) == 1000)
    check("E3 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    ok_check = False
    try:
        c.execute("INSERT INTO 账户 VALUES ('C', '测试', -1)")
    except sqlite3.IntegrityError as e:
        ok_check = "CHECK constraint failed" in str(e)
    check("E4 CHECK(余额>=0) 仍然生效", ok_check)
    c.rollback()
    c.close()
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE t (x INTEGER)")
    c.executemany("INSERT INTO t VALUES (?)", [(1,), (1,), (2,), (None,), (3,)])
    r = c.execute("SELECT COUNT(*), COUNT(x), COUNT(DISTINCT x), AVG(x) FROM t").fetchone()
    check("E5 COUNT(*)=5 / COUNT(x)=4 / DISTINCT=3 / AVG=1.75",
          r == (5, 4, 3, 1.75))
    c.close()
    c = sqlite3.connect(":memory:")
    check("E6 SQL 整数除法 7/20 = 0", c.execute("SELECT 7/20").fetchone()[0] == 0)
    check("E7 SQL 小数除法 7*100.0/20 = 35.0", c.execute("SELECT 7*100.0/20").fetchone()[0] == 35.0)
    c.close()

    # ================= F. 索引 =================
    c = db("索引38.db")
    check("F1 大表 100000 行", c.execute("SELECT COUNT(*) FROM 大表").fetchone()[0] == 100000)
    check("F2 大表2 100000 行", c.execute("SELECT COUNT(*) FROM 大表2").fetchone()[0] == 100000)
    idx = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")]
    check("F3 索引 idx_手机号 存在", "idx_手机号" in idx)
    check("F4 索引 idx2_手机号 已删除", "idx2_手机号" not in idx)
    plan = " ".join(r[3] for r in c.execute(
        "EXPLAIN QUERY PLAN SELECT 编号 FROM 大表 WHERE 手机号 = ?", ("13800001234",)))
    check("F5 执行计划走索引（SEARCH ... USING COVERING INDEX idx_手机号）",
          "SEARCH" in plan and "INDEX" in plan and "idx_手机号" in plan and "COVERING" in plan)
    check("F6 按手机号查到 1234 号",
          c.execute("SELECT 编号, 城市, 金额 FROM 大表 WHERE 手机号='13800001234'").fetchone() == (1234, "广州", 168))
    check("F7 号段范围命中 1000 行",
          c.execute("SELECT COUNT(*) FROM 大表 WHERE 手机号 >= '13800001000' AND 手机号 < '13800002000'").fetchone()[0] == 1000)
    check("F8 索引库 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    check("F9 索引库文件大于 3 MB", os.path.getsize(os.path.join(HERE, "索引38.db")) > 3 * 1024 * 1024)
    c.close()

    # ================= G. 综合实战 =================
    c = db("留言库38.db")
    check("G1 留言库38.db 40 行", c.execute("SELECT COUNT(*) FROM 留言").fetchone()[0] == 40)
    check("G2 留言库 integrity_check = ok", c.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    try:
        c.execute("INSERT INTO 留言 VALUES ('099', '测试', '中评')")
        check("G3 标签 CHECK 约束存在（插「中评」失败）", False)
    except sqlite3.IntegrityError as e:
        check("G3 标签 CHECK 约束存在（插「中评」失败）", "CHECK constraint failed" in str(e))
    c.rollback()
    check("G4 索引 idx_留言_标签 存在",
          c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='idx_留言_标签'").fetchone()[0] == 1)
    c.close()

    with open(os.path.join(HERE, "数据库数据38.json"), encoding="utf-8") as f:
        data = json.load(f)
    check("G5 JSON rows=40", data["rows"] == 40)
    check("G6 JSON 标签 20/20", data["label_counts"] == {"好评": 20, "差评": 20})
    check("G7 JSON 好评 315 字 / 差评 381 字",
          data["len_by_label"]["好评"]["sum"] == 315 and data["len_by_label"]["差评"]["sum"] == 381)
    check("G8 JSON 全部平均 17.4", abs(data["len_all"]["avg"] - 17.4) < 1e-9)
    check("G9 JSON 退款 8 条且全是差评",
          data["refund"]["total"] == 8 and data["refund"]["by_label"]["好评"]["hit"] == 0 and data["refund"]["by_label"]["差评"]["hit"] == 8)
    check("G10 JSON 关键词矩阵 团长 5/2/7",
          data["keyword_matrix"]["团长"] == {"好评": 5, "差评": 2, "合计": 7})
    check("G11 JSON 关键词矩阵 自提点 1/3/4",
          data["keyword_matrix"]["自提点"] == {"好评": 1, "差评": 3, "合计": 4})
    check("G12 JSON Top3 差评 001/009/006",
          [x["id"] for x in data["top3_bad"]] == ["001", "009", "006"])
    check("G13 JSON 差评长留言 7 条、退款 4 条（57.1%）",
          data["bad_long_short"]["长留言(>=20字)"] == {"n": 7, "refund": 4, "rate": 57.1})
    check("G14 JSON 差评短留言 13 条、退款 4 条（30.8%）",
          data["bad_long_short"]["短留言(<20字)"] == {"n": 13, "refund": 4, "rate": 30.8})
    check("G15 JSON 一致性校验通过", data["consistency_all_same"] is True)

    # ================= H. 报告与手算 =================
    rp = os.path.join(HERE, "数据库报告38.md")
    txt = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    check("H1 数据库报告38.md 存在且 > 1000 字节", len(txt.encode("utf-8")) > 1000)
    check("H2 报告含标题「第 38 课实测报告」", "第 38 课实测报告" in txt)
    check("H3 报告含「提到退款」编号列表", "002、004、006、008、011、029、037、040" in txt)
    check("H4 log2(100000) 向上取整 = 17", math.ceil(math.log2(100000)) == 17)
    check("H5 8/20 = 40%", abs(8 / 20 * 100 - 40.0) < 1e-9)
    check("H6 2^17 = 131072 ≥ 100000 > 2^16 = 65536", 2 ** 16 < 100000 <= 2 ** 17)
    check("H7 数据 JSON 可被 json.load 解析", isinstance(data, dict))
    check("H8 报告里差评平均 19.05 比好评 15.75 长 3.30 字",
          "19.05" in txt and "15.75" in txt)

    # ================= 汇总 =================
    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print()
    print("=" * 64)
    print("自检结果：%d / %d 项通过" % (passed, total))
    if passed != total:
        print("未通过项：")
        for name, ok in results:
            if not ok:
                print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    main()
