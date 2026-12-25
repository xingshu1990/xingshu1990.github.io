# -*- coding: utf-8 -*-
"""第 44 课 第 5 站：补丁发布——用 cherry-pick 把 main 上的一个修复摘到 release/1.2 分支，发 v1.2.1。

PR #4（fix: 空列表除零）合进 main → 从 v1.2.0 开 release/1.2 → cherry-pick 这个修复提交 →
升 版本.txt 到 1.2.1 → 打 v1.2.1 附注标签 → 推分支与标签。顺带看 cherry-pick 合并提交的报错。
结果写入 摘樱桃44.json。
"""
import os
import subprocess
import sys

from day44_common import (写文件, 写证据, 学员仓库, 评审名, 标题, 确保到, 美化, 读文件, 短, git, 标记完成)
from day44_tool import PR机器人, PR错误

确保到("day44_cherry.py")
标题("第 5 站：cherry-pick——把 main 上的修复摘到发布分支")
机器人 = PR机器人()
repo = 学员仓库
证据 = {"拒因": []}

print("\n--- ① PR #4：fix 空列表除零")
git(repo, "switch", "-c", "feature/空列表修复")
代码 = 读文件(repo, "留言工具.py")
旧块 = '''def 平均字数(留言):
    """返回平均每条留言多少个字，保留两位小数。"""
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)
'''
新块 = '''def 平均字数(留言):
    """返回平均每条留言多少个字，保留两位小数；空列表返回 0.0。"""
    if not 留言:
        return 0.0
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)
'''
assert 旧块 in 代码
写文件(repo, "留言工具.py", 代码.replace(旧块, 新块))
测试 = 读文件(repo, "test_留言工具.py")
加测试 = '''

    def test_空列表返回零(self):
        self.assertEqual(平均字数([]), 0.0)
'''
写文件(repo, "test_留言工具.py", 测试.replace("\n\nif __name__", 加测试 + "\n\nif __name__"))
_, 提交输出 = git(repo, "commit", "-am", "fix: 平均字数对空列表返回 0.0，避免除零", 时间=60)
print(提交输出)
_, 推送输出 = git(repo, "push", "-u", "origin", "feature/空列表修复", 时间=60)
print(美化(推送输出))
记录, _ = 机器人.提PR(4, "修复空列表除零", "学员", "feature/空列表修复", 时间=61)
机器人.评审(4, 评审名, "通过", "空列表保护必要，测试到位，LGTM", 时间=62)
检查4 = 机器人.检查(4, 时间=63)
print("CI：", 检查4)
合并4 = 机器人.合并(4, 时间=64)
修复提交 = 机器人.查看(4)["提交"]
print("PR #4 合并提交：", 合并4, "｜ 补丁提交（feature 分支上那个非合并提交）：", 修复提交)

print("\n--- ② 学员回 main 拉取，验证修复")
git(repo, "switch", "main")
_, 拉取输出 = git(repo, "pull", "--no-rebase", "origin", "main")
print(美化(拉取输出))
环境 = os.environ.copy()
环境["PYTHONIOENCODING"] = "utf-8"
r = subprocess.run([sys.executable, "-c", "from 留言工具 import 平均字数; print('空列表平均字数：', 平均字数([]))"],
                   cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", env=环境)
运行输出 = (r.stdout + r.stderr).strip()
print(运行输出)

print("\n--- ③ 从 v1.2.0 开出维护分支 release/1.2，把修复摘过来")
git(repo, "switch", "-c", "release/1.2", "v1.2.0", 时间=65)
_, 摘输出 = git(repo, "cherry-pick", 修复提交, 时间=66)
print(摘输出)
_, 日志 = git(repo, "log", "--oneline", "-3")
print(日志)
摘后提交 = 短(repo)
print("main 上的修复提交：", 修复提交, "→ release/1.2 上的新提交：", 摘后提交)
_, 摘查 = git(repo, "cherry", "-v", "main", "release/1.2")
print("git cherry -v main release/1.2：")
print(摘查)

print("\n--- ④ 补丁版本：版本.txt → 1.2.1，打 v1.2.1 并推送分支与标签")
写文件(repo, "版本.txt", "1.2.1\n")
_, 提交输出 = git(repo, "commit", "-am", "chore: 发布 v1.2.1（补丁版）", 时间=67)
print(提交输出)
_, 标签输出 = git(repo, "tag", "-a", "v1.2.1", "-m", "发布 v1.2.1：修复空列表除零（cherry-pick 自 main）", 时间=67)
_, 推分支 = git(repo, "push", "-u", "origin", "release/1.2", 时间=67)
print(美化(推分支))
_, 推标签 = git(repo, "push", "origin", "v1.2.1", 时间=67)
print(美化(推标签))
_, describe发布 = git(repo, "describe", "--tags", "release/1.2")
print("git describe --tags release/1.2：", describe发布)

print("\n--- ⑤ 对照：main 还没打补丁版标签，describe 显示「v1.2.0 之后 1 个提交」")
git(repo, "switch", "main")
_, describe主线 = git(repo, "describe", "--tags", "main")
print("git describe --tags main：", describe主线)
_, 类型 = git(repo, "cat-file", "-t", "v1.2.1")
print("v1.2.1 对象类型：", 类型)

print("\n--- ⑥ 坑：对合并提交直接 cherry-pick")
rc, 错输出 = git(repo, "cherry-pick", 合并4, 允许失败=True)
print("退出码 %d：" % rc)
print(错输出)
证据["拒因"].append({"场景": "cherry-pick 合并提交", "退出码": rc, "输出": 错输出})
_, 状态 = git(repo, "status", "--short")
print("此时 status：", "（干净，说明命令根本没开始摘）" if not 状态.strip() else 状态)

证据.update({
    "修复提交": 修复提交, "摘后提交": 摘后提交, "运行输出": 运行输出,
    "cherry查": 摘查, "describe发布": describe发布, "describe主线": describe主线,
    "标签类型": 类型, "日志": 日志.splitlines(), "推分支": 美化(推分支), "推标签": 美化(推标签),
})
写证据("摘樱桃44.json", 证据)
print("\nmain 修复 %s → release/1.2 摘后 %s ｜ describe main=%s ｜ describe release/1.2=%s" % (
    修复提交, 摘后提交, describe主线, describe发布))
标记完成("day44_cherry.py")
