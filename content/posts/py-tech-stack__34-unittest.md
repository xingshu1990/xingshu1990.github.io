---
title: "第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测试"
url: "/py-tech-stack/34-unittest/"
slug: "34-unittest"
date: 2026-12-18T00:00:06+08:00
description: "把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测试：重构不是重写——对外行为一个字都不变，只是把内部从「摊在桌上」改成「分格 + 标签 + 质检单」；而检验「没改坏」的唯一硬标准，是自动化测试全绿。"
categories:
  - Python技术栈
tags:
  - unittest
  - 模块化重构
  - Python技术栈
lesson: 34
seo:
  images:
    - "/images/lessons/py-tech-stack/34-unittest-01.webp"
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `词向量23.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> **本课图解**（点击可放大）

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（1/6）](/images/lessons/py-tech-stack/34-unittest-01.webp)

---

> 本课定位：**Python 工程化②**。[第 33 课](/py-tech-stack/33/)把[第 32 课](/py-tech-stack/32-nlp/)的小助手包成了「能接客」的网页服务，但代码还是 33 课之前的散装样子：常量写死在文件顶部、`day32_*` 平级堆在 `code/` 里、自检是一长串 `if + print`。本课做三件事——**配置外提、类收拢、包分层**，再用标准库 `unittest` 把 55 项自检改造成 **62 个可重复、可挑选、会亮红灯的自动化测试**，最后用「新旧逐字对照」证明重构没有改坏任何行为。

---

## 一、生活化引入：摆摊的扳手 vs 分格工具箱

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（2/6）](/images/lessons/py-tech-stack/34-unittest-02.webp)

想象两个修车师傅：

- **师傅甲（摆摊）**：扳手、螺丝刀、胶带全摊在一张油布上。找一把 10 号扳手要翻三分钟；客人问「能不能换个便宜点的零件」，他要翻三个抽屉才知道价格写在哪张纸上；哪天小徒弟拿错一把扳手，交车时才发现轮胎没拧紧——**但交车单上照样盖了「已检查」的章**。
- **师傅乙（分格工具箱）**：每个格子贴标签：`config`（价目表和参数）、`service`（干活的手）、`server`（接待窗口）、`tests`（出厂质检单）。换价格只改 `config` 一张纸；交车前按质检单逐项打勾，**任何一项打不上勾，整箱货就不许出门**。

第 33 课结束时，我们的项目更像师傅甲：功能都能跑（14 条客户端用例全过、55 项自检全过），但有三处「摊在油布上」的疼：

| 痛点 | 第 33 课的真实现状 | 后果 |
|---|---|---|
| ① 常量写死 | `day33_service.py` 顶部 `MAX_TEXT = 200`；`day33_server.py` 顶部 `MAX_BODY = 4096`、`ACCESS_LOG = ...` | 测试想验证「上限改成 5 会怎样」，只能改源码或复制一份文件 |
| ② 自检不会亮红灯 | `day33_check.py` 里 55 项 `check("C12 ...", cond)` 只是 `print("[PASS]")` / `print("[FAIL]")` | 就算有 3 项 FAIL，脚本照样退出码 0；定时任务、CI 分不清红绿，也没法只重跑失败的那一项 |
| ③ 平级导入到处挂 | `code/` 下 30 多个 `dayNN_xxx.py` 平铺，互相 `import day32_data as D` | 想整体挪走或换个名字，一改就是十几处；也没有「包的门面」告诉别人该从哪进 |

本课就是给师傅甲换一套**分格工具箱 + 出厂质检流水线**。

### 本课路线表（按「能跑通的最小闭环」排序）

| 步 | 解决什么问题 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 「类」到底是什么，和[函数](/py-tech-stack/08-def/)差在哪 | `class` / `__init__` / `self` / 类属性 vs 实例属性 / 继承 / `@classmethod` | `day34_class_basics.py` 5 段输出 | 15 分钟 |
| 2 | 把写死的数字请出代码 | `assistant34/config.py`：默认值 < `SHOP_*` 环境变量 < 命令行 | `day34_config_demo.py` 配置表 | 20 分钟 |
| 3 | 把散文件收成一个包 | `assistant34/` 包、`__init__.py`、相对导入 `from . import data` | `day34_inspect.py` 打印 `__name__` / `__package__` | 20 分钟 |
| 4 | 用类收拢服务层 | `ChatService(config, handler)`，上限/日志路径从配置读 | `day34_service_demo.py` 4 条输入 | 15 分钟 |
| 5 | HTTP 门面跟着改 | `make_server(config)`，命令行走 `parse_cli` | `python -m assistant34.server --port 0` | 10 分钟 |
| 6 | `unittest` 基本功 | `TestCase` / 断言 / `setUp` / `FAIL` vs `ERROR` | `day34_unittest_basics.py` 故意失败 1 个 | 15 分钟 |
| 7 | 把 55 项自检改造成测试 | 4 个测试模块、62 个测试、167 个断言 | `python -m unittest discover ...` → `Ran 62 tests` `OK` | 30 分钟 |
| 8 | 证明重构没改坏 + 避坑 | 新旧 19 条逐字对照、10 个真实坑、手算八段 | `python _hw34_check.py` → 15 / 15 | 15 分钟 |

> 一句话记住：**重构不是重写**——对外行为一个字都不变，只是把内部从「摊在桌上」改成「分格 + 标签 + 质检单」；而检验「没改坏」的唯一硬标准，是自动化测试全绿。

---

## 二、第 1 站：类（class）—— 图纸、实例、属性和方法

### 2.1 为什么突然要讲类

你其实已经用过类了：

- 第 33 课的 `class ChatService:`、`class ServiceError(Exception):`、`class ChatHandler(BaseHTTPRequestHandler):`
- `logging.getLogger(...)` 返回的 Logger 对象、`Path(...)`、`Config()`——都是「类造出来的对象」

只是之前是「照着用」，本课要「自己画图纸」。先把英语单词拆开：

| 英文 | 读音提示 | 大白话 | 生活类比 |
|---|---|---|---|
| class | 克拉斯 | 类 / 图纸 | 扳手的模具图纸 |
| instance | 因斯腾斯 | 实例 / 对象 | 按图纸造出来的那一把扳手 |
| attribute | 阿特里比尤特 | 属性（对象身上的[变量](/py-tech-stack/01/)） | 扳手上的刻度、这把扳手的编号 |
| method | 麦瑟德 | 方法（写在类里的函数） | 扳手能做的动作（拧、松） |
| `__init__` | 因尼特 | 初始化方法：造对象时自动跑一次 | 出厂时贴标签、装电池 |
| `self` | 塞欧夫 | 「这个对象自己」 | 我手里这一把 |
| inherit | 因海瑞特 | 继承 | 电动扳手也是扳手，自动会拧 |
| override | 欧沃赖德 | 重写（子类改父类的做法） | 电动扳手拧得更快 |

### 2.2 类属性 vs 实例属性：一个共用，一个各管各

直接看代码和真实输出（`day34_class_basics.py`，本机 Python 3.13.14 实跑）：

```python
# -*- coding: utf-8 -*-
"""
day34_class_basics.py —— 第 34 课·第 1 站：类（class）到底在讲什么

一句话：类 = 图纸，实例 = 按图纸造出来的东西。
    类属性  写在 class 里、函数外面 —— 所有实例共用一份（出厂设置）
    实例属性 写在 __init__ 里、带 self. —— 每个对象自己一份
    方法    写在 class 里的函数；第一个参数 self 就是「调用它的那个对象」
    @classmethod  第一个参数是 cls（类自己），常用来做「另一种造对象的方式」
    @staticmethod 没有 self 也没有 cls，只是挂在类下面方便调用的普通函数
    继承    class 子类(父类)：子类自动拥有父类的属性和方法，可以加自己的

运行：python day34_class_basics.py
"""
print("=" * 72)
print("① 类属性 vs 实例属性：一个共用，一个各管各")
print("=" * 72)

class ChatServiceLite:
    """迷你版服务：只数单子、查长度"""

    service_name = "assistant34"          # 类属性：写在 class 里、方法外面

    def __init__(self, max_text=200):
        self.max_text = max_text          # 实例属性：每个对象自己一份
        self.requests = 0                 # 实例属性：每个对象自己一份

    def ask(self, text):                  # 方法：self 就是「调用它的那个对象」
        self.requests += 1
        if len(text) > self.max_text:
            return "TOO_LONG（%d 字 > 上限 %d 字）" % (len(text), self.max_text)
        return "OK"

    def __repr__(self):                   # 打印对象时显示什么（不给就显示内存地址）
        return "<ChatServiceLite max_text=%d requests=%d>" % (self.max_text, self.requests)

a = ChatServiceLite()                     # 图纸 A：上限 200
b = ChatServiceLite(max_text=5)           # 图纸 B：上限 5
print("a.ask('番茄还有货吗？') →", a.ask("番茄还有货吗？"))
print("b.ask('番茄还有货吗？') →", b.ask("番茄还有货吗？"))
print("a.requests =", a.requests, "｜ b.requests =", b.requests, "（各数各的，互不影响）")
print("a.service_name =", a.service_name, "｜ b.service_name =", b.service_name)
print("两者读的是同一个类属性 ChatServiceLite.service_name =", ChatServiceLite.service_name)

print()
print("-- 给 b 单独改 service_name：不是改类属性，而是给 b 新建了一个同名实例属性 --")
b.service_name = "b-专用"
print("b.service_name =", b.service_name, "｜ a.service_name =", a.service_name,
      "｜ 类属性 =", ChatServiceLite.service_name)

print()
print("=" * 72)
print("② 可变类属性陷阱：列表写在 class 里，会被所有实例共享")
print("=" * 72)

class BadBox:
    items = []                            # 危险！列表是类属性，所有实例共用同一个

    def add(self, x):
        self.items.append(x)

class GoodBox:
    def __init__(self):
        self.items = []                   # 正确！每个实例在 __init__ 里新建自己的列表

    def add(self, x):
        self.items.append(x)

b1, b2 = BadBox(), BadBox()
b1.add("苹果")
print("BadBox：b1 加了苹果后，b2.items =", b2.items, "（串数据了！）")
g1, g2 = GoodBox(), GoodBox()
g1.add("苹果")
print("GoodBox：g1 加了苹果后，g2.items =", g2.items, "（正常）")

print()
print("=" * 72)
print("③ 继承：子类自动拥有父类的东西，还可以加自己的")
print("=" * 72)

class ServiceError(Exception):
    """继承 Exception：于是它也是一个「异常」，可以被 raise 和 except"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)         # 让 str(e) 等于 message
        self.code = code
        self.message = message
        self.http_status = http_status

e = ServiceError("TOO_LONG", "消息太长", 413)
print("e.code =", e.code, "｜ e.message =", e.message, "｜ e.http_status =", e.http_status)
print("str(e) =", str(e), "｜ isinstance(e, Exception) =", isinstance(e, Exception))
print("issubclass(ServiceError, Exception) =", issubclass(ServiceError, Exception))

try:
    raise e
except Exception as ex:                   # 用父类 Exception 也能接住子类
    print("用 except Exception 接住了子类：", type(ex).__name__, str(ex))

print()
print("=" * 72)
print("④ @classmethod vs @staticmethod")
print("=" * 72)

class Temperature:
    scale = "C"

    def __init__(self, deg):
        self.deg = deg

    @classmethod
    def from_fahrenheit(cls, f):          # cls = 类本身，方便以后被子类继承
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def c_to_f(c):                        # 没有 self / cls，纯工具函数
        return c * 9 / 5 + 32

t = Temperature.from_fahrenheit(212)      # 用类直接调 classmethod，不用先造对象
print("212°F →", round(t.deg, 4), "°C")
print("100°C →", Temperature.c_to_f(100), "°F（staticmethod 直接当工具用）")

print()
print("=" * 72)
print("⑤ 本节小结（对照 assistant34/config.py 看）")
print("=" * 72)
print("- Config.DEFAULTS 是类属性（出厂设置，别改）")
print("- cfg.port 是实例属性（每个 Config 对象自己一份）")
print("- Config.from_env / from_cli 是 classmethod（另一种造对象的方式）")
print("- Config._coerce 是 classmethod（所有入口共用的校验关）")
print("- ConfigError 继承 ValueError（所以 except ValueError 能接住它）")
```

真实输出：

```text
========================================================================
① 类属性 vs 实例属性：一个共用，一个各管各
========================================================================
a.ask('番茄还有货吗？') → OK
b.ask('番茄还有货吗？') → TOO_LONG（7 字 > 上限 5 字）
a.requests = 1 ｜ b.requests = 1 （各数各的，互不影响）
a.service_name = assistant34 ｜ b.service_name = assistant34
两者读的是同一个类属性 ChatServiceLite.service_name = assistant34

-- 给 b 单独改 service_name：不是改类属性，而是给 b 新建了一个同名实例属性 --
b.service_name = b-专用 ｜ a.service_name = assistant34 ｜ 类属性 = assistant34

========================================================================
② 可变类属性陷阱：列表写在 class 里，会被所有实例共享
========================================================================
BadBox：b1 加了苹果后，b2.items = ['苹果'] （串数据了！）
GoodBox：g1 加了苹果后，g2.items = [] （正常）

========================================================================
③ 继承：子类自动拥有父类的东西，还可以加自己的
========================================================================
e.code = TOO_LONG ｜ e.message = 消息太长 ｜ e.http_status = 413
str(e) = 消息太长 ｜ isinstance(e, Exception) = True
issubclass(ServiceError, Exception) = True
用 except Exception 接住了子类： ServiceError 消息太长

========================================================================
④ @classmethod vs @staticmethod
========================================================================
212°F → 100.0 °C
100°C → 212.0 °F（staticmethod 直接当工具用）

========================================================================
⑤ 本节小结（对照 assistant34/config.py 看）
========================================================================
- Config.DEFAULTS 是类属性（出厂设置，别改）
- cfg.port 是实例属性（每个 Config 对象自己一份）
- Config.from_env / from_cli 是 classmethod（另一种造对象的方式）
- Config._coerce 是 classmethod（所有入口共用的校验关）
- ConfigError 继承 ValueError（所以 except ValueError 能接住它）
```

### 2.3 逐段拆解

#### ① `class ChatServiceLite:` 与 `__init__`

- `class` 定义的是一张**图纸**，本身不占「数据」；`ChatServiceLite()` 才是**按图纸造一个对象**。
- `__init__(self, max_text=200)` 在造对象时**自动执行一次**，用来把属性挂到对象身上。你写 `ChatServiceLite(max_text=5)`，Python 自动把新造的对象作为第一个参数传给 `self`，再传 `max_text=5`。
- `self.max_text = max_text`：左边是「这个对象自己的属性」，右边是传进来的参数。名字可以不同（写成 `self.limit = max_text` 也行），但本课统一「参数名 = 属性名」，避免坑 5 那种拼写事故。

#### ② `service_name = "assistant34"` 写在 `class` 里、函数外面 → **类属性**

类属性的特点：

1. **所有实例共用一份**。`a.service_name` 和 `b.service_name` 读的是同一个值；`ChatServiceLite.service_name` 也能直接读。
2. 如果你写 `b.service_name = "b-专用"`，Python **不会改类属性**，而是给 `b` 单独新建了一个同名实例属性，把类属性「遮住」了。所以输出里：
   - `b.service_name = b-专用`
   - `a.service_name = assistant34`（没被影响）
   - `ChatServiceLite.service_name = assistant34`（类属性也没被影响）
3. 这个「遮住」在 Python 里叫 **属性遮蔽（shadowing）**。读属性时先找实例自己的[字典](/py-tech-stack/05-dict/)，找不到再找类的字典。

用一张表总结：

| 对比项 | 类属性 | 实例属性 |
|---|---|---|
| 写在哪 | `class` 里、方法外面 | 通常在 `__init__` 里，带 `self.` |
| 属于谁 | 类本身，所有实例共用 | 每个实例各自一份 |
| 典型用途 | 出厂默认值、常量表（`Config.DEFAULTS`） | 运行时会变的状态（`requests`、`max_text`） |
| 改了会怎样 | 所有没被实例遮蔽的对象都看到新值 | 只影响这一个对象 |
| 危险点 | 如果值是可变的（[list](/py-tech-stack/02-for/) / dict），所有实例会串数据（见下一节） | 忘了在 `__init__` 里初始化就直接用 → `AttributeError` |

#### ③ `a.requests = 1 ｜ b.requests = 1` 为什么不是 2？

`self.requests = 0` 写在 `__init__` 里，所以 `a` 和 `b` **各自有一个** `requests`。`a.ask(...)` 只让 `a.requests` 从 0 变 1；`b.ask(...)` 只让 `b.requests` 从 0 变 1。打印出来两边都是 1——**不是加起来等于 2，而是各数各的**。这正是「实例属性隔离」最直观的证明。

#### ④ 方法为什么第一个参数必须是 `self`

```python
def ask(self, text):
    self.requests += 1
```

你调用时写 `a.ask("番茄还有货吗？")`，括号里只给了 1 个参数，但 Python 在背后自动把 `a` 塞进第一个位置，等价于 `ChatServiceLite.ask(a, "番茄还有货吗？")`。所以方法定义时第一个参数必须留一个位置接住「调用它的那个对象」，习惯上叫 `self`（名字可以改，但全世界的 Python 程序员都叫它 `self`，别改）。

> 记住：**`a.ask(x)` ≡ `类名.ask(a, x)`**。忘了写 `self` 会报什么错？就是后面坑 4 的 `TypeError: NoSelf.ask() takes 1 positional argument but 2 were given`。

#### ⑤ `__repr__`：让 `print(对象)` 说人话

不写 `__repr__` 时，`print(a)` 打印的是类似 `<__main__.ChatServiceLite object at 0x000001F...>` 的内存地址，调试时毫无信息量。写了 `__repr__` 之后打印：

```text
<ChatServiceLite max_text=200 requests=1>
```

一眼能看出：这是哪个类、上限多少、已经处理了几单。第 33 课的 `ChatService` 没写 `__repr__`，本课补上了——这也是重构的一部分：**可观测性**。

### 2.4 可变类属性陷阱：最危险的是「它不报错」

```python
# -*- coding: utf-8 -*-
"""
day34_class_basics.py —— 第 34 课·第 1 站：类（class）到底在讲什么

一句话：类 = 图纸，实例 = 按图纸造出来的东西。
    类属性  写在 class 里、函数外面 —— 所有实例共用一份（出厂设置）
    实例属性 写在 __init__ 里、带 self. —— 每个对象自己一份
    方法    写在 class 里的函数；第一个参数 self 就是「调用它的那个对象」
    @classmethod  第一个参数是 cls（类自己），常用来做「另一种造对象的方式」
    @staticmethod 没有 self 也没有 cls，只是挂在类下面方便调用的普通函数
    继承    class 子类(父类)：子类自动拥有父类的属性和方法，可以加自己的

运行：python day34_class_basics.py
"""
print("=" * 72)
print("① 类属性 vs 实例属性：一个共用，一个各管各")
print("=" * 72)

class ChatServiceLite:
    """迷你版服务：只数单子、查长度"""

    service_name = "assistant34"          # 类属性：写在 class 里、方法外面

    def __init__(self, max_text=200):
        self.max_text = max_text          # 实例属性：每个对象自己一份
        self.requests = 0                 # 实例属性：每个对象自己一份

    def ask(self, text):                  # 方法：self 就是「调用它的那个对象」
        self.requests += 1
        if len(text) > self.max_text:
            return "TOO_LONG（%d 字 > 上限 %d 字）" % (len(text), self.max_text)
        return "OK"

    def __repr__(self):                   # 打印对象时显示什么（不给就显示内存地址）
        return "<ChatServiceLite max_text=%d requests=%d>" % (self.max_text, self.requests)

a = ChatServiceLite()                     # 图纸 A：上限 200
b = ChatServiceLite(max_text=5)           # 图纸 B：上限 5
print("a.ask('番茄还有货吗？') →", a.ask("番茄还有货吗？"))
print("b.ask('番茄还有货吗？') →", b.ask("番茄还有货吗？"))
print("a.requests =", a.requests, "｜ b.requests =", b.requests, "（各数各的，互不影响）")
print("a.service_name =", a.service_name, "｜ b.service_name =", b.service_name)
print("两者读的是同一个类属性 ChatServiceLite.service_name =", ChatServiceLite.service_name)

print()
print("-- 给 b 单独改 service_name：不是改类属性，而是给 b 新建了一个同名实例属性 --")
b.service_name = "b-专用"
print("b.service_name =", b.service_name, "｜ a.service_name =", a.service_name,
      "｜ 类属性 =", ChatServiceLite.service_name)

print()
print("=" * 72)
print("② 可变类属性陷阱：列表写在 class 里，会被所有实例共享")
print("=" * 72)

class BadBox:
    items = []                            # 危险！列表是类属性，所有实例共用同一个

    def add(self, x):
        self.items.append(x)

class GoodBox:
    def __init__(self):
        self.items = []                   # 正确！每个实例在 __init__ 里新建自己的列表

    def add(self, x):
        self.items.append(x)

b1, b2 = BadBox(), BadBox()
b1.add("苹果")
print("BadBox：b1 加了苹果后，b2.items =", b2.items, "（串数据了！）")
g1, g2 = GoodBox(), GoodBox()
g1.add("苹果")
print("GoodBox：g1 加了苹果后，g2.items =", g2.items, "（正常）")

print()
print("=" * 72)
print("③ 继承：子类自动拥有父类的东西，还可以加自己的")
print("=" * 72)

class ServiceError(Exception):
    """继承 Exception：于是它也是一个「异常」，可以被 raise 和 except"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)         # 让 str(e) 等于 message
        self.code = code
        self.message = message
        self.http_status = http_status

e = ServiceError("TOO_LONG", "消息太长", 413)
print("e.code =", e.code, "｜ e.message =", e.message, "｜ e.http_status =", e.http_status)
print("str(e) =", str(e), "｜ isinstance(e, Exception) =", isinstance(e, Exception))
print("issubclass(ServiceError, Exception) =", issubclass(ServiceError, Exception))

try:
    raise e
except Exception as ex:                   # 用父类 Exception 也能接住子类
    print("用 except Exception 接住了子类：", type(ex).__name__, str(ex))

print()
print("=" * 72)
print("④ @classmethod vs @staticmethod")
print("=" * 72)

class Temperature:
    scale = "C"

    def __init__(self, deg):
        self.deg = deg

    @classmethod
    def from_fahrenheit(cls, f):          # cls = 类本身，方便以后被子类继承
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def c_to_f(c):                        # 没有 self / cls，纯工具函数
        return c * 9 / 5 + 32

t = Temperature.from_fahrenheit(212)      # 用类直接调 classmethod，不用先造对象
print("212°F →", round(t.deg, 4), "°C")
print("100°C →", Temperature.c_to_f(100), "°F（staticmethod 直接当工具用）")

print()
print("=" * 72)
print("⑤ 本节小结（对照 assistant34/config.py 看）")
print("=" * 72)
print("- Config.DEFAULTS 是类属性（出厂设置，别改）")
print("- cfg.port 是实例属性（每个 Config 对象自己一份）")
print("- Config.from_env / from_cli 是 classmethod（另一种造对象的方式）")
print("- Config._coerce 是 classmethod（所有入口共用的校验关）")
print("- ConfigError 继承 ValueError（所以 except ValueError 能接住它）")
```

上面代码的第 ② 段演示了：

```text
BadBox：b1 加了苹果后，b2.items = ['苹果'] （串数据了！）
GoodBox：g1 加了苹果后，g2.items = [] （正常）
```

原因：`BadBox.items = []` 是类属性，**全类只有这一个列表**。`b1.items.append(...)` 没有给 `b1` 新建列表，而是通过类属性找到那个共享列表往里塞——`b2.items` 看到的自然是同一个列表。

为什么说它最危险？因为它**不报错**。程序照跑，只是 A 用户的数据出现在 B 用户的账单里。这种「静默错」比 `TypeError` 难查一百倍。规矩只有一条：

> **凡是可变对象（list / dict / set），一律在 `__init__` 里写 `self.xxx = ...`，不要写成类属性。**

对照第 33 课的 `ChatService`：`self.requests = 0`、`self.elapsed = []` 全部写在 `__init__` 里——第 33 课做对了，本课把它讲透为什么。

### 2.5 继承：`ServiceError(Exception)` 与 `ConfigError(ValueError)`

继承的写法是 `class 子类(父类):`。子类自动拥有父类的所有属性和方法，还可以加自己的。项目里两处真实例子：

```python
class ServiceError(Exception):          # 第 33 课：预料之中的业务错
    def __init__(self, code, message, http_status=400):
        super().__init__(message)       # 调父类 Exception 的初始化，让 str(e) == message
        self.code = code
        self.message = message
        self.http_status = http_status

class ConfigError(ValueError):          # 第 34 课：配置值不合法
    """配置值不合法：给程序员看的明确报错"""
