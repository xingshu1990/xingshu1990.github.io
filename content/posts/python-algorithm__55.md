---
title: "网络数据采集：超时重试与分页合规实战｜第55课"
url: "/python-algorithm/55/"
slug: "55"
date: 2026-12-30T08:08:48+08:00
description: "第五阶段第5课Python网络数据采集实战：超时与异常分层、白名单退避重试、分页漏斗对账、robots合规与ETag缓存、幂等落盘。"
categories:
  - Python算法
tags:
  - 网络数据采集
  - Python urllib
  - 超时重试
  - 分页抓取
  - 综合实战
lesson: 55
seo:
  images:
    - "/images/lessons/python-algorithm/55-01.webp"
---

![第55课 网络请求与数据采集 概念图解（1/6）](/images/lessons/python-algorithm/55-01.webp)

网络数据采集 是按公开协议向接口或网页发起请求、解析响应并清洗落盘为结构化数据的工程过程，核心在于超时重试、分页对账与合规限速。

> **本课定位**：第五阶段 · 综合实战项目第 5 课（总第 55 课）。前置已学：第 07 课列表与字典、第 09—11 课文件/异常/模块、第 10 课 `try/except` 与主动 `raise`、第 21 课哈希表去重、第 41 课字符串匹配、第 48 课流式与幂等、第 50 课项目交付六环、第 52 课漏斗守恒、第 53 课哈希稳定与只读安全、第 54 课 `Decimal` 金额精度与坏行隔离桶。本课全程只用 **Python 标准库**（`urllib.request` / `urllib.parse` / `urllib.error` / `urllib.robotparser` / `html.parser` / `json` / `csv` / `decimal`），不安装第三方库，配套代码默认只读远端接口、绝不向目标服务提交破坏性写操作。
> **项目位置**：多模块工程包在 `web_collector` 工程包（模块源码见正文与工程包）（另附 `第55课_web_collector_工程包.zip`）；主教学脚本在 `第55课_网络请求与数据采集.py`（本页底部下载卡片可下载）；运行产物自动生成在 第55课_网络采集输出目录（随程序自动创建）（`clean_products.csv`、`clean_products.json`、`summary.json`）。

---

## 一、本课学习目标

学完本课，你应该能做到（当前掌握状态记为「已学习、待独立练习验证」，不因读完课程自动标记为已掌握）：

1. 说清 HTTP 请求与响应的基本组成（方法、URL、请求头、状态码、响应头、`bytes` 响应体），会用 `urllib.request.Request` 设置 `User-Agent` 并发起真实 GET 请求。
2. 用 `urllib.parse.urlencode` 正确编码中文与空格参数、用 `urljoin` 拼接相对链接，避开「字符串直接相加拼 URL」与「手动拼中文字符串」的坑。
3. 理解 `HTTPError`（继承自 `URLError`）、`URLError` 与 `TimeoutError` 的继承和触发关系：本课实测 Python 3.13 下**读取超时直接抛 `TimeoutError` 而不是包进 `URLError`**；能读取 `HTTPError` 的 `code` 与错误响应体。
4. 实现**带超时、按状态码白名单重试、指数退避与 `Retry-After` 优先**的 HTTP 客户端：只对 `429/500/502/503/504` 与网络超时重试，对 `400/404` 立即止损。
5. 编写**分页抓取循环**：处理短页 `short_page` 与空页 `empty_page` 两种自然终止条件，加 `max_pages` 安全熔断，并用字典按主键去重与**漏斗守恒断言**对账。
6. 用标准库 `html.parser.HTMLParser` 提取链接文本与 `href`（处理嵌套标签与 `&amp;` 实体），用 `urljoin` 转绝对地址并过滤 `javascript:`、`mailto:` 与纯锚点 `#`。
7. 建立**合规礼貌采集底线**：先读 `robots.txt` 用 `urllib.robotparser` 判断允许范围、设置最小请求间隔 `min_interval` 限速、用 `ETag` + `If-None-Match` 条件请求减少重复下载流量（正确处理 `304` 在 `urllib` 中也会抛 `HTTPError` 的特性）。
8. 将抓取结果安全落盘为 CSV（`utf-8-sig` + 防公式注入）与 JSON（`Decimal` 字符串保精度），实现**重跑字节级幂等**，并通过 `unittest` 10 个集成测试用例验证。

## 二、本课知识地图

| 模块 | 解决什么问题 | 核心工具与函数 | 一句话记忆 |
|---|---|---|---|
| URL 与请求构造 | 中文参数乱码、相对链接拼错、默认 UA 被拒 | `urlencode`、`urljoin`、`urlsplit`、`Request(headers=...)` | 参数交给 `urlencode`，相对路径交给 `urljoin` |
| 抓取与重试 `fetcher.py` | 慢服务干等、503 瞬时抖动、429 限流、超时类型漏抓 | `HttpFetcher.fetch`、`RETRYABLE_STATUS`、`Retry-After`、指数退避、`timeout` | 超时要显式传，重试看状态码白名单 |
| 异常分层 | 404 直接崩、把 400 当断网白重试、漏抓 `TimeoutError` | `except HTTPError` 在前、`except (URLError, TimeoutError)` 在后 | `HTTPError` 是 `URLError` 的子类，顺序不能反 |
| 分页控制 `pager.py` | 少抓最后一页、死循环抓不完、漏拼 `page` 抓重复页 | `fetch_all_pages`、`short_page`、`empty_page`、`max_pages` | 循环出口要三保险：短页、空页、页数上限 |
| 清洗去重 | 坏价 `-3`、跨页重复 `P011`、浮点金额累加误差 | `clean_item`、`Decimal`、`dict` 按 `id` 去重、漏斗守恒 | 原始 = 有效唯一 + 坏记录 + 重复，差一个都不行 |
| HTML 解析 `parser.py` | 正则匹配 HTML 被换行/嵌套/单引号搞崩 | `HTMLParser` 事件回调、`convert_charrefs=True` | 标签交给解析器，别拿正则硬抠 HTML |
| 合规与缓存 `policy.py` | 误闯隐私目录、请求太密被封、重复下载浪费流量 | `RobotFileParser`、`min_interval`、`ETag`/`If-None-Match`、304 | 先问 robots 能不能抓，再问能不能快点抓 |
| 幂等落盘 `storage.py` | 重复运行追加翻倍、Excel 打开乱码或公式注入 | 按 `id` 合并重写、`utf-8-sig`、`newline=""`、`safe_cell` | 同样输入跑两遍，输出字节一模一样 |

做好网络数据采集工具前，流式扫描、目录剪枝与编码容错的基本功可先回看[文件批量处理与内容检索工具（第51课）](/python-algorithm/51/)；清洗漏斗守恒与 Decimal 金额精度则承接[CSV与JSON处理：脏数据清洗与嵌套转换（第54课）](/python-algorithm/54/)。

## 三、网络数据采集的生活化引入与需求规格（SRS）

### 生活化场景：总部向 60 家加盟店开放平台拉取价目与库存

假设你经营一家连锁茶饮总部，60 家加盟店每天把在售饮品价格与库存推到平台接口，你写一个自动对账程序去拉数据，就像派一个「跑腿对账员」去各分店窗口抄账：

- **参数要说对黑话**：问「第几页、每页几条」要写进网址查询串 `?page=1&size=10`。如果你嘴里念着「给我第 2 页」，递过去的纸条上却忘写页码（只写了 `/api/items`），窗口每次都会把第 1 页递给你，还客客气气地说「没问题（HTTP 200）」——这就是本课要实测的**静默漏页事故**。
- **对方忙不过来不能死磕**：窗口贴出「今日客满稍后再来（503）」或「你问得太快了，0 秒后再问（429 + `Retry-After`）」，等一等再问是礼貌；但如果窗口说「你报的单号格式根本不对（400）」，你连问 4 遍对方也不会改答案，纯属浪费配额。
- **后厨重地不许闯**：店门口贴着「后厨非请勿入（`robots.txt` 里的 `Disallow: /private/`）」，懂规矩的对账员先读门口告示再决定去哪几个窗口，绝不会闯进后厨再辩称「反正门没锁」。
- **账本没换别重抄整本**：上次抄完的账本贴了封条编号（`ETag`），这次把编号报给窗口问「换过没有」，对方说「没换（304）」就直接用本地旧账本，省下重抄整本的流量。

### 需求规格（SRS）

| 编号 | 需求 | 验收标准（实测口径） |
|---|---|---|
| SRS-1 | 请求接口 JSON 数据并解析 | 正确发送 `GET`，读 `status`/`Content-Type`/`charset`，解码 `utf-8` 后 `json.loads` 成功 |
| SRS-2 | 超时保护 | 所有请求显式传 `timeout`；慢接口 `0.6s` 响应在 `timeout=0.15s` 下抛出超时异常而不干等 |
| SRS-3 | 重试与退避 | `503` 无 `Retry-After` 时按 `backoff_base * 2^(n-1)` 退避；`429` 优先听 `Retry-After`；`400/404` 绝不重试 |
| SRS-4 | 分页与清洗对账 | 页大小 `10` 抓 `25` 条原始记录：3 页短页停止；清洗得 23 有效唯一 + 1 坏价 + 1 重复，漏斗守恒 |
| SRS-5 | HTML 链接提取 | 从 `/shop/` 提取 3 个合法 HTTP(S) 链接，过滤 `javascript:` 与 `#`，保留 `&` 文本 |
| SRS-6 | 合规与缓存 | `robots.txt` 禁止的 `/private/secret` 实际请求次数为 **0**；第二次请求 `ETag` 资源命中本地缓存 |
| SRS-7 | 幂等落盘 | 输出带 BOM CSV 与 UTF-8 JSON；同输出目录连跑两次，CSV 的 SHA-256 哈希完全一致 |

## 四、网络数据采集原理（一）：HTTP 协议与 urllib.request 请求模型

![第55课 网络请求与数据采集 概念图解（2/6）](/images/lessons/python-algorithm/55-02.webp)

### 1. HTTP 是什么：一问一答的标准化窗口

**HTTP（HyperText Transfer Protocol，超文本传输协议）** 是客户端（你的 Python 程序）与服务器之间「一问一答」的通信规则。一次请求主要包含四样东西：

- **方法（Method）**：`GET` 取数据、`POST` 提交数据（本课只用 `GET`）。`GET` 在 HTTP 标准里被定义为**安全且幂等**的方法——同一个 URL 读 10 次理论上不改变服务器数据，这是后面「可以安全重试 GET」的标准依据（见 RFC 9110 第 9.2.2 节）。
- **URL（统一资源定位符）**：例如 `https://api.example.com:443/v1/items?page=1&size=10`。其中 `https` 是协议（scheme），`api.example.com` 是主机（host），`443` 是端口，`/v1/items` 是路径（path），`?` 后面是查询参数（query）。
- **请求头（Headers）**：键值对形式的「附加说明」，最常用的是 `User-Agent`（告诉对方你是谁写的程序）和 `Accept`（告诉对方你希望拿到 JSON 还是 HTML）。
- **超时与连接**：TCP 建立连接与等待响应都需要网络往返时间，**绝不能把默认无超时的连接当成可靠连接**。

### 2. URL 编码与拼接：为什么不能用字符串硬加？

查询参数里如果有中文或空格，直接拼进 URL 会变成非法字节。`urllib.parse.urlencode` 会按 `application/x-www-form-urlencoded` 规则编码。本课实跑输出：

- `urlencode({"q": "珍珠奶茶 冰", "page": 1})` 得到 `q=%E7%8F%8D%E7%8F%A0%E5%A5%B6%E8%8C%B6+%E5%86%B0&page=1`——注意**空格被编码成了 `+`**，中文每个字编码成 3 个百分号十六进制字节（UTF-8 编码下每个汉字 3 字节）。
- 用 `urlsplit` 可以把完整 URL 拆成 `scheme`、`netloc`、`path` 等部件，方便程序判断域名是否合法。

相对链接拼接必须交给 `urllib.parse.urljoin(base_url, href)`，它的规则容易凭直觉写错，务必记住对照表：

| `base_url`（基准） | `href`（链接里的值） | `urljoin` 结果 | 为什么 |
|---|---|---|---|
| `http://example.com/shop/index.html` | `detail/1.html` | `http://example.com/shop/detail/1.html` | 相对路径接在**当前文件所在目录** `/shop/` 后 |
| `http://example.com/shop/` | `/api/items` | `http://example.com/api/items` | 以 `/` 开头代表**网站根目录**，丢掉 `/shop/` |
| `http://example.com/shop/` | `https://example.com/ext` | `https://example.com/ext` | 完整 URL 直接原样采用 |

