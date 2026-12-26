---
title: "第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口，从「会跑的函数」变成「能访问的服务」"
url: "/py-tech-stack/40-http-api/"
slug: "40-http-api"
date: 2026-12-21T00:00:07+08:00
description: "给留言小助手接上 HTTP API：把 handle() 装进三个窗口，从「会跑的函数」变成「能访问的服务」：只要跨进程/跨网络传文字，长度一律用字节数。"
categories:
  - Python技术栈
tags:
  - 函数
  - HTTP API
  - Python技术栈
lesson: 40
seo:
  images:
    - "/images/lessons/py-tech-stack/40-http-api-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `作业结果40.json`、`对账40.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（1/6）](/images/lessons/py-tech-stack/40-http-api-01.webp)

---

> 本课定位：**Python 进阶④ 综合项目**，也是「Python 进阶」阶段的收官课。前面 39 课里，你手里已经有三样东西：[第 32 课](/py-tech-stack/32-nlp/)的 `handle(mid, text)`（一句话进、一条记录出）、第 33–36 课的服务层与 HTTP 门面（`BaseHTTPRequestHandler` + `ThreadingHTTPServer` + `ChatService`）、[第 39 课](/py-tech-stack/39-sql/)的 [SQLite](/py-tech-stack/38-sqlite-sqlite3/) 仓库类（`留言仓库` / `历史仓库` / `助手历史` 表 / UPSERT）。本课把这三样接成一条线：**对外只开三个窗口——`POST /ask`、`GET /history`、`GET /stats`**，任何会发 HTTP 请求的程序（网页、手机、另一个脚本、定时任务）都能来问、来查、来看体检报告。全程只用标准库，代码全部在本机 Python 3.13.14 实跑，文中输出就是真实输出。

## 一句话说清本课的「最小可验证闭环」

**先跑 `python day40_build.py` 看到 `留言库40.db`（19 条助手历史，journal_mode = wal）；再跑 `python day40_client.py` 看到 5 条 `POST /ask` 全部 `[200]`、`GET /history?limit=3` 返回 `total=24`、`GET /stats` 返回 `留言：总数 40 ｜ 回复 10 ｜ 未回复 30 ｜ 提及退款 8 ｜ 平均 17.40 字`。** 这三个数字一出来，闭环就跑通了——后面的并发、对账、手算、21 个坑、70 条自检，全是往这个闭环上加护栏。

## 生活化引入：办事员一直住在办公室里，今天给他开三个窗口

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（2/6）](/images/lessons/py-tech-stack/40-http-api-02.webp)

小区团购的团长有个「小助手」：你递一句话给它，它告诉你去哪条专线（办事 / 反馈 / 反问 / 闲聊）、给出回复、顺手把这次服务记进账本。

但前 39 课，这个小助手一直像**住在办公室里的办事员**：只有你自己（或你自己的脚本）能走到他桌前说话，别人想用，得把整套 Python 代码拷过去。

第 40 课做的事，就是**在办事处临街的墙上开三个窗口**：

| 窗口 | 牌子 | 你递进去什么 | 他递出来什么 | 像生活里的什么 |
|---|---|---|---|---|
| 窗口 1 | `POST /ask` | 一句话 + 可选的编号 | 路由、意图、情感、步骤、工具、回复、耗时 | 取号提问窗口：递张纸条，拿回一张回执 |
| 窗口 2 | `GET /history` | 筛选条件（路由 / 关键词 / 条数 / 偏移） | 符合条件的历史记录 + 总条数 | 档案查询窗口：说「查差评里带退款的，最近 2 条」，他翻账本给你 |
| 窗口 3 | `GET /stats` | 什么都不用递 | 留言库概况 + 标签统计 + 历史统计 + 服务体检 | 门口那块「今日体检牌」：多少人、多少回复、平均多久、哪个工具最忙 |

窗口不是新东西，它只是把**已有的三件事**（第 32 课的 `handle()`、第 39 课的 SQLite 查询、第 33 课的 HTTP 写法）用一层「协议外壳」包起来。**外壳管协议（路径、方法、[JSON](/py-tech-stack/10-json/)、状态码），里子管业务（调谁、查什么、怎么记账）**——这句话是本课所有代码的总纲。

### 和第 33 课的 `/api/chat` 比，多了什么

| 对比项 | 第 33 课 `day33_server.py` | 第 40 课 `day40_api.py` |
|---|---|---|
| 接口 | `/api/chat`、`/api/health`、`/api/stats` | `/ask`、`/history`、`/stats` |
| 回复内容 | 只有 `route / intent / reply` | 多了 `sentiment / steps / tools / saved`（反馈情感、办事步骤、用了哪些工具） |
| 历史记录 | 不落库（进程重启就没了） | 每条 `/ask` 都 UPSERT 进 SQLite `助手历史`，重启还在 |
| 查询历史 | 没有 | `GET /history` 支持 `route`、`q`、`limit`、`offset`，可搜索可翻页 |
| 统计 | 只有服务自身计数 | 留言库概况 + 标签统计 + 历史路由 / 情感 / 工具 + 服务计数，全实时查库 |
| 多线程写库 | 不涉及写库 | 每请求独立连接 + WAL + `busy_timeout`，10 线程并发写 40 条不报错、不丢数 |

一句话记住：**第 33 课学会「把[函数](/py-tech-stack/08-def/)挂到网上」，第 40 课学会「把整个小助手的业务（问、查、统计）挂到网上，并且经得起并发、对账和报错」。**

## 本课构建顺序路线表（共 10 站，约 90 分钟）

按「最小可验证闭环」排的构建顺序：**先让库和业务层能跑（第 1–2 站），再套 HTTP 外壳（第 3 站），再用真客户端打一遍（第 4 站），最后才是并发、对账、手算、坑、自检、报告。** 不要按文件顺序平铺，也不要一上来就读 `day40_api.py` 的全部细节。

| 站 | 解决什么问题 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 本课数据从哪来、怎么不弄坏第 39 课 | `day40_build.py`：复制 `留言库39.db` → `留言库40.db`，切 WAL | 看到 5 表 19 行历史、`journal_mode = wal` | 3 分钟 |
| 2 | 业务逻辑放哪，HTTP 层别碰 [SQL](/py-tech-stack/39-sql/) | `day40_service.py`：`助手服务.ask / history / stats` | 直接跑业务层看到 `(200, {...})` 与留言 40/10/30/8/17.4 | 12 分钟 |
| 3 | 怎么让外面的程序通过 HTTP 访问 | `day40_api.py`：路由[分发](/py-tech-stack/36/)、JSON 读写、状态码、访问[日志](/py-tech-stack/33/) | 起服务后 `curl`/浏览器/客户端能拿到 200 | 15 分钟 |
| 4 | 三个窗口一起跑通是什么样 | `day40_client.py`：5 条 `/ask` + 9 条 `/history` + `/stats` + 14 条错误 + 幂等 + 重启 | 输出里 5 个 `[200]`、`total=24`、`留言：总数 40` | 10 分钟 |
| 5 | 10 个线程同时来问会不会写坏库 | `day40_concurrency.py`：串行 40 vs 并发 40 + 同 id 并发 | 状态码全 200、历史 99 行、同 id 只多 1 行 | 8 分钟 |
| 6 | HTTP 返回的数字和库里对得上吗 | `day40_verify.py`：17 项口径对账 | `全部一致？ True` | 5 分钟 |
| 7 | 字节、分页、占比、吞吐怎么手算 | `day40_handcalc.py`：10 段手算 | 10 段全部「手算 == 程序」 | 8 分钟 |
| 8 | 哪些地方会报错、哪些不报错但结果错 | `day40_errors.py`：21 个坑真实复现 | 看到 405/404/400/413/411 与静默错 | 10 分钟 |
| 9 | 怎么证明整课真的对 | `day40_check.py`：70 条断言 | `自检结果：70 / 70 项通过` | 4 分钟 |
| 10 | 怎么把结果交差、作业怎么验 | `day40_report.py`、`day40_hw.py`、`_hw40_check.py` | `作业复核：29 / 29 项通过`、`报告40.md` | 15 分钟 |

## 整体架构：三层，一层只管一件事

```text
                 浏览器 / 手机 / 另一个脚本 / curl
                              │  HTTP 请求
                              │  POST /ask   {"text": "番茄还有货吗？", "id": "T001"}
                              │  GET  /history?limit=3&route=task&q=退款
                              │  GET  /stats
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 第 3 站  day40_api.py   HTTP 门面（只管「协议」）                      │
│   BaseHTTPRequestHandler + ThreadingHTTPServer                       │
│   • 路径对不对（404）  • 方法对不对（405 + Allow）                     │
│   • Content-Length 有没有 / 是不是数字 / 超没超 4096（411 / 400 / 413）│
│   • 请求体是不是 UTF-8、是不是 JSON 对象、有没有 text 键（400）         │
│   • 查询参数转整数、封顶（limit=999 → 50）                            │
│   • 任何未捕获异常 → 500 JSON + 访问日志                              │
└──────────────────────────────────────────────────────────────────────┘
                              │  调用 Python 方法（不经过网络）
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 第 2 站  day40_service.py   业务层「助手服务」（只管「业务」）          │
│   • ask(text, mid)    校验 text 类型/空/长度 → 调 handle() → UPSERT 落库 │
│   • history(...)      拼 WHERE（route / q 转义 LIKE）→ COUNT + 分页查询  │
│   • stats()           留言概况 + 标签统计 + 历史路由/情感/工具 + 服务计数 │
│   • 每请求一条新 SQLite 连接，用完就关（线程安全）                      │
│   • 统一错误形状 {"ok": false, "code": "...", "error": "..."}          │
└──────────────────────────────────────────────────────────────────────┘
               │                              │
               ▼                              ▼
┌────────────────────────────┐   ┌──────────────────────────────────────┐
│ 第 32 课 assistant34.handle │   │ 第 39 课 SQLite 仓库                  │
│   路由 → 办事 / 反馈 / 反问 / 闲聊 │   │  day39_store.留言仓库 / 历史仓库 / 表  │
│   返回 route/intent/reply/detail │   │  留言 40 / 回复 10 / 助手历史 19+     │
└────────────────────────────┘   └──────────────────────────────────────┘
```

**为什么非要分三层？** 因为每层坏的方式不一样：协议层坏，是状态码错（该 405 给了 404）；业务层坏，是不报错但数字错（少算 1 条、注入 6 行）；存储层坏，是锁住、丢数、跨线程报错。**分层之后，排错时先看状态码定位到哪一层，再看那一层的日志，不用满屏找。**

---

## 第 1 站：建库 `day40_build.py`——复制一份 40 号库，切到 WAL（约 3 分钟）

### 这一步解决什么问题

第 39 课的 `留言库39.db` 是历史证据：40 条留言、10 条回复、19 条助手历史、2 条运行日志。第 40 课会往 `助手历史` 里写新记录，**不能直接改 39 号库**（否则以后回看第 39 课的输出，数字全变了）。所以先复制一份，改名 `留言库40.db`，再切到 WAL 模式，为后面的多线程同时写做准备。

### 新增或改动了什么

- 新增 `day40_build.py`：`准备库(db_path=None)` 负责复制 + 切 WAL；`main()` 打印表行数、日志模式、`integrity_check`、目录（表 / 视图 / 索引）与历史最后 3 行。
- 复制前先删掉目标库可能残留的 `-wal` / `-shm` 旁路文件，保证每次从干净的 39 号库开始。
- 其他脚本（并发 / 对账 / 报错 / 自检 / 作业）都调 `准备库("各自的.db")`，各用各的副本，**互不污染主库**。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_build.py —— 第 40 课·第 1 站：准备本课要用的库「留言库40.db」

做法很朴素：把第 39 课做好的 留言库39.db 原样复制一份，改名 留言库40.db，
再把日志模式切到 WAL（Write-Ahead Logging，预写日志），为后面的「多线程同时写」做准备。

为什么复制而不是直接改 留言库39.db？
    第 39 课的产物是历史证据，保持原样；本课所有新增请求都写进 40 号库，互不污染。

运行：python day40_build.py
"""
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "留言库39.db")
DB = os.path.join(HERE, "留言库40.db")

def 准备库(db_path=None):
    """把 留言库39.db 复制成一份全新的库并切到 WAL；默认 留言库40.db，返回目标路径。"""
    dest = db_path or DB
    if not os.path.exists(SRC):
        raise SystemExit("缺少 留言库39.db，请先运行 python day39_build.py")
    # 复制前先清掉目标库可能残留的 WAL 旁路文件，保证每次从干净的 39 号库开始
    for suffix in ("", "-wal", "-shm"):
        p = dest + suffix
        if os.path.exists(p):
            os.remove(p)
    shutil.copyfile(SRC, dest)
    conn = sqlite3.connect(dest)
    conn.execute("PRAGMA journal_mode = WAL")     # 返回切换后的模式名：wal
    conn.execute("PRAGMA busy_timeout = 5000")    # 别的连接正在写时，最多等 5000 毫秒
    conn.close()
    return dest

def main():
    准备库()
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA busy_timeout = 5000")
    cur = conn.cursor()

    print("=" * 64)
    print("建库完成：", os.path.basename(DB), "｜ %.1f KB" % (os.path.getsize(DB) / 1024))
    print("=" * 64)
    for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"):
        n = cur.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        print("  表 %-6s → %2d 行" % (t, n))
    print("  journal_mode =", cur.execute("PRAGMA journal_mode").fetchone()[0])
    print("  busy_timeout =", cur.execute("PRAGMA busy_timeout").fetchone()[0], "毫秒")
    print("  integrity_check =", cur.execute("PRAGMA integrity_check").fetchone()[0])
    print()
    print("sqlite_master 目录（type | name）：")
    for typ, name in cur.execute(
            "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"):
        print("  %-6s | %s" % (typ, name))
    print()
    print("助手历史最后 3 行（按编号）：")
    for r in cur.execute(
            "SELECT 消息编号, 路由, 意图, 情感, 步骤数, 工具 FROM 助手历史 ORDER BY 消息编号 DESC LIMIT 3"):
        print(" ", r)
    conn.close()

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
================================================================
建库完成： 留言库40.db ｜ 60.0 KB
================================================================
  表 留言     → 40 行
  表 标签说明   →  2 行
  表 回复     → 10 行
  表 助手历史   → 19 行
  表 运行日志   →  2 行
  journal_mode = wal
  busy_timeout = 5000 毫秒
  integrity_check = ok

sqlite_master 目录（type | name）：
  index  | idx_历史_路由
  index  | idx_回复_留言编号
  index  | idx_留言_标签
  table  | 助手历史
  table  | 回复
  table  | 标签说明
  table  | 留言
  table  | 运行日志
  view   | v_标签统计
  view   | v_留言概览

助手历史最后 3 行（按编号）：
  ('M19', 'chat', '', '', 0, '')
  ('M18', 'chat', '', '', 0, '')
  ('M17', 'feedback', '', '好评', 0, '')
```

### 代码拆解

1. **`shutil.copyfile(SRC, dest)`**：整文件复制，不复制权限/元数据。SQLite 数据库就是一个普通文件，复制它等于复制整间账本柜；但如果库正在被写，复制出来的可能是「半页」状态——所以本课所有复制都发生在没有连接打开的时候。
2. **`PRAGMA journal_mode = WAL`**：默认的日志模式叫 `delete`（回滚日志：写之前先把旧页抄一份到 `-journal` 文件，写完删掉）。WAL 叫「预写日志」：新内容先追加到 `-wal` 文件，读的人可以继续读旧页，写的人不挡读的人；等检查点（checkpoint）时再合并回主文件。切到 WAL 后，目录里会多出 `留言库40.db-wal` 和 `留言库40.db-shm` 两个旁路文件，**连接全部关闭后会自动合并并删掉**。本课第 5 站 10 线程并发写不报 `database is locked`，一半功劳是 WAL + `busy_timeout`。
3. **`PRAGMA busy_timeout = 5000`**：别的连接正在写时，最多等 5000 毫秒再报「数据库被锁」。SQLite 同一时刻只允许一个写者，但允许排队；不设等锁时间，第二个写者会立刻收到 `OperationalError: database is locked`。
4. **`PRAGMA integrity_check`**：整库体检，返回 `ok` 表示页结构没坏。建完库先体检一次，比等到查询报错再查省事。
5. **为什么输出里表是 5 张、视图 2 个、索引 3 个**：全是第 39 课 `留言库39.db` 里带来的；本课**一行表结构都没改**，只加数据（新 `/ask` 的消息）和换日志模式。这就是「复用第 39 课」的真实含义：不是重写，是接着用。

### 数学与英语小课堂 1：字节、UTF-8 与状态码

**字节（byte）vs 字符（character）**：你看到的「番」是 1 个字符，但电脑存它要按 UTF-8 编码变成 3 个字节（`E7 95 AA`）。英文数字 1 个字符 = 1 字节；中文常用字 1 个字符 = 3 字节。所以：

| 内容 | 字符数 | UTF-8 字节数 | 说明 |
|---|---|---|---|
| `abc` | 3 | 3 | ASCII 1 字符 1 字节 |
| `番茄` | 2 | 6 | 2 × 3 |
| `番茄还有货吗？` | 7 | 21 | 7 × 3，含中文问号也是 3 字节 |
| `{"text": "番茄"}` | 13 | 17 | 外壳 11 字节 + 中文 6 字节 = 17 |

> 记住：**HTTP 的 `Content-Length` 永远写字节数，不写字数。** 第 8 站坑 12 会亲眼看到「写字数」把请求截断成 `BAD_ENCODING`。

**HTTP 状态码（status code）五大类**，背口诀「**1 信息、2 成功、3 重定向、4 你错、5 我错**」：

| 开头 | 含义 | 本课会遇到的 | 生活类比 |
|---|---|---|---|
| 2xx | 成功 | `200 OK` | 事办成了，回执给你 |
| 3xx | 重定向（换个地址） | 本课不用 | 窗口贴条「搬到隔壁」 |
| 4xx | 客户端错（你递的材料不对） | `400` 参数/JSON 错、`404` 地址不存在、`405` 方法不对、`411` 缺长度、`413` 太大 | 表格填错、走错窗口、递了个空盒子 |
| 5xx | 服务端错（我这边崩了） | `500 INTERNAL` | 办事员自己晕倒了（但会留编号） |

**英语术语先混个脸熟**（第 2 站会再用到）：

| 英文 | 大白话 | 在本课指什么 |
|---|---|---|
| API（Application Programming Interface） | 程序之间说话的约定 | 三个窗口的地址、参数、返回格式 |
| endpoint（端点） | 一个具体的窗口地址 | `/ask`、`/history`、`/stats` |
| request / response | 请求 / 响应 | 你递进去的 / 他递出来的 |
| header / body | 请求头 / 请求体 | `Content-Length` 在头里，`{"text": ...}` 在体里 |
| JSON | 一种「键: 值」的文字格式 | 请求和响应都用它 |
| idempotent（幂等） | 做 1 次和做 N 次结果一样 | 同一个 id 重发 `/ask`，历史行数不变 |

### 验证点（30 秒）

打开 `code/留言库40.db` 所在的 `code/` 目录，跑：

```text
python day40_build.py
```

必须看到这三行：`表 助手历史   → 19 行`、`journal_mode = wal`、`integrity_check = ok`。少一行都别往下走——库不对，后面全白搭。

### 小练习（1 分钟）

1. 用一句话回答：为什么第 40 课不直接往 `留言库39.db` 里写新消息？
2. 心算：`"退款到账了吗？"` 一共 7 个中文字符（含问号），UTF-8 占几个字节？

<details>
<summary>答案</summary>
1. 因为 39 号库是第 39 课的历史证据，直接写会让第 39 课的输出（历史 19 行、运行日志 2 行）失真；复制一份 40 号库，既保留证据又能放心做实验，而且每跑一次 `day40_build.py` 都能从干净的 19 行重新开始。
2. 7 × 3 = 21 字节。
</details>

---

## 第 2 站：业务层 `day40_service.py`——把「调小助手 + 写库 + 查库 + 统计」收进一个类（约 12 分钟）

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（3/6）](/images/lessons/py-tech-stack/40-http-api-03.webp)

### 这一步解决什么问题

如果没有这一层，`day40_api.py` 里就会同时出现：读 JSON、校验 text、调 `handle()`、拼 SQL、算统计、拼错误 JSON……所有事挤在一个文件里，**协议和业务缠在一起**。以后想换个 HTTP 框架（比如第 35 课的 Flask / FastAPI），或者想在命令行直接调业务，就得把代码拆开重抄一遍。

所以先把业务收进 `class 助手服务`：它不知道 HTTP 是什么，只知道「给我一段文字，我返回状态码 + 字典」；它也不知道路由怎么分发，只对外提供三个方法：`ask()`、`history()`、`stats()`。

### 新增或改动了什么

| 位置 | 内容 | 解决什么问题 |
|---|---|---|
| `UPSERT` 常量 | 与第 39 课 `历史仓库.记一批` 同一条 UPSERT SQL | 同一个 `id` 重发只更新、不新增行（幂等） |
| `class APIError` | 带 `http_status / code / message` 的异常 | 预料之中的错（空消息、太长）用异常抛出，由 `ask()` 统一转成字典 |
| `_行转记录(r)` | 数据库中文列名 → API 英文字段名，`工具` 字符串 → 列表 | 对外契约稳定，外部程序不用关心中文列名 |
| `_连接()` | 调第 39 课 `S.连接()` + `PRAGMA busy_timeout = 5000` | 每个请求一条独立连接，多线程下不撞「连接跨线程」 |
| `ask()` | 三道校验 → `handle()` → 计时 → UPSERT → 返回 200 / 400 / 413 / 500 | 核心业务：一句话进，一条记录出，顺手落账 |
| `history()` | 校验 `limit/offset/route/q` → 拼 WHERE → COUNT + 分页 SELECT | 支持过滤、搜索（LIKE 转义）、分页、封顶 |
| `stats()` | 留言概况 + 标签统计 + 历史路由/情感/工具 + 服务计数 | 一次请求看全貌，全部实时查库，不缓存旧数 |
| `_计数()` + `_lock` | 用 `threading.Lock` 保护计数器「读-改-写」 | 多线程同时 `/ask` 时计数不丢 |

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_service.py —— 第 40 课·第 2 站：业务层「助手服务」

HTTP 层只管协议（路径、方法、JSON、状态码），真正干活的是这个类：
    ask(text, mid=None)                      → 调第 32 课 handle() + 写 助手历史（UPSERT）
    history(limit, offset, route, q)         → 查 助手历史（过滤 / 搜索 / 分页）
    stats()                                  → 留言库体检 + 助手历史统计 + 服务自身计数

三条设计原则（每条都对应后面一个坑）：
    1. 每个请求开自己的连接、用完就关 → ThreadingHTTPServer 多线程下不会撞「连接跨线程」
    2. 参数一律用 ? 占位；LIKE 的 % _ \\ 先转义 → 防注入、防通配符误伤
    3. 任何异常都在这里接住，转成统一形状 {"ok": false, "code": ..., "error": ...} → 不把堆栈甩给用户
"""
import sqlite3
import threading
import time

import day39_store as S
from assistant34 import handle as 小助手handle   # 第 32 课 handle() 的包化版（assistant34 v2.2.0）

# 与第 39 课 历史仓库.记一批 里同一条 UPSERT：同一条消息重发不会多出一行
UPSERT = """
    INSERT INTO 助手历史
        (消息编号, 输入, 路由, 意图, 情感, 回复, 步骤数, 工具, 耗时毫秒, 写入时间)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))
    ON CONFLICT(消息编号) DO UPDATE SET
        输入 = excluded.输入, 路由 = excluded.路由, 意图 = excluded.意图, 情感 = excluded.情感,
        回复 = excluded.回复, 步骤数 = excluded.步骤数, 工具 = excluded.工具,
        耗时毫秒 = excluded.耗时毫秒, 写入时间 = datetime('now', 'localtime')
"""

合法路由 = ("task", "feedback", "clarify", "chat")
最大消息字数 = 200          # 与第 33 课服务层一致：单条消息最多 200 字
历史默认条数 = 10
历史最大条数 = 50
关键词最长 = 50

class APIError(Exception):
    """预料之中的错：带 HTTP 状态码 + 给程序看的 code + 给人看的中文说明"""

    def __init__(self, http_status, code, message):
        super().__init__(message)
        self.http_status = http_status
        self.code = code
        self.message = message

def _行转记录(r):
    """数据库一行 → API 返回的一条（字段名用英文，方便外部程序读）。"""
    d = dict(r)
    return {
        "id": d["消息编号"],
        "input": d["输入"],
        "route": d["路由"],
        "intent": d["意图"] or "",
        "sentiment": d["情感"] or "",
        "reply": d["回复"],
        "steps": d["步骤数"],
        "tools": [t for t in (d["工具"] or "").split(",") if t],
        "elapsed_ms": d["耗时毫秒"],
        "written_at": d["写入时间"],
    }

