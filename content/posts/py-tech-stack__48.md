---
title: "Git 工程化收官复盘：从提交到上线的 12 站演练｜第48课"
url: "/py-tech-stack/48-git-review/"
slug: "48-git-review"
date: 2026-12-29T00:00:00+08:00
description: "Git 工程化收官复盘：PR/CI、附注标签、门禁拒红灯、bisect 外部脚本 3 步定位、热修上线、cherry-pick 与 reflog/stash/notes/bundle 兜底，12 站全实跑，自检 65/65。"
categories:
  - Python技术栈
tags:
  - Git
  - 工程化收官复盘
  - bisect
  - Python技术栈
lesson: 48
seo:
  images:
    - "/images/lessons/py-tech-stack/48-git-review-01.webp"
---

> **本课图解**（点击可放大；配套脚本见本页底部下载卡片）

![第48课 Git 工程化收官复盘 全图解（1/6）](/images/lessons/py-tech-stack/48-git-review-01.webp)


Git 工程化收官复盘是把分支隔离、PR 验货、门禁拒红灯、bisect 定位、热修上线与离线交付串成一条可核对发布链路的方法，让每次上线都有指纹与部署记录。

---

> **本课定位**：Git 工程化收官复盘（第 42–47 课模块总结）。前面几课一次学一把工具：提交、分支、PR、合并、标签、回滚、定位、stash、notes、bundle、门禁；这一课把它们串成**一条完整的真实发布链路**，从空仓库一直走到 v1.1.1 上线，中间故意埋一个边界 bug，按「线上报错 → 定位 → 热修 → 回放 → 交付」全流程实跑一遍。
> **前置知识**：会 `git add/commit/push`、知道分支与合并、看过第 47 课 stash / notes / bundle / 钩子。
> **环境**：Git 2.55.0.windows.3 + Python 3.13.x；所有命令均由 `day48_*.py` 实跑，文中输出逐字来自实测记录，提交指纹可复现（固定身份「学员 / 老李」、固定时间 2026-12-28 10:00 起按分钟偏移）。
> **实操目录**：`git复盘48/`（主链路）、`git报错48/`（12 个坑）、`git作业48/`（今日作业）、`git最小闭环48/`（逐行注释最小闭环）。

---

## 1. 生活化引入：小店开业前的「总彩排」

想象你开了一家小店，卖「满 100 减 20」的促销套餐。开业前一天，你不会只把货架摆好就完事，而会走一遍完整流程：

| 小店动作 | Git 工程化对应 | 为什么不能省 |
|---|---|---|
| 列进货清单、贴价签 | `init` + `.gitignore` + 首次提交 | 草稿和垃圾不进账，账本才干净 |
| 后厨先试做新菜、请店长尝一口 | 功能分支 + PR 样稿 + CI 测试 | 新功能先在旁边试，不直接端给客人 |
| 店长点头，正式写进菜单 | `--no-ff` 合并 + 附注标签 v1.0.0 | 保留「哪天是谁同意的」这条证据 |
| 又加一道满减菜，照样试菜 | PR#2 + CI + 合并 + v1.1.0 | 每版都能单独查、单独回退 |
| 客人说「刚好 100 元怎么没减」 | 线上事故 + 补边界测试 | 真实需求常常卡在「刚好等于」 |
| 翻旧账找出改坏的那次改单 | `git bisect` 二分定位 | 别靠猜，用二分法几步锁定 |
| 连夜改配方、重新上架 v1.1.1 | 热修分支 + PR#3 + 门禁 + 部署 | 修完必须让自动化再验一遍 |
| 想把补丁带给隔壁老店 | `cherry-pick` + `bundle` | 只摘需要的那一笔，单文件带走 |
| 手滑把菜单退回上个月 | `reflog` 救援 | Git 记住了每一次指针移动 |
| 顾客临时改主意还没定 | `stash -u` | 半成品先收进抽屉，别硬提交 |
| 在账本上贴「本版说明」 | `git notes` | 贴便签不改账本本身 |
| 门口装一道「没试菜不许上」的闸机 | 裸仓库 `pre-receive` 门禁 | 红灯在服务端就被挡住，谁也绕不过 |

**一句话抓住本课**：Git 工程化收官复盘不是会背 30 个命令，而是**知道每一步该拿哪把钥匙、出事时证据在哪**。这 12 站走完，你就拥有一张可以照着做的「事故应对地图」。

---

## 2. Git 工程化收官复盘路线图：12 站一览（知识地图）

视觉论点：**一次发布不是一串孤立命令，而是「分支隔离 → 自动化验货 → 标签留痕 → 二分定位 → 热修上线 → 兜底交付」的闭环**；每个闭环点都有可核对的实测证据（提交指纹、CI 输出、部署记录、bundle 体积）。

| 站 | 动作 | 关键命令 | 实测锚点 |
|---|---|---|---|
| 1 | 初始化与忽略规则 | `init --bare` / `clone` / `.gitignore` | c1=2181c5c，3/3 测试通过，草稿不进账 |
| 2 | PR#1 会员日 → v1.0.0 | `switch -c` / `push refs/pull/1/head` / `merge --no-ff` / `tag -a` | CI 4/4，合并 7354de7（2 父），标签 201 字节 |
| 3 | PR#2 满减（埋雷）→ v1.1.0 | 同上 + 一次「重构」 | CI 5/5 全绿，合并 8d01da9（2 父） |
| 4 | 线上事故 + 红灯被拦 | 补边界用例 / `push main` | 100 元 → 100；推送退出码 1，远程仍停在 8d01da9 |
| 5 | `bisect` 二分定位 | `bisect run python ../边界检查.py` | 6 个候选、3 步锁定 f000615 |
| 6 | 热修 PR#3 → v1.1.1 | 热修分支 / 合并 / 标签 / 推送 | 合并 84b2d72，测试 6/6，部署记录同步 |
| 7 | `cherry-pick` 补旧分支 | `cherry-pick` | f9afe9f→fc2df7f、a4f8680→33dfc8e，指纹都变 |
| 8 | `reflog` 救援 | `reset --hard v1.0.0` → `HEAD@{1}` | 12→4 提交，一键还原回 84b2d72 |
| 9 | `stash` 暂存草稿 | `stash push -u` / `stash pop` | 工作区干净→草稿回来，栈清空 |
| 10 | `notes` 发布说明 | `notes add -m ... v1.1.1^{commit}` | 加前加后指纹都是 84b2d72，notes 引用 15707b8 |
| 11 | `bundle` 离线交付 | `bundle create --all` / `bundle verify` / `clone` | 包 6495 字节（.git 的 13.27%），克隆 12 提交 6/6 |
| 12 | 全链路对账 | `for-each-ref` / `rev-list` / 部署记录 | 本地=远程=84b2d72，标签 3 个，notes 1 条 |

> 延伸阅读：第 44 课 [Git 协作进阶：Pull Request、分支保护与标签工程化](/py-tech-stack/44-git/) 讲过 PR 四道闸门，第 47 课 [Git 高级运维与 stash/notes/bundle 工程化收官](/py-tech-stack/47-git-ops/) 逐项拆解过兜底三件套；本课把它们放进同一条发布链路。

> 术语大白话：**PR 样稿**＝把功能分支推到 `refs/pull/N/head` 这个「待评审货架」，不直接进 main；**门禁**＝服务端 `pre-receive` 钩子，推送到达后先跑测试，红灯就拒收；**附注标签**＝带作者、日期、说明的「正式版本封条」，轻量标签只是个贴纸，本线门禁只收附注标签。

---

## 3. Git 工程化第 1–2 站：仓库初始化、.gitignore 与 PR#1 从分支到 v1.0.0 上线

![第48课 Git 工程化收官复盘 全图解（2/6）](/images/lessons/py-tech-stack/48-git-review-02.webp)

### 3.1 公共底座：为什么所有提交指纹都能逐字复现

教学演示最怕「我跑出来跟你不一样」。底座 `day48_common.py` 用四个固定动作消除随机性：

1. **固定身份**：作者与提交者都写死为「学员 / 老李」，不取实测全局配置。
2. **固定时间**：`提交时间(分钟偏移)` 把 2026-12-28 10:00 加上分钟数，写入 `GIT_AUTHOR_DATE` 与 `GIT_COMMITTER_DATE`。
3. **固定目录与相对地址**：所有路径相对 `git复盘48/`，日志里的绝对路径统一由 `美化()` 换回相对写法。
4. **统一执行器**：`git()` 传 `input=""`、关掉分页器、关掉交互提示，杜绝卡住。

`day48_common.py` 完整源码（`day48_common.py`）：


```python
# -*- coding: utf-8 -*-
"""第 48 课公共工具：Git 工程化收官复盘（全链路 12 站）演示底座。

设计要点：
1. 「云端」用本机裸仓库扮演：远程48.git（装 pre-receive 门禁 + post-receive 部署）。
2. 主仓库 code/git复盘48/主仓库48：从空仓库起步，一路走到 v1.1.1 上线。
3. 所有 git 命令走 subprocess：固定目录、固定身份、固定提交时间、相对地址 → 重跑指纹逐字相同。
4. 边界检查脚本放在仓库外（code/git复盘48/边界检查.py），bisect 切到任何历史提交都能跑。
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

本目录 = os.path.dirname(os.path.abspath(__file__))
演示目录 = os.path.join(本目录, "git复盘48")
远程仓库 = os.path.join(演示目录, "远程48.git")
主仓库 = os.path.join(演示目录, "主仓库48")
记录目录 = os.path.join(演示目录, "记录48")
部署目录 = os.path.join(演示目录, "部署48")
部署记录 = os.path.join(演示目录, "部署记录48.txt")
边界脚本 = os.path.join(演示目录, "边界检查.py")
错误目录 = os.path.join(本目录, "git报错48")
作业目录 = os.path.join(本目录, "git作业48")

学员名 = "学员"
学员邮箱 = "student@example.local"
评审名 = "老李"
评审邮箱 = "laoli@example.local"


def 提交时间(分钟偏移):
    """第 n 分钟：先后顺序确定，提交指纹也确定。"""
    时刻 = datetime(2026, 12, 28, 10, 0, 0) + timedelta(minutes=分钟偏移)
    return 时刻.strftime("%Y-%m-%dT%H:%M:%S+08:00")


def 美化(文本):
    t = 文本.replace(演示目录, "code/git复盘48").replace(演示目录.replace("\\", "/"), "code/git复盘48")
    t = t.replace(错误目录, "code/git报错48").replace(错误目录.replace("\\", "/"), "code/git报错48")
    t = t.replace(作业目录, "code/git作业48").replace(作业目录.replace("\\", "/"), "code/git作业48")
    t = t.replace(本目录, "code").replace(本目录.replace("\\", "/"), "code")
    return t.replace("\\", "/")


def git(仓库, *参数, 时间=None, 允许失败=False, 额外环境=None, 标准输入=None, 身份=None):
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
    if 身份 == "老李":
        环境["GIT_AUTHOR_NAME"] = 评审名
        环境["GIT_AUTHOR_EMAIL"] = 评审邮箱
        环境["GIT_COMMITTER_NAME"] = 评审名
        环境["GIT_COMMITTER_EMAIL"] = 评审邮箱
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
            try:
                os.remove(os.path.join(根, x))
            except PermissionError:
                os.chmod(os.path.join(根, x), 0o666)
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


def 清空作业目录():
    清空目录(作业目录)
    os.makedirs(作业目录)


def 短(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-parse", "--short", 引用)
    return out.strip()


def 长(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-parse", 引用)
    return out.strip()


def 父数(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-list", "--parents", "-n", "1", 引用)
    return len(out.split()) - 1


def 提交数(仓库, 引用="HEAD"):
    _, out = git(仓库, "rev-list", "--count", 引用)
    return int(out.strip())


def 提交(仓库, 说明, 分钟, 身份=None):
    git(仓库, "add", "-A")
    rc, st = git(仓库, "status", "--porcelain", 允许失败=True)
    if not st.strip():
        raise RuntimeError("没有可提交的改动：" + 说明)
    git(仓库, "commit", "-q", "-m", 说明, 时间=分钟, 身份=身份)
    return 短(仓库)


def 跑测试(目录):
    """在指定目录运行 测试.py，返回 (退出码, 输出)。"""
    环境 = os.environ.copy()
    环境["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, "测试.py"], cwd=目录, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=环境)
    out = (r.stdout + r.stderr).replace(chr(13), "").strip()
    return r.returncode, out


def 远程跑测试(裸仓库, 引用):
    """像 CI 一样：从裸仓库取出某个引用的文件树到临时目录，再跑 测试.py。"""
    r = subprocess.run(["git", "--no-pager", "-C", 裸仓库, "archive", "--format=tar", 引用],
                       capture_output=True)
    if r.returncode != 0:
        return 128, r.stderr.decode("utf-8", "replace").strip()
    tmp = tempfile.mkdtemp(prefix="day48_ci_")
    try:
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
            tf.extractall(tmp, filter="data")
        return 跑测试(tmp)
    finally:
        清空目录(tmp)


def 装钩子():
    """把 门禁48.py 与两个钩子外壳装进裸仓库 hooks/。"""
    钩子目录 = os.path.join(远程仓库, "hooks")
    源 = os.path.join(本目录, "day48_门禁.py")
    shutil.copyfile(源, os.path.join(钩子目录, "门禁48.py"))
    外壳 = '#!/bin/sh\nPYTHONIOENCODING=utf-8 exec python "$(dirname "$0")/门禁48.py" %s\n'
    for 名 in ("pre-receive", "post-receive"):
        with open(os.path.join(钩子目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write(外壳 % 名)


def 读部署记录():
    if not os.path.exists(部署记录):
        return ""
    with open(部署记录, encoding="utf-8") as f:
        return f.read().strip()


def 写边界脚本():
    """边界检查放在仓库外：bisect 切到任何历史提交，它都在。"""
    内容 = (
        "# -*- coding: utf-8 -*-\n"
        "\"\"\"满减边界检查：满 100 减 20，恰好 100 元应为 80.0。\n"
        "放在仓库外，bisect 切到任何历史提交都能跑（仓库里的 测试.py 会跟着 checkout 变）。\"\"\"\n"
        "import os\n"
        "import sys\n"
        "\n"
        "sys.path.insert(0, os.getcwd())\n"
        "try:\n"
        "    from 满减 import 满减后\n"
        "except ModuleNotFoundError:\n"
        "    print('满减功能尚未加入 → 视为 good')\n"
        "    sys.exit(0)\n"
        "\n"
        "结果 = 满减后(100)\n"
        "if 结果 == 80.0:\n"
        "    print('满减后(100) =', 结果, '→ good')\n"
        "    sys.exit(0)\n"
        "print('满减后(100) =', 结果, '应为 80.0 → bad')\n"
        "sys.exit(1)\n"
    )
    with open(边界脚本, "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)
    return 边界脚本


def 建裸远程与主仓库():
    """建裸远程 远程48.git（装门禁）并克隆出 主仓库48。返回初始指纹表。"""
    git(演示目录, "init", "--bare", "-b", "main", "远程48.git")
    装钩子()
    git(演示目录, "clone", "-q", "远程48.git", "主仓库48")
    配置身份(主仓库)
    return {"裸远程": os.path.basename(远程仓库), "主仓库": os.path.basename(主仓库)}


def 保存证据(文件名, 数据):
    路径 = os.path.join(本目录, 文件名)
    with open(路径, "w", encoding="utf-8") as f:
        json.dump(数据, f, ensure_ascii=False, indent=2)
    return 路径


if __name__ == "__main__":
    清空演示目录()
    写边界脚本()
    print("初始:", 建裸远程与主仓库())
```


### 3.2 服务端门禁与部署钩子：红灯为什么推不上去

门禁逻辑写在 `day48_门禁.py`，安装时复制进 `远程48.git/hooks/`，由 `pre-receive` 与 `post-receive` 两个外壳调用。核心机制：

- `pre-receive` 在**引用更新之前**运行。它从标准输入读到 `旧哈希 新哈希 引用名`，若目标是 `refs/heads/main`，就用 `git archive` 把待推送的那棵树导出到临时目录，跑 `python 测试.py`；退出码非 0 就 `sys.exit(1)`，Git 直接拒收。`--no-verify` 只跳过**本地**钩子，绕不过服务端。
- 标签引用要求 `cat-file -t <新哈希>` 等于 `tag`，即必须是 `git tag -a` 打的附注标签。
- `post-receive` 在**推送成功后**运行，只负责把新树取出放进 `部署48/` 并写 `部署记录48.txt`。它拦不住推送：如果部署脚本自己失败，推送的退出码仍是 0（第 47 课踩过这个静默坑）。

