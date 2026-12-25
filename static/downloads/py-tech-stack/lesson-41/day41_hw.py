# -*- coding: utf-8 -*-
"""
day41_hw.py —— 第 41 课今日作业（在副本 作业41.db 上做，不动演示库）

6 道题：
    1. 读测试闸门结果：Ran 多少条、通过多少、6 个文件各多少
    2. 自己发 3 条 POST /ask（办事 / 反馈 / 闲聊），看路由与落库
    3. GET /history：默认 2 条、q=退款、route=feedback
    4. 3 条错误探针：GET /ask、坏 JSON、201 字
    5. 5 项对账：HTTP /stats 与直接 SQL 查库
    6. 手算 6 个数字

运行：python day41_hw.py  →  写出 作业结果41.json
"""
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业41.db")
OUT = os.path.join(HERE, "作业结果41.json")


def 请求(port, method, path, payload=None, raw=None):
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def main():
    # ---- 题 1：读测试结果 ----
    t = json.load(open(os.path.join(HERE, "测试41.json"), encoding="utf-8"))
    q1 = {"ran": t["ran"], "ok": t["ok"], "status": t["status"], "returncode": t["returncode"],
          "per_file": {k + ".py": v["ok"] for k, v in sorted(t["per_module"].items())}}

    # ---- 题 2~5：起作业库 + 作业服务 ----
    db = day40_build.准备库(DB)
    svc = 助手服务(db, service_name="day41-homework")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问41.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        # 题 2：3 条 /ask
        asks = [("HW41A", "番茄还有货吗？"),
                ("HW41B", "退款到账了吗？昨天申请的退款到现在没动静。"),
                ("HW41C", "你好，在吗？")]
        q2 = []
        for mid, text in asks:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            q2.append({"id": mid, "status": st, "route": b.get("route"),
                       "intent": b.get("intent"), "sentiment": b.get("sentiment"),
                       "steps": b.get("steps"), "tools": b.get("tools")})
        st, h = 请求(port, "GET", "/history?limit=1")
        q2_total = h["total"]

        # 题 3：/history
        st, h = 请求(port, "GET", "/history?limit=2")
        q3_default = {"status": st, "count": h["count"], "total": h["total"],
                      "ids": [x["id"] for x in h["items"]]}
        st, hq = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款"))
        q3_refund_ids = [x["id"] for x in hq["items"]]
        st, hf = 请求(port, "GET", "/history?route=feedback")
        q3_feedback_total = hf["total"]

        # 题 4：3 条错误探针
        e = []
        for method, path, kw in [
            ("GET", "/ask", {}),
            ("POST", "/ask", {"raw": b"{not json"}),
            ("POST", "/ask", {"payload": {"text": "啊" * 201}}),
        ]:
            st, b = 请求(port, method, path, **kw)
            e.append({"status": st, "code": b.get("code")})
        q4 = e

        # 题 5：5 项对账
        st, stats = 请求(port, "GET", "/stats")
        conn = sqlite3.connect(db)
        try:
            sql = {
                "留言总数": conn.execute("SELECT COUNT(*) FROM 留言").fetchone()[0],
                "回复数": conn.execute("SELECT COUNT(*) FROM 回复").fetchone()[0],
                "未回复": conn.execute(
                    "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                    "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)").fetchone()[0],
                "提及退款": conn.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'").fetchone()[0],
                "平均字数": conn.execute("SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言").fetchone()[0],
            }
        finally:
            conn.close()
        http_side = {
            "留言总数": stats["messages"]["total"],
            "回复数": stats["messages"]["replies"],
            "未回复": stats["messages"]["unreplied"],
            "提及退款": stats["messages"]["refund_mentions"],
            "平均字数": stats["messages"]["avg_chars"],
        }
        q5 = [{"item": k, "http": http_side[k], "sql": sql[k], "same": http_side[k] == sql[k]}
              for k in sql]
        q5_all = all(x["same"] for x in q5)
        db_bytes = os.path.getsize(db)
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---- 题 6：手算 6 个 ----
    请求总数 = 3 + 3 + 3                    # 3 条 /ask + 3 条 GET + 3 条错误探针
    成功数 = 3 + 3                          # /ask 3 条 200 + GET 3 条 200
    q6 = {
        "pass_rate": round(q1["ok"] / q1["ran"] * 100, 1),
        "ok_pct": round(成功数 / 请求总数 * 100, 1),
        "pages": db_bytes // 4096,
        "history_total": 19 + 3,
        "body_200": 200 * 3 + 12,
        "refund_rate": round(8 / 20 * 100, 1),
    }

    data = {"q1_tests": q1, "q2_asks": q2, "q2_history_total": q2_total,
            "q3_default": q3_default, "q3_refund_ids": q3_refund_ids,
            "q3_feedback_total": q3_feedback_total, "q4_errors": q4,
            "q5_reconcile": q5, "q5_all": q5_all, "q6_answers": q6}
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 74)
    print("第 41 课今日作业（day41_hw.py）")
    print("=" * 74)
    print("题 1 测试：Ran %d ｜ 通过 %d ｜ 结论 %s ｜ 退出码 %d" % (
        q1["ran"], q1["ok"], q1["status"], q1["returncode"]))
    print("       各文件：%s" % " ".join("%s=%d" % (k, v) for k, v in q1["per_file"].items()))
    print("题 2 三条 /ask：")
    for a in q2:
        print("       [%d] %s → %-8s %-13s %-4s 步=%d 工具=%s" % (
            a["status"], a["id"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
            a["steps"], ",".join(a["tools"]) if a["tools"] else "-"))
    print("       历史总数：%d" % q2_total)
    print("题 3 /history?limit=2 → count=%d total=%d ids=%s" % (
        q3_default["count"], q3_default["total"], q3_default["ids"]))
    print("       q=退款 → ids=%s ｜ route=feedback → total=%d" % (q3_refund_ids, q3_feedback_total))
    print("题 4 错误探针：%s" % " ｜ ".join("%d %s" % (x["status"], x["code"]) for x in q4))
    print("题 5 对账：%d / %d 一致 → %s" % (sum(1 for x in q5 if x["same"]), len(q5), q5_all))
    print("题 6 手算：通过率 %.1f%% ｜ 2xx 占比 %.1f%% ｜ 页数 %d ｜ 历史 %d ｜ 200 字 %d 字节 ｜ 退款率 %.1f%%" % (
        q6["pass_rate"], q6["ok_pct"], q6["pages"], q6["history_total"],
        q6["body_200"], q6["refund_rate"]))
    print()
    print("已写出：%s" % os.path.basename(OUT))


if __name__ == "__main__":
    main()
