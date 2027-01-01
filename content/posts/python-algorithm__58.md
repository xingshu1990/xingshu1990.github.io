---
title: "自动化命令行工具：argparse 子命令与退出码｜第58课"
url: "/python-algorithm/58/"
slug: "58"
date: 2027-01-01T13:01:18+08:00
description: "第五阶段第8课Python自动化命令行工具实战：argparse子命令与公共父解析器、三层配置与SUPPRESS、0至4五档退出码、stdout与stderr通道纪律、dry-run目录指纹零写入、JSONL审计与漏斗守恒、三错误隔离实测。"
categories:
  - Python算法
tags:
  - 自动化命令行工具
  - argparse
  - 退出码
  - dry-run
  - 综合实战
lesson: 58
seo:
  images:
    - "/images/lessons/python-algorithm/58-01.webp"
---

![第58课 自动化命令行工具 概念图解（1/6）](/images/lessons/python-algorithm/58-01.webp)

自动化命令行工具 是把多个脚本整合成单入口多子命令程序，用 argparse 解析参数、三层配置与五档退出码约束行为，供调度器与管道安全调用。

> 第五阶段 · 综合实战项目第 8 课｜前置：第 09 课文件操作、第 10 课异常处理、第 11 课模块与包、第 51—57 课七套实战工具。全程只用 Python 标准库。

## 一、自动化命令行工具学习目标

1. 用 `argparse` 写出带多个子命令与 `--help` 文档的完整 CLI，理解 `ArgumentParser`、`add_subparsers` 与公共父解析器的分工。
2. 实现「默认值 < JSON 配置文件 < 命令行显式参数」三层配置，用 `argparse.SUPPRESS` 避免未传参数被 `None` 覆盖。
3. 建立 0/1/2/3/4 五档退出码与 stdout/stderr 通道纪律，让工具可被 crontab、CI 与 shell 管道安全调用。
4. 用 `--dry-run` + 目录 SHA-256 快照验证「试运行零写入」，用 JSONL 审计与漏斗守恒保证每次运行可追溯。
5. 隔离实测三类真实错误：未捕获配置异常崩溃、宽 `except` 吞掉配置覆盖、假 `dry-run` 仍写审计。
6. 交付自包含主脚本与 8 模块 `cli_ops` 工程包（10 个 `unittest` 用例全过）。

## 二、自动化命令行工具知识地图

![第58课 自动化命令行工具 概念图解（2/6）](/images/lessons/python-algorithm/58-02.webp)

| 模块 | 解决什么问题 | 关键 API / 机制 | 验证点 |
|---|---|---|---|
| 子命令解析 | 一个入口承载多个动作 | `add_subparsers`、`parents=[common]` | `--help` 列 5 个子命令 |
| 配置分层 | 默认、文件与临时覆盖谁说了算 | `argparse.SUPPRESS`、`merge_cli` | 0 < 10.0 < 20.0 |
| 退出码 | 调度器如何区分故障类型 | `TeaOpsError(code)` | 0/1/2/3/4 实跑 |
| 通道纪律 | 管道解析与错误诊断不打架 | stdout 结果 / stderr 诊断 | 失败时 stdout 为空 |
| 试运行 | 上生产前确认不误改盘 | `--dry-run` + 目录指纹 | 前后快照字典完全相等 |
| 审计与守恒 | 跑过什么、有没有漏单 | JSONL `append_audit`、漏斗恒等式 | `9=6+1+2`，审计 seq=1 |

## 三、自动化命令行工具的生活化引入与需求

### 生活化场景：从「七把各自上锁的抽屉」到「一个总台窗口」

前七课分别为目录剪枝、日志统计、查重、CSV/JSON 清洗、采集、[本地文件索引](/python-algorithm/56/)和[多线程批量任务处理](/python-algorithm/57/)的并发对账写了七个独立脚本。每天凌晨值班时，店长要记住七个命令、七套参数、七种报错格式——这不是工具少，而是**入口不统一**。

自动化命令行工具就像茶饮总部的一个总台窗口：窗口只认一个程序名 `teaops`，后面跟动词（`init` 建档、`scan` 扫流水、`report` 出榜、`verify` 对账、`config show` 查配置）；每个动作共享同一套 `--config`、`--data-dir`、`--dry-run`、`--verbose` 开关。参数没写清楚，窗口给标准帮助；配置文件坏了，明确告诉调度器「配置错（3）」而不是丢一段 traceback。

### 需求规格（SRS）

1. 单入口多子命令，自带 `--help` 与 `--version` 帮助文档。
2. 配置优先级：代码默认值 0 → `config.json` 阈值 10.0 → 命令行 `--min-amount 20`。
3. 失败时 stdout 必须为空，诊断以 `ERROR[退出码]: 原因` 写 stderr；退出码 0 成功、1 业务严格模式失败、2 参数错误、3 配置错误、4 数据缺失。
4. `--dry-run` 不写任何文件（含审计日志），正式运行追加一行 JSONL 审计。
5. 逐行扫描 9 行确定性流水，漏斗恒等式 `提交 = 有效 + 过滤 + 坏行`，坏行进隔离桶并记行号。

## 四、自动化命令行工具核心知识讲解（含实测输出）

### 4.1 argparse 最小闭环与 `--help`