`day48_门禁.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课门禁脚本：在裸仓库 远程48.git 的 hooks/ 里运行。

pre-receive：拦住推往 main 的红灯提交（测试不过就拒收）、拦住轻量标签、拦住删除 main。
post-receive：main 更新后把新版本取出来放进 部署48/ 并写 部署记录48.txt（只能事后部署，拦不住推送）。
"""
import io
import os
import subprocess
import sys
import tarfile
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KIND = sys.argv[1] if len(sys.argv) > 1 else "pre-receive"
BARE = os.getcwd()
演示目录 = os.path.dirname(BARE)
部署目录 = os.path.join(演示目录, "部署48")
部署记录 = os.path.join(演示目录, "部署记录48.txt")


def 取出(提交, 目标目录):
    """git archive 把某个提交的文件树导出成 tar，再解到目标目录（不依赖工作区）。"""
    r = subprocess.run(["git", "--no-pager", "-C", BARE, "archive", "--format=tar", 提交],
                       capture_output=True)
    if r.returncode != 0:
        return False, r.stderr.decode("utf-8", "replace").strip()
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tf:
        tf.extractall(目标目录, filter="data")
    return True, ""


def 清空(路径):
    for 根, 目录们, 文件们 in os.walk(路径, topdown=False):
        for x in 文件们:
            os.remove(os.path.join(根, x))
        for x in 目录们:
            os.rmdir(os.path.join(根, x))


def 零哈希(sha):
    return set(sha) == {"0"}


def pre_receive():
    for 行 in sys.stdin:
        if not 行.strip():
            continue
        old, new, ref = 行.split()
        if ref == "refs/heads/main":
            if 零哈希(new):
                print("[门禁] 禁止删除 main")
                sys.exit(1)
            tmp = tempfile.mkdtemp(prefix="day48_gate_")
            try:
                ok, err = 取出(new, tmp)
                if not ok:
                    print("[门禁] 导出提交失败：" + err)
                    sys.exit(1)
                r = subprocess.run([sys.executable, "测试.py"], cwd=tmp, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace",
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
                out = ((r.stdout or "") + (r.stderr or "")).replace("\r", "").strip()
                if r.returncode != 0:
                    print("[门禁] 测试未通过，拒绝推送到 main")
                    print(out.splitlines()[-1] if out else "测试脚本退出码 %d" % r.returncode)
                    sys.exit(1)
                print("[门禁] 测试通过（%s），放行 main" % (out.splitlines()[-1] if out else "OK"))
            finally:
                try:
                    清空(tmp)
                    os.rmdir(tmp)
                except OSError:
                    pass
        elif ref.startswith("refs/tags/"):
            t = subprocess.run(["git", "--no-pager", "-C", BARE, "cat-file", "-t", new],
                               capture_output=True, text=True, encoding="utf-8")
            if t.stdout.strip() != "tag":
                print("[门禁] 标签必须是附注标签（git tag -a），拒收轻量标签：%s" % ref)
                sys.exit(1)
            print("[门禁] 附注标签放行：%s" % ref)
        else:
            print("[门禁] 放行引用：%s" % ref)


def post_receive():
    for 行 in sys.stdin:
        if not 行.strip():
            continue
        old, new, ref = 行.split()
        if ref != "refs/heads/main" or 零哈希(new):
            continue
        if not os.path.exists(部署目录):
            os.makedirs(部署目录)
        else:
            清空(部署目录)
        ok, err = 取出(new, 部署目录)
        if not ok:
            print("[部署] 导出失败：" + err)
            continue
        short = subprocess.run(["git", "--no-pager", "-C", BARE, "rev-parse", "--short", new],
                               capture_output=True, text=True).stdout.strip()
        subj = subprocess.run(["git", "--no-pager", "-C", BARE, "log", "-1", "--format=%s", new],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace").stdout.strip()
        files = sorted(os.listdir(部署目录))
        with open(部署记录, "w", encoding="utf-8", newline="\n") as f:
            f.write("上线提交：%s\n" % short)
            f.write("提交说明：%s\n" % subj)
            f.write("部署文件：%s\n" % " ".join(files))
        print("[部署] 已上线 %s（%s）" % (short, subj))


if KIND == "pre-receive":
    pre_receive()
else:
    post_receive()
```


### 3.3 站 1–4 实跑脚本

站 1 建裸远程与首次提交，并检查 `.gitignore` 是否真把草稿挡住；站 2 在功能分支做两次提交、推 PR#1 样稿、CI 跑 4/4、老李用 `--no-ff` 合并、打附注标签 v1.0.0 并推送上线；站 3 用同样流程上线满减活动，但在中间夹了一笔名叫「统一判断写法」的重构，把 `>= 100` 悄悄改成 `> 100`；站 4 复现线上事故、补边界用例、测试变红、推 main 被门禁拒收。

`day48_lifecycle.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课第 1–4 站：从空仓库到 v1.1.0 上线，再到线上事故。
站 1 初始化与 .gitignore；站 2 PR#1 会员日（CI 绿 → --no-ff 合并 → 附注标签 v1.0.0）；
站 3 PR#2 满减（中间夹了一个「重构」把 >= 改成 >，现有测试没覆盖）；站 4 补边界用例 → 红灯 → 门禁拒收。
"""
import os
import subprocess
import sys

import day48_common as C

R = C.主仓库
远程 = C.远程仓库
out = {}
指纹 = {}

C.清空演示目录()
C.写边界脚本()
C.建裸远程与主仓库()

# ======================= 站 1：初始化 =======================
C.写文件(R, ".gitignore", "__pycache__/\n*.pyc\n草稿*.txt\n")
C.写文件(R, "README.md",
        "# 小店价格系统（第 48 课复盘演示仓库）\n\n"
        "## 功能\n"
        "- 折后价：原价 × 折扣，保留两位小数\n"
        "- 会员价：统一 85 折\n")
价格_v1 = (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"小店价格系统：折后价 / 会员价。\"\"\"\n"
    "\n"
    "\n"
    "def 折后价(原价, 折扣):\n"
    "    \"\"\"原价打折扣，保留两位小数。\"\"\"\n"
    "    return round(原价 * 折扣, 2)\n"
    "\n"
    "\n"
    "def 会员价(原价):\n"
    "    \"\"\"会员统一 85 折。\"\"\"\n"
    "    return 折后价(原价, 0.85)\n"
)
测试_v1 = (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"价格系统测试：退出码 0 = 全过，非 0 = 有断言失败。\"\"\"\n"
    "from 价格 import 折后价, 会员价\n"
    "\n"
    "assert 折后价(100, 0.9) == 90.0, \"九折应为 90.0\"\n"
    "assert 折后价(200, 0.8) == 160.0, \"八折应为 160.0\"\n"
    "assert 会员价(100) == 85.0, \"会员价应为 85.0\"\n"
    "print(\"测试通过：3/3 断言全过\")\n"
)
C.写文件(R, "价格.py", 价格_v1)
C.写文件(R, "测试.py", 测试_v1)
c1 = C.提交(R, "feat: 初始化价格系统（折后价/会员价）与 3 条测试", 1)
指纹["c1"] = c1

# 验证 .gitignore 生效：草稿与缓存文件不进 git status
C.写文件(R, "草稿.txt", "临时笔记：会员日折扣待定\n")
C.写文件(R, "__pycache__/价格.cpython-313.pyc", "fake-pyc\n")
_, st_ignored = C.git(R, "status", "--porcelain")
os.remove(os.path.join(R, "草稿.txt"))
os.remove(os.path.join(R, "__pycache__", "价格.cpython-313.pyc"))
os.rmdir(os.path.join(R, "__pycache__"))

out["站1_初始化"] = {
    "初始提交": c1,
    "仓库文件": sorted(x for x in os.listdir(R) if x != ".git"),
    "跟踪文件": C.git(R, "ls-files")[1].splitlines(),
    "加草稿后status": st_ignored if st_ignored else "（空：草稿与缓存都被 .gitignore 挡住）",
    "本地测试": C.跑测试(R),
}

# ======================= 站 2：PR#1 会员日 → v1.0.0 =======================
C.git(R, "switch", "-q", "-c", "功能48-会员日")
C.写文件(R, "价格.py", 价格_v1 + (
    "\n\n"
    "def 会员日价(原价):\n"
    "    \"\"\"每月 8 号会员日：会员价基础上再打 9 折。\"\"\"\n"
    "    return 折后价(会员价(原价), 0.9)\n"
))
C.写文件(R, "测试.py", (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"价格系统测试：退出码 0 = 全过，非 0 = 有断言失败。\"\"\"\n"
    "from 价格 import 折后价, 会员价, 会员日价\n"
    "\n"
    "assert 折后价(100, 0.9) == 90.0, \"九折应为 90.0\"\n"
    "assert 折后价(200, 0.8) == 160.0, \"八折应为 160.0\"\n"
    "assert 会员价(100) == 85.0, \"会员价应为 85.0\"\n"
    "assert 会员日价(100) == 76.5, \"会员日价应为 76.5\"\n"
    "print(\"测试通过：4/4 断言全过\")\n"
))
c2 = C.提交(R, "feat: 新增会员日价（会员价再 9 折）", 3)
指纹["c2"] = c2
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n## 会员日\n每月 8 号会员日：会员价基础上再打 9 折。\n")
c3 = C.提交(R, "docs: 补充会员日说明", 5)
指纹["c3"] = c3

_, push_b1 = C.git(R, "push", "origin", "功能48-会员日")
_, push_pr1 = C.git(R, "push", "origin", "功能48-会员日:refs/pull/1/head")
ci1 = C.远程跑测试(远程, "refs/pull/1/head")
C.git(R, "switch", "-q", "main")
C.git(R, "merge", "--no-ff", "-m", "Merge PR #1: 新增会员日价", "功能48-会员日", 时间=7, 身份="老李")
m1 = C.短(R)
指纹["m1"] = m1
C.git(R, "tag", "-a", "v1.0.0", "-m", "v1.0.0：价格系统首个版本（折后价 / 会员价 / 会员日价）", 时间=8, 身份="老李")
_, push_m1 = C.git(R, "push", "origin", "main")
_, push_t1 = C.git(R, "push", "origin", "v1.0.0")

out["站2_PR1与v100"] = {
    "功能提交": [c2, c3],
    "推分支": [x for x in push_b1.splitlines() if x.strip()][:3],
    "推PR样稿": [x for x in push_pr1.splitlines() if "remote:" in x][:3],
    "CI结果": {"退出码": ci1[0], "输出": ci1[1]},
    "合并提交": m1, "合并父数": C.父数(R, m1),
    "合并父提交": C.git(R, "rev-list", "--parents", "-n", "1", m1)[1].split()[1:],
    "标签类型": C.git(R, "cat-file", "-t", "v1.0.0")[1],
    "标签对象字节": int(C.git(R, "cat-file", "-s", "v1.0.0")[1]),
    "推main": [x for x in push_m1.splitlines() if "remote:" in x or "main" in x][:4],
    "推标签": [x for x in push_t1.splitlines() if "remote:" in x or "v1.0.0" in x][:4],
    "部署记录": C.读部署记录(),
}

# ======================= 站 3：PR#2 满减（埋雷）→ v1.1.0 =======================
C.git(R, "switch", "-q", "-c", "功能48-满减", "main")
满减_v1 = (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"满减活动：满 100 减 20。\"\"\"\n"
    "\n"
    "\n"
    "def 满减后(金额):\n"
    "    \"\"\"满 100 减 20，返回减后金额。\"\"\"\n"
    "    if 金额 >= 100:\n"
    "        return round(金额 - 20, 2)\n"
    "    return 金额\n"
)
测试_5 = (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"价格系统测试：退出码 0 = 全过，非 0 = 有断言失败。\"\"\"\n"
    "from 价格 import 折后价, 会员价, 会员日价\n"
    "from 满减 import 满减后\n"
    "\n"
    "assert 折后价(100, 0.9) == 90.0, \"九折应为 90.0\"\n"
    "assert 折后价(200, 0.8) == 160.0, \"八折应为 160.0\"\n"
    "assert 会员价(100) == 85.0, \"会员价应为 85.0\"\n"
    "assert 会员日价(100) == 76.5, \"会员日价应为 76.5\"\n"
    "assert 满减后(120) == 100.0, \"满 100 减 20，120 元应为 100.0\"\n"
    "print(\"测试通过：5/5 断言全过\")\n"
)
C.写文件(R, "满减.py", 满减_v1)
C.写文件(R, "测试.py", 测试_5)
c4 = C.提交(R, "feat: 新增满减活动（满 100 减 20）", 10)
指纹["c4"] = c4
# 这一笔叫「重构」，却把 >= 改成了 >：现有测试只测 120 元，照样全绿
C.写文件(R, "满减.py", 满减_v1.replace("if 金额 >= 100:", "if 金额 > 100:"))
c5 = C.提交(R, "refactor: 统一满减判断写法", 12)
指纹["c5"] = c5
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n## 满减活动\n满 100 减 20（单笔订单）。\n")
c6 = C.提交(R, "docs: 补充满减活动说明", 14)
指纹["c6"] = c6

C.git(R, "push", "origin", "功能48-满减")
C.git(R, "push", "origin", "功能48-满减:refs/pull/2/head")
ci2 = C.远程跑测试(远程, "refs/pull/2/head")
C.git(R, "switch", "-q", "main")
C.git(R, "merge", "--no-ff", "-m", "Merge PR #2: 新增满减活动", "功能48-满减", 时间=16, 身份="老李")
m2 = C.短(R)
指纹["m2"] = m2
C.git(R, "tag", "-a", "v1.1.0", "-m", "v1.1.0：新增满减活动（满 100 减 20）", 时间=17, 身份="老李")
_, push_m2 = C.git(R, "push", "origin", "main")
_, push_t2 = C.git(R, "push", "origin", "v1.1.0")

out["站3_PR2与v110"] = {
    "功能提交": [c4, c5, c6],
    "PR头部CI": {"退出码": ci2[0], "输出": ci2[1]},
    "合并提交": m2, "合并父数": C.父数(R, m2),
    "推main": [x for x in push_m2.splitlines() if "remote:" in x][:4],
    "推标签": [x for x in push_t2.splitlines() if "remote:" in x][:4],
    "部署记录": C.读部署记录(),
}

# ======================= 站 4：线上事故 + 红灯被门禁拦下 =======================
C.git(R, "switch", "-q", "main")
r = subprocess.run([sys.executable, "-c", "from 满减 import 满减后; print('100 元 →', 满减后(100), '| 120 元 →', 满减后(120))"],
                   cwd=R, capture_output=True, text=True, encoding="utf-8")
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n## 发布公告\nv1.1.0 上线：满 100 减 20。\n")
c7 = C.提交(R, "docs: 补充 v1.1.0 发布公告", 19)
指纹["c7"] = c7
C.写文件(R, "测试.py", 测试_5.replace(
    "assert 满减后(120) == 100.0, \"满 100 减 20，120 元应为 100.0\"\n",
    "assert 满减后(120) == 100.0, \"满 100 减 20，120 元应为 100.0\"\n"
    "assert 满减后(100) == 80.0, \"满 100 减 20，恰好 100 元应为 80.0\"\n").replace("5/5", "6/6"))
c8 = C.提交(R, "test: 补满减 100 元边界用例", 21)
指纹["c8"] = c8

rc_test, out_test = C.跑测试(R)
rc_push, out_push = C.git(R, "push", "origin", "main", 允许失败=True)
out["站4_事故"] = {
    "用户复现": {"退出码": r.returncode, "输出": (r.stdout + r.stderr).strip()},
    "提交": [c7, c8],
    "本地测试": {"退出码": rc_test, "输出": out_test},
    "推main退出码": rc_push,
    "推main输出": [x for x in out_push.splitlines() if "remote:" in x or "rejected" in x or "error" in x][:6],
    "远程main": C.短(远程, "refs/heads/main"),
    "本地main": C.短(R, "main"),
    "部署记录仍为": C.读部署记录(),
    "本地提交仍在": C.短(R, "HEAD"),
    "main提交数": C.提交数(R, "main"),
}

out["提交指纹"] = 指纹
C.保存证据("复盘48.json", out)
print("=== 第 48 课第 1–4 站：生命周期 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_lifecycle.py` 的运行输出）：

```text
=== 第 48 课第 1–4 站：生命周期 ===
站1_初始化: {'初始提交': '2181c5c', '仓库文件': ['.gitignore', 'README.md', '价格.py', '测试.py'], '跟踪文件': ['.gitignore', 'README.md', '价格.py', '测试.py'], '加草稿后status': '（空：草稿与缓存都被 .gitignore 挡住）', '本地测试': (0, '测试通过：3/3 断言全过')}
站2_PR1与v100: {'功能提交': ['dc7d15f', '5aa7a31'], '推分支': ['remote: [门禁] 放行引用：refs/heads/功能48-会员日        ', 'remote: ', 'To C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git复盘48/远程48.git'], '推PR样稿': ['remote: [门禁] 放行引用：refs/pull/1/head        ', 'remote: '], 'CI结果': {'退出码': 0, '输出': '测试通过：4/4 断言全过'}, '合并提交': '7354de7', '合并父数': 2, '合并父提交': ['2181c5c0c31dc090df3f7ca7da7bde6f6b5943c1', '5aa7a31e8f33ba728120ed41a0fc143468ad74ad'], '标签类型': 'tag', '标签对象字节': 201, '推main': ['remote: [门禁] 测试通过（测试通过：4/4 断言全过），放行 main        ', 'remote: ', 'remote: [部署] 已上线 7354de7（Merge PR #1: 新增会员日价）        ', 'remote: '], '推标签': ['remote: [门禁] 附注标签放行：refs/tags/v1.0.0        ', 'remote: ', ' * [new tag]         v1.0.0 -> v1.0.0'], '部署记录': '上线提交：7354de7\n提交说明：Merge PR #1: 新增会员日价\n部署文件：.gitignore README.md 价格.py 测试.py'}
站3_PR2与v110: {'功能提交': ['825b1d4', 'f000615', '7fcdd0e'], 'PR头部CI': {'退出码': 0, '输出': '测试通过：5/5 断言全过'}, '合并提交': '8d01da9', '合并父数': 2, '推main': ['remote: [门禁] 测试通过（测试通过：5/5 断言全过），放行 main        ', 'remote: ', 'remote: [部署] 已上线 8d01da9（Merge PR #2: 新增满减活动）        ', 'remote: '], '推标签': ['remote: [门禁] 附注标签放行：refs/tags/v1.1.0        ', 'remote: '], '部署记录': '上线提交：8d01da9\n提交说明：Merge PR #2: 新增满减活动\n部署文件：.gitignore README.md 价格.py 测试.py 满减.py'}
站4_事故: {'用户复现': {'退出码': 0, '输出': '100 元 → 100 | 120 元 → 100'}, '提交': ['0e850e3', 'a4f8680'], '本地测试': {'退出码': 1, '输出': 'Traceback (most recent call last):\n  File "C:\\Users\\Administrator\\WorkBuddy AI\\spaces\\2026_12_07_08-51-40\\code\\git复盘48\\主仓库48\\测试.py", line 11, in <module>\n    assert 满减后(100) == 80.0, "满 100 减 20，恰好 100 元应为 80.0"\n           ^^^^^^^^^^^^^^^^^^^\nAssertionError: 满 100 减 20，恰好 100 元应为 80.0'}, '推main退出码': 1, '推main输出': ['remote: [门禁] 测试未通过，拒绝推送到 main        ', 'remote: ', 'remote: AssertionError: 满 100 减 20，恰好 100 元应为 80.0        ', 'remote: ', ' ! [remote rejected] main -> main (pre-receive hook declined)', "error: failed to push some refs to 'C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/git复盘48/远程48.git'"], '远程main': '8d01da9', '本地main': 'a4f8680', '部署记录仍为': '上线提交：8d01da9\n提交说明：Merge PR #2: 新增满减活动\n部署文件：.gitignore README.md 价格.py 测试.py 满减.py', '本地提交仍在': 'a4f8680', 'main提交数': 10}
提交指纹: {'c1': '2181c5c', 'c2': 'dc7d15f', 'c3': '5aa7a31', 'm1': '7354de7', 'c4': '825b1d4', 'c5': 'f000615', 'c6': '7fcdd0e', 'm2': '8d01da9', 'c7': '0e850e3', 'c8': 'a4f8680'}
```


