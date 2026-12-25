# -*- coding: utf-8 -*-
"""第 45 课第 3 站：本地 Git Hook —— pre-commit / commit-msg / pre-push，以及 --no-verify 与 hooksPath。

做法：在学员仓库 my45 里新建分支 feature/钩子演示，把 3 个钩子放进 .githooks/ 目录（随仓库版本化），
用 `git config core.hooksPath .githooks` 启用（团队共享方案，.git/hooks 里的文件不进版本库）。
然后逐个尝试：语法错误 / breakpoint() / FIXME / 说明不合规 / 说明太长 → 被拦；合规提交 → 通过；
--no-verify → 绕过；取消 hooksPath → 钩子失效；推 main → pre-push 拦；推 feature 分支 → 放行。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

确保到("day45_hooks.py")
仓库 = 我的仓库
标题("第 45 课 第 3 站：本地 Git Hook（pre-commit / commit-msg / pre-push）")

# ======================= 钩子源码 =======================
pre_commit_py = '''# -*- coding: utf-8 -*-
"""pre-commit 钩子：提交前检查暂存区里的 .py 文件（语法、调试残留、未完成标记）。"""
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

禁用词 = [("break" + "point(", "调试残留 breakpoint()"), ("FIX" + "ME", "未完成标记 FIXME")]
问题 = []
名单 = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
                    capture_output=True, text=True, encoding="utf-8").stdout.split()
for 路径 in 名单:
    if not 路径.endswith(".py") or 路径.startswith(".githooks/"):
        continue
    内容 = subprocess.run(["git", "show", ":" + 路径], capture_output=True, text=True,
                        encoding="utf-8", errors="replace").stdout
    try:
        compile(内容, 路径, "exec")
    except SyntaxError as e:
        问题.append("%s 第 %s 行语法错误：%s" % (路径, e.lineno, e.msg))
    for 词, 说明 in 禁用词:
        if 词 in 内容:
            问题.append("%s 含%s" % (路径, 说明))
if 问题:
    print("pre-commit 拦截：以下问题修好再提交——")
    for x in 问题:
        print("  - " + x)
    sys.exit(1)
print("pre-commit 通过：暂存区的 .py 文件语法正常、无调试残留")
'''

commit_msg_py = '''# -*- coding: utf-8 -*-
"""commit-msg 钩子：检查提交说明首行格式（feat: / fix: ...）与长度（≤ 50 字符）。"""
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

路径 = sys.argv[1]
行们 = [x.strip() for x in open(路径, encoding="utf-8", errors="replace")
       if x.strip() and not x.startswith("#")]
首行 = 行们[0] if 行们 else ""

if 首行.startswith("Merge "):
    print("commit-msg 通过：合并提交放行")
    sys.exit(0)

规则 = re.compile(r"^(feat|fix|docs|test|chore|refactor)(\\([^)]+\\))?: .+")
if not 规则.match(首行):
    print("commit-msg 拦截：说明要形如「feat: 做了什么」（类型 feat/fix/docs/test/chore/refactor）")
    print("  你写的是：" + 首行)
    sys.exit(1)
if len(首行) > 50:
    print("commit-msg 拦截：首行 %d 个字符，超过 50 字符上限" % len(首行))
    print("  你写的是：" + 首行)
    sys.exit(1)
print("commit-msg 通过：%d 个字符｜%s" % (len(首行), 首行))
'''

pre_push_py = '''# -*- coding: utf-8 -*-
"""pre-push 钩子：禁止直接推 main（本地兜底；上游服务端还有自己的钩子）。"""
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

拒绝 = []
for 行 in sys.stdin:
    部分 = 行.split()
    if len(部分) != 4:
        continue
    本地引用, 本地指纹, 远程引用, 远程指纹 = 部分
    if 远程引用 == "refs/heads/main":
        拒绝.append("禁止直接推 main（%s → %s）；请推 feature 分支再提 PR" % (本地引用, 远程引用))
if 拒绝:
    print("pre-push 拦截：")
    for x in 拒绝:
        print("  - " + x)
    sys.exit(1)
print("pre-push 通过：没有直接推 main")
'''

钩子外壳 = '#!/bin/sh\nexec python "$(dirname "$0")/%s" %s\n'

钩子文件 = {
    ".githooks/pre-commit": 钩子外壳 % ("check_pre_commit.py", ""),
    ".githooks/commit-msg": 钩子外壳 % ("check_commit_msg.py", '"$1"'),
    ".githooks/pre-push": 钩子外壳 % ("check_pre_push.py", '"$@"'),
    ".githooks/check_pre_commit.py": pre_commit_py,
    ".githooks/check_commit_msg.py": commit_msg_py,
    ".githooks/check_pre_push.py": pre_push_py,
}

# ======================= 准备分支与钩子 =======================
git(仓库, "rebase", "--abort", 允许失败=True)
git(仓库, "switch", "main", 允许失败=True)
git(仓库, "branch", "-D", "feature/钩子演示", 允许失败=True)
码, 输出 = git(仓库, "switch", "-c", "feature/钩子演示")
print(" ", 输出.splitlines()[0] if 输出 else "")
for 名, 内容 in 钩子文件.items():
    写文件(仓库, 名, 内容)
git(仓库, "config", "core.hooksPath", ".githooks")
git(仓库, "add", ".githooks")
码, 输出 = git(仓库, "commit", "-m", "chore: 安装团队共享钩子（.githooks）", 时间=40)
print("  安装提交：", 输出.replace("\n", " / ")[:220])

尝试们 = []


def 记尝试(编号, 说明, 命令文本, 码, 输出, 拦截, 额外=None):
    首几行 = [x for x in 输出.splitlines() if x.strip()][:6]
    项 = {"编号": 编号, "说明": 说明, "命令": 命令文本, "退出码": 码,
          "拦截": 拦截, "输出": 美化("\n".join(首几行))[:700]}
    if 额外:
        项.update(额外)
    尝试们.append(项)
    print("  [%s] %s → 退出码 %d，%s" % (编号, 说明, 码, "被拦" if 拦截 else "放行"))
    for x in 首几行[:3]:
        print("        " + 美化(x))


def 清理文件(文件们):
    git(仓库, "reset", "-q", 允许失败=True)
    for 名 in 文件们:
        码, _ = git(仓库, "ls-files", "--error-unmatch", 名, 允许失败=True)
        if 码 == 0:
            git(仓库, "checkout", "--", 名, 允许失败=True)  # 已跟踪文件：恢复成仓库里的版本
        else:
            p = os.path.join(仓库, 名)
            if os.path.exists(p):
                os.remove(p)


def 提交尝试(编号, 说明, 消息, 文件们=None, 额外参数=(), 分钟=None, 成功后回退=False):
    """在 feature/钩子演示 上尝试一次 git commit，记录是否被钩子拦下。"""
    文件们 = 文件们 or {}
    for 名, 内容 in 文件们.items():
        写文件(仓库, 名, 内容)
    if 文件们:
        git(仓库, "add", *文件们.keys())
    命令 = ["commit", *额外参数, "-m", 消息]
    码, 输出 = git(仓库, *命令, 允许失败=True, 时间=分钟)
    拦截 = 码 != 0
    记尝试(编号, 说明, "git " + " ".join(命令), 码, 输出, 拦截)
    if not 拦截 and 成功后回退:
        git(仓库, "reset", "--hard", "HEAD~1")
    清理文件(文件们)
    return 拦截, 码, 输出


# ======================= 逐个尝试 =======================
标题("1. pre-commit：语法错误 / breakpoint() / FIXME")
提交尝试("01", "提交含语法错误的 坏语法.py", "feat: 加一个坏文件",
     {"坏语法.py": "def 坏(:\n    pass\n"})
提交尝试("02", "提交含 breakpoint() 的 调试.py", "feat: 加调试脚本",
     {"调试.py": "def 算(a):\n    breakpoint()\n    return a + 1\n"})
提交尝试("03", "提交含 FIXME 的 待办.py", "feat: 加待办模块",
     {"待办.py": "# FIXME 以后补上\n值 = 1\n"})

标题("2. commit-msg：说明格式与长度")
干净 = "# -*- coding: utf-8 -*-\n\"\"\"干净的小模块。\"\"\"\n\n\ndef 平方(x):\n    return x * x\n"
提交尝试("04", "说明写成「改了一下」", "改了一下", {"干净.py": 干净})
拦截, 码, 输出 = 提交尝试("05", "说明写成 feat: 增加平方函数（合规）", "feat: 增加平方函数", {"干净.py": 干净}, 分钟=41)
提交提交 = 短(仓库, "HEAD")
提交尝试("06", "说明太长（超过 50 字符）",
     "feat: 给平方函数补充一段特别特别特别特别特别特别特别特别特别特别特别特别特别特别特别长的说明超过五十字符",
     {"干净.py": 干净 + "\n\n# 第二版\n"})

标题("3. --no-verify 与 hooksPath：钩子可以被绕过、也可以整个失效")
拦截, 码, 输出 = 提交尝试("07", "git commit --no-verify 提交语法错误文件（绕过）",
                   "feat: 绕过钩子提交坏文件", {"坏语法.py": "def 坏(:\n    pass\n"},
                   额外参数=("--no-verify",), 成功后回退=True)

git(仓库, "config", "--unset", "core.hooksPath")
拦截, 码, 输出 = 提交尝试("08", "取消 core.hooksPath 后提交语法错误文件（钩子未启用）",
                   "feat: 没启用钩子时坏文件也能提交", {"坏语法.py": "def 坏(:\n    pass\n"},
                   成功后回退=True)
git(仓库, "config", "core.hooksPath", ".githooks")
print("  已恢复 core.hooksPath =", git(仓库, "config", "core.hooksPath")[1].strip())

标题("4. pre-push：禁止直接推 main，feature 分支放行")
码, 输出 = git(仓库, "push", "origin", "feature/钩子演示:main", 允许失败=True)
记尝试("09", "本地 pre-push 拦下「把 feature 分支推到 fork 的 main」", "git push origin feature/钩子演示:main", 码, 输出, 码 != 0)
fork头 = 短(派生仓库, "main")
print("  fork45.git 的 main 仍是：", fork头, "（没被推上去）")

码, 输出 = git(仓库, "push", "-u", "origin", "feature/钩子演示", 时间=42)
记尝试("10", "推 feature 分支到自己的 fork（放行）", "git push -u origin feature/钩子演示", 码, 输出, 码 != 0)
fork分支 = git(派生仓库, "rev-parse", "--short", "refs/heads/feature/钩子演示")[1].strip()
print("  fork45.git 的 feature/钩子演示 =", fork分支, "｜本地提交 =", 提交提交)

钩子列表 = sorted(os.listdir(os.path.join(仓库, ".githooks")))
样例 = [x for x in sorted(os.listdir(os.path.join(仓库, ".git", "hooks"))) if x.endswith(".sample")]

# 回 main 分支，保持仓库停在中性状态
git(仓库, "switch", "main")

结果 = {
    "钩子目录": ".githooks",
    "hooksPath": ".githooks",
    "钩子文件": 钩子列表,
    "git自带样例": 样例,
    "安装提交": 提交提交,
    "安装输出": 美化(输出)[:300],
    "尝试": 尝试们,
    "通过提交": 提交提交,
    "fork分支": fork分支,
    "fork的main": fork头,
    "分支": "feature/钩子演示",
}
写证据("钩子45.json", 结果)
标记完成("day45_hooks.py")
标题("第 3 站完成")