先让最小闭环跑起来：一个 `ArgumentParser`、一个 `add_subparsers(... required=True)`、一个 `parse_args` 验证。最小闭环不碰文件、不写日志，只看参数能否被正确解析。`--help` 本身就是命令行工具的第一份用户文档，不需要额外写manual；实测 `python 第58课_自动化命令行工具.py --help` 退出码 0，且输出同时包含 `init`/`scan`/`report`/`verify`/`config` 五个子命令。

```bash
python 第58课_自动化命令行工具.py --help
python 第58课_自动化命令行工具.py --version
python 第58课_自动化命令行工具.py scan --format json --dry-run
```

### 4.2 子命令、公共父解析器与通道纪律

![第58课 自动化命令行工具 概念图解（3/6）](/images/lessons/python-algorithm/58-03.webp)

公共参数只写一次：`common = argparse.ArgumentParser(add_help=False)`，再给每个子命令传 `parents=[common]`。这样 `teaops scan --dry-run` 与 `teaops verify --dry-run` 共享同一份开关定义，不会出现「A 命令有 --config、B 命令漏了」的漂移。

通道纪律是给自动化留的契约：**stdout 只放机器可解析的结果**（JSON/CSV/一行汇总），**stderr 只放给人看的诊断**。实测 `--verbose --dry-run` 时，`DEBUG parsed args` 只出现在 stderr，`{"submitted": 9, ...}` 独占 stdout；不加 `--verbose` 时 stderr 为 0 字节，可直接被 `jq` 或 shell 管道消费。

### 4.3 配置分层与 `argparse.SUPPRESS`

![第58课 自动化命令行工具 概念图解（4/6）](/images/lessons/python-algorithm/58-04.webp)

三层配置最容易踩的坑不是「谁覆盖谁」，而是**未传的参数被默认值 `None` 覆盖**：`--min-amount` 不写时，`args.min_amount` 若是 `None`，全量合并会把配置文件里的 `10.0` 抹成 `None`。正解是给可选覆盖参数设 `default=argparse.SUPPRESS`，未传时该键根本不出现在 `Namespace` 里，`merge_cli` 只合并显式出现的键。实测默认 0.0 < `config.json` 10.0 < CLI 20.0 三级清晰可辨，且 `vars(args)` 中不含 `min_amount`。

### 4.4 退出码表与统一异常映射

Shell 与调度器只能读退出码，不能读心情。本课自定义 `TeaOpsError(message, code)`，在 `run_cli` 里统一捕获，把「配置坏、数据缺、业务严格模式不通过」映射成固定码；绝对不让底层异常裸奔成 `Traceback`。

| 退出码 | 含义 | 触发实测命令 | stdout |
|---|---|---|---|
| 0 | 成功 | `config show --dry-run` | 生效配置 JSON |
| 1 | 业务失败 | `verify --strict --dry-run` | 空 |
| 2 | 参数错误 | `unknown-cmd` | 空 |
| 3 | 配置错误 | `scan --config bad_config.json --dry-run` | 空 |
| 4 | 数据缺失 | `scan --data-dir 不存在目录 --dry-run` | 空 |

### 4.5 `--dry-run`、审计与漏斗守恒

![第58课 自动化命令行工具 概念图解（5/6）](/images/lessons/python-algorithm/58-05.webp)

`--dry-run` 的验收不能靠「我以为没写」，要靠**目录指纹字典前后完全相等**：遍历目录下全部文件算 SHA-256，试运行前后比较。只有 `--dry-run` 为假时才追加 `audit.jsonl`（记录 `seq`、`command`、`exit_code`、`dry_run`）。扫描阶段逐行解析，坏行进隔离桶记行号与异常类型，最后断言 `提交 = 有效 + 过滤 + 坏行`，实测 `9 = 6 + 1 + 2`、有效金额 149.00 元，审计追加 `seq=1`。

### 4.6 三错误隔离实测与正解

![第58课 自动化命令行工具 概念图解（6/6）](/images/lessons/python-algorithm/58-06.webp)

| 错误 | 类型 | 错误做法与真实现象 | 正解与实测 |
|---|---|---|---|
| 1 | 崩溃 | 不捕获 `TeaOpsError`，坏配置抛裸异常退出码 1，调度器误判为未知崩溃 | 统一异常映射退出码 3 + `ERROR[3]:` 诊断 |
| 2 | 静默 | 解析器未传参数默认 `None` 且全量合并，阈值变 `None`，比较 `TypeError` 被宽 `except` 吞掉，6 笔有效全进坏行桶（有效 0） | `argparse.SUPPRESS` + 配置预校验，有效 6、金额 149.00 |
| 3 | 静默 | `dry-run` 只跳输出文件却仍追加审计，磁盘被悄悄改动 1 行 | `append_audit` 先判 `dry_run`，写入 0 行 |

## 五、自动化命令行工具完整 Python 实现

### 5.1 主教学脚本（自包含 6 段 + CLI 入口）

代码文件 `第58课_自动化命令行工具.py`（本页底部下载卡片可下载）；运行命令 `python 第58课_自动化命令行工具.py` 执行 6 段教学实测，也可带子命令直接当 CLI 使用。

