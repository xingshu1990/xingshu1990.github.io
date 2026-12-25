# -*- coding: utf-8 -*-
"""
day34_errors.py —— 第 34 课·报错排查：包化、类、unittest 的 10 个真实坑

每个坑都真的跑一遍（子进程或 try/except），打印真实的报错类型与消息。
运行：python day34_errors.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

CODE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE_NAME = os.path.basename(os.path.abspath(__file__))


def show(title, fn):
    print("=" * 72)
    print(title)
    print("-" * 72)
    try:
        fn()
    except Exception as e:
        print("→ %s: %s" % (type(e).__name__, e))
    print()


# ---------------------------------------------------------------- 坑 1
print("坑 1｜顶层脚本里写相对导入 → ImportError: attempted relative import with no known parent package")
tmp = tempfile.mkdtemp(prefix="day34_err_")
bad = os.path.join(tmp, "bad_rel.py")
with open(bad, "w", encoding="utf-8") as f:
    f.write("from . import data as D\nprint('不会跑到这里')\n")
p = subprocess.run([sys.executable, bad], capture_output=True, text=True,
                   encoding="utf-8", errors="replace", cwd=tmp)
print("命令：python bad_rel.py（直接当脚本跑，它不属于任何包）")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
print()


# ---------------------------------------------------------------- 坑 2
print("坑 2｜包内模块直接当脚本跑 → 同样是相对导入报错；正确姿势是 python -m")
p = subprocess.run([sys.executable, os.path.join("assistant34", "service.py")],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=CODE_DIR)
print("命令：python assistant34/service.py")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
p2 = subprocess.run([sys.executable, "-m", "assistant34.config"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    cwd=CODE_DIR)
print("对照：python -m assistant34.config → 退出码", p2.returncode,
      "｜第一行：", p2.stdout.strip().split("\n")[0])
print()


# ---------------------------------------------------------------- 坑 3
print("坑 3｜在错误的目录下 import 包 → ModuleNotFoundError: No module named 'assistant34'")
parent = os.path.dirname(CODE_DIR)
p = subprocess.run([sys.executable, "-c", "import assistant34"], capture_output=True,
                   text=True, encoding="utf-8", errors="replace", cwd=parent)
print("命令：在 code/ 的上一级目录执行 python -c \"import assistant34\"")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
print("原因：Python 只在 sys.path[0]（当前目录）和安装目录里找包，assistant34 在 code/ 里，不在当前目录")
print()


# ---------------------------------------------------------------- 坑 4
print("坑 4｜方法定义忘了写 self → TypeError（调用时自动把对象塞进第一个参数）")


class NoSelf:
    def ask(text):            # 忘了写 self！
        return "OK"


try:
    NoSelf().ask("番茄还有货吗？")
except Exception as e:
    print("→ %s: %s" % (type(e).__name__, e))
print("读法：ask 只收 1 个参数（text），但 a.ask('...') 会自动把 a 当第 1 个参数 → 实际给了 2 个")
print()


# ---------------------------------------------------------------- 坑 5
print("坑 5｜属性名拼错 → AttributeError（__init__ 里叫 max_text，用的时候写成 max_txt）")
sys.path.insert(0, CODE_DIR)
from assistant34.config import Config
from assistant34.service import ChatService

tmp_log = os.path.join(tmp, "服务日志.log")
svc = ChatService(config=Config(log_path=tmp_log))
try:
    print(svc.max_txt)
except Exception as e:
    print("→ %s: %s" % (type(e).__name__, e))
print("正确属性：svc.max_text =", svc.max_text)
import logging
for h in list(logging.getLogger("assistant34.service").handlers):
    logging.getLogger("assistant34.service").removeHandler(h)
    h.close()
print()


# ---------------------------------------------------------------- 坑 6
print("坑 6｜列表写成类属性 → 两个对象共用同一份，数据串了（还不报错，最危险）")


class Bad:
    items = []


x, y = Bad(), Bad()
x.items.append("苹果")
print("x.items =", x.items, "｜ y.items =", y.items, "｜ Bad.items =", Bad.items)
print("修法：在 __init__ 里写 self.items = []，每个对象自己一份")
print()


# ---------------------------------------------------------------- 坑 7
print("坑 7｜unittest 断言失败的真实长相：AssertionError: 400 != 404")


class T(unittest.TestCase):
    def runTest(self):
        self.assertEqual(400, 404)


try:
    T().runTest()
except AssertionError as e:
    print("→ AssertionError:", str(e).replace("\n", " | "))
print()


# ---------------------------------------------------------------- 坑 8
print("坑 8｜配置项拼错 / 环境变量不是整数 → ConfigError（继承 ValueError，带中文原因）")
from assistant34.config import ConfigError

for call in (lambda: Config(prot=9000),
             lambda: Config.from_env(env={"SHOP_PORT": "87o5"}),
             lambda: Config(port=70000)):
    try:
        call()
    except ConfigError as e:
        print("→ ConfigError:", e)
print()


# ---------------------------------------------------------------- 坑 9
print("坑 9｜测试文件名不以 test_ 开头 → discover 直接「Ran 0 tests」（不是通过，是根本没找到）")
tdir = os.path.join(tmp, "mytest")
os.makedirs(tdir, exist_ok=True)
with open(os.path.join(tdir, "check_demo.py"), "w", encoding="utf-8") as f:
    f.write("import unittest\nclass T(unittest.TestCase):\n"
            "    def test_a(self):\n        self.assertEqual(1, 1)\n")
p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", tdir],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=tdir)
print("命令：python -m unittest discover -s mytest（里面文件叫 check_demo.py）")
print("输出摘要：", " / ".join(l for l in p.stderr.strip().split("\n")[-3:] if l))
print("规则：unittest 默认只认 test*.py 文件名 + test 开头的方法名")
print()


# ---------------------------------------------------------------- 坑 10
print("坑 10｜忘了加 unittest.main() 或忘了 discover → 点一下只显示 Ran 0 tests")
empty_dir = os.path.join(tmp, "empty")
os.makedirs(empty_dir, exist_ok=True)
p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", empty_dir],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=empty_dir)
print("空目录 discover →", " / ".join(l for l in p.stderr.strip().split("\n")[-3:] if l))
print("正确跑法（在 code/ 目录）：python -m unittest discover -s assistant34/tests -t .")
print()

import shutil
shutil.rmtree(tmp, ignore_errors=True)
print("10 个坑全部演示完毕。")
