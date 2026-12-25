# -*- coding: utf-8 -*-
"""第 45 课第 4 站：把前三站封装成三个 Python 类 —— Fork同步 / 提交整理 / 本地钩子。

演示流程（在 my45 上）：
  1. 学员开 feature/统计 分支，加 统计.py + test_统计.py，提交 feat: 增加留言统计模块（过本地钩子）。
  2. Fork同步.提PR("feature/统计", 2) → 推分支到自己的 fork，再推 HEAD:refs/pull/2/head 到上游。
  3. 维护者 合并PR(2, "Merge PR #2: 增加留言统计模块") → 上游 main 前进。
  4. 学员 switch main → 抓上游 → 状态落后 2 → 同步("rebase") → 推Fork() → 状态三处一致。
  5. 提交整理.历史() 读整理结果；本地钩子.当前()/列表()/停用()/启用()。
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

确保到("day45_tool.py")
标题("第 45 课 第 4 站：Python 封装（Fork同步 / 提交整理 / 本地钩子）")


class Fork错误(Exception):
    """Fork 与上游同步过程中的可预期错误（比如同步方式选错、分支没推上去）。"""


class Fork同步:
    """一个学员仓库的 Fork 同步工具：看三指针、抓上游、同步、推 fork、提 PR、合并 PR。"""

    def __init__(self, 仓库, 派生名="fork45.git", 上游名="upstream45.git"):
        self.仓库 = 仓库
        self.派生 = os.path.join(os.path.dirname(仓库), 派生名)
        self.上游 = os.path.join(os.path.dirname(仓库), 上游名)

    def 远程(self):
        """解析 git remote -v：{'origin': '../fork45.git', 'upstream': '../upstream45.git'}。"""
        结果 = {}
        for 行 in git(self.仓库, "remote", "-v")[1].splitlines():
            部分 = 行.split()
            if len(部分) >= 2 and 部分[0] not in 结果:
                结果[部分[0]] = 部分[1]
        return 结果

    def 状态(self):
        return 三指针(self.仓库)

    def 抓上游(self):
        return git(self.仓库, "fetch", "upstream")[1]

    def 同步(self, 方式="rebase"):
        """把本地 main 对齐到 upstream/main：方式='rebase' 或 'merge'（只能快进）。"""
        状态 = self.状态()
        if 状态["本地落后上游"] == 0 and 状态["本地领先上游"] == 0:
            return "已对齐，无需同步"
        if 方式 == "rebase":
            码, 输出 = git(self.仓库, "rebase", "upstream/main", 允许失败=True)
            if 码 != 0:
                raise Fork错误("rebase 失败（可能冲突）：" + 输出[:200])
            return 输出
        if 方式 == "merge":
            码, 输出 = git(self.仓库, "merge", "--ff-only", "upstream/main", 允许失败=True)
            if 码 != 0:
                raise Fork错误("merge --ff-only 失败（本地有分叉提交）：" + 输出[:200])
            return 输出
        raise Fork错误("不认识的同步方式：" + 方式)

    def 推Fork(self, 强推=False):
        参数 = ["push"]
        if 强推:
            参数.append("--force-with-lease")
        参数 += ["origin", "main"]
        码, 输出 = git(self.仓库, *参数, 允许失败=True)
        if 码 != 0:
            raise Fork错误("推 fork 失败：" + 输出[:200])
        return 输出

    def 提PR(self, 分支, 编号):
        """把分支推到自己的 fork，并把 HEAD 推到上游的 refs/pull/编号/head。"""
        码1, 输出1 = git(self.仓库, "push", "-u", "origin", 分支, 允许失败=True)
        if 码1 != 0:
            raise Fork错误("推 fork 分支失败：" + 输出1[:200])
        码2, 输出2 = git(self.仓库, "push", "upstream", "HEAD:refs/pull/%d/head" % 编号, 允许失败=True)
        if 码2 != 0:
            raise Fork错误("推 PR 引用失败：" + 输出2[:200])
        return {"分支输出": 输出1, "PR引用输出": 输出2}

    def 合并PR(self, 维护者仓库, 编号, 标题, 分钟):
        """维护者动作：抓 refs/pull/编号/head → --no-ff 合并 → 推上游 main。"""
        git(维护者仓库, "fetch", "origin", "refs/pull/%d/head" % 编号)
        git(维护者仓库, "merge", "--no-ff", "FETCH_HEAD", "-m", 标题, 时间=分钟)
        码, 输出 = git(维护者仓库, "push", "origin", "main", 时间=分钟, 允许失败=True)
        if 码 != 0:
            raise Fork错误("维护者推上游 main 失败：" + 输出[:200])
        return 短(维护者仓库, "main")


class 提交整理:
    """交互式 rebase 的 Python 封装：读历史、按计划重写 todo、自动压缩 fixup!。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 历史(self, 范围="HEAD"):
        return 日志(self.仓库, 范围)

    def 重写(self, base, 计划, 消息=None, 额外参数=(), 分钟=None, 记录名="tool"):
        """按 计划（顺序/改写）跑一次 git rebase -i，返回 (退出码, 输出, todo记录)。"""
        记录路径 = os.path.join(记录目录, "todo_%s.json" % 记录名)
        计划 = dict(计划)
        计划["记录"] = 记录路径
        计划路径 = os.path.join(记录目录, "plan_%s.json" % 记录名)
        json.dump(计划, open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
        env = 编辑器环境(计划路径, 消息)
        码, 输出 = git(self.仓库, "rebase", "-i", *额外参数, base, 允许失败=True, 额外环境=env, 时间=分钟)
        todo = json.load(open(记录路径, encoding="utf-8")) if os.path.exists(记录路径) else {}
        return 码, 输出, todo


class 本地钩子:
    """团队共享钩子（.githooks/ + core.hooksPath）的安装、启用、停用与查询。"""

    def __init__(self, 仓库, 目录=".githooks"):
        self.仓库 = 仓库
        self.目录 = 目录

    def 当前(self):
        """返回 core.hooksPath 的当前值；没设置返回空字符串。"""
        码, 输出 = git(self.仓库, "config", "--get", "core.hooksPath", 允许失败=True)
        return 输出.strip() if 码 == 0 else ""

    def 启用(self):
        git(self.仓库, "config", "core.hooksPath", self.目录)
        return self.当前()

    def 停用(self):
        git(self.仓库, "config", "--unset", "core.hooksPath", 允许失败=True)
        return self.当前()

    def 列表(self):
        路径 = os.path.join(self.仓库, self.目录)
        if not os.path.isdir(路径):
            return []
        return sorted(x for x in os.listdir(路径) if not x.endswith(".sample"))


# ======================= 演示流程 =======================
我的 = 我的仓库
同步器 = Fork同步(我的)
整理器 = 提交整理(我的)
钩子 = 本地钩子(我的)

标题("1. Fork同步：远程、状态")
print("  远程：", 同步器.远程())
print("  状态：", 同步器.状态())

标题("2. 学员开 feature/统计 → 提交 → 提 PR #2 → 维护者合并")
git(我的, "switch", "main")
git(我的, "branch", "-D", "feature/统计", 允许失败=True)
码, 输出 = git(我的, "switch", "-c", "feature/统计")
写文件(我的, "统计.py", 统计模块)
写文件(我的, "test_统计.py", 统计测试)
git(我的, "add", "统计.py", "test_统计.py")
码, 提交输出 = git(我的, "commit", "-m", "feat: 增加留言统计模块", 时间=50, 允许失败=True)
print("  提交：", 提交输出.replace("\n", " / ")[:200])
if 码 != 0:
    raise SystemExit("提交被钩子拦下：" + 提交输出)
提交指纹 = 短(我的, "HEAD")
pr输出 = 同步器.提PR("feature/统计", 2)
print("  提 PR 分支：", 美化(pr输出["分支输出"]).replace("\n", " / "))
print("  提 PR 引用：", 美化(pr输出["PR引用输出"]).replace("\n", " / "))
上游PR2 = git(上游仓库, "rev-parse", "--short", "refs/pull/2/head")[1].strip()
print("  上游 refs/pull/2/head =", 上游PR2, "｜提交 =", 提交指纹)

合并提交2 = 同步器.合并PR(维护者仓库, 2, "Merge PR #2: 增加留言统计模块", 51)
合并标题2 = git(维护者仓库, "log", "-1", "--format=%s")[1].strip()
print("  维护者合并：", 合并提交2, "|", 合并标题2)
测 = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=维护者仓库,
                  capture_output=True, text=True, encoding="utf-8", errors="replace")
