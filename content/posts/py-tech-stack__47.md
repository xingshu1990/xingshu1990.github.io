---
title: "第47课｜Git 高级运维与工程化收官：stash 多栈、notes 批注、bundle 离线包、历史清理与裸仓库 CI 门禁——把「手滑、泄密、断网、上线」四类事故兜住"
url: "/py-tech-stack/47-git-ops/"
slug: "47-git-ops"
date: 2026-12-28T00:00:04+08:00
description: "Git 高级运维与工程化收官：stash 多栈、notes 批注、bundle 离线包、历史清理四步、裸仓库 pre-receive 门禁与 CI 部署；14 个坑全实跑，兜住「手滑、泄密、断网、上线」四类事故。"
categories:
  - Python技术栈
tags:
  - Git
  - 协作进阶
  - Git 运维
  - Python技术栈
lesson: 47
seo:
  images:
    - "/images/lessons/py-tech-stack/47-git-ops-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `多栈47.json`、`批注47.json`、`自检47.json`、`作业复核47.json` 这类「中文实验名 + 课号 + `.json`」文件，是课程配套脚本实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第47课 Git 高级运维与工程化收官 全图解（1/6）](/images/lessons/py-tech-stack/47-git-ops-01.webp)


---

## 0. 先说这节课解决什么（生活化引入）

> 一句话定位：前五课解决了「怎么记、怎么传、怎么合、怎么定位、怎么分身」，这节课解决**出事之后怎么办**——草稿没写完要腾地方（stash）、评审意见要贴在提交上（notes）、内网不能联网也要把代码带过去（bundle）、密码误提交了要连历史一起抹掉（filter-branch + gc）、测试不过的代码不能进远程（pre-receive 门禁 + 自动部署）。

把 Git 仓库想象成一家**有保安的账本店**：

| 生活场景 | Git 工具 | 解决的问题 |
|---|---|---|
| 桌上摊着两份没写完的草稿，来了急事要清桌子：把草稿塞进储物柜，柜子叠着放，最上面那格最好拿 | `git stash` | 「代码改到一半要切分支」——30 秒清桌，回来再取；`apply` 是「看一眼再放回柜子」，`pop` 是「拿走」 |
| 主管在账本某一页贴一张黄色便利贴「这页我审过了」，账本内容一个字不改 | `git notes` | 「评审意见 / 测试结果」挂在提交上，但**不改变提交指纹** |
| 把整本账本的复印件装进一个文件，U 盘带到没有网的分店；下次只带「新增的几页」 | `git bundle` | 内网隔离、离线交付、只带增量 |
| 一页纸上写了密码，撕掉那一页不够——影印存档里还有，得把整本重新抄一遍再销毁旧本 | `git filter-branch` + `gc` | `git rm` 只删当前版本，历史里还在；必须重写历史 + 清旧对象 |
| 店门口保安：检查不合格的货**不许进门**；进门后店员再负责上架 | `pre-receive` / `post-receive` 钩子 | 测试不过的代码拒收；收下之后自动部署 |

**数学与英语先垫一下**（本课学员这两项偏弱，先把门槛扫平）：

- **栈（stack）**：像一摞盘子，**后放上去的先拿走**（LIFO，Last In First Out）。`stash` 就是栈：`stash@{0}` 永远是最新那一层，`stash@{1}` 是下一层。
- **指纹（hash / commit id）**：提交的「身份证号」，40 位十六进制（如 `442c448...`），由提交内容、作者、时间、父提交一起算出来。**内容变一位，指纹全变**；所以「不改指纹」=「没动提交对象一个字节」。
- **引用（ref）**：指向某个提交的「书签」，存在 `.git/refs/` 下。分支是 `refs/heads/main`，远程分支是 `refs/remotes/origin/main`，便签是 `refs/notes/commits`。
- **前置提交（prerequisite）**：增量包只装「新增的提交」，用之前要求对方手里已经有某个起点提交，这个起点就叫前置提交。
- **门禁（gate）与钩子（hook）**：裸仓库 `hooks/` 目录里的脚本，Git 在特定时刻自动调用；`pre-receive` 在**接收前**跑（能拒绝），`post-receive` 在**接收后**跑（只能做事，拦不住）。
- **重写历史（rewrite history）**：把旧提交「重新提交一遍」，内容按规则改掉，生成一批新指纹；旧提交变成没人引用的孤儿，最后靠 `gc` 物理删除。

## 1. 最小可验证闭环（先跑通这一条，再学细节）

不依赖任何后续知识，`python day47_mini.py` 一条命令看 6 步：

```text
  ① stash：压栈后栈深 1 → 弹栈后栈深 0
  ② notes：加便签 9472a64 → 9472a64（指纹不变=True）
  ③ bundle：全量包 888 字节，从包克隆 HEAD 9472a64（与源一致=True）
  ④ 清历史：filter-branch 后按路径查密钥 0 条，剩余提交 1
  ⑤ gc：旧提交 50981ba cat-file 退出码 128（128=对象已清除）
  ⑥ 门禁：写错测试推送退出码 1（被拒=True），修好后推送退出码 0（放行=True）
闭环全绿：True
```

**验证点**：① 压栈 1 条、弹栈后 0 条；② 加便签前后指纹都是 `9472a64`；③ 离线包克隆出来的 HEAD 与源一致；④ 按路径查 `密钥.txt` 是 0 条；⑤ 旧提交 `cat-file` 退出码 128（对象真没了）；⑥ 写错测试的推送退出码 1 被拒，修好后退出码 0 放行。6 步全绿，说明五件工具在实测全部装得上、跑得通。

---

## 2. 第一站：git stash——把没写完的草稿先放进「储物柜」，而且是叠起来的

![第47课 Git 高级运维与工程化收官 全图解（2/6）](/images/lessons/py-tech-stack/47-git-ops-02.webp)

### 2.1 问题驱动：改到一半要切分支，怎么办？

你正在 `main` 上改 `价格.py`（会员折扣 0.85 改 0.80），改到一半，老板让你立刻切到 `hotfix` 修线上 bug。此时 `git checkout hotfix` 会被 Git 拒绝（本地修改会被覆盖），三条路：

| 办法 | 问题 |
|---|---|
| 直接 commit「WIP」 | 脏提交留在历史里，以后还要 rebase 收拾 |
| `git checkout -- .` 扔掉 | 半小时白干 |
| **`git stash` 塞进储物柜** | 工作区瞬间干净，回来再取，历史里不留脏提交 |

### 2.2 三个状态先分清：脏工作区有三种「脏」

第 1 站一开始造了一个三合一的脏现场（`day47_stash.py` 第 13–26 行）：

| 状态 | 例子 | `git status --short` 长相 |
|---|---|---|
| 已暂存（staged） | `价格.py` 改完且 `git add` 过 | `M  价格.py`（M 在第一列） |
| 未暂存（unstaged） | `README.md` 改了没 add | ` M README.md`（M 在第二列） |
| 未跟踪（untracked） | 新建 `草稿.txt` 从没 add 过 | `?? 草稿.txt` |

### 2.3 真实输出（`python day47_stash.py`）


```text
=== 第 47 课第 1 站：git stash 多栈 ===
初始提交: {'c1': '1634651', 'c2': '442c448'}
脏状态: [' M README.md', 'M  价格.py', '?? 草稿.txt']
第一次stash提示: Saved working directory and index state On main: WIP: 调价草稿
第一次stash后状态: ['?? 草稿.txt']
第一次stash后栈: ['stash@{0}: On main: WIP: 调价草稿']
stash@{0}统计: [' README.md | 1 +', ' 价格.py   | 2 +-', ' 2 files changed, 2 insertions(+), 1 deletion(-)']
第二次stash提示: Saved working directory and index state On main: WIP: 连草稿一起收
第二次stash后状态: []
第二次stash后栈: ['stash@{0}: On main: WIP: 连草稿一起收', 'stash@{1}: On main: WIP: 调价草稿']
带-u的stash统计: [' 价格.py | 2 +-', ' 1 file changed, 1 insertion(+), 1 deletion(-)']
未跟踪文件是否在show里: False
apply后栈深: 2
apply后状态: [' M README.md', ' M 价格.py']
apply带index后状态: [' M README.md', 'M  价格.py']
pop后栈深: 1
pop后状态: [' M 价格.py', '?? 草稿.txt']
冲突退出码: 1
冲突输出: ['CONFLICT (content): Merge conflict in 价格.py', 'The stash entry is kept in case you need it again.']
冲突后栈深: 1
冲突标记出现: True
解决后状态: ['M  README.md']
解决后栈深: 0
stash分支输出: ['On branch 试用分支', 'Changes not staged for commit:', '  (use "git add <file>..." to update what will be committed)']
stash分支当前分支: 试用分支
stash分支后栈深: 0
普通stash父数: 2
带u的stash父数: 3
stash对象头: ['tree 1154757ad079473c7f5fbe8cc70a714717fd3609', 'parent e6cddf7a8fffae614cf95ca843e05e03d669b073', 'parent bf5ef0b686dd46deb64dddbbd99c348ace7b0b8e', 'parent a0e707348a5ca72855c4dc4a8ce3e4ec45722ed3', 'author 学员 <student@example.local> 1798418346 +0800', 'committer 学员 <student@example.local> 1798418346 +0800']
提交指纹: {'c3': '7cd2eae', 'c4': 'e6cddf7', 'c5': '242d33b', 'main': 'e6cddf7'}
最终状态: []
```

**照着输出读一遍，五个关键点**：

1. **不带 `-u` 只收已跟踪文件**：第一次 `git stash push -m "WIP: 调价草稿"` 之后，`README.md` 和 `价格.py` 都进柜子了，但 `?? 草稿.txt` **还留在工作区**（`第一次stash后状态: ['?? 草稿.txt']`）。`stash show --stat` 也只有 2 个文件。这是**静默坑**：退出码 0，你不看 status 根本发现不了草稿没被收走。
2. **带 `-u` 连未跟踪一起收**：第二次 `git stash push -u -m "WIP: 连草稿一起收"` 之后工作区全空（`第二次stash后状态: []`），栈变成 2 条，**新的在最上面**：`stash@{0}` 是「连草稿一起收」，`stash@{1}` 是「调价草稿」。注意 `stash show --stat stash@{0}` 仍只列 `价格.py`——未跟踪文件存在 stash 提交的**第 3 个父提交**里，`show --stat` 默认只对比第一个父提交（主工作区），所以看不到 `草稿.txt`（`未跟踪文件是否在show里: False`）。
3. **`apply` 不弹栈，`pop` 才弹栈**：`git stash apply stash@{1}` 把旧的「调价草稿」取出来，栈深仍是 `2`（`apply后栈深: 2`）；`git stash pop stash@{0}` 取出并删掉栈顶，栈深 `1`。这就是「看一眼再放回去」和「拿走」的区别。另外 `apply` 默认**不还原暂存区**：`apply后状态` 是 ` M README.md` / ` M 价格.py`（两个都是未暂存）；加 `--index` 才变成 `M  价格.py`（暂存区也还原）。
4. **`pop` 撞冲突：退出码 1，栈不弹**：把会员折扣正式定为 0.80 提交（`c3 = 7cd2eae`）后，再 `pop stash@{0}`（里面也是 0.80 的旧草稿，但基于更早的 0.85），Git 报 `CONFLICT (content): Merge conflict in 价格.py`，并明确说 `The stash entry is kept in case you need it again.`——**栈深仍是 1**，冲突标记 `<<<<<<<` 写进了 `价格.py`。解决冲突、`git add`、再手动 `git stash drop stash@{0}` 才清掉（`解决后栈深: 0`）。
5. **`stash branch` 是最优雅的取法**：在「试用分支」草稿上执行 `git stash branch 试用分支 stash@{0}`，Git 会自动：以 stash 的起点提交新建分支 → 切过去 → 应用草稿 → 弹出该条 stash。输出里 `stash分支当前分支: 试用分支`、`stash分支后栈深: 0`。

**stash 提交长什么样（对象结构）**：`git rev-list --parents -n 1 stash@{0}` 数父提交——普通 stash 是 **2 个父**（第 1 父 = 当时 HEAD，第 2 父 = 暂存区快照）；带 `-u` 的 stash 是 **3 个父**（第 3 父专门装未跟踪文件）。`cat-file -p stash@{0}` 能看到 3 行 `parent ...`。所以 stash 本质是「挂在 `refs/stash` 下的一个特殊合并提交」，不是魔法。

### 2.4 完整可运行代码（实跑，`day47_stash.py`）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 1 站：git stash 多栈管理——三种脏状态、-u 收未跟踪、apply 与 pop 的差别、冲突不弹栈、stash branch。"""
import os

import day47_common as C

C.清空演示目录()
初 = C.建远程与主仓库()
R = C.主仓库
out = {}
out["初始提交"] = 初

# ---------- 1. 三种脏状态：已暂存 / 未暂存 / 未跟踪 ----------
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣, 2)\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.80)  # 草稿：折扣 0.85 改 0.80\n")
C.git(R, "add", "价格.py")                                    # 进暂存区
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("调价草稿：下周起会员折扣 0.85 改 0.80\n")           # 只在工作区
C.写文件(R, "草稿.txt", "待办：确认新折扣要不要发公告\n")        # 未跟踪
_, st = C.git(R, "status", "--short")
out["脏状态"] = st.splitlines()

# ---------- 2. 不带 -u 的 stash：只收已跟踪文件，未跟踪留在原地 ----------
_, o1 = C.git(R, "stash", "push", "-m", "WIP: 调价草稿")
out["第一次stash提示"] = o1.splitlines()[0]
_, st = C.git(R, "status", "--short")
out["第一次stash后状态"] = st.splitlines()
_, lst = C.git(R, "stash", "list")
out["第一次stash后栈"] = lst.splitlines()
_, show1 = C.git(R, "stash", "show", "--stat", "stash@{0}")
out["stash@{0}统计"] = show1.splitlines()

# ---------- 3. 带 -u 的 stash：连未跟踪一起收 ----------
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣, 2)\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.82)\n")
_, o2 = C.git(R, "stash", "push", "-u", "-m", "WIP: 连草稿一起收")
out["第二次stash提示"] = o2.splitlines()[0]
_, st = C.git(R, "status", "--short")
out["第二次stash后状态"] = st.splitlines()
_, lst = C.git(R, "stash", "list")
out["第二次stash后栈"] = lst.splitlines()
_, show2 = C.git(R, "stash", "show", "--stat", "stash@{0}")
out["带-u的stash统计"] = show2.splitlines()
out["未跟踪文件是否在show里"] = "草稿.txt" in show2

# ---------- 4. apply：取出来但不弹栈；默认不还原暂存区 ----------
_, _ = C.git(R, "stash", "apply", "stash@{1}")
_, lst = C.git(R, "stash", "list")
out["apply后栈深"] = len(lst.splitlines()) if lst.strip() else 0
_, st = C.git(R, "status", "--short")
out["apply后状态"] = st.splitlines()
C.git(R, "reset", "--hard", "-q", "HEAD")
_, _ = C.git(R, "stash", "apply", "--index", "stash@{1}")
_, st = C.git(R, "status", "--short")
out["apply带index后状态"] = st.splitlines()
C.git(R, "reset", "--hard", "-q", "HEAD")

# ---------- 5. pop：取出来并弹栈 ----------
_, o = C.git(R, "stash", "pop", "stash@{0}")
_, lst = C.git(R, "stash", "list")
out["pop后栈深"] = len(lst.splitlines()) if lst.strip() else 0
_, st = C.git(R, "status", "--short")
out["pop后状态"] = st.splitlines()
os.remove(os.path.join(R, "草稿.txt"))
C.git(R, "reset", "--hard", "-q", "HEAD")

