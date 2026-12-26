---
title: "第33课｜把项目变成服务：异常、日志与网页接口"
url: "/py-tech-stack/33/"
slug: "33"
date: 2026-12-17T00:00:11+08:00
description: "本课定位：Python 工程化① —— 第 32 课的 handle() 只能在自己电脑上「摆摊」，这一课给它租门面、请前台、装监控、配独立工具箱。NLP 入门 16 课已收官，从这里开始进入「工程化 + 服务化」。 -…"
categories:
  - Python技术栈
tags:
  - 异常
  - 日志
  - 网页接口
  - Python技术栈
lesson: 33
---

> **本课图解**（点击可放大）

![第 33 课 把项目变成服务：异常、日志与网页接口（1/5）](/images/lessons/py-tech-stack/33-01.jpg)
![第 33 课 把项目变成服务：异常、日志与网页接口（2/5）](/images/lessons/py-tech-stack/33-02.jpg)
![第 33 课 把项目变成服务：异常、日志与网页接口（3/5）](/images/lessons/py-tech-stack/33-03.jpg)
![第 33 课 把项目变成服务：异常、日志与网页接口（4/5）](/images/lessons/py-tech-stack/33-04.jpg)
![第 33 课 把项目变成服务：异常、日志与网页接口（5/5）](/images/lessons/py-tech-stack/33-05.jpg)

---

> 本课定位：Python 工程化① —— [第 32 课](/py-tech-stack/32-nlp/)的 `handle()` 只能在自己电脑上「摆摊」，这一课给它租门面、请前台、装监控、配独立工具箱。[NLP](/py-tech-stack/32-nlp/) 入门 16 课已收官，从这里开始进入「工程化 + 服务化」。

---

## 一、生活化引入：从「摆摊」到「开店」

第 32 课结束时，你手里有一台很好用的「机器」：

```text
python day32_assistant.py --ask "番茄还有货吗？"
查库存(番茄)=番茄 还剩 十份
```

这像什么？像你在小区门口**摆了个摊**：熟人走到你面前喊一句，你答一句。生意能做，但有四个硬伤：

1. **只有你能摆**：别人得坐在你这台电脑前敲命令行，手机、浏览器都用不了。
2. **出事就翻摊**：谁要是递过来一张不是纸条的东西（比如一个数字），整个程序当场报错倒地，后面排队的人全干等。
3. **没人记账**：今天来了多少人、谁没办成、哪一单最慢、几点崩过一次——全凭你脑子记。
4. **锅碗瓢盆全堆一张桌上**：这台电脑的 Python 里装了 53 个包（本机 `pip freeze` 实测 53 行），A 项目要旧版本、B 项目要新版本，升级一个就可能把另一个搞坏。

「工程化」要解决的就是这四件事，用开店来打比方：

| 摆摊 | 开店 | 本课对应的技术 |
|---|---|---|
| 熟人站你面前喊 | 客人按门牌号找上门 | HTTP 服务：`http://127.0.0.1:8765/` |
| 你亲耳听、亲口答 | 前台接待：把客人的话翻译成标准格式 | `http.server`：解析请求、返回响应 |
| 递错东西你就翻摊 | 前台先挡一道，出事先安抚客人、内部再复盘 | 异常处理：`try / except`、统一错误响应 |
| 靠脑子记今天的事 | 值班记录本：谁来过、办成没有、花多久 | 日志：`logging` 写文件 |
| 所有店共用一张桌子 | 每家店一套自己的工具箱 | 虚拟环境：`venv` + `requirements.txt` |

> 一句话记住：**工程化 = 别人能用 + 出错能查 + 换台机器能跑。**

---

## 二、先看现状：第 32 课的 `handle()` 缺哪四样

不急着写新代码，先用四条真实验证看清差距（每条 1 分钟，共 4 分钟）：

| # | 现状实验 | 真实结果 | 说明什么 |
|---|---|---|---|
| 1 | `python day32_assistant.py --ask "番茄还有货吗？"` | 只在终端打一行字 | 没有「门面」，别人用不了 |
| 2 | `day32_assistant.handle("E1", 123)` | `AttributeError: 'int' object has no attribute 'strip'` | 传错类型直接炸穿，没有边界 |
| 3 | 翻遍 `code/` 目录 | 没有任何日志文件 | 出过什么事，查不到 |
| 4 | `python -m pip freeze` 数行数 | `53` 行 | 所有项目共用一个环境，53 个包互相牵连 |

第 2 条不是编的，是实测：

```text
>>> import day32_assistant as A
>>> A.handle("E1", 123)
Traceback (most recent call last):
  ...
AttributeError: 'int' object has no attribute 'strip'
```

为什么？`handle()` 里有一句 `if not (text or "").strip():`——`123` 是数字，数字没有 `strip`（去空格）这个方法，于是当场抛异常。在你的命令行里，这只意味着「打了一行红字」；可要是挂到网上，**任何一个路人发一个数字过来，服务就挂一次**。

> 本课的最小可验证闭环（先记住这个终点）：**浏览器或程序访问 `http://127.0.0.1:8765/` → 发一句话 → 收到 [JSON](/py-tech-stack/10-json/) 回复；发一条坏请求 → 收到 400/413/500 的 JSON，服务不死；打开 `服务日志.log` 查得到这一单。**

---

## 三、构建顺序路线表（先看全图，再动手）

| 步 · 解决什么问题 | 新增或改动什么 | 验证点（肉眼可见） | 分钟 |
|---|---|---|---|
| 0 · 看清差距 | 四条现状实验 | `handle(123)` 真炸、没有日志文件、53 个包 | 5 |
| 1 · 出错不再炸穿 | `try / except / else / finally`、`raise`、自定义异常 | 跑 `day33_errors_basics.py` 看到 8 段输出 | 20 |
| 2 · 出事能查 | `logging` 五级别、`FileHandler`、`propagate` | `日志实验.log` 里有 4 行带时间戳的记录 | 15 |
| 3 · 换机器能跑 | `venv`、`pip freeze`、`requirements.txt` | `in_venv=True`；`pip freeze` 从空到 `six==1.17.0` | 15 |
| 4 · 业务层不崩 | 新文件 `day33_service.py`：`ChatService.ask()` | 6 种输入得到 6 种结局，日志一单一条 | 20 |
| 5 · 别人能用 | 新文件 `day33_server.py` + `day33_page.html` | 浏览器打开网页、点按钮看到回复 | 30 |
| 6 · 能验收 | 新文件 `day33_client.py`：14 条用例 | 14 行「HTTP 200/400/404/405/413」 | 15 |
| 7 · 兜底与收尾 | 500 兜底、并发、55 项自检、8 个坑 | `55 / 55 项通过` | 20 |

合计约 **2 小时 20 分钟**。时间不够时，今天只做到第 4 步（约 60 分钟）也能拿到一个「不会崩、会记账」的服务层；第 5—6 步留到明天接着做，代码都在 `code/` 里，随时能续。

本课最终的文件地图（全部在 `code/`）：

| 文件 | 角色 | 属于哪一步 |
|---|---|---|
| `day33_errors_basics.py` | 异常语法实验（8 段） | 第 1 步 |
| `day33_logging_basics.py` | 日志实验（6 段） | 第 2 步 |
| `requirements.txt` | 依赖清单（本课为空，只有注释） | 第 3 步 |
| `day33_service.py` | 服务层：`ChatService.ask()` | 第 4 步 |
| `day33_server.py` | HTTP 门面：`GET /`、`POST /api/chat` | 第 5 步 |
| `day33_page.html` | 网页（浏览器里看到的那个页面） | 第 5 步 |
| `day33_client.py` | 客户端验收（14 条用例 + `--raw` + `--boom`） | 第 6 步 |
| `day33_check.py` | 自检 55 项（会真起服务、真发 HTTP 请求） | 第 7 步 |
| `day33_errors.py` | 八个坑逐个复现 | 第 7 步 |
| `day33_handcalc.py` | 手算七段（状态码/级别/耗时/字节/端口/概率/容量） | 第 7 步 |
| `_hw33_check.py` | 三条作业的答案复核 | 作业 |

---

## 四、第 1 步：异常处理 —— 出错时别让摊子翻掉（约 20 分钟）

### 1.1 异常是什么（大白话）

**异常**（exception，读音「伊克塞普申」）就是「计划外的事」。饭店后厨：菜炒糊了、煤气没了、客人点了菜单上没有的菜——都算异常。

- 没有预案：厨师当场愣住，整家店停摆。程序里就是**红色报错（traceback）＋整个程序退出**。
- 有预案：着火了就灭火、菜没了就换一道、客人点不到就道歉推荐别的。程序里就是 **`try` 先试，出事走 `except` 预案**。

### 1.2 四个块：try / except / else / finally

| 块 | 英文直译 | 什么时候执行 | 饭店类比 |
|---|---|---|---|
| `try` | 尝试 | 总是先执行 | 后厨开始做菜 |
| `except` | 除了……之外（这里指「出了某类事就接住」） | `try` 里出了对应异常才执行 | 着火了 → 灭火预案 |
| `else` | 否则（没出事） | `try` 里**没**出事才执行 | 顺利出锅 → 上菜 |
| `finally` | 最终 | **不管出不出事**都执行 | 关火、关煤气（必须做） |

记住两个顺序就够考试用：

- 不出错：`try → else → finally`（`except` 不执行）
- 出错：`try → except → finally`（`else` 不执行；`try` 里出错点后面的代码也不再执行）

### 1.3 实跑：8 段异常实验（约 5 分钟）

下面这段完整代码可以直接复制到 `day33_errors_basics.py` 运行（本机已实跑，输出紧跟在后面）。每段的关键行都写了中文注释：

```python
# -*- coding: utf-8 -*-
"""
day33_errors_basics.py —— 第 33 课·第 1 站：异常处理（try / except / raise）语法实验

跑法：python day33_errors_basics.py
看什么：
    1. try / except / else / finally 四个块谁先谁后
    2. 五种最常见的异常长什么样（名字 + 消息）
    3. 子类异常要写在父类前面（JSONDecodeError 是 ValueError 的儿子）
    4. raise：自己主动抛异常，把「不合理」挡在门口
    5. 自定义异常：给错误起名字、带错误码
    6. 异常链 raise ... from ...：保留真凶
    7. 裸 except 的危害：把真 bug 也吞了
"""
import json


def demo_order_ok():
    print("【1】不出错时：try → else → finally")
    try:
        print("  A. try 里：开始算 10 / 2")
        x = 10 / 2
    except ZeroDivisionError:
        print("  B. except 里：不会走到这里")
    else:
        print("  C. else 里：算成功了，x =", x)
    finally:
        print("  D. finally 里：不管成不成功都走这里")


def demo_order_fail():
    print("【2】出错时：try → except → finally（else 不执行）")
    try:
        print("  A. try 里：开始算 10 / 0")
        x = 10 / 0
        print("  B. 这一行永远不会执行")
    except ZeroDivisionError as e:
        print("  C. except 里：抓到", type(e).__name__, "→", e)
    else:
        print("  D. else 里：不会走到这里")
    finally:
        print("  E. finally 里：不管成不成功都走这里")


def demo_types():
    print("【3】五种常见异常，长什么样")
    cases = [
        ("把文字转数字", lambda: int("abc")),
        ("除以零", lambda: 1 / 0),
        ("字典里找不存在的键", lambda: {"a": 1}["b"]),
        ("打开不存在的文件", lambda: open("不存在的文件.txt", encoding="utf-8")),
        ("解析坏掉的 JSON", lambda: json.loads("{bad")),
    ]
    for name, fn in cases:
        try:
            fn()
        except Exception as e:
            print("  %s → %s: %s" % (name, type(e).__name__, e))


def demo_subclass():
    print("【4】子类要写在父类前面：JSONDecodeError 是 ValueError 的儿子")
    print("  issubclass(JSONDecodeError, ValueError) =",
          issubclass(json.JSONDecodeError, ValueError))
    try:
        json.loads("{bad")
    except ValueError:                   # 父类写在前面：先把子类接走了
        print("  父类 except ValueError 写在前面 → 它把 JSONDecodeError 也接住了")
    except json.JSONDecodeError:         # 这行永远轮不到
        print("  这行永远不会执行（死代码）")
    try:
        json.loads("{bad")
    except json.JSONDecodeError as e:    # 子类写前面，才抓得精确
        print("  子类 except JSONDecodeError 写在前面 → 精确抓到", type(e).__name__)


def demo_raise():
    print("【5】raise：自己主动抛异常，把不合理挡在门口")

    def check_age(age):
        if not isinstance(age, int) or isinstance(age, bool):
            raise TypeError("年龄必须是整数，收到 %s" % type(age).__name__)
        if age < 0 or age > 150:
            raise ValueError("年龄不合理：%d" % age)
        return age

    for bad in ["十八", -3, 200]:
        try:
            check_age(bad)
        except (TypeError, ValueError) as e:
            print("  输入 %r → %s: %s" % (bad, type(e).__name__, e))
    print("  输入 30 → 返回", check_age(30))


class ServiceError(Exception):
    """服务层自己的异常：除了消息，还多带两个字段（错误码、HTTP 状态码）"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)        # 让 str(e) 等于 message
        self.code = code                 # 给程序看：EMPTY_TEXT / TOO_LONG ...
        self.message = message           # 给人看：中文说明
        self.http_status = http_status   # 给 HTTP 层看：400 / 413 ...


def demo_custom():
    print("【6】自定义异常：给错误起名字，带上给程序看的错误码")
    try:
        raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
    except ServiceError as e:
        print("  code=%s http_status=%d message=%s" % (e.code, e.http_status, e.message))
    e2 = ServiceError("TOO_LONG", "消息太长", 413)
    print("  isinstance(e2, Exception) =", isinstance(e2, Exception))
    print("  str(e2) =", str(e2))


def demo_chain():
    print("【7】异常链 raise ... from ...：保留「真凶」")

    def load_config(raw):
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError("配置不是合法 JSON") from e

    try:
        load_config("{oops")
    except ValueError as e:
        print("  外层：%s: %s" % (type(e).__name__, e))
        print("  真凶：%s: %s" % (type(e.__cause__).__name__, e.__cause__))


def demo_bare_except():
    print("【8】裸 except 的危害：把真 bug 也吞了")

    def add_one(x):
        return x + 1

    def swallow_all(fn, *args):
        try:
            return fn(*args)
        except:                       # 裸 except：连 TypeError 都吞掉
            return "出错了"

    def only_type_error(fn, *args):
        try:
            return fn(*args)
        except TypeError as e:        # 只抓自己认识的
            return "TypeError: %s" % e

    print("  swallow_all(add_one, 1) =", swallow_all(add_one, 1))
    print("  swallow_all(add_one, 'a') =", swallow_all(add_one, "a"), "← 错误被吞，调用方以为没事")
    print("  only_type_error(add_one, 'a') =", only_type_error(add_one, "a"))
    # 真正危险的：名字写错也是「错误」，裸 except 一样吞
    def buggy():
        return totle                 # 故意写错：totle 没定义

    try:
        buggy()
    except NameError as e:
        print("  不吞的话能看到：NameError:", e)
    print("  被吞的话只会看到：", swallow_all(buggy), "← 没人知道代码里有拼写错误")


if __name__ == "__main__":
    demo_order_ok()
    demo_order_fail()
    demo_types()
    demo_subclass()
    demo_raise()
    demo_custom()
    demo_chain()
    demo_bare_except()
```

真实输出（Python 3.13.14）：

```text
【1】不出错时：try → else → finally
  A. try 里：开始算 10 / 2
  C. else 里：算成功了，x = 5.0
  D. finally 里：不管成不成功都走这里
【2】出错时：try → except → finally（else 不执行）
  A. try 里：开始算 10 / 0
  C. except 里：抓到 ZeroDivisionError → division by zero
  E. finally 里：不管成不成功都走这里
【3】五种常见异常，长什么样
  把文字转数字 → ValueError: invalid literal for int() with base 10: 'abc'
  除以零 → ZeroDivisionError: division by zero
  字典里找不存在的键 → KeyError: 'b'
  打开不存在的文件 → FileNotFoundError: [Errno 2] No such file or directory: '不存在的文件.txt'
  解析坏掉的 JSON → JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
【4】子类要写在父类前面：JSONDecodeError 是 ValueError 的儿子
  issubclass(JSONDecodeError, ValueError) = True
  父类 except ValueError 写在前面 → 它把 JSONDecodeError 也接住了
  子类 except JSONDecodeError 写在前面 → 精确抓到 JSONDecodeError
【5】raise：自己主动抛异常，把不合理挡在门口
  输入 '十八' → TypeError: 年龄必须是整数，收到 str
  输入 -3 → ValueError: 年龄不合理：-3
  输入 200 → ValueError: 年龄不合理：200
  输入 30 → 返回 30
【6】自定义异常：给错误起名字，带上给程序看的错误码
  code=EMPTY_TEXT http_status=400 message=消息不能为空
  isinstance(e2, Exception) = True
  str(e2) = 消息太长
【7】异常链 raise ... from ...：保留「真凶」
  外层：ValueError: 配置不是合法 JSON
  真凶：JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
【8】裸 except 的危害：把真 bug 也吞了
  swallow_all(add_one, 1) = 2
  swallow_all(add_one, 'a') = 出错了 ← 错误被吞，调用方以为没事
  only_type_error(add_one, 'a') = TypeError: can only concatenate str (not "int") to str
  不吞的话能看到：NameError: name 'totle' is not defined
  被吞的话只会看到： 出错了 ← 没人知道代码里有拼写错误
```

### 1.4 代码拆解：8 段各看什么

| 段 | 看什么 | 结论 |
|---|---|---|
| 【1】【2】 | 打印顺序 | 不出错走 `try→else→finally`；出错走 `try→except→finally`；`finally` 永远执行 |
| 【3】 | 五种异常的名字和消息 | 异常名是英文，但句式固定：`类型: 说明`；看多了就认得 |
| 【4】 | 父子类顺序 | `JSONDecodeError` 是 `ValueError` 的儿子；父类写前面会把儿子一起接走，后面的子类分支成「死代码」 |
| 【5】 | `raise TypeError(...)` / `raise ValueError(...)` | 自己主动抛：把不合理的输入挡在门口，而不是让它流进后面的代码 |
| 【6】 | `class ServiceError(Exception)` | 自定义异常：除了消息，还带 `code`（给程序）和 `http_status`（给 HTTP 层） |
| 【7】 | `raise ValueError(...) from e` | 异常链：外层说「配置不是合法 JSON」，`__cause__` 保留真凶 `JSONDecodeError` |
| 【8】 | 裸 `except:` 吞掉 `TypeError` 和 `NameError` | 不报错但结果是错的——比报错更危险 |

