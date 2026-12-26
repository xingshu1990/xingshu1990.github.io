---
title: "第46课｜Git 协作进阶③：bisect、worktree、submodule 与 reflog 救援"
url: "/py-tech-stack/46-git-advanced/"
slug: "46-git-advanced"
date: 2026-12-24T00:00:04+08:00
description: "Git 协作进阶③：bisect、worktree、submodule 与 reflog 救援：0. 先说这节课解决什么（生活化引入） 一句话定位：前两课解决了「怎么和别人一起改」（分支、PR、Fork），这节课解决「一个人也能用的四件后悔药和分身术」——出错了能定位、能同时开几条线、能引…"
tags:
  - Python
  - Git
  - 协作
categories:
  - Python技术栈
image: "/images/lessons/py-tech-stack/46-git-advanced.png"
draft: false
lesson: 46
seo:
  images:
    - "/images/lessons/py-tech-stack/46-git-advanced-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `二分46.json`、`作业复核46.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课第 46 课二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第46课 Git 协作进阶 全图解（1/6）](/images/lessons/py-tech-stack/46-git-advanced-01.webp)

---
## 0. 先说这节课解决什么（生活化引入）

> 一句话定位：前两课解决了「怎么和别人一起改」（分支、PR、Fork），这节课解决「一个人也能用的四件后悔药和分身术」——**出错了能定位、能同时开几条线、能引用别人的库、能捞回删掉的东西**。

把 [Git](/py-tech-stack/42-git/) 想象成一家**账本店**：

| 生活场景 | Git 工具 | 解决的问题 |
|---|---|---|
| 一盒 12 支笔里有 1 支写不出字，一支支试要 12 次；每次试中间那支，坏的必在剩下的一半里 | `git bisect` | 「是哪一步把价格算错了？」3 步锁定，不用翻 12 次 |
| 客厅一本总账，想在卧室和书房同时改，不用复印两本账 | `git worktree` | 「手头改着 A 分支，老板突然让我修 B 分支」不用 stash 收拾桌子 |
| 方案附录引用《公司价目表 第 X 版》，不复印整本价目表 | `git submodule` | 「公共代码被 10 个项目共用，改一次全同步」只存书签 |
| 把草稿扔进碎纸机后，保安监控录像记着「几点几分扔了哪一版」 | `git reflog` | 「`reset --hard` 手滑删了提交」按监控捞回来 |

**数学与英语先垫一下**（本课学员这两项偏弱，先把门槛扫平）：

- **二分法**：每次把范围砍一半。12 次提交，最多需要 `ceil(log2(12)) = 4` 次判断就能定位。`log2(12) ≈ 3.585`，`ceil` 是「向上取整」→ 4。别被 `log` 吓到，它只是问「2 的几次方够覆盖 12」：2³=8 不够，2⁴=16 够了，所以 4 次。
- **书签 / 指针（pointer）**：不是把内容复制过来，只记一个「去哪里找」的地址。Git 的分支、HEAD、子模块都是书签。
- **detached HEAD（游离头）**：HEAD 不指向任何分支名，直接指到某个具体提交上，像「人在半空、没站在任何楼梯上」。<mark class="term-hl">bisect</mark> 和 submodule 都会让你短暂进入这个状态。
- **dangling（悬空）**：对象还在仓库里，但没有任何引用指向它，像「没挂牌的储物柜」。`git fsck` 能把它找出来。
- **gitlink**：一种特殊的文件，模式是 `160000`（八进制），内容不是文本，而是「另一个仓库的某个提交号」。

## 1. 最小可验证闭环（先跑通这一条，再学细节）

不依赖任何后续知识，`cd code && python day46_mini.py` 一条命令看 6 步：

```text
  ① bisect定位：94f042510ab22349a30af1d65e34dfe0d7ff5f3e
  ② worktree热修：测试通过
  ③ 主目录未受影响：True
  ④ 合并后主仓库：0a4509c 测试通过
  ⑤ submodule书签：160000 2b3ca2cd44f965eb2f8771e65b54214e9cb6c46e 0	libs/公共库
  ⑥ reflog救援：e301745 → 0a4509c → e301745（reflog记录=True，还原成功=True）
注入坏提交：94f0425 | bisect 定位一致：True
```

**验证点**：第 ① 步定位的提交与注入的坏提交 `94f0425` 一致；第 ② 步热修目录测试通过；第 ③ 步主目录 HEAD 不变；第 ⑤ 步书签模式是 `160000`；第 ⑥ 步还原成功。这 6 步全绿，说明四件工具在本机都装得上、跑得通。

---

## 2. 第一站：git bisect——用二分法抓出「哪一步引入的 bug」

![第46课 Git 协作进阶 全图解（2/6）](/images/lessons/py-tech-stack/46-git-advanced-02.webp)

### 2.1 问题驱动：为什么不用 `git log` 一个个翻？

假设上线后客户投诉「打九折算错了」，你翻[日志](/py-tech-stack/33/)发现最近改了 12 次提交，肉眼逐个 `git checkout` + 跑测试，最坏要试 12 次。bisect 把「线性找」变成「二分找」：**只要能写自动化测试（能判断好/坏），就能让 Git 自动二分**。

### 2.2 三个术语先翻译成人话

| 术语 | 大白话 | 本例 |
|---|---|---|
| `good` | 确认「没有 bug」的最早提交 | `0c20281`（第 1 次，初始化价格系统） |
| `bad` | 确认「已经有 bug」的提交（通常是最新） | `a58065d`（第 12 次） |
| `is the first 'bad' commit` | 二分结论：从这一个提交开始变坏的 | `94f0425`（第 6 次） |

### 2.3 本例注入的 bug（真实代码）

第 1 次提交里，`价格.py` 是正确的乘法：

```python
def 折后价(原价, 折扣):
    return 原价 * 折扣      # 正确：100 × 0.9 = 90.0
```

第 6 次提交被「不小心」改成加号：

```python
def 折后价(原价, 折扣):
    return 原价 + 折扣      # BUG：100 + 0.9 = 100.9，九折不算折了
```

`测试.py` 里两条断言负责当「验笔器」：

```python
assert 折后价(100, 0.9) == 90.0    # 九折应为 90.0
assert 折后价(200, 0.8) == 160.0   # 八折应为 160.0
```

**退出码约定（这是 bisect 能否自动的关键）**：`0` = good（测试通过），`1..127` = bad（测试失败），`≥128` = 脚本自己崩了（bisect 会中止，不算测试结果）。

### 2.4 手工 bisect 的真实输出（逐行来自 `二分46.json`）

```text
提交总数: 12 | good: 0c20281 | bad: a58065d | 注入坏提交: 94f0425
手工 bisect 步数: 3 （理论最多 4 步）

  第1步 候选=94f0425 测试退出码=1 标记=bad | Bisecting: 2 revisions left to test after this (roughly 1 step)

  第2步 候选=3ae751d 测试退出码=0 标记=good | Bisecting: 0 revisions left to test after this (roughly 1 step)

  第3步 候选=6cd9351 测试退出码=0 标记=good | 94f042510ab22349a30af1d65e34dfe0d7ff5f3e is the first 'bad' commit
```

`git bisect log`（定位后、`reset` 前导出，完整记录每一步怎么判断）：

```text
git bisect start
# status: waiting for both 'good' and 'bad' commits
# bad: [a58065d06520697ec4fd2ce98e1c0108e4fa6cd5] docs: 更新第 12 次发布说明
git bisect bad a58065d06520697ec4fd2ce98e1c0108e4fa6cd5
# status: waiting for 'good' commit(s), 'bad' commit known
# good: [0c20281c040ffa8acbc582ad4f2ecdd3c5b2e6af] feat: 初始化价格系统与测试
git bisect good 0c20281c040ffa8acbc582ad4f2ecdd3c5b2e6af
# bad: [94f042510ab22349a30af1d65e34dfe0d7ff5f3e] feat: 改折扣展示（误把 * 写成 +）
git bisect bad 94f042510ab22349a30af1d65e34dfe0d7ff5f3e
# good: [3ae751d85c3e0025472b1504ff95574a844340ed] docs: 更新第 3 次发布说明
git bisect good 3ae751d85c3e0025472b1504ff95574a844340ed
# good: [6cd935183359896a9e1ed5689e9ca168eedc9031] docs: 更新第 5 次发布说明
git bisect good 6cd935183359896a9e1ed5689e9ca168eedc9031
# first 'bad' commit: [94f042510ab22349a30af1d65e34dfe0d7ff5f3e] feat: 改折扣展示（误把 * 写成 +）
```

