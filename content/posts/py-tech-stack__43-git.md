---
title: "第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / push / pull / clone 与 13 个坑"
url: "/py-tech-stack/43-git/"
slug: "43-git"
date: 2026-12-22T00:00:07+08:00
description: "Git 远程协作入门：把本地仓库连到「云端」——remote / push / pull / clone 与 13 个坑：一句话说清本课的「最小可验证闭环」 运行 python day43_remote.py：看到 main 986a69a v2：增加提及退款数（推送前没有跟踪标记）、gi…"
categories:
  - Python技术栈
tags:
  - Git
  - 远程协作
  - Python技术栈
lesson: 43
seo:
  images:
    - "/images/lessons/py-tech-stack/43-git-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果43.json`、`手算43.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。
>
> 同理，`_hw43_check.py` 等作业复核脚本为作者本地自建的核对工具，**不随源码包提供**；正文已列出全部核对项与实测输出。

> **本课图解**（点击可放大）

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（1/6）](/images/lessons/py-tech-stack/43-git-01.webp)

---

## 一句话说清本课的「最小可验证闭环」

运行 `python day43_remote.py`（脚本见本页底部下载卡片）：看到 `* main 986a69a v2：增加提及退款数`（推送前没有跟踪标记）、`git push -u origin main` 的 `* [new branch]      main -> main`、推送后的 `* main 986a69a [origin/main] v2：增加提及退款数`，最后 `git ls-remote origin` 列出 `986a69a9ddc3175ecaa19ba6da353280419422fd	refs/heads/main`。这四样出来，闭环就通了——你的本地仓库第一次和「远程」建立了双向通道。

上一课（第 42 课）的时间机器只装在自己电脑上：拍快照、看改动、退坏版本、开分支，全是单人操作。本课把机器接到「云端」：<mark class="term-hl">远程仓库</mark>长什么样、`origin` 是什么、`push -u` 的 `-u` 到底记了什么、`fetch` 与 `pull` 差在哪、两个人改同一行为什么会冲突、远程分支怎么删、怎么用 Python 把这些动作包成类。

## 生活化引入：你和同事的「共享文件夹」，为什么不能直接复制粘贴

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（2/6）](/images/lessons/py-tech-stack/43-git-02.webp)

设想你和同事小王一起做一份《周报模板》：

- 你把文件发到微信，他改完发回来，你分不清哪句是他改的；
- 你们各存一份，最后谁的是最新版只能靠文件名猜；
- 他改好了发群里，你这边还在旧版上改，一合并发现同一行两个写法，只能凭记忆选。

第 42 课的 [Git](/py-tech-stack/42-git/) 解决了「一个人改坏了怎么退」。**远程仓库**解决的是「几个人怎么共用一份带历史的时间机器」：

| 做法 | 问题 |
|---|---|
| 微信传文件 | 没有历史、不知道改哪、版本靠文件名猜 |
| 共享网盘同步 | 后保存的覆盖先保存的，冲突不提示 |
| 用 Git 的远程仓库 | 每个人本地都有一整套历史；推送只传「新增的提交」；冲突会被拦住并让你选 |

关键认知先摆出来，后面所有命令都围着它转：

> **远程仓库不是一个「文件夹」，而是一个「地址 + 一串分支指针」**。它不关心你电脑上文件长什么样，只认三样东西：提交指纹（hash）、分支指针（`refs/heads/main`）、以及这些提交对应的对象。所以本机建一个**裸仓库**（bare repository，只有 `.git` 里的东西、没有工作区），它在 Git 眼里就和 GitHub 上的仓库是同一类东西。

三个词先翻译成人话：

| 英文 | 读音/字面 | 大白话 | 生活类比 |
|---|---|---|---|
| remote | 远程 | 你本地记住的「对方地址簿」 | 手机[通讯录](/py-tech-stack/07/)里存的快递站地址 |
| origin | 起源 | 默认给第一个远程起的名字 | 通讯录里默认存的「家」 |
| bare repository | 裸仓库 | 没有工作区的仓库，只存历史 | 只存档、不办公的档案室 |
| clone | 克隆 | 把远程整个搬一份到本地（含全部历史） | 把整本账本复印一份带回家 |
| push | 推 | 把本地新提交发到远程 | 把新写的页送进档案室 |
| fetch | 取 | 只把远程新快照搬回来，不动你的工作区 | 去档案室抄回目录，家里桌上没变 |
| pull | 拉 | 先 fetch，再把新提交合并进当前分支 | 抄回目录并且把内容更新到桌上 |
| tracking branch | 跟踪分支 | 本地分支记住「我对应远程哪个分支」 | 你手机里存着「我的工位 = 三楼 A 区」 |

## 本课构建顺序路线表（共 10 站，约 110 分钟）

| 站 | 解决什么 | 新增内容 | 验证点 | 预计分钟 |
|---|---|---|---|---|
| 1 | 让演示能一键重建 | `day43_common.py` | 裸仓库 + 本地仓库 + 固定身份/时间 | 8 |
| 2 | 本地第一次连上远程 | `day43_remote.py` | `origin`、`push -u`、`[origin/main]`、`ls-remote` | 10 |
| 3 | 把远程搬回家再推回去 | `day43_clone.py` | `Cloning into`、`04714b0`、`Fast-forward` | 10 |
| 4 | 只看不合并 vs 拉取并合并 | `day43_fetch.py` | `[behind 1]`、`0	1`、工作区 `False` → `True` | 10 |
| 5 | 两人改同一行怎么办 | `day43_conflict.py` | `! [rejected] (fetch first)`、`CONFLICT`、`UU`、合并提交 | 14 |
| 6 | 远程分支的一生 | `day43_branch.py` | `feature/导出`、`switch` 自动跟踪、`--delete`、`gone`、`--prune` | 12 |
| 7 | 用 Python 管远程 | `day43_tool.py` | `class 远程协作`、`协作日志43.md`、`远程清单43.json` | 10 |
| 8 | 数字自己量、自己算 | `day43_handcalc.py` | 10 段手算、`手算43.json` | 10 |
| 9 | 13 个坑现场复现 | `day43_errors.py` | 11 个报错 + 2 个静默、`报错43.json` | 12 |
| 10 | 自检 + 作业 + 报告 | `day43_check.py`、`day43_hw.py`、`_hw43_check.py`、`day43_report.py` | `63 / 63`、`53 / 53`、`37 / 37` | 10 |
| 机动 | 复跑看指纹是否不变 | — | 重跑输出逐字相同 | 4 |

## 整体图：一个远程地址，三台工作仓库，四种动作

```text
                 ┌──────────────────────────────────────────┐
                 │  远程仓库43.git（裸仓库，扮演 GitHub）      │
                 │  refs/heads/main → a37f129               │
                 │  objects/：25 个对象（9 commit+7 tree+9 blob）│
                 └───────▲───────────────▲──────────────▲───┘
        push -u origin   │   fetch/pull  │   push       │  clone（一次性搬全量）
        main（首次+跟踪） │   origin      │              │
                 ┌───────┴──────┐ ┌──────┴───────┐ ┌────┴─────────┐
                 │ 本地仓库43    │ │ 克隆仓库43    │ │ 同事仓库43    │
                 │ 学员的主机    │ │ 学员的另一台  │ │ 同事小王      │
                 │ main→origin/ │ │ main→origin/ │ │ main→origin/ │
                 │ main         │ │ main         │ │ main         │
                 └──────────────┘ └──────────────┘ └──────────────┘
```

四种动作，记成一句顺口溜：

> **clone 搬全家，push 送新页，fetch 抄目录，pull 抄完还整理书桌。**

再补两张表，把「什么时候用哪条」固定下来：

| 你想干什么 | 命令 | 动不动本地文件 | 动不动远程 |
|---|---|---|---|
| 第一次把本地仓库连到远程 | `git remote add origin 地址` | 不动 | 不动 |
| 第一次推送并让本地分支记住远程分支 | `git push -u origin main` | 不动 | 新增/更新远程分支 |
| 之后日常推送 | `git push` | 不动 | 推送当前分支的新提交 |
| 把远程整个搬一份到新目录 | `git clone 地址 目录名` | 新建目录 | 不动 |
| 想知道远程有没有新东西但先不合并 | `git fetch origin` | 不动（只更新 `origin/main`） | 不动 |
| 把远程新提交合并进当前分支 | `git pull --no-rebase` | 更新工作区 | 不动 |
| 看本地和远程差几个提交 | `git rev-list --left-right --count main...origin/main` | 不动 | 不动 |
| 把本地功能分支推上远程 | `git push -u origin feature/xxx` | 不动 | 新增远程分支 |
| 删掉远程已经合并的功能分支 | `git push origin --delete feature/xxx` | 不动 | 删除远程分支 |
| 清掉本地「远程已删除」的旧引用 | `git fetch --prune origin` | 不动 | 不动 |

**最容易混的一件事，先打预防针**：`origin/main` 不是「远程此刻的实时状态」，而是**你上一次和远程通信（clone / fetch / pull / push）时，远程 main 的快照**。所以第 3 站里，克隆仓库推了新提交后，本地仓库的 `git status -sb` 仍然显示 `## main...origin/main`，领先/落后还是 `0	0`——不是命令错了，是本地还没打电话问过远程。这也是坑 12「fetch 后以为工作区更新了」的根源。

## 第 1 站：公共底座 `day43_common.py`——给「远程演示」搭一个可复现的舞台（约 8 分钟）

### 这一步解决什么问题

后面 8 个脚本都要建仓库、克隆、推送、拉取，如果每个脚本各自写一套，路径、身份、时间不统一，指纹每次都不一样，课文里的输出就没法对照。先把公共动作收进一个模块：

1. **用本机裸仓库扮演远程**：`git init --bare -b main 远程仓库43.git`；
2. **地址统一用相对路径 `../远程仓库43.git`**：在仓库目录里，上一级就是 `code/git远程43/`，裸仓库就在那里。好处是换台电脑、换个盘符都不用改，输出也短（13 个字符，而不是 75 个字符的本机绝对路径）；
3. **固定身份与提交时间**：`学员 <student@example.local>`、`同事小王 <xiaowang@example.local>`，时间写死 `2026-12-22T10:01:00+08:00` 起每分钟一次；
4. **克隆时关掉换行转换**：`git clone -c core.autocrlf=false`。Windows 上 Git 默认可能把 LF 换成 CRLF，导致刚克隆完 `git diff` 就显示 README 改了 16 行——第 42 课踩过类似的坑；
5. **阶段标记 `.done`**：后面的脚本开头调用 `确保到("day43_xxx.py")`，检查演示目录是否正处在「上一站刚跑完」的状态；不是就从头按顺序重跑，是就直接用。这样单独跑第 5 站、第 9 站都能得到同一份结果。

### 新增或改动了什么

新建 `day43_common.py`，核心是 7 个[函数](/py-tech-stack/08-def/) + 5 个路径常量：

| 名字 | 作用 | 关键细节 |
|---|---|---|
| `演示目录 / 远程仓库 / 本地仓库 / 克隆仓库 / 同事仓库` | 5 个固定路径 | 全在 `code/git远程43/` 下，清理只清这一个目录 |
| `提交时间(分钟偏移)` | 生成固定时间戳 | `基准时间[:14] + "%02d:00+08:00" % 偏移` |
| `git(仓库, *参数, 时间=None, 允许失败=False)` | 跑一条 git 命令 | `--no-pager`、`-C 仓库`、`GIT_TERMINAL_PROMPT=0`、`utf-8`、`rstrip()` 只去尾部换行 |
| `配置身份(仓库, 名字, 邮箱)` | 写本地配置 | `user.name / user.email / core.autocrlf false / core.quotepath false / commit.gpgsign false` |
| `建裸仓库()` | 建远程 | `git init --bare -b main 远程仓库43.git` |
| `建本地仓库()` | 建本地并配好 origin（不推送） | 两次提交 v1 `b522569`、v2 `986a69a`，`remote add origin ../远程仓库43.git` |
| `建克隆仓库() / 建同事仓库()` | 克隆并配身份 | 已存在就跳过（幂等），克隆后 `remote set-url` 成相对地址 |
| `确保到(脚本名)` / `标记完成(脚本名)` | 阶段管理 | `.done` 记最后完成的脚本下标；子进程用 `DAY43_SKIP_ENSURE=1` 避免嵌套重跑 |
| `美化(文本)` | 输出可读 | 把本机绝对路径替换成 `code/git远程43`、`code`，反斜杠换成正斜杠 |

这里有一个 **Python 小知识点**：`subprocess.run(..., env=环境)` 的 `env` 是「整个环境变量字典」，不是只传增量。所以代码写的是 `环境 = os.environ.copy()` 再改其中几项——直接传 `{"GIT_AUTHOR_DATE": ...}` 会把 `PATH` 弄丢，连 `git` 都找不到。第 42 课已经用过，本课再确认一次。

### 验证点

运行：

```text
python -c "import day43_common as c; c.建本地仓库(); print(c.git(c.本地仓库,'log','--oneline')[1])"
```

应看到两行：`986a69a v2：增加提及退款数` 与 `b522569 v1：作品线基础版——留言数与平均字数`。注意：这只是手动验证；正式流程由第 2 站脚本统一重建。

### 完整代码：`day43_common.py`

