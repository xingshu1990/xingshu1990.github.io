# -*- coding: utf-8 -*-
"""第 46 课手算 10 段：把二分次数、工作区数、gitlink 模式、reflog 还原率算明白。"""
import json
import math
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ev(n):
    return json.load(open(os.path.join(C.本目录, n), encoding="utf-8"))


def 主线():
    B = ev("二分46.json")
    W = ev("多工作区46.json")
    S = ev("子模块46.json")
    R = ev("救援46.json")
    T = ev("协作清单46.json")

    n = B["提交总数"]
    理论 = math.ceil(math.log2(n))
    实步 = B["手工bisect"]["步数"]
    节省 = round((1 - 实步 / n) * 100, 1)

    wt_init = W["初始"]["工作区数"]
    wt_add = W["开热修"]["工作区数"]
    wt_rm = W["remove后"]["工作区数"]
    wt_prune = W["prune"]["工作区数"]
    共享对象库 = 1  # worktree 无论几个，只有 1 份 .git 对象库

    模式 = S["gitlink初始"].split()[0]
    模式十进制 = int(模式, 8)
    空壳前缀 = S["clone对比"]["空壳克隆"]["submodule_status"][:1]

    r_before = int(R["reset前"]["提交数"])
    r_after = int(R["reset"]["提交数"])
    r_lost = r_before - r_after
    还原成功 = 1 if R["救援A_分支加一键还原"]["还原成功"] else 0
    还原数 = r_lost if 还原成功 else 0  # HEAD@{1} 一键回到 reset 前，2 个被丢提交全找回
    还原率 = round(还原数 / r_lost * 100, 1)

    证据条目 = (len(B["提交历史"]) + len(B["手工bisect"]["步骤"]) + 2 +
               8 + 6 + 5 + 4)

    段 = [
        ("① 二分理论最多步数", "ceil(log2(%d)) = ceil(%.4f) = %d" % (n, math.log2(n), 理论), 理论),
        ("② 实际手工步数", "bisect 实测 %d 步（≤ 理论 %d）" % (实步, 理论), 实步),
        ("③ 二分节省比例", "(1 − %d÷%d)×100%% = %.1f%%" % (实步, n, 节省), 节省),
        ("④ worktree 工作区数", "初始 %d → add 后 %d → remove 后 %d → prune 后 %d" %
         (wt_init, wt_add, wt_rm, wt_prune), [wt_init, wt_add, wt_rm, wt_prune]),
        ("⑤ worktree 共享对象库", "2 个工作区共享 %d 份 .git 对象库（clone 则是 2 份）" % 共享对象库, 共享对象库),
        ("⑥ gitlink 模式", "索引 %s（八进制）= %d（十进制），表示「指向提交的书签」" % (模式, 模式十进制), 模式十进制),
        ("⑦ 空壳克隆状态前缀", "git submodule status 首字符 '%s'（- = 未初始化）" % 空壳前缀, 空壳前缀),
        ("⑧ reflog 丢失提交数", "%d − %d = %d（reset --hard HEAD~2）" % (r_before, r_after, r_lost), r_lost),
        ("⑨ reflog 还原率", "%d÷%d×100%% = %.1f%%（HEAD@{1} 一键还原全部被丢提交）" % (还原数, r_lost, 还原率), 还原率),
        ("⑩ 证据条目合计", "提交 %d + 二分步 %d + 其余站 %d = %d" %
         (len(B["提交历史"]), len(B["手工bisect"]["步骤"]), 2 + 8 + 6 + 5 + 4, 证据条目), 证据条目),
    ]
    out = {"段数": len(段), "手算": [{"名称": a, "算式": b, "结果": c} for a, b, c in 段]}
    C.保存证据("手算46.json", out)
    print("=== 手算 10 段 ===")
    for a, b, c in 段:
        print("%s：%s → %s" % (a, b, c))


if __name__ == "__main__":
    主线()