```

- `super().__init__(message)` 的意思是「先让父类把该做的做完」。`Exception` 会把 `message` 存起来，于是 `str(e)` 等于 `"消息太长"`。
- `issubclass(ServiceError, Exception)` 是 `True`，所以 `except Exception` 能接住它（输出第 ③ 段已验证）。
- `ConfigError` 继承 `ValueError` 而不是 `Exception`：因为「值不合法」本来就是 `ValueError` 的一种，这样调用方写 `except ValueError` 也能接住，写 `except ConfigError` 则更精确。

### 2.6 `@classmethod` 与 `@staticmethod`

| 装饰器 | 第一个参数 | 能访问什么 | 什么时候用 | 本课例子 |
|---|---|---|---|---|
| `@classmethod` | `cls`（类本身） | 类属性和 `cls(...)` 造对象 | 提供「另一种造对象的方式」或共用的校验工具 | `Config.from_env()`、`Config.from_cli()`、`Config.resolve()`、`Config._coerce()` |
| `@staticmethod` | 没有 `self` 也没有 `cls` | 只能用它自己的参数 | 纯工具函数，挂在类下面方便归类 | 第 32 课 `FeedbackAnalyzer.cosine(a, b)` |

`Temperature.from_fahrenheit(212)` 输出 `212°F → 100.0 °C`：注意它是**用类直接调**的，不用先造对象。为什么用 `cls(...)` 而不是写死 `Temperature(...)`？因为将来有子类 `class Celsius(Temperature)` 时，`Celsius.from_fahrenheit(212)` 造出来的会是 `Celsius` 对象，而不是写死的父类——这就是 `cls` 比类名灵活的地方。

### 2.7 小测（先自己答，答案在下方）

**小测 1**：`class A: x = 1`，然后 `a = A(); a.x = 2`。此时 `A.x` 和 `A().x` 分别是多少？

**小测 2**：`class B: items = []`，然后 `b1 = B(); b2 = B(); b1.items = ["a"]`（注意是**赋值**不是 append）。此时 `b2.items` 是什么？

**小测 3**：为什么 `self.requests += 1` 写在方法里能改到对象的状态，而 `requests += 1` 不行？

**答案 1**：`A.x` 是 `1`，`A().x` 也是 `1`。`a.x = 2` 只是给 `a` 新建了一个实例属性，遮住了类属性，没有改类属性。

**答案 2**：`[]`（空列表）。`b1.items = ["a"]` 是**赋值**，给 `b1` 新建了实例属性，没有动共享的那个类属性列表；而 `b1.items.append("a")` 才会串到 `b2`。

**答案 3**：`self.requests += 1` 是「读 `self.requests` → 加 1 → 写回 `self.requests`」，读写都落在对象自己的属性上；不写 `self.` 的 `requests += 1` 会被 Python 当成**局部变量**，先读后写，读的时候还没赋值 → `UnboundLocalError: cannot access local variable 'requests'`（第 33 课讲过的坑）。

---

## 三、第 2 站：配置分离——把写死的数字请出代码

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（3/6）](/images/lessons/py-tech-stack/34-unittest-03.webp)

### 3.1 先看第 33 课的「写死」长什么样

第 33 课有两个文件顶部写着这些：

```python
# day33_service.py
LOG_PATH = os.path.join(HERE, "服务日志.log")
MAX_TEXT = 200

# day33_server.py
SERVICE_NAME = "day33-chat"
MAX_BODY = 4096
PAGE_PATH = os.path.join(HERE, "day33_page.html")
ACCESS_LOG = os.path.join(HERE, "服务访问.log")
```

它们能跑，但带来三个麻烦：

1. **测试难写**：想验证「`MAX_TEXT` 改成 5 时 7 字问句会被拒」，只能改源码，或者把 200 改成全局变量再 monkey patch——测试之间互相污染。
2. **部署难改**：换台机器端口被占了、日志要写到别的盘，得改代码再重新发版；运维明明只是想「不改代码换端口」。
3. **没有单一事实来源**：同一个 `MAX_BODY` 在 `day33_check.py` 里又抄了一份 `4096`，改了一处忘了另一处就对不上。

配置分离的做法：**所有「一换机器就要改」的数字收进一个 `Config` 类**，代码里只写 `self.config.max_text`、`cfg.port`，不再出现魔法数字。

### 3.2 三层来源：默认值 < 环境变量 < 命令行

| 优先级 | 来源 | 写法示例 | 适合谁 |
|---|---|---|---|
| 低（兜底） | 默认值 | `Config.DEFAULTS` 里写死 | 开发本机，什么都不配也能跑 |
| 中 | 环境变量 | `SHOP_PORT=9000`、`SHOP_MAX_TEXT=50` | 运维 / 容器 / 定时任务，不改代码不改命令 |
| 高（最优先） | 命令行参数 | `--port 0`、`--max-text 50` | 这一次临时覆盖，手动跑脚本时用 |

「右边盖左边」：**命令行 > 环境变量 > 默认值**。一个配置项最终取哪一层，只看「更高优先级的那层有没有显式给值」。注意「显式给值」的边界：环境变量设成空串 `SHOP_PORT=` 当作没设；命令行没传这个参数就不出现在解析结果里。

本课的 8 个配置项（记住这张表，测试和作业都要用）：

| 配置项 | 默认值 | 环境变量名 | 命令行参数 | 校验规则 |
|---|---|---|---|---|
| `host` | `127.0.0.1` | `SHOP_HOST` | `--host` | 字符串 |
| `port` | `8765` | `SHOP_PORT` | `--port` | 整数 0~65535（0 = 系统挑空闲端口） |
| `max_text` | `200` | `SHOP_MAX_TEXT` | `--max-text` | 整数 1~100000 |
| `max_body` | `4096` | `SHOP_MAX_BODY` | `--max-body` | 整数 1~10000000 |
| `service_name` | `assistant34` | `SHOP_SERVICE_NAME` | `--service-name` | 字符串 |
| `log_path` | `code/服务日志34.log` | `SHOP_LOG_PATH` | `--log-path` | 字符串 |
| `access_log` | `code/服务访问34.log` | `SHOP_ACCESS_LOG` | `--access-log` | 字符串 |
| `page_path` | `code/day33_page.html` | `SHOP_PAGE_PATH` | `--page-path` | 字符串 |

**环境变量名怎么拼**：统一前缀 `SHOP_` + 配置项名字转大写。所以 `max_text` → `SHOP_MAX_TEXT`，`access_log` → `SHOP_ACCESS_LOG`。前缀的作用是防止和系统变量（比如 `PATH`、`TEMP`）撞名。

### 3.3 完整代码：`assistant34/config.py`

```python
# -*- coding: utf-8 -*-
"""
assistant34/config.py —— 第 34 课·第 1 站：配置分离

为什么要单独一个文件放配置？
    端口、上限、日志路径这些「一换机器就要改」的数字，如果散落在 service.py / server.py 里，
    改一次要翻三个文件，还容易漏。收进 Config 一个类之后：
        默认值  →  环境变量（SHOP_*）  →  命令行参数
    右边盖左边：命令行最优先，环境变量其次，都没给才用默认值。

优先级（低 → 高）：
    1. 默认值      Config.DEFAULTS（类属性，出厂设置）
    2. 环境变量    SHOP_PORT=9000 / SHOP_MAX_TEXT=50 / ...
    3. 命令行      --port 0 / --max-text 50 / ...

用法：
    cfg = Config()                              # 全用默认值
    cfg = Config(port=9000, max_text=50)        # 代码里直接改
    cfg = Config.from_env()                     # 默认值 + 环境变量
    cfg = Config.from_cli(["--port", "0"])      # 默认值 + 环境变量 + 命令行
    cfg, trace = Config.resolve(cli={"port": 0})  # 还要看「每个值到底来自哪一层」
"""
import argparse
import os

# ---- 两个目录：包目录（本文件所在）和它的上一级 code/ ----
PKG_DIR = os.path.dirname(os.path.abspath(__file__))      # .../code/assistant34
CODE_DIR = os.path.dirname(PKG_DIR)                        # .../code

ENV_PREFIX = "SHOP_"                                       # 环境变量统一前缀，免得和系统变量撞名

# 出厂设置：键名固定，顺序即打印顺序
DEFAULTS = {
    "host": "127.0.0.1",                                   # 只在本机监听
    "port": 8765,                                          # 端口（0 = 让系统挑一个空闲端口）
    "max_text": 200,                                       # 服务层：单条消息最多 200 字
    "max_body": 4096,                                      # HTTP 层：请求体最多 4096 字节
    "service_name": "assistant34",                         # 服务名（/api/health 里显示）
    "log_path": os.path.join(CODE_DIR, "服务日志34.log"),    # 业务日志
    "access_log": os.path.join(CODE_DIR, "服务访问34.log"),  # 访问日志
    "page_path": os.path.join(CODE_DIR, "day33_page.html"),  # 网页文件（沿用第 33 课的页面）
}

INT_KEYS = ("port", "max_text", "max_body")                # 这三个必须转成整数
LIMITS = {"port": (0, 65535), "max_text": (1, 100000), "max_body": (1, 10000000)}

class ConfigError(ValueError):
    """配置值不合法：给程序员看的明确报错（而不是等运行到一半才炸）"""

def parse_cli(argv=None):
    """命令行参数 → 只含「用户显式给了」的配置项（没给的键根本不出现）"""
    ap = argparse.ArgumentParser(
        prog="assistant34",
        description="配置来源：默认值 < 环境变量 SHOP_* < 命令行参数")
    ap.add_argument("--host", help="监听地址（默认 127.0.0.1）")
    ap.add_argument("--port", type=int, help="端口（0 = 让系统挑空闲端口）")
    ap.add_argument("--max-text", dest="max_text", type=int, help="单条消息最多多少字（默认 200）")
    ap.add_argument("--max-body", dest="max_body", type=int, help="请求体最多多少字节（默认 4096）")
    ap.add_argument("--service-name", dest="service_name", help="服务名（/api/health 显示）")
    ap.add_argument("--log-path", dest="log_path", help="业务日志文件路径")
    ap.add_argument("--access-log", dest="access_log", help="访问日志文件路径")
    ap.add_argument("--page-path", dest="page_path", help="首页 HTML 文件路径")
    ns = ap.parse_args(argv)
    return {k: v for k, v in vars(ns).items() if v is not None}

class Config:
    """一份配置 = 8 个实例属性；类属性 DEFAULTS 是出厂设置，谁都不许改它"""

    DEFAULTS = DEFAULTS            # 类属性：所有实例共用同一份「出厂设置」
    ENV_PREFIX = ENV_PREFIX
    INT_KEYS = INT_KEYS
    LIMITS = LIMITS

    def __init__(self, **overrides):
        # 第 1 步：先把出厂设置抄成「自己的」实例属性（每个对象一份，互不影响）
        for key, value in self.DEFAULTS.items():
            setattr(self, key, value)
        # 第 2 步：再把调用方给的覆盖项逐条校验后写进去
        for key, value in overrides.items():
            setattr(self, key, self._coerce(key, value, "构造参数"))

    # ---------- 校验 + 转型：所有入口都走这一关 ----------
    @classmethod
    def _coerce(cls, key, raw, source):
        if key not in cls.DEFAULTS:
            raise ConfigError("不认识的配置项：%s（可用：%s）" % (key, ", ".join(cls.DEFAULTS)))
        if key in cls.INT_KEYS:
            if isinstance(raw, bool):                      # True/False 也是 int 的子类，先挡掉
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            try:
                val = int(raw)
            except (TypeError, ValueError):
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            lo, hi = cls.LIMITS[key]
            if not (lo <= val <= hi):
                raise ConfigError("配置项 %s 超出范围 %d~%d，收到 %d（来自%s）" % (key, lo, hi, val, source))
            return val
        if not isinstance(raw, str):
            raise ConfigError("配置项 %s 必须是字符串，收到 %r（来自%s）" % (key, raw, source))
        return raw

    # ---------- 三层来源合成一份配置，并留下「每个值从哪来」的账 ----------
    @classmethod
    def resolve(cls, env=None, cli=None):
        """返回 (Config, trace)；trace 每行 = {key, default, env, cli, final, source}"""
        env = os.environ if env is None else env
        cli = cli or {}
        values, trace = {}, []
        for key, default in cls.DEFAULTS.items():
            env_key = cls.ENV_PREFIX + key.upper()
            env_raw = env.get(env_key)                     # 环境变量全是字符串
            cli_raw = cli.get(key)                         # 命令行没给就是 None
            if cli_raw is not None:                        # ① 命令行最优先
                raw, source = cli_raw, "命令行"
            elif env_raw not in (None, ""):                # ② 其次环境变量
                raw, source = env_raw, "环境变量 " + env_key
            else:                                          # ③ 最后默认值
                raw, source = default, "默认值"
            val = cls._coerce(key, raw, source)
            values[key] = val
            trace.append({
                "key": key, "default": default,
                "env": "—" if env_raw in (None, "") else env_raw,
                "cli": "—" if cli_raw is None else cli_raw,
                "final": val, "source": source,
            })
        return cls(**values), trace

    @classmethod
    def from_env(cls, env=None):
        """默认值 + 环境变量（不读命令行）"""
        return cls.resolve(env=env, cli={})[0]

    @classmethod
    def from_cli(cls, argv=None, env=None):
        """默认值 + 环境变量 + 命令行（优先级最高）"""
        return cls.resolve(env=env, cli=parse_cli(argv))[0]

    def as_dict(self):
        """导出成普通字典（打印、写日志、比较都方便）"""
        return {key: getattr(self, key) for key in self.DEFAULTS}

    def __repr__(self):
        return ("Config(host=%r, port=%r, max_text=%r, max_body=%r, service_name=%r)"
                % (self.host, self.port, self.max_text, self.max_body, self.service_name))
```

### 3.4 逐段拆解

#### ① 两个目录：`__file__` 的坑先说清

```python
PKG_DIR = os.path.dirname(os.path.abspath(__file__))   # .../code/assistant34
CODE_DIR = os.path.dirname(PKG_DIR)                    # .../code
```

- `__file__` 是「当前这个 .py 文件自己的路径」。`os.path.abspath` 把它变成绝对路径（防止你从别的目录启动时拿到相对路径）。
- 因为本文件已经搬进 `assistant34/` 包里了，所以 `__file__` 的上一级是**包目录**，再上一级才是 `code/`。
- 默认日志路径用 `os.path.join(CODE_DIR, "服务日志34.log")` 拼出来，**不是**写死的 `C:\Users\...`。换台电脑、换个用户名，路径自动跟着走——这就是为什么不用绝对路径字符串。

#### ② `DEFAULTS` 是类属性（出厂设置），实例属性是「抄一份」

```python
class Config:
    DEFAULTS = DEFAULTS

    def __init__(self, **overrides):
        for key, value in self.DEFAULTS.items():
            setattr(self, key, value)
        for key, value in overrides.items():
            setattr(self, key, self._coerce(key, value, "构造参数"))
```

- `**overrides` 是「任意个关键字参数」：`Config(port=9000, max_text=50)` 会变成 `overrides = {"port": 9000, "max_text": 50}`。
- `setattr(self, key, value)` 等价于 `self.key = value`（属性名是变量时只能用 `setattr`）。
- 第一个循环把出厂设置**逐个抄成实例属性**；第二个循环再把调用方显式给的覆盖项校验后写进去。所以 `Config(port=9000).max_text` 仍然是 200，而 `Config.DEFAULTS` 一个字节都没动。
- 这就是第 2 站开头讲的「类属性 vs 实例属性」的真实用法：`DEFAULTS` 当只读的出厂清单，真正被使用的是每个实例自己抄出来的那一份。

#### ③ `_coerce`：所有入口共用的「安检门」

```python
@classmethod
def _coerce(cls, key, raw, source):
    if key not in cls.DEFAULTS:
        raise ConfigError("不认识的配置项：%s（可用：%s）" % (key, ", ".join(cls.DEFAULTS)))
    if key in cls.INT_KEYS:
        if isinstance(raw, bool):
            raise ConfigError(...)
        try:
            val = int(raw)
        except (TypeError, ValueError):
            raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
        lo, hi = cls.LIMITS[key]
        if not (lo <= val <= hi):
            raise ConfigError("配置项 %s 超出范围 %d~%d，收到 %d（来自%s）" % (key, lo, hi, val, source))
        return val
    if not isinstance(raw, str):
        raise ConfigError("配置项 %s 必须是字符串，收到 %r（来自%s）" % (key, raw, source))
    return raw
```

四个要点：

1. **`source` 参数**：报错时能说清「这个错值是从哪来的」。实测报错原文：
   - `Config(prot=9000)` → `ConfigError: 不认识的配置项：prot（可用：host, port, max_text, ...）`
   - `SHOP_PORT=87o5` → `ConfigError: 配置项 port 必须是整数，收到 '87o5'（来自环境变量 SHOP_PORT）`
   - `Config(port=70000)` → `ConfigError: 配置项 port 超出范围 0~65535，收到 70000（来自构造参数）`
2. **为什么专门挡 `bool`**：Python 里 `isinstance(True, int)` 是 `True`（`bool` 是 `int` 的子类），不挡的话 `Config(max_text=True)` 会悄悄变成 `max_text=1`。这种「看着能跑其实意思错了」要不得。
3. **`int("50")` 能转，`int("87o5")` 不能转**：环境变量全是字符串，必须在配置层就转成整数并校验范围，不能等到服务跑起来才炸。
4. **`%r` 与 `%s` 的区别**：`%r` 给字符串加引号（`'87o5'`），一眼能看出是字符串；`%s` 直接打印内容。报错信息里用 `%r` 更清楚。

#### ④ `resolve`：三层合成 + 留一本「来源账」

```python
@classmethod
def resolve(cls, env=None, cli=None):
    env = os.environ if env is None else env
    cli = cli or {}
    ...
    for key, default in cls.DEFAULTS.items():
        env_key = cls.ENV_PREFIX + key.upper()
        env_raw = env.get(env_key)
        cli_raw = cli.get(key)
        if cli_raw is not None:
            raw, source = cli_raw, "命令行"
        elif env_raw not in (None, ""):
            raw, source = env_raw, "环境变量 " + env_key
        else:
            raw, source = default, "默认值"
        val = cls._coerce(key, raw, source)
        values[key] = val
        trace.append({...})
    return cls(**values), trace
```

- `env=None` 时默认读 `os.environ`（真实进程环境）；测试时传一个普通字典 `env={"SHOP_PORT": "9000"}`，**完全不碰真实环境**——这就是「可测试性」的设计。
- 判断顺序就是优先级顺序：先看 `cli_raw is not None`，再看环境变量 `not in (None, "")`，最后默认值。
- 返回两个东西：`Config` 实例 + `trace` 账本。`trace` 每一行记着 `key / default / env / cli / final / source`，给人和日志看「这个值到底从哪一层来」。第 34 课的手算和作业都靠它。
- 注意 `port=0` 是合法值（0 在 Python 里是假值），所以判断「命令行给没给」必须用 `is not None`，**不能用 `if cli_raw:`**——写成 `if cli_raw:` 的话 `--port 0` 会被当成没给，这是一个非常隐蔽的 bug。

#### ⑤ `parse_cli`：只返回「用户显式给了」的键

```python
def parse_cli(argv=None):
    ap = argparse.ArgumentParser(prog="assistant34", ...)
    ap.add_argument("--port", type=int, help="...")
    ap.add_argument("--max-text", dest="max_text", type=int, help="...")
    ...
    ns = ap.parse_args(argv)
    return {k: v for k, v in vars(ns).items() if v is not None}
```

- `argparse` 是标准库的命令行解析器。`--max-text` 里有短横线，不能直接当变量名，所以用 `dest="max_text"` 指定存成 `max_text`。
- 所有参数都不设 `default`（默认就是 `None`），最后 `if v is not None` 过滤掉没传的——这样 `parse_cli([])` 返回 `{}`，**不会把没传的参数当成「显式给了默认值」去盖掉环境变量**。如果把 argparse 的默认值写成 8765，那环境变量永远赢不了，因为 `cli.get("port")` 永远有值。
- `type=int` 让 argparse 自动把字符串转整数；传 `--port abc` 时 argparse 直接报错退出（退出码 2），轮不到 `_coerce`。

#### ⑥ `from_env` / `from_cli` / `as_dict` / `__repr__`

- `from_env(env)` = `resolve(env=env, cli={})[0]`：只吃默认值 + 环境变量。
- `from_cli(argv, env)` = `resolve(env=env, cli=parse_cli(argv))[0]`：三层全吃。
- `as_dict()`：导出成普通字典，方便打印、写日志、比较两份配置。
- `__repr__`：打印成 `Config(host='127.0.0.1', port=0, max_text=50, max_body=4096, service_name='assistant34')`，只显示最常改的 5 个字段，日志里不刷屏。

### 3.5 实跑：三层来源合成一张表

```python
# -*- coding: utf-8 -*-
"""
day34_config_demo.py —— 第 34 课：三层配置来源合成一张表（本机实测）

运行（在 code/ 目录下）：python day34_config_demo.py
"""
from assistant34.config import Config

cfg, trace = Config.resolve(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"},
                            cli={"port": 0})
print("配置项       默认值        环境变量       命令行     生效值     来源")
print("-" * 78)
for row in trace:
    print("%-12s %-13s %-14s %-10s %-10s %s" % (
        row["key"], row["default"], row["env"], row["cli"], row["final"], row["source"]))