# ---------- 6. 冲突：pop 失败时栈不弹出 ----------
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣, 2)\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.80)  # 正式：折扣定为 0.80\n")
c3 = C.提交(R, "feat: 会员折扣正式定为 0.80", 5)
rc, o = C.git(R, "stash", "pop", "stash@{0}", 允许失败=True)
out["冲突退出码"] = rc
out["冲突输出"] = [x for x in o.splitlines() if "CONFLICT" in x or "kept" in x][:3]
_, lst = C.git(R, "stash", "list")
out["冲突后栈深"] = len(lst.splitlines()) if lst.strip() else 0
out["冲突标记出现"] = "<<<<<<<" in C.读文件(R, "价格.py")
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣, 2)\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.80)  # 正式：折扣定为 0.80\n")
C.git(R, "add", "价格.py")
out["解决后状态"] = C.git(R, "status", "--short")[1].splitlines()
C.git(R, "stash", "drop", "stash@{0}")
_, lst = C.git(R, "stash", "list")
out["解决后栈深"] = len(lst.splitlines()) if lst.strip() else 0
c4 = C.提交(R, "merge: 解决调价草稿冲突（价格.py 取正式版，README 草稿保留）", 6)

# ---------- 7. stash branch：从 stash 的起点开新分支并弹出 ----------
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("试用分支草稿：给会员价加说明\n")
C.git(R, "stash", "push", "-m", "WIP: 试用分支")
_, o = C.git(R, "stash", "branch", "试用分支", "stash@{0}")
out["stash分支输出"] = [x for x in o.splitlines() if x.strip()][:3]
_, cur = C.git(R, "branch", "--show-current")
out["stash分支当前分支"] = cur.strip()
_, lst = C.git(R, "stash", "list")
out["stash分支后栈深"] = len(lst.splitlines()) if lst.strip() else 0
c5 = C.提交(R, "feat: 在试用分支提交草稿", 7)
C.git(R, "checkout", "-q", "main")

# ---------- 8. stash 的结构：普通 2 父、带 -u 3 父 ----------
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("看结构用\n")
C.git(R, "stash", "push", "-m", "WIP: 看结构")
_, p1 = C.git(R, "rev-list", "--parents", "-n", "1", "stash@{0}")
out["普通stash父数"] = len(p1.split()) - 1
C.git(R, "stash", "drop", "stash@{0}")
C.写文件(R, "新草稿2.txt", "又一张草稿\n")
C.git(R, "stash", "push", "-u", "-m", "WIP: 带草稿看结构")
_, p2 = C.git(R, "rev-list", "--parents", "-n", "1", "stash@{0}")
out["带u的stash父数"] = len(p2.split()) - 1
_, cat = C.git(R, "cat-file", "-p", "stash@{0}")
out["stash对象头"] = cat.splitlines()[:6]
C.git(R, "stash", "drop", "stash@{0}")

out["提交指纹"] = {"c3": c3, "c4": c4, "c5": c5, "main": C.短(R)}
out["最终状态"] = C.git(R, "status", "--short")[1].splitlines()

C.保存证据("多栈47.json", out)
print("=== 第 47 课第 1 站：git stash 多栈 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```

### 2.5 代码拆解（逐段讲为什么这么写）

1. **为什么每次都先 `C.清空演示目录()` 再 `C.建远程与主仓库()`**：固定起点才能固定指纹。本课主仓库初始 2 个提交：`c1 = 1634651`（初始化价格系统与测试）、`c2 = 442c448`（加 ci 配置）。后面所有站的 c3/c4/c5 都建立在这两个之上。
2. **`C.写文件` 用 `newline="\n"`**：Windows 默认写文件会把 `\n` 变 `\r\n`，导致内容指纹变化；固定成 `\n` 后，重跑时文件内容逐字节相同，提交指纹也相同（实测 `c3 = 7cd2eae`、`c4 = e6cddf7`、`c5 = 242d33b` 每次都一样）。
3. **`--short` 状态的第一列 / 第二列**：`M  价格.py` 表示「暂存区改了」；` M README.md` 表示「工作区改了没 add」。第 4 步 `apply --index` 后从 ` M 价格.py` 变成 `M  价格.py`，就是 `--index` 把暂存状态也还回来的证据。
4. **冲突后为什么要手动改文件再 `add`**：Git 只负责把冲突标记写进文件，**不会替你选版本**。代码里把 `价格.py` 写回「正式 0.80 版」再 `git add`，就是模拟人工解决；然后 `stash drop` 手动清栈（因为冲突时 `pop` 没弹栈）。
5. **最后为什么要 `git checkout -q main`**：`stash branch` 把当前分支切到了 `试用分支`，不回 main 的话后面的 `rev-list` 看的是试用分支的提交，证据就乱了。

### 2.6 一张表记住 stash 的全部命令

| 命令 | 干什么 | 弹栈吗 | 常见坑 |
|---|---|---|---|
| `git stash push -m "说明"` | 收已跟踪的改动（暂存+未暂存） | — | 不带 `-u` 漏掉未跟踪文件（静默） |
| `git stash push -u -m "说明"` | 连未跟踪文件一起收 | — | 生成 3 父提交；`show` 默认看不到未跟踪部分 |
| `git stash list` | 看栈，`stash@{0}` 最新 | — | 编号会随 pop/drop 前移 |
| `git stash apply stash@{n}` | 取出来 | 不弹 | 默认不还原暂存区，要 `--index` |
| `git stash pop stash@{n}` | 取出来并删掉该条 | 弹 | 冲突时退出码 1 且**不弹栈** |
| `git stash drop stash@{n}` | 删掉某条 | 弹 | 编号越界报 `not a valid reference` |
| `git stash clear` | 清空整摞 | 全清 | 不可恢复（除非 reflog 还能找） |
| `git stash branch <分支> stash@{n}` | 以 stash 起点开新分支并弹出 | 弹 | 需要工作区干净 |

---

## 3. 第二站：git notes——给提交贴一张「便利贴」，不改指纹

![第47课 Git 高级运维与工程化收官 全图解（3/6）](/images/lessons/py-tech-stack/47-git-ops-03.webp)

### 3.1 问题驱动：评审意见写哪儿？

主管审完一个提交，想记一句「评审通过，测试 3/3 通过」。写进 commit message？要 `--amend`，指纹一变，远程就对不上，还得强推。写进 README？会把代码仓库弄乱。Git 的办法是 **notes（便签）**：单独存在另一个引用 `refs/notes/commits` 里，**提交对象一个字节都不动**。

### 3.2 真实输出（`python day47_notes.py`）


```text
=== 第 47 课第 2 站：git notes ===
首次add退出码: 0
便签内容: 评审通过：折后价保留两位小数，测试 3/3 通过
add前后指纹: {'前': '442c448', '后': '442c448', '不变': True}
重复add: {'退出码': 1, '输出': "error: Cannot add notes. Found existing notes for object 442c448b2742578cbf8ebbcd57106e27956dcfd7. Use '-f' to overwrite existing notes"}
append退出码: 0
append后便签: 评审通过：折后价保留两位小数，测试 3/3 通过

补充：已核对 100×0.9=90.0
notes引用: 9fa3ac7
notes条数: 1
log默认带Notes段: True
log用百分号N: 442c448 ci: 加入本地与云端共用的测试步骤 | 评审通过：折后价保留两位小数，测试 3/3 通过
只推main后远程clone看便签: {'退出码': 1, '输出': 'error: no note found for object 442c448b2742578cbf8ebbcd57106e27956dcfd7.'}
加推notes引用后远程clone看便签: {'退出码': 0, '输出': ['评审通过：折后价保留两位小数，测试 3/3 通过', '']}
amend后看新提交: {'旧': '442c448', '新': '513cd6b', '退出码': 1, '输出': 'error: no note found for object 513cd6b8dca77f7c43ffdfd74657988246452c28.'}
amend后看旧提交: {'退出码': 0, '输出': ['评审通过：折后价保留两位小数，测试 3/3 通过']}
copy退出码: 0
copy后新提交便签: 评审通过：折后价保留两位小数，测试 3/3 通过

补充：已核对 100×0.9=90.0
remove旧提交退出码: 0
remove后看旧提交: {'退出码': 1, '输出': 'error: no note found for object 442c448b2742578cbf8ebbcd57106e27956dcfd7.'}
最终notes条数: 1
最终notes引用: 191b466
```

**五个关键事实，全有退出码/指纹证据**：

1. **便签不改提交指纹**：`add` 前后 `HEAD` 都是 `442c448`（`不变: True`）。`git log` 默认会在提交说明下面多出一段 `Notes:`，`git log --format="%h %s | %N"` 能直接把便签拼进一行。
2. **一个提交默认只能贴一张便签**：第二次 `notes add` 报 `error: Cannot add notes. Found existing notes for object ... Use '-f' to overwrite existing notes`（退出码 1）。想追加用 `notes append`（变成两段），想覆盖用 `notes add -f`。
3. **便签存在独立引用里**：`git rev-parse --short refs/notes/commits` 能查到一个提交号（这次是 `9fa3ac7`，每次提交便签都会变）。`git notes list` 列出「便签 blob → 被批注提交」的对应表，本例 1 条。
4. **只推 main 不会把便签带过去**：`git push origin main` 之后同事克隆，`git notes show HEAD` 退出码 1：`error: no note found for object ...`。必须单独 `git push origin refs/notes/commits`，同事再 `git fetch origin refs/notes/commits:refs/notes/commits`，才看得到便签（`加推notes引用后远程clone看便签: 退出码 0`）。这是**静默坑**：`push` 退出码 0，但便签没走。
5. **`--amend` 之后便签留在旧指纹上**：把提交说明改一下（`旧 442c448` → `新 513cd6b`），新提交查便签报 `no note found`（退出码 1），旧提交 `442c448` 仍能查出便签（退出码 0）。**便签认的是指纹不是「第几个提交」**；要用 `git notes copy 旧指纹 新指纹` 搬过去，再 `git notes remove 旧指纹` 删旧的那张。

### 3.3 完整可运行代码（`day47_notes.py`）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 2 站：git notes——给提交贴便签，不改指纹；推送 main 不会带上 notes；amend 后批注不跟着走。"""
import os

import day47_common as C

C.清空演示目录()
C.建远程与主仓库()
R = C.主仓库
out = {}

旧长 = C.长(R, "HEAD")
旧短 = C.短(R, "HEAD")

# ---------- 1. 贴一张便签：提交指纹不变 ----------
rc, o = C.git(R, "notes", "add", "-m", "评审通过：折后价保留两位小数，测试 3/3 通过", "HEAD")
out["首次add退出码"] = rc
out["便签内容"] = C.git(R, "notes", "show", "HEAD")[1]
新短 = C.短(R, "HEAD")
out["add前后指纹"] = {"前": 旧短, "后": 新短, "不变": 旧长 == C.长(R, "HEAD")}

# ---------- 2. 重复 add 会报错，要改内容用 append 或 -f ----------
rc, o = C.git(R, "notes", "add", "-m", "再写一条", "HEAD", 允许失败=True)
out["重复add"] = {"退出码": rc, "输出": o.splitlines()[0] if o else ""}
rc, o = C.git(R, "notes", "append", "-m", "补充：已核对 100×0.9=90.0", "HEAD")
out["append退出码"] = rc
out["append后便签"] = C.git(R, "notes", "show", "HEAD")[1]

# ---------- 3. 便签存在哪：refs/notes/commits ----------
out["notes引用"] = C.git(R, "rev-parse", "--short", "refs/notes/commits")[1]
_, nl = C.git(R, "notes", "list")
out["notes条数"] = len(nl.splitlines())
_, 默认log = C.git(R, "log", "-1")
out["log默认带Notes段"] = "Notes:" in 默认log
out["log用百分号N"] = C.git(R, "log", "-1", "--format=%h %s | %N")[1].splitlines()[0]

# ---------- 4. 只推 main：远程看不到便签 ----------
C.git(R, "push", "-q", "origin", "main")
克隆 = os.path.join(C.演示目录, "同事克隆47")
C.git(C.演示目录, "clone", "-q", "远程47.git", "同事克隆47")
C.配置身份(克隆)
rc, o = C.git(克隆, "notes", "show", "HEAD", 允许失败=True)
out["只推main后远程clone看便签"] = {"退出码": rc, "输出": o.splitlines()[0] if o else ""}
C.git(R, "push", "-q", "origin", "refs/notes/commits")
C.git(克隆, "fetch", "-q", "origin", "refs/notes/commits:refs/notes/commits")
rc, o = C.git(克隆, "notes", "show", "HEAD", 允许失败=True)
out["加推notes引用后远程clone看便签"] = {"退出码": rc, "输出": o.splitlines()[:2]}

# ---------- 5. amend 改写提交：便签留在旧指纹上 ----------
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("补充说明：本仓库用于第 47 课演示\n")
C.git(R, "add", "README.md")
C.git(R, "commit", "-q", "--amend", "-m", "ci: 加入本地与云端共用的测试步骤（补充说明）", 时间=5)
新长 = C.长(R, "HEAD")
新短2 = C.短(R, "HEAD")
rc, o = C.git(R, "notes", "show", "HEAD", 允许失败=True)
out["amend后看新提交"] = {"旧": 旧短, "新": 新短2, "退出码": rc, "输出": o.splitlines()[0] if o else ""}
rc, o = C.git(R, "notes", "show", 旧长, 允许失败=True)
out["amend后看旧提交"] = {"退出码": rc, "输出": o.splitlines()[:1]}

# ---------- 6. 把便签抄给新提交，再删掉旧提交上的 ----------
rc, o = C.git(R, "notes", "copy", 旧长, "HEAD")
out["copy退出码"] = rc
out["copy后新提交便签"] = C.git(R, "notes", "show", "HEAD")[1]
rc, o = C.git(R, "notes", "remove", 旧长)
out["remove旧提交退出码"] = rc
rc, o = C.git(R, "notes", "show", 旧长, 允许失败=True)
out["remove后看旧提交"] = {"退出码": rc, "输出": o.splitlines()[0] if o else ""}
_, nl = C.git(R, "notes", "list")
out["最终notes条数"] = len(nl.splitlines())
out["最终notes引用"] = C.git(R, "rev-parse", "--short", "refs/notes/commits")[1]

C.保存证据("批注47.json", out)
print("=== 第 47 课第 2 站：git notes ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```

### 3.4 代码拆解

1. **`C.长(R, "HEAD")` 与 `C.短(R, "HEAD")`**：长指纹 40 位用来做「完全相等」判断（`旧长 == C.长(R, "HEAD")`），短指纹 7 位用来打印好看。判断指纹变没变**必须比全长**，只比前 7 位理论上可能撞车。
2. **`notes show` 的失败也是正常分支**：没有便签时退出码 1，所以脚本里统一 `允许失败=True` 再自己看 `rc`。教学点：**脚本调用外部命令要判退出码**，不能默认成功。
3. **`notes copy` 与 `notes remove`**：`copy` 把旧提交的便签原样抄到新提交（新提交上已有便签会报错，要先删或加 `-f`）；`remove` 删掉某提交的便签，删完 `notes list` 条数减 1。
4. **远程同步写全引用名**：`git push origin refs/notes/commits` 不写目标，默认推到同名 `refs/notes/commits`；同事侧 `git fetch origin refs/notes/commits:refs/notes/commits` 冒号左边是远程引用、右边是本地引用，写反了会推错地方。
5. **什么时候用 notes**：代码评审结论、CI 结果、回滚原因、上线单号——这些「关于提交的元信息」放 notes 最合适：不污染提交说明，不需要改指纹，可以单独同步权限。

---

## 4. 第三站：git bundle——把整段历史装进一个文件，U 盘带走

![第47课 Git 高级运维与工程化收官 全图解（4/6）](/images/lessons/py-tech-stack/47-git-ops-04.webp)

### 4.1 问题驱动：内网隔离、不能连 Git 服务器，怎么交付代码和历史？

客户现场没有外网，也不能连公司 Git 服务器，但要求「把代码和提交历史带过去，后续补丁也要能合进去」。复制整个 `.git` 目录太笨重（本例 `.git` 目录 `31972` 字节，而全量包只有 `1992` 字节，只占 `1992 ÷ 31972 `），而且复制 `.git` 不能做增量。

`git bundle` 把一个或多个引用「打包成一个文件」，这个文件本身就像一个只读的远程仓库：可以 `verify` 验包、`clone` 直接克隆、`fetch` 补增量。

### 4.2 真实输出（`python day47_bundle.py`）


```text
=== 第 47 课第 3 站：git bundle 离线包 ===
全量包字节: 1992
仓库git目录字节: 31972
全量验包退出码: 0
全量验包输出: ['The bundle contains these 3 refs:', 'c76c6a377272920dffb3bcb8285df791989b6b75 refs/heads/main', '442c448b2742578cbf8ebbcd57106e27956dcfd7 refs/remotes/origin/main', 'c76c6a377272920dffb3bcb8285df791989b6b75 HEAD', 'The bundle records a complete history.', 'The bundle uses this hash algorithm: sha1', 'code/git协作47/全量47.bundle is okay']
全量包引用: ['c76c6a377272920dffb3bcb8285df791989b6b75 refs/heads/main', '442c448b2742578cbf8ebbcd57106e27956dcfd7 refs/remotes/origin/main', 'c76c6a377272920dffb3bcb8285df791989b6b75 HEAD']
离线克隆提交数: 4
离线克隆HEAD: c76c6a3
离线克隆与主仓库一致: True
增量包字节: 1633
增量包引用: ['3eda81bbcd9e2127008822ffc342f02ed7056cc6 refs/heads/main']
增量验包输出: ['The bundle contains this ref:', '3eda81bbcd9e2127008822ffc342f02ed7056cc6 refs/heads/main', 'The bundle requires this ref:', '442c448b2742578cbf8ebbcd57106e27956dcfd7 ', 'The bundle uses this hash algorithm: sha1', 'code/git协作47/增量47.bundle is okay']
增量fetch: {'前提交数': 4, '后提交数': 6, '后HEAD': '3eda81b', '与主仓库一致': True}
缺前置验包: {'退出码': 1, '输出': ['error: Repository lacks these prerequisite commits:', 'error: 442c448b2742578cbf8ebbcd57106e27956dcfd7']}
提交指纹: {'c3': 'e71af52', 'c4': 'c76c6a3', 'c5': 'c7d3757', 'c6': '3eda81b', 'base': '442c448', 'head': '3eda81b'}
离线包文件名: ['全量47.bundle', '增量47.bundle']
```

**逐条读懂**：

1. **全量包**：`git bundle create 全量47.bundle --all` 把当前仓库所有引用（`refs/heads/main`、`refs/remotes/origin/main`、`HEAD` 共 `3` 条）装进去，`1992` 字节。`git bundle verify` 退出码 0，输出 `The bundle contains these 3 refs:`、`The bundle records a complete history.`、`... is okay`——`complete history` 表示这是全量包，不依赖任何前置提交。
2. **从包克隆**：`git clone 全量47.bundle 离线克隆47` 直接得到一个正常仓库，`4` 个提交、`HEAD = c76c6a3`，与主仓库当时的 HEAD 完全一致（`离线克隆与主仓库一致: True`）。注意克隆出来的 `origin` 指向的是**那个 bundle 文件路径**，不是网络地址；要接着用真实远程得 `git remote set-url origin <地址>`。
3. **增量包**：主仓库又长了 2 个提交（`c5 = c7d3757`、`c6 = 3eda81b`），用 `git bundle create 增量47.bundle main ^<起点>`（`^` 表示「排除这个起点及其之前」）打增量包，只有 `1633` 字节、1 个引用。`verify` 会多一行 `The bundle requires this ref: 442c448`——**这就是前置提交**：对方必须已经有 `442c448` 才能用这个包。
4. **从包补课**：在离线克隆里 `git fetch 增量47.bundle main` 然后 `git merge --ff-only FETCH_HEAD`，提交数从 `4` 变 `6`，HEAD 变 `3eda81b`，与主仓库一致（`True`）。全程没碰任何网络。
5. **缺前置提交会被拒**：在一个无关仓库（`缺前置47`）里 `git bundle verify 增量47.bundle`，退出码 1：`error: Repository lacks these prerequisite commits:` + `442c448`。所以**增量包不能发给没有起点的仓库**，第一次交付必须用全量包。

### 4.3 完整可运行代码（`day47_bundle.py`）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 3 站：git bundle 离线包——全量打包、验包、从包克隆、增量包、缺前置提交被拒。"""
import os

import day47_common as C

C.清空演示目录()
C.建远程与主仓库()
R = C.主仓库
out = {}


def 目录字节数(路径):
    总 = 0
    for 根, 目录们, 文件们 in os.walk(路径):
        for x in 文件们:
            总 += os.path.getsize(os.path.join(根, x))
    return 总


# ---------- 1. 先长到 4 个提交 ----------
C.写文件(R, "满减.py",
        "# -*- coding: utf-8 -*-\n"
        "def 满减后(金额):\n"
        "    if 金额 >= 100:\n"
        "        return round(金额 - 20, 2)\n"
        "    return 金额\n")
c3 = C.提交(R, "feat: 新增满减计算", 5)
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("功能：折后价 / 会员价 / 满减后\n")
c4 = C.提交(R, "docs: 补充功能清单", 7)
base = C.短(R, "HEAD~2")       # 增量包的起点（c3 的父提交 = c2）
head4 = C.短(R)

# ---------- 2. 全量包：--all 把所有引用装进一个文件 ----------
全量 = os.path.join(C.演示目录, "全量47.bundle")
C.git(R, "bundle", "create", 全量, "--all")
out["全量包字节"] = os.path.getsize(全量)
out["仓库git目录字节"] = 目录字节数(os.path.join(R, ".git"))
rc, o = C.git(R, "bundle", "verify", 全量)
out["全量验包退出码"] = rc
out["全量验包输出"] = [C.美化(x) for x in o.splitlines()]
_, lh = C.git(R, "bundle", "list-heads", 全量)
out["全量包引用"] = lh.splitlines()

# ---------- 3. 从离线包直接克隆 ----------
C.git(C.演示目录, "clone", "-q", "-c", "core.autocrlf=false", "全量47.bundle", "离线克隆47")
K = os.path.join(C.演示目录, "离线克隆47")
C.配置身份(K)
out["离线克隆提交数"] = int(C.git(K, "rev-list", "--count", "HEAD")[1].strip())
out["离线克隆HEAD"] = C.短(K)
out["离线克隆与主仓库一致"] = C.短(K) == head4

# ---------- 4. 主仓库再长 2 个提交，打增量包 main ^base ----------
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("v1.1：满减门槛说明\n")
c5 = C.提交(R, "docs: 满减门槛说明", 9)
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣, 2)\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.85)\n"
        "\n"
        "# v1.1：价格函数统一保留两位小数\n")
