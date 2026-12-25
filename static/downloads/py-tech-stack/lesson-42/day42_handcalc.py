# -*- coding: utf-8 -*-
"""第 42 课 站 9：手算 8 段——数字都从真实仓库里量出来，不靠背。

运行：cd code && python day42_handcalc.py
前提：先跑过 day42_loop.py ~ day42_tool.py
"""
import json
import os

from day42_common import (git, 演示仓库, 本目录, 标题, 确保到)

仓库 = 确保到("day42_handcalc.py", 8)
结果 = {}


def 记录(键, 值, 说明):
    结果[键] = {"值": 值, "说明": 说明}
    print("  → %s = %s（%s）" % (键, 值, 说明))


# ---------- 1. 指纹：40 位十六进制 = 160 位二进制 ----------
标题("1. 指纹长度：40 位十六进制 = 160 位二进制 = 16^40 种")
全指纹 = git(仓库, "rev-parse", "HEAD")[1].strip()
位数 = len(全指纹)
总数 = 16 ** 40
短位 = 7
短种 = 16 ** 短位
对数 = 8 * 7 // 2
撞车 = 对数 / 短种
print("HEAD 完整指纹：%s" % 全指纹)
print("长度：%d 位；16^40 = %d ≈ %.2e 种" % (位数, 总数, 总数))
print("短指纹 7 位：16^7 = %d 种（约 %.2f 亿）；8 次提交两两配对 8×7÷2 = %d 对" % (短种, 短种 / 1e8, 对数))
print("撞车概率上界：%d ÷ %d ≈ %.2e" % (对数, 短种, 撞车))
记录("指纹位数", 位数, "SHA-1 十六进制长度")
记录("16^40", "%.2e" % 总数, "全部可能指纹数")
记录("短指纹撞车上界", "%.2e" % 撞车, "28 对 ÷ 16^7")

# ---------- 2. 8 次提交一共改了多少行 ----------
标题("2. 8 次提交的增删行数：git log --numstat 逐条累加")
numstat = git(仓库, "log", "--numstat", "--format=@@%h|%s")[1]
总增 = 总删 = 0
明细 = []
当前 = None
for 行 in numstat.splitlines():
    if 行.startswith("@@"):
        当前 = 行[2:]
    elif 行.strip():
        增, 删, 文件 = 行.split("\t")
        总增 += int(增)
        总删 += int(删)
        明细.append((当前, 文件, int(增), int(删)))
for 说明, 文件, 增, 删 in 明细:
    print("  %s ｜ %-12s ｜ +%d -%d" % (说明[:28], 文件, 增, 删))
print("合计：+%d -%d，净增 %d 行，共改动 %d 行次" % (总增, 总删, 总增 - 总删, 总增 + 总删))
记录("总新增行", 总增, "numstat 累加")
记录("总删除行", 总删, "numstat 累加")
记录("净增行", 总增 - 总删, "增 - 删")

# ---------- 3. .git 目录与工作区体积 ----------
标题("3. .git 目录 vs 工作区在管文件：版本库到底占多大")
def 目录字节(路径):
    合计 = 0
    for 根, _, 文件们 in os.walk(路径):
        for 名 in 文件们:
            合计 += os.path.getsize(os.path.join(根, 名))
    return 合计

git字节 = 目录字节(os.path.join(仓库, ".git"))
在管 = git(仓库, "ls-files")[1].splitlines()
工作区字节 = sum(os.path.getsize(os.path.join(仓库, 名)) for 名 in 在管)
对象 = git(仓库, "count-objects", "-v")[1]
对象数 = [行 for 行 in 对象.splitlines() if 行.startswith("count:")][0].split(":")[1].strip()
print("git count-objects -v：")
print(对象)
print(".git 目录实测：%d 字节 = %.1f KB" % (git字节, git字节 / 1024))
print("在管文件 %d 个：%d 字节；.git ÷ 工作区 = %.2f 倍" % (len(在管), 工作区字节, git字节 / 工作区字节))
记录("git目录字节", git字节, "os.walk 实测")
记录("在管文件字节", 工作区字节, "3 个在管文件")

# ---------- 4. 时间线：8 次提交跨了 8 分钟 ----------
标题("4. 时间线：提交时间戳跨度与平均间隔")
时间表 = git(仓库, "log", "--reverse", "--format=%h|%ci|%s")[1].splitlines()
print("按时间正序：")
for 行 in 时间表:
    指纹, 时间, 说明 = 行.split("|", 2)
    print("  %s  %s  %s" % (指纹, 时间[11:16], 说明[:26]))
