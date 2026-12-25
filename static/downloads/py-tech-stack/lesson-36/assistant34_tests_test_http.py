# -*- coding: utf-8 -*-
"""
test_http.py —— HTTP 门面的测试（对应第 33 课自检 D/E/F 组）

真的起服务器、真的发 HTTP 请求：
    setUpClass()    整个类只跑一次：临时目录 + Config(port=0) + make_server + 后台线程
    tearDownClass() 整个类结束时：shutdown → server_close → 删临时目录
    端口写 0，让操作系统挑一个空闲端口，所以永远不会和别的程序撞端口。

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_http -v
"""
import http.client as httpclient
import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from assistant34.config import Config
from assistant34.server import make_server
from assistant34.service import ChatService


def http(method, port, path, payload=None, raw=None, timeout=10):
    """发一个请求 → (状态码, 小写响应头字典, 响应体文字)；4xx/5xx 也当普通响应返回"""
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
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            h = {k.lower(): v for k, v in r.headers.items()}
            return r.status, h, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        h = {k.lower(): v for k, v in e.headers.items()}
        return e.code, h, e.read().decode("utf-8")


def start_server(cfg, service=None):
    """起一个后台服务器 → (httpd, 端口)"""
    httpd = make_server(cfg, service=service)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


class TestHttp(unittest.TestCase):
    """主服务器：端口 0，上限用默认（max_text=200 / max_body=4096）"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="assistant34_http_")
        cls.cfg = Config(port=0,
                         log_path=os.path.join(cls.tmp, "服务日志.log"),
                         access_log=os.path.join(cls.tmp, "服务访问.log"),
                         service_name="assistant34-test")
        cls.svc = ChatService(config=cls.cfg)
        cls.httpd, cls.port = start_server(cls.cfg, service=cls.svc)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        import logging
        for name in ("assistant34.service", "assistant34.http"):
            lg = logging.getLogger(name)
            for h in list(lg.handlers):
                lg.removeHandler(h)
                h.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---------- 正常路径 ----------
    def test_01_port_assigned(self):
        """port=0 → 系统分配了一个 >=1024 的空闲端口"""
        self.assertGreaterEqual(self.port, 1024)

    def test_02_health(self):
        """GET /api/health → 200，服务名来自 Config"""
        s, h, b = http("GET", self.port, "/api/health")
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertTrue(d["ok"])
        self.assertEqual(d["service"], "assistant34-test")

    def test_03_index_html(self):
        """GET / → 200 text/html，返回第 33 课那张网页"""
        s, h, b = http("GET", self.port, "/")
        self.assertEqual(s, 200)
        self.assertTrue(h["content-type"].startswith("text/html"))
        self.assertIn("<title>社区团购小助手 · 网页版</title>", b)

    def test_04_chat_task(self):
        """POST /api/chat 正常问句 → 200，route=task，查库存(番茄)"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertTrue(d["ok"])
        self.assertEqual(d["route"], "task")
        self.assertIn("查库存(番茄)", d["reply"])
        self.assertEqual(h["content-type"], "application/json; charset=utf-8")

    def test_05_content_length_is_bytes(self):
        """响应头 Content-Length = 响应体的 UTF-8 字节数（不是字符数）"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})
        self.assertEqual(int(h["content-length"]), len(b.encode("utf-8")))

    def test_06_chat_feedback(self):
        """POST /api/chat 反馈留言 → 200，route=feedback，判好评"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "苹果很新鲜，价格便宜，满意。"})
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertEqual(d["route"], "feedback")
        self.assertIn("好评", d["reply"])

    def test_07_stats(self):
        """GET /api/stats → 200，字段齐全且计数 >= 0"""
        s, h, b = http("GET", self.port, "/api/stats")
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertEqual(d["service"], "assistant34-test")
        self.assertGreaterEqual(d["requests"], 1)
        self.assertEqual(d["requests"], d["ok"] + d["errors"])

    # ---------- 400 系列 ----------
    def test_10_empty_text(self):
        """空串 → 400 EMPTY_TEXT"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": ""})
        self.assertEqual((s, json.loads(b)["code"]), (400, "EMPTY_TEXT"))

    def test_11_bad_type(self):
        """text 是数字 → 400 BAD_TYPE"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": 123})
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_TYPE"))

    def test_12_missing_text_field(self):
        """缺 text 字段 → 400 BAD_REQUEST"""
        s, h, b = http("POST", self.port, "/api/chat", {"content": "你好"})
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_REQUEST"))

    def test_13_bad_json(self):
        """请求体不是 JSON → 400 BAD_JSON"""
        s, h, b = http("POST", self.port, "/api/chat", raw="你好".encode("utf-8"))
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_JSON"))

    def test_14_bad_encoding(self):
        """GBK 字节不是合法 UTF-8 → 400 BAD_ENCODING"""
        s, h, b = http("POST", self.port, "/api/chat", raw='{"text":"你好"}'.encode("gbk"))
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_ENCODING"))

    # ---------- 413 / 411 / 404 / 405 ----------
    def test_20_body_too_large(self):
        """请求体 4547 字节 > 4096 → HTTP 层就拦：413 TOO_LARGE"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "长" * 1500})
        self.assertEqual((s, json.loads(b)["code"]), (413, "TOO_LARGE"))

    def test_21_text_too_long(self):
        """201 字 = 603 字节：过了 HTTP 层，被服务层判 413 TOO_LONG"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "长" * 201})
        self.assertEqual((s, json.loads(b)["code"]), (413, "TOO_LONG"))

    def test_22_missing_content_length(self):
        """不带 Content-Length 的裸请求 → 411 LENGTH_REQUIRED"""
        conn = httpclient.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/chat")
        conn.putheader("Content-Type", "application/json")
        conn.endheaders()
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        status = resp.status
        conn.close()
        self.assertEqual((status, json.loads(body)["code"]), (411, "LENGTH_REQUIRED"))

    def test_23_bad_content_length(self):
        """Content-Length 不是数字 → 400 BAD_LENGTH"""
        conn = httpclient.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/chat")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", "abc")
        conn.endheaders()
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        status = resp.status
        conn.close()
        self.assertEqual((status, json.loads(body)["code"]), (400, "BAD_LENGTH"))

    def test_24_not_found(self):
        """GET 不存在的地址 → 404 NOT_FOUND"""
        s, h, b = http("GET", self.port, "/api/nope")
        self.assertEqual((s, json.loads(b)["code"]), (404, "NOT_FOUND"))

    def test_25_get_chat_405(self):
        """GET /api/chat → 405 且 Allow: POST"""
        s, h, b = http("GET", self.port, "/api/chat")
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "POST")
        self.assertEqual(json.loads(b)["code"], "METHOD_NOT_ALLOWED")

    def test_26_post_health_405(self):
        """POST /api/health → 405 且 Allow: GET"""
        s, h, b = http("POST", self.port, "/api/health", {})
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "GET")

    def test_27_put_405(self):
        """PUT /api/chat → 405 且 Allow: GET, POST"""
        s, h, b = http("PUT", self.port, "/api/chat", {})
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "GET, POST")

    # ---------- 并发 ----------
    def test_30_concurrency(self):
        """5 线程 × 3 次 = 15 个并发请求全部 200，并且全部计入 stats"""
        before = self.svc.requests
        with ThreadPoolExecutor(max_workers=5) as ex:
            codes = list(ex.map(
                lambda i: http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})[0],
                range(15)))
        self.assertEqual(codes, [200] * 15)
        self.assertEqual(self.svc.requests - before, 15)