### 1.5 五种常见异常（英语薄弱处展开）

| 异常名 | 拆开看（英文直译） | 人话 | 最小例子 |
|---|---|---|---|
| `ValueError` | value 值 + error 错 | 值不对 | `int("abc")` |
| `TypeError` | type 类型 | 类型不对（拿文字当数字用） | `"a" + 1` |
| `KeyError` | key 钥匙（[字典](/py-tech-stack/05-dict/)的键） | 字典里没这把钥匙 | `{"a":1}["b"]` |
| `ZeroDivisionError` | zero 零 + division 除法 | 除以零 | `1 / 0` |
| `FileNotFoundError` | file 文件 + not found 没找到 | 文件不存在 | `open("不存在的文件.txt")` |
| `JSONDecodeError` | JSON + decode 解码 | 这串文字不是合法 JSON | `json.loads("{bad")` |
| `AttributeError` | attribute 属性 | 这个东西身上没有这个功能 | `(123).strip()` |
| `IndexError` | index 下标 | 列表没那么长 | `[1,2][5]` |

实测的真实消息（抄下来，以后见到就认识）：

```text
把文字转数字 → ValueError: invalid literal for int() with base 10: 'abc'
除以零 → ZeroDivisionError: division by zero
字典里找不存在的键 → KeyError: 'b'
打开不存在的文件 → FileNotFoundError: [Errno 2] No such file or directory: '不存在的文件.txt'
解析坏掉的 JSON → JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
```

### 1.6 为什么 `except` 要「从具体到宽泛」

Python 的规则：**一个 `try` 的多个 `except`，从上往下试，谁先匹配上就进谁，后面的不再看**。而「儿子」也算「爸爸」的一种（`issubclass(JSONDecodeError, ValueError)` 实测 `True`）。

所以：

```python
try:
    json.loads("{bad")
except ValueError:              # 爸爸站前面 → 把儿子也接走了
    print("被 ValueError 接住")
except json.JSONDecodeError:    # 永远轮不到（死代码）
    print("永远不执行")
```

正确顺序是**具体在前、宽泛在后**，最后可以放一个 `except Exception as e:` 兜底（但要在里面记<mark class="term-hl">日志</mark>，不能吞）。

### 1.7 raise：自己主动抛异常

程序自己发现「不对劲」时，要**当场喊停**，而不是硬着头皮往下算：

```python
def check_age(age):
    if not isinstance(age, int) or isinstance(age, bool):
        raise TypeError("年龄必须是整数，收到 %s" % type(age).__name__)
    if age < 0 or age > 150:
        raise ValueError("年龄不合理：%d" % age)
    return age
```

实测：`"十八"` → `TypeError: 年龄必须是整数，收到 str`；`-3` / `200` → `ValueError: 年龄不合理：…`；`30` → 正常返回 30。

### 1.8 自定义异常：给错误起名字、带错误码

Python 自带的异常只带一句消息。可做服务时，外面（HTTP 层、客户端）需要的是**能判断的错误码**，里面（日志）需要的是**给人看的说明**。于是自己定义一个：

```python
class ServiceError(Exception):
    def __init__(self, code, message, http_status=400):
        super().__init__(message)        # 让 str(e) 等于 message
        self.code = code                 # 给程序看：EMPTY_TEXT / TOO_LONG ...
        self.message = message           # 给人看：中文说明
        self.http_status = http_status   # 给 HTTP 层看：400 / 413 ...
```

三个字段各管一件事，这是本课服务层的「通用错误格式」：`code` 机器读、`error` 人读、`http_status` 决定 HTTP 回什么状态码。

### 1.9 异常链：`raise ... from ...`

底层报的是 `JSONDecodeError`（「第 1 行第 2 列期望一个属性名」），对用户太天书。包一层变成 `ValueError("配置不是合法 JSON")`，同时用 `from e` 把真凶挂在 `__cause__` 上：

```text
外层：ValueError: 配置不是合法 JSON
真凶：JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
```

### 1.10 裸 `except` 为什么危险

```python
try:
    return fn(*args)
except:            # 什么都抓
    return "出错了"
```

实测：`swallow_all(add_one, "a")` 返回「出错了」，调用方以为没事；更狠的是[函数](/py-tech-stack/08-def/)里把 `total` 拼成 `totle`，裸 `except` 也会把 `UnboundLocalError` 吞掉，函数「正常」返回 0——**不报错，但结果是错的**。

> 记住三条铁律：① 只抓你认识的异常；② 抓到了要么记日志、要么给用户一句人话；③ 完整堆栈只进日志，不进给用户的响应。

### 1.11 验证点（第 1 步做完该看到什么）

跑 `python day33_errors_basics.py`，应当看到 8 段输出：`【1】` 里只有 A、C、D 三行；`【2】` 里只有 A、C、E 三行；`【4】` 里出现「这行永远不会执行（死代码）」；`【8】` 最后一行是「被吞的话只会看到： 出错了」。看到这些，第 1 步过关。

---

## 五、第 2 步：日志 —— 店里的值班记录本（约 15 分钟）

### 2.1 为什么不能继续用 print

`print` 是「喊一嗓子」：喊完就散了，没有时间、没有级别、不能只留一份在文件里、上线后想关掉还得改代码。**日志**（logging，读音「劳金」）是「值班记录本」：每条都带时间、级别、出处，能同时打到屏幕和写进文件，还能按级别一键调「记多细」。

| 对比项 | `print` | `logging` |
|---|---|---|
| 有没有级别（能一键调粗细） | 没有，只能删代码 | 有：DEBUG/INFO/WARNING/ERROR/CRITICAL |
| 有没有时间 | 没有 | 有（`%(asctime)s`） |
| 能不能同时打屏幕 + 写文件 | 不能 | 能（挂多个 Handler） |
| 上线后想关掉调试信息 | 得改代码 | 把门槛调到 INFO 即可 |
| 能不能按模块开关 | 不能 | 能（按 logger 名字） |

### 2.2 五个级别：数值 10 / 20 / 30 / 40 / 50

| 级别 | 数值 | 英文直译 | 什么时候用 | 本课里的例子 |
|---|---|---|---|---|
| `DEBUG` | 10 | 调试 | 开发时自己看的细节（每个变量值） | 一般不开 |
| `INFO` | 20 | 信息 | 正常业务流水 | `rid=W0001 ok route=task ms=0.1` |
| `WARNING` | 30 | 警告 | 不太对劲但还能跑 | `fail code=EMPTY_TEXT`（请求被拒 400） |
| `ERROR` | 40 | 错误 | 出错了，这件事没办成 | `crash RuntimeError`（500，带堆栈） |
| `CRITICAL` | 50 | 严重 | 整个服务要挂了 | 启动失败等 |

规则只有一条：**记录级别 ≥ 门槛才打出来**。默认门槛是 `WARNING(30)`——所以什么都不配时，`logging.info(...)` 是看不见的（很多人第一次用 logging 以为坏了，其实是这个原因）。

### 2.3 实跑：6 段日志实验（约 4 分钟）

```python
# -*- coding: utf-8 -*-
"""
day33_logging_basics.py —— 第 33 课·第 1 站：日志（logging）基础实验

跑法：python -u day33_logging_basics.py 2>&1
看什么：
    1. 默认只有 WARNING 及以上能打出来
    2. basicConfig(level=...) 控制「门槛」
    3. 写进文件：FileHandler + Formatter（时间、级别、名字、消息）
    4. 父子 logger 的冒泡（propagate）
    5. 为什么不能一直用 print
"""
import logging
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "日志实验.log")


def demo_default():
    print("【1】什么都不配置：只有 WARNING 及以上才打出来（默认门槛 WARNING=30）")
    logging.warning("我是 WARNING，默认能看到")
    logging.info("我是 INFO，默认看不到")
    logging.error("我是 ERROR，默认能看到")


def demo_debug():
    print("【2】basicConfig 设成 DEBUG(10)：五个级别全出来")
    logging.basicConfig(level=logging.DEBUG,
                        format="  %(levelname)-8s | %(name)s | %(message)s",
                        stream=sys.stdout, force=True)
    logging.debug("DEBUG：给开发自己看的细节（每个变量值）")
    logging.info("INFO：正常业务流水（收到请求、处理完成）")
    logging.warning("WARNING：不太对劲但还能跑（请求被拒 400）")
    logging.error("ERROR：出错了，这件事没办成（500 崩溃）")
    logging.critical("CRITICAL：整个服务要挂了")


def demo_warning_only():
    print("【3】门槛调到 WARNING(30)：INFO 和 DEBUG 被挡在门外（5 条只剩 3 条）")
    logging.basicConfig(level=logging.WARNING,
                        format="  %(levelname)-8s | %(name)s | %(message)s",
                        stream=sys.stdout, force=True)
    logging.debug("DEBUG 被挡")
    logging.info("INFO 被挡")
    logging.warning("WARNING 能出")
    logging.error("ERROR 能出")
    logging.critical("CRITICAL 能出")


def demo_file():
    print("【4】写进文件：FileHandler + Formatter（时间已打码成 HH:MM:SS）")
    if os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)
    logger = logging.getLogger("day33.file_demo")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    fh = logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", "%H:%M:%S"))
    logger.addHandler(fh)

    logger.info("服务启动 port=8765")
    logger.info("rid=W0001 route=task ms=0.4")
    logger.warning("rid=W0002 code=EMPTY_TEXT 消息不能为空")
    logger.error("rid=W0003 后端崩溃 RuntimeError: 模拟")
    fh.close()
    logger.removeHandler(fh)

    raw = open(LOG_PATH, encoding="utf-8").read().strip().split("\n")
    masked = [re.sub(r"^\d\d:\d\d:\d\d", "HH:MM:SS", line) for line in raw]
    for line in masked:
        print("  " + line)
    print("  文件里实际有 %d 行，每行都带时间戳（这里打码了）" % len(raw))


def demo_propagate():
    print("【5】父子 logger：子记录默认往父记录器「冒泡」")
    parent = logging.getLogger("demo5")
    child = logging.getLogger("demo5.service")
    parent.setLevel(logging.INFO)
    parent.propagate = False
    child.setLevel(logging.INFO)
    h_parent = logging.StreamHandler(sys.stdout)
    h_parent.setFormatter(logging.Formatter("  [父] %(name)s: %(message)s"))
    h_child = logging.StreamHandler(sys.stdout)
    h_child.setFormatter(logging.Formatter("  [子] %(name)s: %(message)s"))
    parent.addHandler(h_parent)
    child.addHandler(h_child)

    print("  propagate=True（默认）：父和子各打一次，同一条消息出现两遍 →")
    child.info("下单成功")
    child.propagate = False
    print("  propagate=False：只打子的一次 →")
    child.info("下单成功")
    parent.removeHandler(h_parent)
    child.removeHandler(h_child)


def demo_print_vs_log():
    print("【6】为什么不能一直用 print")
    print("  print：没有级别（关不掉）、没有时间、没有出处、不能同时写文件")
    print("  logging：有级别可开关、有时间、有 logger 名字、能同时打屏幕+写文件")


if __name__ == "__main__":
    demo_default()
    demo_debug()
    demo_warning_only()
    demo_file()
    demo_propagate()
    demo_print_vs_log()
```

真实输出（`python -u day33_logging_basics.py 2>&1`；文件里的时间戳打码成了 `HH:MM:SS`）：

```text
【1】什么都不配置：只有 WARNING 及以上才打出来（默认门槛 WARNING=30）
WARNING:root:我是 WARNING，默认能看到
ERROR:root:我是 ERROR，默认能看到
【2】basicConfig 设成 DEBUG(10)：五个级别全出来
  DEBUG    | root | DEBUG：给开发自己看的细节（每个变量值）
  INFO     | root | INFO：正常业务流水（收到请求、处理完成）
  WARNING  | root | WARNING：不太对劲但还能跑（请求被拒 400）
  ERROR    | root | ERROR：出错了，这件事没办成（500 崩溃）
  CRITICAL | root | CRITICAL：整个服务要挂了
【3】门槛调到 WARNING(30)：INFO 和 DEBUG 被挡在门外（5 条只剩 3 条）
  WARNING  | root | WARNING 能出
  ERROR    | root | ERROR 能出
  CRITICAL | root | CRITICAL 能出
【4】写进文件：FileHandler + Formatter（时间已打码成 HH:MM:SS）
  HH:MM:SS | INFO     | day33.file_demo | 服务启动 port=8765
  HH:MM:SS | INFO     | day33.file_demo | rid=W0001 route=task ms=0.4
  HH:MM:SS | WARNING  | day33.file_demo | rid=W0002 code=EMPTY_TEXT 消息不能为空
  HH:MM:SS | ERROR    | day33.file_demo | rid=W0003 后端崩溃 RuntimeError: 模拟
  文件里实际有 4 行，每行都带时间戳（这里打码了）
【5】父子 logger：子记录默认往父记录器「冒泡」
  propagate=True（默认）：父和子各打一次，同一条消息出现两遍 →
  [子] demo5.service: 下单成功
  [父] demo5.service: 下单成功
  propagate=False：只打子的一次 →
  [子] demo5.service: 下单成功
【6】为什么不能一直用 print
  print：没有级别（关不掉）、没有时间、没有出处、不能同时写文件
  logging：有级别可开关、有时间、有 logger 名字、能同时打屏幕+写文件
```

### 2.4 拆解：Logger → Handler → Formatter 三层

生活化：**记录员 → 本子 → 格式模板**。

| 角色 | 类 | 管什么 | 本课代码 |
|---|---|---|---|
| 记录员 | `logging.getLogger("day33.service")` | 名字、级别门槛、要不要往上级冒泡 | `logger = logging.getLogger("day33.service")` |
| 本子 | `FileHandler` / `StreamHandler` | 写到哪个文件、还是打到屏幕 | `logging.FileHandler(LOG_PATH, mode="a", encoding="utf-8")` |
| 格式模板 | `Formatter` | 每条长什么样（时间、级别、名字、消息） | `"%(asctime)s ｜ %(levelname)-8s ｜ %(name)s ｜ %(message)s"` |

几个容易懵的点，一次说清：

1. `basicConfig(..., force=True)`：`basicConfig` 只在「还没有任何 Handler」时生效；加 `force=True` 强制重配，实验里才能连着换三次门槛。生产代码里通常只配一次。
2. `stream=sys.stdout`：默认日志打到 `stderr`（标准错误），重定向到文件时顺序会乱；实验里显式写 stdout，输出顺序才和代码一致。
3. `%(levelname)-8s`：`-8` 表示左对齐占 8 格，让 `INFO` 和 `CRITICAL` 对齐——和 `%-4s` 是同一个老知识（第 1 课学过的格式化）。
4. `mode="a"` 追加、`mode="w"` 覆盖：服务日志必须用 `a`（追加），否则每次重启把昨天的记录冲掉。
5. `logger.propagate = False`：子记录器默认会把记录往父记录器送（冒泡）；父子都挂了 Handler 时，同一条会打两遍。实验【5】实测：`propagate=True` 时 `[子]` `[父]` 各打一次；设 `False` 后只打 `[子]` 一次。
6. `logger.exception(...)`：只能在 `except` 块里用，等价于 `logger.error(..., exc_info=True)`——**自动把完整堆栈写进日志**。这就是第 7 步「500 堆栈只进日志」的实现手段。

### 2.5 本课的两份日志：业务账 + 门房账

开店有两本账，本课分开记：

| 日志文件 | 记录器名 | 谁写 | 一条长什么样 | 用来查什么 |
|---|---|---|---|---|
| `服务日志.log` | `day33.service` | 服务层 `ChatService.ask()` | `16:05:05 ｜ INFO ｜ day33.service ｜ rid=W0001 ok route=task intent=stock_check chars=7 ms=0.1` | 这一单办成没有、走了哪条路、花多久、崩在哪 |
| `服务访问.log` | `day33.http` | HTTP 层 `ChatHandler` | `16:05:05 ｜ INFO ｜ day33.http ｜ POST /api/chat -> 200 rid=W0001 0.4ms json` | 谁在什么时候敲了哪个门、回了什么状态码、耗时多少 |

两本账靠什么串起来？**`rid`（请求编号）**。用户在网页上看到「服务内部错误，已记录（请求编号 W0005）」，你拿 `W0005` 去两份日志里一搜，就能把「哪次访问 → 哪一单业务 → 什么错」对上号。

> 记住：日志里**永远不要**记密码、身份证号、完整手机号；给用户看的错误消息里**永远不要**放堆栈。堆栈只进日志。

---

## 六、第 3 步：虚拟环境 —— 每家店一套自己的工具箱（约 15 分钟）

### 3.1 为什么需要（问题 → 动作 → 验证）

**问题**：所有项目共用一个 Python，就像所有店共用一张工作台：A 店要 `numpy 1.x`、B 店要 `numpy 2.x`，谁先动手谁赢，另一个店的菜就做不成了。本机全局环境 `pip freeze` 实测有 **53 个包**，全是混在一起的。

**动作**：给这个项目单独建一个「工具箱」——**虚拟环境**（virtual environment，简称 venv）。

**验证**：`.venv\Scripts\python.exe -c "import sys; print(sys.prefix != sys.base_prefix)"` 打印 `True`，就说明你用的是独立工具箱里的 Python。

### 3.2 venv 到底是什么（三句话）

1. 它复制一份「Python 解释器的入口 + 一套独立的第三方包目录（`site-packages`）+ pip」，不是复制整个 Python（所以几秒钟就好）。
2. 你用它里面的 `python.exe` 跑代码，导入的第三方包就只从这个工具箱里找。
3. 所谓「激活」（activate）只是把 `.venv\Scripts` 放到 PATH 最前面，让你敲 `python` 时自动用工具箱里的那个；**不激活也行**，直接写 `.venv\Scripts\python.exe xxx.py` 效果完全一样。

### 3.3 实跑：从空环境到装一个包（约 5 分钟）

以下命令在临时目录里执行（不把几千个环境文件塞进 `code/`），真实输出：

```text
$ python -m venv .venv
（没有任何输出 = 成功）

$ .venv\Scripts\python.exe --version
Python 3.13.14

$ .venv\Scripts\python.exe -c "import sys; print(sys.prefix != sys.base_prefix)"
True

$ .venv\Scripts\python.exe -m pip list
Package Version
------- -------
pip     26.1.2

$ .venv\Scripts\python.exe -m pip freeze
（空 = 新环境里一个第三方包都没有）

$ .venv\Scripts\python.exe -m pip install six
Collecting six
  Using cached six-1.17.0-py2.py3-none-any.whl.metadata (1.7 kB)
Using cached six-1.17.0-py2.py3-none-any.whl (11 kB)
Installing collected packages: six
Successfully installed six-1.17.0

$ .venv\Scripts\python.exe -m pip freeze
six==1.17.0
```