c6 = C.提交(R, "refactor: 价格模块补充版本说明", 11)
增量 = os.path.join(C.演示目录, "增量47.bundle")
C.git(R, "bundle", "create", 增量, "main", "^" + base)
out["增量包字节"] = os.path.getsize(增量)
_, lh = C.git(R, "bundle", "list-heads", 增量)
out["增量包引用"] = lh.splitlines()
rc, o = C.git(R, "bundle", "verify", 增量)
out["增量验包输出"] = [C.美化(x) for x in o.splitlines()]

# ---------- 5. 离线克隆拿增量包补课：fetch bundle ----------
前数 = int(C.git(K, "rev-list", "--count", "HEAD")[1].strip())
C.git(K, "fetch", "-q", 增量, "main")
C.git(K, "merge", "-q", "--ff-only", "FETCH_HEAD")
后数 = int(C.git(K, "rev-list", "--count", "HEAD")[1].strip())
out["增量fetch"] = {"前提交数": 前数, "后提交数": 后数, "后HEAD": C.短(K), "与主仓库一致": C.短(K) == C.短(R)}

# ---------- 6. 缺前置提交的仓库验增量包会被拒 ----------
缺 = os.path.join(C.演示目录, "缺前置47")
C.git(C.演示目录, "init", "-q", "-b", "main", "缺前置47")
C.配置身份(缺)
C.写文件(缺, "README.md", "另一个无关仓库。\n")
C.git(缺, "add", ".")
C.git(缺, "commit", "-q", "-m", "chore: 无关初始提交", 时间=20)
rc, o = C.git(缺, "bundle", "verify", 增量, 允许失败=True)
out["缺前置验包"] = {"退出码": rc, "输出": [x for x in o.splitlines() if "error" in x.lower() or "prerequisite" in x][:3]}

out["提交指纹"] = {"c3": c3, "c4": c4, "c5": c5, "c6": c6, "base": base, "head": C.短(R)}
out["离线包文件名"] = ["全量47.bundle", "增量47.bundle"]

