# -*- coding: utf-8 -*-
"""第 44 课 第 3 站：标签发布——版本文件先对齐，再打附注标签 v1.1.0，推送并生成发布说明。

结果写入 发布44.json。
"""
from day44_common import (写证据, 学员仓库, 标题, 确保到, 美化, git, 标记完成)
from day44_tool import 发布管理, 发布错误

确保到("day44_tag.py")
标题("第 3 站：发布 v1.1.0（附注标签 + 发布说明）")
发布官 = 发布管理()
证据 = {"拒因": []}

print("版本.txt：", 发布官.版本文件())
print("本地 main 与 origin/main：", git(学员仓库, "rev-parse", "--short", "HEAD")[1], "/",
      git(学员仓库, "rev-parse", "--short", "origin/main")[1])

print("\n--- ① 发布前检查：版本号必须和 版本.txt 一致")
try:
    发布官.打标签("v1.1.1", "发布 v1.1.1：版本号写错了", 时间=30)
except 发布错误 as e:
    证据["拒因"].append({"场景": "标签与版本.txt 不一致", "原因": str(e)})
    print("发布错误：", e)

print("\n--- ② 正式发布 v1.1.0")
发布 = 发布官.发布("v1.1.0", "发布 v1.1.0：新增导出文本(留言)", 时间=30)
print("标签推送：", 发布["推送输出"])
print("标签指向提交：", 发布["目标提交"])
信息 = 发布官.标签信息("v1.1.0")
print("标签信息：", 信息)

print("\n--- ③ 发布前检查：同一个标签不能打第二次")
try:
    发布官.打标签("v1.1.0", "发布 v1.1.0：重打一次", 时间=31)
except 发布错误 as e:
    证据["拒因"].append({"场景": "标签已存在", "原因": str(e)})
    print("发布错误：", e)

_, 标签头 = git(学员仓库, "show", "--no-patch", "v1.1.0")
print(标签头)
说明 = 发布官.发布说明("v1.0.0", "v1.1.0")
print("发布说明（git log --no-merges v1.0.0..v1.1.0）：")
for 行 in 说明:
    print(" ", 行)
_, describe = git(学员仓库, "describe", "--tags")
print("git describe --tags：", describe)
_, 列表 = git(学员仓库, "tag", "--sort=-v:refname")
print("标签列表（按版本从新到旧）：", " / ".join(列表.splitlines()))

证据["发布"] = 发布
证据["标签信息"] = 信息
证据["发布说明"] = 说明
证据["describe"] = describe
证据["标签列表"] = 列表.splitlines()
写证据("发布44.json", 证据)
标记完成("day44_tag.py")
