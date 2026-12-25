# -*- coding: utf-8 -*-
"""
day14_read.py —— 打开一个 Excel，看清楚它里面到底是什么
运行：python day14_read.py
前置：先跑过 day14_make_sales.py
"""
from openpyxl import load_workbook

path = "销售数据/城东店.xlsx"

# 1) 打开工作簿。read_only=True 表示"只读打开"，不占内存，适合几万行的大表
wb = load_workbook(path, read_only=True)

print("这个文件里有几张表：", wb.sheetnames)

ws = wb["销售明细"]          # 按名字取表
print("表名：", ws.title)
print("一共几行：", ws.max_row)
print("一共几列：", ws.max_column)

# 2) 取单个格子：两种写法等价
print("A1 格子：", ws["A1"].value)
print("第 2 行第 2 列：", ws.cell(row=2, column=2).value)

# 3) 看类型：Excel 里的数字取出来就是数字，文字取出来就是文字
print("B2 的值 =", ws["B2"].value, "类型 =", type(ws["B2"].value).__name__)
print("C2 的值 =", ws["C2"].value, "类型 =", type(ws["C2"].value).__name__)
print("D2 的值 =", ws["D2"].value, "类型 =", type(ws["D2"].value).__name__)

# 4) 最常用的一招：跳过表头，一行一行读，只要值不要格子对象
print("\n--- 前 3 行数据 ---")
count = 0
for row in ws.iter_rows(min_row=2, values_only=True):
    print(row)                       # row 是一个元组：(日期, 商品, 数量, 单价)
    count += 1
    if count == 3:
        break

# 5) 真正的汇总：读全部行，边读边累加
total = 0.0        # 总销售额
qty_all = 0        # 总件数
rows_all = 0       # 明细条数
for d, name, qty, price in ws.iter_rows(min_row=2, values_only=True):
    total = total + qty * price      # 这一行的销售额
    qty_all = qty_all + qty
    rows_all = rows_all + 1

print("\n明细条数：", rows_all)
print("总件数：", qty_all)
print("总销售额：", total)

wb.close()            # 只读模式要手动关，不然文件一直被占着