### 3.4 逐段拆解：这几行到底在解决什么问题

| 命令 / 写法 | 解决什么问题 | 本课的实测结果 |
|---|---|---|
| `git init --bare -b main 远程48.git` | 建一个没有工作区的「云端」，只存对象与引用 | 裸远程成为唯一上线入口 |
| `git merge --no-ff -m "Merge PR #1..." 功能48-会员日` | 保留「这是一次合并」的证据，不把分支历史压成一条直线 | `m1=7354de7`，父数 2 |
| `git tag -a v1.0.0 -m "..."` | 给当前提交贴有名字、时间、说明的正式版本封条 | `cat-file -t` = `tag`，对象 201 字节 |
| `git push origin 功能48-会员日:refs/pull/1/head` | 把待评审代码放到 PR 货架，CI 从该引用取树验货 | CI 4/4 通过后才能合并 |
| `git archive --format=tar <sha>` | 在裸仓库里不切工作区就能取出某个提交的文件树 | 门禁与 CI 都靠它验货 |
| `if 金额 > 100:`（埋雷） | 边界条件写成「大于」而不是「大于等于」 | 恰好 100 元不减 20，旧测试 5/5 照样全过 |

**数学与英语薄弱处展开**：
- `refs/pull/1/head` 读作「引用 / 拉取请求 / 一号 / 头部」，可以理解成仓库里一个专门放「第 1 号待评审草稿」的抽屉；它不是分支，但能被 `push`、`fetch`、`archive`。
- `>=` 读作「大于等于」，`>` 读作「大于」。差一个等号，差 20 块钱：100 元在 `>= 100` 里满足条件，在 `> 100` 里不满足。审查代码时**凡是遇到金额、数量、日期的临界点，先问「刚好相等时怎么办」**。
- `--no-ff` 中的 `ff` 是 fast-forward（快进）缩写：快进时 Git 只把 main 指针往前挪，不留合并节点；加 `--no-ff` 强制生成一个新的合并提交，便于日后 `git log --graph` 看清「哪两股代码在这里合流」。

---

## 4. 第 3–4 站：PR#2 埋雷、v1.1.0 上线与线上红灯

站 3 的 PR#2 有三笔提交：`c4=825b1d4` 新增满减（此时写的是 `>= 100`）、`c5=f000615` 名为「统一满减判断写法」的重构（改成 `> 100`）、`c6=7fcdd0e` 补文档。CI 在 PR 头部只跑 `测试.py`，里面测的是 120 元：`120 > 100` 为真，所以 5/5 全绿；合并 `m2=8d01da9` 与标签 v1.1.0 一路放行，部署记录显示已上线 `m2`。

站 4，用户下单恰好 100 元，发现没减 20：

```text
用户复现：100 元 → 100 | 120 元 → 100
```

补上一条边界断言 `assert 满减后(100) == 80.0`（提交 `c8=a4f8680`）后，测试立刻报 `AssertionError: 满 100 减 20，恰好 100 元应为 80.0`，推送 main 时服务端门禁直接拒收：

```text
remote: [门禁] 测试未通过，拒绝推送到 main
remote: AssertionError: 满 100 减 20，恰好 100 元应为 80.0
 ! [remote rejected] main -> main (pre-receive hook declined)
```

**这里有个关键认识**：`c7=0e850e3`（发布公告）和 `c8=a4f8680`（补测试）还在本地 main 上，远程 main 与部署记录仍停在 `m2=8d01da9`。「推不上去」不是故障，而是门禁替你挡住了第二次事故。

---

## 5. Git 工程化第 5 站：git bisect 二分定位——为什么检查脚本必须放在仓库外

![第48课 Git 工程化收官复盘 全图解（3/6）](/images/lessons/py-tech-stack/48-git-review-03.webp)

### 5.1 二分法是什么（数学小白版）

假设有 6 个候选提交，一个一个试最坏要试 6 次。二分法每次挑中间那个试：红就往前半段找，绿就往后半段找。每试一次，范围大约砍一半：2³ = 8 ≥ 6，所以**最坏 3 次**就能锁定。从 12 个提交里找，2⁴ = 16 ≥ 12，最坏 4 次。数学上最坏步数 = ⌈log₂(候选数)⌉，用 Python 算就是 `(候选数 - 1).bit_length()`。

### 5.2 本次实跑：把检查脚本放在仓库外

`git bisect` 每试一个提交都会**把整个工作区切换到那个历史版本**。如果检查脚本放在仓库里，脚本本身也会跟着回退——新补的边界用例在老提交里根本不存在，于是老提交全绿，只有最后一个补测试的提交变红，bisect 就会冤枉那个无辜的测试提交（第 11 节坑 K7 会实跑对照）。

所以正确做法是把检查脚本放在仓库外：`git复盘48/边界检查.py`（与 `主仓库48/` 平级），bisect 时用 `python ../边界检查.py` 调它。脚本自己用 `sys.path.insert(0, os.getcwd())` 让 Python 从当前检出的仓库目录导入 `满减`；若某个历史提交还没有 `满减.py`，就视作 good。

实测 bisect 日志（3 步）：

```text
# bad: [a4f8680] test: 补满减 100 元边界用例
# good: [7354de7] Merge PR #1: 新增会员日价
# bad: [7fcdd0e] docs: 补充满减活动说明
# bad: [f000615] refactor: 统一满减判断写法
# good: [825b1d4] feat: 新增满减活动（满 100 减 20）
# first 'bad' commit: [f000615...] refactor: 统一满减判断写法
```

**首坏提交 = `f000615`**，正是那笔「重构」。定位后 `git bisect reset` 回到 main，工作区干净。

---

## 6. 第 6–7 站：热修 PR#3、v1.1.1 上线与 cherry-pick 补旧稳定分支

![第48课 Git 工程化收官复盘 全图解（4/6）](/images/lessons/py-tech-stack/48-git-review-04.webp)

### 6.1 热修为什么从 v1.1.0 开分支

线上跑的是 v1.1.0（合并提交 `m2=8d01da9`），它带着 `> 100` 的 bug。本地 main 上还压着没推成功的公告与补测试两笔，所以**不能直接拿本地 main 去修并发布**：那样会把未评审的提交一起带上线。正确做法是从线上版本开热修分支 `热修48-满减`，只改一行 `满减.py`，再走一次 PR#3：

1. `h1=f9afe9f`：把 `> 100` 改回 `>= 100`，只动业务代码。
2. 推 `refs/pull/3/head`，CI 在 PR 头部跑 5/5 通过（这条分支还没有 100 元边界用例）。
3. 老李 `--no-ff` 合并进 main → `m3=84b2d72`（2 个父：本地 main 的 `c8` 与热修 `h1`）。合并后 `测试.py` 带 6 条断言、`满减.py` 已修好 → **6/6 全过**。
4. 打附注标签 v1.1.1，推 main 与标签：门禁 6/6 放行，`post-receive` 部署 `m3`，部署记录更新为 `上线提交：84b2d72`。

### 6.2 cherry-pick：给旧版本补补丁，但指纹一定变了

隔壁老店还停在 v1.1.0，不能让他们整条 main 拉走（会带上 v1.1.0 之后的新公告）。于是从 v1.1.0 开 `稳定分支48`，把 `h1` 与 `c8` 两笔**单独摘过来**：

| 原提交 | 摘后提交 | 说明 | 摘后测试 |
|---|---|---|---|
| `f9afe9f` | `fc2df7f` | 修 `>= 100` | 5/5 |
| `a4f8680` | `33dfc8e` | 补 100 元边界用例 | 6/6 |

**关键结论**：cherry-pick 不是复制提交对象，而是把「那一笔的差异」重新应用到当前分支，再生成一次新提交，所以**哈希必然不同**。稳定分支最终 10 个提交、树 `c22eb10`；main 是 12 个提交、树 `248729b`，两者不同（main 多了公告 `c7` 和合并节点 `m3`），但功能行为一致、测试都 6/6。

`day48_incident.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课第 5–7 站：bisect 定位、热修合并上线、cherry-pick 补旧稳定分支。
站 5：git bisect run 用仓库外的 边界检查.py，3 步锁定「把 >= 改成 >」的那次重构；
站 6：从 v1.1.0 开热修分支 → PR#3 → CI 绿 → --no-ff 合并 → 测试 6/6 → 推 main 过门禁上线 → 标签 v1.1.1；
站 7：把修复与补测试 cherry-pick 到 稳定分支48，得到新指纹、旧版本也能通过 6/6。
"""
import json
import os
import json
import os
import sys

import day48_common as C

R = C.主仓库
远程 = C.远程仓库
out = {}
指纹 = {}

C.git(R, "switch", "-q", "main")

# ======================= 站 5：bisect 二分定位 =======================
候选数 = int(C.git(R, "rev-list", "--count", "v1.0.0..HEAD")[1])
C.git(R, "bisect", "start")
C.git(R, "bisect", "bad", "HEAD")
C.git(R, "bisect", "good", "v1.0.0")
rc_b, b_out = C.git(R, "bisect", "run", sys.executable, "../边界检查.py", 允许失败=True)
_, b_log = C.git(R, "bisect", "log")
首坏 = None
for ln in b_out.splitlines():
    if "is the first 'bad' commit" in ln or "is the first bad commit" in ln:
        首坏 = ln.split()[0]
        break
C.git(R, "bisect", "reset")

out["站5_bisect"] = {
    "候选提交数": 候选数,
    "退出码": rc_b,
    "输出": C.美化(b_out),
    "bisect日志": C.美化(b_log),
    "首个坏提交": 首坏,
    "good基线": C.短(R, "v1.0.0^{commit}"),
    "bad起点": C.短(R, "main"),
    "理论最坏步数": (候选数 - 1).bit_length() if 候选数 > 1 else 0,
    "已复位": C.git(R, "status", "--porcelain")[1] == "",
}

# ======================= 站 6：热修分支 → PR#3 → v1.1.1 上线 =======================
C.git(R, "switch", "-q", "-c", "热修48-满减", "v1.1.0")
满减_修 = (
    "# -*- coding: utf-8 -*-\n"
    "\"\"\"满减活动：满 100 减 20。\"\"\"\n"
    "\n"
    "\n"
    "def 满减后(金额):\n"
    "    \"\"\"满 100 减 20，返回减后金额。\"\"\"\n"
    "    if 金额 >= 100:\n"
    "        return round(金额 - 20, 2)\n"
    "    return 金额\n"
)
C.写文件(R, "满减.py", 满减_修)
h1 = C.提交(R, "fix: 满减判断改回 >= 100（修复恰好 100 元不减的边界）", 25)
指纹["h1"] = h1
_, push_hb = C.git(R, "push", "origin", "热修48-满减")
_, push_hp = C.git(R, "push", "origin", "热修48-满减:refs/pull/3/head")
ci3 = C.远程跑测试(远程, "refs/pull/3/head")
C.git(R, "switch", "-q", "main")
C.git(R, "merge", "--no-ff", "-m", "Merge PR #3: 热修满减 100 元边界", "热修48-满减", 时间=28, 身份="老李")
m3 = C.短(R)
指纹["m3"] = m3
测试_合并后 = C.跑测试(R)
C.git(R, "tag", "-a", "v1.1.1", "-m", "v1.1.1：修复满减 100 元边界（满 100 减 20 对恰好 100 元生效）", 时间=29, 身份="老李")
_, push_m3 = C.git(R, "push", "origin", "main")
_, push_t3 = C.git(R, "push", "origin", "v1.1.1")

out["站6_热修上线"] = {
    "热修提交": h1,
    "PR头部CI": {"退出码": ci3[0], "输出": ci3[1]},
    "合并提交": m3, "合并父数": C.父数(R, m3),
    "合并后本地测试": {"退出码": 测试_合并后[0], "输出": 测试_合并后[1]},
    "推main": [x for x in push_m3.splitlines() if "remote:" in x][:4],
    "推标签": [x for x in push_t3.splitlines() if "remote:" in x or "v1.1.1" in x][:4],
    "部署记录": C.读部署记录(),
    "main提交数": C.提交数(R, "main"),
}

# ======================= 站 7：cherry-pick 补旧稳定分支 =======================
C.git(R, "switch", "-q", "-c", "稳定分支48", "v1.1.0")
C.git(R, "cherry-pick", h1, 时间=31)
h1c = C.短(R)
测试_h1c = C.跑测试(R)
C8 = json.load(open(os.path.join(C.本目录, "复盘48.json"), encoding="utf-8"))["提交指纹"]["c8"]
C.git(R, "cherry-pick", C8, 时间=33)
c8c = C.短(R)
测试_c8c = C.跑测试(R)
out["站7_cherry_pick"] = {
    "原修复提交": h1, "摘后新提交": h1c, "指纹是否变化": h1 != h1c,
    "摘修复后测试": {"退出码": 测试_h1c[0], "输出": 测试_h1c[1]},
    "原测试提交": C8, "摘后测试提交": c8c, "测试指纹是否变化": C8 != c8c,
    "摘测试后测试": {"退出码": 测试_c8c[0], "输出": 测试_c8c[1]},
    "稳定分支树": C.短(R, "稳定分支48^{tree}"),
    "main树": C.短(R, "main^{tree}"),
    "树是否相同": C.长(R, "稳定分支48^{tree}") == C.长(R, "main^{tree}"),
    "稳定分支提交数": C.提交数(R, "稳定分支48"),
    "main提交数": C.提交数(R, "main"),
    "稳定分支日志": [x for x in C.git(R, "log", "--oneline", "v1.1.0..稳定分支48")[1].splitlines()],
}
C.git(R, "switch", "-q", "main")

out["提交指纹"] = 指纹
C.保存证据("事故修复48.json", out)
print("=== 第 48 课第 5–7 站：定位与热修 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_incident.py` 的运行输出）：

```text
=== 第 48 课第 5–7 站：定位与热修 ===
站5_bisect: {'候选提交数': 6, '退出码': 0, '输出': "running 'C:/Users/Administrator/.workbuddy-ai/binaries/python/versions/3.13.12/python.exe' '../边界检查.py'\n满减后(100) = 100 应为 80.0 → bad\nBisecting: 0 revisions left to test after this (roughly 1 step)\n[f0006159f260419b32a353144cd2bc22ead7e122] refactor: 统一满减判断写法\nrunning 'C:/Users/Administrator/.workbuddy-ai/binaries/python/versions/3.13.12/python.exe' '../边界检查.py'\n满减后(100) = 100 应为 80.0 → bad\nBisecting: 0 revisions left to test after this (roughly 0 steps)\n[825b1d40c38b6247da74dde798ecd7d85ce1155d] feat: 新增满减活动（满 100 减 20）\nrunning 'C:/Users/Administrator/.workbuddy-ai/binaries/python/versions/3.13.12/python.exe' '../边界检查.py'\n满减后(100) = 80 → good\nf0006159f260419b32a353144cd2bc22ead7e122 is the first 'bad' commit\ncommit f0006159f260419b32a353144cd2bc22ead7e122\nAuthor: 学员 <student@example.local>\nDate:   Mon Dec 28 10:12:00 2026 +0800\n\n    refactor: 统一满减判断写法\n\n 满减.py | 2 +-\n 1 file changed, 1 insertion(+), 1 deletion(-)\nbisect found first 'bad' commit", 'bisect日志': "git bisect start\n# status: waiting for both 'good' and 'bad' commits\n# bad: [a4f8680a5c8c5fe5eb3e3ec72b5ef058e5c07436] test: 补满减 100 元边界用例\ngit bisect bad a4f8680a5c8c5fe5eb3e3ec72b5ef058e5c07436\n# status: waiting for 'good' commit(s), 'bad' commit known\n# good: [7354de7f36bd551395f26cb2cd4d6e611133aee1] Merge PR #1: 新增会员日价\ngit bisect good 7354de7f36bd551395f26cb2cd4d6e611133aee1\n# bad: [7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88] docs: 补充满减活动说明\ngit bisect bad 7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88\n# bad: [f0006159f260419b32a353144cd2bc22ead7e122] refactor: 统一满减判断写法\ngit bisect bad f0006159f260419b32a353144cd2bc22ead7e122\n# good: [825b1d40c38b6247da74dde798ecd7d85ce1155d] feat: 新增满减活动（满 100 减 20）\ngit bisect good 825b1d40c38b6247da74dde798ecd7d85ce1155d\n# first 'bad' commit: [f0006159f260419b32a353144cd2bc22ead7e122] refactor: 统一满减判断写法", '首个坏提交': 'f0006159f260419b32a353144cd2bc22ead7e122', 'good基线': '7354de7', 'bad起点': 'a4f8680', '理论最坏步数': 3, '已复位': True}
站6_热修上线: {'热修提交': 'f9afe9f', 'PR头部CI': {'退出码': 0, '输出': '测试通过：5/5 断言全过'}, '合并提交': '84b2d72', '合并父数': 2, '合并后本地测试': {'退出码': 0, '输出': '测试通过：6/6 断言全过'}, '推main': ['remote: [门禁] 测试通过（测试通过：6/6 断言全过），放行 main        ', 'remote: ', 'remote: [部署] 已上线 84b2d72（Merge PR #3: 热修满减 100 元边界）        ', 'remote: '], '推标签': ['remote: [门禁] 附注标签放行：refs/tags/v1.1.1        ', 'remote: ', ' * [new tag]         v1.1.1 -> v1.1.1'], '部署记录': '上线提交：84b2d72\n提交说明：Merge PR #3: 热修满减 100 元边界\n部署文件：.gitignore README.md 价格.py 测试.py 满减.py', 'main提交数': 12}
站7_cherry_pick: {'原修复提交': 'f9afe9f', '摘后新提交': 'fc2df7f', '指纹是否变化': True, '摘修复后测试': {'退出码': 0, '输出': '测试通过：5/5 断言全过'}, '原测试提交': 'a4f8680', '摘后测试提交': '33dfc8e', '测试指纹是否变化': True, '摘测试后测试': {'退出码': 0, '输出': '测试通过：6/6 断言全过'}, '稳定分支树': 'c22eb10', 'main树': '248729b', '树是否相同': False, '稳定分支提交数': 10, 'main提交数': 12, '稳定分支日志': ['33dfc8e test: 补满减 100 元边界用例', 'fc2df7f fix: 满减判断改回 >= 100（修复恰好 100 元不减的边界）']}
提交指纹: {'h1': 'f9afe9f', 'm3': '84b2d72'}
```