CI2 = (测.stdout + 测.stderr).replace(chr(13), "").strip()
print("  维护者测试：", " / ".join(x for x in CI2.splitlines() if x.strip())[-160:])

标题("3. 学员同步：switch main → 抓上游 → 同步(rebase) → 推Fork")
git(我的, "switch", "main")
抓取输出 = 同步器.抓上游()
状态前 = 同步器.状态()
print("  fetch 后状态：落后 %d 领先 %d | %s" % (状态前["本地落后上游"], 状态前["本地领先上游"], 状态前))
同步输出 = 同步器.同步("rebase")
print("  同步输出：", 同步输出.replace("\n", " / ")[:200])
推输出 = 同步器.推Fork()
print("  推 fork：", 美化(推输出).replace("\n", " / ")[:200])
状态后 = 同步器.状态()
print("  同步后状态：", 状态后)

# 再调一次同步：已对齐时直接返回
已对齐输出 = 同步器.同步("rebase")
print("  再同步一次：", 已对齐输出)

标题("4. 提交整理：读整理结果、在临时分支上跑一次 --autosquash")
整理分支历史 = 整理器.历史("main..feature/整理演示")
print("  feature/整理演示（旧→新）：", [(x[0], x[1]) for x in reversed(整理分支历史)])
git(我的, "switch", "-c", "tool临时", "feature/整理演示")
码自动, 输出自动, todo自动 = 整理器.重写("HEAD~1", {}, 额外参数=("--autosquash",), 分钟=52, 记录名="tool自动压缩")
todo行 = [x for x in todo自动.get("原文", "").splitlines() if x.strip() and not x.startswith("#")]
print("  autosquash 退出码 %d | todo 行数 %d | %s" % (码自动, len(todo行), todo行[:2]))
git(我的, "switch", "main")
git(我的, "branch", "-D", "tool临时", 允许失败=True)