如果自己写 `base_url + href` 拼接，`/shop/` 加 `/api/items` 会多出双斜杠，`index.html` 加 `detail/1.html` 会变成 `index.htmldetail/1.html` 直接 404。

### 3. `urlopen` 与响应三要素：拿到的是 `bytes` 不是 `str`

`urllib.request.urlopen(req, timeout=3)` 成功时返回一个类文件响应对象，支持 `with` 自动关闭。三个关键属性：

1. `resp.status`（也可用 `resp.getcode()`）：HTTP 状态码整数，成功为 `200`。
2. `resp.headers`：响应头对象，`headers.get("Content-Type")` 读完整类型串，`headers.get_content_charset()` 直接取解析出的字符集（例如 `charset=utf-8` 解析出 `'utf-8'`）。
3. `resp.read()`：返回**字节串 `bytes`**。网络上传输的永远是字节，要变成 Python 字符串必须先 `.decode(编码)`。

本课 `decode_text` 封装策略：先看 `headers.get_content_charset()`；若缺省回退 `"utf-8"` 并用 `utf-8-sig` 解码（这样即使响应体开头有 BOM 也能自动剥掉，和第 54 课本地读文件经验完全一致）；若服务器声明 `gbk` 等其他编码则按声明编码解码。

状态码速查（RFC 9110 分类）：

| 区间 | 含义 | 常见码 | 采集程序应对策略 |
|---|---|---|---|
| 2xx | 成功 | `200 OK` | 正常读取解析正文 |
| 3xx | 重定向/未修改 | `301`/`302`（`urllib` 默认自动跟随重定向）、`304 Not Modified` | `304` 复用本地缓存（注意会抛 `HTTPError`） |
| 4xx | 客户端错误 | `400` 参数错、`401` 未认证、`403` 拒绝访问、`404` 不存在、`429` 请求过频 | `400/401/403/404` 不重试；`429` 听 `Retry-After` 退避重试 |
| 5xx | 服务端错误 | `500` 内部错、`502` 网关错、`503` 服务不可用、`504` 网关超时 | 进入有限重试 + 指数退避 |

## 五、网络数据采集超时与异常分层：两个反直觉行为

![第55课 网络请求与数据采集 概念图解（3/6）](/images/lessons/python-algorithm/55-03.webp)

### 1. 为什么必须显式传 `timeout`？

不传 `timeout` 时，`urlopen` 用全局默认超时（通常是 `socket.getdefaulttimeout()`，默认是 `None` 即无限等待）。一旦目标服务器「接通了连接却迟迟不回话」，你的程序就会卡死在那一行，后面几百个商品永远处理不到。

注意 `timeout` 的准确含义：它限制的是**单个阻塞操作（连接建立或一次套接字读/写等待）的最长等待秒数**，不是「整个请求包含重试在内的总墙钟时间」。本课慢接口睡 `0.6` 秒，客户端设 `timeout=0.15` 秒，实测在约 `0.15` 秒处中断。

### 2. 异常分层：`HTTPError` 是 `URLError` 的儿子，顺序反了就白写

本课实测 `issubclass(urllib.error.HTTPError, urllib.error.URLError)` 为 **`True`**。这意味着：

- **错误写法 A**：先写 `except urllib.error.URLError:` 再写 `except urllib.error.HTTPError:` → 后面的 `HTTPError` 分支**永远不会执行**，404/500 全被当成「断网」处理。
- **错误写法 B**：只写 `except urllib.error.URLError:` 想兜住超时 → **抓不到读取超时**！本课在 Python 3.13.14 上真实跑出：`urlopen` 读取慢响应超时直接抛 **`TimeoutError`（消息 `'timed out'`）**，它的类型是 `TimeoutError` 而不是 `URLError`，`reason` 属性为 `None`。

正确的异常处理顺序是三层（放在同一个 `try` 下）：

1. 第一层 `except urllib.error.HTTPError as e:`：服务器**给了正式回答但状态码非 2xx**。此时 `e.code` 是状态码（404/429/503/304…），`e.headers` 能拿响应头，`e.read()` 还能读出服务器返回的错误说明正文（`HTTPError` 本身继承了文件读取接口）。
2. 第二层 `except (urllib.error.URLError, TimeoutError) as e:`：网络层故障（DNS 解析失败、连接被拒绝、套接字读写超时）。这类失败重试可能有效。
3. `urllib.error.HTTPError` 处理时还要记得关闭或读取释放（本课读取错误说明后调用 `e.close()`）。

### 3. 第三个反直觉点：304 在 `urllib` 里也会抛 `HTTPError`

RFC 9110 规定 `304 Not Modified` 不是错误，它的本意是「内容没变，用你本地缓存那份」。但在 `urllib.request` 的实现里，只要状态码不在 2xx 范围（跟随重定向逻辑不处理的非 200 段），就会走 `HTTPDefaultErrorHandler` 抛 `HTTPError`。本课实跑验证：带 `If-None-Match: "v1"` 请求时，抓到的是 `HTTPError(code=304)`，`e.headers.get("ETag")` 为 `'"v1"'`。**如果代码里只判断 `if resp.status == 304:`，这一行在 `urlopen` 下永远到不了**——必须在 `except HTTPError as e:` 里判 `if e.code == 304:`。

## 六、网络数据采集重试策略：有限重试、指数退避与 Retry-After

![第55课 网络请求与数据采集 概念图解（4/6）](/images/lessons/python-algorithm/55-04.webp)

### 1. 什么该重试，什么不该重试？

重试不是「出了错就再来一遍」，而是只对「过一会儿可能自己好」的故障出手：

- **值得重试的状态码**：`RETRYABLE_STATUS = {429, 500, 502, 503, 504}`。`429` 是限流，`503` 是临时过载，错峰后再试有机会成功。
- **绝不该重试的状态码**：`400`（参数写错）、`401`（没带凭证）、`403`（被明确拒绝）、`404`（资源不存在）。本课实测对 `/api/badreq`（永远返回 400）重试 3 次，服务器白白多收 3 次请求，合计被打 **4 次**仍失败；白名单版本只发 **1 次**就立刻抛出止损。
- **网络层超时**：偶发超时值得重试有限次数（如 `max_retries=3` 表示最多额外重试 3 次，**最多总共发 4 次请求**——一定要分清 `max_retries` 是「重试次数」不是「总尝试次数」）。
- **非幂等方法警惕**：`POST`（例如提交创建订单）如果第一次其实已经在服务器建单成功、只是响应在路上丢了，盲目重试会下两笔单！所以本课重试只对 `GET` 开放；写操作重试需要业务方提供「幂等键」配合。

### 2. 指数退避与 Retry-After 优先级

**指数退避（Exponential Backoff）** 公式：`delay = backoff_base * (2 ** (attempt - 1))`。`attempt=1` 表示第 1 次重试（前面已失败 1 次）：若 `backoff_base=0.02` 秒，三次退避分别是 `0.02`、`0.04`、`0.08` 秒。失败的人越多、大家同时一窝蜂重试，间隔翻倍越能拉开错峰（工程上还常加随机抖动 jitter，本课为了让测试数值可精确核对未开随机抖动，只记录计划退避秒数列表）。

**`Retry-After` 优先级**：如果服务器在 `429` 或 `503` 响应头里明确给了 `Retry-After`（单位秒，或 HTTP 日期格式），说明它明确告诉你「多久后再来」，应当**优先采用服务器的值**，而不是自己瞎猜。本课 `fetcher.py` 的 `parse_retry_after` 先尝试解析秒数浮点值，再尝试用 `email.utils.parsedate_to_datetime` 解析 HTTP 日期，都失败才回退指数退避。

本课实测两条分支结果对比：

- `/api/flaky`（503 不带 `Retry-After`，`backoff_base=0.02`）：第 **3** 次成功，`status=200`，`data=[1, 2, 3]`，实际记录退避序列 `[0.02, 0.04]`。
- `/api/rate`（429 带 `Retry-After: 0`，同样设 `backoff_base=0.02`）：第 **3** 次成功，退避序列变成 `[0.0, 0.0]`，证明服务器指定值覆盖了默认指数退避。

## 七、网络数据采集分页抓取：去重清洗与漏斗守恒

### 1. 分页参数模型与三种停止条件

常见 REST API 分页有两种方式：

- **页码偏移式（本课实现）**：传 `page`（第几页）与 `size`（每页条数），返回里常带 `total`（总条数）。
- **游标式（只需了解）**：传 `cursor`（上一页最后一条的不透明指针），适合超大数据集频繁变动的场景（避免翻页过程中前面插入新数据导致后面页错位漏抓）。本课不深入实现游标，知道它解决什么问题即可。

循环出口必须写全「三保险」，少一个都可能出事故：

1. **短页停止（`short_page`）**：本页返回条数 `< size`，说明后面没有下一页了。例如 `25` 条记录每页 `10` 条：第 1 页 10 条、第 2 页 10 条、第 3 页只有 5 条 `< 10`，抓到 3 页即停，**连第 4 页都不必再问**（本课实测服务器第 4 页请求数为 0）。
2. **空页停止（`empty_page`）**：本页返回 `0` 条也立刻停。为什么短页停还要空页停？如果数据总量恰好是页大小的整数倍（如 `25` 条按 `size=5` 分），第 5 页正好满 5 条属于「满页」，必须再请求第 6 页拿到 0 条才知道结束了——本课实测 `size=5` 共请求 **6 次**（第 6 页空页停），而 `size=10` 只需 **3 次**（短页停）。
3. **页数上限熔断（`max_pages`）**：如果接口有 Bug 永远返回同样的满页数据（比如忽略 `page` 参数），前两道闸都会失效！必须设 `max_pages=20` 之类硬上限，到达上限还没自然停止时以 `stop_reason="max_pages"` 熔断退出并告警，绝不死循环打到天荒地老。

### 2. 跨页去重与漏斗守恒

网络抓取很容易出现跨页重复：翻页间隙别人新上架了一条商品，把你原本在第 2 页的商品挤到了第 3 页；或者服务端分页排序不稳定。因此拿到 `raw_all` 后不能闭眼当结果，要过三道工序：

1. `clean_item` 逐条清洗：返回 `(清洗后字典 或 None, 错误原因列表)`。价格用 `Decimal` 解析，拒绝 `-3.00`、`nan`、`inf`、非数字字符串；库存必须为非负整数。
2. 字典按 `id` 去重：第一次见到放进 `valid[c["id"]]`；第二次见到 ID 已在 `valid` 里，计入 `duplicate_count`（保持第一条不重复累加金额）。
3. **漏斗守恒断言**：`原始抓取条数 == 有效唯一 + 坏记录数 + 重复记录数`。本课实测为：

`原始 25 = 有效唯一 23 + 坏记录 1 + 重复 1 -> True`

清洗后的 23 条唯一有效商品合计金额 **`547.50` 元**、库存合计 **`554` 杯**（金额用 `Decimal("0.00")` 起步累加，杜绝 `float` 累加产生 `547.5000000000001` 之类的尾差）。坏记录 `P023`（价格 `-3.00`）被单独记入坏行明细，绝不悄悄改成 0 元混进有效账。

## 八、网络数据采集之 HTML 解析：链接提取与相对路径拼接

### 1. 为什么不用正则抓 `<a href>`？

真实网页 HTML 里，`href` 有时用双引号有时用单引号；属性顺序会变（`class="btn" href="..."`）；标签内会换行；`<a>` 里面还嵌套 `<span>` 图片或图标文字；文本里写 `&amp;` 表示 `&`。用 `<a href="(.*?)">(.*?)</a>` 这种正则硬匹配，遇到 `class` 在前或内部换行嵌套就会漏抓或抓错，维护成本极高。

Python 标准库自带**基于事件的 HTML 解析器 `html.parser.HTMLParser`**：你继承它并实现三个回调方法，它会顺着标签流按事件通知你：

- `handle_starttag(tag, attrs)`：遇到开始标签，`tag` 是小写标签名，`attrs` 是 `[(属性名, 属性值), ...]` 列表（用 `dict(attrs)` 取 `href` 很方便，HTMLParser 会自动把属性里的实体如 `&amp;` 还原成 `&`）。
- `handle_data(data)`：遇到标签之间的纯文本。
- `handle_endtag(tag)`：遇到结束标签。

本课 `ProductLinkParser` 用一个栈 `self.stack` 记录当前打开的 `<a>`：进入 `<a>` 压栈，读到文字 `handle_data` 追加到栈顶缓冲，遇到内层 `<span>` 时普通文字照样进栈顶缓冲，遇到 `</a>` 弹栈并合并文字（`" ".join("".join(parts).split())` 压缩多余空白），初始化时传 `convert_charrefs=True` 让文本里的 `&amp;` 自动变成 `&`。

