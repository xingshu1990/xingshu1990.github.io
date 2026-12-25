# -*- coding: utf-8 -*-
"""
day33_handcalc.py —— 第 33 课·手算七段：数学与英语薄弱处的「摊开算」

跑法：python day33_handcalc.py
七段：
    1. HTTP 状态码：百位数字 = 家族（2 成功 / 4 你错 / 5 我错）
    2. 日志级别数值：门槛怎么把 5 条筛成 3 条（5×3 表格逐格算）
    3. 耗时统计：一个 210ms 的慢请求，怎么把平均从 14.1 拉到 33.7（中位数却不动）
    4. 实测 19 条消息的真实耗时（本次实测，每次跑都不一样，只看数量级）
    5. UTF-8 字节数：7 个汉字为什么是 21 字节（Content-Length 必须写字节数）
    6. 端口号：0~65535 一共 65536 个，0 号是什么意思
    7. 成功率连乘：单次 99.5%，连做 100 次全成功只有 60.58%
"""
import math
import statistics
import time
from fractions import Fraction

import day32_assistant as A
import day32_data as D


def sec1_status():
    print("【1】HTTP 状态码：百位 = 家族")
    names = {1: "1xx 信息（还在处理）", 2: "2xx 成功", 3: "3xx 重定向（换个地址）",
             4: "4xx 客户端错了（你发的不对）", 5: "5xx 服务端错了（我这边出问题）"}
    for code in (200, 400, 404, 405, 411, 413, 500):
        fam = code // 100
        print("  %d ÷ 100 取整 = %d → %s" % (code, fam, names[fam]))


def sec2_levels():
    print("【2】日志级别：门槛 10 / 20 / 30，五条记录各能不能出")
    levels = [("DEBUG", 10), ("INFO", 20), ("WARNING", 30), ("ERROR", 40), ("CRITICAL", 50)]
    for gate_name, gate in (("DEBUG(10)", 10), ("INFO(20)", 20), ("WARNING(30)", 30)):
        row = []
        for name, val in levels:
            row.append("%s:%s" % (name, "出" if val >= gate else "挡"))
        passed = sum(1 for _, val in levels if val >= gate)
        print("  门槛 %-11s → %s  （%d/5 条能出）" % (gate_name, " ".join(row), passed))
    print("  规律：级别数值 ≥ 门槛才打出来；默认门槛是 WARNING(30)")


