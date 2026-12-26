---
title: "第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「谁都能推 main」到「评审 + 检查 + 发布」"
url: "/py-tech-stack/44-git/"
slug: "44-git"
date: 2026-12-23T00:00:03+08:00
description: "Git 协作进阶：Pull Request、分支保护与标签发布——从「谁都能推 main」到「评审 + 检查 + 发布」：main 不是工作台，是展柜；想放东西进去，先填单（PR）、找别人签字（评审）、过体检（CI）、由机器人统一上架（合并提交），最后挂价签（标签）。"
categories:
  - Python技术栈
tags:
  - Git
  - 协作进阶
  - Python技术栈
lesson: 44
seo:
  images:
    - "/images/lessons/py-tech-stack/44-git-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业复核44.json`、`作业结果44.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。
>
> 同理，`_hw44_check.py` 等作业复核脚本为作者本地自建的核对工具，**不随源码包提供**；正文已列出全部核对项与实测输出。

> **本课图解**（点击可放大）

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（1/6）](/images/lessons/py-tech-stack/44-git-01.webp)

---

## 一句话说清本课的「最小可验证闭环」

运行 `python day44_mini.py`（脚本见本页底部下载卡片）：看到「直接推 main 被钩子拒绝（`remote: 分支保护拒绝：main 只接受 PR 合并提交…`）」→「提 <mark class="term-hl">PR</mark> 把 `feature/导出` 推到 `refs/pull/1/head`」→「0 票合并被拒」→「老李评审通过 + CI `Ran 2 tests … OK`」→「合并提交 `Merge PR #1` 推上 main」→「附注标签 `v1.1.0` 推送成功，`git describe --tags` 输出 `v1.1.0`」。这条链跑通，本课闭环就通了。

上一课（第 43 课）我们把本地仓库连到了「云端」：`push`、`pull`、`clone`、远程分支、冲突。但那时候 `main` 是**谁都能直接推**的——你本人在 main 上改一行、`git push` 就上去了。现实里的团队不是这样：`main` 是发布线，直接改会把别人的活顶掉，没测试的代码也会跟着上线。

本课给 `main` 装一扇门：**Pull Request（合并请求）**是唯一的进门方式；门上有四道闸门（非作者评审、CI 检查、不落后 main、无冲突）；出门发布要挂**标签（tag）**；出了 bug 要发补丁版，用 **cherry-pick** 把修复摘到维护分支。全部在本机用裸仓库 + 一个 `pre-receive` 钩子真实复现——它和 [Git](/py-tech-stack/42-git/)Hub 的<mark class="term-hl">分支保护</mark>规则是同一套逻辑。

## 生活化引入：公司大门为什么不能谁都能刷

想象你在一家小公司上班：

| 场景 | 没有规则时 | 有了规则之后 |
|---|---|---|
| 谁都能进机房改服务器 | 新人手一抖，线上配置被改坏 | 机房只认「两人签字 + 测试报告」的变更单 |
| 谁都能改报销标准 | 有人把标准改成随便报 | 财务发文走审批流，改完要留档 |
| 版本号随便写 | 客户装完不知道装的是哪版 | 发布必须打 `v主.次.修` 标签，标签一旦发布不许改 |

Git 里对应的三样东西：

| 生活里的东西 | Git 里的名字 | 本课怎么落地 |
|---|---|---|
| 机房门的门禁 | `pre-receive` 钩子（服务端脚本） | 远程裸仓库 `hooks/protect44.py`：main 只收「PR 合并提交」，标签只收 `v主.次.修` 附注标签 |
| 变更单 + 两人签字 | Pull Request + 评审 | 分支推到 `refs/pull/N/head`，PR 单记录评审票、CI 结果 |
| 发布留档 | 附注标签（annotated tag） | `git tag -a v1.2.0 -m "发布说明"` + `git push origin v1.2.0` |

先把本课要出现的 8 个词翻译成人话（后面会反复用）：

| 英文 | 大白话 | 一句话类比 |
|---|---|---|
| Pull Request（PR） | 「请把我的分支合进 main」的申请单 | 贴在公告栏上的变更单 |
| refs/pull/N/head | 远程上专门存「第 N 张 PR 最新代码」的位置 | 公告栏上那张单子夹着的样稿 |
| branch protection | 分支保护规则：谁能推、怎么推 | 门禁规则 |
| pre-receive hook | 推送到达远程时、落地之前运行的脚本 | 门口保安，先看证再放行 |
| review / approve | 评审 / 通过票 | 第二个签字的人 |
| CI（Continuous Integration） | 自动跑测试的检查 | 体检报告，不过关不给进门 |
| tag（标签） | 给某个提交起一个不会动的名字 | 书签，贴在某一页上 |
| semver（语义化版本） | `主.次.修` 三段数字 | 1.2.1：大改 . 加功能 . 修 bug |

> 记住本课的一句话：**main 不是工作台，是展柜；想放东西进去，先填单（PR）、找别人签字（评审）、过体检（CI）、由机器人统一上架（合并提交），最后挂价签（标签）。**

## 本课构建顺序路线表（共 10 站，约 120 分钟）

| 站 | 解决什么 | 新增内容 | 验证点 | 预计分钟 |
|---|---|---|---|---|
| 1 | 让 main 不能被随便推 | `day44_common.py` 钩子源码 + `day44_protect.py` | 6 次拒绝 + 8 次放行；`v1.0.0` 是 `tag` 对象 | 10 |
| 2 | 一张 PR 单从提出到合并 | `day44_tool.py` 的 `PR机器人` + `day44_pr.py` | PR #1 合并 `66e8552`；PR #2 CI 红灯被关 | 15 |
| 3 | 给合并提交挂发布标签 | `发布管理` 类 + `day44_tag.py` | `v1.1.0` → `66e8552`，`describe` = `v1.1.0` | 10 |
| 4 | 分支落后了怎么办 | `day44_rebase.py` | 落后 2 → `203e55f` 变基成 `14a5597` → 合并 `702795a` | 15 |
| 5 | 补丁版怎么发 | `day44_cherry.py` | `f9acc25` 摘成 `d28c11a`；`v1.2.1` 上线 | 12 |
| 6 | 把流程收进类、导出清单 | `day44_tool.py` 导出 | `PR清单44.json`、`协作日志44.md`（19 行） | 8 |
| 7 | 数字自己量、自己算 | `day44_handcalc.py` | 10 段手算；标签对象 = 128 + 说明字节 | 10 |
| 8 | 13 个坑现场复现 | `day44_errors.py` | 11 个报错 + 2 个静默，`报错44.json` | 12 |
| 9 | 自检 + 作业 + 报告 | `day44_check.py`、`day44_hw.py`、`_hw44_check.py`、`day44_report.py` | 自检 `91 / 91`；作业 `35 / 35` 复核通过 | 12 |
| 机动 | 单文件最小闭环复跑 | `day44_mini.py` | 一次跑完：拒直推 → PR → 合并 → 打标签 | 6 |

## 整体图：一道门、四道闸门、四次发布

```text
                 ┌──────────────────────────────────────────────────────────┐
                 │ 远程仓库44.git（裸仓库 + hooks/protect44.py）              │
                 │  main ──► 40a5782  Merge PR #4: 修复空列表除零             │
                 │  refs/pull/1..4/head（PR 样稿）  refs/heads/release/1.2    │
                 │  refs/tags: v1.0.0 v1.1.0 v1.2.0 v1.2.1（全是附注标签）    │
                 └───▲───────────────────────────────▲──────────────────────┘
     直接 push main │ 拒绝：只收 PR 合并提交        │ PR机器人 push main：Merge PR #N
                     │ 拒绝：轻量标签 / 坏名字 / 覆盖  │ 标签：v主.次.修 附注标签才放行
        ┌────────────┴─────────┐        ┌───────────┴──────────────┐
        │ 学员仓库44（学员）     │        │ 机器人仓库44（PR机器人）   │
        │ feature/导出 等分支    │        │ 四道闸门：非作者票 / CI /  │
        │ 版本.txt、CHANGELOG   │        │ 不落后 main / 无冲突      │
        └──────────────────────┘        └──────────────────────────┘
```

四次发布与两条线：

| 版本 | 标签指向 | 怎么来的 | 测试数 |
|---|---|---|---|
| v1.0.0 | `59f5c12` | 初始提交 | 3 |
| v1.1.0 | `66e8552` | PR #1 合并（新增 `导出文本`） | 4 |
| v1.2.0 | `702795a` | PR #3 合并（rebase 后，新增 `关键词.py`） | 6 |
| v1.2.1 | `f6c1863` | `release/1.2` 上 cherry-pick 修复 + 升版本 | 7（main） |

> 记住这张图的读法：**所有改动都从「学员仓库」的分支出发，经 `refs/pull/N/head` 进「机器人仓库」过四道闸门，由机器人以合并提交的形式推上 main；发布则是在某个 main 提交上打附注标签并推送。**

---

## 第 1 站：分支保护钩子——给 main 装一扇只认「PR 合并提交」的门

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（2/6）](/images/lessons/py-tech-stack/44-git-02.webp)

### 这一步解决什么问题

上一课 `git push origin main` 直接就上去了。要让「直接推」失败、让「PR 合并」成功，必须在远程仓库落地之前拦住它。Git 给服务端留了三个钩子，最合适的是 `pre-receive`：**每一次 push，远程在更新任何引用之前运行它；标准输入逐行给「旧指纹 新指纹 引用名」，退出码 0 放行、非 0 整次推送拒绝。**

### 新增或改动了什么

`day44_common.py` 里把钩子源码写成字符串 `钩子源码`，由 `装保护钩子()` 写进裸仓库的 `hooks/protect44.py`，再配一个两行的 `hooks/pre-receive` 外壳（Git 在 Windows 上靠 sh 启动钩子，外壳负责调 `python`）。规则一共 6 条：

| 规则 | 触发条件 | 拒绝文案 |
|---|---|---|
| 禁止删 main | `refs/heads/main` 且新指纹全 0 | 受保护分支 main 禁止删除 |
| 禁止强推/回退 main | 旧指纹非 0 且旧不是新的祖先 | 受保护分支 main 禁止强推或回退（非快进） |
| main 只收 PR 合并提交 | 新提交不是两父，或标题不是 `Merge PR #N: …` | main 只接受 PR 合并提交… |
| 合并提交必须真合并了 PR | 第二个父 ≠ `refs/pull/N/head` | 合并提交的第二个父必须是 refs/pull/N/head |
| 标签名必须是 `v主.次.修` | 不匹配 `^v\d+\.\d+\.\d+$` | 标签名必须形如 v主.次.修… |
| 标签必须是附注标签、且不可变、不可删 | 对象类型不是 `tag`，或旧指纹非 0，或新指纹全 0 | 发布标签必须是附注标签 / 标签不可变 / 禁止删除 |

钩子完整源码（`code/git协作44/远程仓库44.git/hooks/protect44.py`，逐行注释见下方拆解）：

