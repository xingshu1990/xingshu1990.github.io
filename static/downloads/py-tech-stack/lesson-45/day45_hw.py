# -*- coding: utf-8 -*-
"""第 45 课今日作业：在独立目录 code/git作业45/ 亲手走 6 步最小动手任务并写证据。
对应课程「今日作业」1~6 题；跑完再用 python _hw45_check.py 复核。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

目录 = os.path.join(本目录, "git作业45")
清空目录(目录)
os.makedirs(目录)

标题("第 45 课今日作业（6 题）")


def 跑(仓库, *参数, 时间=None):
    return git(仓库, *参数, 时间=时间)[1].strip()


# 作业 1：自己配 origin + upstream
上游, 维护 = 建上游与维护者(目录=目录, 上游名="up.git", 维护者名="maintainer", 基准分钟=0)
建派生(目录=目录, 上游名="up.git", 派生名="fork.git")
我的 = 建我的(目录=目录, 派生名="fork.git", 上游名="up.git", 仓库名="mine")
远程4 = [美化(x) for x in 跑(我的, "remote", "-v").splitlines()]
print("  作业1 git remote -v：")
for x in 远程4:
    print("    " + x)

# 作业 2：上游前进 2 个提交 → fetch upstream → 算落后
写文件(维护, "README.md", README_上游2)
git(维护, "add", "README.md")
git(维护, "commit", "-m", "docs: 上游加运行说明", 时间=1)
写文件(维护, "留言工具.py", 工具_上游3)
写文件(维护, "test_留言工具.py", 测试_上游3)
git(维护, "add", ".")
git(维护, "commit", "-m", "fix: 空列表返回 0.0", 时间=2)
git(维护, "push", "origin", "main", 时间=2)
跑(我的, "fetch", "upstream")
落后 = int(git(我的, "rev-list", "--count", "main..upstream/main")[1].strip())
状态行 = 跑(我的, "status", "-sb").splitlines()[0]
print("  作业2 fetch 后：main..upstream/main = %d；status -sb =「%s」" % (落后, 状态行))

# 作业 3：merge --ff-only 同步 → push origin main → 三处一致
跑(我的, "merge", "--ff-only", "upstream/main")
跑(我的, "push", "origin", "main")
同步后 = 三指针(我的)
print("  作业3 同步后：本地 %s / fork %s / 上游 %s / 三处一致 %s" % (
    同步后["本地main"], 同步后["fork的main"], 同步后["上游main"], 同步后["三处一致"]))

# 作业 4：在独立分支堆 4 个碎提交 → rebase -i squash 成 2 个
跑(我的, "switch", "-c", "hw/整理")
写文件(我的, "作业报表.py", "# 第1版\n值 = 1\n")
git(我的, "add", "作业报表.py")
git(我的, "commit", "-m", "wip: 第一版", 时间=3)
写文件(我的, "作业报表.py", "# 第2版（调试）\nprint('调试')\n值 = 2\n")
git(我的, "add", "作业报表.py")
git(我的, "commit", "-m", "debug: 加调试打印", 时间=4)
写文件(我的, "作业报表.py", "# 第3版（正式）\ndef 算():\n    return 2\n")
git(我的, "add", "作业报表.py")
git(我的, "commit", "-m", "feat: 写正式函数", 时间=5)
写文件(我的, "test_作业报表.py", "import unittest\nfrom 作业报表 import 算\nclass T(unittest.TestCase):\n    def test_算(self):\n        self.assertEqual(算(), 2)\n")
git(我的, "add", "test_作业报表.py")
git(我的, "commit", "-m", "test: 加单元测试", 时间=6)
前日志 = 日志(我的, "main..HEAD")
原树 = git(我的, "rev-parse", "HEAD^{tree}")[1].strip()
c1, c2, c3, c4 = [x[0] for x in reversed(前日志)]
计划路径 = os.path.join(记录目录, "作业计划.json")
os.makedirs(记录目录, exist_ok=True)
json.dump({"改写": {c2: {"cmd": "squash"}, c3: {"cmd": "squash"}}},
          open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
按作业 = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=我的,
                    capture_output=True, text=True, encoding="utf-8", errors="replace")
码整, 出整 = git(我的, "rebase", "-i", "main", 允许失败=True,
              额外环境=编辑器环境(计划路径, "feat: 作业报表正式版（压缩 wip/debug/feat）\n"), 时间=7)
后日志 = 日志(我的, "main..HEAD")
新树 = git(我的, "rev-parse", "HEAD^{tree}")[1].strip()
含调试 = "调试" in 读文件(我的, "作业报表.py")
print("  作业4 rebase -i：提交 %d → %d；树相同 %s；含调试 %s" % (
    len(前日志), len(后日志), 原树 == 新树, 含调试))
跑(我的, "switch", "main")

# 作业 5：装本地 pre-commit 钩子（挡 print(），先拦后放
钩子目录 = os.path.join(我的, ".git", "hooks")
os.makedirs(钩子目录, exist_ok=True)
with open(os.path.join(钩子目录, "pre-commit"), "w", encoding="utf-8", newline="\n") as f:
    f.write('#!/bin/sh\nexec python "$(dirname "$0")/hw_check.py"\n')
with open(os.path.join(钩子目录, "hw_check.py"), "w", encoding="utf-8", newline="\n") as f:
    f.write('''# -*- coding: utf-8 -*-
import subprocess, sys
差异 = subprocess.run(["git", "diff", "--cached", "--unified=0"],
                   capture_output=True, text=True, encoding="utf-8").stdout
for 行 in 差异.splitlines():
    if 行.startswith("+") and not 行.startswith("+++") and "print(" in 行:
        print("pre-commit 拒绝：暂存区有调试语句 print(")
        sys.exit(1)
''')
写文件(我的, "作业钩子样本.py", "print('调试')\n结果 = 99\n")
git(我的, "add", "作业钩子样本.py")
码拦, 出拦 = git(我的, "commit", "-m", "feat: 带调试语句", 允许失败=True, 时间=8)
写文件(我的, "作业钩子样本.py", "结果 = 99\n")
git(我的, "add", "作业钩子样本.py")
码过, 出过 = git(我的, "commit", "-m", "feat: 干净提交", 时间=9)
print("  作业5 钩子：拦下退出码 %d / 放行退出码 %d" % (码拦, 码过))

# 作业 6：报错排查（从 报错45.json 抽 3 个坑，写现象/原因/修法）
报错 = json.load(open(os.path.join(本目录, "报错45.json"), encoding="utf-8"))
排查 = [{"编号": k["编号"], "现象": k["真实输出"].splitlines()[0][:120],
         "原因": k["原因"], "修法": k["修法"]} for k in 报错["坑"][:3]]
print("  作业6 报错排查：坑 " + " / ".join(x["编号"] for x in 排查))

结果 = {
    "作业1": {"远程": 远程4, "行数": len(远程4)},
    "作业2": {"落后": 落后, "status": 状态行},
    "作业3": 同步后,
    "作业4": {"前": 前日志, "后": 后日志, "提交数前": len(前日志), "提交数后": len(后日志),
            "原树": 原树, "新树": 新树, "树相同": 原树 == 新树, "含调试": 含调试,
            "退出码": 码整, "单元测试": 按作业.stdout.strip().splitlines()[-1] if 按作业.stdout.strip() else ""},
    "作业5": {"拦下退出码": 码拦, "拦下输出": 美化(出拦)[:300],
            "放行退出码": 码过, "放行输出": 美化(出过)[:300]},
    "作业6": 排查,
}
写证据("作业结果45.json", 结果)

日志行 = ["# 第 45 课作业日志", "", "## 作业 1：两条远程",
          "| 远程 | 地址 | 用途 |", "|---|---|---|",
          "| origin | ../fork.git | 自己的 fork，可写 |",
          "| upstream | ../up.git | 上游总店，只读 |", "",
          "## 作业 2：fetch 后的静默",
          "- git rev-list --count main..upstream/main = %d" % 落后,
          "- git status -sb = %s（只比 fork，不提示落后上游）" % 状态行, "",
          "## 作业 3：同步到三处一致",
          "- 本地 %s / fork %s / 上游 %s / 一致 %s" % (
              同步后["本地main"], 同步后["fork的main"], 同步后["上游main"], 同步后["三处一致"]), "",
          "## 作业 4：rebase -i squash",
          "- 提交 %d → %d，树相同 %s，含调试 %s，退出码 %d" % (
              len(前日志), len(后日志), 原树 == 新树, 含调试, 码整), "",
          "## 作业 5：本地 pre-commit",
          "- 带 print( 被拦（退出码 %d），删掉后放行（退出码 %d）" % (码拦, 码过), "",
          "## 作业 6：报错排查",
          "- " + " / ".join("坑 %s：%s" % (x["编号"], x["修法"][:40]) for x in 排查), ""]
文本 = "\n".join(日志行)
with open(os.path.join(本目录, "作业日志45.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(文本)
print("\n  作业日志45.md：%d 字符 / %d 行" % (len(文本), len(文本.splitlines())))
标题("今日作业完成")
