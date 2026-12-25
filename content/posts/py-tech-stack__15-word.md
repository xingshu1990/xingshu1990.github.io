---
title: "第15课｜批量生成 Word 通知单 + 自动发邮件"
url: "/py-tech-stack/15-word/"
slug: "15-word"
date: 2026-12-09T00:00:08+08:00
description: "一句话：把一份 Excel 台账，变成 12 份能盖章的 Word 通知单，再变成 12 封带附件的邮件——全程 0.43 秒。 --- 0. 上一课停在哪，这一课往哪走 第 14 课你干完的事是：读 Excel → 算…"
categories:
  - Python技术栈
tags:
  - 自动发邮件
  - Word
  - Python技术栈
lesson: 15
---

> 一句话：把一份 [Excel](/py-tech-stack/14-excel/) 台账，变成 12 份能盖章的 Word 通知单，再变成 12 封带附件的邮件——全程 0.43 秒。

---

## 0. 上一课停在哪，这一课往哪走

第 14 课你干完的事是：**读 Excel → 算 → 写成一张漂亮的月报**。

但月报有个尴尬：它只在你自己的电脑上。老板要看，你得发给他；业主要看，你得打印出来。

所以这一课解决的是"**结果怎么出门**"：

1. 出门第一站：变成一份**正式文件**（<mark class="term-hl">Word</mark>），能打印、能盖章、能存档。
2. 出门第二站：变成一封**邮件**，自动送到每个人手里。

这两步合起来，就是现实世界里 90% 的"办公自动化"真正在干的事。

本课交付的是 Python 实战第三个项目：**批量生成 Word 通知单 + 自动发邮件**。

---

## 1. 生活化引入：年底那 300 张通知单

十二月中旬，阳光花园物业服务中心。

会计小刘桌上摆着一张 Excel：300 户业主，谁家欠了几个月物业费、该交多少钱，全在里面。

主任说："月底前把催缴通知单发出去，纸质的贴门，有邮箱的也发一份电子版。"

小刘的干法是这样的：

1. 打开 Word 里那份「通知单模板.docx」。
2. 把"尊敬的 ____ 业主"里的名字改成张伟。
3. 把房号、面积、欠费月数、金额一个一个填进去。
4. 另存为「通知单_1-101_张伟.docx」。
5. 打开邮箱，收件人填 zhangwei@example.com，主题写好，把附件挂上，点发送。
6. 回到第 2 步，换下一个人。

**一个人 2 分钟。300 个人 = 600 分钟 = 10 个小时。**

而且这 10 个小时里有三种必然发生的事故：

| 事故 | 后果 |
|---|---|
| 复制粘贴时串行，张伟的金额填进了李娜的单子 | 业主投诉，你得挨家道歉 |
| 第 187 户漏了 | 月底对账对不上，从头再查一遍 |
| 下个月还要再来一遍 | 10 小时 × 12 个月 = 120 小时/年 |

用这一课的程序：**12 户 0.43 秒，300 户 15 分钟**（后面数学小灶给你算清楚这个 15 分钟怎么来的）。

省下来的不是时间，是**不出错**。

---

## 2. 词表先行（英语弱的先看这页，看懂再往下）

这一课的英文词比前几课多，先把它们混个脸熟。不用背，见到能认出来就行。

| 英文 | 读法 | 大白话 |
|---|---|---|
| document | 大Q门特 /ˈdɒkjumənt/ | 文档。`Document()` 就是"新建一份 Word" |
| paragraph | 派若格拉夫 /ˈpærəɡræf/ | 段落。Word 里你按一次回车产生的那一块 |
| run | 让 /rʌn/ | 一小段"格式相同的文字"。这是本课最关键的一个词 |
| template | 坦普雷特 /ˈtempleɪt/ | 模板。印好的空白表格，只等填字 |
| placeholder | 普雷斯厚德 /ˈpleɪshəʊldə/ | 占位符。就是 `{{姓名}}` 这种"先占个位，回头替换"的记号 |
| replace | 瑞普雷斯 /rɪˈpleɪs/ | 替换。把 A 换成 B |
| style | 斯代尔 /staɪl/ | 样式。Word 里"标题 1""表格网格"那一套预设 |
| section | 塞克申 /ˈsekʃn/ | 节。管页面大小、页边距的那一层 |
| margin | 马金 /ˈmɑːdʒɪn/ | 页边距。纸边上留的白 |
| attachment | 阿泰奇门特 /əˈtætʃmənt/ | 附件。挂在邮件上的文件 |
| subject | 萨布杰克特 /ˈsʌbdʒɪkt/ | 主题。邮件标题 |
| recipient | 瑞西皮恩特 /rɪˈsɪpiənt/ | 收件人 |
| smtp | S-M-T-P | 发邮件的"邮局协议"。`smtp.139.com` 就是 139 的邮局地址 |
| MIME | 迈姆 /maɪm/ | 邮件内容的标准格式。带附件的邮件必须用它 |
| base64 | 贝斯六十四 | 把二进制变成纯文字的一套编码。附件就靠它塞进邮件 |
| Header | 海德 /ˈhedə/ | 邮件头。主题、发件人这些"信封上的字" |

三个组合词，读一遍就懂：

- `add_paragraph` = add（加）+ paragraph（段落）= 加一段
- `add_heading` = add + heading（标题）= 加个标题
- `add_table` = add + table（表格）= 加张表

---

## 3. 三个新概念，先用生活话讲清

### 3.1 模板 + 占位符 = 填空题

小学考试的卷子长这样：

> 姓名：______　　班级：______　　得分：______

卷子是**印好的**（模板），横线是**空的**（占位符），你拿笔填上自己的名字（替换）。

程序干的事一模一样：

- Word 模板里写 `尊敬的 {{姓名}} 业主：`
- 程序把 `{{姓名}}` 这四个字（加两个花括号）换成 `张伟`
- 结果就是 `尊敬的 张伟 业主：`

**为什么用 `{{ }}` 而不用 `____`？** 因为下划线在正文里太常见，程序分不清哪个是占位符、哪个是普通横线。双花括号在中文文档里几乎不可能自然出现，安全。

### 3.2 .docx 其实是个 zip 压缩包

第 14 课说过 .xlsx 是 zip 包，.docx 一样。

你把 `通知单模板.docx` 的后缀改成 `.zip`，双击打开，会看到一堆文件夹：`word/document.xml`、`word/styles.xml`……

正文就在 `document.xml` 里，长这样（简化过）：

```xml
<w:p>
  <w:r><w:t>尊敬的 </w:t></w:r>
  <w:r><w:rPr><w:b/></w:rPr><w:t>张伟</w:t></w:r>
  <w:r><w:t> 业主：</w:t></w:r>
</w:p>
```

`<w:p>` 是段落，`<w:r>` 就是 **run**。

**一句话记住：一个 `<w:r>` 里的文字，格式一定相同；格式一变，Word 就另起一个 `<w:r>`。**

这就解释了本课最大的坑：`{{姓名}}` 明明是 6 个字符，为什么程序替换不掉？因为它被切成了两个 run：`{{姓` 和 `名}}`。你在第一个 run 里找不到完整的 `{{姓名}}`。

### 3.3 一封带附件的邮件，是个三层套娃

```
第一层 mixed（混合信封）
├── 第二层 alternative（正文的两种版本）
│   ├── 纯文本版（老客户端兜底）
│   └── HTML 版（好看的排版）
└── 附件（Word 文件）
```

`mixed` 的意思是"我这里面混着正文和附件"。`alternative` 的意思是"同一份正文我有几种版本，你挑一个能显示的"。

少一层会怎样？只写 `mixed` 不写 `alternative`，很多邮箱会把你的 HTML 当纯文本显示，满屏 `<div>`；只写 `alternative` 不写 `mixed`，附件根本挂不上去。

---

## 4. 实战案例：阳光花园 12 户物业费催缴

### 4.1 输入长什么样

`通知单/业主名单.xlsx`，12 行，8 列：

| 房号 | 姓名 | 电话 | 邮箱 | 面积 | 单价 | 欠费月数 | 应缴金额 |
|---|---|---|---|---|---|---|---|
| 1-101 | 张伟 | 13800001111 | zhangwei@example.com | 89.5 | 2.5 | 3 | 671.25 |
| 1-102 | 李娜 | 13900003333 | lina@example.com | 76.2 | 2.5 | 1 | 190.50 |
| 2-201 | 赵磊 | 13300004444 | zhaolei@example.com | 120.6 | 2.8 | 12 | 4052.16 |
| … | … | … | … | … | … | … | … |

应缴金额 = 面积 × 单价 × 欠费月数。张伟那行：89.5 × 2.5 = 223.75（每月），× 3 个月 = **671.25**。

### 4.2 输出长什么样

- `通知单/输出/通知单_1-101_张伟.docx` …… 一共 12 份
- 12 封邮件，每封挂着自己那份 Word
- `通知单/notice_log.json`：谁成功、谁失败、附件多大

