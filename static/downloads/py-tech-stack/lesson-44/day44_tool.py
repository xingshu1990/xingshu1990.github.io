# -*- coding: utf-8 -*-
"""第 44 课：把 PR 流程与发布流程封装成两个类。

- PR机器人：提PR / 刷新PR / 评审 / 检查(CI) / 合并 / 关闭 / 查看 / 清单
  它扮演 GitHub 上的「合并按钮 + 分支保护 + CI」三样东西，规则写死在 合并() 的几道闸门里。
- 发布管理：打标签 / 推送标签 / 发布 / 标签列表 / 发布说明 / 标签信息
  它扮演「发布脚本」：核对 版本.txt、核对本地是不是最新 main、打附注标签、推送。

直接运行本脚本（第 5 站）：把演示仓库里所有 PR 记录和标签导出成 PR清单44.json 与 协作日志44.md。
"""
import json
import os
import re
import subprocess
import sys

from day44_common import (作者名, 写证据, 记录目录, 学员仓库, 美化, 机器人仓库,
                        机器人邮箱, 演示目录, 读文件, 远程仓库, 标题, 确保到, 短, git,
                        标记完成, 评审名)


class PR错误(Exception):
    """PR 流程被分支保护规则拦下时抛出的错误。"""


class 发布错误(Exception):
    """发布前检查不通过时抛出的错误。"""


