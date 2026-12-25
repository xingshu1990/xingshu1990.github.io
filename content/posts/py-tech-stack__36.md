---
title: "第36课｜把项目打成可独立分发的包：工程化收官"
url: "/py-tech-stack/36/"
slug: "36"
date: 2026-12-18T00:00:09+08:00
description: "本课定位：Python 工程化④（收官）。上一课我们把散装脚本收进了 assistant34 包，还写了交付三件套、能 pip install -e .——但那只是「在你家厨房里能开火」。这一课把整间厨房装进集装箱：27…"
categories:
  - Python技术栈
tags:
  - 分发
  - Python技术栈
lesson: 36
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `交付数据36.json`、`词向量23.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第36课｜把项目打成可独立分发的包：工程化收官](/images/lessons/py-tech-stack/36.png)

---

> 本课定位：Python 工程化④（收官）。上一课我们把散装脚本收进了 `assistant34` 包，还写了交付三件套、能 `pip install -e .`——但那只是「在你家厨房里能开火」。这一课把整间厨房装进集装箱：**27 个老模块搬进 `legacy/`、17 个数据文件搬进 `assets/`、删掉 `sys.path` 桥接、配上 `package-data`，让 `pip install .` 在全新隔离 venv 里装得上、跑得通、75 个测试全绿、wheel 里每一件行李都在装箱单 `RECORD` 上。**

- 上一课结束时：`shop-assistant 2.1.0`，69 个测试，只支持可编辑安装（`-e`）
- 这一课结束时：`shop-assistant 2.2.0`，75 个测试，`pip install .` 与 `pip install -e .` 都可用，wheel 156,203 字节 / 68 个条目
- 行为要求：**一字不改**。第 32 课的 19 条消息回归必须仍然 19/19 逐字相同

---

## 一、生活化引入：能开火的厨房，不等于能寄走的厨房

你开了家小馆子，菜做得不错。

第 33 课，你把「点菜 → 做菜 → 端菜」的流程理顺了（服务层 + HTTP 门面）。
第 34 课，你把散落在桌上的锅碗瓢盆收进一个工具箱，贴上标签 `assistant34`（包化 + 62 个测试）。
第 35 课，你在门口挂了招牌、写了菜单和说明书，还办了张「本店员工证」（`pyproject.toml` + 命令行入口 + `pip install -e .`）。

但有一件事没做成：**把整间厨房寄到别的城市**。

第 35 课实测就撞了墙：用 `pip install .`（不加 `-e`）装出来的包，一离开你的 `code/` 目录就报错：

```text
ModuleNotFoundError: No module named 'day30_data'
```

为什么？因为你的「招牌和菜单」寄走了，可**食材和半成品还在你家冰箱里**：
- 27 个第 16~32 课的老模块（`day16_clean.py`、`day30_data.py`、`day31_agent.py`……）还躺在 `code/` 下；
- 4 项数据文件（`停用词.txt`、`留言/`、`标注留言.csv`、`团长留言80.csv`）也还躺在 `code/` 下；
- 第 35 课在 `__init__.py` 里偷偷补了一段「把 `code/` 加进 `sys.path`」的桥接——那相当于在菜单背面写「请到我家厨房取食材」。可编辑安装（`-e`）时「我家」就是你的 `code/`，所以能跑；一旦 `pip install .` 把包复制进 `site-packages`，「我家」变成了别人的机房，桥接指向的 `code/` 根本不在那里。

这一课要做的，就是**把冰箱里的东西一件不落搬进集装箱，再让集装箱自己带着说明书**：

| 比喻 | 对应技术物 | 本课动作 |
|---|---|---|
| 招牌、菜单、说明书 | `pyproject.toml` / `README.md` / `requirements.txt` | 第 35 课已有，本课补 `package-data` |
| 锅碗瓢盆（你自己的菜谱） | `assistant34/` 里的 11 个包内模块 | 改导入路径、加 `resources.py`、删桥接 |
| 老菜谱（前 16 课攒下的半成品） | 27 个 `dayNN_*.py` 老模块 | 搬进 `assistant34/legacy/`，54 行导入改相对导入 |
| 食材（调料、腌好的肉） | 4 项数据文件 + 首页 HTML | 搬进 `assistant34/assets/`，用 `importlib.resources` 定位 |
| 装箱单 | wheel 里的 `RECORD` | 每个文件一行：路径 + sha256 + 字节数，本课逐条核对 |

> 一句话：**editable 安装是「指针」，wheel 安装是「拷贝」；指针能指回你家，拷贝只能靠自己带齐行李。**

---

## 二、先看现场：v2.1.0 到底缺了什么

不靠猜，直接看第 35 课的 wheel 里装了什么。用 `day36_wheel_inspect.py` 的对比结果（后面第十步会完整跑）：

| 项目 | 2.1.0（第 35 课） | 2.2.0（本课） |
|---|---|---|
| wheel 条目数 | 21 | 68 |
| wheel 整包字节 | 49,196 | 156,203 |
| wheel 内 `legacy` 老模块 | 0 | 28 个 `.py`（27 模块 + `__init__.py`） |
| wheel 内 `assets` 数据文件 | 0 | 17 |
| `pip install .` 在隔离 venv | 失败：`ModuleNotFoundError: No module named 'day30_data'` | 成功：`Successfully installed shop-assistant-2.2.0` |
| 无关目录 `import assistant34` | `ModuleNotFoundError` | 版本 `2.2.0`，路径在 `site-packages` |

再看错误链的第一环。`assistant34/router.py` 第 22 行原来写的是：

```python
import day30_data as D30
from day18_data import tokenize18
```

`pip install .` 之后，包被复制到 `.venv36/Lib/site-packages/assistant34/`，`router.py` 照旧执行 `import day30_data`，Python 去 `sys.path` 里找顶层模块 `day30_data.py`——`site-packages/` 里没有，`code/` 又不在 `sys.path` 里 → 报错。**导入一个模块，先看它在不在「搜索路径」上；包里的相对导入（`from . import x`）只在包内部找，不依赖 `sys.path`。**

---

## 三、本课 8 个核心概念（先翻译成大白话）

| 概念 | 英语 | 大白话 | 解决什么问题 |
|---|---|---|---|
| 依赖闭包 | dependency closure | 你直接用的 11 个是「直接朋友」，朋友还有朋友……全部加起来 27 个 | 搬家不能只搬直接朋友，否则朋友的朋友找不到就 `ImportError` |
| 相对导入 | relative [import](/py-tech-stack/12-import/) | `from . import day30_data`：点号 = 「就在我这个文件夹里找」 | 包被装到任何地方，都能在包内部找到同伴 |
| 子包 | subpackage | 包里的文件夹再带一个 `__init__.py`，就是「包中包」 | 把 27 个老模块收进 `assistant34/legacy/`，不污染顶层命名空间 |
| 包数据 | package data | 代码之外的 `.txt` / `.csv` / `.html`，也是包的一部分 | 数据文件跟着 wheel 一起走，装到哪都在 |
| 包内定位 | `importlib.resources.files()` | 不问「我在哪个盘」，只问「我自己这个包里有什么」 | 替代 `os.path.join(HERE, ...)` 和「往上两级找项目根」 |
| 可编辑 vs 普通安装 | editable vs regular install | `-e` 是指针（改源码立刻生效）；`.` 是拷贝（独立但改源码不生效） | 交付给别人要用拷贝；自己开发用指针 |
| 装箱单 | `RECORD` | wheel 里的清单：每个文件的 sha256 + 字节数 | pip 按它安装/卸载；核对它就知道有没有漏装 |
| 安装态测试 | installed-mode test | 同一套测试，在源码树读 `pyproject.toml`，装好后读 `importlib.metadata` | 证明「装出来的包」和「源码树里的包」一样健康 |

另外两个必须会的词：

- **`package-data`**：`pyproject.toml` 里的一段配置，告诉[打包](/py-tech-stack/08-def/)工人「除了 `.py`，这些数据文件也要塞进 wheel」。不写它，setuptools 默认只收 `.py`。
- **`SemVer`（语义化版本）**：`主.次.修`。本课 `2.1.0 → 2.2.0` 只动「次」，因为只是新增了「可独立安装」的能力，旧接口一个没破坏。

---

## 四、构建顺序路线表（跟着做，每步都有肉眼可见的验证点）

| 步 | 解决什么 | 新增 / 改动 | 验证点 | 预计分钟 |
|---|---|---|---|---|
| 1 | 先亲眼看到旧版怎么挂 | 新建 `.venv36`，装 2.1.0 旧轮子，从无关目录 import | 退出码 1，报 `ModuleNotFoundError: No module named 'day30_data'` | 10 |
| 2 | 算清要搬多少箱子 | 新写 `day36_scan_closure.py`（AST 扫描 + BFS） | 直接依赖 11 个 → 闭包 27 个；运行时数据 4 项 | 15 |
| 3 | 把 27 个老模块搬进包并改相对导入 | 新写 `day36_migrate.py` → 生成 `assistant34/legacy/` | 27 个文件、54 行导入改写、5 处数据路径改写 | 20 |
| 4 | 把数据搬进包并统一入口 | 复制到 `assistant34/assets/`；新写 `resources.py` | `asset_path("停用词.txt")` 指向包内；`STOPWORDS` 124 个 | 15 |
| 5 | 改 3 个门面 + 删桥接 + 升版本 | `router.py` / `task.py` / `feedback.py` / `__init__.py` | `__init__.py` 里 0 行 `sys.path`；版本 2.2.0 | 10 |
| 6 | 拔掉藏在代码里的「项目根」假设 | `config.py` 默认路径、`assistant.py` 输出目录 | 默认首页指向 `assets/day33_page.html` 且存在；[日志](/py-tech-stack/33/)写运行目录 | 15 |
| 7 | 让打包工人把数据带上；升级/新增测试 | `pyproject.toml` 加 `packages` 与 `package-data`；改 `test_delivery.py` / `test_regression.py`；新增 `test_packaging.py` | 源码树 75 个测试全绿；`test_packaging` 6 个全绿 | 20 |
| 8 | 在源码树验收 | 跑全量测试 | `Ran 75 tests in 2.817s` / `OK` | 5 |
| 9 | 在全新隔离 venv 验收「能独立安装」 | 新写 `day36_venv_check.py` | `Successfully installed shop-assistant-2.2.0`；无关目录 `-I` 跑通 75 测试；`shop-assistant.exe --version` → `assistant34 2.2.0` | 20 |
| 10 | 产真 wheel 并核对装箱单 | 新写 `day36_wheel_inspect.py`；`pip wheel . --no-deps -w dist` | 68 条目；17 assets；28 legacy；RECORD 哈希 67/67 通过 | 15 |
| 11 | 前后对照、手算、复现 10 个坑、自检 | 新写 `day36_compare.py` / `day36_handcalc.py` / `day36_errors.py` / `day36_check.py` / `_hw36_check.py` | 自检 70/70；作业复核 22/22 | 25 |

合计约 170 分钟。赶时间就先做 1→2→3→4→5→7→8→9，这 8 步能跑通「装得上」；第 6、10、11 步是把它做成「经得起查」。

---

## 五、第 1 步：在全新隔离 venv 里复现旧版故障（约 10 分钟）

**这一步解决什么问题**：不靠嘴说「旧版不行」，而是在一个干净环境里让它真挂一次，把报错原文留作证据。

**新增或改动什么**：不改任何代码，只新建隔离虚拟环境 `.venv36`，先把第 35 课打好的旧轮子 `dist/shop_assistant-2.1.0-py3-none-any.whl` 装进去。

为什么强调「隔离」：主环境 `code/` 里装的是可编辑版，而且当前目录就是 `code/`——老模块、数据文件、`pyproject.toml` 全在旁边，在主环境测「能不能独立运行」等于在自家厨房里问「外卖能不能送到」：自欺欺人。

执行三步（Windows，[Git](/py-tech-stack/42-git/) Bash 写法）：

```bash
# ① 新建空 venv（里面只有 pip，没有 code/ 在 sys.path 里）
python -m venv .venv36

# ② 装旧版 2.1.0 轮子
.venv36/Scripts/python.exe -m pip install dist/shop_assistant-2.1.0-py3-none-any.whl

# ③ 切到一个「无关目录」，用 -I 隔离模式 import（-I = 不认 PYTHONPATH、不把当前目录放进 sys.path）
cd /c/Users/Administrator/AppData/Local/Temp/_venv36_run
"C:/.../code/.venv36/Scripts/python.exe" -I -c "import assistant34; print(assistant34.__version__)"
```

**验证点**：看到退出码 1 与这条报错（真实输出）：

```text
Traceback (most recent call last):
  File "...\code\.venv36\Lib\site-packages\assistant34\__init__.py", line 38, in <module>
    from .service import ChatService, ServiceError
  ...
  File "...\code\.venv36\Lib\site-packages\assistant34\router.py", line 22, in <module>
    import day30_data as D30
ModuleNotFoundError: No module named 'day30_data'
```

看懂这条堆栈的顺序：`__init__` → `service` → `assistant` → `router` → `day30_data`。**包自己的 11 个文件都装进去了，挂在第一行「找外人」的地方。** 后面的 `day36_venv_check.py` 会把这条报错自动抓下来写进 `交付数据36.json`，自检脚本会核对它。

---

## 六、第 2 步：用 AST 算清要搬多少箱子——依赖闭包（约 15 分钟）

**这一步解决什么问题**：进度里写着「把 10 个老模块搬进包」，但那是人眼数的直接依赖。直接依赖 10 个（运行时）＋ 1 个测试用的 `day32_assistant` ＝ 11 个；而每个老模块又 import 别的老模块（`day20_data` 要 `day17_data` / `day17_tfidf` / `day19_data`，`day30_data` 要 `day29_dialog`，`day29_dialog` 要 `day28_qa` 和 `day24_data`……）。**搬家要搬的是闭包，不是直接朋友。**

**新增或改动什么**：新增 `code/day36_scan_closure.py`。核心思路三步：

1. 用标准库 `ast` 把包内每个 `.py` 的 `import` 语句解析出来（不用正则硬猜，`ast` 能分清 `import x`、`from x import y`、`from . import z`）；
2. 绝对导入里，只要顶层名字在 `code/` 下有同名 `.py`（如 `day30_data.py`），就算一个「包外本地依赖」；
3. 从这些依赖出发做广度优先搜索（BFS）：把每个模块的依赖也展开、去重，直到没有新模块 → 得到传递闭包。

脚本还顺手扫出「运行时读取的数据文件」：老模块里两种写法——`path or os.path.join(HERE, "停用词.txt")` 和 `NOTE_DIR / CORPUS = os.path.join(HERE, "xxx")`——把它们跟其他「`__main__` 演示写输出」的 `HERE` 拼接区分开。

### 完整代码：`code/day36_scan_closure.py`

```python
# -*- coding: utf-8 -*-
"""
day36_scan_closure.py —— 搬家前先算清要搬多少箱子：依赖闭包扫描器

为什么需要它：
    进度里写着「把 10 个老模块搬进包」，但那是人工数的「直接朋友」。
    一个模块 import 了另一个模块，另一个又 import 了第三个……
    真正要搬的是「朋友的朋友的朋友」——这就叫【依赖闭包】。
    靠眼睛数必漏；用 ast 模块把 import 语句解析出来，再一层层 BFS 展开，才算得准。

它做什么：
    ① 扫描 assistant34/ 下所有 .py（不含 __pycache__）
    ② 找出包内文件里「绝对导入」了哪些顶层名字（如 import day30_data）
    ③ 只要这个名字在 code/ 下有同名 .py，就算一个「包外本地依赖」
    ④ 从这些依赖出发做广度优先搜索（BFS），把它们的依赖也展开 → 传递闭包
    ⑤ 扫出闭包里「运行时读取」的数据文件（os.path.join(HERE, ...) 的常量）

用法：
    python day36_scan_closure.py

输出：
    搬家前（第 35 课刚结束的状态）：直接依赖 11 个 → 闭包 27 个 → 数据 4 项
    搬家后（第 36 课完成的状态）：包外本地依赖 0 个 → legacy 27 个模块 + assets 资产
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
PKG_NAME = "assistant34"


def package_py_files(pkg_dir):
    """列出包内所有 .py 文件（跳过 __pycache__），返回绝对路径列表。"""
    out = []
    for root, dirs, files in os.walk(pkg_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]      # 缓存目录不算源码
        for f in sorted(files):
            if f.endswith(".py"):
                out.append(os.path.join(root, f))
    return sorted(out)


def local_module_path(name):
    """顶层名字 name 如果在 code/ 下有 name.py，就返回路径；否则 None。"""
    p = os.path.join(HERE, name + ".py")
    return p if os.path.isfile(p) else None


def parse_imports(path):
    """
    用 ast 解析一个 .py 文件里的所有 import 语句。
    返回 (相对导入列表, 绝对导入的顶层名列表)。
    例：from .legacy import day30_data as D30  → 相对导入 ['.legacy']
        import day30_data as D30              → 绝对导入 ['day30_data']
        from day18_data import tokenize18     → 绝对导入 ['day18_data']
    """
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src, filename=path)
    rel, abs_top = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                abs_top.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                rel.append("." * node.level + (node.module or ""))
            elif node.module:
                abs_top.append(node.module.split(".")[0])
    return rel, abs_top


# ---------- 数据文件：两种「运行时读取」写法 ----------
# 写法 A：path = path or os.path.join(HERE, "停用词.txt")
PAT_A = re.compile(r'path\s+or\s+os\.path\.join\(HERE,\s*"([^"]+)"\)')
# 写法 B：NOTE_DIR = os.path.join(HERE, "留言") / CORPUS = os.path.join(HERE, "标注留言.csv")
PAT_B = re.compile(r'^(NOTE_DIR|CORPUS)\s*=\s*os\.path\.join\(HERE,\s*"([^"]+)"\)', re.M)
# 其他 HERE 拼接（多半是 __main__ 演示里写输出文件，不参与运行时读取）
PAT_ANY = re.compile(r'os\.path\.join\(HERE,\s*"([^"]+)"\)')


def scan_runtime_assets(mod_paths):
    """从闭包模块源码里找运行时读取的数据文件，返回去重后的资产名列表。"""
    found = []
    for p in mod_paths:
        src = open(p, encoding="utf-8").read()
        for m in PAT_A.finditer(src):
            found.append(m.group(1))
        for m in PAT_B.finditer(src):
            found.append(m.group(2))
    uniq = []
    for x in found:
        if x not in uniq:
            uniq.append(x)
    return uniq


def scan_other_here_refs(mod_paths):
    """找出「不是运行时读取」的 HERE 拼接，返回 [(模块, 文件名), ...]。"""
    out = []
    for p in mod_paths:
        src = open(p, encoding="utf-8").read()
        runtime = set(m.group(1) for m in PAT_A.finditer(src))
        runtime |= set(m.group(2) for m in PAT_B.finditer(src))
        for m in PAT_ANY.finditer(src):
            name = m.group(1)
            if name not in runtime:
                out.append((os.path.basename(p), name))
    return out


def asset_size(name):
    """文件返回字节数；目录返回 (文件数, 总字节)。"""
    p = os.path.join(HERE, name)
    if os.path.isfile(p):
        return os.path.getsize(p)
    n = total = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            n += 1
            total += os.path.getsize(os.path.join(root, f))
    return n, total


def compute_closure():
    """
    算出 assistant34 的包外本地依赖闭包。
    返回 (包内 .py 列表, 直接依赖字典 {模块: [谁 import 了它]}, 闭包字典 {模块: [它依赖的本地模块]})。
    day36_migrate.py 直接调用本函数，保证「扫描器」和「搬家脚本」用的是同一套算法。
    """
    pkg_files = package_py_files(PKG)

    # 直接依赖：包内文件的绝对导入里，能在 code/ 找到同名 .py 的
    direct = {}
    for p in pkg_files:
        _rel, abs_top = parse_imports(p)
        rel_pkg = os.path.relpath(p, HERE).replace("\\", "/")
        for name in abs_top:
            if name == PKG_NAME:
                continue
            if local_module_path(name):
                direct.setdefault(name, []).append(rel_pkg)

    # 传递闭包：从直接依赖出发 BFS，把「朋友的朋友」全部展开
    closure = {}
    queue = sorted(direct)
    while queue:
        name = queue.pop(0)
        if name in closure:
            continue
        path = local_module_path(name)
        _rel, abs_top = parse_imports(path)
        deps = []
        for x in abs_top:
            if x != PKG_NAME and local_module_path(x):
                deps.append(x)
                if x not in closure and x not in queue:
                    queue.append(x)
        closure[name] = sorted(set(deps))
    return pkg_files, direct, closure


def main():
    pkg_files, direct, closure = compute_closure()
    print("一、包内源码（%s/ 下所有 .py，共 %d 个）" % (PKG_NAME, len(pkg_files)))
    for p in pkg_files:
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        print("   %-42s %6d 字节" % (rel, os.path.getsize(p)))
    print()

    print("二、直接依赖的包外老模块（%d 个）" % len(direct))
    for name in sorted(direct):
        print("   %-16s ← %s" % (name, "、".join(sorted(set(direct[name])))))
    print()

    print("三、传递闭包（朋友的朋友全算上，共 %d 个模块）" % len(closure))
    total_bytes = 0
    for name in sorted(closure):
        p = local_module_path(name)
        size = os.path.getsize(p)
        total_bytes += size
        print("   %-16s %6d 字节  ← 依赖：%s" % (
            name, size, "、".join(closure[name]) if closure[name] else "（无本地依赖）"))
    print("   合计 %d 个模块 / %d 字节" % (len(closure), total_bytes))
    print()

    # ---- ④ 运行时读取的数据文件 ----
    mod_paths = [local_module_path(n) for n in sorted(closure)]
    assets = scan_runtime_assets(mod_paths)
    print("四、运行时读取的数据文件（%d 项）" % len(assets))
    for name in assets:
        sz = asset_size(name)
        if isinstance(sz, tuple):
            print("   %-14s 目录：%d 个文件 / %d 字节" % (name, sz[0], sz[1]))
        else:
            print("   %-14s 文件：%d 字节" % (name, sz))
    print()

    others = scan_other_here_refs(mod_paths)
    print("五、其他 HERE 拼接（%d 处，全部是 __main__ 演示写输出，不参与运行时读取）" % len(others))
    for mod, name in others:
        print("   %-18s → %s" % (mod, name))
    print()

    print("六、结论")
    if closure:
        print("   直接依赖 %d 个，但真实闭包是 %d 个模块 + %d 项数据文件。" % (len(direct), len(closure), len(assets)))
        print("   只搬「10 个直接朋友」会漏掉 %d 个，装到别的机器上照样 ImportError。" % (len(closure) - len(direct)))
    else:
        legacy_dir = os.path.join(PKG, "legacy")
        assets_dir = os.path.join(PKG, "assets")
        legacy_py = sorted(f for f in os.listdir(legacy_dir)
                           if f.endswith(".py") and f != "__init__.py") if os.path.isdir(legacy_dir) else []
        n_assets = sum(len(fs) for _r, _d, fs in os.walk(assets_dir)) if os.path.isdir(assets_dir) else 0
        print("   包外本地依赖：0 个（包外老模块已全部搬进包内）")
        print("   包内 legacy 模块：%d 个；包内 assets 文件：%d 个" % (len(legacy_py), n_assets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 搬家前运行（真实输出）

命令：`python day36_scan_closure.py`（输出同时存到 `lessons/_out36_scan_before.txt`）

```text
一、包内源码（assistant34/ 下所有 .py，共 16 个）
   assistant34/__init__.py                      2386 字节
   assistant34/__main__.py                      2474 字节
   assistant34/assistant.py                    10115 字节
   assistant34/config.py                        7912 字节
   assistant34/data.py                          8600 字节
   assistant34/feedback.py                      7739 字节
   assistant34/router.py                        9024 字节
   assistant34/server.py                       10863 字节
   assistant34/service.py                       6566 字节
   assistant34/task.py                          3327 字节
   assistant34/tests/__init__.py                 104 字节
   assistant34/tests/test_config.py             6065 字节
   assistant34/tests/test_delivery.py           4496 字节
   assistant34/tests/test_http.py              14055 字节
   assistant34/tests/test_regression.py         3981 字节
   assistant34/tests/test_service.py            9365 字节

二、直接依赖的包外老模块（11 个）
   day17_data       ← assistant34/feedback.py
   day17_tfidf      ← assistant34/feedback.py
   day18_data       ← assistant34/feedback.py、assistant34/router.py
   day18_predict    ← assistant34/feedback.py
   day18_train      ← assistant34/feedback.py
   day20_cluster    ← assistant34/feedback.py
   day20_data       ← assistant34/feedback.py
   day30_data       ← assistant34/router.py
   day31_agent      ← assistant34/task.py
   day31_data       ← assistant34/task.py
   day32_assistant  ← assistant34/tests/test_regression.py

三、传递闭包（朋友的朋友全算上，共 27 个模块）
   day16_clean        4643 字节  ← 依赖：（无本地依赖）
   day17_data         2553 字节  ← 依赖：day16_clean
   day17_tfidf        6042 字节  ← 依赖：day17_data
   day18_data         3762 字节  ← 依赖：day16_clean
   day18_predict      7130 字节  ← 依赖：day18_data、day18_train
   day18_train        6046 字节  ← 依赖：day18_data
   day19_data         1987 字节  ← 依赖：day18_data
   day20_cluster      7766 字节  ← 依赖：day20_data
   day20_data         3746 字节  ← 依赖：day17_data、day17_tfidf、day19_data
   day21_data         7077 字节  ← 依赖：day16_clean、day18_data
   day22_data         5304 字节  ← 依赖：day21_data
   day22_proj         8209 字节  ← 依赖：day22_data
   day23_data        10901 字节  ← 依赖：day21_data、day22_data、day22_proj
   day23_train        8057 字节  ← 依赖：day23_data
   day24_data        10484 字节  ← 依赖：day18_data、day21_data、day23_data、day23_train
   day28_qa          15188 字节  ← 依赖：day22_data、day24_data
   day29_dialog      16598 字节  ← 依赖：day24_data、day28_qa
   day30_data        22683 字节  ← 依赖：day29_dialog
   day30_tools        6734 字节  ← 依赖：day30_data
   day31_agent        6920 字节  ← 依赖：day30_tools、day31_data、day31_planner
   day31_data         5158 字节  ← 依赖：day30_data
   day31_planner      5565 字节  ← 依赖：day30_data、day31_data
   day32_assistant    9739 字节  ← 依赖：day32_data、day32_feedback、day32_router、day32_task
   day32_data         8405 字节  ← 依赖：（无本地依赖）
   day32_feedback     7578 字节  ← 依赖：day17_data、day17_tfidf、day18_data、day18_predict、day18_train、day20_cluster、day20_data、day32_data
   day32_router       8815 字节  ← 依赖：day18_data、day30_data、day32_data
   day32_task         3245 字节  ← 依赖：day31_agent、day31_data、day32_data、day32_router
   合计 27 个模块 / 210335 字节

四、运行时读取的数据文件（4 项）
   停用词.txt        文件：718 字节
   留言             目录：13 个文件 / 828 字节
   标注留言.csv       文件：2623 字节
   团长留言80.csv     文件：3822 字节

五、其他 HERE 拼接（7 处，全部是 __main__ 演示写输出，不参与运行时读取）
   day17_tfidf.py     → TFIDF表.csv
   day17_tfidf.py     → TFIDF报告.md
   day18_predict.py   → 分类明细.csv
   day18_predict.py   → 情感分类报告.md
   day23_train.py     → 词向量23.json
   day32_assistant.py → 助手记录.json
   day32_assistant.py → 助手报告.md

六、结论
   直接依赖 11 个，但真实闭包是 27 个模块 + 4 项数据文件。
   只搬「10 个直接朋友」会漏掉 16 个，装到别的机器上照样 ImportError。
```

### 怎么读这份输出

| 段落 | 数字 | 含义 |
|---|---|---|
| 一、包内源码 | 16 个 `.py` | 第 35 课的包：10 个包模块（`__init__` / `__main__` / 8 个业务模块）+ tests 6 个（`tests/__init__.py` + 5 个测试文件） |
| 二、直接依赖 | 11 个 | feedback 7 个、router 2 个（其中 `day18_data` 与 feedback 重复）、task 2 个、test_regression 1 个（`day32_assistant`） |
| 三、传递闭包 | **27 个 / 210,335 字节** | 朋友的朋友：从 `day16_clean` 一路连到 `day32_*` |
| 四、运行时数据 | **4 项** | `停用词.txt`（718 字节）、`留言/`（13 个文件 828 字节，12 条 `.txt` + 1 个 `说明.md`）、`标注留言.csv`（2,623 字节）、`团长留言80.csv`（3,822 字节） |
| 五、其他 `HERE` 拼接 | 7 处 | `TFIDF表.csv` / `TFIDF报告.md` / `分类明细.csv` / `情感分类报告.md` / `词向量23.json` / `助手记录.json` / `助手报告.md`——全是 `__main__` 演示或写文件用的，**运行时不需要** |
| 六、结论 | 11 vs 27 | 只搬 11 个会漏 16 个，占闭包的 59.3% |

> 记住：**依赖闭包（dependency closure）= 从入口出发，沿着 import 箭头能走到的全部模块。** 写搬家脚本前先用程序算一遍，别靠眼睛数——眼睛会漏掉「朋友的朋友」。

---

## 七、第 3 步：搬家脚本——27 个模块进 `legacy/`，54 行导入改相对（约 20 分钟）

**这一步解决什么问题**：27 个模块躺在 `code/` 顶层，装进 wheel 后没人能 `import day30_data`。要把它们变成包的一部分，必须同时做两件事：**搬位置**（放进 `assistant34/legacy/`）和**改称呼**（文件里的 `import day30_data` 改成 `from . import day30_data`）。

**新增或改动什么**：新增 `code/day36_migrate.py`。它不手工复制，而是调 `day36_scan_closure.compute_closure()` 拿到同一份闭包清单，然后：

- 复制 27 个 `.py` 到 `assistant34/legacy/`；
- 两条正则改写导入（保留缩进、`as` 别名、行尾注释）：
  - `import day30_data as D30` → `from . import day30_data as D30`
  - `from day18_data import tokenize18` → `from .day18_data import tokenize18`
- 5 个读数据的模块里，把 `os.path.join(HERE, "停用词.txt")` 这类写法改成 `asset_path("停用词.txt")`，并在 `HERE = ...` 之前插入 `from ..resources import asset_path`（`..` 表示「上两级包」：`legacy` → `assistant34`）；
- 写 `assistant34/legacy/__init__.py`，只列 `LEGACY_MODULES` 清单、**不预加载**（谁用谁 import，避免一 `import assistant34` 就把 27 个模块全拉进来）；
- 把 4 项数据复制到 `assistant34/assets/`。

注意：原始顶层文件 `code/day16_clean.py` 等**一个都不删**——它们是前 16 课的文物，别的作业复核脚本还在用。搬进 `legacy/` 的是副本。

### 完整代码：`code/day36_migrate.py`

```python
# -*- coding: utf-8 -*-
"""
day36_migrate.py —— 把「朋友的朋友」整批搬进包：老模块 + 数据文件的搬家脚本

