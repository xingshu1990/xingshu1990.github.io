# -*- coding: utf-8 -*-
"""
day40_service.py —— 第 40 课·第 2 站：业务层「助手服务」

HTTP 层只管协议（路径、方法、JSON、状态码），真正干活的是这个类：
    ask(text, mid=None)                      → 调第 32 课 handle() + 写 助手历史（UPSERT）
    history(limit, offset, route, q)         → 查 助手历史（过滤 / 搜索 / 分页）
    stats()                                  → 留言库体检 + 助手历史统计 + 服务自身计数

三条设计原则（每条都对应后面一个坑）：
    1. 每个请求开自己的连接、用完就关 → ThreadingHTTPServer 多线程下不会撞「连接跨线程」
    2. 参数一律用 ? 占位；LIKE 的 % _ \\ 先转义 → 防注入、防通配符误伤
    3. 任何异常都在这里接住，转成统一形状 {"ok": false, "code": ..., "error": ...} → 不把堆栈甩给用户
"""
import sqlite3
import threading
import time

import day39_store as S
from assistant34 import handle as 小助手handle   # 第 32 课 handle() 的包化版（assistant34 v2.2.0）

# 与第 39 课 历史仓库.记一批 里同一条 UPSERT：同一条消息重发不会多出一行
UPSERT = """
    INSERT INTO 助手历史
        (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))
    ON CONFLICT(消息编号) DO UPDATE SET
        输入 = excluded.输入, 路由 = excluded.路由, 意图 = excluded.意图, 情感 = excluded.情感,
        回复 = excluded.回复, 步骤数 = excluded.步骤数, 工具 = excluded.工具,
        耗时毫秒 = excluded.耗时毫秒, 写入时间 = datetime('now', 'localtime')
"""

合法路由 = ("task", "feedback", "clarify", "chat")
最大消息字数 = 200          # 与第 33 课服务层一致：单条消息最多 200 字
历史默认条数 = 10
历史最大条数 = 50
关键词最长 = 50


class APIError(Exception):
    """预料之中的错：带 HTTP 状态码 + 给程序看的 code + 给人看的中文说明"""

    def __init__(self, http_status, code, message):
        super().__init__(message)
        self.http_status = http_status
        self.code = code
        self.message = message


def _行转记录(r):
    """数据库一行 → API 返回的一条（字段名用英文，方便外部程序读）。"""
    d = dict(r)
    return {
        "id": d["消息编号"],
        "input": d["输入"],
        "route": d["路由"],
        "intent": d["意图"] or "",
        "sentiment": d["情感"] or "",
        "reply": d["回复"],
        "steps": d["步骤数"],
        "tools": [t for t in (d["工具"] or "").split(",") if t],
        "elapsed_ms": d["耗时毫秒"],
        "written_at": d["写入时间"],
    }


