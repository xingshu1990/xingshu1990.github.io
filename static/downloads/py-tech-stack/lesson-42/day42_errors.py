# -*- coding: utf-8 -*-
"""第 42 课 站 10：12 个坑——把 Git 最常见的报错现场复现一遍。

运行：cd code && python day42_errors.py
产出：code/git报错42/（专门用来出错的仓库）、code/报错42.json
"""
import json
import os

from day42_common import (git, 写文件, 读文件, 重建仓库, 本目录, 标题)

报错仓库 = os.path.join(本目录, "git报错42")
空目录 = os.path.join(本目录, "git报错42_空目录")
记录列表 = []


def 试(编号, 说明, 仓库, *参数, 额外环境=None, 最多行=6, 保留末尾=False):
    """执行一条「预期会出错」的 git 命令，打印退出码与输出（过长只留头/尾）。"""
    code, out = git(仓库, *参数, 允许失败=True, 额外环境=额外环境)
    print("\n[%s] %s" % (编号, 说明))
    print("  $ git " + " ".join(参数))
    print("  退出码：%d" % code)
    if out:
        行们 = out.splitlines()
        if len(行们) > 最多行:
            if 保留末尾:
                行们 = 行们[:3] + ["……"] + 行们[-2:]
            else:
                行们 = 行们[:最多行] + ["……"]
        for 行 in 行们:
            print("    " + 行)
    else:
        print("    （无输出）")
    记录列表.append({"编号": 编号, "说明": 说明, "退出码": code,
                     "首行": out.splitlines()[0] if out else "（无输出）"})
    return code, out


# ---------- 准备一个干净的小仓库 ----------
重建仓库(报错仓库)
git(报错仓库, "init", "-b", "main")
git(报错仓库, "config", "user.name", "学员")
git(报错仓库, "config", "user.email", "student@example.local")
git(报错仓库, "config", "core.autocrlf", "false")
git(报错仓库, "config", "core.quotepath", "false")
原版 = "第一行：原版\n第二行：不变\n"
写文件(报错仓库, "说明.txt", 原版)
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "初始版本", 时间=1)
if os.path.exists(空目录):
    import shutil
    shutil.rmtree(空目录)
os.makedirs(空目录)

标题("准备完毕：报错仓库有 1 次提交，说明.txt 两行；另备一个空目录")

# ---------- 坑 01 ----------
试("坑 01", "在不是仓库的目录里运行 git status", 空目录, "status", 最多行=2)

# ---------- 坑 02 ----------
无身份仓库 = os.path.join(本目录, "git报错42_无身份")
重建仓库(无身份仓库)
git(无身份仓库, "init", "-b", "main")
写文件(无身份仓库, "a.txt", "没有配置身份的仓库\n")
git(无身份仓库, "add", "a.txt")
试("坑 02", "没配过 user.name / user.email 就提交（另建一个没写本地身份的仓库，并屏蔽全局配置）",
  无身份仓库, "commit", "-m", "第一次提交", 额外环境={
      "GIT_CONFIG_GLOBAL": "NUL", "GIT_CONFIG_SYSTEM": "NUL",
      "HOME": 空目录, "USERPROFILE": 空目录}, 最多行=3, 保留末尾=True)

# ---------- 坑 03 ----------
试("坑 03", "什么都没暂存就 commit（退出码 1，但看起来像普通提示）", 报错仓库,
  "commit", "-m", "空提交", 最多行=4)

# ---------- 坑 04 ----------
试("坑 04", "git add 文件名拼错", 报错仓库, "add", "拼错的文件.py", 最多行=2)

# ---------- 坑 05 ----------
试("坑 05", "git restore 一个不存在的文件", 报错仓库, "restore", "不存在的文件.txt", 最多行=2)

