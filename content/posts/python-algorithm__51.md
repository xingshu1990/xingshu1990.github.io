---
title: "Python 文件批量处理与内容检索工具｜第51课"
url: "/python-algorithm/51/"
slug: "51"
date: 2026-12-28T00:05:00+08:00
description: "第五阶段综合实战开篇：用Python标准库打造文件批量检索工具，掌握目录剪枝、编码回退、流式内存优化、防注入CSV导出与项目测试。"
categories:
  - Python算法
tags:
  - 文件批量处理
  - 内容检索
  - Python算法
  - 综合实战
lesson: 51
seo:
  images:
    - "/images/lessons/python-algorithm/51-01.webp"
---

> **本课定位**：第五阶段 · 综合实战项目第 1 课（总第 51 课）。前置已学：第 09 课文件操作、第 10 课异常处理、第 11 课模块与包、第 34 课滑动窗口、第 41 课字符串匹配、第 43—45 课性能与内存测量、第 48 课流式处理、第 49 课业务闭环、第 50 课项目交付六环。本课全部只用 Python 标准库。
> **项目位置**：多模块工程包在 `file_search_tool` 工程包（源码打包随课提供）；主教学脚本在 `第51课_文件批量处理与内容检索工具.py`（本页底部下载卡片可下载）；运行产物（CSV、汇总报告、项目文档）在 随课生成文档目录。

---

## 一、本课学习目标

学完本课，你应该能做到（先学会、再独立做练习验证，本课结束默认状态为「已学习、待练习验证」）：

1. 用 `os.walk` 遍历文件夹，并用**原地切片** `dirnames[:] = ...` 真正剪掉 `.git`、缓存目录和输出目录。
2. 用「扩展名白名单 + 单文件大小上限」做扫描漏斗，让「见到文件数 = 扩展名跳过 + 大小跳过 + 候选数」严格守恒。
3. 写出不怕中文编码的读取函数：`utf-8-sig`（兼容 UTF-8 与 BOM）回退到 `gbk`，遇到坏文件记入错误桶继续跑，不让一个烂文件毁掉整批任务。
4. 实现多关键词检索（OR 任一命中 / AND 全部命中）、大小写开关、字面量与正则模式区分、行号与 1 起始列号定位，以及「统计真值不受明细上限截断」。
5. 解释为什么逐行流式处理比 `readlines()` 整读省几百倍内存，并把结果导出为 Excel 双击不乱码、防公式注入的 CSV。
6. 说出文件检索工具最容易踩的三个暗坑：BOM 偏移、关键词含正则元字符误报、输出目录没排除导致「搜到自己的结果文件」。

## 二、本课知识地图

![第51课 文件批量处理与内容检索工具 概念图解（1/6）](/images/lessons/python-algorithm/51-01.webp)

| 模块 | 解决什么问题 | 核心工具 | 一句话记忆 |
|---|---|---|---|
| 扫描层 `scanner.py` | 几百几千个文件先看谁、不看谁 | `os.walk`、`dirnames[:]`、`splitext`、`getsize` | 先剪枝，再开文件 |
| 解码层 `scanner.py` | 中文 Windows 文件有 UTF-8、BOM、GBK 还有损坏文件 | `utf-8-sig` → `gbk` 回退、`try/except UnicodeDecodeError` | 读不动记小本本，别崩 |
| 检索层 `searcher.py` | 一行里有没有关键词、在第几行第几列 | `str.find`、`re.compile`、OR/AND、明细上限 | 统计记真值，明细限条数 |
| 导出层 `exporter.py` | 结果给老板用 Excel 打开，不能乱码也不能乱跑公式 | `csv.writer`、`utf-8-sig`、`newline=""`、`safe_cell` | 带 BOM，防 `=+-@` 开头 |
| 调度层 `main.py` | 把四步串成可复用流水线，自动生成报告 | `run_pipeline`、漏斗守恒断言、输出目录排除 | 每步留账，末尾对账 |

## 三、生活化引入与需求规格（SRS）

### 生活化场景：奶茶店区域经理的「大海捞针」

你管着 30 家门店的交接班记录，电脑里堆了几千个文本文件：交接本、盘点表、报价备忘、旧日志。老板问一句话：

> 「帮我找出所有提到过『草莓奶盖』的文件；顺便看看哪些文件**同时**提了『草莓奶盖』和『退款』——我怀疑有客诉没处理好。」

人怎么做？双击打开一个文件 → Ctrl+F 输关键词 → 关掉 → 再开下一个。看到第 20 个眼睛就花了，而且有三个暗坑等着你：
- 有的文件是 Windows 记事本存的 GBK 编码，你用 UTF-8 硬开直接报错，后面没看的全漏了；
- 有的文件开头藏着一个看不见的「隐形书签」（BOM），第一行第一个词的位置被它往后挤了一格；
- 你自己的搜索结果也保存在这个文件夹里，下次再搜时连**上次的搜索结果表**都被搜出来了。

写一个工具就像请一个**戴手套的图书管理员**：只看指定的书架、只翻指定类型的书、绝不改动原书一个字、碰到烂书皮记下来接着巡架，最后交一张明细表和一张汇总小票。

### 半页纸需求规格（SRS，承接第 50 课交付六环第 1 环）

| 项目 | 本课约定口径 |
|---|---|
| 输入 | 根目录路径 `root`、关键词列表 `keywords`（非空）、模式 `mode`（`any`/`all`）、是否正则 `use_regex`、是否区分大小写 `case_sensitive` |
| 目录范围 | 递归子目录，但原地剪掉 `.git`、`__pycache__`、`_output`、`node_modules`、`检索输出缓存` 与指定输出目录 |
| 文件过滤 | 扩展名白名单默认 `.txt/.md/.csv/.log`（忽略大小写），单文件默认不超过 2 MB（教学演示用 64 KB） |
| 编码策略 | 先 `utf-8-sig`（通吃普通 UTF-8 和带 BOM 的 UTF-8）→ 再 `gbk`；仍失败记 `UnicodeDecodeError` 进错误桶 |
| 只读铁律 | **绝不修改、移动或删除任何被扫描的原文件**；测试全部在临时目录隔离运行 |
| 数量守恒 | ① `walk_files = skipped_ext + skipped_size + candidates`；② `candidates = ok_files + error_files` |
| 输出 | 明细 CSV（Excel 兼容、防公式注入）+ 汇总 Markdown（命中排行 + 错误清单） |

