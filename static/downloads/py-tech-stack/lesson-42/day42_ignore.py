# -*- coding: utf-8 -*-
"""第 42 课 站 7：.gitignore——让缓存、虚拟环境、运行日志不进版本库。

运行：cd code && python day42_ignore.py
前提：先跑过 day42_history_branch.py
"""
import os

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_ignore.py", 6)

# ---------- 1. 先造几个「不该进仓库」的文件 ----------
标题("1. 造 4 个不该进版本库的文件：日志 / 缓存 / 虚拟环境 / 临时笔记")
写文件(仓库, "运行日志.txt", "2026-12-22 09:00:01 程序启动\n2026-12-22 09:00:02 读取留言 5 条\n")
写文件(仓库, "__pycache__/作品线.cpython-313.pyc", "（模拟 Python 编译缓存，二进制内容）\n")
写文件(仓库, ".venv/假依赖.py", "# 模拟虚拟环境里装的一堆第三方包\n")
写文件(仓库, "临时笔记.md", "# 临时笔记\n\n- 记得给平均字数加四舍五入\n")
print("status --short（全都没被跟踪）：")
print(git(仓库, "status", "--short")[1])

# ---------- 2. 写 .gitignore ----------
标题("2. 写 .gitignore：一行一条规则，# 开头是注释")
忽略规则 = '''# Python 运行时产生的缓存
__pycache__/
*.pyc

# 虚拟环境（体积大、随时能重建）
.venv/

# 本机运行日志
*.log
运行日志.txt
'''
写文件(仓库, ".gitignore", 忽略规则)
print(忽略规则.rstrip())

标题("3. 再看 status：4 个文件里 3 个被规则挡住了")
print(git(仓库, "status", "--short")[1])
print("解读：只剩 .gitignore 和 临时笔记.md；日志 / 缓存 / .venv 不再出现")

标题("4. git check-ignore -v：查某个文件被哪条规则命中（-v 显示文件与行号）")
print(git(仓库, "check-ignore", "-v", "运行日志.txt", "__pycache__/作品线.cpython-313.pyc",
          ".venv/假依赖.py")[1])

标题("5. git status --ignored --short：被忽略的文件也能列出来（!! 开头）")
print(git(仓库, "status", "--ignored", "--short")[1])

标题("6. git add . 之后：被忽略的文件不会进暂存区")
git(仓库, "add", ".")
print(git(仓库, "status", "--short")[1])
print(git(仓库, "commit", "-m", "chore：加入 .gitignore，忽略缓存、虚拟环境与运行日志", 时间=7)[1])

标题("7. git ls-files：仓库真正在管的文件清单（没有日志、没有 .venv）")
print(git(仓库, "ls-files")[1])

# ---------- 3. 已经跟踪的文件，.gitignore 管不住 ----------
标题("8. 坑：临时笔记.md 已经提交过，再写进 .gitignore 也管不住它")
写文件(仓库, ".gitignore", 忽略规则 + "临时笔记.md\n")
print(git(仓库, "status", "--short")[1])
print("解读：.gitignore 只对「未跟踪」文件生效；已跟踪的文件改了规则也不会自动消失")

标题("9. 正确做法：git rm --cached 把它移出版本库（本地文件保留）")
print(git(仓库, "rm", "--cached", "临时笔记.md")[1])
print("status --short：")
print(git(仓库, "status", "--short")[1])
print("本地文件还在吗？", os.path.exists(os.path.join(仓库, "临时笔记.md")))
git(仓库, "add", ".gitignore")
print(git(仓库, "commit", "-m", "chore：把临时笔记移出版本库（本地文件保留）", 时间=8)[1])

标题("10. 收尾检查：状态干净、清单里没有临时笔记")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("git ls-files：")
print(git(仓库, "ls-files")[1])