本课 `/shop/` 页面含 5 个 `<a>` 标签，提取结果过滤掉 `javascript:void(0)` 和 `#top` 后剩 **3 条**合法链接：

1. `detail/1.html` → `urljoin` 拼成 `http://127.0.0.1:端口/shop/detail/1.html`，文本为 `草莓 奶盖 & 脆啵啵`（内部 `<span>` 标签被忽略但文字完整保留，`&amp;` 还原为 `&`）。
2. `/shop/detail/2.html` → 拼成 `http://127.0.0.1:端口/shop/detail/2.html`（`class` 属性写在 `href` 前面也照样正确解析）。
3. `https://example.com/ext` → 原样保留完整外链。

### 2. 抓取 HTML 页面的额外边界

- 只提取**公开且允许抓取**的页面链接，不自动跟随并抓进登录后后台、支付页或隐私页。
- 对提取到的 URL 先检查 `urlsplit(u).scheme in ("http", "https")` 且 `netloc` 非空，再进入待抓取队列；并去重（本课用 `seen` 集合去重保序），避免同一个链接反复出现在导航栏导致重复抓同一个页面。

## 九、网络数据采集合规与缓存：robots、限速与 ETag

![第55课 网络请求与数据采集 概念图解（5/6）](/images/lessons/python-algorithm/55-05.webp)

### 1. robots.txt：网站的「门口告示牌」

`robots.txt` 是放在网站根目录下的纯文本文件（遵循 IETF **RFC 9309** Robots Exclusion Protocol），用 `User-agent` 指定针对哪种爬虫、`Disallow` 列出禁止路径、`Allow` 列出放行路径。Python 标准库 `urllib.robotparser.RobotFileParser` 专门解析它：

- 方式一：实例化后 `rp.set_url(base_url + "/robots.txt")` 再 `rp.read()`（本课主脚本第 4 段用此法演示官方简洁写法）。
- 方式二（工程包 `RobotsPolicy` 用此法）：用自己的 `HttpFetcher` 把 `robots.txt` 内容抓下来，再调 `rp.parse(text.splitlines())` 解析——好处是**下载 robots.txt 本身也走你的超时、重试与代理控制逻辑**。

判断规则：`rp.can_fetch(user_agent, url)` 返回 `True`/`False`。**正确顺序永远是先判断 `allowed` 再发请求**：本课实测 `/private/secret` 的 `can_fetch` 为 `False`，程序根本没去请求它，服务器计数器里 `/private/secret` 的实际命中次数为 **0**；而 `/api/items` 为 `True`。

> **合规边界三底线（必须内化）**：
> 1. robots.txt 是网站对爬虫的偏好声明，**不等于法律授权，也不替代服务条款**。抓公开数据前仍需阅读平台服务条款与适用法律法规；不绕过登录验证、不破解验证码、不抓取或倒卖个人隐私数据。
> 2. robots 允许 ≠ 可以无限并发猛刷。必须设置请求间隔（`min_interval`），控制 QPS（每秒请求数），避开对方业务高峰。
> 3. 本项目所有演示请求全部打在本地 `127.0.0.1` 临时本地服务器上，不对外部真实网站做任何压力测试。

### 2. 礼貌限速：`min_interval` 的实现

在客户端维护 `last_request_ts`（上一次发请求结束时的 `time.monotonic()` 单调时钟读数，单调时钟不受系统改时间影响）。发新请求前计算 `wait = min_interval - (now - last_request_ts)`，若 `wait > 0` 就 `time.sleep(wait)`。

本课设 `min_interval=0.03`（30 毫秒）连续请求 3 次，服务器端记录相邻两次收到请求的真实时间戳间隔均 ≥ `28ms`（实测如 `[44.5, 47.0]` 毫秒——比下限略高是线程调度正常抖动，方向保证「至少间隔这么久」，绝不会比设定值更快）。

### 3. ETag 条件请求缓存：让服务器说「没变」

`ETag`（实体标签）是服务器给某份资源内容发的一个版本指纹（如 `"v1"`）。客户端第一次下载保存 `{etag, body}`；下一次请求时在请求头里带 `If-None-Match: <上次的etag>`：

- 内容没变 → 服务器回 `304 Not Modified`，**响应体为 0 字节**（不用重传正文！）。前面讲过，`urllib` 会抛 `HTTPError(code=304)`，我们的 `EtagCache.get` 在 `except HTTPError` 里识别 `e.code == 304 and url in self.store`，关闭 `e` 后直接返回本地缓存的 `body` 并标记「来自缓存」。
- 内容变了 → 服务器回 `200 OK` 与新 `ETag`、新正文，更新缓存。

本课实测：`/api/etag` 首次返回 `200`、正文 **628 字节**；第二次命中 `304`，网络响应体为 **0 字节**（省 100% 正文流量），本地取出的缓存字节与首次**完全一致**。如果目标服务不支持 ETag，也可以对响应算 SHA-256 指纹，落盘前比对内容没变就不重写文件（本课落盘模块已天然做到字节级幂等）。

## 十、网络数据采集完整 Python 实现与多模块工程结构

### 1. 两套代码的关系与模块职责

本课交付两套互相验证的代码：

- **自包含主教学脚本** `第55课_网络请求与数据采集.py`（本页底部下载卡片可下载）：一个文件自带演示 HTTP 服务器与全部工具函数，6 段顺序讲完原理，直接 `python 第55课_网络请求与数据采集.py` 就能跑通并落盘。
- **多模块工程包** `web_collector` 工程包（模块源码见正文与工程包）：把逻辑拆成职责单一的模块，附带 `unittest` 集成测试（10 个用例，在临时目录中运行，不污染正式产物）。工程包的 `test_10` 会直接读取主脚本落盘的 `summary.json` 做交叉断言，保证两套实现的关键指标完全一致。

| 文件 | 职责 |
|---|---|
| `demo_server.py` | 本地 `ThreadingHTTPServer` 演示服务：分页 API、503/429/400/慢接口、ETag 304、robots、HTML、隐私目录 |
| `fetcher.py` | `HttpFetcher`（超时、限速、状态码白名单重试、指数退避、`Retry-After`、关闭连接）、`decode_body`、`fetch_json` |
| `parser.py` | `clean_item`（`Decimal` 清洗校验）、`LinkParser(HTMLParser)`、`extract_links` |
| `pager.py` | `fetch_all_pages`：短页/空页停止 + `max_pages` 熔断 |
| `policy.py` | `RobotsPolicy`（robots 下载与判断）、`EtagCache`（`If-None-Match` 与 304 缓存复用） |
| `storage.py` | `safe_cell` 防注入、`row_to_flat`、`save_idempotent`（按 id 合并幂等重写 CSV/JSON） |
| `pipeline.py` / `main.py` | 端到端流水线编排与命令行入口（`python -m web_collector.main`） |
| `test_web_collector.py` | 10 个 `unittest` 用例：URL 编码、编码回退、404 读体、503/429 重试、退避序列、400 不重试与超时、分页漏斗、HTML 与 robots、ETag 与防注入、流水线幂等与主脚本交叉核对 |

### 2. 工程包核心模块源码（从磁盘文件直接读取注入，未手抄）

#### （1）`fetcher.py` 完整源码

```python
"""HTTP 抓取器：超时、编码解析、按状态码白名单重试、指数退避与 Retry-After、礼貌限速。"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})

def parse_retry_after(value: str | None, default_delay: float) -> float:
    """解析 Retry-After 头：支持秒数与 HTTP 日期；缺失或非法时回退到指数退避值。"""
    if value is None or not str(value).strip():
        return max(0.0, float(default_delay))
    s = str(value).strip()
    try:
        return max(0.0, float(s))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(s)
        return max(0.0, dt.timestamp() - time.time())
    except (TypeError, ValueError, OverflowError):
        return max(0.0, float(default_delay))

class HttpFetcher:
    def __init__(self, timeout: float = 5.0, max_retries: int = 3, backoff_base: float = 0.2,
                 min_interval: float = 0.0, user_agent: str = "Lesson55Collector/1.0",
                 opener=None):
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.min_interval = min_interval
        self.user_agent = user_agent
        # 显式置空代理：本地 127.0.0.1 测试与受控采集避免被环境代理变量劫持
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.sleeps: list[tuple[str, float]] = []  # (类型, 计划睡眠秒数) 实测记录，便于精确核对
        self.retry_sleeps: list[float] = []
        self.last_request_ts: float | None = None
        self.total_requests = 0

    def _sleep(self, seconds: float, kind: str) -> None:
        sec = max(0.0, round(float(seconds), 4))
        self.sleeps.append((kind, sec))
        if sec > 0:
            time.sleep(sec)

    def fetch(self, url: str, headers: dict | None = None) -> dict:
        """发起一次 GET（含受控重试），成功返回 status/url/body/headers/attempts；失败抛最后异常。

        注意异常层级：
        - HTTPError 继承自 URLError（issubclass(HTTPError, URLError) 为 True），必须先单独捕获；
        - 读取响应超时在本机 Python 3.13 实测直接抛 TimeoutError（不是 URLError 子类），必须一并捕获。
        """
        hdrs = {"User-Agent": self.user_agent,
                "Accept": "application/json, text/html;q=0.9, */*;q=0.5"}
        if headers:
            hdrs.update(headers)

        for attempt in range(1, self.max_retries + 2):
            if self.min_interval > 0 and self.last_request_ts is not None:
                wait = self.min_interval - (time.monotonic() - self.last_request_ts)
                if wait > 0:
                    self._sleep(wait, "rate_limit")

            try:
                self.total_requests += 1
                req = urllib.request.Request(url, headers=hdrs, method="GET")
                resp = self.opener.open(req, timeout=self.timeout)
                self.last_request_ts = time.monotonic()
                with resp:
                    body = resp.read()
                    return {
                        "status": resp.status,
                        "url": resp.geturl(),
                        "body": body,
                        "headers": resp.headers,
                        "attempts": attempt,
                    }
            except urllib.error.HTTPError as e:
                self.last_request_ts = time.monotonic()
                if e.code not in RETRYABLE_STATUS or attempt > self.max_retries:
                    raise
                # HTTPError 本身可当作响应文件读取（读完即关闭，重试不需要旧正文，但关闭是好习惯）
                e.close()
                default_delay = self.backoff_base * (2 ** (attempt - 1))
                delay = parse_retry_after(e.headers.get("Retry-After"), default_delay)
                self._sleep(delay, "retry")
                self.retry_sleeps.append(round(delay, 4))
            except (urllib.error.URLError, TimeoutError):
                self.last_request_ts = time.monotonic()
                if attempt > self.max_retries:
                    raise
                delay = self.backoff_base * (2 ** (attempt - 1))
                self._sleep(delay, "retry")
                self.retry_sleeps.append(round(delay, 4))

        raise RuntimeError("unreachable retry loop end")

def decode_body(body: bytes, headers) -> str:
    """按 HTTP Content-Type 的 charset 解码，缺省回退 utf-8（并兼容 BOM utf-8-sig）。"""
    charset = headers.get_content_charset() or "utf-8"
    if charset.lower() in ("utf-8", "utf8"):
        return body.decode("utf-8-sig")
    return body.decode(charset)

def fetch_json(fetcher: HttpFetcher, url: str) -> tuple[dict | list, int]:
    r = fetcher.fetch(url, headers={"Accept": "application/json"})
    text = decode_body(r["body"], r["headers"])
    return json.loads(text), r["attempts"]
```

#### （2）`parser.py` 完整源码