```python
# -*- coding: utf-8 -*-
"""远程仓库的 pre-receive 钩子：分支保护 + 标签发布规则。"""
import re
import subprocess
import sys

零 = "0" * 40                                        # 全 0 指纹表示「引用不存在」（新建或删除）

def 跑(*参数):                                        # 在钩子当前目录（裸仓库）里执行 git，返回 (退出码, 输出)
    r = subprocess.run(["git", *参数], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()

def 拒绝(原因):                                       # 打印原因并以非 0 退出 → git 显示 remote: 分支保护拒绝：…
    print("分支保护拒绝：" + 原因)
    sys.exit(1)

for 行 in sys.stdin:                                  # 标准输入每一行：旧指纹 新指纹 引用名（一次 push 可能多行）
    旧, 新, 引用 = 行.split()
    if 引用 == "refs/heads/main":                     # ---------- 分支保护：main ----------
        if 新 == 零:                                   # 删除 main → 拒
            拒绝("受保护分支 main 禁止删除")
        if 旧 != 零:                                   # 旧指纹非 0 才需要检查历史（首次建 main 直接放行）
            if 跑("merge-base", "--is-ancestor", 旧, 新)[0] != 0:
                拒绝("受保护分支 main 禁止强推或回退（非快进）")
            父, 标题 = 跑("log", "-1", "--format=%P|%s", 新)[1].split("|", 1)
            编号 = re.match(r"Merge PR #(\d+): ", 标题)
            if len(父.split()) != 2 or not 编号:        # 不是两父的合并提交，或标题不合格式 → 拒
                拒绝("main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...），直接推送被拒：" + 标题)
            if 跑("rev-parse", "refs/pull/%s/head" % 编号.group(1))[1] != 父.split()[1]:
                拒绝("合并提交的第二个父必须是 refs/pull/%s/head" % 编号.group(1))
    elif 引用.startswith("refs/tags/"):               # ---------- 标签规则 ----------
        名 = 引用[len("refs/tags/"):]
        if 新 == 零:
            拒绝("发布标签禁止删除：" + 名)
        if 旧 != 零:
            拒绝("标签不可变，已存在禁止覆盖：" + 名)
        if not re.fullmatch(r"v\d+\.\d+\.\d+", 名):
            拒绝("标签名必须形如 v主.次.修（例 v1.2.0）：" + 名)
        if 跑("cat-file", "-t", 新)[1] != "tag":        # 轻量标签对象类型是 commit；附注标签才是 tag
            拒绝("发布标签必须是附注标签（git tag -a），轻量标签被拒：" + 名)
    # 其它引用（feature/* 分支、refs/pull/N/head）一律放行
```

`hooks/pre-receive` 外壳只有两行：

```sh
#!/bin/sh
exec python "$(dirname "$0")/protect44.py"
```

### 验证点：实跑 14 个动作，6 拒 8 放行

```text
===== 第 1 站：给远程仓库装上分支保护钩子 =====
--- 附注标签 v1.0.0 推送（放行） | 退出码 0
To ../远程仓库44.git
 * [new tag]         v1.0.0 -> v1.0.0
--- 直接推送 main（拒绝） | 退出码 1
remote: 分支保护拒绝：main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...），直接推送被拒：hotfix: 直接在 main 上改版本说明
To ../远程仓库44.git
 ! [remote rejected] main -> main (pre-receive hook declined)
error: failed to push some refs to '../远程仓库44.git'
--- 强推 main（拒绝） | 退出码 1
remote: 分支保护拒绝：受保护分支 main 禁止强推或回退（非快进）
--- 删除远程 main（拒绝） | 退出码 1
remote: 分支保护拒绝：受保护分支 main 禁止删除
--- 推送轻量标签 v1.0.1（拒绝） | 退出码 1
remote: 分支保护拒绝：发布标签必须是附注标签（git tag -a），轻量标签被拒：v1.0.1
--- 推送 release-1（拒绝） | 退出码 1
remote: 分支保护拒绝：标签名必须形如 v主.次.修（例 v1.2.0）：release-1
--- 强推 v1.0.0（拒绝） | 退出码 1
remote: 分支保护拒绝：标签不可变，已存在禁止覆盖：v1.0.0
v1.0.0 对象类型： tag ｜ HEAD： 59f5c12
拒绝 6 次 / 放行 8 次
```

### 拆解：钩子为什么这样写

1. **「旧指纹 新指纹 引用名」三列**：`git push` 时远程会把每个要改的引用写成一行喂给 `pre-receive`。新建引用旧指纹是全 0（`0000…`），删除引用新指纹是全 0。所以「`旧 == 零` 直接放行」就是「仓库初始化时建 main」的口子——只开一次，之后 main 存在了，任何推送都要过规则。
2. **非快进 = 强推或回退**：`git merge-base --is-ancestor 旧 新` 问的是「旧是不是新的祖先」。回退、`commit --amend`、`rebase` 之后的 main 都不满足，一律拒。这就是「受保护分支禁止 force push」的本机版。
3. **只查「新提交的尖端」**：`git log -1 --format=%P|%s 新` 取尖端提交的父列表 `%P` 和标题 `%s`。`%P` 有两个 40 位指纹就是合并提交；标题以 `Merge PR #N: ` 开头才认。再核 `refs/pull/N/head` 等于第二个父——**保证合并提交真的合并了那张 PR 的样稿，而不是随便造个两父提交混进来**。
4. **附注标签与轻量标签的对象类型不同**：`git cat-file -t` 对轻量标签返回 `commit`（它只是一个指向提交的指针），对附注标签返回 `tag`（它自己是一个独立对象，带打标签人、时间、说明）。所以「必须是 `tag`」一行就挡住了 `git tag v1.0.1` 这种随手标签。
5. **钩子退出码怎么传到屏幕**：`print` 到标准输出的内容会被 git 加上 `remote: ` 前缀转给客户端；`sys.exit(1)` 让整次推送失败，客户端看到 `! [remote rejected] … (pre-receive hook declined)`。钩子里的 `subprocess.run` 不写 `-C`，因为钩子运行时当前目录就是裸仓库本身。

---

## 第 2 站：Pull Request 最小闭环——一张单从提出到合并

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（3/6）](/images/lessons/py-tech-stack/44-git-03.webp)

### 这一步解决什么问题

门装好了，可正常干活的人怎么进门？GitHub 的做法是：**作者把分支推到远程的 `refs/pull/N/head`（PR 的样稿位置），评审人在 PR 单上投票，CI 在干净检出上跑测试，最后由「合并按钮」生成一个两父合并提交推上 main。** 本机没有网页，我们用 Python 的 `PR机器人` 类把这四步演一遍，每一步的规则写死在代码里。

### 新增或改动了什么

`day44_tool.py` 里两个类：`PR机器人`（提PR / 刷新PR / 评审 / 检查 / 合并 / 关闭 / 查看 / 清单）和 `发布管理`（下一站讲）。`day44_pr.py` 是第 2 站的剧本：先走通 PR #1（`feature/导出`），再用 PR #2（`feature/错误改动`，一条写错的断言）演示 CI 红灯。

`PR机器人.合并()` 的四道闸门，是整个协作流程的核心，逐行看：

```python
def 合并(self, 编号, 时间):
    记录 = self.读记录(编号)                                     # PR 单存在 演示目录/pr记录/PR-01.json
    if 记录["状态"] != "待评审":                                  # 已合并 / 已关闭的单不能再合
        raise PR错误("PR #%d 状态是「%s」，不能合并" % (编号, 记录["状态"]))
    有效通过 = [x for x in 记录["评审"] if x["有效"]]             # 只数有效票（作者自评的 有效=False）
    if not 有效通过:                                             # 闸门 1：至少 1 名非作者通过
        raise PR错误("PR #%d 需要至少 1 名非作者评审通过（当前有效 0 票）" % 编号)
    if not 记录["检查"] or not 记录["检查"]["通过"]:               # 闸门 2：CI 必须绿
        raise PR错误("PR #%d 的 CI 检查未通过（%s），禁止合并" % (
            编号, 记录["检查"]["摘要"] if 记录["检查"] else "还没跑检查"))
    self.跑("fetch", "origin", "--prune")                        # 先同步远程 main 与分支现状
    self._拉PR引用(编号)                                          # 再抓 refs/pull/N/head（--prune 会清掉它，必须重抓）
    rc, _ = self.跑("merge-base", "--is-ancestor", "origin/main",
                   "refs/remotes/origin/pr/%d" % 编号, 允许失败=True)
    if rc != 0:                                                  # 闸门 3：PR 必须基于最新 main
        落后 = self.跑("rev-list", "--count", "refs/remotes/origin/pr/%d..origin/main" % 编号)[1].strip()
        raise PR错误("PR #%d 源分支落后 main %s 个提交，请先 git rebase origin/main 再合并" % (编号, 落后))
    self.跑("switch", "main")
    self.跑("reset", "--hard", "origin/main")                     # 机器人工作区对齐远程 main
    rc, 输出 = self.跑("merge", "--no-ff", "--no-edit", "refs/remotes/origin/pr/%d" % 编号,
                      "-m", "Merge PR #%d: %s" % (编号, 记录["标题"]), 时间=时间, 允许失败=True)
    if rc != 0:                                                  # 闸门 4：有冲突就放弃，不改半截
        self.跑("merge", "--abort", 允许失败=True)
        raise PR错误("PR #%d 与 main 有冲突，无法自动合并" % 编号)
    rc, 推送输出 = self.跑("push", "origin", "main", 时间=时间, 允许失败=True)
    if rc != 0:                                                  # 钩子不认这个合并提交 → 抛错
        raise PR错误("PR #%d 合并提交被远程拒绝" % 编号)
    合并提交 = 短(self.工作区, "HEAD")
    记录["状态"] = "已合并"
    记录["合并提交"] = 合并提交
    self.跑("push", "origin", "--delete", 记录["源分支"], 允许失败=True)   # 合并后自动删远程 feature 分支
    self.写记录(记录)
    return 合并提交
```

`检查()` 的关键是「**干净检出 PR 的提交再跑测试**」，而不是在作者的工作区里跑：

```python
def 检查(self, 编号, 时间):
    记录 = self.读记录(编号)
    self._拉PR引用(编号)                                           # 抓 refs/pull/N/head 到 origin/pr/N
    self.跑("checkout", "--detach", "--force", "refs/remotes/origin/pr/%d" % 编号)  # 分离 HEAD 检出 PR 代码
    r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=self.工作区,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=环境)
    输出 = (r.stdout + r.stderr).strip()
    数量 = int(re.search(r"Ran (\d+) tests?", 输出).group(1))      # 从输出里抠出测试数
    失败数 = int(re.search(r"failures=(\d+)", 输出).group(1)) if "failures=" in 输出 else 0
    通过 = (r.returncode == 0)                                     # unittest 全过退出码 0
    self.跑("switch", "main")                                      # 检查完回到 main，不弄脏机器人工作区
    记录["检查"] = {"通过": 通过, "摘要": "Ran %d tests → %s" % (数量, "OK" if 通过 else "FAILED (failures=%d)" % 失败数),
                  "测试数": 数量, "失败数": 失败数}
    记录["记录"].append("检查：" + 记录["检查"]["摘要"])
    self.写记录(记录)
    return 记录["检查"]
```

### 验证点：PR #1 合并、PR #2 被 CI 拦下

```text
--- ① 开分支 feature/导出，改 5 个文件，提交
[feature/导出 6917d03] feat: 增加导出文本函数并升版本到 1.1.0
 5 files changed, 15 insertions(+), 2 deletions(-)
--- ② 提 PR #1：把 feature/导出 推到 refs/pull/1/head
To ../远程仓库44.git
 * [new reference]   feature/导出 -> refs/pull/1/head
PR #1 状态：待评审 ｜ 提交：6917d03
远程 PR 引用： 6917d0314a90ceee8fdb3daa2b2c0189d279e2a1 refs/pull/1/head
--- ③ 还没评审就点合并（第 1 道闸门拦下）
PR错误： PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）
--- ④ 作者给自己点通过（无效票，第 1 道闸门仍拦）
有效票？ False
PR错误： PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）
--- ⑤ 老李评审通过（有效票 1 张）
有效票？ True
--- ⑥ CI 检查：检出 PR 提交跑单元测试
CI： {'通过': True, '摘要': 'Ran 4 tests → OK', '测试数': 4, '失败数': 0}
--- ⑦ 合并 PR #1
合并提交： 66e8552
To ../远程仓库44.git
   59f5c12..66e8552  main -> main
- [deleted] feature/导出
--- ⑧ 学员回到 main 拉取结果并运行
Updating 59f5c12..66e8552
Fast-forward
 CHANGELOG.md     | 3 +++
 README.md        | 1 +
 test_留言工具.py | 6 +++++-
 版本.txt         | 2 +-
 留言工具.py      | 5 +++++
 5 files changed, 15 insertions(+), 2 deletions(-)
运行 留言工具.py（退出码 0）：
留言数： 5
平均字数：4.00
提及退款： 1
*   66e8552 Merge PR #1: 增加导出文本函数
|\
| * 6917d03 feat: 增加导出文本函数并升版本到 1.1.0
|/
* 59f5c12 v1.0.0：留言小助手初始版（平均字数 + 提及数）
```

PR #2 的剧本：在 `feature/错误改动` 里加了一条写错的断言 `assertEqual(提及数(样本, "退款"), 99)`，评审通过、CI 红灯、点合并被拒，最后关闭：

