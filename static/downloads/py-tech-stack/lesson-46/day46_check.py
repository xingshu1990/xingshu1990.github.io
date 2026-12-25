# -*- coding: utf-8 -*-
"""第 46 课自检：读全部证据 JSON 逐项断言，输出「自检结果：N / N 项通过」。"""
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
    E = ev("报错46.json")

    G = {}
    def ck(group, name, cond):
        G.setdefault(group, []).append((name, bool(cond)))

    b = B["手工bisect"]; auto = B["自动bisect"]; bad = B["注入坏提交"]
    # A 二分 10
    ck("A 二分定位", "提交总数12", B["提交总数"] == 12)
    ck("A 二分定位", "good在坏之前", B["提交历史"][0]["指纹"] == B["good"])
    ck("A 二分定位", "bad是最新", B["提交历史"][-1]["指纹"] == B["bad"])
    ck("A 二分定位", "第6次注入bug", B["提交历史"][5]["是否坏"] and B["提交历史"][5]["指纹"] == bad)
    ck("A 二分定位", "手工步数≤4", b["步数"] <= 4)
    ck("A 二分定位", "手工定位等于注入", bad in b["bisect_log"] and b["bisect_log"].count("first 'bad' commit") == 1)
    ck("A 二分定位", "每步退出码0或1", all(s["测试退出码"] in (0, 1) for s in b["步骤"]))
    ck("A 二分定位", "首步标bad", b["步骤"][0]["标记"] == "bad")
    ck("A 二分定位", "自动定位等于注入", auto["首坏指纹"].startswith(bad))
    ck("A 二分定位", "bisect reset回main", b["reset后分支"] == "main")

    # B worktree 10
    ck("B 多工作区", "初始1行", W["初始"]["工作区数"] == 1)
    ck("B 多工作区", "add后2行", W["开热修"]["工作区数"] == 2)
    ck("B 多工作区", "remove后1行", W["remove后"]["工作区数"] == 1)
    ck("B 多工作区", "prune后1行", W["prune"]["工作区数"] == 1)
    ck("B 多工作区", "主目录.git是目录", W["git形态"]["主目录.git是目录"])
    ck("B 多工作区", "热修.git是文件", W["git形态"]["热修.git是文件"])
    ck("B 多工作区", "gitdir指回主仓库", "worktrees" in W["git形态"]["热修git内容"])
    ck("B 多工作区", "热修提交后主HEAD不变", W["热修提交"]["主目录HEAD不变"])
    ck("B 多工作区", "热修测试通过", "测试通过" in W["热修提交"]["测试"])
    ck("B 多工作区", "重复检出自128", W["重复检出错误"]["退出码"] == 128 and "'main' is already used" in W["重复检出错误"]["fatal行"])

    # C submodule 12
    ck("C 子模块", "gitlink模式160000", S["gitlink初始"].startswith("160000"))
    ck("C 子模块", "gitmodules含路径", "path = libs/公共库" in S["gitmodules"])
    ck("C 子模块", "gitmodules含url", "url = ../公共库46.git" in S["gitmodules"])
    ck("C 子模块", "子模块初始等于公共库首", S["gitlink初始"].split()[1].startswith(S["公共库首指纹"]))
    ck("C 子模块", "子模块内改后主status是M", S["子模块内改后"]["主仓库status"] == "M libs/公共库")
    ck("C 子模块", "diff显示书签移动", "Submodule libs/公共库" in S["子模块内改后"]["主仓库diff"])
    ck("C 子模块", "gitlink更新到新指纹", S["子模块内改后"]["gitlink更新后"].split()[1] != S["gitlink初始"].split()[1])
    ck("C 子模块", "完整克隆有子模块文件", len(S["clone对比"]["完整克隆"]["子模块文件"]) >= 2)
    ck("C 子模块", "完整克隆子模块detached", S["clone对比"]["完整克隆"]["子模块分支"] == "HEAD")
    ck("C 子模块", "空壳克隆子模块为空", S["clone对比"]["空壳克隆"]["子模块文件"] == [])
    ck("C 子模块", "重复add退出码128", S["重复add错误"]["退出码"] == 128)
    ck("C 子模块", "git_rm后gitmodules残留", S["git_rm后"]["gitmodules残留"] is True)

    # D reflog 10
    ck("D reflog救援", "reset前12提交", R["reset前"]["提交数"] == "12")
    ck("D reflog救援", "reset后10提交", R["reset"]["提交数"] == "10")
    ck("D reflog救援", "reset后status干净", R["reset"]["status"] == "")
    ck("D reflog救援", "被丢对象类型commit", R["reset"]["对象类型"] == "commit")
    ck("D reflog救援", "reflog含reset记录", R["reset"]["reflog含reset"])
    ck("D reflog救援", "fsck报不可达", "unreachable commit" in R["reset"]["fsck不可达"])
    ck("D reflog救援", "救援A一键还原成功", R["救援A_分支加一键还原"]["还原成功"])
    ck("D reflog救援", "救援A分支指向丢失提交", R["救援A_分支加一键还原"]["分支指向"] == R["reset"]["被丢提交"][1])
    ck("D reflog救援", "救援B新分支指向丢失提交", R["救援B_摘到新分支"]["副本HEAD"] == R["reset"]["被丢提交"][1])
    ck("D reflog救援", "reflog expire后0行", R["reflog过期"]["reflog剩余行数"] == 0)

    # E 四封装与日志 8
    ck("E Python封装", "二分定位器正确", T["二分定位器"]["定位正确"])
    ck("E Python封装", "二分定位器步数3", T["二分定位器"]["结果"]["步数"] == 3)
    ck("E Python封装", "worktree管理1→2→1", len(T["多工作区管理"]["初始"]) == 1 and len(T["多工作区管理"]["开后"]) == 2 and len(T["多工作区管理"]["关后"]) == 1)
    ck("E Python封装", "子模块封装书签160000", T["子模块封装"]["书签"]["模式"] == "160000")
    ck("E Python封装", "Reflog对象还在", T["Reflog救援"]["对象还在"])
    ck("E Python封装", "Reflog找回指向", len(T["Reflog救援"]["找回"]["指向"]) == 7)
    log = open(os.path.join(C.本目录, "协作日志46.md"), encoding="utf-8").read()
    ck("E Python封装", "协作日志四段齐全", all(k in log for k in ("二分定位器", "多工作区管理", "子模块封装", "Reflog 救援")))
    ck("E Python封装", "协作日志有总结", "一句话总结" in log)

    # F 手算与坑 10
    m = {x["名称"]: x["结果"] for x in H["手算"]}
    ck("F 手算与坑", "手算10段", H["段数"] == 10)
    ck("F 手算与坑", "理论最多4步", m["① 二分理论最多步数"] == 4)
    ck("F 手算与坑", "实际3步", m["② 实际手工步数"] == 3)
    ck("F 手算与坑", "节省75%", m["③ 二分节省比例"] == 75.0)
    ck("F 手算与坑", "共享1份对象库", m["⑤ worktree 共享对象库"] == 1)
    ck("F 手算与坑", "gitlink十进制57344", m["⑥ gitlink 模式"] == 57344)
    ck("F 手算与坑", "还原率100%", m["⑨ reflog 还原率"] == 100.0)
    ck("F 手算与坑", "13个坑", E["总数"] == 13)
    ck("F 手算与坑", "10报错3静默", E["报错数"] == 10 and E["静默数"] == 3)
    ck("F 手算与坑", "坑编号01..13", [x["编号"] for x in E["坑"]] == ["%02d" % i for i in range(1, 14)])

    total = sum(len(v) for v in G.values())
    passed = sum(1 for v in G.values() for _, ok in v if ok)
    out = {"总数": total, "通过": passed, "分组": {k: {"总数": len(v), "通过": sum(1 for _, o in v if o),
                                                     "明细": [{"项": n, "通过": o} for n, o in v]}
                                              for k, v in G.items()}}
    C.保存证据("自检46.json", out)
    print("=== 第 46 课自检 ===")
    for k, v in G.items():
        print("  %s：%d / %d" % (k, sum(1 for _, o in v if o), len(v)))
    print("自检结果：%d / %d 项通过" % (passed, total))
    if passed != total:
        for k, v in G.items():
            for n, o in v:
                if not o:
                    print("  FAIL:", k, n)
        raise SystemExit(1)


if __name__ == "__main__":
    主线()