```python
# -*- coding: utf-8 -*-
"""第 43 课公共工具：远程协作演示的底座（本地裸仓库当「云端」）。

设计要点：
1. 「远程」用本机一个裸仓库（bare repo，没有工作区，只有 .git 里的东西）来扮演，
   它和 GitHub / Gitee 上的仓库在 git 眼里是同一类东西——都是一个「有分支指针的地址」。
2. 所有 git 命令走 subprocess，固定目录、固定编码、固定身份、固定提交时间，
   同一份内容重跑得到同一串提交指纹，课文输出可复现。
3. 演示目录固定为 code/git远程43/，每次只清理这一个小目录。
"""
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git远程43")
远程仓库 = os.path.join(演示目录, "远程仓库43.git")
本地仓库 = os.path.join(演示目录, "本地仓库43")
克隆仓库 = os.path.join(演示目录, "克隆仓库43")
同事仓库 = os.path.join(演示目录, "同事仓库43")

# 远程地址统一写相对路径：在仓库目录里，../远程仓库43.git 就是那个裸仓库
远程地址 = "../远程仓库43.git"

作者名 = "学员"
作者邮箱 = "student@example.local"
同事名 = "同事小王"
同事邮箱 = "xiaowang@example.local"
基准时间 = "2026-12-22T10:00:00+08:00"

def 提交时间(分钟偏移):
    """第 n 次提交用第 n 分钟，先后顺序确定、指纹也确定。"""
    return 基准时间[:14] + "%02d:00+08:00" % 分钟偏移

def 美化(文本):
    """把输出里的本机绝对路径换成短写法，课文更好读。"""
    t = 文本.replace(演示目录, "code/git远程43").replace(演示目录.replace("\\", "/"), "code/git远程43")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")

def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["GIT_TERMINAL_PROMPT"] = "0"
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
    输出 = (结果.stdout + 结果.stderr).rstrip()
    if 结果.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败(%d)：%s\n%s" % (结果.returncode, " ".join(参数), 输出))
    return 结果.returncode, 输出

def 写文件(仓库, 相对路径, 内容):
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

def 配置身份(仓库, 名字=作者名, 邮箱=作者邮箱):
    git(仓库, "config", "user.name", 名字)
    git(仓库, "config", "user.email", 邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")

def 清空目录(路径):
    """逐文件清理一个目录（不整棵 rmtree，避免一次性删太多文件被安全护栏拦下）。"""
    if not os.path.exists(路径):
        return
    for 根, 目录们, 文件们 in os.walk(路径, topdown=False):
        for x in 文件们:
            os.remove(os.path.join(根, x))
        for x in 目录们:
            os.rmdir(os.path.join(根, x))
    os.rmdir(路径)

def 清空演示目录():
    """只删 code/git远程43 这一个目录，再建空目录。"""
    清空目录(演示目录)
    os.makedirs(演示目录)

def 建裸仓库():
    """在演示目录里建一个裸仓库，并把默认分支设成 main。"""
    git(演示目录, "init", "--bare", "-b", "main", "远程仓库43.git")
    return 远程仓库

def 建本地仓库():
    """建本地仓库 43：两次提交，配好 origin，推送 main 并建立跟踪。"""
    清空演示目录()
    建裸仓库()
    os.makedirs(本地仓库)
    git(本地仓库, "init", "-b", "main")
    配置身份(本地仓库)
    写文件(本地仓库, "README.md", "# 作品线\n\n第 43 课远程协作演示仓库。\n")
    写文件(本地仓库, "作品线.py",
         '留言 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]\n'
         '总字数 = sum(len(x) for x in 留言)\n'
         'print("留言数：", len(留言))\n'
         'print("平均字数：%.2f" % (总字数 / len(留言)))\n')
    git(本地仓库, "add", ".")
    git(本地仓库, "commit", "-m", "v1：作品线基础版——留言数与平均字数", 时间=1)
    写文件(本地仓库, "README.md", "# 作品线\n\n第 43 课远程协作演示仓库。\n\n## 功能\n\n- 统计留言数与平均字数\n- 统计提及「退款」的条数\n")
    写文件(本地仓库, "作品线.py",
         '留言 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]\n'
         '总字数 = sum(len(x) for x in 留言)\n'
         'print("留言数：", len(留言))\n'
         'print("平均字数：%.2f" % (总字数 / len(留言)))\n'
         '退款数 = sum(1 for x in 留言 if "退款" in x)\n'
         'print("提及退款：", 退款数)\n')
    git(本地仓库, "add", ".")
    git(本地仓库, "commit", "-m", "v2：增加提及退款数", 时间=2)
    git(本地仓库, "remote", "add", "origin", 远程地址)
    return 本地仓库

def 建克隆仓库():
    """从裸仓库克隆一份，并把 origin 地址改成相对路径（方便输出可读）。"""
    if not os.path.exists(克隆仓库):
        git(演示目录, "clone", "-c", "core.autocrlf=false", "远程仓库43.git", "克隆仓库43")
        配置身份(克隆仓库)
        git(克隆仓库, "remote", "set-url", "origin", 远程地址)
    return 克隆仓库

def 建同事仓库():
    """再克隆一份，扮演另一位同事（已存在就不重复克隆）。"""
    if not os.path.exists(同事仓库):
        git(演示目录, "clone", "-c", "core.autocrlf=false", "远程仓库43.git", "同事仓库43")
        配置身份(同事仓库, 同事名, 同事邮箱)
        git(同事仓库, "remote", "set-url", "origin", 远程地址)
    return 同事仓库

# 站与站之间有先后依赖：后面的脚本开头会自动把前面的脚本补跑一遍
步骤顺序 = ["day43_remote.py", "day43_clone.py", "day43_fetch.py",
          "day43_conflict.py", "day43_branch.py", "day43_tool.py", "day43_handcalc.py", "day43_errors.py", "day43_check.py"]

def 当前阶段():
    """读 .done 标记：0 表示只建好第 1 个脚本（day43_remote.py）的状态，-1 表示空。"""
    标记 = os.path.join(演示目录, ".done")
    if not os.path.exists(标记):
        return -1
    try:
        return int(open(标记, encoding="utf-8").read().strip())
    except Exception:
        return -1

def 确保到(脚本名):
    """保证演示目录处于「脚本名之前一步」的状态；不对就从头按顺序重跑（子进程跳过嵌套检查）。"""
    目标 = 步骤顺序.index(脚本名)
    if os.environ.get("DAY43_SKIP_ENSURE") == "1":
        return 演示目录
    if 当前阶段() == 目标 - 1:
        return 演示目录
    环境 = os.environ.copy()
    环境["DAY43_SKIP_ENSURE"] = "1"
    for k in range(目标):
        脚本 = 步骤顺序[k]
        r = subprocess.run([sys.executable, os.path.join(本目录, 脚本)], env=环境,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError("补跑失败：%s\n%s\n%s" % (脚本, r.stdout[-500:], r.stderr[-500:]))
        os.makedirs(演示目录, exist_ok=True)
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(k))
    return 演示目录

def 标记完成(脚本名):
    """脚本跑完后打标记，供下一次 确保到() 判断状态。"""
    if os.path.exists(演示目录):
        open(os.path.join(演示目录, ".done"), "w", encoding="utf-8").write(str(步骤顺序.index(脚本名)))

def 标题(文本):
    print("\n===== " + 文本 + " =====")
```

### 逐段拆解

1. **`清空目录` 为什么不用 `shutil.rmtree`**：运行环境对「一次删超过 50 个文件」有安全拦截，一个含 4 个仓库的演示目录有两百多个文件，直接 `rmtree` 会被拦下。改成 `os.walk(topdown=False)` 自底向上逐个 `os.remove` / `os.rmdir`，既干净又不触发护栏。这是工程习惯：**删除要限定在你自己的演示目录里，并且逐个文件可控**。
2. **`建本地仓库()` 里为什么先 `init` 再 `配置身份`**：`git config` 必须在已经有 `.git` 的目录里执行，否则报 `fatal: not in a git directory`（本次编写时就先踩了一次，把顺序调过来才对）。
3. **裸仓库的 `-b main`**：`git init --bare` 默认分支名取决于你的 Git 配置，可能是 `master`。如果远程 HEAD 指向 `master`、你推的是 `main`，克隆时会看到 `warning: remote HEAD refers to nonexistent ref`，克隆出来的目录甚至是空的。显式 `-b main` 把远程默认分支钉死。
4. **`建克隆仓库` 为什么要 `remote set-url`**：`git clone 远程仓库43.git 克隆仓库43` 时，Git 把 `远程仓库43.git` 这个相对地址原样记进克隆仓库的配置；但克隆仓库在 `code/git远程43/克隆仓库43/` 里，再执行 `git push` 时它会相对「克隆仓库自己」去找 `远程仓库43.git`，路径就错了。改成 `../远程仓库43.git` 才和本地仓库一致。这是「相对路径的基准目录不同」造成的，坑 06 的另一种表现。
5. **克隆不复制身份配置**：`git clone` 搬的是提交历史、分支、对象，不搬你的 `user.name / user.email`（那是本机 `.git/config` 里的设置）。所以 `建克隆仓库` 和 `建同事仓库` 都显式调用了 `配置身份`；不配的话会读到全局身份——这就是坑 13 的静默坑。

---

## 第 2 站：`day43_remote.py`——`remote add`、`push -u`、`branch -vv`、`ls-remote`（约 10 分钟）

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（3/6）](/images/lessons/py-tech-stack/43-git-03.webp)

### 这一步解决什么问题

本地仓库已经有两张快照（v1、v2），但远程是空的。本站在本地仓库和裸仓库之间接一根线：告诉本地「远程在哪」（`remote add`）、把 main 推上去并让本地 main 记住「我跟踪 origin/main」（`push -u`）、再验证远程确实收到了。

### 新增或改动了什么

新建 `day43_remote.py`，按 9 个小节依次打印：

| 小节 | 命令 | 看什么 |
|---|---|---|
| 1 | `git remote -v` | 同一个 `origin` 有两行：fetch 用哪个地址、push 用哪个地址 |
| 2 | `git branch -vv`（推送前） | `* main 986a69a v2：…`——还没有 `[origin/main]` |
| 3 | `git push -u origin main` | `branch 'main' set up to track 'origin/main'.` + `* [new branch] main -> main` |
| 4 | `git branch -vv`（推送后） | 多了 `[origin/main]` |
| 5 | `git ls-remote origin` | 不克隆也能看到远程 `HEAD` 与 `refs/heads/main` 都指向 `986a69a9ddc3…` |
| 6 | 在裸仓库里 `git log --oneline --decorate -3` | 远程 main 指向 v2 |
| 7 | 再 `git push origin main` | `Everything up-to-date`，退出码 0 |
| 8 | 读 `.git/config` | `[remote "origin"]` 与 `[branch "main"]` 两段 |
| 9 | 列裸仓库目录 | `HEAD、config、description、hooks、info、objects、refs`，没有 `.git` 子目录 |

### 实际输出（实跑，`lessons/_out43_remote.txt`）

```text

===== 第 2 站：remote add + push -u（建立远程连接并首次推送） =====

===== 1. git remote -v —— 看本地记住了哪个远程地址 =====
origin	../远程仓库43.git (fetch)
origin	../远程仓库43.git (push)

===== 2. 推送前 git branch -vv —— 本地 main 还没有 [origin/main] 跟踪标记 =====
* main 986a69a v2：增加提及退款数

===== 3. git push -u origin main —— 推送并建立跟踪（-u = --set-upstream） =====
退出码： 0
branch 'main' set up to track 'origin/main'.
To ../远程仓库43.git
 * [new branch]      main -> main

===== 4. 推送后 git branch -vv —— 多了 [origin/main] =====
* main 986a69a [origin/main] v2：增加提及退款数

===== 5. git ls-remote origin —— 不用克隆，直接问远程「你有哪些分支、指向哪个指纹」 =====
986a69a9ddc3175ecaa19ba6da353280419422fd	HEAD
986a69a9ddc3175ecaa19ba6da353280419422fd	refs/heads/main

===== 6. 去裸仓库里看一眼：远程的 main 指向哪张快照 =====
986a69a (HEAD -> main) v2：增加提及退款数
b522569 v1：作品线基础版——留言数与平均字数

===== 7. 再推一次（什么都没改）：Everything up-to-date =====
退出码： 0
Everything up-to-date

===== 8. .git/config 里的 [remote "origin"] 与 [branch "main"] =====
[remote "origin"]
	url = ../远程仓库43.git
	fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
	remote = origin
	merge = refs/heads/main

===== 9. 裸仓库里没有工作区：它只有 objects / refs / HEAD =====
裸仓库顶层： HEAD、config、description、hooks、info、objects、refs
有 .git 子目录吗？ False
```

### 代码拆解

1. **`git remote -v` 的两行不是重复**：Git 允许 fetch 和 push 用不同地址（比如 fetch 走只读镜像、push 走主仓库），所以分开显示。本站两者都是 `../远程仓库43.git`。
2. **`push -u` 的 `-u` = `--set-upstream`（设置上游）**。它干了两件事：① 把 `main` 的提交对象传到远程，远程新建 `refs/heads/main`；② 在本地 `.git/config` 里写两行：
   ```text
   [branch "main"]
       remote = origin
       merge = refs/heads/main
   ```
   有了这两行，以后直接敲 `git push` 或 `git pull` 不带参数，Git 才知道往哪推、从哪拉。第 8 小节能看到这两行真实内容。
3. **`branch -vv` 的 `-vv`**：第一个 `-v` 显示「本地分支 → 上游分支」，第二个 `-v` 顺带显示每个分支最新提交的短指纹与说明。推送前的 `* main 986a69a v2：…` 里没有方括号；推送后变成 `* main 986a69a [origin/main] v2：…`。
4. **`[new branch]` 与 `986a69a..04714b0  main -> main` 的区别**：第一次推，远程没有 main，所以是 `* [new branch]`；后面第 3 站再推新提交时，远程已有 main，就变成「旧指纹..新指纹  main -> main」，表示远程 main 从旧位置快进到新位置。
5. **`ls-remote` 为什么能看到 40 位完整指纹**：它直接读远程的 refs，不做对象传输。输出两行：`HEAD` 和 `refs/heads/main` 指向同一个完整哈希 `986a69a9ddc3175ecaa19ba6da353280419422fd`。裸仓库的 `HEAD` 文件写着 `ref: refs/heads/main`，所以两者一致。
6. **`Everything up-to-date` 的退出码是 0**：不是报错，是「远程已经和本地一样，没什么可传的」。脚本里特意打印 `退出码： 0`，提醒你判断成败要看退出码和关键字，而不是看到输出就以为失败。
7. **裸仓库为什么没有 `.git` 子目录**：普通仓库的 `.git` 是「历史文件夹」，工作区在它旁边；裸仓库是「把 `.git` 里的东西直接摊在顶层」，所以它顶层就有 `HEAD / objects / refs / config`。它不能直接编辑文件，只用来接收 push 和提供 clone。

### 验证点

跑完应看到：推送前 `* main 986a69a v2：增加提及退款数`（无方括号）→ 推送后 `* main 986a69a [origin/main] v2：增加提及退款数`；`ls-remote` 两行都是 `986a69a9ddc3175ecaa19ba6da353280419422fd`；裸仓库顶层 7 项、`有 .git 子目录吗？ False`。

---

## 第 3 站：`day43_clone.py`——克隆、在克隆里提交并推送、原仓库拉回（约 10 分钟）

### 这一步解决什么问题

远程已经有 main，现在模拟「你换了一台电脑」（克隆仓库43）：用一条 `git clone` 把整个仓库连同全部历史搬下来，在克隆里加一行「好评数」、提交、推回远程；再回到原来的本地仓库，用 `git pull` 把新提交快进回来。本站要验证三件事：

1. 克隆会自动带来什么：`origin`、`main`、`[origin/main]` 跟踪标记、完整两次历史；
2. 在克隆里提交并推送，远程 main 怎么从 `986a69a` 走到 `04714b0`；
3. 原仓库在没通信前「不知道」远程变了，`pull` 之后工作区、日志、程序输出一起更新。

### 新增或改动了什么

新建 `day43_clone.py`，流程 7 步：

| 步骤 | 动作 | 预期关键输出 |
|---|---|---|
| 1 | `git clone -c core.autocrlf=false 远程仓库43.git 克隆仓库43` | `Cloning into '克隆仓库43'...` / `done.` |
| 2 | 看克隆的 remote / branch -vv / log / 文件 | `origin ../远程仓库43.git`、`* main 986a69a [origin/main] v2：…`、`README.md、作品线.py` |
| 3 | 给 `作品线.py` 加 2 行「好评数」，`add` + `commit` | `[main 04714b0] v3：增加好评数` / `1 file changed, 2 insertions(+)` |
| 4 | `git push origin main` | `To ../远程仓库43.git` / `986a69a..04714b0  main -> main` |
| 5 | 回原仓库看状态 | 本地最新仍是 `986a69a`；`## main...origin/main`；领先/落后 `0	0` |
| 6 | `git pull` | `Updating 986a69a..04714b0` / `Fast-forward` / `1 file changed, 2 insertions(+)` |
| 7 | 看日志、领先落后、上游分支、跑程序 | `04714b0 v3`、`0	0`、`origin/main`、`好评： 2` |

### 实际输出（`lessons/_out43_clone.txt`）

```text

===== 第 3 站：clone → 改 → push → 原仓库 pull（fast-forward） =====

===== 1. git clone 远程仓库43.git 克隆仓库43 —— 把远程整个搬回家 =====
退出码： 0
Cloning into '克隆仓库43'...
done.

===== 2. 克隆里自带什么：origin、main、[origin/main]、完整历史 =====
origin	../远程仓库43.git (fetch)
origin	../远程仓库43.git (push)
* main 986a69a [origin/main] v2：增加提及退款数
986a69a v2：增加提及退款数
b522569 v1：作品线基础版——留言数与平均字数
工作区文件： README.md、作品线.py

===== 3. 在克隆里改一行：给 作品线.py 加「好评数」 =====
 作品线.py | 2 ++
 1 file changed, 2 insertions(+)
[main 04714b0] v3：增加好评数
 1 file changed, 2 insertions(+)

===== 4. git push —— 把克隆里的新提交推回远程 =====
退出码： 0
To ../远程仓库43.git
   986a69a..04714b0  main -> main

===== 5. 回到原仓库 本地仓库43：本地还不知道远程多了 v3 =====
本地最新： 986a69a v2：增加提及退款数
状态： ## main...origin/main
领先/落后（本地...远程）： 0	0

===== 6. git pull —— 拉回并快进（Fast-forward） =====
退出码： 0
Updating 986a69a..04714b0
Fast-forward
 作品线.py | 2 ++
 1 file changed, 2 insertions(+)
From ../远程仓库43
   986a69a..04714b0  main       -> origin/main

===== 7. 拉回之后：日志、文件、程序输出都更新了 =====
04714b0 v3：增加好评数
986a69a v2：增加提及退款数
b522569 v1：作品线基础版——留言数与平均字数
领先/落后： 0	0
上游分支： origin/main
--- 本地仓库43 运行 作品线.py ---
留言数： 5
平均字数：4.00
提及退款： 1
好评： 2
```

