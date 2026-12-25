# -*- coding: utf-8 -*-
"""第 42 课 站 1–2：最小闭环——建仓库 → 看状态 → 暂存 → 提交 → 看历史。

运行：cd code && python day42_loop.py
产出：code/git演示42/（一个真实的小仓库，2 次提交）
"""
import os
import subprocess
import sys

from day42_common import (git, 初始化, 写文件, 读文件, 重建仓库, 演示仓库, 标题)

# ---------- 站 1：确认 git 在，建仓库 ----------
标题("0. 先确认 git 装没装")
r = subprocess.run(["git", "--version"], capture_output=True, text=True, encoding="utf-8")
print("git 版本：", r.stdout.strip())
print("仓库位置：", 演示仓库)

重建仓库()          # 只删这一个演示目录，再建空文件夹
out = git(演示仓库, "init", "-b", "main")[1]
print(out)
初始化(演示仓库)    # 写入本地身份与换行设置（见 day42_common.py）
print("本地配置：user.name=%s ｜ user.email=%s ｜ core.autocrlf=false" % ("学员", "student@example.local"))

# ---------- 站 1：写出第一版文件，看「未跟踪」状态 ----------
V1 = '''# -*- coding: utf-8 -*-
"""作品线小工具 v1：把几条留言的体检数字打印出来。"""

留言 = [
    "快递太慢了，等了五天",
    "退款还没到账，客服也不回",
    "客服很好，问题解决了",
    "东西不错，下次还买",
    "快递包装破了，申请退款",
]


def 体检(列表):
    """返回 (留言数, 平均字数, 提及退款数)。"""
    条数 = len(列表)
    总字数 = sum(len(x) for x in 列表)
    平均字数 = round(总字数 / 条数, 2)
    退款数 = sum(1 for x in 列表 if "退款" in x)
    return 条数, 平均字数, 退款数


if __name__ == "__main__":
    条数, 平均字数, 退款数 = 体检(留言)
    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d" % (条数, 平均字数, 退款数))
'''
README1 = '''# 作品线42

第 42 课的演示仓库：用 Git 给「留言体检小工具」装上时间机器。

- 运行：python 作品线.py
'''

写文件(演示仓库, "作品线.py", V1)
写文件(演示仓库, "README.md", README1)

标题("1. 刚写完文件：git status（先看，不急着提交）")
code, out = git(演示仓库, "status", "--short")
print(out)
print("解读：?? = 未跟踪（untracked），git 还没开始管这两个文件")

标题("2. git add：把两个文件放进「暂存区」")
out = git(演示仓库, "add", "作品线.py", "README.md")[1]
print("git add 没有输出就是成功（沉默是金）")
out = git(演示仓库, "status", "--short")[1]
print(out)
print("解读：A = 已暂存的新文件（added），下一张快照会包含它们")

标题("3. git commit：拍下第一张快照（v1）")
out = git(演示仓库, "commit", "-m", "v1：作品线基础版——留言数、平均字数、提及退款数", 时间=1)[1]
print(out)

标题("4. git log --oneline：看时间机器上的快照列表")
out = git(演示仓库, "log", "--oneline")[1]
print(out)
print("解读：左边 7 位 = 这次提交的指纹（hash）前 7 位；右边 = 提交说明")

# ---------- 站 2：改出第二版，再提交一次 ----------
V2 = '''# -*- coding: utf-8 -*-
"""作品线小工具 v2：在 v1 基础上增加「好评数」和「好评率」。"""

留言 = [
    "快递太慢了，等了五天",
    "退款还没到账，客服也不回",
    "客服很好，问题解决了",
    "东西不错，下次还买",
    "快递包装破了，申请退款",
]

好评词 = ("好", "不错", "解决了")


def 体检(列表):
    """返回 (留言数, 平均字数, 提及退款数, 好评数, 好评率)。"""
    条数 = len(列表)
    总字数 = sum(len(x) for x in 列表)
    平均字数 = round(总字数 / 条数, 2)
    退款数 = sum(1 for x in 列表 if "退款" in x)
    好评数 = sum(1 for x in 列表 if any(w in x for w in 好评词))
    好评率 = round(好评数 / 条数 * 100, 1)
    return 条数, 平均字数, 退款数, 好评数, 好评率


if __name__ == "__main__":
    条数, 平均字数, 退款数, 好评数, 好评率 = 体检(留言)
    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d ｜ 好评：%d（%.1f%%）"
          % (条数, 平均字数, 退款数, 好评数, 好评率))
'''
README2 = README1 + '''
## 版本记录

- v1：留言数、平均字数、提及退款数
- v2：增加好评数与好评率
'''
写文件(演示仓库, "作品线.py", V2)
写文件(演示仓库, "README.md", README2)

标题("5. 改完文件先看状态：M = 已修改（modified）")
out = git(演示仓库, "status", "--short")[1]
print(out)

标题("6. 暂存并提交第二版（v2）")
git(演示仓库, "add", "-A")
out = git(演示仓库, "commit", "-m", "v2：增加好评数与好评率", 时间=2)[1]
print(out)

标题("7. 再看历史：两次提交，一条时间线")
out = git(演示仓库, "log", "--oneline")[1]
print(out)

标题("8. 工作区干净了吗？")
out = git(演示仓库, "status")[1]
print(out)
print("解读：nothing to commit, working tree clean = 所有改动都已进仓库")

标题("9. 跑一下当前版本，看它到底输出什么")
r = subprocess.run([sys.executable, os.path.join(演示仓库, "作品线.py")],
                   capture_output=True, text=True, encoding="utf-8")
print(r.stdout.strip())
