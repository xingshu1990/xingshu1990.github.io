# -*- coding: utf-8 -*-
"""
第 9 课 实战：通讯录 v3.0 —— 关掉程序，人还在

v1.0（第 7 课）：所有功能写在一个 main 里，200 多行
v2.0（第 8 课）：拆成 8 个函数，main 只剩 10 行
v3.0（本课）  ：多了"存盘"和"读盘" —— 数据存到 contacts.txt 里，程序关了也不丢

运行方法：
    python day09_contacts.py

数据文件 contacts.txt 和本程序在同一个文件夹里，
你可以用记事本直接打开它看内容（这就是"程序的数据"）。
"""

import os                                    # 用来判断文件存不存在

DATA_FILE = "contacts.txt"                   # 数据文件名（常量，写在一处好改）


# ============================================================
# 一、跟文件打交道的两个函数（本课新东西，其余全是复习）
# ============================================================

def load_contacts():
    """
    开机第一件事：把硬盘上的 contacts.txt 读回内存，变成"列表套字典"。
    文件不存在（第一次运行）就返回空列表，不能让程序一启动就崩。
    """
    if not os.path.exists(DATA_FILE):        # 问一句：文件在吗？
        return []                            # 不在 → 返回空列表，就当通讯录是空的

    contacts = []                            # 准备一个空列表装人
    with open(DATA_FILE, "r", encoding="utf-8") as f:   # 打开文件，"r" 只读
        for one_line in f:                   # 一行 = 一个人
            one_line = one_line.strip()      # 去掉行尾的 \n 和两头空格
            if one_line == "":               # 空行（文件末尾常见）跳过
                continue
            parts = one_line.split("|")      # 按竖线切成 3 段：姓名 | 电话 | 备注
            contacts.append({
                "姓名": parts[0],
                "电话": parts[1],
                "备注": parts[2],
            })
    return contacts


def save_contacts(contacts):
    """
    每次数据一变，就把整个通讯录重写回硬盘。
    这里必须用 "w"（覆盖）：因为我们写的是"当前完整名单"，
    用 "a" 会越写越长，重复出十份。
    """
    with open(DATA_FILE, "w", encoding="utf-8") as f:   # "w" 覆盖重写
        for person in contacts:
            # 把字典拼成一行文字：姓名|电话|备注
            one_line = person["姓名"] + "|" + person["电话"] + "|" + person["备注"]
            f.write(one_line + "\n")         # 写完记得补 \n 换行


# ============================================================
# 二、业务功能（跟第 8 课几乎一样，只多了"改完要存盘"）
# ============================================================

def show_menu():
    """打印菜单。写成函数，改标题只改这一处。"""
    print()
    print("=" * 40)
    print("        通讯录 v3.0（会自动存盘）")
    print("=" * 40)
    print("  1. 添加联系人")
    print("  2. 查看全部")
    print("  3. 查找")
    print("  4. 删除")
    print("  5. 修改电话")
    print("  0. 退出")
    print("=" * 40)


def find_person(contacts, keyword):
    """
    按关键词找人：姓名里包含关键词就算命中（模糊查找）。
    找到返回那个人（字典），找不到返回 None。
    """
    for person in contacts:
        if keyword in person["姓名"]:        # in 用于文字 = 包含关系
            return person
    return None                              # 顶格 return None：全部找完都没有才返回


def add_person(contacts):
    """添加联系人：先查重，再追加，最后存盘。"""
    name = input("  姓名：").strip()
    if name == "":                           # 守卫式提前返回（第 8 课）
        print("  姓名不能为空。")
        return

    if find_person(contacts, name) is not None:   # 查重
        print("  已经有这个人了，没有重复添加。")
        return

    phone = input("  电话：").strip()
    note = input("  备注（可留空）：").strip()

    contacts.append({"姓名": name, "电话": phone, "备注": note})   # 加进内存
    save_contacts(contacts)                  # ★ 关键一行：立刻写进硬盘
    print("  已添加：", name)


def show_all(contacts):
    """列出全部联系人，带序号。"""
    if len(contacts) == 0:
        print("  通讯录还是空的。")
        return
    print("  共", len(contacts), "人：")
    for i, person in enumerate(contacts, start=1):    # enumerate 自动编号（第 6 课）
        note = person["备注"] if person["备注"] != "" else "（无）"
        print("   %d. %s  %s  备注：%s" % (i, person["姓名"], person["电话"], note))


def search(contacts):
    """模糊查找。"""
    keyword = input("  要查找的名字（可只输一个字）：").strip()
    person = find_person(contacts, keyword)
    if person is None:
        print("  没找到。")
    else:
        print("  找到了：", person["姓名"], person["电话"], person["备注"])


def delete_person(contacts):
    """删除：必须二次确认，删完存盘。"""
    name = input("  要删除谁（姓名要写全）：").strip()
    person = find_person(contacts, name)
    if person is None:
        print("  没有这个人。")
        return
    if person["姓名"] != name:               # find_person 是模糊的，删除必须精确
        print("  只能模糊找到「%s」，删除请输入完整姓名。" % person["姓名"])
        return

    print("  找到：", person["姓名"], person["电话"])
    confirm = input("  确定删除吗？(y/n)：").strip()
    if confirm != "y":                       # 不是 y 就什么都不做
        print("  已取消，没有删除。")
        return

    contacts.remove(person)                  # 从列表里移除
    save_contacts(contacts)                  # ★ 删完立刻存盘
    print("  已删除。")


def change_phone(contacts):
    """修改电话。"""
    name = input("  要改谁的电话（姓名要写全）：").strip()
    person = find_person(contacts, name)
    if person is None or person["姓名"] != name:
        print("  没有这个人。")
        return
    print("  原电话：", person["电话"])
    new_phone = input("  新电话：").strip()
    if new_phone == "":
        print("  电话不能为空，已取消。")
        return
    person["电话"] = new_phone               # 字典是"就地修改"，列表里的真数据跟着变
    save_contacts(contacts)                  # ★ 改完立刻存盘
    print("  已更新。")


# ============================================================
# 三、主程序
# ============================================================

def main():
    contacts = load_contacts()               # ★ 开机第一件事：从硬盘读回来
    print("已载入 %d 位联系人。" % len(contacts))

    while True:                              # 菜单程序的标准骨架（第 7 课）
        show_menu()
        choice = input("请选择（0-5）：").strip()

        if choice == "1":
            add_person(contacts)
        elif choice == "2":
            show_all(contacts)
        elif choice == "3":
            search(contacts)
        elif choice == "4":
            delete_person(contacts)
        elif choice == "5":
            change_phone(contacts)
        elif choice == "0":
            print("再见。数据已保存在", DATA_FILE)
            break                            # 退出循环 = 程序结束
        else:
            print("  没有这个选项，请输入 0-5 的数字。")


if __name__ == "__main__":                   # 固定模板：直接运行才执行
    main()
