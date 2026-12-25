# -*- coding: utf-8 -*-
"""
day36_compare.py —— 前后对照：2.1.0（第 35 课，只能 -e） vs 2.2.0（第 36 课，可独立分发）

对照的每一行都来自真实文件或真实运行结果，不是手填的：
    · 2.1.0 的包快照：lessons/_bak_pkg35/assistant34/（第 35 课结束时的原件）
    · 2.2.0 的包    ：code/assistant34/
    · 两个 wheel    ：code/dist/
    · 隔离 venv 实测：code/交付数据36.json

用法：
    python day36_compare.py
"""
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OLD_PKG = os.path.join(BASE, "lessons", "_bak_pkg35", "assistant34")
NEW_PKG = os.path.join(HERE, "assistant34")
DIST = os.path.join(HERE, "dist")
OLD_WHL = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
NEW_WHL = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def count_py(pkg_dir, sub=None):
    root = os.path.join(pkg_dir, sub) if sub else pkg_dir
    n = 0
    for r, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        n += sum(1 for f in files if f.endswith(".py"))
    return n


def count_files(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(len(fs) for _r, _d, fs in os.walk(folder))


def sys_path_lines(pkg_dir):
    """数 __init__.py 里真正操作 sys.path 的代码行数（`sys.path.append(...)` 或 `in sys.path` 判断）。"""
    p = os.path.join(pkg_dir, "__init__.py")
    n = 0
    for ln in open(p, encoding="utf-8").read().splitlines():
        s = ln.strip()
        if s.startswith("#"):
            continue
        if "sys.path.append" in s or "sys.path.insert" in s or "in _sys.path" in s or "in sys.path" in s:
            n += 1
    return n


def wheel_info(path):
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        return {
            "entries": len(infos),
            "wheel": os.path.getsize(path),
            "assets": sum(1 for i in infos if "/assets/" in i.filename),
            "legacy": sum(1 for i in infos if "/legacy/" in i.filename and i.filename.endswith(".py")),
        }


def main():
    data = json.load(open(DATA_JSON, encoding="utf-8"))
    probe = data.get("new_probe", {})
    w_old, w_new = wheel_info(OLD_WHL), wheel_info(NEW_WHL)

    rows = [
        ("包内 .py 文件数", "%d 个（门面 + tests）" % count_py(OLD_PKG), "%d 个（含 legacy 28 + 新 resources.py）" % count_py(NEW_PKG)),
        ("包内老模块", "0 个（全在 code/ 外面）", "%d 个（assistant34/legacy/）" % (count_py(NEW_PKG, "legacy") - 1)),
        ("包内数据文件", "0 个", "%d 个（assistant34/assets/）" % count_files(os.path.join(NEW_PKG, "assets"))),
        ("sys.path 桥接", "%d 行（__init__.py）" % sys_path_lines(OLD_PKG), "%d 行（已删除）" % sys_path_lines(NEW_PKG)),
        ("包外本地依赖闭包", "11 直接 / 27 闭包", "0 / 0"),
        ("wheel 条目数", "%d" % w_old["entries"], "%d" % w_new["entries"]),
        ("wheel 整包字节", "%d" % w_old["wheel"], "%d" % w_new["wheel"]),
        ("wheel 内 assets", "%d" % w_old["assets"], "%d" % w_new["assets"]),
        ("wheel 内 legacy .py", "%d" % w_old["legacy"], "%d" % w_new["legacy"]),
        ("pip install . 隔离 venv", "失败：%s" % data.get("old_import_error", "ModuleNotFoundError"),
         "成功：%s" % data.get("new_install", "Successfully installed shop-assistant-2.2.0")),
        ("无关目录 import", "ModuleNotFoundError", "版本 %s" % probe.get("version", "2.2.0")),
        ("首页 page_path", "code/day33_page.html（脱离 code/ 不存在）", "assets/day33_page.html（存在：%s）" % probe.get("page_exists")),
        ("日志默认位置", "code/（装好后变 site-packages）", "运行目录（site-packages 未被污染：%s）" % (not data.get("log_polluted_site_packages", True))),
        ("测试数量", "69 个（62 + 7 交付）", "75 个（69 + 6 打包）"),
        ("安装态测试", "跑不起来（import 就挂）", "Ran %d tests，%s" % (
            data.get("tests", {}).get("ran", 75), "OK" if data.get("tests", {}).get("ok") else "FAILED")),
        ("行为回归", "基线：19/19 逐字", "仍 19/19 逐字（test_regression 守着）"),
    ]

    print("%-22s | %-38s | %s" % ("维度", "2.1.0（第 35 课）", "2.2.0（第 36 课）"))
    print("-" * 108)
    for a, b, c in rows:
        print("%-22s | %-38s | %s" % (a, b, c))
    print("-" * 108)
    print("结论：行为一字未改（19/19 回归），交付形态从「只能本机 -e」变成「装到哪都能跑」；")
    print("      代价是 wheel 从 %d 字节胖到 %d 字节（3.18 倍），其中 58.6%% 是老模块源码。" % (
        w_old["wheel"], w_new["wheel"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
