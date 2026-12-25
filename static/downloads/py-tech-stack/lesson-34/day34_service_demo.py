# -*- coding: utf-8 -*-
"""
day34_service_demo.py —— 第 34 课：用重构后的 ChatService 跑 4 种输入（本机实测）

运行（在 code/ 目录下）：python day34_service_demo.py
"""
from assistant34.config import Config
from assistant34.service import ChatService

cfg = Config()                       # 全用默认值（日志写到 code/服务日志34.log）
svc = ChatService(config=cfg)
for c in ["番茄还有货吗？", "", 123, "长" * 201]:
    r = svc.ask(c)
    print("[%s] ok=%-5s code=%-10s elapsed_ms=%s" % (r["rid"], r["ok"], r["code"], r["elapsed_ms"]))
print(repr(svc))
print(svc.stats())
