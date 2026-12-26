---
title: "第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包"
url: "/py-tech-stack/35-web/"
slug: "35-web"
date: 2026-12-18T00:00:08+08:00
description: "本课定位：Python 工程化③（NLP 入门 16 课与工程化①② 已完成）。上一课（第 34 课）把散装脚本收进 assistant34 包（v2.0.0，62 个测试）；本课把它升到 v2.1.0：补齐交付三件套（…"
categories:
  - Python技术栈
tags:
  - NLP
  - Python技术栈
lesson: 35
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `交付数据35.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（1/6）](/images/lessons/py-tech-stack/35-web-01.jpg)
![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（2/6）](/images/lessons/py-tech-stack/35-web-02.jpg)
![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（3/6）](/images/lessons/py-tech-stack/35-web-03.jpg)
![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（4/6）](/images/lessons/py-tech-stack/35-web-04.jpg)
![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（5/6）](/images/lessons/py-tech-stack/35-web-05.jpg)
![第35课｜项目交付与轻量 Web 框架对照：把'能跑的代码'变成'能交付的包'（6/6）](/images/lessons/py-tech-stack/35-web-06.jpg)

---

> 本课定位：Python 工程化③（[NLP](/py-tech-stack/32-nlp/) 入门 16 课与工程化①② 已完成）。上一课（[第 34 课](/py-tech-stack/34-unittest/)）把散装脚本收进 `assistant34` 包（v2.0.0，62 个测试）；本课把它升到 **v2.1.0**：补齐交付三件套（`README.md` / `requirements.txt` / `pyproject.toml`）、加命令行入口、本地 `pip install -e .` 实测、测试扩到 **69 个**，再把同一份 `ChatService` 分别挂到 **标准库 / Flask / FastAPI** 三种 HTTP 门面上逐条对照。
>
> 一句话：**代码能跑只算完成一半；别人能装上、看得懂、测得过、契约对得上，才算交付。**

## 0. 先看全貌：本课路线表

| 步 | 解决什么问题 | 新增 / 改动 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 项目没有"身份证 + 安装说明书" | `code/pyproject.toml` | `tomllib` 读出 4 个关键字段；`pip install -e .` 成功 | 15 分钟 |
| 2 | 别人不知道装什么、怎么用 | `code/requirements.txt`（空依赖）+ `requirements-web.txt` + `README.md` | 空依赖 0 行；README 里 8 条命令能复制 | 20 分钟 |
| 3 | 包只能用 `python -m xxx.server`，没有统一入口 | `assistant34/__main__.py` + `__version__` 升 2.1.0 | `python -m assistant34 --version` → `assistant34 2.1.0` | 15 分钟 |
| 4 | 交付物之间会互相打架（版本号、README 命令） | `tests/test_delivery.py`（7 个测试） | `Ran 69 tests ... OK` | 15 分钟 |
| 5 | 装完能不能脱离 `code/` 目录用？ | `pip install -e .` 实测 + 构建 wheel + 发现真局限 | 从 `C:\` 能 `import assistant34`；wheel 21 文件 49,196 字节 | 20 分钟 |
| 6 | 标准库门面写得太累，框架值不值得换 | `day35_flask_app.py` / `day35_fastapi_app.py` / `day35_compare.py` | 9 条请求 × 3 门面：状态码 9/9、核心契约 8/9、逐字 7/9 | 25 分钟 |
| 7 | 数字和坑要自己算一遍 | `day35_handcalc.py` / `day35_errors.py` / `day35_check.py` | 手算八段；11 个坑全部复现；自检 46/46 | 15 分钟 |

合计约 **125 分钟**，建议拆成 3 次（每次 40 分钟左右）：第 1 次做步 1–4，第 2 次做步 5–6，第 3 次做步 7 + 作业 + 自测。

---

## 一、生活化引入：私房菜想上便利店货架，得补齐三样东西

老王在小区里做私房菜，邻居在微信上喊一声"来份红烧肉"，老王现做现送——这叫**能跑**。
有一天便利店想让老王供货，店长问了三句话，老王一样都答不上来：

| 店长的问题 | 生活里的答案 | 代码里的对应物 | 本课文件 |
|---|---|---|---|
| "你这菜里都放了什么？有没有花生、香菜？" | **配料表**，写清每样原料和克数 | 依赖清单：跑起来要装哪些第三方包、什么版本 | `requirements.txt` |
| "怎么加热？保质期多久？出了问题找谁？" | **说明书** | 安装步骤、启动命令、接口怎么调、已知缺点 | `README.md` |
| "叫什么名字、哪一版、怎么扫码上架？" | **包装标签 + 条码 + 货架安装方式** | 包名、版本号、[打包](/py-tech-stack/08-def/)配置、安装入口 | `pyproject.toml` |

还有两样东西是隐形的：

- **试吃台**：客人不用进后厨，在门口舀一勺就能尝——对应**命令行入口** `python -m assistant34 --ask "番茄还有货吗？"`；
- **质检报告**：每批货出厂前抽检，坏一箱就亮红灯——对应 **69 个 [unittest](/py-tech-stack/34-unittest/) 测试**，其中 7 个专门检查"标签、说明书、配料表有没有写错"。

上一课我们的 `assistant34` 就像"微信上喊一声能送"的私房菜：在解压后的目录里跑得挺好，但一离开这个目录就迷路（后文会实测到真实的报错）。本课就是把它送进便利店。

---

## 二、术语先翻译：读之前先认脸（英语 + 数学小词表）

| 英文 | 直译 / 读音 | 大白话（它解决什么问题） | 本课哪里出现 |
|---|---|---|---|
| distribution | 发行物（dis-tri-bu-tion） | **pip 用的名字**，可带连字符：`shop-assistant` | `pip show shop-assistant` |
| package | 包（pak-ij） | **[import](/py-tech-stack/12-import/) 用的名字**：`assistant34`；两者可以完全不同 | `import assistant34` |
| metadata | 元数据（meta-data） | 描述"这个包是什么"的数据：名字、版本、作者 | wheel 里的 `METADATA` |
| build backend | 构建后端 | 打包的"施工队"，真正动手把源码装盒 | `setuptools.build_meta` |
| build isolation | 隔离构建 | pip 临时搭个干净棚子装施工队，不污染你的环境 | `Installing build dependencies` |
| editable install | 可编辑安装 | 只放一个"指针"指向源码，改代码立刻生效（`-e`） | `pip install -e .` |
| wheel | 车轮 / `.whl` 包 | 已经装好盒的"盒饭"，解压即用 | `shop_assistant-2.1.0-py3-none-any.whl` |
| sdist | 源码包 | 只装源码的"食材包"，装的时候还要现场做 | `.tar.gz`（本课未用） |
| entry point | 入口点 | "从命令名找到 Python [函数](/py-tech-stack/40-http-api/)"的那张对照表 | `[project.scripts]` |
| console script | 命令行脚本 | 装完后多出来的那个命令：`shop-assistant` | `assistant34.__main__:main` |
| semver | 语义化版本 | `主.次.修` 三位数字，各管一类改动 | `2.0.0 → 2.1.0` |
| dependency | 依赖 | 你的代码要用到的别人的包 | `dependencies = []` |
| dependency closure | 依赖闭包 | 你依赖的人，他依赖的人，他依赖的人……全算上 | Flask 闭包 8 个 |
| transitive | 传递的 | "朋友的朋友"也算进来 | 同上 |
| pin | 钉住 / 锁定 | 用 `==` 把版本钉死，避免明天装到不一样的 | `flask==3.1.3` |
| WSGI / ASGI | 两个"插座标准" | 框架和服务器之间的统一接口；Flask 用 WSGI，FastAPI 用 ASGI | 第六节 |
| route | 路由 | "哪个网址交给哪个函数处理" | `@app.post("/api/chat")` |
| validation | 校验 | 进门先检查格式对不对（是不是字符串、缺没缺字段） | Pydantic `ChatIn` |
| exception handler | [异常](/py-tech-stack/33/)处理器 | 框架出错时先经过它，好把错误格式改成我们的契约 | `@app.exception_handler` |
| framework | 框架 | 替你干杂活（解析请求、生成文档）的成套工具 | Flask / FastAPI |
| boilerplate | 样板代码 | 每个项目都要重复写的固定套路 | 标准库门面里解析 JSON 的那 40 行 |

数学词（第八节逐个展开，这里先认脸）：

- **压缩率**：压缩后大小 ÷ 原始大小，用百分数表示；
- **幂 / 连乘**：`0.95^8` 读作"0.95 的 8 次方"，就是 8 个 0.95 相乘；
- **中位数**：把 25 个耗时从小到大排，正中间那个（第 13 个）；
- **P95**：95% 的请求都比这个数快，用来盯"慢的那一小撮"；
- **闭包**：从"我直接要的"出发，把"他们要的"一层层全找出来，最后得到一个不重复的集合。

---

## 三、实战案例①：给 assistant34 补交付三件套

### 3.1 `code/pyproject.toml` —— 项目的身份证 + 安装说明书

> 为什么放在 `code/` 而不是 `assistant34/` 里面？因为 `pyproject.toml` 要放在**项目根目录**——"包的上一级"。
> 我们的包是 `assistant34/`，所以项目根就是 `code/`。pip 认的就是"当前目录有没有 pyproject.toml"。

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
version = "2.1.0"                  # 语义化版本 主.次.修；必须和 assistant34.__version__ 一致（有测试守着）
description = "社区团购小助手 assistant34：路由 + 办事 + 反馈 + 标准库 HTTP 门面"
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
# 显式告诉 setuptools：只打包这两个包（code/ 下还有 200 多个演示脚本，别乱抓）
packages = ["assistant34", "assistant34.tests"]
```

**逐块拆解（每一块解决什么问题）**

| 块 | 写了什么 | 解决什么问题 | 不写会怎样 |
|---|---|---|---|
| `[build-system]` | `requires = ["setuptools>=68"]`、`build-backend = "setuptools.build_meta"` | 告诉 pip：施工队是谁、入口函数叫什么 | 老式回退到 setup.py 逻辑；没有施工队就无法构建 |
| `name` | `"shop-assistant"` | 发行名：`pip install` / `pip show` / `pip uninstall` 用它 | 装完不知道卸载谁 |
| `version` | `"2.1.0"` | 版本号：`pip show` 里那一行，升级/回滚的依据 | pip 无法判断新旧版本 |
| `requires-python` | `">=3.11"` | 声明最低 Python 版本（测试里用了 `tomllib`，3.11 才有） | 3.10 用户装上去跑到测试才炸 |
| `dependencies` | `[]` | **运行时**必须装的第三方包：我们是纯标准库，所以是空列表 | 别人 `pip install` 时不知道要不要装依赖 |
| `[project.optional-dependencies]` | `web = [...]` | **可选**加装：只有跑对照脚本才需要 Flask/FastAPI | 想跑对照实验的人不知道装什么 |
| `[project.scripts]` | `shop-assistant = "assistant34.__main__:main"` | 把"命令名"映射到"模块:函数" | 装完没有 `shop-assistant` 命令 |
| `[tool.setuptools]` | `packages = ["assistant34", "assistant34.tests"]` | 明确只打这两个包 | `code/` 下还有 240 多个演示脚本，自动发现会乱抓或直接报"发现多个顶级包" |

**为什么 `packages` 要手写？** setuptools 在"平铺布局"（包和 pyproject 同一层）下会自动扫目录；可 `code/` 里塞满了 `day01.py … day35_*.py`，自动扫描容易抓错或报 `Multiple top-level packages discovered in a flat-layout`。手写两行，一劳永逸。

### 3.2 `requirements.txt` 与 `requirements-web.txt` —— 配料表

```text
# ============================================================
# requirements.txt —— 运行时「配料表」（pip install -r requirements.txt 会读它）
# 第 33 课初版 → 第 35 课交付版：主程序（assistant34）只用 Python 标准库，
# 所以这里没有任何包。空的配料表 = 最省心的交付：对方不用联网装依赖，
# 也不会遇到版本冲突。
#
# 写法备忘（将来需要装包时）：
#   包名==版本号      精确锁定（交付清单推荐写法）
#   包名>=版本号      最低要求
#   # 开头            注释，pip 会忽略
#
# 需要跑「轻量 Web 框架对照」脚本时，另装 requirements-web.txt（可选，不影响主程序）
# ============================================================
```

```text
# ============================================================
# requirements-web.txt —— 可选配料表：只给「轻量 Web 框架对照」脚本用
# 对应脚本：day35_flask_app.py / day35_fastapi_app.py / day35_compare.py
# 不装它，assistant34 主程序、69 个单元测试、标准库 HTTP 门面都照常能跑。
# 本机实测版本（Python 3.13.14，2026-12-18）：
# ============================================================
flask==3.1.3
fastapi==0.168.3
uvicorn==0.58.0
httpx==0.29.0
```

**拆解：**

- **空的配料表不是漏写，是承诺。** 主程序只用 `json` / `logging` / `http.server` / `urllib` 等标准库；空依赖意味着对方不用联网、不会遇到版本冲突、任何 Python 3.11+ 都能跑。
- `requirements.txt` 和 `pyproject.toml` 的分工：**前者是给人看的清单（pip install -r 用），后者是给打包工具看的元数据（pip install . 用）**。两者要一致：我们的 `dependencies = []` 对应 `requirements.txt` 里 0 个包。
- 为什么可选依赖单独放 `requirements-web.txt` 而不是塞进主清单？因为 Flask/FastAPI 只是**对照实验**用的，不该让只想用主程序的人也背上 23 个第三方包。
- 写法备忘：`==` 是钉死（3.1.3 就是 3.1.3），`>=` 是最低要求。**交付清单推荐 `==`**，因为"今天能跑、明天装不上"最常见的原因就是没锁版本。

### 3.3 `code/README.md` —— 说明书（全文）

README 只写七件事：是什么 → 目录结构 → 怎么装 → 怎么跑 → 怎么配 → 接口契约 → 已知局限与版本记录。多写没人看，少写对方跑不起来。

> 文件：`code/README.md`（以下为全文；原文一级标题：社区团购小助手 · shop-assistant（assistant34））

一个**纯 Python 标准库**写的小助手：用户说一句话，先由「前台导诊」分流到三条专线——
办事（查价格 / 查库存 / 算运费 / 查订单）、反馈（分词 → 情感 → 关键词 → 相似留言 → 主题堆）、
闲聊或反问澄清——再通过 HTTP 接口对外提供服务。

- 发行名（pip 用）：`shop-assistant`
- 导入名（import 用）：`assistant34`
- 当前版本：`2.1.0`（Python ≥ 3.11）
- 运行时第三方依赖：**0 个**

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
├── pyproject.toml             身份证 + 安装说明书（打包配置）
├── requirements.txt           运行时配料表（空：纯标准库）
├── requirements-web.txt       可选：只给 Flask / FastAPI 对照脚本用
├── README.md                  本文件
└── assistant34/               包（真正被安装的东西）
    ├── __init__.py            门面：Config / ChatService / handle / __version__
    ├── __main__.py            命令行入口：python -m assistant34
    ├── config.py              配置三层：默认值 < SHOP_* 环境变量 < 命令行
    ├── service.py             ChatService：校验 / 兜底 / 记账 / 日志
    ├── server.py              标准库 HTTP 门面：make_server(config)
    ├── data.py router.py task.py feedback.py assistant.py
    └── tests/                 5 个测试模块，69 个测试
        ├── test_config.py     15 个
        ├── test_service.py    17 个
        ├── test_http.py       24 个
        ├── test_regression.py  6 个
        └── test_delivery.py    7 个（第 35 课新增：交付一致性）
```

---

### 3. 安装

需要 Python 3.11 或更高版本。建议先建一个独立虚拟环境：

```bash
# 在 code/ 目录下执行
python -m venv .venv
.venv\Scripts\activate            # Windows（PowerShell / cmd 通用）
# source .venv/bin/activate       # macOS / Linux

# 可编辑安装：改源码立刻生效，不用反复重装
python -m pip install -e .
```

安装完成后，**任何目录**下都能 `import assistant34`，命令行也会多出 `shop-assistant` 命令：

```bash
shop-assistant --version
# assistant34 2.1.0
```

> `-e` 是 editable（可编辑）的意思：site-packages 里只放一个「指针」，指向 `assistant34`。
> 不加 `-e` 的 `pip install .` 会把代码复制一份到 site-packages，之后改源码不会生效。

**交付形态说明（重要）**：v2.1.0 目前只支持**可编辑安装（`-e`）**，也就是「本机开发 / 本机部署」。
原因是 `router.py / task.py / feedback.py` 还 import 着 `code/` 下的 10 个老模块
（`day18_data`、`day18_train`、`day20_cluster`、`day30_data`、`day31_agent` 等）以及
`标注留言.csv`、`留言/`、`停用词.txt` 等数据文件，它们不在 wheel 里。
`assistant34/__init__.py` 里加了一段过渡期桥接，把项目根目录（`code/`）补进 `sys.path`，
所以可编辑安装后从任何目录 `import assistant34` 都能找到这些老模块。
`pip install .`（非可编辑）装出来的副本脱离 `code/` 会报 `ModuleNotFoundError: No module named 'day30_data'`；
要产出真正可分发的 wheel，需要把 10 个老模块和数据文件搬进包（下一步工作）。

---

### 4. 快速开始

在解压后的目录下执行：

```bash
# ① 跑全部单元测试（69 个）
python -m unittest discover -s assistant34/tests -t .

# ② 单条问答（走 ChatService，含长度校验与日志）
python -m assistant34 --ask "番茄还有货吗？"

# ③ 启动网页 + JSON 接口（默认 127.0.0.1:8765）
python -m assistant34.server --port 8765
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
| log_path | code/服务日志34.log | SHOP_LOG_PATH | --log-path | 业务日志 |
| access_log | code/服务访问34.log | SHOP_ACCESS_LOG | --access-log | 访问日志 |
| page_path | code/day33_page.html | SHOP_PAGE_PATH | --page-path | 首页 HTML |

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

---

### 7. 可选：轻量 Web 框架对照

`code/` 下有三个对照脚本（需要另装可选依赖 `pip install -r requirements-web.txt`）：

| 脚本 | 作用 |
|---|---|
| `day35_flask_app.py` | 同一份 `ChatService` 挂到 Flask 3 门面 |
| `day35_fastapi_app.py` | 同一份 `ChatService` 挂到 FastAPI（含把 422 对齐成 400 契约） |
| `day35_compare.py` | 三框架同请求对照、契约差异、延迟与依赖数实测 |

不装 Flask / FastAPI 也完全不影响主程序与 69 个测试。

---

### 8. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.0 | 2026-12-17 | 第 32 课：散装脚本 day32_*，NLP 小助手 |
| 2.0.0 | 2026-12-18 | 第 34 课：收进 `assistant34` 包，配置三层 + ChatService + make_server + 62 个 unittest |
| 2.1.0 | 2026-12-18 | 第 35 课：新增 `__main__.py` 命令行入口、`pyproject.toml` 可安装包、README / requirements 交付三件套、`test_delivery.py` 7 个测试（共 69 个）；行为不变 |

**拆解（为什么这几段非有不可）：**

| 段落 | 解决谁的什么问题 | 本课的真实依据 |
|---|---|---|
| "目录结构" | 新人第一眼知道 `pyproject.toml` 在哪一层、包在哪 | 项目根 = `code/`，包 = `assistant34/` |
| "安装" | 三条命令从零到能跑 | `.venv` + `activate` + `pip install -e .` 实测成功 |
| "快速开始" | 测试 / 单条问答 / 起服务，各一行 | `Ran 69 tests`、`assistant34 2.1.0`、`--ask` 输出 |
| "配置" | 8 项配置 × 三层优先级一张表说清 | 第 34 课 Config；README 还提醒 PowerShell 用 `$env:` |
| "接口契约" | 成功 7 字段 / 失败 6 字段 + 错误码表 | 第 33/34 课统一响应；三种门面都按它对齐 |
| "已知局限" | **提前说清做不到什么**，比藏着强 | 025 判错（第 18 课）；v2.1.0 只支持可编辑安装 |
| "版本记录" | 2.0.0 → 2.1.0 改了什么 | 语义化版本：加功能升"次" |

**"已知局限"不是自曝其短，是交付的一部分。** 第 18 课那条「包装结实，苹果一个没压坏，放心」被判成差评，回归测试要求它"别变"；v2.1.0 还不能产出独立可分发的 wheel（后面实测会看到原因）。把这两条写进 README，对方验收时就不会说"你骗我"。

### 3.4 `assistant34/__main__.py` —— 命令行入口

有了这个文件，`python -m assistant34` 才有意义；`pyproject.toml` 的 `[project.scripts]` 也指向它里面的 `main()`。