```python
# -*- coding: utf-8 -*-
"""第58课：自动化命令行工具（teaops）——argparse 子命令、配置分层、退出码、审计与 dry-run。

运行：python 第58课_自动化命令行工具.py            # 执行 6 段教学实测并逐条 assert
      python 第58课_自动化命令行工具.py scan --format json
      python 第58课_自动化命令行工具.py --help

全程只用 Python 标准库；演示沙箱只读/自写隔离目录，不触碰历史课程文件。
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]
SANDBOX = BASE / "算法/综合实战/项目/第58课_演示数据"
OUT_DIR = BASE / "算法/综合实战/文档/第58课_CLI输出"
SELF = Path(__file__).resolve()

EXIT_OK = 0
EXIT_BIZ = 1
EXIT_USAGE = 2
EXIT_CONFIG = 3
EXIT_DATA = 4

DEFAULT_CONFIG = {
    "min_amount": 0.0,
    "top": 3,
    "format": "text",
    "currency": "CNY",
}

# 确定性门店流水：含 2 条坏行（非法 JSON、负金额）用于坏行隔离桶
RAW_LINES = [
    '{"order_id":"O001","store":"东站店","amount":18.50,"items":["珍珠奶茶","冰美式"]}',
    '{"order_id":"O002","store":"商场店","amount":32.00,"items":["芋泥波波"]}',
    '{坏掉的 JSON 行',
    '{"order_id":"O003","store":"东站店","amount":12.00,"items":["柠檬水"]}',
    '{"order_id":"O004","store":"总店","amount":45.50,"items":["抹茶拿铁","热可可"]}',
    '{"order_id":"O005","store":"商场店","amount":8.00,"items":["柠檬水"]}',
    '{"order_id":"O006","store":"总店","amount":-5.00,"items":["冰美式"]}',
    '{"order_id":"O007","store":"东站店","amount":26.00,"items":["珍珠奶茶","燕麦奶"]}',
    '{"order_id":"O008","store":"商场店","amount":15.00,"items":["热可可"]}',
]

LOG = logging.getLogger("teaops")


class TeaOpsError(Exception):
    """携带退出码的业务/配置/数据错误，由入口统一映射，禁止裸 traceback。"""

    def __init__(self, message: str, code: int):
        super().__init__(message)
        self.code = code


def dir_snapshot(root: Path) -> dict[str, str]:
    """把目录内所有文件的相对路径与 SHA-256 指纹做成字典，用于 dry-run 零写入验证。"""
    if not root.exists():
        return {}
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def build_parser() -> argparse.ArgumentParser:
    """公共父解析器 + 子命令解析器：--help 本身就是第一份帮助文档。"""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, default=SANDBOX / "config.json",
                        help="JSON 配置文件路径")
    common.add_argument("--data-dir", type=Path, default=SANDBOX,
                        help="演示数据目录")
    common.add_argument("--dry-run", action="store_true",
                        help="只打印计划动作，不写任何文件")
    common.add_argument("--verbose", action="store_true",
                        help="在 stderr 输出调试日志")

    parser = argparse.ArgumentParser(
        prog="teaops",
        description="茶饮门店流水自动化命令行工具（第58课）",
    )
    parser.add_argument("--version", action="version", version="teaops 1.0.0")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p_init = sub.add_parser("init", parents=[common], help="初始化配置与演示流水")
    p_init.add_argument("--force", action="store_true", help="覆盖已有演示数据")

    p_scan = sub.add_parser("scan", parents=[common], help="扫描流水并输出有效订单")
    p_scan.add_argument("--min-amount", type=float, default=argparse.SUPPRESS,
                        help="最低金额阈值（覆盖配置文件）")
    p_scan.add_argument("--format", choices=("text", "json", "csv"), default=argparse.SUPPRESS,
                        help="输出格式")
    p_scan.add_argument("--output", type=Path, default=None, help="写出结果文件")

    p_report = sub.add_parser("report", parents=[common], help="按门店汇总并取 TopN")
    p_report.add_argument("--top", type=int, default=argparse.SUPPRESS,
                          help="取前 N 家门店")
    p_report.add_argument("--format", choices=("text", "json"), default=argparse.SUPPRESS)

    p_verify = sub.add_parser("verify", parents=[common], help="校验账本与漏斗守恒")
    p_verify.add_argument("--strict", action="store_true", help="坏行非零时返回业务错误码 1")

    p_cfg = sub.add_parser("config", parents=[common], help="查看分层后的生效配置")
    p_cfg.add_argument("action", choices=("show",), help=" config show")

    return parser


def load_config(path: Path) -> dict:
    """读取 JSON 配置；文件缺失用默认值，非法 JSON 或非法值一律抛配置错误（退出码 3）。"""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if not path.exists():
        return cfg
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TeaOpsError(f"配置文件无法解析: {path} ({exc})", EXIT_CONFIG) from exc
    if not isinstance(raw, dict):
        raise TeaOpsError("配置文件顶层必须是 JSON 对象", EXIT_CONFIG)
    cfg.update({k: v for k, v in raw.items() if k in DEFAULT_CONFIG})
    if not isinstance(cfg["min_amount"], (int, float)) or cfg["min_amount"] < 0:
        raise TeaOpsError("配置项 min_amount 必须是非负数字", EXIT_CONFIG)
    if not isinstance(cfg["top"], int) or cfg["top"] < 1:
        raise TeaOpsError("配置项 top 必须是正整数", EXIT_CONFIG)
    if cfg["format"] not in ("text", "json", "csv"):
        raise TeaOpsError("配置项 format 只能是 text / json / csv", EXIT_CONFIG)
    return cfg


def merge_cli(cfg: dict, args: argparse.Namespace) -> dict:
    """只合并命令行显式给出的参数（SUPPRESS 保证未传时不产生 None 覆盖）。"""
    merged = copy.deepcopy(cfg)
    for key in DEFAULT_CONFIG:
        if hasattr(args, key):
            merged[key] = getattr(args, key)
    return merged


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8")


def init_sandbox(args: argparse.Namespace, cfg: dict) -> dict:
    """创建确定性演示数据；--dry-run 只报告计划，不动磁盘。"""
    orders = SANDBOX / "orders.jsonl"
    target_cfg = args.config
    if orders.exists() and not args.force and not args.dry_run:
        raise TeaOpsError("演示数据已存在，如需重建请加 --force", EXIT_BIZ)
    plan = {"config": str(target_cfg), "orders": str(orders),
            "lines": len(RAW_LINES), "dry_run": args.dry_run}
    if args.dry_run:
        return plan
    target_cfg.parent.mkdir(parents=True, exist_ok=True)
    target_cfg.write_text(json.dumps(
        {"min_amount": 10.0, "top": 2, "format": "text", "currency": "CNY"},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    orders.parent.mkdir(parents=True, exist_ok=True)
    orders.write_text("\n".join(RAW_LINES) + "\n", encoding="utf-8")
    return plan


def scan_orders(args: argparse.Namespace, cfg: dict) -> dict:
    """逐行解析订单：坏行进隔离桶，有效行按阈值过滤，漏斗 提交 = 有效 + 坏行。"""
    orders = args.data_dir / "orders.jsonl"
    if not orders.exists():
        raise TeaOpsError(f"输入数据不存在: {orders}", EXIT_DATA)
    lines = [ln for ln in orders.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    valid, bad, filtered = [], [], 0
    for idx, ln in enumerate(lines, 1):
        try:
            rec = json.loads(ln)
            amount = float(rec["amount"])
            if amount < 0 or not rec.get("order_id") or not rec.get("store"):
                raise ValueError("金额非负且订单号/门店不可为空")
            if amount < cfg["min_amount"]:
                filtered += 1
                continue
        except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
            bad.append({"line": idx, "error": type(exc).__name__, "raw": ln[:40]})
            continue
        valid.append(rec)
    assert len(lines) == len(valid) + len(bad) + filtered, "漏斗守恒被破坏"
    return {"submitted": len(lines), "valid": valid, "bad": bad,
            "filtered": filtered, "total": round(sum(r["amount"] for r in valid), 2)}


def render_scan(res: dict, fmt: str) -> str:
    if fmt == "json":
        return json.dumps({"submitted": res["submitted"], "valid_count": len(res["valid"]),
                           "bad_count": len(res["bad"]), "filtered": res["filtered"],
                           "total": res["total"]}, ensure_ascii=False)
    if fmt == "csv":
        return "order_id,store,amount\n" + "".join(
            f"{r['order_id']},{r['store']},{r['amount']:.2f}\n" for r in res["valid"])
    return (f"提交 {res['submitted']} = 有效 {len(res['valid'])} + 过滤 {res['filtered']}"
            f" + 坏行 {len(res['bad'])}；金额 {res['total']:.2f} 元")


def render_report(res: dict, top: int, fmt: str) -> str:
    agg: dict[str, dict] = {}
    for r in res["valid"]:
        item = agg.setdefault(r["store"], {"store": r["store"], "orders": 0, "amount": 0.0})
        item["orders"] += 1
        item["amount"] += r["amount"]
    ranked = sorted(agg.values(), key=lambda x: (-round(x["amount"], 2), x["store"]))[:top]
    for r in ranked:
        r["amount"] = round(r["amount"], 2)
    if fmt == "json":
        return json.dumps(ranked, ensure_ascii=False)
    return "\n".join(f"{r['store']}: {r['orders']} 单 / {r['amount']:.2f} 元" for r in ranked)


def verify_ledger(res: dict, expected_total: float | None = None) -> dict:
    """校验漏斗与金额；expected_total 给定后参与对账，不符返回业务失败。"""
    funnel_ok = res["submitted"] == len(res["valid"]) + res["filtered"] + len(res["bad"])
    amount_ok = True if expected_total is None else abs(res["total"] - expected_total) < 1e-6
    return {"funnel_ok": funnel_ok, "amount_ok": amount_ok,
            "submitted": res["submitted"], "valid": len(res["valid"]),
            "bad": len(res["bad"]), "total": res["total"]}


def append_audit(args: argparse.Namespace, code: int) -> None:
    """审计 JSONL：只在非 dry-run 时写，保证试运行零副作用。"""
    if args.dry_run:
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit = OUT_DIR / "audit.jsonl"
    seq = len(audit.read_text(encoding="utf-8").splitlines()) if audit.exists() else 0
    entry = {"seq": seq + 1, "command": args.command, "exit_code": code,
             "dry_run": bool(args.dry_run), "format": getattr(args, "format", None)}
    with audit.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    """主命令入口：统一异常→退出码映射，stdout 只放结果，stderr 只放诊断。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(message)s", stream=sys.stderr, force=True)
    LOG.debug("parsed args: %s", vars(args))
    code = EXIT_OK
    try:
        cfg = merge_cli(load_config(args.config), args)
        if args.command == "init":
            out = json.dumps(init_sandbox(args, cfg), ensure_ascii=False)
        elif args.command == "config":
            out = json.dumps(cfg, ensure_ascii=False)
        elif args.command == "scan":
            res = scan_orders(args, cfg)
            out = render_scan(res, cfg["format"])
            if args.output and not args.dry_run:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(out + "\n", encoding="utf-8")
        elif args.command == "report":
            out = render_report(scan_orders(args, cfg), cfg["top"], cfg["format"])
        elif args.command == "verify":
            res = scan_orders(args, cfg)
            report = verify_ledger(res)
            out = json.dumps(report, ensure_ascii=False)
            if report["funnel_ok"] and report["amount_ok"] and (args.strict and res["bad"]):
                raise TeaOpsError("严格模式：存在未处理坏行", EXIT_BIZ)
        else:
            raise TeaOpsError("未知子命令", EXIT_USAGE)
        if code == EXIT_OK:
            print(out)
    except TeaOpsError as exc:
        code = exc.code
        print(f"ERROR[{code}]: {exc}", file=sys.stderr)
    finally:
        append_audit(args, code)
    return code, "", ""


def call(argv: list[str]) -> subprocess.CompletedProcess:
    """用真实子进程调用 CLI，验证退出码与 stdout/stderr 通道分离。"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(SELF)] + argv,
                          capture_output=True, text=True, encoding="utf-8", env=env)


def sec1_minimal_cli() -> dict:
    args = build_parser().parse_args(["scan", "--format", "json", "--dry-run"])
    assert args.command == "scan" and args.format == "json" and args.dry_run
    help_run = call(["--help"])
    assert help_run.returncode == EXIT_OK
    assert all(cmd in help_run.stdout for cmd in ("init", "scan", "report", "verify", "config"))
    print("[1] argparse 最小闭环：--help 退出码", help_run.returncode,
          "含 5 个子命令；解析出 command=scan, format=json, dry_run=True")
    return {"help_code": help_run.returncode, "subcommands": 5}


def sec2_channels_and_dry_run() -> dict:
    before = dir_snapshot(SANDBOX)
    r = call(["scan", "--format", "json", "--verbose", "--dry-run"])
    after = dir_snapshot(SANDBOX)
    assert r.returncode == EXIT_OK and before == after
    payload = json.loads(r.stdout.strip())
    assert "DEBUG parsed args" in r.stderr and payload["submitted"] == 9
    r2 = call(["scan", "--format", "json", "--dry-run"])
    assert r2.stderr == "" and json.loads(r2.stdout.strip()) == payload
    print("[2] 通道分离与 dry-run：stdout 纯 JSON，stderr 仅 --verbose 调试；"
          "试运行前后目录指纹字典完全相等，文件数", len(before))
    return {"files": len(before), "verbose_stderr": True, "quiet_stderr_empty": True}


def sec3_config_layering() -> dict:
    cfg = load_config(SANDBOX / "config.json")
    args = build_parser().parse_args(["scan", "--dry-run"])
    merged = merge_cli(cfg, args)
    assert cfg["min_amount"] == 10.0 and merged["min_amount"] == 10.0
    args_cli = build_parser().parse_args(["scan", "--min-amount", "20", "--dry-run"])
    assert merge_cli(cfg, args_cli)["min_amount"] == 20.0
    assert "min_amount" not in vars(args), "SUPPRESS 不应把未传参数塞进 namespace"
    bad_cfg = OUT_DIR / "bad_config.json"
    bad_cfg.parent.mkdir(parents=True, exist_ok=True)
    bad_cfg.write_text("{不是合法 JSON", encoding="utf-8")
    r_bad = call(["scan", "--config", str(bad_cfg), "--dry-run"])
    assert r_bad.returncode == EXIT_CONFIG and "ERROR[3]" in r_bad.stderr and r_bad.stdout == ""
    print("[3] 配置分层：默认 0 < config.json 10.0 < CLI 20.0；坏配置退出码",
          r_bad.returncode, "且 stdout 为空")
    return {"default": 0.0, "file": 10.0, "cli": 20.0, "bad_cfg_code": r_bad.returncode}


def sec4_exit_codes() -> dict:
    cases = [
        ("正常", ["config", "show", "--dry-run"], EXIT_OK),
        ("业务严格模式", ["verify", "--strict", "--dry-run"], EXIT_BIZ),
        ("参数错误", ["unknown-cmd"], EXIT_USAGE),
        ("配置错误", ["scan", "--config", str(OUT_DIR / "bad_config.json"), "--dry-run"], EXIT_CONFIG),
        ("数据缺失", ["scan", "--data-dir", str(OUT_DIR / "不存在目录"), "--dry-run"], EXIT_DATA),
    ]
    results = []
    for name, argv, expected in cases:
        r = call(argv)
        assert r.returncode == expected, (name, r.returncode, expected, r.stderr)
        if expected != EXIT_OK:
            assert r.stdout == "", (name, "失败时 stdout 必须为空", r.stdout)
            assert "ERROR[" in r.stderr or expected == EXIT_USAGE
        results.append((name, r.returncode))
    print("[4] 退出码实跑：", " / ".join(f"{n}={c}" for n, c in results))
    return {name: code for name, code in results}


def sec5_audit_and_funnel() -> dict:
    audit = OUT_DIR / "audit.jsonl"
    before = audit.read_text(encoding="utf-8").splitlines() if audit.exists() else []
    snap_before = dir_snapshot(OUT_DIR)
    call(["scan", "--format", "json", "--dry-run"])
    assert snap_before == dir_snapshot(OUT_DIR), "dry-run 不得追加审计"
    r = call(["scan", "--format", "csv", "--output", str(OUT_DIR / "orders.csv")])
    assert r.returncode == EXIT_OK
    after = audit.read_text(encoding="utf-8").splitlines()
    assert len(after) == len(before) + 1
    entry = json.loads(after[-1])
    assert entry["command"] == "scan" and entry["exit_code"] == 0 and entry["dry_run"] is False
    res = scan_orders(build_parser().parse_args(["scan", "--dry-run"]), load_config(SANDBOX / "config.json"))
    v = verify_ledger(res, expected_total=round(sum(x["amount"] for x in res["valid"]), 2))
    assert v["funnel_ok"] and v["amount_ok"]
    print("[5] 审计与漏斗：dry-run 不写审计；正式运行追加 seq=", entry["seq"],
          "；漏斗", v["submitted"], "=", v["valid"], "+", res["filtered"], "+", v["bad"],
          "；金额", v["total"], "元")
    return {"audit_seq": entry["seq"], "funnel": v, "filtered": res["filtered"]}


def sec6_full_chain_and_three_errors() -> dict:
    chain = [
        ["init", "--force", "--dry-run"],
        ["config", "show", "--dry-run"],
        ["scan", "--format", "json", "--dry-run"],
        ["report", "--format", "json", "--dry-run"],
        ["verify", "--dry-run"],
    ]
    outs = []
    for argv in chain:
        r = call(argv)
        assert r.returncode == EXIT_OK, (argv, r.stderr)
        outs.append(r.stdout.strip())
    report = json.loads(outs[3])
    assert report[0]["store"] == "东站店" and report[0]["amount"] == 56.5
    verify = json.loads(outs[4])
    assert verify["funnel_ok"] and verify["amount_ok"]

    # 错误 1（崩溃型）：未捕获配置异常 → 裸 traceback 退出码 1，掩盖真实原因
    def bad_handler_unwrapped(argv):
        args = build_parser().parse_args(argv)
        cfg = load_config(args.config)  # 故意不 catch TeaOpsError
        return cfg

    try:
        bad_handler_unwrapped(["scan", "--config", str(OUT_DIR / "bad_config.json"), "--dry-run"])
    except TeaOpsError as exc:
        crash = type(exc).__name__ + ":" + str(exc.code)
    else:
        raise AssertionError("坏配置应抛 TeaOpsError")
    assert crash == "TeaOpsError:3" and call(["scan", "--config", str(OUT_DIR / "bad_config.json"), "--dry-run"]).returncode == EXIT_CONFIG

    # 错误 2（静默型）：父解析器若把未传参数默认设成 None，再全量合并会覆盖 file 阈值
    cfg = load_config(SANDBOX / "config.json")
    args = build_parser().parse_args(["scan", "--dry-run"])
    wrong_parser = argparse.ArgumentParser()
    wrong_parser.add_argument("--min-amount", type=float, default=None)
    wrong_parser.add_argument("--format", default=None)
    wrong_args = wrong_parser.parse_args([])  # 命令行未传任何覆盖值
    wrong = copy.deepcopy(cfg)
    wrong.update({k: v for k, v in vars(wrong_args).items() if k in DEFAULT_CONFIG})
    wrong_res = scan_orders(args, wrong)
    right_count = len(scan_orders(args, merge_cli(cfg, args))["valid"])
    wrong_count = len(wrong_res["valid"])
    assert wrong.get("min_amount") is None and right_count == 6 and wrong_count == 0
    assert len(wrong_res["bad"]) == 9, "None 比较触发 TypeError 被宽 except 吞掉，全部误入坏行桶"

    # 错误 3（静默型）：dry-run 只跳结果文件却仍追加审计
    audit = OUT_DIR / "audit.jsonl"
    before = audit.read_text(encoding="utf-8").splitlines() if audit.exists() else []
    args_dry = build_parser().parse_args(["scan", "--format", "csv", "--dry-run"])
    audit_before_bug = len(before)
    # 模拟错误实现：无条件写审计
    with audit.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"seq": audit_before_bug + 1, "command": "scan",
                            "exit_code": 0, "dry_run": True}, ensure_ascii=False) + "\n")
    wrong_audit_lines = len(audit.read_text(encoding="utf-8").splitlines()) - audit_before_bug
    audit.write_text("\n".join(before) + ("\n" if before else ""), encoding="utf-8")
    call(["scan", "--format", "csv", "--dry-run"])
    right_audit_lines = len(audit.read_text(encoding="utf-8").splitlines()) - audit_before_bug
    assert wrong_audit_lines == 1 and right_audit_lines == 0

    print("[6] CLI 全链 + 三错隔离：init/config/scan/report/verify 全 0；"
          "Top1 东站店 56.50 元；漏斗 9=6+1+2；"
          "错1 未捕获异常退出码1 vs 统一映射3；"
          f"错2 None 覆盖阈值被宽 except 吞掉致有效 {wrong_count} vs 正解 {right_count}；"
          f"错3 假 dry-run 写审计 {wrong_audit_lines} 行 vs 正解 {right_audit_lines} 行")
    return {"top1": report[0], "verify": verify,
            "err1_crash": crash, "err2_wrong": wrong_count, "err2_right": right_count,
            "err3_wrong": wrong_audit_lines, "err3_right": right_audit_lines}


def main() -> None:
    if len(sys.argv) > 1:
        code, _, _ = run_cli(sys.argv[1:])
        raise SystemExit(code)
    init_sandbox(build_parser().parse_args(["init", "--force"]), load_config(SANDBOX / "config.json"))
    sec1_minimal_cli()
    sec2_channels_and_dry_run()
    sec3_config_layering()
    sec4_exit_codes()
    sec5_audit_and_funnel()
    sec6_full_chain_and_three_errors()
    print("ALL_ASSERTIONS_PASSED")


if __name__ == "__main__":
    main()
```