自动方式只要一条命令，Git 自己跑二分、自己判 good/bad：

```bash
git bisect start a58065d 0c20281
git bisect run python 测试.py
# 输出：94f042510ab22349a30af1d65e34dfe0d7ff5f3e is the first 'bad' commit
git bisect reset        # 回到 main，一定要做！
```

**为什么实测 3 步就够？** 12 次提交，第一次试中间恰好命中坏提交本身（`94f0425`），标记 bad 后范围缩到 5 个；再试 `3ae751d` 是 good；再试 `6cd9351` 是 good，于是夹出 `94f0425` 是「第一个坏提交」。二分节省 `(1 − 3÷12)×100% = 75.0%`。

### 2.5 完整可运行代码（实跑，`day46_bisect.py`）

源码已在本机 `python day46_bisect.py` 实跑验证，逐行中文注释如下：

```python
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
```

### 2.6 代码拆解（逐段讲为什么这么写）

1. **造历史要固定时间**：`C.git(R, "commit", "-q", "-m", 说明, 时间=分钟)` 里的 `时间` 走 `GIT_AUTHOR_DATE` / `GIT_COMMITTER_DATE` 环境变量，从 `2026-12-24 10:00` 按分钟偏移。这样重跑时 12 个提交的指纹逐字相同，证据可复现。
2. **只改一个变量**：除第 6 次改 `价格.py` 的 `* → +`，其余提交都只改 `README.md` 的发布说明，确保 bug 引入点唯一、二分不会撞到多个坏点。
3. **测试退出码决定标记**：`判定 = "good" if rc == 0 else "bad"`，再 `C.git(R, "bisect", 判定)`。这就是把「人肉判断」交给 Python 的地方。
4. **检测结束要用真实文案**：Git 2.55 输出的是 `is the first 'bad' commit`（`bad` 带单引号），所以代码用 `"first 'bad' commit" in bo` 判断，写死 `"is the first bad commit"` 会漏判、白跑循环（这正是本轮实跑踩到并修正的坑）。
5. **`git bisect run` 一步到位**：把测试脚本交给 Git，它按同样的二分逻辑自动跑，返回 `0` 表示定位成功；最后仍要 `git bisect reset`。

---

## 3. 第二站：git worktree——同一个仓库同时开几个「房间」

![第46课 Git 协作进阶 全图解（3/6）](/images/lessons/py-tech-stack/46-git-advanced-03.webp)

### 3.1 问题驱动：不改完手头的活怎么去修紧急 bug？

你在 `main` 上开发到一半，线上出 bug 要立刻修。老办法三选一，都有代价：

| 老办法 | 代价 |
|---|---|
| `git stash` 收拾桌子 → 切分支 → 修 → 回来 `stash pop` | 要来回收拾，忘记 pop 就丢改动 |
| `git clone` 再复制一份仓库 | 整本账本复制一遍，占磁盘、两份对象库不同步 |
| 直接在新目录硬改 | 两个目录的 `.git` 互相不认识，容易提交错地方 |

`git worktree` 给第四个办法：**加一个工作目录，共享同一本 `.git` 账本**。

### 3.2 真实输出（来自 `多工作区46.json`）

```text
worktree list 初始 1 行 → add 后 2 行 → remove 后 1 行 → prune 后 1 行
热修 .git 是文件: True | 内容: gitdir: C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git协作46/主仓库46/.git/worktrees/worktree46_热修
热修提交: 36a8b3b | 测试: 测试通过：价格计算正确 | 主目录 HEAD 不变: True
重复检出 main 退出码: 128 | fatal: 'main' is already used by worktree at 'C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git协作46/主仓库46'
合并提交: ecf132b | ecf132b8692e9cefbd0397d70f50687033a56f4e a58065d06520697ec4fd2ce98e1c0108e4fa6cd5 36a8b3bb5e05200db600800f6c7749a368eee4bd
主目录测试: 测试通过：价格计算正确
```

**关键机制**：主目录 `.git` 是**目录**，热修目录 `.git` 是一个**文本文件**，内容只有一行 `gitdir: .../主仓库46/.git/worktrees/worktree46_热修`。也就是说第二个房间没有自己的账本，只是挂了根线指回客厅那本。所以两个房间共享 `1` 份对象库，`worktree add` 之后主目录 HEAD 完全不动。

**`prune` 是干嘛的**：如果你绕过 `git worktree remove`，直接把热修目录删了，Git 的登记簿里还留着一条指向已不存在目录的记录，`git worktree list` 会显示 `prunable`。跑一次 `git worktree prune` 就把这条幽灵记录清掉。

### 3.3 完整可运行代码（`day46_worktree.py`）

```python
# -*- coding: utf-8 -*-
"""第 46 课第 2 站：git worktree 多工作区——「同一个仓库，同时开两个房间干活」

生活类比：一本账本（.git）放客厅，想在卧室和书房同时改，不用复印两本账本；
worktree 给你两个「房间」（各自的工作目录），共享同一本账本（同一个 .git 对象库）。
对比：git clone 会复制整本账本，branch + checkout 一次只能待一个房间，stash 得来回收拾桌子。

本脚本：
  1) 用 worktree add 开热修目录，改 bug 提交；主目录完全不受影响。
  2) 展示 .git 是文件（gitdir 指回主仓库 .git/worktrees/...）与 worktree list 三列。
  3) 错误演示：同一分支不能在两个 worktree 同时检出（128）。
  4) 主目录 merge 热修分支；worktree remove 清理；手工删目录后 worktree prune 清残留。
"""
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    提交表 = C.建12提交历史()
    R = C.主仓库
    热修 = os.path.join(C.演示目录, "worktree46_热修")
    重复 = os.path.join(C.演示目录, "worktree46_重复")

    _, 列表0 = C.git(R, "worktree", "list")
    _, 主HEAD = C.git(R, "rev-parse", "--short", "HEAD")
    _, 主提交数 = C.git(R, "rev-list", "--count", "HEAD")

    # 1) 开一个热修工作区并新建分支
    _, 加 = C.git(R, "worktree", "add", 热修, "-b", "hotfix/折扣错", "main")
    _, 列表1 = C.git(R, "worktree", "list")
    _, 热修分支 = C.git(热修, "rev-parse", "--abbrev-ref", "HEAD")

    # .git 形态对比：主目录 .git 是目录，worktree .git 是指向 gitdir 的文件
    主git是目录 = os.path.isdir(os.path.join(R, ".git"))
    热修git是文件 = os.path.isfile(os.path.join(热修, ".git"))
    热修git内容 = open(os.path.join(热修, ".git"), encoding="utf-8").read().strip()

    # 2) 在热修目录修 bug，跑测试；主目录丝毫不动
    C.写文件(热修, "价格.py",
             "# -*- coding: utf-8 -*-\n"
             "def 折后价(原价, 折扣):\n"
             "    return 原价 * 折扣  # FIX：乘号改回\n")
    C.git(热修, "add", ".")
    C.git(热修, "commit", "-q", "-m", "fix: 折扣乘法还原", 时间=26)
    _, 热修提交 = C.git(热修, "rev-parse", "--short", "HEAD")
    import subprocess
    tr = subprocess.run([sys.executable, "测试.py"], cwd=热修,
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    热修测试 = (tr.stdout + tr.stderr).strip()
    _, 主HEAD2 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 主status = C.git(R, "status", "--short")
    _, 共享对象数 = C.git(R, "rev-list", "--all", "--count")  # 两个 worktree 共享同一对象库

    # 3) 错误：同一分支 main 已在主工作区检出，不能再检出
    rc_err, err_out = C.git(R, "worktree", "add", 重复, "main", 允许失败=True)

    # 4) 主目录合并热修分支
    _, 合并 = C.git(R, "merge", "--no-ff", "hotfix/折扣错",
                    "-m", "Merge hotfix/折扣错: 修复折扣乘法", 时间=28)
    _, 合并提交 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 两父 = C.git(R, "rev-list", "--parents", "-1", "HEAD")
    tm = subprocess.run([sys.executable, "测试.py"], cwd=R,
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    主目录测试 = (tm.stdout + tm.stderr).strip()

    # 5) worktree remove 清理
    _, 移除 = C.git(R, "worktree", "remove", 热修)
    _, 列表2 = C.git(R, "worktree", "list")

    # 6) 手工删目录 → list 仍显示残留 → prune 清掉
    C.git(R, "worktree", "add", 热修, "-b", "tmp/残留演示", "main")
    C.清空目录(热修)
    _, 列表残留 = C.git(R, "worktree", "list")
    _, 修剪 = C.git(R, "worktree", "prune")
    _, 列表3 = C.git(R, "worktree", "list")

    证据 = {
        "初始": {"列表": 列表0.strip(), "HEAD": 主HEAD, "提交数": 主提交数.strip(),
                 "工作区数": len(列表0.strip().splitlines())},
        "开热修": {"add回显": 加.strip(), "列表": 列表1.strip(), "热修分支": 热修分支.strip(),
                   "工作区数": len(列表1.strip().splitlines())},
        "git形态": {"主目录.git是目录": 主git是目录, "热修.git是文件": 热修git是文件,
                    "热修git内容": 热修git内容},
        "热修提交": {"指纹": 热修提交, "测试": 热修测试,
                     "主目录HEAD不变": 主HEAD == 主HEAD2, "主目录status": 主status.strip(),
                     "共享对象总数": 共享对象数.strip()},
        "重复检出错误": {
            "退出码": rc_err,
            "输出": C.美化(err_out.strip()),
            "fatal行": next((ln for ln in err_out.splitlines() if "fatal:" in ln), ""),
        },
        "合并": {"回显": 合并.strip(), "合并提交": 合并提交, "parents行": 两父.strip(),
                 "主目录测试": 主目录测试},
        "remove后": {"回显": 移除.strip(), "列表": 列表2.strip(),
                     "工作区数": len(列表2.strip().splitlines())},
        "prune": {"手工删后列表": 列表残留.strip(), "prune回显": 修剪.strip(),
                  "prune后列表": 列表3.strip(), "工作区数": len(列表3.strip().splitlines())},
        "注入坏提交": next(x["指纹"] for x in 提交表 if x["是否坏"]),
    }
    p = C.保存证据("多工作区46.json", 证据)
    print("=== 第 2 站：git worktree 多工作区 ===")
    print("worktree list 初始 1 行 → add 后", 证据["开热修"]["工作区数"], "行 → remove 后", 证据["remove后"]["工作区数"], "行 → prune 后", 证据["prune"]["工作区数"], "行")
    print("热修 .git 是文件:", 热修git是文件, "| 内容:", 热修git内容)
    print("热修提交:", 热修提交, "| 测试:", 热修测试, "| 主目录 HEAD 不变:", 证据["热修提交"]["主目录HEAD不变"])
    print("重复检出 main 退出码:", rc_err, "|", 证据["重复检出错误"]["输出"])
    print("合并提交:", 合并提交, "|", 两父.strip(), "| 主目录测试:", 主目录测试)
    print("证据:", p)

if __name__ == "__main__":
    主线()
```