```python
# -*- coding: utf-8 -*-
"""
assistant34/__main__.py —— 第 35 课新增：命令行入口

有了这个文件，就有两种等价的启动方式：
    ① python -m assistant34 --version          （不用安装，只要在 code/ 目录下）
    ② shop-assistant --version                 （pip install -e . 之后，任何目录都能用）

为什么单独放一个文件？
    __init__.py 是「门面」，导入包时就会执行；如果把命令行逻辑写进 __init__.py，
    别人只要 import assistant34 就会顺带跑一堆命令行代码。所以入口单独一个文件，
    pyproject.toml 里的 [project.scripts] 指向它：assistant34.__main__:main。
"""
import sys

from . import __version__
from .config import Config
from .service import ChatService

USAGE = """社区团购小助手 assistant34 {ver}

用法：
  python -m assistant34 --version              看版本号
  python -m assistant34 --ask "番茄还有货吗？"   单条问答（走 ChatService，含校验与日志）
  python -m assistant34 --help                 看这份说明

更多用法（在 code/ 目录下）：
  python -m unittest discover -s assistant34/tests -t .   跑 69 个单元测试
  python -m assistant34.server --port 8765                起网页 + JSON 接口
""".format(ver=__version__)


def main(argv=None):
    """命令行入口：返回退出码（0 成功 / 1 业务失败 / 2 用法错误），不直接 sys.exit"""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(USAGE, end="")
        return 0
    if argv[0] in ("-V", "--version"):
        print("assistant34 %s" % __version__)
        return 0
    if argv[0] == "--ask":
        text = " ".join(argv[1:]).strip()
        if not text:
            print("用法：python -m assistant34 --ask \"番茄还有货吗？\"")
            return 2
        svc = ChatService(config=Config())      # 默认配置：max_text=200，日志写 code/服务日志34.log
        res = svc.ask(text)
        if res["ok"]:
            print("[%s] 去向=%s 意图=%s" % (res["rid"], res["route"], res["intent"] or "-"))
            print("助手：%s" % res["reply"])
            return 0
        print("[%s] 失败 %s：%s" % (res["rid"], res["code"], res["error"]))
        return 1
    print("不认识的参数：%s\n" % argv[0])
    print(USAGE, end="")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

**逐行拆解：**

1. `import sys` / `from . import __version__` / `from .config import Config` / `from .service import ChatService`：入口只依赖包内的门面，**不 import 任何 Flask/FastAPI**，保证零第三方依赖。
2. `USAGE`：把常用命令直接写在帮助里，`--help` 就能看到；注意用了 `.format(ver=__version__)`，版本号永远跟包一致，不手抄。
3. `def main(argv=None):`：参数允许外部传入列表（测试时可以直接 `main(["--version"])`，不用改 `sys.argv`）。
4. `argv = list(sys.argv[1:] if argv is None else argv)`：`sys.argv[0]` 是脚本名，从 `[1:]` 开始才是用户参数。
5. `if not argv or argv[0] in ("-h", "--help")`：没给参数或要帮助 → 打印说明，返回 0（成功）。
6. `--version` / `-V`：只打印 `assistant34 2.1.0` 一行。**这行会被测试 `test_07` 逐字断言**。
7. `--ask`：把后面的参数用空格拼回一句话；空字符串 → 提示用法并返回 2（用法错误）。
8. `svc = ChatService(config=Config())`：**走服务层**而不是直接调 `handle`，所以长度校验、日志、统一响应全部生效。
9. 成功打印两行：`[W0001] 去向=task 意图=stock_check` 与 `助手：…`；失败打印错误码并返回 1。
10. `return 0 / 1 / 2`：**返回退出码而不是自己 `sys.exit`**，方便测试调用；只有 `if __name__ == "__main__"` 时才 `raise SystemExit(main())`。这是命令行工具的通用写法：0 = 成功，1 = 业务失败，2 = 用法错误。

**实跑输出（`_out35_cli.txt`）：**

```text
$ python -m assistant34 --version
assistant34 2.1.0

$ python -m assistant34 --ask "番茄还有货吗？"
[W0001] 去向=task 意图=stock_check
助手：查库存(番茄)=番茄 还剩 十份

$ python -m assistant34 --ask "   "
用法：python -m assistant34 --ask "番茄还有货吗？"
(退出码 2)

$ python -m assistant34 乱写
不认识的参数：乱写

社区团购小助手 assistant34 2.1.0

用法：
  python -m assistant34 --version              看版本号
  python -m assistant34 --ask "番茄还有货吗？"   单条问答（走 ChatService，含校验与日志）
  python -m assistant34 --help                 看这份说明

更多用法（在 code/ 目录下）：
  python -m unittest discover -s assistant34/tests -t .   跑 69 个单元测试
  python -m assistant34.server --port 8765                起网页 + JSON 接口
(退出码 2)
```

> 看最后一段：`python -m assistant34 乱写` 返回退出码 2，同时打印用法。**退出码是给脚本/流水线看的**（它们不读中文提示，只看 0/非 0），提示语是给人看的——两样都要有。


---

## 四、实战案例②：本地安装实测（`pip install -e .`）

三件套写完不算完，**必须真装一遍**。在解压后的目录下执行：

```bash
python -m pip install -e .
```

### 4.1 安装输出逐行读

```text
Obtaining file:///C:/Users/Administrator/WorkBuddy%20AI/spaces/2026_12_07_08-51-40/code
  Installing build dependencies: started
  Installing build dependencies: finished with status 'done'
  Checking if build backend supports build_editable: started
  Checking if build backend supports build_editable: finished with status 'done'
  Getting requirements to build editable: started
  Getting requirements to build editable: finished with status 'done'
  Preparing editable metadata (pyproject.toml): started
  Preparing editable metadata (pyproject.toml): finished with status 'done'
Building wheels for collected packages: shop-assistant
  Building editable for shop-assistant (pyproject.toml): started
  Building editable for shop-assistant (pyproject.toml): finished with status 'done'
  Created wheel for shop-assistant: filename=shop_assistant-2.1.0-0.editable-py3-none-any.whl size=7242 sha256=ca39404d47dc47db919a911f61e6455f4768b837f7b45825c6abd531d5510483
  Stored in directory: C:\Users\Administrator\AppData\Local\Temp\pip-ephem-wheel-cache-vz_ddqwo\wheels\c3\82\5c\bee38da480268814455a038af4fb69e1e03642147ac0dc2dc0
Successfully built shop-assistant
Installing collected packages: shop-assistant
  WARNING: The script shop-assistant.exe is installed in 'C:\Users\Administrator\.workbuddy-ai\binaries\python\versions\3.13.12\Scripts' which is not on PATH.
  Consider adding this directory to PATH or, if you prefer to suppress this warning, use --no-warn-script-location.
Successfully installed shop-assistant-2.1.0
```

**每一行在说什么：**

| 输出行 | 大白话 |
|---|---|
| `Obtaining file:///.../code` | pip 认出了当前目录是一个项目，开始读 `pyproject.toml` |
| `Installing build dependencies: started / finished` | **隔离施工棚**：pip 临时下载 `setuptools`（施工队）装进一个临时环境，不污染你的 site-packages |
| `Checking if build backend supports build_editable` | 问施工队："你会做可编辑安装吗？"（`setuptools.build_meta` 支持） |
| `Getting requirements to build editable` / `Preparing editable metadata` | 读 `pyproject.toml` 的 `[project]`，生成 `METADATA` |
| `Created wheel ... filename=shop_assistant-2.1.0-0.editable-py3-none-any.whl size=7242` | 可编辑安装也会先造一个很小的"指针轮子"（7,242 字节），里面不是源码，是"去哪找源码"的地图 |
| `WARNING: The script shop-assistant.exe is installed in '...\Scripts' which is not on PATH` | **真实警告**：`Scripts` 目录不在 PATH 里，直接敲 `shop-assistant` 会"找不到命令"；要么加 PATH，要么用完整路径，要么用 `python -m assistant34` |
| `Successfully installed shop-assistant-2.1.0` | 装好了：发行名 `shop-assistant`，版本 `2.1.0` |

> **这条 WARNING 不是失败，是环境提示。** 实测：`shop-assistant --version` 直接敲会 `command not found`；用完整路径 `...\Python\versions\3.13.12\Scripts\shop-assistant.exe --version` 能输出 `assistant34 2.1.0`。**这也是 README 把 `python -m assistant34` 写成主推用法的原因**——它不依赖 PATH。

### 4.2 `pip show` 看装成了什么

```text
Name: shop-assistant
Version: 2.1.0
Summary: 社区团购小助手 assistant34：路由 + 办事 + 反馈 + 标准库 HTTP 门面
Home-page: 
Author: 编程微课
Author-email: 
License-Expression: MIT
Location: C:\Users\Administrator\.workbuddy-ai\binaries\python\versions\3.13.12\Lib\site-packages
Editable project location: C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code
Requires: 
Required-by: 
```

读法：

- `Name: shop-assistant` 是**发行名**；`Version: 2.1.0` 来自 `pyproject.toml`；
- `Location: ...\Lib\site-packages` 是 pip 记工的地方；
- `Editable project location: ...\code` 说明这是**可编辑安装**，源码还在 `code/`，site-packages 里只有一个指针；
- `Requires:` 后面是空的——和 `dependencies = []` 对上了；`Required-by:` 也是空（没人依赖我们）。

### 4.3 从别的目录验证 + 第一次翻车

装完最关键的一步：**离开 `code/` 目录还能不能用**。在 `C:\` 下执行 `python -c "import assistant34; print(assistant34.__version__, assistant34.__file__)"`。

**第一次实测就翻车了**（真实报错，不是编的）：

```text
File "...\code\assistant34\router.py", line 22, in <module>
    import day30_data as D30
ModuleNotFoundError: No module named 'day30_data'
```

原因：第 34 课只把 `day32_*` 5 个模块搬进了包，`router.py / task.py / feedback.py` 还在 import `code/` 下的 10 个老模块（`day18_data`、`day18_train`、`day20_cluster`、`day30_data`、`day31_agent` 等）。在 `code/` 里跑测试时 `sys.path[0]` 就是 `code/`，所以一直没暴露；**一换目录，包外模块全找不到**。

修法（过渡期桥接，写进 `assistant34/__init__.py` 最前面）：

```python
import os as _os
import sys as _sys

_PROJECT_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if _PROJECT_ROOT not in _sys.path:
    _sys.path.append(_PROJECT_ROOT)
```

> 这段代码的意思是：**包的上一级目录（`code/`）如果不在 Python 的搜索路径里，就把它加到最后面**。于是 `import day30_data` 又能找到了。
> 为什么说它是"过渡期"的？因为真正的交付应该把这些老模块和数据文件一起搬进包；这段桥接只是让 v2.1.0 先做到"可编辑安装能用"。下一站就是把它删掉。

加完桥接再测，成功：

```text
2.1.0 C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\assistant34\__init__.py
assistant34 2.1.0
assistant34 2.1.0
[W0001] 去向=task 意图=cheapest
助手：查价格(土豆)=土豆 三斤 十元；查价格(番茄)=番茄 五元 一斤
```

（前两行是 `python -c "import assistant34; ..."` 与 `python -m assistant34 --version`；第三行是全路径的 `shop-assistant.exe --version`；最后两行是 `python -m assistant34 --ask "土豆和番茄谁便宜？"`。）

### 4.4 那"非可编辑安装"呢？——实测失败，如实写进 README

在隔离 venv（`code/.venv35`）里做对照实验：

| 安装方式 | site-packages 里是什么 | 从 `C:\` 导入的结果 |
|---|---|---|
| `pip install -e .`（可编辑） | 指针 + 桥接把 `code/` 补进 `sys.path` | ✅ `2.1.0 ...\code\assistant34\__init__.py`，`番茄还有货吗？` 正常回答 |
| `pip install .`（非可编辑） | 源码**复制**一份到 `site-packages\assistant34` | ❌ `ModuleNotFoundError: No module named 'day30_data'` |

非可编辑安装的实测报错（`lessons/_out35_non_editable.txt` 末行）：

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import assistant34; print(assistant34.__file__); print(assistant34.handle('T1','番茄还有货吗？')['route'])
    ^^^^^^^^^^^^^^^^^^
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv35\Lib\site-packages\assistant34\__init__.py", line 38, in <module>
    from .service import ChatService, ServiceError
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv35\Lib\site-packages\assistant34\service.py", line 19, in <module>
    from . import assistant as A
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv35\Lib\site-packages\assistant34\assistant.py", line 28, in <module>
    from . import router as R
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\.venv35\Lib\site-packages\assistant34\router.py", line 22, in <module>
    import day30_data as D30
ModuleNotFoundError: No module named 'day30_data'
```

**结论（已写进 README「交付形态说明」与「已知局限」）：**

1. v2.1.0 的<mark class="term-hl">交付</mark>形态是**本机开发 / 本机部署的可编辑安装**；
2. 要产出真正可分发的 wheel，必须把 10 个老模块（`day18_data / day18_train / day18_predict / day20_data / day20_cluster / day17_data / day17_tfidf / day30_data / day31_agent / day31_data` 及其上游 `day16_clean / day19_data / day29_dialog / day30_tools / day31_planner`）与数据文件（`标注留言.csv`、`留言/`、`停用词.txt` 等）搬进包——那是下一站的工作；
3. **交付验收的价值就在这**：不离开目录测一遍，你根本不知道自己的包是个"只能在家里用"的包。

### 4.5 wheel 是怎么造出来的、里面装了什么

```bash
python -m pip wheel . --no-deps -w dist
```

```text
Processing .\.
  Installing build dependencies: started
  Installing build dependencies: finished with status 'done'
  Getting requirements to build wheel: started
  Getting requirements to build wheel: finished with status 'done'
  Preparing metadata (pyproject.toml): started
  Preparing metadata (pyproject.toml): finished with status 'done'
Building wheels for collected packages: shop-assistant
  Building wheel for shop-assistant (pyproject.toml): started
  Building wheel for shop-assistant (pyproject.toml): finished with status 'done'
  Created wheel for shop-assistant: filename=shop_assistant-2.1.0-py3-none-any.whl size=49196 sha256=2c0479441be8bec1ec92502fa599f39ceb1a8971b341ce85eb5312ad7b2e87ac
  Stored in directory: C:\Users\Administrator\AppData\Local\Temp\pip-ephem-wheel-cache-08h7smeq\wheels\c3\82\5c\bee38da480268814455a038af4fb69e1e03642147ac0dc2dc0
Successfully built shop-assistant
```

再用标准库 `tomllib` + `zipfile` 把 wheel 拆开看（`day35_read_pyproject.py` 全文见下）：

```python
# -*- coding: utf-8 -*-
"""
day35_read_pyproject.py —— 第 35 课：用标准库 tomllib 读懂 pyproject.toml 与 wheel 包

读三样东西：
    ① pyproject.toml：施工队（build-system）、身份证（project）、入口（scripts）
    ② wheel 文件名：shop_assistant-2.1.0-py3-none-any.whl 拆成五段各是什么意思
    ③ wheel 里面到底装了什么：逐个文件列出「原始大小 / 压缩后大小」，算压缩率

运行（在 code/ 目录下）：python day35_read_pyproject.py
"""
import os
import tomllib
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))   # .../code（项目根，也是本脚本所在目录）
ROOT = HERE
PYPROJECT = os.path.join(ROOT, "pyproject.toml")
DIST = os.path.join(ROOT, "dist")


def human(n):
    return "%d 字节" % n


def main():
    print("=" * 72)
    print("① pyproject.toml 里到底写了什么（tomllib 读取）")
    print("=" * 72)
    with open(PYPROJECT, "rb") as f:
        data = tomllib.load(f)
    bs = data["build-system"]
    print("[build-system] 施工队")
    print("  requires       :", bs["requires"])
    print("  build-backend  :", bs["build-backend"])
    p = data["project"]
    print("[project] 身份证")
    for k in ("name", "version", "description", "readme", "requires-python", "license"):
        print("  %-16s: %s" % (k, p.get(k)))
    print("  %-16s: %s" % ("authors", p.get("authors")))
    print("  %-16s: %s（共 %d 个）" % ("dependencies", p.get("dependencies"), len(p.get("dependencies", []))))
    print("  %-16s: %s" % ("optional-deps", p.get("optional-dependencies")))
    print("[project.scripts] 命令行入口")
    for k, v in p.get("scripts", {}).items():
        print("  %s -> %s" % (k, v))
    print("[tool.setuptools] 打包范围")
    print("  packages       :", data["tool"]["setuptools"]["packages"])

    # ---------- 包源码体积 ----------
    pkg = os.path.join(ROOT, "assistant34")
    src_files, src_bytes = [], 0
    for base, _dirs, files in os.walk(pkg):
        if "__pycache__" in base:
            continue
        for fn in files:
            if fn.endswith(".py"):
                fp = os.path.join(base, fn)
                src_files.append(fp)
                src_bytes += os.path.getsize(fp)
    print("\n包源码：%d 个 .py 文件，合计 %s" % (len(src_files), human(src_bytes)))

    # ---------- wheel 文件名 ----------
    wheels = sorted(f for f in os.listdir(DIST) if f.endswith(".whl")) if os.path.isdir(DIST) else []
    print("\n" + "=" * 72)
    print("② wheel 文件名五段（PEP 427 命名规则）")
    print("=" * 72)
    if not wheels:
        print("dist/ 下没有 .whl，请先执行：python -m pip wheel . --no-deps -w dist")
        return
    whl = os.path.join(DIST, wheels[0])
    stem = wheels[0][:-4]
    parts = stem.split("-")
    labels = ["发行名（- 换成 _）", "版本号", "Python 标签", "ABI 标签", "平台标签"]
    print("文件名：%s" % wheels[0])
    for lab, val in zip(labels, parts):
        print("  %-18s = %s" % (lab, val))
    if len(parts) > 5:
        print("  （还有 build 标签段：%s）" % parts[5:])
    print("文件大小：%s" % human(os.path.getsize(whl)))

    # ---------- wheel 内容 ----------
    print("\n" + "=" * 72)
    print("③ wheel 里面装了什么")
    print("=" * 72)
    z = zipfile.ZipFile(whl)
    rows = []
    for info in z.infolist():
        rows.append((info.filename, info.file_size, info.compress_size))
    rows.sort()
    print("%-58s %9s %9s" % ("文件", "原始", "压缩后"))
    total_raw = total_zip = 0
    for name, raw, comp in rows:
        total_raw += raw
        total_zip += comp
        print("%-58s %9d %9d" % (name, raw, comp))
    ratio = 100.0 * total_zip / total_raw
    print("-" * 78)
    print("共 %d 个文件 ｜ 原始合计 %d 字节 ｜ 压缩合计 %d 字节 ｜ 压缩后占 %.1f%%（省了 %.1f%%）"
          % (len(rows), total_raw, total_zip, ratio, 100.0 - ratio))

    meta_name = [n for n in z.namelist() if n.endswith("METADATA")][0]
    print("\nMETADATA 关键行（pip show 读的就是它）：")
    for ln in z.read(meta_name).decode("utf-8").splitlines():
        if ln.startswith(("Metadata-Version", "Name:", "Version:", "Summary:", "Requires-Python", "Provides-Extra", "Requires-Dist")):
            print("  " + ln)
    ep_name = [n for n in z.namelist() if n.endswith("entry_points.txt")]
    if ep_name:
        print("\nentry_points.txt（命令行入口就是它生成的）：")
        for ln in z.read(ep_name[0]).decode("utf-8").splitlines():
            if ln.strip():
                print("  " + ln)

    # ---------- 核对：wheel 里有没有包外的老模块 ----------
    names = z.namelist()
    legacy = ["day18_data.py", "day18_train.py", "day20_cluster.py", "day30_data.py", "day31_agent.py"]
    print("\n核对：包外的 10 个老模块在 wheel 里吗？")
    for m in legacy:
        print("  %-20s %s" % (m, "在" if any(n.endswith("/" + m) for n in names) else "不在"))
    print("→ wheel 里只有 assistant34 与它的 tests；老模块不在包里（所以非可编辑安装会 import 失败）")


if __name__ == "__main__":
    main()
```

```text
========================================================================
① pyproject.toml 里到底写了什么（tomllib 读取）
========================================================================
[build-system] 施工队
  requires       : ['setuptools>=68']
  build-backend  : setuptools.build_meta
[project] 身份证
  name            : shop-assistant
  version         : 2.1.0
  description     : 社区团购小助手 assistant34：路由 + 办事 + 反馈 + 标准库 HTTP 门面
  readme          : README.md
  requires-python : >=3.11
  license         : MIT
  authors         : [{'name': '编程微课'}]
  dependencies    : []（共 0 个）
  optional-deps   : {'web': ['flask>=3.0', 'fastapi>=0.110', 'uvicorn>=0.29', 'httpx>=0.27']}
[project.scripts] 命令行入口
  shop-assistant -> assistant34.__main__:main
[tool.setuptools] 打包范围
  packages       : ['assistant34', 'assistant34.tests']

包源码：16 个 .py 文件，合计 107072 字节

========================================================================
② wheel 文件名五段（PEP 427 命名规则）
========================================================================
文件名：shop_assistant-2.1.0-py3-none-any.whl
  发行名（- 换成 _）        = shop_assistant
  版本号                = 2.1.0
  Python 标签          = py3
  ABI 标签             = none
  平台标签               = any
文件大小：49196 字节

========================================================================
③ wheel 里面装了什么
========================================================================
文件                                                                原始       压缩后
assistant34/__init__.py                                         2386      1352
assistant34/__main__.py                                         2474      1298
assistant34/assistant.py                                       10115      3839
assistant34/config.py                                           7912      3135
assistant34/data.py                                             8600      2879
assistant34/feedback.py                                         7739      3254
assistant34/router.py                                           9024      3395
assistant34/server.py                                          10863      3942
assistant34/service.py                                          6566      2697
assistant34/task.py                                             3327      1722
assistant34/tests/__init__.py                                    104       103
assistant34/tests/test_config.py                                6065      2209
assistant34/tests/test_delivery.py                              4496      1924
assistant34/tests/test_http.py                                 14055      4073
assistant34/tests/test_regression.py                            3981      1810
assistant34/tests/test_service.py                               9365      3326
shop_assistant-2.1.0.dist-info/METADATA                         8512      4248
shop_assistant-2.1.0.dist-info/RECORD                           1752       987
shop_assistant-2.1.0.dist-info/WHEEL                              91        92
shop_assistant-2.1.0.dist-info/entry_points.txt                   61        53
shop_assistant-2.1.0.dist-info/top_level.txt                      12        14
------------------------------------------------------------------------------
共 21 个文件 ｜ 原始合计 117500 字节 ｜ 压缩合计 46352 字节 ｜ 压缩后占 39.4%（省了 60.6%）

METADATA 关键行（pip show 读的就是它）：
  Metadata-Version: 2.4
  Name: shop-assistant
  Version: 2.1.0
  Summary: 社区团购小助手 assistant34：路由 + 办事 + 反馈 + 标准库 HTTP 门面
  Requires-Python: >=3.11
  Provides-Extra: web
  Requires-Dist: flask>=3.0; extra == "web"
  Requires-Dist: fastapi>=0.110; extra == "web"
  Requires-Dist: uvicorn>=0.29; extra == "web"
  Requires-Dist: httpx>=0.27; extra == "web"

entry_points.txt（命令行入口就是它生成的）：
  [console_scripts]
  shop-assistant = assistant34.__main__:main

核对：包外的 10 个老模块在 wheel 里吗？
  day18_data.py        不在
  day18_train.py       不在
  day20_cluster.py     不在
  day30_data.py        不在
  day31_agent.py       不在
→ wheel 里只有 assistant34 与它的 tests；老模块不在包里（所以非可编辑安装会 import 失败）
```

