# -*- coding: utf-8 -*-
"""第 46 课 13 个坑：10 个报错 + 3 个静默坑（含本轮实跑真实踩到的报错）。"""
import json
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ev(n):
    return json.load(open(os.path.join(C.本目录, n), encoding="utf-8"))


def 主线():
    W = ev("多工作区46.json")
    S = ev("子模块46.json")
    R = ev("救援46.json")
    B = ev("二分46.json")

    坑 = [
        # ---- 10 个报错 ----
        {"编号": "01", "类型": "报错", "命令": "git submodule add ../公共库46.git libs/公共库",
         "现象": "fatal: transport 'file' not allowed", "退出码": 128,
         "原因": "Git 2.38+ 默认禁用 file:// 协议（含本地路径），子模块内部 clone 子进程不继承仓库级 config。",
         "修法": "注入环境变量 GIT_CONFIG_COUNT=1 / GIT_CONFIG_KEY_0=protocol.file.allow / GIT_CONFIG_VALUE_0=always（真实仓库走 https 无需此项）。"},
        {"编号": "02", "类型": "报错", "命令": "git -C 演示目录 clone ../主仓库46 克隆完整46",
         "现象": "fatal: repository '../主仓库46' does not exist", "退出码": 128,
         "原因": "git clone 的源路径相对调用进程的 cwd（code/），不是 -C 指定的目录。",
         "修法": "clone 源用绝对路径 主仓库46，或先 cd 到演示目录再 clone。"},
        {"编号": "03", "类型": "报错", "命令": "git clone --recurse-submodules 主仓库46",
         "现象": "fatal: upload-pack: not our ref <子模块新提交>", "退出码": 128,
         "原因": "在子模块里改了代码并提交，却没 push 回公共库46.git；主仓库 gitlink 指向了公共库里不存在的提交。",
         "修法": "子模块内 commit 后先 git push origin main，再回主仓库 git add libs/公共库 + commit。"},
        {"编号": "04", "类型": "报错", "命令": "git worktree add ../worktree46_重复 main",
         "现象": W["重复检出错误"]["fatal行"], "退出码": W["重复检出错误"]["退出码"],
         "原因": "一个分支同时只能被一个工作区检出（否则两处 HEAD 冲突）。",
         "修法": "用 git worktree add <路径> -b <新分支> main 新建分支再检出。"},
        {"编号": "05", "类型": "报错", "命令": "git submodule add ../公共库46.git libs/公共库（重复执行）",
         "现象": S["重复add错误"]["输出"].splitlines()[-1] if S["重复add错误"]["输出"] else "",
         "退出码": S["重复add错误"]["退出码"],
         "原因": "路径已在索引里登记为 gitlink，不能重复添加。",
         "修法": "改路径、或用 git submodule status 查看已登记的子模块。"},
        {"编号": "06", "类型": "报错", "命令": "git cherry-pick <c12> 到 reset 后的 c10",
         "现象": "CONFLICT (content): Merge conflict in README.md / error: could not apply", "退出码": 1,
         "原因": "c10 与 c12 都改了 README.md 相邻行，逐行补丁贴不上（本轮实跑踩到）。",
         "修法": "找第一个坏提交/还原丢提交时，直接用 reflog 的 HEAD@{1} 一键 reset --hard，比 cherry-pick 更干净。"},
        {"编号": "07", "类型": "报错", "命令": "git bisect good / bad 标反",
         "现象": "bisect 指向错误提交，甚至报 'bad' 与 'good' 矛盾", "退出码": 0,
         "原因": "good 必须是「确认没 bug」的最早提交，bad 是「确认有 bug」的提交；标反等于把二分方向搞反。",
         "修法": "先跑一次测试确认两端：good 退出码 0、bad 退出码非 0，再 git bisect start bad good。"},
        {"编号": "08", "类型": "报错", "命令": "git cat-file -t <被gc的提交>",
         "现象": "fatal: Not a valid object name <指纹>（reflog expire 后本机未实跑 gc，实测对象仍在：退出码 %s）" % R["reflog过期"]["expire后cat_file退出码"],
         "退出码": 128,
         "原因": "reflog expire --expire=now --all 清掉监控（实测 reflog 剩余 %d 行），再跑 gc --prune=now 才物理删不可达对象；本机安全护栏限制批量删文件故未实跑 gc。" % R["reflog过期"]["reflog剩余行数"],
         "修法": "别对还可能需要救援的仓库跑这两条；救援要趁 reflog 还在（默认 90 天）。"},
        {"编号": "09", "类型": "报错", "命令": "git bisect run <脚本>（脚本退出码 ≥128）",
         "现象": "bisect run 中止并报 untrusted exit code", "退出码": 128,
         "原因": "bisect run 约定：0=good、1..127=bad、128 及以上=运行出错（不算测试结果）。",
         "修法": "测试脚本保证返回 0 或 1，别让编译失败/缺文件返回 127/128。"},
        {"编号": "10", "类型": "报错", "命令": "git bisect 定位完忘记 git bisect reset",
         "现象": "HEAD 停在 detached HEAD，后续提交飘在半空", "退出码": 0,
         "原因": "bisect 期间 Git 不断 checkout 历史提交，定位结束不 reset 就不会回原分支。",
         "修法": "定位后立刻 git bisect reset（回到起点分支，如 %s）。" % B["手工bisect"]["reset后分支"]},
        # ---- 3 个静默坑 ----
        {"编号": "11", "类型": "静默", "命令": "git clone 主仓库46（不带 --recurse-submodules）",
         "现象": "libs/公共库 是空目录，主仓库 status 干净，没任何报错", "退出码": 0,
         "原因": "clone 默认不拉子模块内容，只建空目录并记 gitlink；git submodule status 首字符为 '-'。",
         "修法": "用 git clone --recurse-submodules，或事后 git submodule update --init --recursive。"},
        {"编号": "12", "类型": "静默", "命令": "git reset --hard HEAD~2 后 git status",
         "现象": "工作区「nothing to commit, working tree clean」，看不出刚丢了 2 个提交", "退出码": 0,
         "原因": "reset --hard 直接把 HEAD 与工作区一起回退，不会留下任何待办提示。",
         "修法": "靠 git reflog 看 HEAD 移动记录，或 reflog 首行「reset: moving to HEAD~2」自查。"},
        {"编号": "13", "类型": "静默", "命令": "git rm libs/公共库 后检查 .gitmodules",
         "现象": ".gitmodules 仍残留（%s），子模块里是 detached HEAD" % S["git_rm后"]["gitmodules残留"],
         "退出码": 0,
         "原因": "git rm 只删索引里的 gitlink 与目录，不会自动清理 .gitmodules 配置段；clone 出来的子模块默认 detached HEAD。",
         "修法": "手工删 .gitmodules 对应段并 commit；子模块内改代码前先 git checkout -b 新分支。"},
    ]
    out = {"总数": len(坑), "报错数": sum(1 for x in 坑 if x["类型"] == "报错"),
           "静默数": sum(1 for x in 坑 if x["类型"] == "静默"), "坑": 坑}
    C.保存证据("报错46.json", out)
    print("=== 13 个坑（10 报错 + 3 静默）===")
    for x in 坑:
        print("%s [%s] %s → %s（退出码 %s）" % (x["编号"], x["类型"], x["命令"], x["现象"][:60], x["退出码"]))


if __name__ == "__main__":
    主线()