class 助手服务:
    """把「小助手 + 留言库 + 历史表」包成一个线程安全的服务对象。"""

    def __init__(self, db_path, handler=None, service_name="day40-api"):
        self.db_path = db_path
        self.handler = handler or 小助手handle      # 默认第 32 课 handle()；测试时可换假函数
        self.service_name = service_name
        self.started_at = time.time()
        self._lock = threading.Lock()               # 保护下面几个计数器的「读-改-写」
        self.requests = 0
        self.ok_count = 0
        self.error_count = 0
        self.elapsed = []
        self.by_status = {}
        self._seq = 0                               # 自动生成消息编号用的序号

    # ---------- 内部小工具 ----------
    def _连接(self):
        """每个请求一条新连接：row_factory=Row + 外键开 + 等锁 5 秒。"""
        conn = S.连接(self.db_path)
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _计数(self, status, ms, ok):
        with self._lock:
            self.requests += 1
            if ok:
                self.ok_count += 1
            else:
                self.error_count += 1
            self.elapsed.append(ms)
            self.by_status[str(status)] = self.by_status.get(str(status), 0) + 1

    def _下一个编号(self):
        with self._lock:
            self._seq += 1
            return "A%04d" % self._seq

    # ---------- 业务 1：POST /ask ----------
    def ask(self, text, mid=None):
        """收到一句话 → 永远返回 (http_status, dict)，绝不把异常抛给 HTTP 层。"""
        t0 = time.perf_counter()
        rid = mid if mid else self._下一个编号()
        try:
            # 第 1 关：类型（JSON 里 text 可能是数字、列表、null）
            if not isinstance(text, str):
                raise APIError(400, "BAD_TYPE", "text 必须是字符串，收到的是 %s" % type(text).__name__)
            text = text.strip()
            # 第 2 关：空消息
            if text == "":
                raise APIError(400, "EMPTY_TEXT", "消息不能为空")
            # 第 3 关：长度
            if len(text) > 最大消息字数:
                raise APIError(413, "TOO_LONG", "消息太长（%d 字），上限 %d 字" % (len(text), 最大消息字数))

            # 干活：调第 32 课 handle()（内部走 路由 → 办事 / 反馈 / 反问 / 闲聊）
            rec = self.handler(rid, text)
            d = rec.get("detail") or {}
            ms = (time.perf_counter() - t0) * 1000

            # 落账：一条消息 UPSERT 进 助手历史（同一个 id 重发只更新，不新增行）
            conn = self._连接()
            try:
                with conn:
                    conn.execute(UPSERT, (
                        rid, text, rec["route"], rec.get("intent") or "",
                        d.get("sentiment") or "", rec["reply"],
                        int(d.get("n_steps") or 0),
                        ",".join(d.get("tools") or []),
                        round(ms, 3)))
            finally:
                conn.close()

            self._计数(200, ms, True)
            return 200, {
                "ok": True, "id": rid, "route": rec["route"],
                "intent": rec.get("intent") or "",
                "sentiment": d.get("sentiment") or "",
                "steps": int(d.get("n_steps") or 0),
                "tools": list(d.get("tools") or []),
                "reply": rec["reply"],
                "elapsed_ms": round(ms, 3), "saved": True,
            }

        except APIError as e:
            ms = (time.perf_counter() - t0) * 1000
            self._计数(e.http_status, ms, False)
            return e.http_status, {"ok": False, "id": rid, "code": e.code, "error": e.message}

        except Exception as e:
            # 没预料到的错：只回「内部错误 + 编号」，细节以后看日志
            ms = (time.perf_counter() - t0) * 1000
            self._计数(500, ms, False)
            return 500, {"ok": False, "id": rid, "code": "INTERNAL",
                         "error": "服务器内部错误（请求编号 %s）" % rid}

    # ---------- 业务 2：GET /history ----------
    def history(self, limit=历史默认条数, offset=0, route=None, q=None):
        """查历史：可按路由、按关键词过滤；limit/offset 分页；total 是过滤后的总条数。"""
        # 先校验查询参数（HTTP 层已经做过一次类型转换，这里再兜底）
        if not isinstance(limit, int) or limit < 1:
            raise APIError(400, "BAD_QUERY", "limit 必须是 >= 1 的整数")
        if limit > 历史最大条数:
            limit = 历史最大条数                    # 超过上限不报错，悄悄封顶到 50
        if not isinstance(offset, int) or offset < 0:
            raise APIError(400, "BAD_QUERY", "offset 必须是 >= 0 的整数")
        if route is not None and route not in 合法路由:
            raise APIError(400, "BAD_QUERY", "route 只能是 %s 之一" % " / ".join(合法路由))
        if q is not None and len(q) > 关键词最长:
            raise APIError(400, "BAD_QUERY", "关键词最多 %d 个字" % 关键词最长)

        where, params = [], []
        if route is not None:
            where.append("路由 = ?")
            params.append(route)
        if q:
            # 与第 39 课 留言仓库.搜索 同一招：先转义通配符，再参数化
            转义 = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append("输入 LIKE ? ESCAPE '\\'")
            params.append("%" + 转义 + "%")
        w = (" WHERE " + " AND ".join(where)) if where else ""

        conn = self._连接()
        try:
            total = S.查一个值(conn, "SELECT COUNT(*) FROM 助手历史" + w, tuple(params))
            rows = S.查多行(
                conn,
                "SELECT * FROM 助手历史" + w +
                " ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT ? OFFSET ?",
                tuple(params + [limit, offset]))
        finally:
            conn.close()

        return 200, {
            "ok": True, "total": total, "count": len(rows),
            "limit": limit, "offset": offset,
            "filters": {"route": route, "q": q},
            "items": [_行转记录(r) for r in rows],
        }

    # ---------- 业务 3：GET /stats ----------
    def stats(self):
        """体检报告：留言库概况 + 标签统计 + 历史统计 + 服务自身计数，全部实时查库。"""
        conn = self._连接()
        try:
            messages = {
                "total": S.查一个值(conn, "SELECT COUNT(*) FROM 留言"),
                "replies": S.查一个值(conn, "SELECT COUNT(*) FROM 回复"),
                "unreplied": S.查一个值(
                    conn, "SELECT COUNT(*) FROM 留言 m WHERE NOT EXISTS "
                          "(SELECT 1 FROM 回复 r WHERE r.留言编号 = m.编号)"),
                "refund_mentions": S.查一个值(conn, "SELECT COUNT(*) FROM 留言 WHERE 留言 LIKE '%退款%'"),
                "avg_chars": S.查一个值(conn, "SELECT ROUND(AVG(LENGTH(留言)), 2) FROM 留言"),
            }
            labels = S.查多行(
                conn, "SELECT 标签, 条数, 平均字数, 退款条数, 退款提及率 "
                      "FROM v_标签统计 ORDER BY 标签")
            by_route = S.查多行(
                conn, "SELECT 路由, COUNT(*) AS 条数, ROUND(AVG(耗时毫秒), 3) AS 平均毫秒, "
                      "ROUND(MAX(耗时毫秒), 3) AS 最慢毫秒 FROM 助手历史 "
                      "GROUP BY 路由 ORDER BY 条数 DESC, 路由")
            sentiment = S.查多行(
                conn, "SELECT 情感, COUNT(*) AS 条数 FROM 助手历史 "
                      "WHERE 路由 = 'feedback' GROUP BY 情感 ORDER BY 情感")
            history_total = S.查一个值(conn, "SELECT COUNT(*) FROM 助手历史")
            log_rows = S.查一个值(conn, "SELECT COUNT(*) FROM 运行日志")
            tools = {}
            for tool in ("查价格", "查库存", "算运费", "查订单"):
                tools[tool] = S.查一个值(
                    conn,
                    "SELECT COALESCE(SUM((LENGTH(工具) - LENGTH(REPLACE(工具, ?, ''))) / LENGTH(?)), 0) "
                    "FROM 助手历史", (tool, tool))
        finally:
            conn.close()

        with self._lock:
            n = len(self.elapsed)
            svc = {
                "name": self.service_name,
                "uptime_s": round(time.time() - self.started_at, 3),
                "requests": self.requests,
                "ok": self.ok_count,
                "errors": self.error_count,
                "avg_ms": round(sum(self.elapsed) / n, 3) if n else 0.0,
                "max_ms": round(max(self.elapsed), 3) if n else 0.0,
                "by_status": dict(sorted(self.by_status.items())),
            }

        return {
            "ok": True,
            "service": svc,
            "messages": messages,
            "labels": labels,
            "history": {
                "total": history_total,
                "log_rows": log_rows,
                "by_route": by_route,
                "sentiment": sentiment,
                "tools": tools,
                "tools_total": sum(tools.values()),
            },
        }

if __name__ == "__main__":
    # 直接跑：不经过 HTTP，先看看业务层本身能不能干活（方便排错时缩小范围）
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    svc = 助手服务(os.path.join(HERE, "留言库40.db"))
    print(svc.ask("番茄还有货吗？", "T001"))
    print(svc.history(limit=2)[1]["items"][0]["id"])
    print(svc.stats()["messages"])
```

### 直接运行（不走 HTTP，先看业务层能不能干活）

```text
python day40_service.py
```

```text
(200, {'ok': True, 'id': 'T001', 'route': 'task', 'intent': 'stock_check', 'sentiment': '', 'steps': 1, 'tools': ['查库存'], 'reply': '查库存(番茄)=番茄 还剩 十份', 'elapsed_ms': 0.095, 'saved': True})
T001
{'total': 40, 'replies': 10, 'unreplied': 30, 'refund_mentions': 8, 'avg_chars': 17.4}
```

> 输出三行：第一行是 `ask("番茄还有货吗？", "T001")` 的 `(状态码, 字典)`——`200`、`route=task`、`intent=stock_check`、`steps=1`、`tools=['查库存']`、`saved=True`；第二行 `T001` 是 `history(limit=2)` 最新一条的编号；第三行 `{'total': 40, ...}` 是 `stats()` 的留言概况。**业务层自己能跑通，再套 HTTP 外壳，排错范围就小了一半。**

### 代码拆解

#### 1. 为什么每个请求都开一条新连接，而不是 `__init__` 里开一条大家共用？

SQLite 的 Python 连接默认带 `check_same_thread=True`：**在主线程创建的连接，拿到子线程去用会直接抛**

```text
ProgrammingError: SQLite objects created in a thread can only be used in that same thread.
```

第 3 站的 `ThreadingHTTPServer` 每来一个请求就开一条新线程，如果服务对象只持有一条连接，第 2 个并发请求就会撞上这个错（第 8 站坑 16 会复现）。所以 `助手服务` **不长期持有连接**：每个方法里 `conn = self._连接()`，`try ... finally: conn.close()`，用完就还。开一条本地 SQLite 连接大约几十微秒，比起「跨线程报错」的代价，这点开销完全值得。

另一个办法是 `sqlite3.connect(..., check_same_thread=False)` + 自己加锁，但那样所有请求排队用一条连接，读写都串行；每请求独立连接 + WAL，读可以并发，写由 SQLite 自己排队（`busy_timeout` 最多等 5 秒），更适合「多读少写」的接口。

#### 2. `ask()` 的三道关：类型 → 空 → 长度

| 关 | 检查 | 失败返回 | 为什么放业务层 |
|---|---|---|---|
| 第 1 关 | `isinstance(text, str)` | `400 BAD_TYPE` | JSON 里 `text` 可能是 `123`、`null`、`["a"]`，`handle()` 里直接 `.strip()` 会崩 |
| 第 2 关 | `text.strip() == ""` | `400 EMPTY_TEXT` | 全空格的消息没有意义，也没法路由 |
| 第 3 关 | `len(text) > 200` | `413 TOO_LONG` | 与第 33 课 `ChatService` 的上限一致；防止一条消息把反馈模型拖慢 |

注意顺序：**先 `strip()` 再判空，再判长度**。如果先判长度，`"   "` 长度 3 不算长，进了 `handle()` 虽然也能返回空消息回复，但会多写一条无意义的历史；先判空就直接挡住。另外 `text.strip()` 之后的文字才拿去调 `handle()`，所以库里存的是去掉首尾空白的干净文本。

#### 3. 为什么 `ask()` 永远返回 `(status, dict)`，不往外抛异常？

因为 HTTP 层只想要「状态码 + 能 `json.dumps` 的字典」。如果业务层抛异常，HTTP 层就得写一堆 `try/except` 去猜每种异常对应什么状态码。现在业务层自己把异常分成两堆：

- **预料之中的错**（`APIError`）：给用户看中文 `message`，给程序看 `code`，带 `http_status`；计数 `errors += 1`。
- **没预料到的错**（`Exception`）：**只回「服务器内部错误 + 请求编号」**，堆栈细节以后看日志；不让外部看到 `Traceback` 和文件路径（那等于把家门钥匙递给陌生人）。

> 这和日志里「内部错误只留编号」是同一招：用户报障时报编号 `A0003`，你拿编号去日志里查完整堆栈。

#### 4. UPSERT 落库：为什么用「消息编号」做主键？

`UPSERT` 这句 SQL 和第 39 课 `历史仓库.记一批` 里的一模一样：

```text
INSERT INTO 助手历史 (消息编号, 输入, 路由, ...) VALUES (?, ?, ?, ...)
ON CONFLICT(消息编号) DO UPDATE SET
    输入 = excluded.输入, 路由 = excluded.路由, ...
```

- 客户端给了 `id`（比如 `T001`）→ 用客户端的；没给 → 服务端按 `A0001`、`A0002` 递增生成（`_下一个编号()` 加了锁，多线程不会生成重复序号）。
- 同一个 `id` 第二次来：主键冲突 → 走 `DO UPDATE`，**更新那一行，不新增行**。第 4 站实测：`T001` 再发一次，历史仍是 24 行。
- 记录里的 `耗时毫秒` 是**本次** `/ask` 从进 `ask()` 到落库前的墙钟耗时（毫秒），不是 `handle()` 内部耗时；它包含校验、调 `handle()` 和写库的时间。第 3 站 `/stats` 里的 `avg_ms` 也是同一口径，所以两边能对上。

#### 5. `history()` 的四个参数：默认值、校验、转义、分页

| 参数 | 默认 | 校验规则 | 边界行为 |
|---|---|---|---|
| `limit` | 10 | 必须是 ≥ 1 的整数 | `> 50` 不报错，**封顶到 50**；`0` / 负数 / 非整数 → `400 BAD_QUERY` |
| `offset` | 0 | 必须是 ≥ 0 的整数 | 超过总数 → 返回空 `items`，`total` 仍是总数（不报错） |
| `route` | 无 | 只能是 `task / feedback / clarify / chat` | 其他值 → `400 BAD_QUERY`（防止拼错路由悄悄返回 0 条） |
| `q` | 无 | 最长 50 字 | 先转义 `\` `%` `_`，再 `LIKE ? ESCAPE '\'`；空串等于不过滤 |

**为什么 `limit=999` 是封顶而不是报错？** 因为「想多要一点」是合理诉求，给到上限 50 就行，没必要让客户端改代码；但 `limit=0` / `abc` 是明显写错了，报 400 让调用方早点发现。这两种处理没有绝对对错，**关键是写进契约、前后端一致**。

**为什么 `route=nope` 要报 400，而不是返回 0 条？** 因为拼错路由（`feedbak`）如果静默返回 0 条，调用方会以为「真的没有反馈记录」，很难发现是拼写错；报 400 直接把错误亮出来。这就是「**静默失败比报错更危险**」。

**SQL 是两条**：先 `SELECT COUNT(*) ... WHERE ...` 拿过滤后的总条数 `total`，再 `SELECT * ... WHERE ... ORDER BY 写入时间 DESC, 消息编号 DESC LIMIT ? OFFSET ?` 拿当前页。分页接口必须同时返回 `total`，否则前端不知道有没有下一页。

#### 6. `stats()` 的口径：每个数字从哪张表来

| 字段 | SQL 来源 | 初始值（19 条历史） | 含义 |
|---|---|---|---|
| `messages.total` | `COUNT(*) FROM 留言` | 40 | 留言总条数 |
| `messages.replies` | `COUNT(*) FROM 回复` | 10 | 回复总条数 |
| `messages.unreplied` | `NOT EXISTS` 子查询 | 30 | 一条回复都没有的留言数 |
| `messages.refund_mentions` | `留言 LIKE '%退款%'` | 8 | 正文里出现「退款」两字的留言数 |
| `messages.avg_chars` | `ROUND(AVG(LENGTH(留言)), 2)` | 17.4 | 全表平均字数 |
| `labels[]` | `v_标签统计` 视图 | 好评 20/15.75/0/0.0%；差评 20/19.05/8/40.0% | 每个标签的条数、均字数、退款条数、提及率 |
| `history.total` | `COUNT(*) FROM 助手历史` | 19（+ 新 `/ask`） | 历史总行数 |
| `history.by_route[]` | `GROUP BY 路由` | feedback 8 / task 8 / chat 2 / clarify 1 | 各路由条数与平均/最慢耗时 |
| `history.sentiment[]` | `WHERE 路由='feedback' GROUP BY 情感` | 好评 4 / 差评 4 | 反馈专线情感分布 |
| `history.tools{}` | `REPLACE` 计数公式 | 查价格 8 / 查库存 4 / 算运费 5 / 查订单 2 = 19 | 每个工具被调用次数 |
| `service.*` | 内存计数器（加锁） | 只记 `/ask` 的次数 | 本次服务进程启动以来的请求数、成功/失败、平均/最大耗时、状态码分布 |

注意两个容易混的点：

1. **`history.total` 是「历史表行数」**（去重后的消息编号数），不是「收到过多少次请求」。同一个 `id` 发 10 次，历史只多 1 行，但 `service.requests` 会多 10。
2. **`service.*` 只统计 `/ask`**，`/history` 和 `/stats` 是只读查询，不记入服务计数（所以重启服务后先查 `/history`、`/stats`，`service.requests` 仍是 0）。这是本课的设计选择：`requests` 表示「业务请求量」。如果以后要把只读查询也算进去，在 `history()` / `stats()` 里加一次 `_计数(200, ms, True)` 即可，但记得把口径写清楚。

#### 7. 为什么计数器要加锁？

`self.requests += 1` 在 Python 里不是一步，而是「读 → 加 1 → 写回」三步；`self.elapsed.append(ms)` 和 `self.by_status[...] = ...` 也一样。10 条线程同时执行，可能两条线程读到同一个旧值，各自加 1 写回，结果少算 1 次（第 37 课讲过的竞态）。`with self._lock:` 让这三步变成「一次只进一个人」，计数就不会丢。

> 注意：锁只保护**内存里的计数器**，不保护数据库写。数据库的并发由 SQLite 的锁 + WAL + `busy_timeout` 管，两套锁各管各的，别混在一起。

### 三个接口的契约表（背下来，写客户端就靠它）

#### 窗口 1：`POST /ask`

请求体（JSON 对象）：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `text` | string | 是 | 用户说的话，去掉首尾空白后 1~200 字 |
| `id` | string | 否 | 消息编号，≤ 32 个字符；不传则服务端生成 `A0001` 递增 |

成功响应 `200`：

```json
{
  "ok": true, "id": "T001", "route": "task", "intent": "stock_check",
  "sentiment": "", "steps": 1, "tools": ["查库存"],
  "reply": "查库存(番茄)=番茄 还剩 十份", "elapsed_ms": 0.295, "saved": true
}
```

失败响应（统一形状 `{"ok": false, "id": "...", "code": "...", "error": "..."}`）：

| 状态码 | `code` | 触发条件 |
|---|---|---|
| 400 | `BAD_JSON` | 请求体不是合法 JSON |
| 400 | `BAD_REQUEST` | 不是 JSON 对象 / 缺 `text` / `id` 不合法 |
| 400 | `BAD_ENCODING` | 请求体不是 UTF-8 |
| 400 | `BAD_TYPE` | `text` 不是字符串（数字、null、列表…） |
| 400 | `EMPTY_TEXT` | `text` 去掉空白后为空 |
| 411 | `LENGTH_REQUIRED` | 请求头缺 `Content-Length` |
| 413 | `TOO_LARGE` | 请求体超过 4096 字节（HTTP 层先拦） |
| 413 | `TOO_LONG` | `text` 超过 200 字（业务层后拦） |
| 405 | `METHOD_NOT_ALLOWED` | 用了 GET / PUT / DELETE / PATCH |
| 500 | `INTERNAL` | 未预料到的异常 |

#### 窗口 2：`GET /history`

查询参数：

| 参数 | 默认 | 说明 |
|---|---|---|
| `limit` | 10 | 1~50；大于 50 自动封顶 50 |
| `offset` | 0 | 跳过前多少条，用于翻页 |
| `route` | 无 | `task / feedback / clarify / chat` 之一 |
| `q` | 无 | 在「输入」里做包含搜索（`%` `_` 按普通字符处理） |

成功响应 `200`：

```json
{
  "ok": true, "total": 24, "count": 3, "limit": 3, "offset": 0,
  "filters": {"route": null, "q": null},
  "items": [
    {"id": "T005", "input": "你好，在吗？", "route": "chat", "intent": "",
     "sentiment": "", "reply": "...", "steps": 0, "tools": [],
     "elapsed_ms": 0.42, "written_at": "2026-12-21 08:15:29"}
  ]
}
```

排序规则：`ORDER BY 写入时间 DESC, 消息编号 DESC`（最新写的在最前；同一秒内按编号倒序，保证顺序稳定）。

#### 窗口 3：`GET /stats`

无参数，返回 `ok` + 四个块：`service`（服务体检）、`messages`（留言概况）、`labels`（标签统计数组）、`history`（历史统计：`total / log_rows / by_route / sentiment / tools / tools_total`）。字段含义见上面第 6 小节的口径表。

### 英语小课堂 2：读代码时最常撞见的 8 个词

| 英文 | 音译/大白话 | 一句话记住 |
|---|---|---|
| `request` / `response` | 请求 / 响应 | 一问一答 |
| `payload` | 载荷 | 请求体里真正装的那段 JSON |
| `query string` | 查询串 | URL 里 `?` 后面的 `limit=3&route=task` |
| `parameter` / `argument` | 参数 / 实参 | 函数括号里传的东西 |
| `serialize` / `deserialize` | 序列化 / 反序列化 | Python 字典 ↔ JSON 文字（`dumps` / `loads`） |
| `clamp`（封顶） | 夹到范围内 | `limit=999` → 50 |
| `escape` | 转义 | 给 `%` 前面加 `\`，让它变普通字符 |
| `thread-safe` | 线程安全 | 多条线程同时调用不会互相踩数据 |

### 数学小课堂 2：百分比与「分母」

`stats()` 里最常被问错的数字是百分比。记住公式：

```text
百分比 = 部分 ÷ 总数 × 100%
```

| 问题 | 算式 | 结果 | 分母是谁 |
|---|---|---|---|
| 好评占全部留言多少 | 20 ÷ 40 × 100% | 50.0% | 全部留言 40 |
| 差评里提退款的占多少 | 8 ÷ 20 × 100% | 40.0% | 差评 20（不是 40） |
| 退款留言里差评占多少 | 8 ÷ 8 × 100% | 100.0% | 提及退款 8 |
| 初始 19 条历史里 task 占多少 | 8 ÷ 19 × 100% | 42.1% | 19 |

**同一批数字，换个分母，百分比完全不同。** 所以写报表时一定要把分母写出来（「差评中 40.0% 提及退款」），不能只写「40.0%」。

### 验证点（1 分钟）

1. 直接跑 `python day40_service.py`，看到 `(200, {...'route': 'task'...})`、`T001`、`{'total': 40, ...}`。
2. 用一句话说清：为什么 `ask()` 里 `conn` 要在 `finally` 里 `close()`？

<details>
<summary>答案</summary>
1. 略（以实际输出为准）。
2. 因为每个请求都新开一条连接；不关的话，连接越积越多，文件句柄耗尽，Windows 上还会锁住数据库文件导致删不掉/复制不了；放 `finally` 保证无论中途成功还是抛异常都会关。
</details>

---

## 第 3 站：HTTP 门面 `day40_api.py`——把业务方法挂到三个窗口上（约 15 分钟）

### 这一步解决什么问题

业务层 `助手服务` 已经能干活，但它只会说 Python：`svc.ask("番茄还有货吗？")`。外面的网页、手机、别的脚本不会直接调 Python 方法，它们只会发 HTTP 请求：一行请求行 + 几个头 + 一段请求体。

这一站就做**翻译**：把 HTTP 请求翻成 `svc.ask()` / `svc.history()` / `svc.stats()`，再把返回值翻回 HTTP 响应（状态码 + `Content-Type` + `Content-Length` + JSON 体）。**只翻译，不加业务规则**——业务规则全在第 2 站。

### 新增或改动了什么

| 位置 | 内容 | 解决什么问题 |
|---|---|---|
| `setup_access_log(path)` | 写 `服务访问40.log` 的日志器 | 每个请求记一行：方法、路径、状态码、编号、耗时 |
| `APIHandler.do_GET` | 分发 `/history`、`/stats`；`/ask` 给 405；其他 404 | GET 请求的路由表 |
| `APIHandler.do_POST` | 只接 `/ask`；`/history`、`/stats` 给 405；其他 404 | POST 请求的路由表 + 请求体四步解析 |
| `_int_param()` | 查询参数转整数、下限校验、上限封顶 | `limit=abc` → 400；`limit=999` → 50 |
| `APIHTTPServer(ThreadingHTTPServer)` | `daemon_threads = True`、`allow_reuse_address = False` | 多线程接客；端口被占直接报错 |
| `make_server(host, port, service, access_log)` | 用 `type()` 动态造一个绑定 `service` 的 Handler 子类 | 每个服务器实例互相独立（测试可同时起多个） |
| `main()` | 命令行 `--host / --port / --db` | `python day40_api.py --port 8765` 直接启动 |

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_api.py —— 第 40 课·第 3 站：HTTP 门面（标准库 http.server，零第三方依赖）

复用第 33/34/35 课的门面写法（BaseHTTPRequestHandler + ThreadingHTTPServer + 注入 service），
但接口换成第 40 课综合项目的三张「窗口」：

    POST /ask       请求体 {"text": "番茄还有货吗？", "id": "可选"}  → 200 / 400 / 413 / 500
    GET  /history   ?limit=10&offset=0&route=task&q=退款            → 200 / 400
    GET  /stats     体检报告（留言库 + 历史表 + 服务自身计数）        → 200

分层（和上一课一样，一层只管一件事）：
    HTTP 层（本文件）  ：路径、方法、Content-Length、JSON 合法性、状态码、访问日志
    业务层（day40_service）：校验 text、调 handle()、写库、查库、统计
    小助手（assistant34.handle）与仓库（day39_store / 第 39 课 SQL）

跑法：
    python day40_api.py --port 8765
    python day40_api.py --port 0            # 让系统挑空闲端口（测试常用）
"""
import argparse
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from day40_service import APIError, 助手服务, 历史默认条数, 历史最大条数

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE_NAME = "day40-api"
MAX_BODY = 4096                 # 请求体上限：4096 字节（中文 1 字 3 字节 → 约 1365 字）
ACCESS_LOG = os.path.join(HERE, "服务访问40.log")

access = logging.getLogger("day40.http")

def setup_access_log(path):
    """访问日志：时间 | 级别 | 记录器 | 方法 路径 -> 状态码 id=… 耗时ms"""
    access.setLevel(logging.INFO)
    access.propagate = False
    for h in list(access.handlers):
        access.removeHandler(h)
        h.close()
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    fh = logging.FileHandler(path, mode="a", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        "%Y-%m-%d %H:%M:%S"))
    access.addHandler(fh)

class APIHandler(BaseHTTPRequestHandler):
    server_version = "Day40API/1.0"
    service = None              # 由 make_server 注入一个 助手服务 实例

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        pass                    # 关掉默认往屏幕打的日志，改由 _send_json 写访问日志

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 字节数，不是字数
        if allow:
            self.send_header("Allow", allow)
        self.end_headers()
        self.wfile.write(body)
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d id=%s %.1fms", self.command, self.path, status, rid, ms)

    def _query(self):
        """把 ?limit=3&route=task&q=退款 解析成普通字典（值取列表最后一个）。"""
        qs = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        return {k: v[-1] for k, v in qs.items()}

    def _int_param(self, q, name, default, lo, hi=None):
        """把查询参数转成整数：缺省用 default；不是整数或 < lo → 400；> hi 封顶。"""
        raw = q.get(name)
        if raw is None or raw == "":
            return default
        try:
            val = int(raw)
        except ValueError:
            raise APIError(400, "BAD_QUERY", "%s 必须是整数，收到 %r" % (name, raw))
        if val < lo:
            raise APIError(400, "BAD_QUERY", "%s 不能小于 %d，收到 %d" % (name, lo, val))
        if hi is not None and val > hi:
            val = hi
        return val

    # ---------- GET ----------
    def do_GET(self):
        self._t0 = time.perf_counter()
        try:
            path = urlsplit(self.path).path
            if path == "/history":
                q = self._query()
                limit = self._int_param(q, "limit", 历史默认条数, 1, 历史最大条数)
                offset = self._int_param(q, "offset", 0, 0)
                route = q.get("route") or None
                kw = q.get("q")
                status, body = self.service.history(limit=limit, offset=offset, route=route, q=kw)
                self._send_json(status, body)
            elif path == "/stats":
                self._send_json(200, self.service.stats())
            elif path == "/ask":
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "/ask 请用 POST，不要用 GET"}, allow="POST")
            else:
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
        except APIError as e:
            self._send_json(e.http_status, {"ok": False, "code": e.code, "error": e.message})
        except Exception as e:
            self._crash(e)

    # ---------- POST ----------
    def do_POST(self):
        self._t0 = time.perf_counter()
        try:
            path = urlsplit(self.path).path
            if path in ("/history", "/stats"):
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "%s 只支持 GET" % path}, allow="GET")
                return
            if path != "/ask":
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
                return

            # 1) 先看 Content-Length：没有它不知道要读多少字节；太大直接拒绝，不读进内存
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                self._send_json(411, {"ok": False, "code": "LENGTH_REQUIRED",
                                      "error": "请求头缺少 Content-Length"})
                return
            try:
                n = int(raw_len)
            except ValueError:
                self._send_json(400, {"ok": False, "code": "BAD_LENGTH",
                                      "error": "Content-Length 不是数字：%r" % raw_len})
                return
            if n < 0:
                self._send_json(400, {"ok": False, "code": "BAD_LENGTH",
                                      "error": "Content-Length 不能是负数"})
                return
            if n > MAX_BODY:
                self._send_json(413, {"ok": False, "code": "TOO_LARGE",
                                      "error": "请求体 %d 字节，上限 %d 字节" % (n, MAX_BODY)})
                return
            raw = self.rfile.read(n) if n > 0 else b""

            # 2) 字节 → 文字（UTF-8）
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as e:
                self._send_json(400, {"ok": False, "code": "BAD_ENCODING",
                                      "error": "请求体不是 UTF-8：%s" % e.reason})
                return

            # 3) 文字 → JSON 对象
            try:
                obj = json.loads(text) if text.strip() else None
            except json.JSONDecodeError as e:
                self._send_json(400, {"ok": False, "code": "BAD_JSON",
                                      "error": "请求体不是合法 JSON：%s" % e.msg})
                return
            if not isinstance(obj, dict) or "text" not in obj:
                self._send_json(400, {"ok": False, "code": "BAD_REQUEST",
                                      "error": "请求体必须是 {\"text\": \"你要说的话\"}"})
                return
            mid = obj.get("id")
            if mid is not None and (not isinstance(mid, str) or not mid.strip() or len(mid) > 32):
                self._send_json(400, {"ok": False, "code": "BAD_REQUEST",
                                      "error": "id 必须是不超过 32 个字符的非空字符串"})
                return

            # 4) 交给业务层：校验、调 handle、落库、统计都在里面
            status, body = self.service.ask(obj["text"], mid.strip() if mid else None)
            self._send_json(status, body, rid=body.get("id", "-"))
        except Exception as e:
            self._crash(e)

    # ---------- 其他方法 ----------
    def _method_not_allowed(self):
        self._t0 = time.perf_counter()
        self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                              "error": "只支持 GET 和 POST"}, allow="GET, POST")

    def do_PUT(self):
        self._method_not_allowed()

    def do_DELETE(self):
        self._method_not_allowed()

    def do_PATCH(self):
        self._method_not_allowed()

    def _crash(self, e):
        """HTTP 层最后兜底：连处理代码都崩了，也回一个 500 JSON"""
        access.exception("未捕获异常 %s: %s", type(e).__name__, e)
        try:
            self._send_json(500, {"ok": False, "code": "INTERNAL",
                                  "error": "服务器内部错误，已记录"})
        except Exception:
            pass

class APIHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False     # Windows 坑：被占端口直接报错，别悄悄绑两个

def make_server(host="127.0.0.1", port=8765, service=None, access_log=None):
    """造一个服务器对象（还没开始接客）。port=0 表示让系统挑空闲端口。"""
    setup_access_log(access_log or ACCESS_LOG)
    svc = service if service is not None else 助手服务(os.path.join(HERE, "留言库40.db"))
    handler_cls = type("BoundAPIHandler", (APIHandler,), {"service": svc})
    httpd = APIHTTPServer((host, port), handler_cls)
    httpd.service = svc
    return httpd

def main():
    ap = argparse.ArgumentParser(description="社区团购小助手 · 留言 API")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--db", default=os.path.join(HERE, "留言库40.db"))
    args = ap.parse_args()

    svc = 助手服务(args.db)
    try:
        httpd = make_server(args.host, args.port, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (args.port, type(e).__name__, e))
        print("换个端口试试：python day40_api.py --port %d" % (args.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手 · 留言 API 已启动")
    print("  提问：POST http://%s:%d/ask     请求体 {\"text\": \"番茄还有货吗？\"}" % (args.host, real_port))
    print("  历史：GET  http://%s:%d/history?limit=5&route=task&q=退款" % (args.host, real_port))
    print("  体检：GET  http://%s:%d/stats" % (args.host, real_port))
    print("  数据库：%s" % os.path.basename(args.db))
    print("  访问日志：%s" % os.path.basename(ACCESS_LOG))
    print("  按 Ctrl+C 停止", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，正在停止…")
    finally:
        httpd.server_close()
        print("已停止")

if __name__ == "__main__":
    main()
```