### 3.4 五个命令，够用一学期

| 想干什么 | 命令（Windows） | 说明 |
|---|---|---|
| 建工具箱 | `python -m venv .venv` | 没输出 = 成功；目录名习惯叫 `.venv` |
| 看工具箱里的 Python | `.venv\Scripts\python.exe --version` | 不激活也能直接用 |
| 激活（可选） | `.venv\Scripts\activate`（cmd）/ `source .venv/Scripts/activate`（bash） | 激活后敲 `python` 就用工具箱里的 |
| 装包 | `.venv\Scripts\python.exe -m pip install 包名` | 用 `python -m pip` 比直接 `pip` 稳，不会装错环境 |
| 导出 / 还原依赖清单 | `.venv\Scripts\python.exe -m pip freeze > requirements.txt` / `pip install -r requirements.txt` | 换机器时一条命令还原 |

### 3.5 requirements.txt：项目的「采购清单」

格式很简单：**一行一个包，`包名==版本号`**，`#` 开头是注释。本课的清单在 `code/requirements.txt`：

```python
# 第 33 课 · 项目依赖清单（requirements.txt）
# 格式：包名==版本，一行一个；# 开头是注释，pip 会忽略
# 本课的小助手只用 Python 标准库（http.server / json / logging / urllib），
# 所以没有必须安装的第三方包——这份清单为空是正常的，不是漏写。
# 以后要用第三方库时，照下面的样子写（版本号用 pip freeze 查）：
# six==1.17.0
```

为什么是空的？因为第 32 课的小助手和第 33 课的服务，用的全是 Python **标准库**（`json`、`logging`、`http.server`、`urllib`、`math`、`fractions`）——装好 Python 就自带，不需要额外安装。**空清单是正确状态，不是漏写**。等以后用到第三方库（比如 `numpy`、`python-docx`、`openpyxl`），`pip freeze` 会把它们连同版本号一起写进去。

### 3.6 实测说明（如实记录）

- 本机在新建的 `.venv` 里执行 `pip install six` **成功**（走本机缓存的 wheel：`six-1.17.0`），随后 `pip freeze` 输出 `six==1.17.0`。
- 不同机器、不同网络可能失败。失败时先看报错：连不上/超时就换镜像源 `-i https://pypi.tuna.tsinghua.edu.cn/simple`，公司网络被拦就找管理员。**本课不依赖任何第三方包，装不上也不影响上课。**
- PowerShell 里激活若报「禁止运行脚本」，不用去改系统策略，直接用 `.venv\Scripts\python.exe xxx.py` 跑就行。

### 3.7 英语小词表（第 3 步）

| 词 | 读音提示 | 意思 |
|---|---|---|
| virtual | 「沃雀儿」 | 虚拟的 |
| environment | 「因外润门特」 | 环境 |
| venv | 读字母 v-e-n-v | virtual environment 的缩写 |
| activate | 「艾克提维特」 | 激活 |
| requirement | 「瑞快尔门特」 | 需求；`requirements.txt` 就是「需求清单」 |
| freeze | 「弗里兹」 | 冻结（把当前装的版本原样冻下来） |
| package | 「派克基奇」 | 包 |

---

## 七、第 4 步：服务层 —— 把 `handle()` 包成「不会崩、会记账」的 `ask()`（约 20 分钟）

### 4.1 这一步解决什么问题

第 32 课的 `handle(mid, text)` 有两个毛病：**外面给什么它都敢接**（给个 `123` 就炸），**干完活什么也不记**（没有日志）。但你不能直接去改 `day32_assistant.py`——那是上一课的成品，改了它，第 32 课的 50 项自检、报告数字全得跟着变。

正确做法是**包一层**（和前面「只加不改」的套路一样）：

```text
外面（浏览器 / 客户端 / 定时任务）
        │  只认一个方法：svc.ask(text)
        ▼
ChatService.ask()          ← 本步新建：校验 → 调 handle → 记账 → 统一响应
        │
        ▼
day32_assistant.handle()   ← 原封不动
```

| 层 | 文件 | 管什么 | 不知道什么 |
|---|---|---|---|
| 回答层 | `day32_assistant.py` | 这句话该走哪条路、怎么答 | 不知道 HTTP，也不知道日志 |
| 服务层 | `day33_service.py` | 输入合不合法、出错怎么兜、这一单记什么账 | 不知道对方是浏览器还是命令行 |
| 门面层 | `day33_server.py`（下一步） | HTTP 协议：路径、方法、状态码 | 不知道业务怎么回答 |

每层只操心自己的事，这就是「分层」。

### 4.2 统一响应：不管成功失败，形状都一样

服务层对外只承诺一件事：**`ask()` 永远返回一个字典，绝不抛异常**。

成功时：

| 字段 | 例子 | 给谁看 |
|---|---|---|
| `ok` | `true` | 程序：成没成 |
| `rid` | `"W0001"` | 程序/人：请求编号，查日志用 |
| `code` | `"OK"` | 程序：结果码 |
| `route` | `"task"` | 程序：走了哪条路（task / feedback / clarify / chat） |
| `intent` | `"stock_check"` | 程序：办事线的具体意图 |
| `reply` | `"查库存(番茄)=番茄 还剩 十份"` | 人：给用户的回复 |
| `elapsed_ms` | `0.1` | 程序：这一单花了多少毫秒 |

失败时：

| 字段 | 例子 | 说明 |
|---|---|---|
| `ok` | `false` | |
| `rid` | `"W0005"` | |
| `code` | `"TOO_LONG"` | 机器可判断的错误码 |
| `error` | `"消息太长（201 字），上限 200 字"` | 给人看的中文说明 |
| `http_status` | `413` | 建议 HTTP 层用的状态码（HTTP 层可以不用它，自己决定） |
| `elapsed_ms` | `0.0` | |

服务层自己的 4 个错误码先背下来（自测要考）；HTTP 层另有 8 个，下一步讲：

| 错误码 | 什么情况 | 谁拦的 | 建议 HTTP 状态码 |
|---|---|---|---|
| `BAD_TYPE` | `text` 不是字符串（数字、`None`、列表） | 服务层 | 400 |
| `EMPTY_TEXT` | 空串或全是空格 | 服务层 | 400 |
| `TOO_LONG` | 超过 200 个字符 | 服务层 | 413 |
| `INTERNAL` | 后端（`handle`）抛了没预料到的异常 | 服务层兜底 | 500 |
| `BAD_REQUEST` | 请求 JSON 里没有 `text` 字段 | HTTP 层 | 400 |
| `BAD_JSON` | 请求体根本不是合法 JSON | HTTP 层 | 400 |
| `BAD_ENCODING` | 请求体不是 UTF-8 字节 | HTTP 层 | 400 |
| `TOO_LARGE` | 请求体超过 4096 字节 | HTTP 层 | 413 |
| `LENGTH_REQUIRED` | 请求头没带 `Content-Length` | HTTP 层 | 411 |
| `BAD_LENGTH` | `Content-Length` 不是数字 | HTTP 层 | 400 |
| `NOT_FOUND` | 路径不存在 | HTTP 层 | 404 |
| `METHOD_NOT_ALLOWED` | 路径存在但方法不对（如 GET `/api/chat`） | HTTP 层 | 405 |

### 4.3 完整代码（逐段中文注释）

```python
# -*- coding: utf-8 -*-
"""
day33_service.py —— 第 33 课·第 2 站：服务层（把第 32 课的 handle() 包成「不会崩、会记账」的 ask()）

    外面（HTTP / 命令行 / 定时任务）      只认一个方法：svc.ask(text)
        │
        ├─ 校验：不是字符串 → BAD_TYPE(400)
        │        空串/全空格 → EMPTY_TEXT(400)
        │        超过 200 字 → TOO_LONG(413)
        ├─ 干活：day32_assistant.handle(rid, text)
        ├─ 记账：每一条都写进 服务日志.log（成功 INFO / 被拒 WARNING / 崩溃 ERROR + 堆栈）
        └─ 回话：永远返回同一种形状的字典（ok / rid / code / …），绝不把异常甩给外面

两种「错」要分清：
    ServiceError（预料之中）→ 给用户看 message，记 WARNING，带 http_status
    其他 Exception（没预料到）→ 给用户只留「内部错误 + 请求编号」，堆栈只进日志，记 ERROR
"""
import json
import logging
import os
import time

import day32_assistant as A

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "服务日志.log")
MAX_TEXT = 200          # 单条消息最多 200 个字符（中文约 600 字节）

logger = logging.getLogger("day33.service")


class ServiceError(Exception):
    """预料之中的错：带错误码（给程序）+ 中文说明（给人）+ HTTP 状态码"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


class ChatService:
    """一个服务对象管所有请求：校验 → 调 handle → 记账 → 返回统一形状"""

    def __init__(self, handler=None, log_path=None):
        self.handler = handler or A.handle      # 默认用第 32 课的小助手；测试时可换成别的函数
        self.log_path = log_path or LOG_PATH
        self.requests = 0                        # 一共来了多少单
        self.ok_count = 0                        # 办成了多少单
        self.error_count = 0                     # 拒了/崩了多少单
        self.elapsed = []                        # 每单耗时（毫秒），给 /api/stats 用
        self._setup_logging()

    def _setup_logging(self):
        """日志只写文件（服务日志.log），格式：时间 | 级别 | 记录器名 | 内容"""
        logger.setLevel(logging.INFO)
        logger.propagate = False
        for h in list(logger.handlers):          # 换日志文件时先把旧文件关掉
            logger.removeHandler(h)
            h.close()
        fh = logging.FileHandler(self.log_path, mode="a", encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(fh)

    def ask(self, text, mid=None):
        """唯一入口：收到一句话 → 永远返回字典（ok=True 或 ok=False），绝不抛异常"""
        t0 = time.perf_counter()
        self.requests += 1
        rid = mid or ("W%04d" % self.requests)   # 请求编号：用户报障时报它，就能在日志里查到这一单

        try:
            # ---------- 第 1 关：类型 ----------
            if not isinstance(text, str):
                raise ServiceError("BAD_TYPE",
                                   "text 必须是字符串，收到的是 %s" % type(text).__name__, 400)
            text = text.strip()                  # 去掉首尾空格/换行
            # ---------- 第 2 关：空 ----------
            if text == "":
                raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
            # ---------- 第 3 关：长度 ----------
            if len(text) > MAX_TEXT:
                raise ServiceError("TOO_LONG",
                                   "消息太长（%d 字），上限 %d 字" % (len(text), MAX_TEXT), 413)

            # ---------- 干活：第 32 课的 handle ----------
            rec = self.handler(rid, text)

            ms = (time.perf_counter() - t0) * 1000
            self.ok_count += 1
            self.elapsed.append(ms)
            logger.info("rid=%s ok route=%s intent=%s chars=%d ms=%.1f",
                        rid, rec["route"], rec["intent"], len(text), ms)
            return {"ok": True, "rid": rid, "code": "OK",
                    "route": rec["route"], "intent": rec["intent"],
                    "reply": rec["reply"], "elapsed_ms": round(ms, 1)}

        except ServiceError as e:
            # 预料之中：记 WARNING，把中文说明给用户
            ms = (time.perf_counter() - t0) * 1000
            self.error_count += 1
            self.elapsed.append(ms)
            logger.warning("rid=%s fail code=%s http=%d msg=%s ms=%.1f",
                           rid, e.code, e.http_status, e.message, ms)
            return {"ok": False, "rid": rid, "code": e.code, "error": e.message,
                    "http_status": e.http_status, "elapsed_ms": round(ms, 1)}

        except Exception as e:
            # 没预料到：记 ERROR + 完整堆栈（logger.exception 会自动带上 traceback）
            ms = (time.perf_counter() - t0) * 1000
            self.error_count += 1
            self.elapsed.append(ms)
            logger.exception("rid=%s crash %s: %s", rid, type(e).__name__, e)
            return {"ok": False, "rid": rid, "code": "INTERNAL",
                    "error": "服务内部错误，已记录（请求编号 %s）" % rid,
                    "http_status": 500, "elapsed_ms": round(ms, 1)}

    def stats(self):
        """给 /api/stats 用的体检数字"""
        n = len(self.elapsed)
        avg = sum(self.elapsed) / n if n else 0.0
        return {"service": "day33-chat", "requests": self.requests,
                "ok": self.ok_count, "errors": self.error_count,
                "avg_ms": round(avg, 2),
                "max_ms": round(max(self.elapsed), 2) if n else 0.0}


def _demo():
    """命令行直接跑：看三种结局（成功 / 被拒 / 太长）"""
    svc = ChatService()
    cases = ["番茄还有货吗？", "苹果很新鲜，价格便宜，满意。", "", "   ", 123, "长" * 201]
    for c in cases:
        r = svc.ask(c)
        if r["ok"]:
            reply = r["reply"] if len(r["reply"]) <= 30 else r["reply"][:30] + "…"
            print("[%s] ok=True  code=%-10s route=%-8s reply=%s" % (
                r["rid"], r["code"], r["route"], reply))
        else:
            print("[%s] ok=False code=%-10s http=%d error=%s" % (
                r["rid"], r["code"], r["http_status"], r["error"]))
    s = svc.stats()
    print("统计：requests=%d ok=%d errors=%d" % (s["requests"], s["ok"], s["errors"]))


if __name__ == "__main__":
    _demo()
```

### 4.4 实跑：6 种输入，6 种结局（约 2 分钟）

```text
python day33_service.py
```

真实输出：

```text
[W0001] ok=True  code=OK         route=task     reply=查库存(番茄)=番茄 还剩 十份
[W0002] ok=True  code=OK         route=feedback reply=已登记为【好评】（好评 -19.373 / 差评 -22.3…
[W0003] ok=False code=EMPTY_TEXT http=400 error=消息不能为空
[W0004] ok=False code=EMPTY_TEXT http=400 error=消息不能为空
[W0005] ok=False code=BAD_TYPE   http=400 error=text 必须是字符串，收到的是 int
[W0006] ok=False code=TOO_LONG   http=413 error=消息太长（201 字），上限 200 字
统计：requests=6 ok=2 errors=4
```

对照着看这 6 行，服务层的价值一眼可见：

| 编号 | 输入 | 结局 | 如果直接调 `handle()` 会怎样 |
|---|---|---|---|
| W0001 | 「番茄还有货吗？」 | `ok=True route=task` | 正常 |
| W0002 | 「苹果很新鲜，价格便宜，满意。」 | `ok=True route=feedback` | 正常（回复太长被截断显示） |
| W0003 | 空串 | `EMPTY_TEXT` 400 | `handle` 会回「（空消息）…」，不报错但语义含糊 |
| W0004 | 三个空格 | `EMPTY_TEXT` 400 | 同上 |
| W0005 | 数字 `123` | `BAD_TYPE` 400 | **`AttributeError` 直接炸穿** |
| W0006 | 201 个「长」 | `TOO_LONG` 413 | 会硬算，可能拖慢或撑爆内存 |

### 4.5 代码拆解

| 位置 | 在干什么 | 为什么这么写 |
|---|---|---|
| `__init__(handler=None, log_path=None)` | `handler` 默认用 `A.handle`；`log_path` 默认 `服务日志.log` | 留两个「可替换的插口」：测试时能换成假函数（第 7 步的 `--boom`、`_hw33_check.py` 都靠它） |
| `_setup_logging()` | 先移除旧 Handler 再挂新的 `FileHandler` | 同一进程里多次创建 `ChatService`（测试会这样）不会重复打日志 |
| `t0 = time.perf_counter()` | 记开始时间 | 用 `perf_counter` 而不是 `time.time()`：前者是「秒表」，专门量耗时，不受系统时间调整影响 |
| `self.requests += 1` / `rid = "W%04d"` | 一单一个编号，补零到 4 位 | `%04d`：1 → `0001`；排序、对账都整齐 |
| 第 1 关 `isinstance(text, str)` | 不是字符串就 `raise ServiceError` | 把 `handle(123)` 的 `AttributeError` 挡在门外 |
| `text = text.strip()` | 去掉首尾空格/换行 | 用户从网页多敲了一个换行，不该算「有内容」 |
| 第 2 关 `text == ""` | 空串 → `EMPTY_TEXT` | |
| 第 3 关 `len(text) > MAX_TEXT` | 超长 → `TOO_LONG` 413 | 注意 `len()` 数的是「字符」不是字节：201 个汉字 = 603 字节 |
| `rec = self.handler(rid, text)` | 真正干活 | 这一行可能抛任何异常 |
| `except ServiceError` | 预料之中：记 `WARNING`，返回中文 `error` | 用户能看懂，日志不用堆栈 |
| `except Exception` | 没预料到：`logger.exception` 记 `ERROR` + 堆栈，返回 `INTERNAL` | **给用户的只有「内部错误 + 请求编号」**，堆栈留在日志里给开发看 |
| `self.elapsed.append(ms)` | 每单耗时都存下来 | `stats()` 算平均/最大用；也留给第 7 步的「平均会被慢请求骗」 |
| `stats()` | 返回 `requests / ok / errors / avg_ms / max_ms` | 给 `/api/stats` 做健康体检 |

### 4.6 服务日志长什么样（真实样本）

`python day33_service.py` 跑完，`服务日志.log` 里是这样 6 行（**时间与 ms 每次跑都不同，这里只是本机一次的样本**）：

```text
2026-12-17 16:04:37 | INFO     | day33.service | rid=W0001 ok route=task intent=stock_check chars=7 ms=0.1
2026-12-17 16:04:37 | INFO     | day33.service | rid=W0002 ok route=feedback intent=None chars=14 ms=15.7
2026-12-17 16:04:37 | WARNING  | day33.service | rid=W0003 fail code=EMPTY_TEXT http=400 msg=消息不能为空 ms=0.0
2026-12-17 16:04:37 | WARNING  | day33.service | rid=W0004 fail code=EMPTY_TEXT http=400 msg=消息不能为空 ms=0.0
2026-12-17 16:04:37 | WARNING  | day33.service | rid=W0005 fail code=BAD_TYPE http=400 msg=text 必须是字符串，收到的是 int ms=0.0
2026-12-17 16:04:37 | WARNING  | day33.service | rid=W0006 fail code=TOO_LONG http=413 msg=消息太长（201 字），上限 200 字 ms=0.0
```

