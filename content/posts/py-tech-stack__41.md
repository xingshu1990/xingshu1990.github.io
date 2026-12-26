---
title: "第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线"
url: "/py-tech-stack/41/"
slug: "41"
date: 2026-12-21T00:00:09+08:00
description: "阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线：一句中文进去 → 前台分流三条专线（办事 / 反馈 / 反问闲聊）→ 结果写进 SQLite → 三个 HTTP 窗口对外服务。"
categories:
  - Python技术栈
tags:
  - 作品线
  - Python技术栈
lesson: 41
seo:
  images:
    - "/images/lessons/py-tech-stack/41-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果41.json`、`作品线41.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（1/6）](/images/lessons/py-tech-stack/41-01.webp)

---

## 一句话说清本课的「最小可验证闭环」

运行 `python day41_showcase.py`（脚本见本页底部下载卡片）：看到 5 行 `[n/5] ... OK` 走完，最后两行是 `作品线卡片：作品线41.md（3,283 字符）` 和 `闸门结论：5 / 5 道通过 → 作品线可交付`。这两行出来，闭环就通了；本课其余 9 站都是给这两行字提供证据。

## 生活化引入：装修完了要「交房验收」，不是把家具堆在门口

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（2/6）](/images/lessons/py-tech-stack/41-02.webp)

第 33–40 课像给一套房子做了 8 次施工：

- 第 33 课：装了水电（服务层 + [日志](/py-tech-stack/33/)）
- 第 34 课：把散装材料收进标准柜子（类与模块化 + [unittest](/py-tech-stack/34-unittest/)）
- 第 35 课：写了户型说明书（pyproject / README / requirements）
- 第 36 课：把整套房子做成能搬走的样板间（可独立[分发](/py-tech-stack/36/)的包 v2.2.0）
- 第 37 课：试过同时开 10 个水龙头（并发）
- 第 38–39 课：建了仓库并整理货架（[SQLite](/py-tech-stack/38-sqlite-sqlite3/) + 仓库类）
- 第 40 课：在墙上开了三个窗口（POST /ask、GET /history、GET /stats）

今天不添新家具，只做「交房验收」六件事：

1. **贴清单**：每件东西叫什么、什么版本、指纹多少（站 1）
2. **拉总电闸试一遍**：75 条测试一条不少地跑过（站 2）
3. **打开三个水龙头看有没有水**：12 个请求跑通，再抄表对账（站 3）
4. **签字画押**：五道闸门 39 个检查项，一票否决（站 4）
5. **写交房说明**：一条命令生成作品卡（站 5）
6. **把账本算清楚**：8 段手算，汇报时不念稿（站 6）

装修最怕的不是墙塌了（会报错，谁都知道），而是「灯不亮但没人说」——**静默错**：不抛异常、退出码 0、屏幕全绿，数字却是错的。本课 13 个坑里有 6 个是静默错，站 7 一个个现场复现。

## 本课构建顺序路线表（共 10 站，约 90 分钟）

| 站 | 解决什么 | 新增内容 | 验证点 | 预计分钟 |
|---|---|---|---|---|
| 1 | 作品有哪些、版本几、指纹多少 | `day41_manifest.py` → `清单41.json` | 8 件 / 22 文件 / 245,068 字节，缺失 0 | 6 |
| 2 | 改一行会不会改坏 | `day41_tests.py` → `测试41.json` | `Ran 75 tests ... OK`，6 个文件解析出 75 条 | 8 |
| 3 | 连起来能不能跑、数字对不对 | `day41_smoke.py` → `演示41.json`、`演示41.db` | 12 个请求 9 个 2xx，8 项对账全一致 | 12 |
| 4 | 什么叫「可以交付」 | `day41_gates.py` → `闸门41.json` | 5 / 5 道闸门，39 个检查项全过 | 8 |
| 5 | 一条命令出作品卡 | `day41_showcase.py` → `作品线41.md`、`作品线41.json` | 5 步 OK，作品卡 3,283 字符 | 12 |
| 6 | 数字自己算得出 | `day41_handcalc.py` → `手算41.json` | 8 段：100.0% / 75.0% / 15 页 / 612 字节 | 8 |
| 7 | 演示现场别翻车 | `day41_errors.py` → `报错41.json` | 13 个坑真实复现，6 个静默错 | 12 |
| 8 | 把结论变成断言 | `day41_check.py` | `自检结果：69 / 69 项通过` | 6 |
| 9 | 自己发 3 条请求、算 6 个数 | `day41_hw.py` + `_hw41_check.py` | `作业复核：24 / 24 项通过` | 10 |
| 10 | 留一份实测记录 | `day41_report.py` → `报告41.md` | 5,484 字符汇总 | 4 |
| 机动 | 复跑、提问、改一处看闸门反应 | — | 改坏一处闸门必须变红 | 4 |

## 整体图：作品线是一条「只认证据」的验收流水线

```text
第 33–40 课产物（脚本 / 包 / 库 / 报告）
        │  只读，不改一行
        ▼
[1 清单 day41_manifest.py] ──→ 清单41.json ──┐
[2 测试 day41_tests.py]    ──→ 测试41.json ──┤
[3 冒烟 day41_smoke.py]    ──→ 演示41.json ──┼─→ [4 闸门 day41_gates.py] → 闸门41.json
        │                    演示41.db       │            │ 5 道 39 项，一票否决
        └─ 8 项对账 ────────────────────────┘            ▼
[6 手算 day41_handcalc.py] ──→ 手算41.json ───────→ [5 总导演 day41_showcase.py]
                                                             │
                                                             ▼
                                             作品线41.md（给人看）+ 作品线41.json（给程序看）
```

三条铁律，先记住：

1. 本课**不修改**第 33–40 课的任何脚本与库；只读它们的产物。演示库与作业库由 `day40_build.准备库()` 从 `留言库39.db` 复制而来，历史证据保持原样。
2. 每一步只认上一步写出的 [JSON](/py-tech-stack/10-json/) 文件，不认「我记得跑过了」。
3. 任何脚本失败都用退出码说话：`0` 才算过；总导演只看 `returncode`。

---

## 第 1 站：作品清单 `day41_manifest.py`——先给作品线「上户口」（约 6 分钟）

### 这一步解决什么问题

8 课做下来，`code/` 里有 200 多个脚本。别人问「你的作品到底有什么、版本几、哪几个文件算数、有没有缺件」，靠嘴说没有说服力。这一站产出一张机器可读的**清单**：作品包身份 + 8 件作品点名册 + 每个文件的字节数与 sha256 指纹 + 6 个测试文件的用例条数。

### 新增或改动了什么

- 新增 `day41_manifest.py`，写出 `code/清单41.json`
- 不改任何旧文件；只读 `pyproject.toml`、`assistant34` 包与 22 个点名文件

### 完整可运行代码（逐行中文注释）

```python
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
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 1：作品线清单与指纹（day41_manifest.py）
==============================================================================
运行环境：Python 3.13.14 ｜ Windows-11-10.0.22631-SP0
作品包  ：shop-assistant 2.2.0（import assistant34）｜ requires-python >=3.11 ｜ 运行时依赖 0 个
版本一致：pyproject.toml 2.2.0 == assistant34.__version__ 2.2.0 → True

作品线点名册（8 件，去重后 22 个文件，合计 245,068 字节 / 239.3 KB）
  编号           作品件                      文件数    字节数          指纹(sha256前12) 
  第 33 课       服务层与日志                   2        21,710         b64e33cfea71  
  第 34 课       类与模块化 + unittest         3        18,371         633d4866df83  
  第 35 课       交付三件套                    3        13,536         13732ae32a03  
  第 36 课       可独立分发的包                  2        2,741          76b8b593c10f  
  第 37 课       并发编程                     2        11,919         b9ece8a21654  
  第 38–39 课    SQLite 与仓库               2        70,214         f586ca9c61c1  
  第 40 课       HTTP API 三窗口             3        85,683         4ebb88751f6a  
  证据产物         实测报告与对账                  5        20,894         10134b8d3e99  

测试文件（6 个，共 75 条用例）
  test_config.py          15 条 ｜  6,065 字节 ｜ a821c301e92b
  test_delivery.py         7 条 ｜  7,724 字节 ｜ dc179c5d83ad
  test_http.py            24 条 ｜ 14,055 字节 ｜ 834afa02040b
  test_packaging.py        6 条 ｜  7,739 字节 ｜ c53e304be500
  test_regression.py       6 条 ｜  4,302 字节 ｜ a23e9ef5db2b
  test_service.py         17 条 ｜  9,365 字节 ｜ c0fadace246b
  合计：75 条 ｜ 缺失文件：0 个

已写出：清单41.json
```

### 代码拆解

1. **为什么指纹用 `open(path, "rb")` 分块读？** 文本模式在 Windows 上会把 `\r\n` 悄悄改成 `\n`，同一份文件算出的 sha256 就变了（站 7 坑 11 会现场复现）。`rb` 原样读字节；`iter(lambda: f.read(65536), b"")` 每次读 64 KB，几百 MB 的文件也不吃内存。
2. **为什么只取前 12 位？** 12 位十六进制 = 48 个二进制位，空间约 281 万亿种，两个不同文件撞指纹的概率约 3.6×10⁻¹⁵；展示又短，够用。
3. **为什么用 `tomllib` 读 `pyproject.toml`，而不是 `open().read()` 找字符串？** 字符串查找会把注释里的 `version = "9.9.9"` 也当成配置。`tomllib.load()` 按 TOML 语法解析，只拿 `[project]` 段里的真值；而且它要二进制文件句柄，正好和「读字节」的习惯一致。
4. **为什么版本一致要单独算一个布尔 `版本一致`？** 第 35 课的 `test_delivery` 里已经有一条测试守着「`pyproject.toml` 的版本 == `assistant34.__version__`」。清单再算一遍，是为了让**闸门 G1** 不跑测试也能立刻判断「两处版本是否一致」——同一个事实，两种证据互相印证。
5. **为什么点名册是手写的列表，而不是自动扫目录？** 自动扫目录会把 200 多个教学脚本（`day01.py` 到 `day40.py`）全算成作品，体积和「作品件」都失真。点名册是**人做的判断**：哪 8 件算作品、每件用哪几个文件当证据；脚本只负责把这份判断变成可复核的数字。
6. **`去重文件` [字典](/py-tech-stack/05-dict/)在干嘛？** 同一文件可能被两件作品引用（例如 `留言库39.db` 在证据里出现），字典按相对路径去重，总体积 `core_bytes` 只算一次，所以是 22 个文件而不是各件文件数直接相加。

### 数学小课堂 1：十六进制、二进制位与 2^48

- 十六进制一位有 16 种取值（0–9、a–f），对应 **4 个二进制位**（2⁴=16）。所以 12 位十六进制 = 12 × 4 = **48 位**。
- 48 位的空间是 2⁴⁸ = 281,474,976,710,656 ≈ **281.47 万亿**。两个文件撞指纹的概率约 1 ÷ 281,474,976,710,656 ≈ 3.6×10⁻¹⁵。
- 字节换 KB 除以 **1024**（2¹⁰），不是 1000：245,068 ÷ 1024 = 239.324… ≈ **239.3 KB**。硬盘厂商爱用 1000 标容量，所以「1 TB 硬盘装进电脑只有 931 GB」——差的不是容量，是尺子。
- 小自测：8 位十六进制等于多少位二进制？空间多大？答案：32 位；2³² = 4,294,967,296 ≈ 42.95 亿。

### 英语小课堂 1：清单里的 8 个词

| 词 | 读音/拆解 | 大白话 |
|---|---|---|
| manifest | mani（手）+ fest（抓） | 清单、舱单：把东西一件件列出来 |
| fingerprint | finger 手指 + print 印 | 指纹：文件的「身份缩写」 |
| hash | 剁碎、杂烩 | 哈希：把任意长度内容压成固定长度的一串字符 |
| version | ver- 转 | 版本号：主.次.修（2.2.0） |
| dependency | de- 向下 + pend 挂 | 依赖：运行时要借用的别的库 |
| platform | plat 平 + form 形 | 平台：操作系统与版本 |
| missing | miss 丢失 | 缺失的（文件） |
| evidence | e- 出 + vid 看 | 证据：能拿出来复核的东西 |

### 验证点（30 秒）

1. 屏幕出现 `作品线点名册（8 件，去重后 22 个文件，合计 245,068 字节 / 239.3 KB）`，且 `缺失文件：0 个`。
2. 打开 `code/清单41.json`，能搜到 `"version_match": true` 与 `"test_total": 75`。

### 小练习（1 分钟）

把 `day37_gil.py` 加进「第 37 课 并发编程」那件的文件列表，重跑 `python day41_manifest.py`，看字节数增加多少、指纹列第一个值变没变（主指纹取该件第一个存在的文件，所以不会变）。

---

## 第 2 站：测试闸门 `day41_tests.py`——75 条用例一条都不能少（约 8 分钟）

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（3/6）](/images/lessons/py-tech-stack/41-03.webp)

### 这一步解决什么问题

<mark class="term-hl">作品线</mark>最怕「我改了一行，不知道有没有改坏」。第 34 课写的 75 条 unittest 就是刹车片。这一站用一条子进程命令把 6 个测试文件全跑一遍，并把「Ran 多少条、通过多少、结论是什么、退出码几」解析成 `测试41.json`——后面闸门只认这份证据。

### 新增或改动了什么

- 新增 `day41_tests.py`，写出 `code/测试41.json`
- 子进程命令：`python -m unittest discover -s assistant34/tests -t . -v`

### 完整可运行代码（逐行中文注释）

```python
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
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 2：自动化测试闸门（day41_tests.py）
==============================================================================
命令：python -m unittest discover -s assistant34/tests -t . -v
退出码：0 ｜ 墙钟耗时：3.004 秒 ｜ unittest 自报耗时：2.767 秒

  测试文件                       通过     失败     错误     跳过
  test_config.py             15      0      0      0
  test_delivery.py            7      0      0      0
  test_http.py               24      0      0      0
  test_packaging.py           6      0      0      0
  test_regression.py          6      0      0      0
  test_service.py            17      0      0      0
  合计                         75      0      0      0

解析结果：Ran 75 tests in 2.767s ｜ 结论 OK ｜ 预期 75 条 ｜ 闸门 PASS

已写出：测试41.json
```

### 代码拆解

1. **为什么用 `subprocess` 起子进程，而不是 `import unittest` 在同一个进程里跑？** 三条理由：① 拿到真实的**退出码**（0 / 1 / 5），总导演就靠它判成败；② 测试里可能改环境变量、改工作目录，子进程崩了不连累父进程；③ 和用户在终端敲的命令一模一样，排错时没有「脚本里跑得过、终端里跑不过」的差距。
2. **为什么必须 `encoding="utf-8", errors="replace"`？** 本机开了 UTF-8 模式，但换一台没开的 Windows，子进程输出可能是 GBK；不写 `encoding` 就按系统默认解码，遇到解不动的字节直接抛 `UnicodeDecodeError`（站 7 坑 07）。`errors="replace"` 保证即使有坏字节也继续解析，不中断。
3. **为什么 `-v` 的输出要用状态机解析？** 这 75 条测试的函数都写了中文 docstring，unittest 会把一条结果拆成两行：第一行是 `test_xx (模块.类.test_xx)`，第二行是 `一句说明 ... ok`。所以要先「记住上一条 id 行属于哪个模块」，再在 `... ok` 那行记账。另外输出行尾带 `\r`（CRLF），正则里要容忍。
4. **为什么断言 `ran == 75`，而不是只看结论 `OK`？** 这是本课第一个**假绿**陷阱：`python -m unittest assistant34.tests` 会输出 `Ran 0 tests ... NO TESTS RAN`，一条没跑，屏幕上没有 `FAILED`。只看「有没有 FAILED」就会把「没测」当成「全过」（站 7 坑 02）。所以 `all_pass` 要同时满足：退出码 0、`ran == 75`、`fail == 0`、`error == 0`、`status == "OK"`。
5. **`wall_s` 与 `elapsed_s` 差在哪？** `elapsed_s` 是 unittest 自己报的「跑测试用了多久」（2.767 秒）；`wall_s` 是父进程掐表的总时间（3.004 秒），多出来的约 0.24 秒是启动 Python 解释器、import 模块的开销。汇报时说清楚用的是哪把尺子。

### 数学小课堂 2：通过率与平均值

- 通过率 = 通过条数 ÷ 总条数 × 100% = 75 ÷ 75 × 100% = **100.0%**。
- 单条平均耗时 = 总耗时 ÷ 条数 = 2.722 秒 ÷ 75 = 0.03629… 秒 ≈ **36.3 毫秒/条**（×1000 换成毫秒）。
- 为什么用平均值要小心：75 条里有几条要起 HTTP 服务、读 CSV，慢得多；平均值会被它们拉高。想看真实分布，可以另算最大值与中位数（本课不展开）。
- 小自测：如果 75 条里失败了 3 条，通过率是多少？答案：72 ÷ 75 = 96.0%。

### 英语小课堂 2：测试相关的 8 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| discover | dis- 分开 + cover 盖 | 自动发现：从起点目录往下找 `test_*.py` |
| verbose | verb 话多 | 啰嗦模式：每条用例都打印一行（`-v`） |
| assertion | assert 断言、坚称 | 断言：写一句「必须为真」，不为真就报错 |
| parse | 解析 | 把一段文本拆成结构化数据 |
| status | 状态 | 结论：OK / FAILED / NO TESTS RAN |
| elapsed | e- 出 + lapse 滑过 | 流逝的时间（unittest 自报耗时） |
| expected | ex- 出 + spect 看 | 预期的（条数 75） |
| suite | 一套 | 测试套件：一组用例的集合 |

### 验证点（30 秒）

1. 屏幕表格 6 行：`test_config.py 15`、`test_delivery.py 7`、`test_http.py 24`、`test_packaging.py 6`、`test_regression.py 6`、`test_service.py 17`，合计 75。
2. 最后一行 `闸门 PASS`，且 `echo $?`（或 `echo %ERRORLEVEL%`）是 0。

### 小练习（1 分钟）

把 `CMD` 里的 `-v` 删掉再跑一次，观察 `per_module` 变成几个模块、`ok` 变成几——理解「解析依赖输出格式」这件事。

---

## 第 3 站：冒烟演示 `day41_smoke.py`——12 个请求 + 8 项对账（约 12 分钟）

### 这一步解决什么问题