```text
[feature/错误改动 57cae5b] test: 补一条提及数测试（断言写错）
CI： {'通过': False, '摘要': 'Ran 5 tests → FAILED (failures=1)', '测试数': 5, '失败数': 1}
PR错误： PR #2 的 CI 检查未通过（Ran 5 tests → FAILED (failures=1)），禁止合并
PR #2 状态： 已关闭 ｜ 提交： 57cae5b
```

### 拆解：PR 到底是什么

1. **PR 不是 Git 的原生命令**，它是托管平台在 Git 之上加的一层「单据」：`refs/pull/N/head` 存样稿、一个 [JSON](/py-tech-stack/10-json/)（或数据库记录）存标题/作者/评审/CI 状态。本课用 `PR-01.json` 扮演这张单据，用 `refs/pull/N/head` 扮演样稿位置。GitHub 上你能看到 `pull/12/head` 这类引用，原理完全一样。
2. **作者自评为什么不算**：`有效 = (评审人 != 作者) and (结论 == "通过")`。自己写的代码自己说没问题，等于没评审。现实里 GitHub 也不允许给自己 PR 点 Approve。
3. **CI 必须在干净检出上跑**：作者工作区里可能有多余文件、没提交的改动，直接在他目录里跑测试结果不可信。`checkout --detach refs/remotes/origin/pr/N` 拿到的恰好是 PR 样稿那一份代码，跑出 `Ran 4 tests → OK` 才能写进单据。
4. **合并提交 `Merge PR #1: 增加导出文本函数` 长什么样**：它有两个父——第一个父是 main 原来的 `59f5c12`，第二个父是 PR 样稿 `6917d03`。所以钩子能靠「两父 + 标题 + 第二个父等于 refs/pull/1/head」认出这是一次合法的 PR 合并。`git log --graph` 里那两条斜线就是两个父。
5. **为什么合并后要删 feature 分支**：`- [deleted] feature/导出`。分支只是「指向某个提交的便签」，合并完它的使命就结束了；留着会让 `git branch -r` 越来越长。历史还在 main 里，删分支不丢代码。
6. **CI 红灯后为什么「关闭」而不是「强合」**：PR #2 的错断言是测试写错，不是功能错。正确做法是关掉这张单，回分支改对再重提——本课后面 PR #3 就是在 rebase 之后补了一个正确的版本提交才合并的。

---

## 第 3 站：标签发布——版本文件先对齐，再打附注标签 v1.1.0

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（4/6）](/images/lessons/py-tech-stack/44-git-04.webp)

### 这一步解决什么问题

代码合进 main 只是「做完了」，客户要知道「我装的是哪一版、这版改了什么」。Git 的答案是**标签**：给某个提交起一个永久的名字。本课把发布做成一个可复用的 `发布管理` 类：先核对 `版本.txt` 与要打的版本号一致、核对本地 main 就是最新 `origin/main`、再打附注标签、最后推送并生成发布说明。

### 新增或改动了什么

`day44_tool.py` 里的 `发布管理` 类：`版本文件 / 打标签 / 推送标签 / 发布 / 标签列表 / 发布说明 / 标签信息`。`day44_tag.py` 是剧本。

```python
class 发布管理:
    def 打标签(self, 版本号, 说明, 时间):
        if not re.fullmatch(r"v\d+\.\d+\.\d+", 版本号):              # 只认 v主.次.修
            raise 发布错误("版本号必须形如 v主.次.修：%s" % 版本号)
        文件版本 = self.版本文件()                                    # 读仓库里的 版本.txt
        if 版本号[1:] != 文件版本:                                    # 标签号必须与文件一致，否则拒发
            raise 发布错误("版本.txt 是 %s，标签却是 %s，两者不一致，拒绝发布" % (文件版本, 版本号))
        git(self.仓库, "fetch", "origin", "--tags")                  # 同步远程标签与 origin/main
        本地 = git(self.仓库, "rev-parse", "HEAD")[1].strip()
        远程 = git(self.仓库, "rev-parse", "origin/main")[1].strip()
        if 本地 != 远程:                                             # 本地不是最新 main → 拒发（防坑 13）
            raise 发布错误("本地 main（%s）不是最新 origin/main（%s），先 git pull --no-rebase 再发布" % (本地[:7], 远程[:7]))
        rc, _ = git(self.仓库, "rev-parse", "-q", "--verify", "refs/tags/" + 版本号, 允许失败=True)
        if rc == 0:                                                  # 标签已存在 → 拒重打（标签不可变）
            raise 发布错误("标签 %s 已存在，标签不可变，不能重打" % 版本号)
        git(self.仓库, "tag", "-a", 版本号, "-m", 说明, 时间=时间)     # -a = annotated 附注标签
        return git(self.仓库, "rev-parse", "--short", 版本号 + "^{commit}")[1].strip()  # ^{commit} 解引用到提交

    def 发布(self, 版本号, 说明, 时间):
        目标 = self.打标签(版本号, 说明, 时间)                         # 先本地打标签
        rc, 输出 = git(self.仓库, "push", "origin", 版本号, 时间=时间, 允许失败=True)  # 只推这一个标签
        if rc != 0:
            raise 发布错误("标签推送被拒：%s" % 输出)
        return {"版本号": 版本号, "说明": 说明, "目标提交": 目标, "推送输出": 美化(输出)}

    def 发布说明(self, 旧标签, 新标签):
        """两次发布之间的提交清单；--no-merges 跳过合并提交，避免同一条改动列两遍。"""
        return git(self.仓库, "log", "--no-merges", "--pretty=format:- %s", "%s..%s" % (旧标签, 新标签))[1].splitlines()
```

### 验证点：两次发布前检查拦下、v1.1.0 发布成功

```text
版本.txt： 1.1.0
本地 main 与 origin/main： 66e8552 / 66e8552

--- ① 发布前检查：版本号必须和 版本.txt 一致
发布错误： 版本.txt 是 1.1.0，标签却是 v1.1.1，两者不一致，拒绝发布

--- ② 正式发布 v1.1.0
标签推送： To ../远程仓库44.git
 * [new tag]         v1.1.0 -> v1.1.0
标签指向提交： 66e8552
标签信息： {'对象类型': 'tag', '指向提交': '66e8552', '对象字节': 170}

--- ③ 发布前检查：同一个标签不能打第二次
发布错误： 标签 v1.1.0 已存在，标签不可变，不能重打
tag v1.1.0
Tagger: 学员 <student@example.local>
Date:   Wed Dec 23 09:30:00 2026 +0800

发布 v1.1.0：新增导出文本(留言)

commit 66e85529334aae1871e7bf3b33c9b3bbc59e1805
Merge: 59f5c12 6917d03
Author: PR机器人 <pr-bot@example.local>
Date:   Wed Dec 23 09:15:00 2026 +0800

    Merge PR #1: 增加导出文本函数
发布说明（git log --no-merges v1.0.0..v1.1.0）：
  - feat: 增加导出文本函数并升版本到 1.1.0
git describe --tags： v1.1.0
标签列表（按版本从新到旧）： v1.1.0 / v1.0.0
```

### 拆解：附注标签、语义化版本、发布说明

1. **轻量标签 vs 附注标签**：`git tag v1.0.1` 只是在 `refs/tags/` 下写一个指向提交的文件，`cat-file -t` 显示 `commit`，没有打标签人、没有时间、没有说明；`git tag -a v1.1.0 -m "…"` 会新建一个 `tag` 对象，里面存 `object`（指向哪个提交）、`type commit`、`tag`（名字）、`tagger`（谁在什么时候打的）、空行、说明文字。**发布用附注标签**：能追责、能写说明、钩子能靠对象类型识别。
2. **标签对象有多大**（第 7 站会手算）：v1.0.0 = 168 字节、v1.1.0 = 170、v1.2.0 = 171、v1.2.1 = 191。它们都等于 **128 字节固定头部 + 说明文字的 UTF-8 字节数**。说明文字每多一个汉字多 3 字节，多一个英文字母多 1 字节。
3. **语义化版本 semver**：`v主.次.修`。修 bug 只加「修」（1.2.0 → 1.2.1）；加新功能加「次」并把「修」归零（1.1.0 → 1.2.0）；不兼容的大改加「主」（1.x → 2.0.0）。本课的版本轨迹：`v1.0.0`（起点）→ `v1.1.0`（PR #1 新功能）→ `v1.2.0`（PR #3 新模块）→ `v1.2.1`（release/1.2 补丁）。
4. **`版本.txt` 是干嘛的**：代码里能读到的版本号。发布脚本先核对 `版本.txt == 标签去掉 v`，不一致就拒发——防止「代码里写 1.1.0、标签打 v1.2.0」这种对不上号的事故。版本号升级放在 PR 里改（PR #1 把 `版本.txt` 从 1.0.0 改成 1.1.0），所以升版本本身也要过评审和 CI。
5. **`git describe --tags` 读法**：`v1.1.0` 表示 HEAD 正好在标签上；`v1.2.0-2-g40a5782` 表示「最近的可达标签是 v1.2.0，之后还有 2 个提交，当前提交前缀 40a5782」。不加 `--tags` 时 `git describe` 只看附注标签。
6. **发布说明用 `git log --no-merges 旧..新`**：`v1.0.0..v1.1.0` 之间只有一条非合并提交 `feat: 增加导出文本函数并升版本到 1.1.0`；`--no-merges` 把 `Merge PR #1` 那条跳过，否则同一条改动会出现两次（合并提交 + 功能提交）。v1.2.0 的说明有两条：`chore: 升版本到 1.2.0` 和 `feat: 新增关键词计数模块…`。

---

## 第 4 站：rebase——把落后 main 的分支搬到最新 main 上

### 这一步解决什么问题

团队里常见这一幕：你周一从 main 开了 `feature/关键词`，周二同事的 PR #1 合进了 main。你的分支还停在周一的 `v1.0.0` 上——**落后 main 2 个提交**。这时候点合并，会出现两种麻烦：要么合并提交把两条线拧成麻花，要么你们的改动撞在同一行。Git 给的整理工具是 `rebase`（变基）：**把你分支上的提交「摘下来」，重新接到最新 main 的顶端，像把一列积木从旧地基搬到新地基上。**

### 新增或改动了什么

`day44_rebase.py` 的剧本：从 `v1.0.0` 开出 `feature/关键词`（故意落后）→ 提 PR #3 → 老李评审通过、CI 过 → 点合并被第 3 道闸门拦下（落后 2 个提交）→ `git rebase origin/main` → 提交指纹从 `203e55f` 变成 `14a5597` → 用 `--force-with-lease` 更新 feature 分支，同时把 `refs/pull/3/head` 也强推更新 → 刷新 PR（旧评审与旧 CI 作废）→ 合并被拒（0 票）→ 补一个「升版本到 1.2.0」的提交 → 老李重新评审 → CI 通过 → 合并 `702795a` → 发布 `v1.2.0`。最后再演示一次 rebase 冲突并解决。

`刷新PR()` 里那条「新推送让旧批准作废」的规则（GitHub 上叫 Dismiss stale pull request approvals）：

```python
def 刷新PR(self, 编号, 时间):
    记录 = self.读记录(编号)
    新提交 = self._拉PR引用(编号)                        # 重新抓 refs/pull/N/head
    if 新提交 == 记录["提交"]:                           # 提交没变，什么都不做
        return False
    旧提交 = 记录["提交"]
    记录["历史"].append("提交更新：%s → %s（旧评审 %d 条、旧检查 %s 已作废）" % (
        旧提交, 新提交, len(记录["评审"]), "有" if 记录["检查"] else "无"))
    记录["提交"] = 新提交
    记录["评审"] = []                                   # 评审清零：你改了代码，之前的「LGTM」不再算数
    记录["检查"] = None                                 # CI 清零：要重新在最新代码上跑
    记录["状态"] = "待评审"
    self.写记录(记录)
    return True
```

### 验证点：落后被拒 → rebase → 指纹变化 → 重新评审 → 合并