### 5.2 工程包模块源码（8 个 `.py`）

cli_ops 工程包目录（本页底部下载卡片可下载），8 个模块分工：`__init__.py` 版本声明、`config.py` 分层配置与 `CliError`、`parser.py` 父解析器与子命令、`data.py` 演示数据与漏斗守恒、`audit.py` 审计与目录快照、`pipeline.py` 调度与退出码映射、`main.py` 模块入口、`test_cli_ops.py` 10 个测试用例。

运行命令：

```bash
python -m unittest cli_ops.test_cli_ops -v
python -m cli_ops.main scan --format json --dry-run
```

## 六、逐段代码解析

1. `build_parser()`：公共父解析器 `add_help=False` 避免 `-h` 重复；`required=True` 强制选择子命令；覆盖型参数用 `default=argparse.SUPPRESS`，让「没传」与「传了默认值」可区分。
2. `load_config()`：用 `utf-8-sig` 读 JSON，坏 JSON 与非法字段值统一抛 `TeaOpsError(..., EXIT_CONFIG)`；配置在扫描前就完成类型校验，坏值不会流进比较表达式。
3. `merge_cli()`：只遍历 `DEFAULT_CONFIG` 的键，且仅当 `hasattr(args, key)` 才覆盖，杜绝 `vars(args)` 全量合并把 `None`/无关键灌进配置。
4. `scan_orders()`：坏行隔离桶记行号、异常类名与原文前 40 字；`assert len(lines) == len(valid) + len(bad) + filtered` 把漏斗守恒固化成断言。
5. `run_cli()`：所有业务/配置/数据错误经 `except TeaOpsError` 统一写 stderr，`finally: append_audit` 保证无论成功失败都有审计，但 `--dry-run` 下直接返回不落盘。
6. `call()`：用 `subprocess.run([sys.executable, SELF, ...])` 真启子进程验证退出码与 stdout/stderr，比在进程内 mock 更接近 crontab 真实调用。

