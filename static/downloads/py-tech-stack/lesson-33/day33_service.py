# -*- coding: utf-8 -*-
"""
day33_service.py —— 第 33 课·第 2 站：服务层（把第 32 课的 handle() 包成「不会崩、会记账」的 ask()）

    外面（HTTP / 命令行 / 定时任务）      只认一个方法：svc.ask(text)
        │
        ├─ 校验：不是字符串 → BAD_TYPE(400)
        │        空串/全空格 → EMPTY_TEXT(400)
        │        超过 200 字 → TOO_LONG(413)
        ├─ 干活：day32_assistant.handle(rid, text)
        ├─ 记账：每一条都写进 服务日志.log（成功 INFO / 被拒 WARNING / 崩溃 ERROR + 堆栈）
        └─ 回话：永远返回同一种形状的字典（ok / rid / code / …），绝不把异常甩给外面

两种「错」要分清：
    ServiceError（预料之中）→ 给用户看 message，记 WARNING，带 http_status
    其他 Exception（没预料到）→ 给用户只留「内部错误 + 请求编号」，堆栈只进日志，记 ERROR
"""
import json
import logging
import os
import time

import day32_assistant as A

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "服务日志.log")
MAX_TEXT = 200          # 单条消息最多 200 个字符（中文约 600 字节）

logger = logging.getLogger("day33.service")


class ServiceError(Exception):
    """预料之中的错：带错误码（给程序）+ 中文说明（给人）+ HTTP 状态码"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


class ChatService:
    """一个服务对象管所有请求：校验 → 调 handle → 记账 → 返回统一形状"""

    def __init__(self, handler=None, log_path=None):
        self.handler = handler or A.handle      # 默认用第 32 课的小助手；测试时可换成别的函数
        self.log_path = log_path or LOG_PATH
        self.requests = 0                        # 一共来了多少单
        self.ok_count = 0                        # 办成了多少单
        self.error_count = 0                     # 拒了/崩了多少单
        self.elapsed = []                        # 每单耗时（毫秒），给 /api/stats 用
        self._setup_logging()

    def _setup_logging(self):
        """日志只写文件（服务日志.log），格式：时间 | 级别 | 记录器名 | 内容"""
        logger.setLevel(logging.INFO)
        logger.propagate = False
        for h in list(logger.handlers):          # 换日志文件时先把旧文件关掉
            logger.removeHandler(h)
            h.close()
        fh = logging.FileHandler(self.log_path, mode="a", encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(fh)

    def ask(self, text, mid=None):
        """唯一入口：收到一句话 → 永远返回字典（ok=True 或 ok=False），绝不抛异常"""
        t0 = time.perf_counter()
        self.requests += 1
        rid = mid or ("W%04d" % self.requests)   # 请求编号：用户报障时报它，就能在日志里查到这一单

        try:
            # ---------- 第 1 关：类型 ----------
            if not isinstance(text, str):
                raise ServiceError("BAD_TYPE",
                                   "text 必须是字符串，收到的是 %s" % type(text).__name__, 400)
            text = text.strip()                  # 去掉首尾空格/换行
            # ---------- 第 2 关：空 ----------
            if text == "":
                raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
            # ---------- 第 3 关：长度 ----------
            if len(text) > MAX_TEXT:
                raise ServiceError("TOO_LONG",
                                   "消息太长（%d 字），上限 %d 字" % (len(text), MAX_TEXT), 413)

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
        return {"service": "day33-chat", "requests": self.requests,
                "ok": self.ok_count, "errors": self.error_count,
                "avg_ms": round(avg, 2),
                "max_ms": round(max(self.elapsed), 2) if n else 0.0}


def _demo():
    """命令行直接跑：看三种结局（成功 / 被拒 / 太长）"""
    svc = ChatService()
    cases = ["番茄还有货吗？", "苹果很新鲜，价格便宜，满意。", "", "   ", 123, "长" * 201]
    for c in cases:
        r = svc.ask(c)
        if r["ok"]:
            reply = r["reply"] if len(r["reply"]) <= 30 else r["reply"][:30] + "…"
            print("[%s] ok=True  code=%-10s route=%-8s reply=%s" % (
                r["rid"], r["code"], r["route"], reply))
        else:
            print("[%s] ok=False code=%-10s http=%d error=%s" % (
                r["rid"], r["code"], r["http_status"], r["error"]))
    s = svc.stats()
    print("统计：requests=%d ok=%d errors=%d" % (s["requests"], s["ok"], s["errors"]))


if __name__ == "__main__":
    _demo()
