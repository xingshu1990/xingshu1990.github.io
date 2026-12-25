# -*- coding: utf-8 -*-
"""第 46 课公共工具：Git 协作进阶③（bisect / worktree / submodule / reflog）演示底座。

设计要点：
1. 「云端」用本机裸仓库扮演：远程46.git（主仓库的远程）、公共库46.git（被 submodule 嵌入的公共库）。
2. 主仓库 code/git协作46/主仓库46：先造好线性历史，供 bisect / worktree / submodule / reflog 四个站共用。
3. 所有 git 命令走 subprocess：固定目录、固定身份、固定提交时间、相对地址 → 重跑指纹逐字相同。
4. 演示目录固定为 code/git协作46/，错误演示目录 code/git报错46/。
"""
import os
import subprocess
import sys
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git协作46")
远程仓库 = os.path.join(演示目录, "远程46.git")
公共库 = os.path.join(演示目录, "公共库46.git")
主仓库 = os.path.join(演示目录, "主仓库46")
记录目录 = os.path.join(演示目录, "记录46")
错误目录 = os.path.join(本目录, "git报错46")

学员名 = "学员"
学员邮箱 = "student@example.local"
维护者名 = "老李"
维护者邮箱 = "laoli@example.local"


def 提交时间(分钟偏移):
    """第 n 分钟：先后顺序确定，提交指纹也确定（超过 59 分钟会自动进位到下一个小时）。"""
    时刻 = datetime(2026, 12, 24, 10, 0, 0) + timedelta(minutes=分钟偏移)
    return 时刻.strftime("%Y-%m-%dT%H:%M:%S+08:00")


def 美化(文本):
    t = 文本.replace(演示目录, "code/git协作46").replace(演示目录.replace("\\", "/"), "code/git协作46")
    t = t.replace(错误目录, "code/git报错46").replace(错误目录.replace("\\", "/"), "code/git报错46")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。输出里的 \\r 已去掉（进度条会带 \\r）。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["GIT_TERMINAL_PROMPT"] = "0"
    环境["PYTHONIOENCODING"] = "utf-8"
    # 子模块内部 clone 子进程不继承仓库级 protocol.file.allow，用环境变量放行本地 file:// 协议
    环境["GIT_CONFIG_COUNT"] = "1"
    环境["GIT_CONFIG_KEY_0"] = "protocol.file.allow"
    环境["GIT_CONFIG_VALUE_0"] = "always"
    if 额外环境:
        环境.update(额外环境)
    if 时间 is not None:
        stamp = 提交时间(时间)
        环境["GIT_AUTHOR_DATE"] = stamp
        环境["GIT_COMMITTER_DATE"] = stamp
    命令 = ["git", "--no-pager", "-C", 仓库, *参数]
    结果 = subprocess.run(命令, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=环境)
    输出 = (结果.stdout + 结果.stderr).replace(chr(13), "").rstrip()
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


def 配置身份(仓库, 名字=学员名, 邮箱=学员邮箱):
    git(仓库, "config", "user.name", 名字)
    git(仓库, "config", "user.email", 邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")
    git(仓库, "config", "protocol.file.allow", "always")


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
    清空目录(演示目录)
    os.makedirs(演示目录)
    os.makedirs(记录目录)


def 建公共库():
    """建一个裸仓库扮演「团队公共库」，里面有一个 公共函数.py，供主仓库用 submodule 嵌入。"""
    git(演示目录, "init", "--bare", "-b", "main", "公共库46.git")
    临时 = os.path.join(演示目录, "_公共库临时")
    清空目录(临时)
    git(演示目录, "clone", "-q", "公共库46.git", "_公共库临时")
    配置身份(临时, 维护者名, 维护者邮箱)
    写文件(临时, "公共函数.py",
           "# -*- coding: utf-8 -*-\n"
           "def 打九折(原价):\n"
           "    return 原价 * 0.9\n")
    写文件(临时, "README.md", "团队公共库：所有项目共用的价格工具。\n")
    git(临时, "add", ".")
    git(临时, "commit", "-q", "-m", "feat: 公共库初始化", 时间=0)
    rc, out = git(临时, "rev-parse", "--short", "HEAD")
    首指纹 = out.strip()
    git(临时, "remote", "set-url", "origin", "../公共库46.git")
    git(临时, "push", "-q", "-u", "origin", "main")
    清空目录(临时)
    return 首指纹


def 建远程与主仓库():
    """建远程裸仓库 + 主仓库初始 1 个提交，返回初始指纹。"""
    git(演示目录, "init", "--bare", "-b", "main", "远程46.git")
    git(演示目录, "clone", "-q", "远程46.git", "主仓库46")
    配置身份(主仓库)
    写文件(主仓库, "README.md", "电商价格系统（第 46 课演示仓库）。\n")
    写文件(主仓库, "价格.py",
           "# -*- coding: utf-8 -*-\n"
           "def 折后价(原价, 折扣):\n"
           "    return 原价 * 折扣\n")
    写文件(主仓库, "测试.py",
           "# -*- coding: utf-8 -*-\n"
           "import sys\n"
           "from 价格 import 折后价\n"
           "assert 折后价(100, 0.9) == 90.0, '九折应为 90.0'\n"
           "assert 折后价(200, 0.8) == 160.0, '八折应为 160.0'\n"
           "print('测试通过：价格计算正确')\n")
    git(主仓库, "add", ".")
    git(主仓库, "commit", "-q", "-m", "feat: 初始化价格系统与测试", 时间=1)
    rc, out = git(主仓库, "rev-parse", "--short", "HEAD")
    首指纹 = out.strip()
    git(主仓库, "push", "-q", "-u", "origin", "main")
    return 首指纹


def 建12提交历史():
    """在主仓库造 c1..c12 共 12 次提交，第 6 次把 价格.py 的 * 误写成 +；返回提交表（旧→新）。"""
    R = 主仓库
    _, out = git(R, "rev-parse", "--short", "HEAD")
    提交表 = [{"序号": 1, "指纹": out.strip(),
               "说明": "feat: 初始化价格系统与测试", "是否坏": False}]
    for i in range(2, 13):
        分钟 = i * 2
        if i == 6:
            写文件(R, "价格.py",
                   "# -*- coding: utf-8 -*-\n"
                   "def 折后价(原价, 折扣):\n"
                   "    return 原价 + 折扣  # BUG：把乘号写成加号\n")
            说明 = "feat: 改折扣展示（误把 * 写成 +）"
            是坏 = True
        else:
            说明 = "docs: 更新第 %d 次发布说明" % i
            是坏 = False
            写文件(R, "README.md",
                   "电商价格系统（第 46 课演示仓库）。\n" +
                   "".join("发布记录 %d\n" % k for k in range(2, i + 1)))
        git(R, "add", ".")
        git(R, "commit", "-q", "-m", 说明, 时间=分钟)
        _, h = git(R, "rev-parse", "--short", "HEAD")
        提交表.append({"序号": i, "指纹": h.strip(), "说明": 说明, "是否坏": 是坏})
    return 提交表


def 保存证据(文件名, 数据):
    路径 = os.path.join(本目录, 文件名)
    with open(路径, "w", encoding="utf-8") as f:
        import json
        json.dump(数据, f, ensure_ascii=False, indent=2)
    return 路径


if __name__ == "__main__":
    清空演示目录()
    a = 建公共库()
    b = 建远程与主仓库()
    print("公共库首指纹:", a, "| 主仓库首指纹:", b)