分块能跑不等于连起来能跑。这一站把第 40 课的零件重新装一遍并当场演示：建演示库 → 起服务 → 三个窗口各发几条 → 故意发 3 条错的 → 最后把 `/stats` 的数字和直接查 SQL 的数字逐项对账。全程只用本机 `127.0.0.1`，端口用 `0` 让系统挑空闲的，不抢 8765。

### 新增或改动了什么

- 新增 `day41_smoke.py`，写出 `code/演示41.json`、`code/演示41.db`、`code/服务访问41.log`
- 复用第 40 课：`day40_build.准备库`、`助手服务`、`day40_api.make_server`

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_smoke.py —— 第 41 课·第 3 站：一条龙冒烟演示

要解决的问题：
    作品线不能只「分块能跑」，要证明「连起来能跑」：建演示库 → 起服务 →
    三个窗口都通 → 出错有明确答案 → 接口数字和直接查库一致。

做法（全部在本机 127.0.0.1 上完成，端口用 0 让系统挑空闲的，不抢 8765）：
    1. 复制 留言库39.db → 演示41.db（WAL + busy_timeout 5000）
    2. 起 day40_api 的 HTTP 服务（业务层用 助手服务）
    3. 发 5 条 POST /ask：办事 2 条、反馈 1 条、反问 1 条、闲聊 1 条
    4. 发 4 条 GET：/history?limit=3、?route=feedback、?q=退款、/stats
    5. 发 3 条错误探针：GET /ask → 405、坏 JSON → 400、201 字 → 413
    6. 8 项对账：HTTP /stats 的数字 vs 直接用 SQL 查库的数字
    合计 12 个请求（9 个 200 + 3 个 4xx）

运行：python day41_smoke.py  →  写出 演示41.json
"""
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API              # 第 40 课：HTTP 门面（make_server 可注入 service）
import day40_build                    # 第 40 课：准备库（复制 39 号库并切 WAL）
from day40_service import 助手服务     # 第 40 课：业务层（ask / history / stats）

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "演示41.db")
LOG = os.path.join(HERE, "服务访问41.log")
OUT = os.path.join(HERE, "演示41.json")

演示消息 = [                          # 5 条固定台词，覆盖小助手的四条出路
    ("S001", "番茄还有货吗？"),
    ("S002", "土豆送到乡下多少钱？还有货吗？"),
    ("S003", "退款到账了吗？昨天申请的退款到现在没动静。"),
    ("S004", "送到小区要运费吗？"),
    ("S005", "你好，在吗？"),
]

def 请求(port, method, path, payload=None, raw=None):
    """发一个 HTTP 请求，返回 (状态码, 解析后的 dict)；4xx/5xx 也照常解析不抛异常。"""
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")   # 字典 → UTF-8 字节
    else:
        data = None
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:          # 4xx/5xx：urllib 会抛异常，要手动接住
        return e.code, json.loads(e.read().decode("utf-8"))

def main():
    db = day40_build.准备库(DB)
    svc = 助手服务(db, service_name="day41-showcase")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=LOG)   # port=0：系统挑空闲端口
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()      # 后台线程接客
    已发 = 0
    try:
        # ---------- 1) 5 条 POST /ask ----------
        asks = []
        for mid, text in 演示消息:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            已发 += 1
            asks.append({
                "id": mid, "status": st, "route": b.get("route"), "intent": b.get("intent"),
                "sentiment": b.get("sentiment"), "steps": b.get("steps"),
                "tools": b.get("tools"), "reply": b.get("reply"),
                "elapsed_ms": b.get("elapsed_ms"),
            })

        # ---------- 2) 4 条 GET ----------
        st1, h3 = 请求(port, "GET", "/history?limit=3"); 已发 += 1
        st2, hf = 请求(port, "GET", "/history?route=feedback"); 已发 += 1
        # 中文参数必须先 percent-encode：退款 6 字节 → %E9%80%80%E6%AC%BE 18 个字符
        st3, hq = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款")); 已发 += 1
        st4, stats = 请求(port, "GET", "/stats"); 已发 += 1

        history3 = {"status": st1, "total": h3["total"], "count": h3["count"],
                    "ids": [x["id"] for x in h3["items"]]}
        history_feedback_total = hf["total"]
        history_refund = {"status": st3, "total": hq["total"], "ids": [x["id"] for x in hq["items"]]}

        # ---------- 3) 3 条错误探针 ----------
        e1_st, e1_b = 请求(port, "GET", "/ask"); 已发 += 1
        e2_st, e2_b = 请求(port, "POST", "/ask", raw=b"{not json"); 已发 += 1
        e3_st, e3_b = 请求(port, "POST", "/ask", {"text": "啊" * 201}); 已发 += 1
        errors = [
            {"case": "GET /ask（方法不对）", "status": e1_st, "code": e1_b.get("code")},
            {"case": "POST /ask 坏 JSON", "status": e2_st, "code": e2_b.get("code")},
            {"case": "POST /ask 201 字", "status": e3_st, "code": e3_b.get("code")},
        ]

        # ---------- 4) 8 项对账：HTTP /stats 的数字 vs 直接查库 ----------
        conn = sqlite3.connect(db)
        try:
            sql = {
                "留言总数": conn.execute("SELECT COUNT(*) FROM 留言").fetchone()[0],
                "回复数": conn.execute("SELECT COUNT(*) FROM 回复").fetchone()[0],
                "未回复": conn.execute(
                    "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                    "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)").fetchone()[0],
                "提及退款": conn.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'").fetchone()[0],
                "平均字数": conn.execute("SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言").fetchone()[0],
                "历史总数": conn.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0],
                "路由task": conn.execute("SELECT COUNT(*) FROM 助手历史 WHERE 路由 = 'task'").fetchone()[0],
                "路由feedback": conn.execute("SELECT COUNT(*) FROM 助手历史 WHERE 路由 = 'feedback'").fetchone()[0],
            }
        finally:
            conn.close()
        路由 = {r["路由"]: r["条数"] for r in stats["history"]["by_route"]}
        http_side = {
            "留言总数": stats["messages"]["total"],
            "回复数": stats["messages"]["replies"],
            "未回复": stats["messages"]["unreplied"],
            "提及退款": stats["messages"]["refund_mentions"],
            "平均字数": stats["messages"]["avg_chars"],
            "历史总数": stats["history"]["total"],
            "路由task": 路由.get("task", 0),
            "路由feedback": 路由.get("feedback", 0),
        }
        reconcile = [{"item": k, "http": http_side[k], "sql": sql[k], "same": http_side[k] == sql[k]}
                     for k in sql]
        reconcile_all = all(x["same"] for x in reconcile)

        ok2xx = sum(1 for a in asks if a["status"] == 200) + \
            sum(1 for x in (st1, st2, st3, st4) if x == 200)
        err4xx = sum(1 for e in errors if 400 <= e["status"] < 500)

        data = {
            "db": os.path.basename(db), "db_bytes": os.path.getsize(db),
            "asks": asks,
            "history_limit3": history3,
            "history_feedback_total": history_feedback_total,
            "history_refund": history_refund,
            "stats": {
                "messages": stats["messages"],
                "history_total": stats["history"]["total"],
                "by_route": 路由,
                "sentiment": {r["情感"]: r["条数"] for r in stats["history"]["sentiment"]},
                "tools": stats["history"]["tools"],
                "tools_total": stats["history"]["tools_total"],
                "service": stats["service"],
            },
            "errors": errors,
            "reconcile": reconcile,
            "reconcile_all": reconcile_all,
            "counts": {"sent": 已发, "ok2xx": ok2xx, "err4xx": err4xx},
        }
        json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

        print("=" * 78)
        print("第 41 课 · 站 3：一条龙冒烟演示（day41_smoke.py）")
        print("=" * 78)
        print("演示库：%s ｜ %d 字节 ｜ 服务端口：127.0.0.1:%d ｜ 服务名：%s" % (
            data["db"], data["db_bytes"], port, svc.service_name))
        print()
        print("【1】5 条 POST /ask")
        for a in asks:
            print("  [%d] %s → %-8s %-15s %-4s 步=%d 工具=%s" % (
                a["status"], a["id"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
                a["steps"], ",".join(a["tools"]) if a["tools"] else "-"))
        print()
        print("【2】4 条 GET")
        print("  /history?limit=3      → [%d] total=%d count=%d ids=%s" % (
            history3["status"], history3["total"], history3["count"], history3["ids"]))
        print("  /history?route=feedback → [%d] total=%d" % (st2, history_feedback_total))
        print("  /history?q=退款        → [%d] total=%d ids=%s" % (
            st3, history_refund["total"], history_refund["ids"]))
        print("  /stats                → [%d] 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字" % (
            st4, stats["messages"]["total"], stats["messages"]["replies"],
            stats["messages"]["unreplied"], stats["messages"]["refund_mentions"],
            stats["messages"]["avg_chars"]))
        print("                          历史 %d ｜ 路由 %s ｜ 工具合计 %d ｜ 服务 requests=%d ok=%d errors=%d" % (
            stats["history"]["total"],
            " ".join("%s=%d" % (k, v) for k, v in sorted(路由.items())),
            stats["history"]["tools_total"], stats["service"]["requests"],
            stats["service"]["ok"], stats["service"]["errors"]))
        print()
        print("【3】3 条错误探针")
        for e in errors:
            print("  %-22s → [%d] %s" % (e["case"], e["status"], e["code"]))
        print()
        print("【4】8 项对账（HTTP /stats vs 直接 SQL 查库）")
        for x in reconcile:
            print("  %-8s HTTP=%-6s SQL=%-6s %s" % (
                x["item"], x["http"], x["sql"], "一致" if x["same"] else "!! 不一致"))
        print("  对账结论：%s" % ("8 / 8 全一致 True" if reconcile_all else "存在不一致，需排查"))
        print()
        print("请求账：发出 %d 个（2xx %d 个，4xx %d 个）" % (
            已发, ok2xx, err4xx))
        print("已写出：%s" % os.path.basename(OUT))
    finally:
        httpd.shutdown()                 # 停掉后台接客线程
        httpd.server_close()             # 释放端口

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 3：一条龙冒烟演示（day41_smoke.py）
==============================================================================
演示库：演示41.db ｜ 61440 字节 ｜ 服务端口：127.0.0.1:13974 ｜ 服务名：day41-showcase

【1】5 条 POST /ask
  [200] S001 → task     stock_check     -    步=1 工具=查库存
  [200] S002 → task     cost_and_stock  -    步=3 工具=查价格,查库存,算运费
  [200] S003 → feedback -               差评   步=0 工具=-
  [200] S004 → clarify  -               -    步=0 工具=-
  [200] S005 → chat     -               -    步=0 工具=-

【2】4 条 GET
  /history?limit=3      → [200] total=24 count=3 ids=['S005', 'S004', 'S003']
  /history?route=feedback → [200] total=9
  /history?q=退款        → [200] total=2 ids=['S003', 'M11']
  /stats                → [200] 留言 40 / 回复 10 / 未回复 30 / 退款 8 / 平均 17.40 字
                          历史 24 ｜ 路由 chat=3 clarify=2 feedback=9 task=10 ｜ 工具合计 23 ｜ 服务 requests=5 ok=5 errors=0

【3】3 条错误探针
  GET /ask（方法不对）         → [405] METHOD_NOT_ALLOWED
  POST /ask 坏 JSON       → [400] BAD_JSON
  POST /ask 201 字        → [413] TOO_LONG

【4】8 项对账（HTTP /stats vs 直接 SQL 查库）
  留言总数     HTTP=40     SQL=40     一致
  回复数      HTTP=10     SQL=10     一致
  未回复      HTTP=30     SQL=30     一致
  提及退款     HTTP=8      SQL=8      一致
  平均字数     HTTP=17.4   SQL=17.4   一致
  历史总数     HTTP=24     SQL=24     一致
  路由task   HTTP=10     SQL=10     一致
  路由feedback HTTP=9      SQL=9      一致
  对账结论：8 / 8 全一致 True

请求账：发出 12 个（2xx 9 个，4xx 3 个）
已写出：演示41.json
```

### 代码拆解

1. **为什么 `make_server("127.0.0.1", 0, ...)` 用端口 0？** 端口 0 是「请操作系统随便挑一个没人用的端口」，挑完从 `httpd.server_address[1]` 读出来。这样测试和演示永远不会撞上 8765 被占（坑 04），也能在一台机器上同时跑多个演示。
2. **为什么 `threading.Thread(..., daemon=True).start()` 之后还要 `shutdown()` + `server_close()`？** `serve_forever()` 是死循环，放后台线程里才能让主线程继续发请求；结束时 `shutdown()` 通知循环退出，`server_close()` 释放端口。放在 `finally` 里，保证中途报错也能关掉，不留下占着端口的僵尸服务。
3. **为什么 `请求()` 要 `except urllib.error.HTTPError`？** `urllib` 遇到 4xx/5xx 会直接抛异常，可错误探针要的恰恰是 4xx 的响应体（里面有 `code`）。接住 `HTTPError` 后从 `e.read()` 读 JSON，和正常响应一样返回 `(状态码, 字典)`，后面的代码就不用分两套写法。
4. **为什么中文查询参数要 `urllib.parse.quote("退款")`？** URL 里不能直接放中文，要先做百分号编码：`退款` 的 UTF-8 是 6 个字节，编码后是 `%E9%80%80%E6%AC%BE`，18 个字符（3 倍）。不编码直接拼进 URL，`urllib` 会在发送前抛 `UnicodeEncodeError`（第 40 课坑 15）。
5. **为什么对账要直接查 SQL，而不是再请求一次 `/stats` 对比？** 再请求一次 `/stats` 比的是「接口和它自己」，同一个 bug 会同时出现在两边，比了等于没比。直接 `sqlite3.connect(db)` 用 `COUNT(*)`、`AVG(LENGTH(留言))` 独立算一遍，才是两把不同的尺子量同一个东西。
6. **12 个请求怎么数出来的？** 5 条 `POST /ask` + 4 条 GET（`/history?limit=3`、`?route=feedback`、`?q=退款`、`/stats`）+ 3 条错误探针（GET `/ask`、坏 JSON、201 字）= 12；其中 5 + 4 = 9 个 200，3 个 4xx。服务自己的计数器只统计 `/ask`，所以 `/stats` 里 `requests=5`，两者不要混。
7. **为什么每次开头都调 `day40_build.准备库(DB)`？** 它会把 `留言库39.db` 重新复制成干净的 `演示41.db`（历史 19 行）。不重置就重跑，换新 id 会让历史悄悄从 24 涨到 25、26（坑 10）；同 id 重发因为 UPSERT 不增行，又不容易发现，这就是「静默漂移」。

### 数学小课堂 3：字节、字符、百分号编码与 4096

- 一个中文字在 UTF-8 里占 **3 个字节**，一个英文字母/数字/标点占 **1 个字节**。`"番茄还有货吗？"` 是 7 个字符 = 21 字节。
- 请求体 `{"text": "番茄还有货吗？", "id": "S001"}` 是 **33 个字符 / 47 个字节**；其中 `{"text": ""}` 这个空壳占 12 字节。
- 200 字的消息：200 × 3 + 12 = **612 字节**；201 字：201 × 3 + 12 = **615 字节**。615 < 4096，所以 201 字不是被 HTTP 层拦成 `TOO_LARGE`，而是被业务层拦成 `TOO_LONG`。
- 4096 字节的 HTTP 上限最多装 4096 ÷ 3 = **1365 余 1** 个中文字（不含外壳），而业务层只让写 200 字——两层上限，先撞到的是业务层。
- 请求占比：2xx 9 ÷ 12 = **75.0%**；4xx 3 ÷ 12 = **25.0%**；两者相加 100.0%。
- 小自测：`"你好"` 在 UTF-8 里几个字节？百分号编码后几个字符？答案：6 字节；`%E4%BD%A0%E5%A5%BD` 18 个字符。

### 英语小课堂 3：演示与对账的 8 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| smoke test | smoke 烟 | 冒烟测试：先通电看冒不冒烟，再谈功能 |
| reconcile | re- 再 + concile 使一致 | 对账：两边数字对到一致 |
| probe | 探针 | 故意发一条错的，看系统怎么答 |
| quote | 引用、加引号 | 百分号编码（URL 里把中文变成 %XX） |
| stats | statistics 统计 | 体检报告：/stats 返回的一堆数字 |
| probe / case | case 案例 | 一条测试场景 |
| shutdown | shut 关 + down 下 | 让服务循环停下来 |
| drift | 漂流 | 漂移：没重置导致数字悄悄变 |

### 验证点（1 分钟）

1. 5 条 `POST /ask` 全 `[200]`，路由依次是 `task task feedback clarify chat`。
2. `/history?limit=3` 是 `total=24 count=3 ids=['S005', 'S004', 'S003']`；`?q=退款` 是 `['S003', 'M11']`。
3. 最后两行：`对账结论：8 / 8 全一致 True` 与 `请求账：发出 12 个（2xx 9 个，4xx 3 个）`。

### 小练习（1 分钟）

把 `演示消息` 里的 S004 那句换成 `"退款什么时候到账？"`，重跑，看 S004 的路由从 `clarify` 变成什么、`/history?q=退款` 从 2 条变成几条（做完记得改回来，否则后面闸门 G3 会红）。

---

## 第 4 站：五道闸门 `day41_gates.py`——把「可以交付」写成 39 条 True/False（约 8 分钟）

### 这一步解决什么问题

「我觉得能跑」不算数。这一站把验收标准写成 5 道闸门，每道闸门下面挂若干条可判定的检查（True/False）；只要有一条 False，整道闸门 FAIL，脚本退出码 1——**一票否决**。总导演看到退出码非 0 就停，不生成作品卡。

### 新增或改动了什么

- 新增 `day41_gates.py`，写出 `code/闸门41.json`
- 读入 `清单41.json`、`测试41.json`、`演示41.json`，并检查 12 个产物文件是否存在

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_gates.py —— 第 41 课·第 4 站：五道闸门验收

要解决的问题：
    「我觉得能跑」不算数。把作品线的验收标准写成 5 道闸门，每道闸门下面挂若干条
    可判定的检查（True/False），全过才算作品线交付；有一票否决，退出码 1。

五道闸门：
    G1 环境闸门：Python ≥ 3.11、版本号 2.2.0、pyproject 与包版本一致、零依赖、点名册不缺件
    G2 测试闸门：75 条用例全过、0 失败 0 错误、退出码 0（读 测试41.json）
    G3 接口闸门：5 条 /ask 路由对、/history 与 /stats 数字对、3 条错误探针状态码对（读 演示41.json）
    G4 对账闸门：HTTP 返回的 8 个数字与直接查库一致（读 演示41.json）
    G5 产物闸门：关键产物文件都在磁盘上（清单/测试/演示/报告/库/配置）

运行：python day41_gates.py  →  写出 闸门41.json（全过退出码 0，否则 1）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "闸门41.json")

产物清单 = [                              # G5 要逐个确认存在的文件（相对 code/）
    "清单41.json", "测试41.json", "演示41.json", "演示41.db",
    "报告40.md", "对账40.json", "手算40.json", "数据40.json",
    "留言库39.db", "留言库40.db", "README.md", "pyproject.toml",
]

def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def 闸门(gid, 名, 检查项):
    """检查项 = [(说明, True/False), ...]；一道闸门里有一条 False 就整道不过。"""
    rows = [{"label": k, "pass": bool(v)} for k, v in 检查项]
    return {"id": gid, "name": 名, "pass": all(r["pass"] for r in rows),
            "passed": sum(1 for r in rows if r["pass"]), "total": len(rows), "items": rows}

def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")

    版本元组 = tuple(int(x) for x in 清单["python"].split(".")[:2])
    缺失 = 清单["missing_total"]
    pk = 清单["package"]

    g1 = 闸门("G1", "环境闸门", [
        ("Python ≥ 3.11（实际 %s）" % 清单["python"], 版本元组 >= (3, 11)),
        ("包版本为 2.2.0（实际 %s）" % pk["version"], pk["version"] == "2.2.0"),
        ("pyproject 与 assistant34.__version__ 一致", pk["version_match"]),
        ("运行时第三方依赖为 0 个", len(pk["dependencies"]) == 0),
        ("点名册 8 件共 %d 个文件不缺件" % 清单["core_files"], 缺失 == 0),
    ])

    g2 = 闸门("G2", "测试闸门", [
        ("discover 找到 75 条用例（实际 %d）" % 测试["ran"], 测试["ran"] == 75),
        ("通过 75 条（实际 %d）" % 测试["ok"], 测试["ok"] == 75),
        ("失败 0 条", 测试["fail"] == 0),
        ("错误 0 条", 测试["error"] == 0),
        ("结论 OK 且退出码 0", 测试["status"] == "OK" and 测试["returncode"] == 0),
        ("6 个测试文件都有用例通过", len(测试["per_module"]) == 6
         and all(v["ok"] > 0 for v in 测试["per_module"].values())),
    ])

    asks = 演示["asks"]
    路由 = [a["route"] for a in asks]
    错误们 = 演示["errors"]
    st = 演示["stats"]
    g3 = 闸门("G3", "接口闸门", [
        ("5 条 POST /ask 全 200", all(a["status"] == 200 for a in asks) and len(asks) == 5),
        ("四条出路齐全：task task feedback clarify chat", 路由 == ["task", "task", "feedback", "clarify", "chat"]),
        ("S001 查库存 1 步", asks[0]["intent"] == "stock_check" and asks[0]["steps"] == 1
         and asks[0]["tools"] == ["查库存"]),
        ("S002 三工具 3 步", asks[1]["intent"] == "cost_and_stock" and asks[1]["steps"] == 3
         and asks[1]["tools"] == ["查价格", "查库存", "算运费"]),
        ("S003 判为差评", asks[2]["sentiment"] == "差评"),
        ("/history?limit=3 total=24 最新三条 S005 S004 S003",
         演示["history_limit3"]["total"] == 24 and 演示["history_limit3"]["ids"] == ["S005", "S004", "S003"]),
        ("/history?route=feedback total=9", 演示["history_feedback_total"] == 9),
        ("/history?q=退款 命中 S003 与 M11",
         演示["history_refund"]["total"] == 2 and 演示["history_refund"]["ids"] == ["S003", "M11"]),
        ("/stats 留言 40 / 回复 10 / 未回复 30 / 退款 8 / 平均 17.4",
         st["messages"] == {"total": 40, "replies": 10, "unreplied": 30,
                            "refund_mentions": 8, "avg_chars": 17.4}),
        ("/stats 历史 24 行，路由 task10 feedback9 chat3 clarify2",
         st["history_total"] == 24 and st["by_route"] == {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}),
        ("服务计数 requests=5 ok=5 errors=0",
         st["service"]["requests"] == 5 and st["service"]["ok"] == 5 and st["service"]["errors"] == 0),
        ("3 条错误探针 405 / 400 / 413，code 对得上",
         [e["status"] for e in 错误们] == [405, 400, 413]
         and [e["code"] for e in 错误们] == ["METHOD_NOT_ALLOWED", "BAD_JSON", "TOO_LONG"]),
    ])

    对账 = 演示["reconcile"]
    g4 = 闸门("G4", "对账闸门", [
        ("对账项共 8 项", len(对账) == 8),
        ("8 项全部一致", all(x["same"] for x in 对账)),
        ("对账总标志 reconcile_all=True", 演示["reconcile_all"] is True),
        ("请求账：12 发出 = 9 个 2xx + 3 个 4xx",
         演示["counts"] == {"sent": 12, "ok2xx": 9, "err4xx": 3}),
    ])

    g5 = 闸门("G5", "产物闸门", [
        ("%s 存在" % f, os.path.isfile(os.path.join(HERE, f))) for f in 产物清单
    ])

    gates = [g1, g2, g3, g4, g5]
    all_pass = all(g["pass"] for g in gates)
    data = {"gates": gates, "passed": sum(1 for g in gates if g["pass"]),
            "total": len(gates), "all_pass": all_pass}

    print("=" * 78)
    print("第 41 课 · 站 4：五道闸门验收（day41_gates.py）")
    print("=" * 78)
    for g in gates:
        print("%s %-8s %s  [%d/%d]" % (
            "[PASS]" if g["pass"] else "[FAIL]", g["id"], g["name"], g["passed"], g["total"]))
        for it in g["items"]:
            print("    %s %s" % ("✓" if it["pass"] else "✗", it["label"]))
    print()
    print("闸门结论：%d / %d 道通过 ｜ %s" % (
        data["passed"], data["total"], "作品线可交付" if all_pass else "有闸门未过，先修再交付"))
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("已写出：%s" % os.path.basename(OUT))
    sys.exit(0 if all_pass else 1)

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 4：五道闸门验收（day41_gates.py）
==============================================================================
[PASS] G1       环境闸门  [5/5]
    ✓ Python ≥ 3.11（实际 3.13.14）
    ✓ 包版本为 2.2.0（实际 2.2.0）
    ✓ pyproject 与 assistant34.__version__ 一致
    ✓ 运行时第三方依赖为 0 个
    ✓ 点名册 8 件共 22 个文件不缺件
[PASS] G2       测试闸门  [6/6]
    ✓ discover 找到 75 条用例（实际 75）
    ✓ 通过 75 条（实际 75）
    ✓ 失败 0 条
    ✓ 错误 0 条
    ✓ 结论 OK 且退出码 0
    ✓ 6 个测试文件都有用例通过
[PASS] G3       接口闸门  [12/12]
    ✓ 5 条 POST /ask 全 200
    ✓ 四条出路齐全：task task feedback clarify chat
    ✓ S001 查库存 1 步
    ✓ S002 三工具 3 步
    ✓ S003 判为差评
    ✓ /history?limit=3 total=24 最新三条 S005 S004 S003
    ✓ /history?route=feedback total=9
    ✓ /history?q=退款 命中 S003 与 M11
    ✓ /stats 留言 40 / 回复 10 / 未回复 30 / 退款 8 / 平均 17.4
    ✓ /stats 历史 24 行，路由 task10 feedback9 chat3 clarify2
    ✓ 服务计数 requests=5 ok=5 errors=0
    ✓ 3 条错误探针 405 / 400 / 413，code 对得上
[PASS] G4       对账闸门  [4/4]
    ✓ 对账项共 8 项
    ✓ 8 项全部一致
    ✓ 对账总标志 reconcile_all=True
    ✓ 请求账：12 发出 = 9 个 2xx + 3 个 4xx
[PASS] G5       产物闸门  [12/12]
    ✓ 清单41.json 存在
    ✓ 测试41.json 存在
    ✓ 演示41.json 存在
    ✓ 演示41.db 存在
    ✓ 报告40.md 存在
    ✓ 对账40.json 存在
    ✓ 手算40.json 存在
    ✓ 数据40.json 存在
    ✓ 留言库39.db 存在
    ✓ 留言库40.db 存在
    ✓ README.md 存在
    ✓ pyproject.toml 存在

闸门结论：5 / 5 道通过 ｜ 作品线可交付
已写出：闸门41.json
```

### 代码拆解

1. **为什么 `闸门()` 吃的是 `[(说明, True/False), ...]`，而不是写一堆 `if ... print("FAIL")`？** 把「检查项」变成数据：每项自带说明和布尔结果，`闸门()` 统一算 `all()`、统一统计 `passed / total`、统一写进 JSON。以后加一条检查只加一行元组，不用改流程代码；作品卡和报告也能直接读这些结构化结果。
2. **为什么「一票否决」？** 作品线是对外交付物：75 条测试过 74 条、12 个请求对 11 个，剩下那 1 条恰恰可能是「差评被当成好评」这种不能交付的错。用 `all()` 而不是「通过率 ≥ 90%」，就是不让「大部分没问题」掩盖「有一条是错的」。
3. **为什么用 `sys.exit(0 if all_pass else 1)`，而不是 `return`？** 退出码是进程之间通用的「成败语言」：总导演用 `subprocess.run` 跑闸门，只看 `returncode`。`return` 只结束函数，进程退出码仍是 0，总导演就会把失败当成功（坑 13）。
4. **闸门的顺序依赖：** G1 只依赖清单，G2 只依赖测试，G3/G4 依赖演示，G5 只查文件。所以只要按 `manifest → tests → smoke → gates` 的顺序跑，闸门永远读得到新鲜证据；反过来先跑闸门会读到上一次的旧 JSON，结论就不可信了。
5. **为什么 G5 产物闸门要逐个列 12 个文件？** 测试和演示都在内存里过了，不代表产物落盘了（比如 JSON 写到了别的目录——坑 12）。产物闸门用 `os.path.isfile` 确认「文件真的在这个目录里」。
6. **39 个检查项怎么来的？** G1 5 条 + G2 6 条 + G3 12 条 + G4 4 条 + G5 12 条 = **39 条**；全部 True 才 `5 / 5 道通过`。

### 数学小课堂 4：计数、占比与「分母是谁」

- 闸门检查项总数 = 5 + 6 + 12 + 4 + 12 = 39；每道闸门的 `passed / total` 分别是 5/5、6/6、12/12、4/4、12/12，都是 100%。
- 为什么不是「39 项里过了 38 项，通过率 97.4% 所以过」？因为闸门按**道**一票否决：G3 里「5 条 /ask 全 200」这一条挂了，另外 11 条全对也没用——接口整体不可交付。
- 百分比的分母要盯紧：`/history?route=feedback` 的 total 是 9（19 行初始历史里 8 条 feedback + 新增 1 条 S003），不是 8；`/stats` 里路由占比的分母是 24（历史总行数），不是 19。
- 小自测：G3 有 12 条检查，挂了 2 条，这道闸门的 `passed` 是多少？整条作品线算通过吗？答案：passed=10、total=12，闸门 FAIL，作品线不通过。

### 英语小课堂 4：闸门与验收的 7 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| gate | 大门、闸门 | 必须过的一道关 |
| veto | 否决权 | 一票否决：一条不过，整道不过 |
| pass / fail | 过 / 败 | 通过 / 失败 |
| check item | check 检查 | 检查项（一条 True/False） |
| evidence | 证据 | 支撑结论的数字或文件 |
| strict | 严格 | 严格模式（失败就退出码 1） |
| deliverable | deliver 交付 | 可交付物 |

### 验证点（1 分钟）

1. 屏幕依次出现 `[PASS] G1` 到 `[PASS] G5`，最后一行 `闸门结论：5 / 5 道通过 ｜ 作品线可交付`。
2. `echo $?` 为 0；打开 `闸门41.json` 能看到 `"all_pass": true` 与每道闸门的 `items`。

### 小练习（1 分钟）

把 `day41_gates.py` 里 G3 的「留言 40」改成「留言 41」，重跑：观察 G3 变 `[FAIL]`、退出码变 1、`闸门41.json` 的 `all_pass` 变 false（改回来，或直接重跑 `day41_showcase.py` 前先恢复）。

---

## 第 5 站：总导演 `day41_showcase.py`——一条命令从零到作品卡（约 12 分钟）

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（4/6）](/images/lessons/py-tech-stack/41-04.webp)

### 这一步解决什么问题

前 4 站 + 手算要一个个敲太麻烦，而且人容易漏步骤。总导演用一条命令按顺序把 5 个脚本跑完，把 5 份 JSON 证据合成两张东西：`作品线41.md`（给人看的作品卡：一句话介绍、30 秒演示路线、五道闸门、证据数字、手算、耗时、点名册、复跑命令）和 `作品线41.json`（给程序看的：各步耗时与退出码、闸门结论）。

### 新增或改动了什么

- 新增 `day41_showcase.py`，写出 `code/作品线41.md`、`code/作品线41.json`

### 完整可运行代码（逐行中文注释）

````python
# -*- coding: utf-8 -*-
"""
day41_showcase.py —— 第 41 课·第 5 站：作品线总导演（一条命令从零到作品卡）

