# -*- coding: utf-8 -*-
"""第 45 课第 2 站：交互式 rebase（rebase -i）—— reword / squash / fixup / drop / edit / reorder 冲突。

做法：在学员仓库 my45 里从 main 开一个分支 feature/整理演示，堆 5 个「脏提交」：
    c1 wip: 开始写报表
    c2 debug: 报表加调试打印
    c3 feat: 增加字数合计函数
    c4 test: 增加报表测试
    c5 typo: 修报表说明拼写
然后每个实验都在独立分支上从这 5 个提交出发，用 GIT_SEQUENCE_EDITOR 脚本改写 todo（模拟人在编辑器里改），
最后在 feature/整理演示 上把 5 个提交整理成 2 个干净提交（树内容逐字节不变）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from day45_common import *  # noqa

确保到("day45_rebase_i.py")
仓库 = 我的仓库
标题("第 45 课 第 2 站：交互式 rebase（rebase -i）")

# ======================= 报表.py 的各个版本 =======================
报表_v1 = '''# -*- coding: utf-8 -*-
"""留言报表：把每条留言的字数汇总成一张小报表。"""


def 留言报表(留言):
    """返回每条留言及其字数的清单。"""
    return [{"留言": x, "字数": len(x)} for x in 留言]
'''

报表_v2_debug = '''# -*- coding: utf-8 -*-
"""留言报表：把每条留言的字数汇总成一张小报表。"""


def 留言报表(留言):
    """返回每条留言及其字数的清单（调试中）。"""
    print("调试：共", len(留言), "条留言")
    return [{"留言": x, "字数": len(x)} for x in 留言]
'''

报表_v3 = '''# -*- coding: utf-8 -*-
"""留言报表：把每条留言的字数汇总成一张小报表。"""


def 留言报表(留言):
    """返回清单：[{"留言": 原文, "字数": 字数}, ...]。"""
    return [{"留言": x, "字数": len(x)} for x in 留言]


def 总字数(留言):
    """所有留言字数之和。"""
    return sum(len(x) for x in 留言)
'''

报表_v3_加print = 报表_v3.replace('''    """返回清单：[{"留言": 原文, "字数": 字数}, ...]。"""
''', '''    """返回清单：[{"留言": 原文, "字数": 字数}, ...]。"""
    print("调试：共", len(留言), "条留言")
''')

报表_v4 = 报表_v3.replace('''def 总字数(留言):
    """所有留言字数之和。"""
    return sum(len(x) for x in 留言)''', '''def 总字数(留言):
    """所有留言字数之和：每条留言的长度相加，空列表返回 0。"""
    return sum(len(x) for x in 留言)''')

报表_v1_正式 = 报表_v1.replace('''"""留言报表：把每条留言的字数汇总成一张小报表。"""''',
                          '''"""留言报表：把每条留言的字数汇总成一张小报表（第 45 课演示）。"""''')

测试_报表 = '''# -*- coding: utf-8 -*-
"""留言报表的单元测试。"""
import unittest

from 报表 import 留言报表, 总字数


class 报表测试(unittest.TestCase):
    def test_留言报表(self):
        self.assertEqual(留言报表(["好评", "差评"]), [{"留言": "好评", "字数": 2}, {"留言": "差评", "字数": 2}])

    def test_总字数(self):
        self.assertEqual(总字数(["好评", "差评了"]), 5)

    def test_空列表(self):
        self.assertEqual(总字数([]), 0)


if __name__ == "__main__":
    unittest.main()
'''

README_报表段落 = '''
## 报表

- 留言报表(留言)：返回每条留言的字数
- 总字数(留言)：所有留言字数之和
'''


def 提交(消息, 文件们, 分钟):
    for 名, 内容 in 文件们.items():
        写文件(仓库, 名, 内容)
    git(仓库, "add", ".")
    return git(仓库, "commit", "-m", 消息, 时间=分钟)


# ======================= 造出 5 个脏提交 =======================
# 重跑保护：清掉上一次可能残留的 rebase 与分支
git(仓库, "rebase", "--abort", 允许失败=True)
git(仓库, "switch", "main", 允许失败=True)
for 名 in ("feature/整理演示", "实验1", "实验2", "实验3", "实验4", "实验5", "实验6"):
    git(仓库, "branch", "-D", 名, 允许失败=True)
码, 输出 = git(仓库, "switch", "-c", "feature/整理演示")
print(" ", 输出.splitlines()[0] if 输出 else "")
提交("wip: 开始写报表", {"报表.py": 报表_v1}, 16)
提交("debug: 报表加调试打印", {"报表.py": 报表_v2_debug}, 17)
提交("feat: 增加字数合计函数", {"报表.py": 报表_v3}, 18)
提交("test: 增加报表测试", {"test_报表.py": 测试_报表}, 19)
提交("typo: 修报表说明拼写", {"README.md": 读文件(仓库, "README.md") + README_报表段落}, 20)

原始日志 = 日志(仓库, "main..feature/整理演示")
原树 = git(仓库, "rev-parse", "feature/整理演示^{tree}")[1].strip()
c1, c2, c3, c4, c5 = [x[0] for x in reversed(原始日志)]
print("  5 个脏提交（旧→新）：", [(x[0], x[1]) for x in reversed(原始日志)])
print("  原始树指纹：", 原树)

实验们 = []


def 建实验分支(名):
    git(仓库, "branch", "-f", 名, "feature/整理演示")
    git(仓库, "switch", 名)


def 清理实验分支(名):
    git(仓库, "rebase", "--abort", 允许失败=True)
    git(仓库, "switch", "feature/整理演示")
    git(仓库, "branch", "-D", 名, 允许失败=True)


def 跑整理(名, 说明, 计划, 消息文本=None, 额外参数=(), 分钟=25):
    """在实验分支上跑一次 git rebase -i，记录 todo 原文/改写后、前后日志。"""
    记录路径 = os.path.join(记录目录, "todo_%s.json" % 名)
    计划 = dict(计划)
    计划["记录"] = 记录路径
    计划路径 = os.path.join(记录目录, "plan_%s.json" % 名)
    json.dump(计划, open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
    前 = 日志(仓库, "main..HEAD")
    env = 编辑器环境(计划路径, 消息文本)
    命令 = ["rebase", "-i", *额外参数, "main"]
    码, 输出 = git(仓库, *命令, 允许失败=True, 额外环境=env, 时间=分钟)
    后 = 日志(仓库, "main..HEAD")
    todo = json.load(open(记录路径, encoding="utf-8")) if os.path.exists(记录路径) else {"原文": "", "改写后": ""}
    项 = {"名称": 名, "说明": 说明, "命令": "git " + " ".join(命令), "退出码": 码,
          "todo原文": todo["原文"], "todo改写后": todo["改写后"],
          "整理前": 前, "整理后": 后,
          "提交数前": len(前), "提交数后": len(后), "输出": 美化(输出)[:600]}
    实验们.append(项)
    print("\n  --- 实验 %s：%s ---" % (名, 说明))
    print("    命令：%s | 退出码 %d | 提交数 %d → %d" % (项["命令"], 码, len(前), len(后)))
    print("    整理后：", 后)
    return 项, 码, 输出


# ======================= 实验 1：reword =======================
标题("实验 1：reword —— 只改提交说明，内容不动")
建实验分支("实验1")
项, 码, 输出 = 跑整理("实验1", "把 typo: 修报表说明拼写 的说明改成 docs: README 补充报表说明",
                {"改写": {c5: {"cmd": "reword"}}}, "docs: README 补充报表说明\n", 分钟=25)
print("    todo 原文首行：", 项["todo原文"].splitlines()[0])
print("    todo 改写后：", 项["todo改写后"].splitlines()[0])
清理实验分支("实验1")

# ======================= 实验 2：squash =======================
标题("实验 2：squash —— 把 debug 提交压进 wip，两段说明合成一段")
建实验分支("实验2")
项, 码, 输出 = 跑整理("实验2", "pick wip → squash debug（保留合并后的说明）",
                {"改写": {c2: {"cmd": "squash"}}}, "feat: 留言报表雏形（合并 wip 与调试提交）\n", 分钟=26)
for 行 in 项["todo改写后"].splitlines():
    print("    " + 行)
清理实验分支("实验2")

# ======================= 实验 3：fixup + --autosquash =======================
标题("实验 3：fixup! 提交 + git rebase -i --autosquash 自动归位")
建实验分支("实验3")
写文件(仓库, "报表.py", 报表_v4)
git(仓库, "add", "报表.py")
码, 输出 = git(仓库, "commit", "--fixup", c3, 时间=27)
print("  git commit --fixup %s → %s" % (c3, 输出.splitlines()[0]))
fixup提交 = 短(仓库, "HEAD")
fixup标题 = git(仓库, "log", "-1", "--format=%s")[1].strip()
项, 码, 输出 = 跑整理("实验3", "先加一个 fixup! 提交，再 --autosquash：自动排到目标提交后面并改成 fixup",
                {}, None, 额外参数=("--autosquash",), 分钟=28)
for 行 in 项["todo改写后"].splitlines():
    print("    " + 行)
项["fixup提交"] = fixup提交
项["fixup标题"] = fixup标题
清理实验分支("实验3")

# ======================= 实验 4：drop =======================
标题("实验 4：drop —— 直接删掉一个提交（drop 独立的 README 提交）")
建实验分支("实验4")
项, 码, 输出 = 跑整理("实验4", "把 typo: 修报表说明拼写（只改 README，后面没人依赖）这一行改成 drop",
                {"改写": {c5: {"cmd": "drop"}}}, None, 分钟=29)
print("    todo 改写后：", [x for x in 项["todo改写后"].splitlines() if x.startswith("drop")])
项["README含报表"] = "报表" in 读文件(仓库, "README.md")
print("    整理后 README 还含「报表」段落吗：", 项["README含报表"])
清理实验分支("实验4")

# ======================= 实验 5：edit =======================
标题("实验 5：edit —— 停在某个提交上，改内容后再继续")
建实验分支("实验5")
记录路径 = os.path.join(记录目录, "todo_实验5.json")
计划路径 = os.path.join(记录目录, "plan_实验5.json")
json.dump({"改写": {c1: {"cmd": "edit"}}, "记录": 记录路径}, open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
前 = 日志(仓库, "main..HEAD")
env = 编辑器环境(计划路径)
码停, 输出停 = git(仓库, "rebase", "-i", "main", 允许失败=True, 额外环境=env, 时间=30)
停时HEAD = 短(仓库, "HEAD")
停时状态 = git(仓库, "status", "-sb")[1].strip()
print("  edit 停下：退出码 %d | HEAD=%s（== c1 %s）| status: %s" % (码停, 停时HEAD, c1, 停时状态.replace("\n", " / ")))
# 停下来的位置：HEAD 就是 c1，工作区里是 c1 的内容 → 直接改文件
写文件(仓库, "报表.py", 报表_v1_正式)
git(仓库, "add", "报表.py")
码继, 输出继 = git(仓库, "rebase", "--continue", 允许失败=True,
                额外环境={"GIT_EDITOR": "true"}, 时间=31)
后 = 日志(仓库, "main..HEAD")
项5 = {"名称": "实验5", "说明": "把 wip 提交标成 edit，停下后改模块 docstring、git add、rebase --continue",
      "命令": "git rebase -i main（c1 改成 edit）→ 改文件 → git add 报表.py → git rebase --continue",
      "退出码": 码继, "todo原文": json.load(open(记录路径, encoding="utf-8"))["原文"],
      "todo改写后": json.load(open(记录路径, encoding="utf-8"))["改写后"],
      "整理前": 前, "整理后": 后, "提交数前": len(前), "提交数后": len(后),
      "停时HEAD": 停时HEAD, "停时状态": 停时状态, "c1原指纹": c1,
      "新c1": 后[-1][0], "输出": 美化(输出停 + "\n" + 输出继)[:600]}
实验们.append(项5)
print("  edit 继续后：提交数 %d → %d | c1 指纹 %s → %s" % (len(前), len(后), c1, 后[-1][0]))
print("  停时 status：", 停时状态.replace("\n", " / "))
清理实验分支("实验5")

# ======================= 实验 6：reorder 引发冲突 =======================
标题("实验 6：reorder —— 交换 c2 与 c3 的顺序，两次冲突")
建实验分支("实验6")
记录路径 = os.path.join(记录目录, "todo_实验6.json")
计划路径 = os.path.join(记录目录, "plan_实验6.json")
json.dump({"顺序": [c1, c3, c2, c4, c5], "记录": 记录路径}, open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
前 = 日志(仓库, "main..HEAD")
env = 编辑器环境(计划路径)
码冲, 输出冲 = git(仓库, "rebase", "-i", "main", 允许失败=True, 额外环境=env, 时间=32)
状态冲 = git(仓库, "status", "--short")[1].strip()
冲突文件1 = 读文件(仓库, "报表.py")
标记1 = [x for x in 冲突文件1.splitlines() if x.startswith("<<<<<<<") or x.startswith("=======") or x.startswith(">>>>>>>")]
print("  第一次中断：退出码 %d | status --short: %s" % (码冲, 状态冲.replace("\n", " / ")))
print("  冲突标记：", 标记1)
print("  冲突文件内容：\n" + "\n".join("      " + x for x in 冲突文件1.splitlines()))
# 第一次解决：要 feat（c3）的版本：正式 docstring、去掉 print、加上 总字数
写文件(仓库, "报表.py", 报表_v3)
git(仓库, "add", "报表.py")
码续1, 输出续1 = git(仓库, "rebase", "--continue", 允许失败=True,
                 额外环境={"GIT_EDITOR": "true"}, 时间=33)
状态2 = git(仓库, "status", "--short")[1].strip()
冲突文件2 = 读文件(仓库, "报表.py")
标记2 = [x for x in 冲突文件2.splitlines() if x.startswith("<<<<<<<") or x.startswith("=======") or x.startswith(">>>>>>>")]
print("  第二次继续：退出码 %d | status --short: %s" % (码续1, 状态2.replace("\n", " / ")))
print("  冲突标记：", 标记2)
print("  冲突文件内容：\n" + "\n".join("      " + x for x in 冲突文件2.splitlines()))
# 第二次解决：保留 c3 的 docstring，同时接受 c2 加的 print 调试行
写文件(仓库, "报表.py", 报表_v3_加print)
git(仓库, "add", "报表.py")
码续2, 输出续2 = git(仓库, "rebase", "--continue", 允许失败=True,
                 额外环境={"GIT_EDITOR": "true"}, 时间=34)
后 = 日志(仓库, "main..HEAD")
最终报表 = 读文件(仓库, "报表.py")
项6 = {"名称": "实验6", "说明": "todo 顺序改成 c1,c3,c2,c4,c5：c3 与 c2 都改同一条 docstring 行 → 冲突两次",
      "命令": "git rebase -i main（顺序：c1,c3,c2,c4,c5）→ 解冲突 → git add → git rebase --continue（两轮）",
      "退出码": 码冲, "续退出码": [码续1, 码续2],
      "todo原文": json.load(open(记录路径, encoding="utf-8"))["原文"],
      "todo改写后": json.load(open(记录路径, encoding="utf-8"))["改写后"],
      "整理前": 前, "整理后": 后, "提交数前": len(前), "提交数后": len(后),
      "冲突状态": [状态冲, 状态2], "冲突标记": [标记1, 标记2],
      "冲突文件": [冲突文件1, 冲突文件2],
      "最终含调试": "调试" in 最终报表, "输出": 美化(输出冲 + "\n" + 输出续1 + "\n" + 输出续2)[:900]}
实验们.append(项6)
print("  继续后：提交数 %d → %d | 最终顺序（旧→新）：%s" % (len(前), len(后), [x[0] for x in reversed(后)]))
print("  最终 报表.py 含「调试」：", 项6["最终含调试"])
清理实验分支("实验6")

# ======================= 最终整理：5 个 → 2 个 =======================
标题("最终整理：feature/整理演示 5 个提交 → 2 个干净提交（树不变）")
git(仓库, "switch", "feature/整理演示")
记录路径 = os.path.join(记录目录, "todo_最终.json")
计划路径 = os.path.join(记录目录, "plan_最终.json")
计划 = {"顺序": [c1, c2, c3, c5, c4],
      "改写": {c2: {"cmd": "squash"}, c3: {"cmd": "squash"}, c5: {"cmd": "squash"}},
      "记录": 记录路径}
json.dump(计划, open(计划路径, "w", encoding="utf-8"), ensure_ascii=False)
env = 编辑器环境(计划路径, "feat: 增加留言报表与字数合计\n")
整理前日志 = 日志(仓库, "main..feature/整理演示")
码, 输出 = git(仓库, "rebase", "-i", "main", 允许失败=True, 额外环境=env, 时间=35)
整理后日志 = 日志(仓库, "main..feature/整理演示")
新树 = git(仓库, "rev-parse", "feature/整理演示^{tree}")[1].strip()
todo最终 = json.load(open(记录路径, encoding="utf-8"))
print("  todo 原文：\n" + "\n".join("      " + x for x in todo最终["原文"].splitlines()[:8]))
print("  todo 改写后：\n" + "\n".join("      " + x for x in todo最终["改写后"].splitlines()))
print("  整理前（旧→新）：", [(x[0], x[1]) for x in reversed(整理前日志)])
print("  整理后（旧→新）：", [(x[0], x[1]) for x in reversed(整理后日志)])
print("  树指纹：%s → %s | 树相同：%s" % (原树[:12], 新树[:12], 原树 == 新树))
含调试 = "调试" in 读文件(仓库, "报表.py")
最终文件 = sorted(x for x in os.listdir(仓库) if not x.startswith(".") and x != "__pycache__")
print("  最终 报表.py 含「调试」：", 含调试)
print("  最终文件清单：", 最终文件)
git(仓库, "switch", "main")

结果 = {
    "分支": "feature/整理演示",
    "原始": {"提交": 原始日志, "树": 原树, "c1": c1, "c2": c2, "c3": c3, "c4": c4, "c5": c5},
    "实验": 实验们,
    "整理": {
        "命令": "git rebase -i main（顺序 c1,c2,c3,c5,c4；c2/c3/c5 → squash）",
        "todo原文": todo最终["原文"], "todo改写后": todo最终["改写后"],
        "前": 整理前日志, "后": 整理后日志,
        "提交数前": len(整理前日志), "提交数后": len(整理后日志),
        "原树": 原树, "新树": 新树, "树相同": 原树 == 新树,
        "含调试": 含调试,
        "最终文件": 最终文件,
        "退出码": 码, "输出": 美化(输出)[:600],
    },
}
写证据("整理45.json", 结果)
标记完成("day45_rebase_i.py")
标题("第 2 站完成")
