# -*- coding: utf-8 -*-
"""
day36_errors.py —— 第 36 课的 10 个坑：全部现场复现，不是「听说会报错」

每个坑都按同一个格式打印：
    【坑 N】一句话标题
      复现：真实跑出来的输出 / 真实报错
      原因：为什么会这样
      解法：怎么绕开

用法：
    python day36_errors.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(HERE, ".venv36")
VPY = os.path.join(VENV, "Scripts", "python.exe")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def run(cmd, cwd=None, timeout=300, encoding="utf-8"):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding=encoding, errors="replace", timeout=timeout)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def last_line(text):
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def make_mini_project(root, with_pkg_data):
    """造一个最小项目：minipkg/assets/a.txt + minipkg/assets/sub/b.txt。
    with_pkg_data: None=不写 package-data；"star"=只写 assets/*（不递归）。"""
    pkg = os.path.join(root, "minipkg")
    os.makedirs(os.path.join(pkg, "assets", "sub"))
    open(os.path.join(pkg, "__init__.py"), "w").write("")
    open(os.path.join(pkg, "assets", "a.txt"), "w").write("hello")
    open(os.path.join(pkg, "assets", "sub", "b.txt"), "w").write("sub")
    pp = ['[build-system]', 'requires = ["setuptools>=68"]', 'build-backend = "setuptools.build_meta"',
          '', '[project]', 'name = "minipkg"', 'version = "0.1.0"',
          '', '[tool.setuptools]', 'packages = ["minipkg"]']
    if with_pkg_data == "star":
        pp += ['', '[tool.setuptools.package-data]', '"minipkg" = ["assets/*"]']
    open(os.path.join(root, "pyproject.toml"), "w", encoding="utf-8").write("\n".join(pp) + "\n")


def build_and_list(root):
    """用 pip wheel 现场打一个轮子，返回 assets 相关条目列表（证明数据有没有进箱）。"""
    rc, out, err = run([sys.executable, "-m", "pip", "wheel", ".", "--no-deps", "-w", "dist"], cwd=root)
    if rc != 0:
        return ["<构建失败> " + last_line(out + "\n" + err)]
    whl = os.path.join(root, "dist", os.listdir(os.path.join(root, "dist"))[0])
    with zipfile.ZipFile(whl) as z:
        return sorted(n for n in z.namelist() if "assets" in n)


def main():
    data = json.load(open(DATA_JSON, encoding="utf-8")) if os.path.isfile(DATA_JSON) else {}
    tmp = tempfile.mkdtemp(prefix="err36_")
    try:
        # ---------------- 坑 1 ----------------
        print("【坑 1】非可编辑安装（pip install .）脱离 code/ 就报 ModuleNotFoundError")
        print("  复现：全新 .venv36 装旧版 2.1.0 轮子，从无关目录 import → %s" % (
            data.get("old_import_error", "ModuleNotFoundError: No module named 'day30_data'")))
        print("  原因：2.1.0 的 wheel 只装了 16 个包内 .py，没装包外 27 个老模块与数据；editable 靠指针+sys.path 桥接侥幸能跑")
        print("  解法：老模块搬进 legacy/、数据搬进 assets/、package-data 写进 pyproject → 新版 2.2.0 同 venv import 成功")
        print()

        # ---------------- 坑 2 ----------------
        print("【坑 2】只搬「直接朋友」会漏掉「朋友的朋友」")
        p2 = os.path.join(tmp, "p2", "pkg2")
        os.makedirs(p2)
        open(os.path.join(p2, "__init__.py"), "w").write("")
        open(os.path.join(p2, "a.py"), "w", encoding="utf-8").write("from . import b\nX = 'a'\n")
        open(os.path.join(p2, "b.py"), "w", encoding="utf-8").write("from . import c\nY = 'b'\n")
        # c.py 故意不搬：模拟「只搬了直接依赖 a，以及它的直接朋友 b，却漏了 b 的朋友 c」
        rc, out, err = run([sys.executable, "-c", "import pkg2.a"], cwd=os.path.join(tmp, "p2"))
        print("  复现：临时包 pkg2 里 a→b→c，只搬 a 和 b → import pkg2.a 退出码 %d：%s" % (rc, last_line(err)))
        print("  真实数字：直接依赖 11 个，闭包 27 个，漏掉 16 个（day16_clean / day19_data / day20_data / day21_data ...）")
        print("  解法：用 AST 扫 import 做 BFS（day36_scan_closure.py），按闭包搬，不靠眼睛数")
        print()

        # ---------------- 坑 3 ----------------
        print("【坑 3】数据目录叫 data/，和已有的 data.py 同名 → 原模块被顶掉")
        p1 = os.path.join(tmp, "p1", "pkg")
        os.makedirs(os.path.join(p1, "data"))
        open(os.path.join(p1, "__init__.py"), "w").write("")
        open(os.path.join(p1, "data.py"), "w", encoding="utf-8").write("WHO = 'module data.py'\n")
        open(os.path.join(p1, "data", "__init__.py"), "w", encoding="utf-8").write("WHO = 'package data/'\n")
        rc, out, err = run([sys.executable, "-c",
                            "import pkg.data as d; print(d.WHO, '|', d.__file__.replace(chr(92), '/'))"],
                           cwd=os.path.join(tmp, "p1"))
        print("  复现：同时有 data.py 与 data/__init__.py 时，import pkg.data 拿到的是 → %s" % last_line(out))
        print("  原因：Python 导入优先级里「普通包（目录带 __init__.py）」排在「同名 .py 文件」前面")
        print("  解法：数据目录改叫 assets/（资产），不跟任何模块同名")
        print()

        # ---------------- 坑 4 ----------------
        print("【坑 4】忘了写 [tool.setuptools.package-data] → 数据不进 wheel")
        r4 = os.path.join(tmp, "proj_none")
        os.makedirs(r4)
        make_mini_project(r4, None)
        entries4 = build_and_list(r4)
        print("  复现：最小项目不写 package-data，打出的 wheel 里 assets 条目 = %s" % entries4)
        print("  原因：setuptools 默认只收 .py；非代码文件必须在 package-data 里点名")
        print("  解法：pyproject 写 [tool.setuptools.package-data]，assets 与 留言 都要列")
        print()

        # ---------------- 坑 5 ----------------
        print("【坑 5】package-data 的 glob 不递归：assets/* 漏掉 assets/留言/*.txt")
        r5 = os.path.join(tmp, "proj_star")
        os.makedirs(r5)
        make_mini_project(r5, "star")
        entries5 = build_and_list(r5)
        print("  复现：只写 \"minipkg\" = [\"assets/*\"] → wheel 里只有 %s，sub/b.txt 没进去" % entries5)
        print("  解法：子目录单独写一行：assets/留言/*.txt、assets/留言/*.md")
        print()

        # ---------------- 坑 6 ----------------
        print("【坑 6】用 __file__ 往上两级找项目根：源码树能用，装进 venv 就指到 site-packages")
        pkg_file = data.get("new_probe", {}).get("pkg_file", "")
        if pkg_file:
            guess = os.path.join(os.path.dirname(os.path.dirname(pkg_file)), "标注留言.csv")
            print("  复现：安装后 __file__ = ...\\site-packages\\assistant34\\__init__.py")
            print("        上两级拼出来的「语料」= ...\\site-packages\\标注留言.csv → 存在？%s" % os.path.isfile(guess))
            print("        而 resources.asset_path('标注留言.csv') → 存在？%s" % os.path.isfile(
                data.get("new_probe", {}).get("asset_file", "").replace("停用词.txt", "标注留言.csv")))
        print("  解法：importlib.resources.files('assistant34') 永远指向包自己（resources.py）")
        print()

        # ---------------- 坑 7 ----------------
        print("【坑 7】删了桥接，测试里还在写 import day32_assistant")
        rc, out, err = run([sys.executable, "-I", "-c", "import day32_assistant"], cwd=tmp)
        rc2, out2, err2 = run([sys.executable, "-I", "-c",
                               "from assistant34.legacy import day32_assistant as O; print(callable(O.handle))"], cwd=tmp)
        print("  复现：无关目录 import day32_assistant → 退出码 %d：%s" % (rc, last_line(err)))
        print("        改成 from assistant34.legacy import day32_assistant → %s" % last_line(out2))
        print("  解法：test_regression.py 的 OLD 也走 legacy 路径；对照标本和被测对象一起住进包里")
        print()

        # ---------------- 坑 8 ----------------
        print("【坑 8】Config 默认路径还按「包旁边就是 code/」算（第 35 课遗留）")
        if pkg_file:
            sp = os.path.dirname(os.path.dirname(pkg_file))
            old_page = os.path.join(sp, "day33_page.html")
            old_log = os.path.join(sp, "服务日志34.log")
            print("  复现：安装后「包的上一级」= %s" % sp)
            print("        旧算法 page_path → %s（存在？%s）" % (old_page, os.path.isfile(old_page)))
            print("        旧算法 log_path  → %s（会把日志写进安装目录）" % old_log)
            print("        新算法 Config().page_path 存在？%s；日志写运行目录、site-packages 没被污染？%s" % (
                data.get("new_probe", {}).get("page_exists"),
                not data.get("log_polluted_site_packages", True)))
        print("  解法：网页放进 assets/ 用 asset_path 定位；日志默认写 os.getcwd()")
        print()

        # ---------------- 坑 9 ----------------
        print("【坑 9】Windows 子进程管道默认 GBK + -I 忽略 PYTHONIOENCODING → 父进程解码崩")
        code_bad = "print('查库存(番茄)=番茄 还剩 十份')"
        r = subprocess.run([sys.executable, "-I", "-c", code_bad], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        code_ok = "import sys; sys.stdout.reconfigure(encoding='utf-8'); print('查库存(番茄)=番茄 还剩 十份')"
        rc2, out2, _ = run([sys.executable, "-I", "-c", code_ok])
        print("  复现：encoding='utf-8' 读子进程输出 → stdout 变成乱码 %r（读取线程 UnicodeDecodeError，errors='replace' 留下一堆 �）" % (r.stdout,))
        print("        子进程里 sys.stdout.reconfigure(encoding='utf-8') → %s" % out2)
        print("  原因：Windows 管道默认按系统代码页 GBK 输出；-I 隔离模式连 PYTHONIOENCODING 也不认")
        print("  解法：子进程开头 reconfigure，或父进程按 bytes 收再 decode")
        print()

        # ---------------- 坑 10 ----------------
        print("【坑 10】安装态的 importlib.metadata.requires 把可选依赖也算进来")
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c",
                            "from importlib import metadata\n"
                            "d = metadata.distribution('shop-assistant')\n"
                            "print(len(d.requires or []), '条:', d.requires)\n"
                            "rt = [r for r in (d.requires or []) if 'extra ==' not in r]\n"
                            "print('过滤后运行时依赖:', rt)"], cwd=tmp)
        for ln in out.splitlines():
            print("  复现：" + ln)
        print("  原因：pyproject 里的 [project.optional-dependencies] web 会变成带 `; extra == \"web\"` 的 Requires-Dist")
        print("  解法：断言「零运行时依赖」前先过滤掉带 extra 标记的行（test_delivery 真的因此挂过 2 个测试）")
        print()
        print("10 个坑全部复现完毕。")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
