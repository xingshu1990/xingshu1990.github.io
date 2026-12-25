# -*- coding: utf-8 -*-
"""第 43 课 第 7 站：用 Python 封装远程操作——class 远程协作，自动生成 协作日志43.md 与 远程清单43.json。

运行：python day43_tool.py
"""
import json
import os

from day43_common import (标题, 确保到, git, 美化, 本地仓库, 读文件, 写文件, 本目录, 标记完成)


class Git远程错误(Exception):
    """git 远程命令失败时统一抛这个错，方便调用方 except。"""


class 远程协作:
    """把一个本地仓库的远程操作包成 6 个方法。"""

    def __init__(self, 仓库路径):
        self.仓库 = 仓库路径

    def 运行(self, *参数, 允许失败=False):
        码, 输出 = git(self.仓库, *参数, 允许失败=True)
        if 码 != 0 and not 允许失败:
            raise Git远程错误("git %s 失败(%d)：%s" % (" ".join(参数), 码, 输出))
        return 码, 输出

    def 远程列表(self):
        """返回 [(名字, 地址), ...]，解析 git remote -v 的 fetch 行。"""
        结果 = []
        for 行 in self.运行("remote", "-v")[1].splitlines():
            if "(fetch)" in 行:
                名字, 剩余 = 行.split("\t", 1)
                结果.append((名字, 剩余.replace(" (fetch)", "").strip()))
        return 结果

    def 分支跟踪(self):
        """返回每个本地分支的跟踪情况：分支 / 指纹 / 上游 / 领先 / 落后 / 状态。"""
        fmt = "%(refname:short)|%(objectname:short)|%(upstream:short)|%(upstream:track)"
        结果 = []
        for 行 in self.运行("for-each-ref", "--format=" + fmt, "refs/heads")[1].splitlines():
            if not 行.strip():
                continue
            分支, 指纹, 上游, 跟踪 = (行.split("|") + ["", "", "", ""])[:4]
            领先 = 落后 = 0
            if 上游:
                码, 计数 = self.运行("rev-list", "--left-right", "--count",
                                    "%s...%s" % (分支, 上游), 允许失败=True)
                if 码 == 0 and 计数.strip():
                    领先, 落后 = [int(x) for x in 计数.split()]
            if not 上游:
                状态 = "未设上游"
            elif 跟踪.strip() == "gone":
                状态 = "上游已删除(gone)"
            elif 领先 and 落后:
                状态 = "分叉"
            elif 领先:
                状态 = "领先 %d" % 领先
            elif 落后:
                状态 = "落后 %d" % 落后
            else:
                状态 = "同步"
            结果.append({"分支": 分支, "指纹": 指纹, "上游": 上游, "领先": 领先, "落后": 落后, "状态": 状态})
        return 结果

    def 拉取(self, 远程="origin"):
        return self.运行("pull", 远程)

    def 推送(self, 远程="origin", 分支=None):
        参数 = ["push", 远程] + ([分支] if 分支 else [])
        return self.运行(*参数)

    def 抓取(self, 远程="origin", 清理=False):
        参数 = ["fetch", 远程] + (["--prune"] if 清理 else [])
        return self.运行(*参数)

    def 体检(self):
        """汇总：当前分支、工作区是否干净、远程是否可达、本地/远程分支清单。"""
        状态行 = self.运行("status", "-sb")[1].splitlines()[0]
        当前 = 状态行.split("...")[0].replace("## ", "").strip()
        脏行 = [x for x in self.运行("status", "--porcelain")[1].splitlines() if x.strip()]
        码, _ = self.运行("ls-remote", "--exit-code", "origin", "HEAD", 允许失败=True)
        跟踪 = self.分支跟踪()
        当前跟踪 = next((x for x in 跟踪 if x["分支"] == 当前), None)
        最新 = self.运行("log", "--oneline", "-1")[1].strip()
        远程分支 = [x.strip() for x in self.运行("branch", "-r")[1].splitlines() if x.strip()]
        return {
            "当前分支": 当前,
            "上游": 当前跟踪["上游"] if 当前跟踪 else "",
            "领先": 当前跟踪["领先"] if 当前跟踪 else 0,
            "落后": 当前跟踪["落后"] if 当前跟踪 else 0,
            "工作区干净": len(脏行) == 0,
            "远程可达": 码 == 0,
            "远程": [{"名字": n, "地址": u} for n, u in self.远程列表()],
            "本地分支": 跟踪,
            "远程分支": 远程分支,
            "最新提交": 最新,
        }


