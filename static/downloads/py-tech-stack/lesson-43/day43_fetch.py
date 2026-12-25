# -*- coding: utf-8 -*-
"""第 43 课 第 4 站：fetch 与 pull 的区别——先看一眼，再决定合不合。

流程：同事仓库43 推一个新提交 v4 → 本地仓库43 先 git fetch（只更新 origin/main，不动工作区）
→ 看到 [behind 1] → 再 git pull 快进到 v4。
运行：python day43_fetch.py
"""
import subprocess
import sys

from day43_common import (标题, 确保到, 建同事仓库, git, 美化, 写文件, 读文件,
                         本地仓库, 同事仓库, 标记完成)


def main():
    标题("第 4 站：fetch（只看不合并）vs pull（拉取并合并）")
    确保到("day43_fetch.py")
    建同事仓库()

    标题("1. 同事仓库43 改一行并推送 v4（模拟同事在你不知道的时候推了代码）")
    原 = 读文件(同事仓库, "作品线.py")
    新 = 原 + '差评数 = sum(1 for x in 留言 if "慢" in x or "差" in x)\nprint("差评：", 差评数)\n'
    写文件(同事仓库, "作品线.py", 新)
    git(同事仓库, "add", "作品线.py")
    code, out = git(同事仓库, "commit", "-m", "v4：增加差评数", 时间=7)
    print(美化(out))
    code, out = git(同事仓库, "push", "origin", "main")
    print(美化(out))

    标题("2. 本地仓库43 此刻的状态：它还没和远程通信，不知道有 v4")
    print("本地最新：", 美化(git(本地仓库, "log", "--oneline", "-1")[1]))
    print("状态：", 美化(git(本地仓库, "status", "-sb")[1]))

    标题("3. git fetch origin —— 只把远程的新快照搬回来，更新 origin/main")
    code, out = git(本地仓库, "fetch", "origin")
    print("退出码：", code)
    print(美化(out))

    标题("4. fetch 之后：origin/main 前进了，但本地 main 和工作区文件一动没动")
    print("本地 main：", 美化(git(本地仓库, "log", "--oneline", "-1", "main")[1]))
    print("远程跟踪 origin/main：", 美化(git(本地仓库, "log", "--oneline", "-1", "origin/main")[1]))
    print("状态：", 美化(git(本地仓库, "status", "-sb")[1]))
    print("领先/落后（本地...远程）：", 美化(git(本地仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1]))
    print("工作区文件里有「差评」吗？", "差评" in 读文件(本地仓库, "作品线.py"))

    标题("5. git pull —— 拉取并合并（这次是 Fast-forward，把本地 main 也挪到 v4）")
    code, out = git(本地仓库, "pull")
    print("退出码：", code)
    print(美化(out))

    标题("6. pull 之后：本地 main、工作区、程序输出都到 v4")
    print("状态：", 美化(git(本地仓库, "status", "-sb")[1]))
    print("领先/落后：", 美化(git(本地仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1]))
    print("工作区文件里有「差评」吗？", "差评" in 读文件(本地仓库, "作品线.py"))
    r = subprocess.run([sys.executable, "作品线.py"], cwd=本地仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(r.stdout.rstrip())

    标题("7. git remote show origin —— 一张表看清远程与跟踪关系")
    print(美化(git(本地仓库, "remote", "show", "origin")[1]))

    标记完成("day43_fetch.py")

if __name__ == "__main__":
    main()
