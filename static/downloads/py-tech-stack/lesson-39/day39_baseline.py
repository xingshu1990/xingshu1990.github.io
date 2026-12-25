# -*- coding: utf-8 -*-
"""
day39_baseline.py —— 第 39 课·第 2 站：先量一量「不进阶」的麻烦账

用纯 Python 循环（不写 SQL）回答 4 个问题，记下标准答案，后面每一步 SQL 都要和它对得上：
    A. 两个维度一起看：标签 × 长度档（长 = 字数 >= 20）各几格、各多少条、平均字数
    B. 高于「本标签平均字数」的留言有几条
    C. 每个标签里最长的留言是哪一条
    D. 第 32 课小助手记录：19 条按路由 / 情感分布，JSON 结构能回答什么、不能回答什么

运行：python day39_baseline.py
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")
ASSIST_JSON = os.path.join(HERE, "助手记录.json")


def load_rows():
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        return [(r["编号"], r["留言"], r["标签"]) for r in csv.DictReader(f)]


def main():
    rows = load_rows()
    print("=" * 64)
    print("A. 两个维度一起看：标签 × 长度档（纯 Python 循环）")
    print("=" * 64)
    cells = {}                                  # (标签, 长度档) -> [条数, 总字数]
    for 编号, 留言, 标签 in rows:
        bucket = "长(>=20字)" if len(留言) >= 20 else "短(<20字)"
        cnt, tot = cells.get((标签, bucket), (0, 0))
        cells[(标签, bucket)] = (cnt + 1, tot + len(留言))
    print("标签 | 长度档 | 条数 | 总字数 | 平均字数")
    for 标签 in ("好评", "差评"):
        for bucket in ("长(>=20字)", "短(<20字)"):
            cnt, tot = cells.get((标签, bucket), (0, 0))
            avg = tot / cnt if cnt else 0.0
            print("  %s | %s | %2d | %3d | %.2f" % (标签, bucket, cnt, tot, avg))
    print("  非零格子数：%d（2 标签 × 2 长度档 = 4 个格子）" % sum(1 for v in cells.values() if v[0]))

    print()
    print("=" * 64)
    print("B. 高于「本标签平均字数」的留言（纯 Python 循环）")
    print("=" * 64)
    avg_of = {}
    for 标签 in ("好评", "差评"):
        lens = [len(t) for _, t, lb in rows if lb == 标签]
        avg_of[标签] = sum(lens) / len(lens)
    print("  标签均值：好评 %.2f 字 ｜ 差评 %.2f 字" % (avg_of["好评"], avg_of["差评"]))
    above = [(编号, lb, len(t)) for 编号, t, lb in rows if len(t) > avg_of[lb]]
    print("  高于本标签均值：%d 条" % len(above))
    for 标签 in ("好评", "差评"):
        ids = [x[0] for x in above if x[1] == 标签]
        print("    %s %d 条：%s" % (标签, len(ids), " ".join(ids)))

    print()
    print("=" * 64)
    print("C. 每个标签里最长的留言（纯 Python 循环）")
    print("=" * 64)
    for 标签 in ("好评", "差评"):
        cand = [(len(t), 编号) for 编号, t, lb in rows if lb == 标签]
        best = max(cand)
        print("  %s：%s（%d 字）" % (标签, best[1], best[0]))

    print()
    print("=" * 64)
    print("D. 第 32 课小助手记录：JSON 能回答什么、不能回答什么")
    print("=" * 64)
    data = json.load(open(ASSIST_JSON, encoding="utf-8"))
    recs = data["records"]
    print("  文件大小：%d 字节 ｜ 顶层键：%s ｜ 记录数：%d" % (
        os.path.getsize(ASSIST_JSON), list(data.keys()), len(recs)))
    route_cnt = {}
    for r in recs:
        route_cnt[r["route"]] = route_cnt.get(r["route"], 0) + 1
    print("  按路由：", " / ".join("%s %d" % (k, v) for k, v in route_cnt.items()))
    fb = [r for r in recs if r["route"] == "feedback"]
    senti = {}
    for r in fb:
        s = r["detail"]["sentiment"]
        senti[s] = senti.get(s, 0) + 1
    print("  反馈 8 条按情感：", " / ".join("%s %d" % (k, v) for k, v in senti.items()))
    task = [r for r in recs if r["route"] == "task"]
    print("  办事 %d 条，工具调用合计 %d 次" % (
        len(task), sum(len(r["detail"]["tools"]) for r in task)))
    print()
    print("  JSON 的 4 个短板：")
    print("   1) 只有一批：整包覆盖写，重跑一次旧记录就没了，没有「运行日志」")
    print("   2) 不能按条件查：想找「反馈且差评」得把 19 条全读进来再写 for + if")
    print("   3) 不能分组统计：按路由、按情感、按工具次数都要自己数")
    print("   4) 没有约束：字段拼错、路由写成 'tsak' 也照样存进去")


if __name__ == "__main__":
    main()