首 = 时间表[0].split("|")[1][11:16]
末 = 时间表[-1].split("|")[1][11:16]
跨度 = (int(末[:2]) * 60 + int(末[3:])) - (int(首[:2]) * 60 + int(首[3:]))
间隔 = 跨度 / (len(时间表) - 1)
print("首条 %s → 末条 %s，跨度 %d 分钟；平均每条间隔 %d ÷ %d = %.2f 分钟" % (首, 末, 跨度, 跨度, len(时间表) - 1, 间隔))
记录("提交数", len(时间表), "git log 行数")
记录("时间跨度分钟", 跨度, "首末时间差")
记录("平均间隔分钟", round(间隔, 2), "跨度 ÷ (n-1)")

# ---------- 5. 作品线.py 的成长：24 → 33 → 34 行 ----------
标题("5. 作品线.py 三个版本的行数：v1.0 → v2.0 → 合并后")
行数 = {}
for 名 in ("v1.0", "v2.0", "HEAD"):
    文本 = git(仓库, "show", "%s:作品线.py" % 名)[1]
    行数[名] = len(文本.splitlines())
    print("  %-5s → %d 行" % (名, 行数[名]))
print("v1 → v2 增加 %d 行；v2 → 合并后增加 %d 行；合计增加 %d 行"
      % (行数["v2.0"] - 行数["v1.0"], 行数["HEAD"] - 行数["v2.0"], 行数["HEAD"] - 行数["v1.0"]))
记录("v1行数", 行数["v1.0"], "git show v1.0:作品线.py")
记录("v2行数", 行数["v2.0"], "git show v2.0:作品线.py")
记录("HEAD行数", 行数["HEAD"], "git show HEAD:作品线.py")

# ---------- 6. 每个文件被多少次提交碰过 ----------
标题("6. 每个文件被几次提交改过：git log --oneline -- 文件")
文件们 = git(仓库, "ls-files")[1].splitlines()
次数 = {}
for 名 in 文件们:
    行们 = [x for x in git(仓库, "log", "--oneline", "--", 名)[1].splitlines() if x.strip()]
    次数[名] = len(行们)
    print("  %-12s → %d 次提交" % (名, 次数[名]))
print("合计文件-提交命中 %d 次（一次提交可同时改多个文件，所以可能大于 8）" % sum(次数.values()))
记录("文件命中次数", 次数, "git log -- 文件")

# ---------- 7. 合并与分支：8 次提交里 1 次合并、1 次反向提交 ----------
标题("7. 提交类型拆账：普通 / 合并 / 反向提交")
合并行 = [x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()]
反向行 = [x for x in git(仓库, "log", "--grep=^Revert", "--oneline")[1].splitlines() if x.strip()]
普通数 = len(时间表) - len(合并行) - len(反向行)
print("总提交 %d = 普通 %d + 合并 %d + 反向 %d" % (len(时间表), 普通数, len(合并行), len(反向行)))
print("合并提交：", "；".join(合并行))
print("反向提交：", "；".join(反向行))
记录("普通提交", 普通数, "总数 - 合并 - 反向")
记录("合并提交", len(合并行), "--merges")
记录("反向提交", len(反向行), "--grep=^Revert")

# ---------- 8. 被忽略的文件 vs 在管文件 ----------
标题("8. 被忽略的 4 个文件 vs 在管文件：不忽略会多背多少体积")
忽略文件 = ["运行日志.txt", "__pycache__/作品线.cpython-313.pyc", ".venv/假依赖.py", "临时笔记.md"]
忽略字节 = 0
for 名 in 忽略文件:
    大小 = os.path.getsize(os.path.join(仓库, 名))
    忽略字节 += 大小
    print("  %-36s %d 字节" % (名, 大小))
print("忽略合计 %d 字节；在管 %d 字节；忽略 ÷ 在管 = %.1f%%"
      % (忽略字节, 工作区字节, 忽略字节 / 工作区字节 * 100))
记录("忽略字节", 忽略字节, "4 个被忽略文件")
记录("忽略占比", round(忽略字节 / 工作区字节 * 100, 1), "忽略 ÷ 在管")

json.dump(结果, open(os.path.join(本目录, "手算42.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("\n已写入 code/手算42.json（%d 项）" % len(结果))
