# -*- coding: utf-8 -*-
"""
day41_smoke.py —— 第 41 课·第 3 站：一条龙冒烟演示

要解决的问题：
    作品线不能只「分块能跑」，要证明「连起来能跑」：建演示库 → 起服务 →
    三个窗口都通 → 出错有明确答案 → 接口数字和直接查库一致。

做法（全部在本机 127.0.0.1 上完成，端口用 0 让系统挑空闲的，不抢 8765）：
    1. 复制 留言库39.db → 演示41.db（WAL + busy_timeout 5000）
    2. 起 day40_api 的 HTTP 服务（业务层用 助手服务）
    3. 发 5 条 POST /ask：办事 2 条、反馈 1 条、反问 1 条、闲聊 1 条
    4. 发 4 条 GET：/history?limit=3、?route=feedback、?q=退款、/stats
    5. 发 3 条错误探针：GET /ask → 405、坏 JSON → 400、201 字 → 413
    6. 8 项对账：HTTP /stats 的数字 vs 直接用 SQL 查库的数字
    合计 12 个请求（9 个 200 + 3 个 4xx）

运行：python day41_smoke.py  →  写出 演示41.json
"""
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API              # 第 40 课：HTTP 门面（make_server 可注入 service）
import day40_build                    # 第 40 课：准备库（复制 39 号库并切 WAL）
from day40_service import 助手服务     # 第 40 课：业务层（ask / history / stats）

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "演示41.db")
LOG = os.path.join(HERE, "服务访问41.log")
OUT = os.path.join(HERE, "演示41.json")

演示消息 = [                          # 5 条固定台词，覆盖小助手的四条出路
    ("S001", "番茄还有货吗？"),
    ("S002", "土豆送到乡下多少钱？还有货吗？"),
    ("S003", "退款到账了吗？昨天申请的退款到现在没动静。"),
    ("S004", "送到小区要运费吗？"),
    ("S005", "你好，在吗？"),
]


def 请求(port, method, path, payload=None, raw=None):
    """发一个 HTTP 请求，返回 (状态码, 解析后的 dict)；4xx/5xx 也照常解析不抛异常。"""
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")   # 字典 → UTF-8 字节
    else:
        data = None
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:          # 4xx/5xx：urllib 会抛异常，要手动接住
        return e.code, json.loads(e.read().decode("utf-8"))


