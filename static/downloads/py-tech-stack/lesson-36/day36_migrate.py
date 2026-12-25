# -*- coding: utf-8 -*-
"""
day36_migrate.py —— 把「朋友的朋友」整批搬进包：老模块 + 数据文件的搬家脚本

它做四件事（全部可重复执行，重复跑结果一样）：
    ① 调 day36_scan_closure.compute_closure() 算出真实闭包（27 个模块）
    ② 把这 27 个 .py 复制进 assistant34/legacy/，并把文件里的绝对导入改成相对导入：
           import day30_data as D30          →  from . import day30_data as D30
           from day18_data import tokenize18 →  from .day18_data import tokenize18
       为什么必须改：装进 site-packages 后，code/ 不在 sys.path 里，
       `import day30_data` 会去找顶层模块（找不到）；改成相对导入后只在 legacy 子包内部找。
    ③ 把 4 项运行时数据复制进 assistant34/assets/（停用词.txt / 留言/ / 标注留言.csv / 团长留言80.csv）
    ④ 把 legacy 里 5 个读数据的模块从「按 __file__ 找同级目录」改成「按 resources.asset_path 找包内资产」
       （day16_clean / day17_data / day18_data / day19_data / day21_data）

它不改的东西（留给手工改，课文里逐处展示）：
    assistant34/__init__.py（删 sys.path 桥接、升版本号）
    assistant34/router.py / task.py / feedback.py（3 个门面改导入路径）
    assistant34/tests/test_regression.py（旧版对照改成 legacy 里的那一份）

用法：
    python day36_migrate.py
"""
import os
import re
import shutil
import sys

import day36_scan_closure as S

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
LEGACY = os.path.join(PKG, "legacy")
ASSETS = os.path.join(PKG, "assets")

# 绝对导入 → 相对导入 的两条正则（保留缩进、别名与行尾注释）
RE_IMPORT_AS = re.compile(r'^(\s*)import (day\d+_\w+)(\s+as\s+\w+)?(\s*#.*)?$')
RE_FROM = re.compile(r'^(\s*)from (day\d+_\w+) import (.*)$')


def rewrite_imports(text):
    """把文本里的 `import dayNN_x` / `from dayNN_x import ...` 改成相对导入，返回 (新文本, 改了几行)。"""
    out, changed = [], 0
    for line in text.split("\n"):
        m = RE_IMPORT_AS.match(line)
        if m:
            indent, mod, alias, comment = m.groups()
            out.append("%sfrom . import %s%s%s" % (indent, mod, alias or "", comment or ""))
            changed += 1
            continue
        m = RE_FROM.match(line)
        if m:
            indent, mod, rest = m.groups()
            out.append("%sfrom .%s import %s" % (indent, mod, rest))
            changed += 1
            continue
        out.append(line)
    return "\n".join(out), changed


def rewrite_asset_paths(text, assets):
    """把 `os.path.join(HERE, "停用词.txt")` 这类运行时数据路径改成 `asset_path("停用词.txt")`。"""
    changed = 0
    for name in assets:
        old = 'os.path.join(HERE, "%s")' % name
        new = 'asset_path("%s")' % name
        if old in text:
            changed += text.count(old)
            text = text.replace(old, new)
    if changed and "from ..resources import asset_path" not in text:
        # 插在 HERE = os.path.dirname(...) 这一行之前，保证在用到 asset_path 之前已导入
        lines = text.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("HERE = os.path.dirname"):
                lines.insert(i, "from ..resources import asset_path   # 第 36 课：数据已搬进 assistant34/assets/")
                break
        else:
            raise RuntimeError("找不到 HERE = os.path.dirname 这一行，无法插入 asset_path 导入")
        text = "\n".join(lines)
    return text, changed


def main():
    _pkg_files, _direct, closure = S.compute_closure()
    if not closure:
        print("闭包为空：包内已经没有包外本地依赖（可能已经搬过家了）")
        return 0
    modules = sorted(closure)
    print("一、闭包扫描：要搬 %d 个模块" % len(modules))

    os.makedirs(LEGACY, exist_ok=True)
    os.makedirs(ASSETS, exist_ok=True)

    # ---------- ② 复制模块 + 改导入 ----------
    total_import_lines = 0
    total_asset_refs = 0
    assets = S.scan_runtime_assets([S.local_module_path(m) for m in modules])
    print("二、复制进 assistant34/legacy/ 并改写导入")
    for name in modules:
        src = S.local_module_path(name)
        raw = open(src, encoding="utf-8").read()
        new_text, n_imp = rewrite_imports(raw)
        new_text, n_asset = rewrite_asset_paths(new_text, assets)
        dst = os.path.join(LEGACY, name + ".py")
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
        total_import_lines += n_imp
        total_asset_refs += n_asset
        extra = "，数据路径 %d 处" % n_asset if n_asset else ""
        print("   %-16s %6d 字节  改写导入 %d 行%s" % (name + ".py", os.path.getsize(dst), n_imp, extra))
    print("   合计：%d 个模块，改写导入 %d 行，数据路径 %d 处" % (len(modules), total_import_lines, total_asset_refs))
    print()

    # ---------- legacy 子包的 __init__.py ----------
    init_lines = [
        "# -*- coding: utf-8 -*-",
        '"""',
        "assistant34.legacy —— 第 36 课从项目根 code/ 搬进来的 %d 个老模块" % len(modules),
        "",
        "它们原来是第 16~32 课的顶层脚本（day16_clean.py ... day32_assistant.py），",
        "现在住进包里的子包：导入路径从 `import day30_data` 变成",
        "`from assistant34.legacy import day30_data`（包内部用相对导入 `from . import day30_data`）。",
        "",
        "这里故意不写任何 import：",
        "    ① 谁用谁自己 import，避免一 import assistant34 就把 27 个模块全拉进来；",
        "    ② day16_clean 在 import 时就会读 停用词.txt，保持按需加载更干净。",
        '"""',
        "",
        "LEGACY_MODULES = [",
    ]
    for name in modules:
        init_lines.append('    "%s",' % name)
    init_lines.append("]")
    init_lines.append("")
    with open(os.path.join(LEGACY, "__init__.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(init_lines))
    print("三、写入 assistant34/legacy/__init__.py（列出 %d 个模块名，不预加载）" % len(modules))
    print()

    # ---------- ③ 复制数据文件 ----------
    print("四、复制运行时数据到 assistant34/assets/")
    for name in assets:
        src = os.path.join(HERE, name)
        dst = os.path.join(ASSETS, name)
        if os.path.isdir(src):
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            n = sum(len(fs) for _r, _d, fs in os.walk(dst))
            size = sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(dst) for f in fs)
            print("   %-14s 目录 → 复制 %d 个文件 / %d 字节" % (name + "/", n, size))
        else:
            shutil.copy2(src, dst)
            print("   %-14s 文件 → %d 字节" % (name, os.path.getsize(dst)))
    print()
    print("五、搬家完成：legacy %d 个模块 + assets %d 项" % (len(modules), len(assets)))
    print("   下一步（手工）：删 __init__.py 的 sys.path 桥接 → 改 router/task/feedback 的导入 → 改测试 → 配 package-data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
