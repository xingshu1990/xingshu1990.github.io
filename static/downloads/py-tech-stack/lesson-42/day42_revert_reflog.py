# -*- coding: utf-8 -*-
"""第 42 课 站 4：已经提交的坏版本——revert 反向提交、reset 挪指针、reflog 捞回来。

运行：cd code && python day42_revert_reflog.py
前提：先跑过 day42_loop.py 与 day42_diff_restore.py（没跑会自动补跑）
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_revert_reflog.py", 2)

程序 = os.path.join(仓库, "作品线.py")


def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()


正确行 = "    平均字数 = round(总字数 / 条数, 2)"
错误行 = "    平均字数 = 总字数 // 条数"

# ---------- 站 4：已经提交的坏版本，用 revert 反向抵消 ----------
标题("8. 把错误版本真提交了（v3），看历史变成 3 条")
源码 = 读文件(仓库, "作品线.py")
写文件(仓库, "作品线.py", 源码.replace(正确行, 错误行))
git(仓库, "add", "作品线.py")
print(git(仓库, "commit", "-m", "v3：把平均字数改成整除（错误示范）", 时间=3)[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())

标题("9. git revert --no-edit HEAD：不改历史，新增一条「反向提交」")
print(git(仓库, "revert", "--no-edit", "HEAD", 时间=4)[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：v3 还在历史里，但顶上多了一条 Revert，内容被抵消回 v2")

# ---------- 站 4：reset --hard 挪指针，reflog 捞回来 ----------
标题("10. git reset --hard HEAD~1：把分支指针往回挪一格（危险动作）")
print(git(仓库, "reset", "--hard", "HEAD~1")[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：Revert 那条提交从 main 的历史里消失了，内容退回坏的 v3")

标题("11. git reflog：时间机器的「黑匣子」，reset 丢的提交还能捞")
print(git(仓库, "reflog", "-n", "6")[1])

标题("12. 用 reflog 里的位置把 Revert 提交捞回来")
print(git(仓库, "reset", "--hard", "HEAD@{1}")[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：HEAD@{1} = 上一步的位置；reflog 默认保留 90 天，是最后的救命绳")
