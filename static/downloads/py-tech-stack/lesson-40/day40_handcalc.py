# -*- coding: utf-8 -*-
"""
day40_handcalc.py —— 第 40 课·第 7 站：10 段手算（数学薄弱也能跟着按计算器核对）

每段都先给公式，再让 Python 算一遍，最后打印「手算值 == 程序值」。
运行：python day40_handcalc.py  →  写出 手算40.json
"""
import json
import math
import os
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
CONC = json.load(open(os.path.join(HERE, "并发数据40.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "手算40.json")

segs = []


def seg(title, lines):
    segs.append({"title": title, "lines": lines})
    print("\n【%d】%s" % (len(segs), title))
    for ln in lines:
        print("  " + ln)


def main():
    print("=" * 72)
    print("第 40 课手算 10 段：字节 / 分页 / 占比 / 状态码 / 吞吐 / 体积")
    print("=" * 72)

    # 1. UTF-8 字节账
    text = "番茄还有货吗？"
    body = json.dumps({"text": text, "id": "T001"}, ensure_ascii=False).encode("utf-8")
    zh_chars = len(text)
    zh_bytes = len(text.encode("utf-8"))
    wrapper = len(body) - zh_bytes
    seg("UTF-8 字节账：中文 1 字 = 3 字节",
        ["「%s」%d 个字符 × 3 字节 = %d 字节" % (text, zh_chars, zh_bytes),
         "整个请求体（含 id）%d 字节，其中中文占 %d 字节，外壳占 %d 字节" % (len(body), zh_bytes, wrapper),
         "所以 Content-Length 必须写「字节数」%d，不能写「字数」%d" % (len(body), len(json.dumps({"text": text, "id": "T001"}, ensure_ascii=False)))])

    # 2. 4096 字节上限
    cap = 4096
    full = cap // 3
    rest = cap % 3
    body201 = len(json.dumps({"text": "番" * 201}, ensure_ascii=False).encode("utf-8"))
    seg("4096 字节上限 vs 200 字业务上限",
        ["纯中文：%d ÷ 3 = %d 余 %d → 最多装 %d 个中文字（不带外壳）" % (cap, full, rest, full),
         "业务层上限 200 字 = 200 × 3 = 600 字节；201 字请求体 = 201 × 3 + 12 = %d 字节" % body201,
         "%d 字节 < %d 字节 → 201 字先被业务层拦成 413 TOO_LONG，不是 TOO_LARGE" % (body201, cap),
         "只有请求体 > 4096 字节（约 1365 个中文字）才会在 HTTP 层被拦成 413 TOO_LARGE"])

    # 3. URL 编码膨胀
    raw = "退款"
    enc = urllib.parse.quote(raw)
    seg("URL 编码：1 个中文字节 → %XX 三个字符",
        ["「%s」UTF-8 占 %d 字节 → percent-encoded 变成 %s（%d 个字符）" % (raw, len(raw.encode("utf-8")), enc, len(enc)),
         "膨胀倍数 = %d ÷ %d = %.1f 倍（每个字节变成 3 个 ASCII 字符）" % (len(enc), len(raw.encode("utf-8")), len(enc) / len(raw.encode("utf-8"))),
         "客户端必须先 quote() 再拼进 URL，否则 urllib 直接抛 UnicodeEncodeError"])

    # 4. 分页账
    total, limit = 24, 10
    pages = math.ceil(total / limit)
    counts = [min(limit, max(0, total - off)) for off in (0, 10, 20, 30)]
    seg("分页账：total=24，limit=10",
        ["第 1 页 offset=0  → %d 条" % counts[0],
         "第 2 页 offset=10 → %d 条" % counts[1],
         "第 3 页 offset=20 → %d 条（只剩 4 条）" % counts[2],
         "第 4 页 offset=30 → %d 条（越界返回空列表，不报错）" % counts[3],
         "总页数 = ceil(24 ÷ 10) = ceil(2.4) = %d 页" % pages])

    # 5. 路由占比
    base = {"task": 8, "feedback": 8, "chat": 2, "clarify": 1}
    after = {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}
    lines = []
    for k in ("task", "feedback", "chat", "clarify"):
        lines.append("%-8s 原来 %d/19 = %.1f%% → 加 5 条后 %d/24 = %.1f%%" % (
            k, base[k], base[k] / 19 * 100, after[k], after[k] / 24 * 100))
    seg("路由占比：分母变了，占比要重算", lines)

    # 6. 状态码账（day40_client 第一台服务共 32 个请求）
    total_req = 5 + 9 + 1 + 14 + 3
    ok200 = 5 + 9 + 1 + 3
    err = {"400": 8, "405": 2, "404": 1, "413": 2, "411": 1}
    seg("状态码账：客户端一共发了 32 个请求",
        ["2xx 成功 = 5 次 /ask + 9 次 /history + 1 次 /stats + 3 次幂等验证 = %d 个（%.1f%%）" % (ok200, ok200 / total_req * 100),
         "4xx 客户端错 = 400×%d + 405×%d + 404×%d + 413×%d + 411×%d = %d 个（%.1f%%）" % (
             err["400"], err["405"], err["404"], err["413"], err["411"], sum(err.values()), sum(err.values()) / total_req * 100),
         "5xx 服务端错 = 0 个；合计 %d + %d = %d 个" % (ok200, sum(err.values()), total_req)])

    # 7. 幂等账
    seg("幂等账：UPSERT 让「重发」不涨行数",
        ["客户端：19（初始）+ 5（新消息）= 24 行；同 id T001 再发 1 次 → 仍 24 行",
         "并发实验（另起干净库）：19 + 40（串行）= 59；+ 40（并发）= 99；同 id 并发 10 次 → 99 → 100（只 +1）",
         "公式：历史行数 = 不同消息编号的个数，不是请求次数"])

    # 8. 工具次数对账
    before = {"查价格": 8, "查库存": 4, "算运费": 5, "查订单": 2}
    aft = {"查价格": 9, "查库存": 6, "算运费": 6, "查订单": 2}
    seg("工具次数对账：19 条 → 24 条",
        ["初始 19 条：8 + 4 + 5 + 2 = %d 次（= 第 39 课对账值）" % sum(before.values()),
         "加 5 条后：9 + 6 + 6 + 2 = %d 次；增量：查价格 +%d、查库存 +%d、算运费 +%d、查订单 +%d = +%d" % (
             sum(aft.values()), aft["查价格"] - before["查价格"], aft["查库存"] - before["查库存"],
             aft["算运费"] - before["算运费"], aft["查订单"] - before["查订单"], sum(aft.values()) - sum(before.values())),
         "T001 用 1 个工具（查库存）+ T002 用 3 个工具（查价格/查库存/算运费）= +4 次，对得上"])

    # 9. 吞吐与并发
    s_ms = CONC["serial"]["ms"]
    c_ms = CONC["concurrent"]["ms"]
    s_qps = 40 / (s_ms / 1000)
    c_qps = 40 / (c_ms / 1000)
    ideal = s_qps * 10
    seg("吞吐与并发：10 线程为什么没快 10 倍",
        ["串行 40 条 %.1f 毫秒 → 平均 %.2f 毫秒/条 → 吞吐 40 ÷ %.3f = %.1f 条/秒" % (s_ms, s_ms / 40, s_ms / 1000, s_qps),
         "并发 10 线程 40 条 %.1f 毫秒 → 吞吐 40 ÷ %.3f = %.1f 条/秒" % (c_ms, c_ms / 1000, c_qps),
         "并发吞吐 ÷ 串行吞吐 = %.1f ÷ %.1f = %.2f 倍（远不到 10 倍）" % (c_qps, s_qps, c_qps / s_qps),
         "若线性加速应为 %.1f × 10 = %.1f 条/秒；实际只到 %.1f%% → 瓶颈是 GIL（纯 Python 的 handle 不让出锁）" % (
             s_qps, ideal, c_qps / ideal * 100)])

    # 10. 响应体积与库体积（库应为刚跑完 day40_client 的状态：助手历史 24 行）
    import sqlite3
    conn = sqlite3.connect(os.path.join(HERE, "留言库40.db"))
    rows = sum(conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
               for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"))
    conn.close()
    st_bytes = len(json.dumps(DATA["stats"], ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    db_bytes = os.path.getsize(os.path.join(HERE, "留言库40.db"))
    seg("体积账：响应 JSON 与数据库",
        ["/stats 紧凑 JSON = %d 字节（约 %.1f KB），是 40 条留言 + 24 条历史 + 服务计数的总和" % (st_bytes, st_bytes / 1024),
         "数据库 留言库40.db = %d 字节 = %d 页 × 4096 字节；5 张表合计 %d 行" % (db_bytes, db_bytes // 4096, rows),
         "平均每行 = %d ÷ %d = %.1f 字节/行" % (db_bytes, rows, db_bytes / rows)])

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"segments": segs}, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s（共 %d 段）" % (os.path.basename(OUT), len(segs)))


if __name__ == "__main__":
    main()
