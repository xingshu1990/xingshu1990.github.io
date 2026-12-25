# -*- coding: utf-8 -*-
"""
day14_check.py —— 交差前自检：把生成的报表读回来，逐格核对
运行：python day14_check.py
"""
from openpyxl import load_workbook

wb = load_workbook("门店销售月报_2026-11.xlsx")
print("工作表：", wb.sheetnames)

for name in wb.sheetnames:
    ws = wb[name]
    print("\n===== %s（%d 行 x %d 列）=====" % (name, ws.max_row, ws.max_column))
    for row in ws.iter_rows(values_only=True):
        print(row)

ws = wb["门店汇总"]
print("\n--- 格式抽查 ---")
print("D2 数字格式：", ws["D2"].number_format)
print("F2 数字格式：", ws["F2"].number_format)
print("H2 数字格式：", ws["H2"].number_format)
print("A1 是否合并：", ws.merged_cells.ranges)