要解决的问题：
    作品线要能「一条命令演示」。本脚本按顺序把前 4 站 + 手算跑一遍，
    每一步看退出码（不信口头），最后把 5 份 JSON 证据合成一张作品卡：
        作品线41.md   ← 给人看的（30 秒演示路线、五道闸门、证据数字）
        作品线41.json ← 给程序看的（各步骤耗时、退出码、闸门结论）

运行：python day41_showcase.py  →  写出 作品线41.md 与 作品线41.json
"""
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "作品线41.md")
OUT = os.path.join(HERE, "作品线41.json")

步骤 = [                                  # 顺序就是依赖顺序：后一步读前一步的 JSON
    ("清单", "day41_manifest.py"),
    ("测试", "day41_tests.py"),
    ("演示", "day41_smoke.py"),
    ("闸门", "day41_gates.py"),
    ("手算", "day41_handcalc.py"),
]

def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def main():
    print("=" * 78)
    print("第 41 课 · 站 5：作品线总导演（day41_showcase.py）")
    print("=" * 78)
    runs = []
    all_ok = True
    for i, (名, 脚本) in enumerate(步骤, 1):
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, 脚本], cwd=HERE, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=600)
        秒 = round(time.perf_counter() - t0, 3)
        ok = (r.returncode == 0)
        runs.append({"step": 名, "script": 脚本, "returncode": r.returncode,
                     "wall_s": 秒, "ok": ok})
        print("[%d/%d] %-18s ... %s  %.3f 秒" % (i, len(步骤), 脚本, "OK" if ok else "FAIL", 秒))
        if not ok:
            all_ok = False
            print("      !! 退出码 %d，后续步骤停止。末尾输出：" % r.returncode)
            for 行 in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-8:]:
                print("      " + 行)
            break

    if all_ok:
        清单 = 读("清单41.json")
        测试 = 读("测试41.json")
        演示 = 读("演示41.json")
        闸门 = 读("闸门41.json")
        手算 = 读("手算41.json")
        pk = 清单["package"]
        st = 演示["stats"]
        现在 = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        门行 = "\n".join(
            "| %s %s | %s | %d / %d |" % (
                g["id"], g["name"], "PASS" if g["pass"] else "FAIL", g["passed"], g["total"])
            for g in 闸门["gates"])
        耗时行 = "\n".join(
            "| %d | %s | `%s` | %.3f 秒 | %s |" % (
                i, r["step"], r["script"], r["wall_s"], "OK" if r["ok"] else "FAIL")
            for i, r in enumerate(runs, 1))
        手算行 = "\n".join("| %d | %s | %s |" % (s["no"], s["title"], s["answer"])
                           for s in 手算["segments"])
        件行 = "\n".join("| %s | %s | %d | %s | `%s` |" % (
            p["no"], p["name"], p["file_count"], format(p["bytes"], ","),
            p["files"][0]["sha12"]) for p in 清单["pieces"])

        md = """# 社区团购小助手 · 作品线卡片（第 41 课）

> 一句话：一句中文进去 → 前台分流三条专线（办事 / 反馈 / 反问闲聊）→ 结果写进 SQLite → 三个 HTTP 窗口对外服务。

- 作品名：%s（import `%s`）
- 版本：%s ｜ 要求 Python %s ｜ 运行时第三方依赖 %d 个
- 运行环境：Python %s ｜ %s
- 作品线规模：%d 件作品、%d 个核心文件、%s 字节（%.1f KB）｜ %d 个测试文件、%d 条用例
- 卡片生成时间：%s

## 30 秒演示路线

1. 跑测试：`python day41_tests.py` → `Ran %d tests in %.3fs` ｜ 结论 %s
2. 起服务：`python day40_api.py --port 8765`（或 `python day41_smoke.py` 自动起停）
3. 递纸条：`POST /ask` `{"text": "番茄还有货吗？", "id": "S001"}` → 200 ｜ task / stock_check / 1 步 / 查库存
4. 翻记录：`GET /history?limit=3` → total=%d ｜ 最新三条 %s
5. 看体检：`GET /stats` → 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字 ｜ 历史 %d

## 五道闸门（%d / %d 通过）

| 闸门 | 结果 | 检查项 |
|---|---|---|
%s

## 证据数字

| 项 | 数值 | 出处 |
|---|---|---|
| 测试用例 | %d 条全过（失败 %d、错误 %d） | `测试41.json` |
| 演示请求 | %d 个 = 2xx %d 个 + 4xx %d 个 | `演示41.json` |
| /ask 五条 | 路由 %s | `演示41.json` |
| /history | limit=3 → total=%d；feedback → %d；q=退款 → %s | `演示41.json` |
| /stats | 留言 %d / 历史 %d / 工具合计 %d / 服务 requests=%d | `演示41.json` |
| 对账 | %d / %d 项一致（reconcile_all=%s） | `演示41.json` |
| 演示库 | %s ｜ %d 字节（%d 页 × 4096） | `演示41.json` |

## 手算 8 段

| # | 项目 | 答案 |
|---|---|---|
%s