三个细节值得注意：

1. 成功的两单是 `INFO`，被拒的四单是 `WARNING`——**一眼就能筛出「哪些单没办成」**。
2. 反馈那条（W0002）耗时 15.7 ms，办事那条（W0001）只有 0.1 ms——因为反馈专线要做分词 + 朴素贝叶斯 + TF-IDF + 余弦 + 归堆五道工序，重得多。这就是「日志能告诉你性能花在哪」。
3. 每条都有 `rid`——一单一条，不多不少。

### 4.7 验证点（第 4 步做完该看到什么）

1. `python day33_service.py` 最后一行是 `统计：requests=6 ok=2 errors=4`。
2. 打开 `code/服务日志.log`，能看到上面那种带时间、级别、`rid` 的 6 行（你跑一次会多 6 行，因为用追加模式）。
3. 把 `123` 换成 `[1, 2]` 再跑：仍然得到 `BAD_TYPE`，不是 `AttributeError`。

---

## 八、第 5 步：网页接口 —— 用标准库把服务「挂」到网上（约 30 分钟）

### 5.1 这一步解决什么问题

服务层 `svc.ask(text)` 已经不会崩、会记账，但它还只是 Python 里的一个方法——**只有会写 Python 的人能用**。这一步给它装一扇「门」：任何人（浏览器、手机、别的程序）只要会发 HTTP 请求，就能用到它。

生活化：**HTTP 就像寄信 / 点菜**。

- 你走进饭店，服务员不会读心，他只认三样：**用什么方式**（堂食还是打包 = 方法 GET/POST）、**点哪道菜**（路径 `/api/chat`）、**要什么口味**（请求体 `{"text": "..."}`）。
- 后厨做完，端回来一个托盘：**结果码**（200 成了 / 400 你点错了 / 500 后厨炸了）、**说明**（Content-Type）、**菜**（响应体 JSON）。

### 5.2 一个 HTTP 请求 / 响应长什么样

**请求**（客户端 → 服务端）：

| 部分 | 例子 | 说明 |
|---|---|---|
| 请求行 | `POST /api/chat HTTP/1.1` | 方法 + 路径 + 协议版本 |
| 请求头 | `Content-Type: application/json; charset=utf-8`<br>`Content-Length: 21` | 关于请求体的说明：什么格式、多少字节 |
| 空行 | | 头和体之间必须空一行 |
| 请求体 | `{"text": "番茄还有货吗？"}` | 真正要送的内容（UTF-8 字节） |

**响应**（服务端 → 客户端）：

| 部分 | 例子 | 说明 |
|---|---|---|
| 状态行 | `HTTP/1.0 200 OK` | 状态码 + 一句英文说明 |
| 响应头 | `Content-Type: application/json; charset=utf-8`<br>`Content-Length: 132` | 响应体什么格式、多少字节 |
| 响应体 | `{"ok": true, "rid": "W0001", ...}` | JSON 文字 |

> 记住：**`Content-Length` 永远写「字节数」**，不是「字符数」。一个汉字在 UTF-8 里占 3 字节，「番茄还有货吗？」7 个字 = 21 字节；写错成 7，对方只读 7 个字节，JSON 被拦腰截断。

### 5.3 GET 和 POST：什么时候用哪个

| 方法 | 英文直译 | 干什么 | 本课用在哪 | 能不能带请求体 |
|---|---|---|---|---|
| `GET` | 获取 | 「给我看看」——只读，不改东西 | `GET /`（网页）、`GET /api/health`、`GET /api/stats` | 一般不带 |
| `POST` | 投递 | 「帮我办件事」——提交内容 | `POST /api/chat`（发一句话） | 带 |
| `PUT` / `DELETE` / `PATCH` | 放 / 删 / 补 | 改、删、局部改 | 本课不支持 → 回 405 | — |

约定俗成：**查东西用 GET，办事/提交用 POST**。所以 `GET /api/chat` 是错的（回 405），`POST /api/health` 也是错的（回 405）。

### 5.4 状态码：看百位数字就知道是谁的错

| 家族 | 含义 | 谁的责任 | 本课用到的 |
|---|---|---|---|
| `1xx` | 信息，还在处理 | — | 无 |
| `2xx` | 成功 | — | `200 OK` |
| `3xx` | 重定向，换个地址 | — | 无 |
| `4xx` | 客户端错了（你发的不对） | 客户端 | `400`、`404`、`405`、`411`、`413` |
| `5xx` | 服务端错了（我这边出问题） | 服务端 | `500` |

本课每个状态码的「人话」：

| 状态码 | 英文名 | 人话 | 本课什么时候出现 |
|---|---|---|---|
| 200 | OK | 办成了 | 正常问答、健康检查、网页 |
| 400 | Bad Request | 你发的东西不对 | 空消息、数字 text、缺 `text`、不是 JSON、不是 UTF-8 |
| 404 | Not Found | 没这个地址 | `GET /api/nope` |
| 405 | Method Not Allowed | 地址对、方法不对 | `GET /api/chat`、`POST /api/health`、`PUT /api/chat` |
| 411 | Length Required | 你没告诉我内容有多长 | 请求头缺 `Content-Length` |
| 413 | Payload Too Large | 内容太大了 | 请求体 > 4096 字节，或消息 > 200 字 |
| 500 | Internal Server Error | 我这边崩了 | 后端 `handle` 抛异常（`--boom` 演示） |

### 5.5 完整代码：`day33_server.py`