```python
"""字段清洗（Decimal 金额与正数校验）与标准库 HTMLParser 链接提取。"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

ID_RE = re.compile(r"^P\d{3}$")

def clean_item(raw: dict) -> tuple[dict | None, list[str]]:
    """把单条原始记录清洗为标准字典；返回 (清洗结果或 None, 错误原因列表)。不抛异常中断整批。"""
    errs: list[str] = []
    if not isinstance(raw, dict):
        return None, ["记录不是字典对象"]

    rid = str(raw.get("id") or "").strip()
    if not ID_RE.match(rid):
        errs.append("id 格式非法: %r" % raw.get("id"))

    name = str(raw.get("name") or "").strip()
    if not name:
        errs.append("name 为空")

    price_val = None
    try:
        price_val = Decimal(str(raw.get("price")))
        if not price_val.is_finite() or price_val <= 0:
            errs.append("price 非正数或非有限值: %s" % raw.get("price"))
    except (InvalidOperation, ValueError):
        errs.append("price 不是合法数字: %r" % raw.get("price"))

    stock_val = None
    try:
        stock_dec = Decimal(str(raw.get("stock")))
        if not stock_dec.is_finite() or stock_dec != stock_dec.to_integral_value() or stock_dec < 0:
            errs.append("stock 不是非负整数: %s" % raw.get("stock"))
        else:
            stock_val = int(stock_dec)
    except (InvalidOperation, ValueError):
        errs.append("stock 不是合法数字: %r" % raw.get("stock"))

    if errs:
        return None, errs
    return {"id": rid, "name": name, "price": price_val, "stock": stock_val}, []

class LinkParser(HTMLParser):
    """继承 HTMLParser 按标签事件提取 <a> 的 href 与内部纯文本，自动处理嵌套标签与 &amp;。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._stack: list[list] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            attr_dict = dict(attrs)
            self._stack.append([attr_dict.get("href") or "", []])

    def handle_data(self, data: str) -> None:
        if self._stack:
            self._stack[-1][1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._stack:
            href, parts = self._stack.pop()
            text = " ".join("".join(parts).split())
            self.links.append((href, text))

def extract_links(html_text: str, base_url: str) -> list[tuple[str, str]]:
    """返回 (绝对 URL, 链接文本) 列表，过滤 javascript/mailto/纯锚点，并用 urljoin 拼接相对路径。"""
    lp = LinkParser()
    lp.feed(html_text)
    lp.close()
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for href, text in lp.links:
        href = href.strip()
        if not href or href.startswith("#"):
            continue
        absolute = urljoin(base_url, href)
        parts = urlsplit(absolute)
        if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
            continue
        if absolute not in seen:
            seen.add(absolute)
            out.append((absolute, text))
    return out
```

#### （3）`pipeline.py` 完整源码

```python
"""端到端采集流水线：robots 检查 → 分页抓取 → 清洗去重 → 漏斗对账 → ETag 缓存 → 幂等落盘。"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode, urljoin

from .fetcher import HttpFetcher, fetch_json
from .pager import fetch_all_pages
from .parser import clean_item
from .policy import EtagCache, RobotsPolicy
from .storage import save_idempotent

def run_pipeline(base_url: str, out_dir: str | Path, page_size: int = 10, min_interval: float = 0.0
                 ) -> dict:
    fetcher = HttpFetcher(timeout=3.0, max_retries=2, backoff_base=0.02,
                          min_interval=min_interval, user_agent="Lesson55Collector/1.0")

    # 1. 先读 robots.txt，不请求被禁路径
    rp = RobotsPolicy(fetcher)
    rp.load(base_url)
    private_url = base_url.rstrip("/") + "/private/secret"
    private_allowed = rp.allowed(private_url)
    assert not private_allowed, "robots.txt 应禁止 /private/"

    # 2. 分页拉取（URL 参数必须带 page 与 size）
    def fetch_page(p: int) -> list:
        url = base_url.rstrip("/") + "/api/items?" + urlencode({"page": p, "size": page_size})
        data, _ = fetch_json(fetcher, url)
        return data["items"]

    raw_items, pages, stop_reason = fetch_all_pages(fetch_page, page_size, max_pages=10)

    # 3. 清洗 + 按 ID 去重 + 漏斗守恒
    valid: dict[str, dict] = {}
    rejected: list[dict] = []
    duplicate_count = 0
    for r in raw_items:
        c, errs = clean_item(r)
        if c is None:
            rejected.append({"raw_id": r.get("id"), "errors": errs})
        elif c["id"] in valid:
            duplicate_count += 1
        else:
            valid[c["id"]] = c

    clean_rows = [valid[k] for k in sorted(valid)]
    assert len(raw_items) == len(clean_rows) + len(rejected) + duplicate_count, "漏斗不守恒"

    # 4. 幂等落盘
    save_info = save_idempotent(out_dir, clean_rows)

    # 5. ETag 条件请求缓存两次：第一次 200 下载，第二次 304 本地命中
    cache = EtagCache()
    etag_url = urljoin(base_url.rstrip("/") + "/", "api/etag")
    b1, from_cache1 = cache.get(fetcher, etag_url)
    b2, from_cache2 = cache.get(fetcher, etag_url)
    assert b1 == b2 and not from_cache1 and from_cache2

    total_amount = sum((r["price"] for r in clean_rows), Decimal("0.00"))
    total_stock = sum(r["stock"] for r in clean_rows)

    summary = {
        "pages_fetched": pages,
        "stop_reason": stop_reason,
        "raw_count": len(raw_items),
        "valid_unique": len(clean_rows),
        "rejected": len(rejected),
        "duplicates": duplicate_count,
        "funnel_ok": len(raw_items) == len(clean_rows) + len(rejected) + duplicate_count,
        "total_amount": format(total_amount, ".2f"),
        "total_stock": total_stock,
        "private_allowed_by_robots": private_allowed,
        "etag_second_from_cache": from_cache2,
        "save": {k: v for k, v in save_info.items() if not k.endswith("_path")},
    }
    (Path(out_dir) / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary
```

其余模块（`pager.py` 与 `storage.py` 全文较短，也一并列出便于独立阅读）：

#### （4）`pager.py` 与 `storage.py` 完整源码

```python
"""分页抓取控制器：短页/空页终止条件 + max_pages 安全熔断，防止死循环。"""

from __future__ import annotations

from collections.abc import Callable

def fetch_all_pages(fetch_page: Callable[[int], list], page_size: int, max_pages: int = 20
                    ) -> tuple[list, int, str]:
    """循环拉取分页。返回 (所有原始条目, 实际请求页数, 停止原因)。"""
    all_raw: list = []
    pages_fetched = 0
    stop_reason = "max_pages"
    for page in range(1, max_pages + 1):
        items = fetch_page(page)
        pages_fetched += 1
        all_raw.extend(items)
        if len(items) == 0:
            stop_reason = "empty_page"
            break
        if len(items) < page_size:
            stop_reason = "short_page"
            break
    return all_raw, pages_fetched, stop_reason

"""安全落盘：CSV（BOM + 防公式注入）、JSON（Decimal 字符串保精度）、幂等合并与断点清单。"""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path

def safe_cell(v) -> str:
    s = "" if v is None else str(v)
    if s.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + s
    return s

def row_to_flat(row: dict) -> dict:
    price = row["price"]
    return {
        "id": row["id"],
        "name": row["name"],
        "price": format(price, ".2f") if isinstance(price, Decimal) else str(price),
        "stock": int(row["stock"]),
    }

def save_idempotent(out_dir: str | Path, new_rows: list[dict], filename_stem: str = "clean_products"
                    ) -> dict:
    """按 id 合并新旧记录（字典去重保唯一）并重写 CSV/JSON，返回本次新增与累计统计。

    幂等保证：同一批数据跑第二遍，输出 CSV/JSON 文件字节（sha256）完全一致。
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / (filename_stem + ".csv")
    json_path = out / (filename_stem + ".json")

    merged: dict[str, dict] = {}
    if json_path.exists():
        for old in json.loads(json_path.read_text(encoding="utf-8")):
            merged[old["id"]] = old
    before_ids = set(merged)

    for r in new_rows:
        merged[r["id"]] = r

    ordered = [merged[k] for k in sorted(merged)]
    flat = [row_to_flat(r) for r in ordered]

    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "price", "stock"])
        w.writeheader()
        for row in flat:
            w.writerow({k: safe_cell(v) for k, v in row.items()})

    json_path.write_text(
        json.dumps(flat, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    added = len(set(merged) - before_ids)
    return {
        "added_this_run": added,
        "skipped_existing": len(new_rows) - sum(1 for r in new_rows if r["id"] not in before_ids),
        "total_rows": len(ordered),
        "csv_path": str(csv_path),
        "json_path": str(json_path),
    }
```

### 3. 主教学脚本完整源码（自包含 6 段）