## 本次实测耗时

| # | 步骤 | 脚本 | 耗时 | 结果 |
|---|---|---|---|---|
%s

## 作品件点名册

| 编号 | 作品件 | 文件数 | 字节数 | 主文件指纹 |
|---|---|---|---|---|
%s

## 一键复跑

```text
cd code
python day41_showcase.py
```

## 文件清单

| 文件 | 作用 |
|---|---|
| `day41_manifest.py` | 站 1：作品线清单与指纹 → `清单41.json` |
| `day41_tests.py` | 站 2：自动化测试闸门 → `测试41.json` |
| `day41_smoke.py` | 站 3：起服务 + 12 请求 + 8 项对账 → `演示41.json`、`演示41.db` |
| `day41_gates.py` | 站 4：五道闸门验收 → `闸门41.json` |
| `day41_showcase.py` | 站 5：总导演，一条命令生成作品卡 → `作品线41.md`、`作品线41.json` |
| `day41_handcalc.py` | 站 6：8 段手算 → `手算41.json` |
| `day41_errors.py` | 站 7：13 个坑真实复现 → `报错41.json` |
| `day41_check.py` | 站 8：自检（69 条断言） |
| `day41_hw.py` / `_hw41_check.py` | 站 9：今日作业与复核 → `作业结果41.json`、`作业41.db` |
| `day41_report.py` | 站 10：汇总实测报告 → `报告41.md` |
""" % (
            pk["name"], pk["import_name"], pk["version"], pk["requires_python"],
            len(pk["dependencies"]), 清单["python"], 清单["platform"],
            len(清单["pieces"]), 清单["core_files"], format(清单["core_bytes"], ","),
            清单["core_bytes"] / 1024, 清单["test_file_count"], 清单["test_total"], 现在,
            测试["ran"], 测试["elapsed_s"], 测试["status"],
            演示["history_limit3"]["total"], " ".join(演示["history_limit3"]["ids"]),
            st["messages"]["total"], st["messages"]["replies"], st["messages"]["unreplied"],
            st["messages"]["refund_mentions"], st["messages"]["avg_chars"], st["history_total"],
            闸门["passed"], 闸门["total"], 门行,
            测试["ran"], 测试["fail"], 测试["error"],
            演示["counts"]["sent"], 演示["counts"]["ok2xx"], 演示["counts"]["err4xx"],
            " ".join(a["route"] for a in 演示["asks"]),
            演示["history_limit3"]["total"], 演示["history_feedback_total"],
            ",".join(演示["history_refund"]["ids"]),
            st["messages"]["total"], st["history_total"], st["tools_total"],
            st["service"]["requests"],
            sum(1 for x in 演示["reconcile"] if x["same"]), len(演示["reconcile"]),
            演示["reconcile_all"],
            演示["db"], 演示["db_bytes"], 演示["db_bytes"] // 4096,
            手算行, 耗时行, 件行,
        )
        open(MD, "w", encoding="utf-8").write(md)

        data = {"generated_at": 现在, "steps": runs, "all_steps_ok": all_ok,
                "gates_passed": 闸门["passed"], "gates_total": 闸门["total"],
                "all_pass": bool(all_ok and 闸门["all_pass"]),
                "card": "作品线41.md", "card_chars": len(md)}
        json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print()
        print("作品线卡片：%s（%s 字符）" % (os.path.basename(MD), format(len(md), ",")))
        print("闸门结论：%d / %d 道通过 → %s" % (
            闸门["passed"], 闸门["total"], "作品线可交付" if data["all_pass"] else "未通过"))
        print("已写出：%s" % os.path.basename(OUT))
    else:
        json.dump({"steps": runs, "all_steps_ok": False, "all_pass": False},
                  open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("流程中断：有步骤退出码非 0，未生成作品卡")
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
````

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 5：作品线总导演（day41_showcase.py）
==============================================================================
[1/5] day41_manifest.py  ... OK  0.221 秒
[2/5] day41_tests.py     ... OK  3.077 秒
[3/5] day41_smoke.py     ... OK  1.008 秒
[4/5] day41_gates.py     ... OK  0.121 秒
[5/5] day41_handcalc.py  ... OK  0.103 秒

作品线卡片：作品线41.md（3,283 字符）
闸门结论：5 / 5 道通过 → 作品线可交付
已写出：作品线41.json
```

### 代码拆解

1. **为什么 `步骤` 是一张表（列表），不是一串函数调用？** 表是数据：加一步只加一行；循环里能统一计时、统一记退出码、统一打印 `[n/5]`。以后想把「报告」也纳入一条龙，只要在表尾加一行 `("报告", "day41_report.py")`。
2. **为什么用 `subprocess` 跑每一步，而不是 `import` 后直接调 `main()`？** 每一步都是独立进程：前一步的全局变量、`sys.exit`、环境改动都不会漏到下一步；拿到的是真实退出码；任何一步崩了，后面的步骤不会被半截状态污染。
3. **为什么失败就 `break`，还要打印末尾 8 行输出？** 后面步骤读的是前一步的 JSON，前一步没写出来，后面必然连环失败，继续跑只会刷屏。打印末尾 8 行是给人看的「第一现场」：不用回头翻日志就知道哪一步、什么错。
4. **为什么作品卡用一个大 `%` 模板，而不是字符串拼接？** 卡片有 48 个占位符，拼接容易漏；一个大模板一眼能看出整张卡的结构。代价是**占位符的顺序和数量必须数清楚**（`%` 格式化按位置填），少一个就 `TypeError: not enough arguments`——所以模板里每个 `%s / %d / %.1f` 都要和参数列表一一对应。
5. **为什么同时写 `.md` 和 `.json`？** `.md` 给人读（也可以直接贴进邮件、文档）；`.json` 给程序读（自检脚本 `day41_check.py` 要断言 `all_pass is True`、`card_chars == len(md)`）。一份内容两种读者，各取所需。
6. **为什么「卡片生成时间」不进自检断言？** 时间每次运行都变，断言具体时间必然失败。自检断言的是「结构」（五道闸门 5/5、作品名与版本、一键复跑命令），不是会变的数字。

### 数学小课堂 5：时间预算与占比

- 5 步实测耗时：0.221 + 3.077 + 1.008 + 0.121 + 0.103 = **4.53 秒**（测试那一步占了 3.077 ÷ 4.53 ≈ 67.9%）。
- 90 分钟课堂 = 90 × 60 = 5400 秒；机器跑一遍 4.53 秒，占 4.53 ÷ 5400 ≈ **0.08%**。也就是说，你随时可以重跑一遍，成本几乎为零——这正是「可复跑」的意义。
- 人工念一遍 30 秒演示路线：5 条 /ask × 3 秒 + 4 条 GET × 2 秒 + 3 条错误 × 2 秒 = 15 + 8 + 6 = **29 秒**（约 0.5 分钟）。
- 小自测：如果测试从 3.1 秒降到 1.5 秒，机器总耗时约多少？占课堂多少？答案：约 3.0 秒（0.221 + 1.5 + 1.008 + 0.121 + 0.103 = 2.953）；约 0.05%。

### 英语小课堂 5：流水线的 7 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| showcase | show 展示 + case 盒子 | 展示柜、作品展示 |
| pipeline | pipe 管道 + line 线 | 流水线：一步接一步 |
| step | 步子 | 步骤 |
| exit code | exit 出口 | 退出码：0 成功，非 0 失败 |
| director | 导演 | 总调度脚本 |
| card | 卡片 | 作品卡（一页纸说清作品） |
| rerun | re- 再 + run 跑 | 重新跑一遍 |

### 验证点（1 分钟）

1. 屏幕 5 行 `OK`，接着 `作品线卡片：作品线41.md（3,283 字符）` 与 `闸门结论：5 / 5 道通过 → 作品线可交付`。
2. 打开 `code/作品线41.md`：能看到「30 秒演示路线」「五道闸门（5 / 5 通过）」「证据数字」「一键复跑」四段。

### 小练习（1 分钟）

在 `步骤` 表末尾加一行 `("报告", "day41_report.py")`，把打印里的 `[%d/%d]` 自动变成 6 步；重跑，确认 `[6/6] day41_report.py ... OK` 且作品卡仍生成（验证完改回 5 步，或保留亦可——只要 `len(步骤)` 用对，6 步也能跑）。

---

## 第 6 站：手算 `day41_handcalc.py`——8 段算式，汇报时不念稿（约 8 分钟）

### 这一步解决什么问题

汇报作品线时，数字要能自己算出来，不能只会念脚本输出。这一站把 8 个关键数字的「算式 → 结果」写成可复核的推导：测试通过率与单条耗时、演示请求账、路由占比、库页数与历史账、请求体字节账、作品件体积账、指纹账、时间预算账。

### 新增或改动了什么

- 新增 `day41_handcalc.py`，写出 `code/手算41.json`
- 只读 `清单41.json`、`测试41.json`、`演示41.json`，不重新跑测试或服务

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_handcalc.py —— 第 41 课·第 6 站：8 段手算

要解决的问题：
    汇报作品线时，数字要能自己算出来，不能只会念脚本输出。
    本脚本把 8 个关键数字的「算式 → 结果」写死成可复核的推导。

八段：
    1. 测试通过率与单条耗时
    2. 演示请求账（12 = 5 + 4 + 3；9 个 2xx / 3 个 4xx）
    3. 路由占比（24 行历史里四条出路各占多少）
    4. 库页数与历史账（61440 字节 = 15 页 × 4096；19 + 5 = 24）
    5. 请求体字节账（47 字节 / 33 字符；200 字 612 字节；4096 ÷ 3 = 1365）
    6. 作品件体积账（22 个文件合计多少 KB，最大一件占多少）
    7. 指纹账（sha256 前 12 位 = 48 个二进制位，撞车概率多少）
    8. 演示时间预算账（人工念一遍 29 秒；机器跑测试多久；占 90 分钟课堂多少）

运行：python day41_handcalc.py  →  写出 手算41.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "手算41.json")

def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")

    段们 = []

    # 1) 测试通过率与单条耗时
    通过率 = 测试["ok"] / 测试["ran"] * 100
    单条毫秒 = 测试["elapsed_s"] / 测试["ran"] * 1000
    段们.append({"no": 1, "title": "测试通过率与单条耗时",
                 "calc": "%d ÷ %d × 100%% = %.1f%%；%.3f 秒 ÷ %d × 1000 = %.1f 毫秒/条" % (
                     测试["ok"], 测试["ran"], 通过率, 测试["elapsed_s"], 测试["ran"], 单条毫秒),
                 "answer": "通过率 %.1f%% ｜ 平均 %.1f 毫秒/条" % (通过率, 单条毫秒)})

    # 2) 演示请求账
    c = 演示["counts"]
    总 = c["sent"]
    成功率 = c["ok2xx"] / 总 * 100
    错误率 = c["err4xx"] / 总 * 100
    段们.append({"no": 2, "title": "演示请求账",
                 "calc": "5 条 POST /ask + 4 条 GET + 3 条错误探针 = %d；2xx %d ÷ %d = %.1f%%；4xx %d ÷ %d = %.1f%%" % (
                     总, c["ok2xx"], 总, 成功率, c["err4xx"], 总, 错误率),
                 "answer": "%d 个请求：2xx %d 个（%.1f%%）｜ 4xx %d 个（%.1f%%）" % (
                     总, c["ok2xx"], 成功率, c["err4xx"], 错误率)})

    # 3) 路由占比
    路由 = 演示["stats"]["by_route"]
    历史 = 演示["stats"]["history_total"]
    占比 = {k: 路由[k] / 历史 * 100 for k in ("task", "feedback", "chat", "clarify")}
    占比和 = sum(占比.values())
    段们.append({"no": 3, "title": "路由占比",
                 "calc": "task %d/%d=%.1f%%；feedback %d/%d=%.1f%%；chat %d/%d=%.1f%%；clarify %d/%d=%.1f%%；合计 %.1f%%" % (
                     路由["task"], 历史, 占比["task"], 路由["feedback"], 历史, 占比["feedback"],
                     路由["chat"], 历史, 占比["chat"], 路由["clarify"], 历史, 占比["clarify"], 占比和),
                 "answer": "task %.1f%% / feedback %.1f%% / chat %.1f%% / clarify %.1f%%（合计 %.1f%%）" % (
                     占比["task"], 占比["feedback"], 占比["chat"], 占比["clarify"], 占比和)})

    # 4) 库页数与历史账
    页数 = 演示["db_bytes"] / 4096
    初始历史 = 演示["stats"]["history_total"] - len(演示["asks"])
    段们.append({"no": 4, "title": "库页数与历史账",
                 "calc": "%d 字节 ÷ 4096 字节/页 = %.0f 页；初始历史 %d 行 + 新增 %d 行 = %d 行；%.1f 行/页" % (
                     演示["db_bytes"], 页数, 初始历史, len(演示["asks"]),
                     演示["stats"]["history_total"], 演示["stats"]["history_total"] / 页数),
                 "answer": "%d 页 ｜ 历史 %d + %d = %d 行 ｜ %.1f 行/页" % (
                     页数, 初始历史, len(演示["asks"]), 演示["stats"]["history_total"],
                     演示["stats"]["history_total"] / 页数)})

    # 5) 请求体字节账
    样本 = {"text": "番茄还有货吗？", "id": "S001"}
    体 = json.dumps(样本, ensure_ascii=False).encode("utf-8")
    单字 = len("番".encode("utf-8"))                 # 一个中文字在 UTF-8 里占 3 字节
    外壳 = len('{"text": ""}')                        # 只有 text 外壳时的字节数 = 12
    字200 = 200 * 单字 + 外壳
    字201 = 201 * 单字 + 外壳
    上限 = 4096 // 单字
    段们.append({"no": 5, "title": "请求体字节账",
                 "calc": "样本 %d 字节 / %d 字符；200×3+%d=%d 字节；201×3+%d=%d 字节；4096÷3=%d 余 %d" % (
                     len(体), len(json.dumps(样本, ensure_ascii=False)), 外壳, 字200,
                     外壳, 字201, 上限, 4096 % 单字),
                 "answer": "47 字节/33 字符 ｜ 200 字 %d 字节 ｜ 201 字 %d 字节 ｜ 上限 %d 字" % (
                     字200, 字201, 上限)})

    # 6) 作品件体积账
    总 = 清单["core_bytes"]
    最大 = max(清单["pieces"], key=lambda p: p["bytes"])
    最大占比 = 最大["bytes"] / 总 * 100
    测试字节 = sum(t["bytes"] for t in 清单["test_files"])
    段们.append({"no": 6, "title": "作品件体积账",
                 "calc": "点名册 %d 个文件合计 %d 字节 ÷ 1024 = %.1f KB；最大件「%s」%d 字节 ÷ %d = %.1f%%；测试 6 文件 %d 字节" % (
                     清单["core_files"], 总, 总 / 1024, 最大["name"], 最大["bytes"], 总, 最大占比, 测试字节),
                 "answer": "合计 %.1f KB ｜ 最大件占 %.1f%% ｜ 测试代码 %.1f KB" % (
                     总 / 1024, 最大占比, 测试字节 / 1024)})

    # 7) 指纹账
    位 = 12 * 4
    空间 = 2 ** 位
    段们.append({"no": 7, "title": "指纹账",
                 "calc": "12 位十六进制 = 12 × 4 = %d 个二进制位；空间 2^%d = %s ≈ %.2f 万亿；两文件撞指纹概率 ≈ 1 ÷ %s" % (
                     位, 位, format(空间, ","), 空间 / 1e12, format(空间, ",")),
                 "answer": "%d 位 ｜ 约 %.2f 万亿种 ｜ 撞车概率约 %.1e" % (位, 空间 / 1e12, 1 / 空间)})

    # 8) 演示时间预算账
    人工秒 = 5 * 3 + 4 * 2 + 3 * 2
    机器秒 = 测试["wall_s"] + 1.5
    课堂秒 = 90 * 60
    段们.append({"no": 8, "title": "演示时间预算账",
                 "calc": "人工念：5×3 + 4×2 + 3×2 = %d 秒；机器跑：测试 %.3f 秒 + 起停服务约 1.5 秒 ≈ %.1f 秒；占 90 分钟课堂 %.2f%%" % (
                     人工秒, 测试["wall_s"], 机器秒, 机器秒 / 课堂秒 * 100),
                 "answer": "人工 %d 秒（约 %.1f 分钟）｜ 机器约 %.1f 秒 ｜ 占课堂 %.2f%%" % (
                     人工秒, 人工秒 / 60, 机器秒, 机器秒 / 课堂秒 * 100)})

    json.dump({"segments": 段们}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 78)
    print("第 41 课 · 站 6：8 段手算（day41_handcalc.py）")
    print("=" * 78)
    for s in 段们:
        print("【%d】%s" % (s["no"], s["title"]))
        print("    算式：%s" % s["calc"])
        print("    答案：%s" % s["answer"])
    print()
    print("已写出：%s" % os.path.basename(OUT))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 6：8 段手算（day41_handcalc.py）
==============================================================================
【1】测试通过率与单条耗时
    算式：75 ÷ 75 × 100% = 100.0%；2.722 秒 ÷ 75 × 1000 = 36.3 毫秒/条
    答案：通过率 100.0% ｜ 平均 36.3 毫秒/条
【2】演示请求账
    算式：5 条 POST /ask + 4 条 GET + 3 条错误探针 = 12；2xx 9 ÷ 12 = 75.0%；4xx 3 ÷ 12 = 25.0%
    答案：12 个请求：2xx 9 个（75.0%）｜ 4xx 3 个（25.0%）
【3】路由占比
    算式：task 10/24=41.7%；feedback 9/24=37.5%；chat 3/24=12.5%；clarify 2/24=8.3%；合计 100.0%
    答案：task 41.7% / feedback 37.5% / chat 12.5% / clarify 8.3%（合计 100.0%）
【4】库页数与历史账
    算式：61440 字节 ÷ 4096 字节/页 = 15 页；初始历史 19 行 + 新增 5 行 = 24 行；1.6 行/页
    答案：15 页 ｜ 历史 19 + 5 = 24 行 ｜ 1.6 行/页
【5】请求体字节账
    算式：样本 47 字节 / 33 字符；200×3+12=612 字节；201×3+12=615 字节；4096÷3=1365 余 1
    答案：47 字节/33 字符 ｜ 200 字 612 字节 ｜ 201 字 615 字节 ｜ 上限 1365 字
【6】作品件体积账
    算式：点名册 22 个文件合计 245068 字节 ÷ 1024 = 239.3 KB；最大件「HTTP API 三窗口」85683 字节 ÷ 245068 = 35.0%；测试 6 文件 49250 字节
    答案：合计 239.3 KB ｜ 最大件占 35.0% ｜ 测试代码 48.1 KB
【7】指纹账
    算式：12 位十六进制 = 12 × 4 = 48 个二进制位；空间 2^48 = 281,474,976,710,656 ≈ 281.47 万亿；两文件撞指纹概率 ≈ 1 ÷ 281,474,976,710,656
    答案：48 位 ｜ 约 281.47 万亿种 ｜ 撞车概率约 3.6e-15
【8】演示时间预算账
    算式：人工念：5×3 + 4×2 + 3×2 = 29 秒；机器跑：测试 2.968 秒 + 起停服务约 1.5 秒 ≈ 4.5 秒；占 90 分钟课堂 0.08%
    答案：人工 29 秒（约 0.5 分钟）｜ 机器约 4.5 秒 ｜ 占课堂 0.08%

已写出：手算41.json
```

### 代码拆解

1. **为什么手算脚本不重新跑测试、不重新起服务？** 手算的任务是「复核已有的证据」，不是制造新证据。读 JSON 里的 `ran / ok / elapsed_s / counts / db_bytes` 再推导，结果才和闸门看到的是同一份数据；重跑一遍会得到另一组耗时，反而对不上账。
2. **为什么每段都同时输出「算式」和「答案」？** 只给答案（100.0%）别人无法复核；把 `75 ÷ 75 × 100%` 写出来，任何人拿计算器都能验。这也方便自己检查「分母是谁」。
3. **`round()` 与 `%.1f` 的差别：** `round(41.666…, 1)` 得 41.7；`"%.1f" % 41.666…` 也得 41.7，但后者是字符串格式化、不改变数值。手算段里用 `%.1f` 输出展示，保留一位小数是**四舍五入**（Python 的 `round` 是「银行家舍入」，遇到 .5 时取偶数，例如 `round(2.5) == 2`——所以金额计算要用 `decimal`，本课只是展示百分比，`%.1f` 足够）。
4. **为什么路由占比四项相加是 100.0%？** 10/24 = 41.666…→41.7；9/24 = 37.5；3/24 = 12.5；2/24 = 8.333…→8.3。四舍五入后相加 = 41.7 + 37.5 + 12.5 + 8.3 = 100.0。如果遇到 33.3 + 33.3 + 33.3 = 99.9 的情况，是舍入误差，不是算错，报告里要注明「合计因四舍五入可能不等于 100%」。
5. **耗时类数字会浮动：** 测试耗时每次差零点几秒，所以「单条毫秒数」每次也会差零点几毫秒；`作品线41.md` 里那一行来自总导演那一次运行，本段输出来自另一一次真实运行，两者结论（100.0%、约 36 毫秒/条）一致。**手算脚本断言的是算法，不是某一次的秒数。**

### 数学小课堂 6：百分比、KB、页与 2 的幂

- **百分比三句话**：谁 ÷ 谁 × 100%；分母写清楚；四舍五入到一位小数要注明。
  - 通过率 75 ÷ 75 × 100% = 100.0%
  - 2xx 占比 9 ÷ 12 × 100% = 75.0%；4xx 占比 3 ÷ 12 × 100% = 25.0%
  - 路由占比 10/24、9/24、3/24、2/24 = 41.7% / 37.5% / 12.5% / 8.3%
- **KB 与字节**：1 KB = 1024 字节（2¹⁰）。245,068 ÷ 1024 = 239.3 KB；测试 6 个文件 49,250 ÷ 1024 = 48.1 KB。
- **SQLite 的页**：默认每页 4096 字节（4 KB）。61,440 ÷ 4096 = **15 页**；24 行历史 ÷ 15 页 = 1.6 行/页（只是平均数，页里还存着索引和空闲空间）。
- **2 的幂速记**：2¹⁰=1024，2²⁰≈100 万，2³⁰≈10.7 亿，2⁴⁰≈1.1 万亿，2⁴⁸≈281.5 万亿。
- 小自测：512 字节是几 KB？2³² 约多少亿？答案：0.5 KB；约 42.95 亿。

### 英语小课堂 6：数字表达的 8 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| percent | per 每 + cent 百 | 百分比 |
| average | 平均 | 平均数 |
| ratio | 比率 | 比值（如 9/12） |
| round | 圆、取整 | 四舍五入 |
| page | 页 | SQLite 的存储页（4096 字节） |
| space | 空间 | 指纹的全部可能取值数 |
| collision | col- 一起 + lide 撞 | 碰撞：两个不同输入得到同一指纹 |
| estimate | 估计 | 估算值（如 281.47 万亿） |

### 验证点（30 秒）

1. 屏幕 8 段都有「算式」和「答案」两行；第 1 段 100.0%，第 2 段 75.0% / 25.0%，第 4 段 15 页，第 5 段 612 / 615 / 1365。
2. 打开 `code/手算41.json`，`segments` 数组长度是 8。

### 小练习（1 分钟）

心算：如果 `/stats` 的历史从 24 行涨到 40 行、路由 task 从 10 涨到 16，task 占比是多少？（16 ÷ 40 = 40.0%，比原来的 41.7% 低了 1.7 个百分点。）

---

## 第 7 站：13 个坑 `day41_errors.py`——演示现场别翻车（约 12 分钟）

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（5/6）](/images/lessons/py-tech-stack/41-05.webp)

### 这一步解决什么问题

复盘课最容易变成念 PPT。这一站把跑作品线时真会撞上的 13 个坑逐个现场复现：7 个会抛异常（看类型和原文就能定位），6 个是**静默错**（不抛异常、退出码 0、屏幕全绿，但结论是错的）。每个坑都抓下真实异常类型与原文，再给一句改法。

### 新增或改动了什么

- 新增 `day41_errors.py`，写出 `code/报错41.json`
- 所有临时文件放 `tempfile.mkdtemp()` 建的临时目录，`finally` 里 `shutil.rmtree` 清理，不污染 `code/`

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_errors.py —— 第 41 课·第 7 站：演示现场最容易翻车的 13 个坑（全部真实复现）

为什么单独写一个报错脚本：
    复盘课最容易变成「念 PPT」。这 13 个坑都是跑作品线时真会撞上的，
    每个坑都现场跑一遍，把真实的异常类型和原文抓下来，再给一句改法。

坑单：
    01 不在 code 目录下运行 → ModuleNotFoundError: No module named 'day40_api'
    02 python -m unittest assistant34.tests → Ran 0 tests（一条没跑，最像「全绿」的假象）
    03 python -m unittest tests.test_config → No module named 'tests'
    04 同一个端口起第二个服务 → OSError [WinError 10048]
    05 服务没启动就发请求 → URLError [WinError 10061]
    06 用 gbk 打开 utf-8 文件 → UnicodeDecodeError
    07 父进程用 gbk 解码子进程的 utf-8 输出 → UnicodeDecodeError
    08 json.dumps 里塞 datetime → TypeError: Object of type datetime is not JSON serializable
    09 版本号用字符串比大小 → "2.10.0" < "2.2.0" 竟然是 True（静默错）
    10 演示库不重置就重跑 → 同 id 不增行，换新 id 每次 +1 行（静默漂移）
    11 用文本模式读文件算 sha256 → \r\n 被改成 \n，指纹变了（静默错）
    12 相对路径 + chdir → 文件写到别的目录，原目录「找不到」（静默错）
    13 不看子进程 returncode → 失败被当成成功（静默错）

运行：python day41_errors.py  →  写出 报错41.json
"""
import datetime
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "报错41.json")
TMP = tempfile.mkdtemp(prefix="day41_err_")        # 所有临时文件放这里，结束统一删
结果 = []

