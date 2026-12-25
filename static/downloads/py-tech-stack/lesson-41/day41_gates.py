# -*- coding: utf-8 -*-
"""
day41_gates.py —— 第 41 课·第 4 站：五道闸门验收

要解决的问题：
    「我觉得能跑」不算数。把作品线的验收标准写成 5 道闸门，每道闸门下面挂若干条
    可判定的检查（True/False），全过才算作品线交付；有一票否决，退出码 1。

五道闸门：
    G1 环境闸门：Python ≥ 3.11、版本号 2.2.0、pyproject 与包版本一致、零依赖、点名册不缺件
    G2 测试闸门：75 条用例全过、0 失败 0 错误、退出码 0（读 测试41.json）
    G3 接口闸门：5 条 /ask 路由对、/history 与 /stats 数字对、3 条错误探针状态码对（读 演示41.json）
    G4 对账闸门：HTTP 返回的 8 个数字与直接查库一致（读 演示41.json）
    G5 产物闸门：关键产物文件都在磁盘上（清单/测试/演示/报告/库/配置）

运行：python day41_gates.py  →  写出 闸门41.json（全过退出码 0，否则 1）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "闸门41.json")

产物清单 = [                              # G5 要逐个确认存在的文件（相对 code/）
    "清单41.json", "测试41.json", "演示41.json", "演示41.db",
    "报告40.md", "对账40.json", "手算40.json", "数据40.json",
    "留言库39.db", "留言库40.db", "README.md", "pyproject.toml",
]


def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def 闸门(gid, 名, 检查项):
    """检查项 = [(说明, True/False), ...]；一道闸门里有一条 False 就整道不过。"""
    rows = [{"label": k, "pass": bool(v)} for k, v in 检查项]
    return {"id": gid, "name": 名, "pass": all(r["pass"] for r in rows),
            "passed": sum(1 for r in rows if r["pass"]), "total": len(rows), "items": rows}


def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")

    版本元组 = tuple(int(x) for x in 清单["python"].split(".")[:2])
    缺失 = 清单["missing_total"]
    pk = 清单["package"]

    g1 = 闸门("G1", "环境闸门", [
        ("Python ≥ 3.11（实际 %s）" % 清单["python"], 版本元组 >= (3, 11)),
        ("包版本为 2.2.0（实际 %s）" % pk["version"], pk["version"] == "2.2.0"),
        ("pyproject 与 assistant34.__version__ 一致", pk["version_match"]),
        ("运行时第三方依赖为 0 个", len(pk["dependencies"]) == 0),
        ("点名册 8 件共 %d 个文件不缺件" % 清单["core_files"], 缺失 == 0),
    ])

    g2 = 闸门("G2", "测试闸门", [
        ("discover 找到 75 条用例（实际 %d）" % 测试["ran"], 测试["ran"] == 75),
        ("通过 75 条（实际 %d）" % 测试["ok"], 测试["ok"] == 75),
        ("失败 0 条", 测试["fail"] == 0),
        ("错误 0 条", 测试["error"] == 0),
        ("结论 OK 且退出码 0", 测试["status"] == "OK" and 测试["returncode"] == 0),
        ("6 个测试文件都有用例通过", len(测试["per_module"]) == 6
         and all(v["ok"] > 0 for v in 测试["per_module"].values())),
    ])

    asks = 演示["asks"]
    路由 = [a["route"] for a in asks]
    错误们 = 演示["errors"]
    st = 演示["stats"]
    g3 = 闸门("G3", "接口闸门", [
        ("5 条 POST /ask 全 200", all(a["status"] == 200 for a in asks) and len(asks) == 5),
        ("四条出路齐全：task task feedback clarify chat", 路由 == ["task", "task", "feedback", "clarify", "chat"]),
        ("S001 查库存 1 步", asks[0]["intent"] == "stock_check" and asks[0]["steps"] == 1
         and asks[0]["tools"] == ["查库存"]),
        ("S002 三工具 3 步", asks[1]["intent"] == "cost_and_stock" and asks[1]["steps"] == 3
         and asks[1]["tools"] == ["查价格", "查库存", "算运费"]),
        ("S003 判为差评", asks[2]["sentiment"] == "差评"),
        ("/history?limit=3 total=24 最新三条 S005 S004 S003",
         演示["history_limit3"]["total"] == 24 and 演示["history_limit3"]["ids"] == ["S005", "S004", "S003"]),
        ("/history?route=feedback total=9", 演示["history_feedback_total"] == 9),
        ("/history?q=退款 命中 S003 与 M11",
         演示["history_refund"]["total"] == 2 and 演示["history_refund"]["ids"] == ["S003", "M11"]),
        ("/stats 留言 40 / 回复 10 / 未回复 30 / 退款 8 / 平均 17.4",
         st["messages"] == {"total": 40, "replies": 10, "unreplied": 30,
                            "refund_mentions": 8, "avg_chars": 17.4}),
        ("/stats 历史 24 行，路由 task10 feedback9 chat3 clarify2",
         st["history_total"] == 24 and st["by_route"] == {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}),
        ("服务计数 requests=5 ok=5 errors=0",
         st["service"]["requests"] == 5 and st["service"]["ok"] == 5 and st["service"]["errors"] == 0),
        ("3 条错误探针 405 / 400 / 413，code 对得上",
         [e["status"] for e in 错误们] == [405, 400, 413]
         and [e["code"] for e in 错误们] == ["METHOD_NOT_ALLOWED", "BAD_JSON", "TOO_LONG"]),
    ])

    对账 = 演示["reconcile"]
    g4 = 闸门("G4", "对账闸门", [
        ("对账项共 8 项", len(对账) == 8),
        ("8 项全部一致", all(x["same"] for x in 对账)),
        ("对账总标志 reconcile_all=True", 演示["reconcile_all"] is True),
        ("请求账：12 发出 = 9 个 2xx + 3 个 4xx",
         演示["counts"] == {"sent": 12, "ok2xx": 9, "err4xx": 3}),
    ])

    g5 = 闸门("G5", "产物闸门", [
        ("%s 存在" % f, os.path.isfile(os.path.join(HERE, f))) for f in 产物清单
    ])

    gates = [g1, g2, g3, g4, g5]
    all_pass = all(g["pass"] for g in gates)
    data = {"gates": gates, "passed": sum(1 for g in gates if g["pass"]),
            "total": len(gates), "all_pass": all_pass}

    print("=" * 78)
    print("第 41 课 · 站 4：五道闸门验收（day41_gates.py）")
    print("=" * 78)
    for g in gates:
        print("%s %-8s %s  [%d/%d]" % (
            "[PASS]" if g["pass"] else "[FAIL]", g["id"], g["name"], g["passed"], g["total"]))
        for it in g["items"]:
            print("    %s %s" % ("✓" if it["pass"] else "✗", it["label"]))
    print()
    print("闸门结论：%d / %d 道通过 ｜ %s" % (
        data["passed"], data["total"], "作品线可交付" if all_pass else "有闸门未过，先修再交付"))
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("已写出：%s" % os.path.basename(OUT))
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
