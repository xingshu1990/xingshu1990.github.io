# -*- coding: utf-8 -*-
"""
第 10 课 实战：通讯录 v4.0 —— 用 JSON 存盘，四行代码替掉二十行

v1.0（第 7 课）：全写在一个 main 里，200 多行
v2.0（第 8 课）：拆成 8 个函数，main 只剩 10 行
v3.0（第 9 课）：能存盘了，但存的是 contacts.txt（竖线分隔的纯文本）
v4.0（本课）  ：换成 contacts.json，save/load 两个函数从 20 行缩到 8 行，
                而且支持"列表套列表"（标签），纯文本根本做不到

运行方法：
    python day10_contacts.py
"""

import os          # 用来判断文件在不在
import json        # 本课主角：JSON 工具箱

DATA_FILE = "contacts.json"      # 只改后缀，其余代码全不用动


# ============================================================
# 一、存盘与读盘（本课唯一的改动点，也是本课的全部重点）
# ============================================================
# 对比一下第 9 课那两个函数：load 要 for 循环 + strip + split + 拼字典，
# save 要 for 循环 + 字符串拼接 + 手写 \n。二十来行。
# 现在这两个函数加起来 8 行，而且字段加多少个都不用改代码。
# ============================================================

def load_contacts():
    """把 contacts.json 读回成"列表套字典"。文件不存在就返回空列表。"""
    if not os.path.exists(DATA_FILE):     # 铁律：凡是读文件，先问在不在
        return []                         # 第一次运行走这里

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        # json.load（没有 s）直接从文件里读出 Python 对象。
        # 一行 = 开门 + 读全部 + 翻译成字典/列表 + 关门，全包了。
        return json.load(f)


def save_contacts(contacts):
    """把整个通讯录写进 contacts.json。每次数据一变就调一次。"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        # json.dump（没有 s）直接把对象写进文件，不需要自己拼字符串、不需要写 \n。
        # ensure_ascii=False → 中文原样存，记事本能直接看懂
        # indent=2          → 每层缩进 2 格，人看着舒服
        json.dump(contacts, f, ensure_ascii=False, indent=2)


# ============================================================
# 二、业务功能（跟第 9 课基本一样，一字没改）
# ============================================================

def show_menu():
    """打印菜单。"""
    print()
    print("=" * 44)
    print("        通讯录 v4.0（JSON 存盘）")
    print("=" * 44)
    print("  1. 添加联系人")
    print("  2. 查看全部")
    print("  3. 查找")
    print("  4. 删除")
    print("  5. 修改电话")
    print("  0. 退出")
    print("=" * 44)


def find_person(contacts, keyword):
    """按姓名模糊找人。找到返回那个字典，找不到返回 None。"""
    for person in contacts:
        if keyword in person["姓名"]:
            return person
    return None


def add_person(contacts):
    """添加联系人：查重 → 追加 → 存盘。"""
    name = input("  姓名：").strip()
    if name == "":
        print("  姓名不能为空。")
        return

    if find_person(contacts, name) is not None:
        print("  已经有这个人了，没有重复添加。")
        return

    phone = input("  电话：").strip()
    note = input("  备注（可留空）：").strip()
    # 这一行是 v4.0 的新东西：标签用列表装，一个人可以挂多个标签。
    # 纯文本存法根本表达不了"一个字段里有好几项"，JSON 可以（列表套在字典里）。
    tags_text = input("  标签（多个用空格隔开，可留空）：").strip()
    tags = tags_text.split()          # split() 不传参数 = 按所有空白字符切，得到列表

    contacts.append({
        "姓名": name,
        "电话": phone,
        "备注": note,
        "标签": tags,                 # 值本身就是一个列表
    })
    save_contacts(contacts)           # ★ 立刻存盘
    print("  已添加：", name, "标签：", tags)


def show_all(contacts):
    """列出全部联系人，带序号。"""
    if len(contacts) == 0:
        print("  通讯录还是空的。")
        return
    print("  共", len(contacts), "人：")
    for i, person in enumerate(contacts, start=1):
        note = person["备注"] if person["备注"] != "" else "（无）"
        # 标签是列表，用 join 拼成 "钓鱼/下棋" 这种好看的样子
        tags = "/".join(person["标签"]) if len(person["标签"]) > 0 else "（无）"
        print("   %d. %s  %s  备注：%s  标签：%s" % (i, person["姓名"], person["电话"], note, tags))


def search(contacts):
    """模糊查找。"""
    keyword = input("  要查找的名字（可只输一个字）：").strip()
    person = find_person(contacts, keyword)
    if person is None:
        print("  没找到。")
    else:
        print("  找到了：", person["姓名"], person["电话"], person["备注"], person["标签"])


def delete_person(contacts):
    """删除：二次确认，删完存盘。"""
    name = input("  要删除谁（姓名要写全）：").strip()
    person = find_person(contacts, name)
    if person is None:
        print("  没有这个人。")
        return
    if person["姓名"] != name:            # 查找可模糊，删除必须精确
        print("  只能模糊找到「%s」，删除请输入完整姓名。" % person["姓名"])
        return

    print("  找到：", person["姓名"], person["电话"])
    confirm = input("  确定删除吗？(y/n)：").strip()
    if confirm != "y":
        print("  已取消，没有删除。")
        return

    contacts.remove(person)
    save_contacts(contacts)               # ★ 删完存盘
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
    person["电话"] = new_phone
    save_contacts(contacts)               # ★ 改完存盘
    print("  已更新。")


# ============================================================
# 三、主程序
# ============================================================

def main():
    contacts = load_contacts()            # 开机先读盘
    print("已载入 %d 位联系人。" % len(contacts))

    while True:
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
            break
        else:
            print("  没有这个选项，请输入 0-5 的数字。")


if __name__ == "__main__":
    main()