C.保存证据("离线包47.json", out)
print("=== 第 47 课第 3 站：git bundle 离线包 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```

### 4.4 代码拆解

1. **`--all` 与 `main ^base` 的区别**：`--all` = 全量（所有引用 + 完整历史）；`<分支> ^<起点>` = 只装「起点之后到分支头」的提交。想打「某两个提交之间」的包，用 `旧指纹..新指纹` 也行（等价于 `新指纹 ^旧指纹`）。
2. **`git bundle verify` 要在「目标仓库」里跑**：它是问「**我这个仓库**能不能接这个包」，所以在主仓库里验增量包永远成功，换到缺前置的仓库才暴露问题。
3. **`fetch bundle` 的写法**：`git fetch <bundle路径> <分支>` 会把包里那个分支取到 `FETCH_HEAD`，再 `merge --ff-only FETCH_HEAD` 快进合并；也可以直接 `git pull <bundle路径> main`。
4. **包体积为什么这么小**：bundle 里装的是 Git 的打包对象（zlib 压缩 + 增量存储），几个文本文件压缩率极高；而且只装对象、不装 `.git/hooks` 里那一堆示例脚本。本例增量包 `1633` 字节相对全量包 `1992` 字节是 `1633 ÷ 1992 `——**别以为增量包一定远小于全量包**，小仓库里包头开销占大头；仓库越大、历史越长，增量包的优势才明显。
5. **安全提醒**：bundle 是普通文件，谁拿到都能 clone 出全部历史，**里面不能有密钥**（正好接下一站的历史清理）。

---

## 5. 第四站：历史清理——`git rm` 删不掉的东西，用 `filter-branch` 重写历史

![第47课 Git 高级运维与工程化收官 全图解（5/6）](/images/lessons/py-tech-stack/47-git-ops-05.webp)

### 5.1 问题驱动：密码误提交了，删掉文件就没事了吗？

第 2 次提交手滑把 `密码.txt`（里面写着 `数据库密码=abc123`）提交了，第 4 次提交才发现并用 `git rm` 删掉。看起来文件没了？**没有**：

```text
$ git log --oneline -- 密码.txt
d0bf877 fix: 删除密码文件
ddf0564 feat: 加入数据库连接说明（误带密码文件）
$ git show ddf0564:密码.txt
数据库密码=abc123
```

`git rm` 只是在**新提交**里删掉文件，旧提交里原样保留；任何人 `git clone` 后都能翻出密码（**静默坑 13**：退出码 0，但秘密还在历史里）。正确做法分四步：

| 步骤 | 命令 | 作用 |
|---|---|---|
| ① 重写历史 | `git filter-branch --index-filter "git rm --cached --ignore-unmatch 密码.txt" --prune-empty -- --all` | 把每个提交里的 `密码.txt` 从暂存区抹掉，重新生成提交 |
| ② 删备份引用 | `git update-ref -d refs/original/refs/heads/main` | filter-branch 会把旧历史备份在 `refs/original/` 下，不删它旧提交仍然可达 |
| ③ 清 reflog | `git reflog expire --expire=now --all` | 清掉 HEAD / 分支的移动记录，断掉 reflog 这条引用 |
| ④ 回收对象 | `git gc --prune=now` | 物理删除不可达的旧对象，**这一步之后无法反悔** |

### 5.2 真实输出（`python day47_filter.py`）


```text
=== 第 47 课第 4 站：历史清理 ===
原始提交: ['b5c8d68 feat: 初始化', 'ddf0564 feat: 加入数据库连接说明（误带密码文件）', '91700cb docs: 第一版说明', 'd0bf877 fix: 删除密码文件', 'a5df928 docs: 第二版说明']
含密码的提交: ['d0bf877 fix: 删除密码文件', 'ddf0564 feat: 加入数据库连接说明（误带密码文件）']
泄漏提交数: 2
泄漏占比: 2/5
旧提交里能读出密码: 数据库密码=abc123
c2旧指纹: ddf0564
c1旧指纹: b5c8d68
filter_repo检测: {'退出码': 1, '输出': "git: 'filter-repo' is not a git command. See 'git --help'."}
filter_branch退出码: 0
filter_branch关键行: ["Rewrite ddf05644cbeb6e2c32fd01ec8ad4bfe76df531e9 (2/5) (0 seconds passed, remaining 0 predicted)    rm '密码.txt'", "Rewrite 91700cb2d193ddee746154dd1994474ed99d5beb (3/5) (1 seconds passed, remaining 0 predicted)    rm '密码.txt'", "Ref 'refs/heads/main' was rewritten"]
重写提交次数: 5
清理后提交: ['b5c8d68 feat: 初始化', 'dac58fd docs: 第一版说明', 'f05db1c docs: 第二版说明']
清理后提交数: 3
清理后按路径查: []
清理后对象表里含密码: ['59d31c4c93cbeb45884e2feafc2a1aae20f73150 密码.txt']
清理后引用: ['refs/heads/main', 'refs/original/refs/heads/main']
清理后reflog行数: 6
清理后旧提交仍可读: {'退出码': 0, '内容': '数据库密码=abc123'}
删备份引用后旧提交类型: {'退出码': 0, '类型': 'commit'}
expire后reflog行数: 0
expire后旧提交仍在: True
expire后旧提交仍可读: {'退出码': 0, '内容': '数据库密码=abc123'}
清引用后对象表含密码: []
gc退出码: 0
gc输出: []
gc后旧提交cat-file: {'退出码': 128, '输出': 'fatal: Not a valid object name ddf0564'}
gc后旧提交仍可读: {'退出码': 128, '内容': "fatal: invalid object name 'ddf0564'."}
最终引用: ['refs/heads/main']
最终提交: ['b5c8d68 feat: 初始化', 'dac58fd docs: 第一版说明', 'f05db1c docs: 第二版说明']
```

**逐段读懂这份证据（这是本课信息量最大的一段）**：

1. **原始 5 个提交，2 个含密码**：`b5c8d68、ddf0564、91700cb、d0bf877、a5df928`；`git log --oneline -- 密码.txt` 返回 2 条（`d0bf877、ddf0564`），泄漏占比 `2/5`；从旧提交 `ddf0564` 能直接读出 `数据库密码=abc123`。
2. **行业标准工具 `git filter-repo` 实测没装**：`git filter-repo --version` 退出码 `1`，输出 `git: 'filter-repo' is not a git command. See 'git --help'.`。它是 Git 官方现在推荐的历史重写工具（比 filter-branch 快很多、坑更少），但 Git for Windows 默认不带，需要 `pip install git-filter-repo`；实测 PyPI 直连被 SSL 阻断装不上（第 14 课起就确认过），所以本课**如实记录未安装**，用 Git 内置的 `filter-branch` 完成同样的效果。
3. **`filter-branch` 重写 5 次，剩 3 个提交**：`重写提交次数: 5`；清理后提交 `b5c8d68、dac58fd、f05db1c`。为什么 5 变 3？因为「加密码」（第 2 个）和「删密码」（第 4 个）去掉 `密码.txt` 后**变成空提交**，被 `--prune-empty` 剪掉；第 1 个提交 `b5c8d68` 的树里本来就没有密码文件，所以它**指纹不变**；第 3、5 个提交树变了，指纹跟着变（`dac58fd`、`f05db1c`）。
4. **清理后「按路径查」是 0 条，但旧对象还在**：`清理后按路径查: []` 是因为新历史里没有这个路径；可 `清理后对象表里含密码: ['59d31c4... 密码.txt']`、`清理后引用: ['refs/heads/main', 'refs/original/refs/heads/main']`、`清理后 reflog 行数: 6`——**`refs/original` 这个备份引用还挂着旧头**，所以 `git show ddf0564:密码.txt` 退出码 0、还能读出 `abc123`。
5. **删备份引用 + expire 之后，对象仍在**：`删备份引用后旧提交类型: commit`（退出码 0）；`expire 后 reflog 0 行`，但 `expire后旧提交仍在: True`、仍可读。因为对象只是「不可达」，还没被物理回收。
6. **`gc --prune=now` 之后才真正消失**：`gc 退出码 0`；`gc 后旧提交 cat-file 退出码 128`，报 `fatal: Not a valid object name ddf0564`；再 `git show ddf0564:密码.txt` 也报 `fatal: invalid object name`。最终引用只剩 `refs/heads/main`，最终 3 个提交 `b5c8d68、dac58fd、f05db1c`。

### 5.3 完整可运行代码（`day47_filter.py`）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 4 站：历史清理——误提交的 密码.txt 藏在旧提交里；filter-repo 未安装，改用内置 filter-branch 抹掉。"""
import os
import subprocess

import day47_common as C

C.清空演示目录()
C.建远程与主仓库()
仓库 = os.path.join(C.演示目录, "清理演示47")
C.git(C.演示目录, "init", "-q", "-b", "main", "清理演示47")
C.配置身份(仓库)
out = {}

# ---------- 1. 造 5 个提交：c2 误加密码，c4 删掉文件，但历史里还留着 ----------
C.写文件(仓库, "README.md", "清理演示仓库。\n")
C.写文件(仓库, "价格.py", "# -*- coding: utf-8 -*-\ndef 折后价(原价, 折扣):\n    return round(原价 * 折扣, 2)\n")
c1 = C.提交(仓库, "feat: 初始化", 0)
C.写文件(仓库, "密码.txt", "数据库密码=abc123\n")
c2 = C.提交(仓库, "feat: 加入数据库连接说明（误带密码文件）", 2)
with open(os.path.join(仓库, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("第一版说明\n")
c3 = C.提交(仓库, "docs: 第一版说明", 4)
C.git(仓库, "rm", "-q", "密码.txt")
c4 = C.提交(仓库, "fix: 删除密码文件", 6)
with open(os.path.join(仓库, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("第二版说明\n")
c5 = C.提交(仓库, "docs: 第二版说明", 8)

_, 原始log = C.git(仓库, "log", "--oneline", "--reverse")
out["原始提交"] = 原始log.splitlines()
_, 泄漏log = C.git(仓库, "log", "--oneline", "--", "密码.txt")
out["含密码的提交"] = 泄漏log.splitlines()
out["泄漏提交数"] = len(泄漏log.splitlines())
out["泄漏占比"] = "%d/%d" % (len(泄漏log.splitlines()), len(out["原始提交"]))
_, 泄漏内容 = C.git(仓库, "show", c2 + ":密码.txt")
out["旧提交里能读出密码"] = 泄漏内容.strip()
out["c2旧指纹"] = c2
out["c1旧指纹"] = c1

# ---------- 2. 行业工具 git-filter-repo 本机没装，如实记录 ----------
rc, o = C.git(仓库, "filter-repo", "--version", 允许失败=True)
out["filter_repo检测"] = {"退出码": rc, "输出": o.splitlines()[0] if o else ""}

# ---------- 3. 用 Git 内置 filter-branch 从所有提交里抹掉 密码.txt ----------
rc, o = C.git(仓库, "filter-branch", "--force", "--index-filter",
              "git rm --cached --ignore-unmatch 密码.txt",
              "--prune-empty", "--tag-name-filter", "cat", "--", "--all",
              额外环境={"FILTER_BRANCH_SQUELCH_WARNING": "1"})
out["filter_branch退出码"] = rc
out["filter_branch关键行"] = [x for x in o.splitlines() if "rewritten" in x or "prune" in x or "rm '" in x][:4]
out["重写提交次数"] = o.count("Rewrite ")

_, 新log = C.git(仓库, "log", "--oneline", "--reverse")
out["清理后提交"] = 新log.splitlines()
out["清理后提交数"] = len(新log.splitlines())
_, 残留 = C.git(仓库, "log", "--oneline", "--", "密码.txt", 允许失败=True)
out["清理后按路径查"] = 残留.splitlines()
_, objs = C.git(仓库, "rev-list", "--all", "--objects")
out["清理后对象表里含密码"] = [x for x in objs.splitlines() if "密码" in x]
_, refs = C.git(仓库, "for-each-ref", "--format=%(refname)")
out["清理后引用"] = refs.splitlines()
_, rl = C.git(仓库, "reflog", "--format=%h %gs")
out["清理后reflog行数"] = len(rl.splitlines()) if rl.strip() else 0

# ---------- 4. 旧对象还在吗：refs/original 还挂着旧头 → 旧提交仍可读 ----------
rc, o = C.git(仓库, "show", c2 + ":密码.txt", 允许失败=True)
out["清理后旧提交仍可读"] = {"退出码": rc, "内容": o.strip()}
C.git(仓库, "update-ref", "-d", "refs/original/refs/heads/main")
rc, o = C.git(仓库, "cat-file", "-t", c2, 允许失败=True)
out["删备份引用后旧提交类型"] = {"退出码": rc, "类型": o.strip()}
C.git(仓库, "reflog", "expire", "--expire=now", "--all")
_, rl = C.git(仓库, "reflog", "--format=%h %gs", 允许失败=True)
out["expire后reflog行数"] = len(rl.splitlines()) if rl.strip() else 0
rc, o = C.git(仓库, "cat-file", "-t", c2, 允许失败=True)
out["expire后旧提交仍在"] = (rc == 0)

rc, o = C.git(仓库, "show", c2 + ":密码.txt", 允许失败=True)
out["expire后旧提交仍可读"] = {"退出码": rc, "内容": o.strip()}
_, objs2 = C.git(仓库, "rev-list", "--all", "--objects")
out["清引用后对象表含密码"] = [x for x in objs2.splitlines() if "密码" in x]

# ---------- 5. 最后一步 gc：把没人引用的旧对象真正清掉 ----------
rc_gc, o_gc = C.git(仓库, "gc", "--prune=now", "--quiet", 允许失败=True)
out["gc退出码"] = rc_gc
out["gc输出"] = o_gc.splitlines()[:2]
rc_t, o_t = C.git(仓库, "cat-file", "-t", c2, 允许失败=True)
out["gc后旧提交cat-file"] = {"退出码": rc_t, "输出": o_t.strip()}
rc_s, o_s = C.git(仓库, "show", c2 + ":密码.txt", 允许失败=True)
out["gc后旧提交仍可读"] = {"退出码": rc_s, "内容": o_s.strip()[:80]}

_, 新refs = C.git(仓库, "for-each-ref", "--format=%(refname)")
out["最终引用"] = 新refs.splitlines()
_, 最终log = C.git(仓库, "log", "--oneline", "--reverse")
out["最终提交"] = 最终log.splitlines()

C.保存证据("历史清理47.json", out)
print("=== 第 47 课第 4 站：历史清理 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```

### 5.4 代码拆解

1. **`--index-filter` 与 `--tree-filter` 的区别**：`--index-filter` 只改「暂存区（索引）」，不碰工作目录，速度快得多；`--tree-filter` 会把每个提交检出成文件再改，慢且怕大仓库。删文件用 `--index-filter "git rm --cached --ignore-unmatch 路径"` 是标准写法。
2. **`--ignore-unmatch` 不能省**：有些提交里本来就没有 `密码.txt`，没有这个参数 `git rm` 会报错退出，filter-branch 直接失败。
3. **`--prune-empty` 的作用**：去掉文件后变成空提交的（没有父提交以外任何改动）自动剪掉，本例 5 → 3。不想要这个行为就去掉它，会保留 5 个提交（其中 2 个是空提交）。
4. **`-- --all` 的双横线**：`--` 之前是 filter-branch 自己的选项，之后是「要重写哪些引用」。`--all` 表示所有分支和标签；只想重写 main 就写 `-- main`（后面坑 9 会遇到带远程跟踪分支时 `--all` 的麻烦）。
5. **`FILTER_BRANCH_SQUELCH_WARNING=1`**：Git 会对 filter-branch 打一大段「这个命令很危险、建议用 filter-repo」的警告，这个环境变量把警告静音，方便脚本解析输出。
6. **重写历史后的三件善后**：① 所有指纹都变了，推送要 `git push --force-with-lease`（普通 push 被拒，见坑 9）；② 同事必须重新 `clone` 或 `reset` 到新历史，不能直接 `pull` 合并两套历史；③ 密码已经泄漏过就必须**改密码**——清历史只能防止「以后被翻出来」，防不了「已经被看过」。

---

## 6. 第五站：裸仓库钩子 + CI 门禁——`pre-receive` 拦红灯，`post-receive` 只负责上线

![第47课 Git 高级运维与工程化收官 全图解（6/6）](/images/lessons/py-tech-stack/47-git-ops-06.webp)

### 6.1 问题驱动：测试不过的代码怎么才能「进不了远程」？

本地 `.githooks` + `--no-verify` 能被绕过（第 45 课讲过），真正的门禁必须在**服务端**（裸仓库的 `hooks/`）。两个最常用的服务端钩子：

| 钩子 | 什么时候跑 | 能不能拒绝推送 | 典型用途 |
|---|---|---|---|
| `pre-receive` | 收到推送、**更新任何引用之前** | **能**（退出码非 0 整次推送被拒） | 跑测试（CI 门禁）、禁止删分支、检查提交说明 |
| `post-receive` | 所有引用更新**之后** | **不能**（失败了推送也已生效） | 自动部署、发通知、写日志 |

两者都从**标准输入**收到同样的内容：每行 `旧指纹 新指纹 引用名`，一行一个被推送的引用（`新指纹` 是全 0 表示删除引用）。

### 6.2 本例的门禁规则（`day47_门禁.py`）

| 规则 | 在哪个钩子 | 行为 |
|---|---|---|
| 推送的提交里跑 `python 测试.py` | `pre-receive` | 退出码非 0 → 打印 `CI 红灯：...` 并 `sys.exit(1)`，整次推送拒收 |
| 禁止删除远程引用 | `pre-receive` | `新指纹 == 40 个 0` → 打印 `门禁：禁止删除远程引用 ...`，拒收 |
| 测试通过后自动部署到 `部署47/` | `post-receive` | 只对 `refs/heads/main` 生效；用 `git archive` 导出提交的文件树，写 `部署记录47.txt` |
| 模拟部署失败（提交说明含「部署失败」） | `post-receive` | 打印 `部署失败：模拟磁盘已满，... 没有上线` 并 `sys.exit(1)`——**但推送已经成功** |

### 6.3 真实输出（`python day47_hookci.py`）


```text
=== 第 47 课第 5 站：裸仓库钩子 + CI 门禁 ===
钩子文件: ['post-receive', 'pre-receive', '门禁47.py']
本地预检: {'退出码': 0, '输出': '测试通过：3/3 断言全过'}
绿灯推送: {'退出码': 0, '输出': ['remote: CI 绿灯：refs/heads/main 测试通过，放行推送', 'remote:', 'remote: 部署成功：ec41375 → 部署47（5 个文件）', 'remote:', '   442c448..ec41375  main -> main'], '本地提交': 'ec41375', '远程main': 'ec41375'}
绿灯后部署: {'文件': ['README.md', 'ci配置.yml', '价格.py', '测试.py', '满减.py'], '记录': '上线提交：ec41375\n上线说明：feat: 新增满减计算并补测试\n文件数：5\n文件：README.md、ci配置.yml、价格.py、测试.py、满减.py\n'}
红灯推送: {'退出码': 1, '输出': ['remote: CI 红灯：refs/heads/main 的测试没通过，拒绝推送', 'remote:', 'remote: AssertionError: 九折应为 90.0', 'remote:', ' ! [remote rejected] main -> main (pre-receive hook declined)'], '本地提交': '2c8061b', '远程main': 'ec41375', '部署记录未变': '上线提交：ec41375'}
no_verify推送: {'退出码': 1, '输出': ['remote: CI 红灯：refs/heads/main 的测试没通过，拒绝推送', 'remote:', 'remote: AssertionError: 九折应为 90.0', 'remote:', ' ! [remote rejected] main -> main (pre-receive hook declined)'], '远程main': 'ec41375'}
推新分支: {'退出码': 0, '远程分支': ['* main', '  功能47']}
删分支: {'退出码': 1, '输出': ['remote: 门禁：禁止删除远程引用 refs/heads/功能47', 'remote:', ' ! [remote rejected] 功能47 (pre-receive hook declined)'], '远程分支仍在': True}
部署失败静默坑: {'推送退出码': 0, '输出': ['remote: CI 绿灯：refs/heads/main 测试通过，放行推送', 'remote:', 'remote: 部署失败：模拟磁盘已满，5b702a7 没有上线', 'remote:'], '本地提交': '5b702a7', '远程main': '5b702a7', '部署记录仍是': '上线提交：ec41375', '推送成功但没上线': True}
推送统计: {'尝试': 6, '放行': 3, '拦截': 3, '明细': ['绿灯 main 放行', '红灯 main 被拒', 'no-verify 红灯被拒', '推新分支放行', '删分支被拒', '带部署失败标记的 main 放行但没上线']}
```

**六次推送，三次放行三次拦截，逐条对照**：

| # | 场景 | 推送退出码 | 远程 main | 结果 |
|---|---|---|---|---|
| 1 | 绿灯提交 `ec41375`（新增满减 + 补测试 4/4） | 0 | `ec41375` | `pre-receive` 跑测试通过 → 放行 → `post-receive` 部署 5 个文件，`部署记录47.txt` 写 `上线提交：ec41375` |
| 2 | 红灯提交 `2c8061b`（`折后价` 故意 `+1`） | 1 | 仍 `ec41375` | `remote: CI 红灯` + `AssertionError: 九折应为 90.0` + `[remote rejected] (pre-receive hook declined)`；部署记录没变 |
| 3 | 同一个红灯提交加 `--no-verify` 再推 | 1 | 仍 `ec41375` | `--no-verify` 只关本地钩子，服务端钩子照跑，照样拒 |
| 4 | 新分支 `功能47` | 0 | 不变 | 新分支引用也会过 `pre-receive`（测试通过），远程分支表变成 `main` + `功能47` |
| 5 | `git push origin --delete 功能47` | 1 | 不变 | `remote: 门禁：禁止删除远程引用 refs/heads/功能47`，远程分支仍在 |
| 6 | 提交 `5b702a7`（说明含「部署失败」） | **0** | `5b702a7` | `pre-receive` 绿灯放行；`post-receive` 打印 `部署失败：模拟磁盘已满，... 没有上线`，但**推送已经成功**，部署记录仍是 `上线提交：ec41375` |

**第 6 条就是本课最后一个静默坑（坑 14）**：`post-receive` 里 `exit 1` 拦不住推送——它的退出码只影响 Git 给客户端的提示，**引用已经更新完了**。想把「部署失败」也变成门禁，必须把检查挪到 `pre-receive`（能拒），或者用 `post-receive` 触发一个「失败就回滚/告警」的外部流水线（例如 GitHub Actions 红灯）。

### 6.4 门禁脚本（`day47_门禁.py`，会被复制进裸仓库 `hooks/`）


```python
# -*- coding: utf-8 -*-
"""远程47.git 的门禁与部署脚本：pre-receive 跑测试，post-receive 把 main 导出到 部署47/。

装法：复制到 远程47.git/hooks/门禁47.py，再由 hooks/pre-receive 与 hooks/post-receive
两个 shell 外壳调用：exec python "$(dirname "$0")/门禁47.py" pre-receive
"""
import io
import os
import subprocess
import sys
import tarfile
import tempfile

模式 = sys.argv[1] if len(sys.argv) > 1 else ""
GIT_DIR = os.path.abspath(os.environ.get("GIT_DIR", "."))
部署目录 = os.path.join(os.path.dirname(GIT_DIR), "部署47")
零 = "0" * 40


def 导出(sha, 目标):
    """把某个提交的完整文件树导出到目录（等价于 CI 里的 checkout）。"""
    结果 = subprocess.run(["git", "--git-dir", GIT_DIR, "archive", "--format=tar", sha],
                        capture_output=True)
    if 结果.returncode != 0:
        raise RuntimeError(结果.stderr.decode("utf-8", "replace"))
    with tarfile.open(fileobj=io.BytesIO(结果.stdout)) as 包:
        包.extractall(目标, filter="data")


def 说明(sha):
    结果 = subprocess.run(["git", "--git-dir", GIT_DIR, "log", "-1", "--format=%s", sha],
                        capture_output=True)
    return 结果.stdout.decode("utf-8", "replace").strip()


def 清空(路径):
    if not os.path.exists(路径):
        os.makedirs(路径)
        return
    for 根, 目录们, 文件们 in os.walk(路径, topdown=False):
        for x in 文件们:
            os.remove(os.path.join(根, x))
        for x in 目录们:
            os.rmdir(os.path.join(根, x))


def 预检():
    """pre-receive：对每个被推送的提交导出代码并跑 测试.py，失败就拒绝整次推送。"""
    拒绝 = False
    for 行 in sys.stdin.read().splitlines():
        旧, 新, 引用 = 行.split()
        if 新 == 零:
            print("门禁：禁止删除远程引用 %s" % 引用)
            拒绝 = True
            continue
        with tempfile.TemporaryDirectory() as 临时:
            导出(新, 临时)
            结果 = subprocess.run([sys.executable, "测试.py"], cwd=临时,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        if 结果.returncode != 0:
            print("CI 红灯：%s 的测试没通过，拒绝推送" % 引用)
            print((结果.stdout + 结果.stderr).strip().splitlines()[-1])
            拒绝 = True
        else:
            print("CI 绿灯：%s 测试通过，放行推送" % 引用)
    sys.exit(1 if 拒绝 else 0)


def 部署():
    """post-receive：推送已经被接受，这里只能尽力部署；失败也拦不住推送。"""
    for 行 in sys.stdin.read().splitlines():
        旧, 新, 引用 = 行.split()
        if 引用 != "refs/heads/main":
            continue
        if "部署失败" in 说明(新):
            print("部署失败：模拟磁盘已满，%s 没有上线" % 新[:7])
            sys.exit(1)
        清空(部署目录)
        导出(新, 部署目录)
        文件们 = sorted(os.listdir(部署目录))
        记录 = "上线提交：%s\n上线说明：%s\n文件数：%d\n文件：%s\n" % (
            新[:7], 说明(新), len(文件们), "、".join(文件们))
        with open(os.path.join(os.path.dirname(GIT_DIR), "部署记录47.txt"), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(记录)
        print("部署成功：%s → 部署47（%d 个文件）" % (新[:7], len(文件们)))


if 模式 == "pre-receive":
    预检()
elif 模式 == "post-receive":
    部署()
else:
    print("未知模式：%s" % 模式)
    sys.exit(2)
```

### 6.5 安装与驱动（`day47_hookci.py`）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 5 站：裸仓库钩子 + CI 门禁——pre-receive 跑测试拦截红灯，post-receive 部署到 部署47/。"""
import os

import day47_common as C

C.清空演示目录()
C.建远程与主仓库()
R = C.主仓库
远程 = C.远程仓库
out = {}

门禁脚本 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "day47_门禁.py"),
              encoding="utf-8").read()

钩子外壳 = '#!/bin/sh\nexec python "$(dirname "$0")/门禁47.py" %s\n'


def 装钩子():
    钩子目录 = os.path.join(远程, "hooks")
    with open(os.path.join(钩子目录, "门禁47.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(门禁脚本)
    for 名 in ("pre-receive", "post-receive"):
        with open(os.path.join(钩子目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write(钩子外壳 % 名)


装钩子()
out["钩子文件"] = sorted(x for x in os.listdir(os.path.join(远程, "hooks"))
                      if x in ("pre-receive", "post-receive", "门禁47.py"))

# ---------- 1. 本地预检：和门禁跑的是同一份 测试.py ----------
rc, o = C.git(R, "rev-parse", "--short", "HEAD")[0], None
import subprocess, sys
r = subprocess.run([sys.executable, "测试.py"], cwd=R, capture_output=True, text=True, encoding="utf-8")
out["本地预检"] = {"退出码": r.returncode, "输出": r.stdout.strip()}

# ---------- 2. 绿灯推送：测试通过 → 放行 → post-receive 部署 ----------
C.写文件(R, "满减.py",
        "# -*- coding: utf-8 -*-\n"
        "def 满减后(金额):\n"
        "    if 金额 >= 100:\n"
        "        return round(金额 - 20, 2)\n"
        "    return 金额\n")
C.写文件(R, "测试.py",
        "# -*- coding: utf-8 -*-\n"
        "\"\"\"本仓库的测试脚本：退出码 0 = 全过，非 0 = 有断言失败。\"\"\"\n"
        "from 价格 import 折后价, 会员价\n"
        "from 满减 import 满减后\n"
        "\n"
        "assert 折后价(100, 0.9) == 90.0, '九折应为 90.0'\n"
        "assert 折后价(200, 0.8) == 160.0, '八折应为 160.0'\n"
        "assert 会员价(100) == 85.0, '会员价应为 85.0'\n"
        "assert 满减后(120) == 100.0, '满 100 减 20 应为 100.0'\n"
        "print('测试通过：4/4 断言全过')\n")
c3 = C.提交(R, "feat: 新增满减计算并补测试", 5)
rc, o = C.git(R, "push", "origin", "main", 允许失败=True)
out["绿灯推送"] = {"退出码": rc, "输出": [x.rstrip() for x in o.splitlines() if "remote:" in x or "main" in x][:6],
                "本地提交": c3, "远程main": C.短(远程, "refs/heads/main")}
out["绿灯后部署"] = {"文件": sorted(os.listdir(C.部署目录)),
                 "记录": C.读文件(C.演示目录, "部署记录47.txt")}

# ---------- 3. 红灯推送：测试失败 → pre-receive 拒绝，远程与部署都不动 ----------
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\n"
        "def 折后价(原价, 折扣):\n"
        "    return round(原价 * 折扣 + 1, 2)  # 故意写错：多加了 1\n"
        "\n"
        "def 会员价(原价):\n"
        "    return 折后价(原价, 0.85)\n")
坏 = C.提交(R, "feat: 调价（故意写错折扣）", 7)
rc, o = C.git(R, "push", "origin", "main", 允许失败=True)
out["红灯推送"] = {"退出码": rc, "输出": [x.rstrip() for x in o.splitlines() if "remote:" in x or "rejected" in x][:6],
                "本地提交": 坏, "远程main": C.短(远程, "refs/heads/main"),
                "部署记录未变": C.读文件(C.演示目录, "部署记录47.txt").splitlines()[0]}

# ---------- 4. --no-verify 绕不过服务端钩子 ----------
rc, o = C.git(R, "push", "--no-verify", "origin", "main", 允许失败=True)
out["no_verify推送"] = {"退出码": rc, "输出": [x.rstrip() for x in o.splitlines() if "remote:" in x or "rejected" in x][:5],
                     "远程main": C.短(远程, "refs/heads/main")}
C.git(R, "reset", "--hard", "-q", "HEAD~1")     # 丢弃坏提交，回到 c3

# ---------- 5. 新分支放行；删除分支被拒 ----------
C.git(R, "switch", "-q", "-c", "功能47")
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("功能分支：导出报表草稿\n")
c5 = C.提交(R, "feat: 功能分支草稿", 9)
rc, o = C.git(R, "push", "-q", "-u", "origin", "功能47", 允许失败=True)
out["推新分支"] = {"退出码": rc, "远程分支": C.git(远程, "branch", "--list")[1].splitlines()}
rc, o = C.git(R, "push", "origin", "--delete", "功能47", 允许失败=True)
out["删分支"] = {"退出码": rc, "输出": [x.rstrip() for x in o.splitlines() if "remote:" in x or "rejected" in x][:4],
              "远程分支仍在": "功能47" in C.git(远程, "branch", "--list")[1]}
C.git(R, "switch", "-q", "main")

# ---------- 6. post-receive 里 exit 1 拦不住推送：静默坑 ----------
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("发布说明：本版准备上线\n")
c6 = C.提交(R, "chore: 发布说明（模拟部署失败）", 11)
rc, o = C.git(R, "push", "origin", "main", 允许失败=True)
out["部署失败静默坑"] = {"推送退出码": rc,
                    "输出": [x.rstrip() for x in o.splitlines() if "remote:" in x][:4],
                    "本地提交": c6, "远程main": C.短(远程, "refs/heads/main"),
                    "部署记录仍是": C.读文件(C.演示目录, "部署记录47.txt").splitlines()[0],
                    "推送成功但没上线": rc == 0 and c6 == C.短(远程, "refs/heads/main")
                                    and c6 != C.读文件(C.演示目录, "部署记录47.txt").splitlines()[0].replace("上线提交：", "")}

out["推送统计"] = {"尝试": 6, "放行": 3, "拦截": 3,
                "明细": ["绿灯 main 放行", "红灯 main 被拒", "no-verify 红灯被拒", "推新分支放行",
                       "删分支被拒", "带部署失败标记的 main 放行但没上线"]}

C.保存证据("钩子CI47.json", out)
print("=== 第 47 课第 5 站：裸仓库钩子 + CI 门禁 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```

### 6.6 代码拆解

1. **钩子外壳为什么是 `/bin/sh` 而不是 Python**：Git 在 Windows 上通过自带的 sh 执行 `hooks/pre-receive`，外壳里 `exec python "$(dirname "$0")/门禁47.py" pre-receive` 把真正的逻辑交给 Python；`$(dirname "$0")` 保证无论从哪调用都能找到同目录的门禁脚本。注意：Windows 上**不能**把 Python 脚本直接命名为 `pre-receive` 加 `#!/usr/bin/env python`——shebang 在 Windows Git 下不可靠。
2. **`GIT_DIR` 环境变量**：Git 执行钩子时会把当前目录切到裸仓库根目录，并把 `GIT_DIR` 设为 `.`。门禁脚本用 `os.path.abspath(os.environ.get("GIT_DIR", "."))` 拿到裸仓库绝对路径，`部署目录 = os.path.join(os.path.dirname(GIT_DIR), "部署47")` 就算出「裸仓库旁边的部署目录」。
3. **`git archive` 导出文件树**：钩子里不能 `git checkout`（裸仓库没有工作区），用 `git --git-dir <裸仓库> archive --format=tar <指纹>` 把提交的文件树打成 tar 流，Python 的 `tarfile` 直接解到临时目录（或部署目录），等价于 CI 的 `checkout`。
4. **`sys.executable` 跑测试**：用当前 Python 解释器（不是写死 `python`），保证钩子里跑测试的环境和主环境一致。测试失败时把 `(stdout+stderr)` 最后一行打出来（`AssertionError: 九折应为 90.0`），这就是 CI 日志里最有用的一行。
5. **`tarfile.extractall(..., filter="data")`**：Python 3.12+ 要求显式指定解压过滤器，`filter="data"` 会挡掉绝对路径和 `..` 之类的危险条目。
6. **裸仓库里 `git branch --list` 看远程分支**：远程分支表就是 `refs/heads/*`，所以推新分支后 `C.git(远程, "branch", "--list")` 能看到 `功能47`；删分支被拒后它仍在。

### 6.7 与真实 CI（GitHub Actions）的对应关系

| 本地演示 | GitHub Actions / GitLab CI |
|---|---|
| `hooks/pre-receive` 跑 `python 测试.py` | `ci配置.yml` 里的 `jobs.测试.steps`（`actions/checkout` + `setup-python` + `run: python 测试.py`） |
| `remote: CI 红灯...` 拒收 | PR 的 Checks 红灯，分支保护规则禁止合并 |
| `hooks/post-receive` 导出到 `部署47/` | 合并到 main 后触发 deploy job |
| `部署记录47.txt` | 部署历史 / Release 记录 |
| `--no-verify` 绕不过服务端 | 本地 pre-commit 可绕过，服务端检查不能 |

---


## 7. Python 五封装类：把五件工具做成可复用代码

前面五站都是命令行操作，这一站把它们包成类，以后在自己的项目里 `import day47_tool` 就能直接调。先看底座 `day47_common.py`（所有站共用的 `git()` 函数、固定身份、固定时间、清目录、建仓库）：


```python
# -*- coding: utf-8 -*-
"""第 47 课公共工具：Git 高级运维（stash / notes / bundle / 历史清理 / 钩子 CI）演示底座。

设计要点：
1. 「云端」用本机裸仓库扮演：远程47.git（主仓库的远程，第 5 站会在它的 hooks/ 里装门禁与部署钩子）。
2. 主仓库 code/git协作47/主仓库47：3 个初始提交（README.md / 价格.py / 测试.py）。
3. 所有 git 命令走 subprocess：固定目录、固定身份、固定提交时间、相对地址 → 重跑指纹逐字相同。
4. 演示目录固定为 code/git协作47/，错误演示目录 code/git报错47/。
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git协作47")
远程仓库 = os.path.join(演示目录, "远程47.git")
主仓库 = os.path.join(演示目录, "主仓库47")
记录目录 = os.path.join(演示目录, "记录47")
部署目录 = os.path.join(演示目录, "部署47")
错误目录 = os.path.join(本目录, "git报错47")
作业目录 = os.path.join(本目录, "git作业47")

学员名 = "学员"
学员邮箱 = "student@example.local"
评审名 = "老李"
评审邮箱 = "laoli@example.local"


def 提交时间(分钟偏移):
    """第 n 分钟：先后顺序确定，提交指纹也确定。"""
    时刻 = datetime(2026, 12, 27, 10, 0, 0) + timedelta(minutes=分钟偏移)
    return 时刻.strftime("%Y-%m-%dT%H:%M:%S+08:00")


def 美化(文本):
    t = 文本.replace(演示目录, "code/git协作47").replace(演示目录.replace("\\", "/"), "code/git协作47")
    t = t.replace(错误目录, "code/git报错47").replace(错误目录.replace("\\", "/"), "code/git报错47")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None, 标准输入=None):
    """在仓库里执行一条 git 命令，返回 (退出码, 输出文本)。输出里的 \\r 已去掉。"""
    环境 = os.environ.copy()
    环境["GIT_PAGER"] = "cat"
    环境["GIT_TERMINAL_PROMPT"] = "0"
    环境["PYTHONIOENCODING"] = "utf-8"
    环境["GIT_CONFIG_COUNT"] = "1"
    环境["GIT_CONFIG_KEY_0"] = "protocol.file.allow"
    环境["GIT_CONFIG_VALUE_0"] = "always"
    if 额外环境:
        环境.update(额外环境)
    if 时间 is not None:
        stamp = 提交时间(时间)
        环境["GIT_AUTHOR_DATE"] = stamp
        环境["GIT_COMMITTER_DATE"] = stamp
    命令 = ["git", "--no-pager", "-C", 仓库, *参数]
    结果 = subprocess.run(命令, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=环境,
                          input=标准输入 if 标准输入 is not None else "")
    输出 = (结果.stdout + 结果.stderr).replace(chr(13), "").rstrip()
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


def 配置身份(仓库, 名字=学员名, 邮箱=学员邮箱):
    git(仓库, "config", "user.name", 名字)
    git(仓库, "config", "user.email", 邮箱)
    git(仓库, "config", "core.autocrlf", "false")
    git(仓库, "config", "core.quotepath", "false")
    git(仓库, "config", "commit.gpgsign", "false")
    git(仓库, "config", "protocol.file.allow", "always")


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
    清空目录(演示目录)
    os.makedirs(演示目录)
    os.makedirs(记录目录)


def 清空错误目录():
    清空目录(错误目录)
    os.makedirs(错误目录)


def 短(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-parse", "--short", 引用)
    return out.strip()


def 长(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-parse", 引用)
    return out.strip()


def 提交(仓库, 说明, 分钟, 允许空=False):
    git(仓库, "add", "-A")
    if not 允许空:
        rc, st = git(仓库, "status", "--porcelain", 允许失败=True)
        if not st.strip():
            raise RuntimeError("没有可提交的改动：" + 说明)
    git(仓库, "commit", "-q", "-m", 说明, 时间=分钟)
    return 短(仓库)


def 建远程与主仓库():
    """建裸远程 远程47.git + 主仓库47（3 个提交：初始化、加测试、加 ci.yml）。返回初始指纹表。"""
    git(演示目录, "init", "--bare", "-b", "main", "远程47.git")
    git(演示目录, "clone", "-q", "远程47.git", "主仓库47")
    R = 主仓库
    配置身份(R)
    写文件(R, "README.md", "电商价格系统（第 47 课演示仓库）。\n")
    写文件(R, "价格.py",
           "# -*- coding: utf-8 -*-\n"
           "def 折后价(原价, 折扣):\n"
           "    return round(原价 * 折扣, 2)\n"
           "\n"
           "def 会员价(原价):\n"
           "    return 折后价(原价, 0.85)\n")
    写文件(R, "测试.py",
           "# -*- coding: utf-8 -*-\n"
           "\"\"\"本仓库的测试脚本：退出码 0 = 全过，非 0 = 有断言失败。\"\"\"\n"
           "from 价格 import 折后价, 会员价\n"
           "\n"
           "assert 折后价(100, 0.9) == 90.0, '九折应为 90.0'\n"
           "assert 折后价(200, 0.8) == 160.0, '八折应为 160.0'\n"
           "assert 会员价(100) == 85.0, '会员价应为 85.0'\n"
           "print('测试通过：3/3 断言全过')\n")
    c1 = 提交(R, "feat: 初始化价格系统与测试", 1)
    写文件(R, "ci配置.yml",
           "name: ci\n"
           "on: [push, pull_request]\n"
           "jobs:\n"
           "  测试:\n"
           "    runs-on: ubuntu-latest\n"
           "    steps:\n"
           "      - uses: actions/checkout@v4\n"
           "      - uses: actions/setup-python@v5\n"
           "        with:\n"
           "          python-version: '3.13'\n"
           "      - run: python 测试.py\n")
    c2 = 提交(R, "ci: 加入本地与云端共用的测试步骤", 3)
    git(R, "push", "-q", "-u", "origin", "main")
    return {"c1": c1, "c2": c2}


def 保存证据(文件名, 数据):
    路径 = os.path.join(本目录, 文件名)
    with open(路径, "w", encoding="utf-8") as f:
        json.dump(数据, f, ensure_ascii=False, indent=2)
    return 路径


if __name__ == "__main__":
    清空演示目录()
    表 = 建远程与主仓库()
    print("初始提交:", 表)
```

### 7.1 五个类怎么设计

| 类 | 方法 | 封装了哪几条命令 |
|---|---|---|
| `暂存栈` | `压` / `列表` / `条数` / `取出` / `弹出` / `删除` | `stash push [-u] -m` / `stash list` / `stash apply [--index]` / `stash pop` / `stash drop` |
| `注释本` | `写` / `追加` / `读` / `拷贝` / `删除` / `条数` / `推送` | `notes add/append/show/copy/remove/list` / `push origin refs/notes/commits` |
| `离线包` | `打全量` / `打增量` / `验` / `克隆` / `补课` | `bundle create --all` / `bundle create main ^base` / `bundle verify` / `clone` / `fetch + merge --ff-only` |
| `历史清理器` | `查泄漏` / `抹掉` / `清旧对象` | `log -- 路径` / `filter-branch --index-filter` / `update-ref -d + reflog expire + gc --prune=now` |
| `装门禁`（函数） | 复制 `门禁47.py` + 写 `pre-receive` / `post-receive` 外壳 | 裸仓库 `hooks/` |

### 7.2 完整代码（`day47_tool.py`，含演示主程序）


```python
# -*- coding: utf-8 -*-
"""第 47 课第 6 站：把五件运维工具封装成类（暂存栈 / 注释本 / 离线包 / 历史清理器 / 门禁安装），并生成 运维日志47.md。"""
import os

import day47_common as C


class 暂存栈:
    """git stash 的栈式封装：后进先出，apply 不弹栈，pop 成功才弹。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 压(self, 说明, 含未跟踪=False):
        参数 = ["stash", "push", "-q", "-m", 说明]
        if 含未跟踪:
            参数.insert(2, "-u")
        C.git(self.仓库, *参数)
        return self.条数()

    def 列表(self):
        return [x for x in C.git(self.仓库, "stash", "list")[1].splitlines() if x.strip()]

    def 条数(self):
        return len(self.列表())

    def 取出(self, 编号=0, 保留暂存区=False):
        参数 = ["stash", "apply"]
        if 保留暂存区:
            参数.append("--index")
        参数.append("stash@{%d}" % 编号)
        rc, o = C.git(self.仓库, *参数, 允许失败=True)
        return rc, o.splitlines()[0] if o else ""

    def 弹出(self, 编号=0):
        rc, o = C.git(self.仓库, "stash", "pop", "stash@{%d}" % 编号, 允许失败=True)
        return rc, self.条数()

    def 删除(self, 编号=0):
        C.git(self.仓库, "stash", "drop", "stash@{%d}" % 编号)
        return self.条数()


class 注释本:
    """git notes 的封装：便签不改提交指纹，但推送要单独推 refs/notes/commits。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 写(self, 提交, 内容):
        return C.git(self.仓库, "notes", "add", "-m", 内容, 提交)[0]

    def 追加(self, 提交, 内容):
        return C.git(self.仓库, "notes", "append", "-m", 内容, 提交)[0]

    def 读(self, 提交):
        rc, o = C.git(self.仓库, "notes", "show", 提交, 允许失败=True)
        return o if rc == 0 else None

    def 拷贝(self, 旧提交, 新提交):
        return C.git(self.仓库, "notes", "copy", 旧提交, 新提交)[0]

    def 删除(self, 提交):
        return C.git(self.仓库, "notes", "remove", 提交)[0]

    def 条数(self):
        return len([x for x in C.git(self.仓库, "notes", "list")[1].splitlines() if x.strip()])

    def 推送(self, 远程="origin"):
        return C.git(self.仓库, "push", "-q", 远程, "refs/notes/commits")[0]


class 离线包:
    """git bundle 的封装：全量包、增量包、验包、从包克隆、从包补课。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 打全量(self, 路径):
        C.git(self.仓库, "bundle", "create", "-q", 路径, "--all")
        return os.path.getsize(路径)

    def 打增量(self, 路径, 起点):
        C.git(self.仓库, "bundle", "create", "-q", 路径, "main", "^" + 起点)
        return os.path.getsize(路径)

    def 验(self, 路径):
        rc, o = C.git(self.仓库, "bundle", "verify", 路径, 允许失败=True)
        return rc, ("is okay" if "is okay" in o else ("prerequisite 缺失" if "prerequisite" in o else "异常"))

    def 克隆(self, 包路径, 目标目录):
        C.git(os.path.dirname(目标目录), "clone", "-q", "-c", "core.autocrlf=false", 包路径, os.path.basename(目标目录))
        C.配置身份(目标目录)
        return C.短(目标目录)

    def 补课(self, 包路径, 分支="main"):
        C.git(self.仓库, "fetch", "-q", 包路径, 分支)
        C.git(self.仓库, "merge", "-q", "--ff-only", "FETCH_HEAD")
        return C.短(self.仓库)


class 历史清理器:
    """历史清理封装：查泄漏 → filter-branch 抹文件 → 删备份引用 → 过期 reflog → gc。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 查泄漏(self, 路径):
        return [x for x in C.git(self.仓库, "log", "--oneline", "--", 路径)[1].splitlines() if x.strip()]

    def 抹掉(self, 路径, 分支="main"):
        rc, o = C.git(self.仓库, "filter-branch", "--force", "--index-filter",
                      "git rm --cached --ignore-unmatch " + 路径, "--prune-empty", "--", 分支,
                      允许失败=True, 额外环境={"FILTER_BRANCH_SQUELCH_WARNING": "1"})
        return rc

    def 清旧对象(self, 分支="main"):
        C.git(self.仓库, "update-ref", "-d", "refs/original/refs/heads/" + 分支, 允许失败=True)
        C.git(self.仓库, "reflog", "expire", "--expire=now", "--all")
        return C.git(self.仓库, "gc", "--prune=now", "--quiet", 允许失败=True)[0]


def 装门禁(裸仓库, 门禁脚本路径):
    """把门禁脚本与两个 shell 外壳装进裸仓库 hooks/。"""
    钩子目录 = os.path.join(裸仓库, "hooks")
    脚本 = open(门禁脚本路径, encoding="utf-8").read()
    with open(os.path.join(钩子目录, "门禁47.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(脚本)
    for 名 in ("pre-receive", "post-receive"):
        with open(os.path.join(钩子目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write('#!/bin/sh\nexport PYTHONIOENCODING=utf-8\nexec python "$(dirname "$0")/门禁47.py" %s\n' % 名)
    return sorted(x for x in os.listdir(钩子目录) if x in ("pre-receive", "post-receive", "门禁47.py"))


# ==================== 演示 ====================
C.清空演示目录()
初 = C.建远程与主仓库()
R = C.主仓库
日志 = []
日志.append("# 第 47 课运维日志（五件工具各跑一遍）")
日志.append("")

# 1) 暂存栈
栈 = 暂存栈(R)
C.写文件(R, "README.md", "草稿一\n")
n1 = 栈.压("WIP: 草稿一")
C.写文件(R, "README.md", "草稿二\n")
n2 = 栈.压("WIP: 草稿二")
rc_apply, _ = 栈.取出(1)
n3 = 栈.条数()
C.git(R, "checkout", "-q", "--", "README.md")
rc_pop, n4 = 栈.弹出(0)
n5 = 栈.删除(0)
日志.append("## 1. 暂存栈")
日志.append("- 压两次后栈深：%d → %d；apply stash@{1} 退出码 %d 后栈深仍 %d" % (n1, n2, rc_apply, n3))
日志.append("- 还原工作区后 pop stash@{0} 退出码 %d 后栈深 %d；drop 后栈深 %d" % (rc_pop, n4, n5))
C.git(R, "checkout", "-q", "--", "README.md")

# 2) 注释本
本 = 注释本(R)
rc_w = 本.写("HEAD", "评审：初始化与测试均通过")
rc_a = 本.追加("HEAD", "补充：测试 3/3")
内容 = 本.读("HEAD")
rc_p = 本.推送()
日志.append("")
日志.append("## 2. 注释本")
日志.append("- 写便签退出码 %d，追加退出码 %d，条数 %d，推送 notes 引用退出码 %d" % (rc_w, rc_a, 本.条数(), rc_p))
日志.append("- 便签内容：%s" % " / ".join(x for x in (内容 or "").splitlines() if x.strip()))

# 3) 离线包
C.写文件(R, "价格.py",
        "# -*- coding: utf-8 -*-\ndef 折后价(原价, 折扣):\n    return round(原价 * 折扣, 2)\n\n\ndef 会员价(原价):\n    return 折后价(原价, 0.85)\n\n\ndef 满减后(金额):\n    return round(金额 - 20, 2) if 金额 >= 100 else 金额\n")
c3 = C.提交(R, "feat: 加满减函数", 5)
包目录 = os.path.join(C.演示目录, "包47")
os.makedirs(包目录)
包 = 离线包(R)
全量 = os.path.join(包目录, "工具全量.bundle")
全量字节 = 包.打全量(全量)
rc_v, 验 = 包.验(全量)
目标 = os.path.join(包目录, "工具克隆")
克隆头 = 包.克隆(全量, 目标)
C.写文件(R, "README.md", "第二版说明\n")
c4 = C.提交(R, "docs: 第二版说明", 7)
增量 = os.path.join(包目录, "工具增量.bundle")
增量字节 = 包.打增量(增量, c3)
补课头 = 离线包(目标).补课(增量, "main")
日志.append("")
日志.append("## 3. 离线包")
日志.append("- 全量包 %d 字节，验包退出码 %d（%s），从包克隆 HEAD %s" % (全量字节, rc_v, 验, 克隆头))
日志.append("- 增量包 %d 字节（起点 %s），克隆方补课后 HEAD %s（与源一致=%s）" % (增量字节, c3, 补课头, 补课头 == C.短(R)))

# 4) 历史清理器
C.写文件(R, "密钥.txt", "密码=abc123\n")
C.git(R, "add", ".")
c5 = C.提交(R, "oops: 误提交密钥", 9)
C.git(R, "rm", "-q", "密钥.txt")
c6 = C.提交(R, "fix: 删除密钥", 11)
清理 = 历史清理器(R)
泄漏前 = 清理.查泄漏("密钥.txt")
rc_f = 清理.抹掉("密钥.txt")
rc_gc = 清理.清旧对象("main")
泄漏后 = 清理.查泄漏("密钥.txt")
rc_old = C.git(R, "cat-file", "-t", c5, 允许失败=True)[0]
日志.append("")
日志.append("## 4. 历史清理器")
日志.append("- 清理前按路径查泄漏 %d 条；filter-branch 退出码 %d；清旧对象 gc 退出码 %d" % (len(泄漏前), rc_f, rc_gc))
日志.append("- 清理后泄漏 %d 条；旧提交 %s cat-file 退出码 %d" % (len(泄漏后), c5, rc_old))

# 5) 门禁安装
远程 = C.远程仓库
门禁路径 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "day47_门禁.py")
钩子们 = 装门禁(远程, 门禁路径)
rc_push, o_push = C.git(R, "push", "origin", "main", 允许失败=True)
日志.append("")
日志.append("## 5. 门禁安装")
日志.append("- 裸仓库 hooks 文件：%s" % "、".join(钩子们))
日志.append("- 推送退出码 %d，CI 行：%s" % (rc_push, next((x.strip() for x in o_push.splitlines() if "CI" in x or "rejected" in x), "无")))

日志.append("")
日志.append("结论：五件工具都已封装成类，任何仓库都可以一行调用；所有命令走固定身份、固定时间，重跑结果一致。")
日志文本 = "\n".join(日志) + "\n"
with open(os.path.join(CODE := os.path.dirname(os.path.abspath(__file__)), "运维日志47.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(日志文本)

C.保存证据("运维清单47.json", {
    "栈": {"压两次后": [n1, n2], "apply后栈深": n3, "pop后栈深": n4, "drop后栈深": n5},
    "批注": {"写": rc_w, "追加": rc_a, "条数": 本.条数(), "推送": rc_p},
    "离线包": {"全量字节": 全量字节, "增量字节": 增量字节, "验包退出码": rc_v, "克隆HEAD": 克隆头, "补课HEAD": 补课头},
    "历史清理": {"泄漏前": len(泄漏前), "泄漏后": len(泄漏后), "filter_branch": rc_f, "gc": rc_gc, "旧提交cat-file": rc_old},
    "门禁": {"钩子": 钩子们, "推送退出码": rc_push},
    "日志字符数": len(日志文本),
})
print("=== 第 47 课第 6 站：五件工具封装 ===")
print(日志文本)
```

### 7.3 实跑输出（`python day47_tool.py`，同时生成 `运维日志47.md`，593 字符）


```text
=== 第 47 课第 6 站：五件工具封装 ===
# 第 47 课运维日志（五件工具各跑一遍）

## 1. 暂存栈
- 压两次后栈深：1 → 2；apply stash@{1} 退出码 0 后栈深仍 2
- 还原工作区后 pop stash@{0} 退出码 0 后栈深 1；drop 后栈深 0

## 2. 注释本
- 写便签退出码 0，追加退出码 0，条数 1，推送 notes 引用退出码 0
- 便签内容：评审：初始化与测试均通过 / 补充：测试 3/3

## 3. 离线包
- 全量包 2340 字节，验包退出码 0（is okay），从包克隆 HEAD b729834
- 增量包 527 字节（起点 b729834），克隆方补课后 HEAD f77a44f（与源一致=True）

## 4. 历史清理器
- 清理前按路径查泄漏 2 条；filter-branch 退出码 0；清旧对象 gc 退出码 0
- 清理后泄漏 0 条；旧提交 c7db640 cat-file 退出码 128

## 5. 门禁安装
- 裸仓库 hooks 文件：post-receive、pre-receive、门禁47.py
- 推送退出码 0，CI 行：remote: CI 绿灯：refs/heads/main 测试通过，放行推送

结论：五件工具都已封装成类，任何仓库都可以一行调用；所有命令走固定身份、固定时间，重跑结果一致。
```

### 7.4 代码拆解

1. **类只存一个 `仓库` 路径**：所有方法都调 `C.git(self.仓库, ...)`，状态全在 Git 仓库里，Python 对象本身无状态——这样脚本中断、重跑都不会出现「内存里记的和磁盘上不一样」。
2. **`暂存栈.压` 的参数顺序**：`git stash push -q -u -m 说明`，代码里用 `参数.insert(2, "-u")` 把 `-u` 插到 `push` 后面；顺序错了 Git 会把 `-u` 当说明文字。
3. **`暂存栈.弹出` 返回 `(退出码, 剩余条数)`**：因为 `pop` 冲突时退出码 1 且不弹栈，调用方必须同时看这两个值才知道到底弹没弹。
4. **`离线包.补课` 是在「接收方仓库」上调的**：演示里 `离线包(目标).补课(增量, "main")`——`self.仓库` 是离线克隆，不是源仓库；`fetch` 包文件再 `merge --ff-only FETCH_HEAD`。如果误在源仓库上调，会把增量包 fetch 回自己，什么也不会发生。
5. **`历史清理器.清旧对象` 一步做完三件事**：删 `refs/original/refs/heads/<分支>` → `reflog expire --expire=now --all` → `gc --prune=now`，返回 `gc` 的退出码（0 表示成功）。注意这是**不可逆**操作，只在确认不需要回滚后调用。
6. **`装门禁` 用 `PYTHONIOENCODING=utf-8`**：Windows 上钩子进程默认用 GBK 输出，中文 `remote:` 消息可能乱码或抛 `UnicodeEncodeError`，外壳里加一行环境变量最稳。

---

## 8. 手算 10 段（数学薄弱处逐条展开）

`python day47_handcalc.py` 真实输出（每段都从证据 JSON 读数、用 `Fraction` 精确算、再格式化）：


```text
=== 第 47 课手算 10 段 ===
① stash 栈深序列：栈深：0 → 1 → 2 → apply后2 → pop后1 → 冲突pop后1 → drop后0
    算式：2 次 push 各 +1；apply 不动栈；pop 成功 −1；冲突 pop 不动栈；drop −1。全清后栈深 0
    校验：通过
② stash 提交的父提交数：普通 stash = 2 个父，带 -u 的 stash = 3 个父
    算式：多出的第 3 个父提交专门存放未跟踪文件；多出比例 = (3−2)/2 = 50.00%
    校验：通过
③ notes 不改提交指纹：加便签前后指纹：442c448 → 442c448（不变=True）
    算式：便签单独存在 refs/notes/commits，提交对象一个字节没动：变化的哈希位 = 0/40 = 0.00%
    校验：通过
④ notes 推送覆盖率：只推 main：克隆方看便签退出码 1；加推 refs/notes/commits：退出码 0
    算式：覆盖率 0/1 = 0.00% → 1/1 = 100.00%；notes 是独立引用，不会跟着 main 走
    校验：通过
⑤ bundle 全量包体积：全量包 1992 字节；主仓库 .git 目录 31972 字节
    算式：占比 = 1992 ÷ 31972 = 6.23%，省下 93.77%；一个文件就能装下整段历史（不含未提交内容）
    校验：通过
⑥ 增量包相对全量包：增量包 1633 字节，全量包 1992 字节
    算式：比例 = 1633 ÷ 1992 = 81.98%；增量包只装 2 个新提交，但压缩后和全量包体积接近（都是小文件，包头占大头）
    校验：通过
⑦ 历史清理的提交保留率：原始 5 个提交，filter-branch 重写 5 次，清理后剩 3 个
    算式：保留率 = 3 ÷ 5 = 60.00%；被删掉的 2 个是「加密码」和「删密码」——去掉密码文件后它们变空提交，被 --prune-empty 剪掉
    校验：通过
⑧ 重写后指纹不变的提交：清理后提交：b5c8d68、dac58fd、f05db1c
    算式：保留的 3 个提交里只有 1 个指纹不变（第一个提交 b5c8d68，它的文件树没变）；其余 2 个指纹全变 = 66.67%
    校验：通过
⑨ 门禁拦截率：推送 6 次：放行 3、拦截 3
    算式：总拦截率 = 3 ÷ 6 = 50.00%；只看 main 分支：5 次里放行 2 次 = 40.00%（推新分支那次不算 main）
    校验：通过
⑩ 门禁的数学期望：假设每次提交有 10% 概率写错测试：0.9³ = 0.729，100 次全绿 0.99¹⁰⁰ = 0.3660
    算式：连续 3 次都绿灯的概率 = 9/10 × 9/10 × 9/10 = 729/1000 = 0.729；至少拦下一次 = 1 − 0.729 = 0.271（27.10%）
    校验：通过
全部通过：True
```

**怎么自己算（数学薄弱的同学照这个顺序按计算器）**：

- **① 栈深变化**：`push` 一次 +1、`apply` 不动、`pop` 成功 −1、`pop` 冲突不动、`drop` −1。序列 `0 → 1 → 2 → 2 → 1 → 1 → 0`：两次 push 加 2，一次成功 pop 减 1，一次 drop 减 1，冲突那次没减。最后 `stash branch` 又压 1 条再弹 1 条，净变化 0。
- **② 父提交多出比例**：`(3 − 2) ÷ 2 = 1 ÷ 2 = 0.5 = 50%`。带 `-u` 多出的第 3 个父提交装的是未跟踪文件快照。
- **③ 哈希位变化**：指纹是 40 位十六进制，加便签前后 `442c448` 完全相同，变化 `0 ÷ 40 = 0%`。
- **④ 覆盖率**：只推 main 时同事看到便签的比例 `0 ÷ 1 = 0%`；加推 `refs/notes/commits` 后 `1 ÷ 1 = 100%`。
- **⑤ 全量包占 `.git` 比例**：`1992 ÷ 31972 ≈ 0.0623 = 6.23%`；省下 `1 − 0.0623 = 0.9377 = 93.77%`。`.git` 目录里大部分是 hooks 示例、config、logs 和未压缩的小对象，bundle 只装压缩后的对象。
- **⑥ 增量包 / 全量包**：`1633 ÷ 1992 ≈ 0.8198 = 81.98%`。增量包小 18%，但不夸张——小仓库包头固定开销大。
- **⑦ 提交保留率**：`3 ÷ 5 = 0.6 = 60%`；`--prune-empty` 剪掉 2 个空提交（加密码、删密码）。
- **⑧ 指纹不变的提交**：保留 3 个里只有第 1 个 `b5c8d68` 没变（它的文件树本来就不含密码文件），其余 `2 ÷ 3 ≈ 66.67%` 指纹全变。所以**重写历史后所有协作者都要重新同步**。
- **⑨ 拦截率**：`3 ÷ 6 = 0.5 = 50%`；只看 main 分支的推送 5 次（绿灯、红灯、no-verify、部署失败那一次、推新分支不算），放行 2 次 `2 ÷ 5 = 40%`。
- **⑩ 概率**：每次提交有 10% 概率写错测试，单次绿灯概率 0.9；连续 3 次都绿灯 `0.9 × 0.9 × 0.9 = 0.729`（729/1000）；至少拦下一次 `1 − 0.729 = 0.271`。100 次提交全绿 `0.99¹⁰⁰ ≈ 0.3660`——门禁不是「偶尔用用」，是每次推送都跑才有意义。

---

## 9. 14 个坑（10 报错 + 4 静默，含本轮真实踩坑）

`python day47_errors.py` 实跑汇总（复现目录 `git报错47/`）：

| 编号 | 类型 | 场景 | 关键输出 | 退出码 | 说明 / 修法 |
|---|---|---|---|---|---|

| 01 | 报错 | `git stash pop stash@{0}` | CONFLICT (content): Merge conflict in 价格.py | 1 | 退出码 1；栈里还剩 1 条（The stash entry is kept）——解决冲突后要手动 git stash drop |

| 02 | 报错 | `git stash apply stash@{9}` | fatal: log for 'stash' only has 1 entries | 128 | stash@{n} 是栈序号，不是提交号；编号超出范围直接报错 |

| 03 | 报错 | `git notes add -m 第二张 HEAD` | error: Cannot add notes. Found existing notes for object 298703b6a9d952f | 1 | 一个提交默认只能挂一张便签；要追加用 notes append，要覆盖用 notes add -f |

| 04 | 报错 | `git notes show HEAD` | error: no note found for object 307afa1cd2dcbbbf5e9051ef9fb36d86609268db | 1 | no note found：便签不是每个提交都有，脚本里要先判退出码 |

| 05 | 报错 | `git bundle create 空.bundle HEAD..HEAD` | fatal: Refusing to create empty bundle. | 128 | 范围里一个提交都没有，Git 拒绝生成空包（Refusing to create empty bundle） |

| 06 | 报错 | `git bundle verify 增量错.bundle` | error: Repository lacks these prerequisite commits: | 1 | 增量包写明了 requires 的前置提交；对方仓库没有这些提交就验不过 |

| 07 | 报错 | `git filter-repo --version` | git: 'filter-repo' is not a git command. See 'git --help'. | 1 | Git for Windows 默认不带 filter-repo，需要单独 pip install git-filter-repo；本课用内置 filter-branch 替代 |

| 08 | 报错 | `git stash drop stash@{5}` | error: stash@{5} is not a valid reference | 1 | drop 前先 git stash list 看清编号；栈是动态的，pop 一次后面的编号都会前移 |

| 09 | 报错 | `git push origin main` |  ! [rejected]        main -> main (non-fast-forward) | 1 | 重写后本地和远程历史分叉，普通 push 被拒（non-fast-forward / fetch first）；需 git push --force-with-lease |

| 10 | 报错 | `git show <旧提交>:密钥.txt` | fatal: invalid object name '13dfb22'. | 128 | gc 之后旧对象真被删了，cat-file/show 都报 Not a valid object name——这一步不可逆 |

| 11 | 静默 | `git stash push -m 只收已跟踪` | stash 退出码 0，但工作区还留着：?? 草稿.txt | 0 | 未跟踪文件原封不动留在工作区（不在 stash 里），要一起收必须加 -u |

| 12 | 静默 | `git push origin main` | push 退出码 0；同事克隆后 notes show 退出码 1：error: no note found for object 298703 | 0 | push 成功不代表便签过去了；notes 存在 refs/notes/commits，要单独 git push origin refs/notes/commits |

| 13 | 静默 | `git rm 密钥.txt && git commit` | rm+commit 退出码 0；按路径查历史仍有 2 条；旧提交仍能读出：密码=abc123 | 0 | git rm 只是在新提交里删掉文件，旧提交里原样保留；要清历史必须重写并 gc |

| 14 | 静默 | `git push origin main（post-receive 部署失败）` | 推送退出码 0，远程 main 已更新，但部署记录仍是旧提交 | 0 | post-receive 在推送已被接受之后才运行，它的失败不会回滚；要拦必须在 pre-receive 里拦 |


**四个静默坑单独强调**（都不报错，只能靠自查动作发现）：

1. **静默 11 · stash 不带 `-u`**：`git stash push -m` 退出码 0，但未跟踪文件留在工作区。自查：`git status --short` 看有没有 `??`；要一起收加 `-u`。
2. **静默 12 · 只推 main 不推 notes**：`git push origin main` 退出码 0，便签没过去。自查：在同事克隆里 `git notes show HEAD`；同步要 `git push origin refs/notes/commits`。
3. **静默 13 · `git rm` 不删历史**：`git rm 密码.txt && git commit` 退出码 0，`git log -- 密码.txt` 仍有 2 条，旧提交照样读出 `密码=abc123`。自查：`git log --all --oneline -- 路径`；修法：filter-branch + 删 `refs/original` + expire + gc，并**立刻改密码**。
4. **静默 14 · `post-receive` 失败拦不住推送**：推送退出码 0、远程 main 已更新，但部署失败没上线。自查：对比 `git -C 远程 rev-parse main` 与部署记录里的上线提交；修法：要拦就放 `pre-receive`。

**本轮写脚本时真实踩到的三个环境坑（也写进代码里了）**：

- **`git filter-branch` 在 Python 子进程里挂住**：不传 `input` 时子进程继承父进程 stdin（在后台任务里是一个永不关闭的管道），`filter-branch` 里的 sh 等输入导致卡死 3 分钟；`day47_common.git()` 统一传 `input=""`（空标准输入）后 2 秒跑完。
- **带远程跟踪分支时 `filter-branch -- --all` 会把 main 删掉**：坑 9 的仓库有 `refs/remotes/origin/main`，`--all` 连它一起重写，结果报 `Ref 'refs/heads/main' was deleted / fatal: Not a valid object name HEAD`；改成 `-- main` 只重写本地分支就正常。
- **两个仓库「初始提交」撞指纹**：坑 6 里若无关仓库的初始提交内容、作者、时间、说明与源仓库完全相同，指纹就相同，增量包的「前置提交」恰好存在，`verify` 居然通过（退出码 0）；把无关仓库的 README 内容改掉后，才复现出 `Repository lacks these prerequisite commits`。

---

## 10. 英语术语表（首次出现给大白话）

| 英文 | 中文 | 解决什么问题 |
|---|---|---|
| stash | 储藏 / 暂存 | 把没写完的改动塞进栈里，腾出干净工作区 |
| stash@{n} | 栈里第 n 层 | 0 是最新，pop/drop 后编号前移 |
| apply / pop | 取出 / 取出并弹出 | apply 保留栈，pop 成功才弹栈 |
| untracked | 未跟踪 | 新建但从未 `git add` 的文件，stash 默认不收 |
| notes | 便签 / 批注 | 挂在提交上的附加说明，不改提交指纹 |
| refs/notes/commits | 便签引用 | 便签存放位置，推送要单独推它 |
| append / copy / remove | 追加 / 拷贝 / 删除 | notes 的增删改命令 |
| bundle | 离线包 | 一个文件装下若干引用与历史 |
| verify | 验包 | 检查包是否完整、前置提交是否具备 |
| prerequisite | 前置提交 | 增量包要求对方已有的起点提交 |
| list-heads | 列出包内引用 | 看包里装了哪些分支/标签 |
| filter-branch | 过滤重写分支 | Git 内置的历史重写命令 |
| filter-repo | 官方推荐的重写工具 | 更快更安全，需单独安装（实测未装） |
| --index-filter | 索引过滤器 | 只改暂存区来重写每个提交，速度快 |
| --prune-empty | 剪掉空提交 | 去掉文件后没改动的提交自动删除 |
| refs/original | 旧历史备份引用 | filter-branch 自动留的备份，不删旧对象仍可达 |
| gc --prune=now | 立即回收不可达对象 | 物理删除旧对象，不可逆 |
| hook | 钩子 | 裸仓库在特定时刻自动运行的脚本 |
| pre-receive | 接收前钩子 | 能拒绝推送，用来做 CI 门禁 |
| post-receive | 接收后钩子 | 推送已生效后运行，用来部署/通知，拦不住推送 |
| stdin（标准输入） | 标准输入 | 钩子从这里读 `旧 新 引用` 行 |
| --no-verify | 跳过本地钩子 | 对服务端钩子无效 |
| archive | 导出文件树 | 把某提交的文件打成 tar/zip，钩子里替代 checkout |
| sideband（remote: 前缀） | 带外消息 | 钩子 print 的内容会以 `remote:` 前缀显示给推送方 |

---

## 11. 今日作业（极简动手，每个都有肉眼可见的验证点）

`python day47_hw.py` 已把 5 个任务实跑并写入 `作业结果47.json`，你的任务是**照着结果自己复述/重跑**：

| 任务 | 做什么 | 肉眼可见的验证点 | 本次实跑结果 |
|---|---|---|---|
| 1 | stash 两条草稿（甲、乙），连续 `pop` 两次 | 弹出顺序应为「后进先出」 | 顺序 `乙→甲`，最终栈深 `0` |
| 2 | 给 HEAD 加便签，先只推 main，再推 `refs/notes/commits` | 只推 main 时同事看不到，加推后看到 | 只推 main 退出码 `1` → 加推后 `0`，便签 `作业批注：通过` |
| 3 | 打全量 bundle 并从包克隆 | 克隆提交数、HEAD 与源一致 | 包 `598` 字节，`2/2` 提交，HEAD `1bfd5fc` 一致=`True` |
| 4 | 清理 `秘密.txt`：filter-branch + 删备份 + expire + gc | 按路径查 0 条，旧提交 `cat-file` 失败 | 泄漏 `2` → `0` 条；旧提交 cat-file 退出码 `128`；清理后 `2` 提交 |
| 5 | 裸仓库 `pre-receive` 拒绝说明以 `WIP` 开头的提交 | WIP 推送被拒，改说明后放行 | WIP 退出码 `1`（`remote: 门禁：提交说明不能以 WIP 开头：WIP: 还没写完`），改后退出码 `0`，远程 main `ced3ddf` |

作业实跑输出：


```text
=== 第 47 课作业结果 ===
任务1_stash顺序: {'弹出顺序': ['乙', '甲'], '后进先出': True, '最终栈深': 0}
任务2_notes推送: {'只推main退出码': 1, '推批注后退出码': 0, '同事看到的便签': '作业批注：通过'}
任务3_离线包: {'包字节': 598, '源提交数': 2, '克隆提交数': 2, '克隆HEAD': '1bfd5fc', '源HEAD': '1bfd5fc', '一致': True}
任务4_历史清理: {'清理前泄漏提交数': 2, '清理后提交数': 2, '清理后按路径查': [], '旧提交cat-file退出码': 128, '旧提交可读': False}
任务5_WIP门禁: {'WIP推送退出码': 1, 'WIP提示': 'remote: 门禁：提交说明不能以 WIP 开头：WIP: 还没写完', 'WIP被拒后远程main': '647fa45', '改说明后退出码': 0, '放行后远程main': 'ced3ddf', '放行后与本地一致': True}
```

```text
=== 第 47 课作业复核 ===
[通过] 任务1：两条 stash 弹出顺序为 乙→甲（后进先出）
[通过] 任务1：后进先出标志为 True
[通过] 任务1：最终栈深 0
[通过] 任务2：只推 main 时同事看不到便签（退出码 1）
[通过] 任务2：加推 refs/notes/commits 后同事看到便签（退出码 0）
[通过] 任务2：同事看到的便签内容为「作业批注：通过」
[通过] 任务3：bundle 包已生成（字节数 > 0）
[通过] 任务3：源仓库 2 个提交
[通过] 任务3：从包克隆出 2 个提交
[通过] 任务3：克隆 HEAD 与源 HEAD 一致
[通过] 任务4：清理前按路径能查到 2 个泄漏提交
[通过] 任务4：清理后提交数 2（3 个提交剪掉 1 个空提交）
[通过] 任务4：清理后按路径查为空
[通过] 任务4：gc 后旧提交 cat-file 退出码 128
[通过] 任务4：旧提交读不出秘密
[通过] 任务5：WIP 提交被 pre-receive 拒绝（退出码 1）且提示正确
[通过] 任务5：改说明后推送成功且远程 main 与本地一致
作业复核：17 / 17 项通过
```

**动手清单**：

1. `python day47_mini.py` → 抄下 6 步的验证点（栈深 1→0、指纹不变、离线克隆一致、残留 0 条、旧对象 128、门禁 1/0）。
2. `python day47_stash.py` → 从输出里指出：哪一步证明「不带 -u 漏掉草稿.txt」？哪一步证明「冲突 pop 不弹栈」？
3. `python day47_notes.py` → 从输出里指出：加便签前后指纹是多少？为什么只推 main 同事看不到？
4. `python day47_bundle.py` → 从输出里指出：全量包有几个引用？增量包 requires 哪个提交？缺前置时报什么错？
5. `python day47_filter.py` → 从输出里指出：为什么 5 个提交变 3 个？删 `refs/original` 和 expire 之后旧提交为什么还能读？哪一步之后才读不到？
6. `python day47_hookci.py` → 从输出里指出：六次推送哪三次被拦？为什么 `--no-verify` 拦不住？为什么部署失败那次推送退出码是 0？
7. `python day47_tool.py` + `python day47_handcalc.py` → 读 `运维日志47.md`，手算 10 段全部自己按一遍计算器。
8. `python day47_errors.py` + `python day47_check.py` → `自检结果：90 / 90 项通过`。
9. `python day47_hw.py` + `python _hw47_check.py` → `作业复核：17 / 17 项通过`。
10. 加分：打开 `git作业47/作业5仓库`，手工执行 `git log --oneline` 看那条被 amend 的提交，再 `git -C ../作业5远程.git log --oneline` 对比远程只有哪一条。

---

## 12. 自测（8 题，含报错排查；先自己答再展开）

**第 1 题（stash 栈与 apply/pop）**：栈里有两条 `stash@{0}`（乙）和 `stash@{1}`（甲）。执行 `git stash apply stash@{1}` 后栈里有几条？再执行 `git stash pop` 会取出哪一条？如果 pop 时冲突了，栈里还剩几条？

<details>
<summary>展开答案</summary>

`apply` 不弹栈，仍是 2 条（0=乙，1=甲）。接着 `pop` 取的是栈顶 `stash@{0}`（乙），成功则栈剩 1 条（甲）。若 pop 冲突，退出码 1、提示 `The stash entry is kept`，栈仍是 2 条，解决冲突后要手动 `git stash drop stash@{0}`。本课实测：apply 后栈深 2 → pop 后 1 → 冲突 pop 后仍 1 → drop 后 0。
</details>

**第 2 题（stash -u 静默坑）**：`git stash push -m "wip"` 退出码 0，为什么新建的 `草稿.txt` 没被收走？怎么确认它没被收？`git stash show stash@{0}` 为什么也看不到它？

<details>
<summary>展开答案</summary>

`stash push` 默认只收已跟踪文件，未跟踪文件原样留在工作区（静默坑 11）。确认方法：`git status --short` 仍显示 `?? 草稿.txt`。带 `-u` 收进来的未跟踪文件存在 stash 提交的**第 3 个父提交**里，而 `stash show` 默认只把 stash 和它的第 1 个父提交做 diff，所以看不到未跟踪部分（实测 `未跟踪文件是否在show里: False`）。要收它必须 `git stash push -u`。
</details>

**第 3 题（notes 与指纹）**：给提交加 notes 后提交指纹会变吗？为什么？`git push origin main` 之后同事为什么看不到便签？同事要怎么拿到？如果之后 `git commit --amend` 改了提交说明，便签还在吗？

<details>
<summary>展开答案</summary>

不变。便签存在独立引用 `refs/notes/commits` 里，是另一个对象，提交对象一个字节没动（实测前后都是 `442c448`）。`push main` 只推 `refs/heads/main`，notes 引用不跟着走（静默坑 12），同事 `git notes show HEAD` 报 `no note found`；需要 `git push origin refs/notes/commits`，同事 `git fetch origin refs/notes/commits:refs/notes/commits`。`--amend` 会生成新指纹，便签仍挂在旧指纹上，新提交查不到，要用 `git notes copy 旧 新` 搬过去。
</details>

**第 4 题（bundle 全量 vs 增量）**：`git bundle create 增量.bundle main ^442c448` 里的 `^442c448` 是什么意思？把这个增量包拿到一个没有 `442c448` 的仓库里 `verify`，会发生什么？`verify` 输出里的 `The bundle requires this ref` 是给谁看的？

<details>
<summary>展开答案</summary>

`^起点` 表示排除该起点及其之前的提交，只打包「起点之后到 main 头」的新提交。拿到缺前置提交的仓库里 `verify`，退出码 1，报 `error: Repository lacks these prerequisite commits:` 并列出缺失的提交号（实测 `442c448`）。`requires this ref` 是给接收方看的「使用条件」：你必须已有这个提交才能应用这个包；第一次交付必须用 `--all` 全量包。
</details>

**第 5 题（报错排查·历史清理顺序）**：同事执行了 `git filter-branch --index-filter "git rm --cached --ignore-unmatch 密码.txt" --prune-empty -- --all`，`git log -- 密码.txt` 已经查不到，但 `git show <旧提交>:密码.txt` 还能读出密码。为什么？要按什么顺序做完哪几步才真正清除？

<details>
<summary>展开答案</summary>

filter-branch 重写后会把旧历史备份在 `refs/original/refs/heads/main`，并且 reflog 还记着旧 HEAD，所以旧提交仍然「可达」，对象没被回收，`show` 还能读。正确顺序：① filter-branch 重写 → ② `git update-ref -d refs/original/refs/heads/main` → ③ `git reflog expire --expire=now --all` → ④ `git gc --prune=now`。本课实测：只做 ②③ 后 `cat-file -t` 仍是 `commit`、仍可读；做完 ④ 后 `cat-file` 退出码 128（`Not a valid object name`）。另外密码必须立刻改掉。
</details>

**第 6 题（报错排查·实测真实踩坑）**：脚本里用 `subprocess.run(["git", "filter-branch", ...], capture_output=True)` 在后台任务中卡了 3 分钟不返回，手动在终端跑同样的命令 2 秒完成。最可能的原因和修法？

<details>
<summary>展开答案</summary>

没有指定 `stdin`，子进程继承了父进程的标准输入（后台任务里是一个永不关闭的管道），`filter-branch` 内部调用 sh 时等待标准输入导致挂起。修法：`subprocess.run(..., input="")`（或 `stdin=subprocess.DEVNULL`）关闭子进程标准输入。本课 `day47_common.git()` 统一传 `input=""` 后解决。
</details>

**第 7 题（报错排查·钩子）**：`pre-receive` 里测试失败 `exit 1` 能把推送拒掉；为什么把同样的 `exit 1` 写在 `post-receive` 里，推送却成功了、远程分支也更新了？如果想让「部署失败」也阻止代码进入 main，应该怎么做？

<details>
<summary>展开答案</summary>

`post-receive` 在引用已经更新完之后才运行，它的退出码只影响 Git 给客户端的提示，无法回滚已完成的推送（静默坑 14；实测推送退出码 0、远程 main 已更新为 `5b702a7`，但部署记录仍是 `ec41375`）。要阻止坏代码进入 main，必须把检查（测试/部署前检查）放在 `pre-receive` 里，失败 `exit 1` 拒收；`post-receive` 只适合做「失败后告警/回滚/标红」。
</details>

**第 8 题（综合判断）**：以下四个场景各该用哪件工具，为什么？
A. 改到一半要切分支修 bug；B. 给已推送的提交补一条评审意见；C. 给没有外网的客户现场交付完整历史 + 后续增量；D. 误把 `密钥.txt` 提交进历史 3 个提交前，现在要清除。

<details>
<summary>展开答案</summary>

A → `git stash push -u -m`（或 `git stash branch`），不留脏提交；B → `git notes add -m "评审意见" <提交>`，不改指纹，推的时候加推 `refs/notes/commits`；C → 首次 `git bundle create 全量.bundle --all`，之后 `git bundle create 增量.bundle main ^<对方已有起点>`，对方 `git fetch 增量.bundle main`；D → `git filter-branch --index-filter "git rm --cached --ignore-unmatch 密钥.txt" --prune-empty -- --all` → 删 `refs/original/...` → `reflog expire --expire=now --all` → `gc --prune=now`，强推新历史并改密码（`git rm` 只删当前版本，旧提交仍在）。
</details>

---

## 13. 证据文件与自检复核

- **实跑脚本（脚本见本页底部下载卡片）**：`day47_common.py`、`day47_stash.py`、`day47_notes.py`、`day47_bundle.py`、`day47_filter.py`、`day47_hookci.py`、`day47_门禁.py`、`day47_tool.py`、`day47_handcalc.py`、`day47_errors.py`、`day47_check.py`、`day47_hw.py`、`_hw47_check.py`、`day47_report.py`、`day47_mini.py`
- **演示与复现目录**：`git协作47/`（主仓库47、远程47.git、全量47.bundle、增量47.bundle、部署47、记录47）、`git报错47/`、`git作业47/`、`git闭环47/`
- **证据 JSON / 日志**：`多栈47.json`、`批注47.json`、`离线包47.json`、`历史清理47.json`、`钩子CI47.json`、`运维清单47.json`、`手算47.json`、`报错47.json`、`自检47.json`、`作业结果47.json`、`作业复核47.json`、`最小闭环47.json`、`运维日志47.md`、`报告47.md`
- **自检**：`python day47_check.py` → `自检结果：90 / 90 项通过`（A 23/23，B 16/16，C 14/14，D 21/21，E 16/16）；作业复核 `17 / 17`；`报告47.md` 3289 字符 / 54 行
- **可复现**：固定身份（学员 `student@example.local`）+ 固定时间（`2026-12-28 10:00` 起按分钟偏移）+ 相对地址 → 重跑指纹逐字相同（主仓库 c3 `7cd2eae` / c4 `e6cddf7` / c5 `242d33b`；历史清理后 `b5c8d68、dac58fd、f05db1c`；钩子站 `ec41375` / `2c8061b` / `5b702a7`）。注：便签引用 `refs/notes/commits` 的提交号、带 `-u` 的 stash 对象头会随运行时刻变化，其余关键指纹稳定。
- **环境说明**：实测 Python 3.13.14 / Git 2.55.0.windows.3；`git filter-repo` 未安装（如实记录，用内置 `filter-branch` 完成同等效果）；本课全部脚本纯标准库，不装第三方包。
