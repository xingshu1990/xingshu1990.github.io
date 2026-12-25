# -*- coding: utf-8 -*-
"""
day36_wheel_inspect.py —— 解剖真 wheel：装箱单 RECORD 核对 + 2.1.0 与 2.2.0 对比

wheel（.whl）本质是一个 zip 压缩包，里面有两类东西：
    ① 真正要装进 site-packages 的代码与数据（assistant34/...）
    ② dist-info/ 里的「证件」：METADATA（身份证）、WHEEL（打包元信息）、
       entry_points.txt（命令行入口）、RECORD（装箱单：每个文件的 sha256 + 字节数）

RECORD 为什么重要：
    pip 安装时会照着 RECORD 把文件一个个放好；卸载时照着它删干净。
    RECORD 里的哈希是 base64url 编码的 sha256（末尾的 = 去掉）。
    本脚本按 RECORD 把每个文件重新算一遍哈希——全对才说明「装箱单和箱子里的东西一致」。

用法：
    python day36_wheel_inspect.py                       # 只看 2.2.0（默认）
    python day36_wheel_inspect.py --compare             # 再和 2.1.0 对比
"""
import base64
import csv
import hashlib
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
NEW_WHL = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
OLD_WHL = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")


def classify(name):
    """把一个条目分到 6 类之一，方便统计。"""
    if ".dist-info/" in name:
        return "dist-info 证件"
    if "/legacy/" in name:
        return "legacy 老模块"
    if "/assets/" in name:
        return "assets 数据"
    if "/tests/" in name:
        return "tests 测试"
    if name.endswith(".py"):
        return "包源码 .py"
    return "其他"


def inspect(path):
    """返回统计字典，并打印解剖结果。"""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        record_name = next(n for n in names if n.endswith(".dist-info/RECORD"))
        record_rows = list(csv.reader(io.StringIO(z.read(record_name).decode("utf-8"))))

        # ---- ① 按 RECORD 逐个核对哈希 ----
        ok = bad = 0
        record_map = {}
        for row in record_rows:
            if not row:
                continue
            fname = row[0]
            digest = row[1] if len(row) > 1 else ""
            record_map[fname] = digest
            if fname == record_name:                # RECORD 自己不记自己的哈希
                continue
            data = z.read(fname)
            if digest.startswith("sha256="):
                want = digest[len("sha256="):].rstrip("=")
                got = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")
                if want == got:
                    ok += 1
                else:
                    bad += 1
            else:
                ok += 1                              # 没有哈希的条目（极少）算通过

        # ---- ② 分类统计 ----
        cats = {}
        for i in infos:
            c = classify(i.filename)
            a, b = cats.get(c, (0, 0))
            cats[c] = (a + 1, b + i.file_size)
        raw_total = sum(i.file_size for i in infos)
        comp_total = sum(i.compress_size for i in infos)
        wheel_size = os.path.getsize(path)

        print("文件：%s" % os.path.basename(path))
        print("条目：%d 个 ｜ 原始 %d 字节 ｜ 压缩后 %d 字节 ｜ 整包 %d 字节" % (
            len(infos), raw_total, comp_total, wheel_size))
        print("压缩流占比：%.1f%%（%d ÷ %d） ｜ 整包占比：%.1f%%（%d ÷ %d）" % (
            100.0 * comp_total / raw_total, comp_total, raw_total,
            100.0 * wheel_size / raw_total, wheel_size, raw_total))
        print()
        print("分类统计：")
        for c in ("包源码 .py", "legacy 老模块", "assets 数据", "tests 测试", "dist-info 证件", "其他"):
            if c in cats:
                print("   %-14s %3d 个 ｜ 原始 %8d 字节" % (c, cats[c][0], cats[c][1]))
        print()

        # ---- ③ 列出 assets 与 legacy 的一部分，证明它们真的在箱子里 ----
        assets = sorted(n for n in names if "/assets/" in n)
        legacy = sorted(n for n in names if "/legacy/" in n and n.endswith(".py"))
        tests = sorted(n for n in names if "/tests/" in n and n.endswith(".py"))
        print("assets 数据文件（%d 个）：" % len(assets))
        for n in assets:
            print("   %s  (%d 字节)" % (n.split("assistant34/", 1)[1], z.getinfo(n).file_size))
        print("legacy .py（%d 个 = 27 个老模块 + 1 个 __init__.py，前 5 个 + 后 2 个）：" % len(legacy))
        short = [n.split("assistant34/", 1)[1] for n in legacy]
        for n in short[:5] + ["..."] + short[-2:]:
            print("   %s" % n)
        print()

        # ---- ④ RECORD 核对结果 ----
        print("RECORD 装箱单核对：共 %d 条记录（含 RECORD 自己 1 条）" % len(record_rows))
        print("   哈希校验通过 %d 个 ｜ 不通过 %d 个" % (ok, bad))
        sample = [r for r in record_rows if "/assets/" in r[0] or "/legacy/day30_data.py" in r[0]]
        print("   抽样 3 条 RECORD 原文（路径, 哈希, 字节数）：")
        for r in sample[:3]:
            print("     %s | %s | %s" % (r[0].split("assistant34/", 1)[-1], r[1][:28] + "...", r[2]))
        print()

        return {
            "name": os.path.basename(path),
            "entries": len(infos), "raw": raw_total, "comp": comp_total, "wheel": wheel_size,
            "cats": cats, "assets": len(assets), "legacy": len(legacy), "tests": len(tests),
            "record_rows": len(record_rows), "hash_ok": ok, "hash_bad": bad,
            "wheel_meta": z.read(next(n for n in names if n.endswith(".dist-info/WHEEL"))).decode("utf-8"),
        }


def main():
    compare = "--compare" in sys.argv
    print("=" * 78)
    new = inspect(NEW_WHL)
    print("WHEEL 元信息（dist-info/WHEEL）：")
    for ln in new["wheel_meta"].strip().splitlines():
        print("   " + ln)
    print("=" * 78)
    if compare and os.path.isfile(OLD_WHL):
        print()
        print("【对比】2.1.0（第 35 课） vs 2.2.0（第 36 课）")
        with zipfile.ZipFile(OLD_WHL) as z:
            infos = z.infolist()
            old = {
                "entries": len(infos),
                "raw": sum(i.file_size for i in infos),
                "comp": sum(i.compress_size for i in infos),
                "wheel": os.path.getsize(OLD_WHL),
                "assets": sum(1 for i in infos if "/assets/" in i.filename),
                "legacy": sum(1 for i in infos if "/legacy/" in i.filename and i.filename.endswith(".py")),
                "tests": sum(1 for i in infos if "/tests/" in i.filename and i.filename.endswith(".py")),
            }
        print("   %-12s %10s %10s" % ("指标", "2.1.0", "2.2.0"))
        rows = [
            ("条目数", "entries"), ("原始字节", "raw"), ("压缩流字节", "comp"), ("整包字节", "wheel"),
            ("assets 文件", "assets"), ("legacy .py", "legacy"), ("测试文件", "tests"),
        ]
        for label, key in rows:
            print("   %-12s %10d %10d" % (label, old[key], new[key]))
        print("   多出来的字节主要花在：27 个老模块 + 17 个 assets 文件 + 1 个新测试文件")
        print("   （测试文件数 %d → %d：新增 test_packaging.py）" % (old["tests"], new["tests"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