**拆解这张清单：**

- wheel 共 **21 个文件**：16 个 `.py`（包源码 10 个 + `tests/` 6 个）+ 5 个 `dist-info/` 元数据文件；
- 原始合计 **117,500 字节**，逐文件压缩流合计 **46,352 字节**，wheel 文件本身 **49,196 字节**；差出来的 2,844 字节是 zip 的目录和文件头开销（第八节手算）；
- `METADATA` 就是 `pip show` 读的东西：`Name`、`Version`、`Requires-Python`、`Provides-Extra: web`；
- `entry_points.txt` 只有两行，却决定了 `shop-assistant` 命令的存在：

```text
[console_scripts]
shop-assistant = assistant34.__main__:main
```

- 最后一段核对：`day18_data.py` 等老模块**不在** wheel 里——这就是 4.4 节非可编辑安装失败的根因，白纸黑字。

### 4.6 editable vs regular：一张表记住

| 维度 | `pip install -e .`（可编辑） | `pip install .`（普通） |
|---|---|---|
| site-packages 里放什么 | 指针（`.pth` + finder，7KB 的小 wheel） | 源码副本 |
| 改源码后 | 立刻生效，不用重装 | 要重新 `pip install .` |
| 依赖包外文件（`code/` 下的老模块） | 桥接后可用 | 不可用（副本脱离了 `code/`） |
| 适用场景 | 开发、本机部署、教学 | 分发给别人装（本项目暂不可用） |

---

## 五、测试从 62 个涨到 69 个：给交付物也写测试

第 34 课的 62 个测试管的是"代码行为对不对"；本课新增的 `test_delivery.py` 管的是"**交付物之间有没有互相打架**"。

### 5.1 先把版本号升到 2.1.0（两处，一处都不能漏）

| 位置 | 原来 | 现在 | 为什么 |
|---|---|---|---|
| `assistant34/__init__.py` 的 `__version__` | `"2.0.0"` | `"2.1.0"` | 新增命令行入口 + 打包交付，属于**向后兼容地加功能** → 升"次版本" |
| `pyproject.toml` 的 `project.version` | （新增） | `"2.1.0"` | pip 看的是这里 |
| `tests/test_regression.py` 的 `test_01` 断言 | `assertEqual(__version__, "2.0.0")` | `"2.1.0"` | 老断言不改，69 个测试立刻变 68 绿 1 红 |

> 为什么不是 3.0.0？旧接口（`handle` / `ChatService` / `make_server`）一个都没删、没改签名，没有"不兼容改动"。
> 为什么不是 2.0.1？新增了 `__main__.py` 与 `[project.scripts]`，是"加功能"不是"修 bug"。第八节有完整规则表。

### 5.2 `assistant34/tests/test_delivery.py` 全文

```python
# -*- coding: utf-8 -*-
"""
test_delivery.py —— 第 35 课新增：交付测试（7 个测试）

单元测试不只测「代码算得对不对」，也可以测「交付物齐不齐、说的和做的一不一样」：
    pyproject.toml 里的版本号  ==  assistant34.__version__  （两处版本号必须一致）
    发行名 shop-assistant     !=  导入名 assistant34        （提醒：pip 名和 import 名是两回事）
    dependencies              ==  []                        （承诺零第三方依赖，就别偷偷加）
    [project.scripts] 指向的函数真的能 import、能调用
    README.md / requirements.txt 真的存在，README 里写了两条关键命令
    python -m assistant34 --version 真的能跑出 "assistant34 2.1.0"

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_delivery -v
"""
import os
import subprocess
import sys
import tomllib
import unittest
from importlib import import_module

import assistant34

# tests/test_delivery.py → 上两级就是项目根 code/（pyproject.toml 所在目录）
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PYPROJECT = os.path.join(ROOT, "pyproject.toml")


def load_pyproject():
    with open(PYPROJECT, "rb") as f:          # tomllib 只收二进制模式打开的文件
        return tomllib.load(f)


class TestDelivery(unittest.TestCase):
    """交付一致性：文件之间不能互相打架"""

    def test_01_version_matches_pyproject(self):
        """pyproject 的 version 必须等于包里 __version__（否则 pip show 和程序自报对不上）"""
        data = load_pyproject()
        self.assertEqual(data["project"]["version"], assistant34.__version__)
        self.assertEqual(assistant34.__version__, "2.1.0")

    def test_02_distribution_name_is_not_import_name(self):
        """发行名是 shop-assistant（可带连字符），导入名是 assistant34"""
        data = load_pyproject()
        self.assertEqual(data["project"]["name"], "shop-assistant")
        self.assertTrue(hasattr(assistant34, "handle"))

    def test_03_zero_runtime_dependencies(self):
        """承诺纯标准库：dependencies 必须是空列表，requires-python 写清楚"""
        p = load_pyproject()["project"]
        self.assertEqual(p["dependencies"], [])
        self.assertEqual(p["requires-python"], ">=3.11")

    def test_04_build_system_declared(self):
        """打包必须有施工队：build-system 两件套（requires + build-backend）"""
        bs = load_pyproject()["build-system"]
        self.assertEqual(bs["build-backend"], "setuptools.build_meta")
        self.assertTrue(any(r.startswith("setuptools") for r in bs["requires"]))

    def test_05_console_script_target_importable(self):
        """[project.scripts] 写的 '模块:函数' 必须真能导入、真能调用"""
        scripts = load_pyproject()["project"]["scripts"]
        self.assertEqual(scripts["shop-assistant"], "assistant34.__main__:main")
        mod_name, func_name = scripts["shop-assistant"].split(":")
        mod = import_module(mod_name)
        self.assertTrue(callable(getattr(mod, func_name)))

    def test_06_readme_and_requirements(self):
        """README 存在且写了关键命令；requirements.txt 没有任何要装的包"""
        readme_path = os.path.join(ROOT, "README.md")
        self.assertTrue(os.path.isfile(readme_path))
        with open(readme_path, encoding="utf-8") as f:
            readme = f.read()
        for key in ("pip install -e .", "python -m unittest", "python -m assistant34"):
            self.assertIn(key, readme)
        req_path = os.path.join(ROOT, "requirements.txt")
        self.assertTrue(os.path.isfile(req_path))
        with open(req_path, encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
        self.assertEqual(lines, [], "requirements.txt 应该为空依赖，实际有：%s" % lines)

    def test_07_python_dash_m_version(self):
        """python -m assistant34 --version 在项目根目录下能跑，输出 assistant34 2.1.0"""
        r = subprocess.run([sys.executable, "-m", "assistant34", "--version"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "assistant34 2.1.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

**7 个测试各守什么：**

| 测试 | 守的是什么 | 如果没人守会怎样 |
|---|---|---|
| `test_01_version_matches_pyproject` | `pyproject.version == __version__ == "2.1.0"` | `pip show` 说 2.1.0、程序自报 2.0.0，排障时对不上号（坑 4：import 不报错，静默不一致） |
| `test_02_distribution_name_is_not_import_name` | 发行名 `shop-assistant`，导入名 `assistant34` | 有人把 `import shop-assistant` 写进文档，别人一跑就 `ModuleNotFoundError`（坑 2） |
| `test_03_zero_runtime_dependencies` | `dependencies == []`、`requires-python == ">=3.11"` | 偷偷加了第三方包却没更新 README 的"零依赖"承诺 |
| `test_04_build_system_declared` | `build-system` 两件套齐全 | 换个环境 pip 不知道用什么施工队 |
| `test_05_console_script_target_importable` | `assistant34.__main__:main` 真能 import、真可调用 | 函数名拼错（坑 10：装完一敲命令 `AttributeError: ... has no attribute 'mian'`） |
| `test_06_readme_and_requirements` | README 含三条关键命令；`requirements.txt` 无任何包 | 说明书写的命令是旧的；配料表混进一个包 |
| `test_07_python_dash_m_version` | 子进程真跑 `python -m assistant34 --version` → `assistant34 2.1.0` | 入口在测试环境能 import，真跑却崩 |

**逐行小拆解：**

- `ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))`：从 `assistant34/tests/test_delivery.py` 往上退三级 → `code/`。**测试不能假设当前工作目录**，否则从别的目录跑就找不到 `pyproject.toml`。
- `with open(PYPROJECT, "rb") as f: tomllib.load(f)`：`tomllib` 是标准库（3.11+），**只收二进制模式**打开的 TOML 文件。
- `import_module(mod_name)` + `getattr(mod, func_name)`：按 entry point 字符串动态导入——`"assistant34.__main__:main".split(":")` 得到模块名和函数名。
- `subprocess.run([sys.executable, "-m", "assistant34", "--version"], cwd=ROOT, ...)`：用**当前解释器**起子进程，`cwd=ROOT` 保证找得到包；`sys.executable` 比写死 `"python"` 稳（venv 里也指向对的解释器）。

### 5.3 全量 69 个测试实跑

```text
$ python -m unittest discover -s assistant34/tests -t .
.....................................................................
----------------------------------------------------------------------
Ran 69 tests in 2.528s

OK

$ python -m unittest assistant34.tests.test_delivery -v
  test_01_version_matches_pyproject (assistant34.tests.test_delivery.TestDelivery.test_01_version_matches_pyproject)
  pyproject 的 version 必须等于包里 __version__（否则 pip show 和程序自报对不上） ... ok
  test_02_distribution_name_is_not_import_name (assistant34.tests.test_delivery.TestDelivery.test_02_distribution_name_is_not_import_name)
  发行名是 shop-assistant（可带连字符），导入名是 assistant34 ... ok
  test_03_zero_runtime_dependencies (assistant34.tests.test_delivery.TestDelivery.test_03_zero_runtime_dependencies)
  承诺纯标准库：dependencies 必须是空列表，requires-python 写清楚 ... ok
  test_04_build_system_declared (assistant34.tests.test_delivery.TestDelivery.test_04_build_system_declared)
  打包必须有施工队：build-system 两件套（requires + build-backend） ... ok
  test_05_console_script_target_importable (assistant34.tests.test_delivery.TestDelivery.test_05_console_script_target_importable)
  [project.scripts] 写的 '模块:函数' 必须真能导入、真能调用 ... ok
  test_06_readme_and_requirements (assistant34.tests.test_delivery.TestDelivery.test_06_readme_and_requirements)
  README 存在且写了关键命令；requirements.txt 没有任何要装的包 ... ok
  test_07_python_dash_m_version (assistant34.tests.test_delivery.TestDelivery.test_07_python_dash_m_version)
  python -m assistant34 --version 在项目根目录下能跑，输出 assistant34 2.1.0 ... ok
  
  ----------------------------------------------------------------------
  Ran 7 tests in 0.244s
  
  OK
```

**读法：**

- `Ran 69 tests in 2.528s / OK`：62（第 34 课）+ 7（`test_delivery`）= 69；耗时每次有零点几秒浮动（另一跑 2.530s、2.604s），正常；
- 单独跑 `test_delivery`：`Ran 7 tests in 0.244s / OK`；
- 注意 `test_07` 里起了一个子进程，所以 `test_delivery` 比纯函数的 `test_config` 慢一些——**测试耗时里也藏着"它到底测了什么"的线索**。


---

## 六、实战案例③：同一份 `ChatService`，三种 HTTP 门面同台对照

### 6.1 先问一个问题：标准库门面里，多少行是在"替框架干活"？

第 33/34 课的 `assistant34/server.py` 有 248 行，其中真正属于"我们的业务"的只有两行：`result = self.service.ask(obj["text"])` 和把结果按状态码写回去。其余都在干这些杂活：

| 杂活 | 标准库门面要自己写 | 框架里对应什么 |
|---|---|---|
| 读 `Content-Length`、判断 411、413 | `do_POST` 里 15 行 | Flask：`request.get_json()` + `MAX_CONTENT_LENGTH`；FastAPI：自动 |
| 字节 → UTF-8 → JSON，出错回 400 | 12 行 | 框架内置 |
| 路径不存在回 404、方法不对回 405 + `Allow` 头 | `do_GET` / `do_POST` / `do_PUT`… 30 多行 | 框架路由表自动处理（但**错误格式默认不是我们的契约**） |
| 把 `{"ok":...}` 编码成 UTF-8 JSON 并写响应头 | `_send_json` 12 行 | Flask：`jsonify`；FastAPI：返回 dict 自动序列化 |
| 请求体字段校验（有没有 `text`、是不是字符串） | 我们交给 `ChatService` | FastAPI：Pydantic 模型自动校验（**但默认回 422，契约不同**） |
| 自动生成接口文档 | 没有 | FastAPI：`/docs` 自带 |
| 多线程 / 并发 | `ThreadingHTTPServer` | Flask：`threaded=True`；FastAPI：ASGI 事件循环 + 线程池 |

**所以问题不是"框架好不好"，而是"你愿不愿意用 23 个第三方依赖，换掉这几百行杂活"。** 下面把两种<mark class="term-hl">框架</mark>各写一遍，再用同一批请求实测。

### 6.2 Flask 门面：`day35_flask_app.py`

Flask 是 WSGI 框架（同步、一个请求一个线程/进程处理），风格是"装饰器注册路由 + 全局 `request` 对象"。

```python
# -*- coding: utf-8 -*-
"""
day35_flask_app.py —— 第 35 课：把同一份 ChatService 挂到 Flask 门面

对照对象：assistant34/server.py（标准库 http.server 门面）。
业务逻辑一行没改，只换「门面」：
    标准库门面：自己解析 Content-Length / UTF-8 / JSON，自己写状态码与响应头
    Flask 门面：@app.post 装饰器注册路由，request.get_json() 读请求体，jsonify 出响应

需要可选依赖：pip install -r requirements-web.txt（本机实测 Flask 3.1.3）
单独运行：python day35_flask_app.py --port 8766
"""
import sys

try:
    from flask import Flask, jsonify, request
except ImportError:
    print("本脚本需要 Flask（可选依赖）：在 code/ 下执行 pip install -r requirements-web.txt")
    raise SystemExit(2)

from assistant34.config import Config
from assistant34.service import ChatService


def create_app(config=None, service=None):
    """工厂函数：给一份配置和一份服务，造出一个 Flask 应用（测试时可注入假 handler）"""
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)

    app = Flask(__name__)
    app.json.ensure_ascii = False        # 中文原样输出，不转成 \u756a\u8304
    app.config["MAX_CONTENT_LENGTH"] = cfg.max_body   # Flask 自带的请求体上限（字节）
    app.config["SHOP_CONFIG"] = cfg
    app.config["SHOP_SERVICE"] = svc

    def err(status, code, message, allow=None):
        """统一失败形状：{ok:false, code, error}，对齐标准库门面的契约"""
        resp = jsonify({"ok": False, "code": code, "error": message})
        resp.status_code = status
        if allow:
            resp.headers["Allow"] = allow
        return resp

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True, "service": cfg.service_name,
                        "requests": svc.requests, "errors": svc.error_count})

    @app.get("/api/stats")
    def stats():
        return jsonify(svc.stats())

    @app.post("/api/chat")
    def chat():
        obj = request.get_json(silent=True)     # silent=True：不是合法 JSON 时返回 None，不抛 400
        if not isinstance(obj, dict) or "text" not in obj:
            return err(400, "BAD_REQUEST", '请求体必须是 {"text": "你要说的话"}')
        result = svc.ask(obj["text"])           # 业务校验 / 异常兜底仍全部在 ChatService 里
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return jsonify(result), status

    # ---------- 框架自己的错误也要翻译成我们的契约 ----------
    @app.errorhandler(404)
    def on_404(e):
        return err(404, "NOT_FOUND", "没有这个地址：%s" % request.path)

    @app.errorhandler(405)
    def on_405(e):
        resp = err(405, "METHOD_NOT_ALLOWED", "方法不对：%s 不支持 %s" % (request.path, request.method))
        resp.headers["Allow"] = "GET, POST"
        return resp

    @app.errorhandler(413)
    def on_413(e):
        return err(413, "TOO_LARGE", "请求体超过上限 %d 字节" % cfg.max_body)

    @app.errorhandler(500)
    def on_500(e):
        return err(500, "INTERNAL", "服务器内部错误，已记录")

    return app


if __name__ == "__main__":
    port = 8766
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    create_app().run(host="127.0.0.1", port=port, debug=False)   # 生产/演示都别开 debug
```

**逐段拆解：**

1. `try: from flask import ... except ImportError:`：可选依赖没装时给一句人话提示（退出码 2），而不是丢一大段 Traceback——**这是交付脚本的基本礼貌**。
2. `def create_app(config=None, service=None):`：**工厂函数**而不是模块级 `app = Flask(__name__)`。好处：测试时可以给每个用例注入独立的 `Config`（临时日志路径、`port=0`）与独立 `ChatService`，互不污染。
3. `app.json.ensure_ascii = False`：Flask 默认把中文转成 `\u756a\u8304`（坑 6 实测）；关掉后响应体里直接是"番茄 六元 一斤"，既省字节又方便人看。
4. `app.config["MAX_CONTENT_LENGTH"] = cfg.max_body`：Flask 自带请求体上限（字节），超了抛 413——**但默认返回的是 HTML 错误页**，所以下面还要 `@app.errorhandler(413)` 翻译成 JSON 契约。
5. `@app.get("/api/health")` / `@app.get("/api/stats")`：装饰器把"网址 + 方法"绑到函数上；返回 dict 时 Flask 自动 `jsonify`。
6. `@app.post("/api/chat")`：`obj = request.get_json(silent=True)`——**`silent=True` 很关键**：不带它时，客户端没发 `Content-Type: application/json` 会直接 415（坑 5 实测），而且回的是 HTML。带 `silent=True` 后解析失败返回 `None`，我们就能按自己的契约回 400 `BAD_REQUEST`。
7. `result = svc.ask(obj["text"])`：业务校验、异常兜底、日志全部还在 `ChatService` 里；**门面只做协议转换**。
8. `status = result.pop("http_status", 200 if result["ok"] else 400)`：把服务层返回里的 `http_status` 摘出来当 HTTP 状态码（`pop` 顺便把它从响应体里删掉，因为契约里没有这个字段）。
9. `@app.errorhandler(404 / 405 / 413 / 500)`：把框架自己的错误页全部翻译成 `{ok:false, code, error}`。**不做这一步，三个门面的错误格式就对不上。**

### 6.3 FastAPI 门面：`day35_fastapi_app.py`

FastAPI 是 ASGI 框架（异步），风格是"类型注解 + Pydantic 模型"：请求体声明成一个类，框架自动校验、自动生成 `/docs` 文档。

```python
# -*- coding: utf-8 -*-
"""
day35_fastapi_app.py —— 第 35 课：把同一份 ChatService 挂到 FastAPI 门面

和 Flask 门面相比，多了两样东西：
    ① 请求体用 Pydantic 模型声明（ChatIn：text 必须是字符串）→ 自动校验、自动生成接口文档
    ② 异步服务器 ASGI（uvicorn），不是 WSGI

代价也要讲清楚：
    FastAPI 默认的错误形状是 {"detail": [...]}，状态码 422，和我们 README 里写的契约不一致。
    想对齐契约，必须自己注册 exception_handler 把 422 / 404 / 405 翻译回来。

需要可选依赖：pip install -r requirements-web.txt（本机实测 FastAPI 0.168.3 + uvicorn 0.58.0）
单独运行：python day35_fastapi_app.py --port 8767
"""
import sys

try:
    from fastapi import FastAPI, Request
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
    from starlette.exceptions import HTTPException as StarletteHTTPException
except ImportError:
    print("本脚本需要 FastAPI / uvicorn（可选依赖）：在 code/ 下执行 pip install -r requirements-web.txt")
    raise SystemExit(2)

from assistant34 import __version__
from assistant34.config import Config
from assistant34.service import ChatService


class ChatIn(BaseModel):
    """请求体模型：FastAPI 会拿它做校验，也会拿它生成 /docs 里的接口说明"""
    text: str