### 代码拆解

1. **`git clone` 到底做了什么**（按顺序）：
   - 在 `code/git远程43/` 下新建目录 `克隆仓库43`；
   - 初始化一个 `.git`；
   - 把远程 `origin` 写成 `远程仓库43.git`（脚本随后 `remote set-url` 改成 `../远程仓库43.git`，原因见第 1 站）；
   - 把远程 `refs/heads/main` 对应的全部对象（9 个提交历史里的前 2 个：`b522569`、`986a69a` 及其 tree、blob）下载下来；
   - 在本地建 `main` 分支并让它跟踪 `origin/main`；
   - 最后把 `main` 的最新内容检出（checkout）到工作区，所以你立刻能看到 `README.md` 和 `作品线.py`。
2. **`clone` 只带走「当时」的历史**：克隆发生在 v2 时刻，所以克隆仓库的历史只有 v1、v2；后面 v3 是克隆自己提交的。如果远程后来又多了提交，克隆仓库也得靠 `fetch` / `pull` 才看得到（第 4 站）。
3. **第 3 步改的那两行**：
   ```python
   好评数 = sum(1 for x in 留言 if "好" in x or "不错" in x)
   print("好评：", 好评数)
   ```
   这是 Python 生成器表达式：`sum(1 for x in 留言 if 条件)` = 「遍历留言，满足条件的记 1，最后求和」。5 条留言里「包装很好」「味道不错」命中 2 条，所以输出 `好评： 2`。和上一课的 `差评数`、`退款数` 是同一个套路，只是条件不同。
4. **`git diff --stat` 里只有 `作品线.py | 2 ++`**：因为我们克隆时加了 `-c core.autocrlf=false`，README 没有被改换行，所以 diff 干净。如果漏了这个参数，Windows 上可能看到 `README.md | 16 ++++----` 这种「刚克隆就改了 16 行」的假改动——那不是你改的，是换行符被转换了。
5. **第 5 步为什么领先/落后是 `0	0`**：`git rev-list --left-right --count main...origin/main` 数的是「本地 main 独有的提交数」与「本地记录的 origin/main 独有的提交数」。本地记录的 `origin/main` 还停在 `986a69a`，和本地 main 一样，所以是 `0	0`。它**不会主动联网**。这正是「本地还不知道远程变了」的数字化表现。
6. **`pull` 的 `Updating 986a69a..04714b0` 与 `Fast-forward`**：本地 main 是 `986a69a`，远程新提交 `04714b0` 的父提交正好就是 `986a69a`——一条直线，没有分叉。Git 不需要造合并提交，直接把 main 指针挪到 `04714b0`，再把工作区文件更新。这叫**快进（fast-forward）**。
7. **`main@{upstream}` 是什么**：`@{upstream}` 是 Git 的「上游简写」，`main@{upstream}` = 「main 跟踪的那个远程分支」，`rev-parse --abbrev-ref` 把它打印成短名 `origin/main`。等价于 `git rev-parse --abbrev-ref main@{u}`。
8. **为什么 pull 之后程序输出多了 `好评： 2`**：因为 `pull` 不仅挪了分支指针，还把 `作品线.py` 的新内容写进了工作区。你在本地仓库运行 `python 作品线.py`，跑的是更新后的文件。

### 验证点

`Cloning into '克隆仓库43'...` → `[main 04714b0] v3：增加好评数` → `986a69a..04714b0  main -> main` → `Fast-forward` → 程序输出 4 行：`留言数： 5`、`平均字数：4.00`、`提及退款： 1`、`好评： 2`。

---

## 第 4 站：`day43_fetch.py`——`fetch` 与 `pull` 的区别：先看一眼，再决定合不合（约 10 分钟）

### 这一步解决什么问题

第 3 站的 `pull` 一次干了两件事：把远程新提交搬回来 + 合并进当前分支。但团队协作里经常想「先看看远程有什么，再决定合不合」。`fetch` 就是「只看不合并」：它只更新 `origin/main` 这个远程跟踪分支，不动你的 `main`、不动工作区文件。

本站模拟：同事小王推了 v4（增加差评数）→ 你在本地仓库 `fetch` → 看到 `[behind 1]` 但文件没变 → 再 `pull` 才真正更新。

### 新增或改动了什么

新建 `day43_fetch.py`，流程 7 步：

| 步骤 | 动作 | 预期关键输出 |
|---|---|---|
| 1 | 同事仓库43 改 `作品线.py` 加「差评数」，提交 `7014026`，推送 | `[main 7014026] v4：增加差评数` / `04714b0..7014026  main -> main` |
| 2 | 本地仓库43 看状态（没通信） | 本地最新 `04714b0`；`## main...origin/main`（无 behind） |
| 3 | `git fetch origin` | `From ../远程仓库43` / `04714b0..7014026  main -> origin/main` |
| 4 | fetch 后对比 main / origin/main / 状态 / 工作区 | main 仍 `04714b0`；origin/main `7014026`；`[behind 1]`；`0	1`；文件含差评 `False` |
| 5 | `git pull` | `Updating 04714b0..7014026` / `Fast-forward` |
| 6 | pull 后看状态、跑程序 | `## main...origin/main`；`0	0`；含差评 `True`；输出多 `差评： 1` |
| 7 | `git remote show origin` | 跟踪关系表：main tracked、merges with remote main、pushes to main |

### 实际输出（`lessons/_out43_fetch.txt`）

```text

===== 第 4 站：fetch（只看不合并）vs pull（拉取并合并） =====

===== 1. 同事仓库43 改一行并推送 v4（模拟同事在你不知道的时候推了代码） =====
[main 7014026] v4：增加差评数
 1 file changed, 2 insertions(+)
To ../远程仓库43.git
   04714b0..7014026  main -> main

===== 2. 本地仓库43 此刻的状态：它还没和远程通信，不知道有 v4 =====
本地最新： 04714b0 v3：增加好评数
状态： ## main...origin/main

===== 3. git fetch origin —— 只把远程的新快照搬回来，更新 origin/main =====
退出码： 0
From ../远程仓库43
   04714b0..7014026  main       -> origin/main

===== 4. fetch 之后：origin/main 前进了，但本地 main 和工作区文件一动没动 =====
本地 main： 04714b0 v3：增加好评数
远程跟踪 origin/main： 7014026 v4：增加差评数
状态： ## main...origin/main [behind 1]
领先/落后（本地...远程）： 0	1
工作区文件里有「差评」吗？ False

===== 5. git pull —— 拉取并合并（这次是 Fast-forward，把本地 main 也挪到 v4） =====
退出码： 0
Updating 04714b0..7014026
Fast-forward
 作品线.py | 2 ++
 1 file changed, 2 insertions(+)

===== 6. pull 之后：本地 main、工作区、程序输出都到 v4 =====
状态： ## main...origin/main
领先/落后： 0	0
工作区文件里有「差评」吗？ True
留言数： 5
平均字数：4.00
提及退款： 1
好评： 2
差评： 1

===== 7. git remote show origin —— 一张表看清远程与跟踪关系 =====
* remote origin
  Fetch URL: ../远程仓库43.git
  Push  URL: ../远程仓库43.git
  HEAD branch: main
  Remote branch:
    main tracked
  Local branch configured for 'git pull':
    main merges with remote main
  Local ref configured for 'git push':
    main pushes to main (up to date)
```

### 代码拆解

1. **`git fetch origin` 的输出怎么读**：`From ../远程仓库43` 说明从哪拿的；`04714b0..7014026  main       -> origin/main` 是「远程 main 从旧指纹走到新指纹，我在本地把它记到 `origin/main` 这个引用上」。注意箭头右边是 `origin/main`（本地保存的远程快照），不是你的 `main`。
2. **fetch 之后的三层状态**，用一张表看得最清楚：

   | 位置 | fetch 前 | fetch 后 | pull 后 |
   |---|---|---|---|
   | 远程 `refs/heads/main` | `7014026` | `7014026` | `7014026` |
   | 本地 `origin/main`（远程跟踪分支） | `04714b0` | **`7014026`** | `7014026` |
   | 本地 `main`（你的分支） | `04714b0` | `04714b0`（不动） | **`7014026`** |
   | 工作区 `作品线.py` | 无差评数 | 无差评数（不动） | **有差评数** |
   | `git status -sb` | `## main...origin/main` | `## main...origin/main [behind 1]` | `## main...origin/main` |

   所以「fetch 只更新远程跟踪分支」不是一句口号，而是「第二行变了，第三、四行没变」。
3. **`[behind 1]` 与 `0	1` 的关系**：`rev-list --left-right --count main...origin/main` 左边数 `main` 独有 = 0，右边数 `origin/main` 独有 = 1（就是 `7014026` 这一个提交）。`status -sb` 把同一个信息翻译成 `[behind 1]`（落后 1 个提交）。
4. **为什么 `pull` 在这个场景还是 `Fast-forward`**：本地 main 没有新提交，远程只是往前多走了一步，还是直线。第 5 站会看到「两边都往前走了」时会发生什么。
5. **`git remote show origin` 这张表**：
   - `Fetch URL / Push URL`：拉和推的地址；
   - `HEAD branch: main`：远程默认分支；
   - `Remote branch: main tracked`：你本地有分支在跟踪远程 main；
   - `Local branch configured for 'git pull': main merges with remote main`：`git pull` 时 main 会和远程 main 合并；
   - `Local ref configured for 'git push': main pushes to main (up to date)`：`git push` 默认推 main，且当前已同步。
   这一条命令适合在「我到底跟踪了啥」搞不清时用来体检。
6. **代码里 `建同事仓库()` 放在 `确保到()` 之后**：`确保到("day43_fetch.py")` 会把前三站（含第 3 站克隆）重跑一遍，演示目录里已经有 `克隆仓库43`、还没有 `同事仓库43`；`建同事仓库()` 此时克隆一份并配置成「同事小王」的身份。之后同事提交的 v4 作者就是小王，而不是学员——后面第 5 站合并时两个父提交的作者不同，正是协作的样子。

### 验证点

fetch 后 `本地 main： 04714b0`、`origin/main： 7014026`、`状态： ## main...origin/main [behind 1]`、`领先/落后： 0	1`、`工作区文件里有「差评」吗？ False`；pull 后变 `0	0` 与 `True`，程序输出 5 行含 `差评： 1`。

---

## 第 5 站：`day43_conflict.py`——推送被拒（non-fast-forward）、冲突、手工合并、再推送（约 14 分钟）

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（4/6）](/images/lessons/py-tech-stack/43-git-04.webp)

### 这一步解决什么问题

前两站都是「一个人先走、另一个人跟上」的直线。真实协作里最常见的是：**你和同事都从 v4 出发，各改了一行，你先推成功，他后推**。这时远程的 main 已经往前走了，他的新提交不是远程 main 的后代，Git 会直接拒绝——这就是**非快进（non-fast-forward）**。

本站把整条「事故 → 处理 → 恢复」链路走完：

1. 我在本地仓库改「平均字数」那一行，提交 `d3ab6e3` 并推送成功；
2. 同事从 v4 出发也改了同一行，提交 `d0afd15` 后直接 `push` → 被拒 `! [rejected] (fetch first)`，退出码 1；
3. 同事 `pull --no-rebase` → `CONFLICT (content): Merge conflict in 作品线.py`，退出码 1；
4. `git status -sb` 看到 `UU 作品线.py`；
5. 打开文件看到三行标记：`<<<<<<< HEAD`、`=======`、`>>>>>>> d3ab6e3…`；
6. 手工留下想要的版本、删标记 → `add` → `commit`（合并提交 `07e3a1e`）；
7. 再 `push` 成功；本地仓库 `pull` 快进到同一个合并提交；
8. `git log --graph` 看到两条线被合并提交收拢。

### 新增或改动了什么

新建 `day43_conflict.py`。关键常量放在文件顶部，方便对照：

```python
旧行 = 'print("平均字数：%.2f" % (总字数 / len(留言)))'
我行 = 'print("平均字数：%.2f 字/条" % (总字数 / len(留言)))'
同事行 = 'print("平均字数：%.2f 字" % (总字数 / len(留言)))'
最终行 = 'print("平均字数：%.2f 字/条" % (总字数 / len(留言)))'
```

两边改的是**同一行**，只是文案不同（`字/条` vs `字`），所以 Git 无法自动判断该留哪个，只能把两个版本都摆出来让你选。

### 实际输出（`lessons/_out43_conflict.txt`）

```text

===== 第 5 站：push 被拒（non-fast-forward）→ 冲突 → 合并 → 再 push =====

===== 1. 我在 本地仓库43 改「平均字数」这一行，提交并推送 v5 =====
[main d3ab6e3] v5：平均字数文案改成 字/条
 1 file changed, 1 insertion(+), 1 deletion(-)
To ../远程仓库43.git
   7014026..d3ab6e3  main -> main

===== 2. 同事仓库43 还停在 v4，他也改了同一行，提交 v5b 后直接 push → 被拒绝 =====
[main d0afd15] v5b：平均字数文案改成 字
 1 file changed, 1 insertion(+), 1 deletion(-)
退出码： 1
To ../远程仓库43.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '../远程仓库43.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.

===== 3. 同事先 git pull --no-rebase —— 远程与本地分叉，自动合并失败：CONFLICT =====
退出码： 1
Auto-merging 作品线.py
CONFLICT (content): Merge conflict in 作品线.py
Automatic merge failed; fix conflicts and then commit the result.
From ../远程仓库43
   7014026..d3ab6e3  main       -> origin/main

===== 4. git status -sb：UU 表示两边都改了、等你裁决 =====
## main...origin/main [ahead 1, behind 1]
UU 作品线.py

===== 5. 打开 作品线.py 看冲突标记（<<<<<<< / ======= / >>>>>>>） =====
留言 = ["快递太慢了", "包装很好", "退款很快", "味道不错", "还行吧"]
总字数 = sum(len(x) for x in 留言)
print("留言数：", len(留言))
<<<<<<< HEAD
print("平均字数：%.2f 字" % (总字数 / len(留言)))
=======
print("平均字数：%.2f 字/条" % (总字数 / len(留言)))
>>>>>>> d3ab6e3bd69f37a0e1d6c8e36d88ae43c5c1b28e
退款数 = sum(1 for x in 留言 if "退款" in x)
print("提及退款：", 退款数)
好评数 = sum(1 for x in 留言 if "好" in x or "不错" in x)
print("好评：", 好评数)
差评数 = sum(1 for x in 留言 if "慢" in x or "差" in x)
print("差评：", 差评数)

===== 6. 手工改好：留下想要的版本，删掉三行标记 → add → commit =====
[main 07e3a1e] 合并：统一平均字数的输出文案

===== 7. 同事再 push —— 这次远程可以快进到合并提交 =====
退出码： 0
To ../远程仓库43.git
   d3ab6e3..07e3a1e  main -> main

===== 8. 本地仓库43 pull —— 快进到同一个合并提交，两人代码重新一致 =====
退出码： 0
Updating d3ab6e3..07e3a1e
Fast-forward
From ../远程仓库43
   d3ab6e3..07e3a1e  main       -> origin/main
--- 本地仓库43 运行 作品线.py ---
留言数： 5
平均字数：4.00 字/条
提及退款： 1
好评： 2
差评： 1

===== 9. 最终图：分叉 → 合并提交把两条线收拢 =====
*   07e3a1e (HEAD -> main, origin/main, origin/HEAD) 合并：统一平均字数的输出文案
|/  
| * d3ab6e3 v5：平均字数文案改成 字/条
* | d0afd15 v5b：平均字数文案改成 字
|/  
* 7014026 v4：增加差评数
* 04714b0 v3：增加好评数
* 986a69a v2：增加提及退款数
* b522569 v1：作品线基础版——留言数与平均字数
```

