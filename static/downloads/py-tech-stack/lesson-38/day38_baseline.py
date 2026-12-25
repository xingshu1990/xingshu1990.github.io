# -*- coding: utf-8 -*-
"""
day38_baseline.py —— 第 38 课·第 1 站：先看「用 CSV 手工统计」有多费劲

本课要解决什么问题？
    40 条标注留言存在 CSV 里（第 18 课做的）。想回答「好评几条、差评几条、平均多少字、
    差评里有多少条提到退款」——每换一个问题，就得重写一段 for 循环 + if 判断。

本脚本做两件事：
    1. 用纯 Python 把 4 个问题各写一遍，拿到「标准答案」（后面用 SQL 复现，数字必须一致）
    2. 量一下：读 40 行 CSV 很快，但如果 10 万行、每换一个问题都要全表扫一遍呢？

用法：
    python day38_baseline.py
"""
import csv
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "标注留言.csv")


def load_rows(path=CSV_PATH):
    """读 CSV：utf-8-sig 吃掉 BOM（第 18 课踩过的坑），newline="" 交给 csv 模块处理换行"""
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def main():
    t0 = time.perf_counter()
    rows = load_rows()
    read_ms = (time.perf_counter() - t0) * 1000

    print("=" * 64)
    print("一、CSV 基线：40 条标注留言（第 18 课的语料）")
    print("=" * 64)
    print("文件：%s" % os.path.basename(CSV_PATH))
    print("行数：%d ｜ 字段：%s ｜ 读取耗时：%.2f 毫秒" % (
        len(rows), list(rows[0].keys()), read_ms))
    print("第一条：%s ｜ %s ｜ %s" % (rows[0]["编号"], rows[0]["留言"], rows[0]["标签"]))

    # ---------- 问题 1：好评几条、差评几条 ----------
    # 每换一个问题，就要重写一段循环 —— 这就是 CSV 方案的麻烦之处
    good = 0
    bad = 0
    for r in rows:
        if r["标签"] == "好评":
            good += 1
        elif r["标签"] == "差评":
            bad += 1
    print()
    print("问题 1：各标签条数 → 好评 %d 条 ｜ 差评 %d 条" % (good, bad))

    # ---------- 问题 2：平均每条多少字（按标签分开） ----------
    good_len = 0
    bad_len = 0
    for r in rows:
        n = len(r["留言"])
        if r["标签"] == "好评":
            good_len += n
        else:
            bad_len += n
    print("问题 2：平均字数 → 好评 %.2f 字（%d 字 ÷ %d 条）｜ 差评 %.2f 字（%d 字 ÷ %d 条）" % (
        good_len / good, good_len, good, bad_len / bad, bad_len, bad))
    all_len = good_len + bad_len
    print("        全部 %.2f 字（%d 字 ÷ %d 条）" % (all_len / len(rows), all_len, len(rows)))

    # ---------- 问题 3：差评里有多少条提到「退款」 ----------
    refund_total = 0
    refund_bad = 0
    for r in rows:
        if "退款" in r["留言"]:
            refund_total += 1
            if r["标签"] == "差评":
                refund_bad += 1
    print("问题 3：提到「退款」→ 共 %d 条，其中差评 %d 条（占差评 %.1f%%）" % (
        refund_total, refund_bad, refund_bad / bad * 100))

    # ---------- 问题 4：最长的 3 条差评 ----------
    bad_rows = []
    for r in rows:
        if r["标签"] == "差评":
            bad_rows.append(r)
    bad_rows.sort(key=lambda r: len(r["留言"]), reverse=True)
    print("问题 4：最长的 3 条差评")
    for r in bad_rows[:3]:
        print("        %s ｜ %d 字 ｜ %s" % (r["编号"], len(r["留言"]), r["留言"]))

    # ---------- 麻烦账：4 个问题 = 4 段各写各的循环 ----------
    print()
    print("=" * 64)
    print("二、麻烦账：为什么 CSV 撑不住")
    print("=" * 64)
    print("① 每换一个问题就要重写一段 for 循环 + if 判断（本脚本已写 4 段）")
    print("② 问题 4 的排序要自己写 sort + lambda，分页（第 2 页）还得自己切片")
    print("③ 两个问题要交叉统计（差评 × 是否提到退款）→ 要写两层字典，容易写错")
    print("④ 改一条数据：要整表重写 CSV；两个人同时改：后写的把先写的覆盖")
    print("⑤ 50 万行时每个问题都要从头扫到尾：下面实测全表扫一遍的代价")

    # ---------- 规模实验：把 40 行复制成 10 万行，量一次全表扫描 ----------
    N = 500_000
    big = []
    i = 0
    while len(big) < N:
        r = rows[i % len(rows)]
        big.append(r)
        i += 1
    t0 = time.perf_counter()
    hit = 0
    for r in big:
        if "退款" in r["留言"]:
            hit += 1
    scan_ms = (time.perf_counter() - t0) * 1000
    print()
    print("规模实验：%d 行（40 条 × 12500 份）纯 Python 全表扫「退款」" % N)
    print("  命中 %d 行 ｜ 扫描耗时 %.1f 毫秒（每换一个问题都要再扫一遍）" % (hit, scan_ms))
    print("  注意：50 万行扫一遍几十毫秒看着不快，但每换一个问题都要重扫，而且没有「按编号直接取」的捷径")
    print()
    print("本课结论预告：SQLite 把「数据 + 索引 + 查询语言」装进一个文件，")
    print("  同样 4 个问题各写 1 行 SQL；50 万行按手机号查人，建索引后从全表扫变成直接定位。")


if __name__ == "__main__":
    main()
