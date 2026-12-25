# -*- coding: utf-8 -*-
"""第 46 课第 5 站：把四件工具封装成 Python 类 + 协作日志。

四个类：
  二分定位器   —— git bisect start/bad/good/run/reset
  多工作区管理 —— git worktree add/list/remove/prune
  子模块封装   —— git submodule add/status/gitlink 指针
  Reflog救援   —— git reflog/对象是否还在/找回被丢提交
"""
import json
import os
import subprocess
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class 二分定位器:
    """把「找第一个坏提交」封装成一条命令。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 自动定位(self, good, bad, 测试脚本="测试.py"):
        C.git(self.仓库, "bisect", "start", bad, good)
        rc, out = C.git(self.仓库, "bisect", "run", sys.executable, 测试脚本)
        首坏行 = next((ln for ln in out.splitlines()
                     if "first 'bad' commit" in ln or "is the first bad commit" in ln), "")
        指纹 = 首坏行.split(" is the first ")[0].strip() if 首坏行 else ""
        _, 日志 = C.git(self.仓库, "bisect", "log")
        C.git(self.仓库, "bisect", "reset")
        return {"退出码": rc, "首个坏提交": 指纹, "步数": len([x for x in out.splitlines() if x.startswith("running ")]),
                "bisect_log末行": 日志.strip().splitlines()[-1] if 日志.strip() else ""}


class 多工作区管理:
    """把「同时开几个房间干活」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 列表(self):
        _, out = C.git(self.仓库, "worktree", "list")
        return [C.美化(x) for x in out.strip().splitlines()]

    def 开(self, 路径, 分支, 基点="main"):
        _, out = C.git(self.仓库, "worktree", "add", 路径, "-b", 分支, 基点)
        return C.美化(out.strip())

    def 关(self, 路径):
        _, out = C.git(self.仓库, "worktree", "remove", 路径)
        return C.美化(out.strip())

    def 修剪(self):
        _, out = C.git(self.仓库, "worktree", "prune")
        return out.strip()


class 子模块封装:
    """把「把别人的仓库当书签嵌进来」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 添加(self, 源, 路径):
        _, out = C.git(self.仓库, "submodule", "add", 源, 路径)
        return C.美化(out.strip())

    def 状态(self):
        _, out = C.git(self.仓库, "submodule", "status")
        return C.美化(out.strip())

    def 书签(self, 路径):
        """返回 (模式, 指纹, 路径)，正常应满足 模式 == '160000'。"""
        _, out = C.git(self.仓库, "ls-files", "--stage", 路径)
        parts = out.strip().split()
        return {"模式": parts[0], "指纹": parts[1], "路径": parts[3]} if len(parts) >= 4 else {"原始": out.strip()}


class Reflog救援:
    """把「保安监控录像」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 记录(self):
        _, out = C.git(self.仓库, "reflog", "--date=iso")
        return out.strip().splitlines()

    def 对象还在吗(self, 指纹):
        rc, out = C.git(self.仓库, "cat-file", "-t", 指纹, 允许失败=True)
        return rc == 0 and out.strip() == "commit"

    def 找回(self, 指纹, 分支名="救援/找回"):
        C.git(self.仓库, "branch", 分支名, 指纹)
        _, out = C.git(self.仓库, "rev-parse", "--short", 分支名)
        return {"分支": 分支名, "指向": out.strip()}