标题("5. 本地钩子：当前 / 列表 / 停用 / 启用（.githooks 在 feature/钩子演示 分支上）")
git(我的, "switch", "feature/钩子演示")
当前值 = 钩子.当前()
文件列表 = 钩子.列表()
停用后 = 钩子.停用()
启用后 = 钩子.启用()
print("  core.hooksPath 当前值：", 当前值)
print("  .githooks/ 文件：", 文件列表)
print("  停用后：%r → 启用后：%r" % (停用后, 启用后))
git(我的, "switch", "main")

# ======================= 汇总证据 =======================
钩子证据 = json.load(open(os.path.join(本目录, "钩子45.json"), encoding="utf-8"))
整理证据 = json.load(open(os.path.join(本目录, "整理45.json"), encoding="utf-8"))
Fork证据 = json.load(open(os.path.join(本目录, "Fork流程45.json"), encoding="utf-8"))

清单 = {
    "类": ["Fork同步（远程/状态/抓上游/同步/推Fork/提PR/合并PR）", "提交整理（历史/重写）", "本地钩子（当前/启用/停用/列表）", "Fork错误"],
    "远程": 同步器.远程(),
    "PR2": {"分支": "feature/统计", "提交": 提交指纹, "上游PR引用": 上游PR2,
            "合并提交": 合并提交2, "合并标题": 合并标题2, "CI输出": CI2},
    "同步前状态": 状态前, "同步后状态": 状态后, "已对齐输出": 已对齐输出,
    "整理分支历史": 整理分支历史,
    "autosquash": {"退出码": 码自动, "todo原文": todo自动.get("原文", "")[:800]},
    "钩子": {"当前": 当前值, "文件": 文件列表, "停用后": 停用后, "启用后": 启用后},
    "汇总": {
        "Fork步骤数": len(Fork证据["步骤"]),
        "整理实验数": len(整理证据["实验"]),
        "整理提交数前": 整理证据["整理"]["提交数前"], "整理提交数后": 整理证据["整理"]["提交数后"],
        "钩子尝试数": len(钩子证据["尝试"]),
        "钩子拦截数": sum(1 for x in 钩子证据["尝试"] if x["拦截"]),
        "钩子放行数": sum(1 for x in 钩子证据["尝试"] if not x["拦截"]),
    },
}
写证据("协作清单45.json", 清单)

