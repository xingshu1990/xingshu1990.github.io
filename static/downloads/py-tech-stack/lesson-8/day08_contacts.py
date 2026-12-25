# -*- coding: utf-8 -*-
"""
第 8 课 实战案例 B：通讯录 v2.0（函数版）

对比第 7 课的 day07.py：
  - 第 7 课：所有代码都堆在 main 循环里，一个 while 里面有 200 多行
  - 第 8 课：每个功能各自打包成一个函数，main 只剩下"分派"的 10 行

运行方法：
    python day08_contacts.py
"""

# ============================================================
# 全局数据：整个程序共用的一本通讯录
# 注意它写在所有函数的外面（顶格），所以每个函数都能看见它
# ============================================================
contacts = []


# ============================================================
# 函数 1：打印菜单
# 好处：以后想改菜单的样子，只改这一个地方，不用去 6 个地方改
# ============================================================
def show_menu():
    print()
    print("=" * 34)
    print("        通讯录 v2.0")
    print("=" * 34)
    print("  1. 添加联系人")
    print("  2. 查看全部")
    print("  3. 查找（支持只输一个字）")
    print("  4. 删除联系人")
    print("  5. 修改电话")
    print("  0. 退出")
    print("=" * 34)


# ============================================================
# 函数 2：按名字精确查找
# 这个函数是本课最重要的一个例子——它用 return 把"找到的那个人"交回来
#   找到 → 交回那个字典
#   找不到 → 交回 None
# 有了它，下面 4 个功能都不用自己写循环了
# ============================================================
def find_person(name):
    for person in contacts:            # 挨个看
        if person["姓名"] == name:     # 名字对上了
            return person              # 立刻交回这个人，函数当场结束
    return None                        # 一圈看完全没找到，交回 None


# ============================================================
# 函数 3：添加联系人
# 注意里面用了 3 次 return —— 但每次运行只会走其中一条
# return 在这里的作用是"提前结束这个函数"，避免后面继续执行
# ============================================================
def add_contact():
    name = input("  姓名：").strip()

    # 护栏 1：姓名不能为空
    if name == "":
        print("  姓名不能为空，已取消。")
        return                         # 直接结束 add_contact，回到菜单

    # 护栏 2：不许重名（调用了上面的 find_person）
    if find_person(name) is not None:
        print("  通讯录里已经有「" + name + "」了，没有重复添加。")
        return

    phone = input("  电话：").strip()
    note = input("  备注（直接回车跳过）：").strip()

    # 把三个信息装进一个字典，再塞进列表
    contacts.append({"姓名": name, "电话": phone, "备注": note})
    print("  已添加：" + name + "，当前共 " + str(len(contacts)) + " 位联系人。")


# ============================================================
# 函数 4：查看全部
# 这个函数不需要交回任何东西，只负责打印，所以没有 return
# ============================================================
def list_contacts():
    if len(contacts) == 0:
        print("  通讯录是空的，先按 1 添加一位吧。")
        return                         # 空的时候直接结束，不用往下走

    print("  共 " + str(len(contacts)) + " 位联系人：")
    for i, person in enumerate(contacts, start=1):
        if person["备注"] == "":
            note_text = "（无备注）"
        else:
            note_text = person["备注"]
        print("  " + str(i) + ". " + person["姓名"]
              + " | " + person["电话"] + " | " + note_text)


# ============================================================
# 函数 5：模糊查找（输入一个字就能搜到）
# 和第 7 课一样：查找可以模糊，删除必须精确
# ============================================================
def search_contacts():
    keyword = input("  输入要查找的名字（可只输一个字）：").strip()
    hits = 0                           # 计数器：找到了几个
    for person in contacts:
        if keyword in person["姓名"]:   # in 用于文字 = 包含就算命中
            hits = hits + 1
            print("  找到：" + person["姓名"] + " | " + person["电话"])
    if hits == 0:
        print("  没有找到包含「" + keyword + "」的联系人。")


# ============================================================
# 函数 6：删除（带二次确认）
# ============================================================
def delete_contact():
    name = input("  要删除谁？").strip()
    target = find_person(name)         # 先找，找不到就不用往下走
    if target is None:
        print("  通讯录里没有「" + name + "」。")
        return

    confirm = input("  确认删除 " + name + " 吗？(y/n)：").strip()
    if confirm != "y":
        print("  已取消，没有删除。")
        return

    contacts.remove(target)            # remove 要的是"那个字典本身"
    print("  已删除：" + name + "，还剩 " + str(len(contacts)) + " 位联系人。")


# ============================================================
# 函数 7：修改电话
# 字典是"可就地修改"的，所以改 target 就等于改到了列表里的真数据
# ============================================================
def edit_phone():
    name = input("  要改谁的电话？").strip()
    target = find_person(name)
    if target is None:
        print("  通讯录里没有「" + name + "」。")
        return

    new_phone = input("  新电话：").strip()
    if new_phone == "":
        print("  电话不能为空，已取消。")
        return

    old_phone = target["电话"]
    target["电话"] = new_phone
    print("  已更新：" + name + "：" + old_phone + " → " + new_phone)


# ============================================================
# 函数 8：总调度
# 现在 main 里面只剩"按几做几"，一个功能一行，一眼就能看懂
# 这就是函数最大的价值：把复杂的东西藏进按钮里，主流程变得清爽
# ============================================================
def main():
    print("通讯录 v2.0 已启动")
    while True:
        show_menu()
        choice = input("请选择（0-5）：").strip()

        if choice == "1":
            add_contact()
        elif choice == "2":
            list_contacts()
        elif choice == "3":
            search_contacts()
        elif choice == "4":
            delete_contact()
        elif choice == "5":
            edit_phone()
        elif choice == "0":
            print("再见！")
            break
        else:
            print("没有「" + choice + "」这个选项，请重新输入。")


# 下面这两行是 Python 的固定写法，照抄就行，含义见课程讲解
if __name__ == "__main__":
    main()
