# -*- coding: utf-8 -*-
"""
day33_client.py —— 第 33 课·第 4 站：客户端验收（标准库 urllib，不装 requests）

用法（先在另一个终端起服务：python day33_server.py --port 8765）：
    python day33_client.py                 # 跑 14 条验收用例（正常 + 各种出错）
    python day33_client.py --raw "番茄还有货吗？"   # 只发一条，打印完整原始 JSON
    python day33_client.py --boom          # 额外发一条给 --boom 模式的服务，看 500 兜底

urllib 的坑：HTTP 4xx/5xx 不会抛「HTTPError 以外的普通异常」——
    urlopen 遇到 400/404/500 会抛 urllib.error.HTTPError，它本身也是个 response，可以 .read()。
"""
import argparse
import json
import sys
import urllib.error
import urllib.request


def call(method, url, payload=None, raw=None, timeout=10):
    """发一个请求 → 返回 (状态码, Content-Type, Allow, 响应体文字)。4xx/5xx 不抛，照常返回。"""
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
            return r.status, r.headers.get("Content-Type", ""), r.headers.get("Allow", ""), r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.headers.get("Allow", ""), e.read().decode("utf-8")


def brief(path, status, ctype, allow, body):
    """把响应压成一行，方便肉眼验收（时间类字段不打印，因为每次都不一样）"""
    if path == "/":
        return "text/html 长度 %d 字符，含标题：%s" % (
            len(body), "是" if "<title>社区团购小助手 · 网页版</title>" in body else "否")
    try:
        d = json.loads(body)
    except json.JSONDecodeError:
        return "非 JSON 响应：%s" % body[:60]
    if not d.get("ok", True):                     # 出错响应：统一是 code + error
        extra = " allow=%s" % allow if allow else ""
        return "code=%s error=%s%s" % (d.get("code"), d.get("error"), extra)
    if path == "/api/chat":
        reply = d["reply"] if len(d["reply"]) <= 34 else d["reply"][:34] + "…"
        return "code=%s route=%s reply=%s" % (d["code"], d.get("route"), reply)
    if path == "/api/health":
        return "service=%s requests=%d errors=%d" % (d["service"], d["requests"], d["errors"])
    if path == "/api/stats":
        return "requests=%d ok=%d errors=%d" % (d["requests"], d["ok"], d["errors"])
    return json.dumps(d, ensure_ascii=False)[:80]


def run_cases(base):
    cases = [
        ("01", "GET", "/api/health", None, None),
        ("02", "POST", "/api/chat", {"text": "番茄还有货吗？"}, None),
        ("03", "POST", "/api/chat", {"text": "苹果很新鲜，价格便宜，满意。"}, None),
        ("04", "POST", "/api/chat", {"text": ""}, None),
        ("05", "POST", "/api/chat", {"text": 123}, None),
        ("06", "POST", "/api/chat", {"content": "你好"}, None),
        ("07", "POST", "/api/chat", None, "你好".encode("utf-8")),          # 不是 JSON
        ("08", "POST", "/api/chat", None, "{\"text\":\"你好\"}".encode("gbk")),  # GBK 字节
        ("09", "POST", "/api/chat", {"text": "长" * 201}, None),              # 超长
        ("10", "GET", "/api/nope", None, None),                              # 没有的地址
        ("11", "GET", "/api/chat", None, None),                              # 方法不对
        ("12", "POST", "/api/health", {}, None),                             # 方法不对
        ("13", "GET", "/", None, None),                                      # 网页
        ("14", "GET", "/api/stats", None, None),
    ]
    for no, method, path, payload, raw in cases:
        status, ctype, allow, body = call(method, base + path, payload, raw)
        print("[%s] %-4s %-11s → HTTP %d  %s" % (no, method, path, status, brief(path, status, ctype, allow, body)))
        print("     Content-Type: %s" % ctype)


def run_boom(base):
    status, ctype, allow, body = call("POST", base + "/api/chat", {"text": "随便说点什么"})
    print("[15] POST /api/chat (--boom 模式) → HTTP %d" % status)
    print("     响应体：%s" % body)
    print("     含 Traceback？%s（堆栈只该进日志，不该给用户看）" % ("是" if "Traceback" in body else "否"))
    status2, _, _, body2 = call("GET", base + "/api/health")
    print("[16] 崩溃之后再 GET /api/health → HTTP %d  %s（服务还活着）" % (
        status2, json.loads(body2)))


def run_raw(base, text):
    status, ctype, allow, body = call("POST", base + "/api/chat", {"text": text})
    print("HTTP %d  %s" % (status, ctype))
    print(json.dumps(json.loads(body), ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser(description="第 33 课客户端验收")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--raw", default=None, help="只发这一条，打印完整 JSON")
    ap.add_argument("--boom", action="store_true", help="额外测试 500 兜底（服务需带 --boom 启动）")
    args = ap.parse_args()
    base = "http://%s:%d" % (args.host, args.port)
    try:
        if args.raw is not None:
            run_raw(base, args.raw)
        else:
            run_cases(base)
            if args.boom:
                run_boom(base)
    except urllib.error.URLError as e:
        print("连不上 %s：%s" % (base, e.reason))
        print("请先在另一个终端运行：python day33_server.py --port %d" % args.port)
        sys.exit(1)


if __name__ == "__main__":
    main()