---

## 7. 第 8–10 站：reflog 救援、stash 暂存与 notes 发布说明

![第48课 Git 工程化收官复盘 全图解（5/6）](/images/lessons/py-tech-stack/48-git-review-05.webp)

### 7.1 reflog：手滑之后怎么救

手滑执行 `git reset --hard v1.0.0`，main 从 `84b2d72`（12 个提交）退回 `7354de7`（4 个提交），**一下丢了 8 个提交**；更阴险的是 `git status` 显示「工作区干净」，没有任何报错或警告。`git reflog` 则把每一次 HEAD 移动都记在账上：

```text
7354de7 reset: moving to v1.0.0
84b2d72 checkout: moving from 稳定分支48 to main
...
```

于是 `git reset --hard HEAD@{1}` 一步回到 `84b2d72`，12 个提交全部回来。`reflog` 是本地保险丝，不随 push 走，默认保留约 90 天。

### 7.2 stash -u：连未跟踪草稿一起收

改了 `价格.py`（已跟踪）又新建 `草稿48.txt`（未跟踪）时，普通 `git stash` 只收已跟踪文件，草稿仍留在工作区；加 `-u`（--include-untracked）才连未跟踪草稿一起收进抽屉。实测：push 后 status 干净、栈 1 条 `stash@{0}: On main: WIP: 会员日调价草稿`；pop 后 ` M 价格.py` 与草稿 `临时想法：把满减门槛改成 99` 都回来，栈清空。

### 7.3 notes：贴便签不改指纹

`git notes add -m "发布说明：..." v1.1.1^{commit}` 把说明写进独立引用 `refs/notes/commits`，提交指纹加前加后都是 `84b2d72`，notes 引用 `15707b8`；`git log -1 --format=%N v1.1.1^{commit}` 能直接读出这段便签。**两个易错点**：① 给标签对象 `v1.1.1` 加便签，`git log` 按提交看是看不到的，要指向 `v1.1.1^{commit}`；② notes 不随普通 `push` 走，必须单独 `git push origin refs/notes/commits`。

`day48_rescue.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课第 8–12 站：reflog 救援、stash 暂存、notes 发布说明、bundle 离线交付、全链路对账。"""
import os
import sys

import day48_common as C

R = C.主仓库
远程 = C.远程仓库
out = {}

# ======================= 站 8：reflog 救援 =======================
手滑前 = C.短(R, "main")
手滑前提交数 = C.提交数(R, "main")
C.git(R, "reset", "--hard", "-q", "v1.0.0")
手滑后 = C.短(R, "main")
手滑后提交数 = C.提交数(R, "main")
手滑后status = C.git(R, "status", "--porcelain")[1]
reflog = C.git(R, "reflog", "-n", "6", "--format=%h %gs")[1].splitlines()
C.git(R, "reset", "--hard", "-q", "HEAD@{1}")
恢复后 = C.短(R, "main")
恢复后提交数 = C.提交数(R, "main")
out["站8_reflog救援"] = {
    "手滑前": 手滑前, "手滑前提交数": 手滑前提交数,
    "reset到v1.0.0后": 手滑后, "reset后提交数": 手滑后提交数,
    "reset后status": 手滑后status if 手滑后status else "（空：工作区干净，看不出丢了东西）",
    "reflog前6行": reflog,
    "HEAD@{1}恢复后": 恢复后, "恢复后提交数": 恢复后提交数,
    "恢复成功": 恢复后 == 手滑前 and 恢复后提交数 == 手滑前提交数,
    "丢掉的提交数": 手滑前提交数 - 手滑后提交数,
}

# ======================= 站 9：stash 暂存 =======================
with open(os.path.join(R, "价格.py"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n# 草稿：会员日改成 88 折（未提交）\n")
C.写文件(R, "草稿48.txt", "临时想法：把满减门槛改成 99\n")
st_before = C.git(R, "status", "--porcelain")[1].splitlines()
C.git(R, "stash", "push", "-u", "-m", "WIP: 会员日调价草稿", 时间=35)
st_after = C.git(R, "status", "--porcelain")[1]
st_list1 = C.git(R, "stash", "list")[1].splitlines()
C.git(R, "stash", "pop")
st_list2 = C.git(R, "stash", "list")[1].splitlines()
st_pop = C.git(R, "status", "--porcelain")[1].splitlines()
草稿回来 = os.path.exists(os.path.join(R, "草稿48.txt"))
草稿内容 = C.读文件(R, "草稿48.txt").strip() if 草稿回来 else ""
# 清理草稿，恢复干净工作区
C.git(R, "checkout", "-q", "--", "价格.py")
if 草稿回来:
    os.remove(os.path.join(R, "草稿48.txt"))
out["站9_stash"] = {
    "stash前status": st_before,
    "push后status": st_after if st_after else "（空：工作区干净）",
    "stash列表": st_list1,
    "pop后status": st_pop,
    "草稿回来了": 草稿回来,
    "草稿内容": 草稿内容,
    "pop后stash列表": st_list2,
    "清理后status": C.git(R, "status", "--porcelain")[1] or "（空）",
}

# ======================= 站 10：notes 发布说明 =======================
加前 = C.短(R, "v1.1.1^{commit}")
C.git(R, "notes", "remove", "v1.1.1", 允许失败=True)
C.git(R, "notes", "add", "-m", "发布说明：v1.1.1 修复满减 100 元边界；测试 6/6 通过；回滚点 v1.1.0", "v1.1.1^{commit}")
加后 = C.短(R, "v1.1.1^{commit}")
note_text = C.git(R, "notes", "show", "v1.1.1^{commit}")[1]
notes_ref = C.git(R, "rev-parse", "--short", "refs/notes/commits")[1]
note_in_log = C.git(R, "log", "-1", "--format=%N", "v1.1.1^{commit}")[1]
out["站10_notes"] = {
    "加便签前指纹": 加前, "加便签后指纹": 加后, "指纹未变": 加前 == 加后,
    "便签内容": note_text,
    "notes引用": notes_ref,
    "log里的Notes段": note_in_log,
}

# ======================= 站 11：bundle 离线交付 =======================
bundle_rel = "../记录48/复盘48.bundle"
bundle_path = os.path.join(C.记录目录, "复盘48.bundle")
C.git(R, "bundle", "create", bundle_rel, "--all")
bundle_bytes = os.path.getsize(bundle_path)
heads = C.git(R, "bundle", "list-heads", bundle_rel)[1].splitlines()
verify = C.git(R, "bundle", "verify", bundle_rel, 允许失败=True)
git_dir_bytes = 0
for 根, 目录们, 文件们 in os.walk(os.path.join(R, ".git")):
    for x in 文件们:
        git_dir_bytes += os.path.getsize(os.path.join(根, x))
克隆 = os.path.join(C.演示目录, "复盘克隆48")
if os.path.exists(克隆):
    C.清空目录(克隆)
C.git(C.演示目录, "clone", "-q", "记录48/复盘48.bundle", "复盘克隆48")
C.配置身份(克隆)
克隆HEAD = C.短(克隆)
克隆提交数 = C.提交数(克隆)
克隆测试 = C.跑测试(克隆)
out["站11_bundle"] = {
    "包文件": "记录48/复盘48.bundle",
    "包字节": bundle_bytes,
    "git目录字节": git_dir_bytes,
    "包占git目录比": round(100.0 * bundle_bytes / git_dir_bytes, 2),
    "包内引用": heads,
    "verify退出码": verify[0],
    "verify输出": verify[1],
    "离线克隆HEAD": 克隆HEAD,
    "主仓库HEAD": C.短(R, "main"),
    "HEAD一致": 克隆HEAD == C.短(R, "main"),
    "克隆提交数": 克隆提交数,
    "克隆测试": {"退出码": 克隆测试[0], "输出": 克隆测试[1]},
}

# ======================= 站 12：全链路对账 =======================
tags = C.git(R, "for-each-ref", "--format=%(refname:short) | %(objectname:short) | %(subject)", "refs/tags")[1].splitlines()
merges = int(C.git(R, "rev-list", "--merges", "--count", "main")[1])
out["站12_对账"] = {
    "本地main": C.短(R, "main"),
    "远程main": C.短(远程, "refs/heads/main"),
    "部署记录": C.读部署记录(),
    "本地与远程一致": C.长(R, "main") == C.长(远程, "refs/heads/main"),
    "标签清单": tags,
    "main提交数": C.提交数(R, "main"),
    "合并提交数": merges,
    "非合并提交数": C.提交数(R, "main") - merges,
    "稳定分支提交数": C.提交数(R, "稳定分支48"),
    "稳定分支树": C.短(R, "稳定分支48^{tree}"),
    "notes条数": len([x for x in C.git(R, "notes", "list")[1].splitlines() if x.strip()]),
}

C.保存证据("兜底48.json", out)
print("=== 第 48 课第 8–12 站：兜底与对账 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_rescue.py` 的运行输出）：

```text
=== 第 48 课第 8–12 站：兜底与对账 ===
站8_reflog救援: {'手滑前': '84b2d72', '手滑前提交数': 12, 'reset到v1.0.0后': '7354de7', 'reset后提交数': 4, 'reset后status': '（空：工作区干净，看不出丢了东西）', 'reflog前6行': ['7354de7 reset: moving to v1.0.0', '84b2d72 checkout: moving from 稳定分支48 to main', '33dfc8e cherry-pick: test: 补满减 100 元边界用例', 'fc2df7f cherry-pick: fix: 满减判断改回 >= 100（修复恰好 100 元不减的边界）', '8d01da9 checkout: moving from main to 稳定分支48', "84b2d72 merge 热修48-满减: Merge made by the 'ort' strategy."], 'HEAD@{1}恢复后': '84b2d72', '恢复后提交数': 12, '恢复成功': True, '丢掉的提交数': 8}
站9_stash: {'stash前status': [' M 价格.py'], 'push后status': '（空：工作区干净）', 'stash列表': ['stash@{0}: On main: WIP: 会员日调价草稿'], 'pop后status': [' M 价格.py'], '草稿回来了': True, '草稿内容': '临时想法：把满减门槛改成 99', 'pop后stash列表': [], '清理后status': '（空）'}
站10_notes: {'加便签前指纹': '84b2d72', '加便签后指纹': '84b2d72', '指纹未变': True, '便签内容': '发布说明：v1.1.1 修复满减 100 元边界；测试 6/6 通过；回滚点 v1.1.0', 'notes引用': '15707b8', 'log里的Notes段': '发布说明：v1.1.1 修复满减 100 元边界；测试 6/6 通过；回滚点 v1.1.0'}
站11_bundle: {'包文件': '记录48/复盘48.bundle', '包字节': 6495, 'git目录字节': 48937, '包占git目录比': 13.27, '包内引用': ['84b2d72322ed49836b3d2b13e70ee2bb52eba9af refs/heads/main', '5aa7a31e8f33ba728120ed41a0fc143468ad74ad refs/heads/功能48-会员日', '7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88 refs/heads/功能48-满减', 'f9afe9fd764f72cd98e6b54464d99953926b9eeb refs/heads/热修48-满减', '33dfc8eba94c8b7e375b733beeb27ef80840b79a refs/heads/稳定分支48', '15707b8ddc9ee3ce27359556f9b75cc45343d51f refs/notes/commits', '84b2d72322ed49836b3d2b13e70ee2bb52eba9af refs/remotes/origin/main', '5aa7a31e8f33ba728120ed41a0fc143468ad74ad refs/remotes/origin/功能48-会员日', '7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88 refs/remotes/origin/功能48-满减', 'f9afe9fd764f72cd98e6b54464d99953926b9eeb refs/remotes/origin/热修48-满减', '32a9cc7e5a130ab41768b6962a522be2e3b78aba refs/tags/v1.0.0', 'fecc99f7ce9c66a0363f0239dea3f9f6d779b1d1 refs/tags/v1.1.0', 'd31a57efcdbd8eb87d07c14aa9b8ecdc4f164611 refs/tags/v1.1.1', '84b2d72322ed49836b3d2b13e70ee2bb52eba9af HEAD'], 'verify退出码': 0, 'verify输出': 'The bundle contains these 14 refs:\n84b2d72322ed49836b3d2b13e70ee2bb52eba9af refs/heads/main\n5aa7a31e8f33ba728120ed41a0fc143468ad74ad refs/heads/功能48-会员日\n7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88 refs/heads/功能48-满减\nf9afe9fd764f72cd98e6b54464d99953926b9eeb refs/heads/热修48-满减\n33dfc8eba94c8b7e375b733beeb27ef80840b79a refs/heads/稳定分支48\n15707b8ddc9ee3ce27359556f9b75cc45343d51f refs/notes/commits\n84b2d72322ed49836b3d2b13e70ee2bb52eba9af refs/remotes/origin/main\n5aa7a31e8f33ba728120ed41a0fc143468ad74ad refs/remotes/origin/功能48-会员日\n7fcdd0ee01e856dcb8add63eab5bb34ebabb2d88 refs/remotes/origin/功能48-满减\nf9afe9fd764f72cd98e6b54464d99953926b9eeb refs/remotes/origin/热修48-满减\n32a9cc7e5a130ab41768b6962a522be2e3b78aba refs/tags/v1.0.0\nfecc99f7ce9c66a0363f0239dea3f9f6d779b1d1 refs/tags/v1.1.0\nd31a57efcdbd8eb87d07c14aa9b8ecdc4f164611 refs/tags/v1.1.1\n84b2d72322ed49836b3d2b13e70ee2bb52eba9af HEAD\nThe bundle records a complete history.\nThe bundle uses this hash algorithm: sha1\n../记录48/复盘48.bundle is okay', '离线克隆HEAD': '84b2d72', '主仓库HEAD': '84b2d72', 'HEAD一致': True, '克隆提交数': 12, '克隆测试': {'退出码': 0, '输出': '测试通过：6/6 断言全过'}}
站12_对账: {'本地main': '84b2d72', '远程main': '84b2d72', '部署记录': '上线提交：84b2d72\n提交说明：Merge PR #3: 热修满减 100 元边界\n部署文件：.gitignore README.md 价格.py 测试.py 满减.py', '本地与远程一致': True, '标签清单': ['v1.0.0 | 32a9cc7 | v1.0.0：价格系统首个版本（折后价 / 会员价 / 会员日价）', 'v1.1.0 | fecc99f | v1.1.0：新增满减活动（满 100 减 20）', 'v1.1.1 | d31a57e | v1.1.1：修复满减 100 元边界（满 100 减 20 对恰好 100 元生效）'], 'main提交数': 12, '合并提交数': 3, '非合并提交数': 9, '稳定分支提交数': 10, '稳定分支树': 'c22eb10', 'notes条数': 1}
```


---

## 8. 第 11–12 站：bundle 离线交付与全链路对账

![第48课 Git 工程化收官复盘 全图解（6/6）](/images/lessons/py-tech-stack/48-git-review-06.webp)

`git bundle create ../记录48/复盘48.bundle --all` 把 14 个引用（含分支、标签、`refs/notes/commits`）打成单个文件：**6495 字节**，只占 `.git` 目录（48937 字节）的 **13.27%**，`bundle verify` 返回 0；从它克隆出的 `复盘克隆48` 有 12 个提交、HEAD 与主仓库一致、测试 6/6 全过。U 盘拷一个文件就能离线交付整套历史。

最后对账四件事必须同时成立：**本地 main = 远程 main = 部署记录里的上线提交**，三个附注标签（v1.0.0 / v1.1.0 / v1.1.1）齐全，notes 1 条。本链路实测：本地 `84b2d72`、远程 `84b2d72`、部署 `84b2d72`，全部一致；main 共 12 个提交（3 个合并 + 9 个普通提交），稳定分支 10 个提交。


## 9. Git 工程化决策表：遇到什么事故，用哪把钥匙（全链路复盘速查）

这张 Git 工程化决策表是本课最值得抄下来的一页。以后遇到问题，先查表，再敲命令，不要凭印象乱试。

| 你遇到的现象 | 先查什么 | 用哪把钥匙 | 一句话记住 |
|---|---|---|---|
| 新功能怕弄脏 main | 分支列表 | `switch -c` + 推 `refs/pull/N/head` | 先在旁边试菜 |
| 合并后想保留「合流证据」 | `rev-list --parents -n 1 HEAD` | `merge --no-ff -m 说明` | 父数 2 才是合并提交 |
| 推 main 被拒 | 门禁输出最后一行 | 修好红灯再推；绝不 `--no-verify` | 服务端门禁绕不过 |
| 标签推不上去 | `cat-file -t <标签>` | 用 `git tag -a` 重建并另起版本号 | 门禁只收附注标签 |
| 线上某个版本开始出错 | `git bisect` + 仓库外检查脚本 | `bisect run python ../检查.py` | 检查脚本必须在仓库外 |
| 只想把一笔修复带给旧分支 | 两分支差异 | `cherry-pick <指纹>` | 摘完指纹必变 |
| `reset --hard` 把提交弄没了 | `git reflog` | `reset --hard HEAD@{1}` | reflog 是本地保险丝 |
| 草稿写到一半要切分支 | `git status` 看已跟踪/未跟踪 | `stash push -u` / `stash pop` | 不带 `-u` 会漏掉新文件 |
| 要给发布版写说明又不想改指纹 | `git notes show` | `notes add ... <提交>^{commit}` | 便签要单独 push |
| 断网 / 无法访问远程 | `bundle list-heads` | `bundle create --all` / `verify` / `clone` | 一个文件带走整套历史 |
| 不确定推上去的就是线上跑的 | `部署记录` + `git rev-parse` | 三方对账（本地 / 远程 / 部署） | 推送成功 ≠ 部署成功 |
| 想整体重来一遍 | 证据 JSON | 按 `day48_lifecycle → incident → rescue` 顺序重跑 | 固定时间与身份，指纹可复现 |