### 代码拆解

#### 1. 一个 HTTP 请求在代码里怎么走：以 `POST /ask` 为例

```text
客户端                                 APIHandler.do_POST                       助手服务.ask
  │  POST /ask HTTP/1.1                  │                                      │
  │  Content-Length: 47                  │                                      │
  │  {"text":"番茄还有货吗？","id":"T001"} │                                      │
  ├─────────────────────────────────────►│                                      │
  │                                      │ 1) urlsplit(path).path == "/ask" ?   │
  │                                      │ 2) 有 Content-Length 吗？→ 411         │
  │                                      │ 3) 是数字吗？→ 400 BAD_LENGTH          │
  │                                      │ 4) ≤ 4096 字节？→ 413 TOO_LARGE        │
  │                                      │ 5) rfile.read(n) 读字节                 │
  │                                      │ 6) decode("utf-8") → BAD_ENCODING      │
  │                                      │ 7) json.loads → BAD_JSON               │
  │                                      │ 8) 是 dict 且有 text → BAD_REQUEST      │
  │                                      │ 9) 校验 id（可选）                      │
  │                                      ├─ service.ask(text, mid) ─────────────►│
  │                                      │                                      │ 类型/空/长度
  │                                      │                                      │ handle(mid,text)
  │                                      │                                      │ UPSERT 助手历史
  │                                      │◄────── (200, {...}) ─────────────────┤
  │                                      │ 10) _send_json(200, body)              │
  │◄── 200 + JSON + Content-Length ──────┤ 11) 写访问日志                         │
```

`GET /history?limit=3&route=task` 更短：`do_GET` → `urlsplit` 取路径 → `parse_qs` 解析查询串 → `_int_param` 转整数 → `service.history(...)` → `_send_json`。**没有请求体，所以不涉及 `Content-Length` / JSON 解析那四步。**

#### 2. 为什么 `do_GET` 和 `do_POST` 里都先 `path = urlsplit(self.path).path`？

因为 `self.path` 是原始请求目标，带查询串：`/history?limit=3`。如果直接拿它和 `"/history"` 比较，永远不相等，会掉进 404。`urlsplit(...).path` 只取 `?` 前面那段，查询串另外用 `parse_qs(urlsplit(self.path).query)` 解析。

同理，`/ask/` 多了一个结尾斜杠，`path` 是 `"/ask/"`，不等于 `"/ask"` → 404（第 8 站坑 04）。**路由匹配是精确字符串比较，不做模糊匹配**，这是有意的：宁可 404 让调用方发现地址写错，也不要悄悄把 `/ask/` 当成 `/ask` 导致以后出现一堆「看起来能用」的怪地址。

#### 3. 为什么 `_send_json` 里 `Content-Length` 要写 `len(body)`（字节数）？

`body = json.dumps(...).encode("utf-8")` 之后，`body` 是 `bytes`，`len(body)` 就是字节数；如果写成 `len(json.dumps(...))`（字符数），中文会被少算（1 字符 3 字节，但字符数只算 1），客户端以为响应提前结束，可能截断或一直等。请求方向同理：坑 12 演示了客户端把 `Content-Length` 写成字数 13（实际 17 字节），服务端只读 13 字节，JSON 被截断 → `400 BAD_ENCODING`。

> 一句话：**只要跨进程/跨网络传文字，长度一律用字节数。**

#### 4. 405 为什么要带 `Allow` 头？

`405 METHOD_NOT_ALLOWED` 的语义是「这个地址存在，但不支持你用的方法」。HTTP 规范建议同时用 `Allow` 头告诉对方支持什么方法：

```text
GET /ask → 405，Allow: POST
POST /stats → 405，Allow: GET
PUT /ask → 405，Allow: GET, POST
```

这样客户端（或调试的人）看一眼响应头就知道该换成什么方法，不用猜。`_send_json` 里 `if allow: self.send_header("Allow", allow)` 就是干这个的。

#### 5. 为什么请求体上限 4096 字节要在「读之前」检查？

`if n > MAX_BODY` 在 `self.rfile.read(n)` 之前执行：如果客户端说要发 100 MB，服务端直接回 413 并结束，**不会真的去读这 100 MB**，避免内存被一个坏请求撑爆。如果先读了再判断，防线就形同虚设。这叫「**先看长度再收货**」，和快递站先看单子再卸货一个道理。

还要注意顺序：`n < 0` 也挡掉（负数传给 `read` 会读成「一直读到结束」，变成无限等待）。`n == 0` 时 `raw = b""`，`json.loads` 那步会因为 `text.strip()` 为空而得到 `obj = None` → `400 BAD_REQUEST`。

#### 6. 为什么要用 `ThreadingHTTPServer` 而不是 `HTTPServer`？

`HTTPServer` 是单线程的：一个请求处理完才接下一个。如果某个 `/ask` 走了反馈专线要 20 毫秒，这 20 毫秒里来的其他请求全部排队。`ThreadingHTTPServer` 每来一个连接开一条线程，10 个请求可以同时进来。代价是：**你的业务代码必须线程安全**——这就是第 2 站「每请求独立连接 + 计数器加锁」和第 1 站「WAL + busy_timeout」存在的原因。

`daemon_threads = True` 让主线程退出时，工作线程跟着退，不会卡住进程；`allow_reuse_address = False` 是 Windows 的坑：默认 `True` 时，两个服务可以绑同一个端口而不报错（流量被谁抢到看运气），关掉后端口被占直接抛 `OSError: [WinError 10048]`（第 8 站坑 17），第一时间发现。

#### 7. `make_server` 里那句 `type("BoundAPIHandler", (APIHandler,), {"service": svc})` 在干嘛？

`APIHandler.service = None` 是个类属性。如果直接写 `APIHandler.service = svc`，那么同时起两个服务器时，第二个会把第一个的 `service` 覆盖掉（全局只有一个类）。用 `type(类名, 父类元组, 类属性字典)` **现场造一个子类**，把 `service` 挂在这个子类上，每个服务器拿到的是自己的子类、自己的 `service`，互不干扰。这是第 33/34 课「注入依赖」写法的延续：**测试时想换一个假服务、或者同时起两个服务，都不用改类定义。**

#### 8. 500 兜底：`_crash(e)` 为什么还要 `try/except` 包一层？

`_crash` 是在「处理请求的代码已经抛了异常」时被调用的。它要做两件事：写访问日志（带堆栈 `access.exception`）、回一个 500 JSON。但**写响应本身也可能失败**（比如客户端已经断开连接，`wfile.write` 会抛 `ConnectionAbortedError`），如果不包一层，这个二次异常会冒到 `socketserver` 的默认处理器，打印一大段堆栈到屏幕。包一层 `try/except: pass`，最坏情况就是「没回成 500」，但服务本身不会因为一个坏连接崩掉。

### 状态码速查表（本课全部 14 种响应）

| 状态码 | `code` | 出现位置 | 触发条件 | 一句话改法 |
|---|---|---|---|---|
| 200 | — | 三个接口 | 成功 | — |
| 400 | `BAD_JSON` | HTTP 层 | 请求体不是合法 JSON | 检查引号/逗号，用 `json.dumps` 生成 |
| 400 | `BAD_ENCODING` | HTTP 层 | 请求体不是 UTF-8 | 用 `.encode("utf-8")` |
| 400 | `BAD_LENGTH` | HTTP 层 | `Content-Length` 不是数字或为负 | 用 `len(body_bytes)` |
| 400 | `BAD_REQUEST` | HTTP 层 | 不是 JSON 对象 / 缺 `text` / `id` 不合法 | 传 `{"text": "..."}` |
| 400 | `BAD_TYPE` | 业务层 | `text` 不是字符串 | 把数字/`null` 转成字符串 |
| 400 | `EMPTY_TEXT` | 业务层 | `text` 去空白后为空 | 至少说一个字 |
| 400 | `BAD_QUERY` | HTTP/业务层 | `limit/offset/route/q` 不合法 | 看 `error` 里的具体参数名 |
| 404 | `NOT_FOUND` | HTTP 层 | 路径不存在（含多写 `/`） | 对照三个地址 |
| 405 | `METHOD_NOT_ALLOWED` | HTTP 层 | 方法不对 | 看响应头 `Allow` |
| 411 | `LENGTH_REQUIRED` | HTTP 层 | 缺 `Content-Length` | 用 `urllib`/`requests` 自动带 |
| 413 | `TOO_LARGE` | HTTP 层 | 请求体 > 4096 字节 | 缩短请求体 |
| 413 | `TOO_LONG` | 业务层 | `text` > 200 字 | 截断或分条 |
| 500 | `INTERNAL` | 兜底 | 未预料异常 | 看服务日志里的请求编号 |

### 数学小课堂 3：4096、200 和 615 是什么关系

- **HTTP 层上限 `MAX_BODY = 4096` 字节**：防的是「一个请求把内存撑爆」。4096 字节 ≈ 4 KB，纯中文约 4096 ÷ 3 = **1365 个字**（余 1 字节）。
- **业务层上限 `最大消息字数 = 200` 字**：防的是「一句话太长拖慢模型」。200 字 = 200 × 3 = **600 字节**。
- **一条 201 字的请求体** = `{"text": "番…番"}` = 201 × 3 + 12 = **615 字节**（外壳 `{"text": ""}` 占 12 字节）。
- 615 < 4096，所以 201 字会**先过 HTTP 层**，到业务层才被拦成 `413 TOO_LONG`；只有超过 4096 字节（约 1366 个中文字）的请求体，才会在 HTTP 层被拦成 `413 TOO_LARGE`。

**为什么两个上限不统一成 200 字？** 因为它们防的东西不同：4096 是「协议安全阀」（任何 JSON 请求体都不能无限大，包括以后可能加的 `id`、`meta` 字段），200 是「业务规则」（一句话太长模型慢、历史也占空间）。**安全阀要比业务上限宽**，否则以后业务上限调大，安全阀反而成了瓶颈。

### 验证点（1 分钟）

1. 在解压后的目录跑 `python day40_api.py --port 8765`，看到 6 行启动提示（提问 / 历史 / 体检 / 数据库 / 访问日志 / 按 Ctrl+C 停止）。
2. 不关它，另开一个终端跑：

```text
curl -s http://127.0.0.1:8765/stats
```

看到一大段 JSON，`messages.total` 是 40，就通了。看完回第一个终端按 Ctrl+C 停止。

### 小练习（1 分钟）

1. 如果客户端发 `POST /ask`，请求体是 `{"text": "你好"}` 但**没带 `Content-Length` 头**，会返回什么状态码？如果带了 `Content-Length: 5`（比实际短）会怎样？
2. 为什么 `POST /history` 返回 405 而不是 404？

<details>
<summary>答案</summary>
1. 没带 `Content-Length` → `411 LENGTH_REQUIRED`（服务端不知道要读多少字节，不敢读）。带 `Content-Length: 5` 但实际更长 → 服务端只读前 5 字节（`{"tex`），JSON 不完整 → `400 BAD_JSON`（或截断在中文中间时 `400 BAD_ENCODING`）。
2. 因为 `/history` 这个地址是存在的（支持 GET），只是不支持 POST，语义上是「方法不允许」→ 405 + `Allow: GET`；404 是「地址根本不存在」。
</details>

---

## 第 4 站：综合实战 `day40_client.py`——用真 HTTP 请求把三个窗口一起跑通（约 10 分钟）

### 这一步解决什么问题

前两站是「零件」，这一站是**第一次把零件装起来开火**：脚本自己起服务（随机空闲端口 `port=0`，不占你 8765）、自己发请求、自己关服务——不靠你手动开两个窗口，所以输出可复现，邮件的「真实输出」也能对得上。

它按六组来打：

1. `POST /ask` × 5 条：办事 1 步、办事 3 步、反馈、反问、闲聊各一条；
2. `GET /history`：默认、`limit`、`route` 过滤、`q` 搜索、组合过滤、分页、`limit=999` 封顶、`%` `_` 与注入串；
3. `GET /stats`：留言 / 标签 / 历史 / 情感 / 工具 / 服务计数；
4. 错误矩阵 14 条：405 / 404 / 400 / 413 / 411；
5. 幂等：同一个 `id=T001` 再发一次；
6. 持久化：关掉服务、换一个新服务对象再查。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_client.py —— 第 40 课·第 4 站：用真实 HTTP 请求把三个接口跑一遍（综合实战主脚本）

它自己起服务、自己发请求、自己关服务——不靠手动开两个窗口，输出可复现。
全部请求走本机回环 127.0.0.1 的随机空闲端口（port=0），不碰外网。

六组验证：
    1. POST /ask × 5 条：办事（1 步 / 3 步）、反馈、反问、闲聊各来一条
    2. GET /history：默认、limit、route 过滤、q 搜索（含 % 与注入串）、分页、limit 封顶
    3. GET /stats：留言库概况 / 标签统计 / 历史统计 / 服务自身计数
    4. 错误矩阵：405 / 404 / 400 / 413 / 411 共 12 种
    5. 幂等：同一个 id 再发一次 → 历史行数不变
    6. 持久化：关掉服务、换一个新服务对象再查 → 数据还在