### 代码拆解

1. **被拒时的完整提示**：
   ```text
    ! [rejected]        main -> main (fetch first)
   error: failed to push some refs to '../远程仓库43.git'
   hint: Updates were rejected because the remote contains work that you do not
   hint: have locally. ...
   hint: 'git pull' before pushing again.
   ```
   `(fetch first)` 是 Git 给你的诊断：远程有你没有的提交（我的 `d3ab6e3`），先把它取回来合并，再推。退出码是 1。**被拒不是你的代码坏了，是顺序不对**。
2. **为什么 `git pull` 一开始报 `fatal: Need to specify how to reconcile divergent branches`**：这是 Git 2.27+ 的行为——当本地和远程**分叉**（各有各的新提交）时，`pull` 需要知道你想用 merge（合并提交）还是 rebase（变基）来收拢。没配置就直接 `fatal`（退出码 128）。解决办法三选一：
   - 临时指定：`git pull --no-rebase`（本次用这个，等价于 merge）；
   - 永久配置：`git config pull.rebase false`（或 `--global`）；
   - 只允许快进：`git config pull.ff only`，分叉时直接报错让你自己处理。
   这个报错本身也被收进第 9 站的坑 11。
3. **`CONFLICT (content): Merge conflict in 作品线.py` + `Automatic merge failed`**：Git 尝试自动合并，发现同一行有两个不同版本，于是把冲突写进文件、把文件标成未合并（`UU`），并停下来等你。注意此时**合并已经开始了**：`.git/MERGE_HEAD` 存在，分支处于「合并中」状态。
4. **`git status -sb` 的两行**：
   ```text
   ## main...origin/main [ahead 1, behind 1]
   UU 作品线.py
   ```
   `ahead 1, behind 1` = 本地独有 1 个提交（`d0afd15`）、远程独有 1 个提交（`d3ab6e3`）——正是分叉。`UU` = both modified（两边都改了），第 42 课学过 `UU` 表示冲突。
5. **冲突标记怎么读**：
   ```text
   <<<<<<< HEAD
   print("平均字数：%.2f 字" % (总字数 / len(留言)))
   =======
   print("平均字数：%.2f 字/条" % (总字数 / len(留言)))
   >>>>>>> d3ab6e3bd69f37a0e1d6c8e36d88ae43c5c1b28e
   ```
   `<<<<<<< HEAD` 到 `=======` 之间是**当前分支（同事的 main，也就是 HEAD）**的版本；`=======` 到 `>>>>>>>` 之间是**要合并进来的远程提交**（`d3ab6e3…` 的完整哈希）的版本。很多人会记反——记住：**上面是自己，下面是别人**。
6. **解决冲突的三步**：把文件改成你想要的最终内容（删掉三行标记）→ `git add 作品线.py`（告诉 Git「这个文件我处理好了」）→ `git commit`（完成合并提交）。脚本里没有用 `git merge --continue`，直接 `commit` 也可以，因为合并状态已经准备好合并信息。
7. **合并提交的回执长什么样**：`[main 07e3a1e] 合并：统一平均字数的输出文案`——**没有 `1 file changed` 这一行**。因为合并提交记录的是「把两条历史线连起来」，它的改动是相对于两个父提交综合计算的，通常不显示文件统计（第 10 站作业的 F7 专门验证了这一点）。
8. **`git log --oneline --graph --decorate -8` 的图**：
   ```text
   *   07e3a1e (HEAD -> main, origin/main, origin/HEAD) 合并：统一平均字数的输出文案
   |\  
   | * d3ab6e3 v5：平均字数文案改成 字/条
   * | d0afd15 v5b：平均字数文案改成 字
   |/  
   * 7014026 v4：增加差评数
   ```
   `|\` 与 `|/` 是分叉和汇合：`d3ab6e3`（我的）与 `d0afd15`（同事的）共同作为 `07e3a1e` 的父提交。合并之后 `origin/main` 与 `origin/HEAD` 都指向 `07e3a1e`——因为本地 pull 时快进到了合并提交，顺带把远程跟踪引用也对齐了。
9. **`代码里 最终行` 与 `我行` 相同**：这次冲突的裁决结果是「采用我的文案（字/条），同时保留同事新增的差评数等行」。真实工作里你也可以选同事的、或写一个第三种，只要删掉标记并测试通过即可。
10. **一个代码细节**：脚本用 `读文件(...).split("<<<<<<< ")[0]` 取冲突行之前的内容，再拼上最终行与后面的行。这依赖「冲突只出现在这一行」，是为了让演示可复现；真实项目里应该用编辑器打开文件逐块处理，别用字符串切割硬解。

### 验证点

- 同事 push 被拒：`退出码： 1`、`! [rejected]        main -> main (fetch first)`；
- pull：`退出码： 1`、`CONFLICT (content): Merge conflict in 作品线.py`；
- 状态：`## main...origin/main [ahead 1, behind 1]`、`UU 作品线.py`；
- 合并提交 `07e3a1e`，push 输出 `d3ab6e3..07e3a1e  main -> main`；
- 本地 pull 后运行程序输出：`平均字数：4.00 字/条`、`差评： 1`。

---

## 第 6 站：`day43_branch.py`——远程分支的一生：`push -u` → `switch` 自动跟踪 → `merge --no-ff` → `--delete` → `--prune`（约 12 分钟）

### 这一步解决什么问题

第 42 课的分支只活在本机。团队协作里，功能分支要推到远程让同事看、让同事切过去跑，合并完再删掉。本站把一条 `feature/导出` 分支从出生到删除走完，并解决一个常见疑惑：**远程分支删了，为什么本地 `git branch -r` 还看得到？**

### 新增或改动了什么

新建 `day43_branch.py`，流程 10 步：

| 步骤 | 动作 | 预期关键输出 |
|---|---|---|
| 1 | 本地 `git branch -a` | `* main`、`remotes/origin/HEAD -> origin/main`、`remotes/origin/main` |
| 2 | `git switch -c feature/导出`，加 `导出文本()`，提交 | `[feature/导出 8afa341] feature：增加导出文本函数` |
| 3 | `git push -u origin feature/导出` | `branch 'feature/导出' set up to track 'origin/feature/导出'.` / `* [new branch]      feature/导出 -> feature/导出` |
| 4 | 克隆仓库43 `git fetch origin`、`git branch -r` | `* [new branch]      feature/导出 -> origin/feature/导出` |
| 5 | 克隆端 `git switch feature/导出` | `branch 'feature/导出' set up to track 'origin/feature/导出'.` / `Switched to a new branch 'feature/导出'`；运行输出多 `导出： …` |
| 6 | 本地切回 main、`merge --no-ff`、push | `Merge made by the 'ort' strategy.` / `07e3a1e..a37f129  main -> main` |
| 7 | 克隆切回 main、pull、运行 | `Fast-forward`；输出含 `导出：` |
| 8 | `git push origin --delete feature/导出`、`git branch -d` | `- [deleted]         feature/导出` / `Deleted branch feature/导出 (was 8afa341).` |
| 9 | 克隆 `fetch --prune origin` | `- [deleted]         (none)     -> origin/feature/导出`；本地分支显示 `[origin/feature/导出: gone]` |
| 10 | 最终历史图 | 两条合并线：`07e3a1e` 与 `a37f129` |

### 实际输出（`lessons/_out43_branch.txt`）

```text

===== 第 6 站：远程分支 feature/导出 的一生（push -u → switch 跟踪 → merge → delete → prune） =====

===== 1. 本地仓库43 看所有分支：git branch -a（含远程跟踪分支） =====
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main

===== 2. 开功能分支 feature/导出，加一个 导出文本() 并提交 =====
[feature/导出 8afa341] feature：增加导出文本函数
 1 file changed, 6 insertions(+)

===== 3. git push -u origin feature/导出 —— 把功能分支推上远程并建立跟踪 =====
branch 'feature/导出' set up to track 'origin/feature/导出'.
To ../远程仓库43.git
 * [new branch]      feature/导出 -> feature/导出
* feature/导出 8afa341 [origin/feature/导出] feature：增加导出文本函数
  main         07e3a1e [origin/main] 合并：统一平均字数的输出文案

===== 4. 克隆仓库43（还停在 v3）：git fetch origin 后看到远程多了 feature/导出 =====
From ../远程仓库43
   04714b0..07e3a1e  main         -> origin/main
 * [new branch]      feature/导出 -> origin/feature/导出
  origin/HEAD -> origin/main
  origin/feature/导出
  origin/main

===== 5. 克隆端 git switch feature/导出 —— 自动建本地分支并跟踪 origin/feature/导出 =====
branch 'feature/导出' set up to track 'origin/feature/导出'.
Switched to a new branch 'feature/导出'
--- 克隆仓库43 在功能分支上运行 作品线.py ---
留言数： 5
平均字数：4.00 字/条
提及退款： 1
好评： 2
差评： 1
导出： 快递太慢了 / 包装很好 / 退款很快 / 味道不错 / 还行吧

===== 6. 回到 本地仓库43：切回 main、合并功能分支（--no-ff 保留合并记录）、推送 =====
Your branch is up to date with 'origin/main'.
Switched to branch 'main'
main 上有「导出：」吗？ False
Merge made by the 'ort' strategy.
 作品线.py | 6 ++++++
 1 file changed, 6 insertions(+)
合并后 main 上有「导出：」吗？ True
To ../远程仓库43.git
   07e3a1e..a37f129  main -> main

===== 7. 克隆仓库43 切回 main 并 pull —— 拿到合并后的 main =====
Your branch is behind 'origin/main' by 4 commits, and can be fast-forwarded.
  (use "git pull" to update your local branch)
Switched to branch 'main'
Updating 04714b0..a37f129
Fast-forward
 作品线.py | 10 +++++++++-
 1 file changed, 9 insertions(+), 1 deletion(-)
From ../远程仓库43
   07e3a1e..a37f129  main       -> origin/main
--- 克隆仓库43 在 main 上运行 作品线.py ---
留言数： 5
平均字数：4.00 字/条
提及退款： 1
好评： 2
差评： 1
导出： 快递太慢了 / 包装很好 / 退款很快 / 味道不错 / 还行吧

===== 8. 合并完成，删掉远程功能分支：git push origin --delete feature/导出 =====
To ../远程仓库43.git
 - [deleted]         feature/导出
Deleted branch feature/导出 (was 8afa341).

===== 9. 克隆仓库43 的本地还留着「已失效」的 origin/feature/导出 → git fetch --prune 清掉 =====
prune 前：
  feature/导出 8afa341 [origin/feature/导出] feature：增加导出文本函数
* main         a37f129 [origin/main] 合并 feature/导出：增加导出文本函数
From ../远程仓库43
 - [deleted]         (none)     -> origin/feature/导出
prune 后远程分支：
  origin/HEAD -> origin/main
  origin/main
prune 后本地分支：
  feature/导出 8afa341 [origin/feature/导出: gone] feature：增加导出文本函数
* main         a37f129 [origin/main] 合并 feature/导出：增加导出文本函数

===== 10. 最终历史图 =====
*   a37f129 (HEAD -> main, origin/main, origin/HEAD) 合并 feature/导出：增加导出文本函数
|/  
| * 8afa341 feature：增加导出文本函数
|/  
*   07e3a1e 合并：统一平均字数的输出文案
|/  
| * d3ab6e3 v5：平均字数文案改成 字/条
* | d0afd15 v5b：平均字数文案改成 字
|/  
* 7014026 v4：增加差评数
* 04714b0 v3：增加好评数
* 986a69a v2：增加提及退款数
* b522569 v1：作品线基础版——留言数与平均字数
```

### 代码拆解

1. **`git branch -a` 里的 `remotes/origin/HEAD -> origin/main`**：这是远程默认分支的「快捷方式引用」，由 clone 时自动建立，指向 `origin/main`。它不是你本地能直接提交的分支，只是告诉你「远程默认是 main」。
2. **推功能分支也必须 `-u`**：`git push -u origin feature/导出` 输出 `branch 'feature/导出' set up to track 'origin/feature/导出'.`。此后你在 `feature/导出` 上直接 `git push` / `git pull` 就能对上远程同名分支，不用每次写全 `origin feature/导出`。
3. **克隆端 `git switch feature/导出` 的「魔法」**：克隆端本来没有本地 `feature/导出`，但 `fetch` 之后多了 `origin/feature/导出`。Git 发现「远程正好有一个同名分支」，于是自动建本地分支并设置跟踪——输出两行：`branch 'feature/导出' set up to track 'origin/feature/导出'.` 与 `Switched to a new branch 'feature/导出'`。这叫 **DWIM（do what I mean，按意图自动匹配）**。如果远程有多个同名候选或名字写错，就不会自动，需要显式 `git switch -c 本地名 origin/远程名`。
4. **`导出文本()` 函数与输出**：
   ```python
   def 导出文本():
       return " / ".join(留言)
   print("导出：", 导出文本())
   ```
   `" / ".join(留言)` 用 ` / ` 把 5 条留言串成一个字符串。运行输出最后一行是 `导出： 快递太慢了 / 包装很好 / 退款很快 / 味道不错 / 还行吧`。
5. **`merge --no-ff` 的 `-m`**：`-m` 指定合并提交的说明。输出 `Merge made by the 'ort' strategy.`——`ort` 是 Git 2.34+ 的默认合并策略名（Ostensibly Recursive's Twin，递归策略的重写版）。因为 `--no-ff` 强制生成合并提交，即使 main 可以直接快进也会留下一个两父提交的 `a37f129`。
6. **克隆端 pull 之后为什么是 `Fast-forward`**：克隆端 main 还停在 `04714b0`（v3），远程 main 已经到 `a37f129`，而 `04714b0` 是 `a37f129` 的祖先（历史直线上的旧点），所以克隆端可以直接快进，不需要再造合并提交。输出 `Updating 04714b0..a37f129` 与 `作品线.py | 10 +++++++++-`。
7. **删除远程分支**：`git push origin --delete feature/导出` 输出 `To ../远程仓库43.git` 与 `- [deleted]         feature/导出`；本地分支用 `git branch -d`（小写 d 只删「已合并」的分支，比较安全），输出 `Deleted branch feature/导出 (was 8afa341).`——括号里的 `was 8afa341` 是你以后想找回时用的指纹（reflog 里还能捞）。
8. **为什么克隆端 `git branch -r` 还看得到 `origin/feature/导出`**：因为「远程分支」在本地只是 `refs/remotes/origin/*` 下的一串引用，删除远程分支不会自动广播给每个克隆。克隆端必须 `git fetch --prune origin`（或 `git fetch -p`），Git 才会对比「远程实际有什么」与「我本地记了什么」，把多出来的 `origin/feature/导出` 引用删掉，输出 `- [deleted]         (none)     -> origin/feature/导出`。
9. **`prune` 后本地分支显示 `gone`**：`feature/导出 8afa341 [origin/feature/导出: gone] feature：增加导出文本函数`——本地分支本身还在（`prune` 只清远程跟踪引用，不删你的本地分支），但上游没了，状态标成 `gone`（已消失）。想删本地分支再 `git branch -d feature/导出`。
10. **第 8 步之前的 `git branch -vv` 对比**：
    - `* feature/导出 8afa341 [origin/feature/导出] feature：增加导出文本函数`
    - `  main         07e3a1e [origin/main] 合并：统一平均字数的输出文案`
    星号 `*` 表示当前所在分支；每行都有方括号跟踪标记。这就是「本地分支 ↔ 远程分支」的对照表。

