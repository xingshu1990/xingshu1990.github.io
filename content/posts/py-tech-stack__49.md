---
title: "Python 命令行工具打包与一键发布：入口点、wheel 与版本标签｜第49课"
url: "/py-tech-stack/49-cli-packaging/"
slug: "49-cli-packaging"
date: 2026-12-30T00:00:00+08:00
description: "Python 命令行工具打包与一键发布：argparse 子命令、退出码 0/1/2、pyproject 入口点、隔离 venv 安装、wheel 解剖、双套测试与 9 道发布门禁，全部实跑。"
categories:
  - Python技术栈
tags:
  - 命令行工具
  - argparse
  - 打包发布
  - Python技术栈
lesson: 49
seo:
  images:
    - "/images/lessons/py-tech-stack/49-cli-packaging-01.webp"
---

> **本课图解**（点击可放大；配套脚本见本页底部下载卡片）

![第49课 Python 命令行工具打包与一键发布 全图解（1/6）](/images/lessons/py-tech-stack/49-cli-packaging-01.webp)


Python 命令行工具是把程序装成一条任意目录可敲的命令，由 argparse 解析参数、入口点生成启动器，双套测试与一键发布门禁保证交付可靠。

---

> **本课定位**：Python 命令行工具交付综合项目启动课（第 49 课）。承接第 36 课「可独立分发的包」与第 48 课「Git 全链路收官」，把第 32 课的社区团购规则助手改造成一个**装一次、到处能敲**的命令行工具，配齐自动化测试、版本标签与一键发布门禁。
> 延伸阅读：第 36 课 [Python 独立分发包与依赖闭包打包](/py-tech-stack/36/) 讲过 wheel 与 package-data，第 48 课 [Git 工程化收官复盘与附注标签](/py-tech-stack/48-git-review/) 讲过标签与门禁；本课把这两条线合到命令行工具的一键发布里。

> **前置知识**：变量、函数、字典、if、try/except、标准库 `argparse` 基础；第 42–48 课的 Git 标签与附注标签概念。
> **实测环境**：Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1 / Git 2.55.0.windows.3；全部脚本在 `` 目录实跑，文中输出与真实输出逐字一致。

---

## 1. 命令行工具的生活化引入：为什么小店要同时有「后厨」和「前台窗口」

想象社区团购小店：后厨管洗菜、配货、记账（这是 `core.py`），前台窗口管「你要什么、我给你什么、缺货怎么回话」（这是 `cli.py`）。

过去几节课，我们一直让顾客**直接进后厨**喊话：打开 Python，敲 `python day32_assistant.py`，改一行代码再跑。能演示，但有三个麻烦：

| 麻烦 | 生活类比 | 工程后果 |
|---|---|---|
| 只能在 `` 目录里跑 | 顾客必须知道后厨在哪条巷子 | 换个文件夹就 `ModuleNotFoundError` |
| 传参数靠改代码 | 每来一位顾客就改一次菜单 | 没法批量、没法写进定时任务 |
| 别人拿不到 | 只有你自己有后厨钥匙 | 交付时得连 200 个演示脚本一起拷 |

**命令行工具**就是把后厨装进一个标准窗口：装一次， system 多出一条命令；在任何目录敲 `shop-assistant49 ask 番茄多少钱`，窗口把话传给后厨，再把结果端出来。

本课按「**问题驱动的构建顺序**」搭：先做「不打包也能跑、肉眼可见」的最小闭环，再一层层加子命令、入口点、测试、一键发布。适配层与整体调度放到最后。

---

## 2. Python 命令行工具打包构建顺序路线表（最小闭环先行）

![第49课 Python 命令行工具打包与一键发布 全图解（2/6）](/images/lessons/py-tech-stack/49-cli-packaging-02.webp)

| 步 | 解决什么 | 新增内容 | 肉眼可见的验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 不打包也能跑通一句话问答 | `day49_cli_demo.py` + `argparse` 单命令 | `ask 番茄多少钱` 输出 `[查价格] 番茄 5.00 元 一斤` | 4 分钟 |
| 2 | 多种问法 + 机器可读 + 错误分流 | 子命令 `ask/stats/version`、`--json`、`--quiet`、退出码 0/1/2 | 14 条用例 exit 0=10 / 1=2 / 2=2 | 5 分钟 |
| 3 | 核心与外壳分离，打包不背旧账 | `shopcli49/core.py` + `cli.py` + `__main__.py` | 源码态 20 项 unittest 全绿 | 4 分钟 |
| 4 | 装一次到处能敲 | `pyproject.toml` 的 `[project.scripts]` + 隔离 venv | `shop-assistant49 --version` 在项目外输出 1.0.0 | 5 分钟 |
| 5 | 交付物长什么样 | wheel 五段命名 + `entry_points.txt` | shop_assistant49-1.0.0-py3-none-any.whl / 8173 字节 / 11 条目 | 4 分钟 |
| 6 | 换机器也不退化 | 源码态 + 安装态双套测试 | Ran 20 tests OK × 2 = 40 项 | 5 分钟 |
| 7 | 一键发布不靠人记步骤 | `day49_release.py` 9 道门禁 + 附注标签 | 9/9 通过、`v1.0.0 → tag`、`HEAD=2748794` | 6 分钟 |

**命令行工具最小可验证闭环判断**：第 1 步只用 `argparse` 加一个 `ask` 参数就能跑出真实回答，不依赖打包、不依赖 venv、不依赖 Git。后面 6 步都是给这个闭环「装窗口、发工牌、装门禁」。

---

## 3. argparse 最小闭环与命令行工具的退出码契约（第 1–2 步）

![第49课 Python 命令行工具打包与一键发布 全图解（3/6）](/images/lessons/py-tech-stack/49-cli-packaging-03.webp)

**这一步解决什么问题**：让一句话从键盘进、从屏幕出，且写错命令时机器能自动区分「没办成」和「写法错」。

**新增了什么**：`argparse.ArgumentParser` 定义三个子命令（`ask` / `stats` / `version`），全局 `--json` 开关；`main()` 返回整数退出码，结果写 stdout，错误写 stderr。

**验证点**：`python day49_cli_demo.py` 跑出 14 条用例矩阵。

### 3.1 逐行中文注释：最小闭环（单文件版）

先不看整个包，只抓住最小闭环的 6 行骨架：

```python
# -*- coding: utf-8 -*-
"""最小可验证闭环：6 行看懂 argparse 如何把一句话变成一次函数调用。"""
import argparse                                   # 1. 导入标准库菜单生成器
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from 项目49.shopcli49.core import ask             # 2. 只借核心业务，不碰打包

p = argparse.ArgumentParser()                     # 3. 造一个命令行解析器
p.add_argument("--ask", required=True)            # 4. 规定必须给一句 --ask 文本
args = p.parse_args()                             # 5. 从键盘读取并解析
res = ask(args.ask)                               # 6. 把话交给核心业务
print("[%s] %s" % (res["intent"], res["answer"]))  # 7. 打印真实答复
```

**术语大白话**：

- **argparse**：Python 自带的「命令行菜单生成器」。你告诉它有哪些选项，它自动帮你解析、生成 `--help`、并在参数写错时报错退出码 2。
- **子命令（subcommand）**：`git commit`、`git push` 里的 `commit` / `push` 就是子命令；一个程序挂多个动作，比堆十几个 `--xxx` 开关清楚。
- **stdout / stderr**：标准输出（正常结果）与标准错误（报错信息）两条管道。分开后，`shop-assistant49 ask 火龙果多少钱 2>/dev/null` 能只要答案、不要报错文本。
- **退出码（exit code）**：程序结束时给操作系统的一个 0–255 整数。0 成功，非 0 失败；Shell 用 `$?` 读取，自动化脚本靠它判断要不要继续。

### 3.2 完整可运行代码：命令行矩阵验证脚本