```text
--- ② 提 PR #3、老李评审通过、CI 跑过
PR #3 提交： 203e55f
CI： {'通过': True, '摘要': 'Ran 5 tests → OK', '测试数': 5, '失败数': 0}
--- ③ 点合并：分支落后 main，被第 4 道闸门拦下
落后 main 的提交数： 2
PR错误： PR #3 源分支落后 main 2 个提交，请先 git rebase origin/main 再合并
--- ④ 学员把 feature/关键词 变基到 origin/main
Rebasing (1/1)
Successfully rebased and updated refs/heads/feature/关键词.
14a5597 feat: 新增关键词计数模块（关键词.py + 单元测试）
66e8552 Merge PR #1: 增加导出文本函数
6917d03 feat: 增加导出文本函数并升版本到 1.1.0
59f5c12 v1.0.0：留言小助手初始版（平均字数 + 提及数）
变基前提交： 203e55f → 变基后提交： 14a5597 （指纹变了，内容一样）
--- ⑤ 用 --force-with-lease 更新 feature 分支，同时更新 refs/pull/3/head
To ../远程仓库44.git
 + 203e55f...14a5597 feature/关键词 -> feature/关键词 (forced update)
To ../远程仓库44.git
 + 203e55f...14a5597 HEAD -> refs/pull/3/head (forced update)
--- ⑥ 刷新 PR：提交一变，旧评审和旧 CI 全部作废（dismiss stale reviews）
提交是否变化： True ｜ 状态： 待评审 ｜ 评审： 0 条 ｜ 检查： None
历史： ['提交更新：203e55f → 14a5597（旧评审 1 条、旧检查 有 已作废）']
PR错误： PR #3 需要至少 1 名非作者评审通过（当前有效 0 票）
--- ⑦ 补一个版本提交（rebase 之后再做，避免和 main 抢同一行）
[feature/关键词 68f388a] chore: 升版本到 1.2.0
 1 file changed, 1 insertion(+), 1 deletion(-)
刷新后提交： 68f388a ｜ 状态： 待评审
--- ⑧ 老李重新评审 → CI 通过 → 合并 PR #3
CI： {'通过': True, '摘要': 'Ran 6 tests → OK', '测试数': 6, '失败数': 0}
合并提交： 702795a
To ../远程仓库44.git
   66e8552..702795a  main -> main
- [deleted] feature/关键词
--- ⑨ 学员回 main 拉取，运行两个脚本
留言数： 5
平均字数：4.00
提及退款： 1
{'快递': 1, '包装': 1, '退款': 1}
--- ⑩ 发布 v1.2.0
 * [new tag]         v1.2.0 -> v1.2.0
发布说明：
  - chore: 升版本到 1.2.0
  - feat: 新增关键词计数模块（关键词.py + 单元测试）
git describe --tags： v1.2.0
```

变基冲突现场（`feature/改版本` 也改了 `版本.txt`，与 main 的 1.2.0 撞车）：

```text
--- ⑪ 变基冲突现场：feature/改版本 也改了 版本.txt
[feature/改版本 f4bd06a] chore: 预发布版本 1.0.1-rc
Auto-merging 版本.txt
CONFLICT (content): Merge conflict in 版本.txt
Rebasing (1/1)
error: could not apply f4bd06a... chore: 预发布版本 1.0.1-rc
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
Could not apply f4bd06a... # chore: 预发布版本 1.0.1-rc
git status --short： UU 版本.txt
版本.txt 现在长这样：
<<<<<<< HEAD
1.2.0
=======
1.0.1-rc
>>>>>>> f4bd06a (chore: 预发布版本 1.0.1-rc)
[detached HEAD 578db3b] chore: 预发布版本 1.0.1-rc
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/feature/改版本.
578db3b chore: 预发布版本 1.0.1-rc
702795a Merge PR #3: 新增关键词计数模块
68f388a chore: 升版本到 1.2.0
```

### 拆解：rebase 的四个要点

1. **为什么指纹变了**：提交指纹（hash）是「父提交 + 树内容 + 作者 + 提交时间 + 提交说明」算出来的。rebase 把父提交从 `59f5c12` 换成了 `66e8552`，指纹必然变（`203e55f` → `14a5597`）。所以**已经推到远程的提交不要随便 rebase**——别人手里的旧指纹会对不上号。
2. **为什么用 `--force-with-lease` 而不是 `--force`**：`--force` 不管远程有没有新东西都硬盖；`--force-with-lease` 会先看「远程分支是不是我以为的那个位置」，如果这期间同事又推了新提交，它会拒绝，避免把同事的活盖掉。feature 分支是「你一个人的草稿纸」，可以强推；main 不行（钩子会拒）。
3. **只推 feature 分支不够，PR 样稿还在老位置**：`refs/pull/3/head` 是独立引用，`git push origin feature/关键词` 只更新 `refs/heads/feature/关键词`。必须再推一次 `git push --force origin HEAD:refs/pull/3/head`（或让平台自动更新）。这就是坑 12 的静默点：分支新了、PR 还旧着。
4. **rebase 冲突怎么解**：`git status --short` 看到 `UU 版本.txt`（UU = 两边都改、未合并）；打开文件看到 `<<<<<<< HEAD` 到 `=======` 是**目标分支（main）**的版本，`=======` 到 `>>>>>>>` 是**你这次要重放的提交**的版本；把文件改成最终想要的（本课保留两边意图写成 `1.2.1-rc`），`git add 版本.txt`，`git rebase --continue`；不想解了随时 `git rebase --abort` 回到变基前。
5. **rebase 之后为什么旧评审要作废**：评审人当初看的是 `203e55f`，现在代码变成了 `14a5597`（哪怕内容一样），签字对象变了，当然要重新看。现实里这就是「Require review from Code Owners + Dismiss stale approvals」两条保护规则的组合。

---

## 第 5 站：cherry-pick——把 main 上的修复「摘」到维护分支发补丁版

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（5/6）](/images/lessons/py-tech-stack/44-git-05.webp)

### 这一步解决什么问题

`v1.2.0` 已经上线，客户在用。此时 main 上修了一个 bug（空列表导致除零），但 main 上还堆着下个版本的新功能，不能把整个 main 发出去。正确做法是**开一条维护分支 `release/1.2`（从 `v1.2.0` 标签开出），只把那个修复提交摘过来**，升 `版本.txt` 到 1.2.1，打 `v1.2.1` 发布。`git cherry-pick <提交>` 干的就是「把某一个提交的改动，在另一个分支上重放一遍」。

### 新增或改动了什么

`day44_cherry.py`：PR #4（`feature/空列表修复`，提交 `f9acc25`，合并提交 `40a5782`，CI `Ran 7 tests → OK`）→ 学员拉取验证「空列表平均字数：0.0」→ `git switch -c release/1.2 v1.2.0` → `git cherry-pick f9acc25` 得到 `d28c11a` → 升版本提交 `f6c1863` → 打 `v1.2.1` 并推分支与标签 → 对照 `git describe` → 最后踩一次「对合并提交 cherry-pick」的坑。

### 验证点：摘过来的提交指纹不同、补丁等价、v1.2.1 上线

```text
--- ① PR #4：fix 空列表除零
[feature/空列表修复 f9acc25] fix: 平均字数对空列表返回 0.0，避免除零
CI： {'通过': True, '摘要': 'Ran 7 tests → OK', '测试数': 7, '失败数': 0}
PR #4 合并提交： 40a5782 ｜ 补丁提交（feature 分支上那个非合并提交）： f9acc25
--- ② 学员回 main 拉取，验证修复
Updating 702795a..40a5782
Fast-forward
空列表平均字数： 0.0
--- ③ 从 v1.2.0 开出维护分支 release/1.2，把修复摘过来
[release/1.2 d28c11a] fix: 平均字数对空列表返回 0.0，避免除零
 Date: Wed Dec 23 10:00:00 2026 +0800
 2 files changed, 7 insertions(+), 1 deletion(-)
d28c11a fix: 平均字数对空列表返回 0.0，避免除零
702795a Merge PR #3: 新增关键词计数模块
68f388a chore: 升版本到 1.2.0
main 上的修复提交： f9acc25 → release/1.2 上的新提交： d28c11a
git cherry -v main release/1.2：
- d28c11abb494ebcdeecab05a4c3b0ec9cdc43869 fix: 平均字数对空列表返回 0.0，避免除零
--- ④ 补丁版本：版本.txt → 1.2.1，打 v1.2.1 并推送分支与标签
[release/1.2 f6c1863] chore: 发布 v1.2.1（补丁版）
branch 'release/1.2' set up to track 'origin/release/1.2'.
 * [new branch]      release/1.2 -> release/1.2
 * [new tag]         v1.2.1 -> v1.2.1
git describe --tags release/1.2： v1.2.1
--- ⑤ 对照：main 还没打补丁版标签，describe 显示「v1.2.0 之后 2 个提交」
git describe --tags main： v1.2.0-2-g40a5782
v1.2.1 对象类型： tag
--- ⑥ 坑：对合并提交直接 cherry-pick
退出码 128：
error: commit 40a5782c293f03dfd2c715c5a091c6cd9e40ea39 is a merge but no -m option was given.
fatal: cherry-pick failed
此时 status： （干净，说明命令根本没开始摘）
```

### 拆解：rebase、cherry-pick、merge 三者怎么选

| 场景 | 用什么 | 为什么 | 本课例子 |
|---|---|---|---|
| 把 feature 分支接到最新 main 上再合 | `git rebase origin/main` | 历史变直线，分支不落后，评审看得清 | PR #3：`203e55f` → `14a5597` |
| 把某个修复摘到另一条发布线 | `git cherry-pick <提交>` | 只搬一个提交，不把整条 main 带过去 | `f9acc25` → `d28c11a` |
| 把 PR 合进 main | `git merge --no-ff` | 保留合并提交，留下「这是 PR #N」的证据 | `66e8552`、`702795a`、`40a5782` |

1. **cherry-pick 之后指纹为什么不同**：`f9acc25` 的父是 `702795a`（main），`d28c11a` 的父是 `702795a`？看起来一样，但**提交者时间不同**（`f9acc25` 在 10:00，摘过去时 `d28c11a` 用的是 10:06 的提交者时间），再加上 `git cherry` 比较的是「补丁内容」而不是指纹——所以 `git cherry -v main release/1.2` 在前面打 `-`，意思是「这条补丁在 main 里已经有等价的一份了」。
2. **为什么对合并提交 cherry-pick 会报错**：合并提交有两个父，Git 不知道你要按哪个父来算「改了什么」，必须用 `-m 1`（按第一个父，也就是 main 那条线）或 `-m 2` 指定。正确做法是**摘 feature 分支上那个普通提交**（`f9acc25`），不要摘合并提交 `40a5782`。
3. **维护分支从标签开出**：`git switch -c release/1.2 v1.2.0`——起点是标签而不是 main 的最新，这样分支里天然不含下个版本的新功能。验证：`git show release/1.2:版本.txt` 是 1.2.1，且 release/1.2 里没有 `关键词.py`（PR #3 的新模块）。
4. **两条线的 `describe` 为什么不一样**：`release/1.2` 头顶就是 `v1.2.1`，输出 `v1.2.1`；`main` 在 `v1.2.0` 之后又多了 2 个提交（`40a5782` 合并 + `f9acc25` 修复，合并把功能提交也带进 main 历史），输出 `v1.2.0-2-g40a5782`。**同一个仓库，不同分支看最近的标签距离不同**。
5. **main 的 `版本.txt` 还是 1.2.0 正常吗**：正常。main 是开发线，补丁标签 `v1.2.1` 打在维护分支上；下次 main 发版时再把版本号升到 1.3.0。这就是「发布标签挂在维护分支、开发继续在 main」的双轨制。

---

## 第 6 站：把流程收进类、导出清单与日志

### 这一步解决什么问题

第 2～5 站的每一步都是命令；团队每天都要用，不能靠人背。把它们封成两个类，对外只暴露「提PR / 评审 / 检查 / 合并 / 关闭」和「发布 / 标签列表 / 发布说明」，再导出一份 `PR清单44.json` 与一张 `协作日志44.md` 给周报和复盘用。

### 新增或改动了什么

`day44_tool.py` 直接运行（第 6 站）时调用 `导出清单(机器人, 发布官)`：读 `pr记录/PR-*.json` 汇总成表，再用 `git cat-file` 量每个标签对象字节数。

