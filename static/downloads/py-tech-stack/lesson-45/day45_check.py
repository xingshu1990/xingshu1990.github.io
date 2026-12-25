# -*- coding: utf-8 -*-
"""第 45 课自检：从实跑证据与仓库真实状态逐条核对，分组 A~I，写 自检45.json。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

标题("第 45 课自检")

F = json.load(open(os.path.join(本目录, "Fork流程45.json"), encoding="utf-8"))
R = json.load(open(os.path.join(本目录, "整理45.json"), encoding="utf-8"))
H = json.load(open(os.path.join(本目录, "钩子45.json"), encoding="utf-8"))
L = json.load(open(os.path.join(本目录, "协作清单45.json"), encoding="utf-8"))
S = json.load(open(os.path.join(本目录, "手算45.json"), encoding="utf-8"))
E = json.load(open(os.path.join(本目录, "报错45.json"), encoding="utf-8"))

组 = {}
通过 = 0
总数 = 0


def 组头(键, 说明):
    组[键] = {"说明": 说明, "项": []}


def 断(键, 名, 条件):
    global 通过, 总数
    总数 += 1
    if 条件:
        通过 += 1
    组[键]["项"].append({"名称": 名, "通过": bool(条件)})
    if not 条件:
        print("  !! 未通过 [%s] %s" % (键, 名))


轨迹 = {s["阶段"]: s for s in F["三指针轨迹"]}
PR = F["PR"]
整 = R["整理"]
实 = {e["名称"]: e for e in R["实验"]}
尝 = {t["编号"]: t for t in H["尝试"]}
汇 = L["汇总"]

# A Fork 与远程（10）
组头("A", "Fork 与两个远程")
断("A", "origin 指向 ../fork45.git", "origin\t../fork45.git (fetch)" in F["远程列表"])
断("A", "upstream 指向 ../upstream45.git", "upstream\t../upstream45.git (fetch)" in F["远程列表"])
断("A", "git remote -v 共 4 行（2 远程 × fetch/push）", len(F["远程列表"]) == 4)
断("A", "fork 与上游同源", F["fork与上游同源"] is True)
断("A", "fork 只有 main 一条引用", len(F["fork引用"]) == 1 and "refs/heads/main" in F["fork引用"][0])
断("A", "fork 没有服务端钩子", F["fork无钩子"] is True)
断("A", "初始三指针一致", 轨迹["fork 完成、尚未同步"]["三处一致"] is True)
断("A", "初始指纹 dee8e39", 轨迹["fork 完成、尚未同步"]["本地main"] == "dee8e39")
断("A", "上游钩子只认维护者", "laoli@example.local" in open(os.path.join(演示目录, "upstream45.git", "hooks", "protect45.py"), encoding="utf-8").read())
断("A", "Fork 步骤共 %d 步" % len(F["步骤"]), len(F["步骤"]) >= 25)

# B 上游同步与三指针（12）
组头("B", "fetch / status / merge / rebase / --force-with-lease")
断("B", "上游前进 2 个提交后指纹 dbc208b..17c2fe4", F["上游前进后"]["上游日志"][0][0] == "17c2fe4")
断("B", "fetch 前本地仍显示旧的 upstream/main", 轨迹["上游前进后、学员 fetch 前"]["上游main"] == "dee8e39")
断("B", "fetch 后 upstream/main = 17c2fe4", 轨迹["fetch 后：落后 2"]["上游main"] == "17c2fe4")
断("B", "fetch 后落后 2", F["落后计数"] == 2)
断("B", "fetch 后领先 0", 轨迹["fetch 后：落后 2"]["本地领先上游"] == 0)
断("B", "status -sb 不提示落后上游（静默坑）", F["静默_fetch后status"].strip() == "## main...origin/main")
断("B", "merge 快进后本地=上游", 轨迹["merge 后、push 前"]["本地main"] == 轨迹["merge 后、push 前"]["上游main"])
断("B", "push origin main 后三处一致", 轨迹["push 后：三处一致"]["三处一致"] is True)
断("B", "分叉时领先 1 落后 1", F["分叉状态"]["本地领先上游"] == 1 and F["分叉状态"]["本地落后上游"] == 1)
断("B", "分叉裸 pull 报 128", F["分叉裸拉"]["退出码"] == 128)
断("B", "rebase 指纹改写 54a7e3f → " + F["rebase前后"]["后"], F["rebase前后"]["前"] == "54a7e3f" and F["rebase前后"]["后"] != F["rebase前后"]["前"])
断("B", "强推 fork 后本地==fork 且领先上游 1", 轨迹["强推 fork 后：本地==fork，领先上游 1"]["本地main"] == 轨迹["强推 fork 后：本地==fork，领先上游 1"]["fork的main"] and 轨迹["强推 fork 后：本地==fork，领先上游 1"]["本地领先上游"] == 1)

# C PR 回上游（10）
组头("C", "提 PR 回上游与合并")
断("C", "普通 push 被拒（非快进）", F["普通推送被拒"]["退出码"] == 1 and "rejected" in F["普通推送被拒"]["输出"])
断("C", "直推上游 main 被钩子拒绝", F["直推上游被拒"]["退出码"] == 1 and "上游拒绝" in F["直推上游被拒"]["输出"])
断("C", "PR 分支 feature/导出", PR["分支"] == "feature/导出")
断("C", "PR 提交与上游 refs/pull/1/head 一致", PR["提交"] == PR["上游PR引用"])
断("C", "合并提交有 2 个父", PR["合并父数"] == 2)
断("C", "合并标题 Merge PR #1", PR["合并标题"] == "Merge PR #1: 增加导出文本函数")
断("C", "第二父 == PR 提交", PR["合并父"][1] == PR["提交"])
断("C", "维护者 unittest 5 tests OK", "Ran 5 tests" in PR["CI输出"] and "OK" in PR["CI输出"])
断("C", "PR 合并后本地落后", 轨迹["PR 合并后：本地落后 1"]["本地落后上游"] >= 1)
断("C", "再次同步后三处一致 = " + 轨迹["最终：三处一致"]["本地main"], 轨迹["最终：三处一致"]["三处一致"] is True)

# D rebase -i 六实验（14）
组头("D", "交互式 rebase 六个动作")
断("D", "reword 提交数不变 5→5", 实["实验1"]["提交数前"] == 5 and 实["实验1"]["提交数后"] == 5)
断("D", "reword todo 里有 reword", "reword" in 实["实验1"]["todo改写后"])
断("D", "squash 5→4", 实["实验2"]["提交数前"] == 5 and 实["实验2"]["提交数后"] == 4)
断("D", "squash todo 里有 squash", "squash" in 实["实验2"]["todo改写后"])
断("D", "fixup! + --autosquash 6→5", 实["实验3"]["提交数前"] == 6 and 实["实验3"]["提交数后"] == 5)
断("D", "fixup 标题以 fixup! 开头", 实["实验3"]["fixup标题"].startswith("fixup!"))
断("D", "drop 5→4", 实["实验4"]["提交数前"] == 5 and 实["实验4"]["提交数后"] == 4)
断("D", "drop 后 README 不含报表段落", 实["实验4"]["README含报表"] is False)
断("D", "edit 停在 c1 原指纹", 实["实验5"]["停时HEAD"] == 实["实验5"]["c1原指纹"])
断("D", "edit 继续后指纹变了", 实["实验5"]["新c1"] != 实["实验5"]["c1原指纹"])
断("D", "edit 停时处于 detached/rebase 状态", "No commits ahead" in 实["实验5"]["停时状态"] or "HEAD" in 实["实验5"]["停时状态"])
断("D", "reorder 冲突退出码 1", 实["实验6"]["退出码"] == 1)
断("D", "reorder 两次冲突都有三行标记", len(实["实验6"]["冲突标记"]) == 2 and all(len(x) == 3 for x in 实["实验6"]["冲突标记"]))
断("D", "reorder 最终保留了调试（证明接受第二版解法）", 实["实验6"]["最终含调试"] is True)

# E 最终整理与树不变（8）
组头("E", "5 个脏提交 → 2 个干净提交")
断("E", "整理前 5 个提交", 整["提交数前"] == 5)
断("E", "整理后 2 个提交", 整["提交数后"] == 2)
断("E", "树指纹前后逐字相同", 整["树相同"] is True)
断("E", "树指纹 6cdfc3c5...", 整["原树"].startswith("6cdfc3c5"))
断("E", "最终不含调试 print", 整["含调试"] is False)
断("E", "最终文件有 7 个", len(整["最终文件"]) == 7)
断("E", "最终首提交 feat: 增加留言报表与字数合计", "feat: 增加留言报表与字数合计" in 整["后"][-1][1])
断("E", "todo 中 c2/c3/c5 全是 squash", 整["todo改写后"].count("squash") == 3)

# F 本地钩子三类（12）
组头("F", "pre-commit / commit-msg / pre-push")
断("F", "core.hooksPath = .githooks", H["hooksPath"] == ".githooks")
断("F", "钩子目录 6 个文件", len(H["钩子文件"]) == 6)
断("F", "git 自带 .sample 14 个", len(H["git自带样例"]) == 14)
断("F", "01 语法错误被拦", 尝["01"]["拦截"] is True and "语法错误" in 尝["01"]["输出"])
断("F", "02 breakpoint() 被拦", 尝["02"]["拦截"] is True and "breakpoint()" in 尝["02"]["输出"])
断("F", "03 FIXME 被拦", 尝["03"]["拦截"] is True and "FIXME" in 尝["03"]["输出"])
断("F", "04 说明不合规被拦", 尝["04"]["拦截"] is True and "commit-msg 拦截" in 尝["04"]["输出"])
断("F", "05 合规提交放行", 尝["05"]["拦截"] is False and 尝["05"]["退出码"] == 0)
断("F", "06 说明超 50 字符被拦", 尝["06"]["拦截"] is True and "50 字符上限" in 尝["06"]["输出"])
断("F", "07 --no-verify 绕过（放行）", 尝["07"]["拦截"] is False)
断("F", "08 取消 hooksPath 后钩子失效", 尝["08"]["拦截"] is False)
断("F", "09 pre-push 拦直推 main / 10 推 feature 放行", 尝["09"]["拦截"] is True and 尝["10"]["拦截"] is False)

# G Python 封装（8）
组头("G", "Fork同步 / 提交整理 / 本地钩子 三个类")
断("G", "4 个类/异常", len(L["类"]) == 4)
断("G", "PR #2 提交 = 上游 refs/pull/2/head", L["PR2"]["提交"] == L["PR2"]["上游PR引用"])
断("G", "PR #2 合并标题", L["PR2"]["合并标题"] == "Merge PR #2: 增加留言统计模块")
断("G", "同步前落后 2", L["同步前状态"]["本地落后上游"] == 2)
断("G", "同步后三处一致", L["同步后状态"]["三处一致"] is True)
断("G", "已对齐时同步返回提示", L["已对齐输出"] == "已对齐，无需同步")
断("G", "autosquash 退出码 0", L["autosquash"]["退出码"] == 0)
断("G", "钩子 停用后空 / 启用后 .githooks", L["钩子"]["停用后"] == "" and L["钩子"]["启用后"] == ".githooks")

# H 手算与坑（8）
组头("H", "手算 10 段与 13 个坑")
断("H", "手算 10 段", S["段数"] == 10)
断("H", "压缩率 60.0%", S["关键值"]["压缩率"] == 60.0)
断("H", "钩子拦截率 60.0%", S["关键值"]["拦截率"] == 60.0)
断("H", "合并父数 2", S["关键值"]["合并父数"] == 2)
断("H", "最终 main 7 个提交", S["关键值"]["最终提交数"] == 7)
断("H", "分叉度数 2", S["关键值"]["分叉度数"] == 2)
断("H", "13 个坑：10 报错 + 3 静默", E["坑总数"] == 13 and E["报错数"] == 10 and E["静默数"] == 3)
断("H", "现场补跑忘 git add 退出码非 0", E["现场补跑"]["退出码"] != 0)

# I 证据文件与可复现（8）
组头("I", "证据文件与可复现")
证据集 = ["Fork流程45.json", "整理45.json", "钩子45.json", "协作清单45.json", "手算45.json", "报错45.json", "协作日志45.md"]
for 名 in 证据集[:7]:
    断("I", "证据文件存在：" + 名, os.path.exists(os.path.join(本目录, 名)))
断("I", "Fork 步骤 ≥ 25 且钩子尝试 10", 汇["Fork步骤数"] >= 25 and 汇["钩子尝试数"] == 10)

结果 = {"总数": 总数, "通过": 通过, "分组": {k: {"说明": v["说明"], "通过": sum(1 for x in v["项"] if x["通过"]), "总数": len(v["项"])} for k, v in 组.items()}, "明细": 组}
写证据("自检45.json", 结果)
print("\n自检结果：%d / %d 项通过" % (通过, 总数))
for k, v in 结果["分组"].items():
    print("  %s %-24s %d/%d" % (k, v["说明"], v["通过"], v["总数"]))
if 通过 != 总数:
    raise SystemExit("自检未全过")
