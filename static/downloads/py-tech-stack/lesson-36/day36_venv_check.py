# -*- coding: utf-8 -*-
"""
day36_venv_check.py —— 全新隔离 venv 验收：同一个新环境，先装旧版看它怎么挂，再装新版看它怎么过

为什么要建「全新 venv」：
    主环境 code/ 里装着可编辑版（pip install -e .），而且当前目录就是 code/，
    老模块、数据文件、pyproject 全在旁边——在主环境测「能不能独立运行」是自欺欺人。
    新建一个空 venv，里面只有 pip，没有 code/ 在 sys.path 里，
    再故意从「无关目录」用隔离模式（-I）运行，才能证明包真的自给自足。

验收流程（全部真实执行，输出写进 交付数据36.json 供 day36_check.py 核对）：
    ① 建 .venv36（已存在就复用）
    ② 装旧轮子 shop_assistant-2.1.0-py3-none-any.whl → 从无关目录 import → 记录报错
    ③ 卸载旧版 → 在 code/ 下 `pip install .`（非可编辑）→ 记录 Successfully installed
    ④ 从无关目录验证：版本 / 包路径 / legacy 路径 / assets 路径 / handle 回答 / 首页 / 日志位置
    ⑤ 验证命令行：shop-assistant.exe --version、python -m assistant34 --ask
    ⑥ 在无关目录跑「安装后的 75 个测试」
    ⑦ pip show 看安装位置

用法：
    python day36_venv_check.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(HERE, ".venv36")
VPY = os.path.join(VENV, "Scripts", "python.exe")
VEXE = os.path.join(VENV, "Scripts", "shop-assistant.exe")
SP = os.path.join(VENV, "Lib", "site-packages")
OLD_WHL = os.path.join(HERE, "dist", "shop_assistant-2.1.0-py3-none-any.whl")
OUT_JSON = os.path.join(HERE, "交付数据36.json")


def run(cmd, cwd=None, timeout=300):
    """统一跑子进程：强制 UTF-8，返回 (returncode, stdout, stderr)。"""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=env)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def last_line(text):
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def find_line(text, keyword):
    for ln in text.splitlines():
        if keyword in ln:
            return ln.strip()
    return ""


def main():
    data = {"venv": ".venv36"}

    # ---------- ① 建 venv ----------
    if not os.path.isfile(VPY):
        rc, out, err = run([sys.executable, "-m", "venv", VENV])
        assert rc == 0, err
    rc, out, _ = run([VPY, "--version"])
    data["python"] = out
    print("① 隔离 venv：%s（%s）" % (VENV, out))

    # ---------- ② 装旧版 2.1.0，复现失败 ----------
    run([VPY, "-m", "pip", "uninstall", "-y", "shop-assistant"])
    rc, out, err = run([VPY, "-m", "pip", "install", OLD_WHL])
    assert rc == 0, err
    data["old_install"] = find_line(out, "Successfully installed") or last_line(out)

    tmp = tempfile.mkdtemp(prefix="venv36_run_")
    try:
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c",
                            "import assistant34; print(assistant34.__version__)"], cwd=tmp)
        data["old_import_rc"] = rc
        data["old_import_error"] = last_line(err) or out
        print("② 旧版 2.1.0 从无关目录 import：退出码 %d，报错：%s" % (rc, data["old_import_error"]))

        # ---------- ③ 卸载旧版，非可编辑安装新版 ----------
        run([VPY, "-m", "pip", "uninstall", "-y", "shop-assistant"])
        rc, out, err = run([VPY, "-m", "pip", "install", "."], cwd=HERE, timeout=600)
        assert rc == 0, err
        data["new_install"] = find_line(out, "Successfully installed") or last_line(out)
        print("③ 新版 pip install .（非可编辑）：%s" % data["new_install"])

        # ---------- ④ 无关目录验证 ----------
        probe = (
            "import json, os, assistant34\n"
            "from assistant34 import resources\n"
            "from assistant34.legacy import day30_data as D30, day16_clean as C16\n"
            "r = assistant34.handle('M03', '番茄还有货吗？')\n"
            "cfg = assistant34.Config()\n"
            "info = {\n"
            "  'version': assistant34.__version__,\n"
            "  'pkg_file': assistant34.__file__,\n"
            "  'legacy_file': D30.__file__,\n"
            "  'asset_file': resources.asset_path('停用词.txt'),\n"
            "  'stopwords': len(C16.STOPWORDS),\n"
            "  'route': r['route'], 'reply': r['reply'],\n"
            "  'page_exists': os.path.isfile(cfg.page_path),\n"
            "  'page_path': cfg.page_path,\n"
            "  'log_path': cfg.log_path,\n"
            "}\n"
            "print(json.dumps(info, ensure_ascii=False))\n"
        )
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c", probe], cwd=tmp)
        assert rc == 0, err
        info = json.loads(last_line(out))
        data["new_probe"] = info
        print("④ 新版从无关目录 import：版本 %s" % info["version"])
        print("   包路径  ：%s" % info["pkg_file"])
        print("   legacy  ：%s" % info["legacy_file"])
        print("   资产    ：%s" % info["asset_file"])
        print("   问答    ：[%s] %s" % (info["route"], info["reply"]))
        print("   首页存在：%s ｜ 日志默认：%s" % (info["page_exists"], info["log_path"]))

        # ---------- ⑤ 命令行 ----------
        rc, out, err = run([VEXE, "--version"], cwd=tmp)
        data["console_version"] = out or err
        rc2, out2, err2 = run([VPY, "-I", "-X", "utf8", "-m", "assistant34", "--ask", "番茄还有货吗？"], cwd=tmp)
        data["ask_rc"] = rc2
        data["ask_output"] = [ln for ln in out2.splitlines() if ln.strip()]
        data["log_created_in_cwd"] = os.path.isfile(os.path.join(tmp, "服务日志34.log"))
        data["log_polluted_site_packages"] = os.path.isfile(os.path.join(SP, "服务日志34.log"))
        print("⑤ shop-assistant.exe --version → %s" % data["console_version"])
        print("   python -m assistant34 --ask → %s" % " / ".join(data["ask_output"]))
        print("   日志写进运行目录：%s ｜ 污染 site-packages：%s" % (
            data["log_created_in_cwd"], data["log_polluted_site_packages"]))

        # ---------- ⑥ 安装后的 75 个测试 ----------
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-m", "unittest", "discover",
                            "-s", os.path.join(SP, "assistant34", "tests"), "-t", SP], cwd=tmp)
        m = re.search(r"Ran (\d+) tests in ([\d.]+)s", out + "\n" + err)
        data["tests"] = {
            "rc": rc,
            "ran": int(m.group(1)) if m else 0,
            "seconds": float(m.group(2)) if m else 0.0,
            "ok": ("OK" in (out + err).splitlines()[-1]) if (out + err).splitlines() else False,
            "tail": [ln for ln in (out + "\n" + err).splitlines() if ln.strip()][-3:],
        }
        print("⑥ 安装态 75 个测试：Ran %d tests in %.3fs，rc=%d，结果=%s" % (
            data["tests"]["ran"], data["tests"]["seconds"], rc,
            "OK" if data["tests"]["ok"] else "FAILED"))

        # ---------- ⑦ pip show ----------
        rc, out, err = run([VPY, "-m", "pip", "show", "shop-assistant"])
        data["pip_show"] = {
            "version": find_line(out, "Version:"),
            "location": find_line(out, "Location:"),
        }
        print("⑦ pip show：%s ｜ %s" % (data["pip_show"]["version"], data["pip_show"]["location"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("已写入：%s" % OUT_JSON)
    return 0


if __name__ == "__main__":
    sys.exit(main())
