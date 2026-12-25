# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 4：把模板变成"一人一份"的通知单
--------------------------------------------------
本脚本用三段对比，讲透 python-docx 最坑的一件事：
  占位符在 Word 里不是一个整体，它可能被拆成好几个 run。

  做法 A（天真）：逐个 run 替换  → 拆开的那个占位符换不掉
  做法 B（粗暴）：p.text = 新文字 → 换掉了，但格式（加粗/字号）全丢
  做法 C（正确）：先把整段文字并到一个 run，再替换 → 又对又保格式

最后用正确做法生成 2 份真通知单，供你打开看效果。
"""
import os
import re
from docx import Document
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
TPL = os.path.join(WORK, "通知单模板.docx")
XLSX = os.path.join(WORK, "业主名单.xlsx")
OUTDIR = os.path.join(WORK, "输出")
os.makedirs(OUTDIR, exist_ok=True)

# ============================================================
# 0. 读 Excel，把每户变成一本"小字典"
# ============================================================
def load_roster(path):
    wb = load_workbook(path, read_only=True)
    ws = wb.active
    people = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None:
            continue
        room, name, phone, mail, area, price, months, amount = row
        people.append({
            "房号": room, "姓名": name, "电话": phone, "邮箱": mail,
            "面积": area, "单价": price, "欠费月数": months, "金额": amount,
        })
    wb.close()
    return people


# ============================================================
# 1. 做法 A：天真地逐个 run 替换（会漏）
# ============================================================
def naive_replace(p, mapping):
    """只在单个 run 内部替换——占位符被拆开就换不到"""
    hit = 0
    for r in p.runs:
        for key, val in mapping.items():
            ph = "{{" + key + "}}"
            if ph in r.text:
                hit += r.text.count(ph)
                r.text = r.text.replace(ph, str(val))
    return hit


# ============================================================
# 2. 做法 B：整段文字重写（会丢格式）
# ============================================================
def crude_replace(p, mapping):
    """把 p.text 整体重写：文字对了，但所有 run 被合成一个，加粗/字号全没"""
    text = p.text
    hit = 0
    for key, val in mapping.items():
        ph = "{{" + key + "}}"
        hit += text.count(ph)
        text = text.replace(ph, str(val))
    p.text = text          # ← 这一行是"格式杀手"
    return hit


# ============================================================
# 3. 做法 C：先并 run 再替换（推荐，写进工具箱）
# ============================================================
def replace_in_paragraph(p, mapping):
    """
    正确姿势：
      1) 把该段所有 run 的文字拼成完整一句（这样被拆开的占位符就"复原"了）
      2) 在完整句子上做替换
      3) 把结果写回第 1 个 run，其余 run 清空
      4) 第 1 个 run 的格式会成为整段格式——所以模板里"一段之内格式统一"最省心
    返回：替换掉的占位符个数
    """
    if not p.runs:
        return 0
    full = "".join(r.text for r in p.runs)
    hit = len(re.findall(r"\{\{.+?\}\}", full))   # 先数一下这段有几个占位符
    if hit == 0:
        return 0
    new = full
    for key, val in mapping.items():
        new = new.replace("{{" + key + "}}", str(val))
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ""
    return hit


def fill_doc(tpl_path, out_path, mapping):
    """打开模板 → 全文替换（段落 + 表格）→ 另存为新文件"""
    doc = Document(tpl_path)
    total = 0
    # 正文段落
    for p in doc.paragraphs:
        total += replace_in_paragraph(p, mapping)
    # 表格：一格一格走，格子里还能有多段
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    total += replace_in_paragraph(p, mapping)
    doc.save(out_path)
    return total


# ============================================================
# 4. 演示三段对比
# ============================================================
people = load_roster(XLSX)
p0 = people[0]
mapping = {
    "编号": "WY-2026-0001", "姓名": p0["姓名"], "房号": p0["房号"],
    "面积": f'{p0["面积"]:.1f}', "单价": f'{p0["单价"]:.2f}',
    "欠费月数": p0["欠费月数"], "金额": f'{p0["金额"]:.2f}',
    "公摊": "120.00", "合计": f'{p0["金额"] + 120:.2f}',
    "截止日": "2026 年 12 月 31 日", "物业名称": "阳光花园物业服务中心",
    "发函日期": "2026 年 12 月 9 日", "客服电话": "0571-8888 6666",
}

print("=" * 60)
print("【做法 A】逐个 run 替换")
docA = Document(TPL)
hitA = 0
for p in docA.paragraphs:
    hitA += naive_replace(p, mapping)
for tb in docA.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                hitA += naive_replace(p, mapping)
leftoverA = [p.text for p in docA.paragraphs if "{{" in p.text]
print(f"  替换命中 {hitA} 处")
print(f"  残留未替换的段落 {len(leftoverA)} 个：")
for t in leftoverA:
    print(f"    {t[:60]}...")
print(f"  正文段现在长这样：{docA.paragraphs[3].text[:80]}...")
print(f"  但称呼段的姓名加粗保住了：{docA.paragraphs[2].runs[1].bold}（逐 run 改的好处）")

print("=" * 60)
print("【做法 B】整段文字重写")
docB = Document(TPL)
hitB = 0
for p in docB.paragraphs:
    hitB += crude_replace(p, mapping)
for tb in docB.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                hitB += crude_replace(p, mapping)
leftoverB = [p.text for p in docB.paragraphs if "{{" in p.text]
greetB = docB.paragraphs[2]
print(f"  替换命中 {hitB} 处，残留 {len(leftoverB)} 个")
print(f"  称呼段文字：{greetB.text}")
print(f"  称呼段 run 数：{len(greetB.runs)}（原来是 3，现在被压成 1）")
print(f"  姓名还加粗吗？{greetB.runs[0].bold}（原模板里 {{姓名}} 是加粗的）")

print("=" * 60)
print("【做法 C】并 run 再替换（正确）")
docC = Document(TPL)
hitC = 0
for p in docC.paragraphs:
    hitC += replace_in_paragraph(p, mapping)
for tb in docC.tables:
    for row in tb.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                hitC += replace_in_paragraph(p, mapping)
leftoverC = [p.text for p in docC.paragraphs if "{{" in p.text]
print(f"  替换命中 {hitC} 处，残留 {len(leftoverC)} 个")
print(f"  称呼段文字：{docC.paragraphs[2].text}")
print(f"  称呼段 run 数：{len(docC.paragraphs[2].runs)}"
      f"（文字只剩 1 个 run 有，其余被清空）")
print(f"  姓名还加粗吗？{docC.paragraphs[2].runs[0].bold}"
      f"（整段沿用第 1 个 run「尊敬的 」的格式，所以加粗丢了）")
print("  → 结论：做法 C 保证「不漏」，格式则统一成第一个 run 的；")
print("     想让姓名单独加粗，要靠模板设计：让占位符独占一段或独占一个 run。")

# ============================================================
# 5. 用正确做法生成 2 份真通知单
# ============================================================
print("=" * 60)
print("【正式生成】前 2 户")
for p in people[:2]:
    mapping_i = dict(mapping)
    mapping_i.update({
        "编号": f'WY-2026-{people.index(p) + 1:04d}',
        "姓名": p["姓名"], "房号": p["房号"],
        "面积": f'{p["面积"]:.1f}', "单价": f'{p["单价"]:.2f}',
        "欠费月数": p["欠费月数"], "金额": f'{p["金额"]:.2f}',
        "合计": f'{p["金额"] + 120:.2f}',
    })
    out = os.path.join(OUTDIR, f'通知单_{p["房号"]}_{p["姓名"]}.docx')
    n = fill_doc(TPL, out, mapping_i)
    print(f'  {os.path.basename(out)}  替换 {n} 处  {os.path.getsize(out)} 字节')

# ============================================================
# 6. 回读自检：确认没有任何 {{ 残留
# ============================================================
print("=" * 60)
print("【回读自检】")
for fn in sorted(os.listdir(OUTDIR)):
    if not fn.endswith(".docx"):
        continue
    d = Document(os.path.join(OUTDIR, fn))
    txt = "\n".join(x.text for x in d.paragraphs)
    for tb in d.tables:
        for row in tb.rows:
            for cell in row.cells:
                txt += "\n" + cell.text
    bad = re.findall(r"\{\{.+?\}\}", txt)
    print(f"  {fn}: 残留占位符 {len(bad)} 个 {'✅' if not bad else '❌ ' + str(bad)}")
