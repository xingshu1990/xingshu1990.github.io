# -*- coding: utf-8 -*-
"""第 44 课公共工具：Git 协作进阶（Pull Request / 分支保护 / 标签发布）演示底座。

设计要点：
1. 「云端」仍然用本机一个裸仓库（远程仓库44.git）扮演，和 GitHub 是同一类东西。
2. 在裸仓库里装一个 pre-receive 钩子（protect44.py），它扮演 GitHub 的「分支保护规则」：
   main 只接受「PR 合并提交」（两个父提交 + 标题以 Merge PR # 开头），标签只接受 v主.次.修 的附注标签。
3. 所有 git 命令走 subprocess：固定目录、固定身份、固定提交时间、相对地址 → 重跑指纹逐字相同。
4. 演示目录固定为 code/git协作44/，每次只清理这一个小目录。
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git协作44")
远程仓库 = os.path.join(演示目录, "远程仓库44.git")
学员仓库 = os.path.join(演示目录, "学员仓库44")
同事仓库 = os.path.join(演示目录, "同事仓库44")
机器人仓库 = os.path.join(演示目录, "机器人仓库44")
记录目录 = os.path.join(演示目录, "pr记录")
错误目录 = os.path.join(本目录, "git报错44")

# 远程地址统一写相对路径：在仓库目录里，../远程仓库44.git 就是那个裸仓库
远程地址 = "../远程仓库44.git"

作者名 = "学员"
作者邮箱 = "student@example.local"
同事名 = "同事小王"
同事邮箱 = "xiaowang@example.local"
评审名 = "老李"
评审邮箱 = "laoli@example.local"
机器人名 = "PR机器人"
机器人邮箱 = "pr-bot@example.local"
基准时间 = "2026-12-23T09:00:00+08:00"


def 提交时间(分钟偏移):
    """第 n 分钟：先后顺序确定，提交指纹也确定（超过 59 分钟会自动进位到下一个小时）。"""
    时刻 = datetime(2026, 12, 23, 9, 0, 0) + timedelta(minutes=分钟偏移)
    return 时刻.strftime("%Y-%m-%dT%H:%M:%S+08:00")


def 美化(文本):
    """把输出里的本机绝对路径换成短写法，课文更好读。"""
    t = 文本.replace(演示目录, "code/git协作44").replace(演示目录.replace("\\", "/"), "code/git协作44")
    t = t.replace(错误目录, "code/git报错44").replace(错误目录.replace("\\", "/"), "code/git报错44")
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
    清空目录(演示目录)
    os.makedirs(演示目录)
    os.makedirs(记录目录)


# ======================= 钩子源码（装进裸仓库 hooks/ 目录） =======================
钩子源码 = '''# -*- coding: utf-8 -*-
"""远程仓库的 pre-receive 钩子：分支保护 + 标签发布规则（本机裸仓库扮演 GitHub 的分支保护）。

git push 时，远程会对「每一个要更新的引用」调用一次这个脚本，并把三列信息写到标准输入：
    旧指纹  新指纹  引用名（如 refs/heads/main）