### 4.3 八个零件，各管一段

| 零件 | 文件 | 干什么 | 关键知识 |
|---|---|---|---|
| 1 | `day15_make_roster.py` | 造 12 户台账 | openpyxl（第 14 课） |
| 2 | `day15_docx_basic.py` | 摸清 docx 八件套 | 段落 / run / 表格 / 页面 |
| 3 | `day15_make_template.py` | 造带占位符的模板 | 占位符设计 |
| 4 | `day15_fill_docx.py` | 一人一份填好 | **run 拆分坑（本课第一大坑）** |
| 5 | `day15_mail_demo.py` | 发一封带附件的邮件 | smtplib + email |
| 6 | `day15_notice_all.py` | 12 户一条龙 | 主流程 + 干跑 + [日志](/py-tech-stack/33/) |
| 7 | `day15_check.py` | 回读自检 | 逐项核对 |
| 8 | `day15_errors.py` | 五个报错现场 | 报错排查 |

先装库（只需一次）：

```
python -m pip install python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

本机实测：`python-docx` **已经装好了（版本 1.2.0）**，所以上面这条命令会显示 `Requirement already satisfied`，不用重装。

> ⚠ 注意包名：装的是 `python-docx`（中间有横线），代码里 `import` 的是 `docx`（没有横线）。这两个名字不一样，是官方故意这么起的，别写成 `pip install docx`——那是另一个早就废弃的包。

---

## 5. 零件 1：先造一份台账

这段是第 14 课知识的复用，扫一眼即可，重点看最后三行输出。

```python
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
```

**真实输出：**

```
已生成：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\通知单\业主名单.xlsx
户数 12 户，应缴合计 14400.15 元
平均每户 1200.01 元
```

12 户合计 14400.15 元，平均 1200.01 元。这两个数字后面数学小灶要用。

---

## 6. 零件 2：docx 八件套速通

这是本课的"语法课"。**不要跳过**——Word 的坑全藏在这八段里。

```python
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
```

**真实输出：**

```
已生成：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\通知单\docx八件套.docx
段落数：10
表格数：1
表格尺寸：3 行 × 3 列
第 1 段内容：这是第一段话，用 add_paragraph 写进来的。
含【加粗】的段落在第 5 段
  该段 run 个数：3
  该段整体文字：【加粗】【红色】【普通】
  第 1 个 run 的文字：【加粗】
  第 1 个 run 加粗？True
  第 2 个 run 颜色：C00000
页面左边距：3.0 厘米
文件大小：37283 字节
```

### 6.1 段落 vs run：这是本课的地基

看输出里这三行：

```
含【加粗】的段落在第 5 段
  该段 run 个数：3
  该段整体文字：【加粗】【红色】【普通】
```

同一个段落，三种格式，所以有 **3 个 run**。

关系是这样的：

```
段落 paragraph（一段话）
 ├── run 1：文字"【加粗】" + 格式（加粗、14 磅）
 ├── run 2：文字"【红色】" + 格式（红色）
 └── run 3：文字"【普通】" + 格式（默认）
```

**规矩：格式跟着 run 走，不跟着段落走。**

所以：

- `p.text` 读到的是**所有 run 拼起来**的文字 → `【加粗】【红色】【普通】`
- `p.text = "新文字"` 写进去会**把 3 个 run 合成 1 个**，格式全丢 ← 这是本课第二大坑
- 想让一段里"有的字加粗有的字不加粗"，必须分成多个 run

### 6.2 序号不可靠，按内容找

我在脚本里一开始写的是 `doc2.paragraphs[2]`，结果打印出"二级标题"——因为 `add_heading` 也会占一个段落位。

所以正确的自检写法是**按内容找**：

```python
target = None
for i, para in enumerate(doc2.paragraphs):
    if "【加粗】" in para.text:
        target = (i, para)
        break
