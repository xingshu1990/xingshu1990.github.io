# -*- coding: utf-8 -*-
"""第 46 课第 2 站：git worktree 多工作区——「同一个仓库，同时开两个房间干活」

生活类比：一本账本（.git）放客厅，想在卧室和书房同时改，不用复印两本账本；
worktree 给你两个「房间」（各自的工作目录），共享同一本账本（同一个 .git 对象库）。
对比：git clone 会复制整本账本，branch + checkout 一次只能待一个房间，stash 得来回收拾桌子。

本脚本：
  1) 用 worktree add 开热修目录，改 bug 提交；主目录完全不受影响。
  2) 展示 .git 是文件（gitdir 指回主仓库 .git/worktrees/...）与 worktree list 三列。
  3) 错误演示：同一分支不能在两个 worktree 同时检出（128）。
  4) 主目录 merge 热修分支；worktree remove 清理；手工删目录后 worktree prune 清残留。
"""
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    提交表 = C.建12提交历史()
    R = C.主仓库
    热修 = os.path.join(C.演示目录, "worktree46_热修")
    重复 = os.path.join(C.演示目录, "worktree46_重复")

    _, 列表0 = C.git(R, "worktree", "list")
    _, 主HEAD = C.git(R, "rev-parse", "--short", "HEAD")
    _, 主提交数 = C.git(R, "rev-list", "--count", "HEAD")

    # 1) 开一个热修工作区并新建分支
    _, 加 = C.git(R, "worktree", "add", 热修, "-b", "hotfix/折扣错", "main")
    _, 列表1 = C.git(R, "worktree", "list")
    _, 热修分支 = C.git(热修, "rev-parse", "--abbrev-ref", "HEAD")

    # .git 形态对比：主目录 .git 是目录，worktree .git 是指向 gitdir 的文件
    主git是目录 = os.path.isdir(os.path.join(R, ".git"))
    热修git是文件 = os.path.isfile(os.path.join(热修, ".git"))
    热修git内容 = open(os.path.join(热修, ".git"), encoding="utf-8").read().strip()

    # 2) 在热修目录修 bug，跑测试；主目录丝毫不动
    C.写文件(热修, "价格.py",
             "# -*- coding: utf-8 -*-\n"
             "def 折后价(原价, 折扣):\n"
             "    return 原价 * 折扣  # FIX：乘号改回\n")
    C.git(热修, "add", ".")
    C.git(热修, "commit", "-q", "-m", "fix: 折扣乘法还原", 时间=26)
    _, 热修提交 = C.git(热修, "rev-parse", "--short", "HEAD")
    import subprocess
    tr = subprocess.run([sys.executable, "测试.py"], cwd=热修,
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    热修测试 = (tr.stdout + tr.stderr).strip()
    _, 主HEAD2 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 主status = C.git(R, "status", "--short")
    _, 共享对象数 = C.git(R, "rev-list", "--all", "--count")  # 两个 worktree 共享同一对象库

    # 3) 错误：同一分支 main 已在主工作区检出，不能再检出
    rc_err, err_out = C.git(R, "worktree", "add", 重复, "main", 允许失败=True)

    # 4) 主目录合并热修分支
    _, 合并 = C.git(R, "merge", "--no-ff", "hotfix/折扣错",
                    "-m", "Merge hotfix/折扣错: 修复折扣乘法", 时间=28)
    _, 合并提交 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 两父 = C.git(R, "rev-list", "--parents", "-1", "HEAD")
    tm = subprocess.run([sys.executable, "测试.py"], cwd=R,
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    主目录测试 = (tm.stdout + tm.stderr).strip()

    # 5) worktree remove 清理
    _, 移除 = C.git(R, "worktree", "remove", 热修)
    _, 列表2 = C.git(R, "worktree", "list")

    # 6) 手工删目录 → list 仍显示残留 → prune 清掉
    C.git(R, "worktree", "add", 热修, "-b", "tmp/残留演示", "main")
    C.清空目录(热修)
    _, 列表残留 = C.git(R, "worktree", "list")
    _, 修剪 = C.git(R, "worktree", "prune")
    _, 列表3 = C.git(R, "worktree", "list")

    证据 = {
        "初始": {"列表": 列表0.strip(), "HEAD": 主HEAD, "提交数": 主提交数.strip(),
                 "工作区数": len(列表0.strip().splitlines())},
        "开热修": {"add回显": 加.strip(), "列表": 列表1.strip(), "热修分支": 热修分支.strip(),
                   "工作区数": len(列表1.strip().splitlines())},
        "git形态": {"主目录.git是目录": 主git是目录, "热修.git是文件": 热修git是文件,
                    "热修git内容": 热修git内容},
        "热修提交": {"指纹": 热修提交, "测试": 热修测试,
                     "主目录HEAD不变": 主HEAD == 主HEAD2, "主目录status": 主status.strip(),
                     "共享对象总数": 共享对象数.strip()},
        "重复检出错误": {
            "退出码": rc_err,
            "输出": C.美化(err_out.strip()),
            "fatal行": next((ln for ln in err_out.splitlines() if "fatal:" in ln), ""),
        },
        "合并": {"回显": 合并.strip(), "合并提交": 合并提交, "parents行": 两父.strip(),
                 "主目录测试": 主目录测试},
        "remove后": {"回显": 移除.strip(), "列表": 列表2.strip(),
                     "工作区数": len(列表2.strip().splitlines())},
        "prune": {"手工删后列表": 列表残留.strip(), "prune回显": 修剪.strip(),
                  "prune后列表": 列表3.strip(), "工作区数": len(列表3.strip().splitlines())},
        "注入坏提交": next(x["指纹"] for x in 提交表 if x["是否坏"]),
    }
    p = C.保存证据("多工作区46.json", 证据)
    print("=== 第 2 站：git worktree 多工作区 ===")
    print("worktree list 初始 1 行 → add 后", 证据["开热修"]["工作区数"], "行 → remove 后", 证据["remove后"]["工作区数"], "行 → prune 后", 证据["prune"]["工作区数"], "行")
    print("热修 .git 是文件:", 热修git是文件, "| 内容:", 热修git内容)
    print("热修提交:", 热修提交, "| 测试:", 热修测试, "| 主目录 HEAD 不变:", 证据["热修提交"]["主目录HEAD不变"])
    print("重复检出 main 退出码:", rc_err, "|", 证据["重复检出错误"]["输出"])
    print("合并提交:", 合并提交, "|", 两父.strip(), "| 主目录测试:", 主目录测试)
    print("证据:", p)


if __name__ == "__main__":
    主线()