它做四件事（全部可重复执行，重复跑结果一样）：
    ① 调 day36_scan_closure.compute_closure() 算出真实闭包（27 个模块）
    ② 把这 27 个 .py 复制进 assistant34/legacy/，并把文件里的绝对导入改成相对导入：
           import day30_data as D30          →  from . import day30_data as D30
           from day18_data import tokenize18 →  from .day18_data import tokenize18
       为什么必须改：装进 site-packages 后，code/ 不在 sys.path 里，
       `import day30_data` 会去找顶层模块（找不到）；改成相对导入后只在 legacy 子包内部找。
    ③ 把 4 项运行时数据复制进 assistant34/assets/（停用词.txt / 留言/ / 标注留言.csv / 团长留言80.csv）
    ④ 把 legacy 里 5 个读数据的模块从「按 __file__ 找同级目录」改成「按 resources.asset_path 找包内资产」
       （day16_clean / day17_data / day18_data / day19_data / day21_data）

它不改的东西（留给手工改，课文里逐处展示）：
    assistant34/__init__.py（删 sys.path 桥接、升版本号）
    assistant34/router.py / task.py / feedback.py（3 个门面改导入路径）
    assistant34/tests/test_regression.py（旧版对照改成 legacy 里的那一份）

用法：
    python day36_migrate.py
