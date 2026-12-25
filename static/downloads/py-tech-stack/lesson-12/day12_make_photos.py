# -*- coding: utf-8 -*-
"""day12_make_photos.py —— 造一批“乱名字”的照片，供第 12 课重命名练习用。

真实场景是手机/相机导出的 500 张照片，名字千奇百怪。
这里造 12 张图 + 1 个非图片文件，逻辑完全一样，只是数量少一点方便看结果。
运行一次即可，重复运行会覆盖同名文件。
"""
import os

FOLDER = "照片"

# 故意做得很难看：有括号编号、有中文前缀、有全角空格开头、有大小写混杂的扩展名
MESSY_NAMES = [
    "IMG_20231201_093012.jpg",
    "IMG_20231201_093012 (1).jpg",
    "IMG_20231201_093012 (2).jpg",
    "微信图片_20231201123456.jpg",
    "微信图片_20231201123457.jpg",
    "  DSC0001.JPG",
    "DSC0002.JPG",
    "DSC0003.JPG",
    "Screenshot_2023-12-01-09-30-12.png",
    "Screenshot_2023-12-01-10-11-12.png",
    "photo (3).jpeg",
    "\u3000全角空格开头的照片.png",
    "说明.txt",          # 非图片，用来测试“该跳过的是否跳过”
]

os.makedirs(FOLDER, exist_ok=True)     # 文件夹不存在就建，存在也不报错

for name in MESSY_NAMES:
    path = os.path.join(FOLDER, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("假装这是一张照片：" + name)

print("已生成", len(MESSY_NAMES), "个文件到", FOLDER, "文件夹")
for name in sorted(os.listdir(FOLDER)):
    print("  ", repr(name))
