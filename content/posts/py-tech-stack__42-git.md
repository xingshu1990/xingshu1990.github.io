---
title: "第42课｜Git 入门：给作品线装上「时间机器」"
url: "/py-tech-stack/42-git/"
slug: "42-git"
date: 2026-12-22T00:00:05+08:00
description: "Git 入门：给作品线装上「时间机器」：一句话说清本课的「最小可验证闭环」 运行 python day42_loop.py：看到 main (root-commit) 54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数 和 …"
categories:
  - Python技术栈
tags:
  - 作品线
  - Git
  - Python技术栈
lesson: 42
seo:
  images:
    - "/images/lessons/py-tech-stack/42-git-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果42.json`、`手算42.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第42课｜Git 入门：给作品线装上「时间机器」（1/6）](/images/lessons/py-tech-stack/42-git-01.webp)

---

## 一句话说清本课的「最小可验证闭环」

运行 `python day42_loop.py`（脚本见本页底部下载卡片）：看到 `[main (root-commit) 54a5bf4] v1：作品线基础版——留言数、平均字数、提及退款数` 和 `[main e447bfd] v2：增加好评数与好评率` 两行提交回执，再看到 `git log --oneline` 列出这两条快照，最后 `git status` 说 `nothing to commit, working tree clean`。这三样出来，闭环就通了。

本课其余 9 站，都是在这台「时间机器」上加装：看改动（diff）→ 改坏退回（restore）→ 已提交的坏版本怎么救（revert / reset / reflog）→ 翻旧版本（show / tag）→ 平行时间线（分支与合并）→ 哪些文件不该进仓库（.gitignore）→ 用 Python 调 git（subprocess 封装）→ 手算 → 12 个坑 → 自检与作业。

## 生活化引入：论文文件夹里的「最终版_真的最终版_改3」

你大概见过这样的文件夹：

```text
毕业论文/
  开题报告.docx
  开题报告_改.docx
  开题报告_最终版.docx
  开题报告_最终版2.docx
  开题报告_真的最终版.docx
  开题报告_真的最终版_导师改过.docx
```

想回到「三天前没改坏的那一版」，只能靠文件名猜；想知道「到底改了哪几句」，只能把两个文件并排瞪眼看；两个人同时改，只能微信发来发去，最后谁改了什么全乱。

**[Git](/py-tech-stack/43-git/) 就是给文件夹装一台「带说明的拍立得 + 时间机器」**：

- 每拍一次快照（`git commit`），就给整个文件夹存一份「当时的样子」+ 一句说明 + 一串 40 位指纹；
- 每次快照只记录**跟上一张快照的差异**，不是把整个文件夹复制一遍，所以体积小；
- 任何一张旧快照都能翻出来（`git show` / `git checkout`），改坏了能退回（`git restore`），提交过的坏版本能抵消（`git revert`）；
- 想试一个新功能，可以开一条平行时间线（分支 `git switch -c`），试成了再合并（`git merge`），试砸了直接把这条线删掉，主线一点不受影响。

三个区域，先记住这张「快递[打包](/py-tech-stack/08-def/)」的比喻，后面所有命令都围着它转：

| Git 名词 | 大白话 | 类比 |
|---|---|---|
| 工作区 working tree | 你正在编辑的那些文件 | 桌上摊开的草稿 |
| 暂存区 staging area / index | 「下一张快照要包含哪些改动」的清单 | 打包台：挑好要寄的东西放上去 |
| 仓库 repository（`.git` 文件夹） | 所有历史快照 + 元数据 | 档案柜：寄出去的每一箱都留底 |

所以一次提交永远是三步：**改文件（工作区）→ `git add`（放上打包台）→ `git commit`（封箱入柜）**。少一步都不算数。

## 本课构建顺序路线表（共 10 站，约 100 分钟）

| 站 | 解决什么 | 新增内容 | 验证点 | 预计分钟 |
|---|---|---|---|---|
| 1 | 让 Python 稳定调用 git | `day42_common.py` | `git version 2.55.0.windows.3`；`Initialized empty Git repository` | 8 |
| 2 | 第一次、第二次提交 | `day42_loop.py` | `54a5bf4` v1、`e447bfd` v2；`working tree clean` | 10 |
| 3 | 看清改了什么、改坏退回 | `day42_diff_restore.py` | ` M 作品线.py`；`-`/`+`；restore 后回到 `10.40` | 10 |
| 4 | 已提交的坏版本怎么救 | `day42_revert_reflog.py` | `c7ef025` Revert；`HEAD@{1}` 捞回 | 10 |
| 5 | 翻旧版本 + 分支合并 | `day42_history_branch.py` | `v1.0`/`v2.0`；`6be9197`；`2bcb080` 合并 | 14 |
| 6 | 哪些文件不该进仓库 | `day42_ignore.py` | 3 条规则；`git rm --cached` | 8 |
| 7 | 用 Python 封装 git | `day42_tool.py` | `Git仓库` 类；`变更日志42.md` 579 字符 | 10 |
| 8 | 数字自己算得出 | `day42_handcalc.py` | 40 位 / +66 −10 / 36.8 KB | 8 |
| 9 | 12 个坑现场复现 | `day42_errors.py` | 9 个非 0 退出码 + 3 个静默坑 | 10 |
| 10 | 自检 + 作业 + 报告 | `day42_check.py`、`day42_hw.py`、`_hw42_check.py`、`day42_report.py` | `57 / 57`、`25 / 25` | 12 |
| 机动 | 复跑、改一处看反应 | — | 重跑输出逐字相同 | 4 |

## 整体图：一台时间机器，三层抽屉，五条出口

![第42课｜Git 入门：给作品线装上「时间机器」（2/6）](/images/lessons/py-tech-stack/42-git-02.webp)

```text
工作区（你正在改的文件：作品线.py / README.md / 待办.txt）
   │  git add 文件名                    ┌── git restore 文件名（丢掉还没暂存的改动）
   ▼                                   │
暂存区（打包台：下一张快照的清单）  ◀───┘  git restore --staged 文件名（撤出打包台，改动还在工作区）
   │  git commit -m "说明"
   ▼
仓库 .git（一摞快照，每张带 40 位指纹）
   ├── git log --oneline            看快照列表（从新到旧）
   ├── git diff / git diff --staged 看「工作区 vs 暂存区」/「暂存区 vs 上一张快照」
   ├── git revert HEAD              新增一条反向提交，抵消某次提交（不改历史）
   ├── git reset --hard HEAD~1      把分支指针往回挪一格（改写历史；reflog 可捞）
   ├── git show v1.0:作品线.py      从旧快照里翻出某个文件
   └── git switch -c 分支 → merge   开平行时间线，试成了再合并
```

五条出口，对应五类日常问题：

| 你遇到的情况 | 用哪条命令 | 动不动历史 |
|---|---|---|
| 刚改坏，还没 `add` | `git restore 文件` | 不动历史 |
| 已经 `add` 了，想撤出暂存区 | `git restore --staged 文件` | 不动历史 |
| 已经 `commit` 了，但想抵消它 | `git revert HEAD` | 新增一条提交，不改旧历史 |
| 想回到旧版本看一眼 / 取回单个文件 | `git show` / `git checkout v1.0 -- 文件` | 不动历史 |
| 想把整条线退回到上一次提交 | `git reset --hard HEAD~1` | 移动指针，丢未提交改动 |

---

## 第 1 站：公共底座 `day42_common.py`——给 git 套一层「中文函数」（约 8 分钟）

### 这一步解决什么问题

后面 9 个脚本都要反复执行 `git status`、`git add`、`git commit`、`git log`。如果每个脚本都自己写一遍 `subprocess.run(["git", ...])`，会出现三个麻烦：

1. **路径带空格**（本机工作区是 `WorkBuddy AI`，中间有空格）→ 用 `git -C 路径` 比 `cd` 安全；
2. **中文文件名被转义**成 `\344\275\234...` → 需要 `core.quotepath false`；
3. **每次提交时间不同 → 指纹不同 → 课文输出对不上** → 把提交时间写死成环境[变量](/py-tech-stack/01/)，指纹就完全确定，重跑十遍都一模一样。

这一站把这三件事一次解决，后面所有脚本只 `from day42_common import ...`。

### 新增或改动了什么

- 新增 `day42_common.py`：`重建仓库()`、`写文件()`、`读文件()`、`git()`、`初始化()`、`确保基础仓库()`、`提交条数()`、`确保到()`、`标题()`。
- 约定演示仓库固定在 `code/git演示42/`；每次只删这一个目录，绝不碰别的文件。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课公共工具：给 git 子进程套一层「中文函数」，让每个演示脚本都能重复跑。

设计要点：
1. 所有 git 命令都走 subprocess，固定工作目录、固定编码、固定分页器（不弹 less）。
2. 提交时间用环境变量 GIT_AUTHOR_DATE / GIT_COMMITTER_DATE 写死，
   这样同一份内容重跑得到同一串提交指纹（hash），课文里的输出才可复现。
3. 演示仓库固定放在 code/git演示42/，每次重建前只删这一个目录。
"""
import os
import shutil
import subprocess
import sys

# Windows 控制台默认 gbk，这里统一成 utf-8，避免 → ｜ 这类符号打印失败
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示仓库 = os.path.join(本目录, "git演示42")

# 固定身份与时间：让提交指纹可复现
作者名 = "学员"
作者邮箱 = "student@example.local"
基准时间 = "2026-12-22T09:00:00+08:00"

def 重建仓库(路径=演示仓库):
    """只删掉指定的演示仓库目录，再建一个空文件夹。"""
    if os.path.exists(路径):
        shutil.rmtree(路径)
    os.makedirs(路径)
    return 路径

def 写文件(仓库, 相对路径, 内容):
    """在仓库里写一个 utf-8、LF 换行的文本文件（换行统一，指纹才稳定）。"""
    完整 = os.path.join(仓库, 相对路径)
    上级 = os.path.dirname(完整)
    if 上级 and not os.path.exists(上级):
        os.makedirs(上级)
    with open(完整, "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)
    return 完整

def 读文件(仓库, 相对路径):
    with open(os.path.join(仓库, 相对路径), encoding="utf-8") as f:
        return f.read()

def 提交时间(分钟偏移):
    """第 n 次提交用第 n 分钟，保证先后顺序，又完全确定。"""
    return 基准时间[:14] + "%02d:00+08:00" % 分钟偏移

def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。

    - 时间：传 "09:03" 这样的分钟偏移（int）时，写入作者/提交者日期环境变量
    - 允许失败：True 时不因退出码非 0 抛异常（报错排查脚本要用）
    - 额外环境：临时追加的环境变量（例如屏蔽全局配置来复现「没配身份」）
    """
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"          # 不分页，输出直接回传
    环境["GIT_TERMINAL_PROMPT"] = "0"  # 绝不弹出账号密码输入框
    环境["PYTHONIOENCODING"] = "utf-8"
    if 额外环境:
        环境.update(额外环境)
    if 时间 is not None:
        stamp = 提交时间(时间)
        环境["GIT_AUTHOR_DATE"] = stamp
        环境["GIT_COMMITTER_DATE"] = stamp
    命令 = ["git", "--no-pager", "-C", 仓库, *参数]
    结果 = subprocess.run(命令, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=环境)
    # 只去尾部换行：git status --short 的行首空格有含义（" M" 与 "M " 不同）
    输出 = (结果.stdout + 结果.stderr).rstrip()
    if 结果.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败(%d)：%s\n%s" % (结果.returncode, " ".join(参数), 输出))
    return 结果.returncode, 输出