def main():
    db = day40_build.准备库(DB)
    svc = 助手服务(db, service_name="day41-showcase")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=LOG)   # port=0：系统挑空闲端口
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()      # 后台线程接客
    已发 = 0
    try:
        # ---------- 1) 5 条 POST /ask ----------
        asks = []
        for mid, text in 演示消息:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            已发 += 1
            asks.append({
                "id": mid, "status": st, "route": b.get("route"), "intent": b.get("intent"),
                "sentiment": b.get("sentiment"), "steps": b.get("steps"),
                "tools": b.get("tools"), "reply": b.get("reply"),
                "elapsed_ms": b.get("elapsed_ms"),
            })

        # ---------- 2) 4 条 GET ----------
        st1, h3 = 请求(port, "GET", "/history?limit=3"); 已发 += 1
        st2, hf = 请求(port, "GET", "/history?route=feedback"); 已发 += 1
        # 中文参数必须先 percent-encode：退款 6 字节 → %E9%80%80%E6%AC%BE 18 个字符
        st3, hq = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款")); 已发 += 1
        st4, stats = 请求(port, "GET", "/stats"); 已发 += 1

        history3 = {"status": st1, "total": h3["total"], "count": h3["count"],
                    "ids": [x["id"] for x in h3["items"]]}
        history_feedback_total = hf["total"]
        history_refund = {"status": st3, "total": hq["total"], "ids": [x["id"] for x in hq["items"]]}

        # ---------- 3) 3 条错误探针 ----------
        e1_st, e1_b = 请求(port, "GET", "/ask"); 已发 += 1
        e2_st, e2_b = 请求(port, "POST", "/ask", raw=b"{not json"); 已发 += 1
        e3_st, e3_b = 请求(port, "POST", "/ask", {"text": "啊" * 201}); 已发 += 1
        errors = [
            {"case": "GET /ask（方法不对）", "status": e1_st, "code": e1_b.get("code")},
            {"case": "POST /ask 坏 JSON", "status": e2_st, "code": e2_b.get("code")},
            {"case": "POST /ask 201 字", "status": e3_st, "code": e3_b.get("code")},
        ]

        # ---------- 4) 8 项对账：HTTP /stats 的数字 vs 直接查库 ----------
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
                "历史总数": conn.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0],
                "路由task": conn.execute("SELECT COUNT(*) FROM 助手历史 WHERE 路由 = 'task'").fetchone()[0],
                "路由feedback": conn.execute("SELECT COUNT(*) FROM 助手历史 WHERE 路由 = 'feedback'").fetchone()[0],
            }
        finally:
            conn.close()
        路由 = {r["路由"]: r["条数"] for r in stats["history"]["by_route"]}
        http_side = {
            "留言总数": stats["messages"]["total"],
            "回复数": stats["messages"]["replies"],
            "未回复": stats["messages"]["unreplied"],
            "提及退款": stats["messages"]["refund_mentions"],
            "平均字数": stats["messages"]["avg_chars"],
            "历史总数": stats["history"]["total"],
            "路由task": 路由.get("task", 0),
            "路由feedback": 路由.get("feedback", 0),
        }
        reconcile = [{"item": k, "http": http_side[k], "sql": sql[k], "same": http_side[k] == sql[k]}
                     for k in sql]
        reconcile_all = all(x["same"] for x in reconcile)

        ok2xx = sum(1 for a in asks if a["status"] == 200) + \
            sum(1 for x in (st1, st2, st3, st4) if x == 200)
        err4xx = sum(1 for e in errors if 400 <= e["status"] < 500)

        data = {
            "db": os.path.basename(db), "db_bytes": os.path.getsize(db),
            "asks": asks,
            "history_limit3": history3,
            "history_feedback_total": history_feedback_total,
            "history_refund": history_refund,
            "stats": {
                "messages": stats["messages"],
                "history_total": stats["history"]["total"],
                "by_route": 路由,
                "sentiment": {r["情感"]: r["条数"] for r in stats["history"]["sentiment"]},
                "tools": stats["history"]["tools"],
                "tools_total": stats["history"]["tools_total"],
                "service": stats["service"],
            },
            "errors": errors,
            "reconcile": reconcile,
            "reconcile_all": reconcile_all,
            "counts": {"sent": 已发, "ok2xx": ok2xx, "err4xx": err4xx},
        }
        json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

        print("=" * 78)
        print("第 41 课 · 站 3：一条龙冒烟演示（day41_smoke.py）")
        print("=" * 78)
        print("演示库：%s ｜ %d 字节 ｜ 服务端口：127.0.0.1:%d ｜ 服务名：%s" % (
            data["db"], data["db_bytes"], port, svc.service_name))
        print()
        print("【1】5 条 POST /ask")
        for a in asks:
            print("  [%d] %s → %-8s %-15s %-4s 步=%d 工具=%s" % (
                a["status"], a["id"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
                a["steps"], ",".join(a["tools"]) if a["tools"] else "-"))
        print()
        print("【2】4 条 GET")
        print("  /history?limit=3      → [%d] total=%d count=%d ids=%s" % (
            history3["status"], history3["total"], history3["count"], history3["ids"]))
        print("  /history?route=feedback → [%d] total=%d" % (st2, history_feedback_total))
        print("  /history?q=退款        → [%d] total=%d ids=%s" % (
            st3, history_refund["total"], history_refund["ids"]))
        print("  /stats                → [%d] 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字" % (
            st4, stats["messages"]["total"], stats["messages"]["replies"],
            stats["messages"]["unreplied"], stats["messages"]["refund_mentions"],
            stats["messages"]["avg_chars"]))
        print("                          历史 %d ｜ 路由 %s ｜ 工具合计 %d ｜ 服务 requests=%d ok=%d errors=%d" % (
            stats["history"]["total"],
            " ".join("%s=%d" % (k, v) for k, v in sorted(路由.items())),
            stats["history"]["tools_total"], stats["service"]["requests"],
            stats["service"]["ok"], stats["service"]["errors"]))
        print()
        print("【3】3 条错误探针")
        for e in errors:
            print("  %-22s → [%d] %s" % (e["case"], e["status"], e["code"]))
        print()
        print("【4】8 项对账（HTTP /stats vs 直接 SQL 查库）")
        for x in reconcile:
            print("  %-8s HTTP=%-6s SQL=%-6s %s" % (
                x["item"], x["http"], x["sql"], "一致" if x["same"] else "!! 不一致"))
        print("  对账结论：%s" % ("8 / 8 全一致 True" if reconcile_all else "存在不一致，需排查"))
        print()
        print("请求账：发出 %d 个（2xx %d 个，4xx %d 个）" % (
            已发, ok2xx, err4xx))
        print("已写出：%s" % os.path.basename(OUT))
    finally:
        httpd.shutdown()                 # 停掉后台接客线程
        httpd.server_close()             # 释放端口


if __name__ == "__main__":
    main()
