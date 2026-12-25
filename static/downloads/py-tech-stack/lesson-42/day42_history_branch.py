# -*- coding: utf-8 -*-
"""第 42 课 站 5–6：翻旧账（show / tag / checkout 旧文件）与开分支（switch / merge）。

运行：cd code && python day42_history_branch.py
前提：先跑过 day42_loop.py 与 day42_diff_restore.py
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_history_branch.py", 4)
程序 = os.path.join(仓库, "作品线.py")


def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()


# ---------- 站 5：翻旧账 ----------
标题("1. 现在的历史长什么样（--graph 画线，--decorate 标分支/标签）")
print(git(仓库, "log", "--oneline", "--graph", "--decorate", "--all")[1])

标题("2. 给两个旧版本贴名字（tag）：v1.0 / v2.0")
v1 = git(仓库, "rev-parse", "--short", "HEAD~3")[1]
v2 = git(仓库, "rev-parse", "--short", "HEAD~2")[1]
print("HEAD~3 =", v1, "｜ HEAD~2 =", v2)
print(git(仓库, "tag", "v1.0", "HEAD~3")[1] or "git tag v1.0 HEAD~3 → 成功")
print(git(仓库, "tag", "v2.0", "HEAD~2")[1] or "git tag v2.0 HEAD~2 → 成功")
print("标签列表：", git(仓库, "tag")[1].replace("\n", " ｜ "))

标题("3. git show v1.0 --stat：一次提交到底改了什么")
print(git(仓库, "show", "--stat", "v1.0")[1])

标题("4. git show v1.0:作品线.py：把历史里的旧文件整份打出来")
旧版 = git(仓库, "show", "v1.0:作品线.py")[1]
print("\n".join(旧版.split("\n")[:8]))
print("……（共 %d 行）" % len(旧版.split("\n")))

标题("5. git diff v1.0 v2.0 -- 作品线.py：两个版本之间差在哪")
print(git(仓库, "diff", "v1.0", "v2.0", "--", "作品线.py")[1])

标题("6. 用 git checkout v1.0 -- 作品线.py 把旧版文件取回工作区")
print(git(仓库, "checkout", "v1.0", "--", "作品线.py")[1] or "（无输出=成功）")
print("status --short：")
print(git(仓库, "status", "--short")[1])
print("程序输出：", 跑程序())
print("解读：工作区变成了 v1 的样子（没有好评率）；它同时被放进暂存区")

标题("7. 不想要这个旧版了：restore --staged --worktree 一起退回 HEAD")
git(仓库, "restore", "--staged", "--worktree", "作品线.py")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("程序输出：", 跑程序())

# ---------- 站 6：分支 ----------
标题("8. git switch -c feature/导出：开一条平行时间线")
print(git(仓库, "switch", "-c", "feature/导出")[1])

标题("9. 在分支上加一个「导出文本」函数并提交")
源码 = 读文件(仓库, "作品线.py")
分支版 = 源码.replace(
    '\n\nif __name__ == "__main__":',
    '\n\ndef 导出文本(列表):\n    """把留言拼成一行，用「；」隔开，方便贴进报告。"""\n    return "；".join(x.strip() for x in 列表)\n\n\nif __name__ == "__main__":'
).replace(
    '          % (条数, 平均字数, 退款数, 好评数, 好评率))',
    '          % (条数, 平均字数, 退款数, 好评数, 好评率))\n    print("导出：" + 导出文本(留言))'
)
assert 分支版 != 源码 and "导出文本" in 分支版
写文件(仓库, "作品线.py", 分支版)
git(仓库, "add", "作品线.py")
print(git(仓库, "commit", "-m", "feature：增加导出文本函数", 时间=5)[1])
print("程序输出：", 跑程序())

标题("10. 两条分支现在分叉了：main 上没有这次提交")
print(git(仓库, "log", "--oneline", "--graph", "--decorate", "--all")[1])

标题("11. 切回 main：分支上的改动不会跟过来")
print(git(仓库, "switch", "main")[1])
print("程序输出：", 跑程序())
print("解读：main 还是老样子，没有「导出：」那一行")

标题("12. git merge --no-ff：把分支合回 main，并留下合并记录")
print(git(仓库, "merge", "--no-ff", "feature/导出", "-m", "合并 feature/导出：增加导出文本函数", 时间=6)[1])
print(git(仓库, "log", "--oneline", "--graph", "--decorate")[1])
print("程序输出：", 跑程序())

标题("13. 分支已合并，可以删掉牌子；标签还留在历史里")
print(git(仓库, "branch", "-d", "feature/导出")[1])
print("剩余分支：", git(仓库, "branch")[1].strip())
print("标签：", git(仓库, "tag")[1].replace("\n", " ｜ "))