def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    提交表 = C.建12提交历史()
    R = C.主仓库
    坏提交 = next(x["指纹"] for x in 提交表 if x["是否坏"])
    good, bad = 提交表[0]["指纹"], 提交表[-1]["指纹"]

    二分 = 二分定位器(R).自动定位(good, bad)
    wt = 多工作区管理(R)
    wt0 = wt.列表()
    热修 = os.path.join(C.演示目录, "worktree46_工具")
    wt1_add = wt.开(热修, "hotfix/工具演示")
    wt1 = wt.列表()
    wt1_rm = wt.关(热修)
    wt2 = wt.列表()

    sm = 子模块封装(R)
    sm_add = sm.添加("../公共库46.git", "libs/公共库")
    sm_book = sm.书签("libs/公共库")
    sm_stat = sm.状态()

    # reflog：先 reset 丢掉 c12，再找回
    _, 之前 = C.git(R, "rev-parse", "--short", "HEAD")
    C.git(R, "reset", "--hard", "HEAD~1")
    rl = Reflog救援(R)
    对象在 = rl.对象还在吗(之前)
    记录 = rl.记录()
    找回 = rl.找回(之前, "救援/工具找回")

    清单 = {
        "二分定位器": {"good": good, "bad": bad, "注入坏提交": 坏提交, "结果": 二分,
                   "定位正确": 二分["首个坏提交"].startswith(坏提交)},
        "多工作区管理": {"初始": wt0, "add": wt1_add, "开后": wt1, "remove": wt1_rm, "关后": wt2},
        "子模块封装": {"add": sm_add, "书签": sm_book, "status": sm_stat},
        "Reflog救援": {"被丢HEAD": 之前, "对象还在": 对象在,
                      "reflog首行": 记录[0] if 记录 else "", "找回": 找回},
    }
    C.保存证据("协作清单46.json", 清单)

    日志 = [
        "# 第 46 课协作日志",
        "",
        "## 1. 二分定位器",
        "- 12 次提交里第 6 次把 `*` 误写成 `+`，`good=%s` / `bad=%s`。" % (good, bad),
        "- `git bisect run python 测试.py` → 首个坏提交 `%s`，共跑 %d 次测试，与注入一致 %s。" %
        (坏提交, 二分["步数"], 清单["二分定位器"]["定位正确"]),
        "",
        "## 2. 多工作区管理",
        "- `worktree list` 初始 %d 行 → `add -b hotfix/工具演示` 后 %d 行 → `remove` 后 %d 行。" %
        (len(wt0), len(wt1), len(wt2)),
        "- 两个工作目录共享同一份 `.git` 对象库，`git worktree add` 不改主目录 HEAD。",
        "",
        "## 3. 子模块封装",
        "- `git submodule add ../公共库46.git libs/公共库` → `.gitmodules` 记录路径与地址。",
        "- 主仓库索引里 `libs/公共库` 是 `%s` 模式（gitlink 书签），指纹 `%s`。" %
        (sm_book.get("模式", ""), sm_book.get("指纹", "")),
        "- `git submodule status` → `%s`。" % sm_stat,
        "",
        "## 4. Reflog 救援",
        "- `git reset --hard HEAD~1` 后 `git status` 干净，但 `reflog` 首行是「%s」。" % (记录[0] if 记录 else ""),
        "- `cat-file -t %s` = commit → 对象还在（%s）；`git branch 救援/工具找回 %s` → 指向 `%s`。" %
        (之前, 对象在, 之前, 找回["指向"]),
        "",
        "## 一句话总结",
        "- bisect 用二分找「哪一步坏了」，worktree 让你「同时待几个房间」，submodule 是「贴书签不复印」，reflog 是「删错后的监控录像」。",
    ]
    log_text = "\n".join(日志) + "\n"
    log_path = os.path.join(C.本目录, "协作日志46.md")
    open(log_path, "w", encoding="utf-8").write(log_text)

    print("=== 第 5 站：Python 四封装 + 协作日志 ===")
    print("二分:", 二分["首个坏提交"], "| 定位正确:", 清单["二分定位器"]["定位正确"], "| 步数:", 二分["步数"])
    print("worktree:", len(wt0), "→", len(wt1), "→", len(wt2), "行")
    print("submodule 书签:", sm_book, "| status:", sm_stat)
    print("reflog 被丢:", 之前, "| 对象还在:", 对象在, "| 找回:", 找回)
    print("协作日志46.md:", len(log_text), "字符 /", len(log_text.splitlines()), "行")


if __name__ == "__main__":
    主线()
