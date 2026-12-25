# -*- coding: utf-8 -*-
"""
day41_report.py —— 第 41 课·第 10 站：汇总实测报告 报告41.md

把前面各站写出的 JSON 证据拼成一份人能读的报告：
    清单 → 测试 → 演示 → 对账 → 闸门 → 手算 → 坑 → 产物清单

运行：python day41_report.py  →  写出 报告41.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "报告41.md")


def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")
    闸门 = 读("闸门41.json")
    手算 = 读("手算41.json")
    报错 = 读("报错41.json")
    作品 = 读("作品线41.json")
    pk = 清单["package"]
    st = 演示["stats"]

    行 = []
    行.append("# 第 41 课实测报告：阶段复盘与作品线\n")
    行.append("- 作品：%s（import `%s`）v%s ｜ Python %s ｜ 运行时依赖 %d 个" % (
        pk["name"], pk["import_name"], pk["version"], 清单["python"], len(pk["dependencies"])))
    行.append("- 环境：%s" % 清单["platform"])
    行.append("- 规模：%d 件作品、%d 个核心文件、%s 字节 ｜ %d 个测试文件、%d 条用例" % (
        len(清单["pieces"]), 清单["core_files"], format(清单["core_bytes"], ","),
        清单["test_file_count"], 清单["test_total"]))
    行.append("- 卡片：`作品线41.md`（%s 字符）｜ 生成时间：%s\n" % (
        format(作品["card_chars"], ","), 作品["generated_at"]))

    行.append("## 一、五道闸门\n")
    行.append("| 闸门 | 结果 | 检查项 |")
    行.append("|---|---|---|")
    for g in 闸门["gates"]:
        行.append("| %s %s | %s | %d / %d |" % (
            g["id"], g["name"], "PASS" if g["pass"] else "FAIL", g["passed"], g["total"]))
    行.append("\n闸门结论：%d / %d 道通过，all_pass=%s\n" % (
        闸门["passed"], 闸门["total"], 作品["all_pass"]))

    行.append("## 二、测试闸门（6 个文件 75 条用例）\n")
    行.append("| 测试文件 | 通过 | 失败 | 错误 | 跳过 |")
    行.append("|---|---|---|---|---|")
    for k in sorted(测试["per_module"]):
        v = 测试["per_module"][k]
        行.append("| %s.py | %d | %d | %d | %d |" % (k, v["ok"], v["fail"], v["error"], v["skipped"]))
    行.append("\n命令：`%s` ｜ `Ran %d tests in %.3fs` ｜ 结论 %s ｜ 退出码 %d ｜ 墙钟 %.3f 秒\n" % (
        测试["cmd"], 测试["ran"], 测试["elapsed_s"], 测试["status"],
        测试["returncode"], 测试["wall_s"]))

    行.append("## 三、演示请求（12 个 = 5 POST + 4 GET + 3 错误探针）\n")
    行.append("| 请求 | 结果 |")
    行.append("|---|---|")
    for a in 演示["asks"]:
        行.append("| POST /ask id=%s | %d ｜ %s / %s / %s ｜ %d 步 ｜ %s |" % (
            a["id"], a["status"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
            a["steps"], ",".join(a["tools"]) or "-"))
    行.append("| GET /history?limit=3 | total=%d ids=%s |" % (
        演示["history_limit3"]["total"], 演示["history_limit3"]["ids"]))
    行.append("| GET /history?route=feedback | total=%d |" % 演示["history_feedback_total"])
    行.append("| GET /history?q=退款 | total=%d ids=%s |" % (
        演示["history_refund"]["total"], 演示["history_refund"]["ids"]))
    行.append("| GET /stats | 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字 ｜ 历史 %d |" % (
        st["messages"]["total"], st["messages"]["replies"], st["messages"]["unreplied"],
        st["messages"]["refund_mentions"], st["messages"]["avg_chars"], st["history_total"]))
    for e in 演示["errors"]:
        行.append("| %s | %d ｜ %s |" % (e["case"], e["status"], e["code"]))
    行.append("\n请求账：发出 %d 个（2xx %d 个，4xx %d 个）｜ 演示库 %s ｜ %d 字节\n" % (
        演示["counts"]["sent"], 演示["counts"]["ok2xx"], 演示["counts"]["err4xx"],
        演示["db"], 演示["db_bytes"]))

    行.append("## 四、8 项对账（HTTP /stats vs 直接 SQL）\n")
    行.append("| 项目 | HTTP | SQL | 一致 |")
    行.append("|---|---|---|---|")
    for x in 演示["reconcile"]:
        行.append("| %s | %s | %s | %s |" % (x["item"], x["http"], x["sql"], x["same"]))
    行.append("\n对账结论：reconcile_all=%s\n" % 演示["reconcile_all"])

    行.append("## 五、手算 8 段\n")
    行.append("| # | 项目 | 算式 | 答案 |")
    行.append("|---|---|---|---|")
    for s in 手算["segments"]:
        行.append("| %d | %s | %s | %s |" % (s["no"], s["title"], s["calc"], s["answer"]))

    行.append("\n## 六、演示现场 13 个坑\n")
    行.append("| # | 坑 | 类型 | 现场 |")
    行.append("|---|---|---|---|")
    for e in 报错["errors"]:
        行.append("| %02d | %s | %s | %s |" % (e["no"], e["title"], e["kind"], e["got"]))

    行.append("\n## 七、产物清单（code/）\n")
    行.append("| 文件 | 说明 |")
    行.append("|---|---|")
    for f, 说明 in [
        ("day41_manifest.py / 清单41.json", "站 1：作品线清单与指纹"),
        ("day41_tests.py / 测试41.json", "站 2：自动化测试闸门"),
        ("day41_smoke.py / 演示41.json / 演示41.db", "站 3：起服务 + 12 请求 + 8 项对账"),
        ("day41_gates.py / 闸门41.json", "站 4：五道闸门验收"),
        ("day41_showcase.py / 作品线41.md / 作品线41.json", "站 5：总导演，一条命令生成作品卡"),
        ("day41_handcalc.py / 手算41.json", "站 6：8 段手算"),
        ("day41_errors.py / 报错41.json", "站 7：13 个坑真实复现"),
        ("day41_check.py", "站 8：自检"),
        ("day41_hw.py / _hw41_check.py / 作业结果41.json / 作业41.db", "站 9：今日作业与复核"),
        ("day41_report.py / 报告41.md", "站 10：本报告"),
    ]:
        行.append("| `%s` | %s |" % (f, 说明))

    行.append("\n## 八、一键复跑\n")
    行.append("```text")
    行.append("cd code")
    行.append("python day41_showcase.py     # 清单 → 测试 → 演示 → 闸门 → 手算 → 作品卡")
    行.append("python day41_errors.py       # 13 个坑")
    行.append("python day41_report.py       # 报告41.md")
    行.append("python day41_check.py        # 自检")
    行.append("python day41_hw.py && python _hw41_check.py   # 作业与复核")
    行.append("```")

    md = "\n".join(行) + "\n"
    open(OUT, "w", encoding="utf-8").write(md)
    print("=" * 78)
    print("第 41 课 · 站 10：汇总实测报告（day41_report.py）")
    print("=" * 78)
    print("报告：%s（%s 字符）" % (os.path.basename(OUT), format(len(md), ",")))
    print("包含：五道闸门 %d / %d ｜ 测试 %d 条 ｜ 演示请求 %d 个 ｜ 对账 %d 项 ｜ 手算 %d 段 ｜ 坑 %d 个" % (
        闸门["passed"], 闸门["total"], 测试["ran"], 演示["counts"]["sent"],
        len(演示["reconcile"]), len(手算["segments"]), 报错["count"]))


if __name__ == "__main__":
    main()