## 七、自动化命令行工具复杂度分析

设输入行数 n、门店数 k、目录文件数 m：逐行解析与漏斗累加 O(n)；门店聚合 O(n)，排序 O(k log k)，TopN 截断 O(k)；目录指纹 O(m + 总字节数)，仅在验证或试运行使用；审计追加为 O(1) 摊还。空间复杂度 O(n) 保存有效订单与坏行桶，流式改造后可降为 O(k + 单行长度)。

## 八、实际运行结果

完整逐字输出由程序自动生成，末行 `ALL_ASSERTIONS_PASSED`；工程包 `unittest` 10 用例 `OK`。

```text
[1] argparse 最小闭环：--help 退出码 0 含 5 个子命令；解析出 command=scan, format=json, dry_run=True
[2] 通道分离与 dry-run：stdout 纯 JSON，stderr 仅 --verbose 调试；试运行前后目录指纹字典完全相等，文件数 2
[3] 配置分层：默认 0 < config.json 10.0 < CLI 20.0；坏配置退出码 3 且 stdout 为空
[4] 退出码实跑： 正常=0 / 业务严格模式=1 / 参数错误=2 / 配置错误=3 / 数据缺失=4
[5] 审计与漏斗：dry-run 不写审计；正式运行追加 seq= 1 ；漏斗 9 = 6 + 1 + 2 ；金额 149.0 元
[6] CLI 全链 + 三错隔离：init/config/scan/report/verify 全 0；Top1 东站店 56.50 元；漏斗 9=6+1+2；错1 未捕获异常退出码1 vs 统一映射3；错2 None 覆盖阈值被宽 except 吞掉致有效 0 vs 正解 6；错3 假 dry-run 写审计 1 行 vs 正解 0 行
ALL_ASSERTIONS_PASSED
```

