# -*- coding: utf-8 -*-
"""第 42 课 站 3：diff 看改动、restore 退回、restore --staged 撤出暂存区。

运行：cd code && python day42_diff_restore.py
前提：先跑过 day42_loop.py（没跑会自动补跑）
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_diff_restore.py", 2)
程序 = os.path.join(仓库, "作品线.py")


def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()


正确行 = "    平均字数 = round(总字数 / 条数, 2)"
错误行 = "    平均字数 = 总字数 // 条数"

# ---------- 站 3：改坏了，先看 diff ----------
标题("1. 手滑把「四舍五入」改成了「整除」，先 git status")
源码 = 读文件(仓库, "作品线.py")
assert 正确行 in 源码
写文件(仓库, "作品线.py", 源码.replace(正确行, 错误行))
print(git(仓库, "status", "--short")[1])
print("解读：行首的 M = modified（已修改，还没暂存）")

标题("2. git diff：工作区 vs 暂存区（还没 add 的改动）")
print(git(仓库, "diff")[1])
print("解读：- 开头是旧行（仓库里有的），+ 开头是你刚写的新行")

标题("3. 跑一下，看看这个「小改动」的后果")
print("程序输出：", 跑程序())
print("解读：52 ÷ 5 = 10.4，整除把 .4 吃掉了 → 平均字数 10.00 是错的")

标题("4. git restore：一键退回上一次提交的样子")
print("git restore 作品线.py →", git(仓库, "restore", "作品线.py")[1] or "（无输出=成功）")
print("git status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("git diff →", git(仓库, "diff")[1] or "（空=没有差异）")
print("程序输出：", 跑程序())
print("解读：restore 只动工作区，不改历史；刚才的改动没提交，直接消失")

# ---------- 站 4：暂存了也能反悔 ----------
标题("5. 改了 README 并 git add：进了暂存区，再反悔")
说明 = 读文件(仓库, "README.md")
写文件(仓库, "README.md", 说明 + "\n- 待定：准备加导出功能\n")
git(仓库, "add", "README.md")
print("add 之后 status --short：")
print(git(仓库, "status", "--short")[1])
print("解读：M 在第一列（M␣）= 改动已进暂存区")

标题("6. git restore --staged：只把文件撤出暂存区，改动还在")
print(git(仓库, "restore", "--staged", "README.md")[1] or "（无输出=成功）")
print(git(仓库, "status", "--short")[1])
print("解读：M 挪到第二列（␣M）= 改动还在工作区，只是没暂存")

标题("7. 再 git restore 丢掉工作区改动，彻底回到干净状态")
git(仓库, "restore", "README.md")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