```python
def 导出清单(机器人, 发布官, 额外=None):
    记录们 = 机器人.清单()                                  # 按编号排序的 4 张 PR 单
    汇总 = {
        "PR总数": len(记录们),
        "已合并": sum(1 for x in 记录们 if x["状态"] == "已合并"),
        "已关闭": sum(1 for x in 记录们 if x["状态"] == "已关闭"),
        "评审总条数": sum(len(x["评审"]) for x in 记录们),
        "有效评审条数": sum(1 for x in 记录们 for y in x["评审"] if y["有效"]),
        "检查次数": sum(1 for x in 记录们 if x["检查"]),
        "CI失败次数": sum(1 for x in 记录们 if x["检查"] and not x["检查"]["通过"]),
        "合并提交": [x["合并提交"] for x in 记录们 if x["合并提交"]],
    }
    标签们 = []
    for 版本号 in reversed(发布官.标签列表()):                # --sort=-v:refname 从新到旧，反过来变旧→新
        信息 = 发布官.标签信息(版本号)                        # {"对象类型","指向提交","对象字节"}
        信息["版本号"] = 版本号
        标签们.append(信息)
    写证据("PR清单44.json", {"汇总": 汇总, "PR": 记录们, "标签": 标签们})
    # ……再把同样内容写成 Markdown 表格 → 协作日志44.md
```

### 验证点：4 张 PR 单、4 个标签、19 行日志

```text
PR 总数： 4 ｜ 已合并： 3 ｜ 已关闭： 1
评审条数： 5 ｜ 有效： 4 ｜ 检查次数： 4
  PR #1 增加导出文本函数 | 已合并 | 提交 6917d03 | 合并 66e8552
  PR #2 补一条提及数测试 | 已关闭 | 提交 57cae5b | 合并 —
  PR #3 新增关键词计数模块 | 已合并 | 提交 68f388a | 合并 702795a
  PR #4 修复空列表除零 | 已合并 | 提交 f9acc25 | 合并 40a5782
标签： v1.0.0(tag→59f5c12) / v1.1.0(tag→66e8552) / v1.2.0(tag→702795a) / v1.2.1(tag→f6c1863)
协作日志44.md： 724 字符 / 19 行
```

`协作日志44.md` 全文（19 行，Markdown 表格）：

| PR | 标题 | 作者 | 状态 | 提交 | 有效评审 | CI | 合并提交 |
|---|---|---|---|---|---|---|---|
| #1 | 增加导出文本[函数](/py-tech-stack/08-def/) | 学员 | 已合并 | 6917d03 | 1 | Ran 4 tests → OK | 66e8552 |
| #2 | 补一条提及数测试 | 学员 | 已关闭 | 57cae5b | 1 | Ran 5 tests → FAILED (failures=1) | — |
| #3 | 新增关键词计数模块 | 学员 | 已合并 | 68f388a | 1 | Ran 6 tests → OK | 702795a |
| #4 | 修复空列表除零 | 学员 | 已合并 | f9acc25 | 1 | Ran 7 tests → OK | 40a5782 |

| 版本 | 类型 | 指向提交 | 标签对象字节 |
|---|---|---|---|
| v1.2.1 | tag | f6c1863 | 191 |
| v1.2.0 | tag | 702795a | 171 |
| v1.1.0 | tag | 66e8552 | 170 |
| v1.0.0 | tag | 59f5c12 | 168 |

### 拆解：两个类的分工

| 类 | 方法 | 对应 GitHub 上的什么 | 出错时抛什么 |
|---|---|---|---|
| `PR机器人` | `提PR / 刷新PR / 评审 / 检查 / 合并 / 关闭 / 查看 / 清单` | PR 页面 + 评审按钮 + Actions + Merge 按钮 + 保护规则 | `PR错误`（中文原因） |
| `发布管理` | `版本文件 / 打标签 / 推送标签 / 发布 / 标签列表 / 发布说明 / 标签信息` | Releases 页面 + 发布脚本 | `发布错误`（中文原因） |

> 记住这个设计：**规则写在一个地方（合并() 的四道闸门、打标签() 的三个前置检查），调用方只能按规矩来；出问题抛带中文原因的异常，日志里能直接读懂为什么被拒。**

---

## 第 7 站：手算 10 段——数学薄弱也能一步步算明白

本段所有数字都来自前面实跑的证据文件（`手算44.json`），不是编的。每段给算式、过程和结果。

### 段 1：main 上合并提交占多少

`git rev-list --count main` = 8（`59f5c12`、`66e8552`、`6917d03`、`702795a`、`14a5597`、`68f388a`、`40a5782`、`f9acc25`——**合并会把 feature 提交也带进 main 的历史**），`git rev-list --count --merges main` = 3。占比 = 3 ÷ 8 = 0.375 = **37.5%**；非合并提交 8 − 3 = 5 个（初始提交 1 + 功能提交 4）。

### 段 2：全库（所有分支）合并占比

`git rev-list --count --all` = 10（main 的 8 个 + release/1.2 上的 `d28c11a`、`f6c1863` 两个；PR #2 被关闭后分支已删，`57cae5b` 成了不可达的游离提交，不计入 `--all`），`--merges --all` = 3。3 ÷ 10 = **30.0%**。

### 段 3：测试数从 3 涨到 7，涨了百分之几

3 → 4（PR #1 加 `test_导出文本`）→ 6（PR #3 加 `test_关键词` 两条）→ 7（PR #4 加 `test_空列表返回零`）。增长 = (7 − 3) ÷ 3 = 4 ÷ 3 ≈ 1.333 = **133.3%**；平均每个合并的 PR 新增 4 ÷ 3 ≈ **1.33 个测试**。

### 段 4：四个附注标签对象一共多少字节

168 + 170 + 171 + 191 = **700 字节**；平均 700 ÷ 4 = **175.0 字节**。注意这是 `git cat-file -s v1.0.0` 量出来的「标签对象本身」大小，不是提交大小。

### 段 5：标签对象 = 固定头部 + 说明文字

把每条说明按 UTF-8 数字节：`发布 v1.0.0：平均字数 + 提及数` = 40 字节；`发布 v1.1.0：新增导出文本(留言)` = 42；`发布 v1.2.0：新增关键词计数模块` = 43；`发布 v1.2.1：修复空列表除零（cherry-pick 自 main）` = 63。用对象字节减去说明字节：168−40 = 170−42 = 171−43 = 191−63 = **128**。所以公式是：**标签对象字节 = 128 + 说明文字字节数**。验算：v1.2.1 − v1.0.0 = 191 − 168 = 23，正好等于 63 − 40 = 23。

### 段 6：rebase 前后

落后 main 的提交数：`git rev-list --count feature/关键词..origin/main` = **2**（`66e8552` 合并提交 + `6917d03` 功能提交）。rebase 后这个数变 0；分支上的提交数还是 1 个，但指纹从 `203e55f` 变成 `14a5597`。

### 段 7：cherry-pick 前后

main 上的补丁提交 `f9acc25` → release/1.2 上的新提交 `d28c11a`（指纹不同、补丁相同）；`git cherry -v main release/1.2` 输出 `- d28c11a…`，开头的 `-` 就是「等价补丁已在 main」。

### 段 8：`git describe` 的距离

`main` → `v1.2.0-2-g40a5782`：距离 v1.2.0 有 **2** 个提交（`40a5782` 与 `f9acc25`）；`release/1.2` → `v1.2.1`：距离 **0**。

### 段 9：分支保护钩子的拒绝率

`保护44.json`：拒绝 6 次、放行 8 次。拒绝率 = 6 ÷ (6 + 8) = 6 ÷ 14 ≈ 0.4286 = **42.9%**。

### 段 10：PR 周期与评审有效率

PR #1：09:10 提交 → 09:15 合并 = 5 分钟；PR #3：09:40 提交 → 09:52 合并 = 12 分钟；PR #4：10:00 → 10:04 = 4 分钟。平均 (5 + 12 + 4) ÷ 3 = 21 ÷ 3 = **7.0 分钟**。评审 5 条里有效 4 条（作者自评 1 条无效）：4 ÷ 5 = **80.0%**。

### 补充：版本号换算成整数怎么比大小

把 `v主.次.修` 当成「主×10000 + 次×100 + 修」：v1.0.0 = 10000，v1.1.0 = 10100，v1.2.0 = 10200，v1.2.1 = 10201。这样 1.2.1 − 1.1.0 = 101，一眼看出「1.2.1 比 1.1.0 新」。`git tag --sort=-v:refname` 就是按这个规则排的（v1.2.1 → v1.2.0 → v1.1.0 → v1.0.0），如果按字母排会把 v1.10.0 排到 v1.2.0 前面，那是错的。

---

## 第 8 站：13 个坑现场复现（11 个报错 + 2 个静默）

![第44课｜Git 协作进阶：Pull Request、分支保护与标签发布——从「（6/6）](/images/lessons/py-tech-stack/44-git-06.webp)

`day44_errors.py` 在独立目录 `code/git报错44/` 里重建了一套「报错远程44.git（同款钩子）+ 报错学员44 + 报错机器人44」，把 13 个坑逐个踩一遍，写进 `报错44.json`。**报错坑**有非 0 退出码和提示；**静默坑**退出码 0、屏幕一片祥和，但结果已经错了——这种坑最贵。

| 编号 | 坑 | 类型 | 退出码 | 关键输出 |
|---|---|---|---|---|
| 01 | 直接在 main 上提交并推送 | 报错 | 1 | 分支保护拒绝：main 只接受 PR 合并提交…；`! [remote rejected] main -> main (pre-receive hook declined)` |
| 02 | 改写历史后强推 main | 报错 | 1 | 分支保护拒绝：受保护分支 main 禁止强推或回退（非快进） |
| 03 | 删除受保护的 main | 报错 | 1 | 分支保护拒绝：受保护分支 main 禁止删除 |
| 04 | 推轻量标签（没有 -a） | 报错 | 1 | 分支保护拒绝：发布标签必须是附注标签（git tag -a），轻量标签被拒：v9.9.9 |
| 05 | 标签名不合规 release-1 | 报错 | 1 | 分支保护拒绝：标签名必须形如 v主.次.修（例 v1.2.0）：release-1 |
| 06 | 覆盖已发布的标签 v1.0.0 | 报错 | 1 | 分支保护拒绝：标签不可变，已存在禁止覆盖：v1.0.0 |
| 07 | 0 票评审就点合并 | 报错 | 1 | PR #1 需要至少 1 名非作者评审通过（当前有效 0 票） |
| 08 | 作者给自己点通过 | 报错 | 1 | 有效票：False；仍提示「当前有效 0 票」 |
| 09 | CI 红灯仍点合并 | 报错 | 1 | PR #2 的 CI 检查未通过（Ran 5 tests → FAILED (failures=1)），禁止合并 |
| 10 | 对合并提交直接 cherry-pick | 报错 | 128 | error: commit … is a merge but no -m option was given. |
| 11 | rebase 后直接 push（非快进） | 报错 | 1 | `! [rejected] feature/变基 -> feature/变基 (non-fast-forward)` |
| 12 | 推了 feature 分支，PR 里的提交却没更新 | 静默 | 0 | refs/pull/2/head 还停在 `2f6323a`，分支已到 `e055ffc` |
| 13 | 没先 pull，在旧 HEAD 上打标签并推送成功 | 静默 | 0 | 标签指向旧提交 `59f5c12`，而 origin/main 已经是 `3dcad4f` |

### 两个静默坑的现场

**坑 12：PR 样稿是独立引用，推分支不会自动更新它**

```text
--- 坑 12｜推了分支，PR 里的提交却没更新｜静默｜退出码 0
To ../报错远程44.git
   2f6323a..e055ffc  feature/坏测试 -> feature/坏测试
关键：退出码 0 无报错，但 refs/pull/2/head 还停在 2f6323a，分支已到 e055ffc
```

原因：`git push origin feature/坏测试` 只更新 `refs/heads/feature/坏测试`；PR 单读的是 `refs/pull/2/head`，它还是提 PR 时推上去的 `2f6323a`。**修法**：每次往已提 PR 的分支补提交后，要么再 `git push origin HEAD:refs/pull/2/head`，要么调用 `PR机器人.刷新PR(2)` 让机器人重抓并作废旧评审。