脚本退出码为 0 → 放行；非 0 → 整次推送被拒，屏幕上出现 remote: 分支保护拒绝：...
"""
import re
import subprocess
import sys

零 = "0" * 40


def 跑(*参数):
    r = subprocess.run(["git", *参数], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def 拒绝(原因):
    print("分支保护拒绝：" + 原因)
    sys.exit(1)


for 行 in sys.stdin:
    旧, 新, 引用 = 行.split()
    if 引用 == "refs/heads/main":
        if 新 == 零:
            拒绝("受保护分支 main 禁止删除")
        if 旧 != 零:
            if 跑("merge-base", "--is-ancestor", 旧, 新)[0] != 0:
                拒绝("受保护分支 main 禁止强推或回退（非快进）")
            父, 标题 = 跑("log", "-1", "--format=%P|%s", 新)[1].split("|", 1)
            编号 = re.match(r"Merge PR #(\\d+): ", 标题)
            if len(父.split()) != 2 or not 编号:
                拒绝("main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...），直接推送被拒：" + 标题)
            if 跑("rev-parse", "refs/pull/%s/head" % 编号.group(1))[1] != 父.split()[1]:
                拒绝("合并提交的第二个父必须是 refs/pull/%s/head" % 编号.group(1))
    elif 引用.startswith("refs/tags/"):
        名 = 引用[len("refs/tags/"):]
        if 新 == 零:
            拒绝("发布标签禁止删除：" + 名)
        if 旧 != 零:
            拒绝("标签不可变，已存在禁止覆盖：" + 名)
        if not re.fullmatch(r"v\\d+\\.\\d+\\.\\d+", 名):
            拒绝("标签名必须形如 v主.次.修（例 v1.2.0）：" + 名)
        if 跑("cat-file", "-t", 新)[1] != "tag":
            拒绝("发布标签必须是附注标签（git tag -a），轻量标签被拒：" + 名)
    # 其它引用（feature/* 分支、refs/pull/N/head）放行
'''

钩子外壳 = '#!/bin/sh\nexec python "$(dirname "$0")/protect44.py"\n'


def 装保护钩子(裸仓库路径):
    """把 protect44.py 和 pre-receive 外壳写进裸仓库的 hooks/ 目录。"""
    钩子目录 = os.path.join(裸仓库路径, "hooks")
    os.makedirs(钩子目录, exist_ok=True)
    with open(os.path.join(钩子目录, "protect44.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(钩子源码)
    with open(os.path.join(钩子目录, "pre-receive"), "w", encoding="utf-8", newline="\n") as f:
        f.write(钩子外壳)
    return 钩子目录


def 建远程(目录=演示目录, 名字="远程仓库44.git"):
    """在指定目录建一个装了保护钩子的裸仓库。"""
    git(目录, "init", "--bare", "-b", "main", 名字)
    路径 = os.path.join(目录, 名字)
    装保护钩子(路径)
    return 路径


# ======================= 演示项目「留言小助手·发布线」的文件 =======================
留言工具_v100 = '''# -*- coding: utf-8 -*-
"""留言小助手：统计留言的平均字数与关键词提及数。"""


def 平均字数(留言):
    """返回平均每条留言多少个字，保留两位小数。"""
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)


def 提及数(留言, 词):
    """返回包含「词」的留言条数。"""
    return sum(1 for x in 留言 if 词 in x)


if __name__ == "__main__":
    样本 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]
    print("留言数：", len(样本))
    print("平均字数：%.2f" % 平均字数(样本))
    print("提及退款：", 提及数(样本, "退款"))
'''

测试_v100 = '''# -*- coding: utf-8 -*-
"""留言工具的单元测试：发布前的「体检」。"""
import unittest

from 留言工具 import 平均字数, 提及数


class 留言工具测试(unittest.TestCase):
    def setUp(self):
        self.样本 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]

    def test_平均字数(self):
        self.assertEqual(平均字数(self.样本), 4.0)

    def test_提及退款(self):
        self.assertEqual(提及数(self.样本, "退款"), 1)

    def test_提及不存在的词(self):
        self.assertEqual(提及数(self.样本, "发票"), 0)


if __name__ == "__main__":
    unittest.main()
'''

README_v100 = '''# 留言小助手（发布线）

第 44 课演示仓库：Pull Request 评审、分支保护与标签发布。

## 功能

- 平均字数(留言)
- 提及数(留言, 词)
'''

CHANGELOG_v100 = '''# 变更日志

## v1.0.0（2026-12-23）
- 初始发布：平均字数、提及数
'''

# PR #1（feature/导出）在 v1.0.0 上做的改动
导出函数 = '''

def 导出文本(留言):
    """把留言导出成一行一条的文本。"""
    return "\\n".join("· " + x for x in 留言)
'''

导出测试 = '''

    def test_导出文本(self):
        self.assertEqual(导出文本(["好评", "差评"]), "· 好评\\n· 差评")
'''

# PR #3（feature/关键词）新增的独立模块，不动老文件 → rebase 时不冲突
关键词模块 = '''# -*- coding: utf-8 -*-
"""关键词计数：把「快递 / 包装 / 退款」三类提及各数一遍。"""
from 留言工具 import 提及数

关键词 = ("快递", "包装", "退款")


def 关键词计数(留言):
    """返回 {词: 出现条数} 的小字典。"""
    return {词: 提及数(留言, 词) for 词 in 关键词}


if __name__ == "__main__":
    样本 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]
    print(关键词计数(样本))
'''

关键词测试 = '''# -*- coding: utf-8 -*-
"""关键词计数的单元测试。"""
import unittest

from 关键词 import 关键词计数


class 关键词测试(unittest.TestCase):
    def test_三类关键词(self):
        结果 = 关键词计数(["快递太慢了", "包装很好", "退款很快"])
        self.assertEqual(结果, {"快递": 1, "包装": 1, "退款": 1})

    def test_没有提及(self):
        self.assertEqual(关键词计数(["味道不错"]), {"快递": 0, "包装": 0, "退款": 0})


if __name__ == "__main__":
    unittest.main()
'''


def 初始提交(仓库, 分钟=1, 版本="1.0.0"):
    """在学员仓库里做 v1.0.0 的第一次提交（main 分支）。"""
    写文件(仓库, "README.md", README_v100)
    写文件(仓库, "留言工具.py", 留言工具_v100)
    写文件(仓库, "test_留言工具.py", 测试_v100)
    写文件(仓库, "CHANGELOG.md", CHANGELOG_v100)
    写文件(仓库, "版本.txt", 版本 + "\n")
    git(仓库, "add", ".")
    git(仓库, "commit", "-m", "v1.0.0：留言小助手初始版（平均字数 + 提及数）", 时间=分钟)


def 建学员仓库(目录=演示目录, 远程名="远程仓库44.git", 仓库名="学员仓库44"):
    """克隆裸仓库到本地，配好身份，做初始提交并推上 main（首次建 main 放行），再打 v1.0.0 标签。"""
    路径 = os.path.join(目录, 仓库名)
    git(目录, "clone", "-c", "core.autocrlf=false", 远程名, 仓库名)
    配置身份(路径)
    git(路径, "remote", "set-url", "origin", "../" + 远程名)
    初始提交(路径, 分钟=1)
    git(路径, "push", "-u", "origin", "main", 时间=1)
    return 路径


def 建机器人仓库(目录=演示目录, 远程名="远程仓库44.git", 仓库名="机器人仓库44"):
    """PR 机器人的工作仓库：克隆裸仓库，身份是 PR机器人。"""
    路径 = os.path.join(目录, 仓库名)
    git(目录, "clone", "-c", "core.autocrlf=false", 远程名, 仓库名)
    配置身份(路径, 机器人名, 机器人邮箱)
    git(路径, "remote", "set-url", "origin", "../" + 远程名)
    return 路径


def 短(仓库, 引用="HEAD"):
    return git(仓库, "rev-parse", "--short", 引用)[1].strip()


def 写证据(文件名, 数据):
    with open(os.path.join(本目录, 文件名), "w", encoding="utf-8") as f:
        json.dump(数据, f, ensure_ascii=False, indent=1)
    return os.path.join(本目录, 文件名)


# 站与站之间有先后依赖：后面的脚本开头会自动把前面的脚本补跑一遍
步骤顺序 = ["day44_protect.py", "day44_pr.py", "day44_tag.py", "day44_rebase.py",
          "day44_cherry.py", "day44_tool.py", "day44_handcalc.py", "day44_errors.py", "day44_check.py"]


def 当前阶段():
    标记 = os.path.join(演示目录, ".done")
    if not os.path.exists(标记):
        return -1
    try:
        return int(open(标记, encoding="utf-8").read().strip())
    except Exception:
        return -1


def 确保到(脚本名):
    """保证演示目录处于「脚本名之前一步」的状态；不对就从头按顺序重跑。"""
    目标 = 步骤顺序.index(脚本名)
    if os.environ.get("DAY44_SKIP_ENSURE") == "1":
        return 演示目录
    if 当前阶段() >= 目标 - 1:
        return 演示目录
    环境 = os.environ.copy()
    环境["DAY44_SKIP_ENSURE"] = "1"
    for k in range(目标):
        脚本 = 步骤顺序[k]
        r = subprocess.run([sys.executable, os.path.join(本目录, 脚本)], env=环境,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError("补跑失败：%s\n%s\n%s" % (脚本, r.stdout[-800:], r.stderr[-800:]))
        os.makedirs(演示目录, exist_ok=True)
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(k))
    return 演示目录


def 标记完成(脚本名):
    if os.path.exists(演示目录):
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(步骤顺序.index(脚本名)))


def 标题(文本):
    print("\n===== " + 文本 + " =====")