print("-" * 78)
print(repr(cfg))
```

真实输出（`python day34_config_demo.py`）：

```text
配置项       默认值        环境变量       命令行     生效值     来源
------------------------------------------------------------------------------
host         127.0.0.1     —              —          127.0.0.1  默认值
port         8765          9000           0          0          命令行
max_text     200           50             —          50         环境变量 SHOP_MAX_TEXT
max_body     4096          —              —          4096       默认值
service_name assistant34   —              —          assistant34 默认值
log_path     C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\服务日志34.log —              —          C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\服务日志34.log 默认值
access_log   C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\服务访问34.log —              —          C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\服务访问34.log 默认值
page_path    C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\day33_page.html —              —          C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\day33_page.html 默认值
------------------------------------------------------------------------------
Config(host='127.0.0.1', port=0, max_text=50, max_body=4096, service_name='assistant34')
```

读这张表要横着看：

- `port` 一行：默认值 8765 → 环境变量 `SHOP_PORT=9000` → 命令行 `--port 0`，**最终生效 0，来源「命令行」**。
- `max_text` 一行：默认 200 → 环境变量 `SHOP_MAX_TEXT=50` → 命令行没给（`—`），**最终生效 50，来源「环境变量 SHOP_MAX_TEXT」**。
- `host`、`max_body`、路径几行：环境变量和命令行都是 `—`，**生效默认值，来源「默认值」**。
- 最后一行 `Config(...)` 是 `__repr__` 的输出，方便一眼确认最常改的 5 个字段。

> 记住：**优先级不是「谁后写谁赢」，而是「按层比：命令行 > 环境变量 > 默认值」**。同一层里同一配置项只可能有一个值，不存在「后写的环境变量覆盖先写的」。

### 3.6 手算：优先级链 4 条代表链

假设只关心 `port` 一个配置项，三种来源的「给 / 不给」理论上有 4 种组合（默认值总是存在，所以是环境变量 × 命令行 = 2 × 2）：

| 场景 | `SHOP_PORT` | `--port` | 生效端口 | 来源 |
|---|---|---|---|---|
| 全默认 | — | — | 8765 | 默认值 |
| 只给环境变量 | 9000 | — | 9000 | 环境变量 SHOP_PORT |
| 只给命令行 | — | 0 | 0 | 命令行 |
| 环境变量 + 命令行 | 9000 | 0 | 0 | 命令行 |

4 条链把「优先级规则」钉死了。那 8 个配置项一共有多少种组合？每个配置项有 3 种来源，所以是 `3^8 = 6561` 种——听起来多，但因为规则是同一条链，**只需要测 4 条代表链**就能证明规则对每个配置项都成立（`test_resolve_trace_records_source` 正是这么测的：一次传 8 项里的 3 项不同来源，验证每一行的 `source` 都对）。

### 3.7 英语小词表

| 英文 | 读音提示 | 含义 | 在本课哪里出现 |
|---|---|---|---|
| config / configuration | 康菲格 | 配置 | `config.py`、`Config` |
| default | 迪佛特 | 默认值 | `DEFAULTS`、`默认值` |
| override | 欧沃赖德 | 覆盖（用更高优先级的值盖掉低的） | `**overrides` |
| environment variable | 因外恩门特 瓦瑞额博 | 环境变量 | `SHOP_PORT` |
| prefix | 普瑞菲克斯 | 前缀 | `ENV_PREFIX = "SHOP_"` |
| coerce | 扣厄斯 | 强制转换（把字符串转成整数并校验） | `_coerce` |
| resolve | 瑞造夫 | 解析 / 合成最终结果 | `Config.resolve` |
| validate | 瓦利代特 | 校验 | `_coerce` 里的范围检查 |
| precedence | 普瑞西登斯 | 优先级 | 命令行 > 环境变量 > 默认值 |

### 3.8 小测

**小测 1**：不设任何环境变量，执行 `Config.from_cli(["--port", "0", "--max-text", "50"])`。`port`、`max_text`、`max_body` 分别是多少？来源分别是什么？

**小测 2**：环境变量 `SHOP_MAX_TEXT=5`，命令行传 `--max-text 4`，`max_text` 最终是多少？

**小测 3**：如果把 `resolve` 里的 `if cli_raw is not None:` 改成 `if cli_raw:`，会发生什么？举一个具体的出错例子。

**答案 1**：`port=0`（命令行）、`max_text=50`（命令行）、`max_body=4096`（默认值）。

**答案 2**：4。命令行优先级高于环境变量。

**答案 3**：`--port 0` 的 `cli_raw` 是 `0`，在 Python 里 `0` 是假值，`if cli_raw:` 会判成「没给命令行」，于是回落到环境变量或默认值 8765。而 `port=0` 是测试里最常用的写法（让系统挑空闲端口），改坏后所有 HTTP 测试都会试图绑定 8765，可能撞端口失败。

---

## 四、第 3 站：包（package）—— 把 9 个文件收进一个工具箱

### 4.1 模块 vs 包：先分清三个词

| 词 | 英文 | 是什么 | 例子 | 怎么用 |
|---|---|---|---|---|
| 模块 | module | **一个 `.py` 文件** | `config.py` | `import config` 或 `from config import Config` |
| 包 | package | **一个文件夹 + 里面的 `__init__.py`** | `assistant34/` | `import assistant34` 或 `from assistant34.config import Config` |
| 子包 | subpackage | 包里再套一个带 `__init__.py` 的文件夹 | `assistant34/tests/` | `from assistant34.tests import test_config` |

为什么文件夹里放一个 `__init__.py` 就算包？因为 Python 看到它，就知道「这个文件夹可以被 import，里面的模块名要带上包前缀」。`__init__.py` 本身也是模块，导入包时它会**自动先执行一次**——所以它适合当「门面」：把包里常用的东西集中导出，外面的人只记一个入口。

本课的包长这样（`assistant34/`）：

```text
code/
├── assistant34/                 ← 包（有 __init__.py）
│   ├── __init__.py              门面：导出 Config / ChatService / handle，__version__ = "2.0.0"
│   ├── config.py                配置分离
│   ├── data.py                  19 条消息 + 6 堆主题名（原 day32_data.py）
│   ├── router.py                前台导诊 8 条规则（原 day32_router.py）
│   ├── task.py                  办事专线（原 day32_task.py）
│   ├── feedback.py              反馈专线（原 day32_feedback.py）
│   ├── assistant.py             总调度 handle()（原 day32_assistant.py）
│   ├── service.py               ChatService：校验 / 兜底 / 记账
│   ├── server.py                HTTP 门面：make_server(config)
│   └── tests/                   测试子包（有 __init__.py）
│       ├── __init__.py
│       ├── test_config.py       15 个测试
│       ├── test_service.py      17 个测试
│       ├── test_http.py         24 个测试
│       └── test_regression.py   6 个测试
└── day34_*.py / day32_*.py / day33_*.py ...   ← 课上的演示脚本与老模块留在包外
```

### 4.2 相对导入：`from . import data as D` 里的点是什么意思

包里的模块互相引用，有两种写法：

| 写法 | 叫什么 | 例子 | 从哪里找 |
|---|---|---|---|
| `from . import data as D` | **相对导入** | 在 `assistant34/assistant.py` 里 | `.` = 当前包 `assistant34` → 找 `assistant34/data.py` |
| `from assistant34.config import Config` | **绝对导入** | 在 `tests/test_service.py` 里 | 从 `sys.path` 找到 `assistant34` 包 → 再找 `config` 模块 |

点号规则：

- `.` 一个点 = 当前包（自己所在的这一层）
- `..` 两个点 = 上一级包（如果包还套在更大的包里）
- 三个点以此类推。**相对导入不能超出最顶层包**，否则报 `ImportError: attempted relative import beyond top-level package`。

为什么包里推荐用相对导入？因为**包可以整体改名、整体挪位置**：哪天把 `assistant34/` 改名成 `shopbot/`，包内的 `from . import data` 一个字都不用改；如果写死了 `from assistant34 import data`，改名就要全文替换。第 12 课讲模块时说过「`import X` 是找文件，`from X import Y` 是只拿 Y」——这里的相对导入是同一个道理，只是「起点」从 `sys.path` 换成了「当前包」。

### 4.3 把 `day32_*` 搬进包：改了什么，没改什么

第 32 课有 5 个平级脚本。搬进包时，原则是**能不改就不改**——只动「导入」和「输出目录」这两类必须动的地方：

| 旧文件（`code/day32_*.py`） | 新位置（`assistant34/*.py`） | 改了什么 | 为什么必须改 |
|---|---|---|---|
| `day32_data.py` | `data.py` | 只改文件头说明 | 它不依赖任何模块，原样搬 |
| `day32_router.py` | `router.py` | `import day32_data as D` → `from . import data as D` | 平级模块名没了，要按包内相对导入找 |
| `day32_task.py` | `task.py` | `import day32_router as R` → `from . import router as R`；`import day32_data as D` → `from . import data as D` | 同上，两处 |
| `day32_feedback.py` | `feedback.py` | 文件末尾的延迟导入 `import day32_data as D` → 顶部 `from . import data as D` | 搬进包后可以正常放顶部，不再需要「延迟导入避免绕圈」 |
| `day32_assistant.py` | `assistant.py` | 4 行导入改相对导入；新增 `OUT_DIR = os.path.dirname(HERE)`，`batch()` 写报告改写到 `OUT_DIR` | `HERE = dirname(__file__)` 现在指向 `assistant34/` 包目录，报告若还按 `HERE` 写就会写进包里；用 `OUT_DIR` 写回上一级 `code/`，保持第 32 课产物路径不变 |

**为什么只搬 `day32_*` 这 5 个，不把 27 个老模块全搬进来？** 这是一个重要的工程判断，不是偷懒：

- `day32_*` 的依赖链一共 27 个模块（`day16_clean`、`day17_data`、`day18_data`、`day20_data`、`day30_data`、`day31_agent` …）。
- 其中 `day16_clean`、`day17_data`、`day18_data`、`day20_data`、`day21_data`、`day23_train` 等都用 `HERE = os.path.dirname(os.path.abspath(__file__))` 去读同目录的数据文件（`停用词.txt`、`留言/`、`标注留言.csv`、`团长留言80.csv`、`词向量23.json`）。它们一旦搬进子目录，`HERE` 变了，数据文件也得跟着搬，否则一运行就 `FileNotFoundError`。
- 正确做法是**分步重构**：这一轮先把「门面 + 新写的服务层」包化，老模块暂时留在 `code/` 里用绝对导入（`import day30_data as D30`）引用——只要运行目录是 `code/`，`sys.path[0]` 就包含 `code/`，绝对导入照样能跑。
- 等哪天要整体搬家，再单独做一轮「数据文件 + 路径常量一起搬」，并且有本课的回归测试兜底，改坏了立刻知道。

> 一句话记住：**重构要小步走，每步都能跑、都有测试兜底；不要在一步里同时搬 27 个文件 + 数据 + 导入。**

### 4.4 包的门面：`assistant34/__init__.py`

```python
# -*- coding: utf-8 -*-
"""
assistant34 —— 社区团购小助手（第 34 课重构版，包）

包的门面：外面的人只需要记住「from assistant34 import ...」，
不用关心里面谁依赖谁。__init__.py 的存在，就是告诉 Python：
「assistant34 这个文件夹是一个包，可以 import，也可以用相对导入。」

包里有什么（9 个文件）：
    config.py      配置分离：默认值 < 环境变量 SHOP_* < 命令行
    data.py        19 条混合消息 + 6 堆主题名（原 day32_data.py）
    router.py      前台导诊：8 条规则（原 day32_router.py）
    task.py        办事专线（原 day32_task.py）
    feedback.py    反馈专线（原 day32_feedback.py）
    assistant.py   总调度 handle()（原 day32_assistant.py）
    service.py     ChatService：校验 / 兜底 / 记账
    server.py      HTTP 门面：make_server(config)
    tests/         4 个测试模块，python -m unittest 一键跑

用法（在 code/ 目录下）：
    from assistant34 import Config, ChatService, handle
    from assistant34.server import make_server
"""
from .config import Config, ConfigError, DEFAULTS, parse_cli
from .service import ChatService, ServiceError
from .assistant import handle, evaluate, batch, get_feedback

__version__ = "2.0.0"          # 第 32 课是 v1.0（散装脚本），第 34 课包化后升 v2.0

__all__ = [
    "Config", "ConfigError", "DEFAULTS", "parse_cli",
    "ChatService", "ServiceError",
    "handle", "evaluate", "batch", "get_feedback",
    "__version__",
]
```

逐行看：

- `from .config import Config, ConfigError, DEFAULTS, parse_cli`：把子模块里的名字「提」到包这一层。于是外面既可以写 `from assistant34 import Config`，也可以写 `from assistant34.config import Config`，两种都对。
- `from .service import ChatService, ServiceError`：同理。
- `from .assistant import handle, evaluate, batch, get_feedback`：总调度也提上来。
- `__version__ = "2.0.0"`：第 32 课是散装 v1.0，第 34 课包化后升 v2.0。
- `__all__ = [...]`：控制 `from assistant34 import *` 时导出哪些名字。它不影响显式 `from assistant34 import Config`，只是声明「对外公开的清单」，同时也是给读代码的人看的目录。

**注意导入顺序**：`__init__.py` 里先导入 `.config`，再 `.service`，再 `.assistant`。`.service` 内部又 `from . import assistant as A`——这会不会循环？不会：Python 会先把 `assistant34` 放进 `sys.modules`，再依次执行；`service.py` 里的 `from . import assistant` 触发加载 `assistant.py`，`assistant.py` 依赖的是 `data / router / task / feedback`，它们都不反向依赖 `service`，所以链条是单向的。**如果两个模块互相 `from . import 对方`，就会撞上循环导入**（`ImportError: cannot import name ... (most likely due to a circular import)`）——这也是为什么 `feedback.py` 以前要把 `import day32_data` 放在文件末尾「延迟导入」。

### 4.5 包的身份证：实跑 `day34_inspect.py`

```python
# -*- coding: utf-8 -*-
"""
day34_inspect.py —— 第 34 课：包和模块的「身份证」

print 这些内置属性，就能看清：
    __name__     模块全名（带包前缀：assistant34.config）
    __package__  它属于哪个包（assistant34）
    __file__     它对应的 .py 文件在哪
    __path__     只有「包」才有：包的搜索路径列表
    __all__      from 包 import * 时导出哪些名字
运行（必须在 code/ 目录）：python day34_inspect.py
"""
import os
import sys

import assistant34
from assistant34 import config, router, service

print("当前工作目录：", os.getcwd())
print("sys.path[0]  ：", sys.path[0])
print()
print("assistant34 包的身份证：")
print("  __name__    =", assistant34.__name__)
print("  __package__ =", repr(assistant34.__package__))
print("  __file__    =", assistant34.__file__)
print("  __version__ =", assistant34.__version__)
print("  __all__     =", assistant34.__all__)
print("  有没有 __path__（包专属）？", hasattr(assistant34, "__path__"), "→", list(assistant34.__path__))
print()
for m in (config, router, service):
    print("%-28s __name__=%-22s __package__=%s" % (
        os.path.basename(m.__file__), m.__name__, m.__package__))
print()
print("包目录里的文件：")
pkg_dir = os.path.dirname(assistant34.__file__)
for name in sorted(os.listdir(pkg_dir)):
    full = os.path.join(pkg_dir, name)
    if os.path.isdir(full):
        print("  %-16s <子目录/子包>" % (name + "/"))
    else:
        print("  %-16s %d 字节" % (name, os.path.getsize(full)))
print()
print("测试目录里的文件：")
tests_dir = os.path.join(pkg_dir, "tests")
for name in sorted(os.listdir(tests_dir)):
    if name.endswith(".py"):
        print("  tests/" + name)
```

真实输出（`python day34_inspect.py`，必须在解压后的目录下跑）：

```text
当前工作目录： C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code
sys.path[0]  ： C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code

assistant34 包的身份证：
  __name__    = assistant34
  __package__ = 'assistant34'
  __file__    = C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\assistant34\__init__.py
  __version__ = 2.0.0
  __all__     = ['Config', 'ConfigError', 'DEFAULTS', 'parse_cli', 'ChatService', 'ServiceError', 'handle', 'evaluate', 'batch', 'get_feedback', '__version__']
  有没有 __path__（包专属）？ True → ['C:\\Users\\Administrator\\WorkBuddy AI\\spaces\\2026_12_07_08-51-40\\code\\assistant34']

config.py                    __name__=assistant34.config     __package__=assistant34
router.py                    __name__=assistant34.router     __package__=assistant34
service.py                   __name__=assistant34.service    __package__=assistant34

包目录里的文件：
  __init__.py      1562 字节
  assistant.py     10115 字节
  config.py        8284 字节
  data.py          8600 字节
  feedback.py      7739 字节
  router.py        9024 字节
  server.py        10863 字节
  service.py       6714 字节
  task.py          3327 字节
  tests/           <子目录/子包>

测试目录里的文件：
  tests/__init__.py
  tests/test_config.py
  tests/test_http.py
  tests/test_regression.py
  tests/test_service.py
```

逐条读：

- `sys.path[0] = ...\code`：Python 启动时把「当前目录」放在模块搜索路径的第一位。所以你在 `code/` 下运行，`import assistant34` 才找得到；换个目录就找不到（坑 3 会演示）。
- `assistant34.__name__ == 'assistant34'`，`__package__ == 'assistant34'`；而 `config.py` 的 `__name__ == 'assistant34.config'`，`__package__ == 'assistant34'`。**模块的 `__name__` 带包前缀**，这就是「它属于哪个包」的证据。
- `hasattr(assistant34, "__path__") == True`：**只有包才有 `__path__`**（一个列表，记录包的搜索路径）；普通模块没有这个属性。判断一个东西是包还是模块，看它有没有 `__path__` 就行。
- `__file__` 指向 `...\code\assistant34\__init__.py`，`__version__ = 2.0.0`，`__all__` 列出 11 个公开名字。
- 下面列出包目录里的文件与字节数：9 个 `.py` + `tests/` 子目录，和 4.1 的目录树对得上。

### 4.6 运行姿势：`python -m` 与「当前目录」

包化之后，启动方式也跟着变了，记住三条：

| 目的 | 正确命令（在 `code/` 下） | 错误命令 | 错误原因 |
|---|---|---|---|
| 跑配置演示 | `python day34_config_demo.py` | `python assistant34/config.py` | 配置文件本身没相对导入能跑，但包内模块（如 service.py）直接跑会报 `ImportError: attempted relative import with no known parent package` |
| 起网页服务 | `python -m assistant34.server --port 0` | `python assistant34/server.py` | 直接跑文件时 `__package__` 是 `None`，`from .config import ...` 找不到「当前包」 |
| 跑全部测试 | `python -m unittest discover -s assistant34/tests -t .` | 在别的目录跑 | `sys.path[0]` 不是 `code/`，`import assistant34` 报 `ModuleNotFoundError` |

`python -m 包.模块` 里的 `-m` 是「按模块方式运行」：Python 先把包加载好（执行 `__init__.py`），再把指定模块当 `__main__` 执行。所以 `__package__` 有值，相对导入才成立。真实启动横幅（`SHOP_PORT=0 SHOP_SERVICE_NAME=assistant34-smoke python -m assistant34.server`，端口由系统随机分配，每次不同）：

```text
社区团购小助手（assistant34）已启动
  网页：    http://127.0.0.1:9074/
  聊天：    POST http://127.0.0.1:9074/api/chat   请求体 {"text": "番茄还有货吗？"}
  健康检查：GET  http://127.0.0.1:9074/api/health
  上限：    max_text=200 字 / max_body=4096 字节
  访问日志：服务访问34.log
  服务日志：服务日志34.log
  按 Ctrl+C 停止
```

可以看到配置确实生效了：`SHOP_PORT=0` 让系统挑了随机端口（这次是 9074），`SHOP_SERVICE_NAME=assistant34-smoke` 改了服务名，启动横幅里的「上限：max_text=200 字 / max_body=4096 字节」来自默认配置。

### 4.7 英语小词表

| 英文 | 读音提示 | 含义 | 在本课哪里出现 |
|---|---|---|---|
| module | 摩久尔 | 模块（一个 .py 文件） | `config.py` |
| package | 帕克吉 | 包（文件夹 + `__init__.py`） | `assistant34/` |
| `__init__.py` | 因尼特 | 包的初始化文件，包的门面 | 导入包时自动执行 |
| relative import | 瑞勒提夫 因波特 | 相对导入 | `from . import data as D` |
| absolute import | 阿布索鲁特 因波特 | 绝对导入 | `from assistant34.config import Config` |
| `__name__` | 内姆 | 模块全名（带包前缀） | `assistant34.config` |
| `__package__` | 帕克吉 | 所属包的名称 | `assistant34` |
| `__path__` | 帕斯 | 包的搜索路径（只有包才有） | `hasattr(..., "__path__")` |
| circular import | 瑟Q勒 因波特 | 循环导入（A 导 B、B 又导 A） | `feedback.py` 以前延迟导入的原因 |

### 4.8 小测

**小测 1**：在 `assistant34/router.py` 里，`from . import data as D` 中的 `.` 指哪个目录？如果写成 `from .. import data as D` 会怎样？

**小测 2**：`python assistant34/service.py` 报 `ImportError: attempted relative import with no known parent package`，为什么？正确的替代命令是什么？

**小测 3**：`assistant34.__name__` 和 `assistant34.config.__name__` 分别是什么？`config` 模块有没有 `__path__`？

**答案 1**：`.` 指当前包 `assistant34`，所以找的是 `assistant34/data.py`。`..` 指上一级包，但 `assistant34` 已经是最顶层包，会报 `ImportError: attempted relative import beyond top-level package`。

**答案 2**：直接按文件路径运行时，Python 不知道它属于哪个包，`__package__` 是 `None`，相对导入没有「当前包」可参照。正确做法是 `python -m assistant34.service`（本课用 `python day34_service_demo.py` 调它，更简单）。

**答案 3**：`assistant34.__name__` 是 `'assistant34'`，`assistant34.config.__name__` 是 `'assistant34.config'`。`config` 是普通模块，没有 `__path__`（`hasattr(assistant34.config, "__path__")` 为 `False`）。

---

## 五、第 4 站：用类收拢服务层 `ChatService`

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（4/6）](/images/lessons/py-tech-stack/34-unittest-04.webp)

### 5.1 第 33 课的 `ChatService` 哪里不够好

第 33 课的 `ChatService` 已经是类了，但它还有三处「写死」：

```python
class ChatService:
    def __init__(self, handler=None, log_path=None):
        self.handler = handler or A.handle
        self.log_path = log_path or LOG_PATH
        ...
    def ask(self, text, mid=None):
        ...
        if len(text) > MAX_TEXT:            # 上限是模块级常量 200
```

- 上限 `MAX_TEXT` 是模块常量，不是实例属性：测试想测「上限 5 字」只能改全局变量。
- 服务名 `"day33-chat"` 写死在 `stats()` 里。
- 日志路径虽然能传，但和端口、页面路径、`MAX_BODY` 分散在各自文件顶部，没有统一出口。

重构后的 `ChatService` 只认一个 `Config`：

```python
class ChatService:
    def __init__(self, config=None, handler=None):
        self.config = config if config is not None else Config()
        self.handler = handler or A.handle
        self.max_text = self.config.max_text
        ...
```

### 5.2 完整代码：`assistant34/service.py`

```python
# -*- coding: utf-8 -*-
"""
assistant34/service.py —— 第 34 课·第 2 站：服务层（从 day33_service.py 重构而来）

和第 33 课相比只改三处（行为一字不改）：
    ① 配置从外面传进来：ChatService(config=Config(max_text=5, log_path=...))
       —— 上限、日志路径、服务名都不再写死，测试时可以给每个用例一份独立配置
    ② 依赖可替换：handler 默认仍是第 32 课的 handle，测试时可传一个「假 handler」
    ③ 日志记录器改名 assistant34.service（包化后名字跟着包走，两本账不串）

对外只有两个方法：
    ask(text, mid=None) → 永远返回统一形状的字典（ok=True 7 字段 / ok=False 6 字段）
    stats()             → 体检数字（requests / ok / errors / avg_ms / max_ms）
"""
import logging
import os
import time

from . import assistant as A
from .config import Config

logger = logging.getLogger("assistant34.service")

class ServiceError(Exception):
    """预料之中的错：带错误码（给程序）+ 中文说明（给人）+ HTTP 状态码"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)          # 让 str(e) 等于 message
        self.code = code                   # 给程序看：BAD_TYPE / EMPTY_TEXT / TOO_LONG
        self.message = message             # 给人看：一句中文
        self.http_status = http_status     # 给 HTTP 层看：400 / 413

class ChatService:
    """一个服务对象管所有请求：校验 → 调 handle → 记账 → 返回统一形状"""

    def __init__(self, config=None, handler=None):
        self.config = config if config is not None else Config()   # 没给就用默认配置
        self.handler = handler or A.handle          # 默认第 32 课小助手；测试时可换假函数
        self.max_text = self.config.max_text        # 从配置读上限（不写死 200）
        self.requests = 0                           # 一共来了多少单
        self.ok_count = 0                           # 办成了多少单
        self.error_count = 0                        # 拒了/崩了多少单
        self.elapsed = []                           # 每单耗时（毫秒）
        self._setup_logging()

    def _setup_logging(self):
        """日志只写文件，格式：时间 | 级别 | 记录器名 | 内容"""
        logger.setLevel(logging.INFO)
        logger.propagate = False                    # 不往上层传，避免重复打两遍
        for h in list(logger.handlers):             # 换日志文件前先把旧文件关掉
            logger.removeHandler(h)
            h.close()
        folder = os.path.dirname(self.config.log_path)
        if folder:
            os.makedirs(folder, exist_ok=True)      # 目录不存在就建，免得 FileHandler 报错
        fh = logging.FileHandler(self.config.log_path, mode="a", encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(fh)

    def ask(self, text, mid=None):
        """唯一入口：收到一句话 → 永远返回字典（ok=True 或 ok=False），绝不抛异常"""
        t0 = time.perf_counter()
        self.requests += 1
        rid = mid or ("W%04d" % self.requests)      # 请求编号：报障时报它，就能在日志里查这一单

        try:
            # ---------- 第 1 关：类型 ----------
            if not isinstance(text, str):
                raise ServiceError("BAD_TYPE",
                                   "text 必须是字符串，收到的是 %s" % type(text).__name__, 400)
            text = text.strip()                     # 去掉首尾空格/换行
            # ---------- 第 2 关：空 ----------
            if text == "":
                raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
            # ---------- 第 3 关：长度（上限来自配置） ----------
            if len(text) > self.max_text:
                raise ServiceError("TOO_LONG",
                                   "消息太长（%d 字），上限 %d 字" % (len(text), self.max_text), 413)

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
        return {"service": self.config.service_name, "requests": self.requests,
                "ok": self.ok_count, "errors": self.error_count,
                "avg_ms": round(avg, 2),
                "max_ms": round(max(self.elapsed), 2) if n else 0.0}

    def __repr__(self):
        return "<ChatService service=%s max_text=%d requests=%d>" % (
            self.config.service_name, self.max_text, self.requests)
```

### 5.3 逐段拆解

#### ① `__init__`：两个依赖都可以从外面传

```python
def __init__(self, config=None, handler=None):
    self.config = config if config is not None else Config()
    self.handler = handler or A.handle
    self.max_text = self.config.max_text
    self.requests = 0
    self.ok_count = 0
    self.error_count = 0
    self.elapsed = []
    self._setup_logging()
```

- **`config=None` 默认给 `Config()`**：不传配置时全用默认值（端口 8765 那套）；测试时传 `Config(max_text=5, log_path=临时文件)`，一个用例一份配置，互不干扰。
- **`handler=None` 默认给 `A.handle`**：`A` 是包里的 `assistant.py`（原第 32 课总调度）。测试时传 `echo_handler`（永远回 `收到：xxx`）或 `boom_handler`（永远抛异常），**不用真的加载第 16/17/18/20 课那套模型**就能测服务层的校验、兜底、记账。
- **`self.max_text = self.config.max_text`**：把配置里的上限抄成实例属性。之后 `ask()` 里用 `self.max_text`，不再有模块级 `MAX_TEXT` 常量。
- `requests / ok_count / error_count / elapsed` 全部是实例属性（记住第 2 站的教训：可变对象不能写成类属性）。
- `_setup_logging()` 在最后调用：日志路径来自 `self.config.log_path`。

#### ② 依赖注入（dependency injection）到底是什么意思

这个词听着唬人，其实就是：**别在类里面自己造依赖，让外面把依赖递进来**。

- 反面写法：`self.handler = A.handle`、`self.log_path = "服务日志34.log"` 写死在 `__init__` 里。想换？只能改类源码。
- 正面写法：`def __init__(self, config=None, handler=None)`，默认值保证「不传也能用」，参数保证「想换随时换」。

生活类比：咖啡机不该自己种咖啡豆，应该留一个豆仓口，想换什么豆子从口里倒进去。测试时倒「假豆子」（echo_handler），生产时倒「真豆子」（A.handle）。

本课用到的三种「注入」：

| 注入的东西 | 生产用 | 测试用 | 测什么 |
|---|---|---|---|
| `config` | `Config()` 默认配置 | `Config(max_text=5, log_path=临时路径)` | 上限/日志路径/服务名跟着配置走 |
| `handler` | `assistant34.assistant.handle` | `echo_handler` | 服务层逻辑（不用跑模型，快） |
| `handler` | `assistant34.assistant.handle` | `boom_handler` | 500 兜底与堆栈只进日志 |
| `service`（给 server） | `ChatService(config=cfg)` | 自定义 `ChatService` | HTTP 层与业务层解耦 |

#### ③ `_setup_logging`：目录不存在就建

```python
folder = os.path.dirname(self.config.log_path)
if folder:
    os.makedirs(folder, exist_ok=True)
fh = logging.FileHandler(self.config.log_path, mode="a", encoding="utf-8")
```

- 以前日志路径固定在 `code/` 下，目录一定存在；现在路径来自配置，用户可能传一个还不存在的子目录（比如 `logs/2026/服务.log`），不建目录的话 `FileHandler` 直接抛 `FileNotFoundError`。
- `exist_ok=True`：目录已存在也不报错。
- 其余和第 33 课一样：`logger.setLevel(logging.INFO)`、`logger.propagate = False`、换文件前先 `removeHandler + close`、格式 `%(asctime)s | %(levelname)-8s | %(name)s | %(message)s`。
- 日志记录器名字从 `"day33.service"` 改成 `"assistant34.service"`：包化之后名字跟着包走，两本账（业务日志 vs 访问日志）不会串。

#### ④ `ask`：三段 try/except 一行没改，只把 200 换成 `self.max_text`

```python
if len(text) > self.max_text:
    raise ServiceError("TOO_LONG",
                       "消息太长（%d 字），上限 %d 字" % (len(text), self.max_text), 413)
```

- 成功返回 7 个字段：`ok / rid / code / route / intent / reply / elapsed_ms`。
- 被拒（`ServiceError`）返回 6 个字段：`ok / rid / code / error / http_status / elapsed_ms`，记 WARNING。
- 崩溃（其他 `Exception`）返回 6 个字段：`code="INTERNAL"`、`http_status=500`，`error` 里只有请求编号和一句人话，**堆栈只进日志**（`logger.exception` 自动带 Traceback）。
- 这三段是第 33 课验证过的行为，本课**一个字不改**——重构的纪律就是「只动该动的，别顺手改逻辑」。回归测试会证明结果逐字相同。

#### ⑤ `stats()` 与 `__repr__`

- `stats()` 里的 `"service"` 从写死的 `"day33-chat"` 改成 `self.config.service_name`，所以测试里把 `service_name` 设成 `"assistant34-test"` 后，`/api/health` 和 `/api/stats` 都会显示这个名字——这本身就是「配置生效」的证据。
- 新增 `__repr__`，打印 `svc` 时直接看到服务名、上限、已处理单数。

### 5.4 实跑：`day34_service_demo.py`

```python
# -*- coding: utf-8 -*-
"""
day34_service_demo.py —— 第 34 课：用重构后的 ChatService 跑 4 种输入（本机实测）

运行（在 code/ 目录下）：python day34_service_demo.py
"""
from assistant34.config import Config
from assistant34.service import ChatService

cfg = Config()                       # 全用默认值（日志写到 code/服务日志34.log）
svc = ChatService(config=cfg)
for c in ["番茄还有货吗？", "", 123, "长" * 201]:
    r = svc.ask(c)
    print("[%s] ok=%-5s code=%-10s elapsed_ms=%s" % (r["rid"], r["ok"], r["code"], r["elapsed_ms"]))
print(repr(svc))
print(svc.stats())
```

真实输出（`python day34_service_demo.py`）：

```text
[W0001] ok=True  code=OK         elapsed_ms=0.1
[W0002] ok=False code=EMPTY_TEXT elapsed_ms=0.0
[W0003] ok=False code=BAD_TYPE   elapsed_ms=0.0
[W0004] ok=False code=TOO_LONG   elapsed_ms=0.0
<ChatService service=assistant34 max_text=200 requests=4>
{'service': 'assistant34', 'requests': 4, 'ok': 1, 'errors': 3, 'avg_ms': 0.03, 'max_ms': 0.09}
```

读输出：

- `W0001` 问「番茄还有货吗？」→ `ok=True code=OK`，耗时 0.1 毫秒。
- `W0002` 空串 → `EMPTY_TEXT`；`W0003` 数字 123 → `BAD_TYPE`；`W0004` 201 字 → `TOO_LONG`。
- `repr(svc)` 显示 `<ChatService service=assistant34 max_text=200 requests=4>`。
- `stats()`：`requests=4 ok=1 errors=3`，`avg_ms` 和 `max_ms` 每次跑会略有不同（机器负载不同），**只看数量级，不要把某一次的小数当定论**。
- 日志写到了 `code/服务日志34.log`（默认配置的 `log_path`），可以打开看四行 `rid=W0001 …` 到 `rid=W0004 …`。

### 5.5 第 5 站：HTTP 门面跟着改 `assistant34/server.py`

`server.py` 的协议逻辑（五关：路径 404 → Content-Length 411/413 → UTF-8 400 → JSON 400 → 服务层）和第 33 课**完全一样**，只改「常量从哪来」和「服务器怎么造」。完整代码：

```python
# -*- coding: utf-8 -*-
"""
assistant34/server.py —— 第 34 课·第 3 站：HTTP 门面（从 day33_server.py 重构而来）

和第 33 课相比只改一处：所有写死的常量（端口、MAX_BODY、页面路径、访问日志路径、服务名）
全部从 Config 读；make_server 的签名从 4 个参数收成 1 个 Config + 可选的 service。

    make_server(config)            用配置起一个服务（port=0 → 系统挑空闲端口）
    make_server(config, service)   注入一个现成的 ChatService（测试常用）

接口不变：
    GET  /              网页（day33_page.html）
    GET  /api/health    健康检查 {"ok": true, "service": "assistant34", ...}
    GET  /api/stats     体检数字
    POST /api/chat      请求体 {"text": "番茄还有货吗？"} → 200 / 400 / 413 / 500

跑法（在 code/ 目录下）：
    python -m assistant34.server --port 8765
    python -m assistant34.server --port 8765 --boom
    SHOP_PORT=9000 python -m assistant34.server      # 环境变量也能改端口
"""
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import Config, parse_cli
from .service import ChatService

access = logging.getLogger("assistant34.http")

def setup_access_log(path):
    """访问日志：方法、路径、状态码、请求编号、耗时"""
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

class ChatHandler(BaseHTTPRequestHandler):
    server_version = "Assistant34/2.0"
    service = None                    # 由 make_server 注入：一个 ChatService 实例
    config = None                     # 由 make_server 注入：一份 Config 实例

    # ---------- 小工具 ----------
    def log_message(self, fmt, *args):
        """关掉 http.server 默认往屏幕打的日志，改由 _log_access 写进 logger"""
        pass

    def _log_access(self, status, rid="-", note=""):
        ms = (time.perf_counter() - self._t0) * 1000
        access.info("%s %s -> %d rid=%s %.1fms %s",
                    self.command, self.path, status, rid, ms, note)

    def _send_json(self, status, obj, allow=None, rid="-"):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))   # 字节数，不是字数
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
        """HTTP 层最后兜底：连处理请求的代码都崩了，也回一个 500 JSON"""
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
                with open(self.config.page_path, encoding="utf-8") as f:
                    self._send_html(200, f.read())
            elif path == "/api/health":
                self._send_json(200, {"ok": True, "service": self.config.service_name,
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

            # 1) 读 Content-Length（上限来自配置 max_body）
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
            if n > self.config.max_body:
                self._send_json(413, {"ok": False, "code": "TOO_LARGE",
                                      "error": "请求体 %d 字节，上限 %d 字节" % (n, self.config.max_body)})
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
    allow_reuse_address = False      # Windows 端口坑：关掉，被占直接 WinError 10048

def make_server(config=None, service=None):
    """造一个服务器对象（还没开始接客）。config.port=0 表示让系统挑空闲端口。"""
    cfg = config if config is not None else Config()
    setup_access_log(cfg.access_log)
    svc = service if service is not None else ChatService(config=cfg)
    # 用 type() 现场造一个子类，把「这一个」服务和配置挂成类属性 —— 每个服务器互相独立
    handler_cls = type("BoundChatHandler", (ChatHandler,), {"service": svc, "config": cfg})
    httpd = ChatHTTPServer((cfg.host, cfg.port), handler_cls)
    httpd.config = cfg
    httpd.service = svc
    return httpd

def _boom(rid, text):
    """--boom 演示用：不管问什么都抛异常，用来看 500 兜底"""
    raise RuntimeError("模拟后端崩溃（--boom 演示用）")

def main(argv=None):
    argv = list(os.sys.argv[1:] if argv is None else argv)
    boom = "--boom" in argv                        # --boom 不是配置项，先摘出去
    cli = parse_cli([a for a in argv if a != "--boom"])
    cfg, _trace = Config.resolve(cli=cli)          # 默认值 < 环境变量 < 命令行
    svc = ChatService(config=cfg, handler=_boom) if boom else ChatService(config=cfg)
    try:
        httpd = make_server(cfg, service=svc)
    except OSError as e:
        print("启动失败：端口 %d 用不了 → %s: %s" % (cfg.port, type(e).__name__, e))
        print("换个端口试试：python -m assistant34.server --port %d" % (cfg.port + 1))
        return
    real_port = httpd.server_address[1]
    print("社区团购小助手（assistant34）已启动" + ("（--boom 崩溃演示模式）" if boom else ""))
    print("  网页：    http://%s:%d/" % (cfg.host, real_port))
    print("  聊天：    POST http://%s:%d/api/chat   请求体 {\"text\": \"番茄还有货吗？\"}" % (cfg.host, real_port))
    print("  健康检查：GET  http://%s:%d/api/health" % (cfg.host, real_port))
    print("  上限：    max_text=%d 字 / max_body=%d 字节" % (cfg.max_text, cfg.max_body))
    print("  访问日志：%s" % os.path.basename(cfg.access_log))
    print("  服务日志：%s" % os.path.basename(cfg.log_path))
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

#### 改了哪三处（对照表）

| 第 33 课 `day33_server.py` | 第 34 课 `assistant34/server.py` | 为什么改 |
|---|---|---|
| 模块常量 `SERVICE_NAME / MAX_BODY / PAGE_PATH / ACCESS_LOG` | 全部从 `self.config.service_name / max_body / page_path / access_log` 读 | 配置分离，测试可以传 `max_body=10` 验证 413 |
| `make_server(host="127.0.0.1", port=8765, service=None, access_log=None)` | `make_server(config=None, service=None)` | 4 个参数收成 1 个 `Config` 对象 + 可选 `service`，调用方不再记参数顺序 |
| `main()` 里 `argparse` 自己定义 `--host / --port` | `main()` 只额外认 `--boom`，其余参数交给 `config.parse_cli` + `Config.resolve` | 配置项只在一个地方定义，环境变量自动生效 |
| `ChatHandler` 读模块全局常量 | `ChatHandler` 读类属性 `self.config`（由 `make_server` 用 `type()` 注入） | 每个服务器实例有自己的配置，测试里同时起多个服务器互不干扰 |

#### 关键片段 1：`make_server` 用 `type()` 现场造子类

```python
def make_server(config=None, service=None):
    cfg = config if config is not None else Config()
    setup_access_log(cfg.access_log)
    svc = service if service is not None else ChatService(config=cfg)
    handler_cls = type("BoundChatHandler", (ChatHandler,), {"service": svc, "config": cfg})
    httpd = ChatHTTPServer((cfg.host, cfg.port), handler_cls)
    httpd.config = cfg
    httpd.service = svc
    return httpd
```

- `type("BoundChatHandler", (ChatHandler,), {"service": svc, "config": cfg})`：动态造一个 `ChatHandler` 的子类，把「这一个」`svc` 和 `cfg` 挂成类属性。`http.server` 每来一个请求都会新建一个 handler 实例（`Handler(self.rfile, ...)`），所以不能把配置放在 handler 实例上，要放在**类**上或者 `httpd` 上。
- `httpd.config = cfg`、`httpd.service = svc` 也存一份在服务器对象上，方便测试里直接读 `srv.server_address[1]`、`srv.service.requests`。
- `allow_reuse_address = False` 保留第 33 课的 Windows 端口坑修复：端口被占直接 `WinError 10048`，不会悄悄绑到同一个端口。

#### 关键片段 2：`main()` 把 `--boom` 摘出去，其余交给配置层

```python
def main(argv=None):
    argv = list(os.sys.argv[1:] if argv is None else argv)
    boom = "--boom" in argv
    cli = parse_cli([a for a in argv if a != "--boom"])
    cfg, _trace = Config.resolve(cli=cli)
    svc = ChatService(config=cfg, handler=_boom) if boom else ChatService(config=cfg)
    ...
```

- `--boom` 是「演示模式开关」，不是配置项，所以先从 `argv` 里摘掉，剩下的交给 `parse_cli`。如果你直接把 `--boom` 传给 `parse_cli`，argparse 会报 `unrecognized arguments: --boom`。
- `Config.resolve(cli=cli)` 不传 `env`，默认读 `os.environ`，所以 `SHOP_PORT=0 python -m assistant34.server` 生效；同时命令行 `--port 0` 优先级更高。
- `--help` 打印的 8 个参数就是 `parse_cli` 里定义的那 8 个，和 3.2 的表一一对应。

### 5.6 英语小词表

| 英文 | 读音提示 | 含义 | 在本课哪里出现 |
|---|---|---|---|
| dependency injection | 迪彭登西 因杰克申 | 依赖注入：依赖从外面传进来 | `ChatService(config, handler)` |
| inject | 因杰克特 | 注入 | `make_server` 注入 `service` / `config` |
| handler | 汉德勒 | 处理函数 / 处理器 | `handler=echo_handler` |
| stub / fake | 斯达布 / 费克 | 测试用的假替身 | `echo_handler`、`boom_handler` |
| fixture | 菲克瑟 | 夹具：测试前准备好的环境 | `setUp` 里建临时目录与配置 |
| refactor | 瑞法克特 | 重构：不改外部行为，改内部结构 | 本课主题 |
| regression | 瑞格瑞申 | 回归（原来好的别改坏） | `test_regression.py` |

### 5.7 小测

**小测 1**：`ChatService(config=Config(max_text=5), handler=echo_handler)` 收到「番茄还有货吗？」（7 字）返回什么？收到「番茄还有」（4 字）呢？

**小测 2**：为什么不直接在 `ChatService.__init__` 里写 `self.handler = A.handle`，而要留一个 `handler=None` 参数？

**小测 3**：`make_server` 里为什么用 `type(...)` 造 `ChatHandler` 的子类，而不是把 `svc` 存成 `ChatHandler.service = svc` 的全局类属性？

**答案 1**：7 字返回 `ok=False, code="TOO_LONG", http_status=413, error="消息太长（7 字），上限 5 字"`；4 字放行，返回 `ok=True`、`intent="echo"`、`reply="收到：番茄还有"`。

**答案 2**：为了可测试、可替换。写死 `A.handle` 后，测服务层的校验/兜底/记账就必须加载第 16/17/18/20 课那套模型（慢，而且结果受模型影响）；留参数后测试传 `echo_handler` 或 `boom_handler` 就能单独测服务层。

**答案 3**：全局类属性是「所有服务器共用一个」——测试里同时起两个服务器（比如正常服务器 + `--boom` 服务器）时，后建的会把先建的 `service` 覆盖掉。用 `type()` 为每个服务器单独造一个子类，各自的 `service` / `config` 互不干扰。

---

## 六、第 6 站：`unittest` 自动化测试——让质检单会亮红灯

### 6.1 第 33 课的 55 项自检，问题到底在哪

`day33_check.py` 的写法是：

```python
RESULTS = []

def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append((name, ok))
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", name, ...))

check("C12 201 字 → TOO_LONG 413", r7["code"] == "TOO_LONG" and r7["http_status"] == 413, r7)
...
print("自检结果：%d / %d 项通过" % (ok, len(RESULTS)))
if ok != len(RESULTS):
    raise SystemExit(1)
```

它已经很不错了（最后有 `SystemExit(1)`），但和 `unittest` 比还有 6 个差距：

| 能力 | `day33_check.py`（手写 if/print） | `unittest` |
|---|---|---|
| 一条失败会不会让整批停 | 不会，继续跑完 | 不会，继续跑完 |
| 失败时打印什么 | 只有你 `detail` 里塞的东西 | 自动打印**期望值 vs 实际值**、文件行号、完整回溯 |
| 区分「断言失败」和「测试自己炸了」 | 不区分，都是 FAIL | 区分 `FAIL`（AssertionError）与 `ERROR`（其他异常） |
| 只跑一部分 | 得改脚本或加 if | `python -m unittest 模块.类.方法` 精确挑 |
| 每个测试的环境隔离 | 全脚本共享一个 `tmp` 目录 | `setUp` / `tearDown` 每个方法自动跑一次 |
| 退出码 | 手写 `raise SystemExit(1)` | 有失败自动退出 1，全过退出 0 |
| 和编辑器 / CI 对接 | 自己解析 print | 标准格式，VS Code / PyCharm / GitHub Actions 原生识别 |

### 6.2 `unittest` 的五个核心概念

| 概念 | 英文 | 是什么 | 本课例子 |
|---|---|---|---|
| 测试用例类 | `TestCase` | 继承 `unittest.TestCase` 的类，里面装一组相关测试 | `TestConfigDefaults`、`TestHttp` |
| 测试方法 | test method | 类里**以 `test` 开头**的方法，一个方法 = 一个测试 | `test_port_out_of_range` |
| 断言 | assertion | `self.assertEqual(a, b)` 之类：不成立就抛 `AssertionError` | 全课 167 个断言 |
| 夹具 | fixture | `setUp` / `tearDown`（每个方法前后）、`setUpClass` / `tearDownClass`（整个类前后） | `TestServiceBase.setUp` 建临时目录 |
| 运行器 | test runner | 发现测试、执行、统计、打印结果的程序 | `python -m unittest discover ...` |

三条铁律：

1. **方法名必须以 `test` 开头**，否则运行器不认（`test_01_pass` 可以，`check_01` 不行）。
2. **文件名默认必须是 `test*.py`**，否则 `discover` 找不到（坑 9 会演示 `Ran 0 tests`）。
3. **一个测试方法只测一件事**：失败了你能立刻知道是哪件事坏了；一个方法里塞 10 件事，第一件失败后面就不跑了，反而漏信息。

### 6.3 完整演示：`day34_unittest_basics.py`

```python
# -*- coding: utf-8 -*-
"""
day34_unittest_basics.py —— 第 34 课·第 2 站：unittest 长什么样

第 33 课的自检是「一串 if + print」：坏了也只会打印 FAIL，程序照样退出 0，
不能挑着跑、不能只看失败项、别人也不敢信「全过了」。
unittest 是标准库自带的「自动质检流水线」：
    ① 一个测试 = 一个继承 unittest.TestCase 的类里的一个 test_ 开头的方法
    ② 断言（assertEqual / assertTrue / assertRaises / assertIn …）不成立 → 抛 AssertionError
    ③ 运行器自动统计：Ran N tests / OK / FAILED (failures=?, errors=?)
    ④ 有失败时退出码 = 1（CI、定时任务靠它判断要不要报警）

本文件故意放了 1 个失败、1 个报错、1 个跳过，用来看真实的红字长什么样。
运行：python day34_unittest_basics.py
"""
import unittest

class TestDemo(unittest.TestCase):
    """演示 5 种结局：通过 / 失败 / 报错 / 跳过 / 子测试"""

    def test_01_pass(self):
        """会通过：断言成立"""
        self.assertEqual(1 + 1, 2)
        self.assertTrue("番茄" in "番茄还有货吗？")
        self.assertAlmostEqual(0.1 + 0.2, 0.3, places=9)     # 浮点数用 almost

    def test_02_assert_raises(self):
        """会通过：断言「这段代码确实抛了某种异常」"""
        with self.assertRaises(ValueError):
            int("不是数字")

    def test_03_fail(self):
        """会失败：期望 3 实际 2 → FAIL（AssertionError）"""
        self.assertEqual(1 + 1, 3)

    def test_04_error(self):
        """会报错：测试代码自己炸了 → ERROR（ZeroDivisionError）"""
        x = 1 / 0

    @unittest.skip("演示：这条先不跑，运行器会记成 skipped")
    def test_05_skipped(self):
        self.assertEqual(1, 1)

    def test_06_subtests(self):
        """子测试：一个方法里循环检查多组数据，失败的会单独报出是哪一组"""
        cases = [("番茄还有货吗？", 7), ("苹果和鸡蛋哪个便宜？", 10)]
        for text, n in cases:
            with self.subTest(text=text):
                self.assertEqual(len(text), n)

if __name__ == "__main__":
    # exit=False：演示脚本，红字照打但脚本本身正常结束（真实测试别加 exit=False）
    unittest.main(verbosity=2, exit=False)
```

真实输出（`python day34_unittest_basics.py`，故意放了 1 个失败、1 个报错、1 个跳过）：

```text
test_01_pass (__main__.TestDemo.test_01_pass)
会通过：断言成立 ... ok
test_02_assert_raises (__main__.TestDemo.test_02_assert_raises)
会通过：断言「这段代码确实抛了某种异常」 ... ok
test_03_fail (__main__.TestDemo.test_03_fail)
会失败：期望 3 实际 2 → FAIL（AssertionError） ... FAIL
test_04_error (__main__.TestDemo.test_04_error)
会报错：测试代码自己炸了 → ERROR（ZeroDivisionError） ... ERROR
test_05_skipped (__main__.TestDemo.test_05_skipped) ... skipped '演示：这条先不跑，运行器会记成 skipped'
test_06_subtests (__main__.TestDemo.test_06_subtests)
子测试：一个方法里循环检查多组数据，失败的会单独报出是哪一组 ... ok

======================================================================
ERROR: test_04_error (__main__.TestDemo.test_04_error)
会报错：测试代码自己炸了 → ERROR（ZeroDivisionError）
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\day34_unittest_basics.py", line 39, in test_04_error
    x = 1 / 0
        ~~^~~
ZeroDivisionError: division by zero

======================================================================
FAIL: test_03_fail (__main__.TestDemo.test_03_fail)
会失败：期望 3 实际 2 → FAIL（AssertionError）
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\day34_unittest_basics.py", line 35, in test_03_fail
    self.assertEqual(1 + 1, 3)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^
AssertionError: 2 != 3

----------------------------------------------------------------------
Ran 6 tests in 0.003s

FAILED (failures=1, errors=1, skipped=1)
```

### 6.4 读懂这份输出

- 前 6 行是每个测试的结果：`ok` / `FAIL` / `ERROR` / `skipped '原因'`。
- `ERROR: test_04_error` 下面给出 `ZeroDivisionError: division by zero` 和出错行号——这是**测试自己炸了**（`1 / 0`），不是断言失败。
- `FAIL: test_03_fail` 下面给出 `AssertionError: 2 != 3`：`self.assertEqual(1 + 1, 3)` 的期望是 3，实际是 2。`~~~^^^` 是 Python 3.11+ 的定位波浪线，直接指出哪个表达式算出了 2。
- 最后三行：
  ```text
  Ran 6 tests in 0.003s
  FAILED (failures=1, errors=1, skipped=1)
  ```
  - `Ran 6 tests`：一共跑了 6 个测试方法（跳过的 `test_05` 也算在「发现」里）。
  - `failures=1`：断言失败 1 个；`errors=1`：测试自己抛异常 1 个；`skipped=1`：跳过 1 个。
  - 只要 `failures` 或 `errors` 大于 0，总结就是 `FAILED`，进程退出码 = 1（真实测试不加 `exit=False` 时）。

**FAIL 与 ERROR 的区别**（考试常考）：

| | FAIL（失败） | ERROR（错误） |
|---|---|---|
| 触发 | 断言不成立 → `AssertionError` | 测试代码抛了别的异常（`ZeroDivisionError`、`KeyError`、`TypeError`…） |
| 含义 | 程序行为**不符合预期**（可能是 bug，也可能期望写错了） | 测试**自己没法跑完**（环境坏了、代码写错了、依赖没准备好） |
| 例子 | `assertEqual(1 + 1, 3)` → `AssertionError: 2 != 3` | `x = 1 / 0` → `ZeroDivisionError` |
| 先查什么 | 先确认「期望值」是不是写错，再查被测代码 | 先查测试的夹具/导入/拼写，再查被测代码 |

### 6.5 常用断言速查表

| 断言 | 含义 | 失败时的提示 | 本课哪里用 |
|---|---|---|---|
| `assertEqual(a, b)` | `a == b` | `AssertionError: a != b` | 绝大多数值比较 |
| `assertNotEqual(a, b)` | `a != b` | `AssertionError: a == b` | 少用 |
| `assertTrue(x)` / `assertFalse(x)` | `bool(x)` 为真 / 假 | `AssertionError: False is not true` | `r["ok"]` |
| `assertIn(a, b)` | `a in b`（子串 / 成员） | `AssertionError: 'x' not found in '...'` | 检查回复里含某段文字 |
| `assertNotIn(a, b)` | `a not in b` | `AssertionError: 'x' unexpectedly found` | 500 响应体不含 `Traceback` |
| `assertIsNone(x)` / `assertIsNotNone(x)` | 是不是 `None` | — | — |
| `assertGreaterEqual(a, b)` | `a >= b` | `AssertionError: 0.1 not greater than or equal to 0.2` | 耗时 `>= 0`、端口 `>= 1024` |
| `assertAlmostEqual(a, b, places=9)` | 四舍五入到小数点后 9 位相等 | 显示差值 | 浮点数比较（`0.1 + 0.2 ≈ 0.3`） |
| `assertRaises(异常类)` | 配合 `with`：这段代码必须抛这种异常 | 不抛就 FAIL | `with self.assertRaises(ConfigError):` |
| `with self.subTest(x=...)` | 一个方法里循环多组数据，失败的单独报 | 标出是哪一组 | `day34_unittest_basics.py` 第 6 个测试 |

浮点数为什么不能直接 `assertEqual(0.1 + 0.2, 0.3)`？因为二进制小数存不下 0.1 和 0.2，`0.1 + 0.2` 实际是 `0.30000000000000004`——和第 17 课「余弦自比 = 1.0000000000000002」是同一个原因。

### 6.6 夹具（fixture）：`setUp` 与 `setUpClass` 的区别

| 方法 | 什么时候跑 | 跑几次 | 本课用途 |
|---|---|---|---|
| `setUp(self)` | 每个 `test_` 方法**之前** | 每个方法 1 次 | `TestServiceBase`：每个测试新建临时目录 + 独立 `Config` + `ChatService` |
| `tearDown(self)` | 每个 `test_` 方法**之后**（不管成功失败） | 每个方法 1 次 | 关日志 handler、删临时目录 |
| `setUpClass(cls)` | 整个测试类开始前，只跑 1 次 | 每个类 1 次 | `TestHttp`：起一台真服务器，24 个测试共用 |
| `tearDownClass(cls)` | 整个测试类结束后，只跑 1 次 | 每个类 1 次 | `shutdown` + `server_close` + 删临时目录 |

选哪个？**「贵且可以共用」的放 `setUpClass`（起服务器、加载大模型），「每个测试要独立一份」的放 `setUp`（临时日志文件、计数器）**。本课 `TestServiceBase` 用 `setUp`，是因为每个测试都要一份干净的 `ChatService`（`requests` 从 0 开始、日志文件独立）；`TestHttp` 用 `setUpClass`，是因为起服务器相对慢，而且 24 个 HTTP 测试共用一台服务器互不影响（`/api/stats` 的计数断言写成 `requests == ok + errors` 而不是写死数字，就是为了容忍前面测试留下的计数）。

`tearDown` 里为什么要手动 `removeHandler + close`？Windows 上只要日志文件还被 `FileHandler` 打开着，`shutil.rmtree` 就会报 `PermissionError`。这是第 33 课踩过的坑，测试里必须收尾。

### 6.7 四个测试模块（完整代码）

#### ① `assistant34/tests/test_config.py`（15 个测试 / 45 个断言）

```python
# -*- coding: utf-8 -*-
"""
test_config.py —— 配置分离的测试：默认值 / 环境变量 / 命令行 三层，谁盖谁

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_config -v
"""
import os
import unittest

from assistant34.config import Config, ConfigError, DEFAULTS, ENV_PREFIX, parse_cli

class TestConfigDefaults(unittest.TestCase):
    """第 1 组：出厂设置长什么样"""

    def test_defaults_values(self):
        """不传任何参数 → 8 个默认值全部就位"""
        cfg = Config()
        self.assertEqual(cfg.host, "127.0.0.1")
        self.assertEqual(cfg.port, 8765)
        self.assertEqual(cfg.max_text, 200)
        self.assertEqual(cfg.max_body, 4096)
        self.assertEqual(cfg.service_name, "assistant34")
        self.assertTrue(cfg.log_path.endswith("服务日志34.log"))
        self.assertTrue(cfg.access_log.endswith("服务访问34.log"))
        self.assertTrue(cfg.page_path.endswith("day33_page.html"))
        self.assertEqual(len(cfg.as_dict()), 8)

    def test_env_prefix_constant(self):
        """环境变量前缀固定是 SHOP_，大小写按「前缀+配置项大写」拼"""
        self.assertEqual(ENV_PREFIX, "SHOP_")
        self.assertEqual(Config.ENV_PREFIX, "SHOP_")
        self.assertEqual(Config.DEFAULTS, DEFAULTS)

    def test_instance_attr_isolated(self):
        """实例属性各管各的：改 a 不影响 b，更不许改到类属性 DEFAULTS"""
        a = Config()
        b = Config()
        a.port = 9999                       # 直接改实例属性
        self.assertEqual(b.port, 8765)      # b 不受影响
        self.assertEqual(Config.DEFAULTS["port"], 8765)   # 出厂设置没被污染
        self.assertEqual(Config().port, 8765)

    def test_as_dict_roundtrip(self):
        """as_dict() 导出的字典可以原样喂回 Config(**...)"""
        cfg = Config(port=9001, max_text=50)
        again = Config(**cfg.as_dict())
        self.assertEqual(cfg.as_dict(), again.as_dict())

class TestConfigValidation(unittest.TestCase):
    """第 2 组：不合法的配置要当场报错，不能等运行到一半才炸"""

    def test_unknown_key_raises(self):
        """写了不认识的配置项 → ConfigError，并提示可用项"""
        with self.assertRaises(ConfigError) as ctx:
            Config(prot=9000)               # 手滑把 port 拼成 prot
        self.assertIn("不认识的配置项", str(ctx.exception))
        self.assertIn("port", str(ctx.exception))

    def test_bad_int_from_env(self):
        """环境变量全是字符串：SHOP_PORT=87o5 转不了整数 → 明确报错并指出是哪来的"""
        with self.assertRaises(ConfigError) as ctx:
            Config.from_env(env={"SHOP_PORT": "87o5"})
        msg = str(ctx.exception)
        self.assertIn("port", msg)
        self.assertIn("87o5", msg)
        self.assertIn("SHOP_PORT", msg)

    def test_port_out_of_range(self):
        """端口范围 0~65535：70000 被拒，0 合法（系统挑空闲端口）"""
        with self.assertRaises(ConfigError):
            Config(port=70000)
        self.assertEqual(Config(port=0).port, 0)

    def test_bool_is_not_int(self):
        """True 在 Python 里也是 int，配置层要专门挡掉"""
        with self.assertRaises(ConfigError):
            Config(max_text=True)

    def test_max_text_zero_rejected(self):
        """上限至少是 1：max_text=0 会把所有消息都判太长"""
        with self.assertRaises(ConfigError):
            Config(max_text=0)

class TestConfigSources(unittest.TestCase):
    """第 3 组：三层来源的优先级 —— 命令行 > 环境变量 > 默认值"""

    def test_env_overrides_default(self):
        """只给环境变量 → 环境变量赢过默认值"""
        cfg = Config.from_env(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"})
        self.assertEqual(cfg.port, 9000)
        self.assertEqual(cfg.max_text, 50)
        self.assertEqual(cfg.max_body, 4096)        # 没设的仍用默认值

    def test_cli_beats_env(self):
        """环境变量说 9000，命令行说 0 → 命令行赢"""
        cfg = Config.resolve(env={"SHOP_PORT": "9000"},
                             cli={"port": 0})[0]
        self.assertEqual(cfg.port, 0)

    def test_resolve_trace_records_source(self):
        """trace 账本：每个值都要写清「默认值 / 环境变量 / 命令行」"""
        cfg, trace = Config.resolve(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"},
                                    cli={"port": 0})
        rows = {r["key"]: r for r in trace}
        self.assertEqual(len(trace), 8)
        self.assertEqual(rows["port"]["source"], "命令行")
        self.assertEqual(rows["port"]["env"], "9000")
        self.assertEqual(rows["port"]["final"], 0)
        self.assertEqual(rows["max_text"]["source"], "环境变量 SHOP_MAX_TEXT")
        self.assertEqual(rows["max_text"]["final"], 50)
        self.assertEqual(rows["host"]["source"], "默认值")
        self.assertEqual(cfg.host, "127.0.0.1")

    def test_from_cli_parses_argv(self):
        """命令行字符串 → 整数转换 + 短横线转下划线（--max-body → max_body）"""
        cfg = Config.from_cli(["--port", "0", "--max-body", "10", "--service-name", "demo"],
                              env={})
        self.assertEqual(cfg.port, 0)
        self.assertEqual(cfg.max_body, 10)
        self.assertEqual(cfg.service_name, "demo")

    def test_parse_cli_only_given_keys(self):
        """parse_cli 只返回「用户显式给了」的键，没给的键不出现（这样才不盖掉环境变量）"""
        self.assertEqual(parse_cli(["--port", "0"]), {"port": 0})
        self.assertEqual(parse_cli([]), {})

    def test_empty_env_value_treated_as_missing(self):
        """环境变量设成空串（SHOP_PORT=）等于没设，回落到默认值"""
        cfg = Config.from_env(env={"SHOP_PORT": ""})
        self.assertEqual(cfg.port, 8765)

if __name__ == "__main__":
    unittest.main(verbosity=2)
```

拆解：

- `TestConfigDefaults`：默认值 8 项、前缀常量、**实例隔离**（改 `a.port` 不影响 `b` 也不影响 `DEFAULTS`）、`as_dict` 往返。
- `TestConfigValidation`：拼错配置项、环境变量不是整数、端口越界、`True` 不是合法整数、`max_text=0` 被拒。
- `TestConfigSources`：环境变量赢默认值、命令行赢环境变量、`trace` 账本每行来源正确、`--max-body` 转成 `max_body`、`parse_cli([]) == {}`、空环境变量当没设。
- `with self.assertRaises(ConfigError) as ctx:` 的 `ctx.exception` 就是捕获到的异常对象，可以接着 `assertIn` 检查报错文案——**不只测「抛了错」，还测「错得说得清」**。

#### ② `assistant34/tests/test_service.py`（17 个测试 / 53 个断言）

```python
# -*- coding: utf-8 -*-
"""
test_service.py —— 服务层 ChatService 的测试（对应第 33 课自检 C 组 18 项）

核心套路：
    setUp()    每个测试方法前跑一次：新建临时目录 + 一份独立 Config + 一个 ChatService
    tearDown() 每个测试方法后跑一次：关掉日志文件、删掉临时目录（测试之间互不污染）
    每个 test_ 方法只验证一件事；失败时 unittest 会精确告诉你「哪一条、期望什么、实际什么」

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_service -v
"""
import os
import shutil
import tempfile
import unittest

from assistant34.config import Config
from assistant34.service import ChatService, ServiceError

OK_KEYS = {"ok", "rid", "code", "route", "intent", "reply", "elapsed_ms"}
FAIL_KEYS = {"ok", "rid", "code", "error", "http_status", "elapsed_ms"}

def boom_handler(rid, text):
    """假 handler：一被调用就抛异常，用来测 500 兜底"""
    raise RuntimeError("模拟后端崩溃")

def echo_handler(rid, text):
    """假 handler：不管说什么都回同一句话，用来测「依赖可替换」"""
    return {"id": rid, "route": "task", "intent": "echo", "reply": "收到：" + text}

class TestServiceBase(unittest.TestCase):
    """公共夹具：临时日志 + 独立配置（上限用默认 200）"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="assistant34_test_")
        self.log_path = os.path.join(self.tmp, "服务日志.log")
        self.cfg = Config(log_path=self.log_path,
                          access_log=os.path.join(self.tmp, "服务访问.log"),
                          service_name="assistant34-test")
        self.svc = ChatService(config=self.cfg)

    def tearDown(self):
        # 先让 logging 松开文件句柄，Windows 上才能删掉临时目录
        import logging
        lg = logging.getLogger("assistant34.service")
        for h in list(lg.handlers):
            lg.removeHandler(h)
            h.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

class TestServiceOk(TestServiceBase):
    """第 1 组：正常办成的单子"""

    def test_ok_task_shape(self):
        """办事问句：返回 7 个字段、ok=True、code=OK、编号 W0001"""
        r = self.svc.ask("番茄还有货吗？")
        self.assertEqual(set(r), OK_KEYS)
        self.assertTrue(r["ok"])
        self.assertEqual(r["code"], "OK")
        self.assertEqual(r["rid"], "W0001")
        self.assertEqual(r["route"], "task")
        self.assertEqual(r["intent"], "stock_check")
        self.assertIn("查库存(番茄)", r["reply"])
        self.assertGreaterEqual(r["elapsed_ms"], 0)

    def test_ok_feedback_025(self):
        """反馈留言 025：走反馈线，判成差评（第 18 课那条经典错例，重构后结果不变）"""
        r = self.svc.ask("包装结实，苹果一个没压坏，放心。")
        self.assertTrue(r["ok"])
        self.assertEqual(r["route"], "feedback")
        self.assertIn("已登记为【差评】", r["reply"])
        self.assertIn("好评 -18.078 / 差评 -17.085", r["reply"])
        self.assertIn("堆1", r["reply"])

    def test_handler_can_be_replaced(self):
        """依赖注入：传一个假 handler，不用真的跑第 32 课模型也能测服务层"""
        svc = ChatService(config=self.cfg, handler=echo_handler)
        r = svc.ask("随便一句话")
        self.assertTrue(r["ok"])
        self.assertEqual(r["intent"], "echo")
        self.assertEqual(r["reply"], "收到：随便一句话")

class TestServiceRejects(TestServiceBase):
    """第 2 组：预料之中的错（ServiceError → 400 / 413）"""

    def test_bad_type(self):
        """数字 123 → BAD_TYPE 400（不让 AttributeError 漏出去）"""
        r = self.svc.ask(123)
        self.assertEqual(set(r), FAIL_KEYS)
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "BAD_TYPE")
        self.assertEqual(r["http_status"], 400)
        self.assertIn("int", r["error"])

    def test_none_is_bad_type(self):
        """None 也是类型不对 → BAD_TYPE"""
        self.assertEqual(self.svc.ask(None)["code"], "BAD_TYPE")

    def test_empty_text(self):
        """空串 → EMPTY_TEXT 400"""
        r = self.svc.ask("")
        self.assertEqual((r["code"], r["http_status"]), ("EMPTY_TEXT", 400))
        self.assertEqual(r["error"], "消息不能为空")

    def test_spaces_only_is_empty(self):
        """全空格：先 strip 再判 → 还是 EMPTY_TEXT"""
        self.assertEqual(self.svc.ask("   ")["code"], "EMPTY_TEXT")

    def test_boundary_200_ok(self):
        """边界值：正好 200 字 → 放行（用假 handler 避免真模型跑长文本）"""
        svc = ChatService(config=self.cfg, handler=echo_handler)
        r = svc.ask("长" * 200)
        self.assertTrue(r["ok"])

    def test_too_long_201(self):
        """边界值：201 字 → TOO_LONG 413，报错里写明字数和上限"""
        r = self.svc.ask("长" * 201)
        self.assertEqual((r["code"], r["http_status"]), ("TOO_LONG", 413))
        self.assertEqual(r["error"], "消息太长（201 字），上限 200 字")

    def test_max_text_comes_from_config(self):
        """上限跟着配置走：max_text=5 时 7 字问句被拒、4 字放行"""
        cfg = Config(max_text=5, log_path=self.log_path, service_name="assistant34-test")
        svc = ChatService(config=cfg, handler=echo_handler)
        r_long = svc.ask("番茄还有货吗？")       # 7 字
        r_ok = svc.ask("番茄还有")              # 4 字
        self.assertEqual(r_long["code"], "TOO_LONG")
        self.assertEqual(r_long["error"], "消息太长（7 字），上限 5 字")
        self.assertTrue(r_ok["ok"])

class TestServiceInternal(TestServiceBase):
    """第 3 组：没预料到的错（Exception → 500 INTERNAL）与记账"""

    def test_internal_500_hides_traceback(self):
        """handler 崩溃 → INTERNAL 500；给用户只留请求编号，不给 Traceback"""
        svc = ChatService(config=self.cfg, handler=boom_handler)
        r = svc.ask("随便说点什么")
        self.assertEqual(set(r), FAIL_KEYS)
        self.assertEqual((r["code"], r["http_status"]), ("INTERNAL", 500))
        self.assertIn("W0001", r["error"])
        self.assertNotIn("Traceback", r["error"])

    def test_crash_stack_only_in_log(self):
        """堆栈只进日志：ERROR + rid=W0001 crash RuntimeError + Traceback"""
        svc = ChatService(config=self.cfg, handler=boom_handler)
        svc.ask("随便说点什么")
        with open(self.log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("ERROR", text)
        self.assertIn("rid=W0001 crash RuntimeError: 模拟后端崩溃", text)
        self.assertIn("Traceback (most recent call last)", text)

    def test_rid_increments(self):
        """请求编号一单一号：W0001 → W0002 → W0003，也可以手动指定 mid"""
        self.assertEqual(self.svc.ask("番茄还有货吗？")["rid"], "W0001")
        self.assertEqual(self.svc.ask("")["rid"], "W0002")
        self.assertEqual(self.svc.ask("苹果和鸡蛋哪个便宜？", mid="ADHOC")["rid"], "ADHOC")

    def test_stats_counts(self):
        """stats 记账：2 成 3 败，requests=5，service 名来自配置"""
        self.svc.ask("番茄还有货吗？")
        self.svc.ask("苹果和鸡蛋哪个便宜？")
        self.svc.ask("")
        self.svc.ask(123)
        self.svc.ask("长" * 201)
        st = self.svc.stats()
        self.assertEqual((st["requests"], st["ok"], st["errors"]), (5, 2, 3))
        self.assertEqual(st["service"], "assistant34-test")
        self.assertGreaterEqual(st["avg_ms"], 0)
        self.assertGreaterEqual(st["max_ms"], st["avg_ms"] - 1e-9)

    def test_log_lines_written(self):
        """业务日志：成功记 INFO 带 route/rid，被拒记 WARNING 带错误码"""
        self.svc.ask("番茄还有货吗？")
        self.svc.ask("")
        with open(self.log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("INFO", text)
        self.assertIn("rid=W0001 ok route=task intent=stock_check chars=7", text)
        self.assertIn("WARNING", text)
        self.assertIn("rid=W0002 fail code=EMPTY_TEXT http=400", text)

    def test_repr(self):
        """__repr__：打印对象时一眼看清是哪个服务、上限多少、处理了几单"""
        self.svc.ask("番茄还有货吗？")
        self.assertEqual(repr(self.svc), "<ChatService service=assistant34-test max_text=200 requests=1>")

class TestServiceError(unittest.TestCase):
    """第 4 组：自定义异常 ServiceError 本身"""

    def test_fields(self):
        """三个字段：code 给程序 / message 给人 / http_status 给 HTTP 层"""
        e = ServiceError("TOO_LONG", "消息太长", 413)
        self.assertEqual((e.code, e.message, e.http_status), ("TOO_LONG", "消息太长", 413))
        self.assertEqual(str(e), "消息太长")
        self.assertIsInstance(e, Exception)

if __name__ == "__main__":
    unittest.main(verbosity=2)
```

拆解：

- 顶部定义了 `OK_KEYS`（7 字段）和 `FAIL_KEYS`（6 字段），用 `self.assertEqual(set(r), OK_KEYS)` 一次断言「字段不多不少」。为什么不用 `<=`（子集）？因为多出字段也是 bug（接口契约变了），必须严格相等。
- `TestServiceBase.setUp` 每个测试建一个临时目录 `tempfile.mkdtemp(prefix="assistant34_test_")`，配置里 `log_path` 指向临时文件——**测试不会往 `code/` 里写垃圾，也不会互相踩日志**。
- `test_ok_feedback_025` 用第 18 课那条经典错例「包装结实，苹果一个没压坏，放心。」验证重构后结果不变：`已登记为【差评】（好评 -18.078 / 差评 -17.085）`、归入堆 1。
- `test_boundary_200_ok` 和 `test_too_long_201` 是**边界值成对测试**：200 放行、201 拒绝，差 1 个字符行为翻转。
- `test_max_text_comes_from_config` 证明「上限不是写死的 200」：`Config(max_text=5)` 时 7 字被拒（`消息太长（7 字），上限 5 字`）、4 字放行。
- `test_internal_500_hides_traceback` 与 `test_crash_stack_only_in_log` 一个查响应（不含 Traceback、带 rid），一个查日志（含 ERROR、`rid=W0001 crash RuntimeError`、`Traceback (most recent call last)`）。

#### ③ `assistant34/tests/test_http.py`（24 个测试 / 50 个断言）

```python
# -*- coding: utf-8 -*-
"""
test_http.py —— HTTP 门面的测试（对应第 33 课自检 D/E/F 组）

真的起服务器、真的发 HTTP 请求：
    setUpClass()    整个类只跑一次：临时目录 + Config(port=0) + make_server + 后台线程
    tearDownClass() 整个类结束时：shutdown → server_close → 删临时目录
    端口写 0，让操作系统挑一个空闲端口，所以永远不会和别的程序撞端口。

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_http -v
"""
import http.client as httpclient
import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from assistant34.config import Config
from assistant34.server import make_server
from assistant34.service import ChatService

def http(method, port, path, payload=None, raw=None, timeout=10):
    """发一个请求 → (状态码, 小写响应头字典, 响应体文字)；4xx/5xx 也当普通响应返回"""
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
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            h = {k.lower(): v for k, v in r.headers.items()}
            return r.status, h, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        h = {k.lower(): v for k, v in e.headers.items()}
        return e.code, h, e.read().decode("utf-8")

def start_server(cfg, service=None):
    """起一个后台服务器 → (httpd, 端口)"""
    httpd = make_server(cfg, service=service)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port

class TestHttp(unittest.TestCase):
    """主服务器：端口 0，上限用默认（max_text=200 / max_body=4096）"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="assistant34_http_")
        cls.cfg = Config(port=0,
                         log_path=os.path.join(cls.tmp, "服务日志.log"),
                         access_log=os.path.join(cls.tmp, "服务访问.log"),
                         service_name="assistant34-test")
        cls.svc = ChatService(config=cls.cfg)
        cls.httpd, cls.port = start_server(cls.cfg, service=cls.svc)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        import logging
        for name in ("assistant34.service", "assistant34.http"):
            lg = logging.getLogger(name)
            for h in list(lg.handlers):
                lg.removeHandler(h)
                h.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---------- 正常路径 ----------
    def test_01_port_assigned(self):
        """port=0 → 系统分配了一个 >=1024 的空闲端口"""
        self.assertGreaterEqual(self.port, 1024)

    def test_02_health(self):
        """GET /api/health → 200，服务名来自 Config"""
        s, h, b = http("GET", self.port, "/api/health")
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertTrue(d["ok"])
        self.assertEqual(d["service"], "assistant34-test")

    def test_03_index_html(self):
        """GET / → 200 text/html，返回第 33 课那张网页"""
        s, h, b = http("GET", self.port, "/")
        self.assertEqual(s, 200)
        self.assertTrue(h["content-type"].startswith("text/html"))
        self.assertIn("<title>社区团购小助手 · 网页版</title>", b)

    def test_04_chat_task(self):
        """POST /api/chat 正常问句 → 200，route=task，查库存(番茄)"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertTrue(d["ok"])
        self.assertEqual(d["route"], "task")
        self.assertIn("查库存(番茄)", d["reply"])
        self.assertEqual(h["content-type"], "application/json; charset=utf-8")

    def test_05_content_length_is_bytes(self):
        """响应头 Content-Length = 响应体的 UTF-8 字节数（不是字符数）"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})
        self.assertEqual(int(h["content-length"]), len(b.encode("utf-8")))

    def test_06_chat_feedback(self):
        """POST /api/chat 反馈留言 → 200，route=feedback，判好评"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "苹果很新鲜，价格便宜，满意。"})
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertEqual(d["route"], "feedback")
        self.assertIn("好评", d["reply"])

    def test_07_stats(self):
        """GET /api/stats → 200，字段齐全且计数 >= 0"""
        s, h, b = http("GET", self.port, "/api/stats")
        d = json.loads(b)
        self.assertEqual(s, 200)
        self.assertEqual(d["service"], "assistant34-test")
        self.assertGreaterEqual(d["requests"], 1)
        self.assertEqual(d["requests"], d["ok"] + d["errors"])

    # ---------- 400 系列 ----------
    def test_10_empty_text(self):
        """空串 → 400 EMPTY_TEXT"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": ""})
        self.assertEqual((s, json.loads(b)["code"]), (400, "EMPTY_TEXT"))

    def test_11_bad_type(self):
        """text 是数字 → 400 BAD_TYPE"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": 123})
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_TYPE"))

    def test_12_missing_text_field(self):
        """缺 text 字段 → 400 BAD_REQUEST"""
        s, h, b = http("POST", self.port, "/api/chat", {"content": "你好"})
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_REQUEST"))

    def test_13_bad_json(self):
        """请求体不是 JSON → 400 BAD_JSON"""
        s, h, b = http("POST", self.port, "/api/chat", raw="你好".encode("utf-8"))
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_JSON"))

    def test_14_bad_encoding(self):
        """GBK 字节不是合法 UTF-8 → 400 BAD_ENCODING"""
        s, h, b = http("POST", self.port, "/api/chat", raw='{"text":"你好"}'.encode("gbk"))
        self.assertEqual((s, json.loads(b)["code"]), (400, "BAD_ENCODING"))

    # ---------- 413 / 411 / 404 / 405 ----------
    def test_20_body_too_large(self):
        """请求体 4547 字节 > 4096 → HTTP 层就拦：413 TOO_LARGE"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "长" * 1500})
        self.assertEqual((s, json.loads(b)["code"]), (413, "TOO_LARGE"))

    def test_21_text_too_long(self):
        """201 字 = 603 字节：过了 HTTP 层，被服务层判 413 TOO_LONG"""
        s, h, b = http("POST", self.port, "/api/chat", {"text": "长" * 201})
        self.assertEqual((s, json.loads(b)["code"]), (413, "TOO_LONG"))

    def test_22_missing_content_length(self):
        """不带 Content-Length 的裸请求 → 411 LENGTH_REQUIRED"""
        conn = httpclient.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/chat")
        conn.putheader("Content-Type", "application/json")
        conn.endheaders()
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        status = resp.status
        conn.close()
        self.assertEqual((status, json.loads(body)["code"]), (411, "LENGTH_REQUIRED"))

    def test_23_bad_content_length(self):
        """Content-Length 不是数字 → 400 BAD_LENGTH"""
        conn = httpclient.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.putrequest("POST", "/api/chat")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", "abc")
        conn.endheaders()
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        status = resp.status
        conn.close()
        self.assertEqual((status, json.loads(body)["code"]), (400, "BAD_LENGTH"))

    def test_24_not_found(self):
        """GET 不存在的地址 → 404 NOT_FOUND"""
        s, h, b = http("GET", self.port, "/api/nope")
        self.assertEqual((s, json.loads(b)["code"]), (404, "NOT_FOUND"))

    def test_25_get_chat_405(self):
        """GET /api/chat → 405 且 Allow: POST"""
        s, h, b = http("GET", self.port, "/api/chat")
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "POST")
        self.assertEqual(json.loads(b)["code"], "METHOD_NOT_ALLOWED")

    def test_26_post_health_405(self):
        """POST /api/health → 405 且 Allow: GET"""
        s, h, b = http("POST", self.port, "/api/health", {})
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "GET")

    def test_27_put_405(self):
        """PUT /api/chat → 405 且 Allow: GET, POST"""
        s, h, b = http("PUT", self.port, "/api/chat", {})
        self.assertEqual(s, 405)
        self.assertEqual(h.get("allow"), "GET, POST")

    # ---------- 并发 ----------
    def test_30_concurrency(self):
        """5 线程 × 3 次 = 15 个并发请求全部 200，并且全部计入 stats"""
        before = self.svc.requests
        with ThreadPoolExecutor(max_workers=5) as ex:
            codes = list(ex.map(
                lambda i: http("POST", self.port, "/api/chat", {"text": "番茄还有货吗？"})[0],
                range(15)))
        self.assertEqual(codes, [200] * 15)
        self.assertEqual(self.svc.requests - before, 15)

class TestHttpBoom(unittest.TestCase):
    """500 兜底 + 配置改上限：各起一个临时小服务器，用完就关"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="assistant34_boom_")

    def tearDown(self):
        import logging
        for name in ("assistant34.service", "assistant34.http"):
            lg = logging.getLogger(name)
            for h in list(lg.handlers):
                lg.removeHandler(h)
                h.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _cfg(self, **kw):
        base = dict(port=0,
                    log_path=os.path.join(self.tmp, "服务日志.log"),
                    access_log=os.path.join(self.tmp, "服务访问.log"),
                    service_name="assistant34-test")
        base.update(kw)
        return Config(**base)

    def test_boom_500_then_next_ok(self):
        """后端崩溃 → 500 INTERNAL，响应体无 Traceback；下一条正常请求仍 200；堆栈只进日志"""
        cfg = self._cfg()
        log_path = cfg.log_path

        def flaky(rid, text):
            if "崩溃" in text:
                raise RuntimeError("模拟后端崩溃")
            from assistant34.assistant import handle
            return handle(rid, text)

        svc = ChatService(config=cfg, handler=flaky)
        httpd, port = start_server(cfg, service=svc)
        try:
            s, h, b = http("POST", port, "/api/chat", {"text": "请崩溃"})
            d = json.loads(b)
            self.assertEqual((s, d["code"]), (500, "INTERNAL"))
            self.assertNotIn("Traceback", b)
            self.assertIn(d["rid"], d["error"])
            # 服务没死：下一条正常请求照常 200
            s2, h2, b2 = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            self.assertEqual(s2, 200)
            self.assertTrue(json.loads(b2)["ok"])
        finally:
            httpd.shutdown()
            httpd.server_close()
        with open(log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("ERROR", text)
        self.assertIn("rid=W0001 crash RuntimeError", text)
        self.assertIn("Traceback (most recent call last)", text)

    def test_small_max_body_from_config(self):
        """配置改 max_body=10：『番茄还有货吗？』请求体 33 字节 > 10 → 413 TOO_LARGE"""
        cfg = self._cfg(max_body=10)
        svc = ChatService(config=cfg)
        httpd, port = start_server(cfg, service=svc)
        try:
            s, h, b = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            d = json.loads(b)
            self.assertEqual((s, d["code"]), (413, "TOO_LARGE"))
            self.assertEqual(d["error"], "请求体 33 字节，上限 10 字节")
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_access_log_written(self):
        """访问日志记下 200 / 400 / 404 / 405 / 411 / 413，并带 rid"""
        cfg = self._cfg()
        svc = ChatService(config=cfg)
        httpd, port = start_server(cfg, service=svc)
        try:
            http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
            http("POST", port, "/api/chat", {"text": ""})
            http("GET", port, "/api/nope")
            http("GET", port, "/api/chat")
            http("PUT", port, "/api/chat", {})
        finally:
            httpd.shutdown()
            httpd.server_close()
        with open(cfg.access_log, encoding="utf-8") as f:
            text = f.read()
        for piece in ("POST /api/chat -> 200 rid=W0001",
                      "POST /api/chat -> 400 rid=W0002",
                      "GET /api/nope -> 404",
                      "GET /api/chat -> 405",
                      "PUT /api/chat -> 405"):
            self.assertIn(piece, text)

if __name__ == "__main__":
    unittest.main(verbosity=2)
```

拆解：

- `setUpClass` 用 `Config(port=0, ...)` 让系统挑空闲端口，所以**永远不会和 8765 撞端口**，测试可以在任何机器上并行跑。
- `http()` 辅助函数把 `urllib` 的 `HTTPError`（4xx/5xx 会抛异常）转成普通返回值 `(状态码, 头, 响应体)`，后面每个测试都是清清爽爽的 `assertEqual`。
- 正常路径 7 个（`test_01` ~ `test_07`）、400 系列 5 个（`test_10` ~ `test_14`）、413/411/404/405 共 8 个（`test_20` ~ `test_27`）、并发 1 个（`test_30`）。
- 411 与 400 BAD_LENGTH 用 `http.client.HTTPConnection` 手工发请求：`urllib` 会自动补 `Content-Length`，测不出「不带 Content-Length」和「Content-Length 不是数字」。
- `TestHttpBoom` 每个测试单独起一台小服务器（`setUp` 建临时目录、`tearDown` 关日志并删目录）：`test_boom_500_then_next_ok` 验证「崩溃那条 500、响应体无 Traceback、下一条正常请求仍 200、堆栈只在日志」；`test_small_max_body_from_config` 验证配置 `max_body=10` 时 33 字节的请求体被 HTTP 层拦成 `413 TOO_LARGE`（报错原文 `请求体 33 字节，上限 10 字节`）；`test_access_log_written` 验证访问日志里 200/400/404/405 都带 rid。

#### ④ `assistant34/tests/test_regression.py`（6 个测试 / 19 个断言）

```python
# -*- coding: utf-8 -*-
"""
test_regression.py —— 回归测试：重构完，行为必须和第 32 课一模一样

怎么证明「搬进包、改成相对导入」没有改坏任何东西？
    把 19 条混合消息同时喂给两边：
        旧：day32_assistant.handle（第 32 课原文件，一个字没动）
        新：assistant34.handle（搬进包里的重构版）
    逐条对比 route / intent / reply —— 19 条全部逐字相同才算通过。

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_regression -v
"""
import unittest

import assistant34
import day32_assistant as OLD
from assistant34 import data as D
from assistant34.assistant import evaluate, handle

class TestRegression(unittest.TestCase):
    """新旧对照 + 第 32 课验收数字不变"""

    def test_01_version_and_exports(self):
        """包门面：版本号 v2.0.0，__init__ 暴露了 Config / ChatService / handle"""
        self.assertEqual(assistant34.__version__, "2.0.0")
        for name in ("Config", "ChatService", "handle", "evaluate", "batch"):
            self.assertTrue(hasattr(assistant34, name), name)

    def test_02_route_all_19(self):
        """路由 19 / 19：新包的 route 与第 32 课的 gold_route 完全一致"""
        from assistant34.router import route
        ok = 0
        for m in D.MESSAGES:
            r = route(m["text"])
            if r["route"] == m["gold_route"] and (m["gold_intent"] is None
                                                   or r["intent"] == m["gold_intent"]):
                ok += 1
        self.assertEqual(ok, 19)

    def test_03_handle_matches_legacy(self):
        """回归核心：19 条消息，新包 handle 与旧 day32_assistant.handle 逐字相同"""
        diff = []
        for m in D.MESSAGES:
            new = handle(m["id"], m["text"])
            old = OLD.handle(m["id"], m["text"])
            if (new["route"], new["intent"], new["reply"]) != (old["route"], old["intent"], old["reply"]):
                diff.append(m["id"])
        self.assertEqual(diff, [], "这些消息新旧结果不一致：%s" % diff)

    def test_04_metrics_same_as_lesson32(self):
        """指标不变：路由 19/19、办事 8/8、反馈 7/8、闲聊反问 3/3、端到端 18/19"""
        records = [handle(m["id"], m["text"]) for m in D.MESSAGES]
        met = evaluate(records, D.MESSAGES)
        self.assertEqual((met["n"], met["route_ok"]), (19, 19))
        self.assertEqual((met["task_ok"], met["task"]), (8, 8))
        self.assertEqual((met["fb_ok"], met["fb"]), (7, 8))
        self.assertEqual((met["chat_ok"], met["chat"]), (3, 3))
        end_to_end = met["task_ok"] + met["fb_ok"] + met["chat_ok"]
        self.assertEqual(end_to_end, 18)
        self.assertEqual(round(100.0 * end_to_end / 19, 2), 94.74)

    def test_05_key_replies(self):
        """三条代表性回复：办事 / 反馈（判错的 025）/ 反问澄清"""
        r_task = handle("M03", "番茄还有货吗？")
        self.assertEqual(r_task["route"], "task")
        self.assertIn("查库存(番茄)=番茄 还剩 十份", r_task["reply"])

        r_fb = handle("M10", "包装结实，苹果一个没压坏，放心。")
        self.assertEqual(r_fb["route"], "feedback")
        self.assertIn("已登记为【差评】", r_fb["reply"])

        r_clar = handle("M09", "送到小区要运费吗？")
        self.assertEqual(r_clar["route"], "clarify")
        self.assertIn("还缺信息", r_clar["reply"])

    def test_06_data_unchanged(self):
        """原料仓没被搬坏：19 条消息、6 个主题名、路由分布 8/8/1/2"""
        self.assertEqual(len(D.MESSAGES), 19)
        self.assertEqual(len(D.CLUSTER_NAMES), 6)
        cnt = D.route_counts()
        self.assertEqual((cnt["task"], cnt["feedback"], cnt["clarify"], cnt["chat"]), (8, 8, 1, 2))

if __name__ == "__main__":
    unittest.main(verbosity=2)
```

拆解：

- 这个文件是「重构安全网」的核心：`import assistant34`（新包）和 `import day32_assistant as OLD`（第 32 课原文件，一个字没动）同时加载，把 19 条消息分别喂给两边，逐条比较 `(route, intent, reply)`。
- `test_03_handle_matches_legacy` 如果失败，`diff` 列表会直接告诉你**是哪几条消息不一致**——这就是好的失败信息。
- `test_04_metrics_same_as_lesson32` 把第 32 课的验收数字再钉一遍：路由 19/19、办事 8/8、反馈 7/8（025 那条判错是已知的模型局限）、闲聊反问 3/3、端到端 18/19 = 94.74%。
- `test_05_key_replies` 抽查三条代表性回复：办事（`查库存(番茄)=番茄 还剩 十份`）、反馈（`已登记为【差评】`）、反问（`还缺信息`）。

### 6.8 怎么跑：三条命令 + 真实输出

在解压后的目录下：

```text
① 全量（简洁）：  python -m unittest discover -s assistant34/tests -t .
② 全量（详细）：  python -m unittest discover -s assistant34/tests -t . -v
③ 只跑一个模块：  python -m unittest assistant34.tests.test_config -v
④ 只跑一个类：    python -m unittest assistant34.tests.test_http.TestHttpBoom -v
⑤ 只跑一个方法：  python -m unittest assistant34.tests.test_service.TestServiceRejects.test_too_long_201
```

`discover -s assistant34/tests -t .` 两个参数的含义：

- `-s`（start directory）：从哪个目录开始找 `test*.py`。
- `-t`（top level directory）：顶层目录是 `.`（即 `code/`）。因为测试文件里写的是绝对导入 `from assistant34.config import Config`，Python 需要知道从 `code/` 开始算包名，才能找到 `assistant34` 包。如果 `-t` 写错，常见报错是 `ModuleNotFoundError: No module named 'assistant34'` 或 `ImportError: attempted relative import beyond top-level package`。

**真实输出（简洁模式）**：

```text
..............................................................
----------------------------------------------------------------------
Ran 62 tests in 1.811s

OK
```

**真实输出（`-v` 详细模式，节选：前 30 行 + 最后 12 行）**：

```text
test_as_dict_roundtrip (assistant34.tests.test_config.TestConfigDefaults.test_as_dict_roundtrip)
as_dict() 导出的字典可以原样喂回 Config(**...) ... ok
test_defaults_values (assistant34.tests.test_config.TestConfigDefaults.test_defaults_values)
不传任何参数 → 8 个默认值全部就位 ... ok
test_env_prefix_constant (assistant34.tests.test_config.TestConfigDefaults.test_env_prefix_constant)
环境变量前缀固定是 SHOP_，大小写按「前缀+配置项大写」拼 ... ok
test_instance_attr_isolated (assistant34.tests.test_config.TestConfigDefaults.test_instance_attr_isolated)
实例属性各管各的：改 a 不影响 b，更不许改到类属性 DEFAULTS ... ok
test_cli_beats_env (assistant34.tests.test_config.TestConfigSources.test_cli_beats_env)
环境变量说 9000，命令行说 0 → 命令行赢 ... ok
test_empty_env_value_treated_as_missing (assistant34.tests.test_config.TestConfigSources.test_empty_env_value_treated_as_missing)
环境变量设成空串（SHOP_PORT=）等于没设，回落到默认值 ... ok
test_env_overrides_default (assistant34.tests.test_config.TestConfigSources.test_env_overrides_default)
只给环境变量 → 环境变量赢过默认值 ... ok
test_from_cli_parses_argv (assistant34.tests.test_config.TestConfigSources.test_from_cli_parses_argv)
命令行字符串 → 整数转换 + 短横线转下划线（--max-body → max_body） ... ok
test_parse_cli_only_given_keys (assistant34.tests.test_config.TestConfigSources.test_parse_cli_only_given_keys)
parse_cli 只返回「用户显式给了」的键，没给的键不出现（这样才不盖掉环境变量） ... ok
test_resolve_trace_records_source (assistant34.tests.test_config.TestConfigSources.test_resolve_trace_records_source)
trace 账本：每个值都要写清「默认值 / 环境变量 / 命令行」 ... ok
test_bad_int_from_env (assistant34.tests.test_config.TestConfigValidation.test_bad_int_from_env)
环境变量全是字符串：SHOP_PORT=87o5 转不了整数 → 明确报错并指出是哪来的 ... ok
test_bool_is_not_int (assistant34.tests.test_config.TestConfigValidation.test_bool_is_not_int)
True 在 Python 里也是 int，配置层要专门挡掉 ... ok
test_max_text_zero_rejected (assistant34.tests.test_config.TestConfigValidation.test_max_text_zero_rejected)
上限至少是 1：max_text=0 会把所有消息都判太长 ... ok
test_port_out_of_range (assistant34.tests.test_config.TestConfigValidation.test_port_out_of_range)
端口范围 0~65535：70000 被拒，0 合法（系统挑空闲端口） ... ok
test_unknown_key_raises (assistant34.tests.test_config.TestConfigValidation.test_unknown_key_raises)
写了不认识的配置项 → ConfigError，并提示可用项 ... ok
...（中间 87 行略，全部为 ok）...
test_none_is_bad_type (assistant34.tests.test_service.TestServiceRejects.test_none_is_bad_type)
None 也是类型不对 → BAD_TYPE ... ok
test_spaces_only_is_empty (assistant34.tests.test_service.TestServiceRejects.test_spaces_only_is_empty)
全空格：先 strip 再判 → 还是 EMPTY_TEXT ... ok
test_too_long_201 (assistant34.tests.test_service.TestServiceRejects.test_too_long_201)
边界值：201 字 → TOO_LONG 413，报错里写明字数和上限 ... ok

----------------------------------------------------------------------
Ran 62 tests in 2.291s

OK
```

读输出：每个点 `.` 代表一个通过的测试（62 个点），`Ran 62 tests in 2.291s` 是本次实测耗时（每次跑会略有浮动，1.8~2.5 秒都正常），`OK` 表示 0 失败 0 错误。`-v` 模式每条会打印「方法名 + 类全名 + 文档字符串第一行 + ok」，文档字符串就是测试的「人话说明」——所以本课每个 `test_` 方法都写了一行中文 docstring，跑 `-v` 时像在读一张质检单。

### 6.9 55 项自检 → 62 个测试：映射表

| 第 33 课自检组 | 项数 | 第 34 课对应测试 | 怎么测的 |
|---|---|---|---|
| A 异常语法 | 6 | `test_service.TestServiceError.test_fields`；`test_config.test_unknown_key_raises`、`test_bad_int_from_env`、`test_port_out_of_range` | 覆盖 `ServiceError` 三字段与 `isinstance(e, Exception)`、`ConfigError` 继承 `ValueError` 及报错文案。`try/else/finally` 顺序与 `raise from` 属第 33 课语法验证，本课重构未触碰，未单列 |
| B 日志 | 3 | `test_service.test_log_lines_written`、`test_crash_stack_only_in_log`；`test_http.test_access_log_written` | 直接打开真实日志文件断言内容（INFO/WARNING/ERROR、rid、Traceback） |
| C 服务层 | 18 | `test_service` 17 个（拆成 Ok / Rejects / Internal / Error 四个类）+ `test_config.test_max_text_comes_from_config` | 边界值成对（200/201）、错误码与 http_status、字段形状、统计记账 |
| D HTTP 层 | 21 | `test_http.TestHttp` 21 个 | 端口 0 真服务器 + 真 HTTP 请求，覆盖 200×7、400×5、411/413/404/405×3、并发 |
| E 500 兜底 | 4 | `test_service.test_internal_500_hides_traceback`、`test_crash_stack_only_in_log`；`test_http.test_boom_500_then_next_ok` | 响应无 Traceback + 下一条仍 200 + 堆栈只在日志 |
| F 并发 | 2 | `test_http.test_30_concurrency` | 5 线程 × 3 次 = 15 个并发全 200 且全计入 stats |
| G 客户端 | 1 | 未单列 | `day33_client.py` 是第 33 课演示客户端，不在本包范围；测试直接用 `urllib` 发请求 |
| **新增（第 34 课）** | — | `test_config` 15 个 + `test_regression` 6 个 + `test_service` 的配置注入/`__repr__`/`handler` 替换等 | 配置三层优先级、校验、包门面、新旧 19 条逐字回归 |
| **合计** | **55** | **62 个测试方法 / 167 个断言** | `62 = config 15 + service 17 + http 24 + regression 6` |

> 记住：**测试方法数（62）不是断言数（167）**。`Ran 62 tests` 数的是方法个数，一个方法里可以写多个 `assert`（平均 2.69 个）。unittest 的失败定位精确到方法，所以「一个方法只测一件事」比「断言越少越好」重要。

### 6.10 英语小词表

| 英文 | 读音提示 | 含义 | 在本课哪里出现 |
|---|---|---|---|
| unittest | 尤尼特泰斯特 | Python 标准库自带的单元测试框架 | `import unittest` |
| test case | 泰斯特 凯斯 | 测试用例（一个 `test_` 方法） | 62 个 |
| assertion | 阿瑟申 | 断言 | `assertEqual` |
| fixture | 菲克瑟 | 夹具（测试前后的准备/清理） | `setUp` / `tearDown` |
| discover | 迪斯卡沃 | 自动发现测试 | `unittest discover` |
| failure | 费留尔 | 失败（断言不成立） | `FAILED (failures=1)` |
| error | 艾若 | 错误（测试自己抛异常） | `errors=1` |
| skipped | 斯基普特 | 跳过 | `skipped=1` |
| subTest | 萨布泰斯特 | 子测试（一个方法里多组数据） | `with self.subTest(...)` |
| regression test | 瑞格瑞申 泰斯特 | 回归测试（保证旧行为不变） | `test_regression.py` |
| verbose | 沃波斯 | 详细的（`-v` 打印每条） | `-v` |

### 6.11 小测

**小测 1**：跑完显示 `Ran 62 tests in 2.291s` 和 `FAILED (failures=2, errors=1)`。一共几个测试没通过？`failures` 和 `errors` 分别是什么意思？

**小测 2**：为什么 `TestHttp` 用 `setUpClass` 起服务器，而 `TestServiceBase` 用 `setUp` 建临时目录？

**小测 3**：`python -m unittest discover -s assistant34/tests -t .` 里 `-t .` 去掉会怎样？为什么测试文件里写 `from assistant34.config import Config` 而不是 `from ..config import Config`？

**答案 1**：3 个没通过（2 个断言失败 + 1 个测试代码抛异常）。`failures` = 断言不成立（`AssertionError`，行为不符预期）；`errors` = 测试代码抛了别的异常（如 `ZeroDivisionError`、`KeyError`，测试自己没跑完）。

**答案 2**：起服务器相对慢且 24 个 HTTP 测试可以共用同一台（各自用独立请求，互不干扰），所以整个类起一次即可；临时目录/独立 `ChatService` 要求每个测试都从干净状态开始（`requests` 从 0、日志文件独立），必须每个方法前重建。

**答案 3**：去掉 `-t .` 时，`discover` 默认把 `-s` 指定的目录当作顶层目录，测试模块会被当成顶层模块 `test_config` 而不是 `assistant34.tests.test_config`，里面的 `from assistant34.config import Config` 就找不到包（`ModuleNotFoundError: No module named 'assistant34'`）。测试文件在 `assistant34/tests/` 里，如果写 `from ..config import Config`，当它被 `discover` 以顶层模块方式加载时会报 `attempted relative import beyond top-level package`；用绝对导入 `from assistant34.config import Config` 更稳。

---

## 七、第 7 站：回归测试——怎么证明「重构没改坏」

### 7.1 重构最怕的不是报错，是「悄悄改坏」

重构（refactor）的定义是：**对外行为不变，只改内部结构**。但人手动改导入、改 `HERE`、改函数签名，难免手滑。比如把 `day32_assistant.py` 搬成 `assistant34/assistant.py` 时，如果不小心把 `OUT_DIR` 写成了 `HERE`，`handle()` 的结果不会变，但 `batch()` 写报告的位置变了；如果把 `import day32_task as TK` 改成 `from . import task` 时拼错了模块名，可能导入的是另一个同名函数——这些都不会让程序「报错」，只会让结果「不一样」。

所以重构必须配一张**安全网**：把重构前的旧代码原封不动留着（`day32_assistant.py` 一个字没改），把重构后的新代码放旁边，**同一批输入分别喂给两边，逐字比较输出**。这就是回归测试（regression test）里的「黄金对照（golden master）」做法。

### 7.2 对照的是什么

| 对照项 | 旧（第 32 课原文件） | 新（第 34 课包） | 判据 |
|---|---|---|---|
| 入口函数 | `day32_assistant.handle(mid, text)` | `assistant34.handle(mid, text)` | 19 条消息的 `route / intent / reply` 三元组逐字相同 |
| 路由 | `day32_router.route` | `assistant34.router.route` | 19 / 19 与 `gold_route` 一致 |
| 指标 | 第 32 课验收数字 | `assistant34.assistant.evaluate` | 路由 19/19、办事 8/8、反馈 7/8、闲聊反问 3/3、端到端 18/19 = 94.74% |
| 原料 | `day32_data.MESSAGES` | `assistant34.data.MESSAGES` | 19 条、6 个主题名、路由分布 8/8/1/2 |

### 7.3 三条代表回复（重构前后一模一样）

| 编号 | 输入 | 去向 | 回复关键内容 | 说明 |
|---|---|---|---|---|
| M03 | 番茄还有货吗？ | task | `查库存(番茄)=番茄 还剩 十份` | 办事专线，走第 31 课 Agent |
| M10 | 包装结实，苹果一个没压坏，放心。 | feedback | `已登记为【差评】（好评 -18.078 / 差评 -17.085）` | 第 18 课那条经典错例（「没压坏」塌成「压坏」），重构后仍判差评，说明模型链路没被动过 |
| M09 | 送到小区要运费吗？ | clarify | 回复含 `还缺信息` | 缺商品/订单号，反问不硬编 |

### 7.4 为什么「19/19 逐字相同」比「跑通不报错」更有说服力

- 「跑通不报错」只证明程序没崩，不证明**答案对**。比如把路由规则 6 的 `is_opinion` 守卫删了，程序照样跑，只是「苹果很新鲜，价格便宜，满意。」会被误判成反问澄清——不报错，但结果错了。
- 「逐字相同」把标准定在「输出完全一致」：只要有一个字不同，`test_03_handle_matches_legacy` 就亮红灯并告诉你哪条消息不一致。第 32 课的端到端 18/19 本来就不是 100%（025 判错是已知模型局限），回归测试**不要求它变对，只要求它别变**——如果哪天 025 突然变对了，反而说明模型链路被无意改了，要停下来查原因。

> 记住：**重构前先留旧版，重构后逐字对照；「没变」本身就是一种必须被测试保护的契约。**

---

## 八、报错排查：包化、类、unittest 的 10 个真实坑

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（5/6）](/images/lessons/py-tech-stack/34-unittest-05.webp)

下面每个坑都真跑了一遍（`day34_errors.py`，子进程或 try/except 捕获真实异常）。先看完整代码：

```python
# -*- coding: utf-8 -*-
"""
day34_errors.py —— 第 34 课·报错排查：包化、类、unittest 的 10 个真实坑

每个坑都真的跑一遍（子进程或 try/except），打印真实的报错类型与消息。
运行：python day34_errors.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

CODE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE_NAME = os.path.basename(os.path.abspath(__file__))

def show(title, fn):
    print("=" * 72)
    print(title)
    print("-" * 72)
    try:
        fn()
    except Exception as e:
        print("→ %s: %s" % (type(e).__name__, e))
    print()

# ---------------------------------------------------------------- 坑 1
print("坑 1｜顶层脚本里写相对导入 → ImportError: attempted relative import with no known parent package")
tmp = tempfile.mkdtemp(prefix="day34_err_")
bad = os.path.join(tmp, "bad_rel.py")
with open(bad, "w", encoding="utf-8") as f:
    f.write("from . import data as D\nprint('不会跑到这里')\n")
p = subprocess.run([sys.executable, bad], capture_output=True, text=True,
                   encoding="utf-8", errors="replace", cwd=tmp)
print("命令：python bad_rel.py（直接当脚本跑，它不属于任何包）")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
print()

# ---------------------------------------------------------------- 坑 2
print("坑 2｜包内模块直接当脚本跑 → 同样是相对导入报错；正确姿势是 python -m")
p = subprocess.run([sys.executable, os.path.join("assistant34", "service.py")],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=CODE_DIR)
print("命令：python assistant34/service.py")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
p2 = subprocess.run([sys.executable, "-m", "assistant34.config"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    cwd=CODE_DIR)
print("对照：python -m assistant34.config → 退出码", p2.returncode,
      "｜第一行：", p2.stdout.strip().split("\n")[0])
print()

# ---------------------------------------------------------------- 坑 3
print("坑 3｜在错误的目录下 import 包 → ModuleNotFoundError: No module named 'assistant34'")
parent = os.path.dirname(CODE_DIR)
p = subprocess.run([sys.executable, "-c", "import assistant34"], capture_output=True,
                   text=True, encoding="utf-8", errors="replace", cwd=parent)
print("命令：在 code/ 的上一级目录执行 python -c \"import assistant34\"")
print("退出码：", p.returncode)
print("stderr 最后一行：", p.stderr.strip().split("\n")[-1])
print("原因：Python 只在 sys.path[0]（当前目录）和安装目录里找包，assistant34 在 code/ 里，不在当前目录")
print()

# ---------------------------------------------------------------- 坑 4
print("坑 4｜方法定义忘了写 self → TypeError（调用时自动把对象塞进第一个参数）")

class NoSelf:
    def ask(text):            # 忘了写 self！
        return "OK"

try:
    NoSelf().ask("番茄还有货吗？")
except Exception as e:
    print("→ %s: %s" % (type(e).__name__, e))
print("读法：ask 只收 1 个参数（text），但 a.ask('...') 会自动把 a 当第 1 个参数 → 实际给了 2 个")
print()

# ---------------------------------------------------------------- 坑 5
print("坑 5｜属性名拼错 → AttributeError（__init__ 里叫 max_text，用的时候写成 max_txt）")
sys.path.insert(0, CODE_DIR)
from assistant34.config import Config
from assistant34.service import ChatService

tmp_log = os.path.join(tmp, "服务日志.log")
svc = ChatService(config=Config(log_path=tmp_log))
try:
    print(svc.max_txt)
except Exception as e:
    print("→ %s: %s" % (type(e).__name__, e))
print("正确属性：svc.max_text =", svc.max_text)
import logging
for h in list(logging.getLogger("assistant34.service").handlers):
    logging.getLogger("assistant34.service").removeHandler(h)
    h.close()
print()

# ---------------------------------------------------------------- 坑 6
print("坑 6｜列表写成类属性 → 两个对象共用同一份，数据串了（还不报错，最危险）")

class Bad:
    items = []

x, y = Bad(), Bad()
x.items.append("苹果")
print("x.items =", x.items, "｜ y.items =", y.items, "｜ Bad.items =", Bad.items)
print("修法：在 __init__ 里写 self.items = []，每个对象自己一份")
print()

# ---------------------------------------------------------------- 坑 7
print("坑 7｜unittest 断言失败的真实长相：AssertionError: 400 != 404")

class T(unittest.TestCase):
    def runTest(self):
        self.assertEqual(400, 404)

try:
    T().runTest()
except AssertionError as e:
    print("→ AssertionError:", str(e).replace("\n", " | "))
print()

# ---------------------------------------------------------------- 坑 8
print("坑 8｜配置项拼错 / 环境变量不是整数 → ConfigError（继承 ValueError，带中文原因）")
from assistant34.config import ConfigError

for call in (lambda: Config(prot=9000),
             lambda: Config.from_env(env={"SHOP_PORT": "87o5"}),
             lambda: Config(port=70000)):
    try:
        call()
    except ConfigError as e:
        print("→ ConfigError:", e)
print()

# ---------------------------------------------------------------- 坑 9
print("坑 9｜测试文件名不以 test_ 开头 → discover 直接「Ran 0 tests」（不是通过，是根本没找到）")
tdir = os.path.join(tmp, "mytest")
os.makedirs(tdir, exist_ok=True)
with open(os.path.join(tdir, "check_demo.py"), "w", encoding="utf-8") as f:
    f.write("import unittest\nclass T(unittest.TestCase):\n"
            "    def test_a(self):\n        self.assertEqual(1, 1)\n")
p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", tdir],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=tdir)
print("命令：python -m unittest discover -s mytest（里面文件叫 check_demo.py）")
print("输出摘要：", " / ".join(l for l in p.stderr.strip().split("\n")[-3:] if l))
print("规则：unittest 默认只认 test*.py 文件名 + test 开头的方法名")
print()

# ---------------------------------------------------------------- 坑 10
print("坑 10｜忘了加 unittest.main() 或忘了 discover → 点一下只显示 Ran 0 tests")
empty_dir = os.path.join(tmp, "empty")
os.makedirs(empty_dir, exist_ok=True)
p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", empty_dir],
                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=empty_dir)
print("空目录 discover →", " / ".join(l for l in p.stderr.strip().split("\n")[-3:] if l))
print("正确跑法（在 code/ 目录）：python -m unittest discover -s assistant34/tests -t .")
print()

import shutil
shutil.rmtree(tmp, ignore_errors=True)
print("10 个坑全部演示完毕。")
```

真实输出（`python day34_errors.py`）：

```text
坑 1｜顶层脚本里写相对导入 → ImportError: attempted relative import with no known parent package
命令：python bad_rel.py（直接当脚本跑，它不属于任何包）
退出码： 1
stderr 最后一行： ImportError: attempted relative import with no known parent package

坑 2｜包内模块直接当脚本跑 → 同样是相对导入报错；正确姿势是 python -m
命令：python assistant34/service.py
退出码： 1
stderr 最后一行： ImportError: attempted relative import with no known parent package
对照：python -m assistant34.config → 退出码 0 ｜第一行： 配置项       默认值        环境变量       命令行     生效值     来源

坑 3｜在错误的目录下 import 包 → ModuleNotFoundError: No module named 'assistant34'
命令：在 code/ 的上一级目录执行 python -c "import assistant34"
退出码： 1
stderr 最后一行： ModuleNotFoundError: No module named 'assistant34'
原因：Python 只在 sys.path[0]（当前目录）和安装目录里找包，assistant34 在 code/ 里，不在当前目录

坑 4｜方法定义忘了写 self → TypeError（调用时自动把对象塞进第一个参数）
→ TypeError: NoSelf.ask() takes 1 positional argument but 2 were given
读法：ask 只收 1 个参数（text），但 a.ask('...') 会自动把 a 当第 1 个参数 → 实际给了 2 个

坑 5｜属性名拼错 → AttributeError（__init__ 里叫 max_text，用的时候写成 max_txt）
→ AttributeError: 'ChatService' object has no attribute 'max_txt'
正确属性：svc.max_text = 200

坑 6｜列表写成类属性 → 两个对象共用同一份，数据串了（还不报错，最危险）
x.items = ['苹果'] ｜ y.items = ['苹果'] ｜ Bad.items = ['苹果']
修法：在 __init__ 里写 self.items = []，每个对象自己一份

坑 7｜unittest 断言失败的真实长相：AssertionError: 400 != 404
→ AssertionError: 400 != 404

坑 8｜配置项拼错 / 环境变量不是整数 → ConfigError（继承 ValueError，带中文原因）
→ ConfigError: 不认识的配置项：prot（可用：host, port, max_text, max_body, service_name, log_path, access_log, page_path）
→ ConfigError: 配置项 port 必须是整数，收到 '87o5'（来自环境变量 SHOP_PORT）
→ ConfigError: 配置项 port 超出范围 0~65535，收到 70000（来自构造参数）

坑 9｜测试文件名不以 test_ 开头 → discover 直接「Ran 0 tests」（不是通过，是根本没找到）
命令：python -m unittest discover -s mytest（里面文件叫 check_demo.py）
输出摘要： Ran 0 tests in 0.000s / NO TESTS RAN
规则：unittest 默认只认 test*.py 文件名 + test 开头的方法名

坑 10｜忘了加 unittest.main() 或忘了 discover → 点一下只显示 Ran 0 tests
空目录 discover → Ran 0 tests in 0.000s / NO TESTS RAN
正确跑法（在 code/ 目录）：python -m unittest discover -s assistant34/tests -t .

10 个坑全部演示完毕。
```

### 8.1 十个坑速查表

| 坑 | 报错原文 | 真正原因 | 怎么修 |
|---|---|---|---|
| 1 顶层脚本写相对导入 | `ImportError: attempted relative import with no known parent package` | 直接 `python bad_rel.py` 时 `__package__` 是 `None`，相对导入没有「当前包」 | 要么放进包里用 `python -m 包.模块` 跑，要么改绝对导入 |
| 2 包内模块直接当脚本跑 | `ImportError: attempted relative import with no known parent package` | `python assistant34/service.py` 同样不知道它属于哪个包 | 用 `python -m assistant34.server`（或写个包外脚本 `from assistant34.service import ...`） |
| 3 在错误目录 import | `ModuleNotFoundError: No module named 'assistant34'` | Python 只在 `sys.path[0]`（当前目录）和安装目录找包；在 `code/` 上一级跑，找不到 | `cd code` 再跑；或在代码里 `sys.path.insert(0, r"...\code")`（不推荐，临时用） |
| 4 方法忘写 `self` | `TypeError: NoSelf.ask() takes 1 positional argument but 2 were given` | `a.ask(x)` 自动把 `a` 当第 1 个参数，方法只收 1 个（`text`），实际给了 2 个 | 定义写成 `def ask(self, text):` |
| 5 属性名拼错 | `AttributeError: 'ChatService' object has no attribute 'max_txt'` | `__init__` 里叫 `max_text`，用的地方写成 `max_txt` | 统一命名；用编辑器补全；给类加 `__repr__` 方便排查 |
| 6 可变类属性 | 不报错！`x.items`、`y.items`、`Bad.items` 全是 `['苹果']` | 列表写成类属性，全类共用一份 | 在 `__init__` 里 `self.items = []` |
| 7 unittest 断言失败 | `AssertionError: 400 != 404`（`assertEqual(400, 404)`：左边 400 是第一个参数/实际值，右边 404 是第二个参数/期望值） | 断言不成立 → FAIL，不是程序崩了 | 先确认期望值写对没，再查被测代码 |
| 8 配置项错 / 非整数 | `ConfigError: 不认识的配置项：prot`；`配置项 port 必须是整数，收到 '87o5'（来自环境变量 SHOP_PORT）`；`超出范围 0~65535` | 配置层校验拦截，提前报错 | 看报错里的「可用项」「来自哪一层」改对；环境变量全是字符串要能转整数 |
| 9 测试文件名不对 | `Ran 0 tests in 0.000s` / `NO TESTS RAN` | `unittest discover` 默认只认 `test*.py`；`check_demo.py` 不会被发现 | 文件名改成 `test_demo.py`，方法名以 `test` 开头 |
| 10 空目录 / 忘写测试 | `Ran 0 tests in 0.000s` / `NO TESTS RAN` | 目录里没有测试文件，或忘了 `unittest.main()` | 确认 `-s` 指向有 `test_*.py` 的目录；文件末尾加 `if __name__ == "__main__": unittest.main()` |

### 8.2 报错急救：看到这几行先查什么

| 报错关键词 | 先查 | 一句话记忆 |
|---|---|---|
| `attempted relative import` | 是不是直接 `python 文件.py` 跑了包里的模块 | 包内模块用 `python -m` 跑 |
| `No module named 'assistant34'` | `os.getcwd()` 是不是 `code/`；`sys.path[0]` 是什么 | 包的上一级目录要在 `sys.path` 里 |
| `object has no attribute` | 属性名拼写；是不是忘了在 `__init__` 里赋值 | `__init__` 里没写 `self.x` 就没有 `x` |
| `takes 1 positional argument but 2 were given` | 方法定义是不是漏了 `self` | `a.f(x)` 会自动塞一个 `a` |
| `ConfigError` | 报错里写着「来自默认值 / 环境变量 / 命令行 / 构造参数」 | 顺着来源那一层去改 |
| `Ran 0 tests` | 文件名是不是 `test*.py`；方法是不是 `test` 开头；`-s` 目录对不对 | 不是通过，是根本没找到 |
| `FAILED (failures=...)` | 看 `FAIL:` 段落里的 `期望 vs 实际` 和行号 | failures 查期望值，errors 查测试自己 |

> 记住：**先看报错最后一行（异常类型 + 消息），再往上看第一处「你自己写的文件」的行号**。库里的堆栈先跳过，90% 的错都在你自己的那一行。

---

## 九、手算八段：把数字摊开算一遍

数学和英语薄弱的同学，这一节请拿纸跟着算。完整代码：

```python
# -*- coding: utf-8 -*-
"""
day34_handcalc.py —— 第 34 课·手算八段：把配置、边界、断言、概率都摊开算一遍

所有数字都现场算（不抄结论），跑法：python day34_handcalc.py
"""
import math
import os
import re
from fractions import Fraction

from assistant34.config import Config

CODE_DIR = os.path.dirname(os.path.abspath(__file__))

print("=" * 72)
print("① 配置优先级：8 个配置项 × 3 种来源，到底有多少种组合？")
print("=" * 72)
n_keys = len(Config.DEFAULTS)
print("配置项个数 = %d，每个值可能来自 默认值 / 环境变量 / 命令行 三种" % n_keys)
print("全部组合数 = 3^%d = %d 种" % (n_keys, 3 ** n_keys))
print("但优先级规则只有一条链：命令行 > 环境变量 > 默认值")
print("→ 只要测 4 条代表链，就能把规则钉死：")
print()

cases = [
    ("全默认", {}, {}),
    ("只给环境变量", {"SHOP_PORT": "9000"}, {}),
    ("只给命令行", {}, {"port": 0}),
    ("环境变量 9000 + 命令行 0", {"SHOP_PORT": "9000"}, {"port": 0}),
]
print("| 场景 | SHOP_PORT | --port | 生效端口 | 来源 |")
print("|---|---|---|---|---|")
for name, env, cli in cases:
    cfg, trace = Config.resolve(env=env, cli=cli)
    row = [r for r in trace if r["key"] == "port"][0]
    print("| %s | %s | %s | %d | %s |" % (
        name, row["env"], row["cli"], cfg.port, row["source"]))
print()

print("=" * 72)
print("② 从 55 项 if/print 自检 → 62 个 unittest 方法 → 多少个断言？")
print("=" * 72)
tests_dir = os.path.join(CODE_DIR, "assistant34", "tests")
total_methods = 0
total_asserts = 0
print("| 测试文件 | test_ 方法数 | 断言个数 | 平均每方法断言 |")
print("|---|---|---|---|")
for fn in sorted(os.listdir(tests_dir)):
    if not (fn.startswith("test_") and fn.endswith(".py")):
        continue
    with open(os.path.join(tests_dir, fn), encoding="utf-8") as f:
        src = f.read()
    methods = len(re.findall(r"^\s+def test_", src, re.M))
    asserts = len(re.findall(r"self\.assert\w+\(", src))
    total_methods += methods
    total_asserts += asserts
    print("| %s | %d | %d | %.2f |" % (fn, methods, asserts, asserts / methods))
print("| **合计** | **%d** | **%d** | **%.2f** |" % (
    total_methods, total_asserts, total_asserts / total_methods))
print()

with open(os.path.join(CODE_DIR, "day33_check.py"), encoding="utf-8") as f:
    old_src = f.read()
check_ids = set(re.findall(r'check\("([A-G]\d+)', old_src))
old_checks = len(check_ids)
print("第 33 课 day33_check.py 里的自检编号去重后 = %d 个（A6 有两个分支调用，只算 1 项）" % old_checks)
print("第 34 课 unittest 测试方法数 = %d，断言数 = %d" % (total_methods, total_asserts))
print("→ 方法数比自检项多 %d 个，断言多了 %d 个（一个方法里可以检查好几件事）" % (
    total_methods - old_checks, total_asserts - old_checks))
print()

print("=" * 72)
print("③ 边界值：上限 200 字 / 4096 字节，差 1 会怎样？")
print("=" * 72)
for n in (199, 200, 201):
    verdict = "放行" if n <= 200 else "TOO_LONG 413"
    print("max_text=200：%d 字 → %s（多出 %d 字）" % (n, verdict, max(0, n - 200)))
print()
q = 4096 // 3
r = 4096 % 3
print("max_body=4096 字节，汉字 1 字 3 字节：4096 ÷ 3 = %d 余 %d" % (q, r))
print("→ 最多装 %d 个纯汉字（%d 字 = %d 字节，还剩 %d 字节装不下第 %d 个字）" % (
    q, q, q * 3, r, q + 1))
msg = '{"text": "番茄还有货吗？"}'
msg_compact = '{"text":"番茄"}'
print("请求体 %r = %d 字符 / %d 字节" % (msg, len(msg), len(msg.encode("utf-8"))))
print("请求体 %r = %d 字符 / %d 字节（第 33 课实测 17 字节）" % (
    msg_compact, len(msg_compact), len(msg_compact.encode("utf-8"))))
print("max_body 改成 10 → 33 字节的请求体超了 %d 字节 → 413 TOO_LARGE" % (
    len(msg.encode("utf-8")) - 10))
print()

print("=" * 72)
print("④ 通过率与连乘：62 个测试里坏 1 个，算「全绿」吗？")
print("=" * 72)
print("61 / 62 = %.4f = %.2f%%（只要 1 个失败，unittest 就报 FAILED，退出码 1）" % (
    61 / 62, 100.0 * 61 / 62))
print("54 / 55 = %.4f = %.2f%%（第 33 课 55 项自检坏 1 项）" % (54 / 55, 100.0 * 54 / 55))
for p in (0.999, 0.99, 0.95):
    print("单个测试可靠度 %.1f%% → %d 个全绿 = %.4f^%d = %.4f" % (
        p * 100, total_methods, p, total_methods, p ** total_methods))
print("→ 单个 95% 看着高，62 个一起全绿只有 4.2%：所以每个测试要「只测一件事、失败信息要准」")
print()

print("=" * 72)
print("⑤ 手算两个 ServiceError 的返回形状：7 字段 vs 6 字段")
print("=" * 72)
ok_keys = ["ok", "rid", "code", "route", "intent", "reply", "elapsed_ms"]
fail_keys = ["ok", "rid", "code", "error", "http_status", "elapsed_ms"]
print("成功响应字段 %d 个：%s" % (len(ok_keys), " / ".join(ok_keys)))
print("失败响应字段 %d 个：%s" % (len(fail_keys), " / ".join(fail_keys)))
print("共同字段：%s（%d 个）" % (
    " / ".join(k for k in ok_keys if k in fail_keys),
    len([k for k in ok_keys if k in fail_keys])))
print()

print("=" * 72)
print("⑥ 测试耗时：2.291 秒跑 62 个，平均每个多少毫秒？")
print("=" * 72)
total_sec = 2.291
per = total_sec / total_methods
print("%.3f 秒 ÷ %d 个 = %.5f 秒/个 = %.2f 毫秒/个" % (total_sec, total_methods, per, per * 1000))
print("对比第 33 课 day33_check.py 的 55 项自检：同样在 3 秒量级，但 unittest 能「挑着跑、自动报红」")
print()

print("=" * 72)
print("⑦ 精确分数：61/62 与 0.99^62（用 Fraction 看有没有小数误差）")
print("=" * 72)
f = Fraction(61, 62)
print("61/62 = %d/%d ≈ %.6f" % (f.numerator, f.denominator, float(f)))
print("0.99^62 = %.6f（math.pow）｜ 0.99^100 = %.4f ｜ 0.999^62 = %.4f" % (
    0.99 ** 62, 0.99 ** 100, 0.999 ** 62))
print("对照第 33 课：0.995^100 = %.4f" % (0.995 ** 100))
print()

print("=" * 72)
print("⑧ 三层目录的「相对导入」路径怎么数")
print("=" * 72)
print("assistant34/assistant.py 里写：from . import data as D")
print("  .    = 当前包（assistant34）→ 找 assistant34/data.py")
print("  ..   = 上一级包（如果 assistant34 还套在别的包里）")
print("assistant34/tests/test_service.py 里写：from assistant34.config import Config")
print("  这是绝对导入：从 sys.path 里找 assistant34 包 → 再找 config 模块")
print("运行命令必须在 code/ 目录：python -m unittest discover -s assistant34/tests -t .")
print("  -s = 从哪个目录开始找测试；-t . = 顶层目录是当前目录（code/），包名从 assistant34 算起")
```

真实输出（`python day34_handcalc.py`）：

```text
========================================================================
① 配置优先级：8 个配置项 × 3 种来源，到底有多少种组合？
========================================================================
配置项个数 = 8，每个值可能来自 默认值 / 环境变量 / 命令行 三种
全部组合数 = 3^8 = 6561 种
但优先级规则只有一条链：命令行 > 环境变量 > 默认值
→ 只要测 4 条代表链，就能把规则钉死：

| 场景 | SHOP_PORT | --port | 生效端口 | 来源 |
|---|---|---|---|---|
| 全默认 | — | — | 8765 | 默认值 |
| 只给环境变量 | 9000 | — | 9000 | 环境变量 SHOP_PORT |
| 只给命令行 | — | 0 | 0 | 命令行 |
| 环境变量 9000 + 命令行 0 | 9000 | 0 | 0 | 命令行 |

========================================================================
② 从 55 项 if/print 自检 → 62 个 unittest 方法 → 多少个断言？
========================================================================
| 测试文件 | test_ 方法数 | 断言个数 | 平均每方法断言 |
|---|---|---|---|
| test_config.py | 15 | 45 | 3.00 |
| test_http.py | 24 | 50 | 2.08 |
| test_regression.py | 6 | 19 | 3.17 |
| test_service.py | 17 | 53 | 3.12 |
| **合计** | **62** | **167** | **2.69** |

第 33 课 day33_check.py 里的自检编号去重后 = 55 个（A6 有两个分支调用，只算 1 项）
第 34 课 unittest 测试方法数 = 62，断言数 = 167
→ 方法数比自检项多 7 个，断言多了 112 个（一个方法里可以检查好几件事）

========================================================================
③ 边界值：上限 200 字 / 4096 字节，差 1 会怎样？
========================================================================
max_text=200：199 字 → 放行（多出 0 字）
max_text=200：200 字 → 放行（多出 0 字）
max_text=200：201 字 → TOO_LONG 413（多出 1 字）

max_body=4096 字节，汉字 1 字 3 字节：4096 ÷ 3 = 1365 余 1
→ 最多装 1365 个纯汉字（1365 字 = 4095 字节，还剩 1 字节装不下第 1366 个字）
请求体 '{"text": "番茄还有货吗？"}' = 19 字符 / 33 字节
请求体 '{"text":"番茄"}' = 13 字符 / 17 字节（第 33 课实测 17 字节）
max_body 改成 10 → 33 字节的请求体超了 23 字节 → 413 TOO_LARGE

========================================================================
④ 通过率与连乘：62 个测试里坏 1 个，算「全绿」吗？
========================================================================
61 / 62 = 0.9839 = 98.39%（只要 1 个失败，unittest 就报 FAILED，退出码 1）
54 / 55 = 0.9818 = 98.18%（第 33 课 55 项自检坏 1 项）
单个测试可靠度 99.9% → 62 个全绿 = 0.9990^62 = 0.9399
单个测试可靠度 99.0% → 62 个全绿 = 0.9900^62 = 0.5363
单个测试可靠度 95.0% → 62 个全绿 = 0.9500^62 = 0.0416
→ 单个 95% 看着高，62 个一起全绿只有 4.2%：所以每个测试要「只测一件事、失败信息要准」

========================================================================
⑤ 手算两个 ServiceError 的返回形状：7 字段 vs 6 字段
========================================================================
成功响应字段 7 个：ok / rid / code / route / intent / reply / elapsed_ms
失败响应字段 6 个：ok / rid / code / error / http_status / elapsed_ms
共同字段：ok / rid / code / elapsed_ms（4 个）

========================================================================
⑥ 测试耗时：2.291 秒跑 62 个，平均每个多少毫秒？
========================================================================
2.291 秒 ÷ 62 个 = 0.03695 秒/个 = 36.95 毫秒/个
对比第 33 课 day33_check.py 的 55 项自检：同样在 3 秒量级，但 unittest 能「挑着跑、自动报红」

========================================================================
⑦ 精确分数：61/62 与 0.99^62（用 Fraction 看有没有小数误差）
========================================================================
61/62 = 61/62 ≈ 0.983871
0.99^62 = 0.536268（math.pow）｜ 0.99^100 = 0.3660 ｜ 0.999^62 = 0.9399
对照第 33 课：0.995^100 = 0.6058

========================================================================
⑧ 三层目录的「相对导入」路径怎么数
========================================================================
assistant34/assistant.py 里写：from . import data as D
  .    = 当前包（assistant34）→ 找 assistant34/data.py
  ..   = 上一级包（如果 assistant34 还套在别的包里）
assistant34/tests/test_service.py 里写：from assistant34.config import Config
  这是绝对导入：从 sys.path 里找 assistant34 包 → 再找 config 模块
运行命令必须在 code/ 目录：python -m unittest discover -s assistant34/tests -t .
  -s = 从哪个目录开始找测试；-t . = 顶层目录是当前目录（code/），包名从 assistant34 算起
```

### 9.1 逐段讲解

#### ① 3^8 = 6561 与「为什么只测 4 条链」

- 8 个配置项，每个值可以来自 3 种来源（默认值 / 环境变量 / 命令行）。
- 如果每个配置项独立看，组合数是 `3 × 3 × 3 × 3 × 3 × 3 × 3 × 3 = 3^8`。
- 算一下：`3^4 = 81`，`3^8 = 81 × 81 = 6561`。
- 但优先级不是「每个配置项各有一套规则」，而是**所有配置项共用同一条链**：命令行 > 环境变量 > 默认值。只要证明这条链对「有的项来自命令行、有的项来自环境变量、有的项用默认值」都成立（`resolve` 的 `trace` 一次就能验证 3 种来源同时出现），就不需要穷举 6561 种。这是测试设计里的「**等价类划分**」：同一类情况只测代表。

#### ② 55 → 62 → 167：三个数字分别是什么

| 数字 | 是什么 | 怎么数出来的 |
|---|---|---|
| 55 | 第 33 课 `day33_check.py` 的自检项（A6 + B3 + C18 + D21 + E4 + F2 + G1） | 按 `check("编号 ...")` 的编号去重；A6 在 try/else 两个分支各调一次，但只算 1 项 |
| 62 | 第 34 课 `test_*.py` 里的 `test_` 方法数 | `test_config 15 + test_service 17 + test_http 24 + test_regression 6` |
| 167 | 断言（`self.assertXxx(...)`）的调用次数 | 45 + 53 + 50 + 19；平均每个方法 `167 ÷ 62 ≈ 2.69` 个 |

为什么方法数（62）比自检项（55）多 7 个？因为新增了配置层（15 个）、回归测试（6 个）等；为什么断言数（167）比方法数多这么多？因为一个测试方法里可以连续断言好几件事（比如 `test_ok_task_shape` 一口气断言字段集合、ok、code、rid、route、intent、reply、耗时 8 件事）——**只要都围绕同一件事（「办事问句的成功响应长这样」），放一个方法里是合理的**。

#### ③ 边界值：差 1 个字会怎样

| 输入长度 | 与上限 200 的关系 | 结果 |
|---|---|---|
| 199 字 | 比上限少 1 | 放行 |
| 200 字 | 正好等于上限 | 放行（`>` 才是超，`>=` 会误杀） |
| 201 字 | 比上限多 1 | `TOO_LONG 413`，报错 `消息太长（201 字），上限 200 字` |

代码里写的是 `if len(text) > self.max_text:`，所以 200 放行、201 拒绝。如果手滑写成 `>=`，200 字会被误拒——这就是为什么测试要**成对**写 200 和 201。

字节边界：`max_body = 4096` 字节，汉字在 UTF-8 里占 3 字节：

- `4096 ÷ 3 = 1365` 余 `1`：`1365 × 3 = 4095`，还剩 1 字节，装不下第 1366 个汉字（要 3 字节）。
- 所以纯汉字请求体最多约 1365 字（还要扣掉 `{"text": ""}` 这层 JSON 外壳的 12 个 ASCII 字符）。第 33 课实测 `{"text":"番茄"}` 是 13 字符 / 17 字节，`{"text": "番茄还有货吗？"}` 是 19 字符 / 33 字节——**字符数 ≠ 字节数**，`Content-Length` 永远数字节。
- `max_body` 改成 10 时：33 字节的请求体超了 `33 - 10 = 23` 字节 → `413 TOO_LARGE`，报错 `请求体 33 字节，上限 10 字节`。

#### ④ 61/62 = 98.39% 也算失败

`unittest` 的判定是**全或无**：62 个测试里只要有 1 个 `FAIL` 或 `ERROR`，总结就是 `FAILED`，退出码 1。没有「通过率 98% 所以算过」这种说法。

- `61 / 62 = 0.983871 ≈ 98.39%`。
- 对比第 33 课：`54 / 55 = 0.981818 ≈ 98.18%`。
- 这看起来「很苛刻」，但这是对的：测试的作用就是**在出问题时拦住发布**，1 个失败可能意味着某个用户请求会返回 500。

#### ⑤ 连乘概率：0.99^62 为什么只有 0.5363

如果一个测试「单独看」有 99% 的把握能稳定通过（1% 的概率因为环境、随机、时序等原因偶发失败），那么 62 个独立测试**全部通过**的概率是：

```text
0.99^62 = 0.99 × 0.99 × ... × 0.99（62 个 0.99 相乘）≈ 0.5363
```

- `0.999^62 ≈ 0.9399`（每个测试 99.9% 可靠时，全绿概率 94%）。
- `0.95^62 ≈ 0.0416`（每个只有 95% 可靠时，全绿概率只剩 4.2%）。
- 对比第 33 课算过的 `0.995^100 = 0.6058`（单次 99.5% 连做 100 次全成）。

这条手算不是让你悲观，而是说明**为什么要让每个测试「快、独立、不依赖随机和网络」**：测试本身越稳定（单测可靠度越接近 1），连乘之后全绿的概率才高；如果一个测试依赖真实时间、随机端口冲突、共享临时文件，它的单测可靠度掉到 95%，整套 62 个测试就几乎天天红。

#### ⑥ 测试耗时：2.291 秒 ÷ 62 个

`2.291 ÷ 62 ≈ 0.03695 秒/个 ≈ 36.95 毫秒/个`。其中大头是 `FeedbackAnalyzer` 初始化（训练朴素贝叶斯 + 层次聚类，约 1 秒多，只跑一次，`assistant34.assistant` 里的 `_FB` 缓存住了）和起两台 HTTP 服务器。**测试要能在几十秒内跑完**，开发者才会愿意每次改完都跑一遍——如果跑一次要 10 分钟，没人会跑。

#### ⑦ 精确分数与小数误差

`Fraction(61, 62)` 会把分数约到最简：`61/62` 本身互质，所以还是 `61/62 ≈ 0.983871`。为什么要用 `Fraction`？因为浮点数 `61 / 62` 存的是近似值，做精确比较（比如「两个比例是否严格相等」）时用分数更稳——第 19 课手算 TextRank、第 25 课手算 softmax 都用过这个技巧。本题里 `0.99^62` 是浮点幂，结果 `0.536268` 是近似值，报告里写「约」即可。

#### ⑧ 相对导入的点号与 `-s / -t`

- `from . import data as D`：`.` = 当前包 `assistant34`，所以找 `assistant34/data.py`；`..` = 上一级包（`assistant34` 已经是顶层包，再用 `..` 就越界报错）。
- 测试里的 `from assistant34.config import Config` 是绝对导入：从 `sys.path` 找到 `assistant34` 包，再找 `config` 模块。
- `python -m unittest discover -s assistant34/tests -t .`：`-s` 是「从哪个目录找测试」，`-t .` 是「顶层目录是当前目录 `code/`」——这样测试模块的完整名字是 `assistant34.tests.test_config`，包名从 `assistant34` 算起，绝对导入才能找到包。

---

## 十、今日作业（约 30 分钟，4 道题都能自己验证）

在解压后的目录下操作。做完后跑 `python _hw34_check.py`，看到「作业复核：15 / 15 项通过」就说明全对。

### 作业 1（5 分钟）：跑全套测试，再只跑一个模块

```text
python -m unittest discover -s assistant34/tests -t .
python -m unittest assistant34.tests.test_config
```

记录两次输出的 `Ran N tests` 和结尾（`OK` / `FAILED`），并回答：为什么第二次只跑了 15 个？

### 作业 2（8 分钟）：只改配置不改代码，验证优先级与边界

在 `code/` 下新建 `hw34_my.py`（或用 `python -c`）：

```python
from assistant34.config import Config
from assistant34.service import ChatService

cfg, trace = Config.resolve(env={"SHOP_MAX_TEXT": "5"}, cli={"max_text": 4})
print(cfg.max_text, [r for r in trace if r["key"] == "max_text"][0]["source"])
```

再验证边界：用 `Config(max_text=5, log_path=临时文件)` 造一个 `ChatService`（`handler` 可以传一个永远回 `收到：xxx` 的假函数），问它「番茄还有货吗？」（7 字）和「番茄还有」（4 字），记录两条返回的 `code`。

### 作业 3（10 分钟）：故意改坏一个断言，看红字和退出码

复制一份 `assistant34/tests/test_service.py` 到临时目录，或新建一个临时文件 `test_bad_demo.py`：

```python
import unittest

class TBad(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(201, 200)   # 故意写错：期望 200，实际 201
```

运行 `python -m unittest test_bad_demo -v`，记录：① 退出码（`echo $?` 或看输出）② `FAILED (failures=?)` ③ `AssertionError: ??? != ???` 那一行。然后改成 `assertEqual(200, 200)` 再跑一次，确认变 `OK`、退出码 0。

### 作业 4（7 分钟）：手算配置链 + 报错文案

不跑代码，先在纸上写出这 4 个结果，再用 Python 验证：

1. 全默认时 `port` 是多少？
2. 只设 `SHOP_PORT=9000` 时 `port` 是多少？
3. `SHOP_PORT=9000` 再加命令行 `--port 0` 时 `port` 是多少？
4. 设 `SHOP_MAX_BODY=abc` 会抛出什么异常？报错文案里有没有写出 `max_body`、`abc` 和 `SHOP_MAX_BODY`？

### 作业自检脚本（`code/_hw34_check.py`）

```text
python _hw34_check.py
```

真实输出：

```text
== 作业 1：全套 62 个测试 + 只跑一个模块 ==
[PASS] 全量：退出码 0
[PASS] 全量：Ran 62 tests
[PASS] 全量：结尾 OK
[PASS] 只跑 test_config：Ran 15 tests 且 OK

== 作业 2：配置优先级 + max_text=5 的边界 ==
[PASS] SHOP_MAX_TEXT=5 + --max-text 4 → 生效 4，来源命令行
[PASS] 只给 SHOP_MAX_TEXT=5 → 生效 5，来源环境变量 SHOP_MAX_TEXT
[PASS] max_text=5：7 字问句 → TOO_LONG 413「消息太长（7 字），上限 5 字」
[PASS] max_text=5：4 字「番茄还有」→ ok=True

== 作业 3：故意改坏一个断言，看红字与退出码 ==
[PASS] 改坏断言：退出码 = 1
[PASS] 改坏断言：输出 FAILED (failures=1)
[PASS] 改坏断言：失败原因 AssertionError: 201 != 200

== 作业 4：手算配置链 ==
[PASS] 全默认 8765
[PASS] SHOP_PORT=9000 → 9000
[PASS] SHOP_PORT=9000 + --port 0 → 0（命令行赢）
[PASS] SHOP_MAX_BODY=abc → ConfigError 写明 max_body 与 abc
  ConfigError 原文： 配置项 max_body 必须是整数，收到 'abc'（来自环境变量 SHOP_MAX_BODY）

作业复核：15 / 15 项通过
```

### 作业参考答案要点

- **作业 1**：全量 `Ran 62 tests` / `OK` / 退出码 0；只跑 `test_config` 是 `Ran 15 tests` / `OK`。因为 `python -m unittest 模块` 只加载你点名的那个模块，不会 `discover` 其他文件。
- **作业 2**：`max_text` 生效 4，来源「命令行」（命令行 > 环境变量）；`max_text=5` 时 7 字 → `TOO_LONG 413`、报错 `消息太长（7 字），上限 5 字`；4 字 → `ok=True`。
- **作业 3**：退出码 1；`FAILED (failures=1)`；`AssertionError: 201 != 200`（左边第一个参数 201 是实际值，右边第二个参数 200 是期望值）。改回后 `Ran 1 test` / `OK` / 退出码 0。
- **作业 4**：8765；9000；0；`ConfigError`，原文 `配置项 max_body 必须是整数，收到 'abc'（来自环境变量 SHOP_MAX_BODY）`。

---

## 十一、自测（10 题，含 3 道报错排查；答案平铺在每题下方）

### 第 1 题（类属性 vs 实例属性）

```python
class Box:
    tag = "默认"
    def __init__(self, n):
        self.n = n
a = Box(1)
b = Box(2)
a.tag = "A的"
b.n += 10
print(Box.tag, a.tag, b.tag, a.n, b.n)
```

输出是什么？

**答案**：`默认 A的 默认 1 12`。`a.tag = "A的"` 只给 `a` 新建实例属性遮住类属性，`Box.tag` 和 `b.tag` 仍是 `默认`；`b.n += 10` 只改 `b` 自己的 `n`，`a.n` 仍是 1。

### 第 2 题（可变类属性找 bug）

```python
class Cart:
    items = []
    def add(self, x):
        self.items.append(x)

c1, c2 = Cart(), Cart()
c1.add("番茄")
print(c2.items)
```

输出什么？怎么改？

**答案**：输出 `['番茄']`——`c2` 和 `c1` 共用类属性 `Cart.items` 这一个列表。修法：在 `__init__` 里写 `self.items = []`，每个实例各建一个列表。

### 第 3 题（配置优先级计算）

环境变量 `SHOP_PORT=9000`、`SHOP_MAX_BODY=2048`，命令行 `--port 8766 --max-text 300`。`port / max_body / max_text / host` 分别生效多少，来源是什么？

**答案**：`port=8766`（命令行）；`max_body=2048`（环境变量 `SHOP_MAX_BODY`）；`max_text=300`（命令行）；`host=127.0.0.1`（默认值）。规则是每个配置项各自比优先级：命令行 > 环境变量 > 默认值。

### 第 4 题（配置校验的边界）

`Config.from_env(env={"SHOP_MAX_TEXT": ""})` 和 `Config.from_env(env={"SHOP_MAX_TEXT": "abc"})` 分别发生什么？

**答案**：空串 `""` 被 `resolve` 当作「没设」，回落到默认值 `max_text=200`，不报错；`"abc"` 不是整数，`_coerce` 抛 `ConfigError: 配置项 max_text 必须是整数，收到 'abc'（来自环境变量 SHOP_MAX_TEXT）`。

### 第 5 题（相对导入与运行方式）

在 `assistant34/router.py` 里看到 `from . import data as D`。请回答：① `.` 指哪个目录？② 为什么 `python assistant34/service.py` 会报 `ImportError: attempted relative import with no known parent package`？③ 正确的启动命令是什么？

**答案**：① `.` 指当前包 `assistant34`，即找 `assistant34/data.py`。② 直接按文件路径运行，Python 不知道它属于哪个包，`__package__` 为 `None`，相对导入找不到「当前包」。③ `python -m assistant34.server`（本课演示脚本用 `python day34_service_demo.py` 从包外导入 `assistant34.service`）。

### 第 6 题（读懂 unittest 输出）

某次运行输出：

```text
Ran 62 tests in 2.291s
FAILED (failures=2, errors=1, skipped=1)
```

请回答：① 一共有几个测试方法？② 几个没通过？③ `failures` 和 `errors` 的区别？④ 如果有 2 个失败，其余 59 个通过，通过率是多少？<mark class="term-hl">unittest</mark> 判定为通过吗？

**答案**：① 62 个（`Ran 62 tests`，包含被跳过的）。② 3 个没通过（2 failures + 1 error）。③ `failures` 是断言不成立（`AssertionError`，行为不符预期）；`errors` 是测试代码自己抛了其他异常（测试没跑完）。④ `59/62 ≈ 95.16%`，但 unittest 判定 `FAILED`、退出码 1——它只认全绿，不认通过率。

### 第 7 题（报错排查 1）

在 `code/` 的上一级目录执行 `python -c "import assistant34"`，报：

```text
ModuleNotFoundError: No module named 'assistant34'
```

原因是什么？写出两种修法。

**答案**：Python 只在 `sys.path` 里找包，脚本启动时 `sys.path[0]` 是「当前工作目录」。在 `code/` 的上一级目录运行时，当前目录里没有 `assistant34/` 文件夹（它在 `code/` 里），所以找不到。修法：① `cd code` 后再运行；② 在代码里 `sys.path.insert(0, r"...\code")` 再 import（临时用法，不推荐长期这样写）。

### 第 8 题（报错排查 2）

```python
class NoSelf:
    def ask(text):
        return "OK"

NoSelf().ask("番茄还有货吗？")
```

报 `TypeError: NoSelf.ask() takes 1 positional argument but 2 were given`。为什么「明明只传了 1 个参数」却提示给了 2 个？

**答案**：调用 `a.ask("番茄还有货吗？")` 时，Python 自动把对象 `a` 作为第一个参数塞进去，等价于 `NoSelf.ask(a, "番茄还有货吗？")`，一共 2 个参数；而 `def ask(text):` 只定义了 1 个参数位置，所以报「给了 2 个」。修法：`def ask(self, text):`。

### 第 9 题（报错排查 3）

运行 `python -m unittest discover -s mytest`，里面只有一个 `check_demo.py`（内容是正常的 `TestCase`），结果输出 `Ran 0 tests in 0.000s` / `NO TESTS RAN`。原因是什么？列举至少两个会导致 `Ran 0 tests` 的原因。

**答案**：`unittest discover` 默认只发现文件名匹配 `test*.py` 的测试文件，`check_demo.py` 不以 `test` 开头，根本没被加载。导致 `Ran 0 tests` 的三个常见原因：① 文件名不是 `test*.py`；② 文件里没有继承 `unittest.TestCase` 的类，或方法名不以 `test` 开头；③ `-s` 指向的目录不对 / 空目录。

### 第 10 题（边界值 + 回归测试的意义）

① `max_text=200` 时，199 字、200 字、201 字分别返回什么？② `max_body=4096` 字节最多装多少个纯汉字（每字 3 字节），余几字节？③ 为什么说「新旧 19 条逐字相同」比「程序跑通不报错」更能证明重构没改坏？

**答案**：① 199 放行、200 放行、201 返回 `TOO_LONG 413`（`>` 才拒绝，200 是闭区间上界）。② `4096 ÷ 3 = 1365` 余 1，最多 1365 个纯汉字（4095 字节），剩 1 字节不够装第 1366 个字（实际请求体还要扣掉 JSON 外壳的字节）。③ 「不报错」只说明程序没崩，不证明结果对——比如路由守卫写错，程序照样跑，只是把好评留言误判成反问澄清；「逐字相同」要求 19 条消息的 `route / intent / reply` 与第 32 课原文件完全一致，任何一个字不同都会 FAIL 并指出是哪条消息，这才是「行为不变」的硬证据。

---

## 十二、本课图解与文件清单

### 图解

- 源文件：`第34课_类与模块化重构_unittest_图解.excalidraw`
- 预览图：`第34课_类与模块化重构_unittest_图解.png`（及同名 `.jpg`）
- 视觉论点：**配置外提、类收拢、包分层之后行为一字不改；unittest 把 55 项 print 自检变成 62 个可重复、可挑选、会亮红灯的测试。**
- 结构：左列「重构前的散装摊子 + 三个痛点」→ 中列「assistant34 包目录树 + 三刀（配置外提 / 类收拢 / 包分层）」→ 右列「unittest 运行输出 + 改坏断言的 FAILED 证据 + 回归 19/19 逐字相同」→ 底部「手算四条」。
- 图中证据都是本课实跑输出：`Ran 62 tests in 2.291s` / `OK`、`AssertionError: 201 != 200`、`FAILED (failures=1)`、`配置 8765 → 环境 9000 → 命令行 0 ⇒ 0`、`max_text=5：7 字 TOO_LONG 413 / 4 字 ok`。

### 本课新增/改动文件

| 路径 | 说明 |
|---|---|
| `assistant34/__init__.py` | 包门面，v2.0.0，导出 Config / ChatService / handle |
| `assistant34/config.py` | 配置分离：默认值 < `SHOP_*` < 命令行，含校验与来源账本 |
| `assistant34/service.py` | 重构版 ChatService(config, handler) |
| `assistant34/server.py` | 重构版 HTTP 门面 make_server(config) |
| `assistant34/data.py` `router.py` `task.py` `feedback.py` `assistant.py` | 原 `day32_*` 搬入包，改相对导入 |
| `assistant34/tests/__init__.py` + 4 个 `test_*.py` | 62 个测试 / 167 个断言 |
| `day34_class_basics.py` | 类基本功 5 段演示 |
| `day34_config_demo.py` | 三层配置来源表 |
| `day34_inspect.py` | 包与模块的「身份证」 |
| `day34_service_demo.py` | 重构版 ChatService 4 种输入 |
| `day34_unittest_basics.py` | unittest 五种结局演示 |
| `day34_errors.py` | 10 个真实坑 |
| `day34_handcalc.py` | 手算八段 |
| `code/_hw34_check.py` | 作业复核 15 项 |
| `code/服务日志34.log` `服务访问34.log` | 演示脚本产生的日志（可打开对照格式） |

---

## 十三、英语术语总表（本课）

![第34课｜把散落的零件收进工具箱：类与模块化重构 + unittest 自动化测（6/6）](/images/lessons/py-tech-stack/34-unittest-06.webp)

| 英文 | 读音提示 | 含义 | 一句话记 |
|---|---|---|---|
| class | 克拉斯 | 类 / 图纸 | 图纸不干活，实例才干活 |
| instance | 因斯腾斯 | 实例 / 对象 | `a = ChatService()` 造出来的那个 |
| attribute | 阿特里比尤特 | 属性 | 对象身上的变量 |
| method | 麦瑟德 | 方法 | 类里的函数，第一个参数是 `self` |
| `__init__` | 因尼特 | 初始化方法 | 造对象时自动跑一次 |
| self | 塞欧夫 | 这个对象自己 | `a.ask(x)` ≡ `类.ask(a, x)` |
| class attribute | 克拉斯 阿特里比尤特 | 类属性 | 所有实例共用；可变的别放这 |
| instance attribute | 因斯腾斯 阿特里比尤特 | 实例属性 | 每个对象自己一份 |
| inherit / subclass | 因海瑞特 / 萨布克拉斯 | 继承 / 子类 | `class ConfigError(ValueError)` |
| override | 欧沃赖德 | 重写 / 遮蔽 | 子类或实例的同名属性盖住上一层 |
| classmethod | 克拉斯麦瑟德 | 类方法 | 第一个参数 `cls`，用来造对象 |
| staticmethod | 斯泰提克麦瑟德 | 静态方法 | 挂在类下面的普通函数 |
| config | 康菲格 | 配置 | 一换机器就要改的数字 |
| default | 迪佛特 | 默认值 | 最低优先级兜底 |
| environment variable | 因外恩门特 瓦瑞额博 | 环境变量 | `SHOP_PORT=9000` |
| precedence | 普瑞西登斯 | 优先级 | 命令行 > 环境变量 > 默认值 |
| coerce | 扣厄斯 | 强制转换 + 校验 | `_coerce` |
| resolve | 瑞造夫 | 合成最终配置 | `Config.resolve` |
| module | 摩久尔 | 模块 | 一个 `.py` 文件 |
| package | 帕克吉 | 包 | 文件夹 + `__init__.py` |
| relative import | 瑞勒提夫 因波特 | 相对导入 | `from . import data` |
| absolute import | 阿布索鲁特 因波特 | 绝对导入 | `from assistant34.config import Config` |
| circular import | 瑟Q勒 因波特 | 循环导入 | A 导 B、B 又导 A |
| dependency injection | 迪彭登西 因杰克申 | 依赖注入 | 依赖从外面递进来 |
| fixture | 菲克瑟 | 夹具 | `setUp` / `tearDown` |
| assertion | 阿瑟申 | 断言 | `assertEqual` |
| failure / error | 费留尔 / 艾若 | 失败 / 错误 | 断言不成立 / 测试自己炸了 |
| skipped | 斯基普特 | 跳过 | `@unittest.skip` |
| subTest | 萨布泰斯特 | 子测试 | 循环多组数据 |
| discover | 迪斯卡沃 | 自动发现测试 | `python -m unittest discover` |
| regression test | 瑞格瑞申 泰斯特 | 回归测试 | 新旧逐字对照 |
| refactor | 瑞法克特 | 重构 | 对外行为不变，改内部结构 |
| golden master | 够登 马斯特 | 黄金对照 | 用旧版输出当标准答案 |

---

## 十四、一句话总结与下一站

> **一句话记住**：类把「数据 + 动作」收进一张图纸，配置把「会变的数字」请出代码，包把「散落的文件」收进带门牌的工具箱，`unittest` 把「打印出来的自检」变成会亮红灯、能挑着跑、可重复的质检流水线；而回归测试用「新旧逐字相同」证明这一整套搬家没有改坏任何一个答案。

- **本课完成**：第 34 课（Python 工程化②）——`assistant34` 包（9 个模块 + 4 个测试模块）、`Config` 三层配置、`ChatService(config, handler)`、`make_server(config)`、62 个 unittest 测试 / 167 个断言、10 个坑、手算八段、回归 19/19 逐字相同。
- **下一站**：**Python 工程化③ 项目交付与轻量 Web 框架对照**——给 `assistant34` 补 `README.md` 与 `requirements.txt`（纯标准库也写清说明）、用 `pyproject.toml` 把包做成可安装（本地 `pip install -e .` 实测），再把标准库门面与轻量框架（Flask/FastAPI 写法）做对照；具体以 `progress_tech.md` 的「下一站」为准。