def 生成日志(体检, 最近提交, 输出路径):
    行 = []
    行.append("# 远程协作日志 43")
    行.append("")
    行.append("> 由 day43_tool.py 自动生成：读 git 的真实输出，不手写数字。")
    行.append("")
    行.append("## 一、体检结论")
    行.append("")
    行.append("| 项目 | 结果 |")
    行.append("|---|---|")
    行.append("| 当前分支 | %s |" % 体检["当前分支"])
    行.append("| 上游分支 | %s |" % 体检["上游"])
    行.append("| 领先 / 落后 | %d / %d |" % (体检["领先"], 体检["落后"]))
    行.append("| 工作区干净 | %s |" % 体检["工作区干净"])
    行.append("| 远程可达 | %s |" % 体检["远程可达"])
    行.append("| 最新提交 | %s |" % 体检["最新提交"])
    行.append("")
    行.append("## 二、远程地址")
    行.append("")
    行.append("| 名字 | 地址 |")
    行.append("|---|---|")
    for x in 体检["远程"]:
        行.append("| %s | %s |" % (x["名字"], x["地址"]))
    行.append("")
    行.append("## 三、本地分支跟踪表")
    行.append("")
    行.append("| 分支 | 指纹 | 上游 | 领先 | 落后 | 状态 |")
    行.append("|---|---|---|---|---|---|")
    for x in 体检["本地分支"]:
        行.append("| %s | %s | %s | %d | %d | %s |" % (
            x["分支"], x["指纹"], x["上游"] or "—", x["领先"], x["落后"], x["状态"]))
    行.append("")
    行.append("## 四、远程跟踪分支")
    行.append("")
    for x in 体检["远程分支"]:
        行.append("- `%s`" % x)
    行.append("")
    行.append("## 五、最近 5 次提交")
    行.append("")
    行.append("| 指纹 | 说明 |")
    行.append("|---|---|")
    for ln in 最近提交:
        h, _, msg = ln.partition(" ")
        行.append("| %s | %s |" % (h, msg))
    行.append("")
    文本 = "\n".join(行) + "\n"
    写文件(os.path.dirname(输出路径), os.path.basename(输出路径), 文本)
    return 文本


def main():
    标题("第 7 站：class 远程协作——把 remote / fetch / pull / push 包成方法")
    确保到("day43_tool.py")
    工具 = 远程协作(本地仓库)

    标题("1. 远程列表()")
    for 名字, 地址 in 工具.远程列表():
        print("远程：%s -> %s" % (名字, 地址))

    标题("2. 分支跟踪()")
    for x in 工具.分支跟踪():
        print("%-12s %s 上游=%-28s 领先=%d 落后=%d 状态=%s" % (
            x["分支"], x["指纹"], x["上游"] or "—", x["领先"], x["落后"], x["状态"]))

    标题("3. 拉取() 与 推送()（此刻已同步，两条都应显示无事可做）")
    码, 输出 = 工具.拉取()
    print("pull 退出码 %d：%s" % (码, 美化(输出)))
    码, 输出 = 工具.推送()
    print("push 退出码 %d：%s" % (码, 美化(输出)))

    标题("4. 抓取(清理=True) —— 等价于 git fetch origin --prune")
    码, 输出 = 工具.抓取(清理=True)
    print("fetch 退出码 %d：%s" % (码, 美化(输出) or "(无新内容)"))

    标题("5. 体检() → 写 远程清单43.json")
    体检 = 工具.体检()
    清单路径 = os.path.join(本目录, "远程清单43.json")
    with open(清单路径, "w", encoding="utf-8", newline="\n") as f:
        json.dump(体检, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(体检, ensure_ascii=False, indent=2))

    标题("6. 生成 协作日志43.md（Markdown 表格，全部来自 git 真实输出）")
    最近 = 工具.运行("log", "--oneline", "-5")[1].splitlines()
    日志路径 = os.path.join(本目录, "协作日志43.md")
    文本 = 生成日志(体检, 最近, 日志路径)
    print(文本)
    print("协作日志43.md：%d 字符 / %d 行" % (len(文本), len(文本.splitlines())))
    回读 = 读文件(本目录, "协作日志43.md")
    print("回读一致：", 回读 == 文本)

    标题("7. 故意让命令失败：捕获 Git远程错误")
    try:
        工具.运行("remote", "remove", "不存在的远程")
    except Git远程错误 as e:
        print("捕获到：%s" % 美化(str(e)).splitlines()[0])

    标记完成("day43_tool.py")

if __name__ == "__main__":
    main()