class 助手服务:
    """把「小助手 + 留言库 + 历史表」包成一个线程安全的服务对象。"""

    def __init__(self, db_path, handler=None, service_name="day40-api"):
        self.db_path = db_path
        self.handler = handler or 小助手handle      # 默认第 32 课 handle()；测试时可换假函数
        self.service_name = service_name
        self.started_at = time.time()
        self._lock = threading.Lock()               # 保护下面几个计数器的「读-改-写」
        self.requests = 0
        self.ok_count = 0
        self.error_count = 0
        self.elapsed = []
        self.by_status = {}
        self._seq = 0                               # 自动生成消息编号用的序号

    # ---------- 内部小工具 ----------
    def _连接(self):
        """每个请求一条新连接：row_factory=Row + 外键开 + 等锁 5 秒。"""
        conn = S.连接(self.db_path)
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _计数(self, status, ms, ok):
        with self._lock:
            self.requests += 1
            if ok:
                self.ok_count += 1
            else:
                self.error_count += 1
            self.elapsed.append(ms)
            self.by_status[str(status)] = self.by_status.get(str(status), 0) + 1

    def _下一个编号(self):
        with self._lock:
            self._seq += 1
            return "A%04d" % self._seq

    # ---------- 业务 1：POST /ask ----------
    def ask(self, text, mid=None):
        """收到一句话 → 永远返回 (http_status, dict)，绝不把异常抛给 HTTP 层。"""
        t0 = time.perf_counter()
        rid = mid if mid else self._下一个编号()
        try:
            # 第 1 关：类型（JSON 里 text 可能是数字、列表、null）
            if not isinstance(text, str):
                raise APIError(400, "BAD_TYPE", "text 必须是字符串，收到的是 %s" % type(text).__name__)
            text = text.strip()
            # 第 2 关：空消息
            if text == "":
                raise APIError(400, "EMPTY_TEXT", "消息不能为空")
            # 第 3 关：长度
            if len(text) > 最大消息字数:
                raise APIError(413, "TOO_LONG", "消息太长（%d 字），上限 %d 字" % (len(text), 最大消息字数))

            # 干活：调第 32 课 handle()（内部走 路由 → 办事 / 反馈 / 反问 / 闲聊）
            rec = self.handler(rid, text)
            d = rec.get("detail") or {}
            ms = (time.perf_counter() - t0) * 1000

            # 落账：一条消息 UPSERT 进 助手历史（同一个 id 重发只更新，不新增行）
            conn = self._连接()
            try:
                with conn:
                    conn.execute(UPSERT, (
                        rid, text, rec["route"], rec.get("intent") or "",
                        d.get("sentiment") or "", rec["reply"],
                        int(d.get("n_steps") or 0),
                        ",".join(d.get("tools") or []),
                        round(ms, 3)))
            finally:
                conn.close()

            self._计数(200, ms, True)
            return 200, {
                "ok": True, "id": rid, "route": rec["route"],
                "intent": rec.get("intent") or "",
                "sentiment": d.get("sentiment") or "",
                "steps": int(d.get("n_steps") or 0),
                "tools": list(d.get("tools") or []),
                "reply": rec["reply"],
                "elapsed_ms": round(ms, 3), "saved": True,
            }

        except APIError as e:
            ms = (time.perf_counter() - t0) * 1000
            self._计数(e.http_status, ms, False)
            return e.http_status, {"ok": False, "id": rid, "code": e.code, "error": e.message}

        except Exception as e:
            # 没预料到的错：只回「内部错误 + 编号」，细节以后看日志
            ms = (time.perf_counter() - t0) * 1000
            self._计数(500, ms, False)
            return 500, {"ok": False, "id": rid, "code": "INTERNAL",
                         "error": "服务器内部错误（请求编号 %s）" % rid}

    # ---------- 业务 2：GET /history ----------
    def history(self, limit=历史默认条数, offset=0, route=None, q=None):
        """查历史：可按路由、按关键词过滤；limit/offset 分页；total 是过滤后的总条数。"""
        # 先校验查询参数（HTTP 层已经做过一次类型转换，这里再兜底）
        if not isinstance(limit, int) or limit < 1:
            raise APIError(400, "BAD_QUERY", "limit 必须是 >= 1 的整数")
        if limit > 历史最大条数:
            limit = 历史最大条数                    # 超过上限不报错，悄悄封顶到 50
        if not isinstance(offset, int) or offset < 0:
            raise APIError(400, "BAD_QUERY", "offset 必须是 >= 0 的整数")
        if route is not None and route not in 合法路由:
            raise APIError(400, "BAD_QUERY", "route 只能是 %s 之一" % " / ".join(合法路由))
        if q is not None and len(q) > 关键词最长:
            raise APIError(400, "BAD_QUERY", "关键词最多 %d 个字" % 关键词最长)

        where, params = [], []
        if route is not None:
            where.append("路由 = ?")
            params.append(route)
        if q:
            # 与第 39 课 留言仓库.搜索 同一招：先转义通配符，再参数化
            转义 = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append("输入 LIKE ? ESCAPE '\\'")
            params.append("%" + 转义 + "%")
        w = (" WHERE " + " AND ".join(where)) if where else ""

        conn = self._连接()
        try:
            total = S.查一个值(conn, "SELECT COUNT(*) FROM 助手历史" + w, tuple(params))
            rows = S.查多行(
                conn,
                "SELECT * FROM 助手历史" + w +
                " ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT ? OFFSET ?",
                tuple(params + [limit, offset]))
        finally:
            conn.close()

        return 200, {
            "ok": True, "total": total, "count": len(rows),
            "limit": limit, "offset": offset,
            "filters": {"route": route, "q": q},
            "items": [_行转记录(r) for r in rows],
        }

    # ---------- 业务 3：GET /stats ----------
    def stats(self):
        """体检报告：留言库概况 + 标签统计 + 历史统计 + 服务自身计数，全部实时查库。"""
        conn = self._连接()
        try:
            messages = {
                "total": S.查一个值(conn, "SELECT COUNT(*) FROM 留言"),
                "replies": S.查一个值(conn, "SELECT COUNT(*) FROM 回复"),
                "unreplied": S.查一个值(
                    conn, "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                          "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)"),
                "refund_mentions": S.查一个值(conn, "SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'"),
                "avg_chars": S.查一个值(conn, "SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言"),
            }
            labels = S.查多行(
                conn, "SELECT 标签, 条数, 平均字数, 退款条数, 退款提及率 "
                      "FROM v_标签统计 ORDER BY 标签")
            by_route = S.查多行(
                conn, "SELECT 路由, COUNT(*) AS 条数, ROUND(AVG(耗时毫秒), 3) AS 平均毫秒, "
                      "ROUND(MAX(耗时毫秒), 3) AS 最慢毫秒 FROM 助手历史 "
                      "GROUP BY 路由 ORDER BY 条数 DESC, 路由")
            sentiment = S.查多行(
                conn, "SELECT 情感, COUNT(*) AS 条数 FROM 助手历史 "
                      "WHERE 路由 = 'feedback' GROUP BY 情感 ORDER BY 情感")
            history_total = S.查一个值(conn, "SELECT COUNT(*) FROM 助手历史")
            log_rows = S.查一个值(conn, "SELECT COUNT(*) FROM 运行日志")
            tools = {}
            for tool in ("查价格", "查库存", "算运费", "查订单"):
                tools[tool] = S.查一个值(
                    conn,
                    "SELECT COALESCE(SUM((LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)), 0) "
                    "FROM 助手历史", (tool, tool))
        finally:
            conn.close()

        with self._lock:
            n = len(self.elapsed)
            svc = {
                "name": self.service_name,
                "uptime_s": round(time.time() - self.started_at, 3),
                "requests": self.requests,
                "ok": self.ok_count,
                "errors": self.error_count,
                "avg_ms": round(sum(self.elapsed) / n, 3) if n else 0.0,
                "max_ms": round(max(self.elapsed), 3) if n else 0.0,
                "by_status": dict(sorted(self.by_status.items())),
            }

        return {
            "ok": True,
            "service": svc,
            "messages": messages,
            "labels": labels,
            "history": {
                "total": history_total,
                "log_rows": log_rows,
                "by_route": by_route,
                "sentiment": sentiment,
                "tools": tools,
                "tools_total": sum(tools.values()),
            },
        }


if __name__ == "__main__":
    # 直接跑：不经过 HTTP，先看看业务层本身能不能干活（方便排错时缩小范围）
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    svc = 助手服务(os.path.join(HERE, "留言库40.db"))
    print(svc.ask("番茄还有货吗？", "T001"))
    print(svc.history(limit=2)[1]["items"][0]["id"])
    print(svc.stats()["messages"])
