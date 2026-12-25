# -*- coding: utf-8 -*-
"""
day34_config_demo.py —— 第 34 课：三层配置来源合成一张表（本机实测）

运行（在 code/ 目录下）：python day34_config_demo.py
"""
from assistant34.config import Config

cfg, trace = Config.resolve(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"},
                            cli={"port": 0})
print("配置项       默认值        环境变量       命令行     生效值     来源")
print("-" * 78)
for row in trace:
    print("%-12s %-13s %-14s %-10s %-10s %s" % (
        row["key"], row["default"], row["env"], row["cli"], row["final"], row["source"]))
print("-" * 78)
print(repr(cfg))
