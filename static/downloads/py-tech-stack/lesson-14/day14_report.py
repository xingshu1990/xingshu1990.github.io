# -*- coding: utf-8 -*-
"""
day14_report.py —— 门店销售月报自动生成器（Python 实战② 主程序）
运行：python day14_report.py
前置：先跑 day14_make_sales.py 生成 销售数据/ 里的 3 个门店表
产出：门店销售月报_2026-11.xlsx（3 张表：门店汇总 / 商品排行 / 合并明细）
"""
import os
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ============ 0. 配置区：以后换月份只改这里 ============
DATA_DIR = "销售数据"                       # 明细表放在哪个文件夹
OUT_FILE = "门店销售月报_2026-11.xlsx"        # 报表存成什么名字
LAST_MONTH = {"城东店": 6820.0, "城西店": 8900.0, "城南店": 9600.0}

# ============ 1. 找出文件夹里所有 xlsx ============
files = []
for name in sorted(os.listdir(DATA_DIR)):   # sorted 让顺序固定，每次跑结果一样
    if name.endswith(".xlsx") and not name.startswith("~$"):
        files.append(name)                  # ~$ 开头是 Excel 打开时生成的临时文件，必须跳过

print("发现 %d 个明细文件：%s" % (len(files), files))

# ============ 2. 逐个文件读取并统计 ============
store_rows = []        # 每个门店一行的统计结果（列表里套字典）
all_detail = []        # 所有明细，后面写「合并明细」表用
goods = {}             # 商品维度汇总：{"保温杯": [件数, 销售额], ...}
grand_total = 0.0      # 全部门店销售额合计

for fname in files:
    store = fname.replace(".xlsx", "")          # 文件名去掉后缀就是店名
    path = os.path.join(DATA_DIR, fname)

    wb = load_workbook(path, read_only=True)
    ws = wb["销售明细"]

    total = 0.0        # 本店销售额
    qty_all = 0        # 本店件数
    n = 0              # 本店明细条数

    # min_row=2 跳过表头；values_only=True 只取值，不要格子对象
    for d, gname, qty, price in ws.iter_rows(min_row=2, values_only=True):
        if qty is None or price is None:        # 空行防御：宁可跳过，不要让程序崩
            continue
        sub = qty * price                       # 这一行的小计
        total = total + sub
        qty_all = qty_all + qty
        n = n + 1

        all_detail.append([store, d, gname, qty, price, sub])

        # 商品累加：先看字典里有没有这个商品，没有就先开一个 [0, 0]
        if gname not in goods:
            goods[gname] = [0, 0.0]
        goods[gname][0] = goods[gname][0] + qty
        goods[gname][1] = goods[gname][1] + sub

    wb.close()                                  # 只读模式用完要关

    last = LAST_MONTH.get(store, 0)             # 上月数；没有就按 0 处理
    if last > 0:
        growth = (total - last) / last          # 环比增长率：涨了多少，占上月的几成
    else:
        growth = 0.0
    avg = total / n if n > 0 else 0             # 单均金额（客单价）

    store_rows.append({
        "store": store, "n": n, "qty": qty_all,
        "total": total, "avg": avg, "last": last, "growth": growth,
    })
    grand_total = grand_total + total
    print("  %s：%2d 条，%3d 件，销售额 %9.2f 元" % (store, n, qty_all, total))

print("全部门店合计：%.2f 元" % grand_total)

# ============ 3. 算占比、排商品名次 ============
for r in store_rows:
    r["share"] = r["total"] / grand_total if grand_total > 0 else 0

# 商品按销售额从高到低排序：sorted + key 指定"按哪一列比"
goods_rank = sorted(goods.items(), key=lambda pair: pair[1][1], reverse=True)

# ============ 4. 开始写报表 ============
wb = Workbook()

# ---------- 样式素材（先备好，后面反复用） ----------
HEAD_FONT = Font(bold=True, color="FFFFFF", size=11)
HEAD_FILL = PatternFill("solid", fgColor="1D4ED8")
TITLE_FONT = Font(bold=True, size=14, color="1D4ED8")
CENTER = Alignment(horizontal="center", vertical="center")
RIGHT = Alignment(horizontal="right", vertical="center")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(ws, ncol, row=1):
    """把指定行做成表头样式（默认第 1 行；有合并标题的表要传 row=2）"""
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.alignment = CENTER
    ws.freeze_panes = "A2"          # 冻结首行


