# -*- coding: utf-8 -*-
"""
day40_errors.py —— 第 40 课·第 8 站：21 个坑（HTTP 状态码 / 客户端用法 / 多线程 SQLite / 静默错）

分三类：
    A 客户端与协议坑：服务没起、方法不对、路径不对、JSON 不合法、缺 Content-Length、中文没 quote、data 传 dict
    B 业务校验坑：text 类型 / 空 / 太长、请求体太大、查询参数不合法
    C 不报错但结果错 / 线程坑：Content-Length 写字数、ensure_ascii 膨胀、LIKE 不转义、共享连接跨线程、端口被占

运行：python day40_errors.py
"""
import json
import os
import socket
import sqlite3
import threading
import urllib.error
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))


def 请求(port, method, path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def 裸请求(port, head_text, body_bytes=b""):
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(head_text.encode("utf-8") + body_bytes)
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
    db = day40_build.准备库(os.path.join(HERE, "报错40.db"))
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    n = 0

    def show(label, result):
        nonlocal n
        n += 1
        print("坑 %02d %s" % (n, label))
        print("     → %s" % result)

    try:
        print("=" * 72)
        print("第 40 课：21 个坑（真实复现，不是背概念）")
        print("=" * 72)

        # 01 服务没启动
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        dead_port = s.getsockname()[1]
        s.close()
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/stats" % dead_port, timeout=2)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:70])
        show("服务没启动就发请求（端口 %d）" % dead_port, msg)

        # 02 GET /ask
        st, b = 请求(port, "GET", "/ask")
        show("GET /ask（方法不对）", "%d %s %s" % (st, b["code"], b["error"]))

        # 03 POST /stats
        st, b = 请求(port, "POST", "/stats", {})
        show("POST /stats（方法不对）", "%d %s %s" % (st, b["code"], b["error"]))

        # 04 路径不存在 + 多写斜杠
        st1, b1 = 请求(port, "GET", "/nope")
        st2, b2 = 请求(port, "POST", "/ask/", {"text": "你好"})
        show("路径不存在 / 多写结尾斜杠", "/nope → %d %s；/ask/ → %d %s" % (
            st1, b1["code"], st2, b2["code"]))

        # 05 非法 JSON
        st, b = 请求(port, "POST", "/ask", raw=b"{bad")
        show("POST /ask 请求体不是合法 JSON", "%d %s %s" % (st, b["code"], b["error"]))

        # 06 缺 text
        st, b = 请求(port, "POST", "/ask", {"txt": "x"})
        show("POST /ask 缺 text 键", "%d %s %s" % (st, b["code"], b["error"]))

        # 07 text=null
        st, b = 请求(port, "POST", "/ask", {"text": None})
        show("POST /ask text 是 null（JSON 里不是字符串）", "%d %s %s" % (st, b["code"], b["error"]))

        # 08 空串
        st, b = 请求(port, "POST", "/ask", {"text": "   "})
        show("POST /ask 全是空格", "%d %s %s" % (st, b["code"], b["error"]))

        # 09 201 字
        st, b = 请求(port, "POST", "/ask", {"text": "番" * 201})
        show("POST /ask 201 字（超业务上限 200）", "%d %s %s" % (st, b["code"], b["error"]))

        # 10 超大请求体
        st, b = 请求(port, "POST", "/ask", raw=b'{"text":"' + b"a" * 5000 + b'"}')
        show("POST /ask 请求体 5011 字节（超 HTTP 上限 4096）", "%d %s %s" % (st, b["code"], b["error"]))

        # 11 缺 Content-Length
        st, b = 裸请求(port, "POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        show("POST /ask 没带 Content-Length", "%d %s %s" % (st, b["code"], b["error"]))

        # 12 Content-Length 写成了字数（中文按字算而不是字节）
        body = '{"text":"番茄"}'.encode("utf-8")
        head = "POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len('{"text":"番茄"}')
        st, b = 裸请求(port, head, body)
        show("Content-Length 写成字数 %d（实际 %d 字节，请求被截断）" % (len('{"text":"番茄"}'), len(body)),
             "%d %s %s" % (st, b["code"], b["error"][:60]))

        # 13 limit=abc
        st, b = 请求(port, "GET", "/history?limit=abc")
        show("GET /history?limit=abc", "%d %s %s" % (st, b["code"], b["error"]))

        # 14 route=nope
        st, b = 请求(port, "GET", "/history?route=nope")
        show("GET /history?route=nope", "%d %s %s" % (st, b["code"], b["error"]))

        # 15 URL 里直接写中文不 quote
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/history?q=退款" % port, timeout=5)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:70])
        show("urllib 直接把中文拼进 URL（没 quote）", msg)

        # 16 共享一条 sqlite 连接跨线程
        conn = sqlite3.connect(db)
        box = {}

        def worker():
            try:
                conn.execute("SELECT COUNT(*) FROM 留言").fetchone()
                box["r"] = "没报错？"
            except Exception as e:
                box["r"] = "%s: %s" % (type(e).__name__, str(e)[:80])
        t = threading.Thread(target=worker)
        t.start(); t.join(); conn.close()
        show("主线程创建的 sqlite 连接拿去子线程用", box["r"])

        # 17 端口被占用
        try:
            API.make_server("127.0.0.1", port, service=助手服务(db),
                            access_log=os.path.join(HERE, "服务访问40.log"))
            msg = "没报错？"
        except OSError as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:80])
        show("同一个端口再起一个服务", msg)

        # 18 urllib data 直接传 dict
        try:
            urllib.request.urlopen(urllib.request.Request(
                "http://127.0.0.1:%d/ask" % port, data={"text": "番茄"}), timeout=5)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:90])
        show("urllib data 传 dict（没先 encode 成 bytes）", msg)

        # 19 json.dumps 默认 ensure_ascii=True
        a = json.dumps({"text": "番茄还有货吗？"})
        b = json.dumps({"text": "番茄还有货吗？"}, ensure_ascii=False)
        show("json.dumps 默认 ensure_ascii=True（不报错，但体积膨胀）",
             "默认 %d 字符 / %d 字节；ensure_ascii=False %d 字符 / %d 字节" % (
                 len(a), len(a.encode("utf-8")), len(b), len(b.encode("utf-8"))))

        # 20 LIKE 不转义搜 %
        conn = sqlite3.connect(db)
        raw_like = conn.execute(
            "SELECT COUNT(*) FROM 助手历史 WHERE 输入 LIKE '%' || ? || '%'", ("%",)).fetchone()[0]
        conn.close()
        st, b = 请求(port, "GET", "/history?q=%25")
        show("LIKE 不转义就搜 %（不报错但结果错）",
             "直接拼 LIKE 返回 %d 条（全部）；接口先转义再 ESCAPE 返回 %d 条" % (raw_like, b["total"]))

        # 21 PUT /ask
        st, b = 请求(port, "PUT", "/ask", {"text": "你好"})
        show("PUT /ask（不支持的方法）", "%d %s %s" % (st, b["code"], b["error"]))

    finally:
        httpd.shutdown()
        httpd.server_close()

    print("\n共复现 %d 个坑。" % n)


if __name__ == "__main__":
    main()