## 四、核心原理（一）：目录剪枝与扫描漏斗

![第51课 文件批量处理与内容检索工具 概念图解（2/6）](/images/lessons/python-algorithm/51-02.webp)

### 1. `os.walk` 是怎么干活的

`os.walk(root)` 是一个生成器（边走边吐结果，不用一次把所有目录名装进内存）。每次循环交出三样东西：

- `dirpath`：当前这一层文件夹的路径；
- `dirnames`：当前这一层**子文件夹名字**的列表；
- `filenames`：当前这一层**普通文件名字**的列表。

**关键机制（本课最容易踩的坑）**：`os.walk` 接下来要不要钻进某个子文件夹，看的是它自己手里那份 `dirnames` 列表。所以：

- 错：`dirnames = [d for d in dirnames if d != ".git"]` —— 这只是把外层变量名贴到新列表上，生成器手里的旧列表没动，照样进 `.git`（实测错版照样扫出 `.git/内部记录.txt`）。
- 对：`dirnames[:] = [d for d in dirnames if d != ".git"]` —— `[:] =` 是**原地替换原列表里的内容**，生成器看到的还是同一个列表，内容却已经删掉了 `.git`，于是真的不往下走。

### 2. 扫描漏斗：先粗筛，再精筛

漏斗从上到下三层过滤，每一层都有明确去处，绝不含糊：

```text
不剪枝遍历全部文件（演示沙箱 12 个）
   │  ① 原地剪掉 .git / _output / 检索输出缓存（这 3 个目录里的文件根本不计入）
   ▼
剪枝后见到文件 walk_files = 9
   ├─ skipped_ext = 2     （扩展名不在白名单：扫描件.pdf、旧说明.docx —— 没打开！）
   ├─ skipped_size = 1    （超过 64 KB 上限：超大流水.log —— 没读正文！）
   └─ candidates = 6      （进入候选名单，排序后返回）
```

为什么一定要做 `skipped_ext` 和 `skipped_size` 统计？因为它回答了一个老板常问的问题：「我明明有 9 个文件，你咋只搜了 6 个？」——有账本就有答案：2 个不是文本格式，1 个超大小保护上限，剩下 6 个全搜了。

## 五、核心原理（二）：多编码容错与 BOM 陷阱

![第51课 文件批量处理与内容检索工具 概念图解（3/6）](/images/lessons/python-algorithm/51-03.webp)

### 1. BOM 是什么，为什么让首行位置偏 1

- **术语解释**：BOM（Byte Order Mark，字节顺序标记）是有些文本文件在**最开头**偷偷写下的几个不可见标记字节，用来声明「我是 UTF-8 编码」。文件用记事本「另存为 UTF-8」时经常会带上它。
- **它解决什么问题**：本来是为了告诉阅读器编码格式；副作用是——如果阅读器不专门处理它，这个标记会被当成一个**看不见的普通字符** `﻿` 混进正文。
- **本课实测证据**：同一行 `草莓奶盖 晚市售罄……`，用 `encoding="utf-8"` 读，「草莓奶盖」的列号被算成 **2**（因为第 1 列被隐形的 `﻿` 占了）；用 `encoding="utf-8-sig"` 读，列号恢复为 **1**。

`utf-8-sig` 的好处是**双向兼容**：有 BOM 就剥掉，没有 BOM 就按普通 UTF-8 正常读。所以默认解码器直接用它，而不是用 `utf-8`。

### 2. 编码回退链 + 失败桶：不追求「万能解码」，追求「诚实记录」

中文 Windows 机器上还会遇到 GBK 文件（GBK 是中文国家标准的双字节编码，记事本「ANSI」选项在中文系统里存的就是 GBK）。我们的回退策略：

1. 先试 `utf-8-sig`，`readlines()` 全部读完无异常 → 返回 `(编码名, 行列表)`；
2. 若中途抛 `UnicodeDecodeError`，关闭文件，改试 `gbk`；
3. `gbk` 也解不开（例如二进制损坏字节）→ 抛出最后一次异常，由外层 `search_files` 捕获 `(UnicodeDecodeError, OSError)`（`OSError` 连权限拒绝、文件被占用等系统错误一起兜住），记进 `errors` 列表，**继续下一个文件**。

**为什么不用 `errors="ignore"` 强行忽略坏字节？**
`ignore` 会**悄悄丢掉看不懂的字节**，不报任何错。假如一行价格原本是 `12.50`，中间一个坏字节被吞掉后变成 `125.0`，或者关键词刚好缺了半个字导致「明明有却搜不到（假 0 命中）」——账对不上你还不知道。工程铁律：**宁可显式记进失败桶让人看到，也不静默篡改数据。**

## 六、核心原理（三）：检索匹配、明细上限与字面量边界

### 1. 字面量模式 vs 正则模式

- **字面量（literal，默认）**：你输入什么字，就找什么字。关键词 `"1.5"` 里的点号就是一个小数点。用内置 `str.find` 定位即可，找不到返回 `-1`，找到返回下标 `pos`（从 0 数），换算成人类看的列号就是 `pos + 1`。
- **正则（regex）**：关键词被当成「匹配规则表达式」。正则里 `.` 表示**任意一个字符**，所以 `"1.5"` 能匹配 `"125"`（1 和 5 中间夹个 2）！
- **桥梁工具 `re.escape`**：如果既想用正则引擎，又要把关键词当纯文字，先用 `re.escape(kw)` 把 `.`、`(`、`+` 等特殊字符自动加上反斜杠转义。

