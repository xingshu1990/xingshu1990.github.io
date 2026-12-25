# -*- coding: utf-8 -*-
"""第 45 课最小可验证闭环：一条命令串起 Fork → 同步 → 提 PR → 本地钩子的 6 步。
独立目录 code/git最小闭环45/，不触碰第 1~4 站的演示目录与证据。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

目录 = os.path.join(本目录, "git最小闭环45")
清空目录(目录)
os.makedirs(目录)

标题("第 45 课最小可验证闭环（6 步）")


def 跑(仓库, *参数, 时间=None):
    码, 出 = git(仓库, *参数, 时间=时间)
    return 出.strip()


# 1. 建上游 + 维护者初始提交
上游路径, 维护者路径 = 建上游与维护者(目录=目录, 上游名="up.git", 维护者名="maintainer", 基准分钟=0)
派生路径 = 建派生(目录=目录, 上游名="up.git", 派生名="fork.git")
我的路径 = 建我的(目录=目录, 派生名="fork.git", 上游名="up.git", 仓库名="mine")
起点 = 短(我的路径, "main")
print("  步骤1 Fork 完成：origin=../fork.git，upstream=../up.git，三处同源 =", 起点)

# 2. 上游前进 1 个提交，学员 fetch upstream → 落后 1（status 不提示）
写文件(维护者路径, "README.md", README_上游2)
git(维护者路径, "add", "README.md")
git(维护者路径, "commit", "-m", "docs: 上游补运行说明", 时间=1)
git(维护者路径, "push", "origin", "main", 时间=1)
跑(我的路径, "fetch", "upstream")
落后 = git(我的路径, "rev-list", "--count", "main..upstream/main")[1].strip()
状态 = 跑(我的路径, "status", "-sb")
print("  步骤2 fetch upstream：落后 %s；status -sb =「%s」（不提示落后上游）" % (落后, 状态.splitlines()[0]))

# 3. merge --ff-only 同步 + push origin main → 三处一致
出3 = 跑(我的路径, "merge", "--ff-only", "upstream/main")
跑(我的路径, "push", "origin", "main")
同步后 = 三指针(我的路径)
print("  步骤3 同步 fork：%s → 三处一致 = %s（%s）" % (
    " ".join(出3.splitlines()[:1]), 同步后["三处一致"], 同步后["本地main"]))

# 4. 提 PR 回上游：feature/迷你 → refs/pull/1/head → 维护者合并
跑(我的路径, "switch", "-c", "feature/迷你")
写文件(我的路径, "迷你功能.py", "# -*- coding: utf-8 -*-\ndef 你好(名):\n    return '你好，' + 名\n")
git(我的路径, "add", "迷你功能.py")
git(我的路径, "commit", "-m", "feat: 增加问候函数", 时间=2)
PR提交 = 短(我的路径, "HEAD")
跑(我的路径, "push", "-u", "origin", "feature/迷你", 时间=2)
跑(我的路径, "push", "upstream", "HEAD:refs/pull/1/head", 时间=2)
跑(维护者路径, "fetch", "origin", "refs/pull/1/head")
跑(维护者路径, "merge", "--no-ff", "FETCH_HEAD", "-m", "Merge PR #1: 增加问候函数", 时间=3)
跑(维护者路径, "push", "origin", "main", 时间=3)
合并提交 = 短(维护者路径, "main")
print("  步骤4 提 PR 回上游：PR提交 %s → 合并 %s（两父）" % (PR提交, 合并提交))

# 5. 本地钩子挡住带 print( 的提交，删掉后放行
钩子目录 = os.path.join(我的路径, ".git", "hooks")
os.makedirs(钩子目录, exist_ok=True)
with open(os.path.join(钩子目录, "pre-commit"), "w", encoding="utf-8", newline="\n") as f:
    f.write('#!/bin/sh\nexec python "$(dirname "$0")/check_mini.py"\n')
with open(os.path.join(钩子目录, "check_mini.py"), "w", encoding="utf-8", newline="\n") as f:
    f.write('''# -*- coding: utf-8 -*-
import subprocess, sys
差异 = subprocess.run(["git", "diff", "--cached", "--unified=0"],
                   capture_output=True, text=True, encoding="utf-8").stdout
for 行 in 差异.splitlines():
    if 行.startswith("+") and not 行.startswith("+++") and "print(" in 行:
        print("pre-commit 拒绝：检测到调试语句 print(，提交前请删除")
        sys.exit(1)
print("pre-commit 通过：暂存区无调试语句")
''')
写文件(我的路径, "待提交.py", "print('调试')\n值 = 42\n")
git(我的路径, "add", "待提交.py")
码拦, 出拦 = git(我的路径, "commit", "-m", "feat: 带调试语句的提交", 允许失败=True, 时间=4)
print("  步骤5a pre-commit 拦下 print(：退出码 %d | %s" % (
    码拦, next((x for x in 出拦.splitlines() if "pre-commit" in x), 出拦.splitlines()[0])))
写文件(我的路径, "待提交.py", "值 = 42\n")
git(我的路径, "add", "待提交.py")
码过, 出过 = git(我的路径, "commit", "-m", "feat: 干净的提交", 时间=5)
print("  步骤5b 删掉 print( 后放行：退出码 %d | %s" % (码过, 出过.splitlines()[0]))

# 6. 再次同步 fork，三处一致
跑(我的路径, "switch", "main")
跑(我的路径, "fetch", "upstream")
跑(我的路径, "merge", "--ff-only", "upstream/main")
跑(我的路径, "push", "origin", "main")
最终 = 三指针(我的路径)
print("  步骤6 同步后三处一致 = %s（%s / %s / %s）" % (
    最终["三处一致"], 最终["本地main"], 最终["fork的main"], 最终["上游main"]))

结论 = {
    "步骤": 6,
    "起点": 起点, "fetch后落后": int(落后), "fetch后status": 状态.splitlines()[0],
    "同步后": 同步后, "PR提交": PR提交, "合并提交": 合并提交,
    "钩子拦截退出码": 码拦, "钩子放行退出码": 码过, "最终": 最终,
}
写证据("最小闭环45.json", 结论)
assert 结论["fetch后落后"] == 1
assert 结论["同步后"]["三处一致"] is True
assert 码拦 != 0 and 码过 == 0
assert 最终["三处一致"] is True
标题("最小闭环 6 步全通过")
