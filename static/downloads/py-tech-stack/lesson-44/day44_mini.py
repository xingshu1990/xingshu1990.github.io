# -*- coding: utf-8 -*-
"""第 44 课最小可验证闭环（单文件、自包含、可直接 python day44_mini.py 运行）。

它把本课最核心的一条链走通：
    装钩子 → 首次推 main → 打 v1.0.0 附注标签 → 直接推 main 被拒 → 开 feature 分支 → 提 PR（refs/pull/1/head）
    → 0 票合并被拒 → 老李评审通过 → CI 跑单元测试 → 合并（Merge PR #1）→ 推 main → 打 v1.1.0 标签
目录：code/git迷你44/（每次运行重建，不影响其他演示目录）。
"""
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
根 = os.path.join(本目录, "git迷你44")
远程 = os.path.join(根, "远程44.git")
本地 = os.path.join(根, "学员44")
零 = "0" * 40

# ---------- 1. 远程钩子：main 只收 PR 合并提交，标签只收 v主.次.修 的附注标签 ----------
钩子 = '''# -*- coding: utf-8 -*-
import re, subprocess, sys
def 跑(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()
def 拒(原因):
    print("分支保护拒绝：" + 原因); sys.exit(1)
零 = "0" * 40
for 行 in sys.stdin:
    旧, 新, 引用 = 行.split()                     # 一次推送的每个引用占一行：旧指纹 新指纹 引用名
    if 引用 == "refs/heads/main":                # 受保护分支 main
        if 新 == 零: 拒("受保护分支 main 禁止删除")
        if 旧 != 零:
            if 跑("merge-base", "--is-ancestor", 旧, 新)[0] != 0: 拒("受保护分支 main 禁止强推或回退（非快进）")
            父, 标题 = 跑("log", "-1", "--format=%P|%s", 新)[1].split("|", 1)
            号 = re.match(r"Merge PR #(\\d+): ", 标题)
            if len(父.split()) != 2 or not 号: 拒("main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...）：" + 标题)
            if 跑("rev-parse", "refs/pull/%s/head" % 号.group(1))[1] != 父.split()[1]: 拒("第二个父必须是 refs/pull/N/head")
    elif 引用.startswith("refs/tags/"):          # 发布标签
        名 = 引用[10:]
        if 新 == 零: 拒("发布标签禁止删除：" + 名)
        if 旧 != 零: 拒("标签不可变，已存在禁止覆盖：" + 名)
        if not re.fullmatch(r"v\\d+\\.\\d+\\.\\d+", 名): 拒("标签名必须形如 v主.次.修：" + 名)
        if 跑("cat-file", "-t", 新)[1] != "tag": 拒("发布标签必须是附注标签（git tag -a）：" + 名)
'''