**为什么不自己写循环逐字比对？** 第 41 课学过朴素匹配和 KMP；Python 内置的 `str.find` / `in` 底层是高度优化的 C 语言实现（Two-Way 算法），比你在 Python 层写 for 循环快得多。工程上「会选内置工具」比「重复造轮子」更重要。

### 2. OR、AND 与大小写开关

- `mode="any"`（OR）：这一行只要命中 `found` 列表非空就算命中。
- `mode="all"`（AND）：`len(found) == len(关键词列表)` 才算命中（例如要求同一行既出现「草莓奶盖」又出现「退款」）。
- 大小写：不区分大小写时，关键词在构造匹配器时统一 `.lower()` **一次**，每行文本也只 `.lower()` **一次**，避免在循环里反复处理关键词。正则模式则传 `re.IGNORECASE` 标志。

### 3. 明细上限与真实计数分离（防止结果表撑爆）

假设某个日志里同一个词出现了 100 万行，如果把 100 万行预览全存进列表再写进 CSV，Excel 根本打不开（Excel 单表上限约 104 万行）。所以加一道闸 `max_records_per_file`（单文件最多记多少条明细）：

- `match_lines`：**真实命中行数**，每命中一行就 `+1`，绝不被上限截断；
- `recorded`：**实际写入明细的条数**，达到上限后不再追加明细，但仍继续扫描完本文件把 `match_lines` 数准。

实测 `max_records_per_file=1` 时，4 个有命中的文件各记 1 条明细（共 4 条），但真实总命中行数依然如实汇报为 7。

## 七、核心原理（四）：流式内存、CSV 导出与项目结构

![第51课 文件批量处理与内容检索工具 概念图解（4/6）](/images/lessons/python-algorithm/51-04.webp)

### 1. 为什么逐行读比 `readlines()` 省几百倍内存

第 48 课已学过流式思想，本课用 `tracemalloc`（标准库内存跟踪器，统计 Python 对象分配峰值）实测了一个 8.47 MB、12 万行的日志文件：

- 整读 `readlines()` 再统计：不仅文件本身的字符要存成 12 万个字符串对象，还要一个能装 12 万个指针的列表，外加每个字符串对象自身的管理开销——实测峰值内存 **21,197,454 B（约 20.2 MB）**。
- 流式 `for line in f:` 读到一行判一行、判完即扔：内存里只有文件缓冲和当前这一行——实测峰值内存仅 **50,802 B（约 49.6 KB）**，**省了约 417.3 倍**，而命中行数两者一模一样（都是 120,000）。

> 注：本项目的 `read_text_lines` 在已通过 `max_bytes`（默认 2 MB）大小闸门的候选文件上用 `readlines()` 是为了教学代码简短清晰（单文件已被限制在几 MB 内）；第 4 段用独立大文件实测专门演示「如果放开大小限制、不剪枝，流式能救你多少内存」。

### 2. CSV 导出的三件套（少一件都出问题）

1. **`encoding="utf-8-sig"`**：写出时自动在文件头加 3 个字节 `EF BB BF`（BOM）。Windows 中文版 Excel 双击打开 CSV 时默认按 GBK 猜编码，看到 BOM 才知道「这是 UTF-8」，中文不乱码（本课实测读文件前 3 字节等于 `b"\xef\xbb\xbf"` 为 `True`）。
2. **`newline=""`**：打开文件时按 CSV 模块要求传 `newline=""`，由 `csv.writer` 自己控制换行符，避免 Windows 下每两行之间多出一个空白行。
3. **防公式注入 `safe_cell`**：如果导出的文本预览以 `=`、`+`、`-`、`@` 开头（例如本课样本里的 `=HYPERLINK("http://bad.example") ...`），Excel 会把它当成**公式或外部链接**执行！`safe_cell` 检测到这四个首字符就前置一个单引号 `'` 变成普通文本（实测 CSV 里变成 `'=HYPERLINK...`）。

### 3. 工程目录结构（接口契约清晰）

```text
项目目录/
├── file_search_tool/                  # 多模块工程包（全部标准库）
│   ├── __init__.py                    # 包入口，统一导出主要函数
│   ├── scanner.py                     # scan_files 剪枝漏斗 + read_text_lines 编码回退
│   ├── searcher.py                    # make_line_matcher + search_files 逐行检索
│   ├── exporter.py                    # write_hits_csv + write_summary_md + safe_cell
│   ├── main.py                        # run_pipeline 串流水线 + 命令行入口
│   └── test_file_search.py            # unittest 5 个测试用例（临时目录隔离）
└── 第51课_演示数据/                    # 本课自动生成的固定样本沙箱（7 类文件情形）
第51课_文件批量处理与内容检索工具.py   # 6 段教学主脚本（实跑退出码 0）
                     # CSV、检索汇总 md、项目文档 md、HTML 邮件版
```

每个模块接口契约统一：输入什么、返回什么、是否改动原数据（全部只读，不改原文件也不改调用方列表）、复杂度多少。模块拆好以后，`main.py` 只是把 `scan_files → search_files → write_hits_csv / write_summary_md` 串起来。

## 八、Python 代码实现（多模块项目核心源码）

下面贴出工程包里三个核心模块的完整源码（与磁盘上实际运行文件一字不差）。主教学脚本 `第51课_文件批量处理与内容检索工具.py`（共 325 行）与完整单元测试文件位置见文末。

### 1. 扫描与编码回退模块 `scanner.py`

