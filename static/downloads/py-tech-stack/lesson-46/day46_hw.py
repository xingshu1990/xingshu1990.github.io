# -*- coding: utf-8 -*-
"""第 46 课今日作业：在 code/git作业46/ 独立跑一遍四件工具，产出 作业结果46.json + 作业日志46.md。"""
import json
import os
import subprocess
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HW = os.path.join(C.本目录, "git作业46")


def 主线():
    C.清空目录(HW)
    os.makedirs(HW)
    R = os.path.join(HW, "作业仓库")
    PUB = os.path.join(HW, "公共.git")
    C.git(HW, "init", "--bare", "-b", "main", "公共.git")
    临时 = os.path.join(HW, "_tmp_pub")
    C.git(HW, "clone", "-q", PUB, "_tmp_pub")
    C.配置身份(临时)
    C.写文件(临时, "util.py", "def 加(a, b):\n    return a + b\n")
    C.git(临时, "add", "."); C.git(临时, "commit", "-q", "-m", "feat: 公共工具", 时间=0)
    C.git(临时, "push", "-q", "-u", "origin", "main")
    C.清空目录(临时)

    # 作业仓库 8 次提交，第 5 次引入 bug
    C.git(HW, "init", "-b", "main", "作业仓库")
    C.配置身份(R)
    C.写文件(R, "算价.py", "def 价(原价):\n    return 原价 * 2\n")
    C.写文件(R, "t.py", "from 算价 import 价\nassert 价(10) == 20\nprint('OK')\n")
    C.git(R, "add", "."); C.git(R, "commit", "-q", "-m", "c1 init", 时间=1)
    指纹表 = []
    _, h = C.git(R, "rev-parse", "--short", "HEAD"); 指纹表.append(h.strip())
    for i in range(2, 9):
        if i == 5:
            C.写文件(R, "算价.py", "def 价(原价):\n    return 原价 + 2  # BUG\n")
        else:
            C.写文件(R, "note.txt", "第 %d 次\n" % i)
        C.git(R, "add", "."); C.git(R, "commit", "-q", "-m", "c%d" % i, 时间=i)
        _, h = C.git(R, "rev-parse", "--short", "HEAD"); 指纹表.append(h.strip())
    坏 = 指纹表[4]
    good, bad = 指纹表[0], 指纹表[-1]

    # 作业 1：bisect 定位
    C.git(R, "bisect", "start", bad, good)
    rc, bo = C.git(R, "bisect", "run", sys.executable, "t.py")
    定位行 = next((x for x in bo.splitlines() if "first 'bad' commit" in x), "")
    定位 = 定位行.split(" is the first ")[0].strip()
    C.git(R, "bisect", "reset")

    # 作业 2：worktree 修 bug
    _, 主前 = C.git(R, "rev-parse", "--short", "HEAD")
    热修 = os.path.join(HW, "wt_热修")
    C.git(R, "worktree", "add", 热修, "-b", "hw/hotfix", "main")
    C.写文件(热修, "算价.py", "def 价(原价):\n    return 原价 * 2\n")
    C.git(热修, "add", "."); C.git(热修, "commit", "-q", "-m", "fix: 还原乘法", 时间=10)
    _, 主后 = C.git(R, "rev-parse", "--short", "HEAD")
    C.git(R, "merge", "--no-ff", "hw/hotfix", "-m", "Merge hw/hotfix", 时间=11)
    C.git(R, "worktree", "remove", 热修)

    # 作业 3：submodule
    C.git(R, "submodule", "add", "../公共.git", "libs/util")
    C.git(R, "add", ".gitmodules", "libs/util")
    C.git(R, "commit", "-q", "-m", "feat: 引入子模块", 时间=12)
    _, gitlink = C.git(R, "ls-files", "--stage", "libs/util")

    # 作业 4：reflog 救援
    _, 丢前 = C.git(R, "rev-parse", "--short", "HEAD")
    C.git(R, "reset", "--hard", "HEAD~1")
    _, 丢后 = C.git(R, "rev-parse", "--short", "HEAD")
    _, rl = C.git(R, "reflog", "--date=iso")
    C.git(R, "reset", "--hard", "HEAD@{1}")
    _, 还原 = C.git(R, "rev-parse", "--short", "HEAD")

    # 作业 5：手算
    理论 = 3  # ceil(log2(8))
    节省 = round((1 - 3 / 8) * 100, 1)  # 62.5%

    结果 = {
        "提交数": len(指纹表), "注入坏提交": 坏, "good": good, "bad": bad,
        "作业1_bisect": {"定位": 定位, "正确": 定位.startswith(坏)},
        "作业2_worktree": {"主HEAD前": 主前, "主HEAD后": 主后, "主目录未变": 主前 == 主后},
        "作业3_submodule": {"gitlink": gitlink.strip(), "模式": gitlink.strip().split()[0]},
        "作业4_reflog": {"丢前": 丢前, "丢后": 丢后, "还原": 还原, "还原成功": 丢前 == 还原,
                         "reflog含reset": "reset: moving to HEAD~1" in rl},
        "作业5_手算": {"理论步数": 理论, "节省比例": 节省, "gitlink十进制": int("160000", 8)},
    }
    C.保存证据("作业结果46.json", 结果)
    日志 = [
        "# 第 46 课作业日志",
        "",
        "1. bisect：8 次提交，第 5 次把 `原价 * 2` 误写成 `原价 + 2`；`git bisect run python t.py` → 首个坏提交 `%s`（正确 %s）。" % (坏, 结果["作业1_bisect"]["正确"]),
        "2. worktree：`add -b hw/hotfix` 修好乘法，主目录 HEAD 前 `%s` 后 `%s`，未受影响 %s。" % (主前, 主后, 主前 == 主后),
        "3. submodule：`libs/util` 索引条目 `%s`，模式 160000 = 书签。" % gitlink.strip(),
        "4. reflog：`reset --hard HEAD~1` 丢 `%s` → `HEAD@{1}` 还原 `%s`，成功 %s。" % (丢前, 还原, 丢前 == 还原),
        "5. 手算：ceil(log2(8)) = 3 步；二分节省 (1−3÷8)×100%% = %.1f%%；160000(八) = 57344(十)。" % 节省,
        "6. 报错排查：`fatal: transport 'file' not allowed` → 放行 file 协议；`fatal: 'main' is already used by worktree` → 用 -b 新分支；裸 clone 子模块空目录 → `--recurse-submodules`。",
    ]
    txt = "\n".join(日志) + "\n"
    open(os.path.join(C.本目录, "作业日志46.md"), "w", encoding="utf-8").write(txt)
    print("=== 第 46 课作业结果 ===")
    print("1 bisect:", 定位, "| 正确:", 结果["作业1_bisect"]["正确"])
    print("2 worktree 主目录未变:", 主前 == 主后)
    print("3 submodule:", gitlink.strip())
    print("4 reflog 还原成功:", 丢前 == 还原)
    print("5 手算: 3 步 / %.1f%% / 57344" % 节省)
    print("作业日志46.md:", len(txt), "字符 /", len(txt.splitlines()), "行")


if __name__ == "__main__":
    主线()