def 初始化(仓库=演示仓库):
    """建仓库 + 写本地配置：身份、关闭自动换行转换、中文文件名不转义。"""
    git(仓库, "init", "-b", "main")
    git(仓库, "config", "user.name", 作者名)
    git(仓库, "config", "user.email", 作者邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")
    return 仓库

def 确保基础仓库():
    """站 2 之后的脚本都依赖站 1 建好的仓库；不存在就自动补跑一次。"""
    if not os.path.exists(os.path.join(演示仓库, ".git")):
        subprocess.run([sys.executable, os.path.join(本目录, "day42_loop.py")],
                       capture_output=True, text=True, encoding="utf-8")
    return 演示仓库

# 演示仓库的搭建顺序：后一个脚本依赖前一个脚本留下的提交状态
步骤顺序 = ["day42_loop.py", "day42_diff_restore.py", "day42_revert_reflog.py",
          "day42_history_branch.py", "day42_ignore.py"]

def 提交条数(仓库=演示仓库):
    try:
        return len([x for x in git(仓库, "log", "--oneline")[1].splitlines() if x.strip()])
    except Exception:
        return -1

def 确保到(脚本名, 期望提交数):
    """当前仓库的提交数不对时，从 day42_loop.py 起把前置脚本静默重跑一遍。"""
    仓库 = 确保基础仓库()
    if 提交条数(仓库) != 期望提交数:
        for 脚本 in 步骤顺序[:步骤顺序.index(脚本名)]:
            r = subprocess.run([sys.executable, os.path.join(本目录, 脚本)],
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0:
                raise RuntimeError("补跑失败：%s\n%s\n%s" % (脚本, r.stdout[-400:], r.stderr[-400:]))
    return 仓库

def 标题(文本):
    """打印一个小标题，让每段输出一眼能分清是哪条命令。"""
    print("\n===== " + 文本 + " =====")
```

### 真实运行输出

这一站没有单独的 `main`，它的第一次亮相在 `day42_loop.py` 的第 0 步（站 2 会完整跑）：

```text
===== 0. 先确认 git 装没装 =====
git 版本： git version 2.55.0.windows.3
仓库位置： C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\git演示42
Initialized empty Git repository in C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git演示42/.git/
本地配置：user.name=学员 ｜ user.email=student@example.local ｜ core.autocrlf=false
```

### 代码拆解

| 代码 | 为什么这么写 | 不这么写会怎样 |
|---|---|---|
| `["git", "--no-pager", "-C", 仓库, *参数]` | `-C` 让 git 在指定目录执行，不依赖当前目录；`--no-pager` 不分页 | 不加 `--no-pager`，输出多时 git 会启动 `less` 卡住，脚本永远不返回 |
| `GIT_PAGER=cat` + `GIT_TERMINAL_PROMPT=0` | 环境层面再兜一层：不分页、不弹账号密码框 | 在无人值守脚本里卡死 |
| `capture_output=True, text=True, encoding="utf-8", errors="replace"` | 把 stdout/stderr 都收回来并解码成字符串 | Windows 默认 gbk 解码中文或符号会抛 `UnicodeDecodeError` |
| `GIT_AUTHOR_DATE` / `GIT_COMMITTER_DATE` | 提交时间写死，提交指纹可复现 | 每次运行指纹都不同，课文输出和你的输出对不上 |
| `core.autocrlf false` | 关掉 Windows 自动把 `\n` 转成 `\r\n` | 换行被改写 → 文件内容变 → 指纹变 |
| `core.quotepath false` | 中文文件名原样显示 | `git status` 显示 `"\344\275\234\345\223\201\347\272\277.py"`，根本认不出 |
| `输出 = (...).rstrip()` | 只去尾部换行 | 用 `.strip()` 会把 ` M 作品线.py` 行首的空格吃掉，变成 `M 作品线.py`，把「未暂存」误读成「已暂存」 |
| `if 结果.returncode != 0 and not 允许失败: raise` | 默认失败就炸，报错脚本才传 `允许失败=True` | 失败被静默吞掉（第 41 课坑 13 的同类问题） |
| 本地 `user.name` 覆盖全局 | Git 配置就近原则：仓库本地 > 全局 > 系统 | 本机全局是 `xingshu1990`，演示仓库固定成「学员」，输出才不依赖某台机器 |
| `确保到(脚本名, 期望提交数)` | 单独跑某一站时，自动从 `day42_loop.py` 补跑前置脚本 | 直接跑站 5 会因为仓库状态不对而得到完全不同的指纹 |

### 数学小课堂 1：退出码 0 / 1 / 128 是什么意思

程序跑完会返回一个 0–255 的整数，叫**退出码**（exit code）。约定：**0 = 成功，非 0 = 失败**。

| 退出码 | Git 里的含义 | 本课例子 |
|---|---|---|
| 0 | 成功 | `git status`、`git commit` 成功 |
| 1 | 一般失败 | `git commit` 没东西可提交、`git restore` 文件名不存在、合并冲突 |
| 128 | fatal（致命错误，命令根本没跑成） | 不在仓库里、没配身份、`git add` 路径不存在、`git push` 没远程 |

脚本判断成败看 `returncode == 0`，**不看屏幕上有没有红字**——因为有的命令失败时退出码是 1，输出却是一句很温和的 `nothing to commit`（站 9 的坑 03）。

### 英语小课堂 1：这一站的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| repository | 仓库 | repo 是缩写，就是那个 `.git` 文件夹 |
| init | initialize 初始化 | `git init` 建仓库 |
| config | configuration 配置 | `git config user.name` |
| subprocess | 子进程 | Python 开一个子进程去跑 git 命令 |
| argument | 参数 | `["add", "作品线.py"]` 里的每一项 |
| exit code / returncode | 退出码 | 0 成功，非 0 失败 |
| encoding | 编码 | `utf-8` 还是 `gbk` |
| deterministic | 确定性的 | 同样输入永远同样输出（本课的指纹可复现） |

### 验证点（30 秒）

```bash
python day42_loop.py
git -C git演示42 log --oneline
```

看到两行提交（`54a5bf4`、`e447bfd`）即通过。

### 小练习（1 分钟）

把 `day42_common.py` 里 `基准时间` 的 `09` 改成 `10`，重跑 `python day42_loop.py`，观察 `54a5bf4` 变成了什么；然后把 `10` 改回 `09` 再跑一次，确认指纹回到 `54a5bf4`。想一想：为什么只改了时间，指纹就全变了？

---

## 第 2 站：最小闭环 `day42_loop.py`——建仓库、两次提交、看懂 `status`（约 10 分钟）

### 这一步解决什么问题

先把最核心的一条路走通：**建仓库 → 写文件 → 看状态 → 暂存 → 提交 → 看历史 → 再改再提交**。这一条路走通，<mark class="term-hl">Git</mark> 就入门了一半。

### 新增或改动了什么

- 新增 `day42_loop.py`：用 Python 写出 `作品线.py` 的 v1 和 v2，执行 `init` / `status` / `add` / `commit` / `log`，并真的运行 `作品线.py` 看输出。
- 产出 `code/git演示42/`：一个真实的小仓库，2 次提交。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 1–2：最小闭环——建仓库 → 看状态 → 暂存 → 提交 → 看历史。

运行：cd code && python day42_loop.py
产出：code/git演示42/（一个真实的小仓库，2 次提交）
"""
import os
import subprocess
import sys

from day42_common import (git, 初始化, 写文件, 读文件, 重建仓库, 演示仓库, 标题)

# ---------- 站 1：确认 git 在，建仓库 ----------
标题("0. 先确认 git 装没装")
r = subprocess.run(["git", "--version"], capture_output=True, text=True, encoding="utf-8")
print("git 版本：", r.stdout.strip())
print("仓库位置：", 演示仓库)

重建仓库()          # 只删这一个演示目录，再建空文件夹
out = git(演示仓库, "init", "-b", "main")[1]
print(out)
初始化(演示仓库)    # 写入本地身份与换行设置（见 day42_common.py）
print("本地配置：user.name=%s ｜ user.email=%s ｜ core.autocrlf=false" % ("学员", "student@example.local"))

# ---------- 站 1：写出第一版文件，看「未跟踪」状态 ----------
V1 = '''# -*- coding: utf-8 -*-
"""作品线小工具 v1：把几条留言的体检数字打印出来。"""

留言 = [
    "快递太慢了，等了五天",
    "退款还没到账，客服也不回",
    "客服很好，问题解决了",
    "东西不错，下次还买",
    "快递包装破了，申请退款",
]

def 体检(列表):
    """返回 (留言数, 平均字数, 提及退款数)。"""
    条数 = len(列表)
    总字数 = sum(len(x) for x in 列表)
    平均字数 = round(总字数 / 条数, 2)
    退款数 = sum(1 for x in 列表 if "退款" in x)
    return 条数, 平均字数, 退款数

if __name__ == "__main__":
    条数, 平均字数, 退款数 = 体检(留言)
    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d" % (条数, 平均字数, 退款数))
'''
README1 = '''# 作品线42

第 42 课的演示仓库：用 Git 给「留言体检小工具」装上时间机器。

- 运行：python 作品线.py
'''

写文件(演示仓库, "作品线.py", V1)
写文件(演示仓库, "README.md", README1)

标题("1. 刚写完文件：git status（先看，不急着提交）")
code, out = git(演示仓库, "status", "--short")
print(out)
print("解读：?? = 未跟踪（untracked），git 还没开始管这两个文件")

标题("2. git add：把两个文件放进「暂存区」")
out = git(演示仓库, "add", "作品线.py", "README.md")[1]
print("git add 没有输出就是成功（沉默是金）")
out = git(演示仓库, "status", "--short")[1]
print(out)
print("解读：A = 已暂存的新文件（added），下一张快照会包含它们")

标题("3. git commit：拍下第一张快照（v1）")
out = git(演示仓库, "commit", "-m", "v1：作品线基础版——留言数、平均字数、提及退款数", 时间=1)[1]
print(out)

标题("4. git log --oneline：看时间机器上的快照列表")
out = git(演示仓库, "log", "--oneline")[1]
print(out)
print("解读：左边 7 位 = 这次提交的指纹（hash）前 7 位；右边 = 提交说明")

# ---------- 站 2：改出第二版，再提交一次 ----------
V2 = '''# -*- coding: utf-8 -*-
"""作品线小工具 v2：在 v1 基础上增加「好评数」和「好评率」。"""

留言 = [
    "快递太慢了，等了五天",
    "退款还没到账，客服也不回",
    "客服很好，问题解决了",
    "东西不错，下次还买",
    "快递包装破了，申请退款",
]

好评词 = ("好", "不错", "解决了")

def 体检(列表):
    """返回 (留言数, 平均字数, 提及退款数, 好评数, 好评率)。"""
    条数 = len(列表)
    总字数 = sum(len(x) for x in 列表)
    平均字数 = round(总字数 / 条数, 2)
    退款数 = sum(1 for x in 列表 if "退款" in x)
    好评数 = sum(1 for x in 列表 if any(w in x for w in 好评词))
    好评率 = round(好评数 / 条数 * 100, 1)
    return 条数, 平均字数, 退款数, 好评数, 好评率

if __name__ == "__main__":
    条数, 平均字数, 退款数, 好评数, 好评率 = 体检(留言)
    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d ｜ 好评：%d（%.1f%%）"
          % (条数, 平均字数, 退款数, 好评数, 好评率))
'''
README2 = README1 + '''
## 版本记录

- v1：留言数、平均字数、提及退款数
- v2：增加好评数与好评率
'''
写文件(演示仓库, "作品线.py", V2)
写文件(演示仓库, "README.md", README2)

标题("5. 改完文件先看状态：M = 已修改（modified）")
out = git(演示仓库, "status", "--short")[1]
print(out)

标题("6. 暂存并提交第二版（v2）")
git(演示仓库, "add", "-A")
out = git(演示仓库, "commit", "-m", "v2：增加好评数与好评率", 时间=2)[1]
print(out)

标题("7. 再看历史：两次提交，一条时间线")
out = git(演示仓库, "log", "--oneline")[1]
print(out)

标题("8. 工作区干净了吗？")
out = git(演示仓库, "status")[1]
print(out)
print("解读：nothing to commit, working tree clean = 所有改动都已进仓库")

标题("9. 跑一下当前版本，看它到底输出什么")
r = subprocess.run([sys.executable, os.path.join(演示仓库, "作品线.py")],
                   capture_output=True, text=True, encoding="utf-8")
print(r.stdout.strip())
```

### 真实运行输出

```text

===== 0. 先确认 git 装没装 =====
git 版本： git version 2.55.0.windows.3
仓库位置： C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\git演示42
Initialized empty Git repository in C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git演示42/.git/
本地配置：user.name=学员 ｜ user.email=student@example.local ｜ core.autocrlf=false

===== 1. 刚写完文件：git status（先看，不急着提交） =====
?? README.md
?? 作品线.py
解读：?? = 未跟踪（untracked），git 还没开始管这两个文件

===== 2. git add：把两个文件放进「暂存区」 =====
git add 没有输出就是成功（沉默是金）
A  README.md
A  作品线.py
解读：A = 已暂存的新文件（added），下一张快照会包含它们

===== 3. git commit：拍下第一张快照（v1） =====
[main (root-commit) 54a5bf4] v1：作品线基础版——留言数、平均字数、提及退款数
 2 files changed, 29 insertions(+)
 create mode 100644 README.md
 create mode 100644 作品线.py

===== 4. git log --oneline：看时间机器上的快照列表 =====
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数
解读：左边 7 位 = 这次提交的指纹（hash）前 7 位；右边 = 提交说明

===== 5. 改完文件先看状态：M = 已修改（modified） =====
 M README.md
 M 作品线.py

===== 6. 暂存并提交第二版（v2） =====
[main e447bfd] v2：增加好评数与好评率
 2 files changed, 15 insertions(+), 5 deletions(-)

===== 7. 再看历史：两次提交，一条时间线 =====
e447bfd v2：增加好评数与好评率
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数

===== 8. 工作区干净了吗？ =====
On branch main
nothing to commit, working tree clean
解读：nothing to commit, working tree clean = 所有改动都已进仓库

===== 9. 跑一下当前版本，看它到底输出什么 =====
留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
```

### 代码拆解

**1）`git status --short` 的两列字符怎么读**

`--short` 输出固定两列，第一列 = 暂存区（打包台）状态，第二列 = 工作区（桌面）状态：

| 输出 | 第一列 | 第二列 | 大白话 |
|---|---|---|---|
| `?? README.md` | `?` | `?` | 未跟踪：Git 还没开始管它 |
| `A  README.md` | `A` | 空格 | 新文件已放上打包台 |
| ` M 作品线.py` | 空格 | `M` | 改了但还没 `add` |
| `M  作品线.py` | `M` | 空格 | 改了并且已经 `add` |
| `D  临时笔记.md` | `D` | 空格 | 已从仓库删除（暂存了删除动作） |
| `UU 说明.txt` | `U` | `U` | 合并冲突，两边都改了（站 9 坑 08） |

**2）`git add` 不是「保存」，是「把当前内容放进下一张快照的清单」**

很多人以为 `git add` 等于保存，于是改完 `add` 了又接着改，以为改的也进去了。真相：`git add` 把**当时那一刻**的内容装进暂存区；之后再改工作区，`git status` 会同时显示 `MM`（暂存区一版、工作区又一版）。

**3）`git commit` 的回执怎么读**

```text
[main (root-commit) 54a5bf4] v1：作品线基础版——留言数、平均字数、提及退款数
 2 files changed, 29 insertions(+)
 create mode 100644 README.md
 create mode 100644 作品线.py
```

- `main`：提交落在 `main` 分支上；
- `(root-commit)`：这是仓库的第一次提交（没有父提交）；
- `54a5bf4`：提交指纹（40 位十六进制）的前 7 位；
- `2 files changed, 29 insertions(+)`：2 个文件，共新增 29 行，删除 0 行；
- `create mode 100644`：新建普通文件（`100644` 是 Git 的文件权限编码，普通文件）。

**4）`git log --oneline` 的顺序**

从**新到旧**排：`e447bfd`（v2）在上面，`54a5bf4`（v1）在下面。想看完整信息用 `git log`（不加 `--oneline`），会显示作者、日期、完整指纹。

**5）为什么 `git status` 显示 `working tree clean`**

因为工作区里每个被跟踪的文件，内容都和 `HEAD`（当前分支最新提交）一模一样，暂存区也是空的——没有「待打包」的东西。

### 数学小课堂 2：40 位指纹、160 位二进制、2.68 亿种短指纹

提交指纹（hash）是对「文件内容 + 提交说明 + 作者 + 时间 + 父提交指纹」算出来的 SHA-1 值，写成 **40 位十六进制**：

- 每一位十六进制有 16 种取值（0–9、a–f），4 个二进制位；40 位 × 4 = **160 个二进制位**；
- 全部可能值：16⁴⁰ = 2¹⁶⁰ = 1,461,501,637,330,902,918,203,684,832,716,283,019,655,932,542,976 ≈ **1.46 × 10⁴⁸ 种**（约 146 后面跟 46 个零）；
- `git log --oneline` 只显示前 **7 位**：16⁷ = 268,435,456 ≈ **2.68 亿种**；
- 8 次提交两两配对有 8×7÷2 = **28 对**，短指纹撞车概率上界 28 ÷ 268,435,456 ≈ **1.04 × 10⁻⁷**（约千万分之一）。

**为什么改一个标点指纹就全变？** 因为指纹是「整份内容一起算」的，不是逐行编号；内容差一个字节，结果就面目全非。这也是为什么站 1 要把时间、换行都写死——它们都参与了计算。

### 英语小课堂 2：提交相关的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| untracked | 未跟踪 | `??` |
| staged | 已暂存 | `A ` / `M ` 第一列有字 |
| modified | 已修改 | ` M` 第二列有字 |
| commit | 提交；一次快照 | `git commit -m "说明"` |
| snapshot | 快照 | 每次提交就是一张快照 |
| insertion | 新增行 | `29 insertions(+)` |
| deletion | 删除行 | `5 deletions(-)` |
| root-commit | 根提交（第一次提交） | 括号里那个 `root-commit` |

### 验证点（30 秒）

```bash
python day42_loop.py
```

对照三处：① `[main (root-commit) 54a5bf4]`；② `[main e447bfd]`；③ 末尾程序输出 `留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）`。

### 小练习（1 分钟）

在 `code/git演示42` 里手动把 `README.md` 加一行字，运行 `git -C git演示42 status --short` 看 ` M README.md`；再运行 `git -C git演示42 restore README.md` 复原，确认状态又变空。

---

## 第 3 站：看改动与退回 `day42_diff_restore.py`——`diff`、`restore`、`restore --staged`（约 10 分钟）

### 这一步解决什么问题

改坏代码是每天都会发生的事。这一站解决两个问题：

1. **怎么看清自己到底改了什么**（而不是靠记忆）；
2. **改坏了怎么一键退回**，以及「已经 `add` 了才发现改错」怎么撤出暂存区。

### 新增或改动了什么

- 新增 `day42_diff_restore.py`：把 `作品线.py` 的 `round(总字数 / 条数, 2)` 改成整除 `总字数 // 条数`，用 `git diff` 看差异、运行程序看后果、`git restore` 退回；再演示 README 已 `add` 后用 `git restore --staged` 撤出暂存区。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 3：diff 看改动、restore 退回、restore --staged 撤出暂存区。

运行：cd code && python day42_diff_restore.py
前提：先跑过 day42_loop.py（没跑会自动补跑）
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_diff_restore.py", 2)
程序 = os.path.join(仓库, "作品线.py")

def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()

正确行 = "    平均字数 = round(总字数 / 条数, 2)"
错误行 = "    平均字数 = 总字数 // 条数"

# ---------- 站 3：改坏了，先看 diff ----------
标题("1. 手滑把「四舍五入」改成了「整除」，先 git status")
源码 = 读文件(仓库, "作品线.py")
assert 正确行 in 源码
写文件(仓库, "作品线.py", 源码.replace(正确行, 错误行))
print(git(仓库, "status", "--short")[1])
print("解读：行首的 M = modified（已修改，还没暂存）")

标题("2. git diff：工作区 vs 暂存区（还没 add 的改动）")
print(git(仓库, "diff")[1])
print("解读：- 开头是旧行（仓库里有的），+ 开头是你刚写的新行")

标题("3. 跑一下，看看这个「小改动」的后果")
print("程序输出：", 跑程序())
print("解读：52 ÷ 5 = 10.4，整除把 .4 吃掉了 → 平均字数 10.00 是错的")

标题("4. git restore：一键退回上一次提交的样子")
print("git restore 作品线.py →", git(仓库, "restore", "作品线.py")[1] or "（无输出=成功）")
print("git status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("git diff →", git(仓库, "diff")[1] or "（空=没有差异）")
print("程序输出：", 跑程序())
print("解读：restore 只动工作区，不改历史；刚才的改动没提交，直接消失")

# ---------- 站 4：暂存了也能反悔 ----------
标题("5. 改了 README 并 git add：进了暂存区，再反悔")
说明 = 读文件(仓库, "README.md")
写文件(仓库, "README.md", 说明 + "\n- 待定：准备加导出功能\n")
git(仓库, "add", "README.md")
print("add 之后 status --short：")
print(git(仓库, "status", "--short")[1])
print("解读：M 在第一列（M␣）= 改动已进暂存区")

标题("6. git restore --staged：只把文件撤出暂存区，改动还在")
print(git(仓库, "restore", "--staged", "README.md")[1] or "（无输出=成功）")
print(git(仓库, "status", "--short")[1])
print("解读：M 挪到第二列（␣M）= 改动还在工作区，只是没暂存")

标题("7. 再 git restore 丢掉工作区改动，彻底回到干净状态")
git(仓库, "restore", "README.md")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
```

### 真实运行输出

```text

===== 1. 手滑把「四舍五入」改成了「整除」，先 git status =====
 M 作品线.py
解读：行首的 M = modified（已修改，还没暂存）

===== 2. git diff：工作区 vs 暂存区（还没 add 的改动） =====
diff --git a/作品线.py b/作品线.py
index fb33e58..adbe498 100644
--- a/作品线.py
+++ b/作品线.py
@@ -16,7 +16,7 @@ def 体检(列表):
     """返回 (留言数, 平均字数, 提及退款数, 好评数, 好评率)。"""
     条数 = len(列表)
     总字数 = sum(len(x) for x in 列表)
-    平均字数 = round(总字数 / 条数, 2)
+    平均字数 = 总字数 // 条数
     退款数 = sum(1 for x in 列表 if "退款" in x)
     好评数 = sum(1 for x in 列表 if any(w in x for w in 好评词))
     好评率 = round(好评数 / 条数 * 100, 1)
解读：- 开头是旧行（仓库里有的），+ 开头是你刚写的新行

===== 3. 跑一下，看看这个「小改动」的后果 =====
程序输出： 留言数：5 ｜ 平均字数：10.00 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：52 ÷ 5 = 10.4，整除把 .4 吃掉了 → 平均字数 10.00 是错的

===== 4. git restore：一键退回上一次提交的样子 =====
git restore 作品线.py → （无输出=成功）
git status --short → （空=干净）
git diff → （空=没有差异）
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：restore 只动工作区，不改历史；刚才的改动没提交，直接消失

===== 5. 改了 README 并 git add：进了暂存区，再反悔 =====
add 之后 status --short：
M  README.md
解读：M 在第一列（M␣）= 改动已进暂存区

===== 6. git restore --staged：只把文件撤出暂存区，改动还在 =====
（无输出=成功）
 M README.md
解读：M 挪到第二列（␣M）= 改动还在工作区，只是没暂存

===== 7. 再 git restore 丢掉工作区改动，彻底回到干净状态 =====
status --short → （空=干净）
```

### 代码拆解

**1）`git diff` 到底在比谁和谁**

`git diff` 默认比的是「**工作区 vs 暂存区**」。所以：

- 改动还没 `add`：`git diff` 能看到；
- 改动已经 `add`：工作区和暂存区一样了，`git diff` 输出**空**（站 9 坑 06）；
- 想看「暂存区 vs 上一次提交」：用 `git diff --staged`（等价 `--cached`）；
- 想看「两个提交之间」：用 `git diff v1.0 v2.0`（站 5 用）。

**2）diff 的读法**

```text
diff --git a/作品线.py b/作品线.py
index fb33e58..adbe498 100644
--- a/作品线.py
+++ b/作品线.py
@@ -16,7 +16,7 @@ def 体检(列表):
-    平均字数 = round(总字数 / 条数, 2)
+    平均字数 = 总字数 // 条数
```

- `a/` 是旧版本，`b/` 是新版本；`index fb33e58..adbe498` 是改动前后两个文件内容的短指纹；
- `@@ -16,7 +16,7 @@`：旧文件从第 16 行开始连续 7 行，新文件从第 16 行开始连续 7 行；
- `-` 开头 = 旧行（被删），`+` 开头 = 新行（被加），空格开头 = 没变的上下文行。

**3）`git restore` 的两个档位**

| 命令 | 动哪里 | 用在哪 |
|---|---|---|
| `git restore 文件` | 只动工作区：把暂存区里的内容抄回工作区 | 改坏了、还没 `add` |
| `git restore --staged 文件` | 只动暂存区：把暂存区恢复成 `HEAD` 的样子，工作区不动 | 已经 `add`，想撤出打包台 |
| `git restore --staged --worktree 文件` | 两处一起恢复成 `HEAD` | 想彻底回到上次提交（站 5 用到） |

注意：`git restore 文件` 丢掉的**未暂存改动找不回来**（它从来没进过仓库），所以执行前先 `git diff` 看一眼。

### 数学小课堂 3：52 ÷ 5 = 10.4，为什么整除变成 10.00

5 条留言的字数：10、12、10、9、11，合计 52。

- 正确：52 ÷ 5 = 10.4 → `round(10.4, 2)` = 10.40；
- 错误：`52 // 5` = 10（`//` 是整除，直接砍掉小数部分，不四舍五入）→ 输出 10.00；
- diff 里 `1 insertion(+), 1 deletion(-)`：删 1 行、加 1 行，净行数不变，但内容已经错了。

这也是「静默错」的一种：程序不报错、退出码 0，数字却错了——所以必须真的运行程序、看输出。

### 英语小课堂 3：改动与退回的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| diff | difference 差异 | `git diff` |
| hunk | 差异块（一段连续改动） | `@@ ... @@` 开头的那一段 |
| index | 索引，也就是暂存区 | `git diff --staged` 里的 `index` 行 |
| restore | 恢复、还原 | 把文件恢复到某个状态 |
| staged / unstaged | 已暂存 / 未暂存 | `--staged` 只动暂存区 |
| worktree | 工作树（工作区） | `--worktree` |
| round | 四舍五入 | `round(x, 2)` |
| floor | 向下取整 | `//` 整除相当于 floor |

### 验证点（30 秒）

跑完 `python day42_diff_restore.py`，确认三处：① 改坏后输出 `平均字数：10.00`；② `git restore` 后 `git diff` 为空、输出回到 `10.40`；③ `git restore --staged` 后状态从 `M  README.md` 变回 ` M README.md`。

### 小练习（1 分钟）

在 `code/git演示42/作品线.py` 里把 `if "退款" in x` 改成 `if "退款" == x`，运行 `python 作品线.py` 看「提及退款」是不是变成 0；用 `git diff` 确认只改了一处；再用 `git restore 作品线.py` 退回。

---

## 第 4 站：已提交的坏版本怎么救 `day42_revert_reflog.py`——revert、reset、reflog（约 10 分钟）

![第42课｜Git 入门：给作品线装上「时间机器」（3/6）](/images/lessons/py-tech-stack/42-git-03.webp)

### 这一步解决什么问题

第 3 站的 `restore` 只能救「还没提交」的改动。如果坏版本已经 `commit` 了，甚至已经发给同事了，怎么办？这一站给三条路：

1. `git revert HEAD`：**新增一条反向提交**抵消坏提交，历史不改写（安全，推荐）；
2. `git reset --hard HEAD~1`：**把分支指针往回挪一格**，坏提交从历史里消失（改写历史，危险）；
3. `git reflog`：**黑匣子**，记录 HEAD 的每一次移动，`reset` 丢掉的提交还能按位置捞回来。

### 新增或改动了什么

- 新增 `day42_revert_reflog.py`：把整除错误真的提交成 v3 → `revert` 抵消 → `reset --hard HEAD~1` 体验「丢提交」→ `git reflog` 找到 `HEAD@{1}` → `reset --hard HEAD@{1}` 捞回。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 4：已经提交的坏版本——revert 反向提交、reset 挪指针、reflog 捞回来。

运行：cd code && python day42_revert_reflog.py
前提：先跑过 day42_loop.py 与 day42_diff_restore.py（没跑会自动补跑）
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_revert_reflog.py", 2)

程序 = os.path.join(仓库, "作品线.py")

def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()

正确行 = "    平均字数 = round(总字数 / 条数, 2)"
错误行 = "    平均字数 = 总字数 // 条数"

# ---------- 站 4：已经提交的坏版本，用 revert 反向抵消 ----------
标题("8. 把错误版本真提交了（v3），看历史变成 3 条")
源码 = 读文件(仓库, "作品线.py")
写文件(仓库, "作品线.py", 源码.replace(正确行, 错误行))
git(仓库, "add", "作品线.py")
print(git(仓库, "commit", "-m", "v3：把平均字数改成整除（错误示范）", 时间=3)[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())

标题("9. git revert --no-edit HEAD：不改历史，新增一条「反向提交」")
print(git(仓库, "revert", "--no-edit", "HEAD", 时间=4)[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：v3 还在历史里，但顶上多了一条 Revert，内容被抵消回 v2")

# ---------- 站 4：reset --hard 挪指针，reflog 捞回来 ----------
标题("10. git reset --hard HEAD~1：把分支指针往回挪一格（危险动作）")
print(git(仓库, "reset", "--hard", "HEAD~1")[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：Revert 那条提交从 main 的历史里消失了，内容退回坏的 v3")

标题("11. git reflog：时间机器的「黑匣子」，reset 丢的提交还能捞")
print(git(仓库, "reflog", "-n", "6")[1])

标题("12. 用 reflog 里的位置把 Revert 提交捞回来")
print(git(仓库, "reset", "--hard", "HEAD@{1}")[1])
print(git(仓库, "log", "--oneline")[1])
print("程序输出：", 跑程序())
print("解读：HEAD@{1} = 上一步的位置；reflog 默认保留 90 天，是最后的救命绳")
```

### 真实运行输出

```text

===== 8. 把错误版本真提交了（v3），看历史变成 3 条 =====
[main bd5dfba] v3：把平均字数改成整除（错误示范）
 1 file changed, 1 insertion(+), 1 deletion(-)
bd5dfba v3：把平均字数改成整除（错误示范）
e447bfd v2：增加好评数与好评率
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数
程序输出： 留言数：5 ｜ 平均字数：10.00 ｜ 提及退款：2 ｜ 好评：2（40.0%）

===== 9. git revert --no-edit HEAD：不改历史，新增一条「反向提交」 =====
[main c7ef025] Revert "v3：把平均字数改成整除（错误示范）"
 Date: Tue Dec 22 09:04:00 2026 +0800
 1 file changed, 1 insertion(+), 1 deletion(-)
c7ef025 Revert "v3：把平均字数改成整除（错误示范）"
bd5dfba v3：把平均字数改成整除（错误示范）
e447bfd v2：增加好评数与好评率
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：v3 还在历史里，但顶上多了一条 Revert，内容被抵消回 v2

===== 10. git reset --hard HEAD~1：把分支指针往回挪一格（危险动作） =====
HEAD is now at bd5dfba v3：把平均字数改成整除（错误示范）
bd5dfba v3：把平均字数改成整除（错误示范）
e447bfd v2：增加好评数与好评率
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数
程序输出： 留言数：5 ｜ 平均字数：10.00 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：Revert 那条提交从 main 的历史里消失了，内容退回坏的 v3

===== 11. git reflog：时间机器的「黑匣子」，reset 丢的提交还能捞 =====
bd5dfba HEAD@{0}: reset: moving to HEAD~1
c7ef025 HEAD@{1}: revert: Revert "v3：把平均字数改成整除（错误示范）"
bd5dfba HEAD@{2}: commit: v3：把平均字数改成整除（错误示范）
e447bfd HEAD@{3}: commit: v2：增加好评数与好评率
54a5bf4 HEAD@{4}: commit (initial): v1：作品线基础版——留言数、平均字数、提及退款数

===== 12. 用 reflog 里的位置把 Revert 提交捞回来 =====
HEAD is now at c7ef025 Revert "v3：把平均字数改成整除（错误示范）"
c7ef025 Revert "v3：把平均字数改成整除（错误示范）"
bd5dfba v3：把平均字数改成整除（错误示范）
e447bfd v2：增加好评数与好评率
54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：HEAD@{1} = 上一步的位置；reflog 默认保留 90 天，是最后的救命绳
```

### 代码拆解

**1）`revert` 和 `reset` 的区别（本课最重要的一张表）**

| | `git revert HEAD` | `git reset --hard HEAD~1` |
|---|---|---|
| 做什么 | 新增一条提交，内容是「把 HEAD 那次改动反过来做」 | 把当前分支指针从 HEAD 挪到 HEAD~1 |
| 旧提交还在历史里吗 | 在 | 不在（从分支历史里消失） |
| 改不改写历史 | 不改写 | 改写 |
| 适合已推送给别人的提交吗 | 适合 | 不适合（别人那边会乱） |
| 未提交的改动会怎样 | 保留（只要不冲突） | **直接丢掉，不警告** |
| 怎么后悔 | 再 revert 一次那条 revert | `git reflog` 找到旧位置再 `reset --hard` |

**2）`HEAD~1` 与 `HEAD@{1}` 不是一回事**

- `HEAD~1`：顺着提交的**父链**往上数 1 个——「上一次提交」；
- `HEAD@{1}`：翻 `reflog` 记录，**HEAD 上一次待的位置**——「上一步操作之前在哪」。

在站 4 第 11 步里，`HEAD@{0}` 是 `reset` 之后的 `bd5dfba`，`HEAD@{1}` 才是被挪走的 `c7ef025`。`git reflog` 默认保留 90 天，是最后的救命绳；但**未提交的改动**（没进过任何提交）reflog 也救不了。

**3）什么是 detached HEAD（分离头指针）**

`git checkout <指纹>` 或 `git switch --detach <指纹>` 会让 HEAD 直接指向某个提交而不是分支。这时你可以看代码、跑测试，但如果在这里提交，新提交不属于任何分支，切回 `main` 后就「看不见」了。真要保留，先 `git switch -c 新分支名` 给它安个家。本课没有演示，因为日常 99% 的情况用 `git switch 分支名` 就够了。

### 数学小课堂 4：提交历史是一张「有向无环图」

每个提交记录自己的父提交指纹，所以历史不是一条直线，而是一张**有向无环图**（DAG，Directed Acyclic Graph）：

- 第一次提交（root）父提交为空；
- 普通提交 1 个父提交；
- 合并提交 2 个父提交（站 5 的 `2bcb080` 就有两个）；
- 因为只能指向「更早的提交」，永远不会绕回自己，所以无环。

站 4 里每次 `revert` / `reset` 的改动量都是 `1 file changed, 1 insertion(+), 1 deletion(-)`：只动了 `作品线.py` 里那一行。

### 英语小课堂 4：撤销相关的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| revert | 反向、恢复原状 | 新增一条「反过来」的提交 |
| reset | 重置 | 挪指针 |
| reflog | reference log，引用日志 | 黑匣子，`HEAD@{n}` |
| HEAD | 当前所在位置 | 指向当前分支最新提交 |
| parent | 父提交 | `HEAD~1` 就是父提交 |
| orphan | 孤儿（没有分支指向的提交） | detached HEAD 上的提交 |
| detach | 分离 | `--detach` |
| expire | 过期 | reflog 默认 90 天过期 |

### 验证点（30 秒）

跑完 `python day42_revert_reflog.py`，确认：① 出现 `[main c7ef025] Revert "v3：把平均字数改成整除（错误示范）"`；② `git reflog -n 6` 里 `HEAD@{1}` 是 `c7ef025`；③ 最后程序输出回到 `10.40`。

### 小练习（1 分钟）

在 `code/git演示42` 里再执行一次 `git reset --hard HEAD~1`，然后 `git reflog -n 3` 找到 `HEAD@{1}`，用 `git reset --hard HEAD@{1}` 恢复，最后 `git log --oneline` 确认 `c7ef025` 又回到顶上。

---

## 第 5 站：翻旧版本与开分支 `day42_history_branch.py`——show、tag、checkout、switch、merge（约 14 分钟）

![第42课｜Git 入门：给作品线装上「时间机器」（4/6）](/images/lessons/py-tech-stack/42-git-04.webp)

### 这一步解决什么问题

时间机器不能只会「退回」，还要会「翻账」和「开岔路」：

1. **翻旧账**：某次提交到底改了什么（`git show`）；给重要版本贴个名字（`git tag`）；两个版本之间差在哪（`git diff v1.0 v2.0`）；把旧版本里的单个文件取回来（`git checkout v1.0 -- 作品线.py`）；
2. **开岔路**：想加一个新功能又怕改坏主线，就开一条分支（`git switch -c`），在分支上提交，满意了再合回 `main`（`git merge`）。

### 新增或改动了什么

- 新增 `day42_history_branch.py`：给 `54a5bf4` 和 `e447bfd` 贴标签 `v1.0`、`v2.0`；用 `git show` 看旧提交与旧文件；用 `git checkout v1.0 -- 作品线.py` 取回 24 行旧版（输出少了「好评」），再 `git restore --staged --worktree` 退回；开分支 `feature/导出` 加一个 `导出文本()` 函数并提交，切回 `main` 确认没有该函数，再 `git merge --no-ff` 合并、删除分支。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 5–6：翻旧账（show / tag / checkout 旧文件）与开分支（switch / merge）。

运行：cd code && python day42_history_branch.py
前提：先跑过 day42_loop.py 与 day42_diff_restore.py
"""
import os
import subprocess
import sys

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_history_branch.py", 4)
程序 = os.path.join(仓库, "作品线.py")

def 跑程序():
    r = subprocess.run([sys.executable, 程序], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()

# ---------- 站 5：翻旧账 ----------
标题("1. 现在的历史长什么样（--graph 画线，--decorate 标分支/标签）")
print(git(仓库, "log", "--oneline", "--graph", "--decorate", "--all")[1])

标题("2. 给两个旧版本贴名字（tag）：v1.0 / v2.0")
v1 = git(仓库, "rev-parse", "--short", "HEAD~3")[1]
v2 = git(仓库, "rev-parse", "--short", "HEAD~2")[1]
print("HEAD~3 =", v1, "｜ HEAD~2 =", v2)
print(git(仓库, "tag", "v1.0", "HEAD~3")[1] or "git tag v1.0 HEAD~3 → 成功")
print(git(仓库, "tag", "v2.0", "HEAD~2")[1] or "git tag v2.0 HEAD~2 → 成功")
print("标签列表：", git(仓库, "tag")[1].replace("\n", " ｜ "))

标题("3. git show v1.0 --stat：一次提交到底改了什么")
print(git(仓库, "show", "--stat", "v1.0")[1])

标题("4. git show v1.0:作品线.py：把历史里的旧文件整份打出来")
旧版 = git(仓库, "show", "v1.0:作品线.py")[1]
print("\n".join(旧版.split("\n")[:8]))
print("……（共 %d 行）" % len(旧版.split("\n")))

标题("5. git diff v1.0 v2.0 -- 作品线.py：两个版本之间差在哪")
print(git(仓库, "diff", "v1.0", "v2.0", "--", "作品线.py")[1])

标题("6. 用 git checkout v1.0 -- 作品线.py 把旧版文件取回工作区")
print(git(仓库, "checkout", "v1.0", "--", "作品线.py")[1] or "（无输出=成功）")
print("status --short：")
print(git(仓库, "status", "--short")[1])
print("程序输出：", 跑程序())
print("解读：工作区变成了 v1 的样子（没有好评率）；它同时被放进暂存区")

标题("7. 不想要这个旧版了：restore --staged --worktree 一起退回 HEAD")
git(仓库, "restore", "--staged", "--worktree", "作品线.py")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("程序输出：", 跑程序())

# ---------- 站 6：分支 ----------
标题("8. git switch -c feature/导出：开一条平行时间线")
print(git(仓库, "switch", "-c", "feature/导出")[1])

标题("9. 在分支上加一个「导出文本」函数并提交")
源码 = 读文件(仓库, "作品线.py")
分支版 = 源码.replace(
    '\n\nif __name__ == "__main__":',
    '\n\ndef 导出文本(列表):\n    """把留言拼成一行，用「；」隔开，方便贴进报告。"""\n    return "；".join(x.strip() for x in 列表)\n\n\nif __name__ == "__main__":'
).replace(
    '          % (条数, 平均字数, 退款数, 好评数, 好评率))',
    '          % (条数, 平均字数, 退款数, 好评数, 好评率))\n    print("导出：" + 导出文本(留言))'
)
assert 分支版 != 源码 and "导出文本" in 分支版
写文件(仓库, "作品线.py", 分支版)
git(仓库, "add", "作品线.py")
print(git(仓库, "commit", "-m", "feature：增加导出文本函数", 时间=5)[1])
print("程序输出：", 跑程序())

标题("10. 两条分支现在分叉了：main 上没有这次提交")
print(git(仓库, "log", "--oneline", "--graph", "--decorate", "--all")[1])

标题("11. 切回 main：分支上的改动不会跟过来")
print(git(仓库, "switch", "main")[1])
print("程序输出：", 跑程序())
print("解读：main 还是老样子，没有「导出：」那一行")

标题("12. git merge --no-ff：把分支合回 main，并留下合并记录")
print(git(仓库, "merge", "--no-ff", "feature/导出", "-m", "合并 feature/导出：增加导出文本函数", 时间=6)[1])
print(git(仓库, "log", "--oneline", "--graph", "--decorate")[1])
print("程序输出：", 跑程序())

标题("13. 分支已合并，可以删掉牌子；标签还留在历史里")
print(git(仓库, "branch", "-d", "feature/导出")[1])
print("剩余分支：", git(仓库, "branch")[1].strip())
print("标签：", git(仓库, "tag")[1].replace("\n", " ｜ "))
```

### 真实运行输出

```text

===== 1. 现在的历史长什么样（--graph 画线，--decorate 标分支/标签） =====
* c7ef025 (HEAD -> main) Revert "v3：把平均字数改成整除（错误示范）"
* bd5dfba v3：把平均字数改成整除（错误示范）
* e447bfd v2：增加好评数与好评率
* 54a5bf4 v1：作品线基础版——留言数、平均字数、提及退款数

===== 2. 给两个旧版本贴名字（tag）：v1.0 / v2.0 =====
HEAD~3 = 54a5bf4 ｜ HEAD~2 = e447bfd
git tag v1.0 HEAD~3 → 成功
git tag v2.0 HEAD~2 → 成功
标签列表： v1.0 ｜ v2.0

===== 3. git show v1.0 --stat：一次提交到底改了什么 =====
commit 54a5bf4eccde96818e92da1dc2bf79027e84af0f
Author: 学员 <student@example.local>
Date:   Tue Dec 22 09:01:00 2026 +0800

    v1：作品线基础版——留言数、平均字数、提及退款数

 README.md |  5 +++++
 作品线.py | 24 ++++++++++++++++++++++++
 2 files changed, 29 insertions(+)

===== 4. git show v1.0:作品线.py：把历史里的旧文件整份打出来 =====
# -*- coding: utf-8 -*-
"""作品线小工具 v1：把几条留言的体检数字打印出来。"""

留言 = [
    "快递太慢了，等了五天",
    "退款还没到账，客服也不回",
    "客服很好，问题解决了",
    "东西不错，下次还买",
……（共 24 行）

===== 5. git diff v1.0 v2.0 -- 作品线.py：两个版本之间差在哪 =====
diff --git a/作品线.py b/作品线.py
index b9a5a0b..fb33e58 100644
--- a/作品线.py
+++ b/作品线.py
@@ -1,5 +1,5 @@
 # -*- coding: utf-8 -*-
-"""作品线小工具 v1：把几条留言的体检数字打印出来。"""
+"""作品线小工具 v2：在 v1 基础上增加「好评数」和「好评率」。"""
 
 留言 = [
     "快递太慢了，等了五天",
@@ -9,16 +9,21 @@
     "快递包装破了，申请退款",
 ]
 
+好评词 = ("好", "不错", "解决了")
+
 
 def 体检(列表):
-    """返回 (留言数, 平均字数, 提及退款数)。"""
+    """返回 (留言数, 平均字数, 提及退款数, 好评数, 好评率)。"""
     条数 = len(列表)
     总字数 = sum(len(x) for x in 列表)
     平均字数 = round(总字数 / 条数, 2)
     退款数 = sum(1 for x in 列表 if "退款" in x)
-    return 条数, 平均字数, 退款数
+    好评数 = sum(1 for x in 列表 if any(w in x for w in 好评词))
+    好评率 = round(好评数 / 条数 * 100, 1)
+    return 条数, 平均字数, 退款数, 好评数, 好评率
 
 
 if __name__ == "__main__":
-    条数, 平均字数, 退款数 = 体检(留言)
-    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d" % (条数, 平均字数, 退款数))
+    条数, 平均字数, 退款数, 好评数, 好评率 = 体检(留言)
+    print("留言数：%d ｜ 平均字数：%.2f ｜ 提及退款：%d ｜ 好评：%d（%.1f%%）"
+          % (条数, 平均字数, 退款数, 好评数, 好评率))

===== 6. 用 git checkout v1.0 -- 作品线.py 把旧版文件取回工作区 =====
（无输出=成功）
status --short：
M  作品线.py
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2
解读：工作区变成了 v1 的样子（没有好评率）；它同时被放进暂存区

===== 7. 不想要这个旧版了：restore --staged --worktree 一起退回 HEAD =====
status --short → （空=干净）
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）

===== 8. git switch -c feature/导出：开一条平行时间线 =====
Switched to a new branch 'feature/导出'

===== 9. 在分支上加一个「导出文本」函数并提交 =====
[feature/导出 6be9197] feature：增加导出文本函数
 1 file changed, 6 insertions(+)
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
导出：快递太慢了，等了五天；退款还没到账，客服也不回；客服很好，问题解决了；东西不错，下次还买；快递包装破了，申请退款

===== 10. 两条分支现在分叉了：main 上没有这次提交 =====
* 6be9197 (HEAD -> feature/导出) feature：增加导出文本函数
* c7ef025 (main) Revert "v3：把平均字数改成整除（错误示范）"
* bd5dfba v3：把平均字数改成整除（错误示范）
* e447bfd (tag: v2.0) v2：增加好评数与好评率
* 54a5bf4 (tag: v1.0) v1：作品线基础版——留言数、平均字数、提及退款数

===== 11. 切回 main：分支上的改动不会跟过来 =====
Switched to branch 'main'
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
解读：main 还是老样子，没有「导出：」那一行

===== 12. git merge --no-ff：把分支合回 main，并留下合并记录 =====
Merge made by the 'ort' strategy.
 作品线.py | 6 ++++++
 1 file changed, 6 insertions(+)
*   2bcb080 (HEAD -> main) 合并 feature/导出：增加导出文本函数
|\  
| * 6be9197 (feature/导出) feature：增加导出文本函数
|/  
* c7ef025 Revert "v3：把平均字数改成整除（错误示范）"
* bd5dfba v3：把平均字数改成整除（错误示范）
* e447bfd (tag: v2.0) v2：增加好评数与好评率
* 54a5bf4 (tag: v1.0) v1：作品线基础版——留言数、平均字数、提及退款数
程序输出： 留言数：5 ｜ 平均字数：10.40 ｜ 提及退款：2 ｜ 好评：2（40.0%）
导出：快递太慢了，等了五天；退款还没到账，客服也不回；客服很好，问题解决了；东西不错，下次还买；快递包装破了，申请退款

===== 13. 分支已合并，可以删掉牌子；标签还留在历史里 =====
Deleted branch feature/导出 (was 6be9197).
剩余分支： * main
标签： v1.0 ｜ v2.0
```

### 代码拆解

**1）`git show` 的三种用法**

| 命令 | 看什么 |
|---|---|
| `git show v1.0 --stat` | 这次提交的元信息（完整指纹、作者、日期、说明）+ 改了哪些文件、各改多少行 |
| `git show v1.0:作品线.py` | 旧版本里的**整份文件内容**（`提交:路径`，中间是冒号，不是空格） |
| `git show HEAD` | 最新一次提交的完整 diff |

**2）`git tag` 是给提交贴的「便利贴」**

标签指向某个提交，不会像分支那样自己移动。本课用的是轻量标签（`git tag v1.0 HEAD~3`）；正式发版可以用附注标签：`git tag -a v1.0 -m "第一个可用版本"`。以后写 `git diff v1.0 v2.0`、`git checkout v1.0 -- 文件` 比写一长串指纹好记。

**3）`git checkout v1.0 -- 作品线.py` 不是切分支**

带了 `-- 文件` 时，`checkout` 只做一件事：**用那个版本的该文件覆盖工作区和暂存区**。所以执行完 `git status --short` 显示 `M  作品线.py`（改动已进暂存区），程序输出变成 v1 的（没有「好评」）。不想要这个旧版了，用 `git restore --staged --worktree 作品线.py` 两处一起退回 `HEAD`。

**4）分支的本质：一个会自己往前走的指针**

- `.git/refs/heads/main` 文件里存的就是 40 位提交指纹；`git branch` 列出来的就是这些「指针」；
- `git switch -c feature/导出` = 新建一个指针 `feature/导出`，并让 HEAD 指向它；
- 在分支上 `commit`，只有 `feature/导出` 这个指针往前挪，`main` 纹丝不动；
- `git switch main` 后，`作品线.py` 回到 `main` 指向的版本（没有 `导出文本`）；
- `git merge --no-ff feature/导出`：生成一个**合并提交**，它有两个父提交（`main` 原来的 `c7ef025` 和分支的 `6be9197`），把两条线收在一起；
- `git branch -d feature/导出`：分支已合并，删掉牌子不会丢任何提交（输出 `Deleted branch feature/导出 (was 6be9197).`）。

**5）`--no-ff` 是什么**

`ff` = fast-forward（快进）：如果 `main` 在分叉后没动过，Git 默认直接把 `main` 指针挪到分支的最新提交，不产生合并提交。`--no-ff` 强制生成一个合并提交，留下「这里合并过一条功能分支」的记录，方便以后追溯。看 `git log --graph` 里的 `|\` 和 `|/` 就是这次合并的形状。

### 数学小课堂 5：24 → 29 → 35 行，合并提交有几个父提交

- v1 的 `作品线.py`：24 行；v2：29 行（新增 10 行、改写 5 行，净增 5 行：`好评词`、`好评数`、`好评率` 以及返回值与打印的改动）；合并后：35 行（新增 6 行：`导出文本()` 函数与一行「导出：」打印）；
- 24 → 29 → 35：增加 5 + 6 = 11 行，增幅 11 ÷ 24 = 45.8%；
- 合并提交 `2bcb080` 的父提交有 2 个：`git rev-list --parents -n 1 2bcb080` 输出 3 段（自己 + 父 1 + 父 2）；普通提交只有 2 段。

### 英语小课堂 5：标签与分支的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| tag | 标签 | 贴在提交上的名字，不移动 |
| checkout | 检出（取出某个版本） | 带 `-- 文件` 是取文件，不带是切分支（老写法） |
| switch | 切换分支 | Git 2.23 后的新命令，语义更清楚 |
| branch | 分支 | 指向提交的可移动指针 |
| merge | 合并 | 把两条线收在一起 |
| fast-forward | 快进合并 | 不产生合并提交 |
| --no-ff | 禁止快进 | 强制留下合并提交 |
| strategy: ort | 合并策略名 | 输出里的 `'ort' strategy`，Git 默认策略 |

### 验证点（30 秒）

跑完 `python day42_history_branch.py`，确认：① `标签列表： v1.0 ｜ v2.0`；② 第 9 步出现 `[feature/导出 6be9197]`；③ 第 12 步出现 `Merge made by the 'ort' strategy.` 和 `2bcb080`；④ 末尾 `Deleted branch feature/导出 (was 6be9197).`。

### 小练习（1 分钟）

在 `code/git演示42` 里执行 `git switch -c test/试一下`，再 `git switch main`，然后 `git branch -d test/试一下`（没有新提交，可以直接删）。再用 `git show v2.0 --stat` 看 v2.0 改了哪两个文件、各多少行。

---

## 第 6 站：`.gitignore` `day42_ignore.py`——哪些文件不该进版本库（约 8 分钟）

### 这一步解决什么问题

程序跑起来会生成一堆**不需要进版本库**的东西：`__pycache__/`（Python 字节码缓存）、`.venv/`（虚拟环境，几百 MB，随时能重建）、`*.log`（运行日志）、`临时笔记.md`。如果不忽略：

- 每次 `git status` 一屏垃圾，真正改的文件被淹没；
- 仓库体积暴涨（第 36 课 `.venv` 搬家的教训）；
- 密钥（`.env`）被误提交，删了也还留在历史里。

这一站用 `.gitignore` 把规则写清楚，并解决一个经典坑：**已经提交过的文件，再写进 `.gitignore` 也管不住**。

### 新增或改动了什么

- 新增 `day42_ignore.py`：造 4 个不该进库的文件 → 写 `.gitignore` → 用 `git check-ignore -v` 验证命中的规则 → `git add .` 只暂存 2 个文件 → 提交 → 演示「已跟踪文件写进 `.gitignore` 无效」→ 用 `git rm --cached` 移出版本库但保留本地文件。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 7：.gitignore——让缓存、虚拟环境、运行日志不进版本库。

运行：cd code && python day42_ignore.py
前提：先跑过 day42_history_branch.py
"""
import os

from day42_common import (git, 写文件, 读文件, 确保到, 演示仓库, 标题)

仓库 = 确保到("day42_ignore.py", 6)

# ---------- 1. 先造几个「不该进仓库」的文件 ----------
标题("1. 造 4 个不该进版本库的文件：日志 / 缓存 / 虚拟环境 / 临时笔记")
写文件(仓库, "运行日志.txt", "2026-12-22 09:00:01 程序启动\n2026-12-22 09:00:02 读取留言 5 条\n")
写文件(仓库, "__pycache__/作品线.cpython-313.pyc", "（模拟 Python 编译缓存，二进制内容）\n")
写文件(仓库, ".venv/假依赖.py", "# 模拟虚拟环境里装的一堆第三方包\n")
写文件(仓库, "临时笔记.md", "# 临时笔记\n\n- 记得给平均字数加四舍五入\n")
print("status --short（全都没被跟踪）：")
print(git(仓库, "status", "--short")[1])

# ---------- 2. 写 .gitignore ----------
标题("2. 写 .gitignore：一行一条规则，# 开头是注释")
忽略规则 = '''# Python 运行时产生的缓存
__pycache__/
*.pyc

# 虚拟环境（体积大、随时能重建）
.venv/

# 本机运行日志
*.log
运行日志.txt
'''
写文件(仓库, ".gitignore", 忽略规则)
print(忽略规则.rstrip())

标题("3. 再看 status：4 个文件里 3 个被规则挡住了")
print(git(仓库, "status", "--short")[1])
print("解读：只剩 .gitignore 和 临时笔记.md；日志 / 缓存 / .venv 不再出现")

标题("4. git check-ignore -v：查某个文件被哪条规则命中（-v 显示文件与行号）")
print(git(仓库, "check-ignore", "-v", "运行日志.txt", "__pycache__/作品线.cpython-313.pyc",
          ".venv/假依赖.py")[1])

标题("5. git status --ignored --short：被忽略的文件也能列出来（!! 开头）")
print(git(仓库, "status", "--ignored", "--short")[1])

标题("6. git add . 之后：被忽略的文件不会进暂存区")
git(仓库, "add", ".")
print(git(仓库, "status", "--short")[1])
print(git(仓库, "commit", "-m", "chore：加入 .gitignore，忽略缓存、虚拟环境与运行日志", 时间=7)[1])

标题("7. git ls-files：仓库真正在管的文件清单（没有日志、没有 .venv）")
print(git(仓库, "ls-files")[1])

# ---------- 3. 已经跟踪的文件，.gitignore 管不住 ----------
标题("8. 坑：临时笔记.md 已经提交过，再写进 .gitignore 也管不住它")
写文件(仓库, ".gitignore", 忽略规则 + "临时笔记.md\n")
print(git(仓库, "status", "--short")[1])
print("解读：.gitignore 只对「未跟踪」文件生效；已跟踪的文件改了规则也不会自动消失")

标题("9. 正确做法：git rm --cached 把它移出版本库（本地文件保留）")
print(git(仓库, "rm", "--cached", "临时笔记.md")[1])
print("status --short：")
print(git(仓库, "status", "--short")[1])
print("本地文件还在吗？", os.path.exists(os.path.join(仓库, "临时笔记.md")))
git(仓库, "add", ".gitignore")
print(git(仓库, "commit", "-m", "chore：把临时笔记移出版本库（本地文件保留）", 时间=8)[1])

标题("10. 收尾检查：状态干净、清单里没有临时笔记")
print("status --short →", git(仓库, "status", "--short")[1] or "（空=干净）")
print("git ls-files：")
print(git(仓库, "ls-files")[1])
```

### 真实运行输出

```text

===== 1. 造 4 个不该进版本库的文件：日志 / 缓存 / 虚拟环境 / 临时笔记 =====
status --short（全都没被跟踪）：
?? .venv/
?? __pycache__/
?? 临时笔记.md
?? 运行日志.txt

===== 2. 写 .gitignore：一行一条规则，# 开头是注释 =====
# Python 运行时产生的缓存
__pycache__/
*.pyc

# 虚拟环境（体积大、随时能重建）
.venv/

# 本机运行日志
*.log
运行日志.txt

===== 3. 再看 status：4 个文件里 3 个被规则挡住了 =====
?? .gitignore
?? 临时笔记.md
解读：只剩 .gitignore 和 临时笔记.md；日志 / 缓存 / .venv 不再出现

===== 4. git check-ignore -v：查某个文件被哪条规则命中（-v 显示文件与行号） =====
.gitignore:10:运行日志.txt	运行日志.txt
.gitignore:2:__pycache__/	__pycache__/作品线.cpython-313.pyc
.gitignore:6:.venv/	.venv/假依赖.py

===== 5. git status --ignored --short：被忽略的文件也能列出来（!! 开头） =====
?? .gitignore
?? 临时笔记.md
!! .venv/
!! __pycache__/
!! 运行日志.txt

===== 6. git add . 之后：被忽略的文件不会进暂存区 =====
A  .gitignore
A  临时笔记.md
[main 7ed58e8] chore：加入 .gitignore，忽略缓存、虚拟环境与运行日志
 2 files changed, 13 insertions(+)
 create mode 100644 .gitignore
 create mode 100644 临时笔记.md

===== 7. git ls-files：仓库真正在管的文件清单（没有日志、没有 .venv） =====
.gitignore
README.md
临时笔记.md
作品线.py

===== 8. 坑：临时笔记.md 已经提交过，再写进 .gitignore 也管不住它 =====
 M .gitignore
解读：.gitignore 只对「未跟踪」文件生效；已跟踪的文件改了规则也不会自动消失

===== 9. 正确做法：git rm --cached 把它移出版本库（本地文件保留） =====
rm '临时笔记.md'
status --short：
 M .gitignore
D  临时笔记.md
本地文件还在吗？ True
[main da29085] chore：把临时笔记移出版本库（本地文件保留）
 2 files changed, 1 insertion(+), 3 deletions(-)
 delete mode 100644 临时笔记.md

===== 10. 收尾检查：状态干净、清单里没有临时笔记 =====
status --short → （空=干净）
git ls-files：
.gitignore
README.md
作品线.py
```

### 代码拆解

**1）`.gitignore` 的规则语法（够用的 6 条）**

| 写法 | 含义 | 例 |
|---|---|---|
| `__pycache__/` | 结尾带 `/` 只匹配目录 | 整个目录连同里面所有文件都忽略 |
| `*.pyc` | `*` 通配任意字符（不跨 `/`） | 任何 `.pyc` 文件 |
| `运行日志.txt` | 不带 `/` 匹配任意层级同名文件 | 根目录和子目录的都算 |
| `/build/` | 开头带 `/` 只匹配仓库根目录下的 `build/` | 不匹配 `src/build/` |
| `!重要.log` | `!` 取反：把之前被忽略的再捞回来 | 先 `*.log` 再 `!重要.log` |
| `# 注释` | `#` 开头是注释 | 空行忽略 |

规则写在哪个目录的 `.gitignore` 里，就只管那个目录及其子目录。后写的规则优先于先写的（所以取反要写在后面）。

**2）`git check-ignore -v` 是诊断神器**

输出格式 `规则文件:行号:规则<TAB>文件`：

```text
.gitignore:10:运行日志.txt	运行日志.txt
.gitignore:2:__pycache__/	__pycache__/作品线.cpython-313.pyc
.gitignore:6:.venv/	.venv/假依赖.py
```

一眼看出是第 10 行、第 2 行、第 6 行哪条规则命中的。如果什么都没输出、退出码 1，说明这个文件**没被忽略**。

**3）为什么已跟踪的文件写进 `.gitignore` 没用**

`.gitignore` 只对**未跟踪**（`??`）的文件生效。`临时笔记.md` 已经进了版本库，Git 一直在跟踪它，规则对它无效。正确做法是两步：

```bash
git rm --cached 临时笔记.md   # 只从版本库（暂存区）删除，本地文件保留
git commit -m "移出临时笔记"
```

`--cached` 是关键词：不加会把本地文件也删掉。输出里的 `rm '临时笔记.md'` 是「从索引里移除」，不是删磁盘文件（脚本里用 `os.path.exists` 验证了 `True`）。

**4）Python 项目常用 `.gitignore` 模板**

```text
__pycache__/
*.pyc
*.pyo
.venv/
venv/
.env
*.log
.pytest_cache/
.mypy_cache/
dist/
build/
*.egg-info/
.idea/
.vscode/
```

`.env` 尤其要写——里面通常是密码、API Key，一旦提交，删了文件历史里还在。

### 数学小课堂 6：忽略占比 13.2% 与「历史只增不减」

- 4 个被忽略文件：`运行日志.txt` 72 字节 + `作品线.cpython-313.pyc` 51 字节 + `.venv/假依赖.py` 48 字节 + `临时笔记.md` 55 字节 = **226 字节**；
- 在管文件 3 个共 **1,718 字节**；
- 226 ÷ 1,718 = **13.2%**。

这是「玩具大小」的演示文件；真实项目里 `.venv` 往往几百 MB，`.git` 一旦提交过，对象就永久留在历史里（删文件只是新增一次删除记录），所以**第一次提交前**就写好 `.gitignore` 最省事。

### 英语小课堂 6：忽略规则的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| ignore | 忽略 | `.gitignore` |
| pattern | 模式、规则 | `*.log` 就是一条 pattern |
| wildcard | 通配符 | `*` |
| negation | 取反 | `!` 开头 |
| cached | 已缓存（索引里） | `git rm --cached` 只删索引 |
| tracked | 已跟踪 | 已跟踪的文件不受 .gitignore 管 |
| venv | virtual environment 虚拟环境 | `.venv/` |
| check-ignore | 检查忽略规则 | `-v` 显示命中的规则 |

### 验证点（30 秒）

跑完 `python day42_ignore.py`，确认：① 第 3 步 `status --short` 只剩 `.gitignore` 和 `临时笔记.md`；② `check-ignore -v` 三行分别命中第 10、2、6 行；③ 末尾 `git ls-files` 只有 `.gitignore`、`README.md`、`作品线.py` 三个，且 `本地文件还在吗？ True`。

### 小练习（1 分钟）

在 `code/git演示42/.gitignore` 末尾加一行 `*.tmp`，在仓库里建一个 `草稿.tmp`，运行 `git -C git演示42 status --short`（应看不到它），再运行 `git -C git演示42 check-ignore -v 草稿.tmp` 看命中的行号。

---

## 第 7 站：用 Python 封装 git `day42_tool.py`——`Git仓库` 类与自动生成变更日志（约 10 分钟）

![第42课｜Git 入门：给作品线装上「时间机器」（5/6）](/images/lessons/py-tech-stack/42-git-05.webp)

### 这一步解决什么问题

前面 6 个站都是在 Python 脚本里零散调用 `git(...)`。这一站把第 8 课（函数）、第 9 课（文件读写）、第 34 课（类）的知识拼起来：

1. 写一个 `Git仓库` 类，把 8 个常用命令包成方法：`初始化 / 状态 / 暂存 / 提交 / 历史 / 差异 / 回退 / 标签`；
2. 用这个类从 `git演示42` 的 8 次提交里**自动生成一份 Markdown 变更日志** `变更日志42.md`——这就是真实项目里「发版说明」的最小雏形。

### 新增或改动了什么

- 新增 `day42_tool.py`：`GitError` 异常类 + `Git仓库` 类 + `生成变更日志()` 函数；
- 产出 `code/git工具42/`（2 次提交的小仓库）和 `code/变更日志42.md`（579 字符，8 行提交记录）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 8：用 Python 的 subprocess 把 git 封装成一个类，并生成变更日志。

运行：cd code && python day42_tool.py
产出：code/git工具42/（小仓库）+ code/变更日志42.md（从 git演示42 的历史生成）
"""
import os
import subprocess

from day42_common import (演示仓库, 本目录, 重建仓库, 写文件, 标题, 提交时间, 作者名, 作者邮箱, 确保到)

确保到("day42_tool.py", 8)   # 演示仓库必须是 8 次提交的完整状态

工具仓库 = os.path.join(本目录, "git工具42")

class GitError(RuntimeError):
    """git 命令失败时抛的异常：带上退出码和原始报错，方便排查。"""

class Git仓库:
    """把常用的 git 命令包成 8 个方法：初始化 / 状态 / 暂存 / 提交 / 历史 / 差异 / 回退 / 标签。"""

    def __init__(self, 路径):
        self.路径 = os.path.abspath(路径)

    def 运行(self, *参数, 时间=None, 允许失败=False):
        """底层：拼出 ['git','--no-pager','-C',路径, ...] 交给 subprocess 执行。"""
        环境 = os.environ.copy()
        环境["GIT_PAGER"] = "cat"
        环境["GIT_TERMINAL_PROMPT"] = "0"
        if 时间 is not None:
            环境["GIT_AUTHOR_DATE"] = 提交时间(时间)
            环境["GIT_COMMITTER_DATE"] = 提交时间(时间)
        结果 = subprocess.run(["git", "--no-pager", "-C", self.路径, *参数],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=环境)
        输出 = (结果.stdout + 结果.stderr).rstrip()
        if 结果.returncode != 0 and not 允许失败:
            raise GitError("git %s 失败（退出码 %d）：%s" % (" ".join(参数), 结果.returncode, 输出))
        return 结果.returncode, 输出

    def 初始化(self):
        self.运行("init", "-b", "main")
        self.运行("config", "user.name", 作者名)
        self.运行("config", "user.email", 作者邮箱)
        self.运行("config", "core.autocrlf", "false")
        self.运行("config", "core.quotepath", "false")
        self.运行("config", "commit.gpgsign", "false")
        return self

    def 状态(self):
        """返回 git status --short 的文本；空串表示工作区干净。"""
        return self.运行("status", "--short")[1]

    def 暂存(self, *路径):
        """不传路径 = git add -A（全部改动）；传路径 = 只暂存这几个文件。"""
        return self.运行("add", *(路径 or ("-A",)))[1]

    def 提交(self, 说明, 时间=None):
        return self.运行("commit", "-m", 说明, 时间=时间)[1]

    def 历史(self, 条数=20):
        """返回 [(短指纹, 日期, 说明, 作者), ...]，最新的在最前面。"""
        输出 = self.运行("log", "-n", str(条数), "--format=%h|%ad|%s|%an", "--date=short")[1]
        return [tuple(行.split("|", 3)) for 行 in 输出.splitlines() if 行.strip()]

    def 差异(self, 范围=None):
        参数 = ("diff",) if 范围 is None else ("diff", 范围)
        return self.运行(*参数)[1]

    def 回退(self, *路径):
        return self.运行("restore", *路径)[1]

    def 标签(self):
        return self.运行("tag")[1].splitlines()

    def 被管文件(self):
        return self.运行("ls-files")[1].splitlines()

def 生成变更日志(仓库, 输出路径):
    """把 git 历史转成一张 Markdown 表格：指纹 / 日期 / 说明 / 作者。"""
    记录 = 仓库.历史(30)
    合并数 = len([行 for 行 in 仓库.运行("log", "--merges", "--oneline")[1].splitlines() if 行.strip()])
    文件数 = len(仓库.被管文件())
    行列表 = ["# 作品线42 · 变更日志", "",
              "由 day42_tool.py 调用 `git log` 自动生成，共 %d 次提交（其中合并 %d 次），仓库在管文件 %d 个。"
              % (len(记录), 合并数, 文件数), "",
              "| 指纹 | 日期 | 说明 | 作者 |", "|---|---|---|---|"]
    for 指纹, 日期, 说明, 作者 in 记录:
        行列表.append("| `%s` | %s | %s | %s |" % (指纹, 日期, 说明, 作者))
    文本 = "\n".join(行列表) + "\n"
    with open(输出路径, "w", encoding="utf-8", newline="\n") as f:
        f.write(文本)
    return 文本, len(记录), 合并数, 文件数

# ======================= 第 1 部分：用类重走一遍最小闭环 =======================
标题("1. 用 Git仓库 类重建一个小仓库：初始化 → 写文件 → 状态")
重建仓库(工具仓库)
仓 = Git仓库(工具仓库).初始化()
写文件(工具仓库, "待办.txt", "1. 先看 git status 再动手\n2. 每次只做一件事，提交一次\n")
print("状态：", 仓.状态().replace("\n", " ｜ "))
仓.暂存()
print("暂存后状态：", 仓.状态().replace("\n", " ｜ "))
print(仓.提交("v1：建立待办清单", 时间=1))

标题("2. 改一行 → 差异 → 再提交（v2）")
写文件(工具仓库, "待办.txt", "1. 先看 git status 再动手\n2. 每次只做一件事，提交一次\n3. 提交说明写清「改了什么」\n")
print(仓.差异())
仓.暂存()
print(仓.提交("v2：补充第 3 条待办", 时间=2))

标题("3. 历史() 返回的是 Python 列表，可直接遍历、统计")
for 指纹, 日期, 说明, 作者 in 仓.历史():
    print("%s ｜ %s ｜ %-20s ｜ %s" % (指纹, 日期, 说明, 作者))

# ======================= 第 2 部分：从演示仓库生成变更日志 =======================
标题("4. 从 git演示42 的 8 次提交自动生成变更日志")
文本, 条数, 合并数, 文件数 = 生成变更日志(Git仓库(演示仓库), os.path.join(本目录, "变更日志42.md"))
print(文本)

标题("5. 收尾：读回文件确认写进去了")
回读 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()
print("变更日志42.md：%d 字符 ｜ 提交 %d 条 ｜ 合并 %d 次 ｜ 在管文件 %d 个 ｜ 回读一致：%s"
      % (len(回读), 条数, 合并数, 文件数, 回读 == 文本))
```

### 真实运行输出

```text

===== 1. 用 Git仓库 类重建一个小仓库：初始化 → 写文件 → 状态 =====
状态： ?? 待办.txt
暂存后状态： A  待办.txt
[main (root-commit) 908b59d] v1：建立待办清单
 1 file changed, 2 insertions(+)
 create mode 100644 待办.txt

===== 2. 改一行 → 差异 → 再提交（v2） =====
diff --git a/待办.txt b/待办.txt
index 7da033c..587b21c 100644
--- a/待办.txt
+++ b/待办.txt
@@ -1,2 +1,3 @@
 1. 先看 git status 再动手
 2. 每次只做一件事，提交一次
+3. 提交说明写清「改了什么」
[main 38eb6c0] v2：补充第 3 条待办
 1 file changed, 1 insertion(+)

===== 3. 历史() 返回的是 Python 列表，可直接遍历、统计 =====
38eb6c0 ｜ 2026-12-22 ｜ v2：补充第 3 条待办         ｜ 学员
908b59d ｜ 2026-12-22 ｜ v1：建立待办清单            ｜ 学员

===== 4. 从 git演示42 的 8 次提交自动生成变更日志 =====
# 作品线42 · 变更日志

由 day42_tool.py 调用 `git log` 自动生成，共 8 次提交（其中合并 1 次），仓库在管文件 3 个。

| 指纹 | 日期 | 说明 | 作者 |
|---|---|---|---|
| `da29085` | 2026-12-22 | chore：把临时笔记移出版本库（本地文件保留） | 学员 |
| `7ed58e8` | 2026-12-22 | chore：加入 .gitignore，忽略缓存、虚拟环境与运行日志 | 学员 |
| `2bcb080` | 2026-12-22 | 合并 feature/导出：增加导出文本函数 | 学员 |
| `6be9197` | 2026-12-22 | feature：增加导出文本函数 | 学员 |
| `c7ef025` | 2026-12-22 | Revert "v3：把平均字数改成整除（错误示范）" | 学员 |
| `bd5dfba` | 2026-12-22 | v3：把平均字数改成整除（错误示范） | 学员 |
| `e447bfd` | 2026-12-22 | v2：增加好评数与好评率 | 学员 |
| `54a5bf4` | 2026-12-22 | v1：作品线基础版——留言数、平均字数、提及退款数 | 学员 |

===== 5. 收尾：读回文件确认写进去了 =====
变更日志42.md：579 字符 ｜ 提交 8 条 ｜ 合并 1 次 ｜ 在管文件 3 个 ｜ 回读一致：True
```

### 代码拆解

**1）为什么用类而不是一堆散函数**

| 散函数 | 类 |
|---|---|
| 每个函数都要传 `仓库` 参数 | `仓 = Git仓库(路径)` 之后 `仓.状态()`、`仓.提交(...)` |
| 出错处理各写各的 | `运行()` 里统一 `raise GitError`，调用处一眼知道哪里可能失败 |
| 想加新命令（如 `推送()`）要改很多处 | 只加一个方法 |

**2）`历史()` 的解析**

```python
输出 = self.运行("log", "-n", str(条数), "--format=%h|%ad|%s|%an", "--date=short")[1]
return [tuple(行.split("|", 3)) for 行 in 输出.splitlines() if 行.strip()]
```

- `--format=%h|%ad|%s|%an`：`%h` 短指纹、`%ad` 作者日期、`%s` 提交说明、`%an` 作者名，用 `|` 分隔；
- `--date=short`：日期只显示 `2026-12-22`；
- `split("|", 3)`：最多切 3 刀，保证说明里就算出现 `|` 也不会把元组切乱（这里说明里没有，但习惯要好）；
- 返回的是**普通的 Python 列表套元组**，后面可以随便遍历、统计、写表格——这就是「把外部命令的输出变成自己的数据」。

**3）变更日志生成**

`生成变更日志()` 做了三件事：取最近 30 条历史 → 数合并提交（`git log --merges --oneline`）与在管文件（`git ls-files`）→ 拼成 Markdown 表格写入 `变更日志42.md`，并返回文本做回读校验（`回读一致：True`）。

### 数学小课堂 7：`.git` 为什么是在管文件的 21.93 倍

- `git count-objects -v`：`count: 24`（24 个松散对象：8 次提交 + 每次提交的树对象 + 文件内容块），`size: 5`（约 5 KiB）；
- `.git` 目录实测 37,676 字节 = **36.8 KB**（还包含 index、logs、config 等）；
- 在管文件 3 个共 **1,718 字节**；
- 37,676 ÷ 1,718 = **21.93 倍**；平均到 8 次提交，每次提交让 `.git` 增加约 37,676 ÷ 8 ≈ **4,584 字节**。

版本库存的不是「文件的副本」，而是「每个版本的内容块 + 目录树 + 提交记录 + 日志」，所以小仓库里它比工作区大很正常；等对象多了 Git 会打包压缩（`git gc` 后变成 pack 文件），比例会降下来。

### 英语小课堂 7：封装与日志的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| wrapper | 包装层 | `Git仓库` 就是对 git 命令的包装 |
| class / method | 类 / 方法 | `class Git仓库:` 里的 `def 状态(self)` |
| format | 格式串 | `--format=%h|%ad|%s|%an` |
| parse | 解析 | 把命令输出切成元组 |
| changelog | 变更日志 | `变更日志42.md` |
| author / committer | 作者 / 提交者 | 作者是写代码的人，提交者是执行提交的人 |
| raise | 抛出（异常） | `raise GitError(...)` |
| summary | 摘要 | 日志开头那句「共 8 次提交（其中合并 1 次）」 |

### 验证点（30 秒）

跑完 `python day42_tool.py`，确认：① 小仓库出现 `[main (root-commit) 908b59d]` 和 `[main 38eb6c0]`；② 变更日志有 8 行表格；③ 末尾 `变更日志42.md：579 字符 ｜ 提交 8 条 ｜ 合并 1 次 ｜ 在管文件 3 个 ｜ 回读一致：True`。

### 小练习（1 分钟）

把 `生成变更日志` 里的 `仓库.历史(30)` 改成 `仓库.历史(3)`，重跑 `python day42_tool.py`，看表格是不是只剩 3 行、开头那句「共 3 次提交」有没有跟着变；看完改回 `30` 再跑一次。

---

## 第 8 站：手算 8 段 `day42_handcalc.py`——数字自己量、自己算（约 8 分钟）

![第42课｜Git 入门：给作品线装上「时间机器」（6/6）](/images/lessons/py-tech-stack/42-git-06.webp)

### 这一步解决什么问题

汇报或面试时，别人问「你这个仓库多大、改了多少行、提交指纹多长」，不能只会说「我跑了个脚本」。这一站把仓库里的 8 组数字**用 Python 量出来并算一遍**，每一步都写出算式，存成 `手算42.json`，后面的自检会读它。

### 新增或改动了什么

- 新增 `day42_handcalc.py`：8 段手算 + 写出 `code/手算42.json`（20 项）。

### 完整可运行代码（逐行中文注释）

```python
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
```

### 真实运行输出

```text

===== 1. 指纹长度：40 位十六进制 = 160 位二进制 = 16^40 种 =====
HEAD 完整指纹：da29085ab92d852460670a0bf06e1ff1f0c67614
长度：40 位；16^40 = 1461501637330902918203684832716283019655932542976 ≈ 1.46e+48 种
短指纹 7 位：16^7 = 268435456 种（约 2.68 亿）；8 次提交两两配对 8×7÷2 = 28 对
撞车概率上界：28 ÷ 268435456 ≈ 1.04e-07
  → 指纹位数 = 40（SHA-1 十六进制长度）
  → 16^40 = 1.46e+48（全部可能指纹数）
  → 短指纹撞车上界 = 1.04e-07（28 对 ÷ 16^7）

===== 2. 8 次提交的增删行数：git log --numstat 逐条累加 =====
  da29085|chore：把临时笔记移出版本库（本地文 ｜ .gitignore   ｜ +1 -0
  da29085|chore：把临时笔记移出版本库（本地文 ｜ 临时笔记.md      ｜ +0 -3
  7ed58e8|chore：加入 .gitignore， ｜ .gitignore   ｜ +10 -0
  7ed58e8|chore：加入 .gitignore， ｜ 临时笔记.md      ｜ +3 -0
  6be9197|feature：增加导出文本函数 ｜ 作品线.py       ｜ +6 -0
  c7ef025|Revert "v3：把平均字数改成整除 ｜ 作品线.py       ｜ +1 -1
  bd5dfba|v3：把平均字数改成整除（错误示范） ｜ 作品线.py       ｜ +1 -1
  e447bfd|v2：增加好评数与好评率 ｜ README.md    ｜ +5 -0
  e447bfd|v2：增加好评数与好评率 ｜ 作品线.py       ｜ +10 -5
  54a5bf4|v1：作品线基础版——留言数、平均字数、 ｜ README.md    ｜ +5 -0
  54a5bf4|v1：作品线基础版——留言数、平均字数、 ｜ 作品线.py       ｜ +24 -0
合计：+66 -10，净增 56 行，共改动 76 行次
  → 总新增行 = 66（numstat 累加）
  → 总删除行 = 10（numstat 累加）
  → 净增行 = 56（增 - 删）

===== 3. .git 目录 vs 工作区在管文件：版本库到底占多大 =====
git count-objects -v：
count: 24
size: 5
in-pack: 0
packs: 0
size-pack: 0
prune-packable: 0
garbage: 0
size-garbage: 0
.git 目录实测：37676 字节 = 36.8 KB
在管文件 3 个：1718 字节；.git ÷ 工作区 = 21.93 倍
  → git目录字节 = 37676（os.walk 实测）
  → 在管文件字节 = 1718（3 个在管文件）

===== 4. 时间线：提交时间戳跨度与平均间隔 =====
按时间正序：
  54a5bf4  09:01  v1：作品线基础版——留言数、平均字数、提及退款数
  e447bfd  09:02  v2：增加好评数与好评率
  bd5dfba  09:03  v3：把平均字数改成整除（错误示范）
  c7ef025  09:04  Revert "v3：把平均字数改成整除（错误示范）
  6be9197  09:05  feature：增加导出文本函数
  2bcb080  09:06  合并 feature/导出：增加导出文本函数
  7ed58e8  09:07  chore：加入 .gitignore，忽略缓存、虚
  da29085  09:08  chore：把临时笔记移出版本库（本地文件保留）
首条 09:01 → 末条 09:08，跨度 7 分钟；平均每条间隔 7 ÷ 7 = 1.00 分钟
  → 提交数 = 8（git log 行数）
  → 时间跨度分钟 = 7（首末时间差）
  → 平均间隔分钟 = 1.0（跨度 ÷ (n-1)）

===== 5. 作品线.py 三个版本的行数：v1.0 → v2.0 → 合并后 =====
  v1.0  → 24 行
  v2.0  → 29 行
  HEAD  → 35 行
v1 → v2 增加 5 行；v2 → 合并后增加 6 行；合计增加 11 行
  → v1行数 = 24（git show v1.0:作品线.py）
  → v2行数 = 29（git show v2.0:作品线.py）
  → HEAD行数 = 35（git show HEAD:作品线.py）

===== 6. 每个文件被几次提交改过：git log --oneline -- 文件 =====
  .gitignore   → 2 次提交
  README.md    → 2 次提交
  作品线.py       → 5 次提交
合计文件-提交命中 9 次（一次提交可同时改多个文件，所以可能大于 8）
  → 文件命中次数 = {'.gitignore': 2, 'README.md': 2, '作品线.py': 5}（git log -- 文件）

===== 7. 提交类型拆账：普通 / 合并 / 反向提交 =====
总提交 8 = 普通 6 + 合并 1 + 反向 1
合并提交： 2bcb080 合并 feature/导出：增加导出文本函数
反向提交： c7ef025 Revert "v3：把平均字数改成整除（错误示范）"
  → 普通提交 = 6（总数 - 合并 - 反向）
  → 合并提交 = 1（--merges）
  → 反向提交 = 1（--grep=^Revert）

===== 8. 被忽略的 4 个文件 vs 在管文件：不忽略会多背多少体积 =====
  运行日志.txt                             72 字节
  __pycache__/作品线.cpython-313.pyc      51 字节
  .venv/假依赖.py                         48 字节
  临时笔记.md                              55 字节
忽略合计 226 字节；在管 1718 字节；忽略 ÷ 在管 = 13.2%
  → 忽略字节 = 226（4 个被忽略文件）
  → 忽略占比 = 13.2（忽略 ÷ 在管）

已写入 code/手算42.json（20 项）
```

### 代码拆解

**8 段分别量了什么、怎么算：**

| 段 | 量什么 | 算式 | 结果 |
|---|---|---|---|
| 1 | 指纹空间 | 40 位十六进制 → 16⁴⁰ = 2¹⁶⁰；短指纹 16⁷；8 选 2 = 28 对 | 1.46e48 种；2.68 亿种；撞车 ≤ 1.04e-7 |
| 2 | 增删行数 | `git log --numstat` 逐行累加 `+` / `-` | +66 / −10，净增 56，共 76 行次 |
| 3 | 仓库体积 | `os.walk(.git)` 求和；`ls-files` 求和；相除 | 37,676 字节 = 36.8 KB；1,718 字节；21.93 倍 |
| 4 | 时间线 | 首条 09:01 → 末条 09:08；跨度 ÷ (8−1) | 7 分钟；平均 1.00 分钟/条 |
| 5 | 文件成长 | `git show v1.0:作品线.py` 等数行数 | 24 → 29 → 35 行（+5、+6、+11） |
| 6 | 文件被碰次数 | 对每个文件 `git log --oneline -- 文件` | `.gitignore` 2、`README.md` 2、`作品线.py` 5，合计 9 次 |
| 7 | 提交类型拆账 | 总数 − 合并 − 反向 | 8 = 普通 6 + 合并 1 + 反向 1 |
| 8 | 忽略占比 | 226 ÷ 1,718 | 13.2% |

**为什么 `作品线.py` 是 5 次而不是 6 次？** 它经历了 v1、v2、v3、Revert、feature 五次提交；合并提交 `2bcb080` 虽然最终也改了它，但 `git log -- 文件` 默认做「历史简化」，不会把纯合并提交算成一次改动。

### 数学小课堂 8：组合数、百分比、1024

- **8 选 2**：8 × 7 ÷ 2 = 28 对（两两配对不重复、不计顺序，所以要除以 2）；
- **净增**：+66 − 10 = 56 行；**总改动行次**：66 + 10 = 76；
- **百分比**：226 ÷ 1,718 ≈ 0.1315 → 13.2%（保留一位小数）；增幅 11 ÷ 24 ≈ 0.4583 → 45.8%；
- **KB**：本课用 1 KB = 1024 字节：37,676 ÷ 1024 ≈ 36.8 KB；
- **科学计数法**：1.04 × 10⁻⁷ 就是 0.000000104（小数点后 6 个 0）。

### 英语小课堂 8：数字与统计的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| hex | hexadecimal 十六进制 | 指纹 40 位 hex |
| bit | 二进制位 | 1 位 hex = 4 bit |
| collision | 碰撞（两个不同输入得到同一指纹） | 短指纹撞车概率 |
| numstat | 数字统计（增删行数） | `--numstat` |
| span | 跨度 | 09:01 到 09:08 跨 7 分钟 |
| interval | 间隔 | 平均 1.00 分钟 |
| ratio | 比率 | `.git` ÷ 工作区 = 21.93 倍 |
| loose object | 松散对象 | `count-objects -v` 里的 count |

### 验证点（30 秒）

跑完 `python day42_handcalc.py`，确认最后一行 `已写入 code/手算42.json（20 项）`，并核对三个数：`指纹位数 = 40`、`净增行 = 56`、`忽略占比 = 13.2`。

### 小练习（1 分钟）

合上文件，在纸上算：① 16⁷ 是多少（可以先算 16³=4096，再 4096×4096=16,777,216，再 ×16）；② 8 次提交两两配几对；③ 226 ÷ 1,718 的百分比；④ 35 − 24 等于几、占 24 的百分之几。算完对照上面的输出。

---

## 第 9 站：12 个坑 `day42_errors.py`——报错现场一个个复现（约 10 分钟）

### 这一步解决什么问题

Git 的报错大多是英文、退出码不一，第一次见容易慌。这一站专门建一个「报错仓库」`code/git报错42/`，把 12 个最常见的坑逐个触发，记下**命令、退出码、首行报错**，以后见到一眼就能认出来。特别要注意其中 **3 个退出码为 0 的「静默坑」**——不报错、不警告，但结果已经错了。

### 新增或改动了什么

- 新增 `day42_errors.py`：12 个坑 + 写出 `code/报错42.json`（12 条）；
- 产出 `code/git报错42/`（专门出错的仓库）、`code/git报错42_无身份/`（没配身份的仓库）、`code/git报错42_空目录/`（不是仓库的空目录）。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""第 42 课 站 10：12 个坑——把 Git 最常见的报错现场复现一遍。

运行：cd code && python day42_errors.py
产出：code/git报错42/（专门用来出错的仓库）、code/报错42.json
"""
import json
import os

from day42_common import (git, 写文件, 读文件, 重建仓库, 本目录, 标题)

报错仓库 = os.path.join(本目录, "git报错42")
空目录 = os.path.join(本目录, "git报错42_空目录")
记录列表 = []

def 试(编号, 说明, 仓库, *参数, 额外环境=None, 最多行=6, 保留末尾=False):
    """执行一条「预期会出错」的 git 命令，打印退出码与输出（过长只留头/尾）。"""
    code, out = git(仓库, *参数, 允许失败=True, 额外环境=额外环境)
    print("\n[%s] %s" % (编号, 说明))
    print("  $ git " + " ".join(参数))
    print("  退出码：%d" % code)
    if out:
        行们 = out.splitlines()
        if len(行们) > 最多行:
            if 保留末尾:
                行们 = 行们[:3] + ["……"] + 行们[-2:]
            else:
                行们 = 行们[:最多行] + ["……"]
        for 行 in 行们:
            print("    " + 行)
    else:
        print("    （无输出）")
    记录列表.append({"编号": 编号, "说明": 说明, "退出码": code,
                     "首行": out.splitlines()[0] if out else "（无输出）"})
    return code, out

# ---------- 准备一个干净的小仓库 ----------
重建仓库(报错仓库)
git(报错仓库, "init", "-b", "main")
git(报错仓库, "config", "user.name", "学员")
git(报错仓库, "config", "user.email", "student@example.local")
git(报错仓库, "config", "core.autocrlf", "false")
git(报错仓库, "config", "core.quotepath", "false")
原版 = "第一行：原版\n第二行：不变\n"
写文件(报错仓库, "说明.txt", 原版)
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "初始版本", 时间=1)
if os.path.exists(空目录):
    import shutil
    shutil.rmtree(空目录)
os.makedirs(空目录)

标题("准备完毕：报错仓库有 1 次提交，说明.txt 两行；另备一个空目录")

# ---------- 坑 01 ----------
试("坑 01", "在不是仓库的目录里运行 git status", 空目录, "status", 最多行=2)

# ---------- 坑 02 ----------
无身份仓库 = os.path.join(本目录, "git报错42_无身份")
重建仓库(无身份仓库)
git(无身份仓库, "init", "-b", "main")
写文件(无身份仓库, "a.txt", "没有配置身份的仓库\n")
git(无身份仓库, "add", "a.txt")
试("坑 02", "没配过 user.name / user.email 就提交（另建一个没写本地身份的仓库，并屏蔽全局配置）",
  无身份仓库, "commit", "-m", "第一次提交", 额外环境={
      "GIT_CONFIG_GLOBAL": "NUL", "GIT_CONFIG_SYSTEM": "NUL",
      "HOME": 空目录, "USERPROFILE": 空目录}, 最多行=3, 保留末尾=True)

# ---------- 坑 03 ----------
试("坑 03", "什么都没暂存就 commit（退出码 1，但看起来像普通提示）", 报错仓库,
  "commit", "-m", "空提交", 最多行=4)

# ---------- 坑 04 ----------
试("坑 04", "git add 文件名拼错", 报错仓库, "add", "拼错的文件.py", 最多行=2)

# ---------- 坑 05 ----------
试("坑 05", "git restore 一个不存在的文件", 报错仓库, "restore", "不存在的文件.txt", 最多行=2)

# ---------- 坑 06：已暂存的改动，git diff 看不到 ----------
标题("[坑 06] 已经 git add 的改动，git diff 是空的（静默）")
写文件(报错仓库, "说明.txt", "第一行：改过了\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
code, out = git(报错仓库, "diff")
print("  $ git diff → 退出码 %d，输出长度 %d（空！）" % (code, len(out)))
code, out = git(报错仓库, "diff", "--staged")
print("  $ git diff --staged → 退出码 %d，看到 %d 行差异：" % (code, len(out.splitlines())))
for 行 in out.splitlines():
    if 行.startswith(("-", "+")) and not 行.startswith(("---", "+++")):
        print("    " + 行)
print("  结论：diff 默认看「工作区 vs 暂存区」；已 add 的要加 --staged")
git(报错仓库, "restore", "--staged", "说明.txt")
git(报错仓库, "restore", "说明.txt")
记录列表.append({"编号": "坑 06", "说明": "已暂存的改动 git diff 为空",
                 "退出码": 0, "首行": "git diff 空，git diff --staged 才显示"})

# ---------- 坑 07：reset --hard 吞掉未提交改动 ----------
标题("[坑 07] git reset --hard 吞掉未提交的改动（退出码 0，不警告）")
写文件(报错仓库, "说明.txt", "第一行：这段改动没提交\n第二行：不变\n")
code, out = git(报错仓库, "reset", "--hard", "HEAD")
print("  $ git reset --hard HEAD → 退出码 %d：%s" % (code, out))
print("  说明.txt 现在的内容：%r" % 读文件(报错仓库, "说明.txt"))
print("  结论：--hard 同时重置暂存区和工作区，没提交的改动直接消失，救不回来")
记录列表.append({"编号": "坑 07", "说明": "reset --hard 丢未提交改动",
                 "退出码": 0, "首行": out.splitlines()[0] if out else ""})

# ---------- 坑 08：合并冲突 ----------
标题("[坑 08] 两条分支改同一行 → 合并冲突（退出码 1）")
git(报错仓库, "switch", "-c", "分支B")
写文件(报错仓库, "说明.txt", "第一行：分支B 的改法\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "分支B：改第一行", 时间=2)
git(报错仓库, "switch", "main")
写文件(报错仓库, "说明.txt", "第一行：main 的改法\n第二行：不变\n")
git(报错仓库, "add", "说明.txt")
git(报错仓库, "commit", "-m", "main：改第一行", 时间=3)
code, out = 试("坑 08", "git merge 分支B（两边都改了第一行）", 报错仓库,
              "merge", "分支B", "-m", "合并分支B", 最多行=4)
print("  $ git status --short：")
print("    " + git(报错仓库, "status", "--short")[1].replace("\n", "\n    "))
print("  说明.txt 里的冲突标记：")
for 行 in 读文件(报错仓库, "说明.txt").splitlines():
    print("    " + 行)
code, out = git(报错仓库, "merge", "--abort")
print("  $ git merge --abort → 退出码 %d，%s" % (code, out or "回到合并前的干净状态"))
print("  说明.txt 恢复为：%r" % 读文件(报错仓库, "说明.txt"))

# ---------- 坑 09 ----------
试("坑 09", "没配远程仓库就 git push", 报错仓库, "push", 最多行=3)

# ---------- 坑 10 ----------
试("坑 10", "忘写 -m（脚本里没有编辑器，GIT_EDITOR=true）", 报错仓库,
  "commit", "--allow-empty", 额外环境={"GIT_EDITOR": "true"}, 最多行=2)

# ---------- 坑 11 ----------
试("坑 11", "切换到不存在的分支", 报错仓库, "switch", "不存在的分支", 最多行=2)

# ---------- 坑 12：带脏工作区切分支，改动会跟过去 ----------
标题("[坑 12] 没提交就切分支：改动会跟着你走（退出码 0，静默）")
写文件(报错仓库, "说明.txt", "第一行：还没提交的改动\n第二行：不变\n")
code, out = git(报错仓库, "switch", "-c", "临时分支")
print("  $ git switch -c 临时分支 → 退出码 %d：%s" % (code, out))
print("  $ git status --short：")
print("    " + git(报错仓库, "status", "--short")[1].replace("\n", "\n    "))
print("  结论：Git 允许带着未提交改动切分支，改动被带到临时分支，很容易在错误的分支上提交")
git(报错仓库, "switch", "main")
git(报错仓库, "restore", "说明.txt")
git(报错仓库, "branch", "-d", "临时分支")
记录列表.append({"编号": "坑 12", "说明": "带脏工作区切分支改动跟过去",
                 "退出码": 0, "首行": "Switched to a new branch '临时分支'"})

# ---------- 汇总 ----------
非零 = [x for x in 记录列表 if x["退出码"] != 0]
零 = [x for x in 记录列表 if x["退出码"] == 0]
print("\n" + "=" * 60)
print("12 个坑汇总：退出码非 0 的 %d 个 ｜ 退出码 0 的「静默坑」%d 个" % (len(非零), len(零)))
print("静默坑：" + "、".join(x["编号"] for x in 零))
json.dump(记录列表, open(os.path.join(本目录, "报错42.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("已写入 code/报错42.json（%d 条）" % len(记录列表))
```

### 真实运行输出

```text

===== 准备完毕：报错仓库有 1 次提交，说明.txt 两行；另备一个空目录 =====

[坑 01] 在不是仓库的目录里运行 git status
  $ git status
  退出码：128
    fatal: not a git repository (or any of the parent directories): .git

[坑 02] 没配过 user.name / user.email 就提交（另建一个没写本地身份的仓库，并屏蔽全局配置）
  $ git commit -m 第一次提交
  退出码：128
    Author identity unknown
    
    *** Please tell me who you are.
    ……
    
    fatal: unable to auto-detect email address (got 'Administrator@0396.(none)')

[坑 03] 什么都没暂存就 commit（退出码 1，但看起来像普通提示）
  $ git commit -m 空提交
  退出码：1
    On branch main
    nothing to commit, working tree clean

[坑 04] git add 文件名拼错
  $ git add 拼错的文件.py
  退出码：128
    fatal: pathspec '拼错的文件.py' did not match any files

[坑 05] git restore 一个不存在的文件
  $ git restore 不存在的文件.txt
  退出码：1
    error: pathspec '不存在的文件.txt' did not match any file(s) known to git

===== [坑 06] 已经 git add 的改动，git diff 是空的（静默） =====
  $ git diff → 退出码 0，输出长度 0（空！）
  $ git diff --staged → 退出码 0，看到 8 行差异：
    -第一行：原版
    +第一行：改过了
  结论：diff 默认看「工作区 vs 暂存区」；已 add 的要加 --staged

===== [坑 07] git reset --hard 吞掉未提交的改动（退出码 0，不警告） =====
  $ git reset --hard HEAD → 退出码 0：HEAD is now at 3801e2d 初始版本
  说明.txt 现在的内容：'第一行：原版\n第二行：不变\n'
  结论：--hard 同时重置暂存区和工作区，没提交的改动直接消失，救不回来

===== [坑 08] 两条分支改同一行 → 合并冲突（退出码 1） =====

[坑 08] git merge 分支B（两边都改了第一行）
  $ git merge 分支B -m 合并分支B
  退出码：1
    Auto-merging 说明.txt
    CONFLICT (content): Merge conflict in 说明.txt
    Automatic merge failed; fix conflicts and then commit the result.
  $ git status --short：
    UU 说明.txt
  说明.txt 里的冲突标记：
    <<<<<<< HEAD
    第一行：main 的改法
    =======
    第一行：分支B 的改法
    >>>>>>> 分支B
    第二行：不变
  $ git merge --abort → 退出码 0，回到合并前的干净状态
  说明.txt 恢复为：'第一行：main 的改法\n第二行：不变\n'

[坑 09] 没配远程仓库就 git push
  $ git push
  退出码：128
    fatal: No configured push destination.
    Either specify the URL from the command-line or configure a remote repository using
    
    ……

[坑 10] 忘写 -m（脚本里没有编辑器，GIT_EDITOR=true）
  $ git commit --allow-empty
  退出码：1
    Aborting commit due to empty commit message.

[坑 11] 切换到不存在的分支
  $ git switch 不存在的分支
  退出码：128
    fatal: invalid reference: 不存在的分支

===== [坑 12] 没提交就切分支：改动会跟着你走（退出码 0，静默） =====
  $ git switch -c 临时分支 → 退出码 0：Switched to a new branch '临时分支'
  $ git status --short：
     M 说明.txt
  结论：Git 允许带着未提交改动切分支，改动被带到临时分支，很容易在错误的分支上提交

============================================================
12 个坑汇总：退出码非 0 的 9 个 ｜ 退出码 0 的「静默坑」3 个
静默坑：坑 06、坑 07、坑 12
已写入 code/报错42.json（12 条）
```

### 代码拆解：12 个坑速查表

| 编号 | 触发命令 | 退出码 | 关键报错 | 原因 | 怎么修 |
|---|---|---|---|---|---|
| 01 | 空目录里 `git status` | 128 | `fatal: not a git repository (or any of the parent directories): .git` | 不在仓库里，向上也找不到 `.git` | `cd` 到仓库；或用 `git -C 仓库路径 ...`；新项目先 `git init -b main` |
| 02 | 没配身份 `git commit` | 128 | `Author identity unknown` / `unable to auto-detect email address` | 没设 `user.name` / `user.email` | `git config user.name "名字"`、`git config user.email "邮箱"`（加 `--global` 全局生效） |
| 03 | 没暂存就 `git commit` | 1 | `nothing to commit, working tree clean` | 暂存区是空的 | 先 `git add 文件`；`git status` 确认有 `A`/`M` 再提交 |
| 04 | `git add 拼错的文件.py` | 128 | `fatal: pathspec '...' did not match any files` | 路径/文件名写错或文件不存在 | `git status --short` 看准确文件名；中文名注意别打成英文标点 |
| 05 | `git restore 不存在的文件.txt` | 1 | `error: pathspec '...' did not match any file(s) known to git` | 仓库里没有这个被跟踪文件 | `git ls-files` 查准确名字；新文件还没跟踪不能用 restore |
| 06 | 已 `add` 后 `git diff` | 0 | （无输出） | `diff` 默认比「工作区 vs 暂存区」，已 `add` 后两边一样 | 用 `git diff --staged` 看暂存区 vs HEAD |
| 07 | 改完没提交就 `git reset --hard HEAD` | 0 | `HEAD is now at ...` | `--hard` 同时重置暂存区与工作区 | 改之前先 `commit` 或 `git stash`；未提交改动 reflog 也救不了 |
| 08 | 两条分支改同一行后 `git merge` | 1 | `CONFLICT (content): Merge conflict in 说明.txt`；`UU 说明.txt` | 同一行两边改得不一样 | 打开文件删掉 `<<<<<<<` / `=======` / `>>>>>>>` 标记、改成想要的内容 → `git add` → `git commit`；想放弃就 `git merge --abort` |
| 09 | 没配远程 `git push` | 128 | `fatal: No configured push destination.` | 仓库没有远程地址 | `git remote add origin <URL>` 再 `git push -u origin main`（远程协作课会讲） |
| 10 | 忘写 `-m` 且没有编辑器 | 1 | `Aborting commit due to empty commit message.` | 脚本环境没有编辑器，提交说明为空 | 永远写 `git commit -m "说明"` |
| 11 | `git switch 不存在的分支` | 128 | `fatal: invalid reference: 不存在的分支` | 分支名拼错或还没建 | `git branch` 看本地分支；`git branch -a` 看全部；要新建加 `-c` |
| 12 | 带着未提交改动 `git switch -c 临时分支` | 0 | `Switched to a new branch '临时分支'` | Git 允许带脏工作区切分支，改动被带过去 | 切分支前先 `git status`；有改动先 `commit` 或 `git stash` |

**坑 08 的冲突文件长这样：**

```text
<<<<<<< HEAD
第一行：main 的改法
=======
第一行：分支B 的改法
>>>>>>> 分支B
第二行：不变
```

- `<<<<<<< HEAD` 到 `=======` 之间是当前分支（main）的内容；
- `=======` 到 `>>>>>>> 分支B` 之间是要合进来的分支内容；
- 手动改成最终想要的那一行，删掉三行标记，再 `git add 说明.txt` → `git commit`；
- 还没想好怎么改：`git merge --abort` 直接回到合并前（脚本里演示了，说明.txt 恢复为 `'第一行：main 的改法\n第二行：不变\n'`）。

### 数学小课堂 9：12 个坑的退出码分布

| 退出码 | 个数 | 坑编号 |
|---|---|---|
| 128（fatal） | 5 | 01、02、04、09、11 |
| 1（一般失败） | 4 | 03、05、08、10 |
| 0（静默坑） | 3 | 06、07、12 |

- 非 0 共 9 个，占 9 ÷ 12 = **75.0%**；
- 静默坑 3 个，占 3 ÷ 12 = **25.0%**；
- 静默坑的共同特征：**退出码 0，屏幕上没有 error / fatal**，但结果已经不对（`diff` 空、改动没了、改动跟到别的分支）。所以脚本里判断「有没有改坏」不能只看退出码，还要看**断言**（站 10 的自检就是干这个的）。

### 英语小课堂 9：报错里的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| fatal | 致命的（命令没执行成功） | `fatal: not a git repository` |
| pathspec | 路径规格（文件路径参数） | `pathspec '...' did not match` |
| identity | 身份 | `Author identity unknown` |
| conflict | 冲突 | `CONFLICT (content)` |
| auto-merging | 自动合并（Git 尝试逐行合） | 冲突前先试 `Auto-merging` |
| abort | 中止 | `git merge --abort` |
| destination | 目的地（远程地址） | `No configured push destination` |
| invalid reference | 无效引用（分支/提交名不存在） | `fatal: invalid reference` |

### 验证点（30 秒）

跑完 `python day42_errors.py`，确认最后三行：`12 个坑汇总：退出码非 0 的 9 个 ｜ 退出码 0 的「静默坑」3 个`、`静默坑：坑 06、坑 07、坑 12`、`已写入 code/报错42.json（12 条）`。

### 小练习（1 分钟）

从 12 个坑里挑 3 个（至少包含 1 个静默坑），各用一句话写下「现象 / 原因 / 修法」，例如：坑 06——现象 `git diff` 没输出；原因：改动已进暂存区；修法：`git diff --staged`。

---

## 第 10 站：自检、作业与报告——`day42_check.py`、`day42_hw.py`、`_hw42_check.py`、`day42_report.py`（约 12 分钟）

### 这一步解决什么问题

前面 9 站跑了一堆脚本，怎么证明「真的都对」而不是「看起来都对」？这一站用三把尺子收口：

1. **自检 `day42_check.py`**：读 4 份 JSON 证据 + 重新问仓库，57 个 True/False 断言，少一条不通过就退出码 1；
2. **作业 `day42_hw.py` + `_hw42_check.py`**：在全新的 `code/作业42/` 仓库里独立做 6 步（A–F），再由复核脚本**不信任作业结果、重新打开仓库**核对 25 项；
3. **报告 `day42_report.py`**：把证据拼成 `报告42.md`（3,349 字符 / 130 行），留一份能存档的实测记录。

### 新增或改动了什么

- 新增 `day42_check.py`、`day42_hw.py`、`code/_hw42_check.py`、`day42_report.py`；
- 产出 `code/作业42/`、`code/作业结果42.json`、`code/报告42.md`。

### 完整可运行代码（逐行中文注释）

#### 1）自检 `day42_check.py`

```python
# -*- coding: utf-8 -*-
"""第 42 课 自检：读 4 份 JSON 证据 + 重新问仓库 57 个问题。

运行：cd code && python day42_check.py
"""
import json
import os

from day42_common import git, 读文件, 本目录, 演示仓库, 标题

工具仓库 = os.path.join(本目录, "git工具42")
报错仓库 = os.path.join(本目录, "git报错42")
作业仓库 = os.path.join(本目录, "作业42")

手算 = json.load(open(os.path.join(本目录, "手算42.json"), encoding="utf-8"))
报错 = json.load(open(os.path.join(本目录, "报错42.json"), encoding="utf-8"))
作业 = json.load(open(os.path.join(本目录, "作业结果42.json"), encoding="utf-8"))
变更日志 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()

分组 = {}
当前组 = [None]

def 组(名):
    当前组[0] = 名
    分组[名] = []

def 查(说明, 条件):
    分组[当前组[0]].append((说明, bool(条件)))

# ---------- A 最小闭环与历史 ----------
组("A")
A日志 = [x for x in git(演示仓库, "log", "--oneline")[1].splitlines() if x.strip()]
A合并 = [x for x in git(演示仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()]
A反向 = [x for x in git(演示仓库, "log", "--grep=^Revert", "--oneline")[1].splitlines() if x.strip()]
A标签 = git(演示仓库, "tag")[1].splitlines()
A时间 = git(演示仓库, "log", "--reverse", "--format=%ci")[1].splitlines()
查("演示仓库存在", os.path.exists(os.path.join(演示仓库, ".git")))
查("提交总数 == 8", len(A日志) == 8)
查("第一次提交是 v1", "v1：作品线基础版" in A日志[-1])
查("最新提交是 chore：把临时笔记移出版本库", "把临时笔记移出版本库" in A日志[0])
查("标签 v1.0 存在", "v1.0" in A标签)
查("标签 v2.0 存在", "v2.0" in A标签)
查("8 = 6 普通 + 1 合并 + 1 反向", len(A日志) - len(A合并) - len(A反向) == 6)
查("提交时间从 09:01 到 09:08", A时间[0][11:16] == "09:01" and A时间[-1][11:16] == "09:08")

# ---------- B diff / restore / revert / reflog ----------
组("B")
B头 = git(演示仓库, "show", "HEAD:作品线.py")[1]
B记录 = git(演示仓库, "reflog", "-n", "20")[1]
查("HEAD 的 作品线.py 含 导出文本 函数", "def 导出文本" in B头)
查("HEAD 的 作品线.py 用 round 保留两位", "平均字数 = round(总字数 / 条数, 2)" in B头)
查("HEAD 的 作品线.py 不含整除错误", "总字数 // 条数" not in B头)
查("历史里有 Revert 提交", len(A反向) == 1)
查("reflog 里有 revert 记录", "revert: Revert" in B记录)
查("reflog 里有 reset: moving to HEAD~1", "reset: moving to HEAD~1" in B记录)
查("工作区干净", git(演示仓库, "status", "--short")[1] == "")
查("分支只剩 main", [x.strip("* ").strip() for x in git(演示仓库, "branch")[1].splitlines() if x.strip()] == ["main"])

# ---------- C 分支与合并 ----------
组("C")
C合并全 = [x for x in git(演示仓库, "log", "--merges", "--format=%H")[1].splitlines() if x.strip()]
C父 = git(演示仓库, "rev-list", "--parents", "-n", "1", C合并全[0])[1].split() if C合并全 else []
C行 = len(B头.splitlines())
查("合并提交只有 1 个", len(C合并全) == 1)
查("合并提交有 2 个父提交", len(C父) == 3)
查("HEAD 的 作品线.py 是 35 行", C行 == 35)
查("v1.0 的 作品线.py 是 24 行", len(git(演示仓库, "show", "v1.0:作品线.py")[1].splitlines()) == 24)
查("v2.0 的 作品线.py 是 29 行", len(git(演示仓库, "show", "v2.0:作品线.py")[1].splitlines()) == 29)
查("feature/导出 分支已删除", "feature/导出" not in git(演示仓库, "branch", "--all")[1])

# ---------- D .gitignore ----------
组("D")
D被管 = git(演示仓库, "ls-files")[1].splitlines()
D忽略 = git(演示仓库, "status", "--ignored", "--short")[1].splitlines()
查(".gitignore 已被跟踪", ".gitignore" in D被管)
查("在管文件恰好 3 个", len(D被管) == 3)
查("在管文件不含 临时笔记.md", "临时笔记.md" not in D被管)
查("临时笔记.md 还在磁盘上", os.path.exists(os.path.join(演示仓库, "临时笔记.md")))
查("运行日志.txt 被忽略", git(演示仓库, "check-ignore", "运行日志.txt", 允许失败=True)[0] == 0)
查("__pycache__ 里的 pyc 被忽略", git(演示仓库, "check-ignore", "__pycache__/作品线.cpython-313.pyc", 允许失败=True)[0] == 0)
查(".venv 里的文件被忽略", git(演示仓库, "check-ignore", ".venv/假依赖.py", 允许失败=True)[0] == 0)
查("status --ignored 列出 4 个忽略项", len([x for x in D忽略 if x.startswith("!!")]) == 4)

# ---------- E Python 工具与变更日志 ----------
组("E")
E日志 = [x for x in git(工具仓库, "log", "--oneline")[1].splitlines() if x.strip()]
E表行 = [x for x in 变更日志.splitlines() if x.startswith("| `")]
查("git工具42 仓库存在", os.path.exists(os.path.join(工具仓库, ".git")))
查("git工具42 有 2 次提交", len(E日志) == 2)
查("变更日志42.md 存在且 579 字符", len(变更日志) == 579)
查("变更日志表格有 8 行提交", len(E表行) == 8)
查("变更日志表头含 指纹/日期/说明/作者", all(k in 变更日志 for k in ("指纹", "日期", "说明", "作者")))
查("变更日志写明 合并 1 次", "其中合并 1 次" in 变更日志)

# ---------- F 手算42.json ----------
组("F")
查("手算42.json 有 20 项", len(手算) == 20)
查("指纹位数 == 40", 手算["指纹位数"]["值"] == 40)
查("总新增行 == 66", 手算["总新增行"]["值"] == 66)
查("总删除行 == 10", 手算["总删除行"]["值"] == 10)
查("净增行 == 56", 手算["净增行"]["值"] == 56)
查("v1 行数 == 24 且 HEAD 行数 == 35", 手算["v1行数"]["值"] == 24 and 手算["HEAD行数"]["值"] == 35)
查("提交数 == 8 且 合并提交 == 1", 手算["提交数"]["值"] == 8 and 手算["合并提交"]["值"] == 1)
查("忽略占比 == 13.2", 手算["忽略占比"]["值"] == 13.2)
查("普通提交 == 6 且 反向提交 == 1", 手算["普通提交"]["值"] == 6 and 手算["反向提交"]["值"] == 1)

# ---------- G 报错42.json ----------
组("G")
G非零 = [x for x in 报错 if x["退出码"] != 0]
G零 = [x for x in 报错 if x["退出码"] == 0]
G表 = {x["编号"]: x for x in 报错}
查("报错42.json 有 12 条", len(报错) == 12)
查("退出码非 0 的有 9 条", len(G非零) == 9)
查("退出码 0 的静默坑有 3 条", len(G零) == 3)
查("坑 01 退出码 128", G表["坑 01"]["退出码"] == 128)
查("坑 02 退出码 128 且首行 Author identity unknown", G表["坑 02"]["退出码"] == 128 and "Author identity unknown" in G表["坑 02"]["首行"])
查("坑 08 退出码 1", G表["坑 08"]["退出码"] == 1)
查("静默坑是 06 / 07 / 12", sorted(x["编号"] for x in G零) == ["坑 06", "坑 07", "坑 12"])

# ---------- H 作业 ----------
组("H")
查("作业42 仓库存在", os.path.exists(os.path.join(作业仓库, ".git")))
查("作业结果 总提交 == 5", 作业["HW42F"]["总提交"] == 5)
查("作业结果 待办行数 == 4", 作业["HW42F"]["待办行数"] == 4)
查("作业结果 恢复后与 v2 一致", 作业["HW42C"]["恢复后与v2一致"] is True)
查("作业结果 合并后有第 4 条", 作业["HW42D"]["合并后有第4条"] is True)

# ---------- 汇总 ----------
总计 = 通过 = 0
for 名 in sorted(分组):
    条们 = 分组[名]
    好 = sum(1 for _, 条件 in 条们 if 条件)
    总计 += len(条们)
    通过 += 好
    print("%s 组：%d / %d" % (名, 好, len(条们)))
    for 说明, 条件 in 条们:
        if not 条件:
            print("  [FAIL] " + 说明)
print("\n自检结果：%d / %d 项通过" % (通过, 总计))
if 通过 != 总计:
    raise SystemExit(1)
```

#### 2）作业 `day42_hw.py`

```python
# -*- coding: utf-8 -*-
"""第 42 课 今日作业：在 code/作业42/ 里独立完成 6 步 Git 操作。

运行：cd code && python day42_hw.py
产出：code/作业42/（你的作业仓库）、code/作业结果42.json
"""
import json
import os

from day42_common import (git, 写文件, 读文件, 重建仓库, 本目录, 标题)

仓库 = os.path.join(本目录, "作业42")
结果 = {}

# ---------- HW42A：建仓库 + 第一次提交 ----------
重建仓库(仓库)
git(仓库, "init", "-b", "main")
git(仓库, "config", "user.name", "学员")
git(仓库, "config", "user.email", "student@example.local")
git(仓库, "config", "core.autocrlf", "false")
git(仓库, "config", "core.quotepath", "false")
V1 = "1. 先看状态再提交\n2. 一次只做一件事\n"
V2 = "1. 先看状态再提交\n2. 一次只做一件事\n3. 提交说明写清楚\n"
写文件(仓库, "待办.txt", V1)
print(git(仓库, "add", "待办.txt")[1] or "git add 待办.txt → 成功")
print(git(仓库, "commit", "-m", "作业 v1：建立待办清单", 时间=1)[1])
结果["HW42A"] = {"第一次提交后提交数": len(git(仓库, "log", "--oneline")[1].splitlines())}
print("HW42A 提交数 =", 结果["HW42A"]["第一次提交后提交数"])

# ---------- HW42B：改文件并提交第二版 ----------
标题("HW42B：给待办加第 3 条，提交 v2")
写文件(仓库, "待办.txt", V2)
git(仓库, "add", "待办.txt")
print(git(仓库, "commit", "-m", "作业 v2：补充第 3 条待办", 时间=2)[1])
结果["HW42B"] = {"第二次提交后提交数": len(git(仓库, "log", "--oneline")[1].splitlines())}
print("HW42B 提交数 =", 结果["HW42B"]["第二次提交后提交数"])

# ---------- HW42C：改坏 → git restore 退回 ----------
标题("HW42C：把第 2 条改成「一次做十件事」，再用 git restore 退回")
坏版 = V2.replace("2. 一次只做一件事", "2. 一次做十件事")
写文件(仓库, "待办.txt", 坏版)
print("改坏后：", git(仓库, "status", "--short")[1])
git(仓库, "restore", "待办.txt")
恢复后 = 读文件(仓库, "待办.txt")
结果["HW42C"] = {"恢复后与v2一致": 恢复后 == V2,
               "恢复后状态": git(仓库, "status", "--short")[1]}
print("恢复后与 v2 一致：", 结果["HW42C"]["恢复后与v2一致"])
print("恢复后状态：", 结果["HW42C"]["恢复后状态"] or "（空=干净）")

# ---------- HW42D：开分支、加第 4 条、切回 main、合并 ----------
标题("HW42D：开分支 feature/加第4条，加一行后切回 main 看差异，再合并")
print(git(仓库, "switch", "-c", "feature/加第4条")[1])
写文件(仓库, "待办.txt", V2 + "4. 做完看 git log\n")
git(仓库, "add", "待办.txt")
print(git(仓库, "commit", "-m", "作业 feature：增加第 4 条待办", 时间=3)[1])
print(git(仓库, "switch", "main")[1])
main有第4条 = "4. 做完看 git log" in 读文件(仓库, "待办.txt")
print("切回 main 后，待办里有第 4 条吗？", main有第4条)
print(git(仓库, "merge", "--no-ff", "feature/加第4条", "-m", "作业 merge：合并 feature/加第4条", 时间=4)[1])
合并后有第4条 = "4. 做完看 git log" in 读文件(仓库, "待办.txt")
print("合并后，待办里有第 4 条吗？", 合并后有第4条)
print(git(仓库, "branch", "-d", "feature/加第4条")[1])
结果["HW42D"] = {"main上有第4条": main有第4条, "合并后有第4条": 合并后有第4条,
               "合并提交数": len([x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()])}

# ---------- HW42E：.gitignore 忽略日志 ----------
标题("HW42E：写 .gitignore 忽略 *.log，提交后确认日志没进仓库")
写文件(仓库, ".gitignore", "*.log\n")
写文件(仓库, "运行日志.log", "2026-12-22 作业运行记录\n")
git(仓库, "add", ".")
print(git(仓库, "status", "--short")[1])
print(git(仓库, "commit", "-m", "作业 chore：忽略日志文件", 时间=5)[1])
忽略退出码 = git(仓库, "check-ignore", "运行日志.log", 允许失败=True)[0]
被管 = git(仓库, "ls-files")[1].splitlines()
结果["HW42E"] = {"忽略生效": 忽略退出码 == 0, "日志进仓库": "运行日志.log" in 被管,
               "被管文件": 被管, "最终状态": git(仓库, "status", "--short")[1]}
print("忽略生效（check-ignore 退出码 0）：", 结果["HW42E"]["忽略生效"])
print("日志进仓库：", 结果["HW42E"]["日志进仓库"], "｜ 被管文件：", "、".join(被管))
print("最终状态：", 结果["HW42E"]["最终状态"] or "（空=干净）")

# ---------- HW42F：手算 4 个数 ----------
标题("HW42F：手算 4 个数（从仓库里量出来）")
总提交 = len(git(仓库, "log", "--oneline")[1].splitlines())
合并数 = len([x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()])
普通数 = 总提交 - 合并数
待办行数 = len(读文件(仓库, "待办.txt").splitlines())
待办提交数 = len([x for x in git(仓库, "log", "--oneline", "--", "待办.txt")[1].splitlines() if x.strip()])
print("总提交 = %d；合并 = %d；普通 = %d - %d = %d" % (总提交, 合并数, 总提交, 合并数, 普通数))
print("待办.txt 行数 = %d；碰过 待办.txt 的提交数 = %d" % (待办行数, 待办提交数))
结果["HW42F"] = {"总提交": 总提交, "合并": 合并数, "普通": 普通数,
               "待办行数": 待办行数, "待办提交数": 待办提交数}

json.dump(结果, open(os.path.join(本目录, "作业结果42.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("\n已写入 code/作业结果42.json")
print("接着运行：python _hw42_check.py")
```

#### 3）作业复核 `_hw42_check.py`

```python
# -*- coding: utf-8 -*-
"""第 42 课 作业复核：不信任作业结果，重新打开仓库逐条核对。

运行：cd code && python _hw42_check.py
"""
import json
import os

from day42_common import git, 读文件, 本目录

仓库 = os.path.join(本目录, "作业42")
结果文件 = os.path.join(本目录, "作业结果42.json")
核对项 = []

def 核对(说明, 条件):
    核对项.append((说明, bool(条件)))
    print("[%s] %s" % ("OK" if 条件 else "FAIL", 说明))

if not os.path.exists(结果文件) or not os.path.exists(os.path.join(仓库, ".git")):
    raise SystemExit("还没跑 day42_hw.py：找不到 作业42 仓库或 作业结果42.json")

结果 = json.load(open(结果文件, encoding="utf-8"))
日志 = [x for x in git(仓库, "log", "--oneline")[1].splitlines() if x.strip()]
合并 = [x for x in git(仓库, "log", "--merges", "--oneline")[1].splitlines() if x.strip()]
待办 = 读文件(仓库, "待办.txt")
待办行 = 待办.splitlines()
被管 = git(仓库, "ls-files")[1].splitlines()
状态 = git(仓库, "status", "--short")[1]
分支 = [x.strip("* ").strip() for x in git(仓库, "branch")[1].splitlines() if x.strip()]
忽略码 = git(仓库, "check-ignore", "运行日志.log", 允许失败=True)[0]
提交消息 = git(仓库, "log", "--format=%s")[1].splitlines()
待办提交 = [x for x in git(仓库, "log", "--oneline", "--", "待办.txt")[1].splitlines() if x.strip()]

核对("作业仓库存在且是 git 仓库", os.path.exists(os.path.join(仓库, ".git")))
核对("提交总数 == 5", len(日志) == 5)
核对("合并提交 == 1", len(合并) == 1)
核对("普通提交 == 4（5 - 1）", len(日志) - len(合并) == 4)
核对("历史里有「作业 v1：建立待办清单」", any("作业 v1：建立待办清单" in x for x in 提交消息))
核对("历史里有「作业 v2：补充第 3 条待办」", any("作业 v2：补充第 3 条待办" in x for x in 提交消息))
核对("历史里有「作业 feature：增加第 4 条待办」", any("作业 feature：增加第 4 条待办" in x for x in 提交消息))
核对("历史里有「作业 chore：忽略日志文件」", any("作业 chore：忽略日志文件" in x for x in 提交消息))
核对("待办.txt 在 HEAD 里有 4 行", len(待办行) == 4)
核对("待办.txt 含第 4 条", "4. 做完看 git log" in 待办)
核对("待办.txt 不含改坏的「一次做十件事」", "一次做十件事" not in 待办)
核对(".gitignore 已被跟踪", ".gitignore" in 被管)
核对(".gitignore 含 *.log 规则", "*.log" in 读文件(仓库, ".gitignore"))
核对("运行日志.log 还在磁盘上", os.path.exists(os.path.join(仓库, "运行日志.log")))
核对("运行日志.log 被忽略（check-ignore 退出码 0）", 忽略码 == 0)
核对("运行日志.log 不在 git ls-files 里", "运行日志.log" not in 被管)
核对("最终工作区干净（status --short 为空）", 状态 == "")
核对("分支只剩 main", 分支 == ["main"])
核对("作业结果 HW42C：恢复后与 v2 一致 == True", 结果["HW42C"]["恢复后与v2一致"] is True)
核对("作业结果 HW42D：切回 main 时没有第 4 条 == False", 结果["HW42D"]["main上有第4条"] is False)
核对("作业结果 HW42D：合并后有第 4 条 == True", 结果["HW42D"]["合并后有第4条"] is True)
核对("作业结果 HW42F：总提交 == 5 且 合并 == 1", 结果["HW42F"]["总提交"] == 5 and 结果["HW42F"]["合并"] == 1)
核对("作业结果 HW42F：普通 == 4", 结果["HW42F"]["普通"] == 4)
核对("作业结果 HW42F：待办行数 == 4", 结果["HW42F"]["待办行数"] == 4)
核对("待办.txt 被 3 次提交碰过（v1 / v2 / feature）", len(待办提交) == 3)

通过 = sum(1 for _, 好 in 核对项 if 好)
print("\n作业复核：%d / %d 项通过" % (通过, len(核对项)))
if 通过 != len(核对项):
    raise SystemExit(1)
```

#### 4）报告 `day42_report.py`

```python
# -*- coding: utf-8 -*-
"""第 42 课 报告生成：把 4 份 JSON 证据 + 仓库实测拼成 报告42.md。

运行：cd code && python day42_report.py
产出：code/报告42.md
"""
import json
import os

from day42_common import git, 本目录, 演示仓库

手算 = json.load(open(os.path.join(本目录, "手算42.json"), encoding="utf-8"))
报错 = json.load(open(os.path.join(本目录, "报错42.json"), encoding="utf-8"))
作业 = json.load(open(os.path.join(本目录, "作业结果42.json"), encoding="utf-8"))
变更日志 = open(os.path.join(本目录, "变更日志42.md"), encoding="utf-8").read()
日志 = [x for x in git(演示仓库, "log", "--oneline", "--decorate")[1].splitlines() if x.strip()]
被管 = git(演示仓库, "ls-files")[1].splitlines()
标签 = git(演示仓库, "tag")[1].splitlines()

行们 = []
行们.append("# 第 42 课实测报告：Git 入门——给作品线装上「时间机器」")
行们.append("")
行们.append("## 一、环境")
行们.append("")
行们.append("- 本机 Python：3.13.14 ｜ Git：2.55.0.windows.3 ｜ 演示仓库：`code/git演示42/`")
行们.append("- 提交身份固定为「学员 <student@example.local>」，提交时间写死为 2026-12-22 09:01~09:08，所以重跑得到同一串指纹")
行们.append("")
行们.append("## 二、演示仓库时间线（8 次提交）")
行们.append("")
行们.append("```text")
行们.extend(日志)
行们.append("```")
行们.append("")
行们.append("- 标签：%s ｜ 在管文件：%s" % ("、".join(标签), "、".join(被管)))
行们.append("")
行们.append("## 三、手算 8 段（来自 手算42.json）")
行们.append("")
行们.append("| 项 | 值 | 说明 |")
行们.append("|---|---|---|")
for 键, 内容 in 手算.items():
    值 = 内容["值"]
    if isinstance(值, dict):
        值 = "；".join("%s=%s" % (k, v) for k, v in 值.items())
    行们.append("| %s | %s | %s |" % (键, 值, 内容["说明"]))
行们.append("")
行们.append("## 四、12 个坑（来自 报错42.json）")
行们.append("")
行们.append("| 编号 | 说明 | 退出码 | 首行 |")
行们.append("|---|---|---|---|")
for 条 in 报错:
    行们.append("| %s | %s | %d | %s |" % (条["编号"], 条["说明"], 条["退出码"], 条["首行"].replace("|", "｜")))
行们.append("")
行们.append("## 五、作业结果（来自 作业结果42.json）")
行们.append("")
行们.append("```json")
行们.append(json.dumps(作业, ensure_ascii=False, indent=2))
行们.append("```")
行们.append("")
行们.append("## 六、变更日志42.md 摘录")
行们.append("")
行们.extend(变更日志.splitlines()[:8])
行们.append("")
行们.append("## 七、一键复跑（在 code/ 目录下按顺序执行）")
行们.append("")
行们.append("```bash")
for 名 in ("day42_loop.py", "day42_diff_restore.py", "day42_history_branch.py", "day42_ignore.py",
           "day42_tool.py", "day42_handcalc.py", "day42_errors.py", "day42_check.py",
           "day42_hw.py", "_hw42_check.py", "day42_report.py"):
    行们.append("python " + 名)
行们.append("```")
行们.append("")
行们.append("自检目标：`自检结果：57 / 57 项通过` ｜ 作业目标：`作业复核：25 / 25 项通过`")

文本 = "\n".join(行们) + "\n"
路径 = os.path.join(本目录, "报告42.md")
with open(路径, "w", encoding="utf-8", newline="\n") as f:
    f.write(文本)
print("已写入 报告42.md：%d 字符 ｜ %d 行" % (len(文本), 文本.count("\n")))
```

### 真实运行输出

#### 自检

```text
A 组：8 / 8
B 组：8 / 8
C 组：6 / 6
D 组：8 / 8
E 组：6 / 6
F 组：9 / 9
G 组：7 / 7
H 组：5 / 5

自检结果：57 / 57 项通过
```

#### 作业

```text
git add 待办.txt → 成功
[main (root-commit) a4205bc] 作业 v1：建立待办清单
 1 file changed, 2 insertions(+)
 create mode 100644 待办.txt
HW42A 提交数 = 1

===== HW42B：给待办加第 3 条，提交 v2 =====
[main fb89615] 作业 v2：补充第 3 条待办
 1 file changed, 1 insertion(+)
HW42B 提交数 = 2

===== HW42C：把第 2 条改成「一次做十件事」，再用 git restore 退回 =====
改坏后：  M 待办.txt
恢复后与 v2 一致： True
恢复后状态： （空=干净）

===== HW42D：开分支 feature/加第4条，加一行后切回 main 看差异，再合并 =====
Switched to a new branch 'feature/加第4条'
[feature/加第4条 e3028d0] 作业 feature：增加第 4 条待办
 1 file changed, 1 insertion(+)
Switched to branch 'main'
切回 main 后，待办里有第 4 条吗？ False
Merge made by the 'ort' strategy.
 待办.txt | 1 +
 1 file changed, 1 insertion(+)
合并后，待办里有第 4 条吗？ True
Deleted branch feature/加第4条 (was e3028d0).

===== HW42E：写 .gitignore 忽略 *.log，提交后确认日志没进仓库 =====
A  .gitignore
[main 67ee1b9] 作业 chore：忽略日志文件
 1 file changed, 1 insertion(+)
 create mode 100644 .gitignore
忽略生效（check-ignore 退出码 0）： True
日志进仓库： False ｜ 被管文件： .gitignore、待办.txt
最终状态： （空=干净）

===== HW42F：手算 4 个数（从仓库里量出来） =====
总提交 = 5；合并 = 1；普通 = 5 - 1 = 4
待办.txt 行数 = 4；碰过 待办.txt 的提交数 = 3

已写入 code/作业结果42.json
接着运行：python _hw42_check.py
```

#### 作业复核

```text
[OK] 作业仓库存在且是 git 仓库
[OK] 提交总数 == 5
[OK] 合并提交 == 1
[OK] 普通提交 == 4（5 - 1）
[OK] 历史里有「作业 v1：建立待办清单」
[OK] 历史里有「作业 v2：补充第 3 条待办」
[OK] 历史里有「作业 feature：增加第 4 条待办」
[OK] 历史里有「作业 chore：忽略日志文件」
[OK] 待办.txt 在 HEAD 里有 4 行
[OK] 待办.txt 含第 4 条
[OK] 待办.txt 不含改坏的「一次做十件事」
[OK] .gitignore 已被跟踪
[OK] .gitignore 含 *.log 规则
[OK] 运行日志.log 还在磁盘上
[OK] 运行日志.log 被忽略（check-ignore 退出码 0）
[OK] 运行日志.log 不在 git ls-files 里
[OK] 最终工作区干净（status --short 为空）
[OK] 分支只剩 main
[OK] 作业结果 HW42C：恢复后与 v2 一致 == True
[OK] 作业结果 HW42D：切回 main 时没有第 4 条 == False
[OK] 作业结果 HW42D：合并后有第 4 条 == True
[OK] 作业结果 HW42F：总提交 == 5 且 合并 == 1
[OK] 作业结果 HW42F：普通 == 4
[OK] 作业结果 HW42F：待办行数 == 4
[OK] 待办.txt 被 3 次提交碰过（v1 / v2 / feature）

作业复核：25 / 25 项通过
```

#### 报告

```text
已写入 报告42.md：3349 字符 ｜ 130 行
```

### 代码拆解

**1）自检的 8 组 57 项怎么分布**

| 组 | 查什么 | 条数 |
|---|---|---|
| A | 演示仓库最小闭环与历史（8 次提交、v1 最新/最早、标签、6+1+1、09:01–09:08） | 8 |
| B | diff / restore / revert / reflog（HEAD 内容、Revert 在历史里、reflog 有 reset 记录、工作区干净、分支只剩 main） | 8 |
| C | 分支与合并（合并提交 1 个、2 个父提交、行数 24/29/35、feature 分支已删） | 6 |
| D | `.gitignore`（3 个在管文件、4 个忽略项、3 条规则命中、临时笔记不在清单但磁盘还在） | 8 |
| E | Python 工具与变更日志（小仓库 2 次提交、日志 579 字符、8 行表格、合并 1 次） | 6 |
| F | `手算42.json`（20 项、关键值 40 / 66 / 10 / 56 / 24 / 35 / 8 / 1 / 13.2 / 6 / 1） | 9 |
| G | `报错42.json`（12 条、9 非 0、3 静默、坑 01/02/08 退出码、静默坑编号） | 7 |
| H | 作业（仓库存在、总提交 5、待办 4 行、恢复一致、合并后有第 4 条） | 5 |
| **合计** | | **57** |

**2）为什么自检读 JSON 而不是重跑所有脚本**

重跑要十几秒、还会重建仓库；读 JSON + 少量 `git` 查询只要不到 1 秒，且不会破坏证据。真正的「重新验证」放在作业复核里：`_hw42_check.py` 不直接相信 `作业结果42.json` 里的布尔值，而是重新执行 `git log`、`git ls-files`、`git check-ignore` 再核对。

**3）作业 6 步（HW42A–F）**

| 编号 | 做什么 | 关键验证 |
|---|---|---|
| HW42A | 建仓库、写 `待办.txt` 两行、提交 v1（`a4205bc`） | 提交数 1 |
| HW42B | 加第 3 条、提交 v2（`fb89615`） | 提交数 2 |
| HW42C | 改坏第 2 条 → `git restore` 退回 | 恢复后与 v2 一致 `True`，状态干净 |
| HW42D | 分支 `feature/加第4条` 加第 4 条（`e3028d0`）→ 切回 main 确认没有 → `merge --no-ff` → 删分支 | 切回时 `False`，合并后 `True`，合并提交 1 个 |
| HW42E | `.gitignore` 写 `*.log`，提交（`67ee1b9`） | `check-ignore` 退出码 0，日志不在 `ls-files` |
| HW42F | 手算 4 个数 | 总提交 5、合并 1、普通 4、待办 4 行、待办被 3 次提交碰过 |

**4）一键复跑（在解压后的目录下按顺序执行，约 15 秒）**

```bash
python day42_loop.py
python day42_diff_restore.py
python day42_revert_reflog.py
python day42_history_branch.py
python day42_ignore.py
python day42_tool.py
python day42_handcalc.py
python day42_errors.py
python day42_check.py
python day42_hw.py
python _hw42_check.py
python day42_report.py
```

也可以单独跑任意一个：每个脚本开头都有 `确保到(...)`，发现仓库状态不对会自动从 `day42_loop.py` 补跑前置步骤。由于提交时间、身份、内容全部固定，**重跑后所有指纹逐字相同**（`54a5bf4`、`e447bfd`、`bd5dfba`、`c7ef025`、`6be9197`、`2bcb080`、`7ed58e8`、`da29085`）。

### 数学小课堂 10：57 项、25 项与通过率

- 自检 57 项 = 8 + 8 + 6 + 8 + 6 + 9 + 7 + 5；通过 57 / 57 = **100.0%**；
- 作业复核 25 项全部 `[OK]` → `作业复核：25 / 25 项通过`；
- 报告 3,349 字符 / 130 行，其中「手算 8 段」表格 20 行、「12 个坑」表格 12 行；
- 全流程 12 条命令，实测总耗时约 15 秒（其中 9 个脚本各重建一次仓库，`git` 本身每次只要几十毫秒）。

### 英语小课堂 10：自检与交付的 8 个词

| 词 | 意思 | 记忆钩子 |
|---|---|---|
| assertion / check | 断言 / 检查 | `查(说明, 条件)` |
| verify | 核实 | `_hw42_check.py` 重新打开仓库核对 |
| evidence | 证据 | `手算42.json`、`报错42.json`、`作业结果42.json` |
| report | 报告 | `报告42.md` |
| pass / fail | 通过 / 失败 | `[OK]` / `[FAIL]` |
| reproducible | 可复现的 | 固定时间与身份，重跑指纹不变 |
| deliverable | 可交付物 | 仓库 + 12 个脚本 + 证据 + 报告 |
| rerun | 复跑 | 一键复跑 12 条命令 |

### 验证点（1 分钟）

依次运行 `python day42_check.py`、`python day42_hw.py`、`python _hw42_check.py`、`python day42_report.py`，确认四行输出：`自检结果：57 / 57 项通过`、`已写入 code/作业结果42.json`、`作业复核：25 / 25 项通过`、`已写入 报告42.md：3349 字符 ｜ 130 行`。

### 小练习（1 分钟）

打开 `code/报告42.md`，找到「12 个坑」表格，数一数退出码是 0 的有几行（应为 3 行：坑 06、坑 07、坑 12）；再打开 `code/变更日志42.md`，看最新一条提交是不是 `da29085`。

---

## 今日作业（按顺序做，约 25 分钟）

1. **跑通主线**（5 分钟）：`cd code` → `python day42_loop.py`，对照课文看到 `[main (root-commit) 54a5bf4]`、`[main e447bfd]`、`working tree clean` 和程序输出 `平均字数：10.40`。
2. **亲手退一次**（4 分钟）：跑 `python day42_diff_restore.py`，在输出里找到 `平均字数：10.00`（改坏）和 `10.40`（restore 回来）两处，各写一句「为什么」。
3. **复现 12 个坑**（3 分钟）：跑 `python day42_errors.py`，从 3 个静默坑（06、07、12）里挑 2 个，写下「现象 / 原因 / 修法」。
4. **合上文件手算**（3 分钟）：在纸上算 16⁷、8 选 2、226 ÷ 1,718、35 − 24，再对照 `python day42_handcalc.py` 的输出。
5. **交作业**（4 分钟）：`python day42_hw.py` → `python _hw42_check.py`，看到 `作业复核：25 / 25 项通过`。
6. **自检**（3 分钟）：`python day42_check.py`，看到 `自检结果：57 / 57 项通过`。
7. **验证「可复现」**（3 分钟）：再跑一遍 `python day42_loop.py` 和 `python day42_history_branch.py`，确认指纹仍是 `54a5bf4`、`e447bfd`、`2bcb080`；然后把 `day42_common.py` 里 `基准时间` 的 `09` 改成 `11` 重跑 `day42_loop.py`，看指纹变了——最后**改回 `09`** 并重跑一次恢复原样。
8. **加分**（3 分钟）：在 `code/git演示42` 里用 `git switch -c 练习/加一行` 开分支，给 `README.md` 加一行自己的话并提交，`git switch main` 后 `git merge --no-ff 练习/加一行`，最后 `git log --oneline --graph` 看合并形状（做完不影响自检？会影响——自检要求恰好 8 次提交，做完后重跑 `python day42_loop.py` 即可恢复演示仓库）。

## 自测（9 题，含报错排查）

**第 1 题（判断）** `git add 作品线.py` 之后，这个文件就已经安全存进仓库历史了，就算现在把工作区文件删掉也能从 `git log` 里找回来。对还是错？

<details>
<summary>答案</summary>
错。`git add` 只是把文件当时的内容放进**暂存区**（下一张快照的清单），还没有产生任何提交；此时删掉文件或 `git restore` 掉，内容就没了。必须 `git commit` 之后才进历史。
</details>

**第 2 题（填空）** 提交指纹是 40 位十六进制，等于___个二进制位；`git log --oneline` 显示的 7 位短指纹有___种取值（约 2.68 亿）；本课演示仓库 v1 的短指纹是___。

<details>
<summary>答案</summary>
160 位（40 × 4）；16⁷ = 268,435,456 种；`54a5bf4`。
</details>

**第 3 题（选择）** 你刚把 `作品线.py` 改坏了，**还没有 `git add`**，想丢弃这次修改回到上次提交的样子，应该用哪条命令？
A. `git restore 作品线.py`　B. `git restore --staged 作品线.py`　C. `git reset --hard HEAD~1`　D. `git revert HEAD`

<details>
<summary>答案</summary>
A。改动还没暂存，`git restore 文件` 从暂存区把内容抄回工作区即可。B 只撤出暂存区、不改工作区（这里暂存区本来就是干净的，等于没做事）；C 会把分支指针往回挪一格，把上一次**提交**也撤掉；D 是给已经提交的版本做反向提交。
</details>

**第 4 题（报错排查）** 同事说：「我明明改了 `作品线.py`，`git status --short` 也显示 `M  作品线.py`，但 `git diff` 什么也没输出，是不是 Git 坏了？」问题在哪？该用什么命令看改动？

<details>
<summary>答案</summary>
Git 没坏。`git diff` 默认比较「工作区 vs 暂存区」；`M  作品线.py` 的 `M` 在第一列，说明改动**已经进了暂存区**，工作区和暂存区内容一样，所以 `diff` 为空（坑 06）。用 `git diff --staged` 看「暂存区 vs 上一次提交」的差异。
</details>

**第 5 题（报错排查）** 运行 `git status` 报 `fatal: not a git repository (or any of the parent directories): .git`，退出码 128。最可能的原因是什么？写出两种修法。

<details>
<summary>答案</summary>
当前目录不在任何 Git 仓库里（向上逐级找也没找到 `.git`），例如在 `code/` 根目录而不是 `code/git演示42/` 里运行（坑 01）。修法：① `cd` 进仓库目录再执行；② 用 `git -C 仓库路径 status`；如果是新项目，先 `git init -b main` 建仓库。
</details>

**第 6 题（报错排查）** 在一台新电脑上 `git init` 后第一次 `git commit -m "init"` 报 `Author identity unknown ... fatal: unable to auto-detect email address`，退出码 128。为什么？怎么修？

<details>
<summary>答案</summary>
Git 每次提交都要记录作者名和邮箱，新电脑没配过身份（坑 02）。修法：`git config --global user.name "你的名字"` 和 `git config --global user.email "你的邮箱"`；只想对当前仓库生效就去掉 `--global`。
</details>

**第 7 题（概念）** `git revert HEAD` 和 `git reset --hard HEAD~1` 都能让代码「回到上一版」，两者有什么区别？什么场景该用哪个？

<details>
<summary>答案</summary>
`revert` 是**新增一条反向提交**来抵消 HEAD 的改动，旧提交仍留在历史里，不改写历史，适合已经推送/分享给别人的提交；`reset --hard HEAD~1` 是**把分支指针往回挪一格**，HEAD 那次提交从分支历史里消失，并且会丢掉未提交的改动、不警告，只适合本地还没分享的提交。reset 误操作后可以用 `git reflog` 找到旧位置再 `reset --hard HEAD@{1}` 捞回（未提交的改动救不回来）。
</details>

**第 8 题（计算）** 演示仓库 8 次提交合计 `+66 -10`：净增多少行？平均每次提交净增多少行？`作品线.py` 从 v1 的 24 行到合并后的 35 行，增幅约百分之几？

<details>
<summary>答案</summary>
净增 66 − 10 = 56 行；平均 56 ÷ 8 = 7 行/次；增幅 (35 − 24) ÷ 24 = 11 ÷ 24 ≈ 45.8%。
</details>

**第 9 题（报错排查 + 概念）** 你把 `临时笔记.md` 提交过一次，后来把它写进 `.gitignore`，但 `git status` 里它仍然被 Git 管着，改了照样显示 ` M`。为什么？怎么把它移出版本库又保留本地文件？

<details>
<summary>答案</summary>
`.gitignore` 只对**未跟踪**文件生效；已经提交过的文件已被 Git 跟踪，规则管不住它。正确做法：`git rm --cached 临时笔记.md`（只从索引/版本库移除，磁盘文件保留）→ `git commit -m "移出临时笔记"`。之后它才会被 `.gitignore` 忽略（本课站 6 第 8–9 步实测：`本地文件还在吗？ True`）。
</details>

## 本课图解

- 文件：`第42课_Git入门_图解.excalidraw`、`第42课_Git入门_图解.png`、`第42课_Git入门_图解.jpg`
- 视觉论点：**Git 不是备份，而是给文件夹装了一台带指纹的时间机器**——工作区 → 暂存区 → 仓库三层抽屉，`git add` 放上打包台、`git commit` 封箱入柜并生成 40 位指纹；改坏了 `git restore` 退回，提交错了 `git revert` 反向抵消，指针挪错了 `git reflog` 捞回；分支是平行时间线，`.gitignore` 守住仓库入口，Python 用 `subprocess` 就能开这辆车。
- 图中证据全部来自本课真实运行：`54a5bf4` / `e447bfd` / `bd5dfba` / `c7ef025` / `6be9197` / `2bcb080` / `7ed58e8` / `da29085`，`git log --oneline --graph` 的真实输出，`+66 -10`、`36.8 KB`、`13.2%`、`57 / 57`、`25 / 25`。

## 本课文件清单（`code/` 目录）

| 文件 | 作用 |
|---|---|
| `day42_common.py` | 公共底座：git 子进程封装、固定时间与身份、演示仓库准备 |
| `day42_loop.py` | 站 2：最小闭环（init / status / add / commit / log） |
| `day42_diff_restore.py` | 站 3：diff / restore / restore --staged |
| `day42_revert_reflog.py` | 站 4：revert / reset --hard / reflog |
| `day42_history_branch.py` | 站 5：show / tag / checkout 旧文件 / switch / merge |
| `day42_ignore.py` | 站 6：.gitignore / check-ignore / rm --cached |
| `day42_tool.py` | 站 7：`Git仓库` 类 + 生成 `变更日志42.md` |
| `day42_handcalc.py` | 站 8：手算 8 段 → `手算42.json` |
| `day42_errors.py` | 站 9：12 个坑 → `报错42.json` |
| `day42_check.py` | 站 10：57 项自检 |
| `day42_hw.py` / `_hw42_check.py` | 站 10：作业仓库 `作业42/` 与 25 项复核 |
| `day42_report.py` | 站 10：生成 `报告42.md` |
| `git演示42/` | 演示仓库（8 次提交，3 个在管文件） |
| `git工具42/` | 封装类的小仓库（2 次提交） |
| `git报错42/`、`git报错42_无身份/`、`git报错42_空目录/` | 报错现场用的仓库与空目录 |
| `作业42/` | 作业仓库（5 次提交） |
| `手算42.json`、`报错42.json`、`作业结果42.json`、`变更日志42.md`、`报告42.md` | 证据与产物 |

## 下一站预告

本课完成的是「本地 Git 时间机器」：`init / status / add / commit / log / diff / restore / revert / reset / reflog / show / tag / checkout / switch / merge / .gitignore`，以及用 Python 封装。下一站主题以 `编程/Python/进度/progress_tech.md` 的「下一站」为准（届时读取），预计沿 Git 往下走「远程仓库与协作」或把版本管理接回作品线。

## 掌握情况自检清单

- [ ] 能画出「工作区 → 暂存区 → 仓库」三层，并说出 `add` 与 `commit` 各做什么
- [ ] 能读懂 `git status --short` 的 `??`、`A `、` M`、`M `、`UU`、`D `、`!!`
- [ ] 能说出 `git diff`、`git diff --staged`、`git diff v1.0 v2.0` 各比的是谁和谁
- [ ] 能说出 `git restore 文件`、`git restore --staged 文件`、`git restore --staged --worktree 文件` 的区别
- [ ] 能说出 `revert` 与 `reset --hard` 的区别，以及 `HEAD~1` 与 `HEAD@{1}` 的区别
- [ ] 知道 `git reflog` 能捞回 reset 丢的提交，但救不了未提交的改动
- [ ] 能说出分支是什么（可移动指针）、`--no-ff` 合并留下什么（两个父提交的合并提交）
- [ ] 能说出 `.gitignore` 只对未跟踪文件生效，已跟踪文件要用 `git rm --cached`
- [ ] 能复述 3 个静默坑：坑 06（diff 空）、坑 07（reset --hard 吞改动）、坑 12（带脏工作区切分支）
- [ ] 能独立写出 `Git仓库` 类的 `状态()` / `提交()` / `历史()` 三个方法
- [ ] 能合上文件手算：16⁷、8 选 2、226 ÷ 1,718、35 − 24、56 ÷ 8
- [ ] 跑通过 `day42_check.py`（57 / 57）与 `day42_hw.py` + `_hw42_check.py`（25 / 25）
- [ ] 知道本课所有提交指纹可复现（`54a5bf4`、`e447bfd`、`bd5dfba`、`c7ef025`、`6be9197`、`2bcb080`、`7ed58e8`、`da29085`）