```python
"""目录扫描与稳健解码模块（接口契约：只读原文件、绝不修改原数据）。"""
import os

DEFAULT_EXTS = (".txt", ".md", ".csv", ".log")
DEFAULT_IGNORE_DIRS = (".git", "__pycache__", "_output", "node_modules", "检索输出缓存")
DEFAULT_MAX_BYTES = 2 * 1024 * 1024  # 默认单文件 2 MB 上限，防超大日志撑爆内存


def scan_files(root, exts=DEFAULT_EXTS, max_bytes=DEFAULT_MAX_BYTES,
               ignore_dirs=DEFAULT_IGNORE_DIRS, extra_exclude_abs=()):
    """扫描候选文件并统计漏斗。

    返回 (files, stats)：
    - files：按相对路径排序后的绝对路径列表（保证每次运行顺序一致）
    - stats：walk_files（剪枝后目录里见到的文件总数）= skipped_ext + skipped_size + candidates
             另记录 pruned_dirs（被原地剪枝跳过、未进入的目录名列表，排序）
    """
    if not os.path.isdir(root):
        raise ValueError("扫描根目录不存在或不是文件夹: %s" % root)
    ext_set = {e.lower() for e in exts}
    ignore_set = set(ignore_dirs)
    exclude_norm = {os.path.normcase(os.path.abspath(p)) for p in extra_exclude_abs}

    files = []
    walk_files = 0
    skipped_ext = 0
    skipped_size = 0
    pruned_dirs = []

    for dirpath, dirnames, filenames in os.walk(root):
        # 原地切片剪枝：必须改 dirnames 原列表内容，os.walk 才会真的不进入这些子目录
        keep = []
        for d in sorted(dirnames):
            full_d = os.path.join(dirpath, d)
            if d in ignore_set or os.path.normcase(os.path.abspath(full_d)) in exclude_norm:
                pruned_dirs.append(d)
            else:
                keep.append(d)
        dirnames[:] = keep

        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if not os.path.isfile(full):
                continue
            walk_files += 1
            ext = os.path.splitext(name)[1].lower()
            if ext not in ext_set:
                skipped_ext += 1
                continue
            if os.path.getsize(full) > max_bytes:
                skipped_size += 1
                continue
            files.append(full)

    # 统一按正斜杠相对路径排序，跨平台结果一致
    files.sort(key=lambda p: os.path.relpath(p, root).replace("\\", "/"))
    stats = {
        "walk_files": walk_files,
        "skipped_ext": skipped_ext,
        "skipped_size": skipped_size,
        "candidates": len(files),
        "pruned_dirs": sorted(pruned_dirs),
    }
    assert walk_files == skipped_ext + skipped_size + stats["candidates"], "扫描漏斗不守恒"
    return files, stats


def _read_all_with(path, encoding):
    with open(path, "r", encoding=encoding, newline="") as f:
        return f.readlines()


def read_text_lines(path, encodings=("utf-8-sig", "gbk")):
    """按编码回退链读取文本行，返回 (实际使用的编码名, 行列表)。

    utf-8-sig：同时兼容普通 UTF-8 与带 BOM 的 UTF-8（自动剥掉文件头 BOM，首行列号不偏移）。
    gbk：兼容 Windows 中文系统常见的 ANSI/GBK 文本文件。
    两种编码都解不开时抛出最后一次 UnicodeDecodeError，交由上层记入失败桶继续扫描。
    """
    last_err = None
    for enc in encodings:
        try:
            return enc, _read_all_with(path, enc)
        except UnicodeDecodeError as e:
            last_err = e
    raise last_err

```

### 2. 检索模块 `searcher.py`

```python
"""内容检索模块：字面量/正则、OR/AND、大小写开关、逐行扫描与明细上限保护。"""
import os
import re

from .scanner import read_text_lines


def make_line_matcher(keywords, mode="any", use_regex=False, case_sensitive=False):
    """构造单行匹配函数 match_line(line) -> (命中关键词列表, 首个命中1起始列号)。"""
    cleaned = [k for k in keywords if k and k.strip()]
    if not cleaned:
        raise ValueError("keywords 不能为空：至少要给一个非空关键词")
    if mode not in ("any", "all"):
        raise ValueError("mode 只能是 'any'（任一命中）或 'all'（全部命中）")

    flags = 0 if case_sensitive else re.IGNORECASE
    if use_regex:
        compiled = [(k, re.compile(k, flags)) for k in cleaned]
    else:
        compiled = [(k, k if case_sensitive else k.lower()) for k in cleaned]

    def match_line(line):
        text = line if (case_sensitive or use_regex) else line.lower()
        found = []
        first_col = 0
        for raw_k, needle in compiled:
            if use_regex:
                m = needle.search(text)
                pos = m.start() if m else -1
            else:
                pos = text.find(needle)
            if pos >= 0:
                found.append(raw_k)
                if first_col == 0 or pos + 1 < first_col:
                    first_col = pos + 1  # 转成人类习惯的 1 起始列号
        ok = len(found) == len(compiled) if mode == "all" else len(found) > 0
        return (found, first_col) if ok else ([], 0)

    return match_line


def search_files(root, files, keywords, mode="any", use_regex=False,
                 case_sensitive=False, preview_len=60, max_records_per_file=200):
    """对候选文件逐个检索（单趟完成，坏文件记入 errors 不中断）。

    返回 (hits, file_reports, errors)：
    - hits：命中的明细记录列表（受单文件 max_records_per_file 上限保护，防 CSV 爆炸）
    - file_reports：每个成功读取文件的汇总 dict（match_lines 是真实命中行数，不受明细上限影响）
    - errors：读取失败列表 [(相对路径, 错误类型名, 错误简述)]
    """
    matcher = make_line_matcher(keywords, mode, use_regex, case_sensitive)
    hits = []
    file_reports = []
    errors = []

    for path in files:
        rel = os.path.relpath(path, root).replace("\\", "/")
        try:
            enc, lines = read_text_lines(path)
        except (UnicodeDecodeError, OSError) as e:
            errors.append((rel, type(e).__name__, str(e).splitlines()[0][:80]))
            continue

        size = os.path.getsize(path)
        match_lines = 0
        recorded = 0
        for lineno, line in enumerate(lines, 1):
            found, col = matcher(line.rstrip("\r\n"))
            if not found:
                continue
            match_lines += 1
            if recorded < max_records_per_file:
                hits.append({
                    "relpath": rel,
                    "line_no": lineno,
                    "col": col,
                    "keywords": "/".join(found),
                    "preview": line.strip()[:preview_len],
                    "encoding": enc,
                })
                recorded += 1

        file_reports.append({
            "relpath": rel,
            "encoding": enc,
            "lines": len(lines),
            "match_lines": match_lines,
            "recorded": recorded,
            "size": size,
        })

    assert len(files) == len(file_reports) + len(errors), "读取漏斗不守恒：候选数 != 成功数 + 失败数"
    return hits, file_reports, errors

```