def create_app(config=None, service=None):
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)

    app = FastAPI(title="assistant34 · FastAPI 门面", version=__version__)
    app.state.config = cfg
    app.state.service = svc

    def err(status, code, message, allow=None):
        resp = JSONResponse(status_code=status,
                            content={"ok": False, "code": code, "error": message})
        if allow:
            resp.headers["Allow"] = allow
        return resp

    # ---------- 把框架默认错误翻译成我们的契约 ----------
    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, exc: RequestValidationError):
        # 默认会回 422 + {"detail":[...]}；这里改成 400 + BAD_REQUEST（契约优先）
        return err(400, "BAD_REQUEST", '请求体必须是 {"text": "你要说的话"}')

    @app.exception_handler(StarletteHTTPException)
    async def on_http(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return err(404, "NOT_FOUND", "没有这个地址：%s" % request.url.path)
        if exc.status_code == 405:
            allow = exc.headers.get("Allow") if exc.headers else None
            return err(405, "METHOD_NOT_ALLOWED", "方法不对：%s 不支持 %s" % (request.url.path, request.method), allow=allow)
        return err(exc.status_code, "HTTP_%d" % exc.status_code, str(exc.detail))

    @app.get("/api/health")
    def health():
        return {"ok": True, "service": cfg.service_name,
                "requests": svc.requests, "errors": svc.error_count}

    @app.get("/api/stats")
    def stats():
        return svc.stats()

    @app.post("/api/chat")
    def chat(payload: ChatIn):
        # 同步 def：FastAPI 会把它丢进线程池执行，不会堵住事件循环（ChatService.ask 是同步阻塞的）
        result = svc.ask(payload.text)
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return JSONResponse(status_code=status, content=result)

    return app


def create_raw_app(config=None, service=None):
    """对照组：不注册任何 exception_handler 的裸 FastAPI，用来看「框架默认长什么样」"""
    cfg = config if config is not None else Config()
    svc = service if service is not None else ChatService(config=cfg)
    app = FastAPI()

    @app.post("/api/chat")
    def chat(payload: ChatIn):
        result = svc.ask(payload.text)
        status = result.pop("http_status", 200 if result["ok"] else 400)
        return JSONResponse(status_code=status, content=result)

    return app


if __name__ == "__main__":
    import uvicorn
    port = 8767
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")
```

**逐段拆解：**

1. `class ChatIn(BaseModel): text: str`：用类型注解声明"请求体必须有一个字符串字段 `text`"。框架会在进函数之前校验，不合法直接拦截。
2. `def create_app(config=None, service=None):`：同样用工厂函数，测试可注入独立配置。
3. `@app.exception_handler(RequestValidationError)`：**本课最关键的一行**。Pydantic 校验失败时 FastAPI 默认回 `422` + `{"detail":[...]}`（坑 8 实测）；我们注册处理器把它改成 `400` + `{"ok":false,"code":"BAD_REQUEST","error":"请求体必须是 {\"text\": \"你要说的话\"}"}`，对齐 README 契约。
4. `@app.exception_handler(StarletteHTTPException)`：把 404 / 405 也翻译成契约（405 时把 `Allow` 头带上）。
5. `@app.get("/api/health")` 直接 `return {...}`：FastAPI 自动转 JSON，中文不会被转义（它用的是 `ensure_ascii=False` 风格）。
6. `def chat(payload: ChatIn):` 用的是**同步 `def`** 而不是 `async def`：`ChatService.ask` 是同步阻塞的（里面还会跑规则和情感模型），写成同步函数后 FastAPI 会把它丢进线程池执行，不会堵住事件循环。**如果写成 `async def` 里调阻塞代码，整个服务会被一个慢请求卡住**——这是 FastAPI 最经典的坑之一。
7. `JSONResponse(status_code=status, content=result)`：状态码可能不是 200（400/413/500 由 `http_status` 决定），所以显式构造响应。
8. `create_raw_app(...)`：**对照组**——同样逻辑但不注册任何异常处理器，专门用来展示"框架默认长什么样"。
9. `uvicorn.run(create_app(), host=..., port=..., log_level="warning")`：ASGI 服务器 uvicorn 负责跑 FastAPI 应用；`fastapi` 本身只是"应用框架"，没有服务器跑不起来（坑 9 相关：主环境里两者都没装）。

### 6.4 对照实验脚本：`day35_compare.py`

```python
# -*- coding: utf-8 -*-
"""
day35_compare.py —— 第 35 课核心实验：同一份 ChatService，三种门面同台对照

三个门面：
    标准库  assistant34.server.make_server(cfg)        （http.server，零依赖）
    Flask   day35_flask_app.create_app(cfg, svc)       （WSGI，第三方）
    FastAPI day35_fastapi_app.create_app(cfg, svc)     （ASGI + Pydantic，第三方）

做四件事：
    ① 9 条相同请求分别打三个门面：比状态码 + 比契约字段（忽略 rid / elapsed_ms 这类每次都变的）
    ② 裸 FastAPI（不注册异常处理器）对同一批请求的默认长相：422 + {"detail": [...]}
    ③ 每个门面 15 次 POST /api/chat 的耗时：min / 中位 / P95（只看数量级）
    ④ 依赖与导入成本：声明依赖闭包、venv 实际安装包数、import 耗时

运行（必须在装了 Flask / FastAPI 的隔离 venv 里）：
    .venv35\\Scripts\\python.exe day35_compare.py
结果同时写出 code/交付数据35.json，供 day35_handcalc.py 与 day35_check.py 复用。
"""
import json
import logging
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from importlib import metadata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from assistant34 import __version__
from assistant34.config import Config
from assistant34.server import make_server
from assistant34.service import ChatService

import day35_fastapi_app as FA
import day35_flask_app as FL

N_LATENCY = 25
CASES = [
    ("01 办事·查库存", "POST", "/api/chat", {"text": "番茄还有货吗？"}),
    ("02 办事·三步", "POST", "/api/chat", {"text": "我要买土豆送到乡下，一共要多少钱？还有货吗？"}),
    ("03 反馈·已知判错", "POST", "/api/chat", {"text": "包装结实，苹果一个没压坏，放心。"}),
    ("04 空消息", "POST", "/api/chat", {"text": "   "}),
    ("05 类型错 text=123", "POST", "/api/chat", {"text": 123}),
    ("06 超长 201 字", "POST", "/api/chat", {"text": "番" * 201}),
    ("07 方法错 GET", "GET", "/api/chat", None),
    ("08 路径不存在", "GET", "/nope", None),
    ("09 缺 text 键", "POST", "/api/chat", {"txt": "x"}),
]
COMPARE_KEYS = ("ok", "code", "route", "intent", "reply", "error")


def http(method, port, path, payload=None, timeout=15):
    url = "http://127.0.0.1:%d%s" % (port, path)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
            status = r.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        status = e.code
    try:
        body = json.loads(raw)
    except Exception:
        body = {"_raw": raw[:200]}
    return status, body


def cfg_for(tag, td):
    return Config(port=0, log_path=os.path.join(td, "%s_biz.log" % tag),
                  access_log=os.path.join(td, "%s_acc.log" % tag))


def start_stdlib(cfg, svc):
    httpd = make_server(cfg, service=svc)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port, lambda: httpd.shutdown()


def start_flask(app):
    from werkzeug.serving import make_server as wz_make_server
    logging.getLogger("werkzeug").setLevel(logging.ERROR)   # 关掉 Werkzeug 自己的逐条访问日志
    srv = wz_make_server("127.0.0.1", 0, app, threaded=True)
    port = srv.server_port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port, srv.shutdown


def start_fastapi(app):
    import uvicorn
    cfg = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error", access_log=False)
    server = uvicorn.Server(cfg)
    threading.Thread(target=server.run, daemon=True).start()
    t0 = time.perf_counter()
    while not server.started:
        if time.perf_counter() - t0 > 15:
            raise RuntimeError("uvicorn 启动超时")
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]

    def stop():
        server.should_exit = True
        time.sleep(0.15)
    return server, port, stop


def sig(body):
    """契约签名：只取契约字段（忽略 rid / elapsed_ms 等每次都变的值）"""
    return {k: body.get(k) for k in COMPARE_KEYS if k in body}


def closure(names):
    """声明依赖的传递闭包（不评估环境标记，只按 Requires-Dist 往下追）"""
    seen, stack = set(), list(names)
    while stack:
        n = stack.pop()
        key = n.lower().replace("_", "-")
        if key in seen:
            continue
        seen.add(key)
        try:
            reqs = metadata.requires(n) or []
        except metadata.PackageNotFoundError:
            continue
        for r in reqs:
            if "extra ==" in r or "extra==" in r:
                continue
            name = r.strip().split(";")[0]
            for ch in "<>=!~[ ":
                name = name.split(ch)[0]
            stack.append(name.strip())
    return sorted(seen)


def measure_import_ms(code):
    """新开子进程测 import 耗时（进程冷启动，排除缓存影响）"""
    t0 = time.perf_counter()
    r = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True, timeout=60)
    return round((time.perf_counter() - t0) * 1000, 1), r.returncode, (r.stdout + r.stderr).strip()[:120]


