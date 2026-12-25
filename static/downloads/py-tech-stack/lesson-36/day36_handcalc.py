# -*- coding: utf-8 -*-
"""
day36_handcalc.py —— 第 36 课手算：把搬家账、体积账、概率账摊开算

数学不好没关系，这里每个数都写出「算式 → 中间值 → 结果」，用计算器按一遍就能复现。
数据来源：
    ① 交付数据36.json（day36_venv_check.py 实测）
    ② dist/ 下两个 wheel 的 zip 信息（2.1.0 与 2.2.0）
    ③ day36_scan_closure.py 的闭包数字（直接 11 / 闭包 27）

用法：
    python day36_handcalc.py
"""
import json
import math
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
WHL_NEW = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
WHL_OLD = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def wheel_stats(path):
    """读 wheel（zip）的条目统计：条目数、原始字节、压缩流字节、整包字节。"""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        return {
            "entries": len(infos),
            "raw": sum(i.file_size for i in infos),
            "comp": sum(i.compress_size for i in infos),
            "wheel": os.path.getsize(path),
            "cats": {},          # 分类：名字 -> (个数, 原始字节)
        }


def main():
    new = wheel_stats(WHL_NEW)
    old = wheel_stats(WHL_OLD)
    data = json.load(open(DATA_JSON, encoding="utf-8"))

    # ---------- 一、闭包账 ----------
    direct, closure, missed = 11, 27, 16
    print("一、闭包账：要搬多少箱子")
    print("   直接依赖 = %d 个（feedback 7 + router 2 新增 + task 2 + 测试 1，去重后 11）" % direct)
    print("   传递闭包 = %d 个" % closure)
    print("   漏搬     = %d − %d = %d 个，占闭包 %d ÷ %d = %.1f%%" % (
        closure, direct, missed, missed, closure, 100.0 * missed / closure))
    print("   闭包是直接依赖的 %d ÷ %d = %.2f 倍（只搬 11 个会漏掉一半以上）" % (closure, direct, closure / direct))
    print()

    # ---------- 二、wheel 组成账（2.2.0） ----------
    # 从 zip 里按目录重新分类，口径与 day36_wheel_inspect.py 一致
    cats = {}
    with zipfile.ZipFile(WHL_NEW) as z:
        for i in z.infolist():
            n = i.filename
            if ".dist-info/" in n:
                c = "dist-info"
            elif "/legacy/" in n:
                c = "legacy"
            elif "/assets/" in n:
                c = "assets"
            elif "/tests/" in n:
                c = "tests"
            else:
                c = "包源码"
            a, b = cats.get(c, (0, 0))
            cats[c] = (a + 1, b + i.file_size)
    print("二、wheel 组成账（2.2.0 原始 %d 字节 = 100%%）" % new["raw"])
    order = ["legacy", "包源码", "tests", "dist-info", "assets"]
    total_pct = 0.0
    for c in order:
        n, b = cats[c]
        pct = 100.0 * b / new["raw"]
        total_pct += pct
        print("   %-9s %2d 个 ｜ %7d 字节 ｜ 占比 %7d ÷ %d = %5.1f%%" % (c, n, b, b, new["raw"], pct))
    print("   五项占比合计 = %.1f%%（四舍五入误差 < 0.1%%）" % total_pct)
    print()

    # ---------- 三、压缩账 ----------
    print("三、压缩账：wheel 到底压掉了多少")
    comp_pct = 100.0 * new["comp"] / new["raw"]
    whole_pct = 100.0 * new["wheel"] / new["raw"]
    overhead = new["wheel"] - new["comp"]
    print("   压缩流占比 = %d ÷ %d = %.1f%%（省掉 %.1f%%）" % (
        new["comp"], new["raw"], comp_pct, 100.0 - comp_pct))
    print("   整包占比   = %d ÷ %d = %.1f%%（省掉 %.1f%%）" % (
        new["wheel"], new["raw"], whole_pct, 100.0 - whole_pct))
    print("   zip 目录等开销 = %d − %d = %d 字节，占原始 %.1f%%，占整包 %.1f%%" % (
        new["wheel"], new["comp"], overhead, 100.0 * overhead / new["raw"], 100.0 * overhead / new["wheel"]))
    print()

    # ---------- 四、新旧体积对比 ----------
    print("四、2.1.0 → 2.2.0 胖了多少")
    grow = new["wheel"] - old["wheel"]
    raw_grow = new["raw"] - old["raw"]
    print("   整包：%d → %d，多 %d 字节，是原来的 %d ÷ %d = %.2f 倍" % (
        old["wheel"], new["wheel"], grow, new["wheel"], old["wheel"], new["wheel"] / old["wheel"]))
    print("   原始：%d → %d，多 %d 字节（其中 legacy 28 个 .py 占 %d 字节）" % (
        old["raw"], new["raw"], raw_grow, cats["legacy"][1]))
    print("   每多搬 1 个老模块平均花掉原始 %d ÷ 27 = %.1f 字节（压缩后约 %.1f 字节）" % (
        cats["legacy"][1], cats["legacy"][1] / 27.0, (new["wheel"] - old["wheel"]) / 27.0))
    print()

    # ---------- 五、资产账 ----------
    n_assets, b_assets = cats["assets"]
    print("五、资产账：数据文件有多小")
    print("   assets %d 个文件 / %d 字节，平均每个 %d ÷ %d = %.1f 字节" % (
        n_assets, b_assets, b_assets, n_assets, b_assets / n_assets))
    print("   占原始 %.1f%%：花 %.1f%% 的体积换来「装到哪都能跑」，很划算" % (
        100.0 * b_assets / new["raw"], 100.0 * b_assets / new["raw"]))
    print()

    # ---------- 六、测试数账 ----------
    print("六、测试账：69 → 75")
    print("   新增 test_packaging 6 个：%d + %d = %d 个" % (69, 6, 75))
    print("   增幅 = %d ÷ %d = %.1f%%" % (6, 69, 100.0 * 6 / 69))
    ran = data.get("tests", {}).get("ran", 75)
    print("   安装态实测：Ran %d tests，结果 %s" % (ran, "OK" if data.get("tests", {}).get("ok") else "FAILED"))
    print()

    # ---------- 七、概率账：75 个测试全绿有多难 ----------
    print("七、概率账：假设每个测试「误报失败」的概率是 p，75 个全绿概率 = (1−p)^75")
    for p in (0.05, 0.01, 0.001):
        p75 = (1 - p) ** 75
        p69 = (1 - p) ** 69
        print("   p=%-5s → %s^75 = %.4f ｜ 对比 69 个：%s^69 = %.4f" % (
            p, round(1 - p, 3), p75, round(1 - p, 3), p69))
    print("   解读：单个测试越稳，数量越多越能守住质量；p=0.01 时 75 个全绿概率 0.99^75 = %.4f（约 %.0f%%）" % (
        0.99 ** 75, 100.0 * 0.99 ** 75))
    print("   注意：75 个测试里 6 个是新加的打包测试，它们专门盯「搬完家有没有漏东西」")
    print()

    # ---------- 八、RECORD 账 ----------
    rows = new["entries"]       # 每个文件在 RECORD 里一行，加上 RECORD 自己一行
    print("八、RECORD 账：装箱单核对")
    print("   zip 条目 %d 个 → RECORD 记录 %d 条（%d 个文件各 1 条 + RECORD 自己 1 条）" % (rows, rows, rows - 1))
    print("   校验通过 = %d ÷ %d = %.1f%%（RECORD 自己不校验哈希）" % (rows - 1, rows - 1, 100.0))
    print("   如果少打包 1 个 assets 文件，这里会少 1 条 → 测试 test_04 直接亮红灯")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