命令对照实测：

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `python 第58课_自动化命令行工具.py --help` | 0 | 列出 5 个子命令 |
| `python 第58课_自动化命令行工具.py scan --format json --verbose --dry-run` | 0 | `submitted=9, valid_count=6, bad_count=2, filtered=1, total=149.0` |
| `python 第58课_自动化命令行工具.py report --format json --dry-run` | 0 | Top1 东站店 56.50 元、Top2 商场店 47.00 元 |
| `python 第58课_自动化命令行工具.py verify --strict --dry-run` | 1 | stderr `ERROR[1]: 严格模式：存在未处理坏行`，stdout 空 |
| `python -m unittest cli_ops.test_cli_ops -v` | 0 | `Ran 10 tests ... OK` |

## 九、自动化命令行工具实际应用场景

- **定时对账**：crontab 每天 02:00 先 `scan --dry-run` 预检、再正式 `scan` 与 `verify --strict`，坏行非零以退出码 1 触发告警。
- **CI 门禁**：把 `config show --dry-run` 与 `verify --dry-run` 放进流水线，配置漂移或账本不守恒直接失败。
- **运维排障**：`--verbose` 把参数轨迹写 stderr，不污染 `scan --format json` 的管道输出；JSONL 审计按 `seq` 回放每一次命令与结果码。
- **灰度发布**：`--config` 指向演练配置、`--dry-run` 验证动作清单，确认无误再切正式配置。