def main():
    td = tempfile.mkdtemp(prefix="day35_")
    out = {"version": __version__, "n_latency": N_LATENCY, "cases": []}

    # ---------- 起四个服务器 ----------
    cfg_std = cfg_for("std", td)
    srv_std, port_std, stop_std = start_stdlib(cfg_std, ChatService(config=cfg_std))
    cfg_fl = cfg_for("flask", td)
    app_fl = FL.create_app(cfg_fl, ChatService(config=cfg_fl))
    srv_fl, port_fl, stop_fl = start_flask(app_fl)
    cfg_fa = cfg_for("fastapi", td)
    app_fa = FA.create_app(cfg_fa, ChatService(config=cfg_fa))
    srv_fa, port_fa, stop_fa = start_fastapi(app_fa)
    cfg_raw = cfg_for("raw", td)
    app_raw = FA.create_raw_app(cfg_raw, ChatService(config=cfg_raw))
    srv_raw, port_raw, stop_raw = start_fastapi(app_raw)

    ports = {"标准库": port_std, "Flask": port_fl, "FastAPI": port_fa}
    try:
        # ---------- ① 9 条用例 × 3 门面 ----------
        exact = 0
        core_ok = 0
        status_ok = 0
        for name, method, path, payload in CASES:
            row = {"name": name, "method": method, "path": path,
                   "payload": payload if not (isinstance(payload, dict) and len(str(payload)) > 60) else "（长文本）",
                   "results": {}}
            sigs, cores, statuses = {}, {}, {}
            for fw, port in ports.items():
                status, body = http(method, port, path, payload)
                s = sig(body)
                row["results"][fw] = {"status": status, "sig": s}
                sigs[fw] = (status, s)
                statuses[fw] = status
                # 核心契约：状态码 + code + 业务字段（route/intent/reply）；不比 error 文案
                cores[fw] = (status, s.get("ok"), s.get("code"), s.get("route"), s.get("intent"), s.get("reply"))
            same_status = len(set(statuses.values())) == 1
            same_core = len(set(json.dumps(v, ensure_ascii=False, sort_keys=True) for v in cores.values())) == 1
            same = len(set(json.dumps(v, ensure_ascii=False, sort_keys=True) for v in sigs.values())) == 1
            row.update({"same_status": same_status, "same_core": same_core, "same": same})
            exact += int(same)
            core_ok += int(same_core)
            status_ok += int(same_status)
            out["cases"].append(row)

        # ---------- ② 裸 FastAPI 默认长相 ----------
        raw_rows = []
        for name, method, path, payload in [CASES[3], CASES[4], CASES[8]]:
            status, body = http(method, port_raw, path, payload)
            raw_rows.append({"case": name, "status": status,
                             "body": json.dumps(body, ensure_ascii=False)[:220]})
        out["raw_fastapi"] = raw_rows

        # ---------- ③ 延迟 ----------
        lat = {}
        for fw, port in ports.items():
            times = []
            for _ in range(N_LATENCY):
                t0 = time.perf_counter()
                status, body = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
                ms = (time.perf_counter() - t0) * 1000
                assert status == 200 and body.get("ok"), (fw, status, body)
                times.append(ms)
            times.sort()
            p95_idx = max(0, int(0.95 * len(times) + 0.999999) - 1)   # 最近秩法
            lat[fw] = {"n": len(times), "min": round(times[0], 3),
                       "median": round(statistics.median(times), 3),
                       "p95": round(times[min(p95_idx, len(times) - 1)], 3),
                       "mean": round(sum(times) / len(times), 3)}
        out["latency_ms"] = lat
    finally:
        stop_std(); stop_fl(); stop_fa(); stop_raw()

    # ---------- ④ 依赖与导入 ----------
    out["agreement"] = {"exact": exact, "core": core_ok, "status": status_ok, "total": len(CASES)}
    all_names = sorted(set(d.metadata["Name"].lower() for d in metadata.distributions()))
    out["deps"] = {
        "flask_closure": closure(["flask"]),
        "fastapi_closure": closure(["fastapi"]),
        "uvicorn_closure": closure(["uvicorn"]),
        "venv_total": len(all_names),
        "venv_non_pip": len([n for n in all_names if n != "pip"]),
        "venv_names": all_names,
    }
    out["versions"] = {p: metadata.version(p) for p in ("flask", "fastapi", "uvicorn", "httpx", "werkzeug", "pydantic")}
    out["import_ms"] = {}
    for label, code in [
        ("标准库 http.server", "import http.server, json"),
        ("assistant34.server", "import assistant34.server"),
        ("flask", "import flask"),
        ("fastapi", "import fastapi"),
        ("uvicorn", "import uvicorn"),
    ]:
        ms, rc, msg = measure_import_ms(code)
        out["import_ms"][label] = {"ms": ms, "rc": rc, "note": msg}

    with open(os.path.join(HERE, "交付数据35.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # ---------- 打印 ----------
    print("=" * 78)
    print("第 35 课对照实验：同一份 ChatService × 三种 HTTP 门面（Python %s）"
          % sys.version.split()[0])
    print("=" * 78)
    print("\n【① 9 条相同请求，三个门面结果对比】（只比契约字段，不比 rid / elapsed_ms）")
    for row in out["cases"]:
        print("\n%-18s %s %s" % (row["name"], row["method"], row["path"]))
        for fw in ("标准库", "Flask", "FastAPI"):
            r = row["results"][fw]
            s = r["sig"]
            brief = s.get("code")
            if s.get("ok") is True:
                brief += " route=%s intent=%s reply=%s" % (s.get("route"), s.get("intent"), s.get("reply"))
            elif s.get("error"):
                brief += " error=%s" % s.get("error")
            print("   %-8s %d  %s" % (fw, r["status"], brief[:96]))
        print("   三个门面一致：状态码 %s ｜ 核心契约 %s ｜ 含错误文案逐字 %s" % (
            "✓" if row["same_status"] else "✗", "✓" if row["same_core"] else "✗", "✓" if row["same"] else "✗"))
    print("\n【② 裸 FastAPI（不注册异常处理器）的默认长相】")
    for r in out["raw_fastapi"]:
        print("   %-18s → %d  %s" % (r["case"], r["status"], r["body"]))
    print("\n【③ %d 次 POST /api/chat 耗时（毫秒，本机回环，只看数量级）】" % N_LATENCY)
    for fw, v in lat.items():
        print("   %-8s n=%d  min=%.3f  中位=%.3f  P95=%.3f  平均=%.3f"
              % (fw, v["n"], v["min"], v["median"], v["p95"], v["mean"]))
    print("\n【④ 依赖与导入】")
    print("   Flask 声明依赖闭包  %d 个：%s" % (len(out["deps"]["flask_closure"]), ", ".join(out["deps"]["flask_closure"])))
    print("   FastAPI 声明依赖闭包 %d 个：%s" % (len(out["deps"]["fastapi_closure"]), ", ".join(out["deps"]["fastapi_closure"])))
    print("   venv 实际安装分布   %d 个（其中非 pip %d 个）" % (out["deps"]["venv_total"], out["deps"]["venv_non_pip"]))
    print("   版本：" + "  ".join("%s=%s" % kv for kv in out["versions"].items()))
    print("   import 耗时（含解释器冷启动）：")
    for k, v in out["import_ms"].items():
        print("      %-20s %7.1f ms" % (k, v["ms"]))
    print("\n三层一致性：状态码 %d / %d ｜ 核心契约（状态码+code+业务结果）%d / %d ｜ 含 error 文案逐字 %d / %d"
          % (status_ok, len(CASES), core_ok, len(CASES), exact, len(CASES)))
    print("已写出：交付数据35.json")


if __name__ == "__main__":
    main()
```

**拆解（四个关键设计）：**

1. **四个服务器同时起**：标准库（`make_server`）、Flask（`werkzeug.serving.make_server(..., port=0)`）、FastAPI（uvicorn 线程 + `port=0`）、裸 FastAPI。全部用端口 0 让系统挑空闲端口，**互不撞端口**；每个服务器一份独立 `Config`（日志写到临时目录）和独立 `ChatService`。
2. **9 条相同请求**：覆盖 3 条正常业务（查库存 / 三步办事 / 反馈）+ 6 条边界与错误（空消息、`text=123`、超长 201 字、GET 方法错、404、缺 `text` 键）。
3. **契约签名 `sig(body)` 只取契约字段**：`ok / code / route / intent / reply / error`。**不比较 `rid` 和 `elapsed_ms`**——`rid` 是每个服务自己的计数器，`elapsed_ms` 每次都不同，比它们永远不可能一致。
4. **三层一致性**：`same_status`（状态码一致）、`same_core`（状态码 + `ok` + `code` + `route` + `intent` + `reply` 一致，不比 `error` 文案）、`same`（连 `error` 文案都逐字一致）。**为什么要分三层？** 因为"状态码对、业务结果对、只有提示语不同"和"连状态码都错"是两种严重程度完全不同的问题，混在一起报"一致 7/9"会误导人。
5. 依赖闭包 `closure(["flask"])`：从 `importlib.metadata.requires()` 读出直接依赖，再对每个依赖递归，得到一个集合——**这就是"朋友的朋友"算法**（广度/深度优先都行，用 `seen` 集合去重）。
6. 延迟测量：每个门面连续发 25 次 `POST /api/chat {"text":"番茄还有货吗？"}`，记录每次毫秒数，输出最小 / 中位 / P95 / 平均。

### 6.5 对照实验实跑输出

> 必须在装了 Flask / FastAPI 的隔离 venv 里跑：`code\.venv35\Scripts\python.exe day35_compare.py`。主环境没装它们，跑不起来是正常的（坑 9）。

```text
==============================================================================
第 35 课对照实验：同一份 ChatService × 三种 HTTP 门面（Python 3.13.14）
==============================================================================

【① 9 条相同请求，三个门面结果对比】（只比契约字段，不比 rid / elapsed_ms）

01 办事·查库存          POST /api/chat
   标准库      200  OK route=task intent=stock_check reply=查库存(番茄)=番茄 还剩 十份
   Flask    200  OK route=task intent=stock_check reply=查库存(番茄)=番茄 还剩 十份
   FastAPI  200  OK route=task intent=stock_check reply=查库存(番茄)=番茄 还剩 十份
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

02 办事·三步           POST /api/chat
   标准库      200  OK route=task intent=cost_and_stock reply=查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下 运费 十元
   Flask    200  OK route=task intent=cost_and_stock reply=查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下 运费 十元
   FastAPI  200  OK route=task intent=cost_and_stock reply=查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下 运费 十元
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

03 反馈·已知判错         POST /api/chat
   标准库      200  OK route=feedback intent=None reply=已登记为【差评】（好评 -18.078 / 差评 -17.085）；关键词：放心 0.999 / 压坏 0.898 / 
   Flask    200  OK route=feedback intent=None reply=已登记为【差评】（好评 -18.078 / 差评 -17.085）；关键词：放心 0.999 / 压坏 0.898 / 
   FastAPI  200  OK route=feedback intent=None reply=已登记为【差评】（好评 -18.078 / 差评 -17.085）；关键词：放心 0.999 / 压坏 0.898 / 
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

04 空消息             POST /api/chat
   标准库      400  EMPTY_TEXT error=消息不能为空
   Flask    400  EMPTY_TEXT error=消息不能为空
   FastAPI  400  EMPTY_TEXT error=消息不能为空
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

05 类型错 text=123    POST /api/chat
   标准库      400  BAD_TYPE error=text 必须是字符串，收到的是 int
   Flask    400  BAD_TYPE error=text 必须是字符串，收到的是 int
   FastAPI  400  BAD_REQUEST error=请求体必须是 {"text": "你要说的话"}
   三个门面一致：状态码 ✓ ｜ 核心契约 ✗ ｜ 含错误文案逐字 ✗

06 超长 201 字        POST /api/chat
   标准库      413  TOO_LONG error=消息太长（201 字），上限 200 字
   Flask    413  TOO_LONG error=消息太长（201 字），上限 200 字
   FastAPI  413  TOO_LONG error=消息太长（201 字），上限 200 字
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

07 方法错 GET         GET /api/chat
   标准库      405  METHOD_NOT_ALLOWED error=/api/chat 请用 POST，不要用 GET
   Flask    405  METHOD_NOT_ALLOWED error=方法不对：/api/chat 不支持 GET
   FastAPI  405  METHOD_NOT_ALLOWED error=方法不对：/api/chat 不支持 GET
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✗

08 路径不存在           GET /nope
   标准库      404  NOT_FOUND error=没有这个地址：/nope
   Flask    404  NOT_FOUND error=没有这个地址：/nope
   FastAPI  404  NOT_FOUND error=没有这个地址：/nope
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

09 缺 text 键        POST /api/chat
   标准库      400  BAD_REQUEST error=请求体必须是 {"text": "你要说的话"}
   Flask    400  BAD_REQUEST error=请求体必须是 {"text": "你要说的话"}
   FastAPI  400  BAD_REQUEST error=请求体必须是 {"text": "你要说的话"}
   三个门面一致：状态码 ✓ ｜ 核心契约 ✓ ｜ 含错误文案逐字 ✓

【② 裸 FastAPI（不注册异常处理器）的默认长相】
   04 空消息             → 400  {"ok": false, "rid": "W0001", "code": "EMPTY_TEXT", "error": "消息不能为空", "elapsed_ms": 0.0}
   05 类型错 text=123    → 422  {"detail": [{"type": "string_type", "loc": ["body", "text"], "msg": "Input should be a valid string", "input": 123}]}
   09 缺 text 键        → 422  {"detail": [{"type": "missing", "loc": ["body", "text"], "msg": "Field required", "input": {"txt": "x"}}]}

【③ 25 次 POST /api/chat 耗时（毫秒，本机回环，只看数量级）】
   标准库      n=25  min=0.783  中位=0.810  P95=0.877  平均=0.816
   Flask    n=25  min=1.002  中位=1.215  P95=2.001  平均=1.470
   FastAPI  n=25  min=1.158  中位=1.225  P95=1.361  平均=1.269

【④ 依赖与导入】
   Flask 声明依赖闭包  8 个：blinker, click, flask, importlib-metadata, itsdangerous, jinja2, markupsafe, werkzeug
   FastAPI 声明依赖闭包 12 个：annotated-doc, annotated-types, anyio, exceptiongroup, fastapi, idna, opentelemetry-api, pydantic, pydantic-core, starlette, typing-extensions, typing-inspection
   venv 实际安装分布   25 个（其中非 pip 24 个）
   版本：flask=3.1.3  fastapi=0.168.3  uvicorn=0.58.0  httpx=0.29.0  werkzeug=3.1.9  pydantic=2.14.4
   import 耗时（含解释器冷启动）：
      标准库 http.server        210.7 ms
      assistant34.server     300.4 ms
      flask                  683.3 ms
      fastapi                879.2 ms
      uvicorn                510.5 ms

三层一致性：状态码 9 / 9 ｜ 核心契约（状态码+code+业务结果）8 / 9 ｜ 含 error 文案逐字 7 / 9
已写出：交付数据35.json
```

**输出逐段读：**

**① 9 条请求对比**
- 7 条三个门面完全一致：3 条正常业务（`OK` + 相同的 `route/intent/reply`）+ 4 条边界（空消息 400 `EMPTY_TEXT`、超长 413 `TOO_LONG`、404 `NOT_FOUND`、缺 `text` 400 `BAD_REQUEST`）；
- **05 `text=123` 是唯一"核心契约"不一致**：标准库和 Flask 把它交给 `ChatService` 校验 → 400 `BAD_TYPE`；FastAPI 的 Pydantic 模型在更外层就先拦下（`text: str` 不收整数）→ 我们的异常处理器把它翻译成 400 `BAD_REQUEST`。**状态码都是 400，但 `code` 不同**：框架把校验权从服务层抢走了。
- **07 `GET /api/chat`**：状态码 405、`code` 都是 `METHOD_NOT_ALLOWED`，但 `error` 文案不同——标准库写的是"`/api/chat` 请用 POST，不要用 GET"，Flask/FastAPI 用的是我们写的通用文案"方法不对：`/api/chat` 不支持 GET"。**核心契约一致，逐字不一致**。

**② 裸 FastAPI 的默认长相**
- 空消息能走到服务层 → 400 + 我们的契约（因为它通过了 Pydantic 校验）；
- `text=123` 和缺 `text` 在 Pydantic 层就被拦下 → **422** + `{"detail": [{"type": "string_type", "loc": ["body", "text"], "msg": "Input should be a valid string", "input": 123}]}`。这就是"不注册异常处理器"的真实后果：调用方按 README 去读 `code` 字段，读到的是 `undefined`。

**③ 耗时（25 次，本机回环）**

| 门面 | 最小 | 中位 | P95 | 平均 |
|---|---|---|---|---|
| 标准库 | 0.783 ms | 0.810 ms | 0.877 ms | 0.816 ms |
| Flask | 1.002 ms | 1.215 ms | 2.001 ms | 1.470 ms |
| FastAPI | 1.158 ms | 1.225 ms | 1.361 ms | 1.269 ms |

> 每次跑数字都会浮动（另一次跑标准库中位 1.959、Flask 2.886、FastAPI 1.700），**只看数量级**：三个都在 1 毫秒上下，差距 0.4 毫秒左右。这点差距远小于一次 `FeedbackAnalyzer` 初始化或一次网络往返，**不能拿它当选型理由**。

**④ 依赖与导入**

| 指标 | 标准库门面 | Flask 门面 | FastAPI 门面 |
|---|---|---|---|
| 运行时依赖（pyproject） | 0 个 | 声明闭包 8 个（含自己） | 声明闭包 12 个（含自己） |
| 对照 venv 实际安装 | — | 共 25 个分布（含 pip 与 shop-assistant 自身，非 pip 24 个） | 同左（两个框架装同一个 venv） |
| `import` 耗时（含解释器冷启动） | `http.server` 210.7 ms；`assistant34.server` 300.4 ms | `flask` 683.3 ms | `fastapi` 879.2 ms；`uvicorn` 510.5 ms |

> 闭包是按 `Requires-Dist` 机械往下追，**不评估环境标记**（比如 `importlib-metadata` 只在旧 Python 才需要、`exceptiongroup` 只在 3.11 前需要），所以是"上限"；venv 里实际装的是其中真正用得上的部分，再加上对照脚本自己用的 `httpx` 一家。

**三层一致性汇总：状态码 9/9 ｜ 核心契约 8/9 ｜ 含 error 文案逐字 7/9。**

### 6.6 三种写法逐项对照表（贴在显示器边上）

| 维度 | 标准库 `http.server` | Flask 3.1.3 | FastAPI 0.168.3 |
|---|---|---|---|
| 安装 | 不用装 | `pip install flask` | `pip install fastapi uvicorn` |
| 注册路由 | 重写 `do_GET` / `do_POST` 里 `if path == ...` | `@app.get("/api/health")` / `@app.post("/api/chat")` | 同左（装饰器） |
| 读 JSON 请求体 | 自己读 `Content-Length` → `rfile.read` → `decode` → `json.loads` | `request.get_json(silent=True)` | `def chat(payload: ChatIn)` 框架自动解析 |
| 请求体校验 | 交给 `ChatService`（自己写 if） | 交给 `ChatService` | Pydantic 模型先校验（**422，需翻译**） |
| 成功响应 | `_send_json(200, obj)` 自己写头 | `return jsonify(obj), status` | `return JSONResponse(...)` 或直接 `return dict` |
| 404 / 405 | 自己 `if/elif` 写 | 路由自动，但需 `@app.errorhandler` 改格式 | 路由自动，但需 `@app.exception_handler` 改格式 |
| 中文转义 | `json.dumps(ensure_ascii=False)` | 要设 `app.json.ensure_ascii = False` | 默认不转义 |
| 请求体大小上限 | 自己比 `max_body`（字节） | `MAX_CONTENT_LENGTH` + 413 handler | 需中间件或自己判断 |
| 启动 | `make_server(cfg).serve_forever()` | `app.run()` 或 `werkzeug.serving.make_server` | `uvicorn.run(app)` |
| 自动接口文档 | 无 | 无（需插件） | `/docs`、`/redoc` 自带 |
| 并发模型 | `ThreadingHTTPServer` 每请求一线程 | WSGI，`threaded=True` | ASGI 事件循环；同步 `def` 走线程池 |
| 第三方依赖 | **0** | 闭包 8 | 闭包 12（+ uvicorn） |
| 冷启动 import | 210.7 ms（基线） | 683.3 ms | 879.2 ms |
| 9 条请求核心契约 | 9/9（基准） | 9/9 | 8/9（`text=123` 被模型层拦成 `BAD_REQUEST`） |
| 本课结论 | **交付首选**：零依赖、完全可控 | 生态大、上手快；记得翻译 404/405/413 与中文转义 | 类型校验 + 文档省事；记得翻译 422，同步函数别写 `async def` |

### 6.7 怎么选：决策表（不是"谁更高级"）

| 你的情况 | 建议 | 理由 |
|---|---|---|
| 学习 HTTP 原理 / 内网小工具 / 要给对方一个"零依赖就能跑"的包 | **标准库 `http.server`** | 0 依赖、代码全在自己手里；代价是 200 多行门面代码自己维护 |
| 团队协作、要模板、要登录/表单/静态文件等成熟生态 | **Flask** | 文档多、招人容易；依赖闭包 8 个，可接受 |
| 接口要给前端联调、需要自动文档、请求体字段多且要类型校验 | **FastAPI** | `/docs` 自动生成、Pydantic 校验省心；代价是依赖 12+ 且要处理 422 契约差异 |
| 本项目的 v2.1.0 交付 | **保持标准库门面为主，Flask/FastAPI 只作可选对照** | `pyproject.dependencies = []` 是卖点；对照脚本放 `requirements-web.txt`，不装不影响主程序与 69 个测试 |

**一句话：框架卖的是"省事"，不是"更快"；你付的是"依赖 + 契约翻译"。** 本项目 9 条请求的实测里，三个门面耗时都在 1 毫秒上下，真正拉开差距的是依赖数（0 vs 8 vs 12）、冷启动（210 vs 683 vs 879 毫秒）和"要不要写异常处理器把错误格式掰回来"。


---

## 七、原理拆解：框架到底替你做了什么，又偷偷改了什么

### 7.1 一张图看懂请求从进门到出门

```text
客户端（curl / 浏览器 / 测试脚本）
   │  POST /api/chat   body: {"text": "番茄还有货吗？"}
   ▼
┌─────────────── 门面层（三选一）───────────────┐
│ 标准库：do_POST → 读长度 → 解码 → json.loads  │
│ Flask ：路由表 → request.get_json(silent=True)│
│ FastAPI：路由表 → Pydantic 校验 → ChatIn 对象 │
└───────────────────────┬───────────────────────┘
                        ▼  调同一行：svc.ask(text)
              ┌──────────────────────┐
              │  ChatService.ask()   │  校验类型/空/长度 → handle() → 记账 → 日志
              └──────────┬───────────┘
                         ▼  {"ok": true, "code": "OK", ...}
┌─────────────── 门面层再接手 ──────────────────┐
│ 取 http_status 当状态码 → 序列化 JSON → 写响应  │
│ 出错时：框架自己的 404/405/413/422 要翻译成契约 │
└───────────────────────┬───────────────────────┘
                        ▼
客户端收到：200 + {"ok": true, "rid": "W0001", ...}
```

**关键认知：业务只有一份，门面可以换；但门面的"默认错误格式"不是你的契约，必须手动对齐。**

### 7.2 WSGI / ASGI 一句话

- **WSGI**（Web Server Gateway Interface）：Python 早期定的"服务器 ↔ 框架"插座标准。Flask、Django 都插这个插座。它是同步的：一个请求占一个线程/进程，直到返回。
- **ASGI**（Asynchronous Server Gateway Interface）：支持异步（`async/await`）的新插座标准。FastAPI 插这个插座，由 uvicorn 这类 ASGI 服务器来跑。
- 对你写业务代码的影响：Flask 里你写普通函数；FastAPI 里你可以写 `async def`，但**如果里面调用的是同步阻塞代码（我们的 `ChatService.ask` 就是），应该写普通 `def`**，让框架丢线程池——否则一个慢请求会把整个事件循环卡住，后面所有请求排队。

### 7.3 为什么 FastAPI 的 422 会"破坏契约"

| 层 | 谁在检查 | 检查什么 | 不合法时回什么 |
|---|---|---|---|
| 门面层 | Flask / 标准库：不检查，交给服务层 | — | — |
| 门面层 | FastAPI + Pydantic | `text` 在不在、是不是字符串 | 默认 `422` + `{"detail":[...]}` |
| 服务层 | `ChatService.ask` | 类型、空、长度 | `400 BAD_TYPE` / `400 EMPTY_TEXT` / `413 TOO_LONG`，契约 6 字段 |

**同一个 `text=123`，两个框架给出两种 `code`**：标准库/Flask 是 `BAD_TYPE`，FastAPI 是 `BAD_REQUEST`。要让三个门面核心契约完全一致，有两条路：

1. 注册 `RequestValidationError` 处理器，把 422 翻译成 400 `BAD_REQUEST`（本课做法，保留 Pydantic 的自动校验与 `/docs`）；
2. 干脆不用 Pydantic 模型，改成 `payload: dict = Body(...)`，把校验权全部交还 `ChatService`（`code` 会变回 `BAD_TYPE`，但丢掉了类型校验和文档里的字段说明）。

**没有"标准答案"，只有"契约优先"：README 第 6 节怎么写，三个门面就都得怎么回。** 这也是为什么交付里要有"接口契约"这一节——它是三个门面共同的裁判。

### 7.4 为什么"空的依赖表"反而更难做到

写框架容易，不写框架难：标准库门面要自己处理 `Content-Length` 缺失（411）、非 UTF-8（400）、JSON 语法错（400）、请求体过大（413）、方法不对（405 + `Allow`）、未捕获异常（500 且不能泄露堆栈）。第 33 课花了 55 项自检才把这些边界钉死。**交付时"零依赖"意味着这些边界全部由你负责**——这也是为什么本课要保留 69 个测试，包括真起服务器发 HTTP 请求的 24 个。

---

## 八、手算：交付里的每个数字都自己算一遍

> 学员数学偏弱，这一节把每个算式摊开写。脚本 `day35_handcalc.py` 的实跑输出附在最后，你可以对照着看。

### 8.1 语义化版本：`2.1.0` 三个数字各管什么

把 `2.1.0` 拆成三段：**主版本.次版本.修订号**（Major.Minor.Patch）。

| 改哪一位 | 什么时候改 | 例子 | 为什么 |
|---|---|---|---|
| 主版本 MAJOR（第一位） | **不兼容**的改动：删了函数、改了参数、行为变了 | 暂无（2.0.0 是第 34 课包化） | 别人升级要改代码，必须大声提醒 |
| 次版本 MINOR（第二位） | **向后兼容地新增功能** | `2.0.0 → 2.1.0`（本课：加 `__main__`、加打包） | 旧用法照常跑，新功能白送 |
| 修订号 PATCH（第三位） | 只修 bug，行为不变 | 假设 `2.0.0 → 2.0.1` | 升了没风险，闭眼升 |

判断口诀：**先问"旧代码会不会坏"**——会坏 → 第一位 +1，后面归零；不会坏但加了新东西 → 第二位 +1，第三位归零；只修 bug → 第三位 +1。

本课为什么是 `2.1.0`：`handle` / `ChatService` / `make_server` 签名一个没动（旧代码不会坏），但多了命令行入口与可安装配置（加了功能）→ 第二位 0 变 1，第三位归 0。

### 8.2 wheel 文件名五段：`shop_assistant-2.1.0-py3-none-any.whl`

按连字符 `-` 切成五段：

| 第几段 | 值 | 含义 | 记忆点 |
|---|---|---|---|
| 1 | `shop_assistant` | 发行名（**连字符换成下划线**） | `shop-assistant` 里的 `-` 在文件名里不合法，换成 `_` |
| 2 | `2.1.0` | 版本号 | 与 `pyproject` / `__version__` 三处一致 |
| 3 | `py3` | Python 标签：任意 Python 3 | `py3` = Python 3.x 都能装 |
| 4 | `none` | ABI 标签：不依赖 C 扩展二进制接口 | 纯 Python 代码没有编译产物 |
| 5 | `any` | 平台标签：任何操作系统 | 纯 Python 跨平台 |

**`py3-none-any` 三个词连起来 = 纯 Python 包**。如果包里含 C 扩展（比如 numpy 的某些版本），会出现 `cp313-cp313-win_amd64` 这种段：`cp313` = CPython 3.13，`win_amd64` = 64 位 Windows。

### 8.3 压缩率：117,500 → 46,352 → 49,196，两个口径别混

已知（`day35_read_pyproject.py` 实测）：wheel 里 21 个文件原始合计 **117,500 字节**；各文件压缩流合计 **46,352 字节**；wheel 文件本身 **49,196 字节**。

- 口径一（按压缩流）：`46,352 ÷ 117,500 = 0.39449… ≈ 39.4%`，省了 `100% − 39.4% = 60.6%`；
- 口径二（按整包文件）：`49,196 ÷ 117,500 = 0.41869… ≈ 41.9%`，省了 `58.1%`；
- 差额：`49,196 − 46,352 = 2,844 字节`，占整包 `2,844 ÷ 49,196 = 0.05781… ≈ 5.8%`——这是 zip 的中央目录（记录每个文件在哪）和文件头的开销。

**为什么要讲两个口径？** 因为"压缩率 39.4% 还是 41.9%"取决于你比的是"压缩流"还是"最终文件"，**报数字前先说口径**。以后看别人说"压缩率 50%"，先问一句：按哪个算的？

### 8.4 依赖账：0 vs 8 vs 12 vs 25

- 本项目 `dependencies = []` → 运行时第三方依赖 **0 个**；
- Flask 声明依赖闭包 **8 个**（含 flask 自己）：`blinker, click, flask, importlib-metadata, itsdangerous, jinja2, markupsafe, werkzeug` → 真正要额外装 **8 − 1 = 7 个**；
- FastAPI 声明依赖闭包 **12 个**（含 fastapi 自己）→ 额外 **11 个**；
- 对照 venv 实际安装 **25 个分布**：`25 − 1（pip）− 1（shop-assistant 自己）= 23 个第三方`。

**"闭包"怎么算？** 像问"你请客要带多少人"：你请了 Flask（1 人），Flask 说"我要带 click 和 Jinja2"（+2），click 又说"我可能要带 colorama"（+1）……一直问下去，直到没人再带新人，把重复的人去掉，就是闭包。脚本里用 `seen` 集合做"点名册"，问过的不再问。

**为什么说 8 和 12 是"上限"？** 因为有些依赖带条件（`importlib-metadata; python_version < "3.10"`），Python 3.13 上根本不需要。机械追 `Requires-Dist` 会把它们也算进去——**报数时说明"未评估环境标记"才是诚实**。

### 8.5 启动成本：`import` 耗时怎么比

基线：`import http.server, json` = **210.7 ms**（包含解释器冷启动的固定开销）。其他都减掉这个基线看"额外开销"：

| 导入 | 总耗时 | 额外（减基线） | 倍数（总 ÷ 基线） |
|---|---|---|---|
| 标准库 `http.server` | 210.7 ms | 0.0 ms | 1.00× |
| `assistant34.server` | 300.4 ms | 300.4 − 210.7 = **89.7 ms** | 300.4 ÷ 210.7 = **1.43×** |
| `flask` | 683.3 ms | 683.3 − 210.7 = **472.6 ms** | 683.3 ÷ 210.7 = **3.24×** |
| `fastapi` | 879.2 ms | 879.2 − 210.7 = **668.5 ms** | 879.2 ÷ 210.7 = **4.17×** |
| `uvicorn` | 510.5 ms | 510.5 − 210.7 = **299.8 ms** | 510.5 ÷ 210.7 = **2.42×** |

读法：`assistant34.server` 比纯标准库多 90 毫秒，因为它会连带导入 `handle` 那一串模块（含情感模型相关代码）；Flask 额外 0.47 秒、FastAPI 额外 0.67 秒。对一个"启动一次、常驻运行"的服务不算事；对"每次请求都新起一个进程"的短命脚本，这笔账就要算。

### 8.6 请求耗时：中位数、P95 与倍数

25 次 `POST /api/chat` 的结果（毫秒）：

- 标准库：最小 0.783，中位 **0.810**，P95 0.877，平均 0.816；
- Flask：最小 1.002，中位 **1.215**，P95 2.001，平均 1.470；
- FastAPI：最小 1.158，中位 **1.225**，P95 1.361，平均 1.269。

**中位数怎么找？** 25 个数从小到大排好，正中间是第 `(25 + 1) ÷ 2 = 13` 个。它不怕"一个特别慢的请求把平均拉高"。

**P95 怎么找？** "95% 的请求比它快"。25 个数的位置 = `25 × 0.95 = 23.75`，向上取整 → 第 **24** 个（也就是第二慢的那个）。样本只有 25 个时 P95 接近最大值，所以它抖动大，只看量级。

**倍数**：`1.215 ÷ 0.810 = 1.50×`；`1.225 ÷ 0.810 = 1.51×`；三者最大差 `1.225 − 0.810 = 0.415 毫秒`。

**结论要克制**：差 0.4 毫秒，而一次 `FeedbackAnalyzer` 初始化要训练朴素贝叶斯 + 聚类（几百毫秒级），一次跨网络请求要几十毫秒。**拿 0.4 毫秒论证"FastAPI 更快"或"标准库更慢"都是耍流氓**；而且耗时每次跑都会浮动（另一次跑三个门面中位是 1.959 / 2.886 / 1.700）。

### 8.7 连乘概率：README 8 条命令与 69 个测试

**问题一：README 里有 8 条可复制命令，假设你每条一次就抄对/跑通的概率是 95%，8 条全部顺利的概率是多少？**

一步步算：

- 2 条：`0.95 × 0.95 = 0.9025`
- 4 条：`0.9025 × 0.9025 = 0.81450625`
- 8 条：`0.81450625 × 0.81450625 = 0.663420… ≈ 0.6634`（66.3%）

如果每条 99% 可靠：`0.99^2 = 0.9801`，`0.99^4 = 0.96059601`，`0.99^8 = 0.922744… ≈ 0.9227`（92.3%）。

**所以 README 的代码块要能直接复制**：命令越长、越多，手打越容易错；把 `python -m unittest discover -s assistant34/tests -t .` 写成可复制的一行，比写十句解释有用。

**问题二：69 个测试，假设每个测试有 99% 概率通过，全部通过的概率？**

`0.99^69`：先算 `69 × ln(0.99) ≈ 69 × (−0.0100503) ≈ −0.69347`，`e^(−0.69347) ≈ 0.4998` → **约 50%**。

- 每个 99.9% 可靠：`0.999^69 ≈ 0.9333`（93.3%）；
- 每个只有 95% 可靠：`0.95^69 ≈ 0.0290`（2.9%）。

**读法**：测试越多，"单个测试的稳定性"越重要；反过来，**69 个测试全绿本身就是一条很强的信号**——如果系统真的坏了，很难让 69 个都碰巧通过。这也是为什么"61/62 = 98.39% 也算失败"（第 34 课）：测试只认全绿，不认"差不多"。

### 8.8 对照矩阵：9 条请求 × 3 个门面 = 27 格

- 状态码一致：9 条请求 × 3 门面全部一致 → `27 / 27 = 100.0%`；
- 核心契约一致：8 条请求全同 → `8 × 3 = 24 格`对 → `24 / 27 = 0.8888… ≈ 88.9%`（按请求算 `8/9 ≈ 88.9%`）；
- 含 error 文案逐字一致：7 条请求全同 → `7 × 3 = 21 格`对 → `21 / 27 = 0.7777… ≈ 77.8%`（按请求算 `7/9 ≈ 77.8%`）。

**两个口径为什么结果一样？** 因为每个请求要么三个门面全同、要么不全同，按"格"和按"请求"算比例是一样的；但报数时说清"27 格里对 24 格"比只说"8/9"更直观。

### 8.9 手算脚本与实跑输出

```python
# -*- coding: utf-8 -*-
"""
day35_handcalc.py —— 第 35 课手算：交付里的每一个数字都自己算一遍

八段：
    ① 语义化版本 2.1.0：主.次.修 各管什么，为什么这次升「次」
    ② wheel 文件名五段 + 发行名里的连字符变成下划线
    ③ 体积与压缩率：117,500 → 46,352（压缩流）→ 49,196（整包文件）
    ④ 依赖账：运行时 0 个 vs Flask 8 / FastAPI 12 / venv 实际 24 个（非 pip）
    ⑤ 启动成本：import 耗时 = 解释器基线 + 框架额外开销
    ⑥ 请求耗时：中位数、P95、倍数（只看数量级）
    ⑦ README 命令可靠性：0.95^n 与 0.99^n
    ⑧ 测试与对照矩阵：69 个测试、9×3=27 格一致性

运行（在 code/ 目录下）：python day35_handcalc.py
"""
import json
import os
import re
import zipfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "交付数据35.json"), encoding="utf-8"))


def line(ch="-"):
    print(ch * 74)


def pct(a, b):
    return 100.0 * a / b


