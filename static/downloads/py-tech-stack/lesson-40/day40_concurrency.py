# -*- coding: utf-8 -*-
"""
day40_concurrency.py —— 第 40 课·第 5 站：多线程同时打接口，会不会把库写坏？

ThreadingHTTPServer 每来一个请求就开一条线程。如果所有线程共用「同一条 sqlite 连接」，
SQLite 会直接报错；就算各自开连接，同时写也要排队（busy_timeout 等锁）。
本脚本实测三件事：
    1. 串行 20 条 POST /ask：总耗时 / 平均 / 吞吐（条/秒）
    2. 并发 10 线程 × 4 条 = 40 条 POST /ask：状态码分布、总耗时、吞吐、加速比
    3. 并发 10 线程发同一个 id：10 条全部 200，历史只多 1 行（UPSERT 幂等 + 锁排队）

运行：python day40_concurrency.py  →  写出 并发数据40.json
"""
import concurrent.futures
import json
import os
import threading
import time
import urllib.error
import urllib.request

import assistant34
import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "并发数据40.json")
TEXTS = [
    "番茄还有货吗？",
    "苹果和鸡蛋哪个便宜？",
    "退款到账了吗？昨天申请的退款到现在没动静。",
    "蔬菜新鲜，分量足，实惠。",
    "送到小区要运费吗？",
]


def 发(port, mid, text):
    data = json.dumps({"text": text, "id": mid}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d/ask" % port, data=data, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def 查历史总数(port):
    with urllib.request.urlopen("http://127.0.0.1:%d/history?limit=1" % port, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))["total"]


def main():
    db = day40_build.准备库(os.path.join(HERE, "并发40.db"))
    assistant34.get_feedback()          # 先把反馈模型热起来，避免第一条反馈请求把初始化时间算进实验
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    out = {"port": port}

    try:
        print("=" * 72)
        print("第 40 课并发实测：ThreadingHTTPServer + 每请求独立 SQLite 连接（WAL）")
        print("=" * 72)

        # 1) 串行 40 条（与后面并发 40 条同工作量，才好比）
        t0 = time.perf_counter()
        statuses = []
        for i in range(40):
            st, body = 发(port, "S%03d" % (i + 1), TEXTS[i % len(TEXTS)])
            statuses.append(st)
        serial_s = time.perf_counter() - t0
        total_rows = 查历史总数(port)
        print("\n【1】串行 40 条 POST /ask")
        print("  状态码分布：%s ｜ 历史总行数：%d（19 + 40）" % (
            {s: statuses.count(s) for s in sorted(set(statuses))}, total_rows))
        print("  总耗时 %.1f 毫秒 ｜ 平均 %.2f 毫秒/条 ｜ 吞吐 %.1f 条/秒" % (
            serial_s * 1000, serial_s * 1000 / 40, 40 / serial_s))
        out["serial"] = {"n": 40, "ms": round(serial_s * 1000, 1),
                         "avg_ms": round(serial_s * 1000 / 40, 2),
                         "qps": round(40 / serial_s, 1), "rows": total_rows}

        # 2) 并发 10 线程 × 4 条 = 40 条（与串行同工作量）
        jobs = [("C%03d" % (i + 1), TEXTS[i % len(TEXTS)]) for i in range(40)]
        t0 = time.perf_counter()
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            futs = [ex.submit(发, port, mid, text) for mid, text in jobs]
            for f in concurrent.futures.as_completed(futs):
                results.append(f.result())
        conc_s = time.perf_counter() - t0
        sts = [s for s, _ in results]
        total_rows2 = 查历史总数(port)
        print("\n【2】并发 10 线程 × 4 条 = 40 条 POST /ask（与串行同为 40 条）")
        print("  状态码分布：%s ｜ 历史总行数：%d（19 + 40 + 40）" % (
            {s: sts.count(s) for s in sorted(set(sts))}, total_rows2))
        print("  总耗时 %.1f 毫秒 ｜ 平均 %.2f 毫秒/条（按墙钟摊）｜ 吞吐 %.1f 条/秒" % (
            conc_s * 1000, conc_s * 1000 / 40, 40 / conc_s))
        print("  与串行比：墙钟加速 %.2f 倍 ｜ 吞吐是串行的 %.2f 倍" % (
            serial_s / conc_s, (40 / conc_s) / (40 / serial_s)))
        out["concurrent"] = {"workers": 10, "n": 40, "ms": round(conc_s * 1000, 1),
                             "avg_ms": round(conc_s * 1000 / 40, 2),
                             "qps": round(40 / conc_s, 1), "rows": total_rows2,
                             "speedup": round(serial_s / conc_s, 2),
                             "qps_ratio": round((40 / conc_s) / (40 / serial_s), 2),
                             "statuses": {str(s): sts.count(s) for s in sorted(set(sts))}}

        # 3) 并发同一个 id
        print("\n【3】并发 10 线程发同一个 id=SAME01")
        before = 查历史总数(port)
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            futs = [ex.submit(发, port, "SAME01", "番茄还有货吗？") for _ in range(10)]
            res3 = [f.result() for f in futs]
        after = 查历史总数(port)
        sts3 = [s for s, _ in res3]
        print("  状态码分布：%s ｜ 历史行数：%d → %d（只多 %d 行）" % (
            {s: sts3.count(s) for s in sorted(set(sts3))}, before, after, after - before))
        out["same_id"] = {"n": 10, "before": before, "after": after,
                          "statuses": {str(s): sts3.count(s) for s in sorted(set(sts3))}}
    finally:
        httpd.shutdown()
        httpd.server_close()

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s" % os.path.basename(OUT_JSON))


if __name__ == "__main__":
    main()
