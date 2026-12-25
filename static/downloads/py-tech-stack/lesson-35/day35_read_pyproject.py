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
