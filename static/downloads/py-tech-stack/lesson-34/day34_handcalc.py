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
