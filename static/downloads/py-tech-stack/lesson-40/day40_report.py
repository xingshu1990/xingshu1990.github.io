# -*- coding: utf-8 -*-
"""day40_report.py —— 第 40 课·第 10 站：把实测数据汇总成一份可交差的 报告40.md"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
C = json.load(open(os.path.join(HERE, "并发数据40.json"), encoding="utf-8"))
V = json.load(open(os.path.join(HERE, "对账40.json"), encoding="utf-8"))
H = json.load(open(os.path.join(HERE, "手算40.json"), encoding="utf-8"))
W = json.load(open(os.path.join(HERE, "作业结果40.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "报告40.md")

L = []
L.append("# 第 40 课实测报告：给留言小助手接上 HTTP API\n")
L.append("- 数据库：`code/留言库40.db`（由 留言库39.db 复制，WAL 模式，初始 19 条助手历史）")
L.append("- 服务：`code/day40_api.py`（标准库 `ThreadingHTTPServer`）+ `code/day40_service.py`（业务层）")
L.append("- 小助手：`assistant34.handle()`（第 32 课 handle 的包化版 v2.2.0）")
L.append("- 仓库：第 39 课 `day39_store.留言仓库` 的 SQL 与 `助手历史` 表结构\n")

L.append("## 一、三个接口\n")
L.append("| 方法 | 路径 | 作用 | 成功 | 常见错误 |")
L.append("|---|---|---|---|---|")
L.append("| POST | `/ask` | 提问 + 落库 | 200 | 400 / 413 / 411 / 405 / 500 |")
L.append("| GET | `/history` | 查历史（过滤 / 搜索 / 分页） | 200 | 400 BAD_QUERY / 405 |")
L.append("| GET | `/stats` | 留言库 + 历史 + 服务体检 | 200 | 405 |")
L.append("")

L.append("## 二、POST /ask 五条实测\n")
L.append("| id | 输入 | 路由 | 意图/情感 | 步骤 | 工具 |")
L.append("|---|---|---|---|---|---|")
for a in D["asks"]:
    L.append("| %s | %s | %s | %s | %d | %s |" % (
        a["id"], a["text"], a["route"], a["intent"] or a["sentiment"] or "-",
        a["steps"], ",".join(a["tools"] or []) or "-"))
L.append("")

L.append("## 三、GET /stats 实测\n")
st = D["stats"]
m = st["messages"]
L.append("- 留言：总数 %d ｜ 回复 %d ｜ 未回复 %d ｜ 提及退款 %d ｜ 平均 %.2f 字" % (
    m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]))
for lb in st["labels"]:
    L.append("- 标签 %s：%d 条 ｜ 平均 %.2f 字 ｜ 退款 %d 条 ｜ %.1f%%" % (
        lb["标签"], lb["条数"], lb["平均字数"], lb["退款条数"], lb["退款提及率"]))
h = st["history"]
L.append("- 历史：总 %d 行 ｜ 运行日志 %d 行" % (h["total"], h["log_rows"]))
L.append("- 路由：" + " ｜ ".join("%s %d" % (r["路由"], r["条数"]) for r in h["by_route"]))
L.append("- 情感：" + " ｜ ".join("%s %d" % (r["情感"], r["条数"]) for r in h["sentiment"]))
L.append("- 工具：" + " ｜ ".join("%s %d" % (k, v) for k, v in h["tools"].items()) + "（合计 %d）" % h["tools_total"])
sv = st["service"]
L.append("- 服务（只记 /ask）：requests=%d ｜ ok=%d ｜ errors=%d ｜ avg_ms=%.3f ｜ max_ms=%.3f" % (
    sv["requests"], sv["ok"], sv["errors"], sv["avg_ms"], sv["max_ms"]))
L.append("")

L.append("## 四、错误矩阵（14 条）\n")
L.append("| 场景 | 状态码 | code |")
L.append("|---|---|---|")
for e in D["errors"]:
    L.append("| %s | %d | %s |" % (e["case"], e["status"], e["code"]))
L.append("")

L.append("## 五、并发与持久化\n")
L.append("| 实验 | 请求数 | 状态码 | 总耗时(ms) | 吞吐(条/秒) | 历史行数 |")
L.append("|---|---|---|---|---|---|")
L.append("| 串行 | %d | 全 200 | %.1f | %.1f | %d |" % (
    C["serial"]["n"], C["serial"]["ms"], C["serial"]["qps"], C["serial"]["rows"]))
L.append("| 并发 10 线程 | %d | %s | %.1f | %.1f | %d |" % (
    C["concurrent"]["n"], C["concurrent"]["statuses"], C["concurrent"]["ms"],
    C["concurrent"]["qps"], C["concurrent"]["rows"]))
L.append("")
L.append("- 并发/串行吞吐比：%.2f 倍（纯 Python 的 handle 受 GIL 限制，线程数不是加速比）" % C["concurrent"]["qps_ratio"])
L.append("- 同 id 并发 10 次：历史 %d → %d 行（UPSERT 幂等，只多 1 行）" % (
    C["same_id"]["before"], C["same_id"]["after"]))
L.append("- 重启持久化：新服务最新 id=%s ｜ 历史仍 %d 行 ｜ 新服务 ask 计数=%d" % (
    D["persist"]["latest_id"], D["persist"]["history_total"], D["persist"]["fresh_service_requests"]))
L.append("")

L.append("## 六、口径对账（HTTP vs 直接查库）\n")
L.append("- 17 项全部一致：%s" % V["all_same"])
L.append("")

L.append("## 七、手算 10 段\n")
for i, s in enumerate(H["segments"], 1):
    L.append("### %d. %s" % (i, s["title"]))
    for ln in s["lines"]:
        L.append("- %s" % ln)
L.append("")

L.append("## 八、作业结果（节选）\n")
L.append("- 作业 1 历史总数：%d" % W["q1_history_total"])
L.append("- 作业 2 退款 ids：%s；%% 总数：%d；封顶：%s" % (
    W["q2_refund_ids"], W["q2_percent_total"], W["q2_limit_cap"]))
L.append("- 作业 3 路由：%s；工具：%s（合计 %d）" % (
    W["q3_by_route"], W["q3_tools"], W["q3_tools_total"]))
L.append("- 作业 5 幂等：%s" % W["q5_idempotent"])
L.append("- 作业 6 手算：%s" % W["q6_handcalc"])
L.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("已写出：%s（%d 行）" % (os.path.basename(OUT), len(L)))