print("=" * 74)
print("① 语义化版本（SemVer）：2.1.0 读作 主版本.次版本.修订号")
print("=" * 74)
ver = "2.1.0"
major, minor, patch = [int(x) for x in ver.split(".")]
print("  %s → 主版本=%d  次版本=%d  修订号=%d" % (ver, major, minor, patch))
print("  规则表：")
print("    改哪一位        什么时候改                 例子（本项目）")
print("    主版本 MAJOR    不兼容的改动（删/改旧行为） 暂无（2.0.0 是第 34 课包化）")
print("    次版本 MINOR    向后兼容地新增功能          2.0.0 → 2.1.0（新增命令行入口 + 可安装）")
print("    修订号 PATCH    只修 bug、行为不变          2.0.0 → 2.0.1（假设只修错别字）")
print("  为什么不是 3.0.0？旧接口（handle / ChatService / make_server）一个都没删、没改签名。")
print("  为什么不是 2.0.1？新增了 __main__.py 与 [project.scripts]，属于「加功能」。")

line("=")
print("② wheel 文件名：shop_assistant-2.1.0-py3-none-any.whl")
line("=")
stem = "shop_assistant-2.1.0-py3-none-any"
dist, v, pytag, abitag, plat = stem.split("-")
print("  发行名段  %-16s ← pyproject 里写的是 shop-assistant，连字符在文件名里换成下划线" % dist)
print("  版本段    %-16s ← 与 pyproject / __version__ 三处一致（有测试守着）" % v)
print("  Python 段 %-16s ← py3 = 任意 Python 3" % pytag)
print("  ABI 段    %-16s ← none = 不依赖 C 扩展的二进制接口" % abitag)
print("  平台段    %-16s ← any = 任何操作系统都能装（纯 Python 源码）" % plat)
print("  纯 Python 包的标志：py3-none-any。如果含 C 扩展，会出现 cp313-cp313-win_amd64 这种段。")

line("=")
print("③ 体积与压缩率（数字取自 dist/ 里的 wheel 与包源码）")
line("=")
whl = [f for f in os.listdir(os.path.join(HERE, "dist")) if f.endswith(".whl")][0]
whl_path = os.path.join(HERE, "dist", whl)
z = zipfile.ZipFile(whl_path)
raw = sum(i.file_size for i in z.infolist())
streams = sum(i.compress_size for i in z.infolist())
file_size = os.path.getsize(whl_path)
overhead = file_size - streams
print("  wheel 内 %d 个文件，原始合计        %7d 字节" % (len(z.infolist()), raw))
print("  各文件压缩流合计                    %7d 字节  → 占原始 %.1f%%（省 %.1f%%）" % (streams, pct(streams, raw), 100 - pct(streams, raw)))
print("  wheel 文件本身大小                  %7d 字节  → 占原始 %.1f%%（省 %.1f%%）" % (file_size, pct(file_size, raw), 100 - pct(file_size, raw)))
print("  多出来的 %d 字节 = zip 中央目录 + 文件头等打包开销（占整包 %.1f%%）" % (overhead, pct(overhead, file_size)))
print("  算压缩率要看口径：按压缩流是 %.1f%%，按整包文件是 %.1f%%。" % (pct(streams, raw), pct(file_size, raw)))

line("=")
print("④ 依赖账：0 个 vs 一堆")
line("=")
deps = DATA["deps"]
fl = deps["flask_closure"]
fa = deps["fastapi_closure"]
print("  本项目运行时依赖（pyproject.dependencies）  0 个")
print("  Flask 声明依赖闭包                         %d 个（含 flask 自己 → 真正要额外装 %d 个）" % (len(fl), len(fl) - 1))
print("    闭包名单：%s" % ", ".join(fl))
print("  FastAPI 声明依赖闭包                       %d 个（含 fastapi 自己 → 真正要额外装 %d 个）" % (len(fa), len(fa) - 1))
print("    闭包名单：%s" % ", ".join(fa))
print("  对照实验 venv 实际安装分布                 %d 个（含 pip；非 pip %d 个；再去掉 shop-assistant 自身 = 第三方 %d 个）"
      % (deps["venv_total"], deps["venv_non_pip"], deps["venv_non_pip"] - 1))
print("  数量对比：本项目运行时 0 个；Flask 闭包 %d 个；FastAPI 闭包 %d 个（0 做除数没意义，直接比个数）。" % (len(fl), len(fa)))
print("  注：闭包按 Requires-Dist 机械往下追，不评估环境标记（如 importlib-metadata 只在旧 Python 才需要），")
print("      所以是「上限」；venv 实际 24 个非 pip 包 = 声明闭包里实际用到的那部分 + httpx 一家（对照脚本自己用）。")

line("=")
print("⑤ 启动成本：import 耗时（新进程，含解释器冷启动，毫秒）")
line("=")
imp = DATA["import_ms"]
base = imp["标准库 http.server"]["ms"]
print("  %-22s %8s %10s %8s" % ("导入", "耗时", "比基线多", "倍数"))
for k, v in imp.items():
    extra = v["ms"] - base
    ratio = v["ms"] / base
    print("  %-22s %8.1f %10.1f %7.2f×" % (k, v["ms"], extra, ratio))
print("  读法：标准库 http.server %.1fms 约等于「解释器冷启动 + 少量标准库」的基线；" % base)
print("        Flask 额外 %.1fms、FastAPI 额外 %.1fms。对一个每天启动一次的服务不算事，"
      % (imp["flask"]["ms"] - base, imp["fastapi"]["ms"] - base))
print("        对「每次请求都起一个新进程」的短命脚本就要算账。")

line("=")
print("⑥ 请求耗时：%d 次 POST /api/chat（毫秒，本机回环）" % DATA["n_latency"])
line("=")
lat = DATA["latency_ms"]
std_med = lat["标准库"]["median"]
print("  %-8s %8s %8s %8s %8s" % ("门面", "最小", "中位", "P95", "中位/标准库"))
for fw in ("标准库", "Flask", "FastAPI"):
    v = lat[fw]
    print("  %-8s %8.3f %8.3f %8.3f %7.2f×" % (fw, v["min"], v["median"], v["p95"], v["median"] / std_med))
print("  读法：三个门面中位在 %.1f~%.1f 毫秒之间（本机回环、业务是规则+小模型），最大差 %.2f 毫秒。"
      % (min(lat[f]["median"] for f in lat), max(lat[f]["median"] for f in lat),
         max(lat[f]["median"] for f in lat) - min(lat[f]["median"] for f in lat)))
print("        这点差距远小于一次 FeedbackAnalyzer 初始化或一次网络往返；选型别拿这零点几毫秒当理由。")
print("        耗时每次跑都会浮动，只把它当数量级看。")

line("=")
print("⑦ README 里的命令可靠性：一条命令抄错，整条链就断")
line("=")
readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
cmds = []
for block in re.findall(r"```bash\n(.*?)```", readme, flags=re.S):
    for ln in block.splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            cmds.append(s)
n = len(cmds)
print("  README 里 bash 代码块的可复制命令共 %d 条：" % n)
for i, c in enumerate(cmds, 1):
    print("    %2d. %s" % (i, c[:70]))
for p in (0.95, 0.99):
    v = p ** n
    print("  每条命令一次就抄对/跑通的概率 %.2f → 全部 %d 条都顺的概率 %.2f^%d = %.4f（约 %.1f%%）" % (p, n, p, n, v, 100 * v))
print("  结论：命令越多、越长，越应该做成可复制的固定片段（README 的代码块就是给复制用的）。")

line("=")
print("⑧ 测试与对照矩阵")
line("=")
tests_old, tests_new = 62, 69
print("  测试数：第 34 课 %d → 第 35 课 %d（+%d，+%.1f%%），新增的 %d 个全在 test_delivery.py"
      % (tests_old, tests_new, tests_new - tests_old, 100.0 * (tests_new - tests_old) / tests_old, tests_new - tests_old))
for p in (0.99, 0.999, 0.95):
    print("  单个测试可靠 %.3f → 全部 %d 个都绿的假设概率 %.3f^%d = %.4f" % (p, tests_new, p, tests_new, p ** tests_new))
ag = DATA["agreement"]
total = ag["total"]
cells = total * 3
print("  对照矩阵：%d 条请求 × 3 个门面 = %d 格" % (total, cells))
for label, key in (("状态码一致", "status"), ("核心契约一致（状态码+code+业务结果）", "core"), ("连 error 文案也逐字一致", "exact")):
    k = ag[key]
    print("  %-32s %d / %d ≈ %5.1f%%（3 个门面全同的请求有 %d 条 → %d 格里对 %d 格）"
          % (label, k, total, 100.0 * k / total, k, cells, k * 3))
print("  不一致的格：核心契约 1 条（05 text=123：FastAPI 模型校验先拦 → BAD_REQUEST，标准库/Flask → BAD_TYPE）")
print("              逐字文案 2 条（再多 07 GET：405 的提示语是门面自己写的）")
```

```text
==========================================================================
① 语义化版本（SemVer）：2.1.0 读作 主版本.次版本.修订号
==========================================================================
  2.1.0 → 主版本=2  次版本=1  修订号=0
  规则表：
    改哪一位        什么时候改                 例子（本项目）
    主版本 MAJOR    不兼容的改动（删/改旧行为） 暂无（2.0.0 是第 34 课包化）
    次版本 MINOR    向后兼容地新增功能          2.0.0 → 2.1.0（新增命令行入口 + 可安装）
    修订号 PATCH    只修 bug、行为不变          2.0.0 → 2.0.1（假设只修错别字）
  为什么不是 3.0.0？旧接口（handle / ChatService / make_server）一个都没删、没改签名。
  为什么不是 2.0.1？新增了 __main__.py 与 [project.scripts]，属于「加功能」。
==========================================================================
② wheel 文件名：shop_assistant-2.1.0-py3-none-any.whl
==========================================================================
  发行名段  shop_assistant   ← pyproject 里写的是 shop-assistant，连字符在文件名里换成下划线
  版本段    2.1.0            ← 与 pyproject / __version__ 三处一致（有测试守着）
  Python 段 py3              ← py3 = 任意 Python 3
  ABI 段    none             ← none = 不依赖 C 扩展的二进制接口
  平台段    any              ← any = 任何操作系统都能装（纯 Python 源码）
  纯 Python 包的标志：py3-none-any。如果含 C 扩展，会出现 cp313-cp313-win_amd64 这种段。
==========================================================================
③ 体积与压缩率（数字取自 dist/ 里的 wheel 与包源码）
==========================================================================
  wheel 内 21 个文件，原始合计         117500 字节
  各文件压缩流合计                      46352 字节  → 占原始 39.4%（省 60.6%）
  wheel 文件本身大小                    49196 字节  → 占原始 41.9%（省 58.1%）
  多出来的 2844 字节 = zip 中央目录 + 文件头等打包开销（占整包 5.8%）
  算压缩率要看口径：按压缩流是 39.4%，按整包文件是 41.9%。
==========================================================================
④ 依赖账：0 个 vs 一堆
==========================================================================
  本项目运行时依赖（pyproject.dependencies）  0 个
  Flask 声明依赖闭包                         8 个（含 flask 自己 → 真正要额外装 7 个）
    闭包名单：blinker, click, flask, importlib-metadata, itsdangerous, jinja2, markupsafe, werkzeug
  FastAPI 声明依赖闭包                       12 个（含 fastapi 自己 → 真正要额外装 11 个）
    闭包名单：annotated-doc, annotated-types, anyio, exceptiongroup, fastapi, idna, opentelemetry-api, pydantic, pydantic-core, starlette, typing-extensions, typing-inspection
  对照实验 venv 实际安装分布                 25 个（含 pip；非 pip 24 个；再去掉 shop-assistant 自身 = 第三方 23 个）
  数量对比：本项目运行时 0 个；Flask 闭包 8 个；FastAPI 闭包 12 个（0 做除数没意义，直接比个数）。
  注：闭包按 Requires-Dist 机械往下追，不评估环境标记（如 importlib-metadata 只在旧 Python 才需要），
      所以是「上限」；venv 实际 24 个非 pip 包 = 声明闭包里实际用到的那部分 + httpx 一家（对照脚本自己用）。
==========================================================================
⑤ 启动成本：import 耗时（新进程，含解释器冷启动，毫秒）
==========================================================================
  导入                           耗时       比基线多       倍数
  标准库 http.server           210.7        0.0    1.00×
  assistant34.server        300.4       89.7    1.43×
  flask                     683.3      472.6    3.24×
  fastapi                   879.2      668.5    4.17×
  uvicorn                   510.5      299.8    2.42×
  读法：标准库 http.server 210.7ms 约等于「解释器冷启动 + 少量标准库」的基线；
        Flask 额外 472.6ms、FastAPI 额外 668.5ms。对一个每天启动一次的服务不算事，
        对「每次请求都起一个新进程」的短命脚本就要算账。
==========================================================================
⑥ 请求耗时：25 次 POST /api/chat（毫秒，本机回环）
==========================================================================
  门面             最小       中位      P95   中位/标准库
  标准库         0.783    0.810    0.877    1.00×
  Flask       1.002    1.215    2.001    1.50×
  FastAPI     1.158    1.225    1.361    1.51×
  读法：三个门面中位在 0.8~1.2 毫秒之间（本机回环、业务是规则+小模型），最大差 0.42 毫秒。
        这点差距远小于一次 FeedbackAnalyzer 初始化或一次网络往返；选型别拿这零点几毫秒当理由。
        耗时每次跑都会浮动，只把它当数量级看。
==========================================================================
⑦ README 里的命令可靠性：一条命令抄错，整条链就断
==========================================================================
  README 里 bash 代码块的可复制命令共 8 条：
     1. python -m venv .venv
     2. .venv\Scripts\activate            # Windows（PowerShell / cmd 通用）
     3. python -m pip install -e .
     4. shop-assistant --version
     5. python -m unittest discover -s assistant34/tests -t .
     6. python -m assistant34 --ask "番茄还有货吗？"
     7. python -m assistant34.server --port 8765
     8. curl -X POST http://127.0.0.1:8765/api/chat -H "Content-Type: applicat
  每条命令一次就抄对/跑通的概率 0.95 → 全部 8 条都顺的概率 0.95^8 = 0.6634（约 66.3%）
  每条命令一次就抄对/跑通的概率 0.99 → 全部 8 条都顺的概率 0.99^8 = 0.9227（约 92.3%）
  结论：命令越多、越长，越应该做成可复制的固定片段（README 的代码块就是给复制用的）。
==========================================================================
⑧ 测试与对照矩阵
==========================================================================
  测试数：第 34 课 62 → 第 35 课 69（+7，+11.3%），新增的 7 个全在 test_delivery.py
  单个测试可靠 0.990 → 全部 69 个都绿的假设概率 0.990^69 = 0.4998
  单个测试可靠 0.999 → 全部 69 个都绿的假设概率 0.999^69 = 0.9333
  单个测试可靠 0.950 → 全部 69 个都绿的假设概率 0.950^69 = 0.0290
  对照矩阵：9 条请求 × 3 个门面 = 27 格
  状态码一致                            9 / 9 ≈ 100.0%（3 个门面全同的请求有 9 条 → 27 格里对 27 格）
  核心契约一致（状态码+code+业务结果）            8 / 9 ≈  88.9%（3 个门面全同的请求有 8 条 → 27 格里对 24 格）
  连 error 文案也逐字一致                  7 / 9 ≈  77.8%（3 个门面全同的请求有 7 条 → 27 格里对 21 格）
  不一致的格：核心契约 1 条（05 text=123：FastAPI 模型校验先拦 → BAD_REQUEST，标准库/Flask → BAD_TYPE）
              逐字文案 2 条（再多 07 GET：405 的提示语是门面自己写的）
