# -*- coding: utf-8 -*-
"""day12_undo.py —— 后悔药：照着 rename_log.json 把名字改回去

批量改名最怕“改完发现改错了”。只要日志还在，就能一键还原。
用法：python day12_undo.py
"""
import os
import json

FOLDER = "照片"
LOG_FILE = "rename_log.json"

# 读日志：里面是 [{"old": 旧名, "new": 新名}, ...]
with open(LOG_FILE, "r", encoding="utf-8") as f:
    log = json.load(f)

print("日志里有 %d 条记录，开始往回改 ……" % len(log))

count = 0
for item in log:
    new_path = os.path.join(FOLDER, item["new"])   # 现在叫这个名
    old_path = os.path.join(FOLDER, item["old"])   # 要改回这个名
    if not os.path.exists(new_path):               # 文件已经不在了就跳过
        print("找不到，跳过：", item["new"])
        continue
    os.rename(new_path, old_path)                  # 反着改一次
    count = count + 1

print("已还原 %d 个文件" % count)
print()
print("还原后的文件夹：")
for name in sorted(os.listdir(FOLDER)):
    print("  ", name)
