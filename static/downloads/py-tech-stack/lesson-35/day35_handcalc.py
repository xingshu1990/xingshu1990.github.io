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
