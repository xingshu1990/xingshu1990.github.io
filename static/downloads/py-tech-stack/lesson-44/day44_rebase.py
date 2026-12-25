# -*- coding: utf-8 -*-
"""第 44 课 第 4 站：变基（rebase）——把落后 main 的分支搬到最新 main 上，再合并；顺带看一次冲突。

PR #3（feature/关键词）从 v1.0.0 开出 → 合并被拒「落后 main 2 个提交」→ rebase → 旧评审作废 →
补版本提交 → 重新评审 + CI → 合并 → 发布 v1.2.0。随后演示一次 rebase 冲突并解决。
结果写入 变基44.json。
"""
import os
import subprocess
import sys

from day44_common import (写文件, 写证据, 关键词模块, 关键词测试, 学员仓库, 评审名, 标题, 确保到,
                        美化, 读文件, 短, git, 标记完成)
from day44_tool import PR机器人, PR错误, 发布管理


def 跑脚本(仓库, 文件名):
    环境 = os.environ.copy()
    环境["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, 文件名], cwd=仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=环境)
    return r.returncode, (r.stdout + r.stderr).strip()


确保到("day44_rebase.py")
标题("第 4 站：rebase——把落后的分支搬到最新 main 上")
机器人 = PR机器人()
发布官 = 发布管理()
repo = 学员仓库
证据 = {"拒因": []}

print("\n--- ① 从旧标签 v1.0.0 开出 feature/关键词（故意落后 main）")
git(repo, "switch", "-c", "feature/关键词", "v1.0.0", 时间=40)
写文件(repo, "关键词.py", 关键词模块)
写文件(repo, "test_关键词.py", 关键词测试)
git(repo, "add", ".")
_, 提交输出 = git(repo, "commit", "-m", "feat: 新增关键词计数模块（关键词.py + 单元测试）", 时间=40)
print(提交输出)
_, 推送输出 = git(repo, "push", "-u", "origin", "feature/关键词", 时间=40)
print(美化(推送输出))

print("\n--- ② 提 PR #3、老李评审通过、CI 跑过")
记录, _ = 机器人.提PR(3, "新增关键词计数模块", "学员", "feature/关键词", 时间=41)
旧提交 = 记录["提交"]
print("PR #3 提交：", 旧提交)
机器人.评审(3, 评审名, "通过", "新模块独立成文件，测试清楚，LGTM", 时间=42)
检查 = 机器人.检查(3, 时间=43)
print("CI：", 检查)

print("\n--- ③ 点合并：分支落后 main，被第 4 道闸门拦下")
_, 落后 = git(repo, "rev-list", "--count", "feature/关键词..origin/main")
print("落后 main 的提交数：", 落后)
try:
    机器人.合并(3, 时间=44)
except PR错误 as e:
    证据["拒因"].append({"场景": "分支落后 main 直接合并", "原因": str(e)})
    print("PR错误：", e)

print("\n--- ④ 学员把 feature/关键词 变基到 origin/main")
_, 拉取 = git(repo, "fetch", "origin", "--tags")
rc, 变基输出 = git(repo, "rebase", "origin/main", 时间=45, 允许失败=True)
print(变基输出)
新提交 = 短(repo)
_, 日志 = git(repo, "log", "--oneline", "-4")
print(日志)
print("变基前提交：", 旧提交, "→ 变基后提交：", 新提交, "（指纹变了，内容一样）")

print("\n--- ⑤ 用 --force-with-lease 更新 feature 分支，同时更新 refs/pull/3/head")
rc, 强推1 = git(repo, "push", "--force-with-lease", "origin", "feature/关键词", 时间=46, 允许失败=True)
print(美化(强推1))
rc, 强推2 = git(repo, "push", "--force", "origin", "HEAD:refs/pull/3/head", 时间=46, 允许失败=True)
print(美化(强推2))

print("\n--- ⑥ 刷新 PR：提交一变，旧评审和旧 CI 全部作废（dismiss stale reviews）")
变了 = 机器人.刷新PR(3, 时间=47)
记录 = 机器人.查看(3)
刷新后状态 = 记录["状态"]
print("提交是否变化：", 变了, "｜ 状态：", 记录["状态"], "｜ 评审：", len(记录["评审"]), "条 ｜ 检查：", 记录["检查"])
print("历史：", 记录.get("历史"))
try:
    机器人.合并(3, 时间=47)
except PR错误 as e:
    证据["拒因"].append({"场景": "rebase 后没重新评审", "原因": str(e)})
    print("PR错误：", e)

print("\n--- ⑦ 补一个版本提交（rebase 之后再做，避免和 main 抢同一行）")
写文件(repo, "版本.txt", "1.2.0\n")
_, 提交输出 = git(repo, "commit", "-am", "chore: 升版本到 1.2.0", 时间=48)
print(提交输出)
_, 推送输出 = git(repo, "push", "origin", "feature/关键词", 时间=48)
print(美化(推送输出))
_, 推送输出 = git(repo, "push", "origin", "HEAD:refs/pull/3/head", 时间=48)
print(美化(推送输出))
机器人.刷新PR(3, 时间=49)
print("刷新后提交：", 机器人.查看(3)["提交"], "｜ 状态：", 机器人.查看(3)["状态"])

print("\n--- ⑧ 老李重新评审 → CI 通过 → 合并 PR #3")
机器人.评审(3, 评审名, "通过", "rebase 后改动无变化，版本号 1.2.0 正确，LGTM", 时间=50)
检查3 = 机器人.检查(3, 时间=51)
print("CI：", 检查3)
合并提交 = 机器人.合并(3, 时间=52)
记录 = 机器人.查看(3)
print("合并提交：", 合并提交)
print(记录.get("合并推送", ""))
print(记录.get("删除源分支", ""))

print("\n--- ⑨ 学员回 main 拉取，运行两个脚本")
git(repo, "switch", "main")
_, 拉取输出 = git(repo, "pull", "--no-rebase", "origin", "main")
print(美化(拉取输出))
_, 运行1 = 跑脚本(repo, "留言工具.py")
_, 运行2 = 跑脚本(repo, "关键词.py")
print(运行1)
print(运行2)

print("\n--- ⑩ 发布 v1.2.0")
发布 = 发布官.发布("v1.2.0", "发布 v1.2.0：新增关键词计数模块", 时间=53)
print(发布["推送输出"])
说明行 = 发布官.发布说明("v1.1.0", "v1.2.0")
print("发布说明：")
for 行 in 说明行:
    print(" ", 行)
_, describe = git(repo, "describe", "--tags")
print("git describe --tags：", describe)

print("\n--- ⑪ 变基冲突现场：feature/改版本 也改了 版本.txt")
git(repo, "switch", "-c", "feature/改版本", "v1.0.0", 时间=55)
写文件(repo, "版本.txt", "1.0.1-rc\n")
_, 提交输出 = git(repo, "commit", "-am", "chore: 预发布版本 1.0.1-rc", 时间=55)
print(提交输出)
rc, 冲突输出 = git(repo, "rebase", "origin/main", 时间=56, 允许失败=True)
print(冲突输出)
_, 状态 = git(repo, "status", "--short")
print("git status --short：", 状态)
冲突文本 = 读文件(repo, "版本.txt")
print("版本.txt 现在长这样：")
print(冲突文本)
写文件(repo, "版本.txt", "1.2.1-rc\n")
git(repo, "add", "版本.txt")
rc, 继续输出 = git(repo, "rebase", "--continue", 时间=57, 额外环境={"GIT_EDITOR": "true"})
print(继续输出)
_, 日志 = git(repo, "log", "--oneline", "-3")
print(日志)
冲突新提交 = 短(repo)
git(repo, "switch", "main")
git(repo, "branch", "-D", "feature/改版本")

证据.update({
    "旧提交": 旧提交, "变基后提交": 新提交, "落后数": int(落后.strip()),
    "变基输出": 变基输出, "强推输出": 美化(强推1) + "\n" + 美化(强推2),
    "刷新后状态": 刷新后状态, "合并提交": 合并提交,
    "CI": 检查3["摘要"], "运行输出": (运行1 + "\n" + 运行2).splitlines(),
    "发布": 发布, "发布说明": 说明行, "describe": describe,
    "冲突": {"状态": 状态.strip(), "标记": 冲突文本, "继续输出": 继续输出, "新提交": 冲突新提交},
})
写证据("变基44.json", 证据)
print("\nPR #3 合并提交：", 合并提交, "｜ v1.2.0 →", 发布["目标提交"], "｜ 冲突解决后：", 冲突新提交)
标记完成("day44_rebase.py")