# ---------- 坑 06：已暂存的改动，git diff 看不到 ----------
标题("[坑 06] 已经 git add 的改动，git diff 是空的（静默）")
写文件(报错仓库, "说明.txt", "第一行：改过了\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
code, out = git(报错仓库, "diff")
print("  $ git diff → 退出码 %d，输出长度 %d（空！）" % (code, len(out)))
code, out = git(报错仓库, "diff", "--staged")
print("  $ git diff --staged → 退出码 %d，看到 %d 行差异：" % (code, len(out.splitlines())))
for 行 in out.splitlines():
    if 行.startswith(("-", "+")) and not 行.startswith(("---", "+++")):
        print("    " + 行)
print("  结论：diff 默认看「工作区 vs 暂存区」；已 add 的要加 --staged")
git(报错仓库, "restore", "--staged", "说明.txt")
git(报错仓库, "restore", "说明.txt")
记录列表.append({"编号": "坑 06", "说明": "已暂存的改动 git diff 为空",
                 "退出码": 0, "首行": "git diff 空，git diff --staged 才显示"})

# ---------- 坑 07：reset --hard 吞掉未提交改动 ----------
标题("[坑 07] git reset --hard 吞掉未提交的改动（退出码 0，不警告）")
写文件(报错仓库, "说明.txt", "第一行：这段改动没提交\n第二行：不变\n")
code, out = git(报错仓库, "reset", "--hard", "HEAD")
print("  $ git reset --hard HEAD → 退出码 %d：%s" % (code, out))
print("  说明.txt 现在的内容：%r" % 读文件(报错仓库, "说明.txt"))
print("  结论：--hard 同时重置暂存区和工作区，没提交的改动直接消失，救不回来")
记录列表.append({"编号": "坑 07", "说明": "reset --hard 丢未提交改动",
                 "退出码": 0, "首行": out.splitlines()[0] if out else ""})

# ---------- 坑 08：合并冲突 ----------
标题("[坑 08] 两条分支改同一行 → 合并冲突（退出码 1）")
git(报错仓库, "switch", "-c", "分支B")
写文件(报错仓库, "说明.txt", "第一行：分支B 的改法\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "分支B：改第一行", 时间=2)
git(报错仓库, "switch", "main")
写文件(报错仓库, "说明.txt", "第一行：main 的改法\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "main：改第一行", 时间=3)
code, out = 试("坑 08", "git merge 分支B（两边都改了第一行）", 报错仓库,
              "merge", "分支B", "-m", "合并分支B", 最多行=4)
print("  $ git status --short：")
print("    " + git(报错仓库, "status", "--short")[1].replace("\n", "\n    "))
print("  说明.txt 里的冲突标记：")
for 行 in 读文件(报错仓库, "说明.txt").splitlines():
    print("    " + 行)
code, out = git(报错仓库, "merge", "--abort")
print("  $ git merge --abort → 退出码 %d，%s" % (code, out or "回到合并前的干净状态"))
print("  说明.txt 恢复为：%r" % 读文件(报错仓库, "说明.txt"))

# ---------- 坑 09 ----------
试("坑 09", "没配远程仓库就 git push", 报错仓库, "push", 最多行=3)

# ---------- 坑 10 ----------
试("坑 10", "忘写 -m（脚本里没有编辑器，GIT_EDITOR=true）", 报错仓库,
  "commit", "--allow-empty", 额外环境={"GIT_EDITOR": "true"}, 最多行=2)

# ---------- 坑 11 ----------
试("坑 11", "切换到不存在的分支", 报错仓库, "switch", "不存在的分支", 最多行=2)

# ---------- 坑 12：带脏工作区切分支，改动会跟过去 ----------
标题("[坑 12] 没提交就切分支：改动会跟着你走（退出码 0，静默）")
写文件(报错仓库, "说明.txt", "第一行：还没提交的改动\n第二行：不变\n")
code, out = git(报错仓库, "switch", "-c", "临时分支")
print("  $ git switch -c 临时分支 → 退出码 %d：%s" % (code, out))
print("  $ git status --short：")
print("    " + git(报错仓库, "status", "--short")[1].replace("\n", "\n    "))
print("  结论：Git 允许带着未提交改动切分支，改动被带到临时分支，很容易在错误的分支上提交")
git(报错仓库, "switch", "main")
git(报错仓库, "restore", "说明.txt")
git(报错仓库, "branch", "-d", "临时分支")
记录列表.append({"编号": "坑 12", "说明": "带脏工作区切分支改动跟过去",
                 "退出码": 0, "首行": "Switched to a new branch '临时分支'"})

# ---------- 汇总 ----------
非零 = [x for x in 记录列表 if x["退出码"] != 0]
零 = [x for x in 记录列表 if x["退出码"] == 0]
print("\n" + "=" * 60)
print("12 个坑汇总：退出码非 0 的 %d 个 ｜ 退出码 0 的「静默坑」%d 个" % (len(非零), len(零)))
print("静默坑：" + "、".join(x["编号"] for x in 零))
json.dump(记录列表, open(os.path.join(本目录, "报错42.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("已写入 code/报错42.json（%d 条）" % len(记录列表))
