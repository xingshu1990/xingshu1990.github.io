# -*- coding: utf-8 -*-
"""
day35_flask_app.py —— 第 35 课：把同一份 ChatService 挂到 Flask 门面

对照对象：assistant34/server.py（标准库 http.server 门面）。
业务逻辑一行没改，只换「门面」：
    标准库门面：自己解析 Content-Length / UTF-8 / JSON，自己写状态码与响应头
    Flask 门面：@app.post 装饰器注册路由，request.get_json() 读请求体，jsonify 出响应

需要可选依赖：pip install -r requirements-web.txt（本机实测 Flask 3.1.3）
单独运行：python day35_flask_app.py --port 8766
"""
import sys

try:
    from flask import Flask, jsonify, request
except ImportError:
    print("本脚本需要 Flask（可选依赖）：在 code/ 下执行 pip install -r requirements-web.txt")
    raise SystemExit(2)

from assistant34.config import Config
from assistant34.service import ChatService


def create_app(config=None, service=None):
    """工厂函数：给一份配置和一份服务，造出一个 Flask 应用（测试时可注入假 handler）"""
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)

    app = Flask(__name__)
    app.json.ensure_ascii = False        # 中文原样输出，不转成 \u756a\u8304
    app.config["MAX_CONTENT_LENGTH"] = cfg.max_body   # Flask 自带的请求体上限（字节）
    app.config["SHOP_CONFIG"] = cfg
    app.config["SHOP_SERVICE"] = svc

    def err(status, code, message, allow=None):
        """统一失败形状：{ok:false, code, error}，对齐标准库门面的契约"""
        resp = jsonify({"ok": False, "code": code, "error": message})
        resp.status_code = status
        if allow:
            resp.headers["Allow"] = allow
        return resp

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True, "service": cfg.service_name,
                        "requests": svc.requests, "errors": svc.error_count})

    @app.get("/api/stats")
    def stats():
        return jsonify(svc.stats())

    @app.post("/api/chat")
    def chat():
        obj = request.get_json(silent=True)     # silent=True：不是合法 JSON 时返回 None，不抛 400
        if not isinstance(obj, dict) or "text" not in obj:
            return err(400, "BAD_REQUEST", '请求体必须是 {"text": "你要说的话"}')
        result = svc.ask(obj["text"])           # 业务校验 / 异常兜底仍全部在 ChatService 里
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return jsonify(result), status

    # ---------- 框架自己的错误也要翻译成我们的契约 ----------
    @app.errorhandler(404)
    def on_404(e):
        return err(404, "NOT_FOUND", "没有这个地址：%s" % request.path)

    @app.errorhandler(405)
    def on_405(e):
        resp = err(405, "METHOD_NOT_ALLOWED", "方法不对：%s 不支持 %s" % (request.path, request.method))
        resp.headers["Allow"] = "GET, POST"
        return resp

    @app.errorhandler(413)
    def on_413(e):
        return err(413, "TOO_LARGE", "请求体超过上限 %d 字节" % cfg.max_body)

    @app.errorhandler(500)
    def on_500(e):
        return err(500, "INTERNAL", "服务器内部错误，已记录")

    return app


if __name__ == "__main__":
    port = 8766
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    create_app().run(host="127.0.0.1", port=port, debug=False)   # 生产/演示都别开 debug
