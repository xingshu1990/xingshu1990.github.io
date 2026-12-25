# -*- coding: utf-8 -*-
"""
day36_check.py —— 第 36 课自检：把「包真的能独立分发」拆成 50 条可验证的断言

自检和课文里的说法一一对应：说得再漂亮，断言不过就是没做到。
检查分六组：
    一、版本与包结构（无桥接、无绝对老模块导入、legacy 27 个、assets 17 个）
    二、legacy 全部可导入且都从包内加载
    三、测试：75 个（6 个模块分别计数）+ 源码树全量跑通
    四、依赖闭包：扫描器返回 0 个包外本地依赖
    五、wheel：条目 / 分类 / RECORD 哈希 67/67 / WHEEL 元信息
    六、隔离 venv 实测（读 交付数据36.json）与手算数字

用法：
    python day36_check.py
"""
import ast
import base64
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
LEGACY = os.path.join(PKG, "legacy")
ASSETS = os.path.join(PKG, "assets")
DIST = os.path.join(HERE, "dist")
WHL_NEW = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
WHL_OLD = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")

passed = []
failed = []


def check(cond, msg):
    (passed if cond else failed).append(msg)


def all_py(folder):
    out = []
    for r, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        out += [os.path.join(r, f) for f in files if f.endswith(".py")]
    return sorted(out)


def main():
    sys.path.insert(0, HERE)
    import assistant34
    from assistant34 import resources, legacy

    # ================= 一、版本与包结构 =================
    check(assistant34.__version__ == "2.2.0", "包版本 __version__ == 2.2.0")
    import tomllib
    pj = tomllib.load(open(os.path.join(HERE, "pyproject.toml"), "rb"))
    check(pj["project"]["version"] == "2.2.0", "pyproject version == 2.2.0")
    check(pj["project"]["name"] == "shop-assistant", "发行名 shop-assistant")
    check(pj["project"]["dependencies"] == [], "运行时依赖为空")
    check(pj["project"]["scripts"]["shop-assistant"] == "assistant34.__main__:main", "命令行入口指向 __main__:main")
    check(pj["tool"]["setuptools"]["packages"] == ["assistant34", "assistant34.legacy", "assistant34.tests"],
          "packages 三个：assistant34 / .legacy / .tests")
    pd = pj["tool"]["setuptools"]["package-data"]["assistant34"]
    check("assets/留言/*.txt" in pd and "assets/*.csv" in pd and "assets/*.html" in pd,
          "package-data 覆盖 留言/ csv html")

    init_src = open(os.path.join(PKG, "__init__.py"), encoding="utf-8").read()
    check("_PROJECT_ROOT" not in init_src and "sys.path.append" not in init_src, "__init__.py 已删 sys.path 桥接")
    # AST：全包无 sys.path 属性访问
    sp_bad = []
    for p in all_py(PKG):
        tree = ast.parse(open(p, encoding="utf-8").read(), filename=p)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute) and node.attr == "path"
                    and isinstance(node.value, ast.Name) and node.value.id in ("sys", "_sys")):
                sp_bad.append(p)
    check(sp_bad == [], "AST：包内 0 处 sys.path 操作")
    # AST：无绝对导入 dayNN_x
    abs_bad = []
    for p in all_py(PKG):
        tree = ast.parse(open(p, encoding="utf-8").read(), filename=p)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module.split(".")[0]]
            else:
                names = []
            abs_bad += [n for n in names if re.match(r"^day\d+_\w+$", n)]
    check(abs_bad == [], "AST：包内 0 个绝对导入的老模块")

    legacy_py = sorted(f[:-3] for f in os.listdir(LEGACY) if f.endswith(".py") and f != "__init__.py")
    check(len(legacy_py) == 27, "legacy 下 27 个老模块文件")
    check(legacy_py == sorted(legacy.LEGACY_MODULES), "legacy.LEGACY_MODULES 与磁盘文件一致")
    check(os.path.isfile(os.path.join(LEGACY, "__init__.py")), "legacy/__init__.py 存在")
    check(os.path.isfile(os.path.join(PKG, "resources.py")), "resources.py 存在")
    n_assets = sum(len(fs) for _r, _d, fs in os.walk(ASSETS))
    check(n_assets == 17, "assets 下 17 个文件")

    # ================= 二、legacy 导入与数据 =================
    import_ok = []
    for name in legacy_py:
        try:
            m = importlib.import_module("assistant34.legacy." + name)
            import_ok.append((name, os.path.abspath(m.__file__).startswith(LEGACY)))
        except Exception as e:                       # noqa: BLE001
            import_ok.append((name, False))
    check(len(import_ok) == 27 and all(ok for _n, ok in import_ok), "27 个 legacy 模块全部可 import 且 __file__ 在包内")

    from assistant34.legacy import day16_clean, day17_data, day18_data, day21_data, day30_data, day32_assistant
    check(len(day16_clean.STOPWORDS) == 124, "停用词去重后 124 个")
    check(day17_data.NOTE_DIR == resources.asset_path("留言"), "day17_data.NOTE_DIR 指向包内 assets/留言")
    check(day18_data.CORPUS == resources.asset_path("标注留言.csv"), "day18_data.CORPUS 指向 assets")
    check(day21_data.CORPUS == resources.asset_path("团长留言80.csv"), "day21_data.CORPUS 指向 assets")
    check(os.path.isdir(day17_data.NOTE_DIR) and len([f for f in os.listdir(day17_data.NOTE_DIR) if f.endswith(".txt")]) == 12,
          "留言目录 12 个 txt")
    with open(day18_data.CORPUS, encoding="utf-8-sig") as f:
        check(len([ln for ln in f.read().splitlines() if ln.strip()]) - 1 == 40, "标注留言.csv 40 条")
    with open(day21_data.CORPUS, encoding="utf-8-sig") as f:
        check(len([ln for ln in f.read().splitlines() if ln.strip()]) - 1 == 81, "团长留言80.csv 81 条")
    check(callable(day32_assistant.handle), "legacy.day32_assistant 可作回归对照")

    cfg = assistant34.Config()
    check(os.path.isfile(cfg.page_path) and cfg.page_path.startswith(ASSETS), "默认 page_path 在包内且存在")
    check(os.path.dirname(os.path.abspath(cfg.log_path)) == os.getcwd(), "默认 log_path 写当前目录")
    r = assistant34.handle("M03", "番茄还有货吗？")
    check(r["route"] == "task" and "查库存(番茄)=番茄 还剩 十份" in r["reply"], "handle('M03') 回答不变")

    # ================= 三、测试数量与源码树全量 =================
    def count_tests(modname):
        suite = unittest.defaultTestLoader.loadTestsFromName(modname)
        return suite.countTestCases()

    counts = {m: count_tests("assistant34.tests." + m) for m in
              ("test_config", "test_service", "test_http", "test_regression", "test_delivery", "test_packaging")}
    check(counts == {"test_config": 15, "test_service": 17, "test_http": 24,
                     "test_regression": 6, "test_delivery": 7, "test_packaging": 6},
          "6 个测试模块计数 15/17/24/6/7/6")
    check(sum(counts.values()) == 75, "测试总数 75")
    rr = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."],
                        cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    out = rr.stdout + rr.stderr
    check(rr.returncode == 0 and "Ran 75 tests" in out and "\nOK" in out.replace("\r", ""), "源码树全量：Ran 75 tests OK")

    # ================= 四、闭包扫描 =================
    import day36_scan_closure as S
    _files, direct, closure = S.compute_closure()
    check(direct == {} and closure == {}, "搬家后闭包扫描：包外本地依赖 0 个")
    check(len(S.package_py_files(PKG)) == 46, "包内 .py 总数 46（11 门面 + 28 legacy + 7 tests）")

    # ================= 五、wheel 解剖 =================
    check(os.path.isfile(WHL_NEW) and os.path.getsize(WHL_NEW) == 156203, "2.2.0 wheel 存在且 156203 字节")
    check(os.path.isfile(WHL_OLD) and os.path.getsize(WHL_OLD) == 49196, "2.1.0 wheel 存在且 49196 字节")
    with zipfile.ZipFile(WHL_NEW) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        check(len(infos) == 68, "2.2.0 wheel 68 个条目")
        check(sum(1 for n in names if "/assets/" in n) == 17, "wheel 内 assets 17 个")
        check(sum(1 for n in names if "/legacy/" in n and n.endswith(".py")) == 28, "wheel 内 legacy 28 个 .py（27 模块 + __init__）")
        check(sum(1 for n in names if "/tests/" in n and n.endswith(".py")) == 7, "wheel 内 tests 7 个 .py")
        raw = sum(i.file_size for i in infos)
        comp = sum(i.compress_size for i in infos)
        check(raw == 359927 and comp == 146427, "wheel 原始 359927 / 压缩流 146427")
        # RECORD 核对
        rec_name = next(n for n in names if n.endswith(".dist-info/RECORD"))
        import csv
        import io
        rows = list(csv.reader(io.StringIO(z.read(rec_name).decode("utf-8"))))
        ok = bad = 0
        for row in rows:
            if not row or row[0] == rec_name:
                continue
            data = z.read(row[0])
            want = row[1][len("sha256="):].rstrip("=")
            got = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")
            ok += (want == got)
            bad += (want != got)
        check(len(rows) == 68 and ok == 67 and bad == 0, "RECORD 68 条 / 哈希 67 通过 / 0 失败")
        wheel_txt = z.read(next(n for n in names if n.endswith(".dist-info/WHEEL"))).decode("utf-8")
        check("Generator: setuptools" in wheel_txt and "Root-Is-Purelib: true" in wheel_txt, "WHEEL 元信息：setuptools + 纯 Python")
        check(any("assets/留言/2026-11-03_006.txt" in n for n in names), "GBK 留言 006 也进了 wheel")
    with zipfile.ZipFile(WHL_OLD) as z:
        check(len(z.namelist()) == 21, "2.1.0 wheel 21 个条目")

    # ================= 六、隔离 venv 实测数据 =================
    data = json.load(open(DATA_JSON, encoding="utf-8"))
    probe = data["new_probe"]
    check(data["old_import_rc"] == 1 and "day30_data" in data["old_import_error"],
          "旧版 2.1.0 在隔离 venv：ModuleNotFoundError: day30_data")
    check("Successfully installed shop-assistant-2.2.0" in data["new_install"], "新版 pip install . 成功")
    check(probe["version"] == "2.2.0", "venv 里版本 2.2.0")
    check(".venv36" in probe["pkg_file"] and "site-packages" in probe["pkg_file"], "venv 包路径在 site-packages")
    check(".venv36" in probe["legacy_file"] and "legacy" in probe["legacy_file"], "venv legacy 模块在包内")
    check(probe["asset_file"].replace("\\", "/").endswith("site-packages/assistant34/assets/停用词.txt"),
          "venv 里资产路径指向包内 assets/停用词.txt")
    check(probe["stopwords"] == 124, "venv 里停用词 124")
    check(probe["route"] == "task" and "查库存(番茄)=番茄 还剩 十份" in probe["reply"], "venv 里 handle 回答正确")
    check(probe["page_exists"] is True, "venv 里首页 page_path 存在")
    check(data["tests"]["ran"] == 75 and data["tests"]["ok"] is True and data["tests"]["rc"] == 0,
          "venv 安装态 75 个测试 OK")
    check(data["console_version"] == "assistant34 2.2.0", "shop-assistant.exe --version 输出 2.2.0")
    check(any("查库存(番茄)=番茄 还剩 十份" in ln for ln in data["ask_output"]), "venv 里 -m assistant34 --ask 回答正确")
    check(data["log_created_in_cwd"] is True and data["log_polluted_site_packages"] is False,
          "日志写运行目录、未污染 site-packages")
    check("Version: 2.2.0" in data["pip_show"]["version"], "pip show 版本 2.2.0")
    sp = os.path.join(HERE, ".venv36", "Lib", "site-packages")
    check(os.path.isfile(os.path.join(sp, "assistant34", "legacy", "day30_data.py")), "venv 磁盘上确实有 legacy/day30_data.py")
    check(os.path.isfile(os.path.join(sp, "assistant34", "assets", "停用词.txt")), "venv 磁盘上确实有 assets/停用词.txt")
    installed_init = open(os.path.join(sp, "assistant34", "__init__.py"), encoding="utf-8").read()
    check("sys.path.append" not in installed_init, "venv 里的 __init__.py 无桥接")

    # ================= 手算数字复核 =================
    check(round(27 / 11, 2) == 2.45, "手算 27 ÷ 11 = 2.45 倍")
    check(round(100.0 * 16 / 27, 1) == 59.3, "手算漏搬 16 ÷ 27 = 59.3%")
    check(round(100.0 * 211027 / 359927, 1) == 58.6, "手算 legacy 占比 58.6%")
    check(round(100.0 * 146427 / 359927, 1) == 40.7, "手算压缩流占比 40.7%")
    check(round(100.0 * 156203 / 359927, 1) == 43.4, "手算整包占比 43.4%")
    check(round(156203 / 49196, 2) == 3.18, "手算 2.1.0→2.2.0 整包 3.18 倍")
    check(round(0.99 ** 75, 4) == 0.4706 and round(0.99 ** 69, 4) == 0.4998, "手算 0.99^75=0.4706 / 0.99^69=0.4998")
    check(156203 - 146427 == 9776, "手算 zip 开销 9776 字节")

    # ================= 文档 =================
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("pip install ." in readme and "pip install -e ." in readme and "2.2.0" in readme, "README 写明两种安装与 2.2.0")
    req = [ln.strip() for ln in open(os.path.join(HERE, "requirements.txt"), encoding="utf-8") if ln.strip() and not ln.strip().startswith("#")]
    check(req == [], "requirements.txt 仍为空依赖")

    total = len(passed) + len(failed)
    print("自检结果：%d / %d 项通过" % (len(passed), total))
    if failed:
        print("未通过：")
        for m in failed:
            print("  ✗ " + m)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
