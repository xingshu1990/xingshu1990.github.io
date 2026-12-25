# -*- coding: utf-8 -*-
"""
assistant34/service.py —— 第 34 课·第 2 站：服务层（从 day33_service.py 重构而来）

和第 33 课相比只改三处（行为一字不改）：
    ① 配置从外面传进来：ChatService(config=Config(max_text=5, log_path=...))
       —— 上限、日志路径、服务名都不再写死，测试时可以给每个用例一份独立配置
    ② 依赖可替换：handler 默认仍是第 32 课的 handle，测试时可传一个「假 handler」
    ③ 日志记录器改名 assistant34.service（包化后名字跟着包走，两本账不串）

对外只有两个方法：
    ask(text, mid=None) → 永远返回统一形状的字典（ok=True 7 字段 / ok=False 6 字段）
    stats()             → 体检数字（requests / ok / errors / avg_ms / max_ms）
"""
import logging
import os
import time

from . import assistant as A
from .config import Config

logger = logging.getLogger("assistant34.service")


class ServiceError(Exception):
    """预料之中的错：带错误码（给程序）+ 中文说明（给人）+ HTTP 状态码"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)          # 让 str(e) 等于 message
        self.code = code                   # 给程序看：BAD_TYPE / EMPTY_TEXT / TOO_LONG
        self.message = message             # 给人看：一句中文
        self.http_status = http_status     # 给 HTTP 层看：400 / 413


class ChatService:
    """一个服务对象管所有请求：校验 → 调 handle → 记账 → 返回统一形状"""

    def __init__(self, config=None, handler=None):
        self.config = config if config is not None else Config()   # 没给就用默认配置
        self.handler = handler or A.handle          # 默认第 32 课小助手；测试时可换假函数
        self.max_text = self.config.max_text        # 从配置读上限（不写死 200）
        self.requests = 0                           # 一共来了多少单
        self.ok_count = 0                           # 办成了多少单
        self.error_count = 0                        # 拒了/崩了多少单
        self.elapsed = []                           # 每单耗时（毫秒）
        self._setup_logging()

    def _setup_logging(self):
        """日志只写文件，格式：时间 | 级别 | 记录器名 | 内容"""
        logger.setLevel(logging.INFO)
        logger.propagate = False                    # 不往上层传，避免重复打两遍
        for h in list(logger.handlers):             # 换日志文件前先把旧文件关掉
            logger.removeHandler(h)
            h.close()
        folder = os.path.dirname(self.config.log_path)
        if folder:
            os.makedirs(folder, exist_ok=True)      # 目录不存在就建，免得 FileHandler 报错
        fh = logging.FileHandler(self.config.log_path, mode="a", encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(fh)

    def ask(self, text, mid=None):
        """唯一入口：收到一句话 → 永远返回字典（ok=True 或 ok=False），绝不抛异常"""
        t0 = time.perf_counter()
        self.requests += 1
        rid = mid or ("W%04d" % self.requests)      # 请求编号：报障时报它，就能在日志里查这一单

        try:
            # ---------- 第 1 关：类型 ----------
            if not isinstance(text, str):
                raise ServiceError("BAD_TYPE",
                                   "text 必须是字符串，收到的是 %s" % type(text).__name__, 400)
            text = text.strip()                     # 去掉首尾空格/换行
            # ---------- 第 2 关：空 ----------
            if text == "":
                raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
            # ---------- 第 3 关：长度（上限来自配置） ----------
            if len(text) > self.max_text:
                raise ServiceError("TOO_LONG",
                                   "消息太长（%d 字），上限 %d 字" % (len(text), self.max_text), 413)

            # ---------- 干活：第 32 课的 handle ----------
            rec = self.handler(rid, text)

            ms = (time.perf_counter() - t0) * 1000
            self.ok_count += 1
            self.elapsed.append(ms)
            logger.info("rid=%s ok route=%s intent=%s chars=%d ms=%.1f",
                        rid, rec["route"], rec["intent"], len(text), ms)
            return {"ok": True, "rid": rid, "code": "OK",
                    "route": rec["route"], "intent": rec["intent"],
                    "reply": rec["reply"], "elapsed_ms": round(ms, 1)}

        except ServiceError as e:
            # 预料之中：记 WARNING，把中文说明给用户
            ms = (time.perf_counter() - t0) * 1000
            self.error_count += 1
            self.elapsed.append(ms)
            logger.warning("rid=%s fail code=%s http=%d msg=%s ms=%.1f",
                           rid, e.code, e.http_status, e.message, ms)
            return {"ok": False, "rid": rid, "code": e.code, "error": e.message,
                    "http_status": e.http_status, "elapsed_ms": round(ms, 1)}

        except Exception as e:
            # 没预料到：记 ERROR + 完整堆栈（logger.exception 会自动带上 traceback）
            ms = (time.perf_counter() - t0) * 1000
            self.error_count += 1
            self.elapsed.append(ms)
            logger.exception("rid=%s crash %s: %s", rid, type(e).__name__, e)
            return {"ok": False, "rid": rid, "code": "INTERNAL",
                    "error": "服务内部错误，已记录（请求编号 %s）" % rid,
                    "http_status": 500, "elapsed_ms": round(ms, 1)}

    def stats(self):
        """给 /api/stats 用的体检数字"""
        n = len(self.elapsed)
        avg = sum(self.elapsed) / n if n else 0.0
        return {"service": self.config.service_name, "requests": self.requests,
                "ok": self.ok_count, "errors": self.error_count,
                "avg_ms": round(avg, 2),
                "max_ms": round(max(self.elapsed), 2) if n else 0.0}

    def __repr__(self):
        return "<ChatService service=%s max_text=%d requests=%d>" % (
            self.config.service_name, self.max_text, self.requests)