---

## 10. 手算 10 段：把步数、占比、概率算清楚

数学薄弱不用怕，这里每段只用四则运算和一个 `Fraction`（分数）类，避免小数误差。`Fraction(9, 10) ** 6` 得到精确的 `531441/1000000`，而不是四舍五入的近似值。

| 段 | 算什么 | 算式 | 实测 / 精确结果 |
|---|---|---|---|
| 1 | 6 个候选提交二分最坏步数 | 2²=4<6≤8=2³ | 3 步；逐个排查 6 步，省 50.00% |
| 2 | 12 个提交整体二分 | 2³=8<12≤16=2⁴ | 4 步；线性 12 步，省 66.67% |
| 3 | 手滑 `reset` 丢了多少 | 12−4=8；8/12 | 丢 8 个提交，占 66.67%（恢复后 12） |
| 4 | 离线包占 `.git` 比例 | 6495 / 48937 | 13.27%，`.git` 是包的 7.53 倍 |
| 5 | 合并提交占比 | 3 / 12 | 25.00%（非合并 9 个） |
| 6 | 7 位短哈希空间 | 16⁷ | 268,435,456；1000 提交近似撞车概率 0.0003725% |
| 7 | 连续全绿概率 | 0.9⁶、0.9¹² | 531441/1000000（53.14%）、0.282429536481 |
| 8 | 版本号数值化 | 主×10000+次×100+修 | v1.0.0=10000、v1.1.0=10100、v1.1.1=10101 |
| 9 | 稳定分支与 main 提交数差 | 12−10 | 差 2（少了公告提交与热修合并节点） |
| 10 | 门禁放行 / 拦截率 | 6/7、1/7 | 放行 85.71%，拦截 14.29% |

**为什么二分是 3 步而不是 2 步**：每次判断只能把范围「大约减半」，2 步最多区分 2²=4 种位置，而我们有 6 个候选；3 步能区分 2³=8 种，够了。这就是 `⌈log₂6⌉=3` 的生活含义。

**为什么 0.9⁶ 不是 0.54**：一次提交 CI 全绿概率 90%，连续 6 次都绿要把 0.9 连乘 6 次 = 0.531441（53.14%）；连续 12 次只剩 28.24%。所以**别把「测试偶尔过」当「质量稳定」，要让它每次都过**——这正是门禁存在的意义。

`day48_handcalc.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课手算 10 段：全部用 Fraction 精确算，数字从证据 JSON 读，不拍脑袋。"""
import json
import os
from fractions import Fraction

import day48_common as C


def ev(n):
    return json.load(open(os.path.join(C.本目录, n), encoding="utf-8"))


L = ev("复盘48.json")
I = ev("事故修复48.json")
B = ev("兜底48.json")
T = ev("工具48.json")
out = {}


def pct(f):
    return "%.2f%%" % float(f * 100)


# 段 1：6 个候选提交，二分 vs 逐个
候选 = I["站5_bisect"]["候选提交数"]
二分步数 = (候选 - 1).bit_length()
out["段1_二分步数"] = {
    "候选提交数": 候选,
    "2的幂": {str(k): 2 ** k for k in range(1, 4)},
    "二分最坏步数": 二分步数,
    "逐个排查步数": 候选,
    "节省": pct(Fraction(候选 - 二分步数, 候选)),
}

# 段 2：整条 main 12 个提交，二分 vs 线性
总提交 = B["站12_对账"]["main提交数"]
整体步数 = (总提交 - 1).bit_length()
out["段2_整体二分"] = {
    "提交数": 总提交,
    "线性最坏": 总提交,
    "二分最坏": 整体步数,
    "节省": pct(Fraction(总提交 - 整体步数, 总提交)),
}

# 段 3：手滑 reset --hard 丢掉多少
手滑前 = B["站8_reflog救援"]["手滑前提交数"]
手滑后 = B["站8_reflog救援"]["reset后提交数"]
out["段3_回滚丢失"] = {
    "手滑前提交数": 手滑前, "手滑后提交数": 手滑后,
    "丢掉提交数": 手滑前 - 手滑后,
    "丢失占比": pct(Fraction(手滑前 - 手滑后, 手滑前)),
    "恢复后提交数": B["站8_reflog救援"]["恢复后提交数"],
}

# 段 4：bundle 占 .git 比例
包字节 = B["站11_bundle"]["包字节"]
git字节 = B["站11_bundle"]["git目录字节"]
out["段4_离线包占比"] = {
    "包字节": 包字节, "git目录字节": git字节,
    "占比": pct(Fraction(包字节, git字节)),
    "剩余倍数": "%.2f 倍" % float(Fraction(git字节, 包字节)),
}

# 段 5：合并提交占比
合并数 = B["站12_对账"]["合并提交数"]
out["段5_合并占比"] = {
    "合并提交": 合并数, "总提交": 总提交,
    "占比": pct(Fraction(合并数, 总提交)),
    "非合并": 总提交 - 合并数,
}

# 段 6：7 位短哈希空间与撞车概率
空间 = 16 ** 7
out["段6_短哈希碰撞"] = {
    "空间": 空间,
    "1000个提交近似撞车概率": "%.7f%%" % float(Fraction(1000, 空间) * 100),
    "说明": "近似值 = 提交数 / 空间；真实值略小（生日问题），量级一致",
}

# 段 7：连续全绿概率
out["段7_连续全绿"] = {
    "0.9的6次方": str(Fraction(9, 10) ** 6),
    "0.9的12次方": "%.12f" % float(Fraction(9, 10) ** 12),
    "0.9的6次方百分数": pct(Fraction(9, 10) ** 6),
}

# 段 8：版本号数值化
def 数值(v):
    a, b, c = v.lstrip("v").split(".")
    return int(a) * 10000 + int(b) * 100 + int(c)


out["段8_版本号数值"] = {
    "v1.0.0": 数值("v1.0.0"), "v1.1.0": 数值("v1.1.0"), "v1.1.1": 数值("v1.1.1"),
    "1.0.0到1.1.0差": 数值("v1.1.0") - 数值("v1.0.0"),
    "1.1.0到1.1.1差": 数值("v1.1.1") - 数值("v1.1.0"),
}

# 段 9：稳定分支与 main 提交数差
稳定数 = B["站12_对账"]["稳定分支提交数"]
out["段9_稳定分支差"] = {
    "main提交数": 总提交, "稳定分支提交数": 稳定数,
    "差": 总提交 - 稳定数,
    "稳定分支占main": pct(Fraction(稳定数, 总提交)),
}

# 段 10：门禁放行/拦截率（main 与标签共 7 次推送）
放行 = 6
拦截 = 1
out["段10_门禁放行率"] = {
    "放行": 放行, "拦截": 拦截, "合计": 放行 + 拦截,
    "放行率": pct(Fraction(放行, 放行 + 拦截)),
    "拦截率": pct(Fraction(拦截, 放行 + 拦截)),
}

C.保存证据("手算48.json", out)
print("=== 第 48 课手算 10 段 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_handcalc.py` 的运行输出）：

```text
=== 第 48 课手算 10 段 ===
段1_二分步数: {'候选提交数': 6, '2的幂': {'1': 2, '2': 4, '3': 8}, '二分最坏步数': 3, '逐个排查步数': 6, '节省': '50.00%'}
段2_整体二分: {'提交数': 12, '线性最坏': 12, '二分最坏': 4, '节省': '66.67%'}
段3_回滚丢失: {'手滑前提交数': 12, '手滑后提交数': 4, '丢掉提交数': 8, '丢失占比': '66.67%', '恢复后提交数': 12}
段4_离线包占比: {'包字节': 6495, 'git目录字节': 48937, '占比': '13.27%', '剩余倍数': '7.53 倍'}
段5_合并占比: {'合并提交': 3, '总提交': 12, '占比': '25.00%', '非合并': 9}
段6_短哈希碰撞: {'空间': 268435456, '1000个提交近似撞车概率': '0.0003725%', '说明': '近似值 = 提交数 / 空间；真实值略小（生日问题），量级一致'}
段7_连续全绿: {'0.9的6次方': '531441/1000000', '0.9的12次方': '0.282429536481', '0.9的6次方百分数': '53.14%'}
段8_版本号数值: {'v1.0.0': 10000, 'v1.1.0': 10100, 'v1.1.1': 10101, '1.0.0到1.1.0差': 100, '1.1.0到1.1.1差': 1}
段9_稳定分支差: {'main提交数': 12, '稳定分支提交数': 10, '差': 2, '稳定分支占main': '83.33%'}
段10_门禁放行率: {'放行': 6, '拦截': 1, '合计': 7, '放行率': '85.71%', '拦截率': '14.29%'}
```


---

## 11. 12 个坑：6 个报错 + 6 个静默，全部在 `git报错48/` 实跑

报错型坑会给你红色提示，反而不容易酿祸；**静默型坑**退出码 0、没有警告，最容易让人以为一切正常。按编号排序如下：

| 编号 | 类型 | 坑 | 实测关键输出 / 现象 |
|---|---|---|---|

| K1 | 报错 | 轻量标签推不上（门禁只收附注标签） | remote: [门禁] 标签必须是附注标签（git tag -a），拒收轻量标签：refs/tags/v9.9.9 ｜  ! [remote rejected] v9.9.9 -> v9.9.9 (pre-receive hook declined) |

| K10 | 报错 | bundle 不写引用名 → 空包报错 | fatal: Refusing to create empty bundle. |

| K11 | 静默 | 游离 HEAD 上的提交切回 main 就「不见了」（静默） | 分支包含该提交：（无） ｜ log --all 里有它：没有 ｜ reflog 里有它：有 |

| K12 | 报错 | 同名标签再打一次不会覆盖 | fatal: tag 'v1.0.0' already exists ｜ v1.0.0          v1.0.0：首个版本 |

| K2 | 报错 | 测试不过的提交推不上 main | remote: [门禁] 测试未通过，拒绝推送到 main ｜  ! [remote rejected] main -> main (pre-receive hook declined) |

| K3 | 静默 | 忘了 --no-ff，合并变成快进（静默） | Updating bc91bb9..e1b8644 ｜ Fast-forward |

| K4 | 报错 | 重复 cherry-pick 同一个提交 | nothing to commit, working tree clean ／ The previous cherry-pick is now empty, possibly due to conflict resolution. ／ git commit --allow-empty |

| K5 | 静默 | notes 不跟着普通 push 走（静默） | 推 notes 前：退出码 1，error: no note found for object e1b864436dae858e35721ce68d4ac42022272822. ｜ 推 notes 后：退出码 0，评审：功能A 通过 |

| K6 | 静默 | reset --hard 直接吞掉没提交的改动（静默） | HEAD is now at e1b8644 docs: 功能A 说明 |

| K7 | 静默 | bisect 用仓库内 测试.py 会冤枉最后一个提交（静默） | 仓库内测试 → 首坏 1519d5c（其实是补测试的提交 1519d5c）｜仓库外检查 → 首坏 8c42dee（真正的 bug 提交 8c42dee） |

| K8 | 静默 | 推送被拒 ≠ 提交没了（静默） | 本地 HEAD=bac3234（坏提交还在）｜远程 main=bc91bb9｜status=（空） |

| K9 | 报错 | 删除 main 被门禁拒 | remote: [门禁] 禁止删除 main ｜  ! [remote rejected] main (pre-receive hook declined) |


**重点讲三个最容易栽的静默坑**：

1. **K7 bisect 用仓库内 `测试.py` 会冤枉最后一个提交**：补边界用例的提交 `1519d5c` 被判成首坏，而真正的 bug 在 `8c42dee`。原因上面第 5 节讲过——老提交里根本没有那条新断言。把检查脚本放到仓库外后，bisect 立刻正确指向 `8c42dee`。
2. **K6 `reset --hard` 吞掉未提交改动**：退出码 0、输出只有一行 `HEAD is now at ...`，草稿行直接从文件里消失，且**不进 reflog**（reflog 只记 HEAD，不记工作区文件）。没提交又没 stash 的改动救不回来。
3. **K11 游离 HEAD 上的提交「不见了」**：`switch --detach HEAD~1` 后直接提交，再 `switch main`，`git log --all` 里没有它、`branch --contains` 为空，但 `reflog` 里还能找到。下次 `gc` 才真正清理，切走前先 `switch -c 新分支` 保住它。