```python
"""
第 55 课：网络请求与数据采集程序（自包含主教学脚本，仅用 Python 标准库）

运行命令（在脚本所在目录）：
    python 第55课_网络请求与数据采集.py

说明：
1. 本脚本自带一个运行在 127.0.0.1 随机端口的本地真实 HTTP 演示服务器（ThreadingHTTPServer），
   不访问外网第三方网站，所有 200/400/404/429/503/超时/304/robots.txt 分支均由真实 TCP+HTTP 交互触发；
2. 全程用 urllib.request / urllib.parse / urllib.error / urllib.robotparser / html.parser / json / csv / decimal 完成；
3. 第 6 段做三错误隔离实测（1 崩溃 + 2 静默），并用 assert 验证正解。
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import Counter
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[3]
OUT_DIR = WORKSPACE / "算法" / "综合实战" / "文档" / "第55课_网络采集输出"
PAGE_SIZE = 10
MAX_RETRIES = 3
BACKOFF_BASE = 0.02
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

def make_demo_items() -> list[dict]:
    items = []
    for i in range(1, 25):
        price = (Decimal("10.00") + Decimal("1.25") * (i - 1)).quantize(Decimal("0.01"))
        items.append({"id": "P%03d" % i, "name": "饮品%02d号" % i,
                      "price": format(price, "f"), "stock": i * 2})
    raw = items[:22]                                  # P001..P022 正常
    raw.append({"id": "P023", "name": "坏价测试饮品", "price": "-3.00", "stock": 46})  # 坏价
    raw.append(dict(items[10]))                       # P011 跨页重复
    raw.append(dict(items[23]))                       # P024 正常
    return raw

RAW_ITEMS = make_demo_items()

class DemoHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass  # 客户端超时断开后服务端写失败属预期（含 WinError 10053 ConnectionAbortedError）

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        self.server.hits[path] += 1
        self.server.times.append((time.monotonic(), path))

        if path == "/robots.txt":
            self.reply(200, b"User-agent: *\nDisallow: /private/\nAllow: /\n", "text/plain; charset=utf-8")
        elif path == "/private/secret":
            self.reply(200, b'{"secret":"private"}')
        elif path == "/api/items":
            page = int(qs.get("page", ["1"])[0])
            size = int(qs.get("size", ["10"])[0])
            if page < 1 or size < 1:
                self.reply(400, b'{"error":"page and size must be >= 1"}')
                return
            chunk = RAW_ITEMS[(page - 1) * size: page * size]
            payload = {"page": page, "size": size, "total": len(RAW_ITEMS), "items": chunk}
            self.reply(200, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/flaky":
            if self.server.hits[path] <= 2:
                self.reply(503, b'{"error":"service overloaded"}')
            else:
                self.reply(200, b'{"ok":true,"data":[1,2,3]}')
        elif path == "/api/rate":
            if self.server.hits[path] <= 2:
                self.reply(429, b'{"error":"too many requests"}', extra={"Retry-After": "0"})
            else:
                self.reply(200, b'{"ok":true,"passed":true}')
        elif path == "/api/badreq":
            self.reply(400, b'{"error":"invalid parameter page"}')
        elif path == "/api/slow":
            time.sleep(0.6)
            self.reply(200, b'{"ok":true,"slow":true}')
        elif path == "/api/etag":
            body = json.dumps({"version": 1, "notice": "带缓存标签的公告内容" * 20},
                              ensure_ascii=False).encode("utf-8")
            if self.headers.get("If-None-Match") == '"v1"':
                self.reply(304, b"", extra={"ETag": '"v1"'})
            else:
                self.reply(200, body, extra={"ETag": '"v1"'})
        elif path in ("/shop/", "/shop/index.html"):
            html = ('<html><body>'
                    '<a href="detail/1.html">草莓 <span>奶盖</span> &amp; 脆啵啵</a>'
                    '<a class="btn" href="/shop/detail/2.html" title="冰饮">冰美式详情</a>'
                    '<a href="https://example.com/ext">外部权威参考</a>'
                    '<a href="javascript:void(0)">点我弹窗</a>'
                    '<a href="#top">回到顶部</a>'
                    '</body></html>')
            self.reply(200, html.encode("utf-8"), "text/html; charset=utf-8")
        else:
            self.reply(404, json.dumps({"error": "not found", "path": path}).encode("utf-8"))

def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), DemoHandler)
    srv.daemon_threads = True
    srv.hits = Counter()
    srv.times = []
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

RETRY_SLEEP_LOG = []
RATE_SLEEP_LOG = []
LAST_REQ_TS = [None]

def http_get(url, headers=None, timeout=3.0, max_retries=MAX_RETRIES, backoff_base=BACKOFF_BASE,
             min_interval=0.0, retry_whitelist=RETRYABLE_STATUS):
    """带超时、礼貌限速、白名单状态码重试的 GET 请求；成功返回响应字典，最终失败抛原异常。"""
    hdrs = {"User-Agent": "Lesson55Collector/1.0",
            "Accept": "application/json, text/html;q=0.9, */*;q=0.5"}
    if headers:
        hdrs.update(headers)

    for attempt in range(1, max_retries + 2):
        # 礼貌限速：与上一次请求至少间隔 min_interval 秒
        if min_interval > 0 and LAST_REQ_TS[0] is not None:
            wait = min_interval - (time.monotonic() - LAST_REQ_TS[0])
            if wait > 0:
                RATE_SLEEP_LOG.append(round(wait, 4))
                time.sleep(wait)

        try:
            req = urllib.request.Request(url, headers=hdrs, method="GET")
            resp = OPENER.open(req, timeout=timeout)
            LAST_REQ_TS[0] = time.monotonic()
            with resp:
                return {"status": resp.status, "url": resp.geturl(),
                        "headers": resp.headers, "body": resp.read(), "attempts": attempt}
        except urllib.error.HTTPError as e:  # 注意：HTTPError 是 URLError 的子类，必须先抓！
            LAST_REQ_TS[0] = time.monotonic()
            if e.code not in retry_whitelist or attempt > max_retries:
                raise
            ra = e.headers.get("Retry-After") if e.headers else None
            e.close()
            # Retry-After 优先；缺省用指数退避 backoff_base * 2^(n-1)
            delay = float(ra) if ra is not None and ra.strip() else backoff_base * (2 ** (attempt - 1))
            RETRY_SLEEP_LOG.append(round(delay, 4))
            if delay > 0:
                time.sleep(delay)
        except (urllib.error.URLError, TimeoutError) as e:
            # Python 3.13 实测：读取超时直接抛 TimeoutError('timed out')，连接错误抛 URLError
            LAST_REQ_TS[0] = time.monotonic()
            if attempt > max_retries:
                raise
            delay = backoff_base * (2 ** (attempt - 1))
            RETRY_SLEEP_LOG.append(round(delay, 4))
            time.sleep(delay)
    raise RuntimeError("unreachable")

def decode_text(body: bytes, headers) -> str:
    """优先按响应头 charset 解码；utf-8 默认兼容剥 BOM（utf-8-sig）。"""
    charset = headers.get_content_charset() or "utf-8"
    return body.decode("utf-8-sig" if charset.lower() in ("utf-8", "utf8") else charset)

def get_json(url: str) -> dict:
    r = http_get(url, headers={"Accept": "application/json"})
    return json.loads(decode_text(r["body"], r["headers"]))

def clean_record(raw: dict):
    """清洗单条商品：金额用 Decimal 且必须为正有限数，库存为非负整数。返回 (dict|None, 错误列表)。"""
    errs = []
    rid = str(raw.get("id") or "").strip()
    name = str(raw.get("name") or "").strip()
    if not (len(rid) == 4 and rid.startswith("P") and rid[1:].isdigit()):
        errs.append("id 格式非法")
    if not name:
        errs.append("name 为空")
    price = None
    try:
        price = Decimal(str(raw.get("price")))
        if not price.is_finite() or price <= 0:
            errs.append("price 非正有限数")
    except (InvalidOperation, ValueError):
        errs.append("price 非数字")
    stock = None
    try:
        sd = Decimal(str(raw.get("stock")))
        if sd == sd.to_integral_value() and sd >= 0 and sd.is_finite():
            stock = int(sd)
        else:
            errs.append("stock 非非负整数")
    except (InvalidOperation, ValueError):
        errs.append("stock 非数字")
    if errs:
        return None, errs
    return {"id": rid, "name": name, "price": price, "stock": stock}, []

def crawl_pages(base_url: str, page_size: int = PAGE_SIZE, max_pages: int = 20):
    """分页抓取：直到短页（不足 page_size）或空页停止，max_pages 兜底熔断。"""
    raw_all, pages, stop = [], 0, "max_pages"
    for page in range(1, max_pages + 1):
        qs = urllib.parse.urlencode({"page": page, "size": page_size})
        data = get_json(base_url + "/api/items?" + qs)
        items = data["items"]
        pages += 1
        raw_all.extend(items)
        if len(items) == 0:
            stop = "empty_page"
            break
        if len(items) < page_size:
            stop = "short_page"
            break
    return raw_all, pages, stop

class ProductLinkParser(HTMLParser):
    """用标准库 HTMLParser 按标签事件收集 <a href>，支持内部嵌套标签与 &amp; 实体。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.stack.append([dict(attrs).get("href") or "", []])

    def handle_data(self, data):
        if self.stack:
            self.stack[-1][1].append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.stack:
            href, parts = self.stack.pop()
            self.links.append((href, " ".join("".join(parts).split())))

def extract_links(html: str, base_url: str) -> list[tuple[str, str]]:
    p = ProductLinkParser()
    p.feed(html)
    p.close()
    out, seen = [], set()
    for href, text in p.links:
        href = href.strip()
        if not href or href.startswith("#"):
            continue
        u = urllib.parse.urljoin(base_url, href)
        sp = urllib.parse.urlsplit(u)
        if sp.scheme in ("http", "https") and sp.netloc and u not in seen:
            seen.add(u)
            out.append((u, text))
    return out

def safe_cell(v) -> str:
    s = str(v)
    return ("'" + s) if s.lstrip().startswith(("=", "+", "-", "@")) else s

def write_products_idempotent(out_dir: Path, rows: list[dict]) -> dict:
    """按 id 合并新旧记录并原子重写 CSV/JSON：重跑结果字节级幂等。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_p = out_dir / "clean_products.csv"
    json_p = out_dir / "clean_products.json"
    merged = {}
    if json_p.exists():
        for old in json.loads(json_p.read_text(encoding="utf-8")):
            merged[old["id"]] = old
    old_ids = set(merged)
    for r in rows:
        merged[r["id"]] = r
    ordered = []
    for k in sorted(merged):
        r = merged[k]
        ordered.append({"id": r["id"], "name": r["name"],
                        "price": format(r["price"], ".2f") if isinstance(r["price"], Decimal) else str(r["price"]),
                        "stock": int(r["stock"])})
    with open(csv_p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "name", "price", "stock"])
        w.writeheader()
        for row in ordered:
            w.writerow({k: safe_cell(v) for k, v in row.items()})
    json_p.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"added_this_run": len(set(merged) - old_ids),
            "skipped_existing": sum(1 for r in rows if r["id"] in old_ids),
            "total_rows": len(ordered)}

def pipeline_once(base_url: str, out_dir: Path) -> dict:
    rp = urllib.robotparser.RobotFileParser()
    r_robots = http_get(base_url + "/robots.txt")
    rp.parse(decode_text(r_robots["body"], r_robots["headers"]).splitlines())
    raw_all, pages, stop = crawl_pages(base_url)
    valid, bad, dup = {}, [], 0
    for item in raw_all:
        c, errs = clean_record(item)
        if c is None:
            bad.append((item.get("id"), errs))
        elif c["id"] in valid:
            dup += 1
        else:
            valid[c["id"]] = c
    rows = [valid[k] for k in sorted(valid)]
    save_info = write_products_idempotent(out_dir, rows)
    amount = sum((r["price"] for r in rows), Decimal("0.00"))
    stock = sum(r["stock"] for r in rows)
    return {
        "pages_fetched": pages, "stop_reason": stop, "raw_count": len(raw_all),
        "valid_unique": len(rows), "rejected": len(bad), "duplicates": dup,
        "total_amount": format(amount, ".2f"), "total_stock": stock,
        "robots_blocks_private": not rp.can_fetch("Lesson55Collector/1.0", base_url + "/private/secret"),
        "save": save_info, "rejected_detail": bad,
    }

def main():
    srv, base = start_server()
    try:
        print("=" * 72)
        print("第 55 课 网络请求与数据采集程序（本地真实 HTTP 服务 base = %s）" % base)
        print("=" * 72)

        # ---------- 第 1 段：URL 编码、请求三要素与编码解析 ----------
        print("\n【第 1 段】URL 编码与 HTTP 响应三要素")
        q = urllib.parse.urlencode({"q": "珍珠奶茶 冰", "page": 1})
        sp = urllib.parse.urlsplit("https://example.com:443/api/items?" + q)
        print("urlencode 结果:", q)
        print("urlsplit 拆解:", sp.scheme, sp.netloc, sp.path)
        print("urljoin 相对拼接:", urllib.parse.urljoin("http://example.com/shop/index.html", "detail/1.html"))
        print("urljoin 根路径:", urllib.parse.urljoin("http://example.com/shop/", "/api/items"))

        req = urllib.request.Request(base + "/api/items?" + urllib.parse.urlencode({"page": 1, "size": 10}),
                                     headers={"User-Agent": "Lesson55Collector/1.0"}, method="GET")
        with OPENER.open(req, timeout=3.0) as resp:
            raw_body = resp.read()
            print("响应状态码:", resp.status, "Content-Type:", resp.headers.get("Content-Type"),
                  "charset:", resp.headers.get_content_charset(), "字节数:", len(raw_body))
            page1 = json.loads(decode_text(raw_body, resp.headers))
            print("JSON 解析: page=%s total=%s 本页条数=%d 首条=%s 单价=%s" % (
                page1["page"], page1["total"], len(page1["items"]),
                page1["items"][0]["id"] + " " + page1["items"][0]["name"], page1["items"][0]["price"]))

        # ---------- 第 2 段：超时、异常分层与重试退避 ----------
        print("\n【第 2 段】超时、异常分层与重试退避")
        print("异常继承关系: issubclass(HTTPError, URLError) =", issubclass(urllib.error.HTTPError, urllib.error.URLError))

        # 404 正解：捕获 HTTPError，读 e.code 与 e.read() 的错误说明
        try:
            http_get(base + "/api/no_such_endpoint", max_retries=3)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8")
            e.close()
            print("404 捕获: e.code=%d Retry次数=%d 错误正文=%s" % (e.code, len(RETRY_SLEEP_LOG), detail))
        print("404 属 4xx 不在重试白名单，实际重试睡眠记录:", RETRY_SLEEP_LOG)

        # 慢接口超时：timeout=0.15s，接口睡 0.6s
        try:
            http_get(base + "/api/slow", timeout=0.15, max_retries=0)
        except Exception as e:
            print("超时实测: 捕获异常类型=%s 消息=%r（不是 URLError，Python 3.13 直接抛 TimeoutError）" % (
                type(e).__name__, str(e)))

        # 503 两次后恢复（无 Retry-After，走指数退避）
        RETRY_SLEEP_LOG.clear()
        r_flaky = http_get(base + "/api/flaky", backoff_base=0.02)
        data_flaky = json.loads(decode_text(r_flaky["body"], r_flaky["headers"]))
        print("503 退避重试: 第 %d 次成功 status=%d data=%s 退避序列=%s" % (
            r_flaky["attempts"], r_flaky["status"], data_flaky["data"], RETRY_SLEEP_LOG))

        # 429 限流带 Retry-After: 0（优先听服务器指定等待秒数）
        RETRY_SLEEP_LOG.clear()
        r_rate = http_get(base + "/api/rate", backoff_base=0.02)
        print("429 Retry-After: 第 %d 次成功 status=%d 退避序列=%s（服从 Retry-After=0 而非 0.02/0.04）" % (
            r_rate["attempts"], r_rate["status"], RETRY_SLEEP_LOG))

        # ---------- 第 3 段：分页采集、去重与清洗漏斗 ----------
        print("\n【第 3 段】分页采集、清洗与漏斗守恒")
        items_before = srv.hits["/api/items"]
        raw_all, pages, stop_reason = crawl_pages(base)
        pages_requested = srv.hits["/api/items"] - items_before
        valid, rejected, dup = {}, [], 0
        for item in raw_all:
            c, errs = clean_record(item)
            if c is None:
                rejected.append({"id": item.get("id"), "原因": errs})
            elif c["id"] in valid:
                dup += 1
            else:
                valid[c["id"]] = c
        clean_rows = [valid[k] for k in sorted(valid)]
        funnel_ok = len(raw_all) == len(clean_rows) + len(rejected) + dup
        amount = sum((r["price"] for r in clean_rows), Decimal("0.00"))
        stock = sum(r["stock"] for r in clean_rows)
        print("分页结果: 请求页数=%d 停止原因=%s 第4页请求数=%d" % (pages, stop_reason, max(0, pages_requested - pages)))
        print("漏斗: 原始 %d = 有效唯一 %d + 坏记录 %d + 重复 %d -> %s" % (
            len(raw_all), len(clean_rows), len(rejected), dup, funnel_ok))
        print("坏记录明细:", rejected)
        print("有效商品合计: 金额 %s 元, 库存 %d 杯（float 浮点累加误差已用 Decimal 消除）" % (format(amount, ".2f"), stock))
        assert funnel_ok and pages_requested == 3 and len(clean_rows) == 23

        # 页大小对比：size=5 时 25 条恰好满 5 页，第 6 页返回空列表才触发 empty_page 停止，共 6 次请求
        raw5, pages5, stop5 = crawl_pages(base, page_size=5, max_pages=20)
        print("页大小取舍实测: size=10 用 %d 次请求(%s 停) vs size=5 用 %d 次请求(%s 停)，原始条数均为 %d" % (
            pages, stop_reason, pages5, stop5, len(raw5)))
        assert pages5 == 6 and stop5 == "empty_page" and len(raw5) == 25

        # ---------- 第 4 段：HTML 解析、robots 合规、ETag 缓存与礼貌限速 ----------
        print("\n【第 4 段】HTML 链接提取、robots 合规、ETag 缓存与礼貌限速")
        r_shop = http_get(base + "/shop/")
        links = extract_links(decode_text(r_shop["body"], r_shop["headers"]), r_shop["url"])
        for u, t in links:
            print("提取链接:", u, "| 文本:", t)

        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base + "/robots.txt")
        rp.read()  # RobotFileParser 自带读取（本地回环直连）
        private_url = base + "/private/secret"
        can_private = rp.can_fetch("Lesson55Collector/1.0", private_url)
        can_api = rp.can_fetch("Lesson55Collector/1.0", base + "/api/items")
        if can_private:
            http_get(private_url)
        print("robots.txt 判断: 允许抓 /private/secret = %s, 允许抓 /api/items = %s, 隐私路径实际被请求次数 = %d" % (
            can_private, can_api, srv.hits["/private/secret"]))
        assert not can_private and srv.hits["/private/secret"] == 0

        # ETag 条件请求：第一次带空缓存 → 200 存 etag；第二次带 If-None-Match → 304
        etag = None
        cached_body = b""
        first_body = b""
        for round_no in (1, 2):
            hdrs = {"If-None-Match": etag} if etag else {}
            try:
                r = http_get(base + "/api/etag", headers=hdrs, max_retries=0)
                etag = r["headers"].get("ETag")
                cached_body = r["body"]
                if round_no == 1:
                    first_body = r["body"]
                print("ETag 第 %d 轮: status=%d body字节=%d" % (round_no, r["status"], len(r["body"])))
            except urllib.error.HTTPError as e:
                if e.code == 304:
                    e.close()
                    print("ETag 第 %d 轮: urllib 抛 HTTPError(code=%d) -> 识别为 304 未修改，复用本地缓存字节=%d（与首次字节完全一致=%s，本轮网络响应体 0 字节）" % (
                        round_no, e.code, len(cached_body), cached_body == first_body))
                else:
                    raise

        # 礼貌限速：min_interval=0.03s 连续请求 3 次（用轻量 1 条分页）
        before_n = len(srv.times)
        for _ in range(3):
            http_get(base + "/api/items?" + urllib.parse.urlencode({"page": 1, "size": 1}), min_interval=0.03)
        ts_list = [t for t, p in srv.times[before_n:] if p == "/api/items"]
        intervals = [round((ts_list[i + 1] - ts_list[i]) * 1000, 1) for i in range(len(ts_list) - 1)]
        print("礼貌限速 min_interval=0.03s: 服务器相邻两次收到请求间隔(ms) = %s, 均 >= 28ms = %s" % (
            intervals, all(x >= 28 for x in intervals)))

        # ---------- 第 5 段：实战端到端落盘与幂等重跑 ----------
        print("\n【第 5 段】实战：门店商品目录采集落盘与幂等重跑")
        # 先清掉旧演示输出以便第 1 轮从 0 起步演示「新增 23」，随后立刻原地重跑验证幂等
        for fname in ("clean_products.csv", "clean_products.json", "summary.json"):
            old_f = OUT_DIR / fname
            if old_f.exists():
                old_f.unlink()
        s1 = pipeline_once(base, OUT_DIR)
        csv_p = OUT_DIR / "clean_products.csv"
        sha1 = hashlib.sha256(csv_p.read_bytes()).hexdigest()
        s2 = pipeline_once(base, OUT_DIR)
        sha2 = hashlib.sha256(csv_p.read_bytes()).hexdigest()
        print("第 1 轮落盘:", s1["save"])
        print("第 2 轮重跑:", s2["save"], "CSV SHA-256 前后一致 =", sha1 == sha2)
        print("CSV 前 3 行预览:")
        with open(csv_p, encoding="utf-8-sig", newline="") as f:
            for i, line in zip(range(3), f):
                print("  " + line.rstrip())
        print("safe_cell 防公式注入演示: '=SUM(1,2)' -> %r；'-5+2' -> %r" % (
            safe_cell("=SUM(1,2)"), safe_cell("-5+2")))
        summary_out = {k: v for k, v in s1.items() if k != "rejected_detail"}
        (OUT_DIR / "summary.json").write_text(
            json.dumps(summary_out, ensure_ascii=False, indent=2), encoding="utf-8")
        assert s1["save"]["added_this_run"] == 23 and s2["save"]["added_this_run"] == 0 and sha1 == sha2

        # ---------- 第 6 段：三错误隔离实测（1 崩溃 + 2 静默） ----------
        print("\n【第 6 段】三错误隔离实测（全部真实触发，正解 assert 通过）")

        # 错误 1（崩溃）：子进程不捕获 HTTPError 直接读 404 → 退出码 1
        sub_code = (
            "import urllib.request\n"
            "op = urllib.request.build_opener(urllib.request.ProxyHandler({}))\n"
            "op.open('%s/missing_crash_demo', timeout=3).read()\n" % base
        )
        p_sub = subprocess.run([sys.executable, "-c", sub_code], capture_output=True, text=True, timeout=10)
        last_err_line = p_sub.stderr.strip().splitlines()[-1] if p_sub.stderr.strip() else ""
        print("错误1(崩溃): 子进程不捕获 404 退出码 = %d, stderr 末行 = %s" % (p_sub.returncode, last_err_line))
        # 正解：捕获 HTTPError 记入失败桶，程序不中断继续处理其他任务
        failed_bucket = []
        for url in (base + "/missing_crash_demo", base + "/api/items?page=1&size=2"):
            try:
                r = http_get(url, max_retries=0)
                ok_flag = json.loads(decode_text(r["body"], r["headers"])).get("page") == 1
            except urllib.error.HTTPError as e:
                failed_bucket.append((url.rsplit("/", 1)[-1], e.code, e.read().decode("utf-8")[:30]))
                e.close()
                ok_flag = False
            if not ok_flag:
                pass
        print("错误1正解: 坏地址进失败桶 %s，后续正常地址继续处理未中断" % (failed_bucket[0][1],))
        assert p_sub.returncode == 1 and "HTTP Error 404" in last_err_line and len(failed_bucket) == 1

        # 错误 2（静默）：分页 URL 写死不带 page 参数 → 3 页全抓回第 1 页，HTTP 全 200 无报错
        dumb_raw = []
        for _ in range(3):
            d = get_json(base + "/api/items")  # 忘了拼 ?page=1&size=10（默认 page=1,size=10）
            dumb_raw.extend(d["items"])
        dumb_unique = {x["id"] for x in dumb_raw}
        good_ids = {r["id"] for r in clean_rows}
        print("错误2(静默·漏拼page): 抓3次原始 %d 条, 去重后仅 %d 条（服务端全部返回 200）" % (len(dumb_raw), len(dumb_unique)))
        print("错误2正解: 带 page=1..3 分页后原始 %d 条, 有效唯一 %d 条" % (len(raw_all), len(good_ids)))
        assert len(dumb_raw) == 30 and len(dumb_unique) == 10 and len(good_ids) == 23

        # 错误 3（静默）：400 参数错误也盲目重试 3 次 → 服务端白挨 4 次无效请求
        bad_hits_before = srv.hits["/api/badreq"]
        for _attempt in range(4):  # 朴素重试：只要报错就重试到 4 次（含 400）
            try:
                OPENER.open(base + "/api/badreq", timeout=3).read()
                break
            except urllib.error.HTTPError:
                continue
        dumb_400_hits = srv.hits["/api/badreq"] - bad_hits_before

        good_hits_before = srv.hits["/api/badreq"]
        try:
            http_get(base + "/api/badreq", max_retries=3)  # 正解：400 不在白名单，立即抛出
        except urllib.error.HTTPError as e:
            assert e.code == 400
            e.close()
        good_400_hits = srv.hits["/api/badreq"] - good_hits_before
        print("错误3(静默·无脑重试): 对 400 重试 3 次服务端共收到 %d 次请求 vs 正解白名单只发 %d 次（少浪费 %d 次）" % (
            dumb_400_hits, good_400_hits, dumb_400_hits - good_400_hits))
        assert dumb_400_hits == 4 and good_400_hits == 1

        print("\nALL_ASSERTIONS_PASSED")
    finally:
        srv.shutdown()
        srv.server_close()

if __name__ == "__main__":
    main()
```

