# -*- coding: utf-8 -*-
"""
day33_check.py —— 第 33 课自检：异常语法 + 日志 + 服务层 + HTTP 接口 + 500 兜底 + 并发

跑法：python day33_check.py
它会真的起两个服务（端口 0 = 让系统挑空闲端口），用真 HTTP 请求去敲，不是纸上谈兵。
"""
import http.client as httpclient
import io
import json
import logging
import os
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import day33_client as CLI
import day33_server as SRV
import day33_service as S

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append((name, ok))
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", name,
                         ("  → " + str(detail)) if (detail != "" and not ok) else ""))


def http(method, port, path, payload=None, raw=None, timeout=10):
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


# ============================================================
# A. 异常语法（6 项）
# ============================================================
print("== A. 异常语法 ==")
check("A1 JSONDecodeError 是 ValueError 的子类", issubclass(json.JSONDecodeError, ValueError))
check("A2 ServiceError 是 Exception 的子类", issubclass(S.ServiceError, Exception))
e = S.ServiceError("TOO_LONG", "消息太长", 413)
check("A3 自定义异常带 code / http_status / str(e)", (e.code, e.http_status, str(e)) == ("TOO_LONG", 413, "消息太长"))

order = []


def trace(fail):
    try:
        order.append("try")
        if fail:
            raise ValueError("x")
    except ValueError:
        order.append("except")
    else:
        order.append("else")
    finally:
        order.append("finally")


trace(False)
o1 = list(order)
order.clear()
trace(True)
o2 = list(order)
check("A4 不出错走 try→else→finally", o1 == ["try", "else", "finally"], o1)
check("A5 出错走 try→except→finally", o2 == ["try", "except", "finally"], o2)


def _chain():
    try:
        json.loads("{bad")
    except json.JSONDecodeError as ex:
        raise ValueError("配置不是合法 JSON") from ex


try:
    _chain()
except ValueError as ex:
    check("A6 raise from 保留真凶 __cause__", isinstance(ex.__cause__, json.JSONDecodeError))
else:
    check("A6 raise from 保留真凶 __cause__", False)


# ============================================================
# B. 日志（5 项）
# ============================================================
print("== B. 日志 ==")
lv = [logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL]
check("B1 五个级别数值 10/20/30/40/50", lv == [10, 20, 30, 40, 50], lv)
check("B2 getLevelName(30) == WARNING", logging.getLevelName(30) == "WARNING")

buf = io.StringIO()
tl = logging.getLogger("day33_check.filter")
tl.setLevel(logging.WARNING)
tl.propagate = False
h = logging.StreamHandler(buf)
h.setFormatter(logging.Formatter("%(levelname)s:%(message)s"))
tl.addHandler(h)
tl.debug("d")
tl.info("i")
tl.warning("w")
tl.error("e")
tl.critical("c")
tl.removeHandler(h)
lines = buf.getvalue().strip().split("\n")
check("B3 门槛 WARNING 时 5 条只出 3 条", len(lines) == 3 and lines[0] == "WARNING:w", lines)

# ============================================================
# C. 服务层（13 项）
# ============================================================
print("== C. 服务层 ==")
tmp = tempfile.mkdtemp(prefix="day33_check_")
svc_log = os.path.join(tmp, "服务日志.log")
svc = S.ChatService(log_path=svc_log)
check("C1 ChatService 给 day33.service 挂上 FileHandler",
      logging.getLogger("day33.service").level == logging.INFO
      and len(logging.getLogger("day33.service").handlers) == 1
      and isinstance(logging.getLogger("day33.service").handlers[0], logging.FileHandler))

