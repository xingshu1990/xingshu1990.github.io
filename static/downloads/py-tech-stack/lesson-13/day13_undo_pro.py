# -*- coding: utf-8 -*-
"""day13_undo_pro.py —— 第 13 课：一键回滚

原理只有一句话：
    日志里记的是 src → dst，回滚就是照着它反着走一遍 dst → src。

三个容易写错的点，代码里都标了：
    1. 必须倒序回滚（最后搬的先搬回去），否则中途重名会互相挡路
    2. 回滚前要先把原来的文件夹建回来（相册/手机导出 这种）
    3. 搬空了的日期文件夹要顺手删掉，不然满地空壳

跑法（在 code/ 目录下）：
    python day13_undo_pro.py
"""

import os
import json
import shutil

LOG_FILE = "整理日志.json"


def main():
    if not os.path.exists(LOG_FILE):
        print("找不到 %s，没东西可回滚。" % LOG_FILE)
        return

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        record = json.load(f)          # 读回来是一个字典

    done = record.get("done", [])      # 成功的那些记录
    print("日志时间：%s" % record.get("time", "未知"))
    print("待回滚：%d 张" % len(done))

    if not done:
        print("日志里没有成功记录，不用回滚。")
        return

    restored = 0
    skipped = 0
    # reversed() 从最后一条往前读 —— 倒序是关键，先搬的必须最后还原
    for item in reversed(done):
        src, dst = item["src"], item["dst"]
        if not os.path.exists(dst):        # 目标不在了（被人手动删了）就跳过
            skipped += 1
            continue
        if os.path.exists(src):            # 原位已经有一个同名文件，绝不覆盖
            print("  跳过（原位已存在）：%s" % src)
            skipped += 1
            continue
        os.makedirs(os.path.dirname(src), exist_ok=True)   # 先把原文件夹建回来
        shutil.move(dst, src)              # 反着搬
        restored += 1

    # 收拾战场：把空的日期文件夹删掉
    removed_dirs = 0
    output_root = record.get("output", "整理后")
    if os.path.isdir(output_root):
        for day in sorted(os.listdir(output_root)):
            folder = os.path.join(output_root, day)
            if os.path.isdir(folder) and not os.listdir(folder):   # 空文件夹
                os.rmdir(folder)           # rmdir 只能删空文件夹，删不动有东西的
                removed_dirs += 1

    print("已还原 %d 张，跳过 %d 张，清掉空文件夹 %d 个" % (restored, skipped, removed_dirs))
    print("现在可以重新跑：python day13_rename_pro.py")


if __name__ == "__main__":
    main()