### 3. 导出模块 `exporter.py` 与流水线 `main.py` 中的 `run_pipeline`

```python
"""结果导出模块：Excel 兼容 CSV（utf-8-sig + newline='' + 防公式注入）与汇总报告。"""
import csv
import os


def safe_cell(text):
    """防止 CSV 被 Excel 当公式执行：以 = + - @ 开头的文本前置单引号转义。"""
    s = str(text)
    if s and s[0] in ("=", "+", "-", "@"):
        return "'" + s
    return s


def write_hits_csv(hits, csv_path):
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["文件相对路径", "行号", "列号", "命中关键词", "命中行预览"])
        for h in hits:
            writer.writerow([
                safe_cell(h["relpath"]),
                h["line_no"],
                h["col"],
                safe_cell(h["keywords"]),
                safe_cell(h["preview"]),
            ])
    return os.path.getsize(csv_path)


def write_summary_md(summary, md_path):
    os.makedirs(os.path.dirname(os.path.abspath(md_path)), exist_ok=True)
    lines = [
        "# 第 51 课 文件检索汇总报告",
        "",
        "- 检索关键词：" + "、".join(summary["keywords"]) + "（模式：" + summary["mode"] + "）",
        "- 剪枝后见到文件：%d；跳过非白名单扩展名：%d；跳过超大文件：%d；候选文件：%d"
        % (summary["walk_files"], summary["skipped_ext"], summary["skipped_size"], summary["candidates"]),
        "- 成功读取：%d；读取失败跳过：%d；扫描总字节：%d" % (summary["ok_files"], summary["error_files"], summary["scanned_bytes"]),
        "- 总命中行数：%d；导出明细条数：%d" % (summary["total_match_lines"], summary["exported_hits"]),
        "",
        "## 命中文件排行（按命中行数降序）",
        "",
        "| 文件相对路径 | 编码 | 总行数 | 命中行数 | 导出明细 |",
        "|---|---|---:|---:|---:|",
    ]
    ranked = sorted(summary["file_reports"], key=lambda r: (-r["match_lines"], r["relpath"]))
    for r in ranked:
        if r["match_lines"] > 0:
            lines.append("| %s | %s | %d | %d | %d |" % (r["relpath"], r["encoding"], r["lines"], r["match_lines"], r["recorded"]))
    if summary["errors"]:
        lines += ["", "## 读取失败（已跳过未中断）", ""]
        for rel, typ, msg in summary["errors"]:
            lines.append("- `%s`：%s（%s）" % (rel, typ, msg))
    text = "\n".join(lines) + "\n"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(text)
    return os.path.getsize(md_path)

```

```python
def run_pipeline(root, keywords, out_dir, mode="any", use_regex=False,
                 case_sensitive=False, exts=(".txt", ".md", ".csv", ".log"),
                 max_bytes=2 * 1024 * 1024, max_records_per_file=200, tag=""):
    """完整流水线，返回汇总 dict（便于单元测试断言与调用方复核）。"""
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, "第51课_检索结果%s.csv" % tag)
    md_path = os.path.join(out_dir, "第51课_检索汇总%s.md" % tag)

    # extra_exclude_abs 把本次输出目录排除在外，防止「搜到自己上次导出的 CSV」自污染
    files, scan_stats = scan_files(root, exts=exts, max_bytes=max_bytes, extra_exclude_abs=[out_dir])
    hits, file_reports, errors = search_files(
        root, files, keywords, mode=mode, use_regex=use_regex,
        case_sensitive=case_sensitive, max_records_per_file=max_records_per_file,
    )
    csv_bytes = write_hits_csv(hits, csv_path)
    summary = {
        "root": root,
        "keywords": list(keywords),
        "mode": mode,
        "walk_files": scan_stats["walk_files"],
        "skipped_ext": scan_stats["skipped_ext"],
        "skipped_size": scan_stats["skipped_size"],
        "pruned_dirs": scan_stats["pruned_dirs"],
        "candidates": scan_stats["candidates"],
        "ok_files": len(file_reports),
        "error_files": len(errors),
        "scanned_bytes": sum(r["size"] for r in file_reports),
        "total_match_lines": sum(r["match_lines"] for r in file_reports),
        "exported_hits": len(hits),
        "file_reports": file_reports,
        "errors": errors,
        "csv_path": csv_path,
        "csv_bytes": csv_bytes,
        "md_path": md_path,
    }
    summary["md_bytes"] = write_summary_md(summary, md_path)
    return summary
```

## 九、逐段代码解析（主教学脚本 6 段）

主脚本 `第51课_文件批量处理与内容检索工具.py`（本页底部下载卡片可下载） 分 6 段，每段解决一个问题：