```


---

## 九、11 个真实坑：全部本机复现（`day35_errors.py`）

> 下面每一条都不是"听说"，是 `python day35_errors.py` 在本机跑出来的原文。坑 5–8 会自动调用隔离 venv（`code/.venv35`）里的 Python 复现。

```python
# -*- coding: utf-8 -*-
"""
day35_errors.py —— 第 35 课：交付与框架对照里最容易踩的 11 个坑（全部本机复现）

坑 1  在错误目录执行 pip install -e .            → does not appear to be a Python project
坑 2  把发行名当导入名 import shop_assistant      → ModuleNotFoundError
坑 3  包里没有 __main__.py 就 python -m 包        → No module named pkg.__main__
坑 4  版本号两处不一致                             → import 不报错（静默），要靠测试守
坑 5  Flask request.get_json() 不带 silent         → 415 Unsupported Media Type
坑 6  Flask jsonify 默认 ensure_ascii=True         → 中文变 \\u756a\\u8304
坑 7  Flask 路由多一个结尾斜杠 /api/chat/          → 404（不是 308，也不是 200）
坑 8  裸 FastAPI 用 Pydantic 校验                  → 422 + {"detail": [...]}，契约对不上
坑 9  主环境没装 Flask / FastAPI                   → ModuleNotFoundError: No module named 'flask'
坑 10 entry point 函数名写错（mian）               → AttributeError: ... has no attribute 'mian'
坑 11 非 editable 安装后脱离 code/ 目录 import     → ModuleNotFoundError: No module named 'day30_data'

运行（在 code/ 目录下，用主 python 即可）：python day35_errors.py
框架相关（坑 5-8）会自动调用隔离 venv（code/.venv35）里的 python 来复现。
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.join(HERE, ".venv35", "Scripts", "python.exe")


def run(cmd, cwd=HERE, timeout=90):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode, out.strip()


def last_error(text, n=3):
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return "\n".join("    " + ln for ln in lines[-n:])


def venv_py(code):
    """用隔离 venv 的 python 跑一小段代码（没有 venv 就返回 None）"""
    if not os.path.exists(VENV_PY):
        return None
    rc, out = run([VENV_PY, "-W", "ignore", "-c", code], cwd=HERE)
    return rc, out


print("=" * 74)
print("第 35 课 · 交付与轻量 Web 框架对照：11 个真实坑")
print("=" * 74)

# ---------- 坑 1 ----------
print("\n【坑 1】在错误目录（没有 pyproject.toml 的空目录）执行 pip install -e .")
td = tempfile.mkdtemp(prefix="err35_")
rc, out = run([sys.executable, "-m", "pip", "install", "-e", "."], cwd=td, timeout=120)
print("  退出码：%d" % rc)
print(last_error(out, 2))

# ---------- 坑 2 ----------
print("\n【坑 2】把发行名 shop-assistant 当成导入名")
rc, out = run([sys.executable, "-c", "import shop_assistant"])
print("  退出码：%d" % rc)
print(last_error(out, 1))
print("  正确写法：import assistant34（发行名用连字符，导入名用下划线且可以完全不同）")

# ---------- 坑 3 ----------
print("\n【坑 3】包里没有 __main__.py，却用 python -m 包名")
td3 = tempfile.mkdtemp(prefix="err35pkg_")
os.makedirs(os.path.join(td3, "tmp_pkg35_no_main"))
open(os.path.join(td3, "tmp_pkg35_no_main", "__init__.py"), "w", encoding="utf-8").write("# 只有 __init__.py，没有 __main__.py\n")
rc, out = run([sys.executable, "-m", "tmp_pkg35_no_main"], cwd=td3)
print("  退出码：%d" % rc)
print(last_error(out, 1))

# ---------- 坑 4 ----------
print("\n【坑 4】版本号两处不一致：pyproject 写 9.9.9，包里 __version__ 是 2.1.0")
import assistant34
import tomllib
td4 = tempfile.mkdtemp(prefix="err35ver_")
fake = open(os.path.join(HERE, "pyproject.toml"), encoding="utf-8").read().replace('version = "2.1.0"', 'version = "9.9.9"', 1)
fp = os.path.join(td4, "pyproject.toml")
open(fp, "w", encoding="utf-8").write(fake)
pv = tomllib.load(open(fp, "rb"))["project"]["version"]
print("  pyproject.version = %s ｜ assistant34.__version__ = %s ｜ 一致 = %s" % (pv, assistant34.__version__, pv == assistant34.__version__))
print("  但 import assistant34 退出码 = 0（不报错、不警告）→ 这种不一致只能靠 test_delivery.py 的 test_01 抓")

# ---------- 坑 5-8：隔离 venv ----------
if os.path.exists(VENV_PY):
    print("\n【坑 5】Flask：request.get_json() 不带 silent，客户端没发 JSON 头")
    rc, out = venv_py(
        "from flask import Flask, request\n"
        "app = Flask(__name__)\n"
        "@app.post('/strict')\n"
        "def s():\n"
        "    obj = request.get_json()\n"
        "    return {'got': obj}\n"
        "r = app.test_client().post('/strict', data='hello', content_type='text/plain')\n"
        "import re\n"
        "title = re.search(r'<title>(.*?)</title>', r.get_data(as_text=True))\n"
        "print(r.status_code, r.headers.get('Content-Type'), '|', title.group(1) if title else '')\n")
    print(last_error(out, 2))

    print("\n【坑 6】Flask：jsonify 默认 ensure_ascii=True，中文被转义成 \\uXXXX")
    rc, out = venv_py(
        "from flask import Flask, jsonify\n"
        "app = Flask(__name__)\n"
        "@app.get('/a')\n"
        "def a():\n"
        "    return jsonify({'reply': '番茄 六元 一斤'})\n"
        "c = app.test_client()\n"
        "before = c.get('/a').get_data(as_text=True).strip()\n"
        "app.json.ensure_ascii = False\n"
        "after = c.get('/a').get_data(as_text=True).strip()\n"
        "print('默认 ensure_ascii=%s :' % True, before)\n"
        "print('改成 ensure_ascii=False:', after)\n")
    print(last_error(out, 2))

    print("\n【坑 7】Flask：路由是 /api/chat，客户端多打了一个结尾斜杠 /api/chat/")
    rc, out = venv_py(
        "import day35_flask_app as FL\n"
        "from assistant34.config import Config\n"
        "from assistant34.service import ChatService\n"
        "import tempfile, os\n"
        "td = tempfile.mkdtemp()\n"
        "cfg = Config(port=0, log_path=os.path.join(td,'a.log'), access_log=os.path.join(td,'b.log'))\n"
        "app = FL.create_app(cfg, ChatService(config=cfg))\n"
        "c = app.test_client()\n"
        "r1 = c.post('/api/chat', json={'text': '番茄还有货吗？'})\n"
        "r2 = c.post('/api/chat/', json={'text': '番茄还有货吗？'})\n"
        "print('POST /api/chat  ->', r1.status_code, r1.get_json()['code'])\n"
        "print('POST /api/chat/ ->', r2.status_code, (r2.get_json() or {}).get('code'), '|', (r2.get_json() or {}).get('error'))\n")
    print(last_error(out, 2))

    print("\n【坑 8】裸 FastAPI（不注册 exception_handler）：text=123 / 缺 text → 422 + detail")
    rc, out = venv_py(
        "import day35_fastapi_app as FA\n"
        "from assistant34.config import Config\n"
        "from assistant34.service import ChatService\n"
        "from fastapi.testclient import TestClient\n"
        "import tempfile, os, json\n"
        "td = tempfile.mkdtemp()\n"
        "cfg = Config(port=0, log_path=os.path.join(td,'a.log'), access_log=os.path.join(td,'b.log'))\n"
        "c = TestClient(FA.create_raw_app(cfg, ChatService(config=cfg)))\n"
        "r1 = c.post('/api/chat', json={'text': 123})\n"
        "r2 = c.post('/api/chat', json={'txt': 'x'})\n"
        "print('text=123 ->', r1.status_code, json.dumps(r1.json(), ensure_ascii=False)[:150])\n"
        "print('缺 text  ->', r2.status_code, json.dumps(r2.json(), ensure_ascii=False)[:120])\n")
    print(last_error(out, 2))
else:
    print("\n（未找到 .venv35，跳过坑 5-8 的框架复现）")

# ---------- 坑 9 ----------
print("\n【坑 9】主环境（没装 Flask）直接 import flask")
rc, out = run([sys.executable, "-c", "import flask"])
print("  退出码：%d" % rc)
print(last_error(out, 1))
print("  Flask/FastAPI 只装在对照实验的隔离 venv（code/.venv35）里，主程序与 69 个测试不需要它们")

# ---------- 坑 10 ----------
print("\n【坑 10】pyproject 的 entry point 函数名写错：assistant34.__main__:mian")
from importlib.metadata import EntryPoint
ep = EntryPoint(name="shop-assistant", value="assistant34.__main__:mian", group="console_scripts")
try:
    ep.load()
except AttributeError as e:
    print("  AttributeError: %s" % e)

# ---------- 坑 11 ----------
print("\n【坑 11】非 editable 安装（pip install .）后脱离 code/ 目录 import")
rec = os.path.join(os.path.dirname(HERE), "lessons", "_out35_non_editable.txt")
if os.path.exists(rec):
    txt = open(rec, encoding="utf-8").read()
    tail = [ln for ln in txt.splitlines() if ln.strip()][-1]
    print("  本机实测记录（lessons/_out35_non_editable.txt 末行）：")
    print("    " + tail)
    print("  原因：site-packages 里那份副本没有包外的 day30_data 等 10 个老模块；")
    print("        可编辑安装靠 code/assistant34/__init__.py 的桥接把 code/ 补进 sys.path 才能找到它们。")
else:
    print("  （未找到实测记录文件）")

print("\n" + "=" * 74)
print("11 个坑全部复现完毕")
print("=" * 74)
```

```text
==========================================================================
第 35 课 · 交付与轻量 Web 框架对照：11 个真实坑
==========================================================================

【坑 1】在错误目录（没有 pyproject.toml 的空目录）执行 pip install -e .
  退出码：1
    [notice] To update, run: python.exe -m pip install --upgrade pip
    ERROR: file:///C:/Users/ADMINI~1/AppData/Local/Temp/err35_kt13_s8h does not appear to be a Python project: neither 'setup.py' nor 'pyproject.toml' found.

【坑 2】把发行名 shop-assistant 当成导入名
  退出码：1
    ModuleNotFoundError: No module named 'shop_assistant'
  正确写法：import assistant34（发行名用连字符，导入名用下划线且可以完全不同）

【坑 3】包里没有 __main__.py，却用 python -m 包名
  退出码：1
    C:\Users\Administrator\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe: No module named tmp_pkg35_no_main.__main__; 'tmp_pkg35_no_main' is a package and cannot be directly executed

【坑 4】版本号两处不一致：pyproject 写 9.9.9，包里 __version__ 是 2.1.0
  pyproject.version = 9.9.9 ｜ assistant34.__version__ = 2.1.0 ｜ 一致 = False
  但 import assistant34 退出码 = 0（不报错、不警告）→ 这种不一致只能靠 test_delivery.py 的 test_01 抓

【坑 5】Flask：request.get_json() 不带 silent，客户端没发 JSON 头
    415 text/html; charset=utf-8 | 415 Unsupported Media Type

【坑 6】Flask：jsonify 默认 ensure_ascii=True，中文被转义成 \uXXXX
    默认 ensure_ascii=True : {"reply":"\u756a\u8304 \u516d\u5143 \u4e00\u65a4"}
    改成 ensure_ascii=False: {"reply":"番茄 六元 一斤"}

【坑 7】Flask：路由是 /api/chat，客户端多打了一个结尾斜杠 /api/chat/
    POST /api/chat  -> 200 OK
    POST /api/chat/ -> 404 NOT_FOUND | 没有这个地址：/api/chat/

【坑 8】裸 FastAPI（不注册 exception_handler）：text=123 / 缺 text → 422 + detail
    text=123 -> 422 {"detail": [{"type": "string_type", "loc": ["body", "text"], "msg": "Input should be a valid string", "input": 123}]}
    缺 text  -> 422 {"detail": [{"type": "missing", "loc": ["body", "text"], "msg": "Field required", "input": {"txt": "x"}}]}

【坑 9】主环境（没装 Flask）直接 import flask
  退出码：1
    ModuleNotFoundError: No module named 'flask'
  Flask/FastAPI 只装在对照实验的隔离 venv（code/.venv35）里，主程序与 69 个测试不需要它们

【坑 10】pyproject 的 entry point 函数名写错：assistant34.__main__:mian
  AttributeError: module 'assistant34.__main__' has no attribute 'mian'

【坑 11】非 editable 安装（pip install .）后脱离 code/ 目录 import
  本机实测记录（lessons/_out35_non_editable.txt 末行）：
    ModuleNotFoundError: No module named 'day30_data'
  原因：site-packages 里那份副本没有包外的 day30_data 等 10 个老模块；
        可编辑安装靠 code/assistant34/__init__.py 的桥接把 code/ 补进 sys.path 才能找到它们。

==========================================================================
11 个坑全部复现完毕
==========================================================================
```

**逐坑处方表：**

| 坑 | 现象（一句话） | 根因 | 处方 |
|---|---|---|---|
| 1 | `does not appear to be a Python project: neither 'setup.py' nor 'pyproject.toml' found` | 在空目录（或错误目录）执行 `pip install -e .` | 先 `cd` 到有 `pyproject.toml` 的那一层（本项目是 `code/`）；用 `dir pyproject.toml` / `ls` 确认 |
| 2 | `ModuleNotFoundError: No module named 'shop_assistant'` | 把发行名（`shop-assistant`）当导入名 | 导入永远用 `import assistant34`；README 里两个名字分开写 |
| 3 | `No module named tmp_pkg35_no_main.__main__; '...' is a package and cannot be directly executed` | 包没有 `__main__.py` 却 `python -m 包名` | 要支持 `python -m 包`，必须有 `包/__main__.py`；`__main__.py` 里写 `if __name__ == "__main__":` |
| 4 | 版本号 `9.9.9` vs `2.1.0`，`import` 退出码 0、不报错不警告 | 两处各写各的，Python 不会替你比对 | 用 `test_delivery.py` 的 `test_01` 把两处钉在一起；升级时两处一起改 |
| 5 | Flask `415 Unsupported Media Type` + HTML 页面 | `request.get_json()` 默认不静默，且要求 `Content-Type: application/json` | 用 `request.get_json(silent=True)`，解析失败回自己的 400 `BAD_REQUEST` 契约 |
| 6 | `jsonify` 输出 `\u756a\u8304` 而不是"番茄" | Flask 默认 `ensure_ascii=True` | `app.json.ensure_ascii = False` |
| 7 | `POST /api/chat/`（多一个结尾斜杠）→ 404 | 路由精确匹配，Flask 不会自动补斜杠 | 客户端严格按契约写 `/api/chat`；或路由写成 `@app.post("/api/chat/")` 并 `strict_slashes=False`（二选一，写进文档） |
| 8 | 裸 FastAPI 对 `text=123` / 缺 `text` 回 `422` + `{"detail":[...]}` | Pydantic 校验在服务层之前，错误格式是框架自己的 | 注册 `RequestValidationError` 处理器翻译成 400 契约；或在 `/docs` 里说明 422 含义（本项目选前者） |
| 9 | 主环境 `import flask` → `ModuleNotFoundError: No module named 'flask'` | Flask/FastAPI 只装在隔离 venv（`code/.venv35`） | 跑对照脚本用 `code\.venv35\Scripts\python.exe day35_compare.py`；主程序与 69 个测试不需要它们 |
| 10 | `AttributeError: module 'assistant34.__main__' has no attribute 'mian'` | `[project.scripts]` 里函数名拼错（`main` 写成 `mian`） | `test_05` 按 entry point 字符串真去 `import_module + getattr`，拼错立刻红灯 |
| 11 | 非 editable 安装后 `ModuleNotFoundError: No module named 'day30_data'` | site-packages 副本没有包外 10 个老模块 | 当前只用 `-e`；下一站把老模块与数据搬进包，再产出真 wheel |

---

## 十、自检与作业复核

### 10.1 自检脚本 `day35_check.py`（46 项）

```python
# -*- coding: utf-8 -*-
"""
day35_check.py —— 第 35 课自检：交付文件、测试、wheel、三框架对照数据逐项核对

分组：
    A 交付三件套 + 命令行入口（14 项）
    B 测试（4 项）
    C 安装与 wheel（6 项）
    D 三框架对照实验数据（9 项）
    E 产物与脚本（6 项）

运行（在 code/ 目录下）：python day35_check.py
"""
import json
import os
import subprocess
import sys
import tomllib
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
LESSONS = os.path.join(os.path.dirname(HERE), "lessons")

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


def run(cmd, cwd=ROOT, timeout=180):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    import assistant34
    import assistant34.__main__ as M

    print("=" * 74)
    print("第 35 课自检：项目交付与轻量 Web 框架对照")
    print("=" * 74)

    # ================= A 交付三件套 =================
    print("\nA. 交付三件套 + 命令行入口")
    pj_path = os.path.join(ROOT, "pyproject.toml")
    check(os.path.isfile(pj_path), "pyproject.toml 存在")
    data = tomllib.load(open(pj_path, "rb"))
    p = data["project"]
    check(p["name"] == "shop-assistant", "发行名 name = shop-assistant")
    check(p["version"] == assistant34.__version__ == "2.1.0",
          "版本号三处一致：pyproject = __version__ = 2.1.0")
    check(p["dependencies"] == [], "运行时依赖 dependencies = []（0 个）")
    check(p["requires-python"] == ">=3.11", "requires-python = >=3.11")
    bs = data["build-system"]
    check(bs["build-backend"] == "setuptools.build_meta" and "setuptools>=68" in bs["requires"],
          "build-system：setuptools>=68 + setuptools.build_meta")
    check(p["scripts"]["shop-assistant"] == "assistant34.__main__:main",
          "[project.scripts] shop-assistant -> assistant34.__main__:main")
    check(callable(M.main), "__main__.main 可调用")
    check(data["tool"]["setuptools"]["packages"] == ["assistant34", "assistant34.tests"],
          "setuptools.packages 只列 assistant34 与 tests")

    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    check(all(k in readme for k in ("pip install -e .", "python -m unittest",
                                    "python -m assistant34", "/api/chat", "已知局限")),
          "README 含安装 / 测试 / 启动 / 契约 / 已知局限五类内容")
    req_lines = [ln.strip() for ln in open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8")
                 if ln.strip() and not ln.strip().startswith("#")]
    check(req_lines == [], "requirements.txt 没有任何要安装的包（空依赖）")
    weblines = [ln.strip() for ln in open(os.path.join(ROOT, "requirements-web.txt"), encoding="utf-8")
                if ln.strip() and not ln.strip().startswith("#")]
    check(len(weblines) == 4 and all("==" in x for x in weblines),
          "requirements-web.txt 4 个包全部用 == 锁定版本")

    rc, out = run([sys.executable, "-m", "assistant34", "--version"])
    check(rc == 0 and out.strip() == "assistant34 2.1.0", "python -m assistant34 --version → assistant34 2.1.0")
    rc, out = run([sys.executable, "-m", "assistant34", "--ask", "番茄还有货吗？"])
    check(rc == 0 and "查库存(番茄)=番茄 还剩 十份" in out, "python -m assistant34 --ask 能问答")
    rc, out = run([sys.executable, "-m", "assistant34", "不存在的参数"])
    check(rc == 2 and "不认识的参数" in out, "未知参数 → 退出码 2 + 用法提示")

    # ================= B 测试 =================
    print("\nB. 测试")
    rc, out = run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."])
    check(rc == 0 and "Ran 69 tests" in out and "\nOK" in out, "全量测试 Ran 69 tests / OK")
    check("62" not in out.split("Ran ")[1].split(" ")[0], "测试数从 62 涨到 69（不是 62）")
    rc2, out2 = run([sys.executable, "-m", "unittest", "assistant34.tests.test_delivery"])
    check(rc2 == 0 and "Ran 7 tests" in out2, "test_delivery 单独跑 Ran 7 tests / OK")
    check("2.1.0" in open(os.path.join(ROOT, "assistant34", "tests", "test_regression.py"), encoding="utf-8").read(),
          "test_regression 的版本断言已同步到 2.1.0")

    # ================= C 安装与 wheel =================
    print("\nC. 安装与 wheel")
    rc, out = run([sys.executable, "-m", "pip", "show", "shop-assistant"])
    check(rc == 0 and "Version: 2.1.0" in out and "Editable project location:" in out,
          "pip show shop-assistant：2.1.0 且为可编辑安装")
    dist = os.path.join(ROOT, "dist")
    whls = sorted(f for f in os.listdir(dist) if f.endswith(".whl")) if os.path.isdir(dist) else []
    check(len(whls) == 1 and whls[0] == "shop_assistant-2.1.0-py3-none-any.whl",
          "dist/ 里有 shop_assistant-2.1.0-py3-none-any.whl")
    if whls:
        whl = os.path.join(dist, whls[0])
        z = zipfile.ZipFile(whl)
        names = z.namelist()
        check(len(names) == 21 and os.path.getsize(whl) == 49196, "wheel 21 个条目 / 49,196 字节")
        meta = z.read([n for n in names if n.endswith("METADATA")][0]).decode("utf-8")
        check("Name: shop-assistant" in meta and "Version: 2.1.0" in meta
              and "Requires-Python: >=3.11" in meta, "METADATA 三行关键字段正确")
        ep = z.read([n for n in names if n.endswith("entry_points.txt")][0]).decode("utf-8")
        check("shop-assistant = assistant34.__main__:main" in ep, "wheel 带 console script 入口")
        check(not any(n.endswith("/day30_data.py") for n in names),
              "wheel 不含包外老模块 day30_data.py（已知局限：仅支持可编辑安装）")
    pkg = os.path.join(ROOT, "assistant34")
    pyfiles = [os.path.join(b, f) for b, _d, fs in os.walk(pkg) if "__pycache__" not in b
               for f in fs if f.endswith(".py")]
    check(len(pyfiles) == 16 and sum(os.path.getsize(f) for f in pyfiles) == 107072,
          "包源码 16 个 .py 文件 / 107,072 字节")

    # ================= D 对照实验数据 =================
    print("\nD. 三框架对照实验数据（交付数据35.json）")
    jp = os.path.join(ROOT, "交付数据35.json")
    check(os.path.isfile(jp), "交付数据35.json 存在")
    D = json.load(open(jp, encoding="utf-8"))
    ag = D["agreement"]
    check(ag == {"exact": 7, "core": 8, "status": 9, "total": 9},
          "三层一致性：状态码 9/9、核心契约 8/9、逐字 7/9")
    cases = D["cases"]
    check(len(cases) == 9 and sum(1 for c in cases if c["same_status"]) == 9, "9 条请求状态码全部一致")
    c5 = [c for c in cases if c["name"].startswith("05")][0]
    check(c5["results"]["标准库"]["sig"]["code"] == "BAD_TYPE"
          and c5["results"]["Flask"]["sig"]["code"] == "BAD_TYPE"
          and c5["results"]["FastAPI"]["sig"]["code"] == "BAD_REQUEST"
          and c5["same_core"] is False, "唯一核心契约差异：05 FastAPI 先校验 → BAD_REQUEST")
    c7 = [c for c in cases if c["name"].startswith("07")][0]
    check(c7["same_core"] is True and c7["same"] is False
          and c7["results"]["标准库"]["sig"]["error"] != c7["results"]["Flask"]["sig"]["error"],
          "07 的 405 状态码/code 一致，只有 error 文案不同")
    raw = D["raw_fastapi"]
    check([r["status"] for r in raw] == [400, 422, 422]
          and '"detail"' in raw[1]["body"], "裸 FastAPI：空消息 400、text=123 与缺 text 都是 422 + detail")
    lat = D["latency_ms"]
    check(set(lat) == {"标准库", "Flask", "FastAPI"} and all(lat[k]["n"] == 25 for k in lat)
          and all(0 < lat[k]["median"] < 10 for k in lat), "延迟：三门面各 25 次，中位数在 0~10ms")
    deps = D["deps"]
    check(len(deps["flask_closure"]) == 8 and len(deps["fastapi_closure"]) == 12,
          "声明依赖闭包：Flask 8 个 / FastAPI 12 个")
    check(deps["venv_total"] == 25 and deps["venv_non_pip"] == 24,
          "对照 venv 实际 25 个分布（非 pip 24 个）")
    check(D["versions"]["flask"] == "3.1.3" and D["versions"]["fastapi"] == "0.168.3"
          and D["versions"]["uvicorn"] == "0.58.0", "版本记录：flask 3.1.3 / fastapi 0.168.3 / uvicorn 0.58.0")
    imp = D["import_ms"]
    check(len(imp) == 5 and imp["flask"]["ms"] > imp["标准库 http.server"]["ms"],
          "import 耗时 5 项齐全，Flask 比标准库基线慢")

    # ================= E 产物与脚本 =================
    print("\nE. 产物与脚本")
    for fn in ("day35_read_pyproject.py", "day35_flask_app.py", "day35_fastapi_app.py",
               "day35_compare.py", "day35_handcalc.py", "day35_errors.py", "day35_check.py"):
        check(os.path.isfile(os.path.join(ROOT, fn)), "脚本存在：%s" % fn)
    hc = os.path.join(LESSONS, "_out35_handcalc.txt")
    hct = open(hc, encoding="utf-8").read() if os.path.exists(hc) else ""
    check("0.95^8 = 0.6634" in hct and "0.990^69 = 0.4998" in hct
          and "49196 字节" in hct, "手算输出含 0.95^8=0.6634、0.99^69=0.4998、整包 49196 字节")
    er = os.path.join(LESSONS, "_out35_errors.txt")
    ert = open(er, encoding="utf-8").read() if os.path.exists(er) else ""
    check(ert.count("【坑 ") == 11 and "415 Unsupported Media Type" in ert
          and "No module named 'day30_data'" in ert and "\\u756a\\u8304" in ert,
          "errors 输出含 11 个坑与三条关键证据")

    print("\n" + "=" * 74)
    total = PASS + len(FAIL)
    print("自检结果：%d / %d 项通过" % (PASS, total))
    if FAIL:
        print("未通过：")
        for f in FAIL:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

实跑结果（`_out35_check.txt` 末行）：**自检结果：46 / 46 项通过**。其中 A 组 14 项核对交付文件与命令行入口，B 组 4 项核对 69 个测试，C 组 6 项核对安装与 wheel，D 组 9 项核对三框架对照数据，E 组 6 项核对脚本与手算/报错输出。

### 10.2 作业复核脚本 `code/_hw35_check.py`（21 项）

```python
# -*- coding: utf-8 -*-
"""
_hw35_check.py —— 第 35 课作业复核（5 项作业，16 个检查点）

作业 1  跑全量 69 测试 / 看版本 / 单条问答
作业 2  从项目外目录验证可编辑安装；验证发行名不能当导入名
作业 3  把 pyproject 版本改成 9.9.9 → test_delivery 亮红灯；改回 → 恢复全绿
作业 4  手算：0.95^8 / 0.99^8 / 0.99^69 / 0.999^69 / wheel 五段 / 压缩率 / 依赖闭包
作业 5  隔离 venv 里跑对照实验：三层一致性 9/9、8/9、7/9，裸 FastAPI 422

运行（在 code/ 目录下）：python _hw35_check.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
VENV_PY = os.path.join(HERE, ".venv35", "Scripts", "python.exe")
PJ = os.path.join(ROOT, "pyproject.toml")

PASS = 0
FAIL = []


def check(cond, label, extra=""):
    global PASS
    if cond:
        PASS += 1
        print("  [PASS] %s" % label)
    else:
        FAIL.append(label)
        print("  [FAIL] %s %s" % (label, extra))