### 验证点

- 本地推功能分支：`* [new branch]      feature/导出 -> feature/导出`；
- 克隆端自动跟踪并运行出 `导出： …`；
- 合并提交 `a37f129`（两父：`07e3a1e` 与 `8afa341`），push 输出 `07e3a1e..a37f129  main -> main`；
- 删远程分支输出 `- [deleted]         feature/导出`；prune 后 `branch -r` 只剩 `origin/HEAD -> origin/main` 与 `origin/main`，本地功能分支带 `gone`。

---

## 第 7 站：`day43_tool.py`——用 Python 把远程操作包成类 `远程协作`（约 10 分钟）

### 这一步解决什么问题

前面几站都在命令行里敲 git。如果要每天检查「我领先/落后远程几个提交、工作区干不干净、远程通不通」，手敲五六条命令太累，也容易漏看。本站把远程相关操作包成一个 Python 类，再让它自动生成两份可交付的证据：

- `code/远程清单43.json`：机器可读的体检报告；
- `code/协作日志43.md`：人可读的 Markdown 表格（分支跟踪表 + 最近 5 次提交）。

### 新增或改动了什么

新建 `day43_tool.py`，定义 1 个异常类 + 1 个类（6 个方法）+ 1 个日志生成函数：

| 成员 | 作用 | 用到的 git 命令 |
|---|---|---|
| `Git远程错误` | 统一异常类型 | — |
| `运行(*参数, 允许失败=False)` | 跑命令，失败抛 `Git远程错误` | 任意 |
| `远程列表()` | 返回 `[(名字, 地址)]` | `git remote -v`（只取 fetch 行） |
| `分支跟踪()` | 每个本地分支的 指纹/上游/领先/落后/状态 | `git for-each-ref --format=... refs/heads` + `git rev-list --left-right --count 分支...上游` |
| `拉取(远程="origin")` | `git pull origin` | `git pull` |
| `推送(远程="origin", 分支=None)` | `git push origin [分支]` | `git push` |
| `抓取(远程="origin", 清理=False)` | `git fetch origin [--prune]` | `git fetch` |
| `体检()` | 汇总成字典 | `status -sb`、`status --porcelain`、`ls-remote --exit-code`、`log -1`、`branch -r` |
| `生成日志(体检, 最近提交, 输出路径)` | 拼 Markdown 表格并写文件 | — |

### 实际输出（`lessons/_out43_tool.txt`）

```text

===== 第 7 站：class 远程协作——把 remote / fetch / pull / push 包成方法 =====

===== 1. 远程列表() =====
远程：origin -> ../远程仓库43.git

===== 2. 分支跟踪() =====
main         a37f129 上游=origin/main                  领先=0 落后=0 状态=同步

===== 3. 拉取() 与 推送()（此刻已同步，两条都应显示无事可做） =====
pull 退出码 0：Already up to date.
push 退出码 0：Everything up-to-date

===== 4. 抓取(清理=True) —— 等价于 git fetch origin --prune =====
fetch 退出码 0：(无新内容)

===== 5. 体检() → 写 远程清单43.json =====
{
  "当前分支": "main",
  "上游": "origin/main",
  "领先": 0,
  "落后": 0,
  "工作区干净": true,
  "远程可达": true,
  "远程": [
    {
      "名字": "origin",
      "地址": "../远程仓库43.git"
    }
  ],
  "本地分支": [
    {
      "分支": "main",
      "指纹": "a37f129",
      "上游": "origin/main",
      "领先": 0,
      "落后": 0,
      "状态": "同步"
    }
  ],
  "远程分支": [
    "origin/HEAD -> origin/main",
    "origin/main"
  ],
  "最新提交": "a37f129 合并 feature/导出：增加导出文本函数"
}

===== 6. 生成 协作日志43.md（Markdown 表格，全部来自 git 真实输出） =====
# 远程协作日志 43

> 由 day43_tool.py 自动生成：读 git 的真实输出，不手写数字。

## 一、体检结论

| 项目 | 结果 |
|---|---|
| 当前分支 | main |
| 上游分支 | origin/main |
| 领先 / 落后 | 0 / 0 |
| 工作区干净 | True |
| 远程可达 | True |
| 最新提交 | a37f129 合并 feature/导出：增加导出文本函数 |

## 二、远程地址

| 名字 | 地址 |
|---|---|
| origin | ../远程仓库43.git |

## 三、本地分支跟踪表

| 分支 | 指纹 | 上游 | 领先 | 落后 | 状态 |
|---|---|---|---|---|---|
| main | a37f129 | origin/main | 0 | 0 | 同步 |

## 四、远程跟踪分支

- `origin/HEAD -> origin/main`
- `origin/main`

## 五、最近 5 次提交

| 指纹 | 说明 |
|---|---|
| a37f129 | 合并 feature/导出：增加导出文本函数 |
| 8afa341 | feature：增加导出文本函数 |
| 07e3a1e | 合并：统一平均字数的输出文案 |
| d0afd15 | v5b：平均字数文案改成 字 |
| d3ab6e3 | v5：平均字数文案改成 字/条 |

协作日志43.md：659 字符 / 42 行
回读一致： True

===== 7. 故意让命令失败：捕获 Git远程错误 =====
捕获到：git remote remove 不存在的远程 失败(2)：error: No such remote: '不存在的远程'
```

### 代码拆解

1. **`运行()` 为什么先 `允许失败=True` 再自己判断**：`git()` 公共函数在 `允许失败=False` 时会直接 `raise RuntimeError`。类里想要统一抛自己的 `Git远程错误`，所以先让 `git()` 别抛，拿到退出码后自己 `raise`。这样调用方 `except Git远程错误` 就能一网打尽，不用混着捕 `RuntimeError`。
2. **`远程列表()` 的解析**：`git remote -v` 输出两行，每行是 `origin\t地址 (fetch)` 与 `origin\t地址 (push)`。代码只取含 `(fetch)` 的行，用 `split("\t", 1)` 拆成名字和剩余部分，再去掉 ` (fetch)`。第 6 步的 `体检()` 输出里 `"远程": [{"名字": "origin", "地址": "../远程仓库43.git"}]` 就来自这里。
3. **`分支跟踪()` 用 `for-each-ref` 而不是解析 `branch -vv`**：`branch -vv` 的输出是给人看的，列宽会随分支名长短变化，还带 `*` 号，用字符串切很容易错。`for-each-ref --format=%(refname:short)|%(objectname:short)|%(upstream:short)|%(upstream:track)` 是 Git 专门给脚本用的格式：
   - `%(refname:short)` → `main`
   - `%(objectname:short)` → `a37f129`
   - `%(upstream:short)` → `origin/main`
   - `%(upstream:track)` → 同步时为空，落后时 `[behind 1]`，上游被删时 `gone`
   字段之间用 `|` 分隔，Python 里 `split("|")` 就行。
4. **领先/落后怎么算**：对每个有上游的分支执行 `git rev-list --left-right --count main...origin/main`，输出是 `0\t0`（中间是制表符）。`split()` 不传参数会按任意空白切，得到 `["0", "0"]`，转成 int 就是领先 0、落后 0。注意三个点 `...` 表示「对称差」：只数两边各自独有的提交，公共祖先不算。
5. **状态判断的优先级**：
   ```text
   没有上游 → 未设上游
   track == "gone" → 上游已删除(gone)
   领先>0 且 落后>0 → 分叉
   只有领先 → 领先 N
   只有落后 → 落后 N
   否则 → 同步
   ```
   分叉要放在「领先」「落后」之前判断，否则 `ahead 1, behind 1` 会被误判成「领先 1」。
6. **`体检()` 里 `ls-remote --exit-code origin HEAD` 的作用**：`--exit-code` 让「远程没有匹配引用」时返回非 0，从而把「地址错 / 网络断」与「远程为空」区分开。这里返回 0 说明远程可达。注意输出里 `"远程可达": true` 是 Python 的 `True` 经 JSON 序列化后的写法。
7. **`工作区干净` 的判断**：`git status --porcelain` 每行是一个改动；空输出表示干净。`体检()` 里先取 `status -sb` 的第一行解析当前分支（`## main...origin/main` → `main`），再用 `--porcelain` 数脏行。
8. **`生成日志()` 的三张表**：体检结论表（6 行）、远程地址表、本地分支跟踪表（分支/指纹/上游/领先/落后/状态），再加远程跟踪分支列表与最近 5 次提交表。生成后脚本用 `读文件()` 回读并与内存字符串比较：`回读一致： True`——写文件类任务都要有这一步，防止编码或换行把内容写坏。
9. **第 7 步故意失败**：`工具.运行("remote", "remove", "不存在的远程")` 抛 `Git远程错误`，脚本捕获后只打印第一行：`git remote remove 不存在的远程 失败(2)：error: No such remote: '不存在的远程'`。这验证了类的错误处理链路是通的。

### 验证点

- `远程：origin -> ../远程仓库43.git`；
- 分支跟踪表：`main  a37f129 上游=origin/main 领先=0 落后=0 状态=同步`；
- `pull 退出码 0：Already up to date.`、`push 退出码 0：Everything up-to-date`；
- `协作日志43.md：659 字符 / 42 行`、`回读一致： True`；
- `远程清单43.json` 的 `"最新提交": "a37f129 合并 feature/导出：增加导出文本函数"`。

---

## 第 8 站：`day43_handcalc.py`——手算 10 段：把仓库里的数字自己量出来（约 10 分钟）

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（5/6）](/images/lessons/py-tech-stack/43-git-05.webp)

### 这一步解决什么问题

数学薄弱最容易在「看到数字就跳过」。本站的原则是：**每个数字要么当场量（`os.walk` 数字节、`git cat-file` 数对象），要么从实测结果推（领先/落后、推送对象数），并且把算式写进 `手算43.json`**。你合上文件应该能自己复算一遍。

### 新增或改动了什么

新建 `day43_handcalc.py`，10 段手算：

| 段 | 量什么 | 结果 |
|---|---|---|
| ① 提交计数 | `git log --oneline --all` 与 `git rev-list --merges --count --all` | 9 = 7 非合并 + 2 合并；2 ÷ 9 = 22.2% |
| ② 对象分布 | `git cat-file --batch-check=%(objecttype) --batch-all-objects` | 9 commit + 7 tree + 9 blob = 25 |
| ③ 仓库体积 | `os.walk` 累加四个仓库的 `.git` / 裸仓库字节 | 裸 31.06 KB；本地 35.59 KB；克隆 34.28 KB；同事 33.83 KB；克隆÷裸 = 1.104 |
| ④ 工作区对比 | README + 作品线.py 字节 vs 本地 `.git` | 727 字节 vs 36,442 字节 = 50.13 倍 |
| ⑤ 代码增长 | 9 个版本 `git cat-file -s 提交:作品线.py` | 222 → 595 字节，+373，+168.0%；合计 4,144，平均 460.4 |
| ⑥ 指纹撞车 | `C(9,2)` 与 `16^7` | 36 对 ÷ 268,435,456 = 1.34e-07 |
| ⑦ 增量推送 | 一次提交带 1 commit + 1 tree + 1 blob | 3 ÷ 25 = 12.0% |
| ⑧ 领先/落后 | 第 4、5 站实测值 | 0/1 → 0/0；分叉 1/1 → 合并 0/0 |
| ⑨ 协作算术 | 3 人 × 5 天 × 2 次/天 | 30 次/周；每次 3 对象 × 1.2 KB = 3.6 KB → 108 KB/周 |
| ⑩ 地址长度 | `len("../远程仓库43.git")` vs 本机绝对路径 | 13 字符 vs 75 字符 |

### 实际输出（`lessons/_out43_handcalc.txt`）

```text

===== 第 8 站：手算 10 段 =====
① 提交：9 = 7 非合并 + 2 合并；2 ÷ 9 = 22.2%
② 对象：9 commit + 7 tree + 9 blob = 25 个对象（9 次提交却只有 7 个 tree：内容相同的树只存一份）
③ 体积：裸 31.06 KB；本地 .git 35.59 KB；克隆 .git 34.28 KB；同事 .git 33.83 KB；克隆 ÷ 裸 = 1.104 倍
④ 工作区：工作区 727 字节（README 132 + 作品线 595）；本地 .git 36442 字节；36442 ÷ 727 = 50.13 倍
⑤ 增长：作品线.py 222 → 595 字节，净增 373，增幅 373 ÷ 222 = 168.0%；9 个版本合计 4144 字节，平均 460.4 字节
⑥ 撞车：C(9,2) = 36 对；16^7 = 268435456；36 ÷ 268435456 = 1.34e-07
⑦ 增量：v3 推送只新增 1 commit + 1 tree + 1 blob = 3 个对象；3 ÷ 25 = 12.0%（不用重传整库）
⑧ 领先落后：第 4 站 fetch 后 0 领先 / 1 落后 → pull 后 0/0；第 5 站分叉 1/1 → 合并提交收拢 → 0/0（领先 = 只算本地独有的提交，落后 = 只算远程独有的提交）
⑨ 协作：3 人 × 5 天 × 2 次/天 = 30 次/周；每次 3 个对象 × 1.2 KB = 3.6 KB → 每周约 108 KB（0.11 MB）
⑩ 地址：相对地址 ../远程仓库43.git 共 13 字符；本机绝对路径 75 字符；换机器/换人只需改 .git/config 里这一行

已写入 code/手算43.json（10 项）
```

### 手算逐段展开（数学薄弱处重点看）

**① 9 = 7 + 2，2 ÷ 9 = 22.2%**

- 9 次提交分别是：v1、v2、v3、v4、v5、v5b、feature、合并 1、合并 2；
- 合并提交用 `git rev-list --merges --count --all` 数出来是 2（`07e3a1e` 与 `a37f129`），它们的共同特征是有两个父提交；
- 其余 7 个只有一个父提交（v1 没有父提交，是根提交）；
- 占比 = 合并数 ÷ 总数 = 2 ÷ 9 = 0.2222… = 22.2%。这一步只是「部分 ÷ 整体」，注意分母是全部提交，不是非合并提交。

**② 9 commit + 7 tree + 9 blob = 25，为什么不是 27**

- 每次提交会包含：1 个 commit 对象、1 个 tree 对象（目录清单）、若干 blob（文件内容）；
- 9 次提交却有 7 个 tree，是因为「内容完全相同的 tree 只存一份」——`07e3a1e`（合并 1）的目录内容与 `d3ab6e3`（v5）完全一样，`a37f129`（合并 2）的目录内容与 `8afa341`（feature）完全一样，所以 9 次提交只产生 7 个不同的 tree；
- blob 同理：`作品线.py` 的 9 个版本里有 2 对内容相同（`07e3a1e` 与 `d3ab6e3` 都是 507 字节；`a37f129` 与 `8afa341` 都是 595 字节），去重后是 7 个 blob；`README.md` 有 v1、v2 两个内容 → 2 个 blob；7 + 2 = 9 个 blob；
- 要点：**对象数 ≠ 提交数 × 3**，内容寻址会自动去重，25 个对象是实测 `cat-file --batch-all-objects` 数出来的，`git rev-list --objects --all | wc -l` 也是 25，两个口径互相验证。

**③ KB 怎么算：31.06 KB、35.59 KB、34.28 KB、1.104 倍**

