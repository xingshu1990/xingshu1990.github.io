# -*- coding: utf-8 -*-
"""第 45 课 13 个坑（10 个非 0 报错 + 3 个静默坑）：从实跑证据取真实输出，
并现场补跑一个「rebase --continue 忘 git add」的报错，写进 报错45.json。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

标题("第 45 课 13 个坑（含报错排查）")

F = json.load(open(os.path.join(本目录, "Fork流程45.json"), encoding="utf-8"))
R = json.load(open(os.path.join(本目录, "整理45.json"), encoding="utf-8"))
H = json.load(open(os.path.join(本目录, "钩子45.json"), encoding="utf-8"))
L = json.load(open(os.path.join(本目录, "协作清单45.json"), encoding="utf-8"))
实 = {e["名称"]: e for e in R["实验"]}
尝 = {t["编号"]: t for t in H["尝试"]}

# 现场补跑：rebase --continue 前忘 git add
仓库 = 我的仓库
git(仓库, "rebase", "--abort", 允许失败=True)
git(仓库, "switch", "main", 允许失败=True)
git(仓库, "branch", "-D", "报错临时", 允许失败=True)
git(仓库, "switch", "-c", "报错临时")
写文件(仓库, "冲突样本.txt", "第一行\n共同行\n")
git(仓库, "add", "冲突样本.txt")
git(仓库, "commit", "-m", "chore: 冲突样本基底", 时间=60)
基底 = 短(仓库, "HEAD")
写文件(仓库, "冲突样本.txt", "第一行\n共同行\n来自分支A\n")
git(仓库, "add", "冲突样本.txt")
git(仓库, "commit", "-m", "chore: A 加一行", 时间=61)
git(仓库, "switch", "-c", "报错B", 基底)
写文件(仓库, "冲突样本.txt", "第一行\n共同行\n来自分支B\n")
git(仓库, "add", "冲突样本.txt")
git(仓库, "commit", "-m", "chore: B 加另一行", 时间=62)
git(仓库, "switch", "报错临时")
码融, 出融 = git(仓库, "rebase", "报错B", 允许失败=True, 时间=63)
状态 = git(仓库, "status", "--short")[1].strip()
码忘加, 出忘加 = git(仓库, "rebase", "--continue", 允许失败=True,
                 额外环境={"GIT_EDITOR": "true"}, 时间=64)
print("  现场补跑：rebase 冲突 → 忘 git add 直接 --continue → 退出码 %d" % 码忘加)
print("  " + "\n  ".join(出忘加.splitlines()[:4]))
git(仓库, "rebase", "--abort", 允许失败=True)
git(仓库, "switch", "main")
git(仓库, "branch", "-D", "报错临时", 允许失败=True)
git(仓库, "branch", "-D", "报错B", 允许失败=True)

坑 = [
    {"编号": "01", "类型": "报错", "场景": "学员直接 git push upstream feature/导出:main",
     "退出码": F["直推上游被拒"]["退出码"], "真实输出": F["直推上游被拒"]["输出"],
     "原因": "上游 pre-receive 钩子只允许维护者 laoli@example.local 推 main",
     "修法": "Fork → 推分支到自己的 fork → 推 HEAD:refs/pull/1/head 提 PR → 维护者合并"},
    {"编号": "02", "类型": "报错", "场景": "分叉时裸 git pull upstream main",
     "退出码": F["分叉裸拉"]["退出码"], "真实输出": F["分叉裸拉"]["输出"],
     "原因": "本地与上游各有提交，Git 2.55 拒绝自动选策略",
     "修法": "显式写 git pull --rebase upstream main，或先 fetch 再 rebase upstream/main"},
    {"编号": "03", "类型": "报错", "场景": "rebase 改写指纹后普通 git push origin main",
     "退出码": F["普通推送被拒"]["退出码"], "真实输出": F["普通推送被拒"]["输出"],
     "原因": "本地历史已重写，不再是从 fork 尖端快进",
     "修法": "先确认没人基于旧 fork 工作，再 git push --force-with-lease origin main（带租约保护）"},
    {"编号": "04", "类型": "报错", "场景": "rebase -i 重排顺序触发两次内容冲突（UU 报表.py）",
     "退出码": 实["实验6"]["退出码"], "真实输出": 实["实验6"]["输出"],
     "原因": "c2 与 c3 都改同一行 docstring，交换顺序后补丁不再干净适用",
     "修法": "读 <<<<<<< / ======= / >>>>>>> 三段 → 改文件 → git add → git rebase --continue（两轮）"},
    {"编号": "05", "类型": "报错", "场景": "rebase --continue 前忘 git add（现场补跑）",
     "退出码": 码忘加, "真实输出": 美化(出忘加),
     "原因": "冲突标记还在工作区，Git 看不到「已解决」的暂存版本",
     "修法": "git add 冲突样本.txt 后再 git rebase --continue；想重来用 git rebase --abort"},
    {"编号": "06", "类型": "报错", "场景": "pre-commit 拦截语法错误 .py",
     "退出码": 尝["01"]["退出码"], "真实输出": 尝["01"]["输出"],
     "原因": "check_pre_commit.py 用 compile() 编译暂存区内容，SyntaxError 即拦",
     "修法": "修好语法再提交；本地先 python -m py_compile 文件.py"},
    {"编号": "07", "类型": "报错", "场景": "pre-commit 拦截 breakpoint() / FIXME 残留",
     "退出码": 尝["02"]["退出码"], "真实输出": 尝["02"]["输出"] + "\n" + 尝["03"]["输出"],
     "原因": "钩子扫描暂存区 .py，禁用词命中即退出码 1",
     "修法": "删掉调试语句与未完成标记；确认无需再拦才提交"},
    {"编号": "08", "类型": "报错", "场景": "commit-msg 拦截「改了一下」",
     "退出码": 尝["04"]["退出码"], "真实输出": 尝["04"]["输出"],
     "原因": "首行不符合 ^(feat|fix|docs|test|chore|refactor)(...): .+",
     "修法": "写「feat: 做了什么」；Merge 开头的合并提交会自动放行"},
    {"编号": "09", "类型": "报错", "场景": "commit-msg 拦截超过 50 字符的说明",
     "退出码": 尝["06"]["退出码"], "真实输出": 尝["06"]["输出"],
     "原因": "钩子用 len(首行) > 50 判定过长",
     "修法": "首行压到 50 字以内，详细内容放空一行之后的正文"},
    {"编号": "10", "类型": "报错", "场景": "pre-push 拦截把 feature 分支推到 fork 的 main",
     "退出码": 尝["09"]["退出码"], "真实输出": 尝["09"]["输出"],
     "原因": "check_pre_push.py 读 stdin 四列，远程引用 refs/heads/main 即拒",
     "修法": "推自己的 feature 分支（git push -u origin feature/钩子演示），再提 PR"},
    {"编号": "11", "类型": "静默坑", "场景": "git fetch upstream 后 git status -sb 不提示落后",
     "退出码": 0, "真实输出": "git status -sb → " + F["静默_fetch后status"].strip() +
     "；git rev-list --count main..upstream/main = %d" % F["落后计数"],
     "原因": "status 只比本地 main 与 origin/main（自己的 fork），不比 upstream/main",
     "修法": "同步前必跑 git fetch upstream 再看 git rev-list --count main..upstream/main 或 git log --oneline main..upstream/main"},
    {"编号": "12", "类型": "静默坑", "场景": "git commit --no-verify 或取消 core.hooksPath 绕过本地钩子",
     "退出码": 0, "真实输出": 尝["07"]["输出"] + "\n---\n" + 尝["08"]["输出"],
     "原因": "本地钩子存在 .git/ 或 .githooks/，归提交者自己管，一键就能跳过",
     "修法": "把质量闸门放到服务端（上游 pre-receive / CI），本地钩子只当提醒；团队用 core.hooksPath=.githooks 统一配置"},
    {"编号": "13", "类型": "静默坑", "场景": "rebase -i 用 fixup! 提交却忘了 --autosquash",
     "退出码": 0, "真实输出": "fixup! 提交停在 todo 原位，fixup 行没有自动排到目标提交后面（对照实验3 todo改写后）",
     "原因": "--autosquash 才会识别 fixup!/squash! 前缀并重排 todo；不加就按提交时间顺序执行",
     "修法": "git rebase -i --autosquash main，或手动把 fixup 行挪到目标 pick 下面改动作名"},
]

报错数 = sum(1 for x in 坑 if x["类型"] == "报错")
静默数 = len(坑) - 报错数
结果 = {"坑总数": len(坑), "报错数": 报错数, "静默数": 静默数, "坑": 坑,
        "现场补跑": {"命令": "git rebase 冲突 → git rebase --continue（未 git add）",
                 "退出码": 码忘加, "状态": 状态, "输出": 美化(出忘加)[:600]}}
写证据("报错45.json", 结果)
print("  13 个坑：报错 %d 个 ｜ 静默 %d 个" % (报错数, 静默数))
标题("报错清单完成")
