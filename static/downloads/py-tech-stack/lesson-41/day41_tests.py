# -*- coding: utf-8 -*-
"""
day41_tests.py —— 第 41 课·第 2 站：自动化测试闸门

要解决的问题：
    作品线最怕「我改了一行，不知道有没有改坏」。第 34 课写的 75 条 unittest
    就是刹车片。本脚本用一条命令把 6 个测试文件全跑一遍，并把结果变成机器可读的
    测试41.json —— 后面「闸门」只认这份证据，不认口头「我跑过了」。

做法：
    1. 用 subprocess 起一个子进程跑 unittest discover（-v 逐条打印）
    2. 解析子进程输出：Ran 75 tests in 3.2s / OK / 每条 ... ok 计数
    3. 按模块把 75 条分到 6 个测试文件，记录耗时与退出码

运行：python day41_tests.py  →  写出 测试41.json（全过退出码 0，否则 1）
"""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "测试41.json")
预期用例数 = 75                        # 第 36 课交付时 75 条；少了说明有测试没被发现

# 子进程命令：discover 自动找 test_*.py；-s 起点目录；-t 顶层目录（决定 import 路径）；-v 逐条列出
CMD = [sys.executable, "-m", "unittest", "discover",
       "-s", "assistant34/tests", "-t", ".", "-v"]


def 解析输出(文本):
    """从 unittest -v 的输出里抠出：总条数、耗时、通过/失败/错误/跳过、每模块条数。"""
    结果 = {"ran": 0, "elapsed_s": 0.0, "status": "UNKNOWN",
            "ok": 0, "fail": 0, "error": 0, "skipped": 0, "per_module": {}}
    m = re.search(r"^Ran (\d+) tests? in ([\d.]+)s$", 文本, re.M)
    if m:
        结果["ran"] = int(m.group(1))
        结果["elapsed_s"] = float(m.group(2))

    # 最后一行非空文本就是结论：OK 或 FAILED (failures=1, errors=2) 或 NO TESTS RAN
    行们 = [l.strip() for l in 文本.splitlines() if l.strip()]
    if 行们:
        结果["status"] = 行们[-1]

    # 逐条结果有两种排法（取决于测试函数有没有写 docstring）：
    #   无 docstring：test_xx (模块.类.test_xx) ... ok          ← 一行
    #   有 docstring：test_xx (模块.类.test_xx)
    #                一句中文说明 ... ok                        ← 两行，结论在第二行末尾
    # 所以用「记住上一条 id 行所属模块，看到 ... ok 再记账」的状态机最稳。
    当前模块 = None
    id_pat = re.compile(r"^(\S+) \(([\w.]+)\)\r?$")
    结果_pat = re.compile(r"\.\.\. (ok|FAIL|ERROR|skipped.*?)\r?$")
    for 行 in 文本.splitlines():
        m = id_pat.match(行)
        if m:
            parts = m.group(2).split(".")
            当前模块 = parts[2] if len(parts) > 2 else parts[-1]
            continue
        m = 结果_pat.search(行)
        if not m or 当前模块 is None:
            continue
        结果["per_module"].setdefault(当前模块, {"ok": 0, "fail": 0, "error": 0, "skipped": 0})
        状态 = m.group(1)
        if 状态 == "ok":
            结果["ok"] += 1
            结果["per_module"][当前模块]["ok"] += 1
        elif 状态 == "FAIL":
            结果["fail"] += 1
            结果["per_module"][当前模块]["fail"] += 1
        elif 状态 == "ERROR":
            结果["error"] += 1
            结果["per_module"][当前模块]["error"] += 1
        else:
            结果["skipped"] += 1
            结果["per_module"][当前模块]["skipped"] += 1
    return 结果


def main():
    t0 = time.perf_counter()
    r = subprocess.run(CMD, cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    耗时 = round(time.perf_counter() - t0, 3)
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    解析 = 解析输出(out)

    all_pass = (r.returncode == 0 and 解析["ran"] == 预期用例数
                and 解析["fail"] == 0 and 解析["error"] == 0 and 解析["status"] == "OK")
    data = {
        "cmd": "python -m unittest discover -s assistant34/tests -t . -v",
        "returncode": r.returncode,
        "wall_s": 耗时,
        "expected": 预期用例数,
        "all_pass": all_pass,
        **解析,
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 78)
    print("第 41 课 · 站 2：自动化测试闸门（day41_tests.py）")
    print("=" * 78)
    print("命令：%s" % data["cmd"])
    print("退出码：%d ｜ 墙钟耗时：%.3f 秒 ｜ unittest 自报耗时：%.3f 秒" % (
        r.returncode, 耗时, 解析["elapsed_s"]))
    print()
    print("  %-22s %6s %6s %6s %6s" % ("测试文件", "通过", "失败", "错误", "跳过"))
    合计 = {"ok": 0, "fail": 0, "error": 0, "skipped": 0}
    for 模块 in sorted(解析["per_module"]):
        v = 解析["per_module"][模块]
        for k in 合计:
            合计[k] += v[k]
        print("  %-22s %6d %6d %6d %6d" % (模块 + ".py", v["ok"], v["fail"], v["error"], v["skipped"]))
    print("  %-22s %6d %6d %6d %6d" % ("合计", 合计["ok"], 合计["fail"], 合计["error"], 合计["skipped"]))
    print()
    print("解析结果：Ran %d tests in %.3fs ｜ 结论 %s ｜ 预期 %d 条 ｜ 闸门 %s" % (
        解析["ran"], 解析["elapsed_s"], 解析["status"], 预期用例数,
        "PASS" if all_pass else "FAIL"))
    if 解析["ran"] != 预期用例数:
        print("  !! 条数对不上：预期 %d，实际 %d —— 先查 discover 的 -s/-t 与文件名" % (预期用例数, 解析["ran"]))
    print()
    print("已写出：%s" % os.path.basename(OUT))
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
