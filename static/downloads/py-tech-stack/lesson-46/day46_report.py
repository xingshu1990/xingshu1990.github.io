# -*- coding: utf-8 -*-
"""第 46 课执行报告：读全部证据 JSON 生成 报告46.md。"""
import json
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ev(n):
    return json.load(open(os.path.join(C.本目录, n), encoding="utf-8"))


def 主线():
    B = ev("二分46.json"); W = ev("多工作区46.json"); S = ev("子模块46.json")
    R = ev("救援46.json"); T = ev("协作清单46.json"); H = ev("手算46.json")
    E = ev("报错46.json"); K = ev("自检46.json"); HW = ev("作业复核46.json")
    M = ev("最小闭环46.json")
    bad = B["注入坏提交"]

    lines = [
        "# 第 46 课执行报告：Git 协作进阶③——bisect / worktree / submodule / reflog",
        "",
        "## 一、最小可验证闭环",
        "- 注入坏提交 `%s`（第 6 次把 `*` 误写成 `+`），bisect 定位一致 `%s`。" % (bad, M["闭环"]["① bisect定位"].startswith(bad)),
        "- 6 步：%s" % "；".join("%s=%s" % (k, v) for k, v in M["闭环"].items()),
        "",
        "## 二、四站实测",
        "1. **bisect**：12 次提交，手工 %d 步 / 理论最多 %d 步，自动定位 `%s`。" %
        (B["手工bisect"]["步数"], B["理论最多步数"], B["自动bisect"]["首坏指纹"][:7]),
        "2. **worktree**：`list` 1→%d→%d→%d 行；热修 `.git` 是指向主仓库 `worktrees/` 的文件；主目录 HEAD 不变 %s；重复检出 main 退出码 %d。" %
        (W["开热修"]["工作区数"], W["remove后"]["工作区数"], W["prune"]["工作区数"],
         W["热修提交"]["主目录HEAD不变"], W["重复检出错误"]["退出码"]),
        "3. **submodule**：`.gitmodules` 记路径与 url，索引 `%s`；子模块内改后主仓库 `M libs/公共库` + `git diff --submodule` 显示书签移动；完整克隆有子模块、空壳克隆空目录（前缀 `-`）；`git rm` 后 `.gitmodules` 残留。" %
        S["gitlink初始"].split()[0],
        "4. **reflog**：`reset --hard HEAD~2` 12→10 提交且 status 干净，对象仍在（commit）；`fsck` 报 unreachable；`HEAD@{1}` 一键还原成功 %s；`reflog expire` 后剩余 %d 行。" %
        (R["救援A_分支加一键还原"]["还原成功"], R["reflog过期"]["reflog剩余行数"]),
        "",
        "## 三、Python 封装与手算",
        "- 四封装类（二分定位器 / 多工作区管理 / 子模块封装 / Reflog救援）与 `协作日志46.md` 全部实跑。",
        "- 手算 10 段：%s" % "；".join("%s=%s" % (x["名称"], x["结果"]) for x in H["手算"]),
        "",
        "## 四、坑与自检",
        "- %d 个坑（%d 报错 + %d 静默，含本轮真实踩到的 transport 'file' not allowed / clone 相对路径 / 子模块忘 push / cherry-pick 冲突）。" %
        (E["总数"], E["报错数"], E["静默数"]),
        "- 自检 %d / %d 项通过；作业复核 %d / %d 项通过。" % (K["通过"], K["总数"], HW["通过"], HW["总数"]),
        "",
        "## 五、一句话总结",
        "- bisect 用二分找「哪一步坏了」，worktree 让你「同时待几个房间」，submodule 是「贴书签不复印」，reflog 是「删错后的监控录像」——但监控会过期（默认 90 天），过期后 `git gc --prune=now` 就真找不回。",
    ]
    txt = "\n".join(lines) + "\n"
    p = os.path.join(C.本目录, "报告46.md")
    open(p, "w", encoding="utf-8").write(txt)
    print("报告46.md：%d 字符 / %d 行" % (len(txt), len(txt.splitlines())))


if __name__ == "__main__":
    主线()
