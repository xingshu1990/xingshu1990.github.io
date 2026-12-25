# -*- coding: utf-8 -*-
"""第 43 课 第 9 站：13 个坑现场复现（11 个报错 + 2 个静默坑）。

运行：python day43_errors.py → 写出 code/报错43.json
"""
import json
import os
import shutil

from day43_common import (标题, 确保到, git, 美化, 写文件, 读文件, 配置身份, 本目录, 作者名, 作者邮箱, 标记完成, 清空目录)

错目录 = os.path.join(本目录, "git报错43")
记录 = []


def 记(编号, 标题, 命令, 码, 输出, 类型="报错", 说明=""):
    首行 = " ".join(美化(输出).splitlines()[:1]) if 输出.strip() else "(无输出)"
    记录.append({"编号": 编号, "标题": 标题, "命令": 命令, "退出码": 码,
             "类型": 类型, "首行": 首行, "完整输出": 美化(输出), "说明": 说明})
    print("[%s] %s" % (编号, 标题))
    print("  命令：%s" % 命令)
    print("  退出码：%s ｜ 首行：%s" % (码, 首行))
    print("  说明：%s" % 说明)


def 新仓库(名字, 文件="说明.txt", 内容="第一行\n"):
    路径 = os.path.join(错目录, 名字)
    os.makedirs(路径)
    git(路径, "init", "-b", "main")
    配置身份(路径)
    写文件(路径, 文件, 内容)
    git(路径, "add", ".")
    git(路径, "commit", "-m", "初始提交", 时间=1)
    return 路径


def 新克隆(名字, 配身份=True):
    路径 = os.path.join(错目录, 名字)
    git(错目录, "clone", "-c", "core.autocrlf=false", "远程.git", 名字)
    if 配身份:
        配置身份(路径)
    return 路径


