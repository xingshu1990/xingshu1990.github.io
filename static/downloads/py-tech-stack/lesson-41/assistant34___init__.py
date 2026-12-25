# -*- coding: utf-8 -*-
"""
assistant34 —— 社区团购小助手（第 36 课·可独立分发的包 v2.2.0）

包的门面：外面的人只需要记住「from assistant34 import ...」，
不用关心里面谁依赖谁。__init__.py 的存在，就是告诉 Python：
「assistant34 这个文件夹是一个包，可以 import，也可以用相对导入。」

包里有什么（v2.2.0 起自带全部依赖，装到哪都能跑）：
    config.py      配置分离：默认值 < 环境变量 SHOP_* < 命令行
    resources.py   包内数据定位：asset_path("停用词.txt")（第 36 课新增）
    data.py        19 条混合消息 + 6 堆主题名（原 day32_data.py）
    router.py      前台导诊：8 条规则（原 day32_router.py）
    task.py        办事专线（原 day32_task.py）
    feedback.py    反馈专线（原 day32_feedback.py）
    assistant.py   总调度 handle()（原 day32_assistant.py）
    service.py     ChatService：校验 / 兜底 / 记账
    server.py      HTTP 门面：make_server(config)
    __main__.py    命令行入口：python -m assistant34 / shop-assistant
    legacy/        第 36 课搬进来的 27 个老模块（day16_clean.py ... day32_assistant.py）
    assets/        第 36 课搬进来的数据文件（停用词.txt / 留言/ / 标注留言.csv / 团长留言80.csv / day33_page.html）
    tests/         6 个测试模块，python -m unittest 一键跑（75 个测试）

版本记录：
    v2.0.0（第 34 课）拆散装脚本为包，62 个测试
    v2.1.0（第 35 课）加命令行入口与交付三件套，69 个测试；只支持 pip install -e .
    v2.2.0（第 36 课）老模块与数据全部进包、删 sys.path 桥接，支持 pip install . 独立安装，75 个测试

用法（任何目录，安装之后）：
    from assistant34 import Config, ChatService, handle
    from assistant34.server import make_server
"""
from .config import Config, ConfigError, DEFAULTS, parse_cli
from .service import ChatService, ServiceError
from .assistant import handle, evaluate, batch, get_feedback

__version__ = "2.2.0"          # 第 32 课 v1.0（散装脚本）→ 第 34 课包化 v2.0.0 → 第 35 课命令行与交付 v2.1.0 → 第 36 课独立可分发包 v2.2.0

__all__ = [
    "Config", "ConfigError", "DEFAULTS", "parse_cli",
    "ChatService", "ServiceError",
    "handle", "evaluate", "batch", "get_feedback",
    "__version__",
]
