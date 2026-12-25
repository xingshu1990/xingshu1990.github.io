# -*- coding: utf-8 -*-
"""
day41_check.py —— 第 41 课·第 8 站：自检（把本课所有结论变成一条条断言）

分组：
    A 清单（10）   B 测试（8）    C 演示（16）
    D 对账（5）    E 闸门（9）    F 手算（8）
    G 作品卡（7）  H 坑（6）
运行：python day41_check.py  →  看到「自检结果：N / N 项通过」
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = 0
FAIL = []


def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def check(cond, label):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s" % label)


def main():
    print("=" * 74)
    print("第 41 课自检：阶段复盘与作品线")
    print("=" * 74)

    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")
    闸门 = 读("闸门41.json")
    手算 = 读("手算41.json")
    报错 = 读("报错41.json")
    作品 = 读("作品线41.json")

    print("\nA. 清单")
    check(os.path.isfile(os.path.join(HERE, "清单41.json")), "清单41.json 已生成")
    check(清单["python"].split(".")[0] == "3", "Python 主版本为 3")
    check(清单["package"]["name"] == "shop-assistant", "发行名 shop-assistant")
    check(清单["package"]["version"] == "2.2.0", "包版本 2.2.0")
    check(清单["package"]["version_match"] is True, "pyproject 与 assistant34.__version__ 一致")
    check(清单["package"]["dependencies"] == [], "运行时第三方依赖 0 个")
    check(清单["test_total"] == 75, "测试用例合计 75 条")
    check(清单["test_file_count"] == 6, "测试文件 6 个")
    check(清单["missing_total"] == 0, "点名册 0 个缺件")
    check(清单["core_files"] == 22 and 清单["core_bytes"] > 0, "去重核心文件 22 个且体积 > 0")

    print("\nB. 测试")
    check(测试["ran"] == 75, "Ran 75 tests")
    check(测试["ok"] == 75, "逐条解析通过 75 条")
    check(测试["fail"] == 0 and 测试["error"] == 0, "失败 0、错误 0")
    check(测试["status"] == "OK", "结论 OK")
    check(测试["returncode"] == 0, "子进程退出码 0")
    check(测试["all_pass"] is True, "all_pass=True")
    check(len(测试["per_module"]) == 6, "解析到 6 个测试模块")
    check(sum(v["ok"] for v in 测试["per_module"].values()) == 75, "6 个模块通过数合计 75")

    print("\nC. 演示")
    asks = 演示["asks"]
    st = 演示["stats"]
    check(len(asks) == 5, "5 条 POST /ask")
    check(all(a["status"] == 200 for a in asks), "5 条全部 200")
    check([a["route"] for a in asks] == ["task", "task", "feedback", "clarify", "chat"], "四条出路齐全")
    check(asks[0]["intent"] == "stock_check" and asks[0]["steps"] == 1
          and asks[0]["tools"] == ["查库存"], "S001 查库存 1 步")
    check(asks[1]["steps"] == 3 and asks[1]["tools"] == ["查价格", "查库存", "算运费"], "S002 三工具 3 步")
    check(asks[2]["sentiment"] == "差评", "S003 判为差评")
    check(asks[3]["route"] == "clarify" and asks[4]["route"] == "chat", "S004 反问 / S005 闲聊")
    check(演示["history_limit3"]["total"] == 24
          and 演示["history_limit3"]["ids"] == ["S005", "S004", "S003"], "/history?limit=3 最新三条")
    check(演示["history_feedback_total"] == 9, "/history?route=feedback total=9")
    check(演示["history_refund"]["total"] == 2
          and 演示["history_refund"]["ids"] == ["S003", "M11"], "/history?q=退款 命中 S003 与 M11")
    check(st["messages"] == {"total": 40, "replies": 10, "unreplied": 30,
                             "refund_mentions": 8, "avg_chars": 17.4}, "/stats 留言 40/10/30/8/17.4")
    check(st["history_total"] == 24, "/stats 历史 24")
    check(st["by_route"] == {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}, "/stats 路由 10/9/3/2")
    check(st["tools_total"] == 23, "/stats 工具合计 23")
    check(st["service"]["requests"] == 5 and st["service"]["ok"] == 5
          and st["service"]["errors"] == 0, "服务计数 requests=5 ok=5 errors=0")
    check([e["status"] for e in 演示["errors"]] == [405, 400, 413]
          and [e["code"] for e in 演示["errors"]] == ["METHOD_NOT_ALLOWED", "BAD_JSON", "TOO_LONG"],
          "3 条错误探针 405/400/413 且 code 正确")
    check(演示["db_bytes"] == 61440, "演示库 61440 字节（15 页）")

    print("\nD. 对账")
    check(演示["reconcile_all"] is True, "reconcile_all=True")
    check(len(演示["reconcile"]) == 8, "对账 8 项")
    check(all(x["same"] for x in 演示["reconcile"]), "8 项全部一致")
    check([x for x in 演示["reconcile"] if x["item"] == "平均字数"][0]["http"] == 17.4, "平均字数 17.4 一致")
    check(演示["counts"] == {"sent": 12, "ok2xx": 9, "err4xx": 3}, "请求账 12 = 9 + 3")

    print("\nE. 闸门")
    check(len(闸门["gates"]) == 5, "5 道闸门")
    check(闸门["all_pass"] is True, "闸门 all_pass=True")
    check([g["id"] for g in 闸门["gates"]] == ["G1", "G2", "G3", "G4", "G5"], "闸门编号 G1–G5")
    check(闸门["gates"][0]["pass"] is True, "G1 环境闸门 PASS")
    check(闸门["gates"][1]["pass"] is True, "G2 测试闸门 PASS")
    check(闸门["gates"][2]["pass"] is True, "G3 接口闸门 PASS")
    check(闸门["gates"][3]["pass"] is True, "G4 对账闸门 PASS")
    check(闸门["gates"][4]["pass"] is True, "G5 产物闸门 PASS")
    check(sum(g["total"] for g in 闸门["gates"]) == 39
          and all(it["pass"] for g in 闸门["gates"] for it in g["items"]), "闸门共 39 个检查项全过")

    print("\nF. 手算")
    段 = {s["no"]: s for s in 手算["segments"]}
    check(len(手算["segments"]) == 8, "手算 8 段")
    check("100.0%" in 段[1]["answer"], "段 1：通过率 100.0%")
    check("75.0%" in 段[2]["answer"] and "25.0%" in 段[2]["answer"], "段 2：2xx 75.0% / 4xx 25.0%")
    check(all(x in 段[3]["answer"] for x in ("41.7%", "37.5%", "12.5%", "8.3%")), "段 3：路由占比四格")
    check("15 页" in 段[4]["answer"] and "24 行" in 段[4]["answer"], "段 4：15 页 / 24 行")
    check(all(x in 段[5]["answer"] for x in ("612 字节", "615 字节", "1365")), "段 5：612 / 615 / 1365")
    check("48 位" in 段[7]["answer"], "段 7：指纹 48 位")
    check("29 秒" in 段[8]["answer"], "段 8：人工 29 秒")

    print("\nG. 作品卡")
    md_path = os.path.join(HERE, "作品线41.md")
    check(os.path.isfile(md_path), "作品线41.md 已生成")
    md = open(md_path, encoding="utf-8").read()
    check("五道闸门（5 / 5 通过）" in md, "作品卡写明五道闸门 5 / 5")
    check("shop-assistant" in md and "2.2.0" in md, "作品卡写明作品名与版本")
    check("一键复跑" in md and "day41_showcase.py" in md, "作品卡写明一键复跑命令")
    check(作品["all_pass"] is True, "作品线41.json all_pass=True")
    check(作品["card_chars"] == len(md), "作品卡字符数与记录一致")
    check(os.path.isfile(os.path.join(HERE, "报告41.md")), "报告41.md 已生成")

    print("\nH. 坑")
    坑 = 报错["errors"]
    check(报错["count"] == 13 and len(坑) == 13, "13 个坑")
    check(all(e["got"] for e in 坑), "每个坑都有真实现场记录")
    类型串 = " ".join(e["kind"] for e in 坑)
    check(all(x in 类型串 for x in ("ModuleNotFoundError", "UnicodeDecodeError", "TypeError",
                                     "OSError", "URLError")), "异常类型覆盖 5 类")
    check("True" in 坑[8]["got"] and "False" in 坑[8]["got"], "坑 09 版本号字符串比较复现")
    check("不同" in 坑[10]["got"], "坑 11 文本模式指纹不同复现")

    print("\n" + "=" * 74)
    print("自检结果：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
    if FAIL:
        print("未通过：")
        for f in FAIL:
            print("  - " + f)
    print("=" * 74)


if __name__ == "__main__":
    main()
