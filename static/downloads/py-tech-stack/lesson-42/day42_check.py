# -*- coding: utf-8 -*-
"""第 42 课 自检：读 4 份 JSON 证据 + 重新问仓库 57 个问题。

运行：cd code && python day42_check.py
"""
import json
import os

from day42_common import git, 读文件, 本目录, 演示仓库, 标题

工具仓库 = os.path.join(本目录, "git工具42")
报错仓库 = os.path.join(本目录, "git报错42")
作业仓库 = os.path.join(本目录, "作业42")

手算 = json.load(open(os.path.join(本目录, "手算42.json"), encoding="utf-8"))
报错 = json.load(open(os.path.join(本目录, "报错42.json"), encoding="utf-8"))
作业 = json.load(open(os.path.join(本目录, "作业结果42.json"), encoding="utf-8"))
变更日志 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()

分组 = {}
当前组 = [None]


def 组(名):
    当前组[0] = 名
    分组[名] = []


def 查(说明, 条件):
    分组[当前组[0]].append((说明, bool(条件)))


# ---------- A 最小闭环与历史 ----------
组("A")
A日志 = [x for x in git(演示仓库, "log", "--oneline")[1].splitlines() if x.strip()]
A合并 = [x for x in git(演示仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()]
A反向 = [x for x in git(演示仓库, "log", "--grep=^Revert", "--oneline")[1].splitlines() if x.strip()]
A标签 = git(演示仓库, "tag")[1].splitlines()
A时间 = git(演示仓库, "log", "--reverse", "--format=%ci")[1].splitlines()
查("演示仓库存在", os.path.exists(os.path.join(演示仓库, ".git")))
查("提交总数 == 8", len(A日志) == 8)
查("第一次提交是 v1", "v1：作品线基础版" in A日志[-1])
查("最新提交是 chore：把临时笔记移出版本库", "把临时笔记移出版本库" in A日志[0])
查("标签 v1.0 存在", "v1.0" in A标签)
查("标签 v2.0 存在", "v2.0" in A标签)
查("8 = 6 普通 + 1 合并 + 1 反向", len(A日志) - len(A合并) - len(A反向) == 6)
查("提交时间从 09:01 到 09:08", A时间[0][11:16] == "09:01" and A时间[-1][11:16] == "09:08")

# ---------- B diff / restore / revert / reflog ----------
组("B")
B头 = git(演示仓库, "show", "HEAD:作品线.py")[1]
B记录 = git(演示仓库, "reflog", "-n", "20")[1]
查("HEAD 的 作品线.py 含 导出文本 函数", "def 导出文本" in B头)
查("HEAD 的 作品线.py 用 round 保留两位", "平均字数 = round(总字数 / 条数, 2)" in B头)
查("HEAD 的 作品线.py 不含整除错误", "总字数 // 条数" not in B头)
查("历史里有 Revert 提交", len(A反向) == 1)
查("reflog 里有 revert 记录", "revert: Revert" in B记录)
查("reflog 里有 reset: moving to HEAD~1", "reset: moving to HEAD~1" in B记录)
查("工作区干净", git(演示仓库, "status", "--short")[1] == "")
查("分支只剩 main", [x.strip("* ").strip() for x in git(演示仓库, "branch")[1].splitlines() if x.strip()] == ["main"])

# ---------- C 分支与合并 ----------
组("C")
C合并全 = [x for x in git(演示仓库, "log", "--merges", "--format=%H")[1].splitlines() if x.strip()]
C父 = git(演示仓库, "rev-list", "--parents", "-n", "1", C合并全[0])[1].split() if C合并全 else []
C行 = len(B头.splitlines())
查("合并提交只有 1 个", len(C合并全) == 1)
查("合并提交有 2 个父提交", len(C父) == 3)
查("HEAD 的 作品线.py 是 35 行", C行 == 35)
查("v1.0 的 作品线.py 是 24 行", len(git(演示仓库, "show", "v1.0:作品线.py")[1].splitlines()) == 24)
查("v2.0 的 作品线.py 是 29 行", len(git(演示仓库, "show", "v2.0:作品线.py")[1].splitlines()) == 29)
查("feature/导出 分支已删除", "feature/导出" not in git(演示仓库, "branch", "--all")[1])

# ---------- D .gitignore ----------
组("D")
D被管 = git(演示仓库, "ls-files")[1].splitlines()
D忽略 = git(演示仓库, "status", "--ignored", "--short")[1].splitlines()
查(".gitignore 已被跟踪", ".gitignore" in D被管)
查("在管文件恰好 3 个", len(D被管) == 3)
查("在管文件不含 临时笔记.md", "临时笔记.md" not in D被管)
查("临时笔记.md 还在磁盘上", os.path.exists(os.path.join(演示仓库, "临时笔记.md")))
查("运行日志.txt 被忽略", git(演示仓库, "check-ignore", "运行日志.txt", 允许失败=True)[0] == 0)
查("__pycache__ 里的 pyc 被忽略", git(演示仓库, "check-ignore", "__pycache__/作品线.cpython-313.pyc", 允许失败=True)[0] == 0)
查(".venv 里的文件被忽略", git(演示仓库, "check-ignore", ".venv/假依赖.py", 允许失败=True)[0] == 0)
查("status --ignored 列出 4 个忽略项", len([x for x in D忽略 if x.startswith("!!")]) == 4)

# ---------- E Python 工具与变更日志 ----------
组("E")
E日志 = [x for x in git(工具仓库, "log", "--oneline")[1].splitlines() if x.strip()]
E表行 = [x for x in 变更日志.splitlines() if x.startswith("| `")]
查("git工具42 仓库存在", os.path.exists(os.path.join(工具仓库, ".git")))
查("git工具42 有 2 次提交", len(E日志) == 2)
查("变更日志42.md 存在且 579 字符", len(变更日志) == 579)
查("变更日志表格有 8 行提交", len(E表行) == 8)
查("变更日志表头含 指纹/日期/说明/作者", all(k in 变更日志 for k in ("指纹", "日期", "说明", "作者")))
查("变更日志写明 合并 1 次", "其中合并 1 次" in 变更日志)

# ---------- F 手算42.json ----------
组("F")
查("手算42.json 有 20 项", len(手算) == 20)
查("指纹位数 == 40", 手算["指纹位数"]["值"] == 40)
查("总新增行 == 66", 手算["总新增行"]["值"] == 66)
查("总删除行 == 10", 手算["总删除行"]["值"] == 10)
查("净增行 == 56", 手算["净增行"]["值"] == 56)
查("v1 行数 == 24 且 HEAD 行数 == 35", 手算["v1行数"]["值"] == 24 and 手算["HEAD行数"]["值"] == 35)
查("提交数 == 8 且 合并提交 == 1", 手算["提交数"]["值"] == 8 and 手算["合并提交"]["值"] == 1)
查("忽略占比 == 13.2", 手算["忽略占比"]["值"] == 13.2)
查("普通提交 == 6 且 反向提交 == 1", 手算["普通提交"]["值"] == 6 and 手算["反向提交"]["值"] == 1)

# ---------- G 报错42.json ----------
组("G")
G非零 = [x for x in 报错 if x["退出码"] != 0]
G零 = [x for x in 报错 if x["退出码"] == 0]
G表 = {x["编号"]: x for x in 报错}
查("报错42.json 有 12 条", len(报错) == 12)
查("退出码非 0 的有 9 条", len(G非零) == 9)
查("退出码 0 的静默坑有 3 条", len(G零) == 3)
查("坑 01 退出码 128", G表["坑 01"]["退出码"] == 128)
查("坑 02 退出码 128 且首行 Author identity unknown", G表["坑 02"]["退出码"] == 128 and "Author identity unknown" in G表["坑 02"]["首行"])
查("坑 08 退出码 1", G表["坑 08"]["退出码"] == 1)
查("静默坑是 06 / 07 / 12", sorted(x["编号"] for x in G零) == ["坑 06", "坑 07", "坑 12"])

# ---------- H 作业 ----------
组("H")
查("作业42 仓库存在", os.path.exists(os.path.join(作业仓库, ".git")))
查("作业结果 总提交 == 5", 作业["HW42F"]["总提交"] == 5)
查("作业结果 待办行数 == 4", 作业["HW42F"]["待办行数"] == 4)
查("作业结果 恢复后与 v2 一致", 作业["HW42C"]["恢复后与v2一致"] is True)
查("作业结果 合并后有第 4 条", 作业["HW42D"]["合并后有第4条"] is True)

# ---------- 汇总 ----------
总计 = 通过 = 0
for 名 in sorted(分组):
    条们 = 分组[名]
    好 = sum(1 for _, 条件 in 条们 if 条件)
    总计 += len(条们)
    通过 += 好
    print("%s 组：%d / %d" % (名, 好, len(条们)))
    for 说明, 条件 in 条们:
        if not 条件:
            print("  [FAIL] " + 说明)
print("\n自检结果：%d / %d 项通过" % (通过, 总计))
if 通过 != 总计:
    raise SystemExit(1)