"""
import os
import re
import shutil
import sys

import day36_scan_closure as S

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
LEGACY = os.path.join(PKG, "legacy")
ASSETS = os.path.join(PKG, "assets")

# 绝对导入 → 相对导入 的两条正则（保留缩进、别名与行尾注释）
RE_IMPORT_AS = re.compile(r'^(\s*)import (day\d+_\w+)(\s+as\s+\w+)?(\s*#.*)?$')
RE_FROM = re.compile(r'^(\s*)from (day\d+_\w+) import (.*)$')


def rewrite_imports(text):
    """把文本里的 `import dayNN_x` / `from dayNN_x import ...` 改成相对导入，返回 (新文本, 改了几行)。"""
    out, changed = [], 0
    for line in text.split("\n"):
        m = RE_IMPORT_AS.match(line)
        if m:
            indent, mod, alias, comment = m.groups()
            out.append("%sfrom . import %s%s%s" % (indent, mod, alias or "", comment or ""))
            changed += 1
            continue
        m = RE_FROM.match(line)
        if m:
            indent, mod, rest = m.groups()
            out.append("%sfrom .%s import %s" % (indent, mod, rest))
            changed += 1
            continue
        out.append(line)
    return "\n".join(out), changed


def rewrite_asset_paths(text, assets):
    """把 `os.path.join(HERE, "停用词.txt")` 这类运行时数据路径改成 `asset_path("停用词.txt")`。"""
    changed = 0
    for name in assets:
        old = 'os.path.join(HERE, "%s")' % name
        new = 'asset_path("%s")' % name
        if old in text:
            changed += text.count(old)
            text = text.replace(old, new)
    if changed and "from ..resources import asset_path" not in text:
        # 插在 HERE = os.path.dirname(...) 这一行之前，保证在用到 asset_path 之前已导入
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("HERE = os.path.dirname"):
                lines.insert(i, "from ..resources import asset_path   # 第 36 课：数据已搬进 assistant34/assets/")
                break
        else:
            raise RuntimeError("找不到 HERE = os.path.dirname 这一行，无法插入 asset_path 导入")
        text = "\n".join(lines)
    return text, changed


def main():
    _pkg_files, _direct, closure = S.compute_closure()
    if not closure:
        print("闭包为空：包内已经没有包外本地依赖（可能已经搬过家了）")
        return 0
    modules = sorted(closure)
    print("一、闭包扫描：要搬 %d 个模块" % len(modules))

    os.makedirs(LEGACY, exist_ok=True)
    os.makedirs(ASSETS, exist_ok=True)

    # ---------- ② 复制模块 + 改导入 ----------
    total_import_lines = 0
    total_asset_refs = 0
    assets = S.scan_runtime_assets([S.local_module_path(m) for m in modules])
    print("二、复制进 assistant34/legacy/ 并改写导入")
    for name in modules:
        src = S.local_module_path(name)
        raw = open(src, encoding="utf-8").read()
        new_text, n_imp = rewrite_imports(raw)
        new_text, n_asset = rewrite_asset_paths(new_text, assets)
        dst = os.path.join(LEGACY, name + ".py")
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
        total_import_lines += n_imp
        total_asset_refs += n_asset
        extra = "，数据路径 %d 处" % n_asset if n_asset else ""
        print("   %-16s %6d 字节  改写导入 %d 行%s" % (name + ".py", os.path.getsize(dst), n_imp, extra))
    print("   合计：%d 个模块，改写导入 %d 行，数据路径 %d 处" % (len(modules), total_import_lines, total_asset_refs))
    print()

    # ---------- legacy 子包的 __init__.py ----------
    init_lines = [
        "# -*- coding: utf-8 -*-",
        '"""',
        "assistant34.legacy —— 第 36 课从项目根 code/ 搬进来的 %d 个老模块" % len(modules),
        "",
        "它们原来是第 16~32 课的顶层脚本（day16_clean.py ... day32_assistant.py），",
        "现在住进包里的子包：导入路径从 `import day30_data` 变成",
        "`from assistant34.legacy import day30_data`（包内部用相对导入 `from . import day30_data`）。",
        "",
        "这里故意不写任何 import：",
        "    ① 谁用谁自己 import，避免一 import assistant34 就把 27 个模块全拉进来；",
        "    ② day16_clean 在 import 时就会读 停用词.txt，保持按需加载更干净。",
        '"""',
        "",
        "LEGACY_MODULES = [",
    ]
    for name in modules:
        init_lines.append('    "%s",' % name)
    init_lines.append("]")
    init_lines.append("")
    with open(os.path.join(LEGACY, "__init__.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(init_lines))
    print("三、写入 assistant34/legacy/__init__.py（列出 %d 个模块名，不预加载）" % len(modules))
    print()

    # ---------- ③ 复制数据文件 ----------
    print("四、复制运行时数据到 assistant34/assets/")
    for name in assets:
        src = os.path.join(HERE, name)
        dst = os.path.join(ASSETS, name)
        if os.path.isdir(src):
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            n = sum(len(fs) for _r, _d, fs in os.walk(dst))
            size = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(dst) for f in fs)
            print("   %-14s 目录 → 复制 %d 个文件 / %d 字节" % (name + "/", n, size))
        else:
            shutil.copy2(src, dst)
            print("   %-14s 文件 → %d 字节" % (name, os.path.getsize(dst)))
    print()
    print("五、搬家完成：legacy %d 个模块 + assets %d 项" % (len(modules), len(assets)))
    print("   下一步（手工）：删 __init__.py 的 sys.path 桥接 → 改 router/task/feedback 的导入 → 改测试 → 配 package-data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 运行搬家脚本（真实输出）

命令：`python day36_migrate.py`（输出存到 `lessons/_out36_migrate.txt`）

```text
一、闭包扫描：要搬 27 个模块
二、复制进 assistant34/legacy/ 并改写导入
   day16_clean.py     4723 字节  改写导入 0 行，数据路径 1 处
   day17_data.py      2634 字节  改写导入 1 行，数据路径 1 处
   day17_tfidf.py     5896 字节  改写导入 1 行
   day18_data.py      3843 字节  改写导入 1 行，数据路径 1 处
   day18_predict.py   7132 字节  改写导入 2 行
   day18_train.py     6047 字节  改写导入 1 行
   day19_data.py      2068 字节  改写导入 1 行，数据路径 1 处
   day20_cluster.py   7767 字节  改写导入 1 行
   day20_data.py      3749 字节  改写导入 3 行
   day21_data.py      6974 字节  改写导入 2 行，数据路径 1 处
   day22_data.py      5311 字节  改写导入 1 行
   day22_proj.py      8216 字节  改写导入 1 行
   day23_data.py     10655 字节  改写导入 3 行
   day23_train.py     8064 字节  改写导入 1 行
   day24_data.py     10512 字节  改写导入 4 行
   day28_qa.py       15202 字节  改写导入 2 行
   day29_dialog.py   16612 字节  改写导入 2 行
   day30_data.py     22163 字节  改写导入 1 行
   day30_tools.py     6741 字节  改写导入 1 行
   day31_agent.py     6941 字节  改写导入 3 行
   day31_data.py      5165 字节  改写导入 1 行
   day31_planner.py   5579 字节  改写导入 2 行
   day32_assistant.py   9761 字节  改写导入 4 行
   day32_data.py      8405 字节  改写导入 0 行
   day32_feedback.py   7622 字节  改写导入 8 行
   day32_router.py    8830 字节  改写导入 3 行
   day32_task.py      3273 字节  改写导入 4 行
   合计：27 个模块，改写导入 54 行，数据路径 5 处

三、写入 assistant34/legacy/__init__.py（列出 27 个模块名，不预加载）

四、复制运行时数据到 assistant34/assets/
   停用词.txt        文件 → 718 字节
   留言/            目录 → 复制 13 个文件 / 828 字节
   标注留言.csv       文件 → 2623 字节
   团长留言80.csv     文件 → 3822 字节

五、搬家完成：legacy 27 个模块 + assets 4 项
   下一步（手工）：删 __init__.py 的 sys.path 桥接 → 改 router/task/feedback 的导入 → 改测试 → 配 package-data
```

### 搬家后抽查：改成了什么样

导入改写（`assistant34/legacy/` 里的实际内容）：

| 文件 | 改前（`code/` 原文件） | 改后（`assistant34/legacy/`） |
|---|---|---|
| `day30_data.py` | `import day29_dialog as D29` | `from . import day29_dialog as D29` |
| `day32_feedback.py` | `import day18_data as D18` 等 7 行 + 文件尾 `import day32_data as D` | `from . import day18_data as D18` 等 7 行 + `from . import day32_data as D  # noqa: E402` |
| `day17_data.py` | `from day16_clean import tokenize` | `from .day16_clean import tokenize` |
| `day20_data.py` | `from day17_data import build_vocab, doc_freq, compute_idf` | `from .day17_data import build_vocab, doc_freq, compute_idf` |
| `day16_clean.py` | `path = path or os.path.join(HERE, "停用词.txt")` | `path = path or asset_path("停用词.txt")`（并新增 `from ..resources import asset_path`） |
| `day17_data.py` | `NOTE_DIR = os.path.join(HERE, "留言")` | `NOTE_DIR = asset_path("留言")` |
| `day18_data.py` / `day19_data.py` | `CORPUS = os.path.join(HERE, "标注留言.csv")` | `CORPUS = asset_path("标注留言.csv")` |
| `day21_data.py` | `CORPUS = os.path.join(HERE, "团长留言80.csv")` | `CORPUS = asset_path("团长留言80.csv")` |

**验证点**：27 个模块、54 行导入改写、5 处数据路径；`grep -nE "^\s*(import|from) day[0-9]" assistant34/legacy/*.py` 无任何输出（没有漏改的绝对导入）。第 7 步的 `test_packaging.py` 会用 AST 把这条规则变成永久测试。

> 一句话：**相对导入里的「一个点」= 当前包（`legacy`），「两个点」= 上一级包（`assistant34`）。** 点号只在包内解析，永远不看 `sys.path`，所以装到哪都找得到。

---

## 八、第 4 步：数据进 `assets/` 与 `resources.py`——为什么不叫 `data/`（约 15 分钟）

**这一步解决什么问题**：老模块用 `os.path.join(HERE, "停用词.txt")` 读数据，前提是「数据跟 `.py` 在同一层」。搬进 `legacy/` 后，数据在 `assistant34/assets/`，跟 `legacy/*.py` 不在同一层；而且装进 `site-packages` 后 `__file__` 的位置也变了。需要一个统一、跟包走的定位[函数](/py-tech-stack/40-http-api/)。

**新增或改动什么**：新增 `assistant34/resources.py`，用标准库 `importlib.resources.files("assistant34")` 拿到包根目录，再拼 `assets/...`。

### 为什么数据目录不能叫 `data/`

包里已经有一个 `assistant34/data.py`（19 条消息 + 6 堆主题名）。如果数据目录叫 `assistant34/data/` 并且带 `__init__.py`，那么 `from . import data as D` 会拿到**目录包**而不是 `data.py`——Python 的导入优先级里「普通包（目录带 `__init__.py`）」排在「同名 `.py` 文件」前面。这不是理论：`day36_errors.py` 坑 3 用 6 行临时包复现了，`import pkg.data` 拿到的是 `pkg/data/__init__.py`。所以数据目录叫 `assets/`（资产），避开一切同名冲突。

### 完整代码：`code/assistant34/resources.py`

```python
# -*- coding: utf-8 -*-
"""
assistant34/resources.py —— 包内数据文件的统一入口（第 36 课新增）

为什么需要它：
    老模块读数据用的是 os.path.join(HERE, "停用词.txt")——数据跟 .py 放在同一层。
    搬进包后数据放在 assistant34/assets/，跟 legacy/*.py 不在同一层了；
    而且装进 site-packages 之后 __file__ 指向的位置也变了。
    这里用标准库 importlib.resources 定位「自己这个包里的文件」：
    不管包被装到哪个盘、哪个虚拟环境，files("assistant34") 永远指向包根目录。

为什么不把目录叫 data/：
    assistant34/data.py 已经存在（19 条消息 + 6 堆主题名）。
    包内同时有 data.py 和 data/ 子包时，`import assistant34.data` 会优先拿到子包（目录），
    把原来的 data.py 顶掉 → router / assistant 里 `from . import data as D` 全拿错对象。
    所以数据目录叫 assets/（资产），避开同名冲突。day36_errors.py 坑 3 有复现。

用法：
    from assistant34.resources import asset_path
    asset_path("停用词.txt")   → .../assistant34/assets/停用词.txt
    asset_path("留言")         → .../assistant34/assets/留言
"""
from importlib.resources import files

_PKG = files("assistant34")          # 指向 assistant34 包根目录（装到哪都跟着走）


def asset_path(*parts):
    """返回包内 assets/ 下某个文件或目录的真实路径字符串（跨平台）。"""
    p = _PKG.joinpath("assets")
    for part in parts:
        p = p.joinpath(part)
    return str(p)
```

### 两个定位函数对比

| 写法 | 源码树（`code/`） | `pip install .` 后 | 结论 |
|---|---|---|---|
| `os.path.join(HERE, "停用词.txt")` | 指 `code/停用词.txt`（现在已不在这） | 指 `site-packages/assistant34/停用词.txt`（也不在，数据在 `assets/`） | 数据搬家后失效 |
| `os.path.dirname(os.path.dirname(__file__))` 拼「项目根」 | 指 `code/标注留言.csv` ✓ | 指 `site-packages/标注留言.csv` ✗ | 把「源码目录结构」写死了 |
| `importlib.resources.files("assistant34") / "assets" / "停用词.txt"` | 指 `code/assistant34/assets/停用词.txt` ✓ | 指 `site-packages/assistant34/assets/停用词.txt` ✓ | **只认包自己，装到哪都对** |

**验证点**：在源码树里跑

```python
from assistant34 import resources
from assistant34.legacy import day16_clean
print(resources.asset_path("停用词.txt"))
print(len(day16_clean.STOPWORDS))
```

看到 `...\code\assistant34\assets\停用词.txt` 与 `124`（文件里 127 行非空，有 3 个重复词，去重后 124 个）。注意 `留言/` 目录下共 13 个文件：12 条 `.txt` 留言 + `说明.md`；`day17_data.load_notes` 只认 `*.txt`，`说明.md` 是第 16 课用来演示「扩展名过滤」的，一起<mark class="term-hl">打包</mark>没坏处（`assets/留言/*` 两行 glob 都配了）。

---

## 九、第 5 步：改 3 个门面 + 删桥接 + 升版本 2.2.0（约 10 分钟）

**这一步解决什么问题**：老模块搬进 `legacy/` 了，但包内的 `router.py` / `task.py` / `feedback.py` 还在用绝对导入找它们；`__init__.py` 还在偷偷改 `sys.path`（现在不但没用，还会把 `code/` 塞进搜索路径，掩盖问题）。版本号也要跟着动。

**新增或改动什么**（4 个文件的真实改动）：

| 文件 | 改前 | 改后 |
|---|---|---|
| `assistant34/router.py` | `import day30_data as D30` / `from day18_data import tokenize18` | `from .legacy import day30_data as D30` / `from .legacy.day18_data import tokenize18` |
| `assistant34/task.py` | `import day31_agent as A31` / `import day31_data as D31` | `from .legacy import day31_agent as A31` / `from .legacy import day31_data as D31` |
| `assistant34/feedback.py` | 7 行绝对导入（`day18_data` / `day18_predict` / `day18_train` / `day20_data` / `day20_cluster` / `day17_data` / `day17_tfidf`） | 7 行全部改成 `from .legacy ...` |
| `assistant34/__init__.py` | 30~35 行：`import os as _os` / `import sys as _sys` / `_PROJECT_ROOT = ...` / `if _PROJECT_ROOT not in _sys.path: _sys.path.append(...)` | 整段删除；版本 `2.1.0 → 2.2.0`；模块清单补上 `legacy/`、`assets/`、`resources.py`、`__main__.py` |

版本号为什么是 `2.2.0` 而不是 `3.0.0`：语义化版本里，「次版本号 +1」表示**向后兼容地新增功能**（本课新增「可独立安装」，`handle` / `Config` / `ChatService` / HTTP 契约一个没改）；只有删接口、改契约这种破坏性变更才动主版本号。`test_delivery.py` 里 `self.assertEqual(assistant34.__version__, "2.2.0")` 和 `pyproject.toml` 的 `version = "2.2.0"` 必须一致，有测试守着。

### 完整代码：`code/assistant34/__init__.py`（改后）

```python
# -*- coding: utf-8 -*-
"""
assistant34 —— 社区团购小助手（第 36 课·可独立分发的包 v2.2.0）

包的门面：外面的人只需要记住「from assistant34 import ...」，
不用关心里面谁依赖谁。__init__.py 的存在，就是告诉 Python：
「assistant34 这个文件夹是一个包，可以 import，也可以用相对导入。」

包里有什么（v2.2.0 起自带全部依赖，装到哪都能跑）：
    config.py      配置分离：默认值 < 环境变量 SHOP_* < 命令行
    resources.py   包内数据定位：asset_path("停用词.txt")（第 36 课新增）
    data.py        19 条混合消息 + 6 堆主题名（原 day32_data.py）
    router.py      前台导诊：8 条规则（原 day32_router.py）
    task.py        办事专线（原 day32_task.py）
    feedback.py    反馈专线（原 day32_feedback.py）
    assistant.py   总调度 handle()（原 day32_assistant.py）
    service.py     ChatService：校验 / 兜底 / 记账
    server.py      HTTP 门面：make_server(config)
    __main__.py    命令行入口：python -m assistant34 / shop-assistant
    legacy/        第 36 课搬进来的 27 个老模块（day16_clean.py ... day32_assistant.py）
    assets/        第 36 课搬进来的数据文件（停用词.txt / 留言/ / 标注留言.csv / 团长留言80.csv / day33_page.html）
    tests/         6 个测试模块，python -m unittest 一键跑（75 个测试）

版本记录：
    v2.0.0（第 34 课）拆散装脚本为包，62 个测试
    v2.1.0（第 35 课）加命令行入口与交付三件套，69 个测试；只支持 pip install -e .
    v2.2.0（第 36 课）老模块与数据全部进包、删 sys.path 桥接，支持 pip install . 独立安装，75 个测试

用法（任何目录，安装之后）：
    from assistant34 import Config, ChatService, handle
    from assistant34.server import make_server
"""
from .config import Config, ConfigError, DEFAULTS, parse_cli
from .service import ChatService, ServiceError
from .assistant import handle, evaluate, batch, get_feedback

__version__ = "2.2.0"          # 第 32 课 v1.0（散装脚本）→ 第 34 课包化 v2.0.0 → 第 35 课命令行与交付 v2.1.0 → 第 36 课独立可分发包 v2.2.0

__all__ = [
    "Config", "ConfigError", "DEFAULTS", "parse_cli",
    "ChatService", "ServiceError",
    "handle", "evaluate", "batch", "get_feedback",
    "__version__",
]
```

**验证点**：

```bash
python -c "import assistant34; print(assistant34.__version__); print(assistant34.handle('M03','番茄还有货吗？')['reply'])"
# 2.2.0
# 查库存(番茄)=番茄 还剩 十份
```

`assistant34/__init__.py` 里搜 `sys.path` 只剩文档字符串里的说明，代码里 0 处；`test_packaging.test_01` 用 AST 永久守着这条。


---

## 十、第 6 步：拔掉藏在代码里的「项目根」假设（约 15 分钟）

**这一步解决什么问题**：就算老模块和数据都搬进包了，还有两处代码在「默认自己住在 `code/` 旁边」——它们在第 35 课的源码树里活得好好的，一装进 `site-packages` 就会出事：

| 位置 | 第 35 课写法 | 装进 `site-packages` 后会发生什么 |
|---|---|---|
| `config.py` 的 `CODE_DIR` | `CODE_DIR = os.path.dirname(PKG_DIR)`（包的上一级） | 变成 `site-packages/`：日志默认写进安装目录（污染现场），`page_path = site-packages/day33_page.html` **文件不存在** → `GET /` 直接 500 |
| `assistant.py` 的 `OUT_DIR` | `OUT_DIR = os.path.dirname(HERE)`（包的上一级） | `batch()` 写报告写到 `site-packages/助手记录.json` |
| `__main__.py` 的说明文字 | 「日志写 code/服务日志34.log」「跑 69 个单元测试」 | 文案过期（日志位置变了、测试变 75 个） |

这类 bug 最阴：源码树里永远测不出来，装完才炸；而且「写进 site-packages」在有些机器上还会 `PermissionError`（系统级 Python 目录只读）。

**新增或改动什么**：

1. 把首页 `day33_page.html` 复制进 `assistant34/assets/`（它也是包的一部分，跟包走）；
2. `config.py`：删掉 `CODE_DIR`，改成两个目录——
   - `PKG_DIR`：包自己所在目录（只用于定位包内资产）；
   - `RUN_DIR = os.getcwd()`：启动命令时所在目录（日志默认写这里，你在哪个目录启动就写哪，绝不污染安装目录）；
   - `page_path` 默认值改成 `asset_path("day33_page.html")`；
3. `assistant.py`：`OUT_DIR = os.getcwd()`；
4. `__main__.py`：说明文字里的「69 个」改「75 个」，日志注释改「当前目录」。

改完后 `test_config.py` 的 3 条 `endswith("服务日志34.log") / endswith("服务访问34.log") / endswith("day33_page.html")` 断言**不用改**也照样通过——因为文件名没变，只是目录换了地方。这就是「测试断言的是意图（文件名），不是实现细节（目录）」的好处。

### 完整代码：`code/assistant34/config.py`（改后）

```python
# -*- coding: utf-8 -*-
"""
assistant34/config.py —— 第 34 课·第 1 站：配置分离

为什么要单独一个文件放配置？
    端口、上限、日志路径这些「一换机器就要改」的数字，如果散落在 service.py / server.py 里，
    改一次要翻三个文件，还容易漏。收进 Config 一个类之后：
        默认值  →  环境变量（SHOP_*）  →  命令行参数
    右边盖左边：命令行最优先，环境变量其次，都没给才用默认值。

优先级（低 → 高）：
    1. 默认值      Config.DEFAULTS（类属性，出厂设置）
    2. 环境变量    SHOP_PORT=9000 / SHOP_MAX_TEXT=50 / ...
    3. 命令行      --port 0 / --max-text 50 / ...

用法：
    cfg = Config()                              # 全用默认值
    cfg = Config(port=9000, max_text=50)        # 代码里直接改
    cfg = Config.from_env()                     # 默认值 + 环境变量
    cfg = Config.from_cli(["--port", "0"])      # 默认值 + 环境变量 + 命令行
    cfg, trace = Config.resolve(cli={"port": 0})  # 还要看「每个值到底来自哪一层」
"""
import argparse
import os

from .resources import asset_path      # 第 36 课：包内资产定位（网页随包走）

# ---- 两个目录（第 36 课改）：包目录 + 运行目录，不再假设「包旁边就是 code/」 ----
# 第 35 课的写法是 CODE_DIR = 包的上一级：源码树里是 code/，装进 site-packages 后变成 site-packages/，
# 日志会写进安装目录、page_path 指向不存在的 code/day33_page.html → GET / 直接 500。
PKG_DIR = os.path.dirname(os.path.abspath(__file__))      # .../assistant34（装好后在 site-packages 里）
RUN_DIR = os.getcwd()                                      # 启动命令时所在目录：日志默认写这里

ENV_PREFIX = "SHOP_"                                       # 环境变量统一前缀，免得和系统变量撞名

# 出厂设置：键名固定，顺序即打印顺序
DEFAULTS = {
    "host": "127.0.0.1",                                   # 只在本机监听
    "port": 8765,                                          # 端口（0 = 让系统挑一个空闲端口）
    "max_text": 200,                                       # 服务层：单条消息最多 200 字
    "max_body": 4096,                                      # HTTP 层：请求体最多 4096 字节
    "service_name": "assistant34",                         # 服务名（/api/health 里显示）
    "log_path": os.path.join(RUN_DIR, "服务日志34.log"),    # 业务日志（写到运行目录）
    "access_log": os.path.join(RUN_DIR, "服务访问34.log"),  # 访问日志（写到运行目录）
    "page_path": asset_path("day33_page.html"),             # 网页文件：已放进 assets/，随包走
}

INT_KEYS = ("port", "max_text", "max_body")                # 这三个必须转成整数
LIMITS = {"port": (0, 65535), "max_text": (1, 100000), "max_body": (1, 10000000)}


class ConfigError(ValueError):
    """配置值不合法：给程序员看的明确报错（而不是等运行到一半才炸）"""


def parse_cli(argv=None):
    """命令行参数 → 只含「用户显式给了」的配置项（没给的键根本不出现）"""
    ap = argparse.ArgumentParser(
        prog="assistant34",
        description="配置来源：默认值 < 环境变量 SHOP_* < 命令行参数")
    ap.add_argument("--host", help="监听地址（默认 127.0.0.1）")
    ap.add_argument("--port", type=int, help="端口（0 = 让系统挑空闲端口）")
    ap.add_argument("--max-text", dest="max_text", type=int, help="单条消息最多多少字（默认 200）")
    ap.add_argument("--max-body", dest="max_body", type=int, help="请求体最多多少字节（默认 4096）")
    ap.add_argument("--service-name", dest="service_name", help="服务名（/api/health 显示）")
    ap.add_argument("--log-path", dest="log_path", help="业务日志文件路径")
    ap.add_argument("--access-log", dest="access_log", help="访问日志文件路径")
    ap.add_argument("--page-path", dest="page_path", help="首页 HTML 文件路径")
    ns = ap.parse_args(argv)
    return {k: v for k, v in vars(ns).items() if v is not None}


class Config:
    """一份配置 = 8 个实例属性；类属性 DEFAULTS 是出厂设置，谁都不许改它"""

    DEFAULTS = DEFAULTS            # 类属性：所有实例共用同一份「出厂设置」
    ENV_PREFIX = ENV_PREFIX
    INT_KEYS = INT_KEYS
    LIMITS = LIMITS

    def __init__(self, **overrides):
        # 第 1 步：先把出厂设置抄成「自己的」实例属性（每个对象一份，互不影响）
        for key, value in self.DEFAULTS.items():
            setattr(self, key, value)
        # 第 2 步：再把调用方给的覆盖项逐条校验后写进去
        for key, value in overrides.items():
            setattr(self, key, self._coerce(key, value, "构造参数"))

    # ---------- 校验 + 转型：所有入口都走这一关 ----------
    @classmethod
    def _coerce(cls, key, raw, source):
        if key not in cls.DEFAULTS:
            raise ConfigError("不认识的配置项：%s（可用：%s）" % (key, ", ".join(cls.DEFAULTS)))
        if key in cls.INT_KEYS:
            if isinstance(raw, bool):                      # True/False 也是 int 的子类，先挡掉
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            try:
                val = int(raw)
            except (TypeError, ValueError):
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            lo, hi = cls.LIMITS[key]
            if not (lo <= val <= hi):
                raise ConfigError("配置项 %s 超出范围 %d~%d，收到 %d（来自%s）" % (key, lo, hi, val, source))
            return val
        if not isinstance(raw, str):
            raise ConfigError("配置项 %s 必须是字符串，收到 %r（来自%s）" % (key, raw, source))
        return raw

    # ---------- 三层来源合成一份配置，并留下「每个值从哪来」的账 ----------
    @classmethod
    def resolve(cls, env=None, cli=None):
        """返回 (Config, trace)；trace 每行 = {key, default, env, cli, final, source}"""
        env = os.environ if env is None else env
        cli = cli or {}
        values, trace = {}, []
        for key, default in cls.DEFAULTS.items():
            env_key = cls.ENV_PREFIX + key.upper()
            env_raw = env.get(env_key)                     # 环境变量全是字符串
            cli_raw = cli.get(key)                         # 命令行没给就是 None
            if cli_raw is not None:                        # ① 命令行最优先
                raw, source = cli_raw, "命令行"
            elif env_raw not in (None, ""):                # ② 其次环境变量
                raw, source = env_raw, "环境变量 " + env_key
            else:                                          # ③ 最后默认值
                raw, source = default, "默认值"
            val = cls._coerce(key, raw, source)
            values[key] = val
            trace.append({
                "key": key, "default": default,
                "env": "—" if env_raw in (None, "") else env_raw,
                "cli": "—" if cli_raw is None else cli_raw,
                "final": val, "source": source,
            })
        return cls(**values), trace

    @classmethod
    def from_env(cls, env=None):
        """默认值 + 环境变量（不读命令行）"""
        return cls.resolve(env=env, cli={})[0]

    @classmethod
    def from_cli(cls, argv=None, env=None):
        """默认值 + 环境变量 + 命令行（优先级最高）"""
        return cls.resolve(env=env, cli=parse_cli(argv))[0]

    def as_dict(self):
        """导出成普通字典（打印、写日志、比较都方便）"""
        return {key: getattr(self, key) for key in self.DEFAULTS}

    def __repr__(self):
        return ("Config(host=%r, port=%r, max_text=%r, max_body=%r, service_name=%r)"
                % (self.host, self.port, self.max_text, self.max_body, self.service_name))
```

### 改动的关键几行（对照）

```python
# 改前（第 35 课）：
# ---- 两个目录：包目录（本文件所在）和它的上一级 code/ ----
PKG_DIR = os.path.dirname(os.path.abspath(__file__))      # .../code/assistant34
CODE_DIR = os.path.dirname(PKG_DIR)                        # .../code
...
    "log_path": os.path.join(CODE_DIR, "服务日志34.log"),
    "access_log": os.path.join(CODE_DIR, "服务访问34.log"),
    "page_path": os.path.join(CODE_DIR, "day33_page.html"),

# 改后（第 36 课）：
from .resources import asset_path      # 第 36 课：包内资产定位（网页随包走）
PKG_DIR = os.path.dirname(os.path.abspath(__file__))      # .../assistant34（装好后在 site-packages 里）
RUN_DIR = os.getcwd()                                      # 启动命令时所在目录：日志默认写这里
...
    "log_path": os.path.join(RUN_DIR, "服务日志34.log"),
    "access_log": os.path.join(RUN_DIR, "服务访问34.log"),
    "page_path": asset_path("day33_page.html"),
```

`assistant.py` 的改动同样一行：

```python
# 改前：
# HERE = os.path.dirname(os.path.abspath(__file__))   # 现在指向 assistant34/ 包目录
# OUT_DIR = os.path.dirname(HERE)                      # 产物仍写回上一级 code/
# 改后：
HERE = os.path.dirname(os.path.abspath(__file__))   # 指向 assistant34/ 包目录
OUT_DIR = os.getcwd()                                # 第 36 课：产物写到「运行命令时所在目录」
```

**验证点**：

```bash
python -c "import os; from assistant34 import Config; c=Config(); print(os.path.isfile(c.page_path), c.page_path); print(c.log_path)"
# True ...\code\assistant34\assets\day33_page.html
# ...\code\服务日志34.log（当前目录）
```

隔离 venv 里（`day36_venv_check.py` 的探针）：`page_exists: True`、`日志写进运行目录：True`、`污染 site-packages：False`。

> 记住：**包里的一切路径，要么相对「包自己」（`importlib.resources`），要么相对「运行目录」（`os.getcwd()` / 用户传参），绝不相对「源码树的目录结构」。**

---

## 十一、第 7 步：`pyproject.toml` 加 `package-data`，升级与新增测试（约 20 分钟）

**这一步解决什么问题**：

1. 打包工人（setuptools）默认只收 `.py`。老模块搬进 `legacy/` 会被 `packages` 收走（它们是代码），但 `assets/` 里的 `.txt` / `.csv` / `.html` **不会自动进 wheel**——必须在 `package-data` 里点名，否则装好的 venv 一 import 就 `FileNotFoundError: 停用词.txt`。
2. 测试也要升级：
   - `test_regression.py` 的旧版对照原来写 `import day32_assistant as OLD`，桥接删掉后这句在源码树还能跑（因为 `code/` 在 `sys.path`），但一安装就挂 → 改成 `from assistant34.legacy import day32_assistant as OLD`；
   - `test_delivery.py` 原来直接读 `code/pyproject.toml`、`code/README.md`，**装进 venv 后包里根本没有这些文件** → 改成「源码树模式读文件 / 安装态模式读 `importlib.metadata`」双通道；
   - 新增 `test_packaging.py` 6 个测试，把本课的搬家规则固化成红灯：无 `sys.path` 操作、无绝对老模块导入、legacy 27 个、assets 齐全、老模块从包内加载、隔离模式子进程能答对。

**新增或改动什么**：`pyproject.toml`（版本 2.2.0、packages 三项、package-data 五行）、`tests/test_regression.py`、`tests/test_delivery.py`、`tests/test_packaging.py`。

### 完整代码：`code/pyproject.toml`

```toml
# ============================================================
# pyproject.toml —— 项目的「身份证 + 安装说明书」
# 放在项目根目录（本项目的根 = code/，因为它下面直接放着 assistant34/ 包）
# ============================================================

[build-system]
# 「施工队」：pip 会先建一个隔离环境装上它们，再调用 build-backend 去打包
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "shop-assistant"            # 发行名（pip install / pip show 用），不是 import 名
version = "2.2.0"                  # 语义化版本 主.次.修；必须和 assistant34.__version__ 一致（有测试守着）
description = "社区团购小助手 assistant34：路由 + 办事 + 反馈 + 标准库 HTTP 门面（自带 legacy 老模块与 assets 数据，可独立安装）"
readme = "README.md"
requires-python = ">=3.11"         # 测试用了标准库 tomllib（3.11 起才有）
license = "MIT"
authors = [{ name = "编程微课" }]
dependencies = []                  # 运行时零第三方依赖：纯标准库

[project.optional-dependencies]
# 可选加装：只给「轻量 Web 框架对照」脚本用，不装也能跑主程序
web = ["flask>=3.0", "fastapi>=0.110", "uvicorn>=0.29", "httpx>=0.27"]

[project.scripts]
# 装完后命令行多一个 shop-assistant 命令 → 调用 assistant34/__main__.py 里的 main()
shop-assistant = "assistant34.__main__:main"

[tool.setuptools]
# 显式告诉 setuptools：只打包这三个包（code/ 下还有 200 多个演示脚本，别乱抓）
# 第 36 课：多了 assistant34.legacy（27 个老模块搬进来了）
packages = ["assistant34", "assistant34.legacy", "assistant34.tests"]

[tool.setuptools.package-data]
# 第 36 课新增：告诉打包工人「哪些非 .py 的数据文件也要塞进 wheel」
# 不写这一段，assets/ 不会被自动带上 → 装好的 venv 里 import 时 FileNotFoundError: 停用词.txt
# 注意：glob 不递归！`assets/*` 不会钻进 assets/留言/ 子目录，子目录要单独写一行
"assistant34" = [
    "assets/*.txt",
    "assets/*.csv",
    "assets/*.html",
    "assets/留言/*.txt",
    "assets/留言/*.md",
]
```

### `package-data` 的两个坑（都现场复现过）

| 写法 | 结果 | 原因 |
|---|---|---|
| 不写 `package-data` | wheel 里 assets 条目 = `[]` | setuptools 默认只收 `.py` |
| 只写 `"assistant34" = ["assets/*"]` | wheel 里只有 `assets/a.txt`，`assets/留言/*.txt` 没进去 | **glob 不递归**：`*` 不匹配子目录里的文件 |
| 本课写法：`assets/*.txt`、`assets/*.csv`、`assets/*.html`、`assets/留言/*.txt`、`assets/留言/*.md` | 17 个文件全进 wheel | 子目录单独列一行 |

TOML 里的键 `"assistant34"` 要加引号：不加引号 `assistant34 = [...]` 也能解析，但带点的包名（如 `assistant34.legacy`）不加引号会被 TOML 当成嵌套表；统一加引号最稳。

### 完整代码：`code/assistant34/tests/test_packaging.py`（新增 6 个测试）

```python
# -*- coding: utf-8 -*-
"""
test_packaging.py —— 第 36 课新增：打包测试（6 个测试）

单元测试测「算得对不对」，交付测试测「文件齐不齐」，
打包测试测「搬进包里的东西全不全、有没有偷偷指回项目根」。

这 6 个测试在「源码树（code/）」和「pip install . 装好的 venv」里都必须全绿：
    01 包里没有任何 sys.path 操作（第 35 课的桥接已删干净）
    02 包里没有指向包外老模块的绝对导入（AST 扫包内全部 .py）
    03 legacy 子包 = 27 个老模块，且与 LEGACY_MODULES 清单一致
    04 assets 4 项数据齐全（停用词 / 留言 / 标注留言.csv / 团长留言80.csv）+ 页面
    05 老模块真的从包内加载（__file__ 在包目录下；NOTE_DIR / CORPUS 指向 assets）
    06 换个无关目录、隔离模式子进程 import 也能答对（-I 不认 PYTHONPATH 与当前目录）

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_packaging -v
"""
import ast
import os
import re
import subprocess
import sys
import tempfile
import unittest

import assistant34
from assistant34 import resources

# 本文件在 assistant34/tests/ 下：上两级就是 assistant34/ 包目录
PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY_DIR = os.path.join(PKG_DIR, "legacy")
ASSETS_DIR = os.path.join(PKG_DIR, "assets")
OLD_MODULE_RE = re.compile(r"^day\d+_\w+$")          # 老模块命名：day16_clean / day30_data ...


def all_package_py_files():
    """包内全部 .py（跳过 __pycache__），返回绝对路径列表。"""
    out = []
    for root, dirs, files in os.walk(PKG_DIR):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".py"):
                out.append(os.path.join(root, f))
    return sorted(out)


def count_data_rows(path):
    """数 CSV 数据行（去掉表头），返回行数。"""
    with open(path, encoding="utf-8-sig") as f:
        lines = [ln for ln in f.read().splitlines() if ln.strip()]
    return len(lines) - 1


class TestPackaging(unittest.TestCase):
    """打包体检：包自己带着全部依赖，不靠项目根目录施舍"""

    def test_01_no_sys_path_operations(self):
        """包内任何 .py 的代码里都不许真的去动 sys.path（桥接、临时加路径都算；注释/字符串里提到不算）"""
        offenders = []
        for p in all_package_py_files():
            with open(p, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=p)
            for node in ast.walk(tree):
                # 只看真正的代码：sys.path / _sys.path 这种属性访问（注释、文档字符串里的 "sys.path" 不算）
                if (isinstance(node, ast.Attribute) and node.attr == "path"
                        and isinstance(node.value, ast.Name) and node.value.id in ("sys", "_sys")):
                    offenders.append("%s:%d" % (os.path.relpath(p, PKG_DIR), node.lineno))
        self.assertEqual(offenders, [], "这些位置还在动 sys.path：%s" % offenders)

    def test_02_no_absolute_old_module_imports(self):
        """AST 扫描：所有 import 语句里不能有 `import dayNN_x` / `from dayNN_x import`（level=0 且是包外老模块）"""
        offenders = []
        for p in all_package_py_files():
            with open(p, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=p)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                    names = [node.module.split(".")[0]]
                else:
                    names = []
                for name in names:
                    if OLD_MODULE_RE.match(name):
                        offenders.append("%s:%d %s" % (os.path.relpath(p, PKG_DIR), node.lineno, name))
        self.assertEqual(offenders, [], "还有绝对导入老模块：%s" % offenders)

    def test_03_legacy_subpackage_has_27_modules(self):
        """legacy 子包里正好 27 个老模块（不含 __init__.py），且与 __init__.py 的清单一致"""
        from assistant34 import legacy
        on_disk = sorted(f[:-3] for f in os.listdir(LEGACY_DIR)
                         if f.endswith(".py") and f != "__init__.py")
        self.assertEqual(len(on_disk), 27)
        self.assertEqual(on_disk, sorted(legacy.LEGACY_MODULES))
        self.assertIn("day16_clean", on_disk)
        self.assertIn("day30_data", on_disk)
        self.assertIn("day32_assistant", on_disk)

    def test_04_assets_complete(self):
        """4 项运行时数据 + 页面都在包内 assets/ 下，内容没搬坏"""
        sw = resources.asset_path("停用词.txt")
        notes = resources.asset_path("留言")
        corpus = resources.asset_path("标注留言.csv")
        corpus80 = resources.asset_path("团长留言80.csv")
        page = resources.asset_path("day33_page.html")
        for p in (sw, corpus, corpus80, page):
            self.assertTrue(os.path.isfile(p), p)
        for p in (sw, notes, corpus, corpus80, page):
            self.assertTrue(os.path.abspath(p).startswith(ASSETS_DIR), p)
        with open(sw, encoding="utf-8") as f:
            words = [ln.strip() for ln in f if ln.strip()]
        self.assertEqual(len(words), 127)          # 文件 127 行非空
        self.assertEqual(len(set(words)), 124)     # 去重后 124 个（有 3 个重复词）
        txts = [f for f in os.listdir(notes) if f.endswith(".txt")]
        self.assertEqual(len(txts), 12)
        self.assertEqual(count_data_rows(corpus), 40)
        self.assertEqual(count_data_rows(corpus80), 81)

    def test_05_legacy_modules_load_from_package(self):
        """老模块不是从 code/ 加载的：__file__ 在包内，数据路径指向 assets/"""
        from assistant34.legacy import day16_clean, day17_data, day18_data, day21_data, day30_data
        for mod in (day16_clean, day17_data, day18_data, day21_data, day30_data):
            self.assertTrue(os.path.abspath(mod.__file__).startswith(LEGACY_DIR), mod.__file__)
        self.assertEqual(len(day16_clean.STOPWORDS), 124)
        self.assertTrue(os.path.abspath(day17_data.NOTE_DIR).startswith(ASSETS_DIR))
        self.assertTrue(os.path.abspath(day18_data.CORPUS).startswith(ASSETS_DIR))
        self.assertTrue(os.path.abspath(day21_data.CORPUS).startswith(ASSETS_DIR))
        self.assertTrue(hasattr(day30_data, "PRICE"))

    def test_06_isolated_subprocess_from_other_dir(self):
        """换个无关目录、开隔离模式（-I：不认 PYTHONPATH、不把当前目录放进 sys.path）也能答对"""
        # Windows 下子进程的管道默认按 GBK 编码输出；-I 又会让子进程忽略 PYTHONIOENCODING，
        # 所以在子进程代码里自己把 stdout 切到 UTF-8，父进程才能按 utf-8 解码中文
        code = ("import sys; sys.stdout.reconfigure(encoding='utf-8'); "
                "import assistant34; "
                "r = assistant34.handle('M03', '番茄还有货吗？'); "
                "print(r['route'], r['reply'])")
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp,
                               capture_output=True, text=True, encoding="utf-8", timeout=90)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("task", r.stdout)
        self.assertIn("查库存(番茄)=番茄 还剩 十份", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

### 完整代码：`code/assistant34/tests/test_delivery.py`（升级为双环境）

```python
# -*- coding: utf-8 -*-
"""
test_delivery.py —— 第 35 课新增、第 36 课升级：交付测试（7 个测试）

单元测试不只测「代码算得对不对」，也可以测「交付物齐不齐、说的和做的一不一样」：
    版本号一致      pyproject / METADATA 的 version  ==  assistant34.__version__
    发行名 ≠ 导入名  shop-assistant（pip 用）  vs  assistant34（import 用）
    0 第三方依赖    dependencies == []，并且写清 requires-python
    施工队齐全      build-backend = setuptools.build_meta
    命令行入口      [project.scripts] 指向的函数真的能 import、能调用
    说明书与配料表  README 写了关键命令；requirements.txt 没有任何要装的包
    -m 能跑         python -m assistant34 --version 输出 "assistant34 2.2.0"

第 36 课升级：同一套测试要在两种环境里都能跑
    ① 源码树（code/）：直接读 pyproject.toml / README.md / requirements.txt
    ② 已安装的 venv：包在 site-packages 里，旁边没有 pyproject.toml →
      改用 importlib.metadata 读已安装发行包的元数据（METADATA / entry_points / WHEEL）
    数据来源不同，断言的还是同一件事。这就是「安装态测试」与「源码树测试」的差别。

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_delivery -v
"""
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from importlib import import_module, metadata

import assistant34

# tests/test_delivery.py → 上两级是 assistant34/，再上一级是「项目根」（源码树 = code/；安装后 = site-packages/）
PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PKG_DIR)
PYPROJECT = os.path.join(ROOT, "pyproject.toml")
SOURCE_TREE = os.path.isfile(PYPROJECT)          # 有 pyproject.toml 就是源码树模式
DIST_NAME = "shop-assistant"


def project_meta():
    """
    把两种环境的「身份证」统一成同一本字典，键固定：
        mode / name / version / requires_python / dependencies /
        scripts / readme / requirements_lines / build_backend / build_requires
    """
    if SOURCE_TREE:
        with open(PYPROJECT, "rb") as f:               # tomllib 只收二进制模式打开的文件
            data = tomllib.load(f)
        p = data["project"]
        bs = data["build-system"]
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        with open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8") as f:
            req_lines = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
        return {
            "mode": "源码树：读 pyproject.toml / README.md / requirements.txt",
            "name": p["name"],
            "version": p["version"],
            "requires_python": p["requires-python"],
            "dependencies": list(p["dependencies"]),
            "scripts": dict(p["scripts"]),
            "readme": readme,
            "requirements_lines": req_lines,
            "build_backend": bs["build-backend"],
            "build_requires": list(bs["requires"]),
        }
    # ---- 安装态：包里没有 pyproject.toml，去问 pip 装好的发行包元数据 ----
    dist = metadata.distribution(DIST_NAME)
    md = dist.metadata
    scripts = {ep.name: ep.value for ep in dist.entry_points if ep.group == "console_scripts"}
    wheel_text = dist.read_text("WHEEL") or ""
    # dist.requires 会把可选依赖（optional-dependencies）也列出来，带 `; extra == "web"` 标记；
    # 运行时依赖只算「没有 extra 标记」的那些 → 本包应为空
    runtime_reqs = [r for r in (dist.requires or []) if "extra ==" not in r]
    return {
        "mode": "安装态：读 importlib.metadata（METADATA / entry_points / WHEEL）",
        "name": md["Name"],
        "version": md["Version"],
        "requires_python": md["Requires-Python"],
        "dependencies": list(runtime_reqs),         # 没有运行时 Requires-Dist → 空列表
        "scripts": scripts,
        "readme": md.get_payload(),                 # setuptools 把 README 原文放进 METADATA 正文
        "requirements_lines": list(runtime_reqs),   # 安装后没有 requirements.txt，用 Requires-Dist 等价核对
        "build_backend": "setuptools.build_meta" if "Generator: setuptools" in wheel_text else wheel_text.strip(),
        "build_requires": ["setuptools (WHEEL Generator)"] if "Generator: setuptools" in wheel_text else [],
    }


class TestDelivery(unittest.TestCase):
    """交付一致性：文件之间不能互相打架（源码树与安装态跑同一套断言）"""

    def test_01_version_matches_pyproject(self):
        """版本号必须等于包里 __version__（否则 pip show 和程序自报对不上）"""
        meta = project_meta()
        self.assertEqual(meta["version"], assistant34.__version__)
        self.assertEqual(assistant34.__version__, "2.2.0")

    def test_02_distribution_name_is_not_import_name(self):
        """发行名是 shop-assistant（可带连字符），导入名是 assistant34"""
        meta = project_meta()
        self.assertEqual(meta["name"], "shop-assistant")
        self.assertTrue(hasattr(assistant34, "handle"))

    def test_03_zero_runtime_dependencies(self):
        """承诺纯标准库：依赖必须是空列表，requires-python 写清楚"""
        meta = project_meta()
        self.assertEqual(meta["dependencies"], [])
        self.assertEqual(meta["requires_python"], ">=3.11")

    def test_04_build_system_declared(self):
        """打包必须有施工队：源码树看 build-system 两块；安装态看 WHEEL 的 Generator 与纯 Python 标记"""
        meta = project_meta()
        self.assertEqual(meta["build_backend"], "setuptools.build_meta")
        self.assertTrue(any("setuptools" in r for r in meta["build_requires"]), meta["build_requires"])
        if not SOURCE_TREE:
            dist = metadata.distribution(DIST_NAME)
            wheel_text = dist.read_text("WHEEL") or ""
            self.assertIn("Root-Is-Purelib: true", wheel_text)

    def test_05_console_script_target_importable(self):
        """scripts 写的 '模块:函数' 必须真能导入、真能调用"""
        scripts = project_meta()["scripts"]
        self.assertEqual(scripts["shop-assistant"], "assistant34.__main__:main")
        mod_name, func_name = scripts["shop-assistant"].split(":")
        mod = import_module(mod_name)
        self.assertTrue(callable(getattr(mod, func_name)))

    def test_06_readme_and_requirements(self):
        """README 写了关键命令；配料表没有任何要装的包（安装态用 Requires-Dist 等价核对）"""
        meta = project_meta()
        for key in ("pip install -e .", "pip install .", "python -m unittest", "python -m assistant34"):
            self.assertIn(key, meta["readme"])
        self.assertEqual(meta["requirements_lines"], [],
                         "应该为空依赖，实际有：%s" % meta["requirements_lines"])

    def test_07_python_dash_m_version(self):
        """python -m assistant34 --version 能跑，输出 assistant34 2.2.0（安装态故意换个无关目录跑）"""
        cwd = ROOT if SOURCE_TREE else tempfile.gettempdir()
        r = subprocess.run([sys.executable, "-m", "assistant34", "--version"],
                           cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "assistant34 2.2.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

### 完整代码：`code/assistant34/tests/test_regression.py`（改一行导入 + 版本）

```python
# -*- coding: utf-8 -*-
"""
test_regression.py —— 回归测试：重构完，行为必须和第 32 课一模一样

怎么证明「搬进包、改成相对导入、又搬进 legacy 子包」没有改坏任何东西？
    把 19 条混合消息同时喂给两边：
        旧：assistant34.legacy.day32_assistant.handle（第 32 课原文件，只改了导入路径，逻辑一字未动）
        新：assistant34.handle（包化 + legacy 化之后的版本）
    逐条对比 route / intent / reply —— 19 条全部逐字相同才算通过。

第 36 课改动：OLD 从 `import day32_assistant` 改成 `from assistant34.legacy import day32_assistant`，
因为第 32 课的旧文件已经搬进包里当「对照标本」了；版本号断言同步 2.2.0。

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_regression -v
"""
import unittest

import assistant34
from assistant34 import data as D
from assistant34.assistant import evaluate, handle
from assistant34.legacy import day32_assistant as OLD


class TestRegression(unittest.TestCase):
    """新旧对照 + 第 32 课验收数字不变"""

    def test_01_version_and_exports(self):
        """包门面：版本号 v2.2.0（第 36 课可独立分发），__init__ 暴露了 Config / ChatService / handle"""
        self.assertEqual(assistant34.__version__, "2.2.0")
        for name in ("Config", "ChatService", "handle", "evaluate", "batch"):
            self.assertTrue(hasattr(assistant34, name), name)

    def test_02_route_all_19(self):
        """路由 19 / 19：新包的 route 与第 32 课的 gold_route 完全一致"""
        from assistant34.router import route
        ok = 0
        for m in D.MESSAGES:
            r = route(m["text"])
            if r["route"] == m["gold_route"] and (m["gold_intent"] is None
                                                   or r["intent"] == m["gold_intent"]):
                ok += 1
        self.assertEqual(ok, 19)

    def test_03_handle_matches_legacy(self):
        """回归核心：19 条消息，新包 handle 与旧 day32_assistant.handle 逐字相同"""
        diff = []
        for m in D.MESSAGES:
            new = handle(m["id"], m["text"])
            old = OLD.handle(m["id"], m["text"])
            if (new["route"], new["intent"], new["reply"]) != (old["route"], old["intent"], old["reply"]):
                diff.append(m["id"])
        self.assertEqual(diff, [], "这些消息新旧结果不一致：%s" % diff)

    def test_04_metrics_same_as_lesson32(self):
        """指标不变：路由 19/19、办事 8/8、反馈 7/8、闲聊反问 3/3、端到端 18/19"""
        records = [handle(m["id"], m["text"]) for m in D.MESSAGES]
        met = evaluate(records, D.MESSAGES)
        self.assertEqual((met["n"], met["route_ok"]), (19, 19))
        self.assertEqual((met["task_ok"], met["task"]), (8, 8))
        self.assertEqual((met["fb_ok"], met["fb"]), (7, 8))
        self.assertEqual((met["chat_ok"], met["chat"]), (3, 3))
        end_to_end = met["task_ok"] + met["fb_ok"] + met["chat_ok"]
        self.assertEqual(end_to_end, 18)
        self.assertEqual(round(100.0 * end_to_end / 19, 2), 94.74)

    def test_05_key_replies(self):
        """三条代表性回复：办事 / 反馈（判错的 025）/ 反问澄清"""
        r_task = handle("M03", "番茄还有货吗？")
        self.assertEqual(r_task["route"], "task")
        self.assertIn("查库存(番茄)=番茄 还剩 十份", r_task["reply"])

        r_fb = handle("M10", "包装结实，苹果一个没压坏，放心。")
        self.assertEqual(r_fb["route"], "feedback")
        self.assertIn("已登记为【差评】", r_fb["reply"])

        r_clar = handle("M09", "送到小区要运费吗？")
        self.assertEqual(r_clar["route"], "clarify")
        self.assertIn("还缺信息", r_clar["reply"])

    def test_06_data_unchanged(self):
        """原料仓没被搬坏：19 条消息、6 个主题名、路由分布 8/8/1/2"""
        self.assertEqual(len(D.MESSAGES), 19)
        self.assertEqual(len(D.CLUSTER_NAMES), 6)
        cnt = D.route_counts()
        self.assertEqual((cnt["task"], cnt["feedback"], cnt["clarify"], cnt["chat"]), (8, 8, 1, 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

### 双环境测试：为什么不能只读文件

第 35 课的 `test_delivery.py` 只有一条路：打开 `code/pyproject.toml` 读 version。在源码树里没问题；可 `pip install .` 之后，测试文件住在 `site-packages/assistant34/tests/`，往上两级是 `site-packages/`，那里**没有 `pyproject.toml`、没有 `README.md`、没有 `requirements.txt`**——7 个交付测试会挂一片。

`test_delivery.py` 的解法：用 `SOURCE_TREE = os.path.isfile(PYPROJECT)` 判断环境，写一个 `project_meta()` 把两种数据源归一成同一本[字典](/py-tech-stack/05-dict/)：

| 断言项 | 源码树模式（读文件） | 安装态模式（读 `importlib.metadata`） |
|---|---|---|
| 版本号 | `pyproject.toml` 的 `project.version` | `metadata.distribution("shop-assistant").metadata["Version"]` |
| 发行名 | `project.name` | `metadata["Name"]` |
| 0 运行时依赖 | `project.dependencies == []` | `dist.requires` 过滤掉带 `extra ==` 的行后为 `[]` |
| 施工队 | `build-system.build-backend` / `requires` | `WHEEL` 里 `Generator: setuptools` + `Root-Is-Purelib: true` |
| 命令行入口 | `project.scripts` | `dist.entry_points` 里 `group == "console_scripts"` |
| README 关键命令 | 读 `README.md` 原文 | `metadata.get_payload()`（setuptools 把 README 放进 METADATA 正文） |
| 配料表为空 | 读 `requirements.txt` | 运行时 `Requires-Dist` 为空（等价核对） |

这里踩过一个真坑（`day36_errors.py` 坑 10）：安装态的 `dist.requires` 会把 `[project.optional-dependencies] web` 也列出来，变成 4 条带 `; extra == "web"` 的 `Requires-Dist`。第一次在 venv 跑测试时 `test_03` / `test_06` 挂了 2 个——过滤掉 `extra ==` 的行之后才是真正的运行时依赖（空）。

### `test_packaging.py` 6 个测试分别守什么

| 测试 | 守的规则 | 失败意味着什么 |
|---|---|---|
| `test_01_no_sys_path_operations` | 包内所有 `.py` 的 AST 里没有 `sys.path` / `_sys.path` 属性访问 | 有人又把桥接加回来了，或者临时往 `sys.path` 塞路径 |
| `test_02_no_absolute_old_module_imports` | AST 里没有 `import dayNN_x` / `from dayNN_x import`（level=0） | 有老模块漏改相对导入，装进 venv 就 `ModuleNotFoundError` |
| `test_03_legacy_subpackage_has_27_modules` | `legacy/` 下正好 27 个模块，且与 `LEGACY_MODULES` 一致 | 搬家漏了或多拷了文件 |
| `test_04_assets_complete` | 停用词 127 行/124 去重、留言 12 txt、标注 40 行、团长 81 行、页面存在且都在 `assets/` 下 | 数据没搬、搬坏、或 `asset_path` 指错地方 |
| `test_05_legacy_modules_load_from_package` | 5 个老模块的 `__file__` 在包内；`NOTE_DIR` / `CORPUS` 指向 `assets/`；`STOPWORDS` 124 个 | 装好了但加载的还是 `code/` 里的旧文件（或空数据） |
| `test_06_isolated_subprocess_from_other_dir` | 无关目录 + `-I` 子进程 `handle('M03')` 答对 | 包还依赖当前目录 / `PYTHONPATH` / 环境变量 |

注意 `test_01` 不能用「源码字符串里有没有 `sys.path`」来判断：`__init__.py` 的文档字符串会写「已删 `sys.path` 桥接」，`test_packaging.py` 自己也会提这个词——全被误杀。改用 AST 只看**真正的代码节点**（`ast.Attribute` 且 `attr == "path"` 且对象是 `sys`/`_sys`）。

**验证点**：单独跑新测试

```bash
python -m unittest assistant34.tests.test_packaging -v
# Ran 6 tests ... OK
```


---

## 十二、第 8 步：源码树里跑全量 75 个测试（约 5 分钟）

**这一步解决什么问题**：搬家、改导入、改配置、改测试之后，先在源码树里确认「原来 69 个测试一个没少，新加 6 个也全绿」。源码树模式是主环境（可编辑安装 + 当前目录 `code/`），跑得最快，适合改代码时反复跑。

**新增或改动什么**：不改代码，只跑测试并记录数字。

命令：`python -m unittest discover -s assistant34/tests -t .`（输出存到 `lessons/_out36_tests.txt`）

```text
$ python -m unittest discover -s assistant34/tests -t .
...........................................................................
----------------------------------------------------------------------
Ran 75 tests in 2.817s

OK

$ 每个测试模块单独计数（unittest loader）
test_config      15 个
test_service     17 个
test_http        24 个
test_regression   6 个
test_delivery     7 个
test_packaging    6 个
```

**验证点**：`Ran 75 tests` / `OK`。75 = 69 + 6 的来路：

| 测试模块 | 个数 | 第 36 课变化 |
|---|---|---|
| `test_config.py` | 15 | 没改（3 条文件名断言自动适配新默认路径） |
| `test_service.py` | 17 | 没改 |
| `test_http.py` | 24 | 没改 |
| `test_regression.py` | 6 | 改 1 行导入（`OLD` 走 `legacy`）+ 版本断言 2.2.0 |
| `test_delivery.py` | 7 | 升级成「源码树 / 安装态」双通道 + 版本 2.2.0 |
| `test_packaging.py` | 6 | **新增**：无桥接 / 无绝对导入 / legacy 27 / assets / 包内加载 / 隔离子进程 |
| 合计 | **75** | 69 + 6 |

注意 `test_regression` 里那 19 条消息的对照：`OLD` 是 `assistant34.legacy.day32_assistant`（第 32 课原文件，只改了导入路径），`new` 是包化后的 `assistant34.handle`。**两边都住进包里、都用同一套 `legacy` 底座，19 条仍然逐字相同**——说明「搬家」没有顺手改掉任何业务行为。

---

## 十三、第 9 步：全新隔离 venv 里 `pip install .` 验收（约 20 分钟）

**这一步解决什么问题**：源码树全绿只能证明「在自家能跑」。真正要证明的是：**把包复制到别人的 `site-packages`，脱离 `code/`，它照样能 import、能回答、能跑 75 个测试、命令行能用、日志不污染安装目录。**

**新增或改动什么**：新增 `code/day36_venv_check.py`。它在同一个 `.venv36` 里按顺序做 7 件事，每一步都把结果写进 `code/交付数据36.json` 供后面的自检核对：

1. 建 `.venv36`（已存在就复用），确认解释器版本；
2. 卸载已有包 → 装旧轮子 `2.1.0` → 从临时无关目录用 `-I` 跑 `import assistant34` → 记下退出码 1 和报错 `ModuleNotFoundError: No module named 'day30_data'`；
3. 卸载旧版 → 在 `code/` 下执行 `pip install .`（**不加 `-e`**，非可编辑）→ 记下 `Successfully installed shop-assistant-2.2.0`；
4. 在无关目录用 `-I` 跑一段探针代码：版本、包路径、legacy 路径、assets 路径、`handle('M03')` 回答、默认首页是否存在、日志默认路径；
5. 跑 `shop-assistant.exe --version` 和 `python -I -m assistant34 --ask "番茄还有货吗？"`，并检查日志文件出现在**运行目录**而不是 `site-packages`；
6. 在无关目录跑「安装后的 75 个测试」：`-s <site-packages>/assistant34/tests -t <site-packages>`；
7. `pip show shop-assistant` 看版本与安装位置。

### 完整代码：`code/day36_venv_check.py`

```python
# -*- coding: utf-8 -*-
"""
day36_venv_check.py —— 全新隔离 venv 验收：同一个新环境，先装旧版看它怎么挂，再装新版看它怎么过

为什么要建「全新 venv」：
    主环境 code/ 里装着可编辑版（pip install -e .），而且当前目录就是 code/，
    老模块、数据文件、pyproject 全在旁边——在主环境测「能不能独立运行」是自欺欺人。
    新建一个空 venv，里面只有 pip，没有 code/ 在 sys.path 里，
    再故意从「无关目录」用隔离模式（-I）运行，才能证明包真的自给自足。

验收流程（全部真实执行，输出写进 交付数据36.json 供 day36_check.py 核对）：
    ① 建 .venv36（已存在就复用）
    ② 装旧轮子 shop_assistant-2.1.0-py3-none-any.whl → 从无关目录 import → 记录报错
    ③ 卸载旧版 → 在 code/ 下 `pip install .`（非可编辑）→ 记录 Successfully installed
    ④ 从无关目录验证：版本 / 包路径 / legacy 路径 / assets 路径 / handle 回答 / 首页 / 日志位置
    ⑤ 验证命令行：shop-assistant.exe --version、python -m assistant34 --ask
    ⑥ 在无关目录跑「安装后的 75 个测试」
    ⑦ pip show 看安装位置

用法：
    python day36_venv_check.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(HERE, ".venv36")
VPY = os.path.join(VENV, "Scripts", "python.exe")
VEXE = os.path.join(VENV, "Scripts", "shop-assistant.exe")
SP = os.path.join(VENV, "Lib", "site-packages")
OLD_WHL = os.path.join(HERE, "dist", "shop_assistant-2.1.0-py3-none-any.whl")
OUT_JSON = os.path.join(HERE, "交付数据36.json")


def run(cmd, cwd=None, timeout=300):
    """统一跑子进程：强制 UTF-8，返回 (returncode, stdout, stderr)。"""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=env)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def last_line(text):
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def find_line(text, keyword):
    for ln in text.splitlines():
        if keyword in ln:
            return ln.strip()
    return ""


def main():
    data = {"venv": ".venv36"}

    # ---------- ① 建 venv ----------
    if not os.path.isfile(VPY):
        rc, out, err = run([sys.executable, "-m", "venv", VENV])
        assert rc == 0, err
    rc, out, _ = run([VPY, "--version"])
    data["python"] = out
    print("① 隔离 venv：%s（%s）" % (VENV, out))

    # ---------- ② 装旧版 2.1.0，复现失败 ----------
    run([VPY, "-m", "pip", "uninstall", "-y", "shop-assistant"])
    rc, out, err = run([VPY, "-m", "pip", "install", OLD_WHL])
    assert rc == 0, err
    data["old_install"] = find_line(out, "Successfully installed") or last_line(out)

    tmp = tempfile.mkdtemp(prefix="venv36_run_")
    try:
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c",
                            "import assistant34; print(assistant34.__version__)"], cwd=tmp)
        data["old_import_rc"] = rc
        data["old_import_error"] = last_line(err) or out
        print("② 旧版 2.1.0 从无关目录 import：退出码 %d，报错：%s" % (rc, data["old_import_error"]))

        # ---------- ③ 卸载旧版，非可编辑安装新版 ----------
        run([VPY, "-m", "pip", "uninstall", "-y", "shop-assistant"])
        rc, out, err = run([VPY, "-m", "pip", "install", "."], cwd=HERE, timeout=600)
        assert rc == 0, err
        data["new_install"] = find_line(out, "Successfully installed") or last_line(out)
        print("③ 新版 pip install .（非可编辑）：%s" % data["new_install"])

        # ---------- ④ 无关目录验证 ----------
        probe = (
            "import json, os, assistant34\n"
            "from assistant34 import resources\n"
            "from assistant34.legacy import day30_data as D30, day16_clean as C16\n"
            "r = assistant34.handle('M03', '番茄还有货吗？')\n"
            "cfg = assistant34.Config()\n"
            "info = {\n"
            "  'version': assistant34.__version__,\n"
            "  'pkg_file': assistant34.__file__,\n"
            "  'legacy_file': D30.__file__,\n"
            "  'asset_file': resources.asset_path('停用词.txt'),\n"
            "  'stopwords': len(C16.STOPWORDS),\n"
            "  'route': r['route'], 'reply': r['reply'],\n"
            "  'page_exists': os.path.isfile(cfg.page_path),\n"
            "  'page_path': cfg.page_path,\n"
            "  'log_path': cfg.log_path,\n"
            "}\n"
            "print(json.dumps(info, ensure_ascii=False))\n"
        )
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c", probe], cwd=tmp)
        assert rc == 0, err
        info = json.loads(last_line(out))
        data["new_probe"] = info
        print("④ 新版从无关目录 import：版本 %s" % info["version"])
        print("   包路径  ：%s" % info["pkg_file"])
        print("   legacy  ：%s" % info["legacy_file"])
        print("   资产    ：%s" % info["asset_file"])
        print("   问答    ：[%s] %s" % (info["route"], info["reply"]))
        print("   首页存在：%s ｜ 日志默认：%s" % (info["page_exists"], info["log_path"]))

        # ---------- ⑤ 命令行 ----------
        rc, out, err = run([VEXE, "--version"], cwd=tmp)
        data["console_version"] = out or err
        rc2, out2, err2 = run([VPY, "-I", "-X", "utf8", "-m", "assistant34", "--ask", "番茄还有货吗？"], cwd=tmp)
        data["ask_rc"] = rc2
        data["ask_output"] = [ln for ln in out2.splitlines() if ln.strip()]
        data["log_created_in_cwd"] = os.path.isfile(os.path.join(tmp, "服务日志34.log"))
        data["log_polluted_site_packages"] = os.path.isfile(os.path.join(SP, "服务日志34.log"))
        print("⑤ shop-assistant.exe --version → %s" % data["console_version"])
        print("   python -m assistant34 --ask → %s" % " / ".join(data["ask_output"]))
        print("   日志写进运行目录：%s ｜ 污染 site-packages：%s" % (
            data["log_created_in_cwd"], data["log_polluted_site_packages"]))

        # ---------- ⑥ 安装后的 75 个测试 ----------
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-m", "unittest", "discover",
                            "-s", os.path.join(SP, "assistant34", "tests"), "-t", SP], cwd=tmp)
        m = re.search(r"Ran (\d+) tests in ([\d.]+)s", out + "\n" + err)
        data["tests"] = {
            "rc": rc,
            "ran": int(m.group(1)) if m else 0,
            "seconds": float(m.group(2)) if m else 0.0,
            "ok": ("OK" in (out + err).splitlines()[-1]) if (out + err).splitlines() else False,
            "tail": [ln for ln in (out + "\n" + err).splitlines() if ln.strip()][-3:],
        }
        print("⑥ 安装态 75 个测试：Ran %d tests in %.3fs，rc=%d，结果=%s" % (
            data["tests"]["ran"], data["tests"]["seconds"], rc,
            "OK" if data["tests"]["ok"] else "FAILED"))

        # ---------- ⑦ pip show ----------
        rc, out, err = run([VPY, "-m", "pip", "show", "shop-assistant"])
        data["pip_show"] = {
            "version": find_line(out, "Version:"),
            "location": find_line(out, "Location:"),
        }
        print("⑦ pip show：%s ｜ %s" % (data["pip_show"]["version"], data["pip_show"]["location"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("已写入：%s" % OUT_JSON)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 真实运行输出

命令：`python day36_venv_check.py`（输出存到 `lessons/_out36_venv.txt`）

```text
① 隔离 venv：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36（Python 3.13.14）
② 旧版 2.1.0 从无关目录 import：退出码 1，报错：ModuleNotFoundError: No module named 'day30_data'
③ 新版 pip install .（非可编辑）：Successfully installed shop-assistant-2.2.0
④ 新版从无关目录 import：版本 2.2.0
   包路径  ：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages\assistant34\__init__.py
   legacy  ：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages\assistant34\legacy\day30_data.py
   资产    ：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages\assistant34\assets\停用词.txt
   问答    ：[task] 查库存(番茄)=番茄 还剩 十份
   首页存在：True ｜ 日志默认：C:\Users\ADMINI~1\AppData\Local\Temp\venv36_run_m7fybbum\服务日志34.log
⑤ shop-assistant.exe --version → assistant34 2.2.0
   python -m assistant34 --ask → [W0001] 去向=task 意图=stock_check / 助手：查库存(番茄)=番茄 还剩 十份
   日志写进运行目录：True ｜ 污染 site-packages：False
⑥ 安装态 75 个测试：Ran 75 tests in 2.945s，rc=0，结果=OK
⑦ pip show：Version: 2.2.0 ｜ Location: C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages
已写入：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\交付数据36.json
```

### 怎么读这份输出

| 行 | 关键信息 | 为什么重要 |
|---|---|---|
| ① | Python 3.13.14，`.venv36` | 全新环境，只有 pip |
| ② | 退出码 1：`ModuleNotFoundError: No module named 'day30_data'` | 旧版 2.1.0 的真实故障，作为对照基线 |
| ③ | `Successfully installed shop-assistant-2.2.0` | `pip install .` 非可编辑安装成功（第 35 课在这里失败） |
| ④ | 版本 2.2.0；包路径在 `.venv36\Lib\site-packages\assistant34\__init__.py`；legacy 路径也在 site-packages；资产在 `assets\停用词.txt`；回答 `查库存(番茄)=番茄 还剩 十份`；首页存在 `True`；日志默认写临时目录 | 包真的脱离 `code/` 独立运行了 |
| ⑤ | `shop-assistant.exe --version` → `assistant34 2.2.0`；`--ask` 两行输出；`日志写进运行目录：True`、`污染 site-packages：False` | 命令行入口可用；`config.py` 的路径修正生效 |
| ⑥ | `Ran 75 tests in 2.945s`，rc=0，结果 OK | **同一套 75 个测试在安装态全绿**（含双通道 `test_delivery` 与 6 个打包测试） |
| ⑦ | `Version: 2.2.0`，Location 在 `.venv36\Lib\site-packages` | `pip show` 读的是 wheel 的 METADATA |

> 记住：**`-I`（isolated mode）会忽略 `PYTHONPATH`、用户 site-packages，也不把当前目录放进 `sys.path`。** 用它跑通，才排除「其实是当前目录里的 `code/` 在帮忙」的可能。

关于 `python -I -m unittest discover -s <site-packages>/assistant34/tests -t <site-packages>` 这条命令：`-s` 是测试文件所在目录（安装后的 `assistant34/tests`），`-t` 是顶层目录（`site-packages`，这样测试模块名才是 `assistant34.tests.test_xxx`，包内相对导入才成立）。在源码树里对应的是 `-s assistant34/tests -t .`。

---

## 十四、第 10 步：产真 wheel 并解剖装箱单 `RECORD`（约 15 分钟）

**这一步解决什么问题**：`pip install .` 用到的轮子是在临时目录现打的，没留下来。交付物需要一个**可分发、可拷给别人、可离线安装**的 `.whl` 文件，并且要能自证「行李一件没少」——这就是 `RECORD`。

**新增或改动什么**：

1. 在 `code/` 下执行 `python -m pip wheel . --no-deps -w dist`，产出 `dist/shop_assistant-2.2.0-py3-none-any.whl`（156,203 字节；`dist/` 里还留着第 35 课的 2.1.0 轮子 49,196 字节，正好对比）；
2. 新增 `code/day36_wheel_inspect.py`：把 wheel 当 zip 打开，做四件事——
   - 按目录分类统计（包源码 / legacy / assets / tests / dist-info）；
   - 按 `RECORD` 逐条重算 sha256 并比对（`sha256=` 后面的值 = base64url 编码的摘要，去掉末尾 `=` 填充）；
   - 列出 `assets/` 全部文件与 `legacy/` 抽样，证明数据真的在箱子里；
   - 与 2.1.0 轮子逐项对比。

### 完整代码：`code/day36_wheel_inspect.py`

```python
# -*- coding: utf-8 -*-
"""
day36_wheel_inspect.py —— 解剖真 wheel：装箱单 RECORD 核对 + 2.1.0 与 2.2.0 对比

wheel（.whl）本质是一个 zip 压缩包，里面有两类东西：
    ① 真正要装进 site-packages 的代码与数据（assistant34/...）
    ② dist-info/ 里的「证件」：METADATA（身份证）、WHEEL（打包元信息）、
       entry_points.txt（命令行入口）、RECORD（装箱单：每个文件的 sha256 + 字节数）

RECORD 为什么重要：
    pip 安装时会照着 RECORD 把文件一个个放好；卸载时照着它删干净。
    RECORD 里的哈希是 base64url 编码的 sha256（末尾的 = 去掉）。
    本脚本按 RECORD 把每个文件重新算一遍哈希——全对才说明「装箱单和箱子里的东西一致」。

用法：
    python day36_wheel_inspect.py                       # 只看 2.2.0（默认）
    python day36_wheel_inspect.py --compare             # 再和 2.1.0 对比
"""
import base64
import csv
import hashlib
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
NEW_WHL = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
OLD_WHL = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")


def classify(name):
    """把一个条目分到 6 类之一，方便统计。"""
    if ".dist-info/" in name:
        return "dist-info 证件"
    if "/legacy/" in name:
        return "legacy 老模块"
    if "/assets/" in name:
        return "assets 数据"
    if "/tests/" in name:
        return "tests 测试"
    if name.endswith(".py"):
        return "包源码 .py"
    return "其他"


def inspect(path):
    """返回统计字典，并打印解剖结果。"""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        record_name = next(n for n in names if n.endswith(".dist-info/RECORD"))
        record_rows = list(csv.reader(io.StringIO(z.read(record_name).decode("utf-8"))))

        # ---- ① 按 RECORD 逐个核对哈希 ----
        ok = bad = 0
        record_map = {}
        for row in record_rows:
            if not row:
                continue
            fname = row[0]
            digest = row[1] if len(row) > 1 else ""
            record_map[fname] = digest
            if fname == record_name:                # RECORD 自己不记自己的哈希
                continue
            data = z.read(fname)
            if digest.startswith("sha256="):
                want = digest[len("sha256="):].rstrip("=")
                got = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")
                if want == got:
                    ok += 1
                else:
                    bad += 1
            else:
                ok += 1                              # 没有哈希的条目（极少）算通过

        # ---- ② 分类统计 ----
        cats = {}
        for i in infos:
            c = classify(i.filename)
            a, b = cats.get(c, (0, 0))
            cats[c] = (a + 1, b + i.file_size)
        raw_total = sum(i.file_size for i in infos)
        comp_total = sum(i.compress_size for i in infos)
        wheel_size = os.path.getsize(path)

        print("文件：%s" % os.path.basename(path))
        print("条目：%d 个 ｜ 原始 %d 字节 ｜ 压缩后 %d 字节 ｜ 整包 %d 字节" % (
            len(infos), raw_total, comp_total, wheel_size))
        print("压缩流占比：%.1f%%（%d ÷ %d） ｜ 整包占比：%.1f%%（%d ÷ %d）" % (
            100.0 * comp_total / raw_total, comp_total, raw_total,
            100.0 * wheel_size / raw_total, wheel_size, raw_total))
        print()
        print("分类统计：")
        for c in ("包源码 .py", "legacy 老模块", "assets 数据", "tests 测试", "dist-info 证件", "其他"):
            if c in cats:
                print("   %-14s %3d 个 ｜ 原始 %8d 字节" % (c, cats[c][0], cats[c][1]))
        print()

        # ---- ③ 列出 assets 与 legacy 的一部分，证明它们真的在箱子里 ----
        assets = sorted(n for n in names if "/assets/" in n)
        legacy = sorted(n for n in names if "/legacy/" in n and n.endswith(".py"))
        tests = sorted(n for n in names if "/tests/" in n and n.endswith(".py"))
        print("assets 数据文件（%d 个）：" % len(assets))
        for n in assets:
            print("   %s  (%d 字节)" % (n.split("assistant34/", 1)[1], z.getinfo(n).file_size))
        print("legacy .py（%d 个 = 27 个老模块 + 1 个 __init__.py，前 5 个 + 后 2 个）：" % len(legacy))
        short = [n.split("assistant34/", 1)[1] for n in legacy]
        for n in short[:5] + ["..."] + short[-2:]:
            print("   %s" % n)
        print()

        # ---- ④ RECORD 核对结果 ----
        print("RECORD 装箱单核对：共 %d 条记录（含 RECORD 自己 1 条）" % len(record_rows))
        print("   哈希校验通过 %d 个 ｜ 不通过 %d 个" % (ok, bad))
        sample = [r for r in record_rows if "/assets/" in r[0] or "/legacy/day30_data.py" in r[0]]
        print("   抽样 3 条 RECORD 原文（路径, 哈希, 字节数）：")
        for r in sample[:3]:
            print("     %s | %s | %s" % (r[0].split("assistant34/", 1)[-1], r[1][:28] + "...", r[2]))
        print()

        return {
            "name": os.path.basename(path),
            "entries": len(infos), "raw": raw_total, "comp": comp_total, "wheel": wheel_size,
            "cats": cats, "assets": len(assets), "legacy": len(legacy), "tests": len(tests),
            "record_rows": len(record_rows), "hash_ok": ok, "hash_bad": bad,
            "wheel_meta": z.read(next(n for n in names if n.endswith(".dist-info/WHEEL"))).decode("utf-8"),
        }


def main():
    compare = "--compare" in sys.argv
    print("=" * 78)
    new = inspect(NEW_WHL)
    print("WHEEL 元信息（dist-info/WHEEL）：")
    for ln in new["wheel_meta"].strip().splitlines():
        print("   " + ln)
    print("=" * 78)
    if compare and os.path.isfile(OLD_WHL):
        print()
        print("【对比】2.1.0（第 35 课） vs 2.2.0（第 36 课）")
        with zipfile.ZipFile(OLD_WHL) as z:
            infos = z.infolist()
            old = {
                "entries": len(infos),
                "raw": sum(i.file_size for i in infos),
                "comp": sum(i.compress_size for i in infos),
                "wheel": os.path.getsize(OLD_WHL),
                "assets": sum(1 for i in infos if "/assets/" in i.filename),
                "legacy": sum(1 for i in infos if "/legacy/" in i.filename and i.filename.endswith(".py")),
                "tests": sum(1 for i in infos if "/tests/" in i.filename and i.filename.endswith(".py")),
            }
        print("   %-12s %10s %10s" % ("指标", "2.1.0", "2.2.0"))
        rows = [
            ("条目数", "entries"), ("原始字节", "raw"), ("压缩流字节", "comp"), ("整包字节", "wheel"),
            ("assets 文件", "assets"), ("legacy .py", "legacy"), ("测试文件", "tests"),
        ]
        for label, key in rows:
            print("   %-12s %10d %10d" % (label, old[key], new[key]))
        print("   多出来的字节主要花在：27 个老模块 + 17 个 assets 文件 + 1 个新测试文件")
        print("   （测试文件数 %d → %d：新增 test_packaging.py）" % (old["tests"], new["tests"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 真实运行输出

命令：`python day36_wheel_inspect.py --compare`（输出存到 `lessons/_out36_wheel.txt`）

```text
==============================================================================
文件：shop_assistant-2.2.0-py3-none-any.whl
条目：68 个 ｜ 原始 359927 字节 ｜ 压缩后 146427 字节 ｜ 整包 156203 字节
压缩流占比：40.7%（146427 ÷ 359927） ｜ 整包占比：43.4%（156203 ÷ 359927）

分类统计：
   包源码 .py         11 个 ｜ 原始    70737 字节
   legacy 老模块      28 个 ｜ 原始   211027 字节
   assets 数据       17 个 ｜ 原始    11315 字节
   tests 测试         7 个 ｜ 原始    49354 字节
   dist-info 证件     5 个 ｜ 原始    17494 字节

assets 数据文件（17 个）：
   assets/day33_page.html  (3324 字节)
   assets/停用词.txt  (718 字节)
   assets/团长留言80.csv  (3822 字节)
   assets/标注留言.csv  (2623 字节)
   assets/留言/2026-11-01_001.txt  (102 字节)
   assets/留言/2026-11-01_002.txt  (54 字节)
   assets/留言/2026-11-02_003.txt  (57 字节)
   assets/留言/2026-11-02_004.txt  (60 字节)
   assets/留言/2026-11-03_005.txt  (63 字节)
   assets/留言/2026-11-03_006.txt  (48 字节)
   assets/留言/2026-11-04_007.txt  (45 字节)
   assets/留言/2026-11-04_008.txt  (62 字节)
   assets/留言/2026-11-05_009.txt  (97 字节)
   assets/留言/2026-11-05_010.txt  (51 字节)
   assets/留言/2026-11-06_011.txt  (63 字节)
   assets/留言/2026-11-06_012.txt  (57 字节)
   assets/留言/说明.md  (69 字节)
legacy .py（28 个 = 27 个老模块 + 1 个 __init__.py，前 5 个 + 后 2 个）：
   legacy/__init__.py
   legacy/day16_clean.py
   legacy/day17_data.py
   legacy/day17_tfidf.py
   legacy/day18_data.py
   ...
   legacy/day32_router.py
   legacy/day32_task.py

RECORD 装箱单核对：共 68 条记录（含 RECORD 自己 1 条）
   哈希校验通过 67 个 ｜ 不通过 0 个
   抽样 3 条 RECORD 原文（路径, 哈希, 字节数）：
     assets/day33_page.html | sha256=pI2qyg6sZQ3Xh5_VYbtSA... | 3324
     assets/停用词.txt | sha256=qbNK4lQy6o7VwdzHw48uw... | 718
     assets/团长留言80.csv | sha256=x9Y5U5B_UZSpJElx3aGE9... | 3822

WHEEL 元信息（dist-info/WHEEL）：
   Wheel-Version: 1.0
   Generator: setuptools (84.2.1)
   Root-Is-Purelib: true
   Tag: py3-none-any
==============================================================================

【对比】2.1.0（第 35 课） vs 2.2.0（第 36 课）
   指标                2.1.0      2.2.0
   条目数                  21         68
   原始字节             117500     359927
   压缩流字节             46352     146427
   整包字节              49196     156203
   assets 文件             0         17
   legacy .py            0         28
   测试文件                  6          7
   多出来的字节主要花在：27 个老模块 + 17 个 assets 文件 + 1 个新测试文件
   （测试文件数 6 → 7：新增 test_packaging.py）
```

### 拆解：wheel 里到底装了什么

| 类别 | 个数 | 原始字节 | 占比 | 说明 |
|---|---|---|---|---|
| 包源码 `.py` | 11 | 70,737 | 19.7% | `__init__` / `__main__` / 8 个业务模块 / `resources.py` |
| `legacy` 老模块 | 28 | 211,027 | 58.6% | 27 个老模块 + `legacy/__init__.py`，是 wheel 里最大的一块 |
| `assets` 数据 | 17 | 11,315 | 3.1% | 停用词 + 2 个 CSV + 12 条留言 + `说明.md` + 首页 HTML |
| `tests` 测试 | 7 | 49,354 | 13.7% | 6 个测试模块 + `tests/__init__.py`（装好后能直接跑安装态测试） |
| `dist-info` 证件 | 5 | 17,494 | 4.9% | `METADATA` / `WHEEL` / `entry_points.txt` / `top_level.txt` / `RECORD` |
| 合计 | **68** | **359,927** | 100% | 压缩流 146,427（40.7%）；整包 156,203（43.4%）；zip 目录开销 9,776 字节 |

`RECORD` 的格式是 CSV，每行三列：`路径, sha256=xxx, 字节数`。本课核对结果：**68 条记录（67 个文件 + `RECORD` 自己 1 条），67 个哈希全部通过、0 失败**。`RECORD` 自己那行的哈希是空的——它没法把「自己的哈希」写进自己肚子里，这是规范允许的。

`WHEEL` 里的两行关键信息：

```text
Generator: setuptools (84.2.1)
Root-Is-Purelib: true
Tag: py3-none-any
```

`Root-Is-Purelib: true` + `py3-none-any` = 纯 Python、不依赖 C 扩展、任意平台任意 Python 3 都能装。`dist.entry_points` 里的 `shop-assistant = assistant34.__main__:main` 会被 pip 变成 `.venv36/Scripts/shop-assistant.exe`。

**验证点**：`68 个条目`、`assets 17`、`legacy 28`、`哈希校验通过 67 个 ｜ 不通过 0 个`；对比 2.1.0：21 → 68 条目、49,196 → 156,203 字节（3.18 倍）。

> 记住：**wheel = zip + 约定目录（包文件 + `*.dist-info/`）。** 拿到任何 `.whl`，改后缀为 `.zip` 就能解压看内容；`RECORD` 是它的装箱单，`METADATA` 是身份证（`pip show` 读它），`entry_points.txt` 决定装完多出哪些命令。


---

## 十五、第 11 步：前后对照、手算与 10 个坑（约 25 分钟）

### 11.1 前后对照：2.1.0 vs 2.2.0

**解决什么问题**：用一张表说清「这一课到底改了什么、没改什么」。每一格都来自真实文件（`lessons/_bak_pkg35/` 备份的 2.1.0 包、当前 `code/assistant34/`、两个 wheel、`交付数据36.json`），不是手填。

**新增**：`code/day36_compare.py`。

```python
# -*- coding: utf-8 -*-
"""
day36_compare.py —— 前后对照：2.1.0（第 35 课，只能 -e） vs 2.2.0（第 36 课，可独立分发）

对照的每一行都来自真实文件或真实运行结果，不是手填的：
    · 2.1.0 的包快照：lessons/_bak_pkg35/assistant34/（第 35 课结束时的原件）
    · 2.2.0 的包    ：code/assistant34/
    · 两个 wheel    ：code/dist/
    · 隔离 venv 实测：code/交付数据36.json

用法：
    python day36_compare.py
"""
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OLD_PKG = os.path.join(BASE, "lessons", "_bak_pkg35", "assistant34")
NEW_PKG = os.path.join(HERE, "assistant34")
DIST = os.path.join(HERE, "dist")
OLD_WHL = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
NEW_WHL = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def count_py(pkg_dir, sub=None):
    root = os.path.join(pkg_dir, sub) if sub else pkg_dir
    n = 0
    for r, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        n += sum(1 for f in files if f.endswith(".py"))
    return n


def count_files(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(len(fs) for _r, _d, fs in os.walk(folder))


def sys_path_lines(pkg_dir):
    """数 __init__.py 里真正操作 sys.path 的代码行数（`sys.path.append(...)` 或 `in sys.path` 判断）。"""
    p = os.path.join(pkg_dir, "__init__.py")
    n = 0
    for ln in open(p, encoding="utf-8").read().splitlines():
        s = ln.strip()
        if s.startswith("#"):
            continue
        if "sys.path.append" in s or "sys.path.insert" in s or "in _sys.path" in s or "in sys.path" in s:
            n += 1
    return n


def wheel_info(path):
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        return {
            "entries": len(infos),
            "wheel": os.path.getsize(path),
            "assets": sum(1 for i in infos if "/assets/" in i.filename),
            "legacy": sum(1 for i in infos if "/legacy/" in i.filename and i.filename.endswith(".py")),
        }


def main():
    data = json.load(open(DATA_JSON, encoding="utf-8"))
    probe = data.get("new_probe", {})
    w_old, w_new = wheel_info(OLD_WHL), wheel_info(NEW_WHL)

    rows = [
        ("包内 .py 文件数", "%d 个（门面 + tests）" % count_py(OLD_PKG), "%d 个（含 legacy 28 + 新 resources.py）" % count_py(NEW_PKG)),
        ("包内老模块", "0 个（全在 code/ 外面）", "%d 个（assistant34/legacy/）" % (count_py(NEW_PKG, "legacy") - 1)),
        ("包内数据文件", "0 个", "%d 个（assistant34/assets/）" % count_files(os.path.join(NEW_PKG, "assets"))),
        ("sys.path 桥接", "%d 行（__init__.py）" % sys_path_lines(OLD_PKG), "%d 行（已删除）" % sys_path_lines(NEW_PKG)),
        ("包外本地依赖闭包", "11 直接 / 27 闭包", "0 / 0"),
        ("wheel 条目数", "%d" % w_old["entries"], "%d" % w_new["entries"]),
        ("wheel 整包字节", "%d" % w_old["wheel"], "%d" % w_new["wheel"]),
        ("wheel 内 assets", "%d" % w_old["assets"], "%d" % w_new["assets"]),
        ("wheel 内 legacy .py", "%d" % w_old["legacy"], "%d" % w_new["legacy"]),
        ("pip install . 隔离 venv", "失败：%s" % data.get("old_import_error", "ModuleNotFoundError"),
         "成功：%s" % data.get("new_install", "Successfully installed shop-assistant-2.2.0")),
        ("无关目录 import", "ModuleNotFoundError", "版本 %s" % probe.get("version", "2.2.0")),
        ("首页 page_path", "code/day33_page.html（脱离 code/ 不存在）", "assets/day33_page.html（存在：%s）" % probe.get("page_exists")),
        ("日志默认位置", "code/（装好后变 site-packages）", "运行目录（site-packages 未被污染：%s）" % (not data.get("log_polluted_site_packages", True))),
        ("测试数量", "69 个（62 + 7 交付）", "75 个（69 + 6 打包）"),
        ("安装态测试", "跑不起来（import 就挂）", "Ran %d tests，%s" % (
            data.get("tests", {}).get("ran", 75), "OK" if data.get("tests", {}).get("ok") else "FAILED")),
        ("行为回归", "基线：19/19 逐字", "仍 19/19 逐字（test_regression 守着）"),
    ]

    print("%-22s | %-38s | %s" % ("维度", "2.1.0（第 35 课）", "2.2.0（第 36 课）"))
    print("-" * 108)
    for a, b, c in rows:
        print("%-22s | %-38s | %s" % (a, b, c))
    print("-" * 108)
    print("结论：行为一字未改（19/19 回归），交付形态从「只能本机 -e」变成「装到哪都能跑」；")
    print("      代价是 wheel 从 %d 字节胖到 %d 字节（3.18 倍），其中 58.6%% 是老模块源码。" % (
        w_old["wheel"], w_new["wheel"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

真实输出（存到 `lessons/_out36_compare.txt`）：

```text
维度                     | 2.1.0（第 35 课）                          | 2.2.0（第 36 课）
------------------------------------------------------------------------------------------------------------
包内 .py 文件数             | 16 个（门面 + tests）                       | 46 个（含 legacy 28 + 新 resources.py）
包内老模块                  | 0 个（全在 code/ 外面）                       | 27 个（assistant34/legacy/）
包内数据文件                 | 0 个                                    | 17 个（assistant34/assets/）
sys.path 桥接            | 2 行（__init__.py）                       | 0 行（已删除）
包外本地依赖闭包               | 11 直接 / 27 闭包                          | 0 / 0
wheel 条目数              | 21                                     | 68
wheel 整包字节             | 49196                                  | 156203
wheel 内 assets         | 0                                      | 17
wheel 内 legacy .py     | 0                                      | 28
pip install . 隔离 venv  | 失败：ModuleNotFoundError: No module named 'day30_data' | 成功：Successfully installed shop-assistant-2.2.0
无关目录 import            | ModuleNotFoundError                    | 版本 2.2.0
首页 page_path           | code/day33_page.html（脱离 code/ 不存在）     | assets/day33_page.html（存在：True）
日志默认位置                 | code/（装好后变 site-packages）              | 运行目录（site-packages 未被污染：True）
测试数量                   | 69 个（62 + 7 交付）                        | 75 个（69 + 6 打包）
安装态测试                  | 跑不起来（import 就挂）                        | Ran 75 tests，OK
行为回归                   | 基线：19/19 逐字                            | 仍 19/19 逐字（test_regression 守着）
------------------------------------------------------------------------------------------------------------
结论：行为一字未改（19/19 回归），交付形态从「只能本机 -e」变成「装到哪都能跑」；
      代价是 wheel 从 49196 字节胖到 156203 字节（3.18 倍），其中 58.6% 是老模块源码。
```

看这张表要抓住三行：

- **行为没改**：最后一行「19/19 逐字」——`test_regression` 守着；`handle` 的 `route` / `intent` / `reply` 一字未变。
- **交付形态变了**：`pip install .` 从失败变成功；无关目录 import 从报错变 2.2.0；首页与日志位置从「依赖 `code/`」变成「随包走 / 写运行目录」。
- **代价是体积**：wheel 49,196 → 156,203 字节（3.18 倍），其中 58.6% 是 27 个老模块的源码。花 10.7 万字节换「装到哪都能跑」，对交付物来说很便宜。

### 11.2 手算：把搬家账、体积账、概率账摊开

**解决什么问题**：课文里的百分比不是拍脑袋写的，每个都写出算式，拿计算器能按出来。

**新增**：`code/day36_handcalc.py`。

```python
# -*- coding: utf-8 -*-
"""
day36_handcalc.py —— 第 36 课手算：把搬家账、体积账、概率账摊开算

数学不好没关系，这里每个数都写出「算式 → 中间值 → 结果」，用计算器按一遍就能复现。
数据来源：
    ① 交付数据36.json（day36_venv_check.py 实测）
    ② dist/ 下两个 wheel 的 zip 信息（2.1.0 与 2.2.0）
    ③ day36_scan_closure.py 的闭包数字（直接 11 / 闭包 27）

用法：
    python day36_handcalc.py
"""
import json
import math
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
WHL_NEW = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
WHL_OLD = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def wheel_stats(path):
    """读 wheel（zip）的条目统计：条目数、原始字节、压缩流字节、整包字节。"""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        return {
            "entries": len(infos),
            "raw": sum(i.file_size for i in infos),
            "comp": sum(i.compress_size for i in infos),
            "wheel": os.path.getsize(path),
            "cats": {},          # 分类：名字 -> (个数, 原始字节)
        }


def main():
    new = wheel_stats(WHL_NEW)
    old = wheel_stats(WHL_OLD)
    data = json.load(open(DATA_JSON, encoding="utf-8"))

    # ---------- 一、闭包账 ----------
    direct, closure, missed = 11, 27, 16
    print("一、闭包账：要搬多少箱子")
    print("   直接依赖 = %d 个（feedback 7 + router 2 新增 + task 2 + 测试 1，去重后 11）" % direct)
    print("   传递闭包 = %d 个" % closure)
    print("   漏搬     = %d − %d = %d 个，占闭包 %d ÷ %d = %.1f%%" % (
        closure, direct, missed, missed, closure, 100.0 * missed / closure))
    print("   闭包是直接依赖的 %d ÷ %d = %.2f 倍（只搬 11 个会漏掉一半以上）" % (closure, direct, closure / direct))
    print()

    # ---------- 二、wheel 组成账（2.2.0） ----------
    # 从 zip 里按目录重新分类，口径与 day36_wheel_inspect.py 一致
    cats = {}
    with zipfile.ZipFile(WHL_NEW) as z:
        for i in z.infolist():
            n = i.filename
            if ".dist-info/" in n:
                c = "dist-info"
            elif "/legacy/" in n:
                c = "legacy"
            elif "/assets/" in n:
                c = "assets"
            elif "/tests/" in n:
                c = "tests"
            else:
                c = "包源码"
            a, b = cats.get(c, (0, 0))
            cats[c] = (a + 1, b + i.file_size)
    print("二、wheel 组成账（2.2.0 原始 %d 字节 = 100%%）" % new["raw"])
    order = ["legacy", "包源码", "tests", "dist-info", "assets"]
    total_pct = 0.0
    for c in order:
        n, b = cats[c]
        pct = 100.0 * b / new["raw"]
        total_pct += pct
        print("   %-9s %2d 个 ｜ %7d 字节 ｜ 占比 %7d ÷ %d = %5.1f%%" % (c, n, b, b, new["raw"], pct))
    print("   五项占比合计 = %.1f%%（四舍五入误差 < 0.1%%）" % total_pct)
    print()

    # ---------- 三、压缩账 ----------
    print("三、压缩账：wheel 到底压掉了多少")
    comp_pct = 100.0 * new["comp"] / new["raw"]
    whole_pct = 100.0 * new["wheel"] / new["raw"]
    overhead = new["wheel"] - new["comp"]
    print("   压缩流占比 = %d ÷ %d = %.1f%%（省掉 %.1f%%）" % (
        new["comp"], new["raw"], comp_pct, 100.0 - comp_pct))
    print("   整包占比   = %d ÷ %d = %.1f%%（省掉 %.1f%%）" % (
        new["wheel"], new["raw"], whole_pct, 100.0 - whole_pct))
    print("   zip 目录等开销 = %d − %d = %d 字节，占原始 %.1f%%，占整包 %.1f%%" % (
        new["wheel"], new["comp"], overhead, 100.0 * overhead / new["raw"], 100.0 * overhead / new["wheel"]))
    print()

    # ---------- 四、新旧体积对比 ----------
    print("四、2.1.0 → 2.2.0 胖了多少")
    grow = new["wheel"] - old["wheel"]
    raw_grow = new["raw"] - old["raw"]
    print("   整包：%d → %d，多 %d 字节，是原来的 %d ÷ %d = %.2f 倍" % (
        old["wheel"], new["wheel"], grow, new["wheel"], old["wheel"], new["wheel"] / old["wheel"]))
    print("   原始：%d → %d，多 %d 字节（其中 legacy 28 个 .py 占 %d 字节）" % (
        old["raw"], new["raw"], raw_grow, cats["legacy"][1]))
    print("   每多搬 1 个老模块平均花掉原始 %d ÷ 27 = %.1f 字节（压缩后约 %.1f 字节）" % (
        cats["legacy"][1], cats["legacy"][1] / 27.0, (new["wheel"] - old["wheel"]) / 27.0))
    print()

    # ---------- 五、资产账 ----------
    n_assets, b_assets = cats["assets"]
    print("五、资产账：数据文件有多小")
    print("   assets %d 个文件 / %d 字节，平均每个 %d ÷ %d = %.1f 字节" % (
        n_assets, b_assets, b_assets, n_assets, b_assets / n_assets))
    print("   占原始 %.1f%%：花 %.1f%% 的体积换来「装到哪都能跑」，很划算" % (
        100.0 * b_assets / new["raw"], 100.0 * b_assets / new["raw"]))
    print()

    # ---------- 六、测试数账 ----------
    print("六、测试账：69 → 75")
    print("   新增 test_packaging 6 个：%d + %d = %d 个" % (69, 6, 75))
    print("   增幅 = %d ÷ %d = %.1f%%" % (6, 69, 100.0 * 6 / 69))
    ran = data.get("tests", {}).get("ran", 75)
    print("   安装态实测：Ran %d tests，结果 %s" % (ran, "OK" if data.get("tests", {}).get("ok") else "FAILED"))
    print()

    # ---------- 七、概率账：75 个测试全绿有多难 ----------
    print("七、概率账：假设每个测试「误报失败」的概率是 p，75 个全绿概率 = (1−p)^75")
    for p in (0.05, 0.01, 0.001):
        p75 = (1 - p) ** 75
        p69 = (1 - p) ** 69
        print("   p=%-5s → %s^75 = %.4f ｜ 对比 69 个：%s^69 = %.4f" % (
            p, round(1 - p, 3), p75, round(1 - p, 3), p69))
    print("   解读：单个测试越稳，数量越多越能守住质量；p=0.01 时 75 个全绿概率 0.99^75 = %.4f（约 %.0f%%）" % (
        0.99 ** 75, 100.0 * 0.99 ** 75))
    print("   注意：75 个测试里 6 个是新加的打包测试，它们专门盯「搬完家有没有漏东西」")
    print()

    # ---------- 八、RECORD 账 ----------
    rows = new["entries"]       # 每个文件在 RECORD 里一行，加上 RECORD 自己一行
    print("八、RECORD 账：装箱单核对")
    print("   zip 条目 %d 个 → RECORD 记录 %d 条（%d 个文件各 1 条 + RECORD 自己 1 条）" % (rows, rows, rows - 1))
    print("   校验通过 = %d ÷ %d = %.1f%%（RECORD 自己不校验哈希）" % (rows - 1, rows - 1, 100.0))
    print("   如果少打包 1 个 assets 文件，这里会少 1 条 → 测试 test_04 直接亮红灯")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

真实输出（存到 `lessons/_out36_handcalc.txt`）：

```text
一、闭包账：要搬多少箱子
   直接依赖 = 11 个（feedback 7 + router 2 新增 + task 2 + 测试 1，去重后 11）
   传递闭包 = 27 个
   漏搬     = 27 − 11 = 16 个，占闭包 16 ÷ 27 = 59.3%
   闭包是直接依赖的 27 ÷ 11 = 2.45 倍（只搬 11 个会漏掉一半以上）

二、wheel 组成账（2.2.0 原始 359927 字节 = 100%）
   legacy    28 个 ｜  211027 字节 ｜ 占比  211027 ÷ 359927 =  58.6%
   包源码       11 个 ｜   70737 字节 ｜ 占比   70737 ÷ 359927 =  19.7%
   tests      7 个 ｜   49354 字节 ｜ 占比   49354 ÷ 359927 =  13.7%
   dist-info  5 个 ｜   17494 字节 ｜ 占比   17494 ÷ 359927 =   4.9%
   assets    17 个 ｜   11315 字节 ｜ 占比   11315 ÷ 359927 =   3.1%
   五项占比合计 = 100.0%（四舍五入误差 < 0.1%）

三、压缩账：wheel 到底压掉了多少
   压缩流占比 = 146427 ÷ 359927 = 40.7%（省掉 59.3%）
   整包占比   = 156203 ÷ 359927 = 43.4%（省掉 56.6%）
   zip 目录等开销 = 156203 − 146427 = 9776 字节，占原始 2.7%，占整包 6.3%

四、2.1.0 → 2.2.0 胖了多少
   整包：49196 → 156203，多 107007 字节，是原来的 156203 ÷ 49196 = 3.18 倍
   原始：117500 → 359927，多 242427 字节（其中 legacy 28 个 .py 占 211027 字节）
   每多搬 1 个老模块平均花掉原始 211027 ÷ 27 = 7815.8 字节（压缩后约 3963.2 字节）

五、资产账：数据文件有多小
   assets 17 个文件 / 11315 字节，平均每个 11315 ÷ 17 = 665.6 字节
   占原始 3.1%：花 3.1% 的体积换来「装到哪都能跑」，很划算

六、测试账：69 → 75
   新增 test_packaging 6 个：69 + 6 = 75 个
   增幅 = 6 ÷ 69 = 8.7%
   安装态实测：Ran 75 tests，结果 OK

七、概率账：假设每个测试「误报失败」的概率是 p，75 个全绿概率 = (1−p)^75
   p=0.05  → 0.95^75 = 0.0213 ｜ 对比 69 个：0.95^69 = 0.0290
   p=0.01  → 0.99^75 = 0.4706 ｜ 对比 69 个：0.99^69 = 0.4998
   p=0.001 → 0.999^75 = 0.9277 ｜ 对比 69 个：0.999^69 = 0.9333
   解读：单个测试越稳，数量越多越能守住质量；p=0.01 时 75 个全绿概率 0.99^75 = 0.4706（约 47%）
   注意：75 个测试里 6 个是新加的打包测试，它们专门盯「搬完家有没有漏东西」

八、RECORD 账：装箱单核对
   zip 条目 68 个 → RECORD 记录 68 条（67 个文件各 1 条 + RECORD 自己 1 条）
   校验通过 = 67 ÷ 67 = 100.0%（RECORD 自己不校验哈希）
   如果少打包 1 个 assets 文件，这里会少 1 条 → 测试 test_04 直接亮红灯
```

手算要点逐条拆：

| 算式 | 过程 | 结果 | 意义 |
|---|---|---|---|
| 漏搬比例 | `(27 − 11) ÷ 27 = 16 ÷ 27` | 59.3% | 只搬直接依赖会漏掉一半以上 |
| 闭包倍数 | `27 ÷ 11` | 2.45 倍 | 闭包不是线性多几个，是翻倍 |
| legacy 占比 | `211,027 ÷ 359,927` | 58.6% | wheel 一多半体积是老模块源码 |
| 压缩流占比 | `146,427 ÷ 359,927` | 40.7% | 文本压缩后剩四成（省 59.3%） |
| 整包占比 | `156,203 ÷ 359,927` | 43.4% | 比压缩流多 9,776 字节 = zip 目录等开销（占整包 6.3%） |
| 体积倍数 | `156,203 ÷ 49,196` | 3.18 倍 | 2.1.0 → 2.2.0 胖了三倍多 |
| 每个老模块成本 | `211,027 ÷ 27` | 7,815.8 字节原始 / 约 3,963 字节压缩后 | 27 个模块平均每个不到 4KB（压缩后） |
| 全绿概率（p=0.01） | `0.99^75` | 0.4706（约 47%） | 75 个测试、单个 1% 误报，全绿概率还不到一半；对比 69 个是 0.4998 |
| 全绿概率（p=0.001） | `0.999^75` | 0.9277（约 93%） | 单个测试越稳，数量越多越能守住质量 |
| 全绿概率（p=0.05） | `0.95^75` | 0.0213（约 2%） | 不稳定的测试堆再多也只是噪音 |
| RECORD 通过率 | `67 ÷ 67` | 100% | 68 条记录里 RECORD 自己 1 条不校验哈希 |

### 11.3 10 个坑：全部现场复现

**解决什么问题**：本课踩过的坑（有的真踩过：旧版安装失败、`dist.requires` 把可选依赖算进来；有的是预判后现场验证：`data/` 同名冲突、glob 不递归）全部写成可复现脚本，每个坑给「复现 / 原因 / 解法」。

**新增**：`code/day36_errors.py`（用 `tempfile` 造临时项目，跑完自动删，不污染工作区；会调用 `.venv36` 里的 python 做安装态实验，所以要先完成第 9 步）。

```python
# -*- coding: utf-8 -*-
"""
day36_errors.py —— 第 36 课的 10 个坑：全部现场复现，不是「听说会报错」

每个坑都按同一个格式打印：
    【坑 N】一句话标题
      复现：真实跑出来的输出 / 真实报错
      原因：为什么会这样
      解法：怎么绕开

用法：
    python day36_errors.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(HERE, ".venv36")
VPY = os.path.join(VENV, "Scripts", "python.exe")
DATA_JSON = os.path.join(HERE, "交付数据36.json")


def run(cmd, cwd=None, timeout=300, encoding="utf-8"):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding=encoding, errors="replace", timeout=timeout)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def last_line(text):
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def make_mini_project(root, with_pkg_data):
    """造一个最小项目：minipkg/assets/a.txt + minipkg/assets/sub/b.txt。
    with_pkg_data: None=不写 package-data；"star"=只写 assets/*（不递归）。"""
    pkg = os.path.join(root, "minipkg")
    os.makedirs(os.path.join(pkg, "assets", "sub"))
    open(os.path.join(pkg, "__init__.py"), "w").write("")
    open(os.path.join(pkg, "assets", "a.txt"), "w").write("hello")
    open(os.path.join(pkg, "assets", "sub", "b.txt"), "w").write("sub")
    pp = ['[build-system]', 'requires = ["setuptools>=68"]', 'build-backend = "setuptools.build_meta"',
          '', '[project]', 'name = "minipkg"', 'version = "0.1.0"',
          '', '[tool.setuptools]', 'packages = ["minipkg"]']
    if with_pkg_data == "star":
        pp += ['', '[tool.setuptools.package-data]', '"minipkg" = ["assets/*"]']
    open(os.path.join(root, "pyproject.toml"), "w", encoding="utf-8").write("\n".join(pp) + "\n")


def build_and_list(root):
    """用 pip wheel 现场打一个轮子，返回 assets 相关条目列表（证明数据有没有进箱）。"""
    rc, out, err = run([sys.executable, "-m", "pip", "wheel", ".", "--no-deps", "-w", "dist"], cwd=root)
    if rc != 0:
        return ["<构建失败> " + last_line(out + "\n" + err)]
    whl = os.path.join(root, "dist", os.listdir(os.path.join(root, "dist"))[0])
    with zipfile.ZipFile(whl) as z:
        return sorted(n for n in z.namelist() if "assets" in n)


def main():
    data = json.load(open(DATA_JSON, encoding="utf-8")) if os.path.isfile(DATA_JSON) else {}
    tmp = tempfile.mkdtemp(prefix="err36_")
    try:
        # ---------------- 坑 1 ----------------
        print("【坑 1】非可编辑安装（pip install .）脱离 code/ 就报 ModuleNotFoundError")
        print("  复现：全新 .venv36 装旧版 2.1.0 轮子，从无关目录 import → %s" % (
            data.get("old_import_error", "ModuleNotFoundError: No module named 'day30_data'")))
        print("  原因：2.1.0 的 wheel 只装了 16 个包内 .py，没装包外 27 个老模块与数据；editable 靠指针+sys.path 桥接侥幸能跑")
        print("  解法：老模块搬进 legacy/、数据搬进 assets/、package-data 写进 pyproject → 新版 2.2.0 同 venv import 成功")
        print()

        # ---------------- 坑 2 ----------------
        print("【坑 2】只搬「直接朋友」会漏掉「朋友的朋友」")
        p2 = os.path.join(tmp, "p2", "pkg2")
        os.makedirs(p2)
        open(os.path.join(p2, "__init__.py"), "w").write("")
        open(os.path.join(p2, "a.py"), "w", encoding="utf-8").write("from . import b\nX = 'a'\n")
        open(os.path.join(p2, "b.py"), "w", encoding="utf-8").write("from . import c\nY = 'b'\n")
        # c.py 故意不搬：模拟「只搬了直接依赖 a，以及它的直接朋友 b，却漏了 b 的朋友 c」
        rc, out, err = run([sys.executable, "-c", "import pkg2.a"], cwd=os.path.join(tmp, "p2"))
        print("  复现：临时包 pkg2 里 a→b→c，只搬 a 和 b → import pkg2.a 退出码 %d：%s" % (rc, last_line(err)))
        print("  真实数字：直接依赖 11 个，闭包 27 个，漏掉 16 个（day16_clean / day19_data / day20_data / day21_data ...）")
        print("  解法：用 AST 扫 import 做 BFS（day36_scan_closure.py），按闭包搬，不靠眼睛数")
        print()

        # ---------------- 坑 3 ----------------
        print("【坑 3】数据目录叫 data/，和已有的 data.py 同名 → 原模块被顶掉")
        p1 = os.path.join(tmp, "p1", "pkg")
        os.makedirs(os.path.join(p1, "data"))
        open(os.path.join(p1, "__init__.py"), "w").write("")
        open(os.path.join(p1, "data.py"), "w", encoding="utf-8").write("WHO = 'module data.py'\n")
        open(os.path.join(p1, "data", "__init__.py"), "w", encoding="utf-8").write("WHO = 'package data/'\n")
        rc, out, err = run([sys.executable, "-c",
                            "import pkg.data as d; print(d.WHO, '|', d.__file__.replace(chr(92), '/'))"],
                           cwd=os.path.join(tmp, "p1"))
        print("  复现：同时有 data.py 与 data/__init__.py 时，import pkg.data 拿到的是 → %s" % last_line(out))
        print("  原因：Python 导入优先级里「普通包（目录带 __init__.py）」排在「同名 .py 文件」前面")
        print("  解法：数据目录改叫 assets/（资产），不跟任何模块同名")
        print()

        # ---------------- 坑 4 ----------------
        print("【坑 4】忘了写 [tool.setuptools.package-data] → 数据不进 wheel")
        r4 = os.path.join(tmp, "proj_none")
        os.makedirs(r4)
        make_mini_project(r4, None)
        entries4 = build_and_list(r4)
        print("  复现：最小项目不写 package-data，打出的 wheel 里 assets 条目 = %s" % entries4)
        print("  原因：setuptools 默认只收 .py；非代码文件必须在 package-data 里点名")
        print("  解法：pyproject 写 [tool.setuptools.package-data]，assets 与 留言 都要列")
        print()

        # ---------------- 坑 5 ----------------
        print("【坑 5】package-data 的 glob 不递归：assets/* 漏掉 assets/留言/*.txt")
        r5 = os.path.join(tmp, "proj_star")
        os.makedirs(r5)
        make_mini_project(r5, "star")
        entries5 = build_and_list(r5)
        print("  复现：只写 \"minipkg\" = [\"assets/*\"] → wheel 里只有 %s，sub/b.txt 没进去" % entries5)
        print("  解法：子目录单独写一行：assets/留言/*.txt、assets/留言/*.md")
        print()

        # ---------------- 坑 6 ----------------
        print("【坑 6】用 __file__ 往上两级找项目根：源码树能用，装进 venv 就指到 site-packages")
        pkg_file = data.get("new_probe", {}).get("pkg_file", "")
        if pkg_file:
            guess = os.path.join(os.path.dirname(os.path.dirname(pkg_file)), "标注留言.csv")
            print("  复现：安装后 __file__ = ...\\site-packages\\assistant34\\__init__.py")
            print("        上两级拼出来的「语料」= ...\\site-packages\\标注留言.csv → 存在？%s" % os.path.isfile(guess))
            print("        而 resources.asset_path('标注留言.csv') → 存在？%s" % os.path.isfile(
                data.get("new_probe", {}).get("asset_file", "").replace("停用词.txt", "标注留言.csv")))
        print("  解法：importlib.resources.files('assistant34') 永远指向包自己（resources.py）")
        print()

        # ---------------- 坑 7 ----------------
        print("【坑 7】删了桥接，测试里还在写 import day32_assistant")
        rc, out, err = run([sys.executable, "-I", "-c", "import day32_assistant"], cwd=tmp)
        rc2, out2, err2 = run([sys.executable, "-I", "-c",
                               "from assistant34.legacy import day32_assistant as O; print(callable(O.handle))"], cwd=tmp)
        print("  复现：无关目录 import day32_assistant → 退出码 %d：%s" % (rc, last_line(err)))
        print("        改成 from assistant34.legacy import day32_assistant → %s" % last_line(out2))
        print("  解法：test_regression.py 的 OLD 也走 legacy 路径；对照标本和被测对象一起住进包里")
        print()

        # ---------------- 坑 8 ----------------
        print("【坑 8】Config 默认路径还按「包旁边就是 code/」算（第 35 课遗留）")
        if pkg_file:
            sp = os.path.dirname(os.path.dirname(pkg_file))
            old_page = os.path.join(sp, "day33_page.html")
            old_log = os.path.join(sp, "服务日志34.log")
            print("  复现：安装后「包的上一级」= %s" % sp)
            print("        旧算法 page_path → %s（存在？%s）" % (old_page, os.path.isfile(old_page)))
            print("        旧算法 log_path  → %s（会把日志写进安装目录）" % old_log)
            print("        新算法 Config().page_path 存在？%s；日志写运行目录、site-packages 没被污染？%s" % (
                data.get("new_probe", {}).get("page_exists"),
                not data.get("log_polluted_site_packages", True)))
        print("  解法：网页放进 assets/ 用 asset_path 定位；日志默认写 os.getcwd()")
        print()

        # ---------------- 坑 9 ----------------
        print("【坑 9】Windows 子进程管道默认 GBK + -I 忽略 PYTHONIOENCODING → 父进程解码崩")
        code_bad = "print('查库存(番茄)=番茄 还剩 十份')"
        r = subprocess.run([sys.executable, "-I", "-c", code_bad], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        code_ok = "import sys; sys.stdout.reconfigure(encoding='utf-8'); print('查库存(番茄)=番茄 还剩 十份')"
        rc2, out2, _ = run([sys.executable, "-I", "-c", code_ok])
        print("  复现：encoding='utf-8' 读子进程输出 → stdout 变成乱码 %r（读取线程 UnicodeDecodeError，errors='replace' 留下一堆 �）" % (r.stdout,))
        print("        子进程里 sys.stdout.reconfigure(encoding='utf-8') → %s" % out2)
        print("  原因：Windows 管道默认按系统代码页 GBK 输出；-I 隔离模式连 PYTHONIOENCODING 也不认")
        print("  解法：子进程开头 reconfigure，或父进程按 bytes 收再 decode")
        print()

        # ---------------- 坑 10 ----------------
        print("【坑 10】安装态的 importlib.metadata.requires 把可选依赖也算进来")
        rc, out, err = run([VPY, "-I", "-X", "utf8", "-c",
                            "from importlib import metadata\n"
                            "d = metadata.distribution('shop-assistant')\n"
                            "print(len(d.requires or []), '条:', d.requires)\n"
                            "rt = [r for r in (d.requires or []) if 'extra ==' not in r]\n"
                            "print('过滤后运行时依赖:', rt)"], cwd=tmp)
        for ln in out.splitlines():
            print("  复现：" + ln)
        print("  原因：pyproject 里的 [project.optional-dependencies] web 会变成带 `; extra == \"web\"` 的 Requires-Dist")
        print("  解法：断言「零运行时依赖」前先过滤掉带 extra 标记的行（test_delivery 真的因此挂过 2 个测试）")
        print()
        print("10 个坑全部复现完毕。")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

真实输出（存到 `lessons/_out36_errors.txt`）：

```text
【坑 1】非可编辑安装（pip install .）脱离 code/ 就报 ModuleNotFoundError
  复现：全新 .venv36 装旧版 2.1.0 轮子，从无关目录 import → ModuleNotFoundError: No module named 'day30_data'
  原因：2.1.0 的 wheel 只装了 16 个包内 .py，没装包外 27 个老模块与数据；editable 靠指针+sys.path 桥接侥幸能跑
  解法：老模块搬进 legacy/、数据搬进 assets/、package-data 写进 pyproject → 新版 2.2.0 同 venv import 成功

【坑 2】只搬「直接朋友」会漏掉「朋友的朋友」
  复现：临时包 pkg2 里 a→b→c，只搬 a 和 b → import pkg2.a 退出码 1：ImportError: cannot import name 'c' from 'pkg2' (C:\Users\ADMINI~1\AppData\Local\Temp\err36_kaofyuzi\p2\pkg2\__init__.py)
  真实数字：直接依赖 11 个，闭包 27 个，漏掉 16 个（day16_clean / day19_data / day20_data / day21_data ...）
  解法：用 AST 扫 import 做 BFS（day36_scan_closure.py），按闭包搬，不靠眼睛数

【坑 3】数据目录叫 data/，和已有的 data.py 同名 → 原模块被顶掉
  复现：同时有 data.py 与 data/__init__.py 时，import pkg.data 拿到的是 → package data/ | C:/Users/ADMINI~1/AppData/Local/Temp/err36_kaofyuzi/p1/pkg/data/__init__.py
  原因：Python 导入优先级里「普通包（目录带 __init__.py）」排在「同名 .py 文件」前面
  解法：数据目录改叫 assets/（资产），不跟任何模块同名

【坑 4】忘了写 [tool.setuptools.package-data] → 数据不进 wheel
  复现：最小项目不写 package-data，打出的 wheel 里 assets 条目 = []
  原因：setuptools 默认只收 .py；非代码文件必须在 package-data 里点名
  解法：pyproject 写 [tool.setuptools.package-data]，assets 与 留言 都要列

【坑 5】package-data 的 glob 不递归：assets/* 漏掉 assets/留言/*.txt
  复现：只写 "minipkg" = ["assets/*"] → wheel 里只有 ['minipkg/assets/a.txt']，sub/b.txt 没进去
  解法：子目录单独写一行：assets/留言/*.txt、assets/留言/*.md

【坑 6】用 __file__ 往上两级找项目根：源码树能用，装进 venv 就指到 site-packages
  复现：安装后 __file__ = ...\site-packages\assistant34\__init__.py
        上两级拼出来的「语料」= ...\site-packages\标注留言.csv → 存在？False
        而 resources.asset_path('标注留言.csv') → 存在？True
  解法：importlib.resources.files('assistant34') 永远指向包自己（resources.py）

【坑 7】删了桥接，测试里还在写 import day32_assistant
  复现：无关目录 import day32_assistant → 退出码 1：ModuleNotFoundError: No module named 'day32_assistant'
        改成 from assistant34.legacy import day32_assistant → True
  解法：test_regression.py 的 OLD 也走 legacy 路径；对照标本和被测对象一起住进包里

【坑 8】Config 默认路径还按「包旁边就是 code/」算（第 35 课遗留）
  复现：安装后「包的上一级」= C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages
        旧算法 page_path → C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages\day33_page.html（存在？False）
        旧算法 log_path  → C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv36\Lib\site-packages\服务日志34.log（会把日志写进安装目录）
        新算法 Config().page_path 存在？True；日志写运行目录、site-packages 没被污染？True
  解法：网页放进 assets/ 用 asset_path 定位；日志默认写 os.getcwd()

【坑 9】Windows 子进程管道默认 GBK + -I 忽略 PYTHONIOENCODING → 父进程解码崩
  复现：encoding='utf-8' 读子进程输出 → stdout 变成乱码 '����(����)=���� ��ʣ ʮ��\n'（读取线程 UnicodeDecodeError，errors='replace' 留下一堆 �）
        子进程里 sys.stdout.reconfigure(encoding='utf-8') → 查库存(番茄)=番茄 还剩 十份
  原因：Windows 管道默认按系统代码页 GBK 输出；-I 隔离模式连 PYTHONIOENCODING 也不认
  解法：子进程开头 reconfigure，或父进程按 bytes 收再 decode

【坑 10】安装态的 importlib.metadata.requires 把可选依赖也算进来
  复现：4 条: ['flask>=3.0; extra == "web"', 'fastapi>=0.110; extra == "web"', 'uvicorn>=0.29; extra == "web"', 'httpx>=0.27; extra == "web"']
  复现：过滤后运行时依赖: []
  原因：pyproject 里的 [project.optional-dependencies] web 会变成带 `; extra == "web"` 的 Requires-Dist
  解法：断言「零运行时依赖」前先过滤掉带 extra 标记的行（test_delivery 真的因此挂过 2 个测试）

10 个坑全部复现完毕。
```

10 个坑速查表：

| # | 坑 | 现象 | 解法 |
|---|---|---|---|
| 1 | 非可编辑安装脱离 `code/` | `ModuleNotFoundError: No module named 'day30_data'` | 老模块进 `legacy/`、数据进 `assets/`、配 `package-data` |
| 2 | 只搬直接朋友 | 临时包 `a→b→c` 只搬 a、b → `ImportError: cannot import name 'c' from 'pkg2'` | 用 AST + BFS 算闭包（27 个） |
| 3 | 数据目录叫 `data/` | 和 `data.py` 同名，`import pkg.data` 拿到 `data/__init__.py` | 改叫 `assets/` |
| 4 | 忘写 `package-data` | wheel 里 assets 条目 `[]` | `[tool.setuptools.package-data]` 点名 |
| 5 | glob 不递归 | `assets/*` 只收 `a.txt`，`sub/b.txt` 漏掉 | 子目录单独写 `assets/留言/*.txt` |
| 6 | `__file__` 往上两级找项目根 | 安装后指到 `site-packages/标注留言.csv`，不存在 | `importlib.resources.files("assistant34")` |
| 7 | 删桥接后测试还写 `import day32_assistant` | 无关目录 `ModuleNotFoundError` | `from assistant34.legacy import day32_assistant` |
| 8 | `Config` 默认路径按 `code/` 算 | 安装后首页不存在、日志写进 `site-packages` | 首页进 `assets/`；日志默认 `os.getcwd()` |
| 9 | Windows 子进程管道 GBK + `-I` 忽略 `PYTHONIOENCODING` | 父进程按 utf-8 读 → 乱码（读取线程 `UnicodeDecodeError`） | 子进程里 `sys.stdout.reconfigure(encoding="utf-8")` |
| 10 | 安装态 `metadata.requires` 含可选依赖 | 4 条 `; extra == "web"`，`test_delivery` 挂 2 个 | 过滤掉含 `extra ==` 的行再断言为空 |

坑 2 的真实报错值得多看一眼：`ImportError: cannot import name 'c' from 'pkg2'`——不是 `ModuleNotFoundError: No module named 'c'`，因为 `from . import c` 是「从当前包 `pkg2` 里取属性 `c`」，包在、属性不在，报的是 `ImportError`。两种错名字不同，但根因都是「朋友的朋友没搬」。

坑 9 是写 `test_packaging.py` 时真撞上的：`test_06` 用 `subprocess.run([sys.executable, "-I", "-c", ...], capture_output=True, text=True, encoding="utf-8")`，父进程读取线程按 UTF-8 解码 GBK 字节直接抛 `UnicodeDecodeError`，`r.stdout` 变成 `None`，`assertIn` 报 `TypeError: argument of type 'NoneType' is not iterable`。`-I` 会连 `PYTHONIOENCODING` 一起忽略，所以只能在子进程代码里 `sys.stdout.reconfigure(encoding='utf-8')`。Windows 上写中文子进程测试，这条要记牢。


---

## 十六、自检与作业复核：把说法变成断言

**解决什么问题**：课文里写了 70 多条事实（版本 2.2.0、27 个 legacy、17 个 assets、68 个 wheel 条目、67 个哈希通过、venv 里 75 个测试 OK、手算 0.4706……）。说得再漂亮，断言不过就是没做到。自检脚本把这些事实一条条写成 `check(条件, 说明)`，跑一遍就知道有没有漏。

**新增**：`code/day36_check.py`（70 项自检）、`code/_hw36_check.py`（22 项作业复核）。

### 完整代码：`code/day36_check.py`

```python
# -*- coding: utf-8 -*-
"""
day36_check.py —— 第 36 课自检：把「包真的能独立分发」拆成 50 条可验证的断言

自检和课文里的说法一一对应：说得再漂亮，断言不过就是没做到。
检查分六组：
    一、版本与包结构（无桥接、无绝对老模块导入、legacy 27 个、assets 17 个）
    二、legacy 全部可导入且都从包内加载
    三、测试：75 个（6 个模块分别计数）+ 源码树全量跑通
    四、依赖闭包：扫描器返回 0 个包外本地依赖
    五、wheel：条目 / 分类 / RECORD 哈希 67/67 / WHEEL 元信息
    六、隔离 venv 实测（读 交付数据36.json）与手算数字

用法：
    python day36_check.py
"""
import ast
import base64
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
LEGACY = os.path.join(PKG, "legacy")
ASSETS = os.path.join(PKG, "assets")
DIST = os.path.join(HERE, "dist")
WHL_NEW = os.path.join(DIST, "shop_assistant-2.2.0-py3-none-any.whl")
WHL_OLD = os.path.join(DIST, "shop_assistant-2.1.0-py3-none-any.whl")
DATA_JSON = os.path.join(HERE, "交付数据36.json")

passed = []
failed = []


def check(cond, msg):
    (passed if cond else failed).append(msg)


def all_py(folder):
    out = []
    for r, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        out += [os.path.join(r, f) for f in files if f.endswith(".py")]
    return sorted(out)


def main():
    sys.path.insert(0, HERE)
    import assistant34
    from assistant34 import resources, legacy

    # ================= 一、版本与包结构 =================
    check(assistant34.__version__ == "2.2.0", "包版本 __version__ == 2.2.0")
    import tomllib
    pj = tomllib.load(open(os.path.join(HERE, "pyproject.toml"), "rb"))
    check(pj["project"]["version"] == "2.2.0", "pyproject version == 2.2.0")
    check(pj["project"]["name"] == "shop-assistant", "发行名 shop-assistant")
    check(pj["project"]["dependencies"] == [], "运行时依赖为空")
    check(pj["project"]["scripts"]["shop-assistant"] == "assistant34.__main__:main", "命令行入口指向 __main__:main")
    check(pj["tool"]["setuptools"]["packages"] == ["assistant34", "assistant34.legacy", "assistant34.tests"],
          "packages 三个：assistant34 / .legacy / .tests")
    pd = pj["tool"]["setuptools"]["package-data"]["assistant34"]
    check("assets/留言/*.txt" in pd and "assets/*.csv" in pd and "assets/*.html" in pd,
          "package-data 覆盖 留言/ csv html")

    init_src = open(os.path.join(PKG, "__init__.py"), encoding="utf-8").read()
    check("_PROJECT_ROOT" not in init_src and "sys.path.append" not in init_src, "__init__.py 已删 sys.path 桥接")
    # AST：全包无 sys.path 属性访问
    sp_bad = []
    for p in all_py(PKG):
        tree = ast.parse(open(p, encoding="utf-8").read(), filename=p)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute) and node.attr == "path"
                    and isinstance(node.value, ast.Name) and node.value.id in ("sys", "_sys")):
                sp_bad.append(p)
    check(sp_bad == [], "AST：包内 0 处 sys.path 操作")
    # AST：无绝对导入 dayNN_x
    abs_bad = []
    for p in all_py(PKG):
        tree = ast.parse(open(p, encoding="utf-8").read(), filename=p)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module.split(".")[0]]
            else:
                names = []
            abs_bad += [n for n in names if re.match(r"^day\d+_\w+$", n)]
    check(abs_bad == [], "AST：包内 0 个绝对导入的老模块")

    legacy_py = sorted(f[:-3] for f in os.listdir(LEGACY) if f.endswith(".py") and f != "__init__.py")
    check(len(legacy_py) == 27, "legacy 下 27 个老模块文件")
    check(legacy_py == sorted(legacy.LEGACY_MODULES), "legacy.LEGACY_MODULES 与磁盘文件一致")
    check(os.path.isfile(os.path.join(LEGACY, "__init__.py")), "legacy/__init__.py 存在")
    check(os.path.isfile(os.path.join(PKG, "resources.py")), "resources.py 存在")
    n_assets = sum(len(fs) for _r, _d, fs in os.walk(ASSETS))
    check(n_assets == 17, "assets 下 17 个文件")

    # ================= 二、legacy 导入与数据 =================
    import_ok = []
    for name in legacy_py:
        try:
            m = importlib.import_module("assistant34.legacy." + name)
            import_ok.append((name, os.path.abspath(m.__file__).startswith(LEGACY)))
        except Exception as e:                       # noqa: BLE001
            import_ok.append((name, False))
    check(len(import_ok) == 27 and all(ok for _n, ok in import_ok), "27 个 legacy 模块全部可 import 且 __file__ 在包内")

    from assistant34.legacy import day16_clean, day17_data, day18_data, day21_data, day30_data, day32_assistant
    check(len(day16_clean.STOPWORDS) == 124, "停用词去重后 124 个")
    check(day17_data.NOTE_DIR == resources.asset_path("留言"), "day17_data.NOTE_DIR 指向包内 assets/留言")
    check(day18_data.CORPUS == resources.asset_path("标注留言.csv"), "day18_data.CORPUS 指向 assets")
    check(day21_data.CORPUS == resources.asset_path("团长留言80.csv"), "day21_data.CORPUS 指向 assets")
    check(os.path.isdir(day17_data.NOTE_DIR) and len([f for f in os.listdir(day17_data.NOTE_DIR) if f.endswith(".txt")]) == 12,
          "留言目录 12 个 txt")
    with open(day18_data.CORPUS, encoding="utf-8-sig") as f:
        check(len([ln for ln in f.read().splitlines() if ln.strip()]) - 1 == 40, "标注留言.csv 40 条")
    with open(day21_data.CORPUS, encoding="utf-8-sig") as f:
        check(len([ln for ln in f.read().splitlines() if ln.strip()]) - 1 == 81, "团长留言80.csv 81 条")
    check(callable(day32_assistant.handle), "legacy.day32_assistant 可作回归对照")

    cfg = assistant34.Config()
    check(os.path.isfile(cfg.page_path) and cfg.page_path.startswith(ASSETS), "默认 page_path 在包内且存在")
    check(os.path.dirname(os.path.abspath(cfg.log_path)) == os.getcwd(), "默认 log_path 写当前目录")
    r = assistant34.handle("M03", "番茄还有货吗？")
    check(r["route"] == "task" and "查库存(番茄)=番茄 还剩 十份" in r["reply"], "handle('M03') 回答不变")

    # ================= 三、测试数量与源码树全量 =================
    def count_tests(modname):
        suite = unittest.defaultTestLoader.loadTestsFromName(modname)
        return suite.countTestCases()

    counts = {m: count_tests("assistant34.tests." + m) for m in
              ("test_config", "test_service", "test_http", "test_regression", "test_delivery", "test_packaging")}
    check(counts == {"test_config": 15, "test_service": 17, "test_http": 24,
                     "test_regression": 6, "test_delivery": 7, "test_packaging": 6},
          "6 个测试模块计数 15/17/24/6/7/6")
    check(sum(counts.values()) == 75, "测试总数 75")
    rr = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."],
                        cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    out = rr.stdout + rr.stderr
    check(rr.returncode == 0 and "Ran 75 tests" in out and "\nOK" in out.replace("\r", ""), "源码树全量：Ran 75 tests OK")

    # ================= 四、闭包扫描 =================
    import day36_scan_closure as S
    _files, direct, closure = S.compute_closure()
    check(direct == {} and closure == {}, "搬家后闭包扫描：包外本地依赖 0 个")
    check(len(S.package_py_files(PKG)) == 46, "包内 .py 总数 46（11 门面 + 28 legacy + 7 tests）")

    # ================= 五、wheel 解剖 =================
    check(os.path.isfile(WHL_NEW) and os.path.getsize(WHL_NEW) == 156203, "2.2.0 wheel 存在且 156203 字节")
    check(os.path.isfile(WHL_OLD) and os.path.getsize(WHL_OLD) == 49196, "2.1.0 wheel 存在且 49196 字节")
    with zipfile.ZipFile(WHL_NEW) as z:
        infos = z.infolist()
        names = [i.filename for i in infos]
        check(len(infos) == 68, "2.2.0 wheel 68 个条目")
        check(sum(1 for n in names if "/assets/" in n) == 17, "wheel 内 assets 17 个")
        check(sum(1 for n in names if "/legacy/" in n and n.endswith(".py")) == 28, "wheel 内 legacy 28 个 .py（27 模块 + __init__）")
        check(sum(1 for n in names if "/tests/" in n and n.endswith(".py")) == 7, "wheel 内 tests 7 个 .py")
        raw = sum(i.file_size for i in infos)
        comp = sum(i.compress_size for i in infos)
        check(raw == 359927 and comp == 146427, "wheel 原始 359927 / 压缩流 146427")
        # RECORD 核对
        rec_name = next(n for n in names if n.endswith(".dist-info/RECORD"))
        import csv
        import io
        rows = list(csv.reader(io.StringIO(z.read(rec_name).decode("utf-8"))))
        ok = bad = 0
        for row in rows:
            if not row or row[0] == rec_name:
                continue
            data = z.read(row[0])
            want = row[1][len("sha256="):].rstrip("=")
            got = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")
            ok += (want == got)
            bad += (want != got)
        check(len(rows) == 68 and ok == 67 and bad == 0, "RECORD 68 条 / 哈希 67 通过 / 0 失败")
        wheel_txt = z.read(next(n for n in names if n.endswith(".dist-info/WHEEL"))).decode("utf-8")
        check("Generator: setuptools" in wheel_txt and "Root-Is-Purelib: true" in wheel_txt, "WHEEL 元信息：setuptools + 纯 Python")
        check(any("assets/留言/2026-11-03_006.txt" in n for n in names), "GBK 留言 006 也进了 wheel")
    with zipfile.ZipFile(WHL_OLD) as z:
        check(len(z.namelist()) == 21, "2.1.0 wheel 21 个条目")

    # ================= 六、隔离 venv 实测数据 =================
    data = json.load(open(DATA_JSON, encoding="utf-8"))
    probe = data["new_probe"]
    check(data["old_import_rc"] == 1 and "day30_data" in data["old_import_error"],
          "旧版 2.1.0 在隔离 venv：ModuleNotFoundError: day30_data")
    check("Successfully installed shop-assistant-2.2.0" in data["new_install"], "新版 pip install . 成功")
    check(probe["version"] == "2.2.0", "venv 里版本 2.2.0")
    check(".venv36" in probe["pkg_file"] and "site-packages" in probe["pkg_file"], "venv 包路径在 site-packages")
    check(".venv36" in probe["legacy_file"] and "legacy" in probe["legacy_file"], "venv legacy 模块在包内")
    check(probe["asset_file"].replace("\\", "/").endswith("site-packages/assistant34/assets/停用词.txt"),
          "venv 里资产路径指向包内 assets/停用词.txt")
    check(probe["stopwords"] == 124, "venv 里停用词 124")
    check(probe["route"] == "task" and "查库存(番茄)=番茄 还剩 十份" in probe["reply"], "venv 里 handle 回答正确")
    check(probe["page_exists"] is True, "venv 里首页 page_path 存在")
    check(data["tests"]["ran"] == 75 and data["tests"]["ok"] is True and data["tests"]["rc"] == 0,
          "venv 安装态 75 个测试 OK")
    check(data["console_version"] == "assistant34 2.2.0", "shop-assistant.exe --version 输出 2.2.0")
    check(any("查库存(番茄)=番茄 还剩 十份" in ln for ln in data["ask_output"]), "venv 里 -m assistant34 --ask 回答正确")
    check(data["log_created_in_cwd"] is True and data["log_polluted_site_packages"] is False,
          "日志写运行目录、未污染 site-packages")
    check("Version: 2.2.0" in data["pip_show"]["version"], "pip show 版本 2.2.0")
    sp = os.path.join(HERE, ".venv36", "Lib", "site-packages")
    check(os.path.isfile(os.path.join(sp, "assistant34", "legacy", "day30_data.py")), "venv 磁盘上确实有 legacy/day30_data.py")
    check(os.path.isfile(os.path.join(sp, "assistant34", "assets", "停用词.txt")), "venv 磁盘上确实有 assets/停用词.txt")
    installed_init = open(os.path.join(sp, "assistant34", "__init__.py"), encoding="utf-8").read()
    check("sys.path.append" not in installed_init, "venv 里的 __init__.py 无桥接")

    # ================= 手算数字复核 =================
    check(round(27 / 11, 2) == 2.45, "手算 27 ÷ 11 = 2.45 倍")
    check(round(100.0 * 16 / 27, 1) == 59.3, "手算漏搬 16 ÷ 27 = 59.3%")
    check(round(100.0 * 211027 / 359927, 1) == 58.6, "手算 legacy 占比 58.6%")
    check(round(100.0 * 146427 / 359927, 1) == 40.7, "手算压缩流占比 40.7%")
    check(round(100.0 * 156203 / 359927, 1) == 43.4, "手算整包占比 43.4%")
    check(round(156203 / 49196, 2) == 3.18, "手算 2.1.0→2.2.0 整包 3.18 倍")
    check(round(0.99 ** 75, 4) == 0.4706 and round(0.99 ** 69, 4) == 0.4998, "手算 0.99^75=0.4706 / 0.99^69=0.4998")
    check(156203 - 146427 == 9776, "手算 zip 开销 9776 字节")

    # ================= 文档 =================
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("pip install ." in readme and "pip install -e ." in readme and "2.2.0" in readme, "README 写明两种安装与 2.2.0")
    req = [ln.strip() for ln in open(os.path.join(HERE, "requirements.txt"), encoding="utf-8") if ln.strip() and not ln.strip().startswith("#")]
    check(req == [], "requirements.txt 仍为空依赖")

    total = len(passed) + len(failed)
    print("自检结果：%d / %d 项通过" % (len(passed), total))
    if failed:
        print("未通过：")
        for m in failed:
            print("  ✗ " + m)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### 真实输出

命令：`python day36_check.py`（输出存到 `lessons/_out36_check.txt`）

```text
自检结果：70 / 70 项通过
```

### 完整代码：`code/_hw36_check.py`

```python
# -*- coding: utf-8 -*-
"""
_hw36_check.py —— 第 36 课今日作业复核（22 项）

用法：
    python _hw36_check.py
"""
import json
import os
import re
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
WHL = os.path.join(HERE, "dist", "shop_assistant-2.2.0-py3-none-any.whl")
WHL_OLD = os.path.join(HERE, "dist", "shop_assistant-2.1.0-py3-none-any.whl")
DATA = os.path.join(HERE, "交付数据36.json")

passed, failed = [], []


def check(cond, msg):
    (passed if cond else failed).append(msg)


def main():
    # 作业 1：源码树 75 测试 + 扫描器
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."],
                       cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    out = (r.stdout + r.stderr).replace("\r", "")
    check(r.returncode == 0 and "Ran 75 tests" in out and "\nOK" in out, "作业 1：源码树 Ran 75 tests OK")
    r = subprocess.run([sys.executable, "day36_scan_closure.py"], cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    check("包外本地依赖：0 个" in r.stdout, "作业 1：扫描器显示包外本地依赖 0 个")
    check("legacy 模块：27 个" in r.stdout and "assets 文件：17 个" in r.stdout, "作业 1：扫描器显示 legacy 27 / assets 17")

    # 作业 2：隔离 venv 实测（读交付数据）
    d = json.load(open(DATA, encoding="utf-8"))
    check(d["new_probe"]["version"] == "2.2.0", "作业 2：venv 版本 2.2.0")
    check("site-packages" in d["new_probe"]["pkg_file"], "作业 2：venv 包路径在 site-packages")
    check(d["console_version"] == "assistant34 2.2.0", "作业 2：shop-assistant.exe --version → assistant34 2.2.0")
    check(d["tests"]["ran"] == 75 and d["tests"]["ok"] is True, "作业 2：安装态 Ran 75 tests OK")
    check(d["old_import_rc"] == 1 and "day30_data" in d["old_import_error"], "作业 2：旧版 2.1.0 复现 ModuleNotFoundError")

    # 作业 3：手算
    check(round(27 / 11, 2) == 2.45, "作业 3：27 ÷ 11 = 2.45 倍")
    check(round(100.0 * 16 / 27, 1) == 59.3, "作业 3：16 ÷ 27 = 59.3%")
    check(round(100.0 * 211027 / 359927, 1) == 58.6, "作业 3：legacy 占原始 58.6%")
    check(round(100.0 * 146427 / 359927, 1) == 40.7 and round(100.0 * 156203 / 359927, 1) == 43.4,
          "作业 3：压缩流 40.7% / 整包 43.4%")
    check(round(156203 / 49196, 2) == 3.18, "作业 3：2.1.0 → 2.2.0 整包 3.18 倍")
    check(round(0.99 ** 75, 4) == 0.4706 and round(0.99 ** 69, 4) == 0.4998, "作业 3：0.99^75=0.4706 / 0.99^69=0.4998")

    # 作业 4：wheel 解剖
    with zipfile.ZipFile(WHL) as z:
        names = z.namelist()
        check(len(names) == 68, "作业 4：2.2.0 wheel 68 个条目")
        check(sum(1 for n in names if "/assets/" in n) == 17, "作业 4：wheel 内 assets 17 个")
        check(sum(1 for n in names if "/legacy/" in n and n.endswith(".py")) == 28, "作业 4：wheel 内 legacy 28 个 .py")
    with zipfile.ZipFile(WHL_OLD) as z:
        check(len(z.namelist()) == 21, "作业 4：2.1.0 wheel 21 个条目")
    r = subprocess.run([sys.executable, "day36_wheel_inspect.py", "--compare"], cwd=HERE, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=120)
    check("哈希校验通过 67 个 ｜ 不通过 0 个" in r.stdout, "作业 4：RECORD 哈希 67 通过 / 0 失败")

    # 作业 5：坑复现脚本
    r = subprocess.run([sys.executable, "day36_errors.py"], cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    pits = re.findall(r"【坑 (\d+)】", r.stdout)
    check(r.returncode == 0 and pits == [str(i) for i in range(1, 11)], "作业 5：day36_errors.py 复现 10 个坑")

    # 作业 6：破坏实验后必须已还原
    res_src = open(os.path.join(PKG, "resources.py"), encoding="utf-8").read()
    check('joinpath("assets")' in res_src, "作业 6：resources.py 已还原（指向 assets）")
    r = subprocess.run([sys.executable, "-m", "unittest", "assistant34.tests.test_packaging"],
                       cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    check(r.returncode == 0 and "Ran 6 tests" in (r.stdout + r.stderr), "作业 6：test_packaging 6 个测试全绿")

    total = len(passed) + len(failed)
    print("作业复核：%d / %d 项通过" % (len(passed), total))
    for m in failed:
        print("  ✗ " + m)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

### 真实输出

命令：`python _hw36_check.py`（输出存到 `lessons/_out36_hw.txt`）

```text
作业复核：22 / 22 项通过
```

自检 70 项分六组，覆盖课文全部关键结论：

| 组 | 项数 | 查什么 |
|---|---|---|
| 一、版本与包结构 | 14 | 2.2.0 两处一致、packages 三项、package-data 覆盖、无桥接（源码 + AST）、无绝对老模块导入、legacy 27、assets 17 |
| 二、legacy 导入与数据 | 12 | 27 个模块逐个可 import 且 `__file__` 在包内；`NOTE_DIR` / `CORPUS` 指向 assets；停用词 124；CSV 40/81 行；Config 默认首页存在、日志在 cwd；`handle('M03')` 回答不变 |
| 三、测试数量与全量 | 3 | 6 个模块计数 15/17/24/6/7/6；总数 75；源码树 `Ran 75 tests` / `OK` |
| 四、闭包扫描 | 2 | 搬家后 `direct == {}` 且 `closure == {}`；包内 `.py` 总数 46 |
| 五、wheel 解剖 | 12 | 2.2.0 156,203 字节 / 68 条目 / 17 assets / 28 legacy / 7 tests；原始 359,927 / 压缩流 146,427；RECORD 67 通过 0 失败；WHEEL 元信息；2.1.0 21 条目 |
| 六、隔离 venv 与手算 | 27 | 旧版失败、新版安装成功、venv 路径在 site-packages、资产路径、停用词 124、回答正确、首页存在、75 测试 OK、命令行 2.2.0、`--ask` 回答、日志不污染、`pip show`、venv 磁盘上真有 `legacy/day30_data.py` 与 `assets/停用词.txt`、手算 8 个数字、README / requirements |

---

## 十七、完整代码拆解：本课新增与改动了哪些文件

### 新增文件（10 个脚本 + 1 个模块 + 1 个测试）

| 文件 | 行数 | 字节 | 作用 |
|---|---|---|---|
| `code/day36_scan_closure.py` | 223 | 9,130 | AST 扫 import + BFS 算依赖闭包；扫运行时数据文件 |
| `code/day36_migrate.py` | 162 | 7,439 | 搬家脚本：27 模块进 `legacy/`、54 行导入改相对、5 处数据路径改写、4 项数据进 `assets/` |
| `code/assistant34/resources.py` | 33 | 1,599 | `asset_path(*parts)`：用 `importlib.resources.files("assistant34")` 定位包内资产 |
| `code/assistant34/tests/test_packaging.py` | 148 | 7,739 | 6 个打包测试（无桥接 / 无绝对导入 / legacy 27 / assets / 包内加载 / 隔离子进程） |
| `code/day36_venv_check.py` | 169 | 7,909 | 隔离 venv 七步验收，产出 `交付数据36.json` |
| `code/day36_wheel_inspect.py` | 167 | 7,531 | wheel 解剖：分类统计 / RECORD 哈希核对 / 新旧对比 |
| `code/day36_compare.py` | 105 | 4,925 | 2.1.0 vs 2.2.0 十六维对照表 |
| `code/day36_handcalc.py` | 147 | 6,935 | 八段手算：闭包账 / 组成账 / 压缩账 / 体积账 / 资产账 / 测试账 / 概率账 / RECORD 账 |
| `code/day36_errors.py` | 197 | 11,635 | 10 个坑现场复现 |
| `code/day36_check.py` | 245 | 13,928 | 70 项自检 |
| `code/_hw36_check.py` | 89 | 4,739 | 22 项作业复核 |
| `code/交付数据36.json` | 42 | 1,881 | venv 验收的结构化结果（自检/复核/对照都读它） |

### 改动文件

| 文件 | 行数 | 字节 | 改了什么 |
|---|---|---|---|
| `code/assistant34/__init__.py` | 44 | 2,440 | 删 `sys.path` 桥接（6 行代码 + 注释）；版本 2.2.0；文档补 `legacy/` / `assets/` / `resources.py` |
| `code/assistant34/config.py` | 153 | 8,242 | `CODE_DIR` → `RUN_DIR = os.getcwd()`；`page_path` 用 `asset_path("day33_page.html")`；加 `from .resources import asset_path` |
| `code/assistant34/assistant.py` | 209 | 9,933 | `OUT_DIR = os.path.dirname(HERE)` → `os.getcwd()` |
| `code/assistant34/router.py` | 185 | 8,923 | 2 行导入改 `from .legacy ...` |
| `code/assistant34/task.py` | 78 | 3,337 | 2 行导入改 `from .legacy ...` |
| `code/assistant34/feedback.py` | 162 | 7,751 | 7 行导入改 `from .legacy ...` |
| `code/assistant34/__main__.py` | 61 | 2,483 | 说明文字 69 → 75 个测试；日志注释改「当前目录」 |
| `code/assistant34/tests/test_delivery.py` | 147 | 7,724 | 双环境（源码树 / `importlib.metadata`）+ 版本 2.2.0 + 过滤 `extra ==` |
| `code/assistant34/tests/test_regression.py` | 90 | 4,302 | `OLD` 改从 `assistant34.legacy` 导入；版本 2.2.0 |
| `code/pyproject.toml` | 44 | 2,279 | 版本 2.2.0；`packages` 加 `assistant34.legacy`；新增 `[tool.setuptools.package-data]` 五行 |
| `code/README.md` | 223 | 10,481 | 版本 2.2.0；目录结构补 `legacy/` `assets/` `resources.py` `test_packaging.py`；安装写两种方式；配置表更新默认路径；版本记录加 2.2.0 |

### 新增包内资产与模块（由搬家脚本生成，非手写）

| 路径 | 数量 | 说明 |
|---|---|---|
| `code/assistant34/legacy/` | 28 个 `.py` | 27 个老模块 + `__init__.py`（`LEGACY_MODULES` 清单，不预加载） |
| `code/assistant34/assets/` | 17 个文件 | `停用词.txt`、`标注留言.csv`、`团长留言80.csv`、`day33_page.html`、`留言/` 13 个文件 |
| `code/dist/shop_assistant-2.2.0-py3-none-any.whl` | 156,203 字节 | 68 条目；RECORD 67/67 哈希通过 |
| `code/.venv36/` | 隔离虚拟环境 | 安装态验收用（Python 3.13.14，只装了 shop-assistant 2.2.0） |

### 交付说明书 `README.md`（2.2.0 全文，嵌进课文方便对照）

> 文件：`code/README.md`（以下为全文；原文一级标题：社区团购小助手 · shop-assistant（assistant34））

一个**纯 Python 标准库**写的小助手：用户说一句话，先由「前台导诊」分流到三条专线——
办事（查价格 / 查库存 / 算运费 / 查订单）、反馈（分词 → 情感 → 关键词 → 相似留言 → 主题堆）、
闲聊或反问澄清——再通过 HTTP 接口对外提供服务。

- 发行名（pip 用）：`shop-assistant`
- 导入名（import 用）：`assistant34`
- 当前版本：`2.2.0`（Python ≥ 3.11）
- 运行时第三方依赖：**0 个**
- 交付形态：**v2.2.0 起自带全部老模块与数据文件**，`pip install .` 与 `pip install -e .` 都可用，装到任何目录都能独立运行

---

### 1. 它能做什么

| 你说的话 | 去向 | 你会看到 |
|---|---|---|
| 番茄还有货吗？ | 办事 · 查库存 | `查库存(番茄)=番茄 还剩 十份` |
| 我要买土豆送到乡下，一共要多少钱？还有货吗？ | 办事 · 3 步工具调用 | 价格 + 库存 + 运费三段结果 |
| 包装结实，苹果一个没压坏，放心。 | 反馈 · 情感 + 关键词 + 相似留言 | `已登记为【差评】…`（已知局限，见第 6 节） |
| 送到小区要运费吗？ | 反问澄清 | 提示补充商品名 / 订单号 |
| 你好，在吗？ | 闲聊兜底 | 告诉你能办哪两类事 |

---

### 2. 目录结构

```
code/                          ← 项目根目录（pyproject.toml 所在层）
├── pyproject.toml             身份证 + 安装说明书（打包配置，含 package-data）
├── requirements.txt           运行时配料表（空：纯标准库）
├── requirements-web.txt       可选：只给 Flask / FastAPI 对照脚本用
├── README.md                  本文件
└── assistant34/               包（真正被安装的东西）
    ├── __init__.py            门面：Config / ChatService / handle / __version__
    ├── __main__.py            命令行入口：python -m assistant34
    ├── config.py              配置三层：默认值 < SHOP_* 环境变量 < 命令行
    ├── resources.py           包内数据定位：asset_path("停用词.txt")（第 36 课新增）
    ├── service.py             ChatService：校验 / 兜底 / 记账 / 日志
    ├── server.py              标准库 HTTP 门面：make_server(config)
    ├── data.py router.py task.py feedback.py assistant.py
    ├── legacy/                第 36 课搬进来的 27 个老模块（day16_clean.py … day32_assistant.py）
    ├── assets/                第 36 课搬进来的数据文件
    │   ├── 停用词.txt          124 个停用词
    │   ├── 留言/               12 条留言 txt（含 1 个 GBK 文件）
    │   ├── 标注留言.csv         40 条标注语料（20 好评 / 20 差评）
    │   ├── 团长留言80.csv       81 条语料
    │   └── day33_page.html     首页 HTML
    └── tests/                 6 个测试模块，75 个测试
        ├── test_config.py     15 个
        ├── test_service.py    17 个
        ├── test_http.py       24 个
        ├── test_regression.py  6 个
        ├── test_delivery.py    7 个（第 35 课新增：交付一致性）
        └── test_packaging.py   6 个（第 36 课新增：打包完整性）
```

---

### 3. 安装

需要 Python 3.11 或更高版本。建议先建一个独立虚拟环境：

```bash
# 在 code/ 目录下执行
python -m venv .venv
.venv\Scripts\activate            # Windows（PowerShell / cmd 通用）
# source .venv/bin/activate       # macOS / Linux

# 方式 A：普通安装（把包复制进 site-packages，可脱离 code/ 独立运行）
python -m pip install .

# 方式 B：可编辑安装（site-packages 里只放指针，改源码立刻生效，适合本机开发）
python -m pip install -e .
```

安装完成后，**任何目录**下都能 `import assistant34`，命令行也会多出 `shop-assistant` 命令：

```bash
shop-assistant --version
# assistant34 2.2.0
```

> `-e` 是 editable（可编辑）的意思：site-packages 里只放一个「指针」，指向 `code/assistant34`。
> 不加 `-e` 的 `pip install .` 会把代码**复制**一份到 site-packages，之后改源码不会生效。

**交付形态说明（v2.2.0 起）**：v2.1.0 只支持 `-e`，因为当时 `router.py / task.py / feedback.py`
还 import 着 `code/` 下的老模块（`day18_data`、`day30_data`、`day31_agent` 等）以及
`标注留言.csv`、`留言/`、`停用词.txt` 等数据文件，它们不在 wheel 里。
v2.2.0 已把**依赖闭包里的 27 个老模块**搬进 `assistant34/legacy/`，把**4 项数据文件 + 首页**搬进
`assistant34/assets/`，删除了 `__init__.py` 里临时补 `sys.path` 的桥接；
`pyproject.toml` 增加 `[tool.setuptools.package-data]` 把数据打进 wheel。
所以现在 `pip install .`（非可编辑）装出来的包**不再依赖 `code/`**，可以从任何目录运行与测试。

---

### 4. 快速开始

在 `code/` 目录下执行：

```bash
# ① 跑全部单元测试（75 个）
python -m unittest discover -s assistant34/tests -t .

# ② 单条问答（走 ChatService，含长度校验与日志）
python -m assistant34 --ask "番茄还有货吗？"

# ③ 启动网页 + JSON 接口（默认 127.0.0.1:8765）
python -m assistant34.server --port 8765
```

装好之后也可以离开 `code/`，在任意目录跑（测试也一样）：

```bash
python -m unittest assistant34.tests.test_packaging -v
python -m unittest discover -s <site-packages>/assistant34/tests -t <site-packages>
```

启动后浏览器打开 `http://127.0.0.1:8765/`，或者直接发请求：

```bash
curl -X POST http://127.0.0.1:8765/api/chat -H "Content-Type: application/json" -d "{\"text\": \"番茄还有货吗？\"}"
```

---

### 5. 配置（8 项，三层优先级）

优先级从低到高：**默认值 < 环境变量 `SHOP_*` < 命令行参数**（右边盖左边）。

| 配置项 | 默认值 | 环境变量 | 命令行 | 范围 / 说明 |
|---|---|---|---|---|
| host | 127.0.0.1 | SHOP_HOST | --host | 监听地址 |
| port | 8765 | SHOP_PORT | --port | 0~65535，0 = 让系统挑空闲端口 |
| max_text | 200 | SHOP_MAX_TEXT | --max-text | 1~100000，单条消息最多多少字 |
| max_body | 4096 | SHOP_MAX_BODY | --max-body | 1~10000000，请求体最多多少字节 |
| service_name | assistant34 | SHOP_SERVICE_NAME | --service-name | /api/health 里显示 |
| log_path | 当前目录/服务日志34.log | SHOP_LOG_PATH | --log-path | 业务日志（v2.2.0 起写运行目录，不再写 code/） |
| access_log | 当前目录/服务访问34.log | SHOP_ACCESS_LOG | --access-log | 访问日志（同上） |
| page_path | 包内 assets/day33_page.html | SHOP_PAGE_PATH | --page-path | 首页 HTML（随包走，装到哪都在） |

PowerShell 设置环境变量的写法是 `$env:SHOP_PORT="9000"`；cmd 是 `set SHOP_PORT=9000`；
bash 才是 `export SHOP_PORT=9000`。

---

### 6. 接口契约

**GET /api/health → 200**

```json
{"ok": true, "service": "assistant34", "requests": 0, "errors": 0}
```

**GET /api/stats → 200**

```json
{"service": "assistant34", "requests": 0, "ok": 0, "errors": 0, "avg_ms": 0.0, "max_ms": 0.0}
```

**POST /api/chat**

请求体必须是 `{"text": "你要说的话"}`，UTF-8 编码，`Content-Length` 必填且不超过 `max_body` 字节。

成功（200）：

```json
{"ok": true, "rid": "W0001", "code": "OK", "route": "task", "intent": "stock_check",
 "reply": "查库存(番茄)=番茄 还剩 十份", "elapsed_ms": 0.1}
```

失败（4xx / 5xx，统一 6 字段，没有 `http_status` 字段——它只决定状态码）：

```json
{"ok": false, "rid": "W0003", "code": "EMPTY_TEXT", "error": "消息不能为空", "elapsed_ms": 0.0}
```

| 状态码 | code | 触发条件 |
|---|---|---|
| 400 | BAD_TYPE | `text` 不是字符串（如 123） |
| 400 | EMPTY_TEXT | `text` 去掉首尾空白后为空 |
| 413 | TOO_LONG | 字数超过 `max_text` |
| 400 | BAD_JSON / BAD_ENCODING / BAD_REQUEST / BAD_LENGTH | 请求体不合法 |
| 411 | LENGTH_REQUIRED | 缺 `Content-Length` 头 |
| 413 | TOO_LARGE | 请求体字节数超过 `max_body` |
| 404 | NOT_FOUND | 路径不存在 |
| 405 | METHOD_NOT_ALLOWED | 方法不对（响应带 `Allow` 头） |
| 500 | INTERNAL | 服务内部错误（响应不含堆栈，凭 `rid` 查日志） |

**已知局限（如实写明）**

1. 路由是 8 条手写规则，不是模型；换个没见过的说法可能分错。
2. 情感模型训练语料只有 40 条；「包装结实，苹果一个没压坏，放心。」因为停用词把「没」过滤掉、
   「没压坏」塌成「压坏」，会被判成差评（第 18 课已记录，回归测试要求它「保持不变」）。
3. 规则路由会把带「价格」二字的评价误判成澄清，已用评价词守卫缓解，但仍是规则。
4. `legacy/` 里的老模块保留了第 16~32 课「单独运行时的演示输出」写法；它们只在 `__main__` 下执行，
   被 import 时只提供函数与数据，不会写任何文件。

---

### 7. 可选：轻量 Web 框架对照

`code/` 下有三个对照脚本（需要另装可选依赖 `pip install -r requirements-web.txt`）：

| 脚本 | 作用 |
|---|---|
| `day35_flask_app.py` | 同一份 `ChatService` 挂到 Flask 3 门面 |
| `day35_fastapi_app.py` | 同一份 `ChatService` 挂到 FastAPI（含把 422 对齐成 400 契约） |
| `day35_compare.py` | 三框架同请求对照、契约差异、延迟与依赖数实测 |

不装 Flask / FastAPI 也完全不影响主程序与 75 个测试。

---

### 8. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.0 | 2026-12-17 | 第 32 课：散装脚本 day32_*，NLP 小助手 |
| 2.0.0 | 2026-12-18 | 第 34 课：收进 `assistant34` 包，配置三层 + ChatService + make_server + 62 个 unittest |
| 2.1.0 | 2026-12-18 | 第 35 课：新增 `__main__.py` 命令行入口、`pyproject.toml` 可安装包、README / requirements 交付三件套、`test_delivery.py` 7 个测试（共 69 个）；行为不变 |
| 2.2.0 | 2026-12-18 | 第 36 课：27 个老模块搬进 `legacy/`、4 项数据 + 首页搬进 `assets/`、删 `sys.path` 桥接、加 `resources.py` 与 `package-data`；支持 `pip install .` 独立安装；新增 `test_packaging.py` 6 个测试（共 75 个）；行为不变 |

---

## 十八、Python 工程化四课收官回顾（第 33 → 36 课）

| 课 | 主题 | 关键产物 | 测试数 | 交付形态 |
|---|---|---|---|---|
| 第 33 课 | 把项目变成服务：异常、日志与网页接口 | `day33_service` / `day33_server` / `day33_page.html` / 55 项自检 | —（脚本自检） | 脚本 |
| 第 34 课 | 类与模块化重构 + unittest | `assistant34` 包 v2.0.0 / 配置三层 / `ChatService` / `make_server` | 62 个（167 断言） | 包（源码树） |
| 第 35 课 | 项目交付与轻量 Web 框架对照 | `pyproject.toml` / `requirements*.txt` / `README.md` / `__main__.py` / `test_delivery.py` / 三框架对照 / wheel 2.1.0（49,196 字节） | 69 个 | 可 `pip install -e .`（只支持 `-e`） |
| **第 36 课** | **打成可独立分发的包（收官）** | `legacy/` 27 模块 / `assets/` 17 文件 / `resources.py` / `package-data` / `test_packaging.py` / wheel 2.2.0（156,203 字节） | **75 个** | **`pip install .` 与 `-e` 都可用；全新 venv 75 测试全绿** |

把四课串成一句话：**第 33 课让代码「能对外服务」，第 34 课让代码「能被测试守护」，第 35 课让代码「能被安装交付」，第 36 课让代码「离开你家也能活」。** 这就是「<mark class="term-hl">工程化</mark>」四个字的全部内容：不是写更多功能，而是让已有的功能可复现、可验证、可搬运。


---

## 十九、今日作业（约 60 分钟，6 项，每项都有肉眼可见的验证点）

| # | 任务 | 预计分钟 | 验证点 |
|---|---|---|---|
| 1 | 源码树验收 | 5 | `python -m unittest discover -s assistant34/tests -t .` → `Ran 75 tests` / `OK`；`python day36_scan_closure.py` → `包外本地依赖：0 个`、`legacy 模块：27 个`、`assets 文件：17 个` |
| 2 | 隔离 venv 三连 | 10 | `.venv36/Scripts/shop-assistant.exe --version` → `assistant34 2.2.0`；在任意无关目录跑 `-I` 导入看到 `__file__` 在 `.venv36\Lib\site-packages\assistant34\`；安装态跑 75 个测试 `OK` |
| 3 | 手算 7 个数字 | 10 | 27÷11=2.45；16÷27=59.3%；211027÷359927=58.6%；146427÷359927=40.7%；156203÷49196=3.18；0.99^75=0.4706；156203−146427=9776 |
| 4 | wheel 解剖 | 10 | `python day36_wheel_inspect.py --compare` → 68 条 / 67 哈希通过 / 2.1.0 21 条 / assets 17 / legacy 28 |
| 5 | 跑 10 个坑 | 15 | `python day36_errors.py` 打印 10 个坑；能口头说清坑 3（`data/` 顶掉 `data.py`）和坑 5（glob 不递归）的原因 |
| 6 | 破坏实验（记得还原） | 10 | 把 `assistant34/resources.py` 里 `joinpath("assets")` 改成 `joinpath("assets2")` → `python -m unittest assistant34.tests.test_packaging -v` 亮红灯 `FAILED (failures=2)`（test_04 报 `assets2\停用词.txt` 不存在；test_05 报 `0 != 124`）→ 改回 `assets` → `Ran 6 tests ... OK` |
| 7 | 作业复核 | 5 | `python _hw36_check.py` → `作业复核：22 / 22 项通过` |

作业 6 的现象值得先说一句：`resources.py` 指错目录后，`import day16_clean` **并不报错**——`load_stopwords()` 里写了「文件不存在就打印警告并返回空集合」。于是 `STOPWORDS` 悄悄变成 0 个，停用词不过滤了，分词结果全变。**静默降级比直接崩溃更危险**，只能靠 `test_05` 的 `assertEqual(len(...), 124)` 抓出来。这就是「测试是自给的反馈来源」。

---

## 二十、自测（10 题，答案就在每题下面）

**第 1 题（依赖闭包）**：进度里写「把 10 个老模块搬进包」，为什么实际搬了 27 个？请列出至少 3 个属于「朋友的朋友」的模块。

**答案**：10 个是「运行时直接依赖」（feedback 7 个 + router 新增 2 个 + task 2 个，去重后 10 个），加上测试对照用的 `day32_assistant` 共 11 个直接依赖。这 11 个模块自己又 import 别的老模块：例如 `day20_data` 依赖 `day17_data` / `day17_tfidf` / `day19_data`；`day30_data` 依赖 `day29_dialog`，`day29_dialog` 又依赖 `day28_qa` 和 `day24_data`；`day31_agent` 依赖 `day30_tools` / `day31_data` / `day31_planner`。一路展开去重后是 27 个模块（210,335 字节）。只搬 11 个会漏 16 个（59.3%），装到别的机器上照样 `ImportError`。

**第 2 题（相对导入）**：`from . import day30_data` 和 `import day30_data` 有什么区别？`from ..resources import asset_path` 里的两个点是什么意思？

**答案**：`import day30_data` 是绝对导入，Python 去 `sys.path` 的各个目录里找顶层模块 `day30_data.py`——装进 `site-packages` 后 `code/` 不在 `sys.path` 里，找不到就报错。`from . import day30_data` 是相对导入，一个点表示「当前包」（在 `assistant34/legacy/` 的文件里就是 `assistant34.legacy`），只在包内部找同伴，不依赖 `sys.path`。两个点表示「上一级包」：`legacy` 的上一级是 `assistant34`，所以 `from ..resources import asset_path` 拿到的是 `assistant34/resources.py` 里的函数。

**第 3 题（同名冲突）**：为什么数据目录不能叫 `assistant34/data/`？如果真这么干并且目录里放了 `__init__.py`，会出现什么现象？

**答案**：包里已经有一个 `assistant34/data.py`（19 条消息 + 6 堆主题名）。Python 的导入优先级里「普通包（目录带 `__init__.py`）」排在「同名 `.py` 文件」前面，所以 `from . import data as D` 会拿到 `data/__init__.py` 这个包，而不是 `data.py` 模块——`D.MESSAGES`、`D.CLUSTER_NAMES` 全都没有，`router.py` / `assistant.py` 会 `AttributeError`。坑 3 的复现输出：`import pkg.data` 拿到的是 `pkg/data/__init__.py`，`WHO` 是 `package data/` 而不是 `module data.py`。所以数据目录改叫 `assets/`。

**第 4 题（package-data）**：`pyproject.toml` 里写了 `"assistant34" = ["assets/*"]`，打出来的 wheel 里少了什么？怎么改？

**答案**：glob `assets/*` 不递归，只匹配 `assets/` 第一层的文件（`停用词.txt`、`标注留言.csv`、`团长留言80.csv`、`day33_page.html`），`assets/留言/` 子目录里的 12 条 `.txt` 和 `说明.md` 全部漏掉（坑 5 的最小项目实测：只进 `a.txt`，`sub/b.txt` 没进）。要单独加两行：`assets/留言/*.txt` 和 `assets/留言/*.md`。漏了的话，装好的 venv 里 `day17_data.NOTE_DIR` 指向的目录不存在，`load_docs` 读不到留言。

**第 5 题（报错排查）**：在全新 venv 里 `import assistant34` 报 `ModuleNotFoundError: No module named 'day30_data'`，列出两个最可能的原因和对应的检查命令。

**答案**：原因 A：装的是旧版（2.1.0 或更早）的 wheel，老模块还没进包——检查 `.venv36/Scripts/python.exe -m pip show shop-assistant` 看 Version 是不是 2.2.0，或直接看 `site-packages/assistant34/legacy/day30_data.py` 在不在。原因 B：包内还有没改相对导入的绝对导入（比如手工改漏了 `router.py` 的 `import day30_data as D30`，或把桥接删了但没搬模块）——检查 `grep -rn "^\s*import day3" code/assistant34/*.py`，或直接跑 `python -m unittest assistant34.tests.test_packaging -v` 看 `test_02_no_absolute_old_module_imports` 报出的文件名与行号。补充检查：`python day36_scan_closure.py` 若「直接依赖的包外老模块」不是 0 个，说明还有漏网的绝对导入。

**第 6 题（报错排查）**：`pip install .` 之后启动服务，`GET /` 返回 500，日志里是 `FileNotFoundError: ...\site-packages\day33_page.html`。根因是什么？怎么修？

**答案**：根因是 `config.py` 的默认 `page_path` 还按「包的上一级就是 `code/`」来拼（`os.path.join(CODE_DIR, "day33_page.html")`）。装进 `site-packages` 后「包的上一级」变成 `site-packages/`，那里没有 `day33_page.html`。修法：把首页复制进 `assistant34/assets/day33_page.html`，默认值改成 `asset_path("day33_page.html")`（走 `importlib.resources.files("assistant34")`），`pyproject.toml` 的 `package-data` 加上 `assets/*.html`。同理，日志默认路径从 `CODE_DIR` 改成 `os.getcwd()`，避免往安装目录写文件。

**第 7 题（报错排查）**：在安装好的 venv 里跑 `test_delivery`，报 `AssertionError: Lists differ: ['flask>=3.0; extra == "web"', ...] != []`。根因与修法？

**答案**：`test_delivery` 在安装态用 `importlib.metadata.distribution("shop-assistant").requires` 读依赖。`requires` 会把 `[project.optional-dependencies] web` 也变成 `Requires-Dist`，带 `; extra == "web"` 环境标记，所以看起来「有 4 个依赖」。修法：断言「零运行时依赖」前先过滤——`runtime = [r for r in (dist.requires or []) if "extra ==" not in r]`，过滤后为空列表。`test_03` 和 `test_06` 都用了这个过滤后的列表。

**第 8 题（计算）**：2.2.0 wheel 原始 359,927 字节、压缩流 146,427 字节、整包 156,203 字节。求压缩流占比、整包占比、zip 开销占整包比例；2.1.0 整包 49,196 字节，2.2.0 是它的几倍？

**答案**：压缩流占比 = 146,427 ÷ 359,927 = 40.7%（省 59.3%）；整包占比 = 156,203 ÷ 359,927 = 43.4%；zip 开销 = 156,203 − 146,427 = 9,776 字节，占整包 9,776 ÷ 156,203 = 6.3%；体积倍数 = 156,203 ÷ 49,196 = 3.18 倍。多出来的 107,007 字节里，27 个老模块源码占 211,027 原始字节（压缩后约 3,963 字节/模块）。

**第 9 题（安装态测试）**：为什么 `test_delivery.py` 要分「源码树模式」和「安装态模式」？如果只保留第 35 课「直接读 `pyproject.toml`」的写法，会在哪里挂？

**答案**：`test_delivery.py` 第 35 课用 `ROOT = 上两级目录` 再打开 `ROOT/pyproject.toml`、`ROOT/README.md`、`ROOT/requirements.txt`。源码树里 `ROOT` 是 `code/`，文件都在；`pip install .` 后测试文件在 `site-packages/assistant34/tests/`，`ROOT` 变成 `site-packages/`，那三样文件都不在 wheel 里 → `test_01`（版本）`FileNotFoundError`、`test_06`（README / requirements）`FileNotFoundError`，至少 2 个挂，整个「安装态 75 测试全绿」就无从谈起。安装态改用 `importlib.metadata` 读已安装发行包的 `METADATA` / `entry_points` / `WHEEL`，断言的是同一件事，只是换了数据源。

**第 10 题（概念辨析）**：`pip install -e .` 和 `pip install .` 有什么区别？各自适合什么场景？为什么 `pip install .` 之后改源码不生效？

**答案**：`-e`（editable，可编辑安装）在 `site-packages` 里只放一个「指针」（editable finder / `.pth` 钩子），指向 `code/assistant34`，所以任何目录 `import assistant34` 拿到的都是源码树里的文件，改一行源码立刻生效——适合本机开发、边改边跑测试。`pip install .`（普通安装）会把包**复制**一份进 `site-packages`，之后运行的是副本，改 `code/` 里的源码不会影响已安装副本（要重新 `pip install .` 或 `--force-reinstall` 才更新）——适合交付给别人、部署到别的机器。也正因为它复制后脱离 `code/`，第 35 课才会暴露 `No module named 'day30_data'`，逼着我们这一课把老模块与数据全部搬进包。

---

## 二十一、英语术语表（本课 30 个词）

| 英语 | 中文 | 一句话记住 |
|---|---|---|
| dependency | 依赖 | 你要用的别人写的东西 |
| dependency closure | 依赖闭包 | 依赖 + 依赖的依赖 + …… 全部展开 |
| transitive | 传递的 | 「朋友的朋友」也算 |
| direct dependency | 直接依赖 | 代码里直接 import 的那个 |
| import | 导入 | 把别的模块拿来用 |
| relative import | 相对导入 | `from . import x`，只在包内部找 |
| absolute import | 绝对导入 | `import x`，去 `sys.path` 里找 |
| package | 包 | 带 `__init__.py` 的文件夹 |
| subpackage | 子包 | 包里的包，如 `assistant34.legacy` |
| namespace | 命名空间 | 名字的归属地，避免重名打架 |
| package data | 包数据 | 跟着包一起分发的非代码文件 |
| asset | 资产 | 本课对数据文件（txt/csv/html）的称呼 |
| resource | 资源 | 包内可读取的数据文件 |
| `importlib.resources` | 资源定位标准库 | `files("包名")` 找到包自己的目录 |
| metadata | 元数据 | 描述包自己的数据：名字、版本、依赖 |
| distribution | 发行包 | pip 安装的单位（`shop-assistant`） |
| wheel | `.whl` 安装包 | zip 格式的预构建包 |
| RECORD | 装箱单 | wheel 里每个文件的路径 + sha256 + 字节数 |
| hash / sha256 | 哈希 / 摘要 | 内容的「指纹」，改一个字就变 |
| base64url | URL 安全编码 | RECORD 里哈希的写法，末尾 `=` 可省 |
| editable install | 可编辑安装 | `pip install -e .`，放指针不改文件 |
| regular install | 普通安装 | `pip install .`，复制文件进 site-packages |
| site-packages | 第三方包目录 | 虚拟环境里装包的地方 |
| virtual environment | 虚拟环境 | 独立的 Python 小房间（`venv`） |
| isolated mode | 隔离模式 | `python -I`，不认环境变量与当前目录 |
| `package-data` | 包数据配置 | 告诉 setuptools 哪些非 `.py` 要打包 |
| glob | 通配符 | `*` 匹配一层文件，不递归子目录 |
| build backend | 构建后端 | 真正执行打包的工具（`setuptools.build_meta`） |
| Semantic Versioning | 语义化版本 | 主.次.修；加功能动「次」 |
| regression test | 回归测试 | 改完确认旧行为没变 |

---

## 二十二、常见报错速查表

| 报错 / 现象 | 原因 | 解法 |
|---|---|---|
| `ModuleNotFoundError: No module named 'day30_data'`（安装后） | 老模块没进包，或包内还有绝对导入 | 用 `legacy/` + 相对导入；跑 `test_packaging` 定位漏网文件 |
| `ImportError: cannot import name 'c' from 'pkg2'` | `from . import c` 时包内没有 `c` 模块（朋友的朋友没搬） | 按闭包搬齐 27 个 |
| `from . import data as D` 拿到的不是 `data.py` | 存在同名 `data/` 包，包优先于模块 | 数据目录改名 `assets/` |
| `FileNotFoundError: ...\assets\停用词.txt` | `package-data` 没写，数据没进 wheel | `[tool.setuptools.package-data]` 点名 |
| wheel 里少了 `assets/留言/*.txt` | `assets/*` glob 不递归 | 子目录单独写一行 |
| `FileNotFoundError: ...\site-packages\day33_page.html` | 默认 `page_path` 还按 `code/` 算 | 首页进 `assets/` + `asset_path` |
| 日志出现在 `site-packages\服务日志34.log` | 默认 `log_path` 指向包的上一级 | 默认写 `os.getcwd()` |
| `TypeError: argument of type 'NoneType' is not iterable`（子进程测试里） | Windows 管道 GBK 输出被按 UTF-8 解码，读取线程崩、`stdout=None` | 子进程 `sys.stdout.reconfigure(encoding="utf-8")` |
| `test_delivery` 报 `['flask>=3.0; extra == "web"', ...] != []` | `metadata.requires` 含可选依赖 | 过滤 `extra ==` 行 |
| `test_delivery` 报 `FileNotFoundError: ...pyproject.toml`（安装态） | 测试只会读源码树文件 | 加 `importlib.metadata` 安装态分支 |
| `error: Multiple top-level packages discovered in a flat-layout` | `packages` 没写，setuptools 自动扫描抓到一堆 `dayNN_*.py` | 手写 `packages = ["assistant34", "assistant34.legacy", "assistant34.tests"]` |
| `pip install .` 后改源码不生效 | 普通安装是拷贝，不是指针 | 开发用 `-e`，或改完重新 `pip install . --force-reinstall` |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb2` | 用 utf-8 读 GBK 留言文件 | 用 `read_text_safe`（第 16 课起就在用） |

---

## 二十三、本课图解

**视觉论点**：**搬家要按「依赖闭包」搬，不是按「直接朋友」搬——27 个老模块进 `legacy/`、17 个数据文件进 `assets/`、删桥接、配 `package-data`，同一个 `pip install .` 才能从 `ModuleNotFoundError` 变成 `Ran 75 tests OK`；行为一字不改（19/19 回归）。**

图解文件（与课程 Markdown 同目录）：
- `编程/Python/课程/第36课_把项目打成可独立分发的包_图解.excalidraw`（可编辑源文件）
- `编程/Python/课程/第36课_把项目打成可独立分发的包_图解.png`（原始预览）
- `编程/Python/课程/第36课_把项目打成可独立分发的包_图解.jpg`（邮件内联与附件用）

图解按邮件渲染规则拆成 6 块竖排（标题 / ① 依赖闭包 / ② 搬家三件事 / ③ 旧版怎么挂 / ④ 新版怎么过 / 代码与实测数字区），正文开头内联显示。

---

## 二十四、本课小结与下一站

**这一课你掌握了**：

1. 依赖闭包不是数出来的，是用 AST + BFS 算出来的（11 → 27）；
2. 包里用相对导入（`from . import x` / `from .legacy import x`），不靠 `sys.path`；
3. 数据文件进 `assets/`、用 `importlib.resources` 定位、用 `package-data` 点名打包（glob 不递归）；
4. 删掉 `sys.path` 桥接，同时拔掉 `CODE_DIR` / `OUT_DIR` 这类「源码树假设」；
5. 测试分两种环境：源码树读文件、安装态读 `importlib.metadata`，同一套断言两边都跑；
6. 在全新隔离 venv 里用 `-I` 从无关目录验证「装到哪都能跑」，75 个测试全绿；
7. 看懂 wheel 的 `RECORD`（67/67 哈希通过）、`METADATA`、`entry_points.txt` 与 `py3-none-any`；
8. 行为不变的证据是回归测试 19/19 逐字相同，而不是「我觉得没改」。

> 一句话：**可分发 = 自给自足（闭包齐全）+ 可定位（资源随包走）+ 可验证（安装态测试 + RECORD 装箱单）。**

**下一站**：Python 工程化四课收官。接下来进入 **Python 进阶① 并发编程入门：线程池、进程池与 asyncio 初体验**——把 `ChatService` 放进线程池压测、实测 GIL 对 CPU 任务的影响、用 `concurrent.futures` 与 `asyncio` 两种写法对照同一批请求（以届时 `progress_tech.md` 的「下一站」为准）。