运行：python day40_client.py   →  写出 数据40.json
"""
import json
import os
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(HERE, "数据40.json")

def 发请求(port, method, path, payload=None, raw=None, headers=None):
    """发一条 HTTP 请求 → (状态码, 响应字典)。4xx/5xx 也当正常结果返回，不抛异常。"""
    url = "http://127.0.0.1:%d%s" % (port, path)
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def 缺ContentLength请求(port):
    """用裸 socket 发一个「没有 Content-Length」的 POST /ask，验证 411。"""
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(b"POST /ask HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
        chunks = []
        while True:
            b = s.recv(4096)
            if not b:
                break
            chunks.append(b)
    finally:
        s.close()
    raw = b"".join(chunks).decode("utf-8", "replace")
    head, _, body = raw.partition("\r\n\r\n")
    status = int(head.split("\r\n")[0].split()[1])
    return status, json.loads(body)

def 起服务(db, log_path):
    svc = 助手服务(db, service_name="day40-api")
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=log_path)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port, svc

def main():
    db = day40_build.准备库()
    log_path = os.path.join(HERE, "服务访问40.log")
    if os.path.exists(log_path):
        os.remove(log_path)
    httpd, port, svc = 起服务(db, log_path)
    out = {"port": port, "asks": [], "errors": []}

    try:
        print("=" * 72)
        print("第 40 课综合实战：留言小助手 HTTP API（本机 127.0.0.1:%d）" % port)
        print("=" * 72)

        # ---------------- 1. POST /ask ----------------
        print("\n【1】POST /ask × 5 条（办事 1 步 / 办事 3 步 / 反馈 / 反问 / 闲聊）")
        asks = [
            ("T001", "番茄还有货吗？"),
            ("T002", "土豆送到乡下多少钱？还有货吗？"),
            ("T003", "退款到账了吗？昨天申请的退款到现在没动静。"),
            ("T004", "送到小区要运费吗？"),
            ("T005", "你好，在吗？"),
        ]
        for mid, text in asks:
            status, body = 发请求(port, "POST", "/ask", {"text": text, "id": mid})
            brief = "id=%s route=%-8s intent=%-18s sentiment=%s steps=%d tools=%s reply=%s" % (
                body.get("id"), body.get("route"), body.get("intent") or "-",
                body.get("sentiment") or "-", body.get("steps", 0),
                ",".join(body.get("tools") or []) or "-",
                body.get("reply", "")[:34] + ("…" if len(body.get("reply", "")) > 34 else ""))
            print("  [%d] %s" % (status, brief))
            out["asks"].append({"id": mid, "text": text, "status": status,
                                "route": body.get("route"), "intent": body.get("intent"),
                                "sentiment": body.get("sentiment"), "steps": body.get("steps"),
                                "tools": body.get("tools"), "reply": body.get("reply")})

        # ---------------- 2. GET /history ----------------
        print("\n【2】GET /history：过滤 / 搜索 / 分页 / 封顶 / 转义")
        status, h = 发请求(port, "GET", "/history?limit=3")
        print("  默认 limit=3 → total=%d count=%d ids=%s" % (
            h["total"], h["count"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?route=task&limit=50")
        print("  route=task → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        kw = urllib.parse.quote("退款")
        status, h = 发请求(port, "GET", "/history?q=" + kw)
        print("  q=退款 → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?q=" + kw + "&route=feedback")
        print("  q=退款&route=feedback → total=%d ids=%s" % (
            h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?limit=2&offset=2")
        print("  limit=2&offset=2 → total=%d ids=%s" % (h["total"], [x["id"] for x in h["items"]]))

        status, h = 发请求(port, "GET", "/history?limit=999")
        print("  limit=999 → 封顶后 limit=%d count=%d" % (h["limit"], h["count"]))

        for label, q in [("%", "%25"), ("_", "_"), ("注入串", urllib.parse.quote("' OR '1'='1"))]:
            status, h = 发请求(port, "GET", "/history?q=" + q)
            print("  q=%s → total=%d（%s）" % (label, h["total"], "应 0" if label != "_" else "应 0"))

        # ---------------- 3. GET /stats ----------------
        print("\n【3】GET /stats：一份体检报告")
        status, st = 发请求(port, "GET", "/stats")
        m, hist = st["messages"], st["history"]
        print("  留言：总数 %d ｜ 回复 %d ｜ 未回复 %d ｜ 提及退款 %d ｜ 平均 %.2f 字" % (
            m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]))
        for lb in st["labels"]:
            print("  标签 %s：%d 条 ｜ 平均 %.2f 字 ｜ 退款 %d 条 ｜ %.1f%%" % (
                lb["标签"], lb["条数"], lb["平均字数"], lb["退款条数"], lb["退款提及率"]))
        print("  历史：总 %d 行 ｜ 运行日志 %d 行 ｜ 路由 %s" % (
            hist["total"], hist["log_rows"],
            {r["路由"]: r["条数"] for r in hist["by_route"]}))
        print("  反馈情感：%s ｜ 工具：%s（合计 %d）" % (
            {r["情感"]: r["条数"] for r in hist["sentiment"]},
            hist["tools"], hist["tools_total"]))
        s = st["service"]
        print("  服务：requests=%d ok=%d errors=%d avg_ms=%.3f max_ms=%.3f by_status=%s" % (
            s["requests"], s["ok"], s["errors"], s["avg_ms"], s["max_ms"], s["by_status"]))
        out["stats"] = st

        # ---------------- 4. 错误矩阵 ----------------
        print("\n【4】错误矩阵：状态码 + code + error 一句话")
        cases = [
            ("GET /ask", "GET", "/ask", None, None),
            ("POST /stats", "POST", "/stats", {}, None),
            ("GET /nope", "GET", "/nope", None, None),
            ("POST /ask 非法 JSON", "POST", "/ask", None, b"{bad"),
            ("POST /ask 缺 text", "POST", "/ask", {"txt": "x"}, None),
            ("POST /ask text=123", "POST", "/ask", {"text": 123}, None),
            ("POST /ask 空串", "POST", "/ask", {"text": "   "}, None),
            ("POST /ask 201 字", "POST", "/ask", {"text": "番" * 201}, None),
            ("POST /ask 超大请求体", "POST", "/ask", None, b'{"text":"' + b"a" * 5000 + b'"}'),
            ("GET /history?limit=abc", "GET", "/history?limit=abc", None, None),
            ("GET /history?limit=0", "GET", "/history?limit=0", None, None),
            ("GET /history?route=nope", "GET", "/history?route=nope", None, None),
            ("POST /ask id=123", "POST", "/ask", {"text": "你好", "id": 123}, None),
        ]
        for label, method, path, payload, raw in cases:
            status, body = 发请求(port, method, path, payload, raw)
            line = "  %-24s → %d %-20s %s" % (label, status, body.get("code", "-"), body.get("error", "")[:38])
            print(line)
            out["errors"].append({"case": label, "status": status,
                                  "code": body.get("code"), "error": body.get("error")})
        status, body = 缺ContentLength请求(port)
        print("  %-24s → %d %-20s %s" % ("POST /ask 缺 Content-Length", status,
                                        body.get("code", "-"), body.get("error", "")[:38]))
        out["errors"].append({"case": "POST /ask 缺 Content-Length", "status": status,
                              "code": body.get("code"), "error": body.get("error")})

        # ---------------- 5. 幂等 ----------------
        print("\n【5】幂等：同一个 id T001 再发一次")
        status, h_before = 发请求(port, "GET", "/history?limit=50")
        status, body = 发请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "T001"})
        status, h_after = 发请求(port, "GET", "/history?limit=50")
        print("  再发前历史 %d 行 → 再发后 %d 行（应不变）｜ 返回 id=%s saved=%s" % (
            h_before["total"], h_after["total"], body["id"], body["saved"]))
        out["idempotent"] = {"before": h_before["total"], "after": h_after["total"],
                             "status": status, "saved": body.get("saved")}
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---------------- 6. 持久化 ----------------
    print("\n【6】持久化：关掉服务，换一个新服务再查")
    httpd2, port2, svc2 = 起服务(db, log_path)
    try:
        status, h = 发请求(port2, "GET", "/history?limit=1")
        status2, st2 = 发请求(port2, "GET", "/stats")
        print("  新服务 GET /history?limit=1 → 最新 id=%s ｜ 历史总行数=%d" % (
            h["items"][0]["id"], st2["history"]["total"]))
        print("  新服务 GET /stats → 服务计数重新从 0 开始：requests=%d ｜ 库里历史仍是 %d 行" % (
            st2["service"]["requests"], st2["history"]["total"]))
        out["persist"] = {"latest_id": h["items"][0]["id"],
                          "history_total": st2["history"]["total"],
                          "fresh_service_requests": st2["service"]["requests"]}
    finally:
        httpd2.shutdown()
        httpd2.server_close()

    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s" % os.path.basename(DATA_JSON))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
========================================================================
第 40 课综合实战：留言小助手 HTTP API（本机 127.0.0.1:4902）
========================================================================

【1】POST /ask × 5 条（办事 1 步 / 办事 3 步 / 反馈 / 反问 / 闲聊）
  [200] id=T001 route=task     intent=stock_check        sentiment=- steps=1 tools=查库存 reply=查库存(番茄)=番茄 还剩 十份
  [200] id=T002 route=task     intent=cost_and_stock     sentiment=- steps=3 tools=查价格,查库存,算运费 reply=查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；…
  [200] id=T003 route=feedback intent=-                  sentiment=差评 steps=0 tools=- reply=已登记为【差评】（好评 -20.563 / 差评 -15.986）；…
  [200] id=T004 route=clarify  intent=-                  sentiment=- steps=0 tools=- reply=想帮您办，但还缺信息：有办事意图，但信息不全或没有对应流程（缺商品名…
  [200] id=T005 route=chat     intent=-                  sentiment=- steps=0 tools=- reply=您好！我可以帮您：① 查价格/库存/运费/订单（例：土豆送到乡下多少…

【2】GET /history：过滤 / 搜索 / 分页 / 封顶 / 转义
  默认 limit=3 → total=24 count=3 ids=['T005', 'T004', 'T003']
  route=task → total=10 ids=['T002', 'T001', 'M08', 'M07', 'M06', 'M05', 'M04', 'M03', 'M02', 'M01']
  q=退款 → total=2 ids=['T003', 'M11']
  q=退款&route=feedback → total=2 ids=['T003', 'M11']
  limit=2&offset=2 → total=24 ids=['T003', 'T002']
  limit=999 → 封顶后 limit=50 count=24
  q=% → total=0（应 0）
  q=_ → total=0（应 0）
  q=注入串 → total=0（应 0）

【3】GET /stats：一份体检报告
  留言：总数 40 ｜ 回复 10 ｜ 未回复 30 ｜ 提及退款 8 ｜ 平均 17.40 字
  标签 好评：20 条 ｜ 平均 15.75 字 ｜ 退款 0 条 ｜ 0.0%
  标签 差评：20 条 ｜ 平均 19.05 字 ｜ 退款 8 条 ｜ 40.0%
  历史：总 24 行 ｜ 运行日志 2 行 ｜ 路由 {'task': 10, 'feedback': 9, 'chat': 3, 'clarify': 2}
  反馈情感：{'好评': 4, '差评': 5} ｜ 工具：{'查价格': 9, '查库存': 6, '算运费': 6, '查订单': 2}（合计 23）
  服务：requests=5 ok=5 errors=0 avg_ms=3.606 max_ms=17.769 by_status={'200': 5}

【4】错误矩阵：状态码 + code + error 一句话
  GET /ask                 → 405 METHOD_NOT_ALLOWED   /ask 请用 POST，不要用 GET
  POST /stats              → 405 METHOD_NOT_ALLOWED   /stats 只支持 GET
  GET /nope                → 404 NOT_FOUND            没有这个地址：/nope
  POST /ask 非法 JSON        → 400 BAD_JSON             请求体不是合法 JSON：Expecting property name e
  POST /ask 缺 text         → 400 BAD_REQUEST          请求体必须是 {"text": "你要说的话"}
  POST /ask text=123       → 400 BAD_TYPE             text 必须是字符串，收到的是 int
  POST /ask 空串             → 400 EMPTY_TEXT           消息不能为空
  POST /ask 201 字          → 413 TOO_LONG             消息太长（201 字），上限 200 字
  POST /ask 超大请求体          → 413 TOO_LARGE            请求体 5011 字节，上限 4096 字节
  GET /history?limit=abc   → 400 BAD_QUERY            limit 必须是整数，收到 'abc'
  GET /history?limit=0     → 400 BAD_QUERY            limit 不能小于 1，收到 0
  GET /history?route=nope  → 400 BAD_QUERY            route 只能是 task / feedback / clarify / 
  POST /ask id=123         → 400 BAD_REQUEST          id 必须是不超过 32 个字符的非空字符串
  POST /ask 缺 Content-Length → 411 LENGTH_REQUIRED      请求头缺少 Content-Length

【5】幂等：同一个 id T001 再发一次
  再发前历史 24 行 → 再发后 24 行（应不变）｜ 返回 id=T001 saved=True

【6】持久化：关掉服务，换一个新服务再查
  新服务 GET /history?limit=1 → 最新 id=T005 ｜ 历史总行数=24
  新服务 GET /stats → 服务计数重新从 0 开始：requests=0 ｜ 库里历史仍是 24 行

已写出：数据40.json
```

### 逐组拆解（对着输出看）

#### 【1】`POST /ask` 五条：一个入口，四条出路

| id | 输入 | 状态码 | 路由 | 意图/情感 | 步骤 | 工具 |
|---|---|---|---|---|---|---|
| T001 | 番茄还有货吗？ | 200 | `task` | `stock_check` | 1 | 查库存 |
| T002 | 土豆送到乡下多少钱？还有货吗？ | 200 | `task` | `cost_and_stock` | 3 | 查价格,查库存,算运费 |
| T003 | 退款到账了吗？昨天申请的退款到现在没动静。 | 200 | `feedback` | 情感 差评 | 0 | — |
| T004 | 送到小区要运费吗？ | 200 | `clarify` | — | 0 | — |
| T005 | 你好，在吗？ | 200 | `chat` | — | 0 | — |

这五条就是第 32 课小助手的「四条出路」原样搬到 HTTP 上：

- **办事专线**（task）：`T001` 只查库存，1 步；`T002` 要「查价格 → 查库存 → 算运费」3 步，`tools` 是列表 `["查价格","查库存","算运费"]`。`handle()` 返回的 `detail.tools` 本来就是列表，服务层落库时用 `",".join(...)` 存成 `"查价格,查库存,算运费"`，读出来再 `split(",")` 变回列表——**数据库里存字符串，API 返回列表**，对调用方更友好。
- **反馈专线**（feedback）：`T003` 判成「差评」。注意 `reply` 里还有好评/差评分值、关键词、最像的留言、主题堆——这些都在 `reply` 文本里，API 另外把 `sentiment` 单独提出来放进响应，方便程序直接判断，不用去解析文本。
- **反问**（clarify）：`T004`「送到小区要运费吗？」缺商品名，返回反问话术。
- **闲聊**（chat）：`T005` 兜底话术。

> **一个诚实提醒**：[第 32 课](/py-tech-stack/32-nlp/)就发现反馈模型对「包装结实，苹果一个没压坏，放心。」（M10，标注好评）会判成差评（关键词「放心」在训练语料里多出现在差评中）。本课 API 原样返回模型的判定，**不会偷偷改成标准答案**。接口测试测的是「路由/字段/落库/状态码」，不是「模型准确率」；模型准不准是[第 18 课](/py-tech-stack/18/)的事。

#### 【2】`GET /history`：过滤、搜索、分页、封顶、转义

| 请求 | 返回 | 说明 |
|---|---|---|
| `?limit=3` | `total=24 count=3 ids=['T005','T004','T003']` | 总 24 = 19 + 5；最新 3 条按写入时间倒序，同一秒按编号倒序 |
| `?route=task&limit=50` | `total=10`，ids 从 `T002,T001,M08…M01` | 原 8 条 task + T001 + T002 = 10 |
| `?q=退款` | `total=2 ids=['T003','M11']` | 新发的 T003 与第 32 课的 M11 都含「退款」 |
| `?q=退款&route=feedback` | `total=2` | 两条都是 feedback |
| `?limit=2&offset=2` | `total=24 ids=['T003','T002']` | 跳过最新 2 条，取第 3、4 条 |
| `?limit=999` | `limit=50 count=24` | 不报错，封顶 50；24 < 50 所以全返回 |
| `?q=%`（URL 里写 `%25`） | `total=0` | `%` 被转义成普通字符，没有留言输入里真的含 `%` |
| `?q=_` | `total=0` | `_` 同样被转义 |
| `?q=' OR '1'='1`（URL 编码后） | `total=0` | 参数化把整串当普通文字，找不到 |

**注意 `q=%25`**：URL 里的 `%` 是转义符号（`%25` 才代表 `%` 本身），客户端要先用 `urllib.parse.quote("退款")` 把中文编码成 `%E9%80%80%E6%AC%BE` 再拼进 URL；直接把中文写进 URL，`urllib` 会抛 `UnicodeEncodeError`（坑 15）。服务端 `parse_qs` 会自动把 `%XX` 解码回中文，所以服务层拿到的 `q` 已经是「退款」两个字。

#### 【3】`GET /stats`：一份体检报告

```text
留言：总数 40 ｜ 回复 10 ｜ 未回复 30 ｜ 提及退款 8 ｜ 平均 17.40 字
标签 好评：20 条 ｜ 平均 15.75 字 ｜ 退款 0 条 ｜ 0.0%
标签 差评：20 条 ｜ 平均 19.05 字 ｜ 退款 8 条 ｜ 40.0%
历史：总 24 行 ｜ 运行日志 2 行 ｜ 路由 {'task': 10, 'feedback': 9, 'chat': 3, 'clarify': 2}
反馈情感：{'好评': 4, '差评': 5} ｜ 工具：{'查价格': 9, '查库存': 6, '算运费': 6, '查订单': 2}（合计 23）
服务：requests=5 ok=5 errors=0 avg_ms=3.005 max_ms=14.706 by_status={'200': 5}
```

对一下账：

- 历史 19 + 5 = 24；路由 8/8/2/1 + 新 5 条（task +2、feedback +1、clarify +1、chat +1）= **10/9/2/3**，加起来 10+9+2+3 = 24。
- 情感 好评 4 / 差评 4 + T003 一条差评 = **4 / 5**，合计 9 = feedback 条数。
- 工具 8/4/5/2 + T001 查库存 1 + T002 查价格/查库存/算运费 各 1 = **9/6/6/2**，合计 23 = 原 19 + 4。
- 服务 `requests=5`：这一行是在发完 5 条 `/ask`、9 条 `/history`、1 条 `/stats` 之后打的——`/history` 和 `/stats` 不记账，所以只有 5。`avg_ms=3.005` 是把 5 条 `/ask` 的耗时取平均；`max_ms=14.706` 是 T003 第一次走反馈专线（要初始化反馈模型），所以最慢。

#### 【4】错误矩阵：14 条请求，14 个明确答案

| 场景 | 状态码 | `code` | 一句话原因 |
|---|---|---|---|
| GET /ask | 405 | `METHOD_NOT_ALLOWED` | `/ask` 只收 POST |
| POST /stats | 405 | `METHOD_NOT_ALLOWED` | `/stats` 只收 GET |
| GET /nope | 404 | `NOT_FOUND` | 没有这个地址 |
| POST /ask 非法 JSON | 400 | `BAD_JSON` | `{bad` 不是 JSON |
| POST /ask 缺 text | 400 | `BAD_REQUEST` | 只有 `txt`，没有 `text` |
| POST /ask text=123 | 400 | `BAD_TYPE` | `text` 必须是字符串 |
| POST /ask 空串 | 400 | `EMPTY_TEXT` | 全是空格，去掉后为空 |
| POST /ask 201 字 | 413 | `TOO_LONG` | 业务上限 200 字 |
| POST /ask 超大请求体 | 413 | `TOO_LARGE` | 5011 字节 > 4096 字节 |
| GET /history?limit=abc | 400 | `BAD_QUERY` | `limit` 必须是整数 |
| GET /history?limit=0 | 400 | `BAD_QUERY` | `limit` 不能小于 1 |
| GET /history?route=nope | 400 | `BAD_QUERY` | `route` 只能是四个值之一 |
| POST /ask id=123 | 400 | `BAD_REQUEST` | `id` 必须是非空字符串 |
| POST /ask 缺 Content-Length | 411 | `LENGTH_REQUIRED` | 裸 socket 故意不带长度头 |

> 第 14 条是用裸 `socket` 发的：`urllib` 会自动帮你算 `Content-Length`，所以想测 411 只能绕过 `urllib`，手写请求行 + 头 + 空行。这也说明：**库帮你做的越多，你越不容易看到协议本身的样子；偶尔用裸 socket 发一次，就懂了。**

#### 【5】幂等：同一个 id 再发一次

`T001` 再发一次：历史 24 → 24（不变），返回 `id=T001 saved=True`。为什么？因为 `UPSERT` 的冲突目标是主键 `消息编号`：第二次来撞主键 → `DO UPDATE` 更新那一行，不 INSERT 新行。**这让「客户端超时重发」变得安全**：网络抖动时客户端不知道上次成没成功，重发同一个 id 不会多出一条重复记录。

#### 【6】持久化：关掉服务，换一个新服务再查

第一台服务 `shutdown()` + `server_close()` 后，新起一台指向同一个 `留言库40.db`：`GET /history?limit=1` 最新还是 `T005`，历史总行数还是 24；但 `GET /stats` 的 `service.requests` 是 **0**——因为服务计数在内存里，进程/服务对象一换就清零；**库里落的数据才是持久的**。

> 这条边界很重要：**「服务状态」和「业务数据」要分开看**。重启后 `requests` 归零是正常的（它只代表这一个服务实例接了多少单）；如果你需要「跨重启的请求总数」，得把计数也写进数据库（比如 `运行日志` 表每批 +1），那是下一步扩展。

### 验证点（1 分钟）

跑 `python day40_client.py`，看到这几行就算过：

```text
[200] id=T001 route=task     intent=stock_check        ... steps=1 tools=查库存
默认 limit=3 → total=24 count=3 ids=['T005', 'T004', 'T003']
留言：总数 40 ｜ 回复 10 ｜ 未回复 30 ｜ 提及退款 8 ｜ 平均 17.40 字
再发前历史 24 行 → 再发后 24 行（应不变）
```

---

## 第 5 站：并发实测 `day40_concurrency.py`——10 个线程同时问，会不会写坏库？（约 8 分钟）

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（4/6）](/images/lessons/py-tech-stack/40-http-api-04.webp)

### 这一步解决什么问题

第 3 站用了 `ThreadingHTTPServer`，意思是「多个请求可以同时进来」。但 SQLite 同一时刻只允许一个写者，Python 又有 GIL（全局解释器锁）。**并发进来会不会报 `database is locked`？会不会丢数？吞吐会不会涨 10 倍？** 不靠嘴说，实测。

### 新增或改动了什么

- 新增 `day40_concurrency.py`：先 `assistant34.get_feedback()` 预热反馈模型（避免第一条反馈请求把模型初始化时间算进实验），然后：
  1. 串行 40 条 `POST /ask`（`S001`~`S040`）；
  2. 并发 10 线程 × 4 条 = 40 条（`C001`~`C040`），用 `concurrent.futures.ThreadPoolExecutor`；
  3. 并发 10 线程发同一个 `id=SAME01`；
- 用独立副本 `并发40.db`，不动主库；结果写 `并发数据40.json`。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_concurrency.py —— 第 40 课·第 5 站：多线程同时打接口，会不会把库写坏？

ThreadingHTTPServer 每来一个请求就开一条线程。如果所有线程共用「同一条 sqlite 连接」，
SQLite 会直接报错；就算各自开连接，同时写也要排队（busy_timeout 等锁）。
本脚本实测三件事：
    1. 串行 20 条 POST /ask：总耗时 / 平均 / 吞吐（条/秒）
    2. 并发 10 线程 × 4 条 = 40 条 POST /ask：状态码分布、总耗时、吞吐、加速比
    3. 并发 10 线程发同一个 id：10 条全部 200，历史只多 1 行（UPSERT 幂等 + 锁排队）

运行：python day40_concurrency.py  →  写出 并发数据40.json
"""
import concurrent.futures
import json
import os
import threading
import time
import urllib.error
import urllib.request

import assistant34
import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "并发数据40.json")
TEXTS = [
    "番茄还有货吗？",
    "苹果和鸡蛋哪个便宜？",
    "退款到账了吗？昨天申请的退款到现在没动静。",
    "蔬菜新鲜，分量足，实惠。",
    "送到小区要运费吗？",
]

def 发(port, mid, text):
    data = json.dumps({"text": text, "id": mid}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d/ask" % port, data=data, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def 查历史总数(port):
    with urllib.request.urlopen("http://127.0.0.1:%d/history?limit=1" % port, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))["total"]

def main():
    db = day40_build.准备库(os.path.join(HERE, "并发40.db"))
    assistant34.get_feedback()          # 先把反馈模型热起来，避免第一条反馈请求把初始化时间算进实验
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    out = {"port": port}

    try:
        print("=" * 72)
        print("第 40 课并发实测：ThreadingHTTPServer + 每请求独立 SQLite 连接（WAL）")
        print("=" * 72)

        # 1) 串行 40 条（与后面并发 40 条同工作量，才好比）
        t0 = time.perf_counter()
        statuses = []
        for i in range(40):
            st, body = 发(port, "S%03d" % (i + 1), TEXTS[i % len(TEXTS)])
            statuses.append(st)
        serial_s = time.perf_counter() - t0
        total_rows = 查历史总数(port)
        print("\n【1】串行 40 条 POST /ask")
        print("  状态码分布：%s ｜ 历史总行数：%d（19 + 40）" % (
            {s: statuses.count(s) for s in sorted(set(statuses))}, total_rows))
        print("  总耗时 %.1f 毫秒 ｜ 平均 %.2f 毫秒/条 ｜ 吞吐 %.1f 条/秒" % (
            serial_s * 1000, serial_s * 1000 / 40, 40 / serial_s))
        out["serial"] = {"n": 40, "ms": round(serial_s * 1000, 1),
                         "avg_ms": round(serial_s * 1000 / 40, 2),
                         "qps": round(40 / serial_s, 1), "rows": total_rows}

        # 2) 并发 10 线程 × 4 条 = 40 条（与串行同工作量）
        jobs = [("C%03d" % (i + 1), TEXTS[i % len(TEXTS)]) for i in range(40)]
        t0 = time.perf_counter()
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            futs = [ex.submit(发, port, mid, text) for mid, text in jobs]
            for f in concurrent.futures.as_completed(futs):
                results.append(f.result())
        conc_s = time.perf_counter() - t0
        sts = [s for s, _ in results]
        total_rows2 = 查历史总数(port)
        print("\n【2】并发 10 线程 × 4 条 = 40 条 POST /ask（与串行同为 40 条）")
        print("  状态码分布：%s ｜ 历史总行数：%d（19 + 40 + 40）" % (
            {s: sts.count(s) for s in sorted(set(sts))}, total_rows2))
        print("  总耗时 %.1f 毫秒 ｜ 平均 %.2f 毫秒/条（按墙钟摊）｜ 吞吐 %.1f 条/秒" % (
            conc_s * 1000, conc_s * 1000 / 40, 40 / conc_s))
        print("  与串行比：墙钟加速 %.2f 倍 ｜ 吞吐是串行的 %.2f 倍" % (
            serial_s / conc_s, (40 / conc_s) / (40 / serial_s)))
        out["concurrent"] = {"workers": 10, "n": 40, "ms": round(conc_s * 1000, 1),
                             "avg_ms": round(conc_s * 1000 / 40, 2),
                             "qps": round(40 / conc_s, 1), "rows": total_rows2,
                             "speedup": round(serial_s / conc_s, 2),
                             "qps_ratio": round((40 / conc_s) / (40 / serial_s), 2),
                             "statuses": {str(s): sts.count(s) for s in sorted(set(sts))}}

        # 3) 并发同一个 id
        print("\n【3】并发 10 线程发同一个 id=SAME01")
        before = 查历史总数(port)
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            futs = [ex.submit(发, port, "SAME01", "番茄还有货吗？") for _ in range(10)]
            res3 = [f.result() for f in futs]
        after = 查历史总数(port)
        sts3 = [s for s, _ in res3]
        print("  状态码分布：%s ｜ 历史行数：%d → %d（只多 %d 行）" % (
            {s: sts3.count(s) for s in sorted(set(sts3))}, before, after, after - before))
        out["same_id"] = {"n": 10, "before": before, "after": after,
                          "statuses": {str(s): sts3.count(s) for s in sorted(set(sts3))}}
    finally:
        httpd.shutdown()
        httpd.server_close()

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s" % os.path.basename(OUT_JSON))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
========================================================================
第 40 课并发实测：ThreadingHTTPServer + 每请求独立 SQLite 连接（WAL）
========================================================================

【1】串行 40 条 POST /ask
  状态码分布：{200: 40} ｜ 历史总行数：59（19 + 40）
  总耗时 378.2 毫秒 ｜ 平均 9.46 毫秒/条 ｜ 吞吐 105.8 条/秒

【2】并发 10 线程 × 4 条 = 40 条 POST /ask（与串行同为 40 条）
  状态码分布：{200: 40} ｜ 历史总行数：99（19 + 40 + 40）
  总耗时 355.5 毫秒 ｜ 平均 8.89 毫秒/条（按墙钟摊）｜ 吞吐 112.5 条/秒
  与串行比：墙钟加速 1.06 倍 ｜ 吞吐是串行的 1.06 倍

【3】并发 10 线程发同一个 id=SAME01
  状态码分布：{200: 10} ｜ 历史行数：99 → 100（只多 1 行）

已写出：并发数据40.json
```

### 代码拆解

#### 1. 结果怎么看：全 200、行数对、同 id 只多 1 行

- **串行 40 条**：状态码 `{200: 40}`，历史 `19 + 40 = 59` 行。
- **并发 40 条**：状态码 `{200: 40}`，历史 `59 + 40 = 99` 行。**没有一条 500，没有 `database is locked`，没有少行。**
- **同 id 并发 10 次**：状态码 `{200: 10}`，历史 `99 → 100`，只多 1 行。10 条线程同时 UPSERT 同一个主键，SQLite 写锁让它们排队：第一个 INSERT，后面 9 个走 `DO UPDATE`，最终还是一行。

#### 2. 为什么 10 线程没有快 10 倍？（本课最重要的一个「反直觉」）

看数字：串行 40 条约 378 毫秒（约 105.8 条/秒），并发 10 线程 40 条约 355 毫秒（约 112.5 条/秒），**只有 1.06 倍**，离「10 倍」差得远。

原因在第 37 课讲过：**`handle()` 是纯 Python 代码（规则路由、反馈模型打分、办事流程），CPU 密集且全程拿着 GIL**。`ThreadingHTTPServer` 能让 10 个连接「同时在线」，但同一时刻只有一个线程在执行 Python 字节码；其他线程在等 GIL，再加上线程切换和 SQLite 写锁排队的开销，吞吐几乎不涨（1.06 倍属于正常波动）。

那并发有什么用？**对「等 I/O」的活（读网络、读磁盘、等数据库返回）有用**——线程等 I/O 时会放掉 GIL，别的线程能接着跑；对「纯 Python 计算」没用。本课接口的耗时大头是 `handle()` 的计算（尤其反馈专线），所以线程数上去了吞吐上不去。

> 想让接口吞吐真正上去，有三条路（[第 37 课](/py-tech-stack/37/)）：① 多进程（绕开 GIL，每个进程一个解释器）；② 把耗时计算拆成外部服务/缓存；③ 用异步 I/O 处理等待，计算仍交给线程池/进程池。**先测再优化**——本课 10 线程 100 条/秒已经够小区团购用，别为了「看起来快」把架构搞复杂。

#### 3. 为什么每请求独立连接 + WAL 能扛住并发写？

- **每请求独立连接**：`助手服务._连接()` 每次新建，线程 A 的连接不会被线程 B 用，避开 `check_same_thread` 报错。
- **WAL**：写者把改动追加到 `-wal` 文件，读者可以同时读旧页；写者之间靠 SQLite 的写锁排队，`busy_timeout=5000` 让排队的写者最多等 5 秒而不是立刻报错。
- **UPSERT 幂等**：同 id 并发不会变成多行，因为主键冲突后走 UPDATE。

> 如果换成「所有线程共用一条连接 + 不加锁」，第 8 站坑 16 会看到 `ProgrammingError: SQLite objects created in a thread can only be used in that same thread.`；如果去掉 `busy_timeout` 且并发写入很猛，可能看到 `OperationalError: database is locked`。**这两条就是并发写库最常见的两道红线。**

#### 4. `ThreadPoolExecutor` 的用法（顺手复习第 37 课）

```text
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(发, port, mid, text) for mid, text in jobs]
    for f in concurrent.futures.as_completed(futs):
        results.append(f.result())
```

- `submit(函数, 参数...)`：把 40 个任务丢进线程池，立刻返回 40 张「提货单」（Future），不阻塞。
- `as_completed(futs)`：谁先干完谁先返回，用来收集结果；顺序不重要，因为每条请求带自己的 `id`。
- `with` 结束时线程池自动等所有任务收尾并关闭。

### 验证点（1 分钟）

跑 `python day40_concurrency.py`，必须看到：

```text
【2】并发 10 线程 × 4 条 = 40 条 POST /ask（与串行同为 40 条）
  状态码分布：{200: 40} ｜ 历史总行数：99（19 + 40 + 40）
【3】并发 10 线程发同一个 id=SAME01
  状态码分布：{200: 10} ｜ 历史行数：99 → 100（只多 1 行）
