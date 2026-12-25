# -*- coding: utf-8 -*-
"""
day40_client.py —— 第 40 课·第 4 站：用真实 HTTP 请求把三个接口跑一遍（综合实战主脚本）

它自己起服务、自己发请求、自己关服务——不靠手动开两个窗口，输出可复现。
全部请求走本机回环 127.0.0.1 的随机空闲端口（port=0），不碰外网。

六组验证：
    1. POST /ask × 5 条：办事（1 步 / 3 步）、反馈、反问、闲聊各来一条
    2. GET /history：默认、limit、route 过滤、q 搜索（含 % 与注入串）、分页、limit 封顶
    3. GET /stats：留言库概况 / 标签统计 / 历史统计 / 服务自身计数
    4. 错误矩阵：405 / 404 / 400 / 413 / 411 共 12 种
    5. 幂等：同一个 id 再发一次 → 历史行数不变
    6. 持久化：关掉服务、换一个新服务对象再查 → 数据还在

运行：python day40_client.py   →  写出 数据40.json
"""
import json
import os
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(HERE, "数据40.json")


def 发请求(port, method, path, payload=None, raw=None, headers=None):
    """发一条 HTTP 请求 → (状态码, 响应字典)。4xx/5xx 也当正常结果返回，不抛异常。"""
    url = "http://127.0.0.1:%d%s" % (port, path)
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def 缺ContentLength请求(port):
    """用裸 socket 发一个「没有 Content-Length」的 POST /ask，验证 411。"""
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(b"POST /ask HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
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
    status = int(head.split("\r\n")[0].split()[1])
    return status, json.loads(body)


def 起服务(db, log_path):
    svc = 助手服务(db, service_name="day40-api")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=log_path)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port, svc


