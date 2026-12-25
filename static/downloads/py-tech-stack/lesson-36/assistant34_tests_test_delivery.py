# -*- coding: utf-8 -*-
"""
test_delivery.py —— 第 35 课新增、第 36 课升级：交付测试（7 个测试）

单元测试不只测「代码算得对不对」，也可以测「交付物齐不齐、说的和做的一不一样」：
    版本号一致      pyproject / METADATA 的 version  ==  assistant34.__version__
    发行名 ≠ 导入名  shop-assistant（pip 用）  vs  assistant34（import 用）
    0 第三方依赖    dependencies == []，并且写清 requires-python
    施工队齐全      build-backend = setuptools.build_meta
    命令行入口      [project.scripts] 指向的函数真的能 import、能调用
    说明书与配料表  README 写了关键命令；requirements.txt 没有任何要装的包
    -m 能跑         python -m assistant34 --version 输出 "assistant34 2.2.0"

第 36 课升级：同一套测试要在两种环境里都能跑
    ① 源码树（code/）：直接读 pyproject.toml / README.md / requirements.txt
    ② 已安装的 venv：包在 site-packages 里，旁边没有 pyproject.toml →
      改用 importlib.metadata 读已安装发行包的元数据（METADATA / entry_points / WHEEL）
    数据来源不同，断言的还是同一件事。这就是「安装态测试」与「源码树测试」的差别。

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_delivery -v
"""
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from importlib import import_module, metadata

import assistant34

# tests/test_delivery.py → 上两级是 assistant34/，再上一级是「项目根」（源码树 = code/；安装后 = site-packages/）
PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PKG_DIR)
PYPROJECT = os.path.join(ROOT, "pyproject.toml")
SOURCE_TREE = os.path.isfile(PYPROJECT)          # 有 pyproject.toml 就是源码树模式
DIST_NAME = "shop-assistant"


def project_meta():
    """
    把两种环境的「身份证」统一成同一本字典，键固定：
        mode / name / version / requires_python / dependencies /
        scripts / readme / requirements_lines / build_backend / build_requires
    """
    if SOURCE_TREE:
        with open(PYPROJECT, "rb") as f:               # tomllib 只收二进制模式打开的文件
            data = tomllib.load(f)
        p = data["project"]
        bs = data["build-system"]
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        with open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8") as f:
            req_lines = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
        return {
            "mode": "源码树：读 pyproject.toml / README.md / requirements.txt",
            "name": p["name"],
            "version": p["version"],
            "requires_python": p["requires-python"],
            "dependencies": list(p["dependencies"]),
            "scripts": dict(p["scripts"]),
            "readme": readme,
            "requirements_lines": req_lines,
            "build_backend": bs["build-backend"],
            "build_requires": list(bs["requires"]),
        }
    # ---- 安装态：包里没有 pyproject.toml，去问 pip 装好的发行包元数据 ----
    dist = metadata.distribution(DIST_NAME)
    md = dist.metadata
    scripts = {ep.name: ep.value for ep in dist.entry_points if ep.group == "console_scripts"}
    wheel_text = dist.read_text("WHEEL") or ""
    # dist.requires 会把可选依赖（optional-dependencies）也列出来，带 `; extra == "web"` 标记；
    # 运行时依赖只算「没有 extra 标记」的那些 → 本包应为空
    runtime_reqs = [r for r in (dist.requires or []) if "extra ==" not in r]
    return {
        "mode": "安装态：读 importlib.metadata（METADATA / entry_points / WHEEL）",
        "name": md["Name"],
        "version": md["Version"],
        "requires_python": md["Requires-Python"],
        "dependencies": list(runtime_reqs),         # 没有运行时 Requires-Dist → 空列表
        "scripts": scripts,
        "readme": md.get_payload(),                 # setuptools 把 README 原文放进 METADATA 正文
        "requirements_lines": list(runtime_reqs),   # 安装后没有 requirements.txt，用 Requires-Dist 等价核对
        "build_backend": "setuptools.build_meta" if "Generator: setuptools" in wheel_text else wheel_text.strip(),
        "build_requires": ["setuptools (WHEEL Generator)"] if "Generator: setuptools" in wheel_text else [],
    }


class TestDelivery(unittest.TestCase):
    """交付一致性：文件之间不能互相打架（源码树与安装态跑同一套断言）"""

    def test_01_version_matches_pyproject(self):
        """版本号必须等于包里 __version__（否则 pip show 和程序自报对不上）"""
        meta = project_meta()
        self.assertEqual(meta["version"], assistant34.__version__)
        self.assertEqual(assistant34.__version__, "2.2.0")

    def test_02_distribution_name_is_not_import_name(self):
        """发行名是 shop-assistant（可带连字符），导入名是 assistant34"""
        meta = project_meta()
        self.assertEqual(meta["name"], "shop-assistant")
        self.assertTrue(hasattr(assistant34, "handle"))

    def test_03_zero_runtime_dependencies(self):
        """承诺纯标准库：依赖必须是空列表，requires-python 写清楚"""
        meta = project_meta()
        self.assertEqual(meta["dependencies"], [])
        self.assertEqual(meta["requires_python"], ">=3.11")

    def test_04_build_system_declared(self):
        """打包必须有施工队：源码树看 build-system 两块；安装态看 WHEEL 的 Generator 与纯 Python 标记"""
        meta = project_meta()
        self.assertEqual(meta["build_backend"], "setuptools.build_meta")
        self.assertTrue(any("setuptools" in r for r in meta["build_requires"]), meta["build_requires"])
        if not SOURCE_TREE:
            dist = metadata.distribution(DIST_NAME)
            wheel_text = dist.read_text("WHEEL") or ""
            self.assertIn("Root-Is-Purelib: true", wheel_text)

    def test_05_console_script_target_importable(self):
        """scripts 写的 '模块:函数' 必须真能导入、真能调用"""
        scripts = project_meta()["scripts"]
        self.assertEqual(scripts["shop-assistant"], "assistant34.__main__:main")
        mod_name, func_name = scripts["shop-assistant"].split(":")
        mod = import_module(mod_name)
        self.assertTrue(callable(getattr(mod, func_name)))

    def test_06_readme_and_requirements(self):
        """README 写了关键命令；配料表没有任何要装的包（安装态用 Requires-Dist 等价核对）"""
        meta = project_meta()
        for key in ("pip install -e .", "pip install .", "python -m unittest", "python -m assistant34"):
            self.assertIn(key, meta["readme"])
        self.assertEqual(meta["requirements_lines"], [],
                         "应该为空依赖，实际有：%s" % meta["requirements_lines"])

    def test_07_python_dash_m_version(self):
        """python -m assistant34 --version 能跑，输出 assistant34 2.2.0（安装态故意换个无关目录跑）"""
        cwd = ROOT if SOURCE_TREE else tempfile.gettempdir()
        r = subprocess.run([sys.executable, "-m", "assistant34", "--version"],
                           cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "assistant34 2.2.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