```

---

## 第 6 站：口径对账 `day40_verify.py`——HTTP 返回的数字 == 直接查库的数字（约 5 分钟）

### 这一步解决什么问题

接口最容易出的问题不是报错，而是「**不报错但数字不对**」：`/stats` 说留言 40 条，库里其实是 39 条；`/history` 的 `total` 说 24，`COUNT(*)` 是 23。这种错不会让程序崩，只会让老板看着报表做错决定。

所以这一站起一个服务，把 `/stats` 与 `/history` 的每个数字和「直接调第 39 课仓库类」的结果**逐项比对**，17 项全一致才算口径对齐。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_verify.py —— 第 40 课·第 6 站：口径对账（HTTP 返回的数字 == 直接查库的数字）

接口最容易出的问题不是报错，而是「不报错但数字不对」：
    /stats 说 40 条留言，库里其实是 39 条；/history 的 total 说 24，COUNT(*) 是 23。
本脚本起一个服务，把 /stats 与 /history 的每个数字和「直接调第 39 课仓库类」的结果逐项比对。

运行：python day40_verify.py  →  写出 对账40.json
"""
import json
import os
import threading
import urllib.request

import day39_store as S
import day40_api as API
import day40_build
from day40_service import 助手服务
from day39_history import 历史仓库

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "对账40.json")

def 取(port, path):
    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def main():
    db = day40_build.准备库(os.path.join(HERE, "对账40.db"))
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        st = 取(port, "/stats")
        with S.留言仓库(db) as 留言仓:
            概览 = 留言仓.概览()
            标签统计 = 留言仓.按标签统计()
        with 历史仓库(db) as 历史仓:
            路由统计 = 历史仓.按路由统计()
            情感统计 = 历史仓.按情感统计()
            历史总数 = 历史仓.总数()
            日志数 = 历史仓.日志条数()
            工具 = {t: 历史仓.工具次数(t) for t in ("查价格", "查库存", "算运费", "查订单")}
            m05 = 历史仓.查一条("M05")
            m05_api = 取(port, "/history?limit=50")["items"]
            m05_item = [x for x in m05_api if x["id"] == "M05"][0]

        checks = [
            ("留言总数", 概览["留言数"], st["messages"]["total"]),
            ("回复数", 概览["回复数"], st["messages"]["replies"]),
            ("未回复", 概览["未回复"], st["messages"]["unreplied"]),
            ("提及退款", 概览["退款条数"], st["messages"]["refund_mentions"]),
            ("全表平均字数", 概览["全表平均字数"], st["messages"]["avg_chars"]),
            ("标签统计行数", len(标签统计), len(st["labels"])),
            ("历史总数", 历史总数, st["history"]["total"]),
            ("运行日志行数", 日志数, st["history"]["log_rows"]),
            ("按路由统计行数", len(路由统计), len(st["history"]["by_route"])),
            ("按路由条数", {r["路由"]: r["条数"] for r in 路由统计},
             {r["路由"]: r["条数"] for r in st["history"]["by_route"]}),
            ("按情感统计", {r["情感"]: r["条数"] for r in 情感统计},
             {r["情感"]: r["条数"] for r in st["history"]["sentiment"]}),
            ("工具次数", 工具, st["history"]["tools"]),
            ("M05 路由", m05["路由"], m05_item["route"]),
            ("M05 意图", m05["意图"], m05_item["intent"]),
            ("M05 步骤数", m05["步骤数"], m05_item["steps"]),
            ("M05 工具", m05["工具"], ",".join(m05_item["tools"])),
            ("M05 回复", m05["回复"], m05_item["reply"]),
        ]
        print("=" * 72)
        print("第 40 课口径对账：HTTP 返回 vs 直接查库（留言库40.db）")
        print("=" * 72)
        all_ok = True
        for name, a, b in checks:
            same = (a == b)
            all_ok = all_ok and same
            print("  %-14s 直接查库=%-28s HTTP=%-28s %s" % (
                name, str(a)[:28], str(b)[:28], "一致" if same else "不一致！"))
        print("  全部一致？", all_ok)

        # 再验证 /history 过滤口径：route=feedback 的条数 == 库里 GROUP BY 的 feedback 数
        h_fb = 取(port, "/history?route=feedback&limit=50")
        print("  /history?route=feedback → total=%d（库里 %d）" % (
            h_fb["total"], {r["路由"]: r["条数"] for r in 路由统计}.get("feedback", 0)))

        out = {"checks": [{"name": n, "db": a, "http": b, "same": a == b} for n, a, b in checks],
               "all_same": all_ok, "feedback_total": h_fb["total"]}
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2, default=str)
        print("\n已写出：%s" % os.path.basename(OUT_JSON))
    finally:
        httpd.shutdown()
        httpd.server_close()

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
========================================================================
第 40 课口径对账：HTTP 返回 vs 直接查库（留言库40.db）
========================================================================
  留言总数           直接查库=40                           HTTP=40                           一致
  回复数            直接查库=10                           HTTP=10                           一致
  未回复            直接查库=30                           HTTP=30                           一致
  提及退款           直接查库=8                            HTTP=8                            一致
  全表平均字数         直接查库=17.4                         HTTP=17.4                         一致
  标签统计行数         直接查库=2                            HTTP=2                            一致
  历史总数           直接查库=19                           HTTP=19                           一致
  运行日志行数         直接查库=2                            HTTP=2                            一致
  按路由统计行数        直接查库=4                            HTTP=4                            一致
  按路由条数          直接查库={'feedback': 8, 'task': 8, ' HTTP={'feedback': 8, 'task': 8, ' 一致
  按情感统计          直接查库={'好评': 4, '差评': 4}           HTTP={'好评': 4, '差评': 4}           一致
  工具次数           直接查库={'查价格': 8, '查库存': 4, '算运费':  HTTP={'查价格': 8, '查库存': 4, '算运费':  一致
  M05 路由         直接查库=task                         HTTP=task                         一致
  M05 意图         直接查库=order_and_freight            HTTP=order_and_freight            一致
  M05 步骤数        直接查库=2                            HTTP=2                            一致
  M05 工具         直接查库=查订单,算运费                      HTTP=查订单,算运费                      一致
  M05 回复         直接查库=查订单(A1024)=订单 A1024 已 发货；算运费 HTTP=查订单(A1024)=订单 A1024 已 发货；算运费 一致
  全部一致？ True
  /history?route=feedback → total=8（库里 8）

已写出：对账40.json
```

### 代码拆解

1. **对账的三方**：左边「直接查库」= 第 39 课 `day39_store.留言仓库`（`概览()`、`按标签统计()`）与 `day39_history.历史仓库`（`按路由统计()`、`按情感统计()`、`工具次数()`、`查一条("M05")`）；右边「HTTP」= `GET /stats` 与 `GET /history?limit=50` 里 M05 那条。**用两套独立入口读同一份库，结果必须逐字相同**。
2. **为什么对 17 项**：留言 5 项（总数/回复/未回复/退款/均字数）+ 标签行数 + 历史总数 + 日志行数 + 路由行数 + 路由条数字典 + 情感字典 + 工具字典 + M05 的 5 个字段（路由/意图/步骤/工具/回复）= 17。覆盖了 `stats` 的每个块和 `history` 的字段映射。
3. **`全部一致？ True`**：这一行是本课的「口径保险」。以后改 SQL、改字段名、改视图，只要跑一次 `day40_verify.py`，就能立刻知道 HTTP 层有没有把数字读歪。
4. **`/history?route=feedback → total=8（库里 8）`**：额外验证过滤条件与 `GROUP BY` 口径一致（初始库 19 条里 feedback 正好 8 条）。

### 验证点（30 秒）

跑 `python day40_verify.py`，看到最后一行 `全部一致？ True` 和 `/history?route=feedback → total=8（库里 8）`。

### 小练习（2 分钟）

1. 如果把 `stats()` 里的 `avg_chars` 从 `ROUND(..., 2)` 改成不 `ROUND`，对账会失败吗？为什么？
2. 如果只测「HTTP 返回 200」而不做对账，可能漏掉哪类 bug？举一个本课数据里的例子。

<details>
<summary>答案</summary>
1. 会失败（或不一致）：`留言仓库.概览()` 里 `全表平均字数` 是 `ROUND(AVG(LENGTH(留言)), 2)` → 17.4；如果 `stats()` 不 ROUND，`AVG` 会返回很长的小数（如 17.4 的精确浮点表示），两边 `==` 不一定相等。**同一口径要在两处用同一个 ROUND**，或者对账时约定精度。
2. 会漏掉「不报错但结果错」：比如 `stats()` 把 `unreplied` 写成 `total - replies`（40 − 10 = 30，碰巧对，但如果一条留言有多条回复就会错）；或者 `tools` 计数公式写错少算 1 次；或者 `history` 的 `route=feedback` 过滤条件写成 `LIKE` 把 `feedback` 前缀也匹配进来。这些都会返回 200，只有对账/手算能抓出来。
</details>

### 英语小课堂 3：并发与对账相关词汇

| 英文 | 大白话 | 在本课对应 |
|---|---|---|
| concurrency | 并发（同时处理多个任务） | 10 线程同时 `/ask` |
| thread / thread pool | 线程 / 线程池 | `ThreadingHTTPServer` / `ThreadPoolExecutor` |
| race condition | 竞态（抢着改同一份数据） | `requests += 1` 不加锁会少算 |
| lock | 锁 | `threading.Lock`；SQLite 写锁 |
| GIL（Global Interpreter Lock） | 全局解释器锁 | 纯 Python 计算线程再多也难加速 |
| WAL（Write-Ahead Logging） | 预写日志 | 读写不互相挡，写者排队 |
| reconciliation | 对账 | `day40_verify.py` 17 项核对 |
| round-trip | 往返 | 一次请求 + 一次响应 |

---

## 第 7 站：手算 10 段 `day40_handcalc.py`——数学薄弱也能按计算器核对（约 8 分钟）

### 这一步解决什么问题

接口跑通了，但数字为什么是这些？**「会跑」和「知道为什么是这个数」是两回事。** 这一站挑 10 个最容易被问住的数字，先给公式，再用 Python 算一遍，打印「手算值 == 程序值」。你跟着按计算器，能把「百分比、字节、分页、吞吐」这些词真正变成自己的。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_handcalc.py —— 第 40 课·第 7 站：10 段手算（数学薄弱也能跟着按计算器核对）

每段都先给公式，再让 Python 算一遍，最后打印「手算值 == 程序值」。
运行：python day40_handcalc.py  →  写出 手算40.json
"""
import json
import math
import os
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
CONC = json.load(open(os.path.join(HERE, "并发数据40.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "手算40.json")

segs = []

def seg(title, lines):
    segs.append({"title": title, "lines": lines})
    print("\n【%d】%s" % (len(segs), title))
    for ln in lines:
        print("  " + ln)

def main():
    print("=" * 72)
    print("第 40 课手算 10 段：字节 / 分页 / 占比 / 状态码 / 吞吐 / 体积")
    print("=" * 72)

    # 1. UTF-8 字节账
    text = "番茄还有货吗？"
    body = json.dumps({"text": text, "id": "T001"}, ensure_ascii=False).encode("utf-8")
    zh_chars = len(text)
    zh_bytes = len(text.encode("utf-8"))
    wrapper = len(body) - zh_bytes
    seg("UTF-8 字节账：中文 1 字 = 3 字节",
        ["「%s」%d 个字符 × 3 字节 = %d 字节" % (text, zh_chars, zh_bytes),
         "整个请求体（含 id）%d 字节，其中中文占 %d 字节，外壳占 %d 字节" % (len(body), zh_bytes, wrapper),
         "所以 Content-Length 必须写「字节数」%d，不能写「字数」%d" % (len(body), len(json.dumps({"text": text, "id": "T001"}, ensure_ascii=False)))])

    # 2. 4096 字节上限
    cap = 4096
    full = cap // 3
    rest = cap % 3
    body201 = len(json.dumps({"text": "番" * 201}, ensure_ascii=False).encode("utf-8"))
    seg("4096 字节上限 vs 200 字业务上限",
        ["纯中文：%d ÷ 3 = %d 余 %d → 最多装 %d 个中文字（不带外壳）" % (cap, full, rest, full),
         "业务层上限 200 字 = 200 × 3 = 600 字节；201 字请求体 = 201 × 3 + 12 = %d 字节" % body201,
         "%d 字节 < %d 字节 → 201 字先被业务层拦成 413 TOO_LONG，不是 TOO_LARGE" % (body201, cap),
         "只有请求体 > 4096 字节（约 1365 个中文字）才会在 HTTP 层被拦成 413 TOO_LARGE"])

    # 3. URL 编码膨胀
    raw = "退款"
    enc = urllib.parse.quote(raw)
    seg("URL 编码：1 个中文字节 → %XX 三个字符",
        ["「%s」UTF-8 占 %d 字节 → percent-encoded 变成 %s（%d 个字符）" % (raw, len(raw.encode("utf-8")), enc, len(enc)),
         "膨胀倍数 = %d ÷ %d = %.1f 倍（每个字节变成 3 个 ASCII 字符）" % (len(enc), len(raw.encode("utf-8")), len(enc) / len(raw.encode("utf-8"))),
         "客户端必须先 quote() 再拼进 URL，否则 urllib 直接抛 UnicodeEncodeError"])

    # 4. 分页账
    total, limit = 24, 10
    pages = math.ceil(total / limit)
    counts = [min(limit, max(0, total - off)) for off in (0, 10, 20, 30)]
    seg("分页账：total=24，limit=10",
        ["第 1 页 offset=0  → %d 条" % counts[0],
         "第 2 页 offset=10 → %d 条" % counts[1],
         "第 3 页 offset=20 → %d 条（只剩 4 条）" % counts[2],
         "第 4 页 offset=30 → %d 条（越界返回空列表，不报错）" % counts[3],
         "总页数 = ceil(24 ÷ 10) = ceil(2.4) = %d 页" % pages])

    # 5. 路由占比
    base = {"task": 8, "feedback": 8, "chat": 2, "clarify": 1}
    after = {"task": 10, "feedback": 9, "chat": 3, "clarify": 2}
    lines = []
    for k in ("task", "feedback", "chat", "clarify"):
        lines.append("%-8s 原来 %d/19 = %.1f%% → 加 5 条后 %d/24 = %.1f%%" % (
            k, base[k], base[k] / 19 * 100, after[k], after[k] / 24 * 100))
    seg("路由占比：分母变了，占比要重算", lines)

    # 6. 状态码账（day40_client 第一台服务共 32 个请求）
    total_req = 5 + 9 + 1 + 14 + 3
    ok200 = 5 + 9 + 1 + 3
    err = {"400": 8, "405": 2, "404": 1, "413": 2, "411": 1}
    seg("状态码账：客户端一共发了 32 个请求",
        ["2xx 成功 = 5 次 /ask + 9 次 /history + 1 次 /stats + 3 次幂等验证 = %d 个（%.1f%%）" % (ok200, ok200 / total_req * 100),
         "4xx 客户端错 = 400×%d + 405×%d + 404×%d + 413×%d + 411×%d = %d 个（%.1f%%）" % (
             err["400"], err["405"], err["404"], err["413"], err["411"], sum(err.values()), sum(err.values()) / total_req * 100),
         "5xx 服务端错 = 0 个；合计 %d + %d = %d 个" % (ok200, sum(err.values()), total_req)])

    # 7. 幂等账
    seg("幂等账：UPSERT 让「重发」不涨行数",
        ["客户端：19（初始）+ 5（新消息）= 24 行；同 id T001 再发 1 次 → 仍 24 行",
         "并发实验（另起干净库）：19 + 40（串行）= 59；+ 40（并发）= 99；同 id 并发 10 次 → 99 → 100（只 +1）",
         "公式：历史行数 = 不同消息编号的个数，不是请求次数"])

    # 8. 工具次数对账
    before = {"查价格": 8, "查库存": 4, "算运费": 5, "查订单": 2}
    aft = {"查价格": 9, "查库存": 6, "算运费": 6, "查订单": 2}
    seg("工具次数对账：19 条 → 24 条",
        ["初始 19 条：8 + 4 + 5 + 2 = %d 次（= 第 39 课对账值）" % sum(before.values()),
         "加 5 条后：9 + 6 + 6 + 2 = %d 次；增量：查价格 +%d、查库存 +%d、算运费 +%d、查订单 +%d = +%d" % (
             sum(aft.values()), aft["查价格"] - before["查价格"], aft["查库存"] - before["查库存"],
             aft["算运费"] - before["算运费"], aft["查订单"] - before["查订单"], sum(aft.values()) - sum(before.values())),
         "T001 用 1 个工具（查库存）+ T002 用 3 个工具（查价格/查库存/算运费）= +4 次，对得上"])

    # 9. 吞吐与并发
    s_ms = CONC["serial"]["ms"]
    c_ms = CONC["concurrent"]["ms"]
    s_qps = 40 / (s_ms / 1000)
    c_qps = 40 / (c_ms / 1000)
    ideal = s_qps * 10
    seg("吞吐与并发：10 线程为什么没快 10 倍",
        ["串行 40 条 %.1f 毫秒 → 平均 %.2f 毫秒/条 → 吞吐 40 ÷ %.3f = %.1f 条/秒" % (s_ms, s_ms / 40, s_ms / 1000, s_qps),
         "并发 10 线程 40 条 %.1f 毫秒 → 吞吐 40 ÷ %.3f = %.1f 条/秒" % (c_ms, c_ms / 1000, c_qps),
         "并发吞吐 ÷ 串行吞吐 = %.1f ÷ %.1f = %.2f 倍（远不到 10 倍）" % (c_qps, s_qps, c_qps / s_qps),
         "若线性加速应为 %.1f × 10 = %.1f 条/秒；实际只到 %.1f%% → 瓶颈是 GIL（纯 Python 的 handle 不让出锁）" % (
             s_qps, ideal, c_qps / ideal * 100)])

    # 10. 响应体积与库体积（库应为刚跑完 day40_client 的状态：助手历史 24 行）
    import sqlite3
    conn = sqlite3.connect(os.path.join(HERE, "留言库40.db"))
    rows = sum(conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
               for t in ("留言", "标签说明", "回复", "助手历史", "运行日志"))
    conn.close()
    st_bytes = len(json.dumps(DATA["stats"], ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    db_bytes = os.path.getsize(os.path.join(HERE, "留言库40.db"))
    seg("体积账：响应 JSON 与数据库",
        ["/stats 紧凑 JSON = %d 字节（约 %.1f KB），是 40 条留言 + 24 条历史 + 服务计数的总和" % (st_bytes, st_bytes / 1024),
         "数据库 留言库40.db = %d 字节 = %d 页 × 4096 字节；5 张表合计 %d 行" % (db_bytes, db_bytes // 4096, rows),
         "平均每行 = %d ÷ %d = %.1f 字节/行" % (db_bytes, rows, db_bytes / rows)])

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"segments": segs}, f, ensure_ascii=False, indent=2)
    print("\n已写出：%s（共 %d 段）" % (os.path.basename(OUT), len(segs)))

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
========================================================================
第 40 课手算 10 段：字节 / 分页 / 占比 / 状态码 / 吞吐 / 体积
========================================================================

【1】UTF-8 字节账：中文 1 字 = 3 字节
  「番茄还有货吗？」7 个字符 × 3 字节 = 21 字节
  整个请求体（含 id）47 字节，其中中文占 21 字节，外壳占 26 字节
  所以 Content-Length 必须写「字节数」47，不能写「字数」33

【2】4096 字节上限 vs 200 字业务上限
  纯中文：4096 ÷ 3 = 1365 余 1 → 最多装 1365 个中文字（不带外壳）
  业务层上限 200 字 = 200 × 3 = 600 字节；201 字请求体 = 201 × 3 + 12 = 615 字节
  615 字节 < 4096 字节 → 201 字先被业务层拦成 413 TOO_LONG，不是 TOO_LARGE
  只有请求体 > 4096 字节（约 1365 个中文字）才会在 HTTP 层被拦成 413 TOO_LARGE

【3】URL 编码：1 个中文字节 → %XX 三个字符
  「退款」UTF-8 占 6 字节 → percent-encoded 变成 %E9%80%80%E6%AC%BE（18 个字符）
  膨胀倍数 = 18 ÷ 6 = 3.0 倍（每个字节变成 3 个 ASCII 字符）
  客户端必须先 quote() 再拼进 URL，否则 urllib 直接抛 UnicodeEncodeError

【4】分页账：total=24，limit=10
  第 1 页 offset=0  → 10 条
  第 2 页 offset=10 → 10 条
  第 3 页 offset=20 → 4 条（只剩 4 条）
  第 4 页 offset=30 → 0 条（越界返回空列表，不报错）
  总页数 = ceil(24 ÷ 10) = ceil(2.4) = 3 页

【5】路由占比：分母变了，占比要重算
  task     原来 8/19 = 42.1% → 加 5 条后 10/24 = 41.7%
  feedback 原来 8/19 = 42.1% → 加 5 条后 9/24 = 37.5%
  chat     原来 2/19 = 10.5% → 加 5 条后 3/24 = 12.5%
  clarify  原来 1/19 = 5.3% → 加 5 条后 2/24 = 8.3%

【6】状态码账：客户端一共发了 32 个请求
  2xx 成功 = 5 次 /ask + 9 次 /history + 1 次 /stats + 3 次幂等验证 = 18 个（56.2%）
  4xx 客户端错 = 400×8 + 405×2 + 404×1 + 413×2 + 411×1 = 14 个（43.8%）
  5xx 服务端错 = 0 个；合计 18 + 14 = 32 个

【7】幂等账：UPSERT 让「重发」不涨行数
  客户端：19（初始）+ 5（新消息）= 24 行；同 id T001 再发 1 次 → 仍 24 行
  并发实验（另起干净库）：19 + 40（串行）= 59；+ 40（并发）= 99；同 id 并发 10 次 → 99 → 100（只 +1）
  公式：历史行数 = 不同消息编号的个数，不是请求次数

【8】工具次数对账：19 条 → 24 条
  初始 19 条：8 + 4 + 5 + 2 = 19 次（= 第 39 课对账值）
  加 5 条后：9 + 6 + 6 + 2 = 23 次；增量：查价格 +1、查库存 +2、算运费 +1、查订单 +0 = +4
  T001 用 1 个工具（查库存）+ T002 用 3 个工具（查价格/查库存/算运费）= +4 次，对得上

【9】吞吐与并发：10 线程为什么没快 10 倍
  串行 40 条 378.2 毫秒 → 平均 9.46 毫秒/条 → 吞吐 40 ÷ 0.378 = 105.8 条/秒
  并发 10 线程 40 条 355.5 毫秒 → 吞吐 40 ÷ 0.355 = 112.5 条/秒
  并发吞吐 ÷ 串行吞吐 = 112.5 ÷ 105.8 = 1.06 倍（远不到 10 倍）
  若线性加速应为 105.8 × 10 = 1057.6 条/秒；实际只到 10.6% → 瓶颈是 GIL（纯 Python 的 handle 不让出锁）

【10】体积账：响应 JSON 与数据库
  /stats 紧凑 JSON = 929 字节（约 0.9 KB），是 40 条留言 + 24 条历史 + 服务计数的总和
  数据库 留言库40.db = 61440 字节 = 15 页 × 4096 字节；5 张表合计 78 行
  平均每行 = 61440 ÷ 78 = 787.7 字节/行

已写出：手算40.json（共 10 段）
```

### 逐段讲解（数学点 + 易错点）

#### 【1】UTF-8 字节账：中文 1 字 = 3 字节

```text
「番茄还有货吗？」7 个字符 × 3 字节 = 21 字节
整个请求体（含 id）47 字节，其中中文占 21 字节，外壳占 26 字节
所以 Content-Length 必须写「字节数」47，不能写「字数」33
```

- 手算：`番茄还有货吗？` 7 个字（番、茄、还、有、货、吗、？），每个 3 字节 → 21。
- 整个请求体 `{"text": "番茄还有货吗？", "id": "T001"}` 一共 33 个字符：7 个中文 + 26 个 ASCII（花括号、引号、冒号、逗号、空格、`text`、`id`、`T001`）。字节数 = 21 + 26 = 47。
- **易错点**：`Content-Length` 写成 33（字数）→ 服务端只读 33 字节，把最后的 `T001"}` 截掉 → `400 BAD_ENCODING`（坑 12）。

#### 【2】4096 字节上限 vs 200 字业务上限

```text
纯中文：4096 ÷ 3 = 1365 余 1 → 最多装 1365 个中文字（不带外壳）
业务层上限 200 字 = 200 × 3 = 600 字节；201 字请求体 = 201 × 3 + 12 = 615 字节
615 字节 < 4096 字节 → 201 字先被业务层拦成 413 TOO_LONG，不是 TOO_LARGE
只有请求体 > 4096 字节（约 1365 个中文字）才会在 HTTP 层被拦成 413 TOO_LARGE
```

- 除法带余数：`4096 = 3 × 1365 + 1`，所以能完整装 1365 个字，剩 1 字节不够装第 1366 个字。
- 外壳 `{"text": ""}` 是 12 字节：`{`1 + `"text"`6 + `:`1 + 空格1 + `""`2 + `}`1 = 12。201 个「番」= 603 字节，加外壳 = 615。
- **两个 413 的区别**：`TOO_LARGE` 在 HTTP 层（`n > 4096`），`TOO_LONG` 在业务层（`len(text) > 200`）。615 < 4096，所以 201 字走到业务层才被拦。

#### 【3】URL 编码：1 个中文字节 → `%XX` 三个字符

```text
「退款」UTF-8 占 6 字节 → percent-encoded 变成 %E9%80%80%E6%AC%BE（18 个字符）
膨胀倍数 = 18 ÷ 6 = 3.0 倍（每个字节变成 3 个 ASCII 字符）
客户端必须先 quote() 再拼进 URL，否则 urllib 直接抛 UnicodeEncodeError
```

- 「退」的 UTF-8 是 `E9 80 80`（3 字节），「款」是 `E6 AC BE`（3 字节），合起来 6 字节。URL 里不能直接放非 ASCII 字节，每个字节写成 `%` + 两位十六进制 = 3 个 ASCII 字符，所以 6 × 3 = 18 个字符。
- 这就是为什么你在浏览器地址栏复制中文搜索链接，会看到一长串 `%E9%80%80...`。
- **易错点**：直接把 `"退款"` 拼进 URL → `UnicodeEncodeError: 'ascii' codec can't encode characters...`（坑 15）。正确做法：`urllib.parse.quote("退款")`。

#### 【4】分页账：total=24，limit=10

```text
第 1 页 offset=0  → 10 条
第 2 页 offset=10 → 10 条
第 3 页 offset=20 → 4 条（只剩 4 条）
第 4 页 offset=30 → 0 条（越界返回空列表，不报错）
总页数 = ceil(24 ÷ 10) = ceil(2.4) = 3 页
```

- `offset` 是「跳过多少条」，不是「第几页」。第 p 页（从 1 开始）的 `offset = (p − 1) × limit`。
- 最后一页条数 = `total − offset`（当 `offset < total`）：24 − 20 = 4。
- `ceil` 是「向上取整」：2.4 向上取整 = 3，意思是 2 页装不满，还要第 3 页装剩下的 4 条。`ceil(24/10)` 也可以写成 `(24 + 10 − 1) // 10 = 33 // 10 = 3`。
- **易错点**：把 `offset` 当页码传成 `offset=3`，拿到的是「跳过 3 条」而不是「第 3 页」。

#### 【5】路由占比：分母变了，占比要重算

```text
task     原来 8/19 = 42.1% → 加 5 条后 10/24 = 41.7%
feedback 原来 8/19 = 42.1% → 加 5 条后 9/24 = 37.5%
chat     原来 2/19 = 10.5% → 加 5 条后 3/24 = 12.5%
clarify  原来 1/19 = 5.3% → 加 5 条后 2/24 = 8.3%
```

- 手算：`8 ÷ 19 = 0.42105...` → 41.05%？等等，8/19 = 0.4210526，四舍五入到 1 位小数是 42.1%。`10 ÷ 24 = 0.41666...` → 41.7%。`9 ÷ 24 = 0.375` → 37.5%。`3 ÷ 24 = 0.125` → 12.5%。`2 ÷ 24 = 0.08333...` → 8.3%。
- 四项加起来：41.7 + 37.5 + 12.5 + 8.3 = 100.0%。**占比之和应该等于 100%（四舍五入误差 ±0.1 以内）**，这是检查占比算没算错的一个土办法。
- **易错点**：加了 5 条新消息后，分子分母都变了，不能拿旧的 42.1% 直接用。

#### 【6】状态码账：客户端一共发了 32 个请求

```text
2xx 成功 = 5 次 /ask + 9 次 /history + 1 次 /stats + 3 次幂等验证 = 18 个（56.2%）
4xx 客户端错 = 400×8 + 405×2 + 404×1 + 413×2 + 411×1 = 14 个（43.8%）
5xx 服务端错 = 0 个；合计 18 + 14 = 32 个
```

怎么数出来的：

- 第 1 组 `/ask`：5 次，全 200；
- 第 2 组 `/history`：`limit=3`、`route=task`、`q=退款`、`q=退款&route=feedback`、`limit=2&offset=2`、`limit=999`、`q=%`、`q=_`、`q=注入串` = 9 次，全 200；
- 第 3 组 `/stats`：1 次 200；
- 第 4 组错误矩阵：14 次（405×2、404×1、400×8、413×2、411×1）；
- 第 5 组幂等：`/history` 前、`/ask`、`/history` 后 = 3 次 200。
- 合计：5 + 9 + 1 + 14 + 3 = 32。成功 18，失败 14，成功率 18 ÷ 32 = 56.25% → 56.2%。

> 注意：这个 32 是「客户端发出去的请求数」，不是 `/stats` 里的 `service.requests`（那个只记 `/ask`，是 5）。**两个数口径不同，不能混着对账。**

#### 【7】幂等账：UPSERT 让「重发」不涨行数

```text
客户端：19（初始）+ 5（新消息）= 24 行；同 id T001 再发 1 次 → 仍 24 行
并发实验（另起干净库）：19 + 40（串行）= 59；+ 40（并发）= 99；同 id 并发 10 次 → 99 → 100（只 +1）
公式：历史行数 = 不同消息编号的个数，不是请求次数
```

- 如果按「请求次数」算：客户端 6 次 `/ask` 应该有 19 + 6 = 25 行；实际 24 行，因为 T001 发了 2 次只算 1 个不同编号。
- 并发实验：串行 40 个不同编号 + 并发 40 个不同编号 + 1 个 `SAME01` = 19 + 40 + 40 + 1 = 100 行。
- **易错点**：把 `history.total` 当成「接口被调了多少次」。要看调用次数得看 `service.requests`（只记 `/ask`）或访问日志的行数。

#### 【8】工具次数对账：19 条 → 24 条

```text
初始 19 条：8 + 4 + 5 + 2 = 19 次（= 第 39 课对账值）
加 5 条后：9 + 6 + 6 + 2 = 23 次；增量：查价格 +1、查库存 +2、算运费 +1、查订单 +0 = +4
T001 用 1 个工具（查库存）+ T002 用 3 个工具（查价格/查库存/算运费）= +4 次，对得上
```

- 初始 19 条里 `tools` 总调用 19 次（第 39 课 `day39_history.py` 对账值：查价格 8、查库存 4、算运费 5、查订单 2）。
- 新增 5 条里只有 T001、T002 走了办事专线：T001 用 1 个工具，T002 用 3 个工具，共 +4。
- 结果：查价格 8+1=9、查库存 4+2=6、算运费 5+1=6、查订单 2+0=2，合计 23 = 19 + 4。
- **对账思路**：接口统计的总数必须等于「逐条记录的 `tools` 长度之和」，差 1 都说明 `REPLACE` 计数公式或过滤条件有问题。

#### 【9】吞吐与并发：10 线程为什么没快 10 倍

```text
串行 40 条 378.2 毫秒 → 平均 9.46 毫秒/条 → 吞吐 40 ÷ 0.378 = 105.8 条/秒
并发 10 线程 40 条 355.5 毫秒 → 吞吐 40 ÷ 0.355 = 112.5 条/秒
并发吞吐 ÷ 串行吞吐 = 112.5 ÷ 105.8 = 1.06 倍（远不到 10 倍）
若线性加速应为 105.8 × 10 = 1057.6 条/秒；实际只到 10.6% → 瓶颈是 GIL（纯 Python 的 handle 不让出锁）
```

- 吞吐公式：`吞吐（条/秒） = 请求数 ÷ 总秒数`。378.2 毫秒 = 0.3782 秒，40 ÷ 0.3782 ≈ 105.8。
- 平均每条：`378.2 ÷ 40 = 9.455` 毫秒 → 9.46。
- 加速比：`并发吞吐 ÷ 串行吞吐 = 112.5 ÷ 105.8 ≈ 1.06`。如果线程真能并行，10 线程应该是 105.8 × 10 ≈ 1058 条/秒；实际只到 1058 的 10.6%。
- **为什么**：`handle()` 是纯 Python 计算，GIL 让同一时刻只有一个线程跑字节码；线程切换还要花时间，所以「10 线程 ≈ 1 线程」。这和第 37 课的结论完全一致：**等 I/O 用线程，算 CPU 用进程**。

#### 【10】体积账：响应 JSON 与数据库

```text
/stats 紧凑 JSON = 929 字节（约 0.9 KB），是 40 条留言 + 24 条历史 + 服务计数的总和
数据库 留言库40.db = 61440 字节 = 15 页 × 4096 字节；5 张表合计 78 行
平均每行 = 61440 ÷ 78 = 787.7 字节/行
```

- SQLite 数据库按「页」分配，默认每页 4096 字节；`61440 ÷ 4096 = 15` 页。
- 5 张表合计行数：留言 40 + 标签说明 2 + 回复 10 + 助手历史 24 + 运行日志 2 = 78 行。
- 平均每行 61440 ÷ 78 = 787.7 字节——比一行文字本身大很多，因为还有页头、索引、空闲空间。**小样本下 SQLite 文件比 JSON 大是正常的**（第 39 课也验证过），数据一多、查询一多，SQLite 的优势才拉开。
- `/stats` 紧凑 JSON 929 字节，大约 0.9 KB；带缩进会更大（`json.dumps(..., indent=2)` 会多出空格和换行），所以「响应大小」要看传输时用的格式。

### 小练习（2 分钟）

1. 手算：`total=24, limit=5`，一共几页？第 5 页（`offset=20`）返回几条？
2. 手算：一条 `/ask` 请求体 `{"text": "退款"}` 是多少字节？`Content-Length` 应该写几？

<details>
<summary>答案</summary>
1. `ceil(24 ÷ 5) = ceil(4.8) = 5` 页；第 5 页 `offset = (5−1)×5 = 20`，返回 `24 − 20 = 4` 条。
2. 外壳 `{"text": ""}` 12 字节 + 「退款」2 × 3 = 6 字节 = 18 字节；`Content-Length: 18`（字符数是 12，不能写 12）。
</details>

---

## 第 8 站：21 个坑 `day40_errors.py`——每个都现场复现真实报错（约 10 分钟）

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（5/6）](/images/lessons/py-tech-stack/40-http-api-05.webp)

### 这一步解决什么问题

接口的坑分两类：**一类会报错**（红字，好查）；**一类不报错但结果错**（最危险，报表看着正常，数字是歪的）。这一站把本课最容易踩的 21 个坑全部真实跑一遍，每个都打印「异常类型 + 原文 + 改法」。

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_errors.py —— 第 40 课·第 8 站：21 个坑（HTTP 状态码 / 客户端用法 / 多线程 SQLite / 静默错）

分三类：
    A 客户端与协议坑：服务没起、方法不对、路径不对、JSON 不合法、缺 Content-Length、中文没 quote、data 传 dict
    B 业务校验坑：text 类型 / 空 / 太长、请求体太大、查询参数不合法
    C 不报错但结果错 / 线程坑：Content-Length 写字数、ensure_ascii 膨胀、LIKE 不转义、共享连接跨线程、端口被占

运行：python day40_errors.py
"""
import json
import os
import socket
import sqlite3
import threading
import urllib.error
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))

