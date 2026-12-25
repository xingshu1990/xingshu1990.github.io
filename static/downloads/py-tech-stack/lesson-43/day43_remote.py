# -*- coding: utf-8 -*-
"""第 43 课 第 2 站：把本地仓库连到「远程」——remote add / push -u / branch -vv。

本机用一个裸仓库（远程仓库43.git）扮演 GitHub 上的远程仓库。
运行：python day43_remote.py
"""
import os

from day43_common import (标题, 建本地仓库, git, 美化, 读文件, 本地仓库, 远程仓库, 标记完成)


def main():
    标题("第 2 站：remote add + push -u（建立远程连接并首次推送）")
    建本地仓库()

    标题("1. git remote -v —— 看本地记住了哪个远程地址")
    print(美化(git(本地仓库, "remote", "-v")[1]))

    标题("2. 推送前 git branch -vv —— 本地 main 还没有 [origin/main] 跟踪标记")
    print(美化(git(本地仓库, "branch", "-vv")[1]))

    标题("3. git push -u origin main —— 推送并建立跟踪（-u = --set-upstream）")
    code, out = git(本地仓库, "push", "-u", "origin", "main", 时间=3)
    print("退出码：", code)
    print(美化(out))

    标题("4. 推送后 git branch -vv —— 多了 [origin/main]")
    print(美化(git(本地仓库, "branch", "-vv")[1]))

    标题("5. git ls-remote origin —— 不用克隆，直接问远程「你有哪些分支、指向哪个指纹」")
    print(美化(git(本地仓库, "ls-remote", "origin")[1]))

    标题("6. 去裸仓库里看一眼：远程的 main 指向哪张快照")
    print(美化(git(远程仓库, "log", "--oneline", "--decorate", "-3")[1]))

    标题("7. 再推一次（什么都没改）：Everything up-to-date")
    code, out = git(本地仓库, "push", "origin", "main")
    print("退出码：", code)
    print(美化(out))

    标题("8. .git/config 里的 [remote \"origin\"] 与 [branch \"main\"]")
    配置文本 = 读文件(本地仓库, ".git/config")
    打印 = False
    for 行 in 配置文本.splitlines():
        if 行.startswith("[remote") or 行.startswith("[branch"):
            打印 = True
        elif 行.startswith("[") and 打印:
            打印 = False
        if 打印:
            print(行)

    标题("9. 裸仓库里没有工作区：它只有 objects / refs / HEAD")
    print("裸仓库顶层：", "、".join(sorted(os.listdir(远程仓库))))
    print("有 .git 子目录吗？", os.path.exists(os.path.join(远程仓库, ".git")))

    标记完成("day43_remote.py")

if __name__ == "__main__":
    main()
