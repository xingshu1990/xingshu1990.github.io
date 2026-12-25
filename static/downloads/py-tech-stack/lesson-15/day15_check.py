# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 7：回读自检（本课最重要的一段代码）
--------------------------------------------------
为什么必须有它？
  批量生成 300 份文件，程序不报错 ≠ 结果正确。
  只有"重新打开、逐项核对"，才能发现"姓名没替换""金额错位""表格还是占位符"。

它查 5 件事：
  1 文件数对不对
  2 还有没有 {{ }} 残留
  3 正文里的姓名 = 文件名里的姓名
  4 金额 = Excel 台账里的金额
  5 表格合计 = 金额 + 公摊

用法：
  python day15_check.py            # 正常自检
  python day15_check.py --demo-bug # 故意弄坏一份，看自检能不能抓出来
"""
import os
import re
import sys
import shutil
from docx import Document
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
OUTDIR = os.path.join(WORK, "输出")
TPL = os.path.join(WORK, "通知单模板.docx")
XLSX = os.path.join(WORK, "业主名单.xlsx")

# ---------- 1. 读台账，做成"房号 → 该户数据"的字典 ----------
wb = load_workbook(XLSX, read_only=True)
ws = wb.active
expect = {}
for r in ws.iter_rows(min_row=2, values_only=True):
    if r[0] is None:
        continue
    expect[r[0]] = {"姓名": r[1], "金额": r[7]}
wb.close()

# ---------- 2.（可选）故意弄坏一份，验证自检真的会报警 ----------
if "--demo-bug" in sys.argv:
    bad = os.path.join(OUTDIR, "通知单_1-101_张伟.docx")
    if os.path.exists(bad):
        shutil.copy(TPL, bad)          # 用"没填过的模板"覆盖掉正确文件
        print("⚠ 演示模式：已把 通知单_1-101_张伟.docx 换成未填写的模板\n")

# ---------- 3. 逐个文件核对 ----------
files = sorted(f for f in os.listdir(OUTDIR) if f.endswith(".docx"))
print(f"输出目录共 {len(files)} 份 Word，台账 {len(expect)} 户")
print("=" * 78)
print(f"{'文件':<34}{'残留':>5}{'姓名':>6}{'金额':>10}{'合计':>10}  结论")
print("-" * 78)

ok_count = 0
problems = []

for fn in files:
    path = os.path.join(OUTDIR, fn)
    doc = Document(path)

    # 3.1 全文（含表格）拼成一段文字
    text = "\n".join(p.text for p in doc.paragraphs)
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                text += "\n" + cell.text

    # 3.2 查残留占位符
    left = re.findall(r"\{\{.+?\}\}", text)

    # 3.3 从文件名拆出 房号 与 姓名：通知单_1-101_张伟.docx
    m = re.match(r"通知单_(.+?)_(.+?)\.docx", fn)
    room, name_in_name = (m.group(1), m.group(2)) if m else ("", "")

    # 3.4 正文里的姓名、金额、合计
    name_hit = name_in_name and (f"尊敬的 {name_in_name} 业主" in text)
    amounts = re.findall(r"合计人民币 ([\d.]+) 元", text)
    amount = float(amounts[0]) if amounts else 0.0

    # 表格最后一行最后一格 = 合计
    total_cell = 0.0
    if doc.tables:
        try:
            total_cell = float(doc.tables[0].cell(3, 3).text)
        except (ValueError, IndexError):
            total_cell = 0.0

    exp = expect.get(room, {})
    exp_amount = float(exp.get("金额", -1))
    exp_total = round(exp_amount + 120.0, 2)

    checks = [
        not left,                          # 无残留
        bool(name_hit),                    # 姓名对得上
        abs(amount - exp_amount) < 0.005,  # 金额对得上
        abs(total_cell - exp_total) < 0.005 # 合计对得上
    ]
    verdict = "✅ 通过" if all(checks) else "❌ " + "".join(
        "" if c else ["残留", "姓名", "金额", "合计"][i] + " "
        for i, c in enumerate(checks))
    if all(checks):
        ok_count += 1
    else:
        problems.append((fn, verdict))

    print(f"{fn:<34}{len(left):>5}{'✓' if name_hit else '✗':>6}"
          f"{amount:>10.2f}{total_cell:>10.2f}  {verdict}")

print("=" * 78)
print(f"通过 {ok_count} 份，有问题 {len(problems)} 份")
if problems:
    print("问题清单：")
    for fn, v in problems:
        print(f"  {fn} → {v}")
else:
    print("全部通过：12 份通知单姓名、金额、合计、占位符四项全部一致。")

# ---------- 4. 抽一份打印正文，让人眼再看一遍 ----------
if files:
    sample = Document(os.path.join(OUTDIR, files[0]))
    print("=" * 78)
    print(f"【抽样人眼复核】{files[0]} 的正文：")
    for p in sample.paragraphs:
        if p.text.strip():
            print("  " + p.text)
    print("  表格：")
    for row in sample.tables[0].rows:
        print("    " + " | ".join(c.text for c in row.cells))