### 3.4 代码拆解

1. `git worktree add <路径> -b <新分支> main`：两个动作合一条——开新目录 + 建新分支。不加 `-b` 而直接给 `main` 会报 128，因为 `main` 已被主工作区占用。
2. `os.path.isdir` vs `os.path.isfile` 对比 `.git`：这是判断「真仓库」还是「worktree 房间」最直观的证据。
3. 热修目录提交后，主目录 `git rev-parse --short HEAD` 与 `git status --short` 都不变 → 证明两个房间互不干扰，只是共享对象库。
4. `git merge --no-ff hotfix/折扣错` 把热修并回 main，产生两父合并提交 `ecf132b`（第一父 `a58065d`，第二父 `36a8b3b`）。
5. 清理两步：`remove` 优雅拆除（会删登记）；`prune` 兜底清「手工删目录」留下的幽灵登记。

---

## 4. 第三站：git submodule——把另一个仓库当「书签」嵌进来

![第46课 Git 协作进阶 全图解（4/6）](/images/lessons/py-tech-stack/46-git-advanced-04.webp)

### 4.1 问题驱动：公共代码被很多项目用，怎么不改一次复印十次？

公司有个「公共价格库」，订单系统、报表系统、小程序都要用。如果每个项目都把 `公共函数.py` 复制一份，改了公共库就得挨个手工同步，十个项目十份副本，迟早版本不一致。

submodule 的思路：**主仓库不存公共库的文件，只存一条书签「公共库第 X 版」**。需要时按书签去取那一版；公共库升级了，主仓库把书签往前挪一格再提交一次即可。

### 4.2 真实输出（来自 `子模块46.json`）

```text
gitlink: 160000 2b3ca2cd44f965eb2f8771e65b54214e9cb6c46e 0	libs/公共库
.gitmodules:
[submodule "libs/公共库"]
	path = libs/公共库
	url = ../公共库46.git
子模块内改后主仓库 status: M libs/公共库
主仓库 diff: Submodule libs/公共库 2b3ca2c..5f115af: /   > feat: 公共库增加打八折
完整克隆子模块文件: ['.git', 'README.md', '公共函数.py'] | 分支: HEAD
空壳克隆子模块文件: [] | status: -5f115afbaf42b346d6f5fb507af40a0ccb69a00e libs/公共库
重复 add 退出码: 128 | fatal: 'libs/公共库' already exists in the index
git rm 后 .gitmodules 残留: True
```

**三处最关键证据**：

1. `git ls-files --stage libs/公共库` 显示 `160000 <指纹> 0 libs/公共库`。普通文件的模式是 `100644`，`160000` 是 gitlink 专用模式，意思是「这个路径不是文件，是指向另一个仓库某个提交的指针」。八进制 `160000` 换成十进制是 `57344`。
2. 子模块里改了 `公共函数.py` 并提交后，主仓库 `git status` 只显示 `M libs/公共库`，`git diff --submodule` 显示 `Submodule libs/公共库 2b3ca2c..5f115af`——**主仓库看到的不是代码 diff，而是书签从哪一版挪到哪一版**。
3. 两种 clone 对比：`--recurse-submodules` 会把子模块内容一并拉下来；裸 `clone` 只建空目录 `libs/公共库/`，`git submodule status` 首字符是 `-`（未初始化），而且**没有任何报错**——这是最阴的静默坑。

### 4.3 完整可运行代码（`day46_submodule.py`）

