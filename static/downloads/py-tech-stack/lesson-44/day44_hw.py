# -*- coding: utf-8 -*-
"""第 44 课今日作业：在 code/git作业44/ 里独立走一遍「PR + 分支保护 + 标签发布 + 补丁分支」。

作业远程44.git（裸仓库 + 同一份 protect44.py 钩子）｜作业仓库44（学员）｜作业机器人44（PR机器人）
任务链：v1.0.0 → PR#1 最长留言（v1.1.0）→ PR#2 最短留言（落后 main → rebase 冲突解 版本.txt → v1.2.0）
→ PR#3 修复空列表（main）→ release/1.1 摘樱桃 + v1.1.1。
产出：作业结果44.json、作业日志44.md。
"""
import json
import os
import subprocess
import sys

from day44_common import (写文件, 写证据, 建远程, 配置身份, 标题, 清空目录, 本目录, 初始提交, 读文件,
                        短, git, 美化)
from day44_tool import PR机器人, PR错误

作业目录 = os.path.join(本目录, "git作业44")
作业远程 = os.path.join(作业目录, "作业远程44.git")
仓库 = os.path.join(作业目录, "作业仓库44")
机器人仓 = os.path.join(作业目录, "作业机器人44")
记录夹 = os.path.join(作业目录, "pr记录")