class PR机器人:
    def __init__(self, 远程=远程仓库, 工作区=机器人仓库, 记录路径=记录目录, 源仓库=学员仓库):
        self.远程 = 远程
        self.工作区 = 工作区
        self.记录目录 = 记录路径
        self.源仓库 = 源仓库
        os.makedirs(self.记录目录, exist_ok=True)

    # ---------- 小工具 ----------
    def _路径(self, 编号):
        return os.path.join(self.记录目录, "PR-%02d.json" % 编号)

    def 读记录(self, 编号):
        with open(self._路径(编号), encoding="utf-8") as f:
            return json.load(f)

    def 写记录(self, 记录):
        with open(self._路径(记录["编号"]), "w", encoding="utf-8") as f:
            json.dump(记录, f, ensure_ascii=False, indent=1)

    def 跑(self, *参数, 时间=None, 允许失败=False):
        return git(self.工作区, *参数, 时间=时间, 允许失败=允许失败)

    def _拉PR引用(self, 编号):
        self.跑("fetch", "origin", "+refs/pull/%d/head:refs/remotes/origin/pr/%d" % (编号, 编号))
        return self.跑("rev-parse", "--short", "refs/remotes/origin/pr/%d" % 编号)[1].strip()

    # ---------- ① 提 PR ----------
    def 提PR(self, 编号, 标题文本, 作者, 源分支, 时间):
        """把学员仓库的源分支推到远程 refs/pull/N/head（GitHub 上 PR 的存放位置），并建一张 PR 单。"""
        _, 推送输出 = git(self.源仓库, "push", "origin", "%s:refs/pull/%d/head" % (源分支, 编号), 时间=时间)
        提交 = self._拉PR引用(编号)
        记录 = {
            "编号": 编号, "标题": 标题文本, "作者": 作者, "源分支": 源分支, "目标分支": "main",
            "状态": "待评审", "提交": 提交, "评审": [], "检查": None, "合并提交": None,
            "记录": ["提PR：%s 把 %s 推到 refs/pull/%d/head（%s）" % (作者, 源分支, 编号, 提交)],
        }
        self.写记录(记录)
        return 记录, 推送输出

    # ---------- ② 刷新 PR（源分支更新后重新推 refs/pull/N/head） ----------
    def 刷新PR(self, 编号, 时间):
        """重新抓 PR 引用；如果提交变了，说明作者改了代码 → 旧评审与旧 CI 全部作废（dismiss stale reviews）。"""
        记录 = self.读记录(编号)
        新提交 = self._拉PR引用(编号)
        if 新提交 == 记录["提交"]:
            return False
        旧提交 = 记录["提交"]
        记录["历史"] = 记录.get("历史", [])
        记录["历史"].append("提交更新：%s → %s（旧评审 %d 条、旧检查 %s 已作废）" % (
            旧提交, 新提交, len(记录["评审"]), "有" if 记录["检查"] else "无"))
        记录["提交"] = 新提交
        记录["评审"] = []
        记录["检查"] = None
        记录["状态"] = "待评审"
        记录["记录"].append("刷新PR：提交 %s → %s，评审与检查清空，需要重新评审" % (旧提交, 新提交))
        self.写记录(记录)
        return True

    # ---------- ③ 评审 ----------
    def 评审(self, 编号, 评审人, 结论, 意见, 时间):
        """记一条评审。作者给自己点「通过」不算数（有效=False）。"""
        记录 = self.读记录(编号)
        有效 = (评审人 != 记录["作者"]) and (结论 == "通过")
        记录["评审"].append({"评审人": 评审人, "结论": 结论, "意见": 意见, "有效": 有效})
        记录["记录"].append("评审：%s %s（%s）%s" % (评审人, 结论, 意见, "" if 有效 else " → 无效票"))
        self.写记录(记录)
        return 有效

    # ---------- ④ CI 检查：把 PR 提交取出来，在干净检出上跑单元测试 ----------
    def 检查(self, 编号, 时间):
        记录 = self.读记录(编号)
        self._拉PR引用(编号)
        self.跑("checkout", "--detach", "--force", "refs/remotes/origin/pr/%d" % 编号)
        环境 = os.environ.copy()
        环境["PYTHONIOENCODING"] = "utf-8"
        r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=self.工作区,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=环境)
        输出 = (r.stdout + r.stderr).strip()
        m = re.search(r"Ran (\d+) tests?", 输出)
        数量 = int(m.group(1)) if m else 0
        失败 = re.search(r"failures=(\d+)", 输出)
        失败数 = int(失败.group(1)) if 失败 else 0
        通过 = (r.returncode == 0)
        摘要 = "Ran %d tests → %s" % (数量, "OK" if 通过 else "FAILED (failures=%d)" % 失败数)
        self.跑("switch", "main")
        记录["检查"] = {"通过": 通过, "摘要": 摘要, "测试数": 数量, "失败数": 失败数}
        记录["记录"].append("检查：%s" % 摘要)
        self.写记录(记录)
        return 记录["检查"]

    # ---------- ⑤ 合并：四道闸门 ----------
    def 合并(self, 编号, 时间):
        记录 = self.读记录(编号)
        if 记录["状态"] != "待评审":
            raise PR错误("PR #%d 状态是「%s」，不能合并" % (编号, 记录["状态"]))
        有效通过 = [x for x in 记录["评审"] if x["有效"]]
        if not 有效通过:
            raise PR错误("PR #%d 需要至少 1 名非作者评审通过（当前有效 0 票）" % 编号)
        if not 记录["检查"] or not 记录["检查"]["通过"]:
            raise PR错误("PR #%d 的 CI 检查未通过（%s），禁止合并" % (
                编号, 记录["检查"]["摘要"] if 记录["检查"] else "还没跑检查"))
        self.跑("fetch", "origin", "--prune")
        self._拉PR引用(编号)
        rc, _ = self.跑("merge-base", "--is-ancestor", "origin/main",
                       "refs/remotes/origin/pr/%d" % 编号, 允许失败=True)
        if rc != 0:
            落后 = self.跑("rev-list", "--count", "refs/remotes/origin/pr/%d..origin/main" % 编号)[1].strip()
            raise PR错误("PR #%d 源分支落后 main %s 个提交，请先 git rebase origin/main 再合并" % (编号, 落后))
        self.跑("switch", "main")
        self.跑("reset", "--hard", "origin/main")
        rc, 输出 = self.跑("merge", "--no-ff", "--no-edit", "refs/remotes/origin/pr/%d" % 编号,
                          "-m", "Merge PR #%d: %s" % (编号, 记录["标题"]), 时间=时间, 允许失败=True)
        if rc != 0:
            self.跑("merge", "--abort", 允许失败=True)
            raise PR错误("PR #%d 与 main 有冲突，无法自动合并：%s" % (编号, 输出.splitlines()[0] if 输出 else ""))
        rc, 推送输出 = self.跑("push", "origin", "main", 时间=时间, 允许失败=True)
        if rc != 0:
            raise PR错误("PR #%d 合并提交被远程拒绝：%s" % (编号, 推送输出.splitlines()[-1]))
        合并提交 = 短(self.工作区, "HEAD")
        记录["状态"] = "已合并"
        记录["合并提交"] = 合并提交
        rc2, 删输出 = self.跑("push", "origin", "--delete", 记录["源分支"], 允许失败=True)
        记录["删除源分支"] = ("- [deleted] " + 记录["源分支"]) if rc2 == 0 else "源分支已不存在"
        记录["合并推送"] = chr(10).join(x for x in 美化(推送输出).splitlines() if x.strip())
        记录["记录"].append("合并：Merge PR #%d → %s；推送 main 成功；%s" % (
            编号, 合并提交, 记录["删除源分支"]))
        self.写记录(记录)
        return 合并提交

    # ---------- ⑥ 关闭 ----------
    def 关闭(self, 编号, 原因):
        记录 = self.读记录(编号)
        记录["状态"] = "已关闭"
        记录["记录"].append("关闭：%s" % 原因)
        self.写记录(记录)
        return 记录

    def 查看(self, 编号):
        return self.读记录(编号)

    def 清单(self):
        结果 = []
        for 名 in sorted(os.listdir(self.记录目录)):
            if 名.startswith("PR-") and 名.endswith(".json"):
                with open(os.path.join(self.记录目录, 名), encoding="utf-8") as f:
                    结果.append(json.load(f))
        return sorted(结果, key=lambda x: x["编号"])