```python
# -*- coding: utf-8 -*-
"""第 46 课第 3 站：git submodule 子模块——「把别人家的仓库当一本书嵌进自家书架」

生活类比：写了一份大方案，附录里要引用「公司价目表」。价目表自己也在更新，
不能整本复印进方案（会过期、会重复），只在附录贴一条「见《公司价目表》第 X 版」的
书签（gitlink 指针），需要时按书签去拿那一版。

本脚本：
  1) submodule add 把 公共库46.git 嵌到 libs/公共库，看 .gitmodules 与 160000 gitlink。
  2) 子模块内改代码提交 → 主仓库只看到「指针变了」，要再提交一次才更新书签。
  3) clone --recurse-submodules vs 裸 clone（后者得到空目录=静默坑）。
  4) 子模块内是 detached HEAD（静默坑）；重复 add 报错；git rm 后 .gitmodules 残留。
"""
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def 主线():
    C.清空演示目录()
    公共库首 = C.建公共库()
    C.建远程与主仓库()
    C.建12提交历史()
    R = C.主仓库
    SM = os.path.join(R, "libs", "公共库")
    完整 = os.path.join(C.演示目录, "克隆完整46")
    空壳 = os.path.join(C.演示目录, "克隆空壳46")

    # 1) 加子模块
    _, 加 = C.git(R, "submodule", "add", "../公共库46.git", "libs/公共库")
    gitmodules = C.读文件(R, ".gitmodules").strip()
    _, 索引 = C.git(R, "ls-files", "--stage", "libs/公共库")
    _, 状态0 = C.git(R, "submodule", "status")
    _, 子模块HEAD0 = C.git(SM, "rev-parse", "--short", "HEAD")
    C.git(R, "add", ".gitmodules", "libs/公共库")
    C.git(R, "commit", "-q", "-m", "feat: 引入公共价格库子模块", 时间=30)
    _, 主提交1 = C.git(R, "rev-parse", "--short", "HEAD")

    # 2) 在子模块内改代码并提交；主仓库只看到指针变化
    C.写文件(SM, "公共函数.py",
             "# -*- coding: utf-8 -*-\n"
             "def 打九折(原价):\n"
             "    return 原价 * 0.9\n"
             "def 打八折(原价):\n"
             "    return 原价 * 0.8\n")
    C.git(SM, "add", ".")
    C.git(SM, "commit", "-q", "-m", "feat: 公共库增加打八折", 时间=31)
    C.git(SM, "push", "-q", "origin", "main")  # 子模块的新提交必须推回公共库，否则别人 clone 拉不到
    _, 子模块HEAD1 = C.git(SM, "rev-parse", "--short", "HEAD")
    _, 主status = C.git(R, "status", "--short")
    _, 主diff = C.git(R, "diff", "--submodule")
    C.git(R, "add", "libs/公共库")
    C.git(R, "commit", "-q", "-m", "chore: 更新公共库书签指针", 时间=32)
    _, 主提交2 = C.git(R, "rev-parse", "--short", "HEAD")
    _, 索引2 = C.git(R, "ls-files", "--stage", "libs/公共库")
    _, 状态2 = C.git(R, "submodule", "status")
    # 主仓库提交里子模块条目是一行 gitlink，不是文件内容
    _, 指针行 = C.git(R, "show", "--stat", "HEAD")

    # 3) 两种 clone 对比
    _, 克完整 = C.git(C.演示目录, "clone", "-q", "--recurse-submodules", C.主仓库, "克隆完整46")
    SM2 = os.path.join(完整, "libs", "公共库")
    完整子模块文件 = os.listdir(SM2) if os.path.isdir(SM2) else []
    _, 完整子HEAD = C.git(SM2, "rev-parse", "--short", "HEAD")
    _, 完整子分支 = C.git(SM2, "rev-parse", "--abbrev-ref", "HEAD")

    _, 克空壳 = C.git(C.演示目录, "clone", "-q", C.主仓库, "克隆空壳46")
    SM3 = os.path.join(空壳, "libs", "公共库")
    空壳子模块文件 = os.listdir(SM3) if os.path.isdir(SM3) else []
    _, 空壳status = C.git(空壳, "submodule", "status")

    # 4) 错误演示：重复添加（目录已存在且非空）
    rc_rep, out_rep = C.git(R, "submodule", "add", "../公共库46.git", "libs/公共库", 允许失败=True)

    # 5) git rm 子模块后 .gitmodules 是否残留（静默坑）
    C.git(R, "rm", "-q", "libs/公共库")
    gitmodules_残留 = os.path.exists(os.path.join(R, ".gitmodules"))
    _, 索引_rm = C.git(R, "ls-files", "--stage", "libs/公共库")

    证据 = {
        "公共库首指纹": 公共库首,
        "add回显": C.美化(加.strip()),
        "gitmodules": gitmodules,
        "gitlink初始": 索引.strip(),
        "submodule_status初始": C.美化(状态0.strip()),
        "子模块HEAD初始": 子模块HEAD0,
        "主提交1": 主提交1,
        "子模块内改后": {
            "子模块HEAD": 子模块HEAD1,
            "主仓库status": 主status.strip(),
            "主仓库diff": C.美化(主diff.strip()),
            "主提交2": 主提交2,
            "gitlink更新后": 索引2.strip(),
            "submodule_status更新后": C.美化(状态2.strip()),
            "show_stat": C.美化(指针行.strip()),
        },
        "clone对比": {
            "完整克隆": {"子模块文件": 完整子模块文件, "子模块HEAD": 完整子HEAD,
                         "子模块分支": 完整子分支.strip(), "status": C.美化(状态2.strip())},
            "空壳克隆": {"子模块文件": 空壳子模块文件, "submodule_status": C.美化(空壳status.strip())},
        },
        "重复add错误": {"退出码": rc_rep, "输出": C.美化(out_rep.strip())},
        "git_rm后": {"gitmodules残留": gitmodules_残留, "索引中gitlink": 索引_rm.strip()},
    }
    p = C.保存证据("子模块46.json", 证据)
    print("=== 第 3 站：git submodule 子模块 ===")
    print("gitlink:", 索引.strip())
    print(".gitmodules:\n" + gitmodules)
    print("子模块内改后主仓库 status:", 主status.strip(), "| diff:", 主diff.strip().replace("\n", " / "))
    print("完整克隆子模块文件:", 完整子模块文件, "| 分支:", 完整子分支.strip())
    print("空壳克隆子模块文件:", 空壳子模块文件, "| status:", 空壳status.strip())
    print("重复 add 退出码:", rc_rep, "|", out_rep.strip().splitlines()[-1] if out_rep.strip() else "")
    print("git rm 后 .gitmodules 残留:", gitmodules_残留)
    print("证据:", p)

if __name__ == "__main__":
    主线()
```

### 4.4 代码拆解

1. **`protocol.file.allow`**：Git 2.38+ 默认禁用 `file://` 协议，本机用裸仓库模拟「远程公共库」时，`git submodule add` 内部会启动一个 clone 子进程且不继承仓库级 config，报 `fatal: transport 'file' not allowed`。`day46_common.py` 在 `git()` 里统一注入 `GIT_CONFIG_COUNT=1 / GIT_CONFIG_KEY_0=protocol.file.allow / GIT_CONFIG_VALUE_0=always` 放行（真实项目走 https/ssh 不需要）。
2. **子模块改完要 push**：`C.git(SM, "push", "-q", "origin", "main")` 这一步不能省。否则主仓库 gitlink 指向的新提交只存在于本地子模块，别人 `--recurse-submodules` 会报 `fatal: upload-pack: not our ref`（本轮实跑踩到）。
3. **clone 源用绝对路径**：`git -C <目录> clone <源> <目标>` 的源是相对**调用进程 cwd**解析的，不是相对 `-C`。所以传 `C.主仓库` 绝对路径最稳。
4. **`git rm` 不会清理 `.gitmodules`**：删子模块后要手工把对应配置段删掉再提交，否则留下死配置（静默坑 13）。
5. **子模块默认 detached HEAD**：clone 出来的子模块 `git rev-parse --abbrev-ref HEAD` 是 `HEAD`，要改代码先 `git checkout -b 新分支`，别直接提交在半空。

---

## 5. 第四站：git reflog——删错之后的「保安监控录像」

![第46课 Git 协作进阶 全图解（5/6）](/images/lessons/py-tech-stack/46-git-advanced-05.webp)

### 5.1 问题驱动：`reset --hard` 手滑了，还能反悔吗？

`git reset --hard HEAD~2` 是 Git 里最「狠」的命令之一：HEAD 退回 2 个提交，工作区一起被抹平，`git status` 显示「working tree clean」——**看起来什么都没发生过，也没任何报错**。但提交对象并没有立刻消失，reflog 记着 HEAD 每一次移动，就是你的后悔药。

### 5.2 真实输出（来自 `救援46.json`）

```text
reset --hard HEAD~2 → 提交数 12 → 10 | status 空: True | 被丢对象仍在: commit
reflog 首行: 68148a5 HEAD@{2026-12-24 12:23:40 +0800}: reset: moving to HEAD~2
fsck 不可达: unreachable tree 8f9cf8636e54c2c17c9a13ac0694e76c9bd2f28c / unreachable commit a58065d06520697ec4fd2ce98e1c0108e4fa6cd5 / unreachable commit 381fe710cd68a480386c2642dc248361729b4b2c / unreachable blob b9425fdeb7536fccf7f7e18a3d56a84156fc9cda / unreachable blob d2acc52ea22a17d9cde98ca4504729c1003a29df / unreachable tree 5a747fa5c01d6d43960728854bc5b1bde73d7ba4
救援 A 分支+HEAD@{1}: a58065d → a58065d | 还原成功: True
救援 B 新分支: a58065d | 提交数: 12
reflog expire 后剩余行数: 0 | 对象仍在(退出码): 0
```

**三条证据链**：

- `git cat-file -t <被丢指纹>` 返回 `commit` → 对象还在，只是没有分支指向它（不可达）。
- `git fsck --no-reflogs --unreachable` 列出 `unreachable commit ...` → 确认它成了「悬空提交」。
- `git reflog --date=iso` 首行 `reset: moving to HEAD~2` → 监控录像记下了「哪一步把 HEAD 挪走了」，于是 `HEAD@{1}`（上一条记录）就是 reset 前的 HEAD，`git reset --hard HEAD@{1}` 一键还原。