日志行 = [
    "# 第 45 课协作日志（Fork / 交互式 rebase / 本地钩子）",
    "",
    "## 一、Fork 与上游同步（my45：origin=自己的 fork，upstream=总店）",
    "| 步骤 | 退出码 | 关键输出 |",
    "|---|---|---|",
]
for 步 in Fork证据["步骤"]:
    摘 = " ".join(步["输出"].split())[:90].replace("|", "/")
    日志行.append("| %s | %d | %s |" % (步["步骤"], 步["退出码"], 摘))
日志行 += [
    "",
    "## 二、交互式 rebase 实验（5 个脏提交 → 2 个干净提交）",
    "| 实验 | 提交数变化 | 结果 |",
    "|---|---|---|",
]
for 实 in 整理证据["实验"]:
    日志行.append("| %s | %d → %d | %s |" % (实["名称"], 实["提交数前"], 实["提交数后"], " ".join(实["说明"].split())[:60]))
日志行.append("| 最终整理 | %d → %d | 树相同=%s；%s |" % (
    整理证据["整理"]["提交数前"], 整理证据["整理"]["提交数后"], 整理证据["整理"]["树相同"],
    "、".join("%s %s" % (x[0], x[1]) for x in reversed(整理证据["整理"]["后"]))))
日志行 += [
    "",
    "## 三、本地 Git Hook 尝试（.githooks/ + core.hooksPath）",
    "| 编号 | 说明 | 退出码 | 结果 |",
    "|---|---|---|---|",
]
for 尝 in 钩子证据["尝试"]:
    日志行.append("| %s | %s | %d | %s |" % (尝["编号"], 尝["说明"], 尝["退出码"], "拦截" if 尝["拦截"] else "放行"))
日志行 += [
    "",
    "## 四、PR #2（feature/统计 → upstream refs/pull/2/head）",
    "- 提交 %s，上游 PR 引用 %s，合并提交 %s（%s）" % (提交指纹, 上游PR2, 合并提交2, 合并标题2),
    "- 同步后状态：本地 %s / fork %s / 上游 %s，落后 %d 领先 %d，三处一致 %s" % (
        状态后["本地main"], 状态后["fork的main"], 状态后["上游main"],
        状态后["本地落后上游"], 状态后["本地领先上游"], 状态后["三处一致"]),
]
日志文本 = "\n".join(日志行) + "\n"
with open(os.path.join(本目录, "协作日志45.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(日志文本)
print("\n  协作日志45.md：%d 字符 / %d 行" % (len(日志文本), len(日志文本.splitlines())))

标记完成("day45_tool.py")
标题("第 4 站完成")
