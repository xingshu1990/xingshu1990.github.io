# -*- coding: utf-8 -*-
"""第 44 课 第 2 站：走一遍完整的 Pull Request——开分支、提 PR、评审、CI、合并。

PR #1（feature/导出）正常合并；PR #2（feature/错误改动）CI 红灯被拦下后关闭。
结果写入 PR流程44.json。
"""
import os
import subprocess
import sys

from day44_common import (写文件, 写证据, 学员仓库, 导出函数, 导出测试, 标题, 确保到, 读文件,
                        评审名, 美化, 短, git, 标记完成)
from day44_tool import PR机器人, PR错误


def 跑脚本(仓库, 文件名):
    环境 = os.environ.copy()
    环境["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, 文件名], cwd=仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=环境)
    return r.returncode, (r.stdout + r.stderr).strip()


确保到("day44_pr.py")
标题("第 2 站：Pull Request 最小闭环")
机器人 = PR机器人()
证据 = {"拒因": []}
repo = 学员仓库

# ============ PR #1：feature/导出 ============
print("\n--- ① 开分支 feature/导出，改 5 个文件，提交")
git(repo, "switch", "-c", "feature/导出")
代码 = 读文件(repo, "留言工具.py").replace("\n\nif __name__", 导出函数 + "\n\nif __name__")
写文件(repo, "留言工具.py", 代码)
测试 = 读文件(repo, "test_留言工具.py")
测试 = 测试.replace("from 留言工具 import 平均字数, 提及数", "from 留言工具 import 平均字数, 提及数, 导出文本")
测试 = 测试.replace("\n\nif __name__", 导出测试 + "\n\nif __name__")
写文件(repo, "test_留言工具.py", 测试)
说明 = 读文件(repo, "README.md").replace("- 提及数(留言, 词)\n", "- 提及数(留言, 词)\n- 导出文本(留言)\n")
写文件(repo, "README.md", 说明)
日志 = 读文件(repo, "CHANGELOG.md").replace("# 变更日志\n\n", "# 变更日志\n\n## v1.1.0（2026-12-23）\n- 新增 导出文本(留言)\n\n")
写文件(repo, "CHANGELOG.md", 日志)
写文件(repo, "版本.txt", "1.1.0\n")
_, 提交输出 = git(repo, "commit", "-am", "feat: 增加导出文本函数并升版本到 1.1.0", 时间=10)
print(提交输出)
_, 推送输出 = git(repo, "push", "-u", "origin", "feature/导出", 时间=10)
print(美化(推送输出))
_, 分支状态 = git(repo, "log", "--oneline", "--graph", "-3")
print(分支状态)

print("\n--- ② 提 PR #1：把 feature/导出 推到 refs/pull/1/head")
记录1, 提PR输出 = 机器人.提PR(1, "增加导出文本函数", "学员", "feature/导出", 时间=11)
print(美化(提PR输出))
print("PR #%d 状态：%s ｜ 提交：%s" % (记录1["编号"], 记录1["状态"], 记录1["提交"]))
_, PR引用 = git(repo, "ls-remote", "origin", "refs/pull/*")
print("远程 PR 引用：", PR引用.replace("\t", " "))

print("\n--- ③ 还没评审就点合并（第 1 道闸门拦下）")
try:
    机器人.合并(1, 时间=12)
except PR错误 as e:
    证据["拒因"].append({"场景": "0 票就合并", "原因": str(e)})
    print("PR错误：", e)

print("\n--- ④ 作者给自己点通过（无效票，第 1 道闸门仍拦）")
有效 = 机器人.评审(1, "学员", "通过", "我自己写的，没问题", 时间=12)
print("有效票？", 有效)
try:
    机器人.合并(1, 时间=12)
except PR错误 as e:
    证据["拒因"].append({"场景": "作者自评后合并", "原因": str(e)})
    print("PR错误：", e)

print("\n--- ⑤ 老李评审通过（有效票 1 张）")
有效 = 机器人.评审(1, 评审名, "通过", "导出逻辑清晰，测试齐全，LGTM", 时间=13)
print("有效票？", 有效)

print("\n--- ⑥ CI 检查：检出 PR 提交跑单元测试")
检查 = 机器人.检查(1, 时间=14)
print("CI：", 检查)

print("\n--- ⑦ 合并 PR #1")
合并提交 = 机器人.合并(1, 时间=15)
记录1 = 机器人.查看(1)
print("合并提交：", 合并提交)
print(记录1.get("合并推送", ""))
print(记录1.get("删除源分支", ""))

print("\n--- ⑧ 学员回到 main 拉取结果并运行")
git(repo, "switch", "main")
_, 拉取输出 = git(repo, "pull", "--no-rebase", "origin", "main")
print(美化(拉取输出))
码, 运行输出 = 跑脚本(repo, "留言工具.py")
print("运行 留言工具.py（退出码 %d）：" % 码)
print(运行输出)
_, 图 = git(repo, "log", "--oneline", "--graph", "-4")
print(图)
证据["PR1"] = {"提交": 记录1["提交"], "合并提交": 合并提交, "CI": 检查["摘要"], "拉取": 美化(拉取输出), "运行输出": 运行输出.splitlines()}

# ============ PR #2：feature/错误改动（CI 红灯） ============
print("\n--- ⑨ PR #2：一条写错的断言，CI 红灯")
git(repo, "switch", "-c", "feature/错误改动")
测试 = 读文件(repo, "test_留言工具.py")
错测试 = '''

    def test_故意写错(self):
        self.assertEqual(提及数(self.样本, "退款"), 99)
'''
写文件(repo, "test_留言工具.py", 测试.replace("\n\nif __name__", 错测试 + "\n\nif __name__"))
_, 提交输出 = git(repo, "commit", "-am", "test: 补一条提及数测试（断言写错）", 时间=20)
print(提交输出)
_, 推送输出 = git(repo, "push", "-u", "origin", "feature/错误改动", 时间=20)
print(美化(推送输出))
机器人.提PR(2, "补一条提及数测试", "学员", "feature/错误改动", 时间=21)
机器人.评审(2, 评审名, "通过", "测试思路可以，等 CI 结果", 时间=22)
检查2 = 机器人.检查(2, 时间=23)
print("CI：", 检查2)
try:
    机器人.合并(2, 时间=24)
except PR错误 as e:
    证据["拒因"].append({"场景": "CI 红灯合并", "原因": str(e)})
    print("PR错误：", e)
记录2 = 机器人.关闭(2, "CI 红灯，关闭后新开分支重写", )
git(repo, "push", "origin", "--delete", "feature/错误改动", 时间=25)
git(repo, "switch", "main")
git(repo, "branch", "-D", "feature/错误改动")
git(repo, "reset", "--hard", "origin/main")
print("PR #2 状态：", 记录2["状态"], "｜ 提交：", 记录2["提交"])
证据["PR2"] = {"提交": 记录2["提交"], "CI": 检查2["摘要"], "状态": 记录2["状态"]}
证据["main"] = 短(repo, "main")
写证据("PR流程44.json", 证据)
print("\nPR #1 合并提交：", 合并提交, "｜ PR #2：", 记录2["状态"], "｜ main：", 证据["main"])
标记完成("day44_pr.py")