**坑 13：忘了先 pull，标签打在了旧提交上**

```text
--- 坑 13｜没先 pull，在旧 HEAD 上打标签并推送成功｜静默｜退出码 0
To ../报错远程44.git
 * [new tag]         v1.1.0 -> v1.1.0
关键：退出码 0，标签指向旧提交 59f5c12，而 origin/main 已经是 3dcad4f
```

原因：机器人刚把 PR #1 的合并提交 `3dcad4f` 推上 main，学员本地 main 还停在 `59f5c12`。此时 `git tag -a v1.1.0` 打在旧提交上，钩子只检查「附注标签 + 名字合规 + 新标签」，照单放行——**标签对象合法，只是指错了地方**。**修法**：打标签前先 `git fetch origin --tags` 并核对 `git rev-parse HEAD` 等于 `git rev-parse origin/main`（`发布管理.打标签()` 已经内置这条检查，会抛「本地 main 不是最新 origin/main，先 git pull --no-rebase 再发布」）。

### 坑 11 的修法现场

```text
--- 坑 11｜rebase 后直接 push（非快进被拒）｜报错｜退出码 1
 ! [rejected]        feature/变基 -> feature/变基 (non-fast-forward)
error: failed to push some refs to '../报错远程44.git'
hint: Updates were rejected because the tip of your current branch is behind
（修法）git push --force-with-lease origin feature/变基 → 退出码 0： + 07c81a1...d50d4a9 feature/变基 -> feature/变基 (forced update)
```

**rebase 改写了提交指纹，远程还拿着旧指纹**，普通 push 自然被当「非快进」拒掉；确认这条分支只有你在用，就用 `--force-with-lease` 更新。注意：这招只能用在 feature 分支，main 上会被钩子以「禁止强推或回退」拒掉（坑 02）。

---

## 第 9 站：自检 91/91 + 今日作业 + 独立复核 35/35

### 自检：把每一站的证据逐条核对

`python day44_check.py` 读 8 个证据 JSON + 直接用 git 查演示仓库现状，共 91 条：

| 组 | 查什么 | 通过 |
|---|---|---|
| A | 分支保护钩子：6 拒 8 放行、六种拒绝文案、钩子文件、v1.0.0 是 tag 对象 | 10/10 |
| B | PR 流程：PR #1/#2 的提交、CI、合并提交、Fast-forward、三处拒因 | 13/13 |
| C | 标签发布：v1.1.0 对象类型/指向/字节、describe、发布说明、两次拒发、v1.2.0/v1.2.1 | 12/12 |
| D | 变基：落后 2、指纹变化、forced update、刷新后待评审、UU 冲突、continue 新提交 | 8/8 |
| E | cherry-pick：f9acc25→d28c11a、`-` 开头、运行 0.0、合并提交报错 128 | 7/7 |
| F | 工具类与日志：4/3/1、5/4、4/1、三个合并提交、4 个 tag、日志行 | 6/6 |
| G | 手算 10 段：37.5 / 30.0 / 133.3 / 700 / 128 / 2 / d28c11a / 2 / 42.9 / 80.0、版本数值 | 11/11 |
| H | 13 个坑：11 报错 + 2 静默、各坑关键文案、坑 12/13 静默证据 | 10/10 |
| I | 仓库现状：远程 main=40a5782、4 个附注标签、3 个合并提交、release/1.2 版本 1.2.1、工作区干净 | 11/11 |
| J | 证据文件齐全、日志 19 行、JSON 合法 | 3/3 |

```text
分组：A10/10 B13/13 C12/12 D8/8 E7/7 F6/6 G11/11 H10/10 I11/11 J3/3
自检结果：91 / 91 项通过
```

### 今日作业：在 `code/git作业44/` 独立走一遍

`python day44_hw.py` 自动建 `作业远程44.git`（同款钩子）+ `作业仓库44` + `作业机器人44`，走完三步：

1. **作业 1（v1.1.0）**：`feature/最长留言` 增加 `最长留言()` + 测试 + 升版本 1.1.0 → PR #1 → 评审 → CI `Ran 4 tests → OK` → 合并 `6103659` → 打 `v1.1.0`。
2. **作业 2（v1.2.0，带 rebase 冲突）**：从 `v1.0.0` 开 `feature/最短留言`（新模块 `统计.py` + `test_统计.py` + 升版本 1.2.0）→ PR #2 → 初检 `Ran 5 tests → OK` → 合并被拒「落后 main 2 个提交」→ `git rebase origin/main` 撞上 `版本.txt` 冲突（`UU 版本.txt`）→ 改成 1.2.0 → `git add` + `rebase --continue` → 提交 `3d93053` 变 `7e4b373` → 强推分支与 PR 样稿 → 刷新 PR（待评审）→ 重新评审 → `Ran 6 tests → OK` → 合并 `ac57837` → 打 `v1.2.0`。
3. **作业 3（v1.1.1 补丁）**：PR #3 `fix: 最长留言显式处理空列表`（提交 `fe279e2`、合并 `051d90d`、`Ran 7 tests → OK`）→ 从 `v1.1.0` 开 `release/1.1` → cherry-pick `fe279e2` 得 `5f18150` → 升版本 1.1.1 → 打 `v1.1.1` 并推分支与标签。

```text
作业完成：
  v1.0.0 = 59f5c12   PR1提交 = d576c4c   PR1合并 = 6103659   v1.1.0 = 6103659
  PR2提交 = 7e4b373  PR2合并 = ac57837   v1.2.0 = ac57837    冲突状态 = UU 版本.txt
  PR3提交 = fe279e2  PR3合并 = 051d90d   摘后提交 = 5f18150   v1.1.1 = b6d0a37
  describe发 = v1.1.1（release/1.1）；describe主 = v1.2.0-2-g051d90d（main）
作业日志44.md： 701 字符 / 23 行
```

`python _hw44_check.py` 不信任作业脚本的自述，直接用 git 命令独立核对 35 项：3 个合并提交标题、main 7 个提交、三条 feature 分支已删、`refs/pull/1..3/head` 保留、4 个附注标签、v1.1.0→`6103659`、v1.2.0→`ac57837`、v1.1.1→`b6d0a37`、`git cherry` 打 `-`、release/1.1 带着空列表修复且不含 `统计.py`、describe 值、main 上 `Ran 7 tests → OK`、工作区干净。

```text
作业复核：35 / 35 项通过
```

`python day44_report.py` 汇总全部证据生成 `报告44.md`（5,321 字符 / 117 行），含钩子动作表、PR 表、标签表、手算 10 段、13 坑表、自检与复核结果、一键复跑命令。

---

## 代码拆解：单文件最小闭环 `day44_mini.py`（可直接运行）

前面每一站都依赖 `day44_common.py` 等模块。为了让你**拿一个文件就能跑通全链**，这里给一份自包含的 `day44_mini.py`：内置钩子、建裸仓库、装钩子、直接推被拒、提 PR、四道闸门、CI、合并、打标签，一次跑完。实跑输出见文末。