```

这条经验适用于所有"读回来核对"的场景：**别假设第几段是什么，用文字去认。**

### 6.3 中文字体要设两次（第一个隐藏坑）

```python
r4.font.name = "微软雅黑"                                  # 只管英文和数字
r4._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")     # 只管中文
```

为什么？因为 Word 的字体设置里，西文和东亚文字是**两个独立字段**。`font.name` 只改西文那个，中文还是默认的宋体。

结果就是：你设了微软雅黑，打开一看——**英文变雅黑了，中文还是宋体**。这个现象有个专名叫"字体设置不生效"，实际原因是"你只设了一半"。

`qn("w:eastAsia")` 这行看着吓人，其实是固定写法，照抄即可。`qn` = qualified name（带前缀的完整名字），告诉 python-docx"我要改的是 `w:eastAsia` 这个属性"。

### 6.4 表格：`table.style` 写错会 KeyError

```python
table.style = "Table Grid"      # 对
table.style = "表格网格"         # 错 → KeyError
```

样式名是 Word 内部的**英文标识**，跟你在界面上看到的中文名（"网格型"）不是一回事。常用就三个：

| 样式名 | 效果 |
|---|---|
| `Table Grid` | 带边框（最常用） |
| `Light Grid Accent 1` | 淡蓝色条纹 |
| `Table List` | 只有横线 |

### 6.5 页面与分页

```python
sec = doc.sections[0]
sec.left_margin = Cm(3.0)
```

`sections` 是"节"的列表。普通文档只有一节（`[0]`）。什么时候会有多节？——当你需要"前两页横排、后三页竖排"的时候，Word 会在中间插一个分节符。

`Cm(3.0)` 是"3 厘米"。长度单位有四个：`Cm`（厘米）、`Mm`（毫米）、`Inches`（英寸）、`Pt`（磅，1 磅 ≈ 0.35 毫米）。

`doc.add_page_break()` 插分页符。注意它会在文档里留下一个空段落——这就是为什么段落数比你数的多。

---

## 7. 零件 3：造一份带占位符的模板

```python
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
```

**真实输出：**

```
已生成：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\通知单\通知单模板.docx
段落数：7，表格数：1
占位符共 13 种：公摊、单价、发函日期、合计、姓名、客服电话、截止日、房号、欠费月数、物业名称、编号、金额、面积
称呼段的 run 数：3
称呼段第 2 个 run 的文字：'{{姓名}}'
文件大小：37547 字节
```

### 7.1 我在模板里故意埋了一个雷

看代码里这一段：

```python
body.add_run("…应缴金额合计人民币 ")
body.add_run("{{金")          # ← 故意拆开
body.add_run("额}}")
body.add_run(" 元。请于 {{截止日}} 前完成缴纳。")
```

`{{金额}}` 被拆成了 `{{金` + `额}}` 两个 run。

这不是我瞎编的。你在 Word 里手打 `{{金额}}`，只要中途切过一次输入法、或者 Word 自动跑了一次拼写检查，它就会把这一串切成好几个 run。**这是真实存在的现象，也是新手最抓狂的那种"代码明明写对了却没生效"。**

### 7.2 占位符设计的三条规矩

| 规矩 | 原因 |
|---|---|
| 用 `{{ }}`，不用 `____` 或 `[]` | 下划线和方括号在正文里太常见 |
| 名字用中文全称：`{{房号}}` 不是 `{{room}}` | 台账里就叫"房号"，替换时不用再做一层翻译 |
| **一个占位符不要跨 run** | 跨了就替换不掉（零件 4 会看到现场） |

第三条其实你不用手动保证——但你要知道它会发生，并且知道怎么修。

---

## 8. 零件 4：替换占位符——本课第一大坑

```python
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
```

**真实输出（这段请逐行读，它是本课的核心）：**

```
============================================================
【做法 A】逐个 run 替换
  替换命中 14 处
  残留未替换的段落 1 个：
    经核对，您名下 1-101 室（建筑面积 89.5 平方米）自入住以来累计欠缴物业费 3 个月，应缴金额合计人民币 {{...
  正文段现在长这样：经核对，您名下 1-101 室（建筑面积 89.5 平方米）自入住以来累计欠缴物业费 3 个月，应缴金额合计人民币 {{金额}} 元。请于 2026 年 12 ...
  但称呼段的姓名加粗保住了：True（逐 run 改的好处）
============================================================
【做法 B】整段文字重写
  替换命中 15 处，残留 0 个
  称呼段文字：尊敬的 张伟 业主：
  称呼段 run 数：1（原来是 3，现在被压成 1）
  姓名还加粗吗？None（原模板里 {姓名} 是加粗的）
============================================================
【做法 C】并 run 再替换（正确）
  替换命中 15 处，残留 0 个
  称呼段文字：尊敬的 张伟 业主：
  称呼段 run 数：3（文字只剩 1 个 run 有，其余被清空）
  姓名还加粗吗？None（整段沿用第 1 个 run「尊敬的 」的格式，所以加粗丢了）
  → 结论：做法 C 保证「不漏」，格式则统一成第一个 run 的；
     想让姓名单独加粗，要靠模板设计：让占位符独占一段或独占一个 run。
============================================================
【正式生成】前 2 户
  通知单_1-101_张伟.docx  替换 15 处  37542 字节
  通知单_1-102_李娜.docx  替换 15 处  37538 字节
============================================================
【回读自检】
  通知单_1-101_张伟.docx: 残留占位符 0 个 ✅
  通知单_1-102_李娜.docx: 残留占位符 0 个 ✅
```

### 8.1 做法 A 为什么漏了 1 处

模板里一共 15 个占位符，做法 A 只换掉 14 个。

漏的就是 `{{金额}}`——它被拆成 `{{金` 和 `额}}`，**任何一个 run 里都没有完整的 `{{金额}}`**，所以 `if "{{金额}}" in r.text` 永远为假。

这就是"代码没报错、结果错一半"的典型。程序不会告诉你它漏了，**只有回读或者肉眼看才能发现**。

做法 A 唯一的优点是：它保住了格式（`姓名还加粗吗？True`）。

### 8.2 做法 B 为什么不能要

`p.text = 新文字` 这一行，python-docx 内部干的事是：**删掉所有 run，新建一个 run，把新文字塞进去**。

所以文字对了（15 处全中，残留 0），但：

- run 从 3 个变成 1 个
- 加粗没了（`None`）
- 字号、颜色、下划线，全没了

比喻：你想在作业本上改一个错字，做法 B 是"把整页撕了重新抄一遍"——字对了，但你原来画的红勾也没了。

### 8.3 做法 C 是标准答案（但要理解它的代价）

```python
def replace_in_paragraph(p, mapping):
    if not p.runs:
        return 0
    full = "".join(r.text for r in p.runs)   # ① 拼成完整一句
    new = full
    for k, v in mapping.items():
        new = new.replace("{{" + k + "}}", str(v))   # ② 在完整句子上替换
    p.runs[0].text = new                     # ③ 结果写回第 1 个 run
    for r in p.runs[1:]:
        r.text = ""                          # ④ 其余清空
    return 1
```

四步，一步都不能少：

1. **拼**：`"".join(...)` 把被切开的 `{{金` + `额}}` 复原成 `{{金额}}`。这一步是整段代码的灵魂。
2. **换**：在复原后的完整句子上做替换。
3. **写回**：结果全塞进第一个 run。
4. **清空**：其余 run 的文字清掉（run 对象还在，只是没字了）。

**代价**：整段格式统一成"第一个 run"的格式。所以输出里 `姓名还加粗吗？None`——因为第一个 run 是"尊敬的 "，它本来就不加粗。

### 8.4 那"姓名要加粗"怎么办？

代码硬拼很麻烦。**正确解法是改模板，不是改代码。**

三个思路，从简到繁：

| 思路 | 做法 | 适用 |
|---|---|---|
| ① 一段一格式 | 接受整段同格式，姓名不加粗 | 通知单、公文，99% 够用 |
| ② 占位符独占一段 | 姓名单独一行，整段加粗 | 信封、证书 |
| ③ 精确替换单个 run | 只在含完整占位符的那个 run 里换 | 段内混排，但要求占位符不跨 run |

记住这句话：**排版问题优先在模板里解决，别在代码里硬刚。** 模板是你的地盘，代码只是搬运工。

---

## 9. 零件 5：发一封带附件的邮件

```python
# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 5：用 Python 发一封带附件的邮件
--------------------------------------------------
本脚本默认「干跑」：只把邮件组装出来、打印体积，不真发。
  想看组装出来的邮件源码：  python day15_mail_demo.py
  只测账号能不能登录：      python day15_mail_demo.py --login
  真的发出去：              python day15_mail_demo.py --send
⚠ 上课时请不要加 --send，避免给学员邮箱灌测试信。
"""
import os
import sys
import ssl
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.header import Header
from email.utils import formataddr, formatdate, make_msgid

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
OUTDIR = os.path.join(WORK, "输出")

# ---------- 账号信息（真实项目里绝不能写死在代码里） ----------
SMTP_HOST = "smtp.139.com"
SMTP_PORT = 465            # 465 = SSL 加密端口；587 是 STARTTLS
USER = "13587678633@139.com"
# 139 邮箱要用「授权码」不是登录密码：设置 → 账户 → 开启 SMTP → 生成授权码
PWD = "40256d457906218a5600"
TO = "13587678633@139.com"

SUBJECT = "【测试】物业费缴纳通知单 - 1-101 张伟"
BODY_HTML = """
<div style="font-family:微软雅黑,Arial;font-size:14px;line-height:1.8">
  <p>张伟 业主您好：</p>
  <p>您名下 <b>1-101</b> 室应缴物业费 <b style="color:#c00000">801.00</b> 元，
     请于 2026 年 12 月 31 日前缴纳。</p>
  <p>通知单原件见附件。</p>
</div>
"""

# ============================================================
# 1. 组装邮件：三层结构
# ============================================================
# 第一层 mixed：能装"正文 + 附件"的混合信封
msg = MIMEMultipart("mixed")
msg["From"] = formataddr((str(Header("阳光花园物业", "utf-8")), USER))
msg["To"] = TO
msg["Subject"] = Header(SUBJECT, "utf-8")      # 中文主题必须过 Header 编码，否则乱码
msg["Date"] = formatdate(localtime=True)
msgid = make_msgid(domain="139.com")           # 给这封信一个全球唯一编号
msg["Message-ID"] = msgid

# 第二层 alternative：同一封正文的两种版本（纯文本兜底 + HTML 好看版）
alt = MIMEMultipart("alternative")
alt.attach(MIMEText("张伟业主您好，您应缴物业费 801.00 元，详见附件。", "plain", "utf-8"))
alt.attach(MIMEText(BODY_HTML, "html", "utf-8"))
msg.attach(alt)                                 # 把第二层塞进第一层

# ============================================================
# 2. 挂附件（Word 通知单）
# ============================================================
docx_name = "通知单_1-101_张伟.docx"
docx_path = os.path.join(OUTDIR, docx_name)

if os.path.exists(docx_path):
    with open(docx_path, "rb") as f:            # 附件必须用 "rb" 二进制读
        raw = f.read()
    part = MIMEApplication(raw)                 # 二进制内容用 MIMEApplication
    part.add_header("Content-Disposition", "attachment",
                    filename=("utf-8", "", docx_name))   # 中文文件名要标 utf-8
    msg.attach(part)
    print(f"已挂附件：{docx_name}")
else:
    raw = b""
    print(f"⚠ 没找到 {docx_path}，先跑 day15_fill_docx.py")

# ============================================================
# 3. 体积账（数学小灶）
# ============================================================
raw_text = msg.as_string()
raw_bytes = len(raw_text.encode("utf-8"))
print("-" * 56)
print(f"附件原始大小：{len(raw):>7} 字节")
print(f"编码后整封邮件：{raw_bytes:>7} 字节")
print(f"膨胀倍数：{raw_bytes / max(len(raw), 1):.2f} 倍")
print(f"换算成 KB：{raw_bytes / 1024:.1f} KB")

# ============================================================
# 4. 干跑：打印邮件源码的头部，让你看见邮件长什么样
# ============================================================
if "--send" not in sys.argv and "--login" not in sys.argv:
    print("-" * 56)
    print("【干跑模式】以下是邮件源码前 22 行：")
    for line in raw_text.splitlines()[:22]:
        print("  " + line[:100])
    print("-" * 56)
    print("邮件已组装完成，未发送。")
    print("加 --login 只测登录；加 --send 才真的发。")
    sys.exit(0)

# ============================================================
# 5. 连服务器：登录 → （可选）发送 → 退出
# ============================================================
print("-" * 56)
print(f"连接 {SMTP_HOST}:{SMTP_PORT} ...")
server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=60,
                          context=ssl.create_default_context())
server.login(USER, PWD)                 # 账号或授权码错 → SMTPAuthenticationError
print("登录成功")

if "--login" in sys.argv:
    code, resp = server.noop()          # NOOP = 敲一下门，看对方还在不在
    print(f"NOOP 返回：{code} {resp.decode(errors='ignore')}")
    server.quit()
    print("已断开。本次只验证了账号可用，没有发信。")
    sys.exit(0)

refused = server.sendmail(USER, [TO], raw_text)   # 返回"被拒绝的收件人"字典
server.quit()
print(f"发送完成，被拒绝的收件人：{refused}")
print(f"messageId: {msgid}")
```

**真实输出（干跑模式）：**

```
已挂附件：通知单_1-101_张伟.docx
--------------------------------------------------------
附件原始大小：  37542 字节
编码后整封邮件：  52317 字节
膨胀倍数：1.39 倍
换算成 KB：51.1 KB
--------------------------------------------------------
【干跑模式】以下是邮件源码前 22 行：
  Content-Type: multipart/mixed; boundary="===============2911426629467104745=="
  MIME-Version: 1.0
  From: =?utf-8?b?6Ziz5YWJ6Iqx5Zut54mp5Lia?= <13587678633@139.com>
  To: 13587678633@139.com
  Subject: =?utf-8?b?44CQ5rWL6K+V44CR54mp5Lia6LS557y057qz6YCa55+l5Y2VIC0gMS0xMDEg5byg5Lyf?=
  Date: Wed, 09 Dec 2026 20:06:53 +0800
  Message-ID: <179681801335.3872.8859209771190202489@139.com>

  --===============2911426629467104745==
  Content-Type: multipart/alternative; boundary="===============0993150848649335853=="
  MIME-Version: 1.0

  --===============0993150848649335853==
  Content-Type: text/plain; charset="utf-8"
  MIME-Version: 1.0
  Content-Transfer-Encoding: base64

  5byg5Lyf5Lia5Li75oKo5aW977yM5oKo5bqU57y054mp5Lia6LS5IDgwMS4wMCDlhYPvvIzor6bo
  p4HpmYTku7bjgII=

  --===============0993150848649335853==
  Content-Type: text/html; charset="utf-8"
--------------------------------------------------------
邮件已组装完成，未发送。
加 --login 只测登录；加 --send 才真的发。
```

**登录测试（`--login`，只敲门不送信）：**

```
连接 smtp.139.com:465 ...
登录成功
NOOP 返回：250 ok
已断开。本次只验证了账号可用，没有发信。
```

### 9.1 那串乱码 `=?utf-8?b?…?=` 是什么

`Subject: =?utf-8?b?44CQ5rWL6K+V…?=` 看着像乱码，其实是**邮件协议不允许主题里直接放非 ASCII 字符**，所以中文必须先编码。

拆开看：

| 部分 | 含义 |
|---|---|
| `=?` … `?=` | 编码块的起止标记 |
| `utf-8` | 用什么字符集 |
| `b` | 用 base64 编码（`b`=base64，`q`=quoted-[print](/py-tech-stack/01/)able） |
| `44CQ5rWL…` | 编码后的内容 |

`Header(SUBJECT, "utf-8")` 这一行就在干这事。**中文主题忘了它，收件人看到的就是乱码或者"无主题"。**

### 9.2 三层套娃，对应三行代码

```python
msg = MIMEMultipart("mixed")        # 第一层：正文 + 附件
alt = MIMEMultipart("alternative")  # 第二层：正文的多种版本
msg.attach(alt)                     # 把第二层装进第一层
msg.attach(part)                    # 把附件也装进第一层
```

### 9.3 附件的两个必须

```python
with open(docx_path, "rb") as f:    # ① 必须 "rb"，二进制读
    raw = f.read()
part = MIMEApplication(raw)         # ② 二进制内容用 MIMEApplication
part.add_header("Content-Disposition", "attachment",
                filename=("utf-8", "", docx_name))   # ③ 中文文件名要标 utf-8
```

`filename=("utf-8", "", docx_name)` 这个三元组是 Python 的标准写法：`(字符集, 语言, 文件名)`。中间那个空字符串表示"不指定语言"。少写这层，中文文件名到了对方邮箱会变成 `???.docx`。

### 9.4 授权码不是密码（第二个必踩的坑）

139 邮箱（以及 QQ、163）的 SMTP 登录**不用你的登录密码**，要用单独生成的"授权码"。

获取路径（139 邮箱）：`设置` → `账户与安全` → `开启 SMTP 服务` → 生成授权码（一串 16~20 位的字母数字）。

用登录密码去登录，会得到：

```
smtplib.SMTPAuthenticationError: (535, b'Error: authentication failed')
```

看到 535，第一反应就是"我用的是密码不是授权码"。

### 9.5 干跑是这一课的安全带

脚本里这三行是本课最该抄走的习惯：

```python
if "--send" not in sys.argv and "--login" not in sys.argv:
    print("【干跑模式】…未发送。")
    sys.exit(0)
```

**默认不发，加参数才发。** 批量发邮件是不可逆操作（发出去收不回来），必须让人亲手给一次口令。这就是第 13 课 `--go` 的同一套思路。

---

## 10. 零件 6：主程序，12 户一条龙

```python
# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 6（主程序）：12 户通知单，一次生成 + 一次排队发信
--------------------------------------------------
整条流水线：
  Excel 台账  →  逐户填模板  →  每户一份 Word  →  每户一封带附件邮件  →  发送 + 日志

安全设计（第 12/13 课的老规矩，一条不少）：
  · 默认干跑：只生成 Word、只组装邮件、只打印计划表，一封都不发
  · --send  才真发；--limit N 只发前 N 户（先小批量试水）
  · 每封之间 sleep，避免触发"每分钟发信超限"
  · 全程写 notice_log.json，谁成功谁失败一目了然
  · 单户失败不影响其他户（try/except 包住每一户）
"""
import os
import sys
import json
import time
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.header import Header
from email.utils import formataddr, formatdate, make_msgid

from docx import Document
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
TPL = os.path.join(WORK, "通知单模板.docx")
XLSX = os.path.join(WORK, "业主名单.xlsx")
OUTDIR = os.path.join(WORK, "输出")
LOG = os.path.join(WORK, "notice_log.json")

SMTP_HOST, SMTP_PORT = "smtp.139.com", 465
USER = "13587678633@139.com"
PWD = "40256d457906218a5600"

# 物业方固定信息（一改全改，不散落在代码各处）
COMPANY = {
    "物业名称": "阳光花园物业服务中心",
    "发函日期": "2026 年 12 月 9 日",
    "截止日": "2026 年 12 月 31 日",
    "客服电话": "0571-8888 6666",
    "公摊": 120.00,
}
SLEEP_BETWEEN = 3        # 每封间隔秒数


def pad(text, width, align="left"):
    """
    中文对齐专用：一个汉字在屏幕上占 2 格，一个字母占 1 格。
    直接 f"{'姓名':<7}" 会因为"算 1 格"而错位，所以自己数宽度。
    """
    text = str(text)
    w = sum(2 if ord(ch) > 127 else 1 for ch in text)   # 累计"屏幕宽度"
    space = " " * max(0, width - w)
    return space + text if align == "right" else text + space


# ============================================================
# 一、读台账
# ============================================================
def load_roster(path):
    wb = load_workbook(path, read_only=True)
    ws = wb.active
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        rows.append({
            "房号": r[0], "姓名": r[1], "电话": r[2], "邮箱": r[3],
            "面积": r[4], "单价": r[5], "欠费月数": r[6], "金额": r[7],
        })
    wb.close()
    return rows


# ============================================================
# 二、替换占位符（做法 C，第 15 课零件 4 的成果直接搬来用）
# ============================================================
def replace_in_paragraph(p, mapping):
    if not p.runs:
        return 0
    full = "".join(r.text for r in p.runs)
    if "{{" not in full:
        return 0
    new = full
    for k, v in mapping.items():
        new = new.replace("{{" + k + "}}", str(v))
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ""
    return 1


def fill_doc(tpl, out, mapping):
    doc = Document(tpl)
    for p in doc.paragraphs:
        replace_in_paragraph(p, mapping)
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_paragraph(p, mapping)
    doc.save(out)
    return out


# ============================================================
# 三、给一户算好"要填什么"
# ============================================================
def build_mapping(person, seq):
    return {
        "编号": f"WY-2026-{seq:04d}",
        "姓名": person["姓名"],
        "房号": person["房号"],
        "面积": f'{person["面积"]:.1f}',
        "单价": f'{person["单价"]:.2f}',
        "欠费月数": person["欠费月数"],
        "金额": f'{person["金额"]:.2f}',
        "合计": f'{person["金额"] + COMPANY["公摊"]:.2f}',
        "公摊": f'{COMPANY["公摊"]:.2f}',
        **{k: COMPANY[k] for k in ("物业名称", "发函日期", "截止日", "客服电话")},
    }


# ============================================================
# 四、组装一封邮件（不发送，只交回对象和体积）
# ============================================================
def build_mail(person, docx_path):
    m = build_mapping(person, 0)  # 仅用于取金额
    subject = f"物业费缴纳通知单 - {person['房号']} {person['姓名']}"

    html = f"""
    <div style="font-family:微软雅黑,Arial;font-size:14px;line-height:1.9;color:#222">
      <p>{person['姓名']} 业主您好：</p>
      <p>您名下 <b>{person['房号']}</b> 室，累计欠缴物业费
         <b>{person['欠费月数']}</b> 个月，应缴金额
         <b style="color:#c00000">{person['金额']:.2f} 元</b>。</p>
      <p>请于 {COMPANY['截止日']} 前完成缴纳。通知单原件见附件。</p>
      <p style="color:#888;font-size:12px">{COMPANY['物业名称']}　{COMPANY['客服电话']}</p>
    </div>
    """

    msg = MIMEMultipart("mixed")
    msg["From"] = formataddr((str(Header(COMPANY["物业名称"], "utf-8")), USER))
    msg["To"] = person["邮箱"]
    msg["Subject"] = Header(subject, "utf-8")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="139.com")

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(
        f"{person['姓名']}业主您好，您应缴物业费 {person['金额']:.2f} 元，详见附件。",
        "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))
    msg.attach(alt)

    with open(docx_path, "rb") as f:
        raw = f.read()
    part = MIMEApplication(raw)
    part.add_header("Content-Disposition", "attachment",
                    filename=("utf-8", "", os.path.basename(docx_path)))
    msg.attach(part)

    text = msg.as_string()
    return msg, text, len(raw), len(text.encode("utf-8"))


# ============================================================
# 五、主流程
# ============================================================
def main():
    do_send = "--send" in sys.argv
    limit = 999
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    os.makedirs(OUTDIR, exist_ok=True)

    # 5.1 前置检查：模板和台账在不在
    for path in (TPL, XLSX):
        if not os.path.exists(path):
            print(f"❌ 缺少文件：{path}")
            print("   先跑 day15_make_roster.py 和 day15_make_template.py")
            return

    people = load_roster(XLSX)
    print(f"台账读入 {len(people)} 户，模板 {os.path.getsize(TPL)} 字节")
    print("=" * 74)

    # 5.2 逐户生成 Word + 组装邮件
    jobs = []
    t0 = time.time()
    for i, person in enumerate(people, start=1):
        mapping = build_mapping(person, i)
        out = os.path.join(OUTDIR, f"通知单_{person['房号']}_{person['姓名']}.docx")
        fill_doc(TPL, out, mapping)
        msg, text, raw_size, mail_size = build_mail(person, out)
        jobs.append({"seq": i, "person": person, "docx": out,
                     "mail": text, "raw": raw_size, "size": mail_size})
    cost = time.time() - t0

    # 5.3 打印计划表（干跑时这就是"预览"）
    print(pad("序号", 6) + pad("房号", 10) + pad("姓名", 8) +
          pad("邮箱", 28) + pad("附件", 10, "right") + pad("整封", 10, "right"))
    print("-" * 74)
    for j in jobs:
        p = j["person"]
        print(pad(j["seq"], 6) + pad(p["房号"], 10) + pad(p["姓名"], 8) +
              pad(p["邮箱"], 28) +
              pad(f'{j["raw"] / 1024:.1f}K', 10, "right") +
              pad(f'{j["size"] / 1024:.1f}K', 10, "right"))
    print("-" * 74)
    total_mail = sum(j["size"] for j in jobs)
    print(f"共 {len(jobs)} 封，合计 {total_mail / 1024:.1f} KB，"
          f"平均每封 {total_mail / len(jobs) / 1024:.1f} KB")
    print(f"生成 Word + 组装邮件耗时 {cost:.2f} 秒，平均每户 {cost / len(jobs) * 1000:.0f} 毫秒")

    # 5.4 干跑到此为止
    if not do_send:
        print("=" * 74)
        print("【干跑】12 份 Word 已生成到 通知单/输出/，12 封邮件已组装但未发送。")
        print("        确认无误后加 --send 真发；想先试水用 --send --limit 2")
        write_log(jobs, sent=[], mode="dry-run")
        return

    # 5.5 真发（每户独立 try，一封失败不影响后面的）
    print("=" * 74)
    print(f"开始发送（每封间隔 {SLEEP_BETWEEN} 秒）...")
    sent, failed = [], []
    server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=60,
                              context=ssl.create_default_context())
    server.login(USER, PWD)

    for idx, j in enumerate(jobs[:limit], start=1):
        p = j["person"]
        try:
            refused = server.sendmail(USER, [p["邮箱"]], j["mail"])
            if refused:
                failed.append({"姓名": p["姓名"], "邮箱": p["邮箱"],
                               "原因": f"被拒收：{refused}"})
                print(f"  [{idx}/{limit}] {p['姓名']} ❌ 被拒收 {refused}")
            else:
                sent.append({"姓名": p["姓名"], "邮箱": p["邮箱"], "KB": round(j["size"] / 1024, 1)})
                print(f"  [{idx}/{limit}] {p['姓名']} ✅ 已送达 {j['size'] / 1024:.1f} KB")
        except Exception as e:                       # 单户出错，记下来继续下一户
            failed.append({"姓名": p["姓名"], "邮箱": p["邮箱"], "原因": f"{type(e).__name__}: {e}"})
            print(f"  [{idx}/{limit}] {p['姓名']} ❌ {type(e).__name__}: {e}")
        if idx < limit:
            time.sleep(SLEEP_BETWEEN)

    server.quit()

    print("-" * 74)
    print(f"发送结束：成功 {len(sent)} 封，失败 {len(failed)} 封")
    for f in failed:
        print(f"  失败：{f['姓名']}（{f['邮箱']}）→ {f['原因']}")
    write_log(jobs, sent, mode="send", failed=failed)


def write_log(jobs, sent, mode, failed=None):
    data = {
        "时间": time.strftime("%Y-%m-%d %H:%M:%S"),
        "模式": mode,
        "户数": len(jobs),
        "成功": len(sent),
        "失败": failed or [],
        "明细": [{"房号": j["person"]["房号"], "姓名": j["person"]["姓名"],
                  "邮箱": j["person"]["邮箱"], "附件字节": j["raw"],
                  "邮件字节": j["size"],
                  "文件": os.path.basename(j["docx"])} for j in jobs],
    }
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"日志已写入：{LOG}")