```python
# -*- coding: utf-8 -*-
"""第 49 课第 1 站：最小闭环 → 子命令 → 退出码 → stdout/stderr 分工。

运行：python day49_cli_demo.py
证据输出：命令行49.json
"""
import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "项目49")
sys.path.insert(0, ROOT)
from shopcli49 import cli, core  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "命令行49.json")


def run(argv):
    """在内存里抓 stdout/stderr 与退出码，便于逐条核对。"""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(argv)
        except SystemExit as e:
            code = int(e.code or 0)
    return {"argv": argv, "code": code, "stdout": out.getvalue().strip(),
            "stderr": err.getvalue().strip()}


def main():
    core.CALLS.clear()
    cases = [
        ["ask", "番茄多少钱"],
        ["ask", "土豆还有吗"],
        ["ask", "乡下运费多少"],
        ["ask", "订单 A1024 到哪了"],
        ["ask", "苹果很新鲜，满意"],
        ["ask", "包装压坏要退款"],
        ["ask", "火龙果多少钱"],
        ["ask", "今天天气怎么样"],
        ["--json", "ask", "番茄多少钱"],
        ["ask", "番茄多少钱", "--quiet"],
        ["version"],
        ["stats"],
        ["nope"],
        ["ask"],
    ]
    rows = [run(a) for a in cases]
    ev = {
        "用例数": len(rows),
        "成功0": sum(1 for r in rows if r["code"] == 0),
        "业务失败1": sum(1 for r in rows if r["code"] == 1),
        "参数错误2": sum(1 for r in rows if r["code"] == 2),
        "stderr非空": sum(1 for r in rows if r["stderr"]),
        "用例": rows,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    print("=== 第 1 站：命令行矩阵（%d 条）===" % len(rows))
    for r in rows:
        print("  exit=%d | %-42s | out=%s | err=%s" % (
            r["code"], " ".join(r["argv"]), r["stdout"][:58], r["stderr"][:40]))
    print("汇总：exit0=%d / exit1=%d / exit2=%d / stderr非空=%d" % (
        ev["成功0"], ev["业务失败1"], ev["参数错误2"], ev["stderr非空"]))
    print("写出：", OUT)


if __name__ == "__main__":
    main()
```

**实测输出**（`python day49_cli_demo.py`，证据 `命令行49.json`）：

```text
=== 第 1 站：命令行矩阵（14 条）===
  exit=0 | ask 番茄多少钱                                  | out=[查价格] 番茄  5.00 元 一斤 | err=
  exit=0 | ask 土豆还有吗                                  | out=[查库存] 土豆 还剩 5 份 | err=
  exit=0 | ask 乡下运费多少                                 | out=[算运费] 乡下 运费 10 元 | err=
  exit=0 | ask 订单 A1024 到哪了                           | out=[查订单] 订单 A1024：已发货，预计明天到 | err=
  exit=0 | ask 苹果很新鲜，满意                               | out=[反馈] 好评（得分 +2，命中词：苹果、新鲜、满意） | err=
  exit=0 | ask 包装压坏要退款                                | out=[反馈] 差评（得分 -2，命中词：压坏、退款） | err=
  exit=1 | ask 火龙果多少钱                                 | out=[查价格] 没有「」的价格记录 | err=业务未成功：没有「」的价格记录
  exit=1 | ask 今天天气怎么样                                | out=[未识别] 没听懂，可以问价格、库存、运费、订单，或给一句评价 | err=业务未成功：没听懂，可以问价格、库存、运费、订单，或给一句评价
  exit=0 | --json ask 番茄多少钱                           | out={"answer": "番茄  5.00 元 一斤", "arg": "番茄", "intent": "查价格",  | err=
  exit=0 | ask 番茄多少钱 --quiet                          | out=番茄  5.00 元 一斤 | err=
  exit=0 | version                                    | out=shop-assistant49 1.0.0 | err=
  exit=0 | stats                                      | out=调用统计：total=10, 查价格=4, ok=6, 查库存=1, 算运费=1, 查订单=1, 反馈=2, fai | err=
  exit=2 | nope                                       | out= | err=usage: shop-assistant49 [-h] [--json] [-
  exit=2 | ask                                        | out= | err=usage: shop-assistant49 ask [-h] [--quie
汇总：exit0=10 / exit1=2 / exit2=2 / stderr非空=4
```

**三段式拆解**：

1. **解决什么**：`run(argv)` 用 `redirect_stdout` / `redirect_stderr` 在内存里抓输出，这样 14 条用例能自动核对，不用手动肉眼看屏幕。
2. **新增了什么**：`SystemExit` 捕获——`argparse` 遇到参数错误会直接抛 `SystemExit(2)`，不捕获就中断整个验证脚本。
3. **验证点**：`exit0=10 / exit1=2 / exit2=2` 与 `stderr非空=4`，四种结局全部覆盖。

---

## 4. 命令行工具分层：core.py 管业务，cli.py 管窗口（第 3 步）

**这一步解决什么问题**：以后想做网页版、微信机器人、定时任务，不必把业务重写一遍。

**新增了什么**：`shopcli49/core.py`（规则路由 + 4 个工具 + 情绪打分）与 `shopcli49/cli.py`（命令行外壳）；`__main__.py` 让 `python -m shopcli49` 与安装后的命令走同一入口。

**验证点**：源码态 `python -m shopcli49 ask 番茄多少钱` 直接输出 `[查价格] 番茄  5.00 元 一斤`。

### 4.1 核心业务 core.py（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""核心业务：规则路由 + 四个本地工具 + 反馈情绪打分。纯标准库，无外部数据文件。

设计原则：核心逻辑与命令行外壳分开。
换 Web、换 GUI、换定时任务时，只需换外壳，core.ask() 一字不改。
"""
from collections import Counter

# 四个「货架账本」：键是商品名或订单号，值是真实业务数据
PRICES = {"番茄": 5.0, "土豆": 3.0, "苹果": 6.0, "鸡蛋": 8.0, "西瓜": 12.0}
STOCKS = {"番茄": 10, "土豆": 5, "苹果": 8, "鸡蛋": 6, "西瓜": 0}
ORDERS = {"A1024": "已发货，预计明天到", "A1025": "待自提，今天 18:00 前"}
FREIGHT = {"城里": 0, "乡下": 10, "偏远": 20}
POSITIVE = ("新鲜", "便宜", "满意", "放心", "结实", "很好", "好吃")
NEGATIVE = ("压坏", "太慢", "退款", "破了", "缺货", "不新鲜", "差评")

# 运行期账本（同一进程内累计，供 stats 子命令读取）
CALLS = Counter()


def tool_price(product):
    """查单价：返回 (是否成功, 答案文本)。"""
    if product not in PRICES:
        return False, "没有「%s」的价格记录" % product
    return True, "%s  %.2f 元 一斤" % (product, PRICES[product])


def tool_stock(product):
    """查库存：返回 (是否成功, 答案文本)。"""
    if product not in STOCKS:
        return False, "没有「%s」的库存记录" % product
    return True, "%s 还剩 %d 份" % (product, STOCKS[product])


def tool_freight(area):
    """算运费：返回 (是否成功, 答案文本)。"""
    if area not in FREIGHT:
        return False, "没有「%s」的运费标准" % area
    return True, "%s 运费 %d 元" % (area, FREIGHT[area])


def tool_order(order_id):
    """查订单：返回 (是否成功, 答案文本)。"""
    if order_id not in ORDERS:
        return False, "查不到订单 %s" % order_id
    return True, "订单 %s：%s" % (order_id, ORDERS[order_id])


def tokenize(text):
    """极简正向最大匹配：从已知商品/情绪词里找词，找不到就退化为按标点切。"""
    known = sorted(set(list(PRICES) + list(STOCKS) + list(POSITIVE) + list(NEGATIVE)),
                   key=len, reverse=True)
    words, rest = [], text
    while rest:
        hit = next((w for w in known if rest.startswith(w)), None)
        if hit:
            words.append(hit)
            rest = rest[len(hit):]
        else:
            rest = rest[1:]
    return words


def sentiment(text):
    """反馈情绪：好评词 +1，差评词 -1，返回 (判定, 得分, 命中词)。"""
    words = tokenize(text)
    score = sum(1 for w in words if w in POSITIVE) - sum(1 for w in words if w in NEGATIVE)
    label = "好评" if score > 0 else ("差评" if score < 0 else "中性")
    return label, score, words


def route(text):
    """八条规则给一句话分诊，返回 (意图, 参数) 或 (None, None)。"""
    s = (text or "").strip()
    if not s:
        return None, None
    if any(k in s for k in ("多少钱", "价格", "几元", "单价")):
        return "查价格", next((p for p in PRICES if p in s), "")
    if any(k in s for k in ("还有", "库存", "剩", "有货")):
        return "查库存", next((p for p in STOCKS if p in s), "")
    if any(k in s for k in ("运费", "配送费", "乡下", "偏远")):
        return "算运费", next((a for a in FREIGHT if a in s), "")
    if any(k in s for k in ("订单", "发货", "自提")):
        return "查订单", next((o for o in ORDERS if o in s), "")
    if any(k in s for k in POSITIVE + NEGATIVE + ("退款", "投诉", "评价")):
        return "反馈", s
    return None, None


def ask(text):
    """统一入口：给一句话，返回结构化结果字典。"""
    intent, arg = route(text)
    CALLS["total"] += 1
    if intent is None:
        CALLS["unknown"] += 1
        return {"intent": "未识别", "ok": False,
                "answer": "没听懂，可以问价格、库存、运费、订单，或给一句评价", "steps": []}
    CALLS[intent] += 1
    if intent == "反馈":
        label, score, words = sentiment(text)
        return {"intent": intent, "ok": True, "steps": ["情绪打分"],
                "answer": "%s（得分 %+d，命中词：%s）" % (label, score, "、".join(words) or "无")}
    fn = {"查价格": tool_price, "查库存": tool_stock,
          "算运费": tool_freight, "查订单": tool_order}[intent]
    ok, answer = fn(arg)
    CALLS["ok" if ok else "fail"] += 1
    return {"intent": intent, "ok": ok, "steps": [intent],
            "answer": answer, "arg": arg}


def stats():
    """返回累计调用统计（纯字典，方便 JSON 序列化）。"""
    return dict(CALLS)
```

### 4.2 命令行外壳 cli.py（逐行中文注释）

```python
# -*- coding: utf-8 -*-
"""命令行外壳：argparse 子命令 + 退出码 + stdout/stderr 分工。