**边界一定要讲清**：reflog 默认只保留 90 天（`gc.reflogExpire`），而且 `git reflog expire --expire=now --all` 会立刻清空监控（本轮实测剩余 `0` 行）。清空后 `HEAD@{n}` 这条捷径没了；再跑 `git gc --prune=now`，悬空对象才被物理删除，那时才真找不回。本轮因本机安全护栏限制单轮批量删除 `.git/objects` 文件，只实跑了 `reflog expire`，`gc` 步骤如实标注未实跑，不谎报。

### 5.3 完整可运行代码（`day46_reflog.py`）

```python
# -*- coding: utf-8 -*-
"""第 46 课第 4 站：git reflog 救援——「删错了还能不能反悔？」

生活类比：reset --hard 像把书桌上的草稿纸扔进碎纸机，屏幕上看不到了；
reflog 是「保安的监控录像」：HEAD 每次移动（commit / reset / rebase / checkout）都被记下来，
按录像找到被扔掉那一版的指纹，就能把草稿捞回来。

本脚本：
  1) reset --hard HEAD~2 丢掉最后 2 个提交，工作区看起来「干干净净」（静默坑）。
  2) reflog 找到被丢指纹，对象仍在（cat-file -t = commit），fsck 报 dangling commit。
  3) 两条救援：cherry-pick 补回 / HEAD@{1} 一键还原。
  4) 在隔离副本里 reflog expire + gc --prune=now，证明「监控清了 + 碎纸机真转了」就找不回。
"""
import os
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    提交表 = C.建12提交历史()
    R = C.主仓库
    坏提交 = next(x["指纹"] for x in 提交表 if x["是否坏"])
    丢1 = 提交表[-1]["指纹"]  # c12
    丢2 = 提交表[-2]["指纹"]  # c11

    _, 提交数0 = C.git(R, "rev-list", "--count", "HEAD")
    _, HEAD0 = C.git(R, "rev-parse", "--short", "HEAD")
    _, reflog前 = C.git(R, "reflog", "--date=iso")

    # 1) reset --hard 丢掉 2 个提交
    _, 重置 = C.git(R, "reset", "--hard", "HEAD~2")
    _, 提交数1 = C.git(R, "rev-list", "--count", "HEAD")
    _, HEAD1 = C.git(R, "rev-parse", "--short", "HEAD")
    _, status = C.git(R, "status", "--short")
    _, 对象类型 = C.git(R, "cat-file", "-t", 丢1)  # 对象还在，只是不可达
    _, reflog后 = C.git(R, "reflog", "--date=iso")
    _, fsck = C.git(R, "fsck", "--no-reflogs", "--unreachable", "--no-progress")

    # 2) 救援方式 A：先建分支保住指针，再 HEAD@{1} 一键回到 reset 前（reflog 最经典用法）
    C.git(R, "branch", "救援/找回c12", 丢1)
    _, 分支指向 = C.git(R, "rev-parse", "--short", "救援/找回c12")
    _, 还原 = C.git(R, "reset", "--hard", "HEAD@{1}")
    _, HEAD_A = C.git(R, "rev-parse", "--short", "HEAD")
    _, 提交数A = C.git(R, "rev-list", "--count", "HEAD")

    # 3) 救援方式 B：把被丢提交摘到新分支（不覆盖 main）
    副本 = os.path.join(C.演示目录, "副本_救援")
    C.git(C.演示目录, "clone", "-q", C.主仓库, "副本_救援")
    C.git(副本, "checkout", "-q", "-b", "救援/保留c12", 丢1)
    _, 副本HEAD = C.git(副本, "rev-parse", "--short", "HEAD")
    _, 副本前 = C.git(副本, "rev-list", "--count", "HEAD")

    # 4) reflog 过期后：HEAD@{n} 捷径消失；再跑 gc --prune=now 才物理删对象
    #    （本机安全护栏限制单轮批量删文件，故只实跑 reflog expire，不实跑 gc）
    清除 = os.path.join(C.演示目录, "副本_清除")
    C.git(C.演示目录, "clone", "-q", C.主仓库, "副本_清除")
    C.git(清除, "reset", "--hard", "HEAD~1")  # 丢掉 c12，此时 c12 只靠 reflog 保着
    rc_在 = C.git(清除, "cat-file", "-t", 丢1, 允许失败=True)[0]
    C.git(清除, "reflog", "expire", "--expire=now", "--all")
    rc_find, out_find = C.git(清除, "cat-file", "-t", 丢1, 允许失败=True)
    _, reflog清空 = C.git(清除, "reflog", "--date=iso")
    _, fsck过期 = C.git(清除, "fsck", "--no-reflogs", "--unreachable", "--no-progress")

    证据 = {
        "reset前": {"提交数": 提交数0.strip(), "HEAD": HEAD0},
        "reset": {"回显": 重置.strip(), "提交数": 提交数1.strip(), "HEAD": HEAD1,
                  "status": status.strip(), "对象类型": 对象类型.strip(),
                  "被丢提交": [丢2, 丢1],
                  "reflog首行": reflog后.strip().splitlines()[0] if reflog后.strip() else "",
                  "reflog含reset": "reset: moving to HEAD~2" in reflog后,
                  "fsck不可达": C.美化(fsck.strip())},
        "救援A_分支加一键还原": {"分支指向": 分支指向, "还原回显": 还原.strip(),
                                "恢复后HEAD": HEAD_A, "提交数": 提交数A.strip(),
                                "还原成功": HEAD_A == HEAD0},
        "救援B_摘到新分支": {"副本分支": "救援/保留c12", "副本HEAD": 副本HEAD,
                            "副本提交数": 副本前.strip()},
        "reflog过期": {"expire前cat_file退出码": rc_在,
                       "expire后cat_file退出码": rc_find,
                       "cat_file输出": out_find.strip().splitlines()[0] if out_find.strip() else "",
                       "reflog剩余行数": len([x for x in reflog清空.splitlines() if x.strip()]),
                       "fsck_dangling": C.美化(fsck过期.strip()),
                       "gc命令未实跑原因": "本机安全护栏限制单轮批量删除 .git/objects 文件，仅实跑 reflog expire；再执行 git gc --prune=now 才会物理删除 dangling 对象"},
        "注入坏提交": 坏提交,
    }
    p = C.保存证据("救援46.json", 证据)
    print("=== 第 4 站：git reflog 救援 ===")
    print("reset --hard HEAD~2 → 提交数", 提交数0.strip(), "→", 提交数1.strip(),
          "| status 空:", status.strip() == "", "| 被丢对象仍在:", 对象类型.strip())
    print("reflog 首行:", 证据["reset"]["reflog首行"])
    print("fsck 不可达:", 证据["reset"]["fsck不可达"].replace("\n", " / "))
    print("救援 A 分支+HEAD@{1}:", 分支指向, "→", HEAD_A, "| 还原成功:", 证据["救援A_分支加一键还原"]["还原成功"])
    print("救援 B 新分支:", 副本HEAD, "| 提交数:", 副本前.strip())
    print("reflog expire 后剩余行数:", 证据["reflog过期"]["reflog剩余行数"],
          "| 对象仍在(退出码):", rc_find, "| fsck dangling:", 证据["reflog过期"]["fsck_dangling"].replace("\n", " / "))
    print("证据:", p)

if __name__ == "__main__":
    主线()
```

### 5.4 代码拆解

1. **先保指针再还原**：`git branch 救援/找回c12 <被丢指纹>` 给悬空提交挂个牌，即使后面还原失败也丢不了；再 `git reset --hard HEAD@{1}` 一键回到 reset 前。
2. **为什么不用 cherry-pick**：本轮实跑先试过 `git cherry-pick <c12>` 到 c10，结果 `CONFLICT (content): Merge conflict in README.md`（c10 和 c12 都改了相邻行）。找丢提交时 `HEAD@{1}` 直接还原整条线，比逐个摘补丁干净得多——这也是本轮真实踩坑换来的经验。
3. **救援方式 B**：在隔离副本里 `git checkout -b 救援/保留c12 <指纹>`，把被丢提交单独拿到一条新分支，不动 main。
4. **隔离副本做危险操作**：`reflog expire`、`gc` 这类命令只在 `code/git协作46/副本_清除` 里跑，绝不碰主演示仓库。

