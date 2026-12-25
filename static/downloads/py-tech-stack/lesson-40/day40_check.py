# -*- coding: utf-8 -*-
"""
day40_check.py —— 第 40 课·第 9 站：自检（把本课所有结论变成一条条断言）

分组：
    A 库准备（6）
    B 业务层（12）
    C HTTP 层（20）
    D 统计与对账（8）
    E 并发（5）
    F 持久化（3）
    G 产物（6）
运行：python day40_check.py  →  看到「自检结果：N / N 项通过」
"""
import json
import os
import socket
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "自检40.db")
PASS = 0
FAIL = []


def check(cond, label):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s" % label)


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


def 裸缺长度(port):
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(b"POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        chunks = []
        while True:
            b = s.recv(4096)
            if not b:
                break
            chunks.append(b)
    finally:
        s.close()
    raw = b"".join(chunks).decode("utf-8", "replace")
    head, _, body = raw.partition("\r\n\r\n")
    return int(head.split("\r\n")[0].split()[1]), json.loads(body)


def main():
    print("=" * 74)
    print("第 40 课自检：给留言小助手接上 HTTP API")
    print("=" * 74)

    # ---------- A 库准备 ----------
    print("\nA. 库准备")
    db = day40_build.准备库(DB)
    check(os.path.isfile(db), "留言库40.db 副本已生成")
    conn = sqlite3.connect(db)
    tables = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))
    check(tables == ["助手历史", "回复", "标签说明", "留言", "运行日志"], "5 张表齐全")
    check(conn.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0] == 19, "助手历史初始 19 行")
    check(conn.execute("SELECT COUNT(*) FROM 运行日志").fetchone()[0] == 2, "运行日志 2 行")
    check(conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal", "journal_mode = wal")
    check(conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "integrity_check = ok")
    views = sorted(r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='view'"))
    check(views == ["v_标签统计", "v_留言概览"], "2 个视图齐全")
    idx = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"))
    check(idx == ["idx_历史_路由", "idx_回复_留言编号", "idx_留言_标签"], "3 个索引齐全")
    conn.close()

    # ---------- B 业务层 ----------
    print("\nB. 业务层（不走 HTTP，直接调 助手服务）")
    svc = 助手服务(db)
    st, b = svc.ask("番茄还有货吗？", "B001")
    check(st == 200 and b["route"] == "task" and b["intent"] == "stock_check", "ask 办事 1 步：task / stock_check")
    check(b["tools"] == ["查库存"] and b["steps"] == 1, "ask 办事 1 步：工具 查库存，步骤 1")
    st, b = svc.ask("退款到账了吗？昨天申请的退款到现在没动静。", "B002")
    check(st == 200 and b["route"] == "feedback" and b["sentiment"] == "差评", "ask 反馈：feedback / 差评")
    st, b = svc.ask("送到小区要运费吗？", "B003")
    check(st == 200 and b["route"] == "clarify", "ask 反问：clarify")
    st, b = svc.ask("你好，在吗？", "B004")
    check(st == 200 and b["route"] == "chat", "ask 闲聊：chat")
    st, b = svc.ask("   ", "B005")
    check(st == 400 and b["code"] == "EMPTY_TEXT", "空串 → 400 EMPTY_TEXT")
    st, b = svc.ask("番" * 201, "B006")
    check(st == 413 and b["code"] == "TOO_LONG", "201 字 → 413 TOO_LONG")
    st, b = svc.ask(123, "B007")
    check(st == 400 and b["code"] == "BAD_TYPE", "text=123 → 400 BAD_TYPE")
    st, b = svc.ask("番茄还有货吗？", "B001")
    check(st == 200 and b["saved"] is True, "同 id 重发 → 200 saved=True")
    st, h = svc.history(limit=50)
    check(h["total"] == 23, "业务层历史总数 = 19 + 4 = 23（重发不涨）")
    st, h = svc.history(limit=50, route="task")
    check(h["total"] == 9, "history route=task → 9 条")
    st, h = svc.history(limit=50, q="退款")
    check(h["total"] == 2 and [x["id"] for x in h["items"]] == ["B002", "M11"], "history q=退款 → B002、M11")
    st, h = svc.history(limit=2, offset=2)
    check(h["count"] == 2 and [x["id"] for x in h["items"]] == ["B002", "B001"], "history 分页 offset=2 limit=2 → B002、B001")
    st, h = svc.history(limit=999)
    check(h["limit"] == 50, "history limit=999 封顶到 50")

    # ---------- C HTTP 层 ----------
    print("\nC. HTTP 层（真起服务，真发请求）")
    httpd = API.make_server("127.0.0.1", 0, service=svc,
                            access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        st, b = 请求(port, "POST", "/ask", {"text": "苹果和鸡蛋哪个便宜？", "id": "C001"})
        check(st == 200 and b["ok"] and b["id"] == "C001", "POST /ask → 200")
        check(b["route"] == "task" and b["intent"] == "cheapest" and b["steps"] == 2, "POST /ask 路由 task / cheapest / 2 步")
        st, h = 请求(port, "GET", "/history?limit=2")
        check(st == 200 and h["count"] == 2 and h["limit"] == 2, "GET /history?limit=2 → 200，2 条")
        check(h["total"] == 24 and h["items"][0]["id"] == "C001", "历史总数 24，最新 C001")
        st, s = 请求(port, "GET", "/stats")
        check(st == 200 and s["messages"]["total"] == 40, "GET /stats → 200，留言 40")
        st, b = 请求(port, "GET", "/ask")
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "GET /ask → 405")
        st, b = 请求(port, "POST", "/stats", {})
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "POST /stats → 405")
        st, b = 请求(port, "PUT", "/ask", {"text": "你好"})
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "PUT /ask → 405")
        st, b = 请求(port, "GET", "/nope")
        check(st == 404 and b["code"] == "NOT_FOUND", "GET /nope → 404")
        st, b = 请求(port, "POST", "/ask/", {"text": "你好"})
        check(st == 404 and b["code"] == "NOT_FOUND", "POST /ask/ 多斜杠 → 404")
        st, b = 请求(port, "POST", "/ask", raw=b"{bad")
        check(st == 400 and b["code"] == "BAD_JSON", "非法 JSON → 400 BAD_JSON")
        st, b = 请求(port, "POST", "/ask", {"txt": "x"})
        check(st == 400 and b["code"] == "BAD_REQUEST", "缺 text → 400 BAD_REQUEST")
        st, b = 请求(port, "POST", "/ask", {"text": "你好", "id": 123})
        check(st == 400 and b["code"] == "BAD_REQUEST", "id=123 → 400 BAD_REQUEST")
        st, b = 请求(port, "POST", "/ask", {"text": 123})
        check(st == 400 and b["code"] == "BAD_TYPE", "text=123 → 400 BAD_TYPE")
        st, b = 请求(port, "POST", "/ask", {"text": "   "})
        check(st == 400 and b["code"] == "EMPTY_TEXT", "空串 → 400 EMPTY_TEXT")
        st, b = 请求(port, "POST", "/ask", {"text": "番" * 201})
        check(st == 413 and b["code"] == "TOO_LONG", "201 字 → 413 TOO_LONG")
        st, b = 请求(port, "POST", "/ask", raw=b'{"text":"' + b"a" * 5000 + b'"}')
        check(st == 413 and b["code"] == "TOO_LARGE", "5011 字节 → 413 TOO_LARGE")
        st, b = 裸缺长度(port)
        check(st == 411 and b["code"] == "LENGTH_REQUIRED", "缺 Content-Length → 411")
        st, b = 请求(port, "GET", "/history?limit=abc")
        check(st == 400 and b["code"] == "BAD_QUERY", "limit=abc → 400 BAD_QUERY")
        st, b = 请求(port, "GET", "/history?route=nope")
        check(st == 400 and b["code"] == "BAD_QUERY", "route=nope → 400 BAD_QUERY")
        st, h = 请求(port, "GET", "/history?limit=999")
        check(st == 200 and h["limit"] == 50, "limit=999 封顶到 50")
        st, h = 请求(port, "GET", "/history?q=%25")
        check(st == 200 and h["total"] == 0, "q=% 被转义 → 0 条")
        st, h = 请求(port, "GET", "/history?q=" + urllib.parse.quote("' OR '1'='1"))
        check(st == 200 and h["total"] == 0, "注入串 → 0 条")

        # ---------- D 统计与对账 ----------
        print("\nD. 统计与对账")
        st, s = 请求(port, "GET", "/stats")
        m = s["messages"]
        check((m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]) ==
              (40, 10, 30, 8, 17.4), "messages = 40 / 10 / 30 / 8 / 17.4")
        lb = {x["标签"]: x for x in s["labels"]}
        check(lb["好评"]["条数"] == 20 and lb["好评"]["平均字数"] == 15.75 and lb["好评"]["退款条数"] == 0,
              "好评 20 / 15.75 / 退款 0")
        check(lb["差评"]["条数"] == 20 and lb["差评"]["平均字数"] == 19.05 and lb["差评"]["退款条数"] == 8,
              "差评 20 / 19.05 / 退款 8（40.0%）")
        check(s["history"]["total"] == 24, "stats 历史总数 24")
        check(s["history"]["log_rows"] == 2, "stats 运行日志 2")
        rt = {r["路由"]: r["条数"] for r in s["history"]["by_route"]}
        check(rt == {"task": 10, "feedback": 9, "clarify": 2, "chat": 3}, "路由分布 task10/feedback9/clarify2/chat3")
        check(s["history"]["tools"] == {"查价格": 10, "查库存": 5, "算运费": 5, "查订单": 2},
              "工具次数 10/5/5/2 = 22（C001 两次查价格）")
        sv = s["service"]
        check((sv["requests"], sv["ok"], sv["errors"]) == (12, 6, 6),
              "服务计数只记 /ask：requests 12 = ok 6 + errors 6")
        check(sv["by_status"] == {"200": 6, "400": 4, "413": 2},
              "服务状态码分布：200×6 / 400×4 / 413×2")

        # ---------- E 并发 ----------
        print("\nE. 并发")
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda i: 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "P%02d" % i}),
                             range(20)))
        check(all(st == 200 for st, _ in res), "8 线程 20 条全部 200")
        st, h = 请求(port, "GET", "/history?limit=1")
        check(h["total"] == 44, "并发 20 条后历史 24 + 20 = 44")
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda i: 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "SAME"}),
                             range(8)))
        check(all(st == 200 for st, _ in res), "8 线程同 id 全部 200")
        st, h = 请求(port, "GET", "/history?limit=1")
        check(h["total"] == 45, "同 id 并发 8 次只多 1 行（44 → 45）")
        check(all(body.get("code") != "INTERNAL" for _, body in res), "并发过程无 500 INTERNAL")
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---------- F 持久化 ----------
    print("\nF. 持久化")
    httpd2 = API.make_server("127.0.0.1", 0, service=助手服务(db),
                             access_log=os.path.join(HERE, "服务访问40.log"))
    port2 = httpd2.server_address[1]
    threading.Thread(target=httpd2.serve_forever, daemon=True).start()
    try:
        st, h = 请求(port2, "GET", "/history?limit=1")
        check(st == 200 and h["total"] == 45, "重启服务后历史仍 45 行")
        st, s2 = 请求(port2, "GET", "/stats")
        check(s2["service"]["requests"] == 0, "新服务 ask 计数从 0 重新开始（history/stats 不记账）")
        check(s2["history"]["total"] == 45, "库里数据不受服务重启影响")
    finally:
        httpd2.shutdown()
        httpd2.server_close()

    # ---------- G 产物 ----------
    print("\nG. 产物")
    for name in ("数据40.json", "并发数据40.json", "对账40.json", "手算40.json", "报告40.md"):
        check(os.path.isfile(os.path.join(HERE, name)), "产物存在：%s" % name)
    check(json.load(open(os.path.join(HERE, "对账40.json"), encoding="utf-8"))["all_same"] is True,
          "对账40.json：all_same = True")
    check(len(json.load(open(os.path.join(HERE, "手算40.json"), encoding="utf-8"))["segments"]) == 10,
          "手算40.json：10 段")
    d40 = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
    check(len(d40["errors"]) == 14 and d40["idempotent"]["before"] == d40["idempotent"]["after"] == 24,
          "数据40.json：14 条错误矩阵 + 幂等前后均 24")

    print("\n" + "=" * 74)
    print("自检结果：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
    if FAIL:
        print("未通过：", FAIL)
    print("=" * 74)


if __name__ == "__main__":
    main()
