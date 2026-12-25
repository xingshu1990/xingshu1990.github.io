# -*- coding: utf-8 -*-
"""
day36_scan_closure.py —— 搬家前先算清要搬多少箱子：依赖闭包扫描器

为什么需要它：
    进度里写着「把 10 个老模块搬进包」，但那是人工数的「直接朋友」。
    一个模块 import 了另一个模块，另一个又 import 了第三个……
    真正要搬的是「朋友的朋友的朋友」——这就叫【依赖闭包】。
    靠眼睛数必漏；用 ast 模块把 import 语句解析出来，再一层层 BFS 展开，才算得准。

它做什么：
    ① 扫描 assistant34/ 下所有 .py（不含 __pycache__）
    ② 找出包内文件里「绝对导入」了哪些顶层名字（如 import day30_data）
    ③ 只要这个名字在 code/ 下有同名 .py，就算一个「包外本地依赖」
    ④ 从这些依赖出发做广度优先搜索（BFS），把它们的依赖也展开 → 传递闭包
    ⑤ 扫出闭包里「运行时读取」的数据文件（os.path.join(HERE, ...) 的常量）

用法：
    python day36_scan_closure.py

输出：
    搬家前（第 35 课刚结束的状态）：直接依赖 11 个 → 闭包 27 个 → 数据 4 项
    搬家后（第 36 课完成的状态）：包外本地依赖 0 个 → legacy 27 个模块 + assets 资产
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "assistant34")
PKG_NAME = "assistant34"


def package_py_files(pkg_dir):
    """列出包内所有 .py 文件（跳过 __pycache__），返回绝对路径列表。"""
    out = []
    for root, dirs, files in os.walk(pkg_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]      # 缓存目录不算源码
        for f in sorted(files):
            if f.endswith(".py"):
                out.append(os.path.join(root, f))
    return sorted(out)


def local_module_path(name):
    """顶层名字 name 如果在 code/ 下有 name.py，就返回路径；否则 None。"""
    p = os.path.join(HERE, name + ".py")
    return p if os.path.isfile(p) else None


def parse_imports(path):
    """
    用 ast 解析一个 .py 文件里的所有 import 语句。
    返回 (相对导入列表, 绝对导入的顶层名列表)。
    例：from .legacy import day30_data as D30  → 相对导入 ['.legacy']
        import day30_data as D30              → 绝对导入 ['day30_data']
        from day18_data import tokenize18     → 绝对导入 ['day18_data']
    """
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src, filename=path)
    rel, abs_top = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                abs_top.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                rel.append("." * node.level + (node.module or ""))
            elif node.module:
                abs_top.append(node.module.split(".")[0])
    return rel, abs_top


# ---------- 数据文件：两种「运行时读取」写法 ----------
# 写法 A：path = path or os.path.join(HERE, "停用词.txt")
PAT_A = re.compile(r'path\s+or\s+os\.path\.join\(HERE,\s*"([^"]+)"\)')
# 写法 B：NOTE_DIR = os.path.join(HERE, "留言") / CORPUS = os.path.join(HERE, "标注留言.csv")
PAT_B = re.compile(r'^(NOTE_DIR|CORPUS)\s*=\s*os\.path\.join\(HERE,\s*"([^"]+)"\)', re.M)
# 其他 HERE 拼接（多半是 __main__ 演示里写输出文件，不参与运行时读取）
PAT_ANY = re.compile(r'os\.path\.join\(HERE,\s*"([^"]+)"\)')


def scan_runtime_assets(mod_paths):
    """从闭包模块源码里找运行时读取的数据文件，返回去重后的资产名列表。"""
    found = []
    for p in mod_paths:
        src = open(p, encoding="utf-8").read()
        for m in PAT_A.finditer(src):
            found.append(m.group(1))
        for m in PAT_B.finditer(src):
            found.append(m.group(2))
    uniq = []
    for x in found:
        if x not in uniq:
            uniq.append(x)
    return uniq


def scan_other_here_refs(mod_paths):
    """找出「不是运行时读取」的 HERE 拼接，返回 [(模块, 文件名), ...]。"""
    out = []
    for p in mod_paths:
        src = open(p, encoding="utf-8").read()
        runtime = set(m.group(1) for m in PAT_A.finditer(src))
        runtime |= set(m.group(2) for m in PAT_B.finditer(src))
        for m in PAT_ANY.finditer(src):
            name = m.group(1)
            if name not in runtime:
                out.append((os.path.basename(p), name))
    return out


def asset_size(name):
    """文件返回字节数；目录返回 (文件数, 总字节)。"""
    p = os.path.join(HERE, name)
    if os.path.isfile(p):
        return os.path.getsize(p)
    n = total = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            n += 1
            total += os.path.getsize(os.path.join(root, f))
    return n, total


def compute_closure():
    """
    算出 assistant34 的包外本地依赖闭包。
    返回 (包内 .py 列表, 直接依赖字典 {模块: [谁 import 了它]}, 闭包字典 {模块: [它依赖的本地模块]})。
    day36_migrate.py 直接调用本函数，保证「扫描器」和「搬家脚本」用的是同一套算法。
    """
    pkg_files = package_py_files(PKG)

    # 直接依赖：包内文件的绝对导入里，能在 code/ 找到同名 .py 的
    direct = {}
    for p in pkg_files:
        _rel, abs_top = parse_imports(p)
        rel_pkg = os.path.relpath(p, HERE).replace("\\", "/")
        for name in abs_top:
            if name == PKG_NAME:
                continue
            if local_module_path(name):
                direct.setdefault(name, []).append(rel_pkg)

    # 传递闭包：从直接依赖出发 BFS，把「朋友的朋友」全部展开
    closure = {}
    queue = sorted(direct)
    while queue:
        name = queue.pop(0)
        if name in closure:
            continue
        path = local_module_path(name)
        _rel, abs_top = parse_imports(path)
        deps = []
        for x in abs_top:
            if x != PKG_NAME and local_module_path(x):
                deps.append(x)
                if x not in closure and x not in queue:
                    queue.append(x)
        closure[name] = sorted(set(deps))
    return pkg_files, direct, closure


def main():
    pkg_files, direct, closure = compute_closure()
    print("一、包内源码（%s/ 下所有 .py，共 %d 个）" % (PKG_NAME, len(pkg_files)))
    for p in pkg_files:
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        print("   %-42s %6d 字节" % (rel, os.path.getsize(p)))
    print()

    print("二、直接依赖的包外老模块（%d 个）" % len(direct))
    for name in sorted(direct):
        print("   %-16s ← %s" % (name, "、".join(sorted(set(direct[name])))))
    print()

    print("三、传递闭包（朋友的朋友全算上，共 %d 个模块）" % len(closure))
    total_bytes = 0
    for name in sorted(closure):
        p = local_module_path(name)
        size = os.path.getsize(p)
        total_bytes += size
        print("   %-16s %6d 字节  ← 依赖：%s" % (
            name, size, "、".join(closure[name]) if closure[name] else "（无本地依赖）"))
    print("   合计 %d 个模块 / %d 字节" % (len(closure), total_bytes))
    print()

    # ---- ④ 运行时读取的数据文件 ----
    mod_paths = [local_module_path(n) for n in sorted(closure)]
    assets = scan_runtime_assets(mod_paths)
    print("四、运行时读取的数据文件（%d 项）" % len(assets))
    for name in assets:
        sz = asset_size(name)
        if isinstance(sz, tuple):
            print("   %-14s 目录：%d 个文件 / %d 字节" % (name, sz[0], sz[1]))
        else:
            print("   %-14s 文件：%d 字节" % (name, sz))
    print()

    others = scan_other_here_refs(mod_paths)
    print("五、其他 HERE 拼接（%d 处，全部是 __main__ 演示写输出，不参与运行时读取）" % len(others))
    for mod, name in others:
        print("   %-18s → %s" % (mod, name))
    print()

    print("六、结论")
    if closure:
        print("   直接依赖 %d 个，但真实闭包是 %d 个模块 + %d 项数据文件。" % (len(direct), len(closure), len(assets)))
        print("   只搬「10 个直接朋友」会漏掉 %d 个，装到别的机器上照样 ImportError。" % (len(closure) - len(direct)))
    else:
        legacy_dir = os.path.join(PKG, "legacy")
        assets_dir = os.path.join(PKG, "assets")
        legacy_py = sorted(f for f in os.listdir(legacy_dir)
                           if f.endswith(".py") and f != "__init__.py") if os.path.isdir(legacy_dir) else []
        n_assets = sum(len(fs) for _r, _d, fs in os.walk(assets_dir)) if os.path.isdir(assets_dir) else 0
        print("   包外本地依赖：0 个（包外老模块已全部搬进包内）")
        print("   包内 legacy 模块：%d 个；包内 assets 文件：%d 个" % (len(legacy_py), n_assets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
