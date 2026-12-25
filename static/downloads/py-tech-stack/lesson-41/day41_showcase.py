# -*- coding: utf-8 -*-
"""
day41_showcase.py —— 第 41 课·第 5 站：作品线总导演（一条命令从零到作品卡）

要解决的问题：
    作品线要能「一条命令演示」。本脚本按顺序把前 4 站 + 手算跑一遍，
    每一步看退出码（不信口头），最后把 5 份 JSON 证据合成一张作品卡：
        作品线41.md   ← 给人看的（30 秒演示路线、五道闸门、证据数字）
        作品线41.json ← 给程序看的（各步骤耗时、退出码、闸门结论）

运行：python day41_showcase.py  →  写出 作品线41.md 与 作品线41.json
"""
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "作品线41.md")
OUT = os.path.join(HERE, "作品线41.json")

步骤 = [                                  # 顺序就是依赖顺序：后一步读前一步的 JSON
    ("清单", "day41_manifest.py"),
    ("测试", "day41_tests.py"),
    ("演示", "day41_smoke.py"),
    ("闸门", "day41_gates.py"),
    ("手算", "day41_handcalc.py"),
]


def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def main():
    print("=" * 78)
    print("第 41 课 · 站 5：作品线总导演（day41_showcase.py）")
    print("=" * 78)
    runs = []
    all_ok = True
    for i, (名, 脚本) in enumerate(步骤, 1):
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, 脚本], cwd=HERE, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=600)
        秒 = round(time.perf_counter() - t0, 3)
        ok = (r.returncode == 0)
        runs.append({"step": 名, "script": 脚本, "returncode": r.returncode,
                     "wall_s": 秒, "ok": ok})
        print("[%d/%d] %-18s ... %s  %.3f 秒" % (i, len(步骤), 脚本, "OK" if ok else "FAIL", 秒))
        if not ok:
            all_ok = False
            print("      !! 退出码 %d，后续步骤停止。末尾输出：" % r.returncode)
            for 行 in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-8:]:
                print("      " + 行)
            break

    if all_ok:
        清单 = 读("清单41.json")
        测试 = 读("测试41.json")
        演示 = 读("演示41.json")
        闸门 = 读("闸门41.json")
        手算 = 读("手算41.json")
        pk = 清单["package"]
        st = 演示["stats"]
        现在 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        门行 = "\n".join(
            "| %s %s | %s | %d / %d |" % (
                g["id"], g["name"], "PASS" if g["pass"] else "FAIL", g["passed"], g["total"])
            for g in 闸门["gates"])
        耗时行 = "\n".join(
            "| %d | %s | `%s` | %.3f 秒 | %s |" % (
                i, r["step"], r["script"], r["wall_s"], "OK" if r["ok"] else "FAIL")
            for i, r in enumerate(runs, 1))
        手算行 = "\n".join("| %d | %s | %s |" % (s["no"], s["title"], s["answer"])
                           for s in 手算["segments"])
        件行 = "\n".join("| %s | %s | %d | %s | `%s` |" % (
            p["no"], p["name"], p["file_count"], format(p["bytes"], ","),
            p["files"][0]["sha12"]) for p in 清单["pieces"])

        md = """# 社区团购小助手 · 作品线卡片（第 41 课）

> 一句话：一句中文进去 → 前台分流三条专线（办事 / 反馈 / 反问闲聊）→ 结果写进 SQLite → 三个 HTTP 窗口对外服务。

- 作品名：%s（import `%s`）
- 版本：%s ｜ 要求 Python %s ｜ 运行时第三方依赖 %d 个
- 运行环境：Python %s ｜ %s
- 作品线规模：%d 件作品、%d 个核心文件、%s 字节（%.1f KB）｜ %d 个测试文件、%d 条用例
- 卡片生成时间：%s

## 30 秒演示路线

1. 跑测试：`python day41_tests.py` → `Ran %d tests in %.3fs` ｜ 结论 %s
2. 起服务：`python day40_api.py --port 8765`（或 `python day41_smoke.py` 自动起停）
3. 递纸条：`POST /ask` `{"text": "番茄还有货吗？", "id": "S001"}` → 200 ｜ task / stock_check / 1 步 / 查库存
4. 翻记录：`GET /history?limit=3` → total=%d ｜ 最新三条 %s
5. 看体检：`GET /stats` → 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字 ｜ 历史 %d

## 五道闸门（%d / %d 通过）

| 闸门 | 结果 | 检查项 |
|---|---|---|
%s

## 证据数字

| 项 | 数值 | 出处 |
|---|---|---|
| 测试用例 | %d 条全过（失败 %d、错误 %d） | `测试41.json` |
| 演示请求 | %d 个 = 2xx %d 个 + 4xx %d 个 | `演示41.json` |
| /ask 五条 | 路由 %s | `演示41.json` |
| /history | limit=3 → total=%d；feedback → %d；q=退款 → %s | `演示41.json` |
| /stats | 留言 %d / 历史 %d / 工具合计 %d / 服务 requests=%d | `演示41.json` |
| 对账 | %d / %d 项一致（reconcile_all=%s） | `演示41.json` |
| 演示库 | %s ｜ %d 字节（%d 页 × 4096） | `演示41.json` |

## 手算 8 段

| # | 项目 | 答案 |
|---|---|---|
%s

## 本次实测耗时

| # | 步骤 | 脚本 | 耗时 | 结果 |
|---|---|---|---|---|
%s

## 作品件点名册

| 编号 | 作品件 | 文件数 | 字节数 | 主文件指纹 |
|---|---|---|---|---|
%s

## 一键复跑

```text
cd code
python day41_showcase.py
```

## 文件清单

| 文件 | 作用 |
|---|---|
| `day41_manifest.py` | 站 1：作品线清单与指纹 → `清单41.json` |
| `day41_tests.py` | 站 2：自动化测试闸门 → `测试41.json` |
| `day41_smoke.py` | 站 3：起服务 + 12 请求 + 8 项对账 → `演示41.json`、`演示41.db` |
| `day41_gates.py` | 站 4：五道闸门验收 → `闸门41.json` |
| `day41_showcase.py` | 站 5：总导演，一条命令生成作品卡 → `作品线41.md`、`作品线41.json` |
| `day41_handcalc.py` | 站 6：8 段手算 → `手算41.json` |
| `day41_errors.py` | 站 7：13 个坑真实复现 → `报错41.json` |
| `day41_check.py` | 站 8：自检（69 条断言） |
| `day41_hw.py` / `_hw41_check.py` | 站 9：今日作业与复核 → `作业结果41.json`、`作业41.db` |
| `day41_report.py` | 站 10：汇总实测报告 → `报告41.md` |
""" % (
            pk["name"], pk["import_name"], pk["version"], pk["requires_python"],
            len(pk["dependencies"]), 清单["python"], 清单["platform"],
            len(清单["pieces"]), 清单["core_files"], format(清单["core_bytes"], ","),
            清单["core_bytes"] / 1024, 清单["test_file_count"], 清单["test_total"], 现在,
            测试["ran"], 测试["elapsed_s"], 测试["status"],
            演示["history_limit3"]["total"], " ".join(演示["history_limit3"]["ids"]),
            st["messages"]["total"], st["messages"]["replies"], st["messages"]["unreplied"],
            st["messages"]["refund_mentions"], st["messages"]["avg_chars"], st["history_total"],
            闸门["passed"], 闸门["total"], 门行,
            测试["ran"], 测试["fail"], 测试["error"],
            演示["counts"]["sent"], 演示["counts"]["ok2xx"], 演示["counts"]["err4xx"],
            " ".join(a["route"] for a in 演示["asks"]),
            演示["history_limit3"]["total"], 演示["history_feedback_total"],
            ",".join(演示["history_refund"]["ids"]),
            st["messages"]["total"], st["history_total"], st["tools_total"],
            st["service"]["requests"],
            sum(1 for x in 演示["reconcile"] if x["same"]), len(演示["reconcile"]),
            演示["reconcile_all"],
            演示["db"], 演示["db_bytes"], 演示["db_bytes"] // 4096,
            手算行, 耗时行, 件行,
        )
        open(MD, "w", encoding="utf-8").write(md)

        data = {"generated_at": 现在, "steps": runs, "all_steps_ok": all_ok,
                "gates_passed": 闸门["passed"], "gates_total": 闸门["total"],
                "all_pass": bool(all_ok and 闸门["all_pass"]),
                "card": "作品线41.md", "card_chars": len(md)}
        json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print()
        print("作品线卡片：%s（%s 字符）" % (os.path.basename(MD), format(len(md), ",")))
        print("闸门结论：%d / %d 道通过 → %s" % (
            闸门["passed"], 闸门["total"], "作品线可交付" if data["all_pass"] else "未通过"))
        print("已写出：%s" % os.path.basename(OUT))
    else:
        json.dump({"steps": runs, "all_steps_ok": False, "all_pass": False},
                  open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("流程中断：有步骤退出码非 0，未生成作品卡")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
