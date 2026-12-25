# -*- coding: utf-8 -*-
"""
day33_server.py —— 第 33 课·第 3 站：HTTP 门面（标准库 http.server，不装任何第三方库）

    浏览器 / 客户端
        │  HTTP 请求（方法 + 路径 + 头 + 体）
        ▼
    ChatHandler（本文件）           ← 管「协议」：路径对不对、方法对不对、JSON 合不合法、状态码
        │  调用 service.ask(text)
        ▼
    ChatService（day33_service）    ← 管「业务」：校验内容、调 handle、记账、兜底
        │
        ▼
    day32_assistant.handle()        ← 管「回答」：路由 + 反馈 + 办事

接口一览：
    GET  /              网页（day33_page.html）
    GET  /api/health    健康检查 {"ok": true, "service": "day33-chat", ...}
    GET  /api/stats     体检数字（请求数 / 成功 / 失败 / 平均耗时 / 最大耗时）
    POST /api/chat      请求体 {"text": "番茄还有货吗？"} → 200 {"ok": true, "reply": ...}
                        出错：400（请求不对）/ 413（太长）/ 500（后端崩了）

跑法：
    python day33_server.py --port 8765
    python day33_server.py --port 8765 --boom     # 故意让后端崩溃，用来看 500 兜底
"""
import argparse
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from day33_service import ChatService

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE_NAME = "day33-chat"
MAX_BODY = 4096                       # 请求体最大字节数（中文 1 字 3 字节 → 约 1365 字）
PAGE_PATH = os.path.join(HERE, "day33_page.html")
ACCESS_LOG = os.path.join(HERE, "服务访问.log")

access = logging.getLogger("day33.http")


def setup_access_log(path=None):
    """访问日志：谁、什么时候、访问了哪个地址、状态码、耗时、请求编号"""
    access.setLevel(logging.INFO)
    access.propagate = False
    for h in list(access.handlers):
        access.removeHandler(h)
        h.close()
    fh = logging.FileHandler(path or ACCESS_LOG, mode="a", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        "%Y-%m-%d %H:%M:%S"))
    access.addHandler(fh)


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "Day33Chat/1.0"
    service = None                    # 由 make_server 注入一个 ChatService

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        """关掉 http.server 默认往屏幕打的访问日志，改由 _log_access 写进 logger"""
        pass

    def _log_access(self, status, rid="-", note=""):
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d rid=%s %.1fms %s",
                    self.command, self.path, status, rid, ms, note)

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 必须是「字节数」，不是字数
        if allow:
            self.send_header("Allow", allow)                 # 405 时告诉对方允许什么方法
        self.end_headers()
        self.wfile.write(body)
        self._log_access(status, rid, "json")

    def _send_html(self, status, html):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self._log_access(status, "-", "html")

    def _crash(self, e):
        """HTTP 层的最后一道兜底：连处理请求的代码都崩了，也要回一个 500 JSON，别让连接裸奔"""
        access.exception("未捕获异常 %s: %s", type(e).__name__, e)
        try:
            self._send_json(500, {"ok": False, "code": "INTERNAL",
                                  "error": "服务器内部错误，已记录"})
        except Exception:
            pass

    # ---------- GET ----------
    def do_GET(self):
        self._t0 = time.perf_counter()
        try:
            path = self.path.split("?", 1)[0]
            if path == "/":
                with open(PAGE_PATH, encoding="utf-8") as f:
                    self._send_html(200, f.read())
            elif path == "/api/health":
                self._send_json(200, {"ok": True, "service": SERVICE_NAME,
                                      "requests": self.service.requests,
                                      "errors": self.service.error_count})
            elif path == "/api/stats":
                self._send_json(200, self.service.stats())
            elif path == "/api/chat":
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "/api/chat 请用 POST，不要用 GET"}, allow="POST")
            else:
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
        except Exception as e:
            self._crash(e)

    # ---------- POST ----------
    def do_POST(self):
        self._t0 = time.perf_counter()
        try:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/api/health", "/api/stats"):
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "%s 只支持 GET" % path}, allow="GET")
                return
            if path != "/api/chat":
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
                return

            # 1) 读 Content-Length（必须先知道对方要发多少字节）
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

            # 4) 交给服务层（业务校验、异常兜底都在里面）
            result = self.service.ask(obj["text"])
            status = result.pop("http_status", 200 if result["ok"] else 400)
            self._send_json(status, result, rid=result.get("rid", "-"))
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


class ChatHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # Windows 上默认的 SO_REUSEADDR 允许「两个服务绑同一个端口」还不报错（会悄悄抢流量）。
    # 关掉它：端口被占时直接报 WinError 10048，让我们第一时间发现。
    allow_reuse_address = False


def make_server(host="127.0.0.1", port=8765, service=None, access_log=None):
    """造一个服务器对象（还没开始接客）。port=0 表示「让系统挑一个空闲端口」。"""
    setup_access_log(access_log)
    svc = service or ChatService()
    handler_cls = type("BoundChatHandler", (ChatHandler,), {"service": svc})
    httpd = ChatHTTPServer((host, port), handler_cls)
    return httpd


def _boom(rid, text):
    """--boom 演示用：不管问什么都抛异常，用来看 500 兜底"""
    raise RuntimeError("模拟后端崩溃（--boom 演示用）")


def main():
    ap = argparse.ArgumentParser(description="社区团购小助手 · 网页服务")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--boom", action="store_true", help="让后端一定抛异常，演示 500 兜底")
    args = ap.parse_args()

    svc = ChatService(handler=_boom) if args.boom else ChatService()
    try:
        httpd = make_server(args.host, args.port, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (args.port, type(e).__name__, e))
        print("换个端口试试：python day33_server.py --port %d" % (args.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手 · 网页服务已启动" + ("（--boom 崩溃演示模式）" if args.boom else ""))
    print("  网页：    http://%s:%d/" % (args.host, real_port))
    print("  聊天：    POST http://%s:%d/api/chat   请求体 {\"text\": \"番茄还有货吗？\"}" % (args.host, real_port))
    print("  健康检查：GET  http://%s:%d/api/health" % (args.host, real_port))
    print("  访问日志：%s" % os.path.basename(ACCESS_LOG))
    print("  服务日志：服务日志.log")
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
