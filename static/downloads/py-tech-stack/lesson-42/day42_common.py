# -*- coding: utf-8 -*-
"""第 42 课公共工具：给 git 子进程套一层「中文函数」，让每个演示脚本都能重复跑。

设计要点：
1. 所有 git 命令都走 subprocess，固定工作目录、固定编码、固定分页器（不弹 less）。
2. 提交时间用环境变量 GIT_AUTHOR_DATE / GIT_COMMITTER_DATE 写死，
   这样同一份内容重跑得到同一串提交指纹（hash），课文里的输出才可复现。
3. 演示仓库固定放在 code/git演示42/，每次重建前只删这一个目录。
"""
import os
import shutil
import subprocess
import sys

# Windows 控制台默认 gbk，这里统一成 utf-8，避免 → ｜ 这类符号打印失败
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示仓库 = os.path.join(本目录, "git演示42")

# 固定身份与时间：让提交指纹可复现
作者名 = "学员"
作者邮箱 = "student@example.local"
基准时间 = "2026-12-22T09:00:00+08:00"


def 重建仓库(路径=演示仓库):
    """只删掉指定的演示仓库目录，再建一个空文件夹。"""
    if os.path.exists(路径):
        shutil.rmtree(路径)
    os.makedirs(路径)
    return 路径


def 写文件(仓库, 相对路径, 内容):
    """在仓库里写一个 utf-8、LF 换行的文本文件（换行统一，指纹才稳定）。"""
    完整 = os.path.join(仓库, 相对路径)
    上级 = os.path.dirname(完整)
    if 上级 and not os.path.exists(上级):
        os.makedirs(上级)
    with open(完整, "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)
    return 完整


def 读文件(仓库, 相对路径):
    with open(os.path.join(仓库, 相对路径), encoding="utf-8") as f:
        return f.read()


def 提交时间(分钟偏移):
    """第 n 次提交用第 n 分钟，保证先后顺序，又完全确定。"""
    return 基准时间[:14] + "%02d:00+08:00" % 分钟偏移


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。

    - 时间：传 "09:03" 这样的分钟偏移（int）时，写入作者/提交者日期环境变量
    - 允许失败：True 时不因退出码非 0 抛异常（报错排查脚本要用）
    - 额外环境：临时追加的环境变量（例如屏蔽全局配置来复现「没配身份」）
    """
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"          # 不分页，输出直接回传
    环境["GIT_TERMINAL_PROMPT"] = "0"  # 绝不弹出账号密码输入框
    环境["PYTHONIOENCODING"] = "utf-8"
    if 额外环境:
        环境.update(额外环境)
    if 时间 is not None:
        stamp = 提交时间(时间)
        环境["GIT_AUTHOR_DATE"] = stamp
        环境["GIT_COMMITTER_DATE"] = stamp
    命令 = ["git", "--no-pager", "-C", 仓库, *参数]
    结果 = subprocess.run(命令, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=环境)
    # 只去尾部换行：git status --short 的行首空格有含义（" M" 与 "M " 不同）
    输出 = (结果.stdout + 结果.stderr).rstrip()
    if 结果.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败(%d)：%s\n%s" % (结果.returncode, " ".join(参数), 输出))
    return 结果.returncode, 输出


def 初始化(仓库=演示仓库):
    """建仓库 + 写本地配置：身份、关闭自动换行转换、中文文件名不转义。"""
    git(仓库, "init", "-b", "main")
    git(仓库, "config", "user.name", 作者名)
    git(仓库, "config", "user.email", 作者邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")
    return 仓库


def 确保基础仓库():
    """站 2 之后的脚本都依赖站 1 建好的仓库；不存在就自动补跑一次。"""
    if not os.path.exists(os.path.join(演示仓库, ".git")):
        subprocess.run([sys.executable, os.path.join(本目录, "day42_loop.py")],
                       capture_output=True, text=True, encoding="utf-8")
    return 演示仓库


# 演示仓库的搭建顺序：后一个脚本依赖前一个脚本留下的提交状态
步骤顺序 = ["day42_loop.py", "day42_diff_restore.py", "day42_revert_reflog.py",
          "day42_history_branch.py", "day42_ignore.py"]


def 提交条数(仓库=演示仓库):
    try:
        return len([x for x in git(仓库, "log", "--oneline")[1].splitlines() if x.strip()])
    except Exception:
        return -1


def 确保到(脚本名, 期望提交数):
    """当前仓库的提交数不对时，从 day42_loop.py 起把前置脚本静默重跑一遍。"""
    仓库 = 确保基础仓库()
    if 提交条数(仓库) != 期望提交数:
        for 脚本 in 步骤顺序[:步骤顺序.index(脚本名)]:
            r = subprocess.run([sys.executable, os.path.join(本目录, 脚本)],
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0:
                raise RuntimeError("补跑失败：%s\n%s\n%s" % (脚本, r.stdout[-400:], r.stderr[-400:]))
    return 仓库


def 标题(文本):
    """打印一个小标题，让每段输出一眼能分清是哪条命令。"""
    print("\n===== " + 文本 + " =====")