## 十、自动化命令行工具常见错误与解决方法

1. 子命令缺 `required=True`：不带命令时静默只打印帮助并退出码 0，调度器误以为成功；应设 `required=True` 让缺命令返回 2。
2. 用 `vars(args)` 全量合并配置：未传参数默认 `None` 覆盖文件阈值；改用 `argparse.SUPPRESS`。
3. 在 `except (ValueError, TypeError)` 里包住整个解析循环：配置类型错会被伪装成坏行；配置应在循环前完成类型校验。
4. 只把结果文件纳入 `--dry-run` 判断，忘记审计/状态库：试运行仍改盘；所有写操作统一过 `if not args.dry_run`。
5. 把日志打到 stdout：`json.loads(stdout)` 直接崩；日志与诊断一律走 stderr。
6. 不区分退出码 1/3/4：告警系统无法分辨业务坏单与配置故障；用 `TeaOpsError` 统一映射。
7. 审计用当前时间做主键：同秒多次运行冲突；用单调 `seq` 行号，时间留给外部日志系统。

## 十一、本课重点回顾

自动化命令行工具 = 一个总入口（`argparse` 子命令 + 公共父解析器）+ 一套清晰契约（配置三层优先级、0/1/2/3/4 退出码、stdout/stderr 分离）+ 两道安全闸（`--dry-run` 零写入与目录指纹、JSONL 审计与漏斗守恒）。它把前七课的单次工具升级成可以被调度器、CI 与人类共同信赖的自动化资产。