class 发布管理:
    """发布脚本：核对版本文件 → 核对本地 main 是否最新 → 打附注标签 → 推送标签。"""

    def __init__(self, 仓库=学员仓库, 远程=远程仓库):
        self.仓库 = 仓库
        self.远程 = 远程

    def 版本文件(self):
        return 读文件(self.仓库, "版本.txt").strip()

    def 打标签(self, 版本号, 说明, 时间):
        if not re.fullmatch(r"v\d+\.\d+\.\d+", 版本号):
            raise 发布错误("版本号必须形如 v主.次.修：%s" % 版本号)
        文件版本 = self.版本文件()
        if 版本号[1:] != 文件版本:
            raise 发布错误("版本.txt 是 %s，标签却是 %s，两者不一致，拒绝发布" % (文件版本, 版本号))
        git(self.仓库, "fetch", "origin", "--tags")
        本地 = git(self.仓库, "rev-parse", "HEAD")[1].strip()
        远程 = git(self.仓库, "rev-parse", "origin/main")[1].strip()
        if 本地 != 远程:
            raise 发布错误("本地 main（%s）不是最新 origin/main（%s），先 git pull --no-rebase 再发布" % (本地[:7], 远程[:7]))
        rc, _ = git(self.仓库, "rev-parse", "-q", "--verify", "refs/tags/" + 版本号, 允许失败=True)
        if rc == 0:
            raise 发布错误("标签 %s 已存在，标签不可变，不能重打" % 版本号)
        git(self.仓库, "tag", "-a", 版本号, "-m", 说明, 时间=时间)
        return git(self.仓库, "rev-parse", "--short", 版本号 + "^{commit}")[1].strip()

    def 推送标签(self, 版本号, 时间):
        return git(self.仓库, "push", "origin", 版本号, 时间=时间, 允许失败=True)

    def 发布(self, 版本号, 说明, 时间):
        目标 = self.打标签(版本号, 说明, 时间)
        rc, 输出 = self.推送标签(版本号, 时间)
        if rc != 0:
            raise 发布错误("标签推送被拒：%s" % 输出)
        return {"版本号": 版本号, "说明": 说明, "目标提交": 目标, "推送输出": 美化(输出)}

    def 标签列表(self):
        return git(self.仓库, "tag", "--sort=-v:refname")[1].splitlines()

    def 发布说明(self, 旧标签, 新标签):
        """从两次发布之间的提交生成发布说明（跳过合并提交，避免重复列同一条）。"""
        return git(self.仓库, "log", "--no-merges", "--pretty=format:- %s", "%s..%s" % (旧标签, 新标签))[1].splitlines()

    def 标签信息(self, 版本号):
        return {
            "对象类型": git(self.仓库, "cat-file", "-t", 版本号)[1].strip(),
            "指向提交": git(self.仓库, "rev-parse", "--short", 版本号 + "^{commit}")[1].strip(),
            "对象字节": int(git(self.仓库, "cat-file", "-s", 版本号)[1].strip()),
        }