def 跑(仓库, *参数, 允许失败=False):
    """在指定仓库执行 git 命令，返回 (退出码, 输出)；固定 utf-8 编码。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["PYTHONIOENCODING"] = "utf-8"
    环境["GIT_AUTHOR_DATE"] = 环境["GIT_COMMITTER_DATE"] = "2026-12-23T09:00:00+08:00"   # 固定时间 → 指纹可复现
    r = subprocess.run(["git", "--no-pager", "-C", 仓库, *参数], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=环境)
    输出 = "\n".join(l.rstrip() for l in (r.stdout + r.stderr).replace("\r", "").splitlines()).strip()
    if r.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败：%s\n%s" % (" ".join(参数), 输出))
    return r.returncode, 输出


def 写(仓库, 名, 内容):
    路径 = os.path.join(仓库, 名)
    with open(路径, "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)


def 步骤(标题):
    print("\n== " + 标题 + " ==")


# ---------- 2. 重建目录：裸仓库 + 钩子 + 学员仓库 ----------
if os.path.exists(根):
    shutil.rmtree(根)                               # 只清本脚本自己的演示目录
os.makedirs(根)
跑(根, "init", "--bare", "-b", "main", "远程44.git")
os.makedirs(os.path.join(远程, "hooks"), exist_ok=True)
with open(os.path.join(远程, "hooks", "protect44.py"), "w", encoding="utf-8", newline="\n") as f:
    f.write(钩子)
with open(os.path.join(远程, "hooks", "pre-receive"), "w", encoding="utf-8", newline="\n") as f:
    f.write('#!/bin/sh\nexec python "$(dirname "$0")/protect44.py"\n')

跑(根, "clone", "-c", "core.autocrlf=false", "远程44.git", "学员44")
跑(本地, "config", "user.name", "学员")
跑(本地, "config", "user.email", "student@example.local")
跑(本地, "config", "core.autocrlf", "false")
跑(本地, "remote", "set-url", "origin", "../远程44.git")

# ---------- 3. 起点：v1.0.0 初始提交 + 首次推 main（旧指纹全 0，放行）+ 打 v1.0.0 附注标签 ----------
步骤("① 初始提交 v1.0.0，首次推 main，打附注标签 v1.0.0")
写(本地, "版本.txt", "1.0.0\n")
写(本地, "留言工具.py", '''def 平均字数(留言):
    """返回平均每条留言多少个字，保留两位小数。"""
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)
''')
写(本地, "test_留言工具.py", '''import unittest
from 留言工具 import 平均字数


class 测试(unittest.TestCase):
    def test_平均字数(self):
        self.assertEqual(平均字数(["快递太慢了", "包装很好"]), 4.5)


if __name__ == "__main__":
    unittest.main()
''')
跑(本地, "add", ".")
跑(本地, "commit", "-m", "v1.0.0：留言小助手初始版")
print(跑(本地, "push", "-u", "origin", "main")[1])
跑(本地, "tag", "-a", "v1.0.0", "-m", "发布 v1.0.0：平均字数")
print(跑(本地, "push", "origin", "v1.0.0")[1])

# ---------- 4. 直接推 main：被钩子拒绝 ----------
步骤("② 直接在 main 上改一行并推送 → 被分支保护拒绝")
写(本地, "版本.txt", "1.0.0\n# 直接改 main\n")
跑(本地, "commit", "-am", "hotfix: 直接改 main")
码, 输出 = 跑(本地, "push", "origin", "main", 允许失败=True)
print("退出码 %d\n%s" % (码, 输出))
跑(本地, "reset", "--hard", "origin/main")          # 放弃这次直接提交，回到远程 main

# ---------- 5. 开 feature 分支，提 PR：推到 refs/pull/1/head ----------
步骤("③ 开 feature/导出 分支并提 PR（推 refs/pull/1/head）")
跑(本地, "switch", "-c", "feature/导出")
写(本地, "留言工具.py", open(os.path.join(本地, "留言工具.py"), encoding="utf-8").read() + '''

def 导出文本(留言):
    """把留言导出成一行一条的文本。"""
    return "\\n".join("· " + x for x in 留言)
''')
写(本地, "test_留言工具.py", open(os.path.join(本地, "test_留言工具.py"), encoding="utf-8").read().replace(
    "from 留言工具 import 平均字数", "from 留言工具 import 平均字数, 导出文本").replace(
    "\n\nif __name__", '''

    def test_导出文本(self):
        self.assertEqual(导出文本(["好评", "差评"]), "· 好评\\n· 差评")
''' + "\n\nif __name__"))
写(本地, "版本.txt", "1.1.0\n")
跑(本地, "commit", "-am", "feat: 增加导出文本函数并升版本到 1.1.0")
print(跑(本地, "push", "-u", "origin", "feature/导出")[1])
print(跑(本地, "push", "origin", "HEAD:refs/pull/1/head")[1])
PR头 = 跑(本地, "rev-parse", "--short", "refs/pull/1/head")[1] if False else 跑(本地, "ls-remote", "origin", "refs/pull/1/head")[1].split()[0][:7]
print("PR #1 指向提交：", PR头)

# ---------- 6. PR 机器人在独立克隆里合并：四道闸门 ----------
步骤("④ PR 机器人：0 票 → 拒；作者自评 → 拒；老李通过 + CI OK → 合并")
机器人 = os.path.join(根, "机器人44")
跑(根, "clone", "-c", "core.autocrlf=false", "远程44.git", "机器人44")
跑(机器人, "config", "user.name", "PR机器人")
跑(机器人, "config", "user.email", "pr-bot@example.local")
跑(机器人, "remote", "set-url", "origin", "../远程44.git")
跑(机器人, "fetch", "origin", "+refs/pull/1/head:refs/remotes/origin/pr/1")

评审 = []                                            # 每张票：{"评审人":..., "有效":...}


def 合并(评审们, ci通过):
    """四道闸门：有非作者通过票 → CI 通过 → 不落后 main → 无冲突。"""
    if not any(x["有效"] for x in 评审们):
        raise RuntimeError("PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）")
    if not ci通过:
        raise RuntimeError("PR #1 的 CI 检查未通过，禁止合并")
    跑(机器人, "fetch", "origin", "--prune")
    跑(机器人, "fetch", "origin", "+refs/pull/1/head:refs/remotes/origin/pr/1")   # --prune 会把不匹配 refspec 的 pr 引用清掉，要重新拉
    if 跑(机器人, "merge-base", "--is-ancestor", "origin/main", "refs/remotes/origin/pr/1", 允许失败=True)[0] != 0:
        raise RuntimeError("PR #1 源分支落后 main，请先 git rebase origin/main 再合并")
    跑(机器人, "switch", "main")
    跑(机器人, "reset", "--hard", "origin/main")
    跑(机器人, "merge", "--no-ff", "--no-edit", "refs/remotes/origin/pr/1", "-m", "Merge PR #1: 增加导出文本函数")
    return 跑(机器人, "push", "origin", "main")[1]


try:
    合并(评审, False)
except RuntimeError as e:
    print("闸门 1 拒绝：", e)
评审.append({"评审人": "学员", "有效": False})          # 作者自评不算
try:
    合并(评审, False)
except RuntimeError as e:
    print("闸门 1 仍拒绝：", e)
评审.append({"评审人": "老李", "有效": True})           # 非作者通过票
跑(机器人, "checkout", "--detach", "--force", "refs/remotes/origin/pr/1")   # CI：干净检出 PR 提交
r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=机器人, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
摘要 = [l for l in (r.stdout + r.stderr).splitlines() if "Ran " in l or l.strip() in ("OK", "FAILED")]
print("CI：", " / ".join(摘要), "｜退出码", r.returncode)
跑(机器人, "switch", "main")
print("合并推送：", 合并(评审, r.returncode == 0))
print("删除远程源分支：", 跑(机器人, "push", "origin", "--delete", "feature/导出", 允许失败=True)[1])

# ---------- 7. 学员拉取结果 + 发布 v1.1.0 ----------
步骤("⑤ 学员回 main 拉取，运行；再打 v1.1.0 附注标签并推送")
跑(本地, "switch", "main")
print(跑(本地, "pull", "--no-rebase", "origin", "main")[1].splitlines()[0])
r = subprocess.run([sys.executable, "-c", "from 留言工具 import 平均字数, 导出文本; print(平均字数(['快递太慢了','包装很好'])); print(导出文本(['好评','差评']))"],
                   cwd=本地, capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
print(r.stdout.strip())
跑(本地, "tag", "-a", "v1.1.0", "-m", "发布 v1.1.0：新增导出文本(留言)")
print(跑(本地, "push", "origin", "v1.1.0")[1])
print("git describe --tags：", 跑(本地, "describe", "--tags")[1])
print("标签对象类型：", 跑(本地, "cat-file", "-t", "v1.1.0")[1], "｜ 标签对象字节：", 跑(本地, "cat-file", "-s", "v1.1.0")[1])
_, 图 = 跑(本地, "log", "--oneline", "--graph", "-5")
print(图)
print("\n闭环完成：钩子拦住直推 → PR 评审 + CI → 合并提交进 main → 附注标签 v1.1.0 发布。")
