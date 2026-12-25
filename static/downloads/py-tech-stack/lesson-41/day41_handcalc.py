# -*- coding: utf-8 -*-
"""
day41_handcalc.py —— 第 41 课·第 6 站：8 段手算

要解决的问题：
    汇报作品线时，数字要能自己算出来，不能只会念脚本输出。
    本脚本把 8 个关键数字的「算式 → 结果」写死成可复核的推导。

八段：
    1. 测试通过率与单条耗时
    2. 演示请求账（12 = 5 + 4 + 3；9 个 2xx / 3 个 4xx）
    3. 路由占比（24 行历史里四条出路各占多少）
    4. 库页数与历史账（61440 字节 = 15 页 × 4096；19 + 5 = 24）
    5. 请求体字节账（47 字节 / 33 字符；200 字 612 字节；4096 ÷ 3 = 1365）
    6. 作品件体积账（22 个文件合计多少 KB，最大一件占多少）
    7. 指纹账（sha256 前 12 位 = 48 个二进制位，撞车概率多少）
    8. 演示时间预算账（人工念一遍 29 秒；机器跑测试多久；占 90 分钟课堂多少）

运行：python day41_handcalc.py  →  写出 手算41.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "手算41.json")


def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")

    段们 = []

    # 1) 测试通过率与单条耗时
    通过率 = 测试["ok"] / 测试["ran"] * 100
    单条毫秒 = 测试["elapsed_s"] / 测试["ran"] * 1000
    段们.append({"no": 1, "title": "测试通过率与单条耗时",
                 "calc": "%d ÷ %d × 100%% = %.1f%%；%.3f 秒 ÷ %d × 1000 = %.1f 毫秒/条" % (
                     测试["ok"], 测试["ran"], 通过率, 测试["elapsed_s"], 测试["ran"], 单条毫秒),
                 "answer": "通过率 %.1f%% ｜ 平均 %.1f 毫秒/条" % (通过率, 单条毫秒)})

    # 2) 演示请求账
    c = 演示["counts"]
    总 = c["sent"]
    成功率 = c["ok2xx"] / 总 * 100
    错误率 = c["err4xx"] / 总 * 100
    段们.append({"no": 2, "title": "演示请求账",
                 "calc": "5 条 POST /ask + 4 条 GET + 3 条错误探针 = %d；2xx %d ÷ %d = %.1f%%；4xx %d ÷ %d = %.1f%%" % (
                     总, c["ok2xx"], 总, 成功率, c["err4xx"], 总, 错误率),
                 "answer": "%d 个请求：2xx %d 个（%.1f%%）｜ 4xx %d 个（%.1f%%）" % (
                     总, c["ok2xx"], 成功率, c["err4xx"], 错误率)})

    # 3) 路由占比
    路由 = 演示["stats"]["by_route"]
    历史 = 演示["stats"]["history_total"]
    占比 = {k: 路由[k] / 历史 * 100 for k in ("task", "feedback", "chat", "clarify")}
    占比和 = sum(占比.values())
    段们.append({"no": 3, "title": "路由占比",
                 "calc": "task %d/%d=%.1f%%；feedback %d/%d=%.1f%%；chat %d/%d=%.1f%%；clarify %d/%d=%.1f%%；合计 %.1f%%" % (
                     路由["task"], 历史, 占比["task"], 路由["feedback"], 历史, 占比["feedback"],
                     路由["chat"], 历史, 占比["chat"], 路由["clarify"], 历史, 占比["clarify"], 占比和),
                 "answer": "task %.1f%% / feedback %.1f%% / chat %.1f%% / clarify %.1f%%（合计 %.1f%%）" % (
                     占比["task"], 占比["feedback"], 占比["chat"], 占比["clarify"], 占比和)})

    # 4) 库页数与历史账
    页数 = 演示["db_bytes"] / 4096
    初始历史 = 演示["stats"]["history_total"] - len(演示["asks"])
    段们.append({"no": 4, "title": "库页数与历史账",
                 "calc": "%d 字节 ÷ 4096 字节/页 = %.0f 页；初始历史 %d 行 + 新增 %d 行 = %d 行；%.1f 行/页" % (
                     演示["db_bytes"], 页数, 初始历史, len(演示["asks"]),
                     演示["stats"]["history_total"], 演示["stats"]["history_total"] / 页数),
                 "answer": "%d 页 ｜ 历史 %d + %d = %d 行 ｜ %.1f 行/页" % (
                     页数, 初始历史, len(演示["asks"]), 演示["stats"]["history_total"],
                     演示["stats"]["history_total"] / 页数)})

    # 5) 请求体字节账
    样本 = {"text": "番茄还有货吗？", "id": "S001"}
    体 = json.dumps(样本, ensure_ascii=False).encode("utf-8")
    单字 = len("番".encode("utf-8"))                 # 一个中文字在 UTF-8 里占 3 字节
    外壳 = len('{"text": ""}')                        # 只有 text 外壳时的字节数 = 12
    字200 = 200 * 单字 + 外壳
    字201 = 201 * 单字 + 外壳
    上限 = 4096 // 单字
    段们.append({"no": 5, "title": "请求体字节账",
                 "calc": "样本 %d 字节 / %d 字符；200×3+%d=%d 字节；201×3+%d=%d 字节；4096÷3=%d 余 %d" % (
                     len(体), len(json.dumps(样本, ensure_ascii=False)), 外壳, 字200,
                     外壳, 字201, 上限, 4096 % 单字),
                 "answer": "47 字节/33 字符 ｜ 200 字 %d 字节 ｜ 201 字 %d 字节 ｜ 上限 %d 字" % (
                     字200, 字201, 上限)})

    # 6) 作品件体积账
    总 = 清单["core_bytes"]
    最大 = max(清单["pieces"], key=lambda p: p["bytes"])
    最大占比 = 最大["bytes"] / 总 * 100
    测试字节 = sum(t["bytes"] for t in 清单["test_files"])
    段们.append({"no": 6, "title": "作品件体积账",
                 "calc": "点名册 %d 个文件合计 %d 字节 ÷ 1024 = %.1f KB；最大件「%s」%d 字节 ÷ %d = %.1f%%；测试 6 文件 %d 字节" % (
                     清单["core_files"], 总, 总 / 1024, 最大["name"], 最大["bytes"], 总, 最大占比, 测试字节),
                 "answer": "合计 %.1f KB ｜ 最大件占 %.1f%% ｜ 测试代码 %.1f KB" % (
                     总 / 1024, 最大占比, 测试字节 / 1024)})

    # 7) 指纹账
    位 = 12 * 4
    空间 = 2 ** 位
    段们.append({"no": 7, "title": "指纹账",
                 "calc": "12 位十六进制 = 12 × 4 = %d 个二进制位；空间 2^%d = %s ≈ %.2f 万亿；两文件撞指纹概率 ≈ 1 ÷ %s" % (
                     位, 位, format(空间, ","), 空间 / 1e12, format(空间, ",")),
                 "answer": "%d 位 ｜ 约 %.2f 万亿种 ｜ 撞车概率约 %.1e" % (位, 空间 / 1e12, 1 / 空间)})

    # 8) 演示时间预算账
    人工秒 = 5 * 3 + 4 * 2 + 3 * 2
    机器秒 = 测试["wall_s"] + 1.5
    课堂秒 = 90 * 60
    段们.append({"no": 8, "title": "演示时间预算账",
                 "calc": "人工念：5×3 + 4×2 + 3×2 = %d 秒；机器跑：测试 %.3f 秒 + 起停服务约 1.5 秒 ≈ %.1f 秒；占 90 分钟课堂 %.2f%%" % (
                     人工秒, 测试["wall_s"], 机器秒, 机器秒 / 课堂秒 * 100),
                 "answer": "人工 %d 秒（约 %.1f 分钟）｜ 机器约 %.1f 秒 ｜ 占课堂 %.2f%%" % (
                     人工秒, 人工秒 / 60, 机器秒, 机器秒 / 课堂秒 * 100)})

    json.dump({"segments": 段们}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 78)
    print("第 41 课 · 站 6：8 段手算（day41_handcalc.py）")
    print("=" * 78)
    for s in 段们:
        print("【%d】%s" % (s["no"], s["title"]))
        print("    算式：%s" % s["calc"])
        print("    答案：%s" % s["answer"])
    print()
    print("已写出：%s" % os.path.basename(OUT))


if __name__ == "__main__":
    main()