| 段 | 这一步解决什么问题 | 新增或改动了什么 | 肉眼可见的验证点（实测） |
|---|---|---|---|
| 第 1 段 | 证明「剪枝真的少看文件」+ 漏斗守恒 | `build_demo_dataset()` 建 7 类样本沙箱；不剪枝遍历 vs 剪枝漏斗对照 | 不剪枝 12 → 剪枝后 9；漏斗 `9 = 2 + 1 + 6`；剪枝目录 3 个 |
| 第 2 段 | 看清 BOM 偏移与多编码容错 | `utf-8` vs `utf-8-sig` 首行列号对比；6 个候选逐个 `read_text_lines` | 列号 2 vs 1；GBK 盘点表读出 `gbk` 3 行；坏档进失败桶，`6 = 5 + 1` |
| 第 3 段 | 把「找得到」细分成行列号与模式 | OR / AND / 明细上限=1 / `1.5` 三种搜法对比 | OR 7 行、AND 1 行；上限=1 时明细 4 但真值仍 7；`1.5` 字面量 1 行 vs 裸正则 2 行 |
| 第 4 段 | 用数字证明流式和剪枝值得做 | `tracemalloc` 测 8.47MB 大文件 + `timeit` 测 240 文件两种读法 | 峰值内存 21,197,454 B vs 50,802 B（省 417.3 倍）；先筛后读快 5.96 倍（耗时随机器波动） |
| 第 5 段 | 走完整项目流水线并验收导出物 | 调 `run_pipeline` 写 CSV 和汇总 md，读回 CSV 检查 BOM、公式注入与行数 | 候选 6 成功 5 失败 1，命中 7 导出 7；CSV 775 B 带 BOM，含表头 8 行；报告 902 B |
| 第 6 段 | 亲手触发 3 个典型错误并验证正解 | 无 try 硬读 GBK / 裸正则 `1.5` / `dns=[...]` 重新赋值 | 抓到 `UnicodeDecodeError` 原文；裸正则误报 True；错版剪枝扫进 `.git`；三条正解 assert 全过 |

## 十、复杂度分析（时间 + 空间，理论与实测结合）

设：目录项总数为 `D`，候选文件数为 `n`，候选文件总字节数为 `B`，单文件最大行字节数为 `L`，关键词个数为 `K`，单文件明细上限为 `M`。

| 环节 | 时间复杂度 | 空间复杂度（额外） | 说明 |
|---|---|---|---|
| `os.walk` + 原地剪枝 + 排序 | 遍历目录项 O(D)；单层排序 O(d log d)，整体近似 O(D log D) 上界，通常接近 O(D) | O(目录深度 + 单层文件名数) | 剪枝直接让整棵子树的 D 不再产生 |
| 扩展名与大小预筛 | O(n_seen)（只调 `splitext` 和 `getsize`，不读文件正文） | O(1) 每次判断 | 文件元数据读取远比正文便宜，但海量小文件在慢硬盘上 `getsize` 也是系统调用 |
| 编码读取 `read_text_lines` | 正常 O(b_file) 一遍读完；极端全回退失败最多读 2 遍仍是 O(b_file) | O(b_file)（当前候选文件行列表，已被 `max_bytes` 闸住上限） | 若取消大小闸、改纯生成器逐行 yield，空间可降到 O(L) |
| 逐行匹配 `search_files` | 字面量每行对 K 个关键词各找一次：约 O(K·B)（K 很小如 2—5 时可视为常数因子）；正则最坏取决于模式回溯 | O(总记录明细数) ≤ O(n·M)，每文件最多 M 条 | 命中行计数本身 O(1) 额外空间，不受 M 影响 |
| CSV 导出 | O(导出明细条数 × 预览长度) | O(1)（`csv.writer` 一行一行写，不攒整表字符串） | 配 `newline=""` 逐行写盘 |

**理论 vs 实测的区别**（承接第四阶段）：剪枝把候选字节数 B 减小了，理论复杂度形式没变（还是 O(K·B)），但实际读盘字节从「200 个 `.log` + 40 个 `.txt`」降成「只有 40 个 `.txt`」，I/O 时间实测快了约 6 倍——这就是「理论复杂度描述增长趋势，实际常数和 I/O 决定真实快慢」。

## 十一、运行结果

![第51课 文件批量处理与内容检索工具 概念图解（6/6）](/images/lessons/python-algorithm/51-06.webp)

运行命令：

```bash
python 第51课_文件批量处理与内容检索工具.py
```

Python 3.13.14 环境一次完整实跑退出码为 `0`，真实输出如下（与课程文档逐字一致；第 4 段耗时属于单次实测，重跑会有波动）：