if __name__ == "__main__":
    main()
```

**真实输出（干跑）：**

```
台账读入 12 户，模板 37547 字节
==========================================================================
序号  房号      姓名    邮箱                              附件      整封
--------------------------------------------------------------------------
1     1-101     张伟    zhangwei@example.com             36.7K     51.3K
2     1-102     李娜    lina@example.com                 36.7K     51.3K
3     1-201     王强    wangqiang@example.com            36.7K     51.3K
4     1-202     刘敏    liumin@example.com               36.7K     51.3K
5     2-101     陈杰    chenjie@example.com              36.7K     51.3K
6     2-102     杨柳    yangliu@example.com              36.7K     51.3K
7     2-201     赵磊    zhaolei@example.com              36.7K     51.3K
8     2-202     孙丽    sunli@example.com                36.7K     51.3K
9     3-101     周杰    zhoujie@example.com              36.7K     51.3K
10    3-102     吴芳    wufang@example.com               36.7K     51.3K
11    3-201     郑浩    zhenghao@example.com             36.7K     51.3K
12    3-202     冯雪    fengxue@example.com              36.7K     51.3K
--------------------------------------------------------------------------
共 12 封，合计 616.1 KB，平均每封 51.3 KB
生成 Word + 组装邮件耗时 0.43 秒，平均每户 36 毫秒
==========================================================================
【干跑】12 份 Word 已生成到 通知单/输出/，12 封邮件已组装但未发送。
        确认无误后加 --send 真发；想先试水用 --send --limit 2