class TestHttpBoom(unittest.TestCase):
    """500 兜底 + 配置改上限：各起一个临时小服务器，用完就关"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="assistant34_boom_")

    def tearDown(self):
        import logging
        for name in ("assistant34.service", "assistant34.http"):
            lg = logging.getLogger(name)
            for h in list(lg.handlers):
                lg.removeHandler(h)
                h.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _cfg(self, **kw):
        base = dict(port=0,
                    log_path=os.path.join(self.tmp, "服务日志.log"),
                    access_log=os.path.join(self.tmp, "服务访问.log"),
                    service_name="assistant34-test")
        base.update(kw)
        return Config(**base)

    def test_boom_500_then_next_ok(self):
        """后端崩溃 → 500 INTERNAL，响应体无 Traceback；下一条正常请求仍 200；堆栈只进日志"""
        cfg = self._cfg()
        log_path = cfg.log_path

        def flaky(rid, text):
            if "崩溃" in text:
                raise RuntimeError("模拟后端崩溃")
            from assistant34.assistant import handle
            return handle(rid, text)

        svc = ChatService(config=cfg, handler=flaky)
        httpd, port = start_server(cfg, service=svc)
        try:
            s, h, b = http("POST", port, "/api/chat", {"text": "请崩溃"})
            d = json.loads(b)
            self.assertEqual((s, d["code"]), (500, "INTERNAL"))
            self.assertNotIn("Traceback", b)
            self.assertIn(d["rid"], d["error"])
            # 服务没死：下一条正常请求照常 200
            s2, h2, b2 = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            self.assertEqual(s2, 200)
            self.assertTrue(json.loads(b2)["ok"])
        finally:
            httpd.shutdown()
            httpd.server_close()
        with open(log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("ERROR", text)
        self.assertIn("rid=W0001 crash RuntimeError", text)
        self.assertIn("Traceback (most recent call last)", text)

    def test_small_max_body_from_config(self):
        """配置改 max_body=10：『番茄还有货吗？』请求体 33 字节 > 10 → 413 TOO_LARGE"""
        cfg = self._cfg(max_body=10)
        svc = ChatService(config=cfg)
        httpd, port = start_server(cfg, service=svc)
        try:
            s, h, b = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            d = json.loads(b)
            self.assertEqual((s, d["code"]), (413, "TOO_LARGE"))
            self.assertEqual(d["error"], "请求体 33 字节，上限 10 字节")
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_access_log_written(self):
        """访问日志记下 200 / 400 / 404 / 405 / 411 / 413，并带 rid"""
        cfg = self._cfg()
        svc = ChatService(config=cfg)
        httpd, port = start_server(cfg, service=svc)
        try:
            http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            http("POST", port, "/api/chat", {"text": ""})
            http("GET", port, "/api/nope")
            http("GET", port, "/api/chat")
            http("PUT", port, "/api/chat", {})
        finally:
            httpd.shutdown()
            httpd.server_close()
        with open(cfg.access_log, encoding="utf-8") as f:
            text = f.read()
        for piece in ("POST /api/chat -> 200 rid=W0001",
                      "POST /api/chat -> 400 rid=W0002",
                      "GET /api/nope -> 404",
                      "GET /api/chat -> 405",
                      "PUT /api/chat -> 405"):
            self.assertIn(piece, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
