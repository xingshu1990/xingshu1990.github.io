# -*- coding: utf-8 -*-
"""
day14_write.py —— 从零造一张"能交出去"的 Excel
运行：python day14_write.py
产出：小试牛刀.xlsx
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

wb = Workbook()
ws = wb.active
ws.title = "本月概览"

# 1) 写表头：一次追加一整行
ws.append(["门店", "销售额", "增长率"])

# 2) 写数据
ws.append(["城东店", 8061.5, 0.182])
ws.append(["城西店", 9235.0, 0.239])
ws.append(["城南店", 6120.0, -0.175])

# 3) 让表头好看：加粗 + 白字 + 深蓝底 + 居中
head_font = Font(bold=True, color="FFFFFF", size=11)
head_fill = PatternFill("solid", fgColor="1D4ED8")
center = Alignment(horizontal="center", vertical="center")
for cell in ws[1]:                      # ws[1] = 第 1 行的所有格子
    cell.font = head_font
    cell.fill = head_fill
    cell.alignment = center

# 4) 数字格式：金额带千分位、保留两位；增长率显示成百分比
for r in range(2, ws.max_row + 1):
    ws.cell(row=r, column=2).number_format = "#,##0.00"   # 8,061.50
    ws.cell(row=r, column=3).number_format = "0.0%"       # 18.2%

# 5) 负增长标红：让老板一眼看到问题店
for r in range(2, ws.max_row + 1):
    if ws.cell(row=r, column=3).value < 0:
        ws.cell(row=r, column=3).font = Font(color="C00000", bold=True)

# 6) 列宽 + 冻结首行（往下滚表头不跑）
ws.column_dimensions["A"].width = 12
ws.column_dimensions["B"].width = 14
ws.column_dimensions["C"].width = 10
ws.freeze_panes = "A2"

# 7) 细边框：四条边各一根细线
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=3):
    for cell in row:
        cell.border = box

wb.save("小试牛刀.xlsx")
print("已生成 小试牛刀.xlsx，共", ws.max_row, "行")