def run(cmd, cwd=ROOT, timeout=180, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


print("=" * 74)
print("第 35 课作业复核")
print("=" * 74)

# ---------------- 作业 1 ----------------
print("\n【作业 1】全量测试 / 版本 / 单条问答")
rc, out = run([sys.executable, "-m", "unittest", "discover", "-s", "assistant34/tests", "-t", "."])
check(rc == 0 and "Ran 69 tests" in out and "\nOK" in out, "全量 Ran 69 tests / OK")
rc, out = run([sys.executable, "-m", "assistant34", "--version"])
check(rc == 0 and out.strip() == "assistant34 2.1.0", "--version → assistant34 2.1.0")
rc, out = run([sys.executable, "-m", "assistant34", "--ask", "番茄还有货吗？"])
check(rc == 0 and "[W0001] 去向=task 意图=stock_check" in out
      and "助手：查库存(番茄)=番茄 还剩 十份" in out, "--ask 输出两行正确")

# ---------------- 作业 2 ----------------
print("\n【作业 2】项目外目录 import（验证可编辑安装）")
td = tempfile.mkdtemp(prefix="hw35_")
rc, out = run([sys.executable, "-c",
               "import assistant34; print(assistant34.__version__); print(assistant34.__file__)"], cwd=td)
lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
check(rc == 0 and lines and lines[0] == "2.1.0", "项目外目录 import → 版本 2.1.0")
check(len(lines) >= 2 and lines[1].replace("\\", "/").endswith("code/assistant34/__init__.py"),
      "可编辑安装指向源码 code/assistant34/__init__.py")
rc, out = run([sys.executable, "-c", "import shop_assistant"], cwd=td)
check(rc != 0 and "ModuleNotFoundError: No module named 'shop_assistant'" in out,
      "import shop_assistant → ModuleNotFoundError（发行名不是导入名）")

# ---------------- 作业 3 ----------------
print("\n【作业 3】把版本改成 9.9.9 → 测试亮红灯；改回 → 恢复全绿")
orig = open(PJ, encoding="utf-8").read()
try:
    broken = orig.replace('version = "2.1.0"', 'version = "9.9.9"', 1)
    assert broken != orig
    open(PJ, "w", encoding="utf-8").write(broken)
    rc, out = run([sys.executable, "-m", "unittest", "assistant34.tests.test_delivery"])
    check(rc != 0 and "FAILED (failures=1)" in out and "AssertionError: '9.9.9' != '2.1.0'" in out,
          "改 9.9.9 → FAILED (failures=1) + AssertionError: '9.9.9' != '2.1.0'")
finally:
    open(PJ, "w", encoding="utf-8").write(orig)
check(open(PJ, encoding="utf-8").read() == orig, "pyproject.toml 已原样还原")
rc, out = run([sys.executable, "-m", "unittest", "assistant34.tests.test_delivery"])
check(rc == 0 and "Ran 7 tests" in out and "\nOK" in out, "还原后 test_delivery Ran 7 tests / OK")

# ---------------- 作业 4 ----------------
print("\n【作业 4】手算复核")
def near(a, b, eps=5e-5):
    return abs(a - b) < eps
check(near(0.95 ** 8, 0.6634), "0.95^8 = %.4f（应 0.6634）" % (0.95 ** 8))
check(near(0.99 ** 8, 0.9227), "0.99^8 = %.4f（应 0.9227）" % (0.99 ** 8))
check(near(0.99 ** 69, 0.4998), "0.99^69 = %.4f（应 0.4998）" % (0.99 ** 69))
check(near(0.999 ** 69, 0.9333), "0.999^69 = %.4f（应 0.9333）" % (0.999 ** 69))
stem = "shop_assistant-2.1.0-py3-none-any"
parts = stem.split("-")
check(parts == ["shop_assistant", "2.1.0", "py3", "none", "any"], "wheel 名五段拆分正确")
raw, streams, size = 117500, 46352, 49196
check(near(100.0 * size / raw, 41.9, 0.05) and near(100.0 * streams / raw, 39.4, 0.05),
      "压缩率：整包 %.1f%%（应 41.9%%）/ 压缩流 %.1f%%（应 39.4%%）" % (100.0 * size / raw, 100.0 * streams / raw))
D = json.load(open(os.path.join(ROOT, "交付数据35.json"), encoding="utf-8"))
check(len(D["deps"]["flask_closure"]) == 8 and len(D["deps"]["fastapi_closure"]) == 12,
      "依赖闭包：Flask 8 个 / FastAPI 12 个 / 本项目 0 个")

# ---------------- 作业 5 ----------------
print("\n【作业 5】隔离 venv 对照实验")
check(os.path.exists(VENV_PY), "隔离 venv 存在：code/.venv35")
if os.path.exists(VENV_PY):
    rc, out = run([VENV_PY, "-c", "import flask, fastapi, uvicorn; print('ok')"])
    check(rc == 0 and "ok" in out, "venv 里 flask / fastapi / uvicorn 可导入")
    ag = D["agreement"]
    check(ag["status"] == 9 and ag["core"] == 8 and ag["exact"] == 7,
          "三层一致性 9/9、8/9、7/9 已写入 交付数据35.json")
    check([r["status"] for r in D["raw_fastapi"]] == [400, 422, 422],
          "裸 FastAPI 默认：400 / 422 / 422")
    check(os.path.isfile(os.path.join(ROOT, "day35_compare.py"))
          and os.path.isfile(os.path.join(ROOT, "day35_flask_app.py"))
          and os.path.isfile(os.path.join(ROOT, "day35_fastapi_app.py")),
          "三个对照脚本齐全（day35_flask_app / day35_fastapi_app / day35_compare）")

print("\n" + "=" * 74)
total = PASS + len(FAIL)
print("作业复核：%d / %d 项通过" % (PASS, total))
if FAIL:
    print("未通过：")
    for f in FAIL:
        print("  - " + f)
    sys.exit(1)
```

```text
==========================================================================
第 35 课作业复核
==========================================================================

【作业 1】全量测试 / 版本 / 单条问答
  [PASS] 全量 Ran 69 tests / OK
  [PASS] --version → assistant34 2.1.0
  [PASS] --ask 输出两行正确

【作业 2】项目外目录 import（验证可编辑安装）
  [PASS] 项目外目录 import → 版本 2.1.0
  [PASS] 可编辑安装指向源码 code/assistant34/__init__.py
  [PASS] import shop_assistant → ModuleNotFoundError（发行名不是导入名）

【作业 3】把版本改成 9.9.9 → 测试亮红灯；改回 → 恢复全绿
  [PASS] 改 9.9.9 → FAILED (failures=1) + AssertionError: '9.9.9' != '2.1.0'
  [PASS] pyproject.toml 已原样还原
  [PASS] 还原后 test_delivery Ran 7 tests / OK

【作业 4】手算复核
  [PASS] 0.95^8 = 0.6634（应 0.6634）
  [PASS] 0.99^8 = 0.9227（应 0.9227）
  [PASS] 0.99^69 = 0.4998（应 0.4998）
  [PASS] 0.999^69 = 0.9333（应 0.9333）
  [PASS] wheel 名五段拆分正确
  [PASS] 压缩率：整包 41.9%（应 41.9%）/ 压缩流 39.4%（应 39.4%）
  [PASS] 依赖闭包：Flask 8 个 / FastAPI 12 个 / 本项目 0 个

【作业 5】隔离 venv 对照实验
  [PASS] 隔离 venv 存在：code/.venv35
  [PASS] venv 里 flask / fastapi / uvicorn 可导入
  [PASS] 三层一致性 9/9、8/9、7/9 已写入 交付数据35.json
  [PASS] 裸 FastAPI 默认：400 / 422 / 422
  [PASS] 三个对照脚本齐全（day35_flask_app / day35_fastapi_app / day35_compare）

==========================================================================
作业复核：21 / 21 项通过
```

> 作业 3 会临时把 `pyproject.toml` 的版本改成 `9.9.9` 再改回来——脚本用 `try/finally` 保证就算中途报错也会还原，并且最后检查"文件内容与原来逐字相同"。

---

## 十一、今日作业（5 项，每项都给了实测答案）

> 全部在解压后的目录下执行。做完后跑 `python _hw35_check.py`，看到「作业复核：21 / 21 项通过」即完成。

### 作业 1：跑一遍 69 个测试、看版本、问一句

```bash
python -m unittest discover -s assistant34/tests -t .
python -m assistant34 --version
python -m assistant34 --ask "番茄还有货吗？"
```

**应看到（实测）：**

```text
Ran 69 tests in 2.528s
OK
assistant34 2.1.0
[W0001] 去向=task 意图=stock_check
助手：查库存(番茄)=番茄 还剩 十份
```

自问：为什么测试是 69 个而不是 62 个？答：新增 `test_delivery.py` 7 个（62 + 7 = 69）。

### 作业 2：离开 `code/` 目录验证可编辑安装

```bash
cd C:\
python -c "import assistant34; print(assistant34.__version__); print(assistant34.__file__)"
python -c "import shop_assistant"
```

**应看到（实测）：**

- 第一行 `2.1.0`；第二行指向 `...\code\assistant34\__init__.py`（说明是可编辑安装，不是副本）；
- `import shop_assistant` 报 `ModuleNotFoundError: No module named 'shop_assistant'`（发行名不是导入名）。

### 作业 3：亲手让版本测试亮一次红灯

1. 把 `code/pyproject.toml` 里 `version = "2.1.0"` 改成 `version = "9.9.9"`；
2. 跑 `python -m unittest assistant34.tests.test_delivery`；
3. 应看到 `FAILED (failures=1)` 与 `AssertionError: '9.9.9' != '2.1.0'`；
4. 改回 `"2.1.0"`，再跑一次 → `Ran 7 tests ... OK`。

自问：改坏之后 `import assistant34` 会报错吗？答：**不会**（坑 4 实测退出码 0）——版本不一致是静默错误，只能靠测试抓。

### 作业 4：手算四题（不许先看答案）

1. `0.95^8 = ?`、`0.99^8 = ?`
2. `0.99^69 = ?`、`0.999^69 = ?`
3. wheel 文件名 `shop_assistant-2.1.0-py3-none-any.whl` 五段各是什么？
4. 117,500 字节的原始文件压成 49,196 字节的 wheel，压缩后占原始的百分之几？

**答案（实测）：**

1. `0.95^8 = 0.6634`（66.3%）；`0.99^8 = 0.9227`（92.3%）；
2. `0.99^69 = 0.4998`（约 50%）；`0.999^69 = 0.9333`（93.3%）；
3. 发行名 `shop_assistant`（连字符换下划线）/ 版本 `2.1.0` / Python 标签 `py3` / ABI 标签 `none` / 平台标签 `any`；
4. `49,196 ÷ 117,500 = 0.41869… ≈ 41.9%`（按压缩流算是 39.4%，两个口径）。

### 作业 5：在隔离 venv 里跑一次三框架对照

```bash
.venv35\Scripts\python.exe day35_compare.py
```

**应看到（实测）：** 9 条请求 × 3 门面，末尾一行「三层一致性：状态码 9 / 9 ｜ 核心契约 8 / 9 ｜ 含 error 文案逐字 7 / 9」，以及裸 FastAPI 的 `422 {"detail": ...}`。

---

## 十二、自测（8 题，答案平铺在每题下方）

### 第 1 题（概念）发行名和导入名分别是什么？为什么可以不一样？

**答案：** 发行名（pip 用）是 `shop-assistant`，导入名（import 用）是 `assistant34`。两者由不同系统读取：pip 读 `pyproject.toml` 的 `[project].name`，Python 读的是 `assistant34/` 这个文件夹名。发行名允许连字符（方便人读），导入名必须是合法标识符（不能带连字符），所以常常不同。写错的表现：`import shop_assistant` → `ModuleNotFoundError`。

### 第 2 题（填空）`pyproject.toml` 的三大块分别负责什么？

**答案：** `[build-system]` 负责"谁来做包"（施工队：`requires` + `build-backend`）；`[project]` 是"身份证"（name / version / requires-python / dependencies / readme）；`[project.scripts]` 是"命令入口对照表"（`shop-assistant = "assistant34.__main__:main"`）。

### 第 3 题（判断）`dependencies = []` 是不是作者忘了写依赖？

**答案：** 不是。它表示**运行时零第三方依赖**（纯标准库），是明确的承诺，而且被 `test_03` 守着。Flask/FastAPI 这类可选依赖放在 `[project.optional-dependencies]` 的 `web` 组里，装的时候用 `pip install -e ".[web]"`（或 `-r requirements-web.txt`）。

### 第 4 题（计算）README 有 8 条命令，每条一次成功的概率 0.99，全部顺利的概率是多少？如果每条只有 0.95 呢？

**答案：** `0.99^8 ≈ 0.9227`（92.3%）；`0.95^8 ≈ 0.6634`（66.3%）。算法：`0.95^2 = 0.9025`，`0.95^4 = 0.9025² ≈ 0.8145`，`0.95^8 = 0.8145² ≈ 0.6634`。

### 第 5 题（计算）wheel 文件名 `shop_assistant-2.1.0-py3-none-any.whl` 的 `py3-none-any` 说明什么？如果压缩后 49,196 字节、原始 117,500 字节，压缩率是多少？

**答案：** `py3` = 任意 Python 3；`none` = 不依赖 C 扩展 ABI；`any` = 任何平台 → 纯 Python 包。压缩率 `49,196 ÷ 117,500 ≈ 41.9%`（压缩流口径 46,352 ÷ 117,500 ≈ 39.4%）。

### 第 6 题（报错排查）小王在 `C:\Users\me\Desktop` 执行 `pip install -e .`，报 `ERROR: ... does not appear to be a Python project: neither 'setup.py' nor 'pyproject.toml' found.`，怎么排查？

**答案：** 三个检查：① 当前目录是不是项目根（有没有 `pyproject.toml`）——本项目必须 `cd code/`；② 文件名是不是写成了 `pyproject.yaml` / `pyproject.txt`；③ 有没有在错误的盘符/错误的同名文件夹。处方：`cd /d <项目根>` 后 `dir pyproject.toml` 确认存在再装。

### 第 7 题（报错排查）安装成功、测试也全绿，但同事在他的电脑上 `cd C:\` 后 `import assistant34` 报 `ModuleNotFoundError: No module named 'day30_data'`，可能是什么原因？

**答案：** 两种最常见：① 他装的是**非可编辑安装** `pip install .`（源码被复制到 site-packages，脱离了 `code/` 下的 10 个老模块，坑 11 实测）；② 他的 `assistant34/__init__.py` 里没有本课的 `sys.path` 桥接，或者装完没在这个环境里装过。排查顺序：`pip show shop-assistant` 看有没有 `Editable project location:`；没有就 `pip uninstall shop-assistant` 再 `pip install -e .`（在 `code/` 下）。

### 第 8 题（报错排查 + 设计）用 FastAPI 门面时，前端说"按 README 读 `code` 字段，结果 `text=123` 那条返回 422，`code` 是 undefined"，怎么定位和修？

**答案：** 定位：422 是 Pydantic 在服务层之前拦下的，响应体是 `{"detail":[{"type":"string_type","loc":["body","text"],...}]}`（坑 8 实测），里面根本没有 `code` 字段。修法二选一：① 注册 `@app.exception_handler(RequestValidationError)`，返回 `400 + {"ok":false,"code":"BAD_REQUEST","error":"请求体必须是 {\"text\": \"你要说的话\"}"}`（本课做法）；② 去掉 Pydantic 模型，改用 `dict` 接请求体，把校验交还 `ChatService`（会回 `BAD_TYPE`）。无论选哪个，都要让 README 第 6 节的契约与实现一致，并像 `day35_compare.py` 那样用同一批请求回归三个门面。

---

## 十三、本课小结、英语术语表、报错急救表

### 13.1 一张表记住本课

| 问题 | 答案 |
|---|---|
| 交付三件套是什么 | `pyproject.toml`（身份证+安装说明书）、`requirements.txt`（配料表）、`README.md`（说明书） |
| 怎么装 | `cd code` → `python -m pip install -e .`（实测 `Successfully installed shop-assistant-2.1.0`） |
| 命令行怎么用 | `python -m assistant34 --version` / `--ask "..."`；装好后也可 `shop-assistant --version` |
| 为什么测试是 69 个 | 62（第 34 课）+ 7（`test_delivery.py`） |
| 版本号为什么是 2.1.0 | 加功能、向后兼容 → 次版本 +1（`2.0.0 → 2.1.0`） |
| wheel 里面有什么 | 21 个文件 / 117,500 原始字节 / 49,196 字节整包；只有 `assistant34` 与 `tests`，**没有**包外老模块 |
| 交付形态的真局限 | 只支持可编辑安装；`pip install .` 后脱离 `code/` 会 `No module named 'day30_data'` |
| 三种门面的一致率 | 9 条请求：状态码 9/9、核心契约 8/9、逐字 7/9（唯一核心差异 `text=123`） |
| 框架值不值得换 | 本课结论：交付主程序保持零依赖标准库；Flask/FastAPI 作为可选对照（依赖 8 / 12 个，冷启动 3.24× / 4.17×） |
| 最该记住的一句话 | **业务只有一份，门面可以换；但框架的默认错误格式不是你的契约，要自己翻译。** |

### 13.2 英语术语表（本课新增）

distribution 发行名 / package 导入包 / metadata 元数据 / build-system 构建系统 / build-backend 构建后端 / build isolation 隔离构建 / editable install 可编辑安装 / wheel `.whl` 安装包 / console script 命令行脚本 / entry point 入口点 / semver 语义化版本 / major·minor·patch 主·次·修订 / dependency 依赖 / dependency closure 依赖闭包 / transitive dependency 传递依赖 / pin 锁定版本 / optional dependencies 可选依赖 / requires-python 最低 Python 版本 / framework 框架 / route 路由 / endpoint 接口地址 / request body 请求体 / payload 载荷（请求体里的数据）/ validation 校验 / exception handler 异常处理器 / status code 状态码 / middleware 中间件 / WSGI / ASGI / uvicorn / Pydantic / boilerplate 样板代码 / contract 契约 / backward compatible 向后兼容

### 13.3 报错急救表

| 报错原文（关键片段） | 最常见原因 | 第一步动作 |
|---|---|---|
| `does not appear to be a Python project: neither 'setup.py' nor 'pyproject.toml' found` | 不在项目根目录 | `cd code`，确认 `pyproject.toml` 在 |
| `ModuleNotFoundError: No module named 'shop_assistant'` | 把发行名当导入名 | 改 `import assistant34` |
| `ModuleNotFoundError: No module named 'assistant34'` | 没装，或不在 `code/` 且未安装 | 在 `code/` 下 `pip install -e .`；或先 `cd code` |
| `ModuleNotFoundError: No module named 'day30_data'` | 非 editable 安装 / 桥接缺失 | `pip show shop-assistant` 看是否 editable；重装 `-e` |
| `No module named assistant34.__main__; 'assistant34' is a package and cannot be directly executed` | 包没有 `__main__.py` | 补 `assistant34/__main__.py` |
| `AttributeError: module 'assistant34.__main__' has no attribute 'mian'` | entry point 函数名拼错 | 改回 `main`；`test_05` 会守住 |
| `WARNING: The script shop-assistant.exe is installed in '...\Scripts' which is not on PATH` | Scripts 目录没进 PATH | 用 `python -m assistant34`，或把 Scripts 加进 PATH |
| `ModuleNotFoundError: No module named 'flask'`（主环境） | 对照框架只装在 `.venv35` | 用 `code\.venv35\Scripts\python.exe` 跑对照脚本 |
| Flask `415 Unsupported Media Type` | `get_json()` 没带 `silent=True` 且没发 JSON 头 | `request.get_json(silent=True)` |
| Flask 响应里 `\u756a\u8304` | `ensure_ascii` 默认 True | `app.json.ensure_ascii = False` |
| FastAPI `422` + `{"detail":[...]}` | Pydantic 校验默认错误格式 | 注册 `RequestValidationError` 处理器翻译成 400 契约 |

### 13.4 本课文件清单（`code/`，全部实跑）

| 文件 | 行数 | 字节 | 作用 |
|---|---|---|---|
| `pyproject.toml` | 31 | 1,623 | 身份证 + 安装说明书 |
| `README.md` | 201 | 8,706 | 交付说明书（安装/快速开始/配置/契约/局限/版本） |
| `requirements.txt` | 13 | 776 | 运行时配料表（0 个包） |
| `requirements-web.txt` | 10 | 513 | 可选：Flask/FastAPI 对照脚本依赖（4 个，`==` 锁定） |
| `assistant34/__main__.py` | 61 | 2,474 | 命令行入口 |
| `assistant34/__init__.py` | 48 | 2,386 | 门面 + 第 35 课过渡期 `sys.path` 桥接 + 版本 2.1.0 |
| `assistant34/tests/test_delivery.py` | 93 | 4,496 | 7 个交付一致性测试 |
| `day35_read_pyproject.py` | 123 | 5,227 | 用 `tomllib` + `zipfile` 读 pyproject 与 wheel |
| `day35_flask_app.py` | 88 | 3,507 | Flask 门面（工厂函数） |
| `day35_fastapi_app.py` | 107 | 4,382 | FastAPI 门面（含 422 契约翻译）+ 裸对照组 |
| `day35_compare.py` | 292 | 13,138 | 三框架 9 请求对照 / 延迟 / 依赖闭包 → `交付数据35.json` |
| `day35_handcalc.py` | 160 | 9,056 | 手算八段 |
| `day35_errors.py` | 184 | 9,039 | 11 个真实坑 |
| `day35_check.py` | 191 | 10,063 | 自检 46 项 |
| `_hw35_check.py` | 129 | 6,172 | 作业复核 21 项 |
| `dist/shop_assistant-2.1.0-py3-none-any.whl` | — | 49,196 | 构建产物（仅用于检查，非可分发成品） |
| `交付数据35.json` | — | — | 对照实验原始数据（供手算与自检读取） |

---

## 十四、本课图解与下一站

**图解文件（与课程同目录）：**

- `第35课_项目交付与轻量Web框架对照_图解.excalidraw`（57 个元素，可继续编辑）
- `第35课_项目交付与轻量Web框架对照_图解.png`（5802×3712，1,715,004 字节）
- `第35课_项目交付与轻量Web框架对照_图解.jpg`（1500×959，270,016 字节，内联进邮件正文开头）

**视觉论点：** assistant34 的业务只有一份 `ChatService`；交付三件套让它能被安装和交付，三种 HTTP 门面只是换壳——换壳后框架的校验层与错误格式会改变契约，必须手动翻译回来。

**图上真实证据：** `pyproject.toml` 四个关键字段；`Successfully installed shop-assistant-2.1.0` / `Editable project location: ...\code`；`shop_assistant-2.1.0-py3-none-any.whl`（21 文件 / 49,196 字节 / 41.9%）；`ModuleNotFoundError: No module named 'day30_data'`（非 editable 局限）；`Ran 69 tests in 2.528s OK`；裸 FastAPI 的 `422 {"detail":[{"type":"string_type",...}]}`；9×3 矩阵 9/9、8/9、7/9；耗时中位 0.810 / 1.215 / 1.225 ms；手算四条。

**下一站：Python 工程化④ 项目收官——把 10 个老模块与数据文件搬进包，删掉 `sys.path` 桥接，让 `pip install .` 在全新 venv 里从零跑通 69 个测试（产出真正可分发的 wheel）。**