def box_all(ws, nrow, ncol):
    """给整块数据加细边框"""
    for row in ws.iter_rows(min_row=1, max_row=nrow, max_col=ncol):
        for cell in row:
            cell.border = BOX


# ---------- 表 1：门店汇总 ----------
ws1 = wb.active
ws1.title = "门店汇总"
ws1["A1"] = "2026 年 11 月 门店销售汇总"
ws1["A1"].font = TITLE_FONT
ws1.merge_cells("A1:I1")            # 合并 A1 到 I1 九个格子做标题
ws1["A1"].alignment = CENTER

ws1.append(["门店", "明细条数", "总件数", "总销售额", "单均金额",
            "销售额占比", "上月销售额", "环比增长率", "评级"])

for r in store_rows:
    if r["growth"] >= 0.10:
        level = "优秀"
    elif r["growth"] >= 0:
        level = "达标"
    else:
        level = "预警"
    ws1.append([r["store"], r["n"], r["qty"], round(r["total"], 2), round(r["avg"], 2),
                round(r["share"], 4), r["last"], round(r["growth"], 4), level])

# 合计行
ws1.append(["合计", sum(r["n"] for r in store_rows), sum(r["qty"] for r in store_rows),
            round(grand_total, 2), "", 1.0, sum(r["last"] for r in store_rows),
            round((grand_total - sum(r["last"] for r in store_rows)) / sum(r["last"] for r in store_rows), 4), ""])

# 数字格式
for r in range(2, ws1.max_row + 1):
    ws1.cell(row=r, column=4).number_format = "#,##0.00"
    ws1.cell(row=r, column=5).number_format = "#,##0.00"
    ws1.cell(row=r, column=6).number_format = "0.0%"
    ws1.cell(row=r, column=7).number_format = "#,##0.00"
    ws1.cell(row=r, column=8).number_format = "+0.0%;-0.0%;0.0%"
    if isinstance(ws1.cell(row=r, column=8).value, (int, float)) and ws1.cell(row=r, column=8).value < 0:
        ws1.cell(row=r, column=8).font = Font(color="C00000", bold=True)
        ws1.cell(row=r, column=9).font = Font(color="C00000", bold=True)

# 合计行加粗、加浅灰底
for c in range(1, 10):
    cell = ws1.cell(row=ws1.max_row, column=c)
    cell.font = Font(bold=True)
    cell.fill = PatternFill("solid", fgColor="F1F5F9")

for col, w in zip("ABCDEFGHI", [12, 11, 10, 14, 12, 12, 13, 13, 8]):
    ws1.column_dimensions[col].width = w
style_header(ws1, 9, row=2)
box_all(ws1, ws1.max_row, 9)

# ---------- 表 2：商品排行 ----------
ws2 = wb.create_sheet("商品排行")
ws2.append(["名次", "商品", "总件数", "销售额", "销售额占比"])
for i, (gname, vals) in enumerate(goods_rank, start=1):
    ws2.append([i, gname, vals[0], round(vals[1], 2), round(vals[1] / grand_total, 4)])

for r in range(2, ws2.max_row + 1):
    ws2.cell(row=r, column=4).number_format = "#,##0.00"
    ws2.cell(row=r, column=5).number_format = "0.0%"
for col, w in zip("ABCDE", [8, 12, 10, 14, 12]):
    ws2.column_dimensions[col].width = w
style_header(ws2, 5)
box_all(ws2, ws2.max_row, 5)

# ---------- 表 3：合并明细 ----------
ws3 = wb.create_sheet("合并明细")
ws3.append(["门店", "日期", "商品", "数量", "单价", "小计"])
for row in all_detail:
    ws3.append(row)

for r in range(2, ws3.max_row + 1):
    ws3.cell(row=r, column=5).number_format = "#,##0.00"
    ws3.cell(row=r, column=6).number_format = "#,##0.00"
for col, w in zip("ABCDEF", [12, 12, 12, 8, 10, 12]):
    ws3.column_dimensions[col].width = w
ws3.auto_filter.ref = "A1:F%d" % ws3.max_row      # 给明细加筛选按钮
style_header(ws3, 6)
box_all(ws3, ws3.max_row, 6)

wb.save(OUT_FILE)
print("\n报表已生成：%s" % OUT_FILE)
print("包含工作表：%s" % wb.sheetnames)
