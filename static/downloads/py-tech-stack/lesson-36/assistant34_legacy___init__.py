# -*- coding: utf-8 -*-
"""
assistant34.legacy —— 第 36 课从项目根 code/ 搬进来的 27 个老模块

它们原来是第 16~32 课的顶层脚本（day16_clean.py ... day32_assistant.py），
现在住进包里的子包：导入路径从 `import day30_data` 变成
`from assistant34.legacy import day30_data`（包内部用相对导入 `from . import day30_data`）。

这里故意不写任何 import：
    ① 谁用谁自己 import，避免一 import assistant34 就把 27 个模块全拉进来；
    ② day16_clean 在 import 时就会读 停用词.txt，保持按需加载更干净。
"""

LEGACY_MODULES = [
    "day16_clean",
    "day17_data",
    "day17_tfidf",
    "day18_data",
    "day18_predict",
    "day18_train",
    "day19_data",
    "day20_cluster",
    "day20_data",
    "day21_data",
    "day22_data",
    "day22_proj",
    "day23_data",
    "day23_train",
    "day24_data",
    "day28_qa",
    "day29_dialog",
    "day30_data",
    "day30_tools",
    "day31_agent",
    "day31_data",
    "day31_planner",
    "day32_assistant",
    "day32_data",
    "day32_feedback",
    "day32_router",
    "day32_task",
]