## 十一、运行方法与产物清单

### 1. 命令行运行

主教学脚本（自包含，直接运行）：

```bash
python 第55课_网络请求与数据采集.py
```

工程包测试与入口（在工程包所在的父目录执行，即包含 `web_collector/` 的目录）：

```bash
python -m unittest web_collector.test_web_collector -v
python -m web_collector.main
```

### 2. 自动生成的产物

运行后在输出目录生成三个文件（CSV 与 JSON 幂等重写，`summary.json` 为汇总指标）：

- `clean_products.csv`：带 BOM 的 UTF-8 编码（Excel 双击打开不乱码），含表头共 24 行（1 表头 + 23 有效商品），每列经 `safe_cell` 防公式注入检查。
- `clean_products.json`：`ensure_ascii=False` 保留中文、`indent=2` 排版；`price` 序列化为 `"10.00"` 这样的两位小数字符串（沿用第 54 课防精度丢失约定）。
- `summary.json`：记录 `pages_fetched=3`、`raw_count=25`、`valid_unique=23`、`total_amount="547.50"`、`total_stock=554` 等对账字段，供工程包测试交叉核对。

## 十二、网络数据采集的性能与流量取舍实测

### 1. 理论复杂度（网络程序要把「往返次数」也放进复杂度）

网络采集的成本不能只看 CPU 复杂度，**网络往返次数 RTT（Round-Trip Time）** 往往比本地计算高几个数量级：

| 维度 | 本课实现的开销 | 说明 |
|---|---|---|
| 分页请求次数 | `O(n / size)` 次（最坏多 1 次空页确认） | `n=25` 时 `size=10` 为 3 次，`size=5` 为 6 次；若翻页期间数据剧烈变动需游标分页 |
| 单条清洗与去重时间 | `O(n)` | 字典按 `id` 查重平均 `O(1)`，23 条记录本地清洗为微秒级 |
| 去重字典空间 | `O(u)`（`u` 为唯一商品数，本课 `u=23`） | 结果列表本身也要占 `O(u)` 空间 |
| 重试最坏放大倍数 | 单地址最多 `(max_retries + 1)` 次请求 | 若全站对 400 无差别重试 3 次，总请求量放大 **4 倍**——本课第 6 段实测 |
| 幂等落盘时间 | `O(u log u)`（按 `id` 排序写出） | 比 `O(u)` 多一个排序常数，换来稳定可复现的文件字节序 |

### 2. 为什么理论快不等于实际快（实测取舍）

- **重试是在拿「时间」换「成功率」**：本课 `backoff_base=0.02` 秒两次退避合计 `0.06` 秒，换回 503 恢复后的成功响应；但如果对方是长时间宕机，每个地址都死等 3 次重试，几百个地址就会把总耗时拖垮。所以重试次数与 `timeout` 必须一起设置预算上限。
- **页大小是在拿「请求次数」换「单包大小」**：实测 `size=10` 只用 3 次往返，`size=5` 用 6 次往返；理论上 `size=1000` 请求最少，但一旦响应包过大、解析中途超时就要整页重传，内存占用也更高。常规接口选 `10—100` 之间并看服务端最大允许值。
- **缓存是在拿「本地内存/磁盘」换「网络流量与礼貌度」**：`ETag` 命中 `304` 时本轮网络响应体从 **628 字节降到 0 字节**（省 100% 正文流量），但本地需要存一份 628 字节缓存与一个 ETag 字符串。对不常变的公告、目录页收益极大。
- **限速是在拿「速度」换「不被封禁」**：设 `min_interval=0.03s` 会让 3 次请求多花约 60ms 以上，但它避免了触发 429 后更长的冷却等待，属于保护整体吞吐的主动降速。

## 十三、网络数据采集运行结果（实跑逐字核对）

![第55课 网络请求与数据采集 概念图解（6/6）](/images/lessons/python-algorithm/55-06.webp)

以下 `text` 代码块由课程生成脚本直接读取本次实跑的输出文件注入，未手工改写任何数字：

