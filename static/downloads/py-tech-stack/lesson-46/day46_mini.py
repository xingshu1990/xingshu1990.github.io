# -*- coding: utf-8 -*-
"""第 46 课最小可验证闭环：6 步跑通 bisect / worktree / submodule / reflog。

cd code && python day46_mini.py
"""
import os
import subprocess
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    表 = C.建12提交历史()
    R = C.主仓库
    坏 = next(x["指纹"] for x in 表 if x["是否坏"])
    good, bad = 表[0]["指纹"], 表[-1]["指纹"]
    out = {}

    # 第 1 步：bisect 自动定位
    C.git(R, "bisect", "start", bad, good)
    rc, bo = C.git(R, "bisect", "run", sys.executable, "测试.py")
    行 = next((x for x in bo.splitlines() if "first 'bad' commit" in x), "")
    out["① bisect定位"] = 行.split(" is the first ")[0].strip()
    C.git(R, "bisect", "reset")

    # 第 2 步：worktree 开热修目录修 bug，主目录不动
    _, 主HEAD前 = C.git(R, "rev-parse", "--short", "HEAD")
    热修 = os.path.join(C.演示目录, "mini_热修")
    C.git(R, "worktree", "add", 热修, "-b", "hotfix/mini", "main")
    C.写文件(热修, "价格.py", "# -*- coding: utf-8 -*-\ndef 折后价(原价, 折扣):\n    return 原价 * 折扣\n")
    C.git(热修, "add", "."); C.git(热修, "commit", "-q", "-m", "fix: 还原乘法", 时间=26)
    _, 主HEAD后 = C.git(R, "rev-parse", "--short", "HEAD")
    tr = subprocess.run([sys.executable, "测试.py"], cwd=热修, capture_output=True, text=True, encoding="utf-8")
    out["② worktree热修"] = "测试通过" if tr.returncode == 0 else "失败"
    out["③ 主目录未受影响"] = 主HEAD前 == 主HEAD后

    # 第 3 步：合并热修回 main
    C.git(R, "merge", "--no-ff", "hotfix/mini", "-m", "Merge hotfix/mini: 修复折扣", 时间=28)
    tm = subprocess.run([sys.executable, "测试.py"], cwd=R, capture_output=True, text=True, encoding="utf-8")
    _, 合并指纹 = C.git(R, "rev-parse", "--short", "HEAD")
    out["④ 合并后主仓库"] = "%s %s" % (合并指纹, "测试通过" if tm.returncode == 0 else "失败")
    C.git(R, "worktree", "remove", 热修)

    # 第 4 步：submodule add
    C.git(R, "submodule", "add", "../公共库46.git", "libs/公共库")
    C.git(R, "add", ".gitmodules", "libs/公共库")
    C.git(R, "commit", "-q", "-m", "feat: 引入公共库子模块", 时间=30)
    _, 索引 = C.git(R, "ls-files", "--stage", "libs/公共库")
    out["⑤ submodule书签"] = 索引.strip()

    # 第 5 步：reset --hard 丢提交 → reflog 找回 → 一键还原
    _, 丢前 = C.git(R, "rev-parse", "--short", "HEAD")
    C.git(R, "reset", "--hard", "HEAD~1")
    _, 丢后 = C.git(R, "rev-parse", "--short", "HEAD")
    _, rl = C.git(R, "reflog", "--date=iso")
    有记录 = "reset: moving to HEAD~1" in rl
    C.git(R, "reset", "--hard", "HEAD@{1}")
    _, 还原 = C.git(R, "rev-parse", "--short", "HEAD")
    out["⑥ reflog救援"] = "%s → %s → %s（reflog记录=%s，还原成功=%s）" % (丢前, 丢后, 还原, 有记录, 丢前 == 还原)

    C.保存证据("最小闭环46.json", {"注入坏提交": 坏, "闭环": out})
    print("=== 第 46 课最小可验证闭环（6 步）===")
    for k, v in out.items():
        print("  %s：%s" % (k, v))
    print("注入坏提交：%s | bisect 定位一致：%s" % (坏, out["① bisect定位"].startswith(坏)))


if __name__ == "__main__":
    主线()