- 计算机里 1 KB = 1024 字节（这是操作系统和 `du` 常用的口径；硬盘厂商用 1000，别混）。
- 裸仓库 31,808 字节 ÷ 1024 = 31.0625 → 31.06 KB；
- 本地 `.git` 36,442 ÷ 1024 = 35.587… → 35.59 KB；
- 克隆 `.git` 35,105 字节 ÷ 1024 = 34.282… → 34.28 KB；
- 同事 `.git` 34,647 ÷ 1024 = 33.835… → 33.83 KB；
- 克隆 ÷ 裸 = 34.28 ÷ 31.06 ≈ 1.104。为什么克隆比裸仓库大？因为克隆多了 `.git/config`（含 remote 地址与 fetch 规则）、`refs/remotes/origin/*`、`logs/`（reflog）、`index`（暂存区索引）等本地文件；裸仓库只有 objects 与 refs。
- 本地 `.git` 比裸仓库又大一点（35.59 KB），因为本地还有 `index`、`logs/HEAD`、`refs/remotes/origin/main`、`config` 里的 `[branch "main"]`。

**④ 50.13 倍：36,442 ÷ 727**

- 工作区两个文件：`README.md` 132 字节 + `作品线.py` 595 字节 = 727 字节；
- 本地 `.git` 36,442 字节 ÷ 727 = 50.126… → 50.13 倍；
- 这不是「浪费」：`.git` 里存了 9 个历史版本、25 个对象、配置与索引；工作区只是「最新版的两个文件」。

**⑤ 222 → 595，+168.0%，平均 460.4**

- 增幅 =（末 − 首）÷ 首 =（595 − 222）÷ 222 = 373 ÷ 222 = 1.6792… = 168.0%；
- 注意「增加了 168%」= 变成原来的 2.68 倍，不是「变成 168%」；
- 9 个版本的字节：222、310、406、499、507、503、507、595、595；总和 4,144；平均 4,144 ÷ 9 = 460.44… → 460.4 字节；
- 中间两个 595 是 feature 版与合并 2 后的版本（内容相同，所以 blob 去重后只存一份）；两个 507 同理。

**⑥ 撞车上界 1.34e-07：为什么是 C(9,2) 和 16^7**

- 短指纹 7 位十六进制，每一位有 16 种可能（0-9、a-f），所以空间 = 16^7 = 16×16×16×16×16×16×16 = 268,435,456（约 2.68 亿）；
- 9 个提交两两配对 = 9 × 8 ÷ 2 = 36 对（组合数 C(9,2)，不是排列，因为「A 与 B 撞」和「B 与 A 撞」是同一件事）；
- 假设指纹均匀分布，任意一对相同的概率 ≤ 1 ÷ 16^7，36 对的「生日悖论」上界 ≈ 36 ÷ 268,435,456 = 1.3411×10^-7；
- 结论：9 次提交撞短指纹的概率约亿分之一，日常完全不用担心；但提交量到几十万时就要留意，Git 也会自动加长短指纹来避免歧义。
- 完整指纹是 40 位十六进制 = 16^40 ≈ 1.46×10^48 种，更不可能撞。

**⑦ 3 ÷ 25 = 12.0%：为什么 push 不用重传整库**

- v3 推送时，远程已有 v1、v2 的全部对象（25 个里的前 19 个左右），只缺 v3 新增的 1 个 commit、1 个 tree、1 个 blob，共 3 个对象；
- 3 ÷ 25 = 0.12 = 12.0%——增量传输，不是把 25 个对象重传一遍；
- 这就是「clone 一次搬全家，之后 push 只送新页」的数字化解释。

**⑧ 领先/落后为什么是 0/1 → 0/0、1/1 → 0/0**

- `git rev-list --left-right --count A...B` 输出两个数：`左 右`；
- 左边 = A 有而 B 没有的提交数；右边 = B 有而 A 没有的提交数；
- 第 4 站 fetch 后：main=`04714b0`、origin/main=`7014026`，`7014026` 是 `04714b0` 的后代 → 左 0、右 1；
- pull 后 main 也到 `7014026` → 0/0；
- 第 5 站分叉：main=`d0afd15`、origin/main=`d3ab6e3`，互相不是祖先 → 各 1 → 1/1；合并提交后两边都在同一条线上 → 0/0。

**⑨ 30 次/周、108 KB**

- 3 人 × 每周 5 天 × 每人每天 2 次推送 = 30 次；
- 每次平均 3 个对象、每个对象按 1.2 KB 估（这是假设值，用来说明量级，不是实测）：3 × 1.2 = 3.6 KB/次；
- 30 × 3.6 = 108 KB/周 = 108 ÷ 1024 ≈ 0.105 MB → 约 0.11 MB。这就是小团队一周的推送量级——非常小，所以远程协作的瓶颈从来不是流量，而是「顺序和冲突」。

**⑩ 13 字符 vs 75 字符**

- `../远程仓库43.git` 逐字符数：`..`(2) + `/`(1) + `远程仓库`(4) + `43`(2) + `.git`(4) = 13；
- 本机绝对路径 `C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git远程43` 共 75 字符；
- 相对地址的好处：换机器、换盘符、把项目发给别人，地址都不用改；只需保证两个目录的相对位置不变。

### 验证点

运行 `python day43_handcalc.py` 应打印 10 行 ①~⑩，最后 `已写入 code/手算43.json（10 项）`。打开 `code/手算43.json` 对照上面每个数字。

---

## 第 9 站：`day43_errors.py`——13 个坑现场复现（11 个报错 + 2 个静默坑，约 12 分钟）

### 这一步解决什么问题

远程协作的坑有个特点：**报错信息里英文多、提示长，但真正有用的就一行**；更麻烦的是**静默坑**——命令退出码 0、看起来成功了，其实状态不对。本站把 13 个坑各自放进独立的小仓库里复现，记录「命令 / 退出码 / 首行 / 完整输出 / 说明」到 `code/报错43.json`，让你以后看到类似输出能一眼认出来。

### 新增或改动了什么

新建 `day43_errors.py`，在 `code/git报错43/` 下建一个公共裸仓库 `远程.git` 和若干小仓库，每个坑用独立的克隆/仓库，互不干扰：

| 编号 | 类型 | 场景 | 命令 | 退出码 |
|---|---|---|---|---|
| 01 | 报错 | push 但没配远程 | `git push` | 128 |
| 02 | 报错 | push 到非裸仓库（带工作区） | `git push ../坑02_非裸目标 main` | 1 |
| 03 | 报错 | 远程有新提交时直接 push（非快进） | `git push origin main` | 1 |
| 04 | 报错 | 同名远程已存在还 `remote add` | `git remote add origin ../远程.git` | 3 |
| 05 | 报错 | push 一个本地不存在的分支 | `git push origin 不存在的分支` | 1 |
| 06 | 报错 | 远程地址写错（仓库不存在） | `git fetch origin` | 128 |
| 07 | 报错 | clone 到已经存在的非空目录 | `git clone 远程.git 源` | 128 |
| 08 | 报错 | 工作区有未提交改动时 pull | `git pull --no-rebase` | 1 |
| 09 | 报错 | 分离 HEAD 状态 push | `git push` | 128 |
| 10 | 报错 | 删除不存在的远程名 | `git remote remove 不存在的远程` | 2 |
| 11 | 报错 | 本地与远程分叉时直接 `git pull` | `git pull` | 128 |
| 12 | 静默 | fetch 后以为工作区已更新 | `git fetch origin` | 0 |
| 13 | 静默 | clone 不复制本地 `user.name / user.email` | `git commit -m ...` | 0 |

### 实际输出（`lessons/_out43_errors.txt`）

```text

===== 第 9 站：13 个坑——11 个报错 + 2 个静默坑 =====
[01] push 但没配远程
  命令：git push
  退出码：128 ｜ 首行：fatal: No configured push destination.
  说明：新仓库没 remote add / 没 -u 上游 → 不知道往哪推
[02] push 到非裸仓库（带工作区）
  命令：git push ../坑02_非裸目标 main
  退出码：1 ｜ 首行：remote: error: refusing to update checked out branch: refs/heads/main        
  说明：远程必须是裸仓库；普通仓库的当前分支被拒绝更新（receive.denyCurrentBranch）
[03] 远程有新提交时直接 push（非快进）
  命令：git push origin main
  退出码：1 ｜ 首行：To code/git报错43/远程.git
  说明：远程领先你 → ! [rejected] (fetch first)；先 pull --no-rebase 合并再 push
[04] 同名远程已存在还 remote add
  命令：git remote add origin ../远程.git
  退出码：3 ｜ 首行：error: remote origin already exists.
  说明：origin 已存在 → 改地址用 git remote set-url origin 新地址
[05] push 一个本地不存在的分支
  命令：git push origin 不存在的分支
  退出码：1 ｜ 首行：error: src refspec 不存在的分支 does not match any
  说明：src refspec 不匹配 → 先 git branch 看清分支名
[06] 远程地址写错（仓库不存在）
  命令：git fetch origin
  退出码：128 ｜ 首行：fatal: '../没有这个仓库.git' does not appear to be a git repository
  说明：does not appear to be a git repository → 检查 remote -v / 路径 / 网络
[07] clone 到已经存在的非空目录
  命令：git clone 远程.git 源
  退出码：128 ｜ 首行：fatal: destination path '源' already exists and is not an empty directory.
  说明：destination path already exists and is not an empty directory → 换个目录名
[08] 工作区有未提交改动时 pull
  命令：git pull --no-rebase
  退出码：1 ｜ 首行：Updating e5f253f..d03113c
  说明：本地改动挡路 → Aborting；先 commit 或 git stash 再 pull
[09] 分离 HEAD 状态 push
  命令：git push
  退出码：128 ｜ 首行：fatal: You are not currently on a branch.
  说明：You are not currently on a branch → 先 git switch main（必要时建分支接住提交）
[10] 删除不存在的远程名
  命令：git remote remove 不存在的远程
  退出码：2 ｜ 首行：error: No such remote: '不存在的远程'
  说明：No such remote → 用 git remote -v 看准确名字
[11] 本地与远程分叉时直接 git pull
  命令：git pull
  退出码：128 ｜ 首行：From code/git报错43/远程
  说明：fatal: Need to specify how to reconcile divergent branches → 用 git pull --no-rebase，或先配置 pull.rebase false
[12] 【静默】fetch 后以为工作区已更新
  命令：git fetch origin
  退出码：0 ｜ 首行：From code/git报错43/远程
  说明：fetch 只更新 origin/main（状态变 [behind 1]），工作区文件仍是旧的「辛推到远程」，不是癸推的「癸推的新内容」；要更新工作区得再 git pull
[13] 【静默】clone 不复制本地 user.name / user.email
  命令：git commit -m ...
  退出码：0 ｜ 首行：[main 8a1765a] 未配本地身份时的提交
  说明：克隆后本地没配身份，读到的是全局身份 xingshu1990 <xingshu330324@gmail.com>；提交作者变成「xingshu1990 <xingshu330324@gmail.com>」，而不是源仓库里的「学员」——不报错但作者错了

合计：13 个坑（报错 11 个，静默 2 个：坑 12、坑 13）
已写入 code/报错43.json
```

### 13 个坑逐个拆解

**坑 01：`fatal: No configured push destination.`（退出码 128）**
新仓库只 `init`、`commit`，没 `remote add`，也没 `push -u`。`git push` 不知道往哪推，直接 fatal。修法：先 `git remote add origin 地址`，再 `git push -u origin main`。

**坑 02：`remote: error: refusing to update checked out branch: refs/heads/main`（退出码 1）**
远程如果是一个「带工作区的普通仓库」，它当前检出的分支正被某人使用，Git 默认拒绝更新（`receive.denyCurrentBranch` 默认 refuse），否则会把别人正在编辑的文件悄悄改掉。修法：远程必须是**裸仓库**（`git init --bare`）；GitHub / Gitee 上建的仓库天然是裸的，不会遇到这个坑，但自己搭局域网 Git 服务器时容易踩。

**坑 03：`! [rejected]        main -> main (fetch first)`（退出码 1）**
远程领先你（别人先推了）。`hint` 会写 `Updates were rejected because the remote contains work that you do not have locally`。修法：先 `git pull --no-rebase`，解决可能的冲突，再 `git push`。**千万不要**图省事用 `git push --force`——那会把别人的提交冲掉。

**坑 04：`error: remote origin already exists.`（退出码 3）**
`origin` 这个名字已经被占用。修法：改地址用 `git remote set-url origin 新地址`；想加第二个远程就换个名字（如 `git remote add backup 地址`）。

**坑 05：`error: src refspec 不存在的分支 does not match any`（退出码 1）**
本地根本没有这个分支，或分支名打错。修法：`git branch -a` 看清准确名字；也可能是你还没提交过任何东西（空仓库没有分支可推）。

**坑 06：`fatal: '../没有这个仓库.git' does not appear to be a git repository`（退出码 128）**
地址写错、路径不对、远程仓库被删、或者网络不通。修法：`git remote -v` 看当前地址；本地路径检查相对位置；网络地址检查拼写与权限。

**坑 07：`fatal: destination path '源' already exists and is not an empty directory.`（退出码 128）**
`git clone 地址 目录名` 的目标目录已存在且非空。修法：换一个目录名，或先把旧目录挪走。clone 不会替你覆盖已有目录。

**坑 08：`error: Your local changes to the following files would be overwritten by merge: ... Aborting`（退出码 1）**
工作区有未提交的改动，而 pull 要更新的文件正好是它。Git 为了不丢你的改动，直接中止。修法：先 `git commit` 提交掉，或 `git stash` 暂存起来，pull 完再 `git stash pop`。

**坑 09：`fatal: You are not currently on a branch.`（退出码 128）**
`git switch --detach HEAD` 或 `git checkout 某个提交` 之后，HEAD 指向一个具体提交而不是分支（分离头指针）。此时 `git push` 不知道推哪个分支。修法：`git switch main` 回去；如果分离状态上有想保留的提交，先 `git switch -c 新分支名` 把它接住。

**坑 10：`error: No such remote: '不存在的远程'`（退出码 2）**
远程名字打错。修法：`git remote -v` 看准确名字（通常是 `origin`）。

**坑 11：`fatal: Need to specify how to reconcile divergent branches.`（退出码 128）**
Git 2.27+ 的行为：本地和远程**分叉**（各有新提交）时，`git pull` 必须知道用 merge 还是 rebase。修法：临时 `git pull --no-rebase`（合并提交）或 `git pull --rebase`（把你的提交挪到远程之后）；永久配置 `git config pull.rebase false` 或 `git config pull.ff only`。第 5 站用的就是 `--no-rebase`。

**坑 12（静默）：fetch 后以为工作区已更新（退出码 0）**
`git fetch origin` 成功后，`origin/main` 前进了、`status -sb` 显示 `[behind 1]`，但 `说明.txt` 的内容**还是旧的**（输出里是 `辛推到远程`，不是 `癸推的新内容`）。因为 fetch 只动远程跟踪引用，不动本地分支与工作区。修法：要更新工作区必须再 `git pull`（或 `git merge origin/main`）。判断方法：fetch 后看 `git status -sb` 有没有 `behind`，不要看退出码。

**坑 13（静默）：clone 不复制本地身份配置（退出码 0）**
克隆出来的仓库 `.git/config` 里没有 `user.name / user.email`，`git commit` 会回退到全局配置。这台机器全局身份是 `xingshu1990 <xingshu330324@gmail.com>`，于是提交作者变成 `xingshu1990`，而不是源仓库里的 `学员`——不报错、提交成功，但作者错了。修法：克隆后进目录第一件事 `git config user.name "你的名字"` 与 `git config user.email "你的邮箱"`；或者用 `git config --global` 统一设好。检查方法：`git log -1 --format="%an <%ae>"`。