```python
# -*- coding: utf-8 -*-
"""第 44 课最小可验证闭环（单文件、自包含、可直接 python day44_mini.py 运行）。
装钩子 → 首次推 main → 打 v1.0.0 → 直接推 main 被拒 → 开 feature 分支 → 提 PR（refs/pull/1/head）
→ 0 票合并被拒 → 老李评审通过 → CI 跑单元测试 → 合并（Merge PR #1）→ 推 main → 打 v1.1.0 标签
"""
import os, shutil, subprocess, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows 控制台防乱码
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
根 = os.path.join(本目录, "git迷你44")                              # 演示目录：每次运行重建
远程 = os.path.join(根, "远程44.git")
本地 = os.path.join(根, "学员44")

# ---------- 1. 远程钩子：main 只收 PR 合并提交，标签只收 v主.次.修 附注标签 ----------
钩子 = '''# -*- coding: utf-8 -*-
import re, subprocess, sys
def 跑(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()
def 拒(原因):
    print("分支保护拒绝：" + 原因); sys.exit(1)
零 = "0" * 40
for 行 in sys.stdin:
    旧, 新, 引用 = 行.split()                     # 每个要更新的引用占一行：旧指纹 新指纹 引用名
    if 引用 == "refs/heads/main":                # 受保护分支 main
        if 新 == 零: 拒("受保护分支 main 禁止删除")
        if 旧 != 零:
            if 跑("merge-base", "--is-ancestor", 旧, 新)[0] != 0: 拒("受保护分支 main 禁止强推或回退（非快进）")
            父, 标题 = 跑("log", "-1", "--format=%P|%s", 新)[1].split("|", 1)
            号 = re.match(r"Merge PR #(\\d+): ", 标题)
            if len(父.split()) != 2 or not 号: 拒("main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...）：" + 标题)
            if 跑("rev-parse", "refs/pull/%s/head" % 号.group(1))[1] != 父.split()[1]: 拒("第二个父必须是 refs/pull/N/head")
    elif 引用.startswith("refs/tags/"):          # 发布标签
        名 = 引用[10:]
        if 新 == 零: 拒("发布标签禁止删除：" + 名)
        if 旧 != 零: 拒("标签不可变，已存在禁止覆盖：" + 名)
        if not re.fullmatch(r"v\\d+\\.\\d+\\.\\d+", 名): 拒("标签名必须形如 v主.次.修：" + 名)
        if 跑("cat-file", "-t", 新)[1] != "tag": 拒("发布标签必须是附注标签（git tag -a）：" + 名)
'''

def 跑(仓库, *参数, 允许失败=False):
    """在指定仓库执行 git 命令，返回 (退出码, 输出)；固定 utf-8 编码与固定提交时间。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["PYTHONIOENCODING"] = "utf-8"
    环境["GIT_AUTHOR_DATE"] = 环境["GIT_COMMITTER_DATE"] = "2026-12-23T09:00:00+08:00"
    r = subprocess.run(["git", "--no-pager", "-C", 仓库, *参数], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=环境)
    输出 = "\n".join(l.rstrip() for l in (r.stdout + r.stderr).replace("\r", "").splitlines()).strip()
    if r.returncode != 0 and not 允许失败:
        raise RuntimeError("git 失败：%s\n%s" % (" ".join(参数), 输出))
    return r.returncode, 输出

def 写(仓库, 名, 内容):
    路径 = os.path.join(仓库, 名)
    with open(路径, "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)

def 步骤(标题):
    print("\n== " + 标题 + " ==")

# ---------- 2. 重建目录：裸仓库 + 钩子 + 学员仓库 ----------
if os.path.exists(根):
    shutil.rmtree(根)                               # 只清本脚本自己的演示目录
os.makedirs(根)
跑(根, "init", "--bare", "-b", "main", "远程44.git")
os.makedirs(os.path.join(远程, "hooks"), exist_ok=True)
with open(os.path.join(远程, "hooks", "protect44.py"), "w", encoding="utf-8", newline="\n") as f:
    f.write(钩子)
with open(os.path.join(远程, "hooks", "pre-receive"), "w", encoding="utf-8", newline="\n") as f:
    f.write('#!/bin/sh\nexec python "$(dirname "$0")/protect44.py"\n')

跑(根, "clone", "-c", "core.autocrlf=false", "远程44.git", "学员44")
跑(本地, "config", "user.name", "学员")
跑(本地, "config", "user.email", "student@example.local")
跑(本地, "config", "core.autocrlf", "false")
跑(本地, "remote", "set-url", "origin", "../远程44.git")

# ---------- 3. 起点：v1.0.0 初始提交 + 首次推 main（旧指纹全 0，放行）+ 打 v1.0.0 附注标签 ----------
步骤("① 初始提交 v1.0.0，首次推 main，打附注标签 v1.0.0")
写(本地, "版本.txt", "1.0.0\n")
写(本地, "留言工具.py", '''def 平均字数(留言):
    """返回平均每条留言多少个字，保留两位小数。"""
    总字数 = sum(len(x) for x in 留言)
    return round(总字数 / len(留言), 2)
''')
写(本地, "test_留言工具.py", '''import unittest
from 留言工具 import 平均字数

class 测试(unittest.TestCase):
    def test_平均字数(self):
        self.assertEqual(平均字数(["快递太慢了", "包装很好"]), 4.5)

if __name__ == "__main__":
    unittest.main()
''')
跑(本地, "add", ".")
跑(本地, "commit", "-m", "v1.0.0：留言小助手初始版")
print(跑(本地, "push", "-u", "origin", "main")[1])
跑(本地, "tag", "-a", "v1.0.0", "-m", "发布 v1.0.0：平均字数")
print(跑(本地, "push", "origin", "v1.0.0")[1])

# ---------- 4. 直接推 main：被钩子拒绝 ----------
步骤("② 直接在 main 上改一行并推送 → 被分支保护拒绝")
写(本地, "版本.txt", "1.0.0\n# 直接改 main\n")
跑(本地, "commit", "-am", "hotfix: 直接改 main")
码, 输出 = 跑(本地, "push", "origin", "main", 允许失败=True)
print("退出码 %d\n%s" % (码, 输出))
跑(本地, "reset", "--hard", "origin/main")          # 放弃这次直接提交，回到远程 main

# ---------- 5. 开 feature 分支，提 PR：推到 refs/pull/1/head ----------
步骤("③ 开 feature/导出 分支并提 PR（推 refs/pull/1/head）")
跑(本地, "switch", "-c", "feature/导出")
写(本地, "留言工具.py", open(os.path.join(本地, "留言工具.py"), encoding="utf-8").read() + '''

def 导出文本(留言):
    """把留言导出成一行一条的文本。"""
    return "\\n".join("· " + x for x in 留言)
''')
写(本地, "test_留言工具.py", open(os.path.join(本地, "test_留言工具.py"), encoding="utf-8").read().replace(
    "from 留言工具 import 平均字数", "from 留言工具 import 平均字数, 导出文本").replace(
    "\n\nif __name__", '''

    def test_导出文本(self):
        self.assertEqual(导出文本(["好评", "差评"]), "· 好评\\n· 差评")
''' + "\n\nif __name__"))
写(本地, "版本.txt", "1.1.0\n")
跑(本地, "commit", "-am", "feat: 增加导出文本函数并升版本到 1.1.0")
print(跑(本地, "push", "-u", "origin", "feature/导出")[1])
print(跑(本地, "push", "origin", "HEAD:refs/pull/1/head")[1])
PR头 = 跑(本地, "ls-remote", "origin", "refs/pull/1/head")[1].split()[0][:7]
print("PR #1 指向提交：", PR头)

# ---------- 6. PR 机器人在独立克隆里合并：四道闸门 ----------
步骤("④ PR 机器人：0 票 → 拒；作者自评 → 拒；老李通过 + CI OK → 合并")
机器人 = os.path.join(根, "机器人44")
跑(根, "clone", "-c", "core.autocrlf=false", "远程44.git", "机器人44")
跑(机器人, "config", "user.name", "PR机器人")
跑(机器人, "config", "user.email", "pr-bot@example.local")
跑(机器人, "remote", "set-url", "origin", "../远程44.git")
跑(机器人, "fetch", "origin", "+refs/pull/1/head:refs/remotes/origin/pr/1")

评审 = []                                            # 每张票：{"评审人":..., "有效":...}

def 合并(评审们, ci通过):
    """四道闸门：有非作者通过票 → CI 通过 → 不落后 main → 无冲突。"""
    if not any(x["有效"] for x in 评审们):
        raise RuntimeError("PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）")
    if not ci通过:
        raise RuntimeError("PR #1 的 CI 检查未通过，禁止合并")
    跑(机器人, "fetch", "origin", "--prune")
    跑(机器人, "fetch", "origin", "+refs/pull/1/head:refs/remotes/origin/pr/1")   # --prune 会清掉不匹配 refspec 的 pr 引用，要重拉
    if 跑(机器人, "merge-base", "--is-ancestor", "origin/main", "refs/remotes/origin/pr/1", 允许失败=True)[0] != 0:
        raise RuntimeError("PR #1 源分支落后 main，请先 git rebase origin/main 再合并")
    跑(机器人, "switch", "main")
    跑(机器人, "reset", "--hard", "origin/main")
    跑(机器人, "merge", "--no-ff", "--no-edit", "refs/remotes/origin/pr/1", "-m", "Merge PR #1: 增加导出文本函数")
    return 跑(机器人, "push", "origin", "main")[1]

try:
    合并(评审, False)
except RuntimeError as e:
    print("闸门 1 拒绝：", e)
评审.append({"评审人": "学员", "有效": False})          # 作者自评不算
try:
    合并(评审, False)
except RuntimeError as e:
    print("闸门 1 仍拒绝：", e)
评审.append({"评审人": "老李", "有效": True})           # 非作者通过票
跑(机器人, "checkout", "--detach", "--force", "refs/remotes/origin/pr/1")   # CI：干净检出 PR 提交
r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=机器人, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
摘要 = [l for l in (r.stdout + r.stderr).splitlines() if "Ran " in l or l.strip() in ("OK", "FAILED")]
print("CI：", " / ".join(摘要), "｜退出码", r.returncode)
跑(机器人, "switch", "main")
print("合并推送：", 合并(评审, r.returncode == 0))
print("删除远程源分支：", 跑(机器人, "push", "origin", "--delete", "feature/导出", 允许失败=True)[1])

# ---------- 7. 学员拉取结果 + 发布 v1.1.0 ----------
步骤("⑤ 学员回 main 拉取，运行；再打 v1.1.0 附注标签并推送")
跑(本地, "switch", "main")
print(跑(本地, "pull", "--no-rebase", "origin", "main")[1].splitlines()[0])
r = subprocess.run([sys.executable, "-c", "from 留言工具 import 平均字数, 导出文本; print(平均字数(['快递太慢了','包装很好'])); print(导出文本(['好评','差评']))"],
                   cwd=本地, capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
print(r.stdout.strip())
跑(本地, "tag", "-a", "v1.1.0", "-m", "发布 v1.1.0：新增导出文本(留言)")
print(跑(本地, "push", "origin", "v1.1.0")[1])
print("git describe --tags：", 跑(本地, "describe", "--tags")[1])
print("标签对象类型：", 跑(本地, "cat-file", "-t", "v1.1.0")[1], "｜ 标签对象字节：", 跑(本地, "cat-file", "-s", "v1.1.0")[1])
_, 图 = 跑(本地, "log", "--oneline", "--graph", "-5")
print(图)
print("\n闭环完成：钩子拦住直推 → PR 评审 + CI → 合并提交进 main → 附注标签 v1.1.0 发布。")
```

实跑输出（`python day44_mini.py`）：

```text
== ① 初始提交 v1.0.0，首次推 main，打附注标签 v1.0.0 ==
To ../远程44.git
 * [new branch]      main -> main
To ../远程44.git
 * [new tag]         v1.0.0 -> v1.0.0

== ② 直接在 main 上改一行并推送 → 被分支保护拒绝 ==
退出码 1
remote: 分支保护拒绝：main 只接受 PR 合并提交（两父 + 标题 Merge PR #N: ...）：hotfix: 直接改 main
To ../远程44.git
 ! [remote rejected] main -> main (pre-receive hook declined)
error: failed to push some refs to '../远程44.git'

== ③ 开 feature/导出 分支并提 PR（推 refs/pull/1/head） ==
To ../远程44.git
 * [new branch]      feature/导出 -> feature/导出
To ../远程44.git
 * [new reference]   HEAD -> refs/pull/1/head
PR #1 指向提交： 73e4a85

== ④ PR 机器人：0 票 → 拒；作者自评 → 拒；老李通过 + CI OK → 合并 ==
闸门 1 拒绝： PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）
闸门 1 仍拒绝： PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）
CI： Ran 2 tests in 0.000s / OK ｜退出码 0
合并推送： To ../远程44.git
   807cc6f..cb5d1f4  main -> main
删除远程源分支： To ../远程44.git
 - [deleted]         feature/导出

== ⑤ 学员回 main 拉取，运行；再打 v1.1.0 附注标签并推送 ==
Updating 807cc6f..cb5d1f4
4.5
· 好评
· 差评
To ../远程44.git
 * [new tag]         v1.1.0 -> v1.1.0
git describe --tags： v1.1.0
标签对象类型： tag ｜ 标签对象字节： 170
*   cb5d1f4 Merge PR #1: 增加导出文本函数
|\
| * 73e4a85 feat: 增加导出文本函数并升版本到 1.1.0
|/
* 807cc6f v1.0.0：留言小助手初始版

闭环完成：钩子拦住直推 → PR 评审 + CI → 合并提交进 main → 附注标签 v1.1.0 发布。
```

### 整条流水线怎么串起来（`day44_*.py` 分工）

| 文件 | 角色 | 产出 |
|---|---|---|
| `day44_common.py` | 公共底座：路径、身份、固定时间 `提交时间()`、`git()` 封装、钩子源码、`建远程/建学员仓库/建机器人仓库`、`确保到()` 阶段补跑 | 无（被其他脚本导入） |
| `day44_protect.py` | 第 1 站：装钩子 + 7 类放行/拒绝动作 | `保护44.json` |
| `day44_pr.py` | 第 2 站：PR #1 正常合并、PR #2 CI 红灯关闭 | `PR流程44.json`、`pr记录/PR-01..02.json` |
| `day44_tag.py` | 第 3 站：发布 v1.1.0、两次发布前检查 | `发布44.json` |
| `day44_rebase.py` | 第 4 站：PR #3 落后→rebase→作废→重评→合并→v1.2.0→冲突演示 | `变基44.json` |
| `day44_cherry.py` | 第 5 站：PR #4 → release/1.2 → cherry-pick → v1.2.1 | `摘樱桃44.json` |
| `day44_tool.py` | 两个类 `PR机器人`、`发布管理` + 第 6 站导出 | `PR清单44.json`、`协作日志44.md` |
| `day44_handcalc.py` | 第 7 站：10 段手算 | `手算44.json` |
| `day44_errors.py` | 第 8 站：13 个坑（独立目录 `git报错44/`） | `报错44.json` |
| `day44_check.py` | 第 9 站：91 条自检 | `自检44.json` |
| `day44_hw.py` + `_hw44_check.py` | 今日作业 + 独立复核（`git作业44/`） | `作业结果44.json`、`作业日志44.md`、`作业复核44.json` |
| `day44_report.py` | 汇总报告 | `报告44.md` |
| `day44_mini.py` | 单文件最小闭环（自包含） | `git迷你44/` |

**阶段补跑机制**：每个脚本开头 `确保到("day44_xxx.py")` 读 `code/git协作44/.done` 里的阶段号；如果演示目录停在前一站就直接用，否则自动把前面的站按顺序重跑一遍（子进程带 `DAY44_SKIP_ENSURE=1` 防止递归）。所以你单独运行第 5 站也能得到完整环境。**重跑指纹一致**靠三件事：固定身份、固定 `GIT_AUTHOR_DATE/GIT_COMMITTER_DATE`（`提交时间(n)` 用 `datetime + timedelta` 生成，分钟超过 59 自动进位）、相对远程地址 `../远程仓库44.git`。

---

## 英语术语表

| 英文 | 中文/大白话 | 英文 | 中文/大白话 |
|---|---|---|---|
| Pull Request (PR) | 合并请求（变更单） | branch protection | 分支保护规则 |
| pre-receive hook | 推送到达时的服务端钩子 | decline / declined | 拒绝 / 被拒 |
| review | 评审 | approve / approval | 通过 / 批准票 |
| dismiss stale reviews | 新推送让旧批准作废 | CI (Continuous Integration) | 持续集成（自动跑测试） |
| merge commit | 合并提交（两个父） | merge conflict | 合并冲突 |
| rebase | 变基（把提交搬到新地基） | cherry-pick | 摘樱桃（只搬一个提交） |
| fast-forward | 快进 | non-fast-forward | 非快进 |
| force-with-lease | 带租约的强推（先核对远程位置） | tag | 标签 |
| annotated tag | 附注标签（带作者、时间、说明） | lightweight tag | 轻量标签（只是一个指针） |
| semver | 语义化版本（主.次.修） | major / minor / patch | 主版本 / 次版本 / 修订号 |
| release branch | 发布/维护分支 | hotfix | 热修复 |
| release notes | 发布说明 | changelog | 变更日志 |
| refspec | 引用规格（源:目标） | refs/pull/N/head | PR 样稿引用 |
| describe | 描述（最近标签 + 距离） | distance | 距离（标签之后几个提交） |
| gate | 闸门（合并前的检查） | guard | 守卫（前置校验） |
| stale | 过期的 | immutable | 不可变的 |
| destination | 目的地 | upstream | 上游 |
| diff | 差异 | patch | 补丁 |
| revert | 撤销（生成反向提交） | abort | 中止 |

