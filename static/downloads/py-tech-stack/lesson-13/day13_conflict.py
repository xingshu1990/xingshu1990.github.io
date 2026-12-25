# -*- coding: utf-8 -*-
"""day13_conflict.py —— 第 13 课：撞名现场（只动 3 个文件，随便试）

这个脚本专门回答一个问题：
    如果 整理后/2023-12-01/ 里已经有一个 旅行_20231201_001.jpg 了，
    新来的那张会不会把它覆盖掉？

答案是：不会。build_plan 里那个 while 循环会给新来的加 _1 后缀。

它还顺手演示了两件事：
    1. import 自己写的 .py 文件，直接用它里面的函数（第 12 课知识复用）
    2. 模块里的"全局变量"在 import 之后还能改，改了函数就按新值算

跑法（在 code/ 目录下）：
    python day13_conflict.py
"""

import os
import shutil
import time

import day13_rename_pro as pro     # 把正式版工具整个借过来用

DEMO_SRC = "冲突演示"              # 三张假照片放这里
DEMO_OUT = "冲突演示_输出"         # 输出改到这儿，不污染真正的 整理后/


def make_three_photos():
    """造 3 张同一天的照片，名字故意起得乱七八糟。"""
    if os.path.exists(DEMO_SRC):
        shutil.rmtree(DEMO_SRC)
    os.makedirs(DEMO_SRC)
    names = ["IMG_0001.jpg", "  DSC0002.JPG", "微信图片_20231201.jpg"]
    stamp = time.mktime(time.strptime("2023-12-01", "%Y-%m-%d"))
    for name in names:
        path = os.path.join(DEMO_SRC, name)
        with open(path, "wb") as f:
            f.write(b"x" * 100)
        os.utime(path, (stamp, stamp))      # 三张都设成 2023-12-01
    return names


def show(title, plan):
    print("\n" + title)
    for item in plan:
        print("  %-28s → %s" % (os.path.basename(item["src"]), item["dst"]))


def main():
    if os.path.exists(DEMO_OUT):
        shutil.rmtree(DEMO_OUT)

    # 改模块里的全局变量，函数立刻按新值算 ——
    # 因为函数里的 OUTPUT 不是在 import 那一刻抄下来的，而是每次调用时才去找。
    pro.OUTPUT = DEMO_OUT

    make_three_photos()

    # ---- 第 1 次算：输出目录是空的，编号 001 002 003 ----
    paths = pro.find_images(DEMO_SRC)
    plan1 = pro.build_plan(paths)
    show("第 1 次：输出目录还是空的", plan1)

    # ---- 假装"上次跑了一半"：手工在目标位置放一个同名文件 ----
    occupied = os.path.join(DEMO_OUT, "2023-12-01", "旅行_20231201_001.jpg")
    os.makedirs(os.path.dirname(occupied), exist_ok=True)
    with open(occupied, "wb") as f:
        f.write(b"OLD")                     # 里面写 OLD，待会儿看它有没有被覆盖

    # ---- 第 2 次算：001 已经被人占了 ----
    plan2 = pro.build_plan(paths)
    show("第 2 次：001 已被占用（注意第一行）", plan2)

    # ---- 验证旧文件还在，内容没变 ----
    with open(occupied, "rb") as f:
        content = f.read()
    print("\n被占用的那个文件，内容还是：%r" % content)
    print("结论：旧文件没有被覆盖（如果被覆盖，这里会变成 b'x'）")

    # ---- 真正执行一次，看磁盘上的结果 ----
    done, failed = pro.execute(plan2)
    print("\n执行完成：成功 %d，失败 %d" % (len(done), len(failed)))
    print("%s/2023-12-01/ 里现在有：" % DEMO_OUT)
    for name in sorted(os.listdir(os.path.join(DEMO_OUT, "2023-12-01"))):
        print("  ", name)


if __name__ == "__main__":
    main()