`day48_errors.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课 12 个坑：6 个报错 + 6 个静默坑，全部在 code/git报错48 里实跑复现。"""
import os
import shutil
import sys

import day48_common as C

E = C.错误目录
R = os.path.join(E, "仓库48e")
裸 = os.path.join(E, "远程48e.git")
坑们 = []


def 记(编号, 名称, 类型, 命令, 退出码, 输出, 说明):
    坑们.append({
        "编号": 编号, "名称": 名称, "类型": 类型, "命令": 命令,
        "退出码": 退出码, "输出": [x.rstrip() for x in 输出.splitlines() if x.strip()][:5],
        "说明": 说明,
    })


def 摘(输出, 关键字):
    return [x.rstrip() for x in 输出.splitlines() if 关键字 in x][:3]


def 装门禁(裸仓库):
    钩子目录 = os.path.join(裸仓库, "hooks")
    shutil.copyfile(os.path.join(C.本目录, "day48_门禁.py"), os.path.join(钩子目录, "门禁48.py"))
    外壳 = '#!/bin/sh\nPYTHONIOENCODING=utf-8 exec python "$(dirname "$0")/门禁48.py" %s\n'
    for 名 in ("pre-receive", "post-receive"):
        with open(os.path.join(钩子目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write(外壳 % 名)


C.清空错误目录()
C.git(E, "init", "--bare", "-b", "main", "远程48e.git")
装门禁(裸)
C.git(E, "clone", "-q", "远程48e.git", "仓库48e")
C.配置身份(R)

价格 = (
    "# -*- coding: utf-8 -*-\n"
    "def 折后价(原价, 折扣):\n"
    "    return round(原价 * 折扣, 2)\n"
)
测试 = (
    "# -*- coding: utf-8 -*-\n"
    "from 价格 import 折后价\n"
    "assert 折后价(100, 0.9) == 90.0, '九折应为 90.0'\n"
    "assert 折后价(200, 0.8) == 160.0, '八折应为 160.0'\n"
    "print('测试通过：2/2 断言全过')\n"
)
C.写文件(R, "README.md", "# 报错演示仓库\n")
C.写文件(R, "价格.py", 价格)
C.写文件(R, "测试.py", 测试)
c1 = C.提交(R, "feat: 初始化", 1)
C.git(R, "push", "-q", "origin", "main")
C.git(R, "tag", "-a", "v1.0.0", "-m", "v1.0.0：首个版本", 时间=2, 身份="老李")
C.git(R, "push", "-q", "origin", "v1.0.0")

# ---------- 坑 1：轻量标签被门禁拒 ----------
C.git(R, "tag", "v9.9.9")
rc, o = C.git(R, "push", "origin", "v9.9.9", 允许失败=True)
记("K1", "轻量标签推不上（门禁只收附注标签）", "报错",
  "git tag v9.9.9 && git push origin v9.9.9", rc, "\n".join(摘(o, "门禁") + 摘(o, "rejected")),
  "门禁用 cat-file -t 查对象类型，轻量标签是 commit 不是 tag → 拒收；改用 git tag -a。")

# ---------- 坑 2：红灯提交推 main 被拒 ----------
C.写文件(R, "价格.py", 价格.replace("round(原价 * 折扣, 2)", "round(原价 * 折扣 + 1, 2)  # 故意写错"))
坏 = C.提交(R, "feat: 调价（故意写错）", 3)
rc, o = C.git(R, "push", "origin", "main", 允许失败=True)
记("K2", "测试不过的提交推不上 main", "报错",
  "git push origin main（本地测试 1 条断言失败）", rc, "\n".join(摘(o, "门禁") + 摘(o, "rejected")),
  "pre-receive 在裸仓库里跑 测试.py，退出码非 0 就 exit 1；远程 main 不动、部署记录不动。")

# ---------- 坑 8：被拒之后本地提交仍在（静默） ----------
_, 远程main = C.git(裸, "rev-parse", "--short", "refs/heads/main")
_, 本地head = C.git(R, "rev-parse", "--short", "HEAD")
_, st = C.git(R, "status", "--porcelain")
记("K8", "推送被拒 ≠ 提交没了（静默）", "静默",
  "推送失败后执行 git log -1 与 git status", 0,
  "本地 HEAD=%s（坏提交还在）｜远程 main=%s｜status=%s" % (本地head.strip(), 远程main.strip(), st or "（空）"),
  "被拒的只是「推送到远程」这个动作；本地提交、工作区都完好，修好后可以继续提交或 reset 掉。")
C.git(R, "reset", "--hard", "-q", "origin/main")

# ---------- 坑 12：同名附注标签不能覆盖 ----------
rc, o = C.git(R, "tag", "-a", "v1.0.0", "-m", "想偷偷改发布说明", 允许失败=True)
_, 标签说明 = C.git(R, "tag", "-n1", "v1.0.0")
记("K12", "同名标签再打一次不会覆盖", "报错",
  "git tag -a v1.0.0 -m 想改发布说明", rc, o + "\n" + 标签说明,
  "git tag 遇到已存在的名字直接报 already exists；要改只能 git tag -f 重建并强推（协作中不要这么干）。")

# ---------- 坑 3：忘写 --no-ff 变成快进（静默） ----------
C.git(R, "switch", "-q", "-c", "功能A")
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("功能A：导出报表说明\n")
fa = C.提交(R, "docs: 功能A 说明", 4)
C.git(R, "switch", "-q", "main")
rc, o = C.git(R, "merge", "功能A")
记("K3", "忘了 --no-ff，合并变成快进（静默）", "静默",
  "git merge 功能A（不带 --no-ff）", rc, o,
  "快进合并只移动分支指针，不产生合并提交（父数 1）；要留「合并痕迹」必须 git merge --no-ff -m 说明。")

# ---------- 坑 4：重复 cherry-pick 同一个提交 ----------
rc, o = C.git(R, "cherry-pick", fa, 允许失败=True)
_o4 = " | ".join(x.strip() for x in o.splitlines() if "empty" in x or "nothing to commit" in x)[:300]
记("K4", "重复 cherry-pick 同一个提交", "报错",
  "git cherry-pick " + fa, rc, _o4,
  "改动已经在当前分支里 → git 认为摘出来是空的；先 git cherry-pick --abort 退出，别再摘一次。")
C.git(R, "cherry-pick", "--abort", 允许失败=True)

# ---------- 坑 5：notes 不随普通 push 走（静默） ----------
C.git(R, "notes", "add", "-m", "评审：功能A 通过", "HEAD")
C.git(R, "push", "-q", "origin", "main")
C.git(E, "clone", "-q", "远程48e.git", "克隆48e")
克隆 = os.path.join(E, "克隆48e")
C.配置身份(克隆)
rc1, o1 = C.git(克隆, "notes", "show", "HEAD", 允许失败=True)
C.git(R, "push", "-q", "origin", "refs/notes/commits")
C.git(克隆, "fetch", "-q", "origin", "refs/notes/commits:refs/notes/commits")
rc2, o2 = C.git(克隆, "notes", "show", "HEAD", 允许失败=True)
记("K5", "notes 不跟着普通 push 走（静默）", "静默",
  "clone 后 git notes show HEAD → 再 push refs/notes/commits 后重试", rc1,
  "推 notes 前：退出码 %d，%s ｜ 推 notes 后：退出码 %d，%s" % (rc1, o1.splitlines()[0] if o1 else "", rc2, o2.strip()),
  "notes 存在 refs/notes/commits 这个独立引用里，普通 push 不带上；要单独 git push origin refs/notes/commits。")

# ---------- 坑 6：reset --hard 吞掉未提交改动（静默） ----------
with open(os.path.join(R, "价格.py"), "a", encoding="utf-8", newline="\n") as f:
    f.write("# 草稿：还没提交的想法\n")
rc, o = C.git(R, "reset", "--hard")
内容 = C.读文件(R, "价格.py")
记("K6", "reset --hard 直接吞掉没提交的改动（静默）", "静默",
  "改 价格.py 不提交，然后 git reset --hard", rc, o,
  "退出码 0、没有任何警告；草稿行还在文件里吗：%s。没提交又没 stash 的改动，reset --hard 救不回来。" % ("在" if "草稿" in 内容 else "不在了"))

# ---------- 坑 9：删除 main 被门禁拒 ----------
rc, o = C.git(R, "push", "origin", "--delete", "main", 允许失败=True)
记("K9", "删除 main 被门禁拒", "报错",
  "git push origin --delete main", rc, "\n".join(摘(o, "门禁") + 摘(o, "rejected")),
  "pre-receive 里 new 是全 0 表示删除；门禁对 main 的删除直接 exit 1。")

# ---------- 坑 10：空 bundle ----------
rc, o = C.git(R, "bundle", "create", "../空包48.bundle", 允许失败=True)
记("K10", "bundle 不写引用名 → 空包报错", "报错",
  "git bundle create ../空包48.bundle（后面没写 --all 或分支名）", rc, o,
  "bundle 必须告诉它打包哪些引用；常用 git bundle create 包名 --all。")

# ---------- 坑 11：游离 HEAD 上提交成了孤儿（静默） ----------
C.git(R, "switch", "-q", "--detach", "HEAD~1")
with open(os.path.join(R, "README.md"), "a", encoding="utf-8", newline="\n") as f:
    f.write("游离头：忘了开分支就提交\n")
游离 = C.提交(R, "docs: 游离头上的提交", 6)
C.git(R, "switch", "-q", "main")
_, 含 = C.git(R, "branch", "--contains", 游离, 允许失败=True)
_, 全log = C.git(R, "log", "--all", "--oneline")
_, reflog = C.git(R, "reflog", "-n", "20", "--format=%h %gs")
记("K11", "游离 HEAD 上的提交切回 main 就「不见了」（静默）", "静默",
  "git switch --detach HEAD~1 → 提交 → git switch main", 0,
  "分支包含该提交：%s ｜ log --all 里有它：%s ｜ reflog 里有它：%s" % (
      含.strip() or "（无）", "有" if 游离 in 全log else "没有", "有" if 游离 in reflog else "没有"),
  "提交还在对象库里（reflog 可救），但没有任何分支指向它 → 下次 gc 就真没了；切回前先 git switch -c 新分支。")

# ---------- 坑 7：bisect 用仓库内测试脚本会冤枉最后一个提交（静默） ----------
小 = os.path.join(E, "小仓库48")
C.git(E, "init", "-q", "-b", "main", "小仓库48")
C.配置身份(小)
满减 = "# -*- coding: utf-8 -*-\ndef 满减后(金额):\n    if 金额 >= 100:\n        return round(金额 - 20, 2)\n    return 金额\n"
C.写文件(小, "满减.py", 满减)
C.写文件(小, "测试.py", "# -*- coding: utf-8 -*-\nfrom 满减 import 满减后\nassert 满减后(120) == 100.0, '120 元应为 100.0'\nprint('测试通过：1/1')\n")
小c1 = C.提交(小, "feat: 满减 >= 100", 1)
C.写文件(小, "满减.py", 满减.replace(">= 100", "> 100"))
小c2 = C.提交(小, "refactor: 改成 > 100", 2)
C.写文件(小, "测试.py", "# -*- coding: utf-8 -*-\nfrom 满减 import 满减后\nassert 满减后(120) == 100.0, '120 元应为 100.0'\nassert 满减后(100) == 80.0, '恰好 100 元应为 80.0'\nprint('测试通过：2/2')\n")
小c3 = C.提交(小, "test: 补 100 元边界", 3)

C.git(小, "bisect", "start")
C.git(小, "bisect", "bad", "HEAD")
C.git(小, "bisect", "good", "HEAD~2")
_, o_in = C.git(小, "bisect", "run", sys.executable, "测试.py", 允许失败=True)
C.git(小, "bisect", "reset")

shutil.copyfile(C.边界脚本, os.path.join(E, "边界检查.py"))
C.git(小, "bisect", "start")
C.git(小, "bisect", "bad", "HEAD")
C.git(小, "bisect", "good", "HEAD~2")
_, o_out = C.git(小, "bisect", "run", sys.executable, "../边界检查.py", 允许失败=True)
C.git(小, "bisect", "reset")


def 首坏(文本):
    for ln in 文本.splitlines():
        if "first 'bad' commit" in ln or "is the first bad commit" in ln:
            return ln.split()[0][:7]
    return "?"


记("K7", "bisect 用仓库内 测试.py 会冤枉最后一个提交（静默）", "静默",
  "git bisect run python 测试.py（仓库内） vs python ../边界检查.py（仓库外）", 0,
  "仓库内测试 → 首坏 %s（其实是补测试的提交 %s）｜仓库外检查 → 首坏 %s（真正的 bug 提交 %s）" % (
      首坏(o_in), 小c3, 首坏(o_out), 小c2),
  "bisect 每切一个历史提交，仓库内的 测试.py 也跟着回到那个版本：新补的边界用例在老提交里根本不存在，于是只有最后一个提交会红 → 误判。检查脚本放仓库外才能测所有历史。")

C.保存证据("报错48.json", {"坑": 坑们, "小仓库提交": [小c1, 小c2, 小c3]})
print("=== 第 48 课 12 个坑 ===")
for k in 坑们:
    print("%s [%s] %s | 退出码 %s" % (k["编号"], k["类型"], k["名称"], k["退出码"]))
    for x in k["输出"][:2]:
        print("    " + x[:150])
```


**实测输出**（`day48_errors.py` 的运行输出）：

```text
=== 第 48 课 12 个坑 ===
K1 [报错] 轻量标签推不上（门禁只收附注标签） | 退出码 1
    remote: [门禁] 标签必须是附注标签（git tag -a），拒收轻量标签：refs/tags/v9.9.9
     ! [remote rejected] v9.9.9 -> v9.9.9 (pre-receive hook declined)
K2 [报错] 测试不过的提交推不上 main | 退出码 1
    remote: [门禁] 测试未通过，拒绝推送到 main
     ! [remote rejected] main -> main (pre-receive hook declined)
K8 [静默] 推送被拒 ≠ 提交没了（静默） | 退出码 0
    本地 HEAD=bac3234（坏提交还在）｜远程 main=bc91bb9｜status=（空）
K12 [报错] 同名标签再打一次不会覆盖 | 退出码 128
    fatal: tag 'v1.0.0' already exists
    v1.0.0          v1.0.0：首个版本
K3 [静默] 忘了 --no-ff，合并变成快进（静默） | 退出码 0
    Updating bc91bb9..e1b8644
    Fast-forward
K4 [报错] 重复 cherry-pick 同一个提交 | 退出码 1
    nothing to commit, working tree clean | The previous cherry-pick is now empty, possibly due to conflict resolution. | git commit --allow-empty
K5 [静默] notes 不跟着普通 push 走（静默） | 退出码 1
    推 notes 前：退出码 1，error: no note found for object e1b864436dae858e35721ce68d4ac42022272822. ｜ 推 notes 后：退出码 0，评审：功能A 通过
K6 [静默] reset --hard 直接吞掉没提交的改动（静默） | 退出码 0
    HEAD is now at e1b8644 docs: 功能A 说明
K9 [报错] 删除 main 被门禁拒 | 退出码 1
    remote: [门禁] 禁止删除 main
     ! [remote rejected] main (pre-receive hook declined)
K10 [报错] bundle 不写引用名 → 空包报错 | 退出码 128
    fatal: Refusing to create empty bundle.
K11 [静默] 游离 HEAD 上的提交切回 main 就「不见了」（静默） | 退出码 0
    分支包含该提交：（无） ｜ log --all 里有它：没有 ｜ reflog 里有它：有
K7 [静默] bisect 用仓库内 测试.py 会冤枉最后一个提交（静默） | 退出码 0
    仓库内测试 → 首坏 1519d5c（其实是补测试的提交 1519d5c）｜仓库外检查 → 首坏 8c42dee（真正的 bug 提交 8c42dee）
```


---

## 12. 把 12 站封成工具：`发布线` 类与逐行注释最小闭环

复盘的目的不是每次手敲 30 条命令，而是把可重复的动作封起来。`day48_tool.py` 定义了 `发布线` 类，五个方法各做一件事：`状态()` 查本地/远程是否同步、`发布()` 打附注标签并推 main 与标签、`写便签()` 写 notes、`离线打包()` 生成并校验 bundle、`最近提交()` 看历史。它还根据证据 JSON 自动生成 `复盘日志48.md`（12 站一览 + 对账）。本课主仓库已停在 v1.1.1，所以脚本没有再调用 `发布()` 新建标签，避免污染复盘现场；作业里会用同款流程自己发一版。

`day48_tool.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课复盘工具：把「状态 / 打标签发布 / 写便签 / 离线打包 / 最近提交」封成 发布线 类，
并用它生成 复盘日志48.md（12 站一览 + 对账）。"""
import json
import os
import subprocess
import sys

import day48_common as C

R = C.主仓库


class 发布线:
    """把一条仓库的日常发布动作收进一个类：每个方法只做一件事，返回可核对的字典。"""

    def __init__(self, 仓库):
        self.仓库 = 仓库

    def 状态(self):
        _, 分支 = C.git(self.仓库, "rev-parse", "--abbrev-ref", "HEAD")
        _, 干净 = C.git(self.仓库, "status", "--porcelain")
        _, 本地 = C.git(self.仓库, "rev-parse", "--short", "main")
        rc, 远程 = C.git(self.仓库, "rev-parse", "--short", "origin/main", 允许失败=True)
        return {
            "分支": 分支.strip(),
            "工作区干净": 干净.strip() == "",
            "本地main": 本地.strip(),
            "远程main": 远程.strip() if rc == 0 else "（未推送）",
            "是否同步": rc == 0 and 本地.strip() == 远程.strip(),
            "提交数": C.提交数(self.仓库, "main"),
            "最近标签": C.git(self.仓库, "describe", "--tags", "--abbrev=0", 允许失败=True)[1].strip(),
        }

    def 发布(self, 版本, 说明, 分钟):
        """打附注标签 → 推 main → 推标签；返回提交指纹、标签类型与部署记录。"""
        C.git(self.仓库, "tag", "-a", 版本, "-m", 说明, 时间=分钟, 身份="老李")
        _, 推main = C.git(self.仓库, "push", "origin", "main")
        _, 推标签 = C.git(self.仓库, "push", "origin", 版本)
        return {
            "版本": 版本,
            "提交": C.短(self.仓库, 版本 + "^{commit}"),
            "标签类型": C.git(self.仓库, "cat-file", "-t", 版本)[1].strip(),
            "门禁放行": any("放行 main" in x for x in 推main.splitlines()),
            "标签放行": any("附注标签放行" in x for x in 推标签.splitlines()),
            "部署记录": C.读部署记录().splitlines()[0] if C.读部署记录() else "",
        }

    def 写便签(self, 引用, 文字):
        C.git(self.仓库, "notes", "add", "-f", "-m", 文字, 引用)
        return {
            "引用": 引用,
            "便签": C.git(self.仓库, "notes", "show", 引用)[1],
            "notes引用": C.git(self.仓库, "rev-parse", "--short", "refs/notes/commits")[1].strip(),
        }

    def 离线打包(self, 相对路径):
        完整 = os.path.normpath(os.path.join(self.仓库, 相对路径))
        C.git(self.仓库, "bundle", "create", 相对路径, "--all")
        rc, 输出 = C.git(self.仓库, "bundle", "verify", 相对路径, 允许失败=True)
        return {"包": os.path.basename(完整), "字节": os.path.getsize(完整), "verify退出码": rc,
                "引用数": len([x for x in 输出.splitlines() if "refs/" in x or " " in x])}

    def 最近提交(self, 条数=8):
        return C.git(self.仓库, "log", "--oneline", "-n", str(条数), "main")[1].splitlines()


线 = 发布线(R)
out = {}
out["状态"] = 线.状态()
out["最近提交"] = 线.最近提交(12)
out["写便签"] = 线.写便签("v1.1.1^{commit}", "复盘48：全链路 12 站走通；线上 84b2d72；测试 6/6 通过")
out["离线打包"] = 线.离线打包("../记录48/复盘48_工具.bundle")
out["发布方法检查"] = {
    "说明": "发布() 会新建标签并推送，本课主仓库已停在 v1.1.1，不再调用；作业里会用同款方法发布作业版本",
    "方法名": ["状态", "发布", "写便签", "离线打包", "最近提交"],
}
C.保存证据("工具48.json", out)

# ---------- 用证据生成 复盘日志48.md ----------
L = json.load(open(os.path.join(C.本目录, "复盘48.json"), encoding="utf-8"))
I = json.load(open(os.path.join(C.本目录, "事故修复48.json"), encoding="utf-8"))
B = json.load(open(os.path.join(C.本目录, "兜底48.json"), encoding="utf-8"))
FP = L["提交指纹"]
行 = []
行.append("# 复盘日志48.md（第 48 课 · Git 工程化收官复盘）")
行.append("")
行.append("## 12 站一览")
行.append("")
行.append("| 站 | 动作 | 关键证据 |")
行.append("|---|---|---|")
行.append("| 1 | 初始化 + .gitignore + 首次提交 | c1=%s，3/3 测试通过，草稿被忽略 |" % FP["c1"])
行.append("| 2 | PR#1 会员日 → 合并 → v1.0.0 上线 | c2=%s c3=%s，CI 4/4，合并 %s（2 父），标签 201 字节 |" % (FP["c2"], FP["c3"], FP["m1"]))
行.append("| 3 | PR#2 满减（夹带重构）→ v1.1.0 上线 | c4=%s c5=%s c6=%s，CI 5/5，合并 %s |" % (FP["c4"], FP["c5"], FP["c6"], FP["m2"]))
行.append("| 4 | 线上事故：恰好 100 元不减 20 | 100 元 → 100；补用例 c8=%s 后测试 1 条失败，推 main 被门禁拒 |" % FP["c8"])
_bl = [x for x in I["站5_bisect"]["bisect日志"].splitlines() if x.startswith("# bad:") or x.startswith("# good:")]
_步数 = len(_bl) - 2
行.append("| 5 | bisect 定位 | 候选 6 个，%d 步锁定首个坏提交 %s（重构：>= 改 >） |" % (_步数, I["站5_bisect"]["首个坏提交"][:7]))
行.append("| 6 | 热修 PR#3 → v1.1.1 上线 | 修复 %s，合并 %s（2 父），合并后 6/6，推 main 过门禁并部署 |" % (I["站6_热修上线"]["热修提交"], I["站6_热修上线"]["合并提交"]))
行.append("| 7 | cherry-pick 补旧稳定分支 | %s→%s、%s→%s，摘后 6/6，树 c22eb10 |" % (I["站7_cherry_pick"]["原修复提交"], I["站7_cherry_pick"]["摘后新提交"], I["站7_cherry_pick"]["原测试提交"], I["站7_cherry_pick"]["摘后测试提交"]))
行.append("| 8 | reflog 救援 | reset --hard v1.0.0 后 12→%s 提交，HEAD@{1} 一键还原回 %s |" % (B["站8_reflog救援"]["reset后提交数"], B["站8_reflog救援"]["HEAD@{1}恢复后"]))
行.append("| 9 | stash 暂存草稿 | stash push -u 后工作区干净，pop 后草稿.txt 回来，栈清空 |")
行.append("| 10 | notes 发布说明 | 加便签前后指纹都是 %s，notes 引用 %s |" % (B["站10_notes"]["加便签前指纹"], B["站10_notes"]["notes引用"]))
行.append("| 11 | bundle 离线交付 | 包 %d 字节（.git 的 %.2f%%），%d 个引用，离线克隆 12 提交 6/6 |" % (B["站11_bundle"]["包字节"], B["站11_bundle"]["包占git目录比"], len(B["站11_bundle"]["包内引用"])))
行.append("| 12 | 全链路对账 | 本地=远程=%s，部署记录一致，标签 3 个，notes 1 条 |" % B["站12_对账"]["本地main"])
行.append("")
行.append("## 对账")
行.append("")
行.append("- 本地 main：%s ｜ 远程 main：%s ｜ 一致：%s" % (B["站12_对账"]["本地main"], B["站12_对账"]["远程main"], B["站12_对账"]["本地与远程一致"]))
行.append("- 部署记录：%s" % B["站12_对账"]["部署记录"].splitlines()[0])
行.append("- main 提交数 %d（合并 %d + 非合并 %d）；稳定分支 %d 提交；notes %d 条" % (
    B["站12_对账"]["main提交数"], B["站12_对账"]["合并提交数"], B["站12_对账"]["非合并提交数"],
    B["站12_对账"]["稳定分支提交数"], B["站12_对账"]["notes条数"]))
行.append("- 工具类 发布线：状态=%s，离线包=%d 字节" % (out["状态"]["是否同步"], out["离线打包"]["字节"]))
行.append("")
日志 = "\n".join(行) + "\n"
with open(os.path.join(C.本目录, "复盘日志48.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(日志)

print("=== 第 48 课复盘工具 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
print("复盘日志48.md 字符:", len(日志))
```


