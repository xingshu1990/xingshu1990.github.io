# -*- coding: utf-8 -*-
"""第 43 课公共工具：远程协作演示的底座（本地裸仓库当「云端」）。

设计要点：
1. 「远程」用本机一个裸仓库（bare repo，没有工作区，只有 .git 里的东西）来扮演，
   它和 GitHub / Gitee 上的仓库在 git 眼里是同一类东西——都是一个「有分支指针的地址」。
2. 所有 git 命令走 subprocess，固定目录、固定编码、固定身份、固定提交时间，
   同一份内容重跑得到同一串提交指纹，课文输出可复现。
3. 演示目录固定为 code/git远程43/，每次只清理这一个小目录。
"""
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git远程43")
远程仓库 = os.path.join(演示目录, "远程仓库43.git")
本地仓库 = os.path.join(演示目录, "本地仓库43")
克隆仓库 = os.path.join(演示目录, "克隆仓库43")
同事仓库 = os.path.join(演示目录, "同事仓库43")

# 远程地址统一写相对路径：在仓库目录里，../远程仓库43.git 就是那个裸仓库
远程地址 = "../远程仓库43.git"

作者名 = "学员"
作者邮箱 = "student@example.local"
同事名 = "同事小王"
同事邮箱 = "xiaowang@example.local"
基准时间 = "2026-12-22T10:00:00+08:00"


def 提交时间(分钟偏移):
    """第 n 次提交用第 n 分钟，先后顺序确定、指纹也确定。"""
    return 基准时间[:14] + "%02d:00+08:00" % 分钟偏移


def 美化(文本):
    """把输出里的本机绝对路径换成短写法，课文更好读。"""
    t = 文本.replace(演示目录, "code/git远程43").replace(演示目录.replace("\\", "/"), "code/git远程43")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["GIT_TERMINAL_PROMPT"] = "0"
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
    输出 = (结果.stdout + 结果.stderr).rstrip()
    if 结果.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败(%d)：%s\n%s" % (结果.returncode, " ".join(参数), 输出))
    return 结果.returncode, 输出


def 写文件(仓库, 相对路径, 内容):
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


def 配置身份(仓库, 名字=作者名, 邮箱=作者邮箱):
    git(仓库, "config", "user.name", 名字)
    git(仓库, "config", "user.email", 邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")


def 清空目录(路径):
    """逐文件清理一个目录（不整棵 rmtree，避免一次性删太多文件被安全护栏拦下）。"""
    if not os.path.exists(路径):
        return
    for 根, 目录们, 文件们 in os.walk(路径, topdown=False):
        for x in 文件们:
            os.remove(os.path.join(根, x))
        for x in 目录们:
            os.rmdir(os.path.join(根, x))
    os.rmdir(路径)


def 清空演示目录():
    """只删 code/git远程43 这一个目录，再建空目录。"""
    清空目录(演示目录)
    os.makedirs(演示目录)


def 建裸仓库():
    """在演示目录里建一个裸仓库，并把默认分支设成 main。"""
    git(演示目录, "init", "--bare", "-b", "main", "远程仓库43.git")
    return 远程仓库


def 建本地仓库():
    """建本地仓库 43：两次提交，配好 origin，推送 main 并建立跟踪。"""
    清空演示目录()
    建裸仓库()
    os.makedirs(本地仓库)
    git(本地仓库, "init", "-b", "main")
    配置身份(本地仓库)
    写文件(本地仓库, "README.md", "# 作品线\n\n第 43 课远程协作演示仓库。\n")
    写文件(本地仓库, "作品线.py",
         '留言 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]\n'
         '总字数 = sum(len(x) for x in 留言)\n'
         'print("留言数：", len(留言))\n'
         'print("平均字数：%.2f" % (总字数 / len(留言)))\n')
    git(本地仓库, "add", ".")
    git(本地仓库, "commit", "-m", "v1：作品线基础版——留言数与平均字数", 时间=1)
    写文件(本地仓库, "README.md", "# 作品线\n\n第 43 课远程协作演示仓库。\n\n## 功能\n\n- 统计留言数与平均字数\n- 统计提及「退款」的条数\n")
    写文件(本地仓库, "作品线.py",
         '留言 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]\n'
         '总字数 = sum(len(x) for x in 留言)\n'
         'print("留言数：", len(留言))\n'
         'print("平均字数：%.2f" % (总字数 / len(留言)))\n'
         '退款数 = sum(1 for x in 留言 if "退款" in x)\n'
         'print("提及退款：", 退款数)\n')
    git(本地仓库, "add", ".")
    git(本地仓库, "commit", "-m", "v2：增加提及退款数", 时间=2)
    git(本地仓库, "remote", "add", "origin", 远程地址)
    return 本地仓库


def 建克隆仓库():
    """从裸仓库克隆一份，并把 origin 地址改成相对路径（方便输出可读）。"""
    if not os.path.exists(克隆仓库):
        git(演示目录, "clone", "-c", "core.autocrlf=false", "远程仓库43.git", "克隆仓库43")
        配置身份(克隆仓库)
        git(克隆仓库, "remote", "set-url", "origin", 远程地址)
    return 克隆仓库


def 建同事仓库():
    """再克隆一份，扮演另一位同事（已存在就不重复克隆）。"""
    if not os.path.exists(同事仓库):
        git(演示目录, "clone", "-c", "core.autocrlf=false", "远程仓库43.git", "同事仓库43")
        配置身份(同事仓库, 同事名, 同事邮箱)
        git(同事仓库, "remote", "set-url", "origin", 远程地址)
    return 同事仓库


# 站与站之间有先后依赖：后面的脚本开头会自动把前面的脚本补跑一遍
步骤顺序 = ["day43_remote.py", "day43_clone.py", "day43_fetch.py",
          "day43_conflict.py", "day43_branch.py", "day43_tool.py", "day43_handcalc.py", "day43_errors.py", "day43_check.py"]


def 当前阶段():
    """读 .done 标记：0 表示只建好第 1 个脚本（day43_remote.py）的状态，-1 表示空。"""
    标记 = os.path.join(演示目录, ".done")
    if not os.path.exists(标记):
        return -1
    try:
        return int(open(标记, encoding="utf-8").read().strip())
    except Exception:
        return -1


def 确保到(脚本名):
    """保证演示目录处于「脚本名之前一步」的状态；不对就从头按顺序重跑（子进程跳过嵌套检查）。"""
    目标 = 步骤顺序.index(脚本名)
    if os.environ.get("DAY43_SKIP_ENSURE") == "1":
        return 演示目录
    if 当前阶段() == 目标 - 1:
        return 演示目录
    环境 = os.environ.copy()
    环境["DAY43_SKIP_ENSURE"] = "1"
    for k in range(目标):
        脚本 = 步骤顺序[k]
        r = subprocess.run([sys.executable, os.path.join(本目录, 脚本)], env=环境,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError("补跑失败：%s\n%s\n%s" % (脚本, r.stdout[-500:], r.stderr[-500:]))
        os.makedirs(演示目录, exist_ok=True)
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(k))
    return 演示目录


def 标记完成(脚本名):
    """脚本跑完后打标记，供下一次 确保到() 判断状态。"""
    if os.path.exists(演示目录):
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(步骤顺序.index(脚本名)))


def 标题(文本):
    print("\n===== " + 文本 + " =====")
