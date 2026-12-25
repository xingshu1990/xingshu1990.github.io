# -*- coding: utf-8 -*-
"""第 43 课 第 6 站：远程分支与跟踪——push -u 推功能分支、克隆端 switch 跟踪、合并、删远程分支、fetch --prune。

运行：python day43_branch.py
"""
import subprocess
import sys

from day43_common import (标题, 确保到, git, 美化, 写文件, 读文件,
                         本地仓库, 克隆仓库, 标记完成)

导出函数 = ('\n\ndef 导出文本():\n'
        '    return " / ".join(留言)\n'
        '\n\n'
        'print("导出：", 导出文本())\n')


def 运行(仓库):
    r = subprocess.run([sys.executable, "作品线.py"], cwd=仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.rstrip()


def main():
    标题("第 6 站：远程分支 feature/导出 的一生（push -u → switch 跟踪 → merge → delete → prune）")
    确保到("day43_branch.py")

    标题("1. 本地仓库43 看所有分支：git branch -a（含远程跟踪分支）")
    print(美化(git(本地仓库, "branch", "-a")[1]))

    标题("2. 开功能分支 feature/导出，加一个 导出文本() 并提交")
    git(本地仓库, "switch", "-c", "feature/导出")
    写文件(本地仓库, "作品线.py", 读文件(本地仓库, "作品线.py").rstrip("\n") + 导出函数)
    git(本地仓库, "add", "作品线.py")
    code, out = git(本地仓库, "commit", "-m", "feature：增加导出文本函数", 时间=11)
    print(美化(out))

    标题("3. git push -u origin feature/导出 —— 把功能分支推上远程并建立跟踪")
    code, out = git(本地仓库, "push", "-u", "origin", "feature/导出")
    print(美化(out))
    print(美化(git(本地仓库, "branch", "-vv")[1]))

    标题("4. 克隆仓库43（还停在 v3）：git fetch origin 后看到远程多了 feature/导出")
    print(美化(git(克隆仓库, "fetch", "origin")[1]))
    print(美化(git(克隆仓库, "branch", "-r")[1]))

    标题("5. 克隆端 git switch feature/导出 —— 自动建本地分支并跟踪 origin/feature/导出")
    code, out = git(克隆仓库, "switch", "feature/导出")
    print(美化(out))
    print("--- 克隆仓库43 在功能分支上运行 作品线.py ---")
    print(运行(克隆仓库))

    标题("6. 回到 本地仓库43：切回 main、合并功能分支（--no-ff 保留合并记录）、推送")
    print(美化(git(本地仓库, "switch", "main")[1]))
    print("main 上有「导出：」吗？", "导出：" in 运行(本地仓库))
    code, out = git(本地仓库, "merge", "--no-ff", "feature/导出", "-m", "合并 feature/导出：增加导出文本函数", 时间=12)
    print(美化(out))
    print("合并后 main 上有「导出：」吗？", "导出：" in 运行(本地仓库))
    code, out = git(本地仓库, "push", "origin", "main")
    print(美化(out))

    标题("7. 克隆仓库43 切回 main 并 pull —— 拿到合并后的 main")
    print(美化(git(克隆仓库, "switch", "main")[1]))
    code, out = git(克隆仓库, "pull")
    print(美化(out))
    print("--- 克隆仓库43 在 main 上运行 作品线.py ---")
    print(运行(克隆仓库))

    标题("8. 合并完成，删掉远程功能分支：git push origin --delete feature/导出")
    code, out = git(本地仓库, "push", "origin", "--delete", "feature/导出")
    print(美化(out))
    print(美化(git(本地仓库, "branch", "-d", "feature/导出")[1]))

    标题("9. 克隆仓库43 的本地还留着「已失效」的 origin/feature/导出 → git fetch --prune 清掉")
    print("prune 前：")
    print(美化(git(克隆仓库, "branch", "-vv")[1]))
    print(美化(git(克隆仓库, "fetch", "--prune", "origin")[1]))
    print("prune 后远程分支：")
    print(美化(git(克隆仓库, "branch", "-r")[1]))
    print("prune 后本地分支：")
    print(美化(git(克隆仓库, "branch", "-vv")[1]))

    标题("10. 最终历史图")
    print(美化(git(本地仓库, "log", "--oneline", "--graph", "--decorate", "-9")[1]))

    标记完成("day43_branch.py")

if __name__ == "__main__":
    main()