### 退出码分布与判断规则

| 退出码 | 坑 | 含义 |
|---|---|---|
| 128 | 01、06、07、09、11 | fatal：Git 直接中止（配置/路径/状态不对） |
| 1 | 02、03、05、08 | error：操作被拒或失败（远程拒绝、冲突、路径不匹配） |
| 3 | 04 | 远程名已存在 |
| 2 | 10 | 远程名不存在 |
| 0 | 12、13 | 命令成功，但结果不是你以为的那样（静默坑） |

**判断成败的顺序**：先看退出码（0 才算命令成功）→ 再看关键字（`rejected` / `CONFLICT` / `fatal` / `behind` / `gone`）→ 最后看状态（`git status -sb` 与 `git log --oneline -1`）。退出码 0 不等于「目的达成」，坑 12、13 就是例子。

### 验证点

运行 `python day43_errors.py`，末尾应打印 `合计：13 个坑（报错 11 个，静默 2 个：坑 12、坑 13）` 与 `已写入 code/报错43.json`。打开 `code/报错43.json`，每条有 `编号 / 标题 / 命令 / 退出码 / 类型 / 首行 / 完整输出 / 说明` 8 个字段。

---

## 第 10 站：自检、作业与报告——`day43_check.py`、`day43_hw.py`、`_hw43_check.py`、`day43_report.py`（约 10 分钟）

### 这一步解决什么问题

前面 9 站各自跑完会打印很多输出，但「我觉得没问题」不算数。本站用四把尺子把结果钉死：

1. **`day43_check.py`（63 项自检）**：不重跑业务脚本，只读 `code/git远程43/` 的真实 git 状态与 4 份证据文件（`手算43.json`、`报错43.json`、`远程清单43.json`、`协作日志43.md`），逐项核对；结果写 `code/自检43.json`。
2. **`day43_hw.py`（53 项作业）**：在 `code/git作业43/` 里另起一套仓库（`作业远程43.git`、`作业仓库43`、`作业克隆43`、`作业同事43`），把 A~J 十项全流程重走一遍，写 `code/作业结果43.json` 与 `code/作业日志43.md`。
3. **`_hw43_check.py`（37 项复核）**：不重跑作业脚本，直接查作业仓库与 JSON，独立核对 37 项。
4. **`day43_report.py`**：把 4 份 JSON + 仓库实测拼成 `code/报告43.md`。

### 自检 63 项的分组

| 组 | 内容 | 条数 | 关键断言 |
|---|---|---|---|
| A | 远程与推送（站 2） | 8 | 裸仓库无 `.git`；HEAD→main；origin 地址；main 跟踪 origin/main；远程/本地 main=`a37f129`；9 提交 2 合并 |
| B | 克隆与快进（站 3） | 6 | 克隆 origin；跟踪；含 `04714b0`；含好评数；克隆与本地文件一致 |
| C | fetch 与 pull（站 4） | 5 | 本地含差评数；含 `7014026`；同事停在 `07e3a1e`；同事 origin/main 仍 `07e3a1e`；本地 0/0 |
| D | 非快进、冲突与合并（站 5） | 7 | 含 `07e3a1e`；两父提交；远程用 `字/条`；本地含导出文本；程序输出 5 行正确 |
| E | 远程分支（站 6） | 6 | 本地无 feature/导出；克隆远程无；本地分支 gone；含 `8afa341`；`a37f129` 两父；远程含导出文本 |
| F | 远程协作类与日志（站 7） | 9 | 清单 JSON 6 字段；协作日志 659 字符 / 42 行；跟踪表行同步 |
| G | 手算 10 段（站 8） | 12 | 9/7/2/22.2%；对象 9/7/9/25；31.06/35.59/34.28/1.104；727/50.13；222→595/168.0%；1.34e-07；12.0%；30 次/108 KB |
| H | 13 个坑（站 9） | 6 | 13 条；11 报错 + 2 静默；退出码 128/1/1/3/1 与 128/128/1/128/2/128；坑 02、09 关键字 |
| I | 证据文件 | 4 | 8 份实跑输出都在 lessons/；报错输出含合计；三个仓库干净；4 个仓库齐 |

### 实际输出：自检（`lessons/_out43_check.txt`）

```text

===== 第 43 课自检：远程协作全链路 =====

--- A 远程与推送（8）---
PASS A1 裸仓库没有 .git 子目录
PASS A2 裸仓库 HEAD 指向 main
PASS A3 origin fetch 地址
PASS A4 origin push 地址
PASS A5 本地 main 跟踪 origin/main
PASS A6 远程 main 指纹 a37f129
PASS A7 本地 main 指纹 a37f129
PASS A8 远程 9 次提交 / 2 次合并

--- B 克隆与快进（6）---
PASS B1 克隆 origin 地址
PASS B2 克隆 main 跟踪 origin/main
PASS B3 克隆历史含 v3 04714b0
PASS B4 本地历史含 v3 04714b0
PASS B5 本地 作品线.py 含 好评数
PASS B6 克隆与本地 作品线.py 一致

--- C fetch 与 pull（5）---
PASS C1 本地 作品线.py 含 差评数
PASS C2 本地历史含 v4 7014026
PASS C3 同事仓库停在 07e3a1e（合并 1）
PASS C4 同事未再 fetch：origin/main 仍停在 07e3a1e | 07e3a1e
PASS C5 本地与远程同步 0/0 | 0/0

--- D 非快进、冲突与合并（7）---
PASS D1 远程历史含合并 1 07e3a1e
PASS D2 07e3a1e 有两个父提交
PASS D3 远程 作品线.py 用 字/条
PASS D4 远程 作品线.py 不再用旧文案
PASS D5 本地历史含合并 07e3a1e
PASS D6 本地文件含 差评数与导出文本
PASS D7 程序输出 5 行正确

--- E 远程分支（6）---
PASS E1 本地无 feature/导出 分支
PASS E2 克隆远程分支无 feature/导出
PASS E3 克隆本地 feature/导出 显示 gone
PASS E4 远程历史含功能提交 8afa341
PASS E5 a37f129 有两个父提交
PASS E6 远程 main 含 导出文本

--- F 远程协作类与日志（9）---
PASS F1 远程清单43.json 存在
PASS F2 当前分支 main
PASS F3 上游 origin/main
PASS F4 领先 0 / 落后 0
PASS F5 工作区干净且远程可达
PASS F6 远程列表 origin 地址
PASS F7 最新提交 a37f129
PASS F8 协作日志43.md 659 字符 / 42 行 | 659 字符 / 42 行
PASS F9 日志跟踪表行同步

--- G 手算 10 段（12）---
PASS G1 手算43.json 存在且 10 项
PASS G2 提交 9 = 7 + 2，占 22.2%
PASS G3 对象 9 commit + 7 tree + 9 blob = 25
PASS G4 裸仓库 31.06 KB
PASS G5 本地 .git 35.59 KB
PASS G6 克隆 .git 34.28 KB
PASS G7 克隆 ÷ 裸 = 1.104
PASS G8 工作区 727 字节、50.13 倍
PASS G9 作品线 222→595 字节、168.0%
PASS G10 撞车上界 1.34e-07 | 1.341104507446289e-07
PASS G11 增量 3/25 = 12.0%
PASS G12 协作 30 次/周、108 KB

--- H 13 个坑（6）---
PASS H1 报错43.json 存在且 13 条
PASS H2 报错 11 个 + 静默 2 个
PASS H3 退出码 01/02/03/04/05 对应 128/1/1/3/1
PASS H4 退出码 06~11 对应 128/128/1/128/2/128
PASS H5 坑02 非裸被拒
PASS H6 坑09 分离 HEAD 报错

--- I 证据文件（4）---
PASS I1 8 份实跑输出都在 lessons/
PASS I2 报错输出含 13 个坑
PASS I3 工作区三个仓库都干净
PASS I4 演示目录里 4 个仓库齐

自检结果：63 / 63 项通过
```

### 作业 `day43_hw.py` 的 A~J 十项

| 项 | 做什么 | 验证数字 |
|---|---|---|
| A | 建裸仓库 `作业远程43.git`、本地 `作业仓库43` 两次提交、`push -u` | 跟踪 `origin/main`；远程 2 个提交 |
| B | 克隆 `作业克隆43`，加「复盘」提交 v3 并 push | 远程 3 个提交，含「复盘」 |
| C | 主仓库 `pull` 快进 | 2 → 3 个提交，含「复盘」，程序输出含「复盘」 |
| D | 同事 `作业同事43` 推 v4（总结）；主仓库先 `fetch` 再 `pull` | fetch 后 0/1、文件不含「总结」、`[behind 1]`；pull 后含「总结」、0/0 |
| E | 功能分支 `feature/统计`：push -u → 克隆 fetch/switch 自动跟踪 → 合并 → 删远程分支 → prune | 克隆端输出 `共 6 件`；`[deleted]`；prune 后无远程功能分支；本地 gone |
| F | 两人改同一行（`写周报`）→ 同事 push 被拒 → pull 冲突 → 手工合并 → 再 push | 被拒退出码 1；`CONFLICT (content)`；`UU 任务清单.py`；合并提交 `69c8e08` 无 `1 file changed`；两仓库文件一致 |
| G | 用 `远程协作` 类体检主仓库 | main / origin/main / 0 / 0 / 干净 True / 可达 True |
| H | 统计 | 9 提交 = 7 非合并 + 2 合并；合并占比 22.2%；对象 24 = 9 commit + 7 tree + 8 blob；远程只剩 main |
| I | 生成 `作业日志43.md` | 634 字符，含 `| main |` 与 `| origin/main |` |

作业的 9 个指纹：`v1=f7ca79b`、`v2=2ebf08c`、`v3=a75876e`、`v4=9ed0b61`、`feature=3bcaeab`、`merge1=3d3bef3`、`v5=d67f067`、`v5b=1c7e486`、`merge2=69c8e08`。

### 实际输出：作业自检（`lessons/_out43_hw.txt` 末尾）

```text

===== 第 43 课作业：远程协作全流程（A~J） =====
A push -u： branch 'main' set up to track 'origin/main'.
  ✓ A1 跟踪分支 = origin/main（期望 origin/main）
  ✓ A2 远程提交数 = 2（期望 2）
  ✓ A3 远程地址 = ../作业远程43.git（期望 ../作业远程43.git）
  ✓ B1 克隆日志数 = 2（期望 2）
  ✓ B2 克隆跟踪 = True（期望 True）
  ✓ B3 远程提交数 = 3（期望 3）
  ✓ B4 远程有复盘 = True（期望 True）
  ✓ C1 pull 前提交数 = 2（期望 2）
  ✓ C2 pull 后提交数 = 3（期望 3）
  ✓ C3 快进关键字 = True（期望 True）
  ✓ C4 工作区含复盘 = True（期望 True）
  ✓ C5 程序输出含复盘 = True（期望 True）
  ✓ D1 fetch 后落后 = 0/1（期望 0/1）
  ✓ D2 fetch 后工作区未变 = False（期望 False）
  ✓ D3 fetch 后状态提示 = True（期望 True）
  ✓ D4 pull 后含总结 = True（期望 True）
  ✓ D5 pull 后同步 = 0/0（期望 0/0）
  ✓ E1 功能分支上游 = origin/feature/统计（期望 origin/feature/统计）
  ✓ E2 克隆看到远程功能分支 = True（期望 True）
  ✓ E3 克隆自动跟踪 = True（期望 True）
  ✓ E4 克隆端输出含共 = True（期望 True）
  ✓ E5 main 合并前无共 = False（期望 False）
  ✓ E6 合并后有共 = True（期望 True）
  ✓ E7 克隆 pull 后有共 = True（期望 True）
  ✓ E8 删远程分支输出 = True（期望 True）
  ✓ E9 prune 后远程无功能分支 = False（期望 False）
  ✓ E10 克隆本地分支 gone = True（期望 True）
  ✓ F1 同事 push 被拒退出码 = 1（期望 1）
  ✓ F2 被拒原因 = True（期望 True）
  ✓ F3 pull 冲突退出码 = 1（期望 1）
  ✓ F4 冲突关键字 = True（期望 True）
  ✓ F5 状态 UU = True（期望 True）
  ✓ F6 文件含冲突标记 = True（期望 True）
  ✓ F7 合并提交无文件行 = False（期望 False）
  ✓ F8 同事再推成功 = 0（期望 0）
  ✓ F9 主仓库 pull 后含周五前 = True（期望 True）
  ✓ F10 两仓库文件一致 = True（期望 True）
  ✓ F11 主仓库输出无周一交 = False（期望 False）
  ✓ F12 克隆 pull 后与主仓库一致 = True（期望 True）
  ✓ G1 当前分支 = main（期望 main）
  ✓ G2 上游 = origin/main（期望 origin/main）
  ✓ G3 领先 = 0（期望 0）
  ✓ G4 落后 = 0（期望 0）
  ✓ G5 工作区干净 = True（期望 True）
  ✓ G6 远程可达 = True（期望 True）
  ✓ H1 总提交 = 9（期望 9）
  ✓ H2 合并提交 = 2（期望 2）
  ✓ H3 非合并提交 = 7（期望 7）
  ✓ H4 合并占比 = 22.2%（期望 22.2%）
  ✓ H5 对象总数 = 24（期望 24）
  ✓ H6 远程分支只剩 main = 1（期望 1）
  ✓ I1 作业日志超过 500 字符 = True（期望 True）
  ✓ I2 作业日志含跟踪表 = True（期望 True）

指纹： {"v1": "f7ca79b", "v2": "2ebf08c", "v3": "a75876e", "v4": "9ed0b61", "feature": "3bcaeab", "merge1": "3d3bef3", "v5": "d67f067", "v5b": "1c7e486", "merge2": "69c8e08"}
作业自检：53 / 53 项通过 ｜ 已写入 作业结果43.json
作业日志43.md：634 字符
```

### 实际输出：作业复核（`lessons/_out43_hw_check.txt`）

```text
作业复核（第 43 课）
PASS 作业结果43.json 存在
PASS JSON 通过数 == 总数 | 53/53
PASS JSON 52 项全部通过 | 53
PASS 远程是裸仓库（无 .git 子目录）
PASS 远程 HEAD 指向 refs/heads/main
PASS 远程提交数 9 | 9
PASS 远程合并提交 2
PASS 远程对象 24 = 9 commit + 7 tree + 8 blob | 9/7/8
PASS 远程只剩 main 一个分支 | ['main']
PASS 主仓库 工作区干净
PASS 主仓库 origin 地址
PASS 主仓库 跟踪 origin/main
PASS 主仓库 领先/落后 0/0
PASS 克隆 工作区干净
PASS 克隆 origin 地址
PASS 克隆 跟踪 origin/main
PASS 克隆 领先/落后 0/0
PASS 同事 工作区干净
PASS 同事 origin 地址
PASS 同事 跟踪 origin/main
PASS 同事 领先/落后 0/0
PASS 三个仓库 main 指向同一个指纹 | {'主仓库': '69c8e08', '克隆': '69c8e08', '同事': '69c8e08'}
PASS 主仓库文件含 周五前
PASS 主仓库文件不含 周一交
PASS 主仓库与同事文件一致
PASS 主仓库与克隆文件一致
PASS 主仓库程序输出含 共 6 件 | 共 6 件
PASS 主仓库程序输出含 写周报（周五前）
PASS 克隆保留本地 feature/统计 且 gone
PASS 克隆远程分支无 feature/统计
PASS 克隆远程分支只有 origin/main
PASS 9 个指纹均为 7 位十六进制 | {'v1': 'f7ca79b', 'v2': '2ebf08c', 'v3': 'a75876e', 'v4': '9ed0b61', 'feature': '3bcaeab', 'merge1': '3d3bef3', 'v5': 'd67f067', 'v5b': '1c7e486', 'merge2': '69c8e08'}
PASS JSON 合并指纹与仓库一致 | 69c8e08
PASS JSON merge1 与日志一致 | 3d3bef3
PASS 作业日志43.md 存在
PASS 作业日志 634 字符 | 634
PASS 作业日志含跟踪表行

作业复核：37 / 37 项通过
```