```text
========================================================================
第 55 课 网络请求与数据采集程序（本地真实 HTTP 服务 base = http://127.0.0.1:11156）
========================================================================

【第 1 段】URL 编码与 HTTP 响应三要素
urlencode 结果: q=%E7%8F%8D%E7%8F%A0%E5%A5%B6%E8%8C%B6+%E5%86%B0&page=1
urlsplit 拆解: https example.com:443 /api/items
urljoin 相对拼接: http://example.com/shop/detail/1.html
urljoin 根路径: http://example.com/api/items
响应状态码: 200 Content-Type: application/json; charset=utf-8 charset: utf-8 字节数: 743
JSON 解析: page=1 total=25 本页条数=10 首条=P001 饮品01号 单价=10.00

【第 2 段】超时、异常分层与重试退避
异常继承关系: issubclass(HTTPError, URLError) = True
404 捕获: e.code=404 Retry次数=0 错误正文={"error": "not found", "path": "/api/no_such_endpoint"}
404 属 4xx 不在重试白名单，实际重试睡眠记录: []
超时实测: 捕获异常类型=TimeoutError 消息='timed out'（不是 URLError，Python 3.13 直接抛 TimeoutError）
503 退避重试: 第 3 次成功 status=200 data=[1, 2, 3] 退避序列=[0.02, 0.04]
429 Retry-After: 第 3 次成功 status=200 退避序列=[0.0, 0.0]（服从 Retry-After=0 而非 0.02/0.04）

【第 3 段】分页采集、清洗与漏斗守恒
分页结果: 请求页数=3 停止原因=short_page 第4页请求数=0
漏斗: 原始 25 = 有效唯一 23 + 坏记录 1 + 重复 1 -> True
坏记录明细: [{'id': 'P023', '原因': ['price 非正有限数']}]
有效商品合计: 金额 547.50 元, 库存 554 杯（float 浮点累加误差已用 Decimal 消除）
页大小取舍实测: size=10 用 3 次请求(short_page 停) vs size=5 用 6 次请求(empty_page 停)，原始条数均为 25

【第 4 段】HTML 链接提取、robots 合规、ETag 缓存与礼貌限速
提取链接: http://127.0.0.1:11156/shop/detail/1.html | 文本: 草莓 奶盖 & 脆啵啵
提取链接: http://127.0.0.1:11156/shop/detail/2.html | 文本: 冰美式详情
提取链接: https://example.com/ext | 文本: 外部权威参考
robots.txt 判断: 允许抓 /private/secret = False, 允许抓 /api/items = True, 隐私路径实际被请求次数 = 0
ETag 第 1 轮: status=200 body字节=628
ETag 第 2 轮: urllib 抛 HTTPError(code=304) -> 识别为 304 未修改，复用本地缓存字节=628（与首次字节完全一致=True，本轮网络响应体 0 字节）
礼貌限速 min_interval=0.03s: 服务器相邻两次收到请求间隔(ms) = [44.5, 47.0], 均 >= 28ms = True

【第 5 段】实战：门店商品目录采集落盘与幂等重跑
第 1 轮落盘: {'added_this_run': 23, 'skipped_existing': 0, 'total_rows': 23}
第 2 轮重跑: {'added_this_run': 0, 'skipped_existing': 23, 'total_rows': 23} CSV SHA-256 前后一致 = True
CSV 前 3 行预览:
  id,name,price,stock
  P001,饮品01号,10.00,2
  P002,饮品02号,11.25,4
safe_cell 防公式注入演示: '=SUM(1,2)' -> "'=SUM(1,2)"；'-5+2' -> "'-5+2"

【第 6 段】三错误隔离实测（全部真实触发，正解 assert 通过）
错误1(崩溃): 子进程不捕获 404 退出码 = 1, stderr 末行 = urllib.error.HTTPError: HTTP Error 404: Not Found
错误1正解: 坏地址进失败桶 404，后续正常地址继续处理未中断
错误2(静默·漏拼page): 抓3次原始 30 条, 去重后仅 10 条（服务端全部返回 200）
错误2正解: 带 page=1..3 分页后原始 25 条, 有效唯一 23 条
错误3(静默·无脑重试): 对 400 重试 3 次服务端共收到 4 次请求 vs 正解白名单只发 1 次（少浪费 3 次）

ALL_ASSERTIONS_PASSED
```

### 输出要点核对

- 端口 `base` 每次运行由操作系统分配空闲端口（如本次为 `11156`），URL 中该端口号随机属正常现象；其余状态码、条数、金额、库存、退避序列均为固定可复现值。
- 超时行：`捕获异常类型=TimeoutError 消息='timed out'`，印证 Python 3.13 读取超时直接抛 `TimeoutError` 而非 `URLError`。
- 漏斗行：`原始 25 = 有效唯一 23 + 坏记录 1 + 重复 1 -> True`，`第4页请求数=0`。
- 幂等行：第 1 轮新增 23，第 2 轮新增 0、跳过已存在 23，`CSV SHA-256 前后一致 = True`。
- 三错误：错误 1 子进程退出码 `1`（`HTTP Error 404`）；错误 2 漏拼参数原始 30 去重仅 10；错误 3 对 400 无脑重试服务端收 4 次 vs 白名单 1 次。

## 十四、网络数据采集单元测试与项目验收

### 1. 单元测试实跑结果

工程包在 Python 3.13.14 下执行 `python -m unittest web_collector.test_web_collector -v`，退出码 **0**，末尾输出如下：

```text
test_02_fetch_json_and_charset_decode (web_collector.test_web_collector.TestWebCollector.test_02_fetch_json_and_charset_decode) ... ok
test_03_http_404_error_body_readable (web_collector.test_web_collector.TestWebCollector.test_03_http_404_error_body_readable) ... ok
test_04_retry_503_and_429_success (web_collector.test_web_collector.TestWebCollector.test_04_retry_503_and_429_success) ... ok
test_05_retry_without_retry_after_uses_exponential_backoff (web_collector.test_web_collector.TestWebCollector.test_05_retry_without_retry_after_uses_exponential_backoff) ... ok
test_06_400_not_retried_and_timeout_raises_timeout_error (web_collector.test_web_collector.TestWebCollector.test_06_400_not_retried_and_timeout_raises_timeout_error) ... ok
test_07_pagination_clean_dedup_funnel (web_collector.test_web_collector.TestWebCollector.test_07_pagination_clean_dedup_funnel) ... ok
test_08_html_links_and_robots_policy (web_collector.test_web_collector.TestWebCollector.test_08_html_links_and_robots_policy) ... ok
test_09_etag_304_cache_and_safe_cell (web_collector.test_web_collector.TestWebCollector.test_09_etag_304_cache_and_safe_cell) ... ok
test_10_pipeline_idempotency_and_cross_check (web_collector.test_web_collector.TestWebCollector.test_10_pipeline_idempotency_and_cross_check) ... ok

----------------------------------------------------------------------
Ran 10 tests in 1.019s

OK
```

### 2. 10 个测试用例覆盖了什么？

| 用例 | 验证点 | 关键断言 |
|---|---|---|
| `test_01` | `urlencode` 中文空格编码与 `urljoin` 基准规则 | 编码串与空格 `+` 精确相等 |
| `test_02` | JSON 抓取与 `get_content_charset` 回退剥 BOM | `total=25`、首屏 10 条、BOM 被剥掉 |
| `test_03` | 404 抛 `HTTPError` 且能读错误正文、不重试 | `code=404`、正文含 `not found`、继承关系为真 |
| `test_04` | 503 退避恢复与 429 `Retry-After` 优先 | 第 3 次成功；退避序列分别为 `[0.02, 0.04]` 与 `[0.0, 0.0]` |
| `test_05` | 无 `Retry-After` 时指数退避公式 | `[0.05, 0.1, 0.2]` |
| `test_06` | 400 不重试与慢接口超时类型 | 服务端仅多收 1 次请求；抛 `TimeoutError` |
| `test_07` | 分页、清洗、去重与金额库存漏斗 | 25=23+1+1、金额 `547.50`、库存 `554`、不发第 4 页 |
| `test_08` | HTML 链接解析、`&amp;` 实体、robots 拦截 | 3 条合法链接文本正确；隐私路径请求数为 0 |
| `test_09` | ETag 304 本地命中与 CSV 公式注入防护 | 第二次 `from_cache=True` 且字节一致；`safe_cell` 加前置单引号 |
| `test_10` | 流水线幂等重跑与主脚本交叉核对 | 两遍 CSV SHA-256 相同；主脚本与工程包指标完全一致 |

## 十五、网络数据采集常见错误与解决方法

### 1. 本课重点三错误（已在主脚本第 6 段隔离实跑复现）

| 错误 | 类型 | 实测现象 | 根因 | 正确做法与验证 |
|---|---|---|---|---|
| 错误 1：不捕获 404 直接读 | 崩溃（子进程退出码 `1`） | 末行报 `urllib.error.HTTPError: HTTP Error 404: Not Found`，整个进程终止 | 以为状态码非 200 会返回普通响应，不知 `urlopen` 对 4xx/5xx 直接抛异常 | `try ... except urllib.error.HTTPError as e:` 读 `e.code`/`e.read()` 放进失败隔离桶继续；正解处理后续正常 URL 未中断 |
| 错误 2：分页循环漏拼 `page` | 静默（HTTP 全 200） | 循环 3 次拿到原始 30 条，去重后只有 **10** 条（真实有效应为 23 条） | URL 固定写 `/api/items` 没带查询参数，服务端默认永远回第 1 页 | 用 `urlencode({"page": p, "size": size})` 拼参数并做漏斗守恒；正解原始 25、有效唯一 23 |
| 错误 3：遇到 400 也无脑重试 | 静默（浪费配额/易被封） | 参数错误重试 3 次，服务端共收到 **4** 次请求才放弃 | 不区分「参数错了永远不会成功」与「服务端临时过载」 | 只在 `{429,500,502,503,504}` 白名单重试；正解只发 **1** 次立即抛出，少浪费 3 次 |

### 2. 其他高频坑速查表

| 坑 | 后果 | 防范 |
|---|---|---|
| 不写 `timeout` | 一个卡死连接挂住整个程序 | 所有请求显式传 `timeout`（如 `3.0—10.0` 秒） |
| 只写 `except URLError` 兜网络错 | 漏掉 `TimeoutError`；或把 `HTTPError` 400 当网络抖动重试 | `HTTPError` 单独先抓；网络层抓 `(URLError, TimeoutError)` |
| 只判 `resp.status == 304` | 收不到 304（实际抛了 `HTTPError`），缓存永远判失败 | 在 `except HTTPError as e:` 中识别 `e.code == 304` 并关流 |
| 把 `max_retries` 当最大请求次数 | 实际发出 `max_retries + 1` 次请求 | 写注释标明 `max_retries` 是「额外重试次数」 |
| 用 `base_url + href` 拼链接 | 双斜杠或路径粘连 404 | 统一用 `urllib.parse.urljoin` |
| 用正则硬切 `<a>` 标签 | 单双引号/换行/属性顺序变化即漏抓 | 用 `HTMLParser` 或后续评估 BeautifulSoup |
| 循环只判断「凑够 total 条」不设上限 | 接口忽略页码时无限循环 | 短页 + 空页 + `max_pages` 三保险 + 去重 |
| 把 `bytes` 当 `str` 用 `.upper()`/查找中文 | 抛 `TypeError` 或匹配不到 | 先按 `charset`（回退 `utf-8-sig`）解码为字符串 |
| 盲目重试 `POST` 下单请求 | 网络超时时重复下单 | `POST` 默认不重试，或配合服务端幂等键 |

## 十六、实际应用场景与第三方库对照（了解）

### 1. 本课工具的真实落地场景

- **公开报价与库存巡检**：按页拉取供应商开放接口的公开报价，用 `Decimal` 汇总核对与本地 ERP 差异，坏行进隔离清单。
- **内容更新订阅巡检**：对合作方公开公告页用 `ETag`/`Last-Modified` 条件请求定时轻量检查，没变就走本地缓存，省流量也减少对方压力。
- **多页公开资料归档**：先查 `robots.txt` 与服务条款，按限速间隔抓取公开分页文档，解析链接入队，输出幂等 JSON/CSV 台账供后续第 56 课建本地索引检索。

### 2. 第三方库对照（本课未安装、未实测其性能，仅作后续选型参考）

本课刻意使用标准库 `urllib` 打底，是为了让你看懂状态码、响应头、编码、超时与 304 的本质，而不是被封装库的黑盒掩盖细节。真实工程项目里常见的第三方库如下（选型评估维度参照总则：维护活跃度、官方文档、Issue 处理、测试覆盖、Python 版本支持、依赖与安全成本）：