def main():
    db = day40_build.准备库()
    log_path = os.path.join(HERE, "服务访问40.log")
    if os.path.exists(log_path):
        os.remove(log_path)
    httpd, port, svc = 起服务(db, log_path)
    out = {"port": port, "asks": [], "errors": []}

    try:
        print("=" * 72)
        print("第 40 课综合实战：留言小助手 HTTP API（本机 127.0.0.1:%d）" % port)
        print("=" * 72)

        # ---------------- 1. POST /ask ----------------
        print("\n【1】POST /ask × 5 条（办事 1 步 / 办事 3 步 / 反馈 / 反问 / 闲聊）")
        asks = [
            ("T001", "番茄还有货吗？"),
            ("T002", "土豆送到乡下多少钱？还有货吗？"),
            ("T003", "退款到账了吗？昨天申请的退款到现在没动静。"),
            ("T004", "送到小区要运费吗？"),
            ("T005", "你好，在吗？"),
        ]
        for mid, text in asks:
            status, body = 发请求(port, "POST", "/ask", {"text": text, "id": mid})
            brief = "id=%s route=%-8s intent=%-18s sentiment=%s steps=%d tools=%s reply=%s" % (
                body.get("id"), body.get("route"), body.get("intent") or "-",
                body.get("sentiment") or "-", body.get("steps", 0),
                ",".join(body.get("tools") or []) or "-",
                body.get("reply", "")[:34] + ("…" if len(body.get("reply", "")) > 34 else ""))
            print("  [%d] %s" % (status, brief))
            out["asks"].append({"id": mid, "text": text, "status": status,
                                "route": body.get("route"), "intent": body.get("intent"),
                                "sentiment": body.get("sentiment"), "steps": body.get("steps"),
                                "tools": body.get("tools"), "reply": body.get("reply")})

        # ---------------- 2. GET /history ----------------
        print("\n【2】GET /history：过滤 / 搜索 / 分页 / 封顶 / 转义")
        status, h = 发请求(port, "GET", "/history?limit=3")
        print("  默认 limit=3 → total=%d count=%d ids=%s" % (
            h["total"], h["count"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?route=task&limit=50")
        print("  route=task → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        kw = urllib.parse.quote("退款")
        status, h = 发请求(port, "GET", "/history?q=" + kw)
        print("  q=退款 → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?q=" + kw + "&route=feedback")
        print("  q=退款&route=feedback → total=%d ids=%s" % (
            h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?limit=2&offset=2")
        print("  limit=2&offset=2 → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?limit=999")
        print("  limit=999 → 封顶后 limit=%d count=%d" % (h["limit"], h["count"]))

        for label, q in [("%", "%25"), ("_", "_"), ("注入串", urllib.parse.quote("' OR '1'='1"))]:
            status, h = 发请求(port, "GET", "/history?q=" + q)
            print("  q=%s → total=%d（%s）" % (label, h["total"], "应 0" if label != "_" else "应 0"))

        # ---------------- 3. GET /stats ----------------
        print("\n【3】GET /stats：一份体检报告")
        status, st = 发请求(port, "GET", "/stats")
        m, hist = st["messages"], st["history"]
        print("  留言：总数 %d ｜ 回复 %d ｜ 未回复 %d ｜ 提及退款 %d ｜ 平均 %.2f 字" % (
            m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]))
        for lb in st["labels"]:
            print("  标签 %s：%d 条 ｜ 平均 %.2f 字 ｜ 退款 %d 条 ｜ %.1f%%" % (
                lb["标签"], lb["条数"], lb["平均字数"], lb["退款条数"], lb["退款提及率"]))
        print("  历史：总 %d 行 ｜ 运行日志 %d 行 ｜ 路由 %s" % (
            hist["total"], hist["log_rows"],
            {r["路由"]: r["条数"] for r in hist["by_route"]}))
        print("  反馈情感：%s ｜ 工具：%s（合计 %d）" % (
            {r["情感"]: r["条数"] for r in hist["sentiment"]},
            hist["tools"], hist["tools_total"]))
        s = st["service"]
        print("  服务：requests=%d ok=%d errors=%d avg_ms=%.3f max_ms=%.3f by_status=%s" % (
            s["requests"], s["ok"], s["errors"], s["avg_ms"], s["max_ms"], s["by_status"]))
        out["stats"] = st

        # ---------------- 4. 错误矩阵 ----------------
        print("\n【4】错误矩阵：状态码 + code + error 一句话")
        cases = [
            ("GET /ask", "GET", "/ask", None, None),
            ("POST /stats", "POST", "/stats", {}, None),
            ("GET /nope", "GET", "/nope", None, None),
            ("POST /ask 非法 JSON", "POST", "/ask", None, b"{bad"),
            ("POST /ask 缺 text", "POST", "/ask", {"txt": "x"}, None),
            ("POST /ask text=123", "POST", "/ask", {"text": 123}, None),
            ("POST /ask 空串", "POST", "/ask", {"text": "   "}, None),
            ("POST /ask 201 字", "POST", "/ask", {"text": "番" * 201}, None),
            ("POST /ask 超大请求体", "POST", "/ask", None, b'{"text":"' + b"a" * 5000 + b'"}'),
            ("GET /history?limit=abc", "GET", "/history?limit=abc", None, None),
            ("GET /history?limit=0", "GET", "/history?limit=0", None, None),
            ("GET /history?route=nope", "GET", "/history?route=nope", None, None),
            ("POST /ask id=123", "POST", "/ask", {"text": "你好", "id": 123}, None),
        ]
        for label, method, path, payload, raw in cases:
            status, body = 发请求(port, method, path, payload, raw)
            line = "  %-24s → %d %-20s %s" % (label, status, body.get("code", "-"), body.get("error", "")[:38])
            print(line)
            out["errors"].append({"case": label, "status": status,
                                  "code": body.get("code"), "error": body.get("error")})
        status, body = 缺ContentLength请求(port)
        print("  %-24s → %d %-20s %s" % ("POST /ask 缺 Content-Length", status,
                                        body.get("code", "-"), body.get("error", "")[:38]))
        out["errors"].append({"case": "POST /ask 缺 Content-Length", "status": status,
                              "code": body.get("code"), "error": body.get("error")})

        # ---------------- 5. 幂等 ----------------
        print("\n【5】幂等：同一个 id T001 再发一次")
        status, h_before = 发请求(port, "GET", "/history?limit=50")
        status, body = 发请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "T001"})
        status, h_after = 发请求(port, "GET", "/history?limit=50")
        print("  再发前历史 %d 行 → 再发后 %d 行（应不变）｜ 返回 id=%s saved=%s" % (
            h_before["total"], h_after["total"], body["id"], body["saved"]))
        out["idempotent"] = {"before": h_before["total"], "after": h_after["total"],
                             "status": status, "saved": body.get("saved")}
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---------------- 6. 持久化 ----------------
    print("\n【6】持久化：关掉服务，换一个新服务再查")
    httpd2, port2, svc2 = 起服务(db, log_path)
    try:
        status, h = 发请求(port2, "GET", "/history?limit=1")
        status2, st2 = 发请求(port2, "GET", "/stats")
        print("  新服务 GET /history?limit=1 → 最新 id=%s ｜ 历史总行数=%d" % (
            h["items"][0]["id"], st2["history"]["total"]))
        print("  新服务 GET /stats → 服务计数重新从 0 开始：requests=%d ｜ 库里历史仍是 %d 行" % (
            st2["service"]["requests"], st2["history"]["total"]))
        out["persist"] = {"latest_id": h["items"][0]["id"],
                          "history_total": st2["history"]["total"],
                          "fresh_service_requests": st2["service"]["requests"]}
    finally:
        httpd2.shutdown()
        httpd2.server_close()

    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s" % os.path.basename(DATA_JSON))


if __name__ == "__main__":
    main()