def 记(no, title, kind, got, fix):
    结果.append({"no": no, "title": title, "kind": kind, "got": got, "fix": fix})

def main():
    try:
        # 01 不在 code 目录下运行
        r = subprocess.run([sys.executable, "-c", "import day40_api"], cwd=TMP,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        末行 = [l for l in (r.stderr or "").splitlines() if l.strip()][-1]
        记(1, "不在 code 目录下运行脚本", "ModuleNotFoundError",
           "退出码 %d ｜ %s" % (r.returncode, 末行.strip()),
           "先 cd 到 code/ 再跑；脚本里用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径")

        # 02 把包名当测试套件
        r = subprocess.run([sys.executable, "-m", "unittest", "assistant34.tests"], cwd=HERE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        尾 = " ｜ ".join([l.strip() for l in (r.stderr or r.stdout or "").splitlines() if l.strip()][-3:])
        记(2, "python -m unittest assistant34.tests", "Ran 0 tests（假绿）",
           "退出码 %d ｜ %s" % (r.returncode, 尾),
           "用 discover 并指定起点与顶层：-s assistant34/tests -t .；并且断言 Ran 的条数 == 75")

        # 03 测试模块路径写错
        r = subprocess.run([sys.executable, "-m", "unittest", "tests.test_config"], cwd=HERE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        行们 = [l.strip() for l in (r.stderr or "").splitlines() if l.strip()]
        关键 = next((l for l in 行们 if "ModuleNotFoundError" in l), 行们[-1])
        记(3, "python -m unittest tests.test_config", "ModuleNotFoundError",
           "退出码 %d ｜ %s" % (r.returncode, 关键),
           "测试在包里面：模块名是 assistant34.tests.test_config；最稳还是 discover")

        # 04 同一个端口起第二个服务
        h1 = API.make_server("127.0.0.1", 0)
        port = h1.server_address[1]
        try:
            h2 = API.make_server("127.0.0.1", port)
            h2.server_close()
            msg, kind = "居然绑上了？", "无异常"
        except OSError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        finally:
            h1.server_close()
        记(4, "同一个端口起第二个服务", kind, msg,
           "port=0 让系统挑空闲端口（测试用）；手工起服务换 --port 8766；或先关掉旧服务")

        # 05 服务没启动就发请求
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        空端口 = s.getsockname()[1]
        s.close()                                        # 拿到一个刚空出来的端口，此时没人监听
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/stats" % 空端口, timeout=3)
            msg, kind = "居然通了？", "无异常"
        except urllib.error.URLError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(5, "服务没启动就发请求", kind, msg,
           "先看到服务端打印「已启动」再发请求；测试里用 make_server(port=0) 起在后台线程再取 server_address[1]")

        # 06 用 gbk 打开 utf-8 文件
        p = os.path.join(TMP, "utf8样本.txt")
        open(p, "w", encoding="utf-8").write("下一站 → 作品线")
        try:
            open(p, encoding="gbk").read()
            msg, kind = "居然读出来了？", "无异常"
        except UnicodeDecodeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(6, "用 gbk 打开 utf-8 文件", kind, msg,
           "读写文本一律显式 encoding='utf-8'；读 JSON 用 json.load(open(path, encoding='utf-8'))")

        # 07 父进程用 gbk 解码子进程的 utf-8 输出
        r = subprocess.run([sys.executable, "-c", "print('下一站 → 作品线')"], capture_output=True)
        try:
            r.stdout.decode("gbk")
            msg, kind = "居然解出来了？", "无异常"
        except UnicodeDecodeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(7, "父进程用 gbk 解码子进程输出", kind, msg,
           "subprocess.run(..., text=True, encoding='utf-8', errors='replace')，别依赖系统默认编码")

        # 08 json.dumps 里塞 datetime
        try:
            json.dumps({"generated_at": datetime.datetime.now()}, ensure_ascii=False)
            msg, kind = "居然序列化了？", "无异常"
        except TypeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(8, "json.dumps 里放 datetime 对象", kind, msg,
           "先转成字符串：datetime.now().strftime('%Y-%m-%d %H:%M:%S') 再放进字典")

        # 09 版本号用字符串比大小（静默错）
        字符串比 = "2.10.0" < "2.2.0"                    # 逐字符比：'1' < '2' → True
        元组比 = tuple(map(int, "2.10.0".split("."))) < tuple(map(int, "2.2.0".split(".")))
        记(9, "版本号用字符串比大小", "静默错（不报错但结论反了）",
           "字符串 '2.10.0' < '2.2.0' → %s（错）；转成整数元组 (2,10,0) < (2,2,0) → %s（对）" % (字符串比, 元组比),
           "版本号比较先 split('.') 再转 int 元组；或者用 packaging.version（第三方）")

        # 10 演示库不重置就重跑（静默漂移）
        db10 = day40_build.准备库(os.path.join(TMP, "漂移41.db"))
        svc = 助手服务(db10)
        svc.ask("番茄还有货吗？", "S001")
        n1 = svc.history(limit=1)[1]["total"]           # 19 + 1 = 20
        svc.ask("番茄还有货吗？", "S001")                # 同 id 重发：UPSERT 只更新
        n2 = svc.history(limit=1)[1]["total"]           # 仍 20
        svc.ask("送到小区要运费吗？", "S006")            # 换新 id：+1
        n3 = svc.history(limit=1)[1]["total"]           # 21
        记(10, "演示库不重置就重跑", "静默错（行数悄悄变）",
           "首次 19→%d；同 id S001 重发 → %d（不增）；换新 id S006 → %d（+1）" % (n1, n2, n3),
           "每次演示前调用 day40_build.准备库(db) 从 留言库39.db 重新复制；或每次用新文件名/新端口")

        # 11 文本模式读文件算 sha256（静默错）
        p = os.path.join(TMP, "换行样本.txt")
        open(p, "wb").write("a\r\nb\r\n".encode("utf-8"))     # 故意写 Windows 换行 \r\n
        二进制 = hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
        文本模式 = hashlib.sha256(open(p, "r", encoding="utf-8").read().encode("utf-8")).hexdigest()[:12]
        记(11, "用文本模式读文件算 sha256", "静默错（指纹变了）",
           "rb 读 → %s；文本模式读再编码 → %s（%s）" % (二进制, 文本模式, "不同" if 二进制 != 文本模式 else "相同"),
           "算指纹/校验和一律 open(path, 'rb') 分块读，不做换行转换")

        # 12 相对路径 + chdir（静默错）
        旧cwd = os.getcwd()
        os.chdir(TMP)
        try:
            open("清单41.json", "w", encoding="utf-8").write("{}")
            写到哪 = os.path.abspath("清单41.json")
        finally:
            os.chdir(旧cwd)
        记(12, "相对路径写文件 + chdir", "静默错（文件写到别处）",
           "写到了 %s ｜ code/ 下那份 清单41.json 没被改动" % 写到哪.replace(TMP, "<临时目录>"),
           "路径统一用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径，不依赖当前目录")

        # 13 不看子进程 returncode（静默错）
        r1 = subprocess.run([sys.executable, "-c", "import sys; sys.exit(1)"], capture_output=True)
        try:
            subprocess.run([sys.executable, "-c", "import sys; sys.exit(1)"],
                           capture_output=True, check=True)
            msg2, kind2 = "没抛？", "无异常"
        except subprocess.CalledProcessError as e:
            msg2, kind2 = "%s: 退出码 %d" % (type(e).__name__, e.returncode), type(e).__name__
        记(13, "不看子进程 returncode", "静默错（失败被当成功）",
           "check=False 时 returncode=%d 不抛异常；check=True 时 → %s" % (r1.returncode, msg2),
           "总导演脚本用 returncode == 0 判成败；要更严就 check=True 接住 CalledProcessError")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

    json.dump({"count": len(结果), "errors": 结果}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("=" * 78)
    print("第 41 课 · 站 7：演示现场 13 个坑（day41_errors.py）")
    print("=" * 78)
    for e in 结果:
        print("坑 %02d ｜ %s" % (e["no"], e["title"]))
        print("      类型：%s" % e["kind"])
        print("      现场：%s" % e["got"])
        print("      改法：%s" % e["fix"])
    print()
    print("共 %d 个坑 ｜ 已写出：%s" % (len(结果), os.path.basename(OUT)))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 7：演示现场 13 个坑（day41_errors.py）
==============================================================================
坑 01 ｜ 不在 code 目录下运行脚本
      类型：ModuleNotFoundError
      现场：退出码 1 ｜ ModuleNotFoundError: No module named 'day40_api'
      改法：先 cd 到 code/ 再跑；脚本里用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径
坑 02 ｜ python -m unittest assistant34.tests
      类型：Ran 0 tests（假绿）
      现场：退出码 5 ｜ ---------------------------------------------------------------------- ｜ Ran 0 tests in 0.000s ｜ NO TESTS RAN
      改法：用 discover 并指定起点与顶层：-s assistant34/tests -t .；并且断言 Ran 的条数 == 75
坑 03 ｜ python -m unittest tests.test_config
      类型：ModuleNotFoundError
      现场：退出码 1 ｜ ModuleNotFoundError: No module named 'tests'
      改法：测试在包里面：模块名是 assistant34.tests.test_config；最稳还是 discover
坑 04 ｜ 同一个端口起第二个服务
      类型：OSError
      现场：OSError: [WinError 10048] 通常每个套接字地址(协议/网络地址/端口)只允许使用一次。
      改法：port=0 让系统挑空闲端口（测试用）；手工起服务换 --port 8766；或先关掉旧服务
坑 05 ｜ 服务没启动就发请求
      类型：URLError
      现场：URLError: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
      改法：先看到服务端打印「已启动」再发请求；测试里用 make_server(port=0) 起在后台线程再取 server_address[1]
坑 06 ｜ 用 gbk 打开 utf-8 文件
      类型：UnicodeDecodeError
      现场：UnicodeDecodeError: 'gbk' codec can't decode byte 0x99 in position 8: illegal multibyte sequence
      改法：读写文本一律显式 encoding='utf-8'；读 JSON 用 json.load(open(path, encoding='utf-8'))
坑 07 ｜ 父进程用 gbk 解码子进程输出
      类型：UnicodeDecodeError
      现场：UnicodeDecodeError: 'gbk' codec can't decode byte 0x99 in position 8: illegal multibyte sequence
      改法：subprocess.run(..., text=True, encoding='utf-8', errors='replace')，别依赖系统默认编码
坑 08 ｜ json.dumps 里放 datetime 对象
      类型：TypeError
      现场：TypeError: Object of type datetime is not JSON serializable
      改法：先转成字符串：datetime.now().strftime('%Y-%m-%d %H:%M:%S') 再放进字典
坑 09 ｜ 版本号用字符串比大小
      类型：静默错（不报错但结论反了）
      现场：字符串 '2.10.0' < '2.2.0' → True（错）；转成整数元组 (2,10,0) < (2,2,0) → False（对）
      改法：版本号比较先 split('.') 再转 int 元组；或者用 packaging.version（第三方）
坑 10 ｜ 演示库不重置就重跑
      类型：静默错（行数悄悄变）
      现场：首次 19→20；同 id S001 重发 → 20（不增）；换新 id S006 → 21（+1）
      改法：每次演示前调用 day40_build.准备库(db) 从 留言库39.db 重新复制；或每次用新文件名/新端口
坑 11 ｜ 用文本模式读文件算 sha256
      类型：静默错（指纹变了）
      现场：rb 读 → 58055bdcc737；文本模式读再编码 → 911169ddaaf1（不同）
      改法：算指纹/校验和一律 open(path, 'rb') 分块读，不做换行转换
坑 12 ｜ 相对路径写文件 + chdir
      类型：静默错（文件写到别处）
      现场：写到了 <临时目录>\清单41.json ｜ code/ 下那份 清单41.json 没被改动
      改法：路径统一用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径，不依赖当前目录
坑 13 ｜ 不看子进程 returncode
      类型：静默错（失败被当成功）
      现场：check=False 时 returncode=1 不抛异常；check=True 时 → CalledProcessError: 退出码 1
      改法：总导演脚本用 returncode == 0 判成败；要更严就 check=True 接住 CalledProcessError

共 13 个坑 ｜ 已写出：报错41.json
```

### 代码拆解

1. **13 个坑怎么分成两类？**

| 类别 | 坑号 | 特征 | 怎么抓 |
|---|---|---|---|
| 会抛异常（7 个） | 01 02 03 04 05 06 07 08 13 | 有异常类型 + 原文 + 堆栈 | 看最后一行异常名，按表查改法 |
| 静默错（6 个） | 02（假绿）09 10 11 12 13 | 不报错或只给「看起来正常」的结果 | 断言条数 / 对账 / 指纹 / 退出码四把尺子 |

> 说明：坑 02（Ran 0 tests）和坑 13（不看 returncode）介于两类之间——进程本身正常退出，但「结论」是错的；坑 09/10/11/12 是彻底不报错的静默错。

2. **为什么坑 02 在 Python 3.13 退出码是 5？** 新版 unittest 发现「一条测试都没跑」时会返回退出码 5（老版本返回 0）。不管退出码是 5 还是 0，只要总导演只看「屏幕上有没有 FAILED」就会中招；正确做法是断言 `Ran` 的条数 == 75。
3. **坑 04 的 `[WinError 10048]` 与坑 05 的 `[WinError 10061]` 怎么区分？** 10048 是「地址/端口已被占用」——你想绑的端口别人已经在用（同一个端口起第二个服务）；10061 是「目标计算机积极拒绝」——你去连一个没人监听的端口（服务没启动）。一个错在「绑」，一个错在「连」。
4. **坑 05 怎么拿到一个「肯定没人监听」的端口？** 先 `socket.bind(("127.0.0.1", 0))` 让系统给一个空闲端口，记下端口号后立刻 `close()`，此时这个端口刚空出来、没人监听，再去连它必然 10061。
5. **坑 06 与坑 07 都是 `UnicodeDecodeError`，为什么都提「0x99」？** 示例文本里有 `→`（UTF-8 编码 `E2 86 92`），用 GBK 解码时前两字节凑成一个字，剩下的 `0x92`/`0x99` 落单，GBK 找不到对应字符就报错。改法只有一个：读写文本显式 `encoding="utf-8"`，子进程输出也显式指定 `encoding="utf-8", errors="replace"`。
6. **坑 11 为什么文本模式会改指纹？** Python 的文本模式默认开启「通用换行」（`newline=None`）：读的时候把 `\r\n` 统一翻译成 `\n`。示例文件是 `a\r\nb\r\n`（8 字节），文本模式读出来再编码成 UTF-8 只有 `a\nb\n`（4 字节），sha256 自然不同。所以校验和、指纹、二进制协议一律用 `rb`。
7. **坑 12 为什么要 `os.chdir(TMP)` 再 `finally` 改回来？** 模拟「脚本里用了相对路径、又被别处改了工作目录」：`open("清单41.json", "w")` 写到了临时目录，`code/` 下那份纹丝不动，程序还不报错。改法：所有路径用 `HERE = os.path.dirname(os.path.abspath(__file__))` 拼绝对路径。
8. **坑 09 为什么 `"2.10.0" < "2.2.0"` 是 True？** 字符串按字符逐个比：先比 `'2' == '2'`，再比 `'1'` 和 `'2'`，`'1'` 的字符码更小，所以判「小」。版本号要先 `split(".")` 再转 `int` 元组，`(2, 10, 0) < (2, 2, 0)` 才是 False。

### 数学小课堂 7：字典序与版本号

- 字符串比较是**字典序**（lexicographic）：从左到右找第一个不同的字符，比字符编码大小；前缀相同则短的更小（`"2.2" < "2.2.0"` 为 True）。
- 版本号是「三段整数」，不是「一个十进制小数」：`2.10.0` 是主版本 2、次版本 10、修订 0，比 2.2.0 新。所以必须先拆成整数元组再比。
- 同一天里 `2.2.0` 与 `2.10.0` 的差距是「次版本号 10 - 2 = 8」，不是「小数 2.10 - 2.2 = -0.1」。
- 小自测：`"1.9.0" < "1.10.0"` 字符串比较是 True 还是 False？元组比较呢？答案：字符串 `'9' > '1'`，所以 `"1.9.0" < "1.10.0"` 是 False（错）；元组 `(1,9,0) < (1,10,0)` 是 True（对）。

### 英语小课堂 7：报错里的 8 个词

| 词 | 拆解 | 大白话 |
|---|---|---|
| silent | 安静 | 静默错：不声不响地错 |
| drift | 漂流 | 漂移：数字悄悄变了 |
| decode | de- 去掉 + code 编码 | 解码：字节 → 文字 |
| encode | en- 使 + code | 编码：文字 → 字节 |
| returncode | return 返回 + code | 返回码 / 退出码 |
| false green | 假绿 | 假绿：看起来全过，实际没测 |
| illegal | il- 不 + legal 合法 | 非法的（illegal multibyte sequence 非法多字节序列） |
| active refusal | 积极拒绝 | 对方机器明确回「这个端口没人监听」 |

### 验证点（1 分钟）

1. 屏幕 13 个坑全部打印，每个坑都有「类型 / 现场 / 改法」三行；`共 13 个坑`。
2. 能找到坑 09 的 `True（错）` 与 `False（对）`、坑 11 的 `不同`、坑 10 的 `19→20 … 20 … 21`。

### 小练习（1 分钟）

把坑 02 的命令改成 `python -m unittest discover -s assistant34/tests -t .`（去掉 `-v`），再跑一次看 `Ran 75 tests ... OK`——说明「跑对命令」和「解析对输出」是两件事。

---

## 第 8 站：自检 `day41_check.py`——69 条断言把结论钉死（约 6 分钟）

### 这一步解决什么问题

前 7 站写了 7 份 JSON 证据。这一站用 69 条断言把它们逐项钉死：清单、测试、演示、对账、闸门、手算、作品卡、坑，八组全过才叫「本课结论成立」。以后改了任何脚本，重跑这一条命令就知道有没有把结论改坏。

### 新增或改动了什么

- 新增 `day41_check.py`，只读各 JSON 与 `作品线41.md`，不写文件

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_check.py —— 第 41 课·第 8 站：自检（把本课所有结论变成一条条断言）

分组：
    A 清单（10）   B 测试（8）    C 演示（16）
    D 对账（5）    E 闸门（9）    F 手算（8）
    G 作品卡（7）  H 坑（6）
运行：python day41_check.py  →  看到「自检结果：N / N 项通过」
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = 0
FAIL = []

def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def check(cond, label):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s" % label)

def main():
    print("=" * 74)
    print("第 41 课自检：阶段复盘与作品线")
    print("=" * 74)

    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")
    闸门 = 读("闸门41.json")
    手算 = 读("手算41.json")
    报错 = 读("报错41.json")
    作品 = 读("作品线41.json")

    print("\nA. 清单")
    check(os.path.isfile(os.path.join(HERE, "清单41.json")), "清单41.json 已生成")
    check(清单["python"].split(".")[0] == "3", "Python 主版本为 3")
    check(清单["package"]["name"] == "shop-assistant", "发行名 shop-assistant")
    check(清单["package"]["version"] == "2.2.0", "包版本 2.2.0")
    check(清单["package"]["version_match"] is True, "pyproject 与 assistant34.__version__ 一致")
    check(清单["package"]["dependencies"] == [], "运行时第三方依赖 0 个")
    check(清单["test_total"] == 75, "测试用例合计 75 条")
    check(清单["test_file_count"] == 6, "测试文件 6 个")
    check(清单["missing_total"] == 0, "点名册 0 个缺件")
    check(清单["core_files"] == 22 and 清单["core_bytes"] > 0, "去重核心文件 22 个且体积 > 0")

    print("\nB. 测试")
    check(测试["ran"] == 75, "Ran 75 tests")
    check(测试["ok"] == 75, "逐条解析通过 75 条")
    check(测试["fail"] == 0 and 测试["error"] == 0, "失败 0、错误 0")
    check(测试["status"] == "OK", "结论 OK")
    check(测试["returncode"] == 0, "子进程退出码 0")
    check(测试["all_pass"] is True, "all_pass=True")
    check(len(测试["per_module"]) == 6, "解析到 6 个测试模块")
    check(sum(v["ok"] for v in 测试["per_module"].values()) == 75, "6 个模块通过数合计 75")

    print("\nC. 演示")
    asks = 演示["asks"]
    st = 演示["stats"]
    check(len(asks) == 5, "5 条 POST /ask")
    check(all(a["status"] == 200 for a in asks), "5 条全部 200")
    check([a["route"] for a in asks] == ["task", "task", "feedback", "clarify", "chat"], "四条出路齐全")
    check(asks[0]["intent"] == "stock_check" and asks[0]["steps"] == 1
          and asks[0]["tools"] == ["查库存"], "S001 查库存 1 步")
    check(asks[1]["steps"] == 3 and asks[1]["tools"] == ["查价格", "查库存", "算运费"], "S002 三工具 3 步")
    check(asks[2]["sentiment"] == "差评", "S003 判为差评")
    check(asks[3]["route"] == "clarify" and asks[4]["route"] == "chat", "S004 反问 / S005 闲聊")
    check(演示["history_limit3"]["total"] == 24
          and 演示["history_limit3"]["ids"] == ["S005", "S004", "S003"], "/history?limit=3 最新三条")
    check(演示["history_feedback_total"] == 9, "/history?route=feedback total=9")
    check(演示["history_refund"]["total"] == 2
          and 演示["history_refund"]["ids"] == ["S003", "M11"], "/history?q=退款 命中 S003 与 M11")
    check(st["messages"] == {"total": 40, "replies": 10, "unreplied": 30,
                             "refund_mentions": 8, "avg_chars": 17.4}, "/stats 留言 40/10/30/8/17.4")
    check(st["history_total"] == 24, "/stats 历史 24")
    check(st["by_route"] == {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}, "/stats 路由 10/9/3/2")
    check(st["tools_total"] == 23, "/stats 工具合计 23")
    check(st["service"]["requests"] == 5 and st["service"]["ok"] == 5
          and st["service"]["errors"] == 0, "服务计数 requests=5 ok=5 errors=0")
    check([e["status"] for e in 演示["errors"]] == [405, 400, 413]
          and [e["code"] for e in 演示["errors"]] == ["METHOD_NOT_ALLOWED", "BAD_JSON", "TOO_LONG"],
          "3 条错误探针 405/400/413 且 code 正确")
    check(演示["db_bytes"] == 61440, "演示库 61440 字节（15 页）")

    print("\nD. 对账")
    check(演示["reconcile_all"] is True, "reconcile_all=True")
    check(len(演示["reconcile"]) == 8, "对账 8 项")
    check(all(x["same"] for x in 演示["reconcile"]), "8 项全部一致")
    check([x for x in 演示["reconcile"] if x["item"] == "平均字数"][0]["http"] == 17.4, "平均字数 17.4 一致")
    check(演示["counts"] == {"sent": 12, "ok2xx": 9, "err4xx": 3}, "请求账 12 = 9 + 3")

    print("\nE. 闸门")
    check(len(闸门["gates"]) == 5, "5 道闸门")
    check(闸门["all_pass"] is True, "闸门 all_pass=True")
    check([g["id"] for g in 闸门["gates"]] == ["G1", "G2", "G3", "G4", "G5"], "闸门编号 G1–G5")
    check(闸门["gates"][0]["pass"] is True, "G1 环境闸门 PASS")
    check(闸门["gates"][1]["pass"] is True, "G2 测试闸门 PASS")
    check(闸门["gates"][2]["pass"] is True, "G3 接口闸门 PASS")
    check(闸门["gates"][3]["pass"] is True, "G4 对账闸门 PASS")
    check(闸门["gates"][4]["pass"] is True, "G5 产物闸门 PASS")
    check(sum(g["total"] for g in 闸门["gates"]) == 39
          and all(it["pass"] for g in 闸门["gates"] for it in g["items"]), "闸门共 39 个检查项全过")

    print("\nF. 手算")
    段 = {s["no"]: s for s in 手算["segments"]}
    check(len(手算["segments"]) == 8, "手算 8 段")
    check("100.0%" in 段[1]["answer"], "段 1：通过率 100.0%")
    check("75.0%" in 段[2]["answer"] and "25.0%" in 段[2]["answer"], "段 2：2xx 75.0% / 4xx 25.0%")
    check(all(x in 段[3]["answer"] for x in ("41.7%", "37.5%", "12.5%", "8.3%")), "段 3：路由占比四格")
    check("15 页" in 段[4]["answer"] and "24 行" in 段[4]["answer"], "段 4：15 页 / 24 行")
    check(all(x in 段[5]["answer"] for x in ("612 字节", "615 字节", "1365")), "段 5：612 / 615 / 1365")
    check("48 位" in 段[7]["answer"], "段 7：指纹 48 位")
    check("29 秒" in 段[8]["answer"], "段 8：人工 29 秒")

    print("\nG. 作品卡")
    md_path = os.path.join(HERE, "作品线41.md")
    check(os.path.isfile(md_path), "作品线41.md 已生成")
    md = open(md_path, encoding="utf-8").read()
    check("五道闸门（5 / 5 通过）" in md, "作品卡写明五道闸门 5 / 5")
    check("shop-assistant" in md and "2.2.0" in md, "作品卡写明作品名与版本")
    check("一键复跑" in md and "day41_showcase.py" in md, "作品卡写明一键复跑命令")
    check(作品["all_pass"] is True, "作品线41.json all_pass=True")
    check(作品["card_chars"] == len(md), "作品卡字符数与记录一致")
    check(os.path.isfile(os.path.join(HERE, "报告41.md")), "报告41.md 已生成")

    print("\nH. 坑")
    坑 = 报错["errors"]
    check(报错["count"] == 13 and len(坑) == 13, "13 个坑")
    check(all(e["got"] for e in 坑), "每个坑都有真实现场记录")
    类型串 = " ".join(e["kind"] for e in 坑)
    check(all(x in 类型串 for x in ("ModuleNotFoundError", "UnicodeDecodeError", "TypeError",
                                     "OSError", "URLError")), "异常类型覆盖 5 类")
    check("True" in 坑[8]["got"] and "False" in 坑[8]["got"], "坑 09 版本号字符串比较复现")
    check("不同" in 坑[10]["got"], "坑 11 文本模式指纹不同复现")

    print("\n" + "=" * 74)
    print("自检结果：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
    if FAIL:
        print("未通过：")
        for f in FAIL:
            print("  - " + f)
    print("=" * 74)

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==========================================================================
第 41 课自检：阶段复盘与作品线
==========================================================================

A. 清单
  [PASS] 清单41.json 已生成
  [PASS] Python 主版本为 3
  [PASS] 发行名 shop-assistant
  [PASS] 包版本 2.2.0
  [PASS] pyproject 与 assistant34.__version__ 一致
  [PASS] 运行时第三方依赖 0 个
  [PASS] 测试用例合计 75 条
  [PASS] 测试文件 6 个
  [PASS] 点名册 0 个缺件
  [PASS] 去重核心文件 22 个且体积 > 0

B. 测试
  [PASS] Ran 75 tests
  [PASS] 逐条解析通过 75 条
  [PASS] 失败 0、错误 0
  [PASS] 结论 OK
  [PASS] 子进程退出码 0
  [PASS] all_pass=True
  [PASS] 解析到 6 个测试模块
  [PASS] 6 个模块通过数合计 75

C. 演示
  [PASS] 5 条 POST /ask
  [PASS] 5 条全部 200
  [PASS] 四条出路齐全
  [PASS] S001 查库存 1 步
  [PASS] S002 三工具 3 步
  [PASS] S003 判为差评
  [PASS] S004 反问 / S005 闲聊
  [PASS] /history?limit=3 最新三条
  [PASS] /history?route=feedback total=9
  [PASS] /history?q=退款 命中 S003 与 M11
  [PASS] /stats 留言 40/10/30/8/17.4
  [PASS] /stats 历史 24
  [PASS] /stats 路由 10/9/3/2
  [PASS] /stats 工具合计 23
  [PASS] 服务计数 requests=5 ok=5 errors=0
  [PASS] 3 条错误探针 405/400/413 且 code 正确
  [PASS] 演示库 61440 字节（15 页）

D. 对账
  [PASS] reconcile_all=True
  [PASS] 对账 8 项
  [PASS] 8 项全部一致
  [PASS] 平均字数 17.4 一致
  [PASS] 请求账 12 = 9 + 3

E. 闸门
  [PASS] 5 道闸门
  [PASS] 闸门 all_pass=True
  [PASS] 闸门编号 G1–G5
  [PASS] G1 环境闸门 PASS
  [PASS] G2 测试闸门 PASS
  [PASS] G3 接口闸门 PASS
  [PASS] G4 对账闸门 PASS
  [PASS] G5 产物闸门 PASS
  [PASS] 闸门共 39 个检查项全过

F. 手算
  [PASS] 手算 8 段
  [PASS] 段 1：通过率 100.0%
  [PASS] 段 2：2xx 75.0% / 4xx 25.0%
  [PASS] 段 3：路由占比四格
  [PASS] 段 4：15 页 / 24 行
  [PASS] 段 5：612 / 615 / 1365
  [PASS] 段 7：指纹 48 位
  [PASS] 段 8：人工 29 秒

G. 作品卡
  [PASS] 作品线41.md 已生成
  [PASS] 作品卡写明五道闸门 5 / 5
  [PASS] 作品卡写明作品名与版本
  [PASS] 作品卡写明一键复跑命令
  [PASS] 作品线41.json all_pass=True
  [PASS] 作品卡字符数与记录一致
  [PASS] 报告41.md 已生成

H. 坑
  [PASS] 13 个坑
  [PASS] 每个坑都有真实现场记录
  [PASS] 异常类型覆盖 5 类
  [PASS] 坑 09 版本号字符串比较复现
  [PASS] 坑 11 文本模式指纹不同复现

==========================================================================
自检结果：69 / 69 项通过
==========================================================================
```

### 代码拆解

1. **八组各守什么？** A 清单（10 条）守身份与规模；B 测试（8 条）守 75 条全过；C 演示（17 条）守 12 个请求的每个关键数字；D 对账（5 条）守 8 项一致与请求账；E 闸门（9 条）守 5 道 39 项全过；F 手算（8 条）守 8 段答案；G 作品卡（7 条）守卡片真的生成且内容对；H 坑（5 条）守 13 个坑都有真实现场。合计 10+8+17+5+9+8+7+5 = **69 条**。
2. **为什么自检读 JSON，而不是重新跑一遍脚本？** 自检是「对已产出证据的断言」，读文件毫秒级完成；重跑一遍要 5 秒、还可能因为耗时浮动让断言不稳定。真正的重跑由 `day41_showcase.py` 负责——两者分工：一个负责「重新产生证据」，一个负责「检查证据是否满足结论」。
3. **为什么 `check()` 不抛异常，而是记账？** 一条断言失败就中断，只能看到第一个错；记到 `FAIL` 列表里继续跑，最后一次性列出所有没过的项，修起来更快。
4. **为什么 G 组要断言 `作品["card_chars"] == len(md)`？** 作品卡文件被别的东西覆盖、或者 JSON 与 md 不是同一次生成，这个等式就不成立。它是一个便宜的「一致性指纹」。
5. **为什么 E 组要多断言一次「39 个检查项全过」？** 闸门 JSON 里 `all_pass` 是闸门自己算的；自检独立再数一遍 `sum(total) == 39` 且每个 item 的 `pass` 为真，防止闸门脚本自己算错（比如 `all([])` 返回 True 这种空集陷阱）。

### 验证点（30 秒）

1. 最后三行：`自检结果：69 / 69 项通过`，没有 `[FAIL]`。
2. 随便挑一条：`[PASS] 闸门共 39 个检查项全过`。

### 小练习（1 分钟）

把 `day41_check.py` 里「留言 40」那一条改成 `total == 41`，重跑看它变 `[FAIL]` 并在末尾「未通过」里列出来（改回来）。

---

## 第 9 站：今日作业 `day41_hw.py` + `_hw41_check.py`（约 10 分钟）

### 这一步解决什么问题

看会了不算会，自己发 3 条请求、自己算 6 个数才算。作业在独立副本 `作业41.db` 上做，不动演示库；`day41_hw.py` 写 `作业结果41.json`，`_hw41_check.py` 逐项复核 24 条。

### 新增或改动了什么

- 新增 `day41_hw.py`、`code/_hw41_check.py`，写出 `code/作业结果41.json`、`code/作业41.db`

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_hw.py —— 第 41 课今日作业（在副本 作业41.db 上做，不动演示库）

6 道题：
    1. 读测试闸门结果：Ran 多少条、通过多少、6 个文件各多少
    2. 自己发 3 条 POST /ask（办事 / 反馈 / 闲聊），看路由与落库
    3. GET /history：默认 2 条、q=退款、route=feedback
    4. 3 条错误探针：GET /ask、坏 JSON、201 字
    5. 5 项对账：HTTP /stats 与直接 SQL 查库
    6. 手算 6 个数字

运行：python day41_hw.py  →  写出 作业结果41.json
"""
import json
import os
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业41.db")
OUT = os.path.join(HERE, "作业结果41.json")

def 请求(port, method, path, payload=None, raw=None):
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def main():
    # ---- 题 1：读测试结果 ----
    t = json.load(open(os.path.join(HERE, "测试41.json"), encoding="utf-8"))
    q1 = {"ran": t["ran"], "ok": t["ok"], "status": t["status"], "returncode": t["returncode"],
          "per_file": {k + ".py": v["ok"] for k, v in sorted(t["per_module"].items())}}

    # ---- 题 2~5：起作业库 + 作业服务 ----
    db = day40_build.准备库(DB)
    svc = 助手服务(db, service_name="day41-homework")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问41.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        # 题 2：3 条 /ask
        asks = [("HW41A", "番茄还有货吗？"),
                ("HW41B", "退款到账了吗？昨天申请的退款到现在没动静。"),
                ("HW41C", "你好，在吗？")]
        q2 = []
        for mid, text in asks:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            q2.append({"id": mid, "status": st, "route": b.get("route"),
                       "intent": b.get("intent"), "sentiment": b.get("sentiment"),
                       "steps": b.get("steps"), "tools": b.get("tools")})
        st, h = 请求(port, "GET", "/history?limit=1")
        q2_total = h["total"]

        # 题 3：/history
        st, h = 请求(port, "GET", "/history?limit=2")
        q3_default = {"status": st, "count": h["count"], "total": h["total"],
                      "ids": [x["id"] for x in h["items"]]}
        st, hq = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款"))
        q3_refund_ids = [x["id"] for x in hq["items"]]
        st, hf = 请求(port, "GET", "/history?route=feedback")
        q3_feedback_total = hf["total"]

        # 题 4：3 条错误探针
        e = []
        for method, path, kw in [
            ("GET", "/ask", {}),
            ("POST", "/ask", {"raw": b"{not json"}),
            ("POST", "/ask", {"payload": {"text": "啊" * 201}}),
        ]:
            st, b = 请求(port, method, path, **kw)
            e.append({"status": st, "code": b.get("code")})
        q4 = e

        # 题 5：5 项对账
        st, stats = 请求(port, "GET", "/stats")
        conn = sqlite3.connect(db)
        try:
            sql = {
                "留言总数": conn.execute("SELECT COUNT(*) FROM 留言").fetchone()[0],
                "回复数": conn.execute("SELECT COUNT(*) FROM 回复").fetchone()[0],
                "未回复": conn.execute(
                    "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                    "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)").fetchone()[0],
                "提及退款": conn.execute("SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'").fetchone()[0],
                "平均字数": conn.execute("SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言").fetchone()[0],
            }
        finally:
            conn.close()
        http_side = {
            "留言总数": stats["messages"]["total"],
            "回复数": stats["messages"]["replies"],
            "未回复": stats["messages"]["unreplied"],
            "提及退款": stats["messages"]["refund_mentions"],
            "平均字数": stats["messages"]["avg_chars"],
        }
        q5 = [{"item": k, "http": http_side[k], "sql": sql[k], "same": http_side[k] == sql[k]}
              for k in sql]
        q5_all = all(x["same"] for x in q5)
        db_bytes = os.path.getsize(db)
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---- 题 6：手算 6 个 ----
    请求总数 = 3 + 3 + 3                    # 3 条 /ask + 3 条 GET + 3 条错误探针
    成功数 = 3 + 3                          # /ask 3 条 200 + GET 3 条 200
    q6 = {
        "pass_rate": round(q1["ok"] / q1["ran"] * 100, 1),
        "ok_pct": round(成功数 / 请求总数 * 100, 1),
        "pages": db_bytes // 4096,
        "history_total": 19 + 3,
        "body_200": 200 * 3 + 12,
        "refund_rate": round(8 / 20 * 100, 1),
    }

    data = {"q1_tests": q1, "q2_asks": q2, "q2_history_total": q2_total,
            "q3_default": q3_default, "q3_refund_ids": q3_refund_ids,
            "q3_feedback_total": q3_feedback_total, "q4_errors": q4,
            "q5_reconcile": q5, "q5_all": q5_all, "q6_answers": q6}
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("=" * 74)
    print("第 41 课今日作业（day41_hw.py）")
    print("=" * 74)
    print("题 1 测试：Ran %d ｜ 通过 %d ｜ 结论 %s ｜ 退出码 %d" % (
        q1["ran"], q1["ok"], q1["status"], q1["returncode"]))
    print("       各文件：%s" % " ".join("%s=%d" % (k, v) for k, v in q1["per_file"].items()))
    print("题 2 三条 /ask：")
    for a in q2:
        print("       [%d] %s → %-8s %-13s %-4s 步=%d 工具=%s" % (
            a["status"], a["id"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
            a["steps"], ",".join(a["tools"]) if a["tools"] else "-"))
    print("       历史总数：%d" % q2_total)
    print("题 3 /history?limit=2 → count=%d total=%d ids=%s" % (
        q3_default["count"], q3_default["total"], q3_default["ids"]))
    print("       q=退款 → ids=%s ｜ route=feedback → total=%d" % (q3_refund_ids, q3_feedback_total))
    print("题 4 错误探针：%s" % " ｜ ".join("%d %s" % (x["status"], x["code"]) for x in q4))
    print("题 5 对账：%d / %d 一致 → %s" % (sum(1 for x in q5 if x["same"]), len(q5), q5_all))
    print("题 6 手算：通过率 %.1f%% ｜ 2xx 占比 %.1f%% ｜ 页数 %d ｜ 历史 %d ｜ 200 字 %d 字节 ｜ 退款率 %.1f%%" % (
        q6["pass_rate"], q6["ok_pct"], q6["pages"], q6["history_total"],
        q6["body_200"], q6["refund_rate"]))
    print()
    print("已写出：%s" % os.path.basename(OUT))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==========================================================================
第 41 课今日作业（day41_hw.py）
==========================================================================
题 1 测试：Ran 75 ｜ 通过 75 ｜ 结论 OK ｜ 退出码 0
       各文件：test_config.py=15 test_delivery.py=7 test_http.py=24 test_packaging.py=6 test_regression.py=6 test_service.py=17
题 2 三条 /ask：
       [200] HW41A → task     stock_check   -    步=1 工具=查库存
       [200] HW41B → feedback -             差评   步=0 工具=-
       [200] HW41C → chat     -             -    步=0 工具=-
       历史总数：22
题 3 /history?limit=2 → count=2 total=22 ids=['HW41C', 'HW41B']
       q=退款 → ids=['HW41B', 'M11'] ｜ route=feedback → total=9
题 4 错误探针：405 METHOD_NOT_ALLOWED ｜ 400 BAD_JSON ｜ 413 TOO_LONG
题 5 对账：5 / 5 一致 → True
题 6 手算：通过率 100.0% ｜ 2xx 占比 66.7% ｜ 页数 15 ｜ 历史 22 ｜ 200 字 612 字节 ｜ 退款率 40.0%

已写出：作业结果41.json
```

### 作业复核代码

```python
# -*- coding: utf-8 -*-
"""_hw41_check.py —— 第 41 课作业复核：逐项核对 作业结果41.json，看到「作业复核：N / N 项通过」"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "作业结果41.json"), encoding="utf-8"))
PASS = 0
FAIL = []

def check(cond, label):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s" % label)

print("=" * 70)
print("第 41 课作业复核：阶段复盘与作品线")
print("=" * 70)

q1 = R["q1_tests"]
check(q1["ran"] == 75 and q1["ok"] == 75, "题1：Ran 75 / 通过 75")
check(q1["status"] == "OK" and q1["returncode"] == 0, "题1：结论 OK 且退出码 0")
check(q1["per_file"] == {"test_config.py": 15, "test_delivery.py": 7, "test_http.py": 24,
                         "test_packaging.py": 6, "test_regression.py": 6, "test_service.py": 17},
      "题1：6 个测试文件条数 15/7/24/6/6/17")

q2 = R["q2_asks"]
check([x["status"] for x in q2] == [200, 200, 200], "题2：三条 /ask 全部 200")
check(q2[0]["route"] == "task" and q2[0]["intent"] == "stock_check", "题2：HW41A task / stock_check")
check(q2[0]["steps"] == 1 and q2[0]["tools"] == ["查库存"], "题2：HW41A 1 步 / 查库存")
check(q2[1]["route"] == "feedback" and q2[1]["sentiment"] == "差评", "题2：HW41B feedback / 差评")
check(q2[2]["route"] == "chat", "题2：HW41C chat")
check(R["q2_history_total"] == 22, "题2：历史总数 19 + 3 = 22")

d = R["q3_default"]
check(d["count"] == 2 and d["total"] == 22, "题3：limit=2 → count=2 total=22")
check(d["ids"] == ["HW41C", "HW41B"], "题3：最新两条 HW41C HW41B")
check(R["q3_refund_ids"] == ["HW41B", "M11"], "题3：q=退款 → HW41B、M11")
check(R["q3_feedback_total"] == 9, "题3：route=feedback → 9 条")

q4 = R["q4_errors"]
check([x["status"] for x in q4] == [405, 400, 413], "题4：状态码 405 / 400 / 413")
check([x["code"] for x in q4] == ["METHOD_NOT_ALLOWED", "BAD_JSON", "TOO_LONG"], "题4：code 全对")

q5 = R["q5_reconcile"]
check(len(q5) == 5, "题5：对账 5 项")
check(all(x["same"] for x in q5) and R["q5_all"] is True, "题5：5 项全一致")
check([x for x in q5 if x["item"] == "平均字数"][0]["http"] == 17.4, "题5：平均字数 17.4")

q6 = R["q6_answers"]
check(q6["pass_rate"] == 100.0, "题6：通过率 100.0")
check(q6["ok_pct"] == 66.7, "题6：2xx 占比 66.7%")
check(q6["pages"] == 15, "题6：库 15 页")
check(q6["history_total"] == 22, "题6：历史 22")
check(q6["body_200"] == 612, "题6：200 字请求体 612 字节")
check(q6["refund_rate"] == 40.0, "题6：差评退款率 40.0%")

print()
print("作业复核：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
if FAIL:
    for f in FAIL:
        print("  未通过：" + f)
```

### 作业复核输出

```text
======================================================================
第 41 课作业复核：阶段复盘与作品线
======================================================================
  [PASS] 题1：Ran 75 / 通过 75
  [PASS] 题1：结论 OK 且退出码 0
  [PASS] 题1：6 个测试文件条数 15/7/24/6/6/17
  [PASS] 题2：三条 /ask 全部 200
  [PASS] 题2：HW41A task / stock_check
  [PASS] 题2：HW41A 1 步 / 查库存
  [PASS] 题2：HW41B feedback / 差评
  [PASS] 题2：HW41C chat
  [PASS] 题2：历史总数 19 + 3 = 22
  [PASS] 题3：limit=2 → count=2 total=22
  [PASS] 题3：最新两条 HW41C HW41B
  [PASS] 题3：q=退款 → HW41B、M11
  [PASS] 题3：route=feedback → 9 条
  [PASS] 题4：状态码 405 / 400 / 413
  [PASS] 题4：code 全对
  [PASS] 题5：对账 5 项
  [PASS] 题5：5 项全一致
  [PASS] 题5：平均字数 17.4
  [PASS] 题6：通过率 100.0
  [PASS] 题6：2xx 占比 66.7%
  [PASS] 题6：库 15 页
  [PASS] 题6：历史 22
  [PASS] 题6：200 字请求体 612 字节
  [PASS] 题6：差评退款率 40.0%

作业复核：24 / 24 项通过
```

### 代码拆解

1. **为什么作业用 3 条请求而不是 5 条？** 3 条覆盖三条出路（办事 / 反馈 / 闲聊），历史从 19 涨到 22，手算简单；同时故意少一条「反问」，让你在 `/history` 里自己找差别。
2. **题 6 的 6 个数怎么来的？** 通过率 75/75=100.0%；2xx 占比：9 个请求（3 /ask + 3 GET + 3 错误）里 6 个 2xx → 6 ÷ 9 = 66.7%；页数 61440 ÷ 4096 = 15；历史 19 + 3 = 22；200 字请求体 200 × 3 + 12 = 612 字节；差评退款率 8 ÷ 20 = 40.0%。
3. **为什么复核脚本要单独写，而不是让作业脚本自己说「全对」？** 出题人和判卷人分开：作业脚本只负责「做题、记答案」，复核脚本拿标准答案逐条比对。自己给自己判卷，容易把「我写的」当成「对的」。

### 验证点（1 分钟）

1. 屏幕最后一行 `作业复核：24 / 24 项通过`。
2. `作业结果41.json` 里 `q2_history_total == 22`、`q5_all == true`、`q6_answers.body_200 == 612`。

### 小练习（1 分钟）

把作业里 HW41B 的文本换成 `"包装很好，苹果一个没压坏，放心。"`，重跑作业与复核：它会被判成 `feedback / 好评`，复核里「题2：HW41B feedback / 差评」那一条变红（答案对不上，判卷人就会抓出来）；顺便注意 `sentiment` 从「差评」变「好评」，`/stats` 里的情感统计也会跟着变。

---

## 第 10 站：实测报告 `day41_report.py`——留一份能存档的记录（约 4 分钟）

### 这一步解决什么问题

作品卡是给外人看的「一页纸」；实测报告是给自己和以后复查用的「全记录」：五道闸门、测试明细、12 个请求、8 项对账、8 段手算、13 个坑、产物清单、一键复跑顺序，全从 JSON 自动拼出来，不手写。

### 新增或改动了什么

- 新增 `day41_report.py`，写出 `code/报告41.md`

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day41_report.py —— 第 41 课·第 10 站：汇总实测报告 报告41.md

把前面各站写出的 JSON 证据拼成一份人能读的报告：
    清单 → 测试 → 演示 → 对账 → 闸门 → 手算 → 坑 → 产物清单

运行：python day41_report.py  →  写出 报告41.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "报告41.md")

def 读(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))

def main():
    清单 = 读("清单41.json")
    测试 = 读("测试41.json")
    演示 = 读("演示41.json")
    闸门 = 读("闸门41.json")
    手算 = 读("手算41.json")
    报错 = 读("报错41.json")
    作品 = 读("作品线41.json")
    pk = 清单["package"]
    st = 演示["stats"]

    行 = []
    行.append("# 第 41 课实测报告：阶段复盘与作品线\n")
    行.append("- 作品：%s（import `%s`）v%s ｜ Python %s ｜ 运行时依赖 %d 个" % (
        pk["name"], pk["import_name"], pk["version"], 清单["python"], len(pk["dependencies"])))
    行.append("- 环境：%s" % 清单["platform"])
    行.append("- 规模：%d 件作品、%d 个核心文件、%s 字节 ｜ %d 个测试文件、%d 条用例" % (
        len(清单["pieces"]), 清单["core_files"], format(清单["core_bytes"], ","),
        清单["test_file_count"], 清单["test_total"]))
    行.append("- 卡片：`作品线41.md`（%s 字符）｜ 生成时间：%s\n" % (
        format(作品["card_chars"], ","), 作品["generated_at"]))

    行.append("## 一、五道闸门\n")
    行.append("| 闸门 | 结果 | 检查项 |")
    行.append("|---|---|---|")
    for g in 闸门["gates"]:
        行.append("| %s %s | %s | %d / %d |" % (
            g["id"], g["name"], "PASS" if g["pass"] else "FAIL", g["passed"], g["total"]))
    行.append("\n闸门结论：%d / %d 道通过，all_pass=%s\n" % (
        闸门["passed"], 闸门["total"], 作品["all_pass"]))

    行.append("## 二、测试闸门（6 个文件 75 条用例）\n")
    行.append("| 测试文件 | 通过 | 失败 | 错误 | 跳过 |")
    行.append("|---|---|---|---|---|")
    for k in sorted(测试["per_module"]):
        v = 测试["per_module"][k]
        行.append("| %s.py | %d | %d | %d | %d |" % (k, v["ok"], v["fail"], v["error"], v["skipped"]))
    行.append("\n命令：`%s` ｜ `Ran %d tests in %.3fs` ｜ 结论 %s ｜ 退出码 %d ｜ 墙钟 %.3f 秒\n" % (
        测试["cmd"], 测试["ran"], 测试["elapsed_s"], 测试["status"],
        测试["returncode"], 测试["wall_s"]))

    行.append("## 三、演示请求（12 个 = 5 POST + 4 GET + 3 错误探针）\n")
    行.append("| 请求 | 结果 |")
    行.append("|---|---|")
    for a in 演示["asks"]:
        行.append("| POST /ask id=%s | %d ｜ %s / %s / %s ｜ %d 步 ｜ %s |" % (
            a["id"], a["status"], a["route"], a["intent"] or "-", a["sentiment"] or "-",
            a["steps"], ",".join(a["tools"]) or "-"))
    行.append("| GET /history?limit=3 | total=%d ids=%s |" % (
        演示["history_limit3"]["total"], 演示["history_limit3"]["ids"]))
    行.append("| GET /history?route=feedback | total=%d |" % 演示["history_feedback_total"])
    行.append("| GET /history?q=退款 | total=%d ids=%s |" % (
        演示["history_refund"]["total"], 演示["history_refund"]["ids"]))
    行.append("| GET /stats | 留言 %d / 回复 %d / 未回复 %d / 退款 %d / 平均 %.2f 字 ｜ 历史 %d |" % (
        st["messages"]["total"], st["messages"]["replies"], st["messages"]["unreplied"],
        st["messages"]["refund_mentions"], st["messages"]["avg_chars"], st["history_total"]))
    for e in 演示["errors"]:
        行.append("| %s | %d ｜ %s |" % (e["case"], e["status"], e["code"]))
    行.append("\n请求账：发出 %d 个（2xx %d 个，4xx %d 个）｜ 演示库 %s ｜ %d 字节\n" % (
        演示["counts"]["sent"], 演示["counts"]["ok2xx"], 演示["counts"]["err4xx"],
        演示["db"], 演示["db_bytes"]))

    行.append("## 四、8 项对账（HTTP /stats vs 直接 SQL）\n")
    行.append("| 项目 | HTTP | SQL | 一致 |")
    行.append("|---|---|---|---|")
    for x in 演示["reconcile"]:
        行.append("| %s | %s | %s | %s |" % (x["item"], x["http"], x["sql"], x["same"]))
    行.append("\n对账结论：reconcile_all=%s\n" % 演示["reconcile_all"])

    行.append("## 五、手算 8 段\n")
    行.append("| # | 项目 | 算式 | 答案 |")
    行.append("|---|---|---|---|")
    for s in 手算["segments"]:
        行.append("| %d | %s | %s | %s |" % (s["no"], s["title"], s["calc"], s["answer"]))

    行.append("\n## 六、演示现场 13 个坑\n")
    行.append("| # | 坑 | 类型 | 现场 |")
    行.append("|---|---|---|---|")
    for e in 报错["errors"]:
        行.append("| %02d | %s | %s | %s |" % (e["no"], e["title"], e["kind"], e["got"]))

    行.append("\n## 七、产物清单（code/）\n")
    行.append("| 文件 | 说明 |")
    行.append("|---|---|")
    for f, 说明 in [
        ("day41_manifest.py / 清单41.json", "站 1：作品线清单与指纹"),
        ("day41_tests.py / 测试41.json", "站 2：自动化测试闸门"),
        ("day41_smoke.py / 演示41.json / 演示41.db", "站 3：起服务 + 12 请求 + 8 项对账"),
        ("day41_gates.py / 闸门41.json", "站 4：五道闸门验收"),
        ("day41_showcase.py / 作品线41.md / 作品线41.json", "站 5：总导演，一条命令生成作品卡"),
        ("day41_handcalc.py / 手算41.json", "站 6：8 段手算"),
        ("day41_errors.py / 报错41.json", "站 7：13 个坑真实复现"),
        ("day41_check.py", "站 8：自检"),
        ("day41_hw.py / _hw41_check.py / 作业结果41.json / 作业41.db", "站 9：今日作业与复核"),
        ("day41_report.py / 报告41.md", "站 10：本报告"),
    ]:
        行.append("| `%s` | %s |" % (f, 说明))

    行.append("\n## 八、一键复跑\n")
    行.append("```text")
    行.append("cd code")
    行.append("python day41_showcase.py     # 清单 → 测试 → 演示 → 闸门 → 手算 → 作品卡")
    行.append("python day41_errors.py       # 13 个坑")
    行.append("python day41_report.py       # 报告41.md")
    行.append("python day41_check.py        # 自检")
    行.append("python day41_hw.py && python _hw41_check.py   # 作业与复核")
    行.append("```")

    md = "\n".join(行) + "\n"
    open(OUT, "w", encoding="utf-8").write(md)
    print("=" * 78)
    print("第 41 课 · 站 10：汇总实测报告（day41_report.py）")
    print("=" * 78)
    print("报告：%s（%s 字符）" % (os.path.basename(OUT), format(len(md), ",")))
    print("包含：五道闸门 %d / %d ｜ 测试 %d 条 ｜ 演示请求 %d 个 ｜ 对账 %d 项 ｜ 手算 %d 段 ｜ 坑 %d 个" % (
        闸门["passed"], 闸门["total"], 测试["ran"], 演示["counts"]["sent"],
        len(演示["reconcile"]), len(手算["segments"]), 报错["count"]))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
==============================================================================
第 41 课 · 站 10：汇总实测报告（day41_report.py）
==============================================================================
报告：报告41.md（5,484 字符）
包含：五道闸门 5 / 5 ｜ 测试 75 条 ｜ 演示请求 12 个 ｜ 对账 8 项 ｜ 手算 8 段 ｜ 坑 13 个
```

### 代码拆解

1. **为什么报告由 JSON 生成，而不是手写 Markdown？** 手写报告会和实际数据脱节（改了脚本忘了改报告）；由 JSON 生成，报告里的每个数字都能追溯到某次真实运行。
2. **为什么报告要列「产物清单」和「一键复跑」？** 三个月后打开这份报告，能立刻知道去哪个目录、按什么顺序、跑哪几条命令复现全部结论。
3. **报告与作品卡的分工：** 作品卡 = 对外 1 页（30 秒能讲完）；报告 = 对内全记录（能查每一行证据）。两者都从同一批 JSON 来，不会互相矛盾。

### 验证点（30 秒）

打开 `code/报告41.md`，能看到八个二级标题：五道闸门、测试闸门、演示请求、8 项对账、手算 8 段、13 个坑、产物清单、一键复跑。

---

## 今日作业（按顺序做，约 25 分钟）

1. **跑通主线**（6 分钟）：`cd code` → `python day41_showcase.py`，看到 5 个 `OK` 与 `闸门结论：5 / 5 道通过 → 作品线可交付`；打开 `作品线41.md` 从头读一遍。
2. **跑 13 个坑**（2 分钟）：`python day41_errors.py`，从 6 个静默错里挑 3 个，各用一句话写下「为什么会错、怎么抓」。
3. **合上文件手算**（3 分钟）：不看 `手算41.json`，在纸上算出 75/75、9/12、10/24、61440/4096、200×3+12 五个结果，再对照输出。
4. **交作业**（4 分钟）：`python day41_hw.py` → `python _hw41_check.py`，看到 `作业复核：24 / 24 项通过`。
5. **自检**（4 分钟）：`python day41_check.py`，看到 `自检结果：69 / 69 项通过`。
6. **验证闸门真的会拦**（3 分钟）：把 `day41_gates.py` 里 G3 的 `"total": 40` 改成 `"total": 41`，重跑 `python day41_showcase.py`：应看到 `[4/5] day41_gates.py ... FAIL`、`流程中断：有步骤退出码非 0，未生成作品卡`；再把 41 改回 40，重跑恢复 `5 / 5`。这一题让你亲眼看到「一票否决」不是口号。
7. **加分**（3 分钟）：把 `day41_check.py` 加进 `day41_manifest.py` 的「证据产物」那件，重跑 `python day41_showcase.py`，看点名册字节数、KB 数、最大件占比有没有变化；再跑 `day41_check.py` 确认 69 条仍全过。

## 自测（9 题，含报错排查）

**第 1 题（判断）** `python -m unittest assistant34.tests` 屏幕上没有出现 `FAILED`，说明 75 条测试全过了。对还是错？

<details>
<summary>答案</summary>
错。这条命令输出的是 `Ran 0 tests ... NO TESTS RAN`（Python 3.13 退出码 5）：包名不等于测试套件，一条用例都没被发现。正确命令是 `python -m unittest discover -s assistant34/tests -t . -v`，并且闸门要断言 `Ran` 的条数 == 75。
</details>

**第 2 题（填空）** 作品清单的指纹取 sha256 前 12 位十六进制，等于___个二进制位，全部可能取值约___万亿种。

<details>
<summary>答案</summary>
48 位（12 × 4）；2⁴⁸ = 281,474,976,710,656 ≈ 281.47 万亿种。
</details>

**第 3 题（计算）** 12 个演示请求里 9 个 2xx、3 个 4xx：2xx 占比是多少？24 行历史里 feedback 9 行占多少？两者分母分别是什么？

<details>
<summary>答案</summary>
2xx 占比 9 ÷ 12 = 75.0%（分母是 12 个演示请求）；feedback 占 9 ÷ 24 = 37.5%（分母是 24 行历史，不是 19 行初始历史）。
</details>

**第 4 题（报错排查）** 同事在他的电脑上运行 `python day41_manifest.py`，报 `ModuleNotFoundError: No module named 'assistant34'`，最可能的原因是什么？怎么改？

<details>
<summary>答案</summary>
他不在 code/ 目录下运行（或者 Python 的工作目录不是 code/）。assistant34 包在 code/ 里，解释器只在当前目录和 sys.path 里找模块。先 `cd` 到 code/ 再跑；脚本内部用 `HERE = os.path.dirname(os.path.abspath(__file__))` 拼绝对路径，不依赖从哪启动。
</details>

**第 5 题（报错排查）** 同事运行 `python -m unittest discover -s assistant34/tests -t .`，输出 `Ran 0 tests in 0.000s` 和 `OK`，他打算汇报「测试全过」。问题在哪？闸门应该怎么判？

<details>
<summary>答案</summary>
`Ran 0 tests` 表示一条用例都没被发现，`OK` 只是「没东西可失败」。常见原因是起点目录或顶层目录写错、文件名不是 test_*.py、测试文件没被当模块导入。闸门不能只看 OK，要同时断言 `ran == 75`、`fail == 0`、`error == 0`、退出码 0；只要条数不对就判 FAIL。
</details>

**第 6 题（报错排查）** 父进程用 `subprocess.run(..., encoding="gbk")` 读子进程输出的中文，抛 `UnicodeDecodeError: 'gbk' codec can't decode byte 0x99`。为什么？怎么改？

<details>
<summary>答案</summary>
子进程按 UTF-8 输出（示例里含 `→`，UTF-8 是 E2 86 92），父进程却用 GBK 解码，字节对不上就报错。改成 `subprocess.run(..., capture_output=True, text=True, encoding="utf-8", errors="replace")`，显式指定编码，别依赖系统默认编码。
</details>

**第 7 题（概念）** 为什么对账要拿「HTTP `/stats`」和「直接 SQL 查库」比，而不是再请求一次 `/stats` 对比？

<details>
<summary>答案</summary>
再请求一次 /stats 是同一段代码算两遍，同一个 bug 会同时出现在两边，比了也发现不了。直接连 SQLite 用 COUNT(*)、AVG(LENGTH(留言)) 独立算，是两把不同的尺子量同一个东西；对不上就说明接口层或统计口径有问题（例如漏了过滤、分母错）。
</details>

**第 8 题（设计）** 为什么闸门要「一票否决」（all），而不是「通过率 ≥ 90% 就算过」？举一个本课里会被 90% 放过但实际很危险的例子。

<details>
<summary>答案</summary>
作品线是对外交付物，少数关键错误比多数小错更致命。例如 G3 的 12 条检查里「/history?q=退款 命中 S003 与 M11」挂了，其他 11 条全过（通过率 91.7%），按 90% 会放行；但这意味着搜索把用户要找的退款留言弄丢了，或者 LIKE 没转义把全部记录都返回了——这是不能交付的错。一票否决保证「有一条关键结论不成立就不交付」。
</details>

**第 9 题（加分）** 坑 11 里，为什么用文本模式 `open(path, "r")` 读文件再编码回 UTF-8 算 sha256，会和 `rb` 读出来的不一样？

<details>
<summary>答案</summary>
文本模式默认开启通用换行：读的时候把 Windows 的 `\r\n` 统一翻译成 `\n`，内容字节变了，sha256 自然不同（示例文件 rb 读是 58055bdcc737，文本模式读再编码是 911169ddaaf1）。校验和、指纹、二进制数据一律用 `rb` 分块读。
</details>

---

## 本课图解

![第41课｜阶段复盘与作品线：把第 33–40 课串成一条可演示的作品线（6/6）](/images/lessons/py-tech-stack/41-06.webp)

本课 Excalidraw 图解（与课文同目录）：

- `第41课_阶段复盘与作品线_图解.excalidraw`（源文件，可编辑）
- `第41课_阶段复盘与作品线_图解.png`（预览原图）
- `第41课_阶段复盘与作品线_图解.jpg`（6 块竖排 1200px，quality=92）

**视觉论点**：作品线不是第 41 课新写的功能，而是一条可复跑的验收流水线——清单定身份 → 测试守底线 → 冒烟证连通 → 对账防静默错 → 五道闸门一票否决 → 作品卡对外交付。图解 6 块竖排：标题（论点与总数字）、① 一条命令的 5 步流水线与实测耗时、② 清单 8 件 22 文件 239.3 KB 与 75 条测试、③ 12 个请求与 8 项对账、④ 五道闸门 39 项与 6 个静默坑、⑤ 手算 8 段与自检 69/69、作业 24/24。

---

## 本课文件清单（`code/` 目录）

| 文件 | 作用 |
|---|---|
| `day41_manifest.py` | 站 1：作品线清单与指纹 → `清单41.json` |
| `day41_tests.py` | 站 2：自动化测试闸门 → `测试41.json` |
| `day41_smoke.py` | 站 3：起服务 + 12 请求 + 8 项对账 → `演示41.json`、`演示41.db`、`服务访问41.log` |
| `day41_gates.py` | 站 4：五道闸门验收 → `闸门41.json` |
| `day41_showcase.py` | 站 5：总导演，一条命令生成作品卡 → `作品线41.md`、`作品线41.json` |
| `day41_handcalc.py` | 站 6：8 段手算 → `手算41.json` |
| `day41_errors.py` | 站 7：13 个坑真实复现 → `报错41.json` |
| `day41_check.py` | 站 8：69 条自检 |
| `day41_hw.py` | 站 9：今日作业 6 题 → `作业结果41.json`、`作业41.db` |
| `_hw41_check.py` | 站 9：作业复核 24 条 |
| `day41_report.py` | 站 10：汇总实测报告 → `报告41.md` |
| `清单41.json` / `测试41.json` / `演示41.json` / `闸门41.json` / `手算41.json` / `报错41.json` / `作业结果41.json` | 各站证据 |
| `作品线41.md` / `作品线41.json` | 作品卡（人读 / 程序读） |
| `报告41.md` | 实测报告 |
| `演示41.db` / `作业41.db` | 演示库 / 作业库（各自独立，由 `留言库39.db` 复制） |

### 一键复跑顺序（约 12 秒）

```text
python day41_showcase.py
python day41_errors.py
python day41_report.py
python day41_check.py
python day41_hw.py
python _hw41_check.py
```

> 注意：`day41_showcase.py` 会重写 `清单41.json` 等证据并重跑测试与冒烟；耗时类数字每次会差零点几秒，比例与结论不变。`day41_report.py` 依赖 `报错41.json` 与 `作品线41.json`，请放在它们之后跑。

## 下一站预告

本课是「<mark class="term-hl">阶段复盘</mark>与作品线」：第 33–40 课从散落的脚本收成了一条可验收、可演示、可复跑的作品线——清单 8 件 22 文件 239.3 KB、75 条测试全过、12 个请求 9 个 2xx、8 项对账全一致、5 / 5 道闸门 39 项全过、13 个坑、69 条自检、24 条作业复核。

下一站：**Git 入门——给作品线装上「时间机器」**（`init / status / add / commit / log / diff` 与回退一次修改；把这条作品线放进版本库，以后改坏了能退回、能看清每次改了什么；以届时 `progress_tech.md` 的「下一站」为准）。在此之前，先把本课的 `day41_check.py` 和 `_hw41_check.py` 跑到全绿，再合上电脑。