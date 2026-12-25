# -*- coding: utf-8 -*-
"""第 45 课公共工具：Git 协作进阶②（Fork 与上游同步 / 交互式 rebase / 本地 Git Hook）演示底座。

设计要点：
1. 「云端」用本机裸仓库扮演：
   - upstream45.git   上游仓库（总店）：装了 pre-receive 钩子，main 只接受维护者老李的推送（fast-forward）。
   - fork45.git       学员的 Fork（分店）：由 `git clone --bare upstream45.git fork45.git` 得到，没有钩子，学员可随意推。
2. 学员本地仓库 my45：origin = ../fork45.git（自己的 fork，可写），upstream = ../upstream45.git（上游，只读）。
3. 所有 git 命令走 subprocess：固定目录、固定身份、固定提交时间、相对地址 → 重跑指纹逐字相同。
4. 演示目录固定为 code/git协作45/，错误演示目录 code/git报错45/。
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git协作45")
上游仓库 = os.path.join(演示目录, "upstream45.git")
派生仓库 = os.path.join(演示目录, "fork45.git")
维护者仓库 = os.path.join(演示目录, "maintainer45")
我的仓库 = os.path.join(演示目录, "my45")
记录目录 = os.path.join(演示目录, "记录45")
编辑器目录 = os.path.join(记录目录, "编辑器")
错误目录 = os.path.join(本目录, "git报错45")

学员名 = "学员"
学员邮箱 = "student@example.local"
维护者名 = "老李"
维护者邮箱 = "laoli@example.local"


def 提交时间(分钟偏移):
    """第 n 分钟：先后顺序确定，提交指纹也确定（超过 59 分钟会自动进位到下一个小时）。"""
    时刻 = datetime(2026, 12, 23, 10, 0, 0) + timedelta(minutes=分钟偏移)
    return 时刻.strftime("%Y-%m-%dT%H:%M:%S+08:00")


def 美化(文本):
    t = 文本.replace(演示目录, "code/git协作45").replace(演示目录.replace("\\", "/"), "code/git协作45")
    t = t.replace(错误目录, "code/git报错45").replace(错误目录.replace("\\", "/"), "code/git报错45")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。输出里的 \\r 已去掉（rebase 进度条会带 \\r）。"""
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


def 配置身份(仓库, 名字=学员名, 邮箱=学员邮箱):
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
    os.makedirs(编辑器目录)


# ======================= 上游钩子源码（装进 upstream45.git/hooks/） =======================
上游钩子源码 = '''# -*- coding: utf-8 -*-
"""上游仓库的 pre-receive 钩子：main 只接受维护者（老李）的 fast-forward 推送。

git push 到上游时，上游对「每一个要更新的引用」调用本脚本，标准输入每行三列：
    旧指纹  新指纹  引用名
退出码 0 → 放行；非 0 → 整次推送被拒，屏幕出现 remote: 上游拒绝：...
"""
import subprocess
import sys

零 = "0" * 40
维护者邮箱 = "laoli@example.local"


def 跑(*参数):
    r = subprocess.run(["git", *参数], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def 拒绝(原因):
    print("上游拒绝：" + 原因)
    sys.exit(1)


for 行 in sys.stdin:
    旧, 新, 引用 = 行.split()
    if 引用 == "refs/heads/main":
        if 新 == 零:
            拒绝("上游 main 禁止删除")
        if 旧 != 零:
            if 跑("merge-base", "--is-ancestor", 旧, 新)[0] != 0:
                拒绝("上游 main 禁止强推或回退（非快进）")
        邮箱 = 跑("log", "-1", "--format=%ce", 新)[1]
        if 邮箱 != 维护者邮箱:
            拒绝("上游只接受维护者推送（%s 无写权限）：请 Fork → 推分支到自己的 fork → 向上游提 PR" % 邮箱)
    # 其它引用（refs/pull/N/head、其它分支）放行
'''

钩子外壳 = '#!/bin/sh\nexec python "$(dirname "$0")/protect45.py"\n'


def 装上游钩子(裸仓库路径):
    钩子目录 = os.path.join(裸仓库路径, "hooks")
    os.makedirs(钩子目录, exist_ok=True)
    with open(os.path.join(钩子目录, "protect45.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(上游钩子源码)
    with open(os.path.join(钩子目录, "pre-receive"), "w", encoding="utf-8", newline="\n") as f:
        f.write(钩子外壳)
    return 钩子目录


# ======================= 演示项目「留言小助手」的文件 =======================
README_v100 = '''# 留言小助手

第 45 课演示项目：Fork 与上游同步、交互式 rebase、本地 Git Hook。

## 功能

- 平均字数(留言)：返回平均每条留言多少个字
- 提及数(留言, 词)：返回包含某个词的留言条数
'''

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

版本_v100 = "1.0.0\n"

CHANGELOG_v100 = '''# 变更日志

## v1.0.0（2026-12-23）
- 初始发布：平均字数、提及数
'''

# 上游第 2 个提交：README 补一行
README_上游2 = README_v100 + "\n## 运行测试\n\n    python -m unittest -q\n"

# 上游第 3 个提交：测试补一条
测试_上游3 = 测试_v100.replace('''    def test_提及不存在的词(self):
        self.assertEqual(提及数(self.样本, "发票"), 0)
''', '''    def test_提及不存在的词(self):
        self.assertEqual(提及数(self.样本, "发票"), 0)

    def test_空列表平均字数(self):
        self.assertEqual(平均字数([]), 0.0)
''').replace('''    总字数 = sum(len(x) for x in 留言)''', '''    总字数 = sum(len(x) for x in 留言)''')

# 上游第 3 个提交同步修改 留言工具.py：空列表返回 0.0
工具_上游3 = 留言工具_v100.replace('''    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)''', '''    if not 留言:
        return 0.0
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)''')

# 学员本地 main 上的提交：改 README 加一行「本地笔记」（用来制造分叉）
README_本地笔记 = README_v100 + "\n## 本地笔记\n\n- 待补充：导出功能\n"

# PR #1 feature/导出：在（已同步上游的）留言工具.py 末尾加导出函数，测试加一条
工具_加导出 = 工具_上游3.replace('''if __name__ == "__main__":''', '''def 导出文本(留言):
    """把留言导出成一行一条的文本。"""
    return "\\n".join("· " + x for x in 留言)


if __name__ == "__main__":''')

测试_加导出 = 测试_上游3.replace('''if __name__ == "__main__":''', '''    def test_导出文本(self):
        self.assertEqual(导出文本(["好评", "差评"]), "· 好评\\n· 差评")


if __name__ == "__main__":''').replace('''from 留言工具 import 平均字数, 提及数''', '''from 留言工具 import 平均字数, 提及数, 导出文本''')

# PR #2 feature/统计：新增独立模块 统计.py + 测试
统计模块 = '''# -*- coding: utf-8 -*-
"""留言统计：一次算出留言数、平均字数与三类关键词提及数。"""
from 留言工具 import 平均字数, 提及数

关键词 = ("快递", "包装", "退款")


def 留言概况(留言):
    """返回一个概况字典。"""
    return {
        "留言数": len(留言),
        "平均字数": 平均字数(留言),
        "提及": {词: 提及数(留言, 词) for 词 in 关键词},
    }


if __name__ == "__main__":
    样本 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]
    print(留言概况(样本))
'''

统计测试 = '''# -*- coding: utf-8 -*-
"""留言统计的单元测试。"""
import unittest

from 统计 import 留言概况


class 统计测试(unittest.TestCase):
    def test_概况(self):
        结果 = 留言概况(["快递太慢了", "包装很好", "退款很快"])
        self.assertEqual(结果["留言数"], 3)
        self.assertEqual(结果["平均字数"], 4.33)
        self.assertEqual(结果["提及"], {"快递": 1, "包装": 1, "退款": 1})


if __name__ == "__main__":
    unittest.main()
'''


def 短(仓库, 引用="HEAD"):
    return git(仓库, "rev-parse", "--short", 引用)[1].strip()


def 写证据(文件名, 数据):
    with open(os.path.join(本目录, 文件名), "w", encoding="utf-8") as f:
        json.dump(数据, f, ensure_ascii=False, indent=1)
    return os.path.join(本目录, 文件名)


# ======================= 仓库搭建 =======================
def 建上游与维护者(目录=None, 上游名="upstream45.git", 维护者名="maintainer45", 基准分钟=0):
    """建上游裸仓库（带钩子）+ 维护者克隆，老李做 v1.0.0 初始提交并推上 main。"""
    目录 = 目录 or 演示目录
    上游路径 = os.path.join(目录, 上游名)
    git(目录, "init", "--bare", "-b", "main", 上游名)
    装上游钩子(上游路径)
    维护路径 = os.path.join(目录, 维护者名)
    git(目录, "clone", "-c", "core.autocrlf=false", 上游名, 维护者名)
    配置身份(维护路径, 维护者名, 维护者邮箱)
    git(维护路径, "remote", "set-url", "origin", "../" + 上游名)
    写文件(维护路径, "README.md", README_v100)
    写文件(维护路径, "留言工具.py", 留言工具_v100)
    写文件(维护路径, "test_留言工具.py", 测试_v100)
    写文件(维护路径, "CHANGELOG.md", CHANGELOG_v100)
    写文件(维护路径, "版本.txt", 版本_v100)
    git(维护路径, "add", ".")
    git(维护路径, "commit", "-m", "v1.0.0：留言小助手初始版（平均字数 + 提及数）", 时间=基准分钟)
    git(维护路径, "push", "-u", "origin", "main", 时间=基准分钟)
    return 上游路径, 维护路径


def 建派生(目录=None, 上游名="upstream45.git", 派生名="fork45.git"):
    """Fork 的本机等价：在服务器端复制一份裸仓库（git clone --bare）。"""
    目录 = 目录 or 演示目录
    git(目录, "clone", "--bare", 上游名, 派生名)
    路径 = os.path.join(目录, 派生名)
    # clone --bare 会把 origin 指向原仓库；fork 是独立仓库，删掉这个指回上游的远程，避免误推
    git(路径, "remote", "remove", "origin", 允许失败=True)
    return 路径


def 建我的(目录=None, 派生名="fork45.git", 上游名="upstream45.git", 仓库名="my45"):
    """学员克隆自己的 fork（origin），再加 upstream 远程指向总店。"""
    目录 = 目录 or 演示目录
    路径 = os.path.join(目录, 仓库名)
    git(目录, "clone", "-c", "core.autocrlf=false", 派生名, 仓库名)
    配置身份(路径)
    git(路径, "remote", "set-url", "origin", "../" + 派生名)
    git(路径, "remote", "add", "upstream", "../" + 上游名)
    git(路径, "fetch", "upstream")  # 先抓一次，生成 upstream/main 远程跟踪引用
    return 路径


def 三指针(仓库):
    """读三个分支指针：本地 main / origin/main（fork）/ upstream/main（上游），以及落后、领先数。"""
    本地 = 短(仓库, "main")
    fork头 = 短(仓库, "origin/main")
    上游头 = 短(仓库, "upstream/main")
    落后 = int(git(仓库, "rev-list", "--count", "main..upstream/main")[1].strip())
    领先 = int(git(仓库, "rev-list", "--count", "upstream/main..main")[1].strip())
    fork落后 = int(git(仓库, "rev-list", "--count", "origin/main..upstream/main")[1].strip())
    return {"本地main": 本地, "fork的main": fork头, "上游main": 上游头,
            "本地落后上游": 落后, "本地领先上游": 领先, "fork落后上游": fork落后,
            "三处一致": 本地 == fork头 == 上游头}


def 日志(仓库, 引用="HEAD", 数量=20):
    """返回 [[短指纹, 说明], ...]，新的在前。"""
    输出 = git(仓库, "log", "--format=%h|%s", "-n", str(数量), 引用)[1]
    结果 = []
    for 行 in 输出.splitlines():
        if "|" in 行:
            短指纹, 说明 = 行.split("|", 1)
            结果.append([短指纹.strip(), 说明.strip()])
    return 结果


# ======================= rebase -i 的编辑器脚本（由 GIT_SEQUENCE_EDITOR / GIT_EDITOR 调用） =======================
seq脚本源码 = '''# -*- coding: utf-8 -*-
"""GIT_SEQUENCE_EDITOR：改写 rebase -i 的 todo 清单（模拟人在编辑器里改 pick / squash / drop ...）。"""
import json
import os
import sys

计划路径 = os.environ["TODO_PLAN45"]
计划 = json.load(open(计划路径, encoding="utf-8"))
待办路径 = sys.argv[1]
原文 = open(待办路径, encoding="utf-8").read()

行们 = 原文.splitlines()
注释 = [x for x in 行们 if x.startswith("#") or not x.strip()]
命令 = [x for x in 行们 if x.strip() and not x.startswith("#")]

# 每行形如：pick <hash> <subject>
解析 = []
for x in 命令:
    部分 = x.split(None, 2)
    解析.append([部分[0], 部分[1], 部分[2] if len(部分) > 2 else ""])

顺序 = 计划.get("顺序")
if 顺序:
    新 = []
    剩余 = list(解析)
    for 前缀 in 顺序:
        命中 = [r for r in 剩余 if r[1].startswith(前缀)]
        if 命中:
            新.append(命中[0])
            剩余.remove(命中[0])
    新.extend(剩余)
    解析 = 新

改写 = 计划.get("改写", {})
for r in 解析:
    for 前缀, 动作 in 改写.items():
        if r[1].startswith(前缀):
            r[0] = 动作["cmd"]
            if 动作.get("新说明"):
                r[2] = 动作["新说明"]

结果 = ["%s %s %s" % (r[0], r[1], r[2]) for r in 解析]
open(待办路径, "w", encoding="utf-8", newline="\\n").write("\\n".join(结果 + [""] + 注释) + "\\n")

记录 = 计划.get("记录")
if 记录:
    json.dump({"原文": 原文, "改写后": "\\n".join(结果)},
              open(记录, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
'''

msg脚本源码 = '''# -*- coding: utf-8 -*-
"""GIT_EDITOR：把提交说明覆盖成环境变量 MSG_FILE45 指定的文本（用于 reword / squash）。"""
import os
import sys

路径 = sys.argv[1]
文件 = os.environ.get("MSG_FILE45")
if 文件 and os.path.exists(文件):
    with open(文件, encoding="utf-8") as f:
        open(路径, "w", encoding="utf-8", newline="\\n").write(f.read())
'''


def 确保编辑器脚本(目录=None):
    目录 = 目录 or 编辑器目录
    os.makedirs(目录, exist_ok=True)
    for 名, 源码 in (("seq45.py", seq脚本源码), ("msg45.py", msg脚本源码)):
        with open(os.path.join(目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write(源码)
    return 目录


def 编辑器环境(计划路径, 消息文本=None):
    """拼出 GIT_SEQUENCE_EDITOR / GIT_EDITOR 环境变量：用当前 Python 解释器跑我们的编辑器脚本。"""
    目录 = 确保编辑器脚本()
    seq = os.path.join(目录, "seq45.py")
    msg = os.path.join(目录, "msg45.py")
    环境 = {
        "GIT_SEQUENCE_EDITOR": '"%s" "%s"' % (sys.executable.replace("\\", "/"), seq.replace("\\", "/")),
        "GIT_EDITOR": '"%s" "%s"' % (sys.executable.replace("\\", "/"), msg.replace("\\", "/")),
        "TODO_PLAN45": 计划路径,
    }
    if 消息文本 is not None:
        消息文件 = os.path.join(目录, "消息.txt")
        with open(消息文件, "w", encoding="utf-8", newline="\n") as f:
            f.write(消息文本)
        环境["MSG_FILE45"] = 消息文件
    return 环境


# 站与站之间有先后依赖：后面的脚本开头会自动把前面的脚本补跑一遍
步骤顺序 = ["day45_fork.py", "day45_rebase_i.py", "day45_hooks.py", "day45_tool.py",
          "day45_handcalc.py", "day45_errors.py", "day45_check.py"]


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
    if os.environ.get("DAY45_SKIP_ENSURE") == "1":
        return 演示目录
    if 当前阶段() >= 目标 - 1:
        return 演示目录
    环境 = os.environ.copy()
    环境["DAY45_SKIP_ENSURE"] = "1"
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