r1 = svc.ask("番茄还有货吗？")
check("C2 正常问句 ok=True route=task", r1["ok"] and r1["code"] == "OK" and r1["route"] == "task", r1)
check("C3 reply 含「查库存(番茄)」", "查库存(番茄)" in r1["reply"], r1["reply"])
check("C4 响应字段齐全", {"ok", "rid", "code", "route", "intent", "reply", "elapsed_ms"} <= set(r1), sorted(r1))
check("C5 第一单编号 W0001", r1["rid"] == "W0001", r1["rid"])
check("C6 耗时是 >= 0 的数字", isinstance(r1["elapsed_ms"], (int, float)) and r1["elapsed_ms"] >= 0)

r2 = svc.ask("")
check("C7 空串 → EMPTY_TEXT 400", (not r2["ok"]) and r2["code"] == "EMPTY_TEXT" and r2["http_status"] == 400, r2)
r3 = svc.ask("   ")
check("C8 全空格 → EMPTY_TEXT（先 strip 再判）", r3["code"] == "EMPTY_TEXT", r3)
r4 = svc.ask(123)
check("C9 数字 123 → BAD_TYPE 400（不让 AttributeError 漏出去）", r4["code"] == "BAD_TYPE" and r4["http_status"] == 400, r4)
r5 = svc.ask(None)
check("C10 None → BAD_TYPE（边界先拦）", r5["code"] == "BAD_TYPE", r5)
r6 = svc.ask("长" * 200)
check("C11 正好 200 字 → 放行", r6["ok"] is True, r6)
r7 = svc.ask("长" * 201)
check("C12 201 字 → TOO_LONG 413", r7["code"] == "TOO_LONG" and r7["http_status"] == 413, r7)


def boom(rid, text):
    raise RuntimeError("模拟后端崩溃")


svc_boom = S.ChatService(handler=boom, log_path=os.path.join(tmp, "服务日志_boom.log"))
r8 = svc_boom.ask("随便说点什么")
check("C13 后端抛异常 → INTERNAL 500，不把堆栈给用户",
      r8["code"] == "INTERNAL" and r8["http_status"] == 500
      and "Traceback" not in r8["error"] and r8["rid"] in r8["error"], r8)
st = svc.stats()
check("C14 stats 计数：requests=7 ok=2 errors=5", (st["requests"], st["ok"], st["errors"]) == (7, 2, 5), st)

log_text = open(svc_log, encoding="utf-8").read()
check("C15 服务日志：成功记 INFO 带 route 与 rid", "INFO" in log_text and "rid=W0001 ok route=task intent=stock_check" in log_text)
check("C16 服务日志：被拒记 WARNING 带错误码", "WARNING" in log_text and "rid=W0003 fail code=EMPTY_TEXT http=400" in log_text)
boom_log = open(svc_boom.log_path, encoding="utf-8").read()
check("C17 服务日志：崩溃记 ERROR 且带 Traceback（只进日志）",
      "ERROR" in boom_log and "rid=W0001 crash RuntimeError: 模拟后端崩溃" in boom_log
      and "Traceback (most recent call last)" in boom_log)
check("C18 服务日志一共 7 条 rid 记录（一单一条，崩溃那单记在它自己的日志里）",
      log_text.count("rid=W000") == 7 and boom_log.count("rid=W000") == 1, log_text.count("rid=W000"))

# ============================================================
# D. HTTP 层（真实服务器，端口 0）
# ============================================================
print("== D. HTTP 层 ==")
svc2_log = os.path.join(tmp, "服务日志2.log")
acc_log = os.path.join(tmp, "服务访问.log")
svc2 = S.ChatService(log_path=svc2_log)
srv = SRV.make_server("127.0.0.1", 0, service=svc2, access_log=acc_log)
port = srv.server_address[1]
th = threading.Thread(target=srv.serve_forever, daemon=True)
th.start()

check("D1 端口 0 → 系统分配了一个 >=1024 的空闲端口", port >= 1024, port)

s, h, b = http("GET", port, "/api/health")
d = json.loads(b)
check("D2 GET /api/health → 200 且 service=day33-chat", s == 200 and d["service"] == "day33-chat", (s, b))

