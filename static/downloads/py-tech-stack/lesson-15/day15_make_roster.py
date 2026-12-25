# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 1：造一份「业主名单.xlsx」
--------------------------------------------------
作用：模拟物业公司台账（12 户），供后面批量生成通知单使用。
用到的库：openpyxl（第 14 课学过）
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ---------- 1. 准备目录 ----------
BASE = os.path.dirname(os.path.abspath(__file__))   # 本脚本所在目录（code/）
WORK = os.path.join(BASE, "通知单")                  # 工作目录 code/通知单/
os.makedirs(WORK, exist_ok=True)                     # 已有就静默通过（第 13 课）

# ---------- 2. 台账原始数据 ----------
# 每一行 = 一户。字段顺序：房号, 姓名, 电话, 邮箱, 面积(㎡), 单价(元/㎡·月), 欠费月数
ROWS = [
    ("1-101", "张伟",   "13800001111", "zhangwei@example.com",  89.5, 2.5, 3),
    ("1-102", "李娜",   "13900003333", "lina@example.com",      76.2, 2.5, 1),
    ("1-201", "王强",   "13700005555", "wangqiang@example.com", 112.8, 2.5, 6),
    ("1-202", "刘敏",   "13600007777", "liumin@example.com",     68.0, 2.5, 2),
    ("2-101", "陈杰",   "13500009999", "chenjie@example.com",    95.4, 2.8, 4),
    ("2-102", "杨柳",   "13400002222", "yangliu@example.com",    88.1, 2.8, 1),
    ("2-201", "赵磊",   "13300004444", "zhaolei@example.com",   120.6, 2.8, 12),
    ("2-202", "孙丽",   "13200006666", "sunli@example.com",      72.3, 2.8, 2),
    ("3-101", "周杰",   "13100008888", "zhoujie@example.com",   105.0, 3.0, 5),
    ("3-102", "吴芳",   "13000001010", "wufang@example.com",     81.7, 3.0, 1),
    ("3-201", "郑浩",   "18900002020", "zhenghao@example.com",  138.9, 3.0, 8),
    ("3-202", "冯雪",   "18800003030", "fengxue@example.com",    64.5, 3.0, 3),
]

# ---------- 3. 新建工作簿并写表头 ----------
wb = Workbook()
ws = wb.active
ws.title = "业主名单"

HEADERS = ["房号", "姓名", "电话", "邮箱", "面积", "单价", "欠费月数", "应缴金额"]
ws.append(HEADERS)

# 表头样式（第 14 课的三件套：字体 / 填充 / 对齐）
head_font = Font(bold=True, color="FFFFFF", size=11)
head_fill = PatternFill("solid", fgColor="1D4ED8")
center = Alignment(horizontal="center", vertical="center")
thin = Side(style="thin", color="BFBFBF")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

for col in range(1, len(HEADERS) + 1):
    c = ws.cell(row=1, column=col)
    c.font = head_font
    c.fill = head_fill
    c.alignment = center
    c.border = border

# ---------- 4. 逐行写入数据，顺手算出「应缴金额」 ----------
for r in ROWS:
    room, name, phone, mail, area, price, months = r
    # 应缴金额 = 面积 × 单价 × 欠费月数（保留两位小数）
    amount = round(area * price * months, 2)
    ws.append([room, name, phone, mail, area, price, months, amount])
    # 给刚写进去的这一行加边框
    for col in range(1, len(HEADERS) + 1):
        ws.cell(row=ws.max_row, column=col).border = border

# 列宽（B 列放姓名给宽一点）
widths = {"A": 10, "B": 10, "C": 15, "D": 26, "E": 10, "F": 10, "G": 12, "H": 14}
for letter, w in widths.items():
    ws.column_dimensions[letter].width = w

ws.freeze_panes = "A2"          # 冻结首行
ws.auto_filter.ref = f"A1:H{ws.max_row}"   # 加筛选按钮

# ---------- 5. 保存 ----------
out = os.path.join(WORK, "业主名单.xlsx")
wb.save(out)
wb.close()                       # 第 14 课规矩：用完关掉

# ---------- 6. 回读自检（第 14 课习惯：写完必读一遍） ----------
from openpyxl import load_workbook
wb2 = load_workbook(out, read_only=True)
ws2 = wb2.active
total = 0.0
count = 0
for row in ws2.iter_rows(min_row=2, values_only=True):
    if row[0] is None:
        continue
    count += 1
    total += row[7]
wb2.close()

print(f"已生成：{out}")
print(f"户数 {count} 户，应缴合计 {total:.2f} 元")
print(f"平均每户 {total / count:.2f} 元")
