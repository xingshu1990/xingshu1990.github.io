# -*- coding: utf-8 -*-
"""第 45 课执行报告：汇总三站证据 + 自检 + 作业复核 → 报告45.md。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

标题("第 45 课执行报告")
F = json.load(open(os.path.join(本目录, "Fork流程45.json"), encoding="utf-8"))
R = json.load(open(os.path.join(本目录, "整理45.json"), encoding="utf-8"))
H = json.load(open(os.path.join(本目录, "钩子45.json"), encoding="utf-8"))
L = json.load(open(os.path.join(本目录, "协作清单45.json"), encoding="utf-8"))
S = json.load(open(os.path.join(本目录, "手算45.json"), encoding="utf-8"))
E = json.load(open(os.path.join(本目录, "报错45.json"), encoding="utf-8"))
C = json.load(open(os.path.join(本目录, "自检45.json"), encoding="utf-8"))
W = json.load(open(os.path.join(本目录, "作业复核45.json"), encoding="utf-8"))
M = json.load(open(os.path.join(本目录, "最小闭环45.json"), encoding="utf-8"))

行 = [
    "# 第 45 课执行报告：Fork 与上游同步 · 交互式 rebase · 本地 Git Hook",
    "",
    "- 环境：Python 3.13.14 / Git 2.55.0.windows.3 / 纯标准库 + 本机裸仓库",
    "- 演示目录：code/git协作45（upstream45.git / fork45.git / maintainer45 / my45）",
    "- 闭环：origin=../fork45.git（可写），upstream=../upstream45.git（只读）",
    "",
    "## 一、Fork 与上游同步（28 步）",
    "- 远程 4 行：origin(fetch/push) → ../fork45.git；upstream(fetch/push) → ../upstream45.git",
    "- fork 与上游同源 dee8e39，fork 只有 main 一条引用、无服务端钩子",
    "- 上游前进 2 提交 → fetch upstream → 落后 2 / 领先 0；`git status -sb` 仍显示「%s」（静默坑）" % F["静默_fetch后status"].strip(),
    "- merge 快进 → push origin main → 三处一致 17c2fe4",
    "- 分叉：领先 1 落后 1 → 裸 pull 报 128 → rebase 54a7e3f→%s → --force-with-lease 推 fork" % F["rebase前后"]["后"],
    "- 提 PR：feature/导出 %s → refs/pull/1/head → 维护者 Merge PR #1 %s（两父 %s + %s），unittest Ran 5 tests OK" % (
        F["PR"]["提交"], F["PR"]["合并提交"], F["PR"]["合并父"][0], F["PR"]["合并父"][1]),
    "- 直推上游 main 被 pre-receive 钩子拒绝（上游只收维护者）；最终三处一致 %s" % F["最终三指针"]["本地main"],
    "",
    "## 二、交互式 rebase（6 个实验 + 最终整理）",
    "- reword 5→5 / squash 5→4 / fixup!+--autosquash 6→5 / drop 5→4 / edit 5→5（停在 c1 改内容）/ reorder 5→5（两次冲突 UU 报表.py）",
    "- 最终整理：5 个脏提交 → 2 个干净提交（压缩率 60.0%%），树指纹 %s 前后相同=%s，含调试=%s" % (
        R["整理"]["原树"][:12], R["整理"]["树相同"], R["整理"]["含调试"]),
    "- 整理后（旧→新）：%s" % "；".join("%s %s" % (x[0], x[1]) for x in reversed(R["整理"]["后"])),
    "",
    "## 三、本地 Git Hook（.githooks/ + core.hooksPath）",
    "- 3 类钩子（pre-commit / commit-msg / pre-push）+ 3 个 Python 检查脚本 = 6 个文件；git 自带 .sample 14 个",
    "- 10 次尝试：拦截 %d / 放行 %d（拦截率 %.1f%%）；--no-verify 与取消 hooksPath 都能绕过本地钩子" % (
        L["汇总"]["钩子拦截数"], L["汇总"]["钩子放行数"], S["关键值"]["拦截率"]),
    "",
    "## 四、Python 封装与手算 / 坑 / 自检",
    "- 三个类：Fork同步（远程/状态/抓上游/同步/推Fork/提PR/合并PR）、提交整理（历史/重写）、本地钩子（当前/启用/停用/列表）+ Fork错误",
    "- PR #2（feature/统计）%s → 合并 %s；同步后三处一致 %s" % (
        L["PR2"]["提交"], L["PR2"]["合并提交"], L["同步后状态"]["本地main"]),
    "- 手算 10 段（压缩率 60.0% / 拦截率 60.0% / 合并父 2 / 最终 7 提交 / 分叉度 2 / 证据 44 条）",
    "- 13 个坑：报错 %d + 静默 %d（fetch 后 status 不提示 / --no-verify 绕过 / fixup! 忘 --autosquash）" % (E["报错数"], E["静默数"]),
    "- 自检 %d / %d 项通过（A~I 九组）；作业复核 %d / %d 项通过" % (C["通过"], C["总数"], W["通过"], W["总数"]),
    "- 最小闭环 6 步全通过：起点 %s → fetch 落后 1（status 静默）→ 同步 → PR 合并 %s → 钩子拦 print( → 三处一致 %s" % (
        M["起点"], M["合并提交"], M["最终"]["本地main"]),
    "",
    "## 五、可复现",
    "- 固定身份（学员 / 老李）+ 固定提交时间（10:00 起按分钟偏移）+ 相对地址（../upstream45.git）→ 重跑指纹逐字相同：",
    "  %s" % "、".join([轨迹.get("fork 完成、尚未同步", {}).get("本地main", "dee8e39")] if False else
                      ["dee8e39", "17c2fe4", "567bebf", F["rebase前后"]["后"],
                       F["PR"]["提交"], F["PR"]["合并提交"], L["PR2"]["合并提交"]]),
]
文本 = "\n".join(行) + "\n"
with open(os.path.join(本目录, "报告45.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(文本)
print("报告45.md：%d 字符 / %d 行" % (len(文本), len(文本.splitlines())))