## 十二、课后练习

1. 手算：在阈值 10.0 下，若把 `--min-amount` 改成 20，有效订单还剩几笔、总额多少？
2. 手算：把 `config.json` 的 `format` 改成 `csv` 且命令行不传 `--format`，`scan`（非 dry-run）会写出什么？
3. 改错：把 `argparse.SUPPRESS` 换回 `default=None` 并用 `vars(args)` 合并，预测 `resolve` 后有效订单数。
4. 扩展：新增 `export` 子命令支持 `--top` 与 CSV 防公式注入，并为它写 2 个 `unittest` 用例。
5. 自测 3 判断（答案见下方）：
   - 判断 1：`--dry-run` 下 `finally: append_audit` 是否会追加一行审计？
   - 判断 2：参数错误退出码是 1 还是 2？为什么用 2 更好？
   - 判断 3：`--verbose` 的 `DEBUG` 日志应该写 stdout 还是 stderr？

<details>
<summary>点击展开参考答案</summary>

答案 1：不会。append_audit 第一行判断 dry_run 即返回，实测试运行前后目录 SHA-256 快照字典完全相等、审计 0 行新增。
答案 2：2。argparse 的参数解析失败惯例是退出码 2，与业务失败 1、配置错误 3 分开后，调度器可针对参数错误提示用法而不重试。
答案 3：stderr。stdout 只承载机器可解析的结果（JSON/CSV/汇总），日志写 stderr 才能保证 `teaops scan --format json | jq` 不被调试文本破坏。
练习 1：阈值 20 时保留 O001 18.50 被过滤、O002 32.00、O003 12.00 被过滤、O004 45.50、O005 8.00 被过滤、O007 26.00、O008 15.00 被过滤，有效 3 笔合计 103.50 元。
练习 2：生效格式 csv，stdout 输出带表头的 CSV；非 dry-run 且未传 `--output` 时只打印到 stdout，不额外落盘。

</details>


## 参考资料与实测口径

- Python 官方文档 `argparse`：https://docs.python.org/3/library/argparse.html （`add_subparsers`、`parents` 父解析器、`SUPPRESS` 默认值与退出码 2 的参数错误约定）。
- Python 官方文档 `subprocess` 与 `sys.exit`：https://docs.python.org/3/library/subprocess.html 、https://docs.python.org/3/library/sys.html#sys.exit （子进程退出码与标准流通道）。
- 本文全部退出码、配置分层、漏斗与审计统计均为 2027-01-01 在 Python 3.13.14 上对确定性 9 行流水沙箱的实测结果；单次运行存在常数波动，仅供同机同口径参考。

## 常见问题 FAQ

**Q1：自动化命令行工具为什么要把子命令做成必选？**
A：不设 required=True 时，不带子命令会静默打印帮助并以退出码 0 结束，调度器误以为任务成功。设为必选后缺命令按参数错误返回退出码 2，告警系统才能识别并提示正确用法。

**Q2：三层配置里为什么推荐 argparse.SUPPRESS？**
A：可选覆盖参数若默认 None 又用 vars 全量合并，命令行没传时会把文件阈值抹成 None，比较时抛 TypeError 被宽 except 当坏行吞掉。SUPPRESS 让未传键不出现，只合并显式传参。

**Q3：自动化命令行工具如何证明 --dry-run 真的零写入？**
A：靠目录指纹而不是感觉。遍历沙箱全部文件计算 SHA-256 得到字典，比较试运行前后完全相等；同时 append_audit 第一行判 dry_run 即返回，实测审计新增 0 行，正式运行才追加 seq 行。

**Q4：退出码 0、1、2、3、4 为什么要分这么细？**
A：调度器只读退出码，不分档就无法区分业务坏单、用法错误、配置故障与数据缺失。细分后 crontab 可对参数错误告警、对业务严格模式失败转人工、对配置错误阻断发布，不必靠猜日志。

## 十三、下一课预告

第 59 课《综合数据处理与分析项目》——第五阶段收官课：把前八课的文件检索、日志统计、查重、CSV/JSON 清洗、采集、索引、并发调度与命令行封装串成一个端到端的数据分析项目，交付需求文档、模块拆分、测试与性能报告。