def 跑脚本(目录, 文件名):
    环境 = os.environ.copy()
    环境["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, 文件名], cwd=目录, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=环境)
    return r.returncode, (r.stdout + r.stderr).strip()


标题("今日作业：独立走一遍 PR + 标签发布")
清空目录(作业目录)
os.makedirs(作业目录)
建远程(作业目录, "作业远程44.git")
git(作业目录, "clone", "-c", "core.autocrlf=false", "作业远程44.git", "作业仓库44")
配置身份(仓库)
git(仓库, "remote", "set-url", "origin", "../作业远程44.git")
初始提交(仓库, 分钟=1)
git(仓库, "push", "-u", "origin", "main", 时间=1)
git(仓库, "tag", "-a", "v1.0.0", "-m", "作业起点 v1.0.0", 时间=1)
git(仓库, "push", "origin", "v1.0.0", 时间=1)
git(作业目录, "clone", "-c", "core.autocrlf=false", "作业远程44.git", "作业机器人44")
配置身份(机器人仓, "PR机器人", "pr-bot@example.local")
git(机器人仓, "remote", "set-url", "origin", "../作业远程44.git")
机器人 = PR机器人(远程=作业远程, 工作区=机器人仓, 记录路径=记录夹, 源仓库=仓库)

指纹 = {}
日志 = ["# 作业日志（第 44 课）", ""]
日志.append("- v1.0.0 起点提交：%s" % 短(仓库, "v1.0.0^{commit}"))
指纹["v1.0.0"] = 短(仓库, "v1.0.0^{commit}")

# ============ 作业 1：PR #1 最长留言 → v1.1.0 ============
print("\n--- 作业 1：feature/最长留言 → PR #1 → 合并 → v1.1.0")
git(仓库, "switch", "-c", "feature/最长留言")
代码 = 读文件(仓库, "留言工具.py").replace('''

if __name__ == "__main__":''', '''

def 最长留言(留言):
    """返回最长的一条留言；空列表返回空字符串。"""
    return max(留言, key=len) if 留言 else ""


if __name__ == "__main__":''')
写文件(仓库, "留言工具.py", 代码)
测试 = 读文件(仓库, "test_留言工具.py").replace(
    "from 留言工具 import 平均字数, 提及数", "from 留言工具 import 平均字数, 提及数, 最长留言").replace(
    "\n\nif __name__", '''

    def test_最长留言(self):
        self.assertEqual(最长留言(["好", "快递太慢了"]), "快递太慢了")
''' + "\n\nif __name__")
写文件(仓库, "test_留言工具.py", 测试)
写文件(仓库, "版本.txt", "1.1.0\n")
写文件(仓库, "CHANGELOG.md", 读文件(仓库, "CHANGELOG.md").replace(
    "# 变更日志\n\n", "# 变更日志\n\n## v1.1.0（2026-12-23）\n- 新增 最长留言(留言)\n\n"))
_, 提交输出 = git(仓库, "commit", "-am", "feat: 增加最长留言函数并升版本到 1.1.0", 时间=71)
print(提交输出)
_, 推送输出 = git(仓库, "push", "-u", "origin", "feature/最长留言", 时间=71)
机器人.提PR(1, "增加最长留言函数", "学员", "feature/最长留言", 时间=72)
机器人.评审(1, "老李", "通过", "最长留言实现简洁，测试到位，LGTM", 时间=73)
检查1 = 机器人.检查(1, 时间=74)
合并1 = 机器人.合并(1, 时间=75)
print("PR #1 CI：%s ｜ 合并提交：%s" % (检查1["摘要"], 合并1))
git(仓库, "switch", "main")
git(仓库, "pull", "--no-rebase", "origin", "main")
git(仓库, "tag", "-a", "v1.1.0", "-m", "发布 v1.1.0：新增最长留言", 时间=76)
_, 推标签 = git(仓库, "push", "origin", "v1.1.0", 时间=76)
print("v1.1.0 →", 短(仓库, "v1.1.0^{commit}"), "｜", 推标签.splitlines()[0])
指纹.update({"PR1提交": 机器人.查看(1)["提交"], "PR1合并": 合并1, "v1.1.0": 短(仓库, "v1.1.0^{commit}"), "PR1_CI": 检查1["摘要"]})
日志.append("- PR #1（最长留言）：提交 %s → 合并 %s，CI %s，打标签 v1.1.0 → %s" % (
    指纹["PR1提交"], 合并1, 检查1["摘要"], 指纹["v1.1.0"]))

# ============ 作业 2：PR #2 最短留言（落后 → rebase 冲突 → v1.2.0） ============
print("\n--- 作业 2：feature/最短留言（从 v1.0.0 开出）→ 落后 main → rebase 冲突 → v1.2.0")
git(仓库, "switch", "-c", "feature/最短留言", "v1.0.0", 时间=77)
写文件(仓库, "统计.py", '''# -*- coding: utf-8 -*-
"""统计模块：找出最短的一条留言。"""


def 最短留言(留言):
    """返回最短的一条留言；空列表返回空字符串。"""
    return min(留言, key=len) if 留言 else ""
''')
写文件(仓库, "test_统计.py", '''# -*- coding: utf-8 -*-
"""统计模块的单元测试。"""
import unittest

from 统计 import 最短留言


class 统计测试(unittest.TestCase):
    def test_最短留言(self):
        self.assertEqual(最短留言(["包装很好", "还行吧"]), "还行吧")

    def test_空列表(self):
        self.assertEqual(最短留言([]), "")


if __name__ == "__main__":
    unittest.main()
''')
写文件(仓库, "版本.txt", "1.2.0\n")
git(仓库, "add", ".")
_, 提交输出 = git(仓库, "commit", "-m", "feat: 新增统计模块（最短留言）并升版本到 1.2.0", 时间=77)
print(提交输出)
_, 推送输出 = git(仓库, "push", "-u", "origin", "feature/最短留言", 时间=77)
机器人.提PR(2, "新增最短留言统计模块", "学员", "feature/最短留言", 时间=78)
机器人.评审(2, "老李", "通过", "新模块独立，LGTM", 时间=79)
检查2a = 机器人.检查(2, 时间=80)
拒1 = None
try:
    机器人.合并(2, 时间=80)
except PR错误 as e:
    拒1 = str(e)
    print("PR错误：", 拒1)
_, 变基输出 = git(仓库, "rebase", "origin/main", 时间=81, 允许失败=True)
print(变基输出.splitlines()[0] if 变基输出 else "")
_, 冲突状态 = git(仓库, "status", "--short")
冲突行 = [x for x in 冲突状态.splitlines() if x.startswith("UU ")]
冲突摘要 = 冲突行[0] if 冲突行 else 冲突状态.strip()
print("冲突状态：", 冲突摘要)
冲突标记 = 读文件(仓库, "版本.txt")
写文件(仓库, "版本.txt", "1.2.0\n")
git(仓库, "add", "版本.txt")
_, 继续输出 = git(仓库, "rebase", "--continue", 时间=81, 额外环境={"GIT_EDITOR": "true"})
print("rebase --continue：", 继续输出.splitlines()[-1])
_, 强推1 = git(仓库, "push", "--force-with-lease", "origin", "feature/最短留言", 时间=82)
_, 强推2 = git(仓库, "push", "--force", "origin", "HEAD:refs/pull/2/head", 时间=82)
变了 = 机器人.刷新PR(2, 时间=82)
print("刷新PR 提交变化：", 变了, "｜ 状态：", 机器人.查看(2)["状态"], "｜ 提交：", 机器人.查看(2)["提交"])
机器人.评审(2, "老李", "通过", "rebase 后版本号 1.2.0 正确，LGTM", 时间=83)
检查2 = 机器人.检查(2, 时间=84)
合并2 = 机器人.合并(2, 时间=85)
print("PR #2 CI：%s ｜ 合并提交：%s" % (检查2["摘要"], 合并2))
git(仓库, "switch", "main")
git(仓库, "pull", "--no-rebase", "origin", "main")
git(仓库, "tag", "-a", "v1.2.0", "-m", "发布 v1.2.0：新增最短留言统计模块", 时间=86)
git(仓库, "push", "origin", "v1.2.0", 时间=86)
指纹.update({"PR2提交": 机器人.查看(2)["提交"], "PR2合并": 合并2, "v1.2.0": 短(仓库, "v1.2.0^{commit}"),
           "PR2_CI": 检查2["摘要"], "PR2_初检": 检查2a["摘要"], "落后拒因": 拒1, "冲突状态": 冲突摘要})
日志.append("- PR #2（最短留言）：首次合并被拒「%s」→ rebase 冲突（%s）→ 解冲突 → 合并 %s，CI %s，打标签 v1.2.0 → %s" % (
    拒1, 冲突摘要, 合并2, 检查2["摘要"], 指纹["v1.2.0"]))

# ============ 作业 3：PR #3 修复空列表 → main；release/1.1 摘樱桃 → v1.1.1 ============
print("\n--- 作业 3：feature/空列表修复 → PR #3；release/1.1 摘樱桃 → v1.1.1")
git(仓库, "switch", "-c", "feature/空列表修复", 时间=87)
代码 = 读文件(仓库, "留言工具.py")
旧块 = '''def 最长留言(留言):
    """返回最长的一条留言；空列表返回空字符串。"""
    return max(留言, key=len) if 留言 else ""
'''
新块 = '''def 最长留言(留言):
    """返回最长的一条留言；空列表返回空字符串（显式判断，避免 max() 抛 ValueError）。"""
    if not 留言:
        return ""
    return max(留言, key=len)
'''
assert 旧块 in 代码
写文件(仓库, "留言工具.py", 代码.replace(旧块, 新块))
测试 = 读文件(仓库, "test_留言工具.py").replace("\n\nif __name__", '''

    def test_最长留言空列表(self):
        self.assertEqual(最长留言([]), "")
''' + "\n\nif __name__")
写文件(仓库, "test_留言工具.py", 测试)
_, 提交输出 = git(仓库, "commit", "-am", "fix: 最长留言显式处理空列表", 时间=87)
print(提交输出)
_, 推送输出 = git(仓库, "push", "-u", "origin", "feature/空列表修复", 时间=87)
机器人.提PR(3, "修复最长留言空列表", "学员", "feature/空列表修复", 时间=88)
机器人.评审(3, "老李", "通过", "空列表保护必要，LGTM", 时间=89)
检查3 = 机器人.检查(3, 时间=90)
合并3 = 机器人.合并(3, 时间=91)
修复提交 = 机器人.查看(3)["提交"]
print("PR #3 CI：%s ｜ 合并提交：%s ｜ 补丁提交：%s" % (检查3["摘要"], 合并3, 修复提交))
git(仓库, "switch", "main")
git(仓库, "pull", "--no-rebase", "origin", "main")
_, 运行main = 跑脚本(仓库, "留言工具.py")
print("main 上运行 留言工具.py：", 运行main.replace(chr(10), " ｜ "))
_, describe主 = git(仓库, "describe", "--tags", "main")

git(仓库, "switch", "-c", "release/1.1", "v1.1.0", 时间=92)
_, 摘输出 = git(仓库, "cherry-pick", 修复提交, 时间=93)
摘后 = 短(仓库)
写文件(仓库, "版本.txt", "1.1.1\n")
git(仓库, "commit", "-am", "chore: 发布 v1.1.1（补丁版）", 时间=94)
git(仓库, "tag", "-a", "v1.1.1", "-m", "发布 v1.1.1：修复最长留言空列表", 时间=94)
git(仓库, "push", "-u", "origin", "release/1.1", 时间=94)
_, 推补丁标签 = git(仓库, "push", "origin", "v1.1.1", 时间=94)
_, describe发 = git(仓库, "describe", "--tags", "release/1.1")
_, 摘查 = git(仓库, "cherry", "-v", "main", "release/1.1")
git(仓库, "switch", "main")
指纹.update({"PR3提交": 修复提交, "PR3合并": 合并3, "PR3_CI": 检查3["摘要"], "摘后提交": 摘后,
           "v1.1.1": 短(仓库, "v1.1.1^{commit}"), "describe主": describe主, "describe发": describe发,
           "运行main": 运行main.splitlines()})
日志.append("- PR #3（修复空列表）：提交 %s → 合并 %s，CI %s" % (修复提交, 合并3, 检查3["摘要"]))
日志.append("- release/1.1（从 v1.1.0 开出）cherry-pick %s → %s；打 v1.1.1 → %s；git cherry：%s" % (
    修复提交, 摘后, 指纹["v1.1.1"], 摘查.strip().split()[0]))
日志.append("- describe：main → %s；release/1.1 → %s" % (describe主, describe发))
日志.append("")
日志.append("## 指纹清单")
for k, v in 指纹.items():
    if isinstance(v, str) and len(v) <= 12:
        日志.append("- %s：%s" % (k, v))
日志文本 = "\n".join(日志) + "\n"
with open(os.path.join(本目录, "作业日志44.md"), "w", encoding="utf-8") as f:
    f.write(日志文本)
写证据("作业结果44.json", {"指纹": 指纹, "日志": 日志文本, "PR": 机器人.清单()})
print("\n作业完成：")
for k, v in 指纹.items():
    if isinstance(v, str) and len(v) <= 12:
        print("  %s = %s" % (k, v))
print("作业日志44.md：", len(日志文本), "字符 /", len(日志文本.splitlines()), "行")
