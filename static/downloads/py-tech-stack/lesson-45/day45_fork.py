# -*- coding: utf-8 -*-
"""第 45 课第 1 站：Fork 与上游同步（upstream 远程、fetch、merge/rebase、--force-with-lease、提 PR 回上游）。

流程：
  1. 建上游裸仓库 upstream45.git（带 pre-receive 钩子：main 只收维护者老李的 fast-forward 推送）
     维护者克隆 maintainer45 做 v1.0.0 并推上 main。
  2. Fork：git clone --bare upstream45.git fork45.git（GitHub 的 Fork 本机等价）。
  3. 学员克隆自己的 fork → my45，加 upstream 远程。
  4. 上游前进 2 个提交 → 学员 fetch upstream → 三指针落后 2（git status 不提示 = 静默坑）。
  5. 同步方式 A：git merge upstream/main（快进）→ push origin main。
  6. 制造分叉：本地提交 1 个 + 上游提交 1 个 → 裸 git pull upstream main 报 128 → rebase → --force-with-lease 推 fork。
  7. 提 PR 回上游：推 feature/导出 到 origin，再推 refs/pull/1/head 到 upstream；维护者 merge --no-ff 并推 main。
  8. 再次同步 fork：fetch upstream → merge --ff-only → push origin main → 三指针一致。
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

标题("第 45 课 第 1 站：Fork 与上游同步")

清空演示目录()
上游, 维护者 = 建上游与维护者(基准分钟=0)
派生 = 建派生()
我的 = 建我的()

步骤 = []
三指针轨迹 = []


def 记(名, 码, 输出, 说明=""):
    步骤.append({"步骤": 名, "退出码": 码, "输出": 美化(输出)[:2500], "说明": 说明})
    print("  [%s] 退出码 %d | %s" % (名, 码, 输出.replace("\n", " / ")[:180]))


def 记三指针(标签):
    状态 = 三指针(我的)
    状态["阶段"] = 标签
    三指针轨迹.append(状态)
    print("  <%s> 本地 %s | fork %s | 上游 %s | 落后 %d 领先 %d | 一致 %s" % (
        标签, 状态["本地main"], 状态["fork的main"], 状态["上游main"],
        状态["本地落后上游"], 状态["本地领先上游"], 状态["三处一致"]))
    return 状态


# ---------- 1. 初始状态 ----------
标题("1. Fork 与远程配置")
远程列表 = git(我的, "remote", "-v")[1].splitlines()
print("  git remote -v：")
for 行 in 远程列表:
    print("    " + 美化(行))
初始 = 记三指针("fork 完成、尚未同步")

fork引用 = git(派生, "show-ref")[1].splitlines()
fork钩子目录 = os.path.join(派生, "hooks")
fork钩子 = sorted(os.listdir(fork钩子目录))
print("  fork45.git 的引用：", [x.split()[0].split("/")[-1] + "=" + x.split()[0][:7] for x in fork引用])
print("  fork45.git hooks/：", [x for x in fork钩子 if not x.endswith(".sample")] or "只有 .sample 样例（无钩子）")

# ---------- 2. 上游前进 ----------
标题("2. 上游前进 2 个提交（维护者老李）")
写文件(维护者, "README.md", README_上游2)
git(维护者, "add", "README.md")
码, 输出 = git(维护者, "commit", "-m", "docs: README 补充运行测试命令", 时间=2)
记("维护者提交 README", 码, 输出)
写文件(维护者, "留言工具.py", 工具_上游3)
写文件(维护者, "test_留言工具.py", 测试_上游3)
git(维护者, "add", ".")
码, 输出 = git(维护者, "commit", "-m", "fix: 空列表调用平均字数返回 0.0", 时间=3)
记("维护者提交空列表修复", 码, 输出)
码, 输出 = git(维护者, "push", "origin", "main", 时间=3)
记("维护者推 upstream main", 码, 输出)
上游头2 = 短(维护者, "main")
上游日志2 = 日志(维护者, "main", 5)
print("  上游 main：", 上游头2, 上游日志2)

# 学员此刻还没 fetch，本地看到的 upstream/main 仍是旧的
记三指针("上游前进后、学员 fetch 前")

# ---------- 3. 学员 fetch upstream ----------
标题("3. 学员 git fetch upstream → 发现落后 2")
码, 输出 = git(我的, "fetch", "upstream")
记("学员 fetch upstream", 码, 输出)
状态_落后2 = 记三指针("fetch 后：落后 2")
码, 状态输出 = git(我的, "status", "-sb")
记("git status -sb", 码, 状态输出, "只显示 ## main...origin/main，不提示落后上游 = 静默坑 01")
静默_fetch后status = 状态输出.strip()
print("  git status -sb →", 静默_fetch后status, "（看不到落后 2）")
落后计数 = git(我的, "rev-list", "--count", "main..upstream/main")[1].strip()
print("  真实落后：git rev-list --count main..upstream/main =", 落后计数)

# ---------- 4. 同步方式 A：merge（快进） ----------
标题("4. 同步方式 A：git merge upstream/main（快进）→ push origin main")
码, 输出 = git(我的, "merge", "upstream/main")
记("git merge upstream/main", 码, 输出)
记三指针("merge 后、push 前")
码, 输出 = git(我的, "push", "origin", "main")
记("git push origin main", 码, 输出)
记三指针("push 后：三处一致")

# ---------- 5. 制造分叉 ----------
标题("5. 制造分叉：本地提交 1 个 + 上游又提交 1 个")
写文件(我的, "README.md", README_本地笔记)
git(我的, "add", "README.md")
码, 输出 = git(我的, "commit", "-m", "docs: README 加本地笔记", 时间=8)
记("学员本地提交（main 上直接写）", 码, 输出)
本地提交前 = 短(我的, "main")
码, 输出 = git(我的, "push", "origin", "main", 时间=8)
记("学员把本地提交推到自己的 fork", 码, 输出)
写文件(维护者, "CHANGELOG.md", CHANGELOG_v100 + "\n## 计划中 v1.0.1\n- 空列表边界修复\n")
git(维护者, "add", "CHANGELOG.md")
码, 输出 = git(维护者, "commit", "-m", "docs: CHANGELOG 记录 v1.0.1 计划", 时间=9)
记("维护者提交 CHANGELOG", 码, 输出)
码, 输出 = git(维护者, "push", "origin", "main", 时间=9)
记("维护者推 upstream main", 码, 输出)

码, 输出 = git(我的, "fetch", "upstream")
记("学员再次 fetch upstream", 码, 输出)
状态_分叉 = 记三指针("分叉：领先 1 落后 1")

# ---------- 6. 分叉时裸 pull 报错 → rebase → --force-with-lease ----------
标题("6. 分叉时 git pull upstream main 报 128 → rebase → --force-with-lease 推 fork")
码裸拉, 输出裸拉 = git(我的, "pull", "upstream", "main", 允许失败=True)
记("git pull upstream main（分叉裸拉）", 码裸拉, 输出裸拉, "Git 2.55 分叉时要求显式指定 --rebase 或 --no-rebase")
print("  裸拉关键行：", next((x for x in 输出裸拉.splitlines() if "fatal" in x or "Need to specify" in x), 输出裸拉.splitlines()[0] if 输出裸拉 else ""))

码, 输出 = git(我的, "rebase", "upstream/main", 时间=10)
记("git rebase upstream/main", 码, 输出)
本地提交后 = 短(我的, "main")
print("  本地笔记提交：rebase 前 %s → rebase 后 %s（指纹变了）" % (本地提交前, 本地提交后))
记三指针("rebase 后、push 前")

码推, 输出推 = git(我的, "push", "origin", "main", 允许失败=True)
记("git push origin main（普通推送）", 码推, 输出推, "rebase 改写历史 → 非快进被拒")
print("  普通推送被拒：", next((x for x in 输出推.splitlines() if "rejected" in x or "non-fast-forward" in x or "fetch first" in x), 输出推.splitlines()[0] if 输出推 else ""))

码, 输出 = git(我的, "push", "--force-with-lease", "origin", "main")
记("git push --force-with-lease origin main", 码, 输出)
记三指针("强推 fork 后：本地==fork，领先上游 1")

# ---------- 7. 提 PR 回上游 ----------
标题("7. 从 fork 提 PR 回上游：feature/导出 → refs/pull/1/head → 维护者合并")
码, 输出 = git(我的, "switch", "-c", "feature/导出")
记("git switch -c feature/导出", 码, 输出)
写文件(我的, "留言工具.py", 工具_加导出)
写文件(我的, "test_留言工具.py", 测试_加导出)
git(我的, "add", ".")
码, 输出 = git(我的, "commit", "-m", "feat: 增加导出文本函数", 时间=12)
记("学员提交 feat: 增加导出文本函数", 码, 输出)
PR提交 = 短(我的, "HEAD")
码, 输出 = git(我的, "push", "-u", "origin", "feature/导出", 时间=12)
记("git push -u origin feature/导出（推到自己的 fork）", 码, 输出)
码, 输出 = git(我的, "push", "upstream", "HEAD:refs/pull/1/head", 时间=12)
记("git push upstream HEAD:refs/pull/1/head（PR 引用）", 码, 输出)
上游PR引用 = git(上游, "rev-parse", "--short", "refs/pull/1/head")[1].strip()
print("  上游 refs/pull/1/head =", 上游PR引用, "｜学员提交 =", PR提交)

# 学员若直接推 upstream main 会怎样？（没有写权限）
码拒, 输出拒 = git(我的, "push", "upstream", "feature/导出:main", 允许失败=True)
记("学员直接推 upstream main（无写权限）", 码拒, 输出拒)
print("  直推上游 main 被拒：", next((x for x in 输出拒.splitlines() if "remote rejected" in x or "上游拒绝" in x), 输出拒.splitlines()[0] if 输出拒 else ""))

# 维护者合并 PR
码, 输出 = git(维护者, "fetch", "origin", "refs/pull/1/head")
记("维护者 fetch refs/pull/1/head", 码, 输出)
码, 输出 = git(维护者, "merge", "--no-ff", "FETCH_HEAD", "-m", "Merge PR #1: 增加导出文本函数", 时间=14)
记("维护者 git merge --no-ff FETCH_HEAD", 码, 输出)
码, 输出 = git(维护者, "push", "origin", "main", 时间=14)
记("维护者推 upstream main", 码, 输出)
合并提交 = 短(维护者, "main")
合并标题 = git(维护者, "log", "-1", "--format=%s")[1].strip()
合并父 = git(维护者, "log", "-1", "--format=%P")[1].split()
print("  合并提交：", 合并提交, "|", 合并标题, "| 父：", [x[:7] for x in 合并父])

# 维护者跑测试（CI）
测试结果 = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=维护者,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
CI输出 = (测试结果.stdout + 测试结果.stderr).replace(chr(13), "").strip()
print("  维护者 unittest：", " / ".join(x for x in CI输出.splitlines() if x.strip())[-160:])

# ---------- 8. 学员再次同步 fork ----------
标题("8. 学员再次同步：fetch → merge --ff-only → push origin main")
码, 输出 = git(我的, "switch", "main")
记("git switch main", 码, 输出)
码, 输出 = git(我的, "fetch", "upstream")
记("git fetch upstream", 码, 输出)
状态_落后1 = 记三指针("PR 合并后：本地落后 1")
码, 输出 = git(我的, "merge", "--ff-only", "upstream/main")
记("git merge --ff-only upstream/main", 码, 输出)
码, 输出 = git(我的, "push", "origin", "main")
记("git push origin main", 码, 输出)
最终 = 记三指针("最终：三处一致")

# ---------- 证据 ----------
结果 = {
    "远程列表": [美化(x) for x in 远程列表],
    "fork与上游同源": 初始["三处一致"],
    "fork引用": [美化(x) for x in fork引用],
    "fork无钩子": not [x for x in fork钩子 if not x.endswith(".sample")],
    "初始三指针": 初始,
    "上游前进后": {"上游头": 上游头2, "上游日志": 上游日志2},
    "fetch后状态": 状态_落后2,
    "静默_fetch后status": 静默_fetch后status,
    "落后计数": int(落后计数),
    "分叉状态": 状态_分叉,
    "分叉裸拉": {"退出码": 码裸拉, "输出": 美化(输出裸拉)},
    "rebase前后": {"前": 本地提交前, "后": 本地提交后},
    "普通推送被拒": {"退出码": 码推, "输出": 美化(输出推)},
    "直推上游被拒": {"退出码": 码拒, "输出": 美化(输出拒)},
    "PR": {"分支": "feature/导出", "提交": PR提交, "上游PR引用": 上游PR引用,
           "合并提交": 合并提交, "合并标题": 合并标题, "合并父": [x[:7] for x in 合并父],
           "合并父数": len(合并父), "CI输出": CI输出},
    "PR合并后状态": 状态_落后1,
    "最终三指针": 最终,
    "最终main日志": 日志(我的, "main", 10),
    "步骤": 步骤,
    "三指针轨迹": 三指针轨迹,
}
写证据("Fork流程45.json", 结果)
标记完成("day45_fork.py")
标题("第 1 站完成")