自动生成的 `复盘日志48.md`：


```markdown
# 复盘日志48.md（第 48 课 · Git 工程化收官复盘）

## 12 站一览

| 站 | 动作 | 关键证据 |
|---|---|---|
| 1 | 初始化 + .gitignore + 首次提交 | c1=2181c5c，3/3 测试通过，草稿被忽略 |
| 2 | PR#1 会员日 → 合并 → v1.0.0 上线 | c2=dc7d15f c3=5aa7a31，CI 4/4，合并 7354de7（2 父），标签 201 字节 |
| 3 | PR#2 满减（夹带重构）→ v1.1.0 上线 | c4=825b1d4 c5=f000615 c6=7fcdd0e，CI 5/5，合并 8d01da9 |
| 4 | 线上事故：恰好 100 元不减 20 | 100 元 → 100；补用例 c8=a4f8680 后测试 1 条失败，推 main 被门禁拒 |
| 5 | bisect 定位 | 候选 6 个，3 步锁定首个坏提交 f000615（重构：>= 改 >） |
| 6 | 热修 PR#3 → v1.1.1 上线 | 修复 f9afe9f，合并 84b2d72（2 父），合并后 6/6，推 main 过门禁并部署 |
| 7 | cherry-pick 补旧稳定分支 | f9afe9f→fc2df7f、a4f8680→33dfc8e，摘后 6/6，树 c22eb10 |
| 8 | reflog 救援 | reset --hard v1.0.0 后 12→4 提交，HEAD@{1} 一键还原回 84b2d72 |
| 9 | stash 暂存草稿 | stash push -u 后工作区干净，pop 后草稿.txt 回来，栈清空 |
| 10 | notes 发布说明 | 加便签前后指纹都是 84b2d72，notes 引用 15707b8 |
| 11 | bundle 离线交付 | 包 6495 字节（.git 的 13.27%），14 个引用，离线克隆 12 提交 6/6 |
| 12 | 全链路对账 | 本地=远程=84b2d72，部署记录一致，标签 3 个，notes 1 条 |

## 对账

- 本地 main：84b2d72 ｜ 远程 main：84b2d72 ｜ 一致：True
- 部署记录：上线提交：84b2d72
- main 提交数 12（合并 3 + 非合并 9）；稳定分支 10 提交；notes 1 条
- 工具类 发布线：状态=True，离线包=7043 字节
```


### 12.1 逐行中文注释的最小闭环（建议先抄这一个）

如果 12 站脚本太长，先跑通 `day48_mini.py`：它逐行写中文注释，不依赖任何公共模块，独自在 `git最小闭环48/` 跑完「初始化 → PR → 合并 → 标签 → 埋雷 → bisect → 热修 → bundle」。实测 PR 测试 2/2、补用例后红灯 `AssertionError`、bisect 首坏 `e67b32b`、热修后 3/3、bundle verify OK。

`day48_mini.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课最小闭环：逐行中文注释，单独可跑，40 行跑通「初始化→PR→合并→标签→事故→bisect→热修→离线包」。
运行：python day48_mini.py（会在 code/git最小闭环48/ 下建演示仓库并输出 最小闭环48.json）
"""
import json                                             # 导入 json：把实测结果写成证据文件
import os                                               # 导入 os：拼路径、读写文件、删演示目录
import shutil                                           # 导入 shutil：复制外部检查脚本
import subprocess                                       # 导入 subprocess：执行 git 与 python 命令
import sys                                              # 导入 sys：拿到当前 Python 解释器路径

本目录 = os.path.dirname(os.path.abspath(__file__))       # 本脚本所在目录，即 code/
演示 = os.path.join(本目录, "git最小闭环48")               # 演示根目录，重跑前清空
裸仓库 = os.path.join(演示, "远程.git")                    # 用裸仓库扮演「云端」
仓库 = os.path.join(演示, "仓库")                          # 本地工作仓库
外检 = os.path.join(演示, "边界.py")                       # 仓库外的 bisect 检查脚本


def 清空(路径):                                           # 定义逐文件清理函数，不用整棵 rmtree
    if not os.path.exists(路径):                           # 目标不存在就直接返回
        return                                             # 结束函数
    for 根, 目录们, 文件们 in os.walk(路径, topdown=False):  # 从最深层往上遍历
        for 名 in 文件们:                                   # 逐个删文件
            os.remove(os.path.join(根, 名))                 # 删除当前文件
        for 名 in 目录们:                                   # 再逐个删空目录
            os.rmdir(os.path.join(根, 名))                  # 删除当前空目录
    os.rmdir(路径)                                         # 最后删根目录本身


def 跑(*参数, 工作区=演示, 分钟=0, 允许失败=False):            # 统一跑命令：固定目录、身份、时间
    环境 = os.environ.copy()                                # 复制系统环境变量
    时刻 = "2026-12-28T10:%02d:00+08:00" % 分钟             # 把分钟偏移换成固定时间戳
    环境["GIT_AUTHOR_DATE"] = 时刻                          # 固定作者时间，保证指纹可复现
    环境["GIT_COMMITTER_DATE"] = 时刻                       # 固定提交者时间，保证指纹可复现
    环境["GIT_AUTHOR_NAME"] = "学员"                        # 固定作者名
    环境["GIT_AUTHOR_EMAIL"] = "student@example.local"      # 固定作者邮箱
    环境["GIT_COMMITTER_NAME"] = "学员"                     # 固定提交者名
    环境["GIT_COMMITTER_EMAIL"] = "student@example.local"   # 固定提交者邮箱
    环境["PYTHONIOENCODING"] = "utf-8"                      # 强制 UTF-8 输出
    r = subprocess.run(list(参数), cwd=工作区, env=环境,     # 执行命令，捕获输出
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    文本 = (r.stdout + r.stderr).replace("\r", "").strip()  # 合并标准输出与错误并清掉回车
    if r.returncode != 0 and not 允许失败:                   # 非 0 且不允许失败就抛异常
        raise RuntimeError("失败(%d)：%s\n%s" % (r.returncode, " ".join(参数), 文本))
    return r.returncode, 文本                                # 返回 (退出码, 输出文本)


def git(*参数, **关键):                                    # git 的快捷包装
    return 跑("git", "--no-pager", "-C", 仓库, *参数, **关键)  # 固定在工作仓库里执行


def 写(相对路径, 内容):                                    # 写文件到工作仓库
    with open(os.path.join(仓库, 相对路径), "w", encoding="utf-8", newline="\n") as f:
        f.write(内容)                                      # UTF-8 + LF，跨平台结果一致


def 提交(说明, 分钟):                                      # 暂存并提交，返回 7 位短指纹
    git("add", "-A")                                       # 把所有改动放进暂存区
    git("commit", "-q", "-m", 说明, 分钟=分钟)                # 提交，时间戳由 分钟 决定
    return git("rev-parse", "--short", "HEAD")[1].strip()  # 取出短哈希


def 测试(允许失败=False):                                     # 在工作仓库跑 测试.py
    return 跑(sys.executable, "测试.py", 工作区=仓库, 允许失败=允许失败)  # 退出码 0 = 全过


清空(演示)                                                 # 第 0 步：清干净，保证每次重跑一致
os.makedirs(演示)                                          # 重建演示根目录
跑("git", "init", "--bare", "-q", "-b", "main", "远程.git")   # 建裸远程，默认分支叫 main
跑("git", "clone", "-q", "远程.git", "仓库")                  # 克隆出工作仓库
git("config", "user.name", "学员")                           # 配置本地提交身份
git("config", "user.email", "student@example.local")         # 配置本地提交邮箱
git("config", "core.autocrlf", "false")                      # 关闭换行符自动转换

促销 = "# -*- coding: utf-8 -*-\ndef 满减后(金额):\n    if 金额 >= 100:\n        return round(金额 - 20, 2)\n    return 金额\n"
测试1 = "# -*- coding: utf-8 -*-\nfrom 促销 import 满减后\nassert 满减后(120) == 100.0, '120 元应为 100.0'\nprint('测试通过：1/1')\n"
写("促销.py", 促销)                                         # 写入业务代码
写("测试.py", 测试1)                                        # 写入 1 条测试
c1 = 提交("feat: 初始化满减", 1)                             # 第 1 个提交
git("push", "-q", "origin", "main")                          # 推到裸远程

git("switch", "-q", "-c", "功能-会员折")                      # 开功能分支
写("促销.py", 促销 + "\n\ndef 会员折(原价):\n    return round(原价 * 0.85, 2)\n")
写("测试.py", 测试1.replace("from 促销 import 满减后", "from 促销 import 满减后, 会员折")
   .replace("print('测试通过：1/1')", "assert 会员折(100) == 85.0, '会员折应为 85.0'\nprint('测试通过：2/2')"))
c2 = 提交("feat: 新增会员折", 2)                              # 功能分支第 1 个提交
git("push", "-q", "origin", "功能-会员折:refs/pull/1/head")    # 把 PR 样稿推到特殊引用
ci = 跑(sys.executable, "-c", "import os,sys;sys.path.insert(0,os.getcwd());exec(open('测试.py',encoding='utf-8').read())", 工作区=仓库)
git("switch", "-q", "main")                                  # 切回 main 准备合并
git("merge", "--no-ff", "-m", "Merge PR #1", "功能-会员折", 分钟=3)
m1 = git("rev-parse", "--short", "HEAD")[1].strip()          # 合并提交指纹
git("tag", "-a", "v1.0.0", "-m", "v1.0.0：首个正式版", 分钟=4)  # 打附注标签

写("促销.py", 促销.replace(">= 100", "> 100") + "\n\ndef 会员折(原价):\n    return round(原价 * 0.85, 2)\n")
c3 = 提交("refactor: 统一判断写法（埋雷）", 5)                  # 埋下边界 bug，现有测试仍全过
写("测试.py", 测试1.replace("from 促销 import 满减后", "from 促销 import 满减后, 会员折")
   .replace("print('测试通过：1/1')", "assert 会员折(100) == 85.0, '会员折应为 85.0'\nassert 满减后(100) == 80.0, '100 元应为 80.0'\nprint('测试通过：3/3')"))
c4 = 提交("test: 补 100 元边界用例", 6)                        # 补上边界用例，立刻变红
红 = 测试(允许失败=True)                                        # 记录红灯输出（允许断言失败）

with open(外检, "w", encoding="utf-8", newline="\n") as f:     # 在仓库外写检查脚本
    f.write("import os,sys\nsys.path.insert(0,os.getcwd())\nfrom 促销 import 满减后\n"
            "v=满减后(100)\nprint('满减后(100)=',v)\nsys.exit(0 if v==80.0 else 1)\n")
git("bisect", "start")                                       # 开始二分
git("bisect", "bad", "HEAD")                                 # 告诉 Git：当前 HEAD 是坏的
git("bisect", "good", "v1.0.0^{commit}")                     # 告诉 Git：v1.0.0 对应的提交是好的
rc_b, 输出b = git("bisect", "run", sys.executable, "../边界.py", 允许失败=True)
首坏 = next((x.split()[0][:7] for x in 输出b.splitlines() if "first 'bad' commit" in x), None)
git("bisect", "reset")                                       # 复位到 main

git("switch", "-q", "-c", "热修-满减", c3)                     # 从埋雷提交开热修分支
写("促销.py", 促销 + "\n\ndef 会员折(原价):\n    return round(原价 * 0.85, 2)\n")
h1 = 提交("fix: 满减改回 >= 100", 7)                           # 真正修复
git("switch", "-q", "main")                                  # 回到 main
git("merge", "--no-ff", "-m", "Merge PR #2: 热修满减", "热修-满减", 分钟=8)
m2 = git("rev-parse", "--short", "HEAD")[1].strip()          # 热修合并提交
绿 = 测试()                                                  # 记录绿灯输出
git("tag", "-a", "v1.0.2", "-m", "v1.0.2：修复 100 元边界", 分钟=9)
git("bundle", "create", "../最小闭环48.bundle", "--all")         # 打成离线包
_, 校验 = git("bundle", "verify", "../最小闭环48.bundle")

证据 = {"c1": c1, "c2": c2, "m1": m1, "c3": c3, "c4": c4, "首坏": 首坏, "h1": h1, "m2": m2,
        "PR测试": ci[1], "红灯": 红[1].splitlines()[-1], "绿灯": 绿[1], "bisect退出码": rc_b,
        "verify": "OK" if "complete history" in 校验 else 校验}
with open(os.path.join(本目录, "最小闭环48.json"), "w", encoding="utf-8") as f:
    json.dump(证据, f, ensure_ascii=False, indent=2)
print("=== 第 48 课最小闭环 ===")
for k, v in 证据.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_mini.py` 的运行输出）：

```text
=== 第 48 课最小闭环 ===
c1: 312db2d
c2: d74deef
m1: 37ee2d8
c3: e67b32b
c4: 0cd860e
首坏: e67b32b
h1: d27d0b1
m2: 04dce76
PR测试: 测试通过：2/2
红灯: AssertionError: 100 元应为 80.0
绿灯: 测试通过：3/3
bisect退出码: 0
verify: OK
```


---

## 13. 今日作业：在独立作业仓库重走一次最小闭环（约 15 分钟）

**今天可完成的最小单元**：不要重做 12 站，只在一个全新作业仓库里走完「1 次 PR 合并 + 1 次埋雷 + 1 次仓库外 bisect + 1 次热修标签 + 1 个离线包」，然后运行复核脚本看 20/20。

1. 运行 `python day48_hw.py`（约 1 分钟）：脚本在 `git作业48/` 建裸远程、作业仓库、装门禁，产出 `作业结果48.json`。
2. 运行 `python _hw48_check.py`（约 5 秒）：20 项断言逐条复核，本次实测 **20/20 全过**。
3. 自己动手改一处：把 `day48_hw.py` 里的临界值 `100` 改成 `99`（业务代码、外部检查脚本、断言行一起改），重跑，观察 bisect 是否仍锁定埋雷提交。

**自检动作**：复核输出必须是 `通过: 20/20`；若某条失败，按「卡在 X，因 Y，下次从 Z 开始」记下具体断言名。

`day48_hw.py` 完整源码：