```text
========== 第 1 段：目录遍历剪枝与扫描漏斗 ==========
不剪枝遍历文件总数: 12
原地剪枝目录: ['.git', '_output', '检索输出缓存']
剪枝后见到文件 walk_files = 9
漏斗: walk_files(9) = skipped_ext(2) + skipped_size(1) + candidates(6)
候选文件(6): ['根目录待办.txt', '门店交接/2026-12-24_早班.txt', '门店交接/2026-12-25_晚班.txt', '门店交接/2026-12-26_盘点.txt', '门店交接/坏档.txt', '门店交接/报价备忘.md']

========== 第 2 段：编码回退、BOM 与容错读取 ==========
同一行用 utf-8 读首词列号: 2 | 用 utf-8-sig 读首词列号: 1
读取成功 根目录待办.txt                    编码=utf-8-sig 行数=2
读取成功 门店交接/2026-12-24_早班.txt       编码=utf-8-sig 行数=4
读取成功 门店交接/2026-12-25_晚班.txt       编码=utf-8-sig 行数=3
读取成功 门店交接/2026-12-26_盘点.txt       编码=gbk       行数=3
读取失败 门店交接/坏档.txt                  异常=UnicodeDecodeError（已记入失败桶，继续下一文件）
读取成功 门店交接/报价备忘.md                 编码=utf-8-sig 行数=4
读取守恒: 候选 6 = 成功 5 + 失败 1

========== 第 3 段：多模式内容检索与命中统计 ==========
OR 模式 [草莓奶盖 / 退款]: 成功文件 5 失败 1 | 命中文件 4 个 | 总命中行 7 | 导出明细 7
  门店交接/2026-12-24_早班.txt 行2 列7 [草莓奶盖] 09:15 草莓奶盖 卖出 12 杯，原料剩余 3 盒
  门店交接/2026-12-24_早班.txt 行3 列11 [草莓奶盖/退款] 11:40 顾客反馈草莓奶盖偏甜，已登记退款 1 笔
  门店交接/2026-12-25_晚班.txt 行1 列1 [草莓奶盖] 草莓奶盖 晚市售罄，补货 2 盒
  门店交接/2026-12-25_晚班.txt 行3 列7 [草莓奶盖] 20:05 草莓奶盖 试饮反馈良好
  门店交接/2026-12-26_盘点.txt 行2 列1 [草莓奶盖] 草莓奶盖 原料盘点差异 2 盒，原因待查
  门店交接/报价备忘.md 行2 列1 [草莓奶盖] 草莓奶盖 标准杯 16 元
  门店交接/报价备忘.md 行3 列34 [草莓奶盖] =HYPERLINK("http://bad.example") 草莓奶盖 测试行
AND 模式 [草莓奶盖 & 退款] 命中行: 1
明细上限=1: 真实总命中行 7 vs 实际记录明细 4
关键词 1.5 搜 ['应收 125 元', '应收 1.5 元'] -> 字面量 1 行 | 裸正则 2 行(误中125) | re.escape 1 行

========== 第 4 段：流式逐行内存与白名单剪枝实测 ==========
大文件 8.47 MB / 120000 行: 整读 readlines 命中 120000 峰值 21197454 B vs 流式逐行命中 120000 峰值 50802 B (省 417.3 倍)
240文件(200 log+40 txt) 读盘耗时(单次实测有波动): 先读后筛 0.01774s vs 先筛后读 0.00298s (快 5.96 倍)

========== 第 5 段：项目流水线导出与 Excel 兼容检查 ==========
流水线: 候选 6 成功 5 失败 1 命中行 7 导出 7
  排行: 门店交接/2026-12-24_早班.txt (utf-8-sig) 命中 2/4 行
  排行: 门店交接/2026-12-25_晚班.txt (utf-8-sig) 命中 2/3 行
  排行: 门店交接/报价备忘.md (utf-8-sig) 命中 2/4 行
  排行: 门店交接/2026-12-26_盘点.txt (gbk) 命中 1/3 行
错误桶: [('门店交接/坏档.txt', 'UnicodeDecodeError')]
CSV 大小 775 B | 带UTF-8 BOM头: True | 报告大小 902 B
公式注入防护生效(含 '=HYPERLINK): True
CSV 读回行数(含表头): 8
  CSV行: ['文件相对路径', '行号', '列号', '命中关键词', '命中行预览']
  CSV行: ['门店交接/2026-12-24_早班.txt', '2', '7', '草莓奶盖', '09:15 草莓奶盖 卖出 12 杯，原料剩余 3 盒']
  CSV行: ['门店交接/2026-12-24_早班.txt', '3', '11', '草莓奶盖/退款', '11:40 顾客反馈草莓奶盖偏甜，已登记退款 1 笔']
safe_cell 对 '=1+1' 与 '正常' 的处理: "'=1+1" '正常'
报告相对位置: 第51课_检索汇总.md
CSV 相对位置: 第51课_检索结果.csv（随程序自动生成）

========== 第 6 段：三错误实测与正解防线 ==========
错误1(崩溃) 中断时已尝试打开第 4/6 个文件 | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xd4 in position 2: invalid continuation byte
  正解1: 编码回退链读出 gbk 编码 3 行，坏档进 errors 不中断
错误2(静默) 关键词 '1.5' 搜 '应收 125 元' -> 裸正则误报: True | 字面量模式: False
错误3(静默) 剪枝写 dns=[...] 仍扫到 .git 文件 ['.git/内部记录.txt'] | 原地切片 dns[:]=... 扫到 .git 文件 []

三正解断言全部通过：多编码容错读取 / 字面量不转义不误报 / 原地切片剪枝真生效。

【全部 6 段运行完成，退出码 0】
```

配套单元测试运行命令（在工作区根目录执行）：

```bash
python -m unittest file_search_tool.test_file_search -v  # 在工程包所在目录运行
```

单元测试实测结果（5 个用例全部通过，退出码 `0`）：

```text
Ran 5 tests in 0.034s

OK
```

## 十二、常见错误与解决方法（含本课真实踩坑记录）

![第51课 文件批量处理与内容检索工具 概念图解（5/6）](/images/lessons/python-algorithm/51-05.webp)