s, h, b = http("GET", port, "/")
check("D3 GET / → 200 text/html，含网页标题", s == 200 and h["content-type"].startswith("text/html") and "<title>社区团购小助手 · 网页版</title>" in b, (s, h.get("content-type")))

s, h, b = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
d = json.loads(b)
check("D4 POST /api/chat 正常 → 200 route=task", s == 200 and d["ok"] and d["route"] == "task" and "查库存(番茄)" in d["reply"], (s, b))
check("D5 JSON 响应 Content-Type 带 charset=utf-8", h["content-type"] == "application/json; charset=utf-8", h["content-type"])
check("D6 Content-Length 是字节数（= 响应体的 UTF-8 字节长）", int(h["content-length"]) == len(b.encode("utf-8")), (h["content-length"], len(b.encode("utf-8"))))

s, h, b = http("POST", port, "/api/chat", {"text": "苹果很新鲜，价格便宜，满意。"})
d = json.loads(b)
check("D7 反馈留言 → 200 route=feedback", s == 200 and d["route"] == "feedback" and "好评" in d["reply"], (s, b))

s, h, b = http("POST", port, "/api/chat", {"text": ""})
check("D8 空串 → HTTP 400 EMPTY_TEXT", s == 400 and json.loads(b)["code"] == "EMPTY_TEXT", (s, b))
s, h, b = http("POST", port, "/api/chat", {"text": 123})
check("D9 数字 text → HTTP 400 BAD_TYPE", s == 400 and json.loads(b)["code"] == "BAD_TYPE", (s, b))
s, h, b = http("POST", port, "/api/chat", {"content": "你好"})
check("D10 缺 text 字段 → HTTP 400 BAD_REQUEST", s == 400 and json.loads(b)["code"] == "BAD_REQUEST", (s, b))
s, h, b = http("POST", port, "/api/chat", raw="你好".encode("utf-8"))
check("D11 请求体不是 JSON → HTTP 400 BAD_JSON", s == 400 and json.loads(b)["code"] == "BAD_JSON", (s, b))
s, h, b = http("POST", port, "/api/chat", raw="{\"text\":\"你好\"}".encode("gbk"))
check("D12 GBK 字节 → HTTP 400 BAD_ENCODING", s == 400 and json.loads(b)["code"] == "BAD_ENCODING", (s, b))
s, h, b = http("POST", port, "/api/chat", {"text": "长" * 1500})
check("D13 请求体 4547 字节 > 4096 → HTTP 413 TOO_LARGE（HTTP 层拦）", s == 413 and json.loads(b)["code"] == "TOO_LARGE", (s, b))
s, h, b = http("POST", port, "/api/chat", {"text": "长" * 201})
check("D14 201 字（603 字节）→ 过了 HTTP 层，被服务层判 413 TOO_LONG", s == 413 and json.loads(b)["code"] == "TOO_LONG", (s, b))
s, h, b = http("GET", port, "/api/nope")
check("D15 GET 不存在的地址 → 404 NOT_FOUND", s == 404 and json.loads(b)["code"] == "NOT_FOUND", (s, b))
s, h, b = http("GET", port, "/api/chat")
check("D16 GET /api/chat → 405 且 Allow: POST", s == 405 and h.get("allow") == "POST" and json.loads(b)["code"] == "METHOD_NOT_ALLOWED", (s, h.get("allow")))
s, h, b = http("POST", port, "/api/health", {})
check("D17 POST /api/health → 405 且 Allow: GET", s == 405 and h.get("allow") == "GET", (s, h.get("allow")))
s, h, b = http("PUT", port, "/api/chat", {})
check("D18 PUT /api/chat → 405 且 Allow: GET, POST", s == 405 and h.get("allow") == "GET, POST", (s, h.get("allow")))

