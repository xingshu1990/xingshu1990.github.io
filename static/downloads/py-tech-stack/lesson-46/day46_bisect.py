# -*- coding: utf-8 -*-
"""第 46 课第 1 站：git bisect 二分定位——「是哪一步把价格算错了？」

生活类比：一盒 12 支笔里有一支是坏的，一支支试最多 12 次；
二分法每次试中间那支，坏的在一半里，1 次就砍掉一半，12 支最多 4 次定位（log2(12)≈3.58）。

本脚本造一条 12 次提交的线性历史，第 6 次提交把 `原价 * 折扣` 误写成 `原价 + 折扣`，
然后：
  1) 手工 bisect：git bisect start / bad / good，每步跑 python 测试.py，按退出码 good/bad，直到锁定第一个坏提交。
  2) 自动 bisect：git bisect run python 测试.py，让 Git 自己跑二分。
  3) git bisect reset 回到 main。
"""
import json
import os
import subprocess
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def 跑测试(仓库):
    r = subprocess.run([sys.executable, "测试.py"], cwd=仓库,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def 主线():
    C.清空演示目录()
    公共库指纹 = C.建公共库()
    首指纹 = C.建远程与主仓库()
    R = C.主仓库

    # 造 12 次提交：c1 已存在（首指纹），再补 c2..c12 共 11 次
    # 第 6 次提交（c6）引入 bug
    提交表 = []
    _, out = git_shorthash = C.git(R, "rev-parse", "--short", "HEAD")
    提交表.append({"序号": 1, "指纹": out.strip(), "说明": "feat: 初始化价格系统与测试", "是否坏": False})

    for i in range(2, 13):
        分钟 = i * 2
        if i == 6:
            C.写文件(R, "价格.py",
                     "# -*- coding: utf-8 -*-\n"
                     "def 折后价(原价, 折扣):\n"
                     "    return 原价 + 折扣  # BUG：把乘号写成加号\n")
            说明 = "feat: 改折扣展示（误把 * 写成 +）"
            是坏 = True
        else:
            说明 = "docs: 更新第 %d 次发布说明" % i
            是坏 = False
            C.写文件(R, "README.md",
                     "电商价格系统（第 46 课演示仓库）。\n" +
                     "".join("发布记录 %d\n" % k for k in range(2, i + 1)))
        C.git(R, "add", ".")
        C.git(R, "commit", "-q", "-m", 说明, 时间=分钟)
        _, h = C.git(R, "rev-parse", "--short", "HEAD")
        提交表.append({"序号": i, "指纹": h.strip(), "说明": 说明, "是否坏": 是坏})

    good_hash = 提交表[0]["指纹"]
    bad_hash = 提交表[-1]["指纹"]
    _, log = C.git(R, "log", "--oneline")
    正确首坏 = next(x["指纹"] for x in 提交表 if x["是否坏"])

    # ============ 方式 1：手工 bisect ============
    C.git(R, "bisect", "start")
    _, o = C.git(R, "bisect", "bad", bad_hash)
    启动输出 = o.strip()
    _, o = C.git(R, "bisect", "good", good_hash)
    首步输出 = o.strip()

    步骤 = []
    for k in range(1, 12):
        _, h = C.git(R, "rev-parse", "--short", "HEAD")
        rc, out = 跑测试(R)
        判定 = "good" if rc == 0 else "bad"
        _, bo = C.git(R, "bisect", 判定)
        步骤.append({
            "步": k, "候选": h.strip(), "测试退出码": rc,
            "测试输出": out.splitlines()[0] if out else "",
            "标记": 判定, "bisect回显": bo.strip().splitlines()[0] if bo.strip() else "",
        })
        if "first 'bad' commit" in bo or "is the first bad commit" in bo:
            break
    _, 定位输出 = C.git(R, "bisect", "log")
    C.git(R, "bisect", "reset")
    _, 回到 = C.git(R, "rev-parse", "--abbrev-ref", "HEAD")

    # ============ 方式 2：git bisect run 自动 ============
    C.git(R, "bisect", "start", bad_hash, good_hash)
    rc, run_out = C.git(R, "bisect", "run", sys.executable, "测试.py")
    自动首坏行 = next((ln for ln in run_out.splitlines()
                     if "first 'bad' commit" in ln or "is the first bad commit" in ln), "")
    自动首坏 = 自动首坏行.split(" is the first ")[0].strip() if 自动首坏行 else ""
    C.git(R, "bisect", "reset")

    证据 = {
        "公共库首指纹": 公共库指纹,
        "提交总数": len(提交表),
        "提交历史": 提交表,
        "good": good_hash, "bad": bad_hash,
        "注入坏提交": 正确首坏,
        "git_log_oneline": log,
        "手工bisect": {
            "start_bad": 启动输出, "good": 首步输出,
            "步骤": 步骤, "步数": len(步骤),
            "bisect_log": 定位输出.strip(),
            "reset后分支": 回到.strip(),
        },
        "自动bisect": {
            "返回码": rc, "首坏行": 自动首坏行, "首坏指纹": 自动首坏,
            "输出": run_out.strip().splitlines(),
        },
        "理论最多步数": 4,
    }
    p = C.保存证据("二分46.json", 证据)
    print("=== 第 1 站：git bisect 二分定位 ===")
    print("提交总数:", len(提交表), "| good:", good_hash, "| bad:", bad_hash, "| 注入坏提交:", 正确首坏)
    print("手工 bisect 步数:", len(步骤), "（理论最多 4 步）")
    for s in 步骤:
        print("  第%d步 候选=%s 测试退出码=%d 标记=%s | %s" %
              (s["步"], s["候选"], s["测试退出码"], s["标记"], s["bisect回显"]))
    print("bisect log:\n" + 定位输出.strip())
    print("自动 bisect 首坏:", 自动首坏, "| 返回码:", rc)
    print("证据:", p)


if __name__ == "__main__":
    主线()
