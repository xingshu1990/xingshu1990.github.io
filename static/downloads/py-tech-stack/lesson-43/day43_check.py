# -*- coding: utf-8 -*-
"""第 43 课自检：不重跑业务脚本，只读仓库真实状态与已生成的证据文件，逐项核对。

运行：python day43_check.py → 自检结果：N / N 项通过
"""
import json
import os
import subprocess
import sys

from day43_common import (标题, 确保到, git, 读文件, 本目录, 演示目录, 远程仓库, 本地仓库,
                         克隆仓库, 同事仓库, 标记完成)

结果 = []


def 查(名, 条件, 实际=""):
    结果.append((名, bool(条件), str(实际)))
    print(("PASS " if 条件 else "FAIL ") + 名 + (" | " + str(实际) if 实际 != "" else ""))


def 跟踪数(仓库):
    return git(仓库, "rev-list", "--left-right", "--count", "main...origin/main")[1].replace("\t", "/")


def main():
    标题("第 43 课自检：远程协作全链路")
    确保到("day43_check.py")

    # A 远程与推送（站 2）
    print("\n--- A 远程与推送（8）---")
    查("A1 裸仓库没有 .git 子目录", not os.path.exists(os.path.join(远程仓库, ".git")))
    查("A2 裸仓库 HEAD 指向 main",
      open(os.path.join(远程仓库, "HEAD"), encoding="utf-8").read().strip() == "ref: refs/heads/main")
    urls = git(本地仓库, "remote", "-v")[1]
    查("A3 origin fetch 地址", "origin\t../远程仓库43.git (fetch)" in urls)
    查("A4 origin push 地址", "origin\t../远程仓库43.git (push)" in urls)
    查("A5 本地 main 跟踪 origin/main",
      git(本地仓库, "rev-parse", "--abbrev-ref", "main@{upstream}")[1] == "origin/main")
    查("A6 远程 main 指纹 a37f129", git(远程仓库, "rev-parse", "--short", "main")[1] == "a37f129")
    查("A7 本地 main 指纹 a37f129", git(本地仓库, "rev-parse", "--short", "main")[1] == "a37f129")
    查("A8 远程 9 次提交 / 2 次合并",
      (len(git(远程仓库, "log", "--oneline", "--all")[1].splitlines()),
       int(git(远程仓库, "rev-list", "--merges", "--count", "--all")[1])) == (9, 2))

    # B 克隆与快进（站 3）
    print("\n--- B 克隆与快进（6）---")
    查("B1 克隆 origin 地址", git(克隆仓库, "remote", "get-url", "origin")[1] == "../远程仓库43.git")
    查("B2 克隆 main 跟踪 origin/main",
      git(克隆仓库, "rev-parse", "--abbrev-ref", "main@{upstream}")[1] == "origin/main")
    查("B3 克隆历史含 v3 04714b0", "04714b0" in git(克隆仓库, "log", "--oneline", "--all")[1])
    查("B4 本地历史含 v3 04714b0", "04714b0" in git(本地仓库, "log", "--oneline")[1])
    查("B5 本地 作品线.py 含 好评数", "好评数" in 读文件(本地仓库, "作品线.py"))
    查("B6 克隆与本地 作品线.py 一致", 读文件(克隆仓库, "作品线.py") == 读文件(本地仓库, "作品线.py"))

    # C fetch vs pull（站 4）
    print("\n--- C fetch 与 pull（5）---")
    查("C1 本地 作品线.py 含 差评数", "差评数" in 读文件(本地仓库, "作品线.py"))
    查("C2 本地历史含 v4 7014026", "7014026" in git(本地仓库, "log", "--oneline")[1])
    查("C3 同事仓库停在 07e3a1e（合并 1）", git(同事仓库, "rev-parse", "--short", "HEAD")[1] == "07e3a1e")
    查("C4 同事未再 fetch：origin/main 仍停在 07e3a1e", git(同事仓库, "rev-parse", "--short", "origin/main")[1] == "07e3a1e", git(同事仓库, "rev-parse", "--short", "origin/main")[1])
    查("C5 本地与远程同步 0/0", 跟踪数(本地仓库) == "0/0", 跟踪数(本地仓库))

    # D 冲突与合并（站 5）
    print("\n--- D 非快进、冲突与合并（7）---")
    日志 = git(远程仓库, "log", "--oneline", "--all")[1]
    查("D1 远程历史含合并 1 07e3a1e", "07e3a1e" in 日志)
    查("D2 07e3a1e 有两个父提交", len(git(远程仓库, "rev-list", "--parents", "-n", "1", "07e3a1e")[1].split()) == 3)
    远程文件 = git(远程仓库, "show", "main:作品线.py")[1]
    查("D3 远程 作品线.py 用 字/条", "字/条" in 远程文件)
    查("D4 远程 作品线.py 不再用旧文案", '平均字数：%.2f" % (总字数 / len(留言))' not in 远程文件)
    查("D5 本地历史含合并 07e3a1e", "07e3a1e" in git(本地仓库, "log", "--oneline")[1])
    查("D6 本地文件含 差评数与导出文本", "差评数" in 读文件(本地仓库, "作品线.py") and "导出文本" in 读文件(本地仓库, "作品线.py"))
    r = subprocess.run([sys.executable, "作品线.py"], cwd=本地仓库, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    输出 = r.stdout
    查("D7 程序输出 5 行正确",
      "留言数： 5" in 输出 and "平均字数：4.00 字/条" in 输出 and "差评： 1" in 输出 and "导出：" in 输出)

    # E 远程分支（站 6）
    print("\n--- E 远程分支（6）---")
    查("E1 本地无 feature/导出 分支", "feature/导出" not in git(本地仓库, "branch", "-a")[1])
    查("E2 克隆远程分支无 feature/导出", "feature/导出" not in git(克隆仓库, "branch", "-r")[1])
    查("E3 克隆本地 feature/导出 显示 gone", "gone" in git(克隆仓库, "branch", "-vv")[1])
    查("E4 远程历史含功能提交 8afa341", "8afa341" in 日志)
    查("E5 a37f129 有两个父提交", len(git(远程仓库, "rev-list", "--parents", "-n", "1", "a37f129")[1].split()) == 3)
    查("E6 远程 main 含 导出文本", "导出文本" in 远程文件)

    # F 工具与日志（站 7）
    print("\n--- F 远程协作类与日志（9）---")
    qp = os.path.join(本目录, "远程清单43.json")
    查("F1 远程清单43.json 存在", os.path.exists(qp))
    清单 = json.load(open(qp, encoding="utf-8")) if os.path.exists(qp) else {}
    查("F2 当前分支 main", 清单.get("当前分支") == "main")
    查("F3 上游 origin/main", 清单.get("上游") == "origin/main")
    查("F4 领先 0 / 落后 0", (清单.get("领先"), 清单.get("落后")) == (0, 0))
    查("F5 工作区干净且远程可达", 清单.get("工作区干净") is True and 清单.get("远程可达") is True)
    查("F6 远程列表 origin 地址", 清单.get("远程") == [{"名字": "origin", "地址": "../远程仓库43.git"}])
    查("F7 最新提交 a37f129", 清单.get("最新提交", "").startswith("a37f129 合并 feature/导出"))
    lp = os.path.join(本目录, "协作日志43.md")
    文 = open(lp, encoding="utf-8").read() if os.path.exists(lp) else ""
    查("F8 协作日志43.md 659 字符 / 42 行", len(文) == 659 and len(文.splitlines()) == 42,
      "%d 字符 / %d 行" % (len(文), len(文.splitlines())))
    查("F9 日志跟踪表行同步", "| main | a37f129 | origin/main | 0 | 0 | 同步 |" in 文)

    # G 手算（站 8）
    print("\n--- G 手算 10 段（12）---")
    hp = os.path.join(本目录, "手算43.json")
    查("G1 手算43.json 存在且 10 项", os.path.exists(hp) and len(json.load(open(hp, encoding="utf-8"))) == 10)
    H = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    查("G2 提交 9 = 7 + 2，占 22.2%",
      H.get("1_提交计数", {}).get("总提交") == 9 and H.get("1_提交计数", {}).get("合并占比") == "22.2%")
    查("G3 对象 9 commit + 7 tree + 9 blob = 25",
      (H.get("2_对象分布", {}).get("commit"), H.get("2_对象分布", {}).get("tree"),
       H.get("2_对象分布", {}).get("blob"), H.get("2_对象分布", {}).get("合计")) == (9, 7, 9, 25))
    查("G4 裸仓库 31.06 KB", H.get("3_仓库体积", {}).get("裸KB") == 31.06)
    查("G5 本地 .git 35.59 KB", H.get("3_仓库体积", {}).get("本地KB") == 35.59)
    查("G6 克隆 .git 34.28 KB", H.get("3_仓库体积", {}).get("克隆KB") == 34.28)
    查("G7 克隆 ÷ 裸 = 1.104", H.get("3_仓库体积", {}).get("克隆比裸") == 1.104)
    查("G8 工作区 727 字节、50.13 倍",
      H.get("4_工作区对比", {}).get("工作区字节") == 727 and H.get("4_工作区对比", {}).get("倍数") == 50.13)
    查("G9 作品线 222→595 字节、168.0%",
      H.get("5_代码增长", {}).get("首") == 222 and H.get("5_代码增长", {}).get("末") == 595
      and H.get("5_代码增长", {}).get("增幅") == "168.0%")
    查("G10 撞车上界 1.34e-07", abs(H.get("6_指纹撞车", {}).get("撞车上界", 0) - 1.34e-07) < 1e-9, H.get("6_指纹撞车", {}).get("撞车上界"))
    查("G11 增量 3/25 = 12.0%", H.get("7_增量推送", {}).get("占比") == "12.0%")
    查("G12 协作 30 次/周、108 KB",
      H.get("9_协作算术", {}).get("每周推送") == 30 and H.get("9_协作算术", {}).get("每周KB") == 108.0)

    # H 报错（站 9）
    print("\n--- H 13 个坑（6）---")
    ep = os.path.join(本目录, "报错43.json")
    E = json.load(open(ep, encoding="utf-8")) if os.path.exists(ep) else []
    查("H1 报错43.json 存在且 13 条", len(E) == 13)
    查("H2 报错 11 个 + 静默 2 个",
      (len([x for x in E if x["类型"] == "报错"]), len([x for x in E if x["类型"] == "静默"])) == (11, 2))
    codes = {x["编号"]: x["退出码"] for x in E}
    查("H3 退出码 01/02/03/04/05 对应 128/1/1/3/1",
      (codes.get("01"), codes.get("02"), codes.get("03"), codes.get("04"), codes.get("05")) == (128, 1, 1, 3, 1))
    查("H4 退出码 06~11 对应 128/128/1/128/2/128",
      (codes.get("06"), codes.get("07"), codes.get("08"), codes.get("09"), codes.get("10"), codes.get("11")) == (128, 128, 1, 128, 2, 128))
    查("H5 坑02 非裸被拒", "refusing to update checked out branch" in E[1]["完整输出"] if len(E) > 1 else False)
    查("H6 坑09 分离 HEAD 报错", "You are not currently on a branch" in E[8]["完整输出"] if len(E) > 8 else False)

    # I 产出文件
    print("\n--- I 证据文件（4）---")
    outs = ["_out43_remote.txt", "_out43_clone.txt", "_out43_fetch.txt", "_out43_conflict.txt",
            "_out43_branch.txt", "_out43_tool.txt", "_out43_handcalc.txt", "_out43_errors.txt"]
    LESSONS = os.path.join(os.path.dirname(本目录), "lessons")
    查("I1 8 份实跑输出都在 lessons/", all(os.path.exists(os.path.join(LESSONS, x)) for x in outs))
    查("I2 报错输出含 13 个坑", "合计：13 个坑（报错 11 个，静默 2 个" in open(os.path.join(LESSONS, "_out43_errors.txt"), encoding="utf-8").read())
    查("I3 工作区三个仓库都干净",
      all(git(x, "status", "--porcelain")[1].strip() == "" for x in (本地仓库, 克隆仓库, 同事仓库)))
    查("I4 演示目录里 4 个仓库齐",
      all(os.path.isdir(x) for x in (远程仓库, 本地仓库, 克隆仓库, 同事仓库)))

    过 = sum(1 for _, ok, _ in 结果 if ok)
    失败 = [n for n, ok, _ in 结果 if not ok]
    print("\n自检结果：%d / %d 项通过" % (过, len(结果)))
    if 失败:
        print("未通过：", 失败)
    out = os.path.join(本目录, "自检43.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"通过": 过, "总数": len(结果), "失败": 失败,
                   "明细": [{"项": n, "通过": ok, "实际": v} for n, ok, v in 结果]}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if 过 != len(结果):
        sys.exit(1)
    标记完成("day43_check.py")


if __name__ == "__main__":
    main()