def 请求(port, method, path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def 裸请求(port, head_text, body_bytes=b""):
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(head_text.encode("utf-8") + body_bytes)
        chunks = []
        while True:
            b = s.recv(4096)
            if not b:
                break
            chunks.append(b)
    finally:
        s.close()
    raw = b"".join(chunks).decode("utf-8", "replace")
    head, _, body = raw.partition("\r\n\r\n")
    return int(head.split("\r\n")[0].split()[1]), json.loads(body)

def main():
    db = day40_build.准备库(os.path.join(HERE, "报错40.db"))
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc, access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    n = 0

    def show(label, result):
        nonlocal n
        n += 1
        print("坑 %02d %s" % (n, label))
        print("     → %s" % result)

    try:
        print("=" * 72)
        print("第 40 课：21 个坑（真实复现，不是背概念）")
        print("=" * 72)

        # 01 服务没启动
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        dead_port = s.getsockname()[1]
        s.close()
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/stats" % dead_port, timeout=2)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:70])
        show("服务没启动就发请求（端口 %d）" % dead_port, msg)

        # 02 GET /ask
        st, b = 请求(port, "GET", "/ask")
        show("GET /ask（方法不对）", "%d %s %s" % (st, b["code"], b["error"]))

        # 03 POST /stats
        st, b = 请求(port, "POST", "/stats", {})
        show("POST /stats（方法不对）", "%d %s %s" % (st, b["code"], b["error"]))

        # 04 路径不存在 + 多写斜杠
        st1, b1 = 请求(port, "GET", "/nope")
        st2, b2 = 请求(port, "POST", "/ask/", {"text": "你好"})
        show("路径不存在 / 多写结尾斜杠", "/nope → %d %s；/ask/ → %d %s" % (
            st1, b1["code"], st2, b2["code"]))

        # 05 非法 JSON
        st, b = 请求(port, "POST", "/ask", raw=b"{bad")
        show("POST /ask 请求体不是合法 JSON", "%d %s %s" % (st, b["code"], b["error"]))

        # 06 缺 text
        st, b = 请求(port, "POST", "/ask", {"txt": "x"})
        show("POST /ask 缺 text 键", "%d %s %s" % (st, b["code"], b["error"]))

        # 07 text=null
        st, b = 请求(port, "POST", "/ask", {"text": None})
        show("POST /ask text 是 null（JSON 里不是字符串）", "%d %s %s" % (st, b["code"], b["error"]))

        # 08 空串
        st, b = 请求(port, "POST", "/ask", {"text": "   "})
        show("POST /ask 全是空格", "%d %s %s" % (st, b["code"], b["error"]))

        # 09 201 字
        st, b = 请求(port, "POST", "/ask", {"text": "番" * 201})
        show("POST /ask 201 字（超业务上限 200）", "%d %s %s" % (st, b["code"], b["error"]))

        # 10 超大请求体
        st, b = 请求(port, "POST", "/ask", raw=b'{"text":"' + b"a" * 5000 + b'"}')
        show("POST /ask 请求体 5011 字节（超 HTTP 上限 4096）", "%d %s %s" % (st, b["code"], b["error"]))

        # 11 缺 Content-Length
        st, b = 裸请求(port, "POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        show("POST /ask 没带 Content-Length", "%d %s %s" % (st, b["code"], b["error"]))

        # 12 Content-Length 写成了字数（中文按字算而不是字节）
        body = '{"text":"番茄"}'.encode("utf-8")
        head = "POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len('{"text":"番茄"}')
        st, b = 裸请求(port, head, body)
        show("Content-Length 写成字数 %d（实际 %d 字节，请求被截断）" % (len('{"text":"番茄"}'), len(body)),
             "%d %s %s" % (st, b["code"], b["error"][:60]))

        # 13 limit=abc
        st, b = 请求(port, "GET", "/history?limit=abc")
        show("GET /history?limit=abc", "%d %s %s" % (st, b["code"], b["error"]))

        # 14 route=nope
        st, b = 请求(port, "GET", "/history?route=nope")
        show("GET /history?route=nope", "%d %s %s" % (st, b["code"], b["error"]))

        # 15 URL 里直接写中文不 quote
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/history?q=退款" % port, timeout=5)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:70])
        show("urllib 直接把中文拼进 URL（没 quote）", msg)

        # 16 共享一条 sqlite 连接跨线程
        conn = sqlite3.connect(db)
        box = {}

        def worker():
            try:
                conn.execute("SELECT COUNT(*) FROM 留言").fetchone()
                box["r"] = "没报错？"
            except Exception as e:
                box["r"] = "%s: %s" % (type(e).__name__, str(e)[:80])
        t = threading.Thread(target=worker)
        t.start(); t.join(); conn.close()
        show("主线程创建的 sqlite 连接拿去子线程用", box["r"])

        # 17 端口被占用
        try:
            API.make_server("127.0.0.1", port, service=助手服务(db),
                            access_log=os.path.join(HERE, "服务访问40.log"))
            msg = "没报错？"
        except OSError as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:80])
        show("同一个端口再起一个服务", msg)

        # 18 urllib data 直接传 dict
        try:
            urllib.request.urlopen(urllib.request.Request(
                "http://127.0.0.1:%d/ask" % port, data={"text": "番茄"}), timeout=5)
            msg = "没报错？"
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, str(e)[:90])
        show("urllib data 传 dict（没先 encode 成 bytes）", msg)

        # 19 json.dumps 默认 ensure_ascii=True
        a = json.dumps({"text": "番茄还有货吗？"})
        b = json.dumps({"text": "番茄还有货吗？"}, ensure_ascii=False)
        show("json.dumps 默认 ensure_ascii=True（不报错，但体积膨胀）",
             "默认 %d 字符 / %d 字节；ensure_ascii=False %d 字符 / %d 字节" % (
                 len(a), len(a.encode("utf-8")), len(b), len(b.encode("utf-8"))))

        # 20 LIKE 不转义搜 %
        conn = sqlite3.connect(db)
        raw_like = conn.execute(
            "SELECT COUNT(*) FROM 助手历史 WHERE 输入 LIKE '%' || ? || '%'", ("%",)).fetchone()[0]
        conn.close()
        st, b = 请求(port, "GET", "/history?q=%25")
        show("LIKE 不转义就搜 %（不报错但结果错）",
             "直接拼 LIKE 返回 %d 条（全部）；接口先转义再 ESCAPE 返回 %d 条" % (raw_like, b["total"]))

        # 21 PUT /ask
        st, b = 请求(port, "PUT", "/ask", {"text": "你好"})
        show("PUT /ask（不支持的方法）", "%d %s %s" % (st, b["code"], b["error"]))

    finally:
        httpd.shutdown()
        httpd.server_close()

    print("\n共复现 %d 个坑。" % n)

if __name__ == "__main__":
    main()
```

### 真实运行输出

```text
========================================================================
第 40 课：21 个坑（真实复现，不是背概念）
========================================================================
坑 01 服务没启动就发请求（端口 2144）
     → URLError: <urlopen error timed out>
坑 02 GET /ask（方法不对）
     → 405 METHOD_NOT_ALLOWED /ask 请用 POST，不要用 GET
坑 03 POST /stats（方法不对）
     → 405 METHOD_NOT_ALLOWED /stats 只支持 GET
坑 04 路径不存在 / 多写结尾斜杠
     → /nope → 404 NOT_FOUND；/ask/ → 404 NOT_FOUND
坑 05 POST /ask 请求体不是合法 JSON
     → 400 BAD_JSON 请求体不是合法 JSON：Expecting property name enclosed in double quotes
坑 06 POST /ask 缺 text 键
     → 400 BAD_REQUEST 请求体必须是 {"text": "你要说的话"}
坑 07 POST /ask text 是 null（JSON 里不是字符串）
     → 400 BAD_TYPE text 必须是字符串，收到的是 NoneType
坑 08 POST /ask 全是空格
     → 400 EMPTY_TEXT 消息不能为空
坑 09 POST /ask 201 字（超业务上限 200）
     → 413 TOO_LONG 消息太长（201 字），上限 200 字
坑 10 POST /ask 请求体 5011 字节（超 HTTP 上限 4096）
     → 413 TOO_LARGE 请求体 5011 字节，上限 4096 字节
坑 11 POST /ask 没带 Content-Length
     → 411 LENGTH_REQUIRED 请求头缺少 Content-Length
坑 12 Content-Length 写成字数 13（实际 17 字节，请求被截断）
     → 400 BAD_ENCODING 请求体不是 UTF-8：unexpected end of data
坑 13 GET /history?limit=abc
     → 400 BAD_QUERY limit 必须是整数，收到 'abc'
坑 14 GET /history?route=nope
     → 400 BAD_QUERY route 只能是 task / feedback / clarify / chat 之一
坑 15 urllib 直接把中文拼进 URL（没 quote）
     → UnicodeEncodeError: 'ascii' codec can't encode characters in position 15-16: ordinal not i
坑 16 主线程创建的 sqlite 连接拿去子线程用
     → ProgrammingError: SQLite objects created in a thread can only be used in that same thread. The obj
坑 17 同一个端口再起一个服务
     → OSError: [WinError 10048] 通常每个套接字地址(协议/网络地址/端口)只允许使用一次。
坑 18 urllib data 传 dict（没先 encode 成 bytes）
     → TypeError: can't concat str to bytes
坑 19 json.dumps 默认 ensure_ascii=True（不报错，但体积膨胀）
     → 默认 54 字符 / 54 字节；ensure_ascii=False 19 字符 / 33 字节
坑 20 LIKE 不转义就搜 %（不报错但结果错）
     → 直接拼 LIKE 返回 19 条（全部）；接口先转义再 ESCAPE 返回 0 条
坑 21 PUT /ask（不支持的方法）
     → 405 METHOD_NOT_ALLOWED 只支持 GET 和 POST

