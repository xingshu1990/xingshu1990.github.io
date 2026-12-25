# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 2：python-docx 八件套速通
--------------------------------------------------
用 8 个小段落，把"用代码写 Word"必需的零件一次摸清：
  1 最小可用：新建 + 写字 + 保存
  2 段落 / 标题 / 对齐
  3 run 与字体（含中文字体的隐藏坑）
  4 行距与段间距
  5 表格
  6 页面设置（页边距 / 纸张）
  7 分页符
  8 回读自检（数一数到底写进去几段、几个字）
运行完会生成 code/通知单/docx八件套.docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
os.makedirs(WORK, exist_ok=True)
OUT = os.path.join(WORK, "docx八件套.docx")

# ============ 1. 最小可用：三行代码造一份 Word ============
doc = Document()                       # 新建一个空文档（相当于点了"空白文档"）
doc.add_paragraph("这是第一段话，用 add_paragraph 写进来的。")
# 注意：这里不保存，后面继续往里加东西

# ============ 2. 段落 / 标题 / 对齐 ============
doc.add_heading("一级标题（add_heading level=1）", level=1)   # 内置标题样式
doc.add_heading("二级标题", level=2)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER      # 居中对齐
p.add_run("这行字是居中的")

p2 = doc.add_paragraph("这行靠右")
p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT

# ============ 3. run 与字体（本课第一个大坑） ============
# 一个段落里可以塞多个 run，每个 run 可以有自己的一套格式
p3 = doc.add_paragraph()
r1 = p3.add_run("【加粗】")
r1.bold = True
r1.font.size = Pt(14)                         # 字号：14 磅
r2 = p3.add_run("【红色】")
r2.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)  # 颜色：RGB 三个数，0xC0 = 192
r3 = p3.add_run("【普通】")

# 中文字体必须设两次：name 管英文，eastAsia 管中文，少一个中文还是默认宋体
p4 = doc.add_paragraph()
r4 = p4.add_run("这段是微软雅黑，中文也要跟着变")
r4.font.name = "微软雅黑"                                    # 管英文/数字
r4._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")      # 管中文（隐藏开关）

# ============ 4. 行距与段间距 ============
p5 = doc.add_paragraph("这一段行距 1.5 倍、段后 12 磅、首行缩进 2 字符。")
pf = p5.paragraph_format
pf.line_spacing = 1.5          # 1.5 倍行距
pf.space_after = Pt(12)        # 段后 12 磅
pf.first_line_indent = Pt(24)  # 首行缩进 24 磅（小四号字约等于 2 字符）

# ============ 5. 表格 ============
rows, cols = 3, 3
table = doc.add_table(rows=rows, cols=cols)
table.style = "Table Grid"                    # 加边框的样式名，写错会 KeyError

data = [["项目", "单价", "金额"],
        ["物业费", "2.50", "801.00"],
        ["公摊电费", "—", "120.00"]]
for i in range(rows):
    for j in range(cols):
        cell = table.cell(i, j)
        cell.text = data[i][j]                # 单元格先清空再写
        if i == 0:
            cell.paragraphs[0].runs[0].bold = True   # 表头加粗

# 合并第一行前两格，演示 merge
# （本段注释掉，避免打乱上面的表；想试就把下面一行前面的 # 去掉）
# table.cell(0, 0).merge(table.cell(0, 1))

# ============ 6. 页面设置 ============
sec = doc.sections[0]                  # 第一节（普通文档只有一节）
sec.top_margin = Cm(2.5)               # 上边距 2.5 厘米
sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(3.0)

# ============ 7. 分页符 ============
doc.add_page_break()                   # 从这里开始换到第二页
doc.add_paragraph("我在第二页。")

# ============ 8. 保存 + 回读自检 ============
doc.save(OUT)

doc2 = Document(OUT)                   # 重新打开刚存的文件

# 按内容找段落（序号不可靠：add_heading 也会占一个段落位）
target = None
for i, para in enumerate(doc2.paragraphs):
    if "【加粗】" in para.text:
        target = (i, para)
        break

print(f"已生成：{OUT}")
print(f"段落数：{len(doc2.paragraphs)}")
print(f"表格数：{len(doc2.tables)}")
print(f"表格尺寸：{len(doc2.tables[0].rows)} 行 × {len(doc2.tables[0].columns)} 列")
print(f"第 1 段内容：{doc2.paragraphs[0].text}")
print(f"含【加粗】的段落在第 {target[0]} 段")
print(f"  该段 run 个数：{len(target[1].runs)}")
print(f"  该段整体文字：{target[1].text}")
print(f"  第 1 个 run 的文字：{target[1].runs[0].text}")
print(f"  第 1 个 run 加粗？{target[1].runs[0].bold}")
print(f"  第 2 个 run 颜色：{target[1].runs[1].font.color.rgb}")
print(f"页面左边距：{doc2.sections[0].left_margin.cm:.1f} 厘米")
print(f"文件大小：{os.path.getsize(OUT)} 字节")
