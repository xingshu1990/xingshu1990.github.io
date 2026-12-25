# -*- coding: utf-8 -*-
"""
day40_verify.py —— 第 40 课·第 6 站：口径对账（HTTP 返回的数字 == 直接查库的数字）

接口最容易出的问题不是报错，而是「不报错但数字不对」：
    /stats 说 40 条留言，库里其实是 39 条；/history 的 total 说 24，COUNT(*) 是 23。
本脚本起一个服务，把 /stats 与 /history 的每个数字和「直接调第 39 课仓库类」的结果逐项比对。

运行：python day40_verify.py  →  写出 对账40.json
"""
import json
import os
import threading
import urllib.request

import day39_store as S
import day40_api as API
import day40_build
from day40_service import 助手服务
from day39_history import 历史仓库

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "对账40.json")


def 取(port, path):
    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    db = day40_build.准备库(os.path.join(HERE, "对账40.db"))
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        st = 取(port, "/stats")
        with S.留言仓库(db) as 留言仓:
            概览 = 留言仓.概览()
            标签统计 = 留言仓.按标签统计()
        with 历史仓库(db) as 历史仓:
            路由统计 = 历史仓.按路由统计()
            情感统计 = 历史仓.按情感统计()
            历史总数 = 历史仓.总数()
            日志数 = 历史仓.日志条数()
            工具 = {t: 历史仓.工具次数(t) for t in ("查价格", "查库存", "算运费", "查订单")}
            m05 = 历史仓.查一条("M05")
            m05_api = 取(port, "/history?limit=50")["items"]
            m05_item = [x for x in m05_api if x["id"] == "M05"][0]

        checks = [
            ("留言总数", 概览["留言数"], st["messages"]["total"]),
            ("回复数", 概览["回复数"], st["messages"]["replies"]),
            ("未回复", 概览["未回复"], st["messages"]["unreplied"]),
            ("提及退款", 概览["退款条数"], st["messages"]["refund_mentions"]),
            ("全表平均字数", 概览["全表平均字数"], st["messages"]["avg_chars"]),
            ("标签统计行数", len(标签统计), len(st["labels"])),
            ("历史总数", 历史总数, st["history"]["total"]),
            ("运行日志行数", 日志数, st["history"]["log_rows"]),
            ("按路由统计行数", len(路由统计), len(st["history"]["by_route"])),
            ("按路由条数", {r["路由"]: r["条数"] for r in 路由统计},
             {r["路由"]: r["条数"] for r in st["history"]["by_route"]}),
            ("按情感统计", {r["情感"]: r["条数"] for r in 情感统计},
             {r["情感"]: r["条数"] for r in st["history"]["sentiment"]}),
            ("工具次数", 工具, st["history"]["tools"]),
            ("M05 路由", m05["路由"], m05_item["route"]),
            ("M05 意图", m05["意图"], m05_item["intent"]),
            ("M05 步骤数", m05["步骤数"], m05_item["steps"]),
            ("M05 工具", m05["工具"], ",".join(m05_item["tools"])),
            ("M05 回复", m05["回复"], m05_item["reply"]),
        ]
        print("=" * 72)
        print("第 40 课口径对账：HTTP 返回 vs 直接查库（留言库40.db）")
        print("=" * 72)
        all_ok = True
        for name, a, b in checks:
            same = (a == b)
            all_ok = all_ok and same
            print("  %-14s 直接查库=%-28s HTTP=%-28s %s" % (
                name, str(a)[:28], str(b)[:28], "一致" if same else "不一致！"))
        print("  全部一致？", all_ok)

        # 再验证 /history 过滤口径：route=feedback 的条数 == 库里 GROUP BY 的 feedback 数
        h_fb = 取(port, "/history?route=feedback&limit=50")
        print("  /history?route=feedback → total=%d（库里 %d）" % (
            h_fb["total"], {r["路由"]: r["条数"] for r in 路由统计}.get("feedback", 0)))

        out = {"checks": [{"name": n, "db": a, "http": b, "same": a == b} for n, a, b in checks],
               "all_same": all_ok, "feedback_total": h_fb["total"]}
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2, default=str)
        print("\n已写出：%s" % os.path.basename(OUT_JSON))
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
