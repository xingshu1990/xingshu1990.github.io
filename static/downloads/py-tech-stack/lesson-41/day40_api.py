# -*- coding: utf-8 -*-
"""
day40_api.py —— 第 40 课·第 3 站：HTTP 门面（标准库 http.server，零第三方依赖）

复用第 33/34/35 课的门面写法（BaseHTTPRequestHandler + ThreadingHTTPServer + 注入 service），
但接口换成第 40 课综合项目的三张「窗口」：

    POST /ask       请求体 {"text": "番茄还有货吗？", "id": "可选"}  → 200 / 400 / 413 / 500
    GET  /history   ?limit=10&offset=0&route=task&q=退款            → 200 / 400
    GET  /stats     体检报告（留言库 + 历史表 + 服务自身计数）        → 200

分层（和上一课一样，一层只管一件事）：
    HTTP 层（本文件）  ：路径、方法、Content-Length、JSON 合法性、状态码、访问日志
    业务层（day40_service）：校验 text、调 handle()、写库、查库、统计
    小助手（assistant34.handle）与仓库（day39_store / 第 39 课 SQL）

跑法：
    python day40_api.py --port 8765
    python day40_api.py --port 0            # 让系统挑空闲端口（测试常用）
"""
import argparse
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from day40_service import APIError, 助手服务, 历史默认条数, 历史最大条数

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE_NAME = "day40-api"
MAX_BODY = 4096                 # 请求体上限：4096 字节（中文 1 字 3 字节 → 约 1365 字）
ACCESS_LOG = os.path.join(HERE, "服务访问40.log")

access = logging.getLogger("day40.http")


def setup_access_log(path):
    """访问日志：时间 | 级别 | 记录器 | 方法 路径 -> 状态码 id=… 耗时ms"""
    access.setLevel(logging.INFO)
    access.propagate = False
    for h in list(access.handlers):
        access.removeHandler(h)
        h.close()
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    fh = logging.FileHandler(path, mode="a", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        "%Y-%m-%d %H:%M:%S"))
    access.addHandler(fh)


