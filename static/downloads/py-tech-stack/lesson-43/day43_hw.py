# -*- coding: utf-8 -*-
"""第 43 课今日作业：在自己的一套仓库里把远程协作走一遍（A~J 十项）。

运行：python day43_hw.py → 写出 code/作业结果43.json 与 code/作业日志43.md
再用 python _hw43_check.py 复核。
"""
import json
import os
import re
import shutil
import subprocess
import sys

from day43_common import (标题, git, 美化, 写文件, 读文件, 配置身份, 本目录, 作者名, 作者邮箱, 同事名, 同事邮箱, 清空目录)
from day43_tool import 远程协作

作目录 = os.path.join(本目录, "git作业43")
远程 = os.path.join(作目录, "作业远程43.git")
主仓库 = os.path.join(作目录, "作业仓库43")
克隆 = os.path.join(作目录, "作业克隆43")
同事 = os.path.join(作目录, "作业同事43")
地址 = "../作业远程43.git"


def 取指纹(输出):
    """从 [main abc1234] 说明 或 [main (root-commit) abc1234] 说明 里取出短指纹。"""
    m = re.search(r"\[[^\]]*?\b([0-9a-f]{7,40})\]", 输出)
    return m.group(1) if m else ""


def 运行程序(仓库):
    r = subprocess.run([sys.executable, "任务清单.py"], cwd=仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.rstrip()


def 新克隆(名字, 人=作者名, 邮=作者邮箱):
    路径 = os.path.join(作目录, 名字)
    git(作目录, "clone", "-c", "core.autocrlf=false", "作业远程43.git", 名字)
    配置身份(路径, 人, 邮)
    git(路径, "remote", "set-url", "origin", 地址)
    return 路径


def main():
    标题("第 43 课作业：远程协作全流程（A~J）")
    清空目录(作目录)
    os.makedirs(作目录)
    检查 = []
    指纹 = {}

    def 记(项, 值, 期望):
        通过 = 值 == 期望
        检查.append({"项": 项, "值": 值, "期望": 期望, "通过": 通过})
        print(("  ✓ " if 通过 else "  ✗ ") + "%s = %s（期望 %s）" % (项, 值, 期望))

    # A 建裸仓库 + 本地两次提交 + push -u
    git(作目录, "init", "--bare", "-b", "main", "作业远程43.git")
    os.makedirs(主仓库)
    git(主仓库, "init", "-b", "main")
    配置身份(主仓库)
    写文件(主仓库, "任务清单.py",
         '任务 = ["写周报", "开周会", "发邮件"]\n'
         'for i, x in enumerate(任务, 1):\n'
         '    print("%d. %s" % (i, x))\n')
    写文件(主仓库, "README.md", "# 作业 43\n\n远程协作练习仓库。\n")
    git(主仓库, "add", ".")
    码, out = git(主仓库, "commit", "-m", "v1：任务清单三件事", 时间=1)
    指纹["v1"] = 取指纹(out)
    写文件(主仓库, "任务清单.py",
         '任务 = ["写周报", "开周会", "发邮件", "归档"]\n'
         'for i, x in enumerate(任务, 1):\n'
         '    print("%d. %s" % (i, x))\n')
    git(主仓库, "add", ".")
    码, out = git(主仓库, "commit", "-m", "v2：增加归档", 时间=2)
    指纹["v2"] = 取指纹(out)
    git(主仓库, "remote", "add", "origin", 地址)
    码, out = git(主仓库, "push", "-u", "origin", "main", 时间=3)
    print("A push -u：", 美化(out).splitlines()[0])
    记("A1 跟踪分支", git(主仓库, "rev-parse", "--abbrev-ref", "main@{upstream}")[1], "origin/main")
    记("A2 远程提交数", len(git(远程, "log", "--oneline")[1].splitlines()), 2)
    记("A3 远程地址", git(主仓库, "remote", "get-url", "origin")[1], 地址)

    # B 克隆 → 改 → push
    新克隆("作业克隆43")
    记("B1 克隆日志数", len(git(克隆, "log", "--oneline")[1].splitlines()), 2)
    记("B2 克隆跟踪", "[origin/main]" in git(克隆, "branch", "-vv")[1].splitlines()[0], True)
    t = 读文件(克隆, "任务清单.py")
    写文件(克隆, "任务清单.py", t.replace('"归档"]', '"归档", "复盘"]'))
    git(克隆, "add", "任务清单.py")
    码, out = git(克隆, "commit", "-m", "v3：增加复盘", 时间=3)
    指纹["v3"] = 取指纹(out)
    码, out = git(克隆, "push", "origin", "main")
    记("B3 远程提交数", len(git(远程, "log", "--oneline")[1].splitlines()), 3)
    记("B4 远程有复盘", "复盘" in git(远程, "show", "main:任务清单.py")[1], True)

    # C 主仓库 pull（快进）
    前 = len(git(主仓库, "log", "--oneline")[1].splitlines())
    码, out = git(主仓库, "pull")
    后 = len(git(主仓库, "log", "--oneline")[1].splitlines())
    记("C1 pull 前提交数", 前, 2)
    记("C2 pull 后提交数", 后, 3)
    记("C3 快进关键字", "Fast-forward" in out, True)
    记("C4 工作区含复盘", "复盘" in 读文件(主仓库, "任务清单.py"), True)
    记("C5 程序输出含复盘", "复盘" in 运行程序(主仓库), True)

    # D 同事推送 v4；主仓库 fetch 后不动、pull 后才动
    新克隆("作业同事43", 同事名, 同事邮箱)
    t = 读文件(同事, "任务清单.py")
    写文件(同事, "任务清单.py", t.replace('"复盘"]', '"复盘", "总结"]'))
    git(同事, "add", "任务清单.py")
    码, out = git(同事, "commit", "-m", "v4：增加总结", 时间=4)
    指纹["v4"] = 取指纹(out)
    码, out = git(同事, "push", "origin", "main")
    码, out = git(主仓库, "fetch", "origin")
    记("D1 fetch 后落后", git(主仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1].replace("\t", "/"), "0/1")
    记("D2 fetch 后工作区未变", "总结" in 读文件(主仓库, "任务清单.py"), False)
    记("D3 fetch 后状态提示", "[behind 1]" in git(主仓库, "status", "-sb")[1], True)
    码, out = git(主仓库, "pull")
    记("D4 pull 后含总结", "总结" in 读文件(主仓库, "任务清单.py"), True)
    记("D5 pull 后同步", git(主仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1].replace("\t", "/"), "0/0")

    # E 功能分支：push -u → 克隆端 switch 跟踪 → 合并 → 删远程分支 → prune
    git(主仓库, "switch", "-c", "feature/统计")
    t = 读文件(主仓库, "任务清单.py")
    写文件(主仓库, "任务清单.py", t.replace('print("%d. %s" % (i, x))', 'print("%d. %s" % (i, x))\nprint("共", len(任务), "件")'))
    git(主仓库, "add", "任务清单.py")
    码, out = git(主仓库, "commit", "-m", "feature：打印任务总数", 时间=5)
    指纹["feature"] = 取指纹(out)
    码, out = git(主仓库, "push", "-u", "origin", "feature/统计")
    记("E1 功能分支上游", git(主仓库, "rev-parse", "--abbrev-ref", "feature/统计@{upstream}")[1], "origin/feature/统计")
    码, out = git(克隆, "fetch", "origin")
    记("E2 克隆看到远程功能分支", "origin/feature/统计" in git(克隆, "branch", "-r")[1], True)
    码, out = git(克隆, "switch", "feature/统计")
    记("E3 克隆自动跟踪", "origin/feature/统计" in git(克隆, "branch", "-vv")[1].splitlines()[0], True)
    记("E4 克隆端输出含共", "共 6 件" in 运行程序(克隆), True)
    git(克隆, "switch", "main")
    git(主仓库, "switch", "main")
    记("E5 main 合并前无共", "共 6 件" in 运行程序(主仓库), False)
    码, out = git(主仓库, "merge", "--no-ff", "feature/统计", "-m", "合并 feature/统计：打印任务总数", 时间=6)
    指纹["merge1"] = git(主仓库, "rev-parse", "--short", "HEAD")[1]
    记("E6 合并后有共", "共 6 件" in 运行程序(主仓库), True)
    码, out = git(主仓库, "push", "origin", "main")
    码, out = git(克隆, "pull")
    记("E7 克隆 pull 后有共", "共 6 件" in 运行程序(克隆), True)
    码, out = git(主仓库, "push", "origin", "--delete", "feature/统计")
    记("E8 删远程分支输出", "[deleted]" in out, True)
    码, out = git(克隆, "fetch", "--prune", "origin")
    记("E9 prune 后远程无功能分支", "feature/统计" in git(克隆, "branch", "-r")[1], False)
    记("E10 克隆本地分支 gone", "gone" in git(克隆, "branch", "-vv")[1], True)
    git(主仓库, "branch", "-d", "feature/统计")

    # F 冲突：两人改同一行
    t = 读文件(主仓库, "任务清单.py")
    写文件(主仓库, "任务清单.py", t.replace('"写周报"', '"写周报（周五前）"'))
    git(主仓库, "add", "任务清单.py")
    码, out = git(主仓库, "commit", "-m", "v5：周报写清截止时间", 时间=7)
    指纹["v5"] = 取指纹(out)
    码, out = git(主仓库, "push", "origin", "main")
    t = 读文件(同事, "任务清单.py")
    写文件(同事, "任务清单.py", t.replace('"写周报"', '"写周报（周一交）"'))
    git(同事, "add", "任务清单.py")
    码, out = git(同事, "commit", "-m", "v5b：周报改成周一交", 时间=8)
    指纹["v5b"] = 取指纹(out)
    码, out = git(同事, "push", "origin", "main", 允许失败=True)
    记("F1 同事 push 被拒退出码", 码, 1)
    记("F2 被拒原因", "rejected" in out and "fetch first" in out, True)
    码, out = git(同事, "pull", "--no-rebase", 允许失败=True)
    记("F3 pull 冲突退出码", 码, 1)
    记("F4 冲突关键字", "CONFLICT (content)" in out, True)
    记("F5 状态 UU", "UU 任务清单.py" in git(同事, "status", "-sb")[1], True)
    冲突文本 = 读文件(同事, "任务清单.py")
    记("F6 文件含冲突标记", "<<<<<<<" in 冲突文本 and ">>>>>>>" in 冲突文本, True)
    合并后 = 冲突文本.replace('<<<<<<< HEAD\n任务 = ["写周报（周一交）", "开周会", "发邮件", "归档", "复盘", "总结"]\n=======\n'
                          '任务 = ["写周报（周五前）", "开周会", "发邮件", "归档", "复盘", "总结"]\n>>>>>>> ',
                          '')
    # 用更稳的方式：只保留「周五前」这一版
    行们 = []
    for 行 in 冲突文本.splitlines():
        if 行.startswith("<<<<<<< "):
            continue
        if 行.startswith("======="):
            continue
        if 行.startswith(">>>>>>> "):
            continue
        行们.append(行)
    解决 = "\n".join(x for x in 行们 if "周一交" not in x) + "\n"
    写文件(同事, "任务清单.py", 解决)
    git(同事, "add", "任务清单.py")
    码, out = git(同事, "commit", "-m", "合并：周报统一为周五前", 时间=9)
    指纹["merge2"] = git(同事, "rev-parse", "--short", "HEAD")[1]
    记("F7 合并提交无文件行", "1 file changed" in out, False)
    码, out = git(同事, "push", "origin", "main")
    记("F8 同事再推成功", 码, 0)
    码, out = git(主仓库, "pull")
    记("F9 主仓库 pull 后含周五前", "周五前" in 读文件(主仓库, "任务清单.py"), True)
    记("F10 两仓库文件一致", 读文件(主仓库, "任务清单.py") == 读文件(同事, "任务清单.py"), True)
    记("F11 主仓库输出无周一交", "周一交" in 运行程序(主仓库), False)
    码, out = git(克隆, "pull")
    记("F12 克隆 pull 后与主仓库一致", 读文件(克隆, "任务清单.py") == 读文件(主仓库, "任务清单.py"), True)

    # G 用 远程协作 类做体检
    工具 = 远程协作(主仓库)
    体检 = 工具.体检()
    记("G1 当前分支", 体检["当前分支"], "main")
    记("G2 上游", 体检["上游"], "origin/main")
    记("G3 领先", 体检["领先"], 0)
    记("G4 落后", 体检["落后"], 0)
    记("G5 工作区干净", 体检["工作区干净"], True)
    记("G6 远程可达", 体检["远程可达"], True)

    # H 统计
    日志 = git(远程, "log", "--oneline", "--all")[1].splitlines()
    总数 = len(日志)
    合并数 = int(git(远程, "rev-list", "--merges", "--count", "--all")[1].strip())
    类型 = git(远程, "cat-file", "--batch-check=%(objecttype)", "--batch-all-objects")[1].split()
    记("H1 总提交", 总数, 9)
    记("H2 合并提交", 合并数, 2)
    记("H3 非合并提交", 总数 - 合并数, 7)
    记("H4 合并占比", "%.1f%%" % (合并数 / 总数 * 100), "22.2%")
    记("H5 对象总数", len(类型), 24)
    记("H6 远程分支只剩 main", len(git(远程, "branch", "--list")[1].splitlines()), 1)

    # 写 作业日志43.md
    日志路径 = os.path.join(本目录, "作业日志43.md")
    from day43_tool import 生成日志
    最近 = git(主仓库, "log", "--oneline", "-5")[1].splitlines()
    文本 = 生成日志(体检, 最近, 日志路径)
    记("I1 作业日志超过 500 字符", len(文本) > 500, True)
    记("I2 作业日志含跟踪表", "| main |" in 文本 and "| origin/main |" in 文本, True)

    通过数 = len([x for x in 检查 if x["通过"]])
    结果 = {
        "指纹": 指纹,
        "检查": 检查,
        "通过": 通过数,
        "总数": len(检查),
        "远程对象数": len(类型),
        "远程提交数": 总数,
        "合并提交数": 合并数,
    }
    out_path = os.path.join(本目录, "作业结果43.json")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(结果, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("\n指纹：", json.dumps(指纹, ensure_ascii=False))
    print("作业自检：%d / %d 项通过 ｜ 已写入 作业结果43.json" % (通过数, len(检查)))
    print("作业日志43.md：%d 字符" % len(文本))
    if 通过数 != len(检查):
        sys.exit(1)


if __name__ == "__main__":
    main()
