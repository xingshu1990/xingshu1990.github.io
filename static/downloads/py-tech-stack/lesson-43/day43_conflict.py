# -*- coding: utf-8 -*-
"""第 43 课 第 5 站：远程拒绝（non-fast-forward）→ pull 冲突 → 手工合并 → push → 本地拉回。

两人同时改 作品线.py 的同一行：本地仓库43 先推成功；同事仓库43 再推被拒；
同事 pull 后出现冲突标记，手工改好 → add → commit → push；最后本地仓库43 pull 拿到合并结果。
运行：python day43_conflict.py
"""
import subprocess
import sys

from day43_common import (标题, 确保到, 建同事仓库, git, 美化, 写文件, 读文件,
                         本地仓库, 同事仓库, 标记完成)

旧行 = 'print("平均字数：%.2f" % (总字数 / len(留言)))'
我行 = 'print("平均字数：%.2f 字/条" % (总字数 / len(留言)))'
同事行 = 'print("平均字数：%.2f 字" % (总字数 / len(留言)))'
最终行 = 'print("平均字数：%.2f 字/条" % (总字数 / len(留言)))'


def main():
    标题("第 5 站：push 被拒（non-fast-forward）→ 冲突 → 合并 → 再 push")
    确保到("day43_conflict.py")
    建同事仓库()

    标题("1. 我在 本地仓库43 改「平均字数」这一行，提交并推送 v5")
    t = 读文件(本地仓库, "作品线.py")
    assert 旧行 in t
    写文件(本地仓库, "作品线.py", t.replace(旧行, 我行))
    git(本地仓库, "add", "作品线.py")
    code, out = git(本地仓库, "commit", "-m", "v5：平均字数文案改成 字/条", 时间=8)
    print(美化(out))
    code, out = git(本地仓库, "push", "origin", "main")
    print(美化(out))

    标题("2. 同事仓库43 还停在 v4，他也改了同一行，提交 v5b 后直接 push → 被拒绝")
    t = 读文件(同事仓库, "作品线.py")
    写文件(同事仓库, "作品线.py", t.replace(旧行, 同事行))
    git(同事仓库, "add", "作品线.py")
    code, out = git(同事仓库, "commit", "-m", "v5b：平均字数文案改成 字", 时间=9)
    print(美化(out))
    code, out = git(同事仓库, "push", "origin", "main", 允许失败=True)
    print("退出码：", code)
    print(美化(out))

    标题("3. 同事先 git pull --no-rebase —— 远程与本地分叉，自动合并失败：CONFLICT")
    code, out = git(同事仓库, "pull", "--no-rebase", 允许失败=True)
    print("退出码：", code)
    print(美化(out))

    标题("4. git status -sb：UU 表示两边都改了、等你裁决")
    print(美化(git(同事仓库, "status", "-sb")[1]))

    标题("5. 打开 作品线.py 看冲突标记（<<<<<<< / ======= / >>>>>>>）")
    print(读文件(同事仓库, "作品线.py"))

    标题("6. 手工改好：留下想要的版本，删掉三行标记 → add → commit")
    写文件(同事仓库, "作品线.py", 读文件(同事仓库, "作品线.py").split("<<<<<<< ")[0] + 最终行 + "\n" +
         '退款数 = sum(1 for x in 留言 if "退款" in x)\n'
         'print("提及退款：", 退款数)\n'
         '好评数 = sum(1 for x in 留言 if "好" in x or "不错" in x)\n'
         'print("好评：", 好评数)\n'
         '差评数 = sum(1 for x in 留言 if "慢" in x or "差" in x)\n'
         'print("差评：", 差评数)\n')
    git(同事仓库, "add", "作品线.py")
    code, out = git(同事仓库, "commit", "-m", "合并：统一平均字数的输出文案", 时间=10)
    print(美化(out))

    标题("7. 同事再 push —— 这次远程可以快进到合并提交")
    code, out = git(同事仓库, "push", "origin", "main")
    print("退出码：", code)
    print(美化(out))

    标题("8. 本地仓库43 pull —— 快进到同一个合并提交，两人代码重新一致")
    code, out = git(本地仓库, "pull")
    print("退出码：", code)
    print(美化(out))
    print("--- 本地仓库43 运行 作品线.py ---")
    r = subprocess.run([sys.executable, "作品线.py"], cwd=本地仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(r.stdout.rstrip())

    标题("9. 最终图：分叉 → 合并提交把两条线收拢")
    print(美化(git(本地仓库, "log", "--oneline", "--graph", "--decorate", "-8")[1]))

    标记完成("day43_conflict.py")

if __name__ == "__main__":
    main()