def 导出清单(机器人, 发布官, 额外=None):
    """把 PR 记录 + 标签清单导出成 PR清单44.json 与 协作日志44.md。"""
    记录们 = 机器人.清单()
    汇总 = {
        "PR总数": len(记录们),
        "已合并": sum(1 for x in 记录们 if x["状态"] == "已合并"),
        "已关闭": sum(1 for x in 记录们 if x["状态"] == "已关闭"),
        "评审总条数": sum(len(x["评审"]) for x in 记录们),
        "有效评审条数": sum(1 for x in 记录们 for y in x["评审"] if y["有效"]),
        "检查次数": sum(1 for x in 记录们 if x["检查"]),
        "CI失败次数": sum(1 for x in 记录们 if x["检查"] and not x["检查"]["通过"]),
        "合并提交": [x["合并提交"] for x in 记录们 if x["合并提交"]],
    }
    标签们 = []
    for 版本号 in reversed(发布官.标签列表()):
        信息 = 发布官.标签信息(版本号)
        信息["版本号"] = 版本号
        标签们.append(信息)
    数据 = {"汇总": 汇总, "PR": 记录们, "标签": 标签们}
    if 额外:
        数据.update(额外)
    写证据("PR清单44.json", 数据)

    行 = ["# 协作日志（第 44 课演示仓库）", "",
          "| PR | 标题 | 作者 | 状态 | 提交 | 有效评审 | CI | 合并提交 |",
          "|---|---|---|---|---|---|---|---|"]
    for x in 记录们:
        有效 = sum(1 for y in x["评审"] if y["有效"])
        ci = x["检查"]["摘要"] if x["检查"] else "未检查"
        行.append("| #%d | %s | %s | %s | %s | %d | %s | %s |" % (
            x["编号"], x["标题"], x["作者"], x["状态"], x["提交"], 有效, ci, x["合并提交"] or "—"))
    行 += ["", "## 标签清单（按版本从新到旧）", "", "| 版本 | 类型 | 指向提交 | 标签对象字节 |", "|---|---|---|---|"]
    for t in sorted(标签们, key=lambda z: [int(n) for n in z["版本号"][1:].split(".")], reverse=True):
        行.append("| %s | %s | %s | %d |" % (t["版本号"], t["对象类型"], t["指向提交"], t["对象字节"]))
    行 += ["", "汇总：" + json.dumps(汇总, ensure_ascii=False)]
    日志 = "\n".join(行) + "\n"
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "协作日志44.md"), "w", encoding="utf-8") as f:
        f.write(日志)
    return 数据, 日志


if __name__ == "__main__":
    确保到("day44_tool.py")
    标题("第 5 站：导出 PR 清单与协作日志")
    机器人 = PR机器人()
    发布官 = 发布管理()
    数据, 日志 = 导出清单(机器人, 发布官)
    print("PR 总数：", 数据["汇总"]["PR总数"], "｜ 已合并：", 数据["汇总"]["已合并"], "｜ 已关闭：", 数据["汇总"]["已关闭"])
    print("评审条数：", 数据["汇总"]["评审总条数"], "｜ 有效：", 数据["汇总"]["有效评审条数"], "｜ 检查次数：", 数据["汇总"]["检查次数"])
    for x in 数据["PR"]:
        print("  PR #%d %s | %s | 提交 %s | 合并 %s" % (x["编号"], x["标题"], x["状态"], x["提交"], x["合并提交"] or "—"))
    print("标签：", " / ".join("%s(%s→%s)" % (t["版本号"], t["对象类型"], t["指向提交"]) for t in 数据["标签"]))
    print("协作日志44.md：", len(日志), "字符 /", len(日志.splitlines()), "行")
    标记完成("day44_tool.py")