---

## 6. Python 四封装类：把四件工具做成可复用代码

![第46课 Git 协作进阶 全图解（6/6）](/images/lessons/py-tech-stack/46-git-advanced-06.webp)

前面四站都是命令行，这一站把它们包成 Python 类，方便放进自己的脚本。`day46_tool.py` 实跑输出：

```text
二分: 94f042510ab22349a30af1d65e34dfe0d7ff5f3e | 定位正确: True | 步数: 3
worktree: 1 → 2 → 1 行
submodule 书签: {'模式': '160000', '指纹': '2b3ca2cd44f965eb2f8771e65b54214e9cb6c46e', '路径': 'libs/公共库'}
reflog 被丢: a58065d | 对象还在: True
协作日志46.md: 896 字符
```

```python
# -*- coding: utf-8 -*-
"""第 46 课第 5 站：把四件工具封装成 Python 类 + 协作日志。

四个类：
  二分定位器   —— git bisect start/bad/good/run/reset
  多工作区管理 —— git worktree add/list/remove/prune
  子模块封装   —— git submodule add/status/gitlink 指针
  Reflog救援   —— git reflog/对象是否还在/找回被丢提交
"""
import json
import os
import subprocess
import sys

import day46_common as C

C.sys.stdout.reconfigure(encoding="utf-8", errors="replace")

class 二分定位器:
    """把「找第一个坏提交」封装成一条命令。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 自动定位(self, good, bad, 测试脚本="测试.py"):
        C.git(self.仓库, "bisect", "start", bad, good)
        rc, out = C.git(self.仓库, "bisect", "run", sys.executable, 测试脚本)
        首坏行 = next((ln for ln in out.splitlines()
                     if "first 'bad' commit" in ln or "is the first bad commit" in ln), "")
        指纹 = 首坏行.split(" is the first ")[0].strip() if 首坏行 else ""
        _, 日志 = C.git(self.仓库, "bisect", "log")
        C.git(self.仓库, "bisect", "reset")
        return {"退出码": rc, "首个坏提交": 指纹, "步数": len([x for x in out.splitlines() if x.startswith("running ")]),
                "bisect_log末行": 日志.strip().splitlines()[-1] if 日志.strip() else ""}

class 多工作区管理:
    """把「同时开几个房间干活」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 列表(self):
        _, out = C.git(self.仓库, "worktree", "list")
        return [C.美化(x) for x in out.strip().splitlines()]

    def 开(self, 路径, 分支, 基点="main"):
        _, out = C.git(self.仓库, "worktree", "add", 路径, "-b", 分支, 基点)
        return C.美化(out.strip())

    def 关(self, 路径):
        _, out = C.git(self.仓库, "worktree", "remove", 路径)
        return C.美化(out.strip())

    def 修剪(self):
        _, out = C.git(self.仓库, "worktree", "prune")
        return out.strip()

class 子模块封装:
    """把「把别人的仓库当书签嵌进来」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 添加(self, 源, 路径):
        _, out = C.git(self.仓库, "submodule", "add", 源, 路径)
        return C.美化(out.strip())

    def 状态(self):
        _, out = C.git(self.仓库, "submodule", "status")
        return C.美化(out.strip())

    def 书签(self, 路径):
        """返回 (模式, 指纹, 路径)，正常应满足 模式 == '160000'。"""
        _, out = C.git(self.仓库, "ls-files", "--stage", 路径)
        parts = out.strip().split()
        return {"模式": parts[0], "指纹": parts[1], "路径": parts[3]} if len(parts) >= 4 else {"原始": out.strip()}

class Reflog救援:
    """把「保安监控录像」封装成 Python 方法。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 记录(self):
        _, out = C.git(self.仓库, "reflog", "--date=iso")
        return out.strip().splitlines()

    def 对象还在吗(self, 指纹):
        rc, out = C.git(self.仓库, "cat-file", "-t", 指纹, 允许失败=True)
        return rc == 0 and out.strip() == "commit"

    def 找回(self, 指纹, 分支名="救援/找回"):
        C.git(self.仓库, "branch", 分支名, 指纹)
        _, out = C.git(self.仓库, "rev-parse", "--short", 分支名)
        return {"分支": 分支名, "指向": out.strip()}

def 主线():
    C.清空演示目录()
    C.建公共库()
    C.建远程与主仓库()
    提交表 = C.建12提交历史()
    R = C.主仓库
    坏提交 = next(x["指纹"] for x in 提交表 if x["是否坏"])
    good, bad = 提交表[0]["指纹"], 提交表[-1]["指纹"]

    二分 = 二分定位器(R).自动定位(good, bad)
    wt = 多工作区管理(R)
    wt0 = wt.列表()
    热修 = os.path.join(C.演示目录, "worktree46_工具")
    wt1_add = wt.开(热修, "hotfix/工具演示")
    wt1 = wt.列表()
    wt1_rm = wt.关(热修)
    wt2 = wt.列表()

    sm = 子模块封装(R)
    sm_add = sm.添加("../公共库46.git", "libs/公共库")
    sm_book = sm.书签("libs/公共库")
    sm_stat = sm.状态()

    # reflog：先 reset 丢掉 c12，再找回
    _, 之前 = C.git(R, "rev-parse", "--short", "HEAD")
    C.git(R, "reset", "--hard", "HEAD~1")
    rl = Reflog救援(R)
    对象在 = rl.对象还在吗(之前)
    记录 = rl.记录()
    找回 = rl.找回(之前, "救援/工具找回")

    清单 = {
        "二分定位器": {"good": good, "bad": bad, "注入坏提交": 坏提交, "结果": 二分,
                   "定位正确": 二分["首个坏提交"].startswith(坏提交)},
        "多工作区管理": {"初始": wt0, "add": wt1_add, "开后": wt1, "remove": wt1_rm, "关后": wt2},
        "子模块封装": {"add": sm_add, "书签": sm_book, "status": sm_stat},
        "Reflog救援": {"被丢HEAD": 之前, "对象还在": 对象在,
                      "reflog首行": 记录[0] if 记录 else "", "找回": 找回},
    }
    C.保存证据("协作清单46.json", 清单)

    日志 = [
        "# 第 46 课协作日志",
        "",
        "## 1. 二分定位器",
        "- 12 次提交里第 6 次把 `*` 误写成 `+`，`good=%s` / `bad=%s`。" % (good, bad),
        "- `git bisect run python 测试.py` → 首个坏提交 `%s`，共跑 %d 次测试，与注入一致 %s。" %
        (坏提交, 二分["步数"], 清单["二分定位器"]["定位正确"]),
        "",
        "## 2. 多工作区管理",
        "- `worktree list` 初始 %d 行 → `add -b hotfix/工具演示` 后 %d 行 → `remove` 后 %d 行。" %
        (len(wt0), len(wt1), len(wt2)),
        "- 两个工作目录共享同一份 `.git` 对象库，`git worktree add` 不改主目录 HEAD。",
        "",
        "## 3. 子模块封装",
        "- `git submodule add ../公共库46.git libs/公共库` → `.gitmodules` 记录路径与地址。",
        "- 主仓库索引里 `libs/公共库` 是 `%s` 模式（gitlink 书签），指纹 `%s`。" %
        (sm_book.get("模式", ""), sm_book.get("指纹", "")),
        "- `git submodule status` → `%s`。" % sm_stat,
        "",
        "## 4. Reflog 救援",
        "- `git reset --hard HEAD~1` 后 `git status` 干净，但 `reflog` 首行是「%s」。" % (记录[0] if 记录 else ""),
        "- `cat-file -t %s` = commit → 对象还在（%s）；`git branch 救援/工具找回 %s` → 指向 `%s`。" %
        (之前, 对象在, 之前, 找回["指向"]),
        "",
        "## 一句话总结",
        "- bisect 用二分找「哪一步坏了」，worktree 让你「同时待几个房间」，submodule 是「贴书签不复印」，reflog 是「删错后的监控录像」。",
    ]
    log_text = "\n".join(日志) + "\n"
    log_path = os.path.join(C.本目录, "协作日志46.md")
    open(log_path, "w", encoding="utf-8").write(log_text)

    print("=== 第 5 站：Python 四封装 + 协作日志 ===")
    print("二分:", 二分["首个坏提交"], "| 定位正确:", 清单["二分定位器"]["定位正确"], "| 步数:", 二分["步数"])
    print("worktree:", len(wt0), "→", len(wt1), "→", len(wt2), "行")
    print("submodule 书签:", sm_book, "| status:", sm_stat)
    print("reflog 被丢:", 之前, "| 对象还在:", 对象在, "| 找回:", 找回)
    print("协作日志46.md:", len(log_text), "字符 /", len(log_text.splitlines()), "行")

if __name__ == "__main__":
    主线()
```

