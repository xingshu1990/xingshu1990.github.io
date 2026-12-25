# -*- coding: utf-8 -*-
"""
day35_fastapi_app.py —— 第 35 课：把同一份 ChatService 挂到 FastAPI 门面

和 Flask 门面相比，多了两样东西：
    ① 请求体用 Pydantic 模型声明（ChatIn：text 必须是字符串）→ 自动校验、自动生成接口文档
    ② 异步服务器 ASGI（uvicorn），不是 WSGI

代价也要讲清楚：
    FastAPI 默认的错误形状是 {"detail": [...]}，状态码 422，和我们 README 里写的契约不一致。
    想对齐契约，必须自己注册 exception_handler 把 422 / 404 / 405 翻译回来。

需要可选依赖：pip install -r requirements-web.txt（本机实测 FastAPI 0.168.3 + uvicorn 0.58.0）
单独运行：python day35_fastapi_app.py --port 8767
"""
import sys

try:
    from fastapi import FastAPI, Request
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
    from starlette.exceptions import HTTPException as StarletteHTTPException
except ImportError:
    print("本脚本需要 FastAPI / uvicorn（可选依赖）：在 code/ 下执行 pip install -r requirements-web.txt")
    raise SystemExit(2)

from assistant34 import __version__
from assistant34.config import Config
from assistant34.service import ChatService


class ChatIn(BaseModel):
    """请求体模型：FastAPI 会拿它做校验，也会拿它生成 /docs 里的接口说明"""
    text: str


def create_app(config=None, service=None):
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)

    app = FastAPI(title="assistant34 · FastAPI 门面", version=__version__)
    app.state.config = cfg
    app.state.service = svc

    def err(status, code, message, allow=None):
        resp = JSONResponse(status_code=status,
                            content={"ok": False, "code": code, "error": message})
        if allow:
            resp.headers["Allow"] = allow
        return resp

    # ---------- 把框架默认错误翻译成我们的契约 ----------
    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, exc: RequestValidationError):
        # 默认会回 422 + {"detail":[...]}；这里改成 400 + BAD_REQUEST（契约优先）
        return err(400, "BAD_REQUEST", '请求体必须是 {"text": "你要说的话"}')

    @app.exception_handler(StarletteHTTPException)
    async def on_http(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return err(404, "NOT_FOUND", "没有这个地址：%s" % request.url.path)
        if exc.status_code == 405:
            allow = exc.headers.get("Allow") if exc.headers else None
            return err(405, "METHOD_NOT_ALLOWED", "方法不对：%s 不支持 %s" % (request.url.path, request.method), allow=allow)
        return err(exc.status_code, "HTTP_%d" % exc.status_code, str(exc.detail))

    @app.get("/api/health")
    def health():
        return {"ok": True, "service": cfg.service_name,
                "requests": svc.requests, "errors": svc.error_count}

    @app.get("/api/stats")
    def stats():
        return svc.stats()

    @app.post("/api/chat")
    def chat(payload: ChatIn):
        # 同步 def：FastAPI 会把它丢进线程池执行，不会堵住事件循环（ChatService.ask 是同步阻塞的）
        result = svc.ask(payload.text)
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return JSONResponse(status_code=status, content=result)

    return app


def create_raw_app(config=None, service=None):
    """对照组：不注册任何 exception_handler 的裸 FastAPI，用来看「框架默认长什么样」"""
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)
    app = FastAPI()

    @app.post("/api/chat")
    def chat(payload: ChatIn):
        result = svc.ask(payload.text)
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return JSONResponse(status_code=status, content=result)

    return app


if __name__ == "__main__":
    import uvicorn
    port = 8767
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")
