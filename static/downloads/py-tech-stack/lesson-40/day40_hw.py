# -*- coding: utf-8 -*-
"""
day40_hw.py —— 第 40 课今日作业（在副本 作业40.db 上做，不动主库）

6 道题：
    1. POST /ask 三条：办事 / 反馈 / 反问 各一条，看路由与落库
    2. GET /history：默认 10 条、route=feedback、q=退款、q=%、limit=999 封顶
    3. GET /stats：留言 / 标签 / 历史 / 情感 / 工具 / 服务计数
    4. 错误矩阵 8 条：405 / 404 / 400 / 413 / 400 BAD_QUERY
    5. 幂等：同 id 再发一次，历史行数不变
    6. 手算 6 个数字

运行：python day40_hw.py  →  写出 作业结果40.json
"""
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业40.db")
OUT = os.path.join(HERE, "作业结果40.json")


def 请求(port, method, path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def main():
    db = day40_build.准备库(DB)
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc,
                            access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    R = {}
    try:
        # ---- 题 1 ----
        asks = [
            ("HW01", "番茄还有货吗？"),
            ("HW02", "退款到账了吗？昨天申请的退款到现在没动静。"),
            ("HW03", "送到小区要运费吗？"),
        ]
        q1 = []
        for mid, text in asks:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            q1.append({"id": mid, "status": st, "route": b.get("route"),
                       "intent": b.get("intent"), "sentiment": b.get("sentiment"),
                       "steps": b.get("steps"), "tools": b.get("tools")})
        st, h = 请求(port, "GET", "/history?limit=1")
        R["q1_asks"] = q1
        R["q1_history_total"] = h["total"]

        # ---- 题 2 ----
        st, h = 请求(port, "GET", "/history")
        R["q2_default"] = {"status": st, "count": h["count"], "total": h["total"],
                           "limit": h["limit"], "first3": [x["id"] for x in h["items"][:3]]}
        st, h = 请求(port, "GET", "/history?route=feedback&limit=50")
        R["q2_feedback_total"] = h["total"]
        st, h = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款"))
        R["q2_refund_ids"] = [x["id"] for x in h["items"]]
        st, h = 请求(port, "GET", "/history?q=%25")
        R["q2_percent_total"] = h["total"]
        st, h = 请求(port, "GET", "/history?limit=999")
        R["q2_limit_cap"] = {"limit": h["limit"], "count": h["count"]}

        # ---- 题 3 ----
        st, s = 请求(port, "GET", "/stats")
        R["q3_messages"] = s["messages"]
        R["q3_labels"] = {x["标签"]: {"条数": x["条数"], "平均字数": x["平均字数"],
                                     "退款条数": x["退款条数"], "退款提及率": x["退款提及率"]}
                          for x in s["labels"]}
        R["q3_history_total"] = s["history"]["total"]
        R["q3_by_route"] = {r["路由"]: r["条数"] for r in s["history"]["by_route"]}
        R["q3_sentiment"] = {r["情感"]: r["条数"] for r in s["history"]["sentiment"]}
        R["q3_tools"] = s["history"]["tools"]
        R["q3_tools_total"] = s["history"]["tools_total"]
        R["q3_service_requests"] = s["service"]["requests"]

        # ---- 题 4 ----
        cases = [
            ("GET /ask", "GET", "/ask", None, None),
            ("GET /nope", "GET", "/nope", None, None),
            ("bad json", "POST", "/ask", None, b"{bad"),
            ("text=123", "POST", "/ask", {"text": 123}, None),
            ("empty", "POST", "/ask", {"text": "  "}, None),
            ("201 chars", "POST", "/ask", {"text": "番" * 201}, None),
            ("limit=abc", "GET", "/history?limit=abc", None, None),
            ("route=nope", "GET", "/history?route=nope", None, None),
        ]
        q4 = []
        for label, method, path, payload, raw in cases:
            st, b = 请求(port, method, path, payload, raw)
            q4.append({"case": label, "status": st, "code": b.get("code")})
        R["q4_errors"] = q4

        # ---- 题 5 ----
        st, h = 请求(port, "GET", "/history?limit=1")
        before = h["total"]
        st, b = 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "HW01"})
        st, h = 请求(port, "GET", "/history?limit=1")
        R["q5_idempotent"] = {"before": before, "after": h["total"], "status": st,
                              "saved": b.get("saved")}

        # ---- 题 6 手算 ----
        body201 = len(json.dumps({"text": "番" * 201}, ensure_ascii=False).encode("utf-8"))
        total = R["q5_idempotent"]["after"]
        q6 = {
            "body201_bytes": body201,
            "max_chinese_in_4096": 4096 // 3,
            "task_pct": round(9 / total * 100, 1),
            "feedback_pct": round(9 / total * 100, 1),
            "clarify_pct": round(2 / total * 100, 1),
            "chat_pct": round(2 / total * 100, 1),
        }
        R["q6_handcalc"] = q6
    finally:
        httpd.shutdown()
        httpd.server_close()

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=2)
    print("作业结果已写出：%s" % os.path.basename(OUT))
    for i, a in enumerate(R["q1_asks"], 1):
        print("  题 1-%d %s %s %s %s 步骤=%s 工具=%s" % (
            i, a["id"], a["status"], a["route"], a["intent"] or a["sentiment"] or "-",
            a["steps"], a["tools"]))
    print("  题 1 历史总数：", R["q1_history_total"])
    print("  题 2 默认 limit：", R["q2_default"])
    print("  题 2 feedback 总数：%s ｜ 退款 ids：%s ｜ %% 总数：%s ｜ 封顶：%s" % (
        R["q2_feedback_total"], R["q2_refund_ids"], R["q2_percent_total"], R["q2_limit_cap"]))
    print("  题 3 留言：", R["q3_messages"], "｜ 路由：", R["q3_by_route"], "｜ 工具：", R["q3_tools"])
    print("  题 4 状态码：", [(x["case"], x["status"], x["code"]) for x in R["q4_errors"]])
    print("  题 5 幂等：", R["q5_idempotent"])
    print("  题 6 手算：", R["q6_handcalc"])


if __name__ == "__main__":
    main()
