# -*- coding: utf-8 -*-
"""第 44 课 第 8 站：13 个坑现场复现（11 个报错 + 2 个静默）。

独立目录 code/git报错44/：报错远程44.git（带同一份保护钩子）+ 报错学员44 + 报错机器人44。
结果写入 报错44.json。
"""
import os
import shutil
import subprocess
import sys

from day44_common import (写文件, 写证据, 建远程, 配置身份, 标题, 确保到, 清空目录, 错误目录, 美化,
                        初始提交, 读文件, 短, git, 标记完成)
from day44_tool import PR机器人, PR错误

确保到("day44_errors.py")
标题("第 8 站：13 个坑现场复现")

清空目录(错误目录)
os.makedirs(错误目录)
报错远程 = 建远程(错误目录, "报错远程44.git")
学员 = os.path.join(错误目录, "报错学员44")
机器人仓 = os.path.join(错误目录, "报错机器人44")
记录夹 = os.path.join(错误目录, "pr记录")
git(错误目录, "clone", "-c", "core.autocrlf=false", "报错远程44.git", "报错学员44")
配置身份(学员)
git(学员, "remote", "set-url", "origin", "../报错远程44.git")
初始提交(学员, 分钟=1)
git(学员, "push", "-u", "origin", "main", 时间=1)
git(学员, "tag", "-a", "v1.0.0", "-m", "发布 v1.0.0：平均字数 + 提及数", 时间=1)
git(学员, "push", "origin", "v1.0.0", 时间=1)
git(错误目录, "clone", "-c", "core.autocrlf=false", "报错远程44.git", "报错机器人44")
配置身份(机器人仓, "PR机器人", "pr-bot@example.local")
git(机器人仓, "remote", "set-url", "origin", "../报错远程44.git")
机器人 = PR机器人(远程=报错远程, 工作区=机器人仓, 记录路径=记录夹, 源仓库=学员)

坑们 = []


def 记(编号, 名称, 类型, 命令, rc, 输出, 关键):
    输出 = chr(10).join(x.rstrip() for x in 美化(输出).splitlines() if x.strip() not in ("", "remote:")).strip()
    坑们.append({"编号": 编号, "名称": 名称, "类型": 类型, "命令": 命令, "退出码": rc,
               "输出": 输出, "关键": 关键})
    print("--- 坑 %s｜%s｜%s｜退出码 %d" % (编号, 名称, 类型, rc))
    print(输出[:600])


# 01 直接推 main
写文件(学员, "版本.txt", "1.0.0\n\n# 直接改 main\n")
git(学员, "commit", "-am", "hotfix: 直接在 main 上改版本说明", 时间=2)
rc, out = git(学员, "push", "origin", "main", 时间=2, 允许失败=True)
记("01", "直接在 main 上提交并推送", "报错", "git push origin main", rc, out,
  "分支保护拒绝：main 只接受 PR 合并提交")
git(学员, "reset", "--hard", "origin/main")

# 02 改写历史强推 main
git(学员, "commit", "--amend", "-m", "v1.0.0：被改写过的初始提交", 时间=3)
rc, out = git(学员, "push", "--force", "origin", "main", 时间=3, 允许失败=True)
记("02", "改写历史后强推 main", "报错", "git push --force origin main", rc, out,
  "分支保护拒绝：受保护分支 main 禁止强推或回退（非快进）")
git(学员, "reset", "--hard", "origin/main")

# 03 删 main
rc, out = git(学员, "push", "origin", "--delete", "main", 时间=4, 允许失败=True)
记("03", "删除受保护的 main", "报错", "git push origin --delete main", rc, out,
  "分支保护拒绝：受保护分支 main 禁止删除")

# 04 轻量标签
git(学员, "tag", "v9.9.9", 时间=4)
rc, out = git(学员, "push", "origin", "v9.9.9", 时间=4, 允许失败=True)
记("04", "推轻量标签（没有 -a）", "报错", "git tag v9.9.9 && git push origin v9.9.9", rc, out,
  "分支保护拒绝：发布标签必须是附注标签（git tag -a），轻量标签被拒：v9.9.9")
git(学员, "tag", "-d", "v9.9.9")