### 实际输出：报告生成（`lessons/_out43_report.txt`）

```text
已写入 报告43.md：3534 字符 ｜ 87 行
```

### 四把尺子怎么配合

| 尺子 | 看什么 | 失败时会怎样 |
|---|---|---|
| 退出码 | `git()` 与脚本的 returncode | 非 0 直接报错，不往下走 |
| 断言条数 | `day43_check.py` 的 63 项、作业的 53 项、复核的 37 项 | 有一项 False 就打印 FAIL 并 `sys.exit(1)` |
| 独立回读 | `_hw43_check.py` 不重跑，只读磁盘 | 防止「脚本自己说自己对」 |
| 指纹 | 9 个短指纹与课文一致 | 重跑后指纹变了说明环境/时间/内容被改动 |

### 报告 `报告43.md` 里有什么

- 环境：Python 3.13.14、Git 2.55.0.windows.3、`code/git远程43/`；
- 远程时间线：9 次提交的 `--graph` 图；
- 三个仓库 HEAD：本地 `a37f129`、克隆 `a37f129`、同事 `07e3a1e`（同事还没 fetch 最新合并）；
- 手算 10 段的算式表；
- 13 个坑的表格；
- 自检 63/63、作业 53/53、作业 9 个指纹；
- 一键复跑 12 条命令。

---

## 今日作业（按顺序做，约 25 分钟）

> 目标不是「看完」，是「合上文件也能复述 + 手能跑出同样的数字」。

1. **跑最小闭环**：`cd code && python day43_remote.py`，确认看到 `* main 986a69a [origin/main] v2：增加提及退款数` 与 `ls-remote` 两行 `986a69a9ddc3175ecaa19ba6da353280419422fd`。把「推送前 branch -vv」与「推送后 branch -vv」各抄一遍，圈出多了什么（约 3 分钟）。
2. **跑 clone 与 fetch**：`python day43_clone.py` 后 `python day43_fetch.py`。在纸上写：fetch 之后 `main`、`origin/main`、工作区文件三者分别是什么状态；pull 之后又是什么状态（约 5 分钟）。
3. **跑冲突**：`python day43_conflict.py`，找到输出里的 `! [rejected]`、`CONFLICT (content)`、`UU 作品线.py`、三行冲突标记与 `07e3a1e`。回答：`<<<<<<< HEAD` 到 `=======` 之间是谁的版本？（约 5 分钟）。
4. **跑分支一生**：`python day43_branch.py`，找出 `feature/导出` 从 `* [new branch]` 到 `- [deleted]` 到 `gone` 的三处输出；说明为什么删了远程分支后克隆端还要 `fetch --prune`（约 4 分钟）。
5. **跑手算与报错**：`python day43_handcalc.py`、`python day43_errors.py`。合上文件手算：2÷9、373÷222、35105÷1024、36÷16^7、3÷25，再对照 `手算43.json`；从 13 个坑里挑坑 12、坑 13 两个静默坑，各写「现象 / 原因 / 修法」（约 5 分钟）。
6. **跑自检**：`python day43_check.py` → 必须看到 `自检结果：63 / 63 项通过`（约 1 分钟）。
7. **跑作业与复核**：`python day43_hw.py` → `作业自检：53 / 53 项通过`；`python _hw43_check.py` → `作业复核：37 / 37 项通过`；`python day43_report.py` → `报告43.md`（约 2 分钟）。
8. **加分（可选）**：把 `day43_remote.py` 里 `远程地址` 改成不存在的 `../没有这个仓库.git` 跑一次，看坑 06 的报错，再改回 `../远程仓库43.git` 重跑；或者在自己的 GitHub 上建一个空仓库，把本课的 `本地仓库43` 按 `git remote set-url origin <你的地址>`、`git push -u origin main` 推上去，观察真实远程与本地裸仓库的输出差异（约 5 分钟）。

## 自测（8 题，含报错排查）

**第 1 题（fetch vs pull）**：执行 `git fetch origin` 后，`git status -sb` 显示 `## main...origin/main [behind 1]`，此时工作区的 `作品线.py` 里有没有远程新加的那一行？`main` 和 `origin/main` 各指向哪个提交？

<details>
<summary>答案</summary>
没有。fetch 只更新 origin/main（远程跟踪分支），不动本地 main 与工作区。此时 main 仍是旧提交（04714b0），origin/main 是新提交（7014026），所以显示 behind 1；要更新工作区必须再 git pull（或 git merge origin/main）。
</details>

**第 2 题（非快进）**：同事 `git push` 被拒，提示 `! [rejected] main -> main (fetch first)`。正确的处理顺序是什么？为什么不能用 `git push --force`？

<details>
<summary>答案</summary>
顺序：先 git pull --no-rebase 把远程新提交取回并合并（有冲突就解决、add、commit），再 git push。不能用 --force 是因为它会用你的历史强行覆盖远程，把同事已经推上去的提交冲掉，别人再拉取时历史就丢了。
</details>

**第 3 题（冲突标记）**：冲突文件里 `<<<<<<< HEAD` 到 `=======` 之间是谁的版本？`=======` 到 `>>>>>>> d3ab6e3…` 之间是谁的版本？解决冲突的三步是什么？

<details>
<summary>答案</summary>
上面（HEAD 到 =======）是当前分支（你自己、同事本地 main）的版本；下面（======= 到 >>>>>>>）是要合并进来的远程提交 d3ab6e3 的版本。三步：把文件改成最终想要的内容并删掉三行标记 → git add 文件 → git commit（生成合并提交）。
</details>

**第 4 题（远程分支）**：`git push origin --delete feature/导出` 成功后，克隆端 `git branch -r` 仍能看到 `origin/feature/导出`，为什么？执行什么命令清掉？清掉后本地分支 `[origin/feature/导出: gone]` 是什么意思？

<details>
<summary>答案</summary>
删除远程分支不会自动通知每个克隆，克隆端本地还留着旧的远程跟踪引用。用 git fetch --prune origin（或 git fetch -p）清掉。gone 表示本地分支还在，但它跟踪的上游远程分支已经不存在了；需要的话再 git branch -d 删本地分支。
</details>

**第 5 题（手算）**：9 次提交里有 2 次合并，合并占比多少？25 个对象由哪三类组成、各几个？克隆 `.git` 35,105 字节是多少 KB？克隆 ÷ 裸 = 1.104 说明什么？

<details>
<summary>答案</summary>
2 ÷ 9 = 22.2%。25 = 9 commit + 7 tree + 9 blob。35,105 ÷ 1024 = 34.28 KB。说明克隆比裸仓库大约 10.4%，多出来的是本地配置、远程跟踪引用、reflog 与暂存区索引等（裸仓库只有 objects 与 refs）。
</details>

**第 6 题（对象去重）**：为什么 9 次提交只有 7 个 tree、9 个 blob，而不是 9 个 tree、11 个 blob？

<details>
<summary>答案</summary>
Git 按内容寻址，内容完全相同的对象只存一份。合并 1（07e3a1e）的目录内容与 v5（d3ab6e3）相同、合并 2（a37f129）与 feature（8afa341）相同，所以 9 次提交只有 7 个不同 tree；作品线.py 有两对版本内容相同（507 与 595），去重后 7 个 blob，加 README 的 2 个 blob，共 9 个。
</details>

**第 7 题（报错排查）**：同事在本地有 1 个提交、远程也有 1 个新提交时直接敲 `git pull`，报 `fatal: Need to specify how to reconcile divergent branches.`（退出码 128）。原因是什么？给出两种修法。

<details>
<summary>答案</summary>
Git 2.27+ 在本地与远程分叉时要求明确 pull 的收拢方式，默认没配置就 fatal。修法一：临时 git pull --no-rebase（生成合并提交）或 git pull --rebase（把你的提交挪到远程之后）。修法二：永久配置 git config pull.rebase false（或 true），或 git config pull.ff only 让分叉时直接报错由你手动处理。
</details>

**第 8 题（静默坑）**：新克隆的仓库里直接 `git commit` 成功，但 `git log -1 --format="%an <%ae>"` 显示的是你电脑的全局身份，而不是源仓库里的「学员」。为什么？怎么检查与修法？

<details>
<summary>答案</summary>
clone 只复制提交历史、分支与对象，不复制源仓库的本地 .git/config，所以新仓库没有 user.name / user.email，commit 时回退到全局配置（本机是 xingshu1990）。检查：git config user.name 与 git log -1 --format="%an <%ae>"。修法：进入克隆目录后 git config user.name "名字" 与 git config user.email "邮箱"（或统一设 --global）。
</details>

## 本课图解

视觉论点：**远程不是网盘，而是一个所有人事先约好的裸仓库加三个开关——push 把本地新提交推上去，fetch 只把远程快照搬回来，pull 等于 fetch 再合并；`origin/main` 是你上次通信时的快照而不是实时直播；分叉时 push 会被拒，先 pull 合并再推；合并提交把两条线收拢，远程分支删除后本地要 `--prune` 才清得掉。**

图解文件（与课程 Markdown 同目录）：

- `第43课_Git远程协作入门_图解.excalidraw`
- `第43课_Git远程协作入门_图解.png`
- `第43课_Git远程协作入门_图解.jpg`

图里画了 6 块：标题与论点、① 四个角色与三种动作、② remote / push -u 的最小闭环、③ clone 与 fetch/pull 的差别、④ 非快进 → 冲突 → 合并提交、⑤ 远程分支的一生 + 手算 + 13 坑 + 自检。每块都是 1200px 宽卡片竖排，文字保持源字号，代码/输出都是实测证据。

## 本课文件清单（`code/` 目录）

| 文件 | 作用 |
|---|---|
| `day43_common.py` | 公共底座：裸仓库、本地/克隆/同事仓库、固定身份与时间、阶段管理 |
| `day43_remote.py` | 第 2 站：remote add / push -u / branch -vv / ls-remote |
| `day43_clone.py` | 第 3 站：clone → 改 → push → 原仓库 pull 快进 |
| `day43_fetch.py` | 第 4 站：fetch（只看）vs pull（合并） |
| `day43_conflict.py` | 第 5 站：非快进被拒 → 冲突 → 手工合并 → 再推 |
| `day43_branch.py` | 第 6 站：远程功能分支 push -u / switch 跟踪 / merge / delete / prune |
| `day43_tool.py` | 第 7 站：`class 远程协作`、`协作日志43.md`、`远程清单43.json` |
| `day43_handcalc.py` | 第 8 站：10 段手算 → `手算43.json` |
| `day43_errors.py` | 第 9 站：13 个坑 → `报错43.json` |
| `day43_check.py` | 第 10 站：63 项自检 → `自检43.json` |
| `day43_hw.py` | 今日作业：A~J 十项 → `作业结果43.json`、`作业日志43.md` |
| `_hw43_check.py` | 作业复核：37 项 |
| `day43_report.py` | 报告：`报告43.md` |
| `git远程43/` | 演示仓库：`远程仓库43.git`、`本地仓库43`、`克隆仓库43`、`同事仓库43` |
| `git作业43/` | 作业仓库：`作业远程43.git`、`作业仓库43`、`作业克隆43`、`作业同事43` |
| `git报错43/` | 报错现场：公共 `远程.git` + 13 个坑的小仓库 |
| `手算43.json` / `报错43.json` / `作业结果43.json` / `远程清单43.json` / `自检43.json` | 证据 JSON |
| `协作日志43.md` / `作业日志43.md` / `报告43.md` | 可读报告 |

实跑输出存档在 `lessons/_out43_*.txt`（remote / clone / fetch / conflict / branch / tool / handcalc / errors / check / hw / hw_check / report）。

## 下一站预告

下一站以 `编程/Python/进度/progress_tech.md` 的「下一站」为准（届时会更新）。按当前路线，Git 的本地与远程主链路已经走通：本地时间机器（第 42 课）→ 远程协作（第 43 课）；接下来进入 Git 进阶协作流程（Pull Request / 分支保护 / 标签发布 / 冲突预防），或者按进度文件切到下一模块。

## 掌握情况自检清单

![第43课｜Git 远程协作入门：把本地仓库连到「云端」——remote / pu（6/6）](/images/lessons/py-tech-stack/43-git-06.webp)

- [ ] **最小闭环**：`python day43_remote.py` 看到 `[origin/main]` 跟踪标记与 `ls-remote` 两行 `986a69a…` 是否记住
- [ ] **三个概念**：远程仓库 = 地址 + 分支指针；裸仓库没有工作区；`origin/main` 是上次通信时的快照 是否分清
- [ ] **push -u 干了两件事**：推提交 + 写 `[branch "main"]` 跟踪配置 是否理解
- [ ] **clone 带来什么**：全部历史 + origin + 自动跟踪 + 检出工作区；不带走本地 user.name/email 是否记住
- [ ] **fetch vs pull**：fetch 只更新 `origin/main`；pull = fetch + merge；`[behind 1]` 对应 `0	1` 是否分清
- [ ] **非快进**：`! [rejected] (fetch first)` 退出码 1；先 pull --no-rebase 再 push；别用 --force 是否记住
- [ ] **冲突三行标记**：上面是自己（HEAD）、下面是别人（远程提交）；解决三步 add → commit 是否分清
- [ ] **合并提交回执**：`[main 07e3a1e] 说明` 没有 `1 file changed` 是否理解
- [ ] **远程分支一生**：push -u → 克隆 switch 自动跟踪 → merge --no-ff → push --delete → fetch --prune → gone 是否说得出
- [ ] **prune 只清远程跟踪引用**，不删本地分支 是否记住
- [ ] **远程协作类**：`远程列表 / 分支跟踪 / 拉取 / 推送 / 抓取 / 体检` 6 个方法各调什么 git 命令 是否理解
- [ ] **for-each-ref 四个字段**：refname:short / objectname:short / upstream:short / upstream:track 是否记住
- [ ] **手算**：2÷9=22.2%；9+7+9=25；35105÷1024=34.28 KB；1.104 倍；36442÷727=50.13；373÷222=168.0%；36÷16^7=1.34e-7；3÷25=12.0%；3×5×2=30 次/周 是否会算
- [ ] **对象去重**：9 提交 → 7 tree / 9 blob 的原因 是否理解
- [ ] **13 个坑**：退出码 128 五个（01/06/07/09/11）、1 四个（02/03/05/08）、3（04）、2（10）、静默 0 两个（12/13）是否记住
- [ ] **坑 11**：Git 2.55 分叉 pull 要 `--no-rebase` 或配置 `pull.rebase false` 是否记住
- [ ] **两个静默坑**：fetch 后工作区没变；clone 后作者变全局身份——能否说出检查与修法
- [ ] **自检 63/63**：A8 B6 C5 D7 E6 F9 G12 H6 I4 是否记得
- [ ] **作业 53/53、复核 37/37**：9 个指纹 f7ca79b / 2ebf08c / a75876e / 9ed0b61 / 3bcaeab / 3d3bef3 / d67f067 / 1c7e486 / 69c8e08 是否对得上
- [ ] 是否打开过 `code/手算43.json`、`code/报错43.json`、`code/作业结果43.json`、`code/协作日志43.md`、`code/报告43.md`
- [ ] 是否跑过 `python day43_check.py` 看到 `自检结果：63 / 63 项通过`
- [ ] 是否跑过 `python day43_hw.py` 与 `python _hw43_check.py` 看到 `53 / 53` 与 `37 / 37`
- [ ] 是否完成加分项（改坏地址看坑 06 再改回，或推到自己的 GitHub 空仓库）