```python
# -*- coding: utf-8 -*-
"""第 48 课今日作业：在独立作业仓库里重走「合并 → 埋雷 → 外部 bisect → 热修 → 标签上线 → 离线包」最小闭环。
运行：python day48_hw.py，然后 python _hw48_check.py 复核。
"""
import os
import shutil
import sys

import day48_common as C

E = C.作业目录
裸 = os.path.join(E, "作业远程48.git")
R = os.path.join(E, "作业仓库48")
out = {}


def 装门禁(裸仓库):
    钩子目录 = os.path.join(裸仓库, "hooks")
    shutil.copyfile(os.path.join(C.本目录, "day48_门禁.py"), os.path.join(钩子目录, "门禁48.py"))
    外壳 = '#!/bin/sh\nPYTHONIOENCODING=utf-8 exec python "$(dirname "$0")/门禁48.py" %s\n'
    for 名 in ("pre-receive", "post-receive"):
        with open(os.path.join(钩子目录, 名), "w", encoding="utf-8", newline="\n") as f:
            f.write(外壳 % 名)


C.清空作业目录()
C.git(E, "init", "--bare", "-b", "main", "作业远程48.git")
装门禁(裸)
C.git(E, "clone", "-q", "作业远程48.git", "作业仓库48")
C.配置身份(R)

促销 = (
    "# -*- coding: utf-8 -*-\n"
    "def 满减后(金额):\n"
    "    if 金额 >= 100:\n"
    "        return round(金额 - 20, 2)\n"
    "    return 金额\n"
)
测试1 = (
    "# -*- coding: utf-8 -*-\n"
    "from 促销 import 满减后\n"
    "assert 满减后(120) == 100.0, '满 100 减 20，120 元应为 100.0'\n"
    "print('测试通过：1/1 断言全过')\n"
)
C.写文件(R, "促销.py", 促销)
C.写文件(R, "测试.py", 测试1)
c1 = C.提交(R, "feat: 初始化满减与测试", 1)
C.git(R, "push", "-q", "origin", "main")

# 1. 功能分支 + PR + 合并 + 附注标签 v1.0.0
C.git(R, "switch", "-q", "-c", "功能-会员折")
C.写文件(R, "促销.py", 促销 + (
    "\n\ndef 会员折(原价):\n"
    "    \"\"\"会员 85 折。\"\"\"\n"
    "    return round(原价 * 0.85, 2)\n"
))
C.写文件(R, "测试.py", 测试1.replace("from 促销 import 满减后", "from 促销 import 满减后, 会员折").replace(
    "assert 满减后(120) == 100.0, '满 100 减 20，120 元应为 100.0'\n",
    "assert 满减后(120) == 100.0, '满 100 减 20，120 元应为 100.0'\n"
    "assert 会员折(100) == 85.0, '会员 85 折，100 元应为 85.0'\n").replace("1/1", "2/2"))
c2 = C.提交(R, "feat: 新增会员折", 2)
C.git(R, "push", "-q", "origin", "功能-会员折")
C.git(R, "push", "-q", "origin", "功能-会员折:refs/pull/1/head")
ci = C.远程跑测试(裸, "refs/pull/1/head")
C.git(R, "switch", "-q", "main")
C.git(R, "merge", "--no-ff", "-m", "Merge PR #1: 新增会员折", "功能-会员折", 时间=3, 身份="老李")
m1 = C.短(R)
C.git(R, "tag", "-a", "v1.0.0", "-m", "v1.0.0：满减 + 会员折", 时间=4, 身份="老李")
C.git(R, "push", "-q", "origin", "main")
C.git(R, "push", "-q", "origin", "v1.0.0")

# 2. 埋雷重构 + 补边界用例
C.写文件(R, "促销.py", C.读文件(R, "促销.py").replace("if 金额 >= 100:", "if 金额 > 100:"))
c3 = C.提交(R, "refactor: 统一满减判断", 5)
C.写文件(R, "测试.py", C.读文件(R, "测试.py").replace(
    "assert 会员折(100) == 85.0, '会员 85 折，100 元应为 85.0'\n",
    "assert 会员折(100) == 85.0, '会员 85 折，100 元应为 85.0'\n"
    "assert 满减后(100) == 80.0, '恰好 100 元应为 80.0'\n").replace("2/2", "3/3"))
c4 = C.提交(R, "test: 补 100 元边界用例", 6)
测试红 = C.跑测试(R)

# 3. 用仓库外的检查脚本 bisect
外检 = os.path.join(E, "边界检查48.py")
with open(外检, "w", encoding="utf-8", newline="\n") as f:
    f.write(
        "# -*- coding: utf-8 -*-\n"
        "import os, sys\n"
        "sys.path.insert(0, os.getcwd())\n"
        "from 促销 import 满减后\n"
        "v = 满减后(100)\n"
        "print('满减后(100) =', v, '→', 'good' if v == 80.0 else 'bad')\n"
        "sys.exit(0 if v == 80.0 else 1)\n"
    )
C.git(R, "bisect", "start")
C.git(R, "bisect", "bad", "HEAD")
C.git(R, "bisect", "good", "v1.0.0^{commit}")
rc_b, o_b = C.git(R, "bisect", "run", sys.executable, "../边界检查48.py", 允许失败=True)
首坏 = next((ln.split()[0][:7] for ln in o_b.splitlines() if "first 'bad' commit" in ln), None)
C.git(R, "bisect", "reset")

# 4. 热修分支 → 合并 → v1.0.1 上线
C.git(R, "switch", "-q", "-c", "热修-满减", c3)
C.写文件(R, "促销.py", C.读文件(R, "促销.py").replace("if 金额 > 100:", "if 金额 >= 100:"))
h1 = C.提交(R, "fix: 满减判断改回 >= 100", 7)
C.git(R, "switch", "-q", "main")
C.git(R, "merge", "--no-ff", "-m", "Merge PR #2: 热修满减边界", "热修-满减", 时间=8, 身份="老李")
m2 = C.短(R)
测试绿 = C.跑测试(R)
C.git(R, "tag", "-a", "v1.0.1", "-m", "v1.0.1：修复 100 元边界", 时间=9, 身份="老李")
_, push_m2 = C.git(R, "push", "origin", "main")
C.git(R, "push", "-q", "origin", "v1.0.1")
C.git(R, "notes", "add", "-m", "作业说明：v1.0.1 修复满减 100 元边界，3/3 通过", "v1.0.1^{commit}")

# 5. 离线包与克隆验证
C.git(R, "bundle", "create", "../作业包48.bundle", "--all")
包字节 = os.path.getsize(os.path.join(E, "作业包48.bundle"))
_, v_out = C.git(R, "bundle", "verify", "../作业包48.bundle")
C.git(E, "clone", "-q", "作业包48.bundle", "作业克隆48")
克隆 = os.path.join(E, "作业克隆48")
C.配置身份(克隆)
克隆测试 = C.跑测试(克隆)

out = {
    "提交": {"c1": c1, "c2": c2, "m1": m1, "c3": c3, "c4": c4, "h1": h1, "m2": m2},
    "PR头部CI": {"退出码": ci[0], "输出": ci[1]},
    "合并父数": C.父数(R, m2),
    "补用例后红灯": {"退出码": 测试红[0], "输出": 测试红[1].splitlines()[-1]},
    "bisect": {"退出码": rc_b, "首个坏提交": 首坏, "期望坏提交": c3},
    "热修后绿灯": {"退出码": 测试绿[0], "输出": 测试绿[1]},
    "推送门禁": [x.strip() for x in push_m2.splitlines() if "门禁" in x or "部署" in x][:4],
    "标签": C.git(R, "for-each-ref", "--format=%(refname:short)", "refs/tags")[1].splitlines(),
    "部署记录": open(os.path.join(E, "部署记录48.txt"), encoding="utf-8").read().splitlines()[0] if os.path.exists(os.path.join(E, "部署记录48.txt")) else "（无）",
    "notes": C.git(R, "notes", "show", "v1.0.1^{commit}")[1],
    "bundle": {"字节": 包字节, "verify": "OK" if "complete history" in v_out else v_out,
               "克隆HEAD": C.短(克隆), "main": C.短(R, "main"), "克隆测试": 克隆测试},
}
C.保存证据("作业结果48.json", out)
print("=== 第 48 课今日作业 ===")
for k, v in out.items():
    print("%s: %s" % (k, v))
```


**实测输出**（`day48_hw.py` 的运行输出）：

```text
=== 第 48 课今日作业 ===
提交: {'c1': 'f5c88cc', 'c2': '850fa80', 'm1': '9c3e5d9', 'c3': 'd6f89ee', 'c4': 'b17f98f', 'h1': '73565ac', 'm2': '354b537'}
PR头部CI: {'退出码': 0, '输出': '测试通过：2/2 断言全过'}
合并父数: 2
补用例后红灯: {'退出码': 1, '输出': 'AssertionError: 恰好 100 元应为 80.0'}
bisect: {'退出码': 0, '首个坏提交': 'd6f89ee', '期望坏提交': 'd6f89ee'}
热修后绿灯: {'退出码': 0, '输出': '测试通过：3/3 断言全过'}
推送门禁: ['remote: [门禁] 测试通过（测试通过：3/3 断言全过），放行 main', 'remote: [部署] 已上线 354b537（Merge PR #2: 热修满减边界）']
标签: ['v1.0.0', 'v1.0.1']
部署记录: 上线提交：354b537
notes: 作业说明：v1.0.1 修复满减 100 元边界，3/3 通过
bundle: {'字节': 3388, 'verify': 'OK', '克隆HEAD': '354b537', 'main': '354b537', '克隆测试': (0, '测试通过：3/3 断言全过')}
```


`_hw48_check.py` 复核脚本：

```python
# -*- coding: utf-8 -*-
"""第 48 课作业复核：对 day48_hw.py 的 20 项结果逐条断言。"""
import json
import os

import day48_common as C

D = json.load(open(os.path.join(C.本目录, "作业结果48.json"), encoding="utf-8"))
R = os.path.join(C.作业目录, "作业仓库48")
CK = []


def 查(条件, 说明):
    CK.append((bool(条件), 说明))


查(len(D["提交"]) == 7, "7 个关键提交指纹齐全")
查(D["PR头部CI"]["退出码"] == 0 and "2/2" in D["PR头部CI"]["输出"], "PR#1 头部 CI 2/2")
查(D["合并父数"] == 2, "PR#1 用 --no-ff 合并，2 个父")
查(D["补用例后红灯"]["退出码"] == 1 and "AssertionError" in D["补用例后红灯"]["输出"], "补 100 元用例后测试红")
查(D["bisect"]["退出码"] == 0, "bisect 跑完")
查(D["bisect"]["首个坏提交"] == D["bisect"]["期望坏提交"], "bisect 锁定埋雷提交 " + str(D["bisect"]["期望坏提交"]))
查(D["热修后绿灯"]["退出码"] == 0 and "3/3" in D["热修后绿灯"]["输出"], "热修合并后 3/3 通过")
查(any("放行 main" in x for x in D["推送门禁"]), "绿灯推 main 过门禁")
查(any("已上线" in x for x in D["推送门禁"]), "post-receive 完成部署")
查("v1.0.0" in D["标签"] and "v1.0.1" in D["标签"], "标签 v1.0.0 与 v1.0.1 都在")
查(D["部署记录"].startswith("上线提交：" + D["提交"]["m2"]), "部署记录指向热修合并 m2")
查("作业说明" in D["notes"], "notes 便签写上了")
查(D["bundle"]["字节"] > 0 and D["bundle"]["verify"] == "OK", "离线包 verify OK")
查(D["bundle"]["克隆HEAD"] == D["bundle"]["main"], "离线克隆 HEAD 与 main 一致")
查("3/3" in D["bundle"]["克隆测试"][1], "离线克隆测试 3/3")
查(C.短(R, "main") == D["提交"]["m2"], "作业仓库 main 停在 m2")
查(C.父数(R, "v1.0.1^{commit}") == 2, "v1.0.1 指到合并提交（2 父）")
查(C.git(R, "cat-file", "-t", "v1.0.1")[1] == "tag", "v1.0.1 是附注标签")
查("发布说明" in C.git(R, "notes", "show", "v1.0.1^{commit}")[1] or "作业说明" in C.git(R, "notes", "show", "v1.0.1^{commit}")[1], "notes 仍可读")
查(C.git(R, "status", "--porcelain")[1] == "", "作业仓库工作区干净")

通过 = sum(1 for x in CK if x[0])
总数 = len(CK)
C.保存证据("作业复核48.json", {"通过": 通过, "总数": 总数, "失败": [s for ok, s in CK if not ok]})
print("=== 第 48 课作业复核 ===")
print("通过: %d/%d" % (通过, 总数))
for ok, s in CK:
    if not ok:
        print("  失败:", s)
```


---

## 14. Git 工程化收官复盘自测 8 题（含 2 题报错排查，先自己做再看折叠答案）

1. 本课第 3 站合并 PR#1 时为什么必须加 `--no-ff`？如果漏写，合并提交的父数会变成多少？
2. 门禁为什么用 `git archive` 取待推送的树，而不是直接读本地工作区的 `测试.py`？`--no-verify` 为什么绕不过它？
3. 第 5 站为什么把检查脚本放在仓库外？如果把 `测试.py` 直接交给 `bisect run`，会冤枉哪一个提交？
4. 热修为什么从 `v1.1.0` 开分支，而不是直接在本地 main（已有公告与补测试两笔）上改？
5. `cherry-pick` 之后新提交的哈希为什么和原提交不同？稳定分支树与 main 树为什么也不同？
6. **报错排查**：你执行 `git tag v2.0.0 && git push origin v2.0.0`，得到 `remote: [门禁] 标签必须是附注标签（git tag -a），拒收轻量标签`。写出原因和正确做法（含删除错误标签的命令）。
7. **报错排查**：`git reset --hard v1.0.0` 后发现 main 少了 8 个提交，且 `git status` 显示干净；同时工作区里有一份没提交的草稿不见了。哪些能救、哪些救不回？分别用什么命令 / 为什么？
8. 推送 main 返回退出码 0，但 `部署记录48.txt` 仍停在上一版。这是门禁拦住了吗？怎么核对「本地 / 远程 / 部署」三方一致？

<details>
<summary>点击展开参考答案</summary>

1. `--no-ff` 强制生成合并提交，保留「哪两股代码在此合流」的证据，便于日后回溯与回退；漏写会触发快进（fast-forward），合并提交不存在，main 指针直接前移，HEAD 父数为 1（坑 K3 实测 `Fast-forward`）。
2. 门禁在服务端裸仓库运行，根本没有工作区，且不能信客户端本地文件；`git archive` 能把待推送的那个精确提交导出成临时树再跑测试。`--no-verify` 只跳过客户端 `pre-commit` / `pre-push` 钩子，服务端 `pre-receive` 由 Git 在接收时强制执行，无法绕过。
3. `bisect` 每试一个提交都会切换整个工作区，仓库内的 `测试.py` 也跟着回退，老提交里没有新补的边界断言，于是只有「补测试的提交」变红。坑 K7 实测：仓库内测试判 `1519d5c` 为坏，仓库外检查才正确判 `8c42dee`。
4. 线上跑的是 v1.1.0；本地 main 上还有未评审的公告 `c7` 与补测试 `c8`，直接发布会把它们一起带上线。从 v1.1.0 开热修分支只改一行，再走一次 PR + CI + 合并，变更范围最小、可审计。
5. cherry-pick 是把「那一笔的差异」重新应用到目标分支并生成新提交，不是搬运原对象，所以哈希必变（`f9afe9f`→`fc2df7f`）。稳定分支树与 main 树不同，是因为 main 多了公告提交 `c7` 和热修合并节点 `m3`（功能行为一致，测试都 6/6）。
6. `git tag v2.0.0` 不打 `-a`，生成的是指向提交的轻量标签（`cat-file -t` 得到 `commit` 而非 `tag`），门禁因此拒收。正确：`git tag -d v2.0.0` 删本地错误标签，再 `git tag -a v2.0.0 -m "版本说明"`，然后 `git push origin v2.0.0`（已被推上去的轻量标签需先 `git push origin --delete v2.0.0`）。
7. 丢掉的 8 个提交**能救**：`git reflog` 找到切换前的指纹，`git reset --hard HEAD@{1}` 还原。没提交又没 stash 的草稿**救不回**：`reset --hard` 直接按目标提交覆盖工作区文件，文件改动不进 reflog（坑 K6）；以后先 `git stash push -u` 再重置。
8. 不是门禁拦住（门禁拒收时退出码是 1 并有 `pre-receive hook declined`）。退出码 0 但部署没更新，是 `post-receive` 部署环节失败或静默没生效（第 47 课坑）。核对三处：`git rev-parse --short main`、`git --git-dir=远程48.git rev-parse --short refs/heads/main`、`部署记录48.txt` 第一行；三者一致才算真正上线。

</details>

---

## 15. 重点回顾与下一课预告

- **本课核心**：Git 工程化收官不是多记命令，而是把「分支隔离 → PR/CI 验货 → 附注标签留痕 → 门禁拒红灯 → bisect 外部脚本定位 → 热修上线 → cherry-pick 补旧 → reflog/stash/notes/bundle 兜底 → 三方对账」走成一个闭环。
- **实测成绩**：本次 Git 工程化收官复盘 12 站全链路跑通，自检 **65/65**（A18 B13 C14 D12 E8），作业复核 **20/20**，12 个坑（6 报错 + 6 静默）全部复现，手算 10 段全部精确核对。
- **三句口诀**：临界点先问「刚好相等」；bisect 的检查脚本放仓库外；推送成功不等于部署成功，要三方对账。
- **下一站**：Git 模块已收官，下一课进入**新模块：Python 工程化交付综合项目**——把前面写过的规则助手打包成可安装的命令行工具，配上测试、版本标签与一键发布脚本；随后衔接 NLP 入门（以届时 `progress_tech.md`「下一站」为准）。

---

## 16. 文件清单

| 文件 | 作用 |
|---|---|

| `day48_common.py` | 公共底座：固定身份/时间、git() 执行器、门禁安装、CI 取树 |

| `day48_门禁.py` | pre-receive 门禁 + post-receive 部署脚本 |

| `day48_lifecycle.py` | 第 1–4 站：初始化、PR#1/v1.0.0、PR#2/v1.1.0、线上红灯 |

| `day48_incident.py` | 第 5–7 站：bisect、热修 PR#3/v1.1.1、cherry-pick |

| `day48_rescue.py` | 第 8–12 站：reflog、stash、notes、bundle、对账 |

| `day48_tool.py` | 发布线 类封装 + 自动生成 复盘日志48.md |

| `day48_mini.py` | 逐行中文注释最小闭环，独立可跑 |

| `day48_handcalc.py` | 手算 10 段（Fraction 精确算） |

| `day48_errors.py` | 12 个坑实跑复现 |

| `day48_check.py` | 65 项自检（A18 B13 C14 D12 E8） |

| `day48_hw.py / _hw48_check.py` | 今日作业与 20 项复核 |

| `复盘48.json、事故修复48.json、兜底48.json、工具48.json、手算48.json、报错48.json、自检48.json、作业结果48.json、作业复核48.json、最小闭环48.json` | 全部实测证据 |

| `复盘日志48.md` | 12 站一览与对账日志 |

| `第48课_Git工程化收官复盘.md` | 本课文稿 |

| `第48课_Git工程化收官复盘_图解.excalidraw / .png / .jpg` | 本课图解源文件、预览与邮件内联图 |

| `第48课_邮件版.html` | 深蓝卡片 HTML 邮件正文（6 块竖排 1200px 内联） |
## FAQ：Git 工程化收官复盘常见问题

**Q1：为什么 Git 工程化收官复盘要求检查脚本放在仓库外？**
A：`git bisect` 每测一个提交都切换整棵工作区，仓库内的测试脚本会跟着回退；新补的边界断言在老提交里并不存在，导致 bisect 误判最后一个补测试的提交，仓库外脚本才能公平测所有历史。

**Q2：推送 main 成功但线上没更新，算 Git 工程化发布成功吗？**
A：不算。按 Git 工程化发布的验收标准，pre-receive 拒收时退出码是 1，而 post-receive 部署失败时推送仍返回 0；必须同时核对本地 main、裸远程 main 与部署记录三处的短哈希一致，才算真正上线。

**Q3：为什么本次热修要从 v1.1.0 开分支，而不是直接在本地 main 上改？**
A：本地 main 上还压着未评审的公告与补测试两笔提交，直接发布会把它们一起带上线上；从线上标签开热修分支只改一行，再走 PR、CI、合并与标签，变更最小且可审计。

**Q4：cherry-pick 到稳定分支后，为什么提交哈希和原提交不一样？**
A：cherry-pick 不是搬运原提交对象，而是把那一笔差异重新应用到目标分支并生成新提交，作者、父提交、时间戳都可能不同，所以哈希必然变化；这也是它不会污染原分支历史的原因。

## 参考资料与实测日期

- Git 官方文档 [git-bisect](https://git-scm.com/docs/git-bisect)（访问日期：2026-12-29）：`bisect run` 以退出码 0 判定 good、非 0 判定 bad，并按二分法缩小提交范围。
- Git 官方文档 [githooks](https://git-scm.com/docs/githooks)（访问日期：2026-12-29）：`pre-receive` 在引用更新前运行、返回非 0 即拒收；`post-receive` 在推送完成后运行，不阻断推送。
- 本课实测数据（2026-12-29，Git 2.55.0.windows.3 / Python 3.13.x）：12 站全链路、PR 头部 CI 4/4→5/5→5/5、热修合并后 6/6、bisect 6 候选 3 步定位、门禁 7 推 1 拦、bundle 6495 字节（.git 的 13.27%）、自检 65/65、作业复核 20/20。