共复现 21 个坑。
```

### 21 个坑速查表（现象 / 原因 / 改法）

| # | 坑 | 现象（真实输出） | 原因 | 改法 |
|---|---|---|---|---|
| 01 | 服务没启动就发请求 | `URLError: <urlopen error timed out>`（有的机器是 `WinError 10061 积极拒绝`） | 端口没人监听，连接失败 | 先起 `day40_api.py`，或客户端里用 `make_server(port=0)` 自己起 |
| 02 | `GET /ask` | `405 METHOD_NOT_ALLOWED` | `/ask` 只收 POST | 改 POST，看响应头 `Allow` |
| 03 | `POST /stats` | `405 METHOD_NOT_ALLOWED` | `/stats` 只收 GET | 改 GET |
| 04 | 路径不存在 / 多写 `/` | `404 NOT_FOUND`（`/nope`、`/ask/` 都是） | 路由精确匹配 | 对照三个地址，别多写结尾斜杠 |
| 05 | 请求体不是合法 JSON | `400 BAD_JSON` | `{bad` 少了引号/值 | 用 `json.dumps` 生成，别手拼 |
| 06 | 缺 `text` 键 | `400 BAD_REQUEST` | 传了 `{"txt": "x"}` | 键名必须是 `text` |
| 07 | `text` 是 `null` | `400 BAD_TYPE`（`NoneType`） | JSON 的 `null` 到 Python 是 `None` | 传字符串 |
| 08 | 全是空格 | `400 EMPTY_TEXT` | `strip()` 后为空 | 至少说一个字 |
| 09 | 201 字 | `413 TOO_LONG`（上限 200 字） | 业务层长度校验 | 截断或分两条 |
| 10 | 请求体 5011 字节 | `413 TOO_LARGE`（上限 4096 字节） | HTTP 层先拦 | 缩短请求体；别把大文件塞 JSON |
| 11 | 没带 `Content-Length` | `411 LENGTH_REQUIRED` | 裸 socket 没写长度头 | 用 `urllib`/`requests` 自动算，或手写 `len(bytes)` |
| 12 | `Content-Length` 写成字数 13（实际 17 字节） | `400 BAD_ENCODING`（`unexpected end of data`） | 服务端只读 13 字节，把中文截断 | 永远写字节数 `len(body.encode("utf-8"))` |
| 13 | `?limit=abc` | `400 BAD_QUERY` | 不是整数 | 传数字；客户端先校验 |
| 14 | `?route=nope` | `400 BAD_QUERY` | 路由只能是四个值之一 | 用 `task/feedback/clarify/chat` |
| 15 | URL 直接拼中文 | `UnicodeEncodeError: 'ascii' codec...` | URL 只能放 ASCII | 先 `urllib.parse.quote("退款")` |
| 16 | 主线程的 sqlite 连接给子线程用 | `ProgrammingError: SQLite objects created in a thread can only be used in that same thread` | 连接默认 `check_same_thread=True` | 每请求新建连接，或 `check_same_thread=False` + 加锁 |
| 17 | 同端口再起一个服务 | `OSError: [WinError 10048] 通常每个套接字地址只允许使用一次` | 端口已被占用 | 换端口或 `--port 0`；先关旧服务 |
| 18 | `urllib` 的 `data` 传 `dict` | `TypeError: can't concat str to bytes` | `data` 必须是 bytes | 先 `json.dumps(...).encode("utf-8")` |
| 19 | `json.dumps` 默认 `ensure_ascii=True` | 不报错：54 字符 / 54 字节 vs 19 字符 / 33 字节 | 中文被转成 `\u756a\u8304` | `ensure_ascii=False`，体积小、日志好读 |
| 20 | LIKE 不转义搜 `%` | 不报错但结果错：直接拼 LIKE 返回 19 条（全部），接口转义后返回 0 条 | `%` 是 LIKE 通配符 | 先转义 `\` `%` `_`，再 `LIKE ? ESCAPE '\'` |
| 21 | `PUT /ask` | `405 METHOD_NOT_ALLOWED`（只支持 GET 和 POST） | 没实现 PUT | 用 GET/POST |

### 按「会不会报错」分成两堆看

**会报错的（19 个）**：01、02、03、04、05、06、07、08、09、10、11、12、13、14、15、16、17、18、21。这些有红字/状态码，按「异常类型 → 原文 → 定位」三步查。

**不报错但结果错 / 要留意的（2 个）**：19（体积膨胀、日志里中文变 `\uXXXX`）、20（LIKE 通配符不转义，搜 `%` 返回全部）。再加上第 5 站的「并发写库不报错但可能少行/多行」、第 6 站的「`/stats` 数字和库里不一致」——**静默错只能靠对账、手算、总数校验三把尺子抓**。

### 报错排查三步法（遇到红字先做这三步）

1. **看状态码定层**：4xx 是客户端材料问题（路径/方法/JSON/参数），5xx 是服务端代码崩了（看日志里的 `rid`）；如果连响应都没有（`URLError`），先看服务起没起、端口对不对。
2. **读 `code` 和 `error` 原文**：本课每个错误都有唯一 `code`（`BAD_JSON` / `BAD_TYPE` / `TOO_LARGE`…），直接搜代码里的 `code` 就能定位到抛出位置。
3. **查「不报错但结果不对」**：数字类问题先跑 `day40_verify.py` 对账；列表类问题先看 `total` 与 `len(items)`、`COUNT(*)` 是否一致；搜索类问题先拿 `%` `_` 和注入串试一下。

### 英语术语总表（本课全部）

| 英文 | 大白话 | 一句话 |
|---|---|---|
| API | 程序之间的约定 | 三个窗口的地址、参数、返回 |
| endpoint | 端点（窗口地址） | `/ask`、`/history`、`/stats` |
| request / response | 请求 / 响应 | 递进去 / 递出来 |
| method | 方法 | GET（查）/ POST（交） |
| header / body | 头 / 体 | `Content-Length` 在头，JSON 在体 |
| status code | 状态码 | 200 / 400 / 404 / 405 / 411 / 413 / 500 |
| query string | 查询串 | `?limit=3&route=task` |
| JSON | 键值文字格式 | `{"text": "..."}` |
| serialize / deserialize | 序列化 / 反序列化 | `dumps` / `loads` |
| idempotent | 幂等 | 同 id 重发不涨行 |
| UPSERT | 有则更新、无则插入 | `ON CONFLICT ... DO UPDATE` |
| concurrency / thread | 并发 / 线程 | 10 线程同时 `/ask` |
| GIL | 全局解释器锁 | 纯 Python 计算难靠线程加速 |
| WAL | 预写日志 | 读写不互挡，写者排队 |
| busy_timeout | 等锁超时 | 最多等 5000 毫秒 |
| clamp | 封顶 | `limit=999` → 50 |
| escape | 转义 | `%` → `\%` |
| reconciliation | 对账 | HTTP 数字 == 库里数字 |
| traceback | 堆栈 | 出错时的一串调用路径 |
| daemon thread | 守护线程 | 主线程退出时跟着退 |

---

## 第 9 站：全课自检 `day40_check.py`——70 条断言把结论钉死（约 4 分钟）

### 这一步解决什么问题

前面每一站都各自验证了一小块，但「我改了一行代码，会不会把别的站弄坏？」——靠眼睛看输出容易漏。这一站把整课的关键结论写成 70 条 `check(条件, 说明)`，任何一条不成立就打印 `[FAIL]`，最后给出 `自检结果：N / N 项通过`。**它不是给你看的表演，是回归测试：以后改代码，先跑它。**

### 完整可运行代码（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""
day40_check.py —— 第 40 课·第 9 站：自检（把本课所有结论变成一条条断言）

分组：
    A 库准备（6）
    B 业务层（12）
    C HTTP 层（20）
    D 统计与对账（8）
    E 并发（5）
    F 持久化（3）
    G 产物（6）
运行：python day40_check.py  →  看到「自检结果：N / N 项通过」
"""
import json
import os
import socket
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "自检40.db")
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

def 请求(port, method, path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def 裸缺长度(port):
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(b"POST /ask HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        chunks = []
        while True:
            b = s.recv(4096)
            if not b:
                break
            chunks.append(b)
    finally:
        s.close()
    raw = b"".join(chunks).decode("utf-8", "replace")
    head, _, body = raw.partition("\r\n\r\n")
    return int(head.split("\r\n")[0].split()[1]), json.loads(body)

def main():
    print("=" * 74)
    print("第 40 课自检：给留言小助手接上 HTTP API")
    print("=" * 74)

    # ---------- A 库准备 ----------
    print("\nA. 库准备")
    db = day40_build.准备库(DB)
    check(os.path.isfile(db), "留言库40.db 副本已生成")
    conn = sqlite3.connect(db)
    tables = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))
    check(tables == ["助手历史", "回复", "标签说明", "留言", "运行日志"], "5 张表齐全")
    check(conn.execute("SELECT COUNT(*) FROM 助手历史").fetchone()[0] == 19, "助手历史初始 19 行")
    check(conn.execute("SELECT COUNT(*) FROM 运行日志").fetchone()[0] == 2, "运行日志 2 行")
    check(conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal", "journal_mode = wal")
    check(conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "integrity_check = ok")
    views = sorted(r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='view'"))
    check(views == ["v_标签统计", "v_留言概览"], "2 个视图齐全")
    idx = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"))
    check(idx == ["idx_历史_路由", "idx_回复_留言编号", "idx_留言_标签"], "3 个索引齐全")
    conn.close()

    # ---------- B 业务层 ----------
    print("\nB. 业务层（不走 HTTP，直接调 助手服务）")
    svc = 助手服务(db)
    st, b = svc.ask("番茄还有货吗？", "B001")
    check(st == 200 and b["route"] == "task" and b["intent"] == "stock_check", "ask 办事 1 步：task / stock_check")
    check(b["tools"] == ["查库存"] and b["steps"] == 1, "ask 办事 1 步：工具 查库存，步骤 1")
    st, b = svc.ask("退款到账了吗？昨天申请的退款到现在没动静。", "B002")
    check(st == 200 and b["route"] == "feedback" and b["sentiment"] == "差评", "ask 反馈：feedback / 差评")
    st, b = svc.ask("送到小区要运费吗？", "B003")
    check(st == 200 and b["route"] == "clarify", "ask 反问：clarify")
    st, b = svc.ask("你好，在吗？", "B004")
    check(st == 200 and b["route"] == "chat", "ask 闲聊：chat")
    st, b = svc.ask("   ", "B005")
    check(st == 400 and b["code"] == "EMPTY_TEXT", "空串 → 400 EMPTY_TEXT")
    st, b = svc.ask("番" * 201, "B006")
    check(st == 413 and b["code"] == "TOO_LONG", "201 字 → 413 TOO_LONG")
    st, b = svc.ask(123, "B007")
    check(st == 400 and b["code"] == "BAD_TYPE", "text=123 → 400 BAD_TYPE")
    st, b = svc.ask("番茄还有货吗？", "B001")
    check(st == 200 and b["saved"] is True, "同 id 重发 → 200 saved=True")
    st, h = svc.history(limit=50)
    check(h["total"] == 23, "业务层历史总数 = 19 + 4 = 23（重发不涨）")
    st, h = svc.history(limit=50, route="task")
    check(h["total"] == 9, "history route=task → 9 条")
    st, h = svc.history(limit=50, q="退款")
    check(h["total"] == 2 and [x["id"] for x in h["items"]] == ["B002", "M11"], "history q=退款 → B002、M11")
    st, h = svc.history(limit=2, offset=2)
    check(h["count"] == 2 and [x["id"] for x in h["items"]] == ["B002", "B001"], "history 分页 offset=2 limit=2 → B002、B001")
    st, h = svc.history(limit=999)
    check(h["limit"] == 50, "history limit=999 封顶到 50")

    # ---------- C HTTP 层 ----------
    print("\nC. HTTP 层（真起服务，真发请求）")
    httpd = API.make_server("127.0.0.1", 0, service=svc,
                            access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        st, b = 请求(port, "POST", "/ask", {"text": "苹果和鸡蛋哪个便宜？", "id": "C001"})
        check(st == 200 and b["ok"] and b["id"] == "C001", "POST /ask → 200")
        check(b["route"] == "task" and b["intent"] == "cheapest" and b["steps"] == 2, "POST /ask 路由 task / cheapest / 2 步")
        st, h = 请求(port, "GET", "/history?limit=2")
        check(st == 200 and h["count"] == 2 and h["limit"] == 2, "GET /history?limit=2 → 200，2 条")
        check(h["total"] == 24 and h["items"][0]["id"] == "C001", "历史总数 24，最新 C001")
        st, s = 请求(port, "GET", "/stats")
        check(st == 200 and s["messages"]["total"] == 40, "GET /stats → 200，留言 40")
        st, b = 请求(port, "GET", "/ask")
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "GET /ask → 405")
        st, b = 请求(port, "POST", "/stats", {})
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "POST /stats → 405")
        st, b = 请求(port, "PUT", "/ask", {"text": "你好"})
        check(st == 405 and b["code"] == "METHOD_NOT_ALLOWED", "PUT /ask → 405")
        st, b = 请求(port, "GET", "/nope")
        check(st == 404 and b["code"] == "NOT_FOUND", "GET /nope → 404")
        st, b = 请求(port, "POST", "/ask/", {"text": "你好"})
        check(st == 404 and b["code"] == "NOT_FOUND", "POST /ask/ 多斜杠 → 404")
        st, b = 请求(port, "POST", "/ask", raw=b"{bad")
        check(st == 400 and b["code"] == "BAD_JSON", "非法 JSON → 400 BAD_JSON")
        st, b = 请求(port, "POST", "/ask", {"txt": "x"})
        check(st == 400 and b["code"] == "BAD_REQUEST", "缺 text → 400 BAD_REQUEST")
        st, b = 请求(port, "POST", "/ask", {"text": "你好", "id": 123})
        check(st == 400 and b["code"] == "BAD_REQUEST", "id=123 → 400 BAD_REQUEST")
        st, b = 请求(port, "POST", "/ask", {"text": 123})
        check(st == 400 and b["code"] == "BAD_TYPE", "text=123 → 400 BAD_TYPE")
        st, b = 请求(port, "POST", "/ask", {"text": "   "})
        check(st == 400 and b["code"] == "EMPTY_TEXT", "空串 → 400 EMPTY_TEXT")
        st, b = 请求(port, "POST", "/ask", {"text": "番" * 201})
        check(st == 413 and b["code"] == "TOO_LONG", "201 字 → 413 TOO_LONG")
        st, b = 请求(port, "POST", "/ask", raw=b'{"text":"' + b"a" * 5000 + b'"}')
        check(st == 413 and b["code"] == "TOO_LARGE", "5011 字节 → 413 TOO_LARGE")
        st, b = 裸缺长度(port)
        check(st == 411 and b["code"] == "LENGTH_REQUIRED", "缺 Content-Length → 411")
        st, b = 请求(port, "GET", "/history?limit=abc")
        check(st == 400 and b["code"] == "BAD_QUERY", "limit=abc → 400 BAD_QUERY")
        st, b = 请求(port, "GET", "/history?route=nope")
        check(st == 400 and b["code"] == "BAD_QUERY", "route=nope → 400 BAD_QUERY")
        st, h = 请求(port, "GET", "/history?limit=999")
        check(st == 200 and h["limit"] == 50, "limit=999 封顶到 50")
        st, h = 请求(port, "GET", "/history?q=%25")
        check(st == 200 and h["total"] == 0, "q=% 被转义 → 0 条")
        st, h = 请求(port, "GET", "/history?q=" + urllib.parse.quote("' OR '1'='1"))
        check(st == 200 and h["total"] == 0, "注入串 → 0 条")

        # ---------- D 统计与对账 ----------
        print("\nD. 统计与对账")
        st, s = 请求(port, "GET", "/stats")
        m = s["messages"]
        check((m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]) ==
              (40, 10, 30, 8, 17.4), "messages = 40 / 10 / 30 / 8 / 17.4")
        lb = {x["标签"]: x for x in s["labels"]}
        check(lb["好评"]["条数"] == 20 and lb["好评"]["平均字数"] == 15.75 and lb["好评"]["退款条数"] == 0,
              "好评 20 / 15.75 / 退款 0")
        check(lb["差评"]["条数"] == 20 and lb["差评"]["平均字数"] == 19.05 and lb["差评"]["退款条数"] == 8,
              "差评 20 / 19.05 / 退款 8（40.0%）")
        check(s["history"]["total"] == 24, "stats 历史总数 24")
        check(s["history"]["log_rows"] == 2, "stats 运行日志 2")
        rt = {r["路由"]: r["条数"] for r in s["history"]["by_route"]}
        check(rt == {"task": 10, "feedback": 9, "clarify": 2, "chat": 3}, "路由分布 task10/feedback9/clarify2/chat3")
        check(s["history"]["tools"] == {"查价格": 10, "查库存": 5, "算运费": 5, "查订单": 2},
              "工具次数 10/5/5/2 = 22（C001 两次查价格）")
        sv = s["service"]
        check((sv["requests"], sv["ok"], sv["errors"]) == (12, 6, 6),
              "服务计数只记 /ask：requests 12 = ok 6 + errors 6")
        check(sv["by_status"] == {"200": 6, "400": 4, "413": 2},
              "服务状态码分布：200×6 / 400×4 / 413×2")

        # ---------- E 并发 ----------
        print("\nE. 并发")
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda i: 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "P%02d" % i}),
                             range(20)))
        check(all(st == 200 for st, _ in res), "8 线程 20 条全部 200")
        st, h = 请求(port, "GET", "/history?limit=1")
        check(h["total"] == 44, "并发 20 条后历史 24 + 20 = 44")
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda i: 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "SAME"}),
                             range(8)))
        check(all(st == 200 for st, _ in res), "8 线程同 id 全部 200")
        st, h = 请求(port, "GET", "/history?limit=1")
        check(h["total"] == 45, "同 id 并发 8 次只多 1 行（44 → 45）")
        check(all(body.get("code") != "INTERNAL" for _, body in res), "并发过程无 500 INTERNAL")
    finally:
        httpd.shutdown()
        httpd.server_close()

    # ---------- F 持久化 ----------
    print("\nF. 持久化")
    httpd2 = API.make_server("127.0.0.1", 0, service=助手服务(db),
                             access_log=os.path.join(HERE, "服务访问40.log"))
    port2 = httpd2.server_address[1]
    threading.Thread(target=httpd2.serve_forever, daemon=True).start()
    try:
        st, h = 请求(port2, "GET", "/history?limit=1")
        check(st == 200 and h["total"] == 45, "重启服务后历史仍 45 行")
        st, s2 = 请求(port2, "GET", "/stats")
        check(s2["service"]["requests"] == 0, "新服务 ask 计数从 0 重新开始（history/stats 不记账）")
        check(s2["history"]["total"] == 45, "库里数据不受服务重启影响")
    finally:
        httpd2.shutdown()
        httpd2.server_close()

    # ---------- G 产物 ----------
    print("\nG. 产物")
    for name in ("数据40.json", "并发数据40.json", "对账40.json", "手算40.json", "报告40.md"):
        check(os.path.isfile(os.path.join(HERE, name)), "产物存在：%s" % name)
    check(json.load(open(os.path.join(HERE, "对账40.json"), encoding="utf-8"))["all_same"] is True,
          "对账40.json：all_same = True")
    check(len(json.load(open(os.path.join(HERE, "手算40.json"), encoding="utf-8"))["segments"]) == 10,
          "手算40.json：10 段")
    d40 = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
    check(len(d40["errors"]) == 14 and d40["idempotent"]["before"] == d40["idempotent"]["after"] == 24,
          "数据40.json：14 条错误矩阵 + 幂等前后均 24")

    print("\n" + "=" * 74)
    print("自检结果：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
    if FAIL:
        print("未通过：", FAIL)
    print("=" * 74)

if __name__ == "__main__":
    main()
```

### 自检真实运行输出

```text
==========================================================================
第 40 课自检：给留言小助手接上 HTTP API
==========================================================================

A. 库准备
  [PASS] 留言库40.db 副本已生成
  [PASS] 5 张表齐全
  [PASS] 助手历史初始 19 行
  [PASS] 运行日志 2 行
  [PASS] journal_mode = wal
  [PASS] integrity_check = ok
  [PASS] 2 个视图齐全
  [PASS] 3 个索引齐全

B. 业务层（不走 HTTP，直接调 助手服务）
  [PASS] ask 办事 1 步：task / stock_check
  [PASS] ask 办事 1 步：工具 查库存，步骤 1
  [PASS] ask 反馈：feedback / 差评
  [PASS] ask 反问：clarify
  [PASS] ask 闲聊：chat
  [PASS] 空串 → 400 EMPTY_TEXT
  [PASS] 201 字 → 413 TOO_LONG
  [PASS] text=123 → 400 BAD_TYPE
  [PASS] 同 id 重发 → 200 saved=True
  [PASS] 业务层历史总数 = 19 + 4 = 23（重发不涨）
  [PASS] history route=task → 9 条
  [PASS] history q=退款 → B002、M11
  [PASS] history 分页 offset=2 limit=2 → B002、B001
  [PASS] history limit=999 封顶到 50

C. HTTP 层（真起服务，真发请求）
  [PASS] POST /ask → 200
  [PASS] POST /ask 路由 task / cheapest / 2 步
  [PASS] GET /history?limit=2 → 200，2 条
  [PASS] 历史总数 24，最新 C001
  [PASS] GET /stats → 200，留言 40
  [PASS] GET /ask → 405
  [PASS] POST /stats → 405
  [PASS] PUT /ask → 405
  [PASS] GET /nope → 404
  [PASS] POST /ask/ 多斜杠 → 404
  [PASS] 非法 JSON → 400 BAD_JSON
  [PASS] 缺 text → 400 BAD_REQUEST
  [PASS] id=123 → 400 BAD_REQUEST
  [PASS] text=123 → 400 BAD_TYPE
  [PASS] 空串 → 400 EMPTY_TEXT
  [PASS] 201 字 → 413 TOO_LONG
  [PASS] 5011 字节 → 413 TOO_LARGE
  [PASS] 缺 Content-Length → 411
  [PASS] limit=abc → 400 BAD_QUERY
  [PASS] route=nope → 400 BAD_QUERY
  [PASS] limit=999 封顶到 50
  [PASS] q=% 被转义 → 0 条
  [PASS] 注入串 → 0 条

D. 统计与对账
  [PASS] messages = 40 / 10 / 30 / 8 / 17.4
  [PASS] 好评 20 / 15.75 / 退款 0
  [PASS] 差评 20 / 19.05 / 退款 8（40.0%）
  [PASS] stats 历史总数 24
  [PASS] stats 运行日志 2
  [PASS] 路由分布 task10/feedback9/clarify2/chat3
  [PASS] 工具次数 10/5/5/2 = 22（C001 两次查价格）
  [PASS] 服务计数只记 /ask：requests 12 = ok 6 + errors 6
  [PASS] 服务状态码分布：200×6 / 400×4 / 413×2

E. 并发
  [PASS] 8 线程 20 条全部 200
  [PASS] 并发 20 条后历史 24 + 20 = 44
  [PASS] 8 线程同 id 全部 200
  [PASS] 同 id 并发 8 次只多 1 行（44 → 45）
  [PASS] 并发过程无 500 INTERNAL

F. 持久化
  [PASS] 重启服务后历史仍 45 行
  [PASS] 新服务 ask 计数从 0 重新开始（history/stats 不记账）
  [PASS] 库里数据不受服务重启影响

G. 产物
  [PASS] 产物存在：数据40.json
  [PASS] 产物存在：并发数据40.json
  [PASS] 产物存在：对账40.json
  [PASS] 产物存在：手算40.json
  [PASS] 产物存在：报告40.md
  [PASS] 对账40.json：all_same = True
  [PASS] 手算40.json：10 段
  [PASS] 数据40.json：14 条错误矩阵 + 幂等前后均 24

==========================================================================
自检结果：70 / 70 项通过
==========================================================================
```

### 代码拆解

- **七组断言**：A 库准备 8 条、B 业务层 14 条、C HTTP 层 23 条、D 统计与对账 9 条、E 并发 5 条、F 持久化 3 条、G 产物 8 条，共 70 条。
- **为什么自检用独立的 `自检40.db`**：自检会发很多请求、改数据；用独立副本，不会把主库 `留言库40.db`（第 4 站结束时的 24 行状态）弄脏。`day40_build.准备库(DB)` 每次从 `留言库39.db` 重新复制，跑多少次结果都一样。
- **`requests == ok + errors` 这条断言**：服务计数器的守恒式——每来一个 `/ask`，不是进 `ok` 就是进 `errors`，两者之和必须等于 `requests`。如果某条分支忘了 `_计数`，这里就会抓到。
- **`by_status == {"200": 6, "400": 4, "413": 2}`**：到 D 组 `/stats` 时，服务只记过 `/ask`：B 组 8 次（5 成功、3 失败）+ C 组 4 次（C001 成功、text=123/空串/201 字 三次失败）= 12 次，其中 200×6、400×4、413×2。
- **E 组并发**：8 线程 × 20 条全部 200，历史 24 → 44；再 8 线程同 id → 只多 1 行（44 → 45）；并断言没有 `INTERNAL`。
- **F 组持久化**：换新服务后历史仍 45 行，新服务 `requests=0`（`/history`、`/stats` 不记账），数据不受重启影响。
- **G 组产物**：`数据40.json`、`并发数据40.json`、`对账40.json`、`手算40.json`、`报告40.md` 五个文件都在，且对账 `all_same=True`、手算 10 段、错误矩阵 14 条、幂等前后 24。

### 验证点（30 秒）

跑 `python day40_check.py`，最后两行必须是：

```text
自检结果：70 / 70 项通过
```

---

## 第 10 站：报告与作业 `day40_report.py` / `day40_hw.py` / `_hw40_check.py`（约 15 分钟）

### 这一步解决什么问题

- `day40_report.py`：把五份 JSON（实测、并发、对账、手算、作业）汇总成一份人看的 `报告40.md`，方便交差/复盘。
- `day40_hw.py`：在独立副本 `作业40.db` 上做 6 道作业题，把答案写进 `作业结果40.json`。
- `_hw40_check.py`：逐项核对作业答案，打印 `作业复核：N / N 项通过`。

### 报告生成脚本

```python
# -*- coding: utf-8 -*-
"""day40_report.py —— 第 40 课·第 10 站：把实测数据汇总成一份可交差的 报告40.md"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "数据40.json"), encoding="utf-8"))
C = json.load(open(os.path.join(HERE, "并发数据40.json"), encoding="utf-8"))
V = json.load(open(os.path.join(HERE, "对账40.json"), encoding="utf-8"))
H = json.load(open(os.path.join(HERE, "手算40.json"), encoding="utf-8"))
W = json.load(open(os.path.join(HERE, "作业结果40.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "报告40.md")

L = []
L.append("# 第 40 课实测报告：给留言小助手接上 HTTP API\n")
L.append("- 数据库：`code/留言库40.db`（由 留言库39.db 复制，WAL 模式，初始 19 条助手历史）")
L.append("- 服务：`code/day40_api.py`（标准库 `ThreadingHTTPServer`）+ `code/day40_service.py`（业务层）")
L.append("- 小助手：`assistant34.handle()`（第 32 课 handle 的包化版 v2.2.0）")
L.append("- 仓库：第 39 课 `day39_store.留言仓库` 的 SQL 与 `助手历史` 表结构\n")

L.append("## 一、三个接口\n")
L.append("| 方法 | 路径 | 作用 | 成功 | 常见错误 |")
L.append("|---|---|---|---|---|")
L.append("| POST | `/ask` | 提问 + 落库 | 200 | 400 / 413 / 411 / 405 / 500 |")
L.append("| GET | `/history` | 查历史（过滤 / 搜索 / 分页） | 200 | 400 BAD_QUERY / 405 |")
L.append("| GET | `/stats` | 留言库 + 历史 + 服务体检 | 200 | 405 |")
L.append("")

L.append("## 二、POST /ask 五条实测\n")
L.append("| id | 输入 | 路由 | 意图/情感 | 步骤 | 工具 |")
L.append("|---|---|---|---|---|---|")
for a in D["asks"]:
    L.append("| %s | %s | %s | %s | %d | %s |" % (
        a["id"], a["text"], a["route"], a["intent"] or a["sentiment"] or "-",
        a["steps"], ",".join(a["tools"] or []) or "-"))
L.append("")

L.append("## 三、GET /stats 实测\n")
st = D["stats"]
m = st["messages"]
L.append("- 留言：总数 %d ｜ 回复 %d ｜ 未回复 %d ｜ 提及退款 %d ｜ 平均 %.2f 字" % (
    m["total"], m["replies"], m["unreplied"], m["refund_mentions"], m["avg_chars"]))
for lb in st["labels"]:
    L.append("- 标签 %s：%d 条 ｜ 平均 %.2f 字 ｜ 退款 %d 条 ｜ %.1f%%" % (
        lb["标签"], lb["条数"], lb["平均字数"], lb["退款条数"], lb["退款提及率"]))
h = st["history"]
L.append("- 历史：总 %d 行 ｜ 运行日志 %d 行" % (h["total"], h["log_rows"]))
L.append("- 路由：" + " ｜ ".join("%s %d" % (r["路由"], r["条数"]) for r in h["by_route"]))
L.append("- 情感：" + " ｜ ".join("%s %d" % (r["情感"], r["条数"]) for r in h["sentiment"]))
L.append("- 工具：" + " ｜ ".join("%s %d" % (k, v) for k, v in h["tools"].items()) + "（合计 %d）" % h["tools_total"])
sv = st["service"]
L.append("- 服务（只记 /ask）：requests=%d ｜ ok=%d ｜ errors=%d ｜ avg_ms=%.3f ｜ max_ms=%.3f" % (
    sv["requests"], sv["ok"], sv["errors"], sv["avg_ms"], sv["max_ms"]))
L.append("")

L.append("## 四、错误矩阵（14 条）\n")
L.append("| 场景 | 状态码 | code |")
L.append("|---|---|---|")
for e in D["errors"]:
    L.append("| %s | %d | %s |" % (e["case"], e["status"], e["code"]))
L.append("")

L.append("## 五、并发与持久化\n")
L.append("| 实验 | 请求数 | 状态码 | 总耗时(ms) | 吞吐(条/秒) | 历史行数 |")
L.append("|---|---|---|---|---|---|")
L.append("| 串行 | %d | 全 200 | %.1f | %.1f | %d |" % (
    C["serial"]["n"], C["serial"]["ms"], C["serial"]["qps"], C["serial"]["rows"]))
L.append("| 并发 10 线程 | %d | %s | %.1f | %.1f | %d |" % (
    C["concurrent"]["n"], C["concurrent"]["statuses"], C["concurrent"]["ms"],
    C["concurrent"]["qps"], C["concurrent"]["rows"]))
L.append("")
L.append("- 并发/串行吞吐比：%.2f 倍（纯 Python 的 handle 受 GIL 限制，线程数不是加速比）" % C["concurrent"]["qps_ratio"])
L.append("- 同 id 并发 10 次：历史 %d → %d 行（UPSERT 幂等，只多 1 行）" % (
    C["same_id"]["before"], C["same_id"]["after"]))
L.append("- 重启持久化：新服务最新 id=%s ｜ 历史仍 %d 行 ｜ 新服务 ask 计数=%d" % (
    D["persist"]["latest_id"], D["persist"]["history_total"], D["persist"]["fresh_service_requests"]))
L.append("")

L.append("## 六、口径对账（HTTP vs 直接查库）\n")
L.append("- 17 项全部一致：%s" % V["all_same"])
L.append("")

L.append("## 七、手算 10 段\n")
for i, s in enumerate(H["segments"], 1):
    L.append("### %d. %s" % (i, s["title"]))
    for ln in s["lines"]:
        L.append("- %s" % ln)
L.append("")

L.append("## 八、作业结果（节选）\n")
L.append("- 作业 1 历史总数：%d" % W["q1_history_total"])
L.append("- 作业 2 退款 ids：%s；%% 总数：%d；封顶：%s" % (
    W["q2_refund_ids"], W["q2_percent_total"], W["q2_limit_cap"]))
L.append("- 作业 3 路由：%s；工具：%s（合计 %d）" % (
    W["q3_by_route"], W["q3_tools"], W["q3_tools_total"]))
L.append("- 作业 5 幂等：%s" % W["q5_idempotent"])
L.append("- 作业 6 手算：%s" % W["q6_handcalc"])
L.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("已写出：%s（%d 行）" % (os.path.basename(OUT), len(L)))
```

运行：

```text
python day40_report.py
```

```text
已写出：报告40.md（116 行）
```

`报告40.md` 里有：接口一览、5 条 `/ask` 实测表、`/stats` 实测、14 条错误矩阵、并发与持久化表、17 项对账结论、手算 10 段、作业节选。**它是本课脚本生成的本地产物，正文已给出对应实测与对账内容。**

### 今日作业脚本（6 题）

```python
# -*- coding: utf-8 -*-
"""
day40_hw.py —— 第 40 课今日作业（在副本 作业40.db 上做，不动主库）

6 道题：
    1. POST /ask 三条：办事 / 反馈 / 反问 各一条，看路由与落库
    2. GET /history：默认 10 条、route=feedback、q=退款、q=%、limit=999 封顶
    3. GET /stats：留言 / 标签 / 历史 / 情感 / 工具 / 服务计数
    4. 错误矩阵 8 条：405 / 404 / 400 / 413 / 400 BAD_QUERY
    5. 幂等：同 id 再发一次，历史行数不变
    6. 手算 6 个数字

运行：python day40_hw.py  →  写出 作业结果40.json
"""
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "作业40.db")
OUT = os.path.join(HERE, "作业结果40.json")

def 请求(port, method, path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None)
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def main():
    db = day40_build.准备库(DB)
    svc = 助手服务(db)
    httpd = API.make_server("127.0.0.1", 0, service=svc,
                            access_log=os.path.join(HERE, "服务访问40.log"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    R = {}
    try:
        # ---- 题 1 ----
        asks = [
            ("HW01", "番茄还有货吗？"),
            ("HW02", "退款到账了吗？昨天申请的退款到现在没动静。"),
            ("HW03", "送到小区要运费吗？"),
        ]
        q1 = []
        for mid, text in asks:
            st, b = 请求(port, "POST", "/ask", {"text": text, "id": mid})
            q1.append({"id": mid, "status": st, "route": b.get("route"),
                       "intent": b.get("intent"), "sentiment": b.get("sentiment"),
                       "steps": b.get("steps"), "tools": b.get("tools")})
        st, h = 请求(port, "GET", "/history?limit=1")
        R["q1_asks"] = q1
        R["q1_history_total"] = h["total"]

        # ---- 题 2 ----
        st, h = 请求(port, "GET", "/history")
        R["q2_default"] = {"status": st, "count": h["count"], "total": h["total"],
                           "limit": h["limit"], "first3": [x["id"] for x in h["items"][:3]]}
        st, h = 请求(port, "GET", "/history?route=feedback&limit=50")
        R["q2_feedback_total"] = h["total"]
        st, h = 请求(port, "GET", "/history?q=" + urllib.parse.quote("退款"))
        R["q2_refund_ids"] = [x["id"] for x in h["items"]]
        st, h = 请求(port, "GET", "/history?q=%25")
        R["q2_percent_total"] = h["total"]
        st, h = 请求(port, "GET", "/history?limit=999")
        R["q2_limit_cap"] = {"limit": h["limit"], "count": h["count"]}

        # ---- 题 3 ----
        st, s = 请求(port, "GET", "/stats")
        R["q3_messages"] = s["messages"]
        R["q3_labels"] = {x["标签"]: {"条数": x["条数"], "平均字数": x["平均字数"],
                                     "退款条数": x["退款条数"], "退款提及率": x["退款提及率"]}
                          for x in s["labels"]}
        R["q3_history_total"] = s["history"]["total"]
        R["q3_by_route"] = {r["路由"]: r["条数"] for r in s["history"]["by_route"]}
        R["q3_sentiment"] = {r["情感"]: r["条数"] for r in s["history"]["sentiment"]}
        R["q3_tools"] = s["history"]["tools"]
        R["q3_tools_total"] = s["history"]["tools_total"]
        R["q3_service_requests"] = s["service"]["requests"]

        # ---- 题 4 ----
        cases = [
            ("GET /ask", "GET", "/ask", None, None),
            ("GET /nope", "GET", "/nope", None, None),
            ("bad json", "POST", "/ask", None, b"{bad"),
            ("text=123", "POST", "/ask", {"text": 123}, None),
            ("empty", "POST", "/ask", {"text": "  "}, None),
            ("201 chars", "POST", "/ask", {"text": "番" * 201}, None),
            ("limit=abc", "GET", "/history?limit=abc", None, None),
            ("route=nope", "GET", "/history?route=nope", None, None),
        ]
        q4 = []
        for label, method, path, payload, raw in cases:
            st, b = 请求(port, method, path, payload, raw)
            q4.append({"case": label, "status": st, "code": b.get("code")})
        R["q4_errors"] = q4

        # ---- 题 5 ----
        st, h = 请求(port, "GET", "/history?limit=1")
        before = h["total"]
        st, b = 请求(port, "POST", "/ask", {"text": "番茄还有货吗？", "id": "HW01"})
        st, h = 请求(port, "GET", "/history?limit=1")
        R["q5_idempotent"] = {"before": before, "after": h["total"], "status": st,
                              "saved": b.get("saved")}

        # ---- 题 6 手算 ----
        body201 = len(json.dumps({"text": "番" * 201}, ensure_ascii=False).encode("utf-8"))
        total = R["q5_idempotent"]["after"]
        q6 = {
            "body201_bytes": body201,
            "max_chinese_in_4096": 4096 // 3,
            "task_pct": round(9 / total * 100, 1),
            "feedback_pct": round(9 / total * 100, 1),
            "clarify_pct": round(2 / total * 100, 1),
            "chat_pct": round(2 / total * 100, 1),
        }
        R["q6_handcalc"] = q6
    finally:
        httpd.shutdown()
        httpd.server_close()

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=2)
    print("作业结果已写出：%s" % os.path.basename(OUT))
    for i, a in enumerate(R["q1_asks"], 1):
        print("  题 1-%d %s %s %s %s 步骤=%s 工具=%s" % (
            i, a["id"], a["status"], a["route"], a["intent"] or a["sentiment"] or "-",
            a["steps"], a["tools"]))
    print("  题 1 历史总数：", R["q1_history_total"])
    print("  题 2 默认 limit：", R["q2_default"])
    print("  题 2 feedback 总数：%s ｜ 退款 ids：%s ｜ %% 总数：%s ｜ 封顶：%s" % (
        R["q2_feedback_total"], R["q2_refund_ids"], R["q2_percent_total"], R["q2_limit_cap"]))
    print("  题 3 留言：", R["q3_messages"], "｜ 路由：", R["q3_by_route"], "｜ 工具：", R["q3_tools"])
    print("  题 4 状态码：", [(x["case"], x["status"], x["code"]) for x in R["q4_errors"]])
    print("  题 5 幂等：", R["q5_idempotent"])
    print("  题 6 手算：", R["q6_handcalc"])

if __name__ == "__main__":
    main()
```

### 作业真实运行输出

```text
作业结果已写出：作业结果40.json
  题 1-1 HW01 200 task stock_check 步骤=1 工具=['查库存']
  题 1-2 HW02 200 feedback 差评 步骤=0 工具=[]
  题 1-3 HW03 200 clarify - 步骤=0 工具=[]
  题 1 历史总数： 22
  题 2 默认 limit： {'status': 200, 'count': 10, 'total': 22, 'limit': 10, 'first3': ['HW03', 'HW02', 'HW01']}
  题 2 feedback 总数：9 ｜ 退款 ids：['HW02', 'M11'] ｜ % 总数：0 ｜ 封顶：{'limit': 50, 'count': 22}
  题 3 留言： {'total': 40, 'replies': 10, 'unreplied': 30, 'refund_mentions': 8, 'avg_chars': 17.4} ｜ 路由： {'feedback': 9, 'task': 9, 'chat': 2, 'clarify': 2} ｜ 工具： {'查价格': 8, '查库存': 5, '算运费': 5, '查订单': 2}
  题 4 状态码： [('GET /ask', 405, 'METHOD_NOT_ALLOWED'), ('GET /nope', 404, 'NOT_FOUND'), ('bad json', 400, 'BAD_JSON'), ('text=123', 400, 'BAD_TYPE'), ('empty', 400, 'EMPTY_TEXT'), ('201 chars', 413, 'TOO_LONG'), ('limit=abc', 400, 'BAD_QUERY'), ('route=nope', 400, 'BAD_QUERY')]
  题 5 幂等： {'before': 22, 'after': 22, 'status': 200, 'saved': True}
  题 6 手算： {'body201_bytes': 615, 'max_chinese_in_4096': 1365, 'task_pct': 40.9, 'feedback_pct': 40.9, 'clarify_pct': 9.1, 'chat_pct': 9.1}
```

### 作业复核脚本

```python
# -*- coding: utf-8 -*-
"""_hw40_check.py —— 第 40 课作业复核：逐项核对 作业结果40.json，看到「作业复核：N / N 项通过」"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "作业结果40.json"), encoding="utf-8"))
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
print("第 40 课作业复核：给留言小助手接上 HTTP API")
print("=" * 70)

q1 = R["q1_asks"]
check([x["status"] for x in q1] == [200, 200, 200], "题1：三条 /ask 全部 200")
check(q1[0]["route"] == "task" and q1[0]["intent"] == "stock_check", "题1：HW01 task / stock_check")
check(q1[0]["steps"] == 1 and q1[0]["tools"] == ["查库存"], "题1：HW01 1 步 / 查库存")
check(q1[1]["route"] == "feedback" and q1[1]["sentiment"] == "差评", "题1：HW02 feedback / 差评")
check(q1[2]["route"] == "clarify", "题1：HW03 clarify")
check(R["q1_history_total"] == 22, "题1：历史总数 19 + 3 = 22")

d = R["q2_default"]
check(d["status"] == 200 and d["count"] == 10 and d["total"] == 22, "题2：默认 limit=10 → 10 条 / 总 22")
check(d["first3"] == ["HW03", "HW02", "HW01"], "题2：最新三条 HW03 HW02 HW01")
check(R["q2_feedback_total"] == 9, "题2：route=feedback → 9 条")
check(R["q2_refund_ids"] == ["HW02", "M11"], "题2：q=退款 → HW02、M11")
check(R["q2_percent_total"] == 0, "题2：q=% 转义 → 0 条")
check(R["q2_limit_cap"] == {"limit": 50, "count": 22}, "题2：limit=999 封顶 50，返回全部 22")

check(R["q3_messages"] == {"total": 40, "replies": 10, "unreplied": 30,
                           "refund_mentions": 8, "avg_chars": 17.4}, "题3：留言 40/10/30/8/17.4")
lb = R["q3_labels"]
check(lb["好评"] == {"条数": 20, "平均字数": 15.75, "退款条数": 0, "退款提及率": 0.0}, "题3：好评 20/15.75/0/0.0")
check(lb["差评"] == {"条数": 20, "平均字数": 19.05, "退款条数": 8, "退款提及率": 40.0}, "题3：差评 20/19.05/8/40.0")
check(R["q3_history_total"] == 22, "题3：历史 22")
check(R["q3_by_route"] == {"task": 9, "feedback": 9, "clarify": 2, "chat": 2}, "题3：路由 9/9/2/2")
check(R["q3_sentiment"] == {"好评": 4, "差评": 5}, "题3：情感 好评 4 / 差评 5")
check(R["q3_tools"] == {"查价格": 8, "查库存": 5, "算运费": 5, "查订单": 2}, "题3：工具 8/5/5/2")
check(R["q3_tools_total"] == 20, "题3：工具合计 20")
check(R["q3_service_requests"] == 3, "题3：服务只记 /ask → requests=3")

q4 = R["q4_errors"]
check([x["status"] for x in q4] == [405, 404, 400, 400, 400, 413, 400, 400], "题4：8 个状态码全对")
check([x["code"] for x in q4] == ["METHOD_NOT_ALLOWED", "NOT_FOUND", "BAD_JSON", "BAD_TYPE",
                                 "EMPTY_TEXT", "TOO_LONG", "BAD_QUERY", "BAD_QUERY"], "题4：8 个 code 全对")

q5 = R["q5_idempotent"]
check(q5["before"] == 22 and q5["after"] == 22, "题5：重发 HW01 历史仍 22")
check(q5["status"] == 200 and q5["saved"] is True, "题5：重发返回 200 saved=True")

q6 = R["q6_handcalc"]
check(q6["body201_bytes"] == 615, "题6：201 字请求体 615 字节")
check(q6["max_chinese_in_4096"] == 1365, "题6：4096 ÷ 3 = 1365")
check(q6["task_pct"] == 40.9 and q6["feedback_pct"] == 40.9, "题6：task / feedback 各 40.9%")
check(q6["clarify_pct"] == 9.1 and q6["chat_pct"] == 9.1, "题6：clarify / chat 各 9.1%")

print("\n作业复核：%d / %d 项通过" % (PASS, PASS + len(FAIL)))
if FAIL:
    print("未通过：", FAIL)
```

### 作业复核真实输出

```text
======================================================================
第 40 课作业复核：给留言小助手接上 HTTP API
======================================================================
  [PASS] 题1：三条 /ask 全部 200
  [PASS] 题1：HW01 task / stock_check
  [PASS] 题1：HW01 1 步 / 查库存
  [PASS] 题1：HW02 feedback / 差评
  [PASS] 题1：HW03 clarify
  [PASS] 题1：历史总数 19 + 3 = 22
  [PASS] 题2：默认 limit=10 → 10 条 / 总 22
  [PASS] 题2：最新三条 HW03 HW02 HW01
  [PASS] 题2：route=feedback → 9 条
  [PASS] 题2：q=退款 → HW02、M11
  [PASS] 题2：q=% 转义 → 0 条
  [PASS] 题2：limit=999 封顶 50，返回全部 22
  [PASS] 题3：留言 40/10/30/8/17.4
  [PASS] 题3：好评 20/15.75/0/0.0
  [PASS] 题3：差评 20/19.05/8/40.0
  [PASS] 题3：历史 22
  [PASS] 题3：路由 9/9/2/2
  [PASS] 题3：情感 好评 4 / 差评 5
  [PASS] 题3：工具 8/5/5/2
  [PASS] 题3：工具合计 20
  [PASS] 题3：服务只记 /ask → requests=3
  [PASS] 题4：8 个状态码全对
  [PASS] 题4：8 个 code 全对
  [PASS] 题5：重发 HW01 历史仍 22
  [PASS] 题5：重发返回 200 saved=True
  [PASS] 题6：201 字请求体 615 字节
  [PASS] 题6：4096 ÷ 3 = 1365
  [PASS] 题6：task / feedback 各 40.9%
  [PASS] 题6：clarify / chat 各 9.1%

作业复核：29 / 29 项通过
```

### 验证点（30 秒）

跑完 `python day40_hw.py` 和 `python _hw40_check.py`，最后一行看到：

```text
作业复核：29 / 29 项通过
```

---

## 今日作业（照着做，约 30 分钟）

1. **按顺序跑通 10 个脚本（8 分钟）**：`day40_build.py` → `day40_service.py` → `day40_client.py` → `day40_concurrency.py` → `day40_verify.py` → `day40_handcalc.py` → `day40_errors.py` → `day40_report.py` → `day40_check.py` → `day40_hw.py` → `_hw40_check.py`，对照每站的验证点数字。
2. **手改一个参数（5 分钟）**：把 `day40_service.py` 里的 `最大消息字数 = 200` 改成 `50`，重跑 `python day40_client.py`，观察「201 字」那条变成什么？再改回 `200`。想一想：为什么 `413 TOO_LONG` 的文案里会跟着变成「上限 50 字」？
3. **手加一个错误分支（5 分钟）**：在 `day40_service.py` 的 `history()` 里，把 `if limit > 历史最大条数: limit = 历史最大条数` 改成 `raise APIError(400, "BAD_QUERY", "limit 最大 50")`，重跑 `day40_client.py` 看 `limit=999` 那条变成 400 还是 200？再改回去。说说「封顶」和「报错」两种设计各自的理由。
4. **用 curl 或浏览器亲手调一次（5 分钟）**：起 `python day40_api.py --port 8765`，另开终端：
   - `curl -s "http://127.0.0.1:8765/stats"` 看留言 40；
   - `curl -s -X POST http://127.0.0.1:8765/ask -H "Content-Type: application/json" -d "{\"text\":\"番茄还有货吗？\"}"` 看返回的 `route`；
   - `curl -s "http://127.0.0.1:8765/history?limit=2"` 看最新 2 条里有没有刚发的那条。
5. **完成作业 6 题（5 分钟）**：跑 `python day40_hw.py`，对照输出确认：历史 22、退款 ids `['HW02','M11']`、工具 8/5/5/2 = 20、8 个状态码、幂等 22→22、手算 615/1365/40.9/40.9/9.1/9.1。
6. **跑自检与作业复核（2 分钟）**：`python day40_check.py` 看到 `自检结果：70 / 70 项通过`；`python _hw40_check.py` 看到 `作业复核：29 / 29 项通过`。
7. **加分题（5 分钟）**：给 `GET /history` 加一个 `id` 精确查询参数（`?id=M05` 只返回 M05 那一条），要求：`id` 不存在时返回 `total=0, items=[]`（不是 404）；改完把 `day40_client.py` 里加一条请求验证，并跑 `day40_check.py` 确认原有 70 条没被改坏。

---

## 自测（8 题，含报错排查；先自己答，再看答案）

**第 1 题（协议 · 状态码）** 下面 6 种情况分别返回什么状态码和 `code`？① `POST /ask` 请求体是 `{"text": 123}`；② `GET /history?limit=0`；③ `POST /history`；④ `GET /ask`；⑤ `POST /ask` 请求体 5000 字节；⑥ `POST /ask` 请求体是 `{"text": "番" * 201}`。

<details>
<summary>答案</summary>
① `400 BAD_TYPE`（`text` 不是字符串，业务层第 1 关）；② `400 BAD_QUERY`（`limit` 不能小于 1）；③ `405 METHOD_NOT_ALLOWED`（`/history` 只支持 GET，响应头 `Allow: GET`）；④ `405 METHOD_NOT_ALLOWED`（`/ask` 只支持 POST，`Allow: POST`）；⑤ `413 TOO_LARGE`（HTTP 层：超过 4096 字节，在 JSON 解析之前就拦）；⑥ `413 TOO_LONG`（业务层：201 字 > 200 字；它的请求体只有 615 字节，没超 HTTP 上限）。
</details>

**第 2 题（数学 · 字节）** 请求体是 `{"text": "苹果还有吗？"}`。① 一共几个字符？② UTF-8 多少字节？③ `Content-Length` 应该写几？④ 如果把 `Content-Length` 写成字符数，服务端会发生什么？

<details>
<summary>答案</summary>
① 外壳 `{"text": ""}` 12 字符 + 「苹果还有吗？」6 个字符 = 18 个字符。② 「苹果还有吗？」6 × 3 = 18 字节，加外壳 12 = 30 字节。③ `Content-Length: 30`。④ 服务端只读 18 字节（比实际少 12 字节），JSON 被截断：如果截在中文中间会 `400 BAD_ENCODING`（`unexpected end of data`），截在 ASCII 处通常 `400 BAD_JSON`；客户端以为发完了，服务端认为请求不完整。
</details>

**第 3 题（报错排查 · Content-Length）** 同事用裸 socket 发 `POST /ask`，请求体是 `{"text":"番茄"}`（17 字节），头里写 `Content-Length: 13`，收到 `400 BAD_ENCODING 请求体不是 UTF-8：unexpected end of data`。为什么是 `BAD_ENCODING` 而不是 `BAD_JSON`？怎么改？

<details>
<summary>答案</summary>
`Content-Length: 13` 让服务端只读前 13 字节。`{"text":"番茄"}` 的字节结构是：`{"text":"`（9 字节）+ 「番」3 字节（共 12）+ 「茄」3 字节（共 15）+ `"}`（2 字节）= 17。读到第 13 字节时，正好停在「茄」的第 1 个字节（`E8` 之类），UTF-8 解码器发现一个多字节字符没收完就断了，所以先抛 `UnicodeDecodeError`，被 HTTP 层转成 `BAD_ENCODING`；还没走到 `json.loads`。改法：`Content-Length` 写 `len(body_bytes)` = 17（用 `len(body)`，body 是 `bytes`）。
</details>

**第 4 题（幂等与计数）** 初始历史 19 行。客户端用 `id=X01` 发了 3 次 `POST /ask`，又用 `id=X02` 发了 1 次。① 历史表现在几行？② `service.requests`、`service.ok` 各是几？③ `/history?limit=1` 的 `total` 是几？④ 如果想让「请求次数」跨服务重启保留，应该存哪？

<details>
<summary>答案</summary>
① 19 + 2 = 21 行（`X01` 三次只占 1 行，`X02` 一行）。② `requests=4`、`ok=4`（`/ask` 调用 4 次，全成功）。③ `total=21`（`/history` 的 `total` 是过滤后的历史行数，不是请求数）。④ 存数据库，例如在 `运行日志` 表每批 +1，或单独建 `请求计数` 表；内存计数器重启就清零（第 4 站第 6 组实测新服务 `requests=0`）。
</details>

**第 5 题（并发 · GIL）** 10 线程并发 40 条 `/ask` 全部 200、历史 99 行，但吞吐只有串行的 1.06 倍。① 为什么没快 10 倍？② 如果这 40 条不是调 `handle()`，而是每条 `time.sleep(0.05)` 模拟等外部接口，线程能加速吗？为什么？③ 如果 `handle()` 改成纯 Python 大计算，想用满 8 核应该用什么？

<details>
<summary>答案</summary>
① `handle()` 是纯 Python CPU 计算，全程拿着 GIL，同一时刻只有一个线程执行字节码；多线程还要付切换开销，所以吞吐几乎不涨。② 能。`time.sleep` 是 I/O 等待，等待时会释放 GIL，10 个线程可以同时睡，墙钟时间接近 0.05 秒而不是 0.5 秒（第 37 课线程池 I/O 7.91 倍就是这个道理）。③ 用多进程（`multiprocessing` / `ProcessPoolExecutor`），每个进程有独立解释器和独立 GIL；或者把计算拆成外部服务/缓存。注意进程启动开销大、参数要能 pickle，Windows 还要 `if __name__ == "__main__"` 保护。
</details>

**第 6 题（安全 · LIKE 转义）** `GET /history?q=%25` 返回 0 条，但如果把 `history()` 里的转义和 `ESCAPE '\'` 去掉、只保留 `?` 参数化，搜 `%` 会返回几条（当时库里有 19 条历史）？为什么参数化挡不住它？

<details>
<summary>答案</summary>
会返回 19 条（全部）。`?` 参数化防的是「引号注入」（把输入当 SQL 代码执行），但 `%` 和 `_` 是 LIKE 自己的通配符，作为普通参数传进去 SQLite 仍会把 `%` 解释成「任意多个字符」，`LIKE '%' || '%' || '%'` 匹配所有行。所以必须先转义 `\` `%` `_`（`%` → `\%`），再写 `LIKE ? ESCAPE '\'`，这样 `%` 被当普通字符，返回 0 条。
</details>

**第 7 题（报错排查 · 多线程 SQLite）** 同事把 `助手服务._连接()` 改成在 `__init__` 里 `self.conn = S.连接(db_path)`，`ask()` 里直接用 `self.conn`，单线程测试全过；一上 `ThreadingHTTPServer`，第二个并发请求就报 `ProgrammingError: SQLite objects created in a thread can only be used in that same thread.`。为什么单线程没事？给两种改法。

<details>
<summary>答案</summary>
单线程时所有请求都在主线程（或同一个工作线程）里跑，连接创建线程和使用线程是同一个，不触发检查；`ThreadingHTTPServer` 每个请求一条新线程，主线程创建的连接被工作线程使用，`sqlite3` 默认 `check_same_thread=True` 直接拒绝。改法一（本课采用）：每个请求在方法里新建连接，用完 `finally: close()`。改法二：`sqlite3.connect(db_path, check_same_thread=False)` + 用 `threading.Lock` 把所有对 `self.conn` 的读写包起来（或改用连接池），但这样所有请求串行用一条连接，读也排队。
</details>

**第 8 题（设计 · 对账与口径）** 老板问：「昨天接口一共被调了多少次？」你打开 `/stats` 看到 `service.requests=12`、`history.total=45`，访问日志里有 80 行。① 哪个数回答「`/ask` 被调了多少次」？② 哪个数回答「历史表里有多少条不同消息」？③ 为什么三个数不一样？④ 想准确回答「昨天所有接口总调用次数」，应该怎么改？

<details>
<summary>答案</summary>
① `service.requests=12`（只记 `/ask`，但只代表本次服务进程启动以来，重启会清零）。② `history.total=45`（按消息编号去重后的历史行数）。③ 三个口径不同：`service.requests` 只统计 `/ask` 且只在内存、重启清零；`history.total` 按不同 `id` 去重（同 id 重发不涨）；访问日志 80 行包含 `/history`、`/stats`、错误请求、重启前后的所有请求，是原始流水。④ 要准确回答「昨天所有接口总调用次数」，应把每次请求（方法、路径、状态码、时间）追加写进数据库的请求日志表（或至少保留并统计访问日志文件），按日期 + 路径过滤计数；不能靠内存计数器。
</details>

---

## 本课一页纸速查表

### 三个窗口 10 句话

1. `POST /ask`：请求体 `{"text": "你要说的话", "id": "可选"}`；成功 200，返回 `route / intent / sentiment / steps / tools / reply / elapsed_ms / saved`。
2. `GET /history`：参数 `limit`（默认 10，封顶 50）、`offset`（默认 0）、`route`（四选一）、`q`（搜索，自动转义 `%` `_`）。
3. `GET /stats`：一次看全 `service / messages / labels / history` 四块，全部实时查库。
4. 分层：`day40_api.py` 管协议，`day40_service.py` 管业务，`day39_store` / SQLite 管存储。
5. `Content-Length` 永远写**字节数**（中文 1 字 3 字节），响应和请求都一样。
6. HTTP 上限 4096 字节（`TOO_LARGE`）在业务上限 200 字（`TOO_LONG`）之前；201 字 = 615 字节，先到业务层。
7. 每个请求独立 SQLite 连接，`finally` 关闭；WAL + `busy_timeout=5000` 让并发写不报锁。
8. UPSERT 按 `消息编号` 主键：同 id 重发只更新不新增，历史行数 = 不同编号数。
9. 服务计数（`requests/ok/errors/by_status`）只记 `/ask`、存在内存、重启清零；业务数据在库里持久化。
10. 10 线程不会快 10 倍：`handle()` 是纯 Python 计算，GIL 卡住；等 I/O 才靠线程，算 CPU 用进程。

### HTTP 状态码 8 句话

| 状态码 | 一句话 | 本课 `code` |
|---|---|---|
| 200 | 成功 | — |
| 400 | 你递的材料不对 | `BAD_JSON` / `BAD_REQUEST` / `BAD_ENCODING` / `BAD_TYPE` / `EMPTY_TEXT` / `BAD_QUERY` / `BAD_LENGTH` |
| 404 | 地址不存在 | `NOT_FOUND` |
| 405 | 方法不对，看 `Allow` | `METHOD_NOT_ALLOWED` |
| 411 | 缺 `Content-Length` | `LENGTH_REQUIRED` |
| 413 | 太大（HTTP 4096 字节 / 业务 200 字） | `TOO_LARGE` / `TOO_LONG` |
| 500 | 服务端崩了，只给请求编号 | `INTERNAL` |

### 报错排查三步法

1. 看状态码/有没有响应 → 定层（没响应看服务起没起；4xx 看材料；5xx 看日志 `rid`）。
2. 读 `code` + `error` 原文 → 搜代码里的 `code` 定位抛出点。
3. 数字不对先跑 `day40_verify.py`；列表不对先对 `total` 与 `COUNT(*)`；搜索不对先试 `%` `_` 和注入串。

### 英语词根小结

- `re-`（再、回）：request 请求、response 响应、reconciliation 对账、restart 重启。
- `-tion`（名词后缀）：reconciliation 对账、serialization 序列化、exception 异常。
- `idem-`（相同）：idempotent 幂等（做多次和做一次一样）。
- `con-`（一起）：concurrency 并发、conflict 冲突（UPSERT 的 `ON CONFLICT`）。
- `es-` / `ex-`（出）：escape 转义、excluded 被排除的（UPSERT 里指这次要插的行）。

---

## 本课图解

![第40课｜给留言小助手接上 HTTP API：把 handle() 装进三个窗口（6/6）](/images/lessons/py-tech-stack/40-http-api-06.webp)

本课 Excalidraw 图解（与课文同目录）：

- `第40课_给留言小助手接上HTTP_API_图解.excalidraw`（源文件，可编辑）
- `第40课_给留言小助手接上HTTP_API_图解.png`（预览原图）
- `第40课_给留言小助手接上HTTP_API_图解.jpg`（6 块竖排 1200px，quality=92）

**视觉论点**：给留言小助手接 <mark class="term-hl">HTTP API</mark>，不是重写一个系统，而是给已有的 `handle()` 和 SQLite 账本开三个窗口——`POST /ask` 递一句话、`GET /history` 翻账本、`GET /stats` 看体检牌；外壳只管协议（方法/JSON/字节长度/状态码），里子只管业务（校验/落库/查询/统计），两层之间用「每请求独立连接 + WAL + UPSERT 幂等」顶住并发。实测：5 条 `/ask` 全 200、历史 19→24、同 id 重发仍 24；并发 10 线程 40 条全 200、历史 99 行、同 id 只多 1 行；对账 17 项全一致；21 个坑；自检 70/70、作业复核 29/29。

---

## 本课文件清单（`code/` 目录）

| 文件 | 作用 |
|---|---|
| `day40_build.py` | 第 1 站：复制 `留言库39.db` → `留言库40.db`，切 WAL，体检 |
| `day40_service.py` | 第 2 站：业务层 `助手服务.ask / history / stats` |
| `day40_api.py` | 第 3 站：HTTP 门面（三个窗口 + 错误处理 + 访问日志） |
| `day40_client.py` | 第 4 站：综合实战客户端（6 组请求，写 `数据40.json`） |
| `day40_concurrency.py` | 第 5 站：串行 40 vs 并发 40 + 同 id 并发（写 `并发数据40.json`） |
| `day40_verify.py` | 第 6 站：17 项口径对账（写 `对账40.json`） |
| `day40_handcalc.py` | 第 7 站：10 段手算（写 `手算40.json`） |
| `day40_errors.py` | 第 8 站：21 个坑真实复现 |
| `day40_check.py` | 第 9 站：70 条自检 |
| `day40_report.py` | 第 10 站：汇总 `报告40.md` |
| `day40_hw.py` | 今日作业 6 题（副本 `作业40.db`，写 `作业结果40.json`） |
| `_hw40_check.py` | 作业复核 29 项 |
| `留言库40.db` | 本课主库（第 4 站结束状态：历史 24 行） |
| `并发40.db` / `对账40.db` / `报错40.db` / `自检40.db` / `作业40.db` | 各站独立副本，互不污染主库 |
| `数据40.json` / `并发数据40.json` / `对账40.json` / `手算40.json` / `作业结果40.json` / `报告40.md` | 实测产物 |
| `服务访问40.log` | 访问日志（方法 路径 → 状态码 id 耗时） |

### 一键复跑顺序（约 35 秒）

```text
python day40_build.py
python day40_service.py
python day40_client.py
python day40_concurrency.py
python day40_verify.py
python day40_handcalc.py
python day40_errors.py
python day40_report.py
python day40_check.py
python day40_hw.py
python _hw40_check.py
```

> 注意：`day40_service.py` 的 `__main__` 会往主库写一条 `T001`；如果你要主库保持第 4 站结束时的 24 行状态，跑完 `day40_service.py` 后再跑一次 `python day40_client.py` 重置即可（`day40_client.py` 开头会调用 `准备库()`）。

## 下一站预告

本课是「Python 进阶④ 综合项目」的收官：从第 32 课的 `handle()`，到第 33–36 课的服务化/包化，到第 37 课并发、第 38–39 课 SQLite，再到本课把三样接成 `POST /ask`、`GET /history`、`GET /stats` 三个 HTTP 窗口，**Python 进阶这条线已经完整走完一遍「能跑 → 能装 → 能并发 → 能存 → 能查 → 能对外服务」**。

下一站：**阶段复盘——把第 33–40 课串成一条可演示的作品线**（或按届时 `progress_tech.md` 的「下一站」为准）。在此之前，先把本课的 `day40_check.py` 和 `_hw40_check.py` 跑到全绿，再合上电脑。