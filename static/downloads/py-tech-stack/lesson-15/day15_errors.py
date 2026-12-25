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