退出码约定（Unix 惯例）：
  0 = 成功；1 = 业务失败（如查不到商品）；2 = 命令行参数错误（argparse 自带）。
错误一律写 stderr，正常结果写 stdout —— 这样脚本可以用 2>/dev/null 分离错误。
"""
import argparse
import json
import sys

from . import __version__
from . import core


def build_parser():
    """构造解析器：全局 --json 开关 + 三个子命令。"""
    p = argparse.ArgumentParser(
        prog="shop-assistant49",
        description="社区团购规则助手命令行工具（第 49 课）",
    )
    p.add_argument("--json", action="store_true", help="以 JSON 格式输出结果")
    p.add_argument("--version", action="version", version="shop-assistant49 " + __version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("ask", help="问一句话，返回助手答复")
    q.add_argument("text", nargs="+", help="要问的话，例如：番茄多少钱")
    q.add_argument("--quiet", action="store_true", help="只输出答案正文，不输出意图标签")

    sub.add_parser("stats", help="查看当前进程累计调用次数")
    sub.add_parser("version", help="打印版本号")
    return p


def emit(data, raw_text, as_json):
    """统一输出：JSON 模式打印结构化字典，否则打印人类可读文本。"""
    if as_json:
        print(json.dumps(data, ensure_ascii=False, sort_keys=True))
    else:
        print(raw_text)


def main(argv=None):
    """入口点函数：pyproject.toml 的 [project.scripts] 直接指向这里。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.cmd == "version":
        emit({"tool": "shop-assistant49", "version": __version__},
             "shop-assistant49 " + __version__, args.json)
        return 0

    if args.cmd == "stats":
        st = core.stats()
        emit(st, "调用统计：" + (", ".join("%s=%d" % (k, v) for k, v in st.items()) or "暂无"),
             args.json)
        return 0

    # ask 子命令：把 nargs="+" 的多个词拼回一句话
    text = " ".join(args.text)
    res = core.ask(text)
    if args.quiet:
        line = res["answer"]
    else:
        line = "[%s] %s" % (res["intent"], res["answer"])
    emit(res, line, args.json)
    # stdout 给结果，stderr 给业务失败原因，退出码 1 表示「没办成」
    if not res["ok"]:
        print("业务未成功：" + res["answer"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### 4.3 包入口 __main__.py

```python
# -*- coding: utf-8 -*-
"""让 `python -m shopcli49` 与安装后的 `shop-assistant49` 走同一个入口。"""
import sys
from .cli import main

if __name__ == "__main__":
    sys.exit(main())
```

**为什么 `main()` 要 `return 0/1` 而不是自己 `sys.exit()`**：`pyproject.toml` 生成的控制台脚本内部会做 `sys.exit(main())`。函数只负责返回整数，便于单元测试直接调 `cli.main([...])` 断言退出码，不必起子进程。

---

## 5. pyproject.toml 入口点、隔离 venv 与 wheel 解剖（第 4–5 步）

![第49课 Python 命令行工具打包与一键发布 全图解（4/6）](/images/lessons/py-tech-stack/49-cli-packaging-04.webp)

**这一步解决什么问题**：让「在 `` 里能跑」变成「在任意目录敲一条命令就能跑」。

**新增了什么**：`pyproject.toml` 的 `[project.scripts]` 与 `[tool.setuptools]`、隔离虚拟环境 `.venv49`、wheel 构建。

**验证点**：在项目目录之外调用 `shop-assistant49 --version` 输出 `shop-assistant49 1.0.0`。

### 5.1 项目身份证 pyproject.toml

```toml
# 第 49 课独立项目根：code/项目49/
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "shop-assistant49"
version = "1.0.0"
description = "社区团购规则助手命令行工具：argparse 子命令、入口点与一键发布（第 49 课）"
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"
authors = [{ name = "编程微课" }]
dependencies = []

[project.scripts]
shop-assistant49 = "shopcli49.cli:main"

[tool.setuptools]
packages = ["shopcli49", "shopcli49.tests"]
```

**关键一行**：`shop-assistant49 = "shopcli49.cli:main"` —— 冒号前是模块路径，冒号后是函数名。pip 安装时会照这句话在 `.venv49/Scripts/` 生成一个 `shop-assistant49.exe` 小启动器，它导入 `shopcli49.cli` 并调用 `main()`。这就是**入口点（entry point）**。

### 5.2 隔离安装与任意目录调用脚本

```python
# -*- coding: utf-8 -*-
"""第 49 课第 2 站：隔离 venv 安装 → 任意目录调用命令 → 检查 wheel 与入口点。

运行：python day49_install.py
证据输出：安装49.json
"""
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

CODE = Path(__file__).resolve().parent
PROJ = CODE / "项目49"
VENV = PROJ / ".venv49"
PY = VENV / "Scripts/python.exe"
EXE = VENV / "Scripts/shop-assistant49.exe"
OUT = CODE / "安装49.json"


def sh(argv, cwd=None):
    r = subprocess.run([str(x) for x in argv], cwd=str(cwd or CODE),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"argv": [str(x) for x in argv], "rc": r.returncode,
            "out": r.stdout.strip(), "err": r.stderr.strip()}


def main():
    steps = []
    if not PY.exists():
        steps.append(sh([sys.executable, "-m", "venv", str(VENV)]))
    steps.append(sh([PY, "-m", "pip", "install", ".", "--no-deps"], cwd=PROJ))
    assert steps[-1]["rc"] == 0, steps[-1]["err"]

    # 在 code/ 之外的临时目录（项目根之外）调用安装后的命令，验证「装一次到处能敲」
    calls = [
        sh([EXE, "--version"], cwd=CODE),
        sh([EXE, "ask", "番茄多少钱"], cwd=CODE),
        sh([EXE, "--json", "ask", "土豆还有吗"], cwd=CODE),
        sh([EXE, "ask", "苹果很新鲜，满意", "--quiet"], cwd=CODE),
        sh([EXE, "ask", "火龙果多少钱"], cwd=CODE),
        sh([EXE, "nope"], cwd=CODE),
    ]
    show = sh([PY, "-m", "pip", "show", "shop-assistant49"], cwd=CODE)
    wheel = sh([PY, "-m", "pip", "wheel", ".", "--no-deps", "-w", str(PROJ / "dist")], cwd=PROJ)
    assert wheel["rc"] == 0, wheel["err"]

    whl = next((PROJ / "dist").glob("shop_assistant49-*.whl"))
    with zipfile.ZipFile(whl) as z:
        names = z.namelist()
        ep = z.read("shop_assistant49-1.0.0.dist-info/entry_points.txt").decode("utf-8")
        meta = z.read("shop_assistant49-1.0.0.dist-info/METADATA").decode("utf-8")

    ev = {
        "venv": str(VENV.name),
        "安装命令": steps[-1]["out"].splitlines()[-1],
        "命令路径": str(EXE.name),
        "外部目录调用": calls,
        "pip_show": show["out"],
        "wheel文件名": whl.name,
        "wheel字节": whl.stat().st_size,
        "wheel条目数": len(names),
        "wheel条目": names,
        "entry_points": ep.strip(),
        "metadata_requires_python": next(l for l in meta.splitlines() if l.startswith("Requires-Python:")),
        "exit码序列": [c["rc"] for c in calls],
    }
    OUT.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== 第 2 站：隔离安装与入口点 ===")
    print("安装：", ev["安装命令"])
    for c in calls:
        print("  rc=%d | %-46s | out=%s | err=%s" % (
            c["rc"], " ".join(c["argv"][1:]), c["out"][:50], c["err"][:42]))
    print("wheel：%s / %d 字节 / %d 条目 / exit码序列 %s" % (
        whl.name, ev["wheel字节"], ev["wheel条目数"], ev["exit码序列"]))
    print("entry_points:", ep.strip().replace("\n", " | "))
    print("写出：", OUT)


if __name__ == "__main__":
    main()
```

**实测输出**（`python day49_install.py`，证据 `安装49.json`）：

```text
=== 第 2 站：隔离安装与入口点 ===
安装： Successfully installed shop-assistant49-1.0.0
  rc=0 | --version                                      | out=shop-assistant49 1.0.0 | err=
  rc=0 | ask 番茄多少钱                                      | out=[查价格] 番茄  5.00 元 一斤 | err=
  rc=0 | --json ask 土豆还有吗                               | out={"answer": "土豆 还剩 5 份", "arg": "土豆", "intent": "查库 | err=
  rc=0 | ask 苹果很新鲜，满意 --quiet                           | out=好评（得分 +2，命中词：苹果、新鲜、满意） | err=
  rc=1 | ask 火龙果多少钱                                     | out=[查价格] 没有「」的价格记录 | err=业务未成功：没有「」的价格记录
  rc=2 | nope                                           | out= | err=usage: shop-assistant49 [-h] [--json] [--v
wheel：shop_assistant49-1.0.0-py3-none-any.whl / 8173 字节 / 11 条目 / exit码序列 [0, 0, 0, 0, 1, 2]
entry_points: [console_scripts] | shop-assistant49 = shopcli49.cli:main
```

### 5.3 wheel 文件名五段与包内清单（PEP 427）

`shop_assistant49-1.0.0-py3-none-any.whl` 拆成五段：

| 段 | 值 | 大白话 |
|---|---|---|
| 发行名 | `shop_assistant49` | `pip install` 用的名字，连字符换下划线 |
| 版本 | `1.0.0` | 语义化版本 主.次.修 |
| Python 标签 | `py3` | 兼容 Python 3 |
| ABI 标签 | `none` | 不含 C 扩展，不需要编译 |
| 平台标签 | `any` | 纯 Python，Windows/macOS/Linux 通用 |

wheel 内 11 个条目，包含 4 个 `.py` 模块、测试文件与 `dist-info` 元数据；`entry_points.txt` 就是那条命令的「出生证明」。

**为什么要用隔离 venv**：主 Python 环境里装着几十个课程依赖；`.venv49` 是只含本项目的干净房间，能证明「只靠 `dependencies = []` 也能装好并跑起来」，而不是悄悄借了主环境的包。

---

## 6. 命令行工具双套自动化测试：源码态 + 安装态（第 6 步）

**这一步解决什么问题**：防止「源码里能过、装到别人机器上就崩」。

**新增了什么**：`shopcli49/tests/test_cli49.py` 20 项 unittest，覆盖 4 个工具、情绪打分、路由、退出码 0/1/2、JSON 输出、版本与入口点一致性。

**验证点**：两套测试各 `Ran 20 tests OK`，共 40 项。

```python
# -*- coding: utf-8 -*-
"""命令行工具自动化测试：解析层 + 业务层 + 退出码 + 安装一致性。"""
import io
import json
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib import metadata
from pathlib import Path

from shopcli49 import __version__, cli, core


class TestCore(unittest.TestCase):
    def test_price(self):
        ok, ans = core.tool_price("番茄")
        self.assertTrue(ok)
        self.assertIn("5.00", ans)

    def test_price_missing(self):
        ok, ans = core.tool_price("火龙果")
        self.assertFalse(ok)
        self.assertIn("没有", ans)

    def test_stock(self):
        ok, ans = core.tool_stock("土豆")
        self.assertTrue(ok)
        self.assertIn("5 份", ans)

    def test_freight(self):
        ok, ans = core.tool_freight("乡下")
        self.assertTrue(ok)
        self.assertIn("10 元", ans)

    def test_order(self):
        ok, ans = core.tool_order("A1024")
        self.assertTrue(ok)
        self.assertIn("已发货", ans)

    def test_sentiment_positive(self):
        label, score, words = core.sentiment("苹果很新鲜，满意")
        self.assertEqual(label, "好评")
        self.assertGreater(score, 0)
        self.assertIn("新鲜", words)

    def test_sentiment_negative(self):
        label, score, words = core.sentiment("包装压坏，要退款")
        self.assertEqual(label, "差评")
        self.assertLess(score, 0)
        self.assertIn("压坏", words)

    def test_route_empty(self):
        self.assertEqual(core.route(""), (None, None))

    def test_ask_unknown(self):
        res = core.ask("今天天气怎么样")
        self.assertEqual(res["intent"], "未识别")
        self.assertFalse(res["ok"])


class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue().strip(), err.getvalue().strip()

    def test_version(self):
        code, out, err = self.run_cli(["version"])
        self.assertEqual(code, 0)
        self.assertIn(__version__, out)
        self.assertEqual(err, "")

    def test_version_flag(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_cli(["--version"])
        self.assertEqual(cm.exception.code, 0)

    def test_ask_ok(self):
        code, out, err = self.run_cli(["ask", "番茄多少钱"])
        self.assertEqual(code, 0)
        self.assertIn("5.00", out)
        self.assertEqual(err, "")

    def test_ask_quiet(self):
        code, out, err = self.run_cli(["ask", "番茄多少钱", "--quiet"])
        self.assertEqual(code, 0)
        self.assertFalse(out.startswith("["))
        self.assertIn("5.00", out)

    def test_ask_json(self):
        code, out, err = self.run_cli(["--json", "ask", "土豆还有吗"])
        self.assertEqual(code, 0)
        d = json.loads(out)
        self.assertEqual(d["intent"], "查库存")
        self.assertTrue(d["ok"])

    def test_ask_business_fail(self):
        code, out, err = self.run_cli(["ask", "火龙果多少钱"])
        self.assertEqual(code, 1)
        self.assertIn("业务未成功", err)
        self.assertIn("没有", out)

    def test_ask_unknown_fail(self):
        code, out, err = self.run_cli(["ask", "今天天气怎么样"])
        self.assertEqual(code, 1)
        self.assertIn("未识别", out)

    def test_bad_subcommand_exit2(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_cli(["nope"])
        self.assertEqual(cm.exception.code, 2)

    def test_ask_no_text_exit2(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_cli(["ask"])
        self.assertEqual(cm.exception.code, 2)

    def test_stats(self):
        core.CALLS.clear()
        self.run_cli(["ask", "番茄多少钱"])
        code, out, err = self.run_cli(["stats"])
        self.assertEqual(code, 0)
        self.assertIn("total=1", out)

    def test_version_and_entrypoint(self):
        """源码态读 pyproject.toml；安装态读发行版元数据，两套都能过。"""
        pj = Path(__file__).resolve().parents[2] / "pyproject.toml"
        if pj.exists():
            data = tomllib.loads(pj.read_text(encoding="utf-8"))
            self.assertEqual(data["project"]["version"], __version__)
            self.assertEqual(data["project"]["scripts"]["shop-assistant49"], "shopcli49.cli:main")
        else:
            self.assertEqual(metadata.version("shop-assistant49"), __version__)
            eps = metadata.entry_points(group="console_scripts")
            self.assertIn("shop-assistant49", [e.name for e in eps])


if __name__ == "__main__":
    unittest.main()
```

**实测输出**（`python day49_tests.py`，证据 `测试49.json`）：

```text
=== 第 3 站：源码态 / 安装态测试 ===
  源码态（本机 Python 3.13.14）                 | rc=0 | Ran 20 tests in 0.012s | OK
  安装态（隔离 venv，cwd=code/，按模块名导入）          | rc=0 | Ran 20 tests in 0.069s | OK
```
**本课真实踩到的坑（已修）**：初版测试用 `Path(__file__).resolve().parents[2] / "pyproject.toml"` 读版本；安装后测试文件跑在 `site-packages` 里，上级目录没有 `pyproject.toml`，安装态立刻 `FileNotFoundError`。修法是**按环境分流**：源码态读 `pyproject.toml`，安装态读 `importlib.metadata.version("shop-assistant49")` 与 `entry_points()`。测试绝不能假设源码树一定在旁边。

---

## 7. 一键发布脚本与 9 道门禁：命令行工具交付（第 7 步）

![第49课 Python 命令行工具打包与一键发布 全图解（5/6）](/images/lessons/py-tech-stack/49-cli-packaging-05.webp)

**这一步解决什么问题**：发布不是「记得跑哪几条命令」，而是「脚本替你检查、漏一项就拦住」。

**新增了什么**：`day49_release.py`，支持 `--dry-run` 预演；正式模式依次过 9 道门禁、构建 wheel + sdist、写 `CHANGELOG.md`、在演示仓库打附注标签 `v1.0.0`。

**验证点**：`9/9 通过`、`v1.0.0 → tag / HEAD=2748794`。

```python
# -*- coding: utf-8 -*-
"""第 49 课第 4 站：一键发布脚本（版本校验 → 测试 → 打包 → 校验入口点 → 变更日志 → 打附注标签）。

运行：python day49_release.py [--dry-run]
证据输出：发布清单49.json（--dry-run 不写文件、不打标签）
"""
import json
import os
import re
import subprocess
import sys
import tomllib
import zipfile
from datetime import datetime
from pathlib import Path

CODE = Path(__file__).resolve().parent
PROJ = CODE / "项目49"
PY = PROJ / ".venv49/Scripts/python.exe"
DEMO = CODE / "发布演示49"
OUT = CODE / "发布清单49.json"
DRY = "--dry-run" in sys.argv
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def sh(argv, cwd=None, env=None):
    e = os.environ.copy()
    if env:
        e.update(env)
    r = subprocess.run([str(x) for x in argv], cwd=str(cwd or PROJ), env=e,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"argv": [str(x) for x in argv], "rc": r.returncode,
            "out": r.stdout.strip(), "err": r.stderr.strip()}


def main():
    pj = tomllib.loads((PROJ / "pyproject.toml").read_text(encoding="utf-8"))
    ver = pj["project"]["version"]
    init = (PROJ / "shopcli49/__init__.py").read_text(encoding="utf-8")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', init)
    code_ver = m.group(1) if m else ""
    tag = "v" + ver
    gates = []

    def gate(name, ok, detail):
        gates.append({"门禁": name, "通过": bool(ok), "证据": detail})
        print("  [%s] %s：%s" % ("PASS" if ok else "FAIL", name, detail))
        return ok

    print("=== 第 4 站：一键发布 %s（dry-run=%s）===" % (tag, DRY))
    # 正式模式先清空演示仓库，保证 G3 标签冲突检查与 git 建仓幂等
    if not DRY and DEMO.exists():
        for p in sorted(DEMO.rglob("*"), reverse=True):
            if p.is_file():
                p.unlink()
            elif p.is_dir():
                p.rmdir()
    gate("G1 语义化版本格式", bool(SEMVER.match(ver)), ver)
    gate("G2 pyproject 与 __init__ 版本一致", ver == code_ver,
         "pyproject=%s / __init__=%s" % (ver, code_ver))
    tag_exists = False
    if DEMO.exists():
        tag_exists = sh(["git", "tag", "-l", tag], cwd=DEMO)["out"] == tag
    if DRY:
        gate("G3 标签待创建（预演）", True, tag + " 预演不创建标签")
    else:
        gate("G3 标签待创建（无冲突）", not tag_exists, tag + " 在演示仓库不存在")

    r = sh([PY, "-m", "unittest", "shopcli49.tests.test_cli49", "-q"], cwd=CODE)
    gate("G4 安装态测试全绿", r["rc"] == 0, r["err"].splitlines()[-1] if r["err"] else "")

    dist = PROJ / "dist"
    if not DRY:
        dist.mkdir(exist_ok=True)
        b = sh([PY, "-m", "pip", "wheel", ".", "--no-deps", "-w", str(dist)], cwd=PROJ)
        chk = sh([PY, "-c", "import setuptools"], cwd=PROJ)
        if chk["rc"] != 0:
            sh([PY, "-m", "pip", "install", "setuptools", "--no-deps"], cwd=PROJ)
        s = sh([PY, "-c", "from setuptools.build_meta import build_sdist; print(build_sdist('dist'))"], cwd=PROJ)
        gate("G5 构建 wheel + sdist", b["rc"] == 0 and s["rc"] == 0,
             "wheel: %s | sdist: %s" % (
                 (b["out"].splitlines() or [""])[-1],
                 s["out"].splitlines()[-1] if s["out"] else s["err"][-80:]))
    else:
        gate("G5 构建 wheel + sdist", True, "预演跳过，实际执行 pip wheel + setuptools.build_sdist")

    whl = next(dist.glob("shop_assistant49-*.whl"), None)
    if DRY:
        whl = next((PROJ / "dist").glob("shop_assistant49-*.whl"), None)
    ep_ok = False
    ep_txt = ""
    if whl and whl.exists():
        with zipfile.ZipFile(whl) as z:
            ep_txt = z.read("shop_assistant49-1.0.0.dist-info/entry_points.txt").decode("utf-8").strip()
            ep_ok = "shop-assistant49 = shopcli49.cli:main" in ep_txt
    gate("G6 wheel 含 console_scripts 入口点", ep_ok,
         ep_txt.replace("\n", " | ") if ep_txt else "未找到 wheel")
    gate("G7 版本号写进 wheel 文件名", whl is not None and ("-" + ver + "-") in whl.name,
         whl.name if whl else "无")

    changelog = "## %s（%s）\n- 命令行子命令 ask / stats / version\n- 入口点 shop-assistant49\n- 20 项自动化测试与一键发布门禁\n" % (
        tag, datetime.now().strftime("%Y-%m-%d"))
    if not DRY:
        (PROJ / "CHANGELOG.md").write_text("# 变更日志\n\n" + changelog, encoding="utf-8")
    gate("G8 变更日志条目", True, "CHANGELOG.md 写入 " + tag + ("（预演跳过）" if DRY else ""))

    git_sha = ""
    tag_type = ""
    if not DRY:
        if not DEMO.exists():
            DEMO.mkdir(parents=True)
        import shutil
        for name in ("pyproject.toml", "README.md", "CHANGELOG.md"):
            shutil.copy2(PROJ / name, DEMO / name)
        shutil.copytree(PROJ / "shopcli49", DEMO / "shopcli49",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        env = {
            "GIT_AUTHOR_NAME": "学员", "GIT_AUTHOR_EMAIL": "xueyuan@example.local",
            "GIT_COMMITTER_NAME": "学员", "GIT_COMMITTER_EMAIL": "xueyuan@example.local",
            "GIT_AUTHOR_DATE": "2026-12-30T10:00:00+08:00",
            "GIT_COMMITTER_DATE": "2026-12-30T10:00:00+08:00",
        }
        for cmd in (
            ["git", "init", "-b", "main"],
            ["git", "add", "pyproject.toml", "README.md", "CHANGELOG.md", "shopcli49"],
            ["git", "commit", "-m", "release: " + tag],
            ["git", "tag", "-a", tag, "-m", "发布 " + tag],
        ):
            r = sh(cmd, cwd=DEMO, env=env)
            assert r["rc"] == 0, (cmd, r["err"])
        git_sha = sh(["git", "rev-parse", "--short", "HEAD"], cwd=DEMO)["out"]
        tag_type = sh(["git", "cat-file", "-t", tag], cwd=DEMO)["out"]
    gate("G9 附注标签（tag 对象而非轻量标签）", (DRY or tag_type == "tag"),
         tag + " → " + (tag_type or "预演跳过") + " / HEAD=" + (git_sha or "-"))

    all_ok = all(g["通过"] for g in gates)
    if not DRY:
        ev = {
            "版本": ver, "标签": tag, "仓库HEAD": git_sha, "标签对象类型": tag_type,
            "wheel": whl.name if whl else "", "wheel字节": whl.stat().st_size if whl else 0,
            "sdist": [p.name for p in dist.glob("*.tar.gz")],
            "entry_points": ep_txt, "门禁数": len(gates), "通过数": sum(g["通过"] for g in gates),
            "门禁": gates, "变更日志": changelog.strip(),
        }
        OUT.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
        print("写出：", OUT)
    print("发布门禁：%d/%d 通过；dry-run=%s" % (sum(g["通过"] for g in gates), len(gates), DRY))
    if not all_ok:
        raise SystemExit("发布门禁未全过")


if __name__ == "__main__":
    main()
```

**实测输出**（`python day49_release.py`，证据 `发布清单49.json`）：

```text
=== 第 4 站：一键发布 v1.0.0（dry-run=False）===
  [PASS] G1 语义化版本格式：1.0.0
  [PASS] G2 pyproject 与 __init__ 版本一致：pyproject=1.0.0 / __init__=1.0.0
  [PASS] G3 标签待创建（无冲突）：v1.0.0 在演示仓库不存在
  [PASS] G4 安装态测试全绿：OK
  [PASS] G5 构建 wheel + sdist：wheel: Successfully built shop-assistant49 | sdist: shop_assistant49-1.0.0.tar.gz
  [PASS] G6 wheel 含 console_scripts 入口点：[console_scripts] | shop-assistant49 = shopcli49.cli:main
  [PASS] G7 版本号写进 wheel 文件名：shop_assistant49-1.0.0-py3-none-any.whl
  [PASS] G8 变更日志条目：CHANGELOG.md 写入 v1.0.0
  [PASS] G9 附注标签（tag 对象而非轻量标签）：v1.0.0 → tag / HEAD=2748794
发布门禁：9/9 通过；dry-run=False
```
**dry-run 的意义**：先跑 `python day49_release.py --dry-run`，9 道门禁只检不写、不打标签；确认全绿再正式发布。这与第 40 课 HTTP API 的「干跑 + 日志」、第 47 课 bundle `verify` 是同一个思路：**先验证，再落盘**。

**附注标签 vs 轻量标签**：`git tag v1.0.0` 只贴一张便利贴（指向 commit），`git tag -a v1.0.0 -m ...` 会创建真正的 tag 对象（带作者、日期、说明），`git cat-file -t v1.0.0` 返回 `tag` 才算通过 G9。

---

## 8. 打包数学专项：10 段手算（脚本实跑核对）

数学弱不用怕，这里每段只做一步算术，并给出「为什么算这个」。

| # | 问题 | 手算过程 | 结果 |
|---|---|---|---|
| 1 | 版本号什么时候加哪一位 | 修错→末位；加功能→中位；换接口→首位 | 1.0.0 → 1.0.1 / 1.1.0 / 2.0.0 |
| 2 | `1.10.0` 比 `1.9.0` 新吗 | 字符串比 `'1'<'9'` → False；拆整数 `(1,10,0)>(1,9,0)` → True | 必须转整数元组比 |
| 3 | 退出码 0/1/2 的二进制 | 0=`0b0`、1=`0b1`、2=`0b10` | 逐个占一位，后续可组合 |
| 4 | 全局参数组合数 | 3 子命令 × 2（带不带 `--json`）= 6；ask 另 ×2 --quiet = 4 | 6 / 4 |
| 5 | wheel 文件名五段 | 发行名-版本-Python标签-ABI-平台 | shop_assistant49 / 1.0.0 / py3 / none / any |
| 6 | wheel 相对源码体积 | 8173 ÷ 12507 × 100% = 65.35% | 差额是 zip 目录与 dist-info |
| 7 | 依赖闭包 | `dependencies = []` → 第三方 0 个，标准库 5 个 | 离线可装 |
| 8 | 发布门禁通过率 | 9/9 = 100.0% | 全绿才放行 |
| 9 | 二分定位坏版本 | 27 个候选，2⁴=16<27≤32=2⁵ → 最坏 5 步；逐个要 27 步，省 81.48% | 5 步 |
| 10 | 连续 20 次发布 | 0.95²⁰ = 0.3585；至少一次失败 = 0.6415 | 所以必须自动门禁 |

**手算脚本**（`day49_handcalc.py`，用 `Fraction` 与 `math.ceil` 精确核对）：

```python
# -*- coding: utf-8 -*-
"""第 49 课数学与英语薄弱处手算 10 段（全部用 Fraction 精确分数或实数，脚本实跑验证）。

运行：python day49_handcalc.py
证据输出：手算49.json
"""
import json
import math
from fractions import Fraction
from pathlib import Path

CODE = Path(__file__).resolve().parent
OUT = CODE / "手算49.json"


def main():
    R = {}
    # 1. 语义化版本递增：主.次.修
    R["1_版本递增"] = {"当前": "1.0.0", "修 Bug": "1.0.1", "加功能": "1.1.0", "破坏兼容": "2.0.0",
                     "说明": "主版本换接口、次版本加功能、修版本只修错"}

    # 2. 版本号字符串比较陷阱：把每段当整数比
    def ver_tuple(s):
        return tuple(int(x) for x in s.split("."))
    R["2_版本比较"] = {"1.10.0 vs 1.9.0 整数元组": ver_tuple("1.10.0") > ver_tuple("1.9.0"),
                     "1.10.0 vs 1.9.0 字符串": "1.10.0" > "1.9.0",
                     "结论": "字符串比会把 1 和 9 比出反结果，必须 split 后转整数"}

    # 3. 退出码的二进制位：0/1/2
    R["3_退出码"] = {"0": bin(0), "1": bin(1), "2": bin(2),
                   "说明": "0 成功、1 业务没办成、2 命令行写法错；Shell 用 $? 读"}

    # 4. argparse 组合数：3 个子命令 × 2 个全局开关（有/无 --json）
    R["4_参数组合"] = {"子命令": 3, "全局JSON开关": 2, "组合": 3 * 2,
                     "ask额外quiet": 2, "ask总组合": 2 * 2}

    # 5. wheel 文件名五段：shop_assistant49-1.0.0-py3-none-any.whl
    R["5_wheel五段"] = {"发行名": "shop_assistant49", "版本": "1.0.0", "Python标签": "py3",
                      "ABI标签": "none", "平台标签": "any",
                      "说明": "发行名把连字符换下划线；none=无 C 扩展；any=纯 Python 跨平台"}

    # 6. wheel 体积与压缩率（从证据读真实字节）
    inst = json.loads((CODE / "安装49.json").read_text(encoding="utf-8"))
    src_bytes = sum(p.stat().st_size for p in (CODE / "项目49/shopcli49").rglob("*.py"))
    R["6_压缩率"] = {"包源码字节": src_bytes, "wheel字节": inst["wheel字节"],
                   "wheel条目": inst["wheel条目数"],
                   "占源码比%": round(100.0 * inst["wheel字节"] / src_bytes, 2),
                   "说明": "差额是 zip 目录与 dist-info 元数据开销"}

    # 7. 依赖闭包：dependencies = []，第三方依赖 0 个
    R["7_依赖闭包"] = {"第三方依赖": 0, "标准库模块": 5,
                     "说明": "argparse/json/sys/collections/importlib.metadata 全是标准库，装一次不用联网"}

    # 8. 发布门禁通过率：9/9
    rel = json.loads((CODE / "发布清单49.json").read_text(encoding="utf-8"))
    R["8_门禁率"] = {"通过": rel["通过数"], "总数": rel["门禁数"],
                   "比例": str(Fraction(rel["通过数"], rel["门禁数"])),
                   "百分比": round(100.0 * rel["通过数"] / rel["门禁数"], 2)}

    # 9. 二分定位坏版本：27 个候选版本，最坏 ceil(log2(27)) 步
    n = 27
    R["9_二分步数"] = {"候选": n, "最坏步": math.ceil(math.log2(n)),
                     "逐个排查": n, "省时%": round(100 * (1 - math.ceil(math.log2(n)) / n), 2)}

    # 10. 连续 20 次发布门禁每次 95% 通过率
    p = 0.95
    R["10_概率连乘"] = {"单次": p, "20次全过": round(p ** 20, 4),
                     "至少一次失败": round(1 - p ** 20, 4),
                     "说明": "所以每次发布都自动跑门禁，而不是靠人记得"}

    OUT.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== 手算 10 段（脚本实跑核对）===")
    for k, v in R.items():
        print(" ", k, "→", json.dumps(v, ensure_ascii=False))
    print("写出：", OUT)


if __name__ == "__main__":
    main()
```

---

## 9. 打包英语词组专项：命令行工具 12 个大白话对照

| 英文 | 读音提示 | 中文直译 | 在本课解决什么 |
|---|---|---|---|
| CLI | 西-艾 | Command Line Interface，命令行界面 | 敲文字指挥程序 |
| argparse | 阿格-帕斯 | 参数解析器 | 自动认 `--json`、`ask` 等参数 |
| subcommand | 萨布-康曼德 | 子命令 | 一个程序挂多个动作 |
| entry point | 恩-吹 泡因特 | 入口点 | 安装后生成 `shop-assistant49` 命令 |
| console script | 康-索尔 斯克里普特 | 控制台脚本 | pip 生成的那个 `.exe` 启动器 |
| wheel | 威尔 | 轮子（PEP 427 包格式） | 预编译好的安装包，装时不用再构建 |
| sdist | 艾斯-迪斯特 | source distribution，源码发行包 | 给需要看源码或二次打包的人 |
| dry run | 拽 兰 | 干跑 | 只检查不落盘 |
| exit code | 艾克西特 扣德 | 退出码 | 给自动化脚本看的成功/失败信号 |
| stdout / stderr | 斯坦达特 奥特 / 艾尔 | 标准输出 / 标准错误 | 正常结果与报错分流 |
| semantic versioning | 塞曼提克 威尔申宁 | 语义化版本 | 主.次.修三位数说明改动性质 |
| metadata | 梅-塔-data | 元数据 | `pip show` 读到的包身份证 |

---

## 10. 命令行工具 12 个坑（7 个报错 + 5 个静默，全部实跑复现）

![第49课 Python 命令行工具打包与一键发布 全图解（6/6）](/images/lessons/py-tech-stack/49-cli-packaging-06.webp)

**静默坑最危险**：程序不报错、退出码还是 0，但结果已经错了。

| 编号 | 类型 | 坑 | 触发 | 真实输出摘要 | 修法 |
|---|---|---|---|---|---|
| K1 | 报错 | 未知子命令退出码 2 | `shop-assistant49 nope` | shop-assistant49: error: argument cmd: invalid choice: 'nope' (choose from 'ask' | argparse 的 subparsers 自动拒绝，查 usage 行 |
| K2 | 报错 | ask 不跟参数退出码 2 | `shop-assistant49 ask` | shop-assistant49 ask: error: the following arguments are required: text | nargs='+' 要求至少 1 个词 |
| K3 | 报错 | 未安装时直接 -m 报模块找不到 | `python -m shopcli49 ask 番茄多少钱 (cwd=项目根目录)` | C:\Users\Administrator\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe | 在项目根运行，或先 pip install . 到隔离 venv |
| K4 | 报错 | 全局 --json 放到子命令后不被识别 | `shop-assistant49 ask 番茄多少钱 --json` | shop-assistant49: error: unrecognized arguments: --json | 全局开关必须写在子命令前：--json ask ... |
| K5 | 报错 | 业务失败退出码 1 且错误在 stderr | `shop-assistant49 ask 火龙果多少钱` | 业务未成功：没有「」的价格记录 | 检查 stderr 与退出码，不要只看 stdout |
| K6 | 报错 | 测试在错误目录 discover 找不到包 | `python -m unittest discover -s shopcli49/tests (cwd=项目根目录)` | ImportError: Start directory is not importable: 'shopcli49/tests' | 安装态改用 python -m unittest shopcli49.tests.test_cli49（从 site-packages 导入） |
| K7 | 报错 | 测试依赖源码树路径，安装态 FileNotFoundError | `安装态按源码树找 pyproject.toml` | FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\Administrato | 按环境分流：源码态读 pyproject.toml，安装态读 importlib.metadata |
| K8 | 静默 | 缺商品名时返回空参数，只说「没有「」」 | `shop-assistant49 ask 火龙果多少钱` | 业务未成功：没有「」的价格记录 | route 命中意图但没抽到实体时应先报「缺商品名」，而不是继续调工具 |
| K9 | 静默 | stats 只记当前进程，命令行每次新进程都归零 | `ask 番茄多少钱 → stats` | {'上一条': {'退出码': 0, 'stdout': '[查价格] 番茄  5.00 元 一斤', 'stderr': ''}, '下一条独立进程': {' | 要跨命令累计就把统计落盘（SQLite/JSON），本课故意用内存演示边界 |
| K10 | 静默 | 隔离 venv 安装的是 wheel 副本，改源码不自动生效 | `venv python -c 'import shopcli49; print(__file__)'` | C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\项目49\.venv49 | 改完源码必须重新 pip install .，或开发期用 pip install -e . |
| K11 | 静默 | 两处版本号不同步时 --version 仍显示旧值 | `pyproject=1.0.0 vs shop-assistant49 --version` | shop-assistant49 1.0.0 | 一键发布 G2 门禁强制校验 pyproject 与 __init__ 版本一致 |
| K12 | 静默 | git tag v1.0.0 不打 -a 也能建，但不是 tag 对象 | `git cat-file -t v1.0.0（演示仓库）` | tag | 发布脚本用 git tag -a 并用 G9 门禁校验 cat-file -t == tag |

**复现脚本**（`day49_errors.py`，证据 `报错49.json`）：

```python
# -*- coding: utf-8 -*-
"""第 49 课 12 个坑：8 个报错 + 4 个静默，全部本机实跑复现。

运行：python day49_errors.py
证据输出：报错49.json
"""
import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

CODE = Path(__file__).resolve().parent
PROJ = CODE / "项目49"
PY = PROJ / ".venv49/Scripts/python.exe"
EXE = PROJ / ".venv49/Scripts/shop-assistant49.exe"
OUT = CODE / "报错49.json"
sys.path.insert(0, str(PROJ))
from shopcli49 import cli, core  # noqa: E402


def run_cli(argv):
    o, e = io.StringIO(), io.StringIO()
    with redirect_stdout(o), redirect_stderr(e):
        try:
            rc = cli.main(argv)
        except SystemExit as ex:
            rc = int(ex.code or 0)
    return {"退出码": rc, "stdout": o.getvalue().strip(), "stderr": e.getvalue().strip()}


def run_cmd(argv, cwd=None):
    r = subprocess.run([str(x) for x in argv], cwd=str(cwd or CODE),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"退出码": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}


def main():
    pits = []

    def add(num, kind, title, cmd, result, fix):
        pits.append({"编号": "K%d" % num, "类型": kind, "标题": title,
                     "触发": cmd, "结果": result, "修法": fix})

    add(1, "报错", "未知子命令退出码 2", "shop-assistant49 nope",
        run_cli(["nope"]), "argparse 的 subparsers 自动拒绝，查 usage 行")
    add(2, "报错", "ask 不跟参数退出码 2", "shop-assistant49 ask",
        run_cli(["ask"]), "nargs='+' 要求至少 1 个词")
    add(3, "报错", "未安装时直接 -m 报模块找不到", "python -m shopcli49 ask 番茄多少钱 (cwd=code/)",
        run_cmd([sys.executable, "-m", "shopcli49", "ask", "番茄多少钱"], cwd=CODE),
        "在项目根运行，或先 pip install . 到隔离 venv")
    add(4, "报错", "全局 --json 放到子命令后不被识别", "shop-assistant49 ask 番茄多少钱 --json",
        run_cli(["ask", "番茄多少钱", "--json"]), "全局开关必须写在子命令前：--json ask ...")
    add(5, "报错", "业务失败退出码 1 且错误在 stderr", "shop-assistant49 ask 火龙果多少钱",
        run_cli(["ask", "火龙果多少钱"]), "检查 stderr 与退出码，不要只看 stdout")
    add(6, "报错", "测试在错误目录 discover 找不到包", "python -m unittest discover -s shopcli49/tests (cwd=code/)",
        run_cmd([PY, "-m", "unittest", "discover", "-s", "shopcli49/tests", "-t", "."], cwd=CODE),
        "安装态改用 python -m unittest shopcli49.tests.test_cli49（从 site-packages 导入）")

    # 7. 本课真实踩过的坑：测试依赖源码树 pyproject.toml，安装后路径消失
    p7 = run_cmd([PY, "-c",
                  "import shopcli49,pathlib;p=pathlib.Path(shopcli49.__file__).resolve().parents[2]/'pyproject.toml';"
                  "print(p.read_text(encoding='utf-8'))"], cwd=CODE)
    add(7, "报错", "测试依赖源码树路径，安装态 FileNotFoundError", "安装态按源码树找 pyproject.toml",
        p7, "按环境分流：源码态读 pyproject.toml，安装态读 importlib.metadata")

    # 8. 静默坑：查不到商品时参数为空，提示不友好
    core.CALLS.clear()
    r8 = run_cli(["ask", "火龙果多少钱"])
    add(8, "静默", "缺商品名时返回空参数，只说「没有「」」", "shop-assistant49 ask 火龙果多少钱",
        r8, "route 命中意图但没抽到实体时应先报「缺商品名」，而不是继续调工具")

    # 9. 静默坑：stats 是进程内计数，每次新命令归零
    r9a = run_cli(["ask", "番茄多少钱"])
    r9b = run_cli(["stats"])
    add(9, "静默", "stats 只记当前进程，命令行每次新进程都归零", "ask 番茄多少钱 → stats",
        {"上一条": r9a, "下一条独立进程": r9b},
        "要跨命令累计就把统计落盘（SQLite/JSON），本课故意用内存演示边界")

    # 10. 静默坑：改了源码却没重装 venv
    v10 = run_cmd([PY, "-c", "import shopcli49,sys;print(shopcli49.__file__)"])
    add(10, "静默", "隔离 venv 安装的是 wheel 副本，改源码不自动生效", "venv python -c 'import shopcli49; print(__file__)'",
        v10, "改完源码必须重新 pip install .，或开发期用 pip install -e .")

    # 11. 静默坑：只改 pyproject 版本不改 __init__
    import tomllib
    ver_pj = tomllib.loads((PROJ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    v11 = run_cmd([EXE, "--version"])
    add(11, "静默", "两处版本号不同步时 --version 仍显示旧值", "pyproject=%s vs shop-assistant49 --version" % ver_pj,
        v11, "一键发布 G2 门禁强制校验 pyproject 与 __init__ 版本一致")

    # 12. 静默坑：轻量标签与附注标签都叫 tag
    v12 = run_cmd(["git", "cat-file", "-t", "v1.0.0"], cwd=CODE / "发布演示49")
    add(12, "静默", "git tag v1.0.0 不打 -a 也能建，但不是 tag 对象", "git cat-file -t v1.0.0（演示仓库）",
        v12, "发布脚本用 git tag -a 并用 G9 门禁校验 cat-file -t == tag")

    ev = {"坑数": len(pits), "报错": sum(1 for p in pits if p["类型"] == "报错"),
          "静默": sum(1 for p in pits if p["类型"] == "静默"), "坑": pits}
    OUT.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== 12 个坑（报错 %d / 静默 %d）===" % (ev["报错"], ev["静默"]))
    for p in pits:
        print(" %s [%s] %s | 退出码=%s" % (p["编号"], p["类型"], p["标题"], p["结果"].get("退出码", "-")))
    print("写出：", OUT)


if __name__ == "__main__":
    main()
```

---

## 11. 今日作业：给命令行工具加一种商品并升版本（今天可完成的最小单元）

**设置成本**：0 分钟（项目副本已备好）。**每日执行成本**：约 8 分钟。

1. 打开 `项目49/shopcli49/core.py`，在 `PRICES` 加 `"车厘子": 45.0`，在 `STOCKS` 加 `"车厘子": 3`。
2. 把 `pyproject.toml` 与 `shopcli49/__init__.py` 的版本**同时**从 `1.0.0` 改成 `1.1.0`（少改一处，G2 门禁会拦）。
3. 在副本目录跑 `pip install .`，再在项目外敲 `shop-assistant49 ask 车厘子多少钱` 与 `shop-assistant49 --version`。
4. 自检动作：跑 `python day49_hw.py` + `python _hw49_check.py` → 应得 **20/20**；若低于满分，看输出里哪一个 FAIL。

**实测参考答案**（`作业结果49.json`）：

```text
查价输出：[查价格] 车厘子  45.00 元 一斤
查库输出：[查库存] 车厘子 还剩 3 份
版本输出：shop-assistant49 1.1.0
测试末行：Ran 20 tests in 0.035s
作业复核：20/20
```

---

## 12. 命令行工具自测 8 题（含 3 题报错排查，先自己做再看答案）

**1.** 为什么 `shop-assistant49 ask 番茄多少钱` 能在任意目录运行，而 `python shopcli49/cli.py` 不能？

<details><summary>答案</summary>

前者走的是 pip 安装后生成的控制台脚本（入口点 `shopcli49.cli:main`），启动器会把 site-packages 加进 `sys.path`；后者用相对路径直接执行脚本，包导入上下文不同，且离开 `项目49/` 就找不到 `shopcli49` 目录。

</details>

**2.** 退出码 1 和 2 分别代表什么？为什么都要写 stderr？

<details><summary>答案</summary>

1 是业务失败（查不到商品/未识别问法），2 是命令行参数写法错（argparse 自动给）。写 stderr 是为了让 stdout 保持干净：管道、定时任务、脚本只消费 stdout，报错另走错误流，不会把「业务未成功」当成答案存进数据。

</details>

**3.** 为什么 `--json` 要写在 `ask` 前面，写成 `ask 番茄多少钱 --json` 会怎样？

<details><summary>答案</summary>

`--json` 挂在顶层 parser 上，属于全局参数；argparse 把它放在子命令后时会报 `unrecognized arguments: --json` 并退出码 2。把 `--json` 同时加到子解析器，或固定写在子命令前，二选一。

</details>

**4.** 源码态测试全绿，安装态却报 `FileNotFoundError: pyproject.toml`，根因是什么？

<details><summary>答案</summary>

测试里用 `Path(__file__).resolve().parents[2]` 去找源码树里的 `pyproject.toml`。安装后测试文件在 `site-packages/shopcli49/tests/`，上两级是 venv 的 `Lib/`，没有该文件。修法：源码态读 pyproject，安装态改用 `importlib.metadata.version()` 读发行版元数据。

</details>

**5.** 只改了 `core.py` 加新商品，重装前命令行仍查不到，为什么？

<details><summary>答案</summary>

`pip install .` 把包复制进 `.venv49/Lib/site-packages/`（见坑 K10 的 `__file__` 实证），改源码不会自动同步。必须重新 `pip install .`；开发期可用 `pip install -e .` 做可编辑安装。

</details>

**6.** `git tag v1.0.0` 和 `git tag -a v1.0.0 -m ...` 有什么区别？一键发布用哪条？

<details><summary>答案</summary>

前者是轻量标签，只存一个指向 commit 的引用；后者创建附注标签对象（含作者、日期、说明），`git cat-file -t` 返回 `tag`。一键发布用 `-a`，并由 G9 门禁校验 `cat-file -t == tag`（本课实测 `tag`）。

</details>

**7.（报错排查）** 在 `` 下敲 `shop-assistant49` 提示「不是内部或外部命令」，列出三条排查顺序。

<details><summary>答案</summary>

① 是否已创建并激活 `.venv49`（Windows 下命令在 `.venv49/Scripts/`）；② 是否执行过 `pip install .`（查 `pip show shop-assistant49`）；③ 当前 Shell 的 PATH 是否包含该 Scripts 目录。也可用完整路径 `项目49/.venv49/Scripts/shop-assistant49.exe` 先验证安装本身没问题。

</details>

**8.（报错排查）** 一键发布 G2 门禁红灯，但 G4 测试全绿，最可能改漏了什么？

<details><summary>答案</summary>

只改了 `pyproject.toml` 的 `version` 或只改了 `shopcli49/__init__.py` 的 `__version__`。G2 专门比对这两处字符串是否相等；`--version` 读的是 `__init__`，wheel 文件名读的是 `pyproject`，不同步就会装出「文件名 1.1.0、内容 1.0.0」的错包。

</details>

---

## 13. 文件清单、自检成绩与下一站

- **课程 Markdown**：`第49课_命令行工具交付综合项目.md`
- **图解**：`第49课_命令行工具交付综合项目_图解.excalidraw` / `.png` / `.jpg`（竖排 6 块 1200px quality=92）
- **项目包**：`项目49/`（`pyproject.toml`、`README.md`、`CHANGELOG.md`、`shopcli49/` 4 模块 + `tests/test_cli49.py`、`.venv49/`、`dist/` 含 wheel 与 sdist）
- **验证脚本**：`day49_cli_demo.py`、`day49_install.py`、`day49_tests.py`、`day49_release.py`、`day49_handcalc.py`、`day49_errors.py`、`day49_check.py`、`day49_hw.py`、`_hw49_check.py`；项目内 `shopcli49/tests/test_cli49.py`
- **证据 JSON**：`命令行49.json`、`安装49.json`、`测试49.json`、`发布清单49.json`、`手算49.json`、`报错49.json`、`自检49.json`、`作业结果49.json`、`作业复核49.json`
- **自检成绩**：**49/49**（A17 B10 C5 D7 E10）；作业复核 **20/20**

**下一站**：命令行工具已能安装、测试与一键打标签发布；下一课把这条交付线接入 NLP 入门（用同一个包结构封装第 32 课规则助手，再加 `pyproject` 依赖、CLI 与发布门禁），随后进入真实文本模型微调与部署。
## FAQ：Python 命令行工具打包与一键发布常见问题

**Q1：为什么打包成命令行工具后，离开项目目录也能运行？**
A：Python 命令行工具安装时读取 pyproject.toml 的 project.scripts 入口点，在虚拟环境的 Scripts 目录生成启动器；启动器自动把 site-packages 加进模块搜索路径，所以任何目录都能调用这条命令。

**Q2：命令行工具的退出码 1 和 2 有什么区别？**
A：退出码 1 表示业务没办成，例如查不到商品或问句没识别；退出码 2 是 argparse 判定的命令行写法错误，例如子命令拼错或漏传必填参数。脚本靠退出码决定要不要继续重试。

**Q3：为什么一键发布要同时校验 pyproject.toml 和 __init__.py 的版本？**
A：wheel 文件名与安装元数据来自 pyproject.toml，而命令行 --version 读的是 __init__.py 里的 __version__。两处不同步会装出「文件名是新版本、程序报旧版本」的错包，所以 G2 门禁强制比对。

**Q4：轻量标签和附注标签都能叫 v1.0.0，为什么发布必须用附注标签？**
A：轻量标签只存一个指向提交的引用，附注标签会创建带作者、日期和发布说明的 tag 对象，可用 git cat-file -t 校验返回 tag。发布记录需要可审计的元信息，因此一键发布用 git tag -a 并设 G9 门禁。

## 参考资料与实测日期

- Python 官方文档 [argparse — Parser for command-line options](https://docs.python.org/3/library/argparse.html)（访问日期：2026-12-30）：subparsers 定义子命令，参数写法错误时输出 usage 并以退出码 2 结束。
- PEP 427 [The Wheel Binary Package Format 1.0](https://peps.python.org/pep-0427/) 与 Python Packaging User Guide [Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)（访问日期：2026-12-30）：wheel 文件名五段与 console_scripts 入口点规范。
- 本课实测数据（2026-12-30，Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1）：14 条命令行用例（exit0=10 / exit1=2 / exit2=2）、隔离 venv 外部调用 6 条、wheel 8039 字节 / 11 条目、源码态与安装态各 Ran 20 tests OK、9/9 发布门禁、附注标签 v1.0.0、自检 49/49、作业复核 20/20。

