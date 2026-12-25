# -*- coding: utf-8 -*-
"""第 42 课 今日作业：在 code/作业42/ 里独立完成 6 步 Git 操作。

运行：cd code && python day42_hw.py
产出：code/作业42/（你的作业仓库）、code/作业结果42.json
"""
import json
import os

from day42_common import (git, 写文件, 读文件, 重建仓库, 本目录, 标题)

仓库 = os.path.join(本目录, "作业42")
结果 = {}

# ---------- HW42A：建仓库 + 第一次提交 ----------
重建仓库(仓库)
git(仓库, "init", "-b", "main")
git(仓库, "config", "user.name", "学员")
git(仓库, "config", "user.email", "student@example.local")
git(仓库, "config", "core.autocrlf", "false")
git(仓库, "config", "core.quotepath", "false")
V1 = "1. 先看状态再提交\n2. 一次只做一件事\n"
V2 = "1. 先看状态再提交\n2. 一次只做一件事\n3. 提交说明写清楚\n"
写文件(仓库, "待办.txt", V1)
print(git(仓库, "add", "待办.txt")[1] or "git add 待办.txt → 成功")
print(git(仓库, "commit", "-m", "作业 v1：建立待办清单", 时间=1)[1])
结果["HW42A"] = {"第一次提交后提交数": len(git(仓库, "log", "--oneline")[1].splitlines())}
print("HW42A 提交数 =", 结果["HW42A"]["第一次提交后提交数"])

# ---------- HW42B：改文件并提交第二版 ----------
标题("HW42B：给待办加第 3 条，提交 v2")
写文件(仓库, "待办.txt", V2)
git(仓库, "add", "待办.txt")
print(git(仓库, "commit", "-m", "作业 v2：补充第 3 条待办", 时间=2)[1])
结果["HW42B"] = {"第二次提交后提交数": len(git(仓库, "log", "--oneline")[1].splitlines())}
print("HW42B 提交数 =", 结果["HW42B"]["第二次提交后提交数"])

# ---------- HW42C：改坏 → git restore 退回 ----------
标题("HW42C：把第 2 条改成「一次做十件事」，再用 git restore 退回")
坏版 = V2.replace("2. 一次只做一件事", "2. 一次做十件事")
写文件(仓库, "待办.txt", 坏版)
print("改坏后：", git(仓库, "status", "--short")[1])
git(仓库, "restore", "待办.txt")
恢复后 = 读文件(仓库, "待办.txt")
结果["HW42C"] = {"恢复后与v2一致": 恢复后 == V2,
               "恢复后状态": git(仓库, "status", "--short")[1]}
print("恢复后与 v2 一致：", 结果["HW42C"]["恢复后与v2一致"])
print("恢复后状态：", 结果["HW42C"]["恢复后状态"] or "（空=干净）")

# ---------- HW42D：开分支、加第 4 条、切回 main、合并 ----------
标题("HW42D：开分支 feature/加第4条，加一行后切回 main 看差异，再合并")
print(git(仓库, "switch", "-c", "feature/加第4条")[1])
写文件(仓库, "待办.txt", V2 + "4. 做完看 git log\n")
git(仓库, "add", "待办.txt")
print(git(仓库, "commit", "-m", "作业 feature：增加第 4 条待办", 时间=3)[1])
print(git(仓库, "switch", "main")[1])
main有第4条 = "4. 做完看 git log" in 读文件(仓库, "待办.txt")
print("切回 main 后，待办里有第 4 条吗？", main有第4条)
print(git(仓库, "merge", "--no-ff", "feature/加第4条", "-m", "作业 merge：合并 feature/加第4条", 时间=4)[1])
合并后有第4条 = "4. 做完看 git log" in 读文件(仓库, "待办.txt")
print("合并后，待办里有第 4 条吗？", 合并后有第4条)
print(git(仓库, "branch", "-d", "feature/加第4条")[1])
结果["HW42D"] = {"main上有第4条": main有第4条, "合并后有第4条": 合并后有第4条,
               "合并提交数": len([x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()])}

# ---------- HW42E：.gitignore 忽略日志 ----------
标题("HW42E：写 .gitignore 忽略 *.log，提交后确认日志没进仓库")
写文件(仓库, ".gitignore", "*.log\n")
写文件(仓库, "运行日志.log", "2026-12-22 作业运行记录\n")
git(仓库, "add", ".")
print(git(仓库, "status", "--short")[1])
print(git(仓库, "commit", "-m", "作业 chore：忽略日志文件", 时间=5)[1])
忽略退出码 = git(仓库, "check-ignore", "运行日志.log", 允许失败=True)[0]
被管 = git(仓库, "ls-files")[1].splitlines()
结果["HW42E"] = {"忽略生效": 忽略退出码 == 0, "日志进仓库": "运行日志.log" in 被管,
               "被管文件": 被管, "最终状态": git(仓库, "status", "--short")[1]}
print("忽略生效（check-ignore 退出码 0）：", 结果["HW42E"]["忽略生效"])
print("日志进仓库：", 结果["HW42E"]["日志进仓库"], "｜ 被管文件：", "、".join(被管))
print("最终状态：", 结果["HW42E"]["最终状态"] or "（空=干净）")

# ---------- HW42F：手算 4 个数 ----------
标题("HW42F：手算 4 个数（从仓库里量出来）")
总提交 = len(git(仓库, "log", "--oneline")[1].splitlines())
合并数 = len([x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()])
普通数 = 总提交 - 合并数
待办行数 = len(读文件(仓库, "待办.txt").splitlines())
待办提交数 = len([x for x in git(仓库, "log", "--oneline", "--", "待办.txt")[1].splitlines() if x.strip()])
print("总提交 = %d；合并 = %d；普通 = %d - %d = %d" % (总提交, 合并数, 总提交, 合并数, 普通数))
print("待办.txt 行数 = %d；碰过 待办.txt 的提交数 = %d" % (待办行数, 待办提交数))
结果["HW42F"] = {"总提交": 总提交, "合并": 合并数, "普通": 普通数,
               "待办行数": 待办行数, "待办提交数": 待办提交数}

json.dump(结果, open(os.path.join(本目录, "作业结果42.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("\n已写入 code/作业结果42.json")
print("接着运行：python _hw42_check.py")
