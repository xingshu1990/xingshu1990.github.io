# -*- coding: utf-8 -*-
"""第 44 课收尾：汇总全部证据，生成 报告44.md。"""
import json
import os
import platform
import subprocess

from day44_common import 本目录, 标题

标题("生成 报告44.md")


def 读(名):
    with open(os.path.join(本目录, 名), encoding="utf-8") as f:
        return json.load(f)


保护 = 读("保护44.json")
流程 = 读("PR流程44.json")
发布 = 读("发布44.json")
变基 = 读("变基44.json")
摘 = 读("摘樱桃44.json")
清单 = 读("PR清单44.json")
手算 = 读("手算44.json")
报错 = 读("报错44.json")
自检 = 读("自检44.json")
作业 = 读("作业结果44.json")
复核 = 读("作业复核44.json")

git版本 = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
py版本 = platform.python_version()

L = []
A = L.append
A("# 第 44 课实跑报告：Git 协作进阶（PR / 分支保护 / 标签发布）")
A("")
A("- 日期：2026-12-23｜Python %s｜%s" % (py版本, git版本))
A("- 演示目录：`code/git协作44/`（远程仓库44.git + 学员仓库44 + 机器人仓库44 + pr记录/）")
A("- 报错目录：`code/git报错44/`｜作业目录：`code/git作业44/`")
A("")
A("## 1. 分支保护钩子（pre-receive）")
A("")
A("- 拒绝 %d 次，放行 %d 次；钩子文件：%s" % (保护["拒绝次数"], 保护["放行次数"], "、".join(保护["钩子文件"])))
A("")
A("| 动作 | 退出码 | 结果 |")
A("|---|---|---|")
for x in 保护["动作"]:
    关键 = next((l for l in x["输出"].splitlines() if "分支保护拒绝" in l or "new tag" in l or "new branch" in l), x["输出"].splitlines()[0] if x["输出"] else "")
    A("| %s | %d | %s |" % (x["名称"], x["退出码"], 关键.replace("|", "/")[:90]))
A("")
A("## 2. Pull Request 流程")
A("")
A("| PR | 标题 | 状态 | 提交 | 有效评审 | CI | 合并提交 |")
A("|---|---|---|---|---|---|---|")
for x in 清单["PR"]:
    有效 = sum(1 for y in x["评审"] if y["有效"])
    ci = x["检查"]["摘要"] if x["检查"] else "未检查"
    A("| #%d | %s | %s | %s | %d | %s | %s |" % (x["编号"], x["标题"], x["状态"], x["提交"], 有效, ci, x["合并提交"] or "—"))
A("")
A("- 汇总：%s" % json.dumps(清单["汇总"], ensure_ascii=False))
A("- 三处拒因：" + "；".join("%s → %s" % (x["场景"], x["原因"]) for x in 流程["拒因"]))
A("- PR #1 合并后运行 留言工具.py：%s" % " / ".join(流程["PR1"]["运行输出"]))
A("")
A("## 3. 标签与发布")
A("")
A("| 版本 | 类型 | 指向提交 | 标签对象字节 |")
A("|---|---|---|---|")
for t in 清单["标签"]:
    A("| %s | %s | %s | %d |" % (t["版本号"], t["对象类型"], t["指向提交"], t["对象字节"]))
A("")
A("- v1.1.0 发布说明：%s" % "；".join(发布["发布说明"]))
A("- v1.2.0 发布说明：%s" % "；".join(变基["发布说明"]))
A("- 发布前检查拦下：%s" % "；".join("%s → %s" % (x["场景"], x["原因"]) for x in 发布["拒因"]))
A("- describe：main → %s；release/1.2 → %s；release/1.1（作业）→ %s" % (摘["describe主线"], 摘["describe发布"], 作业["指纹"]["describe发"]))
A("")
A("## 4. rebase 与 cherry-pick")
A("")
A("- PR #3：落后 main %d 个提交；变基 %s → %s；刷新 PR 后状态「%s」；合并 %s；CI %s" % (
    变基["落后数"], 变基["旧提交"], 变基["变基后提交"], 变基["刷新后状态"], 变基["合并提交"], 变基["CI"]))
A("- rebase 冲突：%s；冲突标记文件含 1.2.0 与 1.0.1-rc；解决后新提交 %s" % (变基["冲突"]["状态"], 变基["冲突"]["新提交"]))
A("- cherry-pick：main 修复 %s → release/1.2 新提交 %s；git cherry：%s；release/1.2 运行输出：%s" % (
    摘["修复提交"], 摘["摘后提交"], 摘["cherry查"].split()[0], 摘["运行输出"]))
A("- 坑：对合并提交 cherry-pick 退出码 %d：%s" % (摘["拒因"][0]["退出码"], 摘["拒因"][0]["输出"].splitlines()[0]))
A("")
A("## 5. 手算 10 段")
A("")
for x in 手算["段"]:
    A("%d. **%s**：%s" % (x["段"], x["标题"], x["算式"]))
A("")
A("- 版本号数值换算：%s" % json.dumps(手算["版本数值"], ensure_ascii=False))
A("")
A("## 6. 13 个坑")
A("")
A("| 编号 | 名称 | 类型 | 退出码 | 关键 |")
A("|---|---|---|---|---|")
for x in 报错["坑"]:
    A("| %s | %s | %s | %d | %s |" % (x["编号"], x["名称"], x["类型"], x["退出码"], x["关键"].replace("|", "/")[:80]))
A("")
A("## 7. 自检 / 作业 / 复核")
A("")
A("- 自检：%d / %d 项通过；分组 %s" % (自检["通过"], 自检["总数"], " ".join("%s %s" % (k, v) for k, v in 自检["分组"].items())))
A("- 作业：PR 3 个全部合并；指纹 %s" % "、".join("%s=%s" % (k, v) for k, v in 作业["指纹"].items() if isinstance(v, str) and len(v) <= 12 and k not in ("冲突状态",)))
A("- 作业复核：%d / %d 项通过" % (复核["通过"], 复核["总数"]))
A("")
A("## 8. 一键复跑")
A("")
A("```text")
for s in ("day44_protect.py", "day44_pr.py", "day44_tag.py", "day44_rebase.py", "day44_cherry.py",
          "day44_tool.py", "day44_handcalc.py", "day44_errors.py", "day44_check.py"):
    A("python " + s)
A("python day44_hw.py")
A("python _hw44_check.py")
A("python day44_report.py")
A("```")
A("")
报告 = "\n".join(L) + "\n"
路径 = os.path.join(本目录, "报告44.md")
with open(路径, "w", encoding="utf-8", newline="\n") as f:
    f.write(报告)
print("报告44.md：", len(报告), "字符 /", len(报告.splitlines()), "行")