class APIHandler(BaseHTTPRequestHandler):
    server_version = "Day40API/1.0"
    service = None              # 由 make_server 注入一个 助手服务 实例

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        pass                    # 关掉默认往屏幕打的日志，改由 _send_json 写访问日志

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 字节数，不是字数
        if allow:
            self.send_header("Allow", allow)
        self.end_headers()
        self.wfile.write(body)
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d id=%s %.1fms", self.command, self.path, status, rid, ms)

    def _query(self):
        """把 ?limit=3&route=task&q=退款 解析成普通字典（值取列表最后一个）。"""
        qs = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        return {k: v[-1] for k, v in qs.items()}

    def _int_param(self, q, name, default, lo, hi=None):
        """把查询参数转成整数：缺省用 default；不是整数或 < lo → 400；> hi 封顶。"""
        raw = q.get(name)
        if raw is None or raw == "":
            return default
        try:
            val = int(raw)
        except ValueError:
            raise APIError(400, "BAD_QUERY", "%s 必须是整数，收到 %r" % (name, raw))
        if val < lo:
            raise APIError(400, "BAD_QUERY", "%s 不能小于 %d，收到 %d" % (name, lo, val))
        if hi is not None and val > hi:
            val = hi
        return val

    # ---------- GET ----------
    def do_GET(self):
        self._t0 = time.perf_counter()
        try:
            path = urlsplit(self.path).path
            if path == "/history":
                q = self._query()
                limit = self._int_param(q, "limit", 历史默认条数, 1, 历史最大条数)
                offset = self._int_param(q, "offset", 0, 0)
                route = q.get("route") or None
                kw = q.get("q")
                status, body = self.service.history(limit=limit, offset=offset, route=route, q=kw)
                self._send_json(status, body)
            elif path == "/stats":
                self._send_json(200, self.service.stats())
            elif path == "/ask":
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "/ask 请用 POST，不要用 GET"}, allow="POST")
            else:
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
        except APIError as e:
            self._send_json(e.http_status, {"ok": False, "code": e.code, "error": e.message})
        except Exception as e:
            self._crash(e)

    # ---------- POST ----------
    def do_POST(self):
        self._t0 = time.perf_counter()
        try:
            path = urlsplit(self.path).path
            if path in ("/history", "/stats"):
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "%s 只支持 GET" % path}, allow="GET")
                return
            if path != "/ask":
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
                return

            # 1) 先看 Content-Length：没有它不知道要读多少字节；太大直接拒绝，不读进内存
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                self._send_json(411, {"ok": False, "code": "LENGTH_REQUIRED",
                                      "error": "请求头缺少 Content-Length"})
                return
            try:
                n = int(raw_len)
            except ValueError:
                self._send_json(400, {"ok": False, "code": "BAD_LENGTH",
                                      "error": "Content-Length 不是数字：%r" % raw_len})
                return
            if n < 0:
                self._send_json(400, {"ok": False, "code": "BAD_LENGTH",
                                      "error": "Content-Length 不能是负数"})
                return
            if n > MAX_BODY:
                self._send_json(413, {"ok": False, "code": "TOO_LARGE",
                                      "error": "请求体 %d 字节，上限 %d 字节" % (n, MAX_BODY)})
                return
            raw = self.rfile.read(n) if n > 0 else b""

            # 2) 字节 → 文字（UTF-8）
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as e:
                self._send_json(400, {"ok": False, "code": "BAD_ENCODING",
                                      "error": "请求体不是 UTF-8：%s" % e.reason})
                return

            # 3) 文字 → JSON 对象
            try:
                obj = json.loads(text) if text.strip() else None
            except json.JSONDecodeError as e:
                self._send_json(400, {"ok": False, "code": "BAD_JSON",
                                      "error": "请求体不是合法 JSON：%s" % e.msg})
                return
            if not isinstance(obj, dict) or "text" not in obj:
                self._send_json(400, {"ok": False, "code": "BAD_REQUEST",
                                      "error": "请求体必须是 {\"text\": \"你要说的话\"}"})
                return
            mid = obj.get("id")
            if mid is not None and (not isinstance(mid, str) or not mid.strip() or len(mid) > 32):
                self._send_json(400, {"ok": False, "code": "BAD_REQUEST",
                                      "error": "id 必须是不超过 32 个字符的非空字符串"})
                return

            # 4) 交给业务层：校验、调 handle、落库、统计都在里面
            status, body = self.service.ask(obj["text"], mid.strip() if mid else None)
            self._send_json(status, body, rid=body.get("id", "-"))
        except Exception as e:
            self._crash(e)

    # ---------- 其他方法 ----------
    def _method_not_allowed(self):
        self._t0 = time.perf_counter()
        self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                              "error": "只支持 GET 和 POST"}, allow="GET, POST")

    def do_PUT(self):
        self._method_not_allowed()

    def do_DELETE(self):
        self._method_not_allowed()

    def do_PATCH(self):
        self._method_not_allowed()

    def _crash(self, e):
        """HTTP 层最后兜底：连处理代码都崩了，也回一个 500 JSON"""
        access.exception("未捕获异常 %s: %s", type(e).__name__, e)
        try:
            self._send_json(500, {"ok": False, "code": "INTERNAL",
                                  "error": "服务器内部错误，已记录"})
        except Exception:
            pass


class APIHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False     # Windows 坑：被占端口直接报错，别悄悄绑两个


def make_server(host="127.0.0.1", port=8765, service=None, access_log=None):
    """造一个服务器对象（还没开始接客）。port=0 表示让系统挑空闲端口。"""
    setup_access_log(access_log or ACCESS_LOG)
    svc = service if service is not None else 助手服务(os.path.join(HERE, "留言库40.db"))
    handler_cls = type("BoundAPIHandler", (APIHandler,), {"service": svc})
    httpd = APIHTTPServer((host, port), handler_cls)
    httpd.service = svc
    return httpd


def main():
    ap = argparse.ArgumentParser(description="社区团购小助手 · 留言 API")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--db", default=os.path.join(HERE, "留言库40.db"))
    args = ap.parse_args()

    svc = 助手服务(args.db)
    try:
        httpd = make_server(args.host, args.port, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (args.port, type(e).__name__, e))
        print("换个端口试试：python day40_api.py --port %d" % (args.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手 · 留言 API 已启动")
    print("  提问：POST http://%s:%d/ask     请求体 {\"text\": \"番茄还有货吗？\"}" % (args.host, real_port))
    print("  历史：GET  http://%s:%d/history?limit=5&route=task&q=退款" % (args.host, real_port))
    print("  体检：GET  http://%s:%d/stats" % (args.host, real_port))
    print("  数据库：%s" % os.path.basename(args.db))
    print("  访问日志：%s" % os.path.basename(ACCESS_LOG))
    print("  按 Ctrl+C 停止", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，正在停止…")
    finally:
        httpd.server_close()
        print("已停止")


if __name__ == "__main__":
    main()