def main():
    标题("第 9 站：13 个坑——11 个报错 + 2 个静默坑")
    确保到("day43_errors.py")
    清空目录(错目录)
    os.makedirs(错目录)

    # 公共的裸仓库 + 一个已推送的初始提交
    git(错目录, "init", "--bare", "-b", "main", "远程.git")
    源 = 新仓库("源")
    git(源, "remote", "add", "origin", "../远程.git")
    git(源, "push", "-u", "origin", "main")

    # 坑 01：push 但没配远程
    甲 = 新仓库("坑01_无远程")
    码, 输出 = git(甲, "push", 允许失败=True)
    记("01", "push 但没配远程", "git push", 码, 输出, 说明="新仓库没 remote add / 没 -u 上游 → 不知道往哪推")

    # 坑 02：推到一个「带工作区的普通仓库」
    非裸 = 新克隆("坑02_非裸目标")
    写文件(源, "说明.txt", "源的新提交\n")
    git(源, "add", ".")
    git(源, "commit", "-m", "源：新提交", 时间=2)
    码, 输出 = git(源, "push", "../坑02_非裸目标", "main", 允许失败=True)
    记("02", "push 到非裸仓库（带工作区）", "git push ../坑02_非裸目标 main", 码, 输出,
      说明="远程必须是裸仓库；普通仓库的当前分支被拒绝更新（receive.denyCurrentBranch）")

    # 坑 03：非快进被拒（别人先推了）
    甲 = 新克隆("坑03_甲")
    乙 = 新克隆("坑03_乙")
    写文件(乙, "说明.txt", "乙的改动\n")
    git(乙, "add", ".")
    git(乙, "commit", "-m", "乙：先推", 时间=2)
    git(乙, "push", "origin", "main")
    写文件(甲, "说明.txt", "甲的改动\n")
    git(甲, "add", ".")
    git(甲, "commit", "-m", "甲：后推", 时间=3)
    码, 输出 = git(甲, "push", "origin", "main", 允许失败=True)
    记("03", "远程有新提交时直接 push（非快进）", "git push origin main", 码, 输出,
      说明="远程领先你 → ! [rejected] (fetch first)；先 pull --no-rebase 合并再 push")

    # 坑 04：重复 remote add 同名
    码, 输出 = git(甲, "remote", "add", "origin", "../远程.git", 允许失败=True)
    记("04", "同名远程已存在还 remote add", "git remote add origin ../远程.git", 码, 输出,
      说明="origin 已存在 → 改地址用 git remote set-url origin 新地址")

    # 坑 05：push 不存在的本地分支
    码, 输出 = git(甲, "push", "origin", "不存在的分支", 允许失败=True)
    记("05", "push 一个本地不存在的分支", "git push origin 不存在的分支", 码, 输出,
      说明="src refspec 不匹配 → 先 git branch 看清分支名")

    # 坑 06：远程地址指向不存在的仓库
    丙 = 新克隆("坑06_坏地址")
    git(丙, "remote", "set-url", "origin", "../没有这个仓库.git")
    码, 输出 = git(丙, "fetch", "origin", 允许失败=True)
    记("06", "远程地址写错（仓库不存在）", "git fetch origin", 码, 输出,
      说明="does not appear to be a git repository → 检查 remote -v / 路径 / 网络")

    # 坑 07：clone 到非空目录
    码, 输出 = git(错目录, "clone", "远程.git", "源", 允许失败=True)
    记("07", "clone 到已经存在的非空目录", "git clone 远程.git 源", 码, 输出,
      说明="destination path already exists and is not an empty directory → 换个目录名")

    # 坑 08：pull 会覆盖未提交的本地改动
    丁 = 新克隆("坑08_脏工作区")
    戊 = 新克隆("坑08_推方")
    写文件(戊, "说明.txt", "远程的新版本\n")
    git(戊, "add", ".")
    git(戊, "commit", "-m", "远程改说明", 时间=4)
    git(戊, "push", "origin", "main")
    写文件(丁, "说明.txt", "我还没提交的改动\n")
    码, 输出 = git(丁, "pull", "--no-rebase", 允许失败=True)
    记("08", "工作区有未提交改动时 pull", "git pull --no-rebase", 码, 输出,
      说明="本地改动挡路 → Aborting；先 commit 或 git stash 再 pull")

    # 坑 09：分离 HEAD 上 push
    己 = 新克隆("坑09_分离HEAD")
    git(己, "switch", "--detach", "HEAD")
    写文件(己, "说明.txt", "分离头指针上的改动\n")
    git(己, "add", ".")
    git(己, "commit", "-m", "detached 上的提交", 时间=5)
    码, 输出 = git(己, "push", 允许失败=True)
    记("09", "分离 HEAD 状态 push", "git push", 码, 输出,
      说明="You are not currently on a branch → 先 git switch main（必要时建分支接住提交）")

    # 坑 10：删除不存在的远程
    码, 输出 = git(甲, "remote", "remove", "不存在的远程", 允许失败=True)
    记("10", "删除不存在的远程名", "git remote remove 不存在的远程", 码, 输出,
      说明="No such remote → 用 git remote -v 看准确名字")

    # 坑 11：分叉时直接 pull（Git 2.55 要求明确策略）
    庚 = 新克隆("坑11_分叉pull")
    辛 = 新克隆("坑11_推方")
    写文件(庚, "说明.txt", "庚的本地提交\n")
    git(庚, "add", ".")
    git(庚, "commit", "-m", "庚本地", 时间=6)
    写文件(辛, "说明.txt", "辛推到远程\n")
    git(辛, "add", ".")
    git(辛, "commit", "-m", "辛远程", 时间=7)
    git(辛, "push", "origin", "main")
    码, 输出 = git(庚, "pull", 允许失败=True)
    记("11", "本地与远程分叉时直接 git pull", "git pull", 码, 输出,
      说明="fatal: Need to specify how to reconcile divergent branches → 用 git pull --no-rebase，或先配置 pull.rebase false")

    # 坑 12（静默）：fetch 后以为工作区已经更新
    壬 = 新克隆("坑12_fetch静默")
    癸 = 新克隆("坑12_推方")
    写文件(癸, "说明.txt", "癸推的新内容\n")
    git(癸, "add", ".")
    git(癸, "commit", "-m", "癸：远程新提交", 时间=8)
    git(癸, "push", "origin", "main")
    码, 输出 = git(壬, "fetch", "origin")
    文件内容 = 读文件(壬, "说明.txt").strip()
    状态 = git(壬, "status", "-sb")[1].splitlines()[0]
    记("12", "【静默】fetch 后以为工作区已更新", "git fetch origin", 码, 输出, 类型="静默",
      说明="fetch 只更新 origin/main（状态变 [behind 1]），工作区文件仍是旧的「%s」，不是癸推的「癸推的新内容」；要更新工作区得再 git pull" % 文件内容)

    # 坑 13（静默）：clone 不带走本地身份配置，提交作者悄悄变成全局身份
    子 = 新克隆("坑13_clone身份", 配身份=False)
    码1, 名 = git(子, "config", "user.name", 允许失败=True)
    码2, 邮箱 = git(子, "config", "user.email", 允许失败=True)
    写文件(子, "说明.txt", "用默认身份提交\n")
    git(子, "add", ".")
    码, 输出 = git(子, "commit", "-m", "未配本地身份时的提交", 时间=9, 允许失败=True)
    作者 = git(子, "log", "-1", "--format=%an <%ae>", 允许失败=True)[1] if 码 == 0 else ""
    记("13", "【静默】clone 不复制本地 user.name / user.email", "git commit -m ...", 码, 输出, 类型="静默",
      说明="克隆后本地没配身份，读到的是全局身份 %s <%s>；提交作者变成「%s」，而不是源仓库里的「%s」——不报错但作者错了" % (
          名.strip(), 邮箱.strip(), 作者, 作者名))

    报错数 = len([x for x in 记录 if x["类型"] == "报错"])
    静默数 = len([x for x in 记录 if x["类型"] == "静默"])
    print("\n合计：%d 个坑（报错 %d 个，静默 %d 个：坑 12、坑 13）" % (len(记录), 报错数, 静默数))
    out = os.path.join(本目录, "报错43.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(记录, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("已写入 code/报错43.json")

    标记完成("day43_errors.py")

if __name__ == "__main__":
    main()