# 05 标签名不合规
git(学员, "tag", "-a", "release-1", "-m", "试验标签", 时间=5)
rc, out = git(学员, "push", "origin", "release-1", 时间=5, 允许失败=True)
记("05", "标签名不合规 release-1", "报错", "git tag -a release-1 -m 试验标签 && git push origin release-1", rc, out,
  "分支保护拒绝：标签名必须形如 v主.次.修（例 v1.2.0）：release-1")
git(学员, "tag", "-d", "release-1")

# 06 覆盖已有标签
git(学员, "tag", "-f", "-a", "v1.0.0", "-m", "偷偷改发布说明", 时间=6)
rc, out = git(学员, "push", "--force", "origin", "v1.0.0", 时间=6, 允许失败=True)
记("06", "覆盖已发布的标签 v1.0.0", "报错", "git tag -f -a v1.0.0 -m 偷偷改发布说明 && git push --force origin v1.0.0", rc, out,
  "分支保护拒绝：标签不可变，已存在禁止覆盖：v1.0.0")
git(学员, "tag", "-d", "v1.0.0")
git(学员, "fetch", "origin", "--tags")

# PR #1：feature/导出
git(学员, "switch", "-c", "feature/导出")
写文件(学员, "README.md", 读文件(学员, "README.md") + "- 导出文本(留言)\n")
写文件(学员, "版本.txt", "1.1.0\n")
git(学员, "commit", "-am", "feat: 增加导出文本函数", 时间=10)
git(学员, "push", "-u", "origin", "feature/导出", 时间=10)
机器人.提PR(1, "增加导出文本函数", "学员", "feature/导出", 时间=11)

# 07 没评审就合并
try:
    机器人.合并(1, 时间=12)
except PR错误 as e:
    记("07", "0 票评审就点合并", "报错", "PR机器人.合并(1)", 1, str(e),
      "PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）")

# 08 作者自评
有效 = 机器人.评审(1, "学员", "通过", "我自己写的没问题", 时间=12)
try:
    机器人.合并(1, 时间=12)
except PR错误 as e:
    记("08", "作者给自己点通过（无效票）", "报错", "PR机器人.评审(1, '学员', '通过') 后 合并(1)", 1,
      "有效票：%s\n%s" % (有效, e), "有效票 False；仍是 0 票有效评审")

# 修复分支：补上正确测试后重新推、重新评、合并
写文件(学员, "test_留言工具.py", 读文件(学员, "test_留言工具.py") + "\n# PR #1 已补测试说明\n")
写文件(学员, "留言工具.py", 读文件(学员, "留言工具.py") + '''

def 导出文本(留言):
    """把留言导出成一行一条的文本。"""
    return chr(10).join("· " + x for x in 留言)
''')
写文件(学员, "test_留言工具.py", 读文件(学员, "test_留言工具.py").replace(
    "from 留言工具 import 平均字数, 提及数", "from 留言工具 import 平均字数, 提及数, 导出文本").replace(
    "\n\nif __name__", '''

    def test_导出文本(self):
        self.assertEqual(导出文本(["好评", "差评"]), "· 好评" + chr(10) + "· 差评")
''' + "\n\nif __name__"))
git(学员, "commit", "-am", "test: 补充导出文本的测试", 时间=13)
git(学员, "push", "origin", "feature/导出", 时间=13)
git(学员, "push", "origin", "HEAD:refs/pull/1/head", 时间=13)
机器人.刷新PR(1, 时间=13)
机器人.评审(1, "老李", "通过", "测试补齐，LGTM", 时间=14)
检查 = 机器人.检查(1, 时间=15)
合并1 = 机器人.合并(1, 时间=16)
print("（铺垫）PR #1 已合并：", 合并1, "｜ CI：", 检查["摘要"])

# 13 静默：机器人已经把合并提交推上 main，学员没先 pull，就在旧 HEAD 上打了 v1.1.0 并推送成功
git(学员, "switch", "main")
git(学员, "fetch", "origin", "--tags")
旧头 = 短(学员, "main")
新头 = 短(学员, "origin/main")
git(学员, "tag", "-a", "v1.1.0", "-m", "发布 v1.1.0：忘了先 pull 就打的标签", 时间=17)
rc, out = git(学员, "push", "origin", "v1.1.0", 时间=17, 允许失败=True)
_, 标签指向 = git(学员, "rev-parse", "--short", "v1.1.0^{commit}")
记("13", "没先 pull，在旧 HEAD 上打标签并推送成功", "静默", "git tag -a v1.1.0 -m ... && git push origin v1.1.0", rc, out,
  "退出码 0，标签指向旧提交 %s，而 origin/main 已经是 %s" % (标签指向, 新头))