```python
# -*- coding: utf-8 -*-
"""
day33_server.py —— 第 33 课·第 3 站：HTTP 门面（标准库 http.server，不装任何第三方库）

    浏览器 / 客户端
        │  HTTP 请求（方法 + 路径 + 头 + 体）
        ▼
    ChatHandler（本文件）           ← 管「协议」：路径对不对、方法对不对、JSON 合不合法、状态码
        │  调用 service.ask(text)
        ▼
    ChatService（day33_service）    ← 管「业务」：校验内容、调 handle、记账、兜底
        │
        ▼
    day32_assistant.handle()        ← 管「回答」：路由 + 反馈 + 办事

接口一览：
    GET  /              网页（day33_page.html）
    GET  /api/health    健康检查 {"ok": true, "service": "day33-chat", ...}
    GET  /api/stats     体检数字（请求数 / 成功 / 失败 / 平均耗时 / 最大耗时）
    POST /api/chat      请求体 {"text": "番茄还有货吗？"} → 200 {"ok": true, "reply": ...}
                        出错：400（请求不对）/ 413（太长）/ 500（后端崩了）

跑法：
    python day33_server.py --port 8765
    python day33_server.py --port 8765 --boom     # 故意让后端崩溃，用来看 500 兜底
"""
import argparse
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from day33_service import ChatService

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE_NAME = "day33-chat"
MAX_BODY = 4096                       # 请求体最大字节数（中文 1 字 3 字节 → 约 1365 字）
PAGE_PATH = os.path.join(HERE, "day33_page.html")
ACCESS_LOG = os.path.join(HERE, "服务访问.log")

access = logging.getLogger("day33.http")


def setup_access_log(path=None):
    """访问日志：谁、什么时候、访问了哪个地址、状态码、耗时、请求编号"""
    access.setLevel(logging.INFO)
    access.propagate = False
    for h in list(access.handlers):
        access.removeHandler(h)
        h.close()
    fh = logging.FileHandler(path or ACCESS_LOG, mode="a", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        "%Y-%m-%d %H:%M:%S"))
    access.addHandler(fh)


class ChatHandler(BaseHTTPRequestHandler):
    server_version = "Day33Chat/1.0"
    service = None                    # 由 make_server 注入一个 ChatService

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        """关掉 http.server 默认往屏幕打的访问日志，改由 _log_access 写进 logger"""
        pass

    def _log_access(self, status, rid="-", note=""):
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d rid=%s %.1fms %s",
                    self.command, self.path, status, rid, ms, note)

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 必须是「字节数」，不是字数
        if allow:
            self.send_header("Allow", allow)                 # 405 时告诉对方允许什么方法
        self.end_headers()
        self.wfile.write(body)
        self._log_access(status, rid, "json")

    def _send_html(self, status, html):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self._log_access(status, "-", "html")

    def _crash(self, e):
        """HTTP 层的最后一道兜底：连处理请求的代码都崩了，也要回一个 500 JSON，别让连接裸奔"""
        access.exception("未捕获异常 %s: %s", type(e).__name__, e)
        try:
            self._send_json(500, {"ok": False, "code": "INTERNAL",
                                  "error": "服务器内部错误，已记录"})
        except Exception:
            pass

    # ---------- GET ----------
    def do_GET(self):
        self._t0 = time.perf_counter()
        try:
            path = self.path.split("?", 1)[0]
            if path == "/":
                with open(PAGE_PATH, encoding="utf-8") as f:
                    self._send_html(200, f.read())
            elif path == "/api/health":
                self._send_json(200, {"ok": True, "service": SERVICE_NAME,
                                      "requests": self.service.requests,
                                      "errors": self.service.error_count})
            elif path == "/api/stats":
                self._send_json(200, self.service.stats())
            elif path == "/api/chat":
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "/api/chat 请用 POST，不要用 GET"}, allow="POST")
            else:
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
        except Exception as e:
            self._crash(e)

    # ---------- POST ----------
    def do_POST(self):
        self._t0 = time.perf_counter()
        try:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/api/health", "/api/stats"):
                self._send_json(405, {"ok": False, "code": "METHOD_NOT_ALLOWED",
                                      "error": "%s 只支持 GET" % path}, allow="GET")
                return
            if path != "/api/chat":
                self._send_json(404, {"ok": False, "code": "NOT_FOUND",
                                      "error": "没有这个地址：%s" % path})
                return

            # 1) 读 Content-Length（必须先知道对方要发多少字节）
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

            # 4) 交给服务层（业务校验、异常兜底都在里面）
            result = self.service.ask(obj["text"])
            status = result.pop("http_status", 200 if result["ok"] else 400)
            self._send_json(status, result, rid=result.get("rid", "-"))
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


class ChatHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # Windows 上默认的 SO_REUSEADDR 允许「两个服务绑同一个端口」还不报错（会悄悄抢流量）。
    # 关掉它：端口被占时直接报 WinError 10048，让我们第一时间发现。
    allow_reuse_address = False


def make_server(host="127.0.0.1", port=8765, service=None, access_log=None):
    """造一个服务器对象（还没开始接客）。port=0 表示「让系统挑一个空闲端口」。"""
    setup_access_log(access_log)
    svc = service or ChatService()
    handler_cls = type("BoundChatHandler", (ChatHandler,), {"service": svc})
    httpd = ChatHTTPServer((host, port), handler_cls)
    return httpd


def _boom(rid, text):
    """--boom 演示用：不管问什么都抛异常，用来看 500 兜底"""
    raise RuntimeError("模拟后端崩溃（--boom 演示用）")


def main():
    ap = argparse.ArgumentParser(description="社区团购小助手 · 网页服务")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--boom", action="store_true", help="让后端一定抛异常，演示 500 兜底")
    args = ap.parse_args()

    svc = ChatService(handler=_boom) if args.boom else ChatService()
    try:
        httpd = make_server(args.host, args.port, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (args.port, type(e).__name__, e))
        print("换个端口试试：python day33_server.py --port %d" % (args.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手 · 网页服务已启动" + ("（--boom 崩溃演示模式）" if args.boom else ""))
    print("  网页：    http://%s:%d/" % (args.host, real_port))
    print("  聊天：    POST http://%s:%d/api/chat   请求体 {\"text\": \"番茄还有货吗？\"}" % (args.host, real_port))
    print("  健康检查：GET  http://%s:%d/api/health" % (args.host, real_port))
    print("  访问日志：%s" % os.path.basename(ACCESS_LOG))
    print("  服务日志：服务日志.log")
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

### 5.6 网页：`day33_page.html`

网页只干一件事：把输入框里的字，用 `fetch` 发一个 POST 给 `/api/chat`，把回来的 `reply` 显示出来。注意它和服务端是**同一个地址**下的两个文件——服务器把 `/` 指向这个 HTML，把 `/api/chat` 指向 JSON 接口。

```python
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>社区团购小助手 · 网页版</title>
<style>
  body{margin:0;background:#f0f3f7;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:#2b2b2b;}
  .wrap{max-width:620px;margin:32px auto;padding:0 16px;}
  .hd{background:#1f4e79;color:#fff;padding:20px 24px;border-radius:8px 8px 0 0;}
  .hd h1{margin:0;font-size:20px;}
  .hd p{margin:6px 0 0;font-size:13px;opacity:.9;}
  .card{background:#fff;border:1px solid #e3e8ee;border-top:none;padding:20px 24px;border-radius:0 0 8px 8px;}
  textarea{width:100%;box-sizing:border-box;height:78px;padding:10px;font-size:15px;border:1px solid #cbd5e1;border-radius:6px;resize:vertical;}
  .row{margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;}
  button{border:none;border-radius:6px;padding:9px 18px;font-size:15px;cursor:pointer;}
  .send{background:#1f4e79;color:#fff;}
  .chip{background:#eaf2fb;color:#1f4e79;font-size:13px;padding:6px 10px;}
  .reply{margin-top:16px;background:#eef4fb;border-left:4px solid #5b9bd5;padding:12px 14px;border-radius:0 6px 6px 0;font-size:15px;line-height:1.7;min-height:24px;white-space:pre-wrap;}
  .meta{margin-top:8px;font-size:12px;color:#667085;}
</style>
</head>
<body>
<div class="wrap">
  <div class="hd">
    <h1>社区团购小助手 · 网页版</h1>
    <p>第 33 课：浏览器 → POST /api/chat → day32_assistant.handle() → 回复</p>
  </div>
  <div class="card">
    <textarea id="text" placeholder="说一句话，例如：番茄还有货吗？"></textarea>
    <div class="row">
      <button class="send" id="send">发送</button>
      <button class="chip" data-t="番茄还有货吗？">番茄还有货吗？</button>
      <button class="chip" data-t="土豆送到乡下多少钱？">土豆送到乡下多少钱？</button>
      <button class="chip" data-t="苹果很新鲜，价格便宜，满意。">苹果很新鲜，价格便宜，满意。</button>
    </div>
    <div class="reply" id="reply">（回复会显示在这里）</div>
    <div class="meta" id="meta"></div>
  </div>
</div>
<script>
  const box = document.getElementById("text");
  const reply = document.getElementById("reply");
  const meta = document.getElementById("meta");
  async function send(text) {
    reply.textContent = "思考中…";
    meta.textContent = "";
    try {
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: {"Content-Type": "application/json; charset=utf-8"},
        body: JSON.stringify({text: text})
      });
      const data = await r.json();
      reply.textContent = data.reply || ("[" + data.code + "] " + (data.error || ""));
      meta.textContent = "HTTP " + r.status + " · code=" + data.code + " · route=" + (data.route || "-") + " · rid=" + (data.rid || "-");
    } catch (e) {
      reply.textContent = "连不上服务：" + e;
    }
  }
  document.getElementById("send").onclick = () => send(box.value);
  box.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(box.value);
  });
  document.querySelectorAll(".chip").forEach((b) => {
    b.onclick = () => { box.value = b.dataset.t; send(b.dataset.t); };
  });
</script>
</body>
</html>
```

### 5.7 把服务跑起来（约 5 分钟）

**终端 A**（服务窗口，别关）：

```text
python day33_server.py --port 8765
```

真实输出：

```text
社区团购小助手 · 网页服务已启动
  网页：    http://127.0.0.1:8765/
  聊天：    POST http://127.0.0.1:8765/api/chat   请求体 {"text": "番茄还有货吗？"}
  健康检查：GET  http://127.0.0.1:8765/api/health
  访问日志：服务访问.log
  服务日志：服务日志.log
  按 Ctrl+C 停止
```

**终端 B**（客户端窗口）发一条原始请求，看完整 JSON：

```text
python day33_client.py --port 8765 --raw "番茄还有货吗？"
```

真实输出（`rid` 是当时那次跑的第 6 单；`elapsed_ms` 每次都不一样，只看数量级）：

```text
HTTP 200  application/json; charset=utf-8
{
  "ok": true,
  "rid": "W0006",
  "code": "OK",
  "route": "task",
  "intent": "stock_check",
  "reply": "查库存(番茄)=番茄 还剩 十份",
  "elapsed_ms": 0.1
}
```

**浏览器**里：打开 `http://127.0.0.1:8765/`，会看到「社区团购小助手 · 网页版」页面——输入框下面有三个样例按钮（「番茄还有货吗？」「土豆送到乡下多少钱？」「苹果很新鲜，价格便宜，满意。」），点一下，下面蓝色框里就出现回复，小字显示 `HTTP 200 · code=OK · route=task · rid=W0007`（编号取决于你前面一共发过几单）。也可以在输入框里自己打字，按「发送」或 `Ctrl+Enter`。

> `127.0.0.1` 叫「本机回环地址」：意思是「这台电脑自己」。所以这个服务只有你自己的电脑能访问，别人访问不到——正好适合练习。端口 `8765` 是随便挑的一个大于 1024 的号（见手算第 6 段）。

### 5.8 接口一览表

| 方法 | 路径 | 请求体 | 成功响应 | 失败响应 |
|---|---|---|---|---|
| GET | `/` | 无 | 200 + 网页 HTML | 页面文件缺失 → 500 |
| GET | `/api/health` | 无 | 200 `{"ok":true,"service":"day33-chat","requests":N,"errors":M}` | — |
| GET | `/api/stats` | 无 | 200 `{"requests":N,"ok":K,"errors":E,"avg_ms":…,"max_ms":…}` | — |
| POST | `/api/chat` | `{"text":"…"}` | 200 `{"ok":true,"rid":…,"code":"OK","route":…,"intent":…,"reply":…,"elapsed_ms":…}` | 400 / 411 / 413 / 500 |
| 其他 | 任意 | — | — | 404（地址不存在）/ 405（方法不对） |

### 5.9 代码拆解：一次 `POST /api/chat` 要过五关

| 关 | 代码位置 | 检查什么 | 不过关的结局 |
|---|---|---|---|
| 第 1 关：路径 | `if path != "/api/chat"` | 地址对不对 | 404 `NOT_FOUND` |
| 第 2 关：长度 | `raw_len = self.headers.get("Content-Length")` | 有没有告诉我多少字节、是不是数字、是不是 ≤ 4096 | 411 / 400 `BAD_LENGTH` / 413 `TOO_LARGE` |
| 第 3 关：字节 → 文字 | `raw.decode("utf-8")` | 是不是合法 UTF-8 | 400 `BAD_ENCODING` |
| 第 4 关：文字 → JSON | `json.loads(text)`、`isinstance(obj, dict)`、`"text" in obj` | 是不是 JSON 对象、有没有 `text` 字段 | 400 `BAD_JSON` / `BAD_REQUEST` |
| 第 5 关：业务 | `self.service.ask(obj["text"])` | 内容合不合法、后端会不会崩 | 400 / 413（服务层）/ 500（服务层兜底） |

**为什么要把「协议的事」和「业务的事」分开？** 因为 400/404/405/411/413 这些是「HTTP 层的规矩」——不管你的助手是查库存还是写诗，规矩都一样；而 `EMPTY_TEXT`、`TOO_LONG`、`INTERNAL` 是「业务层的规矩」。分层之后，以后把助手换成别的功能，HTTP 层一行都不用改。

几个容易忽略的实现细节：

1. **`self.send_response(status)` 之后必须 `end_headers()` 再写 body**：HTTP 是「先发头、空一行、再发体」；少调 `end_headers()` 客户端会一直等。
2. **`Content-Length` 用 `len(body)`（bytes 的长度）**：`body` 已经是 `.encode("utf-8")` 之后的字节串，所以 `len(body)` 就是字节数。如果对字符串取 `len`，中文会少算。
3. **405 要带 `Allow` 头**：告诉对方「这个地址允许什么方法」，这是 HTTP 的礼貌（本课实测 `GET /api/chat` 返回 `Allow: POST`）。
4. **`log_message` 被我们覆盖成 `pass`**：`http.server` 默认会往屏幕打一行 `127.0.0.1 - - [时间] "POST /api/chat HTTP/1.1" 200 -`，格式老、不能分级；我们关掉它，改用自己的 `access.info(...)`，和另一本账同一个格式。
5. **`ChatHTTPServer.allow_reuse_address = False`**：Windows 上默认的 `SO_REUSEADDR` 允许「两个服务绑同一个端口还不报错」（实测确实能绑上，等于悄悄抢客）。关掉之后，端口被占就直接报 `WinError 10048`，问题第一时间暴露。
6. **`ThreadingHTTPServer`**：每来一个请求开一个线程处理，所以一个慢请求不会把后面的人全堵住（第 7 步用 5 线程 × 3 次实测）。
7. **`_crash()` 是 HTTP 层的最后一道兜底**：万一处理请求的代码本身有 bug（比如网页文件被删了），也要回一个 500 JSON，而不是让连接裸奔。
8. **`make_server()` 把「造服务器」和「开始接客」分开**：测试时用 `port=0` 让系统挑空闲端口、`serve_forever()` 放后台线程，就能在一台机器上同时起好几个服务互不干扰。

### 5.10 访问日志长什么样（真实样本）

`服务访问.log` 里就是下面这样（时间与毫秒每次不同；`rid=-` 表示这单在 HTTP 层就被拦下或不是聊天请求，没进服务层）：

```text
2026-12-17 16:05:05 | INFO     | day33.http | GET /api/health -> 200 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 200 rid=W0001 0.4ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 200 rid=W0002 16.3ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 400 rid=W0003 0.2ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 400 rid=W0004 0.2ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 400 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 400 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 400 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/chat -> 413 rid=W0005 0.2ms json
2026-12-17 16:05:05 | INFO     | day33.http | GET /api/nope -> 404 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | GET /api/chat -> 405 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | POST /api/health -> 405 rid=- 0.1ms json
2026-12-17 16:05:05 | INFO     | day33.http | GET / -> 200 rid=- 0.2ms html
2026-12-17 16:05:05 | INFO     | day33.http | GET /api/stats -> 200 rid=- 0.2ms json
2026-12-17 16:05:08 | INFO     | day33.http | POST /api/chat -> 200 rid=W0006 0.3ms json
```

对照 `服务日志.log` 看：访问日志里有 3 条 400 是 `rid=-`（分别是 BAD_REQUEST、BAD_JSON、BAD_ENCODING），这些单**根本没进服务层**；而 400 的 `rid=W0003`、`W0004` 和 413 的 `rid=W0005` 是进了服务层又被拒的。两本账一对，就知道每个错是在哪一层被拦的。

### 5.11 为什么用标准库，不用 Flask / FastAPI

| | 标准库 `http.server`（本课） | Flask / FastAPI（工业界常用） |
|---|---|---|
| 要装第三方包吗 | 不用，Python 自带 | 要 `pip install` |
| 代码量 | 约 250 行，每一行都看得见 | 十几行装饰器就搞定 |
| 能不能看清 HTTP 细节 | 能：状态码、头、Content-Length 全在自己手里 | 框架藏起来了 |
| 性能 / 功能 | 教学够用，不适合正式上线 | 生产级：路由、模板、并发、校验都有 |
| 适合什么时候学 | 第一次理解「请求→处理→响应」 | 理解之后，下一阶段换 |

> 一句话：**框架换的是写法，不换的是「请求 → 处理 → 响应」三段**。这一课把三段亲手搭一遍，下一阶段再看 Flask，你会一眼看出它替你省了哪几行。

### 5.12 验证点（第 5 步做完该看到什么）

1. 终端 A 打印 6 行启动信息，最后一行「按 Ctrl+C 停止」。
2. 浏览器打开 `http://127.0.0.1:8765/`，点「番茄还有货吗？」→ 蓝色框显示「查库存(番茄)=番茄 还剩 十份」，小字 `HTTP 200 · code=OK · route=task · rid=…`。
3. `code/服务访问.log` 新增一行 `POST /api/chat -> 200 rid=…`。
4. 在浏览器地址栏直接打开 `http://127.0.0.1:8765/api/health`，看到 `{"ok": true, "service": "day33-chat", "requests": 1, "errors": 0}`。
5. 按 `Ctrl+C` 停止服务，终端打印「收到 Ctrl+C，正在停止…」「已停止」。

---

## 九、第 6 步：客户端验收 —— 14 条用例敲一遍（约 15 分钟）

### 6.1 这一步解决什么问题

网页点一点只能证明「正常情况能通」。可服务上线后 90% 的时间在处理「不正常」：空消息、数字、乱码、超长、路径写错、方法用错。**验收 = 用程序把这些坏情况全发一遍，看服务是不是每次都按约定回话**。手点浏览器测不出这些，得写客户端。

### 6.2 标准库 `urllib` 的三个角色

| 角色 | 写法 | 说明 |
|---|---|---|
| 请求对象 | `urllib.request.Request(url, data=..., method="POST")` | 把「地址 + 方法 + 头 + 体」打包 |
| 发出去 | `urllib.request.urlopen(req, timeout=10)` | 发请求，拿到响应 |
| 接住 4xx/5xx | `except urllib.error.HTTPError as e:` | **关键**：400/404/500 在 urllib 里是「异常」，但 `HTTPError` 本身也是响应，能 `.read()` 出响应体 |
| 连不上 | `except urllib.error.URLError as e:` | 服务没起、地址写错时抛这个；`e.reason` 里是真正的原因 |

### 6.3 完整代码：`day33_client.py`

```python
# -*- coding: utf-8 -*-
"""
day33_client.py —— 第 33 课·第 4 站：客户端验收（标准库 urllib，不装 requests）

用法（先在另一个终端起服务：python day33_server.py --port 8765）：
    python day33_client.py                 # 跑 14 条验收用例（正常 + 各种出错）
    python day33_client.py --raw "番茄还有货吗？"   # 只发一条，打印完整原始 JSON
    python day33_client.py --boom          # 额外发一条给 --boom 模式的服务，看 500 兜底

urllib 的坑：HTTP 4xx/5xx 不会抛「HTTPError 以外的普通异常」——
    urlopen 遇到 400/404/500 会抛 urllib.error.HTTPError，它本身也是个 response，可以 .read()。
"""
import argparse
import json
import sys
import urllib.error
import urllib.request


def call(method, url, payload=None, raw=None, timeout=10):
    """发一个请求 → 返回 (状态码, Content-Type, Allow, 响应体文字)。4xx/5xx 不抛，照常返回。"""
    if raw is not None:
        data = raw
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get("Content-Type", ""), r.headers.get("Allow", ""), r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.headers.get("Allow", ""), e.read().decode("utf-8")


def brief(path, status, ctype, allow, body):
    """把响应压成一行，方便肉眼验收（时间类字段不打印，因为每次都不一样）"""
    if path == "/":
        return "text/html 长度 %d 字符，含标题：%s" % (
            len(body), "是" if "<title>社区团购小助手 · 网页版</title>" in body else "否")
    try:
        d = json.loads(body)
    except json.JSONDecodeError:
        return "非 JSON 响应：%s" % body[:60]
    if not d.get("ok", True):                     # 出错响应：统一是 code + error
        extra = " allow=%s" % allow if allow else ""
        return "code=%s error=%s%s" % (d.get("code"), d.get("error"), extra)
    if path == "/api/chat":
        reply = d["reply"] if len(d["reply"]) <= 34 else d["reply"][:34] + "…"
        return "code=%s route=%s reply=%s" % (d["code"], d.get("route"), reply)
    if path == "/api/health":
        return "service=%s requests=%d errors=%d" % (d["service"], d["requests"], d["errors"])
    if path == "/api/stats":
        return "requests=%d ok=%d errors=%d" % (d["requests"], d["ok"], d["errors"])
    return json.dumps(d, ensure_ascii=False)[:80]


def run_cases(base):
    cases = [
        ("01", "GET", "/api/health", None, None),
        ("02", "POST", "/api/chat", {"text": "番茄还有货吗？"}, None),
        ("03", "POST", "/api/chat", {"text": "苹果很新鲜，价格便宜，满意。"}, None),
        ("04", "POST", "/api/chat", {"text": ""}, None),
        ("05", "POST", "/api/chat", {"text": 123}, None),
        ("06", "POST", "/api/chat", {"content": "你好"}, None),
        ("07", "POST", "/api/chat", None, "你好".encode("utf-8")),          # 不是 JSON
        ("08", "POST", "/api/chat", None, "{\"text\":\"你好\"}".encode("gbk")),  # GBK 字节
        ("09", "POST", "/api/chat", {"text": "长" * 201}, None),              # 超长
        ("10", "GET", "/api/nope", None, None),                              # 没有的地址
        ("11", "GET", "/api/chat", None, None),                              # 方法不对
        ("12", "POST", "/api/health", {}, None),                             # 方法不对
        ("13", "GET", "/", None, None),                                      # 网页
        ("14", "GET", "/api/stats", None, None),
    ]
    for no, method, path, payload, raw in cases:
        status, ctype, allow, body = call(method, base + path, payload, raw)
        print("[%s] %-4s %-11s → HTTP %d  %s" % (no, method, path, status, brief(path, status, ctype, allow, body)))
        print("     Content-Type: %s" % ctype)


def run_boom(base):
    status, ctype, allow, body = call("POST", base + "/api/chat", {"text": "随便说点什么"})
    print("[15] POST /api/chat (--boom 模式) → HTTP %d" % status)
    print("     响应体：%s" % body)
    print("     含 Traceback？%s（堆栈只该进日志，不该给用户看）" % ("是" if "Traceback" in body else "否"))
    status2, _, _, body2 = call("GET", base + "/api/health")
    print("[16] 崩溃之后再 GET /api/health → HTTP %d  %s（服务还活着）" % (
        status2, json.loads(body2)))


def run_raw(base, text):
    status, ctype, allow, body = call("POST", base + "/api/chat", {"text": text})
    print("HTTP %d  %s" % (status, ctype))
    print(json.dumps(json.loads(body), ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser(description="第 33 课客户端验收")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--raw", default=None, help="只发这一条，打印完整 JSON")
    ap.add_argument("--boom", action="store_true", help="额外测试 500 兜底（服务需带 --boom 启动）")
    args = ap.parse_args()
    base = "http://%s:%d" % (args.host, args.port)
    try:
        if args.raw is not None:
            run_raw(base, args.raw)
        else:
            run_cases(base)
            if args.boom:
                run_boom(base)
    except urllib.error.URLError as e:
        print("连不上 %s：%s" % (base, e.reason))
        print("请先在另一个终端运行：python day33_server.py --port %d" % args.port)
        sys.exit(1)


if __name__ == "__main__":
    main()
```

### 6.4 实跑：14 条用例（约 3 分钟）

终端 A 起着服务，终端 B 跑：

```text
python day33_client.py --port 8765
```

真实输出：

```text
[01] GET  /api/health → HTTP 200  service=day33-chat requests=0 errors=0
     Content-Type: application/json; charset=utf-8
[02] POST /api/chat   → HTTP 200  code=OK route=task reply=查库存(番茄)=番茄 还剩 十份
     Content-Type: application/json; charset=utf-8
[03] POST /api/chat   → HTTP 200  code=OK route=feedback reply=已登记为【好评】（好评 -19.373 / 差评 -22.366）；…
     Content-Type: application/json; charset=utf-8
[04] POST /api/chat   → HTTP 400  code=EMPTY_TEXT error=消息不能为空
     Content-Type: application/json; charset=utf-8
[05] POST /api/chat   → HTTP 400  code=BAD_TYPE error=text 必须是字符串，收到的是 int
     Content-Type: application/json; charset=utf-8
[06] POST /api/chat   → HTTP 400  code=BAD_REQUEST error=请求体必须是 {"text": "你要说的话"}
     Content-Type: application/json; charset=utf-8
[07] POST /api/chat   → HTTP 400  code=BAD_JSON error=请求体不是合法 JSON：Expecting value
     Content-Type: application/json; charset=utf-8
[08] POST /api/chat   → HTTP 400  code=BAD_ENCODING error=请求体不是 UTF-8：invalid continuation byte
     Content-Type: application/json; charset=utf-8
[09] POST /api/chat   → HTTP 413  code=TOO_LONG error=消息太长（201 字），上限 200 字
     Content-Type: application/json; charset=utf-8
[10] GET  /api/nope   → HTTP 404  code=NOT_FOUND error=没有这个地址：/api/nope
     Content-Type: application/json; charset=utf-8
[11] GET  /api/chat   → HTTP 405  code=METHOD_NOT_ALLOWED error=/api/chat 请用 POST，不要用 GET allow=POST
     Content-Type: application/json; charset=utf-8
[12] POST /api/health → HTTP 405  code=METHOD_NOT_ALLOWED error=/api/health 只支持 GET allow=GET
     Content-Type: application/json; charset=utf-8
[13] GET  /           → HTTP 200  text/html 长度 3059 字符，含标题：是
     Content-Type: text/html; charset=utf-8
[14] GET  /api/stats  → HTTP 200  requests=5 ok=2 errors=3
     Content-Type: application/json; charset=utf-8
```

### 6.5 逐条解读：14 条用例分别在验什么

| 编号 | 发什么 | 期望 | 实际 | 验到了什么 |
|---|---|---|---|---|
| 01 | `GET /api/health` | 200 | 200 | 健康检查通；此时 requests=0 errors=0 |
| 02 | `POST /api/chat` 番茄还有货吗？ | 200 | 200 | 办事线通，route=task |
| 03 | `POST /api/chat` 苹果很新鲜… | 200 | 200 | 反馈线通，route=feedback |
| 04 | 空串 | 400 | 400 | `EMPTY_TEXT` |
| 05 | `{"text": 123}` | 400 | 400 | `BAD_TYPE`（服务层拦住，不是 500） |
| 06 | `{"content": "你好"}` | 400 | 400 | 缺 `text` → `BAD_REQUEST` |
| 07 | 请求体是「你好」不是 JSON | 400 | 400 | `BAD_JSON` |
| 08 | 请求体是 GBK 字节 | 400 | 400 | `BAD_ENCODING` |
| 09 | 201 个「长」 | 413 | 413 | 过了 HTTP 层（603 字节 < 4096），被服务层判 `TOO_LONG` |
| 10 | `GET /api/nope` | 404 | 404 | `NOT_FOUND` |
| 11 | `GET /api/chat` | 405 | 405 | `METHOD_NOT_ALLOWED`，且 `allow=POST` |
| 12 | `POST /api/health` | 405 | 405 | 同一地址只许 GET，`allow=GET` |
| 13 | `GET /` | 200 | 200 | 网页 HTML，长度 3059 字符，标题对得上 |
| 14 | `GET /api/stats` | 200 | 200 | `requests=5 ok=2 errors=3`——数字和用例对得上 |

第 14 条特别值得看：14 条用例里只有 02、03、04、05、09 这 5 条**进了服务层**（所以 `requests=5`）；01、10、11、12、13、14 是健康检查/404/405/网页/统计，不进服务层；06、07、08 在 HTTP 层就被拦下。`ok=2` 是 02、03；`errors=3` 是 04、05、09。**每一单都有去处，这就是「账对得上」。**

### 6.6 代码拆解

1. **`call()` 为什么不直接 `urlopen` 而要 try `HTTPError`**：不接住的话，遇到 400 程序会抛异常中断，后面的用例就跑不完了；接住之后 4xx/5xx 和 2xx 一样是「(状态码, 头, 体)」，可以统一打印。
2. **`brief()` 为什么不打印 `elapsed_ms` 和 `rid`**：它们每次跑都不一样，打出来会让人误以为「输出变了就是坏了」；验收看的是状态码、code、route、reply 这些稳定字段。
3. **`--raw` 模式**：只发一条，用 `json.dumps(..., indent=2)` 原样打印，用来观察真实 JSON 长什么样（5.7 那段输出就是它）。
4. **`--boom` 模式**：给带 `--boom` 启动的服务发一条，看 500 兜底（下一步讲）。
5. **`except URLError` 的提示**：连不上时直接告诉你「请先在另一个终端运行 python day33_server.py --port 8765」——好的报错要告诉人下一步做什么。

### 6.7 验证点（第 6 步做完该看到什么）

跑完 14 条，输出里应当出现：`HTTP 200` 共 5 条（01、02、03、13、14）、`HTTP 400` 共 5 条（04、05、06、07、08）、`HTTP 413` 1 条（09）、`HTTP 404` 1 条（10）、`HTTP 405` 2 条（11、12）。最后一行是 `requests=5 ok=2 errors=3`。

---

## 十、第 7 步：兜底、并发、自检、八个坑（约 20 分钟）

### 7.1 `--boom`：后端崩了，服务为什么没死

真实服务里最怕的不是「出错」，是「一个请求出错把整个服务带崩」。本课用 `--boom` 开关模拟后端崩溃：`ChatService(handler=_boom)`，不管问什么都抛 `RuntimeError`。实测（来自 `_hw33_check.py` 的真实输出）：

```text
崩溃请求 → HTTP 500  code=INTERNAL  error=服务内部错误，已记录（请求编号 W0001）
响应体含 Traceback？否
下一条正常请求 → HTTP 200  ok=True
日志里带 Traceback 的那条：有，rid=W0001
```

三件事同时成立，才算兜底成功：

1. 用户拿到的是 `HTTP 500` + 一句人话 + 请求编号，**响应体里没有 `Traceback`**（不泄露代码结构，也不吓人）。
2. **完整堆栈进了 `服务日志.log`**（`logger.exception` 自动带 `Traceback (most recent call last)`），开发能查。
3. **下一条正常请求仍然 200**——一个坏请求只影响它自己那一单。

### 7.2 并发：一个慢请求不堵后面的人

`ThreadingHTTPServer` 每来一个请求开一个线程。自检里用 `ThreadPoolExecutor(max_workers=5)` 同时发 15 个请求，实测全部 200、全部计入 stats。单线程的 `HTTPServer` 也能跑，但一个人卡住（比如反馈线要 15 ms）后面全排队；多线程是「每个客人一个服务员」。

### 7.3 自检 55 项：把「我觉得没问题」换成「跑出来的 55 个 PASS」

`day33_check.py` 会真的起两个服务（`port=0` 让系统挑空闲端口）、真发 HTTP 请求、真读日志文件。它分 7 组：

| 组 | 项数 | 验什么 |
|---|---|---|
| A 异常语法 | 6 | 子类关系、自定义异常三字段、try/else/finally 顺序、`raise from` 的 `__cause__` |
| B 日志 | 3 | 级别数值 10/20/30/40/50、门槛 WARNING 时 5 条只出 3 条 |
| C 服务层 | 18 | 6 种输入 6 种结局、200 字放行 201 字拒绝、崩溃兜底、日志三级别各一条、7 条 rid |
| D HTTP 层 | 21 | 200/400/404/405/411/413 全状态码、Allow 头、Content-Length 是字节数、两本账对得上 |
| E 500 兜底 | 4 | 500 不泄堆栈、崩溃后服务仍活、堆栈只进日志 |
| F 并发 | 2 | 5 线程 × 3 次全 200、15 单全计入 |
| G 客户端 | 1 | 客户端把 404 当普通响应返回 |

真实输出（Python 3.13.14）：

```text
== A. 异常语法 ==
[PASS] A1 JSONDecodeError 是 ValueError 的子类
[PASS] A2 ServiceError 是 Exception 的子类
[PASS] A3 自定义异常带 code / http_status / str(e)
[PASS] A4 不出错走 try→else→finally
[PASS] A5 出错走 try→except→finally
[PASS] A6 raise from 保留真凶 __cause__
== B. 日志 ==
[PASS] B1 五个级别数值 10/20/30/40/50
[PASS] B2 getLevelName(30) == WARNING
[PASS] B3 门槛 WARNING 时 5 条只出 3 条
== C. 服务层 ==
[PASS] C1 ChatService 给 day33.service 挂上 FileHandler
[PASS] C2 正常问句 ok=True route=task
[PASS] C3 reply 含「查库存(番茄)」
[PASS] C4 响应字段齐全
[PASS] C5 第一单编号 W0001
[PASS] C6 耗时是 >= 0 的数字
[PASS] C7 空串 → EMPTY_TEXT 400
[PASS] C8 全空格 → EMPTY_TEXT（先 strip 再判）
[PASS] C9 数字 123 → BAD_TYPE 400（不让 AttributeError 漏出去）
[PASS] C10 None → BAD_TYPE（边界先拦）
[PASS] C11 正好 200 字 → 放行
[PASS] C12 201 字 → TOO_LONG 413
[PASS] C13 后端抛异常 → INTERNAL 500，不把堆栈给用户
[PASS] C14 stats 计数：requests=7 ok=2 errors=5
[PASS] C15 服务日志：成功记 INFO 带 route 与 rid
[PASS] C16 服务日志：被拒记 WARNING 带错误码
[PASS] C17 服务日志：崩溃记 ERROR 且带 Traceback（只进日志）
[PASS] C18 服务日志一共 7 条 rid 记录（一单一条，崩溃那单记在它自己的日志里）
== D. HTTP 层 ==
[PASS] D1 端口 0 → 系统分配了一个 >=1024 的空闲端口
[PASS] D2 GET /api/health → 200 且 service=day33-chat
[PASS] D3 GET / → 200 text/html，含网页标题
[PASS] D4 POST /api/chat 正常 → 200 route=task
[PASS] D5 JSON 响应 Content-Type 带 charset=utf-8
[PASS] D6 Content-Length 是字节数（= 响应体的 UTF-8 字节长）
[PASS] D7 反馈留言 → 200 route=feedback
[PASS] D8 空串 → HTTP 400 EMPTY_TEXT
[PASS] D9 数字 text → HTTP 400 BAD_TYPE
[PASS] D10 缺 text 字段 → HTTP 400 BAD_REQUEST
[PASS] D11 请求体不是 JSON → HTTP 400 BAD_JSON
[PASS] D12 GBK 字节 → HTTP 400 BAD_ENCODING
[PASS] D13 请求体 4547 字节 > 4096 → HTTP 413 TOO_LARGE（HTTP 层拦）
[PASS] D14 201 字（603 字节）→ 过了 HTTP 层，被服务层判 413 TOO_LONG
[PASS] D15 GET 不存在的地址 → 404 NOT_FOUND
[PASS] D16 GET /api/chat → 405 且 Allow: POST
[PASS] D17 POST /api/health → 405 且 Allow: GET
[PASS] D18 PUT /api/chat → 405 且 Allow: GET, POST
[PASS] D19 不带 Content-Length → 411 LENGTH_REQUIRED
[PASS] D20 /api/stats：requests=5 ok=2 errors=3（HTTP 层拦下的 4 单不进服务层）
[PASS] D21 访问日志记了 200/400/404/405/411/413 且带 rid
== E. 500 兜底 ==
[PASS] E1 后端崩溃 → HTTP 500 INTERNAL
[PASS] E2 500 响应体不含 Traceback、只留请求编号
[PASS] E3 崩溃之后下一条正常请求仍 200（服务没死）
[PASS] E4 崩溃堆栈只进日志（ERROR + Traceback + rid=W0001）
== F. 并发 ==
[PASS] F1 5 线程 × 3 次 = 15 个并发请求全部 200
[PASS] F2 并发 15 单全部计入 stats
== G. 客户端 ==
[PASS] G1 客户端把 404 当普通响应返回（HTTPError 也是 response）
----------------------------------------------
自检结果：55 / 55 项通过
```

### 7.4 八个坑：一个个真踩一遍

```python
# -*- coding: utf-8 -*-
"""
day33_errors.py —— 第 33 课·八个坑：把工程化路上最容易踩的错，一个个真踩一遍

跑法：python day33_errors.py
每个坑固定三段：现象（真异常/真输出）→ 原因 → 修法
"""
import json
import socket
import urllib.error
import urllib.request

import day32_assistant as A
import day33_server as SRV
from day33_service import ChatService


def pit1():
    print("坑 1｜把数字当消息传给 handle()：AttributeError")
    try:
        A.handle("E1", 123)
    except Exception as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：handle 里第一句是 text.strip()，int 没有 strip 方法")
    svc = ChatService()
    r = svc.ask(123)
    print("  修法：服务层入口先判类型 → ok=%s code=%s error=%s" % (r["ok"], r["code"], r["error"]))


def pit2():
    print("坑 2｜请求体不是 JSON：JSONDecodeError")
    try:
        json.loads("你好")
    except json.JSONDecodeError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：客户端把「普通文字」直接塞进了请求体，没包成 {\"text\": ...}")
    try:
        json.loads("你好")
        code = "OK"
    except json.JSONDecodeError as e:
        code = "BAD_JSON"
        msg = e.msg
    print("  修法：try json.loads → 失败回 400 code=%s error=请求体不是合法 JSON：%s" % (code, msg))


def pit3():
    print("坑 3｜请求体是 GBK 字节：UnicodeDecodeError")
    raw = '{"text":"你好"}'.encode("gbk")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：UTF-8 里一个汉字 3 字节，GBK 里 2 字节；拿 UTF-8 的尺子去量 GBK 的字节当然对不上")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as e:
        print("  修法：捕获 UnicodeDecodeError → 回 400 BAD_ENCODING（原因：%s）" % e.reason)


def pit4():
    print("坑 4｜端口被占用：OSError [WinError 10048]")
    s1 = SRV.make_server("127.0.0.1", 0)
    port = s1.server_address[1]
    try:
        SRV.make_server("127.0.0.1", port)
        print("  现象：居然绑上了？")
    except OSError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：这个端口已经被第一个服务占着；本课服务器关了 SO_REUSEADDR，不许悄悄抢")
    print("  修法：换一个端口（--port 8766）或先关掉旧服务；测试时用 --port 0 让系统挑空闲端口")
    s1.server_close()


def pit5():
    print("坑 5｜服务没启动：ConnectionRefusedError（包在 URLError 里）")
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()                                   # 立刻释放：这个端口没人听
    try:
        urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=3)
    except urllib.error.URLError as e:
        print("  现象：URLError: %s" % e)
        print("  内层：%s" % type(e.reason).__name__)
    print("  原因：客户端敲门，没人应；这个端口上根本没有服务在听")
    print("  修法：先起服务 python day33_server.py --port 8765；客户端连不上时给出这句提示")


def pit6():
    print("坑 6｜直接取 obj[\"text\"]：KeyError")
    obj = {"content": "你好"}
    try:
        obj["text"]
    except KeyError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：对方发来的 JSON 里没有 text 这个键；直接下标取会抛 KeyError（在 HTTP 层就是 500）")
    ok = isinstance(obj, dict) and "text" in obj
    print("  修法：先判 isinstance(obj, dict) 且 \"text\" in obj → 不满足回 400 BAD_REQUEST（当前 ok=%s）" % ok)


def pit7():
    print("坑 7｜裸 except 吞掉拼写错误：不报错但结果是错的")
    items = [1, 2, 3]

    def sum_bare():
        try:
            total = 0
            for x in items:
                totle += x          # 故意拼错：totle
            return total
        except:                     # 裸 except：NameError 也被吞
            return 0

    def sum_fixed():
        total = 0
        for x in items:
            total += x
        return total

    print("  现象：sum_bare() = %d（不报错，但 1+2+3 应该是 6）" % sum_bare())
    try:
        total = 0
        for x in items:
            totle += x
    except NameError as e:
        print("  原因：%s: %s（totle 没赋值就被 +=，拼写错误变成了 UnboundLocalError）" % (type(e).__name__, e))
    print("  修法：不写裸 except；只抓认识的异常 → sum_fixed() = %d" % sum_fixed())


def pit8():
    print("坑 8｜json.dumps 忘了 ensure_ascii=False：中文变 \\uXXXX")
    a = json.dumps({"text": "番茄"})
    b = json.dumps({"text": "番茄"}, ensure_ascii=False)
    print("  现象：默认 → %s（%d 字符 / %d 字节）" % (a, len(a), len(a.encode("utf-8"))))
    print("  修法：加 ensure_ascii=False → %s（%d 字符 / %d 字节）" % (b, len(b), len(b.encode("utf-8"))))
    print("  原因：默认把非 ASCII 转成转义码，机器能读、人看不懂；中文接口一律关掉它")


if __name__ == "__main__":
    pit1()
    pit2()
    pit3()
    pit4()
    pit5()
    pit6()
    pit7()
    pit8()
```

真实输出：

```text
坑 1｜把数字当消息传给 handle()：AttributeError
  现象：AttributeError: 'int' object has no attribute 'strip'
  原因：handle 里第一句是 text.strip()，int 没有 strip 方法
  修法：服务层入口先判类型 → ok=False code=BAD_TYPE error=text 必须是字符串，收到的是 int
坑 2｜请求体不是 JSON：JSONDecodeError
  现象：JSONDecodeError: Expecting value: line 1 column 1 (char 0)
  原因：客户端把「普通文字」直接塞进了请求体，没包成 {"text": ...}
  修法：try json.loads → 失败回 400 code=BAD_JSON error=请求体不是合法 JSON：Expecting value
坑 3｜请求体是 GBK 字节：UnicodeDecodeError
  现象：UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc4 in position 9: invalid continuation byte
  原因：UTF-8 里一个汉字 3 字节，GBK 里 2 字节；拿 UTF-8 的尺子去量 GBK 的字节当然对不上
  修法：捕获 UnicodeDecodeError → 回 400 BAD_ENCODING（原因：invalid continuation byte）
坑 4｜端口被占用：OSError [WinError 10048]
  现象：OSError: [WinError 10048] 通常每个套接字地址(协议/网络地址/端口)只允许使用一次。
  原因：这个端口已经被第一个服务占着；本课服务器关了 SO_REUSEADDR，不许悄悄抢
  修法：换一个端口（--port 8766）或先关掉旧服务；测试时用 --port 0 让系统挑空闲端口
坑 5｜服务没启动：ConnectionRefusedError（包在 URLError 里）
  现象：URLError: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
  内层：ConnectionRefusedError
  原因：客户端敲门，没人应；这个端口上根本没有服务在听
  修法：先起服务 python day33_server.py --port 8765；客户端连不上时给出这句提示
坑 6｜直接取 obj["text"]：KeyError
  现象：KeyError: 'text'
  原因：对方发来的 JSON 里没有 text 这个键；直接下标取会抛 KeyError（在 HTTP 层就是 500）
  修法：先判 isinstance(obj, dict) 且 "text" in obj → 不满足回 400 BAD_REQUEST（当前 ok=False）
坑 7｜裸 except 吞掉拼写错误：不报错但结果是错的
  现象：sum_bare() = 0（不报错，但 1+2+3 应该是 6）
  原因：UnboundLocalError: cannot access local variable 'totle' where it is not associated with a value（totle 没赋值就被 +=，拼写错误变成了 UnboundLocalError）
  修法：不写裸 except；只抓认识的异常 → sum_fixed() = 6
坑 8｜json.dumps 忘了 ensure_ascii=False：中文变 \uXXXX
  现象：默认 → {"text": "\u756a\u8304"}（24 字符 / 24 字节）
  修法：加 ensure_ascii=False → {"text": "番茄"}（14 字符 / 18 字节）
  原因：默认把非 ASCII 转成转义码，机器能读、人看不懂；中文接口一律关掉它
```

八个坑的「一句话总结」：

| 坑 | 现象 | 根因 | 修法 |
|---|---|---|---|
| 1 | `AttributeError: 'int' object has no attribute 'strip'` | `handle` 直接对 `text` 调 `.strip()` | 服务层入口 `isinstance(text, str)` 校验 → `BAD_TYPE` |
| 2 | `JSONDecodeError: Expecting value: line 1 column 1` | 客户端把普通文字塞进请求体 | `try json.loads` → 400 `BAD_JSON` |
| 3 | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc4` | 请求体是 GBK 字节 | `try raw.decode("utf-8")` → 400 `BAD_ENCODING` |
| 4 | `OSError: [WinError 10048] 通常每个套接字地址…只允许使用一次` | 端口已被占用 | 换端口 / 关旧服务 / 测试用 `--port 0` |
| 5 | `URLError: [WinError 10061] 由于目标计算机积极拒绝` | 服务没起，没人监听 | 先起服务；客户端连不上给出提示 |
| 6 | `KeyError: 'text'` | 直接 `obj["text"]`，字段不存在就炸 | 先判 `isinstance(obj, dict)` 且 `"text" in obj` → 400 `BAD_REQUEST` |
| 7 | `sum_bare()` 返回 0（不报错但算错） | 裸 `except:` 把 `UnboundLocalError` 吞了 | 只抓认识的异常；`total` 别拼成 `totle` |
| 8 | `json.dumps` 输出 `{"text": "\u756a\u8304"}`（24 字符） | 默认 `ensure_ascii=True` 把中文转义 | 加 `ensure_ascii=False` → `{"text": "番茄"}`（14 字符 / 18 字节） |

### 7.5 验证点（第 7 步做完该看到什么）

1. `python day33_check.py` 最后一行是 `自检结果：55 / 55 项通过`。
2. `python day33_errors.py` 输出 8 个坑，每个都有「现象 / 原因 / 修法」三行。
3. `python _hw33_check.py` 最后一行是 `三条作业全部复核通过`。

---

## 十一、手算七段：把数学摊开算（约 15 分钟）

工程化里到处都是「小学数学」，但**口径**（怎么定义、怎么数）比算术更重要。这一段把本课用到的 8 个计算全摊开，每一段都能自己拿纸笔重算一遍。

```python
# -*- coding: utf-8 -*-
"""
day33_handcalc.py —— 第 33 课·手算七段：数学与英语薄弱处的「摊开算」

跑法：python day33_handcalc.py
七段：
    1. HTTP 状态码：百位数字 = 家族（2 成功 / 4 你错 / 5 我错）
    2. 日志级别数值：门槛怎么把 5 条筛成 3 条（5×3 表格逐格算）
    3. 耗时统计：一个 210ms 的慢请求，怎么把平均从 14.1 拉到 33.7（中位数却不动）
    4. 实测 19 条消息的真实耗时（本次实测，每次跑都不一样，只看数量级）
    5. UTF-8 字节数：7 个汉字为什么是 21 字节（Content-Length 必须写字节数）
    6. 端口号：0~65535 一共 65536 个，0 号是什么意思
    7. 成功率连乘：单次 99.5%，连做 100 次全成功只有 60.58%
"""
import math
import statistics
import time
from fractions import Fraction

import day32_assistant as A
import day32_data as D


def sec1_status():
    print("【1】HTTP 状态码：百位 = 家族")
    names = {1: "1xx 信息（还在处理）", 2: "2xx 成功", 3: "3xx 重定向（换个地址）",
             4: "4xx 客户端错了（你发的不对）", 5: "5xx 服务端错了（我这边出问题）"}
    for code in (200, 400, 404, 405, 411, 413, 500):
        fam = code // 100
        print("  %d ÷ 100 取整 = %d → %s" % (code, fam, names[fam]))


def sec2_levels():
    print("【2】日志级别：门槛 10 / 20 / 30，五条记录各能不能出")
    levels = [("DEBUG", 10), ("INFO", 20), ("WARNING", 30), ("ERROR", 40), ("CRITICAL", 50)]
    for gate_name, gate in (("DEBUG(10)", 10), ("INFO(20)", 20), ("WARNING(30)", 30)):
        row = []
        for name, val in levels:
            row.append("%s:%s" % (name, "出" if val >= gate else "挡"))
        passed = sum(1 for _, val in levels if val >= gate)
        print("  门槛 %-11s → %s  （%d/5 条能出）" % (gate_name, " ".join(row), passed))
    print("  规律：级别数值 ≥ 门槛才打出来；默认门槛是 WARNING(30)")


def sec3_latency():
    print("【3】耗时统计：一个慢请求的破坏力")
    data = [12, 15, 14, 13, 16, 15, 14, 13, 15, 210]          # 毫秒
    n = len(data)
    total = sum(data)
    s = sorted(data)
    avg = Fraction(total, n)
    median = Fraction(s[n // 2 - 1] + s[n // 2], 2)            # n=10 取中间两个的平均
    k = math.ceil(Fraction(95, 100) * n)                       # P95 位置（从 1 数起）
    p95 = s[k - 1]
    no_max = Fraction(total - max(data), n - 1)
    print("  原始：%s  （共 %d 个）" % (data, n))
    print("  排序：%s" % s)
    print("  平均 = (%s) ÷ %d = %d/%d = %.1f ms" % ("+".join(map(str, data)), n, total, n, float(avg)))
    print("  中位 = 第 5 个与第 6 个的平均 = (%d+%d)/2 = %.1f ms" % (s[n // 2 - 1], s[n // 2], float(median)))
    print("  P95 的位置 = ceil(0.95 × %d) = ceil(%s) = %d → 第 %d 个 = %d ms" % (
        n, float(Fraction(95, 100) * n), k, k, p95))
    print("  去掉 210 之后平均 = %d/%d = %.3f ms" % (total - max(data), n - 1, float(no_max)))
    print("  一个慢请求把平均放大了 %.2f 倍（%.1f ÷ %.3f）；中位数 %.1f 一动不动" % (
        float(avg / no_max), float(avg), float(no_max), float(median)))
    print("  结论：报性能要报「中位数 + P95 + 最大」，只报平均会被一个慢请求骗")


def sec4_real():
    print("【4】实测：第 32 课 19 条消息的真实耗时（本次实测，每次跑都不一样）")
    A.handle("WARM", "热身一句")                               # 预热：第一次调用要加载模型
    vals = []
    for m in D.MESSAGES:
        t0 = time.perf_counter()
        A.handle(m["id"], m["text"])
        vals.append((time.perf_counter() - t0) * 1000)
    s = sorted(vals)
    k = math.ceil(Fraction(95, 100) * len(s))
    print("  19 条：平均 %.2f ms / 中位 %.2f ms / P95 %.2f ms / 最大 %.2f ms" % (
        statistics.mean(vals), statistics.median(vals), s[k - 1], max(vals)))
    print("  最慢的那条是 %.2f ms（反馈专线要分词+NB+TF-IDF+余弦+归堆，比办事线重）" % max(vals))


def sec5_utf8():
    print("【5】UTF-8 字节数：汉字 1 个占 3 字节")
    for text in ("abc", "番茄", "番茄还有货吗？"):
        print("  %r → %d 个字符，UTF-8 占 %d 字节" % (text, len(text), len(text.encode("utf-8"))))
    body = '{"text":"番茄"}'
    print("  请求体 %s" % body)
    print("    %d 个字符，%d 字节 → Content-Length 要写 %d，不能写 %d" % (
        len(body), len(body.encode("utf-8")), len(body.encode("utf-8")), len(body)))
    print("    写错会怎样：服务端按 %d 字节去读，只读到一半 → JSON 截断报错" % len(body))
    print("  4096 字节上限 ≈ %d 个纯汉字（4096 ÷ 3 = %d 余 %d）" % (4096 // 3, 4096 // 3, 4096 % 3))


def sec6_port():
    print("【6】端口号：一共 65536 个")
    print("  0 ~ 65535：65535 - 0 + 1 = %d 个" % (65535 - 0 + 1))
    print("  0 号：特殊含义「让系统挑一个空闲的」（day33_check 就用它）")
    print("  1 ~ 1023：知名端口（80 网页 / 443 加密网页），普通用户别占")
    print("  1024 ~ 65535：普通程序随便用（本课默认 8765）")
    print("  1024 以上的个数：65535 - 1024 + 1 = %d 个" % (65535 - 1024 + 1))


def sec7_chain():
    print("【7】成功率连乘：每一步都不出错，才能整单成功")
    for p, n in ((Fraction(995, 1000), 100), (Fraction(99, 100), 100),
                 (Fraction(999, 1000), 100), (Fraction(9999, 10000), 100),
                 (Fraction(995, 1000), 200)):
        r = p ** n
        print("  单次 %.2f%% 连做 %3d 次全成功 = %.4f = %.2f%%" % (
            float(p * 100), n, float(r), float(r * 100)))
    fail_at_least_once = 1 - Fraction(995, 1000) ** 100
    print("  单次失败率 0.5%%，做 100 次至少失败 1 次 = 1 - 0.6058 = %.2f%%" % (float(fail_at_least_once) * 100))


def sec8_capacity():
    print("【8】容量估算：一次 30ms，1 秒能办几单")
    ms = 30
    print("  单线程：1000ms ÷ %dms = %.1f 单/秒（向下取整 %d 单）" % (ms, 1000 / ms, 1000 // ms))
    print("  10 个线程并发：%d × 10 = %d 单/秒" % (1000 // ms, 1000 // ms * 10))
    print("  100 个人同时来、单线程排队：最后一个人要等 99 × %dms = %.2f 秒" % (ms, 99 * ms / 1000))
    print("  同样 100 人、10 线程：最后一批等 %.2f 秒" % (math.ceil(100 / 10) * ms / 1000 - ms / 1000))


if __name__ == "__main__":
    sec1_status()
    sec2_levels()
    sec3_latency()
    sec4_real()
    sec5_utf8()
    sec6_port()
    sec7_chain()
    sec8_capacity()
```

真实输出：

```text
【1】HTTP 状态码：百位 = 家族
  200 ÷ 100 取整 = 2 → 2xx 成功
  400 ÷ 100 取整 = 4 → 4xx 客户端错了（你发的不对）
  404 ÷ 100 取整 = 4 → 4xx 客户端错了（你发的不对）
  405 ÷ 100 取整 = 4 → 4xx 客户端错了（你发的不对）
  411 ÷ 100 取整 = 4 → 4xx 客户端错了（你发的不对）
  413 ÷ 100 取整 = 4 → 4xx 客户端错了（你发的不对）
  500 ÷ 100 取整 = 5 → 5xx 服务端错了（我这边出问题）
【2】日志级别：门槛 10 / 20 / 30，五条记录各能不能出
  门槛 DEBUG(10)   → DEBUG:出 INFO:出 WARNING:出 ERROR:出 CRITICAL:出  （5/5 条能出）
  门槛 INFO(20)    → DEBUG:挡 INFO:出 WARNING:出 ERROR:出 CRITICAL:出  （4/5 条能出）
  门槛 WARNING(30) → DEBUG:挡 INFO:挡 WARNING:出 ERROR:出 CRITICAL:出  （3/5 条能出）
  规律：级别数值 ≥ 门槛才打出来；默认门槛是 WARNING(30)
【3】耗时统计：一个慢请求的破坏力
  原始：[12, 15, 14, 13, 16, 15, 14, 13, 15, 210]  （共 10 个）
  排序：[12, 13, 13, 14, 14, 15, 15, 15, 16, 210]
  平均 = (12+15+14+13+16+15+14+13+15+210) ÷ 10 = 337/10 = 33.7 ms
  中位 = 第 5 个与第 6 个的平均 = (14+15)/2 = 14.5 ms
  P95 的位置 = ceil(0.95 × 10) = ceil(9.5) = 10 → 第 10 个 = 210 ms
  去掉 210 之后平均 = 127/9 = 14.111 ms
  一个慢请求把平均放大了 2.39 倍（33.7 ÷ 14.111）；中位数 14.5 一动不动
  结论：报性能要报「中位数 + P95 + 最大」，只报平均会被一个慢请求骗
【4】实测：第 32 课 19 条消息的真实耗时（本次实测，每次跑都不一样）
  19 条：平均 1.05 ms / 中位 0.08 ms / P95 15.78 ms / 最大 15.78 ms
  最慢的那条是 15.78 ms（反馈专线要分词+NB+TF-IDF+余弦+归堆，比办事线重）
【5】UTF-8 字节数：汉字 1 个占 3 字节
  'abc' → 3 个字符，UTF-8 占 3 字节
  '番茄' → 2 个字符，UTF-8 占 6 字节
  '番茄还有货吗？' → 7 个字符，UTF-8 占 21 字节
  请求体 {"text":"番茄"}
    13 个字符，17 字节 → Content-Length 要写 17，不能写 13
    写错会怎样：服务端按 13 字节去读，只读到一半 → JSON 截断报错
  4096 字节上限 ≈ 1365 个纯汉字（4096 ÷ 3 = 1365 余 1）
【6】端口号：一共 65536 个
  0 ~ 65535：65535 - 0 + 1 = 65536 个
  0 号：特殊含义「让系统挑一个空闲的」（day33_check 就用它）
  1 ~ 1023：知名端口（80 网页 / 443 加密网页），普通用户别占
  1024 ~ 65535：普通程序随便用（本课默认 8765）
  1024 以上的个数：65535 - 1024 + 1 = 64512 个
【7】成功率连乘：每一步都不出错，才能整单成功
  单次 99.50% 连做 100 次全成功 = 0.6058 = 60.58%
  单次 99.00% 连做 100 次全成功 = 0.3660 = 36.60%
  单次 99.90% 连做 100 次全成功 = 0.9048 = 90.48%
  单次 99.99% 连做 100 次全成功 = 0.9900 = 99.00%
  单次 99.50% 连做 200 次全成功 = 0.3670 = 36.70%
  单次失败率 0.5%，做 100 次至少失败 1 次 = 1 - 0.6058 = 39.42%
【8】容量估算：一次 30ms，1 秒能办几单
  单线程：1000ms ÷ 30ms = 33.3 单/秒（向下取整 33 单）
  10 个线程并发：33 × 10 = 330 单/秒
  100 个人同时来、单线程排队：最后一个人要等 99 × 30ms = 2.97 秒
  同样 100 人、10 线程：最后一批等 0.27 秒
```

### 11.1 状态码家族：一个除法取整

`code // 100`（整除 100）就把状态码变成家族号：`200 // 100 = 2`，`404 // 100 = 4`，`500 // 100 = 5`。

为什么「4xx 怪客户端、5xx 怪服务端」这么重要？因为它决定**要不要重试**：

| 情况 | 谁的错 | 重试有用吗 | 例子 |
|---|---|---|---|
| 400 / 404 / 405 / 411 / 413 | 客户端 | **没用**，重发一百次还是错，得改请求 | 空消息、地址写错 |
| 500 | 服务端 | 可能有用（也许是一次偶发崩溃） | 后端抛异常 |
| 200 | 没人错 | 不用重试 | 正常 |

### 11.2 日志级别：5 条记录 × 3 档门槛 = 15 格逐格算

| 记录 \ 门槛 | DEBUG(10) | INFO(20) | WARNING(30) |
|---|---|---|---|
| DEBUG(10) | 出（10≥10） | 挡（10<20） | 挡（10<30） |
| INFO(20) | 出（20≥10） | 出（20≥20） | 挡（20<30） |
| WARNING(30) | 出 | 出 | 出 |
| ERROR(40) | 出 | 出 | 出 |
| CRITICAL(50) | 出 | 出 | 出 |
| **能出几条** | **5 / 5** | **4 / 5** | **3 / 5** |

规则一句话：**记录级别 ≥ 门槛才出**。所以默认门槛 WARNING 时，只有 3 条能出（这就是实验【1】只看到两行——因为实验里没打 CRITICAL）。

### 11.3 耗时统计：平均 / 中位数 / P95 的公式与陷阱

给 10 次请求耗时（毫秒）：`[12, 15, 14, 13, 16, 15, 14, 13, 15, 210]`。

**平均**（把总数平均分给每个人）：

```text
总和 = 12+15+14+13+16+15+14+13+15+210 = 337
平均 = 337 ÷ 10 = 33.7 ms
```

**中位数**（排序后站正中间的那个）：先排序 `[12, 13, 13, 14, 14, 15, 15, 15, 16, 210]`。一共 10 个数（偶数个），中间是第 5 个和第 6 个：`(14 + 15) ÷ 2 = 14.5 ms`。

**P95**（「95% 的请求都不超过这个数」）：位置 = `ceil(0.95 × 10) = ceil(9.5) = 10`，取排序后第 10 个 = `210 ms`。`ceil` 是「向上取整」：9.5 往上取到 10。

把那个 210 拿掉再算平均：`(337 − 210) ÷ 9 = 127 ÷ 9 = 14.111 ms`。

于是真相出来了：

| 指标 | 有 210 时 | 拿掉 210 后 | 被慢请求影响吗 |
|---|---|---|---|
| 平均 | 33.7 ms | 14.111 ms | **被放大 2.39 倍** |
| 中位数 | 14.5 ms | 14.5 ms | 几乎不动 |
| P95 | 210 ms（第 10 个） | 16 ms（`ceil(0.95×9)=9` → 第 9 个） | 本来就该反映慢请求 |

> 记住：**只报平均会被一个慢请求骗**。报性能要「中位数 + P95 + 最大」三个一起报：中位数说「典型体验」，P95 说「最慢的那 5% 有多慢」，最大说「最坏能坏到哪」。

### 11.4 实测 19 条消息：为什么 P95 等于最大值

实测（每次跑都不一样，只看数量级）：19 条里平均 1.05 ms、中位 0.08 ms、P95 15.84 ms、最大 15.84 ms。

- 平均 1.05 ms 是中位 0.08 ms 的 13 倍——因为 19 条里有一条反馈留言要 15.84 ms，把平均拉高了。
- P95 位置 = `ceil(0.95 × 19) = ceil(18.05) = 19` → 第 19 个 = 最大值。**样本少于 20 个时，P95 必然就是最大值**——这是小样本的数学事实，不是程序错。想要 P95 有意义，样本至少几十条。

### 11.5 UTF-8 字节：汉字 3 字节、英文 1 字节

| 文字 | 字符数 | UTF-8 字节数 | 怎么算 |
|---|---|---|---|
| `abc` | 3 | 3 | 3 × 1 |
| `番茄` | 2 | 6 | 2 × 3 |
| `番茄还有货吗？` | 7 | 21 | 7 × 3（中文标点「？」也占 3 字节） |
| `{"text":"番茄"}` | 13 | 17 | 9 个英文符号 × 1 + 2 个汉字 × 3 + `"}` 2 × 1 = 9+6+2 = 17 |

`Content-Length` 必须写 17 而不是 13；写 13 的话，服务端只读到前 13 个字节，JSON 在「番茄」中间被截断，解析必炸。上限 4096 字节 ÷ 3 = 1365 余 1，即最多约 1365 个纯汉字。

### 11.6 端口号：65536 个，0 号有特殊含义

- 总数：`0 ~ 65535`，一共 `65535 − 0 + 1 = 65536` 个（2 的 16 次方，因为端口号是 16 位二进制）。
- `0` 号不是「第 0 个端口」，而是约定「**让系统帮我挑一个空闲的**」——`day33_check.py` 用 `port=0` 就是靠它，所以自检永远不会和别的程序撞端口。
- `1 ~ 1023` 是「知名端口」（80 = 网页，443 = 加密网页），普通用户别占。
- `1024 ~ 65535` 普通程序随便用，个数 `65535 − 1024 + 1 = 64512`。本课默认的 `8765` 就在这里面。

### 11.7 成功率连乘：单次 99.5%，100 次全成只有 60.58%

「每一步都不出错，整单才算成」——概率要**相乘**：

| 单次成功率 | 连做 100 次全成功 | 读作 |
|---|---|---|
| 99.50% | `0.995^100 = 0.6058` | 60.58% |
| 99.00% | `0.99^100 = 0.3660` | 36.60% |
| 99.90% | `0.999^100 = 0.9048` | 90.48% |
| 99.99% | `0.9999^100 = 0.9900` | 99.00% |

反过来：单次失败率 0.5%，做 100 次**至少失败一次**的概率 = `1 − 0.6058 = 39.42%`。单次 99.5% 连做 200 次全成功只剩 `0.3670 = 36.70%`。

结论：**把单次成功率从 99.5% 提到 99.9%，比「多做几次」有用得多**——这就是为什么要做校验、兜底和日志。

### 11.8 容量估算：一次 30 ms，1 秒能办几单

| 场景 | 算法 | 结果 |
|---|---|---|
| 单线程，每秒最多 | `1000 ÷ 30 = 33.3`，向下取整 | 33 单/秒 |
| 10 个线程 | `33 × 10` | 330 单/秒 |
| 100 人同时来、单线程排队 | 最后一人等前面 99 人：`99 × 30ms` | 2.97 秒 |
| 100 人、10 线程 | 分 10 批，最后一批等前 9 批：`9 × 30ms` | 0.27 秒 |

> 注意这里全是「理想估算」：真实系统还有网络、磁盘、锁竞争，实测值通常更慢。估算的用途是判断量级（是 30 单/秒还是 3000 单/秒），不是当承诺。

---

## 十二、英语术语表（读音提示 + 直译 + 一句话）

| 术语 | 读音提示 | 直译 | 一句话 |
|---|---|---|---|
| exception | 伊克塞普申 | 例外 | 计划外的事 |
| try / except | 踹 / 伊克塞普特 | 尝试 / 接住 | 先试，出事按预案 |
| finally | 凡纳利 | 最终 | 不管成不成都要做 |
| raise | 瑞兹 | 举起、抛出 | 主动喊停 |
| traceback | 追斯拜克 | 回溯 | 那一长串红色报错 |
| logging | 劳金 | 记日志 | 值班记录本 |
| logger | 劳格 | 记录员 | 有名字、有级别门槛 |
| handler | 汉德勒 | 处理者 | 本子（写到哪） |
| formatter | 佛麦特 | 格式化器 | 每条长什么样 |
| level | 莱沃 | 级别 | DEBUG 10 ~ CRITICAL 50 |
| debug / info / warning / error / critical | — | 调试 / 信息 / 警告 / 错误 / 严重 | 五个级别 |
| virtual environment | 沃雀儿 因外润门特 | 虚拟环境 | 每家店自己的工具箱 |
| venv / activate / freeze | — | 虚拟环境 / 激活 / 冻结 | 建、用、导出清单 |
| requirement | 瑞快尔门特 | 需求 | `requirements.txt` 采购清单 |
| service | 瑟维斯 | 服务 | 包一层：校验 + 记账 + 兜底 |
| request / response | 瑞快斯特 / 瑞斯庞斯 | 请求 / 响应 | 客人点菜 / 端回来的托盘 |
| method | 麦瑟德 | 方法 | GET / POST / PUT / DELETE |
| path / endpoint | 帕斯 / 恩德波因特 | 路径 / 端点 | `/api/chat` |
| status code | 斯泰特斯 扣德 | 状态码 | 200 / 400 / 404 / 405 / 413 / 500 |
| header | 海德尔 | 头 | 关于内容的说明 |
| body | 巴迪 | 体 | 真正的内容 |
| Content-Type / Content-Length | — | 内容类型 / 内容长度 | 什么格式 / 多少字节 |
| port / localhost | 波特 / 娄克吼斯特 | 端口 / 本机 | 8765 / 127.0.0.1 |
| client / server | 克莱恩特 / 瑟沃 | 客户端 / 服务端 | 点菜的 / 做菜的 |
| health check | 海尔思 切克 | 健康检查 | `/api/health` |
| stats | 斯泰茨 | 统计 | `/api/stats` |
| payload | 佩楼德 | 载荷 | 请求体里的内容 |
| concurrency | 肯卡润西 | 并发 | 同时处理多个请求 |
| thread | 斯瑞德 | 线程 | 一个服务员 |
| rid | 读字母 R-I-D | request id 请求编号 | 查日志的钥匙 |
| timeout | 太毛特 | 超时 | 等太久就放弃 |

---

## 十三、报错急救表（见到就查）

| 报错 | 人话 | 先查什么 | 怎么修 |
|---|---|---|---|
| `AttributeError: 'int' object has no attribute 'strip'` | 数字没有去空格的方法 | 谁把非字符串传给了 `handle` | 服务层 `isinstance(text, str)` → `BAD_TYPE` |
| `JSONDecodeError: Expecting value: line 1 column 1 (char 0)` | 这串文字不是 JSON | 请求体是不是被当普通文字发了 | 客户端 `json.dumps` 后再发；服务端 `try json.loads` → 400 |
| `JSONDecodeError: Expecting property name enclosed in double quotes` | JSON 里键名没用双引号 / 多了逗号 | 手写的 JSON 用了单引号 | 用 `json.dumps` 生成，别手拼 |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc4` | 拿 UTF-8 的尺子量了 GBK 的字节 | 客户端编码是不是 GBK | 统一 `encode("utf-8")`；服务端捕获 → 400 `BAD_ENCODING` |
| `KeyError: 'text'` | 字典里没这个键 | 请求 JSON 的字段名是不是写成了 `content` | 先判 `"text" in obj` → 400 `BAD_REQUEST` |
| `OSError: [WinError 10048] 通常每个套接字地址…只允许使用一次` | 端口被占了 | 是不是已经起了一个服务 / 别的程序占了 8765 | 换 `--port 8766`；或关掉旧窗口；测试用 `--port 0` |
| `OSError: [WinError 10013] 以一种访问权限不允许的方式做了一个访问套接字的尝试` | 端口没权限（常见于 80、443 等 <1024 的端口） | 端口号是不是太小 | 换 ≥1024 的端口 |
| `URLError: [WinError 10061] 由于目标计算机积极拒绝` | 没人应门 | 服务起了吗？端口对吗？ | 先在另一个终端起服务；核对 `--port` |
| `URLError: [WinError 11001] getaddrinfo failed` | 地址解析不了 | 地址是不是拼错了 | 本机用 `127.0.0.1`，别写 `localhst` |
| `Address already in use`（Linux/Mac 常见写法） | 同上端口被占 | 同上 | 同上 |
| `ValueError: unsupported format character` | `%` 格式化里 `%` 后面跟了不认识的字符 | 中文字符串里写了 `50%，` 这种 | 要输出百分号写 `%%`（本课 `day33_handcalc.py` 就踩过） |
| `PermissionError: [Errno 13] Permission denied: '服务日志.log'` | 日志文件被别的程序占着 / 没权限 | 文件是不是被编辑器锁了 | 关掉占用的程序；换日志路径 |
| 浏览器显示「无法访问此网站 / 拒绝连接」 | 同上 10061 | 服务没起或端口不对 | 起服务，核对地址栏端口 |
| 浏览器显示 `{"ok": false, "code": "NOT_FOUND", ...}` | 地址写错了 | 路径是不是 `/api/chats` | 用 `/api/chat`（没有 s） |
| `自检结果：54 / 55 项通过` | 有一项没过 | 输出里的 `[FAIL]` 那行 | 按失败项名字定位；重跑 `python day33_check.py` |

---

## 十四、今日作业（约 25 分钟）

三道题，前两道 10 分钟、第三道 5 分钟，最后跑一次复核脚本 2 分钟。**先自己算/自己跑，再看答案。**

### 作业 1｜手算：一个 400 ms 的慢请求有多能骗人

某服务 10 次请求耗时（毫秒）：`[20, 22, 21, 23, 25, 22, 21, 24, 23, 400]`。求：

1. 平均耗时
2. 中位数
3. P95（位置 = `ceil(0.95 × 10)`）
4. 去掉 400 之后的平均
5. 平均被放大了多少倍

**答案**（`_hw33_check.py` 已复核）：

1. 总和 = 20+22+21+23+25+22+21+24+23+400 = **601** → 平均 = 601 ÷ 10 = **60.1 ms**
2. 排序 `[20, 21, 21, 22, 22, 23, 23, 24, 25, 400]` → 中位 = (22 + 23) ÷ 2 = **22.5 ms**
3. 位置 = ceil(9.5) = 10 → 第 10 个 = **400 ms**
4. (601 − 400) ÷ 9 = 201 ÷ 9 = **22.3333 ms**
5. 60.1 ÷ 22.3333 = **2.69 倍**（中位数 22.5 几乎没动）

**一句话结论**：报性能只报平均，会被一个 400 ms 的慢请求从 22.3 拉到 60.1；要同时报中位数和 P95。

### 作业 2｜动手：用 `--boom` 看 500 兜底

1. 终端 A：`python day33_server.py --port 8765 --boom`
2. 终端 B：`python day33_client.py --port 8765 --boom`
3. 观察三件事：500 的响应体里有没有 `Traceback`？崩溃之后下一条 `GET /api/health` 还是不是 200？打开 `code/服务日志.log`，找到带 `Traceback` 的那一条，它的 `rid` 是什么？

**答案**（`_hw33_check.py` 实测）：

```text
崩溃请求 → HTTP 500  code=INTERNAL  error=服务内部错误，已记录（请求编号 W0001）
响应体含 Traceback？否
下一条正常请求 → HTTP 200  ok=True
日志里带 Traceback 的那条：有，rid=W0001
```

- 响应体只有 `code=INTERNAL` + 一句人话 + `rid`，**没有堆栈**。
- 服务没死，下一条正常请求照样 200。
- 堆栈只在 `服务日志.log` 里，`rid=W0001`（`--boom` 模式下第一单就是它）。

### 作业 3｜动手 + 思考：把 `MAX_BODY` 改成 10

1. 打开 `day33_server.py`，把 `MAX_BODY = 4096` 改成 `MAX_BODY = 10`，保存。
2. 重新起服务，用客户端发「番茄还有货吗？」（或者用 `--raw "番茄还有货吗？"`）。
3. 观察状态码和 `code`；再改回 `4096`。
4. 回答问题：为什么是 413 而不是 400？为什么 7 个字会占 21 字节？请求体一共多少字节？

**答案**（`_hw33_check.py` 实测）：

```text
「番茄还有货吗？」= 7 个字符，UTF-8 = 21 字节
响应 → HTTP 413  code=TOO_LARGE  error=请求体 33 字节，上限 10 字节
```

- **413** 是「内容太大」（Payload Too Large）：请求本身格式完全合法，只是超过了上限；**400** 是「格式不对」（空消息、不是 JSON、缺字段）。两者都是 4xx，但含义不同。
- 7 个汉字 × 3 字节 = 21 字节；整个请求体是 `{"text":"番茄还有货吗？"}`，前后 12 个英文符号 + 21 字节 = **33 字节**（所以报错里写的是 33，不是 21）。

### 作业复核（真实输出）

```text
python _hw33_check.py
```

```text
== 作业 1：10 次请求耗时 [20,22,21,23,25,22,21,24,23,400] ==
  平均 = 601/10 = 60.1 ms
  中位 = (22+23)/2 = 22.5 ms
  P95 位置 = ceil(0.95×10) = 10 → 第 10 个 = 400 ms
  去掉 400 后平均 = 201/9 = 22.3333 ms
  放大倍数 = 60.1 ÷ 22.3333 = 2.69 倍
  [OK] 作业 1 四个数字全部正确
== 作业 2：--boom 模式看 500 兜底 ==
  崩溃请求 → HTTP 500  code=INTERNAL  error=服务内部错误，已记录（请求编号 W0001）
  响应体含 Traceback？否
  下一条正常请求 → HTTP 200  ok=True
  日志里带 Traceback 的那条：有，rid=W0001
  [OK] 作业 2 通过：500 不泄堆栈、服务没死、堆栈只在日志里
== 作业 3：把 MAX_BODY 改成 10，发「番茄还有货吗？」 ==
  「番茄还有货吗？」= 7 个字符，UTF-8 = 21 字节
  响应 → HTTP 413  code=TOO_LARGE  error=请求体 33 字节，上限 10 字节
  [OK] 作业 3 通过：21 字节 > 10 字节上限 → 413 TOO_LARGE（不是 400：请求本身合法，只是太大）
三条作业全部复核通过
```

---

## 十五、自测（10 题，答案平铺在每题下方）

### 第 1 题（执行顺序）

`try` 块里第 1 行正常，第 2 行抛了 `ValueError`，第 3 行是普通代码，还有 `except`、`else`、`finally` 三个块。问：第 3 行执行吗？`else` 执行吗？`finally` 执行吗？

**答**：第 3 行不执行（异常一抛，`try` 里后面的代码全部跳过）；`else` 不执行（只有 `try` 完全没出错才走）；`finally` 执行（不管出不出事都走）。

### 第 2 题（异常顺序）

为什么把 `except ValueError:` 写在 `except json.JSONDecodeError:` 前面，后面那个分支就永远不会执行？怎么改？

**答**：`JSONDecodeError` 是 `ValueError` 的子类（`issubclass(JSONDecodeError, ValueError)` 为 `True`），Python 从上往下匹配，父类先把儿子接走了。改法：子类写前面、父类写后面（具体在前、宽泛在后）。

### 第 3 题（日志门槛）

日志门槛设成 `INFO(20)`，依次打 `DEBUG / INFO / WARNING / ERROR / CRITICAL` 五条，能打出几条？哪条不出？如果把门槛设成 `ERROR(40)` 呢？

**答**：门槛 INFO 时出 **4 条**，只有 `DEBUG(10)` 不出（10 < 20）；门槛 ERROR(40) 时出 **2 条**：`ERROR(40)` 和 `CRITICAL(50)`，DEBUG/INFO/WARNING 都被挡。

### 第 4 题（服务层错误码）

服务层的 4 个错误码分别对应什么输入？`ask(None)` 和 `ask("   ")` 各返回什么？

**答**：

| 错误码 | 输入 | HTTP 状态码 |
|---|---|---|
| `BAD_TYPE` | 不是字符串：`123`、`None`、`[1,2]` | 400 |
| `EMPTY_TEXT` | 空串或全是空格（先 `strip` 再判） | 400 |
| `TOO_LONG` | 超过 200 个字符（201 字起） | 413 |
| `INTERNAL` | 后端 `handle` 抛了没预料到的异常 | 500 |

`ask(None)` → `BAD_TYPE`（`None` 不是 `str`；注意直接调 `handle(None, ...)` 反而不会崩，但服务层要求严格，边界先拦）；`ask("   ")` → 先 `strip()` 成空串 → `EMPTY_TEXT`。

### 第 5 题（手算统计）

5 次请求耗时 `[10, 12, 11, 13, 500]` ms。求平均、中位数、P95、去掉 500 后的平均，并说明哪个指标被 500「骗」了。

**答**：总和 = 546，平均 = 546 ÷ 5 = **109.2 ms**；排序 `[10, 11, 12, 13, 500]`，中位 = 第 3 个 = **12 ms**；P95 位置 = `ceil(0.95 × 5) = ceil(4.75) = 5` → 第 5 个 = **500 ms**；去掉 500 后 = 46 ÷ 4 = **11.5 ms**。被「骗」的是**平均**：从 11.5 被拉到 109.2（9.50 倍），中位数 12 基本不动。

### 第 6 题（报错排查 A）

客户端输出：

```text
连不上 http://127.0.0.1:8765：[WinError 10061] 由于目标计算机积极拒绝，无法连接。
请先在另一个终端运行：python day33_server.py --port 8765
```

列出两个最可能的原因，以及你的排查顺序。

**答**：① 服务根本没启动（终端 A 没开或已 Ctrl+C 停掉）；② 服务起的端口不是 8765（比如 `--port 8766` 或用了 `--port 0`），客户端连错端口。排查顺序：先看终端 A 是否打印了「网页服务已启动」和它显示的端口 → 在浏览器打开 `http://127.0.0.1:端口/api/health` 看有没有 `{"ok": true...}` → 确认客户端 `--port` 与之一致。本机若 8765 被别的程序占了，也会表现成「没人应」或启动时报 10048。

### 第 7 题（报错排查 B）

起服务时报 `OSError: [WinError 10048] 通常每个套接字地址(协议/网络地址/端口)只允许使用一次。` 怎么办？为什么本课的 `ChatHTTPServer` 要显式写 `allow_reuse_address = False`？

**答**：端口已被占用。修法：换端口（`--port 8766`）、关掉占着端口的旧服务窗口、或者测试时用 `--port 0` 让系统挑空闲端口。显式关掉 `allow_reuse_address` 是因为 Windows 上的 `SO_REUSEADDR` 语义与 Linux 不同：默认 `1` 时第二个服务**能绑上同一个端口还不报错**（实测确实能绑），等于悄悄抢流量；关掉后冲突立刻报 `10048`，问题第一时间暴露。

### 第 8 题（报错排查 C）

为什么 500 的响应体里不能放 `traceback`？那开发怎么查错？用户报障时拿什么去查？

**答**：堆栈里有文件路径、函数名、代码行，泄露给外人既不安全也帮不了他；对用户只需要一句「服务内部错误 + 请求编号」。开发查错靠 `logger.exception(...)` 写进 `服务日志.log` 的完整堆栈（`ERROR` 级别 + `Traceback`）。用户报障时报出页面上的 `rid`（如 `W0005`），拿它去 `服务访问.log` 和 `服务日志.log` 里搜，就能定位到具体哪一单、哪一步、什么异常。

### 第 9 题（字节数）

`Content-Length` 应该填字符数还是字节数？请求体 `{"text":"番茄"}` 的 `Content-Length` 是多少？怎么算的？

**答**：字节数。`{"text":"` 9 个 ASCII 字符 = 9 字节，`番茄` 2 个汉字 × 3 = 6 字节，`"}` 2 个 ASCII 字符 = 2 字节，合计 **17 字节**（字符数只有 13，填 13 会让服务端把 JSON 截断）。

### 第 10 题（两道闸）

请求体上限 `MAX_BODY = 4096` 字节、消息上限 `MAX_TEXT = 200` 字，这两道闸各拦什么？为什么 201 个字的请求过了第一道闸却被第二道拦住？

**答**：`MAX_BODY` 是 HTTP 层的闸，按**字节**拦，防的是超大请求占内存/带宽（4096 字节 ≈ 1365 个汉字）；`MAX_TEXT` 是服务层的闸，按**字符**拦，是业务规则（一条留言别太长）。201 个汉字 = 603 字节 < 4096，过了第一道；但 201 > 200，被第二道判 `TOO_LONG` 413。两道闸各管一层、各记各的账：第一道拦下的单 `rid=-` 不进服务层，第二道拦下的单有 `rid`、进服务日志。

---

## 十六、本课小结与下一站

### 一张表看完 7 步

| 步 | 加了什么 | 文件 | 一句话记住 |
|---|---|---|---|
| 1 | 异常处理 | `day33_errors_basics.py` | 只抓认识的异常；堆栈只进日志 |
| 2 | 日志 | `day33_logging_basics.py` | 级别 ≥ 门槛才出；一单一条 rid |
| 3 | 虚拟环境 | `requirements.txt` | 每家店一套工具箱；清单空 = 纯标准库 |
| 4 | 服务层 | `day33_service.py` | `ask()` 永远返回字典，绝不抛异常 |
| 5 | HTTP 门面 | `day33_server.py` + `day33_page.html` | 请求 → 五关 → 响应；状态码百位定责任 |
| 6 | 客户端验收 | `day33_client.py` | 14 条用例，每条都有去处 |
| 7 | 兜底/并发/自检 | `day33_check.py`、`day33_errors.py` | 55 / 55 通过；8 个坑都踩过 |

### 三个「口径」带走

1. **`Content-Length` 是字节数**，不是字符数；中文 1 字 3 字节。
2. **4xx 怪客户端、5xx 怪服务端**；4xx 重试无用，5xx 可以重试。
3. **报性能要报中位数 + P95 + 最大**，只报平均会被一个慢请求骗。

### 本课累计新增

- 脚本 10 个（`code/day33_*.py` 8 个 + `_hw33_check.py` + `requirements.txt`），网页 1 个（`day33_page.html`），产物日志 2 个（`服务日志.log`、`服务访问.log`）。
- 新术语约 32 个（见第十二节英语术语表）。
- 自检 55 项全通过；作业 3 题复核通过。

### 下一站：Python 工程化② —— 类与模块化重构 + 自动化测试

这一课的代码已经能跑，但还有三个「工程味」的问题没解决：

1. `day33_service.py` 和 `day33_server.py` 都还是「一个文件一个类」的写法，`day33_check.py` 里的断言是脚本，不是正式的测试用例——下一课用标准库 `unittest` 把 55 项自检改造成**可重复运行的自动化测试**（`python -m unittest`）。
2. 第 32 课的 `day32_*` 一堆文件平铺在 `code/` 里，靠「文件名前缀」当模块——下一课学**包（package）与相对导入**，把它们收进 `assistant/` 目录，让 `import` 更清楚。
3. 配置（端口、上限、日志路径）现在写死在代码里——下一课学**配置分离**（默认值 + 环境变量 / 命令行覆盖），换端口不用改代码。

> 下一课见：`第 34 课 类与模块化重构：把项目收进一个包 + unittest 自动化测试`。