| 错误 / 现象 | 报错或后果 | 原因 | 正确做法 |
|---|---|---|---|
| 把 GBK 文件硬按 UTF-8 读且不加 try | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xd4 in position 2...`（`0xd4` 正是汉字「月」在 GBK 里的首字节，前面两个 ASCII 字符 `1`、`2` 占了位置 0、1，所以它报在 position 2） | 没做编码回退也没兜异常，第 4 个文件处整批中断 | 用 `utf-8-sig → gbk` 回退链，捕获 `(UnicodeDecodeError, OSError)` 记 `errors` 继续 |
| 首行开头明明有词，列号却大 1 或行首匹配失败 | 列号 2 而不是 1，`line.startswith("草莓")` 返回 False | UTF-8 BOM 被 `utf-8` 解码成了不可见字符 `﻿` | 统一用 `utf-8-sig` 解码自动剥 BOM |
| `dirnames = [d for d ...]` 后 `.git` 还是被搜了 | 退出码 0 不报错，但结果混入 `.git/内部记录.txt` | 重新赋值局部变量没改生成器手里的原列表 | 原地切片 `dirnames[:] = [...]` |
| 关键词 `1.5` 搜出了 `125` | 静默假阳性，命中数虚增 | 把用户字面关键词直接当正则用，`.` 匹配任意字符 | 默认字面量模式 `str.find`；正则模式配 `re.escape`（除非用户明确要正则语法） |
| 输出 CSV 放在被搜索目录里，第二次跑结果越来越多 | 静默自我污染：本课测试实测 3 行正确结果，没隔离输出目录时误搜上次 CSV 涨到 6 行 | 工具把自己的输出当成了输入素材 | 输出目录放搜索根之外，或用 `extra_exclude_abs` / 忽略目录名排除，并支持 `max_records_per_file` |
| CSV 用 Excel 打开中文变乱码 / 行间多一空行 / 弹出安全警告 | 乱码、空行、`=HYPERLINK` 被执行 | 没写 BOM、漏 `newline=""`、未处理 `=+-@` 开头文本 | `utf-8-sig` + `newline=""` + `safe_cell` 前置单引号 |
| 空关键词列表传进来不报错，结果每行都「命中」或逻辑混乱 | 全库文件全部误命中 | 空条件在数学上恒真，但不是用户想要的 | 入口防御 `if not cleaned: raise ValueError(...)`（单测第 5 用例已验证） |
| 直接 `errors="ignore"` 图省事 | 不报错但悄悄漏词或改数字（假 0 命中） | 坏字节被无声吞掉 | 显式记错误桶，报告里列出哪些文件没读成 |

## 十三、实际应用场景

1. **办公文档线索排查**：在几百份会议纪要 `.md`、`.txt` 里找同时出现「供应商」和「违约」的段落，导出 CSV 给法务。
2. **门店交接与盘点核查**：本课主线场景——按商品名与异常词（退款、差异、报废）做交叉检索，CSV 直接做周会表格。
3. **程序报错日志定位**：在开发目录里搜 `Traceback` 或错误码（注意用 `re.escape` 处理方括号，或勾字面量模式），跳过 `.git` 和虚拟环境目录。
4. **代码仓库文本引用查找**：找某个配置字符串出现在哪些 `.py`/`.md` 文件第几行（排除 `node_modules`、`__pycache__`）。
5. **合规与敏感词自查**：检查对外材料里是否残留内部代号；靠「守恒账本 + 错误桶清单」向主管证明「哪些查了、哪些没读成」，而不是含糊说「我都看过了」。

## 十四、本课重点回顾

1. **先剪枝后开文件**：`os.walk` 改子目录列表必须原地切片 `dirnames[:] = ...`；扩展名白名单和大小上限在打开文件之前生效。
2. **两个守恒对账闸**：扫描漏斗 `walk_files = skipped_ext + skipped_size + candidates`；读取漏斗 `candidates = ok_files + error_files`。任何文件「神秘消失」都会被断言抓出来。
3. **编码三句话**：默认 `utf-8-sig`（顺带剥 BOM 防列号偏移）→ 回退 `gbk` → 解不开进 `errors`；默认不用 `errors="ignore"` 骗自己。
4. **检索三口径**：字面量默认（正则用 `re.escape`）；`match_lines` 记真实命中行数、`recorded` 受明细上限约束；列号给人看用 1 起始（`pos + 1`）。
5. **导出三件套**：`utf-8-sig` 防 Excel 乱码、`newline=""` 防空行、`safe_cell` 防公式注入；输出目录绝不留在未排除的搜索范围内。

## 十五、课后练习（建议先独立写 20—30 分钟再看答案）

1. **手算漏斗**：某文件夹剪枝后见到文件 20 个，其中 `.pdf` 有 5 个（非白名单），超大文件有 2 个（与 `.pdf` 不重复），候选文件里最后有 1 个坏编码读失败。问：`candidates` 是几个？成功读取几个？两个守恒等式分别是什么数字？
2. **改大小写开关重跑**：把主脚本第 5 段检索关键词改成 `["草莓", "奶盖"]`、`mode="all"`（拆成两个词，但要求同一行都有），预测命中行数会怎么变？改代码实跑验证你的预测。
3. **揪出剪枝假动作**：下面这段代码为什么拦不住 `.git`？请只改一行修好它。
   ```python
   for dp, dns, fns in os.walk(root):
       dns = [d for d in dns if d not in ignore]
       # ... 处理 fns
   ```
4. **给工具加一个「排除关键词」功能**：在 `searcher.py` 的 `search_files` 中增加可选参数 `exclude=None`（例如 `["测试"]`），要求「命中了主关键词、但同一行也含排除关键词的行，不算命中」。写出核心判断改动，并推想本课样本里哪一行会被过滤掉。
5. **自测 3 道判断题**（对 / 错）：
   - ① `errors="ignore"` 只要程序没崩，搜索结果就和正常文件一样可信。
   - ② `max_records_per_file` 只限制写进 CSV 的明细条数，不应该影响 `match_lines` 真实命中行计数。
   - ③ 只要 CSV 放在被搜索文件夹外面，就绝对不需要 `extra_exclude_abs` 或忽略目录机制。

<details>
<summary>点击查看课后练习参考答案</summary>
1. candidates = 20 - 5 - 2 = 13；成功读取 = 13 - 1 = 12。扫描守恒：20 = 5 + 2 + 13；读取守恒：13 = 12 + 1。
2. 「草莓」和「奶盖」在同一行紧邻出现才算 all 命中。本课 7 个 OR 命中行里，每一行都同时含有连在一起的「草莓奶盖」四个字，因此拆成两个词后 AND 仍命中全部 7 行。可以再改一个反例词如「草莓」「盘亏」验证 AND 变少。
3. 错在 dns = [...] 只是把外层变量指向新列表，os.walk 内部原列表未变。改一行即可：dns[:] = [d for d in dns if d not in ignore]。
4. 在 searcher.py 里把 exclude 编译成小写子串元组（或复用 make_line_matcher 做排除匹配），在 if not found: continue 之后加一行：若 exclude_matcher(line)[0] 非空则 continue。本课样本 `=HYPERLINK(...) 草莓奶盖 测试行` 这行含「测试」，设 exclude=["测试"] 后该行被过滤，OR 总命中行会从 7 降为 6，导出明细同步变 6。
5. ① 错：ignore 会静默吞字节，可能造成假 0 命中或数字错位。② 对：统计真值与展示条数必须分开。③ 错（前提不严谨）：即使主输出在根外，被搜索目录里若已有旧导出目录、缓存目录（如本课的「检索输出缓存」）仍可能被搜进去，所以仍要靠忽略目录与路径排除机制兜底。
</details>

## 十六、下一课预告

**第 52 课：日志分析与统计工具**（第五阶段 · 综合实战项目第 2 课）。本课解决了「哪些文件、哪些行提到了什么词」，下一课把单行文本拆成结构化字段（时间戳、级别 INFO/ERROR、来源 IP、耗时毫秒），用正则分组提取、字典/Counter 聚合与时间分桶，产出错误率趋势、TopN 慢接口排行和异常时段报告。
