# -*- coding: utf-8 -*-
"""day12_rename.py —— 第 12 课实战项目：批量重命名文件

场景：从手机和微信导出的照片，名字乱七八糟：
      IMG_20231201_093012 (1).jpg、微信图片_20231201123456.jpg、  DSC0001.JPG ……
      目标：全部改成 旅行照片_001.jpg、旅行照片_002.jpg …… 一眼能按顺序看。

安全设计（比“能改”更重要）：
      1. 先 PREVIEW 预览，只打印“谁要改成谁”，一个字节都不动
      2. 确认没问题再把 PREVIEW 改成 False 真改
      3. 每改一个都记进 rename_log.json，改错了能一键回滚
"""

import os
import json

# ---------- 配置区：要改什么，全在这里改 ----------
FOLDER = "照片"            # 要处理的文件夹（相对当前命令行目录）
PREFIX = "旅行照片"        # 新名字的开头
IMG_EXTS = (".jpg", ".jpeg", ".png")   # 只处理这几种图片，别的文件一律不碰
PREVIEW = True             # True = 只看不改；False = 真的改


# ---------- 函数 1：扫出文件夹里所有的“文件名” ----------
def scan(folder):
    """返回排好序的文件名列表（不含子文件夹）。"""
    names = []
    for name in os.listdir(folder):              # listdir 只给名字，不给路径
        full = os.path.join(folder, name)        # 拼出完整路径才能判断类型
        if os.path.isfile(full):                 # 只要文件，不要子文件夹
            names.append(name)
    return sorted(names)                         # 排序，保证每次跑顺序一样


# ---------- 函数 2：判断是不是我们要处理的图片 ----------
def is_image(name):
    """扩展名在名单里才算图片。lower() 是为了让 .JPG 也能被认出来。"""
    ext = os.path.splitext(name)[1].lower()      # splitext 劈成 (主干, 扩展名)
    return ext in IMG_EXTS


# ---------- 函数 3：只算不动手，先把“改名计划”列出来 ----------
def build_plan(names):
    """返回一个列表，每一项是 {"old": 旧名, "new": 新名}。"""
    plan = []
    number = 0                                   # 序号从 0 开始，遇到图片才加一
    for name in names:
        if not is_image(name):                   # 不是图片，直接跳过（说明.txt 就走这里）
            continue
        number = number + 1
        ext = os.path.splitext(name)[1].lower()  # 扩展名统一小写
        # %03d 的意思是“整数占 3 位，不够前面补 0”：1 → 001，12 → 012
        new_name = "%s_%03d%s" % (PREFIX, number, ext)
        plan.append({"old": name, "new": new_name})
    return plan


# ---------- 函数 4：把计划打印成一张表 ----------
def show_plan(plan):
    """打印预览表，让眼睛先过一遍。"""
    print("序号  旧名字 → 新名字")
    print("-" * 58)
    for i, item in enumerate(plan, start=1):
        print("%2d.  %s → %s" % (i, item["old"], item["new"]))


# ---------- 函数 5：真改，并写下改名日志 ----------
def do_rename(folder, plan):
    """按计划改名，返回真正改成功的记录。"""
    log = []
    for item in plan:
        old_path = os.path.join(folder, item["old"])
        new_path = os.path.join(folder, item["new"])
        # 先检查，后动手：新名字已经存在就别改，否则会把别人的文件覆盖掉
        if os.path.exists(new_path):
            print("跳过（新名字已被占用）：", item["new"])
            continue
        os.rename(old_path, new_path)            # rename = 改名（同一文件夹内）
        log.append(item)
    return log


# ---------- 主流程 ----------
print("=" * 58)
print("批量重命名工具 v1.0")
print("=" * 58)

names = scan(FOLDER)
plan = build_plan(names)

print("文件夹里一共 %d 个文件，其中图片 %d 张，跳过 %d 个"
      % (len(names), len(plan), len(names) - len(plan)))
print()

show_plan(plan)
print()

if PREVIEW:
    print("【预览模式】以上只是算出来的结果，文件一个都没动。")
    print("确认无误后，把文件顶部的 PREVIEW = True 改成 False，再跑一次。")
else:
    print("【执行模式】开始改名 ……")
    log = do_rename(FOLDER, plan)
    print("改名完成，成功 %d 个，失败/跳过 %d 个"
          % (len(log), len(plan) - len(log)))

    # 日志落盘：万一改错了，还能照着它改回来
    with open("rename_log.json", "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print("改名日志已存到 rename_log.json（共 %d 条）" % len(log))

    print()
    print("改完之后文件夹里是这样：")
    for name in scan(FOLDER):
        print("  ", name)