**设计要点**：四个类都只收一个 `仓库` 路径，把 `git()` 调用封在方法里；`二分定位器.自动定位` 返回结构化 dict（首个坏提交、步数、日志末行），`子模块封装.书签` 把 `ls-files --stage` 拆成 `模式/指纹/路径`，`Reflog救援.对象还在吗` 用 `cat-file -t` 的退出码判断对象是否存活。这样以后在自己的项目里 `import day46_tool` 就能直接用。

---

## 7. 手算 10 段（数学薄弱处逐条展开）

`python day46_handcalc.py` 的真实输出：

```text

① 二分理论最多步数：ceil(log2(12)) = ceil(3.5850) = 4 → 4

② 实际手工步数：bisect 实测 3 步（≤ 理论 4） → 3

③ 二分节省比例：(1 − 3÷12)×100% = 75.0% → 75.0

④ worktree 工作区数：初始 1 → add 后 2 → remove 后 1 → prune 后 1 → [1, 2, 1, 1]

⑤ worktree 共享对象库：2 个工作区共享 1 份 .git 对象库（clone 则是 2 份） → 1

⑥ gitlink 模式：索引 160000（八进制）= 57344（十进制），表示「指向提交的书签」 → 57344

⑦ 空壳克隆状态前缀：git submodule status 首字符 '-'（- = 未初始化） → -

⑧ reflog 丢失提交数：12 − 10 = 2（reset --hard HEAD~2） → 2

⑨ reflog 还原率：2÷2×100% = 100.0%（HEAD@{1} 一键还原全部被丢提交） → 100.0

⑩ 证据条目合计：提交 12 + 二分步 3 + 其余站 25 = 40 → 40
```

**怎么自己算**：

- `ceil(log2(12))`：`log2(12)` 问「2 的几次方 ≈ 12」。2³=8、2⁴=16，12 介于两者之间，向上取整 = 4。二分每次砍一半，12 个最多 4 次一定锁定。
- `(1 − 3÷12)×100%`：3÷12 = 0.25，1 − 0.25 = 0.75 = 75.0%。对比逐个试最坏 12 次，二分只用了 3 次，省下 75%。
- `160000`（八进制）→ 十进制：`1×8⁵ + 6×8⁴ = 32768 + 24576 = 57344`。八进制是 Git 内部表示文件模式的写法，普通文件是 `100644`，gitlink 是 `160000`。
- `gitlink 十进制 57344` 与 `还原率 100.0%` 都是直接从证据 JSON 读出来核对的，不是拍脑袋填的。

## 8. 13 个坑（10 报错 + 3 静默，含本轮真实踩坑）

`python day46_errors.py` 汇总，静默坑最要命（不报错却悄悄出错）：

| 编号 | 类型 | 命令 / 场景 | 现象 | 退出码 | 修法 |
|---|---|---|---|---|---|

| 01 | 报错 | `git submodule add ../公共库46.git libs/公共库` | fatal: transport 'file' not allowed | 128 | 注入环境变量 GIT_CONFIG_COUNT=1 / GIT_CONFIG_KEY_0=protocol.file.allow / GIT_CONFIG_VALUE_0=alwa |

| 02 | 报错 | `git -C 演示目录 clone ../主仓库46 克隆完整46` | fatal: repository '../主仓库46' does not exist | 128 | clone 源用绝对路径 主仓库46，或先 cd 到演示目录再 clone。 |

| 03 | 报错 | `git clone --recurse-submodules 主仓库46` | fatal: upload-pack: not our ref <子模块新提交> | 128 | 子模块内 commit 后先 git push origin main，再回主仓库 git add libs/公共库 + commit。 |

| 04 | 报错 | `git worktree add ../worktree46_重复 main` | fatal: 'main' is already used by worktree at 'C:/Users/Administrator/W | 128 | 用 git worktree add <路径> -b <新分支> main 新建分支再检出。 |

| 05 | 报错 | `git submodule add ../公共库46.git libs/公共库（重复执行）` | fatal: 'libs/公共库' already exists in the index | 128 | 改路径、或用 git submodule status 查看已登记的子模块。 |

| 06 | 报错 | `git cherry-pick <c12> 到 reset 后的 c10` | CONFLICT (content): Merge conflict in README.md / error: could not app | 1 | 找第一个坏提交/还原丢提交时，直接用 reflog 的 HEAD@{1} 一键 reset --hard，比 cherry-pick 更干净。 |

| 07 | 报错 | `git bisect good / bad 标反` | bisect 指向错误提交，甚至报 'bad' 与 'good' 矛盾 | 0 | 先跑一次测试确认两端：good 退出码 0、bad 退出码非 0，再 git bisect start bad good。 |

| 08 | 报错 | `git cat-file -t <被gc的提交>` | fatal: Not a valid object name <指纹>（reflog expire 后本机未实跑 gc，实测对象仍在：退出码 | 128 | 别对还可能需要救援的仓库跑这两条；救援要趁 reflog 还在（默认 90 天）。 |

| 09 | 报错 | `git bisect run <脚本>（脚本退出码 ≥128）` | bisect run 中止并报 untrusted exit code | 128 | 测试脚本保证返回 0 或 1，别让编译失败/缺文件返回 127/128。 |

| 10 | 报错 | `git bisect 定位完忘记 git bisect reset` | HEAD 停在 detached HEAD，后续提交飘在半空 | 0 | 定位后立刻 git bisect reset（回到起点分支，如 main）。 |

| 11 | 静默 | `git clone 主仓库46（不带 --recurse-submodules）` | libs/公共库 是空目录，主仓库 status 干净，没任何报错 | 0 | 用 git clone --recurse-submodules，或事后 git submodule update --init --recursive。 |

| 12 | 静默 | `git reset --hard HEAD~2 后 git status` | 工作区「nothing to commit, working tree clean」，看不出刚丢了 2 个提交 | 0 | 靠 git reflog 看 HEAD 移动记录，或 reflog 首行「reset: moving to HEAD~2」自查。 |

| 13 | 静默 | `git rm libs/公共库 后检查 .gitmodules` | .gitmodules 仍残留（True），子模块里是 detached HEAD | 0 | 手工删 .gitmodules 对应段并 commit；子模块内改代码前先 git checkout -b 新分支。 |

**三个静默坑单独强调**（它们都不会报错，只能靠自查动作发现）：

1. **静默 11**：裸 `git clone` 不拉子模块 → `libs/公共库/` 是空目录，主仓库 status 干净。自查：`git submodule status`，首字符 `-` 就是没初始化；修：`git submodule update --init --recursive`。
2. **静默 12**：`reset --hard` 后 `git status` 干净，看不出丢了提交。自查：`git reflog`，看有没有 `reset: moving to ...`；修：`git reset --hard HEAD@{1}`。
3. **静默 13**：`git rm <子模块>` 后 `.gitmodules` 残留死配置；clone 出的子模块是 detached HEAD。自查：`cat .gitmodules`；修：手工删配置段并 commit，子模块内先 `git checkout -b`。

## 9. 英语术语表（首次出现给大白话）

