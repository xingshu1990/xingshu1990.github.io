# -*- coding: utf-8 -*-
"""第 46 课第 3 站：git submodule 子模块——「把别人家的仓库当一本书嵌进自家书架」

生活类比：写了一份大方案，附录里要引用「公司价目表」。价目表自己也在更新，
不能整本复印进方案（会过期、会重复），只在附录贴一条「见《公司价目表》第 X 版」的
书签（gitlink 指针），需要时按书签去拿那一版。

本脚本：
  1) submodule add 把 公共库46.git 嵌到 libs/公共库，看 .gitmodules 与 160000 gitlink。
  2) 子模块内改代码提交 → 主仓库只看到「指针变了」，要再提交一次才更新书签。
  3) clone --recurse-submodules vs 裸 clone（后者得到空目录=静默坑）。
  4) 子模块内是 detached HEAD（静默坑）；重复 add 报错；git rm 后 .gitmodules 残留。
"""
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def 主线():
    C.清空演示目录()
    公共库首 = C.建公共库()
    C.建远程与主仓库()
    C.建12提交历史()
    R = C.主仓库
    SM = os.path.join(R, "libs", "公共库")
    完整 = os.path.join(C.演示目录, "克隆完整46")
    空壳 = os.path.join(C.演示目录, "克隆空壳46")

    # 1) 加子模块
    _, 加 = C.git(R, "submodule", "add", "../公共库46.git", "libs/公共库")
    gitmodules = C.读文件(R, ".gitmodules").strip()
    _, 索引 = C.git(R, "ls-files", "--stage", "libs/公共库")
    _, 状态0 = C.git(R, "submodule", "status")
    _, 子模块HEAD0 = C.git(SM, "rev-parse", "--short", "HEAD")
    C.git(R, "add", ".gitmodules", "libs/公共库")
    C.git(R, "commit", "-q", "-m", "feat: 引入公共价格库子模块", 时间=30)
    _, 主提交1 = C.git(R, "rev-parse", "--short", "HEAD")

    # 2) 在子模块内改代码并提交；主仓库只看到指针变化
    C.写文件(SM, "公共函数.py",
             "# -*- coding: utf-8 -*-\n"
             "def 打九折(原价):\n"
             "    return 原价 * 0.9\n"
             "def 打八折(原价):\n"
             "    return 原价 * 0.8\n")
    C.git(SM, "add", ".")
    C.git(SM, "commit", "-q", "-m", "feat: 公共库增加打八折", 时间=31)
    C.git(SM, "push", "-q", "origin", "main")  # 子模块的新提交必须推回公共库，否则别人 clone 拉不到
    _, 子模块HEAD1 = C.git(SM, "rev-parse", "--short", "HEAD")
    _, 主status = C.git(R, "status", "--short")
    _, 主diff = C.git(R, "diff", "--submodule")
    C.git(R, "add", "libs/公共库")
    C.git(R, "commit", "-q", "-m", "chore: 更新公共库书签指针", 时间=32)
    _, 主提交2 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 索引2 = C.git(R, "ls-files", "--stage", "libs/公共库")
    _, 状态2 = C.git(R, "submodule", "status")
    # 主仓库提交里子模块条目是一行 gitlink，不是文件内容
    _, 指针行 = C.git(R, "show", "--stat", "HEAD")

    # 3) 两种 clone 对比
    _, 克完整 = C.git(C.演示目录, "clone", "-q", "--recurse-submodules", C.主仓库, "克隆完整46")
    SM2 = os.path.join(完整, "libs", "公共库")
    完整子模块文件 = os.listdir(SM2) if os.path.isdir(SM2) else []
    _, 完整子HEAD = C.git(SM2, "rev-parse", "--short", "HEAD")
    _, 完整子分支 = C.git(SM2, "rev-parse", "--abbrev-ref", "HEAD")

    _, 克空壳 = C.git(C.演示目录, "clone", "-q", C.主仓库, "克隆空壳46")
    SM3 = os.path.join(空壳, "libs", "公共库")
    空壳子模块文件 = os.listdir(SM3) if os.path.isdir(SM3) else []
    _, 空壳status = C.git(空壳, "submodule", "status")

    # 4) 错误演示：重复添加（目录已存在且非空）
    rc_rep, out_rep = C.git(R, "submodule", "add", "../公共库46.git", "libs/公共库", 允许失败=True)

    # 5) git rm 子模块后 .gitmodules 是否残留（静默坑）
    C.git(R, "rm", "-q", "libs/公共库")
    gitmodules_残留 = os.path.exists(os.path.join(R, ".gitmodules"))
    _, 索引_rm = C.git(R, "ls-files", "--stage", "libs/公共库")

    证据 = {
        "公共库首指纹": 公共库首,
        "add回显": C.美化(加.strip()),
        "gitmodules": gitmodules,
        "gitlink初始": 索引.strip(),
        "submodule_status初始": C.美化(状态0.strip()),
        "子模块HEAD初始": 子模块HEAD0,
        "主提交1": 主提交1,
        "子模块内改后": {
            "子模块HEAD": 子模块HEAD1,
            "主仓库status": 主status.strip(),
            "主仓库diff": C.美化(主diff.strip()),
            "主提交2": 主提交2,
            "gitlink更新后": 索引2.strip(),
            "submodule_status更新后": C.美化(状态2.strip()),
            "show_stat": C.美化(指针行.strip()),
        },
        "clone对比": {
            "完整克隆": {"子模块文件": 完整子模块文件, "子模块HEAD": 完整子HEAD,
                         "子模块分支": 完整子分支.strip(), "status": C.美化(状态2.strip())},
            "空壳克隆": {"子模块文件": 空壳子模块文件, "submodule_status": C.美化(空壳status.strip())},
        },
        "重复add错误": {"退出码": rc_rep, "输出": C.美化(out_rep.strip())},
        "git_rm后": {"gitmodules残留": gitmodules_残留, "索引中gitlink": 索引_rm.strip()},
    }
    p = C.保存证据("子模块46.json", 证据)
    print("=== 第 3 站：git submodule 子模块 ===")
    print("gitlink:", 索引.strip())
    print(".gitmodules:\n" + gitmodules)
    print("子模块内改后主仓库 status:", 主status.strip(), "| diff:", 主diff.strip().replace("\n", " / "))
    print("完整克隆子模块文件:", 完整子模块文件, "| 分支:", 完整子分支.strip())
    print("空壳克隆子模块文件:", 空壳子模块文件, "| status:", 空壳status.strip())
    print("重复 add 退出码:", rc_rep, "|", out_rep.strip().splitlines()[-1] if out_rep.strip() else "")
    print("git rm 后 .gitmodules 残留:", gitmodules_残留)
    print("证据:", p)


if __name__ == "__main__":
    主线()
