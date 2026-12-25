# -*- coding: utf-8 -*-
"""day13_make_album.py —— 第 13 课：造一个"真实的烂摊子"

为什么要造数据？
    真拿你自己的照片练手，第一次就翻车会很心疼。
    所以先造一个 500 个文件的假相册，随便折腾，练熟了再上真数据。

它模拟了真实世界里的四种混乱：
    1. 名字乱      IMG_20231201_093012 (1).jpg、微信图片_20231201123456.jpg、  DSC0001.JPG
    2. 分好几个夹子  手机导出 / 微信图片 / 相机原片 —— 要递归才扫得到
    3. 重名         三个夹子里都有 IMG_0001.jpg —— 合并到一起就会撞车
    4. 混着杂物      说明.txt、视频.mp4、隐藏文件 —— 不该被当成照片

跑法：
    python day13_make_album.py
"""

import os
import random
import shutil
import time

random.seed(2026)                 # 固定种子：每次造出来的 500 个文件完全一样

ROOT = "相册"                     # 假相册的根目录
SUBS = ["手机导出", "微信图片", "相机原片"]   # 三个子文件夹

# 8 个拍摄日期，故意跨月（11 月 → 12 月），用来检验"按日期分组"
DAYS = ["2023-11-24", "2023-11-25", "2023-11-30",
        "2023-12-01", "2023-12-02", "2023-12-03",
        "2023-12-04", "2023-12-05"]

# 四种烂名字模板，真实手机导出来基本就这几种
TEMPLATES = [
    "IMG_{n:04d}.jpg",
    "IMG_20231201_0930{n:02d} ({k}).jpg",
    "微信图片_2023120112{n:04d}.jpg",
    "  DSC{n:04d}.JPG",           # 前面故意留两个空格
]


def clean():
    """先把上一次的现场清空，保证每次实验都从同一个起点开始。"""
    for folder in (ROOT, "整理后"):
        if os.path.exists(folder):
            shutil.rmtree(folder)   # 只删我们自己造的这两个文件夹
    os.makedirs(ROOT)


def day_to_timestamp(day):
    """把 '2023-12-01' 这种文字，换成时间戳（秒）。

    time.strptime 把文字解析成"时间结构"，
    time.mktime 再把它换成从 1970-01-01 08:00:00 起算的秒数。
    这两步是 os.utime 唯一认得的格式。
    """
    struct = time.strptime(day, "%Y-%m-%d")
    return time.mktime(struct)


def make_files():
    """三个子文件夹里平摊 500 张图片，每个夹子再塞 4 个杂物。"""
    total = 0
    per_folder = 500 // len(SUBS) + 1      # 501 // 3 = 167，最后一轮只补到 500 就停
    for sub in SUBS:
        folder = os.path.join(ROOT, sub)
        os.makedirs(folder, exist_ok=True)

        for i in range(1, per_folder + 1):
            if total >= 500:
                break
            tpl = random.choice(TEMPLATES)
            name = tpl.format(n=i, k=random.randint(1, 9))
            path = os.path.join(folder, name)
            if os.path.exists(path):     # 同一个夹子里重名就跳过
                continue

            # 写一堆随机字节当占位：8KB~60KB，大小不一才像真照片
            with open(path, "wb") as f:
                f.write(os.urandom(random.randint(8 * 1024, 60 * 1024)))
            # 给文件改一个假的"拍摄时间"
            stamp = day_to_timestamp(random.choice(DAYS)) + random.randint(0, 80000)
            os.utime(path, (stamp, stamp))
            total += 1

        # 每个夹子塞 4 个杂物：文字、视频、空文件
        for junk in ["说明.txt", "视频.mp4", "封面.PNG", "空文件.dat"]:
            p = os.path.join(folder, junk)
            if not os.path.exists(p):
                with open(p, "wb") as f:
                    f.write(b"x")
                stamp = day_to_timestamp("2023-12-05")
                os.utime(p, (stamp, stamp))
    return total


def report():
    """数一数到底造了多少，别只信自己的感觉。"""
    images = 0
    others = 0
    for root, dirs, files in os.walk(ROOT):
        for name in files:
            ext = os.path.splitext(name)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                images += 1
            else:
                others += 1
    print("相册造好了：%s/" % ROOT)
    print("  子文件夹 %d 个：%s" % (len(SUBS), "、".join(SUBS)))
    print("  图片 %d 张，杂物 %d 个，合计 %d 个文件"
          % (images, others, images + others))


if __name__ == "__main__":
    clean()
    n = make_files()
    report()
    print("\n下一步：python day13_rename_pro.py        先看预览（不动文件）")
    print("        python day13_rename_pro.py --go   确认后真执行")
