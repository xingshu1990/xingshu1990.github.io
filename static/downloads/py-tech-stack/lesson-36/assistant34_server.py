# -*- coding: utf-8 -*-
"""
assistant34/server.py —— 第 34 课·第 3 站：HTTP 门面（从 day33_server.py 重构而来）

和第 33 课相比只改一处：所有写死的常量（端口、MAX_BODY、页面路径、访问日志路径、服务名）
全部从 Config 读；make_server 的签名从 4 个参数收成 1 个 Config + 可选的 service。

    make_server(config)            用配置起一个服务（port=0 → 系统挑空闲端口）
    make_server(config, service)   注入一个现成的 ChatService（测试常用）

接口不变：
    GET  /              网页（day33_page.html）
    GET  /api/health    健康检查 {"ok": true, "service": "assistant34", ...}
    GET  /api/stats     体检数字
    POST /api/chat      请求体 {"text": "番茄还有货吗？"} → 200 / 400 / 413 / 500

跑法（在 code/ 目录下）：
    python -m assistant34.server --port 8765
    python -m assistant34.server --port 8765 --boom
    SHOP_PORT=9000 python -m assistant34.server      # 环境变量也能改端口
"""
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import Config, parse_cli
from .service import ChatService

access = logging.getLogger("assistant34.http")


def setup_access_log(path):
    """访问日志：方法、路径、状态码、请求编号、耗时"""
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


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "Assistant34/2.0"
    service = None                    # 由 make_server 注入：一个 ChatService 实例
    config = None                     # 由 make_server 注入：一份 Config 实例

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        """关掉 http.server 默认往屏幕打的日志，改由 _log_access 写进 logger"""
        pass

    def _log_access(self, status, rid="-", note=""):
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d rid=%s %.1fms %s",
                    self.command, self.path, status, rid, ms, note)

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 字节数，不是字数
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
        """HTTP 层最后兜底：连处理请求的代码都崩了，也回一个 500 JSON"""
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
                with open(self.config.page_path, encoding="utf-8") as f:
                    self._send_html(200, f.read())
            elif path == "/api/health":
                self._send_json(200, {"ok": True, "service": self.config.service_name,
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

            # 1) 读 Content-Length（上限来自配置 max_body）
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
            if n > self.config.max_body:
                self._send_json(413, {"ok": False, "code": "TOO_LARGE",
                                      "error": "请求体 %d 字节，上限 %d 字节" % (n, self.config.max_body)})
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
    allow_reuse_address = False      # Windows 端口坑：关掉，被占直接 WinError 10048


def make_server(config=None, service=None):
    """造一个服务器对象（还没开始接客）。config.port=0 表示让系统挑空闲端口。"""
    cfg = config if config is not None else Config()
    setup_access_log(cfg.access_log)
    svc = service if service is not None else ChatService(config=cfg)
    # 用 type() 现场造一个子类，把「这一个」服务和配置挂成类属性 —— 每个服务器互相独立
    handler_cls = type("BoundChatHandler", (ChatHandler,), {"service": svc, "config": cfg})
    httpd = ChatHTTPServer((cfg.host, cfg.port), handler_cls)
    httpd.config = cfg
    httpd.service = svc
    return httpd


def _boom(rid, text):
    """--boom 演示用：不管问什么都抛异常，用来看 500 兜底"""
    raise RuntimeError("模拟后端崩溃（--boom 演示用）")


def main(argv=None):
    argv = list(os.sys.argv[1:] if argv is None else argv)
    boom = "--boom" in argv                        # --boom 不是配置项，先摘出去
    cli = parse_cli([a for a in argv if a != "--boom"])
    cfg, _trace = Config.resolve(cli=cli)          # 默认值 < 环境变量 < 命令行
    svc = ChatService(config=cfg, handler=_boom) if boom else ChatService(config=cfg)
    try:
        httpd = make_server(cfg, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (cfg.port, type(e).__name__, e))
        print("换个端口试试：python -m assistant34.server --port %d" % (cfg.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手（assistant34）已启动" + ("（--boom 崩溃演示模式）" if boom else ""))
    print("  网页：    http://%s:%d/" % (cfg.host, real_port))
    print("  聊天：    POST http://%s:%d/api/chat   请求体 {\"text\": \"番茄还有货吗？\"}" % (cfg.host, real_port))
    print("  健康检查：GET  http://%s:%d/api/health" % (cfg.host, real_port))
    print("  上限：    max_text=%d 字 / max_body=%d 字节" % (cfg.max_text, cfg.max_body))
    print("  访问日志：%s" % os.path.basename(cfg.access_log))
    print("  服务日志：%s" % os.path.basename(cfg.log_path))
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
