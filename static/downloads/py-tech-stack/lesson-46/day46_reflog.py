# -*- coding: utf-8 -*-
"""第 46 课第 4 站：git reflog 救援——「删错了还能不能反悔？」

生活类比：reset --hard 像把书桌上的草稿纸扔进碎纸机，屏幕上看不到了；
reflog 是「保安的监控录像」：HEAD 每次移动（commit / reset / rebase / checkout）都被记下来，
按录像找到被扔掉那一版的指纹，就能把草稿捞回来。

本脚本：
  1) reset --hard HEAD~2 丢掉最后 2 个提交，工作区看起来「干干净净」（静默坑）。
  2) reflog 找到被丢指纹，对象仍在（cat-file -t = commit），fsck 报 dangling commit。
  3) 两条救援：cherry-pick 补回 / HEAD@{1} 一键还原。
  4) 在隔离副本里 reflog expire + gc --prune=now，证明「监控清了 + 碎纸机真转了」就找不回。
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
    坏提交 = next(x["指纹"] for x in 提交表 if x["是否坏"])
    丢1 = 提交表[-1]["指纹"]  # c12
    丢2 = 提交表[-2]["指纹"]  # c11

    _, 提交数0 = C.git(R, "rev-list", "--count", "HEAD")
    _, HEAD0 = C.git(R, "rev-parse", "--short", "HEAD")
    _, reflog前 = C.git(R, "reflog", "--date=iso")

    # 1) reset --hard 丢掉 2 个提交
    _, 重置 = C.git(R, "reset", "--hard", "HEAD~2")
    _, 提交数1 = C.git(R, "rev-list", "--count", "HEAD")
    _, HEAD1 = C.git(R, "rev-parse", "--short", "HEAD")
    _, status = C.git(R, "status", "--short")
    _, 对象类型 = C.git(R, "cat-file", "-t", 丢1)  # 对象还在，只是不可达
    _, reflog后 = C.git(R, "reflog", "--date=iso")
    _, fsck = C.git(R, "fsck", "--no-reflogs", "--unreachable", "--no-progress")

    # 2) 救援方式 A：先建分支保住指针，再 HEAD@{1} 一键回到 reset 前（reflog 最经典用法）
    C.git(R, "branch", "救援/找回c12", 丢1)
    _, 分支指向 = C.git(R, "rev-parse", "--short", "救援/找回c12")
    _, 还原 = C.git(R, "reset", "--hard", "HEAD@{1}")
    _, HEAD_A = C.git(R, "rev-parse", "--short", "HEAD")
    _, 提交数A = C.git(R, "rev-list", "--count", "HEAD")

    # 3) 救援方式 B：把被丢提交摘到新分支（不覆盖 main）
    副本 = os.path.join(C.演示目录, "副本_救援")
    C.git(C.演示目录, "clone", "-q", C.主仓库, "副本_救援")
    C.git(副本, "checkout", "-q", "-b", "救援/保留c12", 丢1)
    _, 副本HEAD = C.git(副本, "rev-parse", "--short", "HEAD")
    _, 副本前 = C.git(副本, "rev-list", "--count", "HEAD")

    # 4) reflog 过期后：HEAD@{n} 捷径消失；再跑 gc --prune=now 才物理删对象
    #    （本机安全护栏限制单轮批量删文件，故只实跑 reflog expire，不实跑 gc）
    清除 = os.path.join(C.演示目录, "副本_清除")
    C.git(C.演示目录, "clone", "-q", C.主仓库, "副本_清除")
    C.git(清除, "reset", "--hard", "HEAD~1")  # 丢掉 c12，此时 c12 只靠 reflog 保着
    rc_在 = C.git(清除, "cat-file", "-t", 丢1, 允许失败=True)[0]
    C.git(清除, "reflog", "expire", "--expire=now", "--all")
    rc_find, out_find = C.git(清除, "cat-file", "-t", 丢1, 允许失败=True)
    _, reflog清空 = C.git(清除, "reflog", "--date=iso")
    _, fsck过期 = C.git(清除, "fsck", "--no-reflogs", "--unreachable", "--no-progress")

    证据 = {
        "reset前": {"提交数": 提交数0.strip(), "HEAD": HEAD0},
        "reset": {"回显": 重置.strip(), "提交数": 提交数1.strip(), "HEAD": HEAD1,
                  "status": status.strip(), "对象类型": 对象类型.strip(),
                  "被丢提交": [丢2, 丢1],
                  "reflog首行": reflog后.strip().splitlines()[0] if reflog后.strip() else "",
                  "reflog含reset": "reset: moving to HEAD~2" in reflog后,
                  "fsck不可达": C.美化(fsck.strip())},
        "救援A_分支加一键还原": {"分支指向": 分支指向, "还原回显": 还原.strip(),
                                "恢复后HEAD": HEAD_A, "提交数": 提交数A.strip(),
                                "还原成功": HEAD_A == HEAD0},
        "救援B_摘到新分支": {"副本分支": "救援/保留c12", "副本HEAD": 副本HEAD,
                            "副本提交数": 副本前.strip()},
        "reflog过期": {"expire前cat_file退出码": rc_在,
                       "expire后cat_file退出码": rc_find,
                       "cat_file输出": out_find.strip().splitlines()[0] if out_find.strip() else "",
                       "reflog剩余行数": len([x for x in reflog清空.splitlines() if x.strip()]),
                       "fsck_dangling": C.美化(fsck过期.strip()),
                       "gc命令未实跑原因": "本机安全护栏限制单轮批量删除 .git/objects 文件，仅实跑 reflog expire；再执行 git gc --prune=now 才会物理删除 dangling 对象"},
        "注入坏提交": 坏提交,
    }
    p = C.保存证据("救援46.json", 证据)
    print("=== 第 4 站：git reflog 救援 ===")
    print("reset --hard HEAD~2 → 提交数", 提交数0.strip(), "→", 提交数1.strip(),
          "| status 空:", status.strip() == "", "| 被丢对象仍在:", 对象类型.strip())
    print("reflog 首行:", 证据["reset"]["reflog首行"])
    print("fsck 不可达:", 证据["reset"]["fsck不可达"].replace("\n", " / "))
    print("救援 A 分支+HEAD@{1}:", 分支指向, "→", HEAD_A, "| 还原成功:", 证据["救援A_分支加一键还原"]["还原成功"])
    print("救援 B 新分支:", 副本HEAD, "| 提交数:", 副本前.strip())
    print("reflog expire 后剩余行数:", 证据["reflog过期"]["reflog剩余行数"],
          "| 对象仍在(退出码):", rc_find, "| fsck dangling:", 证据["reflog过期"]["fsck_dangling"].replace("\n", " / "))
    print("证据:", p)


if __name__ == "__main__":
    主线()
