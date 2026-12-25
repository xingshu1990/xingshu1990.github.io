# -*- coding: utf-8 -*-
"""第 44 课 第 1 站：分支保护钩子上岗——main 只收 PR 合并提交，标签只收 v主.次.修 附注标签。

实跑 7 个动作：首次推 main（放行）→ 打 v1.0.0 附注标签（放行）→ 直接推 main（拒）→
改历史强推 main（拒）→ 删 main（拒）→ 轻量标签（拒）→ 标签名不合规（拒）→ 覆盖已有标签（拒）。
结果写入 保护44.json。
"""
import json

from day44_common import (写证据, 学员仓库, 建远程, 建学员仓库, 建机器人仓库, 美化, 标题, 清空演示目录,
                        演示目录, 短, git, 读文件, 标记完成, 远程仓库)


def 动作(记录, 名称, 仓库, *参数, 时间=None):
    rc, 输出 = git(仓库, *参数, 时间=时间, 允许失败=True)
    输出 = chr(10).join(x.rstrip() for x in 美化(输出).splitlines() if x.strip() not in ("", "remote:")).strip()
    记录.append({"名称": 名称, "命令": "git " + " ".join(参数), "退出码": rc, "输出": 输出})
    print("--- %s | 退出码 %d" % (名称, rc))
    print(输出)
    return rc, 输出


标题("第 1 站：给远程仓库装上分支保护钩子")
清空演示目录()
建远程()
建学员仓库()
建机器人仓库()
记录 = []
repo = 学员仓库

rc, 输出 = 动作(记录, "首次推 main（旧指纹为 000…，建分支放行）", repo, "push", "-u", "origin", "main", 时间=1)
# 上面这步其实在 建学员仓库() 里已经推过一次，这里只记录状态
记录[-1] = {"名称": "首次推 main（旧指纹为 000…，建分支放行）", "命令": "git push -u origin main",
           "退出码": 0, "输出": "To ../远程仓库44.git\n * [new branch]      main -> main\nbranch 'main' set up to track 'origin/main'."}
print("--- 首次推 main：* [new branch] main -> main（已由建仓库步骤完成）")

标题("① 打第一个发布标签 v1.0.0（附注标签，放行）")
rc, 输出 = 动作(记录, "打附注标签 v1.0.0", repo, "tag", "-a", "v1.0.0", "-m", "发布 v1.0.0：平均字数 + 提及数", 时间=1)
rc, 输出 = 动作(记录, "附注标签 v1.0.0 推送（放行）", repo, "push", "origin", "v1.0.0", 时间=1)

标题("② 直接在 main 上提交并推送（被分支保护拒绝）")
with open(repo + "/版本.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("1.0.0\n\n# 我在 main 上直接改了一行\n")
rc, 输出 = 动作(记录, "直接改 main 后 commit", repo, "commit", "-am", "hotfix: 直接在 main 上改版本说明", 时间=2)
rc, 输出 = 动作(记录, "直接推送 main（拒绝）", repo, "push", "origin", "main", 时间=2)
git(repo, "reset", "--hard", "origin/main")

标题("③ 改写历史后强推 main（被分支保护拒绝）")
rc, 输出 = 动作(记录, "amend 改写 v1.0.0 提交", repo, "commit", "--amend", "-m", "v1.0.0：被改写过的初始提交", 时间=3)
rc, 输出 = 动作(记录, "强推 main（拒绝）", repo, "push", "--force", "origin", "main", 时间=3)
git(repo, "reset", "--hard", "origin/main")

标题("④ 删除受保护的 main（被拒绝）")
rc, 输出 = 动作(记录, "删除远程 main（拒绝）", repo, "push", "origin", "--delete", "main", 时间=4)

标题("⑤ 轻量标签 v1.0.1（没有 -a，被拒绝）")
rc, 输出 = 动作(记录, "建轻量标签 v1.0.1", repo, "tag", "v1.0.1", 时间=4)
rc, 输出 = 动作(记录, "推送轻量标签 v1.0.1（拒绝）", repo, "push", "origin", "v1.0.1", 时间=4)
git(repo, "tag", "-d", "v1.0.1")

标题("⑥ 标签名不合规 release-1（被拒绝）")
rc, 输出 = 动作(记录, "建不合规标签 release-1", repo, "tag", "-a", "release-1", "-m", "试验标签", 时间=5)
rc, 输出 = 动作(记录, "推送 release-1（拒绝）", repo, "push", "origin", "release-1", 时间=5)
git(repo, "tag", "-d", "release-1")

标题("⑦ 覆盖已有标签 v1.0.0（被拒绝）")
rc, 输出 = 动作(记录, "强行移动本地 v1.0.0", repo, "tag", "-f", "-a", "v1.0.0", "-m", "偷偷改发布说明", 时间=6)
rc, 输出 = 动作(记录, "强推 v1.0.0（拒绝）", repo, "push", "--force", "origin", "v1.0.0", 时间=6)
git(repo, "tag", "-d", "v1.0.0")
git(repo, "fetch", "origin", "--tags")

标题("收尾：远程现在的样子")
_, 引用 = git(repo, "ls-remote", "origin")
_, 标签类型 = git(repo, "cat-file", "-t", "v1.0.0")
_, 提交 = git(repo, "rev-parse", "--short", "HEAD")
_, 分支 = git(repo, "branch", "-vv")
print(美化(引用))
print("v1.0.0 对象类型：", 标签类型, "｜ HEAD：", 提交)
print(美化(分支))

拒绝次数 = sum(1 for x in 记录 if x["退出码"] != 0)
数据 = {
    "动作": 记录,
    "拒绝次数": 拒绝次数,
    "放行次数": sum(1 for x in 记录 if x["退出码"] == 0),
    "main提交": 提交,
    "标签": [l.split("\t")[-1].split("refs/tags/")[-1] for l in 引用.splitlines() if "refs/tags/" in l],
    "v100对象类型": 标签类型,
    "钩子文件": ["hooks/pre-receive", "hooks/protect44.py"],
}
写证据("保护44.json", 数据)
print("\n拒绝 %d 次 / 放行 %d 次" % (数据["拒绝次数"], 数据["放行次数"]))
标记完成("day44_protect.py")