git(学员, "pull", "--no-rebase", "origin", "main")

# PR #2：feature/坏测试（CI 红灯）
git(学员, "switch", "-c", "feature/坏测试")
写文件(学员, "test_留言工具.py", 读文件(学员, "test_留言工具.py").replace(
    "\n\nif __name__", '''

    def test_写错的断言(self):
        self.assertEqual(提及数(self.样本, "退款"), 99)
''' + "\n\nif __name__"))
git(学员, "commit", "-am", "test: 新增一条写错的断言", 时间=20)
git(学员, "push", "-u", "origin", "feature/坏测试", 时间=20)
机器人.提PR(2, "补一条提及数测试", "学员", "feature/坏测试", 时间=21)
机器人.评审(2, "老李", "通过", "等 CI 结果", 时间=22)
检查2 = 机器人.检查(2, 时间=23)

# 09 CI 失败仍合并
try:
    机器人.合并(2, 时间=24)
except PR错误 as e:
    记("09", "CI 红灯仍点合并", "报错", "PR机器人.检查(2) 后 合并(2)", 1,
      "CI：%s\n%s" % (检查2["摘要"], e), "PR #2 的 CI 检查未通过（Ran 5 tests → FAILED (failures=1)）")

# 12 静默：推了 feature 分支，PR 的 refs/pull/2/head 没跟着变
写文件(学员, "test_留言工具.py", 读文件(学员, "test_留言工具.py") + "\n# 又补了一行注释\n")
git(学员, "commit", "-am", "docs: 测试文件补一行注释", 时间=25)
rc, out = git(学员, "push", "origin", "feature/坏测试", 时间=25)
_, 分支指纹 = git(学员, "rev-parse", "--short", "origin/feature/坏测试")
_, PR指纹 = git(学员, "ls-remote", "origin", "refs/pull/2/head")
记("12", "推了分支，PR 里的提交却没更新", "静默", "git push origin feature/坏测试", rc, out,
  "退出码 0 无报错，但 refs/pull/2/head 还停在 %s，分支已到 %s" % (PR指纹.split()[0][:7], 分支指纹))

# 10 cherry-pick 合并提交
git(学员, "switch", "main")
rc, out = git(学员, "cherry-pick", 合并1, 允许失败=True)
记("10", "对合并提交直接 cherry-pick", "报错", "git cherry-pick " + 合并1, rc, out,
  "error: commit ... is a merge but no -m option was given.")

# 11 rebase 后普通 push 被拒（非快进）
git(学员, "fetch", "origin", "--tags")
git(学员, "switch", "-c", "feature/变基", "v1.0.0", 时间=30)
写文件(学员, "CHANGELOG.md", 读文件(学员, "CHANGELOG.md") + "\n## 未发布\n- 试验变基\n")
git(学员, "commit", "-am", "docs: 变更日志加未发布一节", 时间=30)
git(学员, "push", "-u", "origin", "feature/变基", 时间=30)
git(学员, "rebase", "origin/main", 时间=31)
rc, out = git(学员, "push", "origin", "feature/变基", 时间=32, 允许失败=True)
记("11", "rebase 后直接 push（非快进被拒）", "报错", "git rebase origin/main && git push origin feature/变基", rc, out,
  "! [rejected] feature/变基 -> feature/变基 (non-fast-forward)")
rc2, out2 = git(学员, "push", "--force-with-lease", "origin", "feature/变基", 时间=32, 允许失败=True)
print("（修法）git push --force-with-lease origin feature/变基 → 退出码 %d：%s" % (rc2, 美化(out2).splitlines()[-1]))

报错数 = sum(1 for x in 坑们 if x["类型"] == "报错")
静默数 = sum(1 for x in 坑们 if x["类型"] == "静默")
写证据("报错44.json", {"坑": 坑们, "总数": len(坑们), "报错数": 报错数, "静默数": 静默数,
                   "旧头": 旧头, "新头": 新头, "标签指向": 标签指向})
print("\n合计 %d 个坑：报错 %d 个 + 静默 %d 个" % (len(坑们), 报错数, 静默数))
标记完成("day44_errors.py")