日志已写入：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\通知单\notice_log.json
```

### 10.1 三个设计点，比语法值钱

**① 先把所有活干完，再统一发送**

代码分两段：先 `for` [循环](/py-tech-stack/02-for/)生成 12 份 Word + 组装 12 封邮件（0.43 秒），全部成功后才进入发送段。

为什么？**因为发送是不可逆的。** 如果边生成边发送，生成到第 7 户时模板报错了，前 6 封已经发出去了，你既没法撤回，也没法确认剩下 6 户要不要补发。

"先算完，再动手"——第 12 课 `build_plan` + `do_rename` 的同一套骨架。

**② 每一户单独 try，一封失败不拖累全批**

```python
for idx, j in enumerate(jobs[:limit], start=1):
    try:
        refused = server.sendmail(...)
    except Exception as e:
        failed.append({...})       # 记下来，继续下一户
```

如果整个循环套一个 try，第 3 户一出错，第 4~12 户全不发。300 户的时候，你根本不知道漏了哪些。

**③ 每封之间 sleep 3 秒**

```python
if idx < limit:
    time.sleep(SLEEP_BETWEEN)
```

第 8 课补发邮件时踩过 139 的"每分钟发信超限"。批量发信不设间隔，服务商会把你当垃圾邮件发送者，轻则拒收，重则封号。

### 10.2 中文表格对齐为什么要自己写 pad()

```python
def pad(text, width, align="left"):
    w = sum(2 if ord(ch) > 127 else 1 for ch in text)   # 中文算 2 格
    space = " " * max(0, width - w)
    return space + text if align == "right" else text + space
