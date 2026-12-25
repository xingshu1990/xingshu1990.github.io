# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 3：造一份「通知单模板.docx」
--------------------------------------------------
思路：模板里只放「占位符」（{{姓名}} 这种），程序跑的时候把占位符换成真数据。
好处：改版式不用改代码，改代码不用碰版式——两份工作彻底分开。

本模板刻意埋了一个坑：
  「{{姓名}}」被拆成 3 个 run（Word 里真实存在的情况），
  到零件 4 会让你亲眼看到"直接按 run 替换"为什么失败。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
os.makedirs(WORK, exist_ok=True)
OUT = os.path.join(WORK, "通知单模板.docx")


def set_cn_font(run, name="宋体", size=None, bold=None, color=None):
    """统一设置中英文字体（中文必须单独设 eastAsia，否则不生效）"""
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


doc = Document()

# ---------- 页面：A4 + 页边距 ----------
sec = doc.sections[0]
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)
sec.left_margin = Cm(2.6)
sec.right_margin = Cm(2.6)

# ---------- 标题 ----------
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = t.add_run("物业费缴纳通知单")
set_cn_font(tr, "黑体", 22, True)

# 小字编号行（右对齐）
no = doc.add_paragraph()
no.alignment = WD_ALIGN_PARAGRAPH.RIGHT
nr = no.add_run("编号：{{编号}}")
set_cn_font(nr, "宋体", 9, False, RGBColor(0x80, 0x80, 0x80))

# ---------- 称呼：故意拆成 3 个 run ----------
greet = doc.add_paragraph()
greet.paragraph_format.space_before = Pt(16)
greet.add_run("尊敬的 ")                      # run 1
greet.add_run("{{姓名}}").bold = True         # run 2（加粗，方便肉眼验证格式是否被破坏）
greet.add_run(" 业主：")                       # run 3
for r in greet.runs:
    set_cn_font(r, "宋体", 12)

# ---------- 正文 ----------
body = doc.add_paragraph()
body.paragraph_format.first_line_indent = Pt(24)
body.paragraph_format.line_spacing = 1.5
body.add_run(
    "经核对，您名下 {{房号}} 室（建筑面积 {{面积}} 平方米）"
    "自入住以来累计欠缴物业费 {{欠费月数}} 个月，"
    "应缴金额合计人民币 "
)
# ↓↓↓ 这里故意把 {{金额}} 拆成两个 run：Word 在拼写检查/输入法切换时真会这么干
body.add_run("{{金")
body.add_run("额}}")
body.add_run(" 元。请于 {{截止日}} 前完成缴纳。")
for r in body.runs:
    set_cn_font(r, "宋体", 12)

# ---------- 明细表（表里也放占位符） ----------
detail = doc.add_paragraph()
detail.paragraph_format.space_before = Pt(10)
dr = detail.add_run("费用明细")
set_cn_font(dr, "黑体", 12, True)

table = doc.add_table(rows=4, cols=4)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER

grid = [
    ["收费项目", "计费面积", "单价（元/㎡·月）", "小计（元）"],
    ["物业费", "{{面积}}", "{{单价}}", "{{金额}}"],
    ["公摊水电", "—", "—", "{{公摊}}"],
    ["合计", "—", "—", "{{合计}}"],
]
for i, row_data in enumerate(grid):
    for j, text in enumerate(row_data):
        cell = table.cell(i, j)
        cell.text = text                       # 写内容
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in para.runs:
            set_cn_font(r, "宋体", 10.5, bold=(i == 0))

# 列宽（表格里改宽度要逐格设，不能只设列）
widths = [Cm(3.2), Cm(3.2), Cm(4.6), Cm(3.6)]
for row in table.rows:
    for idx, w in enumerate(widths):
        row.cells[idx].width = w

# ---------- 结尾 ----------
tail = doc.add_paragraph()
tail.paragraph_format.space_before = Pt(18)
tail.alignment = WD_ALIGN_PARAGRAPH.RIGHT
tr2 = tail.add_run("{{物业名称}}\n{{发函日期}}")
set_cn_font(tr2, "宋体", 12)

note = doc.add_paragraph()
note.paragraph_format.space_before = Pt(18)
nr2 = note.add_run("温馨提示：如已缴纳请忽略本通知；疑问请致电 {{客服电话}}。")
set_cn_font(nr2, "宋体", 9, False, RGBColor(0x80, 0x80, 0x80))

doc.save(OUT)

# ---------- 回读自检：数占位符 ----------
doc2 = Document(OUT)
all_text = "\n".join(p.text for p in doc2.paragraphs)
for tb in doc2.tables:
    for row in tb.rows:
        for cell in row.cells:
            all_text += "\n" + cell.text

import re
holders = sorted(set(re.findall(r"\{\{(.+?)\}\}", all_text)))
print(f"已生成：{OUT}")
print(f"段落数：{len(doc2.paragraphs)}，表格数：{len(doc2.tables)}")
print(f"占位符共 {len(holders)} 种：{'、'.join(holders)}")
print(f"称呼段的 run 数：{len(doc2.paragraphs[2].runs)}")
print(f"称呼段第 2 个 run 的文字：{doc2.paragraphs[2].runs[1].text!r}")
print(f"文件大小：{os.path.getsize(OUT)} 字节")