def sec3_latency():
    print("【3】耗时统计：一个慢请求的破坏力")
    data = [12, 15, 14, 13, 16, 15, 14, 13, 15, 210]          # 毫秒
    n = len(data)
    total = sum(data)
    s = sorted(data)
    avg = Fraction(total, n)
    median = Fraction(s[n // 2 - 1] + s[n // 2], 2)            # n=10 取中间两个的平均
    k = math.ceil(Fraction(95, 100) * n)                       # P95 位置（从 1 数起）
    p95 = s[k - 1]
    no_max = Fraction(total - max(data), n - 1)
    print("  原始：%s  （共 %d 个）" % (data, n))
    print("  排序：%s" % s)
    print("  平均 = (%s) ÷ %d = %d/%d = %.1f ms" % ("+".join(map(str, data)), n, total, n, float(avg)))
    print("  中位 = 第 5 个与第 6 个的平均 = (%d+%d)/2 = %.1f ms" % (s[n // 2 - 1], s[n // 2], float(median)))
    print("  P95 的位置 = ceil(0.95 × %d) = ceil(%s) = %d → 第 %d 个 = %d ms" % (
        n, float(Fraction(95, 100) * n), k, k, p95))
    print("  去掉 210 之后平均 = %d/%d = %.3f ms" % (total - max(data), n - 1, float(no_max)))
    print("  一个慢请求把平均放大了 %.2f 倍（%.1f ÷ %.3f）；中位数 %.1f 一动不动" % (
        float(avg / no_max), float(avg), float(no_max), float(median)))
    print("  结论：报性能要报「中位数 + P95 + 最大」，只报平均会被一个慢请求骗")


def sec4_real():
    print("【4】实测：第 32 课 19 条消息的真实耗时（本次实测，每次跑都不一样）")
    A.handle("WARM", "热身一句")                               # 预热：第一次调用要加载模型
    vals = []
    for m in D.MESSAGES:
        t0 = time.perf_counter()
        A.handle(m["id"], m["text"])
        vals.append((time.perf_counter() - t0) * 1000)
    s = sorted(vals)
    k = math.ceil(Fraction(95, 100) * len(s))
    print("  19 条：平均 %.2f ms / 中位 %.2f ms / P95 %.2f ms / 最大 %.2f ms" % (
        statistics.mean(vals), statistics.median(vals), s[k - 1], max(vals)))
    print("  最慢的那条是 %.2f ms（反馈专线要分词+NB+TF-IDF+余弦+归堆，比办事线重）" % max(vals))


def sec5_utf8():
    print("【5】UTF-8 字节数：汉字 1 个占 3 字节")
    for text in ("abc", "番茄", "番茄还有货吗？"):
        print("  %r → %d 个字符，UTF-8 占 %d 字节" % (text, len(text), len(text.encode("utf-8"))))
    body = '{"text":"番茄"}'
    print("  请求体 %s" % body)
    print("    %d 个字符，%d 字节 → Content-Length 要写 %d，不能写 %d" % (
        len(body), len(body.encode("utf-8")), len(body.encode("utf-8")), len(body)))
    print("    写错会怎样：服务端按 %d 字节去读，只读到一半 → JSON 截断报错" % len(body))
    print("  4096 字节上限 ≈ %d 个纯汉字（4096 ÷ 3 = %d 余 %d）" % (4096 // 3, 4096 // 3, 4096 % 3))


def sec6_port():
    print("【6】端口号：一共 65536 个")
    print("  0 ~ 65535：65535 - 0 + 1 = %d 个" % (65535 - 0 + 1))
    print("  0 号：特殊含义「让系统挑一个空闲的」（day33_check 就用它）")
    print("  1 ~ 1023：知名端口（80 网页 / 443 加密网页），普通用户别占")
    print("  1024 ~ 65535：普通程序随便用（本课默认 8765）")
    print("  1024 以上的个数：65535 - 1024 + 1 = %d 个" % (65535 - 1024 + 1))


def sec7_chain():
    print("【7】成功率连乘：每一步都不出错，才能整单成功")
    for p, n in ((Fraction(995, 1000), 100), (Fraction(99, 100), 100),
                 (Fraction(999, 1000), 100), (Fraction(9999, 10000), 100),
                 (Fraction(995, 1000), 200)):
        r = p ** n
        print("  单次 %.2f%% 连做 %3d 次全成功 = %.4f = %.2f%%" % (
            float(p * 100), n, float(r), float(r * 100)))
    fail_at_least_once = 1 - Fraction(995, 1000) ** 100
    print("  单次失败率 0.5%%，做 100 次至少失败 1 次 = 1 - 0.6058 = %.2f%%" % (float(fail_at_least_once) * 100))


def sec8_capacity():
    print("【8】容量估算：一次 30ms，1 秒能办几单")
    ms = 30
    print("  单线程：1000ms ÷ %dms = %.1f 单/秒（向下取整 %d 单）" % (ms, 1000 / ms, 1000 // ms))
    print("  10 个线程并发：%d × 10 = %d 单/秒" % (1000 // ms, 1000 // ms * 10))
    print("  100 个人同时来、单线程排队：最后一个人要等 99 × %dms = %.2f 秒" % (ms, 99 * ms / 1000))
    print("  同样 100 人、10 线程：最后一批等 %.2f 秒" % (math.ceil(100 / 10) * ms / 1000 - ms / 1000))


if __name__ == "__main__":
    sec1_status()
    sec2_levels()
    sec3_latency()
    sec4_real()
    sec5_utf8()
    sec6_port()
    sec7_chain()
    sec8_capacity()
