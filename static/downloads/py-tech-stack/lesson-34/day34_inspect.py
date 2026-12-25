# -*- coding: utf-8 -*-
"""
day34_inspect.py —— 第 34 课：包和模块的「身份证」

print 这些内置属性，就能看清：
    __name__     模块全名（带包前缀：assistant34.config）
    __package__  它属于哪个包（assistant34）
    __file__     它对应的 .py 文件在哪
    __path__     只有「包」才有：包的搜索路径列表
    __all__      from 包 import * 时导出哪些名字
运行（必须在 code/ 目录）：python day34_inspect.py
"""
import os
import sys

import assistant34
from assistant34 import config, router, service

print("当前工作目录：", os.getcwd())
print("sys.path[0]  ：", sys.path[0])
print()
print("assistant34 包的身份证：")
print("  __name__    =", assistant34.__name__)
print("  __package__ =", repr(assistant34.__package__))
print("  __file__    =", assistant34.__file__)
print("  __version__ =", assistant34.__version__)
print("  __all__     =", assistant34.__all__)
print("  有没有 __path__（包专属）？", hasattr(assistant34, "__path__"), "→", list(assistant34.__path__))
print()
for m in (config, router, service):
    print("%-28s __name__=%-22s __package__=%s" % (
        os.path.basename(m.__file__), m.__name__, m.__package__))
print()
print("包目录里的文件：")
pkg_dir = os.path.dirname(assistant34.__file__)
for name in sorted(os.listdir(pkg_dir)):
    full = os.path.join(pkg_dir, name)
    if os.path.isdir(full):
        print("  %-16s <子目录/子包>" % (name + "/"))
    else:
        print("  %-16s %d 字节" % (name, os.path.getsize(full)))
print()
print("测试目录里的文件：")
tests_dir = os.path.join(pkg_dir, "tests")
for name in sorted(os.listdir(tests_dir)):
    if name.endswith(".py"):
        print("  tests/" + name)
