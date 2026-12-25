# -*- coding: utf-8 -*-
"""
day41_manifest.py —— 第 41 课·第 1 站：作品线清单与指纹

要解决的问题：
    第 33–40 课做了 8 课东西，散在 200 多个脚本里。别人（包括三个月后的自己）
    问「你的作品到底有什么、版本几、哪几个文件算数」，不能靠嘴说，要有一张清单。

做法：
    1. 读运行环境（Python 版本、系统）
    2. 读 pyproject.toml 与 assistant34.__version__，核对两处版本号是否一致
    3. 按「作品件」分组点名核心文件，逐个算字节数与 sha256 前 12 位（指纹）
    4. 扫描 assistant34/tests/ 下 6 个测试文件，数出用例条数

运行：python day41_manifest.py  →  写出 清单41.json
"""
import hashlib
import json
import os
import platform
import re
import sys
import tomllib                      # 标准库：读 pyproject.toml（Python 3.11 起才有）

import assistant34                  # 作品包：import 一次，拿版本号

HERE = os.path.dirname(os.path.abspath(__file__))   # 本脚本所在目录 = code/ = 项目根
OUT = os.path.join(HERE, "清单41.json")             # 清单产物

# 作品线「点名册」：每一件 = 编号 + 名字 + 要晒出来的证据文件（相对 code/）
作品件 = [
    ("第 33 课", "服务层与日志", ["day33_service.py", "day33_check.py"]),
    ("第 34 课", "类与模块化 + unittest", ["assistant34/__init__.py", "assistant34/service.py",
                                            "assistant34/tests/test_service.py"]),
    ("第 35 课", "交付三件套", ["pyproject.toml", "README.md", "requirements.txt"]),
    ("第 36 课", "可独立分发的包", ["assistant34/resources.py", "assistant34/legacy/__init__.py"]),
    ("第 37 课", "并发编程", ["day37_io_threads.py", "day37_gil.py"]),
    ("第 38–39 课", "SQLite 与仓库", ["day39_store.py", "留言库39.db"]),
    ("第 40 课", "HTTP API 三窗口", ["day40_api.py", "day40_service.py", "留言库40.db"]),
    ("证据产物", "实测报告与对账", ["报告40.md", "对账40.json", "手算40.json",
                                    "数据40.json", "并发数据40.json"]),
]


def 指纹(路径):
    """算文件的 sha256 指纹，只取前 12 位十六进制（48 个二进制位，足够区分文件）。
    注意：必须以二进制模式 'rb' 分块读 —— 文本模式会把 Windows 的 \\r\\n 改成 \\n，指纹就变了。"""
    h = hashlib.sha256()
    with open(路径, "rb") as f:            # rb：原样读字节，不做任何换行转换
        for 块 in iter(lambda: f.read(65536), b""):   # 每次读 64 KB，大文件也不吃内存
            h.update(块)
    return h.hexdigest()[:12]


def 读工程配置():
    """读 code/pyproject.toml 里的 [project] 段：发行名、版本、Python 要求、依赖。"""
    with open(os.path.join(HERE, "pyproject.toml"), "rb") as f:   # tomllib.load 要二进制文件
        cfg = tomllib.load(f)
    p = cfg["project"]
    return {
        "name": p["name"],
        "version": p["version"],
        "requires_python": p.get("requires-python", ""),
        "dependencies": p.get("dependencies", []),
        "scripts": cfg.get("project", {}).get("scripts", {}),
    }


def 扫测试文件():
    """扫 assistant34/tests/test_*.py：数每个文件里 def test_ 开头的函数有几条。"""
    tests_dir = os.path.join(HERE, "assistant34", "tests")
    out = []
    for 名 in sorted(os.listdir(tests_dir)):
        if not (名.startswith("test_") and 名.endswith(".py")):
            continue
        p = os.path.join(tests_dir, 名)
        src = open(p, encoding="utf-8").read()
        # 只数「行首（可有缩进）def test_」——避免把注释或字符串里的字样也算进去
        n = len(re.findall(r"^\s*def test_", src, re.M))
        out.append({"file": 名, "tests": n,
                    "bytes": os.path.getsize(p), "sha12": 指纹(p)})
    return out


def main():
    cfg = 读工程配置()
    包版本 = getattr(assistant34, "__version__", "未知")
    版本一致 = (cfg["version"] == 包版本)

    pieces = []
    去重文件 = {}                         # 同一文件只算一次总体积
    for 编号, 名, 文件们 in 作品件:
        rows = []
        for rel in 文件们:
            p = os.path.join(HERE, rel.replace("/", os.sep))
            exists = os.path.isfile(p)
            if exists:
                size = os.path.getsize(p)
                rows.append({"path": rel, "exists": True, "bytes": size, "sha12": 指纹(p)})
                去重文件[rel] = size
            else:
                rows.append({"path": rel, "exists": False, "bytes": 0, "sha12": ""})
        pieces.append({
            "no": 编号, "name": 名, "files": rows,
            "file_count": len(rows),
            "bytes": sum(r["bytes"] for r in rows),
            "missing": [r["path"] for r in rows if not r["exists"]],
        })

    tests = 扫测试文件()
    test_total = sum(t["tests"] for t in tests)
    总字节 = sum(去重文件.values())

    data = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "package": {"name": cfg["name"], "import_name": "assistant34",
                    "version": 包版本, "pyproject_version": cfg["version"],
                    "version_match": 版本一致,
                    "requires_python": cfg["requires_python"],
                    "dependencies": cfg["dependencies"]},
        "pieces": pieces,
        "core_files": len(去重文件),
        "core_bytes": 总字节,
        "test_files": tests,
        "test_file_count": len(tests),
        "test_total": test_total,
        "missing_total": sum(len(p["missing"]) for p in pieces),
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 78)
    print("第 41 课 · 站 1：作品线清单与指纹（day41_manifest.py）")
    print("=" * 78)
    print("运行环境：Python %s ｜ %s" % (data["python"], data["platform"]))
    print("作品包  ：%s %s（import %s）｜ requires-python %s ｜ 运行时依赖 %d 个" % (
        cfg["name"], 包版本, "assistant34", cfg["requires_python"], len(cfg["dependencies"])))
    print("版本一致：pyproject.toml %s == assistant34.__version__ %s → %s" % (
        cfg["version"], 包版本, 版本一致))
    print()
    print("作品线点名册（%d 件，去重后 %d 个文件，合计 %s 字节 / %.1f KB）" % (
        len(pieces), len(去重文件), format(总字节, ","), 总字节 / 1024))
    print("  %-12s %-24s %-6s %-12s %-14s" % ("编号", "作品件", "文件数", "字节数", "指纹(sha256前12)"))
    for p in pieces:
        主指纹 = next((r["sha12"] for r in p["files"] if r["exists"]), "-")
        缺 = (" 缺:" + ",".join(p["missing"])) if p["missing"] else ""
        print("  %-12s %-24s %-8d %-14s %-14s%s" % (
            p["no"], p["name"], p["file_count"], format(p["bytes"], ","), 主指纹, 缺))
    print()
    print("测试文件（%d 个，共 %d 条用例）" % (len(tests), test_total))
    for t in tests:
        print("  %-22s %3d 条 ｜ %6s 字节 ｜ %s" % (
            t["file"], t["tests"], format(t["bytes"], ","), t["sha12"]))
    print("  合计：%d 条 ｜ 缺失文件：%d 个" % (test_total, data["missing_total"]))
    print()
    print("已写出：%s" % os.path.basename(OUT))


if __name__ == "__main__":
    main()