| 第三方库 | 定位与解决的问题 | 相比本课标准库方案的优势 | 代价 / 适用场景 |
|---|---|---|---|
| `requests` | 同步 HTTP 请求人性化封装（urllib3 之上） | API 直观，`resp.json()` 方便，异常信息友好，`Session` 自动管理连接池与 Cookie | 需 `pip install` 引入依赖；高级重试仍需配 `urllib3.Retry`；适合常规同步 API 调用 |
| `httpx` | 现代化同步 + 异步 HTTP 客户端 | 同时支持同步与 `async/await`（配合第 46 课异步知识），支持 HTTP/2、连接池 | 需安装依赖与理解异步事件循环；适合高并发采集或现代 API 项目 |
| `aiohttp` | 专注异步 HTTP 客户端与服务端 | 高并发 IO 密集抓取性能强，生态成熟 | 异步编程心智负担较高；需先掌握协程调度 |
| `beautifulsoup4`（常配 `lxml`） | HTML 树形文档解析与 CSS 选择器定位 | 比手写 `HTMLParser` 栈状态机省心得多，`soup.select("div.price")` 一行定位复杂嵌套 | `lxml` 是 C 扩展需编译/轮子支持；复杂页面解析首选 |
| `Scrapy` | 大型爬虫框架（调度、去重队列、中间件、并发限速） | 内置并发、下载中间件、重试中间件、Item Pipeline，适合大规模正规采集工程 | 框架重、概念多（Spider/Selector/Twisted 调度）；小型任务杀鸡用牛刀 |

> 提醒：课程未安装上述库，因此**不给出「某库比标准库快多少倍」之类的未验证性能结论**。第 57 课（多线程批量任务处理工具）会继续深化批量任务的并发模型。

## 十七、本课重点回顾

### 1. 难度分层（本课必须掌握 / 只需了解 / 后续深入）

- **本课必须掌握**：`Request` 加请求头与显式 `timeout`；`urlencode`/`urljoin`；`HTTPError` 先于 `URLError` 捕获且记得 `(URLError, TimeoutError)`；白名单状态码重试与指数退避、`Retry-After`；短页/空页/`max_pages` 三停止条件；`clean_item` 清洗与 `id` 去重漏斗守恒；`HTMLParser` 三个回调提链接；先查 `robots.txt` 再发请求；304 抛 `HTTPError` 的处理；幂等落盘与防公式注入。
- **本课只需了解**：游标式分页解决什么痛点；`Retry-After` 的 HTTP 日期格式解析；`ETag` 弱校验（`W/` 前缀）概念；HTTP/2 与连接池存在的意义；第三方 `requests`/`httpx`/`BeautifulSoup` 各自擅长什么。
- **后续课程深入**：多线程批量并发抓取与连接复用（第 57 课）、异步编程高并发 IO（已学第 46 课概念，后续结合项目深化）、大规模数据去重与分布式任务队列。

### 2. 十句话背下本课核心

1. 网络传输的是 `bytes`，拿到后先看 `Content-Type` 的 `charset` 再解码，缺省用 `utf-8-sig` 兜 BOM。
2. 中文参数交给 `urlencode`（空格变 `+`），相对链接交给 `urljoin`（别用字符串相加）。
3. 所有请求显式传 `timeout`；Python 3.13 读取超时直接抛 `TimeoutError`，要和 `URLError` 一起抓。
4. `HTTPError` 是 `URLError` 子类，必须先抓；它不是世界末日，读 `e.code` 和 `e.read()` 就能继续干活。
5. 重试只认白名单 `{429, 500, 502, 503, 504}` 与超时：400/404 重试纯属浪费配额。
6. `Retry-After` 优先级高于指数退避；`max_retries=3` 是最多重试 3 次（共最多发 4 次）。
7. 分页出口三保险：短页停、空页停、`max_pages` 熔断；参数一定带 `page`，否则 200 也会抓成重复页。
8. 清洗去重必做漏斗守恒：原始 = 有效唯一 + 坏记录 + 重复；金额永远用 `Decimal`。
9. HTML 用 `HTMLParser` 事件解析；`robots.txt` 先问能不能抓（被禁路径请求数保持 0），限速 `min_interval` 别贪心。
10. `ETag` 命中 `304` 在 `urllib` 里靠捕获 `HTTPError` 识别，复用缓存省正文流量；落盘按 ID 合并做到重跑字节级幂等。

## 十八、课后练习（建议先独立写 20—30 分钟再看答案）

1. **手算重试次数与退避总时长**：设 `max_retries=3`、`backoff_base=0.1` 秒，某接口无 `Retry-After` 头，第 1、2、3 次请求均返回 503，第 4 次返回 200。问：共发了几次请求？三次退避各睡多少秒、合计多少秒？若把第 2 次的响应改成 `400`，按本课白名单策略共发几次请求？
2. **手算分页漏斗**：某接口用 `page_size=10` 抓取，第 1 页返回 10 条、第 2 页返回 10 条、第 3 页返回 6 条后循环结束。第 2 页里有 1 条 `id` 与第 1 页某条完全相同（数据内容一致），第 3 页里有 2 条坏记录（一条价格 `"-1"`、一条价格 `"abc"`），其余记录全部合法且互不重复。写出：请求了几页、停止原因是什么、原始总条数、坏记录数、重复记录数、有效唯一记录数与漏斗守恒式。若这 23 条有效记录平均单价为 `15.00` 元，总货值是多少？
3. **异常代码改错**：同事写了如下代码想「兜住所有网络问题并统一重试 3 次」，结果 404 页面也让程序多等了好几秒，而慢接口超时却直接把程序崩了。指出两处错误原因，并改写正确的 `except` 结构骨架：
   - 原写法：`try: body = urlopen(url).read() except urllib.error.URLError: time.sleep(2); retry()`（省略循环壳）。
4. **预测改 `size` 后的翻页行为**：现有演示服务器共 `25` 条原始记录。其他规则不变（短页 `short_page` 停、空页 `empty_page` 停、`max_pages=20`），如果把请求参数 `size` 从 `10` 改成 `25`，会请求几页、每页返回几条、触发哪种停止原因？如果改成 `size=26` 呢？
5. **自测 3 判断（对/错并给一句话理由）**：
   - ① 「分页请求每次都返回 HTTP 200，抓回来的数据就一定是完整且不重复的」。
   - ② 「`ETag` 没变时，`urlopen` 会正常返回一个 `resp.status == 304` 的响应对象供你判断」。
   - ③ 「只要目标网站的 `robots.txt` 没禁止该目录，就可以不限速高并发抓取，也不用看服务条款」。

<details>
<summary>点击查看课后练习参考答案</summary>

1. `max_retries=3` 是最多额外重试 3 次。前 3 次失败后进入第 1、2、3 次重试，第 4 次请求拿到 200，因此共发 **4 次请求**。三次退避分别为 `0.1*2^0=0.1` 秒、`0.1*2^1=0.2` 秒、`0.1*2^2=0.4` 秒，合计 `0.1+0.2+0.4 = 0.7` 秒（已用 Decimal 核对精确等于 `0.7`）。若第 2 次返回 400：第 1 次 503 后重试第 1 次（即第 2 次请求）拿到 400，400 不在白名单，立即抛出不再重试，故共发 **2 次请求**。
2. 共请求 **3 页**；第 3 页只有 6 条 `< 10`，停止原因是 **`short_page`**。原始总条数为 `10 + 10 + 6 = 26` 条；坏记录 **2 条**（`"-1"` 非正数、`"abc"` 非数字）；跨页重复 **1 条**；有效唯一记录为 `26 - 2 - 1 = 23` 条。漏斗守恒式：`26 = 23 + 2 + 1`（成立）。23 条平均单价 `15.00` 元，总货值 `23 × 15.00 = 345.00` 元。
3. 错误原因有二：① 只 `except urllib.error.URLError`，虽然 `HTTPError` 是 `URLError` 的子类能被它抓住，但把 404 这种「永不成功的客户端错误」当成网络错误统一 sleep 重试（白白多等 `3×2=6` 秒以上）；同时漏掉了 `TimeoutError`（本地 Python 3.13 实测读取超时直接抛 `TimeoutError`，它不是 `URLError` 子类），所以慢接口超时直接穿透 `except` 把程序搞崩；② `urlopen` 没传 `timeout`，可能无限干等。正确骨架：先 `except urllib.error.HTTPError as e:` 判 `e.code in {429,500,502,503,504}` 才退避重试，其他状态码直接记失败抛出或入桶（并记得 `e.close()` 或读 `e.read()`）；再 `except (urllib.error.URLError, TimeoutError):` 做网络错误有限重试；并且 `urlopen(url, timeout=5)` 显式传超时。
4. `size=25` 时：第 1 页返回 **25 条**（恰好满页，不触发短页），继续请求第 2 页返回 **0 条**触发 **`empty_page`** 停止，共请求 **2 页**，累计原始条数仍为 25 条。`size=26` 时：第 1 页只返回 **25 条**，`25 < 26` 立即触发 **`short_page`** 停止，只请求 **1 页**（这两个预测均已用与主脚本相同的切片规则脚本核对通过）。
5. ① 错：漏拼 `page` 参数时分页 URL 每次都返回第 1 页且全为 HTTP 200，实测 3 次抓 30 条去重仅 10 条，必须配合分页参数核对与漏斗守恒。② 错：本课实测 `urllib` 对 304 也抛 `urllib.error.HTTPError(code=304)`，必须在 `except HTTPError` 中判断 `e.code == 304` 后复用缓存。③ 错：`robots.txt` 只是爬虫协议约定，不代表无限速许可或放弃服务条款；必须设 `min_interval` 限速、遵守平台服务条款与法律、不碰隐私数据。

</details>

## 十九、下一课预告

下一站是**第 56 课：本地文件索引与快速搜索工具**（第五阶段第 6 课）。本课我们已经把外部公开 API 与网页数据采下来并落成了 CSV 与 JSON 文件，第 51—53 课也练过流式扫描与倒排索引。下一课将把这些成果串起来：对本地文件（包括刚下载的 JSON/CSV 与文档）建立**可持久化的倒排索引 + 文档元数据索引**，支持增量更新索引（只重建改动过的文件）与多关键词快速检索，并实测「冷启动全量建索引 vs 增量更新索引」的耗时与内存差异。本课的幂等落盘与哈希/指纹思想会直接复用。

## 网络数据采集常见问题 FAQ

### Q1：网络数据采集为什么必须显式传 timeout，还要单独捕获 TimeoutError？

不传 timeout 可能无限等待。Python 3.13 实测读取超时直接抛 TimeoutError，不包在 URLError 里，必须同时捕获两者。

### Q2：网络数据采集的重试为什么不能对所有错误状态码一视同仁？

404 与 400 是永久性客户端错误，重试不会成功，只浪费配额。只对 429、500、502、503、504 与网络超时做有限退避重试。

### Q3：网络数据采集分页时每页都返回 HTTP 200，为什么仍可能漏数据？

漏拼 page 参数时每页都返回第 1 页且全为 200。需靠短页、空页、页数上限三重出口，并用漏斗守恒核对原始、有效与坏记录数。

### Q4：网络数据采集如何做到合规且不浪费流量？

先读 robots.txt 判允许范围并设 min_interval 限速；重复请求带 If-None-Match，命中 304 复用缓存，可省去全部正文流量。
---

## 网络数据采集参考资料与实测说明

1. **Python 3 官方文档 — `urllib.request`**（https://docs.python.org/3/library/urllib.request.html ，2026-12-30 实测访问返回 HTTP 200）：`urlopen`、`Request` 请求头、`timeout` 说明、HTTPError 处理、代理与 opener 官方依据。
2. **IETF RFC 9110：HTTP Semantics**（https://www.rfc-editor.org/rfc/rfc9110.html ，2026-12-30 实测访问返回 HTTP 200）：状态码分类、GET 安全/幂等方法定义（第 9.2.2 节）、`Retry-After` 与 `304 Not Modified` 语义官方出处。
3. **IETF RFC 9309：Robots Exclusion Protocol**（https://www.rfc-editor.org/rfc/rfc9309.html ，2026-12-30 实测访问返回 HTTP 200）与 **Python 官方文档 `urllib.robotparser`**（https://docs.python.org/3/library/urllib.robotparser.html ）、`html.parser`（https://docs.python.org/3/library/html.parser.html ）：robots 解析与 HTML 事件回调依据。
4. **本课实测环境与日期**：Windows 11 / Python **3.13.14**（解释器 `python`），实测日期 **2026-12-30**。主脚本（退出码 0、stderr 0 字节）与工程包 10 个 `unittest` 用例（退出码 0，`OK`）均在实跑通过；课程输出块直接注入实跑输出文件，源码块从磁盘源码文件读取，未手抄。本课网络测试全部在 `127.0.0.1` 本地临时 HTTP 服务上进行，未向外部网站发送采集请求。
