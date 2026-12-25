# -*- coding: utf-8 -*-
"""
day35_check.py —— 第 35 课自检：交付文件、测试、wheel、三框架对照数据逐项核对

分组：
    A 交付三件套 + 命令行入口（14 项）
    B 测试（4 项）
    C 安装与 wheel（6 项）
    D 三框架对照实验数据（9 项）
    E 产物与脚本（6 项）

运行（在 code/ 目录下）：python day35_check.py
"""
import json
import os
import subprocess
import sys
import tomllib
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
LESSONS = os.path.join(os.path.dirname(HERE), "lessons")

PASS = 0
FAIL = []


def check(cond, label):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s" % label)


def run(cmd, cwd=ROOT, timeout=180):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    import assistant34
    import assistant34.__main__ as M

    print("=" * 74)
    print("第 35 课自检：项目交付与轻量 Web 框架对照")
    print("=" * 74)

    # ================= A 交付三件套 =================
    print("\nA. 交付三件套 + 命令行入口")
    pj_path = os.path.join(ROOT, "pyproject.toml")
    check(os.path.isfile(pj_path), "pyproject.toml 存在")
    data = tomllib.load(open(pj_path, "rb"))
    p = data["project"]
    check(p["name"] == "shop-assistant", "发行名 name = shop-assistant")
    check(p["version"] == assistant34.__version__ == "2.1.0",
          "版本号三处一致：pyproject = __version__ = 2.1.0")
    check(p["dependencies"] == [], "运行时依赖 dependencies = []（0 个）")
    check(p["requires-python"] == ">=3.11", "requires-python = >=3.11")
    bs = data["build-system"]
    check(bs["build-backend"] == "setuptools.build_meta" and "setuptools>=68" in bs["requires"],
          "build-system：setuptools>=68 + setuptools.build_meta")
    check(p["scripts"]["shop-assistant"] == "assistant34.__main__:main",
          "[project.scripts] shop-assistant -> assistant34.__main__:main")
    check(callable(M.main), "__main__.main 可调用")
    check(data["tool"]["setuptools"]["packages"] == ["assistant34", "assistant34.tests"],
          "setuptools.packages 只列 assistant34 与 tests")

    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    check(all(k in readme for k in ("pip install -e .", "python -m unittest",
                                    "python -m assistant34", "/api/chat", "已知局限")),
          "README 含安装 / 测试 / 启动 / 契约 / 已知局限五类内容")
    req_lines = [ln.strip() for ln in open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8")
                 if ln.strip() and not ln.strip().startswith("#")]
    check(req_lines == [], "requirements.txt 没有任何要安装的包（空依赖）")
    weblines = [ln.strip() for ln in open(os.path.join(ROOT, "requirements-web.txt"), encoding="utf-8")
                if ln.strip() and not ln.strip().startswith("#")]
    check(len(weblines) == 4 and all("==" in x for x in weblines),
          "requirements-web.txt 4 个包全部用 == 锁定版本")

    rc, out = run([sys.executable, "-m", "assistant34", "--version"])
    check(rc == 0 and out.strip() == "assistant34 2.1.0", "python -m assistant34 --version → assistant34 2.1.0")
    rc, out = run([sys.executable, "-m", "assistant34", "--ask", "番茄还有货吗？"])
    check(rc == 0 and "查库存(番茄)=番茄 还剩 十份" in out, "python -m assistant34 --ask 能问答")
    rc, out = run([sys.executable, "-m", "assistant34", "不存在的参数"])
    check(rc == 2 and "不认识的参数" in out, "未知参数 → 退出码 2 + 用法提示")

    # ================= B 测试 =================
    print("\nB. 测试")
    rc, out = run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."])
    check(rc == 0 and "Ran 69 tests" in out and "\nOK" in out, "全量测试 Ran 69 tests / OK")
    check("62" not in out.split("Ran ")[1].split(" ")[0], "测试数从 62 涨到 69（不是 62）")
    rc2, out2 = run([sys.executable, "-m", "unittest", "assistant34.tests.test_delivery"])
    check(rc2 == 0 and "Ran 7 tests" in out2, "test_delivery 单独跑 Ran 7 tests / OK")
    check("2.1.0" in open(os.path.join(ROOT, "assistant34", "tests", "test_regression.py"), encoding="utf-8").read(),
          "test_regression 的版本断言已同步到 2.1.0")

    # ================= C 安装与 wheel =================
    print("\nC. 安装与 wheel")
    rc, out = run([sys.executable, "-m", "pip", "show", "shop-assistant"])
    check(rc == 0 and "Version: 2.1.0" in out and "Editable project location:" in out,
          "pip show shop-assistant：2.1.0 且为可编辑安装")
    dist = os.path.join(ROOT, "dist")
    whls = sorted(f for f in os.listdir(dist) if f.endswith(".whl")) if os.path.isdir(dist) else []
    check(len(whls) == 1 and whls[0] == "shop_assistant-2.1.0-py3-none-any.whl",
          "dist/ 里有 shop_assistant-2.1.0-py3-none-any.whl")
    if whls:
        whl = os.path.join(dist, whls[0])
        z = zipfile.ZipFile(whl)
        names = z.namelist()
        check(len(names) == 21 and os.path.getsize(whl) == 49196, "wheel 21 个条目 / 49,196 字节")
        meta = z.read([n for n in names if n.endswith("METADATA")][0]).decode("utf-8")
        check("Name: shop-assistant" in meta and "Version: 2.1.0" in meta
              and "Requires-Python: >=3.11" in meta, "METADATA 三行关键字段正确")
        ep = z.read([n for n in names if n.endswith("entry_points.txt")][0]).decode("utf-8")
        check("shop-assistant = assistant34.__main__:main" in ep, "wheel 带 console script 入口")
        check(not any(n.endswith("/day30_data.py") for n in names),
              "wheel 不含包外老模块 day30_data.py（已知局限：仅支持可编辑安装）")
    pkg = os.path.join(ROOT, "assistant34")
    pyfiles = [os.path.join(b, f) for b, _d, fs in os.walk(pkg) if "__pycache__" not in b
               for f in fs if f.endswith(".py")]
    check(len(pyfiles) == 16 and sum(os.path.getsize(f) for f in pyfiles) == 107072,
          "包源码 16 个 .py 文件 / 107,072 字节")

    # ================= D 对照实验数据 =================
    print("\nD. 三框架对照实验数据（交付数据35.json）")
    jp = os.path.join(ROOT, "交付数据35.json")
    check(os.path.isfile(jp), "交付数据35.json 存在")
    D = json.load(open(jp, encoding="utf-8"))
    ag = D["agreement"]
    check(ag == {"exact": 7, "core": 8, "status": 9, "total": 9},
          "三层一致性：状态码 9/9、核心契约 8/9、逐字 7/9")
    cases = D["cases"]
    check(len(cases) == 9 and sum(1 for c in cases if c["same_status"]) == 9, "9 条请求状态码全部一致")
    c5 = [c for c in cases if c["name"].startswith("05")][0]
    check(c5["results"]["标准库"]["sig"]["code"] == "BAD_TYPE"
          and c5["results"]["Flask"]["sig"]["code"] == "BAD_TYPE"
          and c5["results"]["FastAPI"]["sig"]["code"] == "BAD_REQUEST"
          and c5["same_core"] is False, "唯一核心契约差异：05 FastAPI 先校验 → BAD_REQUEST")
    c7 = [c for c in cases if c["name"].startswith("07")][0]
    check(c7["same_core"] is True and c7["same"] is False
          and c7["results"]["标准库"]["sig"]["error"] != c7["results"]["Flask"]["sig"]["error"],
          "07 的 405 状态码/code 一致，只有 error 文案不同")
    raw = D["raw_fastapi"]
    check([r["status"] for r in raw] == [400, 422, 422]
          and '"detail"' in raw[1]["body"], "裸 FastAPI：空消息 400、text=123 与缺 text 都是 422 + detail")
    lat = D["latency_ms"]
    check(set(lat) == {"标准库", "Flask", "FastAPI"} and all(lat[k]["n"] == 25 for k in lat)
          and all(0 < lat[k]["median"] < 10 for k in lat), "延迟：三门面各 25 次，中位数在 0~10ms")
    deps = D["deps"]
    check(len(deps["flask_closure"]) == 8 and len(deps["fastapi_closure"]) == 12,
          "声明依赖闭包：Flask 8 个 / FastAPI 12 个")
    check(deps["venv_total"] == 25 and deps["venv_non_pip"] == 24,
          "对照 venv 实际 25 个分布（非 pip 24 个）")
    check(D["versions"]["flask"] == "3.1.3" and D["versions"]["fastapi"] == "0.168.3"
          and D["versions"]["uvicorn"] == "0.58.0", "版本记录：flask 3.1.3 / fastapi 0.168.3 / uvicorn 0.58.0")
    imp = D["import_ms"]
    check(len(imp) == 5 and imp["flask"]["ms"] > imp["标准库 http.server"]["ms"],
          "import 耗时 5 项齐全，Flask 比标准库基线慢")

    # ================= E 产物与脚本 =================
    print("\nE. 产物与脚本")
    for fn in ("day35_read_pyproject.py", "day35_flask_app.py", "day35_fastapi_app.py",
               "day35_compare.py", "day35_handcalc.py", "day35_errors.py", "day35_check.py"):
        check(os.path.isfile(os.path.join(ROOT, fn)), "脚本存在：%s" % fn)
    hc = os.path.join(LESSONS, "_out35_handcalc.txt")
    hct = open(hc, encoding="utf-8").read() if os.path.exists(hc) else ""
    check("0.95^8 = 0.6634" in hct and "0.990^69 = 0.4998" in hct
          and "49196 字节" in hct, "手算输出含 0.95^8=0.6634、0.99^69=0.4998、整包 49196 字节")
    er = os.path.join(LESSONS, "_out35_errors.txt")
    ert = open(er, encoding="utf-8").read() if os.path.exists(er) else ""
    check(ert.count("【坑 ") == 11 and "415 Unsupported Media Type" in ert
          and "No module named 'day30_data'" in ert and "\\u756a\\u8304" in ert,
          "errors 输出含 11 个坑与三条关键证据")

    print("\n" + "=" * 74)
    total = PASS + len(FAIL)
    print("自检结果：%d / %d 项通过" % (PASS, total))
    if FAIL:
        print("未通过：")
        for f in FAIL:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