```

`f"{'姓名':<8}"` 会把"姓名"当成 2 个字符，补 6 个空格。但屏幕上"姓名"占了 4 格（两个汉字各 2 格），所以只补了 6 格就变成 10 格，跟下面 4 个字母的邮箱对不齐。

`ord(ch) > 127` 判断"这个字符是不是 ASCII"——中文、全角标点都大于 127，算 2 格。

这是个小技巧，但你会发现**所有中文报表程序都得处理这件事**。

### 10.3 日志里存了什么

```json
{
  "时间": "2026-12-09 20:08:31",
  "模式": "dry-run",
  "户数": 12,
  "成功": 0,
  "失败": [],
  "明细": [
    {"房号": "1-101", "姓名": "张伟", "邮箱": "zhangwei@example.com",
     "附件字节": 37542, "邮件字节": 52531, "文件": "通知单_1-101_张伟.docx"}
  ]
}
```

`模式` 这一栏很关键：`dry-run` 和 `send` 分开记。否则过两天你看到日志里"成功 0 封"，会以为程序坏了，其实是干跑。

---

## 11. 零件 7：回读自检（本课最该抄走的一段）

```python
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
```

**真实输出：**

```
输出目录共 12 份 Word，台账 12 户
==============================================================================
文件                                   残留    姓名        金额        合计  结论
------------------------------------------------------------------------------
通知单_1-101_张伟.docx                     0     ✓    671.25    791.25  ✅ 通过
通知单_1-102_李娜.docx                     0     ✓    190.50    310.50  ✅ 通过
通知单_1-201_王强.docx                     0     ✓   1692.00   1812.00  ✅ 通过
通知单_1-202_刘敏.docx                     0     ✓    340.00    460.00  ✅ 通过
通知单_2-101_陈杰.docx                     0     ✓   1068.48   1188.48  ✅ 通过
通知单_2-102_杨柳.docx                     0     ✓    246.68    366.68  ✅ 通过
通知单_2-201_赵磊.docx                     0     ✓   4052.16   4172.16  ✅ 通过
通知单_2-202_孙丽.docx                     0     ✓    404.88    524.88  ✅ 通过
通知单_3-101_周杰.docx                     0     ✓   1575.00   1695.00  ✅ 通过
通知单_3-102_吴芳.docx                     0     ✓    245.10    365.10  ✅ 通过
通知单_3-201_郑浩.docx                     0     ✓   3333.60   3453.60  ✅ 通过
通知单_3-202_冯雪.docx                     0     ✓    580.50    700.50  ✅ 通过
==============================================================================
通过 12 份，有问题 0 份
全部通过：12 份通知单姓名、金额、合计、占位符四项全部一致。
==============================================================================
【抽样人眼复核】通知单_1-101_张伟.docx 的正文：
  物业费缴纳通知单
  编号：WY-2026-0001
  尊敬的 张伟 业主：
  经核对，您名下 1-101 室（建筑面积 89.5 平方米）自入住以来累计欠缴物业费 3 个月，应缴金额合计人民币 671.25 元。请于 2026 年 12 月 31 日 前完成缴纳。
  费用明细
  阳光花园物业服务中心
2026 年 12 月 9 日
  温馨提示：如已缴纳请忽略本通知；疑问请致电 0571-8888 6666。
  表格：
    收费项目 | 计费面积 | 单价（元/㎡·月） | 小计（元）
    物业费 | 89.5 | 2.50 | 671.25
    公摊水电 | — | — | 120.00
    合计 | — | — | 791.25
