# -*- coding: utf-8 -*-
"""第 42 课 报告生成：把 4 份 JSON 证据 + 仓库实测拼成 报告42.md。

运行：cd code && python day42_report.py
产出：code/报告42.md
"""
import json
import os

from day42_common import git, 本目录, 演示仓库

手算 = json.load(open(os.path.join(本目录, "手算42.json"), encoding="utf-8"))
报错 = json.load(open(os.path.join(本目录, "报错42.json"), encoding="utf-8"))
作业 = json.load(open(os.path.join(本目录, "作业结果42.json"), encoding="utf-8"))
变更日志 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()
日志 = [x for x in git(演示仓库, "log", "--oneline", "--decorate")[1].splitlines() if x.strip()]
被管 = git(演示仓库, "ls-files")[1].splitlines()
标签 = git(演示仓库, "tag")[1].splitlines()

行们 = []
行们.append("# 第 42 课实测报告：Git 入门——给作品线装上「时间机器」")
行们.append("")
行们.append("## 一、环境")
行们.append("")
行们.append("- 本机 Python：3.13.14 ｜ Git：2.55.0.windows.3 ｜ 演示仓库：`code/git演示42/`")
行们.append("- 提交身份固定为「学员 <student@example.local>」，提交时间写死为 2026-12-22 09:01~09:08，所以重跑得到同一串指纹")
行们.append("")
行们.append("## 二、演示仓库时间线（8 次提交）")
行们.append("")
行们.append("```text")
行们.extend(日志)
行们.append("```")
行们.append("")
行们.append("- 标签：%s ｜ 在管文件：%s" % ("、".join(标签), "、".join(被管)))
行们.append("")
行们.append("## 三、手算 8 段（来自 手算42.json）")
行们.append("")
行们.append("| 项 | 值 | 说明 |")
行们.append("|---|---|---|")
for 键, 内容 in 手算.items():
    值 = 内容["值"]
    if isinstance(值, dict):
        值 = "；".join("%s=%s" % (k, v) for k, v in 值.items())
    行们.append("| %s | %s | %s |" % (键, 值, 内容["说明"]))
行们.append("")
行们.append("## 四、12 个坑（来自 报错42.json）")
行们.append("")
行们.append("| 编号 | 说明 | 退出码 | 首行 |")
行们.append("|---|---|---|---|")
for 条 in 报错:
    行们.append("| %s | %s | %d | %s |" % (条["编号"], 条["说明"], 条["退出码"], 条["首行"].replace("|", "｜")))
行们.append("")
行们.append("## 五、作业结果（来自 作业结果42.json）")
行们.append("")
行们.append("```json")
行们.append(json.dumps(作业, ensure_ascii=False, indent=2))
行们.append("```")
行们.append("")
行们.append("## 六、变更日志42.md 摘录")
行们.append("")
行们.extend(变更日志.splitlines()[:8])
行们.append("")
行们.append("## 七、一键复跑（在 code/ 目录下按顺序执行）")
行们.append("")
行们.append("```bash")
for 名 in ("day42_loop.py", "day42_diff_restore.py", "day42_history_branch.py", "day42_ignore.py",
           "day42_tool.py", "day42_handcalc.py", "day42_errors.py", "day42_check.py",
           "day42_hw.py", "_hw42_check.py", "day42_report.py"):
    行们.append("python " + 名)
行们.append("```")
行们.append("")
行们.append("自检目标：`自检结果：57 / 57 项通过` ｜ 作业目标：`作业复核：25 / 25 项通过`")

文本 = "\n".join(行们) + "\n"
路径 = os.path.join(本目录, "报告42.md")
with open(路径, "w", encoding="utf-8", newline="\n") as f:
    f.write(文本)
print("已写入 报告42.md：%d 字符 ｜ %d 行" % (len(文本), 文本.count("\n")))