---

## 报错排查手册（看到什么 → 为什么 → 怎么办）

| 屏幕上的话 | 原因 | 怎么办 |
|---|---|---|
| `! [remote rejected] main -> main (pre-receive hook declined)` + `main 只接受 PR 合并提交` | 直接往 main 推了普通提交 | 开 feature 分支 → 提 PR → 评审 + CI → 用机器人合并 |
| `受保护分支 main 禁止强推或回退（非快进）` | 在 main 上 amend / reset / rebase 后强推 | 不要在 main 改写历史；要改就新分支新 PR |
| `受保护分支 main 禁止删除` | `git push origin --delete main` | main 永远不删；废弃代码用 revert |
| `发布标签必须是附注标签（git tag -a）` | 用了轻量标签 `git tag v1.0.1` | `git tag -d v1.0.1` 后重新 `git tag -a v1.0.1 -m "发布说明"` |
| `标签名必须形如 v主.次.修` | 标签叫 `release-1`、`v1.0` 之类 | 改成 `v1.0.0` 格式 |
| `标签不可变，已存在禁止覆盖` | 对已推送标签 `tag -f` 后强推 | 标签不可改；发错了就发下一个版本号并在发布说明里注明 |
| `PR #1 需要至少 1 名非作者评审通过（当前有效 0 票）` | 没评审，或只有作者自评 | 找另一位同事 `评审(编号, "老李", "通过", "意见")` |
| `PR #2 的 CI 检查未通过（Ran 5 tests → FAILED (failures=1)），禁止合并` | 测试有失败 | 修代码或修测试，推新提交、刷新 PR、重新跑检查 |
| `PR #3 源分支落后 main 2 个提交，请先 git rebase origin/main 再合并` | 分支基线旧了 | `git fetch origin` → `git rebase origin/main` → `--force-with-lease` 推分支与 PR 样稿 → 重新评审 |
| `CONFLICT (content): Merge conflict in 版本.txt` + `UU 版本.txt` | rebase/merge 时两边改同一行 | 改文件删三行标记 → `git add` → `git rebase --continue`（或 `git rebase --abort` 放弃） |
| `error: commit … is a merge but no -m option was given.` | 对合并提交 cherry-pick | 摘 feature 分支上的普通提交；非要摘合并提交加 `-m 1` |
| `! [rejected] feature/变基 -> feature/变基 (non-fast-forward)` | rebase 后指纹变了，远程还是旧的 | 确认只有你在用这条分支：`git push --force-with-lease origin feature/变基` |
| `版本.txt 是 1.1.0，标签却是 v1.1.1，两者不一致，拒绝发布` | 忘了升版本文件 | 在 PR 里把 `版本.txt` 改成 1.1.1 并合并后再发布 |
| `本地 main（59f5c12）不是最新 origin/main（3dcad4f），先 git pull --no-rebase 再发布` | 没先拉取就发布 | `git pull --no-rebase origin main` 后重跑发布 |
| `标签 v1.1.0 已存在，标签不可变，不能重打` | 重复发布同一版本 | 换新版本号；或确认只是本地残留：`git tag -d` 后 `git fetch origin --tags` |
| 推了 feature 分支，PR 里看到的还是旧代码 | `refs/pull/N/head` 没更新 | 再推 `git push origin HEAD:refs/pull/N/head` 或调用 `刷新PR()` |
| 标签推送成功，但指向的是旧提交 | 打标签前没 `git pull` | 删掉错误标签（本地 + 让管理员删远程）后，在最新 main 上重打；发布前用 `发布管理.打标签()` |

---

## 今日作业（约 30 分钟）

1. **跑最小闭环**（3 分钟）：`cd code && python day44_mini.py`，把输出里「退出码 1」那一行、`refs/pull/1/head`、`Merge PR #1`、`v1.1.0` 四处圈出来。
2. **跑第 1 站**（3 分钟）：`python day44_protect.py`，数一数 6 个「分支保护拒绝」分别拦的是哪 6 个动作，抄在纸上。
3. **跑第 2 站**（4 分钟）：`python day44_pr.py`，回答：PR #1 的合并提交有几个父？分别是哪两个指纹？PR #2 为什么被关闭？
4. **跑第 3 站**（3 分钟）：`python day44_tag.py`，抄下 `git show --no-patch v1.1.0` 的 Tagger 行和 `git describe --tags` 的输出。
5. **跑第 4、5 站**（6 分钟）：`python day44_rebase.py` 与 `python day44_cherry.py`，回答：变基前 `203e55f` 为什么变成 `14a5597`？`git cherry -v` 前面的 `-` 是什么意思？
6. **跑第 7、8 站**（5 分钟）：`python day44_handcalc.py` 与 `python day44_errors.py`，手算 3÷8、4÷3、6÷14、4÷5、191−168，并对坑 12、坑 13 各写一句「现象 / 原因 / 修法」。
7. **自检与作业**（6 分钟）：`python day44_check.py` 看到 `自检结果：91 / 91 项通过`；`python day44_hw.py` → `python _hw44_check.py` 看到 `作业复核：35 / 35 项通过`；`python day44_report.py` 生成 `报告44.md`。
8. **加分**（5 分钟）：把 `day44_protect.py` 里钩子的「main 只收 PR 合并提交」改成「只收 PR #1 的合并提交」（`编号.group(1) == "1"`），重跑，看看 PR #3 合并时会发生什么，再改回来。

> 作业交付标准：能不看课文说出「直接推 main 被拒 → 提 PR → 评审 + CI → 合并 → 打标签」每一步的退出码或输出关键词；能解释两个静默坑为什么退出码是 0。

---

## 自测（7 题，含报错排查；先自己写，再点开答案）

**题 1（概念）**：为什么钩子里 `if 旧 != 零:` 这一层判断不能省？如果省掉，会发生什么？

<details><summary>答案</summary>
`旧 == 零` 表示这个引用在远程还不存在，也就是「首次建 main」。仓库初始化时必须允许这一次推送，否则 main 永远建不起来。如果省掉这层判断，第一次 `git push -u origin main` 的旧指纹是全 0，`merge-base --is-ancestor 旧 新` 会失败（全 0 不是任何提交的祖先），首次推送就会被「禁止强推或回退」误拦，仓库无法初始化。</details>

**题 2（读输出）**：`v1.1.0` 标签对象 170 字节、`v1.2.0` 171 字节。请算出 `v1.2.0` 的说明文字是多少字节，并说明公式。

<details><summary>答案</summary>
公式：标签对象字节 = 128 字节固定头部 + 说明文字 UTF-8 字节数。v1.2.0 说明是「发布 v1.2.0：新增关键词计数模块」：发布 6 + 空格 1 + v1.2.0 6 + ：3 + 新增关键词计数模块 9 个汉字 × 3 = 27，合计 6+1+6+3+27 = 43 字节；128 + 43 = 171，与实测一致。v1.1.0 说明 42 字节 + 128 = 170 也一致。</details>

**题 3（手算）**：main 上有 8 个提交、其中 3 个合并提交；全库 10 个提交、其中 3 个合并。两个占比各是多少？为什么 main 的提交数比「初始 1 个 + 3 个功能提交 + 3 个合并 = 7」多了 1 个？

<details><summary>答案</summary>
main 占比 3 ÷ 8 = 37.5%；全库占比 3 ÷ 10 = 30.0%。main 的 8 个提交是：初始 1 个（59f5c12）+ 功能提交 4 个（6917d03、14a5597、68f388a、f9acc25）+ 合并提交 3 个（66e8552、702795a、40a5782）。PR #3 的 feature 分支上有两个提交：功能提交 14a5597 和版本提交 68f388a，所以功能提交是 4 个不是 3 个，1+4+3 = 8。</details>

**题 4（报错排查）**：同事说：「我 rebase 完，`git push origin feature/关键词` 报 `! [rejected] … (non-fast-forward)`，我就加了 `--force` 推上去了，但 PR 页面里看到的还是旧代码，CI 也还是旧的绿灯。为什么？」

<details><summary>答案</summary>
两个问题叠加：一是 rebase 改写了提交指纹，远程分支还是旧的，普通 push 必然 non-fast-forward，用 `--force-with-lease` 更新分支本身没错（feature 分支是个人草稿）。二是 PR 页面读的是 `refs/pull/N/head`，它不会因为推了 `refs/heads/feature/关键词` 自动更新，所以 PR 里还是旧提交、旧 CI 结果。修法：再执行 `git push --force origin HEAD:refs/pull/N/head`（或调用 `PR机器人.刷新PR(N)`），然后重新评审、重新跑 CI。</details>

**题 5（报错排查）**：学员在 main 上执行 `git tag -a v1.1.0 -m "发布"` 然后 `git push origin v1.1.0`，屏幕显示 `* [new tag] v1.1.0 -> v1.1.0` 成功，但同事说「v1.1.0 里怎么没有导出文本功能」。发生了什么？怎么预防？

<details><summary>答案</summary>
学员本地 main 停在旧的 v1.0.0 提交（59f5c12），没先 `git pull --no-rebase origin main`；机器人推上来的 PR #1 合并提交（66e8552）只存在于远程。标签打在了旧提交上，钩子只校验「附注标签 + 名字合规 + 新标签」照单放行，所以退出码 0 但标签指错位置。预防：发布前 `git fetch origin --tags` 并核对 `git rev-parse HEAD` 等于 `git rev-parse origin/main`，或者直接用 `发布管理.打标签()`，它会在本地不是最新时抛「本地 main 不是最新 origin/main，先 git pull --no-rebase 再发布」。</details>

**题 6（报错排查）**：执行 `git cherry-pick 40a5782`（这是 PR #4 的合并提交）报 `error: commit 40a5782… is a merge but no -m option was given.`，文件没有任何改动。为什么？正确做法是什么？

<details><summary>答案</summary>
合并提交有两个父（main 旧头和 PR 样稿），cherry-pick 不知道按哪个父计算「这个提交改了什么」，所以直接报错退出，且不会进入 cherry-pick 状态（`git status` 干净）。正确做法是摘 feature 分支上的普通提交 `f9acc25`（PR #4 的补丁提交）；如果确实要摘合并提交，需要 `-m 1`（以第一个父为基线）或 `-m 2`，但通常不推荐。</details>

**题 7（判断）**：下面三种做法哪个对？A. 在 main 上 `git commit --amend` 后 `git push --force origin main`；B. 在 `feature/导出` 上 `git rebase origin/main` 后 `git push --force-with-lease origin feature/导出`；C. 在 `release/1.2` 上把 main 整个 merge 过来发补丁版。

<details><summary>答案</summary>
B 对。A 错：main 受保护，amend 改写了历史，强推会被钩子以「受保护分支 main 禁止强推或回退（非快进）」拒绝，而且会破坏别人基于 main 的工作。C 错：release/1.2 只应该用 cherry-pick 摘需要的修复（f9acc25），把 main 整个 merge 过来会把下个版本的新功能一起带进补丁版。B 正确：feature 分支是个人分支，rebase 后用 `--force-with-lease` 更新，同时还要更新 `refs/pull/N/head` 并重新评审。</details>

---

## 下节课预告

下一站：**Git 协作进阶②：Fork 与上游同步、rebase 交互式整理提交、Git Hook 自动化（pre-commit / commit-msg）**——在团队工作流上再进一步：没有写权限时怎么 fork 提 PR、怎么把一堆「修拼写」的碎提交压成一条干净的提交、怎么用本地钩子在提交前自动跑测试与检查提交信息格式。以届时 `progress_tech.md` 的「下一站」为准。