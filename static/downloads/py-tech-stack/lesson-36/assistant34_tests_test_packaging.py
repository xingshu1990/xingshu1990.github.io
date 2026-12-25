# -*- coding: utf-8 -*-
"""
test_packaging.py —— 第 36 课新增：打包测试（6 个测试）

单元测试测「算得对不对」，交付测试测「文件齐不齐」，
打包测试测「搬进包里的东西全不全、有没有偷偷指回项目根」。

这 6 个测试在「源码树（code/）」和「pip install . 装好的 venv」里都必须全绿：
    01 包里没有任何 sys.path 操作（第 35 课的桥接已删干净）
    02 包里没有指向包外老模块的绝对导入（AST 扫包内全部 .py）
    03 legacy 子包 = 27 个老模块，且与 LEGACY_MODULES 清单一致
    04 assets 4 项数据齐全（停用词 / 留言 / 标注留言.csv / 团长留言80.csv）+ 页面
    05 老模块真的从包内加载（__file__ 在包目录下；NOTE_DIR / CORPUS 指向 assets）
    06 换个无关目录、隔离模式子进程 import 也能答对（-I 不认 PYTHONPATH 与当前目录）

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_packaging -v
"""
import ast
import os
import re
import subprocess
import sys
import tempfile
import unittest

import assistant34
from assistant34 import resources

# 本文件在 assistant34/tests/ 下：上两级就是 assistant34/ 包目录
PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY_DIR = os.path.join(PKG_DIR, "legacy")
ASSETS_DIR = os.path.join(PKG_DIR, "assets")
OLD_MODULE_RE = re.compile(r"^day\d+_\w+$")          # 老模块命名：day16_clean / day30_data ...


def all_package_py_files():
    """包内全部 .py（跳过 __pycache__），返回绝对路径列表。"""
    out = []
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".py"):
                out.append(os.path.join(root, f))
    return sorted(out)


def count_data_rows(path):
    """数 CSV 数据行（去掉表头），返回行数。"""
    with open(path, encoding="utf-8-sig") as f:
        lines = [ln for ln in f.read().splitlines() if ln.strip()]
    return len(lines) - 1


class TestPackaging(unittest.TestCase):
    """打包体检：包自己带着全部依赖，不靠项目根目录施舍"""

    def test_01_no_sys_path_operations(self):
        """包内任何 .py 的代码里都不许真的去动 sys.path（桥接、临时加路径都算；注释/字符串里提到不算）"""
        offenders = []
        for p in all_package_py_files():
            with open(p, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=p)
            for node in ast.walk(tree):
                # 只看真正的代码：sys.path / _sys.path 这种属性访问（注释、文档字符串里的 "sys.path" 不算）
                if (isinstance(node, ast.Attribute) and node.attr == "path"
                        and isinstance(node.value, ast.Name) and node.value.id in ("sys", "_sys")):
                    offenders.append("%s:%d" % (os.path.relpath(p, PKG_DIR), node.lineno))
        self.assertEqual(offenders, [], "这些位置还在动 sys.path：%s" % offenders)

    def test_02_no_absolute_old_module_imports(self):
        """AST 扫描：所有 import 语句里不能有 `import dayNN_x` / `from dayNN_x import`（level=0 且是包外老模块）"""
        offenders = []
        for p in all_package_py_files():
            with open(p, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=p)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                    names = [node.module.split(".")[0]]
                else:
                    names = []
                for name in names:
                    if OLD_MODULE_RE.match(name):
                        offenders.append("%s:%d %s" % (os.path.relpath(p, PKG_DIR), node.lineno, name))
        self.assertEqual(offenders, [], "还有绝对导入老模块：%s" % offenders)

    def test_03_legacy_subpackage_has_27_modules(self):
        """legacy 子包里正好 27 个老模块（不含 __init__.py），且与 __init__.py 的清单一致"""
        from assistant34 import legacy
        on_disk = sorted(f[:-3] for f in os.listdir(LEGACY_DIR)
                         if f.endswith(".py") and f != "__init__.py")
        self.assertEqual(len(on_disk), 27)
        self.assertEqual(on_disk, sorted(legacy.LEGACY_MODULES))
        self.assertIn("day16_clean", on_disk)
        self.assertIn("day30_data", on_disk)
        self.assertIn("day32_assistant", on_disk)

    def test_04_assets_complete(self):
        """4 项运行时数据 + 页面都在包内 assets/ 下，内容没搬坏"""
        sw = resources.asset_path("停用词.txt")
        notes = resources.asset_path("留言")
        corpus = resources.asset_path("标注留言.csv")
        corpus80 = resources.asset_path("团长留言80.csv")
        page = resources.asset_path("day33_page.html")
        for p in (sw, corpus, corpus80, page):
            self.assertTrue(os.path.isfile(p), p)
        for p in (sw, notes, corpus, corpus80, page):
            self.assertTrue(os.path.abspath(p).startswith(ASSETS_DIR), p)
        with open(sw, encoding="utf-8") as f:
            words = [ln.strip() for ln in f if ln.strip()]
        self.assertEqual(len(words), 127)          # 文件 127 行非空
        self.assertEqual(len(set(words)), 124)     # 去重后 124 个（有 3 个重复词）
        txts = [f for f in os.listdir(notes) if f.endswith(".txt")]
        self.assertEqual(len(txts), 12)
        self.assertEqual(count_data_rows(corpus), 40)
        self.assertEqual(count_data_rows(corpus80), 81)

    def test_05_legacy_modules_load_from_package(self):
        """老模块不是从 code/ 加载的：__file__ 在包内，数据路径指向 assets/"""
        from assistant34.legacy import day16_clean, day17_data, day18_data, day21_data, day30_data
        for mod in (day16_clean, day17_data, day18_data, day21_data, day30_data):
            self.assertTrue(os.path.abspath(mod.__file__).startswith(LEGACY_DIR), mod.__file__)
        self.assertEqual(len(day16_clean.STOPWORDS), 124)
        self.assertTrue(os.path.abspath(day17_data.NOTE_DIR).startswith(ASSETS_DIR))
        self.assertTrue(os.path.abspath(day18_data.CORPUS).startswith(ASSETS_DIR))
        self.assertTrue(os.path.abspath(day21_data.CORPUS).startswith(ASSETS_DIR))
        self.assertTrue(hasattr(day30_data, "PRICE"))

    def test_06_isolated_subprocess_from_other_dir(self):
        """换个无关目录、开隔离模式（-I：不认 PYTHONPATH、不把当前目录放进 sys.path）也能答对"""
        # Windows 下子进程的管道默认按 GBK 编码输出；-I 又会让子进程忽略 PYTHONIOENCODING，
        # 所以在子进程代码里自己把 stdout 切到 UTF-8，父进程才能按 utf-8 解码中文
        code = ("import sys; sys.stdout.reconfigure(encoding='utf-8'); "
                "import assistant34; "
                "r = assistant34.handle('M03', '番茄还有货吗？'); "
                "print(r['route'], r['reply'])")
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp,
                               capture_output=True, text=True, encoding="utf-8", timeout=90)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("task", r.stdout)
        self.assertIn("查库存(番茄)=番茄 还剩 十份", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