# 不带 Content-Length 的裸请求 → 411
conn = httpclient.HTTPConnection("127.0.0.1", port, timeout=5)
conn.putrequest("POST", "/api/chat")
conn.putheader("Content-Type", "application/json")
conn.endheaders()
resp = conn.getresponse()
b411 = resp.read().decode("utf-8")
st411 = resp.status
conn.close()
check("D19 不带 Content-Length → 411 LENGTH_REQUIRED", st411 == 411 and json.loads(b411)["code"] == "LENGTH_REQUIRED", (st411, b411))

s, h, b = http("GET", port, "/api/stats")
d = json.loads(b)
check("D20 /api/stats：requests=5 ok=2 errors=3（HTTP 层拦下的 4 单不进服务层）",
      (d["requests"], d["ok"], d["errors"]) == (5, 2, 3), d)

acc_text = open(acc_log, encoding="utf-8").read()
check("D21 访问日志记了 200/400/404/405/411/413 且带 rid",
      all(x in acc_text for x in ["GET / -> 200", "POST /api/chat -> 400 rid=W0003", "GET /api/nope -> 404",
                                  "GET /api/chat -> 405", "PUT /api/chat -> 405", "-> 411", "-> 413"]))

# ============================================================
# E. 500 兜底：一条坏请求打不垮服务
# ============================================================
print("== E. 500 兜底 ==")
svc3_log = os.path.join(tmp, "服务日志3.log")


def flaky(rid, text):
    if "崩溃" in text:
        raise RuntimeError("模拟后端崩溃")
    import day32_assistant as A
    return A.handle(rid, text)


svc3 = S.ChatService(handler=flaky, log_path=svc3_log)
srv3 = SRV.make_server("127.0.0.1", 0, service=svc3, access_log=os.path.join(tmp, "访问3.log"))
port3 = srv3.server_address[1]
threading.Thread(target=srv3.serve_forever, daemon=True).start()

s, h, b = http("POST", port3, "/api/chat", {"text": "请崩溃"})
d = json.loads(b)
check("E1 后端崩溃 → HTTP 500 INTERNAL", s == 500 and d["code"] == "INTERNAL", (s, b))
check("E2 500 响应体不含 Traceback、只留请求编号", "Traceback" not in b and d["rid"] in d["error"], b)
s, h, b = http("POST", port3, "/api/chat", {"text": "番茄还有货吗？"})
check("E3 崩溃之后下一条正常请求仍 200（服务没死）", s == 200 and json.loads(b)["ok"], (s, b))
log3 = open(svc3_log, encoding="utf-8").read()
check("E4 崩溃堆栈只进日志（ERROR + Traceback + rid=W0001）",
      "ERROR" in log3 and "rid=W0001 crash RuntimeError" in log3 and "Traceback (most recent call last)" in log3)

# ============================================================
# F. 并发（ThreadingHTTPServer）
# ============================================================
print("== F. 并发 ==")
before = svc2.requests
with ThreadPoolExecutor(max_workers=5) as ex:
    res = list(ex.map(lambda i: http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})[0], range(15)))
check("F1 5 线程 × 3 次 = 15 个并发请求全部 200", res == [200] * 15, res)
check("F2 并发 15 单全部计入 stats", svc2.requests - before == 15, svc2.requests - before)

# ============================================================
# G. 客户端函数
# ============================================================
print("== G. 客户端 ==")
st, ct, al, body = CLI.call("GET", "http://127.0.0.1:%d/api/nope" % port)
check("G1 客户端把 404 当普通响应返回（HTTPError 也是 response）", st == 404 and json.loads(body)["code"] == "NOT_FOUND", (st, body))

srv.shutdown()
srv.server_close()
srv3.shutdown()
srv3.server_close()
shutil.rmtree(tmp, ignore_errors=True)

ok = sum(1 for _, c in RESULTS if c)
print("-" * 46)
print("自检结果：%d / %d 项通过" % (ok, len(RESULTS)))
if ok != len(RESULTS):
    print("失败项：", [n for n, c in RESULTS if not c])
    raise SystemExit(1)