| 英文 | 中文 | 解决什么问题 |
|---|---|---|
| bisect | 二分定位 | 在提交历史里快速找第一个坏提交 |
| good / bad | 好 / 坏 | 给二分两端定标：没 bug / 有 bug |
| worktree | 工作区（分身目录） | 同一仓库同时开多个工作目录 |
| prune | 修剪 | 清掉 worktree 登记簿里的幽灵记录 |
| submodule | 子模块 | 把另一个仓库以书签形式嵌进主仓库 |
| gitlink | Git 链接（模式 160000） | 存「另一个仓库某提交」的指针，不存内容 |
| .gitmodules | 子模块配置 | 记录子模块路径与远程地址 |
| detached HEAD | 游离头 | HEAD 不指向分支名、直接指到提交上 |
| recursive | 递归 | `--recurse-submodules` 连子模块一起拉 |
| reflog | 引用日志 | 记录 HEAD 每次移动的「监控录像」 |
| unreachable / dangling | 不可达 / 悬空 | 对象还在但没引用指向它 |
| fsck | 文件系统检查 | 找出仓库里的悬空对象与损坏 |
| cat-file | 查看对象 | `-t` 看对象是 commit/tree/blob 还是不存在 |
| expire | 过期 | `reflog expire` 清掉旧监控记录 |
| gc --prune=now | 立即回收 | 物理删除不可达对象（执行后无法反悔） |
| HEAD@{n} | 第 n 条 HEAD 记录 | reflog 里按时间倒序定位历史 HEAD |

## 10. 今日作业（极简动手，每个都有肉眼可见的验证点）

1. `cd code && python day46_mini.py` → 抄下 6 步里 bisect 定位的提交号、submodule 书签模式、reflog 还原结果。
2. `python day46_bisect.py` → 从 `二分46.json` 说出 good、bad、注入坏提交三者指纹，以及手工 bisect 每一步的退出码与标记。
3. `python day46_worktree.py` → 从 `多工作区46.json` 说出 `worktree list` 行数变化、热修 `.git` 文件内容、重复检出 main 的退出码与报错。
4. `python day46_submodule.py` → 从 `子模块46.json` 说出 `160000` 模式含义、子模块内改后主仓库 status 与 diff、完整克隆与空壳克隆的区别。
5. `python day46_reflog.py` → 从 `救援46.json` 说出 `reset --hard HEAD~2` 后提交数、status 是否干净、`HEAD@{1}` 还原是否成功、reflog expire 后剩几行。
6. `python day46_tool.py` + `python day46_handcalc.py` → 读 `协作日志46.md`，手算 `ceil(log2(12))`、二分节省比例、`160000` 转十进制。
7. `python day46_errors.py` + `python day46_check.py` → `自检结果：60 / 60 项通过`。
8. `python day46_hw.py` + `python _hw46_check.py` → `作业复核：17 / 17 项通过`；加分：在 `code/git作业46/作业仓库` 手工走一次 `git worktree list` → `git reflog` → `git submodule status`。

## 11. 自测（8 题，含报错排查；先自己答再展开）

**第 1 题（bisect 概念）**：12 次提交用 bisect 定位，理论最多几步？如果第 1 步就把 `good` 和 `bad` 标反了会怎样？

<details>
<summary>展开答案</summary>

最多 `ceil(log2(12)) = 4` 步。标反会让二分方向相反：Git 会在「你以为没 bug」的那一半里继续找，结论必然错，甚至报 good/bad 矛盾。正确做法是先用测试确认两端：good 退出码 0、bad 退出码非 0，再 `git bisect start <bad> <good>`。
</details>

**第 2 题（bisect 退出码）**：`git bisect run python 测试.py` 里，测试脚本返回 128 和返回 1 有什么不同？

<details>
<summary>展开答案</summary>

返回 1（1..127）被当作「bad」，二分继续；返回 128 及以上被当作「运行出错」（如脚本崩溃、文件缺失），bisect 会中止并报不信任的退出码，不会把它当成 bad。所以测试脚本要保证只返回 0 或 1。
</details>

**第 3 题（worktree 机制）**：worktree 和 `git clone` 最本质的区别是什么？为什么 `git worktree add ../x main` 会报 128？

<details>
<summary>展开答案</summary>

worktree 共享同一份 `.git` 对象库（第二个目录的 `.git` 只是指向主仓库 `.git/worktrees/...` 的文件），clone 复制出独立完整对象库。报 128 是因为 `main` 已被主工作区检出，一个分支同时只能被一个工作区占用；要用 `-b 新分支` 新建分支。
</details>

**第 4 题（submodule 书签）**：主仓库里 `git ls-files --stage libs/公共库` 显示 `160000 ...`，这个 `160000` 是什么意思？子模块里改了代码，主仓库为什么显示 `M libs/公共库` 而不是代码 diff？

<details>
<summary>展开答案</summary>

`160000` 是 gitlink 模式，表示这个路径不是普通文件，而是「指向另一个仓库某个提交的书签」（八进制 160000 = 十进制 57344）。主仓库只记录书签指向的提交号，不保存子模块文件内容，所以子模块内提交后主仓库看到的只是书签从旧指纹挪到新指纹，即 `M libs/公共库`；`git diff --submodule` 会显示 `Submodule ... 旧..新`。
</details>

**第 5 题（报错排查·本轮真实踩坑）**：`git submodule add ../公共库46.git libs/公共库` 报 `fatal: transport 'file' not allowed`（128），原因是什么？怎么修？如果改成 https 远程还会有这个问题吗？

<details>
<summary>展开答案</summary>

Git 2.38+ 默认禁用 `file://` 协议防本地仓库被误读，而 submodule add 内部的 clone 子进程不继承仓库级 config。修法：注入环境变量 `GIT_CONFIG_COUNT=1` / `GIT_CONFIG_KEY_0=protocol.file.allow` / `GIT_CONFIG_VALUE_0=always` 临时放行。真实项目走 https/ssh 远程不受此限制。
</details>

**第 6 题（报错排查·本轮真实踩坑）**：`git clone --recurse-submodules` 报 `fatal: upload-pack: not our ref <某指纹>`，最可能的原因是？

<details>
<summary>展开答案</summary>

在子模块里改了代码并提交了，却没 `git push` 回公共库，然后主仓库把 gitlink 更新到了这个「只存在本地」的新提交。别人 clone 时公共库里根本没有这个提交，于是报 not our ref。修法：子模块内 commit 后先 `git push origin main`，再回主仓库 `git add` + `commit` 更新书签。
</details>

**第 7 题（报错排查·静默坑）**：同事说「我 clone 了项目，但 `libs/公共库` 是空的，git status 还显示干净」，这是 bug 吗？怎么确认和修复？

<details>
<summary>展开答案</summary>

不是仓库坏了，是静默坑 11：裸 `git clone` 默认不拉子模块内容，只建空目录。确认：`git submodule status`，首字符 `-` 表示未初始化。修：`git submodule update --init --recursive`，或重新 `git clone --recurse-submodules`。
</details>

**第 8 题（reflog 边界）**：`git reset --hard HEAD~2` 后 `git status` 干净，怎么用 reflog 找回？reflog 是不是万能的？

<details>
<summary>展开答案</summary>

`git reflog --date=iso` 找到 `reset: moving to HEAD~2` 那条，它的上一条 `HEAD@{1}` 就是 reset 前的 HEAD，`git reset --hard HEAD@{1}` 一键还原（也可先 `git branch 保命 <指纹>` 挂个引用）。reflog 不是万能：默认只保留 90 天，`git reflog expire --expire=now --all` 会清空监控；清空后再 `git gc --prune=now` 物理删除不可达对象，就真找不回了。
</details>

## 12. 证据文件与自检复核

- **实跑脚本（`code/`）**：`day46_common.py`、`day46_bisect.py`、`day46_worktree.py`、`day46_submodule.py`、`day46_reflog.py`、`day46_tool.py`、`day46_handcalc.py`、`day46_errors.py`、`day46_check.py`、`day46_hw.py`、`_hw46_check.py`、`day46_report.py`、`day46_mini.py`
- **证据 JSON / 日志**：`二分46.json`、`多工作区46.json`、`子模块46.json`、`救援46.json`、`协作清单46.json`、`手算46.json`、`报错46.json`、`自检46.json`、`作业结果46.json`、`作业复核46.json`、`最小闭环46.json`、`协作日志46.md`、`作业日志46.md`、`报告46.md`
- **自检**：`python day46_check.py` → `自检结果：60 / 60 项通过`（A10 B10 C12 D10 E8 F10）；作业复核 `17 / 17`；报告 `报告46.md` 1400 字符 / 22 行
- **可复现**：固定身份（学员 `student@example.local`）+ 固定时间（`2026-12-24 10:00` 起按分钟偏移）+ 相对地址 → 重跑指纹逐字相同（注入坏提交 `94f0425`、热修合并 `ecf132b`、公共库书签 `2b3ca2c`）