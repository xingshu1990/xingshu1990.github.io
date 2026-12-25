# -*- coding: utf-8 -*-
"""
第 7 课 · 实战小项目：手机通讯录管理器（命令行版）
把第 1~6 课学的东西全部用一遍：变量、列表、for、if/elif、while、字典
运行：python day07.py     （运行后按屏幕提示输入数字和文字，输入 0 退出）
"""

# ---------- 数据：列表里装字典，一个人就是一本小字典 ----------
# 程序一启动就自带两个联系人，方便你先看效果
contacts = [
    {"姓名": "张伟", "电话": "13800001111", "备注": "同事"},
    {"姓名": "李娜", "电话": "13900002222", "备注": "客户"},
]

print("=" * 42)
print("  手机通讯录 v1.0  （共", len(contacts), "个联系人）")
print("=" * 42)

# ---------- 主循环：一直显示菜单，直到用户输入 0 ----------
while True:
    # 每转一圈先把菜单打印一次（第 4 课：while 的"循环体"）
    print("\n----- 菜单 -----")
    print("1 添加联系人")
    print("2 查看全部")
    print("3 查找某人")
    print("4 删除某人")
    print("5 修改电话")
    print("0 退出")
    choice = input("请输入编号：").strip()   # .strip() 去掉手滑多打的空格

    # ---------- 功能 1：添加 ----------
    if choice == "1":
        name = input("  姓名：").strip()
        phone = input("  电话：").strip()
        note = input("  备注（可留空）：").strip()

        # 先查重：通讯录里已经有同名的人，就不重复添加
        exists = False                     # 状态开关，先假设"不存在"
        for person in contacts:
            if person["姓名"] == name:
                exists = True
        if exists:
            print("  ✗ 已经有「", name, "」了，没有重复添加")
        else:
            # 造一本新小字典，塞进列表末尾（append = 追加到队尾）
            new_person = {"姓名": name, "电话": phone, "备注": note}
            contacts.append(new_person)
            print("  ✓ 已添加，现在共", len(contacts), "个联系人")

    # ---------- 功能 2：查看全部 ----------
    elif choice == "2":
        if len(contacts) == 0:             # 空列表就别硬着头皮遍历
            print("  通讯录是空的")
        else:
            print("  序号  姓名        电话           备注")
            for index, person in enumerate(contacts, start=1):
                print("  ", index, "   ", person["姓名"], "  ", person["电话"], "  ", person["备注"])

    # ---------- 功能 3：查找 ----------
    elif choice == "3":
        keyword = input("  要查谁：").strip()
        found = False
        for person in contacts:
            # in 还能用在文字上：关键词是姓名的一部分也算找到（模糊查找）
            if keyword in person["姓名"]:
                print("  ✓", person["姓名"], "｜", person["电话"], "｜", person["备注"])
                found = True
        if not found:
            print("  ✗ 没找到「", keyword, "」")

    # ---------- 功能 4：删除 ----------
    elif choice == "4":
        name = input("  要删谁：").strip()
        target = None                      # 先准备一个空位，用来放"找到的那个人"
        for person in contacts:
            if person["姓名"] == name:
                target = person
        if target is None:
            print("  ✗ 通讯录里没有「", name, "」")
        else:
            # 删除前必须问一句（第 4 课：先检查，后动手）
            sure = input("  确定删除「" + name + "」吗？输入 y 确认：").strip()
            if sure == "y":
                contacts.remove(target)    # remove = 从列表里把这一项拿掉
                print("  ✓ 已删除，现在共", len(contacts), "个联系人")
            else:
                print("  已取消，什么都没删")

    # ---------- 功能 5：修改电话 ----------
    elif choice == "5":
        name = input("  要改谁的电话：").strip()
        found = False
        for person in contacts:
            if person["姓名"] == name:
                new_phone = input("  新电话：").strip()
                person["电话"] = new_phone   # 字典改值：键已存在 → 覆盖
                print("  ✓ 已改为", person["电话"])
                found = True
        if not found:
            print("  ✗ 通讯录里没有「", name, "」")

    # ---------- 退出 ----------
    elif choice == "0":
        print("\n再见！通讯录本次共", len(contacts), "个联系人。")
        break                              # 拉闸，跳出整个 while

    # ---------- 兜底：输入了菜单上没有的编号 ----------
    else:
        print("  ✗ 没有这个编号，请输入 0~5")

print("=" * 42)
print("程序结束")
print("=" * 42)
