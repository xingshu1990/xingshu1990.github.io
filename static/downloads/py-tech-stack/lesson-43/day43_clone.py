# -*- coding: utf-8 -*-
"""第 43 课 第 3 站：克隆、在克隆里提交并推送、原仓库拉回——clone / push / pull（快进）。

运行：python day43_clone.py
"""
from day43_common import (标题, 确保到, 建克隆仓库, git, 美化, 写文件, 读文件,
                         本地仓库, 克隆仓库, 配置身份, 演示目录, 远程地址, 标记完成)


def main():
    标题("第 3 站：clone → 改 → push → 原仓库 pull（fast-forward）")
    确保到("day43_clone.py")

    标题("1. git clone 远程仓库43.git 克隆仓库43 —— 把远程整个搬回家")
    code, out = git(演示目录, "clone", "-c", "core.autocrlf=false", "远程仓库43.git", "克隆仓库43")
    print("退出码：", code)
    print(美化(out))
    配置身份(克隆仓库)
    git(克隆仓库, "remote", "set-url", "origin", 远程地址)

    标题("2. 克隆里自带什么：origin、main、[origin/main]、完整历史")
    print(美化(git(克隆仓库, "remote", "-v")[1]))
    print(美化(git(克隆仓库, "branch", "-vv")[1]))
    print(美化(git(克隆仓库, "log", "--oneline", "-3")[1]))
    print("工作区文件：", "、".join(sorted(x for x in __import__("os").listdir(克隆仓库) if x != ".git")))

    标题("3. 在克隆里改一行：给 作品线.py 加「好评数」")
    原 = 读文件(克隆仓库, "作品线.py")
    新 = 原 + '好评数 = sum(1 for x in 留言 if "好" in x or "不错" in x)\nprint("好评：", 好评数)\n'
    写文件(克隆仓库, "作品线.py", 新)
    print(美化(git(克隆仓库, "diff", "--stat")[1]))
    git(克隆仓库, "add", "作品线.py")
    code, out = git(克隆仓库, "commit", "-m", "v3：增加好评数", 时间=5)
    print(美化(out))

    标题("4. git push —— 把克隆里的新提交推回远程")
    code, out = git(克隆仓库, "push", "origin", "main")
    print("退出码：", code)
    print(美化(out))

    标题("5. 回到原仓库 本地仓库43：本地还不知道远程多了 v3")
    print("本地最新：", 美化(git(本地仓库, "log", "--oneline", "-1")[1]))
    print("状态：", 美化(git(本地仓库, "status", "-sb")[1]))
    print("领先/落后（本地...远程）：", 美化(git(本地仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1]))

    标题("6. git pull —— 拉回并快进（Fast-forward）")
    code, out = git(本地仓库, "pull")
    print("退出码：", code)
    print(美化(out))

    标题("7. 拉回之后：日志、文件、程序输出都更新了")
    print(美化(git(本地仓库, "log", "--oneline", "-3")[1]))
    print("领先/落后：", 美化(git(本地仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1]))
    print("上游分支：", 美化(git(本地仓库, "rev-parse", "--abbrev-ref", "main@{upstream}")[1]))
    print("--- 本地仓库43 运行 作品线.py ---")
    import subprocess, sys, os
    r = subprocess.run([sys.executable, "作品线.py"], cwd=本地仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(r.stdout.rstrip())

    标记完成("day43_clone.py")

if __name__ == "__main__":
    main()
