# -*- coding: utf-8 -*-
"""第 42 课 站 8：用 Python 的 subprocess 把 git 封装成一个类，并生成变更日志。

运行：cd code && python day42_tool.py
产出：code/git工具42/（小仓库）+ code/变更日志42.md（从 git演示42 的历史生成）
"""
import os
import subprocess

from day42_common import (演示仓库, 本目录, 重建仓库, 写文件, 标题, 提交时间, 作者名, 作者邮箱, 确保到)

确保到("day42_tool.py", 8)   # 演示仓库必须是 8 次提交的完整状态

工具仓库 = os.path.join(本目录, "git工具42")


class GitError(RuntimeError):
    """git 命令失败时抛的异常：带上退出码和原始报错，方便排查。"""


class Git仓库:
    """把常用的 git 命令包成 8 个方法：初始化 / 状态 / 暂存 / 提交 / 历史 / 差异 / 回退 / 标签。"""

    def __init__(self, 路径):
        self.路径 = os.path.abspath(路径)

    def 运行(self, *参数, 时间=None, 允许失败=False):
        """底层：拼出 ['git','--no-pager','-C',路径, ...] 交给 subprocess 执行。"""
        环境 = os.environ.copy()
        环境["GIT_PAGER"] = "cat"
        环境["GIT_TERMINAL_PROMPT"] = "0"
        if 时间 is not None:
            环境["GIT_AUTHOR_DATE"] = 提交时间(时间)
            环境["GIT_COMMITTER_DATE"] = 提交时间(时间)
        结果 = subprocess.run(["git", "--no-pager", "-C", self.路径, *参数],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=环境)
        输出 = (结果.stdout + 结果.stderr).rstrip()
        if 结果.returncode != 0 and not 允许失败:
            raise GitError("git %s 失败（退出码 %d）：%s" % (" ".join(参数), 结果.returncode, 输出))
        return 结果.returncode, 输出

    def 初始化(self):
        self.运行("init", "-b", "main")
        self.运行("config", "user.name", 作者名)
        self.运行("config", "user.email", 作者邮箱)
        self.运行("config", "core.autocrlf", "false")
        self.运行("config", "core.quotepath", "false")
        self.运行("config", "commit.gpgsign", "false")
        return self

    def 状态(self):
        """返回 git status --short 的文本；空串表示工作区干净。"""
        return self.运行("status", "--short")[1]

    def 暂存(self, *路径):
        """不传路径 = git add -A（全部改动）；传路径 = 只暂存这几个文件。"""
        return self.运行("add", *(路径 or ("-A",)))[1]

    def 提交(self, 说明, 时间=None):
        return self.运行("commit", "-m", 说明, 时间=时间)[1]

    def 历史(self, 条数=20):
        """返回 [(短指纹, 日期, 说明, 作者), ...]，最新的在最前面。"""
        输出 = self.运行("log", "-n", str(条数), "--format=%h|%ad|%s|%an", "--date=short")[1]
        return [tuple(行.split("|", 3)) for 行 in 输出.splitlines() if 行.strip()]

    def 差异(self, 范围=None):
        参数 = ("diff",) if 范围 is None else ("diff", 范围)
        return self.运行(*参数)[1]

    def 回退(self, *路径):
        return self.运行("restore", *路径)[1]

    def 标签(self):
        return self.运行("tag")[1].splitlines()

    def 被管文件(self):
        return self.运行("ls-files")[1].splitlines()


def 生成变更日志(仓库, 输出路径):
    """把 git 历史转成一张 Markdown 表格：指纹 / 日期 / 说明 / 作者。"""
    记录 = 仓库.历史(30)
    合并数 = len([行 for 行 in 仓库.运行("log", "--merges", "--oneline")[1].splitlines() if 行.strip()])
    文件数 = len(仓库.被管文件())
    行列表 = ["# 作品线42 · 变更日志", "",
              "由 day42_tool.py 调用 `git log` 自动生成，共 %d 次提交（其中合并 %d 次），仓库在管文件 %d 个。"
              % (len(记录), 合并数, 文件数), "",
              "| 指纹 | 日期 | 说明 | 作者 |", "|---|---|---|---|"]
    for 指纹, 日期, 说明, 作者 in 记录:
        行列表.append("| `%s` | %s | %s | %s |" % (指纹, 日期, 说明, 作者))
    文本 = "\n".join(行列表) + "\n"
    with open(输出路径, "w", encoding="utf-8", newline="\n") as f:
        f.write(文本)
    return 文本, len(记录), 合并数, 文件数


# ======================= 第 1 部分：用类重走一遍最小闭环 =======================
标题("1. 用 Git仓库 类重建一个小仓库：初始化 → 写文件 → 状态")
重建仓库(工具仓库)
仓 = Git仓库(工具仓库).初始化()
写文件(工具仓库, "待办.txt", "1. 先看 git status 再动手\n2. 每次只做一件事，提交一次\n")
print("状态：", 仓.状态().replace("\n", " ｜ "))
仓.暂存()
print("暂存后状态：", 仓.状态().replace("\n", " ｜ "))
print(仓.提交("v1：建立待办清单", 时间=1))

标题("2. 改一行 → 差异 → 再提交（v2）")
写文件(工具仓库, "待办.txt", "1. 先看 git status 再动手\n2. 每次只做一件事，提交一次\n3. 提交说明写清「改了什么」\n")
print(仓.差异())
仓.暂存()
print(仓.提交("v2：补充第 3 条待办", 时间=2))

标题("3. 历史() 返回的是 Python 列表，可直接遍历、统计")
for 指纹, 日期, 说明, 作者 in 仓.历史():
    print("%s ｜ %s ｜ %-20s ｜ %s" % (指纹, 日期, 说明, 作者))

# ======================= 第 2 部分：从演示仓库生成变更日志 =======================
标题("4. 从 git演示42 的 8 次提交自动生成变更日志")
文本, 条数, 合并数, 文件数 = 生成变更日志(Git仓库(演示仓库), os.path.join(本目录, "变更日志42.md"))
print(文本)

标题("5. 收尾：读回文件确认写进去了")
回读 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()
print("变更日志42.md：%d 字符 ｜ 提交 %d 条 ｜ 合并 %d 次 ｜ 在管文件 %d 个 ｜ 回读一致：%s"
      % (len(回读), 条数, 合并数, 文件数, 回读 == 文本))
