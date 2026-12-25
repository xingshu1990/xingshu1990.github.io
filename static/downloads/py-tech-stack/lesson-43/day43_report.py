# -*- coding: utf-8 -*-
"""第 43 课 报告生成：把 4 份 JSON 证据 + 仓库实测拼成 报告43.md。

运行：cd code && python day43_report.py
产出：code/报告43.md
"""
import json
import os

from day43_common import git, 本目录, 远程仓库, 本地仓库, 克隆仓库, 同事仓库

手算 = json.load(open(os.path.join(本目录, "手算43.json"), encoding="utf-8"))
报错 = json.load(open(os.path.join(本目录, "报错43.json"), encoding="utf-8"))
作业 = json.load(open(os.path.join(本目录, "作业结果43.json"), encoding="utf-8"))
清单 = json.load(open(os.path.join(本目录, "远程清单43.json"), encoding="utf-8"))
自检 = json.load(open(os.path.join(本目录, "自检43.json"), encoding="utf-8"))
日志 = [x for x in git(远程仓库, "log", "--oneline", "--decorate", "--graph")[1].splitlines() if x.strip()]
远程分支 = [x.strip() for x in git(远程仓库, "branch", "--list")[1].splitlines() if x.strip()]

行们 = []
行们.append("# 第 43 课实测报告：Git 远程协作入门——remote / push / pull / clone")
行们.append("")
行们.append("## 一、环境")
行们.append("")
行们.append("- 本机 Python：3.13.14 ｜ Git：2.55.0.windows.3 ｜ 演示目录：`code/git远程43/`")
行们.append("- 「远程」用本机裸仓库 `远程仓库43.git` 扮演；三个工作仓库：`本地仓库43`（学员）、`克隆仓库43`（学员的另一台机器）、`同事仓库43`（同事小王）")
行们.append("- 提交身份固定，提交时间写死为 2026-12-22 10:01~10:12，重跑得到同一串指纹")
行们.append("")
行们.append("## 二、远程仓库时间线（9 次提交 = 7 非合并 + 2 合并）")
行们.append("")
行们.append("```text")
行们.extend(日志)
行们.append("```")
行们.append("")
行们.append("- 远程分支：%s ｜ 本地 main 跟踪：%s" % ("、".join(远程分支), 清单["上游"]))
行们.append("- 三个仓库 HEAD：本地 %s ｜ 克隆 %s ｜ 同事 %s" % (
    git(本地仓库, "rev-parse", "--short", "HEAD")[1],
    git(克隆仓库, "rev-parse", "--short", "HEAD")[1],
    git(同事仓库, "rev-parse", "--short", "HEAD")[1]))
行们.append("")
行们.append("## 三、手算 10 段（来自 手算43.json）")
行们.append("")
行们.append("| 项 | 算式 |")
行们.append("|---|---|")
for 键, 内容 in 手算.items():
    行们.append("| %s | %s |" % (键, 内容["算式"].replace("|", "｜")))
行们.append("")
行们.append("## 四、13 个坑（来自 报错43.json）")
行们.append("")
行们.append("| 编号 | 类型 | 标题 | 命令 | 退出码 | 首行 |")
行们.append("|---|---|---|---|---|---|")
for 条 in 报错:
    行们.append("| %s | %s | %s | %s | %d | %s |" % (
        条["编号"], 条["类型"], 条["标题"], 条["命令"],
        条["退出码"], 条["首行"].replace("|", "｜")))
行们.append("")
行们.append("## 五、自检与作业")
行们.append("")
行们.append("- 自检：%d / %d 项通过（%s）" % (自检["通过"], 自检["总数"], "全部通过" if not 自检["失败"] else "失败：" + "、".join(自检["失败"])))
行们.append("- 作业：%d / %d 项通过（作业自检，JSON 记录）" % (作业["通过"], 作业["总数"]))
行们.append("- 作业 9 个指纹：`%s`" % "`、`".join("%s=%s" % (k, v) for k, v in 作业["指纹"].items()))
行们.append("- 作业远程对象数：%d ｜ 提交数：%d ｜ 合并提交：%d" % (
    作业["远程对象数"], 作业["远程提交数"], 作业["合并提交数"]))
行们.append("")
行们.append("## 六、一键复跑（在 code/ 目录下按顺序执行）")
行们.append("")
行们.append("```bash")
for 名 in ("day43_remote.py", "day43_clone.py", "day43_fetch.py", "day43_conflict.py",
           "day43_branch.py", "day43_tool.py", "day43_handcalc.py", "day43_errors.py",
           "day43_check.py", "day43_hw.py", "_hw43_check.py", "day43_report.py"):
    行们.append("python " + 名)
行们.append("```")
行们.append("")
行们.append("自检目标：`自检结果：63 / 63 项通过` ｜ 作业目标：`作业复核：37 / 37 项通过`")

文本 = "\n".join(行们) + "\n"
路径 = os.path.join(本目录, "报告43.md")
with open(路径, "w", encoding="utf-8", newline="\n") as f:
    f.write(文本)
print("已写入 报告43.md：%d 字符 ｜ %d 行" % (len(文本), 文本.count("\n")))