```

### 11.1 它到底在查什么

四道关卡，缺一不可：

| 关卡 | 怎么查 | 查不出来会怎样 |
|---|---|---|
| 残留占位符 | 正则 `\{\{.+?\}\}` 全文搜 | 业主收到一张写着"尊敬的 `{{姓名}}` 业主"的通知单 |
| 姓名对得上 | 正文里有"尊敬的 张伟 业主"，且文件名也是张伟 | 张伟收到李娜的单子 |
| 金额对得上 | 正文金额 == Excel 里的金额 | 收错钱，最严重的错误 |
| 合计对得上 | 表格最后格 == 金额 + 120 | 明细和总数打架，业主一眼看穿 |

注意第一关的正则：`\{\{.+?\}\}`

- `\{` 是转义的左花括号（正则里 `{}` 有特殊含义，要加反斜杠）
- `.+?` 是"至少一个字符，能少则少"
- 问号 `?` 很关键：不加的话 `.+` 会从第一个 `{{` 一路吃到最后一个 `}}`，把整段话当成一个占位符

### 11.2 亲眼看看自检抓 bug

加 `--demo-bug`，脚本会把一份正确文件换成"没填过的模板"，然后照常自检：

```
⚠ 演示模式：已把 通知单_1-101_张伟.docx 换成未填写的模板

输出目录共 12 份 Word，台账 12 户
==============================================================================
文件                                   残留    姓名        金额        合计  结论
------------------------------------------------------------------------------
通知单_1-101_张伟.docx                    15     ✗      0.00      0.00  ❌ 残留 姓名 金额 合计
通知单_1-102_李娜.docx                     0     ✓    190.50    310.50  ✅ 通过
…
==============================================================================
通过 11 份，有问题 1 份
问题清单：
  通知单_1-101_张伟.docx → ❌ 残留 姓名 金额 合计
```

**这才是自检的价值**：它把"我以为没问题"变成"我知道没问题"。

再跑一次 `day15_notice_all.py` 就能自动修好（因为每次都是重新填模板，不依赖上一次的结果——这叫**幂等**，第 13 课讲过）。

### 11.3 为什么"抽样人眼复核"也不能省

看抽样输出里这一段：

```
请于 2026 年 12 月 31 日 前完成缴纳。
```

"日"和"前"之间多了一个空格。因为模板里写的是 `{{截止日}} 前`，而 `{{截止日}}` 的值本身是"2026 年 12 月 31 日"，替换完就成了"…31 日 前"。

程序查不出来（占位符没了、金额对了），只有人眼一看就发现。

**结论：机器查"对不对"，人眼看"好不好"。两样都要。**

---

## 12. 零件 8：五个报错现场

```python
# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 8：五个真实报错现场（报错排查训练）
--------------------------------------------------
本课最容易撞的 5 个错，全部在本机真跑出来，报错原文照抄进课文。
每个错都用 try/except 接住并打印，所以脚本本身不会崩。
"""
import os
from docx import Document
from docx.shared import Pt

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
TPL = os.path.join(WORK, "通知单模板.docx")


def show(title, func):
    print("=" * 70)
    print("【" + title + "】")
    try:
        func()
        print("  没报错（说明这个坑这次没踩上）")
    except Exception as e:
        print(f"  {type(e).__module__}.{type(e).__name__}: {e}")


# ---------- 坑 1：模板路径不存在 ----------
def err1():
    Document(os.path.join(WORK, "不存在的模板.docx"))


# ---------- 坑 2：表格样式名写错 ----------
def err2():
    d = Document()
    t = d.add_table(rows=2, cols=2)
    t.style = "表格网格"        # 正确写法是英文 "Table Grid"


# ---------- 坑 3：往段落里塞控制字符（从网页/PDF 复制粘贴常见） ----------
def err3():
    d = Document()
    d.add_paragraph("正常文字\x00后面还有字")   # \x00 是空字符，XML 不允许


# ---------- 坑 4：把文件夹当成文件保存 ----------
def err4():
    d = Document()
    d.save(WORK)               # WORK 是目录，不是 .docx


# ---------- 坑 5：模板被 Word 打开着（文件锁） ----------
def err5():
    """
    真实复现"文件被占用"：Windows 上用 msvcrt 给文件加排他锁，
    模拟 Word 正开着这份文档，此时再保存就会 PermissionError。
    """
    import msvcrt
    target = os.path.join(WORK, "占用演示.docx")
    d0 = Document()
    d0.add_paragraph("先造一个文件")
    d0.save(target)

    fd = os.open(target, os.O_RDWR)          # 用系统级句柄打开
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 100)   # 锁住前 100 字节
        d = Document(target)
        d.add_paragraph("文件被占着的时候，这句改不动")
        d.save(target)                       # ← 这里应当报 PermissionError
    finally:
        os.close(fd)                          # 关句柄 = 自动解锁


show("坑 1 模板路径写错", err1)
show("坑 2 表格样式名用了中文", err2)
show("坑 3 文字里混进控制字符", err3)
show("坑 4 把文件夹当文件名保存", err4)
show("坑 5 文件被 Word 占着", err5)

print("=" * 70)
print("五个坑的共同点：报错信息里的『文件名 / 样式名 / 字符位置』就是线索，")
print("先照着线索改，别急着怀疑逻辑。")
```

**真实输出（报错原文，一字未改）：**

```
======================================================================
【坑 1 模板路径写错】
  docx.opc.exceptions.PackageNotFoundError: Package not found at 'C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\通知单\不存在的模板.docx'
======================================================================
【坑 2 表格样式名用了中文】
  builtins.KeyError: "no style with name '表格网格'"
======================================================================
【坑 3 文字里混进控制字符】
  builtins.ValueError: All strings must be XML compatible: Unicode or ASCII, no NULL bytes or control characters
======================================================================
【坑 4 把文件夹当文件名保存】
  builtins.PermissionError: [Errno 13] Permission denied: 'C:\\Users\\Administrator\\...\\code\\通知单'
======================================================================
【坑 5 文件被 Word 占着】
  builtins.PermissionError: [Errno 13] Permission denied
======================================================================
五个坑的共同点：报错信息里的『文件名 / 样式名 / 字符位置』就是线索，
先照着线索改，别急着怀疑逻辑。
```

### 12.1 五个坑的读法

| 报错 | 真凶 | 一句话修法 |
|---|---|---|
| `PackageNotFoundError` | 路径不对 / 文件不是 docx | 报错里已经把完整路径打出来了，照着看是哪个字错了 |
| `KeyError: "no style with name '表格网格'"` | 样式名用了中文 | 改 `"Table Grid"` |
| `ValueError: All strings must be XML compatible` | 文字里混了 `\x00` 之类的控制字符 | 从网页/PDF 复制的内容要先清洗（第 11 课 `clean_text`） |
| `PermissionError` + 路径是文件夹 | 把目录当文件名 | 检查路径末尾有没有文件名 |
| `PermissionError` 不带文件名 | **文件被 Word 打开着** | 关掉 Word 再跑 |

**最后一个坑值得多说一句。** 它是最让人抓狂的"莫名其妙失败"：代码没改、昨天还能跑、今天报错。

原因就是你刚才打开那个 docx 看了一眼，忘了关。Windows 会锁住正在被 Word 打开的文件，Python 就写不进去。

判断方法很简单：`PermissionError` 又不带具体文件名 → 十有八九是文件被占用。

---

## 13. 代码拆解：这一课真正的设计思想

抛开语法，这一课有四个"换个项目也能用"的套路。

### 13.1 模板与数据分离

模板管"长什么样"，Excel 管"填什么"，代码只管"搬运"。

好处：

- 主任说"标题字号改大点" → 改模板，代码一行不动
- 主任说"再加一列滞纳金" → Excel 加列 + 模板加占位符，代码只改 `mapping` [字典](/py-tech-stack/05-dict/)
- 明年换一批业主 → 换 Excel，代码一行不动

对比一下"把 Word 内容全写在代码里"的写法：改一个标点都要改代码、重新测试。

**判断标准：凡是"人会改的东西"，都不要写死在代码里。**

### 13.2 三个"先算后做"

| 场景 | 先算 | 后做 |
|---|---|---|
| 批量改名（第 12/13 课） | `build_plan` 出计划表 | `do_rename` 按计划执行 |
| 批量发信（本课） | 12 份 Word + 12 封邮件全组装好 | 一次性发送 |
| 批量写表（第 14 课） | 先把所有统计算完 | 再建 Workbook 写 |

同一个骨架，套三次。**以后遇到任何"批量 + 不可逆"的任务，先想起这个骨架。**

### 13.3 每户一个 try

```python
try:
    ...
except Exception as e:
    failed.append({"姓名": ..., "原因": f"{type(e).__name__}: {e}"})
```

两个细节：

- `type(e).__name__` 拿到的是 `SMTPRecipientsRefused` 这种**类名**，比 `str(e)` 更容易搜
- `failed` 列表最后写进日志，第二天你能精确知道"哪 3 户没发出去"

第 13 课说过"别抓 `Exception`"——那条规矩针对的是"用 `except` 掩盖自己代码的 bug"。这里是"批量任务里单条失败要继续"，属于合理使用。区别在于：**你抓了之后有没有记录、有没有报告。**

### 13.4 干跑 + 小批量试水

```python
python day15_notice_all.py                  # 干跑，一封不发
python day15_notice_all.py --send --limit 2 # 真发，只发前 2 户
python day15_notice_all.py --send           # 真发全部
```

三步走，风险逐级放大。**永远不要第一次就跑全量。**

---

## 14. 数学小灶（这块慢慢看，一步都别跳）

### 14.1 金额是怎么算出来的

张伟，1-101，面积 89.5 ㎡，单价 2.5 元/㎡·月，欠 3 个月。

第一步，算每月该交多少：

```
每月 = 面积 × 单价
     = 89.5 × 2.5
     = 223.75 元
```

拆开算（怕你忘了小数乘法）：

```
89.5 × 2.5
= 89.5 × 2  +  89.5 × 0.5
= 179.0     +  44.75
= 223.75
```

第二步，算总共欠多少：

```
总额 = 每月 × 月数
     = 223.75 × 3
     = 671.25 元
```

跟程序输出对得上：`671.25`。

第三步，加上公摊水电 120 元：

```
合计 = 671.25 + 120 = 791.25 元
```

跟自检表里的 `791.25` 对得上。

### 14.2 12 户的平均数

```
合计 14400.15 元 ÷ 12 户 = 1200.0125 元
保留两位 → 1200.01 元
```

注意：`1200.0125` 四舍五入到两位是 `1200.01`（第三位是 2，舍）。

### 14.3 附件为什么"变胖"了 1.39 倍

原始附件 37542 字节，编码后整封邮件 52317 字节。

**先说 base64 的原理**：邮件协议只认纯文字（ASCII），不认二进制。所以附件必须先"翻译"成文字。

规则是：**每 3 个字节，变成 4 个字符。**

算一下：

```
37542 ÷ 3 = 12514 组（正好整除）
12514 × 4 = 50056 字符
```

所以光附件编码后就从 37542 字节涨到 50056 字节，涨了 33%。

但整封邮件是 52317 字节，比 50056 还多 2261 字节。多出来的是：

- 邮件头（From / To / Subject / Date / Message-ID）：约 300 字节
- HTML 正文 + 纯文本正文（各自也 base64 了一遍）：约 1000 字节
- 各种分隔线 `--====…` 和 MIME 声明：约 900 字节

所以：

```
52317 ÷ 37542 = 1.3935… ≈ 1.39 倍
```

理论值是 `4/3 = 1.3333`，多出来的 0.06 是"包装费"。

**这个 1.39 有什么用？** 算总量的时候要用：

```
300 户 × 51.3 KB = 15390 KB
15390 ÷ 1024 = 15.03 MB
```

也就是发 300 封，一共要往上传 15 MB。

### 14.4 那个"15 分钟"怎么来的

每封之间等 3 秒（防止超限），300 封：

```
300 × 3 = 900 秒
900 ÷ 60 = 15 分钟
```

注意：这 15 分钟里，**你什么都不用干**，程序自己在跑。你可以去泡茶。

### 14.5 提速多少倍

手工：每户 2 分钟（改名 + 另存 + 写邮件 + 挂附件 + 发送）

```
300 户 × 2 分钟 = 600 分钟
600 ÷ 60 = 10 小时
```

程序：15 分钟。

```
600 分钟 ÷ 15 分钟 = 40 倍
```

12 户这一批更夸张：

```
手工：12 × 2 = 24 分钟 = 1440 秒
程序：0.43 秒
1440 ÷ 0.43 ≈ 3349 倍
```

**但真正的收益不是速度，是"零错漏"。** 手工 300 户，串行、漏户、金额填错，几乎必然发生。程序跑 300 户和跑 12 户，出错率一样（都是 0，前提是你写了自检）。

### 14.6 平均每户 36 毫秒是怎么算的

```
总耗时 0.43 秒 ÷ 12 户 = 0.0358 秒/户
0.0358 × 1000 = 35.8 毫秒 ≈ 36 毫秒
```

---

## 15. 英语小灶：报错里的高频词

看到报错别慌，先认这几个词：

| 报错里的词 | 意思 | 出现场景 |
|---|---|---|
| `Package not found` | 包找不到 | 路径错 / 文件不是 docx |
| `no style with name` | 没有这个样式名 | `table.style` 写错 |
| `must be XML compatible` | 必须能被 XML 接受 | 文字里有控制字符 |
| `Permission denied` | 权限被拒绝 | 文件被占用 / 往目录写 |
| `authentication failed` | 认证失败 | 用了密码而不是授权码 |
| `Recipients refused` | 收件人被拒绝 | 邮箱地址写错 / 被当垃圾邮件 |
| `Connection refused` | 连接被拒 | 端口写错（465 写成 25） |
| `timed out` | 超时 | 网络不通 / 服务商限流 |

一个记法：**报错信息里的名词，通常就是出问题的那东西。** `Package` → 文件；`style` → 样式名；`Permission` → 权限。

---

## 16. 报错急救表

| 报错原文 | 真凶 | 修法 |
|---|---|---|
| `ModuleNotFoundError: No module named 'docx'` | 没装 python-docx | `python -m pip install python-docx -i 镜像源` |
| `PackageNotFoundError: Package not found at '…'` | 模板路径错 / 文件不是 docx | 看报错里的完整路径，逐字核对 |
| `KeyError: "no style with name '表格网格'"` | 样式名用了中文 | 改 `"Table Grid"` |
| `ValueError: All strings must be XML compatible` | 文字里有 `\x00` 等控制字符 | 先 `clean_text` 洗一遍（第 11 课） |
| `PermissionError: [Errno 13]`（带文件夹路径） | 把目录当文件名 | 路径末尾补 `xxx.docx` |
| `PermissionError: [Errno 13]`（不带文件名） | 文件被 Word 打开着 | 关掉 Word 重跑 |
| `SMTPAuthenticationError: (535, …)` | 用了登录密码 | 改用 16 位授权码 |
| `SMTPRecipientsRefused` | 收件地址错 / 被判垃圾邮件 | 检查地址；降低发送频率 |
| `smtplib.SMTPServerDisconnected` | 服务商掐断连接 | 加 `sleep`；换 465 SSL |
| `TimeoutError` / `timed out` | 网络或端口问题 | 确认 465；公司网络可能封端口 |
| 程序跑完，Word 里还是 `{{姓名}}` | 占位符跨 run | 用"并 run 再替换"（做法 C） |
| 程序跑完，Word 格式全乱 | 用了 `p.text =` | 改做法 C，别整段重写 |
| 发信成功但收不到 | 进了垃圾箱 | 检查垃圾邮件；正文别全是大写和感叹号 |

---

## 17. 今日作业

按顺序做，每步都能看到东西。

### 作业 1（必做）：跑通全流程

```
cd code
python day15_make_roster.py        # 造台账
python day15_make_template.py      # 造模板
python day15_notice_all.py         # 生成 12 份 Word（干跑）
python day15_check.py              # 自检
```

然后打开 `通知单/输出/通知单_1-101_张伟.docx`，用 Word 看一遍。

**要观察的**：标题居中、姓名那行、正文金额、表格最后一行合计。

### 作业 2（必做）：亲眼见一次"自检抓 bug"

```
python day15_check.py --demo-bug
```

**预期**：12 份里 1 份 ❌，残留 15 个占位符。

然后再跑 `python day15_notice_all.py` 修好，再自检一次，回到 12 份全通过。

### 作业 3（必做）：改一个金额，看全链路

打开 `业主名单.xlsx`，把张伟的"欠费月数"从 3 改成 6。

重跑 `day15_notice_all.py`，**预期**：

- 张伟金额从 671.25 变成 **1342.50**（223.75 × 6）
- 合计从 791.25 变成 **1462.50**
- 12 户总额从 14400.15 变成 **15071.40**（14400.15 + 671.25）

自检表里张伟那行应该跟着变。

### 作业 4（选做）：让"日"和"前"之间那个空格消失

模板里写的是 `{{截止日}} 前`，替换完变成"…31 日 前"。

两种修法，任选：

- 改模板：把 `{{截止日}} 前` 改成 `{{截止日}}前`，同时把"截止日"的值改成"2026 年 12 月 31 日 "（末尾带空格）——不推荐，容易乱
- 改代码：`COMPANY["截止日"]` 的值末尾加一个空格，模板里去掉空格——也不够干净

**最干净的**：模板里写 `请于{{截止日}}前完成缴纳`（两边都不留空格），`截止日` 的值写 `2026 年 12 月 31 日`。中文里"于…前"本来就不需要空格。

改完重跑，自检抽样那行应该变成：`请于 2026 年 12 月 31 日前完成缴纳。`

### 作业 5（挑战）：加一列"滞纳金"

规则：欠费超过 6 个月的，加收金额的 5% 作为滞纳金。

要改三处：

1. Excel 加一列"滞纳金"（或者直接在代码里算）
2. 模板加一个 `{{滞纳金}}` 占位符（可以在正文加一句"另收滞纳金 {{滞纳金}} 元"）
3. `build_mapping` 里加一行

**预期**：赵磊（12 个月，4052.16）滞纳金 = 4052.16 × 5% = **202.61**（202.608 四舍五入）；郑浩（8 个月，3333.60）= **166.68**；其余 10 户滞纳金为 0。

---

## 18. 自测（6 题，答案就在题下面，先自己答再看）

### 第 1 题：什么是 run？

一个段落里可以有几个 run？下面这段代码，`p.runs` 有几个元素？

```python
p = doc.add_paragraph()
p.add_run("你好")
p.add_run("世界").bold = True
p.add_run("再见")
```

**答案**：3 个。

`run` 是"格式相同的一小段文字"。第一次 `add_run` 产生一个默认格式的 run；第二次 `add_run` 产生了另一个 run 并把它设为加粗——格式变了就是新的 run；第三次又是新的。

一句话记：**`add_run` 调几次，就有几个 run。**

### 第 2 题：为什么 `p.text = "新文字"` 是危险动作？

**答案**：因为它会把该段落的所有 run 删掉、重新建一个 run 塞进新文字。

后果：加粗、字号、颜色、下划线全部丢失，段内混排格式全毁。

正确做法是"并 run 再替换"：把所有 run 的文字拼起来 → 在完整文字上替换 → 写回第一个 run → 其余清空。这样文字一定对，格式统一成第一个 run 的。

### 第 3 题：模板里明明写了 `{{姓名}}`，程序替换后 Word 里还是 `{{姓名}}`，怎么排查？

**答案**（按顺序查四件事）：

1. **占位符是不是跨 run 了**——最常见。用 `print([r.text for r in p.runs])` 打印出来，如果看到 `'{{姓'` 和 `'名}}'`，就是它。改用做法 C。
2. **`mapping` 里的键名对不对**——代码找的是 `"{{" + key + "}}"`，如果 Excel 表头是"业主姓名"而 `mapping` 的键是"姓名"，就换不上。
3. **是不是漏了表格**——`doc.paragraphs` 只包含正文段落，**表格里的文字不在里面**。必须单独遍历 `doc.tables`。
4. **改完是不是忘了重新生成**——`day15_notice_all.py` 每次都是"重新读模板 → 重新填 → 覆盖输出"，所以只要重跑就一定生效；但如果你是手动改的输出文件，那当然不会变。

### 第 4 题：报错 `PermissionError: [Errno 13] Permission denied`，没有任何文件名，最可能是什么原因？

**答案**：文件正被 Word（或 Excel）打开着。

Windows 会锁住正在被 Office 打开的文件，Python 写不进去。关掉 Word 再跑即可。

对比记忆：

- `PermissionError` **带**路径且路径是个文件夹 → 你把目录当文件名了
- `PermissionError` **不带**文件名 → 文件被占用
- `PermissionError` 带路径且路径是文件 → 文件设了只读属性

### 第 5 题：`SMTPAuthenticationError: (535, ...)` 怎么解决？

**答案**：你在用**登录密码**登录 SMTP，而邮箱服务商要求用**授权码**。

去邮箱设置里开启 SMTP 服务并生成授权码（139 是一串 16 位左右的字母数字），把代码里的 `PWD` 换成授权码。

顺便检查：端口是不是 465（SSL）、`SMTP_SSL` 是不是用对了。用 587 要配 `starttls()`，混用会报别的错。

### 第 6 题：为什么"12 份全部生成成功、程序没报错"还不算完成任务？

**答案**：因为"没报错"只证明代码跑通了，不证明结果对。

三种"不报错但结果错"的情况，本课全都出现过：

1. 做法 A 漏替换 `{{金额}}`——程序正常结束，Word 里还留着花括号
2. 格式丢失——文字全对，加粗没了
3. "31 日 前"多了个空格——机器查不出来

所以必须有**回读自检**（查残留、查姓名、查金额、查合计）+ **人眼抽样**。

一句话：**程序报错是好事，说明它知道自己错了；程序不报错才最危险。**

---

## 19. 本课小结

### 你新学会的

- `python-docx`：`Document` / `add_paragraph` / `add_run` / `add_table` / `save`
- **段落 vs run**：格式跟着 run 走，`add_run` 几次就有几个 run
- **占位符替换的正确姿势**：并 run → 替换 → 写回第一个 run → 清空其余
- 中文字体要设两次（`font.name` + `w:eastAsia`）
- `smtplib` + `email`：三层套娃（mixed / alternative / 附件）
- 中文主题必须 `Header(subject, "utf-8")`
- 授权码 ≠ 密码
- base64 让附件胖 1.33 倍（实测整封 1.39 倍）

### 你该带走的三条习惯

1. **模板管样子、数据管内容、代码只管搬**——别把内容写死在代码里
2. **先算完，再动手**——批量 + 不可逆的任务，永远先组装再执行
3. **回读自检 + 人眼抽样**——机器查"对不对"，人眼看"好不好"

### 三个最容易忘的点

| 点 | 忘了会怎样 |
|---|---|
| 占位符跨 run | 替换不掉，程序不报错 |
| `p.text =` 整段重写 | 格式全丢 |
| 默认干跑 | 一跑就把 300 封测试信发出去 |

### 下一站

**Python 实战第四个项目：文本清洗与词频统计的正式版**（承接第 11 课的洗菜七步法，把"一堆脏文本"变成"一份能看的关键词报告"，并为 NLP 入门的分词打底）。

再往后就进 NLP 了：分词 → 词袋模型 → 停用词 → 关键词提取 → 简